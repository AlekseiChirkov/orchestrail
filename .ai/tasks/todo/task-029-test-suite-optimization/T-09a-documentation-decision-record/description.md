## Goal
The runbook, `scripts/README.md`, `docs/USAGE.md` and `docs/GOLDEN-RUNS.md` document the all-tests command, the ceiling and its verdicts, the measurement procedure, the reference host and interpreters with their `pytest` provisioning, the sequential fallback, the coverage baseline and review procedures and the two previously undocumented suites, with measured values instead of the 34–52 minute claim; the delivery ADR and ADR-0018's status are prepared for the Orchestrator.

## Context
- Dependencies: T-08 (final runner behaviour and the latest measured values).
- Constraints: `scripts/sync.sh` and the runbook `## Commands` keys stay unchanged (REQ-58, A-10, A-11); `docs/USAGE.md` lines pinned by the identity ledger are refreshed in the same change when lines above them move (`.ai/principles/coding.md → Documentation`); the ledger heading is never quoted verbatim; numbers quoted in docs come from recorded measurements (the T-08 measurement until T-09b's record refreshes them); `.ai/adr/` and `.ai/adr/index.md` are shared files, so the ADR text, its index row and the ADR-0018 status change are returned as an exact delta for the Orchestrator to apply in this leaf's branch (`contract-orchestration-state → ## Shared-file discipline`); the ADR records D-01–D-06, the test-set definition, the coverage invariant and the validator concurrency design and promotes or supersedes the provisional ADR written at Discovery; no planning identifiers in product documentation (P8).
- Reason: one component (operator documentation and the decision record) with one criteria cluster (AC-47).

Off-limits: inherited task Off-limits; `scripts/sync.sh`; runbook `test:`, `lint:`, `build:` values; any code change.

## Scope
- **In scope:** REQ-55 documentation in the four named files (the 3.14 environment procedure of spec A-35 and the 3.12.16 procedure in `docs/GOLDEN-RUNS.md`; `scripts/check-inventory-amendment.py` and `scripts/check-knowledge-inventory.py` documented); replacement of `.ai/context/runbook.md:28`'s 34–52 minute claim; the REQ-56 ADR delta; a documentation contract test in `scripts/check-run-tests.py` (RED first) asserting the REQ-55 items and the absence of the old claim; identity-ledger refresh if `docs/USAGE.md` pinned lines move.
- **Out of scope:** the acceptance measurement and record (T-09b); `.ai/memory/*` updates (Orchestrator at finalization).
- **Target files:** `.ai/context/runbook.md`, `scripts/README.md`, `docs/USAGE.md`, `docs/GOLDEN-RUNS.md`, `scripts/check-run-tests.py`, `.ai/tasks/completed/task-002-git-source-of-truth/state.md` (only if pinned lines move); Orchestrator-applied: `.ai/adr/<NNNN>-task-029-test-suite-optimization.md`, `.ai/adr/index.md`, `.ai/adr/0018-task-06-1-bounded-validator-runtime.md` (status line).

## Steps
1. Add a documentation contract test to `scripts/check-run-tests.py` asserting that each of the four documents names `bash scripts/run-tests.sh`, the 900 s ceiling with its verdicts including the busy-host warning, the measurement procedure, the reference host, both reference interpreters and their `pytest` provisioning, `--sequential`, the coverage baseline and approved-change and review procedures as REQ-55 assigns them, that the two previously undocumented suites are named, and that no document claims 34–52 minutes; run it and record RED.
2. Update `.ai/context/runbook.md` (procedure, verdicts, reference host and interpreters, sequential fallback, measured values replacing the old claim) without touching `## Commands`.
3. Update `scripts/README.md` and `docs/USAGE.md` (command, options, exit codes, verdicts, coverage baseline workflow, approved changes and the independent review obligation); refresh any moved identity-ledger rows.
4. Update `docs/GOLDEN-RUNS.md` with both interpreters' `pytest` provisioning (3.12.16 through `MISE_PYTHON_VERSION`; 3.14 with `venv --without-pip` plus an external pip) and the golden suite's place as unit U-02, sharded per the budget.
5. Draft the ADR (Status, Context, D-01–D-06, test-set definition, coverage invariant, validator concurrency design, alternatives, consequences, verification placeholder for T-09b), its index row and the ADR-0018 status line, and return them as an exact delta.
6. Run the documentation test, `python3 -I scripts/lint-instructions.py`, `bash scripts/measure-context.sh check --root .` and one complete default validator run alone on the host (ledger and hygiene); confirm `git diff 1c048be -- scripts/sync.sh` is empty.

## Acceptance Criteria
- AC-47 (documents): each of `.ai/context/runbook.md`, `scripts/README.md`, `docs/USAGE.md` and `docs/GOLDEN-RUNS.md` states the REQ-55 items assigned to it, none claims 34–52 minutes, and the documentation contract test passes.
- AC-47 (decision and preflight): the returned ADR delta records D-01–D-06, the test-set definition, the coverage invariant and the validator concurrency design with status Accepted once T-09b verifies it, its index row is Accepted, ADR-0018's status names it, and `git diff 1c048be -- scripts/sync.sh` is empty.
- The complete default validator passes on this leaf's tip, including the identity-ledger check.

## Test Plan
- **Level:** smoke (a documentation contract test that fails before the documents change and passes after; the complete validator as the existing validating tool).
- **Scenarios:** documentation test RED → GREEN; validator run green; `git diff` of `scripts/sync.sh` empty; ADR delta content checked against D-01–D-06.
- **Edge cases:** a moved `docs/USAGE.md` pinned line (ledger row refreshed in the same change); the ledger heading accidentally quoted (forbidden); numbers that T-09b later changes (refreshed in the record commit).
