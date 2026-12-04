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
        self.assertIn("Use the existing push and draft creation commands", stack)
        self.assertIn("Use the same checkout, refresh and cleanup actions", self.source("workflows/finalization.md"))
        for child in ("spec-run", "finalization"):
            self.assertNotIn("mcp__delivery__child_action", self.source(f"workflows/{child}.md"))

    def test_release_gates_keep_direct_protected_pushes_forbidden(self) -> None:
        rule = self.source("rules/contract-delivery.md")
        self.assertIn("## Protected publication", rule)
        self.assertIn("expected head", rule)
        self.assertIn("The integration branch receives no direct push", rule)
        self.assertIn("15 minutes", rule)
        self.assertIn("three total attempts", rule)

    def test_owner_invocation_is_the_workflow_authorization(self) -> None:
        delivery = self.source("workflows/deliver-spec.md")
        rule = self.source("rules/contract-delivery.md")
        phase = self.source("rules/contract-phase-control.md")
        policy = self.source("rules/contract-git-publication.md")
        self.assertIn("| `/deliver-spec` | direct owner invocation", phase)
        self.assertIn("**The orchestrator never merges.**", policy)
        self.assertIn("The direct user invocation authorizes", rule)
        self.assertIn("without additional workflow confirmations", rule)
        self.assertIn("Use the session's existing Git and GitHub access", delivery)
        self.assertNotIn("mcp__delivery__", delivery)
        self.assertNotIn("`delivery-host`", delivery)
        self.assertIn("Public and private repositories follow the same checks", rule)
        self.assertNotIn("repository-bound host", self.source("rules/contract-git-branches.md"))

    def test_verified_child_routes_execution_ambiguities_without_weakening_the_standalone_gate(self) -> None:
        stack = self.source("workflows/spec-run.md")
        self.assertIn("Standalone: stop at the class-B gate", stack)
        self.assertIn("Verified delivery: route class-B questions to the parent", stack)

    def test_delivery_child_applies_its_exceptions_before_ordinary_preflight(self) -> None:
        stack = self.source("workflows/spec-run.md")
        preflight = stack.split("## Step 0 — Preflight and resume\n", 1)[1].split("2. Run", 1)[0]
        self.assertLess(preflight.index("reviewed-draft admission"), preflight.index("1. Resolve"))
        branches = self.source("rules/contract-git-branches.md")
        self.assertIn("A verified delivery child applies its reviewed-draft admission", branches)
        self.assertIn("use the permitted GitHub route in place of CLI authentication", branches)


if __name__ == "__main__":
    unittest.main()
