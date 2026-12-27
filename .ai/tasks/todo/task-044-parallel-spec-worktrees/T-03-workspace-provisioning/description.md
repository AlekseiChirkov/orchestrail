## Goal
A run gets a verified worktree for its specification without changing the main checkout.

## Context
- Dependencies: T-02 — provides the preceding behaviour and shared files
- Constraints: contracts C-1 (provision, record-setup), C-2, C-11 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Provisioning has its own record and lifecycle
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** workspace record, creation, adoption, resumption, re-creation, in-place mode, setup result, environment warnings
- **Out of scope:** cleanup, workflow text
- **Target files:** scripts/delivery_workspace.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-workspace.py, templates/.ai/context/runbook.md

## Steps
1. Add the workspace record with one writer under the specification lock
2. Create a worktree and home branch from the fetched base and hide its directory
3. Adopt a suitable linked worktree and refuse unsuitable ones without changes
4. Resume, fast-forward or re-create the recorded worktree under the contract conditions
5. Support in-place and multi-repository runs
6. Record the setup result and report missing environment files and root command risks

## Acceptance Criteria
- Two provisioned specifications commit concurrently and the main checkout keeps its head, index and bytes (covers: AC-01, interface:session-locks)
- Setup runs, failure retention and the unconfigured report match the specification (covers: AC-23)
- A missing `.env` is named and never copied (covers: AC-24)
- A suitable linked worktree is adopted and a dirty one stays unchanged (covers: AC-32)
- Every refused start happens before a write and names its cause (covers: AC-33)
- In-place and multi-repository runs create no worktree and exclude a second session (covers: AC-34)
- A missing recorded worktree is re-created only with owner authorization and its pending effect can be recovered (covers: AC-40)
- A drafted specification survives the fast-forward and a divergence stops the start (covers: AC-41)
- Different repository sets of one multi-repository specification exclude each other (covers: AC-42)
- Every reader of worktree lifecycle data uses the workspace record (covers: interface:workspace-record)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-01 → two provisioned specifications commit concurrently and the main checkout keeps its head, index and bytes
  - AC-23 → setup runs, failure retention and the unconfigured report match the specification
  - AC-24 → a missing `.env` is named and never copied
  - AC-32 → a suitable linked worktree is adopted and a dirty one stays unchanged
  - AC-33 → every refused start happens before a write and names its cause
  - AC-34 → in-place and multi-repository runs create no worktree and exclude a second session
  - AC-40 → a missing recorded worktree is re-created only with owner authorization and its pending effect can be recovered
  - AC-41 → a drafted specification survives the fast-forward and a divergence stops the start
  - AC-42 → different repository sets of one multi-repository specification exclude each other
  - workspace-record → every reader of worktree lifecycle data uses the workspace record
- **Edge cases:** occupied path, tracked worktree directory, untracked knowledge base, crash between record and creation
