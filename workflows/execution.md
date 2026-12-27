---
description: Phase 2 — Execution orchestrator: execute all pending subtasks via atomic cycles
phase: execution
step: "-"
reads:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<task-dir>/parallel-plan.json"
  - "<task-dir>/parallel-run.json"
  - "<task-dir>/parallel-artifacts/*"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "<task-dir>/parallel-run.json"
  - "<task-dir>/parallel-artifacts/*"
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
    - path: rules/contract-parallel.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-run-log-routing.md
    - path: rules/contract-run-log-values.md
    - path: rules/contract-run-log.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/procedure-run-log.md
    - path: rules/bootstrap-execution.md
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

Invocation: `/execution <task-directory> [--sequential] [--max-workers N]`
Example: `/execution .ai/tasks/todo/task-01-add-oauth/`

Use `contract-phases → ## Capabilities` for the declared mechanisms and their fallback paths.

If path is not provided — ask the user and do not continue.
Task directory = provided argument (trailing slash optional).

To run a single step directly, call the child workflow:
`/execution-execute`, `/execution-finalize`.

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
  RUN_ID=$("$LOG_HELPER" run-start --pipeline execution \
  --project "$(pwd)" --task <task-directory> --flow <quick|full>) || RUN_ID=""
  [ -z "$RUN_ID" ] || PHASE_OWNS_RUN=true
fi
```

Log one `step` line per subtask cycle rather than per inner workflow: after each subtask's
atomic-execution → atomic-validation loop closes, write `--step execution-execute --subtask T-XX --note approximate`
with `--tests` mirroring the leaf's `atomic-tests:` value, `--files` from its
`target_files:` count, `--gate` from the atomic-validation verdict, and `--outcome blocked`
plus `--blocker` when the subtask ends blocked. Log `execution-finalize` as its own step.

Close with `run-end` only when `PHASE_OWNS_RUN=true`; an inherited run stays open for
its owner. Do not open a second run for `/spec-run`.

Logging is best-effort: if `$LOG_HELPER` is missing or a call fails,
continue unchanged and mention it once in the final report. Never stop, retry, or ask the
user because of a log write.

---

## Context Bootstrap

Load the `bootstrap-execution` rule (`## Context Bootstrap`) before reading implementation files or
writing project files; run the full bootstrap when invoked standalone. The rule owns
the load order, umbrella precedence, conditional sources, and reporting.

---

## Guard

Before writes apply `contract-parallel → ## Entry gate` to scheduling options.
At task resolution check `contract-parallel → ## Release and resume` before
any legacy reconciliation or progress mutation.

Step 0 — State Check

Resolve the task directory to an absolute path. Read its `state.md` before writing anything.

- Missing state → **stop**: "state.md not found. Run `/discovery` first."
- `discovery` is not `complete` → **stop**: "Discovery not complete. Run `/discovery` first."
- `execution: complete` → ask for explicit confirmation before replacing completed artifacts.
- Otherwise resume from recorded progress; absent `flow:` means `full`.

For `flow: full`, require `plan.md`, read its dependency order and `## Subtask Progress`,
and report reviewed, pending, blocked, and deferred rows with reasons. A `done` leaf still
needs atomic validation. If no pending cycles remain, run `/execution-finalize` to reconcile and
close Execution; do not bypass finalization or start Validation.

For `flow: quick`, there are no subtasks or required `plan.md`; require
`## Contract (quick)` and inspect `## TDD (quick)` for the resume point.

Open the run only after resolving the flow and prerequisites. Set `execution: in-progress`.

---

## Execution

**Full tier:**
1. Call `/execution-execute <task-directory>`. Forward both supplied scheduling flags unchanged.
2. Call `/execution-finalize <task-directory>` only after the execution loop returns successfully.

**Quick tier:** Run the inline TDD step first; follow `contract-quick-execution → ## The quick path — what changes` and the `contract-tdd` rule.
Against the inline Acceptance Criteria, classify the test level, observe RED before
implementation (or record the justified `none` gate), and persist `## TDD (quick)`.
Implement within the inline contract, keep the test set frozen, run affected regression
and configured verification commands, and record GREEN plus the cumulative changed-file list.
For justified `none` without a suite, record actual manual/AC verification as completion;
never infer the exemption from missing tooling.
Resume existing evidence rather than rewriting tests after code exists. Then call `/execution-finalize`.
If any quick gate fails, stop implementation and promote per
`procedure-quick-flow → ## Mid-flight escalation (quick → full)` before continuing.

Close the owned run on completion or a stop, with the actual outcome. An inherited run
remains owned by its caller. Reuse `/execution-finalize`'s report for completed/skipped work,
verification, artifact paths and the next-phase command. Add only this invocation's
run-closing facts; do not print the same summary again.

**STOP. Do not run `/validation` automatically.** A caller with an explicit
cross-phase override owns its next phase. Child completion messages are progress markers,
not handoffs.
