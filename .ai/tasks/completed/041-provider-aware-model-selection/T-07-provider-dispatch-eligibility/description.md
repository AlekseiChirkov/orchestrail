## Goal
Resolve each persisted route against current permission and prevent duplicate dispatch.

## Context
- Dependencies: T-06. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Dispatch eligibility has a separately observable result.
- Coverage: AC-04, AC-05, AC-07, AC-09, AC-10, AC-11, AC-22, AC-23, AC-25.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Resolve each persisted route against current permission and prevent duplicate dispatch.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** scripts/model_plan.py, scripts/model-catalog.py, tests/model-plan.py

## Steps
1. Verify the checkpoint pair and current provider, identity and restrictions.
2. Resolve explicit requests separately from automatic fallback.
3. Omit overrides on permitted default routes and validate execution-bound observations.
4. Reconcile interrupted dispatch and refuse a second attempt with unknown outcome.

## Acceptance Criteria
- Provider or permission drift and a missing or changed observation trigger reselection with zero dispatches.
- A permitted default omits both overrides and reports actual identity only from a matching dated receipt.
- An unresolved prior dispatch blocks retry and an explicit request cannot silently become an inherited default.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-04 (REQ-05, REQ-06, REQ-07, REQ-08) → Given no usable catalog or active-provider fallback and an observed permitted session-default route, when bulk selection and execution run, then all leaves persist explicit preliminary session-default decisions, execution uses that provider's default without a model override, and actual model remains unknown until observed.
  - AC-05 (REQ-09, REQ-10) → Given an unknown or prohibited session-default route and no eligible named model, when selection runs, then it blocks with the specific missing or contradictory fact and never chooses another provider's model.
  - AC-07 (REQ-11, REQ-12) → Given a crash before or after selection persistence, when the workflow resumes, then it preserves unrelated plan fields, produces one valid decision per leaf and does not duplicate execution.
  - AC-09 (REQ-05, REQ-09) → Given a model-specific allowlist or exclusion and an unobserved default identity, when selection is attempted, then it blocks; with an observed permitted identity and route, it selects the default.
  - AC-10 (REQ-03, REQ-05, REQ-11, REQ-12) → Given a legacy profile for another provider and a same-provider legacy default, when selection runs, then it chooses that default; given a crash between plan and checkpoint writes or an active concurrent writer, then no partial state is dispatched and recovery reconciles both artifacts; an unknown prior dispatch outcome blocks a second dispatch.
  - AC-11 (REQ-06, REQ-11) → Given an existing plan cell containing the valid explicit model ID `session-default`, when the updated reader resolves it, then it retains that explicit ID; `@session-default` alone denotes the new route.
  - AC-22 (REQ-02, REQ-04, REQ-05, REQ-10) → Given a profile with unknown required tool support and an eligible provider default, select the provider default. With missing required execution evidence for both and null seed quality, select a permitted session default. An explicit owner request never silently changes to that route.
  - AC-23 (REQ-07, REQ-09, REQ-12) → Given provider drift, revoked permission or a restart between selection and execution with two different individually permitted observed defaults or a missing observed_default field, execution stops for reselection without dispatching a worker.
  - AC-25 (REQ-06, REQ-07) → Given configurable effort and a complete permitted session-default checkpoint, full Discovery accepts null effort and dispatch omits both model and effort overrides.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
