## Goal
Deploy graph navigation to both harnesses as a verified part of local project navigation.

## Context
- Dependencies: T-04.
- Constraints: Preserve existing permissions, Git history, project settings and direct-search fallback.
- Reason: One global navigation policy delivered through the existing ownership transaction.

Off-limits: External project roots, unverified installations, user services and unrelated workflow behavior.

## Scope
- **In scope:** REQ-01, REQ-02, REQ-05, REQ-06, REQ-10, REQ-13 and REQ-15. AC-01, AC-03, AC-07 and AC-11.
- **Out of scope:** Behavior owned by the other leaves and automatic modifications to consumer configuration.
- **Target files:** `harness/claude/always-on.md`, `harness/codex/always-on.md`, `rules/contract-codegraph-navigation.md`, `scripts/deploy-skills.py`, `scripts/check-deploy-skills.py`, `docs/name-map.json`

## Steps
1. Supply a global reference that resolves the verified helper without project registration or current-directory discovery.
2. Render and verify the policy through the same stage and live ownership transaction.
3. Define bootstrap, per-root retry, verified scope declaration, graph-first routing and fallback in the shared contract.
4. Keep existing sync deferral, stage isolation and consumer ownership behavior.

## Acceptance Criteria
- Both isolated staged and live adapters reference a usable helper from an unregistered root. Sync makes zero provider calls and changes zero project caches.
- The shared contract requires first eligible source work to bootstrap per root, routes graph questions through explore and gives concrete fallbacks.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - Scenario 1: Both isolated staged and live adapters reference a usable helper from an unregistered root. Sync makes zero provider calls and changes zero project caches.
  - Scenario 2: The shared contract requires first eligible source work to bootstrap per root, routes graph questions through explore and gives concrete fallbacks.
- **Edge cases:** Permission denial, invalid or missing data, interference and retry where they affect this boundary.
