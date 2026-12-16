## Goal
Every unit that the baseline run needs passes under both reference interpreters: the controller helper imports and runs under Python 3.11 and later, the lint suite passes 10 consecutive runs under full CPU contention, and each prerequisite change carries DM-5 before/after evidence.

## Context
- type: composite
- children: T-04a, T-04b, T-04c
- Dependencies: T-01 (runner for the integrated check), T-03 (DM-5 records for the review evidence).
- Constraints: REQ-20 requires these prerequisite changes to land before the coverage baseline and each review record to show the default validator's DM-5 records and the affected suite's test count before and after, equal apart from added results; no test is weakened (REQ-63).
- Reason: two independent repairs, each with its own criteria cluster, that jointly make the baseline run possible.

Off-limits: inherited task Off-limits; any suite or helper change outside the two named defects; the contract validator and `tests/`.

## Scope
- **In scope:** the two repairs and their joint verification through the runner.
- **Out of scope:** the profile and baseline (T-05).
- **Target files:** union of T-04a and T-04b target files.

## Steps
See children: T-04a (controller helper under Python 3.11 and later), T-04b (lint suite under CPU contention).

## Acceptance Criteria
- `bash scripts/run-tests.sh --sequential --only controller-step,lint-instructions-suite --report-dir <new>` exits 0 with both units `pass` once with `ORCHESTRAIL_TEST_PYTHON` naming the CPython 3.12.16 virtual environment and once naming the CPython 3.14 virtual environment.
- The review records of the T-03, T-04a and T-04b changes each hold the default validator's DM-5 records before and after the change and the affected suite's test count before and after, and each pair is equal apart from added results.

## Test Plan
- **Level:** integration (executed by `/composite-validation` through the runner under both interpreters and by inspection of the recorded evidence files).
- **Scenarios:**
  - Two-interpreter runner check → exit 0, both units `pass`, reports name the interpreter used.
  - Evidence check → DM-5 before/after files and counts exist for each change and differ only by added results.
- **Edge cases:** a scratchpad virtual environment that was wiped (recreated per spec A-35 before the check).
