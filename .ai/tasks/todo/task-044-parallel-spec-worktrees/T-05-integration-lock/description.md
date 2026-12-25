## Goal
Merges into one base are serialized and re-planned on the live tip without holding a lock during development or waiting.

## Context
- Dependencies: T-04 — provides the preceding behaviour and shared files
- Constraints: contracts C-1 (integration actions), C-5 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Merging is the only shared critical section
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** integration lock actions, re-planning, actual merge tree, late candidate check, publication overlap
- **Out of scope:** closure rebuild
- **Target files:** scripts/delivery_controller.py, scripts/delivery_git.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/testing_candidate.py, scripts/testing_evidence.py, scripts/check-delivery-git.py, scripts/check-delivery-integration.py

## Steps
1. Add acquire and release with the wait limit and pending-effect guard
2. Require the lock for merge publication
3. Refuse merges and publications that overlap a pending effect
4. Re-plan on a descendant tip and stop on reviewed path overlap
5. Settle a merge on an advanced parent from its actual tree
6. Hold a delivery for a late candidate check without a lock
7. Check number collisions before a merge request

## Acceptance Criteria
- Two processes merge one after the other and the second plans on the new tip (covers: AC-04, interface:session-locks)
- A merge request without the lock is refused without a pending effect (covers: AC-05)
- Waiting for checks leaves the lock available (covers: AC-06)
- The wait ends at the limit with `integration-lock-timeout` (covers: AC-07)
- A process killed with a pending merge blocks only merges into that base until reconciliation (covers: AC-09, interface:record-overlap)
- An advance over reviewed paths sends no merge request and names the paths (covers: AC-11)
- A merge on an advanced parent settles only with the recomputed tree (covers: AC-12)
- The third invalidated candidate check stops with `base-moving` (covers: AC-13)
- A number collision stops integration before the merge request (covers: AC-18, interface:number-collision)
- A pending retarget refuses only the same pull request or branch (covers: AC-39)
- The late candidate check controls acceptance and a failure stops only its delivery (covers: AC-47)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-04 → two processes merge one after the other and the second plans on the new tip
  - AC-05 → a merge request without the lock is refused without a pending effect
  - AC-06 → waiting for checks leaves the lock available
  - AC-07 → the wait ends at the limit with `integration-lock-timeout`
  - AC-09 → a process killed with a pending merge blocks only merges into that base until reconciliation
  - AC-11 → an advance over reviewed paths sends no merge request and names the paths
  - AC-12 → a merge on an advanced parent settles only with the recomputed tree
  - AC-13 → the third invalidated candidate check stops with `base-moving`
  - AC-18 → a number collision stops integration before the merge request
  - AC-39 → a pending retarget refuses only the same pull request or branch
  - AC-47 → the late candidate check controls acceptance and a failure stops only its delivery
- **Edge cases:** SIGKILL during merge, clock limit, unrelated merge, diverged base
