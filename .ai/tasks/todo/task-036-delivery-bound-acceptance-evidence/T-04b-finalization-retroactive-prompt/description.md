## Goal
`workflows/finalization.md` has a `## Retroactive binding` section that has the workflow ask the owner, naming the task, composite ids, the latest integration-validation notes, the recorded revision or commit to bind (subject line and date), the computed digests and the not-re-verified statement, and write the entry and the owner decision only after an explicit yes.

## Context
- Dependencies: T-03c
- Constraints: The workflow generates a fresh random 32-hexadecimal decision id; digests come from the helper (`--composite-subject`, `--composite-revision`); no automatic yes; the prompt applies only to composites the helper reports as eligible.
- Reason: One component: the finalization workflow section and its test.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** `## Retroactive binding` section with prompt content and decision writing steps, reference from Execution, and tests in the finalization workflow suite.
- **Out of scope:** Helper code, canonical policy text (T-04c).
- **Target files:** workflows/finalization.md, scripts/check-finalization-workflow.py

## Steps
1. Add tests to `scripts/check-finalization-workflow.py` asserting the `## Retroactive binding` heading and that the section names the task, composite ids, digests and the not-re-verified statement and requires an explicit yes before writing.
2. Run them and observe failures for missing text.
3. Write the section including decision id generation, the evidence row shape and the helper commands used.
4. Reference the section from the Execution steps of `/finalization`.
5. Run the finalization workflow suite and the instruction suite green.

## Acceptance Criteria
- Given `workflows/finalization.md`, when the instruction suite reads the `## Retroactive binding` section, then it names the task, composite ids, digests and the not-re-verified statement as prompt content and requires an explicit yes before writing (AC-16, REQ-19).

## Test Plan
- **Level:** contract; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-finalization-workflow.py'`
- **Scenarios:**
  - Section present with prompt content and explicit-yes requirement -> pass
  - Section removed in a fixture -> test fails
- **Edge cases:** Wrapped lines, heading placement, cross-reference validity.
