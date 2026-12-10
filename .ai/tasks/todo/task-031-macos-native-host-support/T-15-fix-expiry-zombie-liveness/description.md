## Goal
The bounded-run expiry scenario in `tests/validator-fixture-portability.py` treats a zombie as
ended, so `test_bounded_run_expiry_kills_the_process_group` passes when the validator runs under a
child subreaper that has not yet reaped an orphaned, already-killed grandchild.

## Context
- Dependencies: T-14 (stack parent only).
- Constraints: Issue List #13 (critical, Off-limits REQ-13). Linux container, history-bearing clone
  at the stack tip: `bash scripts/run-tests.sh` unit `contract-validator` fails twice with
  `grandchild in group: processes from the run still alive after expiry: [<pid>]`; it passes on main
  (check absent) and in the standalone validator. `scripts/run-tests.py:2005` sets
  `PR_SET_CHILD_SUBREAPER`, so the SIGKILLed `sleep` grandchild is reparented to the runner and stays
  a zombie; `alive()` (`tests/validator-fixture-portability.py:64-71`) uses only `os.kill(pid, 0)`,
  which succeeds for a zombie. The sibling `tests/acceptance-cleanup.py:94-104` already excludes
  zombies through `ps -o stat=`.
  Editing a Python file under `tests/` requires the validator inventory re-pin.
- Reason: test liveness defect; dedicated because the re-pin exceeds three files.

Off-limits: changing `scripts/run-with-timeout.py` or `scripts/run-tests.py`; weakening the expiry
assertions (exit 124, under 3 s, no live process of the run).

## Scope
- **In scope:** zombie-aware liveness in the expiry scenario; validator re-pin.
- **Out of scope:** the identity check before the cleanup SIGKILL (deferred optional finding).
- **Target files:** `tests/validator-fixture-portability.py`, `tests/fixtures/validator-runtime/*`, `tests/validator-runtime-oracle.py`.

## Steps
1. Reproduce RED on Linux: run `python3 tests/validator-fixture-portability.py expiry` from a parent
   that is a child subreaper and does not reap, and observe the `grandchild in group` survivor.
2. Make `alive()` report a zombie as ended, matching the acceptance-cleanup helper.
3. Rerun the reproduction, all scenarios of the file on macOS and Linux, re-pin, the full macOS
   validator, and the Linux `scripts/run-tests.sh` comparison with main.

## Acceptance Criteria
- Under a non-reaping child subreaper on Linux, the expiry scenario exits 0.
- A process that is still running (not a zombie) is still reported as a survivor.
- Linux `scripts/run-tests.sh` at the tip passes every unit that passes on main; full macOS
  validator `Failed: 0`.

## Test Plan
- **Level:** integration (scenario under a subreaper parent).
- **Scenarios:** non-reaping subreaper → expiry scenario passes; normal parent → unchanged pass;
  a deliberately surviving process → still reported.
- **Edge cases:** `ps` reports an empty state for a reaped PID; macOS `ps` state letters.
