# Independent retrospective review of completed work

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O6 of revision R2. Turn successful and failed work into bounded, independently checked decisions with a reason for the depth of review.

## Context & Problem

`workflows/retro.md:432–462` separates observations from hypotheses and reports weak evidence. `workflows/spec-draft.md:231–235` reviews an existing draft. Neither path supplies a blind initial assessment for each completed delivery.

## Goal

Turn successful and failed work into bounded, independently checked decisions with a reason for the depth of review.

## Scope

Classify findings, conduct independent assessment, then aggregate completed specifications and audit selection quality.

Use [050](050-delivery-cost-report.md) manually, then [054](054-finalization-event-recovery.md) for automatic processing. Supply checked outcomes to [057](057-improvement-decision-registry.md). Use a local manual trial register until that registry exists.

## Out of Scope

No run-store access by reviewers, production reproduction of dangerous effects, recursive analysis, autonomous rollout or rewriting closed tasks.

## Actors & Roles

A coordinator selects depth and recomputes results. A fresh critic independently assesses evidence before reading the draft. A separate experimenter tests levels 3 and 4 and only safe authorized cases at level 5.

## Terminology

A finding is a distinct observation within an event. A hypothesis binds mechanism, forecast, rejection condition, safeguards and budget. Independent tasks exclude repeated opinions on the same input.

## Requirements

- REQ-01 | THE SYSTEM SHALL evaluate every verified closure in an enabled project.
- REQ-02 | THE SYSTEM SHALL assign level 2 to uncertainty or a small deviation.
- REQ-03 | THE SYSTEM SHALL assign level 3 to a positive or negative departure beyond the preregistered cohort noise threshold on a specified metric with a plausible mechanism.
- REQ-04 | THE SYSTEM SHALL assign level 4 to repeated independent signals or generalization claims.
- REQ-05 | THE SYSTEM SHALL prioritize level 5 on critical risk.
- REQ-06 | THE SYSTEM SHALL seal the critic’s first assessment before exposing the draft.
- REQ-07 | THE SYSTEM SHALL preserve independent experimental evidence.
- REQ-08 | THE SYSTEM SHALL enforce a shared finite budget.
- REQ-09 | THE SYSTEM SHALL issue a summary only for confirmed complete scope.
- REQ-10 | THE SYSTEM SHALL measure missed signals and review overhead.

## Data Model

Key (event, input revision, finding, hypothesis revision). Store cohort, evidence coverage, level, rationale, cost cap, remaining trials, stop condition, alternatives, first assessment, objection, experiment protocol, all outcomes, independent recalculation, status and follow-up deadline. Preserve each revision and its predecessor.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Proposed workflows/retro-review.md consumes only authorized report fields. scripts/retro_review.py classifies, records and summarizes. Return reasoned no-signal, refuted, missing-data, local problem, conditional success, replicated practice, ineffective remedy, unresolved investigation or supported general candidate. Record exclusions and evidence references separately from the short decision. Use the deepest applicable level. Missing baseline or mechanism routes a deviation to level 2 unless level 4 or 5 applies. Require the frozen expected task inventory, verified closures, scope acceptance and any managed terminal receipts before summarizing. No automatic trial without a prior budget and duplicate check.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a complete ordinary result inside its preregistered cohort range, when evaluated, then level 1 verifies cost and quality with the critic and produces no draft.
- [ ] AC-02 | REQ-02 | Invariant. Given missing history or a possible saving explained by cache warmth, when evaluated, then the review identifies a baseline or missing measurement and checks competing explanations.
- [ ] AC-03 | REQ-03 | Invariant. Given a plausible mechanism for unusually good or poor performance beyond measured noise, when evaluated, then an authorized experiment changes only the proposed factor on isolated copies of the same task.
- [ ] AC-04 | REQ-04 | Invariant. Given a proposed general rule, when evaluated, then an untouched task and a separately authorized second project are required for cross-project claims.
- [ ] AC-05 | REQ-05 | Invariant. Given a lost guarantee with incomplete metrics, when evaluated, then the approved escalation route is invoked immediately or the owner is warned locally without unsafe reproduction.
- [ ] AC-06 | REQ-06 | Invariant. Given a proposed saving from skipping a mandatory review, when evaluated, then the critic sees only facts and criteria first and the saving is rejected.
- [ ] AC-07 | REQ-07 | Invariant. Given an authorized trial, when evaluated, then the experimenter returns settings, commands, sample, full outcomes and costs separately from the critic’s objection and the coordinator recomputes the comparison.
- [ ] AC-08 | REQ-08 | Invariant. Given a changed hypothesis, exhausted limit or vanished signal, when evaluated, then old confirmation cannot transfer, spent budget remains spent and no unauthorized retry occurs.
- [ ] AC-09 | REQ-09 | Invariant. Given an initially missing task event followed by a complete inventory with replays, a shared response and a later defect, when evaluated, then no summary appears until complete and the final summary counts each observation and response once, links the revision and triggers no further review.
- [ ] AC-10 | REQ-10 | Invariant. Given a frozen random sample of ordinary results, when evaluated, then the report gives missed signals over audited cases and cost by level with unknowns explicit.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10

## Risks

High impact if a cheap result hides a missed guarantee. Use the deepest applicable level per finding and audit a preregistered random sample of ordinary outcomes.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Pause the consumer and review the same reports manually while preserving all prior decisions | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
3. PASS — 10 numbered requirements use observable SHALL clauses.
4. PASS — All 10 requirement and acceptance pairs are linked in both directions.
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
