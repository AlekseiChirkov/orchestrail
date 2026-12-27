---
description: Repair a stacked branch series after part was merged — replay each remaining branch onto its new base using recorded branch points
phase: utility
step: "-"
reads:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<task-dir>/parallel-plan.json"
  - "<task-dir>/parallel-run.json"
  - "<task-dir>/parallel-artifacts/*"
  - "git"
writes:
  - "<task-dir>/parallel-run.json"
  - "<task-dir>/parallel-artifacts/*"
  - "<task-dir>/state.md"
  - "git"
called_by:
  - "spec-run"
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-parallel.md
    - path: rules/contract-delivery-recovery.md
      sections: ["## Workspace ownership"]
    - path: rules/contract-git-branches.md
    - path: rules/contract-git-commits.md
    - path: rules/contract-git-enforcement.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/contract-git-flow.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/restack <task-directory> [--repo <directory>] [--onto <branch>] [--allow-pr]`
Load `contract-git-flow`. Only this workflow may rebase or force-push, and only branches recorded
for this task. Resolve task paths from the project root; operate in its single repository.
A multi-repository task (`state.md → ## Repositories`) needs `--repo <directory>`: operate
only in `<project root>/<directory>`, only on blocks whose `repo:` names it, with that
repository's recorded base branch as the default target; the other repositories' stacks are
untouched. Without `--repo` on such a task → **stop** and list the recorded repositories.

## Guard

At task resolution apply `contract-parallel → ## Release and resume`.
For `parallel-stack-v1` retain the repository, authority, owner integration
and remote checks below. Replace every linear replay and forced push with
`contract-parallel-history → ## Additive restack`. Verify the manifest
before mutation. Never enter the legacy rebase path for that model.

Resolve the recorded checkout for the task before applying the writer lease. Preserve existing unscoped journals in place.

1. Read task `state.md` and `plan.md`. If either is missing → **stop**: name it.
2. Resolve the absolute git common directory with
   `git rev-parse --path-format=absolute --git-common-dir`. Take the recovery journal path from
   `python3 "$ORCHESTRAIL_HOME/scripts/composite_run.py" journal-path --kind restack --repo D --task T`
   where D is the repository checkout and T is the absolute task directory.
   See `## Recovery journal`. The command names the task's existing journal, or the place for a new one:
   shared `<common-dir>/orchestrail-restack/<sha256-of-canonical-task-path>.json`, or in a
   specification worktree `<common-dir>/orchestrail-restack/<sha256-of-worktree-path>/` with
   the same file name. On an error → **stop**. Without the helper inspect both paths and continue
   the one journal that exists. **Stop** when both exist, or when neither exists in a specification
   worktree; elsewhere a new journal takes the shared path. Inspect the journal before
   clean-tree/replay checks.
3. Apply `contract-git-branches → ## Preflight (mandatory, before any branch is created)` as relevant
   to replay: require a clean tracked tree, no unresolved git operation, and a resolvable
   target base. Resolve `--onto` or the repository's configured default branch; do not
   guess `main` or silently fetch a different revision.
4. In a `per-composite` task, skip child blocks; collect only composite blocks and top-level leaf blocks with `branch:`.
   Resolve them in permanent stack order through `composite_stack.py`. Apply the completed-generation
   checks below before classification on a fresh replay. Otherwise collect branch-owning subtask blocks in plan order. Verify each branch belongs to this
   task and is not the target/default base. If none → report "No task branches to restack."
   and **stop**.
5. If a block is missing `base_commit:` → **stop**: "No recorded branch point for `<branch>`.
   The stack cannot be replayed safely; recover the original point from evidence first."
6. Verify each recorded branch point and tip exists as a commit and the point is an
   ancestor of that tip. Recover a missing local branch's tip from its recorded commits
   or existing remote-tracking ref only when they agree; absence never proves merger.
7. Reconcile an existing journal only when repository/task identity and actual tips
   match its original or confirmed replayed tips. Mismatch → **stop**: report the changed
   branch. An interrupted rebase requires the user to continue or abort it, then rerun
   for evidence-based journal reconciliation; never infer success from journal presence.
8. With `--allow-pr`, verify remote/authentication and capture the remote tip of each
   publishable branch as its `expected_remote_tip` for an explicit force-with-lease.
   Without it, execute no push or `gh` command. Report the classification and replay plan
   before mutation.

## Recovery journal

The journal is this workflow's recovery record and the only evidence the git-rails hook
accepts for a replay rebase or a lease push; without exactly one matching journal the hook
asks the owner, or denies a form or target it cannot resolve (`contract-git-flow → ## Safety rails`).
In a repository with a production scope it allows a rebase or forced push of the caller's own
branch without a journal; this workflow still writes and verifies one.
The file name is the SHA-256 hex digest of the UTF-8 `task_path`. Every file in the journal
directory whose name is 64 hex digits followed by `.json` must be a usable journal: one that
is unreadable, invalid or misnamed makes every replay and lease push ask within its scope.
The same applies to an unreadable journal directory. Stop in all worktrees for a damaged
shared journal. A damaged worktree journal stops only that worktree.
The minimum schema allows extra fields.

```json
{
  "schema_version": 1,
  "repository_common_dir": "/abs/canonical/.git",
  "task_path": "/abs/canonical/task/dir",
  "target": {"branch": "main", "sha": "<sha>"},
  "publication_authorized": false,
  "order": ["feat/oauth-token-service", "feat/oauth-login-route"],
  "branches": {
    "feat/oauth-token-service": {
      "original_base_commit": "<sha>",
      "original_tip": "<sha>",
      "replayed_tip": null,
      "expected_remote_tip": null
    },
    "feat/oauth-login-route": {
      "original_base_commit": "<sha>",
      "original_tip": "<sha>",
      "replayed_tip": null,
      "expected_remote_tip": null
    }
  }
}
```

- Every SHA is a full 40- or 64-character lowercase hex object name. `repository_common_dir`
  and `task_path` are the canonical absolute paths resolved in the Guard. `target` is the
  resolved target branch and its SHA, captured once before the first replay.
- `publication_authorized` is `true` only when `/restack` runs with `--allow-pr`.
- `order` lists only the branches to replay, in replay order: the first entry is replayed
  onto `target.sha`, each later entry onto the previous entry's `replayed_tip`. Record
  merged and skipped branches with their evidence in an extra field, never in `order`.
- `branches.<b>` exists for every entry of `order`. `original_base_commit` is the
  recorded `base_commit:`; `original_tip` is the branch tip before replay; `replayed_tip`
  is `null` until that branch's replay succeeds, then its new tip.
  `expected_remote_tip` is a SHA, `"absent"` (the branch was confirmed absent on the
  remote) or `null` (not captured).

This workflow uses exactly these command forms, with full SHAs and literal branch names.
The hook allows a replay or a forced push only when exactly one journal verifies it (a push:
every destination), and otherwise asks the owner, or denies a form or target it cannot
resolve:

- Replay: `git rebase --onto <new-sha> <old-sha> <branch>`. `<branch>` is the first entry of
  `order` whose `replayed_tip` is `null` and is at its `original_tip`; `<old-sha>` is its
  `original_base_commit`; `<new-sha>` is its replay base from `order`. Before the first
  replay, read `git config --type=bool --get rebase.updateRefs`. When `rebase.updateRefs`
  is true, or the hook asks about a replay → **stop**: "The replay of `<branch>` cannot be
  verified: <reason>." Report it; never retry the replay in another form. After a
  conflict, `git rebase --continue`, `--skip` and `--abort` of that replay are accepted as
  well.
- Publication: `git push --force-with-lease=refs/heads/<b>:<sha> origin <b>`, one branch per
  push, where `<sha>` is the branch's `expected_remote_tip` and the local branch is at its
  `replayed_tip`. For a branch recorded as `"absent"`, use
  `git push --force-with-lease=refs/heads/<b>: origin <b>`. Never add `--force` or a `+`
  refspec. A dry-run push (`--dry-run` or `-n`) is allowed.

The journal records only what this workflow observed. Never edit it to make a command pass
the hook; a command the hook asks about follows the owner-approval protocol in
`contract-git-flow → ## Safety rails`.

## Completed composite generation

Before patch comparison, any ref movement or journal creation, run
`finalization_evidence.replay_preflight(repo, task, evidence)` with canonical paths and Step 7 delivery_heads or verify the same facts.
Require complete Execution, reviewed active members and accepted integrations. Check full
first-parent ranges, both merge parents and ordered child commits. Each merge must be a recorded
integration whose first parent equals the child's original base and whose product tree equals
the second parent's tree, excluding only verified task metadata. Refuse any other merge,
including in a child or promoted leaf. Refuse shallow or missing history. Require effective
`rebase.rebaseMerges`, `rebase.forkPoint` and `rebase.updateRefs` unset or false.
On failure **stop** and identify the merge, setting or missing proof. Preserve refs,
journal and original delivery. On resume reconcile against the captured original checks.

## Step 1 — Classify each branch

Classify against the resolved target base, using only each branch's own range
`<recorded base_commit>..<recorded tip>`:

- **Merged:** the tip is an ancestor of the target, or every commit in a nonempty own
  range is patch-equivalent there (`git cherry <target> <tip> <base_commit>` gives only
  `-` entries). An empty own range is already contained.
- **Squash-merged:** patch comparison alone cannot establish this. Require a recorded
  merged PR whose head matches the recorded tip and whose merge commit is in the target,
  verified through the host only with `--allow-pr`, or equivalent explicit owner evidence.
- **Pending:** the branch is known to be unmerged and contains work to replay.
- **Uncertain/missing:** unavailable tip or ambiguous merger evidence → **stop**: report
  what must be established. A deleted local branch is not evidence that its work landed.

For `per-composite`, patch equivalence alone never permits skipping. Keep the integrated
prefix in its original order with original records. Prove containment of each skipped tip
or match its merged PR to the original head and a reachable merge, using equivalent owner
evidence locally. Replay the contiguous pending suffix only.

Do not classify squash candidates as definitely pending merely because commit hashes or
individual patch IDs differ. Record the evidence for every skipped branch.
The first pending branch uses the target base; later pending branches use the successfully
replayed tip of the previous pending branch. Restore an absent pending local branch only
from the verified recorded tip.

## Step 2 — Replay

Before mutation, persist the Guard's recovery journal (`## Recovery journal`) with
repository/task identity, the chosen target, `publication_authorized`, the replay `order`,
original branch points and tips, `replayed_tip: null` for every branch still to replay and
the expected remote tips.
After each successful replay, write that branch's `replayed_tip` before the next replay.
Keep all pending state deltas in the journal while replay requires a clean tree.
For authorized composite publication require the owner-confirmed review of the entire
projected stack before applying any tracked state delta. Use
`finalization_evidence.pending_replay_binding(repo, task, branch, marker, pending, evidence)`
with original state on disk, the verified journal's complete proposed state text, and
original Step 7 evidence. Confirm original bases, old tips, branch order, active members
and exact projected ranges against Git and the journal. Require identical bindings
before and after review. For local-only and legacy replay apply completed deltas once
the final replay no longer needs a clean checkout.

For each pending branch, in stack order:

1. Take `<new-sha>`, the branch's replay base from `order`, as an immutable SHA, and
   `<old-sha>`, its recorded `base_commit`, then run:
   `git rebase --onto <new-sha> <old-sha> <branch>`.
2. **On conflict** → **stop immediately**. Do not attempt automatic resolution. Preserve
   the journal and its pending deltas, record the halt and conflicting paths,
   and leave the rebase in progress. Tell the user to finish with `git rebase --continue`
   or abandon with `git rebase --abort`. Do not publish a partial stack.
3. On success, record new `base_commit:` (the captured new base SHA), `base_branch:`, and
   `commits:` for the replayed own range. Preserve the old values in the recovery journal;
   add `notes: restack <date>: prior hashes superseded` without removing existing notes.
   For a composite record `restack_delivery: <old-tip-sha> <new-base-sha> <new-tip-sha>`
   from this journal. Keep validated_tip, previous review notes, child commits and merge
   hashes historical. Append to each child once per generation, using the ISO date,
   `restack <date>: merge history linearized; child commit and merge hashes superseded`.
4. Use this branch's new tip as the next pending branch's base.

Never replay the target/default branch or an unrecorded branch. Verify the recorded new
tips against Git. Keep authorized composite deltas pending until Step 3. If the task recorded
a final metadata SHA in `delivery_heads`, retain it with the original history;
reconcile the active entry against the replayed state and published PR tip. Keep the
Validation receipt with the SHA actually tested before replay. Retain the journal until
state and any requested publication are complete; remove only this workflow's journal.

## Step 3 — Publish (only with `--allow-pr`)

For a completed local-only replay, retain the marker before clearing the journal. Its
receipt alone cannot authorize remote changes. **Stop** with `replay-publication-not-authorized`
on such a request. For authorized composite replay, hold state deltas and publication
until the owner-confirmed replay review in `spec-run → ## Replay verification` passes.
On absent, stale or failed verification **stop** with `replay-verification-required`,
list affected refs and retain journal and local tips. Only after successful review apply
the verified deltas. Enforce the tracked-clean gate again, using the ordinary owner
metadata reconciliation path if necessary. Compare the exact marker, receipt, local
tips and journal before publishing and clearing.

At initial capture persist each branch's canonical `pr_url` or null, original live PR base
`prior_base`, `planned_base`, `publication_stage`
(initially `pending`) and each composite's fresh `integration_binding` in the journal.
Use `finalization_evidence.replay_publication(repo, task, journal, receipt, refs, pulls)`
or the same checks before any remote write. Supply canonical repository paths, the
verified Step 7 replay receipt, live branch-to-SHA mapping (or `absent`) and verified
OPEN PR observations including boolean `draft`. Enumerate by repository and head even
for null URLs. Refuse any unrecorded match, missing observation, duplicate or unexpected
draft base. Retarget only from the captured prior base. Inspect the whole batch by URL and
recheck immediately before each push. If any ready PR would change base, **stop**
with `ready-pr-base-change`, reporting URL and both bases before changing any ref or PR.
Keep a matching ready PR ready and a draft draft. Persist `push-intent` before pushing.
Only the original captured value permits that lease. After intent a live replayed
tip records `pushed` without another push. Any third value stops. From `pushed`, verify
head and state again, retarget only a draft still needing the edit, then recheck.
Persist `complete` only on verified matching head and base. For null URLs verify only
the remote tip and leave creation to authorized draft publication. Keep the journal
until every branch completes. On this route use the commands below only for the
authorized next action.

For each changed branch, push using its captured `expected_remote_tip` as `<sha>`:
`git push --force-with-lease=refs/heads/<b>:<sha> origin <b>`.
Use the empty lease `git push --force-with-lease=refs/heads/<b>: origin <b>` only for a
branch whose `expected_remote_tip` is `"absent"`.

If a lease fails → **stop**: report remote movement; never replace the expected tip and
retry automatically. Verify open PR bases match the rebuilt stack and correct them with
`gh pr edit <n> --base <new-base-branch>`. Preserve draft/ready state. Never merge a PR.
Without `--allow-pr`, keep all replay results local.

## Step 4 — Report

Report that the composite's merge commits were linearized.
Report the task, target branch/SHA, each branch's classification and evidence, replayed
commit counts, state changes, publication/PR results, and remaining merge order. On a
halt, identify the branch, recovery journal and whether a rebase remains in progress.
Then **stop**.
