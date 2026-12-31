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

An operation that meets other content under a saved key records a `conflict` instead. A record has at
most 1 MiB. A larger one is refused with `input_invalid`. The shapes of the parts are in the example
and in [Shapes of the inputs](#shapes-of-the-inputs).

`intake`, `route`, `settle-trial` and `record-audit` warn before they check their parts. So they
name every part as optional here, but a call without the parts that it needs is still refused.

## Policy

| Field | Meaning |
|---|---|
| `policy_id`, `revision` | Name and number of the policy. Raise the number with each change |
| `enabled` | Without true only `status`, `export-trials` and `audit-report` answer |
| `project_id` | The project of all events and records |
| `journal` | Absolute path of a private directory (mode 0700) for this review only |
| `registry` | Absolute path of the registry of [the finish observer](FINALIZATION-EVENTS.md) |
| `roles` | Worker and session digest of `author`, `coordinator` and `experimenter`. The last one can be null |
| `trial_budget` | The [shared budget](#trials-and-budget) or null |
| `escalation` | `owner`, and an approved `route` or null for a local warning. The command only prints the route |
| `retention` | `confirmed` with the digest of the approval. Without it only the three operations above answer |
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
   "packet_digest": "bbc740bb25a3d1fbc80d28f90dc5c9ed925e8fd25663bdcaad33f704a9b63ee2",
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
```

The decision is `missing_data` for three reasons. `evidence_incomplete`: there is neither a report nor a
coverage record. `positive_not_allowed`: this follows from the first one. `trial_missing`: no trial has
tested the finding. With complete evidence `trial_missing` alone gives `missing_data` too.
This is the end of the first example.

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
positive.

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
acceptance makes no room. A lower amount, time or a higher limit does not clear a debt.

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

- `scan`, `status`, `export-trials` and `audit-report` do not check the head.
- `route` and `import-trials` do not check it if they have nothing new to save.
- A call that is refused for another reason does not say whether its head was current.
- Without the option nothing is compared.
- The registry is no part of the journal. The next operation finds a closure that changes
  between the reading and the record.

Pass `empty` only after an answer whose head has the reason `journal_empty`.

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
| Times | UTC as in `2026-01-01T00:00:00Z`. No other time zone |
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

The critic gives `judgment`, `objection` and `exposure`. The coordinator adds the other fields of the seal.

Save this as `rebuttal.json` for `rebut`:

```json
{"event_id": "74fb2617810619773a4ad6e3fac810f13a4a64f4700390ced833b98248638f64",
 "input_revision": 1,
 "rebuttal": {"schema_version": 1, "kind": "review_rebuttal",
  "seal_digest": "a257b2b0a873434ad56986f033a0b6332e68e0bebf1f31828e0b2ebe7bb1df77",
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
  "seal_digest": "a257b2b0a873434ad56986f033a0b6332e68e0bebf1f31828e0b2ebe7bb1df77",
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

## Limits of a local record

- Digests prove equal bytes and never who wrote them. The owner of the files can write a complete new chain.
- The names of workers are statements. The records cannot show that two of them are different persons.
- Nobody can prove here that an outcome was unknown before its cohort, plan or forecast was recorded, or
  that the critic has not seen the draft elsewhere.
- Two registers that both reserved the same trial themselves can each start it, unless the first one is
  taken over in order.
- Task inputs and expenses of a trial are not compared with those of its economic request.
- Without a readable policy nothing is read, so no loss is warned either. Under a disabled policy only
  `status` still warns about a loss that no decision names.
- The command warns on this host only. It sends nothing.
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

1. Set `enabled` to false. New records are refused, and `status`, `export-trials` and `audit-report`
   still answer. No saved byte changes.
2. Keep the journal directory. No other file has its decisions.
3. Review by hand: take the facts of the saved `review_input`, find the depth in the table above, let a
   critic judge the facts before the draft, and use the ordered conclusion table in
   [the assessment](../scripts/retro_assessment.py).
