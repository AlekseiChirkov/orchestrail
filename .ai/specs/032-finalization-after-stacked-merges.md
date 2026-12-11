# 032. Finalization after stacked per-pull-request merges

## Source

- **Defect record (input file):** `.ai/tasks/completed/fix-02-finalization-stacked-merge-heads/state.md`,
  written 2026-12-05 after `/phase-finalize` of the test suite optimization task blocked on the
  owner's request "complete the finalization". Its key statements, quoted:
  - description: "the finalization inspection rejects a stacked delivery that was merged one pull
    request at a time into each base branch (asynchronous merge per pull request, top-down). Each
    lower pull request's head becomes the merge commit of the pull request above it, so the live
    head no longer equals the recorded branch tip; before the merged remote stack branches are
    deleted, each remote branch also points at that merge commit."
  - expected: "a merged pull request whose head is reached from the recorded tip only through
    merge commits that bring in other recorded stack candidates, and which is an ancestor of the
    integration tip, is accepted as delivered without rewriting the original `commits:` and `pr`
    fields; the same holds for a remote branch left at such a merge commit".
  - observed: `pr-head-mismatch: https://github.com/AlekseiChirkov/orchestrail/pull/230: headRefOid
    15b6fe370e4610622614d66988092e550606a4c3 differs from recorded commits/delivery_heads
    57ced1d6b356863f13c6c3f50ee9a9373050e178`; before the remote deletion, `remote-tip-changed:
    Remote refs/heads/feat/test-set-definition has unrelated work`.
- **Owner decision, 2026-12-05 (relayed by the orchestrating session):** "Option 1, do the full
  cycle; now write only the spec" — a proper change of the finalization helper rather than a
  manual workaround; this document is the specification only.
- **Orchestrator brief, same date:** keep every existing safety property; accept a pull request
  head or remote tip only when it is reached from the recorded tip through merge commits that
  bring in other recorded candidates of the same task and repository, the pull request is merged
  and the head is an ancestor of the integration tip; define deletion leases, recovery and
  reporting for such a tip; keep the existing refusal codes for everything else; cover the listed
  edge cases; make every criterion testable with local fixture repositories and fake pull request
  receipts in the existing suites.
- **Mode:** `/spec-draft --auto-mode`, 2026-12-05.

## Context & Problem

### How the defect arises

The stack contract leaves the merge strategy and its timing to the human
(`rules/contract-git-branches.md:84-87`). When a stack is merged top-down with hosted merge
commits, each pull request is merged into its own base branch first, so every lower branch,
and the hosted head of its pull request, moves to the merge commit of the pull request above
it before the lower pull request itself is merged.

Verified on this repository on 2026-12-05 with `git log` and `git rev-list`:

- Pull request #230 (`feat/test-set-definition`) has the recorded tip `57ced1d` (task state
  `.ai/tasks/todo/task-029-test-suite-optimization/state.md:117`). Its hosted head `15b6fe3` is
  "Merge pull request #231 from AlekseiChirkov/feat/test-unit-bootstrap" with parents `57ced1d`
  and `c9594f6`; `c9594f6` is in turn the merge of #232, and so on up the stack. Main `fa1ecbc`
  has parents `9ed114f` and `15b6fe3`, so `15b6fe3` is an ancestor of the integration tip.
- The commits reachable from `15b6fe3` but neither from `57ced1d` nor from any other recorded
  original tip of the task (every `commits:` entry of the task state plus the bound delivery head
  `1bd1771`) are exactly 22 commits, all with two parents, and zero commits with one parent.
- One recorded commit of the stack, `a286775` ("merge: integrate main into the test suite
  optimization stack", recorded in the `commits:` field at task state line 942 and explained at
  line 66), is itself a merge of the integration branch into the stack. The history it brings in
  is therefore part of the recorded history, not unrecorded work, although its individual commits
  are not listed in any `commits:` field.
- One merge in that set (`c409fd2`, the merge of #258) has as first parent `59ad633`, the tip of
  `docs/test-suite-acceptance`, a branch that is not a recorded candidate (task state line 886,
  line 900 records it only as the base of `fix/controller-read-bound`).

### Where the helper and the hook refuse

- `check_pr_head` requires the receipt's `head_ref` (hosted `headRefName`) to equal the branch
  and its `head_sha` (hosted `headRefOid`) to equal the candidate's original tip (`scripts/finalization_evidence.py:1570-1574`). `assess` applies it to
  every actual pull request receipt whenever a Final Verification record exists
  (`scripts/finalization_evidence.py:1732-1734`), which yields `pr-head-mismatch`.
- `assess` takes the live remote tip as the expected remote tip when no journal exists and
  refuses unless it equals the original tip (`scripts/finalization_evidence.py:1704-1715`), which
  yields `remote-tip-changed` with the reason "has unrelated work". With a journal, the
  journal's `expected_remote_tip` is binding (`scripts/finalization_evidence.py:1706-1714`).
- The integration proof is ancestry of every original commit; only when that fails is
  `verify_merged_pull` used, which also requires an exact head
  (`scripts/finalization_evidence.py:1077-1083`, `:1735-1742`).
- The remote deletion action leases the expected remote tip
  (`scripts/finalization_evidence.py:1765-1768`).
- The git-rails hook accepts a planned remote deletion only when the candidate's
  `expected_remote_tip` equals its original tip and the planned action's `expected_tip` equals the
  original tip (`hooks/git_rails.py:3407-3417`); its pull request path also requires an exact head
  (`hooks/git_rails.py:3302-3308`).
- Recovery packs contain the closure of the candidates' original tips only
  (`scripts/finalization_recovery.py:29-41`), and the hook binds exactly those tips
  (`hooks/git_rails.py:3369-3373`).
- Pre-review, which runs before merging, requires each pull request to be `OPEN` with the exact
  head and the remote branch at the exact tip (`scripts/finalization_evidence.py:1609-1614`).

### Consequence

A stacked delivery merged one pull request at a time with merge commits can never be finalized:
the recorded `commits:` and `pr` fields must not be rewritten (original Git audit-field ownership
stays with `/spec-run` and `/restack`, `rules/contract-git-finalization.md:31`; ADR-0025
Consequences keep original Git records unchanged), and the hosted head of a merged pull request
can no longer change. The test suite optimization task is deferred for exactly this reason
(`.ai/memory/state.md:25`).

## Goal

Post-merge finalization of a stacked delivery that was merged one pull request at a time with
merge commits currently refuses every lower branch, because the hosted pull request head and the
remote branch point at the merge commit of the pull request above instead of the recorded tip.
After this change the finalization helper accepts such a head when it is a stack-merge head — it
is reached from the recorded tip only through two-parent merge commits that bring in other
recorded candidates of the same task and repository, it adds no unrecorded single-parent commit,
the pull request is merged, and the head is integrated — reports it, plans the remote deletion
with a lease on the observed merge commit, and the git-rails hook independently verifies that
lease, while the original audit fields, the recovery packs and every other refusal stay as they
are.

## Scope

1. A canonical stack-merge rule (C-1) evaluated by the finalization helper for advanced pull
   request heads and advanced remote tips during post-merge assessment.
2. Acceptance of a stack-merge pull request head in the post-merge head check, with the existing
   `pr-head-mismatch` refusal otherwise.
3. Acceptance of a stack-merge remote tip as the expected remote tip at first observation, with
   the existing `remote-tip-changed` refusal otherwise.
4. A remote deletion plan leasing the observed stack-merge tip; local deletion, recovery packs and
   recovery commands unchanged.
5. A new additive candidate field `stack_merge_heads` reporting every accepted stack-merge head.
6. Independent verification of a stack-merge remote deletion lease by the git-rails hook.
7. Documentation: the canonical Git policy rule, the helper header, a decision record and the
   architecture snapshot.
8. Tests in the existing standalone finalization suites, written first.

## Out of Scope

- Squash-merged or rebase-merged stack branches, whose heads contain rewritten single-parent
  commits; they stay refused as unrecorded work (the existing exact-head pull request path for
  squash integration is unchanged).
- A lower branch fast-forwarded to an upper branch without a merge commit.
- Merge commits with more than two parents (octopus merges).
- A local branch that was moved to a merge commit; `branch-tip-changed` stays
  (`scripts/finalization_evidence.py:1548-1551`).
- Any change to pre-review (`scripts/finalization_evidence.py:1577-1626`).
- Verifying the content of merge commits (for example a conflict resolution inside a merge).
- Rewriting or supplementing the recorded `commits:`, `base_commit:`, `pr:` or `delivery_heads`
  data, and changing a journal's already bound `expected_remote_tip`.
- New refusal codes, new CLI subcommands or options, new hosted-service reads, network reads in
  the hook.
- Any change to the frozen inventory of `scripts/validate-contracts.sh`.
- Running the finalization of the test suite optimization task itself; that is a separate owner
  invocation after this change is delivered.

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| Owner | Invokes `/finalization`; approves or rejects hook asks; merges pull requests on the hosting service. |
| Finalization helper (`scripts/phase-finalize.py` with `scripts/finalization_evidence.py`) | Reads task state, local Git and pull request receipts; applies C-1; returns plans and journals. Never mutates project Git state (`scripts/phase-finalize.py:4-6`). |
| Git-rails hook (`hooks/git_rails.py`) | Decides the planned deletion commands from the bound journal and local read-only Git only; never trusts a receipt alone (`rules/contract-git-finalization.md:16-24`). |
| Hosting service | Source of pull request receipts: `gh pr view` or the public REST read in production (`scripts/finalization_evidence.py:1014-1029`), controlled fixture receipts in tests (`scripts/finalization_evidence.py:1038-1043`). |
| Test suites | `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py`, run by the test runner and the sync preflight (`scripts/sync.sh:69-72`). |

## Terminology

| Term | Definition | Source |
|---|---|---|
| Candidate | One recorded delivery branch of the task in one repository, with its merged member records. | `scripts/finalization_evidence.py:1315-1354` (existing) |
| Original tip | The candidate's last recorded commit, or its bound delivery head when one exists. | `scripts/finalization_evidence.py:1335`, `:1352`, `:1540-1547` (existing) |
| Integration tip | The integration commit the assessment uses: the advertised remote integration tip when a fast-forward refresh is planned, otherwise the local integration branch tip. In the hook: the journal's `integration.tip`, which must equal the local integration branch. | `scripts/finalization_evidence.py:1658-1691`, `:1696`; `hooks/git_rails.py:3377-3380` (existing) |
| Receipt `head_ref`, `head_sha`, `state` | The helper's names for the hosted `headRefName`, `headRefOid` and pull request state; controlled fixture receipts use the same names. | `scripts/finalization_evidence.py:1064-1069`; `scripts/check-phase-finalize.py:941` (existing) |
| Other recorded tips (of a candidate) | The original tips of all other candidates of the same task in the same repository. Withdrawn fix leaves are not candidates and contribute no tip (`scripts/finalization_evidence.py:1478-1488`). | New |
| Advanced head | A receipt `head_sha`, a live remote branch tip, or a journal-bound `expected_remote_tip` of a candidate that differs from the candidate's original tip. | New |
| Chain merge | A commit on the first-parent path from an advanced head down to, but excluding, the original tip. | New |
| Unrecorded commit | A commit reachable from an advanced head but neither from the candidate's original tip nor from any of its other recorded tips. | New |
| Stack-merge head | An advanced head that satisfies every applicable condition of C-1. | New |
| Stack-merge tip | A remote tip or a journal-bound `expected_remote_tip` that is a stack-merge head. | New |
| Bring in | A merge M brings in candidate X when M's second parent is X's original tip or descends from it, and X's original tip is not an ancestor of M's first parent. | New |

"Stack-merge" is always hyphenated. The phrase "unrelated work" keeps its existing meaning (a
remote tip that is neither the original tip nor a stack-merge head) and is never used for a
stack-merge head. "Head" without qualification means the advanced head under evaluation.

## Requirements

### Stack-merge rule

- **REQ-01** THE finalization helper SHALL evaluate an advanced head against C-1 using only
  local read-only Git reads through its existing read allowlist
  (`scripts/finalization_evidence.py:55-68`), the candidate's original tip, the other recorded
  tips and the integration tip.
- **REQ-02** THE finalization helper SHALL compute the other recorded tips from the candidates of
  the same repository entry only, so that a candidate of another repository of a
  multi-repository run never satisfies C-1 conditions 4 or 5.
- **REQ-22** WHEN an advanced head fails C-1, THE finalization helper SHALL name only the first
  failed condition in C-1 order, using its C-2 phrase.

### Pull request heads

- **REQ-03** WHILE a Final Verification record exists, WHEN post-merge assessment checks a pull
  request receipt whose `head_ref` equals the candidate's branch and whose `head_sha` differs
  from the candidate's original tip, THE finalization helper SHALL accept the receipt if its state
  is `MERGED` and `head_sha` is a stack-merge head of the candidate.
- **REQ-04** IF a receipt checked under REQ-03 is not `MERGED` or its `head_sha` fails C-1,
  THEN THE finalization helper SHALL refuse with `pr-head-mismatch` and a reason that keeps the
  existing text (`scripts/finalization_evidence.py:1573-1574`) followed by `; ` and the C-2 phrase
  of the first failed condition.
- **REQ-05** WHILE no Final Verification record exists, THE finalization helper SHALL leave pull
  request heads unchecked as today (`scripts/finalization_evidence.py:1732`) and SHALL add no
  pull request entry to `stack_merge_heads`.
- **REQ-06** WHEN pre-review runs, THE finalization helper SHALL keep requiring an `OPEN` pull
  request whose `head_sha` equals the original tip and a remote branch at the original tip,
  without applying C-1.

### Remote tips

- **REQ-07** WHEN post-merge assessment without a journal binding for the candidate observes a
  live remote branch tip that differs from the original tip, THE finalization helper SHALL use
  that tip as the candidate's `expected_remote_tip` only if it is a stack-merge head.
- **REQ-08** IF a remote tip observed under REQ-07 fails C-1, THEN THE finalization helper SHALL
  refuse with `remote-tip-changed` and the reason `Remote <ref> has unrelated work` followed by
  `; ` and the C-2 phrase of the first failed condition.
- **REQ-09** WHILE a journal binds the candidate's `expected_remote_tip`, THE finalization helper
  SHALL keep that binding and refuse with `remote-tip-changed` when the live remote tip is present
  and differs from it, whether or not the live tip would satisfy C-1.
- **REQ-21** WHILE a journal binds an `expected_remote_tip` that differs from the candidate's
  original tip, WHEN the live remote tip equals that binding or is absent, THE finalization helper
  SHALL keep the binding if it satisfies C-1 conditions 2 to 6 at this assessment, and otherwise
  SHALL refuse with `remote-tip-changed` and the reason of REQ-08. (This replaces, for that case
  only, the existing refusal at `scripts/finalization_evidence.py:1715`, which every command after
  `prepare` reaches through `assess`, `scripts/phase-finalize.py:614`, `:633`.)

### Plan, recovery and records

- **REQ-10** WHEN a candidate's `expected_remote_tip` is a stack-merge tip, THE finalization
  helper SHALL plan its remote deletion action with `expected_tip` equal to `expected_remote_tip`
  and the command
  `git -C <repository> push --force-with-lease=refs/heads/<branch>:<expected_remote_tip> origin :refs/heads/<branch>`.
- **REQ-23** THE finalization helper SHALL keep each candidate's `expected_tip`, local deletion
  action and `recovery_command` at the candidate's original tip, whatever its
  `expected_remote_tip` is.
- **REQ-11** THE finalization helper SHALL build recovery plans and verify recovery packs from the
  candidates' original tips only, so that a stack-merge head never changes a
  `recovery_actions[]` entry's `tips`, `stdin` or `branch_recovery_commands`, or a verified
  `recovery[]` record.
- **REQ-12** THE finalization helper SHALL add to every candidate of a post-merge assessment the
  field `stack_merge_heads` (DM-1), with one entry per accepted stack-merge head and an empty list
  when there is none.
- **REQ-24** THE finalization helper SHALL determine `integration_method` by the existing rule
  (`scripts/finalization_evidence.py:1735-1742`) for candidates with stack-merge heads.
- **REQ-13** THE finalization helper SHALL derive `original_tip`, `original_commits`,
  `expected_tip` and `pr` of every candidate from the recorded state and bound delivery heads
  only.
- **REQ-25** THE finalization helper SHALL NOT write a recorded `commits:`, `base_commit:` or
  `pr:` field.

### Hook

- **REQ-14** WHEN the git-rails hook evaluates the exact planned remote deletion of a candidate
  whose bound `expected_remote_tip` differs from its original tip, THE hook SHALL count the
  finalization exception for that command only if it independently establishes C-1 conditions 2
  to 6 for `expected_remote_tip` from the journal's candidates of the same repository and local
  read-only Git, with the journal's `integration.tip` as the integration tip, and the planned
  action's `expected_tip` and the command's lease both equal `expected_remote_tip`.
- **REQ-15** IF any condition of REQ-14 fails or a required Git read fails or times out, THEN THE
  hook SHALL grant no finalization exception, leaving the command to the existing ask or deny
  decision.
- **REQ-16** THE hook SHALL NOT read `stack_merge_heads`, pull request receipts or any other
  journal classification as evidence for REQ-14.
- **REQ-17** THE hook SHALL keep its existing decisions for local deletions and for remote
  deletions whose `expected_remote_tip` equals the original tip.
- **REQ-28** WHEN the hook evaluates the finalization exception for one remote deletion command,
  THE hook SHALL evaluate C-1 only for the candidate whose planned command equals the invocation,
  with at most 4 + N added Git reads per evaluation, where N is the number of chain merges of that
  candidate's `expected_remote_tip`. One push decision evaluates the exception twice, through
  `check_push_delete` (`hooks/git_rails.py:2867`) and `check_push_lease` (`:2890`), both in
  `PUSH_ASKS` (`:2896`, run at `:2934`), so a decision adds at most 2 × (4 + N) reads (A-19).

### Documentation and tests

- **REQ-18** THE canonical section `rules/contract-git-finalization.md → ## Finalization Git ownership`
  SHALL state that a remote deletion lease may name a verified stack-merge tip and that original
  tips alone define recovery.
- **REQ-26** THE `scripts/phase-finalize.py` header SHALL document C-1 with its C-2 phrases,
  `stack_merge_heads` and the hook's additional duty.
- **REQ-19** THE change SHALL add a decision record, indexed in `.ai/adr/index.md`, that amends
  ADR-0025 for stack-merge heads and leases.
- **REQ-27** THE finalization paragraph of `.ai/memory/architecture.md:555` SHALL mention
  stack-merge heads.
- **REQ-20** THE committed coverage baseline `scripts/test-coverage-baseline.json` SHALL contain
  every test identity added by this change together with every identity it held before
  (ADR-0040 Decision 4: regenerated with `--previous`).

## Data Model

### DM-1 `stack_merge_heads` (new candidate field)

Every candidate object produced by `assess` (`scripts/finalization_evidence.py:1719-1742`)
carries `stack_merge_heads`, a list in this order: the remote entry first when present, then
pull request entries in the order of the candidate's `pr_receipts`.

| Field | Type | Meaning |
|---|---|---|
| `source` | string, `remote` or `pull-request` | `remote`: the candidate's `expected_remote_tip` is a stack-merge tip, whether the live remote ref still exists or was deleted; `pull-request`: a receipt `head_sha` accepted under REQ-03 |
| `reference` | string | `refs/heads/<branch>` for `remote`; the receipt's `url` for `pull-request` |
| `head_sha` | full SHA | The accepted stack-merge head |
| `chain_merges` | list of full SHAs | The chain merges, from the head toward the original tip |
| `brought_in` | list of branch names | Branches of every other candidate brought in by any chain merge, sorted, unique |

Lifecycle: the field travels with the candidate into the journal's `repositories[].candidates[]`
and into each published hook receipt (`scripts/phase-finalize.py:296-302`); it is covered by the
plan digest (`scripts/phase-finalize.py:281-282`). Pre-review results do not carry it.

Migration: none. The change is additive (principle P3). A journal written before the change
lacks the field; the next authorized command rebinds the fresh assessment, which adds it
(`scripts/phase-finalize.py:417-421`). The hook neither requires nor reads the field (REQ-16).

### Existing fields with extended meaning

| Field | Existing definition | Change |
|---|---|---|
| Candidate `expected_remote_tip` | Live remote tip at first observation, otherwise the journal binding (`scripts/finalization_evidence.py:1713`) | May now be a stack-merge tip, not only the original tip or absent |
| Remote deletion action `expected_tip` | `expected_remote_tip` (`scripts/finalization_evidence.py:1765-1768`) | Unchanged formula; may now differ from the candidate's original tip |
| Candidate `expected_tip`, `recovery_command`; `recovery_actions[].tips` | Original tip (`scripts/finalization_evidence.py:1719-1722`, `scripts/finalization_recovery.py:33`) | Unchanged |

## Contracts & Interfaces

### C-1 Stack-merge rule

An advanced head H of candidate C in repository R is a stack-merge head when every applicable
condition holds, checked in this order:

1. Pull request heads only: the receipt state is `MERGED`.
2. H is a full SHA whose commit object exists in R.
3. Following first parents from H reaches C's original tip, and every commit on that path before
   the original tip, H included, has exactly two parents. At least one such commit exists.
4. Every chain merge, checked from H toward the original tip, brings in at least one other
   candidate of the same task in R.
5. Every unrecorded commit has exactly two parents; a commit with one parent or with more than two
   parents fails. The commit named on failure is the first offending commit in the output of
   `git rev-list --topo-order --parents <H> --not <original tip> <other recorded tips…>`.
6. H is an ancestor of, or equal to, the integration tip.

The receipt `head_ref` check (`scripts/finalization_evidence.py:1571-1572`) stays first and
unchanged for pull request heads. C-1 is evaluated afresh on every assessment.

### C-2 Failure phrases

| Condition | Phrase appended to the existing reason |
|---|---|
| 1 | `pull request is not merged` |
| 2 | `head object is unavailable` |
| 3 | `head is not a merge-only first-parent descendant of the recorded tip` |
| 4 | `merge <full sha> brings in no other recorded branch` |
| 5 | `unrecorded commit <full sha>` |
| 6 | `head is not reachable from integration` |

### C-3 Helper interface

The CLI, exit codes, statuses and refusal codes of `scripts/phase-finalize.py:9-37` are
unchanged. The only output change is DM-1. The refusal codes stay `pr-head-mismatch` and
`remote-tip-changed`.

### C-4 Hook interface

The hook protocol and the hook receipt field set (`FINALIZATION_RECEIPT_FIELDS`,
`hooks/git_rails.py:3176-3178`, enforced at `:3313`) are unchanged. The remote deletion command
form accepted by `finalization_push` (`hooks/git_rails.py:3443-3448`) is unchanged; only the
lease SHA may now be a verified stack-merge tip.

### C-5 Files

Changed: `scripts/finalization_evidence.py`, `hooks/git_rails.py`, the header of
`scripts/phase-finalize.py`, `rules/contract-git-finalization.md`,
`scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`,
`scripts/check-finalization-workflow.py` (where a Final Verification fixture is needed),
`scripts/test-coverage-baseline.json`, a new `.ai/adr/` record, `.ai/adr/index.md`,
`.ai/memory/architecture.md`. Unchanged: `scripts/finalization_recovery.py`,
`workflows/finalization.md`, `scripts/validate-contracts.sh`.

## Non-Functional Requirements

| Attribute | Target or standard | Verification |
|---|---|---|
| Read-only hook | A hook decision leaves every project file and Git object unchanged. | The safety suite's `decision` helper asserts unchanged bytes on every call (`scripts/check-finalization-safety.py:78-82`); AC-11 uses it. |
| Hook time | At most 4 + N added Git reads per evaluation and 2 × (4 + N) per push decision (REQ-28, A-19); each read within `GIT_READ_SECONDS = 2.0` and the decision within `WALL_CLOCK_SECONDS = 5.0` (`hooks/git_rails.py:61`, `:4139`). No new limit is introduced. A read that times out denies with `limit-exceeded` (`hooks/git_rails.py:4060-4063`). | AC-23 counts the reads; AC-22 covers a failed read. |
| Helper Git access | No Git subcommand is added to the helper's read allowlist (`scripts/finalization_evidence.py:57-58`); no network read is added. | Diff review; the existing internal-read-policy refusal. |
| Runtime environment | Python 3.11+ standard library (`scripts/phase-finalize.py:2`); Git features limited to `rev-list`, `rev-parse` and `merge-base --is-ancestor`, already used by the helper. | Existing suites under both reference interpreters (ADR-0040 Decision 3). |
| Test-suite ceiling | A full `bash scripts/run-tests.sh` run stays within the 900 s ceiling of ADR-0040 and its coverage comparison passes against the regenerated baseline. | AC-16. |

## Edge Cases & Failure Modes

| Case | Expected behavior | REQ |
|---|---|---|
| Merge brings in an unrecorded single-parent commit | `pr-head-mismatch` or `remote-tip-changed`, phrase of condition 5 naming the commit | REQ-04, REQ-08 |
| Merge brings in a branch that is not a candidate | Same refusal; condition 4 phrase when the merge is a chain merge, otherwise condition 5 | REQ-04, REQ-08 |
| Unrecorded merge of the integration branch into a stack branch (the hosted "Update branch" action) | Intended refusal: condition 4 when that merge is a chain merge of the evaluated candidate, otherwise condition 5 for the integration branch's single-parent commits | REQ-04, REQ-08 |
| Recorded merge commit that brought in the integration branch (as `a286775`) | Accepted: its history is reachable from another recorded tip | REQ-01 |
| Intermediate unrecorded branch whose commits are recorded history of a candidate (as `docs/test-suite-acceptance`) | Accepted: its merge has two parents and adds no unrecorded single-parent commit | REQ-01 |
| Octopus merge on the chain or among unrecorded commits | Refused; condition 3 or 5 phrase | REQ-04, REQ-08 |
| Squash or rebase merge of the branch above into the lower branch | Refused; condition 3 or 5 phrase | REQ-04, REQ-08 |
| Lower branch fast-forwarded to the upper tip | Refused; condition 3 phrase | REQ-04, REQ-08 |
| Head not an ancestor of the integration tip | Refused; condition 6 phrase | REQ-04, REQ-08 |
| Pull request `CLOSED` or `OPEN` with an advanced head after merge | `pr-head-mismatch`; condition 1 phrase | REQ-04 |
| Head object missing locally | Refused; condition 2 phrase | REQ-04, REQ-08 |
| Top branch carries a metadata commit not supplied as a delivery head | Refused; the metadata commit is unrecorded for every lower candidate (condition 5) | REQ-04 |
| Mixed stack: only some heads advanced | Each candidate evaluated alone; only advanced stack-merge heads get entries | REQ-12 |
| Shared branch with several pull requests | Each receipt evaluated alone; one entry per accepted receipt | REQ-03, REQ-12 |
| Same commit as remote tip and pull request head | Two entries, one per source | REQ-12 |
| Candidate with `pr: none` | No pull request evaluation; remote tip rule still applies | REQ-07 |
| Multi-repository run, merge brings in a commit recorded only in another repository | Refused (condition 4 or 5) | REQ-02 |
| Journal bound the original tip; remote later moved to a stack-merge tip | `remote-tip-changed` (binding kept). A journal requires integration of every original commit, so the lower branch was already integrated before such a move | REQ-09 |
| Journal bound a stack-merge tip; live remote still at it | Binding kept after C-1 conditions 2 to 6 pass; remote entry still reported | REQ-21 |
| Journal bound a stack-merge tip; remote later deleted | Binding kept; remote deletion postcondition satisfied as today (`scripts/phase-finalize.py:327-331`); remote entry still reported | REQ-21 |
| Remote moved between assessment and deletion | Server-side lease refuses the push; `record` reports cleanup incomplete as today | REQ-10 |
| Local branch moved to a merge commit | `branch-tip-changed` unchanged (`scripts/finalization_evidence.py:1548-1551`) | REQ-13 |
| Pull request receipt read unavailable | Existing `pr-authority-unverified` | REQ-03 |
| Journal tampered to lease a non-stack commit (digest recomputed) | Hook grants no exception | REQ-14, REQ-15 |
| Journal tampered to add a fake candidate whose tip the lease brings in (digest recomputed) | Not detected by conditions 4 and 5; see Risks and A-17 | REQ-14 |
| Journal entry `stack_merge_heads` removed or forged | No effect on the hook decision | REQ-16 |
| Hook Git read failure (object absent) or timeout | No exception; ask or deny | REQ-15 |
| Pre-review with an advanced head (before merge) | Existing `pr-head-mismatch` or `remote-tip-changed` | REQ-06 |
| Legacy task without a Final Verification record | Pull request heads unchecked as today | REQ-05 |

## Acceptance Criteria

Fixture F-1, built in a disposable repository with the existing `FinalizationChecks` fixture
(`scripts/check-phase-finalize.py:83-113`): branches `feat/delivery` (T-01, tip `t1`),
`feat/next` cut from `t1` (T-02, one commit, tip `t2`) and `feat/third` cut from `t2` (T-03, one
commit, tip `t3`), each recorded with `branch`, `base_branch`, `base_commit` and `commits`; then,
on detached heads so that the local `feat/*` branches stay at their original tips (otherwise the
existing `branch-tip-changed` check refuses first, `scripts/finalization_evidence.py:1548-1551`), a
`--no-ff` merge of `t3` onto `t2` (merge `m3`, first parent `t2`), a `--no-ff` merge of `m3` onto
`t1` (merge `m2`, first parent `t1`, second parent `m3`) and a `--no-ff` merge of `m2` into `main`.
Variants below build their merges the same way and never move a local `feat/*` branch unless
they say so. Fake pull request receipts in the controlled-fixture evidence
(`scripts/finalization_evidence.py:1038-1043`), with the receipt fields `head_ref`, `head_sha`,
`base_ref`, `state`, `merge_commit` and `merged_at` (`scripts/check-phase-finalize.py:941`):
T-01 head `m2` base `main`, T-02 head `m3` base `feat/delivery`, T-03 head `t3` base `feat/next`,
all `MERGED` with dated `merged_at` and a reachable merge commit. "With a Final Verification
record" means the task state carries a `verification-record` as written by `record_verification`
(`scripts/check-finalization-workflow.py:86-100`) and the evidence carries the attestation built
by `final_verification_receipt` (`scripts/check-finalization-workflow.py:445-453`), which
`assess` requires once such a record exists (`scripts/finalization_evidence.py:1788-1791`). "With
remote" means a bare `origin` with `HEAD` at `main`, holding `main` and each stack branch at its
last merge tip (`feat/delivery` at `m2`, `feat/next` at `m3`, `feat/third` at `t3`). "The phrase
of condition k" is the C-2 phrase.

Each criterion is labelled. **RED**: its test fails on the current code for the stated reason
(missing behaviour, field or phrase) and must be observed failing before implementation.
**Guard**: its assertion already holds on the current code and must keep holding; "setup needs
the change" means its setup (a prepared journal with a stack-merge tip) cannot be built before the
change, so the guard clause runs in the same test as a RED clause. **Final gate** and **review**
criteria are checked on the delivered tree.

- **AC-01** (REQ-01, REQ-03, REQ-12, REQ-24) RED — Given F-1 with a Final Verification record and
  no remote, when `inspect` runs, then the status is `ready`, every candidate's
  `integration_method` is `ancestry`, T-01's `stack_merge_heads` is exactly one `pull-request`
  entry with `head_sha` `m2`, `chain_merges` `[m2]` and `brought_in` `["feat/next", "feat/third"]`,
  T-02's is one entry with `head_sha` `m3` and `brought_in` `["feat/third"]`, and T-03's is `[]`.
  Fails today with `pr-head-mismatch`.
- **AC-02** (REQ-07, REQ-10, REQ-11, REQ-12, REQ-23) RED — Given F-1 with remote and no journal,
  when `prepare` runs through the fixture's `prepare` helper
  (`scripts/check-phase-finalize.py:440-446`), then the remote deletion commands lease `m2`, `m3`
  and `t3` for the three branches, each remote deletion action's `expected_tip` equals that lease,
  every candidate's `expected_tip` and `recovery_command` name its original tip,
  `recovery_actions[0].tips` equals `[t1, t2, t3]`, and T-01's `stack_merge_heads` contains a
  `remote` entry with `reference` `refs/heads/feat/delivery` and `head_sha` `m2`. Fails today with
  `remote-tip-changed`.
- **AC-03** (REQ-04, REQ-08, REQ-22) RED — Given F-1 rebuilt with an unrecorded single-parent
  commit `u` on top of `m3`, merge `m2'` of `u` onto `t1` instead of `m2`, `main` integrating `m2'`,
  and the T-01 receipt head `m2'`, when `inspect` runs with a Final Verification record and no
  remote, then it is blocked with `pr-head-mismatch` whose reason contains
  `unrecorded commit <u>`; and when it runs with remote (`feat/delivery` at `m2'`) and without a
  Final Verification record, it is blocked with `remote-tip-changed` whose reason contains
  `has unrelated work; unrecorded commit <u>`. Fails today on the missing phrase.
- **AC-04** (REQ-08, REQ-22) RED — Given F-1 plus a commit `o` cut from the fixture's base commit
  (on a branch `topic/other` that is not a candidate) and a `--no-ff` merge `mo` of `o` onto `m2`,
  with `main` integrating `mo` and the remote `feat/delivery` at `mo`, when `inspect` runs without a
  Final Verification record, then it is blocked with `remote-tip-changed` whose reason contains
  `merge <mo> brings in no other recorded branch`. Fails today on the missing phrase.
- **AC-05** (REQ-04) RED — Given F-1 rebuilt with a three-parent commit
  `x = git commit-tree -p t1 -p t2 -p t3 <tree of t3>` instead of `m2`, `main` integrating `x` and
  the T-01 receipt head `x`, when `inspect` runs with a Final Verification record, then it is
  blocked with `pr-head-mismatch` whose reason contains
  `head is not a merge-only first-parent descendant of the recorded tip`. Fails today on the
  missing phrase.
- **AC-06** (REQ-08) RED — Given F-1 rebuilt so that the remote `feat/delivery` holds (a) a
  single-parent squash commit of the `feat/next` changes on top of `t1`, and separately (b) `t3`
  (a fast-forward), with `main` integrating that commit in each variant, when `inspect` runs without
  a Final Verification record, then each variant is blocked with `remote-tip-changed` whose reason
  contains `head is not a merge-only first-parent descendant of the recorded tip`. Fails today on
  the missing phrase.
- **AC-07** (REQ-04) RED — Given F-1 where `main` merged `t1` and does not contain `m2`, with the
  T-01 receipt head `m2`, when `inspect` runs with a Final Verification record, then it is blocked
  with `pr-head-mismatch` whose reason contains `head is not reachable from integration`. Fails
  today on the missing phrase.
- **AC-08** (REQ-04) RED — Given F-1 where the T-01 receipt state is `CLOSED` with head `m2`, when
  `inspect` runs with a Final Verification record, then it is blocked with `pr-head-mismatch`
  whose reason contains `pull request is not merged`. Fails today on the missing phrase.
- **AC-09** (REQ-12) RED — Given a mixed stack where `main` merged `t1`, `m3` was then built as in
  F-1 and `m3` was merged into `main` (the local `feat/next` stays at `t2`), with receipts T-01
  head `t1`, T-02 head `m3`, T-03 head `t3`, when `inspect` runs with a Final Verification record,
  then the status is `ready`, only T-02 has a `stack_merge_heads` entry and T-01 and T-03 have
  `[]`. Fails today with `pr-head-mismatch`.
- **AC-10** (REQ-02, REQ-08, REQ-22) RED — Given the two-repository fixture
  (`scripts/check-phase-finalize.py:1653-1678`) extended with a bare `origin` for `client` whose
  `HEAD` is `main`, a commit `s` fetched from `service` that is the `service` candidate's original
  tip, a detached `--no-ff` merge `mc` of `s` onto the `client` candidate's tip (local
  `feat/client` unchanged), `client`'s `main` integrating `mc` and the remote `feat/client` at
  `mc`, when `inspect` runs, then it is blocked with `remote-tip-changed` whose reason contains
  `merge <mc> brings in no other recorded branch`. Fails today on the missing phrase.
- **AC-11** (REQ-14, REQ-17) RED — Given F-1 with remote after the safety suite's `prepared` flow
  with verified recovery packs (`scripts/check-finalization-safety.py:90-94`), when the hook
  decides the planned remote deletions, then the deletion of `feat/delivery` leasing `m2` and of
  `feat/next` leasing `m3` are `allow` (RED), the deletion of `feat/third` leasing `t3` and the
  planned local deletion of `feat/delivery` are `allow` (guard, setup needs the change), and the
  same push as the `feat/delivery` deletion with the lease `refs/heads/feat/delivery:<t1>` is
  `ask` or `deny` (guard, setup needs the change).
- **AC-12** (REQ-14, REQ-15, REQ-16) RED — Given AC-11's prepared journal: (a) guard, setup needs
  the change — when the journal and the hook receipt are rewritten with recomputed digests
  (`scripts/check-finalization-safety.py:99-104`; the receipt's `candidates` must equal the
  journal's, `hooks/git_rails.py:3341-3342`) so that the `feat/delivery` candidate's
  `expected_remote_tip`, the remote action's `expected_tip` and its lease name `t2` (single
  parent, an ancestor of `main`, not a stack-merge head) and a forged `stack_merge_heads` entry
  claims `t2`, then the hook decision for that push is `ask` or `deny`; (b) RED — when instead
  only `stack_merge_heads` is removed from every candidate of the untampered journal and hook
  receipt (digests recomputed), the decision for the `m2` lease is `allow`.
- **AC-13** (REQ-09) Guard — Given F-1 with a bare `origin` (`HEAD` at `main`) holding `main` and
  the three stack branches at their original tips `t1`, `t2` and `t3` when `prepare` binds the
  journal, when the remote `feat/delivery` is then moved to `m2` and `record` runs, then it is blocked
  with `remote-tip-changed`.
- **AC-14** (REQ-06) Guard — Given the three stack branches of F-1 before any merge into `main`,
  with a Final Verification record, `OPEN` receipts and the T-01 receipt head set to `m2` (built
  as in F-1), when `pre-review` runs, then it is blocked with `pr-head-mismatch`.
- **AC-15** (REQ-05, REQ-13, REQ-25) RED — Given F-1 without a Final Verification record and
  without remote, when `inspect` runs, then the status is `ready`, every candidate's
  `stack_merge_heads` equals `[]`, the task `state.md` bytes are unchanged, and each candidate's
  `original_tip` equals its last recorded commit. Fails today because the field is absent.
- **AC-16** (REQ-20) Final gate — Given the delivered tree, when `bash scripts/run-tests.sh` runs
  the full set after `scripts/test-coverage-baseline.json` is regenerated with `--previous`, then
  every unit passes, the coverage comparison reports no missing, newly skipped or reduced identity,
  and the wall time is at most 900 s; and every existing test of the three finalization suites,
  including `test_stack_pr_merged_into_feature_is_not_integration_delivery`,
  `test_remote_tip_drift_is_not_hidden_by_stale_tracking_ref`,
  `test_authoritative_matching_squash_receipt_requires_reachable_merge` and
  `test_canonical_policy_gives_only_the_scoped_exception_precedence`, is present and passes
  unmodified.
- **AC-17** (REQ-18, REQ-26) RED — Given a new test in `scripts/check-finalization-safety.py` that
  reads the section after `## Finalization Git ownership` in `rules/contract-git-finalization.md`
  the same way as the existing policy test (`scripts/check-finalization-safety.py:320-326`), and
  the module docstring of `scripts/phase-finalize.py`, when it runs on the delivered tree, then the
  section contains `stack-merge` and `original tips`, and the docstring contains
  `stack_merge_heads`, `stack-merge head` and each of the six C-2 phrases (with `<full sha>`
  written literally). Fails today because the terms are absent.
- **AC-18** (REQ-19, REQ-27) Review — Given the delivered tree, then `.ai/adr/index.md` lists a new
  record whose file states that it amends ADR-0025 for stack-merge heads, and
  `.ai/memory/architecture.md` contains `stack-merge` in its finalization paragraph.
- **AC-19** (REQ-01, REQ-04, REQ-22) RED — Given F-1 rebuilt with a commit `d` on top of `t3`
  that only adds the task's `state.md` with `git add -f` (as
  `scripts/check-finalization-workflow.py:126-127` does), `m3` built from `d` instead of `t3`,
  `m2` from that `m3`, `main` integrating `m2`, and the T-03 receipt head `d`: (a) with the local
  `feat/third` at `t3` and no `delivery_heads` entry, when `inspect` runs with a Final Verification
  record, then it is blocked with `pr-head-mismatch` raised for T-01 (the first candidate), whose
  reason contains `m2` and `unrecorded commit <d>`;
  (b) with the local `feat/third` moved to `d` and the evidence entry
  `{"repository": ".", "branch": "feat/third", "head_sha": d}`
  (`scripts/finalization_evidence.py:1495-1508`, `:1540-1547`), the status is `ready` and T-03's
  `original_tip` is `d`. Part (a) fails today on the missing phrase; part (b) fails today with
  `pr-head-mismatch`.
- **AC-20** (REQ-08) RED — Given F-1 with remote where `feat/delivery` on `origin` was moved, from
  a second clone, to a new merge commit whose object is absent from the local repository, when
  `inspect` runs, then it is blocked with `remote-tip-changed` whose reason contains
  `head object is unavailable`. Fails today on the missing phrase.
- **AC-21** (REQ-21, REQ-12) RED — Given F-1 with remote after `prepare` (fixture helper,
  `scripts/check-phase-finalize.py:440-446`): (a) when `record` runs with the remote unchanged, the
  status is `recorded`, the `feat/delivery` remote deletion receipt is unsatisfied, and T-01's
  `stack_merge_heads` still contains the `remote` entry for `m2`; (b) when the fixture then
  deletes `refs/heads/feat/delivery` on `origin` directly and `record` runs, the status is
  `recorded`, the action receipt for that remote deletion is satisfied, and the `remote` entry for
  `m2` is still reported; (c) guard, setup needs the change — after a fresh `prepare` with
  `feat/delivery` on `origin` at `m2`, when the fixture moves `feat/delivery` on `origin` to `t2`
  and rewrites the journal and the hook receipt with recomputed digests (as AC-12 (a) does) so that
  the candidate's `expected_remote_tip`, the remote action's `expected_tip` and its lease name `t2`
  (which fails C-1 condition 3 while the live remote equals it), then `record` with the new journal
  revision is blocked with `remote-tip-changed`. Clauses (a) and (b) fail today because `prepare`
  refuses.
- **AC-22** (REQ-15) Guard, setup needs the change — Given AC-11's prepared journal and hook receipt
  rewritten as in AC-12 (a) so that the `feat/delivery` candidate's `expected_remote_tip`, the remote
  action's `expected_tip` and its lease name a full SHA whose object is absent locally, when the
  hook decides that push, then the decision is `ask` or `deny`.
- **AC-23** (REQ-28, REQ-14) RED — Given AC-11's prepared journal and the in-process hook core with
  `read_git` wrapped to count calls, when the hook decides the planned deletion of `feat/delivery`
  (lease `m2`, one chain merge) and, separately, of `feat/third` (lease `t3`, original tip), then
  the `feat/delivery` decision is `allow` and its count exceeds the `feat/third` count by at most
  10, that is 2 × (4 + 1) for the two evaluations of REQ-28. Fails today because the
  `feat/delivery` decision is not `allow`.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01, AC-19 |
| REQ-02 | AC-10 |
| REQ-03 | AC-01 |
| REQ-04 | AC-03, AC-05, AC-07, AC-08, AC-19 |
| REQ-05 | AC-15 |
| REQ-06 | AC-14 |
| REQ-07 | AC-02 |
| REQ-08 | AC-03, AC-04, AC-06, AC-10, AC-20 |
| REQ-09 | AC-13 |
| REQ-10 | AC-02 |
| REQ-11 | AC-02 |
| REQ-12 | AC-01, AC-02, AC-09, AC-21 |
| REQ-13 | AC-15 |
| REQ-14 | AC-11, AC-12, AC-23 |
| REQ-15 | AC-12, AC-22 |
| REQ-16 | AC-12 |
| REQ-17 | AC-11 |
| REQ-18 | AC-17 |
| REQ-19 | AC-18 |
| REQ-20 | AC-16 |
| REQ-21 | AC-21 |
| REQ-22 | AC-03, AC-04, AC-10, AC-19 |
| REQ-23 | AC-02 |
| REQ-24 | AC-01 |
| REQ-25 | AC-15 |
| REQ-26 | AC-17 |
| REQ-27 | AC-18 |
| REQ-28 | AC-23 |

| AC | REQ |
|---|---|
| AC-01 | REQ-01, REQ-03, REQ-12, REQ-24 |
| AC-02 | REQ-07, REQ-10, REQ-11, REQ-12, REQ-23 |
| AC-03 | REQ-04, REQ-08, REQ-22 |
| AC-04 | REQ-08, REQ-22 |
| AC-05 | REQ-04 |
| AC-06 | REQ-08 |
| AC-07 | REQ-04 |
| AC-08 | REQ-04 |
| AC-09 | REQ-12 |
| AC-10 | REQ-02, REQ-08, REQ-22 |
| AC-11 | REQ-14, REQ-17 |
| AC-12 | REQ-14, REQ-15, REQ-16 |
| AC-13 | REQ-09 |
| AC-14 | REQ-06 |
| AC-15 | REQ-05, REQ-13, REQ-25 |
| AC-16 | REQ-20 |
| AC-17 | REQ-18, REQ-26 |
| AC-18 | REQ-19, REQ-27 |
| AC-19 | REQ-01, REQ-04, REQ-22 |
| AC-20 | REQ-08 |
| AC-21 | REQ-21, REQ-12 |
| AC-22 | REQ-15 |
| AC-23 | REQ-28, REQ-14 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| A stack merge carries hand-written content (a conflict resolution) that C-1 does not inspect | Content not listed in any recorded commit is accepted as delivered | Low: hosted merge buttons refuse conflicting merges; the content is already in the integration branch | Recorded as A-04 and Q-01; the head must be integrated (condition 6) |
| The hook's added reads push a large stack's decision past the 5 s wall clock | Planned remote deletions ask or deny instead of allow; cleanup stays incomplete, nothing is lost | Medium for stacks of 30+ branches: the existing per-candidate ancestry loop already reads every original commit (`hooks/git_rails.py:3388-3399`) | REQ-28 bounds the added reads; measure during the next real finalization |
| The hook takes the candidate set and original tips from the journal: a journal rewritten with a valid recomputed digest and plan digest can add a fake candidate whose tip makes conditions 4 and 5 pass | A lease on a commit with unrecorded work could be allowed | Low: the hook already trusts the digest-bound journal's candidates for every finalization check (`hooks/git_rails.py:3356-3366`), and this change adds no new trust in them. Residual risk X8 ("The agent can forge the project registry, the restack journal or git configuration", `harness/claude/capabilities.md:79`) does not name the finalization journal; applying it here would be an extension of X8, which this specification does not claim | Only condition 6 (integration ancestry against the local integration branch) and the server-side full-SHA lease are independent of the journal, so a deleted ref is always integrated; A-17 |
| Implementation reads `stack_merge_heads` in the hook for convenience | A forged journal field could authorize a deletion | Low | REQ-16 and AC-12 |
| New tests raise the finalization unit's runtime | The 900 s ceiling is threatened | Low | AC-16 runs the full set once on the final tree |

## Assumptions

- A-01 | What counts as unrecorded work in a merged stack | Resolved: a commit reachable from the head but from neither the original tip nor any other recorded tip of the same repository, and only single-parent or octopus such commits fail (C-1 condition 5); listing only the `commits:` entries would wrongly refuse the recorded merge `a286775` that brought in the integration branch | Source: repository facts verified 2026-12-05 (Context); best practice, smallest rule that accepts the observed delivery | Reversible: yes
- A-02 | Octopus merges | Resolved: refused | Source: hosted per-pull-request merges create two-parent merges; smallest choice | Reversible: yes
- A-03 | Squash, rebase and fast-forward integration of an upper branch into a lower one | Resolved: refused; recorded hashes are pre-merge hashes (`rules/contract-git-publication.md:59`) and squash integration keeps its separate exact-head path | Source: orchestrator brief; `rules/contract-git-publication.md:59` | Reversible: yes
- A-04 | Verification of merge-commit content | Resolved: not verified; the head must be integrated, so deletion loses nothing | Source: best practice, smallest reversible choice; ADR-0025 Consequences (cleanup must not lose objects) | Reversible: yes
- A-05 | Recovery for a stack-merge tip | Resolved: recovery packs and commands keep original tips only; the stack-merge tip stays reachable from the protected integration branch, and the hook re-establishes condition 6 at decision time | Source: ADR-0025 Consequences ("preserve original Git objects"); `scripts/finalization_recovery.py:29-41`; `hooks/git_rails.py:3377-3380` | Reversible: yes
- A-06 | A journal bound before the remote advanced | Resolved: the binding is kept and a moved remote is refused | Source: `scripts/finalization_evidence.py:1706-1715`; ADR-0025 Consequences | Reversible: yes
- A-07 | Pre-review behavior | Resolved: unchanged; it runs before merging and must see the exact open head | Source: ADR-0031 Decision; orchestrator brief | Reversible: yes
- A-08 | Where pull request heads are checked | Resolved: only where the check runs today, behind the Final Verification record | Source: `scripts/finalization_evidence.py:1732-1734` | Reversible: yes
- A-09 | Refusal codes | Resolved: reuse `pr-head-mismatch` and `remote-tip-changed`; add descriptive phrases only | Source: orchestrator brief; principle P3 (additive contracts) | Reversible: yes
- A-10 | Location of the failing tests | Resolved: the standalone finalization suites, not `scripts/validate-contracts.sh`, whose inventory is frozen; the project rule's "failing check in validate-contracts.sh" is met the way earlier finalization contract changes met it, with a policy-text test in the safety suite | Source: precedent `scripts/check-finalization-safety.py:320-326`; ADR-0025 Context ("The frozen validator inventory remains unchanged; new acceptance suites live in scripts"); `.ai/memory/architecture.md:555`; `.ai/principles/coding.md:70-71` (preserve the frozen inventory) | Reversible: yes
- A-11 | How the classification is reported | Resolved: a new candidate list `stack_merge_heads`; `integration_method` stays `ancestry`: recorded commits form an ancestry chain ending at the original tip (`scripts/finalization_evidence.py:1331-1332`, delivery head parent at `:1542-1545`), so condition 6 makes every original commit an ancestor of the integration tip, which is the ancestry rule (`:1735-1737`) | Source: principle P3; citations in the resolution | Reversible: yes
- A-12 | Local branches moved to a merge commit | Resolved: out of scope; `branch-tip-changed` stays | Source: orchestrator brief scope (pull request heads and remote tips) | Reversible: yes
- A-13 | Which integration tip the hook uses | Resolved: the journal's `integration.tip`, which the hook already requires to equal the local integration branch | Source: `hooks/git_rails.py:3377-3380` | Reversible: yes
- A-14 | Merges that bring in only lower candidates | Resolved: they fail condition 4, because a lower candidate's tip is an ancestor of the chain merge's first parent | Source: orchestrator brief ("the stack above"); best practice | Reversible: yes
- A-15 | Decision record | Resolved: a new record amending ADR-0025, numbered with the next free number at delivery | Source: project `CLAUDE.md` ("After every design decision, add an ADR"); `.ai/principles/coding.md:79` | Reversible: yes
- A-16 | Order of conditions and first-failure reporting | Resolved: C-1 order; the helper reports only the first failed condition of the first refused candidate, as it does today with one `Refusal` | Source: `scripts/phase-finalize.py:691-698` | Reversible: yes
- A-17 | Trust in journal candidates inside the hook | Resolved: the hook takes original tips and the other recorded tips from the digest-bound journal, as it already does for every finalization check; conditions 4 and 5 therefore depend on journal integrity, while condition 6 and the server-side lease do not | Source: `hooks/git_rails.py:3329-3366` (existing trust in journal candidates); no reliance on residual risk X8, which names only the project registry, the restack journal and git configuration (`harness/claude/capabilities.md:79`) | Reversible: yes
- A-19 | How the hook's read bound counts a push decision that evaluates the exception twice | Resolved: the bound is per evaluation (4 + N) and per decision 2 × (4 + N); no per-decision cache is added, because the hook has no per-decision cache today: `PushView` is a frozen dataclass of the parsed push (`hooks/git_rails.py:2828-2835`) and `finalization_push` already runs the whole exception, journal validation included, once per call site (`:2867`, `:2890`) | Source: comparable existing code pattern (Step 4A level 4) | Reversible: yes
- A-18 | Reporting a stack-merge tip after the remote ref is deleted | Resolved: the `remote` entry follows the bound `expected_remote_tip`, not the live ref, so it stays reported after deletion | Source: best practice (the journal is the record of the planned action); REQ-21 | Reversible: yes

## Decisions

- D-01 | Change the finalization helper and hook (full delivery cycle) instead of a manual workaround or rewriting original fields | Overrides: none | Rationale: owner's choice on 2026-12-05 ("Option 1, do the full cycle") | Follow-up: this specification

## Clarifications

N/A — auto mode; no question was asked. The owner's only statement is recorded under Source and D-01.

## Open Questions

- Q-01 | non-blocker | Should a later change verify that each stack merge's tree equals the automatic merge of its parents (detecting hand-written content), for example with a read-only remerge comparison? | Impact: closes the residual risk of A-04; no effect on this delivery.
- Q-02 | non-blocker | Should a lower branch fast-forwarded to an upper candidate tip (no merge commit) be accepted in a later change? | Impact: widens acceptance for manual pushes; the hosted per-pull-request merge does not produce this shape.

## Notes

- Test-first order follows the global TDD contract: every AC labelled RED is written and observed
  failing for its stated reason before implementation; guard clauses are asserted in the same
  tests and must hold before and after where their setup allows.
- Implementation hints (nonbinding):
  - H-1: the unrecorded set is one read, `git rev-list --topo-order --parents <H> --not <original tip> <other recorded tips…>`; the first-parent path is `git rev-list --first-parent --parents <original tip>..<H>`, whose last line must name the original tip as first parent. Both subcommands are already on the helper's read allowlist (`scripts/finalization_evidence.py:57-58`).
  - H-2: in `assess`, evaluate C-1 inside the existing receipt loop (`scripts/finalization_evidence.py:1732-1734`) and at the remote checks (`:1713-1715`, including the journal-bound case of REQ-21); keep `check_pr_head` unchanged for pre-review (`:1609`).
  - H-3: in the hook, change the remote deletion branch of `finalization_bound` (`hooks/git_rails.py:3406-3417`) so that `valid_tip` accepts `tip == original` or a verified stack-merge tip, and match the planned row's `expected_tip` against `expected_remote_tip` for remote deletions; evaluate C-1 only after the command matches that candidate's planned arguments; use `finalization_git` and `finalization_ancestor` (`hooks/git_rails.py:3231-3238`): one existence read (condition 2), the two `rev-list` reads of H-1 (conditions 3 and 5), one `git rev-list <M^2> --not <M^1>` read per chain merge intersected with the other recorded tips (condition 4) and one ancestry read (condition 6) — 4 + N reads per evaluation; the two existing call sites (`hooks/git_rails.py:2867`, `:2890`) each evaluate once, without a cache (A-19).
  - H-4: the Final Verification fixture helpers live in the workflow suite (`scripts/check-finalization-workflow.py:86-100`, `:445-453`); pull request head tests either live there or move the helpers to the shared fixture.
  - H-5: AC-23 can wrap `CORE.read_git` in the safety suite, which imports the hook core in process (`scripts/check-finalization-safety.py:37`) and decides through `CORE.decide` (`:78-82`).
- Rejected alternatives: rewriting `commits:` or `pr:` (violates `rules/contract-git-finalization.md:31`); adding the merge heads as `delivery_heads` (that field accepts one single-parent metadata commit only, `scripts/finalization_evidence.py:1540-1545`); adding stack-merge tips to recovery packs (changes the pack plan bound by the hook, `hooks/git_rails.py:3369-3373`, for objects that stay reachable from the integration branch); a new refusal code (P3, A-09).
- After delivery, run `bash scripts/sync.sh` so the changed rule and hook reach the harness; the deployed hook entrypoint is the checkout (`hooks/git-rails.sh`).
- The roadmap index `.ai/specs/README.md` lists this specification when the orchestrator schedules it.
- After delivery, the deferred finalization of the test suite optimization task can be re-run; its pre-review evidence with delivery head `1bd1771` must be supplied.

## Readiness Checklist

Evaluated 2026-12-05 (`--auto-mode`); refreshed against current `main` on 2026-12-10.

| # | Check | Result |
|---|---|---|
| 1 | Goal is one domain-language paragraph describing the outcome | PASS — one paragraph: stacks merged one pull request at a time finalize without rewriting recorded fields |
| 2 | Out of Scope names concrete exclusions | PASS — squash, rebase and fast-forward merges, merge-content verification, pre-review and legacy tasks are excluded by name |
| 3 | Each REQ has a stable id and one EARS behavior | PASS — REQ-01 to REQ-28, compound requirements split in review |
| 4 | Every REQ maps to ≥1 AC; every AC names ≥1 REQ | PASS — both traceability tables complete (28 REQ, 23 AC) |
| 5 | Every AC is binary, observable and can guide a test before implementation | PASS — every AC is labelled RED, guard, final gate or review with its fixture construction |
| 6 | Non-functional targets are measurable, reference a verifiable standard, or are explicitly N/A | PASS — hook read bound (AC-23), read failure (AC-22), 900 s suite ceiling (AC-16) |
| 7 | Data model and contracts are specified or explicitly N/A | PASS — DM-1 and contracts C-1 to C-5 |
| 8 | Error, empty, boundary and concurrency cases are covered or explicitly inapplicable | PASS — edge-case table covers forged journals, deletion after binding, update-branch merges, octopus merges and read failures |
| 9 | Every ambiguity from Step 3 is recorded as resolved or open | PASS — A-01 to A-19, Q-01 and Q-02 |
| 10 | No blocker question remains | PASS — Q-01 and Q-02 are non-blockers |
| 11 | Every existing-code claim has a verified path:line citation | PASS — verified by the critic in every round; re-verified against current `main` on 2026-12-10 |
| 12 | Terminology matches project domain definitions | PASS — receipt fields use the helper's normalized names; terms defined once |
| 13 | Scope is feature-sized, plausibly 1–8 implementation subtasks | PASS — helper acceptance rule, hook verification, documentation and decision record, coverage baseline |
| 14 | Devil's Advocate review passed: score ≥ 95/100 with no open critical or major finding | PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none; 2026-12-10 refresh re-review: 1 round, score 98/100, open: none |

Verdict: READY FOR DEVELOPMENT. Automated readiness is not sign-off; review before implementation.
