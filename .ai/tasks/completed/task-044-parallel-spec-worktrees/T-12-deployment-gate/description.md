## Goal
Deployment never runs beside a session of a registered project.

## Context
- Dependencies: T-11 — provides the preceding behaviour and shared files
- Constraints: contracts C-1 (deployment gate), C-12 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Deployment safety is verified on isolated homes
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** gate process, synchronization order, active tasks in worktrees
- **Out of scope:** deployment targets
- **Target files:** scripts/delivery-session.py, scripts/sync.sh, scripts/deploy-skills.py, scripts/check-delivery-deployment.py, scripts/check-deploy-skills.py

## Steps
1. Add the gate command that runs one child
2. Run every write step of synchronization below it
3. Report missing paths and gate child repositories
4. Count active tasks in linked worktrees

## Acceptance Criteria
- Deployment stops before its first write while a session is open, also with `--force`, and excludes new sessions while it runs (covers: AC-29, interface:session-locks)
- A task that exists only in a linked worktree counts as active (covers: AC-30, interface:workspace-record)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-29 → deployment stops before its first write while a session is open, also with `--force`, and excludes new sessions while it runs
  - AC-30 → a task that exists only in a linked worktree counts as active
- **Edge cases:** staged output, missing project, child failure status
