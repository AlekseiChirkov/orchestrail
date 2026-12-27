## Goal
Every workflow uses the worktree, the narrow locks and the closure-time knowledge update.

## Context
- Dependencies: T-12 — provides the preceding behaviour and shared files
- Constraints: contracts C-1, C-2, C-5, C-8, C-11 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Readers change after the behaviour exists
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** workflow and rule text, templates, usage, runbook, contract checks, links between specifications
- **Out of scope:** changes to accepted ADR text before validation
- **Target files:** workflows/deliver-spec.md, workflows/spec-run.md, workflows/spec-draft.md, workflows/bugfix.md, workflows/discovery-finalize.md, workflows/execution-finalize.md, workflows/validation-finalize.md, workflows/finalization.md, rules/contract-phase-control.md, rules/contract-delivery.md, rules/contract-delivery-recovery.md, docs/USAGE.md, .ai/context/runbook.md, .ai/specs/027-parallel-execution-program.md, scripts/check-delivery-workflows.py, scripts/validate-contracts.sh

## Steps
1. Add failing contract checks for the new wording
2. Provision and record the workspace at workflow entry
3. Record deltas instead of writing shared knowledge files in spec worktrees
4. Describe the integration sequence, recovery and cleanup
5. Document setup, disposable paths, lock listing, rollout and rollback
6. Connect the parallel program specification

## Acceptance Criteria
- Contract checks find no stash use and no repository-wide configuration write except branch upstreams (covers: AC-21)
- Finalizing workflows record deltas and leave shared knowledge files unchanged in a spec worktree (covers: AC-14, interface:workspace-record)

## Test Plan
- **Level:** contract
- **Scenarios:**
  - AC-21 → contract checks find no stash use and no repository-wide configuration write except branch upstreams
  - AC-14 → finalizing workflows record deltas and leave shared knowledge files unchanged in a spec worktree
- **Edge cases:** both harness outputs, size limits, in-place runs
