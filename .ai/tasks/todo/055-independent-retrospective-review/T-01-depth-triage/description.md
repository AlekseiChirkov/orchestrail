## Goal
Give every observation exactly one review depth from one ordered table and route repeated notices without losing a critical signal or a required review.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: Depth is a rule over plain facts. It has its own inputs and can be proven over every combination without storage or authority.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Records `review_cohort`, `review_input` and `review_notice`, position of a value, depth table, action, trial eligibility, gaps and routing of notices.
- **Out of scope:** Critic, hypotheses, budgets, storage, readers of other records and commands.
- **Target files:** scripts/retro_triage.py, scripts/check-retro-triage.py

## Steps
1. Create `scripts/check-retro-triage.py` with builders for the three records and an independent oracle that takes the highest applicable depth.
2. Validate `review_cohort`. Refuse a range that does not contain the reference or that leaves the noise bounds around it.
3. Validate `review_input`. Refuse an unknown version, an empty or repeated ID and a subject other than `closure` or `signal`.
4. Place each value as `in_range`, `within_noise`, `beyond` or `unknown`. Both ends of the range and the noise distance are inclusive.
5. Derive the facts. A lost mandatory safeguard makes the event and each saving that depends on it critical. An unknown one is an evidence gap. Independent signals are counted by distinct task input, so several opinions on one input count once.
6. Implement the depth table as ordered rows and return depth, row reason, action, gaps, `trial`, `positive_allowed` and `provisional`.
7. Return one event result. Observations of depth 1 are counted and never become findings.
8. Implement `route_notices(notices, jobs)`. Classify critical notices first, keep every required duty, and join only identical provisional work of the same key and evidence digest.
9. Report different evidence under one key as `reconciliation_required` and still escalate a critical notice.

## Acceptance Criteria
- With complete evidence, reference 10, range [9,11] and noise 2, the value 11 gives depth 1, status `no_signal`, action `verify_with_critic` and an empty finding list. (covers: AC-01)
- The values 12 and 13 with a plausible mechanism give depth 2 and 3, and 7 gives 3 as the other tail. A missing baseline gives depth 2 with `baseline_missing`, and a possible cache effect inside the noise gives depth 2 with `competing_explanation`. (covers: AC-02)
- A verified lost guarantee with incomplete metrics gives depth 5 with action `escalate`. (covers: AC-05)
- A missing baseline together with a lost guarantee gives depth 5, `trial` none and both reasons. (covers: AC-11)
- A subject of kind report, summary or draft is refused with `recursive_subject`. (covers: AC-12)
- Without a verified closure a critical signal gives depth 5 and `positive_allowed` false, and a repeated noncritical signal stays at depth 2 with `trial` none. (covers: AC-15)
- 100 identical notices, one critical notice and two different required reviews give one provisional job, the escalation as first route and both reviews. All evidence references remain listed. (covers: AC-17)
- Every combination of the seven facts gives exactly one row, the same depth as the oracle and a reason. The result has the frozen shape. (covers: interface:depth-decision)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-retro-triage.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → With complete evidence, reference 10, range [9,11] and noise 2, the value 11 gives depth 1, status `no_signal`, action `verify_with_critic` and an empty finding list.
  - AC-02 → The values 12 and 13 with a plausible mechanism give depth 2 and 3, and 7 gives 3 as the other tail. A missing baseline gives depth 2 with `baseline_missing`, and a possible cache effect inside the noise gives depth 2 with `competing_explanation`.
  - AC-05 → A verified lost guarantee with incomplete metrics gives depth 5 with action `escalate`.
  - AC-11 → A missing baseline together with a lost guarantee gives depth 5, `trial` none and both reasons.
  - AC-12 → A subject of kind report, summary or draft is refused with `recursive_subject`.
  - AC-15 → Without a verified closure a critical signal gives depth 5 and `positive_allowed` false, and a repeated noncritical signal stays at depth 2 with `trial` none.
  - AC-17 → 100 identical notices, one critical notice and two different required reviews give one provisional job, the escalation as first route and both reviews. All evidence references remain listed.
  - depth-decision → Every combination of the seven facts gives exactly one row, the same depth as the oracle and a reason. The result has the frozen shape.
- **Edge cases:** empty observations, all facts unknown, zero noise, range equal to one point, decimal values with different scale, lower and higher preferred direction, duplicate duty ID, notice without a root, changed evidence with a critical notice, a list, number, null, boolean or nested object in place of each container, key and ID, a boolean as a count, a repeated key, a lone surrogate, a change of the input after the call, rows in reversed order

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py`, `scripts/check-gen-docs.py`, `scripts/check-deploy-skills.py`, `scripts/check-install.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-delivery-cost.py`, the suites of the observer and of the economic protocol, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
