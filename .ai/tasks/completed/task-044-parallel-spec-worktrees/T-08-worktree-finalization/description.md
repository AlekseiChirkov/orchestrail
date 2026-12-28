## Goal
Finalization completes on the home branch at a pinned base tip and the hook accepts only its verified deletions.

## Context
- Dependencies: T-07 — provides the preceding behaviour and shared files
- Constraints: contracts C-10 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: This is the highest-risk change to protection code
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** journal checkout field, pinned tip, receipt version 2, hook conditions, delta application
- **Out of scope:** closure publication, cleanup
- **Target files:** scripts/finalization_evidence.py, scripts/finalization_knowledge.py, scripts/finalization_archive.py, scripts/phase-finalize.py, hooks/git_rails.py, tests/git-rails.sh, scripts/check-phase-finalize.py, scripts/check-finalization-worktree.py

## Steps
1. Record the checkout branch separately from the integration target
2. Pin the verified live tip and keep it while the base advances
3. Plan the home branch switch and fast-forward
4. Accept inserted knowledge entries at recorded anchors
5. Write version 2 receipts to the scoped store
6. Verify version 2 receipts in the hook and treat receipts of other repositories as non-matches
7. Keep version 1 behaviour outside spec worktrees

## Acceptance Criteria
- Finalization with the real hook deletes planned branches from a nested worktree beside old receipts (covers: AC-22)
- A base advance does not refresh or stop a started Finalization (covers: AC-37, interface:knowledge-rendering)
- Any mismatch of a version 2 receipt is refused and version 1 decisions are unchanged (covers: AC-38)
- Malformed or invalid receipts are refused (covers: AC-46)
- A damaged Finalization record in one worktree does not affect another (covers: AC-19, interface:scoped-records)
- A second phase in a kept worktree can delete its branches (covers: AC-48)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-22 → finalization with the real hook deletes planned branches from a nested worktree beside old receipts
  - AC-37 → a base advance does not refresh or stop a started Finalization
  - AC-38 → any mismatch of a version 2 receipt is refused and version 1 decisions are unchanged
  - AC-46 → malformed or invalid receipts are refused
  - AC-19 → a damaged Finalization record in one worktree does not affect another
  - AC-48 → a second phase in a kept worktree can delete its branches
- **Edge cases:** receipt of a removed worktree, unprotected and protected checkout, older generation
