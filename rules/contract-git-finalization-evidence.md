---
description: Accept finalization integration evidence bound to the recorded revision.
load: on-demand
---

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

`prepare` persists each verified binding in the journal list `composite_bindings`; later
commands for that task accept a note equal to it, and a matching `retroactive_bindings` row
replaces the decision evidence, instead of re-hashing the changed tree. A mismatch fails closed.

The archive audit applies the same rules to persisted journal rows. Anything else fails
closed. This policy grants no deletion authority.
