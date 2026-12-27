---
description: Phase 3 — Validation orchestrator: verify contract, review code, create and execute fix-tasks
phase: validation
step: "-"
reads:
  - "<spec>"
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
  - "spec-run"
  - "bugfix"
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-run-log-routing.md
    - path: rules/contract-run-log-values.md
    - path: rules/contract-run-log.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-fixes.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/procedure-run-log.md
    - path: rules/bootstrap-validation.md
    - path: rules/contract-verification.md
  conditional:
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

Invocation: `/validation <task-directory>`
Example: `/validation .ai/tasks/todo/task-01-add-oauth/`

Use `contract-phases → ## Capabilities` for the declared mechanisms and their fallback paths.

If path is not provided — ask the user and do not continue.
Task directory = provided argument (trailing slash optional).

To run a single step directly, call the child workflow:
`/validation-contract`, `/validation-review`, `/validation-issues`, `/validation-create-fixes` (which calls `/validation-classify-fixes`
as step 4a), `/validation-execute-fixes`, `/validation-finalize`.

---

## Run Logging

This pipeline writes a run log. Follow the **`contract-run-log`** rule in full — it defines the
store, the field vocabulary, and the rule that logging never blocks a run.

Apply `contract-run-log-routing → ## Workflow coverage and routing` at each boundary. Keep internal
step logging instructions and add `--note approximate` to every ordinary prompt step.

At Step 0, preserve an inherited `RUN_ID`; otherwise open an owned run with `scripts/log-step.sh run-start` through the configured helper:

```bash
LOG_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/log-step.sh}"
PHASE_OWNS_RUN=false
if [ -z "${RUN_ID:-}" ] && [ -x "$LOG_HELPER" ]; then
  RUN_ID=$("$LOG_HELPER" run-start --pipeline validation \
  --project "$(pwd)" --task <task-directory> --flow <quick|full>) || RUN_ID=""
  [ -z "$RUN_ID" ] || PHASE_OWNS_RUN=true
fi
```

Log one `step` line after each of `validation-contract`, `validation-review`, `validation-issues`,
`validation-classify-fixes`, `validation-create-fixes`, `validation-execute-fixes`, and `validation-finalize`. Carry
`--gate pass|fail` from `validation-contract` and `validation-review`, `--fix-tasks` from
`validation-create-fixes`, and `--stops 1` on the `validation-issues` approve/defer prompt when a human
answered it.

Close with `run-end` only when `PHASE_OWNS_RUN=true`; an inherited run stays open for
its owner. Do not open a second run for `/spec-run`.

Logging is best-effort: if `$LOG_HELPER` is missing or a call fails,
continue unchanged and mention it once in the final report. Never stop, retry, or ask the
user because of a log write.

---

## Context Bootstrap

Load the `bootstrap-validation` rule (`## Context Bootstrap`) before reading implementation files or
writing project files; run the full bootstrap when invoked standalone. The rule owns
the load order, umbrella precedence, conditional sources, and reporting.

---

## Guard

Step 0 — State Check

Resolve the task directory absolutely and read `state.md → ## Phases` before writing.
Missing state or execution not `complete` → **stop**: "Complete `/execution` first."
Validation complete → ask for explicit confirmation before replacing completed artifacts.
Absent `flow:` means `full`.

Before normal resume routing, inspect the first non-blank body line of each review section.
`blocked: verification check ` in `## Contract Check` resumes `/validation-contract`; in
`## Code Review` it resumes `/validation-review`. A `stale: verification review pending`
marker makes `## Code Review` or `## Issue List` incomplete even after the blocker is replaced.
Resume its successful writer (`/validation-review` or `/validation-issues`) in dependency order;
only that writer replaces the marker after success. Preserve prior evidence, assignments and
completed fixes; reuse previous decisions only when supported by refreshed findings.
Do not skip to fixes after a refreshed contract while downstream sections remain stale.

Compute current approval readiness from current approvals under
`/validation-execute-fixes → ### Current approval readiness` before routing fixes or completion.
Preserve historical assignments while resolving every uncertain or started unapproved fix.

On resume, use persisted outputs, not directory existence:
- `## Contract Check` → contract check ran; enforce its critical-failure decision before review.
- `## Code Review` → review ran.
- `## Issue List` with both decision subsections → issue decisions recorded.
- `## Fix-Tasks` with `fixes-created: complete`, valid Created list, and every approved
  issue holding a currently authorized assignment → fix creation finished. Newly approved unassigned issues resume step 4
  in append mode; never discard completed fixes.
- Every fix required by current approval readiness is `reviewed` and affected composites
  have current integration evidence → fix execution finished. Historical counts alone
  neither skip execution nor prevent completion; pending integration resumes step 5.
A partial/malformed output resumes its writer. Never infer "all fixes reviewed" from an
empty directory glob. Report the selected resume step; set `validation: in-progress`.
Open an owned run only after prerequisites and flow are known.

---

## Execution

Run sequentially, skipping only completed steps whose evidence remains valid:

1. `/validation-contract <task-directory>`.
2. `/validation-review <task-directory>`.
3. `/validation-issues <task-directory>` — record approval/deferral before applying findings.
4. `/validation-create-fixes <task-directory>` — full tier only; it calls `/validation-classify-fixes`.
5. `/validation-execute-fixes <task-directory>` — full tier only; skip only when current
   approval readiness proves all required fixes and current integration complete.
6. `/validation-finalize <task-directory>` — after approved work and final checks succeed.

For `flow: quick`, steps 1–3 remain mandatory against `## Contract (quick)`.
Skip separate fix-task steps 4–5. Apply only approved findings inline, run the TDD gate
before changed behaviour, keep frozen tests, and rerun both `/validation-contract` and `/validation-review`.
Apply `contract-verification → ## Recheck` to the fresh contract and code reviews.
Preserve the original issue decisions and record which approved items are resolved.
New findings return to the decision step. If a quick gate fails, promote per `contract-quick-flow`;
do not silently expand inline scope. The ADR trigger remains unchanged.

Any child stop/failure propagates; do not advance using an incomplete result. On a full
fix cycle, recheck the affected contract and review findings before finalization without
recreating already-recorded fix directories. Persist unresolved/deferred results.

Close only the run this invocation owns. Reuse `/validation-finalize`'s complete report for
verification, fixes, deferrals and final status; add only this invocation's run-closing facts.
Child completion is a progress marker, not an extra user handoff.
