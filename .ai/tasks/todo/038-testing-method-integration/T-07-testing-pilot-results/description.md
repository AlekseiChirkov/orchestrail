## Goal
Run a private matched InvestAI comparison and publish its sanitized findings.

## Context
- Dependencies: T-06. The parent holds the delivery lease. Read the accepted specification and preceding interfaces before implementing.
- Constraints: Preserve disabled and prior deliveries. Keep private observations out of telemetry. Apply the standard library and existing Git contracts. Use disposable fixtures only.
- Purpose: InvestAI trial is independently verifiable.

## Scope
- **In scope:** Run a private matched InvestAI comparison and publish its sanitized findings.
- **Out of scope:** Global activation, weaker checks, live consumer writes, paid evaluations and deployment.
- **Target files:** docs/analysis/2026-12-20-testing-method-pilot.md, docs/README.md, scripts/check-testing-report.py

## Steps
1. Freeze real financial or access and operational tasks, reference, hidden faults and budget independently before authors start.
2. Obtain independent arm attempts in separate disposable copies using ordinary, enabled and BMAD with TEA instructions.
3. Freeze tests and execute shared controls with synthetic inputs.
4. Audit cost, detection and missed guarantees and record the decision and limits.

## Acceptance Criteria
- Two full-method tasks have matched three-arm reports with missing observations explicitly unavailable.
- Document suspension or recovery if triggered and make no short benefit or wider rollout claim.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-12 (REQ-18). Given the matched pilot tasks and frozen inputs, when one arm has a nonportable case or no accepted delivery, then the report accounts for every arm and required metric, marks incomparable outcomes and undefined ratios, and supplies no positive rollout verdict from such evidence. The two full-task comparisons report short performance as unavailable until separate comparable short-eligible work supplies that measurement.
  - AC-13 (REQ-19, REQ-20). Given a confirmed mandatory miss, when the pilot adjudicates it as a selection-rule error or as a test-design error, then both paths suspend affected acceptance until independent recovery. The selection-rule error additionally records a new version and its rationale before restart. Verify class-local suspension for isolated causes and project-wide enrollment suspension for unknown or common causes. Neither scope reopens without detecting the original fault and independently confirming a fresh representative case.
  - AC-14 (REQ-02, REQ-04, REQ-15). Given offline qualification for both supported harness distributions, when enabled full Discovery and disabled delivery fixtures run through both packages, then both apply the same selection and evidence rules and the disabled path preserves existing behavior.
- **Edge cases:** Include missing, conflicting, stale or partial evidence wherever applicable. Exercise only this boundary in shared end-to-end scenarios.
