## Goal
Every `scripts/check-run-tests.py` fixture checkout that copies `scripts/run-tests.sh` or
`scripts/validate-contracts.sh` also carries `scripts/physical-tmpdir.sh`, and its process
inspection works without `/proc`, so the suite's Validator* and runner classes pass on Linux and macOS.

## Context
- Dependencies: T-07 (stack parent only).
- Constraints: Issue List #1 (critical, Off-limits REQ-13). `RUNNER_FILES` at
  `scripts/check-run-tests.py:108`, `ValidatorFixture.copy` at `:6456-6458`, `assemble_validator`
  at `:6423-6434`, `fixture_processes`/`process_table` at `:3103-3126`. Linux main: Validator*
  classes OK (36 tests); stack tip: failures=70, errors=1 with "physical-tmpdir.sh: No such file".
- Reason: one test-suite fixture component; dedicated because critical.

Off-limits: changing `scripts/run-tests.py` or the entry points; weakening any assertion; adding
conditions to `scripts/test-conditions.json`.

## Scope
- **In scope:** fixture file lists and copy helpers in `scripts/check-run-tests.py`; a portable
  process listing for fixture process checks (`/proc` where present, otherwise `ps`).
- **Out of scope:** the runner engine's own `/proc` reads (separate fix).
- **Target files:** `scripts/check-run-tests.py`.

## Steps
1. Reproduce: run the Validator* classes and `ExitCodeTest` on the stack tip and record the
   "physical-tmpdir.sh: No such file" failures (RED evidence; the existing tests are the failing tests).
2. Add `scripts/physical-tmpdir.sh` to `RUNNER_FILES` and to every validator fixture copy path.
3. Replace the `/proc` listing in `fixture_processes`/`process_table` with a reader that uses
   `/proc` when it exists and `ps -A -o pid=,ppid=,pgid=` otherwise.
4. Rerun the full `scripts/check-run-tests.py` on macOS (stock PATH) and in a Linux container.

## Acceptance Criteria
- `python3 scripts/check-run-tests.py` Validator* and `ExitCodeTest` classes report no failure or
  error on Linux, matching main (OK).
- The same classes report no `FileNotFoundError` for `/proc` and no failure on macOS under the stock PATH.
- No fixture output contains `physical-tmpdir.sh: No such file`.

## Test Plan
- **Level:** integration (existing fixture classes run real entry points).
- **Scenarios:**
  - Linux container → Validator* classes OK.
  - macOS stock PATH → Validator* classes OK, no `/proc` error.
- **Edge cases:** `ps` absent on Linux (still uses `/proc`); fixture with a missing helper exits 2/3 (existing behaviour of the entry points, not asserted here).
