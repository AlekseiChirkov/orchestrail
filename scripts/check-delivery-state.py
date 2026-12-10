#!/usr/bin/env python3
"""Exercise delivery identity, local ownership, and reviewed-draft evidence."""

from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from delivery_state import Blocked, Lease, bind, child_snapshot, resume, reviewed_draft, verify_child_write


ORIGIN = "https://github.com/example/delivery.git"
SPEC = ".ai/specs/change.md"


class DeliveryStateTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "repo"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        self.spec = self.root / SPEC
        self.spec.parent.mkdir(parents=True)
        self.spec.write_text("# Example\n\n## Goal\nDeliver example.\n\n## Acceptance Criteria\n- Pass.\n")
        (self.root / "source").write_text("source\n")
        self.git("add", "--", SPEC, "source")
        self.git("commit", "-qm", "Add fixture files")
        self.git("remote", "add", "origin", ORIGIN)
        self.git("branch", "dev")
        self.tip = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/dev", self.tip)
        self.git("branch", "--set-upstream-to=origin/dev", "dev")

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True, stderr=subprocess.PIPE
        ).strip()

    def test_bind_defaults_to_dev_and_preserves_physical_identity(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        self.assertEqual(binding.base, "dev")
        self.assertEqual(binding.root, self.root.resolve())
        self.assertEqual(binding.common_dir, self.root.resolve() / ".git")
        self.assertEqual(binding.origin, "example/delivery")
        self.assertEqual(binding.original_blob, self.git("rev-parse", f"HEAD:{SPEC}"))

    def test_existing_project_named_task_blocks_a_new_delivery(self) -> None:
        task = self.root / ".ai/tasks/completed/OPS_47"
        task.mkdir(parents=True)
        for locator in (SPEC, ".ai/specs/completed/change.md"):
            with self.subTest(locator=locator):
                (task / "state.md").write_text(f"spec_path: {locator}\n## Phases\n")
                with self.assertRaisesRegex(Blocked, "task already exists"):
                    bind(self.root, SPEC, "dev", ORIGIN, self.tip)

    def test_delivery_requires_a_unique_recorded_source(self) -> None:
        from delivery_state import active_delivery_task

        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        task = self.root / ".ai/tasks/todo/001-change"
        task.mkdir(parents=True)
        state = task / "state.md"
        state.write_text("spec_path: .ai/specs/other.md\n")
        with self.assertRaisesRegex(Blocked, "one active task"):
            active_delivery_task(binding)
        state.write_text(f"spec_path: {SPEC}\n")
        self.assertEqual(active_delivery_task(binding), task)
        second = self.root / ".ai/tasks/completed/TEAM_5/state.md"
        second.parent.mkdir(parents=True)
        second.write_text(state.read_text())
        with self.assertRaisesRegex(Blocked, "one active task"):
            active_delivery_task(binding)

    def test_unknown_origin_or_upstream_blocks(self) -> None:
        with self.assertRaisesRegex(Blocked, "origin"):
            bind(self.root, SPEC, "dev", "https://github.com/example/other", self.tip)
        with self.assertRaisesRegex(Blocked, "tip"):
            bind(self.root, SPEC, "dev", ORIGIN, "a" * 40)
        with self.assertRaisesRegex(Blocked, "upstream"):
            bind(self.root, SPEC, "main", ORIGIN, self.tip)

    def test_detached_checkout_of_the_target_tip_still_blocks(self) -> None:
        self.git("switch", "--detach", self.tip)
        with self.assertRaisesRegex(Blocked, "checkout is detached"):
            bind(self.root, SPEC, "dev", ORIGIN, self.tip)

    def test_outside_symlink_and_multiphase_block(self) -> None:
        alias = self.spec.with_name("alias.md")
        alias.symlink_to(self.spec)
        with self.assertRaisesRegex(Blocked, "spec"):
            bind(self.root, alias.relative_to(self.root), "dev", ORIGIN, self.tip)
        with self.assertRaisesRegex(Blocked, "spec"):
            bind(self.root, "../change.md", "dev", ORIGIN, self.tip)
        another = self.spec.with_name("phases.md")
        another.write_text(self.spec.read_text() + "\n## Phase 1\n\n## Phase 2\n")
        with self.assertRaisesRegex(Blocked, "phase"):
            bind(self.root, another.relative_to(self.root), "dev", ORIGIN, self.tip)

    def test_dirty_and_hidden_tracked_paths_block(self) -> None:
        (self.root / "source").write_text("different\n")
        with self.assertRaisesRegex(Blocked, "source"):
            bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        self.git("update-index", "--assume-unchanged", "source")
        with self.assertRaisesRegex(Blocked, "source"):
            bind(self.root, SPEC, "dev", ORIGIN, self.tip)

    def test_reviewed_draft_admits_only_matching_unstaged_bytes(self) -> None:
        import hashlib

        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        self.spec.write_text(self.spec.read_text() + "\nMore evidence.\n")
        digest = hashlib.sha256(self.spec.read_bytes()).hexdigest()
        self.assertEqual(reviewed_draft(binding, digest), (SPEC,))
        with self.assertRaisesRegex(Blocked, "digest"):
            reviewed_draft(binding, "0" * 64)
        (self.root / "source").write_text("foreign\n")
        with self.assertRaisesRegex(Blocked, "source"):
            reviewed_draft(binding, digest)
        (self.root / "source").write_text("source\n")
        self.git("add", "--", SPEC)
        with self.assertRaisesRegex(Blocked, "index"):
            reviewed_draft(binding, digest)

    def test_lease_serializes_linked_worktrees(self) -> None:
        linked = self.root.parent / "linked"
        self.git("worktree", "add", "-q", "-b", "fixture-linked", str(linked))
        self.git("branch", "another")
        self.git("update-ref", "refs/remotes/origin/another", self.tip)
        self.git("branch", "--set-upstream-to=origin/another", "another")
        other = self.spec.with_name("other.md").relative_to(self.root)
        (linked / other).write_text(self.spec.read_text())
        left = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        right = bind(linked, other, "another", ORIGIN, self.tip)
        self.assertEqual(left.common_dir, right.common_dir)
        with Lease(left):
            with self.assertRaisesRegex(Blocked, "active"):
                with Lease(right):
                    self.fail("competing lease entered")
        with Lease(right):
            pass

    def test_standalone_writer_and_delivery_exclude_each_other_across_worktrees(self) -> None:
        linked = self.root.parent / 'linked'
        self.git('worktree', 'add', '-q', '-b', 'fixture-linked', str(linked))
        binding = bind(self.root, SPEC, 'dev', ORIGIN, self.tip)
        command = [sys.executable, '-B', str(Path(__file__).with_name('delivery-session.py')),
                   '--standalone', '--root', str(linked)]
        with Lease(binding):
            result = subprocess.run(command, input='', text=True, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 1)
            self.assertTrue(result.stdout, result.stderr)
            self.assertIn('already active', json.loads(result.stdout)['error'])

        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as writer:
            try:
                self.assertEqual(json.loads(writer.stdout.readline()), {'mode': 'standalone', 'ok': True})
                with self.assertRaisesRegex(Blocked, 'already active'):
                    with Lease(binding):
                        self.fail('delivery entered while the standalone writer held the lease')
                writer.stdin.close()
                self.assertEqual(writer.wait(timeout=5), 0)
            finally:
                if writer.poll() is None:
                    writer.kill()
        with Lease(binding) as lease:
            lease.begin('draft', {'spec': SPEC})
        result = subprocess.run(command, input='', text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertIn('unresolved', json.loads(result.stdout)['error'])

    def test_a_different_target_cannot_reopen_the_same_spec(self) -> None:
        first = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        with Lease(first):
            pass
        self.git("branch", "another")
        self.git("update-ref", "refs/remotes/origin/another", self.tip)
        self.git("branch", "--set-upstream-to=origin/another", "another")
        different = bind(self.root, SPEC, "another", ORIGIN, self.tip)
        with self.assertRaisesRegex(Blocked, "different target"):
            with Lease(different):
                self.fail("changing a bound target created another delivery")

    def test_origin_slug_cannot_reopen_a_different_hosted_repository_id(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip, repository_id=12)
        with Lease(binding):
            pass
        with self.assertRaisesRegex(Blocked, "repository ID"):
            resume(self.root, SPEC, "dev", ORIGIN, self.tip, repository_id=35)

    def test_durable_intent_cannot_be_overwritten_on_resume(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        intent = {"operation": "draft", "original": binding.original_digest}
        with Lease(binding) as journal:
            journal.begin("draft", intent)
        with Lease(binding) as journal:
            self.assertEqual(journal.read()["intent"], intent)
            journal.begin("draft", intent)
            with self.assertRaisesRegex(Blocked, "unresolved"):
                journal.begin("draft", {"operation": "another"})
            journal.accept("draft", {"ready_digest": binding.original_digest})
            self.assertEqual(journal.read()["stage"], "development")
            with self.assertRaisesRegex(Blocked, "stage"):
                journal.begin("draft", intent)

    def test_oversized_write_preserves_the_readable_delivery_record(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        with Lease(binding) as journal:
            original = journal.read()
            with self.assertRaisesRegex(Blocked, "record exceeds byte limit"):
                journal.begin("draft", {"report": "x" * (4 * 1024 * 1024)})
            self.assertEqual(journal.read(), original)

    def test_resume_retains_original_binding_with_owned_dirty_draft(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        with Lease(binding) as record:
            record.begin("draft", {"original": binding.original_digest})
        self.spec.write_text(self.spec.read_text() + "\nInterrupted draft.\n")
        restored = resume(self.root, SPEC, "dev", ORIGIN, self.tip)
        self.assertEqual(restored, binding)
        with Lease(restored) as record:
            self.assertEqual(record.read()["stage"], "draft")
        with self.assertRaisesRegex(Blocked, "binding"):
            resume(self.root, ".ai/specs/unknown.md", "dev", ORIGIN, self.tip)

    def test_resumes_from_an_accepted_relocation_alias(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        archived = self.spec.parent / "completed" / self.spec.name
        archived.parent.mkdir()
        with Lease(binding) as record:
            for stage in ("draft", "development", "integration"):
                record.begin(stage, {"operation": stage})
                record.accept(stage, {"verified": stage})
            record.begin("finalization", {"operation": "finalize"})
            self.spec.rename(archived)
            record.accept("finalization", {"verified": "finish"}, current_spec=archived)
        self.assertEqual(resume(self.root, SPEC, "dev", ORIGIN, self.tip), binding)
        self.assertEqual(resume(self.root, archived, "dev", ORIGIN, self.tip), binding)

    def test_unknown_provider_effect_survives_a_closed_lease(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip)
        operation = {"stage": "integration", "action": "merge", "number": 5}
        with Lease(binding) as record:
            for stage in ("draft", "development"):
                record.begin(stage, {"operation": stage})
                record.accept(stage, {"verified": stage})
            record.begin("integration", {"operation": "merge"})
            self.assertTrue(record.provider_pending(operation, True))
        with Lease(binding) as record:
            self.assertTrue(record.provider_pending(operation))
            with self.assertRaisesRegex(Blocked, "unique"):
                record.provider_pending({**operation, "number": 6}, True)
            self.assertFalse(record.provider_pending(operation, False))
            self.assertFalse(record.provider_pending(operation))

    def test_interrupted_child_only_admits_matching_paths_and_index(self) -> None:
        before = child_snapshot(self.root, ["source"])
        (self.root / "source").write_text("accepted child edit\n")
        expected = child_snapshot(self.root, ["source"])
        verify_child_write(self.root, before, expected)
        self.git("add", "--", "source")
        with self.assertRaisesRegex(Blocked, "source"):
            verify_child_write(self.root, before, expected)
        expected_index = child_snapshot(self.root, ["source"])
        self.spec.write_text(self.spec.read_text() + "foreign\n")
        with self.assertRaisesRegex(Blocked, "change.md"):
            verify_child_write(self.root, before, expected_index)


if __name__ == "__main__":
    unittest.main()
