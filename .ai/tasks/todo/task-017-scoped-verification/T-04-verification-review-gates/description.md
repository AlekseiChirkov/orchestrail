# Apply verification across review workflows

## Goal

Each active review route loads or cites the specified contract, performs its required checks before semantic review and retains the appropriate existing verdict and TDD gates.

## Context

- Dependencies: T-03.
- Constraints: Maintain Python standard-library portability, exact provenance and the existing review gates.
- Reason: Instruction sources and independent contract cases only. Preserve frozen validator checks and existing GREEN, critical-failure, verdict, issue and composite trigger contracts.

## Scope

- **In scope:** Instruction sources and independent contract cases only. Preserve frozen validator checks and existing GREEN, critical-failure, verdict, issue and composite trigger contracts.
- **Out of scope:** A new checker, policy or schema outside the accepted scoped-verification specification.
- **Target files:** rules/contract-verification.md, rules/contract-orchestration-roles.md, rules/contract-orchestration-state.md, workflows/spec-run.md, workflows/atomic-validation.md, workflows/atomic-validation-check.md, workflows/atomic-validation-propose.md, workflows/atomic-validation-close.md, workflows/composite-validation.md, workflows/validation.md, workflows/validation-contract.md, workflows/validation-review.md, workflows/validation-issues.md, workflows/validation-create-fixes.md, workflows/validation-execute-fixes.md, workflows/validation-finalize.md, templates/.ai/context/runbook.md, scripts/check-capture-output.py, scripts/check-scoped-verification.py.
- **Source acceptance coverage:** AC-03, AC-18, AC-19, AC-20, AC-21, AC-25, AC-28, AC-35, AC-36, AC-37, AC-41, AC-42, AC-43, AC-46, AC-47, AC-50. Verify each part that belongs to this leaf; verify shared cases end to end when its consumers are present.

## Steps

1. Define the on-demand verification rule with the specified portable check, handoff, fallback and mutation procedure.
2. Wire the leaf, task and composite reviews to the canonical procedure while preserving existing audit and stop ordering.
3. Enforce stale-state and fix-execution gates, coordinate record ownership and align the capture-output suite.

## Acceptance Criteria

- Each active review route loads or cites the specified contract, performs its required checks before semantic review and retains the appropriate existing verdict and TDD gates.
- A blocked or stale verification result prevents issue decisions, fix execution and finalization until the proper writer refreshes the state.
- The capture suite and scoped contract suite assert the replacement instructions, check freshness, and record ownership.

## Test Plan

- **Level:** contract.
- **Scenarios:**
  - Each active review route loads or cites the specified contract, performs its required checks before semantic review and retains the appropriate existing verdict and TDD gates.
  - A blocked or stale verification result prevents issue decisions, fix execution and finalization until the proper writer refreshes the state.
  - The capture suite and scoped contract suite assert the replacement instructions, check freshness, and record ownership.
- **Edge cases:** Empty or invalid inputs, changed evidence, failure recovery and stable existing behavior within this leaf.
