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
stream. The command first runs the operation up to its first record and prints the escalations. Only
then it runs the operation again and saves. If an escalation line cannot be printed, nothing is
saved.

| Exit | Meaning |
|---|---|
| 0 | The operation finished. Its result can still name gaps, refused notices or an undecided trial |
| 1 | It did not finish. `reasons` name the refusal, the conflict or the gap |
| 2 | Invalid input: arguments, the input file, its parts or an unusable policy file |
| 3 | The effect is not known. Repeat the same call with the last known head |
| 4 | It finished, and the answer has an escalation |

If two of them apply, 3 comes before 2 and 1, and these come before 4. So 4 always means
finished, and an escalation can also stand beside 1, 2 or 3. Read the lines, not only the code.
Treat every other code as 3.

Code 3 can also appear although this call saved nothing, for example if another caller wrote
meanwhile. The repeated call shows what is saved.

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

An operation that meets other content under a saved key records a `conflict` instead.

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

Then write the policy and look at the empty journal and at the waiting finish:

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

The decision is `missing_data`, because the example gives neither a report nor a coverage record.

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
register is never started here. The old review can still settle, release and conclude.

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
every reservation and start until `reconcile-trial` confirms one of the copies with evidence.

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
repeat without the head counts as a new withdrawal and withdraws it again.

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

After `journal_unavailable` the record can already be saved. Repeat the same call with the last
known head. Never pass `empty` for a journal that had records: if its directory was replaced by an
empty one, the call would start a second journal there, while the known head is refused with
`stale_head`.

Pass `empty` only after an answer whose head has the reason `journal_empty`.

If `journal_damaged` appears, stop, keep the directory unchanged and restore it from a copy. Nothing
repairs it. After a conflict (`record_conflict`, `seal_exists`) the key is closed until the owner
confirms the saved record with `reconcile`.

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
