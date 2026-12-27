# Parallel execution within a task

This release ships the scheduling and recovery contracts with **no enabled
profiles**. Both harnesses continue to execute sequentially. A worktree for
another specification is a separate feature.

## Controls

Use `/spec-run <spec> --sequential` or `/execution <task> --sequential` to
disable overlap. A positive decimal `--max-workers N` caps the number of
active roles. Both controls also work on `/execution-execute`. The full wrapper
forwards them. Quick execution ignores valid controls. Duplicate flags or an
invalid limit stop before mutation. A dry run never tests live capabilities.

A new full Discovery plan includes `parallel-plan.json`. The coordinator checks
it against the ordinary plan, descriptions, coverage and design. An unknown
claim reserves an exclusive position. A missing plan on a legacy task does
not trigger migration. Under this release the normal reason for fresh work is
`rollout-disabled`. A lower owner limit can take precedence.

## Qualification

A source release maintainer must review the owner decision, every reader and
the results of an authorized disposable rehearsal. Record exact runtime version,
permission profile, canonical root, workspace policy, capacity, tools, UTC date,
overlapping live tokens, positive scratch writes, explicit negative canary
results, protected identities and immutable output digests. Require the full
matrix from [the coordinator procedure](../rules/procedure-parallel-execution.md).
The empty approved-profile mapping in the source blocks deployment of concurrent
behavior. A setting in a consumer project cannot enable it. Never count a
synthetic or stale observation as a live probe.

## Offline recovery

1. Stop dispatch and preserve the entire task, private workspaces, candidate
   refs and evidence. Keep the checkout, HEAD and index intact. Avoid cleanup,
   manual status changes, rebases or rerunning Discovery.
2. Establish the original task and checkout identities from the recorded
   repository set. Check the release, schema and profile. Restore a matching
   reviewed reader if any is missing. Unsupported readers stop with
   `reconciliation-required` before changing state.
3. Under the project writer lease, use `parallel_journal.Store(root, task)` as
   a context manager for both OS locks. Keep it open through reconciliation.
   Read the journal, verify all referenced artifacts and compare the receipt
   chain with task state and actual destinations. `put(bytes)` persists an
   immutable artifact. `cas(expected_revision, document)` requires the next
   revision, or null and revision zero for creation. `intent` and `finish`
   construct proposals for separate CAS calls. Neither performs the effect.
4. Follow [the recovery table](../rules/contract-parallel-recovery.md) for the
   one pending operation. Offline, inspect local bundles, exact per-file old
   and new identities, receipts and observed tokens. An unreachable worker
   stays quarantined. Leave a pending publication intact until an authorized
   online invocation can establish its outcome. No absence can be inferred
   from a lost response.
5. Under an eligible matching release resume the original invocation with
   `--sequential` to drain overlap. Preserve the journal and branch model.
   Resolve outstanding owner decisions before retry. A separate `/restack`
   uses [additive anchors](../rules/contract-parallel-integration.md) only.

## Offline evaluation

Run `python3 -IB scripts/check-parallel-execution.py` on Python 3.11 or newer
with Git available. The suite uses synthetic permission records and disposable
local repositories. It performs no publication. For paired evaluations retain
the same ordered plan, receipt inputs, checks and acceptance outcomes across
variants. Compare `parallel_evidence.summary` observations with
`parallel_evidence.comparison`. Report elapsed time, overlap, retries, cost
availability and independent quality separately. Synthetic times exercise
arithmetic only. They establish neither real savings nor a host performance
qualification.
