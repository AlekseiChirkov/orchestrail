## Goal
Turn finished facts into safeguard comparisons, a continuation decision and one ordered verdict that never recommends adoption on missing or adverse evidence.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Exact record shapes, formulas and worked examples are in the parent state under Solution Design → Decision.
- Reason: The ordered policy is judged by a decision table over plain facts and changes for other reasons than the arithmetic.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No access to the testing-method reserve and no change of `scripts/testing_pilot.py` or its policy. No change to the behavior or output of existing golden methods, delivery reports or coverage records. No float in a decision, no dropped or replaced draw, and no new check in the frozen validator inventory.

## Scope
- **In scope:** Rates of quality, rework, regressions, detection, autonomy and delay, stop reasons, verdict order, replication scope, export state and feedback metrics.
- **Out of scope:** Computing costs, intervals, H or precision. Granting permission, exporting data, publishing or changing a release.
- **Target files:** scripts/economics_decision.py, scripts/check-economics-decision.py

## Steps
1. Validate the outcome rows and compute for each arm first and full acceptance, completion without unscheduled help, required approvals, rework and confirmed regressions for each assignment, detection for each seeded defect and mean elapsed time for each started assignment.
2. Weight rates by the frozen cell weights as for prices and keep the rates of each cell. A required rate without a denominator is undefined and has a reason.
3. Compare the candidate with the ordinary arm. Any deterioration, reduced autonomy, delay above the frozen limit or a missing limit is a reason against adoption. List losing cells.
4. Implement `check_continuation` for a stale rule, unauthorized transfer, missed approval, critical failure and spent budget. It stops further attempts, keeps the given expenses and needs no grant.
5. Implement `decide` over closed facts. Derive the code of each gate from the recorded gate table. Apply failure, inconclusive, local_only and eligible_for_owner_review in this order and return all reasons of the closed list once, not only the first one. Return `failed_arms` with the arm of every hard loss, critical failure and zero acceptance. Limit every stage before confirmatory to inconclusive and return its component support.
6. Implement `judge_replication(rows, subject)` by the recorded state table and return `portability` with one state and all rows. Require an authorized and independent project, the exact candidate digest, no tuning and direct support for each claimed cell. One success allows owner review, two managed ones support central adoption, and a failure disables export on every channel.
7. Count a failed control or shadow arm of a replication as no statement about the candidate.
8. Implement `check_channel` over the qualification statement and the answer of the verifier. It alone gives `channel_qualified`, and it returns the digest of the complete signed statement. Derive `export_allowed` from outcome, channel and portability state.
9. Report feedback value: audit miss rate, duplicate rate, share of tested hypotheses and costs by level, each with its denominator or a reason.

## Acceptance Criteria
- Equal bounds, worse first or full acceptance, a new regression, more rework, a missed defect, delay above the limit, a missing limit and reduced autonomy each alone prevent `eligible_for_owner_review` and `local_only`. (covers: AC-11)
- A stale rule, unauthorized transfer, missed approval, critical failure or spent budget each gives `continue` false with its reason and the same expense references. (covers: AC-12)
- A first-project advantage with a failed replication stays `local_only` with export disabled even when the channel is qualified. Anonymous counts never count as a replication. A success after the failure changes neither. (covers: AC-13)
- A trial that is not started, running, stopped or without its report gives `incomplete`, an empty list gives `missing`, and both leave `channel_qualified`, the outcome and the replication count unchanged. An adverse reason without complete evidence is `incomplete`, with complete evidence it is `failed`. (covers: AC-13)
- A channel statement qualifies only with two different roots and operators, equal digests, a third signer, a positive verification and an expiry after the cutoff. Each missing condition and each null reason gives `channel_qualified` false with its code and export disabled. (covers: AC-13)
- `qualification_digest` equals `content_id` of the complete signed statement. A change of only the signer, signature, channel protocol, one run or `valid_until` changes it, and without a statement it is null with the reason of the channel. (covers: interface:pilot-verdict)
- A successful and a failed replication of another candidate digest, such as the tree from which the bundle was built, are both `excluded` with `candidate_differs` and change neither the outcome nor the export of this candidate. (covers: AC-13, AC-19)
- Equal supported facts give `local_only` in the stage confirmatory with one or with several factors, and `inconclusive` with only `stage_not_confirmatory` and component `supported` in the stage single_factor. One more reason makes the component `doubtful`. (covers: AC-06)
- A critical failure, a hard loss or zero acceptances only in the control, only in the shadow or only in the candidate arm gives `failure` with exactly this arm in `failed_arms`. As a replication the first two are `incomplete` and the third is `failed`. (covers: AC-13, AC-23)
- Every `local_only` result over the complete decision table has exactly one reason, and it is `replication_missing`, `replication_incomplete` or `replication_failed`. (covers: interface:pilot-verdict)
- Reduced autonomy appears once as `autonomy_reduced` in the reasons and in the safeguard gate, and an unknown rate appears only as `safeguard_unknown`. (covers: AC-11)
- Audit miss rate, duplicate rate, tested hypothesis share and level costs appear with numerator and denominator, and an empty denominator gives null with a reason. (covers: AC-14)
- A missing control ID gives `inconclusive`. Zero acceptance in the shadow arm with complete evidence gives `failure`. (covers: AC-23)
- The verdict has the recorded shape, uses only closed reasons and equals the full decision table for any order of facts. (covers: interface:pilot-verdict)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-economics-decision.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-11 → Equal bounds, worse first or full acceptance, a new regression, more rework, a missed defect, delay above the limit, a missing limit and reduced autonomy each alone prevent `eligible_for_owner_review` and `local_only`.
  - AC-12 → A stale rule, unauthorized transfer, missed approval, critical failure or spent budget each gives `continue` false with its reason and the same expense references.
  - AC-13 → A first-project advantage with a failed replication stays `local_only` with export disabled even when the channel is qualified. Anonymous counts never count as a replication. A success after the failure changes neither.
  - AC-13 → A trial that is not started, running, stopped or without its report gives `incomplete`, an empty list gives `missing`, and both leave `channel_qualified`, the outcome and the replication count unchanged. An adverse reason without complete evidence is `incomplete`, with complete evidence it is `failed`.
  - AC-13 → A channel statement qualifies only with two different roots and operators, equal digests, a third signer, a positive verification and an expiry after the cutoff. Each missing condition and each null reason gives `channel_qualified` false with its code and export disabled.
  - pilot-verdict → `qualification_digest` equals `content_id` of the complete signed statement. A change of only the signer, signature, channel protocol, one run or `valid_until` changes it, and without a statement it is null with the reason of the channel.
  - AC-13, AC-19 → A successful and a failed replication of another candidate digest, such as the tree from which the bundle was built, are both `excluded` with `candidate_differs` and change neither the outcome nor the export of this candidate.
  - AC-06 → Equal supported facts give `local_only` in the stage confirmatory with one or with several factors, and `inconclusive` with only `stage_not_confirmatory` and component `supported` in the stage single_factor. One more reason makes the component `doubtful`.
  - AC-13, AC-23 → A critical failure, a hard loss or zero acceptances only in the control, only in the shadow or only in the candidate arm gives `failure` with exactly this arm in `failed_arms`. As a replication the first two are `incomplete` and the third is `failed`.
  - pilot-verdict → Every `local_only` result over the complete decision table has exactly one reason, and it is `replication_missing`, `replication_incomplete` or `replication_failed`.
  - AC-11 → Reduced autonomy appears once as `autonomy_reduced` in the reasons and in the safeguard gate, and an unknown rate appears only as `safeguard_unknown`.
  - AC-14 → Audit miss rate, duplicate rate, tested hypothesis share and level costs appear with numerator and denominator, and an empty denominator gives null with a reason.
  - AC-23 → A missing control ID gives `inconclusive`. Zero acceptance in the shadow arm with complete evidence gives `failure`.
  - pilot-verdict → The verdict has the recorded shape, uses only closed reasons and equals the full decision table for any order of facts.
- **Edge cases:** empty facts, unknown fact, several reasons of different rank, hard loss with incomplete evidence, assignment never started, no seeded defect, equal rates, replication on the same project, failed and successful replication together, replication of another candidate digest, channel that expires exactly at the cutoff

### Deferred to the final check of the specification
Full contract validator, `tests/golden-runs.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py`, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
