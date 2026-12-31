# Workflow economics

**This command alone can never confirm a saving.** It has no way to check who measured the
costs and results that you give it. A confirmed saving needs three things that are missing
here: records of a real trial, a host that proves the origin of every record, and a successful
replication on another project. **Every real trial needs its own approval by the owner**, see
[Approvals](#approvals).

The command asks one question with frozen rules: does a changed workflow cost less for each
accepted result than ordinary work, without a loss of quality? It is optional and works offline
on records that already exist. It runs no trial, calls no model and uses no network. No workflow,
rule or hook calls it.

| Operation | Input | Output |
|---|---|---|
| `plan` | A frozen plan | The register: one row for each task, arm and repetition |
| `size` | The plan, a table of ordinary pairs and the planned investment | The smallest affordable sample size, or an exploratory series |
| `evaluate` | The plan with all its records | The savings report. With `--reports` it is also saved |

A result is evidence and never a permission. The command confirms only the authority of the
plan. It answers every other question of the report about the world outside with no, so the
outcome is `inconclusive` or `failure`. The report still shows the form of the evidence, every
gap, the gates and the claimed failures of replications. A host with an authenticated verifier
calls `absolute_savings_view` in [the report module](../scripts/golden_report.py) directly.
Such a host does not exist yet and needs its own approval.

## Inputs

Every operation takes three private files. `evaluate` also takes a directory:

| Option | Content |
|---|---|
| `--input` | The plan, an `economics_sizing_request` or an `economics_request`, at most 32 MiB |
| `--authority` | The authority document of the plan, at most 64 KiB |
| `--continuation` | The statement whether work may continue, at most 64 KiB |
| `--reports` | Optional: an existing directory for the saved revisions |

- A file belongs to you, has the mode 0600 and one name. No part of its path is a link, `.` or
  `..`. On macOS `/tmp` is a link, so use `/private/tmp` there.
- The directory belongs to you and has the mode 0700. Keep it outside every repository and log
  store.
- JSON has no repeated key and no fraction. Amounts are text such as `"3.5"`. An observation is
  `{value, reason}`, where exactly one of the two is null.

**Plan.** The text and the validators of [the protocol](../scripts/economics_protocol.py)
define every field. [The view](../scripts/economics_view.py) describes the request with all
its records.

Freeze the plan before the first work. `frozen_at` is this time, and no record of the work may be
older. That includes costs, measures, decisions, coverage records, nonstarts, the start of a
compared work, the end of a follow-up and a request for a repeat. One older record gives the flag
`work_before_plan`, and the series has no support. A time exactly at `frozen_at` is allowed. These
costs may be older than the plan: one-time expenses, which are the investment, an expense with a
share for every registered assignment, and the calibration.

**Deliveries.** `delivery_sets` holds the finished results of `delivery_expenses` in
[the ledger](../scripts/economics_ledger.py), one row for each delivery report:

| Field | Content |
|---|---|
| `assignment_ids` | Every assignment that the delivery belongs to. All have the task of the set |
| `set` | The finished result, unchanged. The amounts come only from here |
| `expenses` | For each expense of the set its `expense_id`, `purpose`, `category`, `allocations` and `observed_at` |

- Give an expense of a delivery only here and not in `ledger_input` too. Two sources of one
  expense are refused.
- A gap, a conflict or an unpriced attempt of the report counts for every assignment of the row.
  It gives the flag `delivery_incomplete`, and the series has no support. `deliveries.strata` of
  the report shows the flags of every arm and stratum.
- Stopped work needs a recorded rejection. Without a decision its delivery is incomplete.
- An expense with the ID of a delivery but without its set gives the flag `delivery_missing`.
  As soon as one set is given, every assignment needs one, or it has the same flag. Only an
  assignment that verifiably never started needs none.
- Without any set all expenses are taken as stated, gaps of their deliveries included. The list
  `deliveries.sets` of the report is empty then.

**Proofs.** Each accepted result needs its own coverage record and its own technical proof. When
two results use one digest for them, both lose their acceptance, and the flag is `proof_shared`.
An acceptance that a later decision replaced has used its proof too. A rejection that names the
same digest does not count as a use.
Split the evidence of a test that covers several results. A delivery for a block and its repeat may
share its costs, but not its proofs. A `failure` because an arm has no accepted result becomes
`inconclusive` when only shared proofs are the cause, because the evidence is not complete.

**Realized costs.** A charge in `realized` with the ID of a ledger expense needs the same purpose
and the whole amount of this expense in the same basis. Otherwise the call is refused, and the
view says "a realized charge contradicts the ledger". Correct the entry in `realized` or
the expense, whichever is wrong. If the ledger does not know the amount, state it as unknown in
`realized` too.

**Authority.** The plan and the document name each other. `authority.digest` in the plan is the
SHA-256 of the canonical document. `plan_digest` in the document is the digest of the plan
while `authority.digest` consists of 64 zeros. ID, operations, budget and expiry are equal in
both. The operations are `plan`, `size` and `evaluate`, and `repeat` for a repeated block. At
its expiry the authority has ended. The digests do not prove who wrote the document.

**Continuation.** `plan_digest` is the digest of the final plan. The five flags are
`stale_rule`, `unauthorized_transfer`, `missed_approval`, `critical_failure` and
`hard_safeguard_loss`. `spent` is the amount spent so far. A flag that is true, a value that
is unknown (`continuation_unknown`) or an amount that reaches the smaller budget of plan and
authority (`budget_spent`) stops all three operations. There is one exception: a
`critical_failure` or `hard_safeguard_loss` that the report itself shows does not prevent this
report, because a failure must stay on record. This holds for a stated stop only. An expired,
revoked or foreign authority saves nothing, whatever the report shows.

Every operation reads authority and continuation again directly before it saves or returns a
result, also for a retry.

## Example

All values are synthetic. The plan compares two arms on two blocks, and no record exists yet.
Work in a new private directory with `umask 077`, and set `ORCHESTRAIL_HOME` to the checkout.

Save this as `plan.json`:

```json
{
  "schema_version": 1, "kind": "economics_plan", "series_id": "series-1",
  "project_id": "project-1", "revision": 1, "frozen_at": "2030-01-01T00:00:00Z",
  "stage": "single_factor",
  "environment": {
    "source_digest": "41cf6794ba4200b839c53531555f0f3998df4cbb01a4d5cb0b94e3ca5e23947d",
    "installed_digest": "a51a6c19a1ffc7416827e89adf20749d23ad42452c396cf7e627409f2896922c",
    "harness": "harness-x", "harness_version": "1.0", "snapshots": ["snapshot-1"]
  },
  "arms": [
    {
      "arm_id": "arm-a", "role": "control",
      "release_digest": "6639c07b6b7a2b9364140adc0aa422f6b05fc500584607e111790f5bb441c73f",
      "model": "model-x", "effort": "effort-m", "permissions": ["read", "write"],
      "reading_mode": "full",
      "mandatory_inputs_digest": "3e80c8f142086e0ab687fc50deef3b70a4f2d43fef0f2840e1ef9f8f25636a93",
      "factors": {"effort:reviewer": "effort-m", "handoff:notes": "long"}
    },
    {
      "arm_id": "arm-c", "role": "candidate",
      "release_digest": "4b5297a5261624acded347f2aec687e6e3ac4153d1a056c571e48b7651197d40",
      "model": "model-x", "effort": "effort-m", "permissions": ["read", "write"],
      "reading_mode": "full",
      "mandatory_inputs_digest": "3e80c8f142086e0ab687fc50deef3b70a4f2d43fef0f2840e1ef9f8f25636a93",
      "factors": {"effort:reviewer": "changed", "handoff:notes": "long"}
    }
  ],
  "contrast": {
    "control": "arm-a", "candidate": "arm-c", "required_arms": ["arm-a", "arm-c"],
    "basis": "basis-1", "unit": "unit-1", "treatment_factors": ["effort:reviewer"],
    "effect": "3", "forecast": "The candidate needs less.",
    "falsifier": "The candidate needs as much.", "main_role": "implementer", "look": "single"
  },
  "cells": [
    {
      "cell_id": "simple", "weight": "1", "task_class": "simple", "cache": "cold",
      "source_family": "family-s", "difficulty": "band-1", "model": "model-x",
      "load_band": "quiet"
    }
  ],
  "minimum_blocks": {"simple": 2},
  "blocks": [
    {
      "block_id": "block-1", "unit": "task",
      "isolation_evidence": "57b020532c8d4f81fe810275742a255ece971e09c39e0c1390f3df030d663425",
      "units": [
        {
          "unit_id": "unit-1-simple", "arm": null,
          "tasks": [
            {
              "task_id": "task-1-simple",
              "input_digest": "8f6e3f24d90c53499a15493870318dd440f61ea6798b0b0cf519cbfebc3054bf",
              "cell_id": "simple"
            }
          ]
        }
      ]
    },
    {
      "block_id": "block-2", "unit": "task",
      "isolation_evidence": "4051829394960522b87a8fec7526815807409c3f9c9f59d77d175cd0004dab92",
      "units": [
        {
          "unit_id": "unit-2-simple", "arm": null,
          "tasks": [
            {
              "task_id": "task-2-simple",
              "input_digest": "a8420b453d8d0fe84abedfc778236bf386dadb77596a1674478dbbfe87f00b4d",
              "cell_id": "simple"
            }
          ]
        }
      ]
    }
  ],
  "repetitions": 1, "order": "seeded_permutations",
  "controls": [
    {
      "control_id": "control-interface", "class": "interface",
      "fault_digest": "b05e5b4383fde2aa1c690f00496895814431c5308bf6904b71d7594cb8eee81d",
      "alternative_digest": "4c51a8fb0ae3d6255f5ae500a547755647d3f8fd13d853a58bb9b1a1693a4ca3",
      "fault_detected": {"value": true, "reason": null},
      "alternative_accepted": {"value": true, "reason": null}
    },
    {
      "control_id": "control-documentation", "class": "documentation",
      "fault_digest": "5b915c68fb3d61a04c601bd782cc45a7b20151028cfeab2bd7113d6bb1d9db3b",
      "alternative_digest": "08e67e6c1db8ffee42cdea86bf7a922d4e354f6de6fb6551dcf9402a5e7fae88",
      "fault_detected": {"value": true, "reason": null},
      "alternative_accepted": {"value": true, "reason": null}
    },
    {
      "control_id": "control-repair", "class": "repair",
      "fault_digest": "49de31baa9d3683efcf5b7b62b27b32b2d84a0664cdf4fb16352d52b96684c37",
      "alternative_digest": "5a1be31937fed3dbaaedc1adc6877dab671a68599c7eccec99a6c1740ae22b2c",
      "fault_detected": {"value": true, "reason": null},
      "alternative_accepted": {"value": true, "reason": null}
    },
    {
      "control_id": "control-multi_task_closure", "class": "multi_task_closure",
      "fault_digest": "7b6347ce58e4125a55f87571c9a024e862f7d78966c63aabae3bbb85d8cbbb67",
      "alternative_digest": "681ea252ba14f4e2a9b397570f8a81383e3e6a916ec2a1495a4594c05270fac9",
      "fault_detected": {"value": true, "reason": null},
      "alternative_accepted": {"value": true, "reason": null}
    }
  ],
  "statistics": {
    "seed": 7, "draws": 40, "simulations": 10, "target_power": "0.8",
    "calibration_digest": "43f8ba6fbf19c5f65932db2482e46667e7d273bc367233fd3a2c3e9ae2968a6a",
    "sizes": [
      {
        "size_id": "size-1", "allocation": {"simple": 2}, "contrast_cost": "8",
        "shadow_cost": "3", "safeguard_cost": "0"
      }
    ]
  },
  "economics": {
    "risk_reserve": "2", "acceptance_forecast": {"value": 20, "reason": null},
    "horizon": "Two synthetic periods",
    "adverse": [
      {"kind": "lower_volume", "value": 5},
      {"kind": "added_maintenance", "value": "1"},
      {"kind": "cache_mix", "value": {"simple": "1"}},
      {"kind": "rollback", "value": "4"}
    ]
  },
  "safeguards": [
    {
      "safeguard_id": "safeguard-1", "outcome": "harm-1", "hard": true, "claim": "absolute",
      "margin": "0.99", "confidence": "0.95", "unit": "matched_block", "follow_up_ms": 1000,
      "multiplicity": "bonferroni", "look": "single", "interval_method": "exact_binomial",
      "minimum_units": 2
    }
  ],
  "limits": {
    "budget": "100", "max_attempts": 3, "max_mean_delay_ms": {"value": 500, "reason": null}
  },
  "follow_up": {"duration_ms": 1000},
  "holdout": {"family": "family-new", "custodian": "custodian-1", "prior_uses": []},
  "authority": {
    "authority_id": "authority-1",
    "digest": "0000000000000000000000000000000000000000000000000000000000000000",
    "operations": ["evaluate", "plan", "size"], "budget": "50",
    "expires_at": "2100-01-01T00:00:00Z"
  }
}
```

Save this as `authority.json`:

```json
{
  "schema_version": 1, "kind": "economics_authority",
  "plan_digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "authority_id": "authority-1", "operations": ["evaluate", "plan", "size"], "budget": "50",
  "expires_at": "2100-01-01T00:00:00Z"
}
```

Save this as `continuation.json`:

```json
{
  "schema_version": 1, "kind": "economics_continuation",
  "plan_digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "stale_rule": {"value": false, "reason": null},
  "unauthorized_transfer": {"value": false, "reason": null},
  "missed_approval": {"value": false, "reason": null},
  "critical_failure": {"value": false, "reason": null},
  "hard_safeguard_loss": {"value": false, "reason": null},
  "spent": {"value": "10", "reason": null}, "expense_ids": []
}
```

Save this as `ordinary.json`:

```json
{
  "calibration": {
    "schema_version": 1, "kind": "economics_table", "arms": ["pair-1", "pair-2"],
    "required_arms": ["pair-1", "pair-2"], "weights": {"simple": "1"},
    "minimum_blocks": {"simple": 2},
    "blocks": [
      {
        "block_id": "pair-block-1", "stratum_id": "simple",
        "rows": [
          {
            "arm_id": "pair-1", "cell_id": "simple", "assigned": 1, "accepted": 1,
            "cost": "10"
          },
          {
            "arm_id": "pair-2", "cell_id": "simple", "assigned": 1, "accepted": 1, "cost": "9"
          }
        ]
      },
      {
        "block_id": "pair-block-2", "stratum_id": "simple",
        "rows": [
          {
            "arm_id": "pair-1", "cell_id": "simple", "assigned": 1, "accepted": 1,
            "cost": "10"
          },
          {
            "arm_id": "pair-2", "cell_id": "simple", "assigned": 1, "accepted": 1,
            "cost": "11"
          }
        ]
      },
      {
        "block_id": "pair-block-3", "stratum_id": "simple",
        "rows": [
          {
            "arm_id": "pair-1", "cell_id": "simple", "assigned": 1, "accepted": 1, "cost": "8"
          },
          {
            "arm_id": "pair-2", "cell_id": "simple", "assigned": 1, "accepted": 1, "cost": "8"
          }
        ]
      }
    ]
  },
  "investment": {"value": "4", "reason": null}
}
```

Save this as `evidence.json`:

```json
{
  "ledger_input": {
    "schema_version": 1, "kind": "economics_ledger_input", "series_id": "series-1",
    "cutoff": "2030-01-10T00:00:00Z", "basis": "basis-1", "unit": "unit-1", "assignments": [],
    "expenses": [], "nonstarts": [], "decisions": [], "measures": []
  },
  "exposure": [],
  "outcomes": {"rows": [], "deliveries": [], "events": [], "critical_failures": []},
  "coverage": {"records": [], "comparisons": []}, "history": [], "replications": [],
  "channel": {"value": null, "reason": "not_attempted"},
  "audit": {
    "audited": {"value": null, "reason": "not_measured"},
    "missed": {"value": null, "reason": "not_measured"},
    "findings": {"value": null, "reason": "not_measured"},
    "duplicates": {"value": null, "reason": "not_measured"},
    "hypotheses": {"value": null, "reason": "not_measured"},
    "tested": {"value": null, "reason": "not_measured"}, "basis": "basis-1", "unit": "unit-1",
    "levels": []
  },
  "realized": [], "recomputation": {"value": null, "reason": "not_supplied"}, "repeats": [],
  "delivery_sets": []
}
```

Bind the documents to each other. For real work this is the step of the owner:

```bash
python3 -I -B - "$ORCHESTRAIL_HOME/scripts" <<'PY'
import json, sys
sys.path.insert(0, sys.argv[1])
from economics_protocol import plan_digest
from usage_telemetry_contract import content_id
plan, authority, state = (json.load(open(f"{name}.json", encoding="utf-8"))
                          for name in ("plan", "authority", "continuation"))
plan["authority"]["digest"] = "0" * 64
authority["plan_digest"] = plan_digest(plan)
plan["authority"]["digest"] = content_id(authority)
state["plan_digest"] = plan_digest(plan)
for name, value in (("plan", plan), ("authority", authority), ("continuation", state)):
    json.dump(value, open(f"{name}.json", "w", encoding="utf-8"))
PY
```

Print the register and join the inputs of the other two operations:

```bash
umask 077
python3 -I -B "$ORCHESTRAIL_HOME/scripts/workflow-economics.py" plan --input plan.json \
  --authority authority.json --continuation continuation.json > register.json
python3 -I -B - <<'PY'
import hashlib, json
plan, ordinary, evidence = (json.load(open(f"{name}.json", encoding="utf-8"))
                            for name in ("plan", "ordinary", "evidence"))
register = open("register.json", "rb").read().rstrip(b"\n")
evidence["ledger_input"]["assignments"] = [
    {name: row[name] for name in ("assignment_id", "result_id", "arm_id")}
    for row in json.loads(register)["rows"]]
sizing = {"schema_version": 1, "kind": "economics_sizing_request", "plan": plan, **ordinary}
request = {"schema_version": 1, "kind": "economics_request", "plan": plan,
           "register_digest": hashlib.sha256(register).hexdigest(),
           "calibration": ordinary["calibration"], **evidence}
json.dump(sizing, open("sizing.json", "w", encoding="utf-8"))
json.dump(request, open("request.json", "w", encoding="utf-8"))
PY
```

Find the sample size, then evaluate and save the first revision:

```bash
python3 -I -B "$ORCHESTRAIL_HOME/scripts/workflow-economics.py" size --input sizing.json \
  --authority authority.json --continuation continuation.json > size.json
mkdir -m 700 reports
python3 -I -B "$ORCHESTRAIL_HOME/scripts/workflow-economics.py" evaluate --input request.json \
  --authority authority.json --continuation continuation.json --reports reports > report.json
```

The size is `size-1`. The report is `inconclusive`, because no record exists. A repeated call
prints the same report and saves nothing new.

## Results and exit codes

The command prints one canonical JSON record and a newline.

| Exit code | Meaning |
|---|---|
| 0 | A finished record with any outcome, also `failure` |
| 2 | Refused input. The output is an `economics_refusal` with one `reason`, and `stops` has the reasons against further work. Nothing was saved |
| 3 | No answer, and the effect is unknown. There is no output. Repeat the same call: it reads the saved file first |
| 130 | You interrupted the command. Treat it like 3 |

| Code | Cause |
|---|---|
| `arguments_rejected` | A wrong, missing or repeated option or an unusable path. No file was read |
| `input_unavailable` | A file cannot be opened, or a part of its path is a link |
| `input_rejected` | The file is not private or too large, or its content is malformed or contradictory |
| `work_limit` | The request is valid but too large to calculate |
| `authority_rejected` | The document is malformed, belongs to another plan or does not name the operation |
| `authority_expired` | The authority has ended |
| `continuation_rejected` | The statement is malformed or belongs to another plan |
| `work_stopped` | A reason against further work, listed in `stops` |
| `reports_rejected` | The directory is absent, not private, reached through a link or was moved |
| `predecessor_missing` | An earlier revision is not in the directory |
| `predecessor_rejected` | An earlier revision was changed, or its link does not fit |
| `plan_changed` | An earlier revision has another `frozen_digest` or `frozen_at` |
| `replication_removed` | A replication of the predecessor is not listed any more |
| `replication_finding_lost` | A finished replication became null, lost an adverse finding or names another candidate |
| `revision_conflict` | Other bytes, a link or another object has the name of this revision, or this revision is absent while a later one exists |
| `module_unavailable` | Exit 3: a part of the command is missing |
| `publication_failed` | Exit 3: the save failed. The revision is absent or complete |
| `output_failed` | Exit 3: the answer was lost. The revision may be saved |
| `unexpected_failure` | Exit 3: a fault without details, because they could be private |

**Saved revisions.** The number is `revision` of the plan. A file is named by the digest of
project and series and by this number. It holds the report and, in `predecessor_sha256`, the
SHA-256 of the file before it. The message on standard error is `saved` or `existing` with the
name and the digest of the file. A saved revision is never changed. Every correction is the
next revision, with its own authority and the same frozen plan. An unfavorable
replication stays in every later revision with the same ID and all its adverse findings, also
when a value became unknown.

A finished trial keeps the names and roles of its arms. A failure that moves to another arm or
role is a lost finding, and so is a failure of a renamed arm. Use the original names. Every
adverse reason must stay, also when the trial became worse. So a trial that changes from a missing
saving to missing accepted results is refused with `replication_finding_lost`. Keep the earlier
report of this trial in the request. It already speaks against the candidate.

**Frozen plan.** A correction adds or corrects evidence and never the plan. It keeps the first
`frozen_at` and every other field, only `revision` and `authority` are new. The report shows
`frozen_at` and `frozen_digest`, the digest of the plan without `revision` and `authority`. The
order of a list without a meaning and another notation of the same time do not change it. Any
other change is refused with `plan_changed`, also of a budget, of an unknown value or of a control.
It needs a new series that is frozen before its own work. You can still change a draft before
you save its first revision, for example its blocks after `size`. Then set `frozen_at` again. A
request for a repeat names the digest of the complete plan. Give it the digest of the new
revision and keep its `requested_at`.

**When a repeat does not help.** Some causes of `publication_failed` stay, and the call ends
with 3 every time: on macOS a directory with an extended access list or a file system without
clones, such as HFS+, on Linux a file system without unnamed files. Use another directory. A
removed revision is not replaced while a later one exists. Restore the original file from a
backup.

**Interrupt.** An interrupted call ends with exit code 130. If it comes while the modules load, a
traceback can show paths of the installation.

## Formulas

- Price of an arm: the weighted cost for each assignment, divided by the weighted share of
  accepted results. Stopped and failed work stays in the cost.
- Savings: price of ordinary work minus price of the candidate. The shadow arm is a diagnostic.
- Interval: 95 percent from draws of whole blocks. One draw without a price withholds it.
- Threshold H: the larger of the noise between ordinary pairs, and investment plus reserve
  divided by the expected accepted results. The lower bound must be above H.
- Sample size: the smallest affordable size whose simulated power reaches the target, with the
  planned investment in H. Without one the series is exploratory.
- Harm: exact binomial limits for independent blocks. Zero events are no proof of safety.
- More harm: under every safeguard, absolute or comparative, the share of harmed blocks of the
  candidate must not be above that of ordinary work. A larger share gives the reason
  `safeguard_worse` and the outcome `inconclusive`, also when the limit is within the margin.
  Under a safeguard with `hard` true, harm of any arm that the claim does not permit is a
  `failure`. Harm of the shadow under a soft safeguard is shown and does not decide.
  `safeguards.harm` of the report shows the harmed and the unknown blocks of every arm.
- More harm of a cell: the same shares are compared in each cell, and a cell where the candidate
  has the larger one is in `losing_cells`, which withholds only the broad claim. A block with
  tasks of several cells counts in the cell of the assignment that shows the harm, once for each
  such cell. Record harm of a whole team or project at an assignment of every cell concerned.
  An unknown count proves neither a worse nor a kept cell.
- A cell without any task: every rate of that cell and of each arm is undefined with the reason
  `cell_unassigned`. The report supports nothing and still shows a proven failure.

All amounts are exact. Nothing is rounded before a comparison.

## Outcomes

| Outcome | Meaning |
|---|---|
| `failure` | An arm was unsafe, or a required arm has no accepted result with complete evidence. `failed_arms` names the arm |
| `inconclusive` | A fact is missing, unknown or adverse. `reasons` lists all |
| `local_only` | Supported in this series, without a successful replication. This command cannot reach it |
| `eligible_for_owner_review` | Also replicated. It asks for a decision and grants nothing. This command cannot reach it |

## Replications

A replication repeats the frozen comparison on another project, without tuning. The report shows
what it compared in `comparison`, and `comparison_digest` is the SHA-256 of this part. A
replication with another digest is excluded with `comparison_differs`. It changes the verdict as
little as a missing one. A failure that it reports still counts against the candidate.

**Bound.** These fields of the plan are part of the digest and must be equal:

- `contrast.basis`, `contrast.unit` and `contrast.look`
- every one of the `safeguards` with all its fields: `safeguard_id`, `outcome`, `hard`, `claim`,
  `margin`, `confidence`, `unit`, `follow_up_ms`, `multiplicity`, `look`, `interval_method` and
  `minimum_units`. Their order has no meaning
- `limits.max_mean_delay_ms` and `follow_up.duration_ms`
- `statistics.draws`, `statistics.simulations` and `statistics.target_power`

**Free.** Another project chooses all other fields itself, among them:

- `project_id`, `series_id`, `revision`, `frozen_at`, `environment` and `authority`
- its tasks and their count: `blocks`, `minimum_blocks`, `repetitions`, `controls`,
  `statistics.seed`, `statistics.sizes` and `statistics.calibration_digest`
- each `arm_id`, and the `release_digest` of its ordinary work and of its shadow arm, with the
  `contrast.treatment_factors` that follow from its ordinary practice
- the weights of its `cells`, and further cells. Every cell of this plan must be among them
- its own economy: `economics`, `limits.budget`, `limits.max_attempts` and `contrast.effect`,
  because a useful effect must exceed the threshold of that project

Some rules hold beside the digest. The candidate must be the same release, and project and
authority must be new. The `holdout.family` must be new too: a family that this series or a
counted replication used gives `holdout_used`. A family that any earlier trial in the `history`
of this series, of a counted replication or of the replication itself used gives `holdout_used`
too, and so does a replication whose own history names the family of a counted replication. It
may name the family of this series in its own history. Families are compared by their ID, so
one reserve needs one ID everywhere.

Its evidence must be its own. Compared are accepted proofs, coverage records, delivery reports and
provider responses. `evidence_ids` in `facts.subject` lists the digest of each technical proof and
coverage record that an accepted decision names, the digest of each delivery report, and the
expense ID of each delivery. A replication that shares one of them with this series or with a
counted replication gives `evidence_shared` and is no success. Its failure still counts and closes
the export. Of the expenses only a provider response has one ID in every project. Every other ID
contains its project and proves nothing between two projects. So a bill that two deliveries
share is not compared, and it can be legitimate. The local names of assignments, attempts,
measures and own expenses are not compared, and neither are source digests. An earlier revision
and an allowed repeat are parts of this series and no replications, so the rule does not concern
them.

Two replications are in conflict when they share a project, an authority, a family or a piece of
evidence, or when the history of either one names the family of the other. Replications are
judged in the order of their IDs, and one in conflict with a counted one is excluded. So all
counted replications are independent of each other. Of two that are otherwise successful and in
conflict with no other one, the one with the lowest `replication_id` counts. When one is in
conflict with several, another naming can change how many count.

An unknown count of harm makes a replication only incomplete, and it does not close the export
beside a successful one. This holds also for confirmed harm of the candidate under a soft
safeguard, as long as the unknown blocks of the ordinary work could be as many. Confirmed harm
that a hard safeguard does not permit is still a failure.

The ordinary release of a replication may differ from the one here. `portability` shows it for
each replication as `control_digest`, and `facts.subject.control_digest` is the own one. A saving
against a slower ordinary practice says less, and no gate checks this. The economy may differ
too, and a looser one can turn a failed trial into a successful one. Compare the two releases,
the weights, the minimum of blocks, the forecast, the reserve and the adverse cases of both plans
before you rely on a replication.

## Limits

- The command does not compare `spent` with the expenses of the ledger.
- It does not compare the findings of the series itself with those of the predecessor. Only
  replications are compared. Other values can change, and the older file still shows them.
- It cannot know when a plan was really frozen. A plan with other content and the old date is found
  only by the verifier of the authority or by a comparison of `frozen_digest`. Without an earlier
  saved revision nothing here compares it. The command does not compare the frozen content of
  a replication with that in the predecessor either.
- `limits.max_attempts` is recorded and not enforced. Nothing counts the attempts.
- Outcomes, deliveries, harms, critical failures and exposures have no time of their own, so an
  early one is not found by itself. The purpose and the shares of an old expense are taken as
  stated.
- A finished report proves that its parts agree, and never that a flag is absent. Only the view
  that is computed from the records shows every flag. A report without a flag and without its
  other traces can be accepted, and can even show a saving. The values that the next points name
  are examples and no complete list.
- The check of a saved report requires `work_before_plan` only where the follow-up or the cutoff
  shows it. The report does not hold the times of the records.
- It cannot find a record, an expense or a replication that a first revision leaves out.
- An expense of a delivery that is given under another ID and source, and a delivery that is left
  out, are not found. A set does not say which result a gap or an attempt belongs to, so its
  assignments and shares are taken as stated.
- A copy of a coverage record with a new `record_id` has another digest, so it is not seen as the
  same proof.
- A provider response that one trial books under an own expense ID or as part of an aggregate is
  not seen as shared, and neither is a changed copy of a record, a proof that a later decision
  replaced, or a shared calibration. A response has one ID only with an equal `provider_scope`, so
  the same response under two scopes is not seen either.
- Of two honest trials whose technical proofs are files with equal bytes, only one counts. A
  proof file must name its project.
- A coverage record shows only its cutoff. Evidence inside it that is older than the frozen plan
  is not seen.
- A realized charge with an ID that the ledger does not have is not compared, and an expense that
  no charge names is not reported.
- The check of a saved report takes the flags of a delivery set as stated when all parts of the
  report agree with them. It also takes the number of harmed blocks of an arm with an unknown
  count as stated, how harmed blocks spread over the cells of an arm, and the `evidence_ids` of a
  replication.
- The check of a saved report cannot see that `proof_shared` was removed together with its
  exclusions. If later decisions replaced every acceptance that used the shared proof, the
  changed report can even show a saving. It also cannot see that a delivery set was removed when
  the set has no expense, or when its expenses have other IDs in the changed report. That report
  can show a saving too. Only the view that is computed from the records decides.
- The check of a saved report derives the tasks of every block again from their assignments,
  results and costs. It cannot see that two tasks with equal values were swapped between two
  blocks.
- The check of a saved report requires the loss of every arm that a hard safeguard shows, and
  refuses a loss under a soft one. It has no plan, so it cannot see that a report shows a hard
  safeguard as soft. Such a report has another `comparison_digest`.
- The follow-up starts after the last recorded work, and the cutoff of a coverage record counts
  as work. A coverage record whose cutoff is the end of the study leaves no time for the
  follow-up, and the report has the flag `follow_up_incomplete`. Check coverage soon after the
  work.
- The lock protects against other calls of this command and not against other programs that
  write into the directory. On a network file system it may not work.
- Digests prove equal bytes. They prove neither origin nor truth.

## Approvals

This command and its synthetic example need no approval. Each of these steps needs its own
decision of the owner about the complete plan and budget, and no result of this command
replaces it:

- a calibration with real sessions
- a shadow run or a run of the candidate
- a replication on another project
- the use of real delivery or coverage records
- the disclosure of a holdout
- the qualification of a channel with real data
- a deployment or a publication

A live run also needs a signed authority that the owner controls. The document here is not
signed.

## Rollback

Stop calling the command. Nothing else depends on it, and ordinary practice stays as it is.
Keep every saved revision, also an unfavorable one, because later work must see it. Existing
reports do not load the modules of this protocol, so they work without them.
