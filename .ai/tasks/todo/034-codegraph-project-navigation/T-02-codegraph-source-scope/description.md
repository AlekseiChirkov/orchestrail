## Goal
Build confined source snapshots as a verified part of local project navigation.

## Context
- Dependencies: T-01.
- Constraints: Preserve existing permissions, Git history, project settings and direct-search fallback.
- Reason: One eligible source snapshot contract across enumeration, safe opens and projection.

Off-limits: External project roots, unverified installations, user services and unrelated workflow behavior.

## Scope
- **In scope:** REQ-08 and the root and input portions of AC-03, AC-08, AC-12, AC-13, AC-14, AC-17 and AC-18.
- **Out of scope:** Behavior owned by the other leaves and automatic modifications to consumer configuration.
- **Target files:** `scripts/codegraph_scope.py`, `scripts/check-codegraph-scope.py`

## Steps
1. Validate the task scope, exact physical root and approved external Git controls.
2. Compute eligibility from Git or non-Git ignore inputs, project exclusions and supported source types.
3. Open eligible trees and files by verified directory descriptors, then project only admitted bytes.
4. Report unsupported, denied or unverifiable boundaries and compute a snapshot identity for later equality checks.

## Acceptance Criteria
- Tracked and unignored untracked source is present. Denied, ignored, nested, malformed and symlinked inputs produce zero source reads.
- A valid scope applies safe policy files as control inputs. A denied external Git control input produces scope-unverified before opening it.
- Two linked worktrees have distinct physical identities and projections. A canonical alias to one root yields the same identity.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - Scenario 1: Tracked and unignored untracked source is present. Denied, ignored, nested, malformed and symlinked inputs produce zero source reads.
  - Scenario 2: A valid scope applies safe policy files as control inputs. A denied external Git control input produces scope-unverified before opening it.
  - Scenario 3: Two linked worktrees have distinct physical identities and projections. A canonical alias to one root yields the same identity.
- **Edge cases:** Permission denial, invalid or missing data, interference and retry where they affect this boundary.
