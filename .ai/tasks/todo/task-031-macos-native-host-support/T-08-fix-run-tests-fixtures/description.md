## Goal
Every `scripts/check-run-tests.py` fixture checkout that copies `scripts/run-tests.sh` or
`scripts/validate-contracts.sh` also carries `scripts/physical-tmpdir.sh`, so the suite's Validator*
and runner classes pass on Linux again.

## Context
- Dependencies: T-07 (stack parent only).
- Constraints: Issue List #1 (critical, Off-limits REQ-13). `RUNNER_FILES` at
  `scripts/check-run-tests.py:108`, `ValidatorFixture.copy` at `:6456-6458`, `assemble_validator`
  at `:6423-6434`, `fixture_processes`/`process_table` at `:3103-3126`. Linux main: Validator*
  classes OK (36 tests); stack tip: failures=70, errors=1 with "physical-tmpdir.sh: No such file".
- Amendment 2026-12-09 (owner decision `run-tests-linux-only`): the runner and its suite stay
  Linux-only, so the portable process listing and the macOS criterion are withdrawn; the fix keeps
  only the helper copies. A third copy path, `assemble_scheduler_validator`, also needs the helper.
- Amendment 2026-12-09 (scope extended): with the helper copied, `CommandLineTest.test_launcher_reports_a_missing_python`
  and `UnitStatusTest.test_a_unit_that_cannot_be_launched_is_an_error` fail on Linux because the entry
  points run the helper as `bash "$dir/physical-tmpdir.sh"`, which needs `bash` on `PATH` (exit 3,
  `bash: command not found`). Same regression class (REQ-13); `scripts/run-tests.sh` and
  `scripts/sync.sh` run the helper with `"$BASH"` instead. The validator keeps plain `bash`: its
  line 12 lies inside the frozen version-warning prefix digest (`scripts/validate-contracts.sh:5413`),
  no check runs the real validator without `bash` on `PATH`, and it is always started as `bash …`.
- Reason: one test-suite fixture component; dedicated because critical.

Off-limits: changing `scripts/run-tests.py` or entry-point behaviour beyond the helper invocation; weakening any assertion; adding
conditions to `scripts/test-conditions.json`.

## Scope
- **In scope:** fixture file lists and copy helpers in `scripts/check-run-tests.py`.
- **Out of scope:** the runner engine's own `/proc` reads (separate fix).
- **Target files:** `scripts/check-run-tests.py`, `scripts/run-tests.sh`, `scripts/sync.sh`, `tests/fixtures/validator-runtime/*` (sync.sh dependency digests).

## Steps
1. Reproduce: run the Validator* classes and `ExitCodeTest` on the stack tip and record the
   "physical-tmpdir.sh: No such file" failures (RED evidence; the existing tests are the failing tests).
2. Add `scripts/physical-tmpdir.sh` to `RUNNER_FILES` and to every validator fixture copy path.
3. Rerun the full `scripts/check-run-tests.py` in a Linux container.

## Acceptance Criteria
- `python3 scripts/check-run-tests.py` Validator* and `ExitCodeTest` classes report no failure or
  error on Linux, matching main (OK).
- No fixture output contains `physical-tmpdir.sh: No such file`.
- The whole `scripts/check-run-tests.py` passes on Linux from a clean tree copy, including the two launcher tests that strip `bash` from `PATH`.
- Full validator `Failed: 0` with re-pinned guard and oracle.

## Test Plan
- **Level:** integration (existing fixture classes run real entry points).
- **Scenarios:**
  - Linux container → Validator* classes OK.
- **Edge cases:** fixture with a missing helper exits 2/3 (existing behaviour of the entry points, not asserted here).
