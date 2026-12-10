## Goal
On a host other than Linux, `bash scripts/run-tests.sh` stops with exit 3 and
`ERROR: Linux is required` instead of an `AttributeError` traceback, while every Linux reading and
result stays unchanged.

## Context
- Dependencies: T-09 (stack parent only).
- Amendment 2026-12-09 (owner decision `run-tests-linux-only`): the test runner stays Linux-only.
  REQ-14/AC-16 are replaced by this criterion. The previous scope (portable clocks, process and
  memory readers) is withdrawn: `scripts/run-tests.py:1613-1614` refuses non-Linux hosts by design,
  `scripts/check-run-tests.py` `test_a_platform_other_than_linux_stops_the_engine` asserts it, and
  Linux-only runner tests could pass on macOS only through a new test condition, which is off-limits.
- Defect: `main` calls `read_clocks()` (`scripts/run-tests.py:3150`) before the platform check, and
  `read_clocks` (`:2016-2018`) reads `time.CLOCK_BOOTTIME`, which macOS Python lacks.
- Reason: one engine defect; dedicated because it changes runner behaviour on macOS.

Off-limits: changing Linux readings or verdict logic; editing `scripts/test-conditions.json`;
lifting the Linux requirement.

## Scope
- **In scope:** make the clock read at start tolerate a missing boot clock so the platform check
  reports; a failing unit case in `scripts/check-run-tests.py`.
- **Out of scope:** running the suite on macOS.
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
1. Add a failing case: run the engine in process with `sys.platform` patched to `darwin` and
   `time.CLOCK_BOOTTIME` absent; expect exit 3, `ERROR: Linux is required`, no traceback. Observe RED.
2. Change the start-of-run clock read so a missing boot clock does not raise before the platform check.
3. Run `bash scripts/run-tests.sh` on macOS (stock PATH) and record exit 3 with the message.
4. Run `scripts/check-run-tests.py` on Linux (container) and confirm no change versus main.

## Acceptance Criteria
- With `CLOCK_BOOTTIME` absent and a non-Linux platform, the engine exits 3 and prints
  `ERROR: Linux is required` with no traceback.
- On macOS under the stock PATH, `bash scripts/run-tests.sh` exits 3 with that line.
- On Linux, `scripts/check-run-tests.py` passes as before.

## Test Plan
- **Level:** unit (in-process engine with patched platform and clock), smoke (real macOS run).
- **Scenarios:** missing boot clock on non-Linux → exit 3 message; Linux → unchanged.
- **Edge cases:** boot clock present but platform non-Linux (existing test still passes).
