## Goal
A closure is published on the live base after any number of base movements up to the limit, without forced pushes or lost entries.

## Context
- Dependencies: T-08 — provides the preceding behaviour and shared files
- Constraints: contracts C-9 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Rebuild depends on rendering, Finalization and the integration lock
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** closure attempts, rendering on the live tip, resume of every step, retry limit
- **Out of scope:** worktree removal
- **Target files:** scripts/delivery_closure.py, scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-delivery-closure.py

## Steps
1. Commit the first closure on the pinned tip
2. Store attempts with parent, tree and state
3. Restore specification-owned paths and render shared files on the live tip
4. Bind the independent review of the rendered difference
5. Resume at the first unfinished step
6. Close the superseded pull request and enforce the limit

## Acceptance Criteria
- Two specifications close with the entries of both and no shared file in either stack (covers: AC-14, interface:knowledge-rendering)
- A rebuilt closure holds every archived file and resolvable links after a kill at each state (covers: AC-16)
- The fourth required rebuild stops with `base-moving` and can resume (covers: AC-43)
- Closure attempts identify each superseded and merged closure (covers: interface:closure-attempts)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-14 → two specifications close with the entries of both and no shared file in either stack
  - AC-16 → a rebuilt closure holds every archived file and resolvable links after a kill at each state
  - AC-43 → the fourth required rebuild stops with `base-moving` and can resume
  - closure-attempts → closure attempts identify each superseded and merged closure
- **Edge cases:** changed archived path, uncommitted attempt, missing review
