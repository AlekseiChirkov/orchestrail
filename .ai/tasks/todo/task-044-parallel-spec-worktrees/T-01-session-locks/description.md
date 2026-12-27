## Goal
Sessions take a shared compatibility gate plus exclusive worktree and specification locks, so different specifications can be open at once and earlier code is still excluded.

## Context
- Dependencies: none
- Constraints: contracts C-1, C-3, C-4 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: The lock primitive is the base of every later unit
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** lock files, holder descriptions, refusal codes, lock order, read-only lock listing
- **Out of scope:** rules for unresolved records, worktree creation, integration lock use
- **Target files:** scripts/delivery_locks.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-locks.py, scripts/check-delivery-state.py

## Steps
1. Add the lock module with private files, shared and exclusive kernel locks and holder descriptions
2. Replace the exclusive lease in every session mode with gate, specification lock and worktree lock in contract order
3. Return refusal codes and holder fields through the session protocol
4. Add the read-only lock listing
5. Keep the legacy lock file unchanged in content and mode

## Acceptance Criteria
- A second process for the same specification is refused with `spec-busy` and all holder fields (covers: AC-02)
- A second session in one worktree is refused with `worktree-busy` and all holder fields (covers: AC-03)
- Earlier session code and a new session refuse each other in both orders, and earlier code opens beside complete and abandoned records with new optional fields (covers: AC-28)
- Opposite lock request orders end with success or refusal within the limit of the specification (covers: AC-35)
- Sessions acquire and release locks only through the lock module (covers: interface:session-locks)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-02 → a second process for the same specification is refused with `spec-busy` and all holder fields
  - AC-03 → a second session in one worktree is refused with `worktree-busy` and all holder fields
  - AC-28 → earlier session code and a new session refuse each other in both orders, and earlier code opens beside complete and abandoned records with new optional fields
  - AC-35 → opposite lock request orders end with success or refusal within the limit of the specification
  - session-locks → sessions acquire and release locks only through the lock module
- **Edge cases:** concurrent processes, SIGKILL, unreadable holder, non-private file
