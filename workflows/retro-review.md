---
description: Utility — review one verified finish or notice with a sealed critic, a separate experimenter and guarded records
phase: utility
step: "-"
reads:
  - "review-policy"
  - "review-journal"
  - "event-registry"
writes:
  - "review-journal"
  - "event-registry"
called_by:
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-phases.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/retro-review --policy <file> [--observer-policy <file>] [--event <event-id>]`

Reviews one event with the operations of `scripts/retro-review.py`. The
[guide](../docs/RETROSPECTIVE-REVIEW.md) defines inputs, exit codes, depths and limits.
No other workflow calls this one.

This workflow never opens the run log, its store or a dataset made from it. It starts no
trial, calls no model outside the critic session that the owner approved, and sends nothing
to another host. A result is evidence and permits nothing.

## Guard

1. Require the review policy as an absolute path. Run `status` with it. This works while the
   review is disabled and changes nothing.
2. Exit code 2 or `policy_missing` → **stop**: "The review policy cannot be used. Correct the file or ask its owner."
3. `enabled` is false in the result → **stop**: "The review is disabled. Review by hand as the guide describes."
4. `status` ends with 1 and names the journal → **stop**: "The review journal does not answer. Keep it unchanged and tell the owner."
5. Keep the `head` of each answer and pass its value as `--expected-head` of the next
   operation. Pass `empty` only for the reason `journal_empty`.

Read every exit code before the next operation:

- 0: the operation finished. Its result can still name gaps, so read it.
- 4: it finished with an escalation. Hand the escalation lines to the owner at once, then continue.
- 1: read `reasons`. Correct what they name, or end with the open gap in the report.
- 2 for an input file → correct the file and repeat the operation.
- 3 → **stop**: "The effect of the last operation is not known. Repeat the same call with the last known head."

Show escalation lines to the owner also with the exit codes 1, 2 and 3.

## Roles

| Role | Who | Sees | Never |
|---|---|---|---|
| Coordinator | This session | Every answer of the operations | Seals, or operates a trial |
| Critic | A fresh session that the owner approved | Only `packet` of `intake`, before the seal | Gets the draft, a cause, an arm label or the name of the event before the seal |
| Experimenter | A separate person or session with a grant | Plan and grant of the trial | Judges the result |
| Owner | The person named in `escalation` | Everything | — |

A fresh critic needs the capability `sub-agents` under `contract-phases → ## Capabilities`.
Without a critic no seal exists. The review can still end with `without_critic`, and it then
stays unverified and has no positive conclusion.

## Step 1 — Find and claim the event

1. Run `scan`. Without `--event`, show its rows and let the owner choose one.
   Nothing listed → **stop**: "No event is waiting for a review."
2. With `--observer-policy` and a verified finish, run `claim` of `scripts/retro_observer.py` for the
   event and its version. A provisional notice has no lease, so skip the observer commands for it.
   Claim refused → **stop**: "Another consumer holds this event, or it is not ready. Run the observer status."
   Keep the token private. Never put it into a review record or a report.

Never review a report, summary, draft or decision of this review.

## Step 2 — Take the input

1. Run `record-cohort` before the first input that is compared with it. Without a cohort the
   missing baseline is a gap.
2. Run `intake` with the event, its observations, the sources and the digest of the draft of
   the author. The draft stays with its author. Without a draft give null.
3. Depth 1 gives no finding. The critic still checks cost and quality, and no draft exists.

## Step 3 — Seal the first judgment

1. Give the critic the `packet` of the answer and nothing else. The critic returns a judgment
   with an objection. Run `seal` with it.
2. Run `disclose` only after `seal` has finished. It is the only step that shows the draft.
3. Save an answer of the author with `rebut`. The seal stays as it is.

## Step 4 — Test one hypothesis

Skip this step without a finding, without a seal, or if `trial` of the finding is `none`.

1. Run `propose` with one factor, a rival, a forecast and a rejection condition.
2. No grant of the owner for exactly this plan → continue with Step 5. Nothing is reserved.
3. Run `reserve-trial`. If the event is claimed, run `start-effect` of the observer with the trial ID
   as effect. Only its exit code 0 permits the start.
4. Run `start-trial`. Only the status `done` permits the experimenter to begin. After
   `unchanged` nobody begins.
5. The experimenter works outside this workflow and returns settings, commands, sample,
   outcomes, costs and the economic request. Run `settle-trial` with them. If nobody knows
   whether the work began or how it ended, settle it with the outcome `unresolved`.
6. Run `settle-effect` of the observer with the digest of that evidence.

The command has no verifier of economic evidence. A settled trial therefore stays undecided,
and only a loss that its evidence states is reported, as a warning.

## Step 5 — Conclude and hand over

1. Run `conclude` for every finding, or for the finding `event` if there is none.
2. Run `status`. Rows of `undecided` or `undecided_results` for this event are open gaps.
3. If the event is claimed, save the decisions in a private file. Run `save-result` of the
   observer with it and then `acknowledge` with the digest of this result.
4. Run `summarize` only after every task of its scope is closed and reviewed.

## Report

"Retro review complete. Event <event-id>: <status>, <verification>. Head <digest>."
Then list escalations, open gaps, unsettled trials and every operation that did not finish.
Name each approval that is still missing. Keep the head also outside the journal directory.
