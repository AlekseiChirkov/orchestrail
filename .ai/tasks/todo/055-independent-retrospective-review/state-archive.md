# state-archive — 055-independent-retrospective-review

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Turn each verified closure and each provisional signal into one bounded, independently checked decision with a stated depth of review. The review works offline on records that already exist. It starts no trial, calls no model and reads no run log.

### Affected Parts
- `scripts/retro_triage.py`, `scripts/retro_assessment.py`, `scripts/retro_trials.py`, `scripts/retro_audit.py` and `scripts/retro_summary.py` (new) are pure parts over plain records.
- `scripts/retro_journal.py` (new) stores the ordered records.
- `scripts/retro_review.py` (new) holds the operations, the readers of foreign records and the command.
- Seven new suites `scripts/check-retro-triage.py`, `-assessment`, `-trials`, `-audit`, `-summary`, `-journal` and `-review`.
- `workflows/retro-review.md` (new) and `docs/RETROSPECTIVE-REVIEW.md` (new) describe the procedure and its limits.
- Existing files that change: `scripts/test-set.json`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/README.md`, `docs/README.md`, `docs/PIPELINE.md`, `docs/USAGE.md`, `docs/reference/commands.md` and `docs/reference/manifest.json`.

### Codebase Analysis
- `workflows/retro.md` — the only reader of the run log. The part on observations and hypotheses still exists, now after the delivery route. Its digest is pinned in the source guard, so it stays unchanged.
- `scripts/retro_events.py` — `Registry.snapshot` returns the rows under `registry` and only for the status `unchanged`. It contains lease tokens. `Registry.proof` holds the corrections.
- `scripts/obligation_coverage.py` — `validate_coverage` returns nothing. The list `missing` also holds failed and inconclusive checks.
- `scripts/economics_view.py`, `scripts/economics_decision.py`, `scripts/economics_protocol.py` and `scripts/economics_ledger.py` — `delivery_expenses`, `absolute_savings_view`, `frozen_digest` and the fields of `economics_report`. A finished report never proves that a flag is absent, and a stated hard loss gives `failure` also without verified evidence.
- `scripts/retro_delivery.py` — `validate_report` accepts a finished report with status, gaps, totals and flags. The report has no expense IDs.
- `scripts/retro_delivery_report.py` — private reads, protection of the log store by file identity and the pattern of linked immutable revisions.
- `scripts/usage_telemetry_contract.py` — canonical JSON, digests, decimals, identifiers and times.
- `scripts/usage_telemetry_outcomes.py` — assignment records with root and depth, signals and projected spend with zero acceptances.
- `scripts/atomic_filesystem.py` and `scripts/delivery_locks.py` — installation without replacement and checks of private directories.
- `scripts/check-lint-instructions.py` — holds the complete list of workflow names by phase. A new workflow without an entry fails there.
- `scripts/check-run-tests.py` with `scripts/test-set.json` — pinned order and starting values of the suites.
- `scripts/validate-contracts.sh` — its existing loop requires every workflow name in `docs/USAGE.md`. No new check is added to the file.
- `scripts/parallel_evidence.py` — graph and digest rules of the plan.
- `scripts/gen-docs.py` — generated command reference and manifest.
- Files read: 12/12 (8 entry-points, 4 deeper) for the first plan. A second reading compared the plan with the delivered predecessors and the merged economic protocol. The source guard fixtures, the identity ledger of `docs/USAGE.md` and the workflow readers were searched for pinned text only. Consumers read as specifications: 056, 057 and 063.
- CodeGraph is unavailable here (`scope-unverified`), so relationships were checked by direct search.

### Open Questions
None

## Archived Solution Design — Variants
- V1. Five pure parts for depth, assessment, trials, audit and summary, one journal of immutable chained files, and one module that joins them and offers the command. Advantages: every rule is tested alone, six leaves can be built at the same time, and the order of steps is visible in the files. Disadvantage: the joining leaf is large. Risk: a wrong join, covered by equality with direct calls and by order tests.
- V2. One module `scripts/retro_review.py` with one replaced state file. Advantage: fewer files. Disadvantages: every leaf edits the same file, and a replaced file cannot show that the seal came before the draft. Risk: the central promise rests on a time field that can be edited.
- V3. Extend the event registry of the observer with review fields. Advantage: one store. Disadvantages: it changes a foreign format, its lease rules and its tests, and mixes evidence of closure with opinions. Risk: a review defect blocks the recovery of finalization events.

## Archived Solution Design — Rejected
- V2 cannot show an order, because its single file holds only the latest state, and all leaves would edit it.
- V3 changes the format and the lease rules of the finalization observer and can block its recovery.
