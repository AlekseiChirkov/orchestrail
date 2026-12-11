"""Provision a pinned CodeGraph Unix bundle in caller-authorized private storage.

Pass an absolute, physical cache path outside the checkouts and an absolute monotonic
deadline. An optional trusted fetch(url, deadline) returns a binary stream and must
honor that deadline. This module never invokes code from a bundle.
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
import errno
import fcntl
import gzip
import hashlib
import io
import math
import os
from pathlib import Path
import platform
import posixpath
import re
import selectors
import shutil
import stat
import subprocess
import tarfile
import tempfile
import time
from typing import BinaryIO
import zlib


VERSION = "1.6.7"
PINNED_SHA256 = {
    "darwin-arm64": "76ed0835ec605ee7c3542325c33af358e53f75db9280eae1eea6636f62f7542e",
    "darwin-x64": "7948dfea4a74d63bfb68c700091de89dbd372e76c47ba9ce56fecb021afa430e",
    "linux-arm64": "bc1628a1c1aed58db08976fcbf7f297c9a166b6a112c09ca08c588549c4e4dec",
    "linux-x64": "55910bef8053997c5ffd0224e87d6543a498f0ad7ac320458fb33df662217a16",
}
MAX_DOWNLOAD_BYTES = 256 << 20
MAX_UNPACKED_BYTES = 1 << 30
MAX_ENTRIES = 100_000
CHUNK = 256 << 10
Fetch = Callable[[str, float], BinaryIO]


class ReleaseError(Exception):
    """A bounded, public unavailable reason for the navigation protocol."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Release:
    platform: str
    version: str
    url: str
    sha256: str


def release_for(system: str, machine: str) -> Release:
    arch = {"aarch64": "arm64", "arm64": "arm64", "x86_64": "x64", "x64": "x64"}.get(machine.lower())
    key = f"{system.lower()}-{arch}"
    if key not in PINNED_SHA256:
        raise ReleaseError("cli-unavailable")
    url = f"https://github.com/colbymchenry/codegraph/releases/download/v{VERSION}/codegraph-{key}.tar.gz"
    return Release(key, VERSION, url, PINNED_SHA256[key])


def remaining(deadline: float, reason: str = "timeout") -> float:
    seconds = deadline - time.monotonic()
    if not math.isfinite(seconds) or seconds <= 0:
        raise ReleaseError(reason)
    return seconds


def private_directory(path: Path, *, create: bool = False) -> None:
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ReleaseError("permission-denied")


def cache_directory(cache: Path, create: bool) -> None:
    if not cache.is_absolute() or ".." in cache.parts or cache == cache.parent:
        raise ReleaseError("permission-denied")
    for path in reversed(cache.parents):
        try:
            info = path.lstat()
        except FileNotFoundError:
            if not create:
                raise
            private_directory(path, create=True)
            continue
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid not in {0, os.getuid()}
                or (info.st_mode & 0o022 and not (info.st_uid == 0 and info.st_mode & stat.S_ISVTX))):
            raise ReleaseError("permission-denied")
    private_directory(cache, create=create)


@contextmanager
def release_lock(path: Path, deadline: float, create: bool) -> Iterator[None]:
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags | (os.O_CREAT if create else 0), 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_nlink != 1):
            raise ReleaseError("permission-denied")
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                time.sleep(min(0.025, remaining(deadline, "busy")))
                remaining(deadline, "busy")
        remaining(deadline)
        yield
    finally:
        os.close(fd)
    # A successful caller returns only after the last verification and lock release.
    remaining(deadline)


def network_chunks(url: str, deadline: float) -> Generator[bytes, None, None]:
    """Limit even DNS, redirects and a trickling peer to the total budget."""
    curl = shutil.which("curl", path=os.defpath)
    if not curl:
        raise ReleaseError("cli-unavailable")
    args = [curl, "--disable", "--fail", "--silent", "--write-out", "%{stderr}%{http_code}",
            "--location", "--max-redirs", "5",
            "--proto", "=https", "--proto-redir", "=https", "--max-time",
            str(remaining(deadline)), "--", url]
    # Keep normal network policy, without enabling curl config, tracing or TLS key logs.
    env = {k: v for k, v in os.environ.items() if k.lower() in
           {"https_proxy", "all_proxy", "no_proxy", "ssl_cert_file", "ssl_cert_dir"}}
    with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env) as proc:
        try:
            assert proc.stdout is not None
            with selectors.DefaultSelector() as ready:
                ready.register(proc.stdout, selectors.EVENT_READ)
                while ready.select(remaining(deadline)):
                    chunk = os.read(proc.stdout.fileno(), CHUNK)
                    if not chunk:
                        break
                    yield chunk
            status = proc.wait(timeout=remaining(deadline))
            if status:
                assert proc.stderr is not None
                if proc.stderr.read(4) in {b"401", b"403", b"407"}:
                    raise ReleaseError("permission-denied")
                raise ReleaseError("timeout" if status == 28 else "cli-unavailable")
        finally:
            if proc.poll() is None:
                proc.kill()


def download(spec: Release, dest: Path, deadline: float, fetch: Fetch | None) -> None:
    @contextmanager
    def source() -> Iterator[Iterator[bytes]]:
        if fetch is None:
            with closing(network_chunks(spec.url, deadline)) as chunks:
                yield chunks
        else:
            with fetch(spec.url, deadline) as stream:
                yield iter(lambda: stream.read(CHUNK), b"")

    with dest.open("xb") as out, source() as chunks:
        os.fchmod(out.fileno(), 0o600)
        digest = hashlib.sha256()
        size = 0
        for data in chunks:
            remaining(deadline)
            size += len(data)
            if size > MAX_DOWNLOAD_BYTES:
                raise ReleaseError("integrity-failed")
            digest.update(data)
            out.write(data)
    remaining(deadline)
    if digest.hexdigest() != spec.sha256:
        raise ReleaseError("integrity-failed")


@dataclass(frozen=True)
class Entry:
    kind: str
    mode: int
    value: str = ""  # SHA-256 for regular files, canonical relative target for aliases.
    size: int = 0


DIRECTORY = Entry("directory", 0o700)


def contents(source: BinaryIO, deadline: float, dest: BinaryIO | None = None,
             *, limit: int | None = None) -> str:
    digest = hashlib.sha256()
    size = 0
    while True:
        remaining(deadline)
        chunk = source.read(CHUNK)
        if not chunk:
            return digest.hexdigest()
        size += len(chunk)
        if limit is not None and size > limit:
            raise ReleaseError("integrity-failed")
        digest.update(chunk)
        if dest is not None:
            dest.write(chunk)


@contextmanager
def authenticated_bundle(source: BinaryIO, spec: Release, deadline: float) -> Iterator[io.BytesIO]:
    """Give the parser a private copy of the exact compressed bytes verified against the pin."""
    with io.BytesIO() as verified:
        if contents(source, deadline, verified, limit=MAX_DOWNLOAD_BYTES) != spec.sha256:
            raise ReleaseError("integrity-failed")
        remaining(deadline)
        verified.seek(0)
        yield verified


class TarInput:
    """Bound decompressed tar metadata and padding as well as regular file payloads."""

    def __init__(self, source: BinaryIO, deadline: float):
        self.source = source
        self.deadline = deadline
        self.total = 0

    def read(self, size: int) -> bytes:
        remaining(self.deadline)
        data = self.source.read(min(size, CHUNK))
        self.total += len(data)
        if self.total > MAX_UNPACKED_BYTES + (128 << 20):
            raise ReleaseError("integrity-failed")
        return data


def inventory(bundle: BinaryIO, spec: Release, deadline: float, dest: Path | None) -> dict[str, Entry]:
    """Read only authenticated regular members. Create checked aliases after all files."""
    prefix = f"codegraph-{spec.platform}"
    entries: dict[str, Entry] = {}
    seen: set[str] = set()
    links: dict[str, str] = {}
    total = 0

    def directory(name: str) -> None:
        if name and name not in entries:
            if len(entries) >= MAX_ENTRIES:
                raise ReleaseError("integrity-failed")
            directory(posixpath.dirname(name))
            entries[name] = DIRECTORY
            if dest is not None:
                (dest / name).mkdir(mode=0o700)
        if name and entries[name] != DIRECTORY:
            raise ReleaseError("integrity-failed")

    with (
        authenticated_bundle(bundle, spec, deadline) as verified,
        gzip.GzipFile(fileobj=verified) as gz,
        tarfile.open(fileobj=TarInput(gz, deadline), mode="r|", bufsize=CHUNK) as archive,
    ):
        for item in archive:
            remaining(deadline)
            parts = item.name.split("/")
            if (parts[0] != prefix or len(parts) > 128 or len(item.name) > 4096
                    or any(p in {"", ".", ".."} for p in parts)
                    or item.name in seen or len(seen) >= MAX_ENTRIES):
                raise ReleaseError("integrity-failed")
            seen.add(item.name)
            name = "/".join(parts[1:])
            if item.isdir():
                directory(name)
                continue
            if not name or name in entries:
                raise ReleaseError("integrity-failed")
            directory(posixpath.dirname(name))
            if item.issym() or item.islnk():
                if item.issym():
                    target = posixpath.join(posixpath.dirname(name), item.linkname)
                else:
                    if not item.linkname.startswith(prefix + "/"):
                        raise ReleaseError("integrity-failed")
                    target = item.linkname[len(prefix) + 1:]
                target = posixpath.normpath(target)
                if target in {".", ".."} or target.startswith(("../", "/")):
                    raise ReleaseError("integrity-failed")
                links[name] = target
                entries[name] = Entry("link", 0)
                continue
            if item.type not in {tarfile.REGTYPE, tarfile.AREGTYPE} or item.sparse is not None or item.size < 0:
                raise ReleaseError("integrity-failed")
            total += item.size
            if total > MAX_UNPACKED_BYTES:
                raise ReleaseError("integrity-failed")
            mode = 0o700 if item.mode & 0o111 else 0o600
            source = archive.extractfile(item)
            if source is None:
                raise ReleaseError("integrity-failed")
            with source:
                if dest is None:
                    digest = contents(source, deadline)
                else:
                    with (dest / name).open("xb") as out:
                        os.fchmod(out.fileno(), mode)
                        digest = contents(source, deadline, out)
            entries[name] = Entry("file", mode, digest, item.size)

    for name, target in links.items():
        remaining(deadline)
        if target not in entries or entries[target].kind != "file":
            raise ReleaseError("integrity-failed")
        relative = posixpath.relpath(target, posixpath.dirname(name))
        entries[name] = Entry("link", 0, relative)
        if dest is not None:
            (dest / name).symlink_to(relative)
    for name in ("node", "bin/codegraph", "lib/dist/bin/codegraph.js", "lib/package.json"):
        expected = entries.get(name)
        executable = name in {"node", "bin/codegraph"}
        if expected is None or expected.kind != "file" or (executable and expected.mode != 0o700):
            raise ReleaseError("integrity-failed")
    return entries


def read_private(path: Path) -> BinaryIO:
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_mode & 0o077 or info.st_nlink != 1):
        raise ReleaseError("integrity-failed")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    if not os.path.samestat(info, os.fstat(fd)):
        os.close(fd)
        raise ReleaseError("integrity-failed")
    return os.fdopen(fd, "rb")


def verify_tree(root: Path, expected: dict[str, Entry], deadline: float) -> None:
    private_directory(root)
    seen = 0

    def visit(parent: Path) -> None:
        nonlocal seen
        with os.scandir(parent) as files:
            for file in files:
                remaining(deadline)
                path = Path(file.path)
                entry = expected.get(path.relative_to(root).as_posix())
                info = file.stat(follow_symlinks=False)
                if entry is None or info.st_uid != os.getuid():
                    raise ReleaseError("integrity-failed")
                seen += 1
                if entry.kind == "link":
                    if not stat.S_ISLNK(info.st_mode) or os.readlink(path) != entry.value:
                        raise ReleaseError("integrity-failed")
                    continue
                if stat.S_IMODE(info.st_mode) != entry.mode:
                    raise ReleaseError("integrity-failed")
                if entry == DIRECTORY:
                    if not stat.S_ISDIR(info.st_mode):
                        raise ReleaseError("integrity-failed")
                    visit(path)
                else:
                    if not stat.S_ISREG(info.st_mode) or info.st_size != entry.size:
                        raise ReleaseError("integrity-failed")
                    with read_private(path) as source:
                        if contents(source, deadline) != entry.value:
                            raise ReleaseError("integrity-failed")

    visit(root)
    if seen != len(expected):
        raise ReleaseError("integrity-failed")


def recovered_archive(partials: list[Path], dest: Path, spec: Release, deadline: float) -> bool:
    """Use a complete pinned bundle from an interrupted owner, without taking over its tree."""
    for partial in partials:
        remaining(deadline)
        try:
            private_directory(partial)
            with read_private(partial / "bundle.tar.gz") as source:
                if os.fstat(source.fileno()).st_size > MAX_DOWNLOAD_BYTES:
                    continue
                with dest.open("xb") as out:
                    os.fchmod(out.fileno(), 0o600)
                    try:
                        checksum = contents(source, deadline, out, limit=MAX_DOWNLOAD_BYTES)
                    except ReleaseError:
                        dest.unlink()
                        raise
                if checksum == spec.sha256:
                    return True
                dest.unlink()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except ReleaseError as error:
            if error.reason == "timeout":
                raise
    return False


def existing(generation: Path, spec: Release, deadline: float) -> Path:
    private_directory(generation)
    with os.scandir(generation) as items:
        for item in items:
            if item.name not in {"payload", "bundle.tar.gz"}:
                raise ReleaseError("integrity-failed")
    with read_private(generation / "bundle.tar.gz") as bundle:
        entries = inventory(bundle, spec, deadline, None)
    verify_tree(generation / "payload", entries, deadline)
    return generation / "payload/bin/codegraph"


def ensure_release(cache: Path, *, deadline: float, allow_download: bool,
                   system: str | None = None, machine: str | None = None, fetch: Fetch | None = None) -> Path:
    """Return the verified launcher or raise ReleaseError carrying its protocol reason."""
    remaining(deadline)
    spec = release_for(system or platform.system(), machine or platform.machine())
    cache = Path(cache)
    releases = cache / f"codegraph-{VERSION}-{spec.platform}"
    try:
        cache_directory(cache, allow_download)
        private_directory(releases, create=allow_download)
        with release_lock(releases / "install.lock", deadline, allow_download):
            latest = 0
            partials = []
            with os.scandir(releases) as items:
                for item in items:
                    remaining(deadline)
                    if re.fullmatch(r"generation-[0-9]{12}", item.name):
                        latest = max(latest, int(item.name[11:]))
                    elif re.fullmatch(r"\.partial-[a-z0-9_]{8}", item.name) and len(partials) < 16:
                        partials.append(Path(item.path))
            if latest:
                try:
                    published = releases / f"generation-{latest:012}"
                    private_directory(published)
                    return existing(published / "installed", spec, deadline)
                except ReleaseError as error:
                    if error.reason != "integrity-failed" or not allow_download:
                        raise
                except FileNotFoundError:
                    if not allow_download:
                        raise ReleaseError("integrity-failed") from None
            if not allow_download:
                raise ReleaseError("permission-denied")
            # A killed writer leaves at most an unpublished private directory. Never
            # delete another invocation's files, including unrecognized partial data.
            if latest >= 999_999_999_999:
                raise ReleaseError("integrity-failed")
            generation = releases / f"generation-{latest + 1:012}"
            with tempfile.TemporaryDirectory(prefix=".partial-", dir=releases) as stage:
                staging = Path(stage)
                archive_path = staging / "bundle.tar.gz"
                if not recovered_archive(partials, archive_path, spec, deadline):
                    try:
                        download(spec, archive_path, deadline, fetch)
                    except (ConnectionError, ReleaseError) as error:
                        if latest and (isinstance(error, ConnectionError) or error.reason == "cli-unavailable"):
                            raise ReleaseError("integrity-failed") from None
                        raise
                payload = staging / "payload"
                payload.mkdir(mode=0o700)
                with read_private(archive_path) as bundle:
                    expected = inventory(bundle, spec, deadline, payload)
                verify_tree(payload, expected, deadline)
                remaining(deadline)
                # Claim a new name exclusively. POSIX rename alone could replace an
                # unrelated empty directory that appeared after our initial scan.
                generation.mkdir(mode=0o700)
                remaining(deadline)
                staging.rename(generation / "installed")
            return generation / "installed/payload/bin/codegraph"
    except (subprocess.TimeoutExpired, TimeoutError):
        raise ReleaseError("timeout") from None
    except (tarfile.TarError, gzip.BadGzipFile, EOFError, UnicodeError, zlib.error, FileExistsError):
        raise ReleaseError("integrity-failed") from None
    except OSError as error:
        denied = {errno.EACCES, errno.EPERM, errno.EROFS, errno.ELOOP, errno.ENOTDIR}
        if isinstance(error, PermissionError) or error.errno in denied:
            raise ReleaseError("permission-denied") from None
        if isinstance(error, FileNotFoundError) and not allow_download:
            raise ReleaseError("permission-denied") from None
        raise ReleaseError("cli-unavailable") from None
