"""Kernel locks for sessions that write in one repository.

A session shares the compatibility gate and owns its specification and worktree.
The kernel lock alone decides ownership; the text in a lock file only describes it.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from time import monotonic, sleep
from typing import Any, Self
import unicodedata


GATE_DIRECTORY = "orchestrail-delivery"
LOCK_DIRECTORY = "orchestrail-locks"
# A finished specification or task moves to the second directory and keeps its first path as identity.
LOCATIONS = ((Path(".ai/specs"), Path(".ai/specs/completed")), (Path(".ai/tasks/todo"), Path(".ai/tasks/completed")))
# A listing probes with a shared lock, so a busy result is retried before it is reported.
PROBE_SECONDS = 1.0
RETRY_SECONDS = 0.025
ALLOCATION_SECONDS = 30.0
UNKNOWN = "unknown"
HOLDER_LIMIT = 64 * 1024
DESCRIBED = ("pid", "spec", "worktree", "started_at")
STARTED = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z")
LOCK_NAME = re.compile(r"(?:(worktree|spec|integration|ledger)-[0-9a-f]{64}|(allocation))\.lock")


class Blocked(Exception):
    """A required identity, authority, or postcondition is unavailable."""


class LockRefused(Blocked):
    """Another process holds a required lock."""

    def __init__(self, code: str, holder: dict[str, Any], subject: str) -> None:
        spec = "none" if holder["spec"] is None else holder["spec"]
        super().__init__(
            f"delivery already active: {subject} is held (type {holder['type']}, PID {holder['pid']}, "
            f"specification {spec}, worktree {holder['worktree']}, started {holder['started_at']})")
        self.code = code
        self.holder = holder


def spec_identity(value: str) -> str:
    """Return the original path of a specification or task, also for its archived location."""
    path = Path(value)
    for original, archived in LOCATIONS:
        if path.is_relative_to(archived):
            return (original / path.relative_to(archived)).as_posix()
    return path.as_posix()


def spec_locations(identity: str) -> tuple[str, ...]:
    """Return the original and the archived path of an identity."""
    path = Path(identity)
    for original, archived in LOCATIONS:
        if path.is_relative_to(original):
            return identity, (archived / path.relative_to(original)).as_posix()
    return (identity,)


def _folded(name: str) -> str:
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", name).casefold())


def _directory_spelling(directory: Path, path: Path) -> Path:
    """Return a path below a directory with the names that the directories hold.

    Some volumes open one entry under several spellings. A part without an entry stays as it is.
    """
    spelled = Path()
    for part in path.parts:
        parent = directory / spelled
        if os.path.lexists(parent / part) and part not in (names := os.listdir(parent)):
            entry = (parent / part).lstat()
            same = [name for name in names if os.path.lexists(parent / name)
                    and os.path.samestat((parent / name).lstat(), entry)]
            # Hard links share one file, so the name that differs only in spelling comes first.
            part = min(same, key=lambda name: (_folded(name) != _folded(part), name), default=part)
        spelled /= part
    return spelled


def _entry_identity(root: Path, value: str) -> str | None:
    """Return the original path as the directory entry in a checkout spells it, or None without one."""
    identity = Path(spec_identity(value))
    for original, archived in LOCATIONS:
        if identity.is_relative_to(original):
            name = identity.relative_to(original)
            for directory in (original, archived):
                if os.path.lexists(root / directory / name):
                    return spec_identity((original / _directory_spelling(root / directory, name)).as_posix())
    return None


def spec_lock_identity(root: Path, value: str) -> str:
    """Return the identity that sessions lock: the original path as its directory entry spells it.

    An archived file gives the spelling when the original is gone. Without a file the path stays
    as it is.
    """
    return _entry_identity(root, value) or spec_identity(value)


def same_specification(root: Path, value: str, other_root: Path, other: str) -> bool:
    """Tell whether two checkouts name one specification, by directory entry and not by text.

    Without an entry for one of the names, in either checkout, nothing proves that spellings
    which some volumes treat as equal name two files, so they count as one specification.
    """
    left, right = ({entry for place in (root, other_root) if (entry := _entry_identity(place, name))}
                   for name in (value, other))
    if left and right:
        return bool(left & right)
    return _folded(spec_identity(value)) == _folded(spec_identity(other))


def check_directory(path: Path, subject: str) -> None:
    """Refuse a directory that another user can read or that is a link."""
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid():
        raise Blocked(f"{subject} is not private")


def open_private(path: Path, flags: int, subject: str) -> int:
    """Open a regular file that only its owner can use, never through a link."""
    descriptor = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid():
            raise Blocked(f"{subject} is not a private regular file")
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _acquire(descriptor: int, operation: int, seconds: float = PROBE_SECONDS) -> None:
    """Take a lock, or raise BlockingIOError when it stays busy longer than the limit."""
    deadline = monotonic() + seconds
    while True:
        try:
            fcntl.flock(descriptor, operation | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if monotonic() >= deadline:
                raise
            sleep(RETRY_SECONDS)


def _open_gate(common_dir: Path) -> int:
    directory = common_dir / GATE_DIRECTORY
    directory.mkdir(mode=0o700, exist_ok=True)
    check_directory(directory, "delivery record directory")
    return open_private(directory / "lock", os.O_CREAT | os.O_RDWR, "delivery lock")


def exclusive_gate(common_dir: Path) -> int:
    """Hold the compatibility gate exclusively, which excludes every session of any version."""
    descriptor = _open_gate(common_dir)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException as error:
        os.close(descriptor)
        if isinstance(error, BlockingIOError):
            raise Blocked("delivery already active in the Git common directory") from error
        raise
    return descriptor


def _running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except (OSError, OverflowError):
        return False
    return True


def _unknown(kind: str) -> dict[str, Any]:
    return {"type": kind, **dict.fromkeys(DESCRIBED, UNKNOWN)}


def _read_holder(descriptor: int, kind: str) -> dict[str, Any]:
    """Read a holder description, or report unknown fields when it cannot describe the holder."""
    try:
        value = json.loads(os.pread(descriptor, HOLDER_LIMIT, 0))
    except (OSError, ValueError, RecursionError):
        return _unknown(kind)
    if (not isinstance(value, dict) or set(value) != {"type", *DESCRIBED} or value["type"] != kind
            or type(value["pid"]) is not int or value["pid"] <= 0
            or not isinstance(value["spec"], str | None) or not isinstance(value["worktree"], str)
            or not isinstance(value["started_at"], str) or not STARTED.fullmatch(value["started_at"])
            or not _running(value["pid"])):
        return _unknown(kind)
    return value


def _write_holder(descriptor: int, holder: dict[str, Any]) -> None:
    data = json.dumps(holder, sort_keys=True).encode() + b"\n"
    os.ftruncate(descriptor, 0)
    os.pwrite(descriptor, data, 0)


def user_lock_directory() -> Path:
    """Return the lock directory of the user, for a project root that is not a repository."""
    state = Path(os.environ.get("XDG_STATE_HOME", ""))
    return (state if state.is_absolute() else Path.home() / ".local/state") / "orchestrail/locks"


def _take(directory: Path, kind: str, key: str | None, spec: str | None, root: Path,
          seconds: float = PROBE_SECONDS) -> int:
    """Take one exclusive lock and describe its holder, or leave nothing open."""
    directory.parent.mkdir(parents=True, exist_ok=True)
    directory.mkdir(mode=0o700, exist_ok=True)
    check_directory(directory, "session lock directory")
    path = directory / (f"{kind}.lock" if key is None else f"{kind}-{hashlib.sha256(key.encode()).hexdigest()}.lock")
    descriptor = open_private(path, os.O_CREAT | os.O_RDWR, f"{kind} lock")
    try:
        try:
            _acquire(descriptor, fcntl.LOCK_EX, seconds)
        except BlockingIOError as error:
            raise LockRefused(f"{kind}-busy", _read_holder(descriptor, kind), f"the {kind} lock") from error
        _write_holder(descriptor, {
            "type": kind, "pid": os.getpid(), "spec": spec, "worktree": str(root),
            "started_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


class SessionLocks:
    """Hold the locks of one session for its checkouts and optional specification.

    Gates come first, then the specification, then worktrees, each in sorted order, so
    two sessions never wait for each other. A failure releases every lock already taken.
    The specification of a project root that is not a repository is locked for the user.
    A start that has yet to choose its worktree names it later with `own_worktree`.
    After these a session holds either the allocation lock or the integration lock, and a
    ledger lock comes last.
    """

    def __init__(self, checkouts: Iterable[tuple[Path, Path]], *, spec: str | None = None,
                 project: Path | None = None, own_checkouts: bool = True) -> None:
        checkouts = set(checkouts)
        self.common_dirs = sorted({common_dir for _, common_dir in checkouts})
        self.checkouts = sorted(checkouts)
        if not self.checkouts:
            raise ValueError("a session needs a checkout")
        if spec is not None and project is None and len(self.common_dirs) != 1:
            raise ValueError("a specification lock needs one Git common directory or a project root")
        self.project = project
        self.own_checkouts = own_checkouts
        self.spec = None if spec is None else spec_lock_identity(project or self.checkouts[0][0], spec)
        self._descriptors: list[int] = []
        self._allocating = False
        self.integration: int | None = None

    @property
    def gate(self) -> int | None:
        """The descriptor of the first compatibility gate while the locks are held."""
        return self._descriptors[0] if self._descriptors else None

    def __enter__(self) -> Self:
        if self._descriptors:
            raise Blocked("the session locks are already held")
        try:
            for common_dir in self.common_dirs:
                self._share_gate(common_dir)
            if self.spec is not None and self.project is not None:
                self._own(user_lock_directory(), "spec", f"{self.project}\n{self.spec}", self.project)
            elif self.spec is not None:
                root, common_dir = self.checkouts[0]
                self._own(common_dir / LOCK_DIRECTORY, "spec", self.spec, root)
            if self.own_checkouts:
                for root, common_dir in self.checkouts:
                    self._own(common_dir / LOCK_DIRECTORY, "worktree", str(root), root)
        except BaseException:
            self.release()
            raise
        return self

    def __exit__(self, *unused: object) -> None:
        self.release()

    def release(self) -> None:
        self.release_integration()
        while self._descriptors:
            os.close(self._descriptors.pop())

    def own_worktree(self, root: Path) -> None:
        """Own one more worktree of the only repository, which may not exist yet."""
        if not self._descriptors or self.own_checkouts:
            raise Blocked("only a start without a worktree lock can choose its worktree")
        self._own(self.common_dirs[0] / LOCK_DIRECTORY, "worktree", str(root), root)

    @contextmanager
    def allocation(self) -> Iterator[None]:
        """Own the creation of worktrees and shared entries for one short step."""
        if not self._descriptors:
            raise Blocked("an allocation lock needs the session locks")
        if self.integration is not None:
            raise Blocked("a session that holds the integration lock cannot take the allocation lock")
        root, common_dir = self.checkouts[0]
        descriptor = _take(common_dir / LOCK_DIRECTORY, "allocation", None, self.spec, root, ALLOCATION_SECONDS)
        self._allocating = True
        try:
            yield
        finally:
            self._allocating = False
            os.close(descriptor)

    def acquire_integration(self, origin: str, base: str) -> None:
        """Own merges into one base branch until the release, with a single attempt."""
        if not self._descriptors:
            raise Blocked("an integration lock needs the session locks")
        if self._allocating:
            raise Blocked("a session that holds the allocation lock cannot take the integration lock")
        if self.integration is None:
            root, common_dir = self.checkouts[0]
            self.integration = _take(common_dir / LOCK_DIRECTORY, "integration", f"{origin}\n{base}", self.spec, root)

    def release_integration(self) -> None:
        if self.integration is not None:
            os.close(self.integration)
            self.integration = None

    @contextmanager
    def ledger(self, name: str) -> Iterator[None]:
        """Own one shared ledger for a single request, after every other lock.

        Sessions of several worktrees write the same ledger, so the caller reads it,
        decides and replaces it inside this block.
        """
        if not self._descriptors:
            raise Blocked("a ledger lock needs the session locks")
        root, common_dir = self.checkouts[0]
        descriptor = _take(common_dir / LOCK_DIRECTORY, "ledger", name, self.spec, root)
        try:
            yield
        finally:
            os.close(descriptor)

    def _share_gate(self, common_dir: Path) -> None:
        descriptor = _open_gate(common_dir)
        self._descriptors.append(descriptor)
        try:
            _acquire(descriptor, fcntl.LOCK_SH)
        except BlockingIOError as error:
            path = common_dir / GATE_DIRECTORY / "lock"
            raise LockRefused("legacy-session-active", _unknown("gate"), f"the compatibility gate {path}") from error

    def _own(self, directory: Path, kind: str, key: str, root: Path) -> None:
        self._descriptors.append(_take(directory, kind, key, self.spec, root))


def held_locks(common_dir: Path) -> list[dict[str, Any]]:
    """List held locks without a write. A gate that only sessions share is not listed."""
    paths = []
    gate = common_dir / GATE_DIRECTORY / "lock"
    if gate.exists() or gate.is_symlink():
        paths.append(("gate", gate))
    directory = common_dir / LOCK_DIRECTORY
    if directory.exists() or directory.is_symlink():
        check_directory(directory, "session lock directory")
        for path in sorted(directory.iterdir()):
            match = LOCK_NAME.fullmatch(path.name)
            if match:
                paths.append((match[1] or match[2], path))
    held = []
    for kind, path in paths:
        descriptor = open_private(path, os.O_RDONLY, f"{kind} lock")
        try:
            fcntl.flock(descriptor, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            holder = _unknown(kind) if kind == "gate" else _read_holder(descriptor, kind)
            held.append({"type": kind, "holder": holder})
        finally:
            os.close(descriptor)
    return held
