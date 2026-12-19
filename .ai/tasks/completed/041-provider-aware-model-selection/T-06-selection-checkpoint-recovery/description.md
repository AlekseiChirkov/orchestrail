## Goal
Persist and recover provider-specific plan rows and matching checkpoints under the existing writer lease.

## Context
- Dependencies: T-05. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Selection persistence has a separately observable result.
- Coverage: AC-02, AC-04, AC-07, AC-10, AC-11, AC-23, AC-25.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Persist and recover provider-specific plan rows and matching checkpoints under the existing writer lease.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** scripts/model_plan.py, scripts/model-catalog.py, scripts/selection_checkpoint.py, tests/model-plan.py

## Steps
1. Recognize the reserved marker separately from named IDs and blank cells.
2. Compute scope digests and preserve unrelated plan and state bytes.
3. Journal both files with before and after bytes and digests under the lease.
4. Replay only exact before states and verify both postconditions before completion.

## Acceptance Criteria
- A crash between writes converges on retry without changing unrelated cells and divergent bytes stop recovery.
- Concurrent writers cannot publish partial decisions and only the reserved marker denotes an explicit default.
- The checkpoint retains the provider, scope hashes, nullable observed default and evidence across restart.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-02 (REQ-03, REQ-11) → Given legacy fallback and a mixed-provider plan, when the other provider selects, then legacy settings and unrelated provider values remain unchanged.
  - AC-04 (REQ-05, REQ-06, REQ-07, REQ-08) → Given no usable catalog or active-provider fallback and an observed permitted session-default route, when bulk selection and execution run, then all leaves persist explicit preliminary session-default decisions, execution uses that provider's default without a model override, and actual model remains unknown until observed.
  - AC-07 (REQ-11, REQ-12) → Given a crash before or after selection persistence, when the workflow resumes, then it preserves unrelated plan fields, produces one valid decision per leaf and does not duplicate execution.
  - AC-10 (REQ-03, REQ-05, REQ-11, REQ-12) → Given a legacy profile for another provider and a same-provider legacy default, when selection runs, then it chooses that default; given a crash between plan and checkpoint writes or an active concurrent writer, then no partial state is dispatched and recovery reconciles both artifacts; an unknown prior dispatch outcome blocks a second dispatch.
  - AC-11 (REQ-06, REQ-11) → Given an existing plan cell containing the valid explicit model ID `session-default`, when the updated reader resolves it, then it retains that explicit ID; `@session-default` alone denotes the new route.
  - AC-23 (REQ-07, REQ-09, REQ-12) → Given provider drift, revoked permission or a restart between selection and execution with two different individually permitted observed defaults or a missing observed_default field, execution stops for reselection without dispatching a worker.
  - AC-25 (REQ-06, REQ-07) → Given configurable effort and a complete permitted session-default checkpoint, full Discovery accepts null effort and dispatch omits both model and effort overrides.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
