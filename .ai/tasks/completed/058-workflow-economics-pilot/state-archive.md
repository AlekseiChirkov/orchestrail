# state-archive — 058-workflow-economics-pilot

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Provide an offline protocol and its exact calculations that decide whether a complete workflow lowers the recurring cost for each independently accepted result against ordinary work, without losing quality, autonomy or safeguards. The task delivers calculations, gates and synthetic fixtures. It runs no trial.

### Affected Parts
- `scripts/economics_protocol.py`, `scripts/economics_ledger.py`, `scripts/economics_statistics.py`, `scripts/economics_planning.py` and `scripts/economics_decision.py` (new) hold the pure parts.
- `scripts/golden_report.py` gains one separate view after its existing functions.
- `scripts/workflow-economics.py` (new) is the private command.
- Six new `scripts/check-economics-*.py` suites, `scripts/test-set.json` and `scripts/check-run-tests.py` hold and register the checks.
- `docs/WORKFLOW-ECONOMICS.md` (new), `docs/README.md`, `docs/GOLDEN-RUNS.md` and `scripts/README.md` describe use, limits and rollback.
- `tests/fixtures/validator-runtime/source_guard_exceptions.json` pins the digest of `scripts/golden_report.py`, and `source_guard.py` pins the digest of that manifest. Both need a reviewed refresh.

### Codebase Analysis
- `scripts/golden_report.py` — `_paired_cost_ratio`, `_paired_intervals` and `_sample_indices` give a seeded SHA-256 resampling of whole tasks for a ratio. An undefined draw already withholds the ratio. Weights, strata, absolute savings, shadow arm and multiplicity across cells are absent. Interval ranks use another rounding rule, so the new ranks are separate.
- `scripts/golden-eval.py` — imports the report only for the `report` command. Its digest is pinned in many guard entries, so it stays unchanged.
- `tests/golden-runs.py` — exercises the report through that command and checks the operating manual. Every option named in `docs/GOLDEN-RUNS.md` must belong to an existing example, so new options are documented elsewhere.
- `scripts/testing_pilot.py` — fixed testing-method arms, kept apart.
- `scripts/retro_delivery.py` — validated envelope, disjoint expense references, decisions and report. Its public report has totals without expense IDs, so deduplication needs the private envelope as well.
- `scripts/retro_delivery_report.py` and `scripts/atomic_filesystem.py` — linked immutable revisions and installation without replacement.
- `scripts/usage_telemetry_contract.py` and `scripts/usage_telemetry_outcomes.py` — canonical bytes, digests, decimals and exact ratio text.
- `scripts/run-tests.py` with `scripts/check-run-tests.py` — every `scripts/check-*.py` must be a registered unit, in a pinned order with pinned starting values.
- `tests/fixtures/validator-runtime/source_guard.py` with its README — refresh procedure and dependency digests.
- `scripts/obligation_coverage.py` and `docs/OBLIGATION-COVERAGE.md` — finished records with their validator and a pure comparison of two arms for one task. The result of a comparison has no validator.
- Files read: 12/12 (8 entry-points, 4 deeper). Consumers read as specifications: 055, 056, 057, 059, 060 and 063.
- CodeGraph is unavailable here (`scope-unverified`), so relationships were checked by direct search.

### Open Questions
None

## Archived Solution Design — Variants
- V1. Five pure modules for protocol, ledger, statistics, planning and verdict, one separate view in `scripts/golden_report.py` that joins them, and one small private command. Advantages: the parts are tested alone and four of them can be built at the same time, existing methods keep their code, and rollback is not calling the view. Disadvantage: the joining leaf carries the integration risk. Risk: two parts read one term differently, covered by frozen shapes, worked examples and equality with direct calls.
- V2. Put all functions into `scripts/golden_report.py` and add a subcommand to `scripts/golden-eval.py`. Advantage: one known command. Disadvantages: a module of 1064 lines grows about threefold, every leaf edits one file, and about fifteen pinned digests of the dispatcher change. Risk: a regression in a released report.
- V3. Extend `scripts/testing_pilot.py` with economic arms. Advantage: it already has three arms and a ledger. Disadvantages: its arms and policy are fixed to testing methods and its reserve must stay untouched. Risk: evidence of two studies mixes.

## Archived Solution Design — Rejected
- V2 makes every part edit one released module and its dispatcher, and it changes many pinned digests for no additional result.
- V3 would mix two studies and break the rule to leave the testing-method pilot and its reserve unchanged.
