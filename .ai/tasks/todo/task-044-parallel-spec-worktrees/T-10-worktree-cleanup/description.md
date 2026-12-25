## Goal
Only a clean worktree created by its run is removed after confirmed integration, and its evidence is kept.

## Context
- Dependencies: T-09 — provides the preceding behaviour and shared files
- Constraints: contracts C-1 (cleanup), C-7 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Removal is irreversible and needs its own evidence
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** cleanup conditions, evidence archive, removal, interruption
- **Out of scope:** branch deletion
- **Target files:** scripts/delivery_cleanup.py, scripts/delivery-session.py, scripts/check-delivery-cleanup.py

## Steps
1. Check every condition without writing
2. Copy and verify evidence and move scoped hook records
3. Remove the worktree without force
4. Record removal and continue after an interruption
5. Report the path and reasons when the worktree stays

## Acceptance Criteria
- A clean finished worktree is removed and archived copies match (covers: AC-25, interface:workspace-record)
- Each unsafe condition keeps the worktree and every file (covers: AC-26)
- Superseded closure branches do not prevent removal unless their content is missing (covers: AC-45, interface:closure-attempts)
- An interrupted cleanup completes and a second phase can delete its branches after removal (covers: AC-48, interface:scoped-records)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-25 → a clean finished worktree is removed and archived copies match
  - AC-26 → each unsafe condition keeps the worktree and every file
  - AC-45 → superseded closure branches do not prevent removal unless their content is missing
  - AC-48 → an interrupted cleanup completes and a second phase can delete its branches after removal
- **Edge cases:** unknown ignored file, adopted worktree, removal failure, missing directory
