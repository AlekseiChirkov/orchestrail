# Independent retrospective review

An optional local command that reviews one verified finish or one provisional notice. A critic
judges the facts before seeing the draft of the author, a trial has one shared budget, and every
step is one record in a private ordered journal. Nothing calls the review by itself. Without an
enabled policy it writes nothing, and all other workflows run as before.

A result is evidence. It permits no adoption, release or change.

[`/retro-review`](../workflows/retro-review.md) gives the order of the steps for one event. This
guide describes the command below it. The review never opens the run log.

## Command

```text
retro-review.py <operation> --policy <file> [--input <file>] [--expected-head <digest|empty>]
```

The policy and the input are private regular files (mode 0600) of at most 16 MiB. Each one is a JSON
object without a repeated key and without a number with a fraction. A link as the last part of the
path and a file in a log store are refused. `--input` holds the parts of the operation by name and
is needed exactly if the operation has parts. The draft is a JSON string with its exact text, the
last line break included.

The last line of the output is the answer: `status`, `reasons`, `result`, `escalations` and `head`.
Each escalation is also a line of its own before the answer, and one short warning on the error
stream.

The command first runs the operation up to its first record and prints the escalations. Then it runs
the operation again to save. Right before each record it looks once more: another run up to its first
record prints new escalations of the present policy, journal and registry. The record is saved
only if this look also got as far as a record, and if all its escalations are printed.

If the look ends earlier, nothing more is saved, and the answer of the look is the answer of the call.
For example the journal did not answer, or another caller has saved the same record and the answer is
`unchanged`. An earlier record of the same call stays. If a call has saved a record and does not finish,
its code is 3, or 1 after a conflict.

| Exit | Meaning |
|---|---|
| 0 | The operation finished. Its result can still name gaps, refused notices or an undecided trial |
| 1 | It did not finish. `reasons` name the refusal, the conflict or the gap. An absent policy file is `policy_missing` |
| 2 | Invalid input: arguments, the input file, its parts or an unusable policy file |
| 3 | The effect is not known. Follow [the steps after code 3](#after-exit-code-3) |
| 4 | It finished, and the answer has an escalation |

If two of them apply, 3 comes before 2 and 1, and these come before 4. So 4 always means
finished, and an escalation can also stand beside 1, 2 or 3. Read the lines, not only the code.
Treat every other code as 3.

Code 1 does not always mean that nothing was saved. A conflict saves the digest of the other content.
`conclude` can save a recomputation and then end with `record_conflict`, because another caller has
saved a decision meanwhile.

An input file that cannot be decoded gives no warning, because nothing was read from it.

| Operation | Needed parts | Optional parts | Records |
|---|---|---|---|
| `record-cohort` | `cohort` | — | `review_cohort` |
| `scan` | — | — | — |
| `intake` | — | `event_id`, `input_revision`, `observations`, `sources`, `cohort_digest`, `draft_digest`, `forecast_link` | `review_input` |
| `route` | — | `notices` | `notice_route` |
| `seal` | `event_id`, `input_revision`, `seal` | — | `critic_seal` |
| `disclose` | `event_id`, `input_revision`, `draft` | — | `review_disclosure` |
| `propose` | `event_id`, `input_revision`, `finding_id`, `hypothesis` | — | `review_hypothesis` |
| `rebut` | `event_id`, `input_revision`, `rebuttal` | — | `review_rebuttal` |
| `reserve-trial` | `event_id`, `input_revision`, `finding_id`, `plan`, `grant` | `role`, `authorization_digest`, `project_id` | `trial_budget`, `trial_reservation` |
| `start-trial` | `trial_id`, `grant` | — | `trial_budget`, `trial_start` |
| `release-trial` | `trial_id`, `proof_digest`, `reason` | — | `trial_release` |
| `settle-trial` | — | `trial_id`, `outcome`, `reason`, `evidence_digest`, `experiment`, `expenses`, `shared_expenses` | `trial_unresolved`, `trial_settlement` |
| `reconcile-trial` | `trial_id`, `row_digest`, `evidence_digest` | — | `trial_reconciliation` |
| `import-trials` | `rows`, `origin` | — | `trial_import` |
| `export-trials` | — | — | — |
| `conclude` | `event_id`, `input_revision`, `finding_id` | `cause`, `remedy`, `across_projects`, `used_inputs`, `duration_ms`, `without_critic` | `trial_recomputation`, `review_decision` |
| `summarize` | `scope_id`, `inventory`, `acceptance`, `managed`, `receipts` | — | `review_summary` |
| `freeze-audit` | `plan` | — | `audit_plan` |
| `draw-audit` | `audit_id` | `reviewer` | `audit_draw` |
| `record-audit` | — | `audit_id`, `answer`, `expenses`, `withdrawn`, `confirmed_by` | `audit_answer` |
| `audit-report` | `audit_id` | — | — |
| `reconcile` | `record_kind`, `key`, `offered_digest`, `evidence_digest`, `reconciled_by` | — | `reconciliation` |
| `status` | — | — | — |
| `decision` | `event_id` | `finding_id`, `input_revision`, `hypothesis_revision` | — |

An operation that meets other content under a saved key records a `conflict` instead. A record has at
most 1 MiB. A larger one is refused with `input_invalid`. The shapes of the parts are in the example
and in [Shapes of the inputs](#shapes-of-the-inputs).

`intake`, `route`, `settle-trial` and `record-audit` warn before they check their parts. So they
name every part as optional here, but a call without the parts that it needs is still refused.

## Policy

| Field | Meaning |
|---|---|
| `policy_id`, `revision` | Name and number of the policy. Raise the number with each change |
| `enabled` | Without true only `status`, `decision`, `export-trials` and `audit-report` answer |
| `project_id` | The project of all events and records |
| `journal` | Absolute path of a private directory (mode 0700) for this review only |
| `registry` | Absolute path of the registry of [the finish observer](FINALIZATION-EVENTS.md) |
| `roles` | Worker and session digest of `author`, `coordinator` and `experimenter`. The last one can be null |
| `trial_budget` | The [shared budget](#trials-and-budget) or null |
| `escalation` | `owner`, and an approved `route` or null for a local warning. The command only prints the route |
| `retention` | `confirmed` with the digest of the approval. Without it only the four operations above answer |
| `follow_up_days` | Days until the follow-up date of a decision |

The policy is read again before each record. An equal call under another policy is no repeat and
gives `policy_changed`.

## Example

The example reviews an invented finish of `task-1` in `project-1`. It uses only the files that it
creates. Set `ORCHESTRAIL_HOME` to the absolute path of your checkout of this repository. Then run
all blocks in one Bash shell, in an empty private directory outside of any repository.

First create the journal and a registry with the invented finish. In real use [the finish
observer](FINALIZATION-EVENTS.md) fills the registry. Never write a finish into it by hand.

```bash
umask 077
export ORCHESTRAIL_HOME
REVIEW="$ORCHESTRAIL_HOME/scripts/retro-review.py"
mkdir journal registry
python3 -I -B - <<'END'
import hashlib, os, sys
sys.path.insert(0, os.path.join(os.environ["ORCHESTRAIL_HOME"], "scripts"))
from retro_events import Registry
def digest(text): return hashlib.sha256(text.encode()).hexdigest()
Registry(os.path.join(os.getcwd(), "registry"), project_id="project-1").register({
    "schema_version": 1, "kind": "closure_proof", "project_id": "project-1", "task_id": "task-1",
    "mode": "standalone", "spec_path": "example/spec.md", "task_path": "example/task",
    "finish": {"closure_id": digest("closure"), "created_at": "2026-01-02T00:00:00Z",
               "revision": digest("revision"), "source_digest": digest("source")},
    "facts": [{"kind": "closure", "digest": digest("closure")}],
    "delivery": {"status": "not_managed", "reason": None},
    "parent_run": {"status": None, "reason": "not_observed"},
    "corrections": [], "evidence": []}, "2026-01-02T00:00:00Z")
END
```

Now write the policy and look at the empty journal and at the waiting finish:

```bash
cat > policy.json <<END
{"schema_version": 1, "kind": "review_policy", "policy_id": "review-1", "revision": 1,
 "enabled": true, "project_id": "project-1", "journal": "$PWD/journal", "registry": "$PWD/registry",
 "roles": {
   "author": {"worker_id": "author", "session_digest": "b13aebc735678511632472276122776e2ba8a5a73f735a7b4da33a19dab57180"},
   "coordinator": {"worker_id": "coordinator", "session_digest": "6cf3aaf823cb87f65120d67e3c5e1c66d411d6167846c6a9b016ef95804deda4"},
   "experimenter": null},
 "trial_budget": {"schema_version": 1, "kind": "trial_budget", "revision": 1, "limit": "20",
   "basis": "billed", "unit": "USD", "max_trials": 2, "accepted_debts": []},
 "escalation": {"owner": "owner-1", "route": null},
 "retention": {"confirmed": true, "evidence_digest": "0c7eb07aca27b584cc96ce3b49b9e9413f87a33bbd919d7b6a7aedb3e8a599c0"},
 "follow_up_days": 14}
END
python3 -I -B "$REVIEW" status --policy policy.json
python3 -I -B "$REVIEW" scan --policy policy.json
```

`status` has the head reason `journal_empty`, and `scan` lists the finish under `closures`.

Save this as `cohort.json`:

```json
{"cohort": {"schema_version": 1, "kind": "review_cohort", "cohort_id": "cohort-1", "revision": 1,
  "metric": "cost_per_result", "unit": "USD", "direction": "lower",
  "members": ["member-1", "member-2"], "reference": {"value": "10", "reason": null},
  "range": {"value": ["9", "11"], "reason": null}, "noise": {"value": "2", "reason": null},
  "budget": {"amount": "5", "basis": "billed", "unit": "USD"},
  "stop_rule": "Stop after two trials.", "frozen_at": "2026-01-01T00:00:00Z"}}
```

Save this as `intake.json`. `event_id` comes from `scan`, `cohort_digest` from the answer of
`record-cohort`, and `draft_digest` is the SHA-256 of the draft:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1,
 "cohort_digest": "b5a738ba59c6c4b402e571b56f5077f62e99080d86ebdfaca5d5ca36f24de494",
 "draft_digest": "234221662d429ebe175bf4f0bdbe52dc56640611a27d9daf613315ffc91ae1b4",
 "sources": {"envelope": null, "report": null, "coverage": null, "interrupted": null},
 "observations": [{"finding_id": "finding-1", "nature": "saving", "metric": "cost_per_result",
   "value": {"value": "6", "reason": null}, "depends_on": [], "critical": "no", "broad": "no",
   "mechanism": "yes", "uncertainty": "no",
   "inputs": ["73b453427e5713ae1aeaa5c83febe9da04d51b0e2e54d6543359379efa633850"],
   "evidence_digests": ["cc6e725c6b48f2b10207333a1f311f06fb8bc3aaa42666354a9fa9cb4013906f"]}]}
```

Save this as `seal.json`. The critic has seen only `packet` of the answer of `intake`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1,
 "seal": {"schema_version": 1, "kind": "critic_seal",
   "packet_digest": "e50c45bb54bfacd54568a28e046bf433bfb9e2e16fc6d0f561a13a712992221f",
   "critic": {"worker_id": "critic", "session_digest": "4b3fac97a5aeeabaeacdcf0314183179f1a3bafa51d35c766f33e5435e67722e"},
   "exposure": [],
   "judgment": {"cost": "confirmed", "quality": "unknown", "text": "Cheap, but no check is proven."},
   "objection": "A warm cache explains the lower cost as well."}}
```

Save this as `draft.json`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1, "draft": "The cheaper run left out nothing.\n"}
```

Save this as `conclude.json`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1, "finding_id": "finding-1"}
```

Save this as `event.json`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64"}
```

Run the steps in this order. Each one names the head that the last answer has shown:

```bash
chmod 600 ./*.json
head=empty
step() {
  python3 -I -B "$REVIEW" "$1" --policy policy.json --input "$2" --expected-head "$head" > answer.txt
  cat answer.txt
  head=$(tail -n 1 answer.txt | python3 -c 'import json, sys; print(json.load(sys.stdin)["head"]["value"])')
}
step record-cohort cohort.json
step intake intake.json
step seal seal.json
step disclose draft.json
step conclude conclude.json
step decision event.json
```

The decision is `missing_data` for three reasons. `evidence_incomplete`: there is neither a report nor a
coverage record. `positive_not_allowed`: this follows from the first one. `trial_missing`: no trial has
tested the finding. With complete evidence `trial_missing` alone gives `missing_data` too.
The last step reads the saved decision again, as [below](#read-a-decision). This is the end of the first example.

## Read a decision

`decision` gives the saved decisions of one event and says of each whether it still holds. It writes nothing,
needs no expected head and works under a disabled policy. Only the ID of the event is needed. Without
`finding_id` the answer has one row for each finding that was ever decided, sorted by its name. Each row is the
last decision of the finding, or the last one with the given `input_revision` and `hypothesis_revision`.

| Field | Meaning |
|---|---|
| `event_id` | The event |
| `task_id` | The task that the event is counted for, or null |
| `decisions` | The rows below |
| `undecided` | Findings of the latest input without a decision |
| `undecided_results` | Findings that a trial has [opened again](#findings-that-open-again) |
| `audit_misses` | Confirmed audit answers that are deeper than the judgment |
| `moved_tasks` | The event, if the registry names another task now. Null if the registry cannot be read |

Each row of `decisions`:

| Field | Meaning |
|---|---|
| `finding_id` | The finding |
| `input_revision` | The input that was decided |
| `hypothesis_revision` | The hypothesis that was decided, or null |
| `is_present` | True, false, or null if nobody can know it now |
| `reasons` | Why it is not true, as [codes](#saved-decisions) |
| `record_digest` | The digest of the saved record |
| `recorded_at` | When it was saved |
| `record` | The complete record. `record.decision` is the decision and `record.decision_digest` its digest |

Use a decision only if `is_present` is true. Not knowing is never the answer true: without a readable registry
nobody can see whether the finish has changed, so the value is null, or false if another reason is known.
Under a disabled policy the policy differs from that of the decision, so the value is always false with
`policy_changed`. The other reasons beside it are still complete. The answer holds for the moment of the call.

Three cases need a second look:

- Every change of the policy, also a new budget revision, gives `policy_changed` to all earlier decisions. If this
  is the only reason, nothing in the evidence has changed. `is_present` stays false, and the owner or the
  reader of the decision decides whether the earlier policy is good enough. This does not hold back a
  summary: a new summary still counts such a decision.
- A finding that the latest input does not name is concluded with its earlier input after it has
  [opened again](#findings-that-open-again). Its decision keeps the reason `input_replaced`. Nothing is
  open for it if neither `undecided` nor `undecided_results` names the finding.
- If a task is finished a second time after a reopening, the second finish is an event of its own. A decision
  about the first finish can stay present for the first event and says nothing about the second one. `scan`
  lists the new event.

`status` has a short row for each decision under `decisions`. It also has `task_id`, `version`, `provisional`,
`positive_allowed` and `gaps` of the decision. It does not say whether the decision still holds.

`verified` in `verification` says only that an accepted seal of a critic exists. It does not say that the
critic agrees: see the gap `critic_doubt`. It does not say that the finish was verified either: see
`provisional`. Nor does it say that the conclusion is positive.

## Depth

The first matching row applies to each observation. A dash means any value, also an unknown one.

| Row | Closure | Critical | Broad | Position | Mechanism | Evidence | Uncertainty | Depth | Reason |
|---|---|---|---|---|---|---|---|---|---|
| D1 | not verified | yes | — | — | — | — | — | 5 | `critical_before_closure` |
| D2 | not verified | no, unknown | — | — | — | — | — | 2 | `provisional_signal` |
| D3 | verified | yes | — | — | — | — | — | 5 | `critical_risk` |
| D4 | verified | no, unknown | yes | — | — | — | — | 4 | `broad_claim` |
| D5 | verified | no, unknown | no, unknown | beyond | yes | — | — | 3 | `plausible_departure` |
| D6 | verified | no | no | in range | — | complete | no | 1 | `ordinary_result` |
| D7 | verified | every other combination | | | | | | 2 | the first gap |

The gaps in their order are `baseline_missing`, `mechanism_missing`, `evidence_incomplete`,
`critical_unknown`, `broad_unknown`, `competing_explanation` and `inside_noise`. A value is in range
between the two ends of the cohort range, both included. Outside of it, it is within the noise up to
the noise distance from the reference, and beyond after that. Better and worse values count alike.

A lost mandatory safeguard is a finding of its own at depth 5.

| Depth | Action |
|---|---|
| 1 | `verify_with_critic`: the critic checks cost and quality. There is no draft and no finding |
| 2 | `find_baseline_and_rivals` |
| 3 | `isolated_trial` |
| 4 | `generality_test` |
| 5 | `escalate`: warn first. A trial needs a safe case |

An action permits nothing. Every trial needs its own grant.

## Roles

- The author of the work writes the draft and can answer a seal with `rebut`.
- The critic seals a judgment of the packet before `disclose` shows the draft. The critic is not
  the author, the coordinator or the experimenter.
- The experimenter runs an approved trial and judges nothing.
- The coordinator runs the command and builds the comparison again from the economic request.
- The owner approves policy, budget and grants and reconciles a key with two contents.

Without a critic, `conclude` needs `without_critic`. The decision then stays unverified and is never
positive. After it `seal` refuses this input with `decision_exists`. To get a judgment of a critic after all,
take the next input revision, let the critic seal it and conclude again. If a seal exists, `without_critic`
changes nothing.

The auditor of [low depths](#audit-of-low-depths) is not the author, the coordinator or the experimenter, and
has not judged the audited finding before.

If the policy names the critic of a seal as author, coordinator or experimenter afterwards,
`reserve-trial` and `propose` refuse with `critic_not_independent`. A finding that a trial has
opened again then stays listed until the roles are restored, or until a new input with another
critic names it and is decided.

## Trials and budget

The command runs no trial. It keeps the register of the trials that somebody else runs.

1. `reserve-trial` holds the full cap of a trial of the latest hypothesis.
2. `start-trial` answers `done` once. Work begins only after this answer, never after `unchanged`.
3. `settle-trial` moves the proven expenses to the spent amount and frees the rest. With the outcome
   `unresolved` the full cap stays held. Use it if nobody knows whether the work began or how it ended.
4. `release-trial` frees a reserved trial that is proven not to have started. A started trial is
   never released.

Spent and held amounts together never pass `limit` by a new reservation, and `max_trials` counts
every trial that was not released. An overrun is a debt. It stops every reservation and start until
a higher budget revision names the trial, exactly this amount and evidence in `accepted_debts`. The
acceptance makes no room. A lower amount, time or a higher limit does not clear a debt. If a trial with a debt
is known to several registers, each register needs the accepted debt in its own budget.

Two more limits count for a new reservation:

- `budget` of the cohort: a new cap has to fit into the budget of the cohort, together with everything that
  the other trials of the cohort hold or have spent. The refusal is `cohort_budget_exhausted`. A trial that
  holds or has spent any part leaves less for the next one: with a cohort budget of 5 and a cap of 5, as in
  the examples here, a second trial with this cap is refused until the first one is released or has cost
  nothing, although `remaining_trials` is 2 there. Freeze a cohort with room for every trial that you plan.
- `remaining_trials` of the hypothesis: so many trials may still follow when this revision is saved. A
  released trial does not count. The refusal is `hypothesis_trials_exhausted`. Every earlier number for the
  same hypothesis stays in force, so a later revision can only lower the limit. Only a changed hypothesis
  starts a new count.

A trial has its ID from the hypothesis, the cohort, the variants and the criterion. The equal trial is refused
with `duplicate_trial`, also after its release. If the question is still open, propose a changed hypothesis, or
plan the trial with another task input.

`reserve-trial` can also accept a trial that [another register](#handing-over-the-register) has
reserved. This holds nothing, so `limit`, `max_trials` and an open debt do not refuse it.

The command has no verifier of economic evidence. So every recomputed trial stays undecided here,
and a decision that rests on it is `missing_data`. A loss that the evidence states is still an
escalation. Only a program that calls [the operations](../scripts/retro_review.py) with its own
verifier can confirm a trial.

### Handing over the register

Exactly one register may start trials. The order of a takeover is fixed:

1. Set `max_trials` to 0 in a higher budget revision of the old review. From then on it reserves and
   starts nothing.
2. Make the last `export-trials`. It is the last one only if `is_final` is true.
3. Import its `rows` into the later register with `import-trials`.

An export before step 1 can miss a trial that starts afterwards. A row that came from another
register is never started here. After the import only the later register changes a trial: it also settles
the trials that the old one had started. The old review never releases such a trial, and it settles it only
as in the steps 6 and 7 below. Otherwise the next import can find another copy, and the trial is in
conflict. The old review can still conclude its findings.

Save this as `rows.json`:

```json
{"origin": "register-a", "rows": [{
  "trial_id": "7350ccd2700e1d2a8e719bbfc6641c8248dae60a714224bb72a09ef3c9d01be7",
  "plan_digest": "d5759c9c8a60386aab37974228a37a8b9d5127752837cd9b28f4303b8eed19c6",
  "state": "settled", "cap": {"amount": "5", "basis": "billed", "unit": "USD"},
  "held": {"amount": "0", "basis": "billed", "unit": "USD"},
  "spent": {"amount": "3", "basis": "billed", "unit": "USD"},
  "expense_ids": ["expense-1"], "shared_expenses": [],
  "outcome_digest": "028028f6e2310621ead7245f9030b6feb2c6972ab17a6fc82052ec5e73e35fa6",
  "origin": "local"}]}
```

```bash
chmod 600 rows.json
step import-trials rows.json
sed -i.old 's/"revision": 1,$/"revision": 2,/; s/"revision": 1, "limit"/"revision": 2, "limit"/; s/"max_trials": 2/"max_trials": 0/' policy.json
python3 -I -B "$REVIEW" export-trials --policy policy.json
```

Two copies of a trial with other content are both kept, and the trial is in conflict. This stops
every own reservation and every start until `reconcile-trial` confirms one of the copies with evidence.

If the old review shall judge a trial that the later register reserves, keep this order:

1. Save the seal and run `propose` in the old review. The trial needs both.
2. Settle the final grant. It cannot be renewed in the old review once the trial is accepted.
3. Reserve the trial in the later register, but do not start it yet.
4. Bring the reserved row into the old review with `import-trials`. Then run `reserve-trial` there
   with the same plan and grant. This accepts the trial. It adds no hold and no trial to the budget and
   saves only `trial_reservation`, so it works with `max_trials` 0.
5. Start the trial in the later register, and settle it there. In the old review `start-trial` stays
   refused with `trial_not_local`.
6. Import the settled row into the old review and confirm it with `reconcile-trial`.
7. Run `settle-trial` in the old review with exactly the parts of the settlement in the later
   register. It leaves the row as it is and brings the experiment, which `conclude` needs. This is
   the one trial step that is repeated here.
8. Run `conclude`.

If the old review sees the row as started or ended before step 4, it can no longer accept the
trial, and the trial does not count. The journal proves only that seal and hypothesis were saved
before the trial was accepted. When it began is a statement of the later register.

Only the later register watches the start. It has to check that the signal is still present, that
the finding has no decision yet, that the grant is valid and that a required safe case exists.

A renewed grant with the same operator does no harm. If another operator runs the trial, the
decision stays `missing_data` with `grant_mismatch`. Do not offer another grant, role or project
for an accepted trial. That is a conflict, and it closes the event until the owner rules with
`reconcile`.

## Findings that open again

A decided finding is open again if one of its trials has changed since, for example by a late
result. `status` and `scan` list it. Decide it with the latest input. If the latest input no longer
names the finding, decide it with the last input that names it:

1. If this input and hypothesis revision are decided already, run `propose` with the last hypothesis
   again as the next revision. It is accepted without a look at the budget. If the latest input does
   not name the finding, another hypothesis is refused with `hypothesis_not_repeated`.
2. Run `conclude` with this input revision.

The latest input still has to be current. Once a later input was decided, a summary does not count
this decision and names the finding as `finding_not_repeated`.

## Audit of low depths

`freeze-audit` saves the plan before its period starts and before every judgment in it. After the
end `draw-audit` draws the cases from the frozen seed, and with `reviewer` it returns their packets
without the first judgment. `record-audit` saves each answer. `audit-report` gives the missed
signals over the audited cases, or no rate with a reason. Only depths 1 and 2 can be audited.

A confirmed answer that is deeper than the judgment is a miss. `status` and `scan` list it in `audit_misses`, and
`decision` gives `audit_miss_confirmed` for the event. It ends with a decision that was made after the answer,
with an earlier decision that is at least as deep, or with a withdrawal of the answer. So take the next input
and conclude it. `not_counted` of `audit-report` lists the answers that do not count.

After a change of the policy `draw-audit` refuses with `policy_changed` and gives no packet to anybody.
`record-audit` still works, so give all packets to the auditors before you change the policy.

An answer is withdrawn with `withdrawn` and the confirmation of the owner or the coordinator. Always
repeat a withdrawal with its expected head. If the same answer was given again meanwhile, a late
repeat without the head counts as a new withdrawal and withdraws it again. After exit code 3 take
[the steps for a withdrawal](#after-exit-code-3).

## Journal and expected head

The journal is a chain of numbered files. Each one names the digest of the file before it, and no
operation changes or removes one. Keep the last head also outside of this directory. Only a kept
head shows that the last records were removed or that the whole chain was written again.

`--expected-head` refuses a call with `stale_head` if other records follow this head, or if the head
is not in the journal. An equal repeat is accepted if only records of the same call follow. The
check has limits:

- `scan`, `status`, `decision`, `export-trials` and `audit-report` do not check the head.
- `route` and `import-trials` do not check it if they have nothing new to save.
- A call that is refused for another reason does not say whether its head was current.
- Without the option nothing is compared.
- The registry is no part of the journal. The next operation finds a closure that changes
  between the reading and the record.

Pass `empty` only after an answer whose head has the reason `journal_empty`.

### Clock

No record is earlier than the one before it. If two calls run at the same time, the one with the earlier
time can be refused with `clock_earlier`. It has saved nothing. Repeat the call.

If the clock of the host once was far ahead, one record with that time blocks every later write until the
time is reached. This includes the settlement of a started trial. Warnings about losses are still printed,
and `status` and `decision` still answer. Correct the clock and wait until that time. Until then keep the
evidence of a started trial, and never edit the journal.

### After exit code 3

The record can already be saved, for example after `journal_unavailable`. For the withdrawal of an audit
answer do not take these steps, but the ones below them.

1. Repeat the same call with the last known head. Never pass `empty` for a journal that had records: if
   its directory was replaced by an empty one, the call would start a second journal there, while the
   known head is refused with `stale_head`.
2. If this gives `stale_head`, others have written since, or the directory was replaced. Run `status`.
   If `records` is lower there than before, stop and tell the owner.
3. Otherwise repeat the same call with the head of `status`. `unchanged` means that the first call had
   saved it. `done` means that it is saved now.

After the withdrawal of an audit answer the same answer can be given again, and a repeat would withdraw it
too. Run `audit-report` first:

- `withdrawn` has a row with the `answer_digest` of this answer, and its `recorded_at` is not earlier than
  your call: the withdrawal is saved. Do not repeat it.
- There is no such row: your call withdrew nothing. If `records` of `status` is not lower than before,
  repeat the call with the head of this `audit-report`.
- `audit-report` does not finish: wait with the repeat until it does.

`start-trial` is special. Only `done` permits the work. After `unchanged` nobody begins, also if
the answer `done` was lost. Settle the trial with `nothing_ran` if you can prove that no work began, and
with the outcome `unresolved` if you cannot.

If `journal_damaged` appears, stop, keep the directory unchanged and restore it from a copy. Nothing
repairs it. After a conflict (`record_conflict`, `seal_exists`) the key is closed until the owner
confirms the saved record with `reconcile`.

## Shapes of the inputs

This section is for the parts that the first example does not have. The examples belong together: they
have the event and the seal of the first example. Take the names and digests of your own review. All
fields that are shown are required, and no others are accepted.

A malformed part gives only `input_invalid`. The command does not name the field, because the text of a
part can be private. Compare the file with its example here.

| Value | Where it comes from |
|---|---|
| Amount, for example `"5"` or `"5.5"` | A decimal number as text, with its `basis` and `unit`. It has no sign, no exponent and no needless zero, so `"5.0"`, `"5.50"`, `"05"` and `".5"` are refused. Within a review use one pair of basis and unit |
| Names: IDs that are no digest, `metric`, `unit`, `basis`, `factor`, `operator`, `safeguards`, names of settings and of conditions | 1 to 256 characters without a space, a slash, a backslash or a control character |
| Digests | SHA-256 as 64 characters from 0 to 9 and from a to f, in lower case |
| Times | UTC as in `2026-01-01T00:00:00Z`, also with a fraction of a second. No other time zone |
| `revision`, `input_revision` and counts | These are whole numbers, not text. A revision starts at 1 |
| Texts | Not empty and not only spaces. The values in `settings` are texts too, so write `"3"` and not `3` |
| Lists of names or digests | No entry twice. Only `inputs` of an observation can repeat one |
| `{"value": …, "reason": …}` | One of the two is null: a known value, or why there is none. The reason is a name, for example `not_run` |
| `evidence_digest`, `proof_digest`, `source_digest` and other digests of evidence | The SHA-256 of evidence that you keep. The command never reads this evidence |
| `cohort_digest`, `packet_digest`, `seal_digest`, `hypothesis_digest` | The answers of `record-cohort`, `intake`, `seal` and `propose` |
| `worker_id`, `session_digest` | A name for the worker, and the SHA-256 of any fixed name of the session. The coordinator chooses both, also those of the critic, and keeps them the same in the policy and in all records |

### Input, seal and rebuttal

| Field | Allowed values |
|---|---|
| `nature` of an observation | `saving`, `success`, `problem`, `claim` |
| `critical`, `broad`, `mechanism`, `uncertainty` | `yes`, `no`, `unknown` |
| `finding_id` of an observation | A name, but not `event`, and it does not start with `safeguard:` |
| `depends_on` of an observation | Obligations of the coverage record, or an empty list. Write each one as `role:phase:obligation_id`, for example `reviewer:review:give-verdict`. If one of the three has a colon, or if `safeguard:` and the whole are no usable name together, write `obligation-` and the `content_id` of the list of the three |
| `forecast_link` | The `decision_digest` of a decision that this journal has. With it the event of a later implementation names the decision whose forecast it tests. Another digest is refused with `forecast_unknown` |
| `direction` of a cohort | `lower` or `higher` is better |
| `reference`, `range`, `noise` of a cohort | `range` has two amounts. The lower amount comes first. The range contains `reference`, and no end is further from it than `noise` |
| `frozen_at` of a cohort | Not in the future. The cohort is saved before the first input of the event |
| `sources` | The four names of the first example, each with a record or null. `envelope` and `report` are the two records of a [delivery report](USAGE-TELEMETRY.md#delivery-reports), and `coverage` is the [result](OBLIGATION-COVERAGE.md#result) of an obligation check after the action. `interrupted` holds the lists `signals`, `assignments`, `inventory`, `watermarks`, `captures` and `expenses` of unfinished work for `project_signals` in [this module](../scripts/usage_telemetry_outcomes.py). `inventory` can be null |
| `cost` and `quality` of a judgment | `confirmed`, `doubtful`, `unknown` |
| `exposure` of a seal | Names of everything about the case that the critic knew besides the packet. A list with entries is refused with `exposure_declared` |

The packet has an observation without its name and cause. `gap` in it is
`baseline_missing` if the value cannot be compared with the cohort, and otherwise null. The bounds of the cohort belong to its `metric` only, and the packet
names this metric beside them. A value of another metric is not compared with them.

- Choose a `metric` name without an arm label, a cause or an ID, because the critic reads it.
- An observation states no unit. If its value has another unit than the cohort, nobody notices it.

The critic gives `judgment`, `objection` and `exposure`. The coordinator adds the other fields of the seal.

Save this as `rebuttal.json` for `rebut`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1,
 "rebuttal": {"schema_version": 1, "kind": "review_rebuttal",
  "seal_digest": "d67e25d216af48fdb599d39d1455f9e1e7b3cd68f122d4a0bb9f813171921c4f",
  "text": "The cache was cold in both runs.",
  "evidence_digests": ["089b760b351bb31ebe8820048365e02fd68ac8787bd3036bba01267bacc7f318"]}}
```

### Hypothesis

Save this as `hypothesis.json` for `propose`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1, "finding_id": "finding-1",
 "hypothesis": {"schema_version": 1, "kind": "review_hypothesis", "hypothesis_id": "hypothesis-1",
  "revision": 1,
  "seal_digest": "d67e25d216af48fdb599d39d1455f9e1e7b3cd68f122d4a0bb9f813171921c4f",
  "factor": "effort", "mechanism": "The lower effort needs fewer tokens.",
  "forecast": "The cost falls with a warm and with a cold cache.",
  "rejection_condition": "The cost does not fall with a cold cache.",
  "rival": "A warm cache made the run cheap.", "safeguards": ["review"],
  "stop_rule": "Stop after the first pair.",
  "tests": [{"test_id": "warm-cold", "cost": {"amount": "2", "basis": "billed", "unit": "USD"},
    "predictions": {"author": {"warm": "lower", "cold": "lower"},
     "rival": {"warm": "lower", "cold": "unchanged"}}}],
  "cap": {"amount": "5", "basis": "billed", "unit": "USD"}, "remaining_trials": 2,
  "checks": {"cache": "possible", "model": "excluded", "workload": "excluded", "omitted_duties": "excluded"},
  "evidence_digests": []}}
```

| Field | Allowed values |
|---|---|
| `checks` | For the nature `problem`: `symptom` and `earliest_cause`, each `reproduced`, `suspected` or `unknown`. For every other nature: `cache`, `model`, `workload` and `omitted_duties`, each `excluded`, `possible` or `unknown`. A missing or unknown one is refused |
| `predictions` | `lower`, `higher` or `unchanged` for each condition. Author and rival name the same conditions and differ in at least one. With `cache` as `possible` both name both `warm` and `cold` and differ in one of these. Only `cold` alone is refused with `no_distinguishing_test` |
| `cap` | At least the cost of one such test, which also has to fit into the rest of the trial budget |
| `safeguards` | At least one name |
| `revision` | 1, then one more for each new hypothesis of the finding under the same input. With a later input it starts at 1 again |

### Trial plan and grant

A trial needs a finding whose `trial` in the answer of `intake` is `eligible`, or `safe_only` with the
digest of a safe case in the grant. The finding of the first example has `none`, because its evidence is
incomplete. So this example fits only a review with complete evidence.

Save this as `trial.json` for `reserve-trial`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1, "finding_id": "finding-1",
 "plan": {"schema_version": 1, "kind": "trial_plan",
  "hypothesis_digest": "320fe3decb591d33f10370d3d89d2ff7657c21bdfdf677957f452e76912a6d94",
  "cohort_digest": "b5a738ba59c6c4b402e571b56f5077f62e99080d86ebdfaca5d5ca36f24de494",
  "variants": {"control": {"settings": {"effort": "high", "model": "model-1"},
    "input_digest": "74f814157f9fc86953fb704512feedc99e25f851dc6e1d5eb98f83d31954a9e3",
    "copy_id": "copy-1"},
   "candidate": {"settings": {"effort": "low", "model": "model-1"},
    "input_digest": "74f814157f9fc86953fb704512feedc99e25f851dc6e1d5eb98f83d31954a9e3",
    "copy_id": "copy-2"}},
  "isolation_digest": "5f5973b3ac17115e70b9c7aa62fe2f0fc6d0e27be03d0104e05412d66ed897ac",
  "factor": "effort",
  "criterion": {"rejection_condition": "The cost does not fall with a cold cache.",
   "frozen_digest": "bfc0b2814baa2beb02058ea6b0ac2662e5fb6c5f08538980ebb10b5d4c130df4"},
  "cap": {"amount": "5", "basis": "billed", "unit": "USD"},
  "stop_rule": "Stop after the first pair.", "tasks": ["task-a"]},
 "grant": {"schema_version": 1, "kind": "trial_grant", "grant_id": "grant-1",
  "trial_id": "64cbd0f8fbf069772b646a0d8eaabb05fd1b5cb03d2bf3b410adf8d9b23bdb83",
  "plan_digest": "b3090695383b4e9de81d98d65326888cf1feca9b60224c3d62523c6177358a05",
  "operator": "operator-1", "cap": {"amount": "5", "basis": "billed", "unit": "USD"},
  "safe_case": null, "expires_at": "2099-01-01T00:00:00Z"}}
```

| Field | Meaning |
|---|---|
| `variants` | They differ in exactly the setting that `factor` names. The `input_digest` is equal and the `copy_id` is not |
| `isolation_digest` | Evidence that the two copies are isolated |
| `rejection_condition`, `stop_rule`, `factor` | The same as in the hypothesis. The cap is not higher than there |
| `frozen_digest` | The field with this name in the report of the [economics command](WORKFLOW-ECONOMICS.md#example) for the plan of the trial |
| `operator` | The worker who runs the trial. Not the critic, the coordinator or the author |
| `grant` | It has the `trial_id`, `plan_digest` and `cap` of the plan. `expires_at` is still to come at the reservation and at the start. `safe_case` is null or a digest |
| `role` beside `plan` | `original`, which is the default, or `replication` |
| `project_id` beside `plan` | The project of the task that the trial uses. It is the `project_id` in the plan of the economics request, otherwise the decision has the gap `project_differs`. The default is the project of the review |
| `authorization_digest` beside `plan` | The `authority.digest` in the plan of the economics request. That is the digest of the [authority document](WORKFLOW-ECONOMICS.md#inputs) of the trial. Without it the decision has the gap `authorization_missing`, and with another one `authorization_differs`. A trial of another project then does not count |

`start-trial` needs `trial_id` and the same `grant`. This prints the two digests of the grant:

```bash
python3 -I -B - trial.json <<'END'
import json, os, sys
sys.path.insert(0, os.path.join(os.environ["ORCHESTRAIL_HOME"], "scripts"))
from retro_trials import trial_id
from usage_telemetry_contract import content_id
plan = json.load(open(sys.argv[1]))["plan"]
variants = {name: {part: row[part] for part in ("settings", "input_digest")}
            for name, row in plan["variants"].items()}
print(json.dumps({"plan_digest": content_id(plan), "trial_id": trial_id(
    plan["hypothesis_digest"], plan["cohort_digest"], content_id(variants),
    content_id(plan["criterion"]))}))
END
```

### Experiment and expenses

Save this as `settle.json` for `settle-trial` with a result:

```json
{"trial_id": "64cbd0f8fbf069772b646a0d8eaabb05fd1b5cb03d2bf3b410adf8d9b23bdb83",
 "outcome": "settled", "reason": null,
 "evidence_digest": "52f7827b790a745c878eb8705fbc6e5fb11f3267335c582b7d1214f8a1c88ae5",
 "expenses": [{"expense_id": "trial-cost-1",
   "source_digest": "3b97a2d0c858984c79027effbb8ff28bff5be56a0ff1a6c7bcce1da9c2985c4a",
   "costs": [{"basis": "billed", "unit": "USD", "value": "3", "reason": null}]}],
 "shared_expenses": [],
 "experiment": {"reason": null,
  "value": {"schema_version": 1, "kind": "experiment_result",
   "trial_id": "64cbd0f8fbf069772b646a0d8eaabb05fd1b5cb03d2bf3b410adf8d9b23bdb83",
   "operator": "operator-1",
   "settings": {"control": {"effort": "high", "model": "model-1"},
    "candidate": {"effort": "low", "model": "model-1"}},
   "commands": ["run the task"], "sample": ["task-a"],
   "outcomes": [{"task_id": "task-a", "variant": "control", "value": "accepted", "reason": null},
    {"task_id": "task-a", "variant": "candidate", "value": null, "reason": "not_run"}],
   "expenses": [{"expense_id": "trial-cost-1",
     "source_digest": "3b97a2d0c858984c79027effbb8ff28bff5be56a0ff1a6c7bcce1da9c2985c4a",
     "costs": [{"basis": "billed", "unit": "USD", "value": "3", "reason": null}]}],
   "shared_expenses": [], "request": {},
   "reported_digest": "47f03061b2f4d21444d8eee0b3b858ec0c63198fcaf873c829651190bd478e7e"}}}
```

`request` is the complete [economics request](WORKFLOW-ECONOMICS.md#inputs) of the trial, and
`reported_digest` is the `content_id` of its report. The empty request here only shows the place. It is accepted
with the gap `losses_incomplete`, and a decision that rests on it is `missing_data`.

| Field | Meaning |
|---|---|
| `expenses` | The same list inside and outside of the experiment. Each expense has a cost in the basis and unit of the cap |
| `shared_expenses` | `expense_id` and `paid_by`, the ID of the settled trial that paid for it |
| `reason` beside `outcome` | Null with a result. Without a result `experiment.value` is null, and `reason` stands in both places: `nothing_ran`, `stopped`, `result_lost` or `result_incomplete` |
| `outcome` | `settled`, or `unresolved` if nobody knows whether the work began or how it ended. An unresolved trial has no `experiment` and no expenses, and its `reason` is free text |

Save this as `nothing-ran.json` for `settle-trial` of a started trial with proof that no work began:

```json
{"trial_id": "64cbd0f8fbf069772b646a0d8eaabb05fd1b5cb03d2bf3b410adf8d9b23bdb83",
 "outcome": "settled", "reason": "nothing_ran",
 "evidence_digest": "e6e8ad045d3f8f307c3a444c4041361993fd3e82843c8ee76ce3e9f9b099e5e0",
 "expenses": [], "shared_expenses": [], "experiment": {"value": null, "reason": "nothing_ran"}}
```

Save this as `release.json` for `release-trial` of a reserved trial:

```json
{"trial_id": "64cbd0f8fbf069772b646a0d8eaabb05fd1b5cb03d2bf3b410adf8d9b23bdb83",
 "proof_digest": "674ca09b01c08237fb321661156f86ceef2c667678a91e194f871a3c98aca190",
 "reason": "The start was refused."}
```

### Accepted debt

`status` lists a trial that cost more than its cap in `debts`. To accept the debt, raise the `revision` of
the budget and of the policy, and add an entry with `trial_id`, `debt` and `evidence_digest`:

```text
"accepted_debts": [{"trial_id": "64cbd0f8fbf069772b646a0d8eaabb05fd1b5cb03d2bf3b410adf8d9b23bdb83",
  "debt": {"amount": "2", "basis": "billed", "unit": "USD"},
  "evidence_digest": "0c7eb07aca27b584cc96ce3b49b9e9413f87a33bbd919d7b6a7aedb3e8a599c0"}]
```

`debt` is exactly the `debt` of `status`, and `evidence_digest` belongs to the approval of the owner. With null
as its digest, or with another amount, the debt is not accepted. `accepted` in `debts` shows the result.

### Notice

Save this as `notices.json` for `route`:

```json
{"notices": [{"schema_version": 1, "kind": "review_notice", "notice_id": "notice-1",
   "project_id": "project-1", "root_assignment": "root-1", "finding_id": "finding-1",
   "evidence_revision": 1,
   "evidence_digest": "578f08aee764d6205ac73a4177f7babdcee121c69388666da59e45152aa232ac",
   "critical": "no", "duty": null, "references": ["report-1"]}]}
```

`critical` is `yes`, `no` or `unknown`. `duty` is null, or `kind` (`event`, `role` or `critic`) with a
`duty_id`. `root_assignment` is null if the assignment is not known. Raise `evidence_revision` with new
evidence.

### Decision and summary

`cause` of `conclude` is `reproduced`, `suspected` or `unknown`, which is the default. `remedy`,
`across_projects` and `without_critic` are true or false. `used_inputs` are digests of inputs that were
used before. `duration_ms` is the time that the review took. A whole number or null is allowed.

Save this as `scope.json` for `summarize`:

```json
{"scope_id": "scope-1", "inventory": ["task-1"], "managed": true,
 "receipts": [{"task_id": "task-1",
   "event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
   "state": "terminal",
   "evidence_digest": "be762e146bdd6e56a46af024581f63a1e6a9523bb64e3246b4d3a7b6ebbc6310"}],
 "acceptance": {"state": "accepted",
  "evidence_digest": "99d835570b0c4d9815cc7f1249ee50a21f8209c9ddcf253eda7ba65c604eab11"}}
```

`state` of the acceptance is `accepted`, `open` or `unknown`, and that of a receipt is `terminal`, `open`
or `unknown`. `accepted` and `terminal` need an evidence digest, and the other states can have null. With
`managed` as false `receipts` is an empty list.

### Tasks and totals of a summary

- An event keeps the first task that a decision named. If a link is corrected later, its cost does not move.
  `moved_tasks` of `intake`, `scan`, `decision` and `summarize` lists such an event.
- `unassigned` names every event that was taken with `intake` and belongs to no single task. Its cost and its
  findings are in no summary.
- A notice that was never taken is not mentioned by `summarize`. Only `scan` lists it. Before `summarize`, run
  `scan`: it has to show nothing for the tasks of the scope, and no notice without a task that can belong to them.
- `accepted` names the tasks that their owner has accepted. It says nothing about the conclusions of the review.

### Audit plan and answer

Save this as `audit.json` for `freeze-audit`:

```json
{"plan": {"schema_version": 1, "kind": "audit_plan", "audit_id": "audit-1", "depths": [1, 2],
  "start": "2099-01-01T00:00:00Z", "end": "2099-02-01T00:00:00Z", "seed": 7, "sample_size": 2,
  "budget": {"amount": "10", "basis": "billed", "unit": "USD"},
  "frozen_at": "2026-01-02T00:00:00Z"}}
```

`depths` is always `[1, 2]`. `frozen_at` is not in the future, and `start` is. `end` is after `start`.
`audit_id` has only ASCII characters. `seed` is a whole number, and `sample_size` is at least 1.

Save this as `answer.json` for `record-audit`:

```json
{"audit_id": "audit-1", "confirmed_by": "owner-1", "expenses": [],
 "answer": {"schema_version": 1, "kind": "audit_reassessment", "case": 1,
  "packet_digest": "d56bcd905eec2bf8418b6a220bbe286abd45b74ab2019f70b576b1eb2868f4cd",
  "reviewer": {"worker_id": "auditor",
   "session_digest": "396aff530dcd5d0c747a58e7637d95edbfe1ec42a087808aa25e81fd6032c83a"},
  "depth": {"value": 2, "reason": null},
  "confirmation_digest": "5686a62b122ba99e8fe9151e5421d17758ca960021dfb346a6bd19cbd6218eec"}}
```

`case` is the number of the packet in the answer of `draw-audit`. `packet_digest` is the `content_id` of
its `packet`, built with the function that is imported above. The value of `depth` is from 1 to 5. An entry of `expenses` has the fields of a
trial expense and also `case`. `confirmation_digest` can be null. With a digest `confirmed_by` is the
owner or the coordinator. A withdrawal has `audit_id`, `withdrawn` with the digest of the answer, and
`confirmed_by`.

### Reconciliation

`status` lists open conflicts with `record_kind`, `key` and `offered_digest` for `reconcile`. Only the owner
is accepted in `reconciled_by`, and `evidence_digest` belongs to the reason of this ruling. The
answer of `import-trials` lists the copies of its trials with the `row_digest` for `reconcile-trial`.

## Reason codes

Look here for each code of `reasons`, `escalations`, `gaps`, `refused`, a decision or a summary. Search the
page for the code. The tables follow the steps of a review, and the codes that come from
other tools stand at the end. A `reason` that you wrote into an input yourself is shown as you wrote it. `withheld` of a packet has
names of fields that the critic does not see, and no codes.

"Take the next input" means: run `intake` with the next `input_revision`, let a critic seal it, and run
`conclude`. "Correct" means: change the file and repeat the call.

A refused record is not saved. But a call that writes two records can have saved a first record before the
refusal: `reserve-trial` and `start-trial` a new trial budget, and `conclude` a recomputation. Compare the
`head` of the answer with the one before the call. An equal head means that nothing was saved. Another
one can also come from another caller, so read `status`. After the correction repeat the call with the new head.

### Call, policy and journal

| Code | Meaning | Way on |
|---|---|---|
| `arguments_invalid` | The command line is wrong | Compare it with [the command](#command) |
| `input_unavailable` | The input file cannot be read, or it is not private | Give a regular file with mode 0600 outside of a log store |
| `input_invalid` | A part is malformed, missing, unknown or too large | Compare the file with its [example](#shapes-of-the-inputs) |
| `input_malformed` | An escalation: a critical finding stands in an input that is otherwise malformed | Tell the owner, then correct the input |
| `policy_missing` | There is no policy file | Ask the owner for a policy |
| `policy_unavailable`, `policy_invalid` | The policy cannot be read, or a field of it is wrong | Correct the [policy](#policy) |
| `policy_disabled`, `retention_unconfirmed` | The owner has not enabled the review, or has not approved that records are kept | Ask the owner. Reading still works |
| `policy_changed` | The saved record belongs to another policy, or the policy has changed during the call | The record stays. For a saved decision see [above](#read-a-decision). To judge under the present policy, take the next input. `draw-audit` gives no packet any more, see [the audit](#audit-of-low-depths) |
| `stale_head` | Other records follow the expected head, or the journal does not have it | Run `status`, read what is new and repeat the call with its head |
| `stale_revision` | The input is not the latest one, a revision is not the next one, or the budget has a lower revision than the last saved one | Use the latest input, the next number or the present budget |
| `clock_earlier` | The time of the call is earlier than the last record | See [the clock](#clock) |
| `repeat_call` | Other writers were faster 25 times | Repeat the call |
| `record_conflict`, `seal_exists` | The key is saved with other content. A conflict was recorded | The owner confirms the saved record with `reconcile`. New content needs the next revision |
| `key_conflicted` | The event, its cohort or the audit has an open conflict | `status` lists it in `conflicts`. The owner ends it with `reconcile` |
| `conflict_unknown` | `reconcile` names no conflict of the journal | Copy the three values from `conflicts` of `status` |
| `authority_missing` | The named person may not confirm this, or has judged the case. As a gap of a decision: an action had no authority document | Let the owner confirm, or the coordinator where that is allowed. For the gap, correct the obligation check and take the next input |
| `journal_unavailable` | The directory is missing, not private or was replaced. The record can be saved already | Follow [the steps after code 3](#after-exit-code-3) |
| `journal_damaged` | The chain does not hold. The next row names why | Stop, keep the directory and restore it from a copy |
| `chain_broken`, `record_invalid`, `record_missing`, `foreign_entry`, `revision_order`, `time_earlier` | What is wrong beside `journal_damaged`: the order, a changed file, a missing file, a file that does not belong there, a wrong revision or a time that runs back | As above. Never repair a file by hand |
| `unsupported_version` | A record of the journal or the registry has a version that this program does not know | Use the program that wrote it |
| `journal_empty` | A reason of the head: the journal has no record yet | Pass `empty` as the expected head |
| `not_read` | A reason of the head: the call ended before the journal was read | Correct the named reason first |
| `module_unavailable` | A file of the program is missing | Use a complete checkout |
| `output_failed`, `unexpected_failure` | A warning on the error stream: the answer was not printed completely, or the program failed | Follow [the steps after code 3](#after-exit-code-3) |

### Cohort, input and notice

| Code | Meaning | Way on |
|---|---|---|
| `reference_outside_range`, `range_outside_noise` | The bounds of the cohort contradict each other | Correct `range`, `reference` or `noise` |
| `cohort_not_frozen` | The cohort is unknown, is dated in the future or was saved after the first input of the event. Or a plan names another cohort than its input | Name a cohort that was saved before the first input, or null. In a plan name the cohort of the input. Without a cohort no trial is possible |
| `subject_unknown` | The registry has no event with this ID | Copy the ID from `scan` |
| `registry_unavailable`, `registry_damaged`, `registry_unmapped` | The registry of the finishes cannot be read, does not hold or belongs to another project | See [its repair](FINALIZATION-EVENTS.md#repair-of-a-damaged-registry), or correct `registry` or `project_id` of the policy |
| `source_differs` | A source belongs to another project, task or result | Give the sources of this event |
| `report_unavailable`, `coverage_unavailable`, `records_unavailable` | The report with its envelope, the coverage record or the records of unfinished work are malformed | Build the source again, or give null, which leaves a gap |
| `recursive_subject` | The input is about a review | A review never judges a review |
| `reserved_finding_id` | A finding is named `event` or starts with `safeguard:` | Choose another name |
| `forecast_unknown` | `forecast_link` is no decision of this journal | Give the `decision_digest` of a saved decision, or null |
| `inputs_changed` | The closure, a source or a trial is not the one of the saved step any more | Take the next input. If only a trial has changed since the decision, run `propose` with the same hypothesis as the next revision and then `conclude` |
| `input_missing` | The journal has no input with this event and revision | Run `intake` first |
| `finding_unknown` | The input has no such finding. As a gap of a decision: a change after a finding does not say which one | Use a name from the answer of `intake`. For the gap, correct the obligation check and take the next input |
| `notice_invalid` | A notice is malformed. The others are taken | Correct this notice |
| `notice_conflict` | The ID of a notice is saved with other content | Give the new notice an ID of its own |
| `root_missing` | A notice names no root assignment, so it cannot be joined with others | Look at it by hand, or name the assignment in a new notice |
| `reconciliation_required` | Two notices have the same key and different evidence | Compare the evidence. Send the valid one with a higher `evidence_revision` |

### Depth of a finding

| Code | Meaning | Way on |
|---|---|---|
| `critical_before_closure`, `critical_risk` | An escalation: the finding is critical, before or after the verified finish | Tell the owner at once. Then review it. A trial needs a safe case |
| `mandatory_safeguard_lost` | A mandatory safeguard was lost. No saving or success can stand beside it | Tell the owner. Repair the safeguard outside of the review |
| `critical_notice` | An escalation: a notice is critical | Tell the owner at once |
| `provisional_signal` | The finish is not verified yet, so the depth is 2 | Take the next input after the verified finish |
| `broad_claim` | The finding claims more than its own case | It needs a replication on another task |
| `plausible_departure` | The value is beyond the noise, and a mechanism is known | Test it with one trial |
| `ordinary_result` | The value is in the range of the cohort and nothing is open | Let the critic check cost and quality, then conclude the finding `event` |
| `baseline_missing` | There is no cohort, or it does not fit the metric or the value | Name a cohort that was saved before the first input. Otherwise it stays a gap |
| `mechanism_missing` | Nobody can say what caused the departure | Look for the mechanism, then take the next input with `mechanism` as `yes` |
| `critical_unknown`, `broad_unknown` | Nobody has said whether the finding is critical or broad | Find out, then take the next input |
| `competing_explanation` | Another explanation is still possible | Separate the two. Then take the next input with `uncertainty` as `no` |
| `inside_noise` | The value is outside of the range and within the noise | Nothing is shown. Collect more results |

### Seal, draft and hypothesis

| Code | Meaning | Way on |
|---|---|---|
| `packet_differs` | The seal is about another packet | Give the critic the `packet` of this input |
| `exposure_declared`, `critic_exposed` | The critic knew more than the packet, or saw the draft before | Take another critic |
| `critic_not_independent` | The critic or auditor is the author, the coordinator or the experimenter | Take somebody else. If the policy was changed later, see [the roles](#roles) |
| `role_unknown` | The policy names no author or coordinator | Complete `roles` of the policy |
| `seal_missing` | The input has no seal | Run `seal`, or end with `conclude` and `without_critic` |
| `decision_exists` | The question is decided already | After a decision without a critic, take the next input for a review with one. For a trial, run `propose` with the next revision first |
| `draft_missing` | The input names no draft | There is nothing to disclose. Go on without this step |
| `draft_changed` | The text is not the one of `draft_digest` | Give the exact text, the last line break included |
| `disclosure_missing` | The input names a draft that was not disclosed | Run `disclose` |
| `seal_differs` | A rebuttal or hypothesis names another seal | Copy `seal_digest` from the answer of `seal` |
| `check_missing`, `check_unknown` | A check of the hypothesis is absent or unknown | Do the check, then correct [`checks`](#hypothesis) |
| `rival_not_distinct` | The rival says the same as the mechanism | Name another explanation |
| `no_distinguishing_test` | No test tells the rival apart, or none fits into the cap and the rest of the budget | Add such a test, or make it cheaper |
| `hypothesis_not_repeated` | The latest input does not name this opened finding, so only its last hypothesis is accepted | Propose the last hypothesis as the next revision |

### Reserving and starting a trial

| Code | Meaning | Way on |
|---|---|---|
| `hypothesis_missing` | The latest hypothesis of this finding and input is not the one of the plan | Run `propose`, or correct `hypothesis_digest` |
| `plan_mismatch` | Factor, stop rule, rejection condition or cap do not fit the hypothesis, or the result belongs to another plan | Correct the plan or the result. A result of another plan does not count |
| `factor_not_single` | The variants differ in more or less than the named factor | Let them differ only there |
| `copies_not_isolated` | The variants share a copy, or the isolation has no evidence | Use two copies and give `isolation_digest` |
| `not_eligible` | The finding permits no trial | End with `conclude`, or take the next input with complete evidence |
| `safe_case_missing` | A trial of a critical finding needs a safe case | Give its digest in the grant |
| `signal_vanished` | The latest input does not name the finding, or the closure has changed | Release a reserved trial. Take the next input |
| `grant_missing` | The trial has no grant | Ask the owner for one |
| `grant_mismatch` | The grant is about another plan, trial or cap, or somebody else ran the trial | Get a grant for exactly this plan. A result of another operator does not count |
| `grant_expired` | The grant has ended | Get a new grant and repeat the call with it. For an accepted trial see [the handover](#handing-over-the-register) |
| `operator_not_separate` | The operator is the critic, the coordinator or the author | Let somebody else run the trial |
| `budget_missing` | The policy has no trial budget | The owner adds one |
| `budget_revision_conflict` | The budget has changed and has the same revision | Raise its `revision` |
| `budget_exhausted` | Spent and held amounts would pass `limit` | Settle or release a trial, or the owner raises `limit` |
| `trials_exhausted` | `max_trials` is reached | Release a trial that did not start, or the owner raises the number. After a handover only the later register goes on |
| `budget_debt` | A trial has cost more than its cap | The owner [accepts the debt](#accepted-debt) in this register |
| `cohort_budget_exhausted` | The trials of the cohort would pass the budget of the cohort | Take a smaller cap, settle or release another trial, or conclude. If `start-trial` says so, release the trial |
| `hypothesis_trials_exhausted` | The hypothesis permits no further trial | Only a changed hypothesis helps. A higher `remaining_trials` does not |
| `basis_mismatch` | Two amounts have another basis or unit: budget, cap, cost or budget of the cohort | Use one pair everywhere. A cohort cannot be corrected after the first input, so then conclude without a trial |
| `duplicate_trial` | The equal trial exists already, also if it was released | Propose a changed hypothesis. A plan with another task input is another trial too |
| `original_exists` | Another original trial of this question is open or has a result | Settle it and conclude, or reserve this one as `replication` |
| `trial_not_local` | Another register has reserved the trial | Start it there |

### Ending a trial and joining registers

| Code | Meaning | Way on |
|---|---|---|
| `reservation_missing`, `trial_unknown` | The register has no trial with this ID | Copy the ID from `trials` of `status` |
| `proof_missing` | `release-trial` has no proof | Prove that nothing began. Otherwise settle it as `unresolved` |
| `trial_not_started` | The trial is only reserved | Release it, or start it first |
| `trial_started` | The trial has started and has no result. It cannot be released, and no copy without a start can be confirmed | Settle it, or confirm the copy that shows the start |
| `trial_unresolved` | Nobody knows how the trial ended | Settle it as soon as somebody knows |
| `trial_closed` | The trial is settled or released | Nothing is left to do |
| `trial_conflict` | A trial of the register has two contents, which stops every reservation and start | Confirm one copy with `reconcile-trial` |
| `trial_not_conflicted` | The trial has no conflict | Nothing is left to do |
| `spent_would_fall` | The chosen copy has spent less than another one | Confirm the copy with the highest amount |
| `evidence_missing` | A settlement, a signal or a replication has no evidence | Give its digest, or name the evidence in the economics request |
| `expenses_not_allowed` | An unresolved trial cannot have expenses | Leave them out, and give them with the settlement |
| `expense_mismatch` | The expenses in and beside the experiment differ, or one stands there twice | Give the same list in both places |
| `expense_known` | The expense was paid by another trial | Move it to `shared_expenses` |
| `payer_unknown` | No settled trial has paid the shared expense | Settle the paying trial first, or correct `paid_by` |
| `expense_unknown` | The amount of an expense is not known | Find the amount. In a settlement it is needed, elsewhere the total stays unknown |
| `origin_reserved` | `origin` is `local`, which only this register can use | Give the other register a name |

### Results of a trial in a decision

| Code | Meaning | Way on |
|---|---|---|
| `trial_missing` | No original trial has tested the finding | Run one, or accept `missing_data` |
| `trial_reserved` | The trial of the finding has not started | Run or release it, then decide the [opened finding](#findings-that-open-again) |
| `trial_conflicted`, `trial_changed`, `result_replaced`, `result_not_decided` | A trial has changed since the decision: it is in conflict, is in another state, has another result, or has a first or late result | Confirm a copy if there is a conflict. Then decide the [opened finding](#findings-that-open-again) |
| `result_incomplete`, `settings_missing`, `commands_missing`, `sample_missing`, `outcome_missing`, `costs_missing` | The experiment lacks the named part, or has no result | A settled result is not corrected. Only a trial of a changed hypothesis can give another one |
| `recomputation_missing` | The economic report could not be built again from the request | Check the request with the [economics command](WORKFLOW-ECONOMICS.md#inputs) before you settle the next trial |
| `recomputation_conflict` | The report that was built again differs from `reported_digest`. As a gate of the report: two calculations differ | Look for the cause. The result does not count |
| `verdict_undecided` | The report confirms and rejects nothing | Read the [codes of the report](#codes-of-other-tools) beside it. The command has no verifier, so there it is always undecided |
| `verdict_rejected` | The candidate is dearer or has lost something | This is a result. Do not use the candidate |
| `verdict_confirmed` | The candidate is cheaper without a loss | This is a result. It still permits nothing |
| `candidate_loss_stated` | An escalation: the result states a loss of the candidate, proven or not | Tell the owner, and look at the loss before anything else |
| `losses_unread`, `losses_incomplete`, `harm_unknown` | The losses could not be read, or only in part, or the report does not know whether there was harm | Check the evidence by hand. Silence is no proof that nothing was lost |
| `cause_not_reproduced` | The finding is critical, and its cause is not reproduced | Reproduce it, propose a changed hypothesis and conclude with `cause` as `reproduced` |
| `earliest_cause_reproduced` | The earliest cause of the problem is reproduced | This is a result. Repair it outside of the review |
| `verifier_unavailable` | The verifier of the calling program has failed | Repair it and repeat the call |
| `authorization_missing`, `authorization_differs`, `project_differs` | The trial states no authorization, or its authorization or project is not the one of the result. For a notice: it belongs to another project | It was fixed with the reservation. State it correctly in the next trial. Send a notice to its own project |
| `plan_differs` | The confirmed copy of the trial has another plan than the reservation | The result does not count. A changed hypothesis can be tested again |
| `trial_basis_changed`, `other_hypothesis_tried` | A trial of this finding belongs to another cohort, nature, metric or input, or to another hypothesis | It is only named. Nothing is to do |
| `other_trial_open` | Another trial of this finding has no result yet | Settle it. Then decide the finding again |
| `original_repeated`, `original_not_single` | The question has several original trials, or several with a result. Two results together confirm nothing | Only a changed hypothesis with one original can be confirmed |

### Claims beyond one trial

These codes say why a decision is not `replicated_practice` or `supported_candidate`. They take nothing from
a narrower result.

| Code | Meaning | Way on |
|---|---|---|
| `untouched_task_missing` | No replication used a task that nobody had used before | Reserve a trial as `replication` with a new task input |
| `second_project_missing`, `project_not_independent` | The replication is not from a second project with an authorization of its own | Replicate in such a project |
| `replication_unconfirmed` | The replication does not confirm the result | Read its own reasons |
| `candidate_differs`, `comparison_differs` | The replication tests another candidate or another comparison | Replicate the same comparison |
| `control_differs` | The control of the replication is another one | It limits the claim. Name it beside the result |
| `cells_unsupported`, `claim_not_broad` | The replication covers fewer kinds of tasks, or one of the results holds only for some of them | Claim less, or replicate the missing kinds |
| `evidence_shared` | Both trials rest on the same evidence | Replicate with evidence of its own |
| `holdout_used`, `holdout_unknown` | The tasks that were kept back were used before, or nobody knows it for another trial | Keep other tasks back for the replication |
| `subject_missing` | A result does not say what was compared | Give a complete request in the next trial |

### Other gaps of a decision

| Code | Meaning | Way on |
|---|---|---|
| `evidence_incomplete` | A source is missing or names a gap. As a gate of the report: its evidence is not complete | Read the gaps beside it, complete the source and take the next input |
| `report_missing`, `coverage_missing` | There is no delivery report or no coverage record | Take the next input with it |
| `coverage_not_finished` | The coverage record is from before the action | Check again after the action |
| `expenses_incomplete` | The report does not know every expense | Complete the report |
| `task_unidentified` | No single task is linked to the notice | Take the next input when its result is linked to a task |
| `result_unidentified` | Nobody can say whether the unfinished work belongs to this event | Link the result to its task. Until then its cost is not counted |
| `safeguard_unproven` | A mandatory safeguard is unknown or has no evidence | Prove it with a new obligation check |
| `closure_not_verified`, `provisional` | The finish or its parent is still open | Take the next input after the verified finish |
| `critic_missing` | No accepted seal exists | Take the next input with a critic |
| `critic_doubt` | The critic did not confirm cost and quality. The decision is still `verified` | Read `objection` before you use the decision |
| `positive_not_allowed` | The evidence, the finish or a critical finding permits no positive result | Remove the cause that is named beside it |
| `not_recorded` | `duration_ms` was not given | Nothing is to do. A repeat does not add it |
| `cohort_missing` | The packet has no cohort, so it has no bounds | The critic judges without them |
| `amount_absent` | An expense has no cost in this basis and unit, so the packet has no total | Use one pair of basis and unit |
| `unnamed_gap`, `unnamed_reason` | The packet hides a name that is no code, because it could tell the critic something | Nothing is to do |

### Saved decisions

| Code | Meaning | Way on |
|---|---|---|
| `decision_missing` | The event has an input and no decision with these values | Run `conclude`, or ask with fewer values |
| `input_replaced` | The event has a later input | Read the decision of that input, or conclude it. If that input does not name the finding, see [when nothing is open](#read-a-decision) |
| `hypothesis_replaced` | The finding has a later hypothesis | Read or make the decision about that one |
| `finding_reopened` | A trial of the finding has changed since | See `undecided_results` in the same answer, and decide the [opened finding](#findings-that-open-again) |
| `subject_changed` | The finish, its task or its delivery is not the one of the decision any more | Take the next input |
| `audit_miss_confirmed` | A confirmed audit answer is deeper than the judgment of this event | Take the next input, or withdraw a wrong answer |

### Summary

| Code | Meaning | Way on |
|---|---|---|
| `input_not_decided` | The latest input of an event has a finding without a decision | Run `conclude` for it |
| `review_missing` | A task has no verified review of its latest finish, or a notice was linked to it after the review of the notice | Take the next input of the event, with a critic for a finish |
| `task_missing` | A task of the scope has no finish in the registry | Wait for the finish, or use another scope |
| `task_unlisted` | An event of the scope has decisions for a task outside of it | Use a scope with this task too |
| `closure_unverified` | A finish of a task is not verified | Wait for a verified one |
| `conflict_open` | Two records about a task contradict each other, or a record that an earlier summary has named is missing or changed | Give the record as it was. If one event has decisions for two tasks, [nothing ends it](#limits-of-a-local-record) |
| `acceptance_missing`, `receipt_missing` | The acceptance or the receipt of a task is open or not given | Get it, then repeat `summarize` |
| `assessment_unverified`, `review_provisional` | A counted decision has no critic, or was made before the finish was settled | Take the next input |
| `version_not_reviewed` | A counted decision is about an earlier version of the finish | Take the next input to judge the present one |
| `finding_not_repeated` | A later input does not name a finding that was decided before | Look whether it has vanished or was forgotten |
| `expense_conflict` | An expense has two amounts, so its total is withheld | Correct the source, until every copy has the counted amount |
| `expense_unpriced`, `basis_not_stated` | An expense has no amount at all, or none in this basis and unit | Complete the source |
| `result_reopened`, `defect_recorded`, `closure_changed`, `review_changed`, `expenses_changed` | `cause` of a further summary: what has changed since the last one. `review_changed` is also a gap of a coverage record: its review list was changed | Nothing is to do. For the gap, repeat the obligation check with the unchanged list |

### Audit

| Code | Meaning | Way on |
|---|---|---|
| `plan_missing`, `draw_missing` | The audit has no saved plan or no draw | Run `freeze-audit` or `draw-audit` first |
| `plan_too_late` | The period of the plan has begun, or a decision was saved in it before | Freeze a plan for a later period |
| `interval_open` | The period has not ended | Draw after `end` |
| `reviewer_not_independent` | The auditor has judged this finding before | Give the case to another auditor |
| `answer_exists` | The equal answer is saved and counts | Nothing is to do |
| `answer_unknown` | No answer with this digest counts | Copy `answer_digest` from the answer of `record-audit` |
| `critical_audit_answer` | An escalation: an auditor has found depth 5 | Tell the owner at once, who confirms or withdraws it |
| `audit_missing`, `audit_incomplete` | No case, or not every case, has a settled answer | Record the missing answers and confirmations |
| `no_eligible`, `no_cases` | The period, or this depth, has no judgment to audit | Nothing is to do. There is no rate |
| `audit_budget_exhausted` | The expenses have used up the budget of the audit | Plan another audit with a higher budget |
| `expense_missing` | A drawn case has no expense, so the cost of the depth is unknown | Give the expenses with the answers |

### Codes of other tools

A decision takes over the gaps of its sources and the reasons of an economic report. The review cannot end
them. Correct the source with its own tool, build it again and take the next input. A settled trial keeps
its report, so there only another trial helps.

Gaps of a [delivery report](USAGE-TELEMETRY.md#read-a-report) or of unfinished work:

| Code | Meaning | Way on |
|---|---|---|
| `assignment_missing`, `assignment_unattempted`, `assignment_unlisted`, `no_assignments`, `inventory_absent` | Planned and seen assignments do not agree, or one of the lists is missing | Complete the inventory and the assignments |
| `attempt_missing`, `attempt_status_unknown`, `attempt_unexpected`, `attempt_unlisted`, `nonstart_contradicted` | Planned and seen attempts do not agree, or the state of one is not known | Complete the records of the attempts |
| `capture_absent`, `capture_loss`, `epoch_missing`, `phase_missing`, `sequence_missing`, `watermark_unproven` | The recording has gaps, or nobody can prove that it is complete. `phase_missing` is also a gap of a coverage record: the tests are missing in it | Add the missing captures. What was never recorded stays unknown |
| `assignment_conflict`, `attempt_conflict`, `signal_conflict`, `watermark_conflict`, `conflict` | Two records about the same thing differ | Find out which one is right, and give only this one |
| `expense_absent`, `expense_unattributed`, `price_missing`, `no_price_basis`, `unpriced_attempt` | An expense, its owner or its price is missing | Add the missing expense, its attempt or its price |
| `coverage`, `coverage_incomplete`, `coverage_unknown`, `gap`, `decision_unresolved` | The report itself has gaps, or the acceptance of a result is not decided | Read the gaps of the report |
| `lint_unknown`, `lint_unstable`, `observation_after_cutoff` | The log was not checked, has changed during the check, or has entries after the cutoff | Build the report again |

Gaps of a [coverage record](OBLIGATION-COVERAGE.md):

| Code | Meaning | Way on |
|---|---|---|
| `authority_changed`, `authority_revoked`, `reservation_exhausted`, `reservation_unknown` | A research or protective action had no valid authority or no rest of its reservation | Get the authority from the owner |
| `scope_missing`, `source_missing`, `source_repeated`, `source_unauthorized`, `source_unavailable`, `pin_changed` | The section of an authority cannot be read or is not permitted, or a pinned instruction has changed | Name the present, permitted section and check again |
| `obligations_missing`, `evidence_conflict`, `transfer_conflict` | The acting role has no obligation, or two proofs or transfers contradict each other | Correct the input of the check |
| `change_unknown`, `interface_unknown`, `interface_unnamed`, `publication_excluded`, `reuse_sites_unknown`, `surface_missing`, `surface_shared`, `surface_unexpected` | A change and its obligations do not agree | Complete the changes, interfaces and surfaces of the input |
| `review_absent`, `review_empty`, `review_dependent`, `review_late` | The list of obligations has no independent review | Follow [the review list](OBLIGATION-COVERAGE.md#rules-for-callers) |

Reasons of an [economic report](WORKFLOW-ECONOMICS.md#outcomes):

| Code | Meaning | Way on |
|---|---|---|
| `hard_safeguard_loss`, `critical_failure`, `safeguard_worse`, `autonomy_reduced`, `delay_limit_exceeded` | A variant has lost a safeguard, has failed critically, or is worse for people | This is a loss. Do not use the variant |
| `no_accepted_results` | An arm has no accepted result | Look for the reason in the runs |
| `safeguard_unknown`, `obligations_unequal`, `delay_limit_missing` | Nobody knows whether both variants kept the same duties | Prove the duties of both |
| `controls_failed`, `order_unbalanced`, `reading_modes_invalid`, `exposure_mismatch`, `contrast_not_admitted`, `release_not_exact` | The two variants were not compared under equal conditions | Plan the comparison again |
| `interval_withheld`, `threshold_missing`, `savings_not_above_threshold`, `sizing_exploratory`, `sensitivity_missing`, `sensitivity_failed`, `precision_unproven`, `cost_basis_unverified` | The saving is too small, too uncertain or not proven | Plan more pairs, or accept that no saving is shown |
| `stage_not_confirmatory`, `recomputation_absent` | The report is no confirmatory one, or nobody has calculated it a second time | It alone stops no confirmation here. For a claim outside of the review plan a confirmatory stage |
| `replication_missing`, `replication_incomplete`, `replication_failed` | The replication inside the report is missing, not complete or has failed | Complete it |

## Limits of a local record

- Digests prove equal bytes and never who wrote them. The owner of the files can write a complete new chain.
- The names of workers are statements. The records cannot show that two of them are different persons.
- Nobody can prove here that an outcome was unknown before its cohort, plan or forecast was recorded, or
  that the critic has not seen the draft elsewhere.
- Two registers that both reserved the same trial themselves can each start it, unless the first one is
  taken over in order.
- Task inputs and expenses of a trial are not compared with those of its economic request.
- Without a readable policy nothing is read, so no loss is warned either. Under a disabled policy only
  `status` and `decision` still warn about a loss that no decision names.
- The command warns on this host only. It sends nothing.
- An observation that does not name a lost safeguard in `depends_on` is judged without it, also beside a critical
  finding of the same event. The critic and the owner have to notice the missing name.
- If a journal has decisions of one event for two tasks, no summary with one of the two tasks ends, and no ruling
  changes this. The present program does not write such decisions any more.
- An event can change to another cohort that was saved before its first input. That cohort has its own budget.
- A cohort budget with the wrong unit or basis cannot be corrected for an event that has an input. The event is
  then concluded without a trial.
- The look before a record reads the registry again. If the registry changes twice while a call of `intake`
  runs, the closing answer can have an escalation with a reason that was not printed before the record,
  for example `critical_before_closure` instead of `critical_risk`. The finding itself was printed.
- A file with a second name (a hard link) outside of a log store is read, also if its first name is in the
  store. The command cannot know the other name.

The text at the start of [the operations](../scripts/retro_review.py) has the complete list.

## Required approvals

Each of these is a separate decision of the owner: enabling the policy and its retention, a live
critic session, every trial and every model call, the use of real delivery, coverage or event
records, an escalation route outside of this host, deployment and publication. No result of the
review replaces one.

## Rollback

1. Set `enabled` to false. New records are refused, and `status`, `decision`, `export-trials`
   and `audit-report` still answer. No saved byte changes.
2. Keep the journal directory. No other file has its decisions.
3. Review by hand: take the facts of the saved `review_input`, find the depth in the table above, let a
   critic judge the facts before the draft, and use the ordered conclusion table in
   [the assessment](../scripts/retro_assessment.py).
