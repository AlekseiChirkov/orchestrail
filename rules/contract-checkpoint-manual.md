---
description: Preserve manual checkpoint handling and receiptless report recovery
load: on-demand
---

## Manual route

Follow `workflows/spec-run.md` Steps 0–8, including Step 0 reconciliation, the RED/GREEN
commit handoff, Orchestrator delta application and the structurally intact progress-block
check in `contract-orchestration-state → ## Shared-file discipline`. Write no journal record.
Keep an existing journal when switching routes. On the helper route, `reconcile` identifies
receiptless events; Step 0 reconciliation remains authoritative for manually handled
boundaries. Without the helper, inspect existing attempts/reports/receipts directly.

Before any delta application, apply `contract-reports → ## Consuming reports` to each
received block: reject incomplete/elided blocks and verify evidence. Read each target before
changing it; apply structured operations as instructions under
`contract-delta-operations → ## Delta operations` and
`contract-delta-policy → ## Operation policy`. Preserve the existing free-text delta route.
A retry checks current bytes and never repeats an already satisfied effect.

Unreceipted reports: on the manual route, for every reports/<event_id>.md of an active attempt without receipts/<event_id>.json whose canonical completion predicate does not hold, apply its delta blocks as that boundary's received deltas before any later step of that leaf; never apply them once the predicate holds.

For an unreceipted stopped composite return, follow `/spec-run` step 4.3 before ordinary
delta recovery. Retain the separate leaf evidence and do not replay the stopped report's
deltas through this rule. Only the stopped path and its verified resume may use that
evidence to update the assigned state.

The canonical completion predicate uses the leaf block, `commits:` and plan row.
Read each recorded object with `git cat-file commit <sha>`. Its subject is a test commit
when it matches `^test(\([^)]*\))?!?: `, including `test: cover parser` and scoped or breaking
forms; use the last matching entry in `commits:` order. A readable nonmatching commit is
a non-test commit. Unreadable commits are neither test nor non-test commits.

- Test boundary: `commits:` contains a readable test commit.
- `green`: `atomic-execution: complete`, plan row `done` or `reviewed`, and a non-test
  commit in `commits:` (the ordinary implementation commit uses `feat:`).
- `review`: `atomic-validation: complete` or `failed`, and plan row `reviewed` or `blocked`.

An active attempt is the highest numbered attempt for that leaf and role. A missing journal
keeps the existing manual procedure. Never infer completion from a missing worker response.
