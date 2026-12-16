## Goal
The runner can inventory every test statically, write a DM-4 coverage baseline from a passing sequential report, compare any report against it with approved changes and DM-7 relaxation, compare automatically after every full run (exit 6 on loss), and guard the baseline's committed history.

## Context
- type: composite
- children: T-02a, T-02b
- Dependencies: T-01 (reports, coverage records, host conditions).
- Constraints: static inventory parses with `ast` and never imports or runs a test file; identity forms and skip markers exactly as DM-4; approved-change rules exactly as REQ-22 (owner for `removed`, `skipped`, `count-reduced`, `unit-removed`; independent review plus `replacements` for `renamed`, `clock-injected`; `reduced-scale` by either with an existing `evidence` path); history read only with read-only git.
- Reason: two independently testable components (static inventory; baseline/comparison/history) whose integration is the coverage invariant.

Off-limits: inherited from T-01; writing the real `scripts/test-coverage-baseline.json` or `scripts/test-conditions.json` (T-05); any change to existing suites, `tests/` or the validator.

## Scope
- **In scope:** `--static-inventory`, `--write-baseline REPORT OUTPUT [--previous BASELINE]`, `--compare-coverage BASELINE REPORT`, automatic comparison after a full run (REQ-62), the REQ-65 history check in `scripts/check-run-tests.py`, and their integration.
- **Out of scope:** the real baseline and conditions files (T-05); sharded-run comparison (T-06 re-runs AC-20's `--jobs 3` clause).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
See children: T-02a (static test inventory), T-02b (baseline writing, comparison and history guard).

## Acceptance Criteria
- In a fixture repository: a sequential run of its clean `HEAD` followed by `--write-baseline` produces a DM-4 file whose `static` equals `--static-inventory` on the same tree; a full run with that baseline committed exits 0 with `coverage_comparison.violations` empty; after one test is turned into a skip and committed, the next full run exits 6 with its `COVERAGE <unit> <identity> newly-skipped` line, and `--only` runs no comparison.
- On the real repository, `bash scripts/run-tests.sh --static-inventory` exits 0 without creating any marker or `__pycache__` file from test sources and lists identities for every Python unit source and every quoted unittest here-document in top-level `tests/*.sh`.

## Test Plan
- **Level:** integration (executed by `/composite-validation` across both children in fixture repositories and on the real tree).
- **Scenarios:**
  - Fixture baseline cycle → static equality, exit 0, then exit 6 with the violation line; `--only` without comparison.
  - Real-tree static inventory → exit 0, no test executed, identities present for each Python unit source and here-document.
- **Edge cases:** baseline file present but invalid (exit 2 path through the comparison); environment conditions differing between baseline and run.
