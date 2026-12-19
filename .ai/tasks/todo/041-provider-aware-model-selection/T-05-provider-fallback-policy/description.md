## Goal
Return the first permitted decision for the live provider with explicit uncertainty.

## Context
- Dependencies: —. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Provider fallback policy has a separately observable result.
- Coverage: AC-01, AC-02, AC-03, AC-05, AC-06, AC-08, AC-09, AC-10, AC-12, AC-22, AC-24.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Return the first permitted decision for the live provider with explicit uncertainty.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** scripts/model_selection.py, scripts/model-catalog.py, tests/model-selection.py

## Steps
1. Bind provider to invocation evidence and validate provider and legacy settings.
2. Rank verified choices before active profiles and defaults.
3. Evaluate session permission only after named choices fail.
4. Return reasons, preliminary confidence and unknowns or an actionable stop.

## Acceptance Criteria
- A mismatched legacy profile cannot mask the matching default and an invalid inactive provider does not suppress a valid active setting.
- Unknown provider, prohibited routes and unknown restricted identity stop, while an eligible named route succeeds without default evidence.
- With no eligible named model, only an observed permitted default yields a preliminary decision with null model and effort.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-01 (REQ-01, REQ-02) → Given both provider configurations, when each harness selects the same complexity in separate runs, then it chooses only its own profile or provider default.
  - AC-02 (REQ-03, REQ-11) → Given legacy fallback and a mixed-provider plan, when the other provider selects, then legacy settings and unrelated provider values remain unchanged.
  - AC-03 (REQ-04, REQ-08) → Given an initially missing catalog, after a valid seed with no eligible candidate is installed, and a permitted active-provider fallback, when bulk selection runs, then every leaf records a preliminary fallback and its missing evidence without asking the owner.
  - AC-05 (REQ-09, REQ-10) → Given an unknown or prohibited session-default route and no eligible named model, when selection runs, then it blocks with the specific missing or contradictory fact and never chooses another provider's model.
  - AC-06 (REQ-10) → Given a known-incompatible configured model and a permitted session default, when selection runs, then it skips the incompatible model and chooses the default without prompting.
  - AC-08 (REQ-02, REQ-03) → Given both legacy and provider-specific settings, when the same provider has both, then its provider-specific profile or default is selected and legacy settings remain usable by their own provider.
  - AC-09 (REQ-05, REQ-09) → Given a model-specific allowlist or exclusion and an unobserved default identity, when selection is attempted, then it blocks; with an observed permitted identity and route, it selects the default.
  - AC-10 (REQ-03, REQ-05, REQ-11, REQ-12) → Given a legacy profile for another provider and a same-provider legacy default, when selection runs, then it chooses that default; given a crash between plan and checkpoint writes or an active concurrent writer, then no partial state is dispatched and recovery reconciles both artifacts; an unknown prior dispatch outcome blocks a second dispatch.
  - AC-12 (REQ-04, REQ-09) → Given an eligible configured named fallback and unknown session-default support, when selection runs, then it selects the named fallback without requiring session-default evidence.
  - AC-22 (REQ-02, REQ-04, REQ-05, REQ-10) → Given a profile with unknown required tool support and an eligible provider default, select the provider default. With missing required execution evidence for both and null seed quality, select a permitted session default. An explicit owner request never silently changes to that route.
  - AC-24 (REQ-02, REQ-03, REQ-11) → Given provider-only settings and an invalid inactive section, retain the valid active default and report the error. Reject an active ID of `@session-default` or an unknown provider key without modifying the file.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
