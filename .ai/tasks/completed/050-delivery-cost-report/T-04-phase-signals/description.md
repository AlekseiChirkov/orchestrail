## Goal
Offer an optional bounded source adapter that records typed assignments and phase signals without ever delaying a task.

## Context
- Dependencies: T-03 (shared suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Integers and Fraction only for money, never float. Fixtures are synthetic, offline and independent of the clock. English files without planning identifiers.
- Reason: The live source boundary has its own consent, capacity and privacy guarantees and stays disabled by default.
- Exclusive resources: none

Off-limits: No second log reader, live collection activation, provider call, archive repair, new shared store or change to pricing arithmetic. Existing usage records and reports keep their bytes and meaning. Installed copies and deployment stay untouched.

## Scope
- **In scope:** assignment/v1 and signal/v1 validation, consent, a bounded nonblocking queue, loss accounting, expected phase gaps and projection of spend before closure.
- **Out of scope:** Wiring into any pipeline, persistence, log store access, experimental assignment and acceptance.
- **Target files:** scripts/usage_telemetry_outcomes.py, tests/fixtures/validator-runtime/inventory-amendment.json, scripts/check-delivery-cost.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py

## Steps
1. Add typed assignment/v1 with result, release, root, parent, depth, assignment revision and start status, and signal/v1 with result, attempt, writer epoch, sequence, phase, outcome code, resource and expense IDs, observed time and policy revision.
2. Reject unknown phases, unknown fields, oversized values and free text so prompt content cannot enter a record.
3. Add an adapter that is disabled without local consent and has a fixed capacity. Drop without waiting or retrying on contention or capacity loss and count each drop.
4. Derive coverage gaps from expected phases, sequence watermarks and the independent assignment inventory. An absent inventory means unknown coverage.
5. Project spend from distinct expense IDs before closure with zero accepted results and savings claims disabled on incomplete coverage.
6. Verify that existing outcome functions keep their output for the current fixtures.
7. Refresh only the affected digest entries of the reviewed validator inventory after inspecting each difference, following tests/fixtures/validator-runtime/README.md. Leave the frozen baseline, check identities and unrelated entries unchanged.

## Acceptance Criteria
- A blocked run costing 4 with a repeated signal projects spend 4 and zero accepted results until a separate verified closure exists. (covers: AC-16)
- With a full queue the caller returns without waiting or retrying, performs zero log reads, the ordinary logging call still runs, and the coverage gap prohibits savings claims. (covers: AC-17)
- A raised or refused capture never propagates to the task and the affected attempts remain visible as missing against the inventory. (covers: AC-10)
- Validated records and coverage gaps are plain JSON values with schema version 1 and no free text. (covers: interface:signal-records)

## Test Plan
- **Level:** unit, contract
- **Scenarios:**
  - AC-16 → A blocked run costing 4 with a repeated signal projects spend 4 and zero accepted results until a separate verified closure exists.
  - AC-17 → With a full queue the caller returns without waiting or retrying, performs zero log reads, the ordinary logging call still runs, and the coverage gap prohibits savings claims.
  - AC-10 → A raised or refused capture never propagates to the task and the affected attempts remain visible as missing against the inventory.
  - signal-records → Validated records and coverage gaps are plain JSON values with schema version 1 and no free text.
- **Edge cases:** disabled consent, full queue, contention, duplicate and out-of-order sequence, new writer epoch, unknown version, absent inventory
