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

## Delivery-bound acceptance evidence

Finalization accepts integration evidence bound to the recorded revision and never
re-runs an acceptance criterion; the helper starts only `git` subprocesses. A composite
with `branch:` has a recorded revision (its combined tip, or its delivery commits once
integrated), so later integration commits leave its subject digest unchanged.

The last `verification: integration <id>` note decides. Without a provenance suffix it
must equal the binding computed from the recorded revision; with the suffix
` provenance=retroactive decision=<id>[ revision=<full commit>]` the preceding text must
equal that binding and an owner decision must authorize it. A later suffix-less note
supersedes a retroactive one. Blocks use `composite-incomplete` with the reason
`lacks current integration evidence` (no binding), `integration evidence is stale`
(digest differs) or `retroactive binding is not authorized`.

Retroactive binding needs `integration-validation: complete`, `rollup: done`, a latest note
beginning `integration validation passed`, no binding of its own, no review marker
(`verification: review` or `verification: withdrawn`) anywhere in the state, and an owner
decision. A task in native mode is never eligible. A composite without `branch:` also needs
a decision naming a full commit reachable from the integration branch and equal to or
descending from its recorded base, and exactly one owning repository.

The decision is an `attestations` row of the evidence JSON, written after owner
confirmation: `{"kind": "retroactive-binding", "id": <32 hex>, "project_root", "task_name",
"composites": [{"id", "subject_digest", "revision"}], "observed_at", "provenance"}`;
`revision` only without `branch:`. It binds the project root and task name, so it survives
archival. Its single use is enforced: a decision id found in a journal of another task name is rejected;
the same task may repeat it. Accepted bindings are listed in `retroactive_bindings` of
`inspect` and `prepare`.

`prepare` verifies each composite binding once and persists the verified binding of every
composite in the journal list `composite_bindings`. Every later command for a task with a
journal (record, knowledge, archive, finish and inspect, including of the archived task) accepts a
composite only when its last note still carries that persisted binding, instead of
recomputing a digest from a tree that archival and knowledge updates have changed, and reads a
retroactive decision from the journal row in `retroactive_bindings` when it matches the note's
digest, so no evidence is needed to re-inspect. A journal binding that differs from the note,
or a retroactive row that does not match it, is not accepted. Before `prepare` and without a
journal the binding is verified as above.

The archive audit applies the same rules to persisted journal rows. Anything else fails
closed. This policy grants no deletion authority.
