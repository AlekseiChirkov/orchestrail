#!/usr/bin/env python3
"""Exercise delivery identity, local ownership, and reviewed-draft evidence."""

from pathlib import Path
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
import unittest
from unittest import mock

from delivery_state import Blocked, Lease, bind, child_snapshot, resume, reviewed_draft, verify_child_write


ORIGIN = "https://github.com/example/delivery.git"
SPEC = ".ai/specs/change.md"
OTHER = ".ai/specs/other.md"

LOCKS_SPEC = importlib.util.spec_from_file_location(
    "lock_fixture", Path(__file__).with_name("check-delivery-locks.py"),
)
assert LOCKS_SPEC is not None and LOCKS_SPEC.loader is not None
LOCKS = importlib.util.module_from_spec(LOCKS_SPEC)
LOCKS_SPEC.loader.exec_module(LOCKS)


class DeliveryStateTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "repo"
        self.root.mkdir()
        self.enterContext(mock.patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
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
        same = bind(linked, SPEC, "dev", ORIGIN, self.tip)
        right = bind(linked, other, "another", ORIGIN, self.tip)
        self.assertEqual(left.common_dir, right.common_dir)
        with Lease(left):
            with self.assertRaisesRegex(Blocked, "active"):
                with Lease(same):
                    self.fail("competing lease entered")
            with Lease(right):
                pass

    def test_standalone_writer_and_delivery_exclude_each_other_across_worktrees(self) -> None:
        linked = self.root.parent / 'linked'
        self.git('worktree', 'add', '-q', '-b', 'fixture-linked', str(linked))
        binding = bind(self.root, SPEC, 'dev', ORIGIN, self.tip)
        command = [sys.executable, '-B', str(Path(__file__).with_name('delivery-session.py')),
                   '--standalone', '--root', str(linked), '--spec', SPEC]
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


class UnresolvedDeliveryDiscoveryTests(unittest.TestCase):
    """Blocker discovery over legacy and malformed records in a disposable repository."""

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "repo"
        self.root.mkdir()
        self.enterContext(mock.patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        self.spec = self.root / SPEC
        self.spec.parent.mkdir(parents=True)
        self.spec.write_text("# Example\n\n## Goal\nDeliver example.\n\n## Acceptance Criteria\n- Pass.\n")
        self.git("add", "--", SPEC)
        self.git("commit", "-qm", "Add fixture files")
        self.git("remote", "add", "origin", ORIGIN)
        self.git("branch", "dev")
        self.tip = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/dev", self.tip)
        self.git("branch", "--set-upstream-to=origin/dev", "dev")
        self.directory = self.root / ".git" / "orchestrail-delivery"
        self.script = Path(__file__).with_name("delivery-session.py")

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True, stderr=subprocess.PIPE
        ).strip()

    @staticmethod
    def key(identity: dict) -> str:
        data = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(data).hexdigest()

    def identity(self, spec: str, base: str = "dev") -> dict:
        return {"origin": "example/delivery", "repository_id": 12, "spec": spec, "base": base}

    def put(self, identity: dict, **changes: object) -> Path:
        """Write a legacy-shaped record (no fields beyond the original schema)."""
        self.directory.mkdir(mode=0o700, exist_ok=True)
        record = {
            "schema_version": 1, "identity": identity, "root": str(self.root),
            "starting_tip": self.tip, "original_digest": "d" * 64, "original_blob": None,
            "stage": "development", "intent": None, "receipts": [], "pending_provider_effects": {},
        }
        record.update(changes)
        path = self.directory / f"{self.key(identity)}.json"
        path.write_text(json.dumps(record, sort_keys=True) + "\n")
        path.chmod(0o600)
        return path

    def snapshot(self) -> dict:
        return {path.name: (path.read_bytes() if path.is_file() and not path.is_symlink() else None)
                for path in sorted(self.directory.iterdir()) if path.name != "lock"} if self.directory.exists() else {}

    def listing(self) -> list:
        from delivery_state import unresolved_deliveries

        return unresolved_deliveries(self.root / ".git")

    def test_absent_or_clean_directory_lists_nothing_and_writes_nothing(self) -> None:
        self.assertEqual(self.listing(), [])
        self.assertFalse(self.directory.exists())
        self.put(self.identity(".ai/specs/clean.md"), stage="complete")
        self.put(self.identity(".ai/specs/idle.md"))
        before = self.snapshot()
        self.assertEqual(self.listing(), [])
        self.assertEqual(self.snapshot(), before)

    def test_legacy_intent_record_is_reported_with_identity_target_stage_and_intent(self) -> None:
        path = self.put(self.identity(".ai/specs/one.md", "release"), stage="integration",
                        intent={"operation": "merge", "number": 7})
        before = self.snapshot()
        entries = self.listing()
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["identity"], self.identity(".ai/specs/one.md", "release"))
        self.assertEqual(entry["stage"], "integration")
        self.assertEqual(entry["intent"]["operation"], "merge")
        self.assertEqual(entry["pending_provider_effects"], [])
        self.assertEqual(entry["digest"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(entry["record"], path.name)

    def test_legacy_pending_effects_only_record_is_reported_with_effect_keys(self) -> None:
        effects = {"b" * 64: {"stage": "integration", "action": "merge", "number": 5}}
        self.put(self.identity(".ai/specs/effects.md"), stage="integration", pending_provider_effects=effects)
        entries = self.listing()
        self.assertEqual(len(entries), 1)
        self.assertIsNone(entries[0]["intent"])
        self.assertEqual(entries[0]["pending_provider_effects"], ["b" * 64])
        self.assertEqual(entries[0]["stage"], "integration")

    def test_every_blocker_is_reported_in_a_stable_order(self) -> None:
        self.put(self.identity(".ai/specs/zeta.md"), intent={"operation": "draft"})
        self.put(self.identity(".ai/specs/alpha.md"), stage="integration",
                 pending_provider_effects={"c" * 64: {"stage": "integration"}})
        self.put(self.identity(".ai/specs/clean.md"))
        specs = [entry["identity"]["spec"] for entry in self.listing()]
        self.assertEqual(specs, [".ai/specs/alpha.md", ".ai/specs/zeta.md"])
        self.assertEqual([entry["identity"]["spec"] for entry in self.listing()], specs)

    def test_report_carries_no_unrelated_intent_fields(self) -> None:
        self.put(self.identity(".ai/specs/secret.md"),
                 intent={"operation": "draft", "token": "credential-value"})
        self.assertNotIn("credential-value", json.dumps(self.listing()))

    def test_record_for_another_checkout_root_is_still_a_blocker(self) -> None:
        self.put(self.identity(".ai/specs/moved.md"), root="/somewhere/else", intent={"operation": "draft"})
        self.assertEqual([entry["identity"]["spec"] for entry in self.listing()], [".ai/specs/moved.md"])

    def test_malformed_record_refuses_naming_the_file_without_writing(self) -> None:
        self.put(self.identity(".ai/specs/fine.md"), intent={"operation": "draft"})
        broken = self.directory / ("e" * 64 + ".json")
        broken.write_text("{not json")
        broken.chmod(0o600)
        before = self.snapshot()
        with self.assertRaisesRegex(Blocked, broken.name):
            self.listing()
        self.assertEqual(self.snapshot(), before)

    def test_identity_that_differs_from_the_record_key_refuses_naming_the_file(self) -> None:
        path = self.put(self.identity(".ai/specs/one.md"), intent={"operation": "draft"})
        renamed = path.with_name("f" * 64 + ".json")
        path.rename(renamed)
        before = self.snapshot()
        with self.assertRaisesRegex(Blocked, f"identity.*{renamed.name}|{renamed.name}.*identity"):
            self.listing()
        self.assertEqual(self.snapshot(), before)

    def test_each_unsafe_record_file_kind_is_refused(self) -> None:
        import os

        self.put(self.identity(".ai/specs/target.md"), intent={"operation": "draft"})
        makers = {
            "symlink": lambda path: path.symlink_to(self.directory / "missing-target"),
            "directory": lambda path: path.mkdir(),
            "fifo": lambda path: os.mkfifo(path),
            "oversized": lambda path: path.write_bytes(b" " * (4 * 1024 * 1024 + 1)),
        }
        for label, make in makers.items():
            path = self.directory / ("a" * 63 + str(len(label) % 10) + ".json")
            with self.subTest(label=label):
                make(path)
                try:
                    with self.assertRaisesRegex(Blocked, path.name):
                        self.listing()
                finally:
                    if path.is_dir() and not path.is_symlink():
                        path.rmdir()
                    else:
                        path.unlink()

    def test_unreadable_record_refuses_naming_the_file(self) -> None:
        import os

        if os.geteuid() == 0:
            self.skipTest("permissions do not restrict the superuser")
        path = self.put(self.identity(".ai/specs/locked.md"), intent={"operation": "draft"})
        path.chmod(0)
        self.addCleanup(path.chmod, 0o600)
        with self.assertRaisesRegex(Blocked, path.name):
            self.listing()

    def test_lease_exclusion_errors_keep_their_prefix_and_name_the_first_blocker(self) -> None:
        self.put(self.identity(".ai/specs/zeta.md"), intent={"operation": "draft"})
        self.put(self.identity(".ai/specs/alpha.md"), intent={"operation": "draft"})
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip, repository_id=12)
        before = self.snapshot()
        with self.assertRaisesRegex(Blocked, r"^another delivery has an unresolved operation.*\.ai/specs/alpha\.md") as raised:
            with Lease(binding):
                self.fail("a blocked delivery entered")
        self.assertNotIn("zeta.md", str(raised.exception))
        self.assertEqual(self.snapshot(), before)
        from delivery_state import WriterLease

        with self.assertRaisesRegex(
            Blocked, r"^delivery has an unresolved operation in the Git common directory.*\.ai/specs/alpha\.md",
        ):
            with WriterLease(binding.common_dir) as writer:
                writer.require_resolved()

    def request(self, *arguments: str, lines: tuple[dict, ...]) -> subprocess.CompletedProcess:
        payload = "".join(json.dumps(line) + "\n" for line in lines)
        return subprocess.run([sys.executable, "-B", str(self.script), *arguments],
                              input=payload, text=True, capture_output=True, timeout=10)

    def test_inspect_session_lists_blockers_before_binding_without_a_write(self) -> None:
        self.put(self.identity(".ai/specs/one.md"), intent={"operation": "draft"})
        before = self.snapshot()
        result = self.request("--root", str(self.root), "--inspect", lines=({"action": "blockers"},))
        self.assertEqual(result.returncode, 0, result.stderr)
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(replies[0], {"mode": "inspect", "ok": True})
        self.assertTrue(replies[1]["ok"])
        self.assertEqual([row["identity"]["spec"] for row in replies[1]["result"]], [".ai/specs/one.md"])
        self.assertEqual(self.snapshot(), before)

    def test_inspect_session_works_while_another_writer_holds_the_lease_and_is_read_only(self) -> None:
        binding = bind(self.root, SPEC, "dev", ORIGIN, self.tip, repository_id=12)
        with Lease(binding):
            result = self.request("--root", str(self.root), "--inspect", lines=(
                {"action": "blockers"}, {"action": "begin-draft"}))
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(replies[1], {"ok": True, "result": []})
        self.assertFalse(replies[2]["ok"])

    def test_inspect_session_reports_a_malformed_record_as_a_refusal(self) -> None:
        self.directory.mkdir(mode=0o700)
        (self.directory / ("e" * 64 + ".json")).write_text("{not json")
        result = self.request("--root", str(self.root), "--inspect", lines=({"action": "blockers"},))
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertFalse(replies[1]["ok"])
        self.assertIn("e" * 64 + ".json", replies[1]["error"])

    def test_bound_session_returns_an_empty_listing_and_a_blocked_start_names_the_blocker(self) -> None:
        arguments = ("--root", str(self.root), "--spec", SPEC, "--origin", ORIGIN,
                     "--target-tip", self.tip, "--repository-id", "12")
        result = self.request(*arguments, lines=({"action": "blockers"},))
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(replies[1], {"ok": True, "result": []})
        self.put(self.identity(".ai/specs/other.md"), stage="integration", intent={"operation": "merge"})
        before = self.snapshot()
        result = self.request(*arguments, lines=({"action": "blockers"},))
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stdout)["error"]
        self.assertIn("another delivery has an unresolved operation", error)
        self.assertIn(".ai/specs/other.md", error)
        self.assertEqual(self.snapshot(), before)

    def test_standalone_writer_refusal_names_the_blocker(self) -> None:
        self.put(self.identity(".ai/specs/other.md"), intent={"operation": "draft"})
        result = self.request("--standalone", "--root", str(self.root), lines=())
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stdout)["error"]
        self.assertIn("unresolved operation", error)
        self.assertIn(".ai/specs/other.md", error)


class AbandonmentDispositionTests(unittest.TestCase):
    """The terminal abandonment disposition on disposable repositories."""

    REASON = "the recorded branch and its evidence are gone"
    TIMESTAMP = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z"

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "repo"
        self.root.mkdir()
        self.enterContext(mock.patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        self.spec = self.root / SPEC
        self.spec.parent.mkdir(parents=True)
        self.spec.write_text("# Example\n\n## Goal\nDeliver example.\n\n## Acceptance Criteria\n- Pass.\n")
        self.spec.with_name("other.md").write_text(self.spec.read_text())
        self.git("add", "--", SPEC, OTHER)
        self.git("commit", "-qm", "Add fixture files")
        self.git("remote", "add", "origin", ORIGIN)
        self.git("branch", "dev")
        self.tip = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/dev", self.tip)
        self.git("branch", "--set-upstream-to=origin/dev", "dev")
        self.directory = self.root / ".git" / "orchestrail-delivery"

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True, stderr=subprocess.PIPE
        ).strip()

    @staticmethod
    def key(identity: dict) -> str:
        data = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(data).hexdigest()

    def identity(self, spec: str = SPEC, base: str = "dev") -> dict:
        return {"origin": "example/delivery", "repository_id": 12, "spec": spec, "base": base}

    def put(self, identity: dict, **changes: object) -> Path:
        """Write a legacy-shaped record (no fields beyond the original schema)."""
        self.directory.mkdir(mode=0o700, exist_ok=True)
        record = {
            "schema_version": 1, "identity": identity, "root": str(self.root),
            "starting_tip": self.tip, "original_digest": "d" * 64, "original_blob": None,
            "stage": "finalization", "intent": {"operation": "finalize"}, "receipts": [],
            "pending_provider_effects": {},
        }
        record.update(changes)
        path = self.directory / f"{self.key(identity)}.json"
        path.write_text(json.dumps(record, sort_keys=True) + "\n")
        path.chmod(0o600)
        return path

    def binding(self, **changes: object):
        return bind(self.root, SPEC, "dev", ORIGIN, self.tip, repository_id=12, **changes)

    def snapshot(self) -> dict:
        return {path.name: (path.read_bytes() if path.is_file() and not path.is_symlink() else None)
                for path in sorted(self.directory.iterdir()) if path.name != "lock"} if self.directory.exists() else {}

    @staticmethod
    def expected_digest(record: dict) -> str:
        body = {name: value for name, value in record.items() if name != "abandonment"}
        data = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        return hashlib.sha256(data).hexdigest()

    def confirmation(self, record: dict, reason: str | None = None, **changes: object) -> dict:
        value = {"action": "abandon", "record_digest": self.expected_digest(record),
                 "reason": self.REASON if reason is None else reason}
        value.update(changes)
        return value

    def abandoned(self, **evidence: object) -> tuple[Path, dict]:
        """Abandon the legacy record durably and return the file and the disposition."""
        path = self.put(self.identity())
        with Lease(self.binding()) as lease:
            record = lease.read()
            disposition = lease.abandon(self.REASON, self.confirmation(record), **evidence)
        return path, disposition

    def test_record_digest_covers_the_canonical_bytes_without_the_disposition(self) -> None:
        from delivery_state import record_digest

        record = {"schema_version": 1, "stage": "draft", "intent": None, "receipts": [],
                  "identity": self.identity()}
        self.assertEqual(record_digest(record), self.expected_digest(record))
        self.assertEqual(record_digest({**record, "abandonment": {"anything": 1}}), self.expected_digest(record))
        self.assertNotEqual(record_digest({**record, "stage": "closure"}), record_digest(record))

    def test_confirmed_abandonment_persists_an_auditable_disposition_and_never_completes(self) -> None:
        path = self.put(self.identity(), receipts=[{"stage": "draft"}], custom_field="kept")
        original = json.loads(path.read_text())
        with Lease(self.binding()) as lease:
            record = lease.read()
            disposition = lease.abandon(self.REASON, self.confirmation(record))
        stored = json.loads(path.read_text())
        self.assertEqual(stored["abandonment"], disposition)
        self.assertEqual({name: value for name, value in stored.items() if name != "abandonment"}, original)
        self.assertEqual(stored["stage"], "finalization")
        self.assertNotEqual(stored["stage"], "complete")
        self.assertEqual(disposition["schema_version"], 1)
        self.assertEqual(disposition["identity"], self.identity())
        self.assertEqual(disposition["record_digest"], self.expected_digest(original))
        self.assertEqual(disposition["reason"], self.REASON)
        self.assertRegex(disposition["abandoned_at"], f"^{self.TIMESTAMP}$")
        self.assertEqual(disposition["confirmation"], self.confirmation(original))
        self.assertEqual(disposition["evidence"], {"references": [], "gaps": []})
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_non_provider_evidence_gaps_and_references_are_recorded(self) -> None:
        evidence = {"references": ["receipt:integration-1"], "gaps": ["merge evidence unavailable"]}
        path, disposition = self.abandoned(evidence=evidence)
        self.assertEqual(disposition["evidence"], evidence)
        self.assertEqual(json.loads(path.read_text())["abandonment"]["evidence"], evidence)

    def test_malformed_evidence_changes_nothing(self) -> None:
        path = self.put(self.identity())
        before = self.snapshot()
        bad = ({"references": "one", "gaps": []}, {"references": [], "gaps": [""]},
               {"references": [], "gaps": [3]}, {"references": []}, "gaps", {"extra": [], "references": [], "gaps": []})
        for evidence in bad:
            with self.subTest(evidence=evidence), Lease(self.binding()) as lease:
                with self.assertRaisesRegex(Blocked, "evidence"):
                    lease.abandon(self.REASON, self.confirmation(lease.read()), evidence=evidence)
                self.assertEqual(self.snapshot(), before)
        self.assertNotIn("abandonment", json.loads(path.read_text()))

    def test_unusable_reason_or_confirmation_changes_nothing(self) -> None:
        self.put(self.identity())
        before = self.snapshot()
        with Lease(self.binding()) as lease:
            record = lease.read()
            good = self.confirmation(record)
            cases = {
                "empty reason": ("", self.confirmation(record, "")),
                "whitespace reason": ("   \n", self.confirmation(record, "   \n")),
                "non-string reason": (None, self.confirmation(record, None)),
                "oversized reason": ("x" * 5000, self.confirmation(record, "x" * 5000)),
                "cancellation": (self.REASON, None),
                "empty confirmation": (self.REASON, {}),
                "declined": (self.REASON, {**good, "action": "cancel"}),
                "wrong digest": (self.REASON, {**good, "record_digest": "0" * 64}),
                "digest of another record": (
                    self.REASON, {**good, "record_digest": self.expected_digest({**record, "stage": "closure"})}),
                "other reason": (self.REASON, {**good, "reason": "a different reason"}),
                "missing digest": (self.REASON, {"action": "abandon", "reason": self.REASON}),
                "extra field": (self.REASON, {**good, "approved": True}),
            }
            for label, (reason, confirmation) in cases.items():
                with self.subTest(label=label):
                    with self.assertRaises(Blocked):
                        lease.abandon(reason, confirmation)
                    self.assertEqual(self.snapshot(), before)
                    self.assertNotIn("abandonment", lease.read())

    def test_pending_provider_effects_refuse_abandonment(self) -> None:
        effects = {"b" * 64: {"stage": "integration", "action": "merge", "number": 5}}
        self.put(self.identity(), stage="integration", pending_provider_effects=effects)
        before = self.snapshot()
        with Lease(self.binding()) as lease:
            with self.assertRaisesRegex(Blocked, "provider effect"):
                lease.abandon(self.REASON, self.confirmation(lease.read()))
        self.assertEqual(self.snapshot(), before)

    def test_only_an_active_lease_can_abandon_and_a_concurrent_holder_is_refused(self) -> None:
        self.put(self.identity())
        before = self.snapshot()
        idle = Lease(self.binding())
        with self.assertRaisesRegex(Blocked, "lease"):
            idle.abandon(self.REASON, {"action": "abandon", "record_digest": "0" * 64, "reason": self.REASON})
        with Lease(self.binding()):
            with self.assertRaisesRegex(Blocked, "active"):
                with Lease(self.binding()):
                    self.fail("a second holder entered")
        self.assertEqual(self.snapshot(), before)

    def test_replay_after_durability_returns_the_same_disposition_without_a_write(self) -> None:
        path, disposition = self.abandoned()
        durable = path.read_bytes()
        with Lease(self.binding(), allow_abandoned=True) as lease:
            record = lease.read()
            with mock.patch("delivery_state.os.replace", side_effect=AssertionError("replay wrote")):
                again = lease.abandon(self.REASON, self.confirmation(record))
        self.assertEqual(again, disposition)
        self.assertEqual(path.read_bytes(), durable)
        with Lease(self.binding(), allow_abandoned=True) as lease:
            with mock.patch("delivery_state.os.replace", side_effect=AssertionError("conflict wrote")):
                with self.assertRaisesRegex(Blocked, "abandon"):
                    lease.abandon("another reason", self.confirmation(record, "another reason"))
        self.assertEqual(path.read_bytes(), durable)

    def test_crash_before_the_replace_leaves_the_record_and_requires_a_fresh_confirmation(self) -> None:
        path = self.put(self.identity())
        before = self.snapshot()
        with Lease(self.binding()) as lease:
            confirmation = self.confirmation(lease.read())
            with mock.patch("delivery_state.os.replace", side_effect=OSError("interrupted")):
                with self.assertRaises(OSError):
                    lease.abandon(self.REASON, confirmation)
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(sorted(entry.name for entry in self.directory.iterdir()), sorted([path.name, "lock"]))
            self.assertNotIn("abandonment", lease.read())
            with self.assertRaises(Blocked):
                lease.abandon(self.REASON, None)
            self.assertEqual(self.snapshot(), before)
        with Lease(self.binding()) as lease:
            self.assertNotIn("abandonment", lease.read())
            disposition = lease.abandon(self.REASON, self.confirmation(lease.read()))
        self.assertEqual(json.loads(path.read_text())["abandonment"], disposition)

    def test_abandoned_records_no_longer_exclude_other_deliveries(self) -> None:
        path, _ = self.abandoned()
        durable = path.read_bytes()
        from delivery_state import WriterLease, unresolved_deliveries

        self.assertEqual(unresolved_deliveries(self.root / ".git"), [])
        with WriterLease(self.root / ".git") as writer:
            writer.require_resolved()
        with Lease(bind(self.root, OTHER, "dev", ORIGIN, self.tip, repository_id=12)) as lease:
            lease.begin("draft", {"operation": "draft"})
        self.assertEqual(path.read_bytes(), durable)

    def test_an_abandoned_record_is_never_resumed_reused_or_overwritten(self) -> None:
        path, _ = self.abandoned()
        durable = path.read_bytes()
        with self.assertRaisesRegex(Blocked, "abandoned"):
            with Lease(self.binding()):
                self.fail("an abandoned delivery was entered again")
        with self.assertRaisesRegex(Blocked, "abandoned"):
            resume(self.root, SPEC, "dev", ORIGIN, self.tip, repository_id=12)
        self.assertEqual(path.read_bytes(), durable)

    def test_a_later_run_needs_a_distinct_run_identity(self) -> None:
        path, _ = self.abandoned()
        durable = path.read_bytes()
        self.assertEqual(set(self.binding().identity), {"origin", "repository_id", "spec", "base"})
        later = self.binding(run="second-attempt")
        self.assertEqual(later.identity["run"], "second-attempt")
        self.assertNotEqual(later.key, self.binding().key)
        for invalid in ("", "has space", "../x", "x" * 65, 7):
            with self.subTest(run=invalid), self.assertRaisesRegex(Blocked, "run"):
                self.binding(run=invalid)
        with Lease(later) as lease:
            self.assertIsNone(lease.read()["intent"])
            self.assertNotIn("abandonment", lease.read())
            lease.begin("draft", {"operation": "draft"})
        self.assertEqual(path.read_bytes(), durable)
        self.assertTrue((self.directory / f"{later.key}.json").is_file())

    def test_legacy_records_stay_readable_and_a_tampered_disposition_is_rejected(self) -> None:
        from delivery_state import load_record

        legacy = self.put(self.identity(OTHER), stage="development", intent=None)
        self.assertNotIn("abandonment", load_record(legacy))
        path, _ = self.abandoned()
        legacy.unlink()
        good = json.loads(path.read_text())
        self.assertEqual(load_record(path)["abandonment"], good["abandonment"])
        tampered = {
            "digest": lambda value: value["abandonment"].update(record_digest="0" * 64),
            "empty reason": lambda value: value["abandonment"].update(reason=""),
            "whitespace reason": lambda value: value["abandonment"].update(reason="  "),
            "reason differs from confirmation": lambda value: value["abandonment"].update(reason="other"),
            "timestamp": lambda value: value["abandonment"].update(abandoned_at="yesterday"),
            "timestamp without zone": lambda value: value["abandonment"].update(abandoned_at="2026-12-19T10:00:00"),
            "version": lambda value: value["abandonment"].update(schema_version=2),
            "identity": lambda value: value["abandonment"].update(identity={**self.identity(), "spec": "x"}),
            "confirmation": lambda value: value["abandonment"].pop("confirmation"),
            "evidence": lambda value: value["abandonment"].update(evidence={"gaps": "x", "references": []}),
            "not an object": lambda value: value.update(abandonment="yes"),
            "record changed afterwards": lambda value: value.update(stage="closure"),
        }
        for label, change in tampered.items():
            with self.subTest(label=label):
                value = json.loads(json.dumps(good))
                change(value)
                path.write_text(json.dumps(value, sort_keys=True) + "\n")
                with self.assertRaisesRegex(Blocked, path.name):
                    load_record(path)
        path.write_text(json.dumps(good, sort_keys=True) + "\n")
        self.assertEqual(load_record(path), good)


class RecoveryLeaseTests(unittest.TestCase):
    """Recovery binds the exact persisted identity under the one exclusive writer lease."""

    setUp = AbandonmentDispositionTests.setUp
    git = AbandonmentDispositionTests.git
    key = staticmethod(AbandonmentDispositionTests.key)
    identity = AbandonmentDispositionTests.identity
    put = AbandonmentDispositionTests.put
    snapshot = AbandonmentDispositionTests.snapshot
    expected_digest = staticmethod(AbandonmentDispositionTests.expected_digest)

    def recover(self, identity: dict | None = None, **changes: object):
        from delivery_state import recover

        identity = self.identity() if identity is None else identity
        arguments = {"base": identity["base"], "origin": ORIGIN, "repository_id": identity["repository_id"]}
        arguments.update(changes)
        return recover(self.root, self.key(identity), **arguments)

    def test_recovery_binds_the_exact_persisted_identity_and_keeps_the_request_separate(self) -> None:
        identity = {**self.identity(), "run": "first-attempt"}
        path = self.put(identity)
        durable = path.read_bytes()
        requested = {"spec": OTHER, "base": "main"}
        recovery = self.recover(identity, requested=requested)
        self.assertEqual(recovery.binding.identity, identity)
        self.assertEqual(recovery.binding.key, self.key(identity))
        self.assertEqual(recovery.binding.spec, SPEC)
        self.assertEqual(recovery.binding.base, "dev")
        self.assertEqual(recovery.binding.run, "first-attempt")
        self.assertEqual(recovery.requested, requested)
        self.assertEqual(path.read_bytes(), durable)

    def test_recovery_does_not_need_the_spec_file_or_a_clean_checkout(self) -> None:
        self.put(self.identity())
        self.spec.unlink()
        (self.root / "stray").write_text("untracked\n")
        self.assertEqual(self.recover().binding.identity, self.identity())

    def test_a_different_repository_origin_or_base_is_refused_without_a_write(self) -> None:
        path = self.put(self.identity())
        durable, before = path.read_bytes(), self.snapshot()
        cases = {
            "repository ID": ({"repository_id": 13}, "repository ID"),
            "missing repository ID": ({"repository_id": None}, "repository ID"),
            "origin": ({"origin": "https://github.com/example/other"}, "origin"),
            "base": ({"base": "main"}, "target"),
        }
        for label, (changes, message) in cases.items():
            with self.subTest(label=label), self.assertRaisesRegex(Blocked, message):
                self.recover(**changes)
        self.assertEqual(path.read_bytes(), durable)
        self.assertEqual(self.snapshot(), before)

    def test_an_unknown_malformed_or_ambiguous_record_is_refused_without_a_write(self) -> None:
        from delivery_state import recover

        identity = self.identity()
        with self.assertRaisesRegex(Blocked, "no delivery record"):
            self.recover()
        for unsafe in ("../escape", "x" * 63, "G" * 64, "", "a/b"):
            with self.subTest(key=unsafe), self.assertRaisesRegex(Blocked, "key"):
                recover(self.root, unsafe, base="dev", origin=ORIGIN, repository_id=12)
        path = self.put(identity)
        path.write_text("{ not json")
        with self.assertRaisesRegex(Blocked, path.name):
            self.recover()
        other = self.put(self.identity(OTHER))
        other.rename(path)
        with self.assertRaisesRegex(Blocked, "identity differs"):
            self.recover()
        path.unlink()
        before = self.snapshot()
        foreign = self.put(identity, root=str(self.root / "elsewhere"))
        with self.assertRaisesRegex(Blocked, "checkout"):
            self.recover()
        foreign.unlink()
        self.assertEqual(self.snapshot(), {**before})

    def test_an_abandoned_record_cannot_be_recovered(self) -> None:
        path = self.put(self.identity())
        record = json.loads(path.read_text())
        with Lease(bind(self.root, SPEC, "dev", ORIGIN, self.tip, repository_id=12)) as lease:
            lease.abandon("the evidence is gone", {
                "action": "abandon", "record_digest": self.expected_digest(record), "reason": "the evidence is gone"})
        durable = path.read_bytes()
        with self.assertRaisesRegex(Blocked, "abandoned"):
            self.recover()
        self.assertEqual(path.read_bytes(), durable)

    def test_the_recovery_lease_reads_the_record_and_never_creates_one(self) -> None:
        from delivery_state import RecoveryLease

        path = self.put(self.identity())
        recovery = self.recover()
        with RecoveryLease(recovery) as lease:
            self.assertEqual(lease.binding, recovery.binding)
            self.assertEqual(lease.read()["intent"], {"operation": "finalize"})
        durable = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(Blocked, "no delivery record"):
            with RecoveryLease(recovery):
                self.fail("the recovery lease created a record")
        self.assertFalse(list(self.directory.glob("*.json")))
        path.write_bytes(durable)

    def test_a_second_holder_is_refused_by_the_lock_and_nothing_is_written(self) -> None:
        from delivery_state import RecoveryLease, WriterLease

        path = self.put(self.identity())
        durable, before = path.read_bytes(), self.snapshot()
        recovery = self.recover()
        with RecoveryLease(recovery):
            self.assertEqual(self.recover().binding, recovery.binding)
            for label, contender in (
                ("recovery lease", lambda: RecoveryLease(recovery)),
                ("delivery lease", lambda: Lease(recovery.binding)),
                ("standalone writer", lambda: WriterLease(recovery.binding.common_dir)),
            ):
                with self.subTest(holder=label), self.assertRaisesRegex(Blocked, "already active"):
                    with contender():
                        self.fail("a second holder entered the lease")
        self.assertEqual(path.read_bytes(), durable)
        self.assertEqual(self.snapshot(), before)

    def test_recovering_one_record_is_not_blocked_by_another_unresolved_record(self) -> None:
        from delivery_state import RecoveryLease

        first = self.put(self.identity())
        second = self.put(self.identity(OTHER))
        durable = (first.read_bytes(), second.read_bytes())
        for identity in (self.identity(), self.identity(OTHER)):
            with self.subTest(spec=identity["spec"]):
                recovery = self.recover(identity)
                with RecoveryLease(recovery) as lease:
                    self.assertEqual(lease.read()["identity"], identity)
        self.assertEqual((first.read_bytes(), second.read_bytes()), durable)

    def test_an_interrupted_write_keeps_the_record_and_a_replay_succeeds_once(self) -> None:
        from delivery_state import RecoveryLease

        path = self.put(self.identity(), stage="integration", intent={"operation": "merge"})
        recovery = self.recover()
        operation = {"stage": "integration", "action": "merge", "number": 5}
        with RecoveryLease(recovery) as lease:
            lease.provider_pending(operation, True)
        pending = path.read_bytes()
        with RecoveryLease(recovery) as lease, mock.patch("delivery_state.os.replace", side_effect=OSError("crash")):
            with self.assertRaises(OSError):
                lease.provider_pending(operation, False)
        self.assertEqual(path.read_bytes(), pending)
        self.assertEqual(sorted(entry.name for entry in self.directory.iterdir()), sorted(["lock", path.name]))
        with RecoveryLease(recovery) as lease:
            self.assertTrue(lease.provider_pending(operation))
            lease.provider_pending(operation, False)
            self.assertFalse(lease.provider_pending(operation))
        resolved = path.read_bytes()
        with RecoveryLease(recovery) as lease:
            lease.provider_pending(operation, False)
        self.assertEqual(json.loads(path.read_text())["pending_provider_effects"], {})
        self.assertEqual(json.loads(resolved)["receipts"], json.loads(path.read_text())["receipts"])

    def test_retry_deadlines_and_pending_effects_survive_a_restart(self) -> None:
        from delivery_state import RecoveryLease

        operation = {"stage": "integration", "action": "merge", "number": 5}
        key = Lease.provider_key(operation)
        other = {**operation, "number": 6}
        path = self.put(
            self.identity(), stage="integration", intent={"operation": "merge"},
            pending_provider_effects={key: operation, Lease.provider_key(other): other},
            provider_retry_deadlines={key: 4102444800.0},
        )
        durable = path.read_bytes()
        with RecoveryLease(self.recover()) as lease:
            self.assertEqual(lease.provider_retry_deadline(operation), 4102444800.0)
            self.assertEqual(lease.provider_retry_deadline(other), 0.0)
            self.assertTrue(lease.provider_pending(operation))
            self.assertTrue(lease.provider_pending(other))
        self.assertEqual(path.read_bytes(), durable)



class RecordOverlapTests(LOCKS.EarlierCodeFixture):
    """What an unresolved or unreadable record of one delivery stops, between real sessions."""

    def policy(self) -> dict[str, Any]:
        return {"repository": "example/delivery", "repository_id": 12, "target": "dev", "target_tip": self.tip,
                "allow_merge_commit": True, "linear_history": False, "strict_up_to_date": False,
                "auto_delete_heads": False}

    def ask(self, process: subprocess.Popen[str], action: str, **request: Any) -> Any:
        process.stdin.write(json.dumps({"action": action, **request}) + "\n")
        process.stdin.flush()
        reply = json.loads(process.stdout.readline())
        self.assertTrue(reply["ok"], reply)
        return reply["result"]

    def develop(self, process: subprocess.Popen[str], root: Path, spec: str) -> None:
        """Take an open session from its start to active development."""
        digest = hashlib.sha256((root / spec).read_bytes()).hexdigest()
        self.ask(process, "check-policy", target_tip=self.tip, policy=self.policy())
        self.ask(process, "begin-draft")
        self.ask(process, "accept-draft", report={
            "spec": spec, "verdict": "READY FOR DEVELOPMENT", "original_digest": digest,
            "reviewed_digest": digest, "review_evidence": "independent review receipt"})
        self.ask(process, "begin-development")

    def record(self, root: Path, spec: str, stage: str, *, pending: bool = True,
               effect: dict[str, Any] | None = None) -> Path:
        """Let the earlier code write one record, which it refuses to do beside an open one."""
        aside = {path: path.with_suffix(".aside") for path in self.records.glob("*.json")}
        for path, hidden in aside.items():
            path.rename(hidden)
        archived = LOCKS.archived_name(spec)
        request = {"root": str(root), "spec": spec, "origin": ORIGIN, "tip": self.tip, "stage": stage,
                   "pending": pending, "intent": {}, "effect": effect, "archive": [spec, archived, archived]}
        result = subprocess.run(
            [sys.executable, "-B", "-c", LOCKS.RECORDING, str(self.earlier.parent), json.dumps(request)],
            text=True, capture_output=True, timeout=LOCKS.LIMIT)
        self.assertEqual(result.returncode, 0, result.stderr)
        for path, hidden in aside.items():
            hidden.rename(path)
        path = self.records / f"{result.stdout.strip()}.json"
        record = json.loads(path.read_bytes())
        self.assertEqual((record["stage"], record["intent"] is not None, bool(record["pending_provider_effects"])),
                         (stage, pending, effect is not None))
        return path

    def rejected(self, arguments: list[str]) -> str:
        status, replies = self.run_session(arguments)
        self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
        return replies[0]["error"]

    def test_a_killed_development_leaves_other_specifications_free_and_resumes_where_it_stopped(self) -> None:
        with self.open_session(self.delivery(self.main)) as first:
            self.develop(first, self.main, SPEC)
            first.kill()
            first.wait(timeout=LOCKS.LIMIT)
        path, = self.records.glob("*.json")
        before = path.read_bytes()
        with self.open_session(self.delivery(self.linked, OTHER)) as second:
            self.develop(second, self.linked, OTHER)
            with self.open_session(self.delivery(self.main, SPEC, "--resume")) as resumed:
                status = self.ask(resumed, "status")
                self.assertEqual((status["stage"], status["root"]), ("development", str(self.main)))
                self.assertEqual(status["intent"], json.loads(before)["intent"])
                self.ask(resumed, "begin-development")
            self.assertEqual(self.ask(second, "status")["stage"], "development")
        self.assertEqual(path.read_bytes(), before)

    def test_an_unresolved_operation_leaves_other_work_in_other_checkouts_free(self) -> None:
        path = self.record(self.main, SPEC, "draft")
        before = path.read_bytes()
        for label, arguments in {
            "a writer without a specification": self.standalone(self.linked),
            "a writer for another specification": self.standalone(self.linked, "--spec", OTHER),
            "a new delivery": self.delivery(self.linked, OTHER),
            "a resumed delivery": self.delivery(self.linked, OTHER, "--resume"),
        }.items():
            with self.subTest(session=label):
                self.opens(arguments)
        self.assertEqual(path.read_bytes(), before)

    def test_two_deliveries_with_open_operations_resume_together(self) -> None:
        paths = [self.record(self.main, SPEC, "development"), self.record(self.linked, OTHER, "draft")]
        before = [path.read_bytes() for path in paths]
        with (self.open_session(self.delivery(self.main, SPEC, "--resume")) as first,
              self.open_session(self.delivery(self.linked, OTHER, "--resume")) as second):
            self.assertEqual([self.ask(process, "status")["identity"]["spec"] for process in (first, second)],
                             [SPEC, OTHER])
        self.assertEqual([path.read_bytes() for path in paths], before)

    def test_an_unresolved_operation_admits_only_its_own_delivery_there(self) -> None:
        path = self.record(self.main, SPEC, "draft")
        foreign = self.record(self.main, OTHER, "draft")
        parked = foreign.with_suffix(".aside")
        foreign.rename(parked)
        before = path.read_bytes()
        for label, arguments in {
            "another delivery in its checkout": self.delivery(self.main, OTHER),
            "a writer in its checkout": self.standalone(self.main),
            "its specification in another checkout": self.delivery(self.linked),
            "its specification under another run": self.delivery(self.linked, SPEC, "--run", "second"),
            "a writer for its specification": self.standalone(self.linked, "--spec", SPEC),
            "a writer for its archived name": self.standalone(self.linked, "--spec", LOCKS.ARCHIVED),
        }.items():
            with self.subTest(session=label):
                self.rejected(arguments)
        self.assertEqual([item.name for item in self.records.glob("*.json")], [path.name])
        self.opens(self.delivery(self.main, SPEC, "--resume"))
        self.opens(self.delivery(self.main, SPEC, "--recover", path.stem))
        parked.rename(foreign)
        self.assertIn(SPEC, self.rejected(self.delivery(self.main, OTHER, "--resume")))
        self.assertEqual(path.read_bytes(), before)

    def test_a_lost_checkout_or_file_does_not_release_the_specification(self) -> None:
        specs = {"checkout": ".ai/specs/first.md", "file": ".ai/specs/second.md"}
        for lost, spec in specs.items():
            root = self.worktree(f"lost-{lost}")
            for place in (root, self.main):
                (place / spec).write_bytes((self.main / SPEC).read_bytes())
            self.record(root, spec, "draft")
            if lost == "checkout":
                shutil.rmtree(root)
            else:
                (root / spec).unlink()
                (self.main / spec).unlink()
        # Without a file no directory shows whether the other spelling is another specification.
        for label, arguments in {
            "a new run of the lost checkout": self.delivery(self.main, specs["checkout"], "--run", "second"),
            "a writer of the lost checkout": self.standalone(self.main, "--spec", specs["checkout"]),
            "a writer of the lost file": self.standalone(self.main, "--spec", specs["file"]),
            "a writer of its other spelling": self.standalone(self.main, "--spec", ".ai/specs/SECOND.md"),
        }.items():
            with self.subTest(session=label):
                self.assertIn("unresolved operation", self.rejected(arguments))
        self.opens(self.standalone(self.main, "--spec", OTHER))

    def test_an_unreadable_record_stops_only_new_deliveries(self) -> None:
        self.records.mkdir(mode=0o700)
        broken = self.records / ("e" * 64 + ".json")
        misplaced = {"schema_version": 1, "stage": "draft", "receipts": [], "intent": None, "root": str(self.spare),
                     "identity": {"origin": "example/delivery", "repository_id": 12, "spec": ".ai/specs/third.md",
                                  "base": "dev"}}
        kinds = {
            "a link without a target": lambda: broken.symlink_to(self.base / "missing"),
            "an identity of another file": lambda: broken.write_text(json.dumps(misplaced)),
            "damaged text": lambda: broken.write_text("{not json"),
        }
        with self.open_session(self.delivery(self.main)) as running:
            known = {*self.records.glob("*.json"), broken}
            for label, damage in kinds.items():
                with self.subTest(record=label):
                    broken.unlink(missing_ok=True)
                    damage()
                    status, replies = self.run_session(self.delivery(self.linked, OTHER))
                    created = set(self.records.glob("*.json")) - known
                    for path in created:
                        path.unlink()
                    self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                    self.assertIn(broken.name, replies[0]["error"])
                    self.assertEqual(created, set())
            self.develop(running, self.main, SPEC)
            running.kill()
            running.wait(timeout=LOCKS.LIMIT)
        for label, arguments in {
            "the interrupted delivery": self.delivery(self.main, SPEC, "--resume"),
            "a standalone writer": self.standalone(self.linked),
        }.items():
            with self.subTest(session=label):
                self.opens(arguments)
        self.assertEqual(broken.read_text(), "{not json")

    def test_a_delivery_whose_own_record_is_unreadable_is_not_resumed(self) -> None:
        path = self.record(self.main, SPEC, "development")
        path.write_text("{not json")
        for label, arguments in {
            "resume": self.delivery(self.main, SPEC, "--resume"), "start": self.delivery(self.main),
            "recovery": self.delivery(self.main, SPEC, "--recover", path.stem),
        }.items():
            with self.subTest(session=label):
                self.assertIn(path.name, self.rejected(arguments))
        self.assertEqual(path.read_text(), "{not json")

    def test_records_of_the_earlier_version_resume_at_every_stage_beside_each_other(self) -> None:
        stages = ("draft", "development", "integration", "finalization", "closure")
        effect = {"stage": "integration", "action": "merge", "number": 5, "branch": "feature/change", "target": "dev"}
        cases = [(stage, pending) for stage in stages for pending in (False, True)] + [("complete", False)]
        written = {}
        for stage, pending in cases:
            name = f"{stage}-{'open' if pending else 'settled'}"
            root, spec = self.worktree(name), f".ai/specs/{name}.md"
            (root / spec).write_bytes((root / SPEC).read_bytes())
            path = self.record(root, spec, stage, pending=pending,
                               effect=effect if pending and stage == "integration" else None)
            written[path] = root, spec, path.read_bytes()

        status, replies = self.run_session(["--inspect", "--root", str(self.main)], lines='{"action":"blockers"}\n')
        self.assertEqual((status, replies[1]["ok"]), (0, True), replies)
        self.assertEqual({row["record"] for row in replies[1]["result"]},
                         {path.name for path, (_, spec, _) in written.items() if spec.endswith("-open.md")})
        for path, (root, spec, before) in written.items():
            with self.subTest(record=Path(spec).stem):
                status, replies = self.run_session(self.delivery(root, spec, "--resume"), lines='{"action":"status"}\n')
                self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
                record = json.loads(before)
                self.assertEqual({name: replies[1]["result"][name] for name in ("root", "stage", "intent", "receipts")},
                                 {name: record[name] for name in ("root", "stage", "intent", "receipts")})
                self.assertEqual(path.read_bytes(), before)

    def test_a_pending_merge_leaves_the_development_of_another_specification_free(self) -> None:
        path = self.record(self.main, SPEC, "integration", effect={
            "stage": "integration", "action": "merge", "number": 5, "branch": "feature/change", "target": "dev"})
        before = path.read_bytes()
        with self.open_session(self.delivery(self.linked, OTHER)) as session:
            self.develop(session, self.linked, OTHER)
            (self.linked / "product").write_text("developed\n")
            self.git(self.linked, "add", "--", "product")
            self.git(self.linked, "commit", "-qm", "Develop the other specification")
            self.assertEqual(self.ask(session, "status")["stage"], "development")
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
