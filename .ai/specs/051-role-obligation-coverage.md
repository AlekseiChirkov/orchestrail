# Role and phase obligation coverage

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O2 of revision R2. Make missing obligations visible before an action and missing evidence visible before its acceptance.

## Context & Problem

`rules/contract-loads.md:37–60` defines conditional loading and full-skill handling. `scripts/measure-context.py:1962–2065` checks a baseline obligation map. This does not prove which source each participant consulted at a decision.

## Goal

Make missing obligations visible before an action and missing evidence visible before its acceptance.

## Scope

Derive ownership from declarations and references, then reconcile reading receipts and independent evidence across research, specification, planning, tests, implementation, review, repair, closure and memory updates.

Build both routes independently. Use [050](050-delivery-cost-report.md) for costs and pass the verified coverage map to [052](052-targeted-context-requests.md) and [053](053-verified-resume-and-reuse.md).

## Out of Scope

No copied rule bodies, automatic shortening of mandatory inputs, replacement of independent review or project-wide content index.

## Actors & Roles

The rule maintainer owns canonical text. The coordinator assembles the map. The reviewer derives expected obligations from original requirements before seeing the author’s list.

## Terminology

An obligation is a criterion, invariant or scope restriction. Coverage requires both a current source receipt and applicable outcome evidence. A section identifies the governing passage within a loaded skill.

## Requirements

- REQ-01 | THE SYSTEM SHALL resolve a unique canonical source for each obligation.
- REQ-02 | THE SYSTEM SHALL load conditional material whenever the condition is unknown.
- REQ-03 | THE SYSTEM SHALL expand reading on interface or scope change.
- REQ-04 | THE SYSTEM SHALL cover the documentation route independently.
- REQ-05 | THE SYSTEM SHALL verify phase-specific inputs before every action.
- REQ-06 | THE SYSTEM SHALL reconcile independently derived obligations against evidence.
- REQ-07 | THE SYSTEM SHALL recheck affected dependencies during repair and closure.
- REQ-08 | THE SYSTEM SHALL distinguish actual transmission from static size.

## Data Model

Key (project, task, attempt, role, phase, epoch, obligation) maps to owner path, heading chain, condition and evaluated value, interface IDs, dependencies, source digest, receipt reference, check and evidence references. Store dynamic results separately from reusable context. Rebuild derived maps after source changes.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Extend the existing measure-context.py obligations interface with a local coverage operation. Inputs are the frozen declarations, task requirements and separately prepared receipts and review list. Return covered, missing, conflicting and stale IDs with source references. Missing required sources stop the dependent action. Legacy clients retain full loading.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given conflicting owners for one rule, when evaluated, then the map rejects both until reconciled.
- [ ] AC-02 | REQ-02 | Invariant. Given an unavailable policy feature, when evaluated, then the target is included and its effective condition recorded.
- [ ] AC-03 | REQ-03 | Invariant. Given a code change affecting an adjacent consumer with a previously unseen restriction, when evaluated, then the consumer contract and restriction appear before implementation.
- [ ] AC-04 | REQ-04 | Invariant. Given a changed command example that now promises new behavior, when evaluated, then the page, parser, help, generated pages, links and affected implementation enter review.
- [ ] AC-05 | REQ-05 | Invariant. Given a missing testing receipt after planning, when evaluated, then implementation cannot proceed on the planning receipt alone.
- [ ] AC-06 | REQ-06 | Invariant. Given a reviewer finding an omitted requirement or renamed heading, when evaluated, then acceptance stops until the source is resolved and the evidence is supplied.
- [ ] AC-07 | REQ-07 | Invariant. Given an updated source after a finding, when evaluated, then reproduction, all reuse sites, integrated revision, memory and required publication proof are rechecked.
- [ ] AC-08 | REQ-08 | Invariant. Given the same unchanged fragment delivered twice, when evaluated, then both deliveries and the repeat are reported when observed, otherwise the counts are unknown.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08

## Risks

High impact, plausible after a heading rename. Detect broken references with a neighboring prohibition fixture and a second independent coverage list.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Disable the map and load the full required sources. Discard derived indexes after invalidation | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
