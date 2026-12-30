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
- `treatment_factors` is a sorted list without repetition. A name is `model`, `effort` or `reading_mode`, which compares this field of the arms, or a key of `factors` that every arm has. A key of `factors` is any other ID. For one part, use `handoff:<handoff_id>` or `boundary:<name>`.
- Rule for role settings: the main role always uses the plain names `model` and `effort`, and every other role uses `model:<role>` and `effort:<role>`. The arm fields `model` and `effort` hold the values of the main role. A key `model:<main_role>` or `effort:<main_role>` is refused with `factor_name_invalid`, so one setting never has two names.
- The list equals the names whose values differ between control and candidate. An undeclared difference gives `factor_undeclared`, a listed name without a difference gives `factor_unchanged`. `permissions` and `mandatory_inputs_digest` are equal in all arms and never a factor. A different `release_digest` is no factor. Shadow and ordinary repeat have the values of the control for every listed name.
- Number of names: none for calibration, one for single_factor, at least two for interaction and joint, at least one for confirmatory and replication. Required arms are control and ordinary repeat for calibration, where `candidate` names the repeat, at least control and candidate for the three component stages, and control, shadow and candidate for confirmatory and replication. A further arm of a component stage, such as a third reading mode, is a diagnostic.
- Cell: `cell_id`, `weight` and the joint key `task_class`, `cache`, `source_family`, `difficulty`, `model`, `load_band`. The key field `model` is null when `model` or a name `model:<role>` is a treatment factor. The other fields are never a factor and never null. The key uses the assigned value and never the observed one.
- Block: `block_id`, `unit` (task, team or project), `isolation_evidence` and `units` with `unit_id`, `arm` (null for a task unit) and `tasks` with `task_id`, `input_digest` and `cell_id`. The stratum ID is the sorted distinct cell IDs joined by `+`. `minimum_blocks` maps a stratum ID to a positive integer.
- `controls`: `control_id`, `class`, `fault_digest`, `alternative_digest` and the observations `fault_detected` and `alternative_accepted`.
- `statistics`: `seed`, `draws`, `simulations`, `target_power`, `calibration_digest` and `sizes` with `size_id`, `allocation` for each stratum, `contrast_cost`, `shadow_cost` and `safeguard_cost`. Sizes ascend by total block count.
- `economics`: `risk_reserve`, the observation `acceptance_forecast`, `horizon` and `adverse` with one scenario of each kind `lower_volume`, `added_maintenance`, `cache_mix` and `rollback`.
- Safeguard: `safeguard_id`, `outcome`, `hard`, `claim` (absolute or comparative), `margin`, `confidence`, `unit` and `follow_up_ms`. `limits`: `budget`, `max_attempts` and the observation `max_mean_delay_ms`. `holdout`: `family`, `custodian` and `prior_uses`. `authority`: `authority_id`, `digest`, `operations`, `budget` and `expires_at`.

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

**Statistics.** `economics_table` has `arms`, `required_arms`, `weights`, `minimum_blocks` and `blocks` with `block_id`, `stratum_id` and `rows` of `arm_id`, `cell_id`, `assigned`, `accepted` and `cost`. An absent row means zero assignments. The table and this module do not know basis or unit. The view adds them. The result `savings_estimate` has `prices`, `savings`, `interval`, `undefined_draws`, `independent_blocks`, `undersized_strata`, `diagnostics`, `cells`, `leave_one_out` and `archive`. `savings` is an observation of one amount. `interval` is an observation whose value has `lower`, `upper`, `level` (always `0.95`), `draws`, `lower_rank` and `upper_rank`. A withheld interval is null with the reason `undefined_draw`, `stratum_undersized` or `minimum_missing`. Functions: `validate_table`, `draw_indices`, `arm_price`, `estimate_savings` and `compact`.

**Planning.** `calibrate`, `simulate_sizes`, `select_size`, `threshold`, `stress`, `binomial_limits`, `required_units`, `check_precision` and `realized_net`. Each returns its values, a gate and, for draws, an archive. The result of `threshold` has `noise`, `investment`, `reserve`, `forecast`, `h`, `net`, `break_even_volume` and the gate. `net` is the conservative net of F8 for the whole horizon and not for one result.
- `realized_net(entries, *, basis, unit)` is the only calculation of realized net. An entry has exactly these fields:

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

**Verdict.** `measure_outcomes`, `compare_safeguards`, `check_continuation`, `decide`, `judge_replication` and `feedback_value`. An outcome row has `assignment_id`, `arm_id`, `cell_id`, `block_id`, `started`, `first_accepted`, `accepted`, `unscheduled_help`, `required_approvals`, `elapsed_ms`, `rework`, `confirmed_regressions`, `seeded_defects`, `detected_defects` and `follow_up_end`, with an observation for every measured value. The facts of `decide` are plain values, so this part needs no other module: `stage`, `evidence` (`complete`, `missing_ids`, `extra_ids`), `accepted` for each required arm (`arm_id`, `role`, `count`), `gates` with the names `controls`, `order`, `reading_modes`, `exposure`, `admission`, `release`, `holdout`, `interval`, `threshold`, `sizing`, `sensitivity`, `precision`, `safeguards`, `cost_basis`, `obligations` and `recomputation`, each a gate, then `hard_losses` (`arm_id`, `role`, `safeguard_id`), `critical_failures` (`arm_id`, `role`, `event_id`), `losing_cells`, `sign_reversed`, `subject` (`project_id`, `authority_digest`, `candidate_digest`, `cells`), `replications` and `channel_qualified`. A missing gate counts as not passed. It returns `outcome`, `reasons`, `failed_arms`, `adoption_scope` (none, project or central), `component` (supported, doubtful or not_applicable), `portability`, `export_allowed` and `broad_claim` (allowed or withheld).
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
- `judge_replication(rows, subject)` is called by `decide` and returns `portability`. A row has `replication_id`, `verified`, `project_id`, `authority_digest`, `managed`, `candidate_digest`, `stage`, `prior_uses`, `cells` and the observation `report` with `outcome`, `reasons`, `evidence_complete` and `failed_arms`. `stage`, `prior_uses` and `cells` are null without a plan. `subject` is the fact of the same name. The function is pure and raises `ValueError` for a malformed row. A consumer reads the finished `portability` from the report and has no need to call it.
- Each row gets the first state that applies.

| State | Condition |
|---|---|
| `excluded` | `verify` does not accept the row, or its candidate digest differs from this plan |
| `incomplete` | No finished report |
| `failed` | `failed_arms` of the report has the role candidate, or the evidence is complete and an adverse reason applies |
| `incomplete` | The report is not `local_only` or `eligible_for_owner_review` |
| `excluded` | Same project or authority as this plan or an earlier counted row, a holdout with a prior use, another stage, or claimed cells without direct support |
| `successful` | None of these |

- Adverse reasons are `savings_not_above_threshold`, `safeguard_worse`, `autonomy_reduced`, `delay_limit_exceeded` and `sensitivity_failed`. `savings_not_above_threshold` and `sensitivity_failed` count only when `failed_arms` is empty, because a saving against a failed arm says nothing. A report in which only the control or the shadow failed is therefore `incomplete` with `report_not_definite`, unless a safeguard of the candidate is worse.
- `portability` has `state`, `rows` (`replication_id`, `project_id`, `managed`, `state`, `reasons`) and `candidate_digest`. `state` is `failed` with any failed row, else `successful` with a successful row, else `incomplete` with an incomplete row, else `missing`. Reasons of a row are `replication_unverified`, `candidate_differs`, `project_not_independent`, `holdout_used`, `stage_not_replication`, `cells_unsupported`, `report_not_definite`, the reason of a null report or the adverse reasons. A later success does not remove a failure. Only another candidate digest starts again.
- The view cannot see a trial that the caller leaves out. It lists all given IDs, and the command refuses a revision that drops an ID of its predecessor.

**Channel.** `channel` in the request is an observation. Its value is the unchanged signed statement `{schema_version, kind: exchange_statement, record, signer, signature}`. The record has `schema_version`, `kind: channel_qualification`, `channel_protocol`, two `runs` with `root_identity`, `operator`, `trace_digest` and `outcome_digest`, and `valid_until`. Without a statement the value is null with the reason `not_attempted`, `incomplete` or `failed`. The transfer part produces and signs this record from synthetic rehearsals. This protocol only reads it.
- `qualification_digest` is an observation. Its value is `content_id` of the complete signed statement with record, signer and signature, and not of the record alone. Every changed field changes it, among them signer, `channel_protocol`, a run and `valid_until`. It is present for every given statement, also for one that does not qualify, and null with the reason of `channel` without a statement.
- `check_channel(channel, cutoff, verified)` in `scripts/economics_decision.py` returns `channel_qualified`, `reasons`, `qualification_digest` and `valid_until`, and is the only producer of `channel_qualified`. The value is true when the statement is verified, the two runs have different roots and operators and equal trace and outcome digests, the signer is no operator, and `valid_until` is later than the ledger cutoff. Otherwise it is false with `channel_not_attempted`, `channel_incomplete`, `channel_failed`, `channel_unverified`, `channel_runs_dependent`, `channel_runs_differ` or `channel_expired`. A malformed statement is refused.
- `channel_qualified` speaks about the channel and not about a remedy. No portability trial, complete or not, makes it true, and it never changes the outcome or a replication.
- `export_allowed` is true only when the outcome is `local_only` or `eligible_for_owner_review`, `channel_qualified` is true and `portability.state` is not `failed`. It means that this protocol has no objection. It is no grant. With `missing` or `incomplete` portability the finding can only be a nomination, and the transfer part enforces this from `portability.state`.
- The view has no clock. A consumer checks the expiry of the channel again when it uses the report.

**View.** `absolute_savings_view(request, verify)` in `scripts/golden_report.py` returns `economics_report`. The request has `plan`, `register_digest`, `calibration`, `ledger_input`, `exposure`, `outcomes`, `coverage` (`records` and `comparisons`), `history`, `replications`, `channel`, `audit`, `realized` (the entries of `realized_net`) and `recomputation`. The view calls `realized_net` with basis and unit of the plan. It passes an entry that `verify` does not accept with a null evidence digest. The result is `realized` in the report, unchanged. Without entries it has the reason `no_entries`. Realized net never changes the outcome. Imports of the new modules stay inside these functions.
- `economics_report` has `schema_version`, `kind`, `series_id`, `project_id`, `revision`, `stage`, `plan_digest`, `register_digest`, `input_digest`, `cutoff`, `basis`, `unit`, `populations`, `exposure_groups`, `ledger`, `estimate`, `planning` (`calibration`, `sizing`, `threshold`, `sensitivity` and `precision`), `safeguards`, `diagnostics`, `feedback`, `realized`, `channel` (`reasons`, `qualification_digest`, `valid_until`), `facts`, `outcome`, `reasons`, `failed_arms`, `adoption_scope`, `component`, `portability`, `export_allowed`, `broad_claim`, `denominators` and `exclusions`. `facts` is the complete input of `decide`.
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
- F9, adverse cases. `lower_volume` replaces the forecast. `added_maintenance` adds its cost to every candidate assignment. `cache_mix` replaces the weights in savings and noise. `rollback` adds its cost to the investment of the scenario only. Each case repeats F1 to F8 with the same indices. Every case must pass. A changed sign or a losing positive-weight cell sets `broad_claim` to `withheld`.
- F10, precision. The upper limit for k events in n independent units solves `P(X ≤ k | p) = α`, found by exact bisection to 2^-40 and rounded up to 12 decimals. The gate compares `P(X ≤ k | margin) ≤ α` exactly. With q precision safeguards α is `(1 − confidence)/q`. A comparative claim uses the upper limit of the candidate minus the lower limit of the control, each at α/2. Several events in one independent unit count once. The unit is the matched block.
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
- WE-8. A supported confirmatory plan with the single factor `effort:reviewer`, a qualified channel and no replication gives `local_only`, portability `missing` and `export_allowed` true. A running trial changes only the state to `incomplete`. A failed trial gives `failed` and `export_allowed` false. The same numbers in the stage single_factor give `inconclusive` with only `stage_not_confirmatory`, component `supported` and `export_allowed` false.
- WE-9. Realized net. Avoided costs of 10/3 and 5, a recurring cost of 2 and a one-time cost of 3 give credited 25/3, charged 5 and net 10/3. With an unknown recurring amount all three are null with `amount_unknown`.
- WE-10. Complete evidence, good savings and one critical failure. In the control arm it gives `failure` with only the control in `failed_arms`, in the candidate arm `failure` with only the candidate. As a replication the first is `incomplete` and the second `failed`.

**Verdict order**
1. `failure`: `hard_safeguard_loss`, `critical_failure`, or `no_accepted_results` in a required arm with complete evidence.
2. `inconclusive`: any incomplete, unknown or adverse fact. The closed list is `stage_not_confirmatory`, `evidence_incomplete`, `controls_failed`, `order_unbalanced`, `reading_modes_invalid`, `exposure_mismatch`, `interval_withheld`, `threshold_missing`, `savings_not_above_threshold`, `safeguard_worse`, `safeguard_unknown`, `autonomy_reduced`, `delay_limit_exceeded`, `delay_limit_missing`, `precision_unproven`, `sizing_exploratory`, `sensitivity_failed`, `sensitivity_missing`, `release_not_exact`, `holdout_used`, `contrast_not_admitted`, `obligations_unequal`, `cost_basis_unverified`, `recomputation_absent` and `recomputation_conflict`.
3. `local_only`: a supported result without a successful replication, with `replication_missing`, `replication_incomplete` or `replication_failed` from `portability.state`. One failed row prevents step 4 also beside a successful one. Every reason of steps 1 and 2 prevents this step, so `reasons` always has exactly this one code. A missing replication is the sole reason exactly when the outcome is `local_only` and `reasons` is `["replication_missing"]`. `replication_incomplete` means that a registered trial has no definite result. A withheld claim for the whole mix is not in `reasons` and is read from `broad_claim`. Excluded rows are listed in `portability.rows`.
4. `eligible_for_owner_review`: `portability.state` is `successful`. It is evidence and grants nothing.

**Speed.** A pure Python probe took 1.4 seconds for 200 simulations with 2000 nested draws of 20 blocks. A sizing request is refused with `work_limit` when the sum over affordable sizes of simulations × draws × blocks exceeds 200,000,000. Fixtures use at most 200 draws, and each suite has a target below 10 seconds.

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

T-01 | Frozen protocol and assignment register | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: scripts/economics_protocol.py, scripts/check-economics-protocol.py
  blocker: none
  notes:
  branch: feat/economics-trial-protocol
  base_branch: main
  base_commit: 8c4e8ba83a6c2330d5bfe30eeb41d0ab7a3dcdf3
  commits:
  pr: none

T-02 | Cost and acceptance ledger | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: scripts/economics_ledger.py, scripts/check-economics-ledger.py
  blocker: none
  notes:

T-03 | Weighted prices and block resampling | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: scripts/economics_statistics.py, scripts/check-economics-statistics.py
  blocker: none
  notes:

T-04 | Noise, sample size, threshold and precision | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: scripts/economics_planning.py, scripts/check-economics-planning.py
  blocker: none
  notes:

T-05 | Safeguards, stop rules and ordered verdict | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: scripts/economics_decision.py, scripts/check-economics-decision.py
  blocker: none
  notes:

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

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"bded2016625e07b6c28fc19838ad8cb1739ed0720dc63639d9a785f1ac87307e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"e7fc4cc57ccce071d04e9f38c03f0f350f428035f46afbfcebde7dfde676eb3d","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"1c02bbb464406de0cf8bcc3711910c69530260ab3cb55367ad6120d874ee8b15","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"5e650dfaceac08f8ad66abf1f3a7389f1147bffad277ad2780c578e8de618d5e","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"cb88c688aa0142ef422697635020efa67a3ddbccaa922e4d0109d9a23db96c0e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"53f624899e08e931aa865a88b775d0b616efee98786e800bb0b136f013aa9942","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"4a334cc09d62f2136808d6549aa83d49d70cbb6d2a7934e4f14f35b8f23e5a79","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"b0eea03170c7f664510e224714c1790a7f56e939387cbfdcc1d226413d6dbf81","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"95fcb5936ad4ca24380b7243b34b5bcb5c701ffc33d68c98721cff6f881bdc08","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"542551bb2ce403641c3e664e84c390edd7bfb00e3364f5adb511d1ec5601a120","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"51cacc0e80fbfe1f937ecfc5d6f103717a101bef6adb468412286e8faee7173d","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"7c1eb61ec8b08a153f9fd8f7cd9b2cb3da020a1e09b77d9da49f328d6e0e0526","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"4d85284257ad6465c81d67cc43ce1e3c87e8dbf6c946301816667b8b98698b9b","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"7b1099900ea4fa07f1f91895cecc04cec05d4018768631bb557e90d65ceea8a3","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}
