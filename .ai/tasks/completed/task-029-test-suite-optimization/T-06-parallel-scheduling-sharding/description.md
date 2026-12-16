## Goal
`bash scripts/run-tests.sh` runs units and shards concurrently within `jobs` slots, honouring exclusivity, shared resources and memory admission, starting the longest admissible item first, with results, coverage and reports identical in content to a sequential run.

## Context
- Dependencies: T-05 (baseline record before the first optimization change; budget slots, shards and exclusivity in the definition), T-01 (engine, ownership, ceiling).
- Constraints: `jobs` from `--jobs N`, else `ORCHESTRAIL_TEST_JOBS`, else usable CPUs (1 on detection failure), pattern `^[1-9][0-9]*$` else exit 2 naming the source, clamp at 64; `--sequential` with `--jobs` > 1 is a usage error; effective slots `min(slots, jobs)`; validator unit receives `ORCHESTRAIL_TEST_JOBS=<effective slots>`; admission against 80 % of `MemAvailable` sampled at start unless nothing else runs; shard selection by the bootstrap (T-01b); shards inherit the unit's slots, memory and timeout; the unit's duration spans first shard start to last shard end, CPU times sum over shards; `jobs` 1 selects the sequential fallback (REQ-36).
- Reason: scheduling and sharding are one component (the concurrent scheduler) with one criteria cluster (AC-23–AC-27, AC-34 and the concurrent clauses of AC-29–AC-31, AC-33, AC-15, AC-20).

Off-limits: inherited task Off-limits; retries; cgroup-based scheduling; any change to unit sources, `tests/` or the validator.

## Scope
- **In scope:** REQ-24–REQ-29, REQ-37, the `jobs-override` clause of REQ-16, shard objects and the unit/shard RSS rules of REQ-64, `effective_slots`, `jobs_source`; completion of AC-29, AC-30, AC-31 and AC-33 in their concurrent forms; AC-20's `--jobs 1`/`--jobs 3` equivalence and AC-15's `--jobs 6`/`ORCHESTRAIL_TEST_JOBS=6` cases.
- **Out of scope:** the validator's internal concurrency (T-07); choosing the budget values (T-05, T-08).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`, `scripts/test-set.json` (only if a measured shard memory updates `memory_mib` under REQ-46).

## Steps
1. Add AC-23 (each invalid value in `--jobs` and `ORCHESTRAIL_TEST_JOBS` exits 2 naming the source; 1000 → 64; affinity 6 with `cpu.max` `200000 100000` → default 2), AC-24 (jobs 4; slots 3, 2, 1 recording concurrency via handshake files; never more than 4 running slots; validator fixture receives `ORCHESTRAIL_TEST_JOBS=3`), AC-25 (exclusive unit never concurrent; two `port:9` units never concurrent), AC-26 (`MemAvailable` 1,000 MiB; three 300 MiB units overlap at most two at a time; the 2,000 MiB unit runs alone) and AC-27 (jobs 2; expected 1, 5, 3; start order 5, 3, 1; third start before the first ends).
2. Add AC-34 (10 tests × 3 shards and 2 tests × 3 shards; a nested-runner test passing in its shard; union equals an unsharded run; empty shard tolerated; jobs 2 with slots 1 × 3 shards never more than 2 running; `start <id>.<k>` for k 0–2; unit `user_seconds` equals the shard sum), the concurrent forms of AC-29 (two units writing 10,000 lines per stream with `--jobs 2` and `--jobs 1`), AC-30 (A's child stopped while C still runs), AC-31 (SIGINT after both units start) and AC-33 (`--sequential`: order, sharded unit as one process, validator fixture `ORCHESTRAIL_TEST_JOBS=1`, verdict `not-enforced`), and the `--jobs`-dependent cases of AC-15 and AC-20.
3. Run and record RED.
4. Implement jobs resolution, validation, clamping, `jobs_source` and the `jobs-override` verdict reason; the `--sequential`/`--jobs` usage error.
5. Implement the scheduler loop: admissible-item selection (slots, exclusivity, resource tokens, memory admission), largest-expected-first with test-set and shard-index ties, refill on each completion without waiting.
6. Implement shards as schedulable items through the bootstrap's `--shard k/N`, shard objects in the report, unit aggregation of duration, CPU times, RSS and coverage union.
7. Run the suite under CPython 3.12.16 and 3.14 until green; then one real-tree `bash scripts/run-tests.sh --jobs 2 --only <three fast units>` and the same with `--sequential`, comparing statuses and coverage.

## Acceptance Criteria
- AC-23 / AC-24: invalid job values exit 2 naming the option or variable; 1000 runs with `jobs` 64; the stubbed affinity and quota give default 2; no instant shows more than 4 running slots and the validator fixture receives `ORCHESTRAIL_TEST_JOBS=3`.
- AC-25 / AC-26 / AC-27: the overlap logs show no unit concurrent with the exclusive unit, the two `port:9` units never concurrent, at most two 300 MiB units overlapping and the 2,000 MiB unit alone, and start order 5, 3, 1 with the third start before the first unit ends.
- AC-34: each test runs at the outermost level in exactly the shard its digest selects, the union of shard records equals an unsharded run, the nested-runner test passes, the 2-test unit passes although one shard recorded nothing, never more than 2 shards run with jobs 2, stderr holds `start <id>.<k>` for k 0–2, and the unit's `user_seconds` equals the sum of its shards' values.
- AC-29 / AC-30 / AC-31 / AC-33 (concurrent forms): logs hold only their unit's lines with `--jobs 2` and `--jobs 1` and equal results; A's child is stopped while C still runs; SIGINT after both units start exits 130 within 5 s with both `interrupted`; `--sequential` runs units in order one at a time, a sharded unit as one process, passes `ORCHESTRAIL_TEST_JOBS=1` to the validator fixture and yields `not-enforced`.
- AC-15 / AC-20 (`--jobs` clauses): `--jobs 6` and `ORCHESTRAIL_TEST_JOBS=6` yield `not-applicable (jobs-override)` with exit from units and coverage only; reports of the same tests with `--jobs 1` and `--jobs 3` both compare with exit 0.

## Test Plan
- **Level:** integration (engine subprocesses with handshake-coordinated fixture units; no timing-based assertions).
- **Scenarios:** one per criterion above, as listed in Steps 1–2, plus the real-tree parallel/sequential equivalence check.
- **Edge cases:** a unit whose slots exceed jobs (effective slots); every unit inadmissible by memory except when alone; exclusive unit first in order vs last; shards of one unit with equal expected seconds ordered by index; a shard crash vs a shard timeout; affinity detection failure → jobs 1 → sequential fallback.
