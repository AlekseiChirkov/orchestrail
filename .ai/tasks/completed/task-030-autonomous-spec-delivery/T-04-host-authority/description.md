# Enforce host-bound publication authority

## Goal
A forged, expired or out-of-scope grant and an unsupported provider leave GitHub unchanged; standalone authorization retains its current behavior.

## Context
- Dependencies: T-01, T-03
- Constraints: Use the single-repository source contract, preserve standalone behavior, and retain verifiable evidence before advancing.
- Reason: This outcome has an independently testable interface.

Off-limits: Direct integration pushes, force updates, authority from agent-supplied data, and changes to server rules.

## Scope
- **In scope:** Enforce host-bound publication authority.
- **Out of scope:** Other repositories, merge strategies and unrelated workflow changes.
- **Target files:** harness/claude/delivery/, rules/contract-git-flow.md, rules/contract-git-publication.md, scripts/check-delivery-host.py

## Steps
1. Bind the owner's session grant
2. verify exclusive provider access
3. apply a bounded operation and reconcile

## Acceptance Criteria
- A forged, expired or out-of-scope grant and an unsupported provider leave GitHub unchanged; standalone authorization retains its current behavior.

## Test Plan
- **Level:** smoke
- **Scenarios:** Controlled provider, protected process and native hook fixtures exercise valid and denied operations.
- **Edge cases:** Unknown state, replay, conflicting input and unavailable evidence.
