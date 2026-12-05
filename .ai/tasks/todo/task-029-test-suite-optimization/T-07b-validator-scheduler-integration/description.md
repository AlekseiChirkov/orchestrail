## Goal
The real acceptance region (`test_usage_warning_acceptance` through `test_state_tool_acceptance`) runs through the scheduler with each group expression evaluated exactly once, results printed in original order with the existing text, excerpts and counters, an inline path for one job whose stdout equals the four-job stdout byte for byte, and a `parallel` table derived from the baseline record's resource inventory.

## Context
- Dependencies: T-07a (scheduler core), T-05 (resource inventory and proposed classification in the baseline record).
- Constraints: REQ-39 (each expression exactly once; start a waiting group whenever a worker finishes; each complete block printed only after every earlier block; existing result text, wrapper excerpt lengths and counters — spec 008 REQ-11); REQ-41 (one job: groups evaluated in the validator's own shell in original order, no worker or supervisor process; stdout equal to the four-job stdout); REQ-44 (schema-2 amendment for every changed group body, expression or order; guard re-pin; ledger refresh; oracle, characterization, warning, guard and identity suites pass unweakened); REQ-54 (nested-run guard unchanged in substance); REQ-61 table only lists groups whose resource inventory shows no conflict; the budget table is updated with the validator's measured wall and memory at 4 slots (REQ-46).
- Reason: integration with the real groups is one component with its own criteria cluster (AC-36, AC-38, AC-40 and the real-run equivalence of AC-55).

Off-limits: inherited from T-07; changing a group's pass condition or description; adding exceptions to the nested-run guard.

## Scope
- **In scope:** routing the 37 real groups through the scheduler, the inline one-job path, the real `parallel` classification table, the amendment/guard/ledger updates, the `--only contract-validator --jobs 4` measurement and the budget-table update in the baseline record.
- **Out of scope:** splitting git-rails across processes inside its group or other suite levers (T-08).
- **Target files:** `scripts/validate-contracts.sh`, `scripts/check-run-tests.py`, `tests/fixtures/validator-runtime/inventory-amendment.json`, `tests/fixtures/validator-runtime/source_guard.py`, `tests/fixtures/validator-runtime/source_guard_exceptions.json`, `.ai/tasks/completed/task-002-git-source-of-truth/state.md` (only if pinned lines move), `docs/analysis/<date>-test-suite-baseline.md` (budget update), `scripts/test-set.json` (validator `memory_mib`/`expected_seconds` if the measurement contradicts the plan by more than 20 %).

## Steps
1. Add AC-36 (stub groups finishing in reverse order through handshakes, one failing with multiline output: blocks in original order, wrapper excerpt kept, counters equal to the one-job run, every stub ran once) and AC-38 (stub groups recording their parent pid: with one job every parent is the script's shell or its command-substitution subshell and no supervisor appears; `diff` of the one-job and four-job stdout is empty) on assembled scripts that use the real region's dispatch form.
2. Run and record RED.
3. Convert the acceptance region so each of the 37 groups is registered with its original name, expression and order and dispatched by the scheduler; keep the inline evaluation path for one job.
4. Write the `parallel` table from the baseline record's resource inventory; unclassified or conflicting groups stay exclusive.
5. Record every changed group body, expression or order in the amendment; re-pin the source guard; refresh moved ledger rows; run the guard, warning, characterization, oracle, amendment and identity suites.
6. Run the complete default validator with one job and with four jobs (each alone on the host, with timings and results set) and compare stdout without `time_ms` lines and the DM-5 files; investigate and root-cause any difference before continuing.
7. Run `bash scripts/run-tests.sh --only contract-validator --jobs 4 --report-dir <new>`, record wall and `peak_tree_rss_mib` at 4 slots in the budget table, and update `scripts/test-set.json` when the plan is contradicted by more than 20 %.

## Acceptance Criteria
- AC-36: with four jobs and stub groups finishing in reverse order, result blocks appear in original order, the failing block keeps its wrapper excerpt, counters equal the one-job run and every stub ran exactly once.
- AC-38: with one job, every stub's parent is the script's shell or its command-substitution subshell and no supervisor process appears; the one-job and four-job stdout captures are identical.
- AC-40 (this change): `test_validator_runtime_oracle`, `test_validator_runtime_characterization`, `test_validator_runtime_warning`, `test_nested_validator_source_guard` and `test_public_identity_matches_exact_ledger_and_preserves_knowledge` pass in the complete default run; every difference of `inventory-amendment.json` from the starting revision carries before, after, requirement and reason; the guard has no exception admitting a complete validator run.
- The complete default validator's stdout without `time_ms` lines and its DM-5 file are identical between one job and four jobs on this revision, and the budget table records the measured validator wall time and memory at 4 slots.

## Test Plan
- **Level:** integration (assembled scripts for ordering and inline-path equivalence) and smoke (complete real validator runs compared across job counts).
- **Scenarios:** one per criterion above, as listed in Steps 1, 5, 6 and 7.
- **Edge cases:** a group whose output contains NUL-free binary noise; a group that reads stdin; `set -e` interactions inside command substitutions in workers; a group that changes the working directory or exports variables used by later checks (detected by the resource inventory and kept inline-ordered).
