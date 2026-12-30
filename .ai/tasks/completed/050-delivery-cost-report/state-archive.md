# state-archive — 050-delivery-cost-report

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Explain the resources consumed and the independently accepted results of one selected closure. Failed, stopped and shared work stays in the totals, delivery itself does not change and ordinary retrospectives keep their output.

### Affected Parts
- `scripts/retro_delivery.py` (new) holds the pure transform.
- `scripts/retro_delivery_report.py` (new) holds the argument guard, authority check and publication.
- `scripts/usage_telemetry_outcomes.py` gains the optional assignment and signal adapter.
- `workflows/retro.md` gains the delivery invocation and one optional exact selection in the existing loader.
- `scripts/check-delivery-cost.py` (new) and `scripts/test-set.json` hold the standalone checks. The frozen validator inventory stays unchanged.
- `docs/USAGE-TELEMETRY.md` and the command references describe operation and rollback.

### Codebase Analysis
- `workflows/retro.md` — the only log reader. It snapshots the whole store before filtering, so the guard must run earlier.
- `scripts/usage_telemetry_outcomes.py` — verifies acceptance revisions, yet its ratio stays complete when a second required decision is absent.
- `scripts/usage_telemetry_report.py` — reconciles responses within one corpus and cannot recognize a parent total labeled as another attempt.
- `scripts/usage-report-publish.py` and `scripts/atomic_filesystem.py` — protected directory checks, mode 0600 and atomic installation without replacement.
- `scripts/usage-telemetry.py` and `scripts/usage_telemetry_ingest.py` — signed analysis authority, trusted key location and RSA verification.
- `scripts/usage_telemetry_contract.py` — canonical bytes, bounded values, decimals and UTC times. `scripts/usage_telemetry_duration.py` — interval unions per clock.
- `scripts/test-set.json`, `scripts/run-tests.py` and `scripts/validate-contracts.sh` — a new check suite must be a registered unit, and the validator inventory is frozen.
- Files read: 12/12 (8 entry-points, 4 deeper). Test style was sampled from `tests/usage-accepted-outcomes.py` and `tests/usage-retrospective-integration.py`.
- CodeGraph was unavailable for this worktree (`scope-unverified`), so relationships were checked by direct search.

### Open Questions
None


## Archived Solution Design — Variants
- V1. A pure transform in `scripts/retro_delivery.py` with a separate guarded command in `scripts/retro_delivery_report.py`. Advantages: the transform is testable without files, trust checks stay in one place. Disadvantage: two modules. Risk: the command could bypass the transform's validation, covered by one shared report validator.
- V2. Extend `usage_telemetry_report.py` and the signed corpus analysis with delivery records. Advantage: one analyzer. Disadvantages: every existing consumer sees a larger schema and the corpus calculator still trusts attempt labels. Risk: changed bytes in existing reports.
- V3. Compute the report inside the `workflows/retro.md` loader with jq. Advantage: no new module. Disadvantages: no exact decimals, no signature verification and no atomic publication. Risk: the guard would run after the store snapshot.


## Archived Solution Design — Rejected
- V2 changes shared report schemas and keeps the mislabeled subtotal hazard.
- V3 cannot verify authority before the store is read.

