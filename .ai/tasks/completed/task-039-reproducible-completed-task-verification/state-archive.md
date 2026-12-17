# state-archive — task-039-reproducible-completed-task-verification

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis
### Goal
Make validation of completed task directories independent of machine-local finalization journals: `finish` writes an immutable tracked record per task under `.ai/finalization-records/`, the validator path reads it for completed tasks (keeping re-derivation for active tasks), a journal-backed `export-record` subcommand serves tasks finalized earlier (029 and 036), delivery closure carries the record to the integration branch, and the changed trust model is recorded in rule text and an ADR. Task 036's missing `## Spec Sync` record is a separately gated deliverable.

### Affected Parts
- `scripts/phase-finalize.py`: `finish` writes the record before the completion marker and exposes `finalization_record: {path, sha256}`; new `export-record` subcommand.
- `scripts/finalization_evidence.py`: validator path reads the record (composite rows via a synthesized journal, retroactive rows via the `evidence` argument), journal/record comparison, unreadable-record refusal, "no persisted record exists" reason.
- `scripts/delivery_closure.py`: `closure_delta` adds the record path from `finalization_record`.
- `rules/contract-git-finalization.md` (one definition of the record), new ADR plus `.ai/adr/index.md`, `.ai/memory/architecture.md` pointer.
- Tests: `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` (must pass unchanged), `tests/state-tool.py` (completed-task conformance, new record cases), `scripts/validate-contracts.sh` registrations.
- Data: new `.ai/finalization-records/029-*.json`/`task-029-*.json` and `task-036-*.json` exports; task 036 `state.md` gains `## Spec Sync`.
- Expected file surface: well over three files (scripts, rules, tests, ADR, data records).

### Codebase Analysis
- `scripts/finalization_evidence.py:857-936` `check_composite_bindings`: `stored` rows come from `journal_rows(journal, 'composite_bindings')`; with no journal an unsuffixed binding is re-derived (`composite_subject`) and compared (`integration evidence is stale`, line ~921); a suffixed binding goes through `retroactive_binding_authorized` with `persisted=True`.
- `scripts/finalization_evidence.py:716-818`: `retroactive_decision_used_elsewhere` and `persisted_decisions` scan local journals only; `revision_in_integration` (734-746) returns a bool over one owning repository, `base_branch` from state and snapshot `entry['base']`.
- `scripts/finalization_evidence.py:1000-1014`: `persisted = archive_audit and evidence is None`; validator path is `__main__` at 2112-2140 (`validation(...)` with no journal).
- `scripts/phase-finalize.py:530-548` `finish` (integrity, marker write, integrity, `journal['complete']`); `execute` 690-745 dispatches `finish`; `response` 549-585 builds the result and is where `finalization_record` would be added; argparse at 747+ lists the commands (`export-record` is new).
- `scripts/delivery_closure.py:106-190` `closure_delta` builds eligible paths from the `finish` result, rejects foreign dirty paths (`foreign tracked closure path`); an untracked record is not in `dirty_paths` tracked set but must be added as an addition.
- `scripts/validate-task.sh:277-290`: the canonical check and the Spec Sync check.
- `tests/state-tool.py:5409-5415`: the completed-task conformance test that must stay unchanged.
- `rules/contract-git-finalization.md`: sections `## Finalization Git ownership` and `## Delivery-bound acceptance evidence`; the record definition belongs here (REQ-18).
- Files read: 7/12 (5 entry-points, 2 deeper): finalization_evidence.py, phase-finalize.py, delivery_closure.py, validate-task.sh, tests/state-tool.py (slice), contract-git-finalization.md (rule), plus the quick-flow gate rule. Knowledge and spec files are outside the budget.

### Open Questions
- Whether task 036's journal rows equal its notes is unverified (spec A-11); REQ-15 refuses the export if they differ and AC-08 then cannot pass for 036. This is a runtime outcome, not a design gap.

## Archived Solution Design — Variants
- Variant 1 — Synthesized journal and evidence at the existing seams. A new module `scripts/finalization_record.py` owns path, schema, atomic write and read; the validator path builds a journal dictionary holding only the record's non-retroactive `composite_bindings` and passes the record's retroactive rows through the existing `evidence` argument in the shape `persisted_decisions` returns. Advantages: no change to `check_composite_bindings` semantics, reuses the pinned-revision derivation, `revision_in_integration` and the single-use scan; smallest diff in the shared validator. Disadvantages: the synthesized shapes are implicit contracts that tests must pin. Risks: putting `retroactive_bindings` into the synthesized journal would skip the pinned derivation (mitigated by the AC-04 test written first).
- Variant 2 — A persisted-source abstraction. Refactor `check_composite_bindings` and `persisted_decisions` to read rows through an interface with journal and record implementations. Advantages: one explicit seam. Disadvantages: new abstraction in code owned by finalization paths that specification 037 just changed; large blast radius over the finalization-path tests that must pass unchanged. Risks: regressions in the finalization path.
- Variant 3 — Materialize the record as a local journal file. Copy the record into `.ai/context/finalization/<id>/journal.json` in the clone before validating. Advantages: zero validator change. Disadvantages: writes machine-local state during a read-only validation, journal identity depends on the absolute root, and the persisted-row branch skips the pinned derivation. Risks: fabricated evidence shape and silent weakening of REQ-22.

## Archived Solution Design — Rejected
- Variant 2: new abstraction over code with a large unchanged-test surface; no current problem requires it.
- Variant 3: writes machine-local state during validation and weakens the pinned derivation.
- Narrowing the completed-task test, keeping journal-only evidence, or storing the record inside the task directory (specification D-01, D-02).
