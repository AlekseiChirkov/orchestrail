# Verify finalization with ordinary tools and exact draft recovery

## Goal
Bind finalization evidence and exclusive writers, then recover reviewed draft bytes after interruption.

## Context
- Dependencies: T-06
- Constraints: Keep the verified repository, ref and artifact scope.

## Scope
- **In scope:** Bind finalization evidence and exclusive writers, then recover reviewed draft bytes after interruption.
- **Out of scope:** Unrelated work or different provider permissions.

## Steps
1. Reproduce the failure in the isolated fixture.
2. Fix the scoped workflow mechanism and verify the integrated result.

## Acceptance Criteria
- Bind finalization evidence and exclusive writers, then recover reviewed draft bytes after interruption.

## Test Plan
- **Level:** smoke
- **Scenarios:** Use disposable Git repositories with controlled provider evidence.
