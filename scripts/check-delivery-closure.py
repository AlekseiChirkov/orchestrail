#!/usr/bin/env python3
"""Exercise publication scope for an accepted archive and knowledge delta."""

import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from delivery_closure import closure_delta, verify_staged
from delivery_state import Blocked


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
