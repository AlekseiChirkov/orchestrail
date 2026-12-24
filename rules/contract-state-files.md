---
description: Protect task state and preserve verified relocation history.
load: on-demand
---

# Workflow Process Reference

Canonical status formats live in `contract-phases` (on-demand). This contract protects state. File responsibilities and description amendments belong to `contract-task-description`; decision protocols belong to `protocol-autonomous-decision` and `protocol-subtask-classifier`. The index below points to other scoped contracts.

## Protected Sections Contract

The following sections are contracts read by orchestrators and must never be removed, renamed, or summarized by `/compress-state` or any other workflow.

**Task-level `state.md`:**
- `## Phases` (top-level and atomic)
- `## Task Analysis`
- `## Task Analysis → ### Assumptions` (decisions taken autonomously — never removed, never archived by `/discovery-archive`)
- `## Decomposition` (including `decomposition: complete` marker)
- `## Solution Design` (Invariants, Off-limits, Acceptance Criteria, Decision, Scope)
- `## Effort Inputs` — provider blocks.
- `## Effort Decisions` — append-only.
- `## Effort Bindings` — append-only.
- `## Repair Episodes`
- `## Model Selection` — preserve the complete checkpoint, evidence and digests until explicitly invalidated or replaced by bulk selection.
- `## Repositories` (multi-repository `/spec-run` only — the declared repository set and
  `cross_repo_dependencies:`; canonical definition: `contract-phases → ## Canonical Status Formats`)
- `## Subtask Progress`, including the `repo:` field and the git fields `branch:` … `pr:` of
  orchestrated leaf and composite blocks, `validated_tip:`, `restack_delivery:`, `merge_commit:`, `merge_base:`, `tdd: command` and dated restack notes
- `state_receipts:` lines in `## Subtask Progress` blocks — tool-managed operation receipts written
  only by `scripts/state-tool.py`; never removed, edited, merged or summarized (canonical
  definition: `contract-phases → ## Canonical Status Formats`)
- `## Execution Report`
- `## Contract Check` (including `### Critical Failures Decision`)
- `## Code Review`
- `## Issue List`
- `## Fix-Tasks` (including `fixes-created` marker and `fixes-count` field)
- `## Deferred`
- `## Spec Phases` (multi-phase specs only — phase roadmap; never remove)
- `### Description Amendments` (if present — permanent record, never remove)
- `## Contract (quick)` (quick tier only — the whole contract for the task lives here;
  including `### Off-limits` / `### Invariants` / `### Acceptance Criteria`. Read by
  `/validation-contract` and `/validation-review`)
- `## TDD (quick)` (quick tier only — the RED/GREEN record `/validation-review` audits)
- `## Flow Escalation` (if present — the recorded `quick → full` promotion; never remove)
- `## Improvement Proposals (T-XX)` (written by `/atomic-validation-propose`, read by `/execution-finalize` after
  the execution phase — removing it loses the batched `Do Now` items before they are surfaced)
- `## Integration Issues (T-XX)` (written by `/composite-validation` step 2d — the
  recorded approve/defer decision for integration failures; read by its own step 3 when creating
  D8 fix siblings and on every re-run, so it must survive compression)
- `## Open Questions (batch)` (orchestrated mode only — class-B ambiguities awaiting a human
  decision. The header and its entries may be cleared only by `/spec-run`, after the human has
  answered; no other workflow may remove or summarize them)
- Top-of-file lines that must never be removed or modified:
  - `spec_path:` — current-location pointer to the original spec; only verified Finalization relocation may change its path
  - `flow:` — the tier selector (`quick` | `full`) set during Discovery, and `branch_model:` once selected
  - `active_phase:` — active spec phase number (multi-phase only)
  - `spec_phase_count:` — total number of spec phases (multi-phase only)

**Finalization relocation exception:** the required helper may add/update only the active
`finalization:` phase marker and current-location `spec_path:` pointer, and journal exact
mechanical relative-link/index edits for moving current task/spec artifacts. Retain byte-exact
original snapshots, manifests and stable old-path resolution. Never rewrite original Git fields,
requirements, historical decisions/progress, state archives or TDD records. Protected state links
that cannot move under this exception block archival. Resume from journaled intent without
collision overwrite; whole-spec archival requires every phase and required scope eligible.

## Multi-Phase Spec Rules

`contract-spec-phases → ## Multi-Phase Spec Rules`.

## Legacy tasks

Legacy tasks (`temp_docs/task2_*`, `temp_docs/task3_*`) follow the pre-refactor structure (with `T-XX/state.md` and `T-XX/plan.md`) and are exempt from these rules.

## Reference Tables (moved from workflow-globals)

Descriptions require `## Goal`, `## Context`, `## Scope`, `## Steps`, `## Acceptance Criteria`,
and `## Test Plan`: `contract-task-description → ## File Responsibility`.
State fields retain:
```
  base_commit: <original branch-point SHA; never recomputed>
```
`## Status Translation Table`: `contract-state-progress`.
`## .ai/memory/state.md Entry Format` and `## .ai/project_state.md Update Rules`: `contract-project-state`.
