---
description: Apply test-first order across flow tiers, promotion and blockers
load: on-demand
---

## Where the step sits

```
/atomic-execution
  1. /atomic-execution-tests      ← RED   — write failing tests from ## Acceptance Criteria
  2. /atomic-execution-implement  ← GREEN — write code until those tests pass, then REFACTOR
  3. /atomic-execution-finalize   ← record statuses
/atomic-validation
  1. /atomic-validation-check      ← verifies the tests are still green and were not weakened
```

The step is per-leaf. Composites (Type 2) own integration-level Acceptance Criteria and
are covered by `/composite-validation`, not by `/atomic-execution-tests`.

## Interaction with existing mechanisms

**Repair attempts.** A repair after NEEDS WORK keeps the frozen set and adds reproducing tests in new files before any fix; see `contract-repair → ## Repair attempt`.

**Flow tiers.** `flow: full` runs `/atomic-execution-tests` per leaf. `flow: quick` has no T-XX subtasks,
so it runs the TDD step inline against `## Contract (quick) → ### Acceptance Criteria` —
see `contract-quick-execution → ## The quick path — what changes`. The gate and the RED definition are identical in both
tiers; only the location of the Acceptance Criteria differs.

**Tripwire.** If the composite-promotion tripwire fires in `/atomic-execution-implement`, the RED tests
already written are redistributed to the children whose Acceptance Criteria they cover, and
each child re-enters the cycle at `/atomic-execution-tests`. Tests are never discarded on promotion.

**Blockers.** A test that cannot reach RED because of a missing external dependency is a
blocker like any other: set `blocker:`, stop, report. Do not downgrade the gate to `none`
to get unblocked — that converts an external problem into a permanent hole in coverage.

**Autonomous modes.** Apply this rule during autonomous development.
The test-level gate is decided by `contract-tdd-tests → ## Test-level gate`, not by the Autonomous Decision
Protocol, and `none` still requires its justification line. An autonomous run may not
choose `none` to save time.
