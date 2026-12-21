## Goal
Implement exact local deletion proof. Verify denial cases and independent cleanup paths. Align enforcement vocabulary and companion pins. Run hook and inventory regressions.

## Context
- Dependencies: T-02. Apply the reviewed source specification and the contract for verified child cleanup.
- Exclusive resources: none
- Constraints: Preserve old tasks and existing refusal paths. Keep writes with the root and use disposable Git fixtures.
- Purpose: Verify verified child cleanup independently before advancing the stack.

## Scope
- **In scope:** Implement exact local deletion proof. Verify denial cases and independent cleanup paths. Align enforcement vocabulary and companion pins. Run hook and inventory regressions. Include necessary companion modules and fixtures within this boundary.
- **Out of scope:** Parallel scheduling, live fixture publication and branch migration.
- **Target files:** hooks/git_rails.py, tests/git-rails.sh, scripts/check-composite-run.py, rules/contract-git-flow.md, rules/contract-git-enforcement.md, rules/contract-git-finalization.md, scripts/validate-contracts.sh, scripts/check-context-tiering.py, scripts/check-finalization-safety.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json

## Steps
1. Implement exact local deletion proof.
2. Verify denial cases and independent cleanup paths.
3. Align enforcement vocabulary and companion pins.
4. Run hook and inventory regressions.

## Acceptance Criteria
- Verify verified child cleanup for the assigned scenarios and interface obligations below. (covers: AC-23, interface:child-attempt)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-23 (REQ-31, REQ-32) [H][G] Given a disposable registered project and a valid journal, when the hook evaluates `git update-ref -d refs/heads/<child> <tip>` for an `accepted`, merged, not-checked-out child, then it allows; each single violation of C-4 checks 1–8 (including `git branch -d` without a Finalization grant, extra flags, a symbolic ref, a wrong expected SHA, a duplicate attempt in a second journal, an unusable journal file, different merge parents, a protected branch or a checked-out branch) keeps the original ask/deny on R22/R23; the replaced default-verifier test passes; and `reconcile` returns `none` for an `accepted` attempt whose `cleanup.failure` is set; and [C] `workflows/spec-run.md` contains "Set the attempt `cleaned` when the child ref no longer exists after the deletion, also after an owner-approved ask; otherwise keep the branch and record the reason once." In a textual-only harness without owner approval, the ref stays present, `owner-approval-unavailable` is recorded and no deletion command runs.
  - child-attempt — The task-bound journal ties each temporary ref to one attempt, expected tip, merge parents, tree and checked outcome.
