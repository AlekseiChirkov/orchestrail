## Goal
Reconcile the frozen delivery inventory with observed responses so every distinct expense is counted once and every gap or conflict stays visible.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Integers and Fraction only for money, never float. Fixtures are synthetic, offline and independent of the clock. English files without planning identifiers.
- Reason: Identity and expense accounting has its own inputs, conflicts and totals before any quality decision exists.
- Exclusive resources: none

Off-limits: No second log reader, live collection activation, provider call, archive repair, new shared store or change to pricing arithmetic. Existing usage records and reports keep their bytes and meaning. Installed copies and deployment stay untouched.

## Scope
- **In scope:** The delivery/v1 envelope and its validation, response identity, duplicate and subtotal handling, shared expenses, quarantine, expected against observed attempts.
- **Out of scope:** Acceptance decisions, price per result, publication, store access and phase signals.
- **Target files:** scripts/retro_delivery.py, scripts/check-delivery-cost.py, scripts/test-set.json

## Steps
1. Add scripts/retro_delivery.py with strict delivery/v1 validation. Check the project, task and generation key, revisions, UTC times, nonnegative counts, decimal cost strings with unit and basis, and null values carrying a reason.
2. Validate expected and observed attempts as separate lists with unique attempt IDs and an acyclic parent tree.
3. Key responses by provider, provider scope and response ID. Collapse identical copies and quarantine different claims for one identity with both claims retained.
4. Exclude an inclusive subtotal when its verified coverage equals itemized responses. Report an unknown breakdown or partial overlap as a conflict. Accept a lone aggregate only with verified disjoint scope.
5. Count each shared expense once by its ID and coverage set, requiring its shares to add up to exactly one.
6. Return known totals per price basis with missing, unexpected and conflicting IDs. Disable comparison on any gap.
7. Register the new standalone suite in scripts/test-set.json.

## Acceptance Criteria
- Child amounts 2 and 3, a duplicate of the first, a parent subtotal of 5 and a failed retry of 4 with its own response give a known total of exactly 9. A separate coordinator response of 1 gives 10. (covers: AC-03)
- Two amounts for one response identity, or a parent subtotal without a known breakdown, leave both claims in the conflict list, exclude them from the undisputed total and set comparable to false. (covers: AC-04)
- For expected attempts A and B with only A observed and priced, B is listed as missing, the cost of A stays in the known total and comparable is false. (covers: AC-12)
- A stop followed by a resume, with only the latest attempt observed, lists every earlier expected attempt as missing by ID. (covers: AC-10)
- Cancelled, failed, quota-stopped, owner-interrupted and rejected attempts each contribute their retained expense exactly once. (covers: AC-18)
- The reconciled view exposes totals per basis, attempt sets, conflicts and disjoint expense references with deterministic ordering for permuted input. (covers: interface:expense-view)

## Test Plan
- **Level:** unit, contract
- **Scenarios:**
  - AC-03 → Child amounts 2 and 3, a duplicate of the first, a parent subtotal of 5 and a failed retry of 4 with its own response give a known total of exactly 9. A separate coordinator response of 1 gives 10.
  - AC-04 → Two amounts for one response identity, or a parent subtotal without a known breakdown, leave both claims in the conflict list, exclude them from the undisputed total and set comparable to false.
  - AC-12 → For expected attempts A and B with only A observed and priced, B is listed as missing, the cost of A stays in the known total and comparable is false.
  - AC-10 → A stop followed by a resume, with only the latest attempt observed, lists every earlier expected attempt as missing by ID.
  - AC-18 → Cancelled, failed, quota-stopped, owner-interrupted and rejected attempts each contribute their retained expense exactly once.
  - expense-view → The reconciled view exposes totals per basis, attempt sets, conflicts and disjoint expense references with deterministic ordering for permuted input.
- **Edge cases:** empty, malformed, duplicate, boundary, unknown version, cyclic parents, very large decimal strings
