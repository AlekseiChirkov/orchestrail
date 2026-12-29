## Goal
Assemble a versioned report that states populations, coverage limits, valuation bases and waits without inferring missing evidence.

## Context
- Dependencies: T-02 (shared suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Integers and Fraction only for money, never float. Fixtures are synthetic, offline and independent of the clock. English files without planning identifiers.
- Reason: Population and coverage reporting is accepted separately from cost identity and quality decisions.
- Exclusive resources: none

Off-limits: No second log reader, live collection activation, provider call, archive repair, new shared store or change to pricing arithmetic. Existing usage records and reports keep their bytes and meaning. Installed copies and deployment stay untouched.

## Scope
- **In scope:** Population sets, evidence flags, cross-tabulation, valuation bases, resource quantities, wait union, report status and the public report builder.
- **Out of scope:** File publication, command line, store access and phase signals.
- **Target files:** scripts/retro_delivery.py, scripts/check-delivery-cost.py

## Steps
1. Build assigned, started, observed, priced by basis, quality resolved and accepted ID sets with counts from the frozen assignment list first. Add overlapping cancellation, interruption and reopening flags.
2. Expose inventory, usage, attribution, valuation by basis, independent decisions, exposure and follow-up as complete, incomplete or unknown with evidence or a reason. An observed gap outranks uncertainty.
3. Cross-tabulate by planned arm, phase, class and model, retaining unknown values, model deviations and unmatched IDs.
4. Keep billed amounts, dated estimates and resource quantities apart. Compute the wait union with the existing interval analysis for one clock.
5. Return status provisional or complete with named gaps, exclusion reasons, comparability and input digest. Exclude observation times and generated IDs from the normalized form.

## Acceptance Criteria
- An open parent, an unstable lint snapshot, an unmatched attempt or a missing price each names its own gap and yields status provisional. (covers: AC-07)
- Disabled collection or an authorized aggregate alone enables no collection and leaves role allocation unknown with a reason. (covers: AC-08)
- A subscription without a verified tariff and waits [1,5) and [3,7) on one clock give a wait union of exactly 6 and no payment amount. (covers: AC-09)
- A wholly missing control assignment appears by ID, a repeated inclusive subtotal adds nothing, tokens without a bill stay visible and no cash comparison appears. (covers: AC-20)
- Report totals and attempt sets equal the reconciled view for the same frozen inputs. (covers: interface:expense-view)
- Accepted counts and unresolved reasons equal the decision view for the same frozen inputs. (covers: interface:decision-view)
- Permuted frozen inputs produce identical normalized reports, and every nullable field carries a reason. (covers: interface:delivery-report)

## Test Plan
- **Level:** unit, contract
- **Scenarios:**
  - AC-07 → An open parent, an unstable lint snapshot, an unmatched attempt or a missing price each names its own gap and yields status provisional.
  - AC-08 → Disabled collection or an authorized aggregate alone enables no collection and leaves role allocation unknown with a reason.
  - AC-09 → A subscription without a verified tariff and waits [1,5) and [3,7) on one clock give a wait union of exactly 6 and no payment amount.
  - AC-20 → A wholly missing control assignment appears by ID, a repeated inclusive subtotal adds nothing, tokens without a bill stay visible and no cash comparison appears.
  - expense-view → Report totals and attempt sets equal the reconciled view for the same frozen inputs.
  - decision-view → Accepted counts and unresolved reasons equal the decision view for the same frozen inputs.
  - delivery-report → Permuted frozen inputs produce identical normalized reports, and every nullable field carries a reason.
- **Edge cases:** empty population, unknown clock, different clocks, verified nonstart, model deviation, zero waits
