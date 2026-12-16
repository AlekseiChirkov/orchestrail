# state-archive — task-029-test-suite-optimization

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Every run of all tests on the owner's reference machine finishes within 900 s of wall time from a cold start under each reference interpreter (CPython 3.12.16 and the system CPython 3.14), with the same tests executed and passing as before. The delivery adds an explicit, guarded test-set definition and one entry point `bash scripts/run-tests.sh` (launcher, engine, unit bootstrap) that runs every unit with process isolation, reports per-unit timings and coverage, enforces the ceiling on a quiet host, warns on a busy host and fails on coverage loss; it completes spec 008's validator acceptance-group concurrency and opt-in timing; profiles every unit before optimizing; applies only coverage-preserving levers; and records documentation, an ADR and a two-interpreter acceptance measurement.

### Affected Parts
- New standalone runner outside the frozen validator inventory: `scripts/run-tests.sh` (launcher in the style of `scripts/measure-context.sh`), `scripts/run-tests.py` (engine: definition, execution, ownership, ceiling, coverage tooling, scheduling), `scripts/run_tests_unit.py` (unittest bootstrap), `scripts/test-set.json` (DM-1), `scripts/test-conditions.json` (DM-7), `scripts/test-coverage-baseline.json` (DM-4), `scripts/check-run-tests.py` (fixture suite, unit U-18).
- Contract validator `scripts/validate-contracts.sh`: opt-in DM-5 results file, per-group logs and `time_ms` lines (REQ-43, REQ-43a), then an acceptance-group scheduler between `# >>> acceptance scheduler` / `# <<< acceptance scheduler` markers with jobs validation after the warning call (REQ-38–REQ-42, REQ-60, REQ-61). Every outer-result change goes through `tests/fixtures/validator-runtime/inventory-amendment.json`, a source-guard re-pin and identity-ledger refresh (REQ-44, C-5).
- Prerequisite repairs: `scripts/controller-step.py` forward annotation under Python 3.11–3.13 (REQ-52); `scripts/check-lint-instructions.py` only if the loaded 10-run check fails (REQ-51).
- Suites changed by levers chosen from the profile (REQ-47–REQ-50, REQ-53): candidates `tests/golden-runs.py` (sharding), `scripts/check-inventory-amendment.py` (shared setup), `tests/git-rails.sh` and `scripts/check-capture-output.py` (clocks), validator scanners (single pass).
- Records: `docs/analysis/<date>-test-suite-baseline.md`, `docs/analysis/<date>-test-suite-acceptance.md`, `docs/README.md` index; documentation `.ai/context/runbook.md`, `scripts/README.md`, `docs/USAGE.md`, `docs/GOLDEN-RUNS.md`; a new ADR and ADR-0018's status.
- Unchanged by contract: `scripts/sync.sh`, the runbook `test:`/`lint:`/`build:` keys, the 3.11 Python floor.

### Codebase Analysis
Spec citations were re-verified at the worktree base `af4596d` (the spec was verified at `1c048be`; `git diff --stat 1c048be..af4596d` touches only `scripts/capture-output.py`, `scripts/check-capture-output.py`, `scripts/check-phase-finalize.py`, `scripts/phase-finalize.py` and specification files, so every cited validator, `tests/` and `scripts/sync.sh` line is unchanged).

Files read (source budget):
1. `scripts/validate-contracts.sh` (targeted ranges) — read to verify `set -e` at `:7`, the `cd` at `:566`, the warning call at `:583`, `check` at `:589–613`, the acceptance region `:5183`–`:5550` with wrappers that discard output (`>/dev/null 2>&1` at `:5184`; `output=…|| tail` at `:5520–5526`), tracked hygiene at `:5552–5566`, the nested guard at `:6135–6143`, the oracle/characterization/warning tail and the summary/exit at `:6175–6188`; 38 focused flags dispatch between `:45` and `:555` with `exec`. All match the spec.
2. `scripts/controller-step.py` (grep) — read to verify the defect: `journal_document(..., context: Context | None = None)` at `:739` precedes `class Context` at `:801` with no `from __future__ import annotations`; eager evaluation fails before 3.14.
3. `tests/golden-runs.py` (`:50–58`, tail) — read to verify optional `pytest`, the module-level `requires_pytest = unittest.skipUnless(...)` alias and `main()` using `unittest.main(exit=False)` with exit 3 when `pytest` is missing.
4. `scripts/check-lint-instructions.py` (`:15–25`) — read to verify `CHECKER_TIMEOUT = 120` as a hang guard.
5. `scripts/sync.sh` (`:60–75`) — read to verify the preflight order (validator, three finalization suites with `python3` and no `-I`, `measure-context.sh check`) that REQ-58 freezes.
6. `scripts/measure-context.sh` — read to verify the launcher pattern (Python 3.11 probe with `-I`, exit 3, `exec python3 -I <engine>`).
7. `tests/fixtures/validator-runtime/README.md` — read to verify the re-pin procedure every validator or `tests/` edit must follow (inventory digest, manifest digest in `source_guard.py`).
8. `scripts/check-inventory-amendment.py` (`:30–60`, deeper) — read to verify the per-test `setUp` that rebuilds an isolated tree for each of its four tests (shared-setup lever candidate, REQ-47).

Tracked suite inventory (`git ls-files`): fourteen `scripts/check-*` files plus `tests/golden-runs.py`, exactly the sources of C-7 units U-02–U-17 and U-19; `scripts/check-run-tests.py` (U-18) is new. 168 top-level `tests/*.py|*.sh` files exist for the REQ-03 reachability scan.

Knowledge read outside the budget: spec 029 (whole), `.ai/tasks/completed/task-008-test-suite-runtime/plan.md` and `state.md:60–80` (undelivered W3/W5 and why: DEBUG-trap regressions, missing portable cgroup ownership fallback), `.ai/memory/architecture.md → ## Contract validator runtime — partial delivery, owner-closed`, `.ai/context/runbook.md:1–60`.

Files read: 8/12 (7 entry-points, 1 deeper).

### Open Questions
None. The seven owner questions are answered in the spec (Clarifications, Session 2026-12-03); remaining gaps are class A and resolved below.

## Archived Solution Design — Variants
- **Variant 1 — standalone runner plus in-validator acceptance scheduler, profile-first (the spec's design).** A Python 3.11+ standard-library runner (`scripts/run-tests.sh` launcher, `scripts/run-tests.py` engine, `scripts/run_tests_unit.py` bootstrap) outside the frozen inventory owns the test set, process isolation, coverage and the ceiling guard; the contract validator gains opt-in results, group logs and timing, then an internal scheduler for its 37 acceptance groups with an inline one-job path. Order: runner core → coverage tooling → validator observability → prerequisite repairs → profile and committed coverage baseline → runner parallelism → validator concurrency → levers chosen from the budget → documentation, ADR and acceptance. Advantages: matches every REQ and C-1–C-8; keeps `scripts/sync.sh` and the validator's no-argument behaviour; each step has deterministic fixtures; rollback through `--sequential` and `ORCHESTRAIL_TEST_JOBS=1`. Disadvantages: two concurrency layers; many frozen-inventory amendments and guard re-pins; long measurement leaves. Risks: validator concurrency repeats spec 008's regressions (mitigated by D-02 and byte-identical jobs-1/jobs-4 output); the ceiling may still be missed (explicit decision points).
- **Variant 2 — validator-centric.** Register every standalone suite and the golden suite as new acceptance groups and parallelize only inside the validator; no separate runner. Advantages: one entry point already used by sync. Disadvantages: every suite becomes a frozen-inventory amendment; the sync preflight would run all tests (violates REQ-58, A-10, A-11); no per-test coverage records or ceiling guard outside Bash; ADR-0029 Decision 3 keeps these suites standalone. Risks: high blast radius on the validator and on deploys.
- **Variant 3 — runner-only parallelism.** Keep the validator sequential and run its acceptance groups as separate runner units through focused flags. Advantages: no validator scheduler. Disadvantages: focused paths differ from the full-run expressions (spec 008 REQ-11) and would drop coverage from the sync preflight; violates REQ-38–REQ-41 and REQ-60–REQ-61. Risks: silent coverage divergence between the runner and sync.

## Archived Solution Design — Rejected
- Variant 2 (validator-centric): breaks REQ-58/A-11 by moving all suites into the sync preflight, multiplies frozen-inventory amendments and contradicts ADR-0029 Decision 3.
- Variant 3 (runner-only parallelism through focused flags): focused paths differ from full-run expressions (spec 008 REQ-11) and the validator requirements REQ-38–REQ-41 would be unmet.
- A cgroup v2 ownership backend: spec 008's candidate lacked a portable ownership fallback; subreaper plus marker attribution is the specified mechanism (A-26).
- DEBUG-trap timing: caused unresolved compatibility regressions in spec 008 (D-02).
- Pytest with a parallel plugin, loading test modules to enumerate ids, parsing verbose unittest output, cross-run caching, medians or retries (spec Notes → Rejected alternatives).
