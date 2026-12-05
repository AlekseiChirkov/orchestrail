# T-09c — Suite subprocess watchdogs are hang guards

## Goal
The fixed subprocess timeouts that the instruction-lint suite and the knowledge-inventory suite place on whole-repository commands are hang guards, not speed limits, so both suites pass under the full parallel load of the test runner and the acceptance series cannot fail on them.

## Context
- Dependencies: T-09a (stack order only). Runs before the acceptance series (T-09b).
- Cause: during T-09a a document-reading `run-tests.sh --only` run of 11 units at 8 jobs (load about 4, host not quiet) failed two units only on internal watchdogs, while both pass alone:
  - `lint-instructions-suite`: `subprocess.TimeoutExpired … lint-instructions.py' timed out after 30 seconds` at a direct call with `timeout=30` in `scripts/check-lint-instructions.py` (direct calls at lines 1909, 1979, 1985, 2152 and 2176 at 4e77adc);
  - `knowledge-inventory`: the identity check `timed out after 15 seconds` (`scripts/check-knowledge-inventory.py:90`, `timeout=15`).
- The lint suite already defines the hang guard `CHECKER_TIMEOUT = 120` (`scripts/check-lint-instructions.py:19–22`); an earlier repair moved `isolated_command` to it with the test `test_isolated_commands_wait_for_the_whole_hang_guard`, and its review recorded the remaining direct 30 s calls as a Do Later (speed limits, not hang guards).
- Constraints: watchdogs stay watchdogs (ADR-0020) and may only be raised to hang-guard values, never removed; no retry; no assertion, table row or `subTest` parameter set weakened; every change to a suite file needs the independent review record (REQ-63).

Off-limits: inherited task Off-limits; `scripts/lint-instructions.py`, the validator and every other suite; timeouts of fixture commands that are intended to expire (a test that asserts a timeout keeps its value); retries.

## Scope
- **In scope:** the five direct whole-repository subprocess calls with `timeout=30` in `scripts/check-lint-instructions.py`; the identity-check call with `timeout=15` in `scripts/check-knowledge-inventory.py`; tests that pin each call's watchdog at or above the suite's hang guard.
- **Out of scope:** the acceptance series (T-09b); short timeouts that bound a deliberately hanging fixture.
- **Target files:** `scripts/check-lint-instructions.py`, `scripts/check-knowledge-inventory.py`.

## Steps
1. Classify every `timeout=` literal in the two suites as a hang guard on real work (to be raised) or a bound on a deliberately hanging or timing fixture (unchanged), citing each line.
2. RED: in each suite, a test that records the watchdog of each real-work call (as `test_isolated_commands_wait_for_the_whole_hang_guard` does, by patching `subprocess.run`) or otherwise proves each call's timeout is at least the suite's hang guard; for the knowledge-inventory suite define a named hang guard (for example `IDENTITY_CHECK_TIMEOUT = 120`) with a comment that it is a hang guard. Observe the tests fail on the current values.
3. Raise the classified calls to the hang guard; change nothing else.
4. Run both suites under 3.12.16 and 3.14, `python3 -I scripts/lint-instructions.py`, and one loaded check: each suite three consecutive times under one busy loop per usable CPU, recorded.
5. Run the complete default validator once on the committed tree (it runs the lint suite's validator-referenced parts and the identity ledger).

## Acceptance Criteria
- Before the change the new tests fail because a real-work call's watchdog is below the hang guard; after it they pass, and the suites' test counts are not below their counts before.
- Each suite passes three consecutive runs under one busy loop per usable CPU, recorded with durations.
- No assertion, table row or `subTest` parameter set changed; only timeout values of the classified calls and the new tests and constant differ.

## Test Plan
- **Level:** integration (the suites' own commands with `subprocess.run` recorded) and smoke (loaded runs).
- **Edge cases:** a timeout that bounds a deliberately hanging fixture stays unchanged; a helper that forwards its own `timeout` parameter is pinned through its default.
