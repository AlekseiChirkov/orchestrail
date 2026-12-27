---
description: Validation Step 3 — Compile numbered issue list with priorities, present to user, wait for decision
phase: validation
step: 3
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
called_by:
  - "validation"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
  conditional:
    - condition_id: standalone
      condition: "invocation.mode == standalone"
      path: rules/bootstrap-validation.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/validation-issues <task-directory>`
Called by: `/validation` as Step 3.

Task directory = provided argument (trailing slash optional).

---

## Guard

Before accepting earlier decisions or completion, read the first non-blank body line of
`## Contract Check` and `## Code Review`. A line beginning `blocked: verification check ` or
`stale: verification review pending` rejects that prior result. **stop**: "Verification check
<name, or stale review> requires refresh. Rerun its existing writer: `/validation-contract`,
`/validation-review` or `/validation-issues`, in dependency order." Preserve prior evidence;
write no issue decisions, fix assignments, execution or finalization on this path. Clean
sections continue through the existing guards below; presence alone does not clear a marker.

1. Read `state.md` in the task directory.
2. Check `## Phases → validation`. If `complete` → **stop**: "Validation phase is already complete. Re-running will overwrite existing artifacts. Confirm to proceed? (yes/no)" Wait for explicit confirmation.
3. Check `## Code Review` present in `state.md`. If missing → **stop**: "Step 2 (/validation-review) must be completed first. Run /validation-review <path>."
4. Otherwise → continue.

---

## Instructions

Load the `bootstrap-validation` rule (`## Context Bootstrap`) before writes when standalone.
Code-review severity maps directly to issue priority: `critical`, `important`, `optional`.

1. Read `state.md` — extract `## Contract Check` and `## Code Review`, including contract
   `### Check Findings` and review `### Findings`, even when a record marker says `none`.
   Include every task-level failed check with its command working directory, exit code,
   output evidence and at least `important` priority; retain published finding ids.
2. Deduplicate the contract/review findings into one stable numbered list; preserve issue
   numbers and decisions on resume. Invariant/Off-limits failures are `critical`;
   unmet Acceptance Criteria are at least `important`. For each item:

```
[N]. <Task name>
     Problem: <what is wrong or can be improved>
     Solution: <what specifically to do>
     Priority: critical | important | optional
     Findings: <ids>
```

Use the existing deduplication; include `Findings: <ids>` only for items with record ids.
Preserve prior assignments and completed fixes, but reuse earlier decisions only when supported
by refreshed findings. Replace the stale marker only after successful issue refresh.

3. Present the full list to the user.
4. **Wait for user's response**: which tasks to fix now, which to defer.
   Under `/spec-run`, use its declared override: approve critical /
   important, defer optional, and record that the split was automatic. An empty issue list
   needs no decision: write `None` to both subsections and continue.
5. Upsert in `state.md`, preserving prior resolved decisions:

```
## Issue List

### Approved
<number>. <complete issue title as classified>
    Reason: <approval or resolution evidence>

### Deferred
<number>. <complete issue title as classified>
    Reason: <deferral or withdrawal evidence>
```

Keep the entire title on the numbered line, including any dashes within it. Put
decision explanations and resolution evidence on separate indented `Reason:`
lines. Reuse the same title in the corresponding fix classification row.

6. Report: "Step 3 (Issue List) complete. N approved for fix, M deferred."
Return to the caller; this is a progress marker.
