# ADR-0052: Decisions for Task 038 — Risk-based testing methods

## Status

Accepted

## Date

2026-12-20

## Related Task

- Task: .ai/tasks/todo/038-testing-method-integration
- Related pull requests: #404 through #411
- Related files: scripts/delivery_controller.py, scripts/delivery-session.py, workflows/deliver-spec.md

## Summary

Bind risk-based testing to a fresh delivery and the specific candidate being published.

## Context

The existing controller verifies merge identities independently of the test verdict. A passing runner may omit a required assertion. InvestAI also requires independent testing decisions before authors write critical tests.

## Decisions

### Decision 1: Enroll from the verified base

**What was decided:** Use the tracked project runbook and ship an explicit policy version. Keep disabled and preexisting runs on their original route.

**Why:** A candidate cannot authorize its own checks. A change in effective policy must invalidate affected decisions.

**Alternatives:** Global activation would change every project. Checkout-based activation would trust unrelated edits.

**Consequences:** The coordinator must preserve independent assessments, resolve disagreements and detect changes before later work.

### Decision 2: Admit the tested candidate

**What was decided:** Keep independent assertion evidence outside the tree under the existing owner. Bind obligations to the first applicable prefix. Check inputs and actual candidate bytes before publication.

**Why:** A commit label or a process exit does not identify the observed behavior.

**Alternatives:** A shared service would add dependencies and operational responsibilities.

**Consequences:** Inconclusive cases hold the gate. Reuse requires verified equivalence and review. Pilot results remain specific to the matched risk class.

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Does the method replace a workflow tier? | No. | Keep workflow routing and model selection intact. |

## Rejected Options

Global activation, accepting unverified head results and routine suite audits.

## Implications for Future Work

Broader adoption needs representative measured evidence and a separate owner decision.

## Verification

Confirmed on 2026-12-20. The standalone fixtures cover strict opt-in, sealed selection, observed assertions, isolated candidate prefixes, retries, pilot recovery and both offline harness distributions. The full suite passed 920 checks with two private-pattern skips after the fixture correction. See the [matched comparison](../../docs/analysis/2026-12-20-testing-method-pilot.md). Both ordinary and enabled testing detected six of six serious faults. The trial supplies no evidence for wider activation or the short method.

The supported executable route currently requires regular-file checkouts and complete pytest JUnit output. The coordinator verifies participant authority, runner execution and the declared input boundary. Incomplete evidence holds admission.

## References

- Task: .ai/tasks/todo/038-testing-method-integration
- Related documents: .ai/specs/038-testing-method-integration.md, ADR-0048
