# Improvement decisions and controlled evidence exchange

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O8 of revision R2. Consolidate evidence about recurring causes, retain negative decisions and transfer only approved anonymous evidence for an explicit owner decision.

## Context & Problem

`workflows/spec-draft.md:62–73` reserves numbers for new specifications via `scripts/delivery_numbers.py:282–298`. The fixed enumeration at lines 149–171 does not establish that a nested proposal directory is safe for every search and archival path.

## Goal

Consolidate evidence about recurring causes, retain negative decisions and transfer only approved anonymous evidence for an explicit owner decision.

## Scope

Separate the local decision register, owner adoption and later review from optional manual exchange.

Use outcomes from [055](055-independent-retrospective-review.md) and event identity from [054](054-finalization-event-recovery.md). Start locally. Gate exchange on independent local replication and the second project stage of [058](058-workflow-economics-pilot.md).

## Out of Scope

No network service, automatic rollout, unrestricted text export, automatic numbering of observations or direct consumer edits to Orchestrail.

## Actors & Roles

The source owner grants analysis and export separately. The recipient grants intake for a named destination. One central writer alone records central proposals. The owner alone accepts a proposal for specification drafting.

## Terminology

A group represents phase, cause, affected property and conditions. Remedies are variants. A transfer ID identifies a single immutable anonymous payload across retries.

## Requirements

- REQ-01 | THE SYSTEM SHALL search active, rejected and closed groups before opening a candidate.
- REQ-02 | THE SYSTEM SHALL prevent duplicate or over-budget trials.
- REQ-03 | THE SYSTEM SHALL retain negative and local findings without promotion.
- REQ-04 | THE SYSTEM SHALL reopen only on new evidence or changed conditions.
- REQ-05 | THE SYSTEM SHALL produce a single local draft only for a checked candidate when enabled.
- REQ-06 | THE SYSTEM SHALL gate numbering on explicit adoption.
- REQ-07 | THE SYSTEM SHALL reassess forecasts after implementation.
- REQ-08 | THE SYSTEM SHALL deny transfer by default and recheck permission before every attempt.
- REQ-09 | THE SYSTEM SHALL repeat semantic and identity matching inside the central transaction.
- REQ-10 | THE SYSTEM SHALL retry only the same immutable envelope within budget.

## Data Model

Local private decision/v1 records event and version, group, variants, evidence, counterarguments, outcome, reason, revisit condition, forecast, limits, trial reservation, actual effect and prior revision. Store long-lived decisions and permitted references under owner retention rules. Temporary extracts expire after review. Delete derived indexes on version change. Evidence expires after the dispute window or earlier mandatory deletion with an explicit coverage gap.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Proposed scripts/improvement_registry.py supports lookup, reserve_trial and decide. Keep proposals outside .ai/specs until numbering, recursive search and archive isolation pass. scripts/improvement_exchange.py accepts exchange/v1 containing only a random opaque ID, generalized example using approved enumerations and permitted group aggregates. Validate size, types, ranges, duplicate keys and reidentification risk on both ends. Treat incoming content as inert data. Bind the exact payload digest at intake to privately verified origin permissions and an independent-source attestation held only by the recipient. Never infer replication from different transfer IDs or export local identifiers. Commit decision and receipt in the same transaction.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a different remedy for the same cause, when evaluated, then the existing group receives a variant and uncertain matches await manual review.
- [ ] AC-02 | REQ-02 | Invariant. Given a matching pending reservation or exhausted cap, when evaluated, then the new trial is withheld and the reason recorded.
- [ ] AC-03 | REQ-03 | Invariant. Given a reproduced problem with an ineffective remedy, when evaluated, then the problem and failed remedy remain searchable with a revisit condition.
- [ ] AC-04 | REQ-04 | Invariant. Given a repeated observation with unchanged evidence, when evaluated, then the decision and observation count remain unchanged.
- [ ] AC-05 | REQ-05 | Invariant. Given an independently replicated benefit preserving safeguards, when evaluated, then the draft contains applicability, alternatives, objections, reproduction, spread, cost, risks, criteria, rollback and evidence without reserving a working number.
- [ ] AC-06 | REQ-06 | Invariant. Given a rejected candidate and a separately accepted candidate, when evaluated, then only the accepted candidate enters the existing allocation path and a lost allocation reply triggers reconciliation.
- [ ] AC-07 | REQ-07 | Invariant. Given a follow-up window showing regression, when evaluated, then a linked revision records actual cost and an owner rollback decision request.
- [ ] AC-08 | REQ-08 | Invariant. Given an absent recipient grant, revoked consent or payload containing a path, raw prompt, code, log, personal data or secret, when evaluated, then nothing leaves the source.
- [ ] AC-09 | REQ-09 | Invariant. Given competing submissions for one cause from two sources, when evaluated, then one group contains both contributions and counts replication only when independence is attested. Unknown independence contributes no replication.
- [ ] AC-10 | REQ-10 | Invariant. Given a lost reply after commit, when evaluated, then replay returns the stored receipt and changed bytes under the same ID are quarantined.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10

## Risks

High impact even for rare disclosure. Deny unknown fields and rare identifying combinations. Bound active groups, experiment spend and retry counts by prior owner policy.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Disable sending and intake independently and preserve local decisions and pending receipts | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
