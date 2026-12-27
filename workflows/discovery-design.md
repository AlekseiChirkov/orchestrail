---
description: Discovery Step 3 — Generate 2-3 architectural variants, decide autonomously by default (--step-by-step to choose yourself), record decision
phase: discovery
step: 3
reads:
  - "<spec>"
  - ".ai/memory/state.md"
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "git"
writes:
  - "<task-dir>/state.md"
called_by:
  - "discovery"
loads:
  schema_version: 1
  mandatory:
    - path: rules/protocol-decomposition-verification.md
    - path: rules/contract-model-selection.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/bootstrap-discovery.md
    - path: rules/protocol-autonomous-decision.md
  conditional:
    - condition_id: protocol_orchestration_escalation
      condition: "run.orchestrator == spec-run"
      path: rules/protocol-orchestration-escalation.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/discovery-design <task-directory> [--step-by-step]`
Called by: `/discovery` as Step 3.

Resolve artifacts inside the task directory. Default is autonomous;
`--step-by-step` waits for architecture choice. Reuse parent context; standalone
use applies the `bootstrap-discovery` bootstrap.

## Guard

1. Missing task `state.md` / `## Task Analysis` → **stop**: run `/discovery-analyze`.
2. `flow: quick` → report that design is skipped; retain `## Contract (quick)`.
3. Require `## Decomposition` / `decomposition: complete`, `plan.md`, and every
   listed subtask description. Missing input → **stop**: complete `/discovery-decompose`.
4. `discovery: complete` or an existing `## Solution Design → ### Decision` →
   **stop** for explicit overwrite confirmation unless already confirmed by the
   parent for this exact rerun. Preserve execution/validation progress.

## Instructions

Before any write apply
`protocol-decomposition-verification → ## Verify a decomposition → ### Started-record preservation`.
Rerun model selection whenever a description or selection-relevant plan cell changes.

1. Read Task Analysis, `plan.md`, relevant descriptions and binding principles/ADRs.
   Generate 2–3 viable approaches with summary, advantages, disadvantages and risks.
2. Select the winner:
   - Step-by-step: present the variants and **wait** for the user's choice.
   - Autonomous: apply `protocol-autonomous-decision → ## Autonomous Decision Protocol`:
     score all five lenses, apply its anti-overengineering filter and tie-breaks,
     and escalate only at its threshold. Under `/spec-run`, leave unresolved
     Class B intent for the parent's batch gate rather than inventing an answer.
3. Upsert `## Solution Design` in task `state.md`:

   ```
   ## Solution Design

   ### Variants
   <approaches with advantages, disadvantages and risks>

   ### Decision
   <winner and evidence-based rationale>

   ### Scope
   #### In
   <included outcomes>
   #### Out
   <specific adjacent concerns and exclusions>

   ### Rejected
   <alternatives and reasons>

   ### Off-limits
   - <specific boundary that must not be crossed>

   ### Invariants
   - <condition maintained throughout implementation>

   ### Acceptance Criteria
   - <binary observable task-level criterion>
   ```

   Write one distinct, single-line `- ` bullet per requirement in these three sections.
   Preserve the complete text so Validation can use it as the exact check-table key.

   Autonomous mode also writes `### Autonomous Decision` inside Solution Design
   using the canonical score table, winner, anti-overengineering check and evidence.
   Under `contract-decomposition-coverage → ## Coverage and Interfaces`,
   include every `task`-owned criterion ID in design Acceptance Criteria.
   Write one invariant per resolved interface and bind its Contract to that item's
   `INV-<n>`. Only under `/spec-run` use `pending:Q<n>` for unresolved intent
   with one matching question in `## Open Questions (batch)` in the analysis format.
4. Reconcile the chosen Scope, constraints and criteria into affected unstarted
   descriptions and `plan.md` summaries/dependencies. Preserve the six-section
   format, leaf-health constraints, statuses and progress. Record material changes
   in Decomposition Decisions. If the design requires a different decomposition,
   run `/discovery-decompose` with this decision as input and its overwrite Guard; then
   recheck alignment. Preserve optional/legacy columns under
   `contract-model-selection → ### Model columns and resolution`. A scope change in a
   subtask with any populated provider model cell/column or legacy `Model` cell
   makes its recommendation stale and needs a fresh bulk `/discovery-select-model`
   before discovery finalization; mark the selection checkpoint incomplete and report the stale recommendation without
   assigning or silently changing models here. Started
   work that conflicts with the decision is a reconciliation blocker, not permission
   to rewrite progress.
   Never edit covers tags or resource declarations directly. Route coverage
   changes through guarded `/discovery-decompose`.
5. Apply `/validation-finalize → ## Instructions → ### ADR schema`'s architecture-decision trigger. If it fires,
   invoke `/adr-new <task-directory> --provisional`; final validation promotes the
   record rather than duplicating it. Otherwise record under `### Decision`:
   `adr: not triggered — <reason>`. Report ADR creation failure and continue;
   preserve the design reasoning in state.
6. Unless task `state.md` has `## Repositories`, resolve
   `CONTEXT_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/context-pack.sh}"`;
   when it names a readable file, run
   `bash "$CONTEXT_HELPER" basis --work <project directory> --task <task-directory>`,
   where the project directory is the parent of the `.ai` directory that contains the
   task directory. On exit 0 append the printed `line` as the last line of `### Decision`.
   Otherwise write no design-basis line. This follows step 5 so an `adr/index.md` row
   added there is already included in the basis. Multi-repository tasks retain no basis
   line and their packets report `design-basis-status: unrecorded`.
   On a confirmed rerun, step 3 rewrites `### Decision` and this step writes a fresh line;
   never retain a previous basis while replacing its decision.
7. Report: `Step 3 (Architectural Design) complete. Decision recorded.` Mention
   reconciliation changes or outstanding batch questions. Under an autonomous
   parent this is a progress marker, not a handoff; standalone use ends here.
