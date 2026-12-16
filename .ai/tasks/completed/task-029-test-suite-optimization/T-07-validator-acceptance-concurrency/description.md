## Goal
A default contract validator run evaluates its 37 acceptance groups with up to `min(4, usable CPUs)` contained workers (or inline when the effective job count is 1), prints byte-identical results in original order for every job count, and keeps every pinned validator fixture passing.

## Context
- type: composite
- children: T-07a, T-07b
- Dependencies: T-05 (baseline record and the resource inventory that classifies groups; coverage baseline committed before this validator change), T-03 (results file, group logs, timing), T-06 (stack order only).
- Constraints: spec 008 REQ-10–REQ-15 behaviour as restated in REQ-38–REQ-42, REQ-60 and REQ-61 (A-17, ADR-0018 Decisions 2–3); timing without DEBUG traps (D-02); no byte before the warning call at `:583` changes; scheduler code between `# >>> acceptance scheduler` and `# <<< acceptance scheduler` (C-5); every outer-result change through a schema-2 amendment, guard re-pin and ledger refresh (REQ-44); the nested-run guard keeps no exception admitting a complete validator run (REQ-54); `scripts/sync.sh` sees no change except timing and exit 2 for an invalid `ORCHESTRAIL_TEST_JOBS` (C-4).
- Reason: two independently testable components — the scheduler core proven on assembled scripts with stub groups, and its integration with the real 37 groups — whose joint output is the real validator's ordered, equivalent result stream.

Off-limits: inherited task Off-limits; cgroup backends; retries; changing any result's description, order or pass condition; editing the summary block or focused-flag dispatch.

## Scope
- **In scope:** the scheduler, its integration into the acceptance region, the `parallel` classification table, the budget update for the validator's memory at its slots.
- **Out of scope:** suite-level levers inside acceptance groups (T-08); documentation (T-09a).
- **Target files:** union of T-07a and T-07b target files.

## Steps
See children: T-07a (acceptance scheduler core), T-07b (validator integration of the scheduler).

## Acceptance Criteria
- AC-55 (integration evidence): on this revision, two complete default validator runs, one with `ORCHESTRAIL_TEST_JOBS=1` and one with `ORCHESTRAIL_TEST_JOBS=4`, each with `ORCHESTRAIL_TEST_TIMINGS=1` and `ORCHESTRAIL_TEST_RESULTS` set and each alone on the host, produce stdout that is identical after removing `time_ms` lines and byte-identical results files, and every acceptance group log yields inner counts.
- `bash scripts/run-tests.sh --only contract-validator --jobs 4 --report-dir <new>` exits 0, its report's validator coverage compares with exit 0 against `scripts/test-coverage-baseline.json` for that unit's identities and groups, and the budget table records its wall time and `peak_tree_rss_mib` at 4 slots.
- With `ORCHESTRAIL_TEST_JOBS=x` the real validator exits 2 naming the variable before its first `[PASS]` line, and `bash scripts/validate-contracts.sh --git-rails-only` with the same value behaves as before.

## Test Plan
- **Level:** integration (executed by `/composite-validation` with complete real validator runs, alone on the host, and the runner's comparison).
- **Scenarios:**
  - Jobs 1 vs jobs 4 real runs → identical stdout minus `time_ms`, identical DM-5 files, inner counts for every group.
  - Runner `--only contract-validator --jobs 4` → exit 0, coverage comparison clean, budget row updated.
  - Invalid jobs value → exit 2 on the default path, unchanged focused flag.
- **Edge cases:** memory pressure during the 4-job run (admission and budget update, never retries); a group that only fails under concurrency (made exclusive by the classification, root-caused first).
