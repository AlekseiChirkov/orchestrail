# Verify the closure publication delta

## Goal
A closure receipt and persisted marker allow only accepted tracked changes, including both sides of archive moves, or a verified no-op.

## Context
- Dependencies: T-01, T-03
- Constraints: Use the single-repository source contract, preserve standalone behavior, and retain verifiable evidence before advancing.
- Reason: This outcome has an independently testable interface.

Off-limits: Direct integration pushes, force updates, authority from agent-supplied data, and changes to server rules.

## Scope
- **In scope:** Verify the closure publication delta.
- **Out of scope:** Other repositories, merge strategies and unrelated workflow changes.
- **Target files:** scripts/delivery_closure.py, scripts/check-delivery-closure.py

## Steps
1. Require an accepted finalization
2. derive the owned exact delta
3. validate staging and integrated closure

## Acceptance Criteria
- A closure receipt and persisted marker allow only accepted tracked changes, including both sides of archive moves, or a verified no-op.

## Test Plan
- **Level:** smoke
- **Scenarios:** Fixtures exercise finalized archive moves, foreign edits, incomplete markers and interrupted publication.
- **Edge cases:** Unknown state, replay, conflicting input and unavailable evidence.
