# T-05c — Retired-name scan skips the coverage baseline

## Goal
The instruction lint's retired-name scan does not report the generated coverage baseline, whose runtime identities repeat validator check descriptions verbatim, so unit `lint-instructions` passes once the baseline exists.

## Context
- Dependencies: T-05b. Runs on the shared branch `docs/test-suite-baseline-profile` before the baseline candidate.
- Cause: `scripts/lint-instructions.py:604–641` (`check_active_references`) scans `scripts/**/*` for retired names. It already strips `check "<description>"` text in `scripts/validate-contracts.sh` (`CHECK_DESCRIPTION`) and skips `REFERENCE_EXCLUSIONS` (`scripts/lint-instructions.py:102`) and the frozen fixtures. The coverage baseline `scripts/test-coverage-baseline.json` (written by `run-tests.sh --write-baseline`, path fixed by `scripts/run-tests.py:164`) stores those same descriptions as runtime identities; at 42a2e29 that yields 197 `stale-name` findings (for example `Stale names: workflow-reference.`). Found by T-05 attempt 2 after the baseline was written.
- The exemption is for the generated data file only; hand-written files under `scripts/` stay scanned.

Off-limits: inherited task Off-limits; any change to the baseline format, to `scripts/run-tests.py` or to the validator; any other lint rule.

## Scope
- **Target files:** scripts/lint-instructions.py, scripts/check-lint-instructions.py.

## Steps
1. RED: in `scripts/check-lint-instructions.py`, a fixture repository whose `scripts/test-coverage-baseline.json` holds a runtime identity carrying a retired name produces no `stale-name` finding; a sibling fixture where the same line sits in another `scripts/` file still reports it. Observe the first fail.
2. Exclude `scripts/test-coverage-baseline.json` from the retired-name scan alongside the existing exclusions.
3. Run `scripts/check-lint-instructions.py` and `scripts/lint-instructions.py` on the tree under 3.12.16 and 3.14; then `lint-instructions` again against a tree holding the T-05 pending baseline (scratch copy of `scripts/test-coverage-baseline.json` from the scratchpad `t05/pending/`) and observe exit 0; one complete default validator ALONE with 0 failed.

## Acceptance Criteria
- Before the fix the new test fails because the baseline fixture reports `stale-name`; after it, the baseline fixture reports none and the control fixture in another `scripts/` file still reports the retired name.
- `lint-instructions` exits 0 on the tree with and without the pending coverage baseline present; one complete default validator run reports 0 failed.

## Test Plan
- **Level:** integration (the lint CLI against fixture repositories).
- **Edge cases:** a retired name in a non-identity field of the baseline (still exempt: the whole generated file is excluded); a similarly named file elsewhere (`scripts/sub/test-coverage-baseline.json`) stays scanned.
