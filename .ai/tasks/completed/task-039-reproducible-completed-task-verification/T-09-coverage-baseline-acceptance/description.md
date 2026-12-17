## Goal
The new tests are accounted in the committed coverage baseline and the full validator, including the state-tool acceptance group, passes.

## Context
- Dependencies: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08
- Constraints: Only the runner's baseline procedure changes `scripts/test-coverage-baseline.json`; the baseline is written from a sequential full run of the clean revision under Linux in Docker; no test is removed, renamed, skipped or weakened.
- Reason: One component: baseline regeneration and the final acceptance run.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Coverage baseline and acceptance run.
- **Out of scope:** Any code, test or text change outside the baseline file.
- **Target files:** scripts/test-coverage-baseline.json

## Steps
1. Run the full runner sequentially in Docker on the clean integrated tree and keep the report.
2. Run `--compare-coverage` of the committed baseline against the report and observe it flag only the new tests (the failing starting evidence).
3. Write the baseline with `--write-baseline REPORT OUTPUT --previous scripts/test-coverage-baseline.json` and install it.
4. Compare again and confirm no violation and that the new test identities are present.
5. Run `bash scripts/validate-contracts.sh` on the host and confirm exit 0 with `test_state_tool_acceptance` passing.

## Acceptance Criteria
- Given the completed change, when the runner compares coverage against the baseline, then no violation is reported and the new tests are present; when `bash scripts/validate-contracts.sh` runs, then it exits 0 and `test_state_tool_acceptance` passes (AC-11, REQ-01 to REQ-23).

## Test Plan
- **Level:** smoke (full runner and validator); unit, integration and contract levels are covered by T-01 to T-08
- **Scenarios:**
  - Coverage comparison -> no violation
  - Full validator -> exit 0
- **Edge cases:** A failing unit (stop), previous approved changes preserved, Docker image missing (stop and report).
