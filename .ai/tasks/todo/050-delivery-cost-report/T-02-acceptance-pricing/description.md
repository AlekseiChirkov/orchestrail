## Goal
Derive the accepted results from independently verified decisions and price them without hiding failed work.

## Context
- Dependencies: T-01 (shared suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Integers and Fraction only for money, never float. Fixtures are synthetic, offline and independent of the clock. English files without planning identifiers.
- Reason: Quality evidence has separate authority and revision rules from expense identity.
- Exclusive resources: none

Off-limits: No second log reader, live collection activation, provider call, archive repair, new shared store or change to pricing arithmetic. Existing usage records and reports keep their bytes and meaning. Installed copies and deployment stay untouched.

## Scope
- **In scope:** Quality revision validation, latest verified decision per obligation, reopening across generations, disputes and price per basis.
- **Out of scope:** Expense identity rules, evidence flags per population, publication and store access.
- **Target files:** scripts/retro_delivery.py, scripts/check-delivery-cost.py

## Steps
1. Validate quality revisions binding result, delivery revision, contract, obligation, reviewer, decision, authority and evidence digest. Accept the verifier as an injected function.
2. Select the highest verified decision sequence per obligation observed by the cutoff on the same delivered object and contract. Block acceptance on conflicting equal sequences.
3. Accept a result only when every required technical and procedural obligation has an independent accepting decision. An accepted flag proves nothing.
4. Keep one result ID across closure generations. Apply a verified reopening or revocation so that replay of an older acceptance cannot restore it.
5. Compute price per basis from all disjoint costs in scope divided by distinct accepted results. Return null with a reason for a zero denominator, an incomplete numerator, a dispute or an unresolved decision.

## Acceptance Criteria
- Cost 9 with an accepted flag but no independent decision, or without a mandatory approval, keeps cost 9, counts zero accepted results and returns a null price with a reason. (covers: AC-05)
- A verified acceptance followed by a verified revocation removes the result from the later view while the costs and the earlier view stay unchanged. (covers: AC-06)
- Two generations of one result, the later one revoking acceptance, count zero current acceptances under a single result ID. (covers: AC-13)
- One accepted assignment costing 6 and a stopped assignment costing 5 in one complete scope give one accepted result and a price of exactly 11. (covers: AC-15)
- A late defect or reopening removes current acceptance of the result and leaves each retained expense counted once. (covers: AC-18)
- Costs 10 and 20 with the first result accepted keep known spend 30. An absent, rejected or accepted second decision gives null, 30 and 15 respectively. (covers: AC-19)
- Two accepted results costing 30, after a verified reopening of the second and replay of its older acceptance, keep 30, count one acceptance and withhold the price until resolution. (covers: AC-21)
- Pricing consumes the reconciled totals without recounting raw responses. (covers: interface:expense-view)
- The decision view exposes accepted, rejected, reopened and unresolved result IDs with the deciding revision per obligation. (covers: interface:decision-view)

## Test Plan
- **Level:** unit, contract
- **Scenarios:**
  - AC-05 → Cost 9 with an accepted flag but no independent decision, or without a mandatory approval, keeps cost 9, counts zero accepted results and returns a null price with a reason.
  - AC-06 → A verified acceptance followed by a verified revocation removes the result from the later view while the costs and the earlier view stay unchanged.
  - AC-13 → Two generations of one result, the later one revoking acceptance, count zero current acceptances under a single result ID.
  - AC-15 → One accepted assignment costing 6 and a stopped assignment costing 5 in one complete scope give one accepted result and a price of exactly 11.
  - AC-18 → A late defect or reopening removes current acceptance of the result and leaves each retained expense counted once.
  - AC-19 → Costs 10 and 20 with the first result accepted keep known spend 30. An absent, rejected or accepted second decision gives null, 30 and 15 respectively.
  - AC-21 → Two accepted results costing 30, after a verified reopening of the second and replay of its older acceptance, keep 30, count one acceptance and withhold the price until resolution.
  - expense-view → Pricing consumes the reconciled totals without recounting raw responses.
  - decision-view → The decision view exposes accepted, rejected, reopened and unresolved result IDs with the deciding revision per obligation.
- **Edge cases:** empty, duplicate, equal sequence conflict, wrong contract or object, future observation, self review, zero denominator
