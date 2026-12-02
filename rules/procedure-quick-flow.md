---
description: Record the flow gate and promote quick work when a condition fails
load: on-demand
---

## Setting the flow (Discovery)

`flow:` is set during Discovery, by `/discovery-analyze`, after Task Analysis has established the
file surface and codebase impact — the facts the gate needs. `/discovery-analyze`:

1. Evaluates the four gate conditions against the analysis and records the result in
   `### Assumptions` as one line: `flow: quick|full — gate: 1<pass/fail> 2<..> 3<..> 4<..>`.
2. Writes the top-of-file `flow:` field (see the canonical format in `contract-phases → ## Canonical Status Formats`).
3. If `flow: quick` — writes the `## Contract (quick)` section instead of proceeding to
   decomposition/design; `/discovery` then skips `/discovery-decompose` and `/discovery-design`
   and runs `/discovery-finalize` directly.
4. If `flow: full` — unchanged behaviour.

Default is `full`. `quick` must be justified by the recorded gate line; an unjustified
`quick` is a validation finding.

## Mid-flight escalation (quick → full)

A quick task that, once underway, is found to breach **any** gate condition — a fourth file
proves necessary, an invariant surfaces, a shipped-pipeline behaviour must change, or a
migration is required — **must be promoted to `full`**. It is never silently finished after
a breach. Mechanical steps:

1. Stop implementing at the point of breach.
2. In `state.md`, change `flow: quick` → `flow: full` and add a
   `## Flow Escalation` line: `quick → full | reason: <which condition broke and how> | at: <what was in progress>`.
3. Ensure a full task directory exists (create it if the quick task did not have one) and
   run `/discovery-decompose` on the **remaining** work (the inline `## Contract (quick)` becomes
   the seed for the Solution Design / contract; already-done work is recorded as complete).
4. Continue on the full path from Execution.

The promotion is a normal, expected outcome, not a failure — it is the gate doing its job.
