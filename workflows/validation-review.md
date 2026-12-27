---
description: Validation Step 2 — Code review: readability, architecture consistency, security, edge cases
phase: validation
step: 2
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
    - path: principles/testing-standards.md
    - path: rules/bootstrap-validation.md
    - path: rules/contract-tdd.md
    - path: rules/contract-tdd-tests.md
    - path: rules/contract-tdd-green.md
    - path: rules/contract-tdd-lifecycle.md
    - path: rules/contract-verification.md
  conditional:
    - condition_id: contract_tdd_characterization
      condition: "leaf.atomic-tests == pinned"
      path: rules/contract-tdd-characterization.md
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
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/validation-review <task-directory>`
Called by: `/validation` as Step 2.

Task directory = provided argument (trailing slash optional).

---

## Guard

Read the first non-blank body line of `## Contract Check` before accepting any prior result.
If it begins `blocked: verification check `, **stop**: "Contract verification check <name>
is incomplete. Rerun `/validation-contract` before code review."

1. Read `state.md` in the task directory.
2. Check `## Phases → validation`. If `complete` → **stop**: "Validation phase is already complete. Re-running will overwrite existing artifacts. Confirm to proceed? (yes/no)" Wait for explicit confirmation.
3. Check `## Contract Check` must be present. If missing → **stop**: "Step 1 (`/validation-contract`) must be completed first."
4. Check `### Critical Failures Decision` inside `## Contract Check`:
   - If critical Invariant/Off-limits failures exist and the decision field is absent → **stop**: "`/validation-contract` stopped at the critical-failure gate. Resolve it before running `/validation-review`."
   - If decision is `pause` → **stop**: "Validation is paused pending critical-failure fix. Do not run `/validation-review`."
   - If decision is `continue-marked` or no critical failures → continue.
5. Otherwise → continue.

---

## Context Bootstrap

Apply `contract-verification → ## Review procedure` with `prepare --level task --scope-key task
--step review --task <absolute task> --work <resolved work directory>` and one `--listed` per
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

## Instructions

If a required check cannot complete, upsert `## Code Review` holding only
`blocked: verification check <name> could not complete — <detail>` followed by the
`verification: review task review none — blocked` entry. In the same state update,
insert `stale: verification review pending` as the first non-blank body line of existing
`## Issue List`. Preserve their contents as prior evidence.
Write no successful review and **stop**: "verification check <name> could not complete —
<detail>. Rerun `/validation-review` after resolving this check." Only a successful writer
replaces its stale marker; a refreshed contract alone never completes downstream review.


1. Read `state.md` — extract `## Solution Design → Decision` for architectural context.
   **`flow: quick`:** read `## Contract (quick)` instead — it holds the tier's `### Off-limits`,
   `### Invariants`, and `### Acceptance Criteria`, and `## TDD (quick)` holds the test record
   the test-coverage findings below are judged against.
   If `### Critical Failures Decision: continue-marked` is recorded in `## Contract Check` — carry every failed Invariant/Off-limits entry into `### Findings` as a `critical` item (prefixed with `contract:`).
2. Resolve the same complete task-owned file set `/validation-contract` used, including tests. For full tasks,
   union cumulative `target_files:` and resolve each subtask's `working_dir:`; for quick
   tasks, use the persisted inline file list. Do not infer quick tasks have leaf blocks.
   Use the complete list for `--listed`, command-directory selection and the change manifest.
   Run every defined check through `run --reuse` when eligible, otherwise through its permitted
   native path. Classify checks using the review procedure, including at least `important`
   severity for each non-zero exit. Undefined checks are evidence gaps. Use `prepare` after
   required checks and before semantic inspection. In full and fallback scope read the complete
   selected surface and perform every existing semantic check. In finding-led scope freshly
   inspect every fix-diff path in full, current evidence paths required for `rereview`, and
   additional context needed to judge them. Answer every open finding; widen for an interface
   or shared invariant change or unknown impact. Carry only eligible inspection evidence.
   Apply the usual risk, interface and regression checks to the fix diff and affected context.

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

3. Review for:
   - **Readability and clarity** — naming, structure, comments where needed.
   - **Architectural consistency** — implementation matches chosen approach.
   - **Security vulnerabilities** — injection, access control, secret handling.
   - **Uncovered edge cases** — null values, empty collections, error paths, boundary conditions.
   - **Contract violations** — public interfaces changed unexpectedly.
   - **Test coverage and integrity** — review the test files in `target_files:` as code, not
     as an afterthought. Load the `contract-tdd` rule and `testing-standards`. Findings:
     - A subtask with `atomic-tests: n-a` whose `notes:` justification is missing or
       hand-waving ("hard to test", "no framework", "small change", "will add later",
       "existing tests cover it") → `important`.
     - A test amendment recorded during GREEN whose stated reason blames the implementation
       rather than the test → `critical`: the contract was bent to fit the code.
     - Testable Acceptance Criteria with no corresponding test → `important`; justified
       `n-a` and recorded legacy exemptions are audited against their exemption instead.
     - Tests that assert implementation details rather than behaviour, use `Mock()` for
       repository interfaces, or whose only assertion is vacuous → `important`.
Before upserting the successful section, revalidate every check against current inputs,
save the reviewed draft under `<task>/verification/drafts/` and publish with `record` using
the same preparation options and a null verdict. Follow the one-correction refusal bound and
full fallback procedure; a publication conflict leaves the winning state and marker intact.

4. Upsert one `## Code Review` section in `state.md`, retaining prior resolution evidence:

```
## Code Review

### Findings
<numbered list: file, description, severity (critical / important / optional)>
<each failed check: check name, command working directory, exit code, output evidence or reference,
at least important severity; include the finding id when a record is published>

### Summary
<overall assessment: count by severity>
```

The DM-8 entry is the last line of the upserted section, after tables, findings and any
critical-gate decision. Use `verification: review task review #<seq> <scope> sha256:<file hex>`
with the published record's byte digest; without publication use
`verification: review task review none — <reason>`. Reasons are `unavailable`, `disabled`,
`native-required`, `multi-repository`, `helper-error` or `blocked` according to the observed
outcome. Incomplete required checks always select `blocked`. Retain check failures even with
`none`; `/validation-issues` consumes them independently of publication.

5. Report: "Step 2 (Code Review) complete. N findings (X critical, Y important, Z optional)."
Return to the caller; this is a progress marker.
