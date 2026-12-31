---
description: Orchestrator — carry one spec from Discovery to review-ready pull requests, one stacked branch per subtask, using context-bounded sub-agents
phase: orchestrated
step: "-"
reads:
  - "<spec>"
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
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
  - "run-log"
called_by:
  - "deliver-spec"
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-dry-run.md
      sections: ["## Dry-run contract"]
    - path: rules/contract-parallel.md
    - path: rules/contract-delivery-recovery.md
      sections: ["## Workspace ownership"]
    - path: rules/contract-repair.md
    - path: rules/contract-repair-loop.md
    - path: rules/contract-repair-attempt.md
    - path: rules/contract-repair-classification.md
    - path: rules/contract-repair-ledger.md
    - path: rules/contract-repair-stop-classes.md
    - path: rules/contract-delivery.md
    - path: rules/contract-checkpoints.md
    - path: rules/contract-checkpoint-stops.md
    - path: rules/contract-checkpoint-manual.md
    - path: rules/contract-delta-operations.md
    - path: rules/contract-delta-policy.md
    - path: rules/contract-project-files.md
    - path: rules/contract-flow-tiers.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-git-branches.md
    - path: rules/contract-git-commits.md
    - path: rules/contract-git-enforcement.md
    - path: rules/contract-git-publication.md
    - path: rules/contract-git-repositories.md
    - path: rules/contract-hook-evidence.md
    - path: rules/contract-hook-ownership.md
    - path: rules/contract-model-selection.md
    - path: rules/contract-phases.md
    - path: rules/contract-run-log-intervals.md
    - path: rules/contract-run-log-routing.md
    - path: rules/contract-run-log-values.md
    - path: rules/contract-run-log.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-task-description.md
    - path: rules/contract-workflow-context.md
    - path: rules/procedure-run-log.md
    - path: rules/procedure-runtime-qualification.md
    - path: rules/contract-reports.md
      sections: ["## Consuming reports"]
    - path: rules/contract-git-flow.md
    - path: rules/contract-orchestration.md
    - path: rules/contract-tdd-tests.md
    - path: rules/contract-tdd-green.md
    - path: rules/contract-tdd-lifecycle.md
    - path: rules/contract-orchestration-roles.md
    - path: rules/contract-orchestration-state.md
    - path: rules/protocol-orchestration-escalation.md
  conditional:
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/spec-run <path-to-spec> [--repo <directory>=<base-branch> ...] [--allow-pr] [--dry-run] [--repair-policy bounded-local] [--sequential] [--max-workers N]`

Parse local arguments first. For `--dry-run` go directly to Dry-run. Otherwise skip it.

## Dry-run

Apply `contract-dry-run → ## Dry-run contract`. Report unavailable inputs
and changes observed while reading under `Uncertain`. Follow these decisions in order.

1. `Local preflight` — Use read-only `git status` and local repository facts. Preview takes precedence over `--allow-pr` in both modes. Put authentication and publication prerequisites under Uncertain.
2. `Current plan` — Read existing task and plan files. Start no Discovery, ask no batch question and create no checkpoint.
3. `Proposed stack` — Show one stack per repository. In multi-repository mode use read-only `repo-set.py` operations `mode`, `preflight`, and, with a plan, `route` and `reconcile`. Always omit `--allow-pr` from `repo-set.py preflight`.

**Stop after the dry-run report.**

## Ordinary execution


- `--repair-policy bounded-local` opts into sequential repair for this run. With concurrent scheduling retain the scheduler NEEDS WORK stop with no repair classification or episode.

You are the **Orchestrator**. Load `contract-orchestration` and `contract-git-flow` before Step 0.
They own roles, shared-file discipline, escalation and git rails.

Use `contract-phases → ## Capabilities` for the declared mechanisms and their fallback paths.

- `--allow-pr` authorizes pushes and draft PRs; without it run no push or `gh` command.
- `--dry-run` reports preflight, existing plan and proposed stack without project writes,
  branches, commits, PRs or Discovery. Best-effort telemetry is its only write exception.
  In multi-repository mode `--dry-run` runs only the read-only helper commands (`mode`,
  `preflight`, and `route` and `reconcile` when a plan exists) and prints one proposed stack
  per repository.
  For `--dry-run`, run no controller helper subcommand and save no checkpoint journal record.
- `--repo <directory>=<base-branch>` (repeatable) declares one participating repository of a
  multi-repository project. Without it the run is single-repository and every rule below
  applies as written. See `## Repository mode`.

## Guard

Before writes apply `contract-parallel → ## Entry gate` to scheduling options.
At task resolution check `contract-parallel → ## Release and resume` before
any legacy reconciliation or progress mutation.

Also accept `--in-place`. Follow the phase-control writer lease, including `--provision` after preflight for standalone writes. A dry run performs no allocation or setup.

Before any write reject an unknown repair policy value with `repair-policy-unknown` from `contract-repair-stop-classes → ## Stop classes`.

For a verified delivery parent, apply `contract-delivery → ## Child handoffs`
to the single-repository base, reviewed-draft allowance and delegated decisions.
The parent performs integration after this child returns verified ready PRs.
No standalone flag establishes delivery authority.

Read the capability records from the always-on instructions. Check `sub-agents`,
`agent-messaging`, then `git`, in that order. For each, require `state: yes` and
the matching session tool with permission to use it. Run this check before
repository mode, Step 0, and any write, branch, commit, spawn or run-log record.
For the first unavailable key, report its exact declaration, using `absent` when
the record is missing. Report the session tool as `available` if present and permitted,
`unavailable` if absent, or `unpermitted` if present without established permission.
Only with `runtime-requalification: supported` in the deployed declaration,
apply `procedure-runtime-qualification` here before project side effects.
Allow only its probe writes and worker during this check. Otherwise skip
the helper. A scoped mismatch without applicable evidence fails the guard.
Keep its declaration verbatim and explain the scope mismatch in the recovery guidance.
**stop**: "spec-run requires capability <key> (declared: <yes|no|unknown|absent>; session tool: <available|unavailable|unpermitted>). <next-step>"
For `<next-step>`, explain how to restore the failed capability. For a standalone
invocation, offer phase guidance only if its prerequisites can be verified read-only.
Apply Discovery Step 0's spec, phase and task resolution rules. Check the resolved spec
and any matching task for a delivery binding or unresolved orchestrated checkpoint.
For a valid new spec without pending ownership, give `/discovery <spec-path>` with
`--phase N` when applicable. For an existing task, require valid ordered phase markers
and no pending class-B questions before advising any phase. For completed Discovery
in a quick task, use `spec-run → ## Standalone quick recovery`. Otherwise report the
first incomplete phase with the actual resolved path only if its own Guard is met.
If ownership or prerequisites cannot be established, report that blocker and the
capability restoration step. Execute no suggested phase. Verified delivery children
retain the bound checkpoint and report the failure to their parent.
Unavailable `worktrees` or `concurrent-sub-agents` do not stop the sequential run.

Require an existing spec, supported worker messaging, and passing git preflight. Read
state before mutation. Resume completed checkpoints rather than recreating their branches
or commits. Existing class-B questions must be answered before execution; an overwrite
still needs explicit authorization. A completed run with no remaining PR promotion stops.

## Repository mode

After the Guard succeeds, classify the **project root** `ROOT`, the directory holding
`.ai/specs/<spec>`. When no `--repo` flag was given and `git -C "$ROOT" rev-parse
--is-inside-work-tree` prints `true`, the run is **single-repository**: `WORK_DIR = ROOT`,
everything below applies unchanged, and `repo-set.py` is never used. Otherwise classify with
`repo-set.py mode`, a read-only helper resolved from the configured or independently
verified source root, never from CWD or an installed skill's location:

```bash
REPO_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/repo-set.py}"
python3 -I "$REPO_HELPER" mode --root "$ROOT" [--repo <directory>=<base-branch> ...]
```

- `single-repository` with `root-is-repository` — `--repo` was given for a root inside a
  git work tree → **stop**: rerun without `--repo`.
- In multi-repository mode, run no availability probe and no helper subcommand for
  `controller-step.py`; use `contract-checkpoint-manual → ## Manual route` throughout.
- `multi-repository` — `ROOT` is not a git repository and the repository set comes from
  `--repo` or, on resume, from task `state.md → ## Repositories`
  (`contract-git-repositories → ## Multi-repository runs`). Each leaf's `WORK_DIR` is its own repository;
  shared files (`.ai/`, the spec, task state) stay in `ROOT` outside every repository and are
  never staged. Run every git command of a leaf inside its repository with a literal path
  (`git -C <ROOT>/<repository> …`). Never initialize a repository in `ROOT` or move files.
- `repositories-required` without `--repo`: resolve the task read-only (Step 0 item 2) and
  rerun `mode` with its `state.md`, so a resumed run reuses the recorded set.
- A failed `mode` result after that (`repositories-required`, `root-is-repository`,
  `repository-set-mismatch`) or a missing helper, Python 3.9+ or JSON result in a project
  whose root is not a git repository → **stop**: report the result and its `candidates`, and
  the invocation to use.

Every `preflight`, `route` and `reconcile` call below takes `--root "$ROOT"`, the same
`--repo` flags when given, and `--state <task state.md>` once it exists. Exit 1 means stop
before mutation; report each failure as repository, check and reason.

---

## Run Logging

This pipeline writes a run log. Follow the **`contract-run-log`** rule in full — it defines the
store, the field vocabulary, and the rule that logging never blocks a run.

After Step 0 resolves the task and resume point, open the run with `scripts/log-step.sh run-start` through the configured helper:

```bash
LOG_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/log-step.sh}"
RUN_ID=""
if [ -x "$LOG_HELPER" ]; then
  RUN_ID=$("$LOG_HELPER" run-start --pipeline spec-run \
  --project "$WORK_DIR" --task <task-directory> --spec <spec-path> \
  --flags "<--allow-pr / --dry-run as passed>") || RUN_ID=""
fi
```

The Orchestrator owns prompt log calls and adapter dispatch/status/fallback calls.
Native hooks deliver their own correlated writes; a sub-agent never calls
`scripts/log-step.sh` and returns its report marker. Follow `contract-run-log-routing → ## Workflow coverage and routing`
for every boundary, including uncertain resumes and unavailable status.

Log each executed numbered step once, plus one synthetic aggregate per subtask
(`--step subtask --subtask T-XX --tests <atomic-tests> --gate <verdict> --note approximate`).
This aggregate is distinct from the named RED row in Step 4.2. Ordinary prompt steps use
`--note approximate`. Log an actual batch stop as
`--step batch-gate --stops 1 --questions N --note approximate`; do not count an empty gate as a stop.
Dry-run logs only `run-start`, `--step dry-run --outcome skipped --note approximate`,
and `run-end --outcome completed`. Close other runs as `completed`, `stopped` or `failed`.
Missing helpers or log failures never block work; mention unavailable logging once.
In multi-repository mode pass `--project "$ROOT"`.

---

## Replay verification

On Step 0 resume after completed composite replay, handle this checkpoint before
Step 7 and ordinary child reconciliation. Require the usual clean tracked checkout.
Inspect the verified restack journal and pending deltas or the completed local
`restack_delivery:` marker. Treat old attempts as historical. Never retry cleanup.
Obtain explicit owner confirmation for this exact generation before reopening review.
If declined or unavailable, **stop**, report pending verification and leave all refs
and PRs unchanged. Do not rewrite completed phase records, dispatch children or create fixes.

Pin the pending suffix from the target SHA through each previous replayed tip.
Request independent `/composite-validation` replay review for each composite, then
fresh task contract, code review and final verification at the pinned stack tip.
Require all criteria and commands to pass and no critical or important findings.
On failure or movement **stop**, report the evidence and keep the old remote generation.
Store the separate Step 7 `replay_verification` object outside delivery commits with
canonical `task_path`, ordered `stack` of `{branch, base_commit, tip}`, ordered
`composites` of `{branch, restack_delivery, integration_binding, verdict, verification}`
and `task`. Key each review by task, branch and exact three-SHA marker. Require
`passed` verdicts. Use the full Final Verification verification-record format
for each verification and task, including command results and exact source tips.
Copy `publication_authorized` only from a live verified lease journal, otherwise false.
Retain the matching binding in that journal. Verify against pending state before
applying it and again before clearing the journal.

Local-only review ends with the local integration report. On promotion or publication
from that receipt **stop** with `replay-publication-not-authorized`. Otherwise direct
publication to the verified `/restack --allow-pr` continuation. Never force-push in
Step 7. After publication use pre-review with the original task review and fresh receipt,
skip the verified merged prefix and promote only returned OPEN candidates.

For `method.policy == v1` apply `contract-test-method → ## Dispatch`.

## Step 0 — Preflight and resume

Repair policy: resolve per `contract-repair → ## Repair loop` step 0; on resume scan task-wide repair checkpoints before choosing any leaf, then reconcile the pending leaf under the recovery fence after existing preflight and owner gates.

For `per-composite`, establish the canonical task path independently and apply Step 4's
journal checks before any mutation. Route completed replay awaiting verification to
replay verification first. Report unfinished Git operations before tracked dirt. On
dirty tracked paths report the paths, checkout and last durable stage or intent, then
stop without writes. The owner restores the proven checkpoint or attests the exact
metadata commit and paths. Review unrelated dirt separately. Dry-run only reports.
When Execution is unfinished and a composite records a branch without its journal,
**stop**: "Composite journal missing for <task>; inspect the composite branches before resuming."
Without a journal and with no composite started, or after Execution is complete, continue and delete no branch.

For a verified delivery child, apply reviewed-draft admission and check the
permitted GitHub route under `contract-git-branches` before evaluating item 1.
Retain the clean-index requirement and refuse unrelated changes. Reconcile
only the exact owned checkpoint when resuming.

On both checkpoint routes for `per-composite`, inspect journal facts read-only, verify pending receipts or private equivalents and exact postimages before acting on journal recovery. Conflicts stop. Require clean tracked paths even when interrupted during a record write. The legacy stopped-composite exceptions below concern combined child and composite reports only.

Optional read-only checks in `scripts/composite_review.py` supplement these steps. Use `preflight(repo, task, journal)` for branch, checkpoint and dirty paths, and `project_records(state, key, pending)` to preview commit rows. For `review_paths(repo, task, base, tip, targets, selected, metadata)` supply exact verified metadata paths. Compare against the full integration surface. Use `resume_boundary(repo, route, subject, record, cleared=...)` only after independently verifying the route, assignment and evidence in Step 4.3. Compare current subject to the authenticated summary (route manual/helper, subject, status closed/stopped/completed and repository-relative SHA-256 postimages). Use verified clearance only. A closed result permits integration only if journal reconciliation still requires it. A completed result reuses its verdict. If unavailable perform these comparisons directly. Never bypass a mismatch.

On a non-dry-run manual stopped composite resume, defer only the tracked clean
check while resolving the existing task and assigned branch without writes. This
is the manual exception to the immediate clean decision below. A verified
recovery artifact is required. Reject staged or conflicted entries and all
unrelated changes. Stop on every other failed preflight check before mutation.

For a single-repository, non-dry run with the controller switch unset, empty or `on`,
collect all item 1 preflight results but defer only the tracked-clean decision until
route selection after item 2. Every other failed preflight still stops immediately.
On the actual helper route, reconcile before deciding tracked cleanliness; on the manual
route apply the held clean-tree decision immediately. Multi-repository and dry-run
preflight keep their existing order and stop behavior. No deferred decision authorizes
unrelated changes: only tracked paths fully attributed to a recoverable checkpoint may
proceed through its reconciliation action; report and stop on all other tracked dirt.

For existing tasks verify Step 3 membership and model before any Git or journal mutation. In dry-run report the selection without writing it.

1. Resolve the project `WORK_DIR` and run `contract-git-branches → ## Preflight (mandatory, before any branch is created)`. Report any failure
   and **stop**. Dry-run performs read-only checks and reads an existing plan if available;
   otherwise report "unknown until Discovery" and stop after closing telemetry.
   In multi-repository mode run `repo-set.py preflight` after item 2 instead, with
   `--allow-pr` when given; it applies the same checks to every participating repository
   and lists undeclared nested repositories as ignored.
   In the verified delivery child, exclude the reviewed spec from each test-only RED commit.
2. Run `discovery` Step 0 in full for resolution only, adopting its working directory, task path,
   multi-phase selection and collision guards. Resolution itself writes nothing; let
   Discovery initialize a fresh task once.

For existing quick state on a non-dry run, apply `spec-run → ## Standalone quick recovery`
after applicable repository preflight and before checkpoint recovery actions and run
logging. Pass the held tracked-clean result from item 1 when present. Continue
preflight below only for an unfinished Discovery checkpoint.

Recognize a verified stopped composite attempt before ordinary helper recovery.
Inspect its bound private evidence read-only even when the checkpoint helper is
available. Use the manual stopped path for that boundary without a receipt and
leave the existing helper journal intact. After recovery, skip generic actions for
that exact stopped attempt only when the retained evidence and current stable
checkpoint prove resolution. Keep all other helper actions and preflight decisions.

Checkpoint route: in a single-repository run, after Step 0 item 2, probe `$ORCHESTRAIL_HOME/scripts/controller-step.py version` once; use `contract-checkpoints → ## Helper route` only on exit 0 and only while `ORCHESTRAIL_CONTROLLER_STEP` is unset, empty or `on`; otherwise, in multi-repository mode and after any later exit 3, use `contract-checkpoint-manual → ## Manual route`.
Checkpoint resume: on the helper route, run `controller-step.py reconcile` before item 3's clean-tree decision, name its next actions in any stop, and otherwise follow them before any other mutation.

For the eligible single-repository, non-dry run, resolve
`CONTROLLER_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/controller-step.py}"`;
when nonempty, run `python3 -I "$CONTROLLER_HELPER" version` once. Empty or unavailable
means manual. A nonempty switch other than `on` means manual without invocation.
On the helper route with existing task state, run `reconcile --work "$WORK_DIR" --task <task-directory>`
before item 3's clean-tree decision. Read its result without journal writes; report each
stop with its next actions. Follow recoverable actions before any other mutation,
retaining existing branch/commit reconciliation and the unrelated-dirt stop above.
An absent journal uses existing reconciliation. Route changes follow
`contract-checkpoint-stops → ## Stop classes`; report a run fallback once.

3. If resolution found a new task without state, start at Step 1. Otherwise read
   `state.md` and reconcile recorded branches and commit tips. A missing branch or
   unexpected tip requires explicit reconciliation; never infer that missing means merged.
   In multi-repository mode `repo-set.py reconcile` compares every recorded checkpoint
   with its own repository; any failure stops with its repository, leaf and reason.
   After any authorized helper reconciliation, apply the remaining preflight results.
   Apply the clean-tree check on resume after any verified delivery draft admission or
   accepted checkpoint reconciliation. Other uncommitted tracked work, including
   tracked task bookkeeping, stops before mutation: report exact paths and the pending
   checkpoint. Never stash or commit it merely to clear this gate.

   For the verified stopped-composite checkpoint only, reconstruct the exact
   expected bytes and modes from the pinned baseline, allowed leaf progress,
   three blocker changes, and any separately verified composite refresh and
   child plan transition. Include a recorded draft URL only after authoritative
   verification against the exact authorized publication head and repository.
   Compare the entire tracked diff and approved sibling
   artifacts to that reconstruction at the recorded branch and source tip. Keep
   only those proven effects for step 4.3. After completing that checkpoint on
   the same branch, verify the full staged diff using literal paths and record an
   ordinary metadata commit when the task files are tracked. Reapply the
   clean-tree check before publishing or advancing. If the commit already
   exists, verify its recorded parent and exact metadata delta and skip the write.
   Reconcile post-publication URL bookkeeping against the already hosted head,
   preserving the original pre-publication commit as the publication identity.

4. Resolve pending `## Open Questions (batch)` before resuming any execution. Preserve
   answered assumptions, and reconsider unstarted design/decomposition if answers change
   them. Conflicts with already built work stop for a recorded decision.
5. Resume the earliest unfinished checkpoint:
   - Discovery incomplete: Step 1.
   - Discovery complete, model/stack setup missing: Steps 2–3.

   - Verified unfinished stopped composite: use the stopped composite resume in
     step 4.3 first, including a reviewed child with any remaining local
     bookkeeping or an authorized draft still pending.

   - In `per-composite`, reconcile the earliest unfinished permanent unit in Step 4.
     Before unreviewed leaves or execution finalization, resume pending child integration,
     independent composite review and authorized publication in stack order,
     even if every leaf is reviewed. Check journal actions, accepted attempts, review
     assignment and verdict, tracked record writes and draft evidence in that order.
     Resume only missing work. An approved sibling returns to the child loop.
   - Unreviewed leaves: Step 4 at the first one, at its existing atomic/git checkpoint.
     In multi-repository mode that is `repo-set.py route`'s `next` leaf, the earliest
     unfinished leaf of the shared order, in whichever repository it belongs to.
   - Leaves reviewed, execution finalization missing: `/execution-finalize` before Step 5.
   - Execution complete, Validation incomplete: Step 5, including its pending fixes.
   - Validation complete: Step 7 if authorized PR promotion is outstanding; otherwise report.
6. Report the resume point and flags. Restore the Arbiter from current artifacts on a new
   session; do not assume a previous worker or its in-memory dispatch envelope survived.

### Verified recovery

Use `$ORCHESTRAIL_HOME/scripts/recovery.py` only while `ORCHESTRAIL_VERIFIED_RECOVERY` is exactly `on`, in a single-repository, non-dry run. With every other value, also unset, empty, `off` or unknown, never invoke it and follow the other steps of this workflow unchanged. `contract-checkpoint-manual → ## External effects` holds with every value.

While the value is `on`, follow `$ORCHESTRAIL_HOME/docs/VERIFIED-RECOVERY.md` with one pin file for the whole run:

- Entry: run `pin` before the first worker, check or provider request. A repeat returns the saved pin.
- Worker creation: run `prepare` directly before every spawn, also of a replacement. Spawn only when `decision.submission_allowed` is true. Run `settle` after the effect of the worker is verified.
- Check: where a step calls `scoped-verification.py run`, run `check` with the reference of the review. A verdict may use only a result with `evidence: current` and without a `blocker`. Exit 0 means usable evidence, not a passed check. Read `command_status`: a nonzero `code` is a finding, and `signal`, `start-error`, `aborted` or `null` is no result. A reused check never replaces the independent review: start it as Step 4.4 requires.
- Resume: run `resume` after checkpoint reconciliation and before any mutation. Report every hold and follow its next actions. Its output is never a grant.
- Provider requests: send them only through the delivery controller with the recovery part.

Exit 1 stops the action. Exit 2 is a mistake in the call: start nothing and correct the call. Exit 3, any other unlisted exit code and output that is not one JSON object give no decision. Then apply `contract-checkpoint-manual → ## External effects`.

---

At every leaf stop and close also emit `leaf-quality` per `procedure-run-log`.
Keep synthetic measurements separate from work steps even with hooks.
For v1 require the policy recheck and assigned reviewers on every dispatch
and resume. After independent DONE gate every closure delta on acceptance.

## Step 1 — Discovery, with the batch gate

Pass the resolved `--phase N` for multi-phase specs so the child keeps the selected
phase. Run `/discovery` in autonomous **orchestrated** mode, allowing normal initialization
for a fresh task and resuming existing Discovery artifacts otherwise. It owns child sequencing and quick/full routing; never pass `--step-by-step`.
For a verified delivery child pass its binding to Discovery. Route scoped batch
questions to the parent for a recorded decision before affected work starts.
In multi-repository mode supply the repository set; Discovery records it in
`state.md → ## Repositories` and routes every leaf to one repository. Discovery writes
only the shared knowledge base in `ROOT`, never inside a repository.
Reuse Discovery's artifact and progress report. Hold the phase recommendation from
its return until the batch gate and quick recovery checks have finished.

`protocol-orchestration-escalation → ## Escalation protocol` governs Discovery: resolve class A with cited
sources; collect class B in `## Open Questions (batch)`. No worker may infer missing intent.

### The batch gate

After `/discovery-finalize`, read `## Open Questions (batch)`.

In a verified delivery child, give the parent the full batch and evidence.
Accept its recorded scoped decisions under `contract-delivery → ## Child handoffs`
before clearing their questions. If a question cannot be decided within the
verified scope, **stop** and retain the pending question and checkpoint.

Standalone: stop at the class-B gate when there are open questions.

- **Empty** → report "No open questions." and continue.
- **Non-empty** → start or reuse the Arbiter for this decision gate using the dispatch
  rules below. Present every question as one list. For each: the question, why it is not
  answerable from the artifacts, 2–3 options with consequences, and the Arbiter's
  recommendation. Then **stop and wait**.

Write the human's answers into `### Assumptions` (one line each, source: `user`), clear
`## Open Questions (batch)`, and only then continue.

The batch gate runs before any branch is created. After answers, reconcile any affected
unstarted plan, descriptions and design before continuing; skip no unresolved questions
on resume. For `flow: quick`, apply `spec-run → ## Standalone quick recovery` before
model selection, stack setup or any execution. Close the existing run as stopped for
a handoff or blocker, or as completed when reporting completed Validation.

Spawn the **Arbiter** for continuing full-flow work if the batch gate has not already
started one. Give it the current spec, state, plan if present and relevant project
context. Use the session-default role worker without a model override after checking
current worker capabilities, permissions and restrictions. No leaf plan cell governs
this spawn. Retain it by message for this session.

---

## Standalone quick recovery

Apply this read-only route to `flow: quick` using the resolved absolute task directory
from Discovery Step 0. Preserve the state and every checkpoint. Create no leaves or
branches, dispatch no workers and perform no stack reconciliation writes.

Before advising a phase, check the exact task for a delivery binding or unresolved
orchestrated checkpoint. Inspect recorded delivery, branch and publication state,
including the interrupted composite evidence described in Step 0. For existing private
attempts, reports and receipts, apply the evidence checks in
`contract-checkpoint-manual → ## Manual route` without taking its recovery actions.
If work remains under one of these owners, or ownership cannot be established,
**stop**: "Resolve <binding or checkpoint> before resuming <task-directory>."
Route verified delivery children back to the bound parent.

Read `## Phases` in `state.md`. Require one canonical marker each for Discovery,
Execution and Validation. The `finalization:` marker may be absent in legacy state.
If present, require one canonical marker for Finalization. A started phase requires
all predecessors to be complete. If a required marker is missing or any marker is
duplicated, malformed or out of order, **stop**: "Repair <marker or contradiction>
in <task-directory>/state.md." If `## Open Questions (batch)` has unanswered class-B
questions, retain and report them at the existing decision stop. For these blockers,
give no phase recommendation.

If Discovery is unfinished and the ordered markers are valid, return to its existing
resume checkpoint in Step 0. Once `discovery: complete`, require `## Contract (quick)`
with Off-limits, Invariants and Acceptance Criteria. If incomplete, **stop**: "Resolve
the incomplete quick contract in <task-directory>/state.md." Give no phase recommendation.

Before a phase handoff, apply the held tracked-clean decision from Step 0 read-only.
Otherwise verify the current tracked status read-only. After fresh Discovery, use
the preflight result and the recorded artifact changes to attribute expected unstaged
Discovery writes. Refuse any staged changes, unrelated unstaged changes or conflicted
tracked entries. If any of those are present or the check is unverifiable, **stop**:
"Resolve <exact tracked paths or missing preflight evidence> before resuming
<task-directory>." Give no phase recommendation.

With all prerequisites satisfied, substitute the actual resolved task path in the
applicable command. Report the command without invoking it.

- Execution incomplete → **stop**: "Resume with `/execution <task-directory>`."
- With `execution: complete` and Validation incomplete → **stop**: "Resume with
  `/validation <task-directory>`."
- With `validation: complete`, report completion. Finalization remains a separate
  invocation of `/finalization <task-directory>` after verified integration and subject
  to its existing Guard.

---

## Step 2 — Model selection

Use `selection-read` to verify the discovery `## Model Selection` checkpoint and current leaf digests. For older completed discovery without a valid checkpoint, run `/discovery-select-model <task-directory>` in bulk mode; unavailable or incomplete selection stops before execution. Selection writes the optional
`Model (Claude)` / `Model (Codex)` columns in `plan.md → ## Subtasks`, preserving
legacy `Model` values through explicit migration. Read the active provider column,
legacy fallback and session default under
`contract-model-selection → ### Model columns and resolution`.

Plan model intent applies only to leaf execution workers: Implementers, including
recreated Implementers. The Arbiter runs before Step 2 with no leaf or plan row for
model routing. Validators must not inherit the Implementer's plan model. Task-wide
and default-role workers use the session-default path with fresh worker capabilities,
permissions and restrictions, without a leaf model override or a claim of known identity.

Apply the canonical guidance preflight using the configured or independently verified
source root `SOURCE_ROOT`, the same source root as the helper. Read
`$SOURCE_ROOT/docs/MODEL-CATALOG.md`; never infer a source root from CWD or an installed
skill's location. Missing guide, schema or rubric means selection unavailable: preserve
the session configuration and existing plan/catalog, never infer scores or candidates,
and stop this setup until selection can be completed.

Immediately before each automatic Implementer launch, including recreation, reserve
via `selection-dispatch` per the canonical contract. Require dispatch permission and
use only returned overrides. Spawn inherited routes without model or effort arguments.
Keep one reservation through worker follow-ups. Use `selection-reconcile` with
independent execution evidence. Never retry an unknown outcome.

For separate explicit or legacy requests only, before each spawn run
`model-catalog.py --resolve-plan <plan> --provider <provider> --row <row-id> --resolution <resolution.json>`
using that verified source helper and the guide's input schema. Keep `execution: null`
during resolution.
Observe support afresh for that invocation from the actual permitted tools, current
permissions and restrictions; catalog age and logging support do not establish it.
Display requested, resolved and actual identities and any eligibility/fallback reasons.
An unsupported explicit request needs an authorized eligible fallback or a stop.
Missing Python 3.11/helper/catalog evidence means selection unavailable: preserve the
current session configuration, never bypass explicit request eligibility. When model
overrides are unavailable but workers can spawn, use a default worker without an override
only for missing/empty model intent or an explicitly authorized independently suitable
fallback matching its verified default. Never turn an unsupported explicit request into
an unverified default. Only for legacy inputs without explicit requests, unknown default identity/support permits
an ordinary default worker without claiming model selection; report that path visibly.
If worker spawning is unavailable, **stop**; never implement inline in the Orchestrator.
Actual remains unknown until separate matching current execution evidence supplies a
receipt with caller provenance; successful spawning alone is insufficient.

---

## Step 3 — Resolve the stack

After Discovery and owner gates apply `contract-parallel → ## Entry gate`.
For a qualified new or resumed parallel stack use
`procedure-parallel-execution` instead of sequential Steps 3 and 4.
Preserve all model, evidence, question and publication gates. Use
`contract-parallel-history → ## History proof` for each exact-head
comparison, including resume and promotion. Require completion before
whole-task validation. Otherwise continue below with the selected fallback.

Before branch creation resolve `scripts/composite_stack.py` function `resolve_stack(plan, state, multi_repo=...)` with the full plan and state texts. For an empty list or a child missing its plan row or leaf block, **stop**: "Composite <id> has no runnable children. Re-run /discovery-decompose."
Require unique, non-nested membership from `children:` consistent with plan types. Stop on other invalid input with the offending field, composite and child. Reject unknown or duplicate models and recorded `per-composite` outside sequential single-repository mode.

Each child inherits parent prerequisites. A composite prerequisite requires all its children and its passing integration gate. Reject unresolved dependencies and leaf cycles. Topologically sort with `## Execution Strategy` then row order for ties. For fresh single-repository tasks select `per-composite`. Project cross-unit edges to permanent owners and sort each unit's internal edges separately. Print each composite once with temporary children indented. Keep shared task-level fixes grouped. After promotion or an approved sibling recompute only the unstarted suffix, preserving started positions and branch points.
On a projection cycle report `unsupported-stack-order`. Stop with the responsible edges before ref or journal writes for recorded `per-composite`. For fresh tasks with valid leaf order fall back to `per-leaf`. Use `per-leaf` also for multiple repositories and legacy branched tasks. In this model only, composites remain containers and children run as ordinary leaves.
Never change an existing `branch_model:` value. Outside dry-run, write the missing selection once after `flow:` in task state before starting the stack.

Derive the branch stack per `contract-git-branches → ## Branch model — the stack`: subtask N branches from the tip of
subtask N-1, with subtask 1 branching from the verified base. For a standalone
single-repository invocation the base remains the repository default branch.

Print the plan before executing:

```
Stack plan — <spec title>
  <base>
  └── feat/oauth-token-schema      requested: <model/default>   (T-01)
      └── feat/oauth-token-service requested: <model/default>   (T-02, depends T-01)
          └── feat/oauth-login-route  requested: <model/default>   (T-03a, child of composite T-03)
PRs: draft on creation, promoted to ready after validation | not created (no --allow-pr)
```

Repository policy governs tracking of the plan and state. Task numbers are optional
in branches, commits and pull requests. See `contract-git-commits → ### Task numbers and internal references`.

**Multi-repository mode.** Run `repo-set.py route --plan <plan.md>`. It returns the shared
order, one stack per repository (`stacks`), each leaf's `stack_parent` and `base_branch`,
and `cross_repository_dependencies`. Any failure (`unrouted-leaf`, `working-dir-mismatch`,
`composite-spans-repositories`, `unknown-dependency`, `dependency-cycle`, a missing
description) → **stop** before the first branch: Discovery must repair the routing. Derive
every new branch name, then rerun `repo-set.py preflight --branch <repository>=<branch> …`
for all of them; a collision stops the run. Write the dependency list to
`state.md → ## Repositories → cross_repo_dependencies:`, then print one stack per repository
and the shared order:

```
Stack plan — <spec title> (multi-repository)
  backend @ dev
  └── feat/watchlist-api        requested: <model/default>   (T-01)
      └── feat/openings-api     requested: <model/default>   (T-02, depends T-01)
  frontend @ dev
  └── feat/dashboard-screen     requested: <model/default>   (T-03, depends backend T-01)
      └── feat/opening-capture  requested: <model/default>   (T-04, depends backend T-02, T-03)
Shared order: T-01 → T-03 → T-02 → T-04
PRs: draft on creation, promoted to ready after validation | not created (no --allow-pr)
```

---

## Step 4 — Subtask loop

### Sequential composite journal

Use this procedure only for `per-composite`. One root owns all journal, state and Git writes.
Keep each Git mutation in its own shell call. Before the first composite branch, create the
journal at the path that `journal-path --kind composite --repo D --task T` returns:
`<git-common-dir>/orchestrail-composite/<sha256 of UTF-8 canonical task path>.json`, or that
name below `<sha256 of worktree path>/` there. Resume an existing journal in place.
Write the journal stage that precedes a git operation before running that operation.
Replace the complete document via same-directory `<journal>.tmp` and atomic rename.
Ignore leftover temporary files. Never replace an invalid journal.

Invoke `python3 "$ORCHESTRAIL_HOME/scripts/composite_run.py"` with that command,
`validate --journal J`, `reconcile --journal J --repo D --task T [--owner-recovery E]`
or `post-merge-commands --plan P --journal J --composite ID --child ID`. Read sorted JSON.
Stop on any error except expected absence under Step 0. When the helper is missing or
Python is older than 3.11, perform the same validation, observations and command selection
manually. Continue the journal found at either path. Stop when both exist, or when neither
exists in a specification worktree; elsewhere create it at the first path. Stop if any evidence cannot be established.

Require a canonical regular file at most 1 MiB, strict UTF-8 JSON, unique keys, finite
numbers and only the fields below. Use full lowercase 40- or 64-hex object names,
UTC `YYYY-MM-DDTHH:MM:SSZ` times and distinct IDs and branch names. Require
`schema_version` 1, canonical `repository_common_dir` and `task_path` matching Git and
Step 0, `branch_model` per-composite, nullable `commit_intent` and ordered `composites`.
Each composite has `id`, `branch`, `base_branch`, `base_commit`, `tip`, `pending_commits`
and ordered `children` with `id` and `attempts` containing exactly one entry.

Journal stages: `branched` | `dispatched` | `validated` | `merge-intent` | `merged` | `checks-passed` | `accepted` | `cleaned` | `check-failed` | `conflict` | `failed` | `blocked`

Initialize `attempt` 1, temporary `branch`, `base_commit` and `tip` at the composite tip,
`stage` branched, `test_mode` pending, empty `pending_commits` and `untracked_at_dispatch`,
false `blocker_recorded` and null `test_command`, `dispatched_at`, `ended_at`, `merge`,
`cleanup`, `blocked_reason` and `stop_detail`. Include `repair_episode` only for active repair.
On dispatch or restart record time, stage dispatched and sorted non-ignored untracked paths
outside `.ai/` from `git status --porcelain=v1 -z --untracked-files=all`. Clear failure
fields and ended time on restart. At validation completion record validated with red
or pinned and its exact nonempty command, or n-a or legacy and null command.
Set ended time on first failure or acceptance. Persist the complete expected blocker
in `stop_detail` with `blocker_recorded` false on failure. Use null outside stopped stages.

A leaf promoted to a composite keeps its `branch:`, `base_branch:`, `base_commit:` and `commits:` as the composite block's fields, and its children start from its current tip.
Write the composite to the journal before its first child starts.
Use `git switch -c <composite-branch> <previous reviewed tip sha>`, then
`git switch -c <child-branch> <composite tip sha>` for each child. On restart use
`git switch <child-branch>`. Fill only missing matching state fields after verifying
each branch. Stop on a conflicting field, another checkout or an unexpected ref.

Before each commit persist `commit_intent` with `kind` (test, implementation or record),
short `branch`, sole `parent`, exact `subject`, ordered unique literal relative `paths`
and lowercase `diff_sha256` of the staged diff. Compare the whole parent-to-commit diff,
path set, parent and subject. For both diffs use
`--binary --full-index --no-renames --no-ext-diff --no-textconv --no-color`.
Records require only tracked task files, `git add <explicit .ai paths>` and
`git commit -m "chore: update task records"`. Clear an unapplied intent only at the
verified parent after clean preflight. Otherwise clear it atomically with the confirmed tip.
After each commit on a child branch, record its SHA as the attempt `tip` in the journal before the next Git mutation.
Add a record commit's SHA to `pending_commits` in the journal before the next Git mutation.
At the next record write transfer each pending `<sha> <subject>` once to its block's
`commits:`, then clear the transferred entries.

Owner recovery requires strict JSON with canonical `task_path` and unique `records`
by `branch`. Verify `prior_tip`, exact confirmed `approved_tip` on its first-parent
continuation and exact changed `paths`. Report SHA and paths before import. For `kind`
record allow only tracked task metadata. For repair require a recorded blocker cleared
by the owner in the relevant block. Allow product repairs on failed or blocked children,
on the child resolving a conflict after a metadata-only composite clear, or on the
composite after check failure. Never admit a new product commit to a reviewed composite.
Ignore a fully applied row only when its approved tip is already recorded.

### Recovery actions

Apply the first matching row per attempt. For an absent composite ref return
`redo-composite-branch` only with no children, tip equal to base and no recorded branch.
Otherwise stop on absence. Validate exact merge parents and original tree, checked
history and tree, and task fields before acting. Require a matching intent or owner
evidence for every ref advance outside the expected merge.

| Journal stage | Observation | Action |
|---|---|---|
| `merge-intent`/`merged` | `MERGE_HEAD` present in the root worktree | `stop-merge-in-progress` |
| `branched` | branch absent and the composite still equals the attempt base | `redo-branch` |
| `dispatched` | the root worktree has an untracked file outside `.ai/` that the repository does not ignore and that is not in the attempt's `untracked_at_dispatch` | `inspect-worker` |
| `branched`/`dispatched`/`validated`/`failed`/`blocked`/`conflict` | branch tip differs and satisfies the commit-intent rule or applicable owner recovery rule above | `record-tip` |
| `merged`/`checks-passed`/`check-failed`/`accepted`/`cleaned` | composite history lacks `merge.commit` on its first-parent chain or the recorded parents disagree | `stop-mismatch` |
| `branched`/`dispatched`/`validated`/`failed`/`blocked`/`conflict`/`merge-intent` | child branch is absent or has an unexplained tip after the preceding rows | `stop-mismatch` |
| `cleaned` | child ref now exists | `stop-mismatch` |
| `merge-intent` | composite tip = `expected_target`, no `MERGE_HEAD` | `redo-merge-precheck` |
| `merge-intent` | composite tip is a merge commit with parents (`expected_target`, `tip`) | `record-merged` |
| `merge-intent` | any other composite tip | `stop-mismatch` |
| `merged` | composite tip is `merge.commit` | `run-post-merge-checks` |
| `merged` | composite tip differs from `merge.commit` and remains its first-parent descendant | `stop-mismatch` |
| any | composite branch tip differs and satisfies the commit-intent rule or applicable owner recovery rule above | `record-composite-tip` |
| any | composite branch tip differs from the journal with no preceding explanation | `stop-mismatch` |
| `check-failed`/`conflict`/`failed`/`blocked` | `blocker_recorded` is false | `record-failure` |
| `checks-passed` | checked tip/tree resolve to the evidence, and intervening changes consist only of confirmed task records | `record-accepted` |
| `checks-passed` | checked result contradicts current verified history or existing acceptance fields | `stop-mismatch` |
| `accepted` | `cleanup.failure` is set | `none` |
| `accepted` | branch is absent and there is no cleanup failure | `record-cleaned` |
| `accepted` | branch still present and composite tip is accounted for | `cleanup-pending` |
| any | a recorded ref is at a commit no row above explains | `stop-mismatch` |
| otherwise | — | `none` |

Disable Git hooks, filesystem monitors, optional index writes, lazy fetches, configured
filters, external diff drivers, text conversion and submodule recursion for inspection.
Stop before any mutation on unexplained movement, even alongside a matching child
intent. For a tracked conflict, verify the cleared blocker in the composite tip's
task record and prove that tip is an ancestor of the repaired child. A clean child
checkout alone cannot establish the clear. Only while completing `checks-passed`,
treat `merge_commit: none` and `merge_base: none` as missing acceptance fields.

Apply one action and reconcile again after each change. A child repair precedes the
composite metadata update. Never act on a stale action list.

| Action | Root action |
|---|---|
| `redo-composite-branch` | Repeat composite creation from its recorded base. |
| `redo-branch` | Repeat child creation from its recorded base. |
| `record-tip` | Atomically advance child tip and add missing first-parent commits oldest first to pending commits. |
| `inspect-worker` | Record blocked with uncommitted-work and `blocker: uncommitted-work: <paths>`. Record the stop before returning. |
| `redo-merge-precheck` | Repeat every integration precondition below. |
| `record-merged` | In one replacement store merge commit, original tree, matching composite tip and merged stage. |
| `stop-merge-in-progress` | **stop**: "A merge is in progress on <composite-branch>; abort or finish it, then resume." |
| `run-post-merge-checks` | Run the full ordered list below at the merge tip. |
| `record-failure` | Complete the matching child blocker for failed or blocked, composite blocker otherwise. Stop on disagreement. Commit tracked stop records once, set `blocker_recorded` true and stop. |
| `record-accepted` | Complete only missing acceptance fields by SHA without retesting. Stop on conflict. |
| `cleanup-pending` | Apply the verified cleanup gate below. |
| `record-cleaned` | Reverify integration and absence and record cleaned without deletion. |
| `record-composite-tip` | Atomically advance composite tip and append missing first-parent commits oldest first to pending commits. Recheck all children. |
| `stop-mismatch` | **stop**: "Recorded state of <ref> does not match the repository; inspect it before resuming." |
| `none` | Dispatch branched, resume dispatched, integrate validated, follow the owner restart below for stops, or leave completed cleanup and retained refs alone. |

For failed or blocked attempts write `blocker: <blocked_reason>: <one-line detail>`.
Restart a `failed` or `blocked` attempt only after the owner has set `blocker:` to `none`.

| `blocked_reason` | Restart at |
|---|---|
| `needs-work` | Atomic validation, fresh agents, on the current child tip (owner fixes, if any, are commits on the child branch) |
| `tests-failed` | `/atomic-execution-tests` |
| `uncommitted-work`, `blocker` | The first workflow after the last root checkpoint commit (`/atomic-execution-tests` when there is none) |

### Sequential child handoff

For `per-composite` children these instructions specialize Steps 4.1–4.5. Use the journal branch forms instead of creating an ordinary leaf branch.
Run a composite's children one at a time in the stack order.
Dispatch Steps 4.2–4.3 in the root worktree on that child branch. Mark the attempt dispatched before launch. Give the independent Validator `git diff <attempt base_commit>..<child tip>`.
On a child branch, commit `test:` before the implementation commit for `red` and `pinned`, make one implementation commit for `n-a`, and keep the `pre-TDD task, TDD step skipped` note for a legacy in-progress block.
Persist the observed mode and exact reported command in `test_command` and child notes as `tdd: command — <command>`. Require a nonempty command for red or pinned. Use null and omit the note otherwise.

When `packet` is available use the usual task, leaf and description arguments, `--work` at the root worktree, `--base-commit` at the attempt base, `--role implementer` for execution or `--role validator` for validation. When `packet` exits non-zero, dispatch without a packet.

Stop the run when a child's atomic validation returns NEEDS WORK, its `/atomic-execution-tests` reports `atomic-tests: failed`, or the child is blocked.
Only when the repair policy is active, run the repair loop on a child's NEEDS WORK; never repair a `merged`, `accepted` or `cleaned` attempt; an accepted repair sets the attempt `validated`.
Stay dispatched during repair, tracking `repair_episode`. On exhaustion apply the ordinary stop.
Without the repair policy, NEEDS WORK stops the run.
Record failed with `needs-work` or `tests-failed`, or blocked with `blocker`, and follow `record-failure`.

After a passing child close verify and persist its checkpoint before integration. Set `validated`, retain any ready signal, then follow Integration checkpoints. Never publish the child.
Commit pending tracked task records as `chore: update task records` on the child branch before switching to its composite branch, and write no tracked task record until the merge commit exists.
Commit them on the composite branch after recording an accepted integration and before cutting the next child branch or dispatching composite validation.
Commit them on the composite branch after applying the composite validation deltas.
The switch that cuts the next stack branch makes no record commit.
Before stopping with a blocker, commit pending tracked task records on the current branch. The owner commits clearance there. Never include unrelated edits.
At each write copy pending entries once into the owning block in order, verify the postimage, then clear those entries. Keep each new record SHA pending until the next write. Never reuse child receipts for merged commands.
The next stack branch starts from the composite tip that is pushed.

### Integration checkpoints

Return with `git switch <composite-branch>`. Check clean tracked index and worktree,
expected checkout, unprotected composite and both exact recorded tips. For an empty
or contained child retain its branch and stop with `blocker: no-child-commit: <child id>`.
Set merge-intent with `merge.expected_target` at the current composite tip,
empty `conflict_paths`, zero `check_failures` and null `commit`, `tree`, `checks`,
`checked_tip`, `checked_tree` and `failed_command`. Run
`git merge --no-ff -m "Merge branch '<child-branch>' into <composite-branch>" <child-branch>`.
Verify exactly two parents in target, child order and apply `record-merged`.
On a non-conflict Git error preserve work and refs, report the command and error,
and stop. For unfinished operations wait for owner reconciliation. Otherwise record
blocked with reason blocker. Collect conflict paths before abort.
After a merge conflict, run `git merge --abort`, keep the child branch and stop the run.
Record conflict, paths and `blocker: conflict: <child id>: <first conflicting path>`.
The owner commits the clear on the composite and merges that tip into the child.
When the owner has cleared `blocker:` after a merge conflict, set the attempt `dispatched`, run atomic validation again on the current child tip, then merge again.

In plan Subtasks row order run each non-null command of accepted children (including
cleaned ones) and the merged child. Check exact composite checkout, tip and clean
tracked index and worktree before and after every command, also for an empty list.
Stop at first failure or drift, even on exit zero. Preserve edits and report paths.
Record `checks` fail, `checked_tip`, `checked_tree`, `failed_command` and increment
`check_failures`. Never overwrite the original merge tree.
A failing post-merge check keeps the merge commit, sets the attempt `check-failed`, writes the failing command and child to the composite `blocker:` and stops the run.
If dirty, persist the journal failure and report it without committing over edits.
Finish the blocker after clean owner reconciliation before accepting a cleared restart.
On resume with `blocker: none`, rerun the post-merge commands on the composite tip; when every command exits 0, record `checks-passed` with the checked tip and tree before recording acceptance; otherwise stop again.
Atomically persist pass and both checked object names before changing task state.
Record `merge_commit:` and `merge_base:` in the child block and the merge in the composite block's `commits:`, and only then set the journal stage `accepted`.
Use first parent as base and `<sha> merge: <child domain name>` once as the entry.

For an `accepted` attempt with no `cleanup.failure`, independently verify the journal,
current history, exact tip, protection and worktree checks. Without hook authority
require explicit owner approval. Otherwise retain the branch, record
`owner-approval-unavailable` once and continue. Only after verification and authorization run
`git update-ref -d refs/heads/<child-branch> <attempt tip sha>` as a separate Bash call.
Set `cleanup.worktree_removed` false,
`branch_deleted` to verified absence and `failure` to the retention reason or null.
Set the attempt `cleaned` when the child ref no longer exists after the deletion, also after an owner-approved ask; otherwise keep the branch and record the reason once.
If verification fails, the owner rejects the ask, the hook denies deletion, approval is unavailable
or Git fails, keep the branch, record the reason once in `cleanup.failure` and continue.
Never retry or rephrase the deletion in this or any later run.

### Worker loop

For each pending leaf in order, first complete pending integration or independent review under Step 4.4, even when every leaf already closed. Never start N+1 before N is `reviewed`. On resume,
reuse its branch and skip completed checkpoints: existing RED resumes at its test commit,
GREEN with execution complete resumes at finalization/implementation commit, and `done`
resumes at Validator. Recreate a lost worker only after proving no effect from current artifacts; never rewrite RED to
recover conversation memory. Apply returned shared-file deltas after each checkpoint,
before another worker or composite check depends on them.
Before routing a `done` leaf to the Validator on the manual route, use step 4.3's
stopped composite resume when that leaf already closed in a verified stopped attempt.
Use the same resume path for its reviewed child with remaining local bookkeeping
or authorized draft publication.

On the manual route, re-read the plan and recompute the pending dependency order after each delta:
approved integration siblings are runnable
work, not entries to leave behind in the originally printed stack. Update remaining stack
positions and PR totals; preserve already created branch points.

Checkpoint waiting: while a worker runs, act only on the waiting triggers of `contract-checkpoints → ## Helper route`.
Checkpoint acceptance: on the helper route, a leaf's next worker step, its Validator, the next branch and any pull request wait for the saved receipt of the preceding boundary.
Checkpoint facts: on the helper route, take plan, leaf, branch and dependency facts after a boundary from `controller-step.py inspect`, not from whole-file reads.
Checkpoint progress: report each accepted boundary in one line — event id, resulting statuses, next gate — without restating the worker report.
Checkpoint isolation: never pass an Implementer report, checkpoint message, proposal, receipt or journal path to a Validator.
Checkpoint final response: end the GREEN batch and the validation batch with every report form of the batch in step order, then every delta block.
Checkpoint dry run: `--dry-run` saves no journal record.

Use the helper transaction only for supported leaf checkpoints.
On the helper route, execute `contract-checkpoints → ## Helper route` at each such boundary.
For the separate reviewer in Step 4.4 use its private recovery procedure instead,
including for assignment, report, delta and resume. Keep the leaf route unchanged.
Its transaction replaces the manual commit/delta mechanics below without duplicating
commits or effects. Keep all report-evidence, logging, context-packet and status gates.
Save each attempt after its context entry and before the actual spawn, including recreation;
only a new spawn gets a new attempt, not the same Implementer's GREEN continuation.
Consume a final response completely before saving a receipt; unavailable evidence cannot
be accepted merely because helper composition succeeded. A manually handled boundary
uses `contract-checkpoint-manual → ## Manual route`, with no fabricated receipt.
For helper staging in `WORK_DIR`, use `git --literal-pathspecs add -- <paths>` and quote each path
as an individual literal argument; never use shell expansion, command substitution or `eval`
on `stage_paths`. Include only permitted bookkeeping paths and verify the staged diff.
Use `inspect` for updated plan, leaf, branch and dependency facts and recompute the pending
order after every accepted boundary. Insufficient inspection reads only needed source files.

Resolve `CONTEXT_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/context-pack.sh}"`.
An empty value or an unreadable file means unavailable. The helper is optional: unavailable,
disabled or failed packet creation never blocks the existing worker bootstrap.
Use only result records returned by the helper; do not read packet content. Pass only the
context packet path, never its body. Retain each role's result `path` and `digest` together
with the command and exit status that produced them, so a continuation's predecessor is
the digest of the packet actually passed to that Implementer. These results establish
dispatch provenance, not a worker's read receipt. The worker verifies and records its own
reads. Append each `context-packet:` entry to the leaf's notes before dispatch, following
`contract-context → ## Receipts and expansion`; preserve existing entries. Use the returned
`error` as `<code>`, `disabled` for exit 4, or `unavailable` when no readable launcher or
usable result exists.

**4.1 Branch.** Derive the branch name from the subtask's `## Goal` as `<type>/<feature-slug>`
in domain language with an optional task number (`contract-git-branches → ## Branch model — the stack`).
For a new top-level leaf in `per-composite`, create and check out its branch from
the verified tip of the preceding permanent unit, or the configured base for the first unit
after verifying its tip. Use Step 3 stack order regardless of subtask identifier.
After a composite, use its reviewed branch even if a temporary child ref remains.
In `per-leaf`, start from the last reviewed leaf's tip or the verified base for the first leaf.
For a resumed leaf, check out its reconciled existing branch.
Immediately record in the subtask's `## Subtask Progress` block: `branch:`, `base_branch:`,
and `base_commit:` (the sha of the branch point — `git rev-parse HEAD` before any work).
`base_commit` is written once and never recomputed. Do not rewrite it on resume.

In multi-repository mode, rerun `repo-set.py route` before each leaf: start only the
`next` leaf and only when `ready` is true; a leaf waiting for a dependency or stack parent
in any repository does not start. Work in `next.repository`: create the new branch there
from `next.base_branch` (that repository's base branch for its first leaf, otherwise the
tip of its previous reviewed leaf) and record `repo:` together with the git fields.
Leaves of other repositories never move this repository's stack.

**4.2 Implementer — one agent, two checkpoints.** Before the existing spawn, check native
capability, current installation and native session identity as required by
`contract-run-log-routing → ## Workflow coverage and routing`. Only when the profile/payload is supported,
installation is available, `RUN_ID` is usable and `CLAUDE_CODE_SESSION_ID` is present,
provisionally dispatch the expected `atomic-execution-tests` boundary. Assign one stable logical
`actor_id` to this worker, retain it for the checkpoint, and invoke the readable adapter
through Bash:

```bash
HOOK_ADAPTER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/hooks/log-step-hook.sh}"
DISPATCH_LINE=""
if [ -r "$HOOK_ADAPTER" ]; then
  DISPATCH_LINE=$(bash "$HOOK_ADAPTER" dispatch --run "$RUN_ID" \
    --agent-id "$actor_id" --boundary subagent --expected-skill atomic-execution-tests) || DISPATCH_LINE=""
fi
```

Retain the original `ORCHESTRAIL_DISPATCH_V1` line unchanged in the native user input
of the fresh sub-agent, together with the complete returned tuple in the current run
context. Validate the returned envelope against the adapter contract before treating
it as issued; if issuance is uncertain, use the canonical unknown-resume route. Never
reconstruct or quote the line as assistant/tool output. A known unavailable dispatch
that issued no envelope uses the canonical ordinary approximate path.

Immediately before spawning the leaf Implementer, apply Step 2's resolution with current
invocation evidence. Request only its eligible resolved identity. An explicit request
without eligible resolution or authorized suitable fallback stops the spawn. Legacy missing or
empty intent alone may use Step 2's ordinary default-worker path without an override and without
claiming selection, even when default model identity/support is unknown.
Unavailable worker spawning stops execution; never replace the worker with inline implementation.

Before giving the worker its inputs, use the resolved `WORK_DIR` for this leaf. In
multi-repository mode use the leaf's repository as `--work`, without `--ai-dir`; never
substitute the root knowledge base. A repository without its own `.ai/` returns exit 2
`knowledge-base-missing`: spawn without a packet and let the existing bootstrap load the
umbrella and its runbook.
When the launcher is available, run:

`bash "$CONTEXT_HELPER" packet --work "$WORK_DIR" --task <task-directory> --leaf <T-XX> --description <path> --role implementer --base-commit <base_commit>`

On exit 0 retain the result path and digest, add the context packet path to the inputs,
and append `context-packet: implementer sha256:<hex>` using that digest. On non-zero exit
spawn without a packet and append `context-packet: implementer none — <code>`; an unavailable
launcher takes the same fallback without invoking it. Record the entry before spawning.
On the helper route, save the Implementer attempt now under
`contract-checkpoints → ## Helper route` before giving the worker its inputs.

Give the fresh sub-agent: the path to
`T-XX/description.md`, the resolved `WORK_DIR`, the branch name,
the context packet path when available,
and the instruction to run `/atomic-execution-tests <path> --batch` → **report RED and wait** → `/atomic-execution-implement` →
`/atomic-execution-finalize`. It loads `.ai/` context itself from the packet when one is supplied. Do **not** pass it the transcript of any
previous subtask.

Worker state ownership: every Implementer and Validator assignment says that the worker writes its own `## Subtask Progress` block before it reports, and returns deltas only for shared files; never ask a worker to return its own block.

The Implementer reports before implementation so the Orchestrator can create the
required test-only commit. Workers never run git:

a. The agent runs `/atomic-execution-tests <path> --batch`, then **stops and reports**: the RED digest and the test files
   it wrote. At this point `target_files:` holds test files only.
   On the helper route the commit takes `stage_paths` from `compose`.
   When a provisional envelope was supplied and RED was actually established, append
   one unindented canonical `ORCHESTRAIL_REPORT_V1` line outside code fences to this
   final response. Use the exact retained tuple with `"outcome":"ok","tests":"red"`,
   compact key-sorted JSON and no step or timestamp fields. Marker construction and
   native evidence follow `contract-hook-evidence → ## Native hook adapter → ### Dispatch and native evidence`. A genuine unique
   native `Skill` invocation of `atomic-execution-tests` remains required; the expected-skill flag
   alone, a wrapper invocation, or reading the workflow file cannot establish coverage.
   The orchestrator resolves status or serialized fallback before the git checkpoint,
   using `contract-run-log-routing → ## Workflow coverage and routing`. Match the retained tuple and
   acceptance receipt; suppress only this named RED row after acceptance. If no envelope
   was ever issued, log `--step atomic-execution-tests --outcome ok --tests red --note approximate`.
   Do not fabricate native events, poll, or delay the git handoff for telemetry.
b. The orchestrator commits exactly those paths as `test: <what the tests assert>`. Stage
   explicit paths — never `git add -A`. Verify staged paths follow the repository-owned
   tracking policy in `contract-git-commits → ## Commits`. Append the sha to `commits:`.
c. After the RED commit, complete the helper transaction through its saved receipt before
   preparing the continuation; a manual boundary follows its existing completion gates.
   After the RED commit, prepare context before sending the continuation. If the initial
   spawn was without a packet, do not verify or attempt a successor: use the fallback below
   with `no-packet`. If a packet was passed but the launcher is now unavailable, use that
   fallback with `unavailable`. Otherwise run:

   `bash "$CONTEXT_HELPER" verify --packet <path> --parts stable,contract`

   Here `<path>` is the Implementer's retained packet path. On exit 0 (`fresh`), retain
   the same packet path; no successor or successor entry is needed. On exit 1 with a
   non-fresh verdict, build a successor using the same leaf inputs and the retained digest
   of the packet actually passed as `--predecessor`:

   `bash "$CONTEXT_HELPER" packet --work "$WORK_DIR" --task <task-directory> --leaf <T-XX> --description <path> --role implementer --base-commit <base_commit> --predecessor sha256:<hex>`

   On successor exit 0, retain its result path and digest and append
   `context-packet: implementer successor sha256:<hex> — <reasons>` before the message.
   The reasons are deduplicated reason names from `verify`, joined with `,` in the order
   reported; when there are no reasons, use the verdict name alone (for example `missing`).
   Include the successor path and those verify reasons in the continuation message.
   Never infer a predecessor from the current HEAD or read the packet body to obtain it.

   If `verify` exits 2, 3 or 4, do not attempt a successor. If the successor exits non-zero,
   or the launcher is unavailable, use the same fallback: append
   `context-packet: implementer successor none — <code>` (`disabled` for exit 4;
   otherwise the returned error, `unavailable`, or the initial `no-packet` case above).
   Send the continuation message without a packet, explicitly instructing the worker to
   reread the leaf description and the task `state.md` Solution Design directly.
   Clear the packet path from the message; do not silently reuse a failed packet.

   After recording the applicable context result, the orchestrator sends the **same** agent one message to continue. It runs
   `/atomic-execution-implement` → `/atomic-execution-finalize` in the context it already holds, so the GREEN step still
   reads the RED set it is satisfying — the reason tests and implementation share one agent
   (`contract-orchestration-roles → ## Roles → ### Implementer`).
   Require its final response to contain every report form produced in step order (GREEN,
   then finalize text), followed by every `delta` block produced by the GREEN batch.
   The GREEN batch must never reuse the RED marker or envelope for its return; retain
   approximate logging for `atomic-execution-implement`, `atomic-execution-finalize` and the existing aggregate.
d. On the GREEN report, the orchestrator commits the implementation paths added to
   `target_files:` as `feat: <what was implemented>`, under the same staging rules, and appends
   that sha to `commits:`.

When the test-level gate returned `none` (`atomic-tests: n-a`), emit no RED marker and
no RED timing row. Surface the Implementer’s rendered `contract-reports → ## RED report` for
`Mode: n-a` and its justification location. Leave any provisional checkpoint uncovered:
there is no RED checkpoint and no `test:` commit — the agent runs straight through and
the subtask gets a single implementation commit, exactly as
`contract-git-commits → ## Commits` specifies for that case.

Follow `contract-git-flow → ## Commits` for explicit staging, repository tracking policy and
messages. Verify the recorded digest/commits before skipping an interrupted checkpoint.
In multi-repository mode `WORK_DIR` is the leaf's repository: stage and commit only paths
inside it, with `git -C <ROOT>/<repository>`; the shared `.ai/` in `ROOT` is outside every
repository and is never staged.
A characterization (`pinned`) checkpoint uses the same test-first commit handoff without
claiming RED or emitting a named RED marker; follow `contract-tdd` for its evidence.

**4.3 Validator.** The Validator's inputs follow `contract-verification → ## Reviewer inputs`.

Only for active sequential repair use step 1 of `contract-repair-loop → ## Repair loop` before dispatch, including the draft instruction and tracked check initialization. Preserve independent inputs. The sequential child handoff owns child entry exactly once.
Before building its packet, consume the GREEN checkpoint with Step 4.6
and `contract-reports → ## Consuming reports`: inspect every complete delta, verify its
evidence using the Implementer's `WORK_DIR` and parent task directory, then apply accepted
plan, composite and knowledge deltas under the existing shared-file discipline and verify
the progress block is intact. On failed or unavailable evidence, reload or re-run it, or
request the complete delta; stop this dispatch until acceptance is established. Preserve
all TDD and review gates. The packet must observe those applied deltas, never just a
worker's completion claim. Do not apply this accepted checkpoint again in Step 4.6.
On the helper route, finish the GREEN transaction through its saved receipt before building
the Validator packet. The transaction applies accepted deltas once, including manual deltas;
this evidence gate verifies them without reapplying them. Preserve receipt and journal
isolation when selecting the Validator's inputs.

Before validating a child that can trigger integration, pin the task, repository,
branch, base, product head and assignment, plus the exact task file bytes and modes.
Retain these inputs before dispatch to attribute later stopped-checkpoint changes
to their actual writers.

Use the same resolved leaf `WORK_DIR` and recorded `base_commit`, without `--ai-dir`.
When the launcher is available, run:

`bash "$CONTEXT_HELPER" packet --work "$WORK_DIR" --task <task-directory> --leaf <T-XX> --description <path> --role validator --base-commit <base_commit>`

On exit 0 retain the result path and digest, add the context packet path to the inputs,
and append `context-packet: validator sha256:<hex>`. On non-zero exit spawn without a
packet and append `context-packet: validator none — <code>`; an unavailable launcher uses
the same fallback without invoking it. Record the entry before spawning.
On the helper route, save the Validator attempt now before the spawn.

Spawn a **separate** sub-agent as a session-default role worker
without a model override after checking fresh worker capabilities, permissions and
restrictions.
Never inherit the Implementer's model or resolve its leaf plan model for this role.
Keep unknown default identity unknown; successful spawning does not identify execution.
Unavailable worker spawning stops the run. Give it: the path to the same
`T-XX/description.md`, the test files, and the subtask diff (`git diff <base_commit>..HEAD`,
run inside the leaf's repository in multi-repository mode).
Include the context packet path when available; otherwise retain the full bootstrap.
Do **not** give it the Implementer's reasoning or report. Instruct it to run `/atomic-validation-check` →
`/atomic-validation-propose --batch` → `/atomic-validation-close`.
Require its final response to contain every report form in step order (Check, then Completion
when closure ran), followed by every `delta` block produced by the validation batch.
Before transaction acceptance or delta application, verify the publication or qualified
full-review fallback for all review deltas: leaf, composite, plan, proposals, compression
and other shared changes. This gate applies before any accepting helper transaction and
before manual application; a completion report alone never authorizes these writes.
Route a stopped composite delta through the separate path below before evaluating
publication or fallback.

Review publication handoff: sequential reviewers may write their own immutable record and
private draft, including composite reviewers. Verify the returned path, byte digest and matching
review subject before accepting their verdict or any delta. Read the actual immutable record,
check its level, step, scope key, workspace and current subject against the assignment, and
match its verdict and preparation digest to the returned delta. On interruption accept only
that verified matching record and delta, or use full independent review while preserving the
existing record. Only the orchestrator applies composite deltas.

When the caller owns publication, pin a leaf or composite assignment before dispatch. The
handoff JSON has `schema_version: 1`, `identity`, `draft` and `state_delta`. Pin `identity`
fields `level`, `step`, `scope_key`, real absolute paths `work`, `task`, `ai_dir`, `worktree_root`,
`worktree_id`, full-object-name `base` when supplied, `head`, `subject_digest` and `prepare_argv`
(the exact preparation options with paths absolute). Obtain subject values from preparation
of the assigned workspace. The reviewer returns that identity, its reviewed draft and
`state_delta` keys `scope_key`, `step`, `preparation_digest`, `verdict`, each matching its draft.
Compare every returned identity field with the pinned values and revalidate using only those
pinned paths and options. A different workspace or subject is stale: publish nothing.
Save a matching draft under `<task>/verification/drafts/`, run `record` in the reviewed
workspace. Verify the publication result against the actual saved record path, byte digest,
identity, current reviewed subject, verdict and proposed state delta; retain the delta without
applying it until the acceptance gate below. Derive the verification marker from this verified
publication result, never from an unaccepted draft.
On invalid or refused draft, give reasons to one fresh independent reviewer and retry once;
a second refusal selects full review by an independent reviewer. A publication conflict reads
and preserves the latest winning state and record, without a competing marker. This handoff
introduces no parallel dispatch or recovery scheduler.

Verify the full-review fallback result from the independent reviewer's actual complete check
and inspection evidence, actual verdict and proposed delta. Require full scope, current inputs,
the required TDD audit, all check outcomes and the observed permitted recordless reason.
A draft, refusal, missing record or `none` marker alone is not fallback evidence. An incomplete
check or `none — blocked` stops acceptance; retain no successful closure delta. A qualified
recordless full-review fallback may use `unavailable`, `disabled`, `native-required`,
`multi-repository` or `helper-error` only when the actual evidence supports that reason.

For a separate `per-composite` reviewer, apply the following stopped-check safeguards to its own assignment and report. Verify all active children and their saved close evidence in place of a combined leaf return. Preserve their reviewed rows. The combined leaf recovery and delayed plan transition below apply only to `per-leaf`.

For a stopped composite with an incomplete required check, independently verify the current
assignment and the evidence of non-completion before accepting any transaction. Confirm the
assigned composite, the Validator's child in its current `children:` list, the current
review inputs and the exact check command and working directory from the applicable runbook.
Check the actual native launch and result evidence or verify and inspect the stored capture.
When completion evidence is missing, independently confirm the launch or refusal and the
missing or unusable outcome for that exact attempt. A report, marker or missing review
record alone proves no blocker. If the evidence cannot be verified, make no shared update
and stop for evidence. Do not run the check again on this path.

For a stopped attempt, bind its verified assignment, leaf report and plan delta,
native command evidence and immutable record or full fallback inspection, plus
the baseline and exact expected postimages. When running without an existing attempt
store, retain all of these in a private directory with mode 0700 beneath
`<git-dir>/orchestrail-review-recovery/`. Use a new directory per attempt and
mode 0600 for its files. For existing helper attempts use that same recovery
directory to bind the retained reports and evidence, without writing a journal
entry. Save and independently verify each byte digest, original repository and
assigned subject before the blocked state write. Report the evidence path and
digests without a checkpoint receipt. On resume resolve the unique matching
unfinished attempt and verify its artifacts and bindings. Keep different attempts
separate and stop for missing, competing or mismatched evidence.

For a verified blocker, the orchestrator applies only the following changes in one shared
state update to the assigned composite block. Set `integration-validation: in-progress`, set
`blocker: verification check <name> could not complete — <detail>` using the verified
check and cause, and append `verification: review <composite id> integration none — blocked`
as the final `notes:` entry. Match any returned operations with those three effects and the
current block before writing. Preserve prior notes, continuation lines and all other state.
On resume, skip the write if both fields and the final note already match.

The composite blocker path accepts no review verdict, success delta, completion transaction
or receipt, on either helper or manual handling. Reject a blocker delta containing unrelated
changes and leave all other deltas from that return unapplied. For a stopped attempt, retain
the separate leaf review evidence and its complete report and plan delta with the existing
attempt evidence, without applying them. Stop before a branch, pull request or later
workflow step and report the blocked check and its existing resume command.

**Stopped composite resume (manual route).** Before dispatch, reconcile the existing branch
of a leaf whose `atomic-validation: complete` belongs to this verified stopped attempt.
Accept a plan row still `done`, or already `reviewed` if the checkpoint has remaining local
effects, such as the metadata commit, the recorded URL of an authorized draft or the
final recovery evidence. Apply the same local recovery when publication is disabled.
Confirm that the same leaf is an active child. A refreshed DONE requires
`integration-validation: complete` with no blocker. Independently verify the updated
integration result against the current combined tree and active membership as in the
composite Guard. If a check remains blocked or the refreshed result cannot be verified,
stop with the existing `/composite-validation <composite-description>` rerun command.

A verified composite result of NEEDS WORK also completes the check when the evidence
confirms the normal outcome and current reviewed inputs for that attempt, with no remaining
check blocker. Verify the approved decision, actual membership and assignment of any
runnable fix sibling before continuing through the existing repair loop. Preserve the
resulting integration status and the original deferred-issue stop when no repair is approved.

Verify the retained leaf publication or full-review fallback separately against the exact
assigned leaf and its current review inputs. If evidence is missing or stale, stop for
verified leaf evidence. Apply only the verified leaf plan transition `done` → `reviewed` as
the orchestrator, skipping it if it already matches. Leave all other deltas unapplied.
When recovering after the metadata commit, verify the saved leaf evidence against its
original reviewed subject and the verified metadata-only commit recorded in Step 0.
Resume at step 4.5 with the same branch when publication is authorized, or the next existing
checkpoint otherwise, without re-closing the leaf or triggering integration again.

Retain the exact reconciled plan and branch checkpoint, with the verified draft URL
when authorized, alongside the stopped attempt. Do this before advancing, using
the already applied effects if interrupted. Use this local evidence on later runs
to identify the resolved stop without accepting a receipt for it.

Accept the review transaction through its saved receipt only after the applicable publication
or fallback verification above, before advancing to a PR or branch. Apply all review deltas
through that transaction once; the manual route has the same verification gate before writes.
On resume, verify the publication or fallback before trusting an accepted review receipt and
never replay an already applied delta. Preserve existing NEEDS WORK stops and state ownership.

Keep the three-skill validation batch and its internal prompt steps approximate under
`contract-run-log-routing → ## Workflow coverage and routing`.

For a non-child leaf on NEEDS WORK with an active repair policy on this sequential path, follow `contract-repair → ## Repair loop` before the stop below. Only its accepted or owner-resolved continuation skips that stop.

For a child use Sequential child handoff first. Otherwise, if the verdict is NEEDS WORK → the subtask does not close. Record the findings, leave the
branch and commits intact, and **stop the run**: the stack is sequential and nothing above
this subtask can be built on a failing base.

**4.4 Composite rollup.** For `per-composite` wait for every active child to be reviewed and integrated. Verify current membership and latest accepted or cleaned attempts against journal and plan.
Composite validation runs once per composite tip.
Before dispatch save a separate reviewer assignment with task, branch, accepted child identities, base, combined tip, selected paths and exact integration binding. Use full-integration scope.
On `composite-ready`, dispatch one fresh validation agent on the composite branch to run `/composite-validation` once for the composite tip.

Apply Step 4.3 publication, fallback and stopped-check evidence requirements to this independent reviewer. Keep the completed child receipt separate. On both routes use verified private evidence and manual deltas for the independent composite reviewer. Never submit the composite as a controller leaf. Do not create a controller receipt for it.
Retain the assignment, original route, full report, publication evidence, authorized deltas and exact preimages and postimages under Step 4.3's private recovery directory. Pin their digests independently before applying any change. Reconcile this evidence before journal actions on resume.
Compare against the assigned subject and current bytes. Apply only missing effects with matching preimages under the manual rules of Step 4.6, skipping exact postimages. Stop before writing on any conflict. Verify every final postimage.
For existing task files optionally use `private_deltas(repo, route, subject, evidence, digest)` from `composite_review.py` on a private JSON summary with the assignment subject, original route, status stopped or completed, and repository-relative SHA-256 maps `preimages` and `postimages`. It only lists pending paths. Check creations and other shared changes directly. Without the module compare all images directly. No comparison replaces review verification.

Save command evidence and verified blocker separately for an incomplete check. Preserve the original assignment through verified clearance. Resume only that composite boundary. Never reopen a closed child or repeat a merge. Retry a lost response only with proof of no effect. Ambiguity stops before writes.

Record the verdict and `validated_tip:` in the composite block. Apply verified deltas under Step 4.6, then commit tracked records. Reuse the matching verdict for that tip or proven metadata-only successors with identical active membership and review inputs.
A composite reaches `reviewed` only when every child's latest attempt is `accepted` or `cleaned` and composite validation passed on its tip.
On NEEDS WORK preserve the verdict and stop before publication or successors unless a fix sibling is approved. Recompute the remaining stack and use the normal child cycle from the current composite tip.
A fix sibling runs as the next child; composite validation then runs again on the new composite tip.

For `per-leaf` with v1 honor `composite-ready` and apply Dispatch before validation.
With policy off, for `per-leaf` only: When the closed subtask is the last child of a composite,
`/atomic-validation-close` triggers `/composite-validation` automatically. It runs on the current
branch — the tip already contains every child. Do not create a branch for the composite.
In multi-repository mode that is the current branch of the composite's one repository.

**4.5 Pull request** (only with `--allow-pr`, only when the subtask is `reviewed`).

In `per-composite` publish permanent units only. Before pushing, verify the complete
first-parent range, both parents of each accepted merge in order, the child's base
ancestry and the reviewed tip with every metadata successor. Compare the branch
point with the previous permanent tip, allowing only verified task metadata since
branching. For the first unit check the initial base on the integration branch's
first-parent history. Keep every child local with `pr: none`.
Reuse the pull request recorded in the composite block's `pr:`.
For any interrupted composite publication use the same authoritative lookup as for a stopped resume.
For a stopped composite resume, look up the authoritative result for the recorded
branch before any push and before creation. Recover a unique open draft only when
its head SHA and remote ref, base and canonical URL all match the same repository
and recorded branch identity. If URL bookkeeping already exists, verify the
original publication head rather than the later metadata-only commit. Record the
verified URL without pushing. Proceed to normal
publication only after an authoritative absence of a draft for that branch and a
fresh head check. Stop on a conflicting or uncertain result before hosted effects.

In `per-composite`, verify that the recorded PR base is the preceding permanent unit's branch
or the configured base for the first unit in Step 3 stack order. In `per-leaf`, verify the
preceding leaf's branch or the configured base for the first leaf. Reuse a shared branch's PR.
For a new publication, push the branch, then open a **draft** PR against the verified base.
Build the body per `contract-git-publication → ## Pull requests`, including
the stack position and the dependency warning. Record the canonical URL returned by
`gh pr view --json url` as `pr: https://github.com/OWNER/REPO/pull/N`. For a fix sharing
a branch, reuse that branch's existing PR and record the same URL. Track draft/ready
status in the report without adding it to the URL field.
For the verified delivery child, record the exact stage intent first. Use the existing push and draft creation commands
through the permitted route without requesting another workflow approval. Verify the
authoritative head and canonical URL before recording publication.
In multi-repository mode push and open the PR from the leaf's repository. Its base is
`next.base_branch` from Step 4.1 — the stack parent in the same repository or that
repository's base branch — never a branch of another repository. State the stack position
within that repository and add one line per cross-repository dependency, naming the other
repository, its branch and its PR URL (or "local branch"), per
`contract-git-repositories → ## Multi-repository runs`.

A subtask that is `blocked` or whose validation `failed` gets no PR.

**4.6 Shared state.** For a review return, verify its actual publication or qualified full-review
fallback under step 4.3 before accepting a transaction or applying any review delta. This applies
to helper and manual routes and every leaf, composite, plan, proposal, compression and knowledge
change; do not apply a review delta early through generic checkpoint handling.
Apply a verified composite blocker only through the stopped path in step 4.3.

Before applying changes from any report with a `Boundary:` field,
apply `contract-reports → ## Consuming reports`: inspect every complete `delta` block,
reject unterminated or elided blocks, and verify each evidence reference with the worker's
WORK_DIR and parent task directory. Failed or unavailable verification never proves
acceptance. Request the complete delta or reload/re-run unavailable evidence; preserve
existing TDD and review status gates without inferring completion from the report.
On the helper route, apply each accepted leaf checkpoint through its transaction only once;
Step 4.6 still verifies evidence and compresses state, satisfying `request` operations.
On the manual route, apply received deltas including the receiptless reports selected by
`contract-checkpoint-manual → ## Manual route`.
Apply accepted plan, composite and knowledge deltas per
`contract-orchestration-state → ## Shared-file discipline`; verify each progress block is intact.
Compress task state with `/compress-state --auto`. After all leaves are reviewed and pending integration, independent review and authorized publication are complete, run
`/execution-finalize` once to record Execution completion and collect batched proposals before
Task-level Validation. In this mode, retain batched proposals pending and report them
at delivery; apply none and request no new proposal choice. This named override is
registered in `contract-phases`. The Orchestrator delegates approved code work to an Implementer.

---

## Step 5 — Task-level validation

Run `/validation <task-directory>` on the stack tip. In multi-repository mode first
check out each repository's stack tip; validation then reads every repository through each
subtask's `working_dir:`, and the whole run passes or fails as one. Its children own issue
collection, fix creation/classification, fix execution and finalization; do not rerun those
steps separately afterward. Inside this invocation:

- `/validation-issues`: approve `critical`/`important`, defer `optional`, and record the split.
- `/atomic-validation-propose`: pass `--batch`; record proposals and apply nothing.
- `/validation-contract`: preserve the critical-failure gate; failed Invariant/Off-limits stops.
- `/spec-sync`: pass `--auto-mode` after validation checks; failed criteria remain defects.

## Step 6 — Fix-tasks

This is a callback **during Step 5**, not a second fix pass. `/validation-create-fixes` calls
`/validation-classify-fixes`: gate-qualified fixes share a branch/PR; others get dedicated branches.
The Orchestrator applies shared deltas and runs Step 4's Implementer/Validator/commit
handoffs for each group before `/validation-finalize`. Shared groups execute leaves sequentially
on their recorded branch; only dedicated groups create another branch. Use domain-named
`fix:` branches/messages and test-first commits under `contract-git-flow`. In multi-repository
mode each fix group belongs to one repository and its branch extends that repository's
stack from its tip; rerun `repo-set.py route` after the fix rows are added, so each fix
leaf carries `Repo` and `working_dir:` like any other leaf.

---

## Step 7 — Promote pull requests

Only with `--allow-pr`, after `/validation` completes with no unresolved critical
findings, finish and push all approved commits while the PRs are drafts. Append each
full SHA to the owning permanent block's `commits:`, including shared-branch fixes and metadata
commits. Preserve the recorded branch points and all earlier SHAs.
For `per-composite`, resolve the active stack again with `composite_stack.py`.
Keep child commits in their own blocks. Include only permanent branches in
`delivery_heads` and promote only canonical URLs from the verified candidates.

Keep a task-scoped evidence JSON file with `schema_version: 1`. Supply any intended
`knowledge_inventory` as project-relative `{path, kind}` entries, using the established
roadmap path for that project. If the last commit contains its own progress record,
record its full SHA separately in `delivery_heads` as `{repository, branch, head_sha}`
(repository name or `.`). This is for one final metadata-only commit per recorded branch.
Record all earlier commits in the progress blocks before it. Keep the evidence file
outside the delivery commits and retain it for Finalization.

Before marking any PR **ready for review**, resolve the bundled helper path from
`/finalization` → Guard as `FINALIZATION_HELPER` and run its read-only gate for the entire task.
This uses the helper directly and grants no finalization authorization.

```bash
python3 "$FINALIZATION_HELPER" pre-review "<task-directory>" \
  --root "<project-root>" --evidence "<evidence-json>"
```

Require exit zero and `status: ready`. The helper checks Validation, knowledge paths
and Git index, and compares each full ordered history with the current PR's
`headRefOid` and origin ref. A blocked result keeps remaining PRs as drafts. Report
the exact failing path or field and fix the evidence or delivery before retrying.
Promote in stack order per repository using the verified PR URLs. Run the gate
immediately before each promotion, including on resume. Already-ready open PRs
still participate in verification.
For the verified delivery child, use the existing push and promotion commands
through the permitted route with the accepted stage intent. Retain the pre-review gate.

---

## Step 8 — Final report

Report the spec/task/repo/base, final outcomes and delivered behavior. For each leaf or
fix group include status, branch, base and `base_commit`, commit hashes, tests and PR URL
(or local-only). Include contract/review results, deferred findings, proposals and open
questions. Mark hashes as pre-merge. List the required merge order and the dependency
warning: later PRs include predecessors. After squash/rebase integration, `/restack`
repairs remaining branches; the human chooses merge timing and strategy.
In multi-repository mode report one stack per repository with its base branch, the
cross-repository dependencies, and one integration order that respects both the stacks and
those dependencies (for example: backend stack first, then the frontend PRs that consume
it). State plainly that the repositories share no git history: a cross-repository
dependency is a merge and deployment order, not a git base. Use `/restack --repo <directory>`
per repository.

If blocked, report the exact checkpoint and resume command; never label it complete.
Report children, merge commits and branch disposition with retention reasons by composite.
Delete the composite journal after the Step 8 report when Execution is complete and every attempt is `cleaned`, after a record write that empties every `pending_commits` list.

---

## What this workflow never does

Never starts a repair attempt without an active repair policy, or beyond the slots `contract-repair` permits.

- Never merges a pull request, locally or via `gh`.
- Never pushes to the base branch.
- Never force-pushes — that lives only in `/restack`.
- Never deletes a branch except through the verified temporary child gate in Step 4.
- Never commits untracked consumer state without explicit user authorization; tracked `.ai/`
  knowledge and state follow repository policy.
- Never runs `git add -A`, `git reset --hard`, or `git clean`.
- Allows task numbers in Git metadata while keeping internal paths and tool attribution private.
- Never resolves a class-B ambiguity on the human's behalf.
- Verified delivery: route class-B questions to the parent at the batch gate or
  when discovered during execution. Preserve accepted RED and resume at the
  affected checkpoint after the parent records a scoped decision.
- Sequential route: Never runs subtasks in parallel.
- Never names a branch of another repository as a git or pull request base, never creates a
  git repository in a multi-repository project root, and never moves its files.

## Interruption recovery

Re-run `/spec-run <same-spec>` with the same flags. Step 0 reads `state.md`, reconciles the
recorded branches and commit hashes against the actual repository, and resumes at the first
incomplete subtask. Branch and commit state is recorded as it happens precisely so this is
possible — nothing is reconstructed after the fact.

In multi-repository mode the `--repo` flags may be omitted on resume: the recorded
`## Repositories` set is reused, and different flags stop the run. Every recorded checkpoint
is reconciled against its own repository, and the run resumes at the earliest unfinished
leaf of the shared order with both stacks and their dependencies intact.

After the owner merges the delivered branches into their intended integration branches,
suggest `/finalization <task-directory>` for separately invoked evidence-backed closure.
Do not invoke it, perform its cleanup or change this workflow's Validation/delivery endpoint.
