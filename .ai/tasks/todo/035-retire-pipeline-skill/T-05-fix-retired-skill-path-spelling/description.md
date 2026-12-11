# Protect case-distinct legacy skill paths

## Goal

Preserve case-distinct user objects even if a stale obsolete manifest path resolves to the same inode.

## Context

- Dependencies: T-04.
- Reason: Independent task validation found an incomplete retirement boundary.

## Scope

In scope: the approved validation correction and its regression evidence.

Out of scope: unrelated authority, cleanup, live rollout, fixture history, and coverage reductions.

Target files: scripts/deploy-skills.py, scripts/check-deploy-skills.py

## Steps

1. Reproduce the finding using isolated fixtures and observe the intended failures.
2. Correct the existing retirement boundary while preserving supported behavior.
3. Verify the regression, compatible prior behavior, and independent review.

## Acceptance Criteria

- Verify exact directory and skill-file spelling before scheduling and applying retirement, including journal replay.
- Preserve the alias and its companion and report the actual path or an existing ownership blocker.
- Report the raw target alongside each preserved foreign retired-name project link.

## Test Plan

- **Level:** integration
- **Scenarios:**
- Verify exact directory and skill-file spelling before scheduling and applying retirement, including journal replay.
- Preserve the alias and its companion and report the actual path or an existing ownership blocker.
- Report the raw target alongside each preserved foreign retired-name project link.
- **Edge cases:** ownership mismatch, persisted state, and repeat operation.
