# T-10-fix-planned-makespan-bound — Planned-makespan bound record

## Goal
The approved task-level issue "AC-41 planned makespan above 720 s without an approved divergence" is repaired: the specification, the task contract and the decision record all state the same revised planned-makespan bound and its reason, so validation and finalization can verify AC-41 without an unrecorded divergence.

## Context
- Source: task state `## Issue List → ### Approved` item 1, from the independent task-level code review (finding 1) and contract check (AC-41 FAIL against the original "≤ 720 s" clause).
- Decision: task state Assumptions "AC-41 planned-makespan revision" (Orchestrator, under the owner's 2026-12-05 instruction to decide autonomously); spec `## Decisions` D-07; Solution Design AC-41 amended (task state `### Description Amendments`, 2026-12-05).
- Facts: the recalibrated budget plan predicts 786.8 s (CPython 3.12.16) and 821.8 s (3.14) (`docs/analysis/2026-12-04-test-suite-baseline.md:2017`); the 900 s ceiling is met by measurement (six acceptance runs at 268f78e, 665.8–757.1 s, verdict within); `## Decision point` of that record already states the predictions against the 720 s target with the reserve levers.
- Off-limits: inherited task Off-limits; no product code, test, runner definition or evidence file changes; no change to the measured numbers.

## Scope
- **In scope:** spec REQ-46 and AC-41 wording, `## Decisions` D-07, A-16 supersession note and `## Change Log`; Solution Design AC-41 and its amendment record; the decision record's `## Verification` statement on the planned makespan; task records of the issue resolution.
- **Out of scope:** applying the reserve levers; any re-measurement.
- **Target files:** `.ai/specs/029-test-suite-optimization.md`, `.ai/adr/0040-task-029-test-suite-optimization.md`, `.ai/tasks/todo/task-029-test-suite-optimization/state.md`.

## Steps
1. Revise REQ-46 and AC-41 to bound the planned makespan by the 900 s ceiling, stated against the 720 s planning target with the reserve levers for any gap; keep the old clause quoted in a dated revision note; add D-07 and a change-log entry; mark A-16 superseded for the bound.
2. Amend the Solution Design AC-41 line with an Original/Amended record and update the Contract Check row against the amended text.
3. State the revision in the decision record's `## Verification`.

## Acceptance Criteria
- The spec's REQ-46 and AC-41, the Solution Design AC-41 and the decision record state the same bound (≤ 900 s predicted, 720 s stated target, reserve levers for the gap) and cite the same predictions (786.8 s and 821.8 s).
- The old "≤ 720 s" clause is preserved verbatim in a dated revision note and in the amendment record; no REQ or AC id is deleted or renumbered.
- `validate-task.sh` reports the task artifacts conform, and `python3 -I scripts/lint-instructions.py` exits 0.

## Test Plan
- **Level:** none — unit, integration and contract tests do not apply because no executable behaviour or interface changes; a smoke check would only pin prose in planning records. Verification is inspection of the three files against the criteria plus `validate-task.sh` and the instruction lint.
- **Edge cases:** the baseline record and the operating documents keep their measured numbers unchanged; no product file names a planning identifier.
