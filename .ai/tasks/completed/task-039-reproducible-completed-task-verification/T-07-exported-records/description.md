## Goal
Tracked exported records for the completed tasks 029 and 036 exist and both validate in a clone without `.ai/context/finalization`.

## Context
- Dependencies: T-02, T-03, T-04, T-06
- Constraints: The export runs only with the owner's `--authorize` (batch question Q1); rows must already satisfy REQ-12; the journals are the genuine ones in the primary checkout; any failure stops and is reported, nothing is hand-edited.
- Reason: One component: producing and verifying the two exported records.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Exported records for tasks 029 and 036.
- **Out of scope:** Spec Sync for 036 and any change to task directories.
- **Target files:** .ai/finalization-records/task-029-test-suite-optimization.json, .ai/finalization-records/task-036-delivery-bound-acceptance-evidence.json

## Steps
1. Write the acceptance check first: a temporary clone with local branch `main` and no `.ai/context/finalization` validated by `bash scripts/validate-task.sh` for each task; observe it fail today.
2. Run `export-record` for task 029 with the named journal and `--authorize` after the batch decision.
3. Run `export-record` for task 036 likewise; if its rows differ from its notes, stop and report (REQ-15).
4. Re-run the acceptance check and confirm neither task prints `[FAIL] Validation evidence conforms to the finalization contract`.
5. Confirm the records appear as untracked files and nothing else changed.

## Acceptance Criteria
- Given the exported records for tasks 029 and 036, when `bash scripts/validate-task.sh` runs for each in a temporary clone with local branch `main` and no `.ai/context/finalization`, then neither prints `[FAIL] Validation evidence conforms to the finalization contract` (AC-08, REQ-13, REQ-15, REQ-21, REQ-22).

## Test Plan
- **Level:** smoke (the real validator on the real tasks in a clone); unit and integration are covered by T-02 to T-04 and are inapplicable to a data-production step
- **Scenarios:**
  - Clone without journals, task 029 -> no FAIL line
  - Clone without journals, task 036 -> no FAIL line
- **Edge cases:** Journal missing, rows differ from notes (stop), revision absent from the clone, `main` not checked out in the clone.
