#!/usr/bin/env python3
"""Provision worktrees for specifications between real processes in disposable repositories."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Timer
from time import monotonic, sleep
from types import ModuleType
from typing import Any
import unittest
from unittest.mock import patch

from delivery_state import Work, bind, overlap, record_digest


def fixture_module(name: str, file: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LOCKS = fixture_module("lock_fixture", "check-delivery-locks.py")
HANDOFFS = fixture_module("handoff_fixture", "check-delivery-handoffs.py")

SESSION = Path(__file__).resolve().with_name("delivery-session.py")
TEMPLATE = Path(__file__).resolve().parents[1] / "templates/.ai/context/runbook.md"
ORIGIN = "https://github.com/example/delivery.git"
# Names the same repository as ORIGIN, and lets a local command serve the transfer.
SSH_ORIGIN = "git@github.com:example/delivery.git"
SPEC = ".ai/specs/change.md"
OTHER = ".ai/specs/other.md"
RUNBOOK = ".ai/context/runbook.md"
TEXT = "# Example\n\n## Goal\nDeliver.\n\n## Acceptance Criteria\n- Pass.\n"
SECRET = "synthetic-value-4711"
LIMIT = LOCKS.LIMIT
WORKSPACE_FIELDS = {"schema_version", "spec", "base", "base_tip", "state", "path", "home_branch", "created_by_run",
                    "created_at", "removed_at", "setup"}
# The fields of a delivery record that the version before worktrees wrote.
EARLIER_FIELDS = {"schema_version", "identity", "root", "starting_tip", "original_digest", "original_blob",
                  "testing_policy", "stage", "intent", "receipts", "pending_provider_effects",
                  "provider_retry_deadlines"}
UNCONFIGURED = "environment: not configured"

# Stands in for git and stops at the creation of a worktree, so a test can kill the session there.
PAUSING_GIT = """#!/bin/bash
if [[ " $* " == *" worktree add "* ]]; then
  if [ "$PAUSE_AT" = after ]; then "$REAL_GIT" "$@" || exit $?; fi
  if [ "$PAUSE_AT" = branch ]; then "$REAL_GIT" -C "$PAUSE_ROOT" branch "$PAUSE_BRANCH" "$PAUSE_TIP"; fi
  echo $$ > "$PAUSE_MARK.part"
  mv "$PAUSE_MARK.part" "$PAUSE_MARK"
  exec sleep 60
fi
exec "$REAL_GIT" "$@"
"""


def digest(value: str | bytes) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def git(root: Path, *arguments: str) -> str:
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(root), *arguments],
                                   text=True, stderr=subprocess.PIPE).strip()


def write(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def runbook(*commands: str) -> str:
    return "\n".join(("# Runbook", "", "## Commands", "test:      true", *commands, "", "## Procedures", ""))


def tree(root: Path, *skipped: str) -> dict[str, tuple[int, bytes | str | None]]:
    """Return the mode and content of every entry below a directory."""
    entries: dict[str, tuple[int, bytes | str | None]] = {}
    for directory, names, files in os.walk(root):
        if Path(directory) == root:
            names[:] = [name for name in names if name not in skipped]
            files = [name for name in files if name not in skipped]
        for name in (*names, *files):
            path = Path(directory) / name
            mode = path.lstat().st_mode
            content = os.readlink(path) if stat.S_ISLNK(mode) else path.read_bytes() if stat.S_ISREG(mode) else None
            entries[path.relative_to(root).as_posix()] = (mode, content)
    return entries


def checkout_state(root: Path) -> dict[str, Any]:
    """Everything of one checkout that a run elsewhere must leave alone."""
    index = Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "index"))
    return {
        "branch": git(root, "rev-parse", "--symbolic-full-name", "HEAD"), "head": git(root, "rev-parse", "HEAD"),
        "index": digest(index.read_bytes()), "files": tree(root, ".git", ".worktrees"),
        "status": git(root, "status", "--porcelain=v1", "--untracked-files=all"),
    }


class WorkspaceFixture(unittest.TestCase):
    """A main checkout behind its origin, reached through a path with a space."""

    run_session = LOCKS.LockFixture.run_session
    open_session = LOCKS.LockFixture.open_session
    assert_holder = LOCKS.LockFixture.assert_holder
    refused = LOCKS.LockFixture.refused
    opens = LOCKS.LockFixture.opens
    standalone = staticmethod(LOCKS.LockFixture.standalone)

    @classmethod
    def setUpClass(cls) -> None:
        temporary = TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.seed = Path(temporary.name).resolve() / "seed"
        author, main = cls.seed / "author", cls.seed / "main checkout"
        author.mkdir(parents=True)
        for command in (("init", "-q", "-b", "main"), ("config", "user.name", "Workspace Test"),
                        ("config", "user.email", "workspace@example.invalid")):
            git(author, *command)
        for relative, content in {
            SPEC: TEXT, OTHER: TEXT, RUNBOOK: runbook(), ".ai/memory/state.md": "Initial state.\n",
            "product.txt": "first\n", "notes.txt": "first\n", "tool.sh": "#!/bin/sh\n",
            ".gitignore": ".env*\n!.env.example\nnode_modules/\n", ".env.example": "KEY=\n",
        }.items():
            write(author, relative, content)
        (author / "tool.sh").chmod(0o755)
        git(author, "add", "--", ".")
        git(author, "commit", "-qm", "Add fixture files")
        git(cls.seed, "clone", "-q", "--bare", str(author), str(cls.seed / "origin.git"))
        shutil.copytree(author, main, symlinks=True)
        # No clone, so the repository does not know the default branch of its remote.
        git(main, "remote", "add", "origin", SSH_ORIGIN)
        git(main, "update-ref", "refs/remotes/origin/main", "HEAD")

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve() / "work"
        shutil.copytree(self.seed, self.base, symlinks=True)
        self.author, self.main = self.base / "author", self.base / "main checkout"
        self.origin = self.base / "origin.git"
        self.common = self.main / ".git"
        self.workspaces = self.common / "orchestrail-worktrees"
        self.records = self.common / "orchestrail-delivery"
        self.exclude = self.common / "info/exclude"
        home = self.base / "home"
        home.mkdir()
        environment = patch.dict(os.environ, {
            "HOME": str(home), "XDG_STATE_HOME": str(self.base / "state"), "GIT_CONFIG_GLOBAL": "/dev/null"})
        environment.start()
        self.addCleanup(environment.stop)
        os.environ.pop("XDG_CONFIG_HOME", None)
        transfer = write(self.base, "transfer", f"#!/bin/sh\nexec git upload-pack '{self.origin}'\n")
        transfer.chmod(0o755)
        git(self.main, "config", "core.sshCommand", f"'{transfer}'")
        git(self.main, "config", "ssh.variant", "simple")
        self.stale = git(self.main, "rev-parse", "HEAD")
        self.live = self.advance({"product.txt": "second\n"})

    # Repository changes

    def advance(self, files: dict[str, str], *removed: str) -> str:
        """Commit on the origin branch, as another contributor does, and return the new tip."""
        for relative, content in files.items():
            write(self.author, relative, content)
            git(self.author, "add", "-f", "--", relative)
        for relative in removed:
            git(self.author, "rm", "-rq", "--", relative)
        git(self.author, "commit", "-qm", "Advance the base")
        git(self.author, "push", "-q", str(self.origin), "main")
        return git(self.author, "rev-parse", "HEAD")

    def fetch(self) -> str:
        git(self.main, "fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main")
        return git(self.main, "rev-parse", "refs/remotes/origin/main")

    def linked(self, name: str, *, branch: str | None = None, tip: str | None = None) -> Path:
        path = self.base / name
        git(self.main, "worktree", "add", "-q", "--no-track", "-b", branch or f"fixture-{name}", str(path),
            tip or self.fetch())
        return path

    def current_base(self) -> None:
        """Let the local base branch match and track the origin, as the earlier version required."""
        git(self.main, "switch", "-qc", "owner-work", self.fetch())
        git(self.main, "branch", "-f", "--no-track", "main", self.live)
        git(self.main, "config", "branch.main.remote", "origin")
        git(self.main, "config", "branch.main.merge", "refs/heads/main")

    # Sessions

    @staticmethod
    def provisioning(root: Path, spec: str = SPEC, *extra: str) -> list[str]:
        return ["--provision", "--root", str(root), "--spec", spec, "--base", "main", *extra]

    def provision(self, spec: str = SPEC, *extra: str, root: Path | None = None) -> dict[str, Any]:
        """Provision a specification and return the successful reply."""
        status, replies = self.run_session(self.provisioning(root or self.main, spec, *extra))
        self.assertEqual((status, len(replies), replies[0]["ok"]), (0, 1, True), replies)
        self.assertLessEqual({"workspace", "created", "warnings", "missing_env"}, set(replies[0]))
        return replies[0]

    def path(self, spec: str = SPEC) -> Path:
        return self.main / ".worktrees" / Path(spec).stem

    def delivery(self, root: Path, spec: str = SPEC, *extra: str, tip: str | None = None) -> list[str]:
        return ["--root", str(root), "--spec", spec, "--base", "main", "--origin", ORIGIN,
                "--target-tip", tip or self.live, "--repository-id", "12", *extra]

    def send(self, process: subprocess.Popen[str], action: str, **request: Any) -> dict[str, Any]:
        process.stdin.write(json.dumps({"action": action, **request}) + "\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    def ask(self, process: subprocess.Popen[str], action: str, **request: Any) -> Any:
        reply = self.send(process, action, **request)
        self.assertTrue(reply["ok"], reply)
        return reply["result"]

    def begin_draft(self, process: subprocess.Popen[str]) -> None:
        self.ask(process, "check-policy", target_tip=self.live, policy={
            "repository": "example/delivery", "repository_id": 12, "target": "main", "target_tip": self.live,
            "allow_merge_commit": True, "linear_history": False, "strict_up_to_date": False,
            "auto_delete_heads": False})
        self.ask(process, "begin-draft")

    # Observations

    def record_file(self, spec: str = SPEC) -> Path:
        return self.workspaces / f"{digest(spec)}.json"

    def workspace(self, spec: str = SPEC) -> dict[str, Any]:
        path = self.record_file(spec)
        self.assertTrue(path.is_file(), "no workspace record exists")
        return json.loads(path.read_text())

    def delivery_records(self) -> list[dict[str, Any]]:
        return [json.loads(path.read_text()) for path in self.records.glob("*.json")]

    def registered(self) -> list[Path]:
        rows = git(self.main, "worktree", "list", "--porcelain").splitlines()
        return [Path(row.removeprefix("worktree ")) for row in rows if row.startswith("worktree ")]

    def repository_state(self) -> dict[str, Any]:
        """Everything that a refused start leaves unchanged. Fetched objects and lock files are not in it."""
        return {
            "main": checkout_state(self.main), "directory": tree(self.main, ".git").keys(),
            "branches": git(self.main, "for-each-ref", "refs/heads", "refs/tags", "refs/stash"),
            "worktrees": git(self.main, "worktree", "list", "--porcelain"),
            "config": (self.common / "config").read_bytes(),
            "exclude": self.exclude.read_bytes() if self.exclude.exists() else None,
            "workspaces": tree(self.workspaces) if self.workspaces.exists() else {},
            "deliveries": self.delivery_records(),
        }

    def assert_refused(self, arguments: list[str], *named: str, code: str | None = None) -> dict[str, Any]:
        """Expect one refusal that names its cause and changes nothing."""
        before = self.repository_state()
        status, replies = self.run_session(arguments)
        self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
        for name in named:
            self.assertIn(name, replies[0]["error"])
        if code is not None:
            self.assertEqual(replies[0].get("code"), code, replies[0])
        self.assertEqual(self.repository_state(), before)
        return replies[0]

    # Owner steps

    def follow_steps(self, arguments: list[str], *named: str, stays: Callable[[], object] = lambda: None
                     ) -> dict[str, Any]:
        """Run the commands that the refusals print, exactly as written, until the session opens."""
        for number in range(4):
            before, kept = self.repository_state(), stays()
            status, replies = self.run_session(arguments)
            if status == 0:
                self.assertGreater(number, 0, "nothing was refused")
                return replies[0]
            self.assertEqual((self.repository_state(), stays()), (before, kept), "the refusal changed something")
            error = replies[0]["error"]
            for name in named:
                self.assertIn(name, error)
            commands = re.findall(r"`([^`]+)`", error)
            self.assertTrue(commands, f"the refusal names no command: {error}")
            for command in commands:
                done = subprocess.run(["bash", "-c", command], cwd="/", stdin=subprocess.DEVNULL, text=True,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMIT)
                self.assertEqual(done.returncode, 0, f"{command}: {done.stdout}")
        return self.fail("the named steps do not lead to a session")


class ProvisioningTests(WorkspaceFixture):
    """A new worktree, its record and what the main checkout sees of it."""

    def test_two_specifications_are_committed_at_once_and_the_main_checkout_stays_unchanged(self) -> None:
        write(self.main, "notes.txt", "staged\n")
        git(self.main, "add", "--", "notes.txt")
        write(self.main, "product.txt", "unstaged\n")
        write(self.main, "scratch/untracked.txt", "untracked\n").chmod(0o600)
        before, config = checkout_state(self.main), (self.common / "config").read_bytes()
        specs = (SPEC, OTHER)

        starts = [subprocess.Popen([sys.executable, "-B", str(SESSION), *self.provisioning(self.main, spec)],
                                   text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for spec in specs]
        for start in starts:
            output, errors = start.communicate(timeout=2 * LIMIT)
            self.assertEqual(start.returncode, 0, output + errors)
        roots = [self.path(spec) for spec in specs]
        with (self.open_session(self.delivery(roots[0], SPEC)), self.open_session(self.delivery(roots[1], OTHER))):
            commits = []
            for root in roots:
                write(root, f"{root.name}.txt", "delivered\n")
                git(root, "add", "--", f"{root.name}.txt")
                commits.append(subprocess.Popen(["git", "-C", str(root), "commit", "-qm", "Deliver a file"],
                                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
            for commit in commits:
                output, _ = commit.communicate(timeout=LIMIT)
                self.assertEqual(commit.returncode, 0, output)

        for spec, root in zip(specs, roots):
            self.assertEqual(git(root, "rev-parse", "HEAD^"), self.live)
            self.assertEqual(git(root, "symbolic-ref", "HEAD"), f"refs/heads/spec/{root.name}")
            self.assertEqual(git(root, "status", "--porcelain"), "")
        self.assertEqual(checkout_state(self.main), before)
        self.assertEqual(git(self.main, "rev-parse", "refs/heads/main"), self.stale)
        self.assertEqual((self.common / "config").read_bytes(), config)

    def test_the_workspace_record_describes_the_worktree_and_is_private(self) -> None:
        reply = self.provision()
        record = self.workspace()
        self.assertTrue(reply["created"])
        self.assertEqual(reply["workspace"], record)
        self.assertEqual(set(record), WORKSPACE_FIELDS)
        self.assertRegex(record.pop("created_at"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(record, {
            "schema_version": 1, "spec": SPEC, "base": "main", "base_tip": self.live, "state": "ready",
            "path": str(self.path()), "home_branch": "spec/change", "created_by_run": True, "removed_at": None,
            "setup": None})
        self.assertEqual(stat.S_IMODE(self.workspaces.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.record_file().stat().st_mode), 0o600)
        self.assertEqual([path.name for path in self.workspaces.iterdir()], [self.record_file().name])

    def test_the_exclude_entry_is_added_once_and_other_content_stays(self) -> None:
        for label, content in {"no final newline": b"# kept\n/local", "no file": None}.items():
            with self.subTest(exclude=label):
                spec = f".ai/specs/{label.replace(' ', '-')}.md"
                self.exclude.unlink(missing_ok=True)
                if content is not None:
                    self.exclude.write_bytes(content)
                self.provision(spec)
                self.provision(f"{spec.removesuffix('.md')}-second.md")
                expected = b"" if content is None else content + b"\n"
                self.assertEqual(self.exclude.read_bytes(), expected + b"/.worktrees/\n")

    def test_a_repeated_start_returns_the_recorded_worktree_with_its_commits(self) -> None:
        first = self.provision()
        root = self.path()
        write(root, "delivered.txt", "delivered\n")
        git(root, "add", "--", "delivered.txt")
        git(root, "commit", "-qm", "Deliver a file")
        write(root, "product.txt", "in progress\n")
        self.advance({"product.txt": "third\n"})
        before = checkout_state(root)
        for start in (self.main, root, self.linked("elsewhere")):
            with self.subTest(start=start.name):
                reply = self.provision(root=start)
                self.assertEqual((reply["created"], reply["workspace"]), (False, first["workspace"]))
                self.assertEqual(checkout_state(root), before)

    def test_simultaneous_starts_of_one_specification_create_one_worktree(self) -> None:
        starts = [subprocess.Popen([sys.executable, "-B", str(SESSION), *self.provisioning(self.main)],
                                   text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(3)]
        replies = []
        for start in starts:
            output, errors = start.communicate(timeout=2 * LIMIT)
            self.assertTrue(output, errors)
            replies.append(json.loads(output))
        self.assertEqual(sum(reply["ok"] and reply["created"] for reply in replies), 1, replies)
        self.assertEqual({reply["code"] for reply in replies if not reply["ok"]} - {"spec-busy"}, set())
        self.assertEqual(self.registered(), [self.main, self.path()])

    def test_a_start_beside_an_open_session_of_the_specification_is_refused(self) -> None:
        self.provision()
        with self.open_session(self.standalone(self.path(), "--spec", SPEC)) as holder:
            reply = self.refused(self.provisioning(self.main), "spec-busy")
            self.assert_holder(reply, "spec", holder.pid, SPEC, self.path())
        with self.open_session(self.standalone(self.main)):
            self.assertTrue(self.provision(OTHER)["created"])

    def test_a_creation_waits_for_the_allocation_lock(self) -> None:
        directory = self.common / "orchestrail-locks"
        directory.mkdir(mode=0o700)
        path = directory / "allocation.lock"
        path.touch(mode=0o600)
        with path.open("rb") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            released: list[float] = []

            def release() -> None:
                released.append(monotonic())
                fcntl.flock(holder, fcntl.LOCK_UN)

            timer = Timer(2, release)
            timer.start()
            try:
                self.provision()
                finished = monotonic()
            finally:
                timer.join()
        self.assertGreater(finished, released[0])

    def test_a_bugfix_task_keeps_one_specification_in_both_task_directories(self) -> None:
        task, finished = ".ai/tasks/todo/task-7-broken-total", ".ai/tasks/completed/task-7-broken-total"
        reply = self.provision(task)
        self.assertEqual((reply["workspace"]["spec"], reply["workspace"]["home_branch"]),
                         (task, "spec/task-7-broken-total"))
        root = self.path(task)
        self.assertEqual(reply["workspace"]["path"], str(root))
        write(root, f"{finished}/state.md", "# State\n")
        self.assertEqual(self.provision(finished)["workspace"], reply["workspace"])
        for held, requested in ((task, finished), (finished, task)):
            with self.subTest(held=held), self.open_session(self.standalone(root, "--spec", held)) as holder:
                refusal = self.refused(self.standalone(self.main, "--spec", requested), "spec-busy")
                self.assert_holder(refusal, "spec", holder.pid, task, root)


class RefusedStartTests(WorkspaceFixture):
    """Starts that stop before a write and name their cause."""

    def test_an_occupied_target_path_is_named(self) -> None:
        kinds: dict[str, Callable[[Path], object]] = {
            "a directory with a file": lambda path: write(path, "kept.txt", "kept\n"),
            "an empty directory": lambda path: path.mkdir(parents=True),
            "a dangling link": lambda path: (path.parent.mkdir(exist_ok=True), path.symlink_to("missing")),
        }
        for number, (label, occupy) in enumerate(kinds.items()):
            with self.subTest(path=label):
                spec = f".ai/specs/occupied-{number}.md"
                occupy(self.path(spec))
                self.assert_refused(self.provisioning(self.main, spec), str(self.path(spec)))

    def test_an_existing_home_branch_without_a_record_is_named(self) -> None:
        git(self.main, "branch", "spec/change", self.fetch())
        self.assert_refused(self.provisioning(self.main), "spec/change")
        adoptable = self.linked("adoptable")
        before = checkout_state(adoptable)
        self.assert_refused(self.provisioning(adoptable), "spec/change")
        self.assertEqual(checkout_state(adoptable), before)

    def test_a_base_that_tracks_the_worktree_directory_stops_the_start(self) -> None:
        self.advance({".worktrees/tracked.txt": "tracked\n"})
        self.assert_refused(self.provisioning(self.main), ".worktrees/")

    def test_a_worktree_directory_that_leads_elsewhere_stops_the_start(self) -> None:
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        (self.main / ".worktrees").symlink_to(elsewhere)
        self.assert_refused(self.provisioning(self.main), ".worktrees")
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_a_base_without_the_knowledge_base_stops_the_start(self) -> None:
        self.advance({}, ".ai")
        self.assert_refused(self.provisioning(self.main), "--in-place", code="knowledge-untracked")

    def test_an_origin_that_cannot_be_reached_stops_the_start(self) -> None:
        self.origin.rename(self.base / "gone.git")
        self.assert_refused(self.provisioning(self.main), "origin")

    def test_a_specification_that_only_the_current_checkout_holds_is_named(self) -> None:
        drafted = ".ai/specs/drafted.md"
        write(self.main, drafted, TEXT)
        self.assert_refused(self.provisioning(self.main, drafted), drafted)

    def test_a_specification_that_only_its_worktree_holds_is_resolved_there(self) -> None:
        drafted = ".ai/specs/drafted.md"
        first = self.provision(drafted)
        root = Path(first["workspace"]["path"])
        write(root, drafted, TEXT)
        self.assertFalse((self.main / drafted).exists())
        reply = self.provision(drafted)
        self.assertEqual((reply["created"], reply["workspace"]), (False, first["workspace"]))
        self.assertEqual((root / drafted).read_text(), TEXT)

    def test_a_name_that_cannot_be_a_branch_stops_the_start(self) -> None:
        self.assert_refused(self.provisioning(self.main, ".ai/specs/two words.md"), "spec/two words")

    def test_a_recorded_workspace_is_not_used_for_another_base(self) -> None:
        self.provision()
        arguments = self.provisioning(self.main)
        arguments[arguments.index("main", 5)] = "release"
        self.assert_refused(arguments, "main", "release")

    def test_a_damaged_workspace_record_is_named(self) -> None:
        self.provision()
        path, content = self.record_file(), self.record_file().read_text()
        for label, damaged in {
            "not JSON": "{broken", "a missing field": json.dumps({"schema_version": 1}),
            "another specification": content.replace(SPEC, OTHER), "an unknown state": content.replace("ready", "lost"),
        }.items():
            with self.subTest(record=label):
                path.write_text(damaged)
                self.assert_refused(self.provisioning(self.main), path.name)

    def test_a_delivery_of_the_earlier_version_keeps_its_checkout(self) -> None:
        self.current_base()
        root = self.linked("earlier")
        self.opens(self.delivery(root))
        self.assert_refused(self.provisioning(self.main), str(root))


class InterruptedStartTests(WorkspaceFixture):
    """Sessions that are killed while they create a worktree."""

    def kill_start(self, moment: str, spec: str = SPEC) -> None:
        """Kill a start at one moment of the creation of its worktree."""
        directory, mark = self.base / "pausing", self.base / f"mark-{moment}"
        directory.mkdir(exist_ok=True)
        (directory / "git").write_text(PAUSING_GIT)
        (directory / "git").chmod(0o755)
        environment = {
            **os.environ, "PATH": f"{directory}{os.pathsep}{os.environ['PATH']}", "REAL_GIT": shutil.which("git"),
            "PAUSE_AT": moment, "PAUSE_MARK": str(mark), "PAUSE_ROOT": str(self.main),
            "PAUSE_BRANCH": f"spec/{Path(spec).stem}", "PAUSE_TIP": self.live}
        with subprocess.Popen([sys.executable, "-B", str(SESSION), *self.provisioning(self.main, spec)], text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment) as process:
            deadline = monotonic() + LIMIT
            while not mark.exists() and process.poll() is None and monotonic() < deadline:
                sleep(0.02)
            process.kill()
            output, errors = process.communicate(timeout=LIMIT) if not mark.exists() else ("", "")
        self.assertTrue(mark.exists(), f"the start ended before it created a worktree: {output}{errors}")
        os.kill(int(mark.read_text()), signal.SIGKILL)

    def test_a_start_that_was_killed_during_the_creation_is_completed(self) -> None:
        write(self.main, "product.txt", "unstaged\n")
        before = checkout_state(self.main)
        for number, moment in enumerate(("before", "branch", "after")):
            with self.subTest(killed=moment):
                spec = f".ai/specs/killed-{number}.md"
                self.kill_start(moment, spec)
                self.assertEqual(self.workspace(spec)["state"], "intended")
                self.assertEqual(checkout_state(self.main), before)
                record = self.provision(spec)["workspace"]
                root = self.path(spec)
                self.assertEqual((record["state"], record["path"], record["base_tip"], record["created_by_run"]),
                                 ("ready", str(root), self.live, True))
                self.assertEqual(git(root, "rev-parse", "HEAD"), self.live)
                self.assertEqual(git(root, "symbolic-ref", "HEAD"), f"refs/heads/spec/{root.name}")
                self.assertEqual(git(root, "status", "--porcelain"), "")
                self.assertEqual(checkout_state(self.main), before)
        self.assertEqual(self.exclude.read_text().splitlines().count("/.worktrees/"), 1)

    def test_a_start_that_was_killed_before_the_creation_uses_the_live_base(self) -> None:
        self.kill_start("before")
        self.live = self.advance({"product.txt": "third\n"})
        self.assertEqual(self.provision()["workspace"]["base_tip"], self.live)
        self.assertEqual(git(self.path(), "rev-parse", "HEAD"), self.live)

    def test_an_interrupted_start_does_not_take_what_differs_from_its_record(self) -> None:
        def commit_there(root: Path) -> None:
            git(root, "commit", "-q", "--allow-empty", "-m", "Change the worktree")

        def foreign_branch(root: Path) -> None:
            git(self.main, "branch", f"spec/{root.name}", self.stale)

        def foreign_directory(root: Path) -> None:
            write(root, "kept.txt", "kept\n")

        def switch_there(root: Path) -> None:
            git(root, "switch", "-qc", "another-branch")

        for number, (moment, change) in enumerate((
                ("after", commit_there), ("after", switch_there), ("before", foreign_branch),
                ("before", foreign_directory))):
            with self.subTest(change=change.__name__):
                spec = f".ai/specs/changed-{number}.md"
                (self.base / f"mark-{moment}").unlink(missing_ok=True)
                self.kill_start(moment, spec)
                root = self.path(spec)
                change(root)
                named = f"spec/{root.name}" if change is foreign_branch else str(root)
                self.assert_refused(self.provisioning(self.main, spec), named)

    def test_a_session_lost_before_the_setup_leaves_the_setup_to_the_next_start(self) -> None:
        self.live = self.advance({RUNBOOK: runbook("setup:     true")})
        self.provision()
        with self.open_session(self.standalone(self.path(), "--spec", SPEC)) as process:
            process.kill()
            process.wait(timeout=LIMIT)
        reply = self.provision()
        self.assertEqual((reply["created"], reply["workspace"]["setup"], reply["setup"]["required"]),
                         (False, None, True))


class AdoptionTests(WorkspaceFixture):
    """Starts in a linked worktree that already exists."""

    def test_a_suitable_linked_worktree_is_adopted(self) -> None:
        root = self.linked("suitable")
        write(root, "untracked.txt", "untracked\n")
        write(root, ".env", SECRET)
        files, main = tree(root, ".git"), checkout_state(self.main)
        reply = self.provision(root=root / ".ai")
        record = reply["workspace"]
        self.assertFalse(reply["created"])
        self.assertEqual((record["path"], record["created_by_run"], record["base_tip"], record["state"]),
                         (str(root), False, self.live, "ready"))
        self.assertEqual(git(root, "symbolic-ref", "HEAD"), "refs/heads/spec/change")
        self.assertEqual(git(root, "rev-parse", "HEAD"), self.live)
        self.assertEqual(git(self.main, "rev-parse", "refs/heads/fixture-suitable"), self.live)
        self.assertEqual(tree(root, ".git"), files)
        self.assertEqual(checkout_state(self.main), main)
        self.assertFalse((self.main / ".worktrees").exists())
        self.assertEqual(self.provision()["workspace"], record)

    def test_an_unsuitable_linked_worktree_stays_unchanged_and_a_new_one_is_created(self) -> None:
        self.fetch()
        git(self.main, "config", "orchestrail.protectedBranch", "guarded/*")

        def hidden(root: Path) -> None:
            git(root, "update-index", "--assume-unchanged", "product.txt")
            write(root, "product.txt", "hidden\n")

        def staged(root: Path) -> None:
            write(root, "product.txt", "staged\n")
            git(root, "add", "--", "product.txt")

        kinds: dict[str, tuple[dict[str, str], Callable[[Path], object]]] = {
            "dirty": ({}, lambda root: write(root, "product.txt", "dirty\n")),
            "staged": ({}, staged),
            "hidden": ({}, hidden),
            "detached": ({}, lambda root: git(root, "switch", "-q", "--detach")),
            "behind": ({"tip": self.stale}, lambda root: None),
            "release": ({"branch": "release/1"}, lambda root: None),
            "guarded": ({"branch": "guarded/line"}, lambda root: None),
        }
        for label, (options, prepare) in kinds.items():
            with self.subTest(worktree=label):
                root, spec = self.linked(label, **options), f".ai/specs/for-{label}.md"
                prepare(root)
                before = checkout_state(root)
                reply = self.provision(spec, root=root)
                self.assertTrue(reply["created"])
                self.assertEqual((reply["workspace"]["path"], reply["workspace"]["created_by_run"]),
                                 (str(self.path(spec)), True))
                self.assertEqual(checkout_state(root), before)

    def test_a_worktree_of_another_specification_is_not_adopted(self) -> None:
        self.provision()
        before = checkout_state(self.path())
        reply = self.provision(OTHER, root=self.path())
        self.assertTrue(reply["created"])
        self.assertEqual(reply["workspace"]["path"], str(self.path(OTHER)))
        self.assertEqual(checkout_state(self.path()), before)

    def test_a_linked_worktree_that_another_session_uses_is_not_adopted(self) -> None:
        root = self.linked("busy")
        before = checkout_state(root)
        with self.open_session(self.standalone(root)) as holder:
            reply = self.assert_refused(self.provisioning(root), str(root), code="worktree-busy")
            self.assert_holder(reply, "worktree", holder.pid, None, root)
        self.assertEqual(checkout_state(root), before)


class EnvironmentTests(WorkspaceFixture):
    """Setup commands, environment files and warnings."""

    def result(self, command: str, code: int) -> dict[str, Any]:
        return {"command_sha256": digest(command), "exit_code": code}

    def test_a_configured_setup_command_runs_in_the_worktree_and_is_recorded(self) -> None:
        command = "mkdir -p node_modules && printf ready > node_modules/marker"
        self.advance({RUNBOOK: runbook(f"setup:     {command}")})
        write(self.main, RUNBOOK, runbook("setup: touch from-the-main-checkout"))
        reply = self.provision()
        root = self.path()
        self.assertEqual(reply["setup"], {"command": command, "command_sha256": digest(command), "required": True})
        self.assertNotIn(UNCONFIGURED, reply["warnings"])
        self.assertFalse((root / "node_modules").exists())
        code = subprocess.run(["bash", "-c", reply["setup"]["command"]], cwd=root, timeout=LIMIT).returncode
        with self.open_session(self.standalone(root, "--spec", SPEC)) as process:
            self.ask(process, "record-setup", **self.result(command, code))
        stored = self.workspace()["setup"]
        self.assertRegex(stored.pop("finished_at"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(stored, self.result(command, 0))
        self.assertEqual((root / "node_modules/marker").read_text(), "ready")
        self.assertFalse((self.main / "node_modules").exists())
        self.assertFalse(self.provision()["setup"]["required"])
        write(root, RUNBOOK, runbook("setup: true"))
        self.assertEqual(self.provision()["setup"],
                         {"command": "true", "command_sha256": digest("true"), "required": True})

    def test_a_failed_setup_stops_the_run_before_development_and_keeps_the_worktree(self) -> None:
        self.live = self.advance({RUNBOOK: runbook("setup: exit 3")})
        self.provision()
        root = self.path()
        content = digest((root / SPEC).read_bytes())
        with self.open_session(self.delivery(root)) as process:
            self.begin_draft(process)
            self.ask(process, "accept-draft", report={
                "spec": SPEC, "verdict": "READY FOR DEVELOPMENT", "original_digest": content,
                "reviewed_digest": content, "review_evidence": "independent review receipt"})
            self.ask(process, "record-setup", **self.result("exit 3", 3))
            refusal = self.send(process, "begin-development")
            self.assertFalse(refusal["ok"], refusal)
            self.assertIn("setup", refusal["error"])
            self.assertIsNone(self.ask(process, "status")["intent"])
            self.assertEqual(self.workspace()["setup"]["exit_code"], 3)
            self.assertEqual(self.registered(), [self.main, root])
            self.assertTrue(self.record_file().is_file())
            self.ask(process, "record-setup", **self.result("exit 3", 0))
            self.ask(process, "begin-development")
        self.assertTrue((root / SPEC).is_file())

    def test_a_runbook_without_a_usable_setup_command_is_reported_as_not_configured(self) -> None:
        template = TEMPLATE.read_text()
        commands = template.split("\n## Commands\n", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(commands, r"(?m)^setup:", "the runbook template has no setup key")
        contents = {
            "no line": runbook(), "the template": template, "an empty value": runbook("setup:"),
            "another section": runbook() + "setup: touch guessed\n",
            "two commands": runbook("setup: touch first", "setup: touch second"),
        }
        for number, (label, content) in enumerate(contents.items()):
            with self.subTest(runbook=label):
                self.advance({RUNBOOK: content + f"\n<!-- {number} -->\n"})
                reply = self.provision(f".ai/specs/setup-{number}.md")
                self.assertIn(UNCONFIGURED, reply["warnings"])
                self.assertIsNone(reply["setup"])

    def test_a_setup_result_is_stored_only_for_a_workspace_and_only_when_it_is_valid(self) -> None:
        self.provision()
        before = self.record_file().read_bytes()
        valid = self.result("true", 0)
        for label, arguments, request in (
                ("no workspace", self.standalone(self.main, "--spec", OTHER), valid),
                ("no specification", self.standalone(self.path()), valid),
                ("a short digest", self.standalone(self.path(), "--spec", SPEC), {**valid, "command_sha256": "ab"}),
                ("a text status", self.standalone(self.path(), "--spec", SPEC), {**valid, "exit_code": "0"}),
                ("a boolean status", self.standalone(self.path(), "--spec", SPEC), {**valid, "exit_code": False}),
                ("no status", self.standalone(self.path(), "--spec", SPEC), {"command_sha256": digest("true")})):
            with self.subTest(request=label), self.open_session(arguments) as process:
                self.assertFalse(self.send(process, "record-setup", **request)["ok"])
                self.assertEqual(self.record_file().read_bytes(), before)
        self.assertEqual([path.name for path in self.workspaces.iterdir()], [self.record_file().name])

    def test_missing_environment_files_are_named_and_never_copied(self) -> None:
        names = [".env", "backend/.env.local", "with space/.env"]
        for name in names:
            write(self.main, name, f"KEY={SECRET}\n")
        arguments = self.provisioning(self.main)
        result = subprocess.run([sys.executable, "-B", str(SESSION), *arguments], text=True, capture_output=True,
                                timeout=LIMIT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        reply = json.loads(result.stdout)
        self.assertEqual(sorted(reply["missing_env"]), names)
        self.assertNotIn(SECRET, result.stdout + result.stderr)
        root = self.path()
        for name in names:
            self.assertFalse(os.path.lexists(root / name))
        self.assertTrue((root / ".env.example").is_file())
        for place in (root, self.common):
            for name, (_, content) in tree(place).items():
                self.assertNotIn(SECRET.encode(), content if isinstance(content, bytes) else b"", name)
        write(root, ".env", "KEY=\n")
        self.assertEqual(sorted(self.provision(OTHER)["missing_env"]), names)

    def test_only_the_first_worktree_warns_about_commands_from_the_repository_root(self) -> None:
        first, second = self.provision(), self.provision(OTHER)
        self.assertEqual([sum(".worktrees/" in warning for warning in reply["warnings"]) for reply in (first, second)],
                         [1, 0])


class InPlaceTests(WorkspaceFixture):
    """Runs that work in the current checkouts."""

    def test_an_in_place_delivery_needs_no_state_of_the_local_base_branch(self) -> None:
        git(self.main, "switch", "-qc", "owner-work", self.fetch())
        for label, prepare in (("behind", lambda: None), ("absent", lambda: git(self.main, "branch", "-D", "main"))):
            with self.subTest(local_base=label):
                prepare()
                before = checkout_state(self.main)
                with self.open_session(self.delivery(self.main)) as holder:
                    for arguments in (self.delivery(self.main, OTHER), self.standalone(self.main)):
                        reply = self.refused(arguments, "worktree-busy")
                        self.assert_holder(reply, "worktree", holder.pid, SPEC, self.main)
                self.assertEqual(checkout_state(self.main), before)
                self.assertFalse((self.main / ".worktrees").exists() or self.workspaces.exists())
                self.assertEqual(["workspace" in record for record in self.delivery_records()], [False])


class MultiRepositoryTests(WorkspaceFixture):
    """A project root that is no repository, with repositories directly below it."""

    def setUp(self) -> None:
        super().setUp()
        self.project = self.base / "project"
        write(self.project, SPEC, TEXT)
        for name in ("backend", "frontend", "worker"):
            shutil.copytree(self.main, self.project / name, symlinks=True)

    def in_project(self, *repositories: str, spec: str = SPEC) -> list[str]:
        """Name the participating repositories of a run, as its other commands do."""
        return self.standalone(self.project, "--spec", spec,
                               *(argument for name in repositories for argument in ("--repo", name)))

    def spec_lock(self, state: Path) -> Path:
        key = digest(f"{self.project}\n{SPEC}")
        return state / "orchestrail/locks" / f"spec-{key}.lock"

    def test_different_repository_sets_of_one_specification_exclude_each_other(self) -> None:
        with self.open_session(self.in_project("backend", "frontend")) as holder:
            for label, arguments in {
                "another set": self.in_project("worker"),
                "an overlapping set": self.in_project("worker", "backend"),
                "the archive alias": self.in_project("worker", spec=".ai/specs/completed/change.md"),
            }.items():
                with self.subTest(contender=label):
                    reply = self.refused(arguments, "spec-busy")
                    self.assert_holder(reply, "spec", holder.pid, SPEC, self.project)
            path = self.spec_lock(self.base / "state")
            self.assertTrue(path.is_file())
            self.assertEqual((stat.S_IMODE(path.stat().st_mode), stat.S_IMODE(path.parent.stat().st_mode)),
                             (0o600, 0o700))
            self.opens(self.in_project("worker", spec=OTHER))
        self.opens(self.in_project("worker"))

    def test_the_state_directory_defaults_to_the_home_directory(self) -> None:
        with patch.dict(os.environ):
            del os.environ["XDG_STATE_HOME"]
            self.opens(self.in_project("backend"))
        self.assertTrue(self.spec_lock(self.base / "home/.local/state").is_file())

    def test_a_run_holds_every_participating_checkout_and_creates_no_worktree(self) -> None:
        before = {name: checkout_state(self.project / name) for name in ("backend", "frontend", "worker")}
        with self.open_session(self.in_project("frontend", "backend")) as holder:
            for name in ("backend", "frontend"):
                with self.subTest(repository=name):
                    reply = self.refused(self.standalone(self.project / name), "worktree-busy")
                    self.assert_holder(reply, "worktree", holder.pid, SPEC, self.project / name)
            self.refused(self.in_project("worker", "backend", spec=OTHER), "worktree-busy")
            self.opens(self.standalone(self.project / "worker"))
        status, replies = self.run_session(self.provisioning(self.project))
        self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
        self.assertIn("multi-repository", replies[0]["error"])
        for name, state in before.items():
            self.assertEqual(checkout_state(self.project / name), state)
            self.assertFalse((self.project / name / ".worktrees").exists())
            self.assertFalse((self.project / name / ".git/orchestrail-worktrees").exists())

    def test_an_unresolved_delivery_in_a_participating_checkout_stops_the_run(self) -> None:
        backend = self.project / "backend"
        identity = {"origin": "example/delivery", "repository_id": 12, "spec": OTHER, "base": "main"}
        key = digest(json.dumps(identity, sort_keys=True, separators=(",", ":")))
        write(backend, f".git/orchestrail-delivery/{key}.json", json.dumps({
            "schema_version": 1, "identity": identity, "root": str(backend), "stage": "draft",
            "intent": {"operation": "draft"}, "receipts": [], "pending_provider_effects": {}}))
        (backend / ".git/orchestrail-delivery").chmod(0o700)
        status, replies = self.run_session(self.in_project("frontend", "backend"))
        self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
        self.assertIn("unresolved operation", replies[0]["error"])
        self.opens(self.in_project("frontend"))

    def test_an_unusable_repository_set_is_refused_and_named(self) -> None:
        (self.project / "documents").mkdir()
        for label, repositories, named in (
                ("no set", (), "--repo"), ("no repository", ("documents",), "documents"),
                ("a missing directory", ("missing",), "missing"), ("a nested path", ("backend/.ai",), "backend/.ai"),
                ("another place", ("../main checkout",), "../main checkout"),
                ("a repeated name", ("backend", "backend"), "backend")):
            with self.subTest(set=label):
                status, replies = self.run_session(self.in_project(*repositories))
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                self.assertIn(named, replies[0]["error"])


class RecreationTests(WorkspaceFixture):
    """Recorded worktrees whose directory is gone or whose lifecycle ended."""

    def lose(self, root: Path) -> None:
        shutil.rmtree(root)

    def recreation(self, path: Path, spec: str = SPEC) -> list[str]:
        return self.provisioning(self.main, spec, "--recreate", str(path))

    def test_a_missing_worktree_is_created_again_only_when_the_owner_names_its_path(self) -> None:
        self.provision()
        root = self.path()
        self.assert_refused(self.recreation(root), str(root))
        git(root, "switch", "-qc", "feature/part")
        git(root, "commit", "-q", "--allow-empty", "-m", "Work on a part")
        tip = git(root, "rev-parse", "HEAD")
        self.lose(root)
        self.assert_refused(self.provisioning(self.main), str(root))
        self.assert_refused(self.recreation(self.path(OTHER)), str(root))
        self.assert_refused(self.recreation(self.path(OTHER), OTHER))
        before, record = checkout_state(self.main), self.record_file().read_bytes()
        reply = self.provision(SPEC, "--recreate", str(root))
        self.assertTrue(reply["created"])
        self.assertTrue(any("lost" in warning for warning in reply["warnings"]), reply["warnings"])
        self.assertEqual(git(root, "symbolic-ref", "HEAD"), "refs/heads/feature/part")
        self.assertEqual((git(root, "rev-parse", "HEAD"), git(root, "status", "--porcelain")), (tip, ""))
        self.assertEqual(self.record_file().read_bytes(), record)
        self.assertEqual(checkout_state(self.main), before)

    def test_a_worktree_without_a_registration_returns_on_its_home_branch(self) -> None:
        self.provision()
        root = self.path()
        self.lose(root)
        git(self.main, "worktree", "prune")
        self.provision(SPEC, "--recreate", str(root))
        self.assertEqual(git(root, "symbolic-ref", "HEAD"), "refs/heads/spec/change")

    def test_a_detached_or_locked_registration_stops_the_recreation(self) -> None:
        for spec, state in ((SPEC, "detached"), (OTHER, "locked")):
            with self.subTest(registration=state):
                self.provision(spec)
                root = self.path(spec)
                if state == "detached":
                    git(root, "switch", "-q", "--detach")
                else:
                    git(self.main, "worktree", "lock", str(root))
                self.lose(root)
                self.assert_refused(self.recreation(root, spec), str(root), state)

    def removed(self) -> Path:
        """End the lifecycle of a worktree, as its cleanup does."""
        self.provision()
        root = self.path()
        git(self.main, "worktree", "remove", str(root))
        record = {**self.workspace(), "state": "removed", "removed_at": "2026-12-25T00:00:00Z"}
        self.record_file().write_text(json.dumps(record))
        return root

    def test_a_removed_worktree_starts_again_from_the_live_base(self) -> None:
        root = self.removed()
        self.live = self.advance({"product.txt": "third\n"})
        reply = self.provision()
        self.assertTrue(reply["created"])
        self.assertEqual((reply["workspace"]["state"], reply["workspace"]["removed_at"],
                          reply["workspace"]["base_tip"]), ("ready", None, self.live))
        self.assertEqual((git(root, "rev-parse", "HEAD"), git(root, "symbolic-ref", "HEAD")),
                         (self.live, "refs/heads/spec/change"))

    def test_a_home_branch_with_other_commits_is_not_used_again(self) -> None:
        self.removed()
        foreign = git(self.main, "commit-tree", "-p", self.live, "-m", "Other work", f"{self.live}^{{tree}}")
        git(self.main, "update-ref", "refs/heads/spec/change", foreign)
        self.assert_refused(self.provisioning(self.main), "spec/change")


class RecreatedDeliveryTests(WorkspaceFixture):
    """A delivery with a pending merge whose worktree was deleted by hand."""

    ORIGIN_URL = HANDOFFS.HandoffTests.ORIGIN_URL
    write = HANDOFFS.HandoffTests.write
    git = HANDOFFS.HandoffTests.git
    prepare_integrated = HANDOFFS.HandoffTests.prepare_integrated
    interrupted_second_pull = HANDOFFS.HandoffTests.interrupted_second_pull
    begin_publication = HANDOFFS.HandoffTests.begin_publication
    provider_policy = HANDOFFS.HandoffTests.provider_policy

    def test_a_recreated_worktree_lets_recovery_settle_the_pending_merge(self) -> None:
        git(self.main, "remote", "set-url", "origin", "git@github.com:example/repo.git")
        git(self.origin, "branch", "dev", "main")
        arguments = [*self.provisioning(self.main)[:-1], "dev"]
        status, replies = self.run_session(arguments)
        self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
        self.root, self.spec, self.start = self.path(), SPEC, self.live
        self.task = self.root / ".ai/tasks/todo/task-change"
        git(self.main, "branch", "dev", self.start)
        self.binding = bind(self.root, SPEC, "dev", self.ORIGIN_URL, self.start, repository_id=17)
        state = self.interrupted_second_pull(merge=True)
        git(self.main, "update-ref", "refs/remotes/origin/dev", state["live"])
        path = self.records / f"{self.binding.key}.json"
        durable = path.read_bytes()
        merge = Work("merge", self.main, origin="example/repo", base="dev", number=99, branch="feature/unrelated")
        shutil.rmtree(self.root)
        self.assertIsNotNone(overlap(self.common, merge))

        status, replies = self.run_session([*arguments, "--recreate", str(self.root)])
        self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
        self.assertEqual(path.read_bytes(), durable)
        request = {"action": "recover", "observed": asdict(state["observed"]), "live_tip": state["live"],
                   "authorization": {"action": "recover", "record": self.binding.key,
                                     "record_digest": record_digest(json.loads(durable))}}
        status, replies = self.run_session(
            ["--root", str(self.root), "--recover", self.binding.key, "--spec", SPEC, "--base", "dev", "--origin",
             self.ORIGIN_URL, "--target-tip", state["live"], "--repository-id", "17"],
            lines=json.dumps(request) + "\n")
        self.assertEqual((status, replies[-1]["ok"]), (0, True), replies)
        self.assertEqual(replies[-1]["result"]["status"], "resolved", replies)
        self.assertIsNone(overlap(self.common, merge))

    def settle_without_a_workspace_record(self, damage: str | None) -> None:
        """Settle a pending merge after the workspace record of its delivery was lost or damaged."""
        git(self.main, "remote", "set-url", "origin", "git@github.com:example/repo.git")
        git(self.origin, "branch", "dev", "main")
        status, replies = self.run_session([*self.provisioning(self.main)[:-1], "dev"])
        self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
        self.root, self.spec, self.start = self.path(), SPEC, self.live
        self.task = self.root / ".ai/tasks/todo/task-change"
        git(self.main, "branch", "dev", self.start)
        self.binding = bind(self.root, SPEC, "dev", self.ORIGIN_URL, self.start, repository_id=17)
        state = self.interrupted_second_pull(merge=True)
        git(self.main, "update-ref", "refs/remotes/origin/dev", state["live"])
        merge = Work("merge", self.main, origin="example/repo", base="dev", number=99, branch="feature/unrelated")
        self.assertIsNotNone(overlap(self.common, merge))
        if damage is None:
            self.record_file().unlink()
        else:
            self.record_file().write_text(damage)
        before = checkout_state(self.main)
        record = json.loads((self.records / f"{self.binding.key}.json").read_text())
        request = {"action": "recover", "observed": asdict(state["observed"]), "live_tip": state["live"],
                   "authorization": {"action": "recover", "record": self.binding.key,
                                     "record_digest": record_digest(record)}}
        status, replies = self.run_session(
            ["--root", str(self.root), "--recover", self.binding.key, "--spec", SPEC, "--base", "dev", "--origin",
             self.ORIGIN_URL, "--target-tip", state["live"], "--repository-id", "17"],
            lines=json.dumps(request) + "\n")
        self.assertEqual((status, replies[-1]["ok"]), (0, True), replies)
        self.assertEqual(replies[-1]["result"]["status"], "resolved", replies)
        self.assertIsNone(overlap(self.common, merge))
        self.assertEqual(self.record_file().read_text() if self.record_file().exists() else None, damage)
        self.assertEqual(checkout_state(self.main), before)

    def test_a_missing_workspace_record_lets_recovery_settle_the_pending_merge(self) -> None:
        self.settle_without_a_workspace_record(None)

    def test_a_damaged_workspace_record_lets_recovery_settle_the_pending_merge(self) -> None:
        self.settle_without_a_workspace_record("{broken")


class DeliveryStartTests(WorkspaceFixture):
    """Deliveries that start in a spec worktree or find one recorded."""

    DRAFTED = ".ai/specs/drafted.md"

    def drafted(self, spec: str) -> Path:
        self.provision(spec)
        root = self.path(spec)
        write(root, spec, TEXT)
        return root

    def test_a_drafted_specification_survives_the_move_to_the_live_base(self) -> None:
        root = self.drafted(self.DRAFTED)
        write(root, "node_modules/kept.txt", "ignored\n")
        self.live = self.advance({"product.txt": "third\n", "added.txt": "added\n"})
        self.fetch()
        before = checkout_state(self.main)
        self.opens(self.delivery(root, self.DRAFTED))
        self.assertEqual((git(root, "rev-parse", "HEAD"), git(root, "symbolic-ref", "HEAD")),
                         (self.live, "refs/heads/spec/drafted"))
        self.assertEqual((root / self.DRAFTED).read_text(), TEXT)
        self.assertEqual((root / "node_modules/kept.txt").read_text(), "ignored\n")
        self.assertEqual(git(root, "status", "--porcelain", "--untracked-files=all"), f"?? {self.DRAFTED}")
        self.assertEqual(self.workspace(self.DRAFTED)["base_tip"], self.live)
        self.assertEqual([record["starting_tip"] for record in self.delivery_records()], [self.live])
        self.assertEqual(checkout_state(self.main), before)

    def test_a_divergence_stops_the_delivery_and_is_named(self) -> None:
        def commit(root: Path) -> None:
            git(root, "commit", "-q", "--allow-empty", "-m", "Diverge")

        def stage(root: Path) -> None:
            write(root, "notes.txt", "staged\n")
            git(root, "add", "--", "notes.txt")

        # Each worktree is behind the base, and the base holds a file at the path of the last draft.
        changes: dict[str, tuple[Callable[[Path], object], str]] = {
            "commit": (commit, "spec/commit"), "stage": (stage, "notes.txt"),
            "edit": (lambda root: write(root, "notes.txt", "edited\n"), "notes.txt"),
            "untracked": (lambda root: write(root, "extra.txt", "untracked\n"), "extra.txt"),
            "occupied": (lambda root: None, ".ai/specs/occupied.md"),
        }
        roots = {name: self.drafted(f".ai/specs/{name}.md") for name in changes}
        self.live = self.advance({"product.txt": "third\n", ".ai/specs/occupied.md": TEXT + "\nAnother draft.\n"})
        self.fetch()
        for name, (change, named) in changes.items():
            with self.subTest(difference=name):
                change(roots[name])
                before = checkout_state(roots[name])
                self.assert_refused(self.delivery(roots[name], f".ai/specs/{name}.md"), named,
                                    code="workspace-diverged")
                self.assertEqual(checkout_state(roots[name]), before)

    def test_a_delivery_record_names_its_workspace_record_and_copies_nothing(self) -> None:
        self.provision()
        root = self.path()
        self.opens(self.delivery(root))
        record, = self.delivery_records()
        self.assertEqual((record["workspace"], record["root"], record["schema_version"]),
                         (self.record_file().name, str(root), 1))
        self.assertNotIn("spec/change", json.dumps(record))
        self.opens(self.delivery(root, SPEC, "--resume"))
        self.assertEqual(self.delivery_records(), [record])

    def test_a_delivery_stops_when_the_workspace_record_names_another_checkout(self) -> None:
        self.provision()
        root, elsewhere = self.path(), self.linked("elsewhere")
        self.assert_refused(self.delivery(elsewhere), str(root))
        self.opens(self.delivery(root))
        content = self.record_file().read_text()
        for label, change in {
            "another path": lambda: self.record_file().write_text(content.replace(str(root), str(elsewhere))),
            "an ended lifecycle": lambda: self.record_file().write_text(content.replace('"ready"', '"removed"')),
            "no record": lambda: self.record_file().unlink(),
        }.items():
            with self.subTest(workspace=label):
                change()
                self.assert_refused(self.delivery(root, SPEC, "--resume"), "workspace")


class MovedCheckoutTests(WorkspaceFixture):
    """Checkouts that moved to another path while their delivery has an unresolved operation."""

    def interrupted(self, root: Path, *, earlier: bool) -> None:
        """Leave an open draft of a delivery behind, optionally as the earlier version recorded it."""
        with self.open_session(self.delivery(root)) as process:
            self.begin_draft(process)
        path, = self.records.glob("*.json")
        if earlier:
            record = json.loads(path.read_text())
            path.write_text(json.dumps({key: value for key, value in record.items() if key in EARLIER_FIELDS}))

    def assert_stopped(self, root: Path) -> None:
        for arguments in (self.standalone(root), self.standalone(root, "--spec", OTHER), self.delivery(root, OTHER)):
            status, replies = self.run_session(arguments)
            self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
            self.assertIn("unresolved operation", replies[0]["error"])

    def test_a_moved_linked_worktree_keeps_its_unresolved_delivery(self) -> None:
        moves: dict[str, Callable[[Path, Path], object]] = {
            "by git": lambda source, target: git(self.main, "worktree", "move", str(source), str(target)),
            "by hand": lambda source, target: source.rename(target),
            "by hand and repaired": lambda source, target: (
                source.rename(target), git(self.main, "worktree", "repair", str(target))),
        }
        self.current_base()
        free = self.linked("free")
        for number, (label, move) in enumerate(moves.items()):
            for earlier in (False, True):
                with self.subTest(moved=label, earlier_record=earlier):
                    source = self.linked(f"source-{number}-{earlier}")
                    target = self.base / f"target-{number}-{earlier}"
                    self.interrupted(source, earlier=earlier)
                    move(source, target)
                    try:
                        self.assert_stopped(target)
                        self.opens(self.standalone(free))
                        self.opens(self.standalone(self.main, "--spec", OTHER))
                    finally:
                        for path in self.records.glob("*.json"):
                            path.unlink()

    def test_repair_and_legacy_record_can_share_a_clock_tick(self) -> None:
        self.current_base()
        source = self.linked("original")
        self.interrupted(source, earlier=True)
        record, = self.records.glob("*.json")
        target = self.base / "moved"
        source.rename(target)
        git(self.main, "worktree", "repair", str(target))
        entry = Path(git(target, "rev-parse", "--absolute-git-dir"))
        tick = record.stat().st_mtime_ns
        os.utime(entry / "commondir", ns=(tick - 1000000000, tick - 1000000000))
        os.utime(entry / "gitdir", ns=(tick, tick))
        self.assert_stopped(target)

    def test_a_distinct_registration_after_a_legacy_record_is_free(self) -> None:
        self.current_base()
        source = self.linked("original")
        self.interrupted(source, earlier=True)
        record, = self.records.glob("*.json")
        git(self.main, "worktree", "remove", str(source))
        other = self.linked("original1")
        entry = Path(git(other, "rev-parse", "--absolute-git-dir"))
        tick = record.stat().st_mtime_ns + 1000000000
        os.utime(entry / "commondir", ns=(tick, tick))
        os.utime(entry / "gitdir", ns=(tick, tick))
        self.opens(self.standalone(other))

    def test_a_moved_repository_keeps_the_unresolved_delivery_of_its_main_checkout(self) -> None:
        self.current_base()
        for earlier in (False, True):
            with self.subTest(earlier_record=earlier):
                self.interrupted(self.main, earlier=earlier)
                target = self.base / f"moved repository {earlier}"
                self.main.rename(target)
                try:
                    if earlier:
                        # This record names only the former path, which proves nothing about this checkout.
                        for arguments, cause in (
                                (self.standalone(target, "--spec", SPEC), "unresolved operation"),
                                (self.delivery(target, SPEC), "checkout changed")):
                            status, replies = self.run_session(arguments)
                            self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                            self.assertIn(cause, replies[0]["error"])
                        for arguments in (self.standalone(target), self.standalone(target, "--spec", OTHER),
                                          self.delivery(target, OTHER)):
                            self.opens(arguments)
                    else:
                        self.assert_stopped(target)
                finally:
                    target.rename(self.main)
                    for path in self.records.glob("*.json"):
                        path.unlink()


class UnfinishedWorktreeTests(WorkspaceFixture):
    """Creations and re-creations that were killed or failed at any step."""

    # Stands in for git and stops beside one of its commands, so a test can kill the session there.
    STOPPING_GIT = """#!/bin/bash
if [[ " $* " == *" $STOP_COMMAND "* ]]; then
  if [ "$STOP_AT" = after ]; then "$REAL_GIT" "$@" || exit $?; fi
  echo $$ > "$STOP_MARK.part"
  mv "$STOP_MARK.part" "$STOP_MARK"
  exec sleep 60
fi
exec "$REAL_GIT" "$@"
"""
    # Git runs it for one file of a new worktree. It can stop there once, or fail.
    FILTER = """#!/bin/sh
if [ -e '{0}/failing' ]; then exit 1; fi
if [ -e '{0}/blocking' ]; then
  mv '{0}/blocking' '{0}/mark'
  exec sleep 60
fi
exec cat
"""

    def setUp(self) -> None:
        super().setUp()
        self.live = self.advance({".gitattributes": "slow.txt filter=slow\n", "slow.txt": "slow\n"})
        script = write(self.base, "filter", self.FILTER.format(self.base))
        script.chmod(0o755)
        git(self.main, "config", "filter.slow.smudge", f"'{script}'")
        git(self.main, "config", "filter.slow.clean", "cat")
        git(self.main, "config", "filter.slow.required", "true")

    def recreation(self, spec: str = SPEC, root: Path | None = None) -> list[str]:
        return self.provisioning(root or self.main, spec, "--recreate", str(self.path(spec)))

    def kill(self, arguments: list[str], command: str | None = None, at: str = "before") -> None:
        """Kill a session with its Git processes beside one Git command, or while Git writes files."""
        mark, environment = self.base / "mark", dict(os.environ)
        if command is None:
            (self.base / "blocking").touch()
        else:
            directory = self.base / "stopping"
            write(directory, "git", self.STOPPING_GIT).chmod(0o755)
            environment.update({
                "PATH": f"{directory}{os.pathsep}{os.environ['PATH']}", "REAL_GIT": str(shutil.which("git")),
                "STOP_COMMAND": command, "STOP_AT": at, "STOP_MARK": str(mark)})
        with subprocess.Popen([sys.executable, "-B", str(SESSION), *arguments], text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=environment, start_new_session=True) as process:
            deadline = monotonic() + LIMIT
            while not mark.exists() and process.poll() is None and monotonic() < deadline:
                sleep(0.02)
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
            output, errors = process.communicate(timeout=LIMIT)
        self.assertTrue(mark.exists(), f"the session ended before the step: {output}{errors}")
        mark.unlink()

    def assert_partial(self, root: Path) -> None:
        """Git stopped while it wrote the files and locked the registration itself."""
        name = Path(git(root, "rev-parse", "--absolute-git-dir"))
        self.assertEqual((name / "locked").read_text().strip(), "initializing")
        self.assertNotEqual(git(root, "status", "--porcelain"), "")

    def assert_complete(self, root: Path, branch: str, tip: str) -> None:
        self.assertEqual((git(root, "symbolic-ref", "HEAD"), git(root, "rev-parse", "HEAD")),
                         (f"refs/heads/{branch}", tip))
        self.assertEqual(git(root, "status", "--porcelain"), "")
        self.assertEqual((root / "slow.txt").read_text(), "slow\n")
        self.assertNotIn("locked", git(self.main, "worktree", "list", "--porcelain"))

    def on_a_working_branch(self, spec: str) -> tuple[Path, str, str, bytes]:
        """Leave a recorded worktree on another branch with a commit, and delete its directory."""
        self.provision(spec)
        root = self.path(spec)
        branch = f"feature/{root.name}"
        git(root, "switch", "-qc", branch)
        git(root, "commit", "-q", "--allow-empty", "-m", "Work on a part")
        tip = git(root, "rev-parse", "HEAD")
        shutil.rmtree(root)
        return root, branch, tip, self.record_file(spec).read_bytes()

    def test_a_start_killed_while_git_writes_files_finishes_after_the_named_owner_step(self) -> None:
        neighbour, elsewhere = self.linked("neighbour"), self.linked("elsewhere", tip=self.stale)
        shutil.rmtree(neighbour)
        before = checkout_state(self.main)
        for spec, start in ((SPEC, self.main), (OTHER, elsewhere)):
            with self.subTest(start=start.name):
                root = self.path(spec)
                self.kill(self.provisioning(start, spec))
                self.assertEqual(self.workspace(spec)["state"], "intended")
                self.assert_partial(root)
                write(root, "kept.txt", "of the owner\n")
                partial = tree(root)
                self.assert_refused(self.provisioning(start, spec), str(root), "incomplete", "delete",
                                    "repeat the start")
                for label, arguments in {
                    "standalone": self.standalone(root), "standalone for it": self.standalone(root, "--spec", spec),
                    "delivery": self.delivery(root, spec),
                }.items():
                    with self.subTest(mode=label):
                        self.assert_refused(arguments, str(root))
                self.assertEqual(tree(root), partial)

                shutil.rmtree(root)
                self.provision(f".ai/specs/beside-{root.name}.md")
                self.assertIn(root, self.registered())
                reply = self.provision(spec, root=start)
                self.assertEqual((reply["created"], reply["workspace"]["state"]), (True, "ready"))
                self.assert_complete(root, f"spec/{root.name}", self.live)
                self.assertIn(neighbour, self.registered())
                self.assertEqual(checkout_state(self.main), before)

    def test_an_owner_lock_stops_a_start_that_was_killed_while_git_wrote_files(self) -> None:
        for spec, reason in ((SPEC, ()), (OTHER, ("--reason", "kept by the owner"))):
            with self.subTest(reason=reason):
                root = self.path(spec)
                self.kill(self.provisioning(self.main, spec))
                git(self.main, "worktree", "unlock", str(root))
                git(self.main, "worktree", "lock", *reason, str(root))
                shutil.rmtree(root)
                self.assert_refused(self.provisioning(self.main, spec), str(root), "locked")

    def test_a_killed_recreation_is_continued_on_the_working_branch(self) -> None:
        before = checkout_state(self.main)
        for number, (command, at) in enumerate((
                ("worktree remove", "before"), ("worktree add", "before"), ("worktree add", "after"))):
            with self.subTest(killed=f"{at} {command}"):
                spec = f".ai/specs/lost-{number}.md"
                root, branch, tip, record = self.on_a_working_branch(spec)
                self.kill(self.recreation(spec), command, at)
                with self.subTest(check="the unfinished re-creation is recorded"):
                    self.assertNotEqual(self.record_file(spec).read_bytes(), record)
                if at == "before":
                    self.assert_refused(self.provisioning(self.main, spec), str(root))
                self.provision(spec, "--recreate", str(root))
                self.assert_complete(root, branch, tip)
                self.assertEqual(self.record_file(spec).read_bytes(), record)
                self.assertFalse(self.provision(spec)["created"])
                self.assertEqual(checkout_state(self.main), before)

    def test_a_failed_recreation_keeps_the_working_branch_for_the_next_one(self) -> None:
        root, branch, tip, record = self.on_a_working_branch(SPEC)
        before = checkout_state(self.main)
        (self.base / "failing").touch()
        status, replies = self.run_session(self.recreation())
        self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
        self.assertFalse(root.exists())
        self.assert_refused(self.provisioning(self.main), str(root))
        (self.base / "failing").unlink()
        self.provision(SPEC, "--recreate", str(root))
        self.assert_complete(root, branch, tip)
        self.assertEqual(self.record_file().read_bytes(), record)
        self.assertEqual(checkout_state(self.main), before)

    def test_a_recreation_killed_while_git_writes_files_is_never_used_before_it_finished(self) -> None:
        elsewhere = self.linked("elsewhere", tip=self.stale)
        before = checkout_state(self.main)
        for spec, delivered in ((SPEC, True), (OTHER, False)):
            with self.subTest(delivery_record=delivered):
                self.provision(spec)
                root = self.path(spec)
                if delivered:
                    self.opens(self.delivery(root, spec))
                branch, record = f"feature/{root.name}", self.record_file(spec).read_bytes()
                git(root, "switch", "-qc", branch)
                shutil.rmtree(root)
                self.kill(self.recreation(spec))
                self.assert_partial(root)
                partial = tree(root)
                for label, arguments in {
                    "start": self.provisioning(self.main, spec),
                    "start elsewhere": self.provisioning(elsewhere, spec),
                    "start in it": self.provisioning(root, spec),
                    "standalone": self.standalone(root), "standalone for it": self.standalone(root, "--spec", spec),
                    "delivery": self.delivery(root, spec, *(("--resume",) if delivered else ())),
                }.items():
                    with self.subTest(mode=label):
                        self.assert_refused(arguments, str(root))
                with self.subTest(check="the owner step"):
                    self.assert_refused(self.recreation(spec), str(root), "incomplete", "delete", "--recreate")
                self.assertEqual(tree(root), partial)

                shutil.rmtree(root)
                self.provision(spec, "--recreate", str(root))
                self.assert_complete(root, branch, self.live)
                self.assertEqual(self.record_file(spec).read_bytes(), record)
                self.opens(self.delivery(root, spec, *(("--resume",) if delivered else ())))
                self.assertEqual(checkout_state(self.main), before)

    def test_a_registration_without_a_head_is_finished_after_the_named_owner_step(self) -> None:
        """Git locks a new registration before it writes HEAD there. A kill between both is built by hand."""
        for number, (recreated, lost) in enumerate((
                (False, ("HEAD",)), (True, ("HEAD",)),
                (False, ("HEAD", "commondir")), (True, ("HEAD", "commondir")))):
            with self.subTest(recreated=recreated, missing=lost):
                spec = f".ai/specs/headless-{number}.md"
                if recreated:
                    root, branch, tip, _ = self.on_a_working_branch(spec)
                else:
                    root, branch, tip = self.path(spec), f"spec/headless-{number}", self.live
                arguments = self.recreation(spec) if recreated else self.provisioning(self.main, spec)
                self.kill(arguments)
                administration = Path(git(root, "rev-parse", "--absolute-git-dir"))
                for name in (*lost, "index", "index.lock"):
                    (administration / name).unlink(missing_ok=True)
                for entry in root.iterdir():
                    if entry.name != ".git":
                        shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
                self.assertEqual((administration / "locked").read_text().strip(), "initializing")
                self.follow_steps(arguments, str(root), "incomplete", "delete")
                self.assert_complete(root, branch, tip)
                self.assertEqual(self.workspace(spec)["state"], "ready")

    def test_a_base_that_spoils_its_own_checkout_can_be_repaired_on_the_base(self) -> None:
        # The filter that the base names changes another tracked file of every new worktree.
        write(self.base, "filter", "#!/bin/sh\necho spoiled >> product.txt\nexec cat\n")
        status, replies = self.run_session(self.provisioning(self.main))
        self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
        self.assertIn(str(self.path()), replies[0]["error"])
        with self.subTest(check="the cause is named"):
            self.assertIn("product.txt", replies[0]["error"])
        self.live = self.advance({".gitattributes": "\n"})
        self.path().rename(self.base / "moved-away")
        self.assertEqual(self.provision()["workspace"]["base_tip"], self.live)
        self.assert_complete(self.path(), "spec/change", self.live)

    def test_an_interrupted_move_to_the_live_base_continues_after_the_named_owner_step(self) -> None:
        for kind in ("killed", "failed"):
            with self.subTest(fast_forward=kind):
                spec = f".ai/specs/{kind}.md"
                self.provision(spec)
                root = self.path(spec)
                write(root, spec, TEXT)
                self.live = self.advance({"added.txt": f"{kind}\n", "product.txt": f"{kind}\n",
                                          "slow.txt": f"{kind}\n"})
                self.fetch()
                before = checkout_state(self.main)
                if kind == "killed":
                    self.kill(self.delivery(root, spec))
                else:
                    (self.base / "failing").touch()
                    status, replies = self.run_session(self.delivery(root, spec))
                    (self.base / "failing").unlink()
                    self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                self.assertNotEqual(git(root, "status", "--porcelain", "--untracked-files=all"), f"?? {spec}")
                self.follow_steps(self.delivery(root, spec), str(root))
                self.assertEqual((git(root, "rev-parse", "HEAD"), git(root, "symbolic-ref", "HEAD")),
                                 (self.live, f"refs/heads/spec/{kind}"))
                self.assertEqual(git(root, "status", "--porcelain", "--untracked-files=all"), f"?? {spec}")
                self.assertEqual((root / spec).read_text(), TEXT)
                self.assertEqual(checkout_state(self.main), before)

    def test_a_failed_start_is_finished_by_the_next_one(self) -> None:
        (self.base / "failing").touch()
        status, replies = self.run_session(self.provisioning(self.main))
        self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
        (self.base / "failing").unlink()
        self.provision()
        self.assert_complete(self.path(), "spec/change", self.live)


class LinkedWorktreeTests(WorkspaceFixture):
    """Linked worktrees that a run may not take, and adoptions that stopped."""

    STOPPING_GIT = UnfinishedWorktreeTests.STOPPING_GIT
    kill = UnfinishedWorktreeTests.kill

    def administration(self, root: Path) -> Path:
        return Path(git(root, "rev-parse", "--absolute-git-dir"))

    def linked_state(self, root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
        """The checkout with its lock and the state of its Git operations."""
        return checkout_state(root), tree(self.administration(root))

    def attempt(self, root: Path, *arguments: str) -> None:
        """Run a Git command that can stop in the middle of its operation."""
        subprocess.run(["git", "-C", str(root), *arguments], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=LIMIT, check=False)

    def assert_own_worktree(self, reply: dict[str, Any], spec: str) -> None:
        record, root = reply["workspace"], self.path(spec)
        self.assertEqual((reply["created"], record["path"], record["created_by_run"], record["state"],
                          record["base_tip"]), (True, str(root), True, "ready", self.live))
        self.assertEqual((git(root, "symbolic-ref", "HEAD"), git(root, "rev-parse", "HEAD"),
                          git(root, "status", "--porcelain")), (f"refs/heads/spec/{root.name}", self.live, ""))
        self.assertEqual(self.workspace(spec), record)

    def assert_left_alone(self, root: Path, label: str) -> None:
        """A start in the worktree creates another one and changes nothing here."""
        spec, before = f".ai/specs/for-{label}.md", self.linked_state(root)
        status, replies = self.run_session(self.provisioning(root, spec))
        self.assertEqual(self.linked_state(root), before)
        self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
        self.assert_own_worktree(replies[0], spec)

    def test_a_locked_linked_worktree_stays_unchanged_and_a_new_one_is_created(self) -> None:
        for label, reason in (("locked", ()), ("reasoned", ("--reason", "used by an agent")),
                              ("starting", ("--reason", "initializing"))):
            with self.subTest(worktree=label):
                root = self.linked(label)
                git(self.main, "worktree", "lock", *reason, str(root))
                self.assert_left_alone(root, label)

    def test_a_linked_worktree_with_an_unfinished_operation_stays_unchanged(self) -> None:
        self.fetch()
        side = git(self.main, "commit-tree", "-p", self.stale, "-m", "Side", f"{self.stale}^{{tree}}")
        empty = git(self.main, "commit-tree", "-p", self.live, "-m", "Empty", f"{self.live}^{{tree}}")
        patch_file = write(self.base, "broken.patch", "From: A <a@example.invalid>\nSubject: Broken\n\n---\n"
                           "diff --git a/product.txt b/product.txt\n--- a/product.txt\n+++ b/product.txt\n"
                           "@@ -1 +1 @@\n-absent\n+changed\n")
        operations = {
            "merge": ("MERGE_HEAD", ("merge", "--no-commit", "--no-ff", "-s", "ours", side)),
            "cherry-pick": ("CHERRY_PICK_HEAD", ("cherry-pick", empty)),
            "revert": ("REVERT_HEAD", ("revert", "--no-commit", empty)),
            "bisect": ("BISECT_LOG", ("bisect", "start")),
            "rebase": ("rebase-merge", ("rebase", "--force-rebase", "--exec", "false", "HEAD^")),
            "patches": ("rebase-apply", ("am", str(patch_file))),
        }
        for label, (marker, command) in operations.items():
            with self.subTest(operation=label):
                root = self.linked(label)
                self.attempt(root, *command)
                self.assertTrue((self.administration(root) / marker).exists(), "the operation did not stop")
                self.assertEqual(git(root, "status", "--porcelain"), "")
                self.assert_left_alone(root, label)

    def test_a_linked_worktree_with_a_leftover_git_lock_file_stays_unchanged(self) -> None:
        for number, name in enumerate(("index.lock", "HEAD.lock")):
            with self.subTest(file=name):
                root = self.linked(f"leftover-{number}")
                (self.administration(root) / name).touch()
                self.assert_left_alone(root, root.name)

    def test_a_worktree_that_is_locked_while_its_start_waits_stays_unchanged(self) -> None:
        root = self.linked("waiting")
        directory = self.common / "orchestrail-locks"
        directory.mkdir(mode=0o700)
        allocation = directory / "allocation.lock"
        allocation.touch(mode=0o600)
        owned = directory / f"worktree-{digest(str(root))}.lock"
        with allocation.open("rb") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            with subprocess.Popen([sys.executable, "-B", str(SESSION), *self.provisioning(root)], text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) as start:
                deadline = monotonic() + LIMIT
                while not owned.exists() and start.poll() is None and monotonic() < deadline:
                    sleep(0.02)
                # The start has passed its last check before the wait.
                sleep(2)
                git(self.main, "worktree", "lock", "--reason", "used by an agent", str(root))
                before = self.linked_state(root)
                fcntl.flock(holder, fcntl.LOCK_UN)
                output, errors = start.communicate(timeout=LIMIT)
        self.assertTrue(owned.exists(), output + errors)
        self.assertEqual(self.linked_state(root), before, output)
        self.provision(root=root)
        self.assertEqual(self.linked_state(root), before)
        self.assertEqual(self.workspace()["path"], str(self.path()))

    # Adoptions that stopped after their record was written

    def stopped(self, label: str, moment: str) -> tuple[str, Path]:
        """Kill an adoption before or after Git switches the worktree to the home branch."""
        spec, root = f".ai/specs/{label}.md", self.linked(f"linked-{label}")
        self.kill(self.provisioning(root, spec), "switch", moment)
        self.assertEqual((self.workspace(spec)["state"], self.workspace(spec)["path"]), ("intended", str(root)))
        return spec, root

    def test_a_killed_adoption_is_finished_while_its_worktree_matches(self) -> None:
        for moment in ("before", "after"):
            with self.subTest(killed=moment):
                spec, root = self.stopped(f"kept-{moment}", moment)
                before = checkout_state(self.main)
                reply = self.provision(spec)
                self.assertEqual((reply["created"], reply["workspace"]["path"], reply["workspace"]["state"]),
                                 (False, str(root), "ready"))
                self.assertEqual(git(root, "symbolic-ref", "HEAD"), f"refs/heads/spec/{Path(spec).stem}")
                self.assertEqual(checkout_state(self.main), before)

    def test_an_adoption_that_stopped_between_the_branch_and_the_switch_continues(self) -> None:
        """Git creates the branch and moves HEAD in one command, so this state is built by hand."""
        spec, _ = self.stopped("halfway", "before")
        git(self.main, "branch", "--no-track", "spec/halfway", self.live)
        record = self.provision(spec)["workspace"]
        self.assertEqual((record["state"], record["base_tip"]), ("ready", self.live))
        self.assertEqual(git(Path(record["path"]), "symbolic-ref", "HEAD"), "refs/heads/spec/halfway")

    def test_a_stopped_adoption_whose_worktree_is_gone_gets_its_own_worktree(self) -> None:
        def delete(root: Path) -> None:
            shutil.rmtree(root)

        def delete_locked(root: Path) -> None:
            git(self.main, "worktree", "lock", "--reason", "used by an agent", str(root))
            shutil.rmtree(root)

        def remove(root: Path) -> None:
            git(self.main, "worktree", "remove", str(root))

        for number, (moment, lose) in enumerate((moment, lose) for moment in ("before", "after")
                                                for lose in (delete, delete_locked, remove)):
            with self.subTest(killed=moment, worktree=lose.__name__):
                spec, root = self.stopped(f"gone-{number}", moment)
                lose(root)
                before = checkout_state(self.main)
                arguments = self.provisioning(self.main, spec)
                if moment == "after" and lose is not remove:
                    # The registration that the run did not create still holds the home branch.
                    reply = self.follow_steps(arguments, str(root))
                else:
                    known = root in self.registered()
                    reply = self.provision(spec)
                    self.assertEqual(root in self.registered(), known)
                self.assert_own_worktree(reply, spec)
                self.assertEqual(checkout_state(self.main), before)

    def test_a_stopped_adoption_whose_worktree_changed_gets_its_own_worktree(self) -> None:
        def lock(root: Path) -> None:
            git(self.main, "worktree", "lock", str(root))

        def edit(root: Path) -> None:
            write(root, "product.txt", "edited\n")

        def commit(root: Path) -> None:
            git(root, "commit", "-q", "--allow-empty", "-m", "Continue elsewhere")

        def merge(root: Path) -> None:
            side = git(root, "commit-tree", "-p", self.stale, "-m", "Side", f"{self.stale}^{{tree}}")
            self.attempt(root, "merge", "--no-commit", "--no-ff", "-s", "ours", side)
            self.assertTrue((self.administration(root) / "MERGE_HEAD").exists())

        def switch_back(root: Path) -> None:
            git(root, "switch", "-q", f"fixture-{root.name}")

        def switch_away(root: Path) -> None:
            git(root, "switch", "-qc", f"another-{root.name}")

        def detach(root: Path) -> None:
            git(root, "switch", "-q", "--detach")

        for number, (moment, change) in enumerate((
                ("before", lock), ("before", edit), ("before", commit), ("before", merge), ("before", detach),
                ("after", switch_back), ("after", switch_away), ("after", detach))):
            with self.subTest(killed=moment, worktree=change.__name__):
                spec, root = self.stopped(f"changed-{number}", moment)
                change(root)
                before = self.linked_state(root)
                reply = self.provision(spec)
                self.assert_own_worktree(reply, spec)
                self.assertEqual(self.linked_state(root), before)
                self.opens(self.standalone(root))

    def test_a_stopped_adoption_that_holds_the_home_branch_continues_after_the_named_step(self) -> None:
        with self.subTest(worktree="locked"):
            spec, root = self.stopped("held", "after")
            git(self.main, "worktree", "lock", "--reason", "used by an agent", str(root))
            reply = self.follow_steps(self.provisioning(self.main, spec), str(root),
                                      stays=lambda: self.linked_state(root))
            self.assertEqual(reply["workspace"]["state"], "ready")
        with self.subTest(worktree="edited"):
            spec, root = self.stopped("edited", "after")
            write(root, "product.txt", "edited\n")
            before = self.linked_state(root)
            self.assert_refused(self.provisioning(self.main, spec), str(root), "product.txt")
            self.assertEqual(self.linked_state(root), before)
            git(root, "restore", "--", "product.txt")
            self.assertEqual(self.provision(spec)["workspace"]["path"], str(root))

    def test_a_home_branch_that_is_not_free_stops_a_stopped_adoption(self) -> None:
        with self.subTest(branch="has other commits"):
            spec, root = self.stopped("advanced", "after")
            git(root, "commit", "-q", "--allow-empty", "-m", "Work on the home branch")
            git(self.main, "worktree", "remove", str(root))
            self.assert_refused(self.provisioning(self.main, spec), "spec/advanced")
            git(self.main, "branch", "-m", "spec/advanced", "kept-work")
            self.assert_own_worktree(self.provision(spec), spec)
        with self.subTest(branch="is checked out elsewhere"):
            spec, root = self.stopped("taken", "after")
            git(self.main, "worktree", "remove", str(root))
            holder = self.base / "holder"
            git(self.main, "worktree", "add", "-q", str(holder), "spec/taken")
            self.assert_refused(self.provisioning(self.main, spec), "spec/taken", str(holder))
            git(self.main, "worktree", "remove", str(holder))
            self.assert_own_worktree(self.provision(spec), spec)

    def test_a_killed_start_names_the_worktree_that_holds_its_home_branch(self) -> None:
        self.kill(self.provisioning(self.main), "worktree add")
        holder = self.base / "holder"
        git(self.main, "worktree", "add", "-q", "--no-track", "-b", "spec/change", str(holder), self.live)
        self.assert_refused(self.provisioning(self.main), "spec/change", str(holder))
        git(self.main, "worktree", "remove", str(holder))
        self.assert_own_worktree(self.provision(), SPEC)


class ReturnedDirectoryTests(WorkspaceFixture):
    """Directories that Git did not mark as unfinished, and what a re-creation loses."""

    STOPPING_GIT = UnfinishedWorktreeTests.STOPPING_GIT
    kill = UnfinishedWorktreeTests.kill
    recreation = UnfinishedWorktreeTests.recreation

    def assert_kept(self, arguments: list[str], root: Path, *named: str) -> None:
        """Expect a refusal that asks to move the directory away and prints no command that deletes."""
        files = tree(root)
        error = self.assert_refused(arguments, str(root), *named)["error"]
        self.assertRegex(error, r"\bmove\b")
        self.assertNotRegex(error, r"\brm\b|\bdelete\b")
        self.assertEqual(tree(root), files)

    def test_an_original_directory_that_was_put_back_is_never_marked_for_deletion(self) -> None:
        def stage(root: Path) -> None:
            write(root, "product.txt", "changed\n")
            git(root, "add", "--", "product.txt")

        changes: dict[str, tuple[str, Callable[[Path], object], tuple[str, ...]]] = {
            "edited": ("worktree remove", lambda root: write(root, "product.txt", "changed\n"),
                       ("restore", "product.txt")),
            "staged": ("worktree remove", stage, ("restore", "product.txt")),
            "deleted": ("worktree remove", lambda root: (root / "notes.txt").unlink(), ("restore", "notes.txt")),
            "unregistered": ("worktree add", lambda root: write(root, "product.txt", "changed\n"), ()),
        }
        for label, (command, change, named) in changes.items():
            with self.subTest(directory=label):
                spec = f".ai/specs/{label}.md"
                self.provision(spec)
                root, aside = self.path(spec), self.base / f"aside-{label}"
                change(root)
                root.rename(aside)
                self.kill(self.recreation(spec), command)
                aside.rename(root)
                self.assert_kept(self.recreation(spec), root, *named)
                root.rename(aside)
                self.provision(spec, "--recreate", str(root))
                self.assertEqual(git(root, "status", "--porcelain"), "")

    def test_an_unchanged_directory_that_was_put_back_finishes_the_recreation(self) -> None:
        self.provision()
        root, aside, record = self.path(), self.base / "aside", self.record_file().read_bytes()
        root.rename(aside)
        self.kill(self.recreation(), "worktree remove")
        aside.rename(root)
        self.provision(SPEC, "--recreate", str(root))
        self.assertEqual(self.record_file().read_bytes(), record)

    def test_the_directory_of_a_killed_start_is_never_marked_for_deletion_when_git_finished_it(self) -> None:
        for spec, at, relative, named in ((SPEC, "after", "product.txt", ("restore", "product.txt")),
                                          (OTHER, "before", "kept.txt", ())):
            with self.subTest(killed=at):
                root = self.path(spec)
                self.kill(self.provisioning(self.main, spec), "worktree add", at)
                write(root, relative, "of the owner\n")
                self.assert_kept(self.provisioning(self.main, spec), root, *named)
                root.rename(self.base / f"aside-{root.name}")
                self.assertEqual(self.provision(spec)["workspace"]["state"], "ready")

    def test_a_recreated_worktree_needs_its_setup_again(self) -> None:
        self.advance({RUNBOOK: runbook("setup: true")})
        for spec, code, killed in ((SPEC, 0, False), (OTHER, 0, True), (".ai/specs/failed.md", 3, False)):
            with self.subTest(exit_code=code, killed=killed):
                self.provision(spec)
                root = self.path(spec)
                with self.open_session(self.standalone(root, "--spec", spec)) as process:
                    self.ask(process, "record-setup", command_sha256=digest("true"), exit_code=code)
                record = self.workspace(spec)
                self.assertEqual(record["setup"]["exit_code"], code)
                shutil.rmtree(root)
                if killed:
                    self.kill(self.recreation(spec), "worktree add")
                reply = self.provision(spec, "--recreate", str(root))
                self.assertEqual(self.workspace(spec), {**record, "setup": None})
                self.assertEqual((reply["workspace"]["setup"], reply["setup"]["required"]), (None, True))


class EarlyRefusalTests(WorkspaceFixture):
    """Main checkouts and names that Git reports in another form."""

    ACCENTED = ".ai/specs/re\u0301sume\u0301.md"

    def assert_worktree(self, spec: str, *starts: Path) -> Path:
        """Provision once, return the same worktree to every later start and open a delivery there."""
        before = checkout_state(self.main)
        first = self.provision(spec)
        root = Path(first["workspace"]["path"])
        self.assertTrue(first["created"])
        self.assertEqual(first["workspace"]["state"], "ready")
        self.assertTrue(os.path.samefile(root, self.path(spec)))
        self.assertEqual((git(root, "rev-parse", "HEAD"), git(root, "status", "--porcelain")), (self.live, ""))
        for start in (self.main, root, *starts):
            reply = self.provision(spec, root=start)
            self.assertEqual((reply["created"], reply["workspace"]), (False, first["workspace"]))
        write(root, spec, TEXT)
        self.opens(self.standalone(root, "--spec", spec))
        self.opens(self.delivery(root, spec))
        shutil.rmtree(root)
        self.assertEqual(self.provision(spec, "--recreate", str(root))["workspace"], first["workspace"])
        self.assertEqual(git(root, "status", "--porcelain"), "")
        self.assertEqual(checkout_state(self.main), before)
        return root

    def test_a_sparse_main_checkout_stops_every_creation_before_a_write(self) -> None:
        self.provision(OTHER)
        lost, elsewhere = self.path(OTHER), self.linked("elsewhere", tip=self.stale)
        shutil.rmtree(lost)
        git(self.main, "sparse-checkout", "set", "--no-cone", "product.txt")
        for label, arguments in {
            "start": self.provisioning(self.main), "start elsewhere": self.provisioning(elsewhere),
            "re-creation": self.provisioning(self.main, OTHER, "--recreate", str(lost)),
        }.items():
            with self.subTest(mode=label):
                self.assert_refused(arguments, "sparse")

    def test_a_specification_with_decomposed_letters_gets_its_worktree(self) -> None:
        self.assert_worktree(self.ACCENTED)

    def test_a_repository_below_a_directory_with_decomposed_letters_gets_its_worktrees(self) -> None:
        main = self.base / "cafe\u0301" / "main checkout"
        main.parent.mkdir()
        self.main.rename(main)
        self.main, self.common = main, main / ".git"
        self.workspaces, self.records = self.common / "orchestrail-worktrees", self.common / "orchestrail-delivery"
        self.exclude = self.common / "info/exclude"
        root = self.assert_worktree(SPEC)
        self.assertIn("spec/change", git(root, "symbolic-ref", "HEAD"))
        linked = main.parent / "linked"
        git(main, "worktree", "add", "-q", "--no-track", "-b", "fixture", str(linked), self.live)
        reply = self.provision(OTHER, root=linked)
        self.assertEqual((reply["created"], reply["workspace"]["created_by_run"]), (False, False))
        self.assertTrue(os.path.samefile(reply["workspace"]["path"], linked))
        self.assertEqual(git(linked, "symbolic-ref", "HEAD"), "refs/heads/spec/other")


class LostWorkspaceRecordTests(WorkspaceFixture):
    """Deliveries whose workspace record is missing or damaged."""

    def stuck(self, spec: str) -> tuple[Path, Path]:
        """Leave an open draft of a delivery in its worktree and return the checkout and the record."""
        self.provision(spec)
        root, known = self.path(spec), set(self.records.glob("*.json"))
        write(root, spec, TEXT)
        with self.open_session(self.delivery(root, spec)) as process:
            self.begin_draft(process)
        path, = set(self.records.glob("*.json")) - known
        return root, path

    def recovery(self, root: Path, path: Path, spec: str) -> list[str]:
        return ["--root", str(root), "--recover", path.stem, "--spec", spec, "--base", "main", "--origin", ORIGIN,
                "--target-tip", self.live, "--repository-id", "12"]

    def abandonment(self, path: Path) -> str:
        reason, current = "The owner stops this delivery.", record_digest(json.loads(path.read_text()))
        return json.dumps({
            "action": "abandon", "evidence": {"references": ["owner review"], "gaps": []},
            "authorization": {"action": "abandon", "record": path.stem, "record_digest": current, "reason": reason},
            "confirmation": {"action": "abandon", "record_digest": current, "reason": reason}}) + "\n"

    def test_a_delivery_is_abandoned_without_a_usable_workspace_record(self) -> None:
        for number, damage in enumerate((None, "{broken")):
            with self.subTest(workspace="missing" if damage is None else "damaged"):
                spec = f".ai/specs/stuck-{number}.md"
                root, path = self.stuck(spec)
                file = self.record_file(spec)
                file.unlink() if damage is None else file.write_text(damage)
                self.assert_refused(self.delivery(root, spec, "--resume"), file.name)
                self.assert_refused(self.delivery(root, spec, "--run", "second"))
                if damage is not None:
                    self.assert_refused(self.provisioning(self.main, spec), file.name)
                before = checkout_state(root)
                status, replies = self.run_session(self.recovery(root, path, spec), lines=self.abandonment(path))
                self.assertEqual((status, replies[-1]["ok"]), (0, True), replies)
                self.assertEqual(replies[-1]["result"]["status"], "abandoned", replies)
                self.assertIn("abandonment", json.loads(path.read_text()))
                self.assertEqual(checkout_state(root), before)
                self.assertEqual(file.read_text() if file.exists() else None, damage)

    def test_a_recovery_needs_the_recorded_checkout_of_this_repository(self) -> None:
        root, path = self.stuck(SPEC)
        self.record_file().unlink()
        durable, request = path.read_bytes(), self.abandonment(path)
        shutil.rmtree(root)
        for label, prepare in {"a missing checkout": lambda: None,
                               "another repository": lambda: git(self.base, "init", "-q", str(root))}.items():
            prepare()
            for start in (root, self.main):
                with self.subTest(checkout=label, start=start.name):
                    status, replies = self.run_session(self.recovery(start, path, SPEC), lines=request)
                    self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                    self.assertEqual(path.read_bytes(), durable)

    def test_a_repeated_start_rebuilds_a_missing_workspace_record_from_the_delivery(self) -> None:
        elsewhere = self.linked("elsewhere", tip=self.stale)
        for number, label in enumerate(("main", "worktree", "elsewhere")):
            with self.subTest(start=label):
                spec = f".ai/specs/rebuilt-{number}.md"
                root, path = self.stuck(spec)
                durable = path.read_bytes()
                self.record_file(spec).unlink()
                before, main = checkout_state(root), checkout_state(self.main)
                start = {"main": self.main, "worktree": root, "elsewhere": elsewhere}[label]
                reply = self.provision(spec, root=start)
                record = self.workspace(spec)
                self.assertFalse(reply["created"])
                self.assertEqual(reply["workspace"], record)
                self.assertRegex(record.pop("created_at"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
                self.assertEqual(record, {
                    "schema_version": 1, "spec": spec, "base": "main", "base_tip": self.live, "state": "ready",
                    "path": str(root), "home_branch": f"spec/{root.name}", "created_by_run": False,
                    "removed_at": None, "setup": None})
                self.assertEqual((path.read_bytes(), checkout_state(root), checkout_state(self.main)),
                                 (durable, before, main))
                self.opens(self.delivery(root, spec, "--resume"))

    def test_a_start_rebuilds_nothing_for_a_checkout_that_is_not_registered(self) -> None:
        root, _ = self.stuck(SPEC)
        self.record_file().unlink()
        shutil.rmtree(root)
        git(self.main, "worktree", "prune")
        self.assert_refused(self.provisioning(self.main), str(root))
        git(self.base, "init", "-q", str(root))
        self.assert_refused(self.provisioning(self.main), str(root))


class ReleasedCheckoutTests(WorkspaceFixture):
    """Unresolved deliveries whose checkout no longer exists."""

    interrupted = MovedCheckoutTests.interrupted

    def worktree(self, relative: str, branch: str) -> Path:
        path = self.base / relative
        git(self.main, "worktree", "add", "-q", "--no-track", "-b", branch, str(path), self.live)
        return path

    def test_a_removed_worktree_stops_only_its_own_specification(self) -> None:
        def delete(root: Path) -> None:
            shutil.rmtree(root)

        def delete_and_prune(root: Path) -> None:
            shutil.rmtree(root)
            git(self.main, "worktree", "prune")

        def remove(root: Path) -> None:
            git(self.main, "worktree", "remove", str(root))

        older = self.linked("older")
        for number, end in enumerate((remove, delete, delete_and_prune)):
            for earlier in (False, True):
                label = f"{number}-{earlier}"
                source = self.worktree(f"first/source-{label}", f"source-{label}")
                self.interrupted(source, earlier=earlier)
                end(source)
                # After a removal Git gives this worktree the name of the removed one.
                newer = self.worktree(f"second/source-{label}", f"newer-{label}")
                for root in (self.main, older, newer):
                    with self.subTest(end=end.__name__, earlier_record=earlier, checkout=root.name):
                        self.opens(self.standalone(root))
                        self.opens(self.standalone(root, "--spec", OTHER))
                        for arguments in (self.standalone(root, "--spec", SPEC), self.delivery(root, SPEC)):
                            status, replies = self.run_session(arguments)
                            self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                for path in self.records.glob("*.json"):
                    path.unlink()

    def test_an_older_worktree_with_the_same_directory_name_is_another_checkout(self) -> None:
        self.fetch()
        older = self.worktree("first/same", "older")
        for earlier in (False, True):
            with self.subTest(earlier_record=earlier):
                source = self.worktree("second/same", f"source-{earlier}")
                self.interrupted(source, earlier=earlier)
                git(self.main, "worktree", "remove", str(source))
                self.opens(self.standalone(older))
                self.opens(self.standalone(older, "--spec", OTHER))
                for path in self.records.glob("*.json"):
                    path.unlink()


class OwnerMessageTests(WorkspaceFixture):
    """Results and messages that lead the owner back to a working state."""

    def test_a_setup_failure_ends_with_the_setup_command_of_the_runbook(self) -> None:
        self.advance({RUNBOOK: runbook("setup: exit 3")})
        self.provision()
        root = self.path()
        with self.open_session(self.standalone(root, "--spec", SPEC)) as process:
            self.ask(process, "record-setup", command_sha256=digest("exit 3"), exit_code=3)
        self.live = self.advance({RUNBOOK: runbook()})
        self.fetch()
        content = digest((root / SPEC).read_bytes())
        with self.open_session(self.delivery(root)) as process:
            self.begin_draft(process)
            self.ask(process, "accept-draft", report={
                "spec": SPEC, "verdict": "READY FOR DEVELOPMENT", "original_digest": content,
                "reviewed_digest": content, "review_evidence": "independent review receipt"})
            self.ask(process, "begin-development")

    def test_a_worktree_that_was_moved_works_again_after_the_named_owner_step(self) -> None:
        first = self.provision()
        root, moved = self.path(), self.base / "moved"
        root.rename(moved)
        self.assert_refused(self.provisioning(self.main), str(root), "moved back")
        moved.rename(root)
        reply = self.provision()
        self.assertEqual((reply["created"], reply["workspace"]), (False, first["workspace"]))


if __name__ == "__main__":
    unittest.main()
