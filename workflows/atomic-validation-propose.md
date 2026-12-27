---
description: Atomic Validation Step 2 — Propose improvements, categorize; interactive or batch mode
phase: atomic-validation
step: 2
reads:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "<task-dir>/state.md"
called_by:
  - "atomic-validation"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-repair.md
    - path: rules/contract-delta-operations.md
    - path: rules/contract-delta-policy.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-phase-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-task-description.md
    - path: rules/contract-workflow-context.md
    - path: rules/bootstrap-atomic-validation.md
  conditional:
    - condition_id: contract_orchestration_roles
      condition: "run.orchestrator == spec-run"
      path: rules/contract-orchestration-roles.md
      on_unknown: load
    - condition_id: contract_orchestration_state
      condition: "run.orchestrator == spec-run"
      path: rules/contract-orchestration-state.md
      on_unknown: load
    - condition_id: protocol_orchestration_escalation
      condition: "run.orchestrator == spec-run"
      path: rules/protocol-orchestration-escalation.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/atomic-validation-propose <path-to-atomic-description> [--batch]`
Called by: `/atomic-validation` as Step 2. Only runs if verdict is DONE.

**Modes:**
- **Interactive** (default, no flag): prompt user for "Do Now" items before applying.
- **Batch** (`--batch`): record all proposals to `state.md` without prompting or applying. "Do Now" items are tagged for post-execution review by `/execution-finalize`.

Canonical proposal semantics: `contract-phase-control → ## Phase control`.
`--batch` means record every proposal, prompt for nothing, apply nothing. `/execution-finalize`
step 5 owns later application when selected; no caller may reinterpret the flag.

Atomic task directory = parent directory of the provided `description.md`.
Parent task directory = one level above.
Load the `bootstrap-atomic-validation` rule (`## Context Bootstrap`) before code reads or writes, including standalone invocation.

---

Only on the active repair finalization handoff, return existing canonical results first and supply all state, proposal, plan and composite effects as deltas to the Orchestrator. Make no shared writes. Preserve standalone behavior.

For tracked repair return the completion marker in leaf_delta and an empty proposal list when there are no items. Otherwise send one `section-append` for this leaf's Improvement Proposals with the three headings below in order. Keep each item on its own line without semicolons. Mirror each nonempty Do Later and Optional group as one notes entry with its heading, colon, space and items joined by spaces. Separate entries with semicolon and space. Return no other notes. Preserve prior decisions and stop for reconciliation if an existing item requires a rewrite.

## Guard

Before evaluating completion or a saved action, if the leaf's `blocker:` begins
`verification check ` or has `last_action: verification check pending`, **stop**:
"Verification check <name, or pending check> is incomplete. Rerun `/atomic-validation-check`
before proposals or closure." An older successful action never overrides these markers.

1. Read parent `state.md`. Locate the `## Subtask Progress` block for this T-XX.
2. If block has `atomic-validation: complete` → **stop**: "Atomic validation already complete. Confirm to proceed? (yes/no)" Wait for explicit confirmation.
3. Otherwise → continue.

---

## Pre-check

Read parent `state.md → ## Subtask Progress` block for this T-XX.
If `atomic-validation: failed` → **stop**: "Verdict is NEEDS WORK. Fix issues first."
If `last_action` is not `pav-check DONE` → **stop**: "Run `/atomic-validation-check` successfully before proposing improvements."

---

Under `/spec-run`, return each shared-file change expressible by
`contract-delta-operations → ## Delta operations` as one JSON operation per line in a
fenced `delta` block, following `contract-delta-policy → ## Operation policy`.
Return every other shared-file change, including rewrites of existing proposal lines and
new fix-sibling artifacts, in a free-text `delta` block. Outside `/spec-run`, keep the
existing direct-write behavior below.

## Instructions

Under `/spec-run`, return the shared proposal section as a delta; only the orchestrator
writes it. Your own leaf block remains writable.

1. Read files changed during execution from parent `## Subtask Progress → T-XX → target_files:` with focus on quality.
2. Identify improvements with concrete measurable effect:
   - **Simplification**: unnecessary layers, abstractions.
   - **Duplication**: repeated code worth extracting.
   - **Performance**: with justification (what, where, why slow).
   - **Readability**: renaming, condition simplification.
   - **Robustness**: opportunities beyond the satisfied contract.
   A newly discovered correctness defect returns to `/atomic-validation-check` as NEEDS WORK; do not
   disguise it as a discretionary improvement.

3. Categorize:
   - **Do Now**: high effect, low risk, within parent `## Solution Design → ### Scope → #### In`.
   - **Do Later**: high effect but outside `## Solution Design → ### Scope → #### In` or needs separate planning.
   - **Optional**: low effect, discretionary.
   If improvement is outside `## Solution Design → ### Scope → #### In` → automatically **Do Later**, regardless of effect.
   If no improvements found → no proposals section is written.

4. Before prompting/applying, upsert one `## Improvement Proposals (T-XX)` section
   when proposals exist; preserve existing decisions and mark applied/declined items so a
   resume cannot apply them twice:

```
## Improvement Proposals (T-XX)

### Do Now
<items or "None">

### Do Later
<items or "None">

### Optional
<items or "None">
```

   No proposals → no section. Mirror Do Later / Optional summaries in leaf `notes:`.

5. Handle unresolved Do Now items:
   - **Interactive:** present the persisted list, ask which to apply, and wait for approval.
     Apply only approved items within scope, follow the TDD gate for changed behaviour,
     preserve frozen tests, update `target_files:`, and rerun tests/lint and AC verification.
     A failed check → record `atomic-validation: failed` and stop; do not close.
   - **Batch:** do NOT prompt and do NOT apply. Report the count recorded for later review.

6. Update the parent `state.md → ## Subtask Progress` block for this T-XX: set
   `last_action: pav-propose done`, mirroring the `pav-check DONE` marker `/atomic-validation-check` writes.
   Preserve the cumulative `target_files:`, `atomic-tests:`, and all existing/TDD notes.

   **Write this line in every mode**, including zero proposals, only after all approved
   work and checks finish. It is the resume marker `/atomic-validation` reads.

7. Report: "Step 2 (Improvements) complete." This is a progress marker for `/atomic-validation-close`.
