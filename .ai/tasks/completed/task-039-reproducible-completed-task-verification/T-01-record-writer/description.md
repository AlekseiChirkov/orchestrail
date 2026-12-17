## Goal
`phase-finalize.py finish` writes the immutable tracked finalization record before it sets `- finalization: complete`, and reports it as `finalization_record: {path, sha256}`.

## Context
- Dependencies: none
- Constraints: The record format is defined once (Data Model of the spec); a new module `scripts/finalization_record.py` owns path, schema, atomic exclusive creation and the identity rule; `finish` keeps its existing order and the archived task directory gains no file.
- Reason: One component: record creation and its reporting from `finish`.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Record writer in finish.
- **Out of scope:** Record reading on the validator path, export, closure, rule text and ADR.
- **Target files:** scripts/finalization_record.py, scripts/phase-finalize.py, scripts/check-finalization-record.py

## Steps
1. Add failing tests in `scripts/check-finalization-record.py` for path/schema, atomic exclusive create, identical-rows no-op keeping the original `recorded_at`, refusal of different rows, a forced write failure leaving the marker unset and the absence of new files in the task directory.
2. Create `scripts/finalization_record.py` with the path rule, the row extraction from the journal (`composite_bindings`, `retroactive_bindings` without `project_root`), the `journal_revision` hash taken after the integrity checks, and the temporary-file plus exclusive-link write.
3. Call it from `finish` after the first `integrity()` and before the marker write; fail `finish` when the write fails.
4. Add `finalization_record: {path, sha256}` and the untracked-path report to the `finish` response without any Git write command.
5. Run the new checks and the three finalization suites unchanged.

## Acceptance Criteria
- Given a task finished by the helper, when `finish` returns, then `.ai/finalization-records/<task-name>.json` exists, was written before the marker line appeared, the task directory holds no new file and `integrity()` passes; given a forced write failure, then the marker is not set (AC-01, REQ-01, REQ-02, REQ-03).
- Given an existing record, when a write with different rows is attempted, then it is refused and the bytes are unchanged; with identical rows the bytes (including `recorded_at`) are unchanged; two concurrent creations leave exactly one complete file (AC-02, REQ-04).
- Given `finish` wrote a record, then its output names the path as untracked and carries `finalization_record` with the file's SHA-256, and no Git write command ran (AC-12 part 1, REQ-19).

## Test Plan
- **Level:** unit and integration (a disposable task in a temporary repository through the real helper); contract level is covered by the response field assertions; smoke is inapplicable because the full validator runs in T-09
- **Scenarios:**
  - Record written before marker, no new file in task directory -> pass
  - Forced write failure -> marker unset, `finish` exits non-zero
  - Different rows -> refused, bytes unchanged; identical rows -> bytes unchanged
  - Response carries `finalization_record` with the digest of the file
- **Edge cases:** Concurrent create, rerun after failed write, dirty working tree, record path already a directory or symlink, `journal_revision` format.
