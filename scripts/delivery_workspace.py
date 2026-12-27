"""Worktrees for specifications: their records, creation, adoption and setup results.

A workspace record is the only authority for the worktree of a specification. Its writer holds
the specification lock, so a decision that reads the record stays valid until it is replaced.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from fnmatch import fnmatchcase
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
from time import sleep
from typing import Any
import unicodedata

from delivery_locks import GATE_DIRECTORY, SessionLocks, same_specification, spec_lock_identity, spec_locations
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
# Holds the branch to check out from the first step of a re-creation until its worktree is verified.
RECREATED = "recreate"
# Holds the earlier tip of the home branch while an unfinished creation moves it to the live base.
MOVED = "moved_from"
# Git keeps these in the directory of a worktree while an operation is unfinished or writes there.
OPERATIONS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_LOG", "rebase-merge", "rebase-apply",
              "sequencer")
LOCK_FILES = ("index.lock", "HEAD.lock")
# Git locks a registration for this reason until it has written the files of a new worktree.
CREATING = "initializing"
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
    optional = {RECREATED, MOVED, "prior_deliveries"}
    if not isinstance(value, dict) or set(value) - optional != FIELDS or value["schema_version"] != 1:
        return False
    prior = value.get("prior_deliveries", [])
    if not isinstance(prior, list) or any(not isinstance(key, str) or not DIGEST.fullmatch(key) for key in prior):
        return False
    if RECREATED in value and (not isinstance(value[RECREATED], str) or value["state"] != "intended"):
        return False
    if MOVED in value and (not isinstance(value[MOVED], str) or OID.fullmatch(value[MOVED]) is None
                           or value["state"] != "intended" or value["created_by_run"] is not True):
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


def same_path(first: str | Path, second: str | Path) -> bool:
    """Compare two paths by directory, because Git and the file system can spell one differently."""
    if str(first) == str(second):
        return True
    try:
        return os.path.samefile(first, second)
    except OSError:
        # macOS keeps one entry for both Unicode forms of a name; a missing directory has only its name.
        return sys.platform == "darwin" and not os.path.lexists(first) and not os.path.lexists(second) and (
            unicodedata.normalize("NFC", str(first)) == unicodedata.normalize("NFC", str(second)))


def is_checkout(path: Path, common_dir: Path) -> bool:
    try:
        root, found = working_repository(path)
    except Blocked:
        return False
    return same_path(root, path) and same_path(found, common_dir)


def unfinished_message(record: dict[str, Any]) -> str:
    """Say how the owner continues a creation that stopped."""
    again = f"repeat the start of {record['spec']}"
    if RECREATED in record:
        again += f" with --recreate {shlex.quote(record['path'])}"
    return f"the creation of the worktree {record['path']} did not finish; {again}"


def refuse_unfinished(common_dir: Path, root: Path) -> None:
    """Stop every session in a worktree that Git may not have written completely."""
    for path in sorted((common_dir / WORKSPACE_DIRECTORY).glob("*.json")):
        try:
            record = read_workspace(path)
        except Blocked:
            continue
        if record is not None and record["state"] == "intended" and same_path(record["path"], root):
            raise Blocked(unfinished_message(record))


def delivery_key(row: dict[str, Any]) -> str:
    """Use the stable delivery identity even if two worktrees start within one second."""
    data = json.dumps(row["identity"], sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def deliveries_of(common_dir: Path, identity: str, root: Path) -> list[dict[str, Any]]:
    """Return the delivery records of one specification."""
    work = Work("start", root, identity)
    records = [load_filed_record(path) for path in sorted((common_dir / GATE_DIRECTORY).glob("*.json"))]
    return [record for record in records if touches_specification(work, record)]


def workspace_for_delivery(common_dir: Path, identity: str, root: Path) -> str | None:
    """Return the name of the workspace record that a delivery in this checkout belongs to."""
    record, name = load_workspace(common_dir, identity), workspace_name(identity)
    if record is None and any(row.get("workspace") == name and same_path(str(row.get("root")), root)
                              for row in deliveries_of(common_dir, identity, root)):
        raise Blocked(f"the workspace record {name} is missing; repeat the start of {identity} to rebuild it")
    if record is None or record["state"] == "removed":
        return None
    if record["state"] != "ready":
        raise Blocked(unfinished_message(record))
    if not same_path(record["path"], root):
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
    """Refuse development after a failed setup until a later run succeeds or no setup is configured."""
    record = load_workspace(common_dir, identity)
    if (record is not None and record["state"] == "ready" and record["setup"] and record["setup"]["exit_code"]
            and setup_command(Path(record["path"])) is not None):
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
    entries = registrations(root)
    return next((entry for entry in entries if entry["path"] == str(path)),
                next((entry for entry in entries if same_path(entry["path"], path)), None))


def branch_tip(root: Path, branch: str) -> str | None:
    rows = git(root, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads").splitlines()
    return dict(row.split(" ") for row in rows).get(f"refs/heads/{branch}")


def branch_holder(root: Path, common_dir: Path, branch: str, but: Path | None = None) -> str | None:
    """Return another worktree that has the branch checked out or that rebases or bisects it."""
    holders = [entry["path"] for entry in registrations(root) if entry.get("branch") == f"refs/heads/{branch}"]
    for directory in (common_dir, *common_dir.glob("worktrees/*")):
        for name in ("rebase-merge/head-name", "rebase-apply/head-name", "BISECT_START"):
            try:
                if (directory / name).read_text().strip().removeprefix("refs/heads/") == branch:
                    link = None if directory == common_dir else (directory / "gitdir").read_text().strip()
                    holders.append(registrations(root)[0]["path"] if link is None
                                   else os.path.normpath(directory / link / ".."))
            except (OSError, UnicodeError):
                continue
    return next((holder for holder in holders if but is None or not same_path(holder, but)), None)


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
    if sys.platform == "darwin":
        # Git composes the letters of its arguments there, so its branch and path have this form.
        stem = unicodedata.normalize("NFC", stem)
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
    owned: set[Path] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.stem = workspace_stem(self.root, self.identity)
        self.branch = f"spec/{self.stem}"
        self.target = self.main / WORKTREES / self.stem
        self.warnings: list[str] = []

    def own(self, path: Path) -> None:
        """Hold the lock of a worktree, once for each path."""
        if path not in self.owned:
            self.locks.own_worktree(path)
            self.owned.add(path)

    def run(self, recreate: Path | None) -> tuple[dict[str, Any], bool]:
        """Return the workspace record and whether this start created its worktree."""
        record = load_workspace(self.common_dir, self.identity)
        if recreate is not None:
            return self.recreate(record, recreate), True
        if record is None or record["state"] == "removed":
            rebuilt = self.rebuild() if record is None else None
            return self.start(record) if rebuilt is None else (rebuilt, False)
        if record["base"] != self.base:
            raise Blocked(f"the recorded worktree {record['path']} belongs to the base {record['base']}, "
                          f"not to {self.base}")
        if record["state"] == "ready":
            path = Path(record["path"])
            if not path.is_dir():
                raise Blocked(f"the recorded worktree is missing: {path}; if it was moved, it has to be moved back; "
                              f"otherwise repeat the start with --recreate {shlex.quote(str(path))}")
            if not is_checkout(path, self.common_dir):
                raise Blocked(f"the recorded path is no worktree of this repository: {path}")
            return record, False
        if RECREATED in record:
            raise Blocked(unfinished_message(record))
        return self.complete(record)

    def rebuild(self) -> dict[str, Any] | None:
        """Replace a missing workspace record that a delivery names, when its checkout is still registered."""
        name = workspace_name(self.identity)
        named = [row for row in deliveries_of(self.common_dir, self.identity, self.root)
                 if row.get("workspace") == name and isinstance(row.get("root"), str)]
        for row in sorted(named, key=lambda row: "abandonment" in row):
            path, base = Path(row["root"]), row["identity"].get("base")
            if same_path(path, self.main) or registration(self.main, path) is None:
                continue
            self.locks.own_worktree(path)
            entry = registration(self.main, path)
            if entry is None or not is_checkout(path, self.common_dir):
                raise Blocked(f"the recorded path is no worktree of this repository: {path}")
            if entry.get("locked") == CREATING:
                raise Blocked(f"the worktree {path} is incomplete and its workspace record {name} is missing")
            if base != self.base:
                raise Blocked(f"the recorded worktree {path} belongs to the base {base}, not to {self.base}")
            # Nothing proves any more that a run created it, so cleanup has to keep it.
            return self.record("ready", path, row["starting_tip"], created=False)
        return None

    # A new lifecycle

    def start(self, ended: dict[str, Any] | None) -> tuple[dict[str, Any], bool]:
        self.refuse_existing_delivery()
        tip = self.fetch()
        self.check_base(tip)
        if self.obstacle(self.root, tip) is None:
            self.own(self.root)
            self.require_usable(tip)
            return self.adopt(tip), False
        self.check_specification(tip)
        self.own(self.target)
        return self.create(tip, ended), True

    def refuse_existing_delivery(self) -> None:
        """A delivery that began without a worktree continues in the checkout it recorded."""
        for record in deliveries_of(self.common_dir, self.identity, self.root):
            if "abandonment" not in record and (record["stage"] != "complete" or is_unresolved(record)):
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

    def check_specification(self, tip: str, *others: Path) -> None:
        """Stop when a checkout holds a specification that the new worktree would lack."""
        locations = spec_locations(self.identity)
        if any(git_bytes(self.root, "ls-tree", tip, "--", location) for location in locations):
            return
        for checkout in (self.root, self.main, *others):
            for location in locations:
                if os.path.lexists(checkout / location):
                    raise Blocked(f"the base {self.base} lacks {location}, which exists only in {checkout}; "
                                  "commit it to the base or draft it in its worktree")

    def refuse_sparse(self) -> None:
        """Git copies the patterns of a sparse main checkout, and hidden files would stop every later step."""
        if git(self.main, "config", "--type=bool", "--default=false", "--get", "core.sparseCheckout") == "true":
            raise Blocked(f"the main checkout is sparse, and a new worktree would lack the same files: {self.main}; "
                          f"run `git -C {shlex.quote(str(self.main))} sparse-checkout disable` and repeat the start")

    def check_target(self) -> None:
        directory = self.target.parent
        if directory.is_symlink() or directory.exists() and not directory.is_dir():
            raise Blocked(f"{directory} is not a directory of this checkout")
        if os.path.lexists(self.target) or registration(self.main, self.target) is not None:
            raise Blocked(f"the worktree path is already in use: {self.target}")
        for record in other_workspaces(self.common_dir, self.identity):
            if record is not None and record["state"] != "removed" and same_path(record["path"], self.target):
                raise Blocked(f"the worktree path belongs to {record['spec']}: {self.target}")

    def check_branch(self) -> None:
        """Refuse a home branch that exists or that another branch name prevents."""
        wanted = self.branch.casefold()
        for name in git(self.root, "for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads").splitlines():
            other = name.casefold()
            if other == wanted or wanted.startswith(f"{other}/") or other.startswith(f"{wanted}/"):
                raise Blocked(f"the home branch {self.branch} is not free: the branch {name} exists")

    def record(self, state: str, path: Path, tip: str, *, created: bool, restarted: bool = False) -> dict[str, Any]:
        prior = [delivery_key(row) for row in deliveries_of(self.common_dir, self.identity, self.root)] if created else []
        archive = self.common_dir / "orchestrail-archive" / Path(workspace_name(self.identity)).stem
        reused = created and (restarted or prior or os.path.lexists(archive))
        return save_workspace(self.common_dir, {
            **({"prior_deliveries": prior} if reused else {}),
            "schema_version": 1, "spec": self.identity, "base": self.base, "base_tip": tip, "state": state,
            "path": str(path), "home_branch": self.branch, "created_by_run": created, "created_at": timestamp(),
            "removed_at": None, "setup": None})

    def create(self, tip: str, ended: dict[str, Any] | None) -> dict[str, Any]:
        with self.locks.allocation():
            self.refuse_sparse()
            self.check_target()
            previous = branch_tip(self.root, self.branch)
            reused = ended is not None and previous is not None
            if not reused:
                self.check_branch()
            elif not is_ancestor(self.root, previous, tip):
                raise Blocked(f"the home branch {self.branch} has commits that the base {self.base} lacks")
            elif (holder := branch_holder(self.root, self.common_dir, self.branch)) is not None:
                raise Blocked(f"the home branch {self.branch} is checked out in another worktree: {holder}")
            else:
                change(self.root, "update-ref", f"refs/heads/{self.branch}", tip, previous)
            record = self.record("intended", self.target, tip, created=True, restarted=ended is not None)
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
        path, branch = Path(record["path"]), record.get(RECREATED, self.branch)
        entry = registration(self.main, path)
        expected = entry is not None and entry.get("branch") == f"refs/heads/{branch}"
        if (expected and "locked" not in entry and (RECREATED in record or entry.get("HEAD") == record["base_tip"])
                and is_checkout(path, self.common_dir) and is_clean(path)):
            finished = {key: value for key, value in record.items() if key not in (RECREATED, MOVED)}
            if RECREATED in record:
                finished["setup"] = None  # The installed dependencies are gone with the old directory.
            return save_workspace(self.common_dir, {**finished, "state": "ready"})
        if entry is not None and entry.get("locked", CREATING) != CREATING:
            raise Blocked(self.locked_message(path))
        quoted = shlex.quote(str(path))
        again = "repeat the start" + (f" with --recreate {quoted}" if RECREATED in record else "")
        if entry is not None and "locked" in entry and (record["created_by_run"] or RECREATED in record):
            raise Blocked(f"the worktree {path} is incomplete, because its creation stopped; when no Git process "
                          "runs there, check the directory for files of your own, delete it with "
                          f"`rm -r -- {quoted}` and {again}")
        if entry is None or not is_checkout(path, self.common_dir):
            cause = "the directory is no registered worktree"
        elif not expected:
            cause = f"it has to be on {branch}"
        else:
            cause = f"changed path {changed_path(path)}"
        raise Blocked(f"the unfinished worktree {path} cannot be used: {cause}; check the directory, restore it or "
                      f"move it away, and {again}")

    def locked_message(self, path: Path) -> str:
        return (f"the registration of {path} is locked, so an unfinished operation may be lost; when nothing needs the "
                f"lock, run `git -C {shlex.quote(str(self.main))} worktree unlock {shlex.quote(str(path))}`")

    def clear_registration(self, record: dict[str, Any]) -> None:
        """Remove the registration of an unfinished creation whose directory is gone.

        A kill between the two commands leaves an unlocked registration on the same branch.
        """
        path, branch = Path(record["path"]), record.get(RECREATED, self.branch)
        entry = registration(self.main, path)
        if entry is None:
            return
        if entry.get("locked", CREATING) != CREATING:
            raise Blocked(self.locked_message(path))
        # A creation that was killed early has no HEAD yet, so Git reports no branch and no commit.
        started = "branch" in entry or entry.get("HEAD", "").strip("0") != ""
        if started and entry.get("branch") != f"refs/heads/{branch}":
            raise Blocked(f"the registration of {path} is detached or not on {branch}, so work may be lost")
        if "locked" in entry:
            change(self.main, "worktree", "unlock", entry["path"])
        change(self.main, "worktree", "remove", entry["path"])

    def require_home_branch(self, record: dict[str, Any]) -> None:
        """Refuse to continue when the home branch has other commits or another worktree holds it."""
        tip = branch_tip(self.root, self.branch)
        if tip not in (None, record["base_tip"], record.get(MOVED)):
            raise Blocked(f"the home branch {self.branch} differs from the unfinished record of {record['path']}")
        if holder := branch_holder(self.root, self.common_dir, self.branch, Path(record["path"])):
            raise Blocked(f"the home branch {self.branch} is checked out in another worktree: {holder}")

    def complete(self, record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Continue a start that ended between its record and a ready worktree."""
        if not record["created_by_run"]:
            return self.complete_adoption(record)
        path = Path(record["path"])
        gone = not os.path.lexists(path)
        if gone and branch_tip(self.root, self.branch) is None and registration(self.main, path) is None:
            return self.start(None)
        self.own(path)
        self.require_home_branch(record)
        live = self.fetch() if gone else record["base_tip"]
        with self.locks.allocation():
            self.require_home_branch(record)
            if os.path.lexists(path):
                return self.finish(record), True
            self.refuse_sparse()
            forward = live != record["base_tip"] and is_ancestor(self.root, record["base_tip"], live)
            if forward:
                self.check_base(live)
            self.clear_registration(record)
            tip = branch_tip(self.root, self.branch)
            if forward:
                # The record names both tips first, so a kill before or after the move of the branch continues.
                record = save_workspace(self.common_dir, {
                    **record, "base_tip": live, **({} if tip is None else {MOVED: tip})})
            if tip not in (None, record["base_tip"]):
                change(self.root, "update-ref", f"refs/heads/{self.branch}", record["base_tip"], tip)
            return self.add(record, new_branch=tip is None), True

    # Existing linked worktrees

    def obstacle(self, path: Path, tip: str) -> str | None:
        """Say why this run may not use an existing linked worktree, or return None when it may."""
        entry = None if same_path(path, self.main) else registration(self.main, path)
        if entry is None or not is_checkout(path, self.common_dir):
            return "it is no linked worktree"
        branch = entry.get("branch", "").removeprefix("refs/heads/")
        if "locked" in entry:
            return "it is locked"
        if unfinished := unfinished_operation(path):
            return f"it has an unfinished Git operation: {unfinished}"
        if not branch or entry["HEAD"] != tip:
            return f"it is not on a branch at {tip}"
        if branch != self.branch and any(fnmatchcase(branch, row) for row in protected_patterns(self.root)):
            return f"it is on the protected branch {branch}"
        if not is_clean(path):
            return f"changed path {changed_path(path)}"
        for record in other_workspaces(self.common_dir, self.identity):
            if record is None or record["state"] != "removed" and same_path(record["path"], path):
                return "another specification can own it"
        for row in (self.common_dir / GATE_DIRECTORY).glob("*.json"):
            record = load_filed_record(row)
            if "abandonment" not in record and record["stage"] != "complete" and record.get("root") == str(path):
                return "a delivery uses it"
        return None

    def require_usable(self, tip: str) -> None:
        if found := self.obstacle(self.root, tip):
            raise Blocked(f"the checkout {self.root} changed during the start: {found}; repeat the start")

    def adopt(self, tip: str) -> dict[str, Any]:
        with self.locks.allocation():
            self.require_usable(tip)
            self.check_branch()
            record = self.record("intended", self.root, tip, created=False)
            change(self.root, "switch", "-q", "--no-track", "-c", self.branch)
            return self.finish(record)

    def complete_adoption(self, record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Finish an adoption whose worktree still matches, or create a worktree of this run instead."""
        path, tip = Path(record["path"]), record["base_tip"]
        self.own(path)
        with self.locks.allocation():
            found, entry = self.obstacle(path, tip), registration(self.main, path) or {}
            held = entry.get("branch") == f"refs/heads/{self.branch}"
            unborn = branch_tip(self.root, self.branch) is None
            if found is None and (held or unborn):
                if unborn:
                    change(path, "switch", "-q", "--no-track", "-c", self.branch)
                return self.finish(record), False
            self.require_free_adoption(record, found)
        self.check_specification(tip, path)
        if unborn:
            return self.start(None)
        self.own(self.target)
        with self.locks.allocation():
            self.require_free_adoption(record, found)
            self.refuse_sparse()
            self.check_target()
            record = self.record("intended", self.target, tip, created=True)
            return self.add(record, new_branch=False), True

    def require_free_adoption(self, record: dict[str, Any], found: str | None) -> None:
        """Refuse to leave a worktree while it holds the home branch, and say how the owner frees the branch."""
        self.require_home_branch(record)
        path = Path(record["path"])
        if branch_holder(self.root, self.common_dir, self.branch) is None:
            return
        entry = registration(self.main, path) or {}
        if os.path.lexists(path):
            if "locked" in entry:
                raise Blocked(self.locked_message(path))
            raise Blocked(f"the worktree {path} holds the home branch {self.branch} and cannot be used: {found}; "
                          "restore it or switch it to another branch, and repeat the start")
        main, quoted = shlex.quote(str(self.main)), shlex.quote(str(path))
        unlock = f"`git -C {main} worktree unlock {quoted}` and then " if "locked" in entry else ""
        raise Blocked(f"the worktree {path} is missing, and its registration holds the home branch {self.branch}; if "
                      f"it was moved or its volume is not mounted, bring it back; otherwise run {unlock}"
                      f"`git -C {main} worktree remove {quoted}`, and repeat the start")

    # Lost worktrees

    def recreate(self, record: dict[str, Any] | None, requested: Path) -> dict[str, Any]:
        """Create a missing worktree again at the recorded path that the owner names.

        The record keeps the branch before the registration that names it is removed, so a repeated
        request continues after a failure or a kill at any step.
        """
        if record is None or record["state"] != "ready" and RECREATED not in record:
            raise Blocked(f"no ready workspace record allows the re-creation of {requested}")
        path = Path(record["path"])
        if not same_path(os.path.abspath(requested), path):
            raise Blocked(f"the re-creation has to name the recorded path: {path}")
        if record["base"] != self.base:
            raise Blocked(f"the recorded worktree {path} belongs to the base {record['base']}, not to {self.base}")
        self.locks.own_worktree(path)
        with self.locks.allocation():
            if os.path.lexists(path):
                if RECREATED in record:
                    return self.finish(record)
                raise Blocked(f"the recorded path still exists: {path}")
            self.refuse_sparse()
            entry = registration(self.main, path)
            if RECREATED not in record:
                if entry is not None and "locked" in entry:
                    raise Blocked(self.locked_message(path))
                if entry is not None and "branch" not in entry:
                    raise Blocked(f"the registration of {path} is detached, so an unfinished operation may be lost")
                reference = f"refs/heads/{self.branch}" if entry is None else entry["branch"]
                record = {**record, "state": "intended", RECREATED: reference.removeprefix("refs/heads/")}
            branch = record[RECREATED]
            if branch_tip(self.root, branch) is None:
                raise Blocked(f"the branch {branch} of the missing worktree {path} does not exist")
            if holder := branch_holder(self.root, self.common_dir, branch, path):
                raise Blocked(f"the branch {branch} of the missing worktree {path} is checked out in {holder}")
            save_workspace(self.common_dir, record)
            self.clear_registration(record)
            change(self.main, "worktree", "add", "-q", str(path), branch)
            finished = self.finish(record)
        self.warnings.append("uncommitted and ignored files of the missing worktree are lost")
        if branch == self.branch:
            self.warnings.append(f"the worktree is on its home branch {branch}")
        return finished


def is_clean(root: Path) -> bool:
    try:
        return not dirty_paths(root)
    except Blocked:
        return False


def changes(root: Path) -> list[tuple[str, str]]:
    """List the state and name of every changed or untracked path."""
    rows = git(root, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all",
               "--ignore-submodules=none").split("\0")
    return [(row[:2], row[3:]) for row in rows if row]


def changed_path(root: Path) -> str:
    """Name what makes a worktree unclean."""
    try:
        require_visible_index(root)
        return next((name for state, name in changes(root) if state != "??"), "unknown")
    except Blocked as error:
        return str(error)


def git_directory(root: Path) -> Path:
    return Path(git(root, "rev-parse", "--absolute-git-dir"))


def unfinished_operation(root: Path) -> str | None:
    directory = git_directory(root)
    return next((name for name in (*OPERATIONS, *LOCK_FILES) if os.path.lexists(directory / name)), None)


def main_checkout(root: Path, common_dir: Path) -> Path:
    main = Path(registrations(root)[0]["path"])
    try:
        found = working_repository(main)
    except Blocked:
        found = None
    if found is None or not (same_path(found[0], main) and same_path(found[1], common_dir)):
        raise Blocked("the repository has no main checkout that can hold worktrees; check for a submodule or separate Git directory")
    return found[0]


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
    if not is_ancestor(root, "HEAD", tip):
        return f"{branch} has commits that the base lacks"
    draft = [name for state, name in changes(root)
             if state == "??" and same_specification(root, name, root, record["spec"])]
    for name in draft:
        if git_bytes(root, "ls-tree", tip, "--", name):
            return f"the base has another file at {name}"
    changed = [(state, name) for state, name in changes(root) if name not in draft]
    directory, common_dir = git_directory(root), working_repository(root)[1]
    locks = [path for path in (*(directory / name for name in LOCK_FILES), common_dir / f"refs/heads/{branch}.lock")
             if os.path.lexists(path)]
    parts = []
    if locks:
        parts.append("Git left a lock file; only when no Git process runs in this worktree, remove it with `rm -f -- "
                     f"{' '.join(shlex.quote(str(path)) for path in locks)}`")
    moved = set(git(root, "diff", "--name-only", "--no-renames", "-z", "HEAD", tip).split("\0"))
    own = [name for _, name in changed if name in moved and not holds_only(root, name, tip)]
    parts += [f"changed path {name}; no commit of this move has this text, so save it elsewhere and restore the file "
              "yourself" for name in own]
    changed = [(state, name) for state, name in changed if name not in own]
    if changed and any(name not in moved for _, name in changed):
        parts.append(f"changed path {next(name for _, name in changed if name not in moved)}")
    elif changed:
        # Only a move to this base, or an owner, can have changed exactly these paths.
        parts.append(f"changed path {', '.join(name for _, name in changed)}; an interrupted move to {tip} can leave "
                     "this; check these files, because the next step discards their content: "
                     + " and then ".join(restoring(root, changed)))
    return "; ".join(parts) or None


def holds_only(root: Path, name: str, tip: str) -> bool:
    """Tell whether file and index entry are missing or equal to the checked out commit or to a tip.

    The comparison uses no filter, because a filter can hide text that only the file has.
    """
    known = {tuple(row.split("\t")[0].split()[::2]) for commit in ("HEAD", tip)
             for row in git(root, "ls-tree", "-z", commit, "--", name).split("\0") if row}
    rows = git(root, "ls-files", "--stage", "-z", "--", name).split("\0")
    staged = [row.split("\t")[0].split() for row in rows if row]
    if any(stage != "0" or (mode, blob) not in known for mode, blob, stage in staged):
        return False
    try:
        mode = (root / name).lstat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return True
    if not stat.S_ISREG(mode):
        return False
    blob = git(root, "hash-object", "--no-filters", "--", name)
    return ("100755" if mode & stat.S_IXUSR else "100644", blob) in known


def restoring(root: Path, changed: list[tuple[str, str]]) -> Iterator[str]:
    """Print the commands that give exactly these paths their committed content."""
    tracked = [shlex.quote(name) for state, name in changed if state != "??"]
    added = [shlex.quote(str(root / name)) for state, name in changed if state == "??"]
    if tracked:
        yield (f"`git --literal-pathspecs -C {shlex.quote(str(root))} restore --staged --worktree -- "
               f"{' '.join(tracked)}`")
    if added:
        yield f"`rm -f -- {' '.join(added)}`"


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
        if (record is None or record["state"] != "ready" or not same_path(record["path"], root)
                or record["base"] != base or deliveries_of(common_dir, identity, root)):
            return
        check_spec(path)
        refuse_overlap(common_dir, Work("start", root, identity))
        if git(root, "rev-parse", "HEAD") != tip:
            found = difference(root, record, tip)
            if found is None:
                try:
                    change(root, "merge", "-q", "--ff-only", "--no-autostash", "--no-overwrite-ignore", tip)
                except Blocked:
                    found = difference(root, record, tip) or f"Git refused the fast-forward to {tip}"
            if found is not None:
                raise WorkspaceRefused("workspace-diverged", f"{root}: {found}; then repeat the start")
        if record["base_tip"] != tip:
            save_workspace(common_dir, {**record, "base_tip": tip})
