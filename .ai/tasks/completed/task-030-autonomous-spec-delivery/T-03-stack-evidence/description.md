# Prove an ordered integration outcome

## Goal
Manifest entries are deduplicated by PR; original parents and trees are preserved, disjoint descendants are checked, and false merge receipts fail.

## Context
- Dependencies: T-01
- Constraints: Use the single-repository source contract, preserve standalone behavior, and retain verifiable evidence before advancing.
- Reason: This outcome has an independently testable interface.

Off-limits: Direct integration pushes, force updates, authority from agent-supplied data, and changes to server rules.

## Scope
- **In scope:** Prove an ordered integration outcome.
- **Out of scope:** Other repositories, merge strategies and unrelated workflow changes.
- **Target files:** scripts/delivery_git.py, scripts/check-delivery-git.py

## Steps
1. Bind the ready manifest
2. verify predecessor and target generation
3. verify candidate and reachable outcome

## Acceptance Criteria
- Manifest entries are deduplicated by PR; original parents and trees are preserved, disjoint descendants are checked, and false merge receipts fail.

## Test Plan
- **Level:** smoke
- **Scenarios:** Real Git history fixtures exercise frozen heads, target drift and two-parent merge evidence.
- **Edge cases:** Unknown state, replay, conflicting input and unavailable evidence.
