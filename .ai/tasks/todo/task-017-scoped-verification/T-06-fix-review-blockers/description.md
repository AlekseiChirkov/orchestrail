# Enforce current review evidence at every acceptance boundary

## Goal

Block stale task decisions, preserve confirmed composite blockers, and require verified reuse authorization when publishing a previously referenced receipt.

## Context

- Dependencies: T-05.
- The independent contract check reproduced stale full and quick review sections accepted by the machine reader, stale approval readiness in secondary entry points, loss of a stopped composite delta, and reuse of a receipt published without opt-in.
- The owner directed immediate repair. Task validation and pull request readiness remain paused through the repair.

## Scope

- **In scope:** Existing completion reader, shared approval entry point, coordinator review and stopped composite updates, and reused receipt eligibility during final record publication.
- **Out of scope:** New lifecycle statuses, generic delta-policy expansion, recovery scheduling, any success treatment of incomplete evidence, and other changes under `tests/` beyond the approved dependency fingerprints and seal.
- **Target files:** scripts/finalization_evidence.py, scripts/scoped_verification_engine.py, scripts/check-scoped-verification.py, workflows/spec-run.md, workflows/composite-validation.md, workflows/validation-execute-fixes.md, rules/contract-orchestration-state.md, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py.

## Steps

1. Exercise stale and blocked task section acceptance in both flows and the shared approval path.
2. Verify the failed composite handoff and previously referenced receipt eligibility at publication.
3. Restore the existing downstream stops and enforce the limited stopped-update path and receipt eligibility without creating side effects.
4. Re-run independent review and the release suite against the repaired stack.

## Acceptance Criteria

- Full and quick machine completion reject a first-body-line blocked or stale verification marker, and all users of shared approval readiness stop before relying on stale approvals.
- An independently verified incomplete composite check writes only its in-progress status, blocker and final blocked notes entry. No review verdict, success delta or completion transaction is accepted from it.
- A previously referenced receipt can support a new record only when its reuse remains eligible. A fresh check outcome can still be referenced when reuse is disabled or refused.

## Test Plan

- **Level:** contract and integration.
- **Scenarios:** Stale and blocked sections in both flow tiers, the shared approval entry point, exact allowed fields for a stopped composite, and fresh versus previously referenced receipts with opt-in or conflicting results.
- **Edge cases:** Fail closed on missing evidence, keep original scenario assertions, and preserve exact local source guard dependency scope.
