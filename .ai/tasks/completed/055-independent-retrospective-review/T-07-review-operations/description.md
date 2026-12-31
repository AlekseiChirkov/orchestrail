## Goal
Join depth, assessment, trials, audit and summary into guarded operations whose order is proven by the journal.

## Context
- Dependencies: T-01 (review depth and triage of notices), T-02 (sealed assessment, rival predictions and conclusion), T-03 (trial identity, budget and import), T-04 (repeatable audit of low-priority judgments), T-05 (summary of a complete scope), T-06 (ordered immutable journal)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: The proofs of order, replay and authority exist only when all parts work on one journal.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Policy, readers for the four foreign records, order guards, operations, conflict records, scan, status and end-to-end fixtures.
- **Out of scope:** Command line, workflow text, documentation, registration, dispatch of workers, writes to the event registry and changes of foreign modules.
- **Target files:** scripts/retro_review.py, scripts/check-retro-review.py

## Steps
1. Create `scripts/check-retro-review.py` with one synthetic project: event registry, delivery envelope with its report, coverage record, small economic request, policy and journal. Reuse the request builders of `scripts/check-economics-report.py` with a plan of two blocks, so that the suite stays fast. Give delivery sets for all assignments or for none.
2. Validate `review_policy`. Without a policy, with `enabled: false` or without confirmed retention no operation writes a file.
3. Add the readers of the table Foreign records. Import the foreign modules only inside the readers. Every refused snapshot, unavailable module, `ValueError`, `OSError` or `Blocked` is inconclusive. Copy named fields only, so that no lease token leaves a reader.
4. Fold the verified journal into the current state: cohorts, inputs, seals, disclosures, hypotheses, trials, decisions, summaries, audit plans and draws.
5. Implement `scan`. It lists each verified closure version without a decision and each provisional notice, and never lists a report, summary, draft or reviewed version.
6. Implement `intake` and `triage` in one record after the cohort. Return a critical result before the journal is written, so that a storage failure cannot hold it back.
7. Implement `seal`, `disclose`, `propose` and `rebut` with the order guards. `disclose` is the only operation that returns the author draft.
8. Implement `reserve_trial`, `start_trial`, `release_trial`, `settle_trial` with the outcomes settled and unresolved, `reconcile_trial`, `import_trials` and `export_trials`. Check the policy again immediately before each record, and the grant before a reservation and a start. Record each new budget revision before its first use and keep every copy of a conflict.
9. Implement `recompute` with the table of verdicts and a verifier from the caller, which refuses every record when none is given. Then implement `conclude`, the shape of `review_decision` for the later consumers and `summarize` for a scope.
10. Implement `freeze_audit`, `draw_audit`, `record_audit` and `audit_report`.
11. Record conflicting bytes as a `conflict` record with their digest only. The affected key stays closed until an owner record reconciles it.
12. Return an equal retry only while input digests and policy revision are unchanged. Otherwise return `inconclusive`.
13. Test each order guard by trying the later step first, and test an interruption between any two records.
14. Compare the enabled and the disabled fixture through the economic view with the review cost charged to the enabled arm, and compare the digests of all inputs before and after.

## Acceptance Criteria
- An ordinary closure gives depth 1, needs a sealed critic check of cost and quality, ends as `no_signal` and stores no draft. (covers: AC-01)
- Missing history and the values 11, 12 and 13 give the depths 2, 1, 2 and 3 from the stored cohort. A cohort recorded after its input is refused. (covers: AC-02)
- A depth 3 finding of either tail reaches a trial only through seal, hypothesis, grant and reservation, and the stored plan differs in one factor on isolated copies. (covers: AC-03)
- A general claim stays below `supported_candidate` until an untouched task and a separately authorized second project are recorded. (covers: AC-04)
- A lost guarantee is returned for escalation at once, also when the journal cannot be written, and no trial can be reserved for it without proof of a safe case. (covers: AC-05)
- For a cheaper result without a mandatory review the critic gets no draft before the seal, and the decision is `refuted` although all costs are lower. (covers: AC-06)
- The result of the experimenter, the objection of the critic and the recomputation of the coordinator are three separate records, and the economic view reproduces the comparison. (covers: AC-07)
- After a changed hypothesis, a spent limit or a vanished signal the journal shows unchanged spent amounts and no further reservation. (covers: AC-08)
- The scope summary appears only after the last task, counts replays and a shared response once, and a later defect adds a linked revision without a review. (covers: AC-09)
- The audit report over stored decisions gives missed signals over audited cases and cost by depth with explicit unknowns. (covers: AC-10)
- A missing baseline with a lost guarantee is stored at depth 5 and every reservation for it is refused. (covers: AC-11)
- After a decision, a summary and a draft, two further scans list nothing new, and event count, dispatch count and journal stay unchanged. (covers: AC-12)
- A trial with a timeout blocks its own restart when the same event is leased again, also under a new evidence revision, until it is settled with evidence. Its ID is never admitted a second time. (covers: AC-13)
- After an interrupted start the journal holds a reserved or a started trial. The first can be released with proof, the second can only be marked unresolved or settled. A trial settled without a complete result ends as `missing_data`, and an expired grant prevents none of these steps. (covers: AC-13, interface:trial-register)
- The seal has a lower journal number than the disclosure and the hypothesis of the warm and cold test, and a rebuttal leaves its digest unchanged. (covers: AC-14)
- Interrupted work with a cost of four keeps the four, has zero acceptances and stays provisional. A critical cancelled case is recorded at depth 5 without an accepted practice. (covers: AC-15)
- A manual register imported twice contributes once, and a different copy blocks every new reservation. All copies stay in the journal after the confirmation and after a restart, a refuted copy adds no change, and a new differing copy blocks again. (covers: AC-16)
- After an overrun no reservation or start is written until a higher budget revision accepts the exact debt with evidence. The revision is recorded before the next trial record, equal revisions with other content give `budget_revision_conflict`, and later savings or time change nothing. (covers: AC-08, interface:trial-register)
- A result with a shared expense is settled only after its paying trial. Decision, summary and export count the expense once, and the exported reference names the payer. (covers: AC-07, AC-09, interface:trial-register)
- 100 equal notices fund one job, a critical notice is routed first and two required reviews remain, also after a restart between the notices. (covers: AC-17)
- The audit plan precedes every judgment of its interval, the draw precedes every reassessment, and a replay gives the same cases, one miss in two and no second charge. (covers: AC-18)
- A closure version that is superseded is not listed. One that waits for reconciliation is `unknown`, a managed one without a known parent is provisional, and neither reaches a positive conclusion. (covers: AC-12, interface:review-operations)
- In one coverage record a failed and a missing proof give a lost safeguard, while an inconclusive and a stale one give an unknown safeguard. A record of the check before the work gives only unknown ones. (covers: AC-06, interface:review-operations)
- The same settled trial is `confirmed` with a verifier that accepts exactly the known records. It is `undecided` with none, with one that returns 1 instead of `True` and after work that began before the frozen plan, and the conclusion is then `missing_data`. (covers: AC-07, interface:review-operations)
- The verdict always comes from a report that is built from the request. A reported file from which the flag `proof_shared` was removed changes nothing except `recomputation_conflict`. (covers: AC-07, interface:review-operations)
- A stated hard loss of the candidate without a verifier is returned as an escalation with `candidate_loss_stated`, and the conclusion stays `missing_data`. (covers: AC-05, interface:review-operations)
- No record, result, message or error contains the lease token of the registry fixture. (covers: interface:review-operations)
- The stored depth, reason, gaps and action equal the direct result of the triage part. (covers: interface:depth-decision)
- The stored packet, seal and conclusion equal the direct results of the assessment part. (covers: interface:sealed-assessment)
- The trial register folded from the journal equals the direct result of the trial part. (covers: interface:trial-register)
- The stored draw replays to the direct result of the audit part. (covers: interface:audit-sample)
- The stored summary equals the direct result of the summary part. (covers: interface:scope-summary)
- Every operation keeps one journal chain, and an interruption between two records can be continued by the same call. (covers: interface:review-journal)
- Each operation returns the frozen result shape and refuses the wrong order with its documented reason without a write. (covers: interface:review-operations)

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-retro-review.py` (target below 20 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → An ordinary closure gives depth 1, needs a sealed critic check of cost and quality, ends as `no_signal` and stores no draft.
  - AC-02 → Missing history and the values 11, 12 and 13 give the depths 2, 1, 2 and 3 from the stored cohort. A cohort recorded after its input is refused.
  - AC-03 → A depth 3 finding of either tail reaches a trial only through seal, hypothesis, grant and reservation, and the stored plan differs in one factor on isolated copies.
  - AC-04 → A general claim stays below `supported_candidate` until an untouched task and a separately authorized second project are recorded.
  - AC-05 → A lost guarantee is returned for escalation at once, also when the journal cannot be written, and no trial can be reserved for it without proof of a safe case.
  - AC-06 → For a cheaper result without a mandatory review the critic gets no draft before the seal, and the decision is `refuted` although all costs are lower.
  - AC-07 → The result of the experimenter, the objection of the critic and the recomputation of the coordinator are three separate records, and the economic view reproduces the comparison.
  - AC-08 → After a changed hypothesis, a spent limit or a vanished signal the journal shows unchanged spent amounts and no further reservation.
  - AC-09 → The scope summary appears only after the last task, counts replays and a shared response once, and a later defect adds a linked revision without a review.
  - AC-10 → The audit report over stored decisions gives missed signals over audited cases and cost by depth with explicit unknowns.
  - AC-11 → A missing baseline with a lost guarantee is stored at depth 5 and every reservation for it is refused.
  - AC-12 → After a decision, a summary and a draft, two further scans list nothing new, and event count, dispatch count and journal stay unchanged.
  - AC-13 → A trial with a timeout blocks its own restart when the same event is leased again, also under a new evidence revision, until it is settled with evidence. Its ID is never admitted a second time.
  - AC-13, trial-register → After an interrupted start the journal holds a reserved or a started trial. The first can be released with proof, the second can only be marked unresolved or settled. A trial settled without a complete result ends as `missing_data`, and an expired grant prevents none of these steps.
  - AC-14 → The seal has a lower journal number than the disclosure and the hypothesis of the warm and cold test, and a rebuttal leaves its digest unchanged.
  - AC-15 → Interrupted work with a cost of four keeps the four, has zero acceptances and stays provisional. A critical cancelled case is recorded at depth 5 without an accepted practice.
  - AC-16 → A manual register imported twice contributes once, and a different copy blocks every new reservation. All copies stay in the journal after the confirmation and after a restart, a refuted copy adds no change, and a new differing copy blocks again.
  - AC-08, trial-register → After an overrun no reservation or start is written until a higher budget revision accepts the exact debt with evidence. The revision is recorded before the next trial record, equal revisions with other content give `budget_revision_conflict`, and later savings or time change nothing.
  - AC-07, AC-09, trial-register → A result with a shared expense is settled only after its paying trial. Decision, summary and export count the expense once, and the exported reference names the payer.
  - AC-17 → 100 equal notices fund one job, a critical notice is routed first and two required reviews remain, also after a restart between the notices.
  - AC-18 → The audit plan precedes every judgment of its interval, the draw precedes every reassessment, and a replay gives the same cases, one miss in two and no second charge.
  - AC-12, review-operations → A closure version that is superseded is not listed. One that waits for reconciliation is `unknown`, a managed one without a known parent is provisional, and neither reaches a positive conclusion.
  - AC-06, review-operations → In one coverage record a failed and a missing proof give a lost safeguard, while an inconclusive and a stale one give an unknown safeguard. A record of the check before the work gives only unknown ones.
  - AC-07, review-operations → The same settled trial is `confirmed` with a verifier that accepts exactly the known records. It is `undecided` with none, with one that returns 1 instead of `True` and after work that began before the frozen plan, and the conclusion is then `missing_data`.
  - AC-07, review-operations → The verdict always comes from a report that is built from the request. A reported file from which the flag `proof_shared` was removed changes nothing except `recomputation_conflict`.
  - AC-05, review-operations → A stated hard loss of the candidate without a verifier is returned as an escalation with `candidate_loss_stated`, and the conclusion stays `missing_data`.
  - review-operations → No record, result, message or error contains the lease token of the registry fixture.
  - depth-decision → The stored depth, reason, gaps and action equal the direct result of the triage part.
  - sealed-assessment → The stored packet, seal and conclusion equal the direct results of the assessment part.
  - trial-register → The trial register folded from the journal equals the direct result of the trial part.
  - audit-sample → The stored draw replays to the direct result of the audit part.
  - scope-summary → The stored summary equals the direct result of the summary part.
  - review-journal → Every operation keeps one journal chain, and an interruption between two records can be continued by the same call.
  - review-operations → Each operation returns the frozen result shape and refuses the wrong order with its documented reason without a write.
- **Edge cases:** absent policy, policy changed during a call, unknown foreign version, missing foreign module, open parent run, critic unavailable, late seal, second first judgment, draft bytes changed, clock earlier than the journal, empty registry, log store path as journal, trial count 0 after a takeover, refuted copy imported again, lower budget revision, interruption between the budget record and the reservation, import interrupted after the first copy, start repeated after a lost answer, refused snapshot of each kind, uncertain registry clock, task ID that is no identifier, report of another envelope, incomplete expense set, verifier that raises, plan with an empty cell, delivery set for only some assignments, a list, number, null, boolean or nested object in place of each container, key and ID, a boolean as a count, a repeated key, a lone surrogate, a change of the input after the call, rows in reversed order

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py`, `scripts/check-gen-docs.py`, `scripts/check-deploy-skills.py`, `scripts/check-install.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-delivery-cost.py`, the suites of the observer and of the economic protocol, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
