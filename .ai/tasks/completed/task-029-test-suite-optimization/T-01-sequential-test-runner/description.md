## Goal
`bash scripts/run-tests.sh --sequential` runs every unit of a validated test-set definition once, with process isolation, per-unit statuses, coverage records, host facts and a ceiling verdict, and writes the C-3 stdout block and a DM-3 report.

## Context
- type: composite
- children: T-01a, T-01b, T-01c, T-01d, T-01e
- Dependencies: none (first work of the task).
- Constraints: Python 3.11+ standard library and Linux `/proc` only (spec C-1, A-15); the runner is standalone under `scripts/`, outside the frozen validator inventory (A-12, ADR-0029 Decision 3); fixture runs execute in their own temporary git checkouts with the `ORCHESTRAIL_TEST_*` variables removed unless a fixture sets them (spec Acceptance Criteria preamble); the runner writes only its run directory and lock (G5).
- Reason: the runner has five independently testable components (definition, bootstrap, execution and reporting, process ownership, ceiling and host facts) with separate criteria clusters; the composite owns their integration.

Off-limits: `scripts/sync.sh`; the runbook `test:`/`lint:`/`build:` keys; parallel scheduling and sharding (T-06); coverage baseline tooling (T-02); any change to the contract validator, `tests/` or existing suites; third-party dependencies; retries; planning identifiers in product content.

## Scope
- **In scope:** the launcher, engine and bootstrap of the sequential runner and their fixture suite; integration of the five children into one end-to-end sequential test run.
- **Out of scope:** `--jobs`, slots, exclusivity, resources, memory admission and sharding (T-06); `--static-inventory`, `--write-baseline`, `--compare-coverage` and automatic comparison (T-02); validator changes (T-03, T-07).
- **Target files:** `scripts/run-tests.sh`, `scripts/run-tests.py`, `scripts/run_tests_unit.py`, `scripts/test-set.json`, `scripts/check-run-tests.py`.

## Steps
See children: T-01a (test-set definition, launcher and completeness guard), T-01b (unit bootstrap), T-01c (sequential execution and reporting), T-01d (process ownership and watchdogs), T-01e (wall clock, host facts, conditions and ceiling verdicts).

## Acceptance Criteria
- A fixture test set holding a `check` unit, a `unittest` unit run through the bootstrap and a `validator` stub writing DM-5 records and a group log, run with `bash scripts/run-tests.sh --sequential --report-dir <new>`, exits 0; its `report.json` validates against DM-3 with `mode` `sequential`, one coverage record per test, `validator_groups` inner counts, a complete `host` object and `ceiling` `{verdict: not-enforced, reason: sequential-fallback}`; stdout matches the C-3 grammar with the `Report:` path equal to that file.
- On the real repository, `bash scripts/run-tests.sh --sequential --only spec-draft-contract,measure-context,repo-set --report-dir <new>` exits 0 with three `[PASS]` lines in test-set order, verdict `not-applicable (partial-selection)`, and the run directory contains only the DM-2 layout.
- `bash scripts/run-tests.sh --list` on the real repository prints exactly the ids U-01–U-19 of C-7 in order, and `python3 -I scripts/check-run-tests.py` passes under CPython 3.12.16 and 3.14.

## Test Plan
- **Level:** integration (executed by `/composite-validation` across the children's outputs).
- **Scenarios:**
  - Fixture end-to-end sequential run → exit 0, DM-3-valid report, coverage, host and `not-enforced` verdict consistent with stdout.
  - Real-repository partial run of three fast units → exit 0, three ordered pass lines, `partial-selection` verdict.
  - `--list` and the fixture suite under both reference interpreters → exact C-7 ids; suite exit 0.
- **Edge cases:** integration between bootstrap records and coverage records; report and stdout agreement; interpreter differences (3.12 vs 3.14).
