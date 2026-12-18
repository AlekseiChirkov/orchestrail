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


class RepositoryCase(unittest.TestCase):
    """A disposable repository with a two-pull stack and no integration yet."""

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(MergeEvidenceTests.cleanup_repository, temporary)
        self.root = Path(temporary.name)
        self.git("init", "-q", "-b", "dev")
        self.git("config", "maintenance.auto", "false")
        self.git("config", "user.name", "Delivery Test")
        self.git("config", "user.email", "delivery@example.invalid")
        self.start = self.commit("root.txt", "Start")

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True, stderr=subprocess.PIPE
        ).strip()

    def commit(self, path: str, value: str) -> str:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value + "\n")
        self.git("add", "--", path)
        self.git("commit", "-qm", value)
        return self.git("rev-parse", "HEAD")


class IntegratedChangeTests(RepositoryCase):
    """Verify an externally integrated pull request against the recorded changes."""

    def setUp(self) -> None:
        super().setUp()
        self.git("checkout", "-qb", "feature/one")
        self.first = self.commit("first.txt", "First")
        self.git("checkout", "-qb", "feature/two")
        self.second = self.commit("second.txt", "Second")
        self.git("checkout", "-q", "dev")
        self.p1 = Pull("example/repo", 1, "dev", "feature/one", self.first, "open", False)
        self.p2 = Pull("example/repo", 2, "feature/one", "feature/two", self.second, "open", False)
        self.stack = freeze(self.root, "example/repo", "dev", [(self.p1, self.start), (self.p2, self.first)])

    def merged(self, pull: Pull, commit: str) -> Pull:
        return replace(pull, base="dev", state="merged", merge_commit=commit, merged_at="2026-12-05T00:00:00Z")

    def test_merge_squash_and_rebase_integrations_verify_even_after_the_target_advanced(self) -> None:
        from delivery_git import verify_integrated

        self.git("merge", "--no-ff", "-qm", "Merge one", "feature/one")
        merge = self.git("rev-parse", "HEAD")
        later = self.commit("first.txt", "Edited after the integration")
        self.assertEqual(verify_integrated(self.root, self.stack[0], self.merged(self.p1, merge), self.start, later), merge)
        self.git("reset", "-q", "--hard", self.start)
        self.git("merge", "--squash", "feature/one")
        self.git("commit", "-qm", "Squash one")
        squash = self.git("rev-parse", "HEAD")
        self.assertEqual(self.git("rev-list", "--parents", "-n", "1", squash).split(), [squash, self.start])
        self.assertEqual(verify_integrated(self.root, self.stack[0], self.merged(self.p1, squash), self.start, squash), squash)
        self.git("reset", "-q", "--hard", self.start)
        self.commit("unrelated.txt", "Unrelated target change")
        self.git("cherry-pick", self.first)
        rebased = self.git("rev-parse", "HEAD")
        self.assertNotEqual(rebased, self.first)
        self.assertEqual(verify_integrated(self.root, self.stack[0], self.merged(self.p1, rebased), self.start, rebased), rebased)

    def test_a_deleted_branch_and_pruned_head_still_verify_from_the_integrated_content(self) -> None:
        from delivery_git import verify_integrated

        self.git("merge", "--squash", "feature/one")
        self.git("commit", "-qm", "Squash one")
        squash = self.git("rev-parse", "HEAD")
        self.git("branch", "-D", "feature/one", "feature/two")
        self.git("reflog", "expire", "--expire=now", "--all")
        self.git("gc", "--prune=now", "-q")
        probe = subprocess.run(["git", "-C", str(self.root), "cat-file", "-e", self.first], capture_output=True)
        self.assertNotEqual(probe.returncode, 0)
        self.assertEqual(verify_integrated(self.root, self.stack[0], self.merged(self.p1, squash), self.start, squash), squash)

    def test_the_second_pull_must_descend_from_the_accepted_first_integration(self) -> None:
        from delivery_git import verify_integrated

        self.git("merge", "--no-ff", "-qm", "Merge one", "feature/one")
        first = self.git("rev-parse", "HEAD")
        self.git("merge", "--no-ff", "-qm", "Merge two", "feature/two")
        second = self.git("rev-parse", "HEAD")
        self.assertEqual(verify_integrated(self.root, self.stack[1], self.merged(self.p2, second), first, second), second)
        with self.assertRaisesRegex(Blocked, "reachable"):
            verify_integrated(self.root, self.stack[1], self.merged(self.p2, first), second, second)

    def test_an_unreachable_or_unknown_merge_commit_is_not_integration(self) -> None:
        from delivery_git import verify_integrated

        self.git("checkout", "-q", "feature/one")
        side = self.commit("side.txt", "Side commit outside the target")
        self.git("checkout", "-q", "dev")
        for label, commit in (("unknown object", "e" * 40), ("not on the target", side), ("not the target", self.first)):
            with self.subTest(label=label), self.assertRaisesRegex(Blocked, "reachable"):
                verify_integrated(self.root, self.stack[0], self.merged(self.p1, commit), self.start, self.start)

    def test_conflicting_or_incomplete_provider_evidence_is_refused(self) -> None:
        from delivery_git import verify_integrated

        self.git("merge", "--no-ff", "-qm", "Merge one", "feature/one")
        merge = self.git("rev-parse", "HEAD")
        good = self.merged(self.p1, merge)
        for label, changed in (
            ("another head", replace(good, head=self.second)),
            ("another number", replace(good, number=7)),
            ("another repository", replace(good, repository="other/repo")),
            ("another branch", replace(good, branch="feature/other")),
            ("another target", replace(good, base="main")),
        ):
            with self.subTest(label=label), self.assertRaisesRegex(Blocked, "conflict"):
                verify_integrated(self.root, self.stack[0], changed, self.start, merge)
        for label, changed in (
            ("still open", replace(good, state="open", merge_commit=None, merged_at=None)),
            ("closed without merge", replace(good, state="closed", merge_commit=None, merged_at=None)),
            ("no merge commit", replace(good, merge_commit=None)),
            ("no merge time", replace(good, merged_at=None)),
        ):
            with self.subTest(label=label), self.assertRaisesRegex(Blocked, "not merged|merge evidence"):
                verify_integrated(self.root, self.stack[0], changed, self.start, merge)

    def test_a_claimed_merge_without_the_recorded_content_is_refused(self) -> None:
        from delivery_git import verify_integrated

        self.git("merge", "-s", "ours", "-qm", "Claim feature one without its content", "feature/one")
        claimed = self.git("rev-parse", "HEAD")
        with self.assertRaisesRegex(Blocked, "content"):
            verify_integrated(self.root, self.stack[0], self.merged(self.p1, claimed), self.start, claimed)
        self.git("reset", "-q", "--hard", self.start)
        (self.root / "first.txt").write_text("Different bytes\n")
        self.git("add", "--", "first.txt")
        self.git("commit", "-qm", "Squash with edited content")
        edited = self.git("rev-parse", "HEAD")
        with self.assertRaisesRegex(Blocked, "content"):
            verify_integrated(self.root, self.stack[0], self.merged(self.p1, edited), self.start, edited)

    def test_verification_writes_nothing_and_calls_no_provider(self) -> None:
        from delivery_git import verify_integrated

        self.git("merge", "--no-ff", "-qm", "Merge one", "feature/one")
        merge = self.git("rev-parse", "HEAD")
        refs = self.git("for-each-ref")
        status = self.git("status", "--porcelain")
        verify_integrated(self.root, self.stack[0], self.merged(self.p1, merge), self.start, merge)
        self.assertEqual((self.git("for-each-ref"), self.git("status", "--porcelain")), (refs, status))


class MovedPathTests(RepositoryCase):
    """A relocation is proven only by content-preserving Git history."""

    ORIGINAL = ".ai/specs/change.md"
    ARCHIVE = ".ai/specs/completed/change.md"

    def setUp(self) -> None:
        super().setUp()
        self.spec = self.commit(self.ORIGINAL, "# Spec\n\nBody that is long enough for rename detection.")

    def move(self, destination: str, *, edit: bool = False) -> str:
        (self.root / destination).parent.mkdir(parents=True, exist_ok=True)
        self.git("mv", self.ORIGINAL, destination)
        if edit:
            with (self.root / destination).open("a") as stream:
                stream.write("Extra paragraph added during the move.\n" * 3)
            self.git("add", "--", destination)
        self.git("commit", "-qm", "Archive the specification")
        return self.git("rev-parse", "HEAD")

    def test_a_content_preserving_move_to_the_completed_alias_is_proven_by_history(self) -> None:
        from delivery_git import verify_moved_path

        live = self.move(self.ARCHIVE)
        self.assertEqual(verify_moved_path(self.root, self.ORIGINAL, self.ARCHIVE, self.start, live), self.ARCHIVE)
        later = self.commit("other.txt", "Unrelated later change")
        self.assertEqual(verify_moved_path(self.root, self.ORIGINAL, self.ARCHIVE, self.start, later), self.ARCHIVE)

    def test_a_move_without_history_proof_is_refused(self) -> None:
        from delivery_git import verify_moved_path

        self.git("rm", "-q", self.ORIGINAL)
        self.git("commit", "-qm", "Delete the specification")
        self.commit(self.ARCHIVE, "# A different specification\n\nWritten from scratch.")
        live = self.git("rev-parse", "HEAD")
        with self.assertRaisesRegex(Blocked, "move"):
            verify_moved_path(self.root, self.ORIGINAL, self.ARCHIVE, self.start, live)
        with self.assertRaisesRegex(Blocked, "move"):
            verify_moved_path(self.root, self.ORIGINAL, ".ai/specs/completed/unknown.md", self.start, live)

    def test_an_edited_copied_or_widened_relocation_is_refused(self) -> None:
        from delivery_git import verify_moved_path

        live = self.move(self.ARCHIVE, edit=True)
        with self.assertRaisesRegex(Blocked, "move"):
            verify_moved_path(self.root, self.ORIGINAL, self.ARCHIVE, self.start, live)
        self.git("reset", "-q", "--hard", self.spec)
        live = self.move("elsewhere/change.md")
        with self.assertRaisesRegex(Blocked, "move"):
            verify_moved_path(self.root, self.ORIGINAL, "elsewhere/change.md", self.start, live)
        self.git("reset", "-q", "--hard", self.spec)
        (self.root / ".ai/specs/completed").mkdir(parents=True)
        (self.root / self.ARCHIVE).write_bytes((self.root / self.ORIGINAL).read_bytes())
        self.git("add", "--", self.ARCHIVE)
        self.git("commit", "-qm", "Copy instead of move")
        copied = self.git("rev-parse", "HEAD")
        with self.assertRaisesRegex(Blocked, "move"):
            verify_moved_path(self.root, self.ORIGINAL, self.ARCHIVE, self.start, copied)


if __name__ == "__main__":
    unittest.main()
