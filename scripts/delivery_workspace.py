"""Worktrees for specifications: their records, creation, adoption and setup results.

A workspace record is the only authority for the worktree of a specification. Its writer holds
the specification lock, so a decision that reads the record stays valid until it is replaced.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from fnmatch import fnmatchcase
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from time import sleep
from typing import Any

from delivery_locks import GATE_DIRECTORY, SessionLocks, spec_identity, spec_lock_identity, spec_locations
from delivery_state import (
    OID, RECORD_LIMIT, TIMESTAMP, Blocked, Work, check_spec, check_spelling, dirty_paths, git, git_bytes,
    is_unresolved, load_filed_record, refuse_overlap, replace_durably, repository, require_visible_index,
    session_spec, specification, touches_specification, upstream_tip, working_repository,
)


WORKSPACE_DIRECTORY = "orchestrail-worktrees"
WORKTREES = ".worktrees"
EXCLUDED = f"/{WORKTREES}/"
RUNBOOK = ".ai/context/runbook.md"
STATES = ("intended", "ready", "removed")
FIELDS = {"schema_version", "spec", "base", "base_tip", "state", "path", "home_branch", "created_by_run",
          "created_at", "removed_at", "setup"}
DIGEST = re.compile(r"[0-9a-f]{64}")
PROTECTED = ("main", "master", "release/*")
UNCONFIGURED = "environment: not configured"
# A fetch can need the credentials helper of the owner; other Git variables could redirect a command.
TRANSPORT = {"GIT_SSH", "GIT_SSH_COMMAND", "GIT_SSH_VARIANT", "GIT_ASKPASS", "GIT_PROXY_COMMAND"}
WRITE_SECONDS = 600
# Ignored dependency trees can be large.
LISTING_SECONDS = 120
FETCH_ATTEMPTS = 4
FETCH_PAUSE = 0.2


class WorkspaceRefused(Blocked):
    """A start stops for a cause that callers recognize by its code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


def change(root: Path, *arguments: str) -> None:
    """Run one Git command that writes, without hooks and without a prompt."""
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("GIT_") or key in TRANSPORT}
    environment.update({"GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"})
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", *arguments],
            env=environment, stdin=subprocess.DEVNULL, capture_output=True, check=False, timeout=WRITE_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Blocked(f"Git command unavailable ({arguments[0]})") from error
    if result.returncode:
        # The output can name a remote address with credentials, so it is not repeated.
        raise Blocked(f"Git command failed ({arguments[0]})")


def timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# Workspace records


def workspace_name(identity: str) -> str:
    return f"{hashlib.sha256(identity.encode()).hexdigest()}.json"


def valid_setup(value: Any) -> bool:
    return (isinstance(value, dict) and set(value) == {"command_sha256", "exit_code", "finished_at"}
            and isinstance(value["command_sha256"], str) and DIGEST.fullmatch(value["command_sha256"]) is not None
            and type(value["exit_code"]) is int
            and isinstance(value["finished_at"], str) and TIMESTAMP.fullmatch(value["finished_at"]) is not None)


def valid_workspace(value: Any, name: str) -> bool:
    if not isinstance(value, dict) or set(value) != FIELDS or value["schema_version"] != 1:
        return False
    texts = ("spec", "base", "base_tip", "path", "home_branch", "created_at")
    if not all(isinstance(value[key], str) for key in texts):
        return False
    ended = value["removed_at"]
    return (workspace_name(value["spec"]) == name and value["state"] in STATES
            and OID.fullmatch(value["base_tip"]) is not None and Path(value["path"]).is_absolute()
            and type(value["created_by_run"]) is bool and TIMESTAMP.fullmatch(value["created_at"]) is not None
            and (value["state"] == "removed") == (ended is not None)
            and (ended is None or isinstance(ended, str) and TIMESTAMP.fullmatch(ended) is not None)
            and (value["setup"] is None or valid_setup(value["setup"])))


def read_workspace(path: Path) -> dict[str, Any] | None:
    """Read one workspace record, or return None when there is none."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as error:
        raise Blocked(f"unreadable workspace record: {path.name}") from error
    try:
        with os.fdopen(descriptor, "rb") as stream:
            regular = stat.S_ISREG(os.fstat(stream.fileno()).st_mode)
            value = json.loads(stream.read(RECORD_LIMIT)) if regular else None
    except (OSError, ValueError, RecursionError) as error:
        raise Blocked(f"unreadable workspace record: {path.name}") from error
    if not valid_workspace(value, path.name):
        raise Blocked(f"invalid workspace record: {path.name}")
    return value


def load_workspace(common_dir: Path, identity: str) -> dict[str, Any] | None:
    return read_workspace(common_dir / WORKSPACE_DIRECTORY / workspace_name(identity))


def save_workspace(common_dir: Path, record: dict[str, Any]) -> dict[str, Any]:
    directory = common_dir / WORKSPACE_DIRECTORY
    directory.mkdir(mode=0o700, exist_ok=True)
    replace_durably(directory / workspace_name(record["spec"]), (json.dumps(record, sort_keys=True) + "\n").encode())
    return record


def other_workspaces(common_dir: Path, identity: str) -> Iterator[dict[str, Any] | None]:
    """Yield the records of other specifications, and None for a damaged one."""
    for path in sorted((common_dir / WORKSPACE_DIRECTORY).glob("*.json")):
        if path.name != workspace_name(identity):
            try:
                yield read_workspace(path)
            except Blocked:
                yield None


def workspace_for_delivery(common_dir: Path, identity: str, root: Path) -> str | None:
    """Return the name of the workspace record that a delivery in this checkout belongs to."""
    record = load_workspace(common_dir, identity)
    if record is None or record["state"] == "removed":
        return None
    name = workspace_name(identity)
    if record["state"] != "ready":
        raise Blocked(f"the workspace record {name} describes an unfinished worktree at {record['path']}")
    if record["path"] != str(root):
        raise Blocked(f"the workspace record {name} names another checkout: {record['path']}")
    return name


# Setup


def setup_command(root: Path) -> str | None:
    """Return the setup command that the runbook of a worktree configures, without guessing one."""
    path = root / RUNBOOK
    try:
        if path.resolve(strict=True) != path or not path.is_file():
            return None
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return None
    commands, inside = [], False
    for line in lines:
        if re.match(r"##? ", line):
            inside = line.rstrip() == "## Commands"
        elif inside and (match := re.fullmatch(r"setup:(.*)", line)):
            commands.append(match[1].strip())
    # The template describes the command in angle brackets, and an owner may write "(none ...)".
    if len(commands) != 1 or not commands[0] or commands[0].startswith(("<", "(none")):
        return None
    return commands[0]


def setup_report(record: dict[str, Any]) -> dict[str, Any] | None:
    command = setup_command(Path(record["path"]))
    if command is None:
        return None
    expected = hashlib.sha256(command.encode()).hexdigest()
    result = record["setup"]
    done = result is not None and result["command_sha256"] == expected and result["exit_code"] == 0
    return {"command": command, "command_sha256": expected, "required": not done}


def record_setup(common_dir: Path, identity: str | None, root: Path, request: dict[str, Any]) -> dict[str, Any]:
    """Store the result of a setup command in the workspace record of this session."""
    if identity is None or workspace_for_delivery(common_dir, identity, root) is None:
        raise Blocked("a setup result needs the worktree of a specification")
    result = {key: value for key, value in request.items() if key != "action"} | {"finished_at": timestamp()}
    if "finished_at" in request or not valid_setup(result):
        raise Blocked("a setup result needs only command_sha256 and an integer exit_code")
    save_workspace(common_dir, {**load_workspace(common_dir, identity), "setup": result})
    return result


def require_setup(common_dir: Path, identity: str) -> None:
    """Refuse development after a failed setup until a later run succeeds."""
    record = load_workspace(common_dir, identity)
    if record is not None and record["state"] == "ready" and record["setup"] and record["setup"]["exit_code"]:
        raise Blocked(f"the setup command failed with exit code {record['setup']['exit_code']}; "
                      "development needs a successful setup")


# Repository facts


def registrations(root: Path) -> list[dict[str, str]]:
    """List the worktrees that Git knows, the main one first."""
    entries: list[dict[str, str]] = []
    for row in git(root, "worktree", "list", "--porcelain", "-z").split("\0"):
        key, _, value = row.partition(" ")
        if key == "worktree":
            entries.append({"path": value})
        elif key:
            entries[-1][key] = value
    return entries


def registration(root: Path, path: Path) -> dict[str, str] | None:
    return next((entry for entry in registrations(root) if entry["path"] == str(path)), None)


def branch_tip(root: Path, branch: str) -> str | None:
    rows = git(root, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads").splitlines()
    return dict(row.split(" ") for row in rows).get(f"refs/heads/{branch}")


def is_ancestor(root: Path, older: str, newer: str) -> bool:
    try:
        git(root, "merge-base", "--is-ancestor", older, newer)
    except Blocked:
        return False
    return True


def protected_patterns(root: Path) -> list[str]:
    """Return the protected branch names, with the default branch of origin when it is known."""
    patterns = list(PROTECTED)
    for row in git(root, "config", "--list", "-z").split("\0"):
        key, _, value = row.partition("\n")
        if key == "orchestrail.protectedbranch" and value:
            patterns.append(value)
    default = git(root, "for-each-ref", "--format=%(symref)", "refs/remotes/origin/HEAD")
    if default:
        patterns.append(default.removeprefix("refs/remotes/origin/"))
    return patterns


def environment_files(main: Path) -> list[str]:
    """Name the ignored environment files of the main checkout, without reading them."""
    names = os.fsdecode(git_bytes(main, "ls-files", "--others", "--ignored", "--exclude-standard", "-z",
                                  timeout=LISTING_SECONDS)).split("\0")
    return sorted(name for name in names
                  if Path(name).name.startswith(".env") and Path(name).parts[0] != WORKTREES
                  and not name.endswith("/"))


def exclude_worktrees(common_dir: Path) -> None:
    """Hide the worktree directory from the main checkout and keep the other entries."""
    path = (common_dir / "info/exclude").resolve()
    path.parent.mkdir(exist_ok=True)
    try:
        content, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        content, mode = b"", 0o644
    if EXCLUDED.encode() not in content.splitlines():
        separator = b"\n" if content and not content.endswith(b"\n") else b""
        replace_durably(path, content + separator + EXCLUDED.encode() + b"\n", mode)


def workspace_stem(root: Path, identity: str) -> str:
    """Return the name that a specification or task gives to its worktree and home branch."""
    path = Path(identity)
    if path.is_relative_to(".ai/specs") and path.suffix == ".md":
        stem = path.stem
    elif path.parent == Path(".ai/tasks/todo"):
        stem = path.name
    else:
        raise Blocked(f"a worktree needs a specification file or a task directory: {identity}")
    try:
        git(root, "check-ref-format", "--branch", f"spec/{stem}")
    except Blocked as error:
        raise Blocked(f"the name cannot be a branch: spec/{stem}") from error
    return stem


@dataclass
class Provisioning:
    """One start for a specification. The caller holds its specification lock."""

    root: Path
    main: Path
    common_dir: Path
    identity: str
    base: str
    locks: SessionLocks

    def __post_init__(self) -> None:
        self.stem = workspace_stem(self.root, self.identity)
        self.branch = f"spec/{self.stem}"
        self.target = self.main / WORKTREES / self.stem
        self.warnings: list[str] = []

    def run(self, recreate: Path | None) -> tuple[dict[str, Any], bool]:
        """Return the workspace record and whether this start created its worktree."""
        record = load_workspace(self.common_dir, self.identity)
        if recreate is not None:
            return self.recreate(record, recreate), True
        if record is None or record["state"] == "removed":
            return self.start(record)
        if record["base"] != self.base:
            raise Blocked(f"the recorded worktree {record['path']} belongs to the base {record['base']}, "
                          f"not to {self.base}")
        if record["state"] == "ready":
            path = Path(record["path"])
            if not path.is_dir():
                raise Blocked(f"the recorded worktree is missing: {path}; name its path with --recreate to "
                              "create it again")
            if working_repository(path) != (path, self.common_dir):
                raise Blocked(f"the recorded path is no worktree of this repository: {path}")
            return record, False
        return self.complete(record)

    # A new lifecycle

    def start(self, ended: dict[str, Any] | None) -> tuple[dict[str, Any], bool]:
        self.refuse_existing_delivery()
        tip = self.fetch()
        self.check_base(tip)
        if self.adoptable(tip):
            self.locks.own_worktree(self.root)
            if self.adoptable(tip):
                return self.adopt(tip), False
            raise Blocked(f"the checkout changed during the start: {self.root}")
        self.check_specification(tip)
        self.locks.own_worktree(self.target)
        return self.create(tip, ended), True

    def refuse_existing_delivery(self) -> None:
        """A delivery that began without a worktree continues in the checkout it recorded."""
        work = Work("start", self.root, self.identity)
        for path in sorted((self.common_dir / GATE_DIRECTORY).glob("*.json")):
            record = load_filed_record(path)
            if ("abandonment" not in record and (record["stage"] != "complete" or is_unresolved(record))
                    and touches_specification(work, record)):
                raise Blocked(f"the specification has a delivery in another checkout: {record.get('root')}")

    def fetch(self) -> str:
        reference = f"refs/remotes/origin/{self.base}"
        if self.base.startswith("-"):
            raise Blocked("invalid base branch")
        git(self.root, "check-ref-format", "--branch", self.base)
        for attempt in range(1, FETCH_ATTEMPTS + 1):
            try:
                change(self.main, "fetch", "-q", "--no-tags", "--no-prune", "--no-write-fetch-head", "--no-auto-gc",
                       "--no-recurse-submodules", "--refmap=", "origin", f"+refs/heads/{self.base}:{reference}")
                break
            except Blocked as error:
                # Git refuses one of two simultaneous updates of a reference.
                if attempt == FETCH_ATTEMPTS:
                    raise Blocked(f"cannot fetch the base {self.base} from origin") from error
                sleep(attempt * FETCH_PAUSE)
        return git(self.root, "rev-parse", "--verify", f"{reference}^{{commit}}")

    def check_base(self, tip: str) -> None:
        entries = {}
        for row in git(self.root, "ls-tree", "-z", tip).split("\0"):
            fields, _, name = row.partition("\t")
            entries[name] = fields
        if " tree " not in entries.get(".ai", ""):
            raise WorkspaceRefused("knowledge-untracked", f"the base {self.base} does not track .ai/, so a worktree "
                                   "would lack it; use --in-place")
        if any(name.casefold() == WORKTREES for name in entries):
            raise Blocked(f"the base {self.base} tracks {WORKTREES}/, which has to stay free for worktrees")

    def check_specification(self, tip: str) -> None:
        """Stop when a checkout holds a specification that the new worktree would lack."""
        locations = spec_locations(self.identity)
        if any(git_bytes(self.root, "ls-tree", tip, "--", location) for location in locations):
            return
        for checkout in (self.root, self.main):
            for location in locations:
                if os.path.lexists(checkout / location):
                    raise Blocked(f"the base {self.base} lacks {location}, which exists only in {checkout}; "
                                  "commit it to the base or draft it in its worktree")

    def check_target(self) -> None:
        directory = self.target.parent
        if directory.is_symlink() or directory.exists() and not directory.is_dir():
            raise Blocked(f"{directory} is not a directory of this checkout")
        if os.path.lexists(self.target) or registration(self.main, self.target) is not None:
            raise Blocked(f"the worktree path is already in use: {self.target}")

    def check_branch(self) -> None:
        """Refuse a home branch that exists or that another branch name prevents."""
        wanted = self.branch.casefold()
        for name in git(self.root, "for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads").splitlines():
            other = name.casefold()
            if other == wanted or wanted.startswith(f"{other}/") or other.startswith(f"{wanted}/"):
                raise Blocked(f"the home branch {self.branch} is not free: the branch {name} exists")

    def record(self, state: str, path: Path, tip: str, *, created: bool) -> dict[str, Any]:
        return save_workspace(self.common_dir, {
            "schema_version": 1, "spec": self.identity, "base": self.base, "base_tip": tip, "state": state,
            "path": str(path), "home_branch": self.branch, "created_by_run": created, "created_at": timestamp(),
            "removed_at": None, "setup": None})

    def create(self, tip: str, ended: dict[str, Any] | None) -> dict[str, Any]:
        with self.locks.allocation():
            self.check_target()
            previous = branch_tip(self.root, self.branch)
            reused = ended is not None and previous is not None
            if not reused:
                self.check_branch()
            elif not is_ancestor(self.root, previous, tip):
                raise Blocked(f"the home branch {self.branch} has commits that the base {self.base} lacks")
            elif any(entry.get("branch") == f"refs/heads/{self.branch}" for entry in registrations(self.root)):
                raise Blocked(f"the home branch {self.branch} is checked out in another worktree")
            else:
                change(self.root, "update-ref", f"refs/heads/{self.branch}", tip, previous)
            record = self.record("intended", self.target, tip, created=True)
            return self.add(record, new_branch=not reused)

    def add(self, record: dict[str, Any], *, new_branch: bool) -> dict[str, Any]:
        """Create the worktree of an intended record. The caller holds the allocation lock."""
        if not any(row is None or row["created_by_run"] for row in other_workspaces(self.common_dir, self.identity)):
            self.warnings.append(f"commands that run from the repository root can include {WORKTREES}/; "
                                 "exclude it in tests, linters and builds")
        exclude_worktrees(self.common_dir)
        branch = ["--no-track", "-b", self.branch, record["path"], record["base_tip"]]
        change(self.main, "worktree", "add", "-q", *(branch if new_branch else [record["path"], self.branch]))
        return self.finish(record)

    # Interrupted starts

    def finish(self, record: dict[str, Any]) -> dict[str, Any]:
        """Set an intended record to ready when its worktree is exactly the intended one."""
        path = Path(record["path"])
        entry = registration(self.main, path)
        matches = (entry is not None and "locked" not in entry and path.is_dir()
                   and entry.get("branch") == f"refs/heads/{self.branch}" and entry.get("HEAD") == record["base_tip"]
                   and working_repository(path) == (path, self.common_dir) and is_clean(path))
        if not matches:
            raise Blocked(f"the worktree differs from its unfinished record: {path}")
        return save_workspace(self.common_dir, {**record, "state": "ready"})

    def complete(self, record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Continue a start that ended between its record and a ready worktree."""
        path, tip = Path(record["path"]), branch_tip(self.root, self.branch)
        if tip not in (None, record["base_tip"]):
            if os.path.lexists(path):
                raise Blocked(f"the worktree differs from its unfinished record: {path}")
            raise Blocked(f"the home branch {self.branch} differs from its unfinished record")
        if not record["created_by_run"]:
            return self.complete_adoption(record, tip), False
        if tip is None and not os.path.lexists(path) and registration(self.main, path) is None:
            return self.start(None)
        self.locks.own_worktree(path)
        with self.locks.allocation():
            if os.path.lexists(path) or registration(self.main, path) is not None:
                return self.finish(record), True
            return self.add(record, new_branch=False), True

    # Existing linked worktrees

    def adoptable(self, tip: str) -> bool:
        if self.root == self.main:
            return False
        entry = registration(self.main, self.root)
        branch = (entry or {}).get("branch", "").removeprefix("refs/heads/")
        if (not branch or entry["HEAD"] != tip or not is_clean(self.root)
                or any(fnmatchcase(branch, pattern) for pattern in protected_patterns(self.root))):
            return False
        for record in other_workspaces(self.common_dir, self.identity):
            if record is None or record["state"] != "removed" and record["path"] == str(self.root):
                return False
        for path in (self.common_dir / GATE_DIRECTORY).glob("*.json"):
            record = load_filed_record(path)
            if ("abandonment" not in record and record["stage"] != "complete"
                    and record.get("root") == str(self.root)):
                return False
        return True

    def adopt(self, tip: str) -> dict[str, Any]:
        with self.locks.allocation():
            self.check_branch()
            record = self.record("intended", self.root, tip, created=False)
            change(self.root, "switch", "-q", "--no-track", "-c", self.branch)
            return self.finish(record)

    def complete_adoption(self, record: dict[str, Any], tip: str | None) -> dict[str, Any]:
        path = Path(record["path"])
        entry = registration(self.main, path)
        if entry is None or not path.is_dir():
            raise Blocked(f"the adopted worktree is missing: {path}")
        self.locks.own_worktree(path)
        with self.locks.allocation():
            if entry.get("branch") != f"refs/heads/{self.branch}":
                if entry.get("HEAD") != record["base_tip"] or "branch" not in entry or not is_clean(path):
                    raise Blocked(f"the worktree differs from its unfinished record: {path}")
                change(path, "switch", "-q", *(["--no-track", "-c"] if tip is None else []), self.branch)
            return self.finish(record)

    # Lost worktrees

    def recreate(self, record: dict[str, Any] | None, requested: Path) -> dict[str, Any]:
        """Create a missing worktree again at the recorded path that the owner names."""
        if record is None or record["state"] != "ready":
            raise Blocked(f"no ready workspace record allows the re-creation of {requested}")
        path = Path(record["path"])
        if Path(os.path.abspath(requested)) != path:
            raise Blocked(f"the re-creation has to name the recorded path: {path}")
        if record["base"] != self.base:
            raise Blocked(f"the recorded worktree {path} belongs to the base {record['base']}, not to {self.base}")
        self.locks.own_worktree(path)
        with self.locks.allocation():
            if os.path.lexists(path):
                raise Blocked(f"the recorded path still exists: {path}")
            entry = registration(self.main, path)
            for state in ("locked", "detached"):
                if entry is not None and state in entry:
                    raise Blocked(f"the registration of {path} is {state}, so an unfinished operation may be lost")
            reference = f"refs/heads/{self.branch}" if entry is None else entry["branch"]
            branch = reference.removeprefix("refs/heads/")
            if branch_tip(self.root, branch) is None:
                raise Blocked(f"the branch {branch} of the missing worktree {path} does not exist")
            if any(other["path"] != str(path) and other.get("branch") == reference
                   for other in registrations(self.root)):
                raise Blocked(f"the branch {branch} of the missing worktree {path} is checked out elsewhere")
            if entry is not None:
                change(self.main, "worktree", "remove", str(path))
            change(self.main, "worktree", "add", "-q", str(path), branch)
        self.warnings.append("uncommitted and ignored files of the missing worktree are lost")
        if entry is None:
            self.warnings.append(f"no registration remained, so the worktree is on its home branch {branch}")
        return record


def is_clean(root: Path) -> bool:
    try:
        return not dirty_paths(root)
    except Blocked:
        return False


def main_checkout(root: Path, common_dir: Path) -> Path:
    main = Path(registrations(root)[0]["path"])
    try:
        found = working_repository(main)
    except Blocked:
        found = None
    if found != (main, common_dir):
        raise Blocked("the repository has no main checkout that can hold worktrees")
    return main


def provision(work: Path, spec: str, base: str, recreate: Path | None = None) -> dict[str, Any]:
    """Return the verified worktree of a specification, and create or adopt it when there is none."""
    try:
        root, common_dir = working_repository(work)
    except Blocked as error:
        raise Blocked(f"{work} is not a checkout of one repository; a multi-repository project runs in its "
                      "current checkouts") from error
    selected = session_spec(root, spec)
    with SessionLocks([(root, common_dir)], spec=selected, own_checkouts=False) as locks:
        main = main_checkout(root, common_dir)
        environment = environment_files(main)
        start = Provisioning(root, main, common_dir, str(locks.spec), base, locks)
        record, created = start.run(recreate)
        setup = setup_report(record)
        if setup is None:
            start.warnings.append(UNCONFIGURED)
        return {"workspace": record, "created": created, "warnings": start.warnings, "setup": setup,
                "missing_env": [name for name in environment if not os.path.lexists(Path(record["path"], name))]}


# The start of a delivery


def difference(root: Path, record: dict[str, Any], tip: str) -> str | None:
    """Name what prevents the fast-forward of a worktree that holds only a drafted specification."""
    branch = record["home_branch"]
    try:
        if git(root, "symbolic-ref", "--quiet", "HEAD") != f"refs/heads/{branch}":
            return f"the worktree is not on its home branch {branch}"
    except Blocked:
        return f"the worktree is not on its home branch {branch}"
    try:
        require_visible_index(root)
    except Blocked as error:
        return str(error)
    for row in git(root, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all",
                   "--ignore-submodules=none").split("\0"):
        if row and (row[:2] != "??" or spec_identity(row[3:]) != record["spec"]):
            return f"changed path {row[3:]}"
        if row and git_bytes(root, "ls-tree", tip, "--", row[3:]):
            return f"the base has another file at {row[3:]}"
    if not is_ancestor(root, "HEAD", tip):
        return f"{branch} has commits that the base lacks"
    return None


def prepare_delivery(work: Path, spec: str, base: str, origin: str, tip: str) -> None:
    """Move a worktree that waits for its delivery to the live base."""
    root, common_dir, _ = repository(work, origin)
    if not OID.fullmatch(tip) or upstream_tip(root, base) != tip:
        raise Blocked("target tip does not match authoritative origin")
    path, selected = specification(root, spec)
    # Other checkouts need nothing here, and a refused start leaves no lock file.
    if load_workspace(common_dir, spec_lock_identity(root, selected)) is None:
        return
    check_spelling(root, path)
    with SessionLocks([(root, common_dir)], spec=selected) as locks:
        identity = str(locks.spec)
        record = load_workspace(common_dir, identity)
        if record is None or record["state"] != "ready" or record["path"] != str(root) or record["base"] != base:
            return
        task = Work("start", root, identity)
        if any(touches_specification(task, load_filed_record(entry))
               for entry in (common_dir / GATE_DIRECTORY).glob("*.json")):
            return
        check_spec(path)
        refuse_overlap(common_dir, task)
        if git(root, "rev-parse", "HEAD") != tip:
            found = difference(root, record, tip)
            if found is None:
                try:
                    change(root, "merge", "-q", "--ff-only", "--no-autostash", "--no-overwrite-ignore", tip)
                except Blocked:
                    found = f"Git refused the fast-forward to {tip}"
            if found is not None:
                raise WorkspaceRefused("workspace-diverged", f"{root}: {found}")
        if record["base_tip"] != tip:
            save_workspace(common_dir, {**record, "base_tip": tip})
