## Goal
Require strict plan verification through both existing mandatory execution paths while preserving pinned workflow bytes.

## Context
- Dependencies: T-06. Approved issue 1. Three existing source classifications pin execution entry bytes.
- Constraints: Preserve all frozen validator inputs and strengthen the standalone suite to check both load paths.
- Purpose: Resolve compatibility without changing authorization, triggering extra checks on legacy plans or weakening the gate.

## Scope
- **In scope:** Initial full execution control and direct entry compatibility.
- **Out of scope:** Validator inventory, pricing, parallel execution and unrelated routing.
- **Target files:** rules/contract-execution-control.md, workflows/spec-run.md, workflows/execution-execute.md, scripts/check-decomposition.py

## Steps
1. Assert both entry points require shared execution control and the verification protocol before branching.
2. Restore the two workflow files from the reviewed base exactly.
3. Require the same check on fresh, resumed and standalone initial execution through the existing mandatory rule.

## Acceptance Criteria
- Both pinned files are exact, each requires the execution control rule, and all batch, standalone, preservation and strict initial rules still apply.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - Given the shipped source guard, both protected workflows match their original dependencies and source validation passes.
  - Given a new plan, direct and delegated replay and started-record checks precede initial execution, including empty batches.
- **Edge cases:** A completed legacy plan skips the new check. A provisional interface blocks initial execution.
