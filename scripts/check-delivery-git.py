#!/usr/bin/env python3
"""Test stack verification against real Git objects and authoritative PR fixtures."""

from dataclasses import replace
from errno import ENOTEMPTY
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from delivery_git import Pull, freeze, freeze_ready_stack, plan_merge, verify_merge
from delivery_state import Binding, Blocked


class MergeEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(self.cleanup_repository, temporary)
        self.root = Path(temporary.name)
        self.git("init", "-q", "-b", "dev")
        # Keep detached Git maintenance from racing the temporary directory cleanup.
        self.git("config", "maintenance.auto", "false")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        self.start = self.commit("root.txt", "Start")
        self.git("checkout", "-qb", "feature/one")
        self.first = self.commit("first.txt", "First")
        self.git("checkout", "-qb", "feature/two")
        self.second = self.commit("second.txt", "Second")
        self.git("checkout", "-q", "dev")
        self.p1 = Pull("example/repo", 1, "dev", "feature/one", self.first, "open", False)
        self.p2 = Pull("example/repo", 2, "feature/one", "feature/two", self.second, "open", False)
        self.stack = freeze(self.root, "example/repo", "dev", [(self.p1, self.start), (self.p2, self.first)])

    @staticmethod
    def cleanup_repository(temporary: TemporaryDirectory) -> None:
        try:
            temporary.cleanup()
        except OSError as error:
            if error.errno != ENOTEMPTY:
                raise
            temporary.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True, stderr=subprocess.PIPE
        ).strip()

    def commit(self, path: str, value: str) -> str:
        (self.root / path).write_text(value + "\n")
        self.git("add", "--", path)
        self.git("commit", "-qm", value)
        return self.git("rev-parse", "HEAD")

    def merge(self, branch: str) -> str:
        self.git("merge", "--no-ff", "-qm", "Integrate fixture", branch)
        return self.git("rev-parse", "HEAD")

    def test_oldest_first_merges_verify_actual_trees(self) -> None:
        first = plan_merge(self.root, self.stack[0], self.start, self.start, [])
        merged = self.merge("feature/one")
        receipt = Pull("example/repo", 1, "dev", "feature/one", self.first, "merged", False,
                       merged, "2026-12-03T00:00:00Z")
        verify_merge(self.root, first, receipt, merged)
        second = plan_merge(self.root, self.stack[1], merged, merged, [merged])
        final = self.merge("feature/two")
        verify_merge(self.root, second, Pull(
            "example/repo", 2, "dev", "feature/two", self.second, "merged", False,
            final, "2026-12-03T00:00:01Z",
        ), final)

    def test_same_pr_is_deduplicated_only_with_identical_evidence(self) -> None:
        stack = freeze(self.root, "example/repo", "dev", [
            (self.p1, self.start), (self.p1, self.start), (self.p2, self.first),
        ])
        self.assertEqual([entry.pull.number for entry in stack], [1, 2])
        with self.assertRaisesRegex(Blocked, "duplicate"):
            freeze(self.root, "example/repo", "dev", [
                (self.p1, self.start), (self.p1, self.first),
            ])
        with self.assertRaisesRegex(Blocked, "branch"):
            freeze(self.root, "example/repo", "dev", [
                (self.p1, self.start), (self.p2, self.first),
                (replace(self.p2, number=3, base=self.p2.branch, branch=self.p1.branch), self.first),
            ])

    def test_reuses_existing_readiness_gate_and_checks_actual_promotion(self) -> None:
        root = self.root.resolve()
        spec = ".ai/specs/change.md"
        task = root / ".ai/tasks/todo/task-change"
        binding = Binding(root, root / ".git", "example/repo", spec, "dev", self.start,
                          "a" * 64, None)
        readiness = {
            "command": "pre-review", "status": "ready",
            "resolution": {"task_path": str(task), "spec_path": str(root / spec)},
            "repositories": [{
                "path": str(root), "base_branch": "dev",
                "candidates": [{
                    "pr": f"https://github.com/example/repo/pull/{pull.number}",
                    "branch": pull.branch, "original_tip": pull.head, "base_commit": point,
                    "pr_receipt": {"base_ref": pull.base, "head_sha": pull.head, "state": "OPEN"},
                } for pull, point in ((self.p1, self.start), (self.p2, self.first))],
            }],
        }
        self.assertEqual(freeze_ready_stack(binding, task, readiness, [self.p1, self.p2]), self.stack)
        with self.assertRaisesRegex(Blocked, "ready"):
            freeze_ready_stack(binding, task, readiness, [self.p1, replace(self.p2, draft=True)])
        repository, = readiness["repositories"]
        candidate = repository["candidates"][0]
        malformed = [None, {**repository, "candidates": [None]},
                     {**repository, "candidates": [{**candidate, "pr_receipt": None}]}]
        for changed in malformed:
            with self.subTest(repository=changed), self.assertRaisesRegex(Blocked, "readiness"):
                freeze_ready_stack(binding, task, {**readiness, "repositories": [changed]}, [self.p1, self.p2])

    def test_second_cannot_integrate_before_first(self) -> None:
        with self.assertRaisesRegex(Blocked, "predecessor"):
            plan_merge(self.root, self.stack[1], self.start, self.start, [])

    def test_disjoint_drift_preserves_target_changes(self) -> None:
        newer = self.commit("independent.txt", "External change")
        plan = plan_merge(self.root, self.stack[0], self.start, newer, [])
        merged = self.merge("feature/one")
        self.assertEqual(plan.tree, self.git("rev-parse", f"{merged}^{{tree}}"))

    def test_drift_that_touches_a_later_pr_blocks_earlier_integration(self) -> None:
        newer = self.commit("second.txt", "Independent actor changed a later path")
        remaining = [path for path, _ in self.stack[1].changes]
        with self.assertRaisesRegex(Blocked, "overlap"):
            plan_merge(self.root, self.stack[0], self.start, newer, [], remaining_paths=remaining)

    def test_three_distinct_stack_prs_have_reachable_merge_receipts(self) -> None:
        self.git("checkout", "-qb", "feature/three", self.second)
        head = self.commit("third.txt", "Third")
        self.git("checkout", "-q", "dev")
        third = Pull("example/repo", 3, self.p2.branch, "feature/three", head, "open", False)
        stack = freeze(self.root, "example/repo", "dev", [
            (self.p1, self.start), (self.p2, self.first), (self.p2, self.first), (third, self.second),
        ])
        accepted_tip = self.start
        merges = []
        for entry in stack:
            plan = plan_merge(self.root, entry, accepted_tip, accepted_tip, merges)
            merge = self.merge(entry.pull.branch)
            observation = replace(entry.pull, base="dev", state="merged", merge_commit=merge,
                                  merged_at="2026-12-03T00:00:01Z")
            merges.append(verify_merge(self.root, plan, observation, merge))
            accepted_tip = merge
        self.assertEqual([entry.pull.number for entry in stack], [1, 2, 3])
        self.assertEqual(self.git("rev-list", "--first-parent", "--count", f"{self.start}..{accepted_tip}"), "3")

    def test_overlap_and_rewind_block(self) -> None:
        newer = self.commit("first.txt", "External overlapping change")
        with self.assertRaisesRegex(Blocked, "overlap"):
            plan_merge(self.root, self.stack[0], self.start, newer, [])
        with self.assertRaisesRegex(Blocked, "descendant"):
            plan_merge(self.root, self.stack[0], newer, self.start, [])

    def test_wrong_parent_or_closed_unmerged_is_not_a_receipt(self) -> None:
        plan = plan_merge(self.root, self.stack[0], self.start, self.start, [])
        false_merge = self.merge("feature/two")
        with self.assertRaisesRegex(Blocked, "parents"):
            verify_merge(self.root, plan, Pull(
                "example/repo", 1, "dev", "feature/one", self.first, "merged", False,
                false_merge, "2026-12-03T00:00:01Z",
            ), false_merge)
        with self.assertRaisesRegex(Blocked, "receipt"):
            verify_merge(self.root, plan, Pull(
                "example/repo", 1, "dev", "feature/one", self.first, "closed", False,
            ), false_merge)


if __name__ == "__main__":
    unittest.main()
