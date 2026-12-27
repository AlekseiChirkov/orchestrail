---
description: Governed entry point for a defect — reproduce, freeze the reproduction as a failing test, fix, verify, record
phase: entry
step: "-"
reads:
  - "code"
  - "tests"
  - "git"
  - ".ai/memory/state.md"
writes:
  - "<spec>"
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
  - "run-log"
called_by:
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-dry-run.md
      sections: ["## Dry-run contract"]
    - path: rules/contract-delivery-recovery.md
      sections: ["## Workspace ownership"]
    - path: rules/contract-flow-tiers.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-project-state.md
    - path: rules/contract-run-log.md
    - path: rules/contract-run-log-routing.md
    - path: rules/contract-run-log-values.md
    - path: rules/procedure-run-log.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/protocol-autonomous-decision.md
    - path: rules/protocol-quick-flow-gate.md
    - path: rules/contract-output.md
      sections: ["## Capture", "## Reading output", "## Evidence"]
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

Invocation: `/bugfix "<defect description, URL, or file>" [--auto-mode] [--no-repro] [--dry-run]`

Parse local arguments first. For `--dry-run` go directly to Dry-run. Otherwise skip it.

## Dry-run

Apply `contract-dry-run → ## Dry-run contract`. Report unavailable inputs
and changes observed while reading under `Uncertain`. Follow these decisions in order.

1. `Task directory` — Read a local defect file or literal report. Mark a URL, missing input and multiple matches as uncertain. Never fetch a URL.
2. `Quick-gate verdict` — Use local evidence only and report unresolved eligibility under Uncertain.
3. `Reproduction test` — Describe the proposed test. Include a proposed `--no-repro` decision only if locally determinable.
4. `Reproduction result` — Always report under Uncertain because no reproduction runs.

**Stop after the dry-run report.**

## Ordinary execution

Resolve paths from the current project root. This standalone workflow completes a
quick-eligible defect lifecycle; a full-tier verdict hands over before implementation.

`--auto-mode` resolves unblocked choices through
`protocol-autonomous-decision → ## Autonomous Decision Protocol` and records the rationale in state.
Without it, ask about unresolved intent. Neither mode overrides the quick gate, test-first
contract, validation stops, or confirmations for overwriting completed work.

## Guard

In a spec worktree, route every shared knowledge update below to the task’s `knowledge-deltas.json` under the phase-control writer lease. Leave shared files unchanged until Finalization.

Also accept `--in-place`. Follow the phase-control writer lease, including `--provision` after preflight for standalone writes. Reserve new numbers through `--allocate bugfix --root <checkout> --slug <slug>`. Use the task path as identity and its directory name as stem.

1. Load the project principles, architecture and current-state memory, ADR index and
   runbook; load integrations only when relevant. Use umbrella before local context.
2. Resolve input through `spec-draft → ## Step 0 — Resolve the input` without running
   specification authoring. If input is unavailable → **stop**: request the missing report.
3. Look for a matching `kind: bugfix` task in `.ai/tasks/todo/` and `.ai/tasks/completed/`
   using its recorded defect
   source and description. Resume its first incomplete step from state; do not allocate a
   duplicate. If several match → **stop**: request the task to resume. A completed matching
   fix is reported; do not redo it without an explicit request.
4. For a new report, apply the owning project's task naming convention under
   `## Task directory naming` in `.ai/README.md`. The default is
   `.ai/tasks/todo/NNN-<slug>/` with the number returned by `--allocate bugfix`.
   Require one unused, non-traversing filename component. Record the defect source and expected behavior in `state.md`, in English.

## Run logging

Follow `procedure-run-log` and `contract-run-log-routing → ## Workflow coverage and routing`: open at Step 0 with `--pipeline bugfix`, record completed step boundaries,
then close on completion or a declared stop. Logging failure never blocks work.

## Step 0 — Resolve the defect

For a new task initialize state; for a resumed task preserve existing evidence:

```text
flow: full
kind: bugfix

## Phases
- discovery: in-progress
- execution: not-started
- validation: not-started
```

`full` is the safe initial value; Step 2 sets `quick` only after all gate conditions pass.
Record completed steps in state for resume.

## Step 1 — Reproduce

**No fix is written before the defect is reproduced.** Find the smallest failing input
and run the relevant system/test command through `contract-output → ## Capture`. Record:

```text
## Reproduction
trigger: <minimal input or sequence>
observed: <actual behavior>
expected: <correct behavior and its source>
verified_by: <exact command run>
```

When the capture provides a verified complete reference, end `observed:` with its OUTPUT
line. Read captured check results per `contract-output → ## Reading output` and handle their
evidence and gaps per `contract-output → ## Evidence`.

If it does not reproduce → **stop**: report attempts and request the missing environment,
data, timing, or version. Do not claim a fix based on an unobserved defect.

`--no-repro` applies only to defects without runtime behavior, such as a wrong comment or
literal copy. Write `skipped: <specific justification>` under `## Reproduction`. It never
licenses skipping because reproduction is difficult or only possible in production.

## Step 2 — Diagnose and write the contract

1. Identify the cause as `path:line`, affected callers and persisted/cached data. If the
   requested behavior never existed, **stop**: report the missing feature and print
   `/spec-draft "<request>"` for the user.
2. Evaluate `protocol-quick-flow-gate → ## The escalation gate` against the complete affected surface,
   including tests and any data correction. Record every result:

```text
## Contract (quick)

### Gate
1. files (incl. tests): <N> → <pass|fail>
2. new invariant: <yes|no> → <pass|fail>
3. behaviour change to a shipped pipeline: <yes|no> → <pass|fail>
4. schema change / migration: <yes|no> → <pass|fail>
verdict: quick | full

### Off-limits
<boundaries>
### Invariants
<existing invariants to preserve>
### Acceptance Criteria
- [ ] <expected result, given/when/then>
- [ ] <named adjacent behavior remains correct>
```

A defect fix often changes shipped behavior and therefore fails condition 3. When any
condition fails, set `flow: full`; this workflow **stops** and hands over. Preserve the
reproduction and diagnosis, and print `/spec-draft "<defect>" --auto-mode` followed by
`/discovery <resulting-spec>`. Run neither command automatically.

Only with all four passes, set `flow: quick` and `discovery: complete`, then
`execution: in-progress`. Recheck the gate when scope grows; on breach follow
`procedure-quick-flow → ## Mid-flight escalation (quick → full)` and stop this quick lifecycle.

For v1 only, follow `contract-test-policy → ## Uncommitted work` before
freezing tests. Its detached snapshots are the sole exception to the
commit restriction. Never commit to the user's branch.

## Step 3 — RED: freeze the reproduction as a test

Follow `contract-tdd` and `contract-quick-execution → ## The quick path — what changes`: the reproduction *is*
the RED test. Classify the test level, assert expected behavior, run it and observe failure
for the defect's reason. Run the frozen RED test through `contract-output → ## Capture`.
Record the canonical `## TDD (quick)` fields, test paths and command/output summary in
state. For observed RED with a verified complete reference, end `red-observed:` with its
OUTPUT line. Preserve the frozen test set through implementation.

`--no-repro` does not choose test level `none`. Evaluate the same test-level gate; use
`none` only with its required written justification. Keep `atomic-tests: red` or `n-a`
when present, consistent with the canonical quick TDD evidence.

## Step 4 — GREEN: fix

Fix the diagnosed cause and run the frozen tests plus affected regression checks through
`contract-output → ## Capture`. For justified `level: none`, inspect the corrected
artifact and run applicable existing checks;
record that evidence instead of claiming a nonexistent test pass. Handle
persisted bad data explicitly within the accepted gate/scope. Record results and
`target_files:` under `## TDD (quick)`; mark `green-observed` only after an observed pass.
If `atomic-tests:` exists, change `red` to `green`; preserve `n-a` for justified `none` work.
Set `execution: complete` only after verification passes, then `validation: in-progress`.

## Step 5 — Verify and record

1. Re-run the reproduction command through `contract-output → ## Capture` unless its skip
   was justified. Record the observed expected outcome; for non-runtime work inspect the
   corrected artifact instead.
2. Run applicable lint/build commands from the runbook through
   `contract-output → ## Capture`.
3. Run `/validation-contract <task-directory>` and `/validation-review <task-directory>` against the inline
   contract. Honor their stops. Present findings and record repair/defer choices before
   repair; `--auto-mode` may approve in-scope critical/important repairs and defer optional
   items, recording its rationale. Repair approved items inline within the quick gate
   and rerun affected checks. Unresolved failed criteria or critical/important findings prevent
   completion; do not silently treat them as deferred.
4. Apply the ADR trigger in `/validation-finalize → ## Instructions → ### ADR schema`, step 3. If triggered, record
   the explicit decision in state and run `/adr-new <task-directory>`.
5. Set `validation: complete`. Update the project-memory entry using
   `contract-project-state → ## .ai/memory/state.md Entry Format` and append one progress entry
   with the defect, cause, fix and verification evidence. Move the task directory to
   `.ai/tasks/completed/` only after all required checks pass.

## Step 6 — Report

Report cause (`path:line`), fix, test/`none` evidence, gate and validation verdicts, ADR
and unresolved follow-up. Then **stop**. This workflow
never commits, pushes or opens a pull request; print follow-up commands as plain text.
