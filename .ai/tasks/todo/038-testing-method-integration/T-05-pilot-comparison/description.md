## Goal
Evaluate frozen comparisons across three arms, account for incomplete evidence and enforce suspension.

## Context
- Dependencies: T-01. The parent holds the delivery lease. Read the accepted specification and preceding interfaces before implementing.
- Constraints: Preserve disabled and prior deliveries. Keep private observations out of telemetry. Apply the standard library and existing Git contracts. Use disposable fixtures only.
- Purpose: Pilot comparison is independently verifiable.

## Scope
- **In scope:** Evaluate frozen comparisons across three arms, account for incomplete evidence and enforce suspension.
- **Out of scope:** Global activation, weaker checks, live consumer writes, paid evaluations and deployment.
- **Target files:** scripts/testing_pilot.py, scripts/check-testing-pilot.py

## Steps
1. Freeze versioned inputs and evidence for each risk class.
2. Validate controls, assertion-level detection and portability.
3. Compute effort, unavailable ratios and metrics for all arms.
4. Enforce miss disposition, suspension and independent recovery with version changes when required.

## Acceptance Criteria
- All arms and incomplete attempts remain visible, with no positive decision on incomparable evidence.
- A mandatory miss suspends affected acceptance until independently restored and versioned when selection was at fault.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-12 (REQ-18). Given the matched pilot tasks and frozen inputs, when one arm has a nonportable case or no accepted delivery, then the report accounts for every arm and required metric, marks incomparable outcomes and undefined ratios, and supplies no positive rollout verdict from such evidence. The two full-task comparisons report short performance as unavailable until separate comparable short-eligible work supplies that measurement.
  - AC-13 (REQ-19, REQ-20). Given a confirmed mandatory miss, when the pilot adjudicates it as a selection-rule error or as a test-design error, then both paths suspend affected acceptance until independent recovery. The selection-rule error additionally records a new version and its rationale before restart. Verify class-local suspension for isolated causes and project-wide enrollment suspension for unknown or common causes. Neither scope reopens without detecting the original fault and independently confirming a fresh representative case.
- **Edge cases:** Include missing, conflicting, stale or partial evidence wherever applicable. Exercise only this boundary in shared end-to-end scenarios.
