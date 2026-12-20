## Goal
Bind RED and Validation verdicts to inspected native evidence and independent review.

## Context
- Dependencies: T-02. The parent holds the delivery lease. Read the accepted specification and preceding interfaces before implementing.
- Constraints: Preserve disabled and prior deliveries. Keep private observations out of telemetry. Apply the standard library and existing Git contracts. Use disposable fixtures only.
- Purpose: Behavioral evidence is independently verifiable.

## Scope
- **In scope:** Bind RED and Validation verdicts to inspected native evidence and independent review.
- **Out of scope:** Global activation, weaker checks, live consumer writes, paid evaluations and deployment.
- **Target files:** scripts/testing_evidence.py, scripts/delivery-session.py, scripts/check-testing-evidence.py

## Steps
1. Capture immutable native invocation and effective input identity.
2. Separate preserved and changed evidence and gate GREEN on every predicted failure.
3. Require isolated critical healthy and faulty observations.
4. Publish reviewer-bound guarantee results with explicit characterization and no-test paths.

## Acceptance Criteria
- Wrong failures and changed baselines or bytes never approve GREEN. Passing preservation evidence stays separate.
- Partial or skipped cases and inconclusive critical trials cannot satisfy a guarantee.
- Independent approval binds test inputs, actual assertion and native artifact to each obligation and preserves exemptions.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-04 (REQ-03, REQ-08). Given a bound enabled choice and RED evidence, when identical inputs resume or an unrelated runbook edit lands in the integration branch, then the decision is reused. When scope changes or the policy at the verified branch tip is edited, disabled or removed, progress holds for applicable reassessment. A feature-branch copy cannot reactivate the run. Prior RED stays intact and affected evidence is superseded before work resumes.
  - AC-05 (REQ-09, REQ-13). Given a short leaf with preserved and changed behavior, when the author records outcome, plausible defect, assertion or gap and adequate boundary check, then a passing preserved witness stays outside RED. A mixed run with a wrong failure, or a GREEN-only assertion offered as the sole changed-behavior witness, cannot satisfy pre-implementation RED approval.
  - AC-06 (REQ-10, REQ-11, REQ-12). Given a full leaf with a critical calculation and an omitted historical record, when the reviewer independently analyzes the source before new test authoring, records the blind challenge and evaluates the isolated trials, then the omission is reconciled, the expected calculation is independent and each critical guarantee has a passing healthy observation and an intended fault assertion failure. A fixture failure or timeout leaves that evidence open.
  - AC-08 (REQ-14, REQ-15). Given a successful runner exit with a required case filtered or skipped, partial output, an ambiguous case identity or missing independent approval, when Stage 2 validates, then it publishes no accepted record for that guarantee. Stage 3 holds the affected PR and identifies the unresolved guarantee.
  - AC-11 (REQ-14, REQ-15). Given preservation-only and justified no-test leaves, when each satisfies its existing evidence contract, then Stage 2 publishes the independent verdict and evidence reference and Stage 3 consumes it for that candidate. An unjustified no-test disposition for a mandatory testable guarantee holds Stage 3.
  - AC-17 (REQ-06, REQ-11, REQ-13). Given a reviewer exposed to a hidden author record, an unavailable reviewer, or a resumed RED review with changed bound test bytes, when the coordinator tries to continue, then it holds the affected gate until a qualified independent verdict covers the current inputs.
- **Edge cases:** Include missing, conflicting, stale or partial evidence wherever applicable. Exercise only this boundary in shared end-to-end scenarios.
