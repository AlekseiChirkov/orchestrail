"""Removal of a finished specification worktree after its evidence is archived.

Every condition is checked before the first write. The manifest of an archive is written after its
evidence, and lists the scoped hook records before they are moved, so a repeated cleanup can tell
from the files alone which steps are done.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
from time import sleep
from typing import Any

from delivery_closure import FirstClosure
from delivery_git import changes_between, commit_tree
from delivery_locks import SessionLocks
from delivery_state import (
    OID, Blocked, file_digest, git, git_bytes, replace_durably, require_visible_index, session_spec, sync_directory,
    upstream_tip, working_repository,
)
from delivery_workspace import (
    LISTING_SECONDS, branch_tip, change, changes, deliveries_of, is_ancestor, is_checkout, load_workspace,
    main_checkout, registration, registrations, same_path, save_workspace, timestamp, unfinished_message,
    unfinished_operation,
)


ARCHIVE = "orchestrail-archive"
SCOPES = ("orchestrail-restack", "orchestrail-composite", "orchestrail-finalize")
RECORDS = "hook-records"
MANIFEST = "manifest.json"
MANIFEST_LIMIT = 16 << 20
FINALIZATION = ".ai/context/finalization"
TASK_EVIDENCE = {"checkpoints", "repairs", "verification"}
DISPOSABLE = ("node_modules", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".DS_Store")
STAMP = "%Y%m%dT%H%M%SZ"
VISITED = re.compile(r"\tcheckout: moving from (\S+) to (\S+)$", re.MULTILINE)

Files = dict[str, dict[str, Any]]


def is_evidence(name: str) -> bool:
    parts = Path(name).parts
    if name.startswith(f"{FINALIZATION}/"):
        return True
    return (parts[:2] == (".ai", "tasks") and parts[2:3] in (("todo",), ("completed",))
            and not TASK_EVIDENCE.isdisjoint(parts[4:-1]))


def described(path: Path, name: str) -> dict[str, Any]:
    """Describe a regular file for a manifest."""
    if not stat.S_ISREG(path.lstat().st_mode):
        raise Blocked(f"no regular file: {path}")
    return {"path": name, "size": path.lstat().st_size, "sha256": file_digest(path)}


def regular_files(root: Path) -> Iterator[Path]:
    """Yield the files below a directory, and refuse a link or another kind of entry."""
    if root.is_symlink() or not root.is_dir():
        raise Blocked(f"no directory of its own: {root}")
    for directory, names, files in os.walk(root):
        for name in sorted((*names, *files)):
            path = Path(directory) / name
            mode = path.lstat().st_mode
            if stat.S_ISREG(mode):
                yield path
            elif not stat.S_ISDIR(mode):
                raise Blocked(f"no regular file: {path}")


def private_directory(path: Path) -> None:
    path.mkdir(mode=0o700, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise Blocked(f"the archive needs a directory of its own: {path}")


def copy_file(source: Path, target: Path) -> None:
    """Copy bytes and mode into a new file, without following a link."""
    reader = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(reader, "rb") as original:
        writer = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(writer, "wb") as copy:
            while block := original.read(1 << 20):
                copy.write(block)
            copy.flush()
            os.fchmod(copy.fileno(), stat.S_IMODE(os.fstat(original.fileno()).st_mode))
            os.fsync(copy.fileno())


def read_manifest(archive: Path) -> Files | None:
    """Return the files that a finished evidence copy lists, or None when the copy did not finish."""
    path = archive / MANIFEST
    if not os.path.lexists(path):
        return None
    try:
        if not stat.S_ISREG(path.lstat().st_mode) or path.lstat().st_size > MANIFEST_LIMIT:
            raise ValueError("no manifest")
        rows = json.loads(path.read_bytes())["files"]
        return {row["path"]: {name: row[name] for name in ("path", "size", "sha256")} for row in rows}
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        raise Blocked(f"the archive has no valid manifest: {archive}") from error


@dataclass
class Cleanup:
    """One cleanup. The caller holds the locks of the specification and its worktree."""

    main: Path
    common_dir: Path
    identity: str
    record: dict[str, Any]
    owner_request: bool

    def __post_init__(self) -> None:
        self.path = Path(self.record["path"])
        self.base = f"origin/{self.record['base']}"
        self.entry = registration(self.main, self.path)
        self.recorded = deliveries_of(self.common_dir, self.identity, self.main)
        self.deliveries = [row for row in self.recorded if "abandonment" not in row]
        self.archives = self.common_dir / ARCHIVE / hashlib.sha256(self.identity.encode()).hexdigest()
        self.scopes = {kind: self.common_dir / kind / hashlib.sha256(str(self.path).encode()).hexdigest()
                       for kind in SCOPES}
        self.evidence: list[str] = []
        # The name of an archive tells its age.
        self.created = datetime.strptime(self.record["created_at"], "%Y-%m-%dT%H:%M:%SZ").strftime(STAMP)

    # Conditions

    def reasons(self) -> list[str]:
        found = []
        if not self.record["created_by_run"]:
            found.append(f"the worktree was adopted, so this run did not create it: {self.path}")
        found += self.closure_reasons()
        moved = self.other_registration()
        if moved is not None:
            return [*found, f"the worktree is registered at another path: {moved}"]
        if not os.path.lexists(self.path):
            if self.finished_archive() is None:
                found.append(f"the directory is missing and no archive holds its evidence: {self.path}")
            return [*found, *(self.commit_reasons() if self.entry else [])]
        if self.entry is None or not is_checkout(self.path, self.common_dir):
            return [*found, f"the path is no registered worktree of this repository: {self.path}"]
        if "locked" in self.entry:
            found.append(f"the registration of the worktree is locked: {self.path}")
        if operation := unfinished_operation(self.path):
            found.append(f"the worktree has an unfinished Git operation: {operation}")
        return [*found, *self.change_reasons(), *self.ignored_reasons(), *self.commit_reasons()]

    def closure_reasons(self) -> list[str]:
        if any(row["stage"] != "complete" for row in self.deliveries):
            return ["the closure of the delivery is not confirmed; finish or abandon the delivery first"]
        if not self.deliveries and not self.owner_request:
            return ["no delivery confirms a closure; only a request with --without-delivery ends the worktree"]
        merged = (row["receipts"][-1]["evidence"].get("merge_commit") for row in self.deliveries)
        lost = [commit for commit in merged
                if commit and not is_ancestor(self.main, commit, f"refs/remotes/{self.base}")]
        return [f"the closure {commit} is not on {self.base}, as last fetched" for commit in lost]

    def other_registration(self) -> str | None:
        if self.entry is not None:
            return None
        names = {f"refs/heads/{name}" for name in self.branches()}
        return next((entry["path"] for entry in registrations(self.main)[1:] if entry.get("branch") in names), None)

    def change_reasons(self) -> list[str]:
        try:
            require_visible_index(self.path)
        except Blocked as error:
            return [str(error)]
        return [f"{'untracked' if state == '??' else 'changed'} path: {name}" for state, name in changes(self.path)]

    def ignored_reasons(self) -> list[str]:
        configured = [row.partition("\n")[2].strip("/") for row in git(self.main, "config", "--list", "-z").split("\0")
                      if row.partition("\n")[0] == "orchestrail.disposablepath"]
        disposable = [f"/{name}/" for name in (*DISPOSABLE, *configured) if name]
        names = os.fsdecode(git_bytes(self.path, "ls-files", "--others", "--ignored", "--exclude-standard", "-z",
                                      timeout=LISTING_SECONDS)).split("\0")
        found, self.evidence = [], []
        for name in filter(None, names):
            if any(part in f"/{name}/" for part in disposable):
                continue
            if not is_evidence(name) or Path(name).name.startswith(".env"):
                found.append(f"unknown ignored path: {name}")
            elif not stat.S_ISREG((self.path / name).lstat().st_mode):
                found.append(f"evidence that is no regular file: {name}")
            else:
                self.evidence.append(name)
        return found

    def branches(self) -> set[str]:
        """Return the branches that the records of the run name, and those that were checked out in its worktree."""
        found = {self.record["home_branch"]}
        for row in self.recorded:
            found |= {attempt["branch"] for attempt in row.get("closure_attempts", [])}
            for receipt in row["receipts"]:
                if receipt["stage"] == "development":
                    found |= {entry["pull"]["branch"] for entry in receipt["evidence"].get("stack", [])}
        return found | {name for pair in self.checkouts() for name in pair}

    def checkouts(self) -> list[tuple[str, str]]:
        """Return the branches or commits that each checkout in the HEAD log of the worktree left and reached."""
        for directory in (self.common_dir / "worktrees").glob("*"):
            try:
                if same_path((directory / "gitdir").read_text().strip(), self.path / ".git"):
                    return VISITED.findall((directory / "logs/HEAD").read_text())
            except (OSError, UnicodeError):
                continue
        return []

    def abandoned_commits(self, accepted: list[str]) -> Iterator[str]:
        """Yield the detached commits that a checkout left and that only the HEAD log still names.

        The log goes with the worktree. Commits that an amend, a reset or a rebase replaced are normal work.
        """
        left = sorted({source for source, _ in self.checkouts() if OID.fullmatch(source)})
        known = git_bytes(self.main, "cat-file", "--batch-check", data="".join(f"{row}\n" for row in left).encode())
        for commit in (row.split()[0] for row in known.decode().splitlines() if row.split()[1] == "commit"):
            if git(self.main, "rev-list", "--max-count=1", commit, "--not", "--glob=refs/*", self.entry["HEAD"],
                   *accepted):
                yield commit

    def commit_reasons(self) -> list[str]:
        # Without a delivery nothing is accepted, because these heads come from its records.
        accepted = [*self.merged_heads(), *self.superseded_heads()]
        tips: dict[str, list[str]] = {self.entry["HEAD"]: ["HEAD"]}
        for branch in sorted(self.branches()):
            if tip := branch_tip(self.main, branch):
                tips.setdefault(tip, []).append(branch)
        found = []
        for tip, names in tips.items():
            missing = git(self.main, "rev-list", tip, "--not", f"refs/remotes/{self.base}", *accepted).split()
            if missing:
                found.append(f"{' and '.join(names)} has commits that {self.base}, as last fetched, lacks: "
                             f"{', '.join(missing)}")
        found += [f"only the HEAD log of the worktree names the commit {commit}; keep it with "
                  f"`git branch <new name> {commit}`" for commit in self.abandoned_commits(accepted)]
        return found

    def merged_heads(self) -> Iterator[str]:
        """Yield branch heads whose pull requests Finalization verified as merged."""
        for evidence in (receipt["evidence"] for row in self.deliveries for receipt in row["receipts"]
                         if receipt["stage"] == "finalization"):
            path = self.path / evidence["journal_path"]
            if not path.is_file() or file_digest(path) != evidence["revision"]:
                continue
            for repository in json.loads(path.read_bytes())["repositories"]:
                for row in repository["candidates"]:
                    if row["integration_method"] == "pr" and (row["pr_receipt"] or {}).get("state") == "MERGED":
                        yield row["original_tip"]

    def superseded_heads(self) -> Iterator[str]:
        """Yield the heads of superseded closures whose own files the merged closure contains."""
        for row in self.deliveries:
            attempts = row.get("closure_attempts", [])
            if len(attempts) < 2 or attempts[-1]["state"] != "published":
                continue
            final, = (receipt["evidence"] for receipt in row["receipts"] if receipt["stage"] == "finalization")
            shared = FirstClosure(self.path, final, attempts[-1]["parent"], attempts[-1]["head"]).shared
            merged = self.own_changes(attempts[-1], shared)
            yield from (attempt["head"] for attempt in attempts[:-1] if attempt["state"] == "superseded"
                        and attempt["head"] is not None and self.own_changes(attempt, shared) == merged)

    def own_changes(self, attempt: dict[str, Any], shared: set[str]) -> list[tuple[str, Any]]:
        """Return the paths, modes and blobs of a closure without the files that all deliveries share."""
        trees = (commit_tree(self.main, attempt[name]) for name in ("parent", "head"))
        return [row for row in changes_between(*trees) if row[0] not in shared]

    # The archive

    def current_archives(self) -> list[Path]:
        """Return the archives of this worktree. An earlier worktree of the specification has older ones."""
        for path in (self.archives.parent, self.archives):
            if os.path.lexists(path) and (path.is_symlink() or not path.is_dir()):
                raise Blocked(f"the archive needs a directory of its own: {path}")
        return sorted(path for path in self.archives.glob("*") if path.name > self.created)

    def finished_archive(self) -> tuple[Path, Files] | None:
        """Return the last archive with all its evidence, after a comparison of every file with the manifest.

        Scoped records can still be at their own place. When they changed there, the archive is outdated.
        """
        for archive in reversed(self.current_archives()):
            listed = read_manifest(archive)
            if listed is None:
                continue
            for name, row in listed.items():
                path = archive / name
                if not os.path.lexists(path) and name.startswith(f"{RECORDS}/"):
                    _, kind, rest = name.split("/", 2)
                    path = self.scopes[kind] / rest
                    if not os.path.lexists(path) or described(path, name) != row:
                        return None
                elif not os.path.lexists(path) or described(path, name) != row:
                    raise Blocked(f"the archive differs from its manifest at {name}: {archive}")
            return archive, listed
        return None

    def scoped_records(self) -> Files:
        rows = (described(path, f"{RECORDS}/{kind}/{path.relative_to(scope).as_posix()}")
                for kind, scope in self.scopes.items() if os.path.lexists(scope) for path in regular_files(scope))
        return {row["path"]: row for row in rows}

    def archive(self) -> Path | None:
        """Return an archive that holds the evidence and lists the scoped records, and create it when none does."""
        wanted = {name: described(self.path / name, name) for name in self.evidence} | self.scoped_records()
        finished = self.finished_archive()
        if finished is not None:
            archive, listed = finished
            free = all(not os.path.lexists(archive / RECORDS / kind) for kind, scope in self.scopes.items()
                       if os.path.lexists(scope))
            if free and all(listed.get(name) == row for name, row in wanted.items()):
                return archive
        elif not wanted:
            return None
        private_directory(self.archives.parent)
        private_directory(self.archives)
        archive = self.new_directory()
        for name in self.evidence:
            target = archive / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            copy_file(self.path / name, target)
            if described(target, name) != wanted[name]:
                raise Blocked(f"the archived copy differs from {self.path / name}")
        manifest = {"schema_version": 1, "worktree": str(self.path), "files": [wanted[name] for name in sorted(wanted)]}
        replace_durably(archive / MANIFEST, (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode())
        return archive

    def new_directory(self) -> Path:
        """Create an archive that is younger than the worktree. A name has a resolution of one second."""
        while True:
            path = self.archives / datetime.now(timezone.utc).strftime(STAMP)
            if path.name > self.created and not os.path.lexists(path):
                path.mkdir(mode=0o700)
                return path
            sleep(0.1)

    def move_records(self, archive: Path) -> None:
        for kind, scope in self.scopes.items():
            if os.path.lexists(scope):
                private_directory(archive / RECORDS)
                self.move(scope, archive / RECORDS / kind)

    def move_back(self, archive: Path) -> None:
        """Return the records to their own place. A record that was written there again keeps the old one archived."""
        for kind, scope in self.scopes.items():
            moved = archive / RECORDS / kind
            if not os.path.lexists(moved):
                continue
            if not os.path.lexists(scope):
                self.move(moved, scope)
                continue
            for path in list(regular_files(moved)):
                target = scope / path.relative_to(moved)
                if target.parent == scope and not os.path.lexists(target):
                    self.move(path, target)

    def return_records(self) -> list[str]:
        """Give a worktree that stays the records that an interrupted cleanup moved. Name what prevents it."""
        if self.entry is None or not os.path.lexists(self.path):
            return []
        try:
            if finished := self.finished_archive():
                self.move_back(finished[0])
        except (Blocked, OSError) as error:
            return [f"the scoped records stay in the archive: {error}"]
        return []

    @staticmethod
    def move(source: Path, target: Path) -> None:
        if os.path.lexists(target):
            raise Blocked(f"the destination exists: {target}")
        os.rename(source, target)
        sync_directory(target.parent)
        sync_directory(source.parent)

    def late_reasons(self, archive: Path | None) -> list[str]:
        """Check the files again, because Git removes ignored files without a question."""
        listed = {} if archive is None else read_manifest(archive) or {}
        found = [*self.change_reasons(), *self.ignored_reasons()]
        return found + [f"evidence changed after it was archived: {name}" for name in self.evidence
                        if described(self.path / name, name) != listed.get(name)]

    # Steps

    def run(self) -> list[str]:
        """Remove the worktree and return nothing, or return the reasons why it stays."""
        if reasons := self.reasons():
            return [*reasons, *self.return_records()]
        archive = self.archive() if os.path.lexists(self.path) else self.finished_archive()[0]
        if archive is not None:
            self.move_records(archive)
        if registration(self.main, self.path) is not None:
            try:
                if os.path.lexists(self.path) and (reasons := self.late_reasons(archive)):
                    if archive is not None:
                        self.move_back(archive)
                    return reasons
                change(self.main, "worktree", "remove", str(self.path))
            except (Blocked, OSError) as error:
                if archive is not None and os.path.lexists(self.path):
                    self.move_back(archive)
                raise Blocked(f"{self.path}: {error}") from error
        save_workspace(self.common_dir, {**self.record, "state": "removed", "removed_at": timestamp()})
        return []


def cleanup(work: Path, spec: str, owner_request: bool) -> dict[str, Any]:
    """Remove the worktree of a specification when every condition holds."""
    root, common_dir = working_repository(work)
    main = main_checkout(root, common_dir)
    if root != main:
        raise Blocked(f"a cleanup starts from the main checkout: {main}")
    with SessionLocks([(root, common_dir)], spec=session_spec(root, spec), own_checkouts=False) as locks:
        identity = str(locks.spec)
        record = load_workspace(common_dir, identity)
        if record is None:
            raise Blocked(f"no workspace record exists for {identity}")
        if record["state"] == "intended":
            raise Blocked(unfinished_message(record))
        reasons = []
        if record["state"] == "ready":
            locks.own_worktree(Path(record["path"]))
            upstream_tip(main, record["base"])
            reasons = Cleanup(main, common_dir, identity, record, owner_request).run()
        home = record["home_branch"]
        command = ["git", "-C", str(main), "branch", "-d", home] if not reasons and branch_tip(main, home) else None
        return {"removed": not reasons, "path": record["path"], "reasons": reasons, "home_branch_command": command}
