## Goal
The composite-validation workflow, the finalization workflow and the canonical finalization policy describe criterion kinds, already-bound evidence and the retroactive binding prompt consistently with the helper.

## Context
- type: composite
- children: T-04a, T-04b, T-04c
- Dependencies: T-03
- Constraints: Canonical policy lives in `rules/contract-git-finalization.md`; workflows reference it rather than restating it.
- Reason: Three text components with separate readers and anchors.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** the integrated result of the children.
- **Out of scope:** work outside the children's scope.
- **Target files:** workflows/composite-validation.md, workflows/finalization.md, rules/contract-git-finalization.md, scripts/check-lint-instructions.py, scripts/check-finalization-workflow.py

## Steps
See children: T-04a, T-04b, T-04c

## Acceptance Criteria
- Every anchor listed for these files exists, and the three documents agree on the reasons `lacks current integration evidence`, `integration evidence is stale` and `retroactive binding is not authorized`.
- The instruction suite, the finalization workflow suite and the lint pass on the combined tree (REQ-06, REQ-15, REQ-18, REQ-19).

## Test Plan
- **Level:** contract (executed by `/composite-validation`); run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-lint-instructions.py && python3 scripts/lint-instructions.py'` and `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-finalization-workflow.py'`
- **Scenarios:**
  - Run the instruction suite and the finalization workflow suite on the combined tree -> green
- **Edge cases:** Cross-reference validity, section ordering.
