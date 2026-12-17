## Goal
Delivery closure adds the task's record path as an addition from the `finalization_record` field of the accepted `finish` result and refuses when the file's digest differs.

## Context
- Dependencies: T-01
- Constraints: `closure_delta` reads only the accepted `finish` result; a result without the field adds no path (older results stay valid); the record is untracked and never counted as foreign dirt.
- Reason: One component: the closure delta's record path.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Closure delta carries the record.
- **Out of scope:** Writing the record, validator reads, export.
- **Target files:** scripts/delivery_closure.py, scripts/check-delivery-closure.py

## Steps
1. Add failing tests in `scripts/check-delivery-closure.py`: a finished task's delta lists the record path as an addition with the reported digest; a changed file is refused; a result without the field lists no record path; an unrelated untracked file is still foreign.
2. Extend `closure_delta` to read `finalization_record` and build the addition `Change(path, None, blob)` after the digest check.
3. Check `verify_staged` and the closure workflow text accept the new path under the literal-path rule and run the delivery check suites unchanged.

## Acceptance Criteria
- Given a finalized task, then the closure delta lists the record path as an addition with the digest reported by `finish`, and closure is refused when the file's digest differs; given a `finish` result without `finalization_record`, the delta lists no record path (AC-12 part 3, REQ-20).

## Test Plan
- **Level:** unit and integration (`closure_delta` against disposable repositories); contract level is the `finish` result field; smoke is inapplicable
- **Scenarios:**
  - Record path listed as addition with digest
  - Digest mismatch -> blocked
  - Field absent -> no record path
  - Foreign untracked file -> still blocked
- **Edge cases:** Record path outside `.ai/finalization-records/`, symlink, missing file, ignored destination.
