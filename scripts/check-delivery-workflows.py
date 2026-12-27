#!/usr/bin/env python3
"""Check that delivery mode and its stops are wired into the shipped workflows."""

import ast
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parent.parent


RECOVERY_RULE = "rules/contract-delivery-recovery.md"


def unsafe_git(words):
    if "stash" in words:
        return True
    if "config" not in words:
        return False
    tail = words[words.index("config") + 1:]
    if any(x.startswith(("--unset", "--remove-section", "--rename-section", "--edit")) for x in tail):
        return True
    if not tail or any(x.startswith(("--get", "--list", "--show-origin")) or x in ("-l", "get", "list") for x in tail):
        return False
    keys = [x for x in tail if not x.startswith("-")]
    return len(keys) > 1 and not re.fullmatch(r"branch\..+\.(remote|merge)", keys[0])


class WorkspaceContracts(unittest.TestCase):
    def test_workspace_entry_and_handoffs(self):
        for name in ("spec-run", "spec-draft", "bugfix", "deliver-spec"):
            text = (ROOT / f"workflows/{name}.md").read_text()
            for flag in ("--in-place", "--provision"):
                self.assertIn(flag, text, name)
        for name in ("atomic-execution-finalize", "discovery-finalize", "execution-finalize", "validation-finalize", "bugfix", "finalization"):
            text = (ROOT / f"workflows/{name}.md").read_text()
            self.assertIn("knowledge-deltas.json", text, name)
        text = (ROOT / "workflows/deliver-spec.md").read_text()
        self.assertIn("first closure on the pinned tip", text)
        self.assertIn("publish the replacement before closing", text)
        for action in ("acquire-integration", "release-integration", "replan-merge", "rebuild-closure",
                       "closure-step", "accept-closure-review", "accept-superseded-closure", "--cleanup"):
            self.assertIn(action, text)

    def test_workspace_refusal_identifies_unsupported_layout(self):
        text = (ROOT / "scripts/delivery_workspace.py").read_text()
        self.assertIn("submodule or separate Git directory", text)

    def test_number_reservations_have_one_authority(self):
        for name, kind in (("adr-new", "adr"), ("validation-finalize", "adr"),
                           ("spec-draft", "spec"), ("bugfix", "bugfix")):
            with self.subTest(name=name):
                text = (ROOT / f"workflows/{name}.md").read_text()
                self.assertIn(f"--allocate {kind}", text)
                self.assertNotRegex(text, r"highest filename|next number across todo|next unused numeric prefix")

    def test_git_mutations(self):
        for bad in ("git stash push", "git config --local user.name someone", "git config --unset remote.origin.url"):
            self.assertTrue(unsafe_git(bad.split()))
        for path in [*ROOT.glob("workflows/*.md"), *ROOT.glob("scripts/*.sh"), *ROOT.glob("scripts/*.py")]:
            if path.name.startswith(("check-", "test-", "validate-contracts.")):
                continue
            text = path.read_text()
            if path.suffix == ".py":
                for node in ast.walk(ast.parse(text)):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id.startswith("git"):
                        args = node.args[1:]
                    elif isinstance(node, (ast.Tuple, ast.List)) and node.elts and getattr(node.elts[0], "value", None) == "git":
                        args = node.elts[1:]
                    else:
                        continue
                    words = [a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else "?" for a in args]
                    self.assertFalse(unsafe_git(words), (path, node.lineno, words))
            else:
                for command in re.findall(r"\bgit\s+(?:-[^\s]+[ \t]+\S+[ \t]+)*(?:stash|config)\b[^\n|;&\x60]*", text):
                    self.assertFalse(unsafe_git(command.split()), (path, command))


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
        self.assertIn("**The orchestrator never merges a PR.**", policy)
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


    def recovery_section(self) -> str:
        rule = self.source(RECOVERY_RULE)
        self.assertIn("## Recovery and abandonment", rule)
        return rule.split("## Recovery and abandonment\n", 1)[1].split("\n## ", 1)[0]

    def test_recovery_rule_is_split_out_registered_and_pointed_to(self) -> None:
        delivery = self.source("rules/contract-delivery.md")
        self.assertNotIn("## Recovery and abandonment", delivery)
        self.assertIn("contract-delivery-recovery", delivery)
        self.assertLessEqual(len(delivery.split()), 700)
        workflow = self.source("workflows/deliver-spec.md")
        loads = workflow.split("---", 2)[1]
        self.assertIn("    - path: " + RECOVERY_RULE, loads)
        self.assertIn("contract-delivery-recovery → ## Recovery and abandonment", workflow)
        front = self.source(RECOVERY_RULE).split("---", 2)[1]
        self.assertIn("\ndescription: ", front)
        self.assertIn("\nload: on-demand\n", front)

    def test_recovery_needs_live_owner_authorization_naming_the_prior_record(self) -> None:
        section = self.recovery_section()
        self.assertIn("A new delivery request alone does not authorize", section)
        self.assertIn("live owner authorization", section)
        self.assertIn("names the prior record", section)
        self.assertIn("scoped child handoffs", section)
        self.assertIn("record digest", section)
        self.assertIn("excluding other writers", section)

    def test_abandonment_needs_confirmation_and_reason_and_is_never_complete(self) -> None:
        section = self.recovery_section()
        self.assertIn("explicit live confirmation", section)
        self.assertIn("nonempty reason", section)
        self.assertIn("A journal assertion alone", section)
        self.assertIn("unresolved provider effect", section)
        self.assertIn("never complete", section)
        self.assertIn("without a new confirmation", section)
        self.assertIn("fresh confirmation", section)

    def test_recovery_reports_blockers_before_binding_and_repeats_preflight(self) -> None:
        section = self.recovery_section()
        self.assertIn("before binding", section)
        self.assertIn("identity, target, stage, intent and provider-effect status", section)
        self.assertIn("repeats preflight", section)
        self.assertIn("unmet evidence and next action", section)

    def test_guard_discovers_blockers_before_binding_and_points_to_the_rule(self) -> None:
        workflow = self.source("workflows/deliver-spec.md")
        guard = workflow.split("## Guard\n", 1)[1].split("\n## Stage 1", 1)[0]
        self.assertIn("contract-delivery-recovery → ## Recovery and abandonment", guard)
        self.assertIn("--inspect", guard)
        self.assertIn("--recover", guard)
        self.assertIn("before binding", guard)
        self.assertIn("--resume", guard)
        self.assertLess(guard.index("--inspect"), guard.index("--resume"))
        self.assertNotIn("nonempty reason", workflow)
        self.assertNotIn("record digest", workflow)


    def test_guard_repeats_the_original_request_in_its_own_form(self) -> None:
        workflow = self.source("workflows/deliver-spec.md")
        guard = workflow.split("## Guard\n", 1)[1].split("\n## Stage 1", 1)[0]
        self.assertIn("its own form", guard)
        self.assertNotIn("repeat the original request with `--resume`", guard)

    def test_guard_recovery_names_binding_arguments_and_the_abandon_action(self) -> None:
        workflow = self.source("workflows/deliver-spec.md")
        guard = workflow.split("## Guard\n", 1)[1].split("\n## Stage 1", 1)[0]
        self.assertIn("binding arguments", guard)
        self.assertIn("`abandon` action", guard)

    def test_a_receipt_is_never_authority_for_recovery(self) -> None:
        self.assertIn("a receipt is never authority", self.recovery_section())


class RecoveryRecordTests(unittest.TestCase):
    """Smoke level: the recovery and abandonment decision and its interface are recorded and indexed."""

    ADR = "0050-delivery-recovery-and-abandonment.md"

    def source(self, relative: str) -> str:
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_the_decision_record_has_required_sections_and_one_index_line(self) -> None:
        body = self.source(f".ai/adr/{self.ADR}")
        for heading in ("Status", "Context", "Decision", "Alternatives", "Consequences"):
            with self.subTest(heading=heading):
                self.assertRegex(body, rf"(?m)^## {heading}\s*$")
        for needle in ("recovery lease", "abandon", "never complete", "distinct run", "live"):
            with self.subTest(needle=needle):
                self.assertIn(needle, body.lower())
        rows = [line for line in self.source(".ai/adr/index.md").splitlines() if self.ADR in line]
        self.assertEqual(len(rows), 1)
        self.assertRegex(rows[0], r"^\| 0050 \| .+ \| Accepted \| \d{4}-\d{2}-\d{2} \| \[")

    def test_architecture_documents_the_session_interface(self) -> None:
        text = self.source(".ai/memory/architecture.md")
        for needle in ("--inspect", "--recover", "abandonment", "RecoveryLease", "record digest"):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)

    def test_runbook_documents_the_operator_procedure(self) -> None:
        text = self.source(".ai/context/runbook.md")
        section = text[text.index("### Recover or abandon a blocked delivery"):]
        for needle in ("--inspect", "--recover", "--run", "authorization", "confirmation", "recheck",
                       "provider outcome", "unknown"):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)


if __name__ == "__main__":
    unittest.main()
