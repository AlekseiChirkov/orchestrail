# Bind and recover a delivery run

## Goal
An invalid target, dirty index, cross-worktree conflict, or unknown digest blocks a mutation; a same-target interruption recovers its existing record.

## Context
- Dependencies: —
- Constraints: Use the single-repository source contract, preserve standalone behavior, and retain verifiable evidence before advancing.
- Reason: This outcome has an independently testable interface.

Off-limits: Direct integration pushes, force updates, authority from agent-supplied data, and changes to server rules.

## Scope
- **In scope:** Bind and recover a delivery run.
- **Out of scope:** Other repositories, merge strategies and unrelated workflow changes.
- **Target files:** scripts/delivery_state.py, scripts/check-delivery-state.py

## Steps
1. Bind a clean repository and spec to one upstream
2. lock the common directory
3. persist immutable identity and stage intents

## Acceptance Criteria
- An invalid target, dirty index, cross-worktree conflict, or unknown digest blocks a mutation; a same-target interruption recovers its existing record.

## Test Plan
- **Level:** smoke
- **Scenarios:** Local Git repositories exercise binding, concurrent ownership, atomic journal persistence and exact-path recovery.
- **Edge cases:** Unknown state, replay, conflicting input and unavailable evidence.
