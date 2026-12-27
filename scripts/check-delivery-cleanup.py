#!/usr/bin/env python3
"""Removal of finished specification worktrees, with real sessions, Git worktrees and killed processes.

The fixtures of the closure and workspace suites supply the deliveries. Every test works on a copy.
"""

from __future__ import annotations

from collections.abc import Callable
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
from types import ModuleType
from typing import Any
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import delivery_cleanup
from delivery_workspace import save_workspace


def module(name: str, file: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / file)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    sys.modules[name] = loaded
    spec.loader.exec_module(loaded)
    return loaded


REBUILD = module("cleanup_closure_fixture", "check-delivery-rebuild.py")
WORKSPACE = module("cleanup_workspace_fixture", "check-delivery-workspace.py")
WORK, FIRST = REBUILD.WORK, REBUILD.FIRST
setUpModule = REBUILD.setUpModule
digest, git, tree, write = WORKSPACE.digest, WORKSPACE.git, WORKSPACE.tree, WORKSPACE.write

SESSION = SCRIPTS / "delivery-session.py"
LIMIT = 60
ARCHIVE = "orchestrail-archive"
SCOPES = ("orchestrail-restack", "orchestrail-composite", "orchestrail-finalize")
OWNER_REQUEST = "--without-delivery"
TASK = f"{FIRST.archived_task}/T-01-deliver"
EVIDENCE = (".ai/context/finalization/", "checkpoints/", "repairs/", "verification/")
IGNORED = "\n".join((*EVIDENCE, "node_modules/", "__pycache__/", "generated/", "*.log", ".env*", ""))

# Stands in for git at the removal of a worktree: it fails, or kills the session beside the removal.
REMOVAL = """#!/bin/bash
if [[ " $* " == *" worktree remove "* ]]; then
  if [ "$REMOVAL" = fail ]; then echo "fatal: simulated failure" >&2; exit 128; fi
  if [ "$REMOVAL" = after ]; then "$REAL_GIT" "$@" || exit $?; fi
  kill -9 $PPID
  exit 1
fi
exec "$REAL_GIT" "$@"
"""

# Stands in for git and appends to one file, once, as soon as the scoped hook records were moved.
LATE = """#!/bin/bash
if [ ! -e "$LATE_SCOPE" ] && [ ! -e "$LATE_MARK" ]; then
  touch "$LATE_MARK"
  echo "written late" >> "$LATE_FILE"
fi
exec "$REAL_GIT" "$@"
"""

# Stands in for git and runs one command, once, as soon as the scoped hook records were moved.
LATE_COMMAND = """#!/bin/bash
if [ ! -e "$LATE_SCOPE" ] && [ ! -e "$LATE_MARK" ]; then
  touch "$LATE_MARK"
  PATH="$REAL_PATH" bash -c "$LATE_COMMAND" > "$LATE_MARK" || exit 1
fi
exec "$REAL_GIT" "$@"
"""

# Runs a session and adds text to a file in the moment when its copy is created.
MEDDLED = """
import os, runpy, sys
name, script = sys.argv[1], sys.argv[2]
sys.argv = sys.argv[2:]
sys.path.insert(0, os.path.dirname(script))
done = False

def watch(event, arguments):
    global done
    if event == "open" and not done and isinstance(arguments[0], (str, os.PathLike)):
        path = os.fspath(arguments[0])
        if "orchestrail-archive" in str(path) and str(path).endswith("/accepted.json"):
            done = True
            with open(name, "a") as stream:
                stream.write("written during the copy")

sys.addaudithook(watch)
runpy.run_path(script, run_name="__main__")
"""

# Runs a session that kills itself before it renames or removes something, after a number of such changes.
KILLED = """
import os, runpy, signal, sys
remaining, script = int(sys.argv[1]), sys.argv[2]
sys.argv = sys.argv[2:]
sys.path.insert(0, os.path.dirname(script))
CHANGES = {"os.rename", "os.remove", "os.rmdir", "os.link", "os.symlink"}
LOCKS = ("orchestrail-locks", "orchestrail-delivery")

def watch(event, arguments):
    global remaining
    if event == "subprocess.Popen":
        counted = "remove" in arguments[1]
    else:
        counted = event in CHANGES and not any(name in os.fsdecode(arguments[0]) for name in LOCKS)
    if counted:
        remaining -= 1
        if remaining < 0:
            os.kill(os.getpid(), signal.SIGKILL)

sys.addaudithook(watch)
runpy.run_path(script, run_name="__main__")
"""


def files(root: Path) -> dict[str, tuple[int, bytes]]:
    """Return the permissions and bytes of every regular file below a directory."""
    return {name: (stat.S_IMODE(mode), content) for name, (mode, content) in tree(root).items()
            if stat.S_ISREG(mode)}


class Cleaning(unittest.TestCase):
    """The cleanup of one worktree. A fixture names its main checkout, worktree and specification."""

    main: Path
    common: Path
    root: Path
    spec: str

    def variables(self) -> dict[str, str]:
        raise NotImplementedError

    def run_script(self, *command: str, **variables: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, "-B", *command], text=True, capture_output=True, timeout=LIMIT,
                              stdin=subprocess.DEVNULL, env={**self.variables(), **variables})

    def arguments(self, *extra: str) -> list[str]:
        return [str(SESSION), "--cleanup", "--root", str(self.main), "--spec", self.spec, *extra]

    def answer(self, result: subprocess.CompletedProcess[str]) -> dict[str, Any]:
        self.assertTrue(result.stdout, f"the cleanup gave no reply: {result.stderr}")
        reply, = (json.loads(line) for line in result.stdout.splitlines())
        self.assertEqual(result.returncode == 0, reply["ok"], reply)
        return reply

    def cleanup(self, *extra: str) -> dict[str, Any]:
        return self.answer(self.run_script(*self.arguments(*extra)))

    def with_removal(self, kind: str, *extra: str) -> subprocess.CompletedProcess[str]:
        """Run a cleanup whose removal fails, or that is killed right before or after the removal."""
        directory = self.main.parent / "replaced"
        write(directory, "git", REMOVAL).chmod(0o755)
        path = self.variables().get("PATH", os.defpath)
        result = self.run_script(*self.arguments(*extra), REMOVAL=kind, REAL_GIT=str(shutil.which("git")),
                              PATH=f"{directory}{os.pathsep}{path}")
        if kind != "fail":
            self.assertEqual(-signal.SIGKILL, result.returncode, result.stdout + result.stderr)
        return result

    # What a run leaves beside its commits

    def scoped(self, kind: str) -> Path:
        return self.common / kind / digest(str(self.root))

    def leave_files(self, task: str = TASK) -> None:
        """Leave ignored evidence, disposable directories and scoped hook records behind."""
        exclude = self.common / "info/exclude"
        exclude.write_text(exclude.read_text() + IGNORED)
        git(self.main, "config", "orchestrail.disposablePath", "generated")
        for name, mode in {f"{task}/checkpoints/accepted.json": 0o600, f"{task}/repairs/attempt/run.sh": 0o755,
                           f"{Path(task).parent}/verification/unit.txt": 0o640,
                           ".ai/context/finalization/notes/result.json": 0o644}.items():
            write(self.root, name, f"evidence of {name}\n").chmod(mode)
        for name in ("node_modules/package/index.js", "web/__pycache__/page.pyc", "web/generated/page.js"):
            write(self.root, name, "disposable\n")
        for kind in SCOPES:
            write(self.scoped(kind), f"{digest(kind)}.json", f"record of {kind}\n").chmod(0o600)

    def ignored_evidence(self) -> dict[str, tuple[int, bytes]]:
        rows = git(self.root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z").split("\0")
        return {name: (stat.S_IMODE((self.root / name).stat().st_mode), (self.root / name).read_bytes())
                for name in rows if any(part in name for part in EVIDENCE)}

    def hook_records(self) -> dict[str, tuple[int, bytes]]:
        """The scoped hook records under the names that they have in the archive."""
        return {f"hook-records/{kind}/{name}": entry for kind in SCOPES if self.scoped(kind).is_dir()
                for name, entry in files(self.scoped(kind)).items()}

    # Observations

    def lifecycle_file(self) -> Path:
        return self.common / "orchestrail-worktrees" / f"{digest(self.spec)}.json"

    def lifecycle(self) -> dict[str, Any]:
        return json.loads(self.lifecycle_file().read_bytes())

    def change_lifecycle(self, **fields: Any) -> None:
        save_workspace(self.common, {**self.lifecycle(), **fields})

    def archives(self) -> list[Path]:
        return sorted((self.common / ARCHIVE / digest(self.spec)).glob("*"))

    def is_archived(self, expected: dict[str, tuple[int, bytes]]) -> bool:
        return any(expected.items() <= files(archive).items() for archive in self.archives())

    def is_registered(self) -> bool:
        return f"worktree {self.root}" in git(self.main, "worktree", "list", "--porcelain").splitlines()

    def refs(self) -> str:
        return git(self.main, "for-each-ref", "--format=%(refname) %(objectname)")

    def everything(self) -> dict[str, Any]:
        """Everything that a cleanup leaves alone when the worktree stays."""
        return {
            "main": WORKSPACE.checkout_state(self.main), "refs": self.refs(),
            "record": self.lifecycle_file().read_bytes(),
            "worktrees": tree(self.main / ".worktrees"), "scopes": {kind: tree(self.common / kind) for kind in SCOPES},
            "archive": tree(self.common / ARCHIVE), "registered": git(self.main, "worktree", "list", "--porcelain"),
        }

    # Results

    def assert_kept(self, *named: str, extra: tuple[str, ...] = ()) -> None:
        """Expect a reason for each name, and no other reason for one cause. Nothing is written, not even an archive."""
        before = self.everything()
        reply = self.cleanup(*extra)
        self.assertEqual((True, False, str(self.root)), (reply["ok"], reply["removed"], reply["path"]), reply)
        if len(named) == 1:
            self.assertEqual(1, len(reply["reasons"]), reply)
        for name in named:
            self.assertTrue(any(name in reason for reason in reply["reasons"]), f"{name} is missing: {reply}")
        self.assertEqual(before, self.everything())

    def assert_not_removed(self, *named: str, extra: tuple[str, ...] = ()) -> None:
        """Expect a refusal or a kept worktree, whichever fits, that names its cause."""
        before = self.lifecycle_file().read_bytes()
        reply = self.cleanup(*extra)
        self.assertIsNot(reply.get("removed"), True, reply)
        for name in named:
            self.assertIn(name, json.dumps(reply, ensure_ascii=False))
        self.assertEqual(before, self.lifecycle_file().read_bytes())

    def assert_in_archive(self, expected: dict[str, tuple[int, bytes]]) -> None:
        """One archive holds all files with their bytes and modes, and its manifest describes each of them."""
        self.assertTrue(expected)
        archive = next((path for path in self.archives() if expected.items() <= files(path).items()), None)
        self.assertIsNotNone(archive, f"no archive holds {sorted(expected)}")
        held = files(archive)
        manifest = json.loads(held.pop("manifest.json")[1])
        self.assertEqual((1, str(self.root)), (manifest["schema_version"], manifest["worktree"]))
        self.assertEqual({name: (len(content), digest(content)) for name, (_, content) in held.items()},
                         {row["path"]: (row["size"], row["sha256"]) for row in manifest["files"]})

    def assert_gone(self) -> None:
        self.assertFalse(os.path.lexists(self.root))
        self.assertFalse(self.is_registered())
        self.assertEqual({}, self.hook_records())
        record = self.lifecycle()
        self.assertEqual("removed", record["state"])
        self.assertRegex(record["removed_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def assert_removed(self, *extra: str) -> dict[str, Any]:
        """Expect a complete cleanup that changes nothing except the worktree and its records."""
        expected = {**self.ignored_evidence(), **self.hook_records()}
        main, refs, record = WORKSPACE.checkout_state(self.main), self.refs(), self.lifecycle()
        reply = self.cleanup(*extra)
        self.assertEqual((True, True, str(self.root), []),
                         tuple(reply.get(name) for name in ("ok", "removed", "path", "reasons")), reply)
        self.assert_gone()
        self.assertEqual({**record, "state": "removed", "removed_at": self.lifecycle()["removed_at"]}, self.lifecycle())
        self.assertEqual((main, refs), (WORKSPACE.checkout_state(self.main), self.refs()))
        if expected:
            self.assert_in_archive(expected)
        return reply


class ClosedFixture(REBUILD.ClosureFixture, Cleaning):
    """A delivery whose closure was merged. Its worktree is clean and holds ignored files of the run."""

    stage = "closed"

    def variables(self) -> dict[str, str]:
        return self.environment()

    def build(self) -> None:
        super().build()
        self.close()

    def close(self) -> None:
        """Let the session merge the first closure, and leave the files of the run behind."""
        self.git(self.project, "remote", "set-url", "origin", REBUILD.ORIGIN_URL)
        self.select(FIRST)
        session = self.session()
        self.do_publish(session, self.commit_first(session))
        self.follow(session)
        session.kill()
        self.settle_down()

    def settle_down(self) -> None:
        self.main, self.root, self.spec = self.project, self.worktree, FIRST.spec
        self.leave_files()

    def setUp(self) -> None:
        super().setUp()
        self.main, self.root, self.spec = self.project, self.worktree, FIRST.spec
        self.git(self.project, "remote", "set-url", "origin", str(self.origin))

    def change_delivery(self, change: Callable[[dict[str, Any]], object]) -> None:
        record = self.record()
        change(record)
        self.record_file().write_text(json.dumps(record))

    def commit_on(self, parent: str, message: str = "Unmerged work") -> str:
        """Make a commit with the tree of its parent. No branch or checkout changes."""
        return self.git(self.project, "commit-tree", f"{parent}^{{tree}}", "-p", parent, "-m", message)


class FinishedWorktree(ClosedFixture):
    """A cleanup without a request of the owner."""

    def test_a_previous_closure_cannot_end_a_new_worktree(self) -> None:
        self.assert_removed()
        started = self.answer(self.run_script(str(SESSION), "--provision", "--root", str(self.main),
                                              "--spec", self.spec, "--base", "main"))
        self.assertTrue(started["created"], started)
        self.assert_kept("--without-delivery")

    def test_a_clean_worktree_is_removed_and_its_evidence_is_archived(self) -> None:
        journal, = (self.root / ".ai/context/finalization").glob("*/journal.json")
        self.assertIn(journal.relative_to(self.root).as_posix(), self.ignored_evidence())
        reply = self.assert_removed()
        self.assertEqual(["git", "-C", str(self.main), "branch", "-d", FIRST.home], reply["home_branch_command"])
        self.assertTrue(self.git(self.main, "rev-parse", "--verify", f"refs/heads/{FIRST.home}"))

    def test_a_closure_that_had_nothing_to_publish_counts_as_confirmed(self) -> None:
        def empty(record: dict[str, Any]) -> None:
            record.pop("closure_attempts")
            record["receipts"][-1]["evidence"] = {"outcome": "verified-no-op", "tip": self.live()}
        self.change_delivery(empty)
        self.assert_removed()

    def test_each_unsafe_condition_keeps_the_worktree(self) -> None:
        outside = self.work / "outside"

        def hide_change() -> None:
            self.git(self.root, "update-index", "--assume-unchanged", "notes")
            write(self.root, "notes", "hidden\n")

        def commit_on_head() -> str:
            self.git(self.root, "commit", "-q", "--allow-empty", "-m", "Unmerged work")
            return self.git(self.root, "rev-parse", "HEAD")

        def commit_on_a_delivered_branch() -> str:
            commit = self.commit_on(self.delivery.tip)
            self.git(self.project, "branch", self.delivery.branch, commit)
            return commit

        def commit_on_a_visited_branch() -> str:
            closure = self.git(self.root, "branch", "--show-current")
            self.git(self.root, "switch", "-q", "-c", "feat/extra")
            commit = commit_on_head()
            self.git(self.root, "switch", "-q", closure)
            return commit

        def link_evidence() -> None:
            write(outside, "private.txt", "not evidence\n")
            (self.root / TASK / "checkpoints/linked").symlink_to(outside, target_is_directory=True)

        def move() -> str:
            self.git(self.project, "worktree", "move", str(self.root), str(self.root.with_name("moved")))
            return str(self.root.with_name("moved"))

        # A change returns the text that the reason has to name, unless the table gives it.
        cases: dict[str, tuple[Callable[[], Any], str | None]] = {
            "a modified tracked file": (lambda: write(self.root, "notes", "edited\n"), "notes"),
            "a modified file that the index hides": (hide_change, "notes"),
            "an untracked file": (lambda: write(self.root, "draft.txt", "own\n"), "draft.txt"),
            "an unknown ignored file": (lambda: write(self.root, "web/debug.log", "own\n"), "web/debug.log"),
            "an environment file": (lambda: write(self.root, "web/.env", "KEY=value\n"), "web/.env"),
            "a link in the evidence": (link_evidence, "checkpoints/linked"),
            "a commit on HEAD": (commit_on_head, None),
            "a commit on a delivered branch": (commit_on_a_delivered_branch, None),
            "a commit on a branch that was checked out here": (commit_on_a_visited_branch, None),
            "an adopted worktree": (lambda: self.change_lifecycle(created_by_run=False), "adopted"),
            "another registered path": (move, None),
        }
        for label, (change, named) in cases.items():
            with self.subTest(label):
                self.setUp()
                result = change()
                self.assert_kept(result if named is None else named)

    def test_a_state_of_git_that_a_removal_would_lose_keeps_the_worktree(self) -> None:
        self.git(self.project, "worktree", "lock", str(self.root))
        self.assert_kept("locked")
        self.git(self.project, "worktree", "unlock", str(self.root))
        self.git(self.root, "bisect", "start")
        self.assert_kept("BISECT_LOG")

    def test_an_environment_file_in_the_evidence_keeps_the_worktree(self) -> None:
        write(self.root, f"{TASK}/checkpoints/.env", "KEY=value\n")
        self.assert_kept("checkpoints/.env")

    def leave_detached_commit(self) -> str:
        """Commit on a detached HEAD and return to the branch, so that only the HEAD log knows the commit."""
        branch = self.git(self.root, "branch", "--show-current")
        self.git(self.root, "switch", "-q", "--detach")
        self.git(self.root, "commit", "-q", "--allow-empty", "-m", "Detached work")
        commit = self.git(self.root, "rev-parse", "HEAD")
        self.git(self.root, "switch", "-q", branch)
        return commit

    def test_a_commit_that_only_the_head_log_knows_keeps_the_worktree(self) -> None:
        start = self.git(self.root, "rev-parse", "HEAD")
        self.git(self.root, "commit", "-q", "--allow-empty", "-m", "First version")
        self.git(self.root, "commit", "-q", "--amend", "--allow-empty", "-m", "Second version")
        self.git(self.root, "reset", "-q", "--hard", start)
        commit = self.leave_detached_commit()
        # The one reason also shows that replaced commits are no obstacle.
        self.assert_kept(f"`git branch <new name> {commit}`")
        self.git(self.main, "branch", "kept", commit)
        self.assert_removed()
        self.assertEqual(commit, self.git(self.main, "rev-parse", "refs/heads/kept"))

    def test_a_logged_commit_without_an_object_does_not_stop_the_cleanup(self) -> None:
        commit = self.leave_detached_commit()
        (self.common / "objects" / commit[:2] / commit[2:]).unlink()
        self.assert_removed()

    def test_a_closure_that_the_base_does_not_hold_keeps_the_worktree(self) -> None:
        commit = self.commit_on(self.live(), "Another closure")
        self.change_delivery(lambda record: record["receipts"][-1]["evidence"].update(merge_commit=commit))
        self.assert_kept(commit)

    def test_the_lock_file_of_the_state_tool_is_no_obstacle(self) -> None:
        exclude = self.common / "info/exclude"
        exclude.write_text(exclude.read_text() + ".state-tool.lock\n.state.md.*.tmp\n")
        write(self.root, f"{FIRST.archived_task}/.state-tool.lock", "{}\n")
        write(self.root, f"{FIRST.task}/.state-tool.lock", "{}\n")
        unfinished = write(self.root, f"{FIRST.archived_task}/.state.md.1.tmp", "unfinished\n")
        self.assert_kept(".state.md.1.tmp")
        unfinished.unlink()
        self.assert_removed()

    def test_content_that_git_does_not_list_keeps_the_worktree(self) -> None:
        def nest_repository() -> None:
            self.git(self.root / ".ai/memory", "init", "-q", "--template=")

        def hide_directory() -> None:
            write(self.root, "web/generated-by-hand/page.txt", "own\n")
            (self.root / "web/generated-by-hand").chmod(0)

        exclude = self.common / "info/exclude"
        for named, change in {".ai/memory/.git": nest_repository, "web/generated-by-hand": hide_directory}.items():
            with self.subTest(named):
                self.setUp()
                exclude.write_text(exclude.read_text() + "generated-by-hand/\n")
                change()
                try:
                    self.assert_kept(named)
                finally:
                    if (self.root / named).is_dir():
                        (self.root / named).chmod(0o700)

    def test_a_commit_of_a_reference_of_the_worktree_keeps_it(self) -> None:
        for name in ("refs/worktree/kept", "refs/bisect/kept", "refs/rewritten/kept"):
            with self.subTest(name):
                self.setUp()
                commit = self.commit_on(self.live())
                self.git(self.root, "update-ref", name, commit)
                self.assert_kept(commit)

    def test_all_reasons_are_reported_together(self) -> None:
        write(self.root, "notes", "edited\n")
        write(self.root, "draft.txt", "own\n")
        write(self.root, "web/debug.log", "own\n")
        self.change_lifecycle(created_by_run=False)
        commit = self.commit_on(self.delivery.tip)
        self.git(self.project, "branch", self.delivery.branch, commit)
        self.assert_kept("notes", "draft.txt", "web/debug.log", "adopted", commit)

    def test_a_branch_whose_pull_request_was_verified_as_merged_is_no_obstacle(self) -> None:
        """A squash merge leaves the commits of the branch outside the base."""
        tip = self.commit_on(self.delivery.tip)
        self.git(self.project, "branch", self.delivery.branch, tip)
        path, = (self.root / ".ai/context/finalization").glob("*/journal.json")
        journal = json.loads(path.read_bytes())
        candidate, = journal["repositories"][0]["candidates"]
        url = "https://github.com/example/delivery/pull/1"
        receipt = {"url": url, "state": "MERGED", "head_ref": self.delivery.branch, "head_sha": tip,
                   "base_ref": "main", "merge_commit": self.delivery.integration}
        candidate.update(original_tip=tip, expected_tip=tip, integration_method="pr", pr=url, pr_receipt=receipt,
                         pr_receipts=[receipt])
        journal["plan_digest"] = digest(WORK.encoded({key: journal[key] for key in ("repositories", "actions")}))
        path.write_bytes(WORK.encoded(journal))

        def bind(record: dict[str, Any]) -> None:
            final, = (row for row in record["receipts"] if row["stage"] == "finalization")
            final["evidence"]["revision"] = digest(path.read_bytes())
        self.change_delivery(bind)
        self.assert_removed()


class UnconfirmedClosure(REBUILD.ClosureFixture, Cleaning):
    """A merged closure whose result the session never learned."""

    variables = ClosedFixture.variables

    def test_a_merge_that_the_delivery_does_not_confirm_keeps_the_worktree(self) -> None:
        session = self.session()
        self.do_publish(session, self.commit_first(session))
        self.follow(session, before="merge")
        session.kill()
        self.land(10)
        ClosedFixture.settle_down(self)
        self.git(self.project, "remote", "set-url", "origin", str(self.origin))
        for extra in ((), (OWNER_REQUEST,)):
            with self.subTest(extra):
                self.assert_kept("closure", extra=extra)


class InterruptedCleanup(ClosedFixture):
    """Cleanups that a kill or a failure ends between two steps."""

    def progress(self, evidence: dict[str, Any], records: dict[str, Any]) -> tuple[bool, bool, bool]:
        """Tell whether the evidence is copied, the scoped records are moved and the worktree is gone."""
        moved = not self.hook_records() and self.is_archived(records)
        return self.is_archived(evidence), moved, not self.is_registered()

    def test_a_cleanup_killed_before_any_of_its_changes_is_completed(self) -> None:
        script = write(self.work, "killed.py", KILLED)
        evidence, records, seen = self.ignored_evidence(), self.hook_records(), set()
        for number in range(100):
            self.setUp()
            script.write_text(KILLED)
            result = self.run_script(str(script), str(number), *self.arguments())
            if result.returncode != -signal.SIGKILL:
                self.assertTrue(self.answer(result)["removed"], result.stdout)
                break
            seen.add(self.progress(evidence, records))
            with self.subTest(killed_after=number):
                reply = self.cleanup()
                self.assertTrue(reply["ok"] and reply["removed"], reply)
                self.assert_gone()
                self.assertTrue(self.is_archived(evidence) and self.is_archived(records))
        self.assert_in_archive({**evidence, **records})
        self.assertLessEqual({(True, False, False), (True, True, False), (True, True, True)}, seen,
                             "a step was not interrupted")

    def test_a_repeated_cleanup_of_a_removed_worktree_changes_nothing(self) -> None:
        self.assertTrue(self.cleanup()["removed"])
        before = self.everything()
        reply = self.cleanup()
        self.assertEqual((True, True, []), (reply["ok"], reply["removed"], reply["reasons"]), reply)
        self.assertEqual(before, self.everything())

    def test_a_failed_removal_moves_the_scoped_records_back(self) -> None:
        before = self.everything()
        reply = self.answer(self.with_removal("fail"))
        self.assertFalse(reply["ok"], reply)
        self.assertIn(str(self.root), reply["error"])
        self.assertEqual({**before, "archive": None}, {**self.everything(), "archive": None})
        self.assert_removed()

    def test_a_condition_that_fails_after_an_interruption_moves_the_scoped_records_back(self) -> None:
        """The worktree stays in use, and the hook reads its records only at their own place."""
        records, later = self.hook_records(), "a later record\n"
        for label, returned in {"no later record": None, "a later record": SCOPES[2]}.items():
            with self.subTest(label):
                self.setUp()
                self.with_removal("before")
                self.assertEqual({}, self.hook_records())
                kept = files(self.common / ARCHIVE)
                expected = dict(records)
                if returned:
                    name = f"{digest(returned)}.json"
                    write(self.scoped(returned), name, later).chmod(0o600)
                    expected[f"hook-records/{returned}/{name}"] = (0o600, later.encode())
                write(self.root, "draft.txt", "own\n")
                reply = self.cleanup()
                self.assertEqual((False, 1), (reply["removed"], len(reply["reasons"])), reply)
                self.assertIn("draft.txt", reply["reasons"][0])
                self.assertEqual(expected, self.hook_records())
                left = {name: entry for name, entry in kept.items()
                        if returned and name.endswith(f"/hook-records/{returned}/{digest(returned)}.json")
                        or "/hook-records/" not in name}
                self.assertEqual(left, files(self.common / ARCHIVE))
                (self.root / "draft.txt").unlink()
                # The run continues and changes a record, so the interrupted archive is outdated.
                write(self.scoped(SCOPES[0]), f"{digest(SCOPES[0])}.json", "a newer record\n")
                self.assert_removed()

    def test_a_file_that_changes_before_the_removal_keeps_the_worktree(self) -> None:
        for name in ("web/late.log", f"{TASK}/checkpoints/late.json", f"{TASK}/checkpoints/accepted.json"):
            with self.subTest(name):
                self.setUp()
                records, before = self.hook_records(), self.lifecycle()
                directory = self.work / "late"
                write(directory, "git", LATE).chmod(0o755)
                result = self.run_script(
                    *self.arguments(), PATH=f"{directory}{os.pathsep}{self.variables()['PATH']}",
                    REAL_GIT=str(shutil.which("git")), LATE_SCOPE=str(self.scoped(SCOPES[2])),
                    LATE_MARK=str(self.work / "late-mark"), LATE_FILE=str(self.root / name))
                self.assertTrue((self.work / "late-mark").exists())
                reply = self.answer(result)
                self.assertEqual((True, False, 1), (reply["ok"], reply["removed"], len(reply["reasons"])), reply)
                self.assertIn(name, reply["reasons"][0])
                self.assertTrue((self.root / name).read_text().endswith("written late\n"))
                self.assertEqual((records, before), (self.hook_records(), self.lifecycle()))
                if name.endswith(".log"):
                    (self.root / name).unlink()
                self.assert_removed()

    def test_work_that_appears_before_the_removal_keeps_the_worktree(self) -> None:
        directory, mark = self.work / "late", self.work / "late-mark"
        root = shlex.quote(str(self.root))
        cases = {"a commit": f"git -C {root} commit -q --allow-empty -m late && git -C {root} rev-parse HEAD",
                 "a repository": f"git init -q --template= {root}/.ai/memory && echo .ai/memory/.git",
                 "a lock": f"git -C {root} worktree lock {root} && echo locked"}
        for label, command in cases.items():
            with self.subTest(label):
                self.setUp()
                self.git(self.root, "switch", "-q", "--detach")
                records, before = self.hook_records(), self.lifecycle()
                write(directory, "git", LATE_COMMAND).chmod(0o755)
                path = self.variables()["PATH"]
                reply = self.answer(self.run_script(
                    *self.arguments(), PATH=f"{directory}{os.pathsep}{path}", REAL_PATH=path, LATE_COMMAND=command,
                    REAL_GIT=str(shutil.which("git")), LATE_SCOPE=str(self.scoped(SCOPES[2])), LATE_MARK=str(mark)))
                self.assertEqual((True, False, 1), (reply["ok"], reply["removed"], len(reply["reasons"])), reply)
                self.assertTrue(mark.read_text().strip())
                self.assertIn(mark.read_text().strip(), reply["reasons"][0])
                self.assertEqual((records, before), (self.hook_records(), self.lifecycle()))

    def test_a_copy_that_differs_from_its_source_ends_no_archive(self) -> None:
        script = write(self.work, "meddled.py", MEDDLED)
        name = f"{TASK}/checkpoints/accepted.json"
        reply = self.answer(self.run_script(str(script), str(self.root / name), *self.arguments()))
        self.assertTrue((self.root / name).read_text().endswith("written during the copy"))
        self.assertIsNot(reply.get("removed"), True, reply)
        self.assertEqual([], [path for path in self.archives() if (path / "manifest.json").exists()])
        self.assert_removed()

    def test_the_commits_of_a_missing_directory_keep_its_registration(self) -> None:
        self.with_removal("before")
        branch = self.git(self.root, "branch", "--show-current")
        self.git(self.root, "switch", "-q", "--detach")
        self.git(self.root, "commit", "-q", "--allow-empty", "-m", "Detached work")
        detached = self.git(self.root, "rev-parse", "HEAD")
        self.git(self.root, "switch", "-q", branch)
        delivered = self.commit_on(self.delivery.tip)
        self.git(self.project, "branch", self.delivery.branch, delivered)
        shutil.rmtree(self.root)
        self.assert_kept(delivered, f"`git branch <new name> {detached}`")

    def test_the_archive_proves_merged_branches_of_a_missing_directory(self) -> None:
        def removal_without_directory() -> None:
            self.with_removal("before")
            shutil.rmtree(self.root)
            reply = self.cleanup()
            self.assertEqual((True, True, []), tuple(reply.get(key) for key in ("ok", "removed", "reasons")), reply)
            self.assert_gone()

        self.assert_removed = removal_without_directory
        FinishedWorktree.test_a_branch_whose_pull_request_was_verified_as_merged_is_no_obstacle(self)

    def test_a_directory_that_disappeared_needs_its_archive(self) -> None:
        for label, kind in {"an interrupted removal": "before", "a lost directory": None}.items():
            with self.subTest(label):
                self.setUp()
                expected = {**self.ignored_evidence(), **self.hook_records()}
                if kind is not None:
                    self.with_removal(kind)
                shutil.rmtree(self.root)
                if kind is None:
                    self.assert_kept(str(self.root))
                else:
                    self.assertTrue(self.cleanup()["removed"])
                    self.assert_gone()
                    self.assert_in_archive(expected)

    def test_a_changed_archive_does_not_end_an_interrupted_cleanup(self) -> None:
        for name in (f"{TASK}/checkpoints/accepted.json",
                     f"hook-records/{SCOPES[0]}/{digest(SCOPES[0])}.json"):
            with self.subTest(name):
                self.setUp()
                self.with_removal("after")
                archive, = self.archives()
                self.assertTrue((archive / name).is_file(), f"the archive has no {name}")
                (archive / name).write_text("changed\n")
                before = files(self.common / ARCHIVE)
                self.assert_not_removed(str(archive))
                self.assertEqual(before, files(self.common / ARCHIVE))

    def test_records_that_returned_after_their_move_replace_nothing(self) -> None:
        self.with_removal("before")
        kept = files(self.common / ARCHIVE)
        file = write(self.scoped(SCOPES[2]), f"{digest(SCOPES[2])}.json", "a later record\n")
        self.cleanup()
        after = files(self.common / ARCHIVE)
        self.assertEqual({}, {name: entry for name, entry in kept.items() if after.get(name) != entry})
        self.assertTrue(file.is_file() or b"a later record\n" in [content for _, content in after.values()])

    def test_an_archive_or_scope_that_leads_elsewhere_is_not_used(self) -> None:
        archive, outside = self.common / ARCHIVE, self.work / "outside"

        def link(path: Path) -> None:
            path.parent.mkdir(exist_ok=True)
            if path.exists():
                shutil.rmtree(path)
            path.symlink_to(outside, target_is_directory=True)

        cases: dict[str, tuple[Path, Callable[[Path], object]]] = {
            "a linked archive": (archive, link), "a file": (archive, lambda path: path.write_text("own\n")),
            "a linked archive of the specification": (archive / digest(self.spec), link),
            "linked scoped records": (self.scoped(SCOPES[2]), link),
        }
        for label, (path, occupy) in cases.items():
            with self.subTest(label):
                self.setUp()
                write(outside, "private.txt", "not a record\n")
                occupy(path)
                before, foreign = self.everything(), tree(outside)
                self.assert_not_removed(str(path))
                after = self.everything()
                self.assertEqual((before["worktrees"], before["scopes"]), (after["worktrees"], after["scopes"]))
                self.assertEqual(foreign, tree(outside))


class SupersededFixture(REBUILD.OvertakenFixture, ClosedFixture):
    """A closure that was published first and then replaced by one rebuild, which is merged."""

    stage = "superseded"

    def build(self) -> None:
        REBUILD.OvertakenFixture.build(self)
        session = self.session()
        self.follow(session)
        session.kill()
        self.settle_down()

    def close(self) -> None:
        """The first closure stays open until another run overtakes it."""


class SupersededClosure(SupersededFixture):
    """Closure branches that never reach the base."""

    def test_a_superseded_closure_does_not_prevent_the_removal(self) -> None:
        first, merged = self.attempts()
        self.assertEqual(("superseded", 10, "published", 11),
                         (first["state"], first["number"], merged["state"], merged["number"]))
        self.assert_removed()

    def test_an_interrupted_removal_of_a_missing_directory_is_completed(self) -> None:
        self.with_removal("before")
        shutil.rmtree(self.root)
        reply = self.cleanup()
        self.assertEqual((True, True), (reply["ok"], reply.get("removed")), reply)
        self.assert_gone()

    def test_a_superseded_closure_with_content_that_the_merged_one_lacks_prevents_it(self) -> None:
        plan = f"{FIRST.archived_task}/plan.md"
        blob = self.git(self.project, "rev-parse", f"{self.attempts()[0]['head']}:{plan}")
        other = self.git(self.project, "rev-parse", f"{self.attempts()[0]['head']}:product-alpha")
        for label, entry in {"another text": f"100644,{other},{plan}", "another mode": f"100755,{blob},{plan}",
                             "another path": f"100644,{blob},{FIRST.archived_task}/extra.md"}.items():
            with self.subTest(label):
                self.setUp()
                attempt = self.attempts()[0]
                index = {**self.environment(), "GIT_INDEX_FILE": str(self.work / "index")}
                for command in (["read-tree", attempt["head"]], ["update-index", "--add", "--cacheinfo", entry]):
                    subprocess.run(["git", *command], cwd=self.project, env=index, check=True)
                changed = subprocess.run(["git", "write-tree"], cwd=self.project, env=index, check=True, text=True,
                                         capture_output=True).stdout.strip()
                head = self.git(self.project, "commit-tree", changed, "-p", attempt["parent"], "-m", "docs: archive")
                self.git(self.project, "update-ref", f"refs/heads/{attempt['branch']}", head)
                self.change_delivery(lambda record: record["closure_attempts"][0].update(head=head, tree=changed))
                self.assert_kept(attempt["branch"])

    def test_a_commit_above_a_superseded_closure_prevents_it(self) -> None:
        attempt = self.attempts()[0]
        commit = self.commit_on(attempt["head"])
        self.git(self.project, "update-ref", f"refs/heads/{attempt['branch']}", commit)
        self.assert_kept(commit)


class UnpublishedClosures(SupersededFixture):
    """Two rebuilds. The first closure had no pull request, and the second one had no commit either."""

    stage = "unpublished"

    def build(self) -> None:
        REBUILD.ClosureFixture.build(self)
        self.git(self.project, "remote", "set-url", "origin", REBUILD.ORIGIN_URL)
        self.select(FIRST)
        session = self.session()
        self.commit_first(session)
        self.other_run()
        self.follow(session, after="create")
        self.move_base({REBUILD.PROGRESS: self.live_text(REBUILD.PROGRESS) + "\n- **Another round.** Done.\n"})
        self.follow(session)
        session.kill()
        self.settle_down()

    def test_closures_without_a_pull_request_or_a_commit_do_not_prevent_the_removal(self) -> None:
        rows = [(row["state"], row["head"] is None, row["number"]) for row in self.attempts()]
        self.assertEqual([("superseded", False, None), ("superseded", True, None), ("published", False, 10)], rows)
        self.assert_removed()

    def test_an_unrecorded_commit_on_a_planned_closure_prevents_it(self) -> None:
        attempt = self.attempts()[1]
        commit = self.commit_on(attempt["parent"])
        self.git(self.project, "update-ref", f"refs/heads/{attempt['branch']}", commit)
        self.assert_kept(commit)


class LaterPhase(WORK.WorktreeFixture, Cleaning):
    """A specification with two phases whose worktree is removed between them."""

    stage = "phase"
    variables = ClosedFixture.variables

    def build(self) -> None:
        super().build()
        self.go_home(self.delivery)

    def setUp(self) -> None:
        super().setUp()
        self.main, self.root, self.spec = self.project, self.worktree, WORK.SPEC

    def test_a_second_phase_gets_its_worktree_and_can_delete_its_branches(self) -> None:
        first = self.record(self.delivery)
        self.assert_allowed()
        self.git(self.root, "branch", "-q", "-D", self.delivery.branch)
        receipt = files(first.receipt_path.parent)
        self.assert_removed(OWNER_REQUEST)
        self.assertTrue(self.is_archived({f"hook-records/{SCOPES[2]}/{name}": row for name, row in receipt.items()}))
        started = self.answer(self.run_script(str(SESSION), "--provision", "--root", str(self.main),
                                              "--spec", self.spec, "--base", "main"))
        self.assertEqual((True, str(self.root), True),
                         (started["ok"], started["workspace"]["path"], started["created"]), started)
        second = self.deliver("feat/second", {})
        self.go_home(second)
        self.record(second, name="task-delivery-p2")
        self.assert_allowed(second)


class OwnerFixture(WORKSPACE.WorkspaceFixture, Cleaning):
    """A provisioned worktree of a specification, before any delivery of it."""

    def variables(self) -> dict[str, str]:
        return dict(os.environ)

    def setUp(self) -> None:
        super().setUp()
        self.start(WORKSPACE.SPEC)

    def start(self, spec: str) -> None:
        self.spec = spec
        self.provision(spec)
        self.root = self.path(spec)


class OwnerRequest(OwnerFixture):
    """The end of a worktree that has no confirmed closure."""

    def test_late_hook_file_keeps_the_source(self) -> None:
        self.leave_files()
        original = delivery_cleanup.Cleanup.move_records
        scope = self.scoped(SCOPES[0])

        def add_record(cleanup, archive):
            write(scope, "late.json", "later")
            original(cleanup, archive)

        with patch.object(delivery_cleanup.Cleanup, "move_records", add_record):
            reply = delivery_cleanup.cleanup(self.main, self.spec, True)
        self.assertFalse(reply["removed"], reply)
        self.assertIn("late.json", " ".join(reply["reasons"]))
        self.assertEqual((scope / "late.json").read_text(), "later")

    def test_a_fresh_lifecycle_can_have_an_empty_history(self) -> None:
        self.assert_removed(OWNER_REQUEST)
        self.start(self.spec)
        self.assertEqual(self.lifecycle().get("prior_deliveries"), [])

    def test_reuse_after_archive_retention_still_records_empty_history(self) -> None:
        self.assert_removed(OWNER_REQUEST)
        directory = self.common / ARCHIVE / digest(self.spec)
        directory.rename(self.common / "retained")
        self.start(self.spec)
        self.assertEqual(self.lifecycle().get("prior_deliveries"), [])

    def test_legacy_reuse_has_no_automatic_permission(self) -> None:
        prior = self.common / ARCHIVE / digest(self.spec) / "20200101T000000Z"
        prior.mkdir(parents=True)
        record = {"identity": {}, "stage": "complete", "receipts": [{"evidence": {}}]}
        with patch.object(delivery_cleanup, "deliveries_of", return_value=[record]):
            check = delivery_cleanup.Cleanup(self.main, self.common, self.spec, self.lifecycle(), False)
            self.assertTrue(check.closure_reasons())

    def test_archive_damage_before_removal_keeps_the_source(self) -> None:
        self.leave_files()
        original = delivery_cleanup.Cleanup.move_records
        name = ".ai/context/finalization/notes/result.json"
        before = (self.root / name).read_bytes()
        hooks = self.hook_records()

        def damage(cleanup, archive):
            original(cleanup, archive)
            (archive / name).write_text("changed")

        with patch.object(delivery_cleanup.Cleanup, "move_records", damage):
            reply = delivery_cleanup.cleanup(self.main, self.spec, True)
        self.assertFalse(reply["removed"], reply)
        self.assertIn(name, " ".join(reply["reasons"]))
        self.assertEqual(before, (self.root / name).read_bytes())
        self.assertEqual(hooks, self.hook_records())

    def test_only_an_explicit_request_ends_a_worktree_without_a_delivery(self) -> None:
        self.leave_files()
        self.assert_kept("closure")
        self.assert_removed(OWNER_REQUEST)

    def test_every_commit_outside_the_base_is_named(self) -> None:
        commits = []
        for branch, number in (("feat/first", 2), (None, 1)):
            if branch:
                git(self.root, "switch", "-q", "-c", branch)
            for _ in range(number):
                git(self.root, "commit", "-q", "--allow-empty", "-m", "Work of the run")
                commits.append(git(self.root, "rev-parse", "HEAD"))
            git(self.root, "switch", "-q", "spec/change")
        before = self.everything()
        reply = self.cleanup(OWNER_REQUEST)
        self.assertEqual((True, False, str(self.root)), (reply["ok"], reply["removed"], reply["path"]), reply)
        for commit in commits:
            self.assertIn(commit, " ".join(reply["reasons"]))
        self.assertEqual(before, self.everything())

    def test_the_request_changes_no_other_condition(self) -> None:
        self.change_lifecycle(created_by_run=False)
        write(self.root, "draft.txt", "own\n")
        self.assert_kept("adopted", "draft.txt", extra=(OWNER_REQUEST,))

    def test_a_delivery_has_to_be_abandoned_first(self) -> None:
        lost = WORKSPACE.LostWorkspaceRecordTests
        with self.open_session(self.delivery(self.root, self.spec)) as process:
            self.begin_draft(process)
        path, = self.records.glob("*.json")
        self.assert_kept("closure", extra=(OWNER_REQUEST,))
        status, replies = self.run_session(lost.recovery(self, self.root, path, self.spec),
                                           lines=lost.abandonment(self, path))
        self.assertEqual((status, replies[-1]["ok"]), (0, True), replies)
        self.assert_kept("closure")
        self.assert_removed(OWNER_REQUEST)

    def test_another_process_with_a_lock_keeps_the_worktree(self) -> None:
        for kind, arguments in {"worktree": self.standalone(self.root),
                                "spec": self.standalone(self.main, "--spec", self.spec)}.items():
            with self.subTest(kind), self.open_session(arguments) as process:
                before = self.everything()
                reply = self.cleanup(OWNER_REQUEST)
                self.assertEqual((False, f"{kind}-busy", process.pid),
                                 (reply["ok"], reply.get("code"), reply.get("holder", {}).get("pid")), reply)
                self.assertEqual(before, self.everything())

    def test_the_archive_of_an_earlier_worktree_proves_nothing_for_a_later_one(self) -> None:
        self.leave_files()
        self.assert_removed(OWNER_REQUEST)
        self.start(self.spec)
        shutil.rmtree(self.root)
        self.assert_kept(str(self.root), extra=(OWNER_REQUEST,))


    def test_a_removal_without_evidence_is_completed_after_a_kill(self) -> None:
        self.with_removal("after", OWNER_REQUEST)
        reply = self.cleanup(OWNER_REQUEST)
        self.assertEqual((True, True), (reply["ok"], reply.get("removed")), reply)
        self.assert_gone()

    def test_an_automatic_stash_that_was_not_applied_keeps_the_worktree(self) -> None:
        write(self.root, "product.txt", "stashed\n")
        stash = git(self.root, "stash", "create")
        git(self.root, "restore", "product.txt")
        git(self.root, "update-ref", "MERGE_AUTOSTASH", stash)
        self.assert_kept(stash, extra=(OWNER_REQUEST,))

    def test_a_record_from_the_future_stops_the_cleanup(self) -> None:
        self.leave_files()
        self.change_lifecycle(created_at="2999-01-01T00:00:00Z")
        before = self.everything()
        self.assert_not_removed("2999-01-01T00:00:00Z", "clock", extra=(OWNER_REQUEST,))
        self.assertEqual(before, self.everything())


class PreparedFixture(OwnerFixture):
    """A repository that a test prepares before it starts the worktree."""

    def setUp(self) -> None:
        WORKSPACE.WorkspaceFixture.setUp(self)


class HeadLog(PreparedFixture):
    """The HEAD log of the worktree in its different places and forms."""

    def detached_commit(self, subject: bytes = b"Detached work") -> str:
        git(self.root, "switch", "-q", "--detach")
        message = self.base / "message"
        message.write_bytes(subject + b"\n")
        git(self.root, "commit", "-q", "--allow-empty", "-F", str(message))
        commit = git(self.root, "rev-parse", "HEAD")
        git(self.root, "switch", "-q", "spec/change")
        return commit

    def test_a_commit_that_only_the_head_log_knows_is_found_everywhere(self) -> None:
        cases: dict[str, tuple[tuple[str, ...], bytes]] = {
            "a relative registration": (("config", "worktree.useRelativePaths", "true"), b"Detached work"),
            "a subject that is not UTF-8": (("config", "i18n.commitEncoding", "ISO-8859-1"), b"caf\xe9"),
            "a table of references": ((), b"Detached work"),
        }
        for label, (preparation, subject) in cases.items():
            with self.subTest(label):
                self.setUp()
                if preparation:
                    git(self.main, *preparation)
                else:
                    # Git versions supporting reftable can still refuse to migrate existing reflogs.
                    previous = self.main.rename(self.base / "file refs")
                    git(self.base, "clone", "-q", "--ref-format=reftable", str(previous), str(self.main))
                    for key in ("remote.origin.url", "core.sshCommand", "ssh.variant", "user.name", "user.email"):
                        git(self.main, "config", key, git(previous, "config", "--get", key))
                    self.assertEqual(git(self.main, "rev-parse", "--show-ref-format"), "reftable")
                self.start(WORKSPACE.SPEC)
                commit = self.detached_commit(subject)
                self.assert_kept(f"`git branch <new name> {commit}`", extra=(OWNER_REQUEST,))
                git(self.main, "branch", "kept", commit)
                self.assert_removed(OWNER_REQUEST)

    def test_a_log_that_cannot_be_read_keeps_the_worktree(self) -> None:
        self.start(WORKSPACE.SPEC)
        log = Path(git(self.root, "rev-parse", "--absolute-git-dir")) / "logs/HEAD"
        log.chmod(0)
        self.assert_kept("HEAD log", extra=(OWNER_REQUEST,))
        log.chmod(0o600)
        self.assert_removed(OWNER_REQUEST)

    def test_a_repository_without_logs_is_no_obstacle(self) -> None:
        git(self.main, "config", "core.logAllRefUpdates", "false")
        self.start(WORKSPACE.SPEC)
        self.assert_removed(OWNER_REQUEST)


class Submodules(PreparedFixture):
    """A base with a submodule, which a new worktree does not initialise."""

    def setUp(self) -> None:
        super().setUp()
        library = self.base / "library"
        library.mkdir()
        git(library, "init", "-q")
        for key, value in (("user.name", "Fixture"), ("user.email", "fixture@example.invalid")):
            git(library, "config", key, value)
        git(library, "commit", "-q", "--allow-empty", "-m", "Library")
        git(self.author, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(library), "library")
        self.live = self.advance({"product.txt": "with a library\n"})
        self.fetch()
        self.start(WORKSPACE.SPEC)

    def test_an_unused_submodule_is_no_obstacle(self) -> None:
        self.assert_removed(OWNER_REQUEST)

    def test_a_file_in_an_unused_submodule_keeps_the_worktree(self) -> None:
        write(self.root, "library/work.txt", "own\n")
        self.assert_kept("library/work.txt", extra=(OWNER_REQUEST,))

    def test_the_repository_of_a_submodule_keeps_the_worktree(self) -> None:
        git(self.root, "-c", "protocol.file.allow=always", "submodule", "update", "-q", "--init")
        self.assert_kept("submodule: library", extra=(OWNER_REQUEST,))
        git(self.root, "submodule", "deinit", "-q", "library")
        self.assert_kept("modules", extra=(OWNER_REQUEST,))


class Filters(PreparedFixture):
    """Tracked files that Git compares only after a filter."""

    def filtered(self, clean: str, smudge: str) -> None:
        self.live = self.advance({".gitattributes": "*.book filter=book\n", "a.book": "code\n"})
        self.fetch()
        git(self.main, "config", "filter.book.clean", clean)
        git(self.main, "config", "filter.book.smudge", smudge)
        git(self.main, "config", "filter.book.required", "true")
        self.start(WORKSPACE.SPEC)

    def test_text_that_a_filter_hides_keeps_the_worktree(self) -> None:
        self.filtered("grep -v ^output", "cat")
        write(self.root, "a.book", "code\noutput of many hours\n")
        git(self.root, "add", "--", "a.book")
        self.assert_kept("a.book", extra=(OWNER_REQUEST,))

    def test_a_file_that_cannot_be_compared_keeps_the_worktree(self) -> None:
        self.filtered("cat", "cat")
        git(self.main, "config", "filter.book.smudge", "false")
        self.assert_kept("a.book", extra=(OWNER_REQUEST,))

    def test_a_filter_that_changes_every_file_is_no_obstacle(self) -> None:
        self.filtered("tr A-Z a-z", "tr a-z A-Z")
        self.assertEqual("CODE\n", (self.root / "a.book").read_text())
        self.assert_removed(OWNER_REQUEST)


class DivergedStart(OwnerFixture):
    """The refusal of a delivery whose worktree differs from its base."""

    def test_restore_commands_cover_only_files_without_a_text_of_their_own(self) -> None:
        """An interrupted move leaves files of both tips. Any other text at these paths belongs to somebody."""
        self.live = self.advance({"product.txt": "third\n", "notes.txt": "third\n", "tool.sh": "third\n",
                                  "added.txt": "third\n", "new.txt": "third\n"})
        self.fetch()
        write(self.root, "product.txt", "third\n")
        write(self.root, "added.txt", "third\n")
        own = {"notes.txt": "own text\n", "new.txt": "own file\n", "tool.sh": "own staged text\n"}
        for name, text in own.items():
            write(self.root, name, text)
        git(self.root, "add", "--", "tool.sh")
        write(self.root, "tool.sh", "third\n")
        reply = self.assert_refused(self.delivery(self.root, self.spec), *own, code="workspace-diverged")
        commands = re.findall(r"`([^`]+)`", reply["error"])
        named = {Path(word).name for command in commands for word in shlex.split(command)}
        self.assertLessEqual({"product.txt", "added.txt"}, named, reply)
        self.assertEqual(set(), named & own.keys(), "a command would discard a text that no tip holds")

    def test_no_restore_command_covers_text_that_a_filter_hides(self) -> None:
        attributes = "*.txt filter=strip\n"
        self.live = self.advance({".gitattributes": attributes, "product.txt": "third\n"})
        self.fetch()
        git(self.main, "config", "filter.strip.clean", "grep -v ^output")
        write(self.root, ".gitattributes", attributes)
        write(self.root, "product.txt", "third\noutput of many hours\n")
        reply = self.assert_refused(self.delivery(self.root, self.spec), "product.txt", code="workspace-diverged")
        commands = " ".join(re.findall(r"`([^`]+)`", reply["error"]))
        self.assertIn(".gitattributes", commands)
        self.assertNotIn("product.txt", commands)


if __name__ == "__main__":
    unittest.main()
