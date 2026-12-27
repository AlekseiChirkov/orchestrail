---
description: Atomic Validation Step 1 — Final check against DoD, find bugs, determine verdict
phase: atomic-validation
step: 1
reads:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "<task-dir>/state.md"
called_by:
  - "atomic-validation"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-repair.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-task-description.md
    - path: rules/contract-workflow-context.md
    - path: rules/contract-reports.md
      sections: ["## Check report", "## Consuming reports"]
    - path: rules/contract-output.md
      sections: ["## Capture", "## Reading output", "## Evidence"]
    - path: rules/bootstrap-atomic-validation.md
    - path: rules/contract-tdd.md
    - path: rules/contract-tdd-tests.md
    - path: rules/contract-tdd-green.md
    - path: rules/contract-tdd-lifecycle.md
    - path: rules/contract-verification.md
  conditional:
    - condition_id: completed_characterization
      condition: "leaf.atomic-tests == green"
      path: rules/contract-tdd-characterization.md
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

Invocation: `/atomic-validation-check <path-to-atomic-description>`
Called by: `/atomic-validation` as Step 1.

Atomic task directory = parent directory of the provided `description.md`.
Parent task directory = one level above.

---

For the active tracked repair handoff the Orchestrator enforces this guard first. Verify its durable check initialization before checks and skip duplicate initialization. Publish immutable evidence as usual. Return the exact notes, status and verdict delta for the initial check and each admitted recheck to the Orchestrator without writing tracked state. On NEEDS WORK prepare the draft against that projected verdict. Both initial checks and rechecks override the ordinary batch instruction and return after check. For initial DONE wait for the Orchestrator to apply check-result and retire the initial dispatch before ordinary proposal and close. Do not open an episode for DONE.

On this tracked route return only the exact DM-8 marker in the notes delta. This overrides the verdict notes and bootstrap writes below. Retain finding summaries in the immutable review when published and always in the report. Send `context-receipt:` and expansion evidence separately to the Orchestrator for private storage. Standalone behavior is unchanged.

## Guard

1. Read parent `state.md`. Locate the `## Subtask Progress` block for this T-XX.
2. If block has `atomic-validation: complete` → **stop**: "Atomic validation already complete. Re-running will overwrite the parent block. Confirm to proceed? (yes/no)" Wait for explicit confirmation.
3. If `atomic-execution` is not `complete` in the block → **stop**: "Atomic execution must be completed first. Run /atomic-execution <path>."
4. Otherwise → continue.

---

## Context Bootstrap

Apply `contract-verification → ## Review procedure` at level `leaf`: use `prepare --level leaf
--scope-key <T-XX> --description <absolute description> --task <absolute parent task> --work <WORK_DIR>`,
`--base <base_commit>` when recorded, `--listed` for every resolved `target_files:` entry,
and `--task-contract-hash` / `--packet-digest` when a context packet was used. Use the same
options for `record --draft <path>`; `run --check <name> --reuse` uses the same task and work
paths. Resolve paths before invocation; use only the local runbook when eligible.


Load the `bootstrap-atomic-validation` rule (`## Context Bootstrap`) before reading implementation files or
writing project files; run the full bootstrap when invoked standalone. The rule owns
the load order, umbrella precedence, conditional sources, and reporting.

Resolve the description and parent task paths before changing directories. Resolve
`working_dir:` from `description.md → ## Context` relative to the atomic task directory;
if absent, use the invocation directory. Set `WORK_DIR` to that absolute directory
and `AI_DIR = WORK_DIR/.ai`. The umbrella is `WORK_DIR/../.ai`.
Keep task-artifact paths absolute; run code reads, writes, and commands in `WORK_DIR`.
For an umbrella runbook, use the umbrella root (`bootstrap-atomic-execution → ## Context Bootstrap`).

---

## Instructions

After the Guard, including a confirmed rerun, enter `atomic-validation: in-progress`.
Before launching any check rerun, persist `atomic-validation: in-progress`,
`last_action: verification check pending` and the reset of only a `blocker:` beginning
`verification check ` in one state update. Preserve unrelated blockers and resolve them
through their existing stop route. Only a fresh result replaces the pending marker.


1. Read `T-XX/description.md` — extract `## Goal`, `## Acceptance Criteria`.
2. Read parent `state.md` — extract `## Solution Design → Decision`, `### Off-limits`, `### Invariants`.
3. Read parent `state.md → ## Subtask Progress` block for this T-XX — extract `last_action`, `notes` for context on what was implemented.
4. Resolve ownership and the cumulative `target_files:` from parent `state.md → ## Subtask Progress → T-XX`.
   Form `--listed` from those paths; do not pre-read the complete surface before scope selection.
   If missing/empty, recover only from a recorded task-specific baseline or reviewed
   commit set, including staged/unstaged changes belonging to this subtask. Never assume
   the latest commit belongs to it. Persist the recovered cumulative list with its source.
   Without reliable ownership evidence → **stop**: "Identify this subtask's changed files before validation."

5. Run the applicable `test:`, `lint:` and `typecheck:` checks from the resolved runbook using its established working directory.
   Run eligible checks through the scoped-verification helper's `run --reuse`. Otherwise run through `contract-output → ## Capture` when available, or run directly. Read and cite complete output under `contract-output → ## Reading output` and `contract-output → ## Evidence`, or cite the receipt's direct streams. Report undefined checks as evidence gaps and classify defined checks under `contract-verification → ## Review procedure`.
   Read captured check results per `contract-output → ## Reading output` and handle their evidence and gaps per `contract-output → ## Evidence`.

When scoped verification falls back, follow the full review and check classification in `contract-verification → ## Review procedure` and append the verification entry for the observed outcome.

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

If a required check cannot complete, set the leaf's
`blocker: verification check <name> could not complete — <detail>`, keep
`atomic-validation: in-progress`, write no verdict, append `none — blocked` using the entry
below, and **stop**: "verification check <name> could not complete — <detail>. Rerun
`/atomic-validation-check` after resolving this check."

After runbook checks, complete the independent GREEN execution below before invoking
`prepare` or judging semantic criteria. The frozen-set audit remains a separate obligation.

**Check completeness:**

Read `atomic-tests:` from the leaf block.

- `green` → run the `test:` command over this subtask's tests through
  `contract-output → ## Capture` and confirm they still pass.

Apply the same check completion and mutation gates to that independent execution. A blocker
stops before preparation or criterion judgment; do not reuse a semantic result from older inputs.
After required checks, use `prepare` to select scope before semantic inspection. In full
review read every manifest path. In finding-led review inspect every fix-diff path in full,
required evidence paths and additional context; carry only eligible obligations and answer
every open finding. Widen for an interface, shared invariant or unknown impact. Full fallback
performs the complete existing inspection. Never weaken the separate TDD audit below.

- Each Acceptance Criterion from `T-XX/description.md`: met / not met / partial. Mark `[INCOMPLETE]` if not fully met.

**TDD check** (load the `contract-tdd` rule for the contract being enforced):

For `green`, retain the observed independent execution above and perform the separate audit.
  Then audit the test set itself:
  1. **AC coverage** — every Acceptance Criterion maps to at least one test. An uncovered
     criterion is an `important` finding, even when the criterion is met by inspection.
     This test-mapping requirement does not apply to justified `n-a` or legacy exemptions.
  2. **No weakening** — compare the test set against the `tdd: red digest` line in `notes:`
     (written by `/atomic-execution-tests`; if it is absent, record an `important` finding; the integrity audit is incomplete). A missing
     test, a reduced test count with no additions, an introduced `skip`/`xfail`, or a
     vacuous assertion is a **`critical`** finding. Every test amendment must have its
     `tdd: test amended — …` line in `notes:` with a reason that blames the test, not the
     implementation.
  3. **Quality** — tests conform to `testing-standards`: AAA structure, behaviour not
     implementation, InMemory over `Mock()` for repositories, no `assert True` as the sole
     assertion, no order dependence. Violations are `important` findings.
  4. **Characterization history** — if `notes:` contains `tdd: characterize`, audit the
     preserved behaviour after the recorded `pinned` → `green` transition. Use
     `tdd: red digest` for frozen test identities and `tdd: characterize` for that behaviour.
     An amended pinned test must carry its `tdd: test amended` record and the accepted behaviour change.
     Apply `contract-tdd-characterization → ## Characterization mode — behaviour-preserving work → ### During the change`.
     An amended pinned test with no recorded behaviour change is a **`critical`** finding:
     it means a refactor changed behaviour and the test was edited to hide it.

- `pinned` reaching validation is itself a finding: characterization tests pin behaviour
  *before* a change and become `green` when `/atomic-execution-implement` completes it. A subtask that
  arrives here still `pinned` means the change was never finished or the status was never
  updated — an `important` finding. Run the characterization-history audit above regardless,
  including its frozen-identity, preserved-behaviour and amendment checks.
- `n-a` → verify the justification line in `notes:` names which of unit/integration/contract/
  smoke was considered and why each is inapplicable. An unjustified or hand-waving `n-a`
  ("hard to test", "small change", "will add later", "existing tests cover it") is an
  **`important`** finding — record it and treat the subtask as untested.
- `red`, `not-started`, or `failed` while `atomic-execution: complete` → **`critical`** finding: the
  implementation was closed without reaching GREEN.
- Field absent → pre-TDD task. Note it, do not raise a finding.

**Find bugs** in changed files:
- **Edge cases**: null values, empty collections, repeated calls.
- **Error handling**: all error paths explicitly handled, no silent swallowing.
- **Interface contracts**: public interfaces in changed files respected.
- **Approach consistency**: implementation matches parent `## Solution Design → Decision`.
- **Invariants**: none violated.

For each bug: file, description, reproducible scenario, severity (`critical` / `important` / `optional`).

Before writing the verdict, revalidate current check inputs and publish the record through
`record --draft <path>` with the preparation options. Save the reviewed draft under
`<task>/verification/drafts/`. Correct or widen a refusal once, then use full independent
review on a second refusal, retaining current check evidence. When the caller owns
publication, return the draft, pinned identity and state delta; wait for publication before
accepting a verdict. In sequential orchestration the assigned reviewer publishes its own
immutable record and returns its path and digest with the delta.

**Verdict:**
- **DONE**: all criteria met, no `critical` or `important` bugs.
- **NEEDS WORK**: has `[INCOMPLETE]`, `critical`, or `important` bugs.

Record the verdict in the parent `state.md → ## Subtask Progress` block for this T-XX:

- On **DONE**: do NOT mark `atomic-validation: complete` yet (that happens in `/atomic-validation-close`). Update `last_action: pav-check DONE` and preserve `notes`.
- On **NEEDS WORK**: set `atomic-validation: failed` and `last_action: verification check NEEDS WORK`, and append to `notes:` the specific Acceptance Criteria that were not met, plus `critical` / `important` bug summary. Do NOT create fix-tasks automatically — surface findings to the user first.

For either verdict, append the DM-8 entry as the last entry of this leaf's notes after all
verdict notes. Preserve every existing notes field group and continuation; append the entry
to the last line of the last group, preceded by `; ` only when that line has a value, under
`contract-context → ## Receipts and expansion`.
Use scope key T-XX and step `check`.

The DM-8 entry is `verification: review <scope key> <step> #<seq> <scope> sha256:<file hex>`
after publication, using the SHA-256 of the record's bytes, or
`verification: review <scope key> <step> none — <reason>` without publication.
Reasons: `unavailable` for unset home, unreadable helper, failed version, unavailable runtime
or no repository; `disabled` for the off switch; `native-required` for authorization or native
controls; `multi-repository` for different worktrees, command directories or an umbrella
runbook; `helper-error` for other helper failures or exhausted record attempts; `blocked`
for an incomplete required check, ahead of any fallback reason. A record conflict preserves
the winning record and marker; reread latest state before resuming.

For either verdict, render the report below before returning or stopping.

Under `/spec-run` with an active repair policy (the spawn instruction says so), after the NEEDS WORK writes and before stopping, write the repair classification draft per `contract-repair → ## Classification`.

**If NEEDS WORK** → present the list of unmet criteria and bugs to the user. **Stop.** Do not proceed to Step 2.

Report: "Step 1 (Final Check) complete. Verdict: DONE / NEEDS WORK."
Render `contract-reports → ## Check report` and apply
`contract-reports → ## Consuming reports`.
Fill `Scope: <scope> (minimum <minimum_scope>; <reasons>)` from the preparation and record;
`Verified obligations` lists ids with state `verified` or `carried`; `Unverified obligations`
lists `unverified` or `failed`. The `Evidence` line cites the record as
`EVIDENCE task:verification/reviews/<scope key>/<seq>.json | file | sha256:<file hex> | format:text@1`.
Without a record, report observed full scope and the fallback reason with direct evidence.
A passing result is a progress marker; return to the caller.
