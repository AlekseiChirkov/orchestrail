#!/usr/bin/env python3
"""Exercise publication scope for an accepted archive and knowledge delta."""

import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from delivery_closure import accepted_finish, closure_delta, verify_staged
from delivery_state import Blocked
from finalization_archive import identity, journal_path
from finalization_knowledge import index_observations


class ClosureTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.old = self.root / ".ai/tasks/todo/example"
        self.old.mkdir(parents=True)
        self.new = self.root / ".ai/tasks/completed/example"
        self.new.parent.mkdir(parents=True)
        self.knowledge = self.root / ".ai/memory/state.md"
        self.knowledge.parent.mkdir()
        self.knowledge.write_text("before\n")
        self.state = "## Phases\n- validation: complete\n- finalization: complete\n"
        (self.old / "state.md").write_text(self.state)
        (self.root / "foreign").write_text("original\n")
        self.git("init", "-q", "-b", "dev")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        self.git("add", "--", self.relative(self.old / "state.md"), self.relative(self.knowledge), "foreign")
        self.git("commit", "-qm", "Add fixture files")
        self.tip = self.git("rev-parse", "HEAD")
        self.report = {
            "command": "finish", "status": "complete", "complete": True,
            "resolution": {"task_path": str(self.new), "original_task_path": str(self.old)},
            "manifest": {"task_files": {"state.md": self.digest(self.state)}},
            "knowledge_changes": [],
        }

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    @staticmethod
    def digest(value: str) -> str:
        return hashlib.sha256(value.encode()).hexdigest()

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True, stderr=subprocess.PIPE,
        ).strip()

    def test_archive_move_and_knowledge_delta(self) -> None:
        self.old.rename(self.new)
        self.knowledge.write_text("after\n")
        self.report["knowledge_changes"] = [{
            "path": self.relative(self.knowledge),
            "before_sha256": self.digest("before\n"),
            "after_sha256": self.digest("after\n"),
        }]
        delta = closure_delta(self.root, self.tip, self.report)
        self.assertEqual({change.path for change in delta}, {
            self.relative(self.old / "state.md"), self.relative(self.new / "state.md"),
            self.relative(self.knowledge),
        })
        self.git("add", "--", *(change.path for change in delta))
        verify_staged(self.root, self.tip, delta)

    def complete_after_owner_update(self, reconciled: str, relocated: str | None = None) -> dict:
        owner_content = "owner update\n"
        self.knowledge.write_text(owner_content)
        path = self.relative(self.knowledge)
        self.git("add", "--", path)
        self.git("commit", "-qm", "Integrate an owner update")
        self.tip = self.git("rev-parse", "HEAD")
        self.old.rename(self.new)
        self.knowledge.write_text(relocated if relocated is not None else reconciled)
        spec = self.root / ".ai/specs/example.md"
        stable = identity(self.root, self.old)
        journal = journal_path(self.root, stable)
        journal.parent.mkdir(parents=True)
        self.report["resolution"]["spec_path"] = str(spec)
        self.report["knowledge_changes"] = [{
            "path": path,
            "before_sha256": self.digest("before\n"),
            "after_sha256": self.digest(reconciled),
        }]
        document = {
            "schema_version": 1, "id": stable, "project_root": str(self.root),
            "task_original": str(self.old), "task_current": str(self.new),
            "spec_original": str(spec), "spec_current": str(spec),
            "snapshot_path": str(journal.parent / "snapshot"),
            "authorization": {"invocation": "phase-finalize", "task_path": str(self.old), "cleanup": True},
            "complete": True, "actions": [], "manifest": self.report["manifest"],
            "repositories": [{"path": str(self.root), "integration": {"tip": self.tip}}],
            "knowledge_files": [{"path": path, "kind": "current-record", "before_sha256": self.digest("before\n")}],
            "knowledge_changes": self.report["knowledge_changes"],
        }
        document["knowledge_indexes"] = index_observations(document, lambda _, *args: self.git(*args))
        if relocated is not None:
            document["archive_intent"] = {"current_links": [{
                "path": path,
                "before_sha256": self.digest(reconciled),
                "after_sha256": self.digest(relocated),
            }]}
        journal.write_text(json.dumps(document))
        self.report.update(journal_path=str(journal), revision=hashlib.sha256(journal.read_bytes()).hexdigest())
        return accepted_finish(self.root, self.report)

    def test_already_integrated_owner_update_is_excluded(self) -> None:
        accepted = self.complete_after_owner_update("owner update\n")
        delta = closure_delta(self.root, self.tip, accepted)
        self.assertNotIn(self.relative(self.knowledge), {change.path for change in delta})

    def test_closure_edit_and_relocation_use_verified_baseline(self) -> None:
        accepted = self.complete_after_owner_update("task closed\n", "task archived\n")
        delta = closure_delta(self.root, self.tip, accepted)
        knowledge, = (change for change in delta if change.path == self.relative(self.knowledge))
        self.assertEqual(knowledge.before, ("100644", self.git("rev-parse", "HEAD:" + knowledge.path)))
        self.assertEqual(knowledge.after, ("100644", self.git("hash-object", "--", knowledge.path)))

    def test_verified_knowledge_baseline_rejects_further_change(self) -> None:
        accepted = self.complete_after_owner_update("task closed\n")
        self.knowledge.write_text("new owner update\n")
        self.git("add", "--", self.relative(self.knowledge))
        self.git("commit", "-qm", "Advance the affected record again")
        self.knowledge.write_text("task closed\n")
        with self.assertRaisesRegex(Blocked, "knowledge baseline differs"):
            closure_delta(self.root, self.git("rev-parse", "HEAD"), accepted)

    def test_verified_knowledge_baseline_rejects_unaccepted_live_bytes(self) -> None:
        accepted = self.complete_after_owner_update("task closed\n")
        self.knowledge.write_text("unaccepted bytes\n")
        with self.assertRaisesRegex(Blocked, "knowledge delta differs"):
            closure_delta(self.root, self.tip, accepted)

    def test_foreign_tracked_edit_blocks(self) -> None:
        self.old.rename(self.new)
        (self.root / "foreign").write_text("foreign change\n")
        with self.assertRaisesRegex(Blocked, "foreign"):
            closure_delta(self.root, self.tip, self.report)

    def test_noop_for_untracked_archive(self) -> None:
        self.git("rm", "--cached", "-q", "--", self.relative(self.old / "state.md"))
        self.git("commit", "-qm", "Keep task state local")
        self.tip = self.git("rev-parse", "HEAD")
        self.old.rename(self.new)
        self.assertEqual(closure_delta(self.root, self.tip, self.report), ())

    def test_incomplete_marker_blocks(self) -> None:
        self.old.rename(self.new)
        (self.new / "state.md").write_text("## Phases\n- finalization: in-progress\n")
        with self.assertRaisesRegex(Blocked, "marker"):
            closure_delta(self.root, self.tip, self.report)

    def test_mismatched_staged_bytes_block(self) -> None:
        self.old.rename(self.new)
        delta = closure_delta(self.root, self.tip, self.report)
        (self.new / "state.md").write_text(self.state + "\nChanged\n")
        self.git("add", "--", *(change.path for change in delta))
        with self.assertRaisesRegex(Blocked, "staged"):
            verify_staged(self.root, self.tip, delta)


if __name__ == "__main__":
    unittest.main()
