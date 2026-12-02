---
description: Validation Step 1 — Verify implementation against Invariants, Acceptance Criteria, Off-limits
phase: validation
step: 1
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/bootstrap-validation.md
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

Invocation: `/validation-contract <task-directory>`
Called by: `/validation` as Step 1.

Task directory = provided argument (trailing slash optional).

---

## Guard

1. Read `state.md` in the task directory; missing state or execution not `complete` → **stop**: "Complete `/execution` first."
2. Check `## Phases → validation`. If `complete` → **stop**: "Validation phase is already complete. Re-running will overwrite existing artifacts. Confirm to proceed? (yes/no)" Wait for explicit confirmation.
3. Otherwise → continue.

---

## Context Bootstrap

Load the `bootstrap-validation` rule (`## Context Bootstrap`) before reading implementation files or
writing project files; run the full bootstrap when invoked standalone. The rule owns
the load order, umbrella precedence, conditional sources, and reporting.

---

## Instructions

1. Read `state.md` — extract `## Solution Design`: `### Invariants`, `### Acceptance Criteria`, `### Off-limits`.
   **`flow: quick`:** there is no `## Solution Design`. Read the same three sub-sections from
   `## Contract (quick)` instead — the quick tier's contract is inline and mandatory
   (`contract-quick-execution → ## The quick path — what changes`). Everything below is unchanged.
2. Read all implementation files referenced in parent `state.md → ## Subtask Progress → T-XX → target_files:` for each T-XX subtask.
   Resolve each file relative to its subtask's `working_dir:`. `flow: quick` has no leaf
   blocks: use the cumulative file list recorded alongside `## TDD (quick)`. If absent,
   recover only from task-specific git evidence and persist the source. Do not treat an
   unrelated/latest commit or an unbounded worktree diff as proof of task ownership.
   If ownership cannot be established → **stop**: "Identify the task's changed files first."
3. For each Invariant: verify it holds. Record pass/fail with reason.
4. For each Acceptance Criterion: verify it is met. Record pass/fail with reason.
5. For each Off-limits constraint: verify it is not violated. Record pass/fail with reason.
6. Upsert one `## Contract Check` section in `state.md`; do not duplicate on rerun.
   Use `contract-format: exact`. Copy each normative bullet's complete text into the first
   cell of its corresponding table and escape literal pipes as `\|`. Write exactly one
   row per requirement, with `PASS: <observed evidence>` or `FAIL: <observed reason>`.
   For a legacy contract, preserve its original record and put the same requirements
   into one single-line `- ` bullet each, without changing scope, wording, or decisions.
   Keep historical findings and the evidence from earlier runs.

```
## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|-----------|--------|
| <complete requirement text> | PASS / FAIL: <reason> |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| <complete requirement text> | PASS / FAIL: <reason> |

### Off-limits
| Constraint | Status |
|------------|--------|
| <complete requirement text> | PASS / FAIL: <reason> |
```

7. **Critical-failure stop gate.** If at least one Invariant or Off-limits entry has status `FAIL` — **stop immediately** before yielding back to the orchestrator or `/validation-review`:
   - List all critical failures (Invariant / Off-limits) with reasons.
   - Ask the user: "Critical contract failures detected. Choose: (1) pause validation and fix now, (2) continue review with these failures marked `critical` in the issue list."
   - Wait for explicit user decision. Do not proceed to `/validation-review` or any subsequent step until an answer is received.
   - Record the chosen decision in `state.md` as `### Critical Failures Decision: <pause | continue-marked>`.

   Acceptance Criteria failures do not trigger the gate — they are batched for `/validation-issues` as usual.

8. Report: "Step 1 (Contract Verification) complete. N passes, M failures (K critical)."
This is a progress marker; return to the caller only after the critical gate is resolved.
