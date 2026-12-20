## Goal
Choose a risk method before planning, retaining independent assessments and superseded scope.

## Context
- Dependencies: T-01. The parent holds the delivery lease. Read the accepted specification and preceding interfaces before implementing.
- Constraints: Preserve disabled and prior deliveries. Keep private observations out of telemetry. Apply the standard library and existing Git contracts. Use disposable fixtures only.
- Purpose: Independent method selection is independently verifiable.

## Scope
- **In scope:** Choose a risk method before planning, retaining independent assessments and superseded scope.
- **Out of scope:** Global activation, weaker checks, live consumer writes, paid evaluations and deployment.
- **Target files:** scripts/testing_methods.py, scripts/delivery-session.py, scripts/check-testing-methods.py

## Steps
1. Classify full triggers and short boundaries.
2. Seal role-specific assessments against accepted scope without revealing the other side.
3. Resolve calibration disputes and omissions before accepting a plan.
4. Bind scope, thresholds, guarantees and supersession to the policy and reject stale decisions.

## Acceptance Criteria
- Every trigger and unresolved material risk selects full, with one concise short note otherwise.
- Independent inputs remain sealed, exposed reviewers cannot approve, and scope changes supersede affected evidence.
- Full records reconcile omissions and require material operational thresholds and independent calculation expectations.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-01 (REQ-01, REQ-04). Given a fresh owned delivery with valid opt-in and accepted draft, when Development is admitted, then the parent already holds the base, policy and draft binding. Before recording the first full Discovery leaf's test scenarios, the child records the method and binds it to that leaf and policy.
  - AC-03 (REQ-05, REQ-06, REQ-07). Given fixtures for every mandatory trigger including changed currency units feeding an unchanged formula, an adjacent reversible edit, and disagreements with and without unresolved material harm, when calibration runs, then initial choices stay hidden until both are sealed and the independent recorded decisions follow the selection table.
  - AC-04 (REQ-03, REQ-08). Given a bound enabled choice and RED evidence, when identical inputs resume or an unrelated runbook edit lands in the integration branch, then the decision is reused. When scope changes or the policy at the verified branch tip is edited, disabled or removed, progress holds for applicable reassessment. A feature-branch copy cannot reactivate the run. Prior RED stays intact and affected evidence is superseded before work resumes.
  - AC-05 (REQ-09, REQ-13). Given a short leaf with preserved and changed behavior, when the author records outcome, plausible defect, assertion or gap and adequate boundary check, then a passing preserved witness stays outside RED. A mixed run with a wrong failure, or a GREEN-only assertion offered as the sole changed-behavior witness, cannot satisfy pre-implementation RED approval.
  - AC-06 (REQ-10, REQ-11, REQ-12). Given a full leaf with a critical calculation and an omitted historical record, when the reviewer independently analyzes the source before new test authoring, records the blind challenge and evaluates the isolated trials, then the omission is reconciled, the expected calculation is independent and each critical guarantee has a passing healthy observation and an intended fault assertion failure. A fixture failure or timeout leaves that evidence open.
  - AC-07 (REQ-10, REQ-11). Given a material latency or availability requirement with an unspecified threshold, when full planning runs, then planning remains open until the workload, threshold and evidence source are recorded.
  - AC-17 (REQ-06, REQ-11, REQ-13). Given a reviewer exposed to a hidden author record, an unavailable reviewer, or a resumed RED review with changed bound test bytes, when the coordinator tries to continue, then it holds the affected gate until a qualified independent verdict covers the current inputs.
- **Edge cases:** Include missing, conflicting, stale or partial evidence wherever applicable. Exercise only this boundary in shared end-to-end scenarios.
