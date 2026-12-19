# state-archive — task-040-delivery-recovery-and-abandonment

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis
### Goal
Make an interrupted delivery diagnosable and recoverable at the next delivery invocation. Preflight identifies every unresolved delivery record in the Git common directory (specification, target, stage, outstanding intent, pending provider effects). Recovery runs under the existing exclusive writer lease, reconciles the original record against authoritative repository, pull request, commit, specification and task evidence, binds verified moved paths to the original identity, and resumes finalization and closure. When recovery is impossible and no provider effect is uncertain, the owner may abandon the exact record with a reason: an audited terminal disposition that never marks finalization or delivery complete. The requested delivery then rechecks all records and its original preflight and continues.

### Affected Parts
- `scripts/delivery_state.py`: record loading and migration, `WriterLease.require_resolved`, `Lease.__enter__` exclusion scan, `resume` binding, new terminal abandonment disposition (versioned, digest-bound confirmation receipt, evidence disposition), exclusion semantics for abandoned records.
- `scripts/delivery_controller.py`: reconciliation of an outstanding intent and pending provider effects for a recovery target; recovery-evidence receipts; abandonment gating (REQ-08); continuation facts for `report`.
- `scripts/delivery-session.py`: new session actions for blocker discovery, recovery lease, reconcile, abandon and replay; `--standalone` and bind paths report blockers before binding a run.
- `scripts/delivery_git.py` (read for PR and ancestry evidence helpers) and `scripts/delivery_closure.py` (moved-path evidence): used by recovery, edited only if a helper must be shared.
- `workflows/deliver-spec.md` Guard and `rules/contract-delivery.md` (`## Invocation and ownership`, new recovery and abandonment section): authority for a recovery of a different record and for abandonment, live owner confirmation, scoped child handoffs.
- Documentation and records: `.ai/memory/architecture.md`, `.ai/context/runbook.md`, a new ADR and its index line, `docs/` only if analysis is needed.
- Tests: `scripts/check-delivery-state.py`, `scripts/check-delivery-controller`-style cases in the existing delivery check scripts, `scripts/check-delivery-workflows.py`, `scripts/check-delivery-handoffs.py`. All are already registered units in `scripts/check-run-tests.py`; new cases go into those files so the unit inventory and coverage invariant stay unchanged.

### Codebase Analysis
- `scripts/delivery_state.py` (entry point): records are JSON under `<common-dir>/orchestrail-delivery/<sha256(identity)>.json` with `schema_version: 1`; `load_record` validates `stage`, `receipts`, `identity` and `intent`. `WriterLease` takes a non-blocking `flock` on `lock`; `require_resolved` refuses any record with an intent or pending provider effects (used by standalone sessions). `Lease.__enter__` refuses another delivery when any other record has an intent or pending effects, or when the spec already belongs to a record with a different identity. `resume` finds the unique record by original, current or archived spec path and rejects target, origin or repository ID mismatch. `spec_current` may only be the original or its `completed/` archive path and is set only when accepting Finalization.
- `scripts/delivery_controller.py`: `Checkpoints` owns stage intents and receipts; `report` builds the terminal report from receipts and records `terminal_report`. A record in stage `complete` is the only successful terminal one. Provider effects are tracked with `pending_provider_effects` and `provider_retry_deadlines`; publication reconciliation is `reconcile_publication`, `confirm_unapplied` and `poll_pending`.
- `scripts/delivery-session.py`: JSON-line dispatcher; binds with `bind` or `resume`, then holds `Lease` for the process lifetime. A blocked bind returns `ok:false` with the error only; no blocker listing exists.
- Live evidence: `.git/orchestrail-delivery` holds four records; one (spec 032) is stage `integration` with a blocked terminal report and `intent: null`, so it does not exclude other runs today; the recorded scenario (external merge, branch deleted, spec archived) leaves an obsolete intent that excludes every other delivery indefinitely.
- `scripts/check-delivery-state.py`: unittest fixtures create a disposable repository with an `origin` remote, bind specs and exercise Lease, resume and child snapshots; new state cases extend these fixtures. `scripts/check-run-tests.py` registers the six delivery check scripts as units, so extending them keeps the inventory frozen.
- Files read: 7/12 (4 entry-points, 3 deeper): `scripts/delivery_state.py`, `scripts/delivery-session.py`, `scripts/delivery_controller.py` (partial), `scripts/check-delivery-state.py`, `scripts/check-delivery-workflows.py`, `scripts/check-run-tests.py` (registration lines), `rules/contract-delivery.md` and `workflows/deliver-spec.md` read as knowledge/spec files.

### Open Questions
None.

## Archived Solution Design — Variants
- Variant 1 — extend the existing delivery records and session in place. The record gains one additive, versioned `abandonment` disposition and recovery evidence receipts; a recovery binding resolves the exact persisted identity key and takes the same `WriterLease`; the session gains read-only `blockers` plus `recover`, `abandon` and `recheck` actions that require structured live-owner authorization. Advantages: one writer, one lock, one validator (`load_record`), existing reconciliation functions reused, legacy records stay readable. Disadvantages: `delivery_state.py` and `delivery_controller.py` grow; the recovery binding must be careful not to weaken the new-run exclusion. Risks: confusing the recovery target with the requested target (mitigated by keeping both in separate fields and by tests).
- Variant 2 — a separate recovery module with its own journal and lock beside the delivery records. Advantages: smaller diffs in the existing modules. Disadvantages: a second lock and second source of truth for the same effects, which breaks the single exclusive-lease invariant and the fail-closed reconciliation contract; two files to keep consistent after a crash. Risks: split-brain between the journal and the delivery record.
- Variant 3 — document a manual owner procedure only (edit or delete the record by hand, runbook text). Advantages: no code. Disadvantages: the journal is edited by assertion, which the spec forbids; no audit, no digest-bound confirmation, no idempotent replay. Risks: false reconciliation losing unintegrated work.

## Archived Solution Design — Rejected
- Variant 2: a second journal duplicates the lease and effect state and creates split-brain after a crash.
- Variant 3: manual edits rely on journal assertion and leave no audited confirmation.
