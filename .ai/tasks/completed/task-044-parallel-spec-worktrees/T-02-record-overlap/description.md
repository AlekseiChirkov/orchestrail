## Goal
An unresolved delivery blocks only its own specification, checkout, pull request, branch and merge target, and existing records stay usable.

## Context
- Dependencies: T-01 — provides the preceding behaviour and shared files
- Constraints: contracts C-4 (consumers), REQ-22 to REQ-25, REQ-49, REQ-50, REQ-59 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: The decision is testable without worktrees or merges
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** overlap decision, unreadable records, resume of earlier records, continuation from the starting tip
- **Out of scope:** integration lock, re-planning
- **Target files:** scripts/delivery_state.py, scripts/delivery_controller.py, scripts/check-delivery-state.py, scripts/check-delivery-handoffs.py

## Steps
1. Add one overlap decision that every session mode uses
2. Admit only resume or recovery for the owning delivery
3. Limit the effect of an unreadable record to new deliveries and merges
4. Continue draft and development from the recorded starting tip when the live tip descends from it
5. Resume records of the earlier version at every stage

## Acceptance Criteria
- After SIGKILL during development another specification starts and the first one resumes at its recorded stage and checkout (covers: AC-08)
- An unreadable record leaves a running session usable and refuses a new delivery naming the file (covers: AC-10)
- Records of the earlier version open at each stage with receipts and intent unchanged (covers: AC-27)
- Draft writes, resume and development succeed after the base advances (covers: AC-36)
- A pending merge of one delivery does not refuse development of another (covers: AC-09, interface:record-overlap)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-08 → after SIGKILL during development another specification starts and the first one resumes at its recorded stage and checkout
  - AC-10 → an unreadable record leaves a running session usable and refuses a new delivery naming the file
  - AC-27 → records of the earlier version open at each stage with receipts and intent unchanged
  - AC-36 → draft writes, resume and development succeed after the base advances
  - AC-09 → a pending merge of one delivery does not refuse development of another
- **Edge cases:** damaged record, diverged base, abandoned record
