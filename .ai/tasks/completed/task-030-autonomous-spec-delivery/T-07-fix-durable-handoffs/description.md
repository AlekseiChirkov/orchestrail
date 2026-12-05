# Preserve verified publication across interrupted handoffs

## Goal
Freeze exact provider requests and reconcile a lost result before retrying.

## Context
- Dependencies: T-06
- Constraints: Keep the verified repository, ref and artifact scope.

## Scope
- **In scope:** Freeze exact provider requests and reconcile a lost result before retrying.
- **Out of scope:** Unrelated work or different provider permissions.

## Steps
1. Reproduce the failure in the isolated fixture.
2. Fix the scoped workflow mechanism and verify the integrated result.

## Acceptance Criteria
- Freeze exact provider requests and reconcile a lost result before retrying.

## Test Plan
- **Level:** smoke
- **Scenarios:** Use disposable Git repositories with controlled provider evidence.
