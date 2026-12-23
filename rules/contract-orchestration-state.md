---
description: Keep one writer for shared orchestration and finalization artifacts
load: on-demand
---

## Shared-file discipline

Repair classification drafts are written by the Validator under `<task>/repairs/drafts/`; repair records and `## Repair Episodes` lines are written only by the Orchestrator.

Canonical definitions: `contract-checkpoints → ## Helper route`,
`contract-delta-operations → ## Delta operations` and `contract-delta-policy → ## Operation policy`.

Only the Orchestrator builds role packets and writes composite journals. Only `/context-pack` builds stable packs. Workers never write either.

Sub-agents write **only** their own `## Subtask Progress` block and their own code and test
files. They must not write to:

- `.ai/memory/architecture.md`, `.ai/memory/state.md`, `.ai/memory/progress.md`
- `.ai/project_state.md`
- `.ai/adr/` and `.ai/adr/index.md`
- `plan.md`, or another subtask's progress block

Where a workflow instructs a sub-agent to update one of these, the sub-agent instead
**returns the proposed delta in its report**, and the orchestrator applies it. One writer per
shared file, always. Every such case in the pipeline today:

| Shared file | Instructed by | What the sub-agent returns instead |
|---|---|---|
| `.ai/memory/architecture.md` | `/atomic-execution-finalize` step 1b (Implementer) | the module entries to add or update |
| `.ai/memory/state.md`, `.ai/project_state.md` | the finalize workflows | the entry line, in the format `contract-state-files` defines |
| `plan.md` | `/atomic-execution-finalize` step 2 (Implementer: `Status` → `done`) and `/atomic-validation-close` step 2 (Validator: `Status` → `reviewed`) | the T-XX row and its new `Status` value |
| `plan.md`, the `[composite]` block, `## Integration Issues (T-XX)`, and any D8 fix-sibling directory + row | `/composite-validation` steps 2 and 3, via a fresh composite reviewer or legacy `/atomic-validation-close` step 5 inside the **Validator** | the composite row's new `Status`, the composite block's new field values, the approve/defer list, and — for a D8 sibling — the directory to create with its `description.md`, its `plan.md` row, and its leaf block |

`plan.md` is named here explicitly, not left to inference: setting the subtask's `Status` is the
whole job of `/atomic-execution-finalize` step 2 and `/atomic-validation-close` step 2, so without the delta-return route a
sub-agent would be instructed to do the thing this section forbids. The carve-out for "its own
`## Subtask Progress` block" does **not** extend to `plan.md` — a composite's rollup row is not
any single sub-agent's own row.

For `per-composite`, the Validator returns the ready signal through child close.
Only the root dispatches the independent composite reviewer after integration.
That reviewer returns all shared changes as deltas, including sibling creation.
On the legacy route the Validator returns the same deltas at child close.
Only the orchestrator creates the directory and writes the rows.

The active publisher writes immutable records. In sequential `/spec-run`, the assigned
independent reviewer may write its own draft and immutable record, including for composite
review; this narrow exception does not grant shared-state writes. Return the record path and
byte digest with the state delta. Only the orchestrator verifies that publication and applies
composite deltas. If interrupted, accept only a verified matching record and delta; otherwise
conduct full independent review and keep the existing record.
When the caller owns publication, the reviewer returns its draft and pinned review identity
through `contract-verification → ## Review procedure`; the root publishes the record before
applying the state delta and derives the notes entry from the publication result.

For a stopped composite, only the orchestrator applies the verified blocker delta.
See `/spec-run` step 4.3 for current evidence and the three permitted shared changes.

After each sub-agent returns, the orchestrator verifies that the subtask's progress block is
structurally intact (required fields present, status vocabulary valid). An agent that died
mid-write leaves a truncated block; repair it or re-run the step before continuing.

## Finalization ownership

`/finalization` is invoked separately after owner integration and requires independent
review of delivery evidence, recovery, knowledge and archival. It retains original Git/TDD
field ownership; its helper owns only the additive finalization marker, current spec location
and journaled mechanical relocation. Canonical contract: `contract-finalization-state → ## Finalization`.
When an active parent owns shared files, workers return exact deltas for architecture, memory,
domain, runbook/environment and current indexes; the parent applies them once. Standalone
finalization owns those surgical updates, preserving unrelated work and tracking policy.
