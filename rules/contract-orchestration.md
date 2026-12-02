---
description: Preserve sequential orchestration and canonical role boundaries
load: always
---


# Orchestration Contract

Governs `/spec-run` — the orchestrated mode in which one spec is carried from Discovery to
finished pull requests by a set of agents with deliberately narrow context.

**Sub-agents exist to bound context, not to run work in parallel.** Execution is strictly
sequential: one subtask at a time, one agent at a time. Nothing in this rule licenses
concurrent execution, and no workflow may introduce it — the pipeline's single
`## Subtask Progress` block in the parent `state.md` has no locking and would be corrupted by
concurrent writers.

Canonical role boundaries: `contract-orchestration-roles → ## Roles`.
Shared writes and finalization ownership: `contract-orchestration-state`.
Ambiguity and stop routing: `protocol-orchestration-escalation → ## Escalation protocol`.
