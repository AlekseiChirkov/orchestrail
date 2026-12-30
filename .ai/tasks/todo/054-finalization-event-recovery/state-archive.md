# state-archive — 054-finalization-event-recovery

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Give the owner one recoverable local observation for each accepted finalization, and one provisional triage item for each lost or negative assignment signal. The delivery itself must not wait for the observer, depend on it or change its result.

### Affected Parts
- `scripts/retro_closure.py` (new) verifies retained evidence.
- `scripts/retro_events.py` (new) holds the registry and the observer pass.
- `scripts/retro_hint.py` (new) is the only code on the critical path.
- `scripts/delivery_closure.py` gains one pure sweep function, which forces a digest refresh in the source guard fixtures.
- `workflows/finalization.md` and `workflows/deliver-spec.md` gain one conditional step each.
- Four standalone suites, `scripts/test-set.json`, `scripts/check-run-tests.py`, `scripts/README.md`, `docs/FINALIZATION-EVENTS.md` (new), `docs/README.md` and the generated references.

### Codebase Analysis
- `scripts/phase-finalize.py` — `finish` prints its response and stores only the journal. A dry run on a completed journal returns `complete: true` with status `ready`.
- `scripts/delivery_closure.py` — `accepted_finish` binds a response to the journal, outcomes, paths and marker of a live worktree. It is the reference for the verdicts of the new verifier.
- `scripts/delivery_controller.py` — saves the accepted finish as finalization receipt before closure starts, and writes the terminal report last.
- `scripts/delivery_cleanup.py` — the archive keeps the finalization directory and selected task evidence with digests. It does not hold the state file, which survives in the integrated tree.
- `scripts/delivery_state.py` — strict reading of delivery records and terminal abandonment.
- `scripts/delivery_locks.py` and `scripts/atomic_filesystem.py` — private directories and files, kernel locks and installation without replacement.
- `scripts/finalization_archive.py` — journal validation that works lexically for a root that no longer exists.
- `scripts/usage_telemetry_outcomes.py`, `scripts/usage_telemetry_contract.py`, `scripts/retro_delivery.py` and `scripts/retro_delivery_report.py` — assignment, signal and watermark records, canonical JSON and the installation pattern of finished documents.
- Files read: 12/12 (8 entry-points, 4 deeper). Beyond this budget, short parts of the finalization support, attempt and relocation modules were read, and the workflow checks, suite registration and source guard were searched for pinned text and digests. Relationships were checked by direct search, because CodeGraph could not verify this worktree.

### Open Questions
None

## Archived Solution Design — Variants
- V1. One private JSON registry for each project under one kernel lock, replaced atomically, with immutable files for proofs and results. Advantages: one commit point, existing helpers, readable by the owner. Disadvantage: every change rewrites the file. Risk: growth, which is small at one event for each finished task.
- V2. An SQLite database. Advantages: transactions and unique keys are built in. Disadvantages: a new storage mechanism with side files, its own locking assumptions and a schema that the owner cannot read directly. Risk: partial copies when the directory is saved during a write.
- V3. One file for each event version and signal without a common file. Advantage: no shared writer. Disadvantages: uniqueness, generation, cursor and clock rules span several files. Risk: a crash between two files leaves a state that no reader can order.

## Archived Solution Design — Rejected
- V2 adds a storage mechanism where locking and atomic replacement already exist.
- V3 has no single commit point for a review key and its cursor or for a lease and its successor.
- A call of the observer from the delivery controller was rejected, because its failure or delay could reach a delivery.
- Reuse of `accepted_finish` itself was rejected, because it needs the live worktree that cleanup removes. A comparison table keeps both verdicts equal.
