## Goal
Resolve membership and inherited dependencies. Project stable order and diagnose cycles. Persist selection and protect state fields. Compare legacy selection and fallback fixtures.

## Context
- Dependencies: —. Apply the reviewed source specification and the contract for permanent stack order.
- Exclusive resources: none
- Constraints: Preserve old tasks and existing refusal paths. Keep writes with the root and use disposable Git fixtures.
- Purpose: Verify permanent stack order independently before advancing the stack.

## Scope
- **In scope:** Resolve membership and inherited dependencies. Project stable order and diagnose cycles. Persist selection and protect state fields. Compare legacy selection and fallback fixtures. Include necessary companion modules and fixtures within this boundary.
- **Out of scope:** Parallel scheduling, live fixture publication and branch migration.
- **Target files:** scripts/composite_stack.py, scripts/check-composite-run.py, scripts/check-composite-branch-model.sh, rules/contract-state-layout.md, rules/contract-state-progress.md, rules/contract-state-files.md, workflows/spec-run.md

## Steps
1. Resolve membership and inherited dependencies.
2. Project stable order and diagnose cycles.
3. Persist selection and protect state fields.
4. Compare legacy selection and fallback fixtures.

## Acceptance Criteria
- Verify permanent stack order for the assigned scenarios and interface obligations below. (covers: AC-11, AC-28, interface:stack-order)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-11 (REQ-16, REQ-68) [C][H] Given the changed `rules/contract-state-layout.md` and `workflows/spec-run.md`, then the first contains the anchored line `branch_model: per-leaf | per-composite` and the sentence "A missing `branch_model:` reads as `per-leaf` when any block records `branch:`", and the second contains "Never change an existing `branch_model:` value." A legacy full-flow fixture with two leaf branches, the second a composite child under the legacy model, retains candidate order, open PR readiness and the integrated Finalization action plan for explicit `per-leaf` and absent `branch_model:`. Compare those outputs with the fixture's existing reader output before implementation.
  - AC-28 (REQ-44) [C] Given the changed `workflows/spec-run.md`, then it contains the REQ-44 stop message verbatim before any branch creation step.
  - stack-order — Ordered units have one permanent owner per leaf and retain explicit internal dependencies.
