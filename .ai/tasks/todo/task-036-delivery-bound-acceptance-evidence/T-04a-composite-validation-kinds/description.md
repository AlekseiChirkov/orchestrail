## Goal
`workflows/composite-validation.md` defines `## Criterion kinds` (pinned criteria verified at their stated revision, measured criteria by their cited record, neither re-run on the current tree) and its Guard reports integration as current for a matching binding, re-running criteria only after explicit owner confirmation.

## Context
- Dependencies: T-03
- Constraints: Step wording follows the existing Guard structure; a missing measured record at the stated revision reports the criterion unmet; the helper command in the Guard is unchanged.
- Reason: One component: the composite-validation workflow text.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** `## Criterion kinds` section, Guard behaviour for a matching binding, measured record existence check at the stated revision, and anchor tests.
- **Out of scope:** Finalization workflow and policy text, helper changes.
- **Target files:** workflows/composite-validation.md, scripts/check-lint-instructions.py

## Steps
1. Add tests to `scripts/check-lint-instructions.py` asserting the `## Criterion kinds` heading, the statement about revision and cited record, and the Guard statement about a matching binding and explicit owner confirmation.
2. Run them and observe failures for missing text.
3. Write `## Criterion kinds` referencing the canonical definition in the coding principles.
4. Amend the Guard so a matching binding reports integration as current and a re-run needs explicit confirmation, and so a measured record absent at its revision is reported unmet.
5. Run the instruction suite and the lint green.

## Acceptance Criteria
- Given `workflows/composite-validation.md`, when the instruction suite reads it, then it contains the `## Criterion kinds` anchor and a statement that pinned criteria are verified at their stated revision and measured criteria by their cited record, neither re-run on the current tree (AC-05, REQ-06).
- Given the Guard, when the instruction suite reads it, then it states that a matching binding reports integration as current and that re-running needs explicit owner confirmation (AC-15, REQ-18).

## Test Plan
- **Level:** contract; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-lint-instructions.py && python3 scripts/lint-instructions.py'`
- **Scenarios:**
  - Anchor and statement present -> pass
  - Guard statement present -> pass
- **Edge cases:** Heading ordering, cross-reference validity.
