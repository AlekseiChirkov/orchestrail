## Goal
`rules/contract-git-finalization.md` has a `## Delivery-bound acceptance evidence` section stating that finalization accepts recorded evidence bound to a recorded revision and never re-runs criteria, and defining the retroactive binding rules, as the single canonical definition the workflows reference.

## Context
- Dependencies: T-03c
- Constraints: Canonical definition once; other files reference it; coherent with the Finalization Git ownership section and not relaxing any deletion rule.
- Reason: One component: the canonical policy text.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** `## Delivery-bound acceptance evidence` section covering revision-bound acceptance, no criterion execution, the three failure reasons and the retroactive binding conditions, plus a test.
- **Out of scope:** Workflow text (T-04a, T-04b), helper code.
- **Target files:** rules/contract-git-finalization.md, scripts/check-lint-instructions.py

## Steps
1. Add a test to `scripts/check-lint-instructions.py` asserting the heading `## Delivery-bound acceptance evidence` in `rules/contract-git-finalization.md` and the reasons it must name.
2. Run it and observe the failure.
3. Write the section, then align the references in `workflows/finalization.md` and `workflows/composite-validation.md` with `file -> ## Section` cross-references.
4. Run the instruction suite and the lint green.

## Acceptance Criteria
- Given `rules/contract-git-finalization.md`, when the instruction suite reads it, then the heading `## Delivery-bound acceptance evidence` exists and names the three failure reasons (AC-12, REQ-15).

## Test Plan
- **Level:** contract; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-lint-instructions.py && python3 scripts/lint-instructions.py'`
- **Scenarios:**
  - Heading and reasons present -> pass
- **Edge cases:** Front-matter `load` semantics unchanged.
