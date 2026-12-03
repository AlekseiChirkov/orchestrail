## Goal
The levers that the baseline budget assigns are applied without coverage loss, and a full parallel quiet-host measurement under each reference interpreter confirms a wall time within the plan — or the run stops here and reports the profile to the owner.

## Context
- Dependencies: T-05 (budget table, scale inventory, lever plan), T-06 (parallel runner and sharding), T-07 (validator concurrency).
- Constraints: only levers that need no owner approval: sharding and slot changes in `scripts/test-set.json`; shared fixture setup with the REQ-47 teardown digest check; injected clocks that keep at least one real-time test per deadline mechanism, assert the same deadline values and carry a `clock-injected` approved change naming the retained test (REQ-49); single-pass replacements for checks costing ≥ 10 s that start one process per line or file, byte-identical on the current tree and characterization fixtures (REQ-50); reduced scale only with a REQ-22-complete `reduced-scale` record whose evidence file states the original and reduced value and every boundary crossed (REQ-53, D-05); making an exclusive unit non-exclusive only after 10 consecutive passing runs under one busy loop per usable CPU (REQ-46); a contention failure is root-caused and handled by exclusivity, a resource token or a raised watchdog, never a retry; every suite edit under `tests/` or in the validator re-pins the guard and, for outer results, amends the inventory (REQ-44); approved changes go into `scripts/test-coverage-baseline.json` only through `--write-baseline --previous` or an equivalent edit that the REQ-65 history check accepts, with `approval_reference` never naming an `.ai/` path (P8); the independent review confirms REQ-63 and REQ-53 statements.
- Reason: one component (making the budget real) with one criteria cluster (AC-42, AC-43 clock/scale parts, AC-45, the REQ-46 update and the pre-acceptance measurement); it is decision point 2 of the run. If the budget assigns levers to more than one independent suite with separate criteria, the runtime tripwire promotes this leaf to a composite with one child per suite (`procedure-subtask-promotion → ## Runtime self-correction (tripwire)`).

Off-limits: `removed`, `skipped`, `count-reduced` and `unit-removed` changes (owner-only); weakening any assertion, deleting any table row or `subTest` parameter set; wall-time assertions inside tests; cross-run caches (REQ-48); inherited task Off-limits.

## Scope
- **In scope:** each lever in the budget's lever plan, its tests, its approved-change and evidence records; REQ-46 table updates when a measurement contradicts the plan by more than 20 %; one full parallel quiet-host cold-start measurement per reference interpreter (not the acceptance series) with coverage comparison.
- **Out of scope:** documentation of the final procedure (T-09a); the acceptance series (T-09b).
- **Target files:** determined by the lever plan; candidates are `scripts/test-set.json`, `tests/golden-runs.py`, `scripts/check-inventory-amendment.py`, `tests/git-rails.sh`, `scripts/check-capture-output.py`, `scripts/validate-contracts.sh` scanners, `scripts/test-coverage-baseline.json` (approved changes only), `tests/fixtures/validator-runtime/` guard and amendment records, `docs/analysis/<date>-test-suite-baseline.md` (budget updates and evidence files).

## Steps
1. List the lever plan from the baseline record with the expected saving and the evidence each lever needs; confirm no lever requires owner approval.
2. For each shared-setup lever, write the REQ-47 digest check first (a temporary test that writes into the shared fixture must make teardown fail), then move construction to class or module setup.
3. For each clock lever, keep or add the real-time test per deadline mechanism, write the injected-clock test asserting the same deadline values, then replace the real waits; prepare the `clock-injected` record.
4. For each single-pass lever, pin the original implementation's result strings and diagnostics on the current tree and on the characterization fixtures, then replace it and compare byte for byte.
5. For each reduced-scale lever, write the evidence file (original value, reduced value, every boundary and the assertions that cross it) before changing the value.
6. Apply sharding, slot and exclusivity changes in `scripts/test-set.json`; for a unit made non-exclusive, run it 10 consecutive times under one busy loop per usable CPU and record the runs.
7. Record approved changes in the coverage baseline (with `--previous` semantics) and confirm `scripts/check-run-tests.py`, including the REQ-65 history check, passes.
8. On a quiet host after a cold start, run `bash scripts/run-tests.sh --report-dir <new>` once with each reference interpreter (one after the other, never concurrently) under `/usr/bin/time -v`; record wall, verdict, coverage comparison and per-unit times; update the budget table where a unit deviates by more than 20 %.
9. Decision point 2: if either measurement exceeds 900 s, or the margin to 810 s cannot be explained, and no remaining lever avoids owner approval, stop and report the profile and shortfall to the owner; otherwise continue.

## Acceptance Criteria
- AC-42 (each shared-setup lever): with a temporary test that writes into the shared fixture, the suite fails in teardown on the digest; with a test that only runs `git status` there, or with no extra test, it passes.
- AC-43 (clock and scale parts): every `clock-injected` record names a retained real-time test that exists and passes, and every REQ-53 scale-inventory value equals its baseline value or has a REQ-22-complete `reduced-scale` record whose evidence file names the original value, the reduced value and every required boundary.
- AC-45 (each single-pass lever): the original and new implementations produce byte-identical result strings and diagnostics on the current tree and on the characterization fixtures.
- The full parallel measurement under each reference interpreter exits 0 with an empty `coverage_comparison.violations` and a wall time ≤ 900.000 s on a quiet host, recorded with its report path in the baseline record; or the leaf stops with the documented owner report.

## Test Plan
- **Level:** integration (suites run as subprocesses; equivalence and digest checks) and smoke (full runner measurement with coverage comparison).
- **Scenarios:** one per criterion above, as listed in Steps 2–8.
- **Edge cases:** a lever that saves less than planned (budget update, not a retry); a lever that changes a test's identity (`renamed` record with independent review); shared fixture mutated by `.git/index` refreshes (excluded per REQ-47); a 3.14-only slowdown that changes the critical path.
