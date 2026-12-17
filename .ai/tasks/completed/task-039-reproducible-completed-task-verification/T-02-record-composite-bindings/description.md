## Goal
On the validator path a completed task with a record takes its composite bindings from the record and never re-derives an unsuffixed binding from the tree, while active tasks stay exactly as strict as before.

## Context
- Dependencies: T-01
- Constraints: The synthesized journal holds only `composite_bindings` (rows flagged `retroactive: true` omitted); a `retroactive_bindings` list is never put in it (spec Notes hint); the check output names the source of each row class.
- Reason: One component: record-backed composite bindings and their refusals.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Validator reads composite bindings from the record.
- **Out of scope:** Retroactive decision checks (single use, revision, pinned derivation), journal comparison, export and closure.
- **Target files:** scripts/finalization_evidence.py, scripts/finalization_record.py, scripts/check-finalization-record.py

## Steps
1. Add failing tests: a completed task with a matching record and no journal passes from a different root, still passes after a selected file changes in the clone, and fails with `composite-incomplete` when a binding differs from the notes; an active task with a stray record keeps its stale-digest failure and message; an unparseable record, unknown `schema_version` or foreign `task_name` fails with "record is unreadable".
2. Add the record reader (one read per completed task, cached per run) and the source-of-rows output.
3. In the validator path (`validation(...)` for a completed task) pass the synthesized journal to `check_composite_bindings`; omit rows with `retroactive: true`; keep the active-task path untouched.
4. Add the refusal reasons "no persisted record exists" (composite bindings without record or journal) and "record is unreadable".
5. Run the new checks, the three finalization suites unchanged and the task validator on a disposable completed task.

## Acceptance Criteria
- Given a completed task with a record whose rows equal its notes and no journal, when `validate-task.sh` runs from a different absolute root, then "Validation evidence conforms to the finalization contract" passes, and still passes after a file selected by a composite is changed (AC-03, REQ-05, REQ-21, REQ-06).
- Given a record composite row flagged `retroactive: true` with its matching retroactive row, the check passes with no journal; with the retroactive row removed it fails with `composite-incomplete` (AC-14, REQ-23).
- Given a record in which a binding, digest or decision differs from the notes, or that is unreadable, the check fails with `composite-incomplete` (AC-13, REQ-12).
- Given an active task with a stale digest and a stray record, the validator fails with the same message as before (AC-06, REQ-11); given neither record nor journal, it fails with the existing reason plus "no persisted record exists" (AC-05 second half, REQ-10).

## Test Plan
- **Level:** unit and integration (the real validator entry point on disposable completed and active tasks); contract level is the refusal vocabulary; smoke is inapplicable until T-07 supplies the real records
- **Scenarios:**
  - Record-backed completed task, no journal, other root -> pass and pass after tree change
  - Retroactive-flagged row with and without its retroactive row -> pass / `composite-incomplete`
  - Differing or unreadable record -> `composite-incomplete`
  - Active task with stray record -> unchanged message
  - No record, no journal -> existing reason plus "no persisted record exists"
- **Edge cases:** Empty record rows, row for another composite, duplicate rows, `schema_version` other than 1, record present for an active task, journal present but no record.
