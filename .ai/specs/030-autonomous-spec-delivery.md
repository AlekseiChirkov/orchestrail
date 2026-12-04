# 030. Autonomous specification delivery

## Source

Owner request in the conversation on 2026-12-03, translated from Russian:

> For `.ai/specs/12-report-midnight-boundary.md`, run `spec-draft --auto-mode`.
> Once it finishes, run `spec-run --allow-pr`. Once that finishes, merge all PRs and
> run `finalization`. After everything finishes, commit the remaining changes and
> merge into `dev`. Resolve blockers yourself. When a decision is needed, analyze the
> problem and choose the best option. Keep going until the work is complete and
> return to me when it is finished.
>
> Move this instruction into the workflows so the described workflows can run
> autonomously without human participation. Write a specification following the
> same principles as the other specifications. Wait for my permission to implement it.

The example path identifies the input in the original request. The current request
authorizes writing this specification only.

## Context & Problem

- `/spec-draft` has an autonomous authoring mode, an explicit overwrite guard and a
  manual handoff to implementation (`workflows/spec-draft.md:14`, `:49`, `:56`, `:319`, `:331`).
- `/spec-run --allow-pr` publishes a reviewed stack. It retains a human gate for missing
  intent, uses the default branch for a single-repository stack and stops on the quick
  path. Its preflight also rejects tracked changes, which can include a freshly refined
  tracked spec (`workflows/spec-run.md:54`, `:193`, `:229`, `:243`, `:299`,
  `rules/contract-git-branches.md:21`).
- The phase contract limits automatic handoffs to declared parents. The publication
  and Git contracts reserve PR merging for the owner. The Claude Code Git hook routes
  `gh pr merge` and recognized merge endpoints to approval (`rules/contract-phase-control.md:14`,
  `:62`, `rules/contract-git-publication.md:17`, `rules/contract-git-flow.md:28`,
  `hooks/git_rails.py:3893`, `:3898`).
- Standalone Finalization owns verified cleanup and archival. It has no commit or
  publication authority and requires both a successful `finish` result and the persisted
  marker (`workflows/finalization.md:23`, `:28`, `:178`, `:234`,
  `rules/contract-git-finalization.md:8`).
- The source Codex capability profile currently declares `sub-agents`, `agent-messaging`
  and `git` as unknown. `/spec-run` requires each declaration and the permitted session
  tool to be available (`harness/codex/capabilities.md:21`, `:31`, `:49`,
  `workflows/spec-run.md:67`).

Today these boundaries require the owner to drive the transitions and Git integration by
hand. The requested sequence needs its own invocation, a narrow authorization contract
and durable evidence across the boundaries.

## Goal

From one owner-authorized invocation, refine one specification, deliver and integrate
all its validated pull requests, close the task through Finalization, and publish any
remaining task-owned closure changes to the same integration branch. Complete routine
decisions and recoverable work within the run, and produce one terminal report with
the outcomes and the evidence needed to verify or resume it.

## Scope

- Add a reusable, instruction-led entry point under `workflows/` with a bounded scope
  of authority for child modes, GitHub PR integration and post-finalization publication.
- Support one existing project-local Markdown spec for one task in one GitHub repository,
  with `dev` as the default integration branch and an explicit same-repository override.
- Reuse existing draft review, development, TDD, independent validation, PR readiness
  and Finalization. Add the opt-in handoffs, decision routing and evidence needed across
  them, including interruption recovery and externally enforced stops.

## Out of Scope

- Running the example or implementing this specification before separate owner approval.
- Batch delivery of multiple specifications, umbrella repository sets and multi-phase
  delivery in one invocation.
- Squash or rebase integration, forced updates, automatic repair of externally rewritten
  stacks, GitHub-native stacked PRs, GitHub merge queues in the first release, and
  branch-protection or permission changes. Existing manual delivery and `/restack`
  remain available.
- Source deployment, migrations, paid runs, new background services and unattended
  execution beyond the agent session. A mandatory deployment remains a separate blocker
  if existing evidence cannot satisfy it.

## Actors & Roles

| Actor | Responsibility |
|---|---|
| Repository owner | Selects the spec and target by invoking the workflow with existing repository authority. |
| Delivery controller | Owns the sequence, delegated decisions, durable handoffs, PR retargeting and merging, and closure publication. |
| Child workflow owners | Own their stage mutations and shared writes during the handoff. `/spec-run` owns development commits and draft/ready publication. `/finalization` owns cleanup and archival. The controller resumes ownership once the child hands off an accepted checkpoint. |
| Independent reviewers | Perform the draft critique, implementation validation and source-bound closure checks under their existing isolation rules. |
| GitHub and the harness | Enforce authentication, branch rules, required checks and reviews, and tool restrictions. |

## Terminology

- **Delivery run** means the opt-in operation bound to one physical repository, spec,
  task and integration branch, including any resumed invocation.
- **Delivery stack** means the ordered set of distinct canonical PRs produced by
  `/spec-run` for this task. Shared-branch fix leaves may reference the same PR.
- **Integration branch** means the existing origin branch selected at invocation and
  used as the root of the stack and the destination of every merge. Local Git rails still
  classify the remote default branch as protected (`rules/contract-git-flow.md:14`).
  GitHub enforces its effective rules on the actual merge target.
- **Closure changes** means the exact tracking-policy-approved knowledge edits and archive
  relocations accepted by Finalization and still awaiting publication.
- **Hard blocker** means an unsatisfied authority, safety, evidence or policy condition,
  or an external prerequisite that supported recovery cannot satisfy.

## Requirements

### Entry and development

- **REQ-01.** WHEN the owner invokes the workflow, THE SYSTEM SHALL bind the run to
  the selected spec, the physical repository and its authoritative `origin`, the existing
  integration branch and the explicit operation scope before invoking a mutable stage.
- **REQ-02.** IF initial preflight cannot verify a supported target, repository authority,
  child capability or permitted publication path, THEN THE SYSTEM SHALL stop before
  changing the spec, creating task state or publishing anything.
- **REQ-03.** WHEN a fresh run starts, THE SYSTEM SHALL run `/spec-draft --auto-mode`
  on the selected spec and pass its exact reviewed revision to development only when
  the verdict is `READY FOR DEVELOPMENT`.
- **REQ-04.** WHEN development starts, THE SYSTEM SHALL run `/spec-run --allow-pr`
  with the bound base and the explicit delivery mode, using the full reviewed stack.
  Fresh delivery Discovery selects `full` even when all quick eligibility checks pass,
  and records the actual gate results and explicit full-route reason before any inline
  contract is created. An existing quick task outside this run stays under its own contract.
- **REQ-05.** WHEN the reviewed draft is present as an unstaged change to a tracked spec,
  THE SYSTEM SHALL admit exactly that change during child preflight only with the clean
  starting index and a matching path, original blob and reviewed digest. Normal resume
  checks still govern all other paths. Deliver the reviewed spec under repository tracking
  policy without adding it to the test-only RED commit.
- **REQ-06.** WHEN a child surfaces a decision within the delegated task scope, THE SYSTEM
  SHALL resolve it using project evidence and the Autonomous Decision Protocol, record
  the options, chosen answer and rationale with cited authority, and resume the earliest
  affected checkpoint. This includes resolvable class-B questions at the batch gate or
  during execution. Preserve earlier RED and accepted results unless the existing repair
  and verification contracts require superseding them with retained evidence.

### Integration and closure

- **REQ-07.** WHEN `/spec-run` has completed independent Validation and all stack PRs
  have passed the existing readiness gate and become ready, THE SYSTEM SHALL freeze
  the repository-bound ordered manifest of distinct PRs and their validated full heads,
  original bases and pre-review evidence before making any merge request.
- **REQ-08.** WHEN the next stack PR is eligible, THE SYSTEM SHALL integrate that one
  PR into the bound integration branch using a GitHub merge commit with an expected-head
  precondition and a verified boundary that excludes intervening PR and ref writers. Integrate
  oldest-first. After proving that every predecessor is reachable from the live integration
  branch, retarget the next PR from its recorded predecessor branch to the integration
  branch. Derive the PR's expected change from its frozen original branch-point tree and
  head tree. Verify the target generation, expected merge base, eligible server rules and
  independently checked result tree before each merge. Preserve historical branch and base
  fields. Block out-of-order merges, overlapping or rewound drift, unverified base ancestry
  and material differences from the validated change.
- **REQ-09.** WHEN a merge or retarget attempt returns or its result is uncertain,
  THE SYSTEM SHALL reconcile against authoritative PR and Git evidence before advancing
  or retrying. A verified merge requires the expected PR repository, number and head,
  intended base, a dated merged outcome, and a reachable two-parent merge commit whose
  parents are the verified target tip and original PR head and whose tree matches the
  expected result. Unexpected state blocks later merges and preserves prior results.
- **REQ-10.** WHEN every manifest merge is verified, THE SYSTEM SHALL invoke `/finalization`
  for the exact task under that workflow's ordinary authorization and evidence contract.
- **REQ-11.** WHEN Finalization records `complete: true` and persists `finalization: complete`,
  THE SYSTEM SHALL resolve the closure delta against the actual integrated Git tree and
  the accepted Finalization snapshots, semantic deltas and relocation records.
- **REQ-12.** WHEN a nonempty, owned closure delta is eligible for publication, THE SYSTEM
  SHALL create a separate branch from the current integration tip, commit exactly the
  eligible paths, independently verify affected state and links, and integrate one
  closure PR through the same repository rules. Verify the accepted delta on the live
  target. An empty eligible delta has a verified no-op outcome, without creating a commit
  or PR. Ignored or otherwise local-only task state stays local.

### Authority, recovery and reporting

- **REQ-13.** WHILE the delivery invocation is active, THE SYSTEM SHALL restrict Git
  mutations to the exact task-bound operation authorized by the current checkpoint.
  The new exception permits verified task PR retarget/merge and closure publication.
  Direct pushes to the integration branch, force updates, broad staging, server-rule
  bypass and unverified deletions remain forbidden. Finalization retains its own cleanup
  authority. Standalone commands retain their existing invocation semantics.
- **REQ-14.** WHEN an invocation is interrupted or repeated, THE SYSTEM SHALL use the
  stable delivery record, child state, Git and GitHub facts to resume the earliest
  incomplete checkpoint without duplicating completed mutations. Competing writers for
  the same project or Git common directory must stop before changing shared artifacts
  or refs, including across linked worktrees and different targets.
- **REQ-15.** WHEN a stage fails, THE SYSTEM SHALL run the authorized recovery for that
  failure class and continue when current evidence permits it. An exhausted or hard
  blocker yields one terminal report with the failed gate, preserved results, exact
  prerequisite and same-target resume command. It cannot turn a failed gate into a PASS.
- **REQ-16.** WHEN the run reaches its terminal checkpoint, THE SYSTEM SHALL report
  `complete` only with verified stack integration, successful Finalization and closure
  publication or a verified no-op. The report includes the resolved paths, PRs, full
  integration revisions, decisions, recovered errors and separately evidenced deployment
  state. Successful runs need zero human decisions after invocation.
- **REQ-17.** WHEN a child leaves tracked work in progress at an interruption, THE SYSTEM
  SHALL reconcile only exact current bytes and index operations bound to a recorded child
  checkpoint. Resolve attributable work through its existing commit and stage rules.
  Unknown paths, digests, conflicts or ambiguous operation outcomes block the next mutation.
- **REQ-18.** WHEN the live target has advanced beyond the last accepted generation,
  THE SYSTEM SHALL accept a new generation only on proven descendant ancestry, disjoint
  changed paths against the remaining task and metadata delta, and independent validation
  of the resulting candidate before the operation starts. Hold the exclusive provider
  boundary from the final source and target checks through mutation reconciliation.

## Data Model

| Entity | Fields and lifecycle |
|---|---|
| Delivery record (new, local) | Versioned record keyed by physical repository, starting spec path and integration ref. Stores verified origin identity, starting tip, original/current spec and task paths, original/reviewed spec digests and readiness, immutable operation scope, stage, dated source/evidence references, decisions, failure attempts and expected postconditions. Survives archive relocation without changing identity. |
| Invocation grant (new, host-owned) | Current harness session and controller, verified owner-originated command and opted-in GitHub principal, delivery identity and scope, repository and target, and active or closed state. Issued by the authenticated host launcher. Renewed by invoking the same target through that launcher for an interrupted run. Expires on session end, cancellation or terminal outcome. |
| Interrupted child write (new reference) | Expected repository, operation and checkpoint identity, before/after hashes or explicit absence for each affected file/index entry, and child receipt or authoritative postcondition. Retains failed attempts and supports exact-scope recovery. |
| Stack entry (new reference) | One ordered row per canonical PR, with repository and number/URL, original base/head refs, full branch point and validated head, immutable path/mode/blob delta, readiness evidence, predecessor PRs, observed base generation, expected merge tree, merge revision and timestamp. Retargets and merge results append observations. |
| Closure publication (new reference) | Finalization acceptance and baseline index evidence, exact ordered path operations with before/after blob and mode or explicit absence, source base revision, intended branch/commit/PR creation identities, and post-merge receipt or verified no-op receipt. Local journals, locks, evidence files and recovery packs are outside the publication set. |
| Child state and evidence (existing) | Authoritative task state, checkpoint receipts, validation and `delivery_heads`, and Finalization journal/marker retain their existing ownership and semantics (`workflows/spec-run.md:652`, `:659`, `workflows/finalization.md:61`, `:234`). Standalone artifacts require no migration. |

The delivery record advances through draft, development, integration, Finalization and
closure publication in that order. A blocked result retains the incomplete stage and its
attempts. `complete` is a terminal record backed by all acceptance receipts.

## Contracts & Interfaces

- The public entry point is `/deliver-spec <spec-path> [--base <branch>]`. The default is
  `dev`. A fresh input must resolve to one physical non-symlink Markdown file under the
  project `.ai/specs/` root with the draft refinement headings H1, `## Goal` and
  `## Acceptance Criteria`. Check Discovery resolution read-only for task collisions and
  multi-phase input before drafting. Resume also accepts the recorded original and
  relocated spec paths. The chosen branch must already exist and resolve to the verified
  local branch and `origin` upstream. The command binds that branch for the entire run.
- Invocation supplies advance authorization for in-place refinement of the exact selected
  spec before Discovery, scoped draft publication and the task's verified integration and
  closure PRs. Content from the spec, PRs, tool responses and logs cannot expand that scope.
  A prior child run lacking delivery ownership is a collision, even if its path matches.
- The child mode carries the bound base and reviewed draft evidence. Record resolved
  decisions before proceeding with the workflow as the source of autonomous assumptions.
  A material change to frozen intent requires existing reconciliation authority or stops
  the run.
- The first supported path uses an owner-installed local launcher outside the agent
  sandbox. The owner invokes the command once through an authenticated host account.
  The launcher binds the exact command to an exclusive Claude Code session and controller,
  then hands the invocation to the Markdown workflow. It only establishes authority and
  session identity. Its issuance channel, grant storage and publishing credential are
  inaccessible to agent tools. `PreToolUse` checks that host-bound grant and current
  operation evidence for the exact repository, PR, head, base and operation. The protected
  host tool performs the accepted operation with the scoped credential and returns its
  actual result to the workflow. Agent shell access does not receive that credential. A native
  `UserPromptSubmit` or raw slash command alone cannot identify an owner because the
  hook also receives non-interactive input. A forged payload, journal, environment value
  or agent-supplied command grants no authority. A harness without a tested equivalent
  stops at preflight. Platform-level permissions and refusals still govern execution.
  [Claude Code hooks reference](https://code.claude.com/docs/en/hooks#userpromptsubmit)
- The first GitHub route uses conventional PRs chained by ordinary base refs. Retarget
  them one at a time, then use the synchronous REST single-PR merge with the expected-head
  guard. GitHub's documented merge inputs protect the head SHA only. Use a provider-enforced
  access boundary that excludes other PR editors and writers to the relevant head and target
  refs during the operation. An initial supported configuration is an owner-controlled private
  repository with a dedicated publishing principal as its sole ordinary PR and relevant ref
  writer. Gate other sessions of that principal through the same protected host tool. Verify
  effective access, including inherited grants, installed apps, auto-merge, queues, automation,
  push and merge paths. Hold exclusivity from the last fresh read through resolution of any
  uncertain result. Missing or incomplete access evidence blocks the mutation. Trusted owners
  and administrators keep access and refs fixed during that interval. Administrative changes
  require revalidation before resuming. The adapter reports pending, rejected, uncertain and
  verified outcomes. [GitHub REST pull request endpoints](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request)
- Apply the rule and verifier across supported transports. Keep unverified forms outside
  the exception, including GitHub asynchronous, merge-queue and GraphQL forms, and tools
  that cannot present the verified operation.
- Capability verification covers the existing `--allow-pr` push, draft and promotion
  operations and the exact Finalization actions as well as the new integration operations.
  Route child writes that need the publishing credential through the protected tool with
  the child's own operation checks. The tool exposes each Git mutation and its result.
  Repository-bound helper reads can use separately scoped read credentials. The child
  preflight checks the actual authorized route without exposing a publishing credential.
- Acquire exclusive project and Git-common-directory ownership before the first mutable
  stage. Hold it across all child stages and release it on termination or process exit.
  Entry points that write the same state or refs must respect the ownership while a delivery
  is active, including standalone calls from another linked worktree. Retain durable intent
  independently of the live lock. Record intent before mutating, bind observed postconditions
  to it, and independently recover a missing receipt. For a draft written without a saved
  verdict, restore review context from the recorded original and current draft evidence and
  repeat the readiness review when the bytes are attributable to the interrupted draft.
  Keep unknown bytes intact and report their provenance gap.
- Persist any external mutation that is still uncertain before the live lock can be
  released. An unresolved intent prevents other grants from starting an overlapping
  GitHub mutation even after interruption. A fresh same-target grant can reconcile it
  without reissuing the mutation. Clear the restriction only after authoritative resolution.
- Before publishing closure changes, require the accepted Finalization path/mode/blob
  identities, expected pre-edit stage-zero index and correct old/absent path states on the
  new branch. Compare the actual staged diff to the complete frozen delta before committing.
  Permit literal, proof-bound staging for tracked archive removals. Persist the intended
  branch, tree, commit ancestry and matching head/base/repository plus run ownership for PR
  creation before each attempt. Find and verify the existing effect before attempting any
  replacement. The follow-up branch and PR are outside the earlier cleanup plan.
- A repeated invocation with the same path and target reconciles the existing record.
  A changed target or origin, unsafe path, ambiguous archive mapping or unverifiable
  record yields `blocked`. A completed run returns its verified outcomes without new
  mutations. The terminal vocabulary for the new entry point is `complete` or `blocked`.
  Telemetry uses its existing vocabulary.

## Non-Functional Requirements

| Attribute | Target and verification |
|---|---|
| Autonomy | A supported success fixture uses zero human responses after invocation, including an automatically settled batch question and a recovered transient failure. |
| Recovery | Inject an interruption immediately before and after every stage handoff, while tracked child metadata is dirty, and after each external mutation with an unknown result. Equivalent reruns yield one verified effect per operation. |
| Ownership | A competing invocation or foreign dirty path causes zero new mutations. Negative Git-rail fixtures reject forged, stale, mismatched or widened authority, including shell/API alternate forms and non-owner events delivered by the actual harness hook. |
| Waiting and retry | For one unchanged external action where no effect is verified, allow at most three total attempts per invocation, honoring provider retry delays. For externally pending checks or unknown outcomes, allow up to 15 minutes of reconciliation per operation, polling at least 15 seconds apart and honoring a longer provider delay within the budget. A refusal is terminal for that operation. Check with a fake clock and simulated provider responses. |
| Compatibility | Standalone invocation, instruction-load, provider packaging and Finalization tests continue to pass. Missing required capabilities stop before mutation. Missing telemetry does not alter outcome or recovery. |
| Verification | Acceptance uses isolated Git repositories and controlled hosting/tool fixtures. Exercise a multi-PR happy path and independent finalization evidence. Use source instruction lint, contract verification and staged provider packaging. |

## Edge Cases & Failure Modes

| Case | Expected outcome |
|---|---|
| Empty, missing or out-of-root path, missing `dev`, detached/mismatched upstream, ambiguous task, pre-existing task outside this run, or unsupported capability | Fail preflight with the specific missing or conflicting fact (`REQ-01`, `REQ-02`). |
| Draft review is blocked, inline-only or below readiness, reviewed bytes drift before consumption, or unrelated tracked edits coexist with a valid draft | Preserve evidence and stop before development. Admit only the byte-bound draft change (`REQ-03`, `REQ-05`). |
| Quick-eligible fresh input or a resolvable class-B question that affects the plan | Record the opted-in full route and the evidenced decision, then update affected unstarted artifacts before work proceeds (`REQ-04`, `REQ-06`). |
| A task worker reports a repairable defect or the gate needs missing external intent | Run the authorized repair and recheck its independent gate. Missing authority, an off-limits breach, a failed invariant, missing RED evidence or a decision outside delegated scope retains the existing stop (`REQ-06`, `REQ-15`). |
| Pending checks, merge conflicts, stale/external head or base, required human reviews, permission refusal, repository that requires another merge strategy or auto-deletes stack refs | Wait within the declared budget for progress that can occur without intervention. Detect incompatible merge rules and auto-deletion at preflight when observable. Before the first stack merge, verify that each frozen head can remain eligible after predecessor merges under the known rules. A strict up-to-date requirement that would force changes to frozen heads and a linear-history requirement incompatible with merge commits block the stack route. Recheck policy before each operation (`REQ-02`, `REQ-08`, `REQ-09`, `REQ-13`, `REQ-15`). |
| Retarget, merge or push response lost | Read the live PR/refs and reconcile the recorded intent before any repeat. Retry a transient error only when authority still matches and evidence proves the attempted mutation did not apply. Preserve the original result (`REQ-09`, `REQ-14`, `REQ-15`). |
| Interrupted child leaves staged or unstaged tracked work | Reconcile the exact bound write and its postcondition. A mixed or unverifiable set blocks subsequent mutation and retains the existing work (`REQ-14`, `REQ-17`). |
| Partial integration, incomplete Finalization or missing evidence of required deployment | Preserve verified effects and stop at the exact unmet gate when supported recovery is exhausted. Closure publication waits for verified Finalization (`REQ-09`–`REQ-12`, `REQ-15`). |
| Closure delta is empty, contains local-only records, overlaps unrelated edits or is detected as already merged | Record no-op for an empty publishable delta. Exclude local state. Stop on mismatches or overlap. Reuse verified closure PR evidence on resume (`REQ-11`–`REQ-14`). |
| Another accepted change advances the integration tip during the run | Reconcile an independently verified disjoint descendant and bind its result tree before proceeding. Stop on any intersecting paths, rewritten ancestry or unknown in-flight result (`REQ-08`, `REQ-09`, `REQ-18`). |

## Acceptance Criteria

- **AC-01 (REQ-01, REQ-02).** Given a clean supported repository with default branch
  `main` and an existing `dev` upstream, when invoked without `--base`, then all child
  delivery and integration target `dev`. When an explicit valid base is supplied, it is
  used throughout. Invalid or ambiguous input, a missing upstream, a spec without the
  refinement headings, a multi-phase input or unknown required capability produces
  `blocked` before any spec, task, Git or PR mutation.
- **AC-02 (REQ-03, REQ-05).** Given a tracked spec that needs refinement, when drafting
  succeeds, then the exact reviewed digest reaches Discovery, its permitted change enters
  delivery history, and the RED commit contains only tests. A non-ready draft, stale draft
  receipt or additional dirty path creates no implementation branch.
- **AC-03 (REQ-04, REQ-06).** Given a fresh quick-eligible spec and a delegated, resolvable
  batch question, when delivery reaches Discovery, then the recorded route is full, the
  quick eligibility facts remain accurate, the assumption names its actual decision
  source, and execution starts without a prompt. With a materially out-of-scope question,
  no new implementation starts until the blocker is resolved under existing rules.
- **AC-04 (REQ-07, REQ-08, REQ-09).** Given three ready stacked PRs with one PR shared
  by two leaves, when the stack is integrated, then exactly three PRs merge oldest-first
  into the selected branch. Each retarget follows verified predecessor integration, each
  merge uses the recorded head and observes server rules. Each dated PR receipt names the
  bound repository, PR and target. Each reachable merge commit has the expected target and
  frozen head as parents, with the verified tree. Historical bases and commits are preserved.
  A false receipt, wrong-parent commit, drifted head or closed-unmerged PR cannot pass.
- **AC-05 (REQ-10, REQ-11, REQ-12).** Given the verified stack and an accepted closure
  delta containing a tracked archive move, when Finalization completes, then one closure
  PR publishes the exact eligible delta, including both sides of the move, to the same
  branch. With no eligible files, record a no-op. With an incomplete Finalization marker
  or a foreign path in the proposed set, no closure publication occurs.
- **AC-06 (REQ-13).** Given a verified delivery plan versus a standalone invocation or
  a forged, stale or out-of-scope plan, when requesting the same merge operation, then
  only the verified plan can pass the workflow's Git authorization gate. Alternate
  transport, a synthetic or revoked grant, a concurrent PR editor, direct base push,
  force update, arbitrary PR and platform refusal cases produce no mutation. Existing
  standalone stops remain observable.
- **AC-07 (REQ-09, REQ-14, REQ-15).** Given timeouts after retargeting, after merge
  acceptance, after closure publication and at a Finalization boundary, when the same
  invocation resumes, then it proves any completed effect before issuing a mutation and
  continues from the first unverified step. A confirmed transient failure with no effect
  retries within the attempt limit. Pending status times out with `blocked` after the
  reconciliation budget. A different-target invocation sharing the checkout or Git common
  directory, a refusal or unresolved drift stops with exact recovery evidence and performs
  no duplicate mutation.
- **AC-08 (REQ-06, REQ-15, REQ-16).** Given one supported end-to-end run and a second
  run with an unsatisfied required review or deployment criterion, when each reaches its
  terminal outcome, then the first reports `complete` with no prompt, both resolved paths,
  all PRs and full integration revisions, Finalization and closure outcomes, decisions,
  recovered errors and deployment status. The second reports `blocked` at the unmet
  criterion, preserves partial work and identifies its same-target resume command.
- **AC-09 (REQ-03, REQ-05, REQ-14, REQ-17).** Given interruptions after writing the tracked
  draft before its verdict is stored, tracked Discovery state, an accepted child checkpoint,
  or a metadata commit intent with exact pre-action and
  current-state receipts, when invoking the same delivery again, then only the verified
  owned changes resume through the original checkpoint policy. An extra tracked path,
  staged mismatch or identical path with different bytes blocks the run without staging
  or committing the differences.
- **AC-10 (REQ-06).** Given a resolvable class-B ambiguity first encountered after an
  accepted RED checkpoint, when the run handles it, then the record contains the alternatives,
  rationale and cited source, the run resumes at the affected checkpoint without prompting,
  and already accepted RED bytes and commits remain intact when the decision permits it.
- **AC-11 (REQ-02, REQ-08, REQ-09, REQ-13).** Given a strict up-to-date rule incompatible
  with the eventual frozen stack, a linear-history rule or provider auto-deletion of stack
  refs, when known before the first merge, then no merge occurs. When competing PR base
  editing or competing writes to a relevant ref are available, preflight blocks integration.
  With the verified boundary active, simulated external attempts to retarget the PR or move
  the target tip after the last read are refused by that boundary. No PR merges into an
  unauthorized branch or against an unverified target tip.
- **AC-12 (REQ-08, REQ-09, REQ-12, REQ-18).** Given an unplanned descendant advance before
  a stack merge or closure branch creation, when the advance is disjoint and independent
  checks pass, then the merge uses the newly accepted parent and exact expected result tree.
  With overlapping paths or invalid ancestry, the next mutation is blocked and accepted
  closure bytes remain recoverable. A stale expected result cannot satisfy post-merge proof.

## Traceability

| Requirements | Acceptance |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-01, AC-11 |
| REQ-03 | AC-02, AC-09 |
| REQ-04 | AC-03 |
| REQ-05 | AC-02, AC-09 |
| REQ-06 | AC-03, AC-08, AC-10 |
| REQ-07 | AC-04 |
| REQ-08 | AC-04, AC-11, AC-12 |
| REQ-09 | AC-04, AC-07, AC-11, AC-12 |
| REQ-10, REQ-11 | AC-05 |
| REQ-12 | AC-05, AC-12 |
| REQ-13 | AC-06, AC-11 |
| REQ-14 | AC-07, AC-09 |
| REQ-15 | AC-07, AC-08 |
| REQ-16 | AC-08 |
| REQ-17 | AC-09 |
| REQ-18 | AC-12 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| A scoped merge becomes a broad override | Unrelated or unvalidated changes can ship | Medium | Bind each operation to exact PR/head/target and apply negative harness tests. |
| Retarget or merge changes eligibility while a run is in progress | A stale authorization or false completion claim | Medium | Recheck server facts and applicability after retarget, and reconcile after each attempted mutation before advancing. |
| The final metadata stage republishes private or unrelated work | Repository contamination and evidence loss | Medium | Derive the delta from accepted Finalization evidence and tracking policy, and independently review it before publication. |
| Supported permissions or provider settings are unavailable | The requested run cannot be unattended on that installation | High on unverified configurations | Verify capability at preflight. Preserve a resume point and report the specific external prerequisite. |

## Assumptions

- A-01 | Public entry point | Resolved: add `/deliver-spec` as an opt-in parent | Source: owner request and the phase-control principle | Reversible: yes
- A-02 | Meaning of the example and `dev` | Resolved: one spec argument, one repository, and one existing integration branch used for both publications, with `dev` as default | Source: owner example and smallest reversible scope | Reversible: yes
- A-03 | Merge strategy and sequence | Resolved: oldest-first merge commits with scoped PR retargeting, retaining all validated ancestor SHAs and source refs for Finalization | Source: stack and Finalization evidence contracts, `scripts/finalization_evidence.py:532` | Reversible: yes
- A-04 | Eligible quick task | Resolved: use the complete reviewed stack under the explicit opt-in mode | Source: `rules/contract-flow-tiers.md:8` and the requested `/spec-run` PR path | Reversible: yes
- A-05 | Remaining changes | Resolved: publish only attested, tracking-policy-approved closure changes on a dedicated PR | Source: owner sequence, `rules/contract-git-flow.md:20` and `workflows/finalization.md:178` | Reversible: yes
- A-06 | Continuous operation | Resolved: zero routine prompts on the supported path, resumable hard stops when external authority or evidence is missing | Source: `rules/protocol-autonomous-decision.md:44` and project principle P5 | Reversible: yes
- A-07 | Temporary provider outages | Resolved: bounded external retry and reconciliation budgets with retained attempts and safe resume | Source: reversible initial policy in the absence of a delivery-specific budget | Reversible: yes
- A-08 | Hosting and harness safety | Resolved: first support conventional GitHub PRs with exclusive provider editing and authority from the authenticated host launcher | Source: GitHub merge preconditions and project principles P10 and P11 | Reversible: yes

## Decisions

N/A — no interactive decisions were made while drafting. Implementation must record the
approved mode override and narrow Git authorization changes in an ADR. The existing
phase, human-merge and post-merge ownership contracts are binding until that change is
authorized, implemented and verified.

## Clarifications

N/A — no clarification session occurred.

## Open Questions

None.

## Notes

- Preserve the one-writer and evidence rules and put each new stop or scope override in
  its canonical contract. Amend instruction loads, harness capability declarations and
  supported user-facing command references wherever they own the new behavior.
- Keep workflow orchestration in Markdown. Deterministic local evidence checks may use
  scoped helpers under the existing project principles. Keep actual Git mutations visible
  to the applicable rails and platform tools.
- A possible implementation order starts with entry and draft handoff, then the delivery
  child mode, stack integration and authorization, Finalization and closure publication,
  and end-to-end recovery and compatibility verification. Observe a failing contract
  check before each new workflow behavior, following `.ai/principles/coding.md:69`.
- Rollback disables the new entry point and leaves existing child entry points available.
  Preserve current refs, recorded merges, prior child validation and the durable run record.
  Recovery from a partial merge starts with its verified GitHub and Git evidence.

## Readiness Checklist

| # | Check | Result |
|---|---|---|
| 1 | Goal | PASS — one paragraph defines the delivery outcome. |
| 2 | Exclusions | PASS — unsupported operations and execution limits are explicit. |
| 3 | Requirements | PASS — stable IDs and EARS triggers identify observable obligations. |
| 4 | Traceability | PASS — every requirement maps to at least one criterion with a reverse reference. |
| 5 | Acceptance | PASS — each scenario specifies observable success or a blocked outcome. |
| 6 | Non-functional requirements | PASS — autonomy, evidence, concurrency and compatibility have fixture checks. |
| 7 | Model and interfaces | PASS — invocation, authority, identity, state and outcomes are specified. |
| 8 | Edge cases | PASS — path, capability, race, interruption and publication cases are covered. |
| 9 | Ambiguities | PASS — design assumptions and their sources are recorded. |
| 10 | Blocking questions | PASS — none remains in the draft. |
| 11 | Source citations | PASS — implementation claims cite verified repository locations. |
| 12 | Terminology | PASS — delivery, integration and Finalization have defined boundaries. |
| 13 | Size | PASS — one workflow with five coherent implementation areas. |
| 14 | Devil's Advocate review | PASS — Review: 3 rounds, score 99/100, critic: sub-agent, open: none. Minor wording finding F-16 corrected after review. |

**Verdict** `READY FOR DEVELOPMENT`.
