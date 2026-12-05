# T-05a — Unit bootstrap keeps the program file absolute

## Goal
A unittest program run through `scripts/run_tests_unit.py` sees the same absolute `__file__` as under direct execution, so suites that resolve sibling helpers from `__file__` after changing the working directory pass under the runner.

## Context
- Dependencies: T-04 (reviewed). Runs on the shared branch `docs/test-suite-baseline-profile` before the baseline candidate; T-05 resumes after it.
- Cause: `scripts/run_tests_unit.py` passes the relative unit source to `runpy.run_path`, so `__file__` stays relative; `scripts/check-phase-finalize.py:20` builds `HELPER = Path(__file__).with_name('phase-finalize.py')` and a fixture runs it with `cwd` set to the fixture root, which fails (`can't open file '<fixture>/scripts/phase-finalize.py'`). Direct execution gives an absolute `__file__`. Found by the first sequential profile run (T-05 attempt 1).
- Keep unchanged: `sys.argv[0]` (the source as written), coverage identities and shard digests (computed from the source as written), `sys.path[0]` rules.

Off-limits: inherited task Off-limits; any change to unit sources other than the runner suite; changing identities.

## Scope
- **Target files:** scripts/run_tests_unit.py, scripts/check-run-tests.py.

## Steps
1. Add a fixture test that runs a program which records `__file__`, changes `cwd`, and resolves a sibling path, directly and through the bootstrap (no flag, `-I`, `-P`); observe RED.
2. Pass the absolute source path to `runpy.run_path` while keeping `sys.argv[0]` and identities.
3. Run the runner suite under 3.12.16 and 3.14 and the real `finalization-coordinator` unit through `run-tests.sh --only`.

## Acceptance Criteria
- The new fixture fails before the fix and passes after it; `__file__` under the bootstrap equals direct execution's absolute path; `sys.argv[0]`, coverage identities and shard selection are unchanged (existing tests stay green).
- `bash scripts/run-tests.sh --sequential --only finalization-coordinator` exits 0 under the 3.12.16 and 3.14 venvs.

## Test Plan
- **Level:** integration (real interpreter subprocesses).
- **Edge cases:** source given with `./` prefix; `-I` and `-P` flags.
