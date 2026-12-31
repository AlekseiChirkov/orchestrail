spec_path: .ai/specs/completed/055-independent-retrospective-review.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis
→ archived to state-archive.md

### Assumptions
- flow: full — gate: 1<fail> 2<fail> 3<fail> 4<pass>
- Which delivery interfaces are used → `validate_report` for the finished report, `validate_assignment` and `project_signals` for interrupted work, all unchanged. (source: `scripts/retro_delivery.py`, `scripts/usage_telemetry_outcomes.py`)
- Which observer interfaces are used → `Registry.snapshot()` and `Registry.proof()` only, and in the workflow text the commands `claim`, `start-effect`, `settle-effect`, `save-result` and `acknowledge`. (source: `scripts/retro_events.py`, `scripts/retro_observer.py`)
- Which economic interfaces are used → `delivery_expenses(envelope, report)` of the ledger for expense IDs, `frozen_digest` of the protocol for the plan, and `absolute_savings_view` with `validate_savings_view` for the recomputation. (source: Solution Design of 058-workflow-economics-pilot)
- Which coverage interfaces are used → `validate_coverage` and the rows of `expected` with `condition_result`, `reading`, `technical` and `procedural` of a finished record. (source: `scripts/obligation_coverage.py`)
- What was checked again after the merge of the economic protocol → the names in the tables of foreign records and verdicts, the subject of a report, the request builders and the end of the ordered unit list. (source: `scripts/economics_view.py`, `scripts/check-run-tests.py`)
- What must be recalculated on the merged base → the design basis, the digest of the plan contract and the inventory record. This task adds one workflow and 14 Python files to the counts that are then in the architecture overview. On the present base this gives 48 workflows and 235 Python files. (source: orchestrator brief)
- When may code start → now. All predecessors are merged. T-07 starts after T-01 to T-06 and T-08 after T-07. (source: delivered modules, orchestrator brief)
- What does a stated loss without verified evidence give → options: (a) an escalation and the reason `candidate_loss_stated`, while the conclusion stays `missing_data`, (b) a refuted trial, which would rest on unverified records. Option (a), recommended option applied under the owner's delegation.
- When is a trial confirmed → options: (a) by a fixed table over the checked economic report, which allows the reason that a single trial is not confirmatory, (b) only with the outcome `local_only` or better, which no trial with one factor can reach. Option (a), recommended option applied under the owner's delegation. The conclusion stays conditional.
- Who verifies the evidence of a recomputation → options: (a) a verifier that the caller supplies, and the command has none and stays at `missing_data`, (b) a digest comparison in the command, which would prove equal bytes only. Option (a), recommended option applied under the owner's delegation.
- When do heavy checks run → once after all leaves. Leaves run their quick suite and report the others as not run. (source: user)
- Where are checks registered → seven standalone suites, registered together by the last leaf. Until then `scripts/check-run-tests.py` reports them as unregistered, which is expected. (source: `.ai/principles/coding.md`, frozen validator inventory)
- Is a new workflow in scope → yes, the specification names `workflows/retro-review.md`. The generic loop of the validator then reports one more result line. Its source and frozen inventory do not change. (source: specification Contracts, `scripts/validate-contracts.sh`)
- Does the review apply to depth 1 → yes. The critic checks cost and quality, and no draft exists. (source: AC-01)
- What does a verified closure with an open parent get → the ordinary depth, marked provisional and without a positive conclusion. (source: specification Contracts)
- Which work is never reviewed → reports, summaries, drafts and decisions of this review. A later closed implementation is a new event that may link to its forecast. (source: specification Edge Cases, REQ-12)
- How are unknown facts rated → an unknown fact never lowers a depth and never proves that all is well. It gives at least depth 2 and a named gap, and a higher row still applies. (source: REQ-02, specification Contracts)
- What counts as a critical fact → any confirmed or indicated critical risk. An indication is enough, because escalation is only a warning. (source: specification Residual risk controls)
- Where are the ordered records kept → options: (a) one chain of immutable files, where each file names the digest of its predecessor, (b) one replaced registry file as for finalization events, which shows only the latest state and no order, (c) a table in the event registry, which changes a foreign format. Option (a), recommended option applied under the owner's delegation.
- Does the review write to the event registry → options: (a) no, the operator uses the existing observer commands for claim, result and acknowledgement, (b) yes, which couples two stores and needs an order between them. Option (a), recommended option applied under the owner's delegation. A trial is held by its own register, so a new lease cannot restart it.
- How is an escalation delivered → options: (a) a local warning as first output and an own exit code, (b) a message to an outside channel, which needs a new authority. Option (a), recommended option applied under the owner's delegation. The policy may name an approved route, and the workflow hands the text to the owner.
- Does an unresolved import conflict stop one trial or all → options: (a) all new reservations of the project, because the true spent amount is unknown, (b) only the same ID, which can overspend the shared budget. Option (a), recommended option applied under the owner's delegation.
- How is a missing required obligation rated → options: (a) a failed or missing proof in a finished after check means a lost safeguard, while inconclusive, stale, conflicting and pending mean unknown, (b) everything unknown, which hides a skipped review. Option (a), recommended option applied under the owner's delegation.
- How does the coordinator recompute an experiment → options: (a) with the economic view, which already owns prices, intervals and safeguards, (b) with an own formula, which can differ. Option (a), recommended option applied under the owner's delegation.
- Which trial states apply here and in the later decision registry → one common table: a started trial is never released, an unresolved one keeps its full hold and takes no expenses, a trial where nothing ran after an unknown state is settled with an empty list and evidence, and a released ID stays known. Where the two designs differed, the stricter rule applies. (source: orchestrator correction, Solution Design of 057-improvement-decision-registry)
- How do more than two copies, an overrun and a shared expense end → all copies stay and one is confirmed with evidence, an overrun needs an accepted debt in a new budget revision, and only the paying trial counts a shared expense while the other names it. (source: orchestrator decision)
- Does an accepted debt also allow a start above the limit → options: (a) no, a start needs spent plus held within the limit, (b) yes, because its hold was admitted earlier. Option (a), the stricter one, applied under the owner's delegation.
- May a trial without a complete result be settled → options: (a) yes, for its costs only and without any support for a conclusion, (b) no, which would hold its budget forever. Option (a), recommended option applied under the owner's delegation.
- How is a grant proven offline → options: (a) a document bound by digest and checked for trial, plan, operator, cap and expiry, (b) a signed envelope, which adds a key procedure to an offline helper. Option (a), recommended option applied under the owner's delegation, as in the economic protocol. It does not prove who wrote the document.
- How is the interval of an audit bounded → options: (a) by UTC times from the journal, start included and end excluded, (b) by a count of judgments. Option (a), recommended option applied under the owner's delegation, because the specification speaks of an interval and the journal keeps its times in order.
- What does an incomplete audit report → counts, but an unknown miss rate with a reason. (source: specification Residual risk controls)
- Which steps need separate approval → a live critic session, any experiment or model call, use of real delivery, coverage or event records, an outside escalation route, deployment and publication. None is part of acceptance. (source: specification Notes)

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08, T-09, T-10, T-11, T-12

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. The order of steps is the core of the specification, so it is a property of the storage and not of a field. All names below are exact.

**Common rules**
- Records are canonical JSON with `schema_version` 1 and `kind`. Unknown fields and versions are refused. IDs are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339 and amounts are canonical decimal strings with `basis` and `unit`. An unknown observation is `{value: null, reason}`. Digests are lowercase SHA-256 from `usage_telemetry_contract.content_id`.
- Amounts are compared exactly. Every refusal has a fixed reason code. Pure parts open no file and read no clock.
- Input: a reader checks the type of each container and key before use, and it validates before it copies, sorts or hashes. Invalid input raises only `ValueError`, whose message contains no unchecked value. The operations turn it into a result with exit code 2.
- Unknown is never zero, absent or permission. Only the value `True` counts as an answer of a verifier, and any other value or type is no proof. An exception of a verifier goes to the caller, which treats the evidence as unavailable.
- A result shares no mutable part with its input. Reasons and rows are sorted, so that they do not depend on the order of the input.
- Each finished record has a check that derives its status, reasons and counts again from its own parts. What it cannot derive is a statement, and the docstring of the check names it.
- No path check raises to the caller of an operation. `delivery_locks.Blocked` is no `ValueError`, so it is caught by name together with `OSError`.
- The key of a decision is event ID, input revision, finding ID and hypothesis revision. A new revision names its predecessor and never changes it.

**Order and proof.** A step is proven to be earlier when its journal number is lower and the later record contains its digest, directly or through the chain.

| Order | Proof | What a local record cannot prove |
|---|---|---|
| Cohort, noise, budget and stop rule before the outcome | `intake` names the digest of a cohort record with a lower number | That nobody knew the outcome before the cohort was written |
| First assessment of the critic before the draft | The digest of the draft is fixed in `intake`. `disclose` is the only operation that returns the draft, and it needs a seal with a lower number for the same packet digest. | That the critic did not see the draft elsewhere, or that critic and author are different persons |
| First judgment kept through the rebuttal | A rebuttal is a new record with the seal digest. A second seal for the same key and input revision is a conflict. | Nothing beyond the limits of the journal |
| Forecast and rejection condition before the experiment | The trial ID contains the digest of the hypothesis with both. The reservation needs the hypothesis record, the start needs the reservation and the result needs the start. | That no secret run took place before the reservation |
| Sample before its results | The audit plan has a lower number than every judgment of its interval. The draw is calculated from the plan and the stored judgments, and every reassessment needs the draw. | That the planner had no idea of the coming judgments |

The owner of the files can write a complete new chain, remove the last records or set the clock. Every operation therefore returns the head digest and accepts an expected head. The digest of a decision is also saved as the result of its event. A copy of the head outside this directory makes a later rewrite visible. The records say so and claim no more.

**Journal.** A private directory with mode 0700 and files `00000001.json`, `00000002.json` and so on with mode 0600. `journal_record` has `sequence`, `previous` (digest of the exact bytes of the previous file or null), `record_kind`, `key`, `revision`, `recorded_at` and `body`. `Journal(directory)` offers `records()`, `head()` and `append(record_kind, key, revision, body, now, expected_head)`. Results: `appended`, `unchanged`, `conflict`, `stale_revision`, `stale_head`, `clock_earlier`, and the refusal `journal_damaged`. Installing the next number without replacement decides between concurrent writers, so no lock is held. A record is at most 1 MiB.
- Storage uses `delivery_locks.check_directory` and `open_private`, `atomic_filesystem.open_publication_file(directory, "journal")` and `install_publication_file`, which raises `FileExistsError` for a taken number, and `delivery_state.sync_directory`. The log stores are recognized by the helpers of `scripts/retro_delivery_report.py` that `scripts/retro_events.py` also uses.
- A crash can leave a staging file `.journal-<32 lowercase hex digits>.tmp`. An empty private regular file with exactly such a name is ignored, is never read as a record and is never deleted by the journal. Every other foreign name gives `journal_damaged`.
- An unsafe or unreadable directory gives the refusal `journal_unavailable`, also when a path check raises `Blocked` or `OSError`. On macOS a directory with an extended access list is refused by the existing check.

**Review input.** `review_cohort` has `cohort_id`, `revision`, `metric`, `unit`, `direction` (lower or higher), `members`, `reference`, `range` (two values), `noise`, `budget`, `stop_rule` and `frozen_at`. The range contains the reference and lies inside reference ± noise. `review_input` is the proposed review/v1 record with `project_id`, `subject`, `input_revision`, `predecessor`, `cohort_digest`, `report_digest`, `evidence`, `safeguards`, `expenses`, `observations`, `draft_digest` and `policy_digest`.
- `subject`: `kind` (closure or signal), `event_id`, `version`, `task_id`, `closure` (verified, unverified or unknown), `delivery` (not_managed, provisional, complete, abandoned or unknown), `parent` (none, open, closed or unknown) and `evidence_digest`.
- `evidence`: `state` (complete, incomplete or unknown) and `gaps`. Safeguard: `safeguard_id`, `mandatory`, `state` (met, lost, unknown or not_applicable) and `evidence_digest`. Expense: `expense_id`, `costs` and `source_digest`.
- Observation: `finding_id`, `nature` (saving, success, problem or claim), `metric`, `value`, `depends_on` (safeguard IDs), the facts `critical`, `broad`, `mechanism` and `uncertainty` with yes, no or unknown, `inputs` (task input digests) and `evidence_digests`.

**Position.** Unknown without a value, reference, range or noise. `in_range` for low ≤ value ≤ high. Otherwise `within_noise` for |value − reference| ≤ noise, else `beyond`. Both tails are treated equally.

**Depth table.** The first matching row applies. A dash means any value, unknown included.

| Row | Closure | Critical | Broad | Position | Mechanism | Evidence | Uncertainty | Depth | Reason |
|---|---|---|---|---|---|---|---|---|---|
| D1 | unverified, unknown | yes | — | — | — | — | — | 5 | `critical_before_closure` |
| D2 | unverified, unknown | no, unknown | — | — | — | — | — | 2 | `provisional_signal` |
| D3 | verified | yes | — | — | — | — | — | 5 | `critical_risk` |
| D4 | verified | no, unknown | yes | — | — | — | — | 4 | `broad_claim` |
| D5 | verified | no, unknown | no, unknown | beyond | yes | — | — | 3 | `plausible_departure` |
| D6 | verified | no | no | in_range | — | complete | no | 1 | `ordinary_result` |
| D7 | verified | every other combination of the rows above | | | | | | 2 | first of `baseline_missing`, `mechanism_missing`, `evidence_incomplete`, `critical_unknown`, `broad_unknown`, `competing_explanation`, `inside_noise` |

- The reasons of D7 mean in this order: position unknown, beyond without a plausible mechanism, evidence not complete, critical unknown, broad unknown, uncertainty not no, and within noise. All that apply are listed as gaps, at every depth.
- The seven facts have 2916 combinations. A probe with an independent formulation (the highest applicable depth) gave equal results: depth 1 in 3, 2 in 1689, 3 in 36, 4 in 216 and 5 in 972 combinations.
- `critical` is yes when any critical indication exists or a mandatory safeguard on which the observation depends is lost. A lost mandatory safeguard always gives a finding of its own. `broad` is yes for a claim of generality or for at least two signals with different task inputs.
- Actions: 1 `verify_with_critic` without a draft, 2 `find_baseline_and_rivals`, 3 `isolated_trial`, 4 `generality_test`, 5 `escalate`.
- Three separate results: the depth, `trial` and `positive_allowed`. `trial` is `eligible` at depth 3 and 4 with a verified closure, complete evidence and critical no, `safe_only` at depth 5 with a verified closure and complete evidence, otherwise `none`. None of them is a permission. `positive_allowed` needs a verified closure, the delivery `not_managed` or `complete`, a parent that is `closed` or `none`, complete evidence and no critical fact. `provisional` is true in every other state of closure, delivery or parent.
- The event result has the highest depth, `findings` for depths 2 to 5 and `ordinary` as a count. With depth 1 only, the status is `no_signal` and `findings` is empty.

**Notices.** `review_notice` has `notice_id`, `project_id`, `root_assignment`, `finding_id`, `evidence_revision`, `evidence_digest`, `critical`, `duty` (null or `kind` event, role or critic with `duty_id`) and `references`. `route_notices(notices, jobs)` returns `routes`, `references`, `coalesced` and `conflicts`. Routes come in the order escalations, required duties, provisional jobs. The key of a provisional job is project, root assignment, finding ID and evidence revision. A hundred equal notices give one job with a count of 100. A duty is never joined with another duty or a job. Other evidence under the same key gives `reconciliation_required`, and a critical one still escalates first. The top-level `references` are `{project_id, reference}`, because names belong to their project. `conflicts` has the reasons `root_missing` for every notice without a root, `reconciliation_required` and `critical_unknown`. Only the first two block a job.

**Assessment.** `facts_packet(review_input, cohort)` checks the cohort against `cohort_digest`, gives null bounds with the gap `cohort_missing` for a null cohort, and contains only the metric values, cohort bounds, criteria, safeguard states, gaps, expense totals and `withheld` with the names of the removed fields. It is built from an allowed list. `critic_seal` has `packet_digest`, `critic` (`worker_id`, `session_digest`), `exposure`, `judgment` and `objection`. `review_hypothesis` has `hypothesis_id`, `revision`, `seal_digest`, `mechanism`, `factor`, `forecast`, `rejection_condition`, `safeguards`, `rival`, `tests` (each with `test_id`, `cost` and the predictions of author and rival), `cap`, `remaining_trials`, `stop_rule`, `checks` and `evidence_digests`. Its digest covers only `mechanism`, `factor`, `forecast`, `rejection_condition`, `safeguards`, `rival`, `tests` and `stop_rule`. New evidence, a new name or another cap therefore does not make a new trial. The selected test is the cheapest one with different predictions, then the lowest test ID. A gap or unknown reason that is no lowercase code becomes `unnamed_gap` or `unnamed_reason`, and `withheld` names its place. The caller lists every trial of the finding with inputs and state. Tasks and holdout families of every other unreleased trial count as used. `mandatory_safeguard_lost`, `safeguard_unproven` and `verdict_rejected` are named in every status, an unproven mandatory safeguard permits no positive conclusion, empty evidence lists give `evidence_missing`, and the gaps of refused replications stay visible beside a positive status.

**Conclusion table.** The first matching row applies.

| Row | Condition | Status |
|---|---|---|
| C1 | Depth 1 | `no_signal` |
| C2 | A saving or success depends on a lost mandatory safeguard | `refuted` with `mandatory_safeguard_lost` |
| C3 | A trial is reserved, started, unresolved or conflicted, or depth 5 without a reproduced earliest cause | `unresolved_investigation` |
| C4 | A complete result with the recomputed verdict `rejected` for a proposed remedy | `ineffective_remedy` |
| C5 | A complete result with the recomputed verdict `rejected` otherwise | `refuted` |
| C6 | Problem with a reproduced earliest cause | `local_problem` |
| C7 | Closure not verified, provisional, evidence not complete, critic missing, recomputation missing, different or `undecided`, or no trial settled with a complete result | `missing_data` |
| C8 | Verdict `confirmed`, untouched task and authorized second project, claim across projects | `supported_candidate` |
| C9 | Verdict `confirmed` on an independent untouched task | `replicated_practice` |
| C10 | Verdict `confirmed` on the original task only | `conditional_success` |

`check_generality(first, other, across_projects)` compares the `subject` of two confirmed trials for the rows C8 and C9 with the codes of the economic protocol: `candidate_differs`, `comparison_differs`, `cells_unsupported` (a cell of the first is missing in the other), `evidence_shared` (a common ID in `evidence_ids`) and `holdout_used` (equal `holdout_family`, or the family of one in `earlier_families` of the other, except that the other may name the family of the first). Across projects `project_not_independent` applies as well, for an equal `project_id` or `authority_digest`. Another `control_digest` is allowed and is listed as the gap `control_differs`. Any reason, or `broad` false in one of the two trials (`claim_not_broad`), leaves the conclusion at the next lower row.

`verification` is `verified` with a valid seal and `unverified` without one. C8 to C10 are the only positive conclusions and also need `positive_allowed`, otherwise C7 applies. A conclusion is evidence and grants nothing.

**Trials.** `trial_plan` has `hypothesis_digest`, `cohort_digest`, `variants` (`control` and `candidate` with `settings`, `input_digest` and `copy_id`), `isolation_digest`, `factor`, `criterion`, `cap`, `stop_rule` and `tasks`. `criterion` holds the rejection condition and `frozen_digest`, the value of `economics_protocol.frozen_digest` for the plan of the economic request. A later change of the frozen plan is therefore another trial. The variants digest inside the trial ID covers `settings` and `input_digest` of control and candidate and not `copy_id`, so the same experiment on fresh copies is the same trial. The plan digest covers the whole plan. The trial ID is `content_id` of the list of the four digests hypothesis, cohort, variants and criterion in this order. For the digests a…a, b…b, c…c and d…d (64 characters each) it is `7d6bf90d1447493537f0cfac293327fb4694a05da359f3ca2538c4637fc6bef3`. A grant has `grant_id`, `trial_id`, `plan_digest`, `operator`, `cap`, `safe_case` and `expires_at`.
- A register row has `trial_id`, `plan_digest`, `state`, `cap`, `held`, `spent`, `expense_ids`, `shared_expenses`, `outcome_digest` and `origin`. `expense_ids` holds the expenses this trial pays, and `shared_expenses` holds references `{expense_id, paid_by}` to expenses that another trial pays, both sorted and empty until the settlement. The three amounts are `{amount, basis, unit}` in the basis of the budget. The row digest covers all fields without `origin`. `outcome_digest` is the digest of the record that ended or stopped the trial: release, unresolved note or settlement. It is null in the states reserved and started.
- Admission: spent plus held plus the new cap may not exceed the limit, and the count of rows that are not released must be below `max_trials`. With `max_trials` 0 the register admits and starts nothing, for example before the later decision registry takes over.
- `trial_budget` has `revision`, `limit`, `basis`, `unit`, `max_trials` and `accepted_debts`, a list of `{trial_id, debt, evidence_digest}` with one entry at most for each trial. `debt` is `{amount, basis, unit}`.
- The debt of a trial is spent minus cap when positive. It is open until the current budget has an entry with this trial ID, exactly this amount and evidence. Any open debt refuses every admission and start with `budget_debt`. Another amount, higher or lower, does not accept it, and a debt that changes later or an entry that a later revision drops is open again. Time, a later saving or a higher limit clears no debt.
- An accepted debt stays in `spent` in full, so the acceptance makes no room. A start needs spent plus held within the limit, otherwise it gives `budget_exhausted`. Only a higher limit from the owner makes room.
- Only the owner changes the budget, and each change has a higher revision. The same revision with other content gives `budget_revision_conflict` and a lower one gives `stale_revision`.

The state table is complete. An equal repeated call is `unchanged`. Every other change is `withheld`. Both leave the row as it is.

| From | To | Function | Condition | Hold and spent amount |
|---|---|---|---|---|
| — | `reserved` | `admit_trial` | Eligible and current signal, plan, grant, budget and count | Hold is the full cap |
| `reserved` | `started` | `start_trial` | Current grant, recorded before any work begins | Unchanged |
| `reserved` | `released` | `release_trial` | Proof that nothing started | Hold becomes zero, spent stays zero |
| `reserved`, `started` | `unresolved` | `mark_unresolved` | A reason, no expenses | Unchanged, the full cap stays held |
| `started`, `unresolved` | `settled` | `settle_trial` | Evidence for the complete list of expenses, which may be empty | The proven amount moves to spent once, the rest is freed, an excess is debt |
| every state | `conflicted` | `import_rows` | Another row digest for the same ID | Spent is the largest spent amount of all known copies, spent plus held is the largest sum |
| `conflicted` | state of the confirmed copy | `reconcile_trial` | Digest of one of all known copies and evidence, and no other known copy has a larger spent amount. A reserved or released copy is refused with `trial_started` beside one that is started, unresolved, settled or conflicted, and a copy whose expense another trial pays with `expense_known` | As in the confirmed copy |

- Pure functions, each on the stored rows and without a file or clock. Each returns `{status, reasons, row, debt}` with status `done`, `unchanged` or `withheld`, and the caller stores the row.
  - `trial_id(hypothesis_digest, cohort_digest, variants_digest, criterion_digest)`
  - `admit_trial(rows, *, budget, plan, signal, grant, roles, now)`, where `signal` has `trial` (eligible, safe_only or none), `current` and `evidence_digest`
  - `start_trial(rows, *, budget, trial_id, grant, roles, now)`
  - `release_trial(rows, *, trial_id, proof_digest, reason)`
  - `mark_unresolved(rows, *, trial_id, reason, evidence_digest=None, expenses=())`
  - `settle_trial(rows, *, trial_id, experiment, expenses, shared_expenses, evidence_digest, reason)`
  - `reconcile_trial(rows, *, copies, trial_id, row_digest, evidence_digest)`
  - `import_rows(rows, foreign, *, copies, origin)`, which returns `{status, reasons, rows, copies}`, and `export_rows(rows)`, which returns the rows sorted by trial ID
  - `check_result(plan, result, recompute, *, grant, roles)`, where a result without the matching grant (`grant_missing`, `grant_mismatch`) or from an operator who is not separate (`operator_not_separate`) is incomplete, which returns `{complete, reasons, recomputation_digest, verdict, subject, broad, stated_losses}`. `recompute(request)` is supplied by the caller and returns `{report_digest, frozen_digest, verdict, reasons, subject, broad, stated_losses}` or raises `ValueError`. The last three values pass through unchanged. The verdict is `confirmed`, `rejected` or `undecided`. Another `frozen_digest` than in the criterion gives `plan_mismatch`, another `report_digest` than `reported_digest` gives `recomputation_conflict`, and both set the verdict to `undecided`. This part does not import the economic modules
- Release: only a reserved trial, only with proof. A started trial is never released, also when nothing ran. A released ID stays in the register and is never admitted again.
- Unresolved: used when it is not known whether a trial began or how it ended. Expenses are refused with `expenses_not_allowed` and are named once at the settlement. A timeout, an expired grant or a restart changes no state by itself, and the trial stays blocked with its full hold in any case.
- Settlement without a complete result: `experiment` is `{value: null, reason}` with `nothing_ran`, `stopped`, `result_lost` or `result_incomplete`, and `reason` repeats it. With a result the value is the `experiment_result`, and its expenses and shared references must equal the settled ones. Both ways need `evidence_digest`, which proves that the list of expenses is complete. An unknown amount keeps the trial unresolved with `expense_unknown`. Nothing ran after an unknown state means an empty list with that evidence. The settlement is final, so a later result needs a new trial.
- Shared expense: exactly one trial pays an expense, lists its ID and counts it. Another trial that used it names `{expense_id, paid_by}`, which counts nothing. The reference is accepted only if the row of `paid_by` is known, is not conflicted and has the ID in its `expense_ids`. Otherwise the settlement is withheld with `payer_unknown` and the full hold stays. The paying trial is therefore settled first. When two trials share several expenses, one of them pays all of these, so that neither waits for the other. A reference to the trial itself, to another reference or to an ID that the same row pays is refused.
- `import_rows` checks references and paid IDs over the known and the foreign rows together. A reference without its payer gives `payer_unknown`, an ID paid by two trials gives `expense_known`, and then the whole import changes nothing. A payer that is conflicted keeps an existing reference valid while one of its copies lists the ID.
- A trial settled without a complete result only accounts for its costs. It confirms and refutes nothing, and the conclusion is `missing_data`.
- Work begins only after `start_trial` returned `done` and the record is stored, never after `unchanged`. A lost answer leaves the trial reserved without permission to begin, or started.
- Release, the unresolved state, settlement, import and reconciliation need no current grant, because they add no exposure.
- An equal repeated call returns `unchanged`. A different second settlement or a release of a finished trial returns `trial_closed`.
- Refusals: `duplicate_trial`, `trial_unknown`, `trial_not_started`, `trial_started`, `trial_unresolved`, `trial_closed`, `trial_conflict`, `proof_missing`, `evidence_missing`, `expenses_not_allowed`, `expense_unknown`, `expense_known`, `expense_mismatch`, `payer_unknown`, `spent_would_fall`, `trial_not_conflicted`, `budget_exhausted`, `trials_exhausted`, `budget_debt`, `budget_revision_conflict`, `stale_revision`, `signal_vanished`, `not_eligible`, `safe_case_missing`, `grant_missing`, `grant_mismatch`, `grant_expired`, `operator_not_separate`, `factor_not_single`, `copies_not_isolated`, `basis_mismatch`, `plan_mismatch`, `recomputation_conflict`.
- One conflicted row stops every new admission and start of the project. Settlement, release and the unresolved state of other trials still work.
- Copies: `copies` is the list of all known copies `{trial_id, row_digest, row}`. The first conflict adds the current row and the foreign one, and each further differing copy is added. None is ever removed. `reconcile_trial` names one digest among all of them. It refuses an unknown digest with `trial_unknown`, a row without a conflict with `trial_not_conflicted`, missing evidence with `evidence_missing` and a copy below the spent amount of any other with `spent_would_fall`. A copy without an ID that another trial refers to gives `payer_unknown`, and a corrected copy can then be imported.
- A copy with a known digest changes nothing when it arrives again, also after the confirmed row has moved on. A new differing copy opens the conflict again, and the then current row joins the copies.
- `experiment_result` has `trial_id`, `operator`, `settings`, `commands`, `sample`, `outcomes`, `expenses`, `shared_expenses`, `request` for the economic view and `reported_digest`.

**Audit.** `audit_plan` has `audit_id`, `depths` (1 and 2), `start`, `end`, `seed`, `sample_size`, `budget` and `frozen_at`. The judgment ID is the digest of event ID, input revision and finding ID, and an ordinary event uses the finding ID `event`. Draw k from 1: the index is the first 8 bytes, big-endian, of SHA-256 of the ASCII text `<seed>:audit:<audit_id>:<k>`, modulo the number of remaining IDs in ascending order. The drawn ID leaves the list. Example: seed 7, audit `audit-1`, IDs j-a to j-e and size 2 give the indices 3 of 5 and 0 of 4, thus j-d and j-a. Three IDs with size 3 give the indices 1, 0, 0. `audit_report` has `eligible`, `audited`, `missed`, `missed_critical`, `unresolved`, `miss_rate`, `cost_by_depth` and `expense_ids`. The rate is a reduced fraction or null with `audit_missing`, `audit_incomplete`, `plan_too_late`, `audit_budget_exhausted` or `no_eligible`. A case stays open while any answer for it is deeper than its confirmed depth. It is settled when the deeper answer is withdrawn, or when it is confirmed and every confirmed answer of another depth is withdrawn. Only the latest input revision of an event inside the interval counts. The caller passes judgments of one project, every answer that was not withdrawn, and after a refused expense an empty expense list to get the escalations. An amount has at most 512 characters.

**Summary.** `review_scope` has `scope_id`, `inventory`, `inventory_digest`, `closures`, `acceptance`, `managed` and `receipts`. `summarize(scope, decisions, expenses, previous)` returns `withheld` with reasons or `issued` with `review_summary`: `revision`, `predecessor`, `tasks`, `observations`, `conclusions`, `accepted`, `reopened`, `totals`, `conflicts`, `gaps` and `cause`. `review_summary` also has `scope_id`. An expense in `totals` is `{expense_id, value, counted, reason}`, where `counted` is the amount counted last. Another amount than this one is a conflict until every copy of a later call has it again. The previous summary is a known copy of everything that it states, so a changed or missing closure version, correction, judgment or expense withholds. Only the latest closure of a task counts, and an unverified one withholds with `closure_unverified`. The last judgment of each finding in the latest input revision has to be verified and of a verified closure. A replaced or provisional earlier one is history. A judgment without a task name says nothing about the task. The exact shapes are in the T-05 block.

**Operations.** `review_policy` has `policy_id`, `revision`, `enabled`, `project_id`, `journal`, `registry`, `roles`, `trial_budget`, `escalation`, `retention` and `follow_up_days`. Operations: `record_cohort`, `scan`, `intake`, `route`, `seal`, `disclose`, `propose`, `rebut`, `reserve_trial`, `start_trial`, `release_trial`, `settle_trial`, `reconcile_trial`, `import_trials`, `export_trials`, `conclude`, `summarize`, `freeze_audit`, `draw_audit`, `record_audit`, `audit_report`, `reconcile` and `status`. Each returns `{status, reasons, result, escalations, head}`. `head` is `{value, reason}`, so an unknown head never looks like an empty journal. The operations live in `scripts/retro_review.py`. Policy, foreign readers, `recompute`, the folded journal, guards and commit live in `scripts/retro_review_records.py`, which was split off during the implementation because one module would have had about 1,570 lines. A finding has one decision for each input revision and hypothesis revision. A later replication needs a new hypothesis revision, and the earlier trials of the finding still count there. The order guards refuse with `cohort_not_frozen`, `seal_missing`, `seal_exists`, `disclosure_missing`, `hypothesis_missing`, `reservation_missing`, `draw_missing` and `plan_too_late`.
- The first use of a budget revision writes one `trial_budget` record before the trial record, so that every acceptance of a debt stays visible. `status` lists open and accepted debts.
- `settle_trial` takes `outcome` (settled or unresolved) and calls `settle_trial` or `mark_unresolved` of the trial part. Each trial operation writes one record of its own kind with the changed row and the exact release, note or settlement. `export_trials` returns the rows, and the `head` of its answer is the head of the journal for the takeover by a later register. The order of a takeover is fixed: the owner first sets `max_trials` to 0, then makes the final export, then the later register imports it. Otherwise a reserved trial could still start here after the export. From then on only the later register changes trials. `export_trials` and the import of a copy that the later register settled also work with `max_trials` 0, so a review can still conclude such a trial.
- `review_decision` has the decision key, `subject`, `depth`, `trial`, `reason`, `gaps`, `action`, `status`, `verification`, `positive_allowed`, `provisional`, `cohort_digest`, `seal_digest`, `objection`, `alternatives`, `trial_ids`, `outcome_digests`, `recomputation_digest`, `cap`, `remaining_trials`, `stop_rule`, `expense_ids`, `forecast_link`, `follow_up_by`, `coverage`, `duration_ms` and `predecessor`. The later consumers read this record and the exported trial rows, and nothing else.
- Readers, one group for each foreign record. They import the foreign module inside the function, change nothing there and return new values. A missing module, an unknown version, `ValueError`, `OSError` or `Blocked` gives an unavailable fact with a reason, and the operation returns `inconclusive`.

**Reopened findings.** These rules hold beside the operations above.
- A decision holds as long as every trial that it has seen is unchanged. Only the start of a reserved trial changes nothing. `undecided_results` names every other case with `result_not_decided`, `trial_conflicted`, `result_replaced` or `trial_changed`, the state of the trial and its stated losses.
- Losses are read in one place from every saved settlement of the finding. A stated loss of the candidate is warned at its settlement, at each conclusion and by `status`, `scan` and `summarize` until a decision names it.
- Amended after the review of the whole specification. `summarize` also refuses a task with `input_not_decided` (an undecided finding of the latest input), `audit_miss_confirmed` and `review_missing` (a notice linked after its review). An event keeps the first task that a decision named, and `moved_tasks` shows another link. `unassigned` lists taken events without a single task. `draw_audit` and `record_audit` use the role check of `seal`. After `conclude` without a critic `seal` gives `decision_exists`.
- `reserve_trial` enforces the budget of the cohort (`cohort_budget_exhausted`, also at `start_trial`) and `remaining_trials` (`hypothesis_trials_exhausted`), the smallest rest over all statements about the same hypothesis. An accepted imported trial is counted and never refused.
- `decision(event_id, finding_id, input_revision, hypothesis_revision)` reads the saved decisions of an event. Each row has `is_present` (true, false or null), `reasons`, the record and its digest. The decision rows of `status` also have `task_id`, `version`, `provisional`, `positive_allowed` and `gaps`.
- The packet of the critic names the metric of the cohort bounds, and each observation has the `gap` of the depth table.
- The latest input is decided. If a trial opens a finding again that this input does not name, the last input that names it is decided instead. The last hypothesis is accepted once more as the next revision without a look at the budget, and only its revision and its seal may differ. It is judged by the nature of the input for which it was last accepted. This gives no new reservation, but a trial that is already reserved can start again within its own hold and with a checked grant.
- A summary is withheld while a success has an open conflict, a replaced result, a stated loss or an earlier input whose successor has no decision (`input_not_decided`).
- An authorization that differs from the authority of the evidence is the same as none.
- An unknown holdout family of any other unreleased trial blocks `replicated_practice` and `supported_candidate`.
- A record is saved only behind the head that its guards have read. After `unchanged` or `stale_head` the operation starts again from a new reading and compares a stated expected head there.
- `reserve_trial` also takes a row that another register has reserved and that is still `reserved` here. It checks everything as for an own trial and saves the reservation record without a new hold. Only then can the later result be judged. The start stays with the other register.
- The operations are cut into `retro_review.py`, `retro_review_records.py` and `retro_review_results.py`. Imports go to the records and never back.

**Foreign records.** The names below exist in the delivered modules. The economic names were compared with the merged protocol.

| Reader | Source | Use |
|---|---|---|
| `read_closures(directory, project_id)` | `retro_events.Registry(directory, project_id=project_id).snapshot()` | Only the status `unchanged` has `registry`. `registry_damaged`, `registry_unmapped` and `unsupported_version` are unavailable. The rows are `registry.events[].versions[]` with `version`, `state`, `proof_digest`, `finish_revision`, `closure_id`, `mode`, `delivery_status`, `parent_status` and `cost_status` |
| `read_triage(directory, project_id)` | `registry.triage[]` of the same snapshot | `key` with `project_id`, `result_id`, `attempt`, `revision` and `kind`, then `state`, `signal_digest` (null for an interruption) and `observed_at` |
| `read_corrections(directory, project_id, proof_digest)` | `Registry.proof(proof_digest)` | `corrections[]` with the decision `defect` or `reopened`, for reopened results and later defects |
| `read_report(envelope, report)` | `retro_delivery.validate_report(report)` and `economics_ledger.delivery_expenses(envelope, report)` | Status, gaps, totals and coverage from the report. The report has no expense IDs, so `expenses`, `flags` and `complete` come from the `delivery_expense_set`, which also needs the envelope and refuses a report of another envelope |
| `read_interrupted(records)` | `usage_telemetry_outcomes.validate_assignment` and `project_signals(signals, assignments=, inventory=, watermarks=, captures=, expenses=)` | `coverage`, `spend`, `gaps`, `missing_attempt_ids` and `accepted_count`, which is always 0 |
| `read_coverage(record)` | `obligation_coverage.validate_coverage(record)`, which returns nothing and raises `ValueError` | `check`, `decision`, `expected`, `conflicting`, `stale`, `pending` and `gaps` |
| `recompute(request, verify)` | `golden_report.absolute_savings_view(request, verify)`, which builds and checks the `economics_report` | The verdict of the table below, `subject` from `facts.subject`, `broad` and `stated_losses` |

- The snapshot contains the tokens of open leases. A reader copies only the named fields. No token reaches a record, a result, a message or an error text.
- `read_closures` returns every version with its state. `scan` does not list a version with the state `superseded`. The scope of a summary lists it as an older version with its own proof digest, because a summary needs every version that a judgment or an earlier summary names. A version that `registry.reconciliation[]` names by `event_id`, `generation` and `version` has the closure `unknown` until the observer has settled it. `parent_status` null means `none` for the mode `standalone` and `unknown` for `managed`.
- A registry with the clock state `uncertain` is still read, and the subject is marked provisional.
- A `task_id` of the registry can be any text. A value that is no identifier of the shared contract gives the gap `task_unidentified` and is not repeated in a message.
- Safeguard from coverage: only a finished record with `check` `after` counts, and another one gives `unknown`. For each row of `expected` the state is `unknown` when `condition_result` is `unknown`, `lost` when `technical` or `procedural` is `failed` or `missing` or `reading` is `missing`, `unknown` for `inconclusive`, `stale`, `conflicting` or `pending`, and otherwise `met`. A lost state wins over an unknown one of the same row, unless the condition is unknown. The list `missing` alone is not used, because it also holds inconclusive checks.
- An expense set that is not complete keeps its known amounts and adds each kind of `flags` as a gap. It never gives a total of zero.

| Verdict | Condition on the checked `economics_report` |
|---|---|
| `rejected` | `facts.evidence.complete` is true and at least one of these holds: a row of `facts.hard_losses` or `facts.critical_failures` has the role `candidate`, `facts.gates.safeguards.reasons` contains `safeguard_worse`, `autonomy_reduced` or `delay_limit_exceeded`, or `failed_arms` is empty and `estimate.interval.value.upper` is known and not above zero |
| `confirmed` | `facts.evidence.complete` is true, `diagnostics.unknown_harm` is empty, `facts.gates.safeguards` and `facts.gates.obligations` passed, `estimate.interval.value.lower` is known and above zero, and `outcome` is `local_only` or `eligible_for_owner_review`, or it is `inconclusive` with no other reasons than `stage_not_confirmatory` and `recomputation_absent` |
| `undecided` | Everything else, also a withheld estimate. The reasons of the report are repeated |

- `rejected` is checked first. A finished report proves that its parts agree, but never that a flag is absent. So `recompute` always builds the report again from the request, and it never takes a verdict, gate or flag from a report that somebody supplies. Of the reported one only the digest is compared.
- The interval alone rejects nothing while an arm failed, because the comparison is then void.
- `broad` is true only with empty `facts.losing_cells` and `facts.sign_reversed` false. The losing cells include those with more harm (`safeguards.harm.losing_cells`). The field `broad_claim` of the report is not used, because it is always `withheld` for a report that is not confirmatory.
- `stated_losses` lists the rows of `facts.hard_losses` and `facts.critical_failures` with the role `candidate`. The economic view keeps them also for refused evidence and then gives the outcome `failure`. Without complete evidence the verdict stays `undecided` and the conclusion stays `missing_data`, but the reason `candidate_loss_stated` is added and the loss is returned as an escalation, because an indication is enough for a warning.
- The flags `delivery_incomplete`, `delivery_missing`, `proof_shared` and `work_before_plan` make the evidence incomplete, so they need no rule of their own. As soon as one delivery set is given, every assignment needs one, except one with a verified zero. The fixtures give sets for all assignments or for none.
- A plan with an empty cell gives no saving (`cell_unassigned`) and the harm state `unknown`, so it is `undecided` or `rejected`.
- The two permitted reasons are about a wider claim. A single trial with one factor is never confirmatory in the economic protocol, and the coordinator makes the missing recomputation here. The claim stays at `conditional_success` unless the untouched task and the second project add their own confirmed results.
- The plan of the economic request must be frozen before its work. Otherwise the flag `work_before_plan` makes the evidence incomplete and the verdict is `undecided`.
- `verify` is given by the caller of the operation. Without it `recompute` refuses every record. The command has no authenticated source of proofs and gives none, so through the command every trial stays `undecided` and the conclusion is `missing_data`. The rows C4, C5 and C8 to C10 are reached only by a caller with a verifier, in this task only by synthetic fixtures.
- The own cost of a review is an ordinary expense of the ledger input that is allocated to the assignments of the enabled arm. It belongs to no delivery set, whose expense IDs start with `x-` and must match the set exactly.

**Trust.** Digests prove equal bytes and not who wrote them. The verifier of the economic view is a property of the caller, and a review record never contains its answer as a proof. Names of workers are statements. A live review needs an owner-controlled source of records, a really separate critic session and separate approvals.

**Rollback.** Disable the policy, keep the journal and review the same reports by hand. Saved decisions stay readable and unchanged.

adr: 0077 Provisional — ordered review journal, one depth table and separate roles (`.ai/adr/0077-task-055-independent-retrospective-review.md`)
design-basis: v1 local:adr/index.md=8c8419a269ec87b90b78997cdfbcd8c335378f358492f1bd61f76209438b93f5; local:principles/architecture.md=b28a3bb618a9702f2238f3f7495df88f24f13f8145d72efa6f8783880bac6bc7; local:principles/coding.md=d914fec43cabd2ac15616466e09eeb30356113e50ba52a2712706ee07055372d; local:principles/domain.md=113ce1534e0c26ce06834e883544df788ab553f457761d76bf084dfd062db4fc; spec:055-independent-retrospective-review.md=e9d42bb5df6379a7e89a62c45943aa1ed45b005da9c298331ccb40876f307543

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| V1 | 3 | 5 | 5 | 5 | 5 | 23 |
| V2 | 4 | 3 | 3 | 2 | 4 | 16 |
| V3 | 3 | 2 | 2 | 3 | 1 | 11 |

**Winner:** V1 — only an append-only order can show that the first judgment, the forecast and the sample existed before what they judge.
**Anti-overengineering check:** passed. There is no database, daemon, lock service, signature layer or plugin interface. Arithmetic of savings, closure proofs and expense identity are reused. Each pure part is one rule with its own refusals.
**Evidence:** specification Data Model and Contracts, `scripts/atomic_filesystem.py`, `scripts/retro_delivery_report.py`, the recorded designs of the three predecessors and one local probe of the depth table and the draw.

### Scope
#### In
- Depth of review for closures and signals, routing of repeated notices and immediate local escalation.
- Sealed first assessment, hypothesis with rival and predictions, conclusion by an ordered table.
- Trial register with one shared budget, holds, import and recomputation of returned results.
- Repeatable audit of low-priority judgments and one linked summary for a complete scope.
- One private ordered journal, one local command, one workflow and one guide.
#### Out
- Any trial, model call, live review, automatic dispatch or outside message.
- The decision registry, exchange, portfolio budget and role comparison of later specifications.
- Changes to the run log, its reader, closed tasks or records of the predecessors.

### Rejected
→ archived to state-archive.md

### Off-limits
- No access to the run log, its store or a loader dataset by any part of the review, and no change to `workflows/retro.md`.
- No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies.
- No review of a report, summary, draft or decision of this review, and no rewrite of a closed task or a saved record.
- No write to the event registry and no change to the modules or record shapes of the delivery report, observer, obligation coverage and economic protocol.
- No permission, adoption, release or specification number granted by a depth, conclusion, audit or summary.
- No imputed cost, no float in a decision and no replaced or repeated audit draw.
- No change to the frozen validator inventory, its baseline or its check identities.

### Invariants
- Interface depth-decision — triage returns one event result with depth, reason, action, gaps, trial, positive_allowed and provisional for every observation by the first matching row D1 to D7, and route_notices returns escalations first, then every required duty, then at most one provisional job for each key.
- Interface sealed-assessment — facts_packet returns only allowed fields, the validators accept exactly critic_seal and review_hypothesis version 1, select_test returns the cheapest distinguishing test or a reason, and conclude returns one status by the first matching row C1 to C10 with its verification.
- Interface trial-register — trial_id is derived from hypothesis, cohort, variants and criterion digests, admit_trial, start_trial, release_trial, mark_unresolved, settle_trial and reconcile_trial change one row by the state table or withhold with reasons, import_rows and export_rows keep the ten row fields and all known copies, and check_result judges a returned result against its plan and returns the verdict confirmed, rejected or undecided.
- Interface audit-sample — draw returns every draw number, remaining count, index and judgment ID from the frozen plan, and the report returns counts, a reduced miss rate or null with a reason, cost by depth and expense IDs.
- Interface scope-summary — summarize returns withheld with all reasons or one review_summary version 1 with unique observations and expenses, revision and predecessor.
- Interface review-journal — Journal offers records, head and append, never changes or replaces a record, and every record names the digest of its predecessor.
- Interface review-operations — every operation returns status, reasons, result, escalations and head, writes at most the records of its own step, and review_decision version 1 with the exported trial rows is the only output for later consumers.
- A later step is recorded only when the journal already holds the earlier step that it names by digest.
- The first judgment of the critic, the forecast with its rejection condition and the drawn sample keep their digests after every later record.
- A critical fact gives depth 5 whatever else is known or missing, and its warning does not depend on a successful write.
- No signal without a verified closure and no assessment without a sealed critic reaches a positive conclusion.
- Spent amounts never fall, an unresolved trial keeps its full hold, and one trial ID or expense ID counts once across all registers.
- Joining of notices never removes a required review or a distinct evidence reference.
- Reports, summaries, drafts and decisions of the review never become a subject of the review.
- Equal frozen inputs, policy and time give equal decisions and evidence references, and no operation changes its input files.
- Without an enabled policy nothing is written and existing callers behave as before.
- A trial changes its state only by the state table, only a reserved trial that is proven not started is released, an unresolved trial accepts no expenses, and only evidence settles it.
- An overrun refuses every new admission and start until a budget revision of the owner accepts the exact debt of that trial with evidence, and the acceptance never lowers a spent amount.
- Every shared expense has exactly one known paying trial that lists and counts it, and a reference counts nothing.

### Acceptance Criteria
- AC-01 — Given a complete ordinary result inside its preregistered cohort range, when evaluated, then level 1 verifies cost and quality with the critic and produces no draft.
- AC-02 — Given missing history or a possible saving explained by cache warmth, when evaluated, then the review identifies a baseline or missing measurement and checks competing explanations. With complete data, reference 10, range [9,11], noise distance 2, a plausible mechanism and no higher trigger, values 11, 12 and 13 yield levels 1 (no findings), 2 and 3 respectively.
- AC-03 — Given a plausible mechanism for unusually good or poor performance beyond measured noise, when evaluated, then an authorized experiment changes only the proposed factor on isolated copies of the same task.
- AC-04 — Given a proposed general rule, when evaluated, then an untouched task and a separately authorized second project are required for cross-project claims.
- AC-05 — Given a lost guarantee with incomplete metrics, when evaluated, then the approved escalation route is invoked immediately or the owner is warned locally without unsafe reproduction.
- AC-06 — Given a proposed saving from skipping a mandatory review, when evaluated, then the critic sees only facts and criteria first and the saving is rejected.
- AC-07 — Given an authorized trial, when evaluated, then the experimenter returns settings, commands, sample, full outcomes and costs separately from the critic’s objection and the coordinator recomputes the comparison.
- AC-08 — Given a changed hypothesis, exhausted limit or vanished signal, when evaluated, then old confirmation cannot transfer, spent budget remains spent and no unauthorized retry occurs.
- AC-09 — Given an initially missing task event followed by a complete inventory with replays, a shared response and a later defect, when evaluated, then no summary appears until complete and the final summary counts each observation and response once, links the revision and triggers no further review.
- AC-10 — Given a frozen random sample of ordinary results, when evaluated, then the report gives missed signals over audited cases and cost by level with unknowns explicit.
- AC-11 — Given a missing baseline and a lost guarantee, when classifying, then level 5 wins and no unsafe experiment is scheduled.
- AC-12 — Given one reviewed event and its summary and draft, when the consumer scans again, then the event count and review dispatch count remain unchanged.
- AC-13 — Given a timeout after a trial began, when the event is leased again, then the same trial cannot restart until its outcome is reconciled.
- AC-14 — Given a cheap success potentially explained by cache, when the hypothesis is disclosed, then a sealed prior digest precedes a warm versus cold test with opposing predictions.
- AC-15 — Given a critical missed guarantee before cancellation, when triaged, then level 5 records the failure and emits no accepted practice. Repeated noncritical pre-closure findings stay at level 2 without a trial.
- AC-16 — Given the same experiment in two registers, when digests agree, then it contributes once and disagreement blocks further trials.
- AC-17 — Given 100 identical notices followed by a critical indication and two distinct required reviews, when triaged, then at most one provisional job is funded, level 5 is routed immediately ahead of queued work and both required reviews remain.
- AC-18 — Given two audited cases drawn from five and one independently confirmed missed critical signal, when replayed from the frozen indices, then the same cases yield one miss in two, immediate escalation and no duplicate audit charge.

### Program Scenarios

| Scenario | Owner | Planned test |
|---|---|---|
| 5. A token saving omits a check. Reject it despite the lower cost. | T-07 (rule in T-01 and T-02) | A coverage record with one missing required review and a cheaper report: depth 5, critic without the draft, conclusion `refuted`, no reservation possible |
| 13. Interrupted work before the finish costs four. Keep four, zero acceptances and provisional triage. | T-07 (rule in T-01) | A blocked assignment with spend 4 and its triage row, replayed twice: expense 4 once, zero acceptances, depth 2 provisional, one decision path, and depth 5 for the critical variant |

### Boundary Traceability

| Specification part | Owner | Planned test |
|---|---|---|
| Critical signals at depth 5 and other signals at depth 2 before closure, above recurrence | T-01 | Rows D1 and D2 over all other facts |
| Both tails with complete evidence | T-01 | Values 7 and 13 around reference 10 |
| Range inside the noise bounds, inclusive ends | T-01 | Values 8, 9, 11 and 12 and a range outside the bounds |
| Missing baseline or mechanism gives depth 2 unless 4 or 5 applies | T-01 | Each missing fact alone and with a higher trigger |
| Redacted facts before arm labels, cause, author hypothesis or fix | T-02, T-07 | Packet with author text in every other field |
| Strongest rival, cheapest distinguishing test, predictions and falsifier | T-02 | Equal predictions, too costly test, missing rejection condition |
| Cache, model, workload and omitted duties for wins, symptom and earliest cause for failures | T-02 | Each check missing or unknown |
| Independent replication for broad claims, one input counted once | T-01, T-02 | Two opinions on one input, untouched task, second project |
| Critic unavailable keeps the assessment unverified | T-02, T-07 | Conclusion without a seal |
| Experimenter separate, only safe authorized cases at depth 5 | T-03, T-07 | Operator equal to critic, missing safe case |
| Cohort, budget and stop rule frozen before the outcome | T-07 | Cohort after the input |
| Trial key of four digests, reserved and spent apart, no reset by new evidence | T-03 | New evidence revision and changed hypothesis |
| Release, unresolved state and settlement without a complete result | T-03, T-07 | Every pair of state and function, nothing ran after a lost start, result lost after costs |
| Overrun ends only by an explicit acceptance | T-03, T-07 | Wrong amount, changed debt, dropped entry, no room after the acceptance |
| One expense shared by two trials | T-03, T-07 | Known payer, unknown payer, payer not settled |
| Several differing copies of one trial | T-03, T-07 | Three copies, refuted copy again, fourth copy after the confirmation |
| Import once by frozen ID and digest, conflict suspends both | T-03, T-07 | Equal, repeated and different import |
| Manual register until the decision registry exists | T-03, T-07, T-08 | Export and import of the same rows in every state, trial count 0 before the final export, example in the guide |
| Critical classification before the queue, distinct evidence kept | T-01, T-07 | Critical notice as last of 101 |
| Changed evidence at one identity | T-01, T-07 | Reconciliation item and escalation |
| Audit rule, interval, seed, size and budget frozen before outcomes | T-04, T-07 | Plan after the first judgment |
| Draw without replacement with indices, all when fewer qualify | T-04 | Worked example and three of three |
| Blinded reassessment, missed critical level, expense and unresolved cases | T-04 | Packet without depth, one open case |
| Missing or incomplete audit means unknown rate | T-04 | Each reason once |
| Frozen task inventory, verified closures, acceptance and terminal receipts | T-05 | Each missing part alone |
| Reopening leaves the accepted total, later defect as linked revision | T-05, T-07 | Reopened and closed again |
| No recursive review, later implementation linked to its forecast | T-01, T-07 | Second scan, new event with a forecast link |
| Fresh private namespace, disabled start, legacy callers unchanged | T-06, T-07 | Absent policy, empty directory, digests of existing modules |
| Old bytes read-only, unknown versions held | T-06, T-07 | Unknown version of each foreign record |
| Expected revision, equal retry, conflicting bytes, interruption | T-06, T-07 | Two writers, changed body, failure between two records |
| Authority and inputs checked again before a replay | T-07 | Policy disabled and grant expired between two calls |
| Unavailable dependency or timeout is inconclusive | T-03, T-07 | Missing module, unreadable record, lost trial answer |
| Unproven checks and obligations | T-07 | Failed, missing, inconclusive and stale rows of one coverage record |
| Verification of economic evidence | T-07, T-08 | Verifier that accepts, refuses, returns 1 and raises, and the command without one |
| A finished report never proves that a flag is absent | T-07 | Reported file without the flag `proof_shared` beside a request that has it |
| Stated loss without verified evidence | T-07, T-08 | Hard harm of the candidate with no verifier: escalation, `missing_data` |
| Independence of two confirmed trials | T-02, T-07 | Shared evidence, used family, other candidate, other comparison, missing cell, losing cell |
| Private lease tokens | T-07 | Search of every record, result and message for the token of the fixture |
| Missing grant, stale evidence or exhausted reservation stops research, protective steps stay | T-03, T-07 | Escalation, settlement and reconciliation with an expired grant |
| Reason, revision, coverage, duration and expense references recorded | T-07 | Shape of a decision |
| Enabled and disabled comparison with equal guarantees | T-07 | Economic view with the review cost in the enabled arm |
| No run-store access by reviewers | T-07, T-08 | Unreadable store directory during all operations, text of the workflow |
| No network, tracked inputs unchanged | T-07, T-08 | Blocked sockets, digests before and after |
| Follow-up deadline and link to the forecast | T-07 | Deadline from the policy, linked new closure |
| Manual review with preserved decisions as rollback | T-08 | Disabled policy on the same fixture |

## Subtask Progress

T-01 | Review depth and triage of notices | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — all 8 criteria met, every finding repaired and confirmed, 84 tests pass on Python 3.13 and 3.12
  target_files: scripts/retro_triage.py, scripts/check-retro-triage.py
  blocker: none
  notes: difficulty 3 of 5. Small pure code, but one wrong precedence hides a critical failure.
         tdd: unit — 71 tests, AC coverage 8/8. The shape and refusal checks are contract tests in the same suite.
         tdd: red digest — AC-01 → test_an_ordinary_result_gives_no_signal_and_no_finding; AC-02 → test_both_tails_reach_the_depth_of_their_distance, test_missing_history_asks_for_a_baseline, test_a_possible_cache_effect_is_a_competing_explanation; AC-05 → test_a_lost_guarantee_escalates_with_incomplete_metrics; AC-11 → test_a_lost_guarantee_without_a_baseline_permits_no_trial; AC-12 → test_a_product_of_the_review_is_never_a_subject; AC-15 → test_a_critical_signal_before_closure_escalates_without_a_positive_answer, test_a_repeated_signal_before_closure_stays_at_depth_two; AC-17 → test_a_hundred_equal_notices_leave_room_for_what_matters; interface:depth-decision → test_every_combination_equals_the_highest_applicable_depth, test_every_finding_repeats_the_decision_of_its_facts, test_results_have_the_frozen_shape; edge → every other test of DepthTableTest, PositionTest, CohortTest, InputTest, EventTest, ResultCheckTest and NoticeTest
         tdd: red output — OUTPUT 7f6465a9bffedb1cdc6d6b0789a1046c | sha256:23b7d057eedad1adc038522195068746b9e0c0d7e08c92881d6b8921efed3435 | exit:1 | capture:complete
         tdd: green output — OUTPUT d53d5f726779f3a2fadf86bbbfae08ff | sha256:d72e0ba590152ec14cefa3ecc7f4e11dd7fbdd5d92c744b7f04cd75308a12d0e | exit:0 | capture:complete
         tdd: 3 tests added after RED, the 71 frozen tests unchanged — test_a_safeguard_name_too_long_for_its_finding_is_refused, test_findings_of_equal_depth_are_sorted_by_name, test_facts_that_the_subject_excludes_are_refused
         reading 1: at depth 5 `trial` is `none` whenever the position is unknown, also with complete evidence. Depth 4 keeps the general rule.
         reading 2: `reference`, `range` and `noise` of a cohort are `{value, reason}`. The digests of cohort, report, draft, predecessor, subject evidence and safeguard evidence may be plain null.
         reading 10: different evidence under one key funds no provisional job until it is reconciled. Escalations and duties still route.
         reading 11: a notice without a root is never joined and funds no job. It is listed in `conflicts` with `root_missing`.
         architecture: delta proposed to the orchestrator, not applied.
  notes: context-packet: implementer none — unavailable; validation: all 8 criteria are met by the tests, but 6 important findings are open
         finding 1: `validate_result` raises RecursionError instead of ValueError for a value nested 1200 deep in place of status, depth, trial and other result fields
         finding 2: `route_notices` compares notice IDs without the project, so one ID in two projects gives `notice_conflict` and also holds back a critical notice
         finding 3: a lost mandatory safeguard without an evidence digest, or measured only by an observation without evidence, still gives `trial` `safe_only`
         finding 4: the finding of a lost safeguard states mechanism yes and uncertainty no although no observation or another answer was given
         finding 5: a critical or required notice without a root is not listed in `conflicts`, against reading 11
         finding 6: a notice whose critical answer is unknown gives exactly the same answer as one with the answer no
         verification: review T-01 check none — unavailable
  notes: repair: findings 1 to 6 and the optional ones are repaired. The finding lines above describe the state before it.
         tdd: red output — OUTPUT a27eea7390928ea50f291ef2e0fb6e7e | sha256:c00e8ed0af5864602ae70a679074413e2469fb3f76192c98a6027897378c88d3 | exit:1 | capture:complete
         tdd: green output — OUTPUT 0ab7e80cebe24d599fad781695e45cf6 | sha256:c28cbfdb04ae2056232a5bf6aa7bf44af7c3f88dfbf22c31c584def28596ec07 | exit:0 | capture:complete
         tdd: test amended — test_an_unproven_mandatory_safeguard_is_an_evidence_gap — a loss without evidence has the gap evidence_incomplete and trial none
         tdd: test amended — test_the_finding_of_a_loss_takes_the_weakest_measurement_of_the_event — a loss states no mechanism or answer that the observations do not give
         tdd: test amended — test_a_notice_without_a_root_is_never_joined_or_lost — critical and required notices without a root are listed too
         tdd: test amended — test_an_unknown_critical_answer_stays_a_provisional_job — the answer also shows a critical_unknown row
         tdd: test amended — test_changed_evidence_needs_reconciliation_and_still_escalates — an unknown critical answer adds its own row, and references name their project
         tdd: test amended — test_a_hundred_equal_notices_leave_room_for_what_matters — references name their project
         tdd: test amended — test_the_shape_of_an_answer_is_exact — references name their project
         tdd: test amended — test_an_existing_job_is_not_funded_again — references name their project
         tdd: test amended — test_the_event_finding_stands_alone — a second finding beside it is refused as well, the old expectation stays
         tdd: test amended — test_an_invalid_value_is_refused — subtests carry a number, because a deep value has no printable form
         reading 14: the top-level `references` of `route_notices` are `{project_id, reference}`, because names belong to their project.
         reading 15: `conflicts` has the reasons root_missing, reconciliation_required and critical_unknown. Only the first two block a job.
         recheck: all findings are confirmed as repaired by independent reproductions, no critical or important finding is open
         Optional: reduce the word checks in `_check_answers` and `_check_finding` that change no answer.
         verification: review T-01 check none — unavailable
  branch: feat/retrospective-review-depth
  base_branch: main
  base_commit: 9f22c8f1c4d96931df4218db701c4829b2b96ca6
  commits: 4e18e2a2cd80cb04aa6365a5b1cba7e02c12f92e chore: update task records, cfabe22a2e1cbfb955d38b1068365d6590b7b119 test: describe the review depth and the routing of notices, 92817d22e47e896c56304d2c091f1499709cde7c feat: decide the review depth and route repeated notices, bcd58749edf52ac3e29e97af83f916d64796e51b test: cover long safeguard names, finding order and excluded facts, 2c12bb99c4fb90db31ec510446a1fe1169252404 chore: update task records, 99026f7dadf482b35465417038d30bc543ec5489 test: expect project scope, honest losses and visible unknown notices, f21a21aef15e52ac2bcb61042d37bfc8afea4814 fix: keep unproven losses, foreign notices and unknown answers visible, 17f0be66cb56933ec50d4844b3a07f566751b116 chore: update task records
  pr: none

T-02 | Sealed assessment, rival predictions and conclusion | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — all acceptance criteria met after one repair, 82 tests pass on Python 3.13 and 3.12
  target_files: scripts/retro_assessment.py, scripts/check-retro-assessment.py
  blocker: none
  notes: difficulty 4 of 5. The redaction and the conclusion table decide whether an unsafe saving can look good.
         tdd: unit and contract — 62 tests, AC coverage 5/5
         tdd: red digest — general claim → GeneralityTests.test_practice_needs_an_untouched_task, test_claim_across_projects_needs_a_second_authorized_project, ConclusionTests.test_used_task_leaves_a_general_claim_conditional, test_claim_across_projects_waits_for_its_authorization; two confirmed trials → the other tests of GeneralityTests, ConclusionTests.test_dependent_replication_leaves_the_next_lower_claim, test_other_control_is_named_as_a_gap; skipped review → PacketTests, SealTests, ConclusionTests.test_lost_mandatory_safeguard_refutes_any_saving; cache effect → HypothesisTests; nine conclusions and digests → the other tests of ConclusionTests; edge → test_malformed_*, test_incomplete_or_malformed_*, test_*_shares_no_part_*
         tdd: red output — OUTPUT 72bc5fe8e29c43ddd505a2a62e758cea | sha256:54d5e3897f0c61158628cc6425f5e9b315d1925fe52c3c61f070709be7ce13a3 | exit:1 | capture:complete
         tdd: green output — OUTPUT 5eaafa8147108186dc3dce8f3bc79a7b | sha256:64995101621a22a151111b1310fa3152f5fe30ff63cc4c878ebb74efa929d7a2 | exit:0 | capture:complete
         tdd: 5 tests added after RED, none amended — test_deeply_nested_value_raises_only_value_error (seen failing first), test_reason_of_an_unknown_value_is_a_code, test_original_without_a_subject_supports_no_general_claim, test_other_control_stays_named_beside_a_refused_replication, test_escalation_and_facts_of_one_conclusion_are_separate
         interface: facts_packet(review_input, cohort); validate_seal(seal); check_seal(seal, *, packet_digest, roles); check_disclosure(draft, *, draft_digest, packet_digest, seal, roles); check_rebuttal(rebuttal, seal); validate_hypothesis(h); hypothesis_digest(h); select_test(h, remaining); check_hypothesis(h, *, nature, seal, packet_digest, roles, remaining); check_claim(first, other, *, used_inputs, across_projects); check_generality(first, other, across_projects); conclude(facts); validate_conclusion(record). Exact shapes are in the builders of the suite
         reading 1 cohort: another cohort or a null digest beside one gives ValueError cohort_mismatch; None gives null bounds and the gap cohort_missing; only reference, range, noise, unit and direction are shown
         reading 2 redaction: nature, facts and finding IDs are withheld, labels follow the content, gaps and unknown reasons are lowercase snake codes; the packet checks only what it shows, so the caller validates the review input first
         reading 4 seal: judgment is cost, quality (confirmed, doubtful, unknown) and text; an equal worker ID or an equal session is the same person; an unknown author or coordinator gives role_unknown, a null experimenter means none is appointed
         reading 6 test: while a cache effect is possible only a test with different predictions for warm or cold is selected, also when another one is cheaper
         reading 8 holdout: a family in the own earlier_families counts as used
         reading 9 rows: any rejected complete trial refutes, an undecided replication only leaves the claim lower with replication_unconfirmed, a stated loss in any trial escalates and blocks every positive conclusion, plan_mismatch and recomputation_conflict void a verdict
         reading 10 contradictions: depth 1 with a lost mandatory safeguard, an unverified closure or incomplete evidence is a ValueError, as are two unreleased original trials
         for the operations: no_signal does not include the judgment of the critic, so show it beside the conclusion with the gap critic_doubt; the order of seal and hypothesis is proven only by the journal; a snake-case phrase in a gap code cannot be told from a code
         architecture: entry returned as a proposed delta, not applied
         validation: NEEDS WORK — AC-04 partial, the other criteria met; 0 critical, 3 important
         validation important 1: a task that another listed trial already used counts as untouched, so an undecided replication repeated on the same task gives replicated_practice without a gap
         validation important 2: a lost mandatory safeguard is missing in reasons, gaps and escalations of local_problem, ineffective_remedy, refuted by verdict and unresolved_investigation for a problem or claim
         validation important 3: an unknown or unproven mandatory safeguard beside complete evidence still gives a positive conclusion without a gap
         verification: review T-02 check none — unavailable
         repair: the three important and five optional findings are repaired; 15 tests added, 10 seen failing first and 5 that hold present behaviour for surviving mutants or as counterexamples
         tdd: test amended — test_one_supporting_replication_is_enough_beside_a_dependent_one — a refused replication now stays visible, so its reason untouched_task_missing is a gap
         tdd: test amended — test_open_trial_or_unknown_cause_stays_unresolved — depth 5 with positive_allowed true is now refused, so the facts state false
         tdd: test amended — test_every_combination_follows_the_first_matching_row — the same contradiction at depth 5 is no longer generated
         tdd: test amended — test_reason_of_an_unknown_value_is_a_code, now test_name_that_is_no_code_is_replaced_and_never_withholds_the_packet — such a reason is replaced and not refused
         tdd: green output after the repair — OUTPUT 5c4139651ad1013661e521cb27d2815a | sha256:032b37e6cfcbeb92b71a56973c6c23766f1938f346a6d9b67d275e750681e5ec | exit:0 | capture:complete
         replaces reading 2: a gap or unknown reason that is no lowercase code becomes unnamed_gap or unnamed_reason, and withheld names the place (evidence.gaps.name, observations.value.reason, cohort.<name>.reason)
         extends reading 9: tasks and holdout families of every other unreleased trial count as used; refused replications stay visible as gaps; mandatory_safeguard_lost, safeguard_unproven and verdict_rejected are named in every status
         extends reading 10: depth 1 with an unproven mandatory safeguard and depth 5 with positive_allowed true are a ValueError
         validation recheck: DONE — all eight findings closed by reproduction, criteria 5/5 met, 82 tests pass on Python 3.13 and 3.12, own oracle without a mismatch
         Optional: a released trial with a result is accepted and its rejection is not shown. The comparison of rival and mechanism drops a minus, a decimal point and a percent sign
         verification: review T-02 check none — unavailable
  notes: context-packet: implementer none — unavailable
  branch: feat/sealed-retrospective-assessment
  base_branch: feat/retrospective-review-journal
  base_commit: 20edb1a726f6e51066ee6eaa4825710a0efe36c3
  commits: 01c66f72112ac7ca483a3d8e1740393748efdef5 test: describe the sealed assessment and its conclusion, 3d5c001b1c247400d934eea891dc6c7d1bc9e259 feat: judge sealed facts first and draw an ordered conclusion, 242961d08a08c7554184e0dce9d68842804aaebf test: cover deep values and refused replications, 1ff34f7b5de2db8129f395a354535d52b6dd1f73 test: expect untouched tasks, named losses and proven safeguards, 87f3cc04773fcb08f53d8f9070e2ab3c114fbbfc fix: claim nothing from reused tasks or unproven safeguards, c8f34e1abe3ca61f3f08cf6d39fd3f551c06aae2 chore: update task records
  pr: none

T-03 | Trial identity, budget and import | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: validated DONE after the recheck — 11 of 11 criteria met, no critical or important finding
  target_files: scripts/retro_trials.py, scripts/check-retro-trials.py
  blocker: none
  notes: difficulty 4 of 5. Money and duplicate protection must stay correct after every lost answer.
         tdd: unit, contract — 82 frozen tests, AC coverage 11/11
         tdd: red digest — AC-03 → IdentityAndAdmissionTests; AC-07 → ResultTests, test_result_settles_only_with_the_same_expenses_and_references; AC-08 → BudgetTests, test_changed_hypothesis_is_a_new_trial_and_the_spent_amount_stays; AC-13 → StateTableTests, SettlementTests; AC-16 → ImportTests; trial-register → StateTableTests, ImportTests, test_random_orders_of_events_follow_the_model; shared expense → test_shared_expense_is_counted_by_its_payer_only, test_reference_without_a_known_paying_trial_keeps_the_hold; edge → InputTests
         tdd: red output (first set of 78, before the identity decision) — OUTPUT 8f2d6db7463315abc9a17555b5f2560f | sha256:f56016f8043d72b2256f991504876318ed174bfaede68388cdf0f898a8c94772 | exit:1 | capture:complete
         tdd: frozen suite — SHA-256 836d2f90fd70d2894e7776e7c0770378e3c2b386183b9772bca854bee713ffa6, all 82 tests observed failing on the missing module (native run, not captured), then unchanged
         tdd: green output — OUTPUT 8b69c226cb4e0858033b612093368e00 | sha256:48e107953e84678fd3f38b4b44d788d5b4578efd7855861036ba94ee5cf3e449 | exit:0 | capture:complete (frozen 82)
         tdd: green output — OUTPUT 75b946f4102d93cccf8533a7ff268605 | sha256:5472f254f498bf0b01ac594b3c6bc7673cc634d27905411df487f218d6d38671 | exit:0 | capture:complete (83 with the added test)
         tdd: test added — test_nesting_of_any_depth_is_judged_or_a_value_error, seen failing with RecursionError before the depth bound
         decision identity: the variants digest in the trial ID covers settings and input_digest of both variants, not copy_id. The plan digest covers the whole plan, and the grant binds both. Fresh copies are the same trial and never restart it.
         decision 1: a reserved or released copy is not confirmed while another known copy is started, unresolved, settled or conflicted (trial_started). Confirm the other copy and settle it.
         decision 2: a confirmed copy cannot claim an expense that another trial now pays (expense_known), and its references need their payer (payer_unknown).
         decision 3: check_result adds settings_missing, commands_missing, sample_missing, outcome_missing, costs_missing and recomputation_missing (recompute raised ValueError). Other exceptions reach the caller.
         behaviour: grant cap equals plan cap exactly. A cap of 0 is malformed. Admission lists all reasons, other functions the state refusal first. An equal repeat is unchanged without a grant and permits no work. max_trials 0 also stops starts, a lower positive count only admissions. A null or empty result part is incomplete, an absent key malformed. A proven zero needs an expense with amount 0. settle_trial does not judge completeness, so use complete of check_result. An import that opens a conflict returns done without reasons. An imported conflicted row needs a corrected copy. Free JSON values have at most 100 levels.
         open for the operations leaf: compare budget revisions (budget_revision_conflict, stale_revision) before the call.
         architecture: proposed delta returned, not applied.
         validation: check DONE — 83 tests pass on Python 3.13 and 3.12, all 11 criteria met, frozen set unchanged with one test added, no critical or important finding.
         Do Later: pass only the admitted plan to check_result (compare its digest with plan_digest of the row), and start an imported trial in one register only.
         Optional: compare the operator of a result, refuse a reserved copy beside a released one, read the reported digest before the recomputation.
         verification: review T-03 check none — unavailable
         after the check: check_result(plan, result, recompute, *, grant, roles). Without a matching grant (grant_missing, grant_mismatch) or a separate operator (operator_not_separate) a result is not complete and is not recomputed. An expired grant is accepted here.
         tdd: tests added — ResultAuthorityTests (6), RemainingRuleTests (4). Five of the first six were seen failing with the new arguments ignored. The expired-grant test and the four rule tests pin behaviour that already held.
         tdd: test amended — ResultTests.judge, test_refused_recomputation_is_undecided_and_other_errors_reach_the_caller, test_verdict_shares_no_part_with_result_or_recomputation, test_deeply_nested_request_raises_only_a_value_error, InputTests.calls, test_nesting_of_any_depth_is_judged_or_a_value_error — the calls pass the new grant and roles, their expectations are unchanged
         tdd: test amended — test_strange_value_in_any_place_raises_only_a_value_error — a null grant or role is now also judged by check_result, as an incomplete result
         tdd: green output — OUTPUT c778442998f483a1e83992f81f3e8635 | sha256:8499d074640b7e3da0ecb3f795cbd92e6792dca85c110ca4c7f7e7ca4584831f | exit:0 | capture:complete (93 tests)
         validation: recheck DONE — 93 tests pass on Python 3.13 and 3.12, the change of check_result and the amended tests checked, no critical or important finding.
         verification: review T-03 check none — unavailable
  notes: context-packet: implementer none — unavailable
  branch: feat/retrospective-trial-register
  base_branch: feat/sealed-retrospective-assessment
  base_commit: c8f34e1abe3ca61f3f08cf6d39fd3f551c06aae2
  commits: 0f3f1a5facd21cfa44e3f7dd522d065e60735d0d test: describe the register of trials and its shared budget, b1a18126476adb10e888a449345889f93b64b948 feat: keep trials, their budget and imports in one register, 9876e295a65b35fbc1ceaaff70dfadadde57d41b test: cover nesting of any depth in trial records, 83d1446a61dbcf2eda1b2dab7cacebcd7d8b90fa test: require the granted operator and pin unprotected register rules, 4bbb156e9a07d2cf964d43acd247923d810e00dc fix: accept a trial result only from its granted separate operator, d670d93a7432a36baf77be7b7afde8de8f68fb58 chore: update task records
  pr: none

T-04 | Repeatable audit of low-priority judgments | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: validated — all three criteria met, repeatable draw, blinded packet, miss rate withheld for every open or doubtful case
  target_files: scripts/retro_audit.py, scripts/check-retro-audit.py
  blocker: none
  notes: difficulty 3 of 5. Short arithmetic, but a rate from an incomplete audit would be false comfort.
         tdd: unit, contract — 54 tests, AC coverage 3/3
         tdd: red digest — AC-10 → ReportTests.test_complete_audit_gives_a_reduced_rate_and_the_cost_of_each_depth, test_rate_is_exact_at_both_ends_and_for_one_case, test_every_pair_of_depths_is_a_miss_only_when_the_new_one_is_higher, CostTests; AC-18 → DrawTests.test_worked_example_draws_two_of_five, ReportTests.test_two_of_five_with_one_missed_critical_signal, test_replay_gives_the_same_cases_and_adds_no_expense, test_critical_indication_is_escalated_while_the_audit_is_incomplete; interface:audit-sample → DrawTests, PopulationTests, PacketTests, IndependenceTests, FinishedReportTests, ReportTests (missing, incomplete, late, exhausted, none eligible); edge → ShapeTests
         tdd: red run — python3 -I -B scripts/check-retro-audit.py, 54 of 54 tests fail with "has no function", suite sha256 0f1d3c630c769db0d5b22bcfbd48ba1e04193f7b4f2431b06156cc4ccd1fa748
         tdd: green — python3 -I -B scripts/check-retro-audit.py, 56 of 56 pass on Python 3.13 and 3.12. The 54 frozen tests are unchanged. Two tests were added after mutants of the report check survived (report without a rate, sums with many digits). 64 of 64 mutants are detected.
         interface: draw(plan, judgments, now) is withheld with interval_open until the interval has ended.
         interface: a packet holds only audit_id, case and facts_digest. The caller ensures that the facts behind the digest do not reveal the earlier judgment.
         interface: a case is settled only by a known depth, a confirmation_digest, an independent reviewer and the matching packet digest. Different confirmed answers leave it unresolved.
         interface: every answer of depth 5 for a drawn case escalates, with confirmed false when it does not count. Only a counting one is a miss.
         interface: costs are grouped by the original depth in the basis and unit of the budget, with no_cases, expense_conflict, expense_unknown or expense_missing for null. An unknown expense keeps the rate, and only the known amounts decide the budget check.
         open for T-07: confirmation_digest is a statement of the caller and no verifier is asked here, so the operations decide who may supply it.
         open for T-07: an expense belongs to one case. One session cost for two cases needs two expense IDs, otherwise it is an expense_conflict.
         architecture: change returned as a proposed delta, not applied.
         validation: important — interface:audit-sample not met: a case with a confirmed answer of depth 1 and an unconfirmed or unusable answer of depth 5 is counted as audited. The report gives the rate 0/1 and no trace of the possible critical miss, while the same call escalates it with confirmed false.
         validation: optional — the report check accepts one audited case with a cost at two depths, and an exhausted budget without an open case or an expense.
         validation: optional — six test gaps found by surviving mutants, among them the confirmed flag of an escalation, differing copies of an expense for one case and a deeply nested stored draw.
         validation: suite 56 of 56 on Python 3.13 and 3.12, the 54 frozen tests are byte-equal in the red commit apart from the two recorded additions, own draw and own report model without a difference.
         verification: review T-04 check none — unavailable
         repair: tests first — python3 -I -B scripts/check-retro-audit.py, 5 of 67 tests failed for the changed behaviour, the others add coverage. Then 67 of 67 pass on Python 3.13 and 3.12.
         tdd: test amended — test_sum_with_very_many_digits_is_exact_and_passes_the_check — amounts are now limited to 512 characters, so the two addends have 512 instead of more than 600. The sum is still longer than the limit.
         interface: a case stays unresolved while any answer for it is deeper than the confirmed depth, whatever its confirmation, reviewer or packet. It is settled when the deeper answer is withdrawn, or when it is confirmed and every confirmed answer of another depth is withdrawn.
         interface: only the latest input revision of an event inside the interval is eligible.
         for T-07: pass judgments of one project only, keep the record of a withdrawn answer, and call again with an empty expense list when an expense is refused.
         validation: recheck — the earlier important finding and the two forged reports are repaired. Suite 67 of 67 on Python 3.13 and 3.12, 57 of 57 mutants detected, own models of draw, population and report without a difference.
         validation: important — false statement in the module docstring and in the interface note above: confirming a deeper answer does not settle a case that also has a confirmed lower answer. The case stays unresolved until the lower one is withdrawn. The behaviour follows the contract, only the text is wrong.
         validation: optional — the docstring does not say that a finding judged only under an older input revision leaves the population without a trace in the report.
         verification: review T-04 check none — unavailable
         validation: second recheck — both open text findings are corrected. Only the docstring and one extended test changed. Suite 67 of 67 on Python 3.13, own models without a difference.
         verification: review T-04 check none — unavailable
  notes: context-packet: implementer none — unavailable
  branch: feat/low-priority-review-audit
  base_branch: feat/retrospective-trial-register
  base_commit: d670d93a7432a36baf77be7b7afde8de8f68fb58
  commits: 4586d0dbae652046562ac47da4cf2dace9814179 test: describe the repeatable audit of low-priority judgments, 138199dd8685ec82cd1450674c270346d4cd7c89 feat: draw and report a repeatable audit of low-priority judgments, bfb43c3abbf6b52b7f36db4d925b2b869bc57508 test: cover contradictory audit reports and very long sums, 5ff99a96b2d632cf78f09b0c53ccae4b1384c48c test: expect a deeper doubt to keep an audit case open, f8d5711f51d34427018d97cd76de1ccd79a15954 fix: withhold the miss rate while a deeper answer is open, 96b718c0f140396665303b7818a80aa0c20878e5 test: cover two confirmed answers of different depth, 64172fcf7f6a6662881efe36c3e989d7e136a701 docs: state exactly when an audit case is settled, df646c7bbb4893e723fd4e92fc1b3f764e65122f chore: update task records
  pr: none

T-05 | Summary of a complete scope | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — DoD met, AC-09 and interface:scope-summary verified by 137 tests and an independent model
  target_files: scripts/retro_summary.py, scripts/check-retro-summary.py
  blocker: none
  notes: difficulty 3 of 5. Plain counting with many reasons to withhold.
         tdd: unit, contract — 87 frozen tests, AC coverage 2/2. All failed because scripts/retro_summary.py did not exist. No capture helper was used, so there is no OUTPUT line.
         tdd: red digest — AC-09 → ScopeStoryTest (4), ObservationTest (6), ReopeningTest (5), ExpenseTest (9), SavedAmountTest (11), RevisionTest (5); interface:scope-summary → WithheldTest (13), ConflictTest (10), ShapeTest (3), SummaryCheckTest (7); edge → InputTest (10), NestingTest (4)
         tdd: frozen suite sha256 e858ab0dc4e315e34c0b4f05d9c1a4f597315c8c940023948c1816cd9e6984a7. It replaced a first set of 73 tests before any implementation in the worktree, after the decision on changed amounts.
         tdd: green — 97 of 97 pass on Python 3.13 and 3.12. 10 tests added after the freeze in RuleDetailTest, the frozen text unchanged.
         shape: `summarize(scope, decisions, expenses, previous)` returns `{status, reasons, summary}`. A reason is `{reason, task_id, references}` with task_missing, task_unlisted, closure_unverified, review_missing, conflict_open, acceptance_missing, receipt_missing. Public checks are `validate_scope` and `validate_summary`.
         shape: scope — `inventory_digest` is the content_id of the sorted inventory. Closure `{task_id, event_id, generation, version, closure, evidence_digest, corrections[{correction_id, decision, evidence_digest}]}` with only its own corrections. Acceptance `{state accepted/open/unknown, evidence_digest}`. Receipt `{task_id, event_id, state terminal/open/unknown, evidence_digest}`.
         shape: decision — exact field set with the flat key event_id, input_revision, finding_id, hypothesis_revision (null without a hypothesis). Parts that a summary does not use stay statements.
         shape: summary — design fields plus scope_id. Tasks list `replaced` judgments, observations `decision_digest` and `history`. An expense in a total is `{expense_id, value, counted, reason}`, where `counted` is the amount counted last. Causes are defect_recorded, result_reopened, closure_changed, review_changed, expenses_changed.
         reading 1: different content under one decision key is a conflict. Each later decision of a finding names exactly the one before it.
         reading 2: the latest input revision of an event replaces its whole earlier assessment. A finding that is not repeated gives the gap finding_not_repeated, also while its new assessment is under way. All expenses still count.
         reading 3: a review of the closure without a critic is review_missing. Signals before closure count, but never replace this review.
         reading 4: `accepted` means verified, not reopened and not provisional. It says nothing about a positive conclusion, and a defect alone removes no task.
         reading 5: a reopened result or a version without its own review withholds a first summary and gives a linked revision after an issued one. Only the latest closure of a task counts. While it is not verified, the call withholds with closure_unverified.
         reading 6: the amount of the previous summary is a known copy. Another amount is a conflict in this basis until every copy of a later call has the counted amount again. Unknown to known is no conflict. Known to unknown withholds the total and keeps `counted`, so a later other amount is still a conflict.
         reading 7: an unknown amount withholds its basis, an expense without any amount withholds all totals, and a missing basis is only the gap basis_not_stated.
         reading 8: a judgment, closure version, correction or expense (also one without an amount) of the previous summary that is missing withholds the next one. A closure version or correction with other content does so as well. Empty inventory, wrong digest, receipts in an unmanaged scope and a previous summary of another scope raise ValueError.
         for the operations: pass all known copies, use a new input or hypothesis revision for a second conclusion, map correction IDs to identifiers, pass records of one project only.
         open: a conflict from two copies before any amount was counted has no end in this part.
         architecture: delta proposed to the orchestrator, not applied.
         review 1: NEEDS WORK. AC-09 and interface:scope-summary partly met. The code was inspected in full.
         finding 1 (critical): one correction ID with other content in a later call is no conflict. `_check_kept` compares IDs only. A task that was `reopened` through correction-1 is accepted again when correction-1 arrives as `defect`.
         finding 2 (critical): an expense without any amount that the previous summary names only as the gap expense_unpriced can vanish. `_check_kept` reads totals only, so the withheld total becomes a number. This contradicts reading 8.
         finding 3 (critical): a judgment is compared only with the highest closure version. A judgment of version 1 with other evidence than the listed version 1, or while version 1 is listed as unverified, is issued without a conflict or gap for it.
         finding 4 (important): the closure version of the previous summary is no known copy. The same version with other evidence, or a vanished version, gives closure_changed instead of a conflict.
         finding 5 (important): a finding of a signal that a new input revision does not repeat gets no gap finding_not_repeated. `_review_gaps` marks only the event of the closure.
         finding 6 (important): when a second generation is later unverified, the first one returns as an issued revision. Its old conclusion counts again, the finding of the second generation leaves the counts without a gap, no field names the unverified closure, and the known reopening is named as the cause.
         verification: review T-05 check none — unavailable
         reading 9: every judgment is compared with the closure row of its own event and version. Other evidence or a version that is not listed is conflict_open. A judgment that claims a verified closure for a version that is listed as unverified is closure_unverified, also when a later one replaced it. A judgment that calls its own closure unverified or unknown agrees with such a row, withholds nothing and is never counted.
         reading 10: one correction ID with two contents is a conflict across all closures of the scope. A receipt for an event that is not listed is closure_unverified, and one for the event of another task is conflict_open for both.
         reading 11: finding_not_repeated applies to every replaced finding of the task, also of a signal. The only exception is a finding of an earlier closure that the current closure counts under the same ID.
         repair 1: findings 1 to 6 and the three optional ones repaired. 22 tests added and 1 renamed. Against the earlier module the final suite has 33 failures in 20 tests. 3 of the added tests were written after the code to close gaps that mutants showed. 119 of 119 pass on Python 3.13 and 3.12.
         tdd: test amended — test_a_later_defect_gives_a_linked_revision_without_a_review — the new version is listed beside the first one, because a known version must not disappear.
         tdd: test amended — test_a_first_summary_needs_a_review_of_the_current_version — both versions are listed, because a judgment needs the row of its own version.
         tdd: test amended — test_a_managed_scope_needs_a_terminal_receipt_for_the_current_event — the case of another event moved to an own test, because such a receipt is now named.
         tdd: test amended — test_a_reopened_result_leaves_the_accepted_list_until_it_is_closed_again — a later unverified closure now withholds.
         for the operations: list every closure version that a judgment or the previous summary names, also superseded ones with their verified state.
         open: a closure that a summary has stated cannot be removed from the scope any more, also not with evidence of the owner.
  notes: context-packet: implementer none — unavailable
         review 2: NEEDS WORK. Findings 1 to 6 and the three optional ones are repaired and reproduced as withheld or refused. The code follows the decisions, and one text is missing.
         finding 7 (important): a judgment of a version that never becomes verified withholds every later call, also after a later version or generation is verified and reviewed. The module text names neither this limit nor the way out.
         finding 8 (optional): test_a_finding_of_an_earlier_closure_is_open_until_it_is_repeated has a changed expectation without its line `tdd: test amended`.
         verification: review T-05 check none — unavailable
         repair 2: findings 7 and 8 repaired after a new decision on provisional judgments. 7 tests added, 9 failures seen before the change. 126 of 126 pass on Python 3.13 and 3.12. The module text names every state that waits for an outside record and what ends it.
         reading 12: a provisional subject with a verified closure claims a verified closure and still withholds. A judgment with other evidence than its row is a conflict in any case.
         tdd: test amended — test_a_finding_of_an_earlier_closure_is_open_until_it_is_repeated — a finding of an earlier closure that is not repeated now has its gap. The test was renamed, because its old name said the opposite.
         tdd: test amended — test_a_reopened_result_keeps_its_own_receipt — the later unverified closure is removed, because it now withholds.
         tdd: test amended — test_a_judgment_of_an_unverified_version_never_counts — a judgment that calls its closure unverified no longer withholds and is found in the history.
         review 3: NEEDS WORK. Findings 7 and 8 are repaired, and the relaxed rule hides nothing in the tried cases.
         finding 9 (important): `_check_current` requires every judgment of the latest input revision to be verified, also one that a later hypothesis revision of the same finding replaced. A provisional judgment or one without a critic therefore gives review_missing although its verified successor is counted. This contradicts the new rule and the text on review_missing. Only a new input revision ends it.
         finding 10 (optional): no test covers a judgment that calls its closure unverified and names a version that is not listed.
         verification: review T-05 check none — unavailable
         repair 3: findings 9 and 10 repaired. 5 tests added, 6 failures seen before the change, no test amended. 131 of 131 pass on Python 3.13 and 3.12.
         reading 13: within the latest input revision only the last judgment of each finding has to be verified, of a verified closure and of the current version. The ones before it are history.
         reading 14: a judgment without a task name makes no statement about the task. The event belongs to the one listed task that its other judgments name. Two names are a conflict for both tasks. No name at all, or a name outside the inventory, stays task_unlisted. This closes the open note on signals that were first judged without a name.
         follow-up of repair 3: 6 tests added in TaskNameTest, 31 failures seen before the change, counted with subtests. 137 of 137 pass on Python 3.13 and 3.12.
         tdd: test amended — test_one_event_with_and_without_a_task_name_is_not_issued — renamed to test_a_judgment_without_a_task_name_still_names_its_predecessor. The missing name no longer withholds, so the reason is now the conflict of the missing predecessor.
         tdd: test amended — test_a_later_judgment_with_or_without_a_name_gives_a_linked_revision — the new test expected a cause without a reference. A cause names the closure event of its task, as in the older tests.
         review 4: DONE. Findings 9 and 10 are repaired, and the task name rule moves, hides and repeats no judgment. The model was derived again from the decisions and the module text.
         Optional: `_chains` sorts the judgments of one event up to three times (`_task`, `_count`, `_check_current`). Passing its result on would state the order once.
         verification: review T-05 check none — unavailable
  branch: feat/review-scope-summary
  base_branch: feat/low-priority-review-audit
  base_commit: df646c7bbb4893e723fd4e92fc1b3f764e65122f
  commits: f4f19aee730a0bfff070c8d993f7dbb2a4ac9730 test: describe the summary of one complete review scope, cd93b61679181e305716f7d90db60508a355720c feat: summarize a proven review scope by linked revisions, f12230d97f843bba9c3a4dee668253e9c284112d test: cover rule details of the scope summary, e8f0c1f3ebc0b0f67e21f5d72b1e1e0c2d53408d test: expect a summary to keep everything it stated before, d46fb8a00d5387c769876e5afcca7c9e0ef8a270 fix: withhold a summary when stated records changed or vanished, 8ffc052b37d33414b7cead84c0a8f5d62b1eaec9 test: expect late evidence to unblock a scope, d2dfc346747ce0b424ff5b1d6997c66fb1641b99 fix: let a verified review follow a provisional judgment, 8b2274b9811d74c7f944cab3054bdc8cf365f6c8 test: expect only the last judgment of a finding to count, 340e0f868b3ceca44e35e39bda1a446a6158784f fix: treat replaced and unnamed judgments as history, cd7dcec59fe3ce6846d5a7a6302369a3ab76c46b chore: update task records
  pr: none

T-06 | Ordered immutable journal | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — verdict DONE, criteria 4 of 4 met, 69 tests green, all findings repaired
  target_files: scripts/retro_journal.py, scripts/check-retro-journal.py
  blocker: none
  notes: difficulty 4 of 5. Every later proof of order rests on this format, also after a crash.
         tdd: unit — 57 tests with integration and contract parts, AC coverage 4/4
         tdd: red digest — AC-1 → ChainTests (10 tests), DamageTests except test_removed_last_record_needs_the_earlier_head and test_changed_last_record_and_new_chain_need_the_earlier_head; AC-2 → test_an_unexpected_head_writes_nothing, test_a_number_taken_before_the_install_is_a_stale_head, test_the_same_record_from_a_faster_writer_is_unchanged, test_one_of_two_writers_with_one_expected_head_succeeds; AC-3 → test_equal_retry_returns_the_saved_record, test_only_an_empty_private_regular_staging_file_is_ignored, test_foreign_entries, the other BoundaryTests, test_a_killed_writer_leaves_a_chain_that_a_retry_completes; AC-4 → test_removed_last_record_needs_the_earlier_head, test_changed_last_record_and_new_chain_need_the_earlier_head; edge → AppendTests, InputTests, DirectoryTests
         interface answers: records() → {status: unchanged, records: [{digest, record}], head}; head() → {status: unchanged, head}; append() → {status, head}, plus digest and record for appended and unchanged
         interface refusals: {status: journal_unavailable} and {status: journal_damaged, reasons: [one code]}, both without head. foreign_entry comes first, else the first defect by number: record_missing, record_invalid, unsupported_version, chain_broken, time_earlier, revision_order
         interface head: expected_head null means an empty journal, never "no expectation"
         interface order of append: invalid input, unavailable, damaged, equal retry, stale_head, conflict, stale_revision, clock_earlier. The loser of a race gets stale_head, also for the same key with another body
         interface retry: an equal kind, key, revision and body is unchanged for null and every head in the chain, whatever the time. An unknown head gives stale_head
         interface input: record_kind and key are nonempty text, body is an object, at most 256 fields in one object, 32 nesting levels and 1 MiB for the record. Malformed input raises ValueError
         interface lists: the canonical form sorts a few list paths such as measurements.input_cache_write inside a body, so a reader must not rely on the order of such a list
         architecture: entry for scripts/retro_journal.py proposed as a delta, not applied
         validation: NEEDS WORK, criteria 4 of 4 met by tests, two important findings
         important 1: a directory replaced after the chain was read and before `_install` opens it gives `appended` in the wrong place, for every record after the first. An empty replacement then holds only 00000002.json, and another healthy journal becomes chain_broken. `_publish` compares the opened directory with the path, never with the directory that was read. The test of this rule covers only the first record
         important 2: a socket or an own file with mode 0000 or 0200 under a record name gives journal_unavailable, not journal_damaged as step 3 and the module text say, and the caller is told to repeat the call. Writes are refused
         optional: a descriptor stays open when fstat or fdopen itself fails, a path object that returns no text can raise TypeError, and 1500 appends took 72 s because each one reads the whole chain
         verification: review T-06 check none — unavailable
         repair 1: the opened directory is used for every read, write and sync and is compared before the chain is read, before the install and at the end. Shown by the two tests of ReplacementTests
         repair 2: a socket or a file with another mode under a record name is record_invalid, a real reading error stays journal_unavailable. Shown by test_a_record_that_cannot_be_opened_is_damage_and_no_reading_error and test_a_reading_error_of_a_healthy_record_is_no_damage
         repair optional: closed descriptors, path objects without text, one byte over the limit and an unusual mask are tested. The growing cost of an append is named in the module text
         tdd: 11 tests added, 68 in all. No expectation of an earlier test changed. The fixture Disk counts more calls and can run an action
         untested: a foreign owner of a staging or record file, because creating one needs root
         recheck: NEEDS WORK for one sentence of text. Both important findings and all optional findings are repaired and confirmed by own reproductions, criteria 4 of 4 met
         important 3: the module text does not name the accepted limit that `append` with expected_head null saves the record again as the first one after an empty directory took the place of the journal. The caller has no earlier head then
         verification: review T-06 check none — unavailable
         limit: with expected_head null an empty replacement looks like a new journal and the first record is appended again, while the real head gives stale_head. Named in the text of append and pinned by test_an_empty_replacement_looks_new_only_without_the_earlier_head, 69 tests in all
         recheck 2: DONE. The limit is named correctly and pinned, no code changed since the last check
         Do Later: measure the time of the review operations on a long journal, and run the suite on Linux
         verification: review T-06 check none — unavailable
  notes: context-packet: implementer none — unavailable
  branch: feat/retrospective-review-journal
  base_branch: feat/retrospective-review-depth
  base_commit: 17f0be66cb56933ec50d4844b3a07f566751b116
  commits: 793a6282ccb4b60a593ab287a819c94bf00cfb96 test: describe the ordered journal of review records, e99efa7a899b35d078ce958a1730eef2b510183f feat: keep review records in an ordered immutable journal, 4db14627d5648970ffa85487d3aa8556e955c019 test: expect one directory for each journal operation, 7b3a1d998298ac9799dbcba5a8dc424d0d61c22e fix: keep every journal operation in one verified directory, d326dc36e14a0b04fef737442e2dcf0c506786ec test: pin the answer for an empty replaced journal, 51cb80bcc7468acb2378b3b53385017931925ef9 docs: name the limit of an empty replaced journal, 20edb1a726f6e51066ee6eaa4825710a0efe36c3 chore: update task records
  pr: none

T-07 | Guarded review operations | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — DoD met, 34 of 34 criteria verified at 5395a2cc by 289 review tests, 70 journal tests and two independent reviewers
  target_files: scripts/retro_review.py, scripts/retro_review_records.py, scripts/retro_review_results.py, scripts/check-retro-review.py, scripts/retro_journal.py, scripts/check-retro-journal.py
  blocker: none
  notes: difficulty 5 of 5. It joins six parts and three foreign interfaces and owns every proof of order.
         tdd: integration — 155 frozen tests with unit and contract parts, AC coverage 26/26
         tdd: red digest — AC-01 → test_ordinary_closure_gives_no_signal_after_the_critic; AC-02 → test_history_and_value_select_the_depth, test_cohort_has_to_be_saved_before_the_first_input; AC-03 → test_trial_needs_seal_hypothesis_and_grant_in_this_order, test_both_tails_of_the_distribution_can_be_tried, test_plan_with_two_factors_or_a_shared_copy_is_refused; AC-04 → test_general_claim_needs_a_fresh_task_and_an_authorized_second_project, test_decided_success_stays_open_for_a_later_replication, test_rejected_replication_ends_the_earlier_positive_status; AC-05 → test_escalation_does_not_need_a_journal_a_cohort_or_a_route, test_trial_of_a_lost_guarantee_needs_a_safe_case, test_stated_loss_warns_without_a_verifier_and_leaves_missing_data; AC-06 → test_cheaper_result_without_a_mandatory_review_is_refuted, test_coverage_states_become_safeguards, test_check_before_the_work_proves_nothing; AC-07 → test_three_views_of_a_trial_are_separate_and_can_be_built_again, test_without_an_exact_verifier_nothing_is_confirmed, test_work_before_the_frozen_plan_is_undecided, test_reported_digest_that_differs_is_a_conflict_of_the_recomputation; AC-08 → test_changed_hypothesis_keeps_the_spent_amount_and_needs_its_own_plan, test_spent_limit_permits_no_further_reservation, test_vanished_signal_keeps_the_reservation_from_starting, test_overrun_blocks_until_a_higher_revision_accepts_the_exact_debt, test_overrun_also_blocks_the_start_of_a_reserved_trial; AC-09 → SummaryTests; AC-10 → test_report_counts_one_miss_in_two_and_no_second_charge, test_report_without_answers_names_what_is_unknown; AC-11 → test_missing_baseline_and_lost_guarantee_have_the_critical_depth, test_trial_of_a_lost_guarantee_needs_a_safe_case; AC-12 → ScanTests, test_unknown_parent_or_disputed_closure_permits_no_positive_answer; AC-13 → test_unresolved_trial_blocks_a_restart_until_it_is_settled, test_reserved_trial_is_released_only_with_a_proof, test_expired_grant_does_not_prevent_a_settlement, test_trial_without_a_result_leaves_missing_data; AC-14 → test_draft_is_disclosed_only_after_the_seal, test_hypothesis_follows_seal_and_disclosure, test_rebuttal_leaves_the_seal_unchanged; AC-15 → test_interrupted_work_keeps_its_cost_and_stays_provisional; AC-16 → ImportTests; AC-17 → RouteTests; AC-18 → AuditTests; interface:review-operations → RecordTests, ReaderTests, RecomputationTests; edge → PolicyTests, InputTests and every other test
         tdd: red output — native run of python3 -I -B scripts/check-retro-review.py, all 155 tests fail on both Python versions because the review module does not exist
         tdd: frozen suite — SHA-256 a6062600cadce547f5a693e1409e586ed13cad87d3f1423fa2656cd6d7771429, unchanged until the first repair, which amended only the tests named below
         tdd: green output — native run of python3 -I -B scripts/check-retro-review.py, 289 tests pass on Python 3.13 and 3.12 in about 19 s
         tdd: 6 tests added after RED — RepeatTests (4), VerdictTests (2)
         tdd: repair RED — 75 tests added in LossTests, ClaimTests, ClosedKeyTests, GuardTests, SourceTests, ListingTests, SecondAnswerTests and VerdictTableTests. On the code before the repair 52 of them fail with 125 failed cases; the other 23 pin rules that no test had covered
         tdd: follow-up RED — 8 tests added in DisputeTests, all fail on the code before the follow-up. No frozen test changed. The fixtures check the canonical form of equal record bytes once in a run
         tdd: second repair RED — 30 tests added in RivalTests (6) and ReopenedTests (24). In their final form 20 of them fail with 31 failed cases on the code before the repair; the other 10 pin existing rules. Five of the 30 were added after the code for mutants that survived, and seven were corrected or extended after it. No frozen test changed. One fixture remembers the view of equal requests and compares the answers of the verifier again
         tdd: third repair RED — 11 tests added in ReopenedTests, one removed and one extended. On the code before the repair 8 of them fail with 16 failed cases; the others pin existing rules, and a wrong change of each pinned rule fails
         tdd: test amended — test_only_a_vanished_finding_gets_a_hypothesis_without_a_budget — replaced by test_opened_finding_takes_its_last_hypothesis_again_without_a_budget and test_other_hypothesis_of_an_opened_finding_needs_a_budget_or_is_refused, because a named finding that a trial has opened now also takes its last hypothesis again without a budget
         tdd: test amended — test_wrong_authorization_of_a_foreign_result_is_none — it also requires the gap candidate_loss_stated of an unproven foreign result
         tdd: fourth repair RED — 5 tests added in ReopenedTests. On the code before the repair 2 of them fail with 5 failed cases (check_missing); the other 3 pin existing rules. No frozen test changed
         tdd: journal follow-up — python3 -I -B scripts/check-retro-journal.py, 70 tests pass on Python 3.13 and 3.12. The new test test_a_staging_file_that_is_unlinked_while_it_is_described_is_no_damage failed with foreign_entry before the fix, which accepts a private staging file without a link as already removed
         tdd: test amended — test_overrun_blocks_until_a_higher_revision_accepts_the_exact_debt, test_overrun_also_blocks_the_start_of_a_reserved_trial — their second trial is a replication, because a second original is refused while the first can count
         tdd: test amended — test_general_claim_needs_a_fresh_task_and_an_authorized_second_project, test_decided_success_stays_open_for_a_later_replication, test_rejected_replication_ends_the_earlier_positive_status, test_task_of_an_earlier_hypothesis_is_no_fresh_task — project and authorization now agree with the evidence of their requests
         tdd: fixtures — a second series of the own project, and faster stages and journal reads; no assertion of another frozen test changed
         modules: retro_review_records.py holds policy, foreign readers, folded journal, guards and commit; retro_review_results.py holds the one reader of losses, recompute, the verdict of each trial and the decision; retro_review.py holds the operations and re-exports the readers, recompute and validate_policy. Imports go from retro_review to both and from results to records, never back
         interface: Review(read_policy, *, verify=None).<operation>(*, now, expected_head, **parts) → {status, reasons, result, escalations, head}; status is done, unchanged, refused, conflict, inconclusive or invalid. OPERATIONS maps each operation to its record kinds. An operation that writes nothing answers unchanged; scan, status, export_trials and audit_report answer done. A missing or unknown argument is invalid
         interface head: {value, reason} with the reasons journal_empty, journal_unavailable, journal_damaged and not_read. Only a digest, or null with journal_empty, may be passed on as expected_head; an omitted expected_head means no expectation
         interface escalation: {reason, event_id, finding_id, route, detail}; route is local_warning if the policy names none
         interface policy: review_policy with policy_id, revision, enabled, project_id, journal, registry, roles {author, coordinator, experimenter}, trial_budget, escalation {owner, route}, retention {confirmed, evidence_digest}, follow_up_days
         records: every body has policy {policy_id, revision, digest}; bodies marked * have request, the digest of the equal call
         records: review_cohort* cohort, cohort_digest; review_input* inputs, input, input_digest, sources, triage, packet, packet_digest, forecast_link; notice_route jobs, notices; critic_seal* seal, seal_digest, packet_digest; review_disclosure* event_id, draft_digest, seal_digest; review_hypothesis* event_id, input_revision, finding_id, hypothesis, hypothesis_digest, test, open_checks; review_rebuttal* rebuttal, rebuttal_digest, seal_digest
         records: trial_budget budget; every change of a trial has request (null where unused) and rows, and trial_reservation adds plan, grant, event_id, input_revision, finding_id, hypothesis_digest, role, task; trial_start grant; trial_release release; trial_unresolved note; trial_settlement settlement; trial_reconciliation ruling; trial_import has origin, rows, copies and no request; trial_recomputation trial_id, outcome_digest, result
         interface results: settle_trial adds losses and gaps (losses_unread, losses_incomplete, harm_unknown, plan_differs); status, scan and summarize add undecided_results with event_id, finding_id, trial_id, gap (result_not_decided, trial_conflicted, result_replaced, trial_changed), state, losses, gaps; audit_report adds withdrawn; conclude adds other_trials
         records: review_decision* inputs, decision, decision_digest, conclusion, other_trials (trial_id, state, hypothesis_digest, outcome_digest, stated_losses, gaps), reviewer, facts_digest; review_summary scope, summary; audit_plan* plan, plan_digest; audit_draw* draw, draw_digest; audit_answer* answer, answer_digest, expenses, withdrawn, confirmed_by; conflict record_kind, scope, saved_digest, offered_digest; reconciliation* offered_digest, evidence_digest, reconciled_by
         reading 1: intake derives subject, safeguards, expenses and gaps itself. A source of another task or project and interrupted work of another result give source_differs, an unreadable one is inconclusive. Interrupted work whose result is not known books no expense and is the gap result_unidentified. Every readable loss is warned, also beside a malformed part
         reading 2: a repeat needs the same policy digest and inputs, and a repeated reservation or start also a valid grant and the unchanged subject. Any new policy revision, also of the budget, therefore makes repeats of older calls inconclusive
         reading 3: an expected head is accepted if only records of the same call follow it. A record whose rows have changed since is no repeat. A writer that loses 25 times is refused with repeat_call
         reading 4: a conflict closes its event, scope, audit or cohort key until the owner of the escalation reconciles it; each saved conflict needs its own ruling. A closed cohort stops intake, reservation, start and a positive decision, while settlement, release and a negative decision stay possible. A summary names the closed events
         reading 5: one decision for each finding, input revision and hypothesis revision. A new revision with equal mechanism, factor, forecast, rejection condition, safeguards, rival, tests and stop rule keeps the hypothesis digest, so earlier trials count in the next decision, which names the first one as predecessor, if cohort, nature, metric and inputs are still those of their reservation (else trial_basis_changed). Any other revision starts anew with other_hypothesis_tried
         reading 6: a new hypothesis revision or a trial that ends after the last decision makes its finding undecided again in scan, status and beside the summary, until it is concluded. scan also lists a provisional decision whose closure is settled now. Every other change of a trial that the last decision has seen does the same, with the gap trial_conflicted, result_replaced or trial_changed; only the start of a reserved trial is none. The row that the decision has seen restores it, compared over all fields but the origin; every other row needs a new decision. A decision made during the conflict is followed by a new one after it
         reading 7: conclude without a seal needs without_critic and stays unverified. A doubt of the critic is the gap critic_doubt. The reasons of missing_data and unresolved_investigation are repeated in the gaps of the decision
         reading 8: a critic who has seen a draft of an event gives no seal for a later revision of it, nor for any input with the same draft digest
         reading 9: a verifier that raises gives verifier_unavailable without a record, and stated losses are still returned
         reading 10: a row that came from another register is not started here. A copy that a later register settled can be confirmed here, and the equal settle_trial then brings its experiment for the conclusion
         reading 11: an audit answer is confirmed by the owner or the coordinator, never by the auditor of the case. A withdrawn answer stays paid, can be given again, and the judge of the case neither confirms nor withdraws it
         reading 12: a stated loss is every hard loss, critical failure, worse safeguard and rejecting comparison of the candidate. It is warned at the settlement before every check, and again at each conclusion. Losses of another trial with the same or an unknown candidate block a success; those of another candidate are named. A summary is withheld if a later loss, trial_conflicted or result_replaced would stand beside a success
         reading 13: the project of a trial comes from its evidence. A stated project or authorization that differs or is missing permits no replicated or supported status, also for the own project. A foreign result whose authorization is missing or differs from the authority of its evidence is no result
         reading 14: a new original may follow one without a usable result. A usable result is one that was evaluated, whatever its verdict
         reading 15: names of safeguards with a colon in a part become a digest, and of two readings under one name the worse one counts
         reading 16: a call continues only on a head that its guards have read. If another writer has saved a record of the call, or any other one, the call starts again from a new reading
         reading 17: if the latest input does not name a finding that a trial has opened again, seal, disclose, propose and conclude accept the last input that names it. A summary names the finding as finding_not_repeated if a later input was decided, and also a finding of the latest input that waits there while another one is decided
         reading 18: a reserved trial does not start once its finding was decided with the same or a later hypothesis revision
         reading 19: an unknown holdout of any other trial that was not released, also of a reserved one, permits no replicated or supported status. The decision then has the gaps holdout_unknown and claim_not_broad
         reading 20: an opened finding that is decided already with its input and hypothesis revision needs a further revision, because the summary part takes two decisions of one input and hypothesis revision as a conflict. Its last hypothesis is accepted again without a look at the budget. Only the revision and the seal may differ, because the last hypothesis can belong to an earlier input with another seal. It is judged by the nature that the finding had when this hypothesis was new. It gives no new reservation: that needs the budget and every check of the present nature (else check_missing or check_unknown). A trial that is already reserved for the latest input can start again after it, within its own hold and with a checked grant; one of an earlier input never starts. Any other hypothesis needs its budget, and for a finding that the latest input does not name it is refused with hypothesis_not_repeated
         reading 21: a success of an earlier input holds a summary back with input_not_decided until the latest input of the event has any decision
         limit: only depths 1 and 2 can be audited. A closure without any observation has depth 2. A timeout is settled with one of the four reasons of the trial register
         limit: names of workers and the time of knowing an outcome are statements. Two registers that both reserved one trial can each start it. A confirmed older reserved copy can bring back a released trial. An experiment above the size of one record is refused
         limit: task inputs and expenses of a trial are not compared with those of its economic request. Without a readable policy no loss is warned; under a disabled one only status warns. scan, status, export_trials and audit_report never check the expected head, route and import_trials not without anything new. A late repeat of a withdrawal without an expected head withdraws an answer that was given again. A closure that changes in the registry between the reading and the record is found by the next operation
         target files: scripts/retro_journal.py and scripts/check-retro-journal.py are an accepted extension. The real process race of the review operations showed a false journal_damaged on a healthy journal, which only the journal module can end
         architecture: entries for the three modules proposed as a delta, not applied
  notes: context-packet: implementer none — unavailable
         validation: NEEDS WORK, first verdict before the findings of the second reviewer. Not met: interface:review-journal (repeat of a call with two records), interface:review-operations and interface:trial-register (false success, closed keys)
         validation: important 1 — a repeated reconcile_trial with the same copy and evidence after a new differing copy answers unchanged with the settled row, writes nothing, and the stored trial stays conflicted. Call.commit skips a step that equals the last record of its kind, although other records changed the row since
         validation: important 2 — the same content offered at a second record of one scope opens a conflict that reconcile never reaches, because it takes the first match of kind, scope and digest. The event stays closed for good, and the equal reconcile call answers unchanged
         validation: important 3 — an audit answer that was withdrawn and is given again is saved as done or answered unchanged, but the report ignores it, so a confirmed critical miss disappears
         validation: important 4 — conclude never compares the plan of the reservation with plan_digest of the row. After the confirmed copy names a plan with three tasks, a result for the own plan with two tasks gives conditional_success
         validation: important 5 — reserve_trial with a new budget and conclude with a trial write two records. After a lost answer the equal call with the same expected head is refused with stale_head although both records are its own
         validation: important 6 — a closed key does not stay closed. summarize accepts an event with an open conflict without naming it, and reserve, start and conclude go on with a cohort whose key is closed
         validation: optional — start accepts a grant without the safe case that the reservation needed, a critic who saw a draft can seal another event with the same draft digest, a trial can start after its finding was decided and its result is then not listed as undecided, equal repeats of a closed cohort key answer unchanged, a missing or unknown argument raises TypeError
         validation: optional — eight of 28 guard mutants survive the suite: the conflict guards of start, reserve, conclude, audit and of the cohort in intake, the latest input in conclude, the grant of the start and the factor of a plan
         validation: suite 161 of 161 on Python 3.13 and 3.12, frozen tests only extended. Own order model over 9457 random calls without a violation, 36 races of real processes without a doubled record, 72 interrupted runs with finding 5 only
         verification: review T-07 check none — unavailable
         validation: recheck 1 at e209dd7a, NEEDS WORK, before the findings of the second reviewer. All 11 findings of the first check are closed
         validation: critical 7 — two writers can break the budget and the order. If a rival has saved the equal trial_budget record and further records, Journal.append answers unchanged with the newest head, and Call._append takes this head although its guards never saw those records. Two reservations of 5 are both done under a limit of 5, two originals are reserved, a released trial is started, and a trial is started while its event is closed. The defect is older than the repair and the first check missed it
         validation: optional — a trial of a replaced hypothesis can still start after the later hypothesis was decided. A late repeat of a withdrawal without an expected head withdraws an answer that was given again. status, scan and export_trials ignore the expected head, and status warns about a loss under a disabled policy, but the limits in the module text say otherwise. A late finding whose signal has vanished can be decided only with a new input that states it again. The match of a ruling with its own conflict has no test
         validation: suite 244 of 244 on Python 3.13 and 3.12. Order model over 9702 calls and all 1728 conflict histories of four steps without a difference, every one of them resolvable. 72 interrupted runs without a finding. 45 mutants, 43 killed. The six amended tests keep their expectations
         verification: review T-07 check none — unavailable
         validation: DONE at 5395a2cc. 34 of 34 Acceptance Criteria are met and no critical or important finding is open. The closing evidence covers both reviewers
         validation: suites at 5395a2cc: review 289 of 289 and journal 70 of 70, each on Python 3.13 and 3.12. The deferred suites were not run
         validation: first reviewer, order, replay, interruption, races and authority. A rival writer inside a call gives the same result as the serial order, in 6484 comparisons at c010c7ad and 6096 at 5395a2cc, and no record was saved on an unread head. Critical 7 is closed: 23 rounds of paused real processes at 525c227c broke no limit, while 5 violations came up in 8 rounds at e209dd7a. 72 interrupted runs at 525c227c without a finding. No mutants were run for the last repair
         validation: second reviewer, as reported by the coordinator: 0 critical and 0 important at 5395a2cc. In 80 cases with a changing nature every opened finding was decided, no harmful result became a success and every loss was named. 400 random sequences gave no reservation or start without the checks of the present nature
         validation: Do Later: Name in the limits and test that `reserve_trial` refuses with `critic_not_independent` after a role change. Name in the limits that an opened finding then waits for the restored roles or a new input with another critic.
         verification: review T-07 check none — unavailable
  branch: feat/guarded-review-operations
  base_branch: feat/review-scope-summary
  base_commit: cd7dcec59fe3ce6846d5a7a6302369a3ab76c46b
  commits: a40300169c168012e615c1c2cdb052a5a8a0a42f test: describe guarded review operations over one journal, d60f2b9f4ab388e6933a2a26b587b4d38056d370 feat: join the review parts into guarded operations, d95ec5ccf49167de7a273c0061dbbca3fca2a5a0 test: cover repeated calls and verdict limits of a review, 6dc7d98a75352d8ef6cd362ff5e7eb450b137119 test: cover late losses, repeated steps and foreign evidence in review operations, f70e01f87f4a5e5946e7bbef77b7d44738bc1eea fix: warn about every stated loss and bind decisions to their evidence, 6c05c67a13555d043b30b918eff84c2ffb9ecf87 test: expect an open conflict to reopen a decided finding, e209dd7a077140afa088339bca41d0c352dbd522 fix: reopen a finding while a decided trial is in conflict, b572b89f87cbf58b36993b6e797fe04c061a1e31 test: cover unread records and reopened findings of the review, 525c227ceeffa196806935f969e7741827bad21c fix: guard every review record with the head that was read, 48adf9fcc2cb56597e6c6fe76d10357f735f24e0 test: describe a staging file that is removed while it is read, 546433f7eff4506204e98f5d2cc1b4c6dae33124 fix: accept a removed staging file in a healthy journal, 965fc9110f11c5667090df79d5b4ca789f0a0124 test: cover outdated successes and repeated hypotheses of a review, c010c7adc7556af583b5b72c6cab7020d72a0641 fix: withhold outdated successes and let opened findings be decided, da61ba42e6de440cef71e6f9adad053e88996e3f test: cover a repeated hypothesis after a changed finding, 5395a2ccfe336a54989fad7acaab355c29494179 fix: judge a repeated hypothesis by its original finding, c1a92b47d825174ed02f3a946e90e096e517ad62 chore: update task records
  pr: none

T-08 | Command, workflow, guide and registration | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met. The recheck after repair 2 is DONE, with 0 critical and 0 important findings and 3 optional proposals
  target_files: scripts/retro-review.py, scripts/check-retro-review-command.py, scripts/retro_review.py, scripts/check-retro-review.py, workflows/retro-review.md, docs/RETROSPECTIVE-REVIEW.md, docs/README.md, docs/PIPELINE.md, docs/USAGE.md, docs/reference/commands.md, docs/reference/manifest.json, scripts/README.md, scripts/check-lint-instructions.py, scripts/test-set.json, scripts/check-run-tests.py
  blocker: none
  notes: amendment — the command is the separate file scripts/retro-review.py with its own suite scripts/check-retro-review-command.py, because the operations already have about 1,200 lines. So eight suites are registered. In retro_review.py only one limit about a changed role of the critic is added
         difficulty 3 of 5. Little logic, but many shared files and text that must not promise more than the records prove.
         context-packet: implementer none — unavailable
         tdd: integration — 51 tests (50 in scripts/check-retro-review-command.py, 1 in scripts/check-retro-review.py), AC coverage 5/5
         tdd: red digest — AC-05 → EscalationTests, OutputTests; interface:review-operations → OperationTests, PolicyTests, ArgumentTests, InputTests; workflow → WorkflowTests, test_protected_body_and_status_stop_lines_survive_rule_migration, test_command_map_usage_and_invocations_agree, test_delivered_workflow_metadata_preserves_workflow_names_and_step_order; suites and guide examples → GuideTests, test_list_prints_the_initial_units_in_order, test_units_match_the_initial_commands; rollback → OperatingTests.test_manual_review_after_the_rollback_agrees_and_keeps_every_byte; critic with a changed role → ReopenedTests.test_critic_who_got_another_role_blocks_new_steps_until_a_way_out
         tdd: red command — `python3 -I -B scripts/check-retro-review-command.py`: 50 of 50 fail because the command, the workflow or the guide does not exist. With a stub outside the repository all 50 pass in 5.6 s on Python 3.13 and 3.7 s on 3.12
         tdd: test amended — RuleSourceMigration.test_protected_body_and_status_stop_lines_survive_rule_migration — the new workflow adds six stop lines to the closed list
         tdd: test amended — UNCHANGED_WORKFLOWS in scripts/check-lint-instructions.py — the new workflow is a utility
         tdd: test amended — ADDED_UNITS and DeliveredDefinitionTest.test_provisional_units_hold_the_starting_values — eight suites are registered with measured seconds
         tdd: test amended — DeliveredDefinitionTest.test_provisional_units_hold_the_starting_values — starting value of retro-review is 25 instead of 20 seconds — the suite will grow to about 24 seconds with the next leaf; retro-review-command is 9 instead of 7 — two tests were added and 8.8 seconds were measured
         tdd: test amended — GuideTests.test_every_example_works_as_a_reader_would_run_it — the fixture no longer prepares the registry, because the guide now creates everything that its example needs. The test is stricter
         tdd: test added — OperationTests.test_first_run_of_every_operation_that_can_write_saves_nothing, EscalationTests.test_refusal_after_a_record_of_another_caller_is_an_unknown_effect
         tdd: green — check-retro-review-command.py 52 OK, check-retro-review.py 290 OK, both on Python 3.13 and 3.12; DeliveredDefinitionTest 5 OK, four affected instruction tests OK, gen-docs check OK. The deferred suites and the full validator were not run
         architecture: delta proposed to the orchestrator, not applied (inventory and rows for the command and the workflow)
         validation: NEEDS WORK at 90dc8211 — 0 critical, 5 important. Partial: the criterion about the workflow and its stops. Step 4 (escalation before any write) and steps 5 and 7 (workflow and guide) are not fully met
         validation: important 1 — the guide (lines 27 to 29) and the head of the command say that every escalation is printed before the record and that nothing is saved if a line cannot be printed. An escalation that appears only in the second run, after a rival writer or a changed policy, is printed after the record. With a closed output the decision is saved, exit code 3
         validation: important 2 — after exit code 3 the guide says that the repeated call shows what is saved. If another record follows, the repeat with the last known head gives stale_head with exit code 1 although the own record is saved. Neither guide nor workflow says how to go on after stale_head
         validation: important 3 — the workflow has no way on for a claimed event at a stop, for an expired lease, for a reserved trial whose start-effect or start-trial is refused (release-trial is never named, and the open effect holds the event), and for a start whose only answer was lost (settle with nothing_ran is not named)
         validation: important 4 — the workflow says that the guide defines the inputs, but the fields of hypothesis, rebuttal, trial plan, grant, experiment, release reason, acceptance, notice, audit plan and answer are nowhere. A wrong one gives only input_invalid
         validation: important 5 — the guide says the example is missing_data because report and coverage are absent. With complete evidence it is missing_data too, with trial_missing
         validation: runs — command suite 52 of 52 and operations suite 290 of 290, each on Python 3.13 and 3.12; DeliveredDefinitionTest 5 of 5; three instruction tests OK; gen-docs check OK. The deferred suites were not run. 33 mutants, 23 killed, 10 survived
         verification: review T-08 check none — native-required
         repair 1: the 5 important findings and the notes on tests and texts are answered. Known limit: if the registry changes twice during a call, the closing answer can have an escalation whose reason was not printed before the record. The guide names it
         repair 1: tdd: red — 14 tests failed on the state of 90dc8211 for the missing behaviour or text. The other new tests pin behaviour that existed already
         repair 1: tdd: test amended — OperationTests.test_first_run_of_every_operation_that_can_write_saves_nothing — a run that looks for escalations now comes before each record, so a writing call has 3 runs, or 4 with two records. The exact run of each record is still compared
         repair 1: tdd: test amended — GuideTests.test_every_example_works_as_a_reader_would_run_it — the guide has ten more examples and a block that prints two digests. Reasons and digests are compared in addition
         repair 1: tdd: test amended — EscalationTests.test_escalation_of_a_part_beside_a_reserved_name_is_kept and OutputTests.test_program_with_a_closed_output_or_a_missing_module — more cases, no case removed
         repair 1: tdd: test amended — DeliveredDefinitionTest.test_provisional_units_hold_the_starting_values — retro-review-command is 11 instead of 9 seconds, as measured
         repair 1: tdd: green — check-retro-review-command.py 75 OK on Python 3.13 and 3.12, DeliveredDefinitionTest 5 OK, four instruction tests OK, gen-docs check OK. The deferred suites were not run
         repair 2: the critical point and the three important ones of the recheck are answered. A look that does not reach its own record permits none, and its answer is the answer of the call. Known limit as before: only the reason of an intake escalation can differ if the registry changes twice
         repair 2: tdd: red — 13 of 23 new tests failed on the state of 51ff8cae for the missing behaviour or text. The other new tests pin behaviour that existed already or kill a surviving mutant
         repair 2: tdd: test amended — DeliveredDefinitionTest.test_provisional_units_hold_the_starting_values — retro-review-command is 14 instead of 11 seconds, as measured. No other earlier test was changed
         repair 2: tdd: green — check-retro-review-command.py 98 OK on Python 3.13 and 3.12, DeliveredDefinitionTest 5 OK, four instruction tests OK, gen-docs check OK. The deferred suites were not run
         validation: DONE at 8bd60809 (third check) — 0 critical, 0 important. The 5 findings at 90dc8211 and the 4 of the recheck at 51ff8cae are resolved
         validation: runs — command suite 98 of 98 on Python 3.13 and 3.12, operations suite 290 of 290 on 3.13, DeliveredDefinitionTest 5 of 5, three instruction tests OK, gen-docs check OK. The deferred suites and the full validator were not run
         validation: probes — conclude, summarize, intake and reserve-trial with rivals and read faults at every look: no record without its printed escalation, no false status, head or exit code, and the repeated call finished every time. No mutant of the changed lines or of the four earlier survivors survived
         Optional: name reconcile-trial for a conflicted trial in the workflow. Say how to match a trial of status with its event. Mention that times may have a fraction of a second
         verification: review T-08 check none — native-required
  branch: feat/retrospective-review-command
  base_branch: feat/guarded-review-operations
  base_commit: c1a92b47d825174ed02f3a946e90e096e517ad62
  commits: 6a88a70ac8442b578be2bacea59c6727803c9069 chore: update task records, 9a3853e40c1a1c45e508261ba7b883dcdbabae72 test: describe the command, workflow and guide of a review, 054a91d97cde2cbde08152ac3975d71fed61e3c8 test: cover the first run of every review operation, 90dc8211fc6d02307cfbc9e43d325e7fdee0cc02 feat: offer the retrospective review as a command and workflow, df4210c7a9fc87d6cd4a6540cae95ca82a583891 test: cover late escalations, lost answers and input shapes, 51ff8cae15671ff8d90a17c3b88799b655914d2a fix: show every escalation before each record of a review, 579ec609acf7ca446b792dfe94a280c53e0d2418 test: cover looks that end early and the values of every input, 8bd60809603d72340ae0fddf1a0a6be21bbbd3bd fix: save a record only after a complete look for escalations, 501bffcc406f7076162c42aa1f8710d42138cf6b chore: update task records
  pr: none

T-09 | Reservation record of an imported trial | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — DoD met, 7 of 7 criteria verified, merged result with guide and workflow checked at d5f4c01a
  target_files: scripts/retro_review.py, scripts/retro_trials.py, scripts/check-retro-review.py, scripts/check-retro-trials.py, docs/RETROSPECTIVE-REVIEW.md, scripts/check-retro-review-command.py, workflows/retro-review.md
  blocker: none
  notes: added after the review of T-07. The planned decision registry needs it for its rule about an independently replicated benefit
         tdd: unit, integration, contract — 16 new tests (11 TakeoverTests, 5 AcceptanceTests) and the new function in the 3 existing input tests, AC coverage 7/7
         tdd: red digest — whole way → test_accepted_trial_is_judged_like_an_own_one, test_accepted_replication_in_another_project_supports_a_general_claim, test_later_copies_follow_the_rules_of_every_trial; refused rows → test_only_a_reserved_row_of_the_same_plan_and_cap_is_accepted, test_every_other_state_is_refused_with_its_own_reason, test_own_row_is_not_accepted_a_second_time, test_row_must_have_the_plan_and_the_cap; guards → test_every_guard_of_an_own_reservation_refuses_alone, test_plan_and_question_are_checked_as_for_an_own_trial, test_lost_guarantee_needs_a_safe_case_here_as_well, test_signal_grant_roles_and_plan_are_checked_as_at_an_admission; budget → test_accepted_reservation_uses_nothing_of_the_budget, test_reserved_row_of_another_register_is_accepted_as_it_is; repeats and rivals → test_equal_repeat_is_unchanged_and_other_content_is_a_conflict, test_rival_that_changes_the_row_makes_the_call_refuse; order → test_seal_and_hypothesis_are_older_than_the_accepted_reservation; existing tests → both whole suites
         tdd: red reason — operations answered inconclusive inputs_changed or refused duplicate_trial, and the pure rule did not exist
         tdd: test amended — test_row_must_have_the_plan_and_the_cap — the fixture wrapped complete amounts in an amount again, so the row was malformed. The rows now have equal cap and hold. The expected reason plan_mismatch is unchanged
         tdd: test amended — test_signal_grant_roles_and_plan_are_checked_as_at_an_admission — order of the cases only, for the line length
         the guide passage is returned in the report, because the guide is written in T-08. No interface of the architecture overview was changed here
         validation: NEEDS WORK at 3cde9413. All seven acceptance criteria are met and no code defect was found. Two important findings concern the module text of scripts/retro_review.py
         validation important 1: two sentences are untrue for an accepted trial. "A trial that was reserved for an earlier input never starts" — the other register can start it after a later input, a vanished signal or a decision, and its result then counts (conditional_success). "with all checks of an own reservation" — an open conflict or an open debt of another trial refuses an own reservation with trial_conflict or budget_debt, but not the acceptance. The text has to say that the start guards (current signal, no decision, valid grant, safe case) are left to the other register
         validation important 2: a missing limit. The saved grant cannot be renewed. If the other register starts under a renewed grant with another operator, the result never counts (missing_data with grant_mismatch), while the same case of an own trial counts. Offering the new grant here is a conflict that closes the event. Module text and guide have to name both
         validation optional: an equal repeat after an expired grant or a changed closure is refused, where an own one is inconclusive; a mere mistake in one argument closes the event until the owner rules, as the criterion demands; no test fails if the conflict closes the trial instead of the event, if the answer hides a debt, or if task or finding is missing from the request digest
         verification: review T-09 check none — native-required
         repair: test_equal_repeat_is_inconclusive_when_authority_or_inputs_have_changed failed first with refused instead of inconclusive. test_accepted_trial_belongs_to_one_finding, test_saved_grant_names_the_only_operator_of_an_accepted_trial and the added cases for task, event key and closed conclusion pin behaviour that was already right
         repair: a reserved row has spent nothing, so its debt is always null. The code now says so instead of a test
         tdd: test amended — test_equal_repeat_is_unchanged_and_other_content_is_a_conflict — one more case and two more assertions, none removed
         validation: DONE at b139cb6e. Both important points are corrected in the module text and in the guide passage. An equal repeat of an accepted trial answered like an own one in 342 calls after single and paired changes, wrote nothing and never hid a changed row. All 13 mutants of the changed lines fail a test. The steps of the guide passage work in order
         validation: the guide file itself and the result after the replay onto T-08 are not covered and need their own check
         Optional: another argument for an accepted trial closes the event until the owner rules, while an own reservation only answers inputs_changed. The criterion demands the conflict, so a milder answer needs a changed criterion
         verification: review T-09 recheck none — native-required
         guide: test_way_of_an_accepted_trial_is_stated and test_accepted_trial_is_left_to_the_later_register failed before the texts were changed. test_trial_of_the_later_register_is_accepted_and_judged_in_the_old_review pins behaviour that was already right
         validation: NEEDS WORK for the merged result at 81c6d984. The four replayed commits equal the accepted ones and nothing of T-08 is lost. All suites pass: review 304, command 78 and trials 98 on Python 3.13 and 3.12, DeliveredDefinitionTest 5, gen-docs --check. Two important findings concern workflows/retro-review.md only
         validation important 3: "End early with a claimed event", item 1, excepts only a trial that another register reserved. A trial that was reserved here and then handed over is released here, although only the later register changes it after the import. The next import puts it in conflict. The exception has to cover every trial after a takeover
         validation important 4: Step 4 does not say what follows if `reserve-trial` does not accept the trial of the later register. That register already holds it, `start-effect` still answers 0, and the trial starts and costs without ever counting. Without an acceptance (`done` or `unchanged`) no `start-effect` may follow, and that register must not start the trial and has to release it
         validation optional: the text tests of the workflow do not notice if `start-effect` moves behind the start, if another exit code permits the start, if the pointer in item 2 is missing or if the effect is settled before the trial has ended
         verification: review T-09 merged-check none — native-required
         repair: test_every_trial_is_left_to_the_later_register failed on 9 phrases before the workflow was changed. test_effect_of_a_foreign_trial_lies_between_acceptance_and_start pins behaviour that was already right
         tdd: test amended — test_accepted_trial_is_left_to_the_later_register — renamed to test_every_trial_is_left_to_the_later_register, because the rule now covers every trial. Its two phrases about the later register were replaced by stricter ones
         tdd: test amended — test_trial_of_the_later_register_is_accepted_and_judged_in_the_old_review — its two policies come from a shared helper, no assertion changed
         validation: DONE for the merged result at d5f4c01a. Important points 3 and 4 are corrected in Step 4 and in "End early with a claimed event". The command suite has 79 tests and passes on Python 3.13 and 3.12, DeliveredDefinitionTest 5 and gen-docs --check pass. Review 304 and trials 98 passed at 81c6d984, and their files have not changed since. All 21 mutants of the guide and workflow texts fail a test. No new improvement proposals
         verification: review T-09 merged-recheck none — native-required
         validation: DONE for the combination with the accepted T-08 at a37c75d6. No test of either side is lost, and the commits differ only in neighbouring lines. Review 304, command 102 and trials 98 tests pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 and gen-docs --check pass, and all 21 text mutants fail a test. With the new condition of Step 5 every ending in the later register leads to an acknowledged event
  branch: feat/imported-trial-reservation
  base_branch: feat/retrospective-review-command
  base_commit: 501bffcc406f7076162c42aa1f8710d42138cf6b
  commits: d35268f9f618b25aea704cdcc1b96fe6b0da2b84 test: describe the reservation of an imported trial, 294e95cf7d6540dd1f313848cb6a94902e2290be feat: accept a trial that another register has reserved, ef8ebd9b024077b14e60796217573f8b6fb214ef test: cover repeats of an accepted foreign reservation, cc3c703b252340e79051e4b80333e5f888214318 fix: answer an outdated repeat of an accepted trial as inconclusive, d0e53190d4a6dcef2ed116eb9df2229fef16200d test: run the handover of a trial register through the command, e11090046b5abd4b916eedb1e07a1d2c2629ca58 docs: describe the review of a trial from a later register, 876a5121a34b5fd7e8f7d8eac65d2497936be98b test: cover the order of an accepted trial with the observer, c92560d247a4c7c031a6568c7cfbc2fab701bfe1 docs: leave every trial to a register that has taken over, 2c8af9363f2ab2b922335ff95a32df55de2ceb5d chore: update task records, d4b54391dc92ac05f0e026470c75eeed588d3a14 chore: update task records
  pr: none

T-10-fix-review-guards | Guards between the parts of a review | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed after repair 1, all criteria met and all findings of the validation resolved
  target_files: scripts/retro_review.py, scripts/retro_review_records.py, scripts/retro_review_results.py, scripts/retro_audit.py, scripts/retro_trials.py, scripts/retro_summary.py, scripts/check-retro-review.py, scripts/check-retro-audit.py, scripts/check-retro-trials.py, scripts/check-retro-summary.py, scripts/check-retro-review-command.py
  blocker: none
         tdd: unit, integration, contract — 49 new and 2 rewritten tests, AC coverage 7/7
         tdd: red — on the unchanged modules: review 346 tests with 62 failures and no error, audit 70 with 9 errors for the missing argument, trials 102 with 9 failures for the missing function. No old test fails there. First red run before any code change: review 342 tests with 58 failures, audit 9 errors, trials 8 failures
         tdd: four tests of the review suite were added after the code to close gaps of mutants and ways on, and were then seen failing on the unchanged modules: test_opened_finding_without_a_critic_goes_on_with_a_further_input, test_miss_of_a_notice_is_listed_and_waits_only_with_its_task, test_notice_that_loses_its_task_still_holds_back_its_first_one, test_trials_of_another_finding_use_none_of_this_one
         tdd: four new tests pin behaviour that was already right and passed before: test_replication_that_waits_is_no_undecided_input, test_notice_without_a_review_is_new_work_and_holds_back_nothing, test_notice_that_was_counted_for_a_task_is_not_asked_for_another_one, test_opened_finding_takes_its_hypothesis_again_although_both_limits_are_used
         tdd: red digest — latest input → test_every_earlier_decision_waits_for_the_latest_input, test_every_finding_of_the_latest_input_needs_a_decision, test_no_failure_stands_in_for_the_latest_input, test_summary_waits_for_a_finding_beside_a_decided_one; late notice → test_cost_of_interrupted_work_reaches_the_summary_of_its_task, test_notice_holds_back_only_the_task_that_it_is_linked_to, test_undecided_notice_that_moves_to_another_task_has_a_way_on; roles in an audit → test_nobody_with_a_role_gets_a_packet_or_gives_an_answer, test_draw_is_not_saved_for_a_reviewer_with_a_role, test_answer_of_a_worker_who_has_a_role_is_shown_and_not_counted, UncountedTests; audit miss → test_confirmed_miss_opens_its_event_until_a_later_input_is_decided, test_withdrawn_miss_has_no_effect_until_it_is_given_again, test_saved_summary_stays_and_the_next_one_waits; seal and duration → test_seal_after_a_decision_without_a_critic_needs_a_further_input, test_repeated_conclusion_with_another_duration_is_unchanged; limits → test_held_and_spent_amounts_of_a_cohort_stay_within_its_budget, test_hypothesis_without_a_remaining_trial_needs_a_new_statement, test_repeated_statement_renews_no_trial, test_accepted_trial_needs_no_limit_but_counts_for_the_next_one, CohortBudgetTests; rivals → test_rival_between_reading_and_saving_never_passes_a_guard
         tdd: test amended — test_only_a_success_waits_for_the_latest_input — renamed to test_no_failure_stands_in_for_the_latest_input. A refuted decision and missing data now wait for the latest input too, which is stricter
         tdd: test amended — test_summary_names_a_finding_that_waits_beside_a_decided_one — renamed to test_summary_waits_for_a_finding_beside_a_decided_one. The summary is now refused until the second finding is decided, which is stricter
         tdd: test amended — test_closed_event_takes_no_further_offer — a conclusion with another duration is no conflict any more, so the conflict comes from another cause. The assertions are the same
         tdd: test amended — test_no_record_follows_a_look_that_ended_early in check-retro-review-command.py — one fixture line uses another cause instead of another duration for the same reason. The assertions are the same
         tdd: test amended — shared builders of check-retro-review.py — the cohort budget is 100 instead of 5 and the hypothesis permits 10 trials instead of 2, so that older tests with several trials stay within the limits that are now enforced. RivalTests.meanwhile takes a time. No assertion changed
         mutants: 61, of which 60 fail a test. The other one is equivalent, because a task name is never empty
         validation: NEEDS WORK — not met: the known cost of interrupted work is part of the summary or refuses it (partial), a trial is refused when the hypothesis has no remaining trial (partial), a confirmed missed level is visible and holds back a summary (partial)
         validation: important V-1 — a notice with an input but no decision that the registry links to several tasks, one of them in the scope, is in no field of the answer. The summary is issued without its known cost and its critical finding. The module text says that such a notice stays in `unassigned`, which lists decided events only. The same holds for a notice without any task
         validation: important V-2 — another number in `remaining_trials` renews a used limit, a lower one too. One hypothesis digest that first permitted 1 trial got 8 by changing between 1 and 2. Smallest correction: a later statement about the same digest can lower what is left and never raise it. The way on is a changed hypothesis
         validation: important V-3 — a confirmed critical miss opens nothing if a later input was decided before the miss was confirmed. status, scan and summarize do not name it, and the summary accepts the task. The words of the decision permit both readings, its first point does not. Smallest correction: only a decision after the confirmation closes the miss
         validation: optional V-4 — `conclude` that differs only in `without_critic` beside an existing seal is a conflict in both directions and closes the event until the owner rules, although the decision is the same
         validation: optional V-5 — no test covers `summarize` with an unreadable registry (a mutant survives, the code is right); a start does not compare the cohort budget after an overrun; a second cohort frozen before the first input gives the event another cohort budget; after a changed policy `draw_audit` gives nobody a packet (`policy_changed`, older behaviour)
         verification: review T-10 check none — native-required
         repair: red on 5ce8dfda — review 367 tests with 28 failures and 1 error in 19 tests, trials 103 with 1 error for the missing default. The only older test that fails there is the corrected test_repeated_statement_renews_no_trial
         repair: five new tests pass on 5ce8dfda, because they pin behaviour that was already right: test_summary_without_a_readable_registry_is_inconclusive, test_later_input_can_take_another_cohort_that_was_frozen_before_the_event, test_no_trial_runs_for_an_event_whose_task_can_change, test_event_with_a_task_is_not_unassigned, test_later_input_of_another_event_closes_no_miss
         repair: test_input_names_only_its_own_move_and_only_tasks_with_a_name and test_later_input_of_another_event_closes_no_miss were added after the code, for surviving mutants. The first one fails on 5ce8dfda
         repair: red digest — task of an event → EventTaskTests; no single task → test_event_without_a_single_task_is_named_beside_every_summary; smallest statement → test_no_order_of_statements_permits_more_than_the_smallest_open_one, test_lower_statement_counts_from_its_own_record; late miss → test_miss_opens_its_event_although_a_later_input_was_decided_before, test_later_input_that_was_deep_enough_before_closes_a_miss, test_miss_that_is_given_again_needs_a_decision_after_it; critic flag → test_flag_without_a_critic_changes_nothing_beside_a_seal, test_decision_without_a_critic_is_not_repeated_as_a_sealed_one; start → test_start_needs_the_budget_of_its_cohort_after_an_overrun
         tdd: test amended — test_hypothesis_without_a_remaining_trial_needs_a_new_statement — renamed to test_hypothesis_without_a_remaining_trial_needs_a_changed_one. It pinned that a higher number renews a used limit, which empties the limit
         tdd: test amended — test_repeated_statement_renews_no_trial — its last step pinned that a lower number gives one more trial, for the same reason
         tdd: test amended — test_accepted_trial_needs_no_limit_but_counts_for_the_next_one — its next trial needs a changed hypothesis, because a raised number has no effect. The assertion is the same
         tdd: test amended — test_miss_of_an_input_that_was_reviewed_again_opens_nothing — replaced by the three tests about a late miss. It pinned that any earlier decision of a later input closes a miss that nobody knew then
         mutants of the repair: 48, of which 46 fail a test. One changes only the digest of a repeated conflict of an older journal. One changes only the order of two names, which a set can also give by chance
         validation: recheck after repair 1 on 511b2dda — DONE, all seven criteria met, V-1 to V-7 resolved. Eight suites pass on Python 3.13 and 3.12 (1015 tests each), the red replay on 5ce8dfda gives the recorded 28 failures and 2 errors, 17 of 18 own mutants fail a test and the other one is equivalent. Journals of both earlier revisions stay readable and get no new conflict
         validation: V-8 stays as decided — after a policy change `draw_audit` gives nobody a packet, and the guide has to name it
         Do Later: After any policy change `draw_audit` answers `policy_changed` for every reviewer, so a changed role stops the packets of a drawn audit. `record_audit` still works. A milder rule needs a decision about which policy a saved draw belongs to.
         Optional: `status` lists `audit_misses` but not `moved_tasks`, because it does not read the registry. Under a disabled policy the owner cannot list moved events.
         verification: review T-10 check none — native-required
  branch: fix/review-guards-between-parts
  base_branch: feat/imported-trial-reservation
  base_commit: d4b54391dc92ac05f0e026470c75eeed588d3a14
  commits: d8e4ad726f3daac81312f212ba60c402084a4837 chore: update task records, 2d8fa846965b005e012edc41bb3163da2f6fd8e1 test: describe the guards between the parts of a review, 5ce8dfda8db7f92c1e171cba095d9ea2ec22da81 fix: hold back summaries, audits and trials that the journal contradicts, 16d91b5466a5a6d10014737ca46692ba980ccb88 test: cover moved links, renewed limits and late audit misses, 511b2dda7866a26c102d19c8aceffbca8f7e97f7 fix: keep the first task of an event and the lowest stated trial limit, 309ef242bbae43c04d72525334382faf492b7a8d chore: update task records
  pr: none

T-11-fix-critic-packet | Metric of the bounds in the packet of the critic | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — DoD met, 4 of 4 criteria verified at 88663454, packet and depth table agree on every baseline, no critical or important finding
  target_files: scripts/retro_assessment.py, scripts/check-retro-assessment.py, scripts/check-retro-review.py
  blocker: none
         tdd: unit, integration, contract — 7 new tests in PacketTests. Criteria 2 and 3 are covered. Criterion 1 is covered except for an observation of another unit, which the record format cannot show. Criterion 4 is open for one guide example
         tdd: red — check-retro-assessment.py: 8 of 89 tests failed on the unchanged module, 6 new and 2 amended, because the packet had no metric, no gap for a value and no check of the whole cohort. test_withheld_part_of_a_cohort_changes_only_its_digest pins behaviour that was already right
         tdd: test amended — test_packet_of_a_skipped_review_holds_facts_and_criteria_only — the bounds have the metric, each observation has a gap, and cohort.metric is no withheld name any more
         tdd: test amended — test_missing_cohort_or_value_stays_unknown — without a cohort baseline_missing stands beside cohort_missing, as in the depth table. No expected gap was removed
         tdd: green — check-retro-assessment.py 89, check-retro-triage.py 84 and check-retro-review.py 304 OK on Python 3.13 and 3.12. 22 of 22 mutants detected
         tdd: open — check-retro-review-command.py 101 of 102 on both versions: GuideTests.test_every_example_works_as_a_reader_would_run_it fails, because the seal example of the guide names the old packet digest. The new one is e50c45bb54bfacd54568a28e046bf433bfb9e2e16fc6d0f561a13a712992221f. With it all 102 tests pass in a copy on Python 3.13. The guide belongs to T-12
         interface: facts_packet — cohort.value has metric, unit and direction. Each observation has gap, null or baseline_missing. evidence.gaps has baseline_missing if one observation has it or none exists
         reading: the gap follows retro_triage.position, so an unknown value or an unknown part of the bounds has it as well. The packet refuses a cohort that the depth table refuses
         limit: an observation states no unit, so a value of the same metric in another unit cannot be noticed. A label inside the name of a metric is shown
  notes: amendment — the unit part of the first criterion is a named limit: an observation states no unit, so the same metric in another unit cannot be noticed by packet or depth table, and a new input field is out of scope. The one failing guide example gets its new digest in the next leaf
         validation: DONE at 88663454. All 4 criteria are met, the first with the amended limit of the unit. Packet and depth table agreed in 30000 random cases with 29474 observations, including unknown values, a null cohort and no observation, and accepted or refused the same cohorts. Without the metric of the cohort and the gaps every packet equals the one of the previous revision, and each gap follows from shown parts only
         validation: a journal of the previous revision stays usable. Its saved input, seal, settled trial and audit draw were continued with the new code. record-cohort already refuses every cohort that the packet refuses now, so no review stops that worked before
         validation: assessment 89, triage 84 and review 304 pass on Python 3.13 and 3.12, audit 67 on 3.13. The command suite has the one known failure of the guide example, and with the new digest all 102 pass in a copy. 14 of 16 own mutants fail a test
         Optional: no test fails if the metric is compared by a part of its name instead of the whole name
         verification: review T-11 check none — unavailable
  notes: coordinator: replayed onto the guards between the parts without a conflict. Assessment and review suites pass on the joined state
  branch: fix/metric-in-the-critic-packet
  base_branch: fix/review-guards-between-parts
  base_commit: 309ef242bbae43c04d72525334382faf492b7a8d
  commits: 5ad0155721719184bab423ce55b3046727d963f5 test: describe the metric and the gaps in the packet of the critic, 40f0b057cb0bba762226526af6db9a97155872b8 fix: show the critic which metric the cohort bounds belong to, b1277563d8d81c1bdb23d87a3c974ccf6678d09e chore: update task records
  pr: none

T-12-fix-decision-reader | Reading a saved decision and explained reasons | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — DoD met, 6 of 6 criteria verified at 3c256330, stale digests of the guide corrected in repair 1, no critical or important finding
  tdd: red — review suite 387 tests, 26 failures and 84 errors for the missing operation and status fields. Command suite 109 tests, 54 failures for the missing texts, reason table and guide row
  tdd: green — review suite 392 and command suite 109 on Python 3.13 and 3.12. Triage, assessment, trials, audit, summary and journal pass on both
  tdd: test amended — own new test of a lost event — half of it assumed that intake takes an event unknown to the registry, which it refuses. Removed before the implementation
  tdd: test amended — OPERATIONS, every_call, OperationTests, test_operations_that_do_not_compare_the_head, test_operating_points_are_stated — the closed lists name the new operation
  tdd: test amended — test_every_example_works_as_a_reader_would_run_it — ten answers and event.json, because the example now reads its decision
  tdd: test amended — own new tests — the later register expects exactly finding_reopened, the module list of passed codes excludes the delivery report, and the summary text is looked up in its own section
  tdd: tests added after green — three for ways on that already worked, two against surviving mutants
  tdd: mutants — 38 of the reader, the status rows, the reason table and the texts. Three survived at first and now fail
  tdd: red digest — reader → DecisionReaderTests, OperationTests, test_operations_that_do_not_compare_the_head; ways on → WayOnTests; reason table → test_every_code_has_exactly_one_row, test_every_row_has_a_meaning_and_a_way_on, test_every_module_that_passes_codes_on_is_known, test_new_code_is_found_wherever_it_stands; guide → test_every_example_works_as_a_reader_would_run_it, test_every_printed_digest_is_the_one_of_its_content, test_table_of_the_operations_is_complete, test_reader_of_a_decision_is_described, test_ways_on_and_limits_are_stated, test_operating_points_are_stated; workflow → test_every_dead_end_has_its_way_on, test_every_document_is_found_from_an_installed_copy, test_every_claimed_event_has_a_way_on, test_every_trial_is_left_to_the_later_register
  tdd: repair red — command suite 111 tests, 27 failures on Python 3.13 and 3.12. Five new tests of the review suite pin behaviour that was right already
  tdd: repair green — review suite 397 and command suite 111 on Python 3.13 and 3.12
  tdd: test amended — test_every_claimed_event_has_a_way_on, test_every_trial_is_left_to_the_later_register, test_every_dead_end_has_its_way_on — the workflow names documents by the source root and no longer by relative links
  tdd: test amended — test_every_example_works_as_a_reader_would_run_it — it also runs four later examples with their printed digests
  tdd: repair mutants — 13 of digests, kept task, single and hyphenated codes, anchors and texts, all killed
  interface: decision — event_id, task_id, decisions, undecided, undecided_results, audit_misses, moved_tasks. Exact text in the module docstring
  interface: status decisions — adds task_id, version, provisional, positive_allowed, gaps
  target_files: scripts/retro_review.py, scripts/retro_review_records.py, scripts/retro-review.py, scripts/check-retro-review.py, scripts/check-retro-review-command.py, docs/RETROSPECTIVE-REVIEW.md, workflows/retro-review.md, scripts/README.md, scripts/test-set.json, scripts/check-run-tests.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         validation: NEEDS WORK at 42eefc03. All acceptance criteria are met, but one important defect is open
         Important: docs/RETROSPECTIVE-REVIEW.md lines 595 and 609. The new packet digest of the seal example changes the seal digest to d67e25d216af48fdb599d39d1455f9e1e7b3cd68f122d4a0bb9f813171921c4f. The examples of the rebuttal and the hypothesis keep a257b2b0…, so rebut and propose refuse them with seal_differs, although the guide says that the examples belong together. With the new digest both are done. The suite sets the digest itself and hides this
         Optional: a decision about a finding that the latest input does not name stays input_replaced after the documented steps. "A refused step has saved nothing" omits a call that ends between two records. Links of the workflow to the guide are dead in an installed copy. The check of the reason table misses a code of a single word or with hyphens in gaps.add, and one of a single word in inconclusive. No line `tdd: red digest`, but both suites are unchanged since the commit of the tests
         validation: 699 random histories with trials, conflicts, corrections and policies and 160 with audits and moved notices gave no present decision that conclude, status or scan contradicts
         verification: review T-12 check none — unavailable
         recheck: DONE at 3c256330. The printed digests of the examples fit their content, and rebut and propose take them as printed. With complete evidence the trial, release, settlement, nothing-ran and summary examples work as printed too. The head after a refusal between two records is the new one, and the repeat with it succeeds. The cases under "Read a decision", the scan before summarize and the document paths are true
         recheck: review 397 and command 111 pass on Python 3.13 and 3.12, the six other suites on 3.13. The three mutants of single and hyphenated codes and the one of the kept task fail a test now
         Optional: moved_tasks in the wording of the scan before summarize, codes added by a set operator, digest of the audit answer example, scope of an earlier input
         verification: review T-12 check none — unavailable
  branch: fix/saved-review-decisions
  base_branch: fix/metric-in-the-critic-packet
  base_commit: b1277563d8d81c1bdb23d87a3c974ccf6678d09e
  commits: 3e11a0161458ad58a05c75b66b77080154eb82fc test: describe reading a saved decision and the table of reasons, de6b7caa4bd9346c33a61e1c78ce116b472a1927 fix: let a reader ask whether a saved review decision still holds, 42eefc03320b25f211a5ebda48adcf6a8735a1a7 docs: explain every reason code of a review with its way on, 34d48b42ea6c23c81a64f090847cfa6968ae9f65 test: run the later examples of the review guide as printed, 3c2563303e3fd0141704c0bc495211ceee08e616 docs: correct the examples of a review and name documents by the source root, 86ab62f14e7b650ad5697ebf62eb5218882f7e1b docs: record which open work holds back a review summary, 5a0d190fce9e2e767d8300b7d9e28b62ddbfac8f chore: update task records, 85640619499a1a51d78208c4bfb5b7b020d7988b test: expect the review workflow among the readers of the phase contract, 15a1064c6c9a9af553d439c2f24fbfaca7dbc0ef docs: record the validated retrospective review
  pr: none

## Improvement Proposals (T-01)

### Do Now
None

### Do Later
None

### Optional
- `scripts/retro_triage.py`: six word checks in `_check_answers` and `_check_finding` (status, reason, action, trial, gaps, row) and the constants `REASONS` and `STATUSES` change no answer, because the final comparison refuses the same values with `ValueError`. The type checks of depth and flags must stay.

## Improvement Proposals (T-06)

### Do Now
None

### Do Later
- Measure the review operations on a journal with about 1500 records. Each append reads the whole chain, and 1500 appends took 72 s before the repair, so an operation with several appends pays this several times.
- Run the suite on Linux, where publication uses another system call. All runs so far were on macOS.

### Optional
None

## Improvement Proposals (T-02)

### Do Now
None

### Do Later
None

### Optional
- Refuse a released trial that carries a result. The register never makes one, but `conclude` accepts it and does not show a rejected verdict in it.
- Keep a minus, a decimal point and a percent sign when rival and mechanism are compared. Now "by -5" equals "by 5" and "1.5" equals "15", so a real rival gets `rival_not_distinct` until its author rewords it.

## Improvement Proposals (T-03)

### Do Now
- Add tests for three rules that hold but that no frozen test protects: a reserved copy beside a conflicted one gives `trial_started`, a second expense without the basis of the trial gives `basis_mismatch`, and copies with equal amounts give the same row in any order. — applied
- Say in the module docstring of `scripts/retro_trials.py` that a register cannot see a start in another one. Two registers that hold the same reserved row can both answer `done`, and their equal rows then merge without a conflict. — applied

### Do Later
- In the operations leaf, compare the digest of the plan given to `check_result` with `plan_digest` of the row. The trial ID does not cover `tasks`, so a plan with fewer tasks hides a missing outcome. — documented in the module docstring, open for the operations leaf
- In the operations leaf and the guide, let only one register start an imported reserved trial. — documented in the module docstring, open for the operations leaf and the guide

### Optional
- Compare the operator of a result with the grant or the roles. At present `check_result` ignores it. — applied
- Refuse to confirm a reserved copy beside a released one. The confirmed copy brings back a hold and is not counted against `max_trials` at its start. — not refused, documented as a limit in the module docstring
- Read `reported_digest` before `recompute` runs, so that a function that edits the original result cannot change the comparison. — applied

## Improvement Proposals (T-05)

### Do Now
None

### Do Later
None

### Optional
- `_chains` sorts the judgments of one event up to three times (`_task`, `_count`, `_check_current`). Passing its result on would state the order once.

## Improvement Proposals (T-07)

### Do Now
None

### Do Later
- `reserve_trial` refuses with `critic_not_independent` if the policy has given the critic of the seal another role since. The refusal is right, but neither the module text nor a test names it. Assigned to T-08: one sentence under the limits and one test.
- After such a role change an opened finding cannot be decided until the roles are restored or a new input names it with another critic. Assigned to T-08 with the same sentence and test.

### Optional
None

## Improvement Proposals (T-08)

### Do Now
None

### Do Later
None

### Optional
- `workflows/retro-review.md`, "End early with a claimed event": name `reconcile-trial` for a conflicted trial. `settle-trial` refuses it with `trial_conflict`, and only the guide names the way on.
- `workflows/retro-review.md`, Step 5: say how to match a trial with its event. The rows of `trials` in `status` have a trial ID but no event ID, so a new session has to know the ID from its own calls or from the effect in the observer.
- `docs/RETROSPECTIVE-REVIEW.md`, table of shared values: say that times may also have a fraction of a second.

## Improvement Proposals (T-09)

### Do Now
None

### Do Later
None

### Optional
- `reserve_trial` closes the event if an accepted trial is offered with another role, grant or project, even by mistake. An own reservation answers `inputs_changed` and saves nothing. A milder answer needs a changed criterion.

## Improvement Proposals (T-10)

### Do Now
None

### Do Later
- After any policy change `draw_audit` answers `policy_changed` for every reviewer, so a changed role stops the packets of a drawn audit. `record_audit` still works. A milder rule needs a decision about which policy a saved draw belongs to.

### Optional
- `status` lists `audit_misses` but not `moved_tasks`, because it does not read the registry. Under a disabled policy the owner cannot list moved events.

## Improvement Proposals (T-11)

### Do Now
None

### Do Later
None

### Optional
- Add a case with a metric whose name is a part of the metric of the cohort, for example `cost` beside `cost_per_result`. The code compares whole names, but no test fails if it compares a part or a common beginning.

## Improvement Proposals (T-12)

### Do Now
None

### Do Later
None

### Optional
- `docs/RETROSPECTIVE-REVIEW.md`, Tasks and totals of a summary: say that `scan` has to list nothing under `closures` and `signals` for the tasks of the scope. A row of `moved_tasks` stays for good and holds back no summary, so "show nothing" is too strict.
- `scripts/check-retro-review-command.py`, `own_codes`: a single word that enters a set by an operator, for example `gaps |= {"late"}`, is not found.
- `scripts/check-retro-review-command.py`, `test_every_printed_digest_is_the_one_of_its_content`: its comment says that the run compares every `packet_digest`. The one in `answer.json` is an invented value that no test compares.
- `scripts/check-retro-review.py`: add an earlier input with another cohort whose key is in conflict. No test fails if `decision` looks at the cohort of the latest input instead. `is_present` is false in both cases.

## Final Verification
verification-record: {"observed_at": "2026-12-31T19:10:46Z", "source_tips": {".": "85640619499a1a51d78208c4bfb5b7b020d7988b"}, "provenance": "Independent task-wide reviewers for the contract and for the code. The orchestrator, whose only change to code is one entry in a closed list of the lint suite, ran the commands once on 5a0d190f and repeated the lint suite after that change, the only later one.", "coverage": "The complete change on macOS with Python 3.13.18, the eight new suites also with Python 3.12. The offline golden suite is not in this list: 43 of its 323 tests fail on macOS, see Failed attempts. Only result lines of the combined output are kept as stdout. Not covered: Linux, Python 3.11, scripts/run-tests.sh, which supports only Linux, a power loss, live data, a real critic, a paid trial and the private hygiene patterns. Four more suites ended with one failed test each and are listed below under Failed attempts, not here.", "commands": [{"argv": ["python3", "-I", "-B", "scripts/check-retro-triage.py"], "exit_code": 0, "stdout": "Ran 84 tests in 0.302s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-triage.py"], "exit_code": 0, "stdout": "Ran 84 tests in 0.298s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-assessment.py"], "exit_code": 0, "stdout": "Ran 89 tests in 0.592s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-assessment.py"], "exit_code": 0, "stdout": "Ran 89 tests in 0.599s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-trials.py"], "exit_code": 0, "stdout": "Ran 103 tests in 2.168s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-trials.py"], "exit_code": 0, "stdout": "Ran 103 tests in 2.179s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-audit.py"], "exit_code": 0, "stdout": "Ran 70 tests in 0.164s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-audit.py"], "exit_code": 0, "stdout": "Ran 70 tests in 0.170s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-summary.py"], "exit_code": 0, "stdout": "Ran 137 tests in 1.295s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-summary.py"], "exit_code": 0, "stdout": "Ran 137 tests in 1.236s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-journal.py"], "exit_code": 0, "stdout": "Ran 70 tests in 6.312s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-journal.py"], "exit_code": 0, "stdout": "Ran 70 tests in 5.054s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-review.py"], "exit_code": 0, "stdout": "Ran 397 tests in 29.227s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-review.py"], "exit_code": 0, "stdout": "Ran 397 tests in 29.555s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-review-command.py"], "exit_code": 0, "stdout": "Ran 111 tests in 16.579s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-review-command.py"], "exit_code": 0, "stdout": "Ran 111 tests in 10.834s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-economics-protocol.py"], "exit_code": 0, "stdout": "Ran 151 tests in 1.272s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-economics-ledger.py"], "exit_code": 0, "stdout": "Ran 119 tests in 5.664s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-economics-statistics.py"], "exit_code": 0, "stdout": "Ran 87 tests in 1.026s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-economics-planning.py"], "exit_code": 0, "stdout": "Ran 151 tests in 4.632s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-economics-decision.py"], "exit_code": 0, "stdout": "Ran 129 tests in 20.155s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-economics-report.py"], "exit_code": 0, "stdout": "Ran 396 tests in 129.118s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-testing-pilot.py"], "exit_code": 0, "stdout": "Ran 10 tests in 0.190s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-decision.py"], "exit_code": 0, "stdout": "Ran 97 tests in 2.229s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-runtime.py"], "exit_code": 0, "stdout": "Ran 92 tests in 6.260s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-records.py"], "exit_code": 0, "stdout": "Ran 92 tests in 35.288s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-provider.py"], "exit_code": 0, "stdout": "Ran 106 tests in 22.037s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-resume.py"], "exit_code": 0, "stdout": "Ran 128 tests in 31.212s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery.py"], "exit_code": 0, "stdout": "Ran 88 tests in 36.772s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-events.py"], "exit_code": 0, "stdout": "Ran 82 tests in 3.641s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-sweep.py"], "exit_code": 0, "stdout": "Ran 63 tests in 0.979s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-dry-run.py"], "exit_code": 0, "stdout": "Ran 4 tests in 0.749s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-reads.py"], "exit_code": 0, "stdout": "Ran 64 tests in 4.025s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-boundary.py"], "exit_code": 0, "stdout": "Ran 110 tests in 9.454s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-closure.py"], "exit_code": 0, "stdout": "Ran 169 tests in 35.129s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-observer.py"], "exit_code": 0, "stdout": "Ran 173 tests in 42.705s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-phase-finalize.py"], "exit_code": 0, "stdout": "Ran 198 tests in 92.476s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-safety.py"], "exit_code": 0, "stdout": "Ran 30 tests in 25.732s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-workflow.py"], "exit_code": 0, "stdout": "Ran 103 tests in 98.021s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-worktree.py"], "exit_code": 0, "stdout": "Ran 67 tests in 218.151s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-closure.py"], "exit_code": 0, "stdout": "Ran 23 tests in 6.259s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-cleanup.py"], "exit_code": 0, "stdout": "Ran 60 tests in 197.715s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-integration.py"], "exit_code": 0, "stdout": "Ran 73 tests in 305.933s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-handoffs.py"], "exit_code": 0, "stdout": "Ran 71 tests in 126.500s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-state.py"], "exit_code": 0, "stdout": "Ran 66 tests in 43.086s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-workflows.py"], "exit_code": 0, "stdout": "Ran 21 tests in 1.201s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-workspace.py"], "exit_code": 0, "stdout": "Ran 91 tests in 292.463s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-knowledge.py"], "exit_code": 0, "stdout": "Ran 146 tests in 0.982s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-git.py"], "exit_code": 0, "stdout": "Ran 19 tests in 8.671s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-locks.py"], "exit_code": 0, "stdout": "Ran 73 tests in 146.450s\nOK (skipped=1)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-delivery-cost.py"], "exit_code": 0, "stdout": "Ran 391 tests in 81.091s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-rebuild.py"], "exit_code": 0, "stdout": "Ran 134 tests in 443.186s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-obligation-coverage.py"], "exit_code": 0, "stdout": "Ran 423 tests in 13.326s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-runtime-qualification.py"], "exit_code": 0, "stdout": "Ran 15 tests in 7.761s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-composite-run.py"], "exit_code": 0, "stdout": "Ran 65 tests in 128.258s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-repair-episode.py"], "exit_code": 0, "stdout": "Ran 103 tests in 569.164s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-controller-step.py"], "exit_code": 0, "stdout": "Ran 169 tests in 343.901s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-host.py"], "exit_code": 0, "stdout": "Ran 12 tests in 0.001s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-numbers.py"], "exit_code": 0, "stdout": "Ran 48 tests in 70.672s\nOK (skipped=3)", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-deployment.py"], "exit_code": 0, "stdout": "Ran 3 tests in 6.820s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-testing-candidate.py"], "exit_code": 0, "stdout": "Ran 15 tests in 71.337s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-testing-workflows.py"], "exit_code": 0, "stdout": "Ran 5 tests in 78.434s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-parallel-execution.py"], "exit_code": 0, "stdout": "Ran 17 tests in 0.901s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-knowledge-inventory.py"], "exit_code": 0, "stdout": "Ran 4 tests in 2.733s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/lint-instructions.py"], "exit_code": 0, "stdout": "info reserved-names-absent claude\ninfo reserved-names-absent codex", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-lint-instructions.py"], "exit_code": 0, "stdout": "Ran 133 tests in 151.734s\nOK (skipped=1)", "stderr": ""}, {"argv": ["bash", "scripts/measure-context.sh", "check", "--root", "."], "exit_code": 0, "stdout": "Instruction check: passed", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-tiering.py"], "exit_code": 0, "stdout": "Ran 291 tests in 79.836s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-gen-docs.py"], "exit_code": 0, "stdout": "Ran 16 tests in 5.557s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-run-tests.py"], "exit_code": 0, "stdout": "Ran 266 tests in 160.780s\nOK (skipped=88)", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-install.py"], "exit_code": 0, "stdout": "Ran 16 tests in 16.522s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-deploy-skills.py"], "exit_code": 0, "stdout": "Ran 101 tests in 256.671s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-query.py"], "exit_code": 0, "stdout": "Ran 112 tests in 3.573s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-inventory-amendment.py"], "exit_code": 0, "stdout": "Ran 5 tests in 67.901s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-oracle.py"], "exit_code": 0, "stdout": "Ran 27 tests in 23.201s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard.py"], "exit_code": 0, "stdout": "Ran 6 tests in 0.144s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-production.py"], "exit_code": 0, "stdout": "Ran 2 tests in 0.005s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-regressions.py"], "exit_code": 0, "stdout": "Ran 24 tests in 0.100s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-allowlist-guard.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.086s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-external-source-guard.py"], "exit_code": 0, "stdout": "Ran 5 tests in 2.859s\nOK", "stderr": ""}, {"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "OK\n  Passed: 1011\n  Failed: 0\n  Skipped: 2", "stderr": ""}]}

### Failed attempts
- In the same run `check-capture-output.py` (187 tests), `check-context-pack.py` (128), `check-scoped-verification.py` (214) and `check-finalization-record.py` (78) returned 1. Each has exactly one failure: the architecture record names 221 Python files and the tree has 239, and it names 47 workflows where the tree has 48.
- Cause: a specification worktree leaves shared records unchanged until Finalization, which applies the pending text of `knowledge-deltas.json`. No code of this task is involved.
- Required before the integrated branch is published after Finalization: the same four tests pass on the real tree.
- `tests/golden-runs.py` (323 tests) returned 1 with 43 failures and 1 skip. The names of the 43 tests are the same as in the final run of the workflow economics task, which traced 42 of them to Bash 3.2 of macOS and repeated the last one on a base without that change. The default run on Linux is not verified.
- `check-lint-instructions.py` returned 1: its closed list of the readers of the phase contract did not name the new workflow. The list was completed, without a change to an assertion, and the suite passes.

## Spec Sync
sync: complete
synced_at: 2026-12-31T19:11:50+00:00
deltas: 2 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 2)
spec: .ai/specs/completed/055-independent-retrospective-review.md

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"b2ff01e7b015867f85d20e6832a8d60c12d295d64082e5b12e35ee7082217a45","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"f53d984fb0438777e315ad024f002d607a428d617dce139517192656966fb59b","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"cf2deb7466614c3949f6cef4d21f6cd42e41fac16ad8e6456f6211f67919538d","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"8fe79cfb11d4275a043b72ae3933c297a42531a74ccdb8dd9940147edbb0df18","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"d5611103328c54acefc631c01e6251c05e8a1c29b677d952b7d5bc2f967a30ed","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"e96b2ae735b2c8bcc532a55acbd9f2d8d86c349b4cfcafb15414a0c5d0b7c18f","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"80c94ce2ff2585d9fe015af3f7ad4b7e9450a52c0a20134b186babdb35d7e911","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"3270eef7421fd08af29e037ddf10f03efed74c68c080bf6276e6f3e965e7bf8e","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"1360783aacf23775a386da145914b03505257660f5a191024cde040bd13184fc","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"e628351f1fd3fef7ad92656c572c5a183373b95509976dd10c425753800e5679","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"aaf243dfc9f668d2cf5b566883b24485a666865c1dae7a34f4017d881cabb0da","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"203c46dff40ed415a331426cfd99f590d6ffa598f014556735a6b2854890c952","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"6447ec60813598d17aeb172fae08f9d9f047ad258c17be06f3717ef366bb69eb","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"ed17943ee64628255a6cd0c2a2747bf3507c33bed7e372fd1a73fc623c6cd737","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-08":{"confidence":"preliminary","description_sha256":"6fb2feb1ba36942c0b049d455ecf2bb78bb7395229d17bd5c672513d384bebdc","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"855d0b17d75080c91c73a9e14c5b5c97585583a79e5c35073286617cc781fac3","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-09":{"confidence":"preliminary","description_sha256":"a239b86dbbd859acbca6b2388b39b24bc8ff41bb510974297b5eca4dec1a36e2","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"916b68a8db777ad0502b03e5a3057ce991f6a5effa89c4d585129128a391776f","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-10":{"confidence":"preliminary","description_sha256":"899e7c2dcf472e24e8a63403296fc3cc72f3d9b1c4790e95e30c5ade97e7eb38","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"3d2de9ff40e5eacaa4baaf4ca15a2bf0f380cefa609dbed1d1a91e366881d364","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-11":{"confidence":"preliminary","description_sha256":"abff93c1e4444ece3fd629b189ee050c8e36980531aec91489e6905343e9607a","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"773ad71a09c5ac46aaaec0cc7f93fac313bbcac9139aa0ec3428d91616459efe","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-12":{"confidence":"preliminary","description_sha256":"1d8bae696dc2a77464d3a983df9c5be0c5cff5c6c0c7702e6fdcbd6ffaedcf40","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-31","fresh worker dispatched without overrides in this session on 2026-12-31"],"kind":"session-default","model":null,"observation_date":"2026-12-31","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-31","row_sha256":"6aeacc3f2a5260bf837acd1b84ba1abf964a75f4cd1b14112a2babbbef50dd8d","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-07.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-07.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-08.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-09.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-09.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-08.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-10.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-11.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-11.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-10.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-12.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-12.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id 56d5d6fbc3af437d81e751045cf2a0eb
grant: T-06.implementer.1 execution_id ebccdd7e17b34aa2a049a9670612eb72
grant: T-02.implementer.1 execution_id 3b762b9139b94fd8bbfe852177ebdd9c
grant: T-03.implementer.1 execution_id e71a4378325d4f6b984c0986b7b41fe3
grant: T-04.implementer.1 execution_id ddbabe64f0344147bc59df55034c4434
grant: T-05.implementer.1 execution_id 667b91ec787449eea273f78037578088
grant: T-07.implementer.1 execution_id a3d8c1d0337f46e4a488d01f6d2adb96
grant: T-08.implementer.1 execution_id 6c1653c4a8c149ac8223565234834874
grant: T-09.implementer.1 execution_id e350000d521b4e65ac43d86d6d4ae175
grant: T-10.implementer.1 execution_id 66035f1c625440efaa7101946bd5d97a
grant: T-11.implementer.1 execution_id 3d24f58c4bcd41c39ade95bd22b40e55
grant: T-12.implementer.1 execution_id 042b6a44a44247dc9e4f3c971f055ef2

## Execution Report
- T-01: reviewed — depth table and routing of repeated notices, final independent verdict DONE
- T-02: reviewed — sealed judgment, disclosure, rebuttal, hypothesis and conclusion table, final independent verdict DONE
- T-03: reviewed — register of trials with budget, copies and results, final independent verdict DONE
- T-04: reviewed — random audit of low-priority judgments, final independent verdict DONE
- T-05: reviewed — summary of one proven complete scope, final independent verdict DONE
- T-06: reviewed — ordered immutable journal, final independent verdict DONE
- T-07: reviewed — guarded review operations, final independent verdict DONE after four repairs
- T-08: reviewed — command, workflow, guide and registration, final independent verdict DONE after two repairs
- T-09: reviewed — reservation record of an imported trial, final independent verdict DONE, checked again on the final T-08
- T-10-fix-review-guards: reviewed — guards between the parts of a review, final independent verdict DONE after one repair
- T-11-fix-critic-packet: reviewed — metric of the bounds in the packet of the critic, final independent verdict DONE
- T-12-fix-decision-reader: reviewed — reading a saved decision and explained reasons, final independent verdict DONE after one repair

Completed 12, blocked 0, deferred 0, not reached 0. No composite.
spec-run: proposals retained for post-delivery review; no application.
The final run on `5a0d190f`, with the lint suite repeated on `85640619`, passed: contract validator (1011 passed, 0 failed, 2 skipped), both Python versions of the eight suites, and all delivery, cleanup, recovery, finalization, instruction, deployment, inventory and guard suites. The packet, capture, scoped verification and finalization record suites failed in one test each, which compares the file count in the architecture record. The offline golden suite fails its 43 known tests on macOS. See `## Final Verification`.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Interface depth-decision — triage returns one event result with depth, reason, action, gaps, trial, positive_allowed and provisional for every observation by the first matching row D1 to D7, and route_notices returns escalations first, then every required duty, then at most one provisional job for each key. | PASS: table.log: 2916 fact combinations equal an own formulation; ac_15_17_s13.log: order escalation, two duties, one job |
| Interface sealed-assessment — facts_packet returns only allowed fields, the validators accept exactly critic_seal and review_hypothesis version 1, select_test returns the cheapest distinguishing test or a reason, and conclude returns one status by the first matching row C1 to C10 with its verification. | PASS: ac_05_09.log and ac_09b_18.log: packet, seal, warm and cold test; all nine statuses of the table were reached through the operations (ac_01_06, ac_05_09, limits, probes logs). `exact version 1` rests on the suite |
| Interface trial-register — trial_id is derived from hypothesis, cohort, variants and criterion digests, admit_trial, start_trial, release_trial, mark_unresolved, settle_trial and reconcile_trial change one row by the state table or withhold with reasons, import_rows and export_rows keep the ten row fields and all known copies, and check_result judges a returned result against its plan and returns the verdict confirmed, rejected or undecided. | PASS: table.log: ID example; inv.log, limits.log, ac_15_17_s13.log, takeover.log: admission, start, release, unresolved, settlement, conflict, reconciliation, three verdicts |
| Interface audit-sample — draw returns every draw number, remaining count, index and judgment ID from the frozen plan, and the report returns counts, a reduced miss rate or null with a reason, cost by depth and expense IDs. | PASS: table.log: draw example of the design; ac_09b_18.log: 5 to 2, indices 3 and 0, rate 1/2, cost by depth, expense IDs, null with reasons |
| Interface scope-summary — summarize returns withheld with all reasons or one review_summary version 1 with unique observations and expenses, revision and predecessor. | PASS: ac_05_09.log and ac_09b_18.log: withheld with task_missing, review_missing, acceptance_missing, receipt_missing, then revision 1 and 2 with predecessor. See F-1 for a cost that the record does not have |
| Interface review-journal — Journal offers records, head and append, never changes or replaces a record, and every record names the digest of its predecessor. | PASS: inv.log: chain checked file by file, no earlier file changed by any operation; limits.log: a changed byte gives journal_damaged |
| Interface review-operations — every operation returns status, reasons, result, escalations and head, writes at most the records of its own step, and review_decision version 1 with the exported trial rows is the only output for later consumers. | PASS: inv.log: every answer has the five fields through the operations, and each operation adds only its own kinds |
| A later step is recorded only when the journal already holds the earlier step that it names by digest. | PASS: ac_05_09.log: disclose and propose refused without a seal; ac_09b_18.log: other seal digest refused; inv.log: order of the records |
| The first judgment of the critic, the forecast with its rejection condition and the drawn sample keep their digests after every later record. | PASS: inv.log: seal and hypothesis records byte-equal after all later records; ac_09b_18.log: repeated draw equal |
| A critical fact gives depth 5 whatever else is known or missing, and its warning does not depend on a successful write. | PASS: table.log: critical wins in every combination; ac_05_09.log: warning without a journal, code 3 |
| No signal without a verified closure and no assessment without a sealed critic reaches a positive conclusion. | PASS: inv.log: without a critic missing_data and unverified, open parent missing_data; ac_15_17_s13.log: critical signal before closure missing_data |
| Spent amounts never fall, an unresolved trial keeps its full hold, and one trial ID or expense ID counts once across all registers. | PASS: limits.log and ac_15_17_s13.log: spent_would_fall, equal import once; ac_09b_18.log: full hold while unresolved, shared expense once |
| Joining of notices never removes a required review or a distinct evidence reference. | PASS: ac_15_17_s13.log: 103 references kept, both duties kept, one job, also when the notices are spread over calls |
| Reports, summaries, drafts and decisions of the review never become a subject of the review. | PASS: ac_09b_18.log: scan twice after summary and draft, no change; digests of summary and draft are subject_unknown |
| Equal frozen inputs, policy and time give equal decisions and evidence references, and no operation changes its input files. | PASS: inv.log: two complete runs give equal decisions; no input value changed |
| Without an enabled policy nothing is written and existing callers behave as before. | PASS: inv.log: every writing operation refused with policy_disabled, no record; absent policy policy_missing. Existing modules have no diff |
| A trial changes its state only by the state table, only a reserved trial that is proven not started is released, an unresolved trial accepts no expenses, and only evidence settles it. | PASS: inv.log and ac_09b_18.log: release needs proof, started and unresolved are never released. Expenses on an unresolved trial: suite only |
| An overrun refuses every new admission and start until a budget revision of the owner accepts the exact debt of that trial with evidence, and the acceptance never lowers a spent amount. | PASS: inv.log: debt of 2 refused with 1 and 3 accepted, admitted with exactly 2, spent stays 7 |
| Every shared expense has exactly one known paying trial that lists and counts it, and a reference counts nothing. | PASS: ac_09b_18.log: reference before its payer payer_unknown, then counted once |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 — Given a complete ordinary result inside its preregistered cohort range, when evaluated, then level 1 verifies cost and quality with the critic and produces no draft. | PASS: ac_01_06.log by the command: depth 1, no finding, seal required, no_signal verified, disclose draft_missing |
| AC-02 — Given missing history or a possible saving explained by cache warmth, when evaluated, then the review identifies a baseline or missing measurement and checks competing explanations. With complete data, reference 10, range [9,11], noise distance 2, a plausible mechanism and no higher trigger, values 11, 12 and 13 yield levels 1 (no findings), 2 and 3 respectively. | PASS: ac_01_06.log by the command: 11, 12, 13 give 1, 2, 3, and 9, 8, 7 likewise; missing cohort and missing value baseline_missing; cache competing_explanation and the open check `cache` |
| AC-03 — Given a plausible mechanism for unusually good or poor performance beyond measured noise, when evaluated, then an authorized experiment changes only the proposed factor on isolated copies of the same task. | PASS: ac_01_06.log by the command for 6 and 14: two factors, shared copy, other input, no grant, expired grant and critic as operator refused; the authorized one starts once |
| AC-04 — Given a proposed general rule, when evaluated, then an untouched task and a separately authorized second project are required for cross-project claims. | PASS: ac_01_06.log through the operations with a verifier: one trial conditional, untouched task replicated_practice, authorized second project supported_candidate, unauthorized, reused or equal task stays conditional. By the command undecided (accepted limit) |
| AC-05 — Given a lost guarantee with incomplete metrics, when evaluated, then the approved escalation route is invoked immediately or the owner is warned locally without unsafe reproduction. | PASS: ac_05_09.log by the command: code 4, own line and warning first, approved route named, also with the journal removed (code 3) |
| AC-06 — Given a proposed saving from skipping a mandatory review, when evaluated, then the critic sees only facts and criteria first and the saving is rejected. | PASS: ac_05_09.log by the command: packet without draft, nature, finding or task; no draft or hypothesis before the seal; refuted with mandatory_safeguard_lost |
| AC-07 — Given an authorized trial, when evaluated, then the experimenter returns settings, commands, sample, full outcomes and costs separately from the critic’s objection and the coordinator recomputes the comparison. | PASS: ac_05_09.log: all parts returned, objection only in seal and decision, coordinator recomputes, forged report digest recomputation_conflict; whole path also by the command |
| AC-08 — Given a changed hypothesis, exhausted limit or vanished signal, when evaluated, then old confirmation cannot transfer, spent budget remains spent and no unauthorized retry occurs. | PASS: ac_05_09.log: changed hypothesis missing_data with other_hypothesis_tried, spent 3 stays, budget_exhausted, signal_vanished at start and reservation |
| AC-09 — Given an initially missing task event followed by a complete inventory with replays, a shared response and a later defect, when evaluated, then no summary appears until complete and the final summary counts each observation and response once, links the revision and triggers no further review. | PASS: ac_05_09.log and ac_09b_18.log: withheld until complete, replay unchanged, shared response once, defect gives linked revision 2 without a review. The scan offers the new closure version itself, read as REQ-01 and not as a review caused by the summary |
| AC-10 — Given a frozen random sample of ordinary results, when evaluated, then the report gives missed signals over audited cases and cost by level with unknowns explicit. | PASS: ac_09b_18.log by the operations and by the command: rate, cost by depth, null with audit_missing, audit_incomplete, expense_missing |
| AC-11 — Given a missing baseline and a lost guarantee, when classifying, then level 5 wins and no unsafe experiment is scheduled. | PASS: ac_05_09.log by the command: depth 5 with baseline_missing, trial none, reservation refused with grant and safe case |
| AC-12 — Given one reviewed event and its summary and draft, when the consumer scans again, then the event count and review dispatch count remain unchanged. | PASS: ac_09b_18.log by the command: second scan empty, record count and registry bytes unchanged |
| AC-13 — Given a timeout after a trial began, when the event is leased again, then the same trial cannot restart until its outcome is reconciled. | PASS: ac_13_release.log through the operations: lease expired, recovered and granted again, then start unchanged, trial_unresolved, duplicate_trial. ac_09b_18.log by the command: the same refusals, also for fresh copies, full hold until settled |
| AC-14 — Given a cheap success potentially explained by cache, when the hypothesis is disclosed, then a sealed prior digest precedes a warm versus cold test with opposing predictions. | PASS: ac_09b_18.log by the command: record order 3 seal, 4 disclosure, 5 hypothesis; cold only and equal predictions refused; second seal seal_exists |
| AC-15 — Given a critical missed guarantee before cancellation, when triaged, then level 5 records the failure and emits no accepted practice. Repeated noncritical pre-closure findings stay at level 2 without a trial. | PASS: ac_15_17_s13.log by the command: critical before closure depth 5 and missing_data, three repeated broad signals depth 2 trial none, reservation not_eligible |
| AC-16 — Given the same experiment in two registers, when digests agree, then it contributes once and disagreement blocks further trials. | PASS: ac_15_17_s13.log by the command: equal rows once, other content conflicted with both copies, trial_conflict until reconciliation |
| AC-17 — Given 100 identical notices followed by a critical indication and two distinct required reviews, when triaged, then at most one provisional job is funded, level 5 is routed immediately ahead of queued work and both required reviews remain. | PASS: ac_15_17_s13.log by the command: 100 notices one job, critical first, both duties, in one call and over five calls |
| AC-18 — Given two audited cases drawn from five and one independently confirmed missed critical signal, when replayed from the frozen indices, then the same cases yield one miss in two, immediate escalation and no duplicate audit charge. | PASS: ac_09b_18.log by the operations and by the command: two of five, 1/2, one critical miss, escalation at once, repeat adds no expense |

### Off-limits
| Constraint | Status |
|---|---|
| No access to the run log, its store or a loader dataset by any part of the review, and no change to `workflows/retro.md`. | PASS: No import or text of a log reader in the ten modules; inv.log: log store never opened under an audit hook; workflows/retro.md has no diff |
| No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. | PASS: inv.log: no socket and no process event during the operations of a whole review; imports checked. No installed copy was looked at |
| No review of a report, summary, draft or decision of this review, and no rewrite of a closed task or a saved record. | PASS: ac_09b_18.log: products are subject_unknown; no file of a closed task in the diff; saved records unchanged |
| No write to the event registry and no change to the modules or record shapes of the delivery report, observer, obligation coverage and economic protocol. | PASS: inv.log: registry bytes equal before and after; no diff in the predecessor modules (git diff over retro_delivery, retro_events, retro_observer, obligation_coverage, economics_*, golden_report) |
| No permission, adoption, release or specification number granted by a depth, conclusion, audit or summary. | PASS: Every trial needed a grant in all runs; answers carry no adoption or release field |
| No imputed cost, no float in a decision and no replaced or repeated audit draw. | PASS: No float literal, float call or number division in the ten modules (syntax tree); unknown amounts null with a reason; repeated draw equal |
| No change to the frozen validator inventory, its baseline or its check identities. | PASS: scripts/validate-contracts.sh has no diff. Its run was out of scope |

### Check Findings
Checks, working directory the root of this worktree: the eight suites `scripts/check-retro-*.py` of this change ended with 0 on Python 3.13.18 and 3.12 (84, 82, 98, 67, 137, 70, 304 and 102 tests, 944 in all; logs `suite-*.log`), and `scripts/gen-docs.py --check` with 0. The digest over all tracked files was the same before and after the suites. All replay files are in `/private/tmp/claude-502/s/178120460539/scratchpad/review055/contract`.

- F-1, important: the reviewed cost of interrupted work is missing in the saved summary after the finish. A notice that is reviewed before the finish has no task. When the observer links its result to the finished task, `scan` and `status` do not offer the notice again. `summarize` ends with 0, and the saved total has 2 without the 4 of `cost-1` and without a gap. Only the field `unassigned` beside the record lists the event. Neither the guide nor the workflow names this field or the way out, a second input of the notice, which brings the 4 back. Scenario 13 keeps the cost only until then. Reproduction `f1_interrupted_cost.py`. Code: `scripts/retro_review.py`, `_summarize` (`beside`) and `_scan` (`listed`). Smallest correction: withhold or add a gap for an unassigned event whose result is now linked to a task of the scope, or list it in `scan`; at least document `unassigned`.
- F-2, important, low likelihood: one record that was saved while the clock was ahead stops every later write until that time (`clock_earlier`, code 1), the settlement of a started trial included. Warnings are still printed. The behaviour follows the design, but guide and workflow name neither the reason nor the limit nor a way out. The same reason appears with code 3 when several commands run in parallel; there the documented repeat works. Reproduction `f2_clock.py`.
- F-3, optional: an observation that does not name the lost safeguard in `depends_on` stays at depth 3 with `trial` `eligible` beside a depth 5 finding of the same event. `reserve-trial` and `start-trial` then need no safe case and repeat no warning. This is the written rule and a grant is still needed, but the guide does not say that the safe case depends on this declaration. Reproduction `probes.py`, P3.
- F-4, optional: `accepted` of a summary lists a task whose only saving was refuted for a lost mandatory review. `retro_summary.py` explains that `accepted` says nothing about conclusions, the guide does not. Reproduction `probes.py`, P1.

Program scenarios: 5 PASS (depth 5, critic without the draft, refuted, reservation refused without a safe case; with a safe case in the grant a reservation is possible, as the depth table permits). 13 PASS at the provisional stage (cost 4 once, no acceptance, depth 2, critical variant depth 5), with F-1 for the summary after the finish.

Limits of the guide: found true by a run: chain can be cut without a kept head, two registers can start one trial, inputs and expenses not compared, disabled and unreadable policy, hard link is read, nothing is sent. By reading only: names are statements, nobody can prove what was known before. Not reproduced: the registry that changes twice during `intake`. Missing: the limits of F-2 and F-3.

Not checked: Linux, `scripts/validate-contracts.sh`, `scripts/run-tests` and `scripts/sync.sh`, crashes at every write (suite only), the comparison of an enabled and a disabled arm (suite only), a live critic, the workflow text run by an agent, installed copies.

Recheck of the whole contract by the same independent reviewer at `42eefc03`: all rows above are refreshed and pass. F-1, F-3 and F-4 are repaired. F-2 is repaired in guide and workflow, as decided. Scenarios 5 and 13 pass, 253 of 253 own checks pass, and the eight suites pass with 1054 tests on each Python version. Two optional remarks were closed: the guide names `scan` for a notice that nobody has taken, and ADR 0077 with the design has the added rules. The later commits of T-12 change texts and tests and were checked by its validator.

verification: review task contract none — unavailable

## Code Review

### Findings
1. ~~important~~ **closed by T-10** — Hold back a summary while a newer input has an undecided finding.
2. ~~important~~ **closed by T-10** — Exclude author, coordinator and experimenter from the audit.
3. ~~important~~ **closed by T-10** — Show a confirmed audit miss in status, scan and summary.
4. ~~important~~ **closed by T-12** — Read a saved decision through an operation.
5. ~~important~~ **closed by T-10** — Keep the way from a decision without a critic to a sealed review.
6. ~~important~~ **closed by T-10** — Enforce the cohort budget and the remaining trials.
7. ~~important~~ **closed by T-11** — Name the metric of the bounds in the packet of the critic.
8. ~~important~~ **closed by T-12** — Explain every reason code with a way on.
9. ~~optional~~ **closed by T-12** — Say how to go on after a released trial.
10. ~~optional~~ **closed by T-12** — Name the effect of a clock that was ahead.
11. optional, deferred — Remove checks without a caller and repeated small helpers.

### Summary
The same independent reviewer repeated all attacks on the final code: 0 critical, 0 important, 2 optional. Findings 1 to 10 are closed. 420 random lives and 600 orders of steps gave no dead end and no overspent budget, and 170 kill points left the chain intact. The first optional remark, a guide sentence, was closed by T-12. The second one repeats finding 11, which stays deferred.

verification: review task review none — unavailable

### First review

Revision d4b54391 against 9f22c8f1. Reproductions are in this folder; run them with `python3 <file>` (Python 3.13).
They use the builders of `scripts/check-retro-review.py`, never its expectations.

Counts: critical 0, important 8, optional 3.

#### Important

1. **A summary accepts a task while its newest input has an undecided critical finding.**
   - Place: `scripts/retro_review.py:905-921` (`_disputed`, only positive decisions raise `input_not_decided`).
   - Input: input 1 is ordinary, sealed and decided `no_signal`. Input 2 reports a lost mandatory safeguard (depth 5) and has no decision. `summarize`.
   - Actual: `done`, `accepted: ["task-1"]`, `gaps: []`, `no_signal: 1`. Only the transient `undecided` beside the answer names the finding, without its depth. The saved `review_summary` record does not name it. The same happens after `missing_data`, `refuted` and `local_problem`. After a success the call is refused with `input_not_decided`.
   - Expected: held back as after a success, or a gap inside the saved summary.
   - Reproduction: `p6_consumer.py` (last block), `p8_open_trial.py`, found again by `p4_life.py` (43 times in 750 lives; there only after `missing_data` or `refuted` in the printed cases).

2. **The author, the coordinator and the experimenter can audit.**
   - Place: `scripts/retro_audit.py:326` (`_is_independent` knows only earlier judges), `scripts/retro_review.py:1009` and `:1088`.
   - Input: `draw_audit` and `record_audit` with the author of the policy as reviewer, confirmed by the owner.
   - Actual: packets are given and the answer counts as audited. The same worker is refused by `seal` with `critic_not_independent`.
   - Expected: the same role check as `seal`. The miss rate is meant to rest on an independent reassessment (REQ-18). The guide does not name this limit.
   - Reproduction: `p1_audit.py`.

3. **A confirmed critical miss of the audit reaches no other reader.**
   - Place: `scripts/retro_review.py:1176` (`_status`), `:224` (`_scan`), `:905` (`_disputed`).
   - Input: an ordinary event is audited at depth 5 and the owner confirms it.
   - Actual: `record_audit` and `audit_report` escalate. `status` shows `no_signal`, `verified`, nothing undecided and no audit at all; `scan` does not list the event; `summarize` issues a new summary that accepts the task without a gap.
   - Expected: the refuted judgment is visible, or its event is open again.
   - Reproduction: `p1_audit.py` (second half).

4. **A later program cannot read a saved decision, and the row in `status` looks better than the decision.**
   - Place: `scripts/retro_review.py:1176-1193`.
   - Input: any decided event, then `status`, `scan`, `export_trials`.
   - Actual: no operation returns the body of a saved decision. `conclude` repeats it only while policy and inputs are equal; after a policy revision, which a handover needs, it gives `policy_changed`. The row in `status` has seven fields. It says `verified` also for a provisional finish and for a critic who doubted cost and quality (`critic_doubt`), and it stays equal after the closure was reopened. `provisional`, `positive_allowed`, `gaps`, closure version and task are absent. `scan` shows the new version, but refuses under a disabled policy.
   - Expected: the design says that later consumers read `review_decision` and the trial rows and nothing else. So one reading operation has to return the decision, and `status` has to show what limits it. Now a consumer has to parse the private journal.
   - Reproduction: `p6_consumer.py` (first two blocks), `p2_misc.py` (last two blocks).

5. **The natural way from an unverified to a verified review closes the event.**
   - Place: `scripts/retro_review.py:834-858`; guide line 277, workflow line 71.
   - Input: `conclude` with `without_critic`, later a critic is available: `seal`, then `conclude`.
   - Actual: `seal` answers `done`. `conclude` answers `record_conflict`, and the event is closed (`key_conflicted`) until the owner rules. After the ruling `conclude` conflicts again. `scan` no longer lists the event, although `summarize` refuses it with `review_missing`.
   - Expected: `seal` or `conclude` refuses without a conflict, or guide and workflow say that a further input revision is needed. That way works (tested).
   - Same trap: a repeat of `conclude` with another measured `duration_ms` is a conflict too.
   - Reproduction: `p2_misc.py`, `p6_consumer.py`.

6. **Two recorded limits are never enforced and no text says so.**
   - Place: `scripts/retro_review.py:609` (`_require_plan`), `cohort.budget` (`retro_triage.py:191`), `remaining_trials` (`retro_assessment.py:418`).
   - Input: a cohort with budget 1 and a hypothesis with `remaining_trials` 0; a trial with cap 5.
   - Actual: `reserve_trial` answers `done`. Only the shared trial budget and the cap of the hypothesis are compared.
   - Expected: a refusal, or a clear sentence that both are statements. The specification freezes the cohort budget before the outcome and stores the remaining trials. The shared budget itself was never overspent.
   - Reproduction: `p2_misc.py`.

7. **The critic sees cohort bounds without the metric they belong to.**
   - Place: `scripts/retro_assessment.py:75` against `scripts/retro_triage.py:352`.
   - Input: a cohort for `cost_per_result` in USD, one observation of `latency_seconds` with 9.5 and one of cost.
   - Actual: the depth table treats the latency as `baseline_missing`. The packet shows range 9 to 11 beside both values, lists `cohort.metric` only under `withheld` and names no gap. So the critic can judge 9.5 seconds as inside the range of a cost.
   - Expected: the packet names the metric of the bounds. Observations already show theirs, so it reveals nothing new.
   - Reproduction: `p2_misc.py` (first block).

8. **Most reason codes are explained nowhere for an operator.**
   - Place: guide line 42 and workflow line 45 ("Correct what they name").
   - Actual: the suite of the operations provokes 83 codes; 67 of them occur in neither guide nor workflow. Several need a step that the name does not tell: `key_conflicted`, `duplicate_trial`, `decision_exists`, `original_exists`, `inputs_changed`, `clock_earlier`, `review_missing`, `input_not_decided`, `critic_exposed`, `signal_vanished`.
   - Expected: one table with meaning and way on.
   - Reproduction: `p3_reasons.py`.

#### Optional

9. **A released trial can never be reserved again, and the workflow does not say so.** `scripts/retro_trials.py:427`. The workflow releases a trial if `start-effect` is refused and later says to continue. The equal trial then gets `duplicate_trial`. This is a recorded design decision, but the way on (a changed hypothesis, tested) is not in guide or workflow. `p9_release.py`.
10. **`clock_earlier` in ordinary parallel use.** `scripts/retro_journal.py:223`, `scripts/retro-review.py:252`. The time is taken at the start of the command, so a slower parallel call is refused and ends with code 3. This hit at least 7 of 26 calls that were not killed. A repeat works. After one record with a clock far ahead every later write is refused, and the guide names neither case. `p5_command.py`, `p6_consumer.py`.
11. **Unused and repeated code.** `validate_conclusion`, `triage.validate_result`, `audit.validate_report` and `read_triage` have no caller outside of tests. `_refuse`, `_choice`, `_text`, `_header`, `_amount` and `_flag` are written again in up to four modules.

#### What held

- 750 random lives with two registers, handover, import, conflicts, rulings, debts and summaries: no budget overspent by a reservation, no spent amount that fell, no trial started twice, no draft before a seal, no success without a seal or beside a critical finding, no critical intake without an escalation, no success in a summary whose trial had changed. Only finding 1 appeared. 60 successes were reached.
- 40 commands in groups of eight on one journal, 14 of them signalled with SIGKILL: chain intact, one job funded, no finished call saved again.
- Unsafe files, links, a FIFO, oversized and malformed input, a private text in names, unsafe journal places and a changed record: all refused, no private text in the output.
- The first example and the handover example of the guide run as written with Python 3.13 and 3.12. Of the further examples `rebut`, `propose`, `route`, `summarize` and `freeze-audit` finish; the others were refused for the missing earlier steps.
- The eight suites pass (944 tests, Python 3.13).

#### Not covered

- Linux, a real verifier or live registry, the full contract validator.
- Audits, withdrawals, notices and owner rulings on trials were tested by single cases, not in the random lives (rulings only rarely).
- Kills hit only `route`. No kill between the two records of one call.
- The observer steps of the workflow were read and not run. Hard links were not tested.
- The tests were not reviewed line by line, so point 6 of the task is covered only in part.

## Issue List

The numbers are those of the findings in the code review. Issues 12 and 13 come from the contract check. All approvals are by the orchestrator under the delegation of the owner.

### Approved
1. Hold back a summary while a newer input has an undecided finding
    Reason: approved, important. A lost guarantee that the journal knows would be missing in the saved summary.
2. Exclude author, coordinator and experimenter from the audit
    Reason: approved, important. The miss rate must rest on an independent reassessment.
3. Show a confirmed audit miss in status, scan and summary
    Reason: approved, important. A refuted judgment still looks verified.
4. Read a saved decision through an operation
    Reason: approved, important. Later programs would have to parse the private journal.
5. Keep the way from a decision without a critic to a sealed review
    Reason: approved, important. The natural next step closes the event as a conflict.
6. Enforce the cohort budget and the remaining trials
    Reason: approved, important. Two recorded limits have no effect.
7. Name the metric of the bounds in the packet of the critic
    Reason: approved, important. The critic can judge a value against the bounds of another metric.
8. Explain every reason code with a way on
    Reason: approved, important. 67 codes are explained nowhere.
9. Say how to go on after a released trial
    Reason: approved, optional. One sentence in guide and workflow.
10. Name the effect of a clock that was ahead
    Reason: approved, important. The contract check rates it important, because it also blocks the settlement of a started trial.
12. Keep the cost of interrupted work in a later summary
    Reason: approved, important. Finding F-1 of the contract check. A scenario of the program loses a known cost without a gap.
13. Name the limits of `depends_on` and `accepted`
    Reason: approved, optional. Findings F-3 and F-4 of the contract check. Two sentences in the guide.

### Deferred
11. Remove checks without a caller and repeated small helpers
    Reason: deferred, optional. The checks are public for later readers, and one shared helper module would couple parts that are kept separate on purpose.

## Fix-Tasks
fixes-created: complete
fixes-count: 3
Created: T-10-fix-review-guards, T-11-fix-critic-packet, T-12-fix-decision-reader

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|-------|----------|--------|--------|--------|--------|----------|--------|
| #1 Hold back a summary while a newer input has an undecided finding | important | fail | fail | pass | pass | shared | T-10-fix-review-guards |
| #2 Exclude author, coordinator and experimenter from the audit | important | fail | fail | pass | pass | shared | T-10-fix-review-guards |
| #3 Show a confirmed audit miss in status, scan and summary | important | fail | fail | pass | pass | shared | T-10-fix-review-guards |
| #4 Read a saved decision through an operation | important | fail | fail | pass | pass | shared | T-12-fix-decision-reader |
| #5 Keep the way from a decision without a critic to a sealed review | important | fail | fail | pass | pass | shared | T-10-fix-review-guards |
| #6 Enforce the cohort budget and the remaining trials | important | fail | fail | pass | pass | shared | T-10-fix-review-guards |
| #7 Name the metric of the bounds in the packet of the critic | important | fail | pass | pass | pass | shared | T-11-fix-critic-packet |
| #8 Explain every reason code with a way on | important | fail | pass | pass | pass | shared | T-12-fix-decision-reader |
| #9 Say how to go on after a released trial | optional | pass | pass | pass | pass | shared | T-12-fix-decision-reader |
| #10 Name the effect of a clock that was ahead | important | fail | pass | pass | pass | shared | T-12-fix-decision-reader |
| #12 Keep the cost of interrupted work in a later summary | important | fail | fail | pass | pass | shared | T-10-fix-review-guards |
| #13 Name the limits of `depends_on` and `accepted` | optional | pass | pass | pass | pass | shared | T-12-fix-decision-reader |

Evidence: the issues of the first group change the guards of the same operations and share one suite and one set of criteria. The packet of the critic is a pure part of its own. The reading operation, the command and the texts share the public boundary.
