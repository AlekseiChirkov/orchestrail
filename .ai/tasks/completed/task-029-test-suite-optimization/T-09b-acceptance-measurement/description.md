## Goal
`docs/analysis/<date>-test-suite-acceptance.md` records, for the delivery revision, three consecutive qualifying runs within 900 s with no coverage violation under each reference interpreter, together with the AC-55 validator equivalence runs, the AC-44 stress runs, the AC-43 trace check, AC-46 interpreter evidence and the NFR-05 overhead measurement — or the run stops with the documented cause.

## Context
- Dependencies: T-09a (documentation complete, so the measured revision is the delivery tree).
- Constraints: AC-48's procedure exactly — a fresh worktree of the delivery revision on the owner's machine; the CPython 3.12.16 series first (`ORCHESTRAIL_TEST_PYTHON` naming the 3.12.16 virtual environment with `pytest`, `MISE_PYTHON_VERSION=3.12.16`), then the CPython 3.14 series (virtual environment from `/usr/bin/python3.14` with the same packages, `MISE_PYTHON_VERSION` unset); before each attempt `find . -name __pycache__ -prune -exec rm -rf {} +` and the `/proc/loadavg` wait; `/usr/bin/time -v bash scripts/run-tests.sh --report-dir <new directory>`; every attempt recorded with its interpreter, qualifying or not; a non-qualifying attempt does not count; a qualifying attempt that fails or exceeds invalidates the revision, and acceptance restarts with both series on a later revision that records the cause and its fix (a fix is a separate test-first change); nothing else heavy runs on the host; the record commit changes documentation and evidence only.
- Reason: one component (acceptance evidence for the whole delivery) with one criteria cluster (AC-48, AC-55, AC-44 record, AC-43, AC-46 record, AC-19 history, AC-53, NFR-05); it is decision point 3 of the run.

Off-limits: inherited task Off-limits; any code, test or definition change inside this leaf (a needed fix leaves the leaf and restarts acceptance); medians, retries or summing the two series.

## Scope
- **In scope:** the two acceptance series; the AC-55 runs (one-job and four-job default validator with timings and results); the AC-44 10-run stress under one busy loop per usable CPU; the AC-43 `strace -f -e trace=openat` check of U-07 across two consecutive `--report-dir` runs; the AC-46 interpreter runs; the AC-19 history check and AC-53 review-record check; the NFR-05 overhead run (20 synthetic units that exit at once); the record, its evidence files, its `docs/README.md` line and refreshed documented numbers when they differ.
- **Out of scope:** optimization changes (return to a fix and a new series instead).
- **Target files:** `docs/analysis/<date>-test-suite-acceptance.md`, `docs/analysis/<date>-test-suite-acceptance/` (reports, `/usr/bin/time -v` output, coverage comparisons, traces), `docs/README.md`, and the documented numbers in `.ai/context/runbook.md`, `scripts/README.md`, `docs/USAGE.md`, `docs/GOLDEN-RUNS.md` when they differ from the record.

## Steps
1. Record the delivery revision (40-hex) and confirm the tree is clean; no test is committed in this leaf (see Test Plan justification).
2. Create a fresh worktree of the delivery revision; verify both virtual environments (recreate per spec A-35 if wiped) hold the same packages and that every DM-7 condition evaluates equally in both.
3. Run the CPython 3.12.16 series by the AC-48 procedure until three consecutive qualifying attempts pass or a qualifying attempt fails; record every attempt.
4. Run the CPython 3.14 series the same way.
5. Run the AC-55 pair, the AC-44 stress, the AC-43 trace and the AC-46 interpreter checks, one at a time and never during a series.
6. Run the NFR-05 overhead measurement and the AC-19 history and AC-53 review-record checks over the delivery history.
7. Decision point 3: if a qualifying attempt failed or exceeded, stop, record the cause, and report whether a fix needs owner approval; otherwise write the record with every attempt, report path, `/usr/bin/time -v` output and coverage comparison, index it, refresh documented numbers that differ, and run the documentation test and one complete validator alone on the host.

## Acceptance Criteria
- AC-48: for each reference interpreter, three consecutive qualifying attempts each exit 0 with verdict `within` or `within-margin-warning`, empty `coverage_comparison.violations` and an "Elapsed (wall clock) time" ≤ 15:00.00, and every unit has the same status in all three; every attempt is recorded with its interpreter.
- AC-55: the one-job and four-job default validator runs on the delivery revision have identical stdout without `time_ms` lines and identical results files, and every acceptance group log yields inner counts; both runs are in the record.
- AC-44 / AC-43 / AC-46 (records): 10 of 10 loaded lint-suite runs exit 0; the second `--report-dir` run's U-07 opens no path under the first run's directory, every `clock-injected` real-time test passed in the AC-48 runs and every scale value equals its baseline or has a complete `reduced-scale` record; `controller-step.py version` exits 0 under 3.11, 3.12.16 and 3.14 and the controller suite passes under both reference interpreters.
- AC-19 (history) / AC-53 / NFR-05: the commit adding `scripts/test-coverage-baseline.json` precedes every later commit touching a unit source, `tests/` or the validator; every change that modified a test file has an independent review record containing the REQ-63 statement; the overhead (wall minus longest unit over 20 instant units) is recorded.

## Test Plan
- **Level:** none for the committed change (documentation and evidence only); the criteria are verified by the measurement tools' own outputs and by `/composite-validation` inspection.
- **Justification (Level none):** unit and integration are inapplicable because the leaf adds no code or behaviour; contract is inapplicable because no interface changes; smoke is inapplicable because any committed check of the record placed in a unit source would fail at the measured revision and thereby fail the acceptance runs themselves (U-18 is part of all tests), while the record is written only after those runs.
- **Scenarios:** one per criterion above, as listed in Steps 3–6, each producing a recorded evidence file that the composite validation re-checks against the delivery revision.
- **Edge cases:** a busy host or warm `__pycache__` (non-qualifying attempt, recorded); a scratchpad wipe between series (recreate environments, restart the affected series); a 3.14-only failure (invalidates the revision); a documentation-only follow-up after the measured revision.
