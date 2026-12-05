# Hand the reviewed draft to development

## Goal
The reviewed digest and original blob constrain the sole dirty spec exception; a full ready stack retains all independent checks and test-only RED commits.

## Context
- Dependencies: T-01
- Constraints: Use the single-repository source contract, preserve standalone behavior, and retain verifiable evidence before advancing.
- Reason: This outcome has an independently testable interface.

Off-limits: Direct integration pushes, force updates, authority from agent-supplied data, and changes to server rules.

## Scope
- **In scope:** Hand the reviewed draft to development.
- **Out of scope:** Other repositories, merge strategies and unrelated workflow changes.
- **Target files:** workflows/spec-draft.md, workflows/spec-run.md, workflows/discovery.md, rules/contract-git-branches.md, scripts/check-delivery-workflows.py

## Steps
1. Carry the checked draft and base
2. select full flow
3. apply sourced in-scope decisions

## Acceptance Criteria
- The reviewed digest and original blob constrain the sole dirty spec exception; a full ready stack retains all independent checks and test-only RED commits.

## Test Plan
- **Level:** smoke
- **Scenarios:** Instruction checks and isolated tracked-spec fixtures cover admission, batch decisions, and a stopped out-of-scope question.
- **Edge cases:** Unknown state, replay, conflicting input and unavailable evidence.
