# Orchestrate the complete delivery

## Goal
A successful fixture leaves verified integration, completed finalization and published closure with no post-invocation decisions; blocked runs resume from their first unfinished boundary.

## Context
- Dependencies: T-02, T-03, T-04, T-05
- Constraints: Use the single-repository source contract, preserve standalone behavior, and retain verifiable evidence before advancing.
- Reason: This outcome has an independently testable interface.

Off-limits: Direct integration pushes, force updates, authority from agent-supplied data, and changes to server rules.

## Scope
- **In scope:** Orchestrate the complete delivery.
- **Out of scope:** Other repositories, merge strategies and unrelated workflow changes.
- **Target files:** workflows/deliver-spec.md, rules/contract-delivery.md, rules/contract-phase-control.md, docs/USAGE.md, scripts/check-delivery-workflows.py

## Steps
1. Connect authenticated stages
2. preserve evidence on retry
3. report both successful and blocked outcomes

## Acceptance Criteria
- A successful fixture leaves verified integration, completed finalization and published closure with no post-invocation decisions; blocked runs resume from their first unfinished boundary.

## Test Plan
- **Level:** smoke
- **Scenarios:** Acceptance scenarios replay interruptions, provider errors and unchanged standalone paths.
- **Edge cases:** Unknown state, replay, conflicting input and unavailable evidence.
