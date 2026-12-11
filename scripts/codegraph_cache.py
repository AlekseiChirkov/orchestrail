"""Publish immutable CodeGraph projections in caller-authorized private storage.

ensure_index takes a physical cache outside the checkouts and a verified release
digest. The trusted build callback receives (projection, run). It must finish
provider validation and SQLite checkpointing before it returns. Launch foreground
writing commands with run(argv, env=..., max_output_bytes=...); the supervisor
owns their process group, deadline, exclusive locks and bounded byte streams.
"""

from contextlib import ExitStack, contextmanager, suppress
import ctypes
import errno
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import selectors
import shutil
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time

if __name__ == "__main__":
    # Isolated interpreter used by the ownership supervisor.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from atomic_filesystem import rename_no_replace
from codegraph_release import ReleaseError, cache_directory
from codegraph_scope import ScopeError, build_snapshot, directory, inspect, physical_root, verified_directory_path
from delivery_state import Blocked, WriterLease


DIGEST = re.compile(r"[0-9a-f]{64}\Z")
GENERATION = re.compile(r"gen-[0-9a-f]{32}\Z")
READ_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
READ_DIR = READ_FILE | os.O_DIRECTORY
RECORD = "generation.json"
DATABASE = "codegraph.db"
FORMAT = "orchestrail-codegraph-index-v1"
OUTPUT_LIMIT = 8 * 1024 * 1024


class CacheError(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def require(condition, reason="index-unavailable"):
    if not condition:
        raise CacheError(reason)


def remaining(deadline, reason="timeout"):
    budget = deadline - time.monotonic()
    require(math.isfinite(budget) and budget > 0, reason)
    return budget


@contextmanager
def descriptor(fd):
    try:
        yield fd
    finally:
        os.close(fd)


def physical_id(fd):
    """Use a birth timestamp with the inode so later inode reuse is detectable."""
    info = os.fstat(fd)
    native = ctypes.CDLL(None, use_errno=True)
    if sys.platform == "darwin":
        # Darwin attrlist returns a packed length followed by a timespec.
        attrs = struct.pack("=HHIIIII", 5, 0, 0x200, 0, 0, 0, 0)  # ATTR_CMN_CRTIME
        result = ctypes.create_string_buffer(20)
        require(native.fgetattrlist(fd, attrs, result, len(result), 0) == 0)
        length, seconds, nanos = struct.unpack("=Iqq", result.raw)
        require(length == len(result))
    elif sys.platform.startswith("linux") and hasattr(native, "statx"):
        # Linux statx has a fixed-width 256-byte ABI. STATX_BTIME at offset
        # 80 is valid only if the kernel returns its bit in stx_mask.
        result = ctypes.create_string_buffer(256)
        require(native.statx(fd, b"", 0x1000, 0x800, result) == 0)  # AT_EMPTY_PATH
        require(struct.unpack_from("=I", result.raw)[0] & 0x800)
        seconds, nanos = struct.unpack_from("=qI", result.raw, 80)
    else:
        raise CacheError("index-unavailable")
    require((seconds or nanos) and 0 <= nanos < 1_000_000_000)
    return [info.st_dev, info.st_ino, seconds, nanos]


def private(info, kind):
    require(kind(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077)
    if kind is stat.S_ISREG:
        require(info.st_nlink == 1)


def same_path(path, fd):
    with directory(path) as observed:
        require(os.path.samestat(os.fstat(fd), os.fstat(observed)), "stale")


def acquire(fd, deadline):
    while True:
        remaining(deadline, "busy")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            time.sleep(min(0.025, remaining(deadline, "busy")))


def validate_lease(lease, fd):
    with directory(lease.directory) as parent:
        private(os.fstat(parent), stat.S_ISDIR)
        info = os.stat("lock", dir_fd=parent, follow_symlinks=False)
        private(info, stat.S_ISREG)
        require(os.path.samestat(info, os.fstat(fd)), "busy")
    try:
        lease.require_resolved()
    except Blocked:
        raise CacheError("busy") from None


def verify_borrowed(lease, fd):
    validate_lease(lease, fd)
    # A distinct open description must conflict even with a shared flock.
    # Reasserting exclusivity on the supplied description must then succeed.
    with descriptor(os.open(lease.directory / "lock", READ_FILE)) as probe:
        require(os.path.samestat(os.fstat(fd), os.fstat(probe)), "busy")
        try:
            fcntl.flock(probe, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            pass
        else:
            raise CacheError("busy")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise CacheError("busy") from None
    validate_lease(lease, fd)


@contextmanager
def git_lease(common, inherited, deadline):
    if common is None:
        require(inherited is None, "busy")
        yield None
        return
    lease = WriterLease(common)
    with ExitStack() as stack:
        if inherited is not None:
            try:
                fd = stack.enter_context(descriptor(os.dup(inherited)))
                verify_borrowed(lease, fd)
            except (OSError, ValueError):
                raise CacheError("busy") from None
        else:
            while True:
                remaining(deadline, "busy")
                try:
                    stack.enter_context(lease)
                    break
                except Blocked as error:
                    if not isinstance(error.__cause__, BlockingIOError):
                        raise CacheError("index-unavailable") from None
                    time.sleep(min(0.025, remaining(deadline, "busy")))
            fd = lease.descriptor
            validate_lease(lease, fd)
        yield fd


def write_record(entry_fd: int, record: dict, *, publish_by: float | None = None) -> None:
    raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    name = ".record-" + secrets.token_hex(16)
    with descriptor(os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                            0o600, dir_fd=entry_fd)) as fd:
        try:
            with os.fdopen(fd, "wb", closefd=False) as stream:
                stream.write(raw)
                stream.flush()
            os.fsync(fd)
            if publish_by is not None:
                remaining(publish_by)
            os.replace(name, RECORD, src_dir_fd=entry_fd, dst_dir_fd=entry_fd)
            os.fsync(entry_fd)
        finally:
            with suppress(FileNotFoundError):
                os.unlink(name, dir_fd=entry_fd)


def valid_id(value):
    return isinstance(value, list) and len(value) == 4 and all(type(n) is int for n in value)


def valid_generation(value):
    return (isinstance(value, dict) and set(value) == {"name", "id"}
            and isinstance(value["name"], str) and GENERATION.fullmatch(value["name"])
            and valid_id(value["id"]))


def valid_hash(value):
    return isinstance(value, str) and DIGEST.fullmatch(value)


def read_record(entry, root):
    with descriptor(os.open(RECORD, READ_FILE, dir_fd=entry)) as fd:
        private(os.fstat(fd), stat.S_ISREG)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(32_769)
        require(len(raw) <= 32_768)
        doc = json.loads(raw)
    require(isinstance(doc, dict) and set(doc) == {"format", "root", "entry", "current", "pending"}
            and doc["format"] == FORMAT and doc["root"] == str(root)
            and doc["entry"] == physical_id(entry))
    current, pending = doc["current"], doc["pending"]
    if current is not None:
        require(isinstance(current, dict) and set(current) == {"generation", "binding", "database"}
                and valid_generation(current["generation"]) and valid_hash(current["binding"])
                and valid_hash(current["database"]))
    if pending is not None:
        require(valid_generation(pending)
                and (current is None or pending["name"] != current["generation"]["name"]))
    return doc


def open_entry(store, entry_path, root, create):
    """Initialize the complete ownership record before the entry becomes visible."""
    name = entry_path.name
    try:
        return os.open(name, READ_DIR, dir_fd=store)
    except FileNotFoundError:
        if not create:
            return None
    candidate = Path(tempfile.mkdtemp(prefix=".codegraph-entry-", dir=entry_path.parent))
    with directory(candidate) as new:
        write_record(new, {"format": FORMAT, "root": str(root), "entry": physical_id(new),
                           "current": None, "pending": None})
        try:
            rename_no_replace(candidate, entry_path)
        except FileExistsError:
            # A competing initializer won. Remove only our own private record.
            same_path(candidate, new)
            os.unlink(RECORD, dir_fd=new)
            os.rmdir(candidate.name, dir_fd=store)
    return os.open(name, READ_DIR, dir_fd=store)


def generation_dir(entry, gen):
    try:
        fd = os.open(gen["name"], READ_DIR, dir_fd=entry)
    except FileNotFoundError:
        return None
    try:
        private(os.fstat(fd), stat.S_ISDIR)
        require(physical_id(fd) == gen["id"])
        return fd
    except BaseException:
        os.close(fd)
        raise


def database_digest(projection, deadline):
    with descriptor(os.open(".codegraph", READ_DIR, dir_fd=projection)) as db_dir:
        # The provider callback checkpoints SQLite and closes its writer before
        # returning. A sidecar would invalidate the standalone published bytes.
        for suffix in ("-wal", "-shm", "-journal"):
            try:
                os.stat(DATABASE + suffix, dir_fd=db_dir, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise CacheError("index-unavailable")
        with descriptor(os.open(DATABASE, READ_FILE, dir_fd=db_dir)) as fd:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid()
                    and before.st_nlink == 1)
            if before.st_size == 0:
                return None
            digest = hashlib.sha256()
            while True:
                remaining(deadline)
                data = os.read(fd, 256 * 1024)
                if not data:
                    break
                digest.update(data)
            after = os.stat(DATABASE, dir_fd=db_dir, follow_symlinks=False)
            require(os.path.samestat(before, after) and before.st_ctime_ns == after.st_ctime_ns
                    and before.st_size == after.st_size)
            return digest.hexdigest()


def published(entry, entry_path, record, binding, deadline):
    current = record["current"]
    if current is None:
        return None
    gen = current["generation"]
    found = generation_dir(entry, gen)
    if found is None:
        return None
    with descriptor(found) as projection:
        if current["binding"] != binding:
            return None
        try:
            digest = database_digest(projection, deadline)
        except FileNotFoundError:
            return None
        if digest != current["database"]:
            return None
        same_path(entry_path / gen["name"], projection)
    return entry_path / gen["name"]


def digest_binding(snapshot, root_id, common_id, release):
    body = [str(snapshot.root), root_id, str(snapshot.common_dir) if snapshot.common_dir else None,
            common_id, release, snapshot.scope_id, snapshot.snapshot_id]
    return hashlib.sha256(json.dumps(body, separators=(",", ":")).encode()).hexdigest()


class _DarwinSiginfo(ctypes.Structure):
    # Darwin's <sys/signal.h> siginfo_t on the supported LP64 architectures.
    # The sigval union is pointer-sized and pointer-aligned on both.
    _fields_ = [("signo", ctypes.c_int), ("error", ctypes.c_int), ("code", ctypes.c_int),
                ("pid", ctypes.c_int), ("uid", ctypes.c_uint), ("status", ctypes.c_int),
                ("address", ctypes.c_void_p), ("value", ctypes.c_void_p), ("band", ctypes.c_long),
                ("padding", ctypes.c_ulong * 7)]


def child_exited(pid: int) -> bool:
    """Observe a child without reaping it or releasing its process-group identity."""
    options = os.WEXITED | os.WNOHANG | os.WNOWAIT
    waitid = getattr(os, "waitid", None)
    if waitid is not None:
        return waitid(os.P_PID, pid, options) is not None

    # Some Darwin Python distributions omit the wrapper while libc provides it.
    require(sys.platform == "darwin")
    native = ctypes.CDLL(None, use_errno=True).waitid
    native.argtypes = [ctypes.c_int, ctypes.c_uint, ctypes.POINTER(_DarwinSiginfo), ctypes.c_int]
    native.restype = ctypes.c_int
    info = _DarwinSiginfo()
    if native(os.P_PID, pid, ctypes.byref(info), options) < 0:
        code = ctypes.get_errno()
        if code == errno.EINTR:
            return False
        raise OSError(code, os.strerror(code))
    return info.pid == pid


def supervise(argv, env, deadline, limit, cancel):
    """Own the writing process group and its inherited leases through quiescence."""
    if sys.platform.startswith("linux"):
        # Reap orphaned group members ourselves, including in containers whose
        # PID 1 does not promptly collect children. PR_SET_CHILD_SUBREAPER.
        require(ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) == 0)
    child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True, close_fds=True, env=env)
    streams = [bytearray(), bytearray()]
    try:
        with selectors.DefaultSelector() as reads:
            reads.register(cancel, selectors.EVENT_READ, None)
            for index, stream in enumerate((child.stdout, child.stderr)):
                reads.register(stream, selectors.EVENT_READ, index)
            # Observe exit without reaping: the group leader's PID stays reserved
            # while we stop any workers it left behind.
            while True:
                for key, _ in reads.select(min(0.05, remaining(deadline))):
                    require(key.data is not None, "timeout")
                    chunk = os.read(key.fd, 64 * 1024)
                    if chunk:
                        require(sum(map(len, streams)) + len(chunk) <= limit, "output-limit")
                        streams[key.data].extend(chunk)
                    else:
                        reads.unregister(key.fd)
                if child_exited(child.pid):
                    # The leader is a zombie. End remaining group members before
                    # draining pipes which they may have inherited.
                    with suppress(ProcessLookupError, PermissionError):
                        os.killpg(child.pid, signal.SIGKILL)
                    if len(reads.get_map()) == 1:
                        break
    finally:
        # Darwin reports EPERM for a group containing only a zombie leader.
        # After reaping, prove quiescence even when signaling was denied.
        with suppress(ProcessLookupError, PermissionError):
            os.killpg(child.pid, signal.SIGKILL)
        child.wait()
        child.stdout.close()
        child.stderr.close()
        # No group signals after reaping. The supervisor retains its descriptors
        # if the kernel still reports a worker in this dedicated group.
        while True:
            if sys.platform.startswith("linux"):
                with suppress(ChildProcessError):
                    while os.waitpid(-child.pid, os.WNOHANG)[0]:
                        pass
            try:
                os.killpg(child.pid, 0)
            except ProcessLookupError:
                break
            except PermissionError:
                pass
            time.sleep(0.02)
    require(child.returncode == 0)
    remaining(deadline)
    return streams


def supervisor_main():
    deadline, limit, cancel = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    try:
        raw = sys.stdin.buffer.read(262_145)
        require(len(raw) <= 262_144)
        out, err = supervise(sys.argv[4:], json.loads(raw), deadline, limit, cancel)
    except (CacheError, OSError) as error:
        reason = error.reason if isinstance(error, CacheError) else (
            "permission-denied" if isinstance(error, PermissionError) else "index-unavailable")
        sys.stdout.buffer.write(reason.encode() + b"\n")
        return
    sys.stdout.buffer.write(f"ok {len(out)}\n".encode())
    sys.stdout.buffer.write(out)
    sys.stdout.buffer.write(err)


class ManagedWriter:
    def __init__(self, projection, fds, deadline):
        self.projection = projection
        self.fds = tuple(fd for fd in fds if fd is not None)
        self.deadline = deadline

    def run(self, argv, *, env=None, max_output_bytes=1_048_576):
        require(self.fds and type(max_output_bytes) is int and 0 <= max_output_bytes <= OUTPUT_LIMIT)
        budget = remaining(self.deadline)
        # Leave time for the kernel to stop and reap private writing children.
        stop_at = self.deadline - min(0.15, budget / 8)
        environment = {"PATH": os.defpath, "LC_ALL": "C"}
        provider_env = json.dumps(dict(env) if env is not None else environment).encode()
        require(len(provider_env) <= 262_144)
        cancel_read, cancel_write = os.pipe()
        with descriptor(cancel_read):
            try:
                command = [sys.executable, "-IB", str(Path(__file__).resolve()), str(stop_at),
                           str(max_output_bytes), str(cancel_read), *argv]
                helper = subprocess.Popen(command, cwd=self.projection, pass_fds=(*self.fds, cancel_read),
                                          env=environment, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL, start_new_session=True)
                try:
                    raw, _ = helper.communicate(provider_env, timeout=max(0, stop_at - time.monotonic()))
                except subprocess.TimeoutExpired:
                    # The caller retains its locks until the independent owner
                    # has stopped and reaped every writer. Closing the pipe also
                    # works when the wrapper itself is forcibly terminated.
                    os.close(cancel_write)
                    cancel_write = None
                    helper.communicate()
                    raise CacheError("timeout") from None
            finally:
                if cancel_write is not None:
                    os.close(cancel_write)
        remaining(self.deadline)
        header, separator, body = raw.partition(b"\n")
        require(helper.returncode == 0 and separator)
        if header in {b"timeout", b"output-limit", b"permission-denied", b"index-unavailable"}:
            raise CacheError(header.decode())
        require(re.fullmatch(rb"ok [0-9]+", header) and len(body) <= max_output_bytes)
        length = int(header[3:])
        require(length <= len(body))
        return subprocess.CompletedProcess(argv, 0, body[:length], body[length:])


def check_snapshot(expected, root_fd, common_fd, scope, destination, deadline):
    current = build_snapshot(expected.root, scope, destination, deadline=deadline)
    same_path(expected.root, root_fd)
    if common_fd is not None:
        same_path(expected.common_dir, common_fd)
    require(current == expected, "stale")


def cache_location(root, requested):
    """Validate an external cache location without creating any directories."""
    requested = Path(requested)
    require(requested.is_absolute() and ".." not in requested.parts)
    with directory(root) as root_fd:
        source = verified_directory_path(root_fd)
    for prefix in (requested, *requested.parents):
        try:
            with directory(prefix) as fd:
                location = verified_directory_path(fd) / requested.relative_to(prefix)
            break
        except FileNotFoundError:
            continue
    else:
        raise CacheError("index-unavailable")
    require(not location.is_relative_to(source) and not source.is_relative_to(location))
    require(not any(inspect(p / ".git") is not None for p in (location, *location.parents)))
    return location


def ensure_index(root, scope, cache, release, build, *, deadline, parent_lease_fd=None):
    """Return the stable private projection of a verified complete current generation."""
    try:
        require(valid_hash(release))
        remaining(deadline)
        return _ensure_index(physical_root(root), scope, Path(cache), release, build,
                             deadline, parent_lease_fd)
    except (ScopeError, ReleaseError) as error:
        raise CacheError(error.reason) from None
    except PermissionError:
        raise CacheError("permission-denied") from None
    except (OSError, ValueError, UnicodeError, RecursionError) as error:
        reason = "permission-denied" if getattr(error, "errno", None) == errno.EROFS else "index-unavailable"
        raise CacheError(reason) from None


def _ensure_index(root, scope, cache, release, build, deadline, inherited):
    with ExitStack() as stack:
        root_fd = stack.enter_context(directory(root))
        snapshot = build_snapshot(root, scope, deadline=deadline)
        root_id = physical_id(root_fd)
        require(snapshot.root_identity == tuple(root_id[:2]), "stale")
        same_path(root, root_fd)
        root = snapshot.root
        same_path(root, root_fd)
        cache = cache_location(root, cache)
        common_fd, common_id = None, None
        if snapshot.common_dir is not None:
            common_fd = stack.enter_context(directory(snapshot.common_dir))
            require(not cache.is_relative_to(verified_directory_path(common_fd)))
            common_id = physical_id(common_fd)
            require(snapshot.common_identity == tuple(common_id[:2]), "stale")
        binding = digest_binding(snapshot, root_id, common_id, release)
        entry_path = cache / ("index-" + hashlib.sha256(os.fsencode(root)).hexdigest())

        def lookup():
            cache_directory(cache, False)
            with directory(cache) as store:
                found = open_entry(store, entry_path, root, False)
                if found is None:
                    return None
                with descriptor(found) as entry:
                    private(os.fstat(entry), stat.S_ISDIR)
                    record = read_record(entry, root)
                    return published(entry, entry_path, record, binding, deadline)

        if os.path.lexists(cache):
            ready = lookup()
            if ready is not None:
                check_snapshot(snapshot, root_fd, common_fd, scope, None, deadline)
                remaining(deadline)
                return ready
        lease = stack.enter_context(git_lease(snapshot.common_dir, inherited, deadline))
        # Refresh after waiting before any mutation or publication.
        check_snapshot(snapshot, root_fd, common_fd, scope, None, deadline)
        require(cache_location(root, cache) == cache, "stale")
        cache_directory(cache, True)
        store = stack.enter_context(directory(cache))
        require(verified_directory_path(store) == cache, "stale")
        entry = stack.enter_context(descriptor(open_entry(store, entry_path, root, True)))
        private(os.fstat(entry), stat.S_ISDIR)
        acquire(entry, deadline)
        same_path(entry_path, entry)
        record = read_record(entry, root)
        ready = published(entry, entry_path, record, binding, deadline)
        if ready is not None:
            check_snapshot(snapshot, root_fd, common_fd, scope, None, deadline)
            return ready

        # An unpublished generation is recoverable only under the exclusive
        # locks and after verifying its recorded directory incarnation.
        pending = record["pending"]
        if pending is not None:
            found = generation_dir(entry, pending)
            if found is not None:
                with descriptor(found):
                    # Clear the pointer before removal so interruption is retryable.
                    record["pending"] = None
                    write_record(entry, record)
                    shutil.rmtree(pending["name"], dir_fd=entry)

        name = "gen-" + secrets.token_hex(16)
        os.mkdir(name, 0o700, dir_fd=entry)
        projection = entry_path / name
        gen_fd = stack.enter_context(descriptor(os.open(name, READ_DIR, dir_fd=entry)))
        generation = {"name": name, "id": physical_id(gen_fd)}
        record["pending"] = generation
        write_record(entry, record)
        check_snapshot(snapshot, root_fd, common_fd, scope, projection, deadline)
        writer = ManagedWriter(projection, [lease, entry], deadline)
        try:
            build(projection, writer.run)
        finally:
            writer.fds = ()
        database = database_digest(gen_fd, deadline)
        require(database is not None)
        check_snapshot(snapshot, root_fd, common_fd, scope, None, deadline)
        same_path(projection, gen_fd)
        same_path(entry_path, entry)
        require(read_record(entry, root) == record)
        if lease is not None:
            validate_lease(WriterLease(snapshot.common_dir), lease)
        remaining(deadline)
        record["current"] = {"generation": generation, "binding": binding, "database": database}
        record["pending"] = None
        # The atomic rename commits the result. Check the budget just before
        # that point, then finish durability without retroactively timing out.
        write_record(entry, record, publish_by=deadline)
        return projection


if __name__ == "__main__":
    supervisor_main()
