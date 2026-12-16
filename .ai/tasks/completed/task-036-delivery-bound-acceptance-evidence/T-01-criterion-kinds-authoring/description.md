## Goal
Authors write acceptance criteria as invariant, pinned or measured, and the instruction check rejects an unmarked snapshot pattern or a malformed marker in newly created specifications.

## Context
- type: composite
- children: T-01a, T-01b
- Dependencies: none
- Constraints: Check scope and message formats are fixed by the specification (REQ-07, REQ-08); the check lives in the standalone instruction suite, not the contract validator.
- Reason: Two independently testable components: the mechanical check, and the authoring rule with its readiness-gate text.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** the integrated result of the children.
- **Out of scope:** work outside the children's scope.
- **Target files:** scripts/lint-instructions.py, scripts/check-lint-instructions.py, .ai/principles/coding.md, templates/spec.md, workflows/spec-draft.md, workflows/discovery-decompose.md

## Steps
See children: T-01a, T-01b

## Acceptance Criteria
- Running the instruction lint over the repository after both children are integrated reports no failure, and the specification template and the specification that introduces the rule are among the scanned files that pass.
- Every anchor of the authoring rule (coding-principles heading, readiness-gate phrase, decomposition phrase) exists and the check recognises a marker written in the form the principles define (REQ-04, REQ-07, REQ-09).

## Test Plan
- **Level:** integration (executed by `/composite-validation`); run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-lint-instructions.py && python3 scripts/lint-instructions.py'`
- **Scenarios:**
  - Run the whole lint and the instruction suite on the combined tree -> exit 0 and no `snapshot pattern in acceptance criterion` or `malformed criterion marker` line
  - Write a marker exactly as the coding principles document it into a fixture in-scope specification -> the check passes
- **Edge cases:** Template files with placeholders, empty Acceptance Criteria section, specification numbered below the scope threshold.
