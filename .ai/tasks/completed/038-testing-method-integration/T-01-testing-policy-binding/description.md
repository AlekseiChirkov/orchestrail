## Goal
Bind project opt-in to the accepted draft, Git base and shipped policy before development.

## Context
- Dependencies: —. The parent holds the delivery lease. Read the accepted specification and preceding interfaces before implementing.
- Constraints: Preserve disabled and prior deliveries. Keep private observations out of telemetry. Apply the standard library and existing Git contracts. Use disposable fixtures only.
- Purpose: Policy admission is independently verifiable.

## Scope
- **In scope:** Bind project opt-in to the accepted draft, Git base and shipped policy before development.
- **Out of scope:** Global activation, weaker checks, live consumer writes, paid evaluations and deployment.
- **Target files:** scripts/testing_policy.py, scripts/delivery_controller.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-testing-policy.py, docs/testing-methods-v1.md

## Steps
1. Parse tracked runbook declarations strictly.
2. Bind a versioned shipped policy and exact identities within the existing lease.
3. Verify authoritative upstream settings on resume, leaf start and publication.
4. Retain legacy and disabled behavior and expose the enabled child binding.

## Acceptance Criteria
- Off, missing and prior bindings retain existing behavior without method records. Malformed declarations hold.
- A valid opt-in binds before Development and drift blocks protected actions until restoration or an authorized renewed review.

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-01 (REQ-01, REQ-04). Given a fresh owned delivery with valid opt-in and accepted draft, when Development is admitted, then the parent already holds the base, policy and draft binding. Before recording the first full Discovery leaf's test scenarios, the child records the method and binds it to that leaf and policy.
  - AC-02 (REQ-02, REQ-03). Given off, absent, malformed, duplicate and unsupported base declarations and a dirty runbook that claims opt-in, when delivery is admitted, then off and absent preserve existing behavior, malformed, duplicate and unsupported declarations yield a hold, and the dirty copy cannot activate the feature.
  - AC-04 (REQ-03, REQ-08). Given a bound enabled choice and RED evidence, when identical inputs resume or an unrelated runbook edit lands in the integration branch, then the decision is reused. When scope changes or the policy at the verified branch tip is edited, disabled or removed, progress holds for applicable reassessment. A feature-branch copy cannot reactivate the run. Prior RED stays intact and affected evidence is superseded before work resumes.
  - AC-10 (REQ-17). Given a prior quick task and an unowned task, when owned delivery encounters them, then prior quick recovery follows its existing read-only handoff and the unowned attempt receives the existing ownership hold. Neither adds a method record or starts a new publication operation.
- **Edge cases:** Include missing, conflicting, stale or partial evidence wherever applicable. Exercise only this boundary in shared end-to-end scenarios.
