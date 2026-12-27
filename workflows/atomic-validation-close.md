---
description: Atomic Validation Step 3 — Close the task, update parent plan status to reviewed
phase: atomic-validation
step: 3
reads:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "git"
called_by:
  - "atomic-validation"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-repair.md
    - path: rules/contract-delta-operations.md
    - path: rules/contract-delta-policy.md
    - path: rules/contract-state-progress.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-task-description.md
    - path: rules/contract-workflow-context.md
    - path: rules/contract-reports.md
      sections: ["## Completion report", "## Consuming reports"]
    - path: rules/bootstrap-atomic-validation.md
    - path: rules/contract-state-files.md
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
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/atomic-validation-close <path-to-atomic-description>`
Called by: `/atomic-validation` as Step 3. Only runs if verdict is DONE.

Atomic task directory = parent directory of the provided `description.md`.
Parent task directory = one level above.

---

A separate v1 Validator returns closure deltas only. The Orchestrator gates them on acceptance.
Only on the active repair finalization handoff, return existing canonical results first and supply all state, proposal, plan and composite effects as deltas to the Orchestrator. Make no shared writes. Preserve standalone behavior. For an accepted close triggering composite validation, use the projected closed leaf with unchanged sibling blocks. Verify membership and all other siblings normally. Return the canonical composite result once with the close delta.

## Guard

Before evaluating completion or a saved action, if the leaf's `blocker:` begins
`verification check ` or has `last_action: verification check pending`, **stop**:
"Verification check <name, or pending check> is incomplete. Rerun `/atomic-validation-check`
before proposals or closure." An older successful action never overrides these markers.

1. Read parent `state.md`. Locate the `## Subtask Progress` block for this T-XX.

For an already reviewed active child whose actual composite needs fresh integration on the
current tree, resume directly at step 5 without re-closing the child: skip steps 1–4 and the
ordinary leaf Pre-check below. Derive current approval readiness under
`/validation-execute-fixes → ### Current approval readiness`; require the child's completed
execution/validation and reviewed plan row, actual membership and a missing or stale composite
result. Before taking this bounded integration-only route, reject live leaf or composite
verification blockers, pending verification markers and blocked/stale task review sections;
**stop**: "Refresh the named verification writer before integration resume." Preserve all
leaf fields, prior audits and reports; do not run leaf verification, proposals or compression
again. Return only the integration outcome and permitted composite deltas. With no eligible
active child or uncertain membership, **stop**: "Resolve composite membership and readiness."

2. If block has `atomic-validation: complete` → **stop**: "Atomic validation already complete. Confirm to proceed? (yes/no)" Wait for explicit confirmation.
3. Otherwise → continue.

---

## Pre-check

The verified integration-only Guard route goes straight to step 5; all other calls apply
this ordinary leaf Pre-check and closure sequence unchanged.

Read parent `state.md → ## Subtask Progress` block for this T-XX.
If `atomic-validation: failed` → **stop**: "Cannot close: verdict is NEEDS WORK."
If `last_action` is not `pav-propose done` → **stop**: "Complete `/atomic-validation-propose` before closure."
Load the `bootstrap-atomic-validation` rule (`## Context Bootstrap`) before project writes, including standalone invocation.

---

Under `/spec-run`, return each shared-file change expressible by
`contract-delta-operations → ## Delta operations` as one JSON operation per line in a
fenced `delta` block, following `contract-delta-policy → ## Operation policy`.
Return every other shared-file change, including rewrites of existing proposal lines and
new fix-sibling artifacts, in a free-text `delta` block. Outside `/spec-run`, keep the
existing direct-write behavior below.

For `method.policy == v1` apply `contract-test-method → ## Leaf closure`.

## Instructions

Before updating plan.md in step 2, load `contract-state-progress → ## Status Translation Table`.

1. Update parent `state.md → ## Subtask Progress` block for this T-XX:
   - Set `atomic-validation: complete`.
   - Update `last_action:` to a one-line summary (DoD status + key outcome).
   - Keep `blocker: none` and preserve `notes:` — including the `tdd:` audit lines.
   - Preserve `target_files:` as set by `/atomic-execution-tests` and `/atomic-execution-implement`.
   - Preserve `atomic-tests:` (`green` or `n-a`). Never remove or downgrade it.

2. Update parent `plan.md`: set the `Status` column for this T-XX row to `reviewed`.
   (Translation: atomic-validation `complete` → plan.md `reviewed` — per Status Translation Table in contract-state-files)

   **Orchestrated mode (`/spec-run`) — do not write the file.** Running as the Validator
   sub-agent, report the transition (`T-XX → reviewed`) as a delta and let the orchestrator
   apply it; `plan.md` has exactly one writer (`contract-orchestration-state → ## Shared-file discipline`). In
   every other mode, make the edit here. State which mode applies in the step 6 report.

3. Do NOT write to `T-XX/state.md` — it does not exist in the new structure.

4. Run `/compress-state --auto` on the parent task's `state.md`; under `/spec-run`, return this shared edit as a delta.

5. **Composite integration-validation trigger (only when this T-XX is a leaf child of a composite).**

   Find a composite block whose actual `children:` list contains this leaf. No membership
   → skip step 5. Do not infer membership or derive a parent from ID spelling; Type 3
   leaves and promoted letter-suffixed parents can use overlapping ID forms.
   For the matched composite:
   a. Derive current approval readiness under `/validation-execute-fixes → ### Current approval readiness`.
      From the actual `children:` list derive active children, excluding only proven inactive historical
      fixes; preserve the stored membership. Keep ordinary, approved and completed children active.
      Unapproved started or uncertain work stops through that same readiness procedure.
   b. Check every active child's atomic-validation status in `## Subtask Progress`.
   c. If ALL active children have `atomic-validation: complete`:
      - Verify the composite's `description.md` exists (`T-04-<slug>/description.md`) and contains `## Acceptance Criteria`.
      - Preserve a completed result only when its verified evidence matches the current
        combined tree and derived active children; stale or missing evidence requires integration.
      - In a `per-composite` task, return `composite-ready: <composite id>` instead of invoking `/composite-validation`. Include the child close deltas. Apply this same return for v1 `per-leaf` pending the composite test commit.
      - Otherwise, if yes and current integration is needed → call `/composite-validation <path-to-composite-description.md>`.
        Under `/spec-run`, return shared updates and any new sibling creation as deltas.
      - If no → **stop**: "Composite T-04 has no description.md or missing ## Acceptance Criteria. Re-run `/discovery-decompose` to regenerate."
   d. If NOT all active children are complete → do not trigger yet; report "Waiting for siblings: T-04c (not yet reviewed)."


   For an integration-only resume, use the reporting instructions in step 6 and omit its
   leaf-closure status line. Report the integration result and include every returned composite delta.

6. Report: "Task T-XX closed. Status: reviewed. Parent `plan.md` and `## Subtask Progress` updated (or returned as deltas)."
   Render `contract-reports → ## Completion report` and apply
   `contract-reports → ## Consuming reports` to every returned plan, compression and
   composite delta, including results of triggered composite validation.
This is a progress marker; return composite failures to the caller before continuing.
