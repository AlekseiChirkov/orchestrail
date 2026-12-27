---
description: Integration validation for a composite subtask — runs after all children are individually reviewed
phase: atomic-validation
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
  - "git"
called_by:
  - "spec-run"
  - "atomic-validation-close"
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-repair.md
    - path: rules/contract-decomposition-topology.md
    - path: rules/contract-delta-operations.md
    - path: rules/contract-delta-policy.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-fixes.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-task-description.md
    - path: rules/contract-workflow-context.md
    - path: rules/bootstrap-atomic-validation.md
    - path: rules/contract-output.md
      sections: ["## Capture", "## Reading output", "## Evidence"]
    - path: rules/contract-verification.md
  conditional:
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
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/composite-validation <path-to-composite-description>`
Example: `/composite-validation .ai/tasks/todo/task-01-feature/T-04-component/description.md`

Called by: `/spec-run` or `/atomic-validation-close`, or manually. The independent reviewer runs after integration for `per-composite` or after legacy child close.

If path is not provided — ask the user and do not continue.
Composite task directory = parent directory of the provided `description.md`.
Parent task directory = one level above the composite task directory.

---

## Context Bootstrap

Apply `contract-verification → ## Review procedure` at level `composite` using `prepare
--level composite --scope-key <composite id> --description <absolute composite description>
--task <absolute parent task> --work <resolved work directory>`, recorded `--base` when present,
and `--listed` for every resolved integration-surface path. Use the same options for
`record --draft <path>` and task/work options for `run --check <name> --reuse`.
The combined current tree always requires `full-integration`; no child verdict replaces it.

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

Load the `bootstrap-atomic-validation` rule (`## Context Bootstrap`) for the composite's `working_dir:`
before code reads or writes. Resolve that path relative to its description directory;
keep parent task paths absolute. Resolve each child's `target_files:` against that child's
own `working_dir:` so multi-repo integration reads the correct files.

**Orchestrated mode (`/spec-run`) — do not write the shared files.** Return the composite
block, plan rows, Integration Issues, fix-sibling artifacts, and compression as deltas for
the orchestrator (`contract-orchestration-state → ## Shared-file discipline`). The Validator's own leaf
block exemption never covers its composite. In other modes apply the edits below.

Under `/spec-run`, return each shared-file change expressible by
`contract-delta-operations → ## Delta operations` as one JSON operation per line in a
fenced `delta` block, following `contract-delta-policy → ## Operation policy`.
Return every other shared-file change, including rewrites of existing proposal lines and
new fix-sibling artifacts, in a free-text `delta` block. Outside `/spec-run`, keep the
existing direct-write behavior below.

Only on the active repair finalization handoff, return existing canonical results first and supply all state, proposal, plan and composite effects as deltas to the Orchestrator. Make no shared writes. Preserve standalone behavior. For an accepted close triggering composite validation, use the projected closed leaf with unchanged sibling blocks. Verify membership and all other siblings normally. Return the canonical composite result once with the close delta.

## Guard

Step 0 — Prerequisites

1. Read the composite `description.md`. Verify `## Context` contains `type: composite` and `children:` list.
   If not → **stop**: "This is not a composite description.md. Use `/atomic-validation` for leaf subtasks."

2. Read parent `state.md`. Locate the composite block `[composite] T-XX | …` in `## Subtask Progress`.
   If block is missing → **stop**: "No composite block found for T-XX in state.md. Run `/discovery-decompose` first."

For the owner-confirmed replay entry only, use the pinned state or verified pending
restack deltas. Require every active child independently reviewed with
`atomic-validation: complete` and the supersession note. Check the exact
`restack_delivery:` marker, current base, linear first-parent range and pinned tip.
Use `finalization_evidence.replay_binding(repo, task, branch, marker)` on applied
state or equivalent comparisons on pending deltas. Compute the active membership
and selected-path binding before and after independent review of the entire replayed
range and all Step 1 integration criteria. Require identical results. Historical
child objects, refs and composite journal are unnecessary. Return the binding,
verdict and fresh command verification to the root for the separate receipt.
On failure **stop** with the failed evidence. Skip ordinary reuse, close and fix
handling on this entry. Leave historical notes and completed phases intact.

Compute current approval readiness under `/validation-execute-fixes → ### Current approval readiness`.
Derive active children from the actual `children:` list, excluding only proven inactive historical
fixes; preserve stored membership. Keep ordinary, approved and completed children active.
Unapproved started or uncertain work stops through that same readiness procedure.

Recompute the combined subject and derived membership and compare them with the persisted
`subject_digest` and `active_children` evidence in notes. Resolve the immutable record or, for
recordless evidence, recompute the full saved snapshot of paths, modes and bytes; an unverifiable
snapshot cannot establish current integration. Treat missing or mismatched evidence as stale.
Resolve `SOURCE_ROOT` from `ORCHESTRAIL_HOME` or independently verified Orchestrail
source provenance, as in `/finalization → ## Context Bootstrap`. A verified Orchestrail
source checkout can supply the reader when the environment setting is absent.
Obtain the current machine binding from that source with
`python3 -B "$SOURCE_ROOT/scripts/finalization_evidence.py" "<task-directory>/state.md" --composite-subject <composite-id>`.
Compare its complete output to the last `verification: integration` entry in the composite notes.
When the assigned final child invokes this review from atomic close and its progress block
shows `atomic-validation: complete` while the coordinator still owns its `done` plan row,
add `--pending-reviewed-child <assigned-leaf-id>` for pre-verdict capture only. Pass the
actual triggering child from the invocation context. The other active children require
reviewed plan rows. Completion and delivery require all reviewed plan rows to be persisted.

3. Check `integration-validation` field in the composite block:
   For a complete result with missing or stale current-tree evidence, preserve the old
   record and select step 1 after the remaining Guard checks. The confirmation below
   applies to a complete result whose evidence matches the combined tree and active children.
   - If `integration-validation: complete` and the evidence matches, a matching binding reports
     integration as current: report that the combined tree and active children are current.
     Re-running the criteria needs explicit owner confirmation, and nothing is re-run without it.
   - If `integration-validation: complete` → **stop**: "Integration validation already complete. Re-running will overwrite. Confirm? (yes/no)" Wait for explicit confirmation.
   - If `integration-validation: in-progress` or `failed` → rerun the integration check against current evidence; reuse recorded decisions and existing fix siblings rather than recreating them.
   - If `integration-validation: not-started` or absent → start from step 1.

4. Verify the derived active children are individually reviewed. In this step, a child
   means a member of the derived active set.
   - For each active child: check `atomic-validation: complete` in its leaf block.
   - If any child is NOT `complete` → **stop**: "Integration validation cannot run: child T-XXb is not yet reviewed (atomic-validation: <current status>). Complete all children first."

---

## Criterion kinds

Read each integration criterion by its declared kind, defined in the coding principles under
`### Acceptance criterion kinds`. Apply these rules: pinned criteria are verified at their
stated revision and measured criteria by their cited record, and neither is re-run on the
current tree. A measured
record absent at its stated revision leaves that criterion reported unmet. Invariant
criteria are checked against the combined current tree as in step 1.

---

For `method.policy == v1` apply `contract-test-method → ## Combined guarantees`.

## Step 1 — Integration check

Update composite block in parent `state.md`: set `integration-validation: in-progress`.
Reset only a `blocker:` beginning `verification check `; keep unrelated blockers and resolve
their existing stop route. Under `/spec-run`, include this initialization and subsequent
result in the composite delta; only the orchestrator persists shared state. Initialize the
proposed review state before checks without introducing a separate dispatch checkpoint.

For `per-composite`, verify the assigned branch, active children, recorded base and combined tip before and after review.
Use full-integration scope. Union `git diff --name-only <composite base_commit>..<composite tip> -- .` with machine-selected paths and all active targets, including net reversions. Exclude only verified task metadata and never drop a product path merely because it is under `.ai/`. Stop on an incomplete machine binding.

Resolve the complete integration surface from every active child's `target_files:` and own
`working_dir:` before selecting command instances; this is ownership resolution, not inspection.
Capture the machine binding before the checks. Add `--composite-surface` to the command
above to read the binding and selected paths as JSON. The selection includes the resolved
child targets and changes since the verified recorded combined base in each owning worktree.
With no recorded base, capture the exact listed child targets from the owning worktree.
For a manual project outside Git with no repository routing, capture those targets from
the local project directory. Keep an absent listed path in the snapshot with null mode,
kind and digest so its reappearance invalidates that review.
It omits the task subtree and an unlisted task specification used for bookkeeping.
Use this same surface for the recorded or recordless review. Before accepting the verdict,
rerun the helper and require identical output for the reviewed sources.
If the scoped verification helper is unavailable, continue with native checks and retain
their actual results and a fresh snapshot of the same paths, Git modes and bytes. If the
binding reader is also unavailable, retain that evidence and report the exact missing
source, runtime or input only when publishing a result requires an independently
reproducible binding.
After the Guard and composite initialization, run the defined checks from the selected service runbooks under `contract-verification → ## Review procedure`. Run eligible checks through `run --reuse`. Otherwise use `contract-output → ## Capture` when available, or run directly. Report undefined checks as evidence gaps.
Read captured check results per `contract-output → ## Reading output` and handle their evidence and gaps per `contract-output → ## Evidence`.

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

If a required check cannot complete, set the composite
`blocker: verification check <name> could not complete — <detail>`, leave
`integration-validation: in-progress`, write no verdict and append
`verification: review <composite id> integration none — blocked` as the final entry in its
notes. Under `/spec-run`, return only these three changes in a separate delta for step 4.3's
stopped composite path with the assigned composite and exact required check instance,
current input evidence and the evidence of non-completion. Include any native launch or
outcome evidence or exact capture reference available for that attempt. **stop**: "verification check
<name> could not complete — <detail>. Rerun `/composite-validation` after resolving this check."

After checks use `prepare` and inspect the complete current integration manifest below;
never select finding-led integration scope.

1. Read composite `description.md → ## Acceptance Criteria` (these are integration-level criteria — verified AFTER children, against the combined result of all children's work).
2. Read parent `state.md → ## Solution Design → ### Invariants` and `### Off-limits`.
3. Collect all `target_files:` from every active child's leaf block in `## Subtask Progress`. Include them in the integration surface above.
4. Read the changed files.

Check each integration Acceptance Criterion with executable evidence; mark partial/unmet
ones `[INCOMPLETE]`. Verify producer/consumer outputs agree across component/repo boundaries,
shared API/schema contracts work end-to-end, and combined changes preserve Invariants /
Off-limits. Report interface mismatches, untested seams, and missing integration glue with
reproduction, affected files, and `critical` / `important` / `optional` severity.

Before writing a verdict, confirm required checks still match current inputs and publish the
record with `record --draft <path>` and the preparation options. Correct a refused draft once;
a second refusal selects full independent review retaining current check evidence. In sequential
`/spec-run`, the assigned independent reviewer may publish its own immutable record and draft,
then return the record path and digest with the composite state delta. If the caller owns
publication, return the draft and pinned identity instead; only the coordinator publishes and
applies the delta. Publication conflict preserves the latest publication and its marker.

**Verdict:**
- **DONE**: all integration AC met, no critical or important integration bugs.
- **NEEDS WORK**: has `[INCOMPLETE]` criteria, critical, or important bugs.

---

## Step 2 — Verdict and close / fix

For a completed recordless DONE or NEEDS WORK, retain the actual current check
results and a resolvable snapshot of the reviewed combined paths, modes, bytes,
digest, repositories and selected surface. Persist the `subject_digest`, sorted
`active_children`, snapshot and check evidence references in the existing composite
notes before changing membership or assignments. Revalidate the reviewed subject
and snapshot before publishing the verdict. A later stopped-composite resume
verifies this evidence against the pre-repair membership and the exact approved
fix assignment. The incomplete-check path writes no verdict evidence.

After all verdict and decision notes, append the DM-8 entry as the last entry of the composite
block's notes using the existing append convention, preserving every notes group and continuation.
Use `verification: review <composite id> integration #<seq> full-integration sha256:<file hex>`
with the record's byte digest, or `verification: review <composite id> integration none — <reason>`
for `unavailable`, `disabled`, `native-required`, `multi-repository`, `helper-error` or `blocked`.
An incomplete required check selects `blocked` ahead of helper fallback reasons. This entry and
all composite state writes are deltas under `/spec-run`; only the orchestrator applies them.

**If DONE:**

Persist the exact integrated `subject_digest` and sorted `active_children` IDs as additive
integration evidence in the existing composite `notes:` (or its shared-file delta). Bind the
immutable record path and digest to that subject or use the verified recordless snapshot
of the reviewed tree's paths, modes and bytes. The next Guard recomputes the current
subject and membership, and unverifiable
evidence blocks DONE. Preserve historical membership and earlier evidence. Write this
evidence before the final DM-8 entry; introduce no new state field or lifecycle status.
Append the exact output of `--composite-subject` as the machine binding for either review route.
It has the form
`verification: integration <composite-id> subject_digest=sha256:<hex> active_children=<sorted-comma-separated-ids>`.
Completion and delivery both recompute it against the recorded owning worktree or combined branch.

1. Update composite block in parent `state.md`:
   - Set `integration-validation: complete`.
   - Set `rollup: done` (confirming complete execution + validation).
   - Append `integration validation passed — <evidence summary>` to `notes:`; preserve the classifier rationale.
   - Set `blocker: none`.

2. Update parent `plan.md`: set composite row `Status` to `reviewed`.
   (Translation: `integration-validation: complete` → `plan.md: reviewed` — only composites follow this rule; leaf translation is unchanged.)

3. Run `/compress-state --auto` on parent `state.md`.

4. Report: "Composite T-XX integration validation passed. Status: reviewed."

**If NEEDS WORK:**

1. Update composite block in parent `state.md`:
   - Set `integration-validation: failed`.
   - In `notes:` list the specific integration Acceptance Criteria that were not met plus critical/important bug summary.
   - Set `rollup: in-progress` (composite is not done yet).
   - Keep composite row in `plan.md` at `done` while no approved fix is pending; use `in-progress` once a fix sibling exists.

2. **Present failures and record approve/defer decisions** before creating any fix work.

   a. Compile the integration failures as a numbered list, in the same shape `/validation-issues` uses:
      ```
      [N]. <what failed>
           Problem: <unmet integration criterion, interface mismatch, or seam failure>
           Solution: <what the fix must do>
           Priority: critical | important | optional
      ```
   b. **Interactive mode (default):** present the list and **wait for the user's decision** —
      which failures to fix now, which to defer.
   c. **Autonomous mode** (`/spec-run`): do not wait. Approve every
      `critical` and `important` failure, defer every `optional` one. Record the automatic split.
   d. Write the decision to the parent `state.md` before creating any directory:
      ```
      ## Integration Issues (T-XX)

      ### Approved
      <number>. <complete approved title, or write "None" for no approvals>
          Reason: <approval or resolution evidence>

      ### Deferred
      <number>. <complete deferred title, or write "None" for no deferrals>
          Reason: <deferral or withdrawal evidence>
      ```
      Preserve each complete numbered title in classification. Write explanations and
      resolution evidence on the separate indented `Reason:` line.
      Deferring every failure is a valid outcome: record it, leave
      `integration-validation: failed`, create no sibling, and report that the composite stays
      unreviewed pending a decision.

3. **D8 — Create a fix sibling:** for each item under `### Approved` in step 2d, determine the next available sibling letter after the highest existing child letter. In orchestrated mode this whole step is returned as a delta, not performed — see the clause above; the orchestrator creates the directory and writes the rows:
   - Existing children T-04a, T-04b, T-04c → next letter is `d`.
   - Create directory `T-04d-fix-<slug>/` with a `description.md` following the standard six-section template (Goal, Context, Scope, Steps, Acceptance Criteria, Test Plan). The fix targets the integration failure. Its `## Test Plan` scenarios are derived from the integration failure itself — the test that reproduces the failure is the RED test `/atomic-execution-tests` will write.
   - For new-contract plans include `- Integration fix for: <composite ID>` in
     the sibling Context for direct creation and the returned delta under
     `contract-decomposition-topology → ## Sequential plan order`.
   - Reuse an existing sibling already assigned to this approved issue on resume.
   - Add T-04d to the composite's `children:` list in the composite block and description;
     preserve matching lists as the source of membership.
   - Add T-04d to `plan.md → ## Subtasks` table with `Type: leaf` and `Status: not-started`.
   - If `## Fix-Tasks` already exists, append each new sibling once to `Created:` and update `fixes-count:`; preserve existing entries/classification.
   - Add a canonical leaf block with `atomic-tests: not-started`, empty `target_files:` / `notes:`, and `blocker: none` in `state.md → ## Subtask Progress`.
     Initialize `last_action: not-started` in the same write.
   - **Revert the composite's `integration-validation` field to `not-started`** in the composite block (the composite is not reviewed until the fix closes and integration validation re-runs).
   - Update `plan.md` composite row `Status` back to `in-progress`.

4. Report failures, approved/deferred counts, and actual sibling paths (or "none").
   State who made the decision and whether writes were applied or returned as deltas.
   In an active execution loop, return new sibling work to the caller; standalone, display
   `/atomic-execution <fix-description>` followed by the integration recheck.
   Do not claim a sibling was created when all failures were deferred.

**Stop. Do not auto-advance.** Return to an active caller as a progress marker; the caller
may schedule approved siblings within its current phase.
