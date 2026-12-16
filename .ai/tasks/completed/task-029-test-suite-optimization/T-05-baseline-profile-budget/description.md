## Goal
The repository holds the DM-7 test conditions, a committed DM-4 coverage baseline written from a passing sequential CPython 3.12.16 run of its own revision, measured unit values in `scripts/test-set.json`, and the dated baseline record with per-interpreter profiles, inventories and a critical-path budget whose predicted makespan is at most 720 s for each reference interpreter — or the run stops here and reports the profile to the owner.

## Context
- Dependencies: T-01 (sequential runner with ownership and host facts), T-02 (static inventory, `--write-baseline`, comparison), T-03 (validator `time_ms`, DM-5 and inner counts), T-04 (every unit passes under both reference interpreters).
- Constraints: REQ-20 — the baseline report comes from one sequential run of a clean revision under CPython 3.12.16 with DM-7 present, every unit passed and no condition `unknown`; the baseline is committed before any later change to a unit source, a file under `tests/` or the validator, so this leaf changes none of them; REQ-45 — one sequential quiet-host cold-start run of all units per reference interpreter, never concurrent with another heavy run (A-30), the two series one after the other; both environments hold the same packages so conditions are equal (A-29); the profile run of the 3.14 series keeps `MISE_PYTHON_VERSION` unset and the 3.12.16 series sets it (A-36); RED is observed through the runner's own validating commands because no failing test may exist in a unit source at the baseline revision.
- Reason: one component (the measured baseline that every later optimization is planned and checked against) with one criteria cluster (AC-41 initial, AC-19 baseline part, AC-02 budget part); it is decision point 1 of the run.

Off-limits: any edit to a unit source, a file under `tests/` or `scripts/validate-contracts.sh`; `removed`, `skipped`, `count-reduced` or `unit-removed` changes (owner-only); retries; inherited task Off-limits.

## Scope
- **In scope:** the REQ-45 skip-site inventory and `scripts/test-conditions.json` built from it; the two sequential profile runs; `scripts/test-coverage-baseline.json` via `--write-baseline`; measured `memory_mib`/`expected_seconds`, `provisional: false` and the budget's planned `slots`, `shards` and `exclusive` values in `scripts/test-set.json`; the baseline record `docs/analysis/<date>-test-suite-baseline.md` (per-unit wall, user, system and `peak_tree_rss_mib` per interpreter; validator per-result `time_ms` and inner counts from the 3.12.16 run; 20 slowest tests per unittest unit; host facts; revision; resource inventory per acceptance group and unit — source writes, fixed paths, HOME/XDG use, ports, locks, real-time assertions; the REQ-53 scale inventory; the skip-site inventory; the REQ-46 budget table; the proposed REQ-61 `parallel` classification; the planned levers) and its `docs/README.md` index line.
- **Out of scope:** the validator's memory at four slots (measured by T-07b once concurrency exists; recorded here as provisional from the sequential peak); applying any lever (T-06–T-08).
- **Target files:** `scripts/test-conditions.json`, `scripts/test-coverage-baseline.json`, `scripts/test-set.json`, `docs/analysis/<date>-test-suite-baseline.md`, `docs/analysis/<date>-test-suite-baseline/` (raw reports and evidence), `docs/README.md`.

## Steps
1. Observe RED: `bash scripts/run-tests.sh --compare-coverage scripts/test-coverage-baseline.json <any report>` exits 2 because the baseline does not exist, and `--list` still shows `provisional` C-7 values; record both in notes.
2. Build the skip-site inventory: every `skipTest`, `skipIf`, `skipUnless` and `skip:` result site in unit sources and files under `tests/` (starting from the spec's Notes table), its condition or `code`, and the number of tests it guards; write `scripts/test-conditions.json` with one definition per host condition and one `conditional` entry per affected identity or validator group with its `max_extra_skips`.
3. Verify with the runner that every condition evaluates to `true` or `false` under both virtual environments and that the values are equal; commit the conditions file as the baseline revision candidate.
4. On a quiet host after a cold start, run `bash scripts/run-tests.sh --sequential --report-dir <dir312>` with the CPython 3.12.16 environment, then `--report-dir <dir314>` with the CPython 3.14 environment, each under `/usr/bin/time -v`; every unit must pass (any failure is a blocker reported before continuing).
5. Write the baseline with `bash scripts/run-tests.sh --write-baseline <dir312>/report.json scripts/test-coverage-baseline.json` on the clean candidate revision; confirm `--compare-coverage` exits 0 for both reports.
6. Assemble the profile tables from both reports, DM-6 durations, validator `time_ms` and group logs; derive the resource, scale and skip-site inventories and the proposed `parallel` classification of acceptance groups.
7. Plan the budget: per unit the planned wall, slots, shards and `memory_mib`, using only levers that need no owner approval (parallelism, sharding, validator concurrency, shared setup, injected clocks with a retained real-time test, single-pass scanners, independently reviewed reduced scale); compute the predicted makespan at default jobs for each interpreter.
8. Decision point 1: if either predicted makespan exceeds 720 s with every permitted lever, stop and report the profile and the shortfall to the owner; otherwise continue.
9. Write the measured values and planned `slots`/`shards`/`exclusive` into `scripts/test-set.json` (`provisional: false`), the baseline record and its index line; commit them with the baseline file; confirm `--list` reflects the budget and `scripts/check-run-tests.py` (including the REQ-65 history check) passes.

## Acceptance Criteria
- AC-41 (initial record): `docs/analysis/<date>-test-suite-baseline.md` holds every C-7 unit's wall, user, system and `peak_tree_rss_mib` under each reference interpreter, the validator's per-result `time_ms` and inner counts, the 20 slowest tests per unittest unit, the resource, scale and skip-site inventories, host facts, the revision, and a budget table whose predicted makespan is ≤ 720 s for each reference interpreter; it is indexed in `docs/README.md`.
- AC-19 (baseline part): `scripts/test-coverage-baseline.json` validates against DM-4, its `revision` is the committed parent revision whose 3.12.16 sequential report shows every unit `pass` and every condition `true` or `false`, its `static` equals `--static-inventory` of that revision, and `--compare-coverage` exits 0 for the 3.12.16 and 3.14 reports.
- AC-02 (budget part): `bash scripts/run-tests.sh --list` prints U-01–U-19 with the slots and shards of the budget table, and every unit has `provisional: false`.
- No file under `tests/`, no unit source and `scripts/validate-contracts.sh` differ between this leaf's base and its tip.

## Test Plan
- **Level:** smoke (the delivered artifacts are validated by the runner's own DM-1, DM-4 and DM-7 validation and comparison commands, which fail before this leaf and pass after it).
- **Scenarios:**
  - Missing baseline → `--compare-coverage` exits 2 (RED); after → exits 0 for both interpreters' reports.
  - `--list` → provisional C-7 values before; budget slots/shards and measured values after.
  - Record inspection → every AC-41 element present; makespan ≤ 720 s per interpreter or the documented stop.
  - `git diff <base>..<tip> -- tests scripts/validate-contracts.sh <unit sources>` → empty.
- **Edge cases:** a condition that evaluates differently between the two environments (fix provisioning, never the baseline); a busy host during a profile run (discard and repeat, recording the attempt); a wiped scratchpad virtual environment (recreate per spec A-35 before the run).
