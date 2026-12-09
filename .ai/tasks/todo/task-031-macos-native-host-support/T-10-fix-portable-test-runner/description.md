## Goal
`scripts/run-tests.py` runs on macOS: its clocks, process table, worker identification and host
facts fall back to portable sources when `CLOCK_BOOTTIME` or `/proc` is absent, while Linux
readings stay unchanged.

## Context
- Dependencies: T-09 (stack parent only).
- Constraints: Issue List #3 (important, AC-16/REQ-14). `read_clocks` at `scripts/run-tests.py:2016-2018`
  raises AttributeError on macOS before any test; `PROC_ROOT` `:178`, `read_process` `:1825`,
  `process_table` `:1895`, `/proc/<pid>/environ` `:1926`, `/proc/<pid>/status` `:1957`,
  `/proc/meminfo` `:2104`, `suite_process_ids` `:2183`, `collect_host` `:2221`. Linux keeps every
  existing value (REQ-13). Suite duration stays within the 900 s ceiling.
- Reason: one engine component; dedicated because it changes runner behaviour on macOS.

Off-limits: changing Linux readings or verdict logic; editing `scripts/test-conditions.json`;
relaxing the ceiling.

## Scope
- **In scope:** portable fallbacks (boot clock: `CLOCK_MONOTONIC_RAW`/`CLOCK_UPTIME_RAW` or
  equivalent; processes: `ps`; worker marker: `ps -E` environment or a recorded PID set;
  memory: `sysctl hw.memsize` or a documented unknown value) and their unit tests in `scripts/check-run-tests.py`.
- **Out of scope:** fixture file lists (separate fix).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
1. Add failing unit cases in `scripts/check-run-tests.py` that run the clock, process-table and
   host-fact readers with `/proc` and `CLOCK_BOOTTIME` made unavailable; observe RED.
2. Implement the fallbacks behind the existing functions without changing Linux paths.
3. Run `bash scripts/run-tests.sh` on macOS under the stock PATH (physical TMPDIR handled by the entry point).
4. Run the same in a Linux container and compare results with main.

## Acceptance Criteria
- With `CLOCK_BOOTTIME` and `/proc` unavailable, the readers return values without raising
  (unit cases pass).
- On macOS under the stock PATH, `bash scripts/run-tests.sh` gets past clock and host collection
  and runs the units (no AttributeError, no FileNotFoundError for `/proc`).
- On Linux, unit pass counts and coverage violations are no worse than main.

## Test Plan
- **Level:** unit (forced-unavailable sources), smoke (full macOS run).
- **Scenarios:** unavailable boot clock → fallback reading; no `/proc` → `ps` table; macOS run → units execute.
- **Edge cases:** `ps` missing (empty table, no traceback); `sysctl` missing (memory reported 0 as on Linux without meminfo).
