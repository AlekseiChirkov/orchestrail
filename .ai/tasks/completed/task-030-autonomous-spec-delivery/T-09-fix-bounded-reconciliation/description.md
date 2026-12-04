# Honor provider waiting and retry limits

## Goal
Enforce per-operation polling windows and preserve confirmed retry delays across process restarts.

## Context
- Dependencies: T-06
- Constraints: Keep the verified repository, ref and artifact scope.

## Scope
- **In scope:** Enforce per-operation polling windows and preserve confirmed retry delays across process restarts.
- **Out of scope:** Unrelated work or different provider permissions.

## Steps
1. Reproduce the failure in the isolated fixture.
2. Fix the scoped workflow mechanism and verify the integrated result.

## Acceptance Criteria
- Enforce per-operation polling windows and preserve confirmed retry delays across process restarts.

## Test Plan
- **Level:** smoke
- **Scenarios:** Use disposable Git repositories with controlled provider evidence.
