## Goal
Reconcile every expense, acceptance decision and measured quantity to the complete list of assignments without losing stopped work or charging a cost twice.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Exact record shapes, formulas and worked examples are in the parent state under Solution Design → Decision.
- Reason: Money and acceptance have their own identity, authority and coverage rules and fail independently from protocol and statistics.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No access to the testing-method reserve and no change of `scripts/testing_pilot.py` or its policy. No change to the behavior or output of existing golden methods, delivery reports or coverage records. No float in a decision, no dropped or replaced draw, and no new check in the frozen validator inventory.

## Scope
- **In scope:** Expense identity, allocation shares, purpose, valuation basis, verified nonstart, technical and procedural acceptance, measures, gaps, simple arm prices and the reader for delivery envelopes and reports.
- **Out of scope:** Weighted prices, intervals, thresholds, the plan format, verdicts and files.
- **Target files:** scripts/economics_ledger.py, scripts/check-economics-ledger.py

## Steps
1. Validate `economics_ledger_input` version 1. Take the assignments as rows with assignment, result and arm IDs. Refuse expenses, decisions or measures that name an unlisted ID as gaps, never as silent omissions.
2. Deduplicate expenses by ID. Records that differ only in source digest or observation time are equal and count once. Different records under one ID leave the totals and stay visible as a conflict.
3. Allocate an expense only when its shares are positive and sum to one. Keep an expense without a known allocation in pilot spend, name it as unallocated and mark the ledger incomplete.
4. Split by purpose. Recurring amounts go to assignments, one-time amounts to investment. An unresolved purpose stays visible and makes the ledger incomplete.
5. Keep each basis and unit separate. An amount without a value stays unknown with its reason and withholds that basis only. Tokens, human time, infrastructure time and quota are measures and never become money.
6. Accept a result only with verified technical and procedural evidence at or before the cutoff. The highest sequence decides, equal sequences with different states are unresolved, and an accepted flag alone counts nothing.
7. Left-join every assignment. Its cost is known, a verified zero for a proven nonstart without observed spend, or unknown. Return totals, denominators and simple prices for each arm, or null with reasons.
8. Add `delivery_expenses`, which reads one envelope and its validated report through the existing reconciliation, derives each expense ID from kind, project scope and reference by the recorded rule, returns `delivery_expense_set` and reports every flag that is not complete. Refuse a report of another envelope.

## Acceptance Criteria
- One acceptance for each arm, control costs 8 plus a stopped 1 and candidate costs 6 plus a stopped 5 give the exact prices 9 and 11, whose difference in the suite is −2. (covers: AC-07)
- When the only accepted flag loses its verified evidence, all expenses remain, the denominator is 0 and the price is null with `no_accepted_results`. (covers: AC-08)
- Unverified subscription prices or labor rates give null amounts with a reason, while tokens, human time and infrastructure time stay as separate measures and no payment appears. (covers: AC-09)
- One verified completion and one stopped assignment without a closure give acceptance 1/2, and both costs are in the total. (covers: AC-15)
- A pilot cost of 6 and a recurring monitoring cost of 2, each present in two summaries, give investment 6 and recurring expense 2. (covers: AC-20)
- With a fixed subscription and fewer measured tokens the token difference is shown and `cash_savings` is null with `billing_evidence_absent`. (covers: AC-21)
- `delivery_expenses` gives the four recorded example IDs. The same response in two reports of two projects has one ID and counts once, a changed attempt or amount keeps the ID and gives a conflict, and a report of another envelope is refused. (covers: interface:arm-ledger)
- The ledger returns one row for every listed assignment with cost state, acceptance and measures, and totals that equal the sum of the disjoint expense IDs. (covers: interface:arm-ledger)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-economics-ledger.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-07 → One acceptance for each arm, control costs 8 plus a stopped 1 and candidate costs 6 plus a stopped 5 give the exact prices 9 and 11, whose difference in the suite is −2.
  - AC-08 → When the only accepted flag loses its verified evidence, all expenses remain, the denominator is 0 and the price is null with `no_accepted_results`.
  - AC-09 → Unverified subscription prices or labor rates give null amounts with a reason, while tokens, human time and infrastructure time stay as separate measures and no payment appears.
  - AC-15 → One verified completion and one stopped assignment without a closure give acceptance 1/2, and both costs are in the total.
  - AC-20 → A pilot cost of 6 and a recurring monitoring cost of 2, each present in two summaries, give investment 6 and recurring expense 2.
  - AC-21 → With a fixed subscription and fewer measured tokens the token difference is shown and `cash_savings` is null with `billing_evidence_absent`.
  - arm-ledger → `delivery_expenses` gives the four recorded example IDs. The same response in two reports of two projects has one ID and counts once, a changed attempt or amount keeps the ID and gives a conflict, and a report of another envelope is refused.
  - arm-ledger → The ledger returns one row for every listed assignment with cost state, acceptance and measures, and totals that equal the sum of the disjoint expense IDs.
- **Edge cases:** empty list, unknown amount, shares above one, conflicting expense, repeated report, late decision, nonstart contradicted by spend, never-started and unobserved assignment, two bases, delivery report with a gap

### Deferred to the final check of the specification
Full contract validator, `tests/golden-runs.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py`, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
