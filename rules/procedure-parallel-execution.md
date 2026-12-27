---
description: Coordinate qualified isolated attempts at a shared task boundary.
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-parallel-plan.md
    - path: rules/contract-parallel-integration.md
    - path: rules/contract-parallel-recovery.md
    - path: rules/procedure-parallel-handoff.md
---

## Coordinator

Only the root chooses work, invokes native controls, executes authorized Git
commands and projects shared state. Load `contract-parallel-plan`,
`contract-parallel-recovery` and `contract-parallel-integration` in full.
Helpers only check observations, project evidence or perform requested journal
CAS. Never execute a helper from a candidate checkout. Keep all baseline
escalation, logging, selection, effort, independent review and TDD gates.

1. Verify the profile in `procedure-parallel-handoff`, the plan graph and the destination. For a fresh
   eligible run hold both locks, persist the pinned positions, repository facts
   and model before any real dispatch. Reconcile first on resume.
2. Recheck stop gates, receipts, permission and capacity at every role exit,
   acceptance or readiness change. Refill in stable order, first ready parent
   validators, then submitted candidates needing validators, then eligible
   leaves. A live implementer or validator consumes one slot, including while
   paused or quarantined. Each attempt runs one role at a time. Capacity is the
   minimum of requested (default verified invocation limit), permitted and
   available after unrelated use. Record all decisions, using null for unknown.
   Reconsider a serial bootstrap after each change.
3. Require current passing integrated or composite receipts for every prerequisite.
   Never substitute a candidate. Skip blocked/deferred rows and keep dependencies
   unmet. In checkout mode allow unrelated work past a blocked position but keep
   the result incomplete. In stack mode park the affected repository suffix.
   Require an unstarted or owner-cleared leaf and valid pinned inputs. Reject
   overlap with held reservations or any unresolved earlier leaf in the combined
   graph, even when that leaf is waiting. Same-repository identical or prefix
   paths conflict. Interface and resource keys conflict globally. Unknown claims
   conflict with everything. Consult Graph.frontier only to compare a proposed
   batch with admissible order.
4. At its next integration position run an unknown leaf alone. Drain all roles,
   record disposition and park immutable exited candidates before releasing their
   claims. Resolve unknown test scope by read-only inspection and pin exact paths
   without changing Discovery. With no verified list or justified exemption
   **stop**: "unverified-test-scope". Review the source. Require concrete verified
   effects before integration. Recheck parked candidates against the new result
   before reacquiring their claims.
5. Dispatch and validate under `procedure-parallel-handoff`. When an independently approved candidate
   reaches its position perform integrated verification, gate and materialization
   under `contract-parallel-integration`. After each durable acceptance resume
   step 2. Never wait on an unrelated repository. Stop globally on any failed
   cycle. Return to the caller only with all required receipts, projections and
   dispositions reconciled. Report metrics on stop and completion.
