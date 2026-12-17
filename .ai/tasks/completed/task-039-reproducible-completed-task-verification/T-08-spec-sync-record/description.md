## Goal
Task 036 holds a `## Spec Sync` section written by one completed `/spec-sync` run.

## Context
- Dependencies: T-07
- Constraints: Gated by batch question Q2; the section is produced only by the spec-sync workflow, never hand-edited; a failed acceptance criterion stops the run without writing the section (REQ-17); `integrity()` is confirmed to pass afterwards.
- Reason: One component: the spec-sync reconciliation of task 036.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Spec Sync record for task 036.
- **Out of scope:** Any other edit of task 036 or its spec text beyond what `/spec-sync` records.
- **Target files:** .ai/tasks/completed/task-036-delivery-bound-acceptance-evidence/state.md, .ai/specs/completed/036-delivery-bound-acceptance-evidence.md

## Steps
1. Observe the failing check: `bash scripts/validate-task.sh` for task 036 prints `[FAIL] the spec was reconciled after validation`.
2. After the batch decision, run `/spec-sync` for the archived task 036 with `--auto-mode`.
3. If it reports a failed acceptance criterion, stop and report it without writing the section.
4. Confirm the section has the fields `sync`, `synced_at`, `deltas` and `spec`, and that `integrity()` and the task validator pass.
5. Report each recorded delta.

## Acceptance Criteria
- Given task 036 after a completed `/spec-sync`, then `scripts/validate-task.sh` reports no `[FAIL] the spec was reconciled after validation` line; given a failed criterion, no `## Spec Sync` section is written and the defect is reported (AC-09, REQ-16, REQ-17).

## Test Plan
- **Level:** smoke (the real validator on task 036); unit and integration are inapplicable because the deliverable is a workflow-produced record in archived data
- **Scenarios:**
  - After sync -> no FAIL line
  - Failed criterion -> no section written, defect reported
- **Edge cases:** Archived-task refusal by the workflow, failed criterion, `integrity()` after the edit.
