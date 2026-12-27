#!/usr/bin/env python3
"""Run the deterministic delivery handoffs together in a disposable repository."""

from contextlib import contextmanager
from dataclasses import asdict, replace
from functools import partial
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from delivery_closure import verify_staged
from delivery_controller import Checkpoints
from delivery_git import Pull
from delivery_state import Blocked, Lease, bind, resume
from finalization_archive import identity


FIXTURE_SPEC = importlib.util.spec_from_file_location(
    "finalization_fixture", Path(__file__).with_name("check-phase-finalize.py"),
)
assert FIXTURE_SPEC is not None and FIXTURE_SPEC.loader is not None
FIXTURE = importlib.util.module_from_spec(FIXTURE_SPEC)
FIXTURE_SPEC.loader.exec_module(FIXTURE)


WORKER_SPEC = importlib.util.spec_from_file_location(
    "worker_fixture", Path(__file__).with_name("check-controller-step.py"),
)
assert WORKER_SPEC is not None and WORKER_SPEC.loader is not None
WORKER = importlib.util.module_from_spec(WORKER_SPEC)
WORKER_SPEC.loader.exec_module(WORKER)


class GitIsolationTests(unittest.TestCase):
    def test_handoff_repositories_ignore_global_hooks_and_disable_maintenance(self) -> None:
        with TemporaryDirectory() as directory:
            hook = Path(directory) / "post-commit"
            hook.write_text('#!/bin/sh\ntouch "$0.ran"\n')
            hook.chmod(0o755)
            config = hook.with_name("gitconfig")
            config.write_text(f"[core]\n  hooksPath = {directory}\n[maintenance]\n  auto = true\n")
            with patch.dict(os.environ, GIT_CONFIG_GLOBAL=str(config)):
                for case in (HandoffTests, RecoverySessionTests):
                    with self.subTest(case=case.__name__):
                        Path(str(hook) + ".ran").unlink(missing_ok=True)
                        fixture = case()
                        try:
                            fixture.setUp()
                            self.assertFalse(Path(str(hook) + ".ran").exists())
                            self.assertEqual(fixture.git("config", "--get", "maintenance.auto"), "false")
                            self.assertEqual(fixture.git("config", "--get", "gc.auto"), "0")
                        finally:
                            fixture.doCleanups()


class HandoffTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.spec = ".ai/specs/change.md"
        self.enterContext(patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
        self.git("init", "-q", "-b", "dev")
        self.git("config", "maintenance.auto", "false")
        self.git("config", "gc.auto", "0")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        self.write(self.spec, "# Example\n\n## Goal\nDeliver.\n\n## Acceptance Criteria\n- Pass.\n")
        self.write(".ai/memory/state.md", "Initial state.\n")
        self.git("add", "--", self.spec, ".ai/memory/state.md")
        self.git("commit", "-qm", "Add reviewed source spec")
        self.git("remote", "add", "origin", "https://github.com/example/repo.git")
        self.start = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/dev", self.start)
        self.git("branch", "--set-upstream-to=origin/dev", "dev")
        self.binding = bind(self.root, self.spec, "dev", "https://github.com/example/repo", self.start,
                            repository_id=17)
        self.task = self.root / ".ai/tasks/todo/task-change"

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True, stderr=subprocess.PIPE
        ).strip()

    def write(self, relative: str, content: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def prepare_integrated(self, controller: Checkpoints, *, stack_size: int = 1,
                           product: bool = False, exercise_policy: bool = False) -> str:
        controller.begin_draft()
        draft = self.root / self.spec
        revised = draft.read_bytes() + b"\nReady revision.\n"
        controller.begin_draft_write(hashlib.sha256(revised).hexdigest())
        draft.write_bytes(revised)
        controller.draft_ready({
            "spec": self.spec, "verdict": "READY FOR DEVELOPMENT",
            "original_digest": self.binding.original_digest,
            "reviewed_digest": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "review_evidence": "controlled independent critique receipt",
        })
        controller.begin_development()
        if product:
            controller.record_decision({
                "id": "product-location", "scope": "delegated", "checkpoint": "discovery:batch",
                "receipt": "controlled ready draft handoff", "options": ["repository", "outside"],
                "answer": "repository", "authority": "Reviewed local task scope.",
                "rationale": "Keep the requested product inside the repository.",
            })
        self.task.mkdir(parents=True, exist_ok=True)
        (self.task / "state.md").write_text(f"spec_path: {self.spec}\n")
        self.git("checkout", "-qb", "feature/example")
        self.git("add", "--", self.spec)
        if product:
            self.write("product", "delivered\n")
            self.git("add", "--", "product")
        self.git("commit", "-qm", "Deliver reviewed spec")
        head = self.git("rev-parse", "HEAD")
        pull = Pull("example/repo", 1, "dev", "feature/example", head, "open", False)
        readiness = {
            "command": "pre-review", "status": "ready",
            "resolution": {"task_path": str(self.task), "spec_path": str(draft)},
            "repositories": [{
                "path": str(self.root), "base_branch": "dev", "candidates": [{
                    "pr": "https://github.com/example/repo/pull/1", "branch": pull.branch,
                    "original_tip": head, "base_commit": self.start,
                    "pr_receipt": {"state": "OPEN", "base_ref": "dev", "head_sha": head},
                }],
            }],
        }
        pulls = [pull]
        for number in range(2, stack_size + 1):
            predecessor = pulls[-1]
            branch = "feature/follow-up" if number == 2 else f"feature/follow-up-{number}"
            self.git("checkout", "-qb", branch)
            filename = f"follow-up-{number}"
            self.write(filename, f"Follow-up change {number}.\n")
            self.git("add", "--", filename)
            self.git("commit", "-qm", f"Add follow-up {number}")
            next_head = self.git("rev-parse", "HEAD")
            follow_up = Pull("example/repo", number, predecessor.branch, branch, next_head, "open", False)
            pulls.append(follow_up)
            readiness["repositories"][0]["candidates"].append({
                "pr": f"https://github.com/example/repo/pull/{number}", "branch": follow_up.branch,
                "original_tip": next_head, "base_commit": predecessor.head,
                "pr_receipt": {"state": "OPEN", "base_ref": predecessor.branch, "head_sha": next_head},
            })
        controller.ready_stack(self.task, readiness, pulls)
        plan = controller.next_merge(self.start)
        with self.assertRaisesRegex(Blocked, "no unresolved integration plan"):
            controller.publication_command(pull, self.start)
        controller.begin_merge(plan, self.git("rev-parse", f"{head}^{{tree}}"))
        self.assertEqual(controller.publication_command(pull, self.start), (
            "gh", "api", "--hostname", "github.com", "--method", "PUT",
            "repos/example/repo/pulls/1/merge", "--raw-field", f"sha={head}",
            "--raw-field", "merge_method=merge",
        ))
        for changed in (replace(pull, base="main"), replace(pull, number=9), replace(pull, draft=True)):
            with self.assertRaises(Blocked):
                controller.publication_command(changed, self.start)
        with self.assertRaisesRegex(Blocked, "target revision"):
            controller.publication_command(pull, head)
        if exercise_policy:
            policy = self.provider_policy(self.start)
            for field, value, reason in (
                ("allow_merge_commit", False, "merge commits"),
                ("linear_history", True, "linear history"),
                ("strict_up_to_date", True, "up-to-date"),
                ("auto_delete_heads", True, "automatically deletes"),
                ("target_tip", head, "does not match"),
            ):
                with self.subTest(field=field):
                    with self.assertRaisesRegex(Blocked, reason):
                        controller.begin_publication(pull, self.start, {**policy, field: value})
                    self.assertFalse(controller.lease.read()["pending_provider_effects"])
        prepared = self.begin_publication(controller, pull, self.start)
        self.assertEqual(prepared["action"], "merge")
        self.assertEqual(prepared["github"], {
            "repository_full_name": "example/repo", "pr_number": 1,
            "expected_head_sha": head, "merge_method": "merge",
        })
        with self.assertRaisesRegex(Blocked, "pending provider effect"):
            self.begin_publication(controller, pull, self.start)
        self.git("checkout", "-q", "dev")
        self.git("merge", "--no-ff", "-qm", "Merge example feature", pull.branch)
        integrated = self.git("rev-parse", "HEAD")
        controller.reconcile_publication(Pull(
            "example/repo", 1, "dev", pull.branch, head, "merged", False,
            integrated, "2026-12-03T00:00:00Z",
        ), integrated)
        return integrated

    def completed_finalization(self, controller: Checkpoints, knowledge_edit: bool = False,
                               move_spec: bool = False) -> Path:
        controller.begin_finalization()
        archived = self.root / ".ai/tasks/completed/task-change"
        self.write(".ai/tasks/completed/task-change/state.md",
                   "## Phases\n- validation: complete\n- finalization: complete\n")
        stable = identity(self.root, self.task)
        original_spec = self.root / self.spec
        current_spec = original_spec
        spec_digest = hashlib.sha256(original_spec.read_bytes()).hexdigest()
        archive_intent = {}
        if move_spec:
            current_spec = self.root / ".ai/specs/completed/change.md"
            current_spec.parent.mkdir()
            original_spec.rename(current_spec)
            archive_intent = {"move_spec": True, "spec_destination": str(current_spec), "moving_links": []}
        knowledge_changes = []
        if knowledge_edit:
            updated = self.write(".ai/memory/state.md", "Integrated state.\n")
            knowledge_changes.append({
                "path": ".ai/memory/state.md",
                "before_sha256": hashlib.sha256(b"Initial state.\n").hexdigest(),
                "after_sha256": hashlib.sha256(updated.read_bytes()).hexdigest(),
            })
        path = self.write(f".ai/context/finalization/{stable}/journal.json", json.dumps({
            "schema_version": 1, "id": stable, "project_root": str(self.root),
            "task_original": str(self.task), "task_current": str(archived),
            "spec_original": str(original_spec), "spec_current": str(current_spec),
            "snapshot_path": str(self.root / ".ai/context/finalization" / stable / "snapshot"),
            "repositories": [], "actions": [], "complete": True,
            "authorization": {"invocation": FIXTURE.HELPER.stem, "task_path": str(self.task), "cleanup": True},
            "archive_intent": archive_intent, "manifest": {"spec_sha256": spec_digest, "task_files": {}},
            "knowledge_changes": knowledge_changes,
        }))
        result = {
            "command": "finish", "status": "complete", "complete": True,
            "resolution": {"task_path": str(archived), "original_task_path": str(self.task),
                           "spec_path": str(current_spec)},
            "journal_path": str(path), "revision": hashlib.sha256(path.read_bytes()).hexdigest(),
            "manifest": {"task_files": {}, "spec_sha256": spec_digest},
            "knowledge_changes": knowledge_changes,
        }
        if knowledge_edit:
            for altered in ({"manifest": {"task_files": {}, "spec_sha256": "0" * 64}}, {"knowledge_changes": []}):
                with self.assertRaisesRegex(Blocked, "Finalization result differs from the journal"):
                    controller.accept_finalization({**result, **altered})
            saved = path.read_bytes()
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(Blocked, "Finalization journal is invalid"):
                controller.accept_finalization({**result, "revision": hashlib.sha256(b"{}").hexdigest()})
            path.write_bytes(saved)
        if move_spec:
            target_tip = self.git("rev-parse", "HEAD")
            self.git("update-ref", "refs/remotes/origin/dev", target_tip)
            origin = self.git("remote", "get-url", "origin")
            self.assertEqual(resume(self.root, current_spec, "dev", origin, target_tip, repository_id=17), self.binding)
        controller.accept_finalization(result)
        return path

    def test_draft_resume_recovers_only_the_planned_bytes_before_review(self) -> None:
        draft = self.root / self.spec
        original = draft.read_bytes()
        planned = original + b"\nReviewed candidate.\n"
        digest = hashlib.sha256(planned).hexdigest()
        command = [sys.executable, str(Path(__file__).with_name("delivery-session.py")),
                   "--root", str(self.root), "--spec", self.spec, "--origin", "https://github.com/example/repo.git",
                   "--target-tip", self.start, "--repository-id", "17"]

        def session(*requests: dict, resume_run: bool = False) -> list[dict]:
            arguments = [*command, "--resume"] if resume_run else command
            result = subprocess.run(arguments, input="".join(json.dumps(row) + "\n" for row in requests),
                                    text=True, capture_output=True, timeout=10)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            return [json.loads(line) for line in result.stdout.splitlines()]

        start_result = session({"action": "check-policy", "target_tip": self.start,
                                "policy": self.provider_policy(self.start)},
                               {"action": "begin-draft"}, {"action": "begin-draft-write", "digest": digest},
                               {"action": "recover-draft-write"})
        self.assertTrue(start_result[3]["ok"], start_result[3])
        self.assertEqual("before", start_result[4]["result"]["outcome"])
        stale = session({"action": "accept-draft", "report": {
            "spec": self.spec, "verdict": "READY FOR DEVELOPMENT",
            "original_digest": self.binding.original_digest,
            "reviewed_digest": self.binding.original_digest, "review_evidence": "previous review",
        }}, {"action": "status"}, resume_run=True)
        self.assertFalse(stale[1]["ok"])
        self.assertEqual("draft", stale[2]["result"]["stage"])
        self.assertEqual(digest, stale[2]["result"]["intent"]["write"]["after"])
        draft.write_bytes(original + b"\nUnknown edit.\n")
        refused = session({"action": "recover-draft-write"}, resume_run=True)
        self.assertFalse(refused[1]["ok"])
        self.assertIn("unattributed draft", refused[1]["error"])
        draft.write_bytes(planned)
        reviewed = session({"action": "recover-draft-write"}, {"action": "accept-draft", "report": {
            "spec": self.spec, "verdict": "READY FOR DEVELOPMENT",
            "original_digest": self.binding.original_digest, "reviewed_digest": digest,
            "review_evidence": "controlled independent critique receipt",
        }}, {"action": "status"}, resume_run=True)
        self.assertEqual({"outcome": "needs-review", "digest": digest}, reviewed[1]["result"])
        self.assertTrue(reviewed[2]["ok"], reviewed[2])
        self.assertEqual("development", reviewed[3]["result"]["stage"])
        self.write(".ai/tasks/todo/task-change/state.md",
                   f"spec_path: {self.spec}\nflow: full\n"
                   "## Phases\n- discovery: complete\n- execution: complete\n- validation: in-progress\n")
        pre_review = subprocess.run([sys.executable, str(FIXTURE.HELPER), "pre-review", str(self.task),
                                     "--root", str(self.root)], text=True, capture_output=True, timeout=10)
        self.assertEqual(1, pre_review.returncode, pre_review.stdout + pre_review.stderr)
        readiness = json.loads(pre_review.stdout)
        self.assertEqual("blocked", readiness["status"])
        reason = readiness["failures"][0]["reason"]
        self.assertIn("validation must be complete", reason)
        blocked = session({"action": "begin-development"}, {"action": "accept-ready-stack", "task": str(self.task),
                                                           "readiness": readiness, "pulls": []},
                          {"action": "report", "blocker": reason}, resume_run=True)
        self.assertFalse(blocked[2]["ok"])
        report = blocked[3]["result"]
        self.assertEqual("blocked", report["outcome"])
        self.assertEqual("/deliver-spec .ai/specs/change.md --base dev", report["resume"])
        self.assertEqual("development", report["stage"])
        self.assertEqual(reason, report["blocker"])
        self.assertEqual([], report["pull_requests"])

    def test_custom_task_name_survives_the_development_handoff(self) -> None:
        self.task = self.task.with_name("OPS_47 Billing")
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            self.prepare_integrated(controller)
            self.assertEqual(controller.stage_evidence("development")[0]["task"], str(self.task))

    def test_resume_between_integration_and_verified_noop(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            integrated = self.prepare_integrated(controller)
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            self.completed_finalization(controller)
            self.assertEqual(controller.begin_closure(integrated), ())
            self.assertEqual(lease.read()["stage"], "complete")

    def test_cannot_publish_closure_before_finalization(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            with self.assertRaisesRegex(Blocked, "Finalization"):
                controller.begin_closure(self.start)

    def test_live_session_holds_the_lease_between_commands(self) -> None:
        command = [sys.executable, str(Path(__file__).with_name("delivery-session.py")),
                   "--root", str(self.root), "--spec", self.spec, "--origin", "https://github.com/example/repo.git",
                   "--target-tip", self.start, "--repository-id", "17"]
        with subprocess.Popen(command, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            try:
                self.assertEqual(json.loads(process.stdout.readline())["stage"], "draft")
                process.stdin.write('{"action":"begin-development"}\n')
                process.stdin.flush()
                self.assertEqual(json.loads(process.stdout.readline()), {
                    "ok": False, "error": "development requires one accepted draft receipt",
                })
                process.stdin.write('{"action":"accept-draft","report":[]}\n')
                process.stdin.flush()
                self.assertEqual(json.loads(process.stdout.readline()), {
                    "ok": False, "error": "invalid delivery session request",
                })
                with self.assertRaisesRegex(Blocked, "already active"):
                    with Lease(self.binding):
                        self.fail("the session released its lease")
                process.stdin.write('{"action":"begin-draft"}\n')
                process.stdin.flush()
                self.assertIn("provider preflight", json.loads(process.stdout.readline())["error"])
                process.stdin.write(json.dumps({"action": "check-policy", "target_tip": self.start,
                                                "policy": self.provider_policy(self.start)}) + "\n")
                process.stdin.flush()
                self.assertTrue(json.loads(process.stdout.readline())["ok"])
                incompatible = {**self.provider_policy(self.start), "linear_history": True}
                process.stdin.write(json.dumps({"action": "check-policy", "target_tip": self.start,
                                                "policy": incompatible}) + "\n")
                process.stdin.flush()
                self.assertIn("linear history", json.loads(process.stdout.readline())["error"])
                process.stdin.write('{"action":"begin-draft"}\n')
                process.stdin.flush()
                self.assertIn("provider preflight", json.loads(process.stdout.readline())["error"])
                process.stdin.write(json.dumps({"action": "check-policy", "target_tip": self.start,
                                                "policy": self.provider_policy(self.start)}) + "\n")
                process.stdin.flush()
                self.assertTrue(json.loads(process.stdout.readline())["ok"])
                self.git("update-ref", "-d", "refs/remotes/origin/dev", self.start)
                process.stdin.write('{"action":"begin-draft"}\n')
                process.stdin.flush()
                self.assertFalse(json.loads(process.stdout.readline())["ok"])
                tree = self.git("rev-parse", f"{self.start}^{{tree}}")
                diverged = self.git("commit-tree", tree, "-m", "Replace fixture upstream")
                self.git("update-ref", "refs/remotes/origin/dev", diverged)
                process.stdin.write(json.dumps({"action": "check-policy", "target_tip": diverged,
                                                "policy": self.provider_policy(diverged)}) + "\n")
                process.stdin.flush()
                self.assertIn("starting target generation", json.loads(process.stdout.readline())["error"])
                self.git("update-ref", "refs/remotes/origin/dev", self.start)
                process.stdin.write(json.dumps({"action": "check-policy", "target_tip": self.start,
                                                "policy": self.provider_policy(self.start)}) + "\n")
                process.stdin.flush()
                self.assertTrue(json.loads(process.stdout.readline())["ok"])
                process.stdin.write('{"action":"begin-draft"}\n')
                process.stdin.flush()
                self.assertEqual(json.loads(process.stdout.readline()), {"ok": True, "result": None})
                process.stdin.close()
                self.assertEqual(process.wait(timeout=5), 0)
            finally:
                if process.poll() is None:
                    process.kill()
        with subprocess.Popen([*command, "--resume"], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            output, _ = process.communicate('{"action":"status"}\n', timeout=5)
            records = [json.loads(line) for line in output.splitlines()]
            self.assertEqual(process.returncode, 0)
            self.assertEqual(records[1]["result"]["intent"]["spec"], self.spec)

    def test_second_pr_retargets_before_its_merge_command(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            first_merge = self.prepare_integrated(controller, stack_size=2)
            plan = controller.next_merge(first_merge)
            original = plan.entry.pull
            controller.begin_merge(plan, self.git("rev-parse", f"{original.head}^{{tree}}"))
            self.assertEqual(controller.publication_command(original, first_merge), (
                "gh", "api", "--hostname", "github.com", "--method", "PATCH",
                "repos/example/repo/pulls/2", "--raw-field", "base=dev",
            ))
            retargeted = replace(original, base="dev", merge_commit="a" * 40)
            with self.assertRaisesRegex(Blocked, "reconcile the retarget"):
                controller.publication_command(retargeted, first_merge)
            prepared = self.begin_publication(controller, original, first_merge)
            self.assertEqual(prepared["github"], {
                "repository_full_name": "example/repo", "pr_number": 2, "base_branch": "dev",
            })
            with self.assertRaisesRegex(Blocked, "retarget did not preserve"):
                controller.reconcile_publication(original, first_merge)
            self.assertTrue(lease.read()["pending_provider_effects"])
            controller.accept_retarget(plan, retargeted, first_merge)
            controller.reconcile_publication(replace(retargeted, merge_commit="b" * 40), first_merge)
            effect = {"stage": "integration", "action": "merge", "number": original.number}
            lease.provider_pending(effect, True)
            with self.assertRaisesRegex(Blocked, "pending provider effect"):
                controller.publication_command(retargeted, first_merge)
            lease.provider_pending(effect, False)
            self.assertEqual(controller.publication_command(retargeted, first_merge)[5:7], (
                "PUT", "repos/example/repo/pulls/2/merge",
            ))
            for _ in range(3):
                prepared = self.begin_publication(controller, retargeted, first_merge)
                with self.assertRaisesRegex(Blocked, "authoritative refusal without effect"):
                    controller.confirm_unapplied(prepared["intent"], retargeted, first_merge, "unknown")
                controller.confirm_unapplied(prepared["intent"], retargeted, first_merge, "transient-no-effect")
            with self.assertRaisesRegex(Blocked, "attempt limit"):
                self.begin_publication(controller, retargeted, first_merge)

    def begin_publication(self, controller: Checkpoints, pull: Pull, tip: str) -> dict:
        if pull.base == controller.binding.base:  # A merge request needs the integration lock.
            controller.acquire_integration()
        return controller.begin_publication(pull, tip, self.provider_policy(tip))

    def provider_policy(self, tip: str) -> dict:
        return {"repository": "example/repo", "repository_id": self.binding.repository_id, "target": "dev", "target_tip": tip,
                "allow_merge_commit": True, "linear_history": False, "strict_up_to_date": False,
                "auto_delete_heads": False}

    def test_incompatible_live_provider_rules_block_the_first_stack_merge(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            self.prepare_integrated(controller, stack_size=2, exercise_policy=True)

    def test_parent_decision_preserves_a_committed_red_checkpoint(self) -> None:
        worker = WORKER.ControllerRecoveryTests()
        worker.setUp()
        self.addCleanup(worker.doCleanups)
        fixture = worker.fixture
        root = fixture.work.resolve()
        spec_path = ".ai/specs/checkpoint-example.md"
        WORKER.write(root / spec_path, "# Example\n\n## Goal\nDeliver.\n\n## Acceptance Criteria\n- Pass.\n")
        binding = replace(self.binding, root=root, common_dir=root / ".git", spec=spec_path,
                          starting_tip=fixture.base)
        worker.configure("red")
        WORKER.write(fixture.state, fixture.state.read_text().replace("spec_path: example.md", f"spec_path: {spec_path}"))
        worker.selected_leaf = "T-08-fix-finalization-recovery"
        for path in (fixture.state, fixture.plan):
            WORKER.write(path, path.read_text().replace("T-01", worker.selected_leaf))
        fixture.description.parent.rename(fixture.task / worker.selected_leaf)
        attempt = worker.dispatch()
        case = fixture.work / "tests/test_example.py"
        WORKER.write(case, "from pathlib import Path\nassert Path('product').is_file()\n")
        result = subprocess.run([sys.executable, str(case)], cwd=root, capture_output=True)
        self.assertEqual(1, result.returncode)
        self.assertIn(b"AssertionError", result.stderr)
        message = worker.compose_saved(attempt, "red", worker.body("red"))
        checkpoint = worker.commit_message(message)
        worker.save_proposal(message)
        actual = worker.receipt(message, checkpoint)
        worker.document(actual)
        event = message["event_id"]
        WORKER.write(fixture.task / f"checkpoints/receipts/{event}.json", actual.stdout)
        worker.assert_state(event, "receipted", "none")
        with Lease(binding) as lease:
            lease.begin("draft", {"spec": spec_path})
            lease.accept("draft", {"verdict": "controlled READY FOR DEVELOPMENT"})
            lease.begin("development", {"spec": spec_path})
            controller = Checkpoints(binding, lease)
            decision = {"id": "output-location", "scope": "delegated", "checkpoint": "execution:red",
                        "red_commit": checkpoint, "receipt": event,
                        "options": ["workspace", "external"], "answer": "workspace",
                        "authority": "The reviewed specification requires scoped local changes.",
                        "rationale": "The workspace already defines the output contract."}
            with self.assertRaisesRegex(Blocked, "delegated"):
                controller.record_decision({**decision, "scope": "outside"})
            with self.assertRaisesRegex(Blocked, "RED commit"):
                controller.record_decision({key: value for key, value in decision.items() if key != "red_commit"})
            with self.assertRaisesRegex(Blocked, "checkpoint receipt"):
                controller.record_decision({**decision, "receipt": "unverified-text"})
            controller.record_decision(decision)
        with Lease(binding) as lease:
            controller = Checkpoints(binding, lease)
            self.assertEqual([decision], controller.report("required review pending")["decisions"])
            self.assertEqual(checkpoint, fixture.git("rev-parse", "HEAD").stdout.decode().strip())
            worker.assert_state(event, "receipted", "none")
            WORKER.write(root / "product", "delivered\n")
            resumed = subprocess.run([sys.executable, str(case)], cwd=root, capture_output=True)
            self.assertEqual(0, resumed.returncode, resumed.stderr)

    def test_pending_polls_respect_provider_delay_and_reconciliation_deadline(self) -> None:
        moment = [0.0]
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            controller.clock = lambda: moment[0]
            first_merge = self.prepare_integrated(controller, stack_size=2)
            plan = controller.next_merge(first_merge)
            pull = plan.entry.pull
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
            self.begin_publication(controller, pull, first_merge)
            self.assertTrue(hasattr(controller, "schedule_poll"), "the session must enforce pending poll timing")
            controller.schedule_poll(0)
            self.assertEqual({"ready": False, "wait_seconds": 15}, controller.poll_pending())
            moment[0] = 14.1
            self.assertEqual({"ready": False, "wait_seconds": 1}, controller.poll_pending())
            moment[0] = 15.0
            self.assertEqual({"ready": True, "wait_seconds": 0}, controller.poll_pending())
            controller.schedule_poll(31)
            moment[0] = 45.0
            self.assertEqual({"ready": False, "wait_seconds": 1}, controller.poll_pending())
            moment[0] = 46.0
            self.assertEqual({"ready": True, "wait_seconds": 0}, controller.poll_pending())
            moment[0] = 899.0
            with self.assertRaisesRegex(Blocked, "reconciliation budget"):
                controller.schedule_poll(0)
            moment[0] = 900.0
            with self.assertRaisesRegex(Blocked, "reconciliation budget"):
                controller.poll_pending()
            self.assertTrue(lease.read()["pending_provider_effects"])
            self.assertEqual(first_merge, self.git("rev-parse", "dev"))

    def test_pending_checks_block_publication_until_a_fresh_poll(self) -> None:
        moment = [0.0]
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            controller.clock = lambda: moment[0]
            first_merge = self.prepare_integrated(controller, stack_size=2)
            plan = controller.next_merge(first_merge)
            pull = plan.entry.pull
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
            controller.schedule_poll(31)
            with self.assertRaisesRegex(Blocked, "pending checks"):
                self.begin_publication(controller, pull, first_merge)
            self.assertFalse(lease.read()["pending_provider_effects"])
            moment[0] = 31.0
            self.assertTrue(controller.poll_pending()["ready"])
            self.assertEqual("retarget", self.begin_publication(controller, pull, first_merge)["action"])

    def test_confirmed_transient_retry_honors_provider_delay(self) -> None:
        moment = [0.0]
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            controller.clock = controller.wall_clock = lambda: moment[0]
            first_merge = self.prepare_integrated(controller, stack_size=2)
            plan = controller.next_merge(first_merge)
            pull = plan.entry.pull
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
            prepared = self.begin_publication(controller, pull, first_merge)
            try:
                controller.confirm_unapplied(prepared["intent"], pull, first_merge,
                                            "transient-no-effect", retry_after=31)
            except TypeError:
                self.fail("confirmed transient retries must accept the provider delay")
            moment[0] = 30.9
            with self.assertRaisesRegex(Blocked, "provider retry delay"):
                self.begin_publication(controller, pull, first_merge)
            self.assertFalse(lease.read()["pending_provider_effects"])
            moment[0] = 31.0
            retried = self.begin_publication(controller, pull, first_merge)
            self.assertEqual(prepared, retried)
            self.assertTrue(lease.read()["pending_provider_effects"])

    def test_confirmed_provider_delay_survives_a_new_session(self) -> None:
        moment = [0.0]
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            controller.clock = controller.wall_clock = lambda: moment[0]
            first_merge = self.prepare_integrated(controller, stack_size=2)
            plan = controller.next_merge(first_merge)
            pull = plan.entry.pull
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
            prepared = self.begin_publication(controller, pull, first_merge)
            controller.confirm_unapplied(prepared["intent"], pull, first_merge,
                                        "transient-no-effect", retry_after=31)
        moment[0] = 1.0
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            controller.clock = controller.wall_clock = lambda: moment[0]
            with self.assertRaisesRegex(Blocked, "provider retry delay"):
                self.begin_publication(controller, pull, first_merge)
            moment[0] = 31.0
            self.assertEqual(prepared, self.begin_publication(controller, pull, first_merge))

    def test_accepted_retarget_releases_the_poll_window_for_the_independent_merge(self) -> None:
        moment = [0.0]
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            controller.clock = lambda: moment[0]
            first_merge = self.prepare_integrated(controller, stack_size=2)
            plan = controller.next_merge(first_merge)
            pull = plan.entry.pull
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
            controller.schedule_poll(0)
            moment[0] = 899.0
            self.assertTrue(controller.poll_pending()["ready"])
            self.begin_publication(controller, pull, first_merge)
            retargeted = replace(pull, base="dev")
            controller.reconcile_publication(retargeted, first_merge)
            moment[0] = 900.0
            self.assertEqual("merge", self.begin_publication(controller, retargeted, first_merge)["action"])

    def test_archive_alias_is_recovered_before_the_parent_receipt(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            self.prepare_integrated(controller)
            self.completed_finalization(controller, move_spec=True)
            self.assertEqual(lease.read()["stage"], "closure")

    def test_finalizes_three_stacked_pulls_and_publishes_the_tracked_spec_archive(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            integrated = self.prepare_integrated(controller, stack_size=3, product=True)
            for number in (2, 3):
                plan = controller.next_merge(integrated)
                original = plan.entry.pull
                self.assertEqual(number, original.number)
                controller.begin_merge(plan, self.git('rev-parse', f'{original.head}^{{tree}}'))
                self.assertEqual('retarget', self.begin_publication(controller, original, integrated)['action'])
                retargeted = replace(original, base='dev')
                controller.reconcile_publication(retargeted, integrated)
                if number == 2:
                    request = self.begin_publication(controller, retargeted, integrated)
                    controller.confirm_unapplied(request['intent'], retargeted, integrated, 'transient-no-effect')
                self.assertEqual('merge', self.begin_publication(controller, retargeted, integrated)['action'])
                self.git('merge', '--no-ff', '-qm', f'Merge {original.branch}', original.branch)
                result = self.git('rev-parse', 'HEAD')
                self.assertEqual(f'{result} {integrated} {original.head}',
                                 self.git('rev-list', '--parents', '-n', '1', result))
                observed = replace(retargeted, state='merged', merge_commit=result,
                                   merged_at=f'2026-12-04T03:00:0{number}Z')
                controller.reconcile_publication(observed, result)
                integrated = result
            merges = controller.stage_evidence('integration')
            self.assertEqual([1, 2, 3], [row['number'] for row in merges])
            finalizer = FIXTURE.FinalizationChecks()
            finalizer.root = finalizer.repo = self.root
            finalizer.task, finalizer.spec = self.task, self.root / self.spec
            finalizer.base, finalizer.tip = self.start, self.git('rev-parse', 'feature/example')
            finalizer.evidence = self.root / '.git/evidence.json'
            self.git('config', 'orchestrail.fixture', 'true')
            remote = self.root / '.git/isolated-origin.git'
            self.git('clone', '--bare', '-q', str(self.root), str(remote))
            self.git('config', f'url.{remote.as_uri()}.insteadOf', 'https://github.com/example/repo.git')
            entries = controller.frozen_stack()
            self.git('push', 'origin', *(f':{entry.pull.branch}' for entry in entries))
            leaves = [(1, entries[0]), (2, entries[0]), (3, entries[1]), (4, entries[2])]
            self.write('.ai/tasks/todo/task-change/plan.md', '## Subtasks\n| ID | Name | Status |\n'
                       '|---|---|---|\n' + ''.join(f'| T-{number:02} | Deliver | reviewed |\n' for number, _ in leaves))
            finalizer.write_state()
            state = self.task / 'state.md'
            intro = state.read_text().split('T-01 | ', 1)[0]
            progress = ''.join(
                f'T-{number:02} | Deliver | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
                f'  branch: {entry.pull.branch}\n  base_branch: {entry.pull.base}\n  base_commit: {entry.point}\n'
                f'  commits: {entry.pull.head}\n  pr: https://github.com/example/repo/pull/{entry.pull.number}\n'
                '  blocker: none\n  notes: controlled tests passed\n' for number, entry in leaves
            )
            state.write_text(intro.replace('.ai/specs/delivery.md', self.spec)
                             .replace('base_branch: main', 'base_branch: dev') + progress + FIXTURE.SUPPORT)
            pull_requests = [
                {'url': f"https://github.com/example/repo/pull/{row['number']}", 'repository': str(self.root),
                 'state': 'MERGED', 'head_ref': row['branch'], 'head_sha': row['head'], 'base_ref': 'dev',
                 'merge_commit': row['merge_commit'], 'merged_at': row['merged_at']} for row in merges
            ]
            finalizer.put_evidence = partial(finalizer.put_evidence, pull_requests=pull_requests)
            finalizer.put_evidence()
            controller.begin_finalization()
            prepared = finalizer.prepare()
            attested = finalizer.attested(finalizer.clean_actions(prepared))
            archived = finalizer.checkpoint('archive', attested)
            self.assertEqual('archived', archived['status'], archived)
            final = finalizer.checkpoint('finish', archived)
            self.assertEqual('complete', final['status'], final)
            with self.assertRaisesRegex(Blocked, "journal outcomes"):
                controller.accept_finalization({**final, "outcomes": {**final["outcomes"], "deployment": "attested"}})
            controller.accept_finalization(final)

            changes = controller.begin_closure(integrated)
            expected = {'.ai/specs/completed/change.md', self.spec,
                        '.ai/finalization-records/task-change.json'}
            self.assertEqual(expected, {change.path for change in changes})
            branch = 'docs/close-delivery'
            controller.reserve_closure_branch(branch, integrated)
            self.git('switch', '-qc', branch)
            self.git('add', '--', *sorted(expected))
            verify_staged(self.root, integrated, changes)
            self.git('commit', '-qm', 'Publish verified archive')
            head = self.git('rev-parse', 'HEAD')
            controller.accept_closure_commit(branch, head)
            pull = Pull('example/repo', 4, 'dev', branch, head, 'open', False)
            controller.plan_closure(pull, integrated)
            self.begin_publication(controller, pull, integrated)
            self.git('switch', '-q', 'dev')
            self.git('merge', '--no-ff', '-qm', 'Merge verified archive', branch)
            revision = self.git('rev-parse', 'HEAD')
            controller.reconcile_publication(replace(pull, state='merged', merge_commit=revision,
                                                    merged_at='2026-12-04T03:00:00Z'), revision)
            self.assertEqual('complete', lease.read()['stage'])
            self.git('config', '--unset', f'url.{remote.as_uri()}.insteadOf')
            self.git('update-ref', 'refs/remotes/origin/dev', revision)

        command = [sys.executable, str(Path(__file__).with_name("delivery-session.py")),
                   "--root", str(self.root), "--spec", self.spec, "--origin", "https://github.com/example/repo.git",
                   "--target-tip", revision, "--repository-id", "17", "--resume"]
        completed = subprocess.run(command, text=True, capture_output=True, input='{"action":"report"}\n', timeout=10)
        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
        report = json.loads(completed.stdout.splitlines()[-1])["result"]
        self.assertEqual("complete", report["outcome"])
        self.assertEqual(self.spec, report["spec_original"])
        self.assertEqual(".ai/specs/completed/change.md", report["spec_current"])
        self.assertEqual(str(self.task), report["task_original"])
        self.assertEqual(str(self.root / ".ai/tasks/completed/task-change"), report["task_current"])
        self.assertEqual(integrated, report["integration_tip"])
        self.assertEqual([row["url"] for row in pull_requests] + ["https://github.com/example/repo/pull/4"],
                         [row["url"] for row in report["pull_requests"]])
        self.assertEqual("complete", report["finalization"])
        self.assertEqual("unverified", report["deployment"])
        self.assertEqual(revision, report["closure"]["merge_commit"])
        self.assertEqual("repository", report["decisions"][0]["answer"])
        self.assertEqual("transient-no-effect", report["recovered_errors"][0]["outcome"])

    def test_bound_closure_commit_on_verified_target(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            integrated = self.prepare_integrated(controller)
            self.completed_finalization(controller, knowledge_edit=True)
            changes = controller.begin_closure(integrated)
            self.assertEqual([change.path for change in changes], [".ai/memory/state.md"])
            self.git("branch", "docs/occupied", integrated)
            with self.assertRaisesRegex(Blocked, "closure branch already exists"):
                controller.reserve_closure_branch("docs/occupied", integrated)
            self.write("unrelated", "A disjoint integration change.\n")
            self.git("add", "--", "unrelated")
            self.git("commit", "-qm", "Add unrelated change")
            advanced = self.git("rev-parse", "HEAD")
            controller.reserve_closure_branch("docs/closure", advanced)
            self.git("checkout", "-qb", "docs/closure")
            self.git("add", "--", ".ai/memory/state.md")
            self.git("commit", "-qm", "Record completion")
            head = self.git("rev-parse", "HEAD")
            pull = Pull("example/repo", 2, "dev", "docs/closure", head, "open", False)
            with self.assertRaisesRegex(Blocked, "reserved closure commit"):
                controller.plan_closure(pull, advanced)
            controller.accept_closure_commit("docs/closure", head)
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            controller.reserve_closure_branch("docs/closure", advanced)
            with self.assertRaisesRegex(Blocked, "reserved closure commit"):
                controller.plan_closure(replace(pull, branch="docs/foreign"), advanced)
            plan = controller.plan_closure(pull, advanced)
            self.assertEqual(self.begin_publication(controller, pull, advanced)["argv"][6], "repos/example/repo/pulls/2/merge")
            self.git("checkout", "-q", "dev")
            self.git("merge", "--no-ff", "-qm", "Merge closure records", pull.branch)
            live = self.git("rev-parse", "HEAD")
            receipt = Pull("example/repo", 2, "dev", pull.branch, head, "merged", False,
                           live, "2026-12-03T00:00:01Z")
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            recovered = controller.pending_closure()
            self.assertEqual(recovered, plan)
            self.assertEqual(controller.reconcile_publication(receipt, live), live)
            self.assertEqual(lease.read()["stage"], "complete")

    ORIGIN_URL = "https://github.com/example/repo"

    def record_path(self) -> Path:
        return self.root / ".git/orchestrail-delivery" / f"{self.binding.key}.json"

    def interrupted_second_pull(self, *, merge: bool) -> dict:
        """Leave the second pull request's provider effect pending after the lease closes."""
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            first = self.prepare_integrated(controller, stack_size=2)
            plan = controller.next_merge(first)
            original = plan.entry.pull
            controller.begin_merge(plan, self.git("rev-parse", f"{original.head}^{{tree}}"))
            self.begin_publication(controller, original, first)
            retargeted = replace(original, base="dev")
            observed = retargeted
            if merge:
                controller.reconcile_publication(retargeted, first)
                self.begin_publication(controller, retargeted, first)
                self.git("merge", "--no-ff", "-qm", "Merge second pull", original.branch)
                merged = self.git("rev-parse", "HEAD")
                observed = replace(retargeted, state="merged", merge_commit=merged,
                                   merged_at="2026-12-04T03:00:02Z")
            return {"first": first, "original": original, "retargeted": retargeted, "observed": observed,
                    "live": self.git("rev-parse", "HEAD") if merge else first}

    def recovery_lease(self):
        from delivery_state import RecoveryLease, recover

        recovery = recover(self.root, self.binding.key, base="dev", origin=self.ORIGIN_URL, repository_id=17,
                           requested={"spec": ".ai/specs/other.md", "base": "main"})
        return recovery, RecoveryLease(recovery)

    def test_recovery_without_authoritative_evidence_stays_blocked_and_names_what_is_missing(self) -> None:
        state = self.interrupted_second_pull(merge=True)
        durable = self.record_path().read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            contradicting = (
                ("no observation", None, {}),
                ("unknown outcome", state["retargeted"], {"outcome": "unknown"}),
                ("not yet merged", replace(state["observed"], state="open", merge_commit=None, merged_at=None), {}),
                ("another head", replace(state["observed"], head="f" * 40), {}),
            )
            for label, observed, options in contradicting:
                with self.subTest(label=label):
                    report = controller.reconcile_recovered(observed, state["live"], **options)
                    self.assertEqual(report["status"], "blocked")
                    self.assertEqual(report["identity"], self.binding.identity)
                    self.assertEqual(report["stage"], "integration")
                    self.assertTrue(report["unmet_evidence"])
                    self.assertTrue(all(isinstance(row, str) and row for row in report["unmet_evidence"]))
                    self.assertIn("pull request #2", " ".join(report["unmet_evidence"]))
                    self.assertTrue(report["next_action"])
                    self.assertEqual(self.record_path().read_bytes(), durable)
            self.assertTrue(lease.read()["pending_provider_effects"])
            self.assertEqual(controller.recovery_report()["unmet_evidence"], report["unmet_evidence"])

    def test_a_resolved_effect_is_recorded_once_and_a_replay_records_nothing(self) -> None:
        state = self.interrupted_second_pull(merge=True)
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            before = lease.read()
            result = controller.reconcile_recovered(state["observed"], state["live"])
            self.assertEqual(result["status"], "resolved")
            self.assertFalse(result.get("replayed", False))
            after = lease.read()
            self.assertEqual(after["identity"], before["identity"])
            self.assertEqual(after["stage"], "finalization")
            self.assertEqual(after["pending_provider_effects"], {})
            self.assertEqual(len(after["receipts"]), len(before["receipts"]) + 1)
            self.assertEqual(after["receipts"][-1]["evidence"]["merge_commit"], state["observed"].merge_commit)
        resolved = self.record_path().read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            replay = Checkpoints(recovery.binding, lease).reconcile_recovered(state["observed"], state["live"])
        self.assertEqual(replay["status"], "resolved")
        self.assertTrue(replay["replayed"])
        self.assertEqual(self.record_path().read_bytes(), resolved)

    def test_a_resolved_retarget_replays_without_a_second_write(self) -> None:
        state = self.interrupted_second_pull(merge=False)
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            self.assertEqual(controller.reconcile_recovered(state["observed"], state["first"])["status"], "resolved")
            self.assertEqual(lease.read()["pending_provider_effects"], {})
            resolved = self.record_path().read_bytes()
            replay = controller.reconcile_recovered(state["observed"], state["first"])
            self.assertEqual((replay["status"], replay["replayed"]), ("resolved", True))
            self.assertEqual(self.record_path().read_bytes(), resolved)

    def test_an_explicit_refusal_without_effect_is_confirmed_once_and_persists_its_deadline(self) -> None:
        state = self.interrupted_second_pull(merge=False)
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            reconciled = controller.reconcile_recovered(state["observed"], state["first"])
            self.assertEqual(reconciled["status"], "resolved")
            request = self.begin_publication(controller, state["retargeted"], state["first"])
            result = controller.reconcile_recovered(
                state["retargeted"], state["first"], outcome="transient-no-effect", retry_after=60)
            self.assertEqual(result["status"], "unapplied")
            record = lease.read()
            self.assertEqual(record["pending_provider_effects"], {})
            self.assertEqual(len(record["recovered_errors"]), 1)
            self.assertGreater(lease.provider_retry_deadline(request["intent"]), 0)
        durable = self.record_path().read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            with self.assertRaisesRegex(Blocked, "retry delay"):
                self.begin_publication(controller, state["retargeted"], state["first"])
            replay = controller.reconcile_recovered(
                state["retargeted"], state["first"], outcome="transient-no-effect", retry_after=60)
            self.assertEqual(replay["status"], "blocked")
        self.assertEqual(self.record_path().read_bytes(), durable)

    def test_recovery_keeps_the_original_identity_and_the_requested_target_separate(self) -> None:
        state = self.interrupted_second_pull(merge=True)
        recovery, lease = self.recovery_lease()
        self.assertEqual(recovery.binding, self.binding)
        self.assertEqual(recovery.requested, {"spec": ".ai/specs/other.md", "base": "main"})
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            controller.reconcile_recovered(state["observed"], state["live"])
            self.assertEqual(lease.read()["identity"], self.binding.identity)
            report = controller.recovery_report()
            self.assertEqual(report["identity"], self.binding.identity)
            self.assertEqual(report["requested"], {"spec": ".ai/specs/other.md", "base": "main"})

    def test_ambiguous_or_malformed_pending_effects_are_refused_without_a_write(self) -> None:
        state = self.interrupted_second_pull(merge=True)
        path = self.record_path()
        record = json.loads(path.read_text())
        operation = {"stage": "integration", "action": "merge", "number": 9}
        record["pending_provider_effects"][Lease.provider_key(operation)] = operation
        path.write_text(json.dumps(record, sort_keys=True) + "\n")
        durable = path.read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            report = controller.reconcile_recovered(state["observed"], state["live"])
            self.assertEqual(report["status"], "blocked")
            self.assertIn("2", str(len(lease.read()["pending_provider_effects"])))
            self.assertTrue(report["next_action"])
        self.assertEqual(path.read_bytes(), durable)
        record["pending_provider_effects"] = {"k": "not an operation"}
        path.write_text(json.dumps(record, sort_keys=True) + "\n")
        durable = path.read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            report = Checkpoints(recovery.binding, lease).reconcile_recovered(state["observed"], state["live"])
            self.assertEqual(report["status"], "blocked")
        self.assertEqual(path.read_bytes(), durable)

    def test_an_outstanding_intent_without_a_provider_effect_is_reported_not_guessed(self) -> None:
        with Lease(self.binding) as lease:
            Checkpoints(self.binding, lease).begin_draft()
        durable = self.record_path().read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            report = controller.recovery_report()
            self.assertEqual(report["stage"], "draft")
            self.assertTrue(report["unmet_evidence"])
            self.assertTrue(report["next_action"])
            blocked = controller.reconcile_recovered(None, None)
            self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(self.record_path().read_bytes(), durable)

    def test_recovery_does_not_poll_before_a_scheduled_window(self) -> None:
        state = self.interrupted_second_pull(merge=True)
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            with self.assertRaisesRegex(Blocked, "schedule a reconciliation poll"):
                controller.poll_pending()
            controller.schedule_poll(0)
            self.assertFalse(controller.poll_pending()["ready"])
            self.assertTrue(lease.read()["pending_provider_effects"])
            self.assertEqual(state["observed"].state, "merged")


class ExternalIntegrationTests(unittest.TestCase):
    """Recover a delivery whose pull requests were integrated outside the controller."""

    setUp = HandoffTests.setUp
    git = HandoffTests.git
    write = HandoffTests.write
    record_path = HandoffTests.record_path
    recovery_lease = HandoffTests.recovery_lease
    completed_finalization = HandoffTests.completed_finalization
    begin_publication = HandoffTests.begin_publication
    provider_policy = HandoffTests.provider_policy
    ORIGIN_URL = HandoffTests.ORIGIN_URL
    ARCHIVE = ".ai/specs/completed/change.md"

    def develop(self, controller: Checkpoints, stack_size: int = 1) -> list[Pull]:
        """Reach a verified development handoff and leave every pull request open."""
        controller.begin_draft()
        draft = self.root / self.spec
        revised = draft.read_bytes() + b"\nReady revision.\n"
        controller.begin_draft_write(hashlib.sha256(revised).hexdigest())
        draft.write_bytes(revised)
        controller.draft_ready({
            "spec": self.spec, "verdict": "READY FOR DEVELOPMENT",
            "original_digest": self.binding.original_digest,
            "reviewed_digest": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "review_evidence": "controlled independent critique receipt",
        })
        controller.begin_development()
        self.task.mkdir(parents=True, exist_ok=True)
        (self.task / "state.md").write_text(f"spec_path: {self.spec}\n")
        self.git("checkout", "-qb", "feature/example")
        self.git("add", "--", self.spec)
        self.git("commit", "-qm", "Deliver reviewed spec")
        head = self.git("rev-parse", "HEAD")
        pulls = [Pull("example/repo", 1, "dev", "feature/example", head, "open", False)]
        candidates = [{
            "pr": "https://github.com/example/repo/pull/1", "branch": "feature/example",
            "original_tip": head, "base_commit": self.start,
            "pr_receipt": {"state": "OPEN", "base_ref": "dev", "head_sha": head},
        }]
        for number in range(2, stack_size + 1):
            predecessor = pulls[-1]
            branch = f"feature/follow-up-{number}"
            self.git("checkout", "-qb", branch)
            self.write(f"follow-up-{number}", f"Follow-up change {number}.\n")
            self.git("add", "--", f"follow-up-{number}")
            self.git("commit", "-qm", f"Add follow-up {number}")
            tip = self.git("rev-parse", "HEAD")
            pulls.append(Pull("example/repo", number, predecessor.branch, branch, tip, "open", False))
            candidates.append({
                "pr": f"https://github.com/example/repo/pull/{number}", "branch": branch,
                "original_tip": tip, "base_commit": predecessor.head,
                "pr_receipt": {"state": "OPEN", "base_ref": predecessor.branch, "head_sha": tip},
            })
        readiness = {
            "command": "pre-review", "status": "ready",
            "resolution": {"task_path": str(self.task), "spec_path": str(draft)},
            "repositories": [{"path": str(self.root), "base_branch": "dev", "candidates": candidates}],
        }
        controller.ready_stack(self.task, readiness, pulls)
        return pulls

    def develop_and_close(self, stack_size: int = 1) -> list[Pull]:
        with Lease(self.binding) as lease:
            return self.develop(Checkpoints(self.binding, lease), stack_size)

    def integrate(self, pull: Pull, how: str = "merge") -> str:
        """Integrate one pull request by hand, the way an owner does on the provider."""
        self.git("checkout", "-q", "dev")
        if how == "merge":
            self.git("merge", "--no-ff", "-qm", f"Merge {pull.branch}", pull.branch)
        else:
            self.git("merge", "--squash", pull.branch)
            self.git("commit", "-qm", f"Squash {pull.branch}")
        return self.advance()

    def advance(self) -> str:
        tip = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/dev", tip)
        return tip

    def observation(self, pull: Pull, commit: str) -> Pull:
        return replace(pull, base="dev", state="merged", merge_commit=commit, merged_at="2026-12-05T01:00:00Z")

    def receipts(self, lease: Lease) -> list[dict]:
        return [row["evidence"] for row in lease.read()["receipts"] if row["stage"] == "integration"]

    def test_manual_integration_with_a_deleted_branch_resumes_finalization_and_closure(self) -> None:
        pull, = self.develop_and_close()
        merge = self.integrate(pull)
        self.git("branch", "-D", pull.branch)
        self.assertEqual(self.git("branch", "--list", pull.branch), "")
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            report = controller.reconcile_external_integration([self.observation(pull, merge)], merge)
            self.assertEqual((report["status"], report["stage"], report["identity"]),
                             ("integrated", "finalization", self.binding.identity))
            self.assertFalse(report["replayed"])
            row, = self.receipts(lease)
            self.assertEqual((row["number"], row["head"], row["merge_commit"], row["accepted_target"]),
                             (1, pull.head, merge, merge))
            self.assertEqual(lease.read()["pending_provider_effects"], {})
            self.assertEqual(lease.read()["identity"], self.binding.identity)
            self.completed_finalization(controller)
            self.assertEqual(lease.read()["stage"], "closure")
            self.assertEqual(controller.begin_closure(merge), ())
            self.assertEqual(lease.read()["stage"], "complete")
            self.assertEqual(lease.read()["identity"], self.binding.identity)

    def test_an_interrupted_merge_with_a_pending_provider_effect_is_resolved_by_the_manual_merge(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            pull, = self.develop(controller)
            plan = controller.next_merge(self.start)
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
            self.begin_publication(controller, pull, self.start)
        merge = self.integrate(pull)
        recovery, lease = self.recovery_lease()
        with lease:
            self.assertTrue(lease.read()["pending_provider_effects"])
            report = Checkpoints(recovery.binding, lease).reconcile_external_integration(
                [self.observation(pull, merge)], merge)
            self.assertEqual((report["status"], report["stage"]), ("integrated", "finalization"))
            self.assertEqual(lease.read()["pending_provider_effects"], {})
            self.assertIsNone(lease.read()["intent"])

    def test_archived_spec_is_bound_to_the_original_identity_and_resumes_finalization(self) -> None:
        pull, = self.develop_and_close()
        merge = self.integrate(pull)
        self.git("branch", "-D", pull.branch)
        (self.root / ".ai/specs/completed").mkdir()
        self.git("mv", self.spec, self.ARCHIVE)
        self.git("commit", "-qm", "Archive the delivered specification")
        live = self.advance()
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            report = controller.reconcile_external_integration(
                [self.observation(pull, merge)], live, spec_current=self.ARCHIVE)
            self.assertEqual((report["status"], report["stage"]), ("integrated", "finalization"))
            record = lease.read()
            self.assertEqual((record["spec_current"], record["identity"]), (self.ARCHIVE, self.binding.identity))
            self.assertEqual(controller.report("Awaiting Finalization")["spec_original"], self.spec)
            self.assertEqual(controller.report("Awaiting Finalization")["spec_current"], self.ARCHIVE)
            controller.begin_finalization()
            self.assertEqual(lease.read()["intent"]["task"], str(self.task))
        origin = self.git("remote", "get-url", "origin")
        self.assertEqual(resume(self.root, self.ARCHIVE, "dev", origin, live, repository_id=17), self.binding)

    def test_a_move_without_receipt_or_history_proof_is_refused_and_nothing_is_written(self) -> None:
        pull, = self.develop_and_close()
        merge = self.integrate(pull)
        (self.root / ".ai/specs/completed").mkdir()
        (self.root / self.spec).rename(self.root / self.ARCHIVE)
        durable = self.record_path().read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            for claimed in (self.ARCHIVE, ".ai/specs/elsewhere/change.md"):
                with self.subTest(claimed=claimed):
                    report = controller.reconcile_external_integration(
                        [self.observation(pull, merge)], merge, spec_current=claimed)
                    self.assertEqual((report["status"], report["stage"]), ("blocked", "integration"))
                    self.assertRegex(report["reason"], "move")
                    self.assertEqual(self.record_path().read_bytes(), durable)

    def test_unavailable_or_insufficient_provider_evidence_blocks_without_any_write(self) -> None:
        pull, = self.develop_and_close()
        merge = self.integrate(pull)
        self.git("branch", "-D", pull.branch)
        durable = self.record_path().read_bytes()
        good = self.observation(pull, merge)
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            cases = (
                ("provider unavailable", None, "observation"),
                ("no observation for the pull request", [], "observation"),
                ("another pull request only", [replace(good, number=9)], "observation"),
                ("unreachable merge commit", [replace(good, merge_commit="e" * 40)], "reachable"),
                ("conflicting head", [replace(good, head="f" * 40)], "conflict"),
                ("closed without merge", [replace(good, state="closed", merge_commit=None, merged_at=None)], "merged"),
                ("still open", [replace(good, state="open", merge_commit=None, merged_at=None)], "merged"),
            )
            for label, observed, gap in cases:
                with self.subTest(label=label):
                    report = controller.reconcile_external_integration(observed, merge)
                    self.assertEqual((report["status"], report["stage"], report["identity"]),
                                     ("blocked", "integration", self.binding.identity))
                    self.assertRegex(report["reason"], gap)
                    self.assertIn("pull request #1", " ".join(report["unmet_evidence"]))
                    self.assertTrue(report["next_action"])
                    self.assertEqual(self.record_path().read_bytes(), durable)
            with self.assertRaisesRegex(Blocked, "incomplete"):
                controller.begin_finalization()

    def test_integrated_content_that_differs_from_the_recorded_changes_stays_blocked(self) -> None:
        pull, = self.develop_and_close()
        self.git("checkout", "-q", "dev")
        self.git("merge", "-s", "ours", "-qm", "Claim the feature without its content", pull.branch)
        claimed = self.advance()
        durable = self.record_path().read_bytes()
        recovery, lease = self.recovery_lease()
        with lease:
            report = Checkpoints(recovery.binding, lease).reconcile_external_integration(
                [self.observation(pull, claimed)], claimed)
            self.assertEqual(report["status"], "blocked")
            self.assertRegex(report["reason"], "content")
            self.assertEqual(self.record_path().read_bytes(), durable)

    def test_a_squash_integration_is_recognized_after_the_target_advanced(self) -> None:
        pull, = self.develop_and_close()
        squash = self.integrate(pull, "squash")
        self.git("branch", "-D", pull.branch)
        self.write("later.txt", "Later independent change.\n")
        self.git("add", "--", "later.txt")
        self.git("commit", "-qm", "Advance the target")
        live = self.advance()
        recovery, lease = self.recovery_lease()
        with lease:
            report = Checkpoints(recovery.binding, lease).reconcile_external_integration(
                [self.observation(pull, squash)], live)
            self.assertEqual((report["status"], report["stage"]), ("integrated", "finalization"))
            self.assertEqual(self.receipts(lease)[0]["merge_commit"], squash)

    def test_a_partially_integrated_stack_keeps_finalization_blocked_until_every_pull_is_proven(self) -> None:
        first, second = self.develop_and_close(2)
        merge = self.integrate(first)
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            out_of_order = controller.reconcile_external_integration(
                [replace(self.observation(second, merge), merge_commit=merge)], merge)
            self.assertEqual(out_of_order["status"], "blocked")
            self.assertEqual(self.receipts(lease), [])
            report = controller.reconcile_external_integration(
                [self.observation(first, merge), replace(second, state="open")], merge)
            self.assertEqual((report["status"], report["stage"]), ("blocked", "integration"))
            self.assertIn("pull request #2", " ".join(report["unmet_evidence"]))
            self.assertEqual([row["number"] for row in self.receipts(lease)], [1])
            with self.assertRaisesRegex(Blocked, "incomplete"):
                controller.begin_finalization()
            last = self.integrate(second)
            report = controller.reconcile_external_integration(
                [self.observation(second, last), self.observation(first, merge)], last)
            self.assertEqual((report["status"], report["stage"]), ("integrated", "finalization"))
            self.assertEqual([row["number"] for row in self.receipts(lease)], [1, 2])
            self.assertEqual(self.receipts(lease)[1]["accepted_target"], last)

    def test_replaying_an_accepted_integration_writes_nothing(self) -> None:
        pull, = self.develop_and_close()
        merge = self.integrate(pull)
        recovery, lease = self.recovery_lease()
        with lease:
            controller = Checkpoints(recovery.binding, lease)
            controller.reconcile_external_integration([self.observation(pull, merge)], merge)
            durable = self.record_path().read_bytes()
            report = controller.reconcile_external_integration([self.observation(pull, merge)], merge)
            self.assertEqual((report["status"], report["replayed"]), ("integrated", True))
            self.assertEqual(self.record_path().read_bytes(), durable)


class RecoverySessionTests(unittest.TestCase):
    """Recover or abandon a prior record from a session the owner authorizes explicitly."""

    prepare_integrated = HandoffTests.prepare_integrated
    interrupted_second_pull = HandoffTests.interrupted_second_pull
    begin_publication = HandoffTests.begin_publication
    provider_policy = HandoffTests.provider_policy
    git = HandoffTests.git
    write = HandoffTests.write
    ORIGIN_URL = HandoffTests.ORIGIN_URL
    REQUESTED = ".ai/specs/other.md"
    REASON = "The interrupted draft cannot be recovered; the owner chose to abandon it."

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.spec = ".ai/specs/change.md"
        self.enterContext(patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))
        self.git("init", "-q", "-b", "dev")
        self.git("config", "maintenance.auto", "false")
        self.git("config", "gc.auto", "0")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        for name in ("change", "other", "third"):
            self.write(f".ai/specs/{name}.md", "# Example\n\n## Goal\nDeliver.\n\n## Acceptance Criteria\n- Pass.\n")
        self.write(".ai/memory/state.md", "Initial state.\n")
        self.git("add", "--", ".ai/specs", ".ai/memory/state.md")
        self.git("commit", "-qm", "Add reviewed source specs")
        self.git("remote", "add", "origin", "https://github.com/example/repo.git")
        self.start = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/dev", self.start)
        self.git("branch", "--set-upstream-to=origin/dev", "dev")
        self.binding = bind(self.root, self.spec, "dev", "https://github.com/example/repo", self.start,
                            repository_id=17)
        self.task = self.root / ".ai/tasks/todo/task-change"

    # fixtures

    def record_path(self, key: str | None = None) -> Path:
        return self.root / ".git/orchestrail-delivery" / f"{key or self.binding.key}.json"

    def stored(self, key: str | None = None) -> dict:
        return json.loads(self.record_path(key).read_text())

    def digest(self, key: str | None = None) -> str:
        from delivery_state import record_digest

        return record_digest(self.stored(key))

    def stuck(self) -> None:
        """Leave a draft intent behind, with no provider effect."""
        with Lease(self.binding) as lease:
            Checkpoints(self.binding, lease).begin_draft()

    def plant(self, name: str, **changes: object) -> tuple[str, Path]:
        """Add a second unresolved record for another spec, the way an earlier crash would."""
        spec = f".ai/specs/{name}.md"
        identity = {"origin": self.binding.origin, "repository_id": 17, "spec": spec, "base": "dev"}
        key = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        path = self.record_path(key)
        path.write_text(json.dumps({
            "schema_version": 1, "identity": identity, "root": str(self.root), "starting_tip": self.start,
            "original_digest": hashlib.sha256((self.root / spec).read_bytes()).hexdigest(),
            "original_blob": None, "stage": "draft", "intent": {"operation": "planted"},
            "receipts": [], "pending_provider_effects": {}, **changes,
        }, sort_keys=True) + "\n")
        return key, path

    def interrupted_integration(self) -> dict:
        state = self.interrupted_second_pull(merge=True)
        self.git("update-ref", "refs/remotes/origin/dev", state["live"])
        return state

    def authorization(self, action: str, key: str | None = None, *, reason: str | None = None,
                      digest: str | None = None) -> dict:
        value = {"action": action, "record": key or self.binding.key, "record_digest": digest or self.digest(key)}
        if action == "abandon":
            value["reason"] = self.REASON if reason is None else reason
        return value

    def confirmation(self, *, reason: str | None = None, digest: str | None = None, key: str | None = None) -> dict:
        return {"action": "abandon", "record_digest": digest or self.digest(key),
                "reason": self.REASON if reason is None else reason}

    def abandon_request(self, **options: object) -> dict:
        return {"action": "abandon", "authorization": self.authorization("abandon"),
                "confirmation": self.confirmation(), "evidence": {"references": ["owner review"], "gaps": []},
                **options}

    def recover_request(self, state: dict, **options: object) -> dict:
        return {"action": "recover", "authorization": self.authorization("recover"),
                "observed": asdict(state["observed"]), "live_tip": state["live"], **options}

    def command(self, key: str | None = None, *, spec: str | None = None, tip: str | None = None,
                run: str | None = None) -> list[str]:
        command = [sys.executable, str(Path(__file__).with_name("delivery-session.py")),
                   "--root", str(self.root), "--recover", key or self.binding.key,
                   "--spec", spec or self.REQUESTED, "--base", "dev", "--origin", "https://github.com/example/repo.git",
                   "--target-tip", tip or self.start, "--repository-id", "17"]
        return command if run is None else [*command, "--run", run]

    @contextmanager
    def session(self, **options: object):
        with subprocess.Popen(self.command(**options), text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            try:
                greeting = process.stdout.readline()
                if not greeting:
                    process.kill()
                    self.fail(f"the recovery session did not start: {process.stderr.read()}")
                process.greeting = json.loads(greeting)

                def send(request: object) -> dict:
                    process.stdin.write((request if isinstance(request, str) else json.dumps(request)) + "\n")
                    process.stdin.flush()
                    return json.loads(process.stdout.readline())

                process.send = send
                yield process
                process.stdin.close()
                self.assertEqual(process.wait(timeout=10), 0)
            finally:
                if process.poll() is None:
                    process.kill()

    def refused(self, session, request: object, durable: bytes, path: Path, label: str = "") -> dict:
        answer = session.send(request)
        self.assertFalse(answer["ok"], label)
        self.assertTrue(answer["error"], label)
        self.assertEqual(path.read_bytes(), durable, label)
        return answer

    # authorization

    def test_recovery_and_abandonment_need_live_authorization_naming_the_exact_record(self) -> None:
        self.stuck()
        other, _ = self.plant("third")
        path = self.record_path()
        durable = path.read_bytes()
        digest = self.digest()
        wrong = {"abandon": "recover", "recover": "abandon"}
        for action in ("recover", "abandon"):
            base = (self.abandon_request() if action == "abandon"
                    else {"action": "recover", "observed": None, "live_tip": None})
            variants = {
                "missing": None,
                "not an object": ["recover"],
                "another record": self.authorization(action, other, digest=digest),
                "no record": {k: v for k, v in self.authorization(action).items() if k != "record"},
                "stale digest": self.authorization(action, digest="0" * 64),
                "no digest": {k: v for k, v in self.authorization(action).items() if k != "record_digest"},
                "the other action": {**self.authorization(action), "action": wrong[action]},
                "unknown field": {**self.authorization(action), "stored": True},
            }
            if action == "abandon":
                variants["no reason"] = {k: v for k, v in self.authorization(action).items() if k != "reason"}
                variants["another reason"] = self.authorization(action, reason="A different reason.")
                variants["empty reason"] = self.authorization(action, reason="")
            with self.session() as session:
                self.assertTrue(session.greeting["ok"])
                for label, value in variants.items():
                    request = {key: item for key, item in base.items() if key != "authorization"}
                    if value is not None:
                        request["authorization"] = value
                    self.refused(session, request, durable, path, f"{action}: {label}")
        self.assertNotIn("abandonment", self.stored())

    def test_a_stored_authorization_is_never_accepted(self) -> None:
        self.stuck()
        path = self.record_path()
        record = self.stored()
        record["receipts"].append({"stage": "draft", "intent": None, "evidence": {
            "authorization": {"action": "abandon", "record": self.binding.key, "reason": self.REASON}}})
        record["intent"]["authorization"] = {"action": "abandon", "record": self.binding.key}
        path.write_text(json.dumps(record, sort_keys=True) + "\n")
        durable = path.read_bytes()
        with self.session() as session:
            request = self.abandon_request()
            del request["authorization"]
            self.refused(session, request, durable, path)
            self.refused(session, {"action": "recover", "observed": None, "live_tip": None}, durable, path)
            self.refused(session, {"action": "abandon", "reason": self.REASON,
                                   "confirmation": self.confirmation()}, durable, path)

    def test_abandonment_confirmation_is_bound_to_the_record_digest_and_reason(self) -> None:
        self.stuck()
        other, other_path = self.plant("third")
        path = self.record_path()
        durable, planted = path.read_bytes(), other_path.read_bytes()
        digest = self.digest()
        variants = {
            "none": None,
            "cancelled": {"action": "cancel", "record_digest": digest, "reason": self.REASON},
            "another record": self.confirmation(digest=self.digest(other)),
            "another reason": self.confirmation(reason="A different reason."),
            "another action": {**self.confirmation(), "action": "recover"},
            "no reason": {"action": "abandon", "record_digest": digest},
            "extra field": {**self.confirmation(), "approved": True},
        }
        with self.session() as session:
            for label, value in variants.items():
                request = self.abandon_request()
                if value is None:
                    del request["confirmation"]
                else:
                    request["confirmation"] = value
                self.refused(session, request, durable, path, label)
            for label, reason in (("empty", ""), ("blank", "   \n"), ("not text", 7), ("too long", "x" * 1001)):
                request = self.abandon_request(authorization=self.authorization("abandon", reason=reason),
                                               confirmation=self.confirmation(reason=reason))
                self.refused(session, request, durable, path, label)
            for label, evidence in (("not an object", []), ("no gaps", {"references": []}),
                                    ("blank reference", {"references": [" "], "gaps": []})):
                self.refused(session, self.abandon_request(evidence=evidence), durable, path, label)
        self.assertEqual(other_path.read_bytes(), planted)
        self.assertNotIn("abandonment", self.stored())

    def test_credentials_in_the_reason_or_evidence_are_refused_without_a_write(self) -> None:
        self.stuck()
        path = self.record_path()
        durable = path.read_bytes()
        secrets = ("ghp_" + "a1B2" * 9, "Authorization: Bearer abc.def.ghi", "-----BEGIN RSA PRIVATE KEY-----",
                   "password=hunter2hunter2", "sk-" + "A1b2C3d4" * 4)
        with self.session() as session:
            for secret in secrets:
                reason = f"Abandon after the owner review. {secret}"
                request = self.abandon_request(authorization=self.authorization("abandon", reason=reason),
                                               confirmation=self.confirmation(reason=reason))
                answer = self.refused(session, request, durable, path, f"reason {secret}")
                self.assertNotIn(secret, json.dumps(answer))
                for field in ("references", "gaps"):
                    evidence = {"references": [], "gaps": []}
                    evidence[field] = [f"note {secret}"]
                    answer = self.refused(session, self.abandon_request(evidence=evidence), durable, path, field)
                    self.assertNotIn(secret, json.dumps(answer))
        self.assertNotIn("abandonment", self.stored())

    def test_only_a_recovery_session_accepts_actions_on_a_prior_record(self) -> None:
        spec = importlib.util.spec_from_file_location("delivery_session", Path(__file__).with_name("delivery-session.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            for request in ({"action": "abandon", "authorization": {
                                "action": "abandon", "record": self.binding.key, "record_digest": "0" * 64,
                                "reason": self.REASON}, "confirmation": self.confirmation(digest="0" * 64)},
                            {"action": "recover", "observed": None, "live_tip": None},
                            {"action": "recheck"}):
                with self.subTest(action=request["action"]):
                    with self.assertRaisesRegex(Blocked, "recovery session"):
                        module.dispatch(controller, request)
            self.assertNotIn("abandonment", lease.read())

    # abandonment and continuation

    def test_confirmed_abandonment_persists_never_completes_and_continues_the_requested_delivery(self) -> None:
        self.stuck()
        with self.session() as session:
            self.assertEqual(session.greeting["mode"], "recovery")
            self.assertEqual(session.greeting["identity"], self.binding.identity)
            answer = session.send(self.abandon_request())
            self.assertTrue(answer["ok"], answer)
            result = answer["result"]
            self.assertEqual(result["status"], "abandoned")
            self.assertFalse(result["replayed"])
            stored = self.stored()
            self.assertEqual(result["disposition"], stored["abandonment"])
            self.assertEqual(stored["abandonment"]["reason"], self.REASON)
            self.assertEqual(stored["abandonment"]["confirmation"], self.confirmation())
            self.assertEqual(stored["abandonment"]["evidence"], {"references": ["owner review"], "gaps": []})
            self.assertEqual(stored["stage"], "draft")
            continuation = result["continuation"]
            self.assertEqual(continuation["status"], "continue")
            self.assertEqual(continuation["blockers"], [])
            self.assertEqual(continuation["identity"], {
                "origin": self.binding.origin, "repository_id": 17, "spec": self.REQUESTED, "base": "dev"})
        with subprocess.Popen([sys.executable, str(Path(__file__).with_name("delivery-session.py")),
                               "--root", str(self.root), "--spec", self.REQUESTED, "--base", "dev",
                               "--origin", "https://github.com/example/repo.git", "--target-tip", self.start,
                               "--repository-id", "17"], text=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            output, _ = process.communicate("", timeout=10)
            self.assertEqual(process.returncode, 0)
            self.assertEqual(json.loads(output.splitlines()[0])["stage"], "draft")

    def test_another_remaining_blocker_prevents_continuation(self) -> None:
        self.stuck()
        remaining, remaining_path = self.plant("third")
        planted = remaining_path.read_bytes()
        with self.session() as session:
            result = session.send(self.abandon_request())["result"]
            self.assertEqual(result["status"], "abandoned")
            continuation = result["continuation"]
            self.assertEqual(continuation["status"], "blocked")
            self.assertEqual([row["record"] for row in continuation["blockers"]], [f"{remaining}.json"])
            self.assertEqual(continuation["blockers"][0]["identity"]["spec"], ".ai/specs/third.md")
            self.assertTrue(continuation["next_action"])
            self.assertNotIn("identity", continuation)
            self.assertEqual(session.send({"action": "recheck"})["result"], continuation)
        self.assertEqual(remaining_path.read_bytes(), planted)
        self.assertIn("abandonment", self.stored())

    def test_an_unresolved_record_of_another_checkout_is_listed_and_does_not_stop_the_continuation(self) -> None:
        self.stuck()
        elsewhere, path = self.plant("third", root=str(self.root.with_name(self.root.name + "-elsewhere")))
        planted = path.read_bytes()
        with self.session() as session:
            continuation = session.send(self.abandon_request())["result"]["continuation"]
            self.assertEqual(continuation["status"], "continue", continuation)
            self.assertEqual(continuation["identity"]["spec"], self.REQUESTED)
            self.assertEqual([row["record"] for row in continuation["blockers"]], [f"{elsewhere}.json"])
        self.assertEqual(path.read_bytes(), planted)

    def test_an_unreadable_record_blocks_the_continuation_and_is_named(self) -> None:
        self.stuck()
        broken = self.record_path("e" * 64)
        broken.write_text("{not json")
        with self.session() as session:
            answer = session.send(self.abandon_request())
            self.assertTrue(answer["ok"], answer)
            self.assertEqual(answer["result"]["status"], "abandoned")
            self.assertEqual(answer["result"]["continuation"]["status"], "blocked")
            self.assertIn(broken.name, answer["result"]["continuation"]["reason"])
        self.assertEqual(broken.read_text(), "{not json")

    def test_a_failed_original_preflight_prevents_continuation_until_it_passes(self) -> None:
        self.stuck()
        with self.session() as session:
            self.assertEqual(session.send(self.abandon_request())["result"]["continuation"]["status"], "continue")
            (self.root / ".ai/memory/state.md").write_text("Edited after the abandonment.\n")
            blocked = session.send({"action": "recheck"})["result"]
            self.assertEqual(blocked["status"], "blocked")
            self.assertEqual(blocked["blockers"], [])
            self.assertIn("dirty tracked path", blocked["reason"])
            self.assertTrue(blocked["next_action"])
            self.assertNotIn("identity", blocked)
            self.git("checkout", "--", ".ai/memory/state.md")
            self.assertEqual(session.send({"action": "recheck"})["result"]["status"], "continue")
        with self.session(tip="f" * 40) as session:
            blocked = session.send({"action": "recheck"})["result"]
            self.assertEqual(blocked["status"], "blocked")
            self.assertIn("target tip", blocked["reason"])

    def test_the_requested_spec_equal_to_the_abandoned_spec_needs_a_distinct_run(self) -> None:
        self.stuck()
        with self.session(spec=self.spec) as session:
            result = session.send(self.abandon_request())["result"]
            self.assertEqual(result["continuation"]["status"], "blocked")
            self.assertIn("distinct run", result["continuation"]["reason"])
        with self.session(spec=self.spec, run="second") as session:
            continuation = session.send({"action": "recheck"})["result"]
            self.assertEqual(continuation["status"], "continue")
            self.assertEqual(continuation["identity"]["run"], "second")
            self.assertEqual(continuation["identity"]["spec"], self.spec)

    def test_recheck_needs_no_authorization_and_writes_nothing(self) -> None:
        self.stuck()
        path = self.record_path()
        durable = path.read_bytes()
        with self.session() as session:
            result = session.send({"action": "recheck"})["result"]
            self.assertEqual(result["status"], "blocked")
            self.assertEqual([row["record"] for row in result["blockers"]], [path.name])
        self.assertEqual(path.read_bytes(), durable)

    def test_a_pending_provider_effect_blocks_abandonment_through_the_session(self) -> None:
        self.interrupted_integration()
        path = self.record_path()
        durable = path.read_bytes()
        self.assertTrue(self.stored()["pending_provider_effects"])
        with self.session(tip=self.git("rev-parse", "HEAD")) as session:
            answer = self.refused(session, self.abandon_request(), durable, path)
            self.assertIn("provider effect", answer["error"])
        self.assertNotIn("abandonment", self.stored())

    # replay

    def test_replay_after_durable_abandonment_returns_the_disposition_without_confirmation_or_write(self) -> None:
        self.stuck()
        path = self.record_path()
        with self.session() as session:
            first = session.send(self.abandon_request())["result"]
            durable, mtime = path.read_bytes(), path.stat().st_mtime_ns
            replay = session.send({"action": "abandon", "authorization": {
                "action": "abandon", "record": self.binding.key, "record_digest": self.digest(),
                "reason": self.REASON}})
            self.assertTrue(replay["ok"], replay)
            self.assertTrue(replay["result"]["replayed"])
            self.assertEqual(replay["result"]["disposition"], first["disposition"])
            self.assertEqual(replay["result"]["continuation"]["status"], "continue")
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), (durable, mtime))
        with self.session() as session:
            self.assertTrue(session.greeting["ok"])
            replay = session.send({"action": "abandon", "authorization": {
                "action": "abandon", "record": self.binding.key, "record_digest": self.digest(),
                "reason": self.REASON}})["result"]
            self.assertEqual((replay["status"], replay["replayed"]), ("abandoned", True))
            self.assertEqual(replay["disposition"], first["disposition"])
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), (durable, mtime))
            answer = self.refused(session, {"action": "recover", "authorization": self.authorization("recover"),
                                            "observed": None, "live_tip": None}, durable, path)
            self.assertIn("abandoned", answer["error"])

    def test_a_retry_before_durable_abandonment_needs_a_fresh_confirmation(self) -> None:
        self.stuck()
        path = self.record_path()
        durable = path.read_bytes()
        with self.session() as session:
            request = self.abandon_request()
            del request["confirmation"]
            self.refused(session, request, durable, path)
            self.assertEqual(session.send(self.abandon_request())["result"]["status"], "abandoned")

    # recovery

    def test_recovery_that_completes_repeats_the_original_preflight_and_continues(self) -> None:
        state = self.interrupted_integration()
        live = state["live"]
        path = self.record_path()
        self.assertTrue(self.stored()["pending_provider_effects"])
        with self.session(tip=live) as session:
            self.assertEqual(session.greeting["identity"], self.binding.identity)
            blocked = session.send(self.recover_request(state, observed=None, live_tip=None))
            self.assertTrue(blocked["ok"])
            self.assertEqual(blocked["result"]["status"], "blocked")
            self.assertTrue(blocked["result"]["unmet_evidence"])
            self.assertNotIn("continuation", blocked["result"])
            self.assertTrue(self.stored()["pending_provider_effects"])
            answer = session.send(self.recover_request(state))
            self.assertTrue(answer["ok"], answer)
            result = answer["result"]
            self.assertEqual(result["status"], "resolved")
            self.assertEqual(result["identity"], self.binding.identity)
            self.assertEqual(result["requested"]["spec"], self.REQUESTED)
            self.assertEqual(result["continuation"]["status"], "continue")
            self.assertEqual(result["continuation"]["identity"]["spec"], self.REQUESTED)
            durable = path.read_bytes()
            replay = session.send({**self.recover_request(state, authorization=self.authorization("recover"))})
            self.assertEqual((replay["result"]["status"], replay["result"]["replayed"]), ("resolved", True))
            self.assertEqual(path.read_bytes(), durable)
        self.assertEqual(self.stored()["stage"], "finalization")

    def test_recovery_with_another_remaining_blocker_does_not_continue(self) -> None:
        state = self.interrupted_integration()
        remaining, _ = self.plant("third")
        with self.session(tip=state["live"]) as session:
            result = session.send(self.recover_request(state))["result"]
            self.assertEqual(result["status"], "resolved")
            self.assertEqual(result["continuation"]["status"], "blocked")
            self.assertEqual([row["record"] for row in result["continuation"]["blockers"]], [f"{remaining}.json"])

    def test_recovery_that_completes_but_fails_the_original_preflight_does_not_continue(self) -> None:
        state = self.interrupted_integration()
        with self.session(tip=self.start) as session:
            result = session.send(self.recover_request(state))["result"]
            self.assertEqual(result["status"], "resolved")
            self.assertEqual(result["continuation"]["status"], "blocked")
            self.assertIn("target tip", result["continuation"]["reason"])

    def test_externally_merged_stack_is_recovered_from_authoritative_observations(self) -> None:
        state = self.interrupted_integration()
        path = self.record_path()
        observations = [asdict(state["observed"])]
        with self.session(tip=state["live"]) as session:
            blocked = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                    "observations": [], "live_tip": state["live"]})
            self.assertTrue(blocked["ok"], blocked)
            self.assertEqual(blocked["result"]["status"], "blocked")
            self.assertIn("pull request #2", " ".join(blocked["result"]["unmet_evidence"]))
            self.assertNotIn("continuation", blocked["result"])
            durable = path.read_bytes()
            moved = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                  "observations": observations, "live_tip": state["live"],
                                  "spec_current": ".ai/specs/moved.md"})
            self.assertEqual(moved["result"]["status"], "blocked")
            self.assertEqual(path.read_bytes(), durable)
            answer = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                   "observations": observations, "live_tip": state["live"]})
            self.assertTrue(answer["ok"], answer)
            self.assertEqual(answer["result"]["status"], "integrated")
            self.assertEqual(answer["result"]["continuation"]["status"], "continue")
            self.assertEqual(self.stored()["stage"], "finalization")
            integrated = path.read_bytes()
            replay = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                   "observations": observations, "live_tip": state["live"]})
            self.assertTrue(replay["result"]["replayed"])
            self.assertEqual(path.read_bytes(), integrated)

    # session boundaries

    def test_the_session_refuses_malformed_ambiguous_and_oversized_requests(self) -> None:
        state = self.interrupted_integration()
        path = self.record_path()
        durable = path.read_bytes()
        with self.session(tip=state["live"]) as session:
            for line in ("not json", "[]", '{"action":"recover","authorization":[]}', '{"action":"unknown"}',
                         '{"action":"abandon"}', '{"action":"recover","observed":[]}'):
                self.refused(session, line, durable, path, line)
            ambiguous = self.recover_request(state, observations=[asdict(state["observed"])])
            self.refused(session, ambiguous, durable, path, "observed and observations")
            self.assertTrue(session.send({"action": "recheck"})["ok"])
        result = subprocess.run(self.command(tip=state["live"]), text=True, capture_output=True, timeout=30,
                                input="x" * (4 * 1024 * 1024 + 8) + "\n")
        self.assertEqual(result.returncode, 1)
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertTrue(replies[0]["ok"])
        self.assertFalse(replies[-1]["ok"])
        self.assertEqual(path.read_bytes(), durable)

    def test_a_missing_record_or_a_concurrent_holder_stops_the_session_before_any_action(self) -> None:
        self.stuck()
        for key in ("0" * 64, "not-a-key"):
            result = subprocess.run(self.command(key), text=True, capture_output=True, timeout=10, input="")
            self.assertEqual(result.returncode, 1)
            self.assertFalse(json.loads(result.stdout.splitlines()[0])["ok"])
        from delivery_state import WriterLease

        with WriterLease(self.binding.common_dir):
            result = subprocess.run(self.command(), text=True, capture_output=True, timeout=10, input="")
        self.assertEqual(result.returncode, 1)
        self.assertIn("already active", json.loads(result.stdout.splitlines()[0])["error"])
        incomplete = [part for part in self.command() if part not in ("--spec", self.REQUESTED)]
        self.assertEqual(subprocess.run(incomplete, text=True, capture_output=True, timeout=10, input="").returncode, 2)


class MovingBaseTests(unittest.TestCase):
    """Draft and development sessions while the fetched base moves."""

    setUp = HandoffTests.setUp
    git = HandoffTests.git
    write = HandoffTests.write
    provider_policy = HandoffTests.provider_policy
    record_path = HandoffTests.record_path

    def command(self, tip: str, *extra: str) -> list[str]:
        return [sys.executable, str(Path(__file__).with_name("delivery-session.py")), "--root", str(self.root),
                "--spec", self.spec, "--origin", "https://github.com/example/repo.git",
                "--target-tip", tip, "--repository-id", "17", *extra]

    @contextmanager
    def session(self, tip: str, *extra: str):
        """Open a session process and give a function that sends one request to it."""
        with subprocess.Popen(self.command(tip, *extra), text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            def send(action: str, **request: object) -> dict:
                process.stdin.write(json.dumps({"action": action, **request}) + "\n")
                process.stdin.flush()
                return json.loads(process.stdout.readline())

            try:
                greeting = json.loads(process.stdout.readline())
                self.assertTrue(greeting["ok"], greeting)
                yield send
                process.stdin.close()
                self.assertEqual(process.wait(timeout=10), 0)
            finally:
                if process.poll() is None:
                    process.kill()

    def succeeds(self, answer: dict) -> None:
        self.assertTrue(answer["ok"], answer)

    def fetch(self, *parents: str) -> str:
        """Move the remote-tracking base to a new commit with the given parents."""
        tree = self.git("rev-parse", f"{self.start}^{{tree}}")
        tip = self.git("commit-tree", tree, *(part for name in parents for part in ("-p", name)),
                       "-m", "Integrate other work")
        self.git("update-ref", "refs/remotes/origin/dev", tip)
        return tip

    def revise(self, send, line: str) -> str:
        """Announce the next draft bytes and write them."""
        draft = self.root / self.spec
        planned = draft.read_bytes() + f"\n{line}\n".encode()
        digest = hashlib.sha256(planned).hexdigest()
        self.succeeds(send("begin-draft-write", digest=digest))
        draft.write_bytes(planned)
        return digest

    def report(self, digest: str) -> dict:
        return {"spec": self.spec, "verdict": "READY FOR DEVELOPMENT",
                "original_digest": self.binding.original_digest, "reviewed_digest": digest,
                "review_evidence": "controlled independent critique receipt"}

    def test_a_draft_and_its_development_continue_after_the_base_advances(self) -> None:
        with self.session(self.start) as send:
            self.succeeds(send("check-policy", target_tip=self.start, policy=self.provider_policy(self.start)))
            self.succeeds(send("begin-draft"))
            self.revise(send, "First revision.")
            self.fetch(self.start)
            self.revise(send, "Second revision.")
        advanced = self.fetch(self.start)
        with self.session(advanced, "--resume") as send:
            self.succeeds(send("check-policy", target_tip=advanced, policy=self.provider_policy(advanced)))
            self.succeeds(send("begin-draft"))
            digest = self.revise(send, "Third revision.")
            self.succeeds(send("accept-draft", report=self.report(digest)))
            advanced = self.fetch(advanced)
            self.succeeds(send("begin-development"))
        with self.session(advanced, "--resume") as send:
            status = send("status")["result"]
            self.assertEqual((status["stage"], status["starting_tip"]), ("development", self.start))
            self.assertEqual(status["intent"]["reviewed_digest"], digest)

    def stops(self, answer: dict, tip: str) -> None:
        """A refusal names the recorded starting tip and the live one."""
        self.assertFalse(answer["ok"], answer)
        self.assertIn(self.start, answer["error"])
        self.assertIn(tip, answer["error"])

    def test_a_base_without_the_starting_tip_stops_an_open_draft_and_names_both_tips(self) -> None:
        with self.session(self.start) as send:
            self.succeeds(send("check-policy", target_tip=self.start, policy=self.provider_policy(self.start)))
            self.succeeds(send("begin-draft"))
            durable = self.record_path().read_bytes()
            diverged = self.fetch()
            self.stops(send("begin-draft-write", digest="0" * 64), diverged)
            self.stops(send("check-policy", target_tip=diverged, policy=self.provider_policy(diverged)), diverged)
            self.assertEqual(self.record_path().read_bytes(), durable)

    def test_a_base_without_the_starting_tip_stops_the_start_of_development(self) -> None:
        with self.session(self.start) as send:
            self.succeeds(send("check-policy", target_tip=self.start, policy=self.provider_policy(self.start)))
            self.succeeds(send("begin-draft"))
            self.succeeds(send("accept-draft", report=self.report(self.binding.original_digest)))
            diverged = self.fetch()
            self.stops(send("begin-development"), diverged)
            self.assertIsNone(send("status")["result"]["intent"])

    def test_a_base_without_the_starting_tip_stops_a_resumed_draft_and_development(self) -> None:
        for stage in ("draft", "development"):
            with self.subTest(stage=stage):
                self.git("update-ref", "refs/remotes/origin/dev", self.start)
                with Lease(self.binding) as lease:
                    controller = Checkpoints(self.binding, lease)
                    if stage == "draft":
                        controller.begin_draft()
                    else:
                        controller.draft_ready(self.report(self.binding.original_digest))
                        controller.begin_development()
                    self.assertEqual(lease.read()["stage"], stage)
                durable = self.record_path().read_bytes()
                diverged = self.fetch()
                result = subprocess.run(self.command(diverged, "--resume"), input="", text=True,
                                        capture_output=True, timeout=10)
                self.stops(json.loads(result.stdout.splitlines()[0]), diverged)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(self.record_path().read_bytes(), durable)


class PublicationOverlapTests(unittest.TestCase):
    """What another delivery's pending or unreadable record stops when this one publishes."""

    git = HandoffTests.git
    write = HandoffTests.write
    record_path = HandoffTests.record_path
    begin_publication = HandoffTests.begin_publication
    provider_policy = HandoffTests.provider_policy
    prepare_integrated = HandoffTests.prepare_integrated
    completed_finalization = HandoffTests.completed_finalization
    develop = ExternalIntegrationTests.develop
    ORIGIN_URL = HandoffTests.ORIGIN_URL
    FOREIGN = ".ai/specs/other.md"

    def setUp(self) -> None:
        RecoverySessionTests.setUp(self)
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.elsewhere = Path(temporary.name).resolve() / "elsewhere"
        self.git("worktree", "add", "-q", "-b", "fixture-elsewhere", str(self.elsewhere), self.start)
        self.git("branch", "release", self.start)
        self.git("update-ref", "refs/remotes/origin/release", self.start)
        self.git("branch", "--set-upstream-to=origin/release", "release")

    def foreign(self, *, base: str = "dev", **changes: object) -> tuple[Path, bytes]:
        """Build the record of a delivery in another checkout that stopped with a pending effect."""
        binding = bind(self.elsewhere, self.FOREIGN, base, self.ORIGIN_URL, self.start, repository_id=17)
        effect = {"stage": "integration", "action": "merge", "repository": "example/repo", "number": 40,
                  "branch": "feature/other", "head": self.start, "original_base": base, "target": base,
                  "target_tip": self.start, "tree": self.start, **changes}
        with Lease(binding) as lease:
            for stage in ("draft", "development"):
                lease.begin(stage, {"operation": stage})
                lease.accept(stage, {"verified": stage})
            lease.begin("integration", {"number": effect["number"]})
            lease.provider_pending(effect, True)
        path = self.record_path().with_name(f"{binding.key}.json")
        content = path.read_bytes()
        path.unlink()
        return path, content

    @contextmanager
    def beside(self, path: Path, content: bytes):
        """Show one record of another delivery for a while; nothing may change it."""
        path.write_bytes(content)
        try:
            yield
            self.assertEqual(path.read_bytes(), content)
        finally:
            path.unlink()

    def ready(self, controller: Checkpoints) -> Pull:
        """Develop one pull request and prepare its merge."""
        pull, = self.develop(controller)
        controller.begin_merge(controller.next_merge(self.start), self.git("rev-parse", f"{pull.head}^{{tree}}"))
        return pull

    def refuses(self, controller: Checkpoints, pull: Pull, reason: str) -> None:
        path = self.record_path()
        durable = path.read_bytes()
        try:
            with self.assertRaisesRegex(Blocked, reason):
                self.begin_publication(Checkpoints(self.binding, controller.lease), pull, self.start)
            self.assertEqual(path.read_bytes(), durable)
        finally:
            path.write_bytes(durable)

    def publishes(self, controller: Checkpoints, pull: Pull) -> None:
        """Prepare the merge request, then settle it as refused by the provider."""
        prepared = self.begin_publication(controller, pull, self.start)
        self.assertEqual(prepared["action"], "merge")
        controller.confirm_unapplied(prepared["intent"], pull, self.start, "transient-no-effect")

    def test_a_pending_merge_refuses_a_merge_into_the_same_base_until_it_is_settled(self) -> None:
        path, pending = self.foreign()
        release = self.foreign(base="release")
        settled = json.dumps({**json.loads(pending), "pending_provider_effects": {}}).encode()
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            pull = self.ready(controller)
            with self.beside(path, pending):
                self.refuses(controller, pull, self.FOREIGN)
            with self.beside(*release):
                self.publishes(controller, pull)
            with self.beside(path, settled):
                self.publishes(controller, pull)

    def test_a_pending_effect_refuses_publication_of_the_same_pull_request_or_branch(self) -> None:
        same = {"pull request": self.foreign(action="retarget", number=1),
                "branch": self.foreign(action="retarget", branch="feature/example"),
                "pull request into another base": self.foreign(base="release", number=1)}
        unrelated = self.foreign(action="retarget")
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            pull = self.ready(controller)
            for label, record in same.items():
                with self.subTest(same=label), self.beside(*record):
                    self.refuses(controller, pull, self.FOREIGN)
            with self.beside(*unrelated):
                self.publishes(controller, pull)

    def test_an_unreadable_record_refuses_a_merge_and_is_named(self) -> None:
        broken = self.record_path().with_name("e" * 64 + ".json")
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            pull = self.ready(controller)
            with self.beside(broken, b"{not json"):
                self.refuses(controller, pull, broken.name)
            self.publishes(controller, pull)

    def test_a_pending_effect_refuses_a_closure_branch_of_the_same_name(self) -> None:
        same = self.foreign(branch="docs/closure")
        unrelated = self.foreign()
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            integrated = self.prepare_integrated(controller)
            self.completed_finalization(controller, knowledge_edit=True)
            controller.begin_closure(integrated)
            durable = self.record_path().read_bytes()
            with self.beside(*same):
                with self.assertRaisesRegex(Blocked, self.FOREIGN):
                    controller.reserve_closure_branch("docs/closure", integrated)
                self.assertEqual(self.record_path().read_bytes(), durable)
            with self.beside(*unrelated):
                controller.reserve_closure_branch("docs/closure", integrated)
            self.assertEqual(lease.read()["intent"]["publication"]["branch"], "docs/closure")


class RecoveryAcceptanceTests(unittest.TestCase):
    """Compose discovery, the recovery session, abandonment and the resumed gates end to end."""

    PRIOR = ExternalIntegrationTests
    SESSION = RecoverySessionTests
    git = HandoffTests.git
    write = HandoffTests.write
    begin_publication = HandoffTests.begin_publication
    provider_policy = HandoffTests.provider_policy
    prepare_integrated = HandoffTests.prepare_integrated
    interrupted_second_pull = HandoffTests.interrupted_second_pull
    ORIGIN_URL = HandoffTests.ORIGIN_URL
    develop = ExternalIntegrationTests.develop
    integrate = ExternalIntegrationTests.integrate
    advance = ExternalIntegrationTests.advance
    observation = ExternalIntegrationTests.observation
    ARCHIVE = ExternalIntegrationTests.ARCHIVE
    setUp = RecoverySessionTests.setUp
    record_path = RecoverySessionTests.record_path
    stored = RecoverySessionTests.stored
    digest = RecoverySessionTests.digest
    plant = RecoverySessionTests.plant
    authorization = RecoverySessionTests.authorization
    confirmation = RecoverySessionTests.confirmation
    abandon_request = RecoverySessionTests.abandon_request
    command = RecoverySessionTests.command
    session = RecoverySessionTests.session
    refused = RecoverySessionTests.refused
    interrupted_integration = RecoverySessionTests.interrupted_integration
    REQUESTED = RecoverySessionTests.REQUESTED
    REASON = RecoverySessionTests.REASON

    def tool(self, *arguments: str, lines: str = "") -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(Path(__file__).with_name("delivery-session.py")),
                               "--root", str(self.root), *arguments], text=True, capture_output=True,
                              timeout=30, input=lines)

    def inspect(self) -> list[dict]:
        result = self.tool("--inspect", lines='{"action":"blockers"}\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        reply = [json.loads(line) for line in result.stdout.splitlines()][-1]
        self.assertTrue(reply["ok"], reply)
        return reply["result"]

    def begin_new(self, spec: str | None = None, tip: str | None = None, run: str | None = None):
        arguments = ["--spec", spec or self.REQUESTED, "--base", "dev", "--origin", self.ORIGIN_URL,
                     "--target-tip", tip or self.start, "--repository-id", "17"]
        return self.tool(*arguments, *(["--run", run] if run else []))

    def records(self) -> dict[str, bytes]:
        directory = self.root / ".git/orchestrail-delivery"
        return {path.name: path.read_bytes() for path in sorted(directory.glob("*.json"))}

    def externally_integrated(self, *, archive: bool = True):
        """Leave a merge intent and pending effect, integrate by hand, delete the branch, archive the spec."""
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            pull, = self.develop(controller)
            plan = controller.next_merge(self.start)
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
            self.begin_publication(controller, pull, self.start)
        merge = self.integrate(pull)
        self.git("branch", "-D", pull.branch)
        if archive:
            (self.root / ".ai/specs/completed").mkdir()
            self.git("mv", self.spec, self.ARCHIVE)
            self.git("commit", "-qm", "Archive the delivered specification")
        return pull, merge, self.advance()

    def archived_finalization(self, controller: Checkpoints) -> None:
        controller.begin_finalization()
        archived = self.root / ".ai/tasks/completed/task-change"
        self.write(".ai/tasks/completed/task-change/state.md",
                   "## Phases\n- validation: complete\n- finalization: complete\n")
        stable = identity(self.root, self.task)
        current = self.root / self.ARCHIVE
        digest = hashlib.sha256(current.read_bytes()).hexdigest()
        path = self.write(f".ai/context/finalization/{stable}/journal.json", json.dumps({
            "schema_version": 1, "id": stable, "project_root": str(self.root),
            "task_original": str(self.task), "task_current": str(archived),
            "spec_original": str(self.root / self.spec), "spec_current": str(current),
            "snapshot_path": str(self.root / ".ai/context/finalization" / stable / "snapshot"),
            "repositories": [], "actions": [], "complete": True,
            "authorization": {"invocation": FIXTURE.HELPER.stem, "task_path": str(self.task), "cleanup": True},
            "archive_intent": {"move_spec": True, "spec_destination": str(current), "moving_links": []},
            "manifest": {"spec_sha256": digest, "task_files": {}}, "knowledge_changes": [],
        }))
        controller.accept_finalization({
            "command": "finish", "status": "complete", "complete": True,
            "resolution": {"task_path": str(archived), "original_task_path": str(self.task),
                           "spec_path": str(current)},
            "journal_path": str(path), "revision": hashlib.sha256(path.read_bytes()).hexdigest(),
            "manifest": {"task_files": {}, "spec_sha256": digest}, "knowledge_changes": [],
        })

    def recover_integrated(self, pull: Pull, merge: str, live: str) -> dict:
        return {"action": "recover", "authorization": self.authorization("recover"),
                "observations": [asdict(self.observation(pull, merge))], "live_tip": live,
                "spec_current": self.ARCHIVE}

    # recorded scenario

    def test_manual_integration_branch_deletion_and_archival_recover_and_resume_to_closure(self) -> None:
        pull, merge, live = self.externally_integrated()
        origin = self.git("remote", "get-url", "origin")
        before = self.records()
        # blocker discovery reports the original delivery before anything is mutated
        blockers = self.inspect()
        self.assertEqual(len(blockers), 1)
        self.assertEqual((blockers[0]["identity"]["spec"], blockers[0]["stage"], blockers[0]["record"]),
                         (self.spec, "integration", f"{self.binding.key}.json"))
        self.assertTrue(blockers[0]["pending_provider_effects"])
        self.assertEqual(self.records(), before)
        # a new delivery for another spec is refused until the owner recovers the record
        refused = self.begin_new(tip=live)
        self.assertEqual(refused.returncode, 1)
        self.assertIn(self.spec, json.loads(refused.stdout.splitlines()[0])["error"])
        self.assertEqual(self.records(), before)
        # recovery through the session needs live authorization and proven evidence
        with self.session(tip=live) as session:
            self.assertEqual(session.greeting["identity"], self.binding.identity)
            durable = self.record_path().read_bytes()
            self.refused(session, {**self.recover_integrated(pull, merge, live), "authorization": None},
                         durable, self.record_path(), "no authorization")
            gap = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                "observations": [], "live_tip": live})
            self.assertEqual(gap["result"]["status"], "blocked")
            self.assertNotIn("continuation", gap["result"])
            self.assertEqual(self.record_path().read_bytes(), durable)
            result = session.send(self.recover_integrated(pull, merge, live))["result"]
            self.assertEqual((result["status"], result["stage"], result["identity"]),
                             ("integrated", "finalization", self.binding.identity))
            self.assertEqual(result["continuation"]["status"], "continue")
            self.assertEqual(result["continuation"]["identity"]["spec"], self.REQUESTED)
            record = self.stored()
            self.assertEqual((record["spec_current"], record["identity"]), (self.ARCHIVE, self.binding.identity))
            self.assertEqual(record["pending_provider_effects"], {})
            recovered = self.record_path().read_bytes()
        # restarting the session replays without a write or a duplicate operation
        with self.session(tip=live) as session:
            replay = session.send(self.recover_integrated(pull, merge, live))["result"]
            self.assertTrue(replay["replayed"])
            self.assertEqual(self.record_path().read_bytes(), recovered)
        self.assertEqual(sorted(self.records()), [f"{self.binding.key}.json"])
        # the original finalization and closure gates resume under the original identity
        binding = resume(self.root, self.ARCHIVE, "dev", origin, live, repository_id=17)
        self.assertEqual((binding.key, binding.identity), (self.binding.key, self.binding.identity))
        with Lease(binding) as lease:
            controller = Checkpoints(binding, lease)
            report = controller.report("Awaiting Finalization")
            self.assertEqual((report["spec_original"], report["spec_current"]), (self.spec, self.ARCHIVE))
            self.archived_finalization(controller)
            self.assertEqual(lease.read()["stage"], "closure")
        with Lease(resume(self.root, self.ARCHIVE, "dev", origin, live, repository_id=17)) as lease:
            Checkpoints(binding, lease).begin_closure(live)
            self.assertEqual((lease.read()["stage"], lease.read()["identity"]), ("complete", self.binding.identity))
        self.assertEqual(sorted(self.records()), [f"{self.binding.key}.json"])
        self.assertEqual(self.inspect(), [])

    def test_the_recovered_delivery_resumes_the_session_through_the_command_line(self) -> None:
        pull, merge, live = self.externally_integrated()
        with self.session(tip=live) as session:
            session.send(self.recover_integrated(pull, merge, live))
        result = self.tool("--resume", "--spec", self.ARCHIVE, "--base", "dev", "--origin", self.ORIGIN_URL,
                           "--target-tip", live, "--repository-id", "17",
                           lines='{"action":"begin-finalization"}\n')
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((replies[0]["stage"], replies[0]["identity"]), ("finalization", self.binding.identity))
        self.assertTrue(replies[1]["ok"], replies[1])
        self.assertEqual(self.stored()["intent"]["task"], str(self.task))

    def test_recovery_authorized_for_one_record_never_touches_a_sibling_or_malformed_record(self) -> None:
        pull, merge, live = self.externally_integrated()
        sibling, sibling_path = self.plant("third")
        planted = sibling_path.read_bytes()
        with self.session(tip=live) as session:
            result = session.send(self.recover_integrated(pull, merge, live))["result"]
            self.assertEqual(result["status"], "integrated")
            self.assertEqual(result["continuation"]["status"], "blocked")
            self.assertEqual([row["record"] for row in result["continuation"]["blockers"]], [f"{sibling}.json"])
        self.assertEqual(sibling_path.read_bytes(), planted)
        broken = self.root / ".git/orchestrail-delivery" / ("0" * 64 + ".json")
        broken.write_text("{not json")
        result = self.tool("--inspect", lines='{"action":"blockers"}\n')
        self.assertFalse(json.loads(result.stdout.splitlines()[-1])["ok"])
        self.assertIn(broken.name, result.stdout)
        self.assertEqual(broken.read_text(), "{not json")

    def test_a_blocked_recovery_never_persists_the_relocated_spec_until_the_whole_stack_is_proven(self) -> None:
        pull, merge, live = self.externally_integrated()
        path = self.record_path()
        durable = path.read_bytes()
        good = self.observation(pull, merge)
        with self.session(tip=live) as session:
            for label, observations in (
                ("no observation", []),
                ("another pull request only", [asdict(replace(good, number=9))]),
                ("unreachable merge commit", [asdict(replace(good, merge_commit="e" * 40))]),
                ("still open", [asdict(replace(good, state="open", merge_commit=None, merged_at=None))]),
            ):
                answer = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                       "observations": observations, "live_tip": live,
                                       "spec_current": self.ARCHIVE})
                self.assertEqual(answer["result"]["status"], "blocked", label)
                self.assertEqual(path.read_bytes(), durable, label)
                self.assertNotIn("spec_current", self.stored(), label)

    def test_a_partially_proven_stack_accepts_the_verified_prefix_but_not_the_relocated_spec(self) -> None:
        with Lease(self.binding) as lease:
            first, second = self.develop(Checkpoints(self.binding, lease), 2)
        merge = self.integrate(first)
        self.git("branch", "-D", first.branch)
        (self.root / ".ai/specs/completed").mkdir()
        self.git("mv", self.spec, self.ARCHIVE)
        self.git("commit", "-qm", "Archive the delivered specification")
        live = self.advance()
        with self.session(tip=live) as session:
            answer = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                   "observations": [asdict(self.observation(first, merge)),
                                                    asdict(replace(second, state="open"))],
                                   "live_tip": live, "spec_current": self.ARCHIVE})
            self.assertEqual(answer["result"]["status"], "blocked")
            self.assertIn("pull request #2", " ".join(answer["result"]["unmet_evidence"]))
            record = self.stored()
            self.assertEqual([row["evidence"]["number"] for row in record["receipts"]
                              if row["stage"] == "integration"], [1])
            self.assertNotIn("spec_current", record)
            self.assertEqual(record["stage"], "integration")

    # abandonment

    def test_abandoning_an_unrecoverable_record_never_completes_and_the_requested_delivery_continues(self) -> None:
        with Lease(self.binding) as lease:
            controller = Checkpoints(self.binding, lease)
            pull, = self.develop(controller)
            plan = controller.next_merge(self.start)
            controller.begin_merge(plan, self.git("rev-parse", f"{pull.head}^{{tree}}"))
        self.git("checkout", "-q", "dev")
        self.git("branch", "-D", pull.branch)
        self.assertEqual(self.stored()["pending_provider_effects"], {})
        evidence = {"references": ["owner confirmed the pull request was closed unmerged"],
                    "gaps": ["no merge evidence exists for pull request #1"]}
        self.assertEqual(len(self.inspect()), 1)
        with self.session() as session:
            durable = self.record_path().read_bytes()
            unmet = session.send({"action": "recover", "authorization": self.authorization("recover"),
                                  "observations": [], "live_tip": self.start})
            self.assertEqual(unmet["result"]["status"], "blocked")
            self.assertEqual(self.record_path().read_bytes(), durable)
            for label, request in (
                ("cancelled", {**self.abandon_request(evidence=evidence),
                               "confirmation": {**self.confirmation(), "action": "cancel"}}),
                ("empty reason", self.abandon_request(
                    authorization=self.authorization("abandon", reason=""), confirmation=self.confirmation(reason=""))),
                ("mismatched", self.abandon_request(evidence=evidence, confirmation=self.confirmation(digest="0" * 64))),
            ):
                self.refused(session, request, durable, self.record_path(), label)
            result = session.send(self.abandon_request(evidence=evidence))["result"]
            self.assertEqual((result["status"], result["replayed"]), ("abandoned", False))
            self.assertEqual(result["continuation"]["status"], "continue")
            record = self.stored()
            self.assertEqual(record["abandonment"]["evidence"], evidence)
            self.assertNotEqual(record["stage"], "complete")
            self.assertEqual(record["identity"], self.binding.identity)
        self.assertEqual(self.inspect(), [])
        started = self.begin_new()
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assertEqual(json.loads(started.stdout.splitlines()[0])["identity"]["spec"], self.REQUESTED)
        self.assertEqual(len(self.records()), 2)
        self.assertEqual(self.stored()["abandonment"]["reason"], self.REASON)

    def test_an_abandoned_delivery_is_terminal_across_restarts_and_rebinding(self) -> None:
        self.stuck()
        with self.session() as session:
            first = session.send(self.abandon_request())["result"]["disposition"]
        abandoned = self.record_path().read_bytes()
        origin = ["--spec", self.spec, "--base", "dev", "--origin", self.ORIGIN_URL,
                  "--target-tip", self.start, "--repository-id", "17"]
        resumed = self.tool("--resume", *origin)
        self.assertEqual(resumed.returncode, 1)
        self.assertRegex(resumed.stdout, "abandoned")
        rebound = self.tool(*origin)
        self.assertEqual(rebound.returncode, 1)
        self.assertRegex(rebound.stdout, "distinct run")
        with self.session() as session:
            replay = session.send({"action": "abandon", "authorization": {
                "action": "abandon", "record": self.binding.key, "record_digest": self.digest(),
                "reason": self.REASON}})["result"]
            self.assertEqual((replay["replayed"], replay["disposition"]), (True, first))
        self.assertEqual(self.record_path().read_bytes(), abandoned)
        again = self.tool(*origin, "--run", "second")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(self.record_path().read_bytes(), abandoned)

    stuck = SESSION.stuck

    # unresolved provider effect

    def test_an_unresolved_provider_effect_blocks_abandonment_and_any_overlapping_mutation(self) -> None:
        state = self.interrupted_integration()
        live = state["live"]
        path = self.record_path()
        durable = path.read_bytes()
        blockers = self.inspect()
        self.assertEqual([row["record"] for row in blockers], [path.name])
        self.assertTrue(blockers[0]["pending_provider_effects"])
        with self.session(tip=live) as session:
            answer = self.refused(session, self.abandon_request(), durable, path)
            self.assertIn("provider effect", answer["error"])
            unknown = session.send({**{"action": "recover", "authorization": self.authorization("recover"),
                                       "observed": asdict(state["retargeted"]), "live_tip": live},
                                    "outcome": "unknown"})
            self.assertEqual(unknown["result"]["status"], "blocked")
            self.assertEqual(path.read_bytes(), durable)
            self.assertEqual(session.send({"action": "recheck"})["result"]["status"], "blocked")
            overlap = subprocess.run(self.command(tip=live), text=True, capture_output=True, timeout=10, input="")
            self.assertEqual(overlap.returncode, 1)
            self.assertIn("already active", json.loads(overlap.stdout.splitlines()[0])["error"])
            self.refused(session, {"action": "begin-merge", "target_tip": live, "verified_tree": "0" * 40},
                         durable, path)
        started = self.begin_new(tip=live)
        self.assertEqual(started.returncode, 1)
        self.assertNotIn("abandonment", self.stored())
        self.assertEqual(path.read_bytes(), durable)


if __name__ == "__main__":
    unittest.main()
