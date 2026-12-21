---
status: done
completed_task: 024-composite-branch-model
completed_at: 2026-12-21
---

# 024. One branch per composite subtask, with sequential children on temporary branches

## Source

- Owner request of 2026-11-16 to separate the composite branch model into an
  independently deliverable specification. Earlier material remains in Git history.
- ADR-0009 Decision 4 records one branch and one PR per composite.
- This specification covers sequential child integration, verification, the
  composite journal, recovery and verified cleanup.

## Context & Problem

The development baseline is `b30a3e6e12100f9bcf9e13ebce1a2c1da557bd53`.
All numeric source ranges below describe the historical snapshot unless explicitly
marked current. Resolve implementation targets through C-5 and the following current map,
which supersedes earlier routing, ownership, helper availability and file locations.

- `workflows/spec-run.md:485-503,582-597,703-706,769-812` governs worker receipts,
  packet fallback and stopped reviews. `workflows/composite-validation.md:157-165,249-258`
  defines the review inputs and binding. Preserve decomposition coverage and fix ownership.
- `scripts/finalization_evidence.py:654-686` computes the subject from active children,
  base and selected paths. `scripts/testing_candidate.py:34-55` maps obligations to PRs.
- Current Git contracts split branch ownership, commits and publication across
  `rules/contract-git-branches.md:43`, `rules/contract-git-commits.md:6` and
  `rules/contract-git-publication.md:6`. Safety rails remain in the flow table.
  The current validator pins are `scripts/validate-contracts.sh:6625,6783`.

The historical snapshot is `a91f627abecc5044f4e7ad29138c807f7b0d8da7` (2026-12-02).

- `/spec-run` currently lists composites as containers and schedules their children as ordinary
  leaves (`workflows/spec-run.md:222-233`). A leaf's stack branch comes from the preceding
  reviewed leaf (`workflows/spec-run.md:282-296`, `rules/contract-git-flow.md:42-71`). With
  `--allow-pr`, each reviewed branch gets a draft PR and records its canonical GitHub URL
  (`workflows/spec-run.md:401-415`). The last child triggers `/composite-validation` on the
  current leaf branch (`workflows/spec-run.md:396-399`,
  `workflows/atomic-validation-close.md:53-68`), which derives its integration surface from
  children's `target_files:` (`workflows/composite-validation.md:53-66`). This splits a
  composite's combined review surface over multiple delivery branches and PRs.
- The leaf handoff uses one Implementer with a RED pause and a separate Validator
  (`workflows/spec-run.md:303-310`, `:329-369`, `:382-394`). The Orchestrator applies shared
  state deltas (`rules/contract-orchestration.md:98-136`). Leaf blocks carry Git fields;
  composite blocks carry `children:`, `blocker:` and `notes:` (`rules/contract-phases.md:175-203`,
  `:230-239`). The domain caps composite nesting at two levels (`.ai/principles/domain.md:45-49`).
- The shipped `DELETION_VERIFIER` for ordinary R22/R23 branch deletion grants no composite
  exception (`hooks/git_rails.py:3088-3099`, `tests/git-rails.sh:2801-2802`); the Git contract
  explicitly calls it planned (`rules/contract-git-flow.md:224-225`, `:257`) and the validator
  pins that wording (`scripts/validate-contracts.sh:5934-5935`). The separate evidence-based
  Finalization exception already has its own authority (`rules/contract-git-flow.md:206-225`).
  `/restack` collects branch-owning blocks, with replay scoped by its own journal
  (`workflows/restack.md:15-41`, `:44-113`). Codex has textual Git rails
  (`harness/codex/capabilities.md:12`).
- Step 7 runs the read-only Finalization helper's `pre-review` gate just before every PR
  promotion, using ordered branch history, canonical PR URLs and live head/ref evidence
  (`workflows/spec-run.md:454-484`). The shared delivery reader excludes composites and
  selects all leaf blocks; without a task-level base it infers the target from leaf bases
  and branches (`scripts/finalization_evidence.py:721-742`, `:867-894`). `grouped_items`
  requires an ordered ancestry chain (`:745-800`), and `pre_review` checks exact
  first-parent coverage, PR base and remote tip (`:991-1022`). Those inputs need to select
  permanent delivery branches when children are integrated and their refs disappear.
- ADR-0009 Decision 4 supplies the per-composite branch and PR decision. The canonical names
  in this specification follow the delivered naming migration documented in the
  [migration map](../../docs/audits/2026-11-25-rule-migration-map.md) and
  [completed spec 011](completed/011-model-only-harnesses-and-rule-naming.md). The delivered
  [golden suite](completed/012-golden-run-tests.md) provides the compatibility fixture and
  structural checks. [Spec 027](027-parallel-execution-program.md) owns parallel admission and
  its Git and checkout paths. This specification owns the sequential, single-repository
  composite delivery path, including when that baseline is selected.

## Goal

Give a composite in a sequential, single-repository `/spec-run` one permanent stack branch
and, when publication is authorized, one pull request. Each child passes its own atomic cycle
on a temporary run-owned branch. The Orchestrator integrates children one at a time using
`--no-ff` merges, verifies the combined tree, and deletes each temporary ref only with verified
evidence and the applicable Git rails. The composite journal supports safe resumption, and the
delivery records carry the verified composite into pre-review and post-merge Finalization.

## Scope

1. The per-composite branch model for new sequential, single-repository `/spec-run` tasks.
2. Additive state fields, a composite journal, resume reconciliation and verified local
   child-ref cleanup, with the current per-leaf behavior available for existing tasks and
   unsupported repository modes.
3. Composite integration checks, `/restack`, one-PR publication, pre-review and Finalization
   readers for the permanent delivery stack.
4. Current contract, workflow, ADR and golden-fixture updates needed to ship the model. The
   read-only helper is optional and the documented reconciliation remains available without it.

The owner schedules implementation. Specs 011 and 012 have been delivered and archived
(`.ai/specs/README.md:117-124`). Specs 014, 015 and 017 are delivered. Apply their current routes, including fallback. Spec 019 remains conditional. A-18 records the available baseline.

## Out of Scope

- Parallel admission, concurrency, alternate checkouts and parallel history or publication
  policy, owned by spec 027. Manual workflows and existing multi-repository routing keep their
  shipped behavior (`workflows/spec-run.md:39-70`).
- A separate integration branch, wave branches, or a task-level branch.
- Pushing or opening pull requests for temporary child branches.
- PR merges and base integration remain with the owner or the verified delivery parent (`rules/contract-git-flow.md:181-183`).
- The state tool of spec 009 (ADR-0021); the root may use it as its writer when available, but
  nothing here depends on it.
- Defining the capability keys or their declaration format (spec 011), the context packet
  (spec 014), checkpoint envelopes and derived proposals (spec 015), verification scope (spec 017),
  repair attempts (spec 019), independence evidence content (spec 020), telemetry attribution
  (spec 006), effort (spec 018) and golden evaluation (spec 012).
- Changing the run-log vocabulary or adding run-log fields (`rules/run-log.md`, spec 003).
- Migrating a task that already recorded per-leaf branches to the new model.
- Preserving merge commits through `/restack` (Q-02); the exact verified replay form stays.
- Any speedup, token or cost target, and any paid comparison run.
- Mass migration of existing tasks, branches or history.
- Invoking Finalization, changing its authorization or deployment evidence, or extending its
  cleanup authority to child refs (`rules/contract-git-flow.md:206-225`).

## Actors & Roles

| Actor | Allowed actions | Forbidden |
|---|---|---|
| Owner | Invokes `/spec-run` with or without `--allow-pr`; answers class-B questions; approves or rejects hook asks; merges PRs | — |
| Orchestrator (root) | Sequencing, admission, every git operation, every write under `.ai/` and to the composite journal, spawning agents, applying deltas, running the helper | Writing code or tests; resolving class-B questions; merging PRs; force or rebase outside `/restack` |
| Arbiter | Answers class-A questions with citations (unchanged, `rules/contract-orchestration.md:39-55`) | Writing anything |
| Implementer / Validator (effective limit 1) | Unchanged roles (`rules/contract-orchestration.md:57-95`), working in the root worktree on the checked-out child branch | Git operations; shared-file writes beyond the existing own-block carve-out |
| Composite validation agent | A fresh validation sub-agent that runs `/composite-validation` on the composite branch and returns deltas | Writing shared files; git operations |
| git-rails hook | Decides deletion commands through the replaced `DELETION_VERIFIER` | Writing any file |
| `scripts/composite_run.py` | Reads plan, journal and repository; prints decisions | Writing files; git write commands; spawning models |

## Terminology

| Term | Definition | Source |
|---|---|---|
| **Branch model** | Task-level `branch_model:` value: `per-leaf` (every leaf, composite children included, gets a stacked branch; the shipped behaviour) or `per-composite` (this spec). | New; REQ-16 |
| **Composite branch** | The one stacked branch of a composite subtask in a `per-composite` task, cut like any stack branch and named `<type>/<feature-slug>` from the composite's Goal. | ADR-0009 D4; REQ-06 |
| **Child** | A leaf listed in a composite block's `children:`. | `rules/contract-phases.md:230-239` |
| **Attempt** | One execution of a child on one temporary branch. Under this spec every child has exactly one attempt. Not a repair attempt of spec 019. | New |
| **Child branch** | The temporary, run-owned, never-pushed branch of one attempt: `<composite-branch>--<child-slug>` for attempt 1. `<child-slug>` follows the branch slug rules of `rules/contract-git-flow.md:60-71` (collisions between children are refined from their Goals); the `--` separator is exempt from repeat-collapsing. | Original §8.1; REQ-30 |
| **Integration** | The verified `--no-ff` merge of a child attempt's exact tip into the composite branch, accepted only after post-merge checks pass and state is recorded. Synonym "inclusion" in the original. | Original §4; REQ-03 |
| **Post-merge check** | Running, on the merged composite tree, the recorded test command of every child accepted so far plus the merged child. A child-branch result, including a spec 017 receipt, never stands for it (A-28). | REQ-03 |
| **Composite journal** | The JSON recovery record `<git-common-dir>/orchestrail-composite/<sha256(task_path)>.json` owned by the root. | REQ-13 |
| **Stage** | A journal-only lifecycle value of an attempt (DM-3). Not a task status. | Original §11 |
| **Root** | The Orchestrator of `/spec-run`. | `.ai/principles/domain.md:59` |
| **Episode key** | Spec 019's `episode_id` (019 DM-2). This spec defines no key of its own: DM-3 `repair_episode` holds that value. | REQ-54; 019 C-10 row 23, A-34 |

Rejected synonyms: "integration branch", "wave branch", "task branch" (no such branches exist);
"sub-PR" (children get no PR); "lock" for a reservation (no file lock is used); "retry" or
"attempt" for a spec 019 repair (a repair is not an attempt).

## Requirements

The requirements apply to `/spec-run` tasks using `branch_model: per-composite`.
Identifiers preserve their meanings; this specification covers sequential children.

### Shared state and accounting

- **REQ-53 Context packet.** WHERE spec 014's `packet` command is delivered, WHEN the root
  dispatches an execution or validation agent for a child, THE SYSTEM [root] SHALL build the
  agent's packet per 014 C-8 with `--work` set to the root worktree and the shipped task, leaf and description arguments,
  `--base-commit` set to the attempt's `base_commit`, and `--role implementer` for execution
  workflows or `--role validator` for validation workflows, and pass that packet as the
  agent's context in addition to the dispatch items `/spec-run` already passes; when `packet` exits non-zero (including
  014's `working-dir-mismatch`, 014 REQ-50), it dispatches without a packet as 014 REQ-40/REQ-41
  provide.
- **REQ-43 Tracked task records.** WHERE the repository tracks `.ai/` paths, THE SYSTEM [root]
  SHALL commit pending tracked `.ai/` changes as `chore: update task records`, staging explicit
  paths under `rules/contract-git-flow.md:156-165`, at exactly four points: (a) on the child branch,
  before switching the root worktree to the composite branch, after which it writes no tracked
  `.ai/` file until the merge commit exists, except a point (d) stop; (b) on the composite branch, after recording an
  accepted integration (REQ-39) and before cutting the next child branch or dispatching
  composite validation; (c) on the composite branch, after applying the deltas of composite
  validation and before REQ-08 pushes; (d) on the branch then checked out, immediately before the
  run stops with a `blocker:` (REQ-35, REQ-36, REQ-51, the `inspect-worker` action), so that a
  stopped run leaves no uncommitted tracked change for the clean-tree gate. The owner who clears
  `blocker:` commits that edit on the same branch. The SHA of a record commit is first added to the block's `pending_commits` in the journal
  (DM-3, a REQ-42 write before any further git operation) and is moved from there to the block's
  `commits:` at the next record write, also in a later run, never inside that commit; the switch that cuts the next
  stack branch makes no record commit, pending records carry over and are staged with the next
  commit as today, and the next stack branch is cut from the composite tip that includes commit
  (c), which is the tip REQ-08 pushes.
- **REQ-65 Attempt tip.** WHEN the root makes a commit on a child branch, THE SYSTEM [root]
  SHALL checkpoint its intent and confirmed outcome under C-3, advancing the attempt's `tip`
  in the next journal write (REQ-42) before its next Git mutation.

### Branches and integration

- **REQ-06 Composite branch.** WHEN the stack reaches a composite whose block has no
  `branch:` and whose `children:` list is non-empty, THE SYSTEM [root] SHALL create the
  composite branch from the reviewed tip of the previous top-level stack branch (the default
  branch for the first) and record `branch:`, `base_branch:`, `base_commit:`, `commits:`
  (empty) and `pr: none` in the composite block before any child starts.
- **REQ-44 Invalid composite membership.** IF a composite has invalid membership under C-6,
  THEN THE SYSTEM [root] SHALL stop before creating its branch. An empty `children:` list or
  a child with no plan row or leaf block returns `**stop**: "Composite <id> has no runnable
  children. Re-run /discovery-decompose."`; other violations report the composite, the child
  and the inconsistent field.
- **REQ-30 Child branch.** WHEN the root starts a child attempt, THE SYSTEM [root] SHALL create
  the attempt's child branch (Terminology) at the composite branch's current tip SHA and record
  that SHA as the attempt's `base_commit` in the journal and in the child block, using the C-2
  form for the root worktree.
- **REQ-07 Merge form.** WHEN a child attempt is ready to integrate, THE SYSTEM [root] SHALL
  merge it from the root worktree with the composite branch checked out, using exactly
  `git merge --no-ff -m "Merge branch '<child-branch>' into <composite-branch>" <child-branch>`
  as its own Bash call, subject to the preconditions and failure behavior in C-2.
- **REQ-03 Post-merge checks.** WHEN a merge commit for a child attempt is created, THE SYSTEM
  [root] SHALL run in the root worktree, on that commit's tree, the recorded `test_command`
  (DM-3) of every child already accepted in the composite and of the merged child, in
  `## Subtasks` row order and skipping `null` commands, and record the outcome against that
  exact tip and tree before recording acceptance (C-3).
- **REQ-35 Post-merge failure.** IF a post-merge check fails, THEN THE SYSTEM [root] SHALL keep
  the merge commit, set the attempt stage `check-failed` with the failing command, set the
  composite block `blocker:` to that command and child, integrate no further child of that
  composite, and stop the run.
- **REQ-45 Post-merge recovery.** WHEN a run resumes a `check-failed` attempt after the owner
  has cleared the composite blocker and C-3 has verified any repair commits, THE SYSTEM [root]
  SHALL repeat the REQ-03 checks on the reconciled composite tip with the same success and
  failure transitions. A passing result records the repaired tip and tree before REQ-39.
- **REQ-36 Merge conflict.** IF `git merge` reports a conflict, THEN THE SYSTEM [root] SHALL run
  `git merge --abort`, record the conflicting paths and stage `conflict` in the journal, keep
  the child branch, set the composite block `blocker:` to `conflict: <child id>: <first
  conflicting path>`, and stop the run (A-30).
- **REQ-64 Owner-cleared conflict.** WHEN a run resumes a child whose latest attempt is
  `conflict` and whose composite block `blocker:` the owner has set to `none`, THE SYSTEM [root]
  SHALL, if `reconcile` returns `none` for it (after any `record-tip` or
  `record-composite-tip`), switch the root worktree to the child branch (C-2), set the attempt
  back to `dispatched` and restart it at atomic validation with fresh agents on the current
  child tip, after which the attempt follows REQ-07 again; while `blocker:` is not `none` the
  attempt stays `conflict`. The owner resolves in this order: commit the cleared `blocker:` on
  the composite branch, then switch to the child branch and merge the composite tip into it,
  resolving the conflict there.
- **REQ-39 State recording.** WHEN an attempt has reached the durable `checks-passed` stage,
  THE SYSTEM [root] SHALL record
  `merge_commit: <sha>` and `merge_base: <first-parent sha>` in the child block, append
  `<sha> merge: <child domain name>` to the composite block's `commits:`, and only then set
  the journal stage `accepted`. On recovery, reconcile those writes by SHA; an identical
  record is accepted once and a conflicting record stops with `stop-mismatch`.
- **REQ-41 Test-first per child.** THE SYSTEM [root] SHALL keep, on every child branch, the
  commit sequence `contract-git-flow → ## Commits` prescribes for the child's `atomic-tests:` mode: a
  `test:` commit before the implementation commit for `red` and `pinned`, a single
  implementation commit for `n-a`, and the `pre-TDD task, TDD step skipped` note without a
  retroactive RED for a legacy in-progress block.
- **REQ-46 Test command record.** WHEN `/atomic-execution-tests` reaches `red` or `pinned` for a child, THE
  SYSTEM [`/atomic-execution-tests`] SHALL report the exact command that observed the result, and the root
  SHALL record it as the notes line `tdd: command — <command>` in the child block and as the
  attempt's `test_command` in the journal.

### Publication and cleanup

- **REQ-08 One PR per composite.** WHERE `--allow-pr` is given, WHEN a composite reaches
  `reviewed`, THE SYSTEM [root]   SHALL publish one draft PR from the composite branch with the previous top-level stack branch
  as its base (the repository's configured base for the first) and store its canonical URL
  per C-6. Reuse that PR on resume. Child blocks keep `pr: none` and child branches stay local.
- **REQ-33 PR body.** WHEN the root builds a composite PR body, THE SYSTEM [root] SHALL include
  the composite's Goal and integration Acceptance Criteria, one stack-position line naming
  predecessors by branch, and one section per accepted child with its domain name, Goal,
  Acceptance Criteria, test level and `test:` commit SHA (or the `n-a` justification), with no
  pipeline identifier (`rules/contract-git-flow.md:129-154`).
- **REQ-31 Cleanup.** WHEN an attempt's stage is `accepted` and its `cleanup.failure` is null,
  THE SYSTEM [root] SHALL first confirm the C-4 checks for the child branch from the
  journal and read-only git, then run `git update-ref -d refs/heads/<child-branch> <attempt tip>`
  as its own Bash call, set stage `cleaned` when the ref no longer exists afterwards (an
  owner-approved hook ask included), and otherwise — a failed confirmation, an owner-rejected
  ask, a deny or a git error — keep the branch, record the reason in `cleanup.failure`, never
  retry or rephrase it in this or a later run, and continue. Apply the owner authorization
  rule in C-4 when the harness cannot enforce the exception.
- **REQ-32 Deletion verifier.** WHEN the git-rails hook evaluates an R22 or R23 deletion, THE
  SYSTEM [hook] SHALL grant the exception only for `git update-ref -d refs/heads/<b> <sha>`
  whose ref, expected SHA and repository pass every check of `## Contracts & Interfaces →
  ### C-4`, and otherwise keep the shipped `ask` decision.
- **REQ-47 Journal retention.** WHEN the task's Execution phase is complete and every attempt
  is `cleaned`, THE SYSTEM [root] SHALL first make a record write that empties
  every `pending_commits` list into `commits:`, then delete the task's composite journal
  after the Step 8 report; otherwise it keeps it.

### Composite validation

- **REQ-12 Single composite validation.** WHEN every child of a composite has its latest
  attempt `accepted` or `cleaned` and plan status `reviewed`, THE SYSTEM [root] SHALL check out
  the composite branch in the root worktree and dispatch one fresh validation agent to run
  `/composite-validation` once for that composite tip, whose integration surface includes active child targets, machine-selected paths and the following diff, excluding only verified task metadata, never a whole directory:
  `git diff --name-only <composite base_commit>..<composite tip> -- .` (a full
  review; spec 017 scope `full-integration`, A-28). Record the result and the exact reviewed
  tip. On resume reuse a completed verdict for that tip and its task-record-only successors.
  Apply C-6.6 before retrying any lost response. If there is no
  approved fix sibling and the composite needs work, preserve the verdict and stop before
  any successor starts or the composite is published.
- **REQ-40 Close signal.** WHILE a task is `per-composite`, WHEN `/atomic-validation-close` finds every
  sibling child complete, THE SYSTEM [`/atomic-validation-close`] SHALL return the signal
  `composite-ready: <composite id>` to its caller instead of invoking
  `/composite-validation`.
- **REQ-67 Fix sibling.** WHEN composite validation returns NEEDS WORK and a fix sibling is
  approved under the existing protocol (`workflows/composite-validation.md:74-145`), THE
  SYSTEM [root] SHALL run the fix sibling as the next child under REQ-51 (its branch from the
  current composite tip, the normal cycle and merge) and then run REQ-12 again on the new
  composite tip.

### Planning

- **REQ-51 Sequential children.** THE SYSTEM [root] SHALL run a composite's children one at a
  time in the topological order defined by C-6.1. IF a child's atomic validation returns NEEDS
  WORK, its `/atomic-execution-tests` reports `atomic-tests: failed`, or the child is blocked, THEN stop
  the run as today (`workflows/spec-run.md:392-394`), setting the attempt `failed` (`needs-work` or `tests-failed`) or `blocked` (`blocker`)
  and writing `blocker: <blocked_reason>: <one-line detail>` in the child block.
- **REQ-54 Repair policy.** WHERE spec 019's repair policy is delivered and active for that
  invocation under its own admission contract, IF a child's atomic validation returns NEEDS WORK, THEN THE SYSTEM [root]
  SHALL run 019's repair loop (019 C-5) for that child instead of the REQ-51 stop: the attempt
  stays `dispatched` and records 019's episode in `repair_episode`; a child whose attempt is
  `merged`, `accepted` or `cleaned` is never repaired (integration failures follow REQ-35/REQ-45
  and the composite-validation fix siblings of E-31,
  `workflows/composite-validation.md:74-145`); merged siblings are not touched; an
  accepted repair sets the attempt `validated` and then follows REQ-07 and REQ-36 unchanged; and
  a repair loop that ends without acceptance applies the REQ-51 stop. Without the active policy, REQ-51 applies exactly as
  written.
- **REQ-50 Owner-cleared resume.** WHEN a run resumes a child whose latest attempt is `failed`
  or `blocked` and whose block `blocker:` the owner has set to `none`, THE SYSTEM [root] SHALL,
  if `reconcile` returns `none` for it (after any `record-tip` or `record-composite-tip`), switch
  the root worktree to the child branch (C-2), set the attempt back to `dispatched` and restart it with
  fresh agents in the root worktree at the stage the DM-3 resume table gives for its
  `blocked_reason`; while `blocker:` is not `none` the attempt stays as
  it is.

### Recovery and compatibility

- **REQ-13 Journal and reconciliation.** WHEN `/spec-run` resumes a `per-composite` task, THE
  SYSTEM [root] SHALL validate the composite journal and reconcile every attempt against the
  repository with the C-3 `reconcile` table (running the helper when it is available, otherwise
  applying the same table itself) before any new Git mutation, and SHALL then take, for each
  attempt, exactly the root action C-3 → Root actions gives for the resulting action.
- **REQ-66 Missing journal.** IF `/spec-run` resumes a `per-composite` task whose journal is
  absent, THEN THE SYSTEM [root] SHALL stop with `**stop**: "Composite journal missing for
  <task>; inspect the composite branches before resuming."` when any composite block records
  `branch:` and the Execution phase is not complete, and SHALL otherwise continue without a
  journal (no composite started yet, or REQ-47 deleted it after Execution), deleting no branch.
- **REQ-42 Atomic journal write.** WHEN the root changes the journal, THE SYSTEM [root] SHALL
  write the complete new document to `<journal>.tmp` in the same directory and rename it over
  the journal, writing the stage that precedes a git operation before running that operation.
- **REQ-16 Branch model selection.** WHEN the sequential `/spec-run` reaches Step 3 with no
  `branch_model:`, THE SYSTEM [root] SHALL select `per-composite` for a fresh single-repository
  task with a valid projected stack, and `per-leaf` for a task with recorded branches, a
  multi-repository task or a fresh task with a valid leaf order but a cycle in the projected
  stack. A recorded selection is immutable. C-1 and C-6.1 define invalid input and the fallback.
- **REQ-34 Restack.** WHEN `/restack` runs on a `per-composite` task, THE SYSTEM [`/restack`]
  SHALL treat only composite blocks and top-level leaf blocks with `branch:` as stack branches,
  skip child blocks, record a replayed composite branch's new own-range commits in its
  `commits:` as for any branch, append to every child block of that composite the note
  `restack <date>: merge history linearized; child commit and merge hashes superseded`, and
  report that the composite's merge commits were linearized. C-6 defines when replay can
  proceed and how delivery readers distinguish historical child evidence from active history.
- **REQ-37 Promotion.** WHEN a leaf with a recorded `branch:` is promoted to a composite by the
  approved Composite Promotion Protocol in a `per-composite` task, THE SYSTEM [root] SHALL keep
  that branch, its `base_branch:`, `base_commit:` and `commits:` as the composite block's git
  fields, write (creating the journal when absent) a composite object with those `branch`,
  `base_branch` and `base_commit` values and `tip` = the branch's current tip before the first
  child starts, and start its children from that tip.

- **REQ-68 Delivery evidence routing.** WHEN `/spec-run` promotes a PR or the Finalization
  helper reads delivery evidence for a sequential `per-composite` task, THE SYSTEM SHALL use
  the permanent delivery stack and verify its evidence according to C-6.

## Data Model

### DM-1 Task `state.md` top-of-file field (new)

`branch_model: per-leaf | per-composite`, placed after `flow:`. Written once by `/spec-run`
Step 3 (REQ-16). Readers treat an absent field on an existing branched task as `per-leaf`.
An absent field on a new single-repository task is unselected until Step 3. Manual runs keep
using the existing contract without this field. Canonical definition goes in
`rules/contract-phases.md → ## Canonical Status Formats`.

### DM-2 Progress block fields (existing blocks, additive fields)

| Block | Field | Type | Writer | Rule |
|---|---|---|---|---|
| Composite | `branch:` | branch name | root (REQ-06, REQ-37) | Written once; only `/restack` rewrites |
| Composite | `base_branch:` | branch name | root | Previous top-level stack branch or default branch |
| Composite | `base_commit:` | 40/64-hex SHA | root | Captured at branch creation. Only verified `/restack` records a new captured replay base; no reader guesses it from current refs. |
| Composite | `commits:` | Ordered unique full SHAs with the existing optional summaries, comma-separated. Use `<sha> merge: <child domain name>` for integration merges; the actual subject remains REQ-07's message. | root (REQ-39, REQ-43, REQ-68) | All commits in the permanent branch's own first-parent range, including inherited promotion records, accepted merge commits, owner fixes on that line, and metadata commits, subject to C-6's existing final metadata head mechanism. Child-side commits are stored in their child blocks. |
| Composite | `pr:` | Canonical GitHub pull request URL or `none` | root (REQ-08, REQ-68) | A new PR's URL is obtained with `gh pr view --json url`; draft/ready is report status (`workflows/spec-run.md:401-407`). |
| Composite | `validated_tip:` | Full SHA or `none` | root (REQ-12) | Tip used for the recorded integration verdict. Restack preserves it as historical evidence. |
| Composite | `restack_delivery:` | `<old-tip-sha> <new-base-sha> <new-tip-sha>` or `none` | `/restack` (REQ-34) | Captured from the verified recovery journal before clearing it, after successful replay. Records the latest linearized generation. |
| Child | `branch:` | child branch of the attempt | root (REQ-30) | Written when the attempt starts |
| Child | `base_branch:` | composite branch | root | — |
| Child | `base_commit:` | SHA | root | The latest attempt's base |
| Child | `commits:` | existing format | root | Commits of the attempt: the `test:` and implementation SHAs are appended on the child branch as `/spec-run` Step 4.2 does today (`workflows/spec-run.md:338-365`) and are committed by the point (a) record commit; the point (a) record commit's own SHA is appended after the merge commit exists (E-43); the last listed commit is the attempt `tip`, which spec 012 SA-10 compares with the merge's second parent |
| Child | `merge_commit:` | SHA or `none` | root (REQ-39) | `none` until accepted. The original SHA remains historical after a verified restack linearizes the parent. |
| Child | `merge_base:` | SHA or `none` | root (REQ-39) | First parent from `merge.expected_target`; stored with `merge_commit:` to verify recovery after journal removal. Kept as historical after restack. |
| Child | restack note in `notes:` | Existing free text with the exact date-stamped REQ-34 line | root (REQ-34) | Records when the child's old commit and merge hashes became historical. |
| Child | `pr:` | always `none` | root | — |
| Child | `notes:` line `tdd: command — <command>` | text | root (REQ-46) | Protected `tdd:` line; absent for `n-a` and legacy |

All new fields are protected like the existing git fields (`rules/contract-state-files.md:285-287, :346-363`)
and listed in `rules/contract-state-files.md → ## Protected Sections Contract`. Status
vocabularies are unchanged; `rollup` and `integration-validation` keep their meaning.

### DM-3 Composite journal (new)

Lifecycle: the root creates the journal (REQ-42 write) immediately before running the first
REQ-06 command of the task, or at the REQ-37 promotion write, and deletes it per REQ-47. An absent journal file means "no
composite started": `reconcile` treats it as empty, `validate` reports `journal-missing`, and
REQ-66 decides a resume.

Path `<git-common-dir>/orchestrail-composite/<sha256 hex of UTF-8 canonical task_path>.json`;
regular file ≤ 1 MiB, strict UTF-8 JSON without duplicate keys or NaN/Infinity. Every SHA is a
full lowercase 40- or 64-hex object name; every timestamp is `YYYY-MM-DDTHH:MM:SSZ` copied from
`date -u +%Y-%m-%dT%H:%M:%SZ` output or `null`.

```json
{
  "schema_version": 1,
  "repository_common_dir": "/abs/canonical/.git",
  "task_path": "/abs/canonical/.ai/tasks/todo/task-NN-slug",
  "branch_model": "per-composite",
  "commit_intent": null,
  "composites": [
    {
      "id": "T-03",
      "branch": "feat/oauth-login",
      "base_branch": "feat/oauth-token-service",
      "base_commit": "<sha>",
      "tip": "<sha>",
      "pending_commits": [],
      "children": [
        {
          "id": "T-03a",
          "attempts": [
            {
              "attempt": 1,
              "branch": "feat/oauth-login--token-route",
              "base_commit": "<sha>",
              "tip": "<sha>",
              "stage": "dispatched",
              "test_mode": "pending",
              "test_command": null,
              "pending_commits": [],
              "untracked_at_dispatch": [],
              "dispatched_at": "2026-11-20T10:00:00Z",
              "ended_at": null,
              "merge": null,
              "cleanup": null,
              "blocked_reason": null,
              "stop_detail": null,
              "blocker_recorded": false
            }
          ]
        }
      ]
    }
  ]
}
```

| Object | Field | Type | Required | Writer | Value under this spec |
|---|---|---|---|---|---|
| journal | `schema_version` | integer `1` | yes | root | `1` |
| journal | `repository_common_dir`, `task_path` | absolute canonical path | yes | root | — |
| journal | `branch_model` | `per-composite` | yes | root | — |
| journal | `commit_intent` | object or null | yes | root (REQ-42, REQ-43, REQ-65) | One in-flight commit on a composite or child branch. Fields `kind` (`test`, `implementation`, `record`), `branch` (short Git branch), `parent` (full SHA), `subject` (nonempty text), `paths` (ordered unique relative tracked paths staged for this commit), `diff_sha256` (64 lowercase hex). C-3 defines how to verify the intent. |
| journal | `composites` | list | yes | root | One object per started composite |
| composite | `id`, `branch`, `base_branch`, `base_commit`, `tip` | text / SHA | yes | root (REQ-06, REQ-39, REQ-43) | `tip` = the composite branch SHA after the root's last commit or merge on it |
| composite | `children` | list | yes | root | — |
| composite | `pending_commits` | list of `<sha> <subject>` | yes | root (REQ-43, `record-composite-tip`) | Commits on the composite branch not yet copied to the composite block's `commits:`; written before `tip` moves past them and emptied by the next record write |
| child | `id`, `attempts` | text / list | yes | root | Exactly one attempt |
| attempt | `attempt` | integer ≥ 1 | yes | root | `1` |
| attempt | `branch`, `base_commit` | text / SHA | yes | root (REQ-30) | — |
| attempt | `tip` | SHA | yes | root (REQ-30, REQ-65) | `base_commit` until the first commit |
| attempt | `pending_commits` | list of `<sha> <subject>` | yes | root (REQ-43, `record-tip`) | Commits on the child branch not yet copied to the child block's `commits:`; same rule as the composite field |
| attempt | `stage` | stage vocabulary | yes | root (REQ-42) | — |
| attempt | `test_mode` | `pending \| red \| pinned \| n-a \| legacy` | yes | root | `pending` until the test gate reports a mode. `validated` and later stages require a decided mode. |
| attempt | `test_command` | text or null | yes | root (REQ-46) | `null` before an observed result, and for `n-a` and `legacy`. For `red` or `pinned`, `validated` and later stages require a non-empty command. |
| attempt | `untracked_at_dispatch` | sorted list of repository paths | yes | root | `[]` while `branched`; the untracked, non-ignored paths outside `.ai/` when the attempt was dispatched, replaced at each REQ-50 or REQ-64 restart (`git status --porcelain=v1 -z --untracked-files=all`); preflight permits untracked files (`rules/contract-git-flow.md:17-31`) |
| attempt | `dispatched_at`, `ended_at` | timestamp or null | yes | root | `ended_at` set when the attempt first reaches `accepted`, `failed`, `blocked`, `check-failed` or `conflict`, cleared on REQ-50/REQ-64 restart |
| attempt | `merge` | object or null | yes | root (REQ-07, REQ-35, REQ-36, REQ-39, REQ-45) | `{"expected_target": <composite tip before merge>, "commit": <sha\|null>, "tree": <sha\|null>, "conflict_paths": [...], "checks": "pass\|fail\|null", "checked_tip": <sha\|null>, "checked_tree": <sha\|null>, "failed_command": <text\|null>, "check_failures": <int>}`; `tree` is the original merge tree; `checked_tip` and `checked_tree` name the exact tree observed on the most recent checks. `check_failures` counts failed runs. |
| attempt | `cleanup` | object or null | yes | root (REQ-31) | `{"worktree_removed": false, "branch_deleted": bool, "failure": <text\|null>}` |
| attempt | `blocked_reason` | null or reason | yes | root | `needs-work`, `tests-failed`, `blocker` or `uncommitted-work` |
| attempt | `stop_detail` | nonempty text or null | yes | root | The full expected blocker value in stages `failed`, `blocked`, `conflict` or `check-failed`; null otherwise. |
| attempt | `blocker_recorded` | boolean | yes | root | `true` after the root writes the matching blocker and completes any point (d) record commit. A new failure or owner-cleared restart resets it before further action. |
| attempt | `repair_episode` | null or spec 019 `episode_id` | no | root (REQ-54) | Written only while 019's repair policy is active; absence reads as null |

`validate` rejects a missing required field, a wrong type, an unknown `stage` or
`blocked_reason` value, or a field not named by this table. It also rejects repeated composite
IDs or branch names, repeated child IDs, attempts other than 1, and a branch name that fails
the child naming contract. A `merge-intent` has `merge.expected_target`; a `merged`,
`checks-passed`, `check-failed`, `accepted` or `cleaned` attempt also has `merge.commit` and
`merge.tree`. A `checks-passed`, `accepted` or `cleaned` attempt has `checks: pass` and both
checked SHAs. `check-failed` has `checks: fail`, both checked SHAs and its failed command.
A `cleaned` attempt has `branch_deleted: true` and no cleanup failure.

**Stages (journal vocabulary, one anchored line in the workflow):** `branched` | `dispatched` |
`validated` | `merge-intent` | `merged` | `checks-passed` | `accepted` | `cleaned` | `check-failed` | `conflict` |
`failed` | `blocked`.

| From | To | Trigger |
|---|---|---|
| — | `branched` | REQ-30 branch intent; written before the git command per REQ-42 |
| `branched` | `dispatched` | First agent spawned |
| `dispatched` | `validated` | Atomic validation `complete` applied to state |
| `dispatched` | `failed` | NEEDS WORK (`needs-work`) or `atomic-tests: failed` (`tests-failed`) |
| `dispatched` | `blocked` | Worker blocker (`blocker`) or the `inspect-worker` root action (`uncommitted-work`) |
| `failed` / `blocked` | `dispatched` | REQ-50 owner-cleared resume |
| `validated` | `merge-intent` | `merge.expected_target` recorded before `git merge` |
| `validated` / `merge-intent` | `blocked` | Precondition or Git failure under C-2 with no uncompleted Git operation; `blocked_reason: blocker` and report the cause. |
| `merge-intent` | `merged` | Merge commit created; `merge.commit` and `merge.tree` recorded |
| `merge-intent` | `conflict` | REQ-36 after `git merge --abort` |
| `conflict` | `dispatched` | REQ-64 owner-cleared conflict |
| `merged` / `check-failed` | `checks-passed` | REQ-03 or REQ-45 pass and checked tip and tree persisted atomically |
| `checks-passed` | `accepted` | REQ-39 matching state records persisted, adding missing fields exactly once |
| `merged` | `check-failed` | REQ-35 |
| `accepted` | `cleaned` | REQ-31 deletion done |

Terminal: `cleaned`. `accepted` with a cleanup failure stays `accepted`.

Resume stage after an owner-cleared `blocker:` (REQ-50):

| `blocked_reason` | Restart at |
|---|---|
| `needs-work` | Atomic validation, fresh agents, on the current child tip (owner fixes, if any, are commits on the child branch) |
| `tests-failed` | `/atomic-execution-tests` |
| `uncommitted-work`, `blocker` | The first workflow after the last root checkpoint commit (`/atomic-execution-tests` when there is none) |

### Migration impact

No existing file is migrated. Tasks with recorded per-leaf branches stay `per-leaf` (REQ-16).
The journal lives only in the git common directory and is never committed.

## Contracts & Interfaces

### C-1 `/spec-run` invocation (changed)

The current `/spec-run` invocation and flags remain available, including `--repo` for the
shipped multi-repository mode (`workflows/spec-run.md:23-70`). This extension applies to the
sequential single-repository runner. Multi-repository tasks continue on `per-leaf`. A recorded
`per-composite` task presented in an unsupported repository mode, an unknown branch model or
invalid composite membership stops before a ref or journal write and reports the exact field
or identifier. A spec 027 mode is routed by its own admission contract when available; the
sequential runner never rewrites its model. Dry-run reports the selection and performs only
read-only preflight and inspection (`workflows/spec-run.md:110-115`). Step changes:

| Step | Change |
|---|---|
| Step 0 | Run existing read-only preflight (`workflows/spec-run.md:110-126`). Report unfinished Git operations before generic tracked changes. Verify the model and journals before any new Git mutation (REQ-13, REQ-66). A completed local replay pending verification routes to C-6.4 before attempting to reconcile historic child refs. Follow the owner path below when preflight reports interrupted tracked record edits. |
| Step 3 | Write `branch_model:` (REQ-16); the stack plan prints a composite as one stack entry with its children indented as temporary branches |
| Step 4 | Composite: REQ-44, REQ-06, then children one at a time (REQ-51) per REQ-30/REQ-07/REQ-03/REQ-39/REQ-43/REQ-31; the existing one-Implementer two-checkpoint handoff runs on the checked-out child branch and the Validator receives `git diff <attempt base_commit>..<child tip>` |
| Step 4.4 | Replaced: composite validation per REQ-12 on `composite-ready`; a fix sibling per REQ-67 |
| Step 4.5 | Draft PRs only for the permanent stack (REQ-08 and C-6) |
| Steps 6–7 | Keep the current task-level fix grouping, select owning permanent branch records and execute the existing `pre-review` gate per C-6. |
| Step 8 | Per composite: children, merge commits, child-branch disposition (deleted, or kept with reason); REQ-47 journal deletion |
| Never list | Limit branch deletion to C-4's verified temporary child form. Preserve the existing execution order and approval rules. |

This path uses one Orchestrator and one root worktree. Simultaneous orchestration of the same
task or writes to its active refs from another session are outside its operating contract.
Stop if a conflicting Git operation, moved ref, journal/record disagreement or checkout in
another worktree is detected. The cleanup compare-and-delete uses the original full SHA, so a
concurrent move cannot delete the replacement tip.

The clean-tree preflight also applies on resume. On a dirty tracked tree the root reports exact
paths, current branch and the last durable journal stage or commit intent. It performs no
recovery write or commit. To reconcile interrupted task-record writes, the owner compares the
affected tracked task files with that checkpoint and restores a clean tree by reverting the
partial record edits to that checkpoint or explicitly accepting an exact metadata-only recovery
commit on the affected branch. The owner reviews unrelated changes independently. The next run
verifies the recorded checkpoint and accepted owner SHA and paths, if supplied, under C-3.
For `checks-passed`, missing acceptance fields can then be regenerated from the journal without
rerunning tests. No acceptance follows dirty preflight, regardless of the type of edit.

### C-2 Git command forms used by the root (each its own Bash call)

| Purpose | Command |
|---|---|
| Composite branch | `git switch -c <composite-branch> <previous reviewed tip sha>` |
| Child branch in the root worktree | `git switch -c <child-branch> <composite tip sha>` |
| Existing child branch (REQ-50, REQ-64 restart) | `git switch <child-branch>` |
| Task-record commit (REQ-43) | `git add <explicit .ai paths>` then `git commit -m "chore: update task records"` |
| Return to composite | `git switch <composite-branch>` |
| Integrate | `git merge --no-ff -m "Merge branch '<child-branch>' into <composite-branch>" <child-branch>` |
| Abort conflict | `git merge --abort` |
| Delete child branch | `git update-ref -d refs/heads/<child-branch> <attempt tip sha>` |

Forbidden in this flow: `git branch -D`, `git worktree remove --force`, `git reset --hard`,
`git clean`, `git stash`, `git rebase`, any push of a child branch. Policy: each git write is its
own Bash call; the hook's same-command state mark denies some, not all, later reads in the same
command (`harness/claude/capabilities.md` X15), so the policy does not rely on it.

Before every integration, require the clean root worktree on the expected composite branch,
both refs at their recorded full SHAs, the composite branch outside the protected set, and a
child tip that contributes a commit beyond the composite tip. An already-contained or empty
child tip stops with `blocker: no-child-commit: <child id>` and keeps the branch for owner
resolution. A successful integration requires a new two-parent commit with parents
`(merge.expected_target, tip)`. Verify the new commit and tree, then record `merge.commit`,
`merge.tree`, the composite's `tip` and stage `merged` in one journal replacement. On a
Git error without a conflict, preserve refs and uncommitted work, report the command and error,
and stop without accepting. If a Git operation is left in progress, report it using C-3 and
wait for owner reconciliation. These checks apply with textual-only Git rails as well.

### C-3 `scripts/composite_run.py` (new, optional helper)

Invoked as `python3 "$ORCHESTRAIL_HOME/scripts/composite_run.py"`, like the logging helper
(`workflows/spec-run.md:74-96`); it is run from the source root, not deployed by `scripts/sync.sh`.
Optional: when the helper is unavailable (missing, or `python3` older than 3.11), the root
applies the `reconcile` table and the `post-merge-commands` list itself (A-12). Python ≥ 3.11, standard library only, one file. It never writes a file, never runs a git command
that writes, and never spawns a model. Read-only git it may run: `diff`, `status`,
`rev-parse`, `merge-base --is-ancestor`, `rev-list`, `symbolic-ref`, `config`,
`worktree list --porcelain`, and `cat-file`. Output: one
JSON object on stdout with sorted keys. Exit 0 = result printed; exit 2 = invalid input or git
read failure, stdout empty, stderr lines `composite-run: <code>: <detail>` (under Python older
than 3.11 every subcommand exits 2 with `composite-run: usage: python 3.11 or newer required`) with codes
`usage`, `journal-missing`, `journal-invalid`, `plan-invalid`, `unknown-composite`,
`unknown-child`, `git-failed`.

| Subcommand | Arguments | Result |
|---|---|---|
| `--version` | — | `{"version": "1"}` |
| `validate` | `--journal P` | `{"valid": true, "attempts": n}`; any DM-3 violation → exit 2 `journal-invalid` |
| `reconcile` | `--journal J --repo D --task T [--owner-recovery E]` | `{"composites": [...], "attempts": [...]}` in journal order. Composite entries have `composite`, `action`, `detail`; attempt entries have `composite`, `child`, `attempt`, `stage`, `action`, `detail`. IDs, stages, actions and details are strings (empty detail when no further context applies); `attempt` is integer 1. Both arrays are empty for an absent journal. A valid journal bound to another task exits 2 with `journal-invalid`. Invalid or mismatched owner recovery evidence also exits 2 with `journal-invalid`. |
| `post-merge-commands` | `--plan P --journal J --composite ID --child ID` | `{"commands": [{"child", "command"}]}`: the REQ-03 list in `## Subtasks` row order |

`reconcile` actions per latest attempt; the first matching row wins (rows marked "any" are
evaluated in table position):

| Journal stage | Observation | Action |
|---|---|---|
| `merge-intent`/`merged` | `MERGE_HEAD` present in the root worktree | `stop-merge-in-progress` |
| `branched` | branch absent and the composite still equals the attempt base | `redo-branch` |
| `dispatched` | the root worktree has an untracked file outside `.ai/` that the repository does not ignore and that is not in the attempt's `untracked_at_dispatch` (tracked changes are stopped earlier by the clean-tree gate, `workflows/spec-run.md:110-126`) | `inspect-worker` |
| `branched`/`dispatched`/`validated`/`failed`/`blocked`/`conflict` | branch tip differs and satisfies the commit-intent rule or applicable owner recovery rule below | `record-tip` |
| `merged`/`checks-passed`/`check-failed`/`accepted`/`cleaned` | composite history lacks `merge.commit` on its first-parent chain or the recorded parents disagree | `stop-mismatch` |
| `branched`/`dispatched`/`validated`/`failed`/`blocked`/`conflict`/`merge-intent` | child branch is absent or has an unexplained tip after the preceding rows | `stop-mismatch` |
| `cleaned` | child ref now exists | `stop-mismatch` |
| `merge-intent` | composite tip = `expected_target`, no `MERGE_HEAD` | `redo-merge-precheck` |
| `merge-intent` | composite tip is a merge commit with parents (`expected_target`, `tip`) | `record-merged` |
| `merge-intent` | any other composite tip | `stop-mismatch` |
| `merged` | composite tip is `merge.commit` | `run-post-merge-checks` |
| `merged` | composite tip differs from `merge.commit` and remains its first-parent descendant | `stop-mismatch` |
| any | composite branch tip differs and satisfies the commit-intent rule or applicable owner recovery rule below | `record-composite-tip` |
| any | composite branch tip differs from the journal with no preceding explanation | `stop-mismatch` |
| `check-failed`/`conflict`/`failed`/`blocked` | `blocker_recorded` is false | `record-failure` |
| `checks-passed` | checked tip/tree resolve to the evidence, and intervening changes consist only of confirmed task records | `record-accepted` |
| `checks-passed` | checked result contradicts current verified history or existing acceptance fields | `stop-mismatch` |
| `accepted` | `cleanup.failure` is set | `none` |
| `accepted` | branch is absent and there is no cleanup failure | `record-cleaned` |
| `accepted` | branch still present and composite tip is accounted for | `cleanup-pending` |
| any | a recorded ref is at a commit no row above explains | `stop-mismatch` |
| otherwise | — | `none` |

Before attempt rows, compare `repository_common_dir` with Git's canonical common directory and
`task_path` with the workflow's supplied canonical `--task`, and verify the filename digest in
that common directory. The root passes the task path established in Step 0, including when it
applies the same rules without the helper.
A missing composite ref gives `redo-composite-branch` only for the initial intent (no children
in the journal, `tip` equals `base_commit`, and no recorded composite branch in state). Otherwise
return `stop-mismatch`. If a crash leaves the branch present at its verified initial SHA before
the corresponding state block was written, complete the recorded fields idempotently before
dispatch. Apply the same rule to the child `branched` checkpoint. The workflow performs the
task-state comparisons before applying helper actions; it must preserve already-recorded Git
fields and stop on disagreement. A replayed composite is handled through C-6.

**Commit-intent rule.** Before a root `git commit` on a composite or child branch, persist
`commit_intent` with its expected parent, subject, paths and SHA-256 of the staged binary diff.
Use literal paths and the same options for staged and post-commit comparison: `--binary`,
`--full-index`, `--no-renames`, `--no-ext-diff`, `--no-textconv`, `--no-color`. The post-commit
diff is the full parent-to-commit diff; verify its changed path set equals the stored set.
For `record` require only tracked task paths and `chore: update task records`. The resulting
commit must be a one-parent child of the intended parent with the expected subject and digest.
In one journal replacement, write the confirmed tip, append any missing SHA to `pending_commits`
and clear the intent. If the ref is still at the intended parent after interruption, the commit
did not occur. Clear its unapplied intent after clean preflight and resume its recorded step.
A different ref, subject, parent, path set or digest stops with `stop-mismatch`.

**Owner recovery rule.** Forward changes without a matching root intent require the explicit
owner recovery described in C-1, REQ-45, REQ-50 or REQ-64. Check the exact confirmed new SHA is
on the old tip's first-parent continuation, in the recorded branch and for the reported
checkpoint. Record the approved full SHA and observed path set in the recovery report before
importing it. A metadata-only recovery commit must touch only the identified tracked task
records. Allow product changes only on the branch identified by the relevant owner-cleared
blocker; no such path accepts a new product commit into an already reviewed composite.
The root supplies `--owner-recovery` only with confirmed scope and SHA evidence. The optional
strict JSON file contains `task_path` and `records`, a list of unique branch records with
`branch`, `prior_tip`, `approved_tip`, `paths` and `kind` (`record` or `repair`). Compare the
canonical task path, observed branch, prior and approved full SHAs and exact changed path set.
Check that the failure's blocker was recorded, that the stage matches, and that the owner
cleared the blocker in task state for `repair`; the composite
side of REQ-64 may have only the metadata clear before the owner repairs the child. Unexplained
movement without such evidence stops before mutation. Carry writes forward by SHA once,
allowing repeated runs to fill only missing fields. Ignore a fully applied evidence row only
when its `approved_tip` is already recorded for the branch.

**Post-merge check checkpoint.** Immediately before and after each command, verify the root
worktree is on the expected composite branch and exact checked tip, with a clean tracked index
and worktree. Bind `checked_tree` to that Git object. Check the same prerequisites even when
the command list is empty. The successful path runs the full REQ-03 list and requires every
exit code to be zero. Stop the list on command failure or checkout drift. A zero-exit command
that leaves a tracked change fails verification; record the command and changed paths and
preserve its edits for the C-1 owner path. Record the exact checked tip and tree under REQ-35.
If the tracked tree is dirty, persist failure in the journal and report the blocker without
committing state over those edits. After the owner restores a clean tree, finish recording the
failure and blocker before accepting an owner-cleared resume. After all commands
pass, write `checks-passed`, `checks: pass`, `checked_tip` and `checked_tree` atomically before
changing progress records. Resume `checks-passed` by applying REQ-39 without retesting when
matching exact evidence remains current. Outside a recorded, verified owner recovery, later
product changes stop reconciliation.

Root actions (REQ-13), at an effective limit of 1. Apply one action at a time. Re-read state
and reconcile again after a ref, stage or journal update so a later action uses current evidence.

| Action | Root action |
|---|---|
| `redo-composite-branch` | Run REQ-06's `git switch -c` again from the recorded composite `base_commit` |
| `redo-branch` | Run REQ-30's `git switch -c` again from the recorded attempt `base_commit` |
| `record-tip` | Write the branch tip as the attempt `tip` (REQ-42), add the commits between the old and the new tip (`git rev-list --first-parent --reverse <old>..<new>`) to the attempt's `pending_commits` in the same journal write, then evaluate the table again for that attempt |
| `inspect-worker` | Set the attempt `blocked` with `uncommitted-work`, write `blocker: uncommitted-work: <paths>`, make the REQ-43 point (d) record commit and stop; the owner commits or removes the files and clears `blocker:` |
| `redo-merge-precheck` | Confirm that the composite tip equals `merge.expected_target` and the child branch tip equals the attempt `tip`, then run REQ-07; on a mismatch act as for `stop-mismatch` |
| `record-merged` | Atomically record `merge.commit`, `merge.tree`, the composite's `tip` equal to `merge.commit`, and stage `merged`. Run REQ-03 after writing the checkpoint. |
| `stop-merge-in-progress` | Stop with `**stop**: "A merge is in progress on <composite-branch>; abort or finish it, then resume."` |
| `run-post-merge-checks` | Run REQ-03 on the recorded merge commit's tree |
| `record-failure` | Write the recorded blocker in the composite block for `check-failed` or `conflict`, and in the child block for `failed` or `blocked`. Complete point (d) if needed. An exact existing blocker is a no-op; a different nonempty blocker stops with `stop-mismatch`. Record `blocker_recorded: true` and report the stop. |
| `record-accepted` | Complete matching REQ-39 state writes by SHA. An exact field already present is a no-op; a conflicting SHA stops. Set `accepted` only after the full record is present. |
| `cleanup-pending` | Run REQ-31 |
| `record-cleaned` | Confirm the merge evidence and missing ref, then record `cleaned` without a deletion command |
| `record-composite-tip` | Write the composite branch tip as the composite `tip`, add the commits between the old and the new tip (first parent) to the composite's `pending_commits` in the same journal write, then evaluate the table again for every attempt of that composite |
| `stop-mismatch` | Stop with `**stop**: "Recorded state of <ref> does not match the repository; inspect it before resuming."` |
| `none` | Continue from the stage: `branched` → dispatch the Implementer; `dispatched` → resume the child as `/spec-run` resumes a leaf today; `validated` → REQ-07; `failed`/`blocked` → REQ-50, `conflict` → REQ-64, `check-failed` → REQ-45 when the owner cleared `blocker:`, otherwise stop and report the blocker; `accepted` with a cleanup failure, `cleaned` → nothing |

### C-4 git-rails `DELETION_VERIFIER` (changed)

`hooks/git_rails.py` replaces the default `DELETION_VERIFIER` with a composite-journal verifier
of the existing signature `(DeletionRequest, Invocation, Context) → DeletionVerdict`. It returns
`exception=True` only when all hold, checked in this order; otherwise `exception=False` with the
named failure:

| # | Check | Failure text |
|---|---|---|
| 1 | The parsed invocation is exactly `git update-ref -d refs/heads/<child> <full-sha>` with no additional arguments, `request.forced` is false, and the one resolved request ref equals the literal operand, which names a valid direct local branch. | `unsupported-deletion-form` |
| 2 | `state_changed(invocation)` is false | `state-changed` |
| 3 | The journal directory is canonical. Every matching `<64 lowercase hex>.json` entry is a readable, nonsymlink regular file that satisfies DM-3, including the task-path digest and canonical common directory. Other names, including `.tmp` files, carry no authority. | `composite-journal-unusable` |
| 4 | Exactly one journal holds exactly one attempt whose `branch` equals the ref's branch name | `no-matching-attempt` |
| 5 | That attempt's stage is `accepted` and `merge.commit` is non-null | `not-accepted` |
| 6 | Expected SHA = attempt `tip` = current value of the ref | `tip-mismatch` |
| 7 | `merge.commit` has exactly two parents `(merge.expected_target, tip)` and tree `merge.tree`. On the direct composite branch's current first-parent chain, `checked_tip` equals or follows `merge.commit`. `checked_tip` resolves to `checked_tree` and `merge.checks` is `pass`. | `not-integrated` |
| 8 | The child is outside the existing local protected set and absent from every worktree's checked-out branch, including linked worktrees. An unreadable protection set or worktree list fails this check. | `protected-or-checked-out` |

Every Git read uses the existing sanitized read layer and budgets. Run the existing
same-command state guard before the verifier's first repository read. An unverified composite
exception preserves the shipped ask or deny and R22/R23 rule ID. The separate Finalization
`branch -d` exception remains independently available (`hooks/git_rails.py:3366-3368`,
`:3565-3571`). A textual-only or unavailable hook cannot grant this exception; proceed only
with explicit owner authorization for the exact verified command. Without it, retain the ref,
record `owner-approval-unavailable` and continue. The test
`test_default_verifier_is_the_no_exception_implementation` (`tests/git-rails.sh:2801-2802`) is
replaced by one asserting the new default, and `no_exception_verifier` stays importable.

### C-5 Contract-file changes (canonical first, then readers)

The migration has landed. Change current files, using the migration map to resolve old
references (`docs/audits/2026-11-25-rule-migration-map.md:22-35`, `:317-331`, `:349-360`).

| File | Change |
|---|---|
| `rules/contract-git-flow.md`, `rules/contract-git-enforcement.md`, `rules/contract-git-branches.md`, `rules/contract-git-commits.md`, `rules/contract-git-publication.md` | In the corresponding owners document branch ownership, name and merge form; four REQ-43 record-commit points; canonical PR URL and composite PR example; recorded fields; verified restack. Under Safety rails preserve the independent Finalization grant and owner-approval fallback. Add the exact C-4 `update-ref` form as an allowed `/spec-run` cleanup row and add `hook: allow with composite journal` to the declared Enforcement vocabulary. |
| `rules/contract-orchestration-roles.md`, `rules/contract-orchestration-state.md` | Document composite validation in Roles and Shared-file discipline; route `composite-ready` through the root for `per-composite`, keeping the current atomic-close route for `per-leaf`. The root owns the C-2 local child integration, Git and shared-state writes. Preserve the separate verified delivery parent authority. |
| `rules/contract-state-layout.md`, `rules/contract-state-progress.md`, `rules/contract-state-files.md` | Define additive state fields and protect `branch_model:`, composite Git fields and `validated_tip:`, child `merge_commit:` and `merge_base:`, test command and restack evidence from compression. |
| `rules/contract-tdd.md` | Existing TDD policy remains the authority for REQ-41. |
| `workflows/spec-run.md`, `workflows/atomic-validation-close.md`, `workflows/composite-validation.md`, `workflows/atomic-execution-tests.md` | Wire C-1, C-2 and C-6, the journal, close signal, new integration checks, historical replay rechecks, fix sibling, report and test command. |
| `workflows/restack.md`, `workflows/finalization.md`, `scripts/finalization_evidence.py` | Implement and document C-6 delivery selection, history checks and the replay boundary. Finalization's entry point, PR evidence protocol and authorization stay under their own contract. |
| `scripts/validate-contracts.sh`, `tests/fixtures/validator-runtime/inventory-amendment.json`, `tests/validator-runtime-oracle.py` | Change the pinned Safety rails Enforcement vocabulary (`scripts/validate-contracts.sh:5777`) and deletion expression (`:5934-5935`). Keep existing check count and order. Record changed entries and their requirements through completed spec 011 DM-9/REQ-69 and its verdict record, update the audit digest and re-pin under the source-guard procedure. Preserve the existing checks for base fields and the legacy composite-close trigger (`:729`, `:1120-1132`). |
| `scripts/check-context-tiering.py`, `scripts/check-finalization-safety.py`, `scripts/testing_candidate.py` | Update companion vocabulary assertions with equivalent coverage and use C-6.8 for candidate obligations. Review affected dependency pins under the existing guard procedure. |
| `hooks/git_rails.py`, `tests/git-rails.sh` | Implement C-4 at the existing verifier seam. Keep the separate Finalization verifier precedence and shipped refusals. Replace the default-stub test (`tests/git-rails.sh:2801-2802`) with verifier fixtures and re-pin the changed sources. |
| `scripts/README.md`, `.ai/principles/domain.md`, `docs/USAGE.md`, `docs/SPEC-RUN-QUICKSTART.md`, `docs/PIPELINE.md` | List the optional helper and standalone checks. Update terminology and the sequential branch, publication and resume workflow. |
| `scripts/golden_semantics.py`, `tests/golden/cases/composite/reference/spec-run/`, `tests/expected/composite/spec-run/` | Preserve per-leaf SA-10/SA-11 behavior. Check the sequential per-composite ancestry, including a tracked record commit between siblings, covered in Notes. Rebuild with `build-reference`, `check --update` and `accept-expected` under the delivered spec 012 reference process. Keep parallel cases outside this delivery. |
| `.ai/adr/` | Record the one-branch and one-PR composite implementation from ADR-0009 D4 and its effects on ADR-0005 D1; root-owned fresh validation and role changes relative to ADR-0004 D1; the optional runtime helper rationale under ADR-0001; and the scoped temporary-ref exception to ADR-0017. The ADR changes belong to implementation, after owner scheduling. |

### C-6 Permanent delivery stack, PRs and historical child evidence

1. **Select delivery units.** For sequential `per-composite`, resolve composite membership
   from `children:` and the plan before branch creation and when reading delivery evidence.
   A child belongs to exactly one parent; empty, missing, duplicate, nested or inconsistent
   membership fails closed (REQ-44). Build the leaf dependency graph before selection. A child
   inherits its parent's prerequisites. A dependency on a composite covers all its children
   and its passing composite gate. Require resolved dependencies and an acyclic leaf graph.
   Map every leaf to its permanent stack unit (its composite or itself). Retain dependencies
   within one unit as child-order constraints and project every dependency crossing units to
   an edge between their owners. Sort each resulting graph topologically using `## Execution
   Strategy`, then plan row order for unranked ties (`workflows/spec-run.md:222-227`).
   For a fresh task with a valid leaf graph but cyclic projection, report
   `unsupported-stack-order` and select the existing `per-leaf` runner before any ref or
   composite journal write (REQ-16, spec 027 C-1/C-2). With a recorded `per-composite` model,
   stop and report the responsible edges without writes. Recompute the unstarted suffix after
   an approved fix sibling or promotion, keeping branch points and started positions fixed.
   Select branch-owning composites, top-level leaves and current task-level fix groups in
   this stack order. Existing shared-branch fixes retain their
   grouping and one PR. Composite-validation fix siblings are children. Use the selected
   units in `/spec-run` Steps 4.5 and 7, `/restack`, and the Finalization helper's pre-review,
   integration target inference, candidate construction, source-tip checks and cleanup planning.
   A retained child ref is excluded just as a deleted child ref is. No child ref or URL becomes
   a delivery candidate, predecessor, cleanup action, or `delivery_heads` entry.
2. **Record and verify the active delivery chain.** On initial materialization, the composite
   block's `base_branch:` points to the preceding permanent branch, or the configured
   repository base. After replay it follows the pending-base rule in item 4. Its
   `commits:` list covers the full first-parent range `base_commit..head` in Git order.
   Verify the base SHA independently of the PR base name. For an original stack unit after
   the first, require the predecessor's reviewed, verified original tip as the captured
   `base_commit:`. The captured SHA may precede that tip on its first-parent chain only when
   each intervening commit changes exclusively the task metadata allowed in item 2. This
   includes a valid final `delivery_heads` metadata commit added after a successor branched.
   A base that omits a predecessor's reviewed product commit fails. For the first original
   unit, verify its base on the configured integration branch's verified first-parent chain.
   For an active replay, the first pending base equals the verified
   target SHA captured by restack and lies on the current target's first-parent history.
   Every later pending base equals the preceding pending unit's verified replayed tip
   captured before later metadata-only commits. Verify against Git objects and the recorded
   permanent-unit order; a valid own-range and a matching PR base name alone are insufficient.
   Child `merge_commit:` values appear on that line in accepted order and have exactly two
   parents, the child's recorded `merge_base:` and last listed commit. Before publication and
   on read, verify that relationship against Git objects, including the child's recorded
   base as an ancestor of both parents, without reading its branch ref. No temporary journal
   is required by pre-review or Finalization. Require `integration-validation: complete` and
   a recorded `validated_tip:`. For an unreplayed branch it equals the branch head or is on
   its first-parent chain, with every intervening commit limited to tracked task metadata
   under the existing metadata evidence contract (`scripts/finalization_evidence.py:912-928`).
   A verified linearized branch follows item 4. An unexplained product edit makes the verdict
   stale. Treat missing or contradictory evidence as a refusal, leaving affected PRs as drafts
   and planning no Finalization cleanup.
3. **Use the current publication contract.** Draft publication follows original Step 4.5 and
   is allowed only after the composite passes its own gate. Reuse a recorded URL only after
   verifying its repository, head and base. After an interrupted creation with no recorded
   URL, recover the one matching PR by head, base and repository before attempting creation;
   stop and report ambiguous or unavailable lookup. Step 7 records each later SHA in the
   owning permanent block (including shared fixes). It uses the existing `delivery_heads`
   evidence for at most one final metadata-only commit per branch if the commit cannot
   contain its own SHA (`workflows/spec-run.md:454-484`). Flush all earlier pending SHAs
   before pushing the final tip. Preserve exact PR head, remote head, expected base and
   first-parent checks, with the same current Validation and knowledge checks. Keep
   Finalization's distinct ancestry-or-matching-merged-PR gate (`scripts/finalization_evidence.py:1128-1150`).
4. **Replay a completed generation.** `/restack` refuses a `per-composite` task with
   incomplete Execution, active child work or unaccepted merges before replay mutation.
   Before classifying a composite by patch equivalence or starting replay, prove every merge
   in its own range is an accepted sequential integration merge whose first parent equals the
   child's original `base_commit:` and whose product tree equals the second parent's product
   tree. Refuse any additional merge in a child or promoted leaf range, including an
   owner-created merge covering conflict-resolution edits. This excludes histories whose
   product content a linear replay could drop. Product tree comparison excludes only tracked
   task metadata, under the existing metadata evidence contract cited in item 2. Shallow or
   missing ancestry and unsafe/unreadable effective rebase settings also stop. Require
   `rebase.rebaseMerges`, `rebase.forkPoint` and `rebase.updateRefs` to be unset or false. Report
   which merge or setting prevents replay. The original verified delivery remains available to
   the owner for integration. Keep the existing replay command in `workflows/restack.md:96-104`.

   Preserve original delivery order and records for integrated predecessors. Before replay
   skips a predecessor, require its tip contained in the target or a matching merged-PR
   receipt with original head and reachable merge commit, using the existing owner evidence
   path for local-only mode (`workflows/restack.md:115-134`). For the pending chain, the first
   branch uses the target branch and SHA; each later branch uses the preceding pending branch
   and its replayed tip. Publication with `--allow-pr` verifies and updates the open PR bases
   using the current `/restack` rule (`workflows/restack.md:168-178`), after the replay gate
   below. For a replayed
   composite record `restack_delivery:` from the completed replay journal together with the
   base, active commits and REQ-34 notes. The readers require the marker's new base to equal
   the recorded `base_commit:` and its new tip to be the active tip or on its first-parent
   chain. Every child must carry the REQ-34 supersession note. Verify replacement first-parent
   history and active PR evidence without resolving the original merge objects or refs.

   **Replay verification entry.** After a local replay, `/restack --allow-pr` holds publication
   at its existing verified replay journal if current replay verification is absent. It reports
   `replay-verification-required` and the affected refs. Keep local replay refs and pin the
   pending state deltas in the restack journal. Before resuming `/restack`, the owner can
   explicitly confirm a replay review under the current completed-work review gates
   (`workflows/composite-validation.md:41-49`, `workflows/validation.md:68-70`). A resumed
   `/spec-run` recognizes this checkpoint and enters replay verification before Step 7.
   It obtains explicit confirmation before rechecking if none was recorded for this replay
   generation. A declined or unavailable confirmation leaves the replay local and reports
   the pending action. A completed local-only replay can enter the same verification route
   using its `restack_delivery:` record for local evidence. Its completed journal carried no
   remote lease (`workflows/restack.md:39-41`, `:89-90`, `:161-166`). Retained local evidence
   grants no publication. If publication or promotion is requested using only the local-only
   generation, report `replay-publication-not-authorized` before any remote mutation. The
   local-only route ends with the verified local integration report. Publishing that completed
   generation is outside this route. The ordinary tracked clean-tree gate still applies,
   including the C-1 owner path if it reports dirty records.

   The root verifies each replayed composite through a fresh independent `/composite-validation`
   review of the active own-range and full integration criteria. This replay entry reads
   historical child records and supersession notes from the state or the verified pending
   restack deltas, requires every child `atomic-validation: complete` and checks the pinned
   base and replayed tip. It requires neither the original composite journal nor live child
   refs. The root then requests fresh task-level contract, review and final verification
   checks on the pinned stack tip, reusing the evidence requirements of
   `workflows/validation-finalize.md:53-64`. This entry returns replay evidence without
   rewriting completed phase records, starting a child attempt or creating fixes. A failed
   composite criterion, task contract check, new critical/important finding, or failed command
   blocks replay publication and ready promotion. Report the failing evidence and retain the
   current remote generation. To make product fixes, use the existing owner-reviewed workflow.

   **Replay evidence and publication.** Store evidence outside delivery commits in the existing
   Step 7 JSON under `replay_verification`. It contains the canonical `task_path`, the ordered
   `stack` of replayed `{branch, base_commit, tip}` records, one `composites` entry per replayed
   composite (`branch`, `verdict: "passed"` and its `verification`), and `task` verification on the resulting
   stack tip. Each `verification` uses the existing `verification-record` fields and command
   results (`workflows/validation-finalize.md:56-64`). Before publication, check that all
   recorded source tips equal the pinned local Git SHAs, every required review passed, and
   that evidence and the restack journal name the same generation. A request that changes a
   verified branch or base invalidates those receipts. `/restack --allow-pr` resumes its own
   journal, applies the pinned state deltas and uses the existing exact publication lease
   only after the gate passes. Before any remote mutation for the pending stack, inspect all
   its open PRs by canonical URL. If any ready PR's live base differs from its planned replay
   base, refuse the entire publication with `ready-pr-base-change`, reporting the PR and both
   bases. Preserve its old head, old base and ready state. The owner can make the PR draft or
   reconcile its base using the existing owner controls, then resume. Recheck the PR state
   and base immediately before its push. A ready PR already on the verified target base keeps
   its ready status. A base-changing draft remains draft throughout the push and retarget.
   Use the existing restack journal's extra-field allowance (`workflows/restack.md:46-52`)
   to store each pending branch's canonical `pr_url` (or `null`), `planned_base`, and
   `publication_stage` (`pending`, `push-intent`, `pushed`, `complete`). Write `push-intent`
   before the lease push. On resume, read the live ref: the captured old value permits the
   original lease; the verified replayed tip after `push-intent` permits recording `pushed`
   without another push. Any third value stops. For a `pushed` branch, recheck the canonical
   PR's head and state; a draft with the old base resumes only the retarget, and a matching
   base completes without another edit. If the PR became ready on the wrong base, apply
   `ready-pr-base-change`. Mark `complete` only after verifying head and base. For a branch
   with `pr_url: null`, verify its remote tip and leave PR creation to authorized draft
   publication. Keep the journal if any stage is unfinished. `/spec-run` does not force-push
   through Step 7; it
   directs replay publication to the verified `/restack` continuation. After that publication,
   `pre-review` checks canonical PR/remote heads and uses the fresh replay Verification receipt
   in addition to the original task review. Item 2 allows metadata-only successors to a
   verified tip under the existing evidence rule. Post-merge Finalization keeps
   its existing historical Verification and current integration receipt distinction
   (`scripts/finalization_evidence.py:1183-1200`). The composite's historical verdict remains
   evidence for the original generation, while the Finalization gate verifies current
   integration independently.
   An absent or inconsistent marker with supersession notes, or a mixed set of records for
   one composite is a delivery evidence failure. A kept temporary ref stays outside both
   restack and Finalization cleanup, with the original failure recorded in the composite
   journal. Following a completed restack, `/spec-run` treats those completed attempts as
   historical and does not reconcile them against the replayed chain or retry deletion.
   Pre-review accepts an earlier merged prefix only with matching canonical PR head and
   authoritative reachable merged-PR evidence against the configured integration branch.
   An already-deleted remote ref is expected for that prefix; if present, it must still match
   the recorded tip. Verify the remaining OPEN units in pending-stack order using their active
   bases and remote refs. A merged unit after an open unit is a refusal. Promote only OPEN units.
5. **Keep authority separate.** `/spec-run` obtains evidence and promotes authorized PRs.
   `/finalization` follows integration by owner invocation or the bound delivery parent. Existing merge, deployment,
   worktree and cleanup rules continue to apply. For `per-leaf`, manual delivery and existing
   multi-repository tasks the reader keeps its original selection, fields and checks.

6. **Checkpoint precedence (REQ-12, REQ-13).** Save the child close receipt before
   integrating. Save the independent composite assignment against the accepted children,
   combined tip and review subject before dispatch. Use the existing checkpoint route
   when supported, otherwise its private recovery evidence and manual deltas. On resume
   inspect journal facts read-only, reconcile pending receipts and exact postimages first,
   then apply C-3. Reuse a matching completed verdict. For an incomplete required check
   retain the assignment, command evidence and verified blocker under the stopped-review
   protocol, naming the composite reviewer separately from the already closed child.
   Resume only the missing composite boundary after verified clearance. Never redispatch
   a completed child or repeat its merge. Retry a lost review only on proof of no effect.
   Ambiguous evidence stops before writes.
7. **Replay subject (REQ-34, REQ-68).** Include the exact fresh machine binding as
   `integration_binding` in each replay composite receipt. Compute it against the active
   replay base, verified tip, active children and selected paths before and after review.
   Preserve old notes. Key the durable Step 7 receipt by task, branch and exact DM-2
   three-SHA marker. Keep the marker format unchanged. For publication also persist
   the binding in the pending journal and verify the matching receipt and state
   marker before clearing that journal. A completed local-only replay may clear its
   journal with only the verified marker. Later local review uses that marker and
   stores the fresh binding in the generation-keyed Step 7 receipt without needing
   the discarded journal. This never authorizes a push.
   Pre-review and Finalization require the same recomputed binding and current review
   receipt for that generation, then use existing journal and archive binding persistence.
   Never substitute the historical subject or require vanished child refs.
8. **Owned delivery (REQ-68).** Use the permanent unit projection for enabled testing.
   Candidate members enumerate the active leaves of each unit exactly once. Map each
   child's obligations to its owner's PR index and the composite to that same index.
   Validate complete membership and proof on the current prefix before publication.
   Preserve all existing disabled, legacy and independent delivery checks.

## Non-Functional Requirements

| Id | Attribute | Target or standard | Verification |
|---|---|---|---|
| NFR-01 | Determinism | Identical helper inputs produce byte-identical stdout | Fixture runs each subcommand twice and compares bytes |
| NFR-02 | Hook budget | The verifier uses the existing git read layer: 2 s per read and the 5 s event budget (`hooks/git_rails.py` constants `GIT_READ_SECONDS` and `WALL_CLOCK_SECONDS`, `hooks/git_rails.py:61`, `:4067`) | Fixture with a slow fake git sees `ask`/deny within the existing budget, as the shipped suite does for other verifiers |
| NFR-03 | Non-blocking telemetry | Logging failures never block (P9, `.ai/principles/architecture.md`) | Contract check that the workflow keeps the existing logging clause |
| NFR-05 | Compatibility | `per-leaf` and missing-model legacy delivery use their original selection, history and evidence gates (P3; README gate G4) | AC-11 legacy fixture asserts the same candidate order, pre-review result and Finalization action plan before and after the reader change |
| NFR-06 | Portability | Helper requires Python ≥ 3.11 and git; Linux is the verified platform; no other platform claim | [H] fixture: the helper's version check, called with a patched `sys.version_info` of 3.10 (`unittest.mock`), exits 2 with `composite-run: usage: python 3.11 or newer required`; [C] `workflows/spec-run.md` states the root's fallback when the helper is unavailable |
| NFR-07 | Performance | N/A — no speedup, token or cost target (README gate G8; ADR-0009 Decision 5) | — |

## Edge Cases & Failure Modes

| # | Case | Expected behaviour | REQ |
|---|---|---|---|
| E-05 | Composite with one child | One child branch, one merge, composite validation, one PR | REQ-06, REQ-12 |
| E-11 | Clean merge but post-merge test fails | `check-failed`, composite `blocker:` set, run stops; after the owner fixes the cause and clears `blocker:`, rerun checks on the verified current composite tip. | REQ-35, REQ-45 |
| E-17 | Interruption after `merge-intent`, before `git merge` | `redo-merge-precheck` | REQ-13 |
| E-18 | Interruption after merge commit, before checks | `record-merged` / `run-post-merge-checks`; no second merge | REQ-13 |
| E-19 | Interruption during conflicted merge (`MERGE_HEAD` present) | `stop-merge-in-progress`; owner aborts or resolves | REQ-13 |
| E-22 | Journal unreadable or invalid | Resume stops; hook asks for every child deletion | REQ-13, REQ-32 |
| E-23 | Child branch tip moved after acceptance | Verifier `tip-mismatch` → ask; root keeps the branch and reports | REQ-31, REQ-32 |
| E-25 | Owner rejects a hook ask on deletion | Final for that branch; keep it; report | REQ-31 |
| E-26 | Child branch name collides with an unowned branch | Preflight stops (`rules/contract-git-flow.md:30-31`); resume uses the journal-owned branch only | REQ-30 |
| E-27 | Composite PR already exists on resume | Reuse it; update by pushing the composite branch; no second PR | REQ-08 |
| E-28 | `/restack` after the composite's predecessor is squash-merged | Replay the finished composite with the verified form; child blocks are historical and the linearization is reported. Stop before mutation if Execution is incomplete. | REQ-34, REQ-68 |
| E-29 | Resume of a task started before this change | `branch_model: per-leaf`; old behaviour throughout | REQ-16 |
| E-30 | Leaf promoted to composite mid-run | Its branch becomes the composite branch; the journal gains its composite object before the first child | REQ-37 |
| E-54 | Run stops with a `blocker:` in a repository that tracks `.ai/` | The stop write is committed (REQ-43 point (d)); the clean-tree gate passes on resume once the owner commits the cleared `blocker:` | REQ-43 |
| E-31 | Composite integration validation NEEDS WORK, fix sibling approved | The fix sibling runs as the next child (branch from the composite tip, normal cycle, merge); composite validation then runs again on the new tip | REQ-12, REQ-67 |
| E-35 | Empty composite (`children:` empty) or a child id without plan row or block | Stop before creating the composite branch | REQ-44 |
| E-39 | A leftover journal of another task records an attempt with the same child-branch name | Verifier check 4 fails → `ask`; root keeps the branch and reports | REQ-32 |
| E-43 | Validation deltas pending when the root switches back to the composite branch | Committed on the child branch as `chore: update task records` (REQ-43 point (a)); no tracked `.ai/` write until the merge commit exists, so git never refuses the switch and `state.md` changes on one side of the merge only (after a conflict stop, the owner order of REQ-64 keeps it so) | REQ-43 |
| E-46 | Records pending after a top-level leaf or composite is reviewed and its PR recorded | No record commit on that branch; the records carry over to the next stack branch and go into its first commit, as today | REQ-43 |
| E-49 | Owner clears `blocker:` after a merge conflict | Attempt back to `dispatched`, atomic validation on the current child tip, then the merge again | REQ-64 |
| E-50 | Resume with no journal while a composite block records `branch:` | Stop with the REQ-66 message; no branch is deleted | REQ-66 |
| E-51 | Interruption between the journal write and the composite branch's `git switch -c` | `redo-composite-branch` | REQ-13 |
| E-52 | Owner approves the hook ask on a child-branch deletion | The ref is gone; stage `cleaned` | REQ-31 |
| E-55 | Deleted or retained temporary child ref at pre-review or Finalization | Select only permanent units. Verify an active child through the composite's merge evidence or use C-6's verified replayed history. | REQ-68 |
| E-56 | Draft PR creation interrupted before URL recording | Recover exactly one matching PR; if lookup cannot prove the result, stop with the candidate details. | REQ-08, REQ-68 |
| E-57 | Invalid branch model, cross-mode resume or duplicate child membership | Refuse the sequential operation before ref or journal mutation and identify the bad field or child. | REQ-16, REQ-44, REQ-68 |
| E-58 | Crash after an accepted child's ref disappears and before the journal is updated | Confirm the recorded merge and missing ref; mark `cleaned` without running deletion again. | REQ-13, REQ-31 |
| E-59 | The child tip contributes no commit, Git exits with a non-conflict error, or the branch moves before merge | Reach a recorded stop without acceptance. Preserve the child ref and report the reason. A checkout conflict or outstanding Git operation uses the owner path in C-2 and C-3. | REQ-07, REQ-13 |
| E-60 | One of the required test commands times out or is interrupted | A reported timeout is a failed command. If the orchestrator dies before recording the result, resume at `merged` and rerun the command list on the same tree. | REQ-03, REQ-13, REQ-35 |
| E-61 | Leaf order is valid but would interleave a top-level leaf between two children of one composite | Detect the projected cycle. For a fresh run report `unsupported-stack-order` and select `per-leaf`; a pinned `per-composite` task stops before ref or journal changes. | REQ-16, REQ-51 |
| E-62 | Interruption leaves dirty tracked task records or a fully written but unrecorded commit | Dirty preflight stops for scoped owner reconciliation. Once clean, a matching intent recovers a completed commit exactly once. | REQ-13, REQ-42, REQ-43, REQ-65 |
| E-63 | A valid journal belongs to another task in the same repository | `reconcile` exits 2 `journal-invalid`; no root action applies. | REQ-13 |
| E-64 | Replay would discard a conflict-resolution merge or runs under unsupported rebase settings | Report the offending merge or effective setting and leave refs and journal untouched. | REQ-34, REQ-68 |
| E-65 | A post-merge command exits zero and leaves a staged or unstaged tracked change | Report failure, retain the edits and pin the failed command and checked tree. Finish the blocker after clean owner reconciliation. | REQ-03, REQ-13, REQ-35 |
| E-66 | Replay has no current verification and its remote PR is already ready | Keep the published head, base and ready state. Verify the local generation through the owner-confirmed replay entry before any replacement push. | REQ-34, REQ-68 |
| E-67 | A completed local-only replay later reaches a publication or promotion request | Report `replay-publication-not-authorized`; keep local evidence and make no remote change from that generation. | REQ-34, REQ-68 |
| E-68 | A verified replay would change the live base of any already-ready pending PR | Refuse before changing any pending remote PR or branch. An interrupted push/retarget sequence is allowed only with the affected PR still draft. | REQ-34, REQ-68 |
| E-48 | Merge conflict with an effective limit of 1 (the composite branch changed outside the run) | `git merge --abort`, stage `conflict`, composite `blocker: conflict: <child>: <path>`, run stops; child branch kept | REQ-36, A-30 |

## Acceptance Criteria

Verification vehicles (test-first, written and observed failing before implementation):
**[C]** contract checks in a new standalone `scripts/check-composite-branch-model.sh` (shell
builtins, like `scripts/check-spec-draft.sh`): each [C] criterion names the exact sentence or
anchored line the check matches, and the check fails on the unchanged files; **[H]** helper and
hook fixtures in a new standalone `scripts/check-composite-run.py` (Python standard library,
`unittest`) using disposable git repositories, journals and plans; **[G]** the existing
`tests/git-rails.sh` (one replaced test, C-4); **[L]** an owner-approved live spec 012 run, never
part of ordinary validation. Agent behaviour that only a live run can show is covered by [C]
for the instruction and [L] for the behaviour. A quoted text in a [C] criterion is a literal:
the check finds it verbatim in the named file (Markdown emphasis and line wrapping aside), and
the check fails on the unchanged files.

- [ ] **AC-02** (REQ-03, REQ-35, REQ-45) [H][C] Given a fixture composite with children A and B
  `accepted` (commands `cmdA`, `cmdB`) and C `merged` (command `cmdC`), plus D with `n-a`, when
  `post-merge-commands --child C` runs, then it returns `cmdA`, `cmdB`, `cmdC` in row order and
  no entry for D; and [C] `workflows/spec-run.md` contains "A failing post-merge check keeps the
  merge commit, sets the attempt `check-failed`, writes the failing command and child to the
  composite `blocker:` and stops the run." and "On resume with `blocker: none`, rerun the
  post-merge commands on the composite tip; when every command exits 0, record `checks-passed`
  with the checked tip and tree before recording acceptance; otherwise stop again." Given a
  failed original merge tree and a passing owner-repaired descendant, the recorded `merge.tree`
  remains the original, `checked_tip` and `checked_tree` name the repaired version, and the C-4
  verifier allows the deletion only with both sets of evidence consistent. Given a zero-exit
  command that modifies or stages a tracked file, the run stops without `checks-passed`, keeps
  those exact edits, and records the failed command. Clean owner reconciliation records the
  pending blocker before an owner-cleared restart.
- [ ] **AC-04** (REQ-06, REQ-07, REQ-30, REQ-39) [H][C] Given a disposable repository driven
  through the C-2 command forms for one composite with two sequential children, when both
  integrations complete, then the
  composite branch starts at the previous tip, each child branch starts at the composite tip
  recorded as its `base_commit`, each merge commit has first parent = previous composite tip and
  second parent = child tip, every `test:` commit precedes its `feat:` commit in history, and
  `validate` accepts the journal whose child `merge.commit` values equal those merge commits;
  and [C] `workflows/spec-run.md` contains each C-2 command form of this spec verbatim and "Record
  `merge_commit:` and `merge_base:` in the child block and the merge in the composite block's
  `commits:`, and only then set the journal stage `accepted`." With a child tip already in
  composite history, the merge precheck leaves the branch in place and stops with
  `blocker: no-child-commit: <child id>`.
- [ ] **AC-05** (REQ-08, REQ-33) [C] Given the changed files, then `rules/contract-git-publication.md` contains
  "Only composite branches and top-level leaf branches are pushed; child branches are never
  pushed." and "A composite gets one draft pull request whose base is the previous top-level
  stack branch." and a fenced composite PR-body example under `## Pull requests` with one
  stack-position line and one section per child naming its test level and `test:` commit, in
  which no `T-` is followed by a digit; and `workflows/spec-run.md` contains "Reuse the pull
  request recorded in the composite block's `pr:`."
- [ ] **AC-08** (REQ-12, REQ-40) [C] Given the changed files, then `workflows/atomic-validation-close.md`
  contains "In a `per-composite` task, return `composite-ready: <composite id>` instead of
  invoking `/composite-validation`."; `workflows/spec-run.md` contains "On
  `composite-ready`, dispatch one fresh validation agent on the composite branch to run
  `/composite-validation` once for the composite tip."; and
  `workflows/composite-validation.md` contains
  "git diff --name-only <composite base_commit>..<composite tip> -- .".
- [ ] **AC-09** (REQ-13, REQ-39, REQ-42, REQ-65) [H][C] Given journals and repositories prepared at
  each interruption point (composite branch absent after the journal write, `branched` without
  branch, `dispatched` with one commit matching the journal intent past the recorded `tip`, `dispatched` with
  a new untracked, non-ignored file outside `.ai/` in the root worktree, `merge-intent` before the merge,
  `merge-intent` after the merge commit, `MERGE_HEAD` present, `merged` before checks,
  `checks-passed` with only the child `merge_commit:` field written, `check-failed` with its blocker
  not written,
  `accepted` with branch present, `accepted` with branch absent, composite tip advanced by a later commit matching its intent, recorded merge
  missing from the composite branch), when `reconcile` runs, then it returns
  `redo-composite-branch`, `redo-branch`, `record-tip`, `inspect-worker`,
  `redo-merge-precheck`, `record-merged`, `stop-merge-in-progress`, `run-post-merge-checks`, `record-accepted`, `record-failure`,
  `cleanup-pending`, `record-cleaned`, `record-composite-tip` and `stop-mismatch` respectively; given an
  interruption after a `record-tip` journal write, the new commits are in the attempt's
  `pending_commits` and the next record write lists them in `commits:`; given an absent
  journal it returns no attempts and `validate` exits 2 with `journal-missing`; a
  `<journal>.tmp` sibling is ignored by the verifier; the same valid journal passed with an
  expected path for a sibling task exits 2 `journal-invalid`; a point (a) record commit on
  a `validated` branch with matching intent returns `record-tip` and records the SHA only once;
  an unconfirmed nonmatching commit returns `stop-mismatch`. Resuming `checks-passed` completes
  partial matching state fields once without tests. A conflicting acceptance SHA stops. For
  acceptance resumed from `merge-intent` after the Git merge, applying
  `record-merged` advances the composite journal tip atomically. A successful check run then
  reconciles to `record-accepted` without `stop-mismatch`; the composite and child records
  contain the same merge exactly once and Git has one merge. Also,
  [C] `workflows/spec-run.md` contains
  "Write the journal stage that precedes a git operation before running that operation.",
  "After each commit on a child branch, record its SHA as the attempt `tip` in the journal
  before the next Git mutation.", "Add a record commit's SHA to `pending_commits` in the
  journal before the next Git mutation." and one root-action line per action of C-3 → Root actions,
  each naming the action.
- [ ] **AC-11** (REQ-16, REQ-68) [C][H] Given the changed `rules/contract-state-layout.md` and
  `workflows/spec-run.md`, then the first contains the anchored line
  `branch_model: per-leaf | per-composite` and the sentence "A missing `branch_model:` reads as
  `per-leaf` when any block records `branch:`", and the second contains "Never change an existing
  `branch_model:` value." A legacy full-flow fixture with two leaf branches, the second a
  composite child under the legacy model, retains candidate order, open PR readiness and the
  integrated Finalization action plan for explicit `per-leaf` and absent `branch_model:`. Compare
  those outputs with the fixture's existing reader output before implementation.
- [ ] **AC-12** (REQ-41) [C] Given the changed `workflows/spec-run.md`, then it contains "On a
  child branch, commit `test:` before the implementation commit for `red` and `pinned`, make one
  implementation commit for `n-a`, and keep the `pre-TDD task, TDD step skipped` note for a
  legacy in-progress block."
- [ ] **AC-19** (REQ-12) [C] Given the changed workflows, then `workflows/spec-run.md` contains
  "Composite validation runs once per composite tip." and "A composite reaches `reviewed` only
  when every child's latest attempt is `accepted` or `cleaned` and composite validation passed on
  its tip.", and its `## Step 5` section is byte-identical to that section at the delivery's base commit on
  `main` (the commit the delivery's first branch is cut from).
- [ ] **AC-23** (REQ-31, REQ-32) [H][G] Given a disposable registered project and a valid
  journal, when the hook evaluates `git update-ref -d refs/heads/<child> <tip>` for an
  `accepted`, merged, not-checked-out child, then it allows; each single violation of C-4 checks
  1–8 (including `git branch -d` without a Finalization grant, extra flags, a symbolic ref, a wrong
  expected SHA, a duplicate attempt in a second journal, an unusable journal file, different
  merge parents, a protected branch or a checked-out branch) keeps the original ask/deny on
  R22/R23; the replaced default-verifier test passes; and `reconcile`
  returns `none` for an `accepted` attempt whose `cleanup.failure` is set; and [C]
  `workflows/spec-run.md` contains "Set the attempt `cleaned` when the child ref no longer exists
  after the deletion, also after an owner-approved ask; otherwise keep the branch and record the
  reason once." In a textual-only harness without owner approval, the ref stays present,
  `owner-approval-unavailable` is recorded and no deletion command runs.
- [ ] **AC-24** (REQ-34) [C] Given the changed `workflows/restack.md`, then it contains "In a
  `per-composite` task, skip child blocks; collect only composite blocks and top-level leaf
  blocks with `branch:`.", the note text `restack <date>: merge history linearized; child commit
  and merge hashes superseded`, and "Report that the composite's merge commits were
  linearized." [H] With an owner conflict-resolution merge containing content absent from both
  parents, or `rebase.rebaseMerges` or `rebase.forkPoint` enabled, restack's preflight reports
  the offending merge or setting, leaving refs and the replay journal byte-identical.
- [ ] **AC-25** (REQ-36) [H] Given two child branches that conflict textually, when the C-2
  merge, abort and journal update are applied, then the composite tip equals
  `merge.expected_target`, no `MERGE_HEAD` exists, the child branch tip is unchanged, and
  `validate` accepts the journal with stage `conflict` and the conflicting path; and [C] `workflows/spec-run.md` contains
  `blocker: conflict: <child id>: <first conflicting path>`, "After a merge conflict, run `git merge
  --abort`, keep the child branch and stop the run." and the C-2 `Integrate` and `Abort
  conflict` forms verbatim.
- [ ] **AC-26** (REQ-37) [H][C] Given a journal written after a promotion (a composite object
  whose `branch`, `base_branch`, `base_commit` equal the promoted leaf's and whose `tip` is its
  tip), `validate` accepts it and `reconcile` returns no `stop-mismatch`; and [C]
  `workflows/spec-run.md` contains "A leaf promoted to a composite keeps its `branch:`,
  `base_branch:`, `base_commit:` and `commits:` as the composite block's fields, and its children
  start from its current tip." and "Write the composite to the journal before its first child
  starts."
- [ ] **AC-27** (REQ-43) [C] Given the changed `rules/contract-git-commits.md`, then `## Commits` contains
  "Commit pending tracked task records as `chore: update task records` on the child branch
  before switching to its composite branch, and write no tracked task record until the merge
  commit exists.", "Commit them on the composite branch after recording an accepted
  integration and before cutting the next child branch or dispatching composite validation.",
  "Commit them on the composite branch after applying the composite validation deltas." and
  "The switch that cuts the next stack branch makes no record commit."
- [ ] **AC-28** (REQ-44) [C] Given the changed `workflows/spec-run.md`, then it contains
  the REQ-44 stop message verbatim before any branch creation step.
- [ ] **AC-29** (REQ-46) [C] Given the changed files, then `workflows/atomic-execution-tests.md` contains
  "Report the exact command that observed the `red` or `pinned` result." and
  `workflows/spec-run.md` contains `tdd: command — <command>`.
- [ ] **AC-30** (REQ-47) [H] Given a journal where every attempt is `cleaned`,
  `reconcile` returns `none` for all; and [C] Step 8 of `workflows/spec-run.md` contains "Delete the
  composite journal after the Step 8 report when Execution is complete and every attempt is
  `cleaned`, after a record write that empties every `pending_commits` list."
- [ ] **AC-32** (REQ-50, REQ-51) [H][C] Given a journal whose child attempt is `failed` and a
  repository that matches it, `reconcile` returns `none`; given the same journal with one owner
  repair commit on the child branch, a cleared blocker and matching recovery evidence,
  `reconcile` returns `record-tip` and, after the tip is recorded,
  `none`; and [C] `workflows/spec-run.md`
  contains `blocker: <blocked_reason>: <one-line detail>`, "Restart a `failed` or `blocked`
  attempt only after the owner has set `blocker:` to `none`." and the resume rows for
  `needs-work`, `tests-failed`, `blocker` and `uncommitted-work` of the DM-3 resume table.
- [ ] **AC-34** (REQ-16, REQ-51, REQ-43) [C][H] Given the changed `workflows/spec-run.md`, then it contains
  "Run a composite's children one at a time in the stack order.", "Stop the run when a child's
  atomic validation returns NEEDS WORK, its `/atomic-execution-tests` reports `atomic-tests: failed`, or the
  child is blocked." and the four sentences of AC-27, and "The next stack branch starts from the
  composite tip that is pushed." [H] A plan with two ordinary composite children and an
  external prerequisite follows the projected topological order, preserving the Execution
  Strategy tie order. A leaf order `A1 → X → A2` with A1/A2 children of A yields
  `unsupported-stack-order` and selects `per-leaf` for a fresh run. The same projection cycle
  on a recorded `per-composite` stops without ref or journal writes.
- [ ] **AC-36** (REQ-53) [C] Given the changed `workflows/spec-run.md`, then, in a passage
  conditioned on spec 014's `packet` command, it contains `--role implementer`, `--role
  validator`, `--base-commit` and "When `packet` exits non-zero, dispatch without a packet."
- [ ] **AC-37** (REQ-54) [C] Given the changed `workflows/spec-run.md`, then it contains "Only
  when the repair policy is active, run the repair loop on a child's NEEDS WORK; never repair a
  `merged`, `accepted` or `cleaned` attempt; an accepted repair sets the attempt `validated`."
  and "Without the repair policy, NEEDS WORK stops the run."
- [ ] **AC-47** (REQ-64) [H][C] Given a journal whose attempt is `conflict`, a composite block
  `blocker: none` committed by the owner on the composite branch, and a child branch with one
  owner commit that merges the composite tip, when
  `reconcile` runs with the relevant owner-cleared blocker and explicit recovery evidence,
  then it returns `record-tip`. After the child tip is recorded, the next call returns
  `record-composite-tip`. After the composite tip is recorded, the next call returns `none`;
  [C]
  `workflows/spec-run.md` contains "When the owner has cleared `blocker:` after a merge conflict, set the attempt `dispatched`, run atomic
  validation again on the current child tip, then merge again."
- [ ] **AC-48** (REQ-43) [H] Given a disposable repository that tracks `.ai/` with a task
  `state.md`, when two children are driven through the C-2 forms and the REQ-43 record points
  (child records committed before each switch, composite records committed after each accepted
  integration), then no `git switch` or `git merge` is refused or conflicts, each merge changes
  `state.md` on one side only, and the final `state.md` lists each child's commits including its
  record commit and its `merge_commit:`; and given a merge conflict stop instead, the stop's
  `blocker:` is committed (point (d)), `git status --porcelain` is empty after the stop, and a
  switch to the child branch succeeds; and when the owner then commits the cleared `blocker:` on
  the composite branch and merges the composite tip into the child branch, the REQ-64 second
  merge succeeds without a conflict in `state.md`; and after a REQ-51 stop and a resume, the
  point (d) record commit's SHA is listed in the child block's `commits:` and the attempt's
  `pending_commits` is empty. Given an interruption after a tracked state delta but before its
  record commit, resume reports dirty paths and the journal checkpoint without changing them.
  After the owner restores the proven checkpoint or explicitly attests the exact metadata-only
  SHA and paths, resume records the intended data once. An unrelated dirty tracked file stops
  even alongside a task record.
- [ ] **AC-49** (REQ-66) [H][C] Given a `per-composite` task whose composite block records
  `branch:` and whose journal is absent, then `validate` exits 2 with `journal-missing`; and [C]
  `workflows/spec-run.md` contains the REQ-66 stop message verbatim and "Without a journal and
  with no composite started, or after Execution is complete, continue and delete no branch."
- [ ] **AC-50** (REQ-67) [C] Given the changed workflows, then `workflows/spec-run.md` contains "A
  fix sibling runs as the next child; composite validation then runs again on the new composite
  tip."

- [ ] **AC-51** (REQ-08, REQ-34, REQ-68) [H][C] Given a single repository with one top-level
  leaf and one reviewed composite with two accepted children, when Step 7 and the shared
  evidence reader resolve delivery, then the composite and leaf are the only candidates in
  stack order and only their canonical URLs can be promoted. Using the same state and Git
  history, the reader returns the same candidates when both child refs are absent, or when
  one child ref remains after cleanup failed. The composite's recorded first-parent list
  includes both merge commits and its test/implementation commits remain in child records.
  A correct PR base name paired with an unrelated branch-point SHA or with an older on-chain
  SHA that omits a reviewed predecessor product commit fails pre-review. If the only later
  predecessor commit is verified task metadata in `delivery_heads`, the captured base passes.
  A missing merge in the active composite list, a wrong second parent, a changed PR base/head
  or a temporary child in `delivery_heads` prevents ready promotion and Finalization cleanup
  planning. With authorized post-merge evidence, candidate cleanup contains permanent branches
  only. Given a squash-merged predecessor with matching canonical merged evidence and an
  OPEN composite PR retargeted to the integration branch after verified restack, pre-review
  checks the replayed first-parent chain, skips promoting the earlier merged unit and permits
  only the verified OPEN one once fresh composite and task verification exists. An old
  Validation verdict, unrelated product commit, mixed supersession record or bad merged
  receipt blocks promotion. Given completed local replay with the original composite journal
  absent and an already-ready remote PR, `/restack` refuses to push or retarget before current
  verification. Resumed `/spec-run` with owner confirmation reads historical child records,
  writes the separate replay receipts, and leaves completed phase records unchanged. Resumed
  `/restack --allow-pr` then publishes only the verified pending generation with the prior ready
  state when the verified base already matches the ready PR. Declined confirmation, failed review,
  or receipt tied to another base/tip leaves the old ready head and base intact. With a different
  planned base and any ready PR in the batch requiring retarget, `ready-pr-base-change` stops
  before any remote mutation. With a draft in the same case, interrupt after push and before
  retarget. The PR stays draft, and a retry with the remote ref already at the verified tip
  completes the retarget once without another push. A local-only replay that has completed and cleared
  its journal returns `replay-publication-not-authorized` if asked to publish using its local
  receipt alone, preserving remote heads and bases. Post-merge Finalization can verify the new integrated generation
  even after the historical merge objects disappear. An unfinished composite cannot be replayed.
  Given a remotely created matching draft whose URL was not recorded, resumption records that
  URL and opens no duplicate PR.

- [ ] **AC-52** (REQ-12, REQ-13) [H] A tracked product path under `.ai/` and a
  net-reverted active target both enter review. Interrupt after child close and during
  a stopped composite check. Verify receipt reuse, no duplicate merge or child dispatch,
  and refusal on conflicting postimages on both checkpoint routes.
- [ ] **AC-53** (REQ-34, REQ-68) [H] After replay with a different base and deleted
  child refs, only the new binding passes pre-review and Finalization. Substitution
  of historical evidence or changed membership fails before cleanup. After local-only
  journal removal, recover from the marker and record a fresh local binding without
  remote writes. Refuse a mismatched marker.
- [ ] **AC-54** (REQ-68) [H] With testing enabled two hidden children share one PR
  position. Missing or duplicate members and stale prefix proof block publication.
  Disabled testing and legacy candidate selection remain unchanged.

## Traceability

| REQ | AC |
|---|---|
| REQ-03 | AC-02 |
| REQ-06 | AC-04 |
| REQ-07 | AC-04 |
| REQ-08 | AC-05, AC-51 |
| REQ-12 | AC-08, AC-19, AC-52 |
| REQ-13 | AC-09, AC-52 |
| REQ-16 | AC-11, AC-34 |
| REQ-30 | AC-04 |
| REQ-31 | AC-23 |
| REQ-32 | AC-23 |
| REQ-33 | AC-05 |
| REQ-34 | AC-24, AC-51, AC-53 |
| REQ-35 | AC-02 |
| REQ-36 | AC-25 |
| REQ-37 | AC-26 |
| REQ-39 | AC-04, AC-09 |
| REQ-40 | AC-08 |
| REQ-41 | AC-12 |
| REQ-42 | AC-09 |
| REQ-43 | AC-27, AC-34, AC-48 |
| REQ-44 | AC-28 |
| REQ-45 | AC-02 |
| REQ-46 | AC-29 |
| REQ-47 | AC-30 |
| REQ-50 | AC-32 |
| REQ-51 | AC-32, AC-34 |
| REQ-53 | AC-36 |
| REQ-54 | AC-37 |
| REQ-64 | AC-47 |
| REQ-65 | AC-09 |
| REQ-66 | AC-49 |
| REQ-67 | AC-50 |
| REQ-68 | AC-11, AC-51, AC-53, AC-54 |

## Risks

| # | Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| R-2 | Hand-written journal drifts from the schema | Resume stops; deletions ask | Medium | `validate` after every write (when the helper is available); atomic rename (REQ-42); hook treats unusable journals as no exception |
| R-3 | The journal is forged or edited to pass the hook | A non-integrated branch could be deleted | Low | Outside the threat model as for the restack journal (`harness/claude/capabilities.md` X8); check 7 still requires reachability of the merge commit, so only fully integrated tips are deletable |
| R-4 | Post-merge checks are too narrow to catch a semantic interface break | Integration defect reaches composite validation | Medium | Composite validation on the final tree (REQ-12); spec 017 may widen the check set later |
| R-5 | `/restack` linearizes composite merge history | Reviewers lose the merge structure after a restack | Medium when predecessors are squash-merged | Reported (REQ-34); per-child test-first order survives (observed 2026-11-13, see Assumptions A-14); Q-02 |
| R-6 | Changing `tests/git-rails.sh` and `scripts/validate-contracts.sh:5934-5935` disturbs the pinned source-guard inventory | Validator fails until re-pinned | High | Follow `tests/fixtures/validator-runtime/README.md` re-pin procedure in the same change; add no new test program under `tests/`; new or changed `.py`/`.sh` files among the spec 012 golden fixtures listed in this spec's C-5 are re-pinned by the same procedure |
| R-8 | The shipped SA-10 checker recognizes a predecessor merge as a child base but misses a tracked task-record commit between siblings (`scripts/golden_semantics.py:978-997`) | The tracked-state sequential fixture fails | High once implemented | Verify the tracked-state extension and keep the legacy fixture per C-5 and AC-11. |

## Assumptions

- A-03 | Does the per-composite model apply at N = 1 | Resolved: yes, for new sequential, single-repository `/spec-run` tasks | Source: ADR-0009 Decision 4 and C-1 | Reversible: yes
- A-04 | How legacy tasks are recognised | Resolved: `branch_model:` field written at Step 3; absent field with any recorded `branch:` reads as `per-leaf` | Source: P3 additive contracts (`.ai/principles/architecture.md`); original REQ-16 | Reversible: yes
- A-05 | Where child work happens at N = 1 | Resolved: on the child branch checked out in the root worktree, no worktree | Source: the sequential branch model | Reversible: yes
- A-07 | Merge then check, or check then commit | Resolved: commit-first `--no-ff` merge, then post-merge checks, with distinct `merged` and `accepted` stages | Source: original §9.3 permits this with distinct journal stages; smallest reversible choice (no `--no-commit` intermediate state to recover) | Reversible: yes
- A-08 | Merge commit message | Resolved: `Merge branch '<child-branch>' into <composite-branch>` | Source: git's standard merge message shape; branch names are permitted content (`rules/contract-git-flow.md:149-150`); best practice | Reversible: yes
- A-09 | Which post-merge checks run | Resolved: the recorded test command of every accepted child plus the merged child | Source: original §9.3 step 7 ("affected deterministic checks"); smallest deterministic set until spec 017 | Reversible: yes
- A-28 | Check receipts on merged results | Resolved: the REQ-03 post-merge commands always run and never consult a receipt. Once spec 017 is delivered, its receipts are bound to content and worktree root, never to branch names or commits; a receipt from a child worktree is never reused for the merged composite tree (the worktree root is one of 017's inputs), and only the checks of the REQ-12 composite review, run in the root worktree, may reuse a receipt, when 017's reuse conditions hold (017 REQ-05); that review always runs at scope `full-integration` (017 REQ-15) | Source: spec 017 REQ-05, REQ-15 | Reversible: yes
- A-11 | Deletion form | Resolved: only `git update-ref -d refs/heads/<b> <sha>` | Source: completed spec 007 §8.7 | Reversible: yes
- A-12 | Deterministic decisions and their tests | Resolved: an optional stdlib helper `$ORCHESTRAIL_HOME/scripts/composite_run.py`, located like the logging helper; when the helper is unavailable the root applies the `reconcile` table itself, so the sequential path needs no helper | Source: README gates G4/G5/G6 (`.ai/specs/README.md` → "Shared acceptance gates"); ADR-0001 implications (a run-time script needs its own ADR) | Reversible: yes
- A-13 | Where new tests live | Resolved: standalone `scripts/check-composite-branch-model.sh` and `scripts/check-composite-run.py`; no new test program under `tests/` (the spec 012 golden reference and case entry listed in this spec's C-5 are fixtures, re-pinned per `tests/fixtures/validator-runtime/README.md` → "Maintaining the nested source guard" (steps 1–5) when they hold `.py`/`.sh` files); one existing test in `tests/git-rails.sh` replaced | Source: ADR-0019 Decision 3 (`.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-80`); source-guard README | Reversible: yes
- A-14 | `/restack` and merge commits | Resolved: keep the verified replay form; merge commits are linearized and reported | Source: `workflows/restack.md:96-104` exact form; disposable-repository observation on 2026-11-13 (git 2.53.0): `git rebase --onto` of a branch with two `--no-ff` merges replayed `test: a`, `feat: a`, `test: b`, `feat: b` in order and dropped the merges | Reversible: yes
- A-18 | Dependence on specs 014, 015, 017, 019 not yet delivered | Resolved: before each is delivered, workers bootstrap context themselves (existing rule), deltas use the existing report route, checks are those of REQ-03, and no repair attempt is made (NEEDS WORK stops per REQ-51). Once delivered: 014 → the root builds packets per REQ-53 (014 C-8); 017 → receipts per A-28; 019 → repair per REQ-54 when its policy is passed | Source: README prerequisites row for 024 (`.ai/specs/README.md` → "Dependency order"); G4 conservative path; peer contracts named | Reversible: yes
- A-19 | Telemetry | Resolved: no new run-log fields and no measurement in this spec | Source: spec 003/05 own the run-log contract; P9 (durations never model-written) | Reversible: yes
- A-21 | `/restack` classification of a composite branch | Resolved: unchanged; `git cherry` lists no merge commits, so the own range classifies by its child commits | Source: disposable-repository observation on 2026-11-13 (git 2.53.0): after squash-merging a composite branch with one `--no-ff` merge, `git cherry -v main <tip> <base>` printed only `- … test: a` | Reversible: yes
- A-24 | Commits of tracked task records | Resolved: as `chore: update task records` at the four REQ-43 triggers; otherwise with the root's next commit (existing rule) | Source: `rules/contract-git-flow.md:156-165`; `workflows/spec-run.md:110-126` (dirty tracked bookkeeping stops a resume) | Reversible: yes
- A-25 | Remedy after `check-failed`, NEEDS WORK or a block | Resolved: the run stops; the owner fixes the cause and clears `blocker:`; the resumed run reruns the checks (REQ-45) or continues the attempt (REQ-50) | Source: `workflows/spec-run.md:392-394` (NEEDS WORK stops the run; branch and commits stay) | Reversible: yes
- A-30 | Merge conflict when the effective limit is 1 (added 2026-11-16 at the split) | Resolved: abort, record stage `conflict`, set the composite block `blocker:`, stop the run; the owner resolves the cause and clears `blocker:` as A-25 describes. At an effective limit of 1 the child branch starts at the composite tip and no sibling merges in between, so a conflict means the composite branch changed outside the run | Source: original §10 (preserve work, never resolve a conflict automatically); A-25 remedy; smallest reversible choice | Reversible: yes
- A-31 | Resolving a conflict at an effective limit of 1 (2026-11-16) | Resolved: the owner resolves by commits on the child branch; the attempt is revalidated on its new tip before the merge is retried | Source: original §10 (preserve work, never resolve automatically); REQ-50 restart pattern | Reversible: yes
- A-32 | Write order of tracked task records (2026-11-16) | Resolved: four record-commit points (point (d) for stops; the owner commits a cleared `blocker:`) and no tracked write between the child's record commit and the merge, so the merge changes `state.md` on one side only | Source: git refuses a switch that would overwrite a modified tracked file and a two-sided change conflicts; `rules/contract-git-flow.md:156-165` | Reversible: yes
- A-33 | Resume without a journal (2026-11-16) | Resolved: stop when a composite branch exists and Execution is incomplete; continue without deleting branches otherwise | Source: REQ-47 deletes the journal after Execution; smallest conservative choice | Reversible: yes
- A-34 | Hook ask on a deletion (2026-11-16) | Resolved: the root pre-checks C-4 and judges the outcome by whether the ref still exists, so an owner-approved ask counts as done | Source: `rules/contract-git-flow.md:257` (owner approval); the hook's ask is a permission prompt | Reversible: yes
- A-20 | Composite validation trigger | Resolved: `/atomic-validation-close` returns `composite-ready`; the root dispatches a fresh validation agent | Source: original REQ-12 and §9.4; `rules/contract-orchestration.md:115` already routes its writes through the root | Reversible: yes

- A-35 | Current workflow and rule names | Resolved: target only the canonical files from completed 011 and the delivered migration map | Source: C-5 | Reversible: yes
- A-36 | Coexistence with parallel admission and multi-repository delivery | Resolved: this model is sequential and single-repository. The recorded per-leaf path and existing repository routing remain available; spec 027 owns parallel admission and its Git paths | Source: `workflows/spec-run.md:39-70`; spec 027 C-1 and implementation plan C | Reversible: yes
- A-37 | Which records own a delivery ref and PR | Resolved: a permanent stack unit owns its commits and canonical PR URL. A child block owns the historical merge evidence, with no ref lookup after cleanup | Source: `workflows/spec-run.md:401-407`, `:454-484`; `scripts/finalization_evidence.py:721-800`, `:978-1025` | Reversible: yes
- A-38 | Verified replay and missing child objects | Resolved: restack only after Execution completes, preserving old child fields as historical and validating the active first-parent history and existing PR evidence | Source: REQ-34; `workflows/restack.md:136-166`; `scripts/finalization_evidence.py:1183-1187` | Reversible: yes
- A-39 | Golden fixture with tracked task records | Resolved: extend the sequential structural checks to accept the sole-parent REQ-43 record commit between accepted siblings; rebuild and accept the reference in its supported runner | Source: completed spec 012 SA-10/SA-11 and C-5 | Reversible: yes
- A-40 | Sequential ownership and ref races | Resolved: one Orchestrator owns the task and root worktree; refuse observed conflicting Git state and use a full-SHA compare-and-delete for cleanup | Source: `.ai/principles/architecture.md:33-39`; ADR-0004; C-1 and C-4 | Reversible: yes
- A-41 | A child has no unique commit or its merge command fails | Resolved: stop and preserve its ref for owner resolution; a successful sequential child contributes a verified two-parent merge | Source: REQ-07, C-2 and ADR-0009 D4 | Reversible: yes
- A-42 | Dependencies cross a composite boundary | Resolved: topologically sort the projected delivery units and each child graph; use the fresh per-leaf fallback for a projection-only cycle and preserve the recorded model on resume | Source: `workflows/spec-run.md:222-227`, spec 027 C-1/C-2 | Reversible: yes
- A-43 | Interrupted record writes and reviewed-tree identity | Resolved: bind commits to durable intents, checks to exact Git trees, and interrupted dirty records to the existing owner clean-tree gate | Source: `workflows/spec-run.md:110-126`, `:454-484`; C-1 and C-3 | Reversible: yes
- A-44 | A replay may lose merge-derived content or retarget the pending stack | Resolved: refuse unsupported merge histories/settings, verify omitted predecessors, and require current ready evidence for replayed pending units | Source: `workflows/restack.md:96-104`, `:115-134`, `:168-178`; C-6 | Reversible: yes
- A-45 | A completed replay no longer has child execution state and can already have ready PRs | Resolved: run owner-confirmed replay verification against historical child records and pin results outside delivery commits before any new remote head | Source: `workflows/composite-validation.md:41-49`, `workflows/validation.md:68-70`, `workflows/validation-finalize.md:53-64`; C-6.4 | Reversible: yes
- A-46 | A test command can mutate the checkout without moving its ref | Resolved: check the tracked index and worktree around every command and keep a failed checkpoint if either changes | Source: C-3; existing tracked clean gate `workflows/spec-run.md:110-126` | Reversible: yes
- A-47 | An older base omits reviewed work, or a replay lacks a coherent remote head/base operation | Resolved: require the reviewed predecessor generation, treat completed local-only replay as local evidence, and stop before changing any ready PR that needs retargeting | Source: C-6; `workflows/restack.md:39-41`, `:168-178` | Reversible: yes

- A-60 | Current routes | Resolved: preserve shipped checkpoint, subject, packet and delivery rules with permanent-unit selection per C-6.6–8. | Source: current baseline map and accepted delivery contracts | Reversible: yes

## Decisions

- D-02 | A child branch name that collides with an existing branch the journal does not own stops preflight; collisions between two children's slugs are refined from their Goals | Overrides: none (original §8.1 named both remedies; `rules/contract-git-flow.md:30-31`, `:69-71` decide which applies where) | Rationale: an existing unowned branch is never reused | Follow-up: none

## Clarifications

### Session 2026-11-13

- N/A — auto mode; no question was asked. Every resolved gap is recorded under Assumptions.

### Session 2026-11-16

- N/A — autonomous refinement after the split; no question was asked. Resolved gaps are
  A-30–A-34 and the new requirements REQ-64–REQ-67.

### Session 2026-12-02

- N/A — autonomous refinement. Canonical naming, sequential ownership, delivery evidence and
  the golden fixture are resolved in A-35–A-47.

### Session 2026-12-21

Owner scheduled sequential delivery. Current contract owners supersede historical
file locations. Parallel scheduling remains separate.

## Open Questions

- **Q-02 (non-blocker)** | Should `/restack` preserve composite merge commits
  (`--rebase-merges`)? This would change the hook's exact replay form
  (`workflows/restack.md:96-104`) and the replay verifier. C-6 uses verified linear replay for
  supported histories and blocks unsupported histories before mutation. Impact: replay options for
  composites that include merge-only changes.

## Notes

### Constraints

- Every git write is a separate Bash call (policy, C-2).
- No pipeline identifier reaches branch names, commits or PR text (`rules/contract-git-flow.md:129-154`);
  the journal lives in the git common directory and is never committed.
- `.ai/` tracking policy is unchanged; untracked consumer state is never staged
  (`rules/contract-git-flow.md:156-165`).
- Contract changes follow `.ai/principles/coding.md → Changing a contract`: failing check first,
  canonical definition, readers, ADR.
- The validator's check inventory is not extended: `scripts/validate-contracts.sh` changes only
  the literals of existing checks listed in C-5, each through a 011 DM-9 `contract_changes` entry
  (011 REQ-69); follow the re-pin procedure in
  `tests/fixtures/validator-runtime/README.md`, and run the inventory oracle. The replaced `tests/git-rails.sh` test name appears only in
  `tests/git-rails.sh`, not in the source inventory or the source-guard exceptions (checked at
  `e3ba41a`).

### Implementation hints (nonbinding)

- Reuse the restack journal reader in `hooks/git_rails.py` (strict JSON, size and name rules,
  `JOURNAL_DIRECTORY` pattern at `hooks/git_rails.py:2403`) for the composite journal, with a second directory
  constant; share one fixture set between the hook verifier and `composite_run.py validate`.
- `model_plan.py` already parses `plan.md` tables (`scripts/model_plan.py`); the helper can
  follow its table parsing approach.

### Related specification contracts

- Completed spec 012 REQ-51 and SA-10/SA-11 supply the structural-check contract. C-5 updates
  the delivered checker and reference for the sequential branch-ancestry facts:
  1. *Stack entries.* Top-level leaves and composites (a composite counts as one entry, its
     children do not) form the stack in plan order: the first entry's `base_branch` is the seed
     branch; each later entry's `base_branch` is the previous entry's `branch`, and its
     `base_commit` is that branch's tip when the entry was created (for a composite predecessor,
     the composite tip after composite validation, including the REQ-43 record commit when one
     is made).
  2. *Children.* A child block's `base_branch` is its composite's `branch`. Its `base_commit` is
     the composite tip when its latest attempt started. The first child started has the
     composite's start tip as `base_commit`: that is the composite's own `base_commit` when
     nothing was committed on the composite branch before, as for the `composite`/`spec-run`
     case spec 012 exercises (no promotion), and the promoted leaf's current tip, a descendant
     of the composite's `base_commit`, after a promotion (REQ-37). Every later child's
     `base_commit` equals the previous child's `merge_commit` when the repository does not track
     `.ai/` (the consumer default, ADR-0012); where it does, it is the REQ-43 point (b) record
     commit whose only parent is that `merge_commit`. The shipped SA-10 compares the later base
     to a previous merge SHA (`scripts/golden_semantics.py:943-1015`); its tracked-state
     fixture and verifier are in scope for C-5. The archived spec remains historical.
  3. *Merges.* Each accepted child has `merge_commit` with first parent = the composite tip
     before the merge and second parent = the child attempt's tip; every `merge_commit` is an
     ancestor of the composite branch tip; merge subjects are `Merge branch '<child-branch>'
     into <composite-branch>` and contain no `T-` identifier.
  4. *Chains (SA-11).* For a dependency chain inside one composite, the later child's
     `base_commit` descends from the earlier child's `merge_commit`; across
     stack entries fact 1 applies.
  Child blocks record `pr: none` and child branches are normally deleted after acceptance, so a
  child's `branch:` may name a branch that no longer exists.
- Spec 019: its repair policy is wired by REQ-54.
- Spec 014: none — wired by REQ-53.
- Completed spec 011 DM-9/REQ-69 supplies the reviewed inventory amendment mechanism for C-5.
- Spec 027 consumes the sequential baseline when available and owns its own journal,
  admission, Git/checkout integration and proof gates. Its parallel delivery stack and
  check-only behavior remain in its own contract.

### Change Log

#### 2026-11-16 — composite branch model specified

Historical source and review details are preserved in Git history.

#### 2026-12-21 — Refresh contract routing, stopped reviews, replay bindings and testing membership

## Readiness Checklist

| # | Check | Result |
|---|---|---|
| 1 | Goal | PASS — One paragraph states the sequential composite branch, verified integration, recovery and delivery outcome. |
| 2 | Out of scope | PASS — Parallel admission, multi-repository changes, temporary child publication, owner merges and deployment are explicitly excluded. |
| 3 | Requirements | PASS — Thirty-three stable EARS requirements identify the applicable actors, conditions and outcomes. |
| 4 | Traceability | PASS — Every requirement and acceptance criterion maps in both directions. |
| 5 | Acceptance criteria | PASS — Twenty-eight criteria use observable Git and reader outcomes or exact instruction checks. |
| 6 | Non-functional requirements | PASS — Identical-input output, hook budgets, logging fallback and legacy behavior have verification, and performance targets are explicitly inapplicable. |
| 7 | Data and contracts | PASS — DM-1–DM-3 and C-1–C-6 define the durable fields, journal checkpoints, verifier inputs and delivery evidence. |
| 8 | Edge and failure cases | PASS — Empty or cyclic plans, stale refs, dirty or interrupted runs, missing verification and publication retry have specified outcomes. Same-task concurrent writers are outside the sequential contract. |
| 9 | Ambiguity | PASS — The assumptions and decision record resolve the material choices and identify their sources. |
| 10 | Blockers | PASS — Q-02 concerns optional future merge-preserving replay. The current eligible replay and refusal behavior are defined. |
| 11 | Existing-code evidence | PASS — Current Git, workflow and Finalization behavior is cited at verified paths and lines. Archived migration and golden-suite contracts have separate provenance. |
| 12 | Terminology | PASS — Composite, child, stack, validation and delivery records match the domain and current canonical rules. |
| 13 | Implementation size | PASS — The work fits seven slices covering state and ordering, journal and integration, Git rails, workflow wiring, replay, delivery readers and regression fixtures. |
| 14 | Independent review | PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none. |

**Verdict: READY FOR DEVELOPMENT.** Owner scheduled delivery on 2026-12-21.
