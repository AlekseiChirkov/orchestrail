## Goal
Wire the enabled flow into both harnesses while preserving ordinary delivery.

## Context
- Dependencies: T-04, T-05. The parent holds the delivery lease. Read the accepted specification and preceding interfaces before implementing.
- Constraints: Preserve disabled and prior deliveries. Keep private observations out of telemetry. Apply the standard library and existing Git contracts. Use disposable fixtures only.
- Purpose: Workflow qualification is independently verifiable.

## Scope
- **In scope:** Wire the enabled flow into both harnesses while preserving ordinary delivery.
- **Out of scope:** Global activation, weaker checks, live consumer writes, paid evaluations and deployment.
- **Target files:** workflows/deliver-spec.md, workflows/spec-run.md, workflows/discovery-decompose.md, workflows/atomic-execution-tests.md, workflows/validation-contract.md, rules/contract-delivery.md, docs/TESTING-METHODS.md, scripts/check-testing-workflows.py

## Steps
1. Connect policy admission and planning before scenarios.
2. Wire omission, RED, GREEN and validation gates to the evidence interfaces.
3. Apply prefix obligations before publication and preserve recovery behavior.
4. Qualify enabled and disabled flows against both packaged distributions including legacy handoffs.

## Acceptance Criteria
- The two harness packages resolve the same opt-in behavior and preserve off, quick and unowned handling.
- The documented path uses actual selection, evidence and publication gates end to end, with no mandatory audit or telemetry changes.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-01 (REQ-01, REQ-04). Given a fresh owned delivery with valid opt-in and accepted draft, when Development is admitted, then the parent already holds the base, policy and draft binding. Before recording the first full Discovery leaf's test scenarios, the child records the method and binds it to that leaf and policy.
  - AC-02 (REQ-02, REQ-03). Given off, absent, malformed, duplicate and unsupported base declarations and a dirty runbook that claims opt-in, when delivery is admitted, then off and absent preserve existing behavior, malformed, duplicate and unsupported declarations yield a hold, and the dirty copy cannot activate the feature.
  - AC-05 (REQ-09, REQ-13). Given a short leaf with preserved and changed behavior, when the author records outcome, plausible defect, assertion or gap and adequate boundary check, then a passing preserved witness stays outside RED. A mixed run with a wrong failure, or a GREEN-only assertion offered as the sole changed-behavior witness, cannot satisfy pre-implementation RED approval.
  - AC-08 (REQ-14, REQ-15). Given a successful runner exit with a required case filtered or skipped, partial output, an ambiguous case identity or missing independent approval, when Stage 2 validates, then it publishes no accepted record for that guarantee. Stage 3 holds the affected PR and identifies the unresolved guarantee.
  - AC-10 (REQ-17). Given a prior quick task and an unowned task, when owned delivery encounters them, then prior quick recovery follows its existing read-only handoff and the unowned attempt receives the existing ownership hold. Neither adds a method record or starts a new publication operation.
  - AC-11 (REQ-14, REQ-15). Given preservation-only and justified no-test leaves, when each satisfies its existing evidence contract, then Stage 2 publishes the independent verdict and evidence reference and Stage 3 consumes it for that candidate. An unjustified no-test disposition for a mandatory testable guarantee holds Stage 3.
  - AC-14 (REQ-02, REQ-04, REQ-15). Given offline qualification for both supported harness distributions, when enabled full Discovery and disabled delivery fixtures run through both packages, then both apply the same selection and evidence rules and the disabled path preserves existing behavior.
  - AC-15 (REQ-14, REQ-15, REQ-16). Given a stack where a later PR and its same-PR fix complete a composite, when Stage 3 verifies each prefix, then the earlier prefix records the future guarantee as deferred and admits its own verified obligations. The later prefix must prove the newly applicable composite guarantee and any affected earlier guarantee before retarget or merge.
  - AC-16 (REQ-15, REQ-16). Given a pending publication or a target race after the last preflight, when the observed merge result differs from the verified candidate, then reconciliation reports the actual effect, withholds success and stops further writes without sending a duplicate merge.
  - AC-17 (REQ-06, REQ-11, REQ-13). Given a reviewer exposed to a hidden author record, an unavailable reviewer, or a resumed RED review with changed bound test bytes, when the coordinator tries to continue, then it holds the affected gate until a qualified independent verdict covers the current inputs.
- **Edge cases:** Include missing, conflicting, stale or partial evidence wherever applicable. Exercise only this boundary in shared end-to-end scenarios.
