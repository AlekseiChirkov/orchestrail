---
description: Resolve testing authority and admissibility from verified sources.
load: on-demand
---

## Authority

The coordinator is the Orchestrator or, without it, the calling session. Only
the coordinator makes requests or prepares checkouts. Resolve the trusted
workflow source from the installed harness. Apply the procedure in
`docs/testing-methods-v1.md` from that same source and verify its bytes
against the active policy's `source_digest` before acting. Use the helpers
for decisions. Never infer approval from chat, files or a previous session.

A verified delivery child uses its parent session and bound `testing-policy`.
Reject `--standalone` and calibration overrides there. Reconcile pending
effects before resuming. Hold on drift, lost binding or missing authority.
Never redirect such a child to advisory storage.

Outside delivery, use
`python3 <source>/scripts/testing-advisory.py --root <repository> --task <task-dir>`
with one JSON request on stdin. A direct skill invocation can explicitly
select this route with `--standalone`, even with policy off. Leave unrelated
hooks disabled. Use `--calibration yes|no` only at creation or renewal without
a declaration (default no). Refuse conflicting declarations. Require exit
zero and `ok: true`. Check `status` for the current generation and gate before
each operation. A changed guide or declaration requires authorized `renew`,
which archives earlier decisions. Never remove history or write delivery
records. Require a committed resolving revision. Require advisory baselines
descended from it. Refuse inventory and candidate operations in advisory mode.

## Admission

Both modes require the same accepted plan, frozen test inputs, native
observations, independent reviews and current digests. An all-manual leaf
needs only post-implementation evidence. Follow the guide's rules for
manual results, preservation and fault checks. Refuse unsupported or
incomplete reports. Retain reports privately, outside the run log.

After normal delivery preflight, before sealing, the coordinator may request
`testing-method` operation `adopt` with the advisory record, leaf and digest
and an independent qualified confirmation. Require a common Git directory,
matching non-null canonical origin, scope and guide, complete plan, required
calibration seals and identical recomputed method and triggers. The confirmer
has no advisory role. On success use the new delivery revision and confirmer
for evidence review. Transfer no reviews, observations, continuations or
acceptances. A refusal changes neither record. Select afresh if needed.

## Uncommitted work

For standalone uncommitted work use a detached linked worktree outside the
live checkout. If creation fails, stop with "Isolated testing checkout is
unavailable. Allow a detached linked worktree or remove the testing policy."
Snapshot explicit paths there in order: pre-change baseline if different from
HEAD, tests with fixtures and authorized stubs only, then implemented product.
Never push these commits or change the live branch, index or files through
snapshotting. Keep composite tests detached until all children integrate.
Before advisory acceptance include every changed project-relative path
in `live_paths`. Require helper agreement on live bytes, modes and absence.
Remove only the coordinator's detached worktree after acceptance without force.
Report any retained checkout.
