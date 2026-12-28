# state-archive — task-044-parallel-spec-worktrees

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis
### Goal
Let runs for different specifications work in one repository at the same time. Each run gets its own
worktree, and narrow locks for the worktree, the specification and the merge into a base branch
replace the one long lock on the Git common directory. Recovery, base protection, test-first order
and existing delivery records keep working.

### Affected Parts
- Sessions and records: `scripts/delivery_state.py`, `scripts/delivery-session.py`,
  `scripts/selection_checkpoint.py` — locks, workspace record, overlap rules, provisioning.
- Merge and closure: `scripts/delivery_controller.py`, `scripts/delivery_git.py`,
  `scripts/delivery_closure.py` — moved base, re-planning, integration lock, closure rebuild.
- Finalization: `scripts/finalization_evidence.py`, `scripts/finalization_knowledge.py`,
  `scripts/finalization_archive.py`, `scripts/phase-finalize.py` — pinned tip, checkout branch, deltas.
- Hook: `hooks/git_rails.py` — receipt version 2, scoped records.
- Neighbours: `scripts/composite_run.py`, `scripts/codegraph_cache.py`,
  `scripts/codegraph-navigation.py`, `scripts/deploy-skills.py`, `scripts/sync.sh`.
- Workflows, rules, templates and documentation that name the lease, the base checkout or shared files.

### Codebase Analysis
- `scripts/delivery-session.py` (entry point): one process per session, JSON lines over stdin; the
  standalone, delivery, recovery and testing-policy modes each take the same lease.
- `scripts/delivery_state.py` (entry point): `WriterLease` holds one exclusive lock on
  `orchestrail-delivery/lock`; `Lease` and `require_resolved` refuse on any unresolved record.
- `scripts/delivery_controller.py`, `scripts/delivery_git.py`, `scripts/delivery_closure.py`
  (deeper): live base checks, merge plans and closure delta; citations are in the specification.
- `hooks/git_rails.py` (entry point): `finalization_bound` binds root, receipt fields, branch and tip.
- `scripts/finalization_evidence.py`, `scripts/finalization_knowledge.py`,
  `scripts/finalization_archive.py` (deeper): integration ref, index baseline, link relocation.
- `scripts/codegraph_cache.py` (entry point): borrows the exclusive lease; entry lock already exists.
- `scripts/sync.sh` (entry point): write steps run as separate processes after the preflight.

Files read: 10/12 (5 entry-points, 5 deeper)

### Open Questions
None

## Archived Solution Design — Variants
1. Kernel locks, nested worktrees and closure-time knowledge updates. Advantages: locks end with their process, earlier code is excluded by the existing lock file, reviewed heads stay unchanged. Disadvantages: Finalization and the hook need a second checkout mode. Risk: an error in deletion checks.
2. An owner registry with PID and heartbeat, and sibling worktrees. Advantages: rich diagnostics. Disadvantages: liveness after a crash is a guess and the hook does not govern sibling directories in projects without a production scope.
3. A clone per specification. Advantages: complete Git isolation. Disadvantages: records, numbers and merge locks need another shared place.

## Archived Solution Design — Rejected
- Owner registry: liveness after a crash is a guess.
- Clone per specification: shared state would move to another store.
- Merging the base into a reviewed stack: it changes reviewed heads.
