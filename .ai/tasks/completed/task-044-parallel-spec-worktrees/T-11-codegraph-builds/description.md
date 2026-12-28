## Goal
CodeGraph can build indexes for several worktrees while their sessions are open.

## Context
- Dependencies: T-10 — provides the preceding behaviour and shared files
- Constraints: contracts REQ-55 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: The cache is a separate component
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** shared gate, entry lock, ignored borrowed descriptor
- **Out of scope:** index format
- **Target files:** scripts/codegraph_cache.py, scripts/codegraph-navigation.py, scripts/check-codegraph-cache.py

## Steps
1. Take the gate in shared mode for a build
2. Rely on the entry lock for one root
3. Ignore the borrowed descriptor setting
4. Keep all snapshot checks

## Acceptance Criteria
- Both roots are built during open sessions and builds of one root do not overlap (covers: AC-31, interface:session-locks)

## Test Plan
- **Level:** integration
- **Scenarios:**
  - AC-31 → both roots are built during open sessions and builds of one root do not overlap
- **Edge cases:** timeout, concurrent builds, earlier code holding its lock
