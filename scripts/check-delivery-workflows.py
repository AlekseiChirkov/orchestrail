#!/usr/bin/env python3
"""Check that delivery mode and its stops are wired into the shipped workflows."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parent.parent


class DeliveryWorkflowTests(unittest.TestCase):
    def source(self, relative: str) -> str:
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_delivery_stage_order_and_completion(self) -> None:
        workflow = self.source("workflows/deliver-spec.md")
        headings = [
            "## Guard", "## Stage 1 — Draft", "## Stage 2 — Development",
            "## Stage 3 — Integration", "## Stage 4 — Finalization",
            "## Stage 5 — Closure publication", "## Terminal report",
        ]
        positions = [workflow.index(heading) for heading in headings]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("complete: true", workflow)
        self.assertIn("finalization: complete", workflow)

    def test_alone_child_commands_have_no_delivery_authority(self) -> None:
        for child in ("spec-draft", "spec-run", "discovery", "finalization"):
            with self.subTest(child=child):
                workflow = self.source(f"workflows/{child}.md")
                self.assertIn("path: rules/contract-delivery.md", workflow)
                self.assertIn("contract-delivery → ## Child handoffs", workflow)
        stack = self.source("workflows/spec-run.md")
        self.assertIn("Never merges a pull request", stack)
        self.assertIn("test-only RED commit", stack)
        self.assertIn("mcp__delivery__child_action", stack)
        self.assertIn("mcp__delivery__child_action", self.source("workflows/finalization.md"))

    def test_release_gates_keep_direct_protected_pushes_forbidden(self) -> None:
        rule = self.source("rules/contract-delivery.md")
        self.assertIn("## Protected publication", rule)
        self.assertIn("expected head", rule)
        self.assertIn("The integration branch receives no direct push", rule)
        self.assertIn("15 minutes", rule)
        self.assertIn("three total attempts", rule)

    def test_authenticated_parent_is_registered_without_enabling_standalone_merges(self) -> None:
        phase = self.source("rules/contract-phase-control.md")
        policy = self.source("rules/contract-git-publication.md")
        self.assertIn("| `/deliver-spec` | authenticated scoped invocation", phase)
        self.assertIn("**The orchestrator never merges.**", policy)


if __name__ == "__main__":
    unittest.main()
