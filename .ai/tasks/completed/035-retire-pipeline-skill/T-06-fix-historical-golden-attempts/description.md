# Protect historical golden experiment writes

## Goal

Reject evaluation and usage attachment to an experiment whose stored plan contains executable retired units.

## Context

- Dependencies: T-05-fix-retired-skill-path-spelling.
- Reason: Independent task validation found an incomplete retirement boundary.

## Scope

In scope: the approved validation correction and its regression evidence.

Out of scope: unrelated authority, cleanup, live rollout, fixture history, and coverage reductions.

Target files: scripts/golden_runner.py, scripts/golden_evaluation.py, tests/golden-runs.py

## Steps

1. Reproduce the finding using isolated fixtures and observe the intended failures.
2. Correct the existing retirement boundary while preserving supported behavior.
3. Verify the regression, compatible prior behavior, and independent review.

## Acceptance Criteria

- Return retired-plan before either entry can write to a historical attempt or its ledger.
- Preserve compatible evaluation and usage attachment behavior and all historical input bytes.
- Keep ordinary offline read and derived reports available, with no adapter dispatch.

## Test Plan

- **Level:** integration
- **Scenarios:**
- Return retired-plan before either entry can write to a historical attempt or its ledger.
- Preserve compatible evaluation and usage attachment behavior and all historical input bytes.
- Keep ordinary offline read and derived reports available, with no adapter dispatch.
- **Edge cases:** ownership mismatch, persisted state, and repeat operation.
