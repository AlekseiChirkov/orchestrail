---
description: Phase 1 — Discovery orchestrator: analyze task, decompose, design architecture, finalize plan
phase: discovery
step: "-"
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
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "run-log"
  - ".ai/memory/state.md"
called_by:
  - "spec-run"
  - "bugfix"
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-dry-run.md
      sections: ["## Dry-run contract"]
    - path: rules/contract-delivery.md
    - path: rules/contract-project-files.md
    - path: rules/contract-flow-tiers.md
    - path: rules/contract-phases.md
    - path: rules/contract-run-log-routing.md
    - path: rules/contract-run-log-values.md
    - path: rules/contract-spec-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/procedure-run-log.md
    - path: rules/bootstrap-discovery.md
    - path: rules/protocol-autonomous-decision.md
  conditional:
    - condition_id: protocol_orchestration_escalation
      condition: "run.orchestrator == spec-run"
      path: rules/protocol-orchestration-escalation.md
      on_unknown: load
    - condition_id: contract_quick_execution
      condition: "task.flow == quick"
      path: rules/contract-quick-execution.md
      on_unknown: load
    - condition_id: procedure_quick_flow
      condition: "task.flow == quick"
      path: rules/procedure-quick-flow.md
      on_unknown: load
    - condition_id: protocol_quick_flow_gate
      condition: "task.flow == quick"
      path: rules/protocol-quick-flow-gate.md
      on_unknown: load
    - condition_id: contract_tdd_tests
      condition: "task.flow == quick"
      path: rules/contract-tdd-tests.md
      on_unknown: load
    - condition_id: contract_tdd_green
      condition: "task.flow == quick"
      path: rules/contract-tdd-green.md
      on_unknown: load
    - condition_id: contract_tdd_lifecycle
      condition: "task.flow == quick"
      path: rules/contract-tdd-lifecycle.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/discovery <path-to-spec> [--phase N] [--step-by-step] [--dry-run]`

Parse local arguments first. For `--dry-run` go directly to Dry-run. Otherwise skip it.

## Dry-run

Apply `contract-dry-run → ## Dry-run contract`. Report unavailable inputs
and changes observed while reading under `Uncertain`. Follow these decisions in order.

1. `Resolved spec` — Use only the local reads in resolution-only Step 0. Put missing or invalid input and unresolved phase under Uncertain.
2. `Task directory` — List the prospective path. Report duplicate tasks and overwrite confirmations as uncertain.
3. `Children` — List the applicable steps without running them. Even with `--step-by-step` ask no question.
4. `Derived analysis` — Describe missing analysis and the local sources that would supply it.

**Stop after the dry-run report.**

## Ordinary execution

Example: `/discovery .ai/specs/01-add-oauth.md --phase 2`

Use `contract-phases → ## Capabilities` for the declared mechanisms and their fallback paths.

The spec must be a file in `.ai/specs/`. Child workflows take the task directory,
not the spec path. `/discovery-select-model` is required after decomposition for full flow.

## Execution Modes

For the verified delivery child apply `contract-delivery → ## Child handoffs`
when recording the flow route and answering delegated decisions.

State the selected mode before Step 1 and pass `--step-by-step` to children only
when that flag was supplied.

| Mode | Behavior |
|---|---|
| Autonomous (default) | Run all remaining children in this turn. Completion reports are progress markers, not handoffs. |
| Step-by-step | Resolve questions interactively; after each child, report artifacts, key decisions and the next step, then **stop** and wait for review. No extra review pause after the final report. |

### Autonomous mode overrides

For this phase, resolve ambiguity using `protocol-autonomous-decision → ## Autonomous Decision Protocol` instead of the global wait-for-decision and doubt-stop rules. Research
principles → relevant ADRs → memory → codebase patterns → best practice. Record
requirement resolutions in `## Task Analysis → ### Assumptions`, decomposition
choices in `plan.md → ## Decomposition Decisions`, and architecture scoring in
`## Solution Design → ### Autonomous Decision`. Derive missing Acceptance Criteria
from the spec and record that assumption.

Escalate only on the protocol's threshold, a hard blocker, or an overwrite Guard.
Under `/spec-run`, its Class A/B escalation and Discovery batch gate take precedence.
Overwrite Guards still apply. Standalone Discovery stops at its phase boundary.

### Step-by-step mode behavior

After a nonfinal child completes, output `Step <N> complete — review requested`,
the artifacts written, key decisions, and next child. Continue only after explicit
go-ahead. A skipped child requires no review pause.

## Context Bootstrap

Apply the `bootstrap-discovery` rule's Context Bootstrap once per context. Children
reuse that context; standalone children bootstrap it themselves. Skip missing files,
load umbrella before local context, and report the files loaded and applicable constraints.

## Guard

Run the read-only checks in Step 0 before creating or replacing artifacts.
Missing/invalid input, conflicting task locations, ambiguous phase boundaries, and
an overwrite requiring confirmation all **stop** the workflow. A confirmation
already given for this exact rerun applies to its children; do not ask repeatedly.
An encompassing parent may request **resolution-only Step 0** to locate artifacts
for resume. That read-only operation accepts completed Discovery without an
overwrite confirmation and returns before state changes, logging or child execution.

## Step 0 — Bootstrap

1. Parse arguments; if the spec path is missing, **stop** and request it. Verify
   the file exists under `.ai/specs/` and its first heading is H1. Otherwise
   **stop** with the invalid path or missing-title reason.
2. Read the spec. Without `## Acceptance Criteria`, derive criteria in autonomous
   mode; in step-by-step mode, ask whether to continue with interactive clarification.
3. Resolve phase scope using `contract-spec-phases → ## Multi-Phase Spec Rules`:
   - Use a `## Phases` manifest when present; every listed phase must map to one
     `## Phase N` or `### Phase N` section. Otherwise detect distinct phase numbers
     from those headings. Two or more phases means multi-phase.
   - Ambiguous, duplicate or unmapped boundaries → **stop** and report them.
   - `--phase N` must name an existing phase; reject it for a single-phase spec.
   - Resolution-only parent resume without `--phase`: first select the unique
     existing phase task whose validation is incomplete. Multiple unfinished tasks
     → **stop** and request an explicit phase. Otherwise use the default below.
   - Default without `--phase`: select the lowest phase with no task directory
     anywhere under `.ai/tasks/`, including completed tasks. If none remains,
     report all phases discovered; a resolution-only parent may inspect the last
     completed phase, while standalone discovery **stops** and requests an explicit phase.
   - Match existing tasks in todo and completed by their top-level `spec_path:`
     and selected `active_phase:`. Use their actual directory names. For a new
     task apply the owning project's convention (`## Task directory naming` in
     `.ai/README.md`) per the phase contract. Defaults are `NNN-<slug>` and
     `NNN-<slug>-p<N>`.
4. If the filename has a numeric prefix, check other active `.ai/specs/` files for
   that exact prefix (digits before the first `-`). A collision → **stop**: `Spec prefix collision: <paths>`;
   request renaming. Do not treat a filename without such a prefix as a collision.
5. Check the matched task locations and the proposed destination under `.ai/tasks/`.
   Stop on an occupied basename bound to another source or phase. A legacy directory
   without a source pointer requires explicit identification before adopting it.
   Multiple locations → **stop** and report them. A completed location may be
   adopted only for resolution-only parent inspection; otherwise **stop** and report
   its path. Never create a duplicate in `todo/`.
6. For an existing task, read its `state.md`; missing or malformed phase state →
   **stop** and report what must be repaired. For `discovery: complete`, require
   overwrite confirmation only when rerunning Discovery; resolution-only inspection
   adopts existing artifacts without mutation. Preserve all existing
   fields, execution/validation statuses, and progress. For `in-progress`, resume
   using Step 0.5. For `not-started`, begin analysis.
7. **Resolution-only parent call:** return the resolved spec/task paths, phase and
   existing phase statuses now. Do not create files, set `discovery: in-progress`,
   bootstrap/log a Discovery run, or invoke children. Otherwise create the task
   directory after checks pass and initialize a new `state.md`:

   ```
   spec_path: <spec-path>
   flow: full

   ## Phases
   - discovery: in-progress
   - execution: not-started
   - validation: not-started
   ```

   On resume, preserve `spec_path:` and `flow:`; add a missing source path or
   default flow only when absent, and set only `discovery: in-progress`.
   Multi-phase tasks also carry `active_phase: N` and `spec_phase_count: M`
   alongside `spec_path:`, plus `## Spec Phases`:

   ```
   ## Spec Phases
   - phase <N>: in-discovery — <title> — <task-directory>
   - phase <K>: deferred — <title> — —
   - phase <J>: complete — <title> — <existing-task-directory>
   ```

   Mark the active phase `in-discovery`, undiscovered phases `deferred`, and
   prior phases `complete` only when their task validation is complete. If another
   discovered phase is incomplete, **stop** and report it before claiming completion
   or proceeding to a later phase. Single-phase tasks omit these phase-specific fields.

   When `/spec-run` supplies a multi-repository set, write `## Repositories` after
   `## Phases` with one repository set line per repository, in the supplied order
   (`contract-phases → ## Canonical Status Formats`). On resume add the section only when
   it is absent; never change existing lines. A task without the section is
   single-repository, and Discovery otherwise runs unchanged: analysis reads every
   repository, and `/discovery-decompose` routes each leaf to one of them.
8. Bootstrap context and open the run log before the first child.

## Run Logging

Follow `contract-run-log-routing → ## Workflow coverage and routing`. Resolve the helper from
`ORCHESTRAIL_HOME` and issue `scripts/log-step.sh run-start --pipeline discovery`
with project, resolved task, spec, current flow and flags. Keep `LOG_HELPER` and
`RUN_ID`; on a later-session resume start a new run. A parent-owned run uses the
parent's routing rather than opening an independent child run.

Log each child actually executed (`discovery-analyze`, `discovery-decompose`,
`discovery-select-model`, `discovery-design`, `discovery-finalize`, `discovery-archive`); account for nested
archive once. Add `--note approximate` to ordinary prompt steps. Carry observed
questions, stops, decisions, escalations and quick-to-full promotion counts.
Close with `run-end --outcome completed` after finalization, or `stopped` on an
early stop. Missing/failed logging never delays work; mention it once in the final report.

## Step 0.5 — Resume Check (if state.md existed)

Use explicit markers in order:

- `## Task Analysis` → Step 1 complete.
- Above plus `## Decomposition` / `decomposition: complete` → Step 2 complete.
- Above plus `## Model Selection` with `selection: complete` and current leaf evidence → selection complete. Missing, incomplete or stale evidence means resume at selection, even if design exists.
- Above plus `## Solution Design` / `### Decision` → design complete.
- `flow: quick` plus `## Contract (quick)` → Steps 2–4 intentionally skipped.

A marker whose required artifact is missing or contradictory → **stop** and
report the inconsistency. Partial T-XX artifacts without a completion marker
still enter `/discovery-decompose`'s overwrite Guard. A confirmed rerun starts at Step 1; otherwise resume at the first incomplete step.
Report the resume point.

## Execution

Run the remaining children in order, passing the task directory and selected mode:

1. `/discovery-analyze <task-directory>` — analysis and flow selection.
2. `/discovery-decompose <task-directory>` — full flow only.
3. `/discovery-select-model <task-directory>` — full flow only; persist verified or explicitly preliminary recommendations.
4. `/discovery-design <task-directory>` — full flow only. If design changes a leaf or decomposition, rerun selection before finalization.
5. `/discovery-finalize <task-directory>` — consistency, archive and final report.

Read `flow:` after Step 1: for `flow: quick`, skip Steps 2 and 3 and Step 4; create no T-XX or
`plan.md`; full flow runs all steps. Apply `contract-quick-flow` if scope requires promotion.
Selection incomplete or unavailable must stop the phase with `discovery: in-progress` and actionable recovery instructions. A child Guard or hard blocker stops the phase in either mode. In autonomous mode,
immediately invoke the next child when the previous one succeeds.

Let `/discovery-finalize` supply the single final report: artifact paths, chosen approach,
autonomous assumptions and scores when available, and the next command as text.
For quick flow, report the inline contract.

**STOP. Do not run `/execution` automatically.**
