## Goal
Two runs never receive the same specification, decision or bugfix number.

## Context
- Dependencies: T-03 — provides the preceding behaviour and shared files
- Constraints: contracts C-1 (allocate), C-6 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Numbers are independent of worktree lifecycle
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** reservation under the allocation lock, number sources, collision check before integration
- **Out of scope:** renumbering existing files
- **Target files:** scripts/delivery_numbers.py, scripts/delivery-session.py, scripts/check-delivery-numbers.py

## Steps
1. Collect numbers from worktrees, local branches, origin branches and reservations
2. Reserve the next number durably under the allocation lock
3. Expose the reservation command
4. Detect a number that the base gained under another name

## Acceptance Criteria
- Concurrent reservations differ and exceed every known number (covers: AC-17, interface:session-locks)
- A collision with the base is reported as `number-collision` (covers: AC-18, interface:number-collision)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-17 → concurrent reservations differ and exceed every known number
  - AC-18 → a collision with the base is reported as `number-collision`
- **Edge cases:** empty store, untracked files, concurrent processes, lock wait limit
