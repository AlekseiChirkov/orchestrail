spec_path: .ai/specs/058-workflow-economics-pilot.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: not-started
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- flow: full — gate: 1<fail> 2<fail> 3<fail> 4<pass>
- Which coverage interfaces are used → `validate_coverage` for finished records and `compare_arms` for the input of a comparison. No live reading, map or command is called. The rules are in the decision under Coverage records. (source: `scripts/obligation_coverage.py`, `docs/OBLIGATION-COVERAGE.md`)
- What was compared with the present base `8c4e8ba8` → the coverage module and its guide, `scripts/check-run-tests.py`, `scripts/test-set.json`, the source guard, the architecture overview, the decision index and the specification. Unchanged: `equivalence` with `equal`, `denied` and `unknown`, `check`, `decision`, `cutoff` and `gaps`, the digest pins of `scripts/golden_report.py` and of the exceptions manifest, and 182 Python files. Changed in this plan: records are named by `record_digest` and not by `input_digest`, `validate_coverage` returns nothing, `delivered_revision` is an observation, a comparison covers one task and its reasons are rows of `reason` and `arm`, and its result has no validator. So the view takes one comparison input for each matched pair and calls `compare_arms`. The design basis has new digests for the decision index and the specification, where only a link changed. (source: orchestrator brief)
- Which values are calculated again at integration → the number of Python files, the end of the ordered unit list and the digests of the source guard, because other specifications are built at the same time. The recorded count is the present 182 plus 12 new files. (source: orchestrator brief)
- Can T-01, T-02, T-03 and T-05 be built at the same time → yes. They share no file and do not import each other. Names used twice have one owner in the decision, and T-06 compares the copies. Number text uses existing functions. (source: orchestrator brief)
- In which order are the new units registered → after `obligation-coverage`, the present last unit, in the order of the leaves, with isolated Python and the starting values `memory_mib` 96 and `expected_seconds` 5. (source: `scripts/check-run-tests.py`)
- Which delivery interfaces are used → `validate_delivery`, `reconcile_expenses`, `build_report` and `validate_report`, unchanged. Expense IDs derive from their references, because the published report shows totals only. (source: `scripts/retro_delivery.py`)
- Where are checks registered → one standalone suite for each parallel leaf, registered together by the last leaf. Until then `scripts/check-run-tests.py` reports six unregistered files, which is expected and is checked at the end. (source: `scripts/run-tests.py`, orchestrator brief)
- When do heavy checks run → once after all leaves. Leaves use their quick suite and report the others as not run. (source: user)
- Is the noise bound taken from draws or from the pairs → from draws, because the Contracts section defines it so. Median and interquartile range describe the pairs. (source: specification Contracts, AC-02)
- Does an undefined nested draw count as a failed simulation → no, it invalidates the whole sizing. (source: specification Contracts)
- Which rank rule applies → ceil(p·D), not the rule of the existing interval, which stays as it is. (source: specification Contracts)
- Who may supply a replication → only an authorized, centrally managed and independent project with locally verified records. (source: specification Continuous improvement boundary, AC-13)
- Do all simulations of one size share the nested indices → options: (a) one matrix for each size, archived once, fast and repeatable, but simulation errors of one size are correlated, (b) own indices for each simulation, independent, but the archive and the hashing grow by the number of simulations. Option (a), recommended option applied under the owner's delegation. Every simulation still has its own sample and a full nested bootstrap.
- When is an arm order balanced → options: (a) every permutation occurs and uses differ by at most one, (b) exactly equal uses, which would allow only multiples of six blocks for three arms. Option (a), recommended option applied under the owner's delegation. The report shows the count of each order.
- Which weights apply to quality rates → options: (a) the frozen cell weights as for prices, with losing cells listed, (b) unweighted rates, which can hide a loss in a heavy cell. Option (a), recommended option applied under the owner's delegation.
- Is a worse soft safeguard a failure → options: (a) `inconclusive`, because the specification reserves failure for an unsafe arm or zero acceptances, (b) `failure`. Option (a), recommended option applied under the owner's delegation. A safeguard marked hard gives `failure`.
- Which quality designs are supported → options: (a) exact one-sided binomial limits for independent blocks, absolute or comparative, (b) also resampling of rare events, which gives a false zero-width limit without events. Option (a), recommended option applied under the owner's delegation. Any other design is refused as unproven.
- How many replications does owner review need → options: (a) one for review of a project scope and two for central adoption, (b) two in every case. Option (a), recommended option applied under the owner's delegation, because the requirement names a second project and the boundary names two for central adoption.
- How is authority proven offline → options: (a) a document whose digest the plan binds, checked for plan, operation, budget and expiry, (b) a signed envelope as for delivery reports, which adds a key procedure to an offline helper. Option (a), recommended option applied under the owner's delegation. It does not prove who wrote the document, so live use needs a signed owner authority.
- Where does the command live → options: (a) an own script, (b) a subcommand of `scripts/golden-eval.py`, which changes a dispatcher pinned in many guard entries and in a test of its command list. Option (a), recommended option applied under the owner's delegation.
- Can a plan with one treatment factor be supported → options: (a) yes in the stages confirmatory and replication and never in the stage single_factor, (b) also in the stage single_factor, which would turn a two-arm diagnostic without shadow arm and exact release into a recommendation, (c) never, which adds a rule about the number of factors that the specification does not contain. Option (a), recommended option applied under the owner's delegation. No gate changes for it. (source: specification Contracts, REQ-19, REQ-22)
- When has a portability trial failed → options: (a) when the candidate arm failed, or with complete evidence and an adverse reason, (b) with every result that is not supported, which would block a candidate forever because of a missing record. Option (a), recommended option applied under the owner's delegation. Anything unclear is `incomplete`, gives no credit and qualifies nothing.
- Does export need a finished portability trial → no for a nomination, because the transfer specification permits only a nomination without one. The report shows the state, and a failed trial always disables export. (source: 059 specification Contracts, AC-13)
- What does a failure of only the control or shadow arm mean → options: (a) the series is `failure`, and `failed_arms` names the arm without a statement about the candidate, (b) `inconclusive`, which contradicts the rule that an unsafe arm or zero acceptances in the shadow arm fail the series. Option (a), recommended option applied under the owner's delegation. (source: specification Contracts, AC-23)
- Who owns the input of `realized_net` → this protocol. It takes over the entry, the result and the order of reasons from its first consumer, because no rule here contradicts them. (source: Solution Design of 063-research-budget-control)
- Does this protocol prove that the control arm is ordinary work → only for the reading practice. Everything else needs evidence of the consumer. (source: Solution Design of 056-role-cost-evaluation)
- What does the qualification digest cover → the complete signed statement. A consumer can then see a changed signer or validity. (source: orchestrator brief)
- Does a report about the implementation tree count for the built bundle → no. They are separate candidates with separate plans and series. (source: orchestrator brief, REQ-19)
- Does the register define worker or recovery identities → no. Its assignment ID has its own meaning, and a missing match with another record is a gap. (source: Solution Designs of 052-targeted-context-requests and 053-verified-resume-and-reuse)
- What is the channel input → the signed qualification statement of the transfer part, unchanged. This protocol checks its content and leaves the signature to the supplied verifier. A new channel statement needs a new report revision. (source: Solution Design of 059-consented-evidence-transfer)
- How is an expense ID scoped → options: (a) a response without the project, aggregates and shared expenses with it, (b) all with the project, which counts one response twice when two projects report it. Option (a), recommended option applied under the owner's delegation.
- May permissions differ between arms → no. The arms are compared under the same guarantees, so a different permission is refused and not a factor. (source: specification Continuous improvement boundary)
- What happens with the losing cell of a mixed workload → it stays in the estimate and is listed. A losing positive-weight cell or a changed sign withholds the broad claim and leaves a narrower scope to a new confirmation. (source: specification Residual risk controls)
- Does a repeated block create a second independent block → no. Its new assignments and all costs stay in the original block. (source: specification Edge Cases)
- Which steps need separate approval → calibration with real sessions, shadow and candidate runs, replication on a second or third project, use of real delivery or coverage records, any holdout disclosure, channel qualification with real data, deployment and publication. None is part of acceptance. (source: specification Notes, Edge Cases)

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. The specification asks for a separate view in the golden report module and forbids changes to its methods and to the testing-method pilot. Golden stages are already separate standard-library modules that exchange JSON documents, so the new parts follow that layout. All names below are exact.

**Common rules**
- Amounts, rates and weights are exact. Input amounts are canonical nonnegative decimal strings. Weights are decimal strings or reduced fractions such as `9/10`. Output uses the form of the delivery report: a finite decimal, else a reduced fraction, with a leading minus sign when negative. Nothing is rounded before a comparison. Only a label such as `13.91` is rounded, half to even, to two decimals.
- An observation is `{value, reason}` with exactly one null. Every null result has a fixed reason. A gate is `{passed, reasons}`.
- Records are canonical JSON with `schema_version` 1 and `kind`. IDs are unique nonempty strings. Equal inputs in any order give equal bytes. Digests use `usage_telemetry_contract.content_id`.
- Modules do not open files, read a clock or use the network. A verifier `verify(record)` for authority and evidence is supplied by the caller, as in `scripts/retro_delivery.py`. Only the result `True` counts as verified, and its exceptions propagate.
- Number text has one source and needs no new shared file. Input decimals are checked by `contract.validate_decimal`, decimals or fractions are read by `outcomes._comparison_amount`, and output is written by `outcomes._ratio_text`. That function writes −1/4 as `-.25`, so a negative value is written as `-` and the text of its absolute value. Only `scripts/economics_statistics.py` does this, as `amount_text(value)`, and planning and view import it from there. Protocol, ledger and verdict return no negative fraction. They report both sides and not their difference.
- Protocol, ledger, statistics and verdict do not import each other. A name that two of them use is written literally in both, one part owns it, and the view suite compares the copies.

| Names | Owner | Also written in |
|---|---|---|
| Stages, arm roles, stratum ID with `+` | Protocol | Statistics (stratum ID), verdict (stages, roles) |
| Gate names, codes of the verdict order, `component` and `portability` states | Verdict | Protocol (`component` in `history`) |
| Purposes, cost states, `delivery_expense_set` | Ledger | None |
| `economics_table`, interval reasons, `amount_text` | Statistics | None |

**`economics_plan`** has `series_id`, `project_id`, `revision`, `frozen_at`, `stage`, `environment`, `arms`, `contrast`, `cells`, `minimum_blocks`, `blocks`, `repetitions`, `order`, `controls`, `statistics`, `economics`, `safeguards`, `limits`, `follow_up`, `holdout` and `authority`.
- `stage`: calibration, single_factor, interaction, joint, confirmatory or replication.
- `environment`: `source_digest`, `installed_digest`, `harness`, `harness_version` and `snapshots`.
- Arm: `arm_id`, `role` (control, ordinary_repeat, shadow or candidate), `release_digest`, `model`, `effort`, `permissions`, `reading_mode` (full, preset_sections, targeted or ordinary), `mandatory_inputs_digest` and `factors`. The confirmatory arms are A control, B shadow and C candidate.
- `contrast`: `control`, `candidate`, `required_arms`, `basis`, `unit`, `treatment_factors`, `effect` (S), `forecast`, `falsifier`, `main_role` and `look`, which is always `single`. `main_role` is the ID of the role whose settings the arm fields hold. `control` and `candidate` are arm IDs, and `control` is the arm with the role control.
- `treatment_factors` is a sorted list without repetition. A name is `model`, `effort` or `reading_mode`, which compares this field of the arms, or a key of `factors` that every arm has. A key of `factors` is any other ID that does not name a field of the cell key (see "Protocol interface as built"). For one part, use `handoff:<handoff_id>` or `boundary:<name>`.
- Rule for role settings: the main role always uses the plain names `model` and `effort`, and every other role uses `model:<role>` and `effort:<role>`. The arm fields `model` and `effort` hold the values of the main role. A key `model:<main_role>` or `effort:<main_role>` is refused with `factor_name_invalid`, so one setting never has two names.
- The list equals the names whose values differ between control and candidate. An undeclared difference gives `factor_undeclared`, a listed name without a difference gives `factor_unchanged`. `permissions` and `mandatory_inputs_digest` are equal in all arms and never a factor. A different `release_digest` is no factor. Shadow and ordinary repeat have the values of the control for every listed name.
- Number of names: none for calibration, one for single_factor, at least two for interaction and joint, at least one for confirmatory and replication. Required arms are control and ordinary repeat for calibration, where `candidate` names the repeat, at least control and candidate for the three component stages, and control, shadow and candidate for confirmatory and replication. A further arm of a component stage, such as a third reading mode, is a diagnostic.
- Cell: `cell_id`, `weight` and the joint key `task_class`, `cache`, `source_family`, `difficulty`, `model`, `load_band`. The key field `model` is null when `model` or a name `model:<role>` is a treatment factor. The other fields are never a factor and never null. The key uses the assigned value and never the observed one.
- Block: `block_id`, `unit` (task, team or project), `isolation_evidence` and `units` with `unit_id`, `arm` (null for a task unit) and `tasks` with `task_id`, `input_digest` and `cell_id`. The stratum ID is the sorted distinct cell IDs joined by `+`. `minimum_blocks` maps a stratum ID to a positive integer.
- `controls`: `control_id`, `class`, `fault_digest`, `alternative_digest` and the observations `fault_detected` and `alternative_accepted`.
- `statistics`: `seed`, `draws`, `simulations`, `target_power`, `calibration_digest` and `sizes` with `size_id`, `allocation` for each stratum, `contrast_cost`, `shadow_cost` and `safeguard_cost`. Sizes ascend by total block count.
- `economics`: `risk_reserve`, the observation `acceptance_forecast`, `horizon` and `adverse` with one scenario of each kind `lower_volume`, `added_maintenance`, `cache_mix` and `rollback`.
- Safeguard: `safeguard_id`, `outcome`, `hard`, `claim` (absolute or comparative), `margin`, `confidence`, `unit`, `follow_up_ms`, `multiplicity`, `look`, `interval_method` and `minimum_units`. The first check showed that the specification freezes the last four before disclosure too. `multiplicity` is always `bonferroni`, `look` always `single` and `interval_method` always `exact_binomial`, as F10 computes them. `minimum_units` is the required precision as a positive count of independent units. `limits`: `budget`, `max_attempts` and the observation `max_mean_delay_ms`. `holdout`: `family`, `custodian` and `prior_uses`. `authority`: `authority_id`, `digest`, `operations`, `budget` and `expires_at`.

**Register.** One row has `assignment_id`, `result_id`, the key `series_id`, `project_id`, `task_id`, `input_digest`, `arm_id`, `repetition`, and `block_id`, `unit_id`, `cell_id`, `stratum_id`, `position` and `repeat_of`. The assignment ID is `a-` and the result ID `r-` with the first 32 hexadecimal digits of the SHA-256 of the canonical key, prefixed by `assignment:` or `result:`. A retry or repair keeps both. A repeat of a disrupted block uses the next repetition number and stays in its original block.
- The register defines no worker. The `worker` of a context read and every other worker ID come from other records, are not comparable through this register, and a missing match is a gap.
- `assignment_id` of this register names a task, arm and repetition. It is not defined as the `identity.assignment_id` of a recovery record, which for provider requests is the key of a delivery record. The two are not comparable, and a missing match is a gap. Equal text alone is no proof of the same assignment.
- Order: sort the blocks of a stratum by SHA-256 of `<seed>:order:<block_id>`, then block ID. Block number i, from zero, takes permutation i modulo k! of the lexicographic list of the k arm orders. Uses may differ by at most one and every permutation must occur.
- `validate_plan(plan)` returns the same plan unchanged or raises `ValueError`. It checks shape and inner consistency for every stage. It does not check authority, expiry, holdout use or admission, which are gates. `plan_digest(plan)` validates first and returns 64 lowercase hexadecimal digits: `content_id` of the plan with every list without a meaning of order sorted. A report belongs to a plan when its `plan_digest` equals this value.
- `release_digest` is an opaque digest of the complete release that an arm runs. This protocol compares it only for equality and cannot see what it names. It has one meaning in all arms, revisions and replications of a series.
- An implementation tree before a merge and the built bundle of a release are two candidates. Each has its own digest, plan, series and report. The outcome, replication, portability or failure in a report about one never counts for the other, also when both were built from the same content. Only the component support of an earlier trial can be used by another series, because it is a statement about a factor and not about a release.
- `check_reading_modes` compares the reading practice only. Its reason `ordinary_control_missing` stands in `facts.gates.reading_modes.reasons` and appears at the top level as `reading_modes_invalid`. A passed gate is no proof that the control arm has ordinary settings, handoffs, decomposition or a disabled loop. This protocol does not check these. A consumer that needs this proof must bring its own evidence, as the role comparison does.
- Functions: `validate_plan`, `plan_digest`, `build_register`, `check_controls`, `check_order`, `check_reading_modes`, `classify_exposure`, `admit_contrast` and `plan_repeat`.

**Ledger.** `economics_ledger_input` has `series_id`, `cutoff`, `basis`, `unit`, `assignments` (`assignment_id`, `result_id`, `arm_id`), `expenses`, `nonstarts`, `decisions` and `measures`. An expense has `expense_id`, `purpose` (recurring, one_time or unresolved), `category`, `costs` in the shape of the delivery envelope, `allocations` (an observation with `assignment_id` and `share`), `source_digest` and `observed_at`. A decision has `result_id`, `kind` (technical or procedural), `state`, `sequence`, `evidence_digest` and `observed_at`. The result `economics_ledger` has `rows`, `arms`, `investment`, `unresolved_expense_ids`, `unallocated_expense_ids`, `conflicts`, `gaps`, `measures`, `cash_savings` and `complete`. The cost state of a row is `known`, `verified_zero` or `unknown`. Functions: `build_ledger` and `delivery_expenses`.
- Two expense records are equal when purpose, category, costs and allocations are equal. `source_digest` and `observed_at` may differ, because one expense can be present in several reports.
- `delivery_expenses(envelope, report)` accepts a valid envelope and the valid report of exactly this envelope, else it raises `ValueError`. It returns `delivery_expense_set` with `project_id`, `task_id`, `input_digest`, `expenses`, `flags` and `complete`. An item has `expense_id`, `kind`, `reference`, `attempt_ids` and `costs` of one entry of `expense_references`. `flags` lists every gap, conflict and unpriced attempt of the report. The caller adds purpose, category and allocations.
- The expense ID is `x-` and the first 32 hexadecimal digits of `content_id` of the list `["expense", kind, project, reference]`. `project` is null for a `response`, because provider, scope and response ID are unique everywhere. It is the project ID for an `aggregate` and a `shared_expense`, whose IDs are scoped to the project. Attempts, roles and amounts are not part of the ID. So the same expense in two reports has one ID, and a changed amount is a visible conflict. One expense of two projects is not joined by this rule. It must be entered once with its shares.

**Protocol interface as built.** Every check returns a record with `gate`, which is exactly `{passed, reasons}`, and its details. Only `admit_contrast` returns three named gates instead. A malformed input raises `ValueError`.

| Call | Result |
|---|---|
| `build_register(plan)` | `economics_register` with `schema_version`, `kind`, `series_id`, `project_id`, `plan_digest` and `rows` |
| `check_controls(plan)` | `gate`, `controls` (`class`, `control_id`, `reasons`). An absent class has a null `control_id`. |
| `check_order(plan)` | `gate`, `uses` (`stratum_id`, `arm_ids`, `count`) for every permutation |
| `check_reading_modes(plan)` | `gate`, `modes` by arm ID |
| `classify_exposure(plan, observations, repeats=())` | `gate`, `groups` (`cold`, `repeated`, `unknown`, `mode_violation`) with assignment IDs, `rows` |
| `admit_contrast(plan, history, verify)` | three gates: `admission`, `release`, `holdout` |
| `plan_repeat(plan, request, verify, repeats=())` | `gate`, `block_id`, `rows`. A refusal has no rows. |

- Register: positions count from zero, repetitions from one. The canonical key is the JSON object of the six key fields. A later revision of the plan with equal keys keeps all IDs and changes only `plan_digest`.
- Exposure observation: `assignment_id` and the observations `cache`, `reading_mode` and `position` (the realized place in the order). A row of the result has `assignment_id`, `arm_id`, `group`, the three observations and `reasons`. The groups are disjoint: a mode violation comes before unknown, and unknown before the cache state.
- `repeats` holds the complete rows of earlier repeats. A partial or changed repeat is refused, and so is a row with other fields, a nested value or a `block_id` that is no valid ID. Each raises `ValueError`. A repeat covers all tasks and repetitions of its block. Repetition r becomes r plus `repetitions`.
- Repeat request: `economics_repeat_request` with `schema_version`, `kind`, `plan_digest`, `block_id`, `cause` (external, internal or unknown), `evidence_digest`, the observations `cost` and `spent`, and `requested_at`. The limit is the smaller budget of plan and authority. The authority needs the operation `repeat`. `verify` is asked about the request and about the authority of the plan.
- A supported earlier trial counts only when `verify` returns `True`. A doubtful trial whose factors are all in the plan always counts. A series in its own history is refused. `release_not_exact` means that the holdout family was already used under another candidate digest.
- The control must read `full`. If any arm reads `ordinary`, the control must be that arm. An ordinary practice that no arm declares is not visible.

Plan fields:
- `order` is the literal `seeded_permutations`, and the seed is `statistics.seed`. `follow_up` is `{duration_ms}`.
- `snapshots`, `permissions`, `operations` and `prior_uses` are lists of IDs. `forecast`, `falsifier` and `horizon` are text.
- An adverse case is `{kind, value}`: a positive integer below a known forecast for `lower_volume`, an amount for `added_maintenance` and `rollback`, and a weight for every cell for `cache_mix`.
- The assigned cache of a cell is `cold` or `repeated`. A cell ID never contains `+`. A cell model that is not null equals the model of every arm.
- `calibration_digest` may be null only in the stage calibration. A missing minimum of a stratum, a null forecast and a null delay limit are valid and withhold a result later. A minimum for an unknown stratum is refused.
- `sizes` and `treatment_factors` must already be in order. Every other list may have any order.
- `required_arms` equals the defined arms. A further arm of a component stage may have the role candidate and may then differ in unlisted settings. Shadow and ordinary repeat equal the control in every setting.
- A task belongs to one block. At least one safeguard is needed, and its margin is below 1. Its `multiplicity` is the literal `bonferroni`, `look` is `single` and `interval_method` is `exact_binomial`. Any other value is refused. `minimum_units` is a positive integer.
- No key of `factors` may name a field of the cell key, because a treatment factor is no part of the joint key. The part of the key before its first `:` decides. If it is `task_class`, `cache`, `source_family`, `difficulty` or `load_band`, the plan is refused with `factor_name_invalid`, so `cache`, `cache:` and `cache:<role>` are all refused. This holds for every key of `factors` in every arm, also when it is not a treatment factor. `model:<role>` stays allowed, except for the main role, and a cell with a model contrast leaves its `model` null. Another spelling, such as `Cache` or `cache-policy`, is not recognised.
- In a team or project block, every required arm is present and all arms cover the same set of cells. Otherwise they are not matched and the plan is refused. The number of tasks in a cell may differ between the arms.
- The seed and every count are at most 2^53 − 1. Every text must be encodable as UTF-8, so a lone surrogate is refused.

| Gate | Reasons in their order |
|---|---|
| `controls` | `control_missing`, `fault_missed`, `alternative_rejected`, `control_unknown` |
| `order` | `order_unbalanced` |
| `reading_modes` | `mandatory_inputs_differ`, `ordinary_control_missing` |
| `exposure` | `exposure_missing`, `exposure_unknown`, `cache_differs`, `mode_violation`, `order_differs` |
| `admission` | `single_factor_missing`, `history_unverified`, `contributor_doubtful` |
| `release`, `holdout` | `release_not_exact`, `holdout_used` |
| Repeat | `plan_differs`, `cause_not_external`, `request_unverified`, `repeat_used`, `operation_not_authorized`, `authority_unverified`, `authority_expired`, `amount_unknown`, `budget_exceeded` |

`ValueError` codes of the plan: `factor_name_invalid`, `factor_undeclared`, `factor_unchanged` and `permissions_differ`.

Limits: an earlier trial or repeat that the caller leaves out is not discovered. The history names no tasks of an earlier trial, so tasks that a plan uses again are not discovered either. The random assignment of team arms is not proven. A replication needs no earlier confirmatory trial of the same release. A repeat request that is older than the plan is not refused.

**Ledger interface as built.** A malformed input raises `ValueError` before the verifier is asked.

| Call | Result |
|---|---|
| `build_ledger(ledger_input, verify)` | `economics_ledger` |
| `delivery_expenses(envelope, report)` | `delivery_expense_set` |

Input, beside the recorded fields:
- A nonstart has `assignment_id`, `evidence_digest` and `observed_at`.
- A measure has `measure_id`, `assignment_id`, `measure` (tokens, human_time, wait_time, elapsed_time, infrastructure_time or quota), `unit`, the observation `quantity`, `source_digest` and `observed_at`.
- A decision state is accepted, rejected, reopened or unresolved, as in a delivery report.
- The assignment list is not empty. A share is positive and names an assignment once.

Verifier:
- `verify` is asked about a copy of every expense, measure and nonstart up to the cutoff for a listed assignment, and of every decision that decides. Expenses and measures are asked about whatever their time or assignment is. The view must therefore accept valid expense and measure records.
- Only `True` counts. An exception ends the call without a ledger.
- An expense without a verified source keeps its place and loses its amounts. One verified record proves equal records.

Amount row: `known_amount`, `total` and `reasons` with `basis` and `unit`, or with `measure` and `unit`. `total` is null when a reason withholds it, and `known_amount` is null when nothing is known. Every basis of the input and the basis of the contrast has a row.

| Part | Fields |
|---|---|
| Row | `assignment_id`, `result_id`, `arm_id`, `cost_state` (in the basis of the contrast), `costs`, `expense_ids`, `accepted` (boolean), `decisions` (`technical` and `procedural`, each `state`, `reason`, `evidence`), `measures` |
| Arm | `arm_id`, `assigned`, `accepted` (count), `acceptance` (text such as `0.5`), `expense_ids`, `one_time_expense_ids`, `prices` and `full_prices`: amount rows with `price`. The full price adds allocated one-time costs. |
| `investment` | `expense_ids`, `costs`, `pilot_spend`. The planning part reads the investment from `costs`. |
| `measures` | Amount rows with `arm_id` |
| `gaps`, `conflicts` | `{kind, ids}` and `{kind, id, claims}` with `expense_identity` or `measure_identity` |
| `cash_savings` | Always null: `arms_not_compared` when every arm has a known total in the basis `billed`, else `billing_evidence_absent` |

- An expense ends in the first place that applies: conflict, gap `expense_unlisted`, unallocated, then by purpose unresolved, investment or its assignments. Pilot spend is the sum of all except the first two.
- An expense without shares that sum to one is unallocated for every purpose. A cost of the whole trial gets its shares over the assignments. Without them it withholds the investment if it is one-time, and the prices of all arms.
- `complete` is true without gaps, conflicts, unallocated and unresolved expenses. An unknown amount in another basis withholds only that basis.
- The highest sequence up to the cutoff decides, also when it is not verified. An absent decision is no gap.
- A late decision or nonstart does not count. A late expense or measure counts. Each is a gap.
- Any expense and any quantity except a known zero contradicts a nonstart. So does every decision up to the cutoff with the state accepted or reopened, of either kind, also when a later record replaces it, when it is disputed or when it is not verified. A rejected or unresolved decision alone does not contradict. A decision after the cutoff does not contradict and is the gap `decision_after_cutoff`.

All lists of reasons and gaps are in alphabetical order.

| List | Codes |
|---|---|
| Reasons of a cost | `amount_absent`, `cost_unobserved`, `expense_conflict`, `expense_unallocated`, `expense_unlisted`, `expense_unverified`, `purpose_unresolved` and the reasons of the input amounts |
| Reasons of a measure | `measure_absent`, `measure_conflict`, `measure_unverified` and the reasons of the input |
| Reason of a price only | `no_accepted_results` |
| Reasons of a decision | `decision_absent`, `decision_conflict`, `decision_unresolved`, `decision_unverified` |
| Gaps | `amount_unknown`, `cost_unobserved`, `decision_after_cutoff`, `decision_conflict`, `decision_unlisted`, `decision_unresolved`, `decision_unverified`, `expense_after_cutoff`, `expense_unlisted`, `expense_unverified`, `measure_after_cutoff`, `measure_unlisted`, `measure_unverified`, `nonstart_after_cutoff`, `nonstart_contradicted`, `nonstart_unlisted`, `nonstart_unverified`, `shares_unreconciled` |

`flags` of a delivery set has rows `{kind, name, details}`: `coverage` (flag, reasons), `gap` (kind, IDs), `conflict` (kind, claims with amounts) and `unpriced_attempt` (attempt ID, empty). A flag that does not apply is left out. `complete` is true without flags. The report is accepted only when some verifier could have produced it from this envelope, else `ValueError`. It is rebuilt with the delivery code from the evidence that it shows as confirmed, and the whole reports are compared. A decision record counts when the report cites its file for the same result and obligation. A coverage claim counts when its file, state and reason show in every row that it concerns: the row of its assignment, or all rows for a claim about the whole delivery. A refused doubt about usage of the whole delivery can show there too, so a second rebuilt report without it is compared as well. One file has one answer for all records of one place, and it can have different answers for different places. Claims of no work are the exception, because the report cites no file for them: the complete claims of the reported nonstarts count, whatever another claim of the same file says.

Limits: an expense names no attempt, so a changed attempt is a conflict only with another allocation or amount. An expense observed after the cutoff counts and makes the ledger incomplete. A record that the caller leaves out is not discovered, except that an assignment without any expense or proof is unknown. The ledger does not know the control and states no difference. The totals of a row do not show an expense without shares, so a reader must look at `complete` or at the arm. The purpose of an expense that is not verified is taken as stated, with the gap `expense_unverified`. Two things about a delivery report are not visible: whether the real verifier would refuse evidence that the report calls confirmed, and whether it confirmed a record that the report leaves out, such as a later withdrawal.

**Statistics.** `economics_table` has `arms`, `required_arms`, `weights`, `minimum_blocks` and `blocks` with `block_id`, `stratum_id` and `rows` of `arm_id`, `cell_id`, `assigned`, `accepted` and `cost`. An absent row means zero assignments. The table and this module do not know basis or unit. The view adds them. The result `savings_estimate` has `prices`, `savings`, `interval`, `undefined_draws`, `independent_blocks`, `undersized_strata`, `diagnostics`, `cells`, `leave_one_out` and `archive`. `savings` is an observation of one amount. `interval` is an observation whose value has `lower`, `upper`, `level` (always `0.95`), `draws`, `lower_rank` and `upper_rank`. A withheld interval is null with the reason `undefined_draw`, `stratum_undersized` or `minimum_missing`. Functions: `validate_table`, `draw_indices`, `arm_price`, `estimate_savings` and `compact`.

- Signatures: `validate_table(table)`, `draw_indices(seed, stream, sources, draws, taken=None)`, `arm_price(table, arm_id, multiplicities=None)`, `estimate_savings(table, *, control, candidate, seed, draws, shadow=None)`, `compact(table)`, `draw_prices(compacted, draw)` and `amount_text(value)`. The table has no roles, so the caller names them. Control and candidate are required arms. `sources` maps a stratum ID to its block count, and `taken` is the number drawn when it differs. `multiplicities` names every block.
- `draw_prices` returns `[numerator, denominator]` for each required arm in ascending ID order, or None for an undefined draw. It is the only fast price calculation and does not check index ranges.
- `compact` has `arms` (required arms), `cells`, `weights`, `weight_scale`, `cost_scale` and `strata` with `stratum_id`, `block_ids` and flat `rows`: assigned, accepted and scaled cost for each arm and in it each cell.
- `savings_estimate`: `prices` maps every arm to an observation. `cells` maps a cell to `prices` and `savings`. `diagnostics` has `shadow_overhead` and `difference_to_shadow`, both null with `shadow_missing` when no shadow is named. `leave_one_out` has `block_id` and `savings`, and the omitted block has the largest unweighted cost over the required arms. `undefined_draws` and `independent_blocks` are integers. `undersized_strata` has rows of `stratum_id`, `blocks` and `minimum`, also for a planned stratum without blocks.
- `archive` has `algorithm`, `seed`, `stream`, `draws`, `strata` (`stratum_id`, `block_ids`), `indices` by draw, stratum and position, and `digest`, the `content_id` of the other fields. It has no task IDs.
- Reasons: the interval takes the first of `undefined_draw`, `stratum_undersized` and `minimum_missing`. Undefined savings take the reason of the first price, then of the second, and `cell_unassigned` comes before `no_accepted_results`. An arm that is not required never withholds the interval.
- Refused with `ValueError`: another stream name, `accepted` above `assigned`, a cost without an assignment, an unreduced fraction or `n/1`, an amount longer than 512 characters, a block without rows, a stratum ID that differs from the cells of the rows, and a cell ID with `+`.

**Verdict interface as built.** A malformed or contradictory input raises `ValueError`. Lists of reasons are alphabetical. The verdict sorts by step first.

| Call | Result |
|---|---|
| `measure_outcomes(rows, weights)` | `arms` (`arm_id`, `assigned`, `rates`, `cells` with `cell_id`, `assigned`, `rates`) and the observation `follow_up_end` |
| `compare_safeguards(rows, weights, *, control, candidate, max_mean_delay_ms)` | `gate`, `comparisons` (`measure`, `control`, `candidate`, `state`: kept, worse or unknown), `max_mean_delay_ms`, `follow_up_end`, `losing_cells` |
| `check_continuation(facts)` | `continue`, `reasons`, `expense_ids` (sorted) |
| `judge_replication(rows, subject)` | `state`, `rows`, `candidate_digest` |
| `decide(facts)` | `outcome`, `reasons`, `failed_arms`, `adoption_scope`, `component`, `portability`, `export_allowed`, `export_blockers`, `broad_claim` |
| `check_channel(channel, cutoff, verified)` | `channel_qualified`, `reasons` and the observations `qualification_digest` and `valid_until` |
| `feedback_value(audit)` | `audit_miss_rate`, `duplicate_rate`, `tested_hypothesis_share`, `basis`, `unit`, `level_costs` |

Constants: `STAGES`, `ARM_ROLES`, `COMPONENTS`, `PORTABILITY_STATES`, `OUTCOMES`, `GATES`, `FAILURE_REASONS`, `INCONCLUSIVE_REASONS` and `VERDICT_REASONS`.

Input:
- In an outcome row every field except the four IDs is an observation. `started`, `first_accepted` and `accepted` are flags, `follow_up_end` is a time, and the others are counts. More defects detected than seeded, or accepted results, elapsed time, rework, regressions or detected defects without a start, are refused.
- `weights` maps every cell to a positive decimal or reduced fraction, with the sum one. `max_mean_delay_ms` is an observation of a count.
- Continuation facts are the observations `stale_rule`, `unauthorized_transfer`, `missed_approval`, `critical_failure`, `hard_safeguard_loss` (flags), `budget` and `spent` (amounts), and the list `expense_ids`.
- An audit has the observed counts `audited`, `missed`, `findings`, `duplicates`, `hypotheses` and `tested`, then `basis`, `unit` and `levels` (`level` and the observations `cost` and `judgments`). A ratio is `{value, reason, numerator, denominator}`, and a level cost is for each judgment.
- `verified` is the finished answer of the verifier. Only `True` counts.

Rates: `first_acceptance`, `acceptance`, `unassisted_completion`, `required_approvals`, `rework`, `confirmed_regressions`, `defect_detection` and `mean_elapsed_ms`. Numerator and denominator are weighted separately, as in F1. `required_approvals` is reported and never compared. `losing_cells` are cells in which a compared rate other than the delay is worse. They are not the losing cells of the savings.

| List | Codes |
|---|---|
| Undefined rate, first that applies | `cell_unassigned`, `measure_unknown`, then `no_seeded_defects` or `no_started_assignments` |
| Follow-up, first that applies | `no_assignments`, `follow_up_unknown`, `follow_up_differs` |
| Gate `safeguards` | `autonomy_reduced`, `delay_limit_exceeded`, `delay_limit_missing`, `safeguard_unknown`, `safeguard_worse` |
| Gate `threshold` | `savings_not_above_threshold`, `threshold_missing` |
| Gate `sensitivity` | `sensitivity_failed`, `sensitivity_missing` |
| Gate `recomputation` | `recomputation_absent`, `recomputation_conflict` |
| Continuation | `budget_spent`, `continuation_unknown`, `critical_failure`, `hard_safeguard_loss`, `missed_approval`, `stale_rule`, `unauthorized_transfer` |
| Channel | `channel_expired`, `channel_failed`, `channel_incomplete`, `channel_not_attempted`, `channel_runs_dependent`, `channel_runs_differ`, `channel_unverified` |
| Feedback, first that applies | `empty_denominator`, `measure_unknown` |

Settled readings:
- All rows of a series, the shadow included, need one equal `follow_up_end`. Otherwise the gate has `safeguard_unknown`. The same holds for an arm without any seeded defect.
- Spend equal to the budget is spent. An unknown fact stops with `continuation_unknown`. A hard loss stops too.
- All 16 gates are required in every stage. A gate that passed with reasons or failed without one is refused. The gates `threshold`, `sensitivity`, `safeguards` and `recomputation` accept only their own codes.
- Evidence is complete when the flag is true, both ID lists are empty and every required role has a count. Otherwise `evidence_incomplete` applies.
- An arm has one role. Every stage has at most one control. In calibration, confirmatory and replication each role occurs at most once, and only required roles are allowed. A missing role gives `evidence_incomplete`.
- `broad_claim` is `allowed` only for a supported outcome. `adoption_scope` is `none` for `local_only`.
- A successful but unmanaged replication is `excluded` with `project_not_independent`. An unmanaged failure counts. A supported report without a plan is `excluded` with `cells_unsupported` and `stage_not_replication`.
- A replication report that no verdict could give is refused. Its outcome fits its reasons, its failure codes equal those of its failed arms, `evidence_complete` false needs `evidence_incomplete`, `no_accepted_results` never stands with `evidence_incomplete`, and at most one control failed. Without `stage_not_confirmatory` each role failed at most once and `ordinary_repeat` never. The order of the reasons does not matter. `evidence_complete` true with `evidence_incomplete` is possible. A row without a project and a count instead of rows are refused.
- A signer who is an operator gives `channel_runs_dependent`.
- `export_blockers` lists the sorted IDs of all replications with the exact candidate digest that claim a failure of the candidate: a failed arm with the role candidate, or an adverse reason under the conditions of the state table without complete evidence. Verification does not matter, and the states of the rows do not change. While the list is not empty, the export is closed and the portability is `failed` or `incomplete`, so a supported outcome is at most `local_only`, also beside a successful replication.

Limits:
- A report that becomes null claims nothing any more. The claim also ends when a later report of the same trial has an unknown value in place of the adverse one, such as `safeguard_unknown` for `safeguard_worse`. Beside a success the verdict can then rise, so the caller must keep every finished report and not only the last one. A saving that is too low or a failed sensitivity is no claim while the control or shadow arm failed, because that comparison is void.
- Projects and authorities are compared in the order of `replication_id`. Overlapping ones can count too few successes, never too many. Another state of one row can then let two later ones count.
- Zero acceptance without complete evidence is `inconclusive` and not `failure`. Both permit nothing for that series. As a replication of another series such a report claims no failure any more.
- A replication report does not name its stage or its missing IDs. The stage of its row must agree with `stage_not_confirmatory`: a row in confirmatory or replication never has it in its report, a row in every other stage always has it, otherwise the row is refused. Beyond that, a report that another stage or other facts could give is accepted, and a row without a plan has no stage to compare.
- Cells are compared by ID only. The view passes a digest of the joint key.

**Planning.** `calibrate`, `simulate_sizes`, `select_size`, `threshold`, `stress`, `binomial_limits`, `required_units`, `check_precision` and `realized_net`. Each returns its values, a gate and, for draws, an archive. The result of `threshold` has `noise`, `investment`, `reserve`, `forecast`, `h`, `net`, `break_even_volume` and the gate. `net` is the conservative net of F8 for the whole horizon and not for one result.
- `realized_net(entries, *, basis, unit)` is the only calculation of realized net. An entry has exactly these fields:

**Planning interface as built.** A malformed input raises `ValueError`. Gate reasons are alphabetical, except the recorded order in `realized_net`.

- `calibrate(table, *, first, second, seed, draws)`
- `simulate_sizes(table, frozen, *, first, second, effect, h, budget)` and `select_size(frozen, simulated, *, budget, minimum_blocks, safeguards)`, where `frozen` is `plan.statistics`
- `threshold(*, noise, investment, reserve, forecast, savings, lower)`, all observations except `reserve`. A finished estimate holds its lower bound inside `interval.value`, so the view passes it as an own observation.
- `stress(table, calibration, adverse, *, control, candidate, first, second, seed, draws, investment, reserve, forecast)`
- `binomial_limits(events, units, alpha)`, `required_units(safeguards)` and `check_precision(safeguards, observations, *, control, candidate)`. An observation is `safeguard_id`, `block_id`, `arm_id`, `events`.
- A request above a limit raises `ValueError("work_limit")` before any draw. `WORK_LIMIT` allows 200,000,000 simulations × draws × blocks. `STEP_LIMIT` allows 2,500,000,000 simulations × draws × (blocks + 20) × (cells + 3), summed over the affordable sizes, which is at most about two minutes. An archive holds at most 1,000,000 indices. For a sizing this is draws plus simulations, times blocks. A calibration and `stress` count draws times blocks, with at least one block, and `stress` uses the larger of its two tables. `BINOMIAL_LIMIT` allows a judgement of at most 24,390 units without an event. `required_units` and `select_size` raise `work_limit` instead of naming more. At 95 percent the finest margin is 0.000123 for one absolute claim (24,355 units), 0.000152 for one comparative claim or two absolute claims (24,268 units), and 0.00018 for two comparative claims (24,343 units each). `check_precision` can still raise with many events: 20,000 units allow at most 21, and about 2,100 units are possible when half have one. The caller must bind `calibration_digest` and `target_power` to the frozen plan. With very few draws the lower bound can lie above the point estimate. A shown harm limit is rounded up to twelve decimal places. An absolute claim needs the exact comparison and also a shown limit within the margin, so a margin below 0.000000000001 is never proven, and a limit equal to the margin can fail when it is rounded. The number of cells is limited only for the time of a simulation.
- One undefined draw or another sizing fault invalidates all sizes, and an effect not above H gives no simulation. `select_size` derives all archived indices again and refuses a difference. It cannot check the success counts, because it has no table.
- A size needs the larger of `minimum_units` and the zero-event count for every safeguard. A margin of 0 can never be sized. Precision counts matched blocks, whatever the `unit` of a safeguard says.
- A missing value gives only `threshold_missing`. The break-even volume uses the point estimate and is returned beside a forecast too.
- A scenario recomputes estimate, interval, noise, H and net, and no sizing. A sign change to zero is a reversal. `losing_cells` also lists a cell whose savings are unknown, and a saving of zero is no loss.
- A comparative claim needs the same blocks in both arms. An unknown event leaves the safeguard unproven. An absolute claim uses only the candidate.
- A `size_id` outside ASCII is refused, although the plan accepts it, because the draws refuse it.

| Field | Content |
|---|---|
| `entry_id` | Benefit ID, or the expense ID of a charge |
| `kind` | `avoided_cost`, `recurring`, `one_time` or `unresolved`. The kinds `forecast` and `unused_reserve` are known only to be refused. |
| `amount` | Observation. The value is a nonnegative decimal string or reduced fraction. |
| `basis`, `unit` | Must equal the arguments |
| `effect_ids` | For `avoided_cost` at least one effect that it covers, otherwise empty |
| `expense_ids` | For `avoided_cost` the costs that belong to it, otherwise empty |
| `evidence_digest` | Verified evidence, or null |

- The result has `basis`, `unit`, `credited`, `charged`, `net`, `effect_ids`, `expense_ids` and `gate`. The three amounts are observations. `credited` is the sum of the avoided costs, `charged` the sum of all other entries, and `net = credited − charged` can be negative. A charge of unresolved purpose counts in full. The sum of a kind without an entry is zero, because the list is complete by contract. `effect_ids` has the effects of all avoided costs and `expense_ids` the IDs of all charges, both sorted.
- Reasons in this order: `no_entries`, `entry_repeated`, `forecast_refused`, `reserve_refused`, `basis_mismatch`, `amount_unknown`, `evidence_missing`, `effect_overlap` (one effect in two entries) and `expense_missing` (a named expense is no charge of the list). `gate.reasons` has all that apply. Then all three amounts are null with the first reason, and both ID lists are empty. No part of a sum is returned. A malformed entry raises `ValueError`.
- An unknown amount is never zero, and a verified zero is a known amount. One entry ID counts once, so a one-time cost is subtracted once.

**Verdict.** The functions and shapes are under "Verdict interface as built". An outcome row has `assignment_id`, `arm_id`, `cell_id`, `block_id`, `started`, `first_accepted`, `accepted`, `unscheduled_help`, `required_approvals`, `elapsed_ms`, `rework`, `confirmed_regressions`, `seeded_defects`, `detected_defects` and `follow_up_end`, with an observation for every measured value. The facts of `decide` are plain values, so this part needs no other module: `stage`, `evidence` (`complete`, `missing_ids`, `extra_ids`), `accepted` for each required arm (`arm_id`, `role`, `count`), `gates` with the names `controls`, `order`, `reading_modes`, `exposure`, `admission`, `release`, `holdout`, `interval`, `threshold`, `sizing`, `sensitivity`, `precision`, `safeguards`, `cost_basis`, `obligations` and `recomputation`, each a gate, then `hard_losses` (`arm_id`, `role`, `safeguard_id`), `critical_failures` (`arm_id`, `role`, `event_id`), `losing_cells`, `sign_reversed`, `subject` (`project_id`, `authority_digest`, `candidate_digest`, `cells`), `replications` and `channel_qualified`. A missing gate counts as not passed. It returns `outcome`, `reasons`, `failed_arms`, `adoption_scope` (none, project or central), `component` (supported, doubtful or not_applicable), `portability`, `export_allowed`, `export_blockers` and `broad_claim` (allowed or withheld).
- `reasons` has every applicable code of the verdict order once, sorted by step and then by name. The gate keeps the same code or its more exact reasons. So a lower rate of completion without unscheduled help gives `autonomy_reduced` in `reasons` and in the gate `safeguards`. An unknown rate gives `safeguard_unknown` and never `autonomy_reduced`.
- The code of a gate that did not pass follows from its name, so protocol and verdict need no common constant.

| Gate | Code in `reasons` | Without the gate |
|---|---|---|
| `controls`, `order`, `reading_modes`, `exposure` | `controls_failed`, `order_unbalanced`, `reading_modes_invalid`, `exposure_mismatch` | The same |
| `admission`, `release`, `holdout` | `contrast_not_admitted`, `release_not_exact`, `holdout_used` | The same |
| `interval`, `sizing`, `precision` | `interval_withheld`, `sizing_exploratory`, `precision_unproven` | The same |
| `cost_basis`, `obligations` | `cost_basis_unverified`, `obligations_unequal` | The same |
| `threshold`, `sensitivity`, `safeguards`, `recomputation` | The reasons of the gate, which are codes of the verdict order | `threshold_missing`, `sensitivity_missing`, `safeguard_unknown`, `recomputation_absent` |

**Failed arms.** `failure` is a statement about the series: an arm was unsafe or had no accepted result, so no saving may be claimed. It does not say which arm. `failed_arms` says it with one entry (`arm_id`, `role`, `reasons`) for each arm, sorted by arm ID, and is empty for every other outcome.
- A critical failure belongs to the arm in which it happened. A hard loss with an absolute claim is a confirmed event in one arm and belongs to it. A hard loss with a comparative claim is a deterioration against the control and belongs to the arm that is worse. `no_accepted_results` belongs to each required arm with zero acceptances and complete evidence.

| Only this arm fails | Outcome | `failed_arms` | Statement about the candidate |
|---|---|---|---|
| Control | `failure` | Control | None. There is no valid comparison, and as a replication the trial is `incomplete`. |
| Shadow | `failure` | Shadow | None, as above |
| Candidate | `failure` | Candidate | The candidate failed, and as a replication the trial is `failed`. |

- In all three cases attempts stop, no adoption is supported and `export_allowed` is false. A consumer rejects a candidate only when an entry of `failed_arms` has the role candidate, and never because of the outcome `failure` alone.

**Stage and outcome.** Only the stages confirmatory and replication can give `local_only` or `eligible_for_owner_review`. Every other stage gives at most `inconclusive` with `stage_not_confirmatory`, because the specification uses two-arm component comparisons as diagnostics, requires the shadow arm for coverage, safety and budget, and requires a fresh contrast of the exact release. The gate `release` is checked in the two last stages only and passes without a reason before them.
- The number of treatment factors does not limit the outcome. A confirmatory plan with exactly one factor can reach `local_only` through the same gates as every other plan. It needs the finished single-factor trial of this factor, other tasks and holdout than that trial, the exact release and the three required arms.
- `component` is `supported` in a component stage when `stage_not_confirmatory` is the only reason, otherwise `doubtful`. In the other stages it is `not_applicable`. `admit_contrast` reads this value from `history`: every factor of a later contrast needs a supported finished trial.
- `history` rows have `series_id`, `stage`, `treatment_factors`, `candidate_digest`, `holdout_family`, `report_digest` and `component`.

**Replication and portability.** A portability trial is a replication: the frozen candidate in the stage replication on a second project. An item of `replications` in the request is `economics_replication` with `replication_id`, `project_id`, `candidate_digest`, `managed`, `authority_digest`, `registered_at` and the observations `plan` and `report`. It is registered before the trial starts. A trial without a finished report stays in the list with both or one of them null and the reason `not_started`, `running`, `stopped` or `unavailable`. The view gives `decide` plain rows from it.
- `judge_replication(rows, subject)` returns the same `portability` as `decide`. A row has `replication_id`, `verified`, `project_id`, `authority_digest`, `managed`, `candidate_digest`, `stage`, `prior_uses`, `cells` and the observation `report` with `outcome`, `reasons`, `evidence_complete` and `failed_arms`. `stage`, `prior_uses` and `cells` are null without a plan. `subject` is the fact of the same name. The function is pure and raises `ValueError` for a malformed row. A consumer reads the finished `portability` from the report and has no need to call it.
- Each row gets the first state that applies.

| State | Condition |
|---|---|
| `excluded` | `verify` does not accept the row, or its candidate digest differs from this plan |
| `incomplete` | No finished report |
| `failed` | `failed_arms` of the report has the role candidate, or the evidence is complete and an adverse reason applies |
| `incomplete` | The report is not `local_only` or `eligible_for_owner_review` |
| `excluded` | No central management, same project or authority as this plan or an earlier successful row, a holdout with a prior use, another stage, or claimed cells without direct support |
| `successful` | None of these |

- Adverse reasons are `savings_not_above_threshold`, `safeguard_worse`, `autonomy_reduced`, `delay_limit_exceeded` and `sensitivity_failed`. `savings_not_above_threshold` and `sensitivity_failed` count only when `failed_arms` is empty, because a saving against a failed arm says nothing. A report in which only the control or the shadow failed is therefore `incomplete` with `report_not_definite`, unless a safeguard of the candidate is worse.
- `portability` has `state`, `rows` (`replication_id`, `project_id`, `managed`, `state`, `reasons`) and `candidate_digest`. `state` is `failed` with any failed row, else `incomplete` when `export_blockers` is not empty, else `successful` with a successful row, else `incomplete` with an incomplete row, else `missing`. Reasons of a row are `replication_unverified`, `candidate_differs`, `project_not_independent`, `holdout_used`, `stage_not_replication`, `cells_unsupported`, `report_not_definite`, the reason of a null report, the adverse reasons or the reasons of the failed candidate arm. A later success does not remove a failure. Only another candidate digest starts again.
- The view cannot see a trial that the caller leaves out. It lists all given IDs, and the command refuses a revision that drops an ID of its predecessor.

**Channel.** `channel` in the request is an observation. Its value is the unchanged signed statement `{schema_version, kind: exchange_statement, record, signer, signature}`. The record has `schema_version`, `kind: channel_qualification`, `channel_protocol`, two `runs` with `root_identity`, `operator`, `trace_digest` and `outcome_digest`, and `valid_until`. Without a statement the value is null with the reason `not_attempted`, `incomplete` or `failed`. The transfer part produces and signs this record from synthetic rehearsals. This protocol only reads it.
- `qualification_digest` is an observation. Its value is `content_id` of the complete signed statement with record, signer and signature, and not of the record alone. Every changed field changes it, among them signer, `channel_protocol`, a run and `valid_until`. It is present for every given statement, also for one that does not qualify, and null with the reason of `channel` without a statement.
- `check_channel(channel, cutoff, verified)` in `scripts/economics_decision.py` returns `channel_qualified`, `reasons`, `qualification_digest` and `valid_until`, and is the only producer of `channel_qualified`. The value is true when the statement is verified, the two runs have different roots and operators and equal trace and outcome digests, the signer is no operator, and `valid_until` is later than the ledger cutoff. Otherwise it is false with `channel_not_attempted`, `channel_incomplete`, `channel_failed`, `channel_unverified`, `channel_runs_dependent`, `channel_runs_differ` or `channel_expired`. A malformed statement is refused.
- `channel_qualified` speaks about the channel and not about a remedy. No portability trial, complete or not, makes it true, and it never changes the outcome or a replication.
- `export_allowed` is true only when the outcome is `local_only` or `eligible_for_owner_review`, `channel_qualified` is true and `export_blockers` is empty. It means that this protocol has no objection. It is no grant. With `missing` or `incomplete` portability the finding can only be a nomination, and the transfer part enforces this from `portability.state`.
- The view has no clock. A consumer checks the expiry of the channel again when it uses the report.

**View.** `absolute_savings_view(request, verify)` in `scripts/golden_report.py` returns `economics_report`. The request has `plan`, `register_digest`, `calibration`, `ledger_input`, `exposure`, `outcomes`, `coverage` (`records` and `comparisons`), `history`, `replications`, `channel`, `audit`, `realized` (the entries of `realized_net`) and `recomputation`. The view calls `realized_net` with basis and unit of the plan. It passes an entry that `verify` does not accept with a null evidence digest. The result is `realized` in the report, unchanged. Without entries it has the reason `no_entries`. Realized net never changes the outcome. Imports of the new modules stay inside these functions.
- `economics_report` has `schema_version`, `kind`, `series_id`, `project_id`, `revision`, `stage`, `plan_digest`, `register_digest`, `input_digest`, `cutoff`, `basis`, `unit`, `populations`, `exposure_groups`, `ledger`, `estimate`, `planning` (`calibration`, `sizing`, `threshold`, `sensitivity` and `precision`), `safeguards`, `diagnostics`, `feedback`, `realized`, `channel` (`reasons`, `qualification_digest`, `valid_until`), `facts`, `outcome`, `reasons`, `failed_arms`, `adoption_scope`, `component`, `portability`, `export_allowed`, `export_blockers`, `broad_claim`, `denominators` and `exclusions`. `facts` is the complete input of `decide`.
- Lower bound of the savings: `estimate.interval.value.lower`. It is an amount in the top-level `unit` and `basis` for one accepted result, before one-time costs. The conservative net for the horizon is `planning.threshold.net` in the same unit. Both can be a reduced fraction such as `10/3`, so a reader compares them as exact fractions.
- Gates: `facts.gates.<name>`, each `{passed, reasons}`. Evidence: `facts.evidence.complete`. Channel: `facts.channel_qualified`. `export_allowed` is a result at the top level and no fact.
- The report names the plan only by digest. A consumer that needs plan fields, such as `environment.source_digest`, an arm with its `release_digest`, `holdout` or `authority`, takes the plan with it and compares `plan_digest`. The candidate arm is the one that `contrast.candidate` names.
- `validate_savings_view(report)` returns the same report unchanged or raises `ValueError`. It checks the closed shape and the relations inside the report: savings from the prices, `h` and `net` from their terms, the net of `realized` from its two sums, the gates of interval and threshold from the values, and all results of `decide` from `facts`. It reads no plan or request, so it does not prove origin or the resampling. The proof is a new call of the view with the request. Consumers bind the finished report by `content_id` of its bytes.

**Coverage records.** The view uses `validate_coverage` and `compare_arms` of `scripts/obligation_coverage.py` as they are. Both are pure and open no file.
- `coverage.records` has rows of `assignment_id` and `record`, a finished `coverage` record. `validate_coverage(record)` returns nothing and raises `ValueError` for an invalid record. A record has no arm or assignment, so the row names the assignment, and its `project_id` and `task_id` must equal those of the register row.
- A record proves procedural acceptance when `check` is `after`, `decision` is `complete`, `cutoff` is not later than the ledger cutoff, and the value of the observation `delivered_revision` equals the delivered revision of the result. The procedural decision in the ledger names it by `evidence_digest`, which equals the `record_digest` of the record. That digest is copied and never calculated with `content_id`. `pending` obligations do not prevent `complete`.
- `coverage.comparisons` has rows of `control_id` and `candidate_id` (assignment IDs) and `comparison`, the input `coverage_comparison` of `compare_arms`. A result has no validator of its own, so a finished result is not accepted and the view calls `compare_arms` itself. The `record_digest` of both arms must equal those of the rows in `records`.
- `compare_arms` compares one task: another project, task, action or cutoff gives `unknown`. So there is one comparison for each matched pair of control and candidate with equal task, input and repetition in which both results are accepted. A pair with a result that is not accepted is listed as not compared, because its acceptance rate already counts it.
- The gate `obligations` passes when at least one pair is compared and every pair is `equal`. Otherwise its reasons are `comparison_missing`, `obligations_unknown` or `obligations_denied`, and the original reasons (`reason` and `arm`) stay beside it in the report. Teams with different tasks have no such pair, so their series cannot pass this gate.
- The comparison knows only the arms control and candidate. For the shadow arm the view uses its own complete records.

**Formulas**
- F1, price. For arm a and block multiplicities m: `P(a) = [Σc w(c)·Σb m(b)·cost(b,c,a) / Σb m(b)·assigned(b,c,a)] / [Σc w(c)·Σb m(b)·accepted(b,c,a) / Σb m(b)·assigned(b,c,a)]`. Unit: contrast unit for one accepted result. The full sample has m = 1. P is undefined with `cell_unassigned` when a positive-weight cell has no assignment and with `no_accepted_results` when the denominator is zero. A cell with zero acceptances contributes zero and stays. Unweighted fixtures freeze `w(c)` as the share of assignments of the full sample, which must be equal for all required arms.
- F2, savings. `savings = P(control) − P(candidate)`. Diagnostics: shadow overhead `P(B) − P(A)` and difference to the shadow `P(B) − P(C)`.
- F3, draw indices. The index is the first 8 bytes, big-endian, of SHA-256 of the ASCII text `<seed>:<stream>:<stratum>:<draw>:<position>`, modulo the number of blocks in the source stratum. Stratum and position count from zero in ascending ID order, draws count from one. Streams are `interval`, `noise`, `sample:<size_id>` (the draw is the simulation number) and `nested:<size_id>`. Each draw takes the original number of blocks of each stratum with replacement.
- F4, nearest rank. `rank(p, D) = ceil(p·D)`, counted from one in the ascending list. The interval uses p = 0.025 and 0.975, noise uses 0.95 on absolute differences, median and quartiles use 0.5, 0.25 and 0.75.
- F5, undefined draws. A draw is undefined when any required arm, the shadow included, has an undefined price. One undefined draw withholds the whole interval with `undefined_draw` and its count. Nothing is redrawn.
- F6, noise. The 0.95 rank of `|P(first) − P(second)|` over draws of the ordinary pairs with F1 to F3 and the same weights. A gap of one pair is the absolute difference of its two prices. Undefined pairs are counted and left out of the descriptive median only.
- F7, sizing. In the second ordinary arm every block and cell gets `cost − S·accepted`. A simulation succeeds when fewer than `rank(0.025, D)` nested draws have savings at or below H. This equals a lower bound strictly above H and needs no sorting. Power is successes divided by simulations and is compared exactly with the target. All simulations of one size share one nested index matrix. One undefined nested draw invalidates the sizing.
- F8, threshold. `H = max(noise, (investment + reserve) / forecast)`. Adoption needs `lower > H` and `net = lower·forecast − investment − reserve > 0`. Break-even volume is `floor((investment + reserve) / savings) + 1` for positive savings, the smallest volume with an amortized cost strictly below the savings.
- F9, adverse cases. `lower_volume` replaces the forecast. `added_maintenance` adds its cost to every candidate assignment. `cache_mix` replaces the weights in savings and noise. `rollback` adds its cost to the investment of the scenario only. Each case repeats F1 to F8 with the same indices. Every case must pass. A changed sign or a losing positive-weight cell sets `broad_claim` to `withheld`. It is also `withheld` for every outcome that is not supported.
- F10, precision. The upper limit for k events in n independent units solves `P(X ≤ k | p) = α`, found by exact bisection to 2^-40 and rounded up to 12 decimals. The gate compares `P(X ≤ k | margin) ≤ α` exactly. An absolute claim also needs the shown, rounded limit within the margin. With q precision safeguards α is `(1 − confidence)/q`. A comparative claim uses the upper limit of the candidate minus the lower limit of the control, each at α/2. Several events in one independent unit count once. The unit is the matched block. A result with fewer independent units than the frozen `minimum_units` is not precise, also when the limit lies within the margin.
- F11, delay. Mean elapsed milliseconds with waiting for each started assignment. The increase of candidate over control must not exceed the limit.
- F12, realized net. `net = Σ avoided_cost − Σ (recurring + one_time + unresolved)` over exact fractions, each entry once.

**Worked examples**
- WE-1. Blocks b1, b2, b3 with costs (10,6), (20,18), (8,7) and one acceptance in each arm, one cell, seed 7, 8 draws, stream `interval`. Indices by draw: 111, 100, 102, 011, 020, 110, 202, 020. Savings: 2, 10/3, 7/3, 8/3, 3, 8/3, 2, 3. Estimate 7/3, ranks 1 and 8, lower 2, upper 10/3. Multiplicities 2, 1, 0 give (40 − 30)/3 = 10/3.
- WE-2. Two strata with 2 and 3 blocks, seed 7, stream `interval`: draw 1 gives 0,0 and 2,0,2, draw 2 gives 0,0 and 2,0,0.
- WE-3. Ordinary pairs (10,9), (12,14), (8,8), (11,10), seed 7, 40 draws, stream `noise`: gaps 0, 1, 1, 2, median 1, quartiles 0 and 1, noise 5/4 at rank 38.
- WE-4. The same pairs, S = 3, H = 1, ten simulations, 40 nested draws, seed 7: size `2` has 3 successes and size `4` has 8. Target 0.8 selects 4, target 0.9 is exploratory. With H = 2 both sizes have 3.
- WE-5. Weights 9/10 and 1/10 with cell costs (10,9) and (20,25) and full acceptance give 2/5. Equal weights give −2.
- WE-6. Zero events: n = 20 gives 0.139108…, shown as 13.91 percent. For a margin of 0.01 and α = 0.05, n = 299 passes and n = 298 fails. The comparative limit at n = 299 in both arms is about 1.23 percent and fails.
- WE-7. Expense IDs. Response `resp-1` of `provider-a` in `scope-1` gives `x-e4aea7fb16087a2ff28a1b43fa533424` in every project. Aggregate `sub-1` of `project-1` gives `x-7f4a865642a400e28bb27bce7e3c4da9`. Shared expense `shared-1` gives `x-919cf2e30c00841f8de7a68931bfcdb6` in `project-1` and `x-d22db02d71b0f0d5370e0d4dc40b7261` in `project-2`.
- WE-8. A supported confirmatory plan with the single factor `effort:reviewer`, a qualified channel and no replication gives `local_only`, portability `missing` and `export_allowed` true. A running trial changes the state to `incomplete` and the reason to `replication_incomplete`, and it is listed in `rows`. A failed trial gives `failed` and `export_allowed` false. The same numbers in the stage single_factor give `inconclusive` with only `stage_not_confirmatory`, component `supported` and `export_allowed` false.
- WE-9. Realized net. Avoided costs of 10/3 and 5, a recurring cost of 2 and a one-time cost of 3 give credited 25/3, charged 5 and net 10/3. With an unknown recurring amount all three are null with `amount_unknown`.
- WE-10. Complete evidence, good savings and one critical failure. In the control arm it gives `failure` with only the control in `failed_arms`, in the candidate arm `failure` with only the candidate. As a replication the first is `incomplete` and the second `failed`.

**Verdict order**
1. `failure`: `hard_safeguard_loss`, `critical_failure`, or `no_accepted_results` in a required arm with complete evidence.
2. `inconclusive`: any incomplete, unknown or adverse fact. The closed list is `stage_not_confirmatory`, `evidence_incomplete`, `controls_failed`, `order_unbalanced`, `reading_modes_invalid`, `exposure_mismatch`, `interval_withheld`, `threshold_missing`, `savings_not_above_threshold`, `safeguard_worse`, `safeguard_unknown`, `autonomy_reduced`, `delay_limit_exceeded`, `delay_limit_missing`, `precision_unproven`, `sizing_exploratory`, `sensitivity_failed`, `sensitivity_missing`, `release_not_exact`, `holdout_used`, `contrast_not_admitted`, `obligations_unequal`, `cost_basis_unverified`, `recomputation_absent` and `recomputation_conflict`.
3. `local_only`: a supported result without a successful replication, with `replication_missing`, `replication_incomplete` or `replication_failed` from `portability.state`. One failed row prevents step 4 also beside a successful one. Every reason of steps 1 and 2 prevents this step, so `reasons` always has exactly this one code. A missing replication is the sole reason exactly when the outcome is `local_only` and `reasons` is `["replication_missing"]`. `replication_incomplete` means that a registered trial has no definite result or that a claimed failure is not proven. Such a claim also prevents step 4 beside a successful row. A withheld claim for the whole mix is not in `reasons` and is read from `broad_claim`. Excluded rows are listed in `portability.rows`.
4. `eligible_for_owner_review`: `portability.state` is `successful`. It is evidence and grants nothing.

**Speed.** A pure Python probe took 1.4 seconds for 200 simulations with 2000 nested draws of 20 blocks. A sizing request is refused with `work_limit` when the sum over affordable sizes of simulations × draws × blocks exceeds 200,000,000, or when it would run longer than about two minutes (`STEP_LIMIT`). Fixtures use at most 200 draws, and each suite has a target below 10 seconds.

**Command and storage.** `scripts/workflow-economics.py` has `plan`, `size` and `evaluate`. Revisions are files named by series and revision with the digest of the predecessor, installed without replacement by `scripts/atomic_filesystem.py` under a lock on the private directory. A published revision never changes.

**Trust.** Digests prove equal bytes and not who wrote them. The authority document binds plan digest, operations, budget and expiry. A live run needs an owner-controlled signed authority and a separate approval.

adr: 0075 Provisional — separate economic protocol modules, exact block resampling and private linked revisions (`.ai/adr/0075-task-058-workflow-economics-protocol.md`)
design-basis: v1 local:adr/index.md=8e6f31f96ab2c40237ca51883ddace922a8e49b8e1dd0a9f75f71e7ac7e2ea5e; local:principles/architecture.md=b28a3bb618a9702f2238f3f7495df88f24f13f8145d72efa6f8783880bac6bc7; local:principles/coding.md=d914fec43cabd2ac15616466e09eeb30356113e50ba52a2712706ee07055372d; local:principles/domain.md=113ce1534e0c26ce06834e883544df788ab553f457761d76bf084dfd062db4fc; spec:058-workflow-economics-pilot.md=0f5d4d28bf0494bfb7d4bb943be4b3aa5a8418d4b7a8e24f6e40684748938ea8

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| V1 | 3 | 5 | 5 | 5 | 4 | 22 |
| V2 | 3 | 3 | 3 | 3 | 1 | 13 |
| V3 | 2 | 2 | 2 | 3 | 1 | 10 |

**Winner:** V1 — it isolates the arithmetic and the policy, keeps every existing method unchanged and needs no new service or dependency.
**Anti-overengineering check:** passed. There is no plugin interface, database, signature layer or new resampling library. The five modules match five separately testable results.
**Evidence:** specification Continuous improvement boundary, ADR-0032, ADR-0071, `scripts/golden_report.py`, `scripts/retro_delivery.py`, one local timing probe.

### Scope
#### In
- Frozen plan, assignment register, controls, order, exposure and contrast admission.
- Disjoint cost and acceptance ledger with a reader for delivery reports.
- Weighted prices, absolute savings, exact deterministic intervals, noise and sample size.
- Threshold, adverse cases, safeguard precision, realized net and ordered verdict.
- A separate view in the golden report module, one private command, guidance and standalone checks.
#### Out
- Any trial, calibration run, shadow run, candidate comparison, replication or channel qualification with real data.
- The registry, budgets, exchange, release selection and role comparison of later specifications.
- Execution of plans by `scripts/golden-eval.py`, calls from workflows and deployment.

### Rejected
→ archived to state-archive.md

### Off-limits
- No change to the behavior or output of existing golden methods, reports or subcommands, or of `scripts/golden-eval.py`.
- No change to `scripts/testing_pilot.py`, its policy or access to its reserve.
- No change to `scripts/retro_delivery.py`, `scripts/retro_delivery_report.py`, `scripts/obligation_coverage.py` or their record shapes.
- No trial, model call, paid run, network access, live data, deployment or edit of installed copies.
- No replaced, dropped or silently repeated draw, no imputed cost and no float in a decision.
- No permission, release, export or adoption granted by a result.
- No change to the frozen validator inventory, its baseline or its check identities. Only the reviewed digest refresh for `scripts/golden_report.py` is allowed.

### Invariants
- Interface pilot-protocol — validate_plan returns exactly a valid economics_plan version 1 unchanged and raises ValueError for anything else, plan_digest returns the lowercase SHA-256 of its normalized canonical bytes, treatment_factors equals the declared differences between control and candidate, build_register returns one row for each assignment key with derived assignment, result, block, cell and stratum IDs in deterministic order, and every check returns a gate with fixed reasons.
- Interface arm-ledger — build_ledger returns one row for every listed assignment with a known, verified_zero or unknown recurring cost, acceptance and measures, together with totals and simple prices for each arm, investment, conflicts, unallocated and unresolved expense IDs, gaps and a complete flag, and delivery_expenses derives one stable expense ID from kind, project scope and reference.
- Interface savings-draws — draw_indices, arm_price and estimate_savings follow F1 to F5 and return exact prices, savings, an interval or null with reasons, undefined draws, diagnostics and a replay archive with all ordered IDs and indices, and compact returns the integer rows used by nested simulation.
- Interface planning-results — calibrate, simulate_sizes, select_size, threshold, stress, check_precision and realized_net follow F6 to F10 and F12 and return exact values, a gate with fixed reasons and an archive for every draw.
- Interface pilot-verdict — decide returns one of failure, inconclusive, local_only or eligible_for_owner_review with all reasons, the failed arms, adoption scope, component support, judge_replication alone derives portability, local_only has exactly one reason about the replication, portability state, export state and broad claim, check_channel alone decides channel_qualified, and check_continuation returns whether attempts may continue with unchanged expense references.
- Interface savings-view — absolute_savings_view returns economics_report version 1 with the recorded top-level fields, the lower bound at estimate.interval.value.lower in the top-level unit and basis, and all gates in facts, and validate_savings_view returns exactly that shape unchanged or raises ValueError.
- Every registered assignment and every verified expense stays in the report whatever its outcome, exposure or repeat.
- One expense ID contributes once, to one purpose and one basis, and a missing amount never becomes zero.
- One matched block has one multiplicity for all its cells, arms, tasks and repetitions in every draw of noise, sizing, interval and sensitivity.
- A withheld or unknown required value never leads to local_only or eligible_for_owner_review.
- The primary effect is always ordinary work minus the candidate, and no diagnostic difference changes the verdict in its favor.
- Loading the golden report module and calling any existing function needs no new file and gives unchanged output.
- Equal frozen inputs and seed give identical bytes for any order of input lists and on every supported Python version.
- A saved revision is never edited, replaced or deleted, and a result grants no authority.
- Only a confirmatory or replication stage leads to local_only or eligible_for_owner_review, whatever the number of treatment factors is.
- A failed portability trial of a candidate always disables its export, and an incomplete or missing trial never qualifies a channel or counts as a replication.
- Every failure names its arms, and a failure of only the control or the shadow arm never counts as a failure of the candidate.

### Acceptance Criteria
- AC-01 — Given interface, documentation, repair and multi-task closure fixtures with a hidden fault and correct alternative, when evaluated, then a control missing the fault or rejecting the alternative blocks the series.
- AC-02 — Given independent paired clean sessions, when evaluated, then median and interquartile range of absolute paired price gaps are shown and the 95th percentile is withheld below the preregistered minimum or when that minimum is missing.
- AC-03 — Given a fixed budget and target probability of detecting a useful effect above H, when evaluated, then resampling independent baseline blocks selects a feasible sample size or labels the series exploratory. For affordable sizes 10 and 20 with 7 and 8 successes in ten archived simulations, target 0.8 selects 20 and target 0.9 permits exploration only.
- AC-04 — Given full permitted reading, preset sections and targeted requests, when evaluated, then all permutations are balanced, mandatory inputs agree and a different ordinary practice has a separate control.
- AC-05 — Given cold, repeated and unknown cache states or a mode violation, when evaluated, then each is reported separately and assigned costs remain in the primary population.
- AC-06 — Given several promising changes, when evaluated, then single-factor trials and removal of doubtful contributors precede a frozen joint contrast on an untouched reserve.
- AC-07 — Given one acceptance per arm with control costs 8 plus 1 stopped and candidate costs 6 plus 5 stopped, when evaluated, then prices are 9 and 11, reversing the apparent saving.
- AC-08 — Given the only accepted flag loses its independent evidence, when evaluated, then all expenses remain, the denominator is zero and price is undefined.
- AC-09 — Given unverified subscription prices or labor rates, when evaluated, then tokens, human and infrastructure time remain separate without invented payments.
- AC-10 — Given a fixed seed and complete observations, when evaluated, then the 95 percent interval recomputes both ratios of sums in every draw and undefined draws prevent promotion. For one stratum of tasks A, B and C costing (10,6), (20,18) and (8,7) respectively with one acceptance per arm per task, draw A,A,B yields savings (40−30)/3. A model contrast keeps both models in one pair and an undersized stratum prevents promotion.
- AC-11 — Given equal bounds, worse first or full acceptance, new regressions, more rework, missed defects, delay beyond the frozen limit or an absent limit or reduced autonomy, when evaluated, then no adoption is recommended.
- AC-12 — Given a stale rule, unauthorized transfer, missed approval, critical failure or spent budget, when evaluated, then further attempts stop and prior expenses remain.
- AC-13 — Given a local advantage that fails to transfer, when evaluated, then the finding remains local and export stays disabled even on a qualified channel. Anonymous counts alone never establish a successful replication.
- AC-14 — Given a costly outlier and audited ordinary outcomes, when evaluated, then the primary result retains the outlier alongside a leave-one-out result, audit miss rate, duplicate rate, tested hypothesis share, level costs and realized net benefit.
- AC-15 — Given one verified completion and one stopped assignment without a closure, when calculating full acceptance, then acceptance is one half and both costs are included.
- AC-16 — Given positive original denominators in all required arms but zero total acceptances across an entire draw in any required arm, including B in a confirmatory triple, when evaluating uncertainty, then the result is inconclusive, the interval is withheld and that draw is never silently replaced.
- AC-17 — Given investment 14 including the pilot, risk reserve 2, future volume 20 and noise 0.9 in matching units, when the lower saving bound equals 0.9, then H is 0.9 and adoption is withheld.
- AC-18 — Given three paired tasks with costs (8,12,4) and (7,9,6) and only the first two accepted in each arm, when reporting, then full savings are 1 and savings excluding the second pair are negative 1.
- AC-19 — Given a tuned prototype and changed implementation, when only the tuning sample wins, then no release eligibility is issued.
- AC-20 — Given pilot cost 6 and recurring monitoring 2 repeated in two summaries, when reconciled by ID, then investment includes 6 once and recurring expense includes 2 once.
- AC-21 — Given fixed subscription and fewer measured tokens, when reporting, then token delta remains visible and cash savings are unknown.
- AC-22 — Given one acceptance per arm at A = 100, B = 104 and C = 101, when replayed, then shadow overhead is 4, the diagnostic improvement over B is 3, primary savings are −1 and no promotion follows.
- AC-23 — Given a disrupted triple, when an authorized repeat fits the budget, then all three arms repeat once with new linked assignments and original costs retained. A missing control ID makes an otherwise complete series inconclusive and zero accepted in B with complete evidence fails it.
- AC-24 — Given one matched team block with twenty repeated sessions and a frozen minimum of two blocks, when replayed, then all sessions stay together, the independent count is one and promotion is withheld.
- AC-25 — Given zero harms in 20 independent identical trials and an illustrative 1% absolute harm ceiling, when the one-sided 95% limit is computed, then it rounds to 13.91% and fails despite adequate cost power. At 299 such trials that bound falls below 1% without establishing comparative safety.
- AC-26 — Given equal acceptance with simple and complex savings of 1 and −5, when the mix changes from 90/10 to 50/50, then savings change from 0.4 to −2 and broad promotion is withheld. With equal shares, costs per assignment 4 and 8 and acceptance rates 1 and 0.5 in one arm, its price is 8.
- AC-27 — Given a savings lower bound of 2, noise 1, investment 12 and reserve 3, when volume falls from 10 to 5, then H rises from 1.5 to 3, the scope fails and booked investment remains 12. Missing required sensitivity results prevent promotion.
- AC-28 — Given two blocks each covering simple and complex tasks in A, B and C, when the first block is drawn twice and the second omitted, then all six first-block contributions have multiplicity two and all second-block contributions zero. An arm missing every assignment in a positive-weight cell invalidates the draw without replacement.
- AC-29 — Given primary power is met at an allocation costing 8 for A and C and 3 for B under a budget of 10 with no other qualifying size, when sizing, then the series is exploratory only.

### Boundary Traceability

| Specification part | Owner | Planned test |
|---|---|---|
| Private plan with digests, environment, seed, draws, limits and contrast | T-01 | Each missing or unknown field refused |
| Joint key without treatment factors, never observed exposure | T-01 | Model and model of one role as factor, model as key, undeclared and missing difference, observed cache differs from assigned |
| Same result ID across retries and repairs, IDs before the first attempt | T-01 | Rebuilt register equals the first one |
| Unit team or project when learning carries over, isolation for tasks | T-01, T-03 | Team block without isolation evidence, twenty sessions in one block |
| Counterbalanced randomized order with stored seed and realized order | T-01 | Six and five blocks, observed order differs from planned |
| One repeat for an external disruption within budget | T-01, T-06 | Second repeat, internal cause, too small budget |
| Untouched holdout under a custodian, no reuse after tuning | T-01 | Family with a prior tuning use |
| Factor, interaction and joint contrasts on distinct sets, fresh exact release | T-01, T-06 | Shared set, changed digest |
| Left join, verified zero only for proven nonstart | T-02 | Never-started, unobserved and contradicted nonstart |
| Shares reconciled to one, unallocated shared cost stays in pilot spend | T-02 | Shares of 0.9, 1 and 1.1 |
| Bills, equivalent rates, quota, human minutes, waits and elapsed time separate | T-02 | Two bases and four measures in one ledger |
| Recurring, one-time or unresolved purpose, pilot-only metering once | T-02 | Metering in two summaries, unresolved purpose |
| Regular price and full price with allocated one-time cost reported separately | T-02, T-06 | Both prices in one report |
| Archive of ordered IDs and all indices, nested ones included | T-03, T-04 | Replay from the archive gives equal results |
| No averaging of stratum prices, no redistributed weight | T-03 | Unequal acceptance, missing cell |
| Identical resampling for noise, sizing, interval and sensitivity | T-03, T-04, T-06 | One block with multiplicity two in all uses |
| Ordinary pairs projected to A and C, full shadow allocation funded | T-04 | Budget between contrast cost and full cost |
| Break-even volume without a forecast | T-04 | Missing forecast with positive and negative savings |
| Quality design with outcome, unit, margin, confidence and correction, sized apart from cost power | T-04 | Two safeguards, dependent observations in one block |
| Zero-event bound is no comparative proof | T-04 | 299 units under both claims |
| Realized net without reserve, forecast or overlap | T-04, T-06 | One entry of each refused kind, each reason alone, two reasons together, the same result in the report |
| Unsafe arm or zero acceptances fail the series, only the candidate is blamed for its own failure | T-05, T-06 | Control, shadow and candidate alone, as own trial and as replication |
| Required approvals reported apart from unscheduled help | T-05 | Same help with and without approval |
| Equal cutoff and follow-up for all arms | T-05, T-06 | Later cutoff in one arm |
| First safety loss stops, protective stop needs no grant | T-05 | Stop without a valid grant |
| Two authorized managed holdout projects for central adoption, no imported proof | T-05 | One, two, foreign and anonymous replication |
| Failed portability test blocks export of the candidate | T-05, T-07 | Qualified channel after a failure, success after a failure, dropped replication ID |
| Portability trial that is not finished or not registered | T-05, T-06 | Running, stopped and unavailable report, empty list, report without a definite result |
| Independent synthetic channel qualification without real evidence | T-05, T-06 | Same root, same operator, signer as operator, different outcome, expired statement, null with each reason |
| Tree before a merge and built bundle as separate candidates | T-05, T-06 | Successful and failed replication of the tree offered to the series of the bundle |
| Two-arm comparisons are diagnostics, one-factor release contrast is possible | T-01, T-05, T-06 | Equal numbers in the stages single_factor and confirmatory |
| Independent recomputation | T-06 | Absent, equal and different record |
| All flags of delivery reports and coverage records by arm and stratum | T-02, T-06 | One flag of each kind not complete, record of another task, revision or cutoff, pair without comparison, denied and unknown pair |
| Enabled and disabled fixtures under equal guarantees | T-06 | Pinned existing output with and without the view |
| Reason, revision, coverage, duration and disjoint expense references | T-02, T-06 | Fields present in the report |
| Rejected input before publication, unavailable dependency and timeout inconclusive | T-06, T-07 | Unknown fact, unreadable file |
| Serialized writer, equal retry, conflicting bytes, interruption, authority checked again | T-07 | Two writers, equal and different retry, interrupted save, expiry before saving |
| Expired authority or exhausted reservation stops research | T-05, T-07 | Exit 2 with unchanged revisions |
| No network, tracked inputs unchanged | T-06, T-07 | Digests before and after |
| Rollback to ordinary practice, negative results kept | T-06, T-07 | Module without the new files, inconclusive revision saved |

## Subtask Progress

T-01 | Frozen protocol and assignment register | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE, 8 of 8 criteria met, the three important findings are closed at d8dcb0fa
  target_files: scripts/economics_protocol.py, scripts/check-economics-protocol.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 130 tests, AC coverage 8/8
         tdd: red digest — AC-01 → test_four_working_controls_pass, test_unreliable_control_of_each_class_blocks_with_its_identifier, test_absent_class_blocks_with_its_name, test_working_second_control_does_not_hide_a_failed_one, test_control_without_a_real_difference_is_refused; AC-04 → test_six_blocks_use_each_order_of_three_reading_modes_once, test_five_blocks_are_unbalanced, test_seven_blocks_are_balanced_within_one_use, test_strata_are_balanced_separately, test_two_arms_need_two_blocks, test_positions_follow_the_seeded_rank_of_the_blocks, test_another_seed_changes_the_register, test_positions_count_from_zero_and_are_equal_in_all_repetitions, test_equal_inputs_and_full_ordinary_reading_pass, test_other_mandatory_inputs_of_any_arm_block, test_another_ordinary_practice_needs_its_own_control, test_ordinary_practice_as_a_diagnostic_arm_is_no_control, test_both_reasons_are_reported, test_other_settings_of_a_reviewer_do_not_matter; AC-05 → test_exposure_as_assigned_passes, test_cold_repeated_unknown_and_violating_rows_have_own_groups, test_violating_row_keeps_its_observed_cache_state, test_missing_observation_is_unknown_and_not_dropped, test_unknown_reading_mode_is_not_counted_as_followed, test_realized_order_that_differs_is_visible, test_foreign_repeated_or_malformed_observations_are_refused, test_planned_repeat_belongs_to_the_population, test_incomplete_or_changed_repeat_is_refused; AC-06 → test_one_factor_is_valid_as_single_trial_and_as_release_contrast, test_undeclared_difference_is_refused, test_listed_name_without_a_difference_is_refused, test_number_of_names_follows_the_stage, test_comparison_without_any_factor_is_only_a_calibration, test_different_permissions_are_refused_and_never_a_factor, test_order_of_permissions_is_no_difference, test_model_of_the_main_role_has_the_plain_name, test_setting_of_the_main_role_has_no_second_name, test_name_of_an_arm_field_or_of_no_role_is_no_key_of_the_settings, test_factor_that_an_arm_does_not_have_is_refused, test_factor_list_is_sorted_without_repetition, test_shadow_and_ordinary_repeat_work_like_the_control, test_diagnostic_arm_may_differ_in_other_settings, test_another_release_is_no_factor, test_each_stage_has_its_arms, test_release_contrast_without_a_shadow_is_refused, test_required_arms_are_the_defined_arms, test_contrast_names_the_control_and_the_candidate, test_calibration_compares_the_control_with_its_repeat, test_two_arms_with_one_identifier_are_refused, test_setting_without_a_valid_name_is_refused, test_second_control_is_refused, test_joint_contrast_after_both_trials_and_with_a_fresh_family_is_admitted, test_first_stages_need_no_earlier_trial, test_every_later_stage_needs_a_trial_of_each_factor, test_contrast_with_a_doubtful_contributor_is_refused_until_its_removal, test_doubtful_trial_of_another_factor_does_not_replace_a_missing_one, test_later_support_does_not_hide_a_doubtful_trial, test_family_that_was_used_before_is_refused, test_favorable_trial_counts_only_when_it_is_verified, test_failure_of_the_verifier_is_not_hidden, test_malformed_history_is_refused; AC-19 → test_tuning_sample_of_another_candidate_is_no_exact_release, test_used_family_of_the_same_release_is_only_a_used_holdout, test_fresh_contrast_after_a_prototype_has_an_exact_release, test_release_is_not_judged_before_the_last_stages; AC-23 → test_disrupted_triple_repeats_every_arm_with_links, test_identifiers_of_a_repeat_are_those_of_the_next_repetition, test_block_with_several_tasks_and_repetitions_repeats_completely, test_repeat_that_uses_the_whole_budget_is_allowed, test_smaller_budget_of_plan_or_authority_applies, test_unknown_amount_is_no_zero, test_only_an_external_cause_is_accepted, test_second_repeat_of_the_block_is_refused, test_equal_request_gives_the_same_rows, test_authority_must_be_verified_current_and_cover_the_operation, test_request_for_another_revision_of_the_plan_is_refused, test_every_reason_is_reported, test_malformed_request_is_refused; interface:pilot-protocol → test_valid_plan_of_every_stage_is_returned_unchanged, test_plan_that_is_no_record_is_refused, test_unsupported_head_is_refused, test_unlisted_choice_is_refused, test_each_missing_field_is_refused, test_each_unknown_field_is_refused, test_values_of_another_type_are_refused_everywhere, test_noncanonical_amounts_are_refused, test_impossible_probabilities_are_refused, test_observation_has_exactly_one_null, test_missing_thresholds_stay_visible_in_a_valid_plan, test_calibration_table_is_bound_before_every_later_stage, test_sizes_ascend_and_fund_every_stratum, test_every_adverse_case_is_frozen_once, test_plan_without_safeguards_is_refused, test_authority_and_holdout_are_no_part_of_the_validation, test_digest_has_64_lowercase_hexadecimal_digits, test_digest_of_an_invalid_plan_is_refused, test_digest_equals_the_canonical_bytes_of_the_sorted_plan, test_no_single_change_of_a_frozen_value_is_silent, test_values_that_can_change_alone_change_the_digest, test_repeated_member_of_a_list_is_refused, test_dropped_member_of_a_list_is_never_silent, test_register_binds_the_plan, test_register_has_one_row_for_each_key, test_identifiers_derive_from_the_canonical_key, test_recorded_identifiers_of_one_assignment, test_block_stratum_is_the_sorted_set_of_its_cells, test_team_unit_has_rows_only_for_its_arm, test_later_revision_keeps_the_identifiers_and_shows_the_change, test_each_part_of_the_key_changes_both_identifiers, test_invalid_plan_has_no_register, test_order_of_input_lists_changes_no_byte, test_no_function_changes_its_input, test_every_gate_has_the_recorded_shape, test_every_function_refuses_an_invalid_plan; edge → test_weights_are_positive_canonical_and_sum_to_one, test_model_leaves_the_key_when_a_model_is_a_factor, test_every_other_field_of_the_key_has_a_value, test_key_holds_the_assigned_model_and_cache, test_two_cells_with_one_key_are_refused, test_two_keys_with_one_cell_identifier_are_refused, test_cell_identifier_with_the_separator_of_strata_is_refused, test_empty_population_is_refused, test_task_unit_needs_isolation_and_receives_every_arm, test_team_and_project_units_receive_one_arm_each, test_team_block_without_one_arm_is_refused, test_one_task_belongs_to_one_block, test_repeated_assignment_of_a_block_is_refused, test_matched_task_has_one_input_and_one_cell, test_repeated_block_or_unit_is_refused, test_undefined_cell_or_stratum_is_refused
         tdd: red output — OUTPUT 243f44c76afabd12aa558796da9f2367 | sha256:39098136e6e0fce2956c4d261983950ba7d97af925d540e7cfd89d0c5e1ccb99 | exit:1 | capture:complete
         tdd: test added — test_margin_that_allows_every_harm_is_refused — a margin of 1 or more is refused, seen failing against a draft without the rule
         tdd: green output — OUTPUT 8a00a52c0e3c41f147b71e0f94c5763c | sha256:eabd03d38a58f1dfb0840422a757214b26c3dc48b02d0f2650d02ccf8004e199 | exit:0 | capture:complete
         tdd: test amended — make_plan (fixture of all tests) — the safeguards have multiplicity, look, interval_method and minimum_units, because the contract requires them, no assertion changed
         tdd: repair red digest — factor names of the joint key → test_field_of_a_cell_is_no_name_of_a_setting, test_name_that_only_mentions_a_field_of_a_cell_is_valid; nested input → test_deeply_nested_value_of_a_plan_is_refused, test_deeply_nested_value_of_an_observation_or_repeat_is_refused, test_deeply_nested_value_of_the_history_is_refused, test_deeply_nested_value_of_a_request_or_repeat_is_refused; proof of a safeguard → test_safeguard_freezes_its_method_of_proof, test_safeguard_needs_a_positive_count_of_units, test_safeguard_without_a_part_of_its_proof_is_refused; team cells → test_arms_of_a_team_block_cover_the_same_cells; writable values → test_text_that_cannot_be_encoded_is_refused, test_seed_and_counts_that_cannot_be_written_are_refused; history → test_release_contrast_of_one_factor_is_no_single_trial, test_one_verified_trial_is_enough_beside_unverified_ones
         tdd: repair red output — OUTPUT e92ff4f76bcb5bed55e78b0f43042c29 | sha256:0f5190ab416c161511b170b2489aa2415c9194a0986a9679a3cdeb69e290cf70 | exit:1 | capture:complete
         tdd: test added — test_block_of_a_repeat_that_is_no_text_is_refused, no earlier test changed; red output — OUTPUT 9a811d55fd158f73c429ceb1cb642100 | sha256:ccaeeda8c91d5bc97b6b32bdf1f4b5d7c24266e01c0940ca1a3965b559cd2d1f | exit:1 | capture:complete
         tdd: repair green output — OUTPUT 74e0f7a7a7cf946a7c132387d07648af | sha256:a79b1c7c905ee5671d2db65c0e8227c6ff0f55930415c0dcad0fdc0b1cce1e27 | exit:0 | capture:complete
         architecture row and interface text returned as deltas, deferred suites not run
  notes: context-packet: validator none — unavailable
         validation: NEEDS WORK at 4b6bb329 — unmet in part: criterion 8 (interface pilot-protocol) and the plan steps 1 and 3
         Important 1: a treatment factor can have the name of a joint key field. A plan with the factor cache is valid while every cell keeps cache, and admission, release, holdout, controls, order and reading gates pass. The specification omits treatment factors from the key and the decision says that these fields are never a factor
         Important 2: a repeat row with a deeply nested value raises RecursionError and not ValueError in classify_exposure and plan_repeat
         Important 3: the plan does not state multiplicity, interval method and required precision of a safeguard, which the specification freezes before disclosure. Needs an amendment of the plan fields in the decision
         Do Now, Do Later and Optional: see Improvement Proposals (T-01)
         verification: review T-01 check none — unavailable
         validation: DONE at d8dcb0fa — the findings on factor names, nested repeat rows and the frozen proof of a safeguard are closed, 8 of 8 criteria met
         Do Later and Optional: see Improvement Proposals (T-01)
         verification: review T-01 check none — unavailable
  branch: feat/economics-trial-protocol
  base_branch: main
  base_commit: 8c4e8ba83a6c2330d5bfe30eeb41d0ab7a3dcdf3
  commits: 3e2addd40d3122ef12926f47100c6d8ebaf45e58 chore: update task records, ab7e75485b0a9f45774d6ab2988d4bbb49ec69bd test: freeze a trial plan before any result exists, b26fc6ea0741d5f069e53c03a6df66e73c3e1bde test: refuse a safeguard margin that allows every harm, 4b6bb329ad49d1a9bd917b26b3630cdf1089d392 feat: check a frozen trial plan and register its assignments, 3462cb447ba0683ff6fbe98684fa5b0573729405 test: freeze the proof of every safeguard and refuse ambiguous factors, eded530079af1543e017d3f120fc17dc419aefd1 test: refuse an earlier repeat whose block is no text, d8dcb0fa706d2d4323f33c8caa009c4e3293eb58 fix: freeze the proof of every safeguard and refuse ambiguous factors, 0835068accbb12ebbf56be915ffd5ac9ce545b9e chore: update task records
  pr: none

T-02 | Cost and acceptance ledger | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE, 8 of 8 criteria met, a delivery report counts only when a verifier can produce it from its envelope
  target_files: scripts/economics_ledger.py, scripts/check-economics-ledger.py
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: written in an own detached worktree from 3e2addd4 by order of the owner to work in parallel; its commits are replayed onto the reviewed stack tip
  notes: tdd: unit, contract — 86 tests, AC coverage 8/8
         tdd: red digest — AC-07 → test_stopped_work_reverses_the_apparent_saving, test_failed_work_of_one_assignment_stays_in_the_price; AC-08 → test_lost_evidence_keeps_the_expenses_and_withholds_the_price; AC-09 → test_unverified_prices_stay_unknown_beside_the_measures, test_expense_without_a_verified_source_has_no_amount; AC-15 → test_stopped_assignment_without_a_closure_halves_the_acceptance; AC-20 → test_pilot_and_monitoring_in_two_summaries_count_once_by_purpose; AC-21 → test_fewer_tokens_of_a_fixed_subscription_are_no_cash_saving, test_bills_of_every_arm_are_still_no_statement_about_a_saving, test_missing_bill_of_one_arm_is_missing_billing_evidence; interface:arm-ledger (deliveries) → test_recorded_identifiers_of_each_kind_and_project, test_each_part_of_a_response_reference_changes_the_identifier, test_attempt_role_and_amount_are_no_part_of_the_identifier, test_one_response_in_reports_of_two_projects_counts_once, test_changed_attempt_or_amount_of_one_response_is_a_conflict, test_set_has_exactly_the_recorded_fields, test_complete_delivery_has_no_flag, test_flag_that_does_not_apply_is_no_gap, test_each_incomplete_coverage_flag_is_reported, test_gap_conflict_and_unpriced_attempt_are_reported, test_order_of_the_envelope_changes_no_byte, test_report_of_another_envelope_is_refused, test_consistent_report_with_a_changed_fact_is_refused, test_malformed_envelope_or_report_is_refused; interface:arm-ledger (rows and totals) → test_every_expense_has_exactly_one_place, test_totals_equal_the_sums_of_the_disjoint_expenses, test_order_of_the_input_changes_no_byte, test_removing_the_price_of_any_expense_never_lowers_a_total, test_result_has_exactly_the_recorded_fields, test_every_listed_assignment_has_one_row_with_its_identifiers, test_verifier_cannot_change_the_result, test_failure_of_the_verifier_is_not_hidden, test_result_shares_no_record_with_the_input; edge → test_price_is_exact, test_full_price_adds_the_allocated_one_time_cost, test_only_the_value_true_verifies_a_decision, test_accepted_result_needs_both_kinds_of_evidence, test_each_changed_fact_of_a_decision_removes_the_acceptance, test_highest_sequence_decides, test_unverified_withdrawal_does_not_restore_the_older_acceptance, test_equal_sequences_with_different_states_are_unresolved, test_equal_sequences_with_one_state_are_one_decision, test_stated_doubt_is_a_gap, test_decision_counts_up_to_the_cutoff, test_late_withdrawal_is_visible_and_does_not_decide, test_every_kind_and_unit_has_its_own_total, test_absent_quantity_is_unknown_and_not_zero, test_repeated_measure_counts_once_and_a_changed_one_is_a_conflict, test_unverified_measure_has_no_quantity, test_investment_without_an_expense_is_zero, test_unknown_investment_is_not_zero, test_unresolved_purpose_stays_visible_and_withholds_its_totals, test_shared_expense_is_divided_by_its_shares, test_shares_that_do_not_sum_to_one_allocate_nothing, test_unallocated_expense_stays_in_the_pilot_spend_and_withholds_every_arm, test_unallocated_one_time_expense_withholds_the_investment, test_source_and_time_of_a_repeated_expense_do_not_matter, test_equal_shares_and_costs_in_another_form_or_order_are_one_expense, test_each_changed_fact_of_an_expense_is_a_conflict, test_different_reasons_of_an_unknown_amount_are_a_conflict, test_conflict_about_the_purpose_withholds_the_investment, test_one_verified_source_proves_a_repeated_expense, test_unlisted_identifiers_are_gaps_and_never_omitted, test_expense_with_one_unlisted_share_is_not_divided, test_late_expense_still_counts_and_is_visible, test_never_started_assignment_is_a_verified_zero, test_unobserved_assignment_is_unknown_and_not_free, test_nonstart_needs_a_verified_and_timely_proof, test_observed_work_contradicts_a_nonstart, test_spend_wins_over_the_claim_of_no_start, test_measured_zero_supports_a_nonstart, test_known_expense_of_zero_is_no_nonstart, test_two_bases_keep_separate_totals_and_prices, test_unknown_amount_withholds_only_its_basis, test_amount_only_in_another_basis_is_unknown_in_the_contrast, test_basis_of_the_contrast_is_shown_without_any_expense, test_input_that_is_no_record_is_refused, test_empty_or_repeated_assignments_are_refused, test_missing_verifier_is_refused, test_each_missing_and_each_unknown_field_is_refused, test_values_of_another_type_are_refused_everywhere, test_deeply_nested_value_is_refused, test_unlisted_choice_or_malformed_value_is_refused, test_noncanonical_amounts_and_shares_are_refused, test_observation_has_exactly_one_null, test_refused_input_never_reaches_the_verifier
         tdd: red output — OUTPUT 728a7d4d7dc29aceff222087f129d84e | sha256:cf98ef63cf78901ea306e591f2a104e7ab8d4803d33be79625c01445aeae7a5a | exit:1 | capture:complete
         tdd: test added — test_conflict_keeps_every_record_of_the_expense, test_every_claim_of_a_disputed_expense_contradicts_a_nonstart — close two gaps found by mutants, the 86 frozen tests are unchanged
         tdd: green output — OUTPUT 5ef9f43ba6d66e0d666b81083841d16c | sha256:7f0b0f92e7d16dff18d6a3f8d0d2c8ad152fce920253225d9115a2dd6fc07eb9 | exit:0 | capture:complete
         architecture: the planned entry in knowledge-deltas.json covers the module, no further delta; interface text returned as a delta, deferred suites not run
  notes: context-packet: validator none — unavailable
         check: 8 of 8 criteria met, two important findings outside their examples
         finding F-1 important: scripts/economics_ledger.py build_ledger (judged) looks only at the settled state, so an accepted decision that a later sequence reopened or rejected no longer contradicts a verified nonstart. The assignment is verified_zero, the arm has a price and the ledger is complete without a gap
         finding F-2 important: scripts/economics_ledger.py delivery_expenses accepts a report from which the gap lint_unstable, lint_unknown, observation_after_cutoff or attempt_status_unknown was erased, and returns complete true, although the rebuilt report shows the gap and no verifier can change it; verification: review T-02 check none — unavailable
  notes: tdd: repair red — withdrawn, disputed or unverified acceptance beside a nonstart — defect → test_replaced_or_disputed_acceptance_contradicts_a_nonstart, test_unverified_acceptance_or_withdrawal_contradicts_a_nonstart, test_acceptance_at_the_cutoff_contradicts_a_nonstart fail in 15 of 15 cases — OUTPUT 24554351b6c9dc6c9f4851970995001d | sha256:46d1699d7af67425818e48478283be16bfd0274a89c6d86f844eaff7e6c9ed31 | exit:1 | capture:complete
  notes: tdd: repair red — delivery report that hides a fact of its envelope — defect → test_report_without_a_gap_of_the_envelope_is_refused, test_report_with_another_gap_of_the_envelope_is_refused, test_changed_fact_that_no_verifier_decides_is_refused fail in 12 of 12 cases — same OUTPUT
  notes: tdd: repair red — compared parts, random verifiers, separate set, limits of the nonstart rule — coverage → test_changed_part_of_a_report_is_refused, test_report_of_any_verifier_is_accepted, test_set_shares_no_part_with_its_inputs, test_rejection_or_doubt_alone_does_not_contradict_a_nonstart, test_late_acceptance_does_not_contradict_a_nonstart pass on the present code
  notes: tdd: repair green — withdrawn, disputed or unverified acceptance beside a nonstart, delivery report that hides a fact of its envelope — 99 tests, all committed tests are unchanged — OUTPUT 683a9b47c7c17190a47e76dd32731d0a | sha256:bfc161db51bd54bc316b937e48a2fd170f55e8bd5c3b3014a2d2b492c7fafb3e | exit:0 | capture:complete
  notes: recheck: 8 of 8 criteria met, F-1 and F-2 resolved, no honest report of 2800 refused
         finding F-3 important: scripts/economics_ledger.py delivery_expenses accepts a consistent report whose verifier parts no verifier can produce, because the envelope holds no matching timely record. Without any quality revision or coverage evidence, or with a second assignment that was never attempted and has no claim of no work, the result has no flags and complete true; verification: review T-02 check none — unavailable
  notes: tdd: repair red — delivery report that no verifier can produce from its envelope — defect → test_complete_report_without_its_evidence_is_refused, test_unattempted_assignment_is_no_nonstart_without_its_claim, test_one_file_has_one_answer_for_the_records_of_one_place fail in 10 of 10 cases — OUTPUT 5863370f1e378863d25c64544a0eb293 | sha256:7f80f58f88754769b812fe7f7d18ab5d27bb958a83557ed8ee63598cb8c8bd52 | exit:1 | capture:complete
  notes: tdd: repair red — honest reports with shared files and random verifiers, differences in a single part — coverage → test_one_file_can_be_confirmed_for_some_of_its_places, test_file_for_an_assignment_says_nothing_about_an_unlisted_one, test_report_of_any_verifier_of_any_evidence_is_accepted, test_difference_in_a_single_part_is_refused pass on the present code
  notes: tdd: repair green — delivery report that no verifier can produce from its envelope — 106 tests, all committed tests are unchanged — OUTPUT a9fbd9b70e63fa5af239170df1992829 | sha256:ad0d4d9636a8aaab7d7f30681bd00d71a2ea5beca68f2601e00b83e9d88c17be | exit:0 | capture:complete
  notes: second recheck: 8 of 8 criteria met, F-1, F-2 and F-3 resolved
         finding F-4 important: scripts/economics_ledger.py _is_reproducible refuses an honest report. The second rebuilt report leaves out the delivery-wide doubts of every flag, but only those of the flag usage can be hidden. A refused usage doubt that every assignment repeats, an unlisted result with only a shared expense and a confirmed delivery-wide doubt of another flag give ValueError; verification: review T-02 check none — unavailable
  notes: tdd: repair red — refused doubt about usage beside a confirmed doubt about another flag — defect → test_refused_doubt_about_usage_stands_beside_a_doubt_about_another_flag fails in 3 of 3 cases, test_report_of_any_verifier_of_any_evidence_is_accepted fails in 5 generated cases — OUTPUT bed617b031164e455a5f83e156eb23e2 | sha256:f8a5a9b50b53c09ac1efd936fb168297fbc060b85edf3e7a5ef3a62ac800d058 | exit:1 | capture:complete
  notes: tdd: test amended — test_report_of_any_verifier_of_any_evidence_is_accepted — the shape of the finding was missing, it has 150 instead of 250 deliveries, a third of them doubt several flags beside an unlisted result; every mutant stays detected
  notes: tdd: test added — test_one_file_has_no_second_answer_for_a_doubt_about_usage — a refused file keeps no claim about usage of the delivery, seen failing before the change — OUTPUT dcb0a8cf061cab2ff62d03417791351e | sha256:0d5d81993f6a5128795839dc48c217a9791fe829291e6147f4763204cc9f01a4 | exit:1 | capture:complete
  notes: tdd: repair green — refused doubt about usage beside a confirmed doubt about another flag — 108 tests, the committed tests are unchanged since their last commit — OUTPUT b5817fcdbe1327657595cf4df69f6c94 | sha256:5507a012a7c5cb5fddf8e6924cfefc3b48bc598499639261c023e9c1094716be | exit:0 | capture:complete
  notes: third recheck: DONE at 80b58e98, 8 of 8 criteria met, F-1 to F-4 resolved, no honest report refused and no foreign report accepted in the exhaustive comparison; Optional: The interface text says that a coverage claim counts when it shows in every row that it concerns. Add that a refused doubt about usage of the whole delivery can show there and is tested by a second rebuilt report. The note about the random test says test changed, and the repair green note says that all committed tests are unchanged. Use the recorded form test amended with its reason, and correct the second note.; verification: review T-02 check none — unavailable
  notes: replay: the ten reviewed commits were carried onto the reviewed stack tip, both files are byte-identical to the reviewed ones and 108 tests pass there
  branch: feat/economics-cost-ledger
  base_branch: feat/economics-trial-protocol
  base_commit: 0835068accbb12ebbf56be915ffd5ac9ce545b9e
  commits: 2e662ec1df73e2d80055948e7860de35f8d38d5a test: reconcile every expense and decision to the full list of runs, e06062e6262317e7cc4bb72fd4d656d232d26b2a test: keep every record of a disputed expense in its conflict, 84ad2332cba75c90305e208d7244bd8c1a1e3c8d feat: join every expense and acceptance to the full assignment list, bd3eaabe89e616121f536cf4b1346b08a8ae3937 test: let withdrawn work and erased gaps never lower a price, 1e390f47ef134d38f5c66aec361dbb4aa8c04976 fix: count withdrawn work and compare every fact of a delivery report, 930727c0d3ecf83f24f6acdc0416231f78dc9587 test: accept only a delivery report that a verifier could produce, d34bf7f98808150c739637071f6d883876be05a1 fix: accept only a delivery report that a verifier could produce, 64bc02d09fbc4b79a506ce047f414e89d5a82702 test: accept an honest report with doubts about several flags, c4d440f1f5301d16ccbb7c96cafeb36e535c41f2 test: allow one answer per file for a doubt about usage, 7a6bec93bfa1bfa36eb7afb23cf236caa5939d66 fix: accept an honest report with a hidden doubt about usage, c86beaff781090c4c239da5c62202d4393907d29 chore: update task records
  pr: none

T-03 | Weighted prices and block resampling | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE, 9 of 9 criteria met, draw_indices now refuses every invalid strata argument with ValueError
  target_files: scripts/economics_statistics.py, scripts/check-economics-statistics.py
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: parallel by order of the owner of 2026-12-30: written in an own worktree at 3e2addd4, replayed onto the reviewed tip before validation
  notes: tdd: unit — 83 tests, AC coverage 9/9, contract tests for the table, the result and the compact rows
         tdd: red digest — recorded pairs, draws, minimum and model contrast → test_recorded_example_has_its_estimate_and_interval, test_block_drawn_twice_counts_twice_in_both_sums, test_recorded_draws_of_one_stratum, test_stratum_below_its_minimum_withholds_the_interval, test_both_models_of_a_contrast_stay_in_one_block; costly outlier → test_costly_block_stays_in_the_primary_result; undefined draw → test_draw_without_acceptance_in_any_required_arm_withholds_the_interval; shadow → test_shadow_is_a_diagnostic_and_never_the_primary_result; team block → test_team_block_with_twenty_sessions_is_one_independent_block, test_sessions_of_a_team_block_move_as_a_whole; cell mix → test_savings_of_every_cell_are_reported_beside_the_weighted_result, test_unequal_acceptance_in_equal_shares_gives_one_price; block multiplicity → test_one_multiplicity_applies_to_every_cell_and_arm_of_a_block, test_arm_without_an_assignment_in_a_cell_is_undefined, test_draw_without_an_assignment_in_a_cell_withholds_the_interval; amount text → AmountTests; any order, shapes and slow oracle → OracleTests, ArchiveTests, test_result_has_exactly_the_recorded_fields; edge → DrawTests, PriceTests, IntervalTests, TableTests
         tdd: red output — OUTPUT a455f0974531a3984f00c787fc42fe6e | sha256:460694cddf40fcf8523e43a0751a92c0db45f916c7c556af3011d91bdc789c33 | exit:1 | capture:complete
         tdd: green output — OUTPUT 1f6b579a074c34abfc2f46dba082511f | sha256:9f9fb9d65417757389dc04779bfab98e244a15ba702ecfee5d1f309ff086a15f | exit:0 | capture:complete
         tdd: test added — test_candidate_without_an_assignment_keeps_its_own_reason — closes a gap found by a mutant, the 83 frozen tests are unchanged
         architecture: the planned entry in knowledge-deltas.json covers the module, no further delta
  notes: validation: NEEDS WORK — unmet: criterion 9 (interface savings-draws) in part. Important: draw_indices checks the values of sources and taken but not their type or keys, so a list or None raises AttributeError or TypeError and mixed key types raise TypeError instead of ValueError, and integer or empty stratum IDs are accepted. Mechanism: refusals. Price, resampling and undefined values have no finding; verification: review T-03 check none — unavailable
  notes: tdd: repair red — strata arguments of draw_indices — defect → test_strata_must_be_a_mapping_with_nonempty_text_ids fails in 8 of 8 cases — OUTPUT 633c4b0f75e90923e34fd6d4b7781039 | sha256:4768515b26f73e9256f52f3a147b01da18a6485ec9c9b7c2c3c7beaacd177906 | exit:1 | capture:complete
  notes: tdd: repair red — order of reasons — coverage → test_first_price_gives_the_reason_when_both_are_undefined passes on the present code and fails in both cases on a copy with the reversed order
  notes: tdd: repair green — strata arguments of draw_indices, order of reasons — OUTPUT bc2579abf5d319c2576a86e554d9af74 | sha256:b4823009108a3d8b0178dc6bbc8c7d04cd6c726beba175fb0fcc8d7710edf7fb | exit:0 | capture:complete
  notes: tdd: test added — test_invalid_sources_are_refused_beside_a_valid_number_of_drawn_blocks — closes a gap found by a mutant, all committed tests are unchanged
  notes: validation: DONE at 7c11c2aa — the finding on the strata arguments is closed, 9 of 9 criteria met; Optional: minimum_blocks accepts a key that can never be a stratum, such as c2+c1 or an unknown cell. The interval is then withheld with stratum_undersized, which is safe but hides a typing error. Refuse such a key. The module text says that a negative index counts from the end. One below the negative number of blocks raises IndexError. Name this case.; verification: review T-03 check none — unavailable
  notes: validated in the own worktree by order of the owner to work in parallel; after the replay the two files must be byte-identical and the suite is run again
  notes: context-packet: validator none — unavailable
  notes: replay: the six reviewed commits were carried onto the reviewed stack tip, both files are byte-identical to the reviewed ones and the suite passes there
  branch: feat/economics-savings-statistics
  base_branch: feat/economics-cost-ledger
  base_commit: c86beaff781090c4c239da5c62202d4393907d29
  commits: f1a98101c5564a56c1be37f74015455c496aa35d test: compute weighted prices and their resampling interval, ae2ca570a7ef573cf3e96efa31b8e5af064a5eb2 test: name the reason of an unassigned candidate, 64b46f1700c0e56bc3276410bbcb34b000ff162e feat: compute weighted prices and their resampling interval, 677677284568021f1023ad136f7a8c5a941f2a62 test: refuse strata that are not a mapping with text identifiers, 8fb0bffbff5c0a9fcacee442b4418ebe11efbaaf test: refuse invalid sources beside a valid number of drawn blocks, 62bf1e8be04b8f91e3fccd848f085f753277a56f fix: check the strata of a draw before any computation, 75f193a3b978d50087afd4df21e1547d9197b591 chore: update task records
  pr: none

T-04 | Noise, sample size, threshold and precision | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE, 10 of 10 criteria met, the search for the units of a safeguard is bounded at 438ab786
  target_files: scripts/economics_planning.py, scripts/check-economics-planning.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 124 tests, AC coverage 10/10
         tdd: red digest — ordinary pairs → test_recorded_pairs_have_their_summary_and_noise, test_noise_is_withheld_below_the_minimum, test_noise_is_withheld_without_a_minimum; sample size → test_target_selects_the_smallest_sufficient_size, test_target_that_no_size_reaches_is_exploratory, test_recorded_example_has_its_successes, test_recorded_simulation_is_selected_directly; bound equal to H → test_lower_bound_equal_to_the_noise_does_not_pass, test_lower_bound_equal_to_the_threshold_is_no_success; harm ceiling → test_recorded_limit_without_events, test_twenty_units_without_harm_fail_a_ceiling_of_one_percent, test_absolute_ceiling_needs_299_units, test_absolute_limit_is_no_comparative_proof, test_limits_equal_the_slow_calculation; adverse cases → test_investment_and_reserve_are_divided_by_the_volume, test_lower_volume_fails_and_keeps_the_booked_investment, test_each_missing_scenario_prevents_a_pass; full budget → test_sufficient_power_beyond_the_budget_is_exploratory, test_only_affordable_sizes_are_drawn; realized net → RealizedNetTests; draws and prices → test_only_the_draws_and_prices_of_the_statistics_module_are_used, test_small_tables_agree_with_the_slow_oracle (calibration and simulation), test_every_part_equals_the_direct_calls; shapes, gates and equal bytes → ContractTests, test_result_has_exactly_the_recorded_fields; refusals and limits → LimitTests, test_dropped_or_replaced_draws_are_refused; edge → ThresholdTests, StressTests, BinomialTests, PrecisionTests
         tdd: red output — OUTPUT 5a5e69047ec5b9ea9ff5921842c25ebc | sha256:442402acdccace60169ea995f0546824d76b18af43fb95ec90b8b23dfc1c5b19 | exit:1 | capture:complete
         tdd: green output — OUTPUT c120fc5fe3b5a67bbe9ef3210181d43a | sha256:4cdfaefbb31be43728a3e1cedd9c5ed59fd009cad3c6194dc8cf423b6e8db0b4 | exit:0 | capture:complete
         tdd: test added — nine tests, the 124 frozen tests are unchanged; test_unknown_savings_prevent_a_pass_beside_a_known_lower_bound was seen failing first, the others close gaps found by mutants
         architecture row returned as a delta, deferred suites not run
  notes: context-packet: validator none — unavailable
  notes: validation: NEEDS WORK at a5eb149d — unmet: criterion 10 (interface planning-results, F10) in part, 9 of 10 criteria met.
         Critical 1: check_precision passes an absolute safeguard with margin 0 although harms occurred, when more than half of the units but at most all but two have an event. With 3 harmed blocks of 5 the limit is 92.36 percent and the gate passes. _tail mirrors to a safe rate of zero and returns the ratio 0/0, and _unlikely accepts 0 <= 0. Expected: limit_above_margin. A margin of 0 is valid in the plan
         Important 1: select_size selects a size from a contradictory simulation, whose gate passed although h is unknown or the effect is not above h. The fields are read and never compared. Expected: ValueError
         Important 2: the interface text says that a margin of 0.00005 still works. This holds only for one absolute safeguard at 95 percent. A comparative claim or two safeguards raise work_limit, and check_precision raises above about 24,390 clean units, so margin 0.0001 is sized with 29,956 units and can never be judged. The text names only required_units and select_size. Expected: a true text that also names check_precision and the units
         Optional: state that calibration_digest is checked only for its form and that a changed target_power is not found, so the caller must bind both. State the time of a request at WORK_LIMIT, about 12 minutes with one block for each size. A threshold gate can pass with a point estimate at or below zero when the lower bound lies above it, which very few draws allow
         verification: review T-04 check none — unavailable
         tdd: red digest — margin 0 with harm → test_no_harm_is_allowed_by_a_margin_of_zero, test_every_count_of_events_equals_the_direct_sum, test_probability_itself_is_exact_for_certain_and_other_rates, test_limit_that_is_shown_above_the_margin_never_passes; contradictory simulation → test_simulation_that_contradicts_itself_is_refused; size that cannot be judged → test_units_that_cannot_be_judged_are_never_required, test_size_that_cannot_be_judged_is_never_selected; time of a simulation → test_time_of_a_simulation_is_limited_by_its_draws_blocks_and_cells, test_few_blocks_do_not_hide_a_long_simulation
         tdd: red output — OUTPUT 130024b1bcaf6e822e02d2612feafeac | sha256:202773de017ffc784a8010cf526c04121add568c8eec4a4d313c43b945f8578f | exit:1 | capture:complete
         tdd: green output — OUTPUT 242233d3866d3fd3e3b4285c0532e2d0 | sha256:23826a585bd4ec3e727a7772c16a7ce5940f4a9169bce30732339e001eefe141 | exit:0 | capture:complete
         tdd: test added — 12 tests, the 133 earlier tests are unchanged. The red run used the final tests with the module of a5eb149d in a temporary copy. Three added tests pass there too and guard the repair: test_every_simulated_fault_is_accepted_as_it_is, test_comparison_holds_for_every_count_of_events, test_required_units_without_an_event_are_always_proven
         verification: 145 tests on two Python versions, 87 statistics tests, deferred suites not run
  notes: validation: NEEDS WORK at 40333a16 — Critical 1, Important 1 and Important 2 are closed, 10 of 10 criteria met, one new important finding from the repair.
         Important 3: the loop in _zero_event_units that adds one unit until the shown limit is within the margin has no useful bound. The shown limit is never below 0.000000000001, so with a margin below it and a very small confidence the loop runs up to 24,390 units and only then raises work_limit, after about two hours by estimate. required_units with margin and confidence 0.0000000000001 was stopped after 20 seconds, at a5eb149d it returned at once. The plan accepts both values. A margin a little above 0.000000000001 can also need many steps. Expected: a refusal or an answer after a small number of limits
         Optional: the text of _check_simulated names one allowed contradiction, but there are more. A size with budget_exceeded beside a drawn size of equal or higher cost is accepted and the larger size can be selected, and undefined_draw beside an earlier fault is accepted. Both only withhold a size. F10 and the interface text do not say that an absolute claim also needs a shown limit within the margin. One step took up to 0.049 microseconds with 40 cells and different assignment counts, the text says at most 0.041
         verification: review T-04 check none — unavailable
         tdd: red digest — unbounded search → test_margin_that_no_judgement_can_show_is_refused_at_once, test_very_fine_margin_has_its_smallest_count_after_few_comparisons; costly size beside an affordable one → test_costly_size_beside_an_affordable_one_of_its_cost_is_refused, test_every_costly_size_is_above_every_affordable_one
         tdd: red output — OUTPUT 945760e9e16091b87507129bbd0dcfaa | sha256:4567f733c193e913e49b91d0a714084eb3103bca77b8d638cfcfc171ccd6196d | exit:1 | capture:complete
         tdd: green output — OUTPUT ab5d05e1607bf56c8af36f8ab9233edd | sha256:c0814f19f627940ce70d007bc1db3909659e02e3dd137947643f2014c53d6134 | exit:0 | capture:complete
         tdd: test added — six tests, the 145 earlier tests are unchanged. The red run used the final tests with the module of 40333a16 in a temporary copy. Two added tests pass there too and guard the repair: test_search_ends_exactly_at_the_largest_count_that_can_be_judged, test_every_claim_must_be_judgeable_at_the_selected_size
         verification: 151 tests on two Python versions, 87 statistics tests, 4,335 unit counts and refusals equal those of 40333a16, deferred suites not run
  notes: validation: DONE at 438ab786 — Important 3 is closed, no critical or important finding is open, 10 of 10 criteria met; Optional: F10 names only the exact comparison, the interface text also names the shown limit. Repeat this rule in F10. The plan accepts a margin that can never be judged, such as 0.0001 or a margin of 0, and only planning refuses or withholds it. State this beside the plan fields or refuse it in the plan.; verification: review T-04 check none — unavailable
  branch: feat/economics-trial-planning
  base_branch: feat/economics-adoption-verdict
  base_commit: 52c7f58b6c59df79432cf2d28b183e5ce3a6fd4e
  commits: feb76b02902fed19c974102ca1f5ef62a6e26ef1 test: size a trial and bound its noise, threshold and precision, b4a24949a091683d07e6bcf456e85b84c273767c test: cover unknown savings and planning limits, a5eb149df1a198b9b22c0d566862be38f32af1a4 feat: plan the size, threshold and precision of economic trials, e399a16b1820bd133d9937627086bfc1ac1698e4 test: refuse false passes and contradictory trial records, 40333a1682128e1cbdc4e1034cd284df0161780c fix: refuse false passes and contradictory trial records, 93fccda8b091c69a163d1901cfcff806ec0923ce test: bound the search for the units of a safeguard, 438ab786b406841bcac6b03e8dfad9ec94008181 fix: bound the search for the units of a safeguard
  pr: none

T-05 | Safeguards, stop rules and ordered verdict | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE, 14 of 14 criteria met, a row whose stage contradicts its report is refused at aa720369
  target_files: scripts/economics_decision.py, scripts/check-economics-decision.py
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: written in an own detached worktree by order of the owner to work in parallel; its commits are replayed onto the reviewed stack tip
         tdd: unit, contract — 97 tests, AC coverage 14/14
         tdd: red digest — each deterioration alone → test_each_deterioration_has_its_reason, test_every_single_deterioration_prevents_a_supported_outcome, test_equal_bounds_prevent_a_supported_outcome, test_missing_limit_is_a_reason_also_without_a_delay; stop → test_each_condition_stops_and_keeps_the_expenses, test_unknown_fact_stops_and_is_not_named_as_an_event; failed and anonymous replication → test_failed_replication_keeps_the_finding_local_without_export, test_anonymous_counts_are_no_replication; open trial → test_open_trial_changes_neither_outcome_nor_channel, test_trial_without_a_finished_report_is_incomplete, test_adverse_reason_needs_complete_evidence; channel → test_each_missing_condition_prevents_the_qualification_and_the_export, test_only_the_answer_true_verifies, test_absent_statement_has_the_reason_of_the_channel; digest → test_digest_covers_every_part_of_the_signed_statement; another candidate → test_replication_of_another_candidate_changes_nothing; stage and component → test_stage_limits_the_outcome_and_gives_component_support, test_one_more_reason_makes_a_component_doubtful; failed arm → test_failure_names_exactly_the_arm_in_which_it_happened; one local reason, shape and full table → test_complete_table_equals_the_plain_reading, test_random_facts_equal_the_plain_reading_in_any_order, test_result_has_exactly_the_recorded_shape; autonomy → test_reduced_autonomy_appears_once_and_an_unknown_rate_is_only_unknown; feedback → FeedbackTest; missing ID and zero shadow acceptance → test_missing_control_assignment_is_inconclusive, test_zero_acceptance_needs_complete_evidence_and_an_unsafe_arm_does_not; no improvement by a worse fact → OneMoreFactTest; malformed input → BoundaryTest
         tdd: red output — OUTPUT 32e186730b90af958848d47a6233854f | sha256:a6ebcd6985d838b633f601ad251d2fdc33938b23805b88e45d35306a8d67ae76 | exit:1 | capture:complete
         tdd: green output — OUTPUT ab354a42df1f25cc50b19d6a0ae6d86a | sha256:d86ceda3c42e1a2771ae017f9de369863867ff41eb2b8a31f6d13c86238a4338 | exit:0 | capture:complete
         architecture: the planned entry in knowledge-deltas.json covers the module, no further delta
         tdd: red digest — a claimed failure closes the export → test_every_claimed_failure_closes_the_export_and_is_named, test_failure_that_loses_its_proof_never_permits_more, test_other_candidate_never_blocks, test_report_without_a_claim_never_blocks, test_all_blocking_rows_are_named_in_order_for_every_outcome, test_table_of_reports_and_rows_equals_the_plain_reading; an unproven claim keeps the outcome local → test_unproven_claim_is_incomplete_beside_a_success_and_keeps_its_row
         tdd: test amended — test_complete_table_equals_the_plain_reading, test_random_facts_equal_the_plain_reading_in_any_order and test_every_report_and_row_condition_equals_the_plain_reading — their shared plain reading let a failure without proof give the portability of the other rows and an open export, now it gives incomplete and a closed export, because losing a proof must not permit more. It also has the new field
         tdd: test amended — test_result_has_exactly_the_recorded_shape — only the new empty field export_blockers was added
         tdd: red output — OUTPUT d4ca02975002778f83dfee88124eaadf | sha256:77abd1c1e328afb61dc7f89e0cca3b734a95cc23f1a52309b902be00423cd8aa | exit:1 | capture:complete
         tdd: green output — OUTPUT bba087e8d34c527e6d690e509a8227f3 | sha256:438b7031022d93b58c31e9e32efcef6a759c161d225df64fa2ef2732858faafe | exit:0 | capture:complete
         verification: 104 tests on two Python versions, 94 of 94 mutants detected, 17,947 malformed inputs raise only ValueError. The frozen tests are unchanged since the amendments above
         check: important — `_check_report` accepts replication reports that no verdict can give, against the recorded interface and its own docstring. `no_accepted_results` of the control beside `evidence_incomplete`, and `evidence_complete` false without `evidence_incomplete`, are accepted. The first one voids a claimed low saving, so beside one success the result is `eligible_for_owner_review` with an open export instead of `ValueError`. Eight tests use such reports and need an amendment. All 14 criteria are met otherwise
         verification: review T-05 check none — unavailable
         tdd: red digest — a replication report is accepted exactly when a verdict can give it → ReportFormTest (5 exhaustive tables from the verdict itself, 1 named list of impossible reports); exact comparison of very large weights → test_weights_with_very_large_denominators_are_compared_exactly
         tdd: test amended — test_every_report_and_row_condition_equals_the_plain_reading, test_table_of_reports_and_rows_equals_the_plain_reading, test_random_facts_equal_the_plain_reading_in_any_order, test_every_own_verdict_is_a_readable_replication_report — their shared report_table had evidence_complete false without evidence_incomplete, now the reason is present, because no verdict gives the old report
         tdd: test amended — test_every_claimed_failure_closes_the_export_and_is_named, test_unproven_claim_is_incomplete_beside_a_success_and_keeps_its_row, test_failure_that_loses_its_proof_never_permits_more — the form "unnamed" (flag false, no reason) became the possible form flag true with the reason, and no_accepted_results has no form without evidence, because no verdict gives the old reports
         tdd: test amended — test_only_a_failed_candidate_arm_fails_the_trial — incomplete reports now have evidence_incomplete, and no_accepted_results without evidence must raise ValueError instead of giving a state, because no verdict gives it
         tdd: red output — OUTPUT b174e67e8537ae5d3f85260aea39db29 | sha256:d7a6b72847b3e93ddf6360f7dc8555b55158df06bbadddabc8c9b27275580d2c | exit:1 | capture:complete
         tdd: green output — OUTPUT 13fc014369fbef056854080ae29c945b | sha256:e87f5411d1ffb4e36640fade1b742aa36e59f200dd2c694c021d1e18e47c48f9 | exit:0 | capture:complete
         verification: 111 tests on two Python versions, 110 of 110 mutants detected, 74,017 malformed inputs raise only ValueError. The reported impossible report is refused. 233,359 worsened inputs improve a result only in the cases that the module text names. The frozen tests are unchanged since the amendments above
         check: the important finding is closed at 129b2a7b. 14 of 14 criteria met, no critical or important finding open
         verification: review T-05 check none — unavailable
         Optional: count the best independent selection of replications and not the order of their IDs
         tdd: red digest — the stage of a row fits its report → test_reason_of_the_stage_fits_the_stage_of_the_row, test_report_of_another_stage_cannot_void_a_low_saving, and the five tables of ReportFormTest, which now also compare the stage of the row
         tdd: test amended — the helper replication gives a report with stage_not_confirmatory the row stage joint instead of replication, used by test_other_inconclusive_reason_is_no_failure, test_every_report_and_row_condition_equals_the_plain_reading, test_table_of_reports_and_rows_equals_the_plain_reading and random_facts — because no verdict of a replication gives that reason
         tdd: test amended — test_all_reasons_of_an_exclusion_are_listed, test_no_worse_fact_improves_any_result, test_second_worse_fact_improves_no_result_either, test_failure_that_loses_its_proof_never_permits_more — row stage joint became confirmatory where the report has no stage_not_confirmatory, every assertion is kept
         tdd: test amended — test_every_own_verdict_is_a_readable_replication_report — the row has the stage of its own verdict instead of always replication
         tdd: red output — OUTPUT f6330dd00becf186fa8c5d03324cdcee | sha256:06f7854600db9f3077ca0fd3c88dd15fefccb465422533f1399be88548498f9c | exit:1 | capture:complete
         tdd: green output — OUTPUT 92c619f1b3281934f2fe63d75e15b696 | sha256:7bdc50da302dd72dcd5a7cf078b7e11996bec429a755cdc13a0795ee48fff65f | exit:0 | capture:complete
         verification: 114 tests on two Python versions, 117 of 117 mutants detected, 85,222 malformed inputs raise only ValueError, 233,359 worsened inputs improve a result only in the cases that the module text names. The frozen tests are unchanged since the amendments above
         check: both proposals are closed at aa720369. 14 of 14 criteria met, no critical or important finding open
         verification: review T-05 check none — unavailable
         Optional: name the arm ordinary_repeat in the limit about a void comparison
  notes: replay: the eight reviewed commits were carried onto the reviewed stack tip, both files are byte-identical to the reviewed ones and 114 tests pass there
  branch: feat/economics-adoption-verdict
  base_branch: feat/economics-savings-statistics
  base_commit: 75f193a3b978d50087afd4df21e1547d9197b591
  commits: 1c85ea9ced3d27a4558587d1aafee24305cde0df test: never recommend adoption on missing or adverse evidence, 60da6875e469b87c33b93b8aca0f964fdaf0aace feat: turn finished facts into one ordered adoption verdict, c1ebad8643bf1e0a9b3051e64a207d0f27bff483 test: keep a claimed failure local after it lost its proof, 1a5c00ce1e57cdeaa241c22197caaa86c0fcf4a9 fix: keep a claimed failure local after it lost its proof, 81e778abf7413ac087107a81420511e2803cb57f test: refuse a replication report that no verdict could give, fcfe90b25ac0177f07cff5637dff65d472289eb2 fix: refuse a replication report that no verdict could give, f88cd7ccedbd22c0f85581e352fd013130dc9abe test: refuse a replication whose stage contradicts its report, 92f4087f53df7dfb5ea5a0957cddda5715ccb8e5 fix: refuse a replication whose stage contradicts its report, 52c7f58b6c59df79432cf2d28b183e5ce3a6fd4e chore: update task records
  pr: none

T-06 | Absolute savings view and end-to-end evaluation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: scripts/golden_report.py, scripts/check-economics-report.py
  blocker: none
  notes:

T-07 | Private command, guidance and registration | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: scripts/workflow-economics.py, scripts/check-economics-report.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md, docs/WORKFLOW-ECONOMICS.md, docs/README.md, docs/GOLDEN-RUNS.md, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

## Improvement Proposals (T-03)

### Do Now
None

### Do Later
None

### Optional
- minimum_blocks accepts a key that can never be a stratum, such as c2+c1 or an unknown cell. The interval is then withheld with stratum_undersized, which is safe but hides a typing error. Refuse such a key.
- The module text says that a negative index counts from the end. One below the negative number of blocks raises IndexError. Name this case.

## Improvement Proposals (T-01)

### Do Now
- Applied: test that a confirmatory row with one factor does not replace the single-factor trial of that factor. Without the stage condition such a history is admitted.
- Applied: refuse text that cannot be encoded, such as a lone surrogate in `forecast`, and a seed with too many digits in `validate_plan`.

### Do Later
- Applied: the arms of a team block cover equal cells.

### Optional
- Refuse a safeguard follow-up that is longer than the follow-up of the plan.
- Applied as a stated limit: a repeat request that is older than `frozen_at` is not refused.
- Applied: state the limit that no history row shows the tasks of an earlier trial.
- State the limit that a release with several factors needs no earlier interaction or joint trial.
- Applied: test that one verified supported trial is enough beside an unverified one of the same factor.
- Bound the number of arms, because the order gate lists every permutation.
- Refuse a safeguard `unit` other than the matched block, because the frozen method counts only matched blocks. Any ID is accepted now.

## Improvement Proposals (T-02)

### Do Now
None

### Do Later
None

### Optional
- The interface text says that a coverage claim counts when it shows in every row that it concerns. Add that a refused doubt about usage of the whole delivery can show there and is tested by a second rebuilt report.
- The note about the random test says test changed, and the repair green note says that all committed tests are unchanged. Use the recorded form test amended with its reason, and correct the second note.

## Improvement Proposals (T-05)

### Do Now
- Applied at aa720369: name one more limit in the module text and in the recorded limits. A replication report claims a failure only while it states the adverse reason. When that value becomes unknown in a later report, such as `safeguard_worse` to `safeguard_unknown` or `savings_not_above_threshold` to `threshold_missing`, the claim ends and the verdict can rise beside a success. The text says that the limits name every such case, and this one is absent.
- Applied at aa720369: correct the sentence "so the contradiction permits nothing more". A row in the stage replication with `stage_not_confirmatory`, a low saving and a failed `ordinary_repeat` arm is accepted and voids the claimed low saving. Refuse a row whose stage contradicts this reason, or state the effect.

### Do Later
None

### Optional
- Count the best independent selection of replications and not the order of their IDs, so that a success that no longer counts cannot raise the scope from project to central.
- Name the arm `ordinary_repeat` in the limit about a void comparison. In a row of calibration or a component stage its failure also ends the claim of a low saving, and the text names only the control and the shadow arm.

## Improvement Proposals (T-04)

### Do Now
None

### Do Later
None

### Optional
- F10 names only the exact comparison, the interface text also names the shown limit. Repeat this rule in F10. (applied)
- The plan accepts a margin that can never be judged, such as 0.0001 or a margin of 0, and only planning refuses or withholds it. State this beside the plan fields or refuse it in the plan.

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"bded2016625e07b6c28fc19838ad8cb1739ed0720dc63639d9a785f1ac87307e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"e7fc4cc57ccce071d04e9f38c03f0f350f428035f46afbfcebde7dfde676eb3d","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"1c02bbb464406de0cf8bcc3711910c69530260ab3cb55367ad6120d874ee8b15","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"5e650dfaceac08f8ad66abf1f3a7389f1147bffad277ad2780c578e8de618d5e","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"cb88c688aa0142ef422697635020efa67a3ddbccaa922e4d0109d9a23db96c0e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"53f624899e08e931aa865a88b775d0b616efee98786e800bb0b136f013aa9942","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"143dd4ff9f6a51ae03f610c69abb3ac4f51a44b00f8077813086b60a576dfc3a","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"b0eea03170c7f664510e224714c1790a7f56e939387cbfdcc1d226413d6dbf81","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"95fcb5936ad4ca24380b7243b34b5bcb5c701ffc33d68c98721cff6f881bdc08","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"542551bb2ce403641c3e664e84c390edd7bfb00e3364f5adb511d1ec5601a120","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"4aa4114bae83384faf6888c6130f53c89423743388147b075b1678f42c4ef6d6","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"7c1eb61ec8b08a153f9fd8f7cd9b2cb3da020a1e09b77d9da49f328d6e0e0526","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"4d85284257ad6465c81d67cc43ce1e3c87e8dbf6c946301816667b8b98698b9b","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"7b1099900ea4fa07f1f91895cecc04cec05d4018768631bb557e90d65ceea8a3","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.2 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id c73d33dbbfaf442c97af2d76cfffc1e3
grant: T-03.implementer.2 execution_id c67ae97c7b2149ce80795892dbe5d291
grant: T-02.implementer.1 execution_id 32b7a4d0eb1744a2ba78f13b65c1a88a
grant: T-05.implementer.1 execution_id caa3c28d71504801885298b87f9cabb2
grant: T-04.implementer.1 execution_id 918019de14dd451e878308d2beb55b8a
