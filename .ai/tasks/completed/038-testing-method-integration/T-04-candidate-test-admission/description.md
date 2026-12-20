## Goal
Require complete applicable evidence for each actual merge candidate before any integration mutation.

## Context
- Dependencies: T-03. The parent holds the delivery lease. Read the accepted specification and preceding interfaces before implementing.
- Constraints: Preserve disabled and prior deliveries. Keep private observations out of telemetry. Apply the standard library and existing Git contracts. Use disposable fixtures only.
- Purpose: Candidate admission is independently verifiable.

## Scope
- **In scope:** Require complete applicable evidence for each actual merge candidate before any integration mutation.
- **Out of scope:** Global activation, weaker checks, live consumer writes, paid evaluations and deployment.
- **Target files:** scripts/testing_candidate.py, scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-testing-candidate.py

## Steps
1. Freeze prefix inventory including prerequisites, combined obligations and same-branch fixes.
2. Materialize isolated Git candidates and check index, overlays and input fingerprints.
3. Bind independent results or eligible reuse and prior impact to each prefix.
4. Gate retarget, merge, retries and reconciliation while preserving expected-head and race protection.

## Acceptance Criteria
- The first applicable prefix requires each guarantee, with no unresolved final obligations.
- A different checkout, changed input, missing approval or overlay blocks publication, and an unchanged verified candidate can reuse evidence.
- Retarget and merge cannot bypass policy or candidate acceptance, and uncertain effects prevent duplicate publication.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-04 (REQ-03, REQ-08). Given a bound enabled choice and RED evidence, when identical inputs resume or an unrelated runbook edit lands in the integration branch, then the decision is reused. When scope changes or the policy at the verified branch tip is edited, disabled or removed, progress holds for applicable reassessment. A feature-branch copy cannot reactivate the run. Prior RED stays intact and affected evidence is superseded before work resumes.
  - AC-08 (REQ-14, REQ-15). Given a successful runner exit with a required case filtered or skipped, partial output, an ambiguous case identity or missing independent approval, when Stage 2 validates, then it publishes no accepted record for that guarantee. Stage 3 holds the affected PR and identifies the unresolved guarantee.
  - AC-09 (REQ-14, REQ-15, REQ-16). Given accepted native results for an old tree, a verified planned hash with a checkout still at the PR head, or an overlay changing actual inputs with the same case ID, when Stage 3 evaluates the candidate, then it holds until affected obligations have accepted evidence from a verified materialization of the planned merge tree. On an unchanged candidate, complete evidence is reused without rerunning tests.
  - AC-11 (REQ-14, REQ-15). Given preservation-only and justified no-test leaves, when each satisfies its existing evidence contract, then Stage 2 publishes the independent verdict and evidence reference and Stage 3 consumes it for that candidate. An unjustified no-test disposition for a mandatory testable guarantee holds Stage 3.
  - AC-15 (REQ-14, REQ-15, REQ-16). Given a stack where a later PR and its same-PR fix complete a composite, when Stage 3 verifies each prefix, then the earlier prefix records the future guarantee as deferred and admits its own verified obligations. The later prefix must prove the newly applicable composite guarantee and any affected earlier guarantee before retarget or merge.
  - AC-16 (REQ-15, REQ-16). Given a pending publication or a target race after the last preflight, when the observed merge result differs from the verified candidate, then reconciliation reports the actual effect, withholds success and stops further writes without sending a duplicate merge.
- **Edge cases:** Include missing, conflicting, stale or partial evidence wherever applicable. Exercise only this boundary in shared end-to-end scenarios.
