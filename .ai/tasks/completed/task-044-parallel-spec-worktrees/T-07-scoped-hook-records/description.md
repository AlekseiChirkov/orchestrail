## Goal
A damaged or foreign restack or composite record cannot affect commands in another worktree.

## Context
- Dependencies: T-06 — provides the preceding behaviour and shared files
- Constraints: contracts REQ-37, REQ-38, REQ-63, REQ-64 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: The hook change is verified before Finalization uses it
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** scoped store, unscoped compatibility, uniqueness across both locations
- **Out of scope:** Finalization receipts
- **Target files:** hooks/git_rails.py, scripts/composite_run.py, workflows/restack.md, tests/git-rails.sh, scripts/check-composite-run.py

## Steps
1. Resolve the scoped store from the physical worktree path
2. Read scoped and unscoped records for the current worktree
3. Continue an existing unscoped record in place
4. Count matches over both locations
5. Write new records of spec worktrees to the scoped store

## Acceptance Criteria
- A damaged scoped record does not change decisions elsewhere and a damaged unscoped record keeps its decision (covers: AC-19, interface:scoped-records)
- A valid scoped journal is not accepted from another worktree (covers: AC-20)
- An existing unscoped journal is continued and a second matching record is refused (covers: AC-44)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-19 → a damaged scoped record does not change decisions elsewhere and a damaged unscoped record keeps its decision
  - AC-20 → a valid scoped journal is not accepted from another worktree
  - AC-44 → an existing unscoped journal is continued and a second matching record is refused
- **Edge cases:** damaged file, too many files, symbolic link, linked and main worktree
