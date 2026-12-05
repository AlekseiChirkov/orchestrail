## Goal
Every test run records `wall_seconds` and `boottime_seconds`, the DM-3 `host` object with `reference`, `quiet`, `cold_start` and the DM-7 `conditions`, and a ceiling verdict and reason exactly as REQ-14–REQ-16 and REQ-66 define, with the matching stderr lines and exit 4 only for a quiet-host overrun.

## Context
- Dependencies: T-01d (attribution and the per-second sampler, reused to count foreign suite processes).
- Constraints: `CLOCK_MONOTONIC` and `CLOCK_BOOTTIME` over the Wall time interval, three decimals; usable CPUs = affinity reduced by the cgroup v2 `cpu.max` quota; reference = ≥ 8 usable CPUs and ≥ 14,336 MiB `MemTotal`; quiet = load ≤ 1.00, `MemAvailable` ≥ 6,144 MiB, no foreign suite process at start or during the run; cold start = no `__pycache__` below the checkout; DM-7 conditions evaluated at start in the unit environment (run-directory `bin/` first, private `TMPDIR`, caller or private `HOME`), exit 0 true, 1 false, anything else or > 10 s `unknown`; without `scripts/test-conditions.json` the map is empty. Clock, `/proc` readings and `sys.platform` are injectable for tests.
- Reason: ceiling verdicts and host facts are one component (the guard) with their own criteria cluster (AC-13–AC-16 and the condition-evaluation clauses of AC-20).

Off-limits: inherited from T-01; wall-time assertions inside individual tests (D-01); the `jobs-override` cases that need `--jobs` (T-06).

## Scope
- **In scope:** REQ-13–REQ-17, REQ-66; the DM-3 `host`, `wall_seconds`, `boottime_seconds`, `ceiling` fields; REQ-16 precedence including `sequential-fallback` with the banner before the first unit and after the summary, `partial-selection`, `host-below-reference`, `suspended`, `interrupted`; the DM-7 schema reader and condition evaluation; `other_suite_processes` rules (excluding the runner, its ancestors, started or adopted processes and attributed processes).
- **Out of scope:** coverage relaxation by conditions (T-02b); `--jobs`/`ORCHESTRAIL_TEST_JOBS` validation and `jobs-override` (T-06); the committed `scripts/test-conditions.json` content (T-05).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
1. Add AC-13 (three-decimal clocks, `boottime - wall` in 0…1.000) and AC-14 (clock double at 900.001/900.000/810.001/810.000 s on a stubbed reference quiet host: `exceeded` with exit 4 and `CEILING EXCEEDED`, `within-margin-warning` ×2, `within`; failing unit at 900.001 s → exit 1, verdict `exceeded`; busy host (load 2.0) at 900.001 s → `exceeded-busy`, `CEILING WARNING: 900.001s > 900s on a busy host`, no `CEILING EXCEEDED`, exit 0/1/6-path asserted through the exit function; busy at 900.000 s → `within-margin-warning`).
2. Add AC-15 cases available without `--jobs` (`--only`, 4 stubbed CPUs, SIGINT, 2 s boottime gap, `--sequential` with the banner twice) at a 2,000 s clock double, and AC-16 (`/proc` stubs for load, memory, CPUs, foreign `validate-contracts.sh`, `__pycache__`; a unit starting a `validate-contracts.sh` child and a unit whose fixture starts `run-tests.py` leave `quiet` true; a foreign `golden-runs.py` appearing mid-run turns `quiet` false and 900.001 s yields `exceeded-busy`).
3. Add the condition-evaluation clauses of AC-20: argv exiting 2 → `unknown`; `python3 -c 'import fixture_marker'` true when `ORCHESTRAIL_TEST_PYTHON` names an interpreter with that module while the caller's `python3` lacks it; a condition testing for `git` in `$TMPDIR` sees the run directory's path.
4. Run and record RED.
5. Implement clock capture and the injectable clock; usable-CPU detection with cgroup quota; the host object and quiet/reference/cold-start rules.
6. Implement foreign-process counting on the T-01d sampler and the verdict function with REQ-16 precedence, stderr lines and exit-4 contribution.
7. Implement DM-7 reading (schema validation, unknown keys rejected) and condition evaluation in the unit environment with the 10 s limit.
8. Run the suite under CPython 3.12.16 and 3.14 until green.

## Acceptance Criteria
- AC-13: every fixture report has `wall_seconds` and `boottime_seconds` with three decimals and `boottime_seconds - wall_seconds` between 0 and 1.000.
- AC-14: the verdicts, stderr lines and exit codes for 900.001, 900.000, 810.001 and 810.000 s on quiet and busy stubbed reference hosts are exactly those listed in spec AC-14.
- AC-15 (cases without `--jobs`): `--only`, 4 stubbed CPUs, SIGINT, a 2 s boottime gap and `--sequential` give the REQ-16 verdict and reason; exit depends only on units and coverage (SIGINT exits 130); the sequential banner appears twice on stderr.
- AC-16: `reference`, `quiet`, `cold_start` and `other_suite_processes` follow DM-1 and the definitions for every stub combination; descendants of the run never count; a foreign `golden-runs.py` appearing mid-run makes `other_suite_processes_during_run` ≥ 1, `quiet` false and 900.001 s `exceeded-busy`.
- AC-20 (condition clauses): an argv exiting 2 yields `unknown`; the interpreter-sensitive condition is `true`; the `$TMPDIR` condition sees the run directory's temporary path.

## Test Plan
- **Level:** unit (verdict, host and precedence functions with injected clocks and `/proc` readings) and integration (end-to-end fixture runs for banners, foreign processes and conditions).
- **Scenarios:** one per criterion above, as listed in Steps 1–3.
- **Edge cases:** wall exactly 900.000 and 810.000 (inclusive limits); cgroup `cpu.max` `max` vs numeric; affinity detection failure (jobs 1 path stays for T-06); missing `/sys/fs/cgroup` file; condition command that hangs; `scripts/test-conditions.json` absent vs invalid.
