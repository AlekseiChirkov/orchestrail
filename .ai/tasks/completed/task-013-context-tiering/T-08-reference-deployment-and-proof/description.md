# Deploy reference skills and verify the measured reduction

## Goal

Deploy reference skills and verify the measured reduction for the instruction-tiering delivery.

## Context

- Dependencies: T-07.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Deploy reference skills and verify the measured reduction.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** scripts/deploy-skills.py, scripts/check-deploy-skills.py, scripts/sync.sh, scripts/check-context-tiering.py, tests/fixtures/validator-runtime/*, tests/validator-runtime-oracle.py, docs/analysis/*, docs/README.md, scripts/README.md, docs/USAGE.md.

## Steps

1. Freeze deployment, ownership and before-side-effects failure scenarios.
2. Integrate reference skill deployment and the shared verification gate.
3. Record honest measurements, validator and golden-run outcomes, rollback and operational guidance.

## Acceptance Criteria

- Installed references match source bytes, carry ownership, and fail closed on conflict. Gate failure precedes any provider or hook write in both deployment modes (AC-05a/b, AC-07).
- Exact-file comparisons for both workflows and harnesses meet the target against the only baseline; all frozen and standalone offline contracts pass and the delivery records are present (AC-03, AC-05c/d/e, AC-20, AC-23).

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - Installed references match source bytes, carry ownership, and fail closed on conflict. Gate failure precedes any provider or hook write in both deployment modes (AC-05a/b, AC-07).
  - Exact-file comparisons for both workflows and harnesses meet the target against the only baseline; all frozen and standalone offline contracts pass and the delivery records are present (AC-03, AC-05c/d/e, AC-20, AC-23).
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
