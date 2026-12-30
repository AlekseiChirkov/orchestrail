spec_path: .ai/specs/completed/050-delivery-cost-report.md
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
- Where do itemized responses come from → a frozen private evidence extract listed by digest in the binding. The loader supplies only run records. (source: specification Actors and Contracts, `workflows/retro.md`)
- How is authority proven → a signed envelope with a separate message domain, verified with the existing trusted key functions. (source: `scripts/usage-telemetry.py`, specification statement that a digest grants no authority)
- What does partial authority allow → only an authorized isolated corpus, because the loader checks the whole store it is given. (source: AC-02, `workflows/retro.md`)
- Is the adapter wired into pipelines → no. It stays disabled without consent and no pipeline calls it in this increment. (source: specification A-01 and Out of Scope)
- Where are checks registered → one standalone suite in `scripts/test-set.json`. (source: `.ai/principles/coding.md`, frozen validator inventory)
- May the signed corpus authority be reused → only its key location and signature primitives. The existing envelope binds a corpus manifest and cannot authorize a delivery binding, so a separate message domain is used. (source: `scripts/usage-telemetry.py`, specification Contracts)
- Does the adapter precede proven producer gaps → it has no caller and stays disabled, so no producer field is added in this increment. (source: specification Scope and Continuous improvement boundary)
- Where do delivery reports live → outside the log store. Ordinary retrospective reports stay in the store root. (source: specification Contracts, `workflows/retro.md`)
- May pinned digests change → yes, for the edited files only and through the reviewed amendment procedure. (source: ADR-0029, `tests/fixtures/validator-runtime/README.md`)
- Where is the pre-existing validator inventory failure repaired → in this branch, as a separate reviewed commit limited to the stale entries and dependent digests. (source: user)
- What follows a NEEDS WORK verdict → repair T-01 and allow one repair attempt for each later subtask, inside its files and with unchanged requirements. The owner delegated later blockers to the recommended option without further questions. Publication, integration into `main`, deployment and paid runs keep their separate approvals. (source: user)
- What must the coverage report add to the expense view → assignments without a listed attempt are a gap of the expense view itself. The view does not cover unknown attempt status or an observation end after the cutoff, so the coverage subtask checks these itself and presents no price as complete then. (source: independent reviews of T-01 and T-02)
- Which limits must the coverage report name → an attempt known only from a shared expense, responses that were never recorded, a verified nonstart that the envelope cannot prove yet, and a delivery without any price basis. (source: independent review of T-02)
- What refutes a proof of no work → any accepted required decision of that result, or any observed attempt, expense or wait of its attempts or their descendants, because the specification counts zero only with independent proof and lets an observed gap dominate. A single verified complete claim is enough to be refuted, so a further weaker claim cannot hide the contradiction. (source: independent review of T-03, recommended option under the owner's delegation)
- Who proves that coverage claims reach the cutoff → the verifier of the guarded command, because the envelope cannot state the period of a claim. (source: independent review of T-03)
- flow: full — gate: 1<fail> 2<fail> 3<fail> 4<pass>
- May a later assignment revision move a result to another root, parent or depth → no. Such records, a child that contradicts its parent and a named parent outside the inventory are gaps. (source: orchestrator decision under the owner's delegation, from AC-17 and the binding of root, parent and depth at intake)
- Does a delivery authority expire → no. It is revoked by removing or replacing the registered key, which every call reads again. (source: orchestrator decision under the owner's delegation, following the existing permits)
- May a worker judge their own result → no. A self-made acceptance counts for nothing, and any other self-made decision stops the command, because ignoring it would restore an older acceptance. (source: orchestrator decision, from REQ-06)
- When is a run closed → only with a run-end at or before the cutoff. (source: AC-07 and the common cutoff)
- Which projects does the loader name → in delivery mode only it emits delivery_runs with the file, project and run of every selected file. (source: orchestrator decision for the retrospective integration)
- May a correction change a published decision → no. It adds new decisions, keeps every published one of its results and is checked against every earlier revision. (source: orchestrator decision under the owner's delegation, from REQ-06, REQ-18 and REQ-21)
- Which decision settles a published withdrawal, conflict or rejection → one observed after the published cutoff. A late older one is refused and needs a new decision. (source: orchestrator decision, fails closed)
- When may slow or heavy checks run → only once for the whole specification, after all its subtasks are finished. Subtasks and their reviews use quick focused tests, and deferred checks are reported as not run. (source: user)

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. The specification names the pure transform and forbids changed pricing arithmetic, so the transform composes existing primitives and leaves them unchanged. The loader stays the only log reader. It passes a filtered dataset by standard input to the command after the guard has emitted the authorized exact pairs.

The binding is one private JSON file with the immutable delivery key, frozen assignment and attempt lists, evidence digests, cutoff and scope. The authority is a signed envelope over the binding digest, store scope and allowed operation. It uses its own message domain, so an existing analysis authority cannot be replayed for it. Published revisions form a chain by predecessor digest and are installed without replacement.

The assignment and signal adapter lives beside the outcome functions, is disabled by default and has no caller in this increment.

adr: 0071 Provisional — signed delivery authority, new stops and report location (`.ai/adr/0071-task-050-delivery-report-authority.md`)

### Autonomous Decision

| Lens | V1 | V2 | V3 |
|---|---|---|---|
| Fit with the specification | 5 | 2 | 1 |
| Simplicity | 4 | 3 | 3 |
| Reversibility | 5 | 2 | 4 |
| Testability | 5 | 4 | 2 |
| Risk to existing behavior | 5 | 2 | 3 |
| Total | 24 | 13 | 13 |

Winner: V1. Anti-overengineering check: no plugin interface, configuration layer or storage abstraction is added. The second module exists because trust and file publication cannot live in a pure transform. Evidence: specification Contracts section, `scripts/usage-report-publish.py`, `workflows/retro.md`.

### Scope
#### In
- Expense reconciliation, acceptance decisions, coverage and price per accepted result for one selected closure.
- Guarded exact selection and linked publication outside the store.
- An optional disabled adapter for assignments and phase signals.
- Retrospective workflow integration, guidance and standalone checks.
#### Out
- Producer wiring in pipelines, live collection, trials, retention automation and deployment.
- Independent review, workflow economics and recovery features of later increments.

### Rejected
→ archived to state-archive.md

### Off-limits
- No second log reader or additional adapter access to the log store.
- No live collection activation, provider call or network access.
- No archive repair, new shared store or change to pricing arithmetic.
- No change to the frozen validator baseline, check identities or unrelated inventory entries. Reviewed digest refreshes for files changed here are allowed. One exception, approved by the owner on 2026-12-29: refresh the stale entries of `scripts/check-codegraph-navigation.py` and their dependent digests in a separate, independently reviewed commit.
- No change to existing usage record bytes.
- No edit of installed copies and no deployment.

### Invariants
- Interface expense-view — reconcile_expenses returns plain JSON values with totals per price basis as decimal strings, expected, observed, missing and unexpected attempt IDs, unattempted_result_ids for assignments without a listed attempt, conflicts with every claim and disjoint expense references, all sorted deterministically.
- Interface decision-view — resolve_decisions returns accepted, rejected, reopened and unresolved result IDs with the deciding revision per obligation, and price_results returns the exact price or null with its reasons per price basis. An exact price is a decimal string, or a reduced fraction such as 10/3 when no finite decimal exists.
- Interface delivery-report — build_report returns schema version 1 with the immutable delivery key, status provisional or complete, population sets, evidence flags, totals, prices, gaps, comparable and input digest, and validate_report accepts exactly that shape.
- Interface signal-records — assignment/v1 and signal/v1 are bounded typed JSON values with schema version 1, and the disabled default adapter returns accepted, dropped or disabled without waiting.
- Interface report-command — retro_delivery_report.py check emits exact project and run pairs after all guards, publish reads the loader dataset from standard input, and both exit 0, 2 or 3.
- Known spend never decreases because a result is rejected, reopened, stopped or unresolved.
- One response identity and one expense ID contribute at most once to each price basis.
- Acceptance comes only from independently verified decisions on the same delivered object and contract.
- No run, store path or evidence file is read before the argument guard passes, and no run is read before authority is verified.
- Ordinary retrospective invocations keep byte-identical loader output.
- Signal capture never waits, retries, reads the log store or changes a task result.

### Acceptance Criteria
- AC-01 — Given a delivery and a limit, when evaluated, then no store access occurs and an argument error is returned.
- AC-02 — Given equal task numbers in different projects and authority for only part of a shared store, when evaluated, then the full-store scan is refused unless an authorized isolated corpus is provided.
- AC-03 — Given child amounts 2 and 3, a duplicate of the first, parent subtotal 5 and failed retry 4 with a distinct response, when evaluated, then the known total is 9 and a separate coordinator response of 1 raises it to 10.
- AC-04 — Given different amounts for the same response or an unknown parent breakdown, when evaluated, then both claims remain visible and no saving is asserted.
- AC-05 — Given cost 9 and an accepted flag missing its independent decision or mandatory approval, when evaluated, then cost remains 9, the denominator is zero and the price is undefined.
- AC-06 — Given a verified acceptance followed by a verified revocation, when evaluated, then the later report removes the result and preserves the earlier report and costs.
- AC-07 — Given an open parent, unstable lint snapshot, unmatched attempt or missing price, when evaluated, then the report names the gap and is provisional.
- AC-08 — Given disabled collection or only an authorized aggregate, when evaluated, then no collection is enabled and no role allocation is inferred.
- AC-09 — Given a subscription without a verified tariff and overlapping waits [1,5) and [3,7) on one clock, when evaluated, then the wait union is 6 and no payment is inferred.
- AC-10 — Given a stop and resume with only the latest leaf-quality row available, when evaluated, then missing attempts are identified against the inventory and collection failure cannot block delivery.
- AC-11 — Given ordinary filters and a selected corpus below five runs, when evaluated, then the old mode has identical output and the new findings are labeled weak evidence.
- AC-12 — Given a frozen list A, B and only a priced A, when the report is built, then B appears in missing attempts, A remains in known cost and comparison is disabled.
- AC-13 — Given two generations for the same result, when the later decision revokes acceptance, then both reports remain available and the current result contributes zero acceptances.
- AC-14 — Given a persisted report with a lost acknowledgement, when the same authorized snapshot is submitted again, then the saved revision is returned without adding another report.
- AC-15 — Given one verified accepted assignment costing 6 and a separate stopped assignment costing 5 in the same complete scope, when priced together, then the denominator is one and the price is 11.
- AC-16 — Given a blocked run costing 4 and a repeated signal, when projected, then spend is 4 and accepted count is zero until separate verified closure.
- AC-17 — Given a full queue at design or test time, when the task advances, then ordinary logging continues with zero adapter log reads, no retry delays the task and missing coverage prohibits savings claims.
- AC-18 — Given cancellation, failed attempts, quota stops, owner intervention, rejection or a late defect, when reconciled, then each retained expense appears once and a reopened result loses current acceptance.
- AC-19 — Given disjoint costs 10 and 20, the first result accepted and all other checks complete, when the second decision is absent, rejected or accepted, then known spend stays 30 and prices are respectively null, 30 and 15.
- AC-20 — Given a wholly missing control assignment, a repeated inclusive subtotal and a candidate with measured tokens but no bill, when reconciled, then the control ID appears as missing, the subtotal adds nothing, tokens remain visible and no cash comparison appears.
- AC-21 — Given two accepted results costing 30 in total, when a verified reopening of the second precedes replay of its older acceptance, then the corrected report retains 30, counts one acceptance and withholds price pending resolution.

## Subtask Progress

T-01 | Expense reconciliation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed DONE — six Acceptance Criteria met, both earlier findings resolved, 46 focused tests and the full validator pass
  target_files: scripts/retro_delivery.py, scripts/check-delivery-cost.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 36 tests, AC coverage 6/6
         tdd: red digest — AC-03 → test_inclusive_subtotal_and_duplicate_add_nothing_to_known_total, test_separate_coordinator_response_raises_known_total, test_repeated_inclusive_subtotals_add_nothing; AC-04 → test_different_amounts_for_one_response_are_both_quarantined, test_subtotal_without_breakdown_is_quarantined_with_its_possible_items, test_one_response_claimed_by_unrelated_attempts_is_quarantined, test_partially_overlapping_subtotal_is_quarantined, test_subtotal_that_differs_from_its_items_is_quarantined, test_aggregates_sharing_a_response_are_both_quarantined, test_lone_aggregate_counts_once_only_with_verified_disjoint_scope; AC-12 → test_unobserved_expected_attempt_is_missing_and_known_cost_remains, test_unexpected_attempt_is_reported_and_keeps_its_cost, test_attempt_without_a_known_amount_is_unpriced; AC-10 → test_resumed_work_lists_every_unobserved_earlier_attempt; AC-18 → test_unsuccessful_attempts_each_contribute_their_expense_once; interface:expense-view → test_view_exposes_disjoint_references_that_explain_the_totals, test_permuted_input_gives_an_identical_view, test_price_bases_and_units_keep_separate_totals, SharedExpenseTests (3), test_changed_frozen_attempt_link_is_a_conflict_that_keeps_its_cost, test_same_response_id_in_other_provider_scope_is_a_distinct_expense; edge → DeliveryValidationTests (10), test_decimal_amounts_of_any_length_are_added_exactly, test_empty_inventory_never_allows_comparison; registration → test_suite_is_registered_once_as_an_isolated_unit
  notes: arbiter: inventory pins, generated references and report location added to later subtasks (ADR-0029, .ai/principles/coding.md, specification Contracts)
  notes: tdd: test amended — test_aggregates_sharing_a_response_are_both_quarantined — covered response r-10 became r-7, because the fixture listed coverage in an order that the required deterministic view cannot retain. Amounts, overlap and assertions are unchanged.
  notes: tdd: 5 tests added after RED and observed failing before the module existed — 41 tests pass
  notes: scope extended by the orchestrator: scripts/check-run-tests.py pins the ordered unit list and scripts/README.md indexes the scripts, so both belong to the suite registration
  notes: architecture change recorded in knowledge-deltas.json
  notes: full validator at 74906eef — 1009 pass, 1 pre-existing inventory failure, 2 private-pattern skips; no file of this task appears in the mismatch; owner-approved refresh b5d420d0 is outside this subtask's criteria and passed a separate independent review (DONE, no findings)
  notes: context-packet: validator none — unavailable
  notes: full validator at b5d420d0 — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: all six Acceptance Criteria pass on their stated scenarios; not met: Step 6 (disable comparison on any gap)
  notes: F1 important — scripts/retro_delivery.py _unpriced_attempts merges known price bases per attempt, so a counted response or shared expense without an amount in a basis in use is hidden by a priced sibling; the attempt is absent from unpriced_attempt_ids and comparable is true
  notes: verification: review T-01 check none — unavailable
  notes: owner authorized the repair of F1 and F2 on 2026-12-29, tests first, with a fresh independent recheck
  notes: the dispatch ledger allows one launch for each subtask, so T-01.implementer.2 was not launched and the original Implementer continues under execution 09d9d84d82914a60ad9610e5ea175afa
  notes: tdd: repair red — owner-authorized repair — F1 — test → test_unpriced_response_is_not_hidden_by_a_priced_sibling, test_other_counted_expense_without_a_used_basis_is_unpriced, test_inclusive_subtotal_creates_no_price_gap_of_its_own, test_comparable_view_prices_every_counted_expense_in_every_used_basis fail
  notes: tdd: repair red — owner-authorized repair — F2 — test → test_subtotal_covering_a_response_outside_its_attempt_is_quarantined fails
  notes: tdd: repair green — owner-authorized repair — F1, F2 — all 46 tests pass, none edited after the repair tests were committed
  notes: F2 decision: visible conflict subtotal_scope, because the specification line 99 states that a response assigned to unrelated attempts is a conflict even when the amounts match
  notes: context-packet: validator none — unavailable
  notes: full validator at c52f404b — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: six of six Acceptance Criteria met; F1 resolved, F2 resolved; no critical or important finding
  notes: Optional: flag an attempt whose only evidence is an inclusive subtotal without any amount. Name assignments without an expected attempt as a gap in the population report. List shared expenses at or below a subtotal with an unknown breakdown in that conflict.
  notes: verification: review T-01 check none — unavailable
  branch: feat/delivery-expense-reconciliation
  base_branch: main
  base_commit: 4f9a67a6f3b79649bd081f433273cf237749a003
  commits: b004bf8c5ca6700d2e99ad9725d159acbe20a787 chore: update task records, ae595f03ed5f6f1003f830341920fbd18387ebdf test: count delivery expenses once and expose gaps and conflicts, bdd1b91d868b4817187c6178aa0d2b68210122b1 chore: update task records, 74906eef3280bc2d8ab222a33bdf83fb9d2e9400 feat: reconcile delivery expenses against the frozen attempt inventory, 16f684deef50642dcdffc831cb7c004e139f3e6c chore: update task records, 6ca1887aa061885724273a5c1b1ee8ef7622db6a chore: update task records, d37a3fe3456cb393c874198c9b385452746c3094 chore: update task records, b5d420d0de4c8852c511ac09a56638042a709426 fix: refresh the validator inventory for the navigation suite, 946f1c728366431d94a06989429e68b0251165fc chore: update task records, c1f0ecd8097eb0bc2441d72e0f41b1f5d0a26f23 test: expose missing prices hidden by priced expenses, c52f404b3f0d8bb7fcee2defc9df8655e5b6869c fix: disable comparison when any counted expense lacks a price, 0d0b7d7f8acf448f6fea4dfc28128ccd04dcf666 chore: update task records
  pr: none

T-02 | Acceptance decisions and price | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed DONE — nine Acceptance Criteria met, both earlier findings resolved, 77 focused tests and the full validator pass
  target_files: scripts/retro_delivery.py, scripts/check-delivery-cost.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 26 tests, AC coverage 9/9
         tdd: red digest — AC-05 → test_claimed_acceptance_without_independent_decision_counts_nothing, test_missing_mandatory_approval_prevents_acceptance; AC-06 → test_later_withdrawal_removes_acceptance_only_from_the_later_view; AC-13 → test_result_keeps_one_identity_across_closure_generations, test_pending_dispute_of_an_earlier_generation_still_blocks_acceptance; AC-15 → test_price_includes_the_cost_of_stopped_work; AC-18 → test_later_withdrawal_removes_acceptance_only_from_the_later_view; AC-19 → test_second_decision_controls_the_price_of_the_same_spend; AC-21 → test_replayed_older_acceptance_cannot_restore_a_reopened_result; interface:expense-view → test_price_divides_reconciled_totals_without_recounting_responses, test_incomplete_costs_withhold_the_price_and_keep_the_known_amount, test_each_price_basis_is_judged_by_its_own_amounts, test_price_is_exact_for_any_amount; interface:decision-view → test_view_exposes_the_deciding_revision_of_every_obligation, test_rejection_is_final_only_when_every_obligation_is_resolved; edge → test_decision_for_another_object_or_contract_does_not_apply, test_assignment_without_a_frozen_contract_is_never_accepted, test_only_decisions_observed_by_the_cutoff_apply, test_different_decisions_with_the_latest_sequence_block_acceptance, test_repeated_or_unverified_equal_sequence_is_no_conflict, test_empty_delivery_has_no_results_and_no_prices, test_complete_delivery_without_accepted_results_has_no_price, DecisionVerifierTests (3), QualityValidationTests (2)
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: green — 72 tests pass on Python 3.13.18 and 3.12.16, the 26 frozen tests are unchanged
  notes: verification: 24 definition tests of scripts/check-run-tests.py pass; 20000 random deliveries agree with an independent oracle for decisions, prices, input order and propagated verifier exceptions
  notes: independence is judged only by the injected verifier, so the guarded command must supply one that refuses a self review and raises when evidence is merely unavailable
  notes: architecture and script index changes returned as deltas
  notes: context-packet: validator none — unavailable
  notes: full validator at b602345d — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: all nine Acceptance Criteria pass on their stated scenarios; not met: Step 5 (null price for an incomplete numerator)
  notes: F1 important — scripts/retro_delivery.py _has_inventory_gap and price_results ignore an assignment without any listed attempt; costs 9 and an accepted second result without attempts give price 4.5 with no reason and comparable true, while the same result with a listed unobserved attempt gives null
  notes: F2 optional — price_results returns no row and no reason for a basis whose every amount is in conflict
  notes: verification: review T-02 check none — unavailable
  notes: owner-authorized single repair of F1 and F2, tests first, with a fresh independent recheck. The original Implementer continues under execution 32d0389edb534ae095235b3856144ec0
  notes: tdd: repair red — owner-authorized repair — F1 — test → test_assignment_without_any_attempt_is_a_named_gap, test_assignment_with_any_listed_attempt_is_not_unattempted, test_assignment_of_unknown_cost_withholds_the_price fail
  notes: tdd: repair red — owner-authorized repair — F1, same cause found by search — test → test_inclusive_subtotal_without_an_amount_prices_no_attempt fails
  notes: tdd: repair red — owner-authorized repair — F2 — test → test_basis_known_only_from_conflicting_claims_has_no_price fails
  notes: tdd: repair green — owner-authorized repair — F1, F2 — all 77 tests pass on Python 3.13.18 and 3.12.16, none edited after the repair tests were committed
  notes: verification: 60000 random deliveries agree with a separately written price rule. Known limits: a shared expense as only evidence counts as priced, and an inclusive subtotal with a known amount creates no gap in another basis
  notes: context-packet: validator none — unavailable
  notes: full validator at 547a8997 — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: nine of nine Acceptance Criteria met; F1 resolved, F2 resolved; no critical or important finding
  notes: Optional: pin with a test that a fully priced unexpected attempt withholds the price. The code is correct, but removing that condition fails no test.
  notes: verification: review T-02 check none — unavailable
  branch: feat/accepted-result-pricing
  base_branch: feat/delivery-expense-reconciliation
  base_commit: 0d0b7d7f8acf448f6fea4dfc28128ccd04dcf666
  commits: 0b056cf6e2e9b926da459fdb072f13acf87ffb88 test: price accepted results from independent decisions, b602345d80511ef9eb6ea1f586d27cb73f669420 feat: price accepted results from verified quality decisions, 1e4dd868258a9efcfadf2ca8333c3c5fc8fdd94b test: withhold prices when the cost of an assignment is unknown, 547a8997a84f6bc19911a349e623d8acda103965 fix: withhold prices when the cost of an assignment is unknown, b5b3925585f14c468beeb88004f36a949009e4b3 chore: update task records
  pr: none

T-03 | Coverage and valuation report | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed DONE — seven Acceptance Criteria met, both earlier findings resolved, 150 focused tests and the full validator pass
  target_files: scripts/retro_delivery.py, scripts/check-delivery-cost.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 41 tests, AC coverage 7/7
         tdd: red digest — AC-07 → test_every_gap_is_named_and_makes_the_report_provisional, test_delivery_without_any_price_basis_explains_its_empty_prices, test_attempt_of_an_unlisted_assignment_is_named, test_unproven_completeness_is_unknown_with_a_reason, test_delivery_without_optional_evidence_claims_no_completeness, test_observed_gap_outranks_uncertainty_and_claimed_completeness; AC-08 → test_absent_collection_or_a_lone_aggregate_leaves_role_allocation_unknown; AC-09 → test_subscription_without_a_tariff_gives_waits_but_no_payment, test_wait_union_needs_one_known_clock; AC-20 → test_missing_control_and_unbilled_tokens_stay_visible_without_comparison, test_population_sets_follow_the_frozen_assignment_list, test_unknown_plan_values_keep_their_own_group; interface:expense-view → test_totals_and_attempt_sets_equal_the_expense_view, test_conflicting_claims_stay_visible_with_their_amounts; interface:decision-view → test_accepted_counts_and_reasons_equal_the_decision_view; interface:delivery-report → test_permuted_inputs_give_an_identical_report, test_every_null_carries_a_reason, test_validator_accepts_exactly_the_report_shape, test_input_digest_binds_every_input_and_no_observation_time_is_shown, test_report_carries_the_delivery_key_and_no_private_detail, test_fully_evidenced_delivery_gives_a_complete_report; edge → NonstartTests (3), test_worst_verified_claim_decides_in_any_order, test_worse_claim_decides_between_delivery_and_assignment_scope, test_unverified_claim_never_weakens_a_verified_one, test_empty_population_is_never_complete, test_observation_that_ends_at_the_cutoff_is_no_gap, test_complete_report_without_accepted_results_is_not_comparable, test_claim_counts_only_when_verified_and_observed_by_the_cutoff, test_claim_for_one_assignment_covers_no_other, test_assignment_list_is_proven_only_by_a_claim_for_the_delivery, test_only_the_frozen_protocol_makes_a_flag_inapplicable, test_attempt_known_only_from_a_shared_expense_leaves_its_usage_unproven, test_evidence_verifier_fails_closed, test_verifier_cannot_change_the_recorded_claim, test_actual_model_deviation_is_listed_and_disputes_exposure, test_price_bases_are_judged_and_reported_separately, test_resource_quantities_count_each_response_once, test_malformed_coverage_input_is_rejected
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: green — 118 tests pass on Python 3.13.18 and 3.12.16, the 41 new and 77 earlier tests are unchanged and no test was amended
  notes: tdd: green output none — capture helper unavailable
  notes: verification: 24 definition tests of scripts/check-run-tests.py pass; 46000 random deliveries agree with a separately written rule for status, prices, comparability, waits, totals and input order; the earlier public functions equal the previous version on 4000 random deliveries; the full validator was not run
  notes: mutation check of the 118 tests, corrected: 869 of 1113 mutants fail and 244 survive. The first count of 873 of 1112 was distorted by cached bytecode
  notes: tdd: regression tests added — 20 tests pin existing behaviour, so they passed at once; the 118 earlier tests are unchanged and all 138 pass on Python 3.13.18 and 3.12.16
  notes: mutation check of the 138 tests: 1098 of 1113 mutants fail and 15 survive; 8 only change a type annotation, 7 are equivalent or repeat another rule
  notes: architecture, script index and plan changes returned as proposed deltas, not applied
  notes: context-packet: validator none — unavailable
  notes: full validator at 0682e76c — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: all seven Acceptance Criteria pass on their stated scenarios; not met: Step 2 and Step 5 (name every observed gap, withhold comparability) for a contradicted proof of no work
  notes: F1 important — scripts/retro_delivery.py _collect_facts refutes a verified no_work claim only by an observed attempt or expense of the same result. A nonstart that is also accepted by a verified decision gives cost 11, two accepted results, price 5.5, status complete and comparable true without a gap; a nonstart whose listed attempt is the parent of an observed attempt also stays complete and comparable
  notes: Optional: a wait recorded for an attempt of a proven nonstart is not treated as a contradiction. A complete attribution flag may have neither evidence nor a reason. An observation end long before the cutoff is no gap, so the guarded command must verify that claims cover the cutoff
  notes: verification: review T-03 check none — unavailable
  notes: owner-authorized single repair of F1, tests first, with a fresh independent recheck. The original Implementer continues under execution 15e62c79c5784cf08dec00be5e281273
  notes: tdd: repair red — owner-authorized repair — F1 — test → test_accepted_obligation_refutes_the_proof_of_no_work, test_observed_descendant_refutes_the_proof_of_no_work, test_expense_or_wait_of_a_descendant_refutes_the_proof_of_no_work, test_wait_refutes_the_proof_of_no_work_but_starts_no_result, test_parent_from_either_attempt_list_refutes_the_proof_of_no_work, test_validator_rejects_a_nonstart_with_an_accepted_decision fail
  notes: tdd: repair control — owner-authorized repair — F1 — test_proof_of_no_work_stands_without_any_trace_of_work passes before the repair and must keep passing; the 138 earlier tests are unchanged and pass
  notes: tdd: repair green — owner-authorized repair — F1 — all 145 tests pass on Python 3.13.18 and 3.12.16, none edited after the repair tests were committed
  notes: verification: 77271 random deliveries with and without a proof of no work show no violation of the rule, 45000 random deliveries agree with a separately written rule, and trees of 8000 attempts build in 0.13 s without recursion
  notes: known limits: only the deciding revision of an obligation refutes a proof of no work, not an acceptance that a later rejection superseded; an accepted result may have only unfinished attempts; an inapplicable flag hides contrary evidence and model deviations; exposure can be complete while the planned model is unknown
  notes: duties of the T-05 verifier: refuse decisions and claims observed after the observation end, and claims that are older than the facts they cover or do not reach the cutoff
  notes: tdd: regression test added — test_trace_below_unobserved_attempts_of_other_results_refutes_the_proof pins the deeper walk and fails without it; it passed at once, the 145 earlier tests are unchanged and all 146 pass on Python 3.13.18 and 3.12.16
  notes: context-packet: validator none — unavailable
  notes: full validator at 50b8d744 — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: all seven Acceptance Criteria pass on their stated scenarios and F1 is resolved for its recorded cases; not met: Step 2 (an observed gap outranks uncertainty) for a contradicted proof of no work beside a weaker verified claim
  notes: F2 important — scripts/retro_delivery.py:834-839 _collect_facts looks for a contradiction only when every verified no_work claim of the result is complete. A verified complete no_work claim against observed work gives nonstart_contradicted and no price, but one more verified unknown or incomplete no_work claim removes that gap, so the report is complete and comparable with a price
  notes: earlier optional findings: wait of a proven nonstart resolved by the repair; complete attribution without evidence or reason still open, optional; old observation end assigned to the verifier of the guarded command
  notes: Optional: an accepted decision superseded by a rejection, or made for another delivered object, does not refute a proof of no work. A result reopened and accepted again is absent from the reopened population. Conflicting wait records leave the report complete and are named only in wait_union_ms. A price basis whose only record is a null amount in an inclusive subtotal is not shown
  notes: verification: review T-03 check none — unavailable
  notes: second repair, for F2 only: the owner delegated blocker decisions to the recommended option on 2026-12-29, and the independent reviewer recommends this repair. Tests first, unchanged requirements, fresh independent recheck. The original Implementer continues under execution 15e62c79c5784cf08dec00be5e281273
  notes: tdd: repair red — owner-authorized repair — F2 — test → test_weaker_claim_does_not_hide_a_contradicted_proof, test_weaker_claim_does_not_reveal_a_price_beside_a_contradicted_proof, test_no_weaker_claim_removes_a_gap_or_reveals_a_price fail
  notes: tdd: repair control — owner-authorized repair — F2 — test_only_a_verified_complete_proof_can_be_contradicted passes before the repair and must keep passing; the 146 earlier tests are unchanged and pass
  notes: tdd: repair green — owner-authorized repair — F2 — all 150 tests pass on Python 3.13.18 and 3.12.16, none edited after the repair tests were committed
  notes: verification: 59737 added weaker claims removed no gap, revealed no price and completed no report, except that coverage_unknown may become coverage_incomplete for the same flag; 48249 random deliveries with and without a proof of no work show no violation; all 34 mutants of the changed function fail a test
  notes: context-packet: validator none — unavailable
  notes: full validator at 9dd60ded — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: seven of seven Acceptance Criteria met; F1 resolved, F2 resolved; no critical or important finding
  notes: verification: 38793 random deliveries agree with a separately written rule for status, nonstarts, acceptance, prices and comparability; the earlier public functions equal the previous version; removing single records from 11761 deliveries showed no unjustified improvement
  notes: Optional: say in the attribution flag why it is complete when it has neither evidence nor a reason. Show the disputed quantities when claims for one response differ only in usage. Keep a reopened mark for a result that is accepted again. Name conflicting waits as a gap. Show a price basis known only from a null amount in an inclusive subtotal. List an unknown actual model also when the planned model is unknown. Decide whether an acceptance superseded by a rejection should refute a proof of no work.
  notes: verification: review T-03 check none — unavailable
  branch: feat/delivery-coverage-report
  base_branch: feat/accepted-result-pricing
  base_commit: b5b3925585f14c468beeb88004f36a949009e4b3
  commits: e0e368496901c9911abc440419c54e0a5acd4f50 test: report delivery coverage, gaps and separate price bases, c6bec0ce44dfe0bea346e476ae285e401c9b1813 feat: report delivery coverage, gaps and separate price bases, 0682e76cff9d8edddd56fa4dfe2a4a1171ffbe2b test: pin the consistency rules of delivery reports, 8db965a877331fe3837961ae09cb43b247062ecd test: refute a proof of no work by acceptance or traces of work, 71a72fe3fc4f74dc866aa4fe3a4676283b0fb5ae fix: refute a proof of no work by acceptance or traces of work, 50b8d744696dcb8bca81cc5ba2afd9e20c311fd5 test: pin traces of work below attempts of other results, 003ebfc1048a66da0b5c2f547efc2d6ced16593f test: keep contradicted proofs visible beside weaker claims, 9dd60ded0bd232694bd06e56c3d9904f0f4d5be0 fix: keep contradicted proofs visible beside weaker claims, eab882a2874954c6c1cb1069a2156ff8ec36918c chore: update task records
  pr: none

T-04 | Assignment and phase signals | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed DONE — four Acceptance Criteria met, 202 focused tests and the full validator pass
  target_files: scripts/usage_telemetry_outcomes.py, tests/fixtures/validator-runtime/inventory-amendment.json, scripts/check-delivery-cost.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 40 tests, AC coverage 4/4
         tdd: red digest — AC-16 → test_blocked_run_with_a_repeated_signal_costs_four_and_accepts_nothing, test_no_code_phase_or_start_status_grants_acceptance, test_distinct_expenses_count_once_and_bases_stay_separate; AC-17 → test_full_queue_never_delays_the_task_or_its_ordinary_log, test_held_or_broken_lock_drops_the_record_without_waiting, test_every_gap_is_named_and_prohibits_savings_claims; AC-10 → test_failed_capture_leaves_its_attempt_missing_and_the_task_unchanged, test_unexpected_input_is_counted_and_never_raises, test_failing_sink_loses_only_its_record_without_a_retry; interface:signal-records → SignalRecordTests (7), test_every_gap_is_named_and_prohibits_savings_claims; edge → the other tests of SignalAdapterTests (14 in all) and SignalProjectionTests (19 in all)
         tdd: red output none — capture helper unavailable
  notes: tdd: green — 202 tests pass on Python 3.13.18 and 3.12.16, the 190 frozen tests are unchanged and no test was amended
  notes: tdd: green output none — capture helper unavailable
  notes: tdd: 1 test added and observed failing before its rule existed — test_restarted_phase_is_unfinished_until_it_ends_again; an expected phase that starts again after its end is unfinished
  notes: tdd: 4 tests added after a mutation check pin existing behaviour, so they passed at once — test_misnamed_field_and_deep_child_without_a_parent_are_rejected, test_default_adapter_is_bounded_and_its_status_can_be_projected, test_every_contradiction_is_an_observed_gap_with_its_claims, test_malformed_input_is_rejected_even_where_it_would_not_be_counted
  notes: orchestrator decision: root, parent and depth are bound at intake, so records that disagree on them or do not follow from the parent are a conflict, and a named parent or root outside the inventory is unlisted
  notes: tdd: 7 lineage tests added before their rule — 6 observed failing: test_result_that_moves_between_its_records_is_a_conflict, test_child_that_contradicts_its_parent_is_a_conflict, test_disputed_parent_record_does_not_hide_a_contradiction, test_cycle_of_parents_is_a_conflict, test_parent_or_root_outside_the_inventory_is_unlisted, test_no_further_assignment_record_removes_a_lineage_gap; control that passed before and after: test_consistent_tree_is_complete_after_ordinary_revisions
  notes: verification: 60000 random projections agree with a separately written rule that includes lineage, no contradicting record removed a gap, no signal changed the spend, and shuffled inputs gave identical bytes; 512 of 520 mutants fail a test and 8 are equivalent
  notes: inventory refresh: 5 source digests and 5 lock observations in the amendment, 47 dependency digests and 213 inventory digests in the guard exceptions, 1 constant each in the oracle and the guard; no inventory difference remains
  notes: known limits: a start status that contradicts the signals, a missing first assignment revision, time or policy revision that runs backwards, delivered counts that differ from the supplied records, an unexpected phase that never ends and an attempt planned without phases create no gap
  notes: architecture, script index and plan changes returned as proposed deltas, not applied
  notes: context-packet: validator none — unavailable
  notes: full validator at f7387a41 — 1010 pass, 0 fail, 2 private-pattern skips
  notes: verification check: four of four Acceptance Criteria met; no critical or important finding
  notes: verification: 48000 random projections agree with a separately written rule for gaps, spend and coverage, and no contradicting record removed a gap; 144000 submissions from real threads were all counted; 198 of 207 sampled mutants fail a test and the 9 survivors allow no wrong claim
  notes: Optional: Name an unexpected phase that starts and never ends as a gap. Report an attempt planned without phases as unknown coverage. Name a capture whose delivered count is lower or higher than the supplied records can explain. Pin with a test that a result named only by a signal is unlisted. Say in the adapter text that identifiers are bounded but their meaning is not checked, and that an exception raised by a signal handler during capture is contained. Correct the summary of the inventory comparison, which does not name unexpected phases.
  notes: verification: review T-04 check none — unavailable
  branch: feat/delivery-phase-signals
  base_branch: feat/delivery-coverage-report
  base_commit: eab882a2874954c6c1cb1069a2156ff8ec36918c
  commits: b7859d123ff2af61ce56921982c6d01dadd49d5f test: capture phase signals without delaying or accepting work, f1a348357745ae65e62e6322371af7a3ccffb54f test: name contradictory lineage and restarted phases as gaps, f7387a41c2e8804c8cd10e2f257c8cd892085262 feat: capture optional phase signals and project unfinished spend, 81cad49750a9b8090afb0ddbbfed2e2f362f39c3 chore: update task records
  pr: none

T-05 | Guarded selection and publication | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed DONE — eight Acceptance Criteria met, all three earlier findings resolved, 342 focused tests and the full validator pass
  target_files: scripts/retro_delivery_report.py, scripts/check-delivery-cost.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 56 tests, AC coverage 8/8
         tdd: red digest — AC-01 → test_filters_are_rejected_before_anything_is_opened, test_unclear_arguments_are_rejected_before_anything_is_opened; AC-02 → test_partial_authority_refuses_the_shared_store_and_selects_from_the_corpus, test_full_store_authority_selects_exact_runs_of_the_shared_store, test_dataset_may_hold_only_authorized_runs_of_the_authorized_store; AC-06 → test_revocation_adds_a_linked_report_and_keeps_the_earlier_one; AC-13 → test_revocation_adds_a_linked_report_and_keeps_the_earlier_one, test_older_revision_can_be_retried_after_a_correction; AC-14 → test_retry_after_a_lost_answer_returns_the_saved_revision, test_equal_retry_needs_valid_authority_and_unchanged_inputs, test_interrupted_publication_is_reconciled_by_a_retry; AC-21 → test_reopening_publishes_a_correction_without_a_price; interface:delivery-report → test_published_json_contains_the_built_report_unchanged; interface:report-command → GuardOrderTests (4), DeliveryAuthorityTests (7), PrivateInputTests (7), test_malformed_dataset_is_rejected, test_failing_dataset_stream_is_no_rejection; edge → the other tests of StoreScopeTests (5 in all), DatasetTests (5 in all), ChangedInputTests (3), SignedEvidenceTests (10) and PublicationTests (15 in all)
         tdd: red output none — capture helper unavailable
  notes: tdd: green — 305 tests pass on Python 3.13.18 and 3.12.16, one case of one frozen test was amended and the other 257 frozen tests are unchanged
  notes: tdd: amendment — test_claim_older_than_a_covered_run_record_proves_nothing, case 2026-01-02T00:00:01Z; old case: the whole second run, its start and end included, lies after the cutoff; new case: the run ends before the cutoff and one additional record after the cutoff follows, still expected complete; reason: the test was wrong, its comment describes one later record but its fixture moved the whole run; authorized by the orchestrator
  notes: tdd: 1 test added before its rule — test_run_is_closed_only_by_an_end_up_to_the_cutoff; observed failing for an end one second after the cutoff and for a run with records only after the cutoff, the end exactly at the cutoff passed before and after
  notes: orchestrator decision: only a run-end at or before the cutoff closes a run, otherwise the snapshot is unknown with reason run_open and the price is withheld
  notes: tdd: green output none — capture helper unavailable
  notes: tdd: 46 tests added — 7 fail for their own reason when their rule is removed in a scratch copy, test_named_worker_contradicts_the_proof_of_no_work was observed failing before its rule existed, the other 38 pin existing behaviour and passed at once
  notes: orchestrator decision: the authority has no expiry field and is revoked by removal or replacement of the registry key; a self-reported decision other than an acceptance stops with evidence_rejected
  notes: reason unexpected_failure with exit 3 was added for an unforeseen error, which is never reported as a rejection
  notes: verification: 220 real writers killed at random moments were all reconciled by a retry, and 20 races of 244 real writers saved exactly one unchanged report each; 6000 changed signed inputs gave only fixed reason codes; 924 of 995 mutants fail a test and 71 survivors are listed in the report; after the closure rule all 15 mutants of the changed lines fail a test
  notes: known limits: an attempt status that contradicts the outcome of its run is no gap, task and spec of run records are not compared with the binding, and a report directory moved into a store after publication cannot be detected
  notes: architecture, script index, suite duration and plan changes returned as proposed deltas, not applied
  notes: suite duration: about 14 seconds observed; the declared 5 stays, because the starting values of provisional units are pinned until a Linux measurement
  notes: context-packet: validator none — unavailable
  notes: full validator at fe6a1b67 — 1010 pass, 0 fail, 2 private-pattern skips (log digest verified, not rerun)
  notes: verification check: all eight Acceptance Criteria pass on their stated scenarios; not met: independent acceptance (REQ-05), Step 7 and REQ-06 for a lost withdrawal, and the invariant that no run is read before authority is verified
  notes: F1 important — scripts/retro_delivery_report.py:343-368 _attest and :531 verify_decision accept a decision when the signed worker list of its result is empty although the result has observed attempts, also when a delivery-wide attestation names the reviewer as a worker. The report is complete and comparable with price 15 or 10
  notes: F2 important — scripts/retro_delivery_report.py:640-646 _require_known_decisions compares only result and evidence digest. A correction that omits a published reopening or revocation whose digest another decision shares, or that relabels it as accepted, is published as complete with a price
  notes: F3 important — scripts/retro_delivery_report.py:143-168 and :373-392 protect a shared store only by its root. When its runs directory is a symbolic link, which the logger accepts, a run named by its physical path is opened before authority is verified, an isolated authority covers the shared runs, and reports may be saved beside them
  notes: amendment of test_claim_older_than_a_covered_run_record_proves_nothing accepted: the old case expected completeness for a run still open at the cutoff, against AC-07; the other 257 frozen tests are unchanged
  notes: Optional: refuse or name a correction of the same generation that drops a result or lowers known spend. Name a run whose failed outcome contradicts a completed attempt, a record after the run end, and a run without a start record. Document exit 130 for an interruption by the caller.
  notes: verification: review T-05 check none — unavailable
  notes: repair 1 authorized under the owner's delegation for F1, F2 and F3 of the independent review, inside the target files and with unchanged requirements; same Implementer, same execution
  notes: tdd: repair red — F1 — test → test_result_without_a_named_worker_is_not_accepted, test_worker_of_the_delivery_cannot_accept_a_result_without_named_workers, test_names_of_another_result_do_not_prove_independence, test_worker_of_the_delivery_must_be_placed_at_another_result, test_unproven_withdrawal_or_rejection_never_restores_an_acceptance, test_claim_proves_nothing_while_nobody_is_named, test_worker_of_another_result_cannot_prove_that_nobody_worked fail
  notes: tdd: repair red — F2 — test → test_withdrawal_with_a_shared_digest_cannot_be_omitted, test_withdrawal_cannot_be_relabelled, test_withdrawal_of_another_obligation_cannot_be_omitted, test_conflict_cannot_lose_one_of_its_sides, test_withdrawal_cannot_be_moved_out_of_effect, test_correction_of_one_generation_keeps_every_result_and_obligation fail
  notes: tdd: repair red — F3 — test → test_run_behind_a_linked_runs_directory_is_never_opened, test_isolated_scope_never_covers_the_linked_runs, test_isolated_scope_never_contains_the_target_of_a_linked_root, test_reports_are_never_saved_beside_or_among_linked_runs, test_run_with_a_second_name_is_never_opened, test_isolated_corpus_may_not_hold_the_target_of_a_shared_run fail
  notes: tdd: repair control — 4 tests passed before the repair and still pass: test_correction_may_change_amounts, test_later_decision_settles_a_published_withdrawal, test_run_of_a_requested_store_with_linked_runs_is_never_opened, test_store_with_linked_runs_still_works_with_full_authority
  notes: tdd: repair green — 337 tests pass on Python 3.13.18 and 3.12.16, all 305 earlier tests are unchanged; test_correction_without_any_decision_loses_the_published_ones was added and observed failing during the repair, 8 more tests pin the repaired rules after a mutation check
  notes: orchestrator decision: the history rule is strict for every published state, acceptances included; a decision that settles a published withdrawal, conflict or rejection must be observed after the published cutoff
  notes: tdd: repair red, second step — F2 — test → test_acceptance_cannot_be_relabelled, test_withdrawal_survives_a_generation_without_its_result, test_older_report_must_exist_unchanged, test_older_report_is_verified_like_the_direct_predecessor, test_honest_chain_reads_every_ancestor_once fail
  notes: tdd: amendment — test_older_revision_can_be_retried_after_a_correction and test_predecessor_must_be_the_unchanged_previous_report, inputs only; old input: the correction relabels the published acceptance of the second result, sequence 1, as rejected; new input: the acceptance stays as sequence 1 and a rejection follows as sequence 2; every assertion is unchanged; reason: the fixtures rewrote a published signed decision instead of adding new evidence, against REQ-21 and REQ-06; authorized by the orchestrator
  notes: tdd: repair green, second step — 342 tests pass on Python 3.13.18 and 3.12.16; before the amendment exactly these two tests failed
  notes: repair verification, second step: 900 random chains of up to five revisions agree with a separately written rule, 133 of 135 mutants of the changed lines fail a test and the 2 survivors are covered by neighbouring checks, 31 ancestors take 0.4 seconds with constant peak memory
  notes: repair verification: 2400 random cases each for F1 and F2 agree with separately written rules, every mutant of the history functions fails a test and the 2 survivors in the other changed lines allow nothing, 60 killed writers were reconciled and 8 races saved one report each
  notes: repair known limits: a published report has no sequences, so a decision that outranks a published withdrawal must be observed after the published cutoff; a run linked into a store under another file name is not recognized; every earlier revision must stay unchanged in the report directory, or no further correction can be published
  notes: context-packet: validator none — unavailable
  notes: full validator at fd625669 — 1010 pass, 0 fail, 2 private-pattern skips (log digest verified, not rerun)
  notes: verification check: eight of eight Acceptance Criteria met; F1 resolved, F2 resolved, F3 resolved; no critical or important finding
  notes: verification: 700 random worker assignments and 260 random chains of up to five revisions agree with separately written rules, all 650 honest corrections were accepted; 180 killed real writers were reconciled, 24 races of 8 real writers saved one report each; 31 of 31 applied mutants fail a test
  notes: amendments of test_older_revision_can_be_retried_after_a_correction and test_predecessor_must_be_the_unchanged_previous_report accepted: only the correction inputs changed, the old ones rewrote a published decision; the case change of test_claim_older_than_a_covered_run_record_proves_nothing is accepted too; every other frozen test is unchanged
  notes: Optional: Refuse or name a correction whose frozen lists shrink against an earlier report. A dropped missing attempt in the same generation, or a dropped undecided obligation in a later one, turns a withheld price into a complete report. Name a withdrawal of another contract, a rejection of another object and an acceptance older than the work as a gap. Name a run whose failed outcome contradicts a completed attempt, a record after the run end and a run without a start record. Document exit 130 for an interruption by the caller.
  notes: verification: review T-05 check none — unavailable
  branch: feat/delivery-report-publication
  base_branch: feat/delivery-phase-signals
  base_commit: 81cad49750a9b8090afb0ddbbfed2e2f362f39c3
  commits: e5994c3375b7abe250cf781222e326b10710f0d0 test: publish delivery reports only with verified authority, f339df43f2823e70a7bb4d33fd462e357d91a524 test: pin guarded publication and runs open at the cutoff, fe6a1b67d01b85eafd5bd3b9d476292dc49e5b28 feat: publish linked delivery reports under signed authority, 475cb33b4a54967558bddc8962d7d6a4a001f53b test: require proven independence and complete report history, fd6256691a3caa88167c3dd30bafd10131094f42 fix: keep published decisions and protect linked run directories, c15895d45cbccc21eb869fd31d1a2f3f186f7e3a chore: update task records
  pr: none

T-06 | Retrospective integration | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed DONE — six Acceptance Criteria met, both earlier findings resolved, 49 focused tests pass, heavy checks deferred to the final check of the specification
  target_files: workflows/retro.md, docs/USAGE-TELEMETRY.md, docs/USAGE.md, docs/PIPELINE.md, docs/reference/commands.md, docs/reference/manifest.json, .ai/principles/coding.md, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, scripts/check-delivery-cost.py, scripts/check-lint-instructions.py
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: target files also include tests/validator-runtime-oracle.py, because the reviewed amendment digest is pinned there, and scripts/README.md if its rows change
  notes: worker route reselected with current evidence after the observation date passed; the first reservation was refused and launched nothing
  notes: tdd: integration, contract, smoke — 19 failing tests, AC coverage 6/6
         tdd: red digest — AC-01 → test_filters_are_rejected_before_anything_is_opened, test_store_is_untouched_until_the_authority_is_verified, test_filters_are_never_combined_with_a_selection, test_unverified_selection_stops_before_the_store_is_checked, test_workflow_offers_the_delivery_and_guards_it_first; AC-02 → test_equal_task_numbers_of_other_runs_never_reach_the_report, test_selection_returns_only_the_exact_pairs, test_empty_list_of_runs_selects_nothing, test_store_is_the_one_that_the_check_returned; AC-11 → test_delivery_mode_adds_one_field_and_keeps_the_evidence_label, test_both_modes_keep_every_input_and_stored_report and the 5 pins; interface:report-command → test_route_stops_at_each_failing_command, test_lost_answer_is_settled_by_the_same_route, test_missing_jq_publishes_nothing; interface:signal-records → test_signals_are_optional_disabled_lossy_and_no_evidence; interface:delivery-report → test_published_report_equals_the_direct_build, test_incomplete_corpus_is_published_as_a_gap; guidance → test_operating_obligations_are_stated, test_documented_examples_have_the_accepted_fields
         tdd: red output none — capture helper not used
  notes: tdd: 5 characterization tests pin the exact ordinary loader output and pass before the change — test_every_ordinary_filter_keeps_its_exact_output, test_empty_store_and_single_run_keep_their_exact_output, test_malformed_line_and_missing_start_keep_their_exact_output, test_missing_jq_keeps_its_exact_output, test_invalid_filters_keep_their_refusal
  notes: interface pinned by the tests: the loader reads the saved answer of check from the file named by SELECTION, an empty value is the ordinary mode; the route block starts with "# Guarded delivery route." and uses DELIVERY, PROJECT, AUTHORITY, AUTHORITY_KEY, STORE, REPORTS, HELPER, LOADER, SINCE, PIPELINE and LIMIT
  notes: tdd: green — the frozen 366 delivery tests are unchanged and pass with 7 added tests (373) on Python 3.13 and 3.12; 5 of them were written after the implementation, 2 for the temporary directory were observed failing first; 34 variants of the route and loader lines each failed a test before the last loader line changed
         tdd: green output none — capture helper not used
  notes: scope extended by the orchestrator with scripts/check-lint-instructions.py; the registration of the three lines cleared both failures that this change caused
  notes: test_migrated_sections_name_current_readers_and_evidence failed on the committed base because 4f9a67a6 added references to two rules in .ai/memory/architecture.md; both are now recorded as added readers
  notes: the loader makes its scratch directory from a template below TMPDIR, because the macOS tool ignores TMPDIR without one; other systems hide the old mistake
  notes: architecture entry for the delivery route and the document placement row are proposed as deltas, not applied
  notes: the usage retrospective suites need a TMPDIR on a physical path on macOS
  notes: target files extended by scripts/check-lint-instructions.py under the owner's delegation: registration of three new stop lines, and two added readers that the base had not recorded
  notes: context-packet: validator none — unavailable
  notes: validation: NEEDS WORK — criterion interface:report-command is partial. The route stops on every nonzero exit, but reports an unavailable jq (dataset_rejected) and a failed write of the loader (jq exit 2 on a full disk) as exit 2, a rejected input for which the owner must sign a new authority. The specification requires inconclusive for unavailable dependencies, and the guide promises exit 3 for a failed write
  notes: validation: the other five criteria are met by independent execution; the 366 frozen tests are unchanged; 373 tests pass on Python 3.13 and 3.12
  notes: verification: review T-06 check none — unavailable
  notes: repair 1 authorized under the owner's delegation for the important finding of the independent review and its findings 2 to 6, inside the target files and with unchanged requirements; same Implementer, same execution
  notes: tdd: repair red — authorized repair 1 — F1 — test → test_failed_loader_is_inconclusive, test_failed_write_and_failed_linter_are_inconclusive, test_missing_dependency_is_named_and_inconclusive, test_unusable_temporary_directory_is_inconclusive fail
  notes: tdd: repair red — authorized repair 1 — F2, F3, F6 — test → test_conditions_of_both_modes_are_stated fails for each missing statement; test_interruption_keeps_its_code_and_publishes_nothing fails for SIGINT to the route alone
  notes: tdd: repair red — authorized repair 1 — F4 — test → test_extract_never_lies_in_a_default_store_or_beside_linked_runs fails for the default store, the linked runs and their parent
  notes: tdd: repair control — authorized repair 1 — F5 and F6 — test_exported_values_never_filter_the_selected_runs, test_command_ignores_the_python_settings_of_the_user, test_project_path_may_contain_a_space, test_ambiguous_run_files_are_rejected and test_partial_answer_is_published_as_a_gap pass before the repair; the first three fail on their variants
  notes: tdd: repair green — authorized repair 1 — F1 to F6 — all 385 delivery tests pass on Python 3.13 and 3.12, the 373 earlier tests are unchanged
  notes: a second start record of the same project is accepted; only one that names another project gives dataset_rejected, and the guide says so
  notes: validation: NEEDS WORK after repair 1 — criterion interface:report-command is partial. If the volume of TMPDIR is too full for the copy of one run but not for the later files, the loader marks that run unreadable, hides the write error and returns partial. The route then exits 0 and saves an immutable provisional report that can name a present run as missing. The same route with free space ends with exit 2, revision_conflict. Reproduced on a real 4 MB volume and with a killed jq process
  notes: validation: the cause is the else branch of snapshot() in workflows/retro.md; an unreadable file with a selection must end the loader with a failure. A private copy with that one line gives exit 3 for the same cases
  notes: validation: the other five criteria are met by independent execution; the 366 frozen tests and the 373 tests before the repair are unchanged; 385 tests pass on Python 3.13 and 3.12
  notes: verification: review T-06 check none — unavailable
  notes: repair 2 follows the reviewer's recommended route under the owner's delegation, because a failed write in the snapshot of the loader still published a provisional report; same Implementer, same execution, unchanged requirements
  notes: tdd: repair red — authorized repair 2 — F1 — test → test_one_failed_call_never_changes_the_answer, test_failed_copy_of_any_run_publishes_nothing, test_unreadable_runs_are_a_failure_and_no_gap, test_loader_without_jq_fails_for_a_delivery fail; test_changed_store_does_not_excuse_a_failed_linter was added with the last simplification and is shown by its variant
  notes: tdd: repair control — authorized repair 2 — F1 — test_ordinary_mode_still_reports_an_unreadable_run passes before and after the repair
  notes: tdd: repair green — authorized repair 2 — F1 — all 391 delivery tests pass on Python 3.13 and 3.12, the 385 earlier tests are unchanged
  notes: decision: a store that really changed between two complete snapshots is still published as provisional with the gap lint_unstable, because AC-07 and the committed test test_partial_answer_is_published_as_a_gap require it; every other partial or unavailable answer ends with exit 3
  notes: deferred to the final check of the specification by the user's rule: full contract validator, whole delivery suite on two Python versions, instruction, guard, inventory, usage and hook suites on commit 10feba7c
  notes: context-packet: validator none — unavailable
  notes: verification check after repair 2: DONE — six of six Acceptance Criteria met. The finding is resolved: with a large run that is not the last one on a real full 4 MB volume the loader of 1afbacd9 publishes a provisional report with exit 0, and 10feba7c ends with exit 3 and saves nothing. No critical or important finding is open
  notes: verification check evidence on Python 3.13: the seven allowed test classes pass (49 tests), eight own scenarios pass, and no test of c15895d4, 7013067d or 1afbacd9 was changed or removed
  notes: Optional: name the affected run file when the loader refuses an incomplete read, and state this refusal in the pending architecture entry
  notes: verification: review T-06 check none — unavailable
  branch: feat/delivery-retrospective
  base_branch: feat/delivery-report-publication
  base_commit: c15895d45cbccc21eb869fd31d1a2f3f186f7e3a
  commits: 7013067db060070d2e47c3a9cd2fac0e4f14a724 test: route deliveries through one guarded retrospective loader, 007d98c5573e526c098f6a2c20c751968f98a9be test: pin route safety and register reviewed instruction readers, 05c028d6006d50409f7805ac8d4e2a5c3e50eab9 feat: report one closed delivery through the retrospective workflow, df1a25753fcdddcc02d0563e9088c3129e9ba8a2 test: separate failed tools from rejected delivery input, 1afbacd9d4d1e811d5366fb92f2f3c69e3b20a93 fix: report a failed loader as inconclusive and always remove extracts, fbce16c924fcb3589f3a24207c66558733eca15e test: reject reports built from incomplete run copies, 10feba7c161e342efcf32964587ba3dcaec1a3f8 fix: stop delivery reports when a run cannot be read completely, bd2ad51ba466fa0cc70b2b79d7cfeacb4ed9fa46 chore: update task records, 4f1bc65d826eb28c637667e41c7a4336f33906c6 chore: update task records, cc597fbf00b75f1f05098cd6c4dd94ad55e1d729 chore: update task records, 32c6f9101cdf21fe2b04d124648028f828c0b1a0 chore: update task records, 3c27dd1d971779eb17538c47fb9f0f145b279a0f chore: update task records
  pr: none

## Execution Report
- T-01: reviewed — delivery expense reconciliation, one repair, final independent verdict DONE
- T-02: reviewed — accepted result pricing, one repair, final independent verdict DONE
- T-03: reviewed — coverage and valuation report, two repairs, final independent verdict DONE
- T-04: reviewed — assignment and phase signals, final independent verdict DONE
- T-05: reviewed — guarded publication, one repair, final independent verdict DONE
- T-06: reviewed — retrospective integration, two repairs, final independent verdict DONE

Completed 6, blocked 0, deferred 0, not reached 0. No composite.
spec-run: proposals retained for post-delivery review; no application. Do Now: none.
Deferred to the single final run of the specification: full contract validator, whole delivery suite on two Python versions, instruction, guard, inventory, usage and hook suites on the final revision.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|-----------|--------|
| Interface expense-view — reconcile_expenses returns plain JSON values with totals per price basis as decimal strings, expected, observed, missing and unexpected attempt IDs, unattempted_result_ids for assignments without a listed attempt, conflicts with every claim and disjoint expense references, all sorted deterministically. | PASS: `reconcile_expenses` in scripts/retro_delivery.py returns exactly these fields, sorted. Tests read: test_view_exposes_disjoint_references_that_explain_the_totals and test_permuted_input_gives_an_identical_view (names and registration), test_conflicting_claims_do_not_depend_on_coverage_order (body). P1 shuffled responses and decisions. |
| Interface decision-view — resolve_decisions returns accepted, rejected, reopened and unresolved result IDs with the deciding revision per obligation, and price_results returns the exact price or null with its reasons per price basis. An exact price is a decimal string, or a reduced fraction such as 10/3 when no finite decimal exists. | PASS: `resolve_decisions` and `price_results` in scripts/retro_delivery.py; test_view_exposes_the_deciding_revision_of_every_obligation. P1 compared 3000 prices, fractions included, with an exact Fraction rule. |
| Interface delivery-report — build_report returns schema version 1 with the immutable delivery key, status provisional or complete, population sets, evidence flags, totals, prices, gaps, comparable and input digest, and validate_report accepts exactly that shape. | PASS: `_describe`, `build_report` and `validate_report` in scripts/retro_delivery.py; test_report_carries_the_delivery_key_and_no_private_detail. The `report` helper of the suite validates every built report. P1 did the same for over 3000 reports. |
| Interface signal-records — assignment/v1 and signal/v1 are bounded typed JSON values with schema version 1, and the disabled default adapter returns accepted, dropped or disabled without waiting. | PASS: `validate_assignment`, `validate_signal` and `SignalAdapter` in scripts/usage_telemetry_outcomes.py; test_capture_is_disabled_without_exact_local_consent and test_held_or_broken_lock_drops_the_record_without_waiting. P4: the default adapter answered `disabled`, an enabled one `accepted` and `dropped`. |
| Interface report-command — retro_delivery_report.py check emits exact project and run pairs after all guards, publish reads the loader dataset from standard input, and both exit 0, 2 or 3. | PASS: `_select`, `_publish` and `EXIT_CODES` in scripts/retro_delivery_report.py; test_partial_authority_refuses_the_shared_store_and_selects_from_the_corpus. P2 saw exits 0 and 2; tests read cover 3. An interruption by the caller ends with 130, which is the documented signal convention and no result of either operation. |
| Known spend never decreases because a result is rejected, reopened, stopped or unresolved. | PASS: totals come only from `reconcile_expenses`, which never reads decisions or status. P1: known spend equalled the full sum in 3000 deliveries with random decisions and attempt statuses. P2: 30 stayed 30 through acceptance, reopening and rejection. |
| One response identity and one expense ID contribute at most once to each price basis. | PASS: `_distinct_claims` and `_reconcile_shared` in scripts/retro_delivery.py. P1 used random duplicate responses and a shared expense listed up to three times. P2 listed one response of 20 twice and published 30. |
| Acceptance comes only from independently verified decisions on the same delivered object and contract. | PASS: `_applies` and `_decide` in scripts/retro_delivery.py, `_is_independent` and `_attest` in scripts/retro_delivery_report.py; test_decision_for_another_object_or_contract_does_not_apply and test_claimed_acceptance_without_independent_decision_counts_nothing. P2: a self-made withdrawal and rejection stopped with evidence_rejected. |
| No run, store path or evidence file is read before the argument guard passes, and no run is read before authority is verified. | PASS: `_run` parses first, and `_authorize` verifies binding, authority, evidence and store in this order. test_filters_are_rejected_before_anything_is_opened (command and route), test_files_are_opened_only_in_the_order_of_trust and test_store_is_untouched_until_the_authority_is_verified use an access monitor and a pipe that blocks any reader. |
| Ordinary retrospective invocations keep byte-identical loader output. | PASS: P3 compared the base loader with the current one: identical in 6 filter combinations. test_every_ordinary_filter_keeps_its_exact_output pins the exact bytes. |
| Signal capture never waits, retries, reads the log store or changes a task result. | PASS: `_capture` uses `acquire(blocking=False)` and one attempt, and `submit` contains every ordinary exception. test_full_queue_never_delays_the_task_or_its_ordinary_log records no file, process, connection or sleep event. The caller's consent function must answer at once, as the guide states. |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| AC-01 — Given a delivery and a limit, when evaluated, then no store access occurs and an argument error is returned. | PASS: test_filters_are_rejected_before_anything_is_opened in GuardOrderTests and DeliveryRouteTests. P2: `--limit 3` gave exit 2, arguments_rejected and no report. |
| AC-02 — Given equal task numbers in different projects and authority for only part of a shared store, when evaluated, then the full-store scan is refused unless an authorized isolated corpus is provided. | PASS: test_partial_authority_refuses_the_shared_store_and_selects_from_the_corpus and test_equal_task_numbers_of_other_runs_never_reach_the_report. P2: three runs shared one task number, the shared store gave store_rejected and the isolated corpus published with 2 selected runs. |
| AC-03 — Given child amounts 2 and 3, a duplicate of the first, parent subtotal 5 and failed retry 4 with a distinct response, when evaluated, then the known total is 9 and a separate coordinator response of 1 raises it to 10. | PASS: test_inclusive_subtotal_and_duplicate_add_nothing_to_known_total and test_separate_coordinator_response_raises_known_total use exactly these amounts. |
| AC-04 — Given different amounts for the same response or an unknown parent breakdown, when evaluated, then both claims remain visible and no saving is asserted. | PASS: test_different_amounts_for_one_response_are_both_quarantined, test_subtotal_without_breakdown_is_quarantined_with_its_possible_items and test_conflicting_claims_stay_visible_with_their_amounts. |
| AC-05 — Given cost 9 and an accepted flag missing its independent decision or mandatory approval, when evaluated, then cost remains 9, the denominator is zero and the price is undefined. | PASS: test_claimed_acceptance_without_independent_decision_counts_nothing and test_missing_mandatory_approval_prevents_acceptance. |
| AC-06 — Given a verified acceptance followed by a verified revocation, when evaluated, then the later report removes the result and preserves the earlier report and costs. | PASS: test_later_withdrawal_removes_acceptance_only_from_the_later_view and test_revocation_adds_a_linked_report_and_keeps_the_earlier_one. P2: earlier report files stayed byte-identical after three later revisions. |
| AC-07 — Given an open parent, unstable lint snapshot, unmatched attempt or missing price, when evaluated, then the report names the gap and is provisional. | PASS: test_every_gap_is_named_and_makes_the_report_provisional covers each case by name, ID and withheld price. |
| AC-08 — Given disabled collection or only an authorized aggregate, when evaluated, then no collection is enabled and no role allocation is inferred. | PASS: test_absent_collection_or_a_lone_aggregate_leaves_role_allocation_unknown; attribution is unknown with a reason and the role never appears in the report. |
| AC-09 — Given a subscription without a verified tariff and overlapping waits [1,5) and [3,7) on one clock, when evaluated, then the wait union is 6 and no payment is inferred. | PASS: test_subscription_without_a_tariff_gives_waits_but_no_payment uses exactly these values. |
| AC-10 — Given a stop and resume with only the latest leaf-quality row available, when evaluated, then missing attempts are identified against the inventory and collection failure cannot block delivery. | PASS: test_resumed_work_lists_every_unobserved_earlier_attempt and test_failed_capture_leaves_its_attempt_missing_and_the_task_unchanged. |
| AC-11 — Given ordinary filters and a selected corpus below five runs, when evaluated, then the old mode has identical output and the new findings are labeled weak evidence. | PASS: P3 for identical output. test_delivery_mode_adds_one_field_and_keeps_the_evidence_label checks 4 and 5 runs, and workflows/retro.md orders the label below five runs. The published files carry only the run count, see finding 2. |
| AC-12 — Given a frozen list A, B and only a priced A, when the report is built, then B appears in missing attempts, A remains in known cost and comparison is disabled. | PASS: test_unobserved_expected_attempt_is_missing_and_known_cost_remains. P5 showed the same through the published route. |
| AC-13 — Given two generations for the same result, when the later decision revokes acceptance, then both reports remain available and the current result contributes zero acceptances. | PASS: test_result_keeps_one_identity_across_closure_generations and test_revocation_adds_a_linked_report_and_keeps_the_earlier_one, which uses generations 1 and 2. |
| AC-14 — Given a persisted report with a lost acknowledgement, when the same authorized snapshot is submitted again, then the saved revision is returned without adding another report. | PASS: test_retry_after_a_lost_answer_returns_the_saved_revision and test_lost_answer_is_settled_by_the_same_route. P2: the repeated route answered `existing`. |
| AC-15 — Given one verified accepted assignment costing 6 and a separate stopped assignment costing 5 in the same complete scope, when priced together, then the denominator is one and the price is 11. | PASS: test_price_includes_the_cost_of_stopped_work. P1 gave 11 for the same amounts with a failed attempt, a duplicate and an inclusive subtotal added. |
| AC-16 — Given a blocked run costing 4 and a repeated signal, when projected, then spend is 4 and accepted count is zero until separate verified closure. | PASS: test_blocked_run_with_a_repeated_signal_costs_four_and_accepts_nothing; P4 gave the same result. |
| AC-17 — Given a full queue at design or test time, when the task advances, then ordinary logging continues with zero adapter log reads, no retry delays the task and missing coverage prohibits savings claims. | PASS: test_full_queue_never_delays_the_task_or_its_ordinary_log. P4: a full queue gave coverage incomplete and savings claims disallowed. The logger itself is unchanged by this work. |
| AC-18 — Given cancellation, failed attempts, quota stops, owner intervention, rejection or a late defect, when reconciled, then each retained expense appears once and a reopened result loses current acceptance. | PASS: test_unsuccessful_attempts_each_contribute_their_expense_once (all five statuses, duplicated records) and test_later_withdrawal_removes_acceptance_only_from_the_later_view (revoked, reopened, defect). |
| AC-19 — Given disjoint costs 10 and 20, the first result accepted and all other checks complete, when the second decision is absent, rejected or accepted, then known spend stays 30 and prices are respectively null, 30 and 15. | PASS: test_second_decision_controls_the_price_of_the_same_spend. P1 gave null, 30 and 15; P2 published 15 and 30. |
| AC-20 — Given a wholly missing control assignment, a repeated inclusive subtotal and a candidate with measured tokens but no bill, when reconciled, then the control ID appears as missing, the subtotal adds nothing, tokens remain visible and no cash comparison appears. | PASS: test_missing_control_and_unbilled_tokens_stay_visible_without_comparison, with and without a listed control attempt. |
| AC-21 — Given two accepted results costing 30 in total, when a verified reopening of the second precedes replay of its older acceptance, then the corrected report retains 30, counts one acceptance and withholds price pending resolution. | PASS: test_replayed_older_acceptance_cannot_restore_a_reopened_result (every order) and test_reopening_publishes_a_correction_without_a_price. P1 gave 30, one acceptance and null with result_reopened. |

### Off-limits
| Constraint | Status |
|------------|--------|
| No second log reader or additional adapter access to the log store. | PASS: only the loader in workflows/retro.md reads run contents. The command looks at names and metadata; test_files_are_opened_only_in_the_order_of_trust requires that it opens no run file. The adapter reads no file. |
| No live collection activation, provider call or network access. | PASS: no network import in the three scripts. The adapter needs exact consent and has no caller (P4 name search, `docs/USAGE-TELEMETRY.md → Phase signals`). |
| No archive repair, new shared store or change to pricing arithmetic. | PASS: the change list holds no pricing, archive or logger file. Earlier functions of scripts/usage_telemetry_outcomes.py are untouched; the diff only adds imports and new code. Reports go to a private directory that the owner names. |
| No change to the frozen validator baseline, check identities or unrelated inventory entries. Reviewed digest refreshes for files changed here are allowed. One exception, approved by the owner on 2026-12-29: refresh the stale entries of `scripts/check-codegraph-navigation.py` and their dependent digests in a separate, independently reviewed commit. | PASS: `FROZEN_INVENTORY_SHA256` is unchanged. Amendment changes concern only the navigation suite, refreshed in the separate commit b5d420d0, and scripts/usage_telemetry_outcomes.py. A structural comparison of the guard exceptions shows only digest values changed: 213 inventory digests, 47 for the outcomes script, 1 for workflows/retro.md. File digests match their pins; the derived inventory digest passed the oracle and amendment suites of the final run. |
| No change to existing usage record bytes. | PASS: no stored record is in the diff. P2: every run file of both synthetic stores kept its digest across all publications. test_both_modes_keep_every_input_and_stored_report. |
| No edit of installed copies and no deployment. | PASS: for the reviewed change, every changed path lies in the repository, and none is an installed copy. I did not inspect the installed copies themselves. |

### Check Findings
No failed check. The single final run on `4f1bc65d` covers `test` (1010 passed, 0 failed, 2 skipped because no private hygiene pattern file is configured) and 23 further suites. `lint` exits 0 with bash 5.3.0(1)-release. With the macOS system bash 3.2.57 it exits 1, because that version cannot parse an old line of `scripts/validate-contracts.sh`. This change touches no shell file. shellcheck is not installed on this host. `typecheck` is not defined. The full results are in `## Final Verification`.

verification: review task contract none — unavailable

## Code Review

### Findings

1. **optional, the most relevant one. A correction can drop a published gap.** `scripts/retro_delivery_report.py`, `_require_kept_decisions`.
 - Only published decisions are compared with earlier revisions, not the frozen attempt list.
 - Reproduction (P5): revision 1 listed a missing attempt and was provisional with a null price. Revision 2 of the same generation left that attempt out, was signed again and became `complete` with price 15.
 - I kept it optional because it needs a new signature and a new claim that the inventory is complete, no criterion covers it, and the guide names it under Known limits.
 - Recommendation: refuse or name a shrinking list before any live use.

2. **optional. The published files do not carry the weak evidence label.** `scripts/retro_delivery_report.py`, `_summary` and `_build_document`.
 - Reproduction (P2): a report over 2 runs says `Comparable: yes`. The summary shows neither the number of selected runs nor the label, and the JSON shows only `runs.selected_count`.
 - Later consumers read these files without the workflow text that orders the label.
 - Recommendation: add the selected run count and the label to the summary.

3. **optional. The accepted form of amounts is not documented and differs between the two parts.** `docs/USAGE-TELEMETRY.md → Prepare the private inputs`.
 - A delivery refuses `"0.10"` because amounts may not end in zero. On the command this appears as `evidence_rejected` without a cause. The signal projection accepts the same text and shows `0.1`.
 - Recommendation: state the form in the guide.

4. **optional. Some fields of the specification's data model cannot be recorded.** `scripts/retro_delivery.py`, `_validate_attempts`.
 - Attempts hold no reason, model version or effort. First pass, rework and interventions by cause have no place, and unknown fields are refused. The report holds neither the closure reference nor a separate closure status; the binding digest is the only link.
 - No REQ or AC requires them, and I found no recorded divergence.
 - Recommendation: record the divergence when the specification is synchronized.

5. **optional. A hanging tool has no time limit.** `workflows/retro.md → ## Delivery report`.
 - The specification asks that timeouts are recorded as inconclusive. Failures and interruptions are, but a loader that never returns makes the route wait until someone interrupts it.
 - By reading, not reproduced: nothing is published in that case.

6. **optional. Two tests prove slightly less than their criterion.** `scripts/check-delivery-cost.py`.
 - test_full_queue_never_delays_the_task_or_its_ordinary_log uses a Python list as the ordinary log, not the real logger.
 - test_blocked_run_with_a_repeated_signal_costs_four_and_accepts_nothing uses the older outcome summary as the separate closure, not a delivery report.

7. **optional. The decision record still describes the state before implementation.** `.ai/adr/0071-task-050-delivery-report-authority.md` says `(planned)` for an existing script, `Provisional` and "Not yet verified". Update it at closure.

8. **optional. The workflow header does not name the new output.** `workflows/retro.md` still lists only `docs/analysis/*.md` under `writes:`, so `docs/reference/commands.md` omits the private report directory. The ordinary report location was already missing there.

**The parts as one system**
- The interfaces fit: P2 went from logged runs through a first report, a retry, a reopening, a rejection and a fourth revision under full-store authority.
- Refused as intended in P2: a filter, a shared store under partial authority, an analysis signature, a dropped decision, a settling decision older than the published cutoff, and a self review.
- No temporary extract was left after any route.
- No dead code: every single-use name is a public entry point or an argparse hook.
- Both the delivery transform and the signal projection reconcile expenses with their own code. Their purposes differ, and I found no contradiction except finding 3.

**Tests as code**
- The suite's history removes only 6 lines after they were first committed. Two are import lines. The other four belong to amendments recorded in the state file: a fixture order, one case of the claim-age test and two correction inputs. No assertion was weakened, and none of the recorded reasons blames the implementation.
- I found no vacuous assertion in the tests I read.
- The product files, suite, workflow and guide hold no planning identifiers and no Cyrillic text. Commit messages hold no attribution.

### Summary
0 critical, 0 important, 8 optional. The repository checks passed in the single final run, see `## Final Verification`.

verification: review task review none — unavailable

## Issue List

Split applied automatically: critical and important findings are approved, optional findings are deferred.

### Approved
None

### Deferred
1. Refuse or name a frozen list that shrinks in a correction
    Reason: optional, no requirement or criterion depends on it. Recommended before any live use.
2. Show the selected run count and the weak evidence label in the published files
    Reason: optional, no requirement or criterion depends on it. Recommended before any live use.
3. Document the accepted form of amounts
    Reason: optional, no requirement or criterion depends on it.
4. Record the data model fields that the report cannot hold
    Reason: resolved without a code change. The specification reconciliation records the divergence.
5. Bound the time of a hanging tool in the delivery route
    Reason: optional, no requirement or criterion depends on it.
6. Use the real logger and a delivery report in two tests
    Reason: optional, no requirement or criterion depends on it.
7. Update the decision record after verification
    Reason: resolved without a code change. The decision record is updated during validation closure.
8. Name the private report directory in the workflow header
    Reason: optional, no requirement or criterion depends on it.

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Deferred
- Refuse or name a frozen list that shrinks in a correction — optional, no requirement or criterion depends on it. Recommended before any live use. [source: issues]
- Show the selected run count and the weak evidence label in the published files — optional, no requirement or criterion depends on it. Recommended before any live use. [source: issues]
- Document the accepted form of amounts — optional, no requirement or criterion depends on it. [source: issues]
- Bound the time of a hanging tool in the delivery route — optional, no requirement or criterion depends on it. [source: issues]
- Use the real logger and a delivery report in two tests — optional, no requirement or criterion depends on it. [source: issues]
- Name the private report directory in the workflow header — optional, no requirement or criterion depends on it. [source: issues]

## Final Verification
verification-record: {"observed_at": "2026-12-30T07:39:42Z", "source_tips": {".": "4f1bc65d826eb28c637667e41c7a4336f33906c6"}, "provenance": "Independent task-wide reviewer for the contract and code. The orchestrator, who wrote no implementation or test, ran the commands once.", "coverage": "The complete change on macOS with Python 3.13.18, the delivery suite also with Python 3.12.16. Only result lines of the combined output are kept as stdout. Not covered: Linux, Python 3.11, a real root-owned key registry, live data, tests/golden-runs.py and the private hygiene patterns. The lint command ran after the suites with bash 5.3.0(1)-release, it fails with the macOS system bash 3.2.57 on an unchanged file.", "commands": [{"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "OK\n  Passed: 1010\n  Failed: 0\n  Skipped: 2", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-delivery-cost.py"], "exit_code": 0, "stdout": "Ran 391 tests in 113.927s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-delivery-cost.py"], "exit_code": 0, "stdout": "Ran 391 tests in 132.249s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-lint-instructions.py"], "exit_code": 0, "stdout": "Ran 133 tests in 192.288s\nOK (skipped=1)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/lint-instructions.py"], "exit_code": 0, "stdout": "info reserved-names-absent claude\ninfo reserved-names-absent codex", "stderr": ""}, {"argv": ["bash", "scripts/measure-context.sh", "check", "--root", "."], "exit_code": 0, "stdout": "Instruction check: passed", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-tiering.py"], "exit_code": 0, "stdout": "Ran 291 tests in 120.267s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-gen-docs.py"], "exit_code": 0, "stdout": "Ran 16 tests in 7.782s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-inventory-amendment.py"], "exit_code": 0, "stdout": "Ran 5 tests in 97.121s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-oracle.py"], "exit_code": 0, "stdout": "Ran 27 tests in 34.871s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard.py"], "exit_code": 0, "stdout": "Ran 6 tests in 0.181s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-production.py"], "exit_code": 0, "stdout": "Ran 2 tests in 0.012s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-regressions.py"], "exit_code": 0, "stdout": "Ran 24 tests in 0.136s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-allowlist-guard.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.101s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-external-source-guard.py"], "exit_code": 0, "stdout": "Ran 5 tests in 6.629s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/usage-retrospective-integration.py"], "exit_code": 0, "stdout": "Ran 7 tests in 0.531s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/usage-retrospective-outcome-timing.py"], "exit_code": 0, "stdout": "Ran 11 tests in 8.477s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/usage-empty-retrospective.py"], "exit_code": 0, "stdout": "Ran 2 tests in 0.107s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/usage-accepted-outcomes.py"], "exit_code": 0, "stdout": "Ran 15 tests in 0.001s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/usage-outcome-tool-cost.py"], "exit_code": 0, "stdout": "Ran 8 tests in 2.397s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/usage-outcome-unattributed-workload.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.454s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/usage-unpriced-accepted-outcome.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.288s\nOK", "stderr": ""}, {"argv": ["bash", "tests/hook-timing.sh"], "exit_code": 0, "stdout": "Ran 51 tests in 49.579s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-codegraph-navigation.py"], "exit_code": 0, "stdout": "Ran 14 tests in 68.854s\nOK", "stderr": ""}, {"argv": ["bash", "-c", "for f in scripts/*.sh hooks/*.sh tests/*.sh; do bash -n \"$f\" || exit 1; done; command -v shellcheck >/dev/null && shellcheck -S warning scripts/*.sh hooks/*.sh tests/*.sh || true"], "exit_code": 0, "stdout": "", "stderr": ""}]}

## Spec Sync
sync: complete
synced_at: 2026-12-30T07:40:46+00:00
deltas: 1 (implemented-differently: 0, not-implemented: 1, implemented-beyond: 0)
spec: .ai/specs/completed/050-delivery-cost-report.md

## Improvement Proposals (T-01)
### Do Now
None
### Do Later
None
### Optional
- Flag an attempt whose only evidence is an inclusive subtotal without any amount.
- Name assignments without an expected attempt as a gap in the population report.
- List shared expenses at or below a subtotal with an unknown breakdown in that conflict.

## Improvement Proposals (T-02)
### Do Now
None
### Do Later
None
### Optional
- Pin with a test that a fully priced unexpected attempt withholds the price.

## Improvement Proposals (T-03)
### Do Now
None
### Do Later
None
### Optional
- Say in the attribution flag why it is complete when it has neither evidence nor a reason.
- Show the disputed quantities when claims for one response differ only in usage.
- Keep a reopened mark for a result that is accepted again.
- Name conflicting waits as a gap.
- Show a price basis known only from a null amount in an inclusive subtotal.
- List an unknown actual model also when the planned model is unknown.
- Decide whether an acceptance superseded by a rejection should refute a proof of no work.

## Improvement Proposals (T-04)
### Do Now
None
### Do Later
None
### Optional
- Name an unexpected phase that starts and never ends as a gap, and report an attempt planned without phases as unknown coverage.
- Name a capture whose delivered count is lower or higher than the supplied records can explain.
- Correct the summary of the inventory comparison, which does not name unexpected phases.
- Pin with a test that a result named only by a signal is unlisted.
- Say in the adapter text that identifiers are bounded but their meaning is not checked.
- Say in the adapter text that an exception raised by a signal handler during capture is contained.

## Improvement Proposals (T-05)
### Do Now
None
### Do Later
None
### Optional
- Refuse or name a correction whose frozen lists shrink against an earlier report: a missing attempt dropped in the same generation, or an undecided obligation dropped in a later one. Recommended before any live use.
- Name a withdrawal of another contract, a rejection of another object and an acceptance older than the work as a gap.
- Name a run whose failed outcome contradicts a completed attempt, a record after the run end and a run without a start record.
- Document exit 130 for an interruption by the caller.

## Improvement Proposals (T-06)
### Do Now
None
### Do Later
None
### Optional
- Name the affected run file, or the runs directory, when the loader refuses an incomplete read for a delivery.

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"68381e9d3e045b75cd2bdaf40aca5d80a82713859071894cb61c9ea41ee618ba","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-29","fresh worker dispatched without overrides in this session on 2026-12-29"],"kind":"session-default","model":null,"observation_date":"2026-12-29","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-29","row_sha256":"66fed17739f59cd557b86db5ac377349f010b313852bfdca3cc02ce3160a6fcc","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"54f2d2f39b0256eea344ef6601fc1a66688aa7431a9e58071f3113342362046e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-29","fresh worker dispatched without overrides in this session on 2026-12-29"],"kind":"session-default","model":null,"observation_date":"2026-12-29","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-29","row_sha256":"60dda08e8b294d261085257f1b87cd3074a279fb65cfa8e124162f1f4e30aa18","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"dc4942419cac48a170a4bdf63a4073255312c25c734b557003983b27161e36b1","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-29","fresh worker dispatched without overrides in this session on 2026-12-29"],"kind":"session-default","model":null,"observation_date":"2026-12-29","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-29","row_sha256":"0694cc90bc16ef070ee2b5019626bc776932083f1e0fdbc872a8015f4f838f2b","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"a748fa3f9957642220d72517ec0aea6764db496deda0216aa90c010555effff0","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-29","fresh worker dispatched without overrides in this session on 2026-12-29"],"kind":"session-default","model":null,"observation_date":"2026-12-29","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-29","row_sha256":"ec9148cbafa7765cf037f0d6a4b928b508bea8bc06d9667541d81276b6af977f","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"0c6aa557c1c2bdfbc04f1297d07778015e7a7b7cfd319d2632d071a3cb81217d","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-29","fresh worker dispatched without overrides in this session on 2026-12-29"],"kind":"session-default","model":null,"observation_date":"2026-12-29","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-29","row_sha256":"cebf90b0d0cea4e8e0642613b1df388db2359225d6e9f191c288a2de93c2a22e","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"28cbec5983234ecc19cb0275c02e28cebd1fc5b602b5042b10bf590d1aca17f9","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"d3866af9b0dfd20e07f4f0d9c9c4e52c7d90352d217b647e2b3cc465a418b129","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- task.arbiter.1 | claude | arbiter/context | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.implementer.2 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.3 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.implementer.2 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.validator.3 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id 09d9d84d82914a60ad9610e5ea175afa
grant: T-02.implementer.1 execution_id 32d0389edb534ae095235b3856144ec0
grant: T-03.implementer.1 execution_id 15e62c79c5784cf08dec00be5e281273
grant: T-04.implementer.1 execution_id 799883c11cb4470ca8dfe34906a20ba6
grant: T-05.implementer.1 execution_id b70a62dea37d47bb956a57be9e2541d9
grant: T-06.implementer.2 execution_id 596c4d65ea8e48a085e709706ce54261
