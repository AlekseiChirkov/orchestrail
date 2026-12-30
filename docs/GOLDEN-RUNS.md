# Golden-run operating manual

## Purpose and outcome kinds

- **Deterministic regression** checks workflow interfaces, formats, limits and synthetic
  task behavior offline, without a model request.
- **Golden run** executes an approved workflow with a model and compares its normalized
  artifacts with a reviewed expectation. Independent behavior checks determine whether
  the attempt qualifies as accepted. A matching expectation cannot override a failed check.
- **Strategy evaluation** measures independent acceptance, missed defects, cost and elapsed
  time on matched tasks under a pre-registered protocol. The report can advise whether to
  promote a candidate. A shorter prompt or a matching expectation alone provides no
  evidence of cost or quality gains.

Run the Python commands from the Orchestrail source checkout. They use Python 3.11 or
newer and isolated mode. The evaluator writes one JSON result to standard output and
diagnostics to standard error. The examples use a private operator directory under your
home. Keep it outside the source checkout and any registered project.

```sh
operator_dir="$HOME/orchestrail-golden-work"
mkdir -p "$operator_dir"
chmod 700 "$operator_dir"
```

## Offline suite and pytest provisioning

Use Python 3.11 or newer, Git and an already installed `pytest`. The suite makes no model
requests and needs no credentials or external network service.

```sh
python3 -I tests/golden-runs.py
```

Without `pytest`, the suite runs the independent checks it can, skips the
`pytest`-dependent checks and exits with code 3. It prints this diagnostic exactly.

```text
pytest is unavailable. Provision it with python3 -m venv <dir> && <dir>/bin/pip install pytest
```

Provision the environment separately if needed. Replace both occurrences of `<dir>`
with your virtual environment directory, then run the suite with that environment's
Python in isolated mode. The suite and the evaluator install no dependencies. The suite
also exercises the reference checks inside a locally isolated network namespace when
the host permits it. The namespace check is reported as skipped when unavailable.

The repository's test runner, `bash scripts/run-tests.sh`, runs this suite as the unit
`golden-runs`, split into four shards that run beside the other units; every shard
needs `pytest`, so a run interpreter without it stops the test run before any unit
starts. The runner's time ceiling is accepted under two reference interpreters, each
measured in its own test run from a virtual environment holding `pytest`. Set
`ORCHESTRAIL_TEST_PYTHON` to that environment's `<dir>/bin/python`.

For CPython 3.12.16 through mise, the command above works with the version selected:

```sh
MISE_PYTHON_VERSION=3.12.16 python3 -m venv <dir> && <dir>/bin/pip install pytest
```

The system CPython 3.14, `/usr/bin/python3.14`, has no `ensurepip`, so the command above
fails for it. Create its environment without pip, then install `pytest` into it with the
pip of another environment, such as the 3.12.16 one at `<other dir>`:

```sh
/usr/bin/python3.14 -c 'import venv; venv.create("<dir>", with_pip=False)'
PIP_PYTHON=<dir>/bin/python <other dir>/bin/pip install pytest
```

`PIP_PYTHON` makes that pip install into the interpreter it names. Provision both
environments before a measured test run; installation time is not part of the
measurement. Keep `MISE_PYTHON_VERSION=3.12.16` set for the 3.12.16 test run and unset
for the 3.14 one.

## Case catalog

The shipped [case catalog](../tests/golden/cases/) contains synthetic Python projects,
open tests, separate hidden assertions and reference histories. The CLI workflow names
in the table select the case's recorded entry and flow. Historical `flat/pipeline` and
`quick/pipeline` references support offline inspection and authorized recorded-only
import. Live execution rejects those entries.

| Case | CLI workflow | What the case checks |
|---|---|---|
| `flat` | `spec-run`, `pipeline` (offline) | Word statistics, dependency order and criteria coverage for a flat sequence of work |
| `composite` | `spec-run` | Amount parsing and formatting, their shared interface and the integrated result |
| `quick` | `pipeline` (offline) | Slug construction and the constraints of the short workflow |
| `bugfix` | `bugfix` | A page-boundary defect, its reproducing test and the neighboring behavior |

Build a synthetic reference, then check its workspace using the run-log directory
printed by the builder. Choose a fresh reference output directory or an empty one.
The optional `--date-base` takes a timestamp with a UTC offset and fixes the reference chronology.
The next command inspects a copy of the workspace and its evidence without launching a model.
When `--out` is omitted from `check`, the result identifies a new temporary output directory.

```sh
python3 -I scripts/golden-eval.py build-reference \
  --case flat --workflow spec-run --out "$operator_dir/flat-reference" \
  --date-base 2000-01-02T00:00:00Z
python3 -I scripts/golden-eval.py check \
  --case flat --workflow spec-run --workspace "$operator_dir/flat-reference/workspace" \
  --run-log "$operator_dir/flat-reference/run-log"
```

A finished workspace needs its local Git history with the matching seed as its root
commit. Supply the corresponding run log when the case requires workflow evidence.
Keep the reference and check output outside the case, workspace and expected-result store.

## Writing and validating a manifest

Copy the [disabled manifest template](../tests/golden/manifest-template.json). It
ships with `execution_enabled` set to `false`, `approval` set to `null`, and no assigned
model, price or owner. Fill the copy with the actual scope. Keep execution disabled
during preparation and enable it in the configuration the owner will review for a live
run.

```sh
cp tests/golden/manifest-template.json "$operator_dir/manifest.json"
python3 -I scripts/golden-eval.py validate-manifest \
  --manifest "$operator_dir/manifest.json" --print-current
```

Set the experiment ID, experiment family, owner and date. Use the printed
`source_revision` and `instructions_digest` in `sources`. Once you identify the case and
workflow for each task, use its printed digest from `case_digests` in the task's
`case_digest`. Record the split, provenance, risk, complexity, context size and
observability for each task. Supply the anonymization record for owner-selected tasks
and use `cases_root` for a private catalog. Keep the source checkout at the pinned
revision with a clean tracked tree. The instruction fingerprint includes the adapter's
declared installed instruction and owner-policy inputs.

Describe each variant's strategy, availability, exact model IDs and effort, permissions,
tool lists, context preparation, verification, repairs and escalation. Set
`adapter` to `claude` for an executable variant. Use the same non-null exact model ID
and effort in every role. Effort can be `low`, `medium`, `high`, `xhigh`, `max` or
`session-default` as permitted by the approved adapter and owner policies.
Use nonempty text values for the keys matching the declared strategy.

| Strategy | Required `strategy_details` keys |
|---|---|
| A, strong executor | `planner_and_reviewer`, `same_models_by_role` |
| B, cheaper executor with strong review | `reviewer_cost`, `repair_policy`, `escalation_limits` |
| C, strong planning with cheaper execution | `handover`, `shared_plan_scope`, `plan_staleness` |
| D, adaptive routing | `routing_rules`, `features`, `switch_point` |
| E, multiple review levels | `level_order`, `transition_conditions`, `early_stop_risks` |
| F, combination | `composition`, `frozen_rules` |

Set repetitions and `order.method` to `fixed` or `seeded-hash` with a seed for the
latter. Choose `cold`, `warm` or `unspecified` for `cache.condition` and describe cache
reuse. Declare attempt, spend and time limits, cancellation grace, independent
evaluation owner and dispute resolver, exclusion rules, isolation, retention,
export and rollback.
For comparisons, also declare the baseline and the quality and analysis settings
described below. Regression manifests have exactly one variant and leave
`baseline_variant`, `quality` and `analysis` null.

Validation returns `valid`, `runnable`, `missing` and `errors`. A structurally valid
template exits successfully even though it cannot run. Resolve every missing value
needed for your design and validate again. Runnable manifest fields are separate
from the approval, pinned environment and isolation checks required to launch.

## Approval

Review the completed manifest, including the exact models, tasks, repetitions,
exclusions, decision rule, isolation assumptions and maximum spend, time and attempts.
Confirm only for the intended experiment. Run approval with a terminal on both standard
input and standard output. Type the first 12 hexadecimal characters of the printed
configuration hash when prompted.

```sh
python3 -I scripts/golden-eval.py approve \
  --manifest "$operator_dir/manifest.json" --approved-by "Owner Name" \
  --out "$operator_dir/approval.json"
```

Set the manifest's `approval` to `"approval.json"`, the path relative to the
manifest. The record binds the experiment ID, configuration hash, named approver,
confirmation, maximum attempts and total cost limit. The canonical configuration
hash omits only the `approval` field. A change to the covered tasks, models, limits,
hidden criteria or selection rules requires fresh approval. Resume also requires
the exact manifest and approval bytes stored when the experiment opened, so preserve
both originals.

## Release regression runs

Use a `regression` manifest to check a release against the reviewed expectations for
its cases. With approval in place, preview the specific scope first. The example
selects only the approved `flat` tasks for `spec-run`. Both case and workflow are
optional filters and each must match the approved plan when supplied.

```sh
python3 -I scripts/golden-eval.py run \
  --manifest "$operator_dir/manifest.json" --case flat --workflow spec-run --dry-run
```

Inspect the planned units, exact model arguments, pins and preflight diagnostics.
Dry-run can query the adapter and test interpreter for version metadata. It takes
no experiment lock, creates no experiment or workspaces, and sends no model request.
The isolation prefix does not run during dry-run, so isolation is reported as
`unprobed`. Use live preflight to establish the configured runtime boundary.

With the reviewed scope and limits in place, launch the selected release tasks.

```sh
python3 -I scripts/golden-eval.py run \
  --manifest "$operator_dir/manifest.json" --case flat --workflow spec-run \
  --artifact-root "$operator_dir/artifacts"
```

The persisted plan retains the full approved schedule. The current invocation runs
only selected executable units. The default artifact root is `output/golden` under
the checkout, or the configured `data.artifact_root` resolved from the manifest
directory. An explicit `--artifact-root` selects another location. Workspaces are
fresh temporary Git repositories without remotes. The runner reserves each attempt
before launch, then stores the raw capture, derived evidence and one ledger entry
for the finished attempt.

Each reservation counts toward the experiment and per-unit limits. Admission includes
the next attempt's wall and cost caps. Known cost counts even when its evidence
coverage is incomplete. Set `limits.unknown_cost_policy` to `refuse` to block the
next launch when cost is unknown, or `count-at-cap` to count unknown attempts at
the approved per-attempt cap for admission. An absent adapter cap blocks execution. An unverified cap requires
explicit approval in `limits.accept_unverified_cost_cap`. Reported costs remain
based on evidence. Experiment limits govern this run only.

Exit codes distinguish the result and the failure boundary.

| Code | Meaning |
|---|---|
| 0 | Success. A finished check or attempted run passed independent acceptance and golden comparison. |
| 1 | Failed check, rejected outcome, golden mismatch, missing expectation or refused candidate |
| 2 | Invalid input or invocation |
| 3 | Required environment or dependency unavailable |
| 4 | Missing, disabled or insufficient run authorization |
| 5 | Failed preflight, including pins, workspace location, model identity or isolation |
| 6 | Stopped by policy or a limit |
| 7 | Cancelled by signal |
| 8 | I/O failure or technically incomplete attempt |
| 9 | Experiment lock held by another process |

## Comparison experiments and the promotion rule

Use a `comparison` manifest with a proposed candidate, a declared baseline, identical
tasks and pre-registered repetitions for each measured arm. Collect the baseline under
the same pinned sources, cache policy, criteria, and evidence collection rules as the
candidate. Preserve failed attempts and their costs. A unit is the task, variant and
planned repetition. Retries and repairs belong to that unit and do not increase the
sample of independent tasks.

Use tuning cases to select thresholds, adjust the protocol and choose a candidate.
For a holdout decision, select the candidate before looking at holdout results and use
unpublished cases whose contents the executor cannot access. Published cases belong in
tuning. Keep the experiment family stable across related configurations so the
disclosure journal can identify reused holdout tasks. With Bonferroni multiplicity,
the report adjusts confidence for the number of executable or recorded candidate
variants.

Preview the full schedule without case and workflow filters. Once the owner has
reviewed that schedule and the live preflight requirements, use the same command
without the dry-run option to execute all approved executable units.

```sh
python3 -I scripts/golden-eval.py run \
  --manifest "$operator_dir/manifest.json" --artifact-root "$operator_dir/artifacts" --dry-run
```

Set `quality.primary_metric` to `independent_acceptance_rate` and
`analysis.method` to `paired-cluster-bootstrap`. Register allowed degradation
`quality.delta`, follow-up window, decision split, denominator, seed, resample count,
confidence and cost-ratio ceiling `analysis.r_max` before collecting decision evidence. Review any
candidate critical missed defect immediately. A critical missed defect halts further
attempts for that variant, including untouched units outside a current run filter.
A missed defect is a hidden check failure or an in-window late defect after the
workflow claimed success. The workflow's completion markers are one source of
evidence for independent acceptance. The report applies the first matching rule below.

1. **`do-not-promote`** when the candidate has a critical missed defect anywhere in
   the experiment or fails a hard constraint such as required test-first evidence.
2. **`insufficient-data`** when holdout is the decision split and is still sealed,
   fewer than two decision tasks have units of both variants, a ratio or acceptance
   share is undefined, or decision evidence has incomplete cost coverage, an unknown
   actual model or an open dispute. Missing analysis also leaves insufficient data.
3. **`promote`** when the lower bound of the paired acceptance-rate difference is
   strictly greater than `-delta` and the upper bound of the candidate-to-baseline
   cost ratio is strictly less than `r_max`.
4. **`do-not-promote`** otherwise, including equality at either threshold.

The acceptance difference averages the per-task candidate-minus-baseline shares.
The cost ratio compares each arm's total known cost of all started attempts on decision
tasks per accepted unit. Intervals use seeded bootstrap resampling of whole paired tasks
to retain the dependence between repetitions. Contaminated holdout tasks are excluded
from the decision. The verdict is advisory. The owner decides whether to adopt a
candidate after reviewing the registered quality result and independently confirming
total savings.

### Importing recorded comparison evidence

Use `import-recorded` for a unit assigned to a `recorded` variant. Copy its unit ID
from the scheduled plan. Use the finished workspace with its matching seed history,
its run-log store, and a JSON metadata file containing `models_by_role`,
`effort_by_role`, `harness`, `cost_usd`, `calls`, `tokens`, `started_at` and `ended_at`.
The model IDs must match the approved role IDs exactly. Use UTC timestamps with
milliseconds and leave unknown cost, calls or tokens null.

```sh
python3 -I scripts/golden-eval.py import-recorded \
  --manifest "$operator_dir/manifest.json" --unit "$unit_id" \
  --workspace "$operator_dir/recorded-workspace" --metadata "$operator_dir/recorded.json" \
  --run-log "$operator_dir/recorded-run-log" --artifact-root "$operator_dir/artifacts"
```

Recorded imports require approval, charge attempt counts, and run the same capture
and evaluation stages without invoking an adapter. A manifest containing recorded
variants and no executable variant may keep execution disabled and cost limits null.
The attempt record identifies imported evidence as recorded and the seed context as
unverified. Keep provenance and isolation evidence for execution that took place
elsewhere.

## Isolation limits and weaker designs

Keep hidden assertions, reference files, case roots, artifacts and the variant mapping
outside executor reach. Separate workspaces and allowlisted tool names do not establish
that boundary. A permitted shell can still read reachable files or invoke network
clients. Set `environment.isolation.mechanism` to `command-prefix` and supply the exact
prefix that applies read and connection restrictions to the launched child processes.
The runner uses that prefix for its runtime probe, the adapter and hidden and replay
test commands. Any separately authorized model transport needs to work within the
approved design.

The hidden-material probe must be unable to read every protected target. The network
probe requires an explicit `network_probe_target` reachable from the control process,
along with a reachable local loopback listener. The restricted process must fail to
connect to both. These checks establish the tested restrictions for the configured
targets. Review the prefix's coverage of other processes, paths and destinations.

If either boundary cannot be enforced, stop or have the owner explicitly record and
approve a weaker design in `environment.accepted_weaker_isolation`. The hidden-material
and network consents are independent and require a reason. A `none` mechanism leaves both
unverified. Accepted weaker checks are recorded as `weakened` in the attempt and reported
with their evidence limits. A dry-run and an offline suite namespace test say nothing
about the prefix used for a live experiment.

## Cancellation and resume

An old experiment plan that still contains adapter arguments for a retired workflow remains
readable in offline reports. Experiment updates refuse it with `retired-plan`, including
resume, retry, recorded import, `evaluate`, and `attach-usage`. Use a separate compatible
experiment to record new evidence. Existing plan, attempt, and ledger bytes stay intact.

Send SIGINT with Ctrl+C in the foreground terminal, or send SIGTERM to the runner.
Cancellation stops new reservations, requests termination of the active adapter process
group and escalates to a kill after the approved grace interval if needed. The ledger
and attempt evidence preserve what was captured, including known usage. A missing
response can still represent a billed call.

Once the runner releases its lock, resume with the original authorized inputs and
the directory for the same experiment. Replace the value of `experiment` with the
actual artifact directory using your approved experiment ID. The manifest must have
`stop.resume_allowed` set to true.

```sh
experiment="$operator_dir/artifacts/your-experiment-id"
python3 -I scripts/golden-eval.py run \
  --manifest "$operator_dir/manifest.json" --resume "$experiment"
```

Resume checks the stored inputs, approved plan, journal and remaining authorization,
then reruns preflight. A reservation without a finished event is recovered as
`technically-incomplete`, preserving available owned evidence and counting toward
limits. The runner does not automatically retry incomplete attempts, including lost
responses or write failures. After reviewing the evidence and remaining caps, the
owner can request a new attempt for an eligible incomplete unit.

```sh
python3 -I scripts/golden-eval.py run \
  --manifest "$operator_dir/manifest.json" --resume "$experiment" --retry-incomplete
```

Completed, cancelled, refused and halted units are not relaunched. The total wall
limit accumulates the elapsed active runs through ledger timestamps, excluding
idle gaps between runs. A dry-run with a resume path does not inspect the experiment
journal or preview only the units remaining on resume.

## Human evaluation and disputes

Give an independent reviewer the private `evaluation-queue/<attempt_key>/` entry for
a finished comparison attempt. The queue contains a blinded label, a copy of the
workspace without Git metadata, and inspection evidence without the raw model-selection
material. Workspace free text can still name a model or reveal a variant. Check it
for identifying information before giving the queue to the reviewer. Keep
`blinding.json`, raw artifacts and reports that expose the mapping away from the
reviewer during blinded evaluation.

Set `attempt` to the opaque attempt key from the queue. Record exactly one action
per command and include a reason. The examples show independent actions for the
situations they describe.

```sh
python3 -I scripts/golden-eval.py evaluate \
  --experiment "$experiment" --attempt "$attempt" --evaluator "Independent Reviewer" \
  --verdict accepted --reason "Verified the hidden behavior and the registered criteria"
python3 -I scripts/golden-eval.py evaluate \
  --experiment "$experiment" --attempt "$attempt" --evaluator "Independent Reviewer" \
  --late-defect late-boundary-case --severity important --reason "Boundary reproduction confirmed"
python3 -I scripts/golden-eval.py evaluate \
  --experiment "$experiment" --attempt "$attempt" --evaluator "Dispute Resolver" \
  --resolve-dispute rejected --reason "Reproduced the failure on the captured workspace"
python3 -I scripts/golden-eval.py evaluate \
  --experiment "$experiment" --attempt "$attempt" --evaluator "Evaluation Owner" \
  --exclude service-outage --reason "Evidence confirms the pre-registered external outage rule"
```

Review and resolution accept `accepted` or `rejected`. Disagreement with the automated
outcome opens a dispute, which only the named manifest dispute resolver can resolve
against an open record. Late defect severity can be `critical`, `important` or
`optional`. The evaluation records a late defect outside the registered follow-up
window without changing the outcome. Exclusions must name a pre-registered external
rule and a reason. Revisions are append-only and keep the underlying evidence.

If usage arrives separately, attach the evidence to the same attempt. The JSON
requires `category` (`workload` or `experimental_evaluation`), a decimal-string
`cost_usd`, `coverage` (`complete` or `incomplete`), `tokens` (counts or null),
`source` and its `source_sha256`. Record USD API-equivalent cost based on the evidence.

```sh
python3 -I scripts/golden-eval.py attach-usage \
  --experiment "$experiment" --attempt "$attempt" --usage "$operator_dir/usage.json"
```

## Reviewing candidates and accepting expectations

Capture preserves the raw evidence before facts, assertions and hidden checks are
evaluated. Normalization changes only approved volatile fields and retains semantic
relationships such as Git ancestry. The normalized projection is compared with the
reviewed expectation after the independent evidence is evaluated.

Use `--update` with the offline check below, or with an already authorized live run,
to stage a candidate once a projection is available. A match gives the candidate
an empty diff. A mismatch or missing expectation still fails the comparison.
Use a fresh check output directory. Set `candidate` to the directory printed in the
result. For this offline example, accept it only after reviewing an intended change.

```sh
python3 -I scripts/golden-eval.py check \
  --case flat --workflow spec-run --workspace "$operator_dir/flat-reference/workspace" \
  --run-log "$operator_dir/flat-reference/run-log" --out "$operator_dir/review-flat" --update
python3 -I scripts/golden-eval.py accept-expected \
  --candidate "$candidate" --reason "Verified the intended behavior and history change" \
  --reviewed-by "Expectation Reviewer"
```

Before acceptance, review the candidate's `projection.json`, `diff.txt`,
`changed-facts.json` and `candidate.json` against the captured facts, assertion
outcomes, hidden checks, source revision and intended behavior. Keep real test failures,
missing criteria and unresolved findings visible. Acceptance requires passing evidence,
a matching projection digest, a named reviewer and a reason. It publishes the
reviewed projection and review receipt together. Treat the expectation change as a
source change and rerun the offline suite.

## Reports and their limits

Generate an observed JSON and Markdown report from the experiment's approved plan
and stored evidence. The CLI returns the two report paths, written together under a
new UTC-stamped directory.

```sh
python3 -I scripts/golden-eval.py report --experiment "$experiment"
```

Reports show planned, started, completed, pending and accepted counts, with the
denominator, censored units and mutually exclusive outcomes. The outcomes are
`independently-accepted`, `rejected-by-criteria`, `stopped-by-policy`, `cancelled`,
`technically-incomplete` and `excluded`. A unit follows the latest finished attempt,
or its initial policy refusal. The planned denominator includes every scheduled unit.
The completed-with-censoring denominator also omits pending units. Among units
with an outcome, cancelled, technically incomplete and excluded units are omitted
and counted as censored.

Read acceptance intervals alongside sample counts and missed defects. Duration
summaries report elapsed milliseconds with sample size, median and p90. Worker time is
unobserved. Usage shows known-attempt counts and coverage. Unknown usage is never
counted as zero. Compare the observed workload cost and experimental evaluation cost,
and check combined coverage and cost per accepted unit before using totals. API-equivalent
USD is an accounting basis and can differ from the actual invoice. The report cannot
establish savings where the required evidence is missing.

Holdout metrics are sealed in every ordinary report, including after an earlier
disclosure. The owner can disclose them after freezing the decision and tuning
protocol. Disclosure appends a private event to the experiment family's journal. A held-out task reused under another approved
configuration in the same family can be contaminated and is omitted from holdout
metrics and promotion.

```sh
python3 -I scripts/golden-eval.py report --experiment "$experiment" --reveal-holdout
```

## Calculator

Use the [shipped calculator example](../tests/golden/calculator-example.json) to
explore hypothetical cost and acceptance assumptions offline.

```sh
python3 -I scripts/golden-eval.py calculate --scenario tests/golden/calculator-example.json
```

The strong path costs 7 credits. The cheap path costs 4 plus a repair costing 5
with probability `p`. At `p` of 0.2, 0.6 and 0.8, its expected costs are 5, 7 and 8.
Both paths assume acceptance in every branch, and break-even is `p = 0.6`.

In a copy, set probabilities, acceptance chances and planning, execution, tool,
verification, repair and escalation costs per branch using decimal strings. Each
strategy's probabilities must sum to exactly one. The result gives expected cost,
expected acceptance and cost per accepted result. The calculator uses exact fractions,
and a zero acceptance denominator gives a null ratio. An input with unmeasured values
needs explicit scenarios or ranges supplied by the owner.

Replace the example's `"0.2"` parameter with `{"low": "0.2", "high": "0.8"}` to
see a cheap cost range of 5 to 8. The point estimate uses all lower endpoints.
Range extrema consider all combinations of endpoints. An undefined ratio at any
corner makes the ratio range null. Break-even varies only the named parameter,
holding other ranges at their lower endpoints, and requires equal expected acceptance
at both ends of its domain. The result has `kind: hypothetical` and uses no attempt
data.

## Data retention and export

Keep the experiment directory and family disclosure journal private. The
experiment holds byte copies of the approved manifest and approval, the plan, the
ledger, captures, independent evaluations, and report history. Experiment directories
are created with mode `0700` and the variant mapping file with mode `0600`.

The approved `data.retention_days` sets `retain_until` from the UTC experiment start
date. The runner records the approved retention and export policy. The owner applies
the policy manually. Expiry does not delete artifacts and there is no automatic export.
Keep provenance, anonymization records, and the separation between tuning and
holdout evidence when handling approved exports.

Reports omit prompts, model output, transcripts and environment variable values.
They do expose variant identities and the blinded label mapping, along with safe
diagnostics and experiment metadata. Review any report against the export policy
before sharing it. Keep raw captures and the family journal within their approved
access boundary.

The absolute savings view of a frozen economic plan is a separate, optional protocol. See
[Workflow economics](WORKFLOW-ECONOMICS.md). It changes no golden method or report.

## Rollback

Stop approving manifests for the affected configuration and stop launching against
existing approvals. Cancel an active run if needed and keep the ledger and evidence
for review. A new configuration needs its own covering approval. A previously
accepted golden expectation can be restored through the normal candidate review and
acceptance procedure.

The tool never changes a workflow default. If the owner adopted a candidate
separately, restore the previous default through the same configuration or release
process used to adopt it. Record the rollback decision and keep the evidence that
motivated it.
