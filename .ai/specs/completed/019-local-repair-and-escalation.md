---
status: done
completed_task: 019-local-repair-and-escalation
completed_at: 2026-12-24
---

# 019. Bounded local repair after NEEDS WORK and explicit escalation

This revision defines repair for the sequential `/spec-run` path. Archived designs
in the Source and dated records are retained as provenance. C-10 defines current
interfaces with the sequential composite and parallel execution specifications.

## Source

- **Request.** Owner roadmap direction 8 of 2026-10-21, "local repair and escalation": opt-in
  bounded repair, preserved correct code and RED evidence, independent recheck, explicit
  escalation (`.ai/specs/README.md`, roadmap workstream 8). Original language: Russian. The original body is
  preserved below as a labelled faithful English translation; it is historical and
  non-normative. Every requirement and acceptance identifier of the original (REQ-01–REQ-09,
  AC-01–AC-05) is kept with its meaning restated under `## Requirements` and
  `## Acceptance Criteria`; new identifiers are appended. Three narrowings are deliberate and
  recorded: the economic comparison of original REQ-05 and §10 is owned by spec 012's scenario
  calculator, so this spec only reads the owner's start choice (A-09); a lost repair worker is
  never recreated inside the same attempt (A-14); and repair inside spec 23's scheduler is
  wired by spec 024 REQ-54 (N = 1) and spec 23 REQ-63 (N > 1) against this spec's C-5 and C-10 row 23, not by this spec's own files (A-21).
- **Refinement.** Rewritten in English on 2026-11-14 in an autonomous refinement under the
  owner's standing authorization for in-place replacement, against worktree revision
  `060ce6dbc7116002ac5e6cd47981cfd3c13d60ff`. Specs 014–16 were read in their refined state of
  the same day.

### Implementation review — 2026-11-06 (preserved verbatim)

- **Disposition:** Planned; existing stop/fix workflows delivered.
- **Verified source scope:** main at `23bded3d96d9c562d16eb7e90285414f4412ac79`; owner-authorized specification/state reconciliation on 2026-11-06.
- **Delivered evidence:** The default runner stops on NEEDS WORK and task validation can create and validate explicit fix tasks.
- **Outstanding scope and limits:** The opt-in bounded-local repair policy, persistent episode ledger, attempt reservation/recovery, and qualified escalation protocol are not delivered. Manual fix iterations do not prove the bounded policy.
- **Sources:** [`workflows/spec-run.md`](../../../workflows/spec-run.md), [`workflows/pv-create-fixes.md`](https://github.com/AlekseiChirkov/orchestrail/blob/23bded3d96d9c562d16eb7e90285414f4412ac79/workflows/pv-create-fixes.md), [`workflows/pv-execute-fixes.md`](https://github.com/AlekseiChirkov/orchestrail/blob/23bded3d96d9c562d16eb7e90285414f4412ac79/workflows/pv-execute-fixes.md).
- Existing requirement and acceptance identifiers remain binding. Source inspection and historical validation records do not constitute a fresh full-suite or deployed-environment certification.

### Change log of the original (preserved verbatim)

- 2026-11-06 — implementation/state reconciliation: Owner-authorized source review at `23bded3d96d9c562d16eb7e90285414f4412ac79`: record delivered scope, remaining obligations, and verification limits in the Implementation review above. Preserve requirement/acceptance identifiers and historical decisions; repair current local references where needed.

### Original text (translated from Russian; historical, non-normative)

**Title.** 17. Bounded local repairs and an explicit transition to a stronger model.

**1. Status and source contract.** Status: a future capability of direction 8 of the request of
2026-10-21. Basis of current behaviour: snapshot `8c2fa08c18115ffcf38a1798742c41e53a2c7461` of
2026-10-28, `workflows/spec-run.md`, `rules/orchestration.md` and the current atomic validation
cycle. Today `NEEDS WORK` keeps the branch, commits and findings and stops the sequential run.
The existing permitted task-level fixes and short bug fixes are separate paths; they do not mean
that the bounded cycle proposed here exists. The separate audit report mentioned by the sources
is absent from the snapshot and does not prove implementation. The new policy is enabled
explicitly and only after the decision to change the stop, recorded at implementation in an
architectural decision. Until then, and whenever the policy is absent, the previous stop applies.
This revision does not enable the new policy automatically.

**2. Goal and scope.** Preserve work that is already correct and repair specific local defects
from independent findings, limiting the number of attempts and checking each one again. On
uncertainty, a critical violation or no progress, move in time to a permitted stronger model or
stop for the owner's decision. In scope: classification, the repair contract, a durable attempt
counter, progress assessment, an availability/effort check, independent recheck and recovery.
Out of scope: widening scope without permission, automatic change of requirements, weakening
frozen tests, endless retries, bypassing external limits, new production money/time limits and
automatic external actions.

**3. Ownership and definitions.**

| Participant | Permitted action |
|---|---|
| Independent reviewer | Stable finding identifiers, reproducible evidence, severity and verdict |
| Orchestrator | Applying the approved policy, reserving attempts, handing over the repair, shared records and repository operations |
| Executor | The minimal sufficient repair within the permitted area, test evidence, returning the result |
| Arbiter/owner | Resolving questions that need interpretation or a change of the accepted contract under existing authority |

A **local repair** does not change the approved goal, AC, interface obligations or the forbidden
area. **Escalation** is execution by an explicitly permitted stronger model chosen by
suitability, or handing the decision to the owner. A higher price alone does not prove greater
suitability. An **episode** links a leaf task, its approved contract and a specific initial
failed check with all later attempts. A resume, a new process, a new file name or a new agent
does not create a new attempt budget. All real requests and responses stay in the shared result
line of 05.

**4. Requirements.**

- **REQ-01.** By default keep the stop on `NEEDS WORK`. An explicit policy, for example
  `--repair-policy bounded-local`, acts only after a recorded contract change. A standalone
  check without this policy still stops and shows the findings.
- **REQ-02.** Distinguish a local implementation defect, an insufficient/wrong test, missing
  context, an infrastructure failure, an architectural/contract divergence and a violation of
  the forbidden area/an invariant. Unclear intent, critical security/data integrity, the
  forbidden area, a weakened RED and an architecture conflict are not part of the autonomous
  cycle; the provided decision is required.
- **REQ-03.** For an eligible repair, issue a contract with finding identifiers, AC,
  reproduction/evidence, expected behaviour, bounded files/interfaces, the hash of the frozen
  tests and the mandatory checks. Preserve correct code; do not recreate the whole task without
  a permitted redesign. A reviewer's finding does not override the source specification.
- **REQ-04.** One episode allows at most one local attempt on the current model and at most one
  explicitly permitted attempt by a stronger model. Each gets an independent verdict. A repeat
  of the same defect, no progress, a new important violation, termination by the provider, or
  doubt about locality forbid further cheap attempts.
- **REQ-05.** Comparing local repair and strong execution relies only on usable 05/10 data on
  full execution, review, success/repair and escalation. Without such data a suitable
  conservative/strong path is kept; probabilities are not invented. A permitted strong model
  may be chosen immediately if the full expected result is preferable.
- **REQ-06.** Before escalation, check availability and the floors of 04, resolve a supported
  setting through 16, and store the requested/resolved/actual model separately. Give the new
  executor the sufficient source contract and unresolved findings. No permitted candidate means
  an explicit stop, not a hidden substitution.
- **REQ-07.** Keep the order of tests before the corresponding implementation, the immutability
  of the frozen RED and the provided procedure for authorizing test amendments. For a new
  behavioural case, add and commit a reproducing test before the fixing code. Repeat the
  affected commands and the independent check of 15 before closing.
- **REQ-08.** Keep the attempt/finding line and the last verified tree through messages of 13
  with a single writer of shared data. A resume does not reset the limit. Dependent leaves are
  blocked until independent acceptance; a final failure keeps branches, commits and findings.
- **REQ-09.** Account all repair, context, review and escalation work under 006, apply G1–G8,
  describe enabling, stop reasons, disabling and recovery. The attempt limit is a governance
  rule, not a money/time limit. A provider limit must not be bypassed by changing accounts.

**5. Eligibility: decision before reserving an attempt.**

| Class | Autonomous action with the policy enabled |
|---|---|
| An unambiguous local implementation defect inside the permitted contract | One local attempt with a specific reproduction is possible |
| Missing context whose answer exists in current sources | First obtain the context through 12/the arbiter; then reclassify, do not repair by guessing |
| An additional test is needed for an unchanged requirement | Allowed only with an existing right to add a test and the order test → commit → implementation |
| An existing frozen test is wrong or needs weakening | Stop for the established agreement on changing the test basis |
| Network/environment/tool failure without a proven code defect | Diagnose the infrastructure; do not rewrite code to hide the failure |
| Architectural divergence, ambiguous AC, change of a shared contract | Arbiter/owner under existing authority; not an autonomous local attempt |
| Critical security/data integrity, leaving the forbidden area, invariant violation | Stop; no new executions start until a decision |
| Provider limit/termination | Keep the state, stop explicitly; do not look for a workaround through accounts |

If a reviewer's finding contradicts the specification, the orchestrator does not declare the
specification wrong and does not repair code blindly. An independent clarification from the
source sources is obtained; changing intent belongs to the owner. If a risk cannot be
confidently classified as local, the stop/strong provided path applies, not an optimistic
classification.

**6. Repair contract and episode record.** The repair contract contains: `episode_id`,
`attempt_id`, `task_id`, `leaf_id`, `task_contract_hash`; the last independently checked tree,
the current actual tree and the 12 packet; the full set of open findings with stable
identifiers, severity, AC and source; the reproduction, expected behaviour and actual failure;
permitted/forbidden files, interfaces and constraints; the frozen test set and its hash, the
required new tests and the grounds for adding them; mandatory deterministic checks and the scope
of the independent check of 15; the permitted model/effort, the source of the permission and the
reasons for the choice; stop conditions, remaining slots and the expected next report. The
durable episode record additionally contains `policy_version`, the initial failed check, the
reservation/dispatch/completion of each attempt, previous and new tree hashes, independent
verdicts, the progress assessment and the terminal reason. These data are protected from
destructive compression. They complement the canonical statuses and introduce no competing task
status vocabulary. A finding identifier does not change merely because its text is reworded.
Equivalent findings are linked by a common basis, otherwise an agent could present a repeat of
an old error as new progress. Withdrawing a wrong finding has a separate independent
justification, not silent removal.

**7. Finite execution order.** (1) Receive an independent `NEEDS WORK`, keep the branch,
evidence and all findings; do not start a dependent task. (2) Check that an approved policy
exists; without it stop under the previous rule. (3) Classify the findings and check locality; a
hard stop condition ends the automatic path before a new execution. (4) Choose a permitted
strategy: use the remaining local attempt, skip it and move to an already permitted strong
model, or stop; cost data do not override quality floors. (5) **Before sending to the
executor**, durably reserve a specific slot with an `attempt_id` through the orchestrator; if
the write fails or the state is ambiguous, do not start the executor. (6) Send the repair
contract; a repeated transport delivery keeps the `attempt_id` and does not create a second
run; if it is unknown whether the run started, the slot counts as used until absence of
execution is confirmed. (7) Receive the actual tree, test evidence and the 13 message; reconcile
the contract, scope and frozen tests; do not accept a result only because the executor says
"fixed". (8) Run the affected checks and an independent recheck under 017; every actually
executed attempt gets its own verdict, even if execution was interrupted or produced no useful
change. (9) If everything is accepted, close the episode and only then permit dependent
progress; on failure determine progress and the next permitted step from the remaining slots.
(10) After a failed strong attempt, stop. A new important finding forbids a further cheap
attempt and requires reclassification: an already permitted escalation is possible only if the
task is still unambiguously local and no hard stop is violated. A critical finding, an unknown
effect or no permitted candidate end the automatic path.

*What counts as an attempt and as progress.* An attempt starts with the real handover of work
to the executor, not with receiving its successful answer. An executor failure/timeout does not
return the slot automatically. A provably unsent request may be marked cancelled with a reason;
this does not erase the reservation record. Paid diagnostic and review requests are accounted
under 006 whether or not they occupy a repair slot. Progress is the independent confirmation that
specific earlier findings are eliminated while the other obligations are kept and no new
important defect appears. Changed line counts, a new commit and an optimistic executor report
are not progress. Partial progress does not allow a second local attempt: the local slot is
still one.

**8. Protection against resetting the limit.** Within the unchanged contract of one leaf task, a
restarted run, process recovery, a change of executor, clearing session context and a new
episode name give no additional slots. The orchestrator looks for the existing line by task,
contract and initial failure and continues it. New work after the limit is exhausted is allowed
only as an explicit owner decision to change the policy, the contract of a new task, or a
permitted replanning. The decision references the earlier episode, explains the new scope and
keeps the earlier costs/failures in the shared result. Creating a technically new identifier
without such a decision is forbidden. Reserving two attempts of one leaf in parallel is not
allowed. In 23, isolated leaves may have their own episodes, but a shared critical defect stops
new dispatches and requires a shared decision. The limit of one leaf is not used to create
uncontrolled copies of the same error.

**9. Test order and preserving correct work.** If existing frozen tests already reproduce the
local defect, no repeated empty test commit is created: the earlier evidence is kept and the
corresponding repair is made with a recheck. If a new test is needed, it first demonstrates the
violation of the unchanged requirement and is committed before the corresponding code. The
executor does not weaken expectations to get a green result. The existing justified exemption
`test-level: none` / `atomic-tests: n-a` is kept for eligible tasks without applicable tests; it
is not assigned retroactively to hide an error, does not create a false RED and does not cancel
the independent content/structural check. The `atomic-tests: pinned` mode and the compatibility
of historical blocks already started without `atomic-tests` are also kept under the canonical
contract. Passing characterization tests are not described as a failing RED and past evidence is
not invented. This does not exempt a new behavioural repair from an applicable reproducing test
before the corresponding code; the basis is chosen by the real kind of repair, not to bypass the
check. Handing over to a stronger model includes the full sufficient source contract, the actual
code, the tests and the unresolved findings. It does not mean rewriting the whole solution.
Already verified correct parts are kept unless the repair is proven to affect them; changing the
overall architecture needs a separate decision.

**10. Economic decision without invented probabilities.** The full comparison is made under
05/10 with the same acceptance criterion. In a simplified scheme: expected chain cost = initial
execution and review + P(local repair) × cost of local repair with review + P(local repair) ×
P(escalation | local repair) × cost of escalation with review + other explicitly accounted
costs. Conditional probabilities are not multiplied as independent without grounds. Real missed
defects, failed final results and accepted results are accounted by the canonical 05/10 method;
this formula does not replace it. A synthetic example only to check the arithmetic: initial
execution and review cost 16 units; local repair with review 16; the probability that it is
needed 0.6; the conditional probability of a later escalation 0.5; escalation with review 30.
Then the chain costs `16 + 0.6 × 16 + 0.6 × 0.5 × 30 = 34.6`, while strong execution right away
costs 30 at the same assumed quality. The example shows that a cheap start can be unprofitable,
but it is not a project measurement or proof of the stated probabilities. Without usable
calibration the probability/cost fields stay unknown. The choice is made by conservative
suitability and risk, not by an invented saving percentage.

**11. Resume and stops.**

| Event | Action |
|---|---|
| Interrupted before dispatch after reservation | Confirm that nothing was sent; keep the cancellation or continue the same slot |
| Unknown whether the run started | Do not send again automatically; recover the facts; the slot counts as used for now |
| A duplicate result arrived | Apply once by `attempt_id/event_id` through 13 |
| The contract or test basis changed | Invalidate the old packet, stop for a permitted amendment |
| An earlier finding repeated | No new local attempt; a possible already permitted escalation or a stop |
| A new important violation | Stop cheap retries, reclassify; escalation only with eligibility kept and a permission already given |
| A new critical violation | Stop the automatic path and hand over the full evidence |
| The strong model is unavailable | Keep the result and stop explicitly; do not substitute the model |
| The policy is disabled during an episode | Start no new attempts; finish collecting the current evidence and keep the previous stop |
| The limit is exhausted | Keep the whole line and return the specific unresolved result to the owner |

**12. Acceptance criteria.**

- AC-01 (`REQ-01`, `REQ-02`). Without the policy and in a standalone check the stop is kept.
  Local defects go through classification; critical, architectural, forbidden and frozen-test
  cases require the provided decision.
- AC-02 (`REQ-03`, `REQ-07`). The minimal sufficient area is repaired; correct code and frozen
  tests are kept. A new test precedes the implementation; an earlier sufficient test does not
  produce an empty test commit. Closing without an independent recheck is impossible.
- AC-03 (`REQ-04`, `REQ-08`). Repeated/non-progressing findings, a restart, a new agent, a
  duplicate event and a new technical episode label do not bypass the limit of one local and one
  permitted escalated attempt. The slot is reserved before dispatch; a dependent task does not
  start on an unaccepted result.
- AC-04 (`REQ-05`, `REQ-06`). Synthetic arithmetic shows choosing immediate strong execution
  when the full chain cost is higher. Without data the conservative path is kept. An unavailable
  model, an unsupported setting and a missing permission stop the escalation explicitly.
- AC-05 (`REQ-09`). Reports keep all executions, context, reviews, escalation, model identity
  and final findings. Disabling, interrupted dispatch and recovery are checked. Offline checks
  start no paid models and introduce no production money/time limit.

Traceability: `REQ-01–02 → AC-01`; `REQ-03,07 → AC-02`; `REQ-04,08 → AC-03`;
`REQ-05–06 → AC-04`; `REQ-09 → AC-05`.

**13. Introduction and readiness.** (1) Record the decision on the exception from the current
stop and leave the policy off by default. (2) Introduce the durable episode/slot line and
synthetic interruption scenarios before any automatic run. (3) Implement classification and the
repair contract, then bounded transitions, the test order and the independent recheck. (4)
Connect 04/16 for the permitted configuration, 12/13 for context/checkpoints and 05 for full
attribution. (5) Check disabling, no available strong model, limit exhaustion and no reset on
resume. Dependencies: 04, 06, 10, 13, 15, 16; the context contracts of 12 are used. G1–G8 are
mandatory, see the [guide](../README.md#shared-acceptance-gates). One local retry is a conservative
initial decision, not a proven optimum. Changing the limit, the initial policy or quality needs
an explicit decision and a separate evaluation, not a technical restart.

## Context & Problem

The original baseline was `a91f627`. Active anchors below refer to `e6330db5`. The roadmap calls for optional bounded repair of
one leaf while preserving verified work, with an independent recheck and explicit escalation
(`.ai/specs/README.md:71`).

1. **Default stop and resume.** Sequential `/spec-run` keeps a failed leaf open, records
   findings, preserves the branch and commits, and stops at step 4.3
   (`workflows/spec-run.md:1110-1121`). It bars N+1 before N is `reviewed` and sends a resumed
   `done` leaf back to validation (`workflows/spec-run.md:748-754`). A resumed failed
   atomic validation requires repaired implementation and a fresh `/atomic-validation-check`
   (`workflows/atomic-validation.md:107-114`). A standalone NEEDS WORK records
   `atomic-validation: failed`, reports findings and stops before proposals or close
   (`workflows/atomic-validation-check.md:208-233`).
2. **Other fix paths.** Composite integration failures use D8 fix siblings
   (`workflows/composite-validation.md:295-335`). Task-level validation creates and executes
   approved fix-task leaves (`workflows/validation-create-fixes.md:45-105`,
   `workflows/validation-execute-fixes.md:31-49`). Quick `/bugfix` reproduces and fixes inline
   (`workflows/bugfix.md:108-135`). These entry points have distinct contracts.
3. **Authority.** The Orchestrator owns Git, sequencing and shared-file writes. The Validator
   receives task, tests and diff independently. Workers write only their own progress block,
   code and tests, and return shared-file deltas
   (`rules/contract-orchestration-roles.md:21-83`, `rules/contract-orchestration-state.md:6-24`). The Arbiter supplies cited context,
   and the owner decides missing intent. Existing class-B, guard, git-rail and worker-blocker
   stops still apply (`rules/protocol-orchestration-escalation.md:6-60`). Git preflight stops on
   tracked changes and allows untracked files (`rules/contract-git-branches.md:16-24`).
4. **Test evidence.** RED requires observed failure for the expected reason. The rules govern
   characterization, GREEN freeze, permitted additions and missing dependencies
   (`rules/contract-tdd-tests.md:36-50`, `rules/contract-tdd-characterization.md:6-24`, `rules/contract-tdd-green.md:6-25`). The test step writes a RED
   digest in every mode (`workflows/atomic-execution-tests.md:262-270`). Git separates
   test and implementation commits and restricts staging to intended paths and permitted
   bookkeeping (`rules/contract-git-commits.md:6-22`, `rules/contract-git-commits.md:65-70`).
5. **Permission and identity.** The existing resolver evaluates actual invocation support
   and restrictions. It stops on unavailable spawning, requires authorization and eligibility
   for a fallback from an explicit model, and keeps actual identity unknown until matching
   execution evidence exists (`workflows/spec-run.md:437-475`,
   `rules/contract-model-selection.md:75-90`). Independent Validators use ordinary default-role
   dispatch under current permissions (`workflows/spec-run.md:445-449`).
6. **Instruction delivery.** The integrated naming evidence records the rule owners and
   moved headings (`docs/audits/2026-11-25-rule-migration-map.md:13-34`, `:55-79`,
   `:340-357`). Active files include the `/spec-run` autonomy and limited overrides
   (`rules/contract-phase-control.md:25-44`) and protected section contract
   (`rules/contract-state-files.md:10-32`). The engine discovers canonical rule and workflow
   files (`scripts/deploy-skills.py:559-589`). The frozen validator checks workflow
   discoverability and shared-write discipline (`scripts/validate-contracts.sh:2138-2143`,
   `:2316-2324`). New feature checks use a standalone suite under ADR-0019 Decision 3
   (`.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-80`).
7. **Peer contracts.** Spec 015 supplies write-once persistence and dispatch lineage.
   Spec 014 supplies fresh role packets. Spec 016 owns bounded output and integrity.
   Spec 017 owns publication, independent recheck, finding identity and outcomes. Spec 005
   owns model eligibility, spec 018 owns effort decisions, and archived spec 012 owns
   offline evaluation and economics. C-10 pins each consumed or exposed interface.
   Spec 024 owns its sequential composite integration and spec 027 owns any future
   concurrent adaptation, as specified in C-10.

A reproducible local defect can stop the stack even when its correction fits entirely within
the leaf's permitted files. Existing dispatch and review evidence does not decide whether that
correction is eligible, how many attempts remain, or whether escalation was authorized.

## Goal

Let an owner opt in, per `/spec-run` invocation, to a bounded repair of a leaf that the
independent Validator returned as NEEDS WORK: the Validator classifies each finding, a
read-only helper decides eligibility deterministically and conservatively, the Orchestrator
durably reserves at most one local attempt and, only when the owner authorized it in advance,
at most one escalated attempt per episode, a fresh Implementer repairs only the leaf's own files
test-first without touching any frozen test, and a fresh Validator rechecks the result as a
spec 017 review — so that correct code and RED evidence are preserved, every attempt is recorded
and never reset, every escalation is explicit and goes through the existing model and effort
resolution, and every case the policy does not cover ends at today's NEEDS WORK stop. Without
the opt-in, behaviour is exactly today's.

## Scope

1. An opt-in `/spec-run` flag `--repair-policy bounded-local`, a disable switch and an optional
   owner policy file that authorizes escalation (DM-5).
2. Repair classification of findings by the Validator (DM-6) and a deterministic eligibility
   decision with conservative overrides (DM-7).
3. The repair episode ledger: a protected append-only `## Repair Episodes` section in the task
   `state.md` (DM-3) and write-once records under `<task>/repairs/` (DM-1).
4. The repair contract as the durable reservation of an attempt (DM-8), attempt limits, and
   reset protection.
5. A new atomic workflow for one repair attempt (`/atomic-execution-repair`, C-6) and its stage checks (DM-9).
6. Outcome and progress judgement after the independent recheck (DM-10, DM-16) and the next
   permitted step.
7. Escalation resolution through spec 005's model resolution and spec 018's effort escalation
   input (C-8).
8. Resume and recovery (`status`, DM-11), cancellation, owner decisions to reopen or cancel
   (DM-4).
9. A read-only standard-library helper `scripts/repair-episode.py` (C-1), an on-demand rule
   `rules/contract-repair.md` (C-4), edits to `/spec-run`, `/atomic-validation-check`, the orchestration,
   TDD, globals and reference rules (C-7), the standalone acceptance suite
   `scripts/check-repair-episode.py` (C-11), documentation, an ignore rule, vocabulary and an ADR.
10. The contracts exposed to specs 006, 012, 024, 027 and 020 and consumed from 005 and 013–018
    (C-10).

## Out of Scope

- Repair of composite integration failures (D8 fix siblings stay as they are), of task-level
  validation issues (fix-tasks stay as they are), of quick-tier tasks and of `/bugfix`.
- Repair outside `/spec-run`: standalone `/atomic-validation`, `/atomic-validation-check`,
  `/execution` and `/execution-execute` keep today's NEEDS WORK stop. The former
  single-session workflow has been retired.
- Parallel admission, isolation, capacity, claims, scheduling, broad-stop orchestration,
  candidate integration and scheduler recovery (spec 027). This delivery covers the
  existing sequential `/spec-run` path. Spec 024 owns its separate sequential composite
  caller and its integration rules.
- Defining review coverage, evidence reuse, finding identity, review records or the recheck
  scope (spec 017); closing a finding (only a spec 017 review gives outcomes).
- The effort policy itself and model eligibility (specs 018 and 005); a model or effort that the
  owner did not declare; any automatic choice of the escalation target.
- Economic modelling, probabilities, savings and comparative evaluation (spec 012's calculator
  and goldens); a production money or time limit; timeouts on workers or checks (ADR-0020).
- Changing the definitions of DONE/NEEDS WORK, severities, status vocabularies, test-first
  order, the RED/pinned/`n-a` rules, git rails, the batch gate or the Arbiter's authority.
- Amending frozen tests inside a repair, recreating a lost repair worker within its attempt,
  more than one local and one escalated attempt per episode, automatic reopening of a closed
  episode.
- Changing `scripts/validate-contracts.sh` or any file under `tests/` except the exact REQ-68 digest updates; new run-log events,
  fields or markers; spec 006 records.
- The state tool of spec 009.

## Actors & Roles

| Actor | Allowed actions | Forbidden |
|---|---|---|
| Owner | Passes `--repair-policy bounded-local`; sets `ORCHESTRAIL_REPAIR_POLICY=off`; writes the policy file (DM-5); writes reopen and cancel decision lines (DM-4); resolves stops | — |
| Orchestrator (`/spec-run`) | Runs the helper; saves its records; appends ledger lines; resolves model and effort; asks the Arbiter; builds packets; spawns repair Implementers and Validators; commits; writes git fields and plan rows; decides stops | Writing code or tests; editing records; reserving beyond the helper's output; dispatching without a saved reservation |
| Validator | Runs the spec 017 review as today; under an active policy writes the classification draft (DM-6) in `<task>/repairs/drafts/` | Reading the Implementer's reasoning or report; writing ledger lines or records |
| Repair Implementer | Runs `/atomic-execution-repair` with one contract; writes new test files, edits allowed paths, returns its leaf-block writes as DM-23 deltas when tracked | Running git; editing frozen tests, the description, `state.md` outside its block, `plan.md`, other leaves; creating non-test files |
| Arbiter | Answers class-A questions of `missing-context` findings with a citation | Deciding eligibility, intent or a test-basis change |
| `scripts/repair-episode.py` | Reads the task directory, the knowledge root, spec 017 records and the repository through read-only git; prints one JSON document | Writing any file; starting a model or a network connection |
| `scripts/check-repair-episode.py` | Acceptance suite in disposable fixtures | Touching the real home or this repository's `.git` |

## Terminology

| Term | Definition | Source |
|---|---|---|
| Repair policy | The opt-in behaviour `bounded-local`, version 1, active for one `/spec-run` invocation (REQ-10) | Original REQ-01 |
| Active policy | The flag is given, the switch is unset, empty or `on`, `version` succeeds, and an existing policy file passes validation | This spec |
| Policy file | The optional owner file DM-5; it authorizes escalation and chooses the start slot | Original REQ-05, REQ-06 |
| Episode | The record of repairing one leaf from one initial NEEDS WORK review record under one contract digest, with all its attempts; id `<leaf_id>.E<n>` (DM-2) | Original §3 |
| Repair attempt | One reserved dispatch of a fresh repair Implementer with one contract; id `<episode_id>.A<m>`. Its `attempt_id` is not a spec 015 `attempt_id` (`<leaf>.<role>.<n>`), but the spawn of the repair Implementer is a spec 015 attempt, recorded as spec 015 specifies (role `implementer`, `supersedes` lineage through its `attempt` number), and is separate from a spec 027 candidate execution | Original §7; `.ai/specs/completed/015-orchestrator-overhead.md` DM-2 |
| Slot | `local` (the model and effort the leaf's Implementer resolves today) or `escalated` (the owner-declared escalation); limit 1 each per episode | Original REQ-04 |
| Reservation | Saving an attempt's repair contract and appending its `reserved` ledger line, both before the spawn | Original §7 step 5 |
| Repair contract | The write-once record DM-8 given to the repair Implementer | Original §6 |
| Classification | The Validator's per-finding repair class and reproduction (DM-6) plus the helper's deterministic overrides (DM-7) | Original REQ-02, §5 |
| Repair class | `local-defect`, `test-missing`, `missing-context`, `test-basis`, `infrastructure`, `contract-divergence`, `hard-stop` (DM-6) | Original §5 |
| Eligible | Every open finding has an eligible class and a valid reproduction, and no episode-level reason applies (DM-7) | Original §5 |
| Repair escalation | A repair attempt in the `escalated` slot, with the owner-declared model and/or effort applied exactly; or, when that is impossible, the stop that hands the decision to the owner | Original §3 |
| Frozen test set | The paths of every `test`-type commit recorded for the leaf, with their current digests (DM-14) | `rules/contract-tdd-green.md:6-25` |
| Allowed paths | The paths a repair may modify (DM-15) | Original REQ-03 |
| Outcome | The result of one attempt (DM-10) | This spec |
| Progress | `resolved`, `progress`, `no-progress` or `regression` from the recheck record (DM-16) | Original §7 |
| Terminal | The reason an episode closed (DM-3) | Original §6 |
| Recheck | The spec 017 leaf review of the tree an attempt produced | `.ai/specs/completed/017-scoped-verification.md` DM-5 and Terminology "Finding-led recheck" |
| Finding, outcome (`resolved` …), `same_as`, review record, DM-8 notes entry | As spec 017 defines them | `.ai/specs/completed/017-scoped-verification.md` DM-5, DM-7, DM-7a, DM-8 |
| Canonical JSON, self-digest | As spec 015 defines them | `.ai/specs/completed/015-orchestrator-overhead.md` Data Model introduction |
| Leaf, RED, Pinned, `n-a`, Orchestrator, Implementer, Validator, Arbiter, Class A/B | As defined | `.ai/principles/domain.md` vocabulary |

Rejected synonyms: "retry" for a repair attempt (a retry suggests unbounded repetition);
"fix-task" for a repair (fix-tasks are separate leaves); "attempt" alone where a spec 015 or
spec 027 candidate execution could be meant; "stronger model" as a proven property (the owner declares the
escalation; strength is not established here); "budget" for slots.

## Requirements

The implementation uses the canonical names shipped by archived spec 011. Applicable
spec 013 `loads:` metadata and rule limits follow C-4 and C-7. "THE helper" is
`scripts/repair-episode.py`.

### Previous identifiers, restated

- **REQ-01 Default stop.** IF `/spec-run` runs without `--repair-policy bounded-local`, or with
  `ORCHESTRAIL_REPAIR_POLICY` disabling it (REQ-11), or the helper's `version` does not exit 0, THEN THE
  Orchestrator SHALL handle a leaf NEEDS WORK exactly as `workflows/spec-run.md:1119-1121` does
  today and SHALL invoke only the optional `version` and the REQ-83 recovery probe, append no ledger line and
  instruct no Validator to classify. The read-only recovery fence in REQ-83 applies to
  repair checkpoints that already exist.
- **REQ-02 Classification.** WHILE the policy is active, WHEN a leaf review publishes a spec 017
  record with verdict NEEDS WORK, THE Validator SHALL write a DM-6 draft that gives every finding
  of that record with status `open` exactly one repair class and one reproduction.
- **REQ-03 Repair contract.** WHEN the Orchestrator reserves an attempt, THE helper SHALL print a
  DM-8 contract containing every DM-8 field, derived only from the ledger, the classification
  record, the review record, the leaf block, the description, the repository and the
  resolution inputs given on the command line.
- **REQ-04 Attempt limits.** IF a reservation would give an episode a second non-cancelled
  attempt in the same slot, or a `local` attempt after a non-cancelled `escalated` attempt, or if
  the episode has an attempt with a `RESERVED` line and neither an `OUTCOME` nor a `CANCELLED`
  line, THEN `reserve` SHALL refuse under C-5's slot-selection rules.
- **REQ-05 Start without invented numbers.** THE helper SHALL take the first slot of an episode
  from the policy file's `start` value, or `local` when no policy file is given (an invalid file
  stops the run, REQ-13), and SHALL
  hold and print no probability, cost, saving or duration field.
- **REQ-06 Escalation resolution.** WHEN the Orchestrator prepares an `escalated` reservation,
  THE Orchestrator SHALL apply every component the policy file declares for the current harness
  through C-8, and IF any declared component does not resolve or none is effective (C-8 steps 3–4),
  THEN it SHALL close the episode with terminal `escalation-unavailable` and stop without spawning.
- **REQ-07 Test-first inside a repair.** WHEN a repair needs a new test (reproduction `new-test`
  or `coverage`), THE repair Implementer SHALL write it in new files and observe it before any
  change to allowed paths, and THE Orchestrator SHALL commit those files as a `test:` commit
  before the `fix:` commit.
- **REQ-08 Durable lineage.** THE Orchestrator SHALL append each ledger line only after the
  helper printed it and its record (if any) was saved, SHALL derive every limit from the ledger
  alone, and SHALL start no leaf that depends on the repaired leaf before the episode closes
  `accepted` or `resolved-outside`.
- **REQ-09 Attribution and rollback.** WHEN an episode closes, THE Orchestrator SHALL report one
  line per attempt and one line for the episode in the C-5 report form, naming slot, requested
  and resolved model, effort decision key, outcome, progress, review sequence and terminal.

### Activation

- **REQ-10 Flag.** WHEN `/spec-run` is invoked with `--repair-policy <value>` and `<value>` is not
  `bounded-local`, THE Orchestrator SHALL stop in its Guard with the C-9 `repair-policy-unknown`
  message before any write.
- **REQ-11 Disable switch.** WHERE `ORCHESTRAIL_REPAIR_POLICY` is set to a value other than the empty
  string or `on` (documented value `off`; the rule of spec 014 REQ-32), THE Orchestrator SHALL
  treat the policy as inactive for the whole run and report "repair policy disabled by
  ORCHESTRAIL_REPAIR_POLICY=<value>" once.
- **REQ-12 Helper probe.** WHEN Step 0 resolves the task and the flag is given, THE Orchestrator
  SHALL run `version` once; IF it does not exit 0, THEN it SHALL treat the policy as inactive and
  report "repair policy unavailable: <cause>" once.
- **REQ-13 Policy file check.** WHEN the policy would be active and the DM-5 path names an
  existing file, THE Orchestrator SHALL run `check-policy` before any write, and IF it exits 1,
  THEN SHALL stop with the C-9 `repair-policy-invalid` message.
- **REQ-14 Dry run.** WHILE `/spec-run` runs with `--dry-run`, THE Orchestrator SHALL report the
  resolved policy state (active, inactive with cause, or invalid) and SHALL append no ledger line
  and save no record.
- **REQ-15 Scope of application.** WHILE the policy is active, THE Orchestrator SHALL apply the
  repair loop only to a NEEDS WORK verdict of a leaf validated through `/spec-run` step 4.3 —
  including fix-task leaves executed through step 6 and children of composites run in the stack
  — and SHALL keep the existing behaviour for composite integration verdicts.

### Opening and classification

- **REQ-16 Opening.** WHEN a leaf review returns NEEDS WORK under an active policy and `status`
  reports `open`, THE Orchestrator SHALL run `open` with the record named by the leaf's last
  spec 017 DM-8 entry for step `check`, and append the printed `opened` line.
- **REQ-17 Review record required.** IF the leaf's last DM-8 entry for step `check` is a `none`
  entry, is absent, or names a file whose SHA-256 differs from the entry, or the record fails
  DM-7's review checks, THEN `open` SHALL exit 1 with `review-unavailable` or `review-invalid`,
  and THE Orchestrator SHALL stop with today's NEEDS WORK stop and that reason.
- **REQ-18 One open episode.** IF an episode of the leaf is open, THEN `open` SHALL exit 1 with
  `episode-open`.
- **REQ-19 Reopen decision.** IF the leaf's latest closed episode has a terminal other than
  `accepted` or `resolved-outside` and the same contract digest as the new record, THEN `open`
  SHALL exit 1 with `reopen-required` unless a valid DM-4 `repair-reopen` line names that episode.
- **REQ-20 Classification record.** WHEN `classify` runs, THE helper SHALL validate the draft
  against DM-6, apply the DM-7 overrides, print the DM-7 record with `eligible` and `reasons`,
  and print the `classified` line.
- **REQ-21 Draft missing or invalid.** IF the draft is absent, does not parse, names another
  record, omits or repeats an open finding, or uses a value outside DM-6, THEN `classify` SHALL
  print a record with `eligible: false` and reason `draft-invalid` and exit 0.
- **REQ-22 Conservative overrides.** WHEN `classify` evaluates a finding, THE helper SHALL take as
  effective class the more restrictive of the Validator's class and every DM-7 override that
  applies, using the DM-7 restriction order.
- **REQ-23 Unlinked obligations.** IF an obligation of the record has state `failed` or
  `unverified` and no finding with status `open` lists it, THEN `classify` SHALL set
  `eligible: false` with reason `unlinked-obligation`.
- **REQ-24 Owner-decision findings.** IF the record contains a finding with status
  `owner-decision`, THEN `classify` SHALL set `eligible: false` with reason
  `owner-decision-pending`.
- **REQ-25 Reproduction validity.** IF a finding's reproduction kind is not permitted for its
  class and the leaf's test mode by DM-6, or names a frozen test or check that DM-6 requires and
  that does not exist, THEN `classify` SHALL set `eligible: false` with reason
  `reproduction-invalid`.
- **REQ-26 Ineligible close.** WHEN a classification record has `eligible: false`, THE helper
  SHALL print a `close_line` with terminal `ineligible` and the first reason as detail, and THE
  Orchestrator SHALL append it after the `classified` line and stop with today's NEEDS WORK stop.
- **REQ-27 Missing context.** WHEN an eligible classification contains `missing-context`
  findings, THE Orchestrator SHALL send each finding's `question` to the Arbiter before
  reserving, and pass every cited answer to `reserve` in a DM-8 `context_answers` file.
- **REQ-28 Uncited answer.** IF the Arbiter's answer to a `missing-context` question has no
  citation, THEN THE Orchestrator SHALL record the question in `## Open Questions (batch)` under
  `rules/protocol-orchestration-escalation.md:49-59`, close the episode `ineligible` with detail
  `intent-unresolved`, and stop.

### Reservation and dispatch

- **REQ-29 Resolution before reservation.** WHEN an attempt is to be reserved, THE Orchestrator
  SHALL resolve its model and effort (C-8) and build its spec 014 packet before running `reserve`.
- **REQ-30 Reservation before spawn.** THE Orchestrator SHALL spawn a repair Implementer only
  after the attempt's contract file is saved with result `saved` (or `duplicate` while no
  `RESERVED` line names the attempt) and its `reserved` line is appended.
- **REQ-31 Save failure.** IF saving a helper record ends with `conflict` or `link-failed`, THEN
  THE Orchestrator SHALL append no line for it, spawn nothing, and stop with the C-9
  `repair-save-failed` message.
- **REQ-32 Dispatched line.** WHEN the spawn call for a reserved attempt returns an affirmative acknowledgement that one worker started, THE Orchestrator SHALL append
  the helper's `dispatched` line before processing that worker's output.
- **REQ-33 Refused spawn.** IF the harness gives definite evidence it started no worker and reports an ordinary dispatch
  refusal (excluding permission denials and provider limits), THEN THE Orchestrator SHALL run `cancel --reason spawn-refused`,
  append its line, and IF the slot then holds two `spawn-refused` cancellations, SHALL run `close`
  (terminal `stopped`, detail `dispatch-refused`) instead of reserving again. WHEN the refusal
  names spec 018's effort parameter or value, THE Orchestrator SHALL use the full spec
  018 C-4 step 7 transition for the effort side of that refusal and admit any retry
  only through this spec's cancellation and slot gates.
- **REQ-34 Unknown dispatch.** IF `status` finds an attempt with a `reserved` line and neither a
  `dispatched` nor a `cancelled` line, THEN THE helper SHALL report next action `stop` with detail
  `dispatch-unknown` unless a DM-4 `repair-cancel` line names that attempt, in which case it SHALL
  report next action `cancel`. The Orchestrator may reconstruct the dispatch line only
  from a positive matching launch acknowledgement, under C-5 and DM-19.
- **REQ-35 Plan row.** WHEN an attempt's `reserved` line has been appended and the leaf's plan row
  status is `blocked`, THE Orchestrator SHALL set it to `done` before saving the spec 015 attempt
  record for the repair Implementer and before the spawn.
- **REQ-36 Spawn inputs.** WHEN the Orchestrator spawns a repair Implementer, THE Orchestrator SHALL
  give it exactly the description path, `WORK_DIR`, the branch, the contract path, the packet path
  when one was built, and the instruction of C-5 step 9, and no transcript, report or reasoning of
  any earlier worker.

### The repair attempt

- **REQ-37 Guard.** IF `/atomic-execution-repair` is invoked when the leaf block is not
  `atomic-execution: complete` with `atomic-validation: failed`, or the contract is missing, of
  another leaf, or its `description.sha256` differs from the description's current SHA-256, THEN
  THE workflow SHALL stop with blocker `contract-mismatch` and change nothing.
- **REQ-38 Reproduce first.** WHEN `/atomic-execution-repair` starts, THE workflow SHALL observe every
  finding's reproduction (C-6 step 2) before editing any allowed path.
- **REQ-39 RED pause.** WHEN `/atomic-execution-repair` wrote new test files, THE workflow SHALL report the RED
  form and wait; WHEN it wrote none, THE workflow SHALL continue without a RED report.
- **REQ-40 Stage check.** WHEN a repair Implementer returns a RED or GREEN report, THE Orchestrator
  SHALL run `check --stage red` or `check --stage green` and, only when it exits 0 with no violation,
  commit its `stage_paths` plus the tracked bookkeeping paths inside the task directory or `AI_DIR`
  that the repository's tracking policy allows (`rules/contract-git-commits.md:65-70`), and no other path.
- **REQ-41 Scope.** IF at stage `green` a dirty path lies outside the contract's allowed paths or
  is a new file, or at stage `red` a dirty path is a tracked file or a frozen test path, THEN
  `check` SHALL report violation `scope-exceeded`.
- **REQ-42 Frozen tests.** IF any frozen test path's current SHA-256 differs from the contract, or
  a test file committed at this attempt's stage `red` changed after that commit, THEN `check` and
  `outcome` SHALL report violation `frozen-tests-changed`.
- **REQ-43 Contract change.** IF the description's SHA-256 or the `## Solution Design` section
  digest differs from the contract, or the recheck record's `contract.contract_digest` differs
  from the episode's, THEN `check` and `outcome` SHALL report violation `contract-changed`.
- **REQ-44 Worker blockers.** WHEN the repair Implementer meets a C-6 blocker condition, THE
  workflow SHALL stop, report the blocker code from the `Repair blockers:` line, and leave
  allowed paths as they are.
- **REQ-45 Infrastructure outcomes.** IF a command run by the repair Implementer ends with spec 016
  DM-3 kind `launch-error`, `timeout`, `interrupted` or `signal` (kind `exit` is a failing test or
  check, never an infrastructure blocker), or without a known outcome, THEN THE
  workflow SHALL report blocker `infrastructure` or `evidence-gap` and SHALL change no code to make
  the command pass.
- **REQ-46 Notes entries.** WHEN `/atomic-execution-repair` observes its reproduction and when it completes
  verification, THE workflow SHALL append the DM-13 `tdd: repair red` and `tdd: repair green`
  entries to its own leaf block with spec 014's append rule (return it as a delta in the
  tracked DM-23 route), keeping `atomic-tests:`,
  `atomic-execution: complete` and `atomic-validation: failed` unchanged.

### Recheck, outcome and next step

- **REQ-47 Recheck.** WHEN a completed attempt produced any `test:` or `fix:` commit and passes its applicable
  stage checks, or `outcome` exits 1 `review-required` for confirmed ended work that left commits, THE Orchestrator SHALL run the independent
  check through the durable validation handoff in C-5 and DM-20. The recheck is an ordinary spec 017 leaf review (spec 017
  C-6 row 019): its prior is the record the attempt answered, finding-led eligibility and outcomes follow spec 017 DM-5 and R-05, and spec 017
  neither ends nor removes the NEEDS WORK stop that this loop defers (REQ-56).
- **REQ-48 Outcome record.** WHEN `outcome` runs, THE helper SHALL print a DM-10 record, its
  `outcome` line and, when the episode ends, its `closed` line, and SHALL exit 1 with
  `review-required` when the attempt left commits, no DM-10 row before `accepted` matches, and the
  leaf's last spec 017 DM-8 entry for step `check` is still the one of the record the attempt
  answered; a `--review` record that fails DM-7's review checks gives exit 1 `review-invalid`.
- **REQ-49 Foreign change.** IF a commit between the attempt's start head and `HEAD` is absent from
  the leaf's `commits:`, `HEAD` does not descend from the start head, or a commit of the attempt
  has another type than `test` or `fix`, or the branch or worktree identity differs
  from DM-8, THEN `outcome` SHALL report outcome `foreign-change`.
- **REQ-50 Unchanged tree.** IF a lost or `no-change` attempt left no commit and the tree is clean,
  THEN `outcome` SHALL take the review record the attempt answered as its verdict (source
  `unchanged-tree`) without a new review.
- **REQ-51 Progress.** WHEN `outcome` has a recheck record, THE helper SHALL compute progress by
  DM-16 from that record and the record the attempt answered.
- **REQ-52 Next step after the local slot.** WHEN a `local` attempt ends `rejected`, `no-change` or
  `worker-lost` with a clean tree, THE helper SHALL report next action `classify` (for
  `rejected`) or `reserve-escalated` (otherwise) only if the policy file authorizes escalation
  for the harness and no non-cancelled `escalated` attempt exists, and SHALL otherwise close the
  episode `exhausted` with detail `local` and report next action `stop`.
- **REQ-53 After escalation.** WHEN an `escalated` attempt ends with any outcome other than
  `accepted`, THE helper SHALL close the episode `exhausted` with detail `escalated` and report
  next action `stop`, unless a violation or stop terminal of DM-10 applies first.
- **REQ-54 Stop terminals.** WHEN an attempt ends `scope-exceeded`, `frozen-tests-changed`,
  `foreign-change`, `contract-changed`, `worker-blocked`, `provider-stopped`, `recheck-blocked`,
  `recheck-unrecorded` or `worker-lost` with a dirty tree, THE helper SHALL close the episode with
  the DM-10 terminal and report next action `stop`.
- **REQ-55 Acceptance.** WHEN the recheck passes REQ-79 and its verdict is `DONE`, THE helper SHALL report
  outcome `accepted`, close the episode `accepted` and report next action `continue`, and THE
  Orchestrator SHALL complete the gated proposal and close phase under REQ-82 before step 4.4.
- **REQ-56 Stop at the end.** WHEN an episode closes with any terminal other than `accepted` or
  `resolved-outside`, THE Orchestrator SHALL stop the run with the step 4.3 NEEDS WORK stop, keeping the
  branch, commits, findings, ledger and records, and SHALL report the C-5 lines.
- **REQ-57 Provider limits.** IF the harness reports that a dispatched repair worker ended because of
  a usage limit, quota, rate limit or account restriction, THEN THE Orchestrator SHALL run
  `outcome --worker provider-stopped`; IF it refuses the spawn for such a reason, THEN THE
  Orchestrator SHALL run `cancel --reason provider-limit` and `close` (terminal `stopped`, detail
  `provider-stopped`); in neither case SHALL it switch accounts, providers or models to continue.

### Resume and owner decisions

- **REQ-58 Resume first.** WHEN `/spec-run` resumes with an active policy, THE Orchestrator SHALL reconcile the task-wide
  repair checkpoints through C-5 after the existing preflight and owner gates, before
  selecting a leaf or starting normal sequential dispatch.
- **REQ-59 Resolved outside.** WHEN an open episode has the DM-4 explicit outside resolution
  and its exact canonical evidence passes DM-7, THE helper SHALL close it as `resolved-outside`
  only after all outstanding repair writers and dispatched outcomes are reconciled.
- **REQ-60 Inactive policy with an open episode.** WHILE the policy is inactive, THE Orchestrator SHALL preserve any open episode and its slot
  history and stop at an unfinished repair checkpoint under REQ-83. Re-enable the policy
  to continue the same episode with its recorded slots.
- **REQ-61 Ledger integrity.** IF a line inside `## Repair Episodes` does not match DM-3, a
  record named by a line is missing for an open episode or has a different SHA-256, or the lines
  violate DM-3's order rules, THEN every helper subcommand except `version` and `check-policy`
  SHALL exit 1 with `ledger-invalid`.
- **REQ-62 Orphan records.** WHEN the helper computes the next attempt or classification number, THE
  helper SHALL use one more than the greatest number among the episode's lines and its record
  files under `classifications/`, `contracts/` and `outcomes/` and `effort/` (not `context/`), so that a record
  saved without its line is never reused.

### Rule, workflows and delivery

- **REQ-63 Rule.** THE rule `rules/contract-repair.md` SHALL have the front matter, sections and
  anchored lines of C-4, and `version` SHALL print the same registries.
- **REQ-64 Workflow edits.** THE files of C-7 SHALL contain the C-7 text, and every phrase that an
  existing frozen check reads in them SHALL stay byte-identical.
- **REQ-65 New workflow.** THE workflow `workflows/atomic-execution-repair.md` SHALL implement C-6 and be named
  in `docs/USAGE.md` and the pipeline reference.
- **REQ-66 Protected ledger.** THE `## Repair Episodes` section SHALL be listed in
  `rules/contract-state-files.md → ## Protected Sections Contract` under task-level `state.md`.
- **REQ-67 Ignore rule.** THE repository's `.gitignore` SHALL contain `/.ai/tasks/*/*/repairs/`, and
  the consumer entry list of `scripts/setup-new-project.sh` and `docs/USAGE.md` SHALL contain
  `.ai/tasks/*/*/repairs/`.
- **REQ-68 Frozen validator.** THE delivered change SHALL leave every check expression of
  `scripts/validate-contracts.sh` and every file under `tests/` byte-identical except for four
  reviewed SHA-256 values for `scripts/setup-new-project.sh` and three for `workflows/spec-run.md` in
  `tests/fixtures/validator-runtime/source_guard_exceptions.json` and the corresponding
  manifest SHA-256 in its sibling `source_guard.py`. Preserve all classifications, counts,
  assertions and call sites. The full
  validator SHALL finish with zero failures.
- **REQ-69 Golden regression.** THE delivered change SHALL pass `python3 -I tests/golden-runs.py`
  with no change to its expectations.
- **REQ-70 Standalone suite.** THE acceptance suite SHALL be `scripts/check-repair-episode.py`, run
  directly and called by neither `scripts/validate-contracts.sh` nor `scripts/sync.sh`.
- **REQ-71 Rule deployment.** THE delivered change SHALL register `rules/contract-repair.md` in the
  canonical source inventory consumed by `scripts/deploy-skills.py:559-589`. The new rule
  installs as `rule-contract-repair` (or with C-4 sibling rules); the new workflow installs as
  `atomic-execution-repair`.
- **REQ-72 Decision record and knowledge.** THE delivered change SHALL add an Accepted ADR indexed in
  `.ai/adr/index.md` recording the stop change, the ledger, the slots, the classification and
  escalation rules and the opt-in, and SHALL update the files listed in C-12.
- **REQ-73 Vocabulary.** THE delivered change SHALL add the terms Repair episode, Repair attempt,
  Repair contract, Repair classification and Repair escalation to `.ai/principles/domain.md` before
  the rule uses them (Repair escalation is distinct from the class-A/B escalation protocol,
  `rules/protocol-orchestration-escalation.md:6-28`).
- **REQ-74 No saving claim.** THE delivered documentation, ADR and reports SHALL state that no
  quality, token, cost or time effect of the repair policy has been measured and that comparison
  belongs to spec 012.
- **REQ-75 Unlisted helper failures.** IF a helper subcommand run by the repair loop exits 1, 2, 3 or
  4 with a reason that C-5 does not map, or `outcome` exits 1 `review-required` a second time for
  one attempt, THEN THE Orchestrator SHALL stop with the C-9 `repair-state` message, leaving the
  episode open and appending no line.

### Dispatch authority and evidence checks

- **REQ-76 Dispatch permission.** WHEN preparing any repair Implementer spawn,
  RED continuation or Validator dispatch, THE Orchestrator SHALL apply C-5's current
  capability and permission gate to that exact action.
- **REQ-77 Recovery of worker ownership.** WHEN resuming a dispatched repair or interrupted
  recheck, THE Orchestrator SHALL apply DM-19 and allow a replacement or new phase only when
  it has affirmative evidence that the prior worker can no longer write to the leaf.
- **REQ-78 Policy identity.** IF `status`, `reserve` or `outcome` is given a valid policy
  file with a different identity or digest from the open episode, or if one side has no
  file, THEN THE helper SHALL exit 1 with `policy-changed`.
- **REQ-79 Candidate review.** WHEN `outcome` consumes a recheck record, THE helper SHALL
  validate it against the current candidate and the answered review as defined in DM-7.
- **REQ-80 Scheduler boundary.** IF a leaf is running under concurrent scheduling, THEN its
  caller SHALL retain the spec 027 REQ-16 NEEDS WORK stop and skip this repair loop until
  that spec's replacement contract is separately authorized and delivered.

- **REQ-81 Durable validation dispatch.** WHEN preparing a repair recheck or its
  accepted finalization for dispatch, THE Orchestrator SHALL persist the DM-20 phase
  intent for that exact candidate before any call.
- **REQ-82 Gated close.** WHEN the accepted outcome and episode close lines are durable,
  THE Orchestrator SHALL run atomic proposal and close on that exact accepted candidate
  through C-5 and DM-20. Entry to step 4.4 requires canonical atomic close.

- **REQ-83 Inactive recovery fence.** IF repair is inactive and the target leaf has
  existing repair evidence anywhere in its task, THEN THE Orchestrator SHALL use the
  task-wide read-only C-5 recovery fence before selecting a leaf, dispatch or continuation.
- **REQ-84 RED continuation evidence.** WHEN the Orchestrator continues an attempt
  after its RED commit, THE Orchestrator SHALL follow the one-message DM-21 checkpoint.
- **REQ-85 Validator result binding.** WHEN `outcome` consumes a published recheck,
  THE helper SHALL require the DM-20 result receipt from the exact dispatched Validator.
- **REQ-86 Migrated instruction assertions.** WHEN the change adds the repair
  instructions, THE standalone 011 instruction suite SHALL accept exactly the
  additive repair expectations in C-12 while preserving its historical assertions.

- **REQ-87 Observable dispatch decision.** WHEN preparing a repair worker action
  or recovering its acknowledgement, THE Orchestrator SHALL apply the read-only
  `next-action` gate in C-1 to the actual session observation and durable checkpoint.

- **REQ-88 Tracked repair checkpoints.** WHEN resuming an active repair whose
  tracked task files are dirty, THE Orchestrator SHALL pass the exact DM-23
  checkpoint preflight before accepting those bytes as repair bookkeeping.

## Data Model

All entities are **new**. JSON is canonical JSON as in spec 015 (UTF-8, sorted keys,
`ensure_ascii=False`, separators `,` and `:`, one trailing LF); a self-digest is computed over
the canonical JSON without its own key; a digest is `sha256:` + 64 lowercase hex. Paths inside
records are POSIX paths relative to the repository top level of `WORK_DIR`, without `..` or a
leading `/`, unless a field says "task-relative".

### DM-1 Locations

| Location | Content | Writer | Lifecycle |
|---|---|---|---|
| `<task>/state.md → ## Repair Episodes` | Ledger lines (DM-3) | Orchestrator | Append-only, protected; created after the last existing section on the first line |
| `<task>/state.md → ## Task Analysis → ### Assumptions` | Owner decision lines (DM-4) | Owner, or the Orchestrator on an explicit owner message | Never removed |
| `<task>/repairs/drafts/<leaf_id>.classification.json` | DM-6 draft | Validator | Overwritable; read only through `classify --draft` |
| `<task>/repairs/classifications/<episode_id>.C<n>.json` | DM-7 record | Orchestrator saves helper output | Write-once |
| `<task>/repairs/contracts/<attempt_id>.json` | DM-8 contract | Orchestrator saves helper output | Write-once |
| `<task>/repairs/context/<attempt_id>.json` | DM-8 `context_answers` input | Orchestrator | Written before `reserve`; replaceable until a `RESERVED` line names the attempt, then never changed; not counted by REQ-62 |
| `<task>/repairs/outcomes/<attempt_id>.json` | DM-10 record | Orchestrator saves helper output | Write-once |

Records are saved with spec 015's `checkpoint_save TMP FINAL no`
(`.ai/specs/completed/015-orchestrator-overhead.md` C-5, `checkpoint_save`): the helper's stdout `record` value is written
to `<final>.tmp`, then linked; `saved` and `duplicate` proceed, `conflict` and `link-failed` stop
(REQ-31). Directories are created with `mkdir -p` on the first save. `<task>/repairs/` is ignored
(REQ-67) and moves with the task directory; `/compress-state` does not touch it. Deleting it while
an episode is open or an accepted episode lacks FINALIZED makes the ledger invalid
(REQ-61). Retain all validation, continuation and effort evidence through FINALIZED, and
retain DM-23 evidence while the exact tracked repair transition is still dirty.
After every nonaccepted episode closes and every accepted episode is finalized, removal
loses detail only; limits and release checkpoints remain in the ledger. Migration: none; a task
without the section has no episodes.

### DM-2 Identifiers

| Identifier | Form | Example |
|---|---|---|
| `leaf_id` | Spec 015's pattern `^T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?$` | `T-04d-fix-rounding` |
| `episode_id` | `<leaf_id>.E<n>`, `n` = 1 + number of `opened` lines of the leaf | `T-03.E1` |
| `attempt_id` | `<episode_id>.A<m>`, `m` per REQ-62 | `T-03.E1.A2` |
| Classification number | `C<n>`, `n` per REQ-62 | `C2` |
| Review reference | `#<seq> sha256:<hex>`: the spec 017 record `reviews/<leaf_id>/<seq>.json` and its file SHA-256 | `#3 sha256:9f…` |

`attempt_id` matches spec 018's `reference` pattern (`.ai/specs/completed/018-reasoning-effort-policy.md`
DM-6) and is distinct from spec 015's `<leaf>.<role>.<n>`; the spawn of a repair attempt's Implementer
has its own spec 015 `attempt_id` (REQ-35, C-5 step 8).

### DM-3 Ledger `## Repair Episodes`

Each line is a full-line match of one form (`EP` = episode id, `AT` = attempt id, `HEX` =
64 lowercase hex, `MODEL` = `(anthropic|openai)/[^\s|;]{1,256}|session-default`, `KEY` = a spec 018
DM-5 key or `none`, `OID` = the full Git object name for the current repository,
`BRANCH` = an attached branch name without whitespace, pipe or semicolon,
`PARENT` = a composite's actual plan ID in DM-2's ID grammar or `none`):

```text
OPENED     ^- (EP) \| opened \| contract sha256:(HEX) \| review #([1-9][0-9]*) sha256:(HEX) \| policy bounded-local@1 file (none|[a-z0-9][a-z0-9-]{0,63}@[0-9]+(\.[0-9]+){0,3} sha256:HEX) \| branch (BRANCH) \| worktree sha256:(HEX) \| prior (none|EP(,EP)*)$
CLASSIFIED ^- (EP) \| classified \| C([1-9][0-9]*) record sha256:(HEX) \| review #([1-9][0-9]*) \| eligible (yes|no) \| reasons (none|[a-z-]+(,[a-z-]+)*)$
RESERVED   ^- (AT) \| reserved \| slot (local|escalated) \| model (MODEL) \| effort (KEY) \| record sha256:(HEX)$
DISPATCHED ^- (AT) \| dispatched( \| worker ([A-Za-z0-9._:-]{1,128}))?$
CANCELLED  ^- (AT) \| cancelled \| (spawn-refused|provider-limit|owner-confirmed-undispatched|permission-denied)$
OUTCOME    ^- (AT) \| outcome (OUTCOME) \| review (none|#[1-9][0-9]*) \| source (review|unchanged-tree|none) \| progress (resolved|progress|no-progress|regression|not-assessed) \| record sha256:(HEX)$
CLOSED     ^- (EP) \| closed \| (TERMINAL) \| ([a-z-]+)$
FINALIZED  ^- (EP) \| finalized \| head (OID) \| release (ready|composite-stop) \| composite (PARENT) \| evidence sha256:(HEX)$
```

`OUTCOME` and `TERMINAL` are the registries of C-4. Order rules: an episode's lines follow
`OPENED`, then repeating groups of `CLASSIFIED` and attempts; an attempt has exactly one
`RESERVED`, then at most one of `DISPATCHED`/`CANCELLED`, then (only after `DISPATCHED`) at most one
`OUTCOME`; `CLOSED` ends the attempt series; only an accepted episode allows
a subsequent single `FINALIZED` line. At most one episode per leaf is open (no `CLOSED`). Lines of different
leaves may interleave. The `contract` digest of `OPENED` is the record's `contract.contract_digest`.
Every `record sha256:` value is the SHA-256 of the saved record file's bytes (not its
`record_digest`); the `contract sha256:` of `OPENED` is spec 017's `contract_digest`. A line never
contains `; `. Reader tolerance: a task without the section has no episodes; blank
lines inside the section are ignored.

The `OPENED` line binds the checked leaf branch and worktree at the opening
review, even when the episode never reserves an attempt. Use the current attached
branch and spec 015's worktree digest (DM-8). A missing, unexpected or detached
location stops `tree-changed`. The stored opening location governs later repair
reservation and DM-4 outside resolution. For an accepted episode, `FINALIZED`
identifies the exact accepted head and digest of the DM-20 applied receipt and
records whether canonical composite return stopped delivery and its parent
identity. A composite stop requires the exact parent ID, even if details are
later removed. It is appended only
after all close effects have been reconciled. A missing FINALIZED line leaves
the accepted episode pending for the task-wide fence.

`DISPATCHED` optionally records an opaque, non-secret harness worker identifier. Omit it
when the harness supplies no safe identifier with that grammar. An identifier is a lookup
key, never evidence on its own that the worker started, ended or used a selected model.

DM-20 validation dispatch records are separate write-once records. They do not change
the slot count or form an alternate episode ledger.

### DM-4 Owner decision lines

In `## Task Analysis → ### Assumptions`, full-line matches:

```text
REOPEN ^- repair-reopen: (EP) — .+ \(source: user\)$
CANCEL ^- repair-cancel: (AT) — not dispatched \(source: user\)$
RESOLVE ^- repair-resolved-outside: (EP) — (HEAD) — review #([1-9][0-9]*) sha256:(HEX) \(source: user\)$
```

`REOPEN` permits one new episode of the leaf after episode `EP` (REQ-19); it is valid while no
`OPENED` line of a later episode lists `EP` in its `prior` (every later episode lists all earlier
episodes of the leaf, so a reopen is used once). `CANCEL`
permits `cancel --reason owner-confirmed-undispatched` for `AT` (REQ-34). The Orchestrator writes
these lines only when the owner states the decision in the session. An owner cancellation
is usable only when the owner positively confirms no worker started and the Orchestrator
has no contradictory evidence. A live or possibly live dispatched worker is never canceled
by this line.

`RESOLVE` is recorded from an explicit owner resolution of the episode and
names the exact candidate commit and canonical external spec 017 leaf review (DM-2
file digest). `HEAD` is a full Git object ID; `HEX` is a SHA-256 digest. The reader
requires the branch and worktree from `OPENED`, matching current HEAD,
branch and clean tree, the episode's contract digest, a valid published
DONE review later than the opening and all answered reviews, leaf status
`atomic-validation: complete` and its plan row `reviewed`. The review must have
come through ordinary independent validation with existing permissions. It is
not consumed for an attempt's accepted outcome. The Orchestrator applies DM-19
to every pending writer and completes any dispatched outcome or open finalization
before using the owner record. State fields alone cannot authorize outside resolution.

### DM-5 Policy file (owner configuration)

Path: `${XDG_CONFIG_HOME}/orchestrail/repair-policy.json` when `XDG_CONFIG_HOME` is set and
non-empty, otherwise `~/.config/orchestrail/repair-policy.json`. Optional; no workflow creates it.
At most 1,048,576 bytes; duplicate keys, unknown keys, `NaN`/`Infinity` are invalid.

```json
{"schema_version": 1, "policy_id": "owner-repair", "policy_version": "1", "start": "local",
 "escalation": {"claude": {"model": {"provider": "anthropic", "id": "example-strong"}, "effort": null}}}
```

| Field | Rule |
|---|---|
| `schema_version` | `1` |
| `policy_id` | `^[a-z0-9][a-z0-9-]{0,63}$` |
| `policy_version` | `^[0-9]+(\.[0-9]+){0,3}$` |
| `start` | `local` or `escalated` |
| `escalation` | Object with 0–2 keys from `claude`, `codex`; each value `{"model": identity or null, "effort": token or null}` with at least one non-null; `model` = `{"provider", "id"}` with provider `anthropic` for `claude` and `openai` for `codex`, `id` a non-empty string without whitespace, `|` or `;`; `effort` matches `^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$` |

Escalation is authorized for a harness exactly when `escalation` has its key. `start: escalated`
without an entry for the current harness is reported by `reserve` as `escalation-unauthorized`
(terminal `escalation-unavailable`). The file never authorizes a model the owner did not name.

On opening, record the validated policy's ID, version and byte SHA-256 (or `none`) in
`OPENED`. The comparison uses that triple in every later policy-dependent helper call.
Editing, adding or removing the file during an open episode yields `policy-changed`.
Restore the recorded file or its recorded absence to proceed. Turning the flag off pauses
the open episode and preserves the ledger.

### DM-6 Classification draft (`repair_classification_draft`)

```json
{"schema_version": 1, "kind": "repair_classification_draft", "leaf_id": "T-03",
 "review": {"seq": 2, "file_sha256": "sha256:…"},
 "findings": [{"finding": "T-03/F1", "class": "local-defect",
   "reproduction": {"kind": "failing-check", "test": null, "check": "test"},
   "expected": "parse_amount returns Decimal('1.50') for '1.5'", "question": null}]}
```

| Field | Rule |
|---|---|
| `findings[].finding` | Every id with status `open` in the record, exactly once, in record order |
| `class` | `local-defect`: wrong behaviour inside the leaf's files under an unchanged contract; `test-missing`: an unchanged criterion lacks a test; `missing-context`: the fix depends on a fact that exists in project artifacts but not in the leaf contract; `test-basis`: a frozen test is wrong or would have to change; `infrastructure`: an environment, tool or network failure without a proven code defect; `contract-divergence`: architecture, an ambiguous criterion, an interface or shared contract; `hard-stop`: security, data integrity, Off-limits or an invariant |
| `reproduction.kind` | `frozen-test` (a named frozen test fails; `test` = `<path>::<name>`; it *exists* when `path` is in the frozen set and the file exists; the name is not checked), `failing-check` (the record finding's `check` is non-null and names `check`), `new-test` (a new failing test must precede the fix), `coverage` (a new test closes a coverage gap and may pass), `inspection` (no executable form) |
| `expected` | Non-empty single line: the correct behaviour and its source (criterion or finding) |
| `question` | Non-empty single line iff `class` is `missing-context`, else `null` |

Permitted reproduction kinds by class and test mode (DM-17):

| Class | `ordinary` | `pre-tdd` | `characterize` | `n-a` |
|---|---|---|---|---|
| `local-defect`, `missing-context` | `frozen-test`, `failing-check`, `new-test` | `failing-check`, `new-test` | `frozen-test`, `failing-check` | `failing-check`, `inspection` |
| `test-missing` | `coverage` | `coverage` | none (ineligible) | none (ineligible) |
| any other class | — (ineligible) | — | — | — |

### DM-7 Classification record (`repair_classification`)

| Field | Meaning |
|---|---|
| `schema_version`, `kind` | `1`, `"repair_classification"` |
| `episode_id`, `seq` | Episode and classification number |
| `review` | `{"seq", "file_sha256", "verdict", "contract_digest", "subject_head"}` of the record |
| `test_mode` | DM-17 |
| `findings` | Per open finding: `{"finding", "severity", "draft_class", "overrides", "class", "reproduction", "expected", "question"}`; `overrides` the sorted override codes that applied |
| `unmet_obligations` | Obligation ids with state `failed` or `unverified` |
| `eligible`, `reasons` | Boolean; sorted reason codes |
| `record_digest` | Self-digest |

**Review checks** (`open`, `classify`, `outcome`): the file is `reviews/<leaf_id>/<seq>.json`
under `<task>/verification/`, at most 1,048,576 bytes, parses as JSON with `schema_version` 1,
`kind` `review_record`, `level` `leaf`, `step` `check`, `scope_key` equal to the leaf, a
self-digest `record_digest` that verifies, and a SHA-256 equal to the leaf's last spec 017 DM-8
entry for step `check` (`.ai/specs/completed/017-scoped-verification.md` DM-8). For an initial or
classification review require `subject.head` to equal current `HEAD` and the re-read
contract digest to equal the open episode's when it exists. A recheck supplied to
`outcome` must also have a sequence strictly greater than the answered review, match the
current `HEAD`, and have `recheck.prior.seq` and `recheck.prior.record_digest` equal to
the answered review's sequence and self-digest. Only use the record published by the
independent review route in C-5. Return `review-invalid` for any mismatch except a
changed contract digest, which yields `contract-changed` under REQ-43. Require the DM-20 receipt and check that it binds these exact record bytes to the
Validator for this attempt. A candidate whose clean branch or worktree identity does
not match DM-8 cannot be accepted.

**Overrides**, per open finding: `critical` severity → `hard-stop` (`critical-severity`); any
obligation id `INV-*` or `OFF-*` → `hard-stop` (`invariant-or-off-limits`); any listed obligation
whose record `risks` contain `security` or `data-integrity` → `hard-stop` (`risk-hard`); `contract`,
`migration`, `shared-dependency` or `uncertain` → `contract-divergence` (`risk-contract`); a
`locations` path equal to a `target_files:` entry of another leaf block (resolved against that
leaf's `working_dir:` as spec 017 DM-5 (7) does) → `contract-divergence` (`cross-leaf`).
**Restriction order** (most restrictive first): `hard-stop`, `contract-divergence`, `test-basis`,
`infrastructure`, `missing-context`, `test-missing`, `local-defect`.

**Eligibility reasons** (all applying, sorted): `draft-invalid`, `class-ineligible` (an effective
class outside `local-defect`, `test-missing`, `missing-context`), `owner-decision-pending`,
`reproduction-invalid`, `unlinked-obligation`, `verdict-not-needs-work`, `frozen-set-unknown`
(test mode `ordinary` or `characterize` and no `test`-type commit recorded), `frozen-location` (an open
finding whose effective class is `local-defect` or `missing-context`, whose `locations` list is
non-empty, and none of whose `locations` paths is in `allowed_paths`, so no repair could change
it; a finding that also lists a frozen test location stays eligible; an empty `locations` list
does not trigger it, because the stage checks still confine every change to `allowed_paths`;
`test-missing` findings are never checked, because their fix is a new test file),
`no-open-finding`.

### DM-8 Repair contract (`repair_contract`)

| Field | Meaning |
|---|---|
| `schema_version`, `kind` | `1`, `"repair_contract"` |
| `episode_id`, `attempt_id`, `slot`, `task_id`, `leaf_id` | Identifiers; `task_id` = base name of the task directory |
| `policy` | `{"name": "bounded-local", "version": 1, "file": null or {"policy_id", "policy_version", "sha256"}}` |
| `contract_digest` | The episode's spec 017 contract digest |
| `description` | `{"path" (task-relative), "sha256"}` |
| `design_sha256` | Digest of the bytes of `## Solution Design` in `state.md` (C-3 extent) |
| `packet` | `{"packet_digest", "task_contract_hash"}`, each from the command line or `null` |
| `review` | `{"seq", "file_sha256", "verdict"}` of the record this attempt answers |
| `classification` | `{"seq", "record_digest"}` |
| `start` | `{"branch", "head", "worktree_id"}` (`worktree_id` as spec 015 defines it); `head` must equal the review record's `subject.head` and the tree must be clean outside the task directory and `AI_DIR` (this spec's definition; spec 017's `subject.clean` is not read because it also counts `AI_DIR` paths), else `reserve` exits 1 `tree-changed` |
| `test_mode`, `frozen_tests`, `frozen_tests_digest` | DM-17; DM-14 list `{"path", "sha256"}`; digest of its canonical JSON |
| `allowed_paths` | DM-15 |
| `required_checks` | Defined checks of the runbook by spec 017 DM-9, in the order `test`, `lint`, `typecheck` |
| `findings` | Per open finding: the record's `findings[].id` (copied as `finding`) and `severity`, `title`, `obligations` (each `{"id", "kind", "state"}`), `locations`, `evidence`, `check`, `same_as`; classification fields `class`, `reproduction`, `expected`; `context_answer` (`null` or `{"question", "answer", "source"}`) |
| `evidence_refs` | `{"tdd_output": [...], "checks": [...]}`. `tdd_output`: the leaf's `tdd: red output` and `tdd: green output` notes lines copied verbatim (spec 016 DM-9; the lines are never reworded or re-derived). `checks`: for each distinct non-null `check` of the open findings, the answered record's `checks[]` entry of that name, as `{"check", "receipt_id", "mode", "stdout_sha256", "stderr_sha256", "reference", "artifact_id", "manifest_sha256"}` read from the referenced spec 017 DM-4 receipt (found as `receipts/*/<hex of receipt_id>.json` under `<git common dir>/orchestrail-verification/`, searching the `<inputs hex>` subdirectories, spec 017 DM-1). By `output.mode`: `direct` fills `stdout_sha256` and `stderr_sha256` from `output.stdout.sha256` and `output.stderr.sha256` (each `null` when capture failed) and leaves `reference`, `artifact_id` and `manifest_sha256` `null`; `capture-output` fills `reference`, `artifact_id` and `manifest_sha256` from `output.reference`, `output.artifact_id` and `output.manifest_sha256` and leaves both stream digests `null`, because spec 017 stores no stream digests in that mode (spec 017 DM-4a, spec 016 helper). A receipt that is missing, unreadable or of another shape gives `mode` `null` and every other field after `receipt_id` `null`: an evidence gap, never an error. The helper copies references only; it does not read captured bytes, run `verify`, or judge them. Empty lists when absent |
| `dispatch` | `{"role": "implementer", "model": {"requested", "resolved", "actual": null, "status"}, "effort": {"decision_key", "envelope_sha256", "outcome", "resolved"} or null, "escalation": null or {"model", "effort"}}` from the command-line inputs |
| `slots` | `{"local": {"used", "limit": 1}, "escalated": {"used", "limit": 1}}` counting non-cancelled attempts including this one |
| `previous_attempts` | `{"attempt_id", "slot", "outcome", "progress", "record_sha256"}` in order |
| `blocker_codes` | The C-4 `Repair blockers:` registry |
| `report_forms` | `["RED", "GREEN"]` when any reproduction is `new-test` or `coverage`, else `["GREEN"]` |
| `record_digest` | Self-digest |

`context_answers` input file: a JSON list of `{"finding", "question", "answer", "source"}`, one per
`missing-context` finding, `question` equal to the classification's, `answer` and `source`
non-empty single lines; else `reserve` exits 1 `context-answer-missing`.

### DM-9 Stage check result (`repair_stage_check`, stdout of `check`)

`{"schema_version": 1, "kind": "repair_stage_check", "attempt_id", "stage", "dirty": [...],
"stage_paths": [...], "violations": [...], "frozen_tests": "intact"|"changed"}`. `dirty` are the
paths `git status --porcelain=v1 -z --untracked-files=all --no-renames` reports, excluding the task
directory and `AI_DIR`; `stage_paths` are `dirty` relative to `WORK_DIR` when `violations` is empty,
else `[]`; `violations` ⊆ `scope-exceeded`, `frozen-tests-changed`, `contract-changed`,
`nothing-to-stage`. Stage `red`: every dirty path must be untracked and none may be in the frozen
set. Stage `green`: every dirty path must be tracked and in `allowed_paths`. An empty `dirty`
reports `nothing-to-stage`. The RED report lists the exact new test paths. The
Orchestrator verifies their content and test-only role before staging and checks their
complete set equals `stage_paths`. Unexpected files or test paths that cannot be
verified produce `scope-exceeded`; no offending path is staged. The repair review
audits the new test commit and the unchanged original freeze.

### DM-10 Outcome record (`repair_outcome`)

| Field | Meaning |
|---|---|
| `schema_version`, `kind` | `1`, `"repair_outcome"` |
| `attempt_id`, `episode_id`, `slot` | Identifiers |
| `worker` | `reported`, `blocked`, `lost` or `provider-stopped`; `blocker` code or `null` |
| `commits` | `{"sha", "type", "paths"}` for every commit from `start.head` (exclusive) to `HEAD` |
| `tree_clean` | Boolean (outside the task directory and `AI_DIR`) |
| `frozen_tests` | `intact` or `changed` |
| `review` | `{"seq", "file_sha256", "verdict", "scope", "minimum_scope"}` or `null` |
| `verdict_source` | `review`, `unchanged-tree` or `none` |
| `outcome` | First matching row below |
| `progress` and its lists | DM-16 |
| `terminal`, `detail` | When the episode ends: the terminal of the row, else `null` |
| `next_action` | `continue` (outcome `accepted`), `classify`, `reserve-escalated`, or `stop` (every other terminal) |
| `record_digest` | Self-digest |

| Outcome (first match) | Condition | Terminal / detail |
|---|---|---|
| `foreign-change` | REQ-49 | `violation` / `foreign-change` |
| `frozen-tests-changed` | REQ-42 | `violation` / `frozen-tests-changed` |
| `scope-exceeded` | A commit of the attempt fails DM-9's stage rule for its type (`test` → stage `red`, `fix` → stage `green`), ignoring bookkeeping paths inside the task directory or `AI_DIR` (`rules/contract-git-commits.md:65-70`); or the tree is dirty with `worker: reported` | `violation` / `scope-exceeded` |
| `contract-changed` | REQ-43 | `contract-changed` / `contract-changed` |
| `provider-stopped` | `worker: provider-stopped` | `stopped` / `provider-stopped` |
| `worker-blocked` | `worker: blocked` | `stopped` / `worker-blocked-<code>` |
| `worker-lost` | `worker: lost` and the tree is dirty | `stopped` / `worker-lost-dirty` |
| `recheck-blocked` | The leaf's last DM-8 entry for step `check` is `none — blocked` written after the answered record's entry, or the leaf block's `blocker:` starts with `verification check ` (spec 017 DM-8 reason `blocked` and REQ-56) | `stopped` / `recheck-blocked` |
| `recheck-unrecorded` | Commits exist and the leaf's last DM-8 entry for step `check` is another `none` entry written after the answered record's entry, or `--recheck-unrecorded` is valid under C-1 | `stopped` / `recheck-unrecorded` |
| `accepted` | Review verdict `DONE` | `accepted` / `recheck-done` |
| `rejected` | Review verdict `NEEDS WORK` | per REQ-52/REQ-53 |
| `no-change` | No commit, clean tree, `worker: reported` | per REQ-52/REQ-53 |
| `worker-lost` | `worker: lost`, clean tree | per REQ-52/REQ-53 |

When the policy file authorizes no escalation, REQ-52 yields terminal `exhausted` / `local`; after an
`escalated` attempt REQ-53 yields `exhausted` / `escalated`.

### DM-11 Status result (`repair_status`, stdout of `status`)

`{"schema_version": 1, "kind": "repair_status", "leaf_id", "episode": null | {"episode_id",
"slots": {...}, "last_line"}, "next_action", "detail", "next_attempt_id"}`. `next_action` (first
matching rule): `none` (no open episode, and either the leaf is not `atomic-validation: failed`); `open` (no open episode and leaf failed, with review availability decided by `open`); `stop` with detail
`dispatch-unknown` (REQ-34 without a `CANCEL` line); `cancel` (REQ-34 with a `CANCEL` line);
`outcome` (dispatched attempt without outcome and a newer DM-8 entry for step `check`);
`red-checkpoint` (dispatched attempt without outcome, a clean tree with an
attempt `test:` commit, no `fix:` commit, no repair GREEN note and no newer review);
`recheck` (any other dispatched attempt without outcome, attempt commits exist,
clean tree, no newer entry);
`dispatched-pending` (any other dispatched attempt without outcome); `close` (open episode
with an explicitly evidenced outside resolution meeting REQ-59 → `resolved-outside`; a missing `CLOSED` after an
ineligible classification, a terminal outcome, a `provider-limit` cancellation or a `permission-denied` cancellation; or a slot holding
two `spawn-refused` cancellations → `stopped` / `dispatch-refused`); `classify` (last line `OPENED`, or last outcome
`rejected` whose review is not yet classified); `reserve-local` /
`reserve-escalated` (eligible classification and no pending attempt, by DM-5 `start` and REQ-04,
REQ-52). `next_attempt_id` is the id `reserve` would assign.

Before a normal continuation, if the latest episode has a durable `accepted` terminal
and the leaf has not reached canonical close as evidenced by DM-20, `status` reports `finalize` for C-5 step
13. Re-validate the accepted record and candidate under DM-7 before any finalization
dispatch. A stale accepted candidate stops `repair-state`; ordinary execution cannot
continue on it. The Orchestrator reconciles every outstanding DM-20 intent before
using a `status` action that would let another writer start.

### DM-12 Result line and errors

Every subcommand prints exactly one canonical JSON line on stdout: `{"ok": true|false,
"subcommand", …}`. Subcommands that produce a ledger line add `line` (the exact text to append);
those that produce a record add `record` (the object) and `record_path` (task-relative).
`classify` and `outcome` add `close_line` (or `null`). Refusals (exit 1) add `reasons` (C-2);
exits 2–4 add `error` and `detail`. stderr carries one line `<code>: <detail>` per reason, without
file contents.

### DM-13 Notes entries

Appended by `/atomic-execution-repair` to its own leaf block's notes with spec 014's append rule
(`.ai/specs/completed/014-task-context-and-reuse.md` DM-11); never edited or removed; protected like other
`tdd:` lines:

```text
^tdd: repair red — (AT) — (T-[^ ]+/F[1-9][0-9]*) — (frozen-test|failing-check|new-test|coverage|inspection) → [^;]+( — OUTPUT [^;]+)?$
^tdd: repair green — (AT) — (T-[^ ]+/F[1-9][0-9]*)(,T-[^ ]+/F[1-9][0-9]*)*( — OUTPUT [^;]+)?$
```

The arrow part names the test ids or the check observed and the observed result (`fails`,
`passes`). The optional ` — OUTPUT …` suffix is spec 016's OUTPUT line when the run was captured.
The original `tdd: red digest`, `tdd: red output` and `tdd: green output` lines stay untouched.

### DM-14 Frozen test set

Entries of the leaf's `commits:` value are parsed by DM-18. For each entry whose type is `test`:
the paths of `git diff-tree -r -z --no-commit-id --name-only --no-renames <sha>`, excluding the
task directory and `AI_DIR`. Their union, sorted, each with the SHA-256 of its current bytes
(`null` when deleted), is the frozen set — including a RED test file that a later commit also
touched (an added test or a recorded amendment) and a collection-only stub committed with the
tests (`workflows/atomic-execution-tests.md:185-189`), which has no machine-readable marker. Test files that the
implementation commit added are not frozen, as `rules/contract-tdd-green.md:6-25` define the frozen set; the
recheck judges changes to them. It includes the `test:` commits of earlier repair attempts. A leaf
with test mode `n-a` or `pre-tdd` and no `test` commit has an empty set.

### DM-18 `commits:` parsing

Read canonical comma-separated full commit IDs (`rules/contract-phases.md:31`,
`workflows/spec-run.md:895,937`) and historical entries with summaries. Split on
commas followed by a space. A full bare ID begins an entry, as does a legacy piece
matching `^[0-9a-f]{7,40} [a-z]+(\([^)]*\))?: `. Join other pieces only to a preceding
legacy summary, restoring the comma and space. Support mixed lists in order.
Resolve each ID with `git rev-parse --verify --quiet <sha>^{commit}`, requiring a
unique commit and the complete object name for bare IDs. Read the actual type
before the optional scope from its subject with `git cat-file commit`. Reject malformed
pieces, unreadable commits, unknown types and disagreement with a legacy type
with exit 1 `commits-invalid` whenever the frozen set or attempt commits are read.
Use full resolved IDs for comparisons.

### DM-15 Allowed paths

The union, sorted, of the leaf block's `target_files:` entries and the leaf description's
`## Scope` line starting `Target files:` (split on `,`, trimmed), each resolved against the leaf's
`working_dir:` and kept only when inside the work tree of `WORK_DIR`; minus every frozen test path.
New files are never allowed paths; a repair creates new files only as test files at stage `red`.

### DM-16 Progress

Let `P` be the open finding ids of the record the attempt answered and `R` the recheck record.
`resolved` = ids of `P` whose `R` outcome is `resolved`; `remains` = `remains` or `owner-decision`;
`withdrawn` = `withdrawn`; `owner_accepted` = `owner-accepted`; `new` = findings of `R` with status
`open` whose id is not in any earlier record of the episode; `repeats` = members of `new` whose
`same_as` chain (followed through earlier records of the leaf) reaches an id of the episode;
`regressed_obligations` = obligations `verified` or `carried` in the answered record and `failed` or
`unverified` in `R`. Progress: `resolved` when `R` verdict is `DONE`; `regression` when
`regressed_obligations` is non-empty or `new` minus `repeats` contains a `critical` or `important`
finding; `progress` when `resolved` is non-empty; `no-progress` otherwise; `not-assessed` without
`R`. Progress is recorded and reported; it never grants an additional slot.

### DM-17 Leaf test mode

`n-a` when `atomic-tests: n-a`; `pre-tdd` when the field is absent; `characterize` when a notes entry
starts with `tdd: characterize — `; otherwise `ordinary`.

### DM-19 Worker ownership on recovery

The Orchestrator's observation for an Implementer or an interrupted Validator is one of
`live`, `ended` or `unknown`. An affirmative response from the exact harness worker
or a harness lifecycle record matching its worker identity and invocation is evidence.
A terminal response or lifecycle record must establish the worker cannot write again.
An empty worker listing, a missing handle or a new session alone gives `unknown`. The
owner can resolve an unknown only by recording affirmative evidence of termination or
confirming no worker started, consistent with DM-4. A changed branch, newly written
review or clean tree is evidence about the candidate only.

If a reservation lacks its `DISPATCHED` line, the Orchestrator may recover it
from a harness launch acknowledgement or lifecycle record positively correlated to
that exact reservation and its original invocation. Correlate by the attempted spawn
identity and immutable repair contract reference recorded in the current tool result
or a recoverable host event. A supplied ID or candidate SHA alone cannot identify a
launch. Pass the recovered identity to `dispatch`, append its line and rerun
`status`; record it even if that worker later ended. Without affirmative evidence
leave the reservation pending for DM-4's proven no-spawn cancellation or owner
resolution. Never call spawn to resolve ambiguity.

For a confirmed `live` worker, wait for its current event without spawning another.
Resume that same worker at a known RED checkpoint only after the permission gate and
exact commit check. For `unknown`, stop `repair-worker-unknown`, preserve all evidence
and leave the episode open. For a confirmed `ended` worker, use the existing record
only if it passes DM-7 and the C-5 provenance rule. Otherwise apply the resume table:
record the ended Implementer without recreating it, or run a fresh independent recheck
if the candidate qualifies and no Validator can still write to it. Existing session
permission and owner gates apply to every next action.

### DM-20 Independent check and close dispatch evidence

The Orchestrator uses DM-1's write-once save procedure for
`<task>/repairs/validation/<attempt_id>.<phase>.<n>.intent.json` plus its `.dispatch.json` and `.result.json` siblings.
Phase is `check`, `propose` or `close`; positive sequence `n` starts at 1 per phase. An
existing intent uses its sequence until the phase is reconciled. Each replacement
after confirmed worker termination uses the next sequence, while a proven non-dispatch
can reuse the same intent. A check that actually started is never dispatched again.
Both are canonical JSON. Intent fields are `schema_version: 1`, `attempt_id`, `phase`,
`seq` (the same integer as the filename), `branch`, `worktree_id`, `head` and `review` (DM-2 reference to the answered review
for `check` or the accepted recheck for `propose` and `close`). Dispatch fields are
`schema_version: 1`, `intent_sha256` (exact intent file bytes) and `worker_ref`
(DM-3 worker reference or null). The only writer is the Orchestrator. An
acknowledged dispatch is saved before the Orchestrator acts on worker output.
Its digest is the SHA-256 of the canonical dispatch file bytes. The Orchestrator
saves the result receipt only after receiving or recovering a matching terminal
harness response for that dispatched worker, never from an unbound review file
or progress marker. Result fields are `schema_version: 1`, `dispatch_sha256`,
`review` (DM-2 reference or null), `leaf_delta` (the canonical phase-specific
leaf-block delta, or null when none), `proposal` (the canonical proposal/workflow
delta for `propose`, otherwise null), and `close` (null or
`{"reviewed_delta": <canonical plan status delta>, "composite": <canonical composite return or null>}`).
A successful check returns its exact published review reference and, for tracked
state, the matching verdict and notes delta. A blocked check returns no review
reference and uses its exact DM-8 blocker marker. A normal proposal returns the original review reference and canonical proposal
and marker deltas. The Orchestrator applies these once before preparing close.
A normal close returns the same review reference, its canonical close delta,
and its composite return when
the existing close workflow invokes one. The Orchestrator stores only canonical
delta/outcome fields already authorized by those workflows. Worker transcripts and
reasoning never enter these files.
A save conflict or diagnostic write failure stops using C-9; the Orchestrator
reconciles worker ownership before acting on the saved intent again. Files
follow DM-1's retention through dispatch, outcome and canonical close. A missing
or inconsistent record of a phase already known to have started stops `repair-state`.

A persisted intent with missing dispatch evidence is not permission to send again.
Under DM-19, once positive evidence confirms the phase was never dispatched, it may
be sent under that same intent. If the worker ended, consume its canonical output
only after checking candidate and phase identity. A confirmed-ended check that
published no valid recheck is a `recheck-unrecorded` stop. When an ended close is incomplete with no unresolved shared delta, resume on the same
candidate under current permissions at the canonical proposal or close marker with
the next close sequence. When `atomic-validation: complete` is present, never restart
the close step. Require the bound close receipt. Under C-5 step 13, apply or
recognize its exact reviewed delta, then apply or recognize the canonical composite
return and its shared effects. This is the existing 4.4 result handling performed
before releasing the repair fence; never invoke composite validation again just to
recover its return. Save `<attempt_id>.close.<n>.applied.json` as DM-1 canonical
JSON with `schema_version: 1`, `result_sha256` (SHA-256 of the bound close receipt
bytes), `plan_sha256`, `task_state_sha256` (current exact file hashes after
effects), `release` (`ready` or `composite-stop`) and `composite_id` (DM-3 PARENT). Save,
then append FINALIZED
for the accepted head. On resume, reconcile the effects against the existing
result or applied receipt before writing FINALIZED. The ordinary 4.4 path consumes
that recorded result without applying effects or invoking integration again.
A composite stop remains a canonical stop, including after resume; FINALIZED
records that outcome rather than treating it as permission to continue. A crash after the worker changed the progress block but before its return
was captured stops `repair-close-recovery-required` until the bound terminal response
is recovered. If that terminal response cannot be recovered, this repair route
remains stopped. An owner statement about inferred effects cannot authorize this
`finalize` call; independently authorized work outside this route uses its own
canonical evidence and does not mark this checkpoint FINALIZED.
Unknown worker ownership stops first under DM-19. Explicit owner-approved outside
resolution under REQ-59 is a separate path and cannot be consumed as the repair review.

### DM-21 RED continuation evidence

The Orchestrator saves one write-once intent
`<task>/repairs/continuations/<attempt_id>.intent.json` with
`schema_version: 1`, `attempt_id`, the attempt's original `worker_ref` (DM-3 or
the still-live invocation handle), and exact `test_commit` Git object ID, before
sending the single RED continuation. The writer then saves a write-once
`<attempt_id>.sent.json` with `schema_version: 1` and `intent_sha256` only
after affirmative harness delivery acknowledgement. Both are canonical JSON, saved
as DM-1 records. A sent marker bars another message. Missing sent evidence after
the intent stops `repair-continuation-unknown` unless the harness positively proves
no delivery and the same worker is confirmed live at that exact RED checkpoint.
If it did receive the message, record acknowledgement recovery and await it.
If the worker is confirmed ended, do not send again; follow DM-19 and the outcome
route for the existing commit.


### DM-22 Exact effort request and outcome binding

Use the normal spec 018 C-4 preparation. When the Orchestrator materializes the
decision key before reservation, it captures its canonical resolver request and
exact returned decision together as a temporary immutable input to `reserve`.
On successful reserve output, save those same bytes as the write-once DM-1 file
`<task>/repairs/effort/<attempt_id>.json` before the contract and ledger line.
The object is
`{"schema_version": 1, "request": <018 DM-6>, "decision": <018 DM-7>, "key": <018 DM-5 key>}`.
The sole writer captures the request actually passed and the response actually
returned by that same local resolver call. A later substituted or stand-alone
response cannot become this receipt. The durable file is named for the proposed repair attempt. Its temporary input
is outside the numbered repair directory, so it cannot progress the attempt
sequence before reservation. If durable save succeeds but a later reservation
write does not, the orphan number is skipped under REQ-62; it cannot be rebound
or overwritten.

For the proposed attempt validate that the request and decision have identical
harness, resolved spawn model or `session-default`, role `implementer`, stage
`execution`, leaf scope and leaf kind. Match the key to the newest persisted
spec 018 DM-5 DECISION line for that scope and role, require it unused by every
earlier repair envelope or reservation, and compare its complete mapping,
including current decision audit fields, to the embedded decision.
Require request `escalation: null` unless this is an escalated slot with an
owner-declared effort. In that case the request's `escalation.value` must equal
the value in the pinned owner policy file and its `escalation.reference` must
equal this exact repair attempt ID. The current authorized parameter and the
018 bound-decision check must still match before dispatch. Store the envelope's
SHA-256 with the key in DM-8 so a resume verifies the same evidence rather
than recomputing a different resolution. The helper verifies these stored
bindings. It does not re-invoke the resolver or infer tool permission.

### DM-23 Tracked repair bookkeeping

This exception applies to an already-started active repair in a single
repository that tracks the task files. In the supported multi-repository
layout the shared task state is outside each declared worktree
(`workflows/spec-run.md:948-950`, `scripts/repo-set.py:308-320`), so each
repository uses its existing preflight without this exception. It permits no Git mutation. The Orchestrator
remains the sole writer of tracked state for this route. At the repair and
validation handoffs, workers return the changes to their own leaf block,
verification notes, and any canonical proposals/composite effects as deltas,
instead of editing those files directly. For an atomic close that triggers composite
validation, use the exact projected state formed by the accepted leaf's canonical
close delta plus the unchanged recorded sibling blocks. The composite guard takes
that projected leaf status only through the active repair-close handoff, after the
exact outcome is accepted. Every other sibling and the recorded composite
membership use the existing checks (`workflows/atomic-validation-close.md:55-69`,
`workflows/composite-validation.md:33-49`). No projected state is written by the
Validator. Apply the verified leaf delta before applying the composite return.
Continue to publish the existing
spec 017 immutable review records through its helper. Its notes delta is
applied by the Orchestrator only after canonical publication. A worker write
outside that handoff cannot be accepted as authorized bookkeeping.

**Tracked check initialization.** At active tracked 4.3 entry and before
any repair recheck, the Orchestrator performs the existing atomic-check guard
with its usual authorization and stop conditions. After that guard and before
the Validator can launch a check, the Orchestrator saves a `source.kind:
"check-init"` bookkeeping intent and applies the exact spec 017 C-5
initialization, `atomic-validation: in-progress`. On a rerun include
`last_action: verification check pending` in the same update. Reset only an
existing `blocker:` beginning `verification check `. The intent binds this
leaf, branch, HEAD, worktree and the current or proposed episode. A recheck
also names the reserved attempt. Persist this exact state after the guard and
before dispatch; the Validator verifies it before launching any check.
Do not run the generic check's initialization write a second time in this
route. The Orchestrator still supplies the standard independent review inputs.

For the initial Validator, retain a write-once dispatch intent and acknowledgement
for the `check-init` candidate and leaf using DM-20's `check` envelope.
Use the prospective `episode_id` in place of an `attempt_id` in the file names
and identity field solely for this pre-episode phase. The initial check has
no repair attempt or slot. The DM-20 identity and candidate rules otherwise
apply and the bound review field is null until publication. Distinguish
no launch, live, ended and unknown under DM-19 before any resume dispatch.
An acknowledged first check is never duplicated. Use its bound original
terminal response and immutable review, or the existing blocker/unknown
stop, as dictated by current evidence. For NEEDS WORK, the durable OPENED line transfers ownership of this prospective
checkpoint to the new episode when the bound NEEDS WORK review is usable. For DONE, a
canonical blocker, or NEEDS WORK without a usable review, retire it after
applying the exact canonical terminal state and its marker through DM-23. A
NEEDS WORK without a usable review uses the corresponding spec 017 DM-8
no-record marker and keeps the existing NEEDS WORK stop. Retire by saving `<episode_id>.check.<n>.retired.json` with `schema_version: 1`,
`result_sha256` (the bound terminal receipt bytes), and `applied_sha256` (the
last applicable DM-23 state intent after digest), after the canonical status
and marker have been applied. Keep the retired intent and its evidence
readable as history. `pending` ignores a verified retired initial check; if an
ordinary rerun is authorized by the existing guard, a new initial check uses
the next `n` without consuming a repair slot. A DONE result follows the
ordinary proposal and close path without opening an episode.

**Tracked opening.** On NEEDS WORK the Validator publishes the immutable
spec 017 record, writes its classification draft and returns the exact canonical
failure/status and notes delta instead of writing tracked state. It cannot enter
proposal or close. Once that worker is confirmed ended, the Orchestrator supplies
the bound initial verdict to `open --initial-verdict`. The helper evaluates the
canonical note for that exact published NEEDS WORK review in a projected state,
validates the review as DM-7 requires and returns its exact `OPENED` line. Combine
the failure and notes delta with the OPENED append into one tracked `state.md`
replacement, saved before the write as the DM-23 `source.kind: "opening"`
intent. Its before digest must equal the applied `check-init` after digest.
The bound source is that exact initializer, the original terminal response
from the prospective DM-20 dispatch, the immutable review and the helper output. If no valid
review can open an episode, apply the bound failed-status and exact DM-8
no-record marker through DM-23, retire the prospective check, then use the
existing NEEDS WORK stop. This path writes no opening intent or episode.
On resume the retired receipt suppresses replay of that result or dispatch
of a duplicate check for that same invocation. A later ordinary rerun needs
its separately satisfied existing guard and new invocation evidence.

The `check-init` intent validates from the tracked state bytes at current HEAD. Accept
an existing ordinary append of the exact current implementation commit to the
same leaf's `commits:` only when that is the sole difference from those bytes,
the full SHA equals HEAD and its type and staged scope are verified under the
existing test/implementation commit contract (`workflows/spec-run.md:903-947`).
Record the exact canonical commit entry in the initializer and verify that
deterministic prefix before accepting its before digest. From then on the
only accepted pre-opening state is the exact persisted initialization from
that intent, plus any already proven later intent. Any other dirty bytes
take the ordinary clean-tree stop.

Before OPENED, `pending` recognizes the prospective `check-init` and
optional `opening` intents for the next unused episode, selects that leaf,
and performs only a structural check. Reconcile the initial check owner as
well as any pending write. A crash before the initialization reaches disk
replays its exact after image before a proven not-started check can dispatch.
A completed check initialization is never replayed onto newer state. A
prepared opening intent takes precedence once the check owner is reconciled
and its exact terminal response is bound. `recover-bookkeeping` validates its recorded branch,
worktree, HEAD, before/after bytes, exact bound review and normalized published
notes before replay. Apply the combined write once under the single writer.
If it already happened, match the after digest and OPENED line and advance
without appending again. A malformed intent cannot enter ordinary dispatch.
Disabled repair does not replay it.

Before any repair-driven write to a tracked task record, save a write-once intent
`<task>/repairs/bookkeeping/<leaf_id>/<n>.json` using DM-1. This includes an
`OUTCOME`, `CLOSED` or `FINALIZED` ledger append, canonical atomic or composite
status writes, and allowed plan or task description deltas. Use one record
per file replacement and monotonically increasing positive `n` for that leaf.
Fields are `schema_version: 1`, `leaf_id`, `episode_id`, `attempt_id` (or null
before reservation), `branch`, `worktree_id`, `head`, `path` (task-relative),
`source` (object with `kind`, exact bound helper output or canonical worker
delta, and any role, checkpoint, observed response and receipt references needed
to re-verify that update), `before_sha256`, `after_sha256`
and `after_base64` (exact replacement bytes, bounded by NFR-04, RFC 4648 standard
base64 with padding). State and plan paths must be the existing task files.
A tracked composite description must be the exact parent description named by
the canonical close result. Recompute `after_sha256` and verify that applying
the recorded source change to the verified before bytes yields exactly the
after bytes. Review notes and verdict changes require the matching published
record or canonical blocker output. Plan and composite changes require the
canonical return under DM-20. The helper never trusts arbitrary replacement
bytes or changes to unrelated task sections. Preserve file modes. Actual
file replacement uses compare-before plus atomic rename. Read-only recovery
recognizes exact before or after bytes and applies only a still-pending
authorized write, once, under the existing single writer.

The special preflight checks the exact pinned candidate branch, worktree and
HEAD before considering dirty task files. Require an unchanged index, no staged
changes, no conflicts, and every changed tracked path to be an unstaged
regular-file content edit in the exact currently bound task. For each path,
its ordered applicable intent chain starts at its bytes in current HEAD,
with only the explicit first-transition commit suffix above where applicable,
and each next before digest equals the prior after digest. Disk bytes must
match a verified prefix of that chain. A completed write's source also must
match its durable repair checkpoint. A saved but unapplied intent may still
match its before digest and is replayed only after worker ownership and
normal permission gates. A bookkept test or fix commit starts a new base
from its own exact committed tree; prior recorded effects remain history.
The proof tolerates no change to the tracked code or tests, file modes,
file names, deletions, unknown bookkeeping bytes, unrelated repositories or
unexpected Git tips. Normal untracked behavior and every other preflight
condition continue to apply. A missing, mismatched or unreadable proof
produces the existing clean-tree stop. No stash, metadata commit, restore
or reset is used to clear the gate, and HEAD stays the reviewed object.
If a validated repair bookkeeping file is still dirty after FINALIZED, the
same proof may be used on active resume on that unchanged candidate before
the next ordinary leaf is selected.

## Contracts & Interfaces

### C-1 Command line

```text
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" version
python3 -I … check-policy --policy FILE [--harness claude|codex]
python3 -I … status   --work W --task T --leaf L [--policy FILE | --no-policy] --harness H
python3 -I … status   --work W --task T --leaf L --recovery-only
python3 -I … pending --task T
python3 -I … recover-bookkeeping --work W --task T --leaf L
python3 -I … finalize --work W --task T --episode E
python3 -I … next-action --work W --task T --leaf L --event EVENT.json
python3 -I … open     --work W --task T --leaf L --review R [--policy FILE | --no-policy]
                      [--initial-verdict FILE]
python3 -I … classify --work W --task T --episode E --review R --draft D
python3 -I … reserve  --work W --task T --episode E --slot local|escalated --harness H
                      [--policy FILE | --no-policy] --model MODEL.json [--local-model LOCAL.json]
                      [--effort DECISION.json] [--context-answers A.json] [--packet-digest D]
                      [--task-contract-hash H]
python3 -I … dispatch --work W --task T --attempt A [--worker-ref ID]
python3 -I … check    --work W --task T --attempt A --stage red|green
python3 -I … outcome  --work W --task T --attempt A [--worker reported|blocked|lost|provider-stopped]
                      [--blocker CODE] [--review R | --recheck-unrecorded] [--policy FILE | --no-policy] --harness H
python3 -I … cancel   --work W --task T --attempt A --reason spawn-refused|provider-limit|owner-confirmed-undispatched|permission-denied
python3 -I … close    --work W --task T --episode E [--terminal CODE --detail CODE]
```

- Argument forms: `--work` the absolute `WORK_DIR`; `--task` the task directory path; `--leaf` a
  `leaf_id`; `--episode` and `--attempt` DM-2 ids; `--review` and `--draft` file paths (absolute or
  relative to the current directory); `--harness` `claude` or `codex`.
- `MODEL.json` is spec 005's resolution report for the spawn (`status`, `requested`, `resolved`), or
  `{"status": "session-default", "requested": null, "resolved": null}`; `--local-model` (required
  for `--slot escalated`, forbidden otherwise) is the same for the local resolution;
  `DECISION.json` is the write-once bound effort envelope of DM-22. An extra or
  missing field, malformed DM-5 key or invalid embedded request or decision gives
  exit 2 `json-invalid`; a valid envelope that is mismatched for this dispatch gives
  exit 1 `effort-not-applied`. For `--slot escalated`, `reserve`
  applies C-8 steps 1–4 to these inputs and exits 1 with `escalation-unauthorized`,
  `model-unresolved` (a declared model whose `MODEL.json` status is not `resolved`),
  `effort-not-applied` (a declared effort whose decision does not resolve, or a missing
  `--effort`) or `escalation-identical`. `--worker` defaults to `reported` when the leaf notes hold
  a `tdd: repair green — <attempt_id>` entry and to `lost` otherwise; `--blocker` is required iff
  `--worker blocked`. `--recheck-unrecorded` requires a DM-20 check intent
  matching the current attempt and candidate, with no published post-attempt review or
  blocker entry. Only the Orchestrator may request it, after confirming worker end under
  DM-19. It emits the `recheck-unrecorded` outcome rather than `review-required`.
- `dispatch` prints the `DISPATCHED` line only for an outstanding reservation, using
  the optional DM-3 worker reference. The Orchestrator calls it only on affirmative
  dispatch acknowledgement. `cancel --reason permission-denied` is used only when a
  harness refusal confirms no spawn; it derives the close pair `stopped` /
  `permission-denied`. A failed call that may have dispatched is an uncertainty stop.
- `status --recovery-only` is allowed with the disable switch set and never needs a
  policy file or harness. It inspects DM-3 and the selected leaf's DM-20 and DM-21 files
  and returns next action `none` (no pending repair checkpoint) or `stop` with
  `repair-recovery-required` (open episode, any unresolved worker or an accepted
  episode lacking a valid FINALIZED line). Invalid or unreadable evidence refuses normally
  and the Orchestrator treats it as a recovery stop.
- `open --initial-verdict` is limited to DM-23's tracked opening. FILE is canonical
  JSON with `schema_version: 1`, `leaf_id`, `branch`, `worktree_id`, `head`,
  `review` (DM-2 reference), `verdict_delta` (canonical `atomic-validation: failed`
  and exact published review notes delta), `validator_ref` (bound original
  terminal response reference) and `initialization_sha256` (exact bytes of the
  DM-23 `check-init` intent). Verify the confirmed applied initializer, FILE
  and actual publication, then trial-apply its verdict delta in memory. Use that projected notes entry
  for DM-7 instead of requiring a prior tracked write. Apply the opening
  `leaf-state` predicate to that verified projection. It must have
  `atomic-execution: complete` and `atomic-validation: failed`; the persisted
  leaf remains `in-progress` until the combined write. Ordinary `open` and
  all `reserve` calls use the persisted block. Only an exact valid
  projection can produce an OPENED line. This option is unavailable for a
  later review and all ordinary finding and contract checks still apply.
- `pending` reads the task ledger across all leaves without Git or a policy file,
  including when disabled. It returns `pending_leaves` (sorted leaf identifiers
  from DM-23's eligible prospective check/init or opening intents, an open episode,
  an accepted episode lacking FINALIZED, or an unfinished validation/continuation
  intent). It detects named missing evidence for
  a pending episode as `ledger-invalid`. Also return `composite_stops` (sorted
  leaf IDs with FINALIZED `composite-stop` whose matching parent has no later
  canonical resolution). Match the parent from the FINALIZED line to the actual
  plan. A reviewed parent with
  `integration-validation: complete`, or an already recorded approved D8 route
  whose effects match current state, delegates onward to the existing composite
  flow (`workflows/composite-validation.md:74-89`, `:91-138`). Until then preserve
  the recorded stop, including where resolution is uncertain. Unknown repair
  files outside a known episode fail closed. The sequential Orchestrator routes a pending leaf to
  its recorded repository before resume. More than one pending leaf is
  `repair-state` under the single sequential writer.
- `recover-bookkeeping` is a read-only DM-23 proof command. It exits 0 with
  `branch`, `head`, `worktree_id`, `authorized_paths` (sorted task-relative paths)
  and `pending_writes` (record paths in replay order) only if the examined candidate
  and every dirty tracked path pass DM-23. It never replays a write. A mismatch
  exits 1 `tree-changed` and names the failing paths. It requires an active
  policy at the call site and is unavailable with the disable switch set.
- `finalize` emits the DM-3 FINALIZED line after re-reading the accepted candidate,
  the exact matched DM-20 close result and applied receipt and their corresponding
  current shared state. It is allowed only after CLOSED accepted, emits no duplicate
  once FINALIZED exists, and refuses `attempt-state` for absent/mismatched proof.
- `next-action` is the deterministic pre-effect gate used from C-5 for every
  repair-related Implementer or Validator spawn, RED continuation, recovered dispatch,
  and inactive recovery decision. EVENT is canonical JSON with exact fields
  `schema_version: 1`, `action` (`prepare-implementer`, `prepare-check`, `prepare-propose`, `prepare-close`,
  `spawn-implementer`, `continue-red`, `spawn-check`, `spawn-propose`, `spawn-close`,
  `recover-dispatch` or `inactive-resume`),
  `attempt_id` (DM-2, including the proposed ID for `prepare-implementer`, or null
  only for `inactive-resume`), `permission` (`allowed`,
  `denied` or `unknown`), `ownership` (`not-started`, `live`, `ended` or
  `unknown`), `delivery` (`not-sent`, `acknowledged`, `unknown` or null if
  inapplicable) and `worker_ref` (DM-3 form or null). The Orchestrator supplies
  affirmative evidence from the actual matched harness action for any state other
  than unknown. The helper cannot authenticate that observation or make a call.
  It re-reads the candidate and relevant DM-3, DM-19–DM-21 checkpoints.
  Malformed events exit 2 `json-invalid`; otherwise exit 0 with the standard envelope,
  `decision` (`permit`, `wait`, `record` or `stop`), `reason` (named C-9 stop or
  null), and `phase` (`check`, `propose`, `close` or null). Act on the first matching rule:

  | Condition | Decision |
  |---|---|
  | Inactive recovery | C-1 recovery-only result, `permit` for ordinary flow only if none, else `stop` |
  | Candidate or persisted checkpoint malformed or mismatched | `stop` with the specific C-9 stop, or `repair-state` |
  | Recover-dispatch backed by an affirmative matching started worker | `record` to append only a missing dispatch line |
  | Recover-dispatch without that evidence | `stop` with `repair-dispatch-unknown` |
  | Prior could still write and action would create another writer | `wait` for a confirmed live identity; `stop` on unknown |
  | RED intent exists, delivery acknowledged | `record` a missing delivery receipt; if present, `wait` |
  | RED intent exists, delivery unknown | `stop` with `repair-continuation-unknown` |
  | Current permission denied or unknown for the contemplated tool call | `stop` with `repair-permission-unavailable` |
  | `prepare-implementer` with the next eligible ID and no pending reservation, `prepare-check` with an ended qualifying attempt, or `prepare-propose` / `prepare-close` with the exact accepted current candidate and preceding durable phase results | `permit` to save the matching reservation or phase intent only |
  | External `spawn-implementer` lacks its durable reservation, `spawn-check`, `spawn-propose` or `spawn-close` lacks its exact intent, or `continue-red` lacks its matching intent | `stop` with `repair-state` |
  | Other required phase, proof or reservation absent | `stop` with `repair-state` |
  | Fresh permission and the exact armed C-5/DM-19–DM-21 preconditions pass | `permit` for the exact external action only |

  `next-action` remains read-only. Its inactive-resume action remains available
  when the switch is off; every other action respects the switch. A caller must
  stop or wait on any non-permit result before invoking an external tool. It may
  save existing acknowledged evidence on `record` without another external call.

- `close` without `--terminal` derives the closing line from the ledger when the last outcome
  record or classification record names a terminal and no `CLOSED` line follows (recovery after an
  interruption), or when REQ-59 applies (`resolved-outside` / `leaf-complete`), or when the second
  `spawn-refused` cancellation of a slot exists (`stopped` / `dispatch-refused`); otherwise it exits
  1 `attempt-state`. Also derivable: a `provider-limit` cancellation → `stopped` /
  `provider-stopped`, or a `permission-denied` cancellation → `stopped` / `permission-denied`. `--terminal` with `--detail` is accepted only for the pairs the Orchestrator
  decides: `ineligible` / `intent-unresolved`, `escalation-unavailable` with `escalation-unauthorized`,
  `escalation-identical`, `model-unresolved`, `effort-not-applied` or `resolver-unusable`, and
  `stopped` / `tree-changed`; any other pair → exit 2 `usage`.
- `version` prints `{"ok": true, "subcommand": "version", "schema_version": 1, "record_schemas":
  {...}, "registries": {...}}` with the registries of C-4.
- Git runs with `GIT_OPTIONAL_LOCKS=0`, `GIT_TERMINAL_PROMPT=0`, `LC_ALL=C`, no pager, using only
  `rev-parse`, `status`, `diff-tree`, `rev-list`, `merge-base --is-ancestor`, `cat-file` and
  `ls-files`. No clock, random value or environment value other than `PATH`, `HOME`,
  `XDG_CONFIG_HOME`, `ORCHESTRAIL_HOME` and `ORCHESTRAIL_REPAIR_POLICY` is read.

### C-2 Exit codes and reason codes

| Exit | Meaning | Codes |
|---|---|---|
| 0 | Completed; the printed result may report `eligible: false`, violations or a terminal | — |
| 1 | Refused | `ledger-invalid`, `commits-invalid`, `episode-open`, `reopen-required`, `review-unavailable`, `review-invalid`, `leaf-state` (the leaf is not `atomic-execution: complete` with `atomic-validation: failed`; use the verified projection only for `open --initial-verdict`, otherwise use the persisted block), `slot-exhausted`, `slot-order`, `attempt-pending`, `escalation-unauthorized`, `model-unresolved`, `effort-not-applied`, `escalation-identical`, `context-answer-missing`, `tree-changed`, `attempt-unknown` (no such attempt), `attempt-state` (the subcommand does not fit the attempt's or episode's last line), `review-required`, `policy-invalid` (`open`, `status`, `reserve`, `outcome` given an invalid policy file), `policy-changed` (REQ-78), `cancel-unauthorized` |
| 2 | Invalid invocation | `usage`, `path-invalid`, `input-too-large`, `json-invalid` |
| 3 | Unavailable | `runtime-unavailable` (Python < 3.11; the entry file as a whole uses only syntax older Python 3 interpreters parse and loads 3.11-only code after the check, so this code, not a syntax error, results, as spec 020 A-26), `git-unavailable`, `not-a-repository` |
| 4 | Disabled | `disabled` (`ORCHESTRAIL_REPAIR_POLICY` disabling per REQ-11, e.g. `=off`; every subcommand except `version`, `check-policy` and `pending`, `status --recovery-only` and `next-action` for `inactive-resume`) |

### C-3 Parsing rules

Headings, sections, list items and leaf blocks follow spec 017 C-3
(`.ai/specs/completed/017-scoped-verification.md` C-3); notes entries follow spec 015's note-entry rule
(`.ai/specs/completed/015-orchestrator-overhead.md` Data Model → Note entries). The `## Solution Design` extent for
`design_sha256` runs from its heading line to the line before the next `## ` heading. The ledger
section is the single `## Repair Episodes` heading outside fences; a second one → `ledger-invalid`.

### C-4 `rules/contract-repair.md`

Front matter `description: Repair contract — bounded local repair after NEEDS WORK, escalation and
ledger`, `load: on-demand` (spec 011 DM-2; kind `contract` from the file name, no name-map row, no
`trigger:`). Sections `## Repair loop`, `## Classification`, `## Repair attempt`,
`## Ledger`, `## Stop classes`. Anchored lines, each exactly once:

```text
Repair policies: bounded-local
Repair slots: local 1 | escalated 1
Repair classes: local-defect | test-missing | missing-context | test-basis | infrastructure | contract-divergence | hard-stop
Repair reproductions: frozen-test | failing-check | new-test | coverage | inspection
Repair outcomes: accepted | rejected | no-change | worker-lost | worker-blocked | provider-stopped | scope-exceeded | frozen-tests-changed | foreign-change | contract-changed | recheck-blocked | recheck-unrecorded
Repair terminals: accepted | exhausted | ineligible | escalation-unavailable | violation | contract-changed | stopped | resolved-outside
Repair blockers: contract-mismatch | not-reproduced | infrastructure | evidence-gap | red-not-established | repair-scope | test-basis | contract-question
Repair disable: ORCHESTRAIL_REPAIR_POLICY=off
Repair exit codes: 0 completed | 1 refused | 2 invalid-invocation | 3 unavailable | 4 disabled
```

`## Classification` also holds, verbatim: "Classify conservatively: when you cannot show that a
finding is local, use contract-divergence." `## Repair attempt` holds, verbatim: "Never edit a
frozen test, the description, plan.md or another leaf; create new files only as new test files
before any fix; never run git." The drift check (AC-35) splits each line after `: ` on ` | ` and
compares it with `version`'s registry of the same name. Where spec 013's 700-word limit is in force
and the rule exceeds it, the sections move into `rules/contract-repair-<section>.md` files, each
keeping its heading and anchored lines.

### C-5 Repair loop (`contract-repair → ## Repair loop`, performed by the Orchestrator)

0. **Step 0.** Resolve the policy state per REQ-10–REQ-14. On potential active
   repair resume only, resolve the existing task and repository read-only ahead of
   the clean-tree decision, without starting Discovery. Run every existing preflight
   and owner gate (`workflows/spec-run.md:204-226`). A sole clean-tree failure
   due to documented task bookkeeping may be satisfied by `recover-bookkeeping`
   for that exact leaf and pinned candidate (DM-23). This exception is only for
   a single repository with tracked task state. In multi-repository mode every
   declared repository retains its existing preflight, including its clean-tree
   check (`scripts/repo-set.py:308-320`, `:336-365`). Every other check still stops.
   Before selecting any leaf, scan the entire task with `pending` when its repair heading or files
   exist. This includes leaves already marked reviewed. Route a reported
   `composite_stops` item to its existing composite stop before any normal
   dispatch. With one pending leaf and
   active policy, route it to its recorded repository, then run `status` and
   reconcile DM-19–DM-21 before any later dispatch. A pre-OPENED intent requires
   the DM-23 first transition before `status` can choose another action.
   Re-read DM-23 after ownership
   and permission gates and apply only its still-pending exact deltas before
   advancing, without moving HEAD. If the only remaining repair data is a
   finalized dirty transition, use the same proof before ordinary leaf
   selection; it cannot reopen or repeat a completed phase. With no pending leaf the active
   flow may use ordinary `status` for the chosen sequential leaf. With inactive
   policy a pending checkpoint, invalid evidence or unavailable helper stops
   `repair-recovery-required` without any worker call or mutation, even when the
   pending leaf is already reviewed. A legacy task without repair evidence uses
   the existing default. Re-enable the policy to reconcile outstanding work or
   use the existing owner authority and independent verification.
   On dry-run, perform only `version` and, when applicable, `check-policy`; report the
   state even if there is no plan or further work cannot start. Existing best-effort
   run telemetry is unaffected.
1. **Validator spawn (4.3).** For the active tracked route, journal and apply
   DM-23's check initialization after the guard and before dispatch. Under any
   active policy add to the Validator's instruction: "Repair policy active:
   on NEEDS WORK, write the classification draft per
   `contract-repair → ## Classification` before stopping."
2. **NEEDS WORK.** For tracked task state, use DM-23's first-transition
   `open --initial-verdict` to prepare and apply the combined landing of the
   initial verdict and OPENED line. For a pending first intent, validate and replay
   it before calling `status`. Otherwise `status` → `open`: run `open`; append
   `line`. Refusal → stop (C-9).
3. **Classify.** `classify` with `--draft <task>/repairs/drafts/<leaf_id>.classification.json`;
   save `record`; append `line`. `eligible: false` → append its `close_line` and stop (REQ-26).
4. **Context.** For `missing-context` findings, ask the Arbiter (REQ-27, REQ-28); write
   `<task>/repairs/context/<next_attempt_id>.json`.
5. **Resolve.** Slot from `status`. Always compute the leaf's ordinary model resolution
   (`workflows/spec-run.md:437-475`), called the *local resolution*. Local slot: use it and a
   spec 018 decision with `escalation: null`. Escalated slot: C-8 steps 2–3. A spec 018 `stop`, or a
   local resolution that stops, is that existing stop (no repair ledger line; the episode stays
   open). Use spec 018 C-4 steps 1–4 to prepare before admission and its bound-decision checks before dispatch. Record a usable effort stop before stopping and never swap a booked decision. Spec 018 resolver unusable while an escalation declares `effort` → `close --terminal
   escalation-unavailable --detail resolver-unusable`, append, stop.
6. **Pre-dispatch and packet.** Use `next-action prepare-implementer` to check the
   exact prospective permissions before saving any reservation. A permission denial stops before saving a
   reservation. A prepared 018 effort decision is materialized with its key only after
   admission and before reservation, as specified by 018 C-4. Then use spec 014 `packet --role implementer --predecessor <digest of the leaf's latest
   implementer context-packet entry>` with its DM-11 entry.
7. **Reserve.** `reserve`; on exit 0 save the DM-22 envelope when present, then save
   `record` (`saved` proceeds; `duplicate` proceeds only when no `RESERVED` line names
   the attempt yet), and append `line` (REQ-30, REQ-31). Any failed save bars dispatch.
   On exit 1 follow
   the reserve-refusal table below.
8. **Plan row and spec 015 record.** Set the plan row per REQ-35; on the spec 015 helper route run
   `attempt --role implementer` and save it.
9. **Spawn.** A fresh Implementer with the REQ-36 inputs and the instruction: "Run `/atomic-execution-repair
   <description> --contract <contract path>`; when it reports RED, stop and wait; one message
   resumes you." Immediately before invoking the spawn,
   require the armed `next-action spawn-implementer` against the saved reservation. If it is now
   denied, cancel as `permission-denied`, close and stop. Other post-reservation
   effort capability or field drift stops without a call or replacement decision; preserve
   the reservation and use the dispatch uncertainty recovery path (018 C-4). On an affirmative acknowledgement
   append the line from `dispatch` (REQ-32). A proven non-dispatch refusal goes to
   `cancel` per REQ-33, REQ-57 or REQ-76; an ambiguous response stops
   `repair-dispatch-unknown` with the reservation intact. When an ordinary refusal
   names spec 018's effort parameter or value, apply 018 C-4 step 7 in full.
   Record and report the keyed rejection only on explicit pre-worker refusal.
   An authorized retry omits all effort arguments, with `session.parameter: "absent"`,
   `parameter_name: null`, `values: null` and the prior `baseline_resolved` token as
   `retry_floor` when it differed from the refused value. An absent or unreadable
   audit suffix for a refused policy or escalation value stops automatic retry;
   an enforced minimum or prior floor can also stop it. A required effort component
   still has to pass C-8. No retry advances before ordinary 019 slot admission.
10. **RED.** On a RED report: `check --stage red`; no violation → commit `stage_paths` (plus allowed
    bookkeeping, REQ-40) as
    `test: <what the tests assert>` under `contract-git-flow → ## Commits`, append the SHA to `commits:`,
    check the continuation's current permission, save the DM-21 intent and require
    the armed `continue-red` gate to continue the same worker once.
    A denial or ambiguous delivery preserves the test commit, worker identity and episode. Any violation → `outcome --worker reported`.
11. **GREEN.** On a GREEN report: `check --stage green`; no violation → commit `stage_paths` (plus
    allowed bookkeeping) as
    `fix: <what was repaired>`, append the sha. `nothing-to-stage` as the only violation → no
    commit (a `coverage` repair whose new tests pass, or no change at all). Any other violation →
    `outcome --worker reported`. Blocker report → `outcome --worker blocked --blocker <code>`.
    Harness confirms the worker ended without a final response →
    `outcome --worker lost` (REQ-57 for provider limits). Ambiguous worker state stops
    `repair-worker-unknown`.
12. **Recheck.** After a GREEN report whose `check` passed or reported only `nothing-to-stage`:
    an attempt with at least one commit → recheck; none → `outcome --worker reported` (outcome
    `no-change`). Also when `outcome` exits 1 `review-required` for the first time for the attempt;
    a second `review-required` for the same attempt → stop with `repair-state`. Steps that already
    ran `outcome` (blocker, lost, violation) do not reach this step. Before recheck set the plan row to `done` if it is `blocked`, then build the Validator
    packet (spec 014 REQ-41). Use the default Validator role and independent inputs of
    4.3 with step 1's addition, but the instruction runs only `/atomic-validation-check`
    and returns. The only prior review is the one the attempt answered. Use the same
    task, frozen tests and candidate diff with no Implementer transcript, report,
    reasoning or model override. Require `prepare-check`, save the DM-20 `check`
    intent and, for tracked state, apply the DM-23 `check-init` transition after
    its guard. Require the armed `spawn-check` gate before calling the harness.
    Record its dispatch. Reconcile that worker
    via DM-19. Once it cannot write again, save its bound DM-20 result receipt.
    Apply the exact leaf notes and verdict delta under DM-23 when tracked. Then
    run `outcome --review <record>` if the canonical review published that record. A blocked check follows DM-10. A
    confirmed-ended check with no published record or blocker input goes to
    `outcome --recheck-unrecorded`. Recursively retrying a failed recheck is excluded.
    The check alone cannot propose, close, integrate or update the plan to reviewed.
13. **Outcome and finalization.** Save `record`, append `line`, then append
    `close_line` when present. On `continue` re-verify the accepted candidate under DM-7,
    including current branch, HEAD, worktree and the exact accepted record.
    Use separate DM-20 `propose` and `close` stages. For each, require the exact
    prepare gate, save the new phase intent and require its armed spawn gate.
    Dispatch `/atomic-validation-propose --batch` in the default Validator role,
    record its terminal result and apply its exact delta through the
    `pav-propose done` marker. Only then prepare and dispatch
    `/atomic-validation-close` on that verified checkpoint, using the same
    independent inputs and the exact accepted proof. On resume, reuse the
    persisted proposal result if already applied. A bare marker cannot prove
    the preceding phase.
    Preserve canonical atomic close, including its existing composite trigger. Use
    DM-20 to apply its reviewed delta and consume its composite return once,
    then save the applied receipt and append the line from `finalize`. Release
    dependent work only when that line is durable and its release is `ready`.
    A `composite-stop` follows existing composite stop rules. Step 4.4 uses the
    reconciled return and does not rerun integration or reapply the result.
    `classify` → step 3 with the new draft. `reserve-escalated` → step 5 (escalated).
    `stop` → stop (REQ-56).
14. **Report.** One line per attempt: `repair <attempt_id> slot <slot> model <requested> resolved
    <resolved|none> actual unknown effort <key|none> outcome <outcome> progress <progress> review
    <#seq|none>`; one line per episode: `repair <episode_id> closed <terminal> (<detail>)`.

Steps 10 and 11 keep the order: no `fix:` commit of an attempt precedes its `test:` commit, and the
repair Implementer edits no allowed path before its RED report (C-6 steps 2–3). No step polls a
running worker (spec 015 C-7 triggers apply). A git command never shares a Bash call with a write
of another step.

**Permission gate.** Invoke `next-action` with the current harness observation before
any gated call or recovery. Treat refusal as a stop and apply only its allowed action.
Use the live capability and session-permission observations for the
exact harness action, requested model, effort and role, including the accepted proposal and close phase. The owner flag and policy file
provide feature intent only. A missing tool, unknown support or denied permission stops
with `repair-permission-unavailable` and the action and reason. Keep the existing
authorization protocol if approval is required. Do not send the call while approval is
pending or denied, switch harnesses, accounts or models to get around it, implement
inline, or let a different worker satisfy the independent recheck. Preserve an already
dispatched attempt and its evidence. A harness denial confirmed before any dispatch
may be recorded using C-1 `cancel --reason permission-denied`. If approval status or a
post-call response is ambiguous about whether work started, route to the uncertainty
stop instead. Existing class-B, provider and git-rail stops take priority.

**Resume table** (`status` next action → Orchestrator action):

| Next action | Action |
|---|---|
| `none` | Continue the ordinary flow |
| `open` | Step 2 |
| `classify` | Step 3 |
| `reserve-local`, `reserve-escalated` | Step 4 when the classification has `missing-context` findings, else step 5 |
| `cancel` | `cancel --reason owner-confirmed-undispatched`; append; continue with the new `status` |
| `dispatched-pending` | Confirmed live → wait for the spec 015 trigger; confirmed ended with no final report → `outcome --worker lost`; unknown → stop under DM-19 |
| `red-checkpoint` | For a matching live worker positively attributable to this attempt and waiting at RED, verify the exact committed tests, keep the saved checkpoint, save a missing DM-21 intent and apply its delivery gate. A sent receipt only waits. If confirmed ended, use the existing ended-worker outcome path, including a fresh review of any qualifying commit. Unknown ownership stops; no recheck while a worker can still write. |
| `recheck` | Step 12, after DM-19 and DM-20 reconciliation |
| `finalize` | Step 13 finalization, after DM-19 and DM-20 reconciliation |
| `outcome` | `outcome --review <newest record>` when the newer DM-8 entry names a record, else `outcome` without `--review` (a `none` entry); worker defaulted by C-1; step 13 |
| `close` | `close --episode E`; append; `accepted` → `finalize` under DM-20; `resolved-outside` → continue only after its canonical outside close evidence; otherwise stop (REQ-56) |
| `stop` | On `dispatch-unknown`, apply DM-19's positive launch reconciliation before giving the C-9 stop. Other reasons use C-9. |

Uncommitted tracked code or unexpected task changes still stop at the ordinary
clean-tree preflight (`rules/contract-git-branches.md:16-24`, `workflows/spec-run.md:204-226`).
The exception at step 0 is only for verified DM-23 bookkeeping. After the worker
is confirmed ended, a commit absent from `commits:` is `foreign-change`. A clean
unchanged candidate goes to `outcome --worker lost` with source `unchanged-tree`.
Qualifying attempt commits go to independent recheck. Untracked leftovers outside
task bookkeeping still give `worker-lost-dirty` and are preserved.

**Slot selection.** Both `status` and `reserve` derive the same slot from the
episode policy, classified review and ledger. Before a non-cancelled attempt it
is the owner's `start`, defaulting to `local`; a confirmed cancel consumes no
slot. After a non-cancelled local attempt only the permitted escalation of REQ-52
remains. Confirm the episode and pending attempt first (`attempt-pending`), then
refuse used slots (`slot-exhausted`), a local slot after a non-cancelled escalation
(`slot-order`), and an explicit slot other than the sole next slot
(`slot-order`). Apply declared escalation authorization and model/effort checks
only after that order. Canceling twice for `spawn-refused` closes the episode
and offers no next slot.

**Reserve-refusal table** (`reserve` exit 1 reason → action):

| Reason | Action |
|---|---|
| `escalation-unauthorized`, `escalation-identical`, `model-unresolved`, `effort-not-applied` | `close --terminal escalation-unavailable --detail <reason>`; append; stop |
| `tree-changed` | `close --terminal stopped --detail tree-changed`; append; stop |
| `context-answer-missing` | Repeat step 4 once, replacing the context file; a second refusal → stop with the episode open (`repair-state`) |
| `policy-changed` | Stop with the C-9 `repair-policy-changed` message; leave the episode open |
| `policy-invalid` | Stop with the C-9 `repair-policy-invalid` message (the file changed after Step 0) |
| `slot-exhausted`, `slot-order`, `attempt-pending`, `leaf-state`, `ledger-invalid`, `commits-invalid` | Stop with the episode open (`repair-state`); these mean the ledger, the state or `status` disagree |

**General rule.** Any other helper exit 1, 2, 3 or 4 of any subcommand in this loop, and any refusal
not listed above, stops the run with the episode open and the C-9 `repair-state` message (REQ-75).

**Verbatim lines** of `## Repair loop` (each exactly once):

```text
Scope: the repair loop applies only to a NEEDS WORK verdict of a leaf validated through /spec-run step 4.3, including fix-task leaves and composite children run in the stack, never to a composite integration verdict.
Dependents: start no leaf that depends on the repaired leaf before its episode closes accepted or resolved-outside.
End: when an episode closes with any terminal other than accepted or resolved-outside, stop the run with the step 4.3 NEEDS WORK stop and report the repair lines.
Class B: an Arbiter answer without a citation is a class-B question; record it in ## Open Questions (batch), close the episode ineligible with detail intent-unresolved, and stop.
Saving: if saving a repair record ends with conflict or link-failed, append no line, spawn nothing, and stop with repair-save-failed.
Provider: a provider limit never leads to switching accounts, providers or models.
Dry run: with --dry-run, report the repair policy as active, inactive with its cause, or invalid, and append no ledger line and save no record.
Unlisted: any other helper refusal or failure stops the run with repair-state and leaves the episode open.
```

### C-6 `/atomic-execution-repair` (workflow contract)

Front matter `description: Atomic Execution Step 4 (Repair) — apply one bounded repair attempt from
a repair contract, test-first` (file `atomic-execution-repair.md` with `phase:
atomic-execution` and `step: 4`, archived spec 011 DM-3 and DM-11); `Invocation: /atomic-execution-repair <path-to-atomic-description> --contract
<path>`.

**Metadata for the generated reference docs (spec 021).** Where that front-matter extension
is registered, the new workflow also carries the three keys that spec 021 specifies (`.ai/specs/021-generated-reference-docs.md` REQ-05 and
Data Model → Workflow metadata; a missing key is `metadata-missing-field`, and spec 021 A-54 records
that no other spec prescribes them for this file): `reads`, `writes` and `called_by`. `called_by` is
`[spec-run]` (spec 021 REQ-23: each item names an existing workflow). The file has a `Called by:` line
whose text begins with the backticked command, the form `Called by: ` followed by the backticked
`/spec-run` and the words `(repair loop)`, so that its leading caller list is `spec-run` and agrees
with `called_by` (spec 021 REQ-35, Data Model → Leading caller list). Before registration only the
shipped `description`, `phase`, `step` and `loads` keys are emitted
(`scripts/lint-instructions.py:19`, `:838-847`); keep the `Called by:` line in both modes.
`reads` and `writes` use spec
021's Location grammar (REQ-46) and list only what steps 1–5 below already read and write; nothing is
added for the generator's sake: `reads` holds the atomic description (`<subtask-dir>/description.md`),
the repair contract (`<task-dir>/repairs/contracts/*.json`), the parent `state.md` sections the
workflow reads (`<task-dir>/state.md → ## Subtask Progress`, `<task-dir>/state.md → ## Solution
Design`), `tests` (the frozen set) and `code`; `writes` holds `<task-dir>/state.md → ## Subtask
Progress` (the leaf block fields of step 4), `tests` (new test files only, step 2) and `code`
(allowed paths only, step 3). The workflow never writes `git`, `plan.md` or any ledger (C-7
constraints). Sections:

1. **Guard** — REQ-37; a `tdd: repair green — <attempt_id>` entry already present → **stop**:
   "Repair attempt <attempt_id> already completed."
2. **Reproduce** — working directory and bootstrap as `/atomic-execution-implement` (packet per spec 014 when
   supplied); read the contract, frozen tests, description and Solution Design. Per finding:
   `frozen-test` → run that test, it must fail; `failing-check` → run that check, it must exit
   non-zero (spec 016 kind `exit`); `new-test` → write tests in new files, run them, each must fail
   for the expected reason (`rules/contract-tdd-tests.md:36-50`); `coverage` → write tests in new files and record
   pass or fail; `inspection` → inspect and record. A `frozen-test` or `failing-check` reproduction that passes → blocker
   `not-reproduced`; a `new-test` that passes before the fix → `red-not-established`.
   An inspection must identify the listed defect. A `coverage` test may pass or fail
   initially; if it passes and no implementation change is needed, commit the new
   test and proceed to independent recheck after GREEN without a `fix:` commit.
   DM-3 kinds
   other than `exit` → `infrastructure`; no known outcome → `evidence-gap`. Append DM-13
   `tdd: repair red` entries. With new test files: report the RED form (`Mode: ordinary`, `Test
   commit: pending — created by the orchestrator`) and wait.
3. **Fix** — change only allowed paths, the minimal sufficient change for the listed findings; never
   create a file; a needed change elsewhere → `repair-scope`; a frozen test that would have to
   change → `test-basis`; a class-A question → the Arbiter as `rules/protocol-orchestration-escalation.md:6-28`
   states; missing intent → `contract-question`.
4. **Verify** — run the whole frozen set, this attempt's new tests and every required check; each
   finding's reproduction must now show the expected behaviour; iterate within step 3 until all pass
   or a blocker applies. Write `last_action: repair <attempt_id> complete — <summary>`, the union in
   `target_files:`, the DM-13 `tdd: repair green` entry; keep the status fields (REQ-46).
   Deliver these as a tracked-file delta when DM-23 applies. Report the GREEN form with `Frozen tests: intact`.
5. **Blockers** — report the code in the form's `Blockers` field and stop; write no `blocker:` field
   and revert nothing.

Verbatim lines of `/atomic-execution-repair` (each exactly once):

```text
RED wait: report RED and wait only when this attempt wrote new test files; otherwise continue to the fix without a RED report.
Status fields: keep atomic-tests, atomic-execution: complete and atomic-validation: failed unchanged.
Infrastructure: a command that ends with launch-error, timeout, interrupted or signal is blocker infrastructure, and one without a known outcome is blocker evidence-gap; change no code to make it pass.
Order: observe every reproduction before editing any allowed path.
```

### C-7 Workflow and rule edits (additive)

| File | Edit |
|---|---|
| `workflows/spec-run.md` | Invocation gains `[--repair-policy bounded-local]` with one bullet; `## Guard` gains REQ-10; Step 0 gains "Repair policy: resolve per `contract-repair → ## Repair loop` step 0; on resume scan task-wide repair checkpoints before choosing any leaf, then reconcile the pending leaf under the recovery fence after existing preflight and owner gates."; 4.3 inserts before its verbatim NEEDS WORK stop paragraph (from "For a child use Sequential child handoff first." to "failing base.", `workflows/spec-run.md:1119-1121`) the instruction "For a non-child leaf on NEEDS WORK with an active repair policy on this sequential path, follow `contract-repair → ## Repair loop` before the stop below. Only its accepted or owner-resolved continuation skips that stop."; `## What this workflow never does` gains "Never starts a repair attempt without an active repair policy, or beyond the slots `contract-repair` permits."; a `loads:` entry for `contract-repair` under the current schema (mandatory on the relevant workflows) |
| `workflows/atomic-validation-check.md` | Under the active tracked repair handoff, verify that the Orchestrator persisted the spec 017 C-5 check initialization after the guard and before any checks. Publish the immutable record as usual and return the leaf's notes and verdict delta under DM-23 for the first NEEDS WORK and for an admitted recheck. An initial DONE still follows ordinary atomic validation without creating a repair episode. After the NEEDS WORK bullet of the verdict writes and before the paragraph beginning `**If NEEDS WORK**` (`workflows/atomic-validation-check.md:213-233`): "Under `/spec-run` with an active repair policy (the spawn instruction says so), after the NEEDS WORK writes and before stopping, write the repair classification draft per `contract-repair → ## Classification`." No standalone change |
| `workflows/atomic-execution-repair.md` (new) | C-6 |
| `rules/protocol-orchestration-escalation.md:49`, `rules/contract-orchestration-state.md:6`, `rules/contract-orchestration-roles.md:42` respectively | `### Conditions that always stop the run` gains "- A repair outcome classified stop by `contract-repair → ## Stop classes`."; `## Shared-file discipline` gains "Repair classification drafts are written by the Validator under `<task>/repairs/drafts/`; repair records and `## Repair Episodes` lines are written only by the Orchestrator."; `### Implementer` gains "A repair attempt is a fresh Implementer running `/atomic-execution-repair` under `contract-repair → ## Repair attempt`." |
| `rules/contract-tdd-lifecycle.md:20` | `## Interaction with existing mechanisms` gains "**Repair attempts.** A repair after NEEDS WORK keeps the frozen set and adds reproducing tests in new files before any fix; see `contract-repair → ## Repair attempt`." |
| `rules/contract-phase-control.md` | After the paragraph beginning "`/spec-run` defers the `/execution-finalize` batched proposal decision" (`rules/contract-phase-control.md:39-40`): "`/spec-run --repair-policy bounded-local` defers the step 4.3 NEEDS WORK stop for the bounded repair loop of `contract-repair`; the stop applies when the loop ends without acceptance." |
| `rules/contract-state-files.md:10`, `rules/contract-state-progress.md:43` respectively | `## Protected Sections Contract` lists `## Repair Episodes`; `## Key State-File Markers` gains "`## Repair Episodes` — repair ledger lines, written only by `/spec-run`." |
| `workflows/atomic-validation-propose.md`, `workflows/atomic-validation-close.md`, `workflows/composite-validation.md` | When invoked through the active repair finalization handoff, return the existing canonical state, plan and composite effects to the Orchestrator as DM-23 deltas, using the existing result fields first. Keep standalone semantics. |
| `docs/USAGE.md`, `docs/PIPELINE.md`, `docs/SPEC-RUN-QUICKSTART.md` | The flag, the switch, the policy file, `/atomic-execution-repair`, the ignore entry, REQ-74's statement |

Constraints from the frozen and standalone checks: keep existing protected branch, stop,
and TDD marker text intact. Keep the existing no-write/shared-delta boundary
(`scripts/validate-contracts.sh:2316-2324`). Document the new workflow in
`docs/USAGE.md` (`scripts/validate-contracts.sh:2138-2143`). Add feature acceptance
to C-11 and run the existing instruction-lint and deploy suites. Keep implementation-specific
tests and goldens under their existing owners.

### C-8 Escalation resolution

1. **Authorization.** The policy file has an `escalation` entry for the harness, else
   `escalation-unauthorized`.
2. **Model.** When `model` is non-null: write a temporary file outside the project containing
   `## Subtasks`, a blank line, the header `| ID | Status | Model (Claude) |` (or `Model (Codex)`),
   the separator `|---|---|---|` and one row `| <leaf_id> | done | <id> |`; run `model-catalog.py --catalog <catalog> --today
   <date> --resolve-plan <temp> --provider <provider> --row <leaf_id> --resolution <input>` with the
   same `selection` the leaf's step 2 resolution uses, `fallback: {"authorized": false, "model":
   null}` and `execution: null` (`rules/contract-model-selection.md:75-90`). Use the report only if status is `resolved` and both its requested and resolved
   provider/ID equal the exact authorized policy model. Any other status or identity,
   including a fallback, gives `model-unresolved`. When `model` is null, the leaf's ordinary resolution is
   used.
3. **Effort.** When `effort` is non-null: spec 018 C-4 with `escalation: {"value": <effort>,
   "reference": <next_attempt_id>}`. The component *resolves* iff the decision's `outcome` is
   `requested`, its `reasons` lack `escalation-unverifiable`, and both spec 018 DM-7
   `escalation_check.declared_supported` and `escalation_check.resolved_at_least_declared`
   are true. It is *effective* iff it resolves
   and the decision's `source` is `escalation` (spec 018 raised the effort to the declared value).
   `not-requested`, or `escalation-unverifiable` (which every harness yields while its
   `## sub-agent-effort` capability is `unknown`) → `effort-not-applied`; resolver unusable (spec 018
   REQ-14) → `resolver-unusable`; `stop` → spec 018's stop. A resolved, non-effective effort (the
   requested effort was already provably at least the declared value) is not a failure. A spec 018
   `stop` stays spec 018's own stop (C-5 step 5), and an `escalation-unverifiable` or `not-requested`
   effort is never replaced by another model, effort or harness setting: the declared component is
   either applied as declared or the episode ends (REQ-06).
4. **Identity.** The model component is *effective* iff its resolved identity differs from the
   local resolution's resolved identity (`session-default` compares equal only to
   `session-default`). If no declared component is effective → `escalation-identical`. The local
   resolution is computed for every escalated attempt, with or without an earlier local attempt.
5. **Record.** Requested, resolved and actual (`null`) identities and the decision key go into the
   contract and the `reserved` line; actual stays unknown without a separate receipt.

No partial escalation: a declared component that is not applied ends the episode.

### C-9 Stops (`contract-repair → ## Stop classes`)

| Code | When | Message |
|---|---|---|
| `repair-policy-unknown` | REQ-10 | "Unknown repair policy <value>. Use --repair-policy bounded-local or omit it." |
| `repair-policy-invalid` | REQ-13 | "Repair policy file <path> is invalid: <errors>. Correct it, move it aside, or set ORCHESTRAIL_REPAIR_POLICY=off, and resume." |
| `repair-save-failed` | REQ-31 | "Repair record <path> could not be saved (<result>). Inspect <task>/repairs/ and resume." |
| `repair-ledger-invalid` | REQ-61 | "Repair ledger of <leaf> is invalid: <reasons>. Restore the section or records and resume." |
| `repair-dispatch-unknown` | REQ-34 | "Repair attempt <attempt_id> may have been dispatched. Confirm with a repair-cancel line if it was not, and resume." |
| `repair-permission-unavailable` | REQ-76 | "Repair action <action> is unavailable for <leaf> (<reason>). Preserve the checkpoint and resume when the action is authorized and supported." |
| `repair-worker-unknown` | REQ-77 | "Worker for <attempt_id> may still write to <leaf>. Reconcile positive lifecycle evidence before resuming." |
| `repair-policy-changed` | REQ-78 | "Policy identity differs from the open episode <episode_id>. Restore the recorded policy or its recorded absence to continue." |
| `repair-recovery-required` | REQ-83 | "Leaf <leaf> has an unfinished repair checkpoint. Re-enable repair to reconcile it or use existing owner recovery." |
| `repair-continuation-unknown` | REQ-84 | "Delivery of the RED continuation for <attempt_id> is uncertain. Reconcile that delivery before proceeding." |
| `repair-close-recovery-required` | REQ-82 | "Canonical close effects for <attempt_id> cannot be established. Recover the bound original worker response to resume this repair route." |
| `repair-reopen-required` | REQ-19 | "Leaf <leaf> already used episode <episode_id>. Record a repair-reopen decision to allow a new episode." |
| `repair-state` | C-5 general rule (REQ-75) | "Repair helper <subcommand> refused for <leaf>: <exit code> <reasons>. The episode stays open; correct the cause named and resume." |
| NEEDS WORK with repair | REQ-17, REQ-26, REQ-56 | Today's 4.3 stop, followed by the C-5 report lines and the terminal |

### C-10 Contracts exposed to and consumed from other specs

| Spec | Relationship |
|---|---|
| 005 (completed) | Consumed: `--resolve-plan` with its resolution input and statuses (C-8 step 2); no change |
| 006 (completed) | Exposed: `episode_id`, `attempt_id`, slot, terminal and the ledger as plain identifiers; a 006 producer maps them to its `attempt` dimension with its keyed mapping (`scripts/usage_telemetry_adapter.py:20-24`, `scripts/usage_telemetry_contract.py:2911`). No 006 record is written; unknown counts stay unknown |
| 012 | Exposed: ledger and records inside captured task directories; the flag's absence or the switch gives the no-repair arm (variant strategy details `repair_policy`, `escalation_limits`, `.ai/specs/completed/012-golden-run-tests.md` DM-6). The two switches are expressible as spec 012 REQ-52 `switches` (its `Variant switches`): the candidate variant declares `prompt_args: ["--repair-policy", "bounded-local"]`, and a control that must disable repair even where the flag could be inherited declares `env: {"ORCHESTRAIL_REPAIR_POLICY": "off"}` (`ORCHESTRAIL_REPAIR_POLICY` matches spec 012's `ORCHESTRAIL_*` rule and is neither `ORCHESTRAIL_HOME` nor `ORCHESTRAIL_LOG_ROOT`); the control normally omits both. No overlay is needed, but the owner policy file (DM-5) is read from the runner's `HOME` or `XDG_CONFIG_HOME`, which spec 012 passes through to the executor: a comparison run must have no policy file there (then it starts `local` with no escalation, REQ-05), or its candidate arm may escalate; `ORCHESTRAIL_REPAIR_POLICY=off` disables the policy, and so escalation, only in an arm that sets it. Consumed: offline suite (REQ-69). Every quality and cost claim, and the chain arithmetic, belong to 012's calculator (spec 012 REQ-11 and DM-13) |
| 024 | The sequential composite caller owns its journal (024 DM-3), child eligibility and integration. Its REQ-54 may call C-5 only with the active policy for an unmerged failed leaf, on its existing branch and before integration. It keeps the `episode_id` in its own journal and consumes `continue` only after this spec's accepted, independently rechecked result or an owner-resolved leaf. An unaccepted result applies its existing stop. A merged, accepted or cleaned child goes through its composite integration and D8 rules. |
| 027 | Parallel ownership boundary and future caller interface. Spec 027 owns admission, capacity and reservations, enforced workspace isolation, affected or broad stops, reconciliation of workers and workspaces, and integration (027 REQ-06–REQ-09 and REQ-11–REQ-17). This delivery never invokes repair from concurrent scheduling. Spec 027 REQ-16 retains its existing NEEDS WORK stop pending its explicit replacement contract for both entry points. A later authorized adapter can use C-5 with one Orchestrator as sole ledger writer, the stable `episode_id`, the exact unintegrated leaf candidate, and the `continue` or stop result. Its candidate identities, workspace, claims, stops and integration stay with 027. A scheduler change cannot reset this spec's slots or change the reviewed tree, authorize a dispatch or adopt an earlier candidate's review. No historical spec 23 field, stage, stop or handoff is required by this delivery. |
| 014 | Consumed: role packets; the repair Implementer gets a fresh `implementer` packet with `--predecessor` (`.ai/specs/completed/014-task-context-and-reuse.md` C-8 row 019 and C-1 `--predecessor`); digests recorded in the contract |
| 015 | Consumed: `checkpoint_save` (C-5), canonical JSON, note-entry parsing, `attempt` lineage through `supersedes`; the spawn of a repair Implementer is a spec 015 attempt (REQ-35, C-5 step 8: role `implementer`, `supersedes` lineage through `attempt`), while this spec's `attempt_id` is not a spec 015 `attempt_id`; repair resume is governed by this spec's `status` alone, repair boundaries are not spec 015 checkpoint kinds, and `compose`, `render` and `receipt` are not used for repair; 015's `reconcile` classifies a repair Implementer's due `green` event as complete (`manual-route`, `none`) from the leaf's original `test:`/`feat:` commits and the `done` plan row even before the repair runs (`.ai/specs/completed/015-orchestrator-overhead.md` DM-9, canonical completion predicates and row `manual-route`); therefore `reconcile`'s entries for repair attempts are ignored. The `blocked` to `done` plan-row rewrite (REQ-35, C-5 steps 8 and 12; A-18) is a manual write that spec 015's helper neither performs nor verifies (015 DM-5 has no such transition; 015 C-10 row 019). No new attempt-record field, so no amendment of 13 |
| 017 | Consumed, under the names of spec 017 C-6 row 019 (the subset read here): the leaf record `reviews/<leaf>/<seq>.json` with `schema_version`, `kind`, `level`, `step`, `scope_key`, `seq`, `record_digest`, `verdict`, `contract.contract_digest`, `subject.head`, `recheck.prior.seq`, `recheck.prior.record_digest`, `scope`, `minimum_scope`, `findings[]` (`id`, `severity`, `title`, `evidence`, `status`, `obligations`, `locations`, `check`, `same_as`), `obligations[]` (`id`, `kind`, `state`, `risks`), `outcomes[]` (`finding`, `outcome`) and `checks[]` (`check`, `receipt_id`); in the referenced DM-4 receipt the `output` object by mode (DM-8 `evidence_refs`); the DM-8 notes entries including `none — blocked`; the spec 017 REQ-56 `verification check ` blocker prefix; the DM-7a decision sections; the C-3 parsing rules. Spec 017's own `subject.clean` is not read (A-29). The recheck is an ordinary spec 017 leaf review by a fresh Validator whose prior is the record the attempt answered (REQ-47); spec 017 neither ends nor removes the NEEDS WORK stop that this loop defers. 017's decision sections keep `owner-accepted` decisions; this spec never gives outcomes |
| 016 | Consumed, as spec 016 C-7 row 019 states: DM-9 `tdd: red output` and `tdd: green output` lines copied verbatim as `Evidence` items (DM-8 `evidence_refs`; not spec 013 DM-7 evidence references, 013 Q-06); DM-3 kinds `launch-error`, `timeout`, `interrupted` and `signal` separate infrastructure blockers from failing tests (kind `exit`, REQ-45, C-6 step 2); an unknown outcome is an evidence gap; DM-5 records for locating a failure (hint); a command is never re-run by the helper. The Validator verifies captured artifacts through spec 016 `verify` as delegated by spec 017 DM-4a; missing or damaged evidence never becomes proof of a failing test. A spec 017 capture-mode receipt carries no stream digests, only its OUTPUT reference, `artifact_id` and `manifest_sha256` (DM-8) |
| 018 | Consumed: DM-6 `escalation`, DM-7 `escalation_check`, C-3 steps 5–7 and their codes (`escalation-raised`, `escalation-unverifiable`), DM-5 keys; C-8 step 3 defines the handling of `escalation-unverifiable` and `not-requested` (`effort-not-applied`, no substitution) and leaves a spec 018 `stop` as spec 018's own stop. While every harness declares the sub-agent effort capability `unknown`, an effort escalation ends `escalation-unavailable` / `effort-not-applied` (A-27) |
| 020 | Exposed: per-leaf `## Repair Episodes` ledger lines (DM-3: `opened`, `reserved` with `slot (local\|escalated)`, `outcome`, `closed`; the section is created on the first line, DM-1, so its absence cannot tell an inactive policy from no repair) as read-only rework evidence for spec 020's per-leaf `repairs` counts (episodes, attempts per slot, closed). Read-only contract: spec 020 may read the section and the records, and never writes, reorders, validates (ledger validity stays `ledger-invalid`, REQ-61) or reinterprets a line, and never changes a slot or a limit |
| 011, 013 | Consumed: the canonical names from archived 011 and the active deployment and lint contracts. Apply spec 013's registered `loads:` and sizing on delivery, as specified in C-4 and C-7. |
| 009 | None |

### C-11 Acceptance suite

`python3 -I scripts/check-repair-episode.py` is a standard-library Python 3.11+ `unittest` program.
It builds fixtures under a temporary directory with isolated `HOME`, `XDG_CONFIG_HOME` and
`GIT_CONFIG_NOSYSTEM=1`, runs the helper as a subprocess, reads this repository's rules, workflows
and docs read-only for text cases, never touches the real home or this repository's `.git`, starts
no model and exits 0 only when every case passes. For behavioral cases use a fake
harness driver that calls the same `next-action`, `status`, reservation and outcome
commands used by C-5 on disposable R1 variants. The driver supplies closed
permission, lifecycle and delivery observations, records each allowed attempted
tool action, applies only the checkpoint or intent writes prescribed for that action,
and can stop execution before and after each journal write or simulated external call.
Restart it with the same fixture and a new session token. Compare the tool-action trace,
exact ledger and file bytes, current candidate and next action. A denied, stale or
uncertain decision causes zero fake spawns, messages or Git writes. The fixture
tests deterministic gates; workflow text tests pin the calls and their order.
Instrumentation with a Python audit hook observes every helper-side process launch:
a launch is allowed only for a listed read-only Git command from C-1. Run the hook for
all helper subcommands against R1 and fail on an unrecognized process event.


**Fixture R1.** `git init R`; commit C0 holds `src/a.py` (`def f():\n    return 1\n`), `src/b.py`,
`.gitignore` with `/.ai/tasks/*/*/repairs/` and `/.ai/tasks/*/*/verification/`,
`.ai/context/runbook.md` (`## Commands`, `test: python3 -m unittest`, `lint: (none)`); commit C1
`test: f returns two` adds `tests/test_a.py`; commit C2 `feat: f returns two` changes `src/a.py`.
`.ai/tasks/todo/task-01-demo/state.md` has `## Solution Design` with `### Decision`,
`### Invariants` (`- f is pure`) and `### Off-limits`, a `## Task Analysis → ### Assumptions`
section, and `## Subtask Progress` with:

```text
T-01 | alpha | atomic-tests: green | atomic-execution: complete | atomic-validation: failed
  last_action: pav-check NEEDS WORK
  target_files: src/a.py, tests/test_a.py
  blocker: none
  notes: tdd: red digest — AC-1 → test_f; verification: review T-01 check #1 full-leaf sha256:<digest of record 1>
  branch: feat/alpha
  base_commit: <C0>
  commits: <C1> test: f returns two, <C2> feat: f returns two
T-02 | beta | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: src/b.py
  blocker: none
  notes:
```

`plan.md` has `## Subtasks` with T-01 `done` and T-02 `not-started` (`Depends On` T-01);
`T-01-alpha/description.md` has `## Scope` with `Target files: src/a.py, tests/test_a.py` and two
criteria. `verification/reviews/T-01/1.json` is a synthetic spec 017 record (valid self-digest,
`subject.head` = C2, verdict `NEEDS WORK`, obligations `AC-1` `failed` and `AC-2` `verified` with
empty `risks`, finding `T-01/F1` `important`, `obligations: ["AC-1"]`, `check: "test"`, status
`open`, `locations` `[{"path": "src/a.py", "line": 2}, {"path": "tests/test_a.py", "line":
null}]`). A *valid draft* classifies `T-01/F1` as `local-defect` with `failing-check`. Variants
named in an AC derive from R1. Model inputs are synthetic spec 005 reports; effort inputs are
synthetic spec 018 decisions.

### C-12 Files created or changed

New: `scripts/repair-episode.py`, `scripts/check-repair-episode.py`, `rules/contract-repair.md`,
`workflows/atomic-execution-repair.md`, `.ai/adr/<NNNN>-*.md`. Changed: the files of C-7, `.gitignore`,
`scripts/setup-new-project.sh` (append to `GITIGNORE_ENTRIES` for tracked knowledge only, after the existing tracking check and before the loop at lines 197–199),
`scripts/check-lint-instructions.py` (the additive existing suite below), `scripts/README.md`, `.ai/principles/domain.md` (REQ-73),
`.ai/memory/architecture.md` (scripts table, inventory counts, workflow list),
`.ai/context/runbook.md` (suite command, switch), `.ai/adr/index.md`.

Update the existing standalone instruction suite in the bounded assertions at
`scripts/check-lint-instructions.py:1229-1270`, `:1937-1970`, `:2071-2182` and
`:2445-2504`. Preserve the historical name map, audit baseline, and every prior
normalized protected line. Add the exact new on-demand rule inventory entry
and its C-4 siblings if split to the source metadata assertions. Add the exact
workflow to the source metadata inventory with phase `atomic-execution` and
step `4`. Compare the rule inventory with the mapped rule set plus exactly
the added repair rule and named C-4 sibling rules, if split. Assert that each added
repair rule is on-demand. Compare the Protected Sections body with the old normalized
body plus the exact REQ-66 ledger line at its named task-level location. Preserve the
existing protected-line multiset and require exactly the path-qualified protected
markers added by C-4, C-6 and C-7 in an explicit expected-additions table. Add the
one exact `atomic-execution-repair` entry to the installed workflow set and compare
its bytes as for existing workflows. Removing or changing an old protected line,
adding an undeclared skill, or adding any unlisted protected marker still fails.
Also reconcile the RuleSourceMigration and MigrationEvidenceContract readers
with the exact post-baseline effort, decomposition and composite changes already
present in the parent. Retain negative controls for additional drift.
Keep `scripts/validate-contracts.sh`, all `tests/` files except the REQ-68 digest updates, the migration audit and
the migration baseline fixture byte-identical.

## Non-Functional Requirements

| Id | Attribute | Target or standard | Verification |
|---|---|---|---|
| NFR-01 | Determinism | Byte-identical stdout for identical files, repository state and arguments (C-1 inputs only) | AC-24 |
| NFR-02 | Read-only, no model, no network | The helper writes no file, imports no network module, starts no process other than allowed read-only `git` | AC-24 and AC-56 (tree identity, static import scan and audited subprocess calls) |
| NFR-03 | Portability | Python 3.11+ standard library; `git`, `bash`, `ln`, `cmp` and `sha256sum` or `shasum` for the save procedure | AC-25 |
| NFR-04 | Bounded input | 1,048,576 bytes per file read (matching spec 015 REQ-43); larger → exit 2 `input-too-large` | AC-25 |
| NFR-05 | Privacy | stderr and ledger lines carry no finding text or file contents; records stay in the ignored task directory | AC-24, AC-30 |
| NFR-06 | Rule size | `rules/contract-repair.md` within spec 013's limit when in force (C-4 split rule) | AC-35 |
| NFR-07 | Performance | N/A — no owner target exists and none is invented; measured effects belong to spec 012 (REQ-74) | — |

## Edge Cases & Failure Modes

| Case | Expected behaviour | Requirement |
|---|---|---|
| Repair spawn or recheck is unsupported, permission denied or unknown | Stop with `repair-permission-unavailable`; no substitute worker or model | REQ-76 |
| Resumed worker cannot be accounted for | Stop with `repair-worker-unknown`; retain the reservation and tree | REQ-77 |
| Policy bytes or file presence changed | Stop with `repair-policy-changed`; same episode and slots remain | REQ-78 |
| Recheck has stale head, sequence or prior | `review-invalid`; never accept | REQ-79 |
| Concurrent scheduler returns NEEDS WORK | Scheduler stop under spec 027; no repair episode | REQ-80 |
| Crash after check intent, before worker acknowledgement | Treat dispatch as unknown until positive reconcile evidence | REQ-81 |
| Check publishes DONE but closure is interrupted | Persist the accepted outcome and episode close; resume canonical proposal and close on that candidate via `finalize` | REQ-82 |
| Flag absent, switch `off`, or helper missing | Today's stop; no ledger, no classification instruction | REQ-01, REQ-11, REQ-12 |
| Unknown flag value | Guard stop before writes | REQ-10 |
| Invalid policy file | Stop before writes | REQ-13 |
| Policy file absent | Local slot only; after a failed local attempt `exhausted`/`local` | REQ-05, REQ-52 |
| `start: escalated` without an entry for the harness | `escalation-unavailable`/`escalation-unauthorized`; stop | REQ-06, C-8 |
| Spec 017 helper unavailable (DM-8 `none` entry) | `review-unavailable`; today's stop | REQ-17 |
| Record edited after the DM-8 entry | `review-invalid`; stop | REQ-17 |
| Validator wrote no draft or a wrong draft | `ineligible`/`draft-invalid`; stop | REQ-21, REQ-26 |
| Draft classifies a critical finding as `local-defect` | Override `hard-stop`; ineligible | REQ-22 |
| Finding touches another leaf's file | Override `contract-divergence`; ineligible | REQ-22 |
| Unmet obligation without an open finding | `unlinked-obligation`; ineligible | REQ-23 |
| Pending owner-decision finding | `owner-decision-pending`; ineligible | REQ-24 |
| `new-test` reproduction in a characterization or `n-a` leaf | `reproduction-invalid`; ineligible | REQ-25 |
| Ordinary leaf without a recorded `test:` commit | `frozen-set-unknown`; ineligible | DM-7 |
| Arbiter answer without citation | Class B recorded; `ineligible`/`intent-unresolved` | REQ-28 |
| Owner commits on the branch between NEEDS WORK and reservation | `tree-changed`; stop | DM-8 `start` |
| Interruption after record save, before its line | Orphan ignored; next number skips it | REQ-62 |
| Interruption after `reserved`, before `dispatched` | `dispatch-unknown` stop; owner `repair-cancel` line permits cancellation | REQ-34 |
| Harness refuses the spawn | `cancelled`/`spawn-refused`; one new reservation; a second refusal → `stopped`/`dispatch-refused` | REQ-33 |
| Re-running `reserve` after a `reserved` line exists | Exit 1 `attempt-pending`; stop with the episode open | REQ-04 |
| Two Orchestrators on one task at once | Not supported, as in spec 015 (`.ai/specs/completed/015-orchestrator-overhead.md` Out of Scope); no lock is added | — |
| Repair worker edits a frozen test | `frozen-tests-changed`; `violation`; stop | REQ-42 |
| Repair worker edits a path outside allowed paths or creates a non-test file | `scope-exceeded`; stop | REQ-41 |
| A new test passes before the fix | Blocker `red-not-established`; stop | REQ-44 |
| Reproduction no longer fails | Blocker `not-reproduced`; stop | REQ-44 |
| Test command times out or cannot launch | Blocker `infrastructure`; no code change | REQ-45 |
| Repair needs a new implementation file | Blocker `repair-scope`; stop | C-6 step 3 |
| Worker lost with no change | `worker-lost`, verdict `unchanged-tree`; escalation if authorized | REQ-50, REQ-52 |
| Worker lost after the `test:` commit | Recheck, then outcome | REQ-47, REQ-48 |
| Worker lost with uncommitted changes | `stopped`/`worker-lost-dirty`; changes preserved | REQ-54 |
| Provider limit | `stopped`/`provider-stopped`; no account or model switch | REQ-57 |
| Recheck check cannot complete (spec 017 blocker) | `recheck-blocked`; stop | REQ-54 |
| Recheck without a record | `recheck-unrecorded`; stop | REQ-54 |
| Repeat of the same defect after the local attempt | `repeats` recorded; escalation only if authorized and still eligible | DM-16, REQ-52 |
| New critical finding after the local attempt | New classification ineligible (`hard-stop`) | REQ-22, REQ-52 |
| Description amended during the attempt | `contract-changed`; stop | REQ-43 |
| Escalation effort with capability `unknown` | `effort-not-applied`; `escalation-unavailable`; stop | C-8 |
| Escalation model not eligible | `model-unresolved`; stop | C-8 |
| Escalation identical to local | `escalation-identical`; stop | C-8 |
| Policy disabled, flag omitted or helper unavailable mid-episode | Read-only recovery fence preserves the writer and slot; no ordinary dispatch until the checkpoint is reconciled | REQ-60, REQ-83 |
| Owner resolves the leaf outside the loop | `resolved-outside` only with DM-4's exact reviewed candidate and no outstanding writer | REQ-59 |
| Closed failed episode, new NEEDS WORK, same contract | `reopen-required` unless a reopen line exists | REQ-19 |
| Contract amended, new NEEDS WORK | New episode allowed; `prior` lists earlier episodes | REQ-19, DM-3 |
| Deleted `repairs/` with an open episode | `ledger-invalid`; stop | REQ-61 |
| Malformed or hand-edited ledger line | `ledger-invalid`; stop | REQ-61 |
| `reserve` refused with an escalation reason | `escalation-unavailable`; stop | C-5 reserve-refusal table |
| `coverage` repair whose new tests pass | `test:` commit, `nothing-to-stage` at GREEN, recheck | C-5 step 11 |
| Interruption after recheck publication or before accepted close | Recover the exact worker result and finish the accepted ledger and canonical close in order | REQ-59, REQ-81, REQ-82, REQ-85 |
| Stub file committed with the tests and implemented later | Frozen; a finding located only there is ineligible (`frozen-location`) | DM-14, DM-7 |
| RED test file also touched by the implementation commit | Stays frozen | DM-14 |
| Commit summary containing commas | Parsed by DM-18 | DM-18 |
| Provider limit at spawn | `cancelled`/`provider-limit`; `stopped`/`provider-stopped` | REQ-57 |
| Duplicate save of an identical record | `duplicate`; proceeds once | DM-1 |
| Dependent leaf | Not started until `accepted` or `resolved-outside` (step 4 order unchanged) | REQ-08 |
| Composite integration NEEDS WORK | Unchanged D8 process | REQ-15 |
| `--dry-run` | Reports state only | REQ-14 |

## Acceptance Criteria

All criteria are invariants unless explicitly marked. Helper cases run on fixture R1 (C-11); text cases read the delivered files.

- **AC-01** (REQ-01, REQ-02, REQ-11, REQ-12) — Given `workflows/spec-run.md`, then 4.3 still contains
  the current stop paragraph verbatim (`workflows/spec-run.md:1119-1121`), its added sentence conditions ordinary non-child repair on an active policy, an eligible composite child enters the loop exactly once via the existing sequential handoff with its dispatched attempt and episode ID preserved, merged, accepted and cleaned children never enter, and C-5
  step 1's Validator instruction is given only with an active policy; given R1 and
  `ORCHESTRAIL_REPAIR_POLICY=off` (and separately `=yes`), every subcommand except `version`,
  `check-policy` and the two read-only recovery routes exits 4 `disabled` and writes
  nothing. With the switch empty or `on`, `status` does not exit 4. Given an absent
  helper or nonzero `version` and no pending repair work, the ordinary stop occurs
  with no classification request or ledger write.
- **AC-02** (REQ-03, REQ-07, REQ-40, REQ-41) — Given R1 after `open`, a valid draft, `classify`
  (which reports `eligible: true` although one location is the frozen `tests/test_a.py`) and
  `reserve --slot local`, then the contract has every DM-8 field, `allowed_paths` is `["src/a.py"]`,
  `frozen_tests` is `[tests/test_a.py with its digest]`, `report_forms` is `["GREEN"]`; given a new
  untracked `tests/test_b.py`, `check --stage red` gives `stage_paths: ["tests/test_b.py"]`; given an
  edit to `src/b.py`, `check --stage green` reports `scope-exceeded`; given a clean tree,
  `nothing-to-stage`.
- **AC-03** (REQ-04, REQ-08, REQ-62) — Given an episode with a non-cancelled local attempt, then a
  second `reserve --slot local` exits 1 `slot-exhausted`; after an escalated attempt, `reserve
  --slot local` exits 1 `slot-order`; given a contract file for `A3` without a line, the next
  `next_attempt_id` is `A4`; given the ledger copied to a fresh clone without `repairs/` and every
  episode closed, `status` still counts the slots from the lines.
- **AC-04** (REQ-05, REQ-06) — Given a policy with `start: escalated` and an entry for `claude`,
  then `status` reports `reserve-escalated` first; given no policy file, `reserve-local`; and the
  helper's records contain no key named `probability`, `cost`, `saving` or `duration`.
- **AC-05** (REQ-09, REQ-56) — Given `contract-repair → ## Repair loop`, then it holds both C-5
  step 14 report line forms and the C-5 `End:` verbatim line, each exactly once.
- **AC-06** (REQ-10, REQ-13, REQ-14) — Given `workflows/spec-run.md`, then its Guard names
  `repair-policy-unknown` and Step 0 cites the repair loop step 0; the rule names `check-policy` and
  `repair-policy-invalid` and holds the C-5 `Dry run:` verbatim line; given a policy file with
  an unknown key, `check-policy` exits 1.
- **AC-07** (REQ-15) — Given the rule, then it holds the C-5 `Scope:` verbatim line exactly once,
  and the composite workflow adds only its C-7 repair-handoff delta route while all existing
  invocation paths retain the current D8 behavior.
- **AC-08** (REQ-16, REQ-17) — Given R1, `open` exits 0 with an `OPENED` line naming `#1` and the
  record digest; given the DM-8 entry replaced by `verification: review T-01 check none —
  unavailable`, `open` exits 1 `review-unavailable`; given one byte of the record changed, exit 1
  `review-invalid`.
- **AC-09** (REQ-18, REQ-19) — Given an open episode, `open` exits 1 `episode-open`; given a closed
  `exhausted` episode with the same contract digest, `open` exits 1 `reopen-required`, and after a
  DM-4 `repair-reopen: T-01.E1 — owner fixed the test data (source: user)` line it exits 0 with
  `prior T-01.E1`; given a record with a different contract digest, it exits 0 without a decision.
- **AC-10** (REQ-20, REQ-21) — Given a valid draft, `classify` prints `eligible: true`, a
  `CLASSIFIED` line with `eligible yes`; given no draft, a draft naming `#2`, or a draft omitting
  `T-01/F1`, `eligible: false` with reason `draft-invalid` and exit 0.
- **AC-11** (REQ-22) — Given the finding with severity `critical`, or obligation `INV-1`, or an
  obligation with risk `security`, the effective class is `hard-stop`; with risk `uncertain`, or a
  location `src/b.py`, it is `contract-divergence`; each with `eligible: false`, `class-ineligible`
  and the override code listed.
- **AC-12** (REQ-23, REQ-24, REQ-25) — Given `AC-2` changed to `unverified`, reason
  `unlinked-obligation`; given a second finding with status `owner-decision`,
  `owner-decision-pending`; given `atomic-tests: n-a` and `new-test`, or a `tdd: characterize — `
  note and `new-test`, or `frozen-test` naming `tests/test_z.py::test_x` (a path outside the frozen
  set), `reproduction-invalid`.
- **AC-13** (REQ-26, REQ-28) — Given an ineligible classification, `classify` prints `close_line`
  `- T-01.E1 | closed | ineligible | <first reason>`; given the rule, it holds the C-5 `Class B:`
  verbatim line; and `close --terminal ineligible --detail intent-unresolved` exits 0.
- **AC-14** (REQ-27) — Given a `missing-context` finding, `reserve` without `--context-answers`
  exits 1 `context-answer-missing`; with an answer whose `source` is empty, the same; with a cited
  answer, the contract's `context_answer` equals it.
- **AC-15** (REQ-04, REQ-07, REQ-29, REQ-30, REQ-35, REQ-36) — Given the rule's repair loop, then the
  numbered steps titled Resolve, Pre-dispatch and packet, Reserve, Plan row and spec 015 record,
  Spawn, RED and GREEN appear in that order; the packet step names `--predecessor`; Spawn names `description path`, `WORK_DIR`,
  `branch`, `contract path` and `packet path`; the reserve-refusal table names
  `escalation-unauthorized`, `escalation-identical`, `model-unresolved`, `effort-not-applied`,
  `tree-changed`, `context-answer-missing`, `policy-invalid`, `slot-exhausted`, `slot-order`,
  `attempt-pending`, `leaf-state`, `ledger-invalid` and `commits-invalid`; the resume table names
  `none`, `open`, `classify`, `reserve-local`, `reserve-escalated`, `cancel`,
  `dispatched-pending`, `red-checkpoint`, `recheck`, `finalize`, `outcome`, `close` and `stop`; given R1 with a dirty `src/a.py`, `reserve` exits 1 `tree-changed`; given a second `reserve`
  after a `RESERVED` line without follow-up, exit 1 `attempt-pending`.
- **AC-16** (REQ-31) — Given the save function of spec 015 run on a contract whose final file exists
  with other bytes, the result is `conflict`; and the rule holds the C-5 `Saving:` verbatim line.
- **AC-17** (REQ-32, REQ-33, REQ-34) — Given a `RESERVED` line without a follow-up, `status`
  reports `stop`/`dispatch-unknown`; with a DM-4 `repair-cancel: T-01.E1.A1 — not dispatched
  (source: user)` line, `status` reports `cancel` and `cancel --reason owner-confirmed-undispatched`
  exits 0 with a `CANCELLED` line; without that line the same `cancel` exits 1 `cancel-unauthorized`;
  given two `spawn-refused` cancellations in the local slot, `status` reports `close` and `close`
  prints `- T-01.E1 | closed | stopped | dispatch-refused`; and the rule's step 9 appends the
  `dispatched` line immediately after an affirmative worker-start acknowledgement and, for an effort refusal,
  states the DM-5 rejection line and `session.parameter: "absent"`.
- **AC-18** (REQ-07, REQ-37, REQ-38, REQ-39, REQ-44, REQ-45) — Given `workflows/atomic-execution-repair.md`, then
  its Guard names `contract-mismatch` and the three REQ-37 conditions, its `Reproduce` heading
  precedes its `Fix` heading, it holds the four C-6 verbatim lines, and every code of the
  `Repair blockers:` line appears in it.
- **AC-19** (REQ-42) — Given a reserved attempt and a changed byte in `tests/test_a.py`, `check
  --stage green` reports `frozen-tests-changed`; given an attempt whose `test:` commit added
  `tests/test_b.py` and a later edit to it, `outcome` reports `frozen-tests-changed` with terminal
  `violation`.
- **AC-20** (REQ-43) — Given an edited description after reservation, `check` reports
  `contract-changed`; given a recheck record with another `contract_digest`, `outcome` reports
  outcome `contract-changed`.
- **AC-21** (REQ-46) — Given `workflows/atomic-execution-repair.md`, then it contains the literal prefixes
  `tdd: repair red — ` and `tdd: repair green — ` and the C-6 `Status fields:` verbatim line.
- **AC-22** (REQ-47, REQ-48, REQ-50) — Given a dispatched attempt with a `fix:` commit and no newer
  record, `outcome` exits 1 `review-required`; given no commit, a clean tree and `--worker lost`,
  it reports `worker-lost` with `verdict_source: unchanged-tree`.
- **AC-23** (REQ-49) — Given a commit after the start head that is not in `commits:`, `outcome`
  reports `foreign-change`; given a `feat:` commit of the attempt, the same.
- **AC-24** (REQ-51, NFR-01, NFR-02, NFR-05) — Given a recheck record resolving `T-01/F1` and adding
  `T-01/F2` (`important`, no `same_as`), progress is `regression`; with `T-01/F2` `same_as: T-01/F1`
  and `remains` for F1, `no-progress` with `repeats: ["T-01/F2"]`; with F1 resolved and nothing new
  but verdict NEEDS WORK, `progress`; running every subcommand twice gives byte-identical stdout,
  the fixture tree's bytes, modes and mtimes and `.git` are unchanged, no module of `socket`,
  `http`, `urllib`, `ssl` is imported, and stderr lines contain no finding title.
- **AC-25** (REQ-52, NFR-03, NFR-04) — Given a `rejected` local attempt and a policy authorizing
  escalation, `next_action` is `classify`; with `no-change`, `reserve-escalated`; without a policy
  file, `close_line` ends `exhausted | local`; given a 1,048,577-byte draft, exit 2
  `input-too-large`; given Python 3.10 (version guard imported by path), exit 3.
- **AC-26** (REQ-53, REQ-54, REQ-57) — Given a `rejected` escalated attempt, `exhausted | escalated`
  with `next_action: stop`; given `--worker blocked --blocker repair-scope`,
  `stopped | worker-blocked-repair-scope`; given `--worker provider-stopped`,
  `stopped | provider-stopped`; given a lost worker and a dirty tree, `stopped | worker-lost-dirty`;
  given an attempt commit, the leaf note `verification: review T-01 check none — blocked` after the
  answered entry and `blocker: verification check test could not complete — x`, outcome
  `recheck-blocked`; given a `none — helper-error` entry instead, `recheck-unrecorded`; given a
  `provider-limit` cancellation, `close` prints `- T-01.E1 | closed | stopped | provider-stopped`;
  and the rule holds the C-5 `Provider:` verbatim line.
- **AC-27** (REQ-55) — Given the exact DONE recheck and its matching DM-20 result receipt, `outcome` reports `accepted`,
  progress `resolved` and `close_line` `- T-01.E1 | closed | accepted | recheck-done`.
- **AC-28** (REQ-58, REQ-59, REQ-60) — Given an open episode with every dispatched outcome recorded and matching
  DM-4 outside resolution and canonical close evidence, `status` reports
  `close`/`resolved-outside`; a bare status change does not; given instead a dispatched attempt with a `fix:` commit, no `OUTCOME`
  and a newer DONE record, `status` reports `outcome`; given a dispatched attempt without commits,
  `dispatched-pending`; with
  `ORCHESTRAIL_REPAIR_POLICY=off`, `status` exits 4 and the state file is unchanged, and after
  unsetting it `status` reports the same slots as before; the rule's step 0 names Step 0 items 1–4, and
  the resume table maps confirmed-ended `dispatched-pending` to
  `outcome --worker lost` and stops if ownership is unknown.
- **AC-29** (REQ-61) — Given a ledger line with an extra field, two `## Repair Episodes` headings, a
  `DISPATCHED` line before its `RESERVED`, or a contract file whose SHA-256 differs from its line,
  every subcommand except `version` and `check-policy` exits 1 `ledger-invalid`.
- **AC-30** (REQ-63, REQ-67, NFR-05) — Given `rules/contract-repair.md`, then the front matter, the five
  sections and the C-4 anchored lines exist exactly once; given `.gitignore`, it contains
  `/.ai/tasks/*/*/repairs/`; `scripts/setup-new-project.sh` and `docs/USAGE.md` contain
  `.ai/tasks/*/*/repairs/`.
- **AC-31** (REQ-64, REQ-65, REQ-66) — Given the delivered files, each C-7 sentence is present
  verbatim, `## Repair Episodes` appears in the Protected Sections Contract, `atomic-execution-repair` appears in
  `docs/USAGE.md` and the pipeline reference, every phrase listed in C-7's constraints is
  unchanged. With the spec 021 extension registered, the front matter holds `reads`, `writes`
  and `called_by` naming `spec-run`. Without it, only the four keys including `loads` are emitted. In
  both modes the `Called by:` line begins with the backticked `/spec-run`.
- **AC-32** (REQ-68, REQ-69, REQ-71) — Given the delivered tree, `bash scripts/validate-contracts.sh`
  and `python3 -I tests/golden-runs.py` finish with zero failures, no file under `tests/` except the eight exact digest substitutions of REQ-68 and no
  byte of the validator differs from the parent revision, and a staged deployment discovers `rule-contract-repair` and
  `atomic-execution-repair` through the canonical source inventory. The existing instruction-lint
  and deployment suites finish with exit 0.
- **AC-33** (REQ-70) — Given `scripts/validate-contracts.sh` and `scripts/sync.sh`, neither contains
  `check-repair-episode`, and `python3 -I scripts/check-repair-episode.py` exits 0 on the delivered
  tree.
- **AC-34** (REQ-72, REQ-73, REQ-74) — Given `.ai/adr/index.md`, a new Accepted entry names the repair
  policy; the ADR names the stop change, ledger, slots, classification, escalation and opt-in;
  `.ai/principles/domain.md` defines the five REQ-73 terms, including `Repair escalation`; `docs/USAGE.md` and the ADR state that
  no effect has been measured and that comparison belongs to spec 012.
- **AC-35** (REQ-63, NFR-06) — Given the rule and `version`, each anchored registry equals the
  corresponding `version` registry; given a temporary copy with one value changed, the suite fails
  naming that line; where spec 013's meter exists, it reports no `rule-size-exceeded` for the rule
  or its split files.
- **AC-36** (REQ-06, C-8) — Given a policy whose `claude` entry has only `effort: high` and a
  synthetic spec 018 decision with `outcome: not-requested` and reasons containing
  `capability-unknown` and `escalation-unverifiable`, `reserve --slot escalated` exits 1
  `effort-not-applied`, and `close --terminal escalation-unavailable --detail effort-not-applied`
  then exits 0; given a policy declaring a model and a spec 005 report with status `fallback` for
  it, exit 1 `model-unresolved`; given a declared model whose resolved identity equals the
  `--local-model` identity and no effort, exit 1 `escalation-identical`.
- **AC-37** (REQ-08) — Given the rule, then it holds the C-5 `Dependents:` verbatim line, and
  `workflows/spec-run.md` still contains "Never start N+1 before N is `reviewed`".
- **AC-38** (REQ-42, REQ-49) — Given R1 with the `commits:` value
  `<C1> test: f returns two, three and four, <C2> feat: f returns two` (a summary with commas) and
  abbreviated 12-character shas, the frozen set is `[tests/test_a.py]`; given a piece `zz test: x`
  as the first piece, `reserve` exits 1 `commits-invalid`. Full bare C1 and C2 IDs and mixed bare and legacy entries freeze the same paths. A legacy `feat` label hiding C1 fails with `commits-invalid`.
- **AC-39** (REQ-41, REQ-42, REQ-25) — Given an R1 variant whose C2 also edits `tests/test_a.py`,
  the frozen set contains `tests/test_a.py` and `allowed_paths` does not; given a variant whose C1
  also adds the stub `src/c.py` that C2 implements and a finding located only in `src/c.py`, the
  frozen set contains `src/c.py` and `classify` reports `eligible: false` with `frozen-location`.
- **AC-40** (REQ-04, REQ-06, REQ-33, C-8) — Given a `spawn-refused` cancellation of the escalated
  attempt `A2`, `reserve --slot escalated` exits 0 with `A3`; given a policy whose `claude` entry
  has only `effort: high` and an effort decision with both DM-7 `escalation_check` booleans true,
  `outcome: requested` and `source: recommendation` (no raise) and a model equal to the local resolution, `reserve --slot escalated` exits 1
  `escalation-identical`; given the same with `source: escalation`, exit 0.

- **AC-41** (REQ-75, REQ-48) — Given the rule, then C-9 has the `repair-state` row and the rule holds
  the C-5 `Unlisted:` verbatim line and states the second-`review-required` stop in step 12; given a
  `--review` record with one changed byte, `outcome` exits 1 `review-invalid`.
- **AC-42** (REQ-25, REQ-20) — Given R1 with `T-01/F1` reclassified `test-missing` with a `coverage`
  reproduction and located only at `tests/test_a.py`, `classify` reports `eligible: true`; given a
  `local-defect` finding with an empty `locations` list, `eligible: true`; given a `local-defect`
  finding located only at `tests/test_a.py`, `eligible: false` with `frozen-location`.

- **AC-43** (REQ-32, REQ-33, REQ-76) — Given simulated sequential repair at reservation, RED
  continuation and recheck dispatch, when the current action is denied, THEN the workflow
  reports `repair-permission-unavailable` and issues zero unauthorized calls. Given a confirmed
  permission refusal during the reserved spawn call, THEN it records one cancellation and
  `closed | stopped | permission-denied`, with no retry. Given a call with ambiguous dispatch,
  THEN it appends neither `DISPATCHED` nor `CANCELLED` and stops `repair-dispatch-unknown`.
- **AC-44** (REQ-58, REQ-77) — Given a dispatched attempt and current harness evidence of the
  original worker, WHEN a new session resumes, THEN a live worker is awaited, an unproven
  state stops with `repair-worker-unknown`, and a confirmed-ended worker with no commits
  reaches `outcome --worker lost`. With a live or unidentified prior Validator, there is
  no replacement Validator. In each stop case the saved attempt and tree are intact.
- **AC-45** (REQ-78) — Given an opened episode, WHEN `status`, `reserve` or `outcome` receives
  a different valid file digest or the opposite file presence, THEN the command exits 1
  `policy-changed` with no new ledger line; restoring the recorded file or its absence
  reinstates the same episode and slot counts.
- **AC-46** (REQ-47, REQ-55, REQ-79) — Given a valid, newly published DONE recheck from the durable check handoff of a repaired
  candidate with the answered review as its prior, WHEN `outcome` runs, THEN it emits
  `accepted`. Change only the recheck's head, sequence or prior and recompute its record and
  notes digests, THEN `outcome` refuses `review-invalid` and emits no accepted terminal.
- **AC-47** (REQ-15, REQ-80) — Given concurrent scheduling and the opt-in flag, WHEN the
  scheduler returns NEEDS WORK, THEN no repair classification or episode is requested, and
  C-10 routes to the spec 027 REQ-16 stop. The sequential fixture with its active policy
  enters C-5 on the same verdict.

- **AC-48** (REQ-47, REQ-55, REQ-77, REQ-81, REQ-82) — Given a saved check intent,
  when the process stops before a dispatch acknowledgement, THEN no second Validator
  is sent without positive evidence that none started. On a confirmed-ended check
  with DONE and matching evidence, THEN proposal and close remain undispatched until
  both accepted ledger lines exist, and 4.4 is barred until canonical close. A resume
  from accepted outcome without atomic close reports `finalize`. A confirmed-ended
  check without a review reports `recheck-unrecorded`; stale candidate evidence forbids
  both acceptance and close.

- **AC-49** (REQ-01, REQ-60, REQ-83) — Given inactive policy on a legacy task with no
  repair evidence, WHEN the leaf returns NEEDS WORK, THEN the old stop applies
  without a repair helper call. With an existing open episode or an accepted but
  incompletely closed episode, repeat with flag absent, switch off and helper
  unavailable. THEN the available recovery-only probe writes zero bytes, and
  every case issues no worker action and stops `repair-recovery-required`.
- **AC-50** (REQ-07, REQ-77, REQ-84) — Given a live RED worker and committed test files,
  WHEN an interruption occurs before or after continuation acknowledgement, THEN a
  sent receipt forbids resend and an unacknowledged intent stops unless the original
  harness confirms non-delivery to that same worker. An ended worker is never contacted.
- **AC-51** (REQ-55, REQ-79, REQ-82, REQ-85) — Given two valid same-head review records
  with an equal prior, WHEN only one matches the durable receipt of the dispatched
  Validator, THEN only that one may be accepted. Given atomic state complete but
  the original shared return missing, THEN status does not allow step 4.4 until
  the bound original terminal response is recovered and its exact shared effects
  are reconciled. If that response is permanently unavailable, there is no release. Given a known-ended
  partial close with a canonical retry marker, THEN the replacement is journaled
  under the next close sequence, with prior dispatch files intact.
- **AC-52** (REQ-68, REQ-71, REQ-86) — Given the delivered tree, WHEN the standalone
  instruction suite runs, THEN the exact additive C-12 fixtures pass, and removing
  an old protected marker, adding an undeclared one or introducing an unlisted
  deployed skill still fails that suite. The audit and baseline fixture hashes match
  their parent revision.

- **AC-53** (REQ-32, REQ-34, REQ-77, REQ-87) — Given a reserved Implementer and a stop
  after spawn but before `DISPATCHED`, WHEN the fake harness returns a positive
  matching launch acknowledgement, THEN the next action records one `DISPATCHED` line
  and makes zero new spawns. A different identity or absent acknowledgement stops.
- **AC-54** (REQ-04, REQ-05, REQ-06) — Given an authorized escalation with
  `start: local`, an initial direct escalated reservation refuses `slot-order`;
  with `start: escalated` an initial local reservation does likewise. An existing
  pending attempt takes precedence as `attempt-pending`; an already used slot
  refuses `slot-exhausted`.
- **AC-55** (REQ-07, REQ-38, REQ-47, REQ-59, REQ-82) — Given a coverage-only finding
  with a new test that passes, THEN RED produces one test commit, GREEN reports no
  fix change and an independent check follows. Given a bare `atomic-validation:
  complete` marker outside the loop, THEN no outside terminal is emitted. With
  valid DM-4 evidence and complete ownership reconciliation the helper reports
  `resolved-outside`. An accepted outcome lacking its `CLOSED` line is completed
  before finalization, and a pending close receipt never duplicates composite work.
- **AC-56** (REQ-87, NFR-02) — Given the C-11 instrumented helper cases and fake harness
  across all eligibility, permission, dispatch, recovery and finalization scenarios except the instrumentation assertion itself, THEN
  the allowed next actions produce the named trace and every additional process
  event is limited to a listed read-only Git invocation.

- **AC-57** (REQ-08, REQ-58, REQ-81, REQ-82, REQ-83) — Given the first leaf marked
  reviewed while its accepted close result has an unapplied composite return,
  WHEN the task resumes with or without opt-in, THEN `pending` selects that earlier
  leaf before a later one can dispatch. An active resume applies the saved effects
  once and writes FINALIZED before dependent release. An inactive resume stops
  without calls or writes. If the recorded effect is a composite stop, that stop
  remains after re-entry; the composite check is never dispatched again here.
- **AC-58** (REQ-59, REQ-77, REQ-84) — Given a clean committed RED checkpoint and
  the matching live original worker awaiting continuation, WHEN the process
  resumes before intent creation, THEN it saves one intent and sends one message,
  without starting a Validator. Given an opened episode with no reservation,
  the owner's outside resolution is valid on the recorded opening branch and
  worktree only; a different location refuses it.
- **AC-59** (REQ-06, REQ-29, REQ-30, REQ-76, REQ-87) — Given an eligible candidate
  without the next reservation or phase intent, the appropriate preparation
  permits only saving that checkpoint. The armed dispatch refuses until that
  exact checkpoint is present. With an eligible effort decision and matching
  key, request and envelope, reservation succeeds. Change the request to name a
  different attempt, harness, role, model, leaf or declared effort, or refer to
  another valid key, THEN no reservation or tool call is permitted.

- **AC-60** (REQ-33, REQ-76) — Given an explicit pre-worker refusal of the effort
  field or value, THEN the dispatcher records one keyed rejection and, where
  allowed, prepares one omitted-effort retry with the full spec 018 C-4 step 7
  fields. With a distinct prior `baseline_resolved` token the retry request
  carries the exact `retry_floor`; if omission would lower it, or a refused policy
  or escalation value lacks its audit suffix, there is no new worker call.
- **AC-61** (REQ-58, REQ-82, REQ-86, REQ-88) — Given tracked R1 task files and a
  validated repair candidate, inject interruptions after each intent save and
  after the tracked writes for `OUTCOME`, `CLOSED`, the proposal marker, canonical leaf close,
  recognized composite deltas and `FINALIZED`. On active resume the proof
  accepts only matching bytes and replays only incomplete effects. THEN the
  exact reviewed HEAD, prior test/fix history and task state are preserved, the
  canonical close response is used once, and no metadata commit, stash or
  reset occurs. Repeat with a changed tracked product path, changed task bytes,
  staged task bytes, different branch or missing intent; each stops before
  any write or worker call. In a separate supported multi-repository fixture,
  place shared task bookkeeping outside both participating repositories. A dirty
  tracked application path in either declared repository still triggers its
  ordinary preflight stop; the shared task state cannot override that check.

- **AC-62** (REQ-16, REQ-17, REQ-58, REQ-88) — Given an ordinary 4.3 Validator dispatch with active repair in a single
  repository with tracked task state, start before the guard. THEN its exact
  initialization is journaled and applied before any checks launch, including
  `last_action: verification check pending` on a rerun and only the permitted
  blocker reset. Simulate interruption both before and after that initialization
  write. Resume at the same HEAD with no duplicate launch. Once the same
  Validator returns NEEDS WORK and publishes a valid review, interrupt after
  saving the opening intent and before changing the ledger. THEN the task-wide
  scan chooses that leaf
  and exact resume applies the failure/notes and OPENED together once. An
  interruption immediately after replacement is recognized from the postimage
  and creates no duplicate OPENED. HEAD remains the same in both cases. With
  only the verified ordinary implementation `commits:` append the proof still
  passes; unrelated dirty task bytes, source substitution, an unmatched review
  marker or a different HEAD stops. On a persisted `in-progress` block, normal
  `open` and `reserve` refuse `leaf-state`, while `open --initial-verdict`
  with the verified failed projection can produce OPENED. An unavailable
  initial record applies the failed state and exact no-record marker, retires
  that prospective check and takes the default stop with no opening intent.
  Resume then reports no pending repair checkpoint and neither dispatches
  that check again nor creates an episode.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01, AC-49 |
| REQ-02 | AC-01 |
| REQ-03 | AC-02 |
| REQ-04 | AC-03, AC-15, AC-40, AC-54 |
| REQ-05 | AC-04, AC-54 |
| REQ-06 | AC-04, AC-36, AC-40, AC-54, AC-59 |
| REQ-07 | AC-02, AC-15, AC-18, AC-50, AC-55 |
| REQ-08 | AC-03, AC-37, AC-57 |
| REQ-09 | AC-05 |
| REQ-10 | AC-06 |
| REQ-11 | AC-01 |
| REQ-12 | AC-01 |
| REQ-13 | AC-06 |
| REQ-14 | AC-06 |
| REQ-15 | AC-07, AC-47 |
| REQ-16 | AC-08, AC-62 |
| REQ-17 | AC-08, AC-62 |
| REQ-18 | AC-09 |
| REQ-19 | AC-09 |
| REQ-20 | AC-10, AC-42 |
| REQ-21 | AC-10 |
| REQ-22 | AC-11 |
| REQ-23 | AC-12 |
| REQ-24 | AC-12 |
| REQ-25 | AC-12, AC-39, AC-42 |
| REQ-26 | AC-13 |
| REQ-27 | AC-14 |
| REQ-28 | AC-13 |
| REQ-29 | AC-15, AC-59 |
| REQ-30 | AC-15, AC-59 |
| REQ-31 | AC-16 |
| REQ-32 | AC-17, AC-43, AC-53 |
| REQ-33 | AC-17, AC-40, AC-43, AC-60 |
| REQ-34 | AC-17, AC-53 |
| REQ-35 | AC-15 |
| REQ-36 | AC-15 |
| REQ-37 | AC-18 |
| REQ-38 | AC-18, AC-55 |
| REQ-39 | AC-18 |
| REQ-40 | AC-02 |
| REQ-41 | AC-02, AC-39 |
| REQ-42 | AC-19, AC-38, AC-39 |
| REQ-43 | AC-20 |
| REQ-44 | AC-18 |
| REQ-45 | AC-18 |
| REQ-46 | AC-21 |
| REQ-47 | AC-22, AC-46, AC-48, AC-55 |
| REQ-48 | AC-22, AC-41 |
| REQ-49 | AC-23, AC-38 |
| REQ-50 | AC-22 |
| REQ-51 | AC-24 |
| REQ-52 | AC-25 |
| REQ-53 | AC-26 |
| REQ-54 | AC-26 |
| REQ-55 | AC-27, AC-46, AC-48, AC-51 |
| REQ-56 | AC-05 |
| REQ-57 | AC-26 |
| REQ-58 | AC-28, AC-44, AC-57, AC-61, AC-62 |
| REQ-59 | AC-28, AC-55, AC-58 |
| REQ-60 | AC-28, AC-49 |
| REQ-61 | AC-29 |
| REQ-62 | AC-03 |
| REQ-63 | AC-30, AC-35 |
| REQ-64 | AC-31 |
| REQ-65 | AC-31 |
| REQ-66 | AC-31 |
| REQ-67 | AC-30 |
| REQ-68 | AC-32, AC-52 |
| REQ-69 | AC-32 |
| REQ-70 | AC-33 |
| REQ-71 | AC-32, AC-52 |
| REQ-72 | AC-34 |
| REQ-73 | AC-34 |
| REQ-74 | AC-34 |
| REQ-75 | AC-41 |
| REQ-76 | AC-43, AC-59, AC-60 |
| REQ-77 | AC-44, AC-48, AC-50, AC-53, AC-58 |
| REQ-78 | AC-45 |
| REQ-79 | AC-46, AC-51 |
| REQ-80 | AC-47 |
| REQ-81 | AC-48, AC-57 |
| REQ-82 | AC-48, AC-51, AC-55, AC-57, AC-61 |
| REQ-83 | AC-49, AC-57 |
| REQ-84 | AC-50, AC-58 |
| REQ-85 | AC-51 |
| REQ-86 | AC-52, AC-61 |
| REQ-87 | AC-53, AC-56, AC-59 |
| REQ-88 | AC-61, AC-62 |

Every AC names at least one REQ above. Shared gates: G1 — REQ-09, C-5 step 14, C-10 row 006
(identities, requested/resolved/actual, unknown stays unknown); G2 — C-10 row 012 (no-repair arm,
comparisons owned by 012); G3 — REQ-07, REQ-22, REQ-38–REQ-47 (test-first, frozen RED intact,
independent recheck, owner stops kept); G4 — REQ-01, REQ-12, REQ-17, REQ-60, C-8 (conservative
paths, no hidden substitution); G5 — Actors, NFR-02, REQ-08 (single writer, read-only helper,
optional); G6 — C-11, REQ-68–REQ-70 (failing fixtures first, no paid run); G7 — REQ-11, REQ-60,
DM-1 (disable, resume, preserved evidence); G8 — REQ-05, REQ-74 (no invented economics, no cap).

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| The Validator classifies a non-local defect as `local-defect` | Wasted attempt or wrong repair | Medium | Overrides from severity, obligations, risks and cross-leaf paths; scope and frozen checks; independent recheck; one attempt per slot |
| The new-file-only rule for tests forces an existing test file to stay incomplete | More `repair-scope` stops | Medium | Conservative by design (A-12); spec 012 can justify relaxing it |
| Effort escalation is never applicable while both harnesses declare `unknown` | Effort-only policies always stop | High | Documented (C-8); owner declares a model escalation or none |
| A forged decision line in `### Assumptions` | Episode reopened without the owner | Low | Text rule (P10 limitation); lines are reviewed with the state file; reopen keeps earlier episodes visible |
| Orphan records accumulate | Clutter in an ignored directory | Low | Never reused (REQ-62); deletion after required close and finalization is safe |
| A composite or future parallel caller diverges from the repair contract | A leaf repairs against another episode or candidate | Medium | C-10 defines the sequential interface and preserves 027's existing stop until its adapter is explicit |
| Workflow edits break a frozen phrase | Validator red | Low | C-7 constraints; AC-31, AC-32 |

## Assumptions

- A-01 | File names | Resolved: canonical workflow `/atomic-execution-repair` (phase `atomic-execution`, step `4`) and current rule names | Source: `.ai/specs/README.md` (dependency table); `.ai/specs/completed/011-model-only-harnesses-and-rule-naming.md` Notes → Files and sections created after this spec, DM-3, DM-11 | Reversible: yes
- A-02 | Opt-in form | Resolved: per-invocation `/spec-run` flag `--repair-policy bounded-local`; the owner's flag is the per-run authorization, the ADR records the stop change | Source: original REQ-01 and §1; README workstream 8 (`.ai/specs/README.md`, roadmap workstream 8); G3 owner-stop rule | Reversible: yes
- A-03 | Disable switch | Resolved: `ORCHESTRAIL_REPAIR_POLICY=off`; any value other than unset, empty or `on` disables | Source: spec 014 REQ-32 rule, shared by specs 015, 017, 016, 018 | Reversible: yes
- A-04 | Where the tooling lives | Resolved: helper and suite under `scripts/`, outside the validator inventory and `tests/` | Source: ADR-0019 Decision 3 (`.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-80`) | Reversible: yes
- A-05 | Who classifies | Resolved: the Validator (independent, already holds the findings) writes a draft; the helper applies deterministic, more restrictive overrides | Source: original §3 roles; G3; spec 017 C-6 row 019 leaves classification to this spec | Reversible: yes
- A-06 | Critical findings | Resolved: any `critical` finding makes the episode ineligible | Source: original §7 step 10 and REQ-02; `workflows/atomic-validation-check.md:158-163,185-187` (weakened tests or `red`, `not-started` or `failed` with complete execution are critical) | Reversible: yes
- A-07 | Repair requires a spec 017 record | Resolved: no record → today's stop | Source: spec 017 C-6 (finding ids, outcomes); G4 conservative path | Reversible: yes
- A-08 | Ledger location | Resolved: protected append-only lines in task `state.md` as the authority on limits, write-once JSON under the ignored `<task>/repairs/` for detail | Source: original §6 (protected from compression); spec 018 DM-5 precedent; spec 015 REQ-37 ignore precedent | Reversible: yes
- A-09 | Economic choice | Resolved: the owner's `start` value; no probability or cost in this spec; arithmetic belongs to spec 012's calculator | Source: original REQ-05 and §10; `.ai/specs/completed/012-golden-run-tests.md` `## Source` (original text, break-even example), REQ-11, DM-13 | Reversible: yes
- A-10 | Escalation authorization | Resolved: only an owner policy file naming a model and/or effort per harness; without it no escalation | Source: original REQ-06 ("no permitted candidate means an explicit stop") | Reversible: yes
- A-11 | Partial escalation | Resolved: every declared component must be applied, else `escalation-unavailable` | Source: G4 no hidden substitution; spec 018 C-6 row 019 leaves the handling to this spec | Reversible: yes
- A-12 | New files in a repair | Resolved: only new test files, only at stage `red`; no edits to existing test files outside allowed paths | Source: `rules/contract-tdd-green.md:6-25` (frozen set; added tests allowed); best practice, smallest reversible choice for deterministic frozen-file checks | Reversible: yes
- A-13 | Characterization and `n-a` leaves | Resolved: no new tests in either; repairs there rely on frozen pins or failing checks (or inspection for `n-a`) | Source: `rules/contract-tdd-characterization.md:27-32` (a fix in a refactor must be split), original §9 | Reversible: yes
- A-14 | Lost repair worker | Resolved: never recreated within the attempt; its commits get a recheck, an unchanged tree keeps the prior verdict | Source: original §7 "a failure/timeout does not return the slot"; spec 015 C-7 | Reversible: yes
- A-15 | Blocked attempts | Resolved: end the episode `stopped` without a further review | Source: `rules/protocol-orchestration-escalation.md:49-59` (a blocker stops the run) | Reversible: yes
- A-16 | Missing context | Resolved: the Orchestrator asks the Arbiter; a cited answer enters the contract; an uncited answer is class B and stops | Source: `rules/contract-orchestration-roles.md:25-40`, `rules/protocol-orchestration-escalation.md:6-28` | Reversible: yes
- A-17 | Model escalation mechanics | Resolved: a temporary one-row plan resolved through the existing `--resolve-plan` CLI, no fallback | Source: `scripts/model_plan.py:167-180`, `scripts/model-catalog.py:397,433-457`; `rules/contract-model-selection.md:75-90` | Reversible: yes
- A-18 | Plan row during repair | Resolved: the Orchestrator writes `done` over `blocked` at reservation and before the recheck | Source: spec 015 DM-5 validator transitions and DM-9 predicates (`.ai/specs/completed/015-orchestrator-overhead.md` DM-5 and DM-9) | Reversible: yes
- A-19 | Spawn refusal | Resolved: one cancellation per slot, then stop | Source: spec 018 REQ-10 (one new spawn after a refusal); P5 | Reversible: yes
- A-20 | Reopening and unknown dispatch | Resolved: only by owner decision lines in `### Assumptions` | Source: original §8; spec 017 DM-7a decision-section precedent | Reversible: yes
- A-21 | Sequential and concurrent callers | Superseded by A-35 | Source: earlier reconciliation with the pre-consolidation spec 23 | Reversible: yes
- A-22 | Policy disabled mid-episode | Resolved: episode paused, not closed; re-enabling continues it with its slots | Source: original §11 row "policy disabled"; reset protection §8 | Reversible: yes
- A-23 | Commit types | Resolved: repair commits are `test:` (new tests) and `fix:` | Source: `rules/contract-git-commits.md:12-16` | Reversible: yes
- A-24 | Run log | Resolved: no new events or fields; `atomic-execution-repair` steps logged with existing vocabulary as step names derive from workflow files | Source: `rules/contract-run-log-values.md:30-34`; spec 015 REQ-31 precedent | Reversible: yes
- A-25 | Timeouts and caps | Resolved: none | Source: ADR-0020; G8 | Reversible: yes
- A-26 | Fix leaves and composite children | Resolved: covered when validated through step 4.3; composite integration excluded | Source: `workflows/spec-run.md:1224-1232` (step 6 reuses step 4 handoffs); `workflows/composite-validation.md:295-335` | Reversible: yes
- A-27 | Escalation with unknown effort capability | Resolved: `effort-not-applied`, stop | Source: coordinator note (both harnesses declare `unknown`); spec 018 C-3 step 6 | Reversible: yes
- A-28 | Spec 016 evidence lines | Resolved: copied verbatim as `Evidence` items (DM-8 `evidence_refs`; not spec 013 DM-7 evidence references); the repair's own captured runs append OUTPUT lines inside DM-13 entries | Source: `.ai/specs/completed/016-bounded-tool-output.md` DM-9, C-7 row 019 | Reversible: yes
- A-29 | Tree cleanliness at reservation | Resolved: this spec's own definition (outside the task directory and `AI_DIR`); spec 017's `subject.clean` is not read | Source: `.ai/specs/completed/017-scoped-verification.md` DM-3 `clean` (counts `AI_DIR` paths); ADR-0012 (tracked `.ai/` here) | Reversible: yes
- A-30 | Collection stubs and touched test files | Resolved: every path of a `test` commit stays frozen (stubs have no machine-readable marker); only local-defect or missing-context findings with nonempty locations entirely outside allowed paths trigger frozen-location; test files added by GREEN follow `rules/contract-tdd-green.md:8-28` and are not frozen | Source: `workflows/atomic-execution-tests.md:185-189`; `rules/contract-tdd-green.md:8-28`; G3 | Reversible: yes
- A-31 | Effective escalation | Resolved: every declared component must resolve and at least one must change the dispatch (model differs from the local resolution, or spec 018 raised effort with source `escalation`) | Source: G4; spec 018 C-3 step 5 (`.ai/specs/completed/018-reasoning-effort-policy.md` C-3 step 5) | Reversible: yes
- A-34 | Former spec 23 naming and writer | Superseded by A-35 | Source: historical spec 23 at `42325d2` | Reversible: yes
- A-33 | Dirty tree on resume | Superseded by A-46 for narrowly verified tracked repair bookkeeping; ordinary dirty changes keep the same preflight stop | Source: `rules/contract-git-branches.md:16-24`; G4 (ambiguous state stops before mutation) | Reversible: yes
- A-32 | Concurrent Orchestrators | Resolved: unsupported, no lock; sequential re-reservation refused `attempt-pending` | Source: `.ai/specs/completed/015-orchestrator-overhead.md` Out of Scope | Reversible: yes

- A-35 | Scheduler ownership | Resolved: 019 delivers the sequential loop and stable episode handoff. 027 owns later concurrent admission, stop mapping and recovery; 024 owns its sequential composite caller | Source: spec 027 REQ-06–REQ-09 and REQ-11–REQ-17, spec 024 REQ-54 | Reversible: yes
- A-36 | Permission and live writer evidence | Resolved: verify current permission for each affected action; ambiguous dispatch or worker state leaves the reservation intact for reconciliation | Source: `.ai/principles/architecture.md:82-89`, `workflows/spec-run.md:445-460`, original §7 and §8 | Reversible: yes
- A-37 | Owner file changes during an episode | Resolved: pin validated policy identity and exact bytes to the opened episode, including absence | Source: original §8 reset protection and C-8 exact owner authorization | Reversible: yes
- A-38 | Recheck binding | Resolved: require new publication for the current branch, worktree, head, contract and exact answered record; current evidence governs continuation | Source: spec 017 DM-5 and DM-7, original REQ-07–REQ-08 | Reversible: yes
- A-39 | Delivery and regression | Resolved: use the current automated inventory, standalone lint and deployment tests, and the archived 012 offline regression suite | Source: `scripts/deploy-skills.py:559-589`, archived specs 011 DM-3 and 012 REQ-81 | Reversible: yes

- A-40 | Validation handoff durability | Resolved: durable intent per phase and candidate, independent check before acceptance, ordinary atomic proposal and close after its durable accepted terminal | Source: `workflows/atomic-validation-propose.md:33-39`, `workflows/atomic-validation-close.md:20-47`, spec 017 DM-7 and original REQ-08 | Reversible: yes

- A-41 | Existing partial repair with opt-in off | Resolved: a read-only recovery fence preserves any already-open checkpoint and blocks overlapping writers | Source: `.ai/principles/architecture.md:29-44`, original §8 and DM-19 | Reversible: yes
- A-42 | Additive lint and deploy assertions | Resolved: append exact named repair cases in the standalone instruction suite; keep historical evidence and official validator unchanged | Source: `scripts/check-lint-instructions.py:1398-1422`, `:1500-1521`, `:1751-1784` and archived 011 | Reversible: yes

- A-44 | Task-wide recovery order | Resolved: scan all repair episodes before selecting a leaf, even with repair inactive or a reviewed plan row | Source: `workflows/spec-run.md:204-226`, DM-3 and DM-20 | Reversible: yes
- A-45 | Exact effort evidence | Resolved: bind the current request, resolver result and persisted decision key to the reserved attempt and pinned owner policy | Source: spec 018 DM-5–DM-7 and C-4 | Reversible: yes
- A-43 | Offline behavioral tests | Resolved: drive production helper gates with synthetic events in R1 and assert actual fake calls, resulting records and helper process events | Source: C-11 and archived 012's offline discipline | Reversible: yes

- A-46 | Tracked repair resume | Resolved: only the exact active repair branch and candidate may resume through saved, proven tracked bookkeeping deltas; the normal clean-tree stop continues for every other tracked change | Source: `workflows/spec-run.md:204-226`, `rules/contract-git-branches.md:16-24`, DM-23 | Reversible: yes
- A-47 | Unrecoverable canonical close response | Resolved: retain the accepted checkpoint and stop until its bound original response is recovered; inferred owner reconciliation cannot fabricate a repair close receipt | Source: spec 017 publication and C-5 / DM-20 | Reversible: yes

- A-48 | Consumer setup | Resolved: append the repair entry only for tracked knowledge. The default ignore already covers the whole directory. | Source: `scripts/setup-new-project.sh:177-207`, `tests/state-tool.py:5590-5650` | Reversible: yes
- A-49 | Metadata | Resolved: include mandatory `loads:` declarations under the current schema independently of generated reference metadata. | Source: `workflows/atomic-execution-finalize.md:1-42`, `rules/contract-loads.md:6-26` | Reversible: yes

## Decisions

- 2026-12-24 — Reconciled the C-12 reader locations with the shipped parent. The audit and migration fixture remain unchanged.
- 2026-12-23 — The owner authorized only checksum maintenance for REQ-68.
  Adding REQ-67 alone to the clean integration tree invalidated the dependency checks at
  `scripts/validate-contracts.sh:2884,2897,2910` and `tests/state-tool.py:5482`.
  The initial approval covered four setup references and the manifest digest.
- 2026-12-24 — The owner directed correction of the remaining checksum conflict.
  REQ-64 also changes the dependency of `tests/model-workflow.py:133,159` and
  `tests/golden-runs.py:6048`. Review all seven call sites and update only their
  dependency hashes and the manifest digest. Keep all executable arguments intact.
  Require the guard to reject an altered dependency after the change.

N/A — auto mode; every resolution is recorded under Assumptions.

## Clarifications

### Session 2026-11-14

- No question was put to the owner (auto mode under standing authorization). A coordinator note
  reported the finished state of specs 016 and 018 (effort capability `unknown` on both harnesses;
  016's notes lines and outcome kinds); folded into C-8, A-27 and A-28.

### Session 2026-12-02

- The in-place refinement was authorized in auto mode. Current naming, peer ownership, exact
  authorization and recovery were reconciled from the sources named in A-35–A-40. No new
  owner question was required.

### Session 2026-12-23

The delivery request authorizes implementation after independent review. Keep the original
Source and earlier snapshots as provenance. The following current anchors take precedence
over older line numbers for the same operations. Use the existing sequential child handoff at
`workflows/spec-run.md:677-690` for an active, unintegrated failed child. Preserve
the stop for inactive repair and all integration failures. Keep tracked
review deltas inside the existing verified publication or manual fallback transaction
(`workflows/spec-run.md:1110-1121`). Keep all other gates in force.

## Open Questions

- Q-01 | non-blocker | Should this repository track `<task>/repairs/` as knowledge (ADR-0012)
  instead of ignoring it? Impact: detail survives a fresh clone. Recommended: ignore, matching
  specs 015 and 017; limits already survive in the ledger lines.
- Q-02 | non-blocker | Should a repair be allowed to add tests to an existing test file when every
  test named in the RED digest stays byte-identical? Impact: fewer `repair-scope` stops.
  Recommended: no until spec 012 shows misses do not rise.
- Q-03 | closed | The question of adding repair to the former single-session workflow
  was retired with that workflow. The standalone NEEDS WORK stop still applies.

## Notes

### Current names and deployment

Archived [spec 011](011-model-only-harnesses-and-rule-naming.md) DM-3, DM-11
and Notes → Files and sections created after this spec define `atomic-execution-repair`,
phase `atomic-execution`, step `4`. The migration record locates `contract-phases`,
`contract-state-files`, `contract-orchestration`, `contract-tdd` and
`/atomic-validation-check` (`docs/audits/2026-11-25-rule-migration-map.md:13-34`,
`:55-79`, `:340-357`). The added rule and workflow declare new identities. C-7 adds
references to canonical sections. Historic source and changelog names remain provenance.

### Implementation hints (nonbinding)

- Hint: order — (1) suite skeleton and fixture R1 with failing cases; (2) ledger parsing, `status`,
  `open`; (3) `classify` and overrides; (4) `reserve`, `check`, `cancel`; (5) `outcome`, progress,
  `close`; (6) rule and workflow text with failing text cases first; (7) docs, ignore rule, ADR.
- Hint: reuse spec 017's C-3 parsing code by copying the rules, not by importing its helper, so that
  each helper stays independently runnable.
- Hint: spec 016's DM-5 records help the repair Implementer locate the first failing test in a
  captured output.

### Change record

- 2026-12-02 — reconciled canonical names, the current sequential stop, archived delivery
  and regression evidence, concurrent ownership, and the 016–018 evidence and dispatch
  interfaces. Added and traced exact policy identity, permission and ownership checks,
  and the two-phase independent validation handoff. Historical Source and IDs retained.
- 2026-11-14 — reconciliation with refined peer specs. Targeted edits against specs 012, 23, 011, 014, 015, 017, 016, 018 and 020 in their refined state; no id renumbered, no Q answered. (1) DM-8 `evidence_refs` reads the spec 017 receipt `output` object by mode (`direct`: stream digests; `capture-output`: `reference`, `artifact_id`, `manifest_sha256`) and `findings` come from `findings[].id`. (2) Every spec 017 field this spec reads was checked against spec 017 C-6 row 019; C-10 row 017 now lists them by name. (3) REQ-47, C-5 step 12 and C-10 row 017 state that a recheck is an ordinary spec 017 leaf review whose prior is the answered record and that spec 017 neither ends nor removes the deferred stop. (4) and (5) Every citation of specs 012, 23, 011, 014, 015, 017, 016 and 018 by line number is replaced by a requirement, data-model, contract or section id; REQ-45 and C-10 row 016 follow spec 016 DM-3, DM-9 and C-7 row 019. (6) Spec 23 REQ-54 now wires repair: the Source, Out of Scope, A-21, the spec 23 follow-up and C-10 row 23 state the carry-over of the episode key, the handoff stage `repair` and the no-repair cases; A-34 added. (7) C-4 and C-6 state spec 011's kind, `load`, `phase` and `step`. (8) C-8 step 3 and C-10 row 018 state that an `escalation-unverifiable` effort is never substituted and that a spec 018 stop stays spec 018's own. (9) C-10 row 020 states the read-only contract and the ledger fields spec 020 reads. (10) C-10 row 012 maps the two switches onto spec 012 REQ-52 `switches`.
- 2026-11-14 — second reconciliation pass. Targeted edits against specs 021, 23, 011 and 015; no id renumbered, no Q answered, no requirement or acceptance criterion added (AC-31 gains one clause). (1) Terminology "Repair attempt", DM-2 and C-10 row 015 state that the repair `attempt_id` is not a spec 015 `attempt_id` while the spawn of the repair Implementer is a spec 015 attempt with `supersedes` lineage through `attempt`, that repair resume is governed by `status` alone, that `compose`, `render` and `receipt` are not used for repair, that `reconcile` entries for repair attempts are ignored, and that the `blocked` to `done` plan-row rewrite is a manual write the spec 015 helper neither performs nor verifies. (2) C-6 gains the metadata paragraph: front matter keys `reads`, `writes` and `called_by` (`spec-run`) and a `Called by:` line that begins with the backticked command (spec 021 REQ-05, REQ-23, REQ-35, REQ-46 and A-54); AC-31 asserts it. (3) C-10 row 23 and A-34 say that spec 23 states the broad-stop case itself (23 REQ-04, REQ-54, C-6 row 8, A-29) and its Terminology rows "Episode key" and "Slot" match A-34; the Notes follow-up is updated. (4) A Notes sentence records that `rules/contract-repair.md` moves no text out of a mapped rule, so no name-map row under 011 REQ-68, and the C-7 anchors of the `pav-check`, `spec-run` and `workflow-globals` edits are given by sentence first, with today's line numbers only as a locator. (5) to (7) Checked and unchanged: the spec 017 fields read are those of 017 C-6 row 019 only; C-8 step 3 and C-10 row 018 agree with 018 C-6 row 019, REQ-29 and C-3 step 5; no citation of specs 012, 016 or 020 by line number remains.
- 2026-11-14 — independent final review: spec 016 lines are `Evidence` items, not 013 DM-7 evidence references; REQ-33 sets 018's `session.parameter: "absent"` after an effort refusal; `DECISION.json` shape fixed; disable switch follows spec 014 REQ-32; `/pav-check` insertion anchor corrected; neutral provenance wording; citations corrected.

### Rejected alternatives

- Creating a fix-task leaf for every leaf NEEDS WORK — rejected: new branches, plan rows and full
  cycles redo correct work (original REQ-03).
- Reusing `/atomic-execution-implement` with a flag — rejected: its Guard asks before overwriting a completed
  execution, and its GREEN flow assumes the original RED set.
- Classification by the Orchestrator or the Arbiter — rejected: the Orchestrator is context-bounded
  and the Arbiter answers only class A with citations.
- A journal-only ledger — rejected: deleting an ignored directory would reset limits.
- Probability-based strategy selection — rejected: no calibrated data (original §10).
- Recreating a lost repair worker inside its attempt — rejected: a second model run per slot.

### Follow-ups outside this spec (not edited here)

- Spec 024 owns its sequential composite caller through its REQ-54. Spec 027 owns any
  parallel adapter and the replacement contract required by its REQ-16.
- Spec 018: its C-4 step 2 "Escalation: `null` unless supplied by spec 019" is satisfied by C-8 step 3.
- `.ai/specs/README.md`: no change required; the workstream row already names this spec.

## Readiness Checklist

| # | Check | Result |
|---|---|---|
| 1 | Goal describes the outcome in one paragraph | PASS — optional bounded repair, frozen RED, fresh independent check and explicit escalation |
| 2 | Out of Scope names concrete exclusions | PASS — concurrent scheduling, composite integration, review coverage, model eligibility and economics stay with their owners |
| 3 | Stable requirements name observable behavior | PASS — original identifiers retained and REQ-76–REQ-88 appended |
| 4 | REQ and AC trace in both directions | PASS — Traceability covers REQ-01–REQ-88 and AC-01–AC-62 |
| 5 | Acceptance criteria are binary and test-first | PASS — synthetic R1 and named acceptance variants define observable helper outcomes, tree preservation and workflow gates |
| 6 | Non-functional targets are measurable or N/A | PASS — NFR-01–NFR-06 have checks and NFR-07 delegates evaluation |
| 7 | Model and interfaces are defined | PASS — DM-1–DM-23 and C-1–C-12 define the records and caller contracts |
| 8 | Boundary, failure and concurrency cases are covered | PASS — malformed evidence, lost permission, interrupted dispatch, stale candidate and sequential fallback cases |
| 9 | Ambiguities are recorded | PASS — A-01–A-49 and Q-01–Q-03 |
| 10 | No blocker question remains | PASS — Q-01–Q-03 are non-blockers |
| 11 | Current-code claims cite verified anchors | PASS — current anchors at `e6330db5`; historical Source stays pinned |
| 12 | Terminology follows the domain | PASS — separate repair slots, episode, escalation and independent review |
| 13 | Feature is sized for 1–8 subtasks | PASS — ledger and recovery, classification, reservation, repair workflow, outcome and validation, rule integration, and docs |
| 14 | Devil's Advocate review | PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none. |

Verdict: **READY FOR DEVELOPMENT**.
