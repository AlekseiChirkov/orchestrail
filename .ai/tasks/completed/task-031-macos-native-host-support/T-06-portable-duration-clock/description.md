## Goal
Where `/proc/uptime` is unavailable, `read_result_uptime_ms` reads milliseconds from Bash's
`$EPOCHREALTIME`, so timing enablement, per-check `time_ms`, worker durations and the replay
adjustment all use one clock in one run.

## Context
- Dependencies: T-05 (stack parent only).
- Constraints: spec REQ-17, AC-19, edge row "`ORCHESTRAIL_TEST_TIMINGS` unset or not `1`";
  `read_result_uptime_ms` at `scripts/validate-contracts.sh:598-609`; callers `:613`, `:664`,
  `:919`, `:921`, `:942`. Linux keeps `/proc/uptime` (REQ-13).
- Reason: one function, one criteria cluster (measured durations on macOS).

Off-limits: changing Linux timing source or output format; enabling timing when
`ORCHESTRAIL_TEST_TIMINGS` is not `1`.

## Scope
- **In scope:** the fallback inside `read_result_uptime_ms`; acceptance checks for AC-19 forcing
  the fallback; guard/oracle re-pin.
- **Out of scope:** run-tests.py's own clocks.
- **Target files:** `scripts/validate-contracts.sh`, `tests/fixtures/validator-runtime/*`,
  `tests/validator-runtime-oracle.py`.

## Steps
1. Add a failing check: with the uptime source unavailable and `ORCHESTRAIL_TEST_TIMINGS=1`, an
   acceptance group that sleeps 1 s records a worker duration of at least 900 ms and a check that
   sleeps 1 s reports `time_ms` of at least 900.
2. Add a check that with `ORCHESTRAIL_TEST_TIMINGS` unset no `time_ms` line appears.
3. Implement the `$EPOCHREALTIME` fallback (integer milliseconds without external processes).
4. Run the full validator, re-pin guard and oracle, `bash -n`/`shellcheck`.

## Acceptance Criteria
- AC-19: with `/proc/uptime` unavailable and `ORCHESTRAIL_TEST_TIMINGS=1`, a group sleeping 1 s
  records a worker duration of at least 900 ms and a check sleeping 1 s reports `time_ms` ≥ 900.
- With `ORCHESTRAIL_TEST_TIMINGS` unset, no `time_ms` line is printed.
- The full validator reports `Failed: 0` with re-pinned guard and oracle.

## Test Plan
- **Level:** integration (real validator run with a forced fallback).
- **Scenarios:**
  - AC-19 → duration and `time_ms` at least 900 ms.
  - disabled timing → no `time_ms` line.
- **Edge cases:** `$EPOCHREALTIME` with a locale decimal comma, microsecond fraction shorter than 6
  digits, clock read failing (timing stays disabled).
