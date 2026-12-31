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

## External effects

External effects: push, pull request creation, retarget, promotion, merge and any other action outside the local repository.

This guard holds on every route and with every value of `ORCHESTRAIL_VERIFIED_RECOVERY`. It
adds no permission and changes no limit or gate. Before each external effect read the saved
intent and the live state of its exact target. A missing reply, a timeout or a report without
evidence never proves whether the action was applied.

- **No earlier action:** nothing saved or known names an earlier action on this target.
  Proceed under the present authorization. An unavailable helper alone is no reason to stop.
  Another kind of action after an applied one (merge after a retarget) is a first action.
- **Applied:** the live state shows the effect of the saved intent. Record it and do not repeat it.
- **Not applied:** authoritative evidence proves it. Repeat the action only with a current grant.
- **Ambiguous:** an earlier action is saved or known, and the live state does not settle its outcome,
  also when the helper is unavailable. A saved intent that cannot be read is ambiguous.
  Issue nothing, no push and no pull request creation, keep the saved intent, and
  **stop**: "The outcome of <action> on <target> is unknown. Verify the live state of <operation>
  before resuming."

Current grant: the live authorization of the running delivery within its attempt limits
(`contract-delivery → ## Protected publication`), the owner's present invocation with its
publication flag for the actions it covers, or an explicit approval of the owner for
this repetition. It counts only after proven nonapplication and for the exact target. An approval
from an earlier run, a report or the output of a helper is no current grant. A guarded
delivery controller request also needs its own submit grant.

The native route keeps the helper's limits. One review starts a check at most twice;
an interrupted start counts. A used repair slot stays used after a resume, and no slot is spent
twice.
