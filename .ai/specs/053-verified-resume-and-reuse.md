# Verified recovery and reuse of checks

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O4 of revision R2. Avoid redundant safe checks while preventing repeated external effects and retaining independent review after interruption.

## Context & Problem

`workflows/spec-run.md:340–347` routes checkpoint reconciliation. `rules/contract-verification.md:9–40` defines review and reuse. `scripts/delivery_controller.py:1157–1214` tracks pending provider actions. A cached input or an incomplete receipt cannot establish an external outcome.

## Goal

Avoid redundant safe checks while preventing repeated external effects and retaining independent review after interruption.

## Scope

Reproduce input invalidation, checkpoint interruption and repair exhaustion independently. Extend only a demonstrated gap in the relevant helper or manual route.

Use [050](050-delivery-cost-report.md) and [051](051-role-obligation-coverage.md). Independent of [052](052-targeted-context-requests.md). Preserve the existing sequential repair policy.

## Out of Scope

No new transaction coordinator, blanket permission to retry, changes to provider authority or expansion of concurrent repairs.

## Actors & Roles

The coordinator records intent and reconciles external state. Only the verification helper authorizes reuse. An independent reviewer judges the current change. The owner controls escalation.

## Terminology

Reuse means omitting an eligible check on valid evidence. A cache hit discounts input transfer. Pending means the external effect has no authoritative disposition.

## Requirements

- REQ-01 | THE SYSTEM SHALL save outstanding work before worker dispatch, check execution or external mutation.
- REQ-02 | THE SYSTEM SHALL reuse only explicitly eligible checks with matching effective inputs and published evidence.
- REQ-03 | THE SYSTEM SHALL invalidate evidence on changed dependencies or execution conditions.
- REQ-04 | THE SYSTEM SHALL reject compromised receipts.
- REQ-05 | THE SYSTEM SHALL reconcile prior intent before sending any external mutation, allowing authorized read-only reconciliation.
- REQ-06 | THE SYSTEM SHALL recover an applied effect without resubmission.
- REQ-07 | THE SYSTEM SHALL preserve bounded repair consumption across resume.
- REQ-08 | THE SYSTEM SHALL preserve manual fallback.

## Data Model

Project a local recovery record keyed by task, role, attempt and operation from existing checkpoint and verification receipts. Bind expected and observed effect, input and dependency digests, requirements, policy, command, environment, intermediate artifact reference, outstanding obligations, repair budget and review reference. Do not migrate old receipts to stronger claims.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Use `scripts/controller-step.py:2929–2934,3008–3022` for inspect and reconcile, scoped-verification.py run --reuse and the delivery controller’s existing pending state. Return reuse with validated reference, safe rerun, or stop with missing evidence and next reconciliation action. Manual recovery must apply the same external-effect guard.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given an interruption after preparation, when evaluated, then the last verified intermediate reference and open obligations are recoverable.
- [ ] AC-02 | REQ-02 | Invariant. Given a valid published check and unchanged inputs under project permission, when evaluated, then the check is reused and independent review still runs.
- [ ] AC-03 | REQ-03 | Invariant. Given an unchanged target with changed dependency, policy, runtime, command or requirement, when evaluated, then a safe authorized check reruns within the two-launch limit even if tokens were cached, otherwise review blocks without a verdict.
- [ ] AC-04 | REQ-04 | Invariant. Given a damaged artifact or new risk, when evaluated, then reuse is refused and review expands, blocking without a verdict if the launch limit or uncertain prior execution prevents a safe check.
- [ ] AC-05 | REQ-05 | Invariant. Given a crash after intent but before a known outcome, when evaluated, then no request is repeated until authoritative evidence establishes nonapplication and retry permission.
- [ ] AC-06 | REQ-06 | Invariant. Given a lost reply after a successful external write, when evaluated, then the receiver observes a single effect and the saved receipt is reconciled.
- [ ] AC-07 | REQ-07 | Invariant. Given an exhausted local repair budget without authorized escalation, when evaluated, then the coordinator stops with the original spent slots and unresolved findings.
- [ ] AC-08 | REQ-08 | Invariant. Given an unavailable helper and an ambiguous prior action, when evaluated, then the manual route stops without issuing the action.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08

## Risks

High impact even if interruption is rare. Inject failures immediately before and after the provider call and count submissions at a fake receiver.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Disable reuse and recompute safe checks. Keep unresolved external effects pending | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

## Clarifications

N/A — the owner authorized specification publication only. Operational approvals remain separate.

## Open Questions

None.

## Notes

Use the cited paths at baseline `0cb2e87b` as starting points. Add failing fixtures before changing behavior. Register new checks in `scripts/validate-contracts.sh` and verify the affected readers, generated references, previous installation and rollback. Save test inputs, observed outcomes, versions and independent review evidence under the approved local retention policy.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — Goal defines a single outcome.
2. PASS — Out of Scope identifies excluded changes.
3. PASS — 8 numbered requirements use observable SHALL clauses.
4. PASS — All 8 requirement and acceptance pairs are linked in both directions.
5. PASS — Each invariant supplies an input and a testable outcome.
6. PASS — Repeatability and unchanged inputs are checked against frozen fixtures.
7. PASS — Data Model and Contracts define record identity and outcomes.
8. PASS — Failure handling covers invalid inputs, interrupted writes and competing updates.
9. PASS — A-01 records the reversible rollout choice.
10. PASS — No unresolved question blocks offline implementation.
11. PASS — Baseline references were checked against the cited sources.
12. PASS — Terminology identifies the entities used in the criteria.
13. PASS — The scope separates staging, verification and controlled use within one capability.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.
