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
        self.git("config", "maintenance.auto", "false")
        self.git("config", "gc.auto", "0")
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

    def test_every_relocated_link_file_belongs_to_the_closure(self) -> None:
        paths = (".ai/README.md", ".ai/tasks/completed/ledger/state.md")
        for path in paths:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text("old link\n")
        self.git("add", "--", *paths)
        self.git("commit", "-qm", "Add link files")
        self.tip = self.git("rev-parse", "HEAD")
        self.old.rename(self.new)
        for path in paths:
            (self.root / path).write_text("new link\n")
        self.report["archive_intent"] = {"current_links": [
            {"path": path, "before_sha256": self.digest("old link\n"), "after_sha256": self.digest("new link\n")}
            for path in paths]}
        delta = closure_delta(self.root, self.tip, self.report)
        self.assertLessEqual(set(paths), {change.path for change in delta})

    def test_a_link_file_needs_the_digests_of_the_archive_receipt(self) -> None:
        guide = self.root / ".ai/README.md"
        guide.write_text("old link\n")
        self.git("add", "--", ".ai/README.md")
        self.git("commit", "-qm", "Add link file")
        self.tip = self.git("rev-parse", "HEAD")
        self.old.rename(self.new)
        guide.write_text("new link\n")
        row = {"path": ".ai/README.md", "before_sha256": self.digest("old link\n"),
               "after_sha256": self.digest("new link\n")}
        refused = {
            "another origin": {"archive_intent": {"current_links": [{**row, "before_sha256": "0" * 64}]}},
            "another result": {"archive_intent": {"current_links": [{**row, "after_sha256": "0" * 64}]}},
            "no receipt": {"archive_intent": {"current_links": []}},
            "a knowledge change": {"knowledge_changes": [row]},
        }
        for label, evidence in refused.items():
            with self.subTest(evidence=label), self.assertRaisesRegex(Blocked, r"\.ai/README\.md"):
                closure_delta(self.root, self.tip, {**self.report, **evidence})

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

    RECORD = ".ai/finalization-records/example.json"

    def archived_with_record(self, content: str = '{"schema_version": 1}\n') -> str:
        """Archive the task and write an untracked record; return its project-relative path."""
        self.old.rename(self.new)
        path = self.root / self.RECORD
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        self.report["finalization_record"] = {"path": self.RECORD, "sha256": self.digest(content)}
        return self.RECORD

    def test_record_path_is_listed_as_an_addition(self) -> None:
        record = self.archived_with_record()
        delta = closure_delta(self.root, self.tip, self.report)
        added, = (change for change in delta if change.path == record)
        self.assertIsNone(added.before)
        self.assertEqual(added.after, ("100644", self.git("hash-object", "--no-filters", "--", record)))
        self.assertEqual({change.path for change in delta}, {
            self.relative(self.old / "state.md"), self.relative(self.new / "state.md"), record,
        })
        self.git("add", "--", *(change.path for change in delta))
        verify_staged(self.root, self.tip, delta)

    def test_record_with_a_different_digest_blocks(self) -> None:
        record = self.archived_with_record()
        (self.root / record).write_text('{"schema_version": 1, "changed": true}\n')
        with self.assertRaisesRegex(Blocked, "finalization record"):
            closure_delta(self.root, self.tip, self.report)

    def test_missing_record_file_blocks(self) -> None:
        record = self.archived_with_record()
        (self.root / record).unlink()
        with self.assertRaisesRegex(Blocked, "finalization record"):
            closure_delta(self.root, self.tip, self.report)

    def test_result_without_the_field_lists_no_record_path(self) -> None:
        record = self.archived_with_record()
        del self.report["finalization_record"]
        delta = closure_delta(self.root, self.tip, self.report)
        self.assertNotIn(record, {change.path for change in delta})

    def test_record_outside_the_record_directory_blocks(self) -> None:
        self.archived_with_record()
        stray = self.root / ".ai/memory/stray-record.json"
        stray.write_text("{}\n")
        self.report["finalization_record"] = {
            "path": self.relative(stray), "sha256": self.digest("{}\n"),
        }
        with self.assertRaisesRegex(Blocked, "finalization record"):
            closure_delta(self.root, self.tip, self.report)

    def test_record_for_a_different_task_name_blocks(self) -> None:
        self.archived_with_record()
        other = self.root / ".ai/finalization-records/other.json"
        other.write_text("{}\n")
        self.report["finalization_record"] = {
            "path": self.relative(other), "sha256": self.digest("{}\n"),
        }
        with self.assertRaisesRegex(Blocked, "finalization record"):
            closure_delta(self.root, self.tip, self.report)

    def test_symlinked_record_blocks(self) -> None:
        record = self.archived_with_record()
        target = self.root / "record-target.json"
        target.write_text('{"schema_version": 1}\n')
        (self.root / record).unlink()
        (self.root / record).symlink_to(target)
        with self.assertRaisesRegex(Blocked, "finalization record"):
            closure_delta(self.root, self.tip, self.report)

    def test_ignored_record_destination_blocks(self) -> None:
        self.archived_with_record()
        (self.root / ".git/info/exclude").write_text(".ai/finalization-records/\n")
        with self.assertRaisesRegex(Blocked, "ignored"):
            closure_delta(self.root, self.tip, self.report)

    def test_foreign_tracked_edit_still_blocks_beside_a_record(self) -> None:
        self.archived_with_record()
        (self.root / "foreign").write_text("foreign change\n")
        with self.assertRaisesRegex(Blocked, "foreign"):
            closure_delta(self.root, self.tip, self.report)

    def test_unrelated_untracked_file_is_not_added_beside_a_record(self) -> None:
        record = self.archived_with_record()
        (self.root / "unrelated.txt").write_text("stray\n")
        delta = closure_delta(self.root, self.tip, self.report)
        self.assertIn(record, {change.path for change in delta})
        self.assertNotIn("unrelated.txt", {change.path for change in delta})

    def commit_record(self, content: str) -> None:
        path = self.root / self.RECORD
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        self.git("add", "--", self.RECORD)
        self.git("commit", "-qm", "Track a record")
        self.tip = self.git("rev-parse", "HEAD")

    def test_record_already_tracked_with_identical_bytes_adds_no_change(self) -> None:
        content = '{"schema_version": 1}\n'
        self.commit_record(content)
        record = self.archived_with_record(content)
        delta = closure_delta(self.root, self.tip, self.report)
        self.assertNotIn(record, {change.path for change in delta})

    def test_record_already_tracked_with_different_bytes_blocks(self) -> None:
        self.commit_record('{"schema_version": 1, "older": true}\n')
        self.archived_with_record()
        with self.assertRaisesRegex(Blocked, "finalization record"):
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
