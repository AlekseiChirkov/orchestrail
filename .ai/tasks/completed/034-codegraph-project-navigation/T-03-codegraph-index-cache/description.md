## Goal
Coordinate private index generations as a verified part of local project navigation.

## Context
- Dependencies: T-01, T-02.
- Constraints: Preserve existing permissions, Git history, project settings and direct-search fallback.
- Reason: One managed index lifecycle covering generation identity, locking and recovery.

Off-limits: External project roots, unverified installations, user services and unrelated workflow behavior.

## Scope
- **In scope:** REQ-04, REQ-07, REQ-11 and REQ-16. AC-05, AC-09, AC-13 and AC-16.
- **Out of scope:** Behavior owned by the other leaves and automatic modifications to consumer configuration.
- **Target files:** `scripts/codegraph_cache.py`, `scripts/check-codegraph-cache.py`

## Steps
1. Bind external private entries to the verified root identity, runtime and source policy.
2. Use the existing common-directory writer lease plus an external per-index lock when publishing or recovering.
3. Coordinate descendants so wrapper death cannot release ownership while a managed writer can still mutate data.
4. Publish only complete owned generations and keep obsolete or unmanaged data outside the active query path.

## Acceptance Criteria
- Same-root contenders publish only one generation. A live competing Git lease blocks writes and a verified parent lease can be reused.
- A replaced directory gets a usable independent generation. Collisions with unknown ownership return index-unavailable without changing the content.
- After forced wrapper termination with a live descendant, recovery starts only after its writes are impossible. Read-only reuse makes no provider writes.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - Scenario 1: Same-root contenders publish only one generation. A live competing Git lease blocks writes and a verified parent lease can be reused.
  - Scenario 2: A replaced directory gets a usable independent generation. Collisions with unknown ownership return index-unavailable without changing the content.
  - Scenario 3: After forced wrapper termination with a live descendant, recovery starts only after its writes are impossible. Read-only reuse makes no provider writes.
- **Edge cases:** Permission denial, invalid or missing data, interference and retry where they affect this boundary.
