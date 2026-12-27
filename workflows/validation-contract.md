---
description: Validation Step 1 — Verify implementation against Invariants, Acceptance Criteria, Off-limits
phase: validation
step: 1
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
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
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

Apply `contract-verification → ## Review procedure` with `prepare --level task --scope-key task
--step contract --task <absolute task> --work <resolved work directory>` and one `--listed` per
resolved task-owned path. Preserve a recorded task baseline and packet hashes when applicable.
Use the same options for `record --draft <path>`; checks use `run --check <name> --reuse`
with the selected task, work and local AI directory. The task record has a null verdict.

For task and composite checks, collect the resolved `working_dir:` values of subtasks
owning the complete selected file list. For quick tasks or a permitted empty list, use the
invocation directory. Select each distinct real directory's local `.ai/context/runbook.md`;
otherwise select `../.ai/context/runbook.md` and execute in the parent directory. If neither
exists, report undefined checks for that directory. Deduplicate by check name, real execution
directory and exact command value. Order by directory path bytes, then `test`, `lint`,
`typecheck`. A result belongs solely to its exact instance: one passing service cannot hide
another service's non-zero result. Use the helper only when every instance shares its local
runbook and command directory; otherwise use full native review and `none — multi-repository`,
including several directories within one worktree. Preserve native permissions and controls.

When scoped verification falls back, follow the full review and check classification in `contract-verification → ## Review procedure` and append the verification entry for the observed outcome.

Load the `bootstrap-validation` rule (`## Context Bootstrap`) before reading implementation files or
writing project files; run the full bootstrap when invoked standalone. The rule owns
the load order, umbrella precedence, conditional sources, and reporting.

---

For `method.policy == v1` apply `contract-test-method → ## Contract acceptance`.

## Instructions


If a required check cannot complete, upsert `## Contract Check` holding only
`blocked: verification check <name> could not complete — <detail>` followed by the
`verification: review task contract none — blocked` entry. In the same state update,
insert `stale: verification review pending` as the first non-blank body line of existing
`## Code Review` and `## Issue List`. Preserve their contents as prior evidence.
Write no successful review and **stop**: "verification check <name> could not complete —
<detail>. Rerun `/validation-contract` after resolving this check." Only a successful writer
replaces its stale marker; a refreshed contract alone never completes downstream review.


1. Read `state.md` — extract `## Solution Design`: `### Invariants`, `### Acceptance Criteria`, `### Off-limits`.
   **`flow: quick`:** there is no `## Solution Design`. Read the same three sub-sections from
   `## Contract (quick)` instead — the quick tier's contract is inline and mandatory
   (`contract-quick-execution → ## The quick path — what changes`). Everything below is unchanged.
2. Resolve the complete implementation file list referenced in parent `state.md → ## Subtask Progress → T-XX → target_files:` for each T-XX subtask.
   Resolve each file relative to its subtask's `working_dir:`. `flow: quick` has no leaf
   blocks: use the cumulative file list recorded alongside `## TDD (quick)`. If absent,
   recover only from task-specific git evidence and persist the source. Do not treat an
   unrelated/latest commit or an unbounded worktree diff as proof of task ownership.
   If ownership cannot be established → **stop**: "Identify the task's changed files first."
   Use the complete list for `--listed`, command-directory selection and the change manifest.
   Run every defined check through `run --reuse` when eligible, otherwise through its permitted
   native path. Classify checks using the review procedure, including at least `important`
   severity for each non-zero exit. Undefined checks are evidence gaps. Use `prepare` after
   required checks and before semantic inspection. In full and fallback scope read the complete
   selected surface and perform every existing semantic check. In finding-led scope freshly
   inspect every fix-diff path in full, current evidence paths required for `rereview`, and
   additional context needed to judge them. Answer every open finding; widen for an interface
   or shared invariant change or unknown impact. Carry only eligible inspection evidence.
   Judge every obligation in `rereview`; keep all exact-text result rows, including carried
   evidence references. Full review judges every contract item.

Before each check and before publication, apply the mutation rule in
`contract-verification → ## Review procedure` to every required result, including the
independent GREEN check where required and native runs. After the first input change, refresh
all stale required checks against current inputs, including any required independent GREEN
execution, then run `prepare` again when available and repeat affected inspection before
publication or accepting a fallback result. Without the helper, rederive the full inspection
surface from current inputs for native fallback. No check may execute more than twice. If the same check changes
inputs on both runs, use detail `inputs changed on both runs`. If a different check or an
intervening edit changes inputs again, name the first stale required check and use
`inputs changed again during review`. Evidence that remains stale takes the same blocker
path; start no third check and publish no verdict.

3. For each Invariant: verify it holds. Record pass/fail with reason.
4. For each Acceptance Criterion: verify it is met. Record pass/fail with reason.
5. For each Off-limits constraint: verify it is not violated. Record pass/fail with reason.
Before upserting the successful section, revalidate every check against current inputs,
save the reviewed draft under `<task>/verification/drafts/` and publish with `record` using
the same preparation options and a null verdict. Follow the one-correction refusal bound and
full fallback procedure; a publication conflict leaves the winning state and marker intact.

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

### Check Findings
<each failed check: check name, command working directory, exit code, output evidence or reference,
at least important severity; include the finding id when a record is published>
```

The DM-8 entry is the last line of the upserted section, after tables, findings and any
critical-gate decision. Use `verification: review task contract #<seq> <scope> sha256:<file hex>`
with the published record's byte digest; without publication use
`verification: review task contract none — <reason>`. Reasons are `unavailable`, `disabled`,
`native-required`, `multi-repository`, `helper-error` or `blocked` according to the observed
outcome. Incomplete required checks always select `blocked`. Retain check failures even with
`none`; `/validation-issues` consumes them independently of publication.

7. **Critical-failure stop gate.** If at least one Invariant or Off-limits entry has status `FAIL` — **stop immediately** before yielding back to the orchestrator or `/validation-review`:
   - List all critical failures (Invariant / Off-limits) with reasons.
   - Ask the user: "Critical contract failures detected. Choose: (1) pause validation and fix now, (2) continue review with these failures marked `critical` in the issue list."
   - Wait for explicit user decision. Do not proceed to `/validation-review` or any subsequent step until an answer is received.
   - Record the chosen decision in `state.md` as `### Critical Failures Decision: <pause | continue-marked>`.

   Acceptance Criteria failures do not trigger the gate — they are batched for `/validation-issues` as usual.

8. Report: "Step 1 (Contract Verification) complete. N passes, M failures (K critical)."
This is a progress marker; return to the caller only after the critical gate is resolved.
