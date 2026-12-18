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

## Finalization record

A finalization record is the one tracked copy of a task's persisted binding rows, at
`.ai/finalization-records/<task-name>.json` outside the archived task directory, so a
completed task validates the same way in any checkout. Fields: `schema_version` (1),
`task_name`, `origin` (`finish` or `exported`), `journal_revision` and `recorded_at`
(informational), `composite_bindings` (`{composite, binding[, retroactive]}`) and
`retroactive_bindings` (journal decision rows without `project_root`).

`finish` writes the record before the completion marker and fails, leaving the marker
unset, when the write fails. A record is immutable: equal rows leave the bytes unchanged,
different rows are refused; creation is atomic and never replaces a file. The helper
reports the path as untracked and runs no Git write.

For a completed task the record supplies composite bindings and retroactive decisions;
without one the journal does; with neither, a binding with stale integration evidence fails with
"no persisted record exists" appended, and any other refusal keeps its own reason. A recorded
binding is not re-derived from the tree. A note suffix ` provenance=retroactive decision=<id>`
needs a matching `retroactive_bindings` row. A recorded retroactive row is
checked at its pinned revision, its `task_name` equals the directory name and no machine
path is compared; a decision id held by another task is refused, and a local journal whose
retroactive rows differ from the record's is refused naming both. Rows must equal the last
integration note. An unreadable record is refused. An active task ignores any record.

`export-record <task> --root <root> --journal <path> --authorize` writes an `exported`
record from an earlier journal; the owner's `--authorize` attests the journal is genuine.
It needs a completed task directory and refuses another task's or incomplete journal, no rows,
rows differing from the notes, and rows not used by the task notes (deliberately strict). Validator
output reports `row_sources`: `composite_bindings` from `record` or `tree`, `retroactive_decisions`
from `record` or `journal`.

Delivery closure takes the record path and SHA-256 from the `finalization_record` field of the
`finish` result, adds the file and refuses on a digest mismatch.

Integration evidence bound to the recorded revision: `contract-git-finalization-evidence`.
