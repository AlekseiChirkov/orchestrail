---
description: Constrain Git cleanup to verified finalization evidence.
load: on-demand
---

## Finalization Git ownership

An ordinary `/finalization` invocation authorizes only the resolved task's verified
resources. Its deterministic helper may plan targeted fetches of missing recorded
objects, safe owned checkout using `git switch --no-overwrite-ignore <integration>`,
and `git pull --ff-only` from the existing configured integration upstream. Execute
Git mutations explicitly through the applicable hooks. Never force checkout, update
a branch tip, merge a PR, publish metadata, create commits or push an integration base
under this authorization. Other command-level rails and textual restrictions remain.

The hook accepts only an exact planned `git branch -d <branch>` or
`git push --force-with-lease=refs/heads/<branch>:<full-sha> origin :refs/heads/<branch>`
deletion after independently checking the canonical journal-bound receipt, exact task
and repository identity, action membership, authorization, full original/current tips,
integration ancestry or matching authoritative reachable merged-PR evidence, current
protection and worktrees, and the immutable verified recovery pack's SHA-256. A receipt
alone grants nothing. Missing, ambiguous, stale or changed evidence retains the existing
ask/deny. Never use `-D`, `update-ref` deletion, a nonempty push source, an implicit lease,
an unrelated resource, a forced update or broader command as a substitute. A refused
ordinary local deletion remains incomplete. Restack verifier defaults and all unrelated
rails retain their original semantics. The explicit full-SHA remote lease is checked by
Git against the server at execution; the hook never treats a tracking ref as live proof.

After a stacked delivery is merged one pull request at a time, the remote deletion lease
may name a verified stack-merge tip instead of the original tip: a head whose first-parent
path reaches the original tip through two-parent merges only, each bringing in another
recorded branch of the task, with no other unrecorded commit and reachable from integration.
The hook re-establishes that rule itself from the bound journal's candidates and local
read-only Git; the helper's classification is never evidence. The original tips alone
define recovery: recovery packs, recovery commands, local deletion and recorded audit
fields stay bound to them.

This narrow verified exception takes precedence over the deletion and unverified-lease
fallback rows below. The planned temporary child-branch exception is a separate feature.
Original Git audit-field ownership remains with `/spec-run` and `/restack`.
