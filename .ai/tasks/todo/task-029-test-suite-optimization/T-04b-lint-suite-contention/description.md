## Goal
`python3 -I scripts/check-lint-instructions.py` passes 10 consecutive runs while one CPU-bound busy loop per usable CPU runs, and any failure found on the way is fixed only after a committed reproduction that fails for its identified cause.

## Context
- Dependencies: T-03 (DM-5 records for the before/after evidence), T-04a (sequential stack order only).
- Constraints: spec 016's follow-up already replaced the 15 s whole-repository limit with the 120 s hang guard `CHECKER_TIMEOUT` (`scripts/check-lint-instructions.py:19–22`); the 2 s and 5 s subprocess timeouts remain and are the suspected contention points; watchdogs stay watchdogs (ADR-0020) and may be raised only as hang guards, never removed; busy loops are `python3 -c 'while True: pass'`, one per usable CPU, started and stopped by the test harness, and this stress is a heavy run that must not overlap any other heavy suite.
- Reason: one suite's contention behaviour with one criteria cluster (AC-44); its outcome is conditional (no change when all runs pass).

Off-limits: inherited task Off-limits; retries; removing or loosening an assertion; changing `scripts/lint-instructions.py` semantics.

## Scope
- **In scope:** the 10-run loaded stress on this revision; on any failure, root-cause analysis, a committed failing reproduction for that cause, then the fix; REQ-20 evidence (suite test counts and, when the suite changes, DM-5 before/after).
- **Out of scope:** the repeat of the stress on the delivery revision (T-09b records it).
- **Target files:** `scripts/check-lint-instructions.py` (only when a run fails), `docs/analysis/<date>-test-suite-prerequisite-results/` (stress and evidence records).

## Steps
1. Start one busy loop per usable CPU and run `python3 -I scripts/check-lint-instructions.py` 10 times in a row under CPython 3.12.16, recording exit status, duration and any failing test of each run; stop the busy loops.
2. If all 10 pass: record the evidence, record `atomic-tests: n-a` with the REQ-51 justification (no failure, no behaviour change), and finish.
3. If a run fails: identify the cause from the failing test and its timeout or race; commit a reproduction that fails for that cause (for example a test that runs the affected check under injected contention or a shortened clock that crosses the same boundary).
4. Fix the cause without weakening assertions (for example raising a hang guard per ADR-0020 or removing a timing dependency), and verify the reproduction passes.
5. Repeat the 10-run loaded stress until all 10 pass; record the suite test counts and, when the suite changed, DM-5 before/after from one default validator run alone on the host.

## Acceptance Criteria
- AC-44: with one `python3 -c 'while True: pass'` process per usable CPU running, 10 consecutive runs of `python3 -I scripts/check-lint-instructions.py` all exit 0, recorded with their durations.
- When any loaded run failed before the change, the branch history contains a commit with a reproduction that fails for the recorded cause, earlier than the commit that fixes it, and the suite's test count after the change is at least its count before.

## Test Plan
- **Level:** integration (real suite under real CPU contention); `none` for the no-failure outcome, justified because REQ-51 requires a reproduction and change only when a run fails and the leaf then adds no behaviour.
- **Scenarios:**
  - Loaded stress → 10/10 exit 0 recorded.
  - Failure path → reproduction committed and RED for the recorded cause; GREEN after the fix; stress 10/10.
- **Edge cases:** failures that appear only on 3.14; busy loops left running after a harness crash (harness kills them in a `finally`); memory pressure rather than CPU contention as the cause.
