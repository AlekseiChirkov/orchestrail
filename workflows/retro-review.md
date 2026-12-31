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

Reviews one event with the operations of `scripts/retro-review.py`. The guide
`$SOURCE_ROOT/docs/RETROSPECTIVE-REVIEW.md` defines inputs, exit codes, depths and limits.
No other workflow calls this one.

Resolve `$SOURCE_ROOT` as the configured or already verified source root of this workflow, never from
the current directory. Read the documents and run the scripts that are named here from there.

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
- 1: read `reasons`. The table `$SOURCE_ROOT/docs/RETROSPECTIVE-REVIEW.md#reason-codes` has the way
  on for each one. Follow it, or end with the open gap in the report. After `clock_earlier` repeat the
  call once. If it comes again, tell the owner, because a record with a later time blocks every write.
- 2 for an input file → correct the file and repeat the operation.
- 3 → **stop**: "The effect of the last operation is not known. Repeat the same call with the last known head."
  If the repeat gives `stale_head`, run `status` and repeat the same call with its head. `unchanged`
  means that the first call had saved it, and `done` that it is saved now. See
  `$SOURCE_ROOT/docs/RETROSPECTIVE-REVIEW.md#after-exit-code-3`.

Show escalation lines to the owner also with the exit codes 1, 2 and 3.

These codes belong to `scripts/retro-review.py`. The observer has
its own, see `$SOURCE_ROOT/docs/FINALIZATION-EVENTS.md#start`: 0 accepted, 1 refused or something is open, 2 invalid
input, 3 busy or unavailable.

A stop after `claim`, or an end with an open gap, leaves the event claimed. Then go through
"End early with a claimed event".

## Roles

| Role | Who | Sees | Never |
|---|---|---|---|
| Coordinator | This session | Every answer of the operations | Seals, or operates a trial |
| Critic | A fresh session that the owner approved | Only `packet` of `intake`, before the seal | Gets the draft, a cause, an arm label or the name of the event before the seal |
| Experimenter | A separate person or session with a grant | Plan and grant of the trial | Judges the result |
| Owner | The person named in `escalation` | Everything | — |

A fresh critic needs the capability `sub-agents` under `contract-phases → ## Capabilities`.
Without a critic no seal exists. The review can still end with `without_critic`, and it then
stays unverified and has no positive conclusion. After that `seal` refuses this input with
`decision_exists`. For the judgment of a critic take the next input revision in Step 2.

## Step 1 — Find and claim the event

1. Run `scan`. Without `--event`, show its rows and let the owner choose one.
   Nothing listed → **stop**: "No event is waiting for a review."
2. With `--observer-policy` and a verified finish, run `claim` of `scripts/retro_observer.py` for the
   event and its version. A provisional notice has no lease, so skip the observer commands for it.
   Claim refused → **stop**: "Another consumer holds this event, or it is not ready. Run the observer status."
   The lease ends at `expires_at` of the answer. It cannot be renewed, so the owner sets
   `lease_seconds` of the observer policy long enough for the review.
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

1. Run `propose` with one factor, a rival, a forecast and a rejection condition. A released or settled
   trial cannot be reserved again (`duplicate_trial`), and `hypothesis_trials_exhausted` permits no
   further one. Both need a changed hypothesis. After `cohort_budget_exhausted` take a smaller cap, or
   go on with Step 5.
2. No grant of the owner for exactly this plan → continue with Step 5. Nothing is reserved.
   If another register has taken over, the end of this step replaces items 3 to 5.
3. Run `reserve-trial`. If the event is claimed, run `start-effect` of the observer with the trial ID
   as effect. Only its exit code 0 permits the start. After any other code run `release-trial` with
   proof that nothing began. An effect that was saved stays open until it is settled.
4. Run `start-trial`. Only the status `done` permits the experimenter to begin. After
   `unchanged` nobody begins, although the first answer can be lost.
   - Refused with exit code 1: run `release-trial` with proof that nothing began.
   - `unchanged` and proof that no work began: run `settle-trial` with the reason `nothing_ran`. Without
     this proof use the outcome `unresolved`.
5. The experimenter works outside this workflow and returns settings, commands, sample,
   outcomes, costs and the economic request. Run `settle-trial` with them. If nobody knows
   whether the work began or how it ended, settle it with the outcome `unresolved`.
6. Run `settle-effect` of the observer with the digest of that evidence, also after `release-trial` or
   `nothing_ran`. It needs no token and works after the lease. While a trial is unresolved, leave its
   effect open. It holds the event until somebody knows the outcome. The refusal `not_pending` means
   that no effect of this name was saved.

The command has no verifier of economic evidence. A settled trial therefore stays undecided,
and only a loss that its evidence states is reported, as a warning.

If another register has taken over, follow the order in
`$SOURCE_ROOT/docs/RETROSPECTIVE-REVIEW.md#handing-over-the-register` instead of items 3 to 5. Only that
register starts, releases and settles every trial, also one that was reserved here before the handover.
Never run `start-trial` or `release-trial` here, and `settle-trial` only for the equal settlement that
the guide names.

- Go on only after `reserve-trial` has answered `done` or `unchanged`. After any other answer run no
  `start-effect`.
- If the event is claimed, run `start-effect` next, before that register starts the trial. Only its
  exit code 0 permits the start. Without a claim the accepted trial can start at once.
- In every other case that register must not start the trial and has to release it.
- Item 6 applies after the trial has ended there.

## Step 5 — Conclude and hand over

1. Run `conclude` for every finding, or for the finding `event` if there is none.
2. Run `decision` for the event. A row whose `is_present` is not true has its `reasons`: follow them, or
   name them in the report. `trial_ids` of each decision names the trials of this event that were judged.
   Rows of `audit_misses` need a further input or the withdrawal of the answer.
3. Run `status`. Rows of `undecided` or `undecided_results` for this event are open gaps. So is a
   trial of this event that is `reserved`, `started`, `unresolved` or `conflicted` in `trials`, and
   an effect of this event that is not settled.
4. If the event is claimed and such a gap is open, the review is not finished. Save no result and
   go through "End early with a claimed event".
5. If the event is claimed and no such gap is open, save the decisions in a private file. Run
   `save-result` of the observer with it and then `acknowledge` with the digest of this result. The
   observer accepts a result also beside an open effect, so check this yourself. A gap that a
   decision names, for example `trial_missing`, belongs to the result and does not hold the event.
6. Run `summarize` only after every task of its scope is closed and reviewed. Before `summarize` run `scan`.
   It has to list no finish and no notice of these tasks. `summarize` does not mention a notice that was
   never taken, so review such a notice first.

## End early with a claimed event

1. Release a reserved trial that did not start, and settle a started one as in Step 4. For a trial in
   conflict let the owner choose the copy that evidence confirms, and run `reconcile-trial`. If another
   register has taken over, leave every trial to it, also one that was reserved here before. Release
   nothing here, and settle nothing except for the equal settlement. Import the row after the trial has
   ended there. Settle the effect only after the trial has ended. If the review journal does not answer,
   leave the trial and the effect as they are.
2. Do not save a result for a review that is not finished. After the lease a stored result closes the
   event as done.
3. Wait until the lease has ended and run `reconcile` of the observer. Without an open effect and
   without a stored result the event is pending again, and anyone can claim it. `reconcile` can end with
   1 for other open items, so look for the event under `recovered`. An event with an open effect is
   under `held`.

After `stale_token` the lease has ended, or a new version of the event exists. If the answer of `claim`
was lost, the token is lost too, and the lease has to end first. In both cases:

1. Settle the open effect of the event as above.
2. Run `reconcile`, read the version with `status` of the observer, and run `claim` for it.
3. If the version is the same, continue with the new token. The records of the review are still there. An
   effect that was settled never permits a second start.
4. If the version is new, take a new input with the next revision in Step 2.

## Report

"Retro review complete. Event <event-id>: <status>, <verification>. Head <digest>."
Then list escalations, open gaps, unsettled trials and every operation that did not finish.
Name each approval that is still missing. Keep the head also outside the journal directory.
