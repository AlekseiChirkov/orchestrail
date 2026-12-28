# Cost and quality of roles and task boundaries

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O7 of revision R2. Compare model, effort, optional handoff and decomposition choices under equivalent obligations without weakening required independence.

## Context & Problem

`scripts/selection_checkpoint.py:333–371` reconciles dispatch. `rules/contract-effort-resolver.md:10–24` governs policy availability. `scripts/decomposition_engine.py:874–916` analyzes overhead. Requested settings and static overhead cannot prove observed cost or marginal review value.

## Goal

Compare model, effort, optional handoff and decomposition choices under equivalent obligations without weakening required independence.

## Scope

Diagnose repeated work first. Evaluate the executor, optional handoff and task boundaries in separate comparisons.

Use [050](050-delivery-cost-report.md) and [051](051-role-obligation-coverage.md) after fixing the context and recovery modes evaluated under [052](052-targeted-context-requests.md) and [053](053-verified-resume-and-reuse.md). Freeze review cost under [055](055-independent-retrospective-review.md). Use the protocol of [058](058-workflow-economics-pilot.md) before experiments.

## Out of Scope

No scheduler changes, qualification bypass, removal of independent reviews, automatic default changes or inference of effort from model names.

## Actors & Roles

The owner approves eligible settings and budget. The coordinator records assignments. An independent reviewer checks equal coverage and unique findings before learning the variant.

## Terminology

Actual effort requires runtime evidence for the specific dispatch. A unique finding identifies a confirmed violation first detected by that role. A handoff is optional only if no required duty or permission depends on it.

## Requirements

- REQ-01 | THE SYSTEM SHALL diagnose avoidable work before parameter changes.
- REQ-02 | THE SYSTEM SHALL use only verified dispatch capabilities.
- REQ-03 | THE SYSTEM SHALL distinguish requested and actual settings.
- REQ-04 | THE SYSTEM SHALL change a single eligible factor per contrast.
- REQ-05 | THE SYSTEM SHALL retain every mandatory role and authority boundary.
- REQ-06 | THE SYSTEM SHALL test optional handoff removal only under equal coverage.
- REQ-07 | THE SYSTEM SHALL charge repairs and escalations to their original assignment.
- REQ-08 | THE SYSTEM SHALL compare task sizes under identical integration obligations.
- REQ-09 | THE SYSTEM SHALL require independent outcome evidence before recommending a policy.

## Data Model

Key (assignment, phase, role, attempt, handoff). Store execution and receipt IDs, runtime, capability scope, requested, resolved and observed model and effort, evidence reference, cost, delay, input/output volume, rereads, rework, finding IDs, escalation cause and integration coverage.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Start with a private analyst table over authorized report fields. Proposed scripts/retro_roles.py groups by assignment and role, preserving missing measurements. Return eligible, descriptive-only or rejected with failed safeguards. Do not redispatch a reconciled grant. Use separate approved assignments for changed conditions.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a costly role with repeated reads, verbose outputs, retries and idle time, when evaluated, then the report separates each observed contribution and its coverage.
- [ ] AC-02 | REQ-02 | Invariant. Given a missing or mismatched runtime capability, when evaluated, then the ordinary permitted policy or its required stop applies.
- [ ] AC-03 | REQ-03 | Invariant. Given an effort request without independent runtime confirmation, when evaluated, then actual effort is unknown and the comparison is descriptive only.
- [ ] AC-04 | REQ-04 | Invariant. Given a simultaneous model and effort change, when evaluated, then the contrast cannot establish either individual effect.
- [ ] AC-05 | REQ-05 | Invariant. Given a reviewer with no findings on one task, when evaluated, then the mandatory independent assessment is retained.
- [ ] AC-06 | REQ-06 | Invariant. Given a duplicated summary containing a unique required approval, when evaluated, then removal is refused until an equivalent authorized path is demonstrated.
- [ ] AC-07 | REQ-07 | Invariant. Given a failed dispatch and an authorized replacement, when evaluated, then both costs and the escalation reason remain visible.
- [ ] AC-08 | REQ-08 | Invariant. Given a split omitting an interface check or combined review, when evaluated, then the split is rejected even with lower measured cost.
- [ ] AC-09 | REQ-09 | Invariant. Given a cheaper option missing independent evidence with all other conditions equal, when evaluated, then the verdict is descriptive-only with no recommendation. A verified increase in unscheduled assistance also disqualifies a recommendation.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09

## Risks

High likelihood of unobservable actual effort on unqualified installations. Exclude those contrasts from causal conclusions while retaining their costs.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Restore the previous assignment policy, handoff and decomposition for new work. Retain active decisions unchanged | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
3. PASS — 9 numbered requirements use observable SHALL clauses.
4. PASS — All 9 requirement and acceptance pairs are linked in both directions.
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
