---
description: Verify assembly history and additive restack anchors.
load: on-demand
---

## History proof

Use a version 1 immutable manifest with schema_version, run_id, plan_revision
and ordered units. For each unit record unit_id, repository, base_branch,
base_oid, effect (changed or unchanged), head_branch or null, head_oid,
tree_oid, gate_receipt_id or null, ordered integrated_receipt_ids, pr (url
and observed head_oid or null), anchors, prior_manifest digest or null and
ordered merges. Each merge records leaf_id, attempt_id, pinned_base_oid,
candidate_oid, original_oids oldest first, red_oid or justified null,
first_parent_oid, merge_oid and integrated_receipt_id.

Before materialization, readiness, promotion, restack, reconciliation or cleanup
recompute independent Git facts without replacements. Verify with
`parallel_evidence.history` and compare the exact receipt tuples, positions,
root-owned prior digest chain and projected commits. Require first-parent range
equal to ordered merges, merge base equal to predecessor, original lists equal
to candidate history excluding first parent and all newly reachable commits
equal to merges plus originals. Verify every pinned base and RED, expected
three-dot delta, actual tree and ordered integrated and gate passes. For
unchanged units require the base as head, no merges and every receipt on the
unchanged tree. Verify metadata-only successors separately. Bind the manifest
digest to the durable unit operation and project `parallel_delivery_digest:`
even after unchanged units. Rebind after publication. Exact-head pre-review
matches local, remote and PR heads for every changed unit plus whole-task
validation before ready. Preserve owner evidence for every landed unit.
Reject unsupported readers before mutation.

## Additive restack

Only on separate invocation under existing authority and repo guards prove
lower units landed by exact ancestry or existing exact-head merged PR or owner
proof. Target the approved base then the preceding pending tip in that repository.
Three-way apply only each unit's accepted old-base to old-head delta to that
target in scratch. If target already an ancestor retain the tip. Otherwise
from the old tip run `git merge --no-ff --no-edit <new-base-oid>`. Verify old
tip then target as parents, exact proposed tree, target merge base, delta and
original reachability. Rerun leaf, applicable parent and task checks. Refuse
conflicts or changed effects before CAS.

Keep original manifest and base_commit. Append an anchor with old_base_branch,
old_base_oid, new_base_branch, new_base_oid, old_head_oid, new_head_oid, tree_oid,
merge_oid or null, delta_digest and receipt_id. Verify appended reachability
separately from original range. Use the latest effective base for targeting.
With current publication authority fast-forward or reuse unchanged remote head,
then retarget the original URL preserving ready/draft status. No rebase or force.
