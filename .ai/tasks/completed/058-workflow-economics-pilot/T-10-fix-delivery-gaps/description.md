## Goal
Carry every gap of a delivery report into the savings report, so that costs of an incomplete delivery never support a saving.

## Context
- Dependencies: T-09 (plan frozen after its results)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The rules of the recorded design stay as they are except for the change named here.
- Reason: `delivery_expenses` returns `complete` false with flags for a provisional delivery. The request has no field for them and the view never calls the function, so the same expenses give `local_only` without a flag. The boundary table assigns the reconciliation of all flags to the ledger and the view.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No change to `scripts/testing_pilot.py`, `scripts/golden-eval.py`, `scripts/retro_delivery.py`, `scripts/retro_delivery_report.py`, `scripts/obligation_coverage.py` or to existing golden methods. No weaker existing test: a correction of a test needs a stated reason. No new check in the frozen validator inventory.

## Scope
- **In scope:** The request of the view, the join of delivery sets, flags and gates, one proof for two results, the comparison of realized charges with the ledger, the guide.
- **Out of scope:** New rules inside `delivery_expenses`, changes to delivery reports.
- **Target files:** scripts/economics_view.py, scripts/economics_ledger.py, scripts/economics_decision.py, scripts/workflow-economics.py, scripts/check-economics-report.py, scripts/check-economics-ledger.py, scripts/check-economics-decision.py, docs/WORKFLOW-ECONOMICS.md

## Steps
1. Propose the interface first: which field of the request takes the results of `delivery_expenses`, how the view derives the expenses from them, and how an expense that comes from a delivery but is given alone is recognised. An expense must not be able to lose its flags by the way it is given; where the records cannot show it, the guide names it.
2. Add failing tests for each kind of flag and for `complete` false without a flag that decides. Report the flags per arm and sampling stratum, and withhold support for every flag.
3. Ask the verifier about the delivery sets with the other statements.
4. Refuse or flag a coverage record or technical proof whose digest proves two assignments.
5. Compare the charges of `realized` with ledger expenses of the same ID and refuse a contradiction, or name the limit if the records do not allow it.

## Acceptance Criteria
- Each gap of a delivery report appears per arm and stratum in the savings report and withholds support. (covers: AC-08)
- Complete deliveries give the same report values as before. (covers: AC-07)
- One coverage record or technical proof for two results never supports a saving. (covers: AC-23)
- A finished report that hides a gap is refused by its check. (covers: interface:savings-view)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-economics-report.py`
- **Scenarios:**
  - AC-08 → Each gap of a delivery report appears per arm and stratum in the savings report and withholds support.
  - AC-07 → Complete deliveries give the same report values as before.
  - AC-23 → One coverage record or technical proof for two results never supports a saving.
  - interface:savings-view → A finished report that hides a gap is refused by its check.
- **Edge cases:** a provisional delivery in only one arm, flags of an assignment outside the register, the same delivery given twice, a delivery of a repeated block, a series without any delivery set
