---
description: Atomic Execution orchestrator — Execute a single T-XX subtask step by step using its description.md
phase: atomic-execution
step: "-"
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
  - "code"
  - "tests"
  - "git"
  - "run-log"
called_by:
  - "execution-execute"
  - "validation-execute-fixes"
  - "spec-run"
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-execution-control.md
    - path: rules/contract-model-selection.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-task-description.md
    - path: rules/contract-workflow-context.md
    - path: rules/bootstrap-atomic-execution.md
    - path: rules/contract-tdd.md
    - path: rules/contract-tdd-lifecycle.md
  conditional:
    - condition_id: procedure_blocker_reconciliation
      condition: "leaf.atomic-execution == blocked"
      path: rules/procedure-blocker-reconciliation.md
      on_unknown: load
    - condition_id: contract_tdd_characterization
      condition: "leaf.atomic-tests == pinned"
      path: rules/contract-tdd-characterization.md
      on_unknown: load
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

Invocation: `/atomic-execution <path-to-atomic-description>`
Example: `/atomic-execution .ai/tasks/todo/task_foo/T-01-slug/description.md`

Use `contract-phases → ## Capabilities` for the declared mechanisms and their fallback paths.

If path is not provided — ask the user and do not continue.
Atomic task directory = parent directory of the provided `description.md`.
Parent task directory = one level above.

To run a single step directly, call the child workflow:
`/atomic-execution-tests`, `/atomic-execution-implement`, `/atomic-execution-finalize`.

This cycle is test-first: `/atomic-execution-tests` establishes RED before any implementation code is
written. The governing contract is the `contract-tdd` rule.

---

## Context Bootstrap

Load the `bootstrap-atomic-execution` rule (`## Context Bootstrap`) before reading implementation files or
writing project files; run the full bootstrap when invoked standalone. The rule owns
the load order, umbrella precedence, conditional sources, and reporting.

Resolve the description and parent task paths before changing directories. Resolve
`working_dir:` from `description.md → ## Context` relative to the atomic task directory;
if absent, use the invocation directory. Set `WORK_DIR` to that absolute directory
and `AI_DIR = WORK_DIR/.ai`. The umbrella is `WORK_DIR/../.ai`.
Keep task-artifact paths absolute; run code reads, writes, and commands in `WORK_DIR`.

---

Under `/spec-run`, follow `contract-orchestration-state → ## Shared-file discipline`: write only this
leaf's progress block and code/tests. Return architecture, composite, plan, and compression
updates as deltas for the orchestrator; this applies to every child in the cycle.

## Guard

Step 0 — State Check

Read parent `state.md` (one level above the atomic task directory) and `T-XX/description.md`.

- If `T-XX/description.md` does not exist → **stop**: "description.md not found. Run `/discovery-decompose` + `/discovery-finalize` in the parent task."
- Verify `T-XX/description.md` contains both `## Steps` and `## Acceptance Criteria`. If either is missing → **stop**: "description.md is incomplete (missing ## Steps or ## Acceptance Criteria). Run `/discovery-decompose` + `/discovery-finalize` to regenerate."
- Look up this T-XX block in parent `state.md → ## Subtask Progress`:
  - If block is missing → treat as `atomic-execution: not-started` (will be created).
  - If `atomic-execution: complete` and finalization is recorded (`pae-finalize done` or
    legacy plan `done`/`reviewed`) → report completion and return to the caller.
  - If execution complete but finalization is not recorded → resume `/atomic-execution-finalize`;
    do not rerun tests or implementation.
  - If `atomic-execution: blocked` → apply `procedure-blocker-reconciliation → ## Blocker Reconciliation` before continuing.
  - If `atomic-execution: in-progress` → continue from `last_action` (may require re-running last step for idempotency).
  - If `atomic-execution: not-started` → start from step 1 of `## Steps`.

**TDD entry point.** Read `atomic-tests:` from the same block (see the `contract-tdd` rule for the
value set). Unless the Guard already selected finalization, it selects the resume step:
  - `not-started`, or the field is absent **and** `atomic-execution: not-started` → start at `/atomic-execution-tests`.
  - Field absent **and** `atomic-execution: in-progress` → pre-TDD task already underway. Do not retroactively demand RED. Append to `notes:` — `pre-TDD task, TDD step skipped` — and resume at `/atomic-execution-implement`.
  - `red` or `pinned` → frozen tests already established; resume at `/atomic-execution-implement`.
  - `n-a` → gate returned `none` with a recorded justification; resume at `/atomic-execution-implement`.
  - `green` → implementation already passed its tests; resume at `/atomic-execution-finalize`.
  - `failed` → RED could not be established. Report the recorded reason and **wait** — do not implement against a test set that never went red.

T-XX directories no longer contain their own `state.md` or `plan.md`. All progress lives in the parent's `## Subtask Progress`.

---

## Execution

For a new leaf, create its canonical progress block with `atomic-tests: not-started` before
setting `atomic-execution: in-progress`; this prevents a new task from being mistaken for a
legacy pre-TDD resume. Preserve all existing test evidence and git fields.
Do not execute descriptions marked `type: composite`; run their leaf children instead.

Before requesting a model, spawning a worker or executing a child, apply
`contract-model-selection → ### Model columns and resolution` to the parent plan row.
Read its active optional `Model (Claude)` / `Model (Codex)` column with legacy `Model`
and session-default compatibility. Resolve the configured or already-verified source root
through the canonical read-only guidance preflight. Use the same source root for the helper
and `$SOURCE_ROOT/docs/MODEL-CATALOG.md`, never CWD; installed skills read that absolute
guide, while [the relative guide](../docs/MODEL-CATALOG.md) serves source readers.
Missing guide/schema/rubric means selection unavailable: preserve session and inputs,
infer no scores/schema/candidates, and never bypass explicit-request eligibility.
For automatic checkpoints the launch owner alone calls
`selection-dispatch` immediately before execution and `selection-reconcile` on
independent receipt evidence. Require dispatch permission, honor exactly the
returned overrides and share the reservation with nested steps. Stop on mismatch
or unknown outcome. Inherit both settings for `@session-default`.
For separate explicit or legacy requests only, run the verified `model-catalog.py` helper with
`--resolve-plan <plan> --provider <provider> --row <row-id> --resolution <resolution.json>`;
use that guide for its exact input schema and keep
`execution: null`. Refresh the invocation support snapshot from actual permitted tools,
permissions and restrictions; verify requirements and owner limits before any request.
Report requested, resolved and actual identities plus visible fallback/stop reasons.
An unsupported explicit request requires an authorized eligible fallback or **stop**.
Missing Python 3.11, helpers or catalog makes selection unavailable: preserve the current
session and never bypass explicit request eligibility. Without switching capability,
execute inline in the same session only when its verified current identity satisfies
the request/fallback, or when no explicit request requires a switch, and note it.
Actual remains unknown until a separate matching current execution receipt with caller
provenance is available; a successful spawn alone is insufficient. Reuse a caller's
resolution only for the same invocation and unchanged support/restrictions.

Run child workflows in order, skipping steps already satisfied per the TDD entry point above:
1. Call `/atomic-execution-tests <path-to-atomic-description> --batch` — RED: classify test level, write failing tests from `## Acceptance Criteria`, observe them fail
2. Call `/atomic-execution-implement <path-to-atomic-description>` — GREEN: execute steps from `## Steps` until the RED tests pass, then refactor + verify
3. Call `/atomic-execution-finalize <path-to-atomic-description>` — Update parent state/plan

Step 1 is skipped only when `atomic-tests:` is already `red`, `pinned`, `n-a`, or `green`, or when this
is a pre-TDD task resumed mid-execution. It is never skipped to save time.

Stop the cycle whenever a child stops or fails; never run the next child on an unresolved gate.

Reuse the children's complete boundary reports for TDD level, RED→GREEN and verification.
After completion, add the completed steps and next command: `/atomic-validation <path>`.
Do not print another copy of the RED digest; preserve its complete recorded evidence.

This is a progress marker for an active caller, not a phase handoff.
