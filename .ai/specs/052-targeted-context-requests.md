# Targeted requests for supplemental context

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O3 of revision R2. Retrieve exact additional material on demand while preserving mandatory reading, access boundaries and independent judgment.

## Context & Problem

`rules/contract-context.md:8–13` governs packet consumption. `scripts/context-pack.py:1120–1188` evaluates packet validity. `scripts/measure-context.py:1701–1765` locates evidence and `rules/contract-output.md:16–30` preserves access to captured output. A reference alone cannot demonstrate current content at a later decision.

## Goal

Retrieve exact additional material on demand while preserving mandatory reading, access boundaries and independent judgment.

## Scope

Implement bounded section lookup first, then integrate validity checks at issue, role handoff, resume and decision.

Requires the coverage checks in [051](051-role-obligation-coverage.md) and measurement from [050](050-delivery-cost-report.md). Evaluate adoption through [058](058-workflow-economics-pilot.md).

## Out of Scope

No change to mandatory loads, complete fresh packet consumption or direct reading of modified files. No global index or additional access grants.

## Actors & Roles

Each role requests only authorized material. The coordinator validates freshness. An independent reviewer records an initial assessment before seeing hypotheses.

## Terminology

An epoch is a context validity generation. A continuation is bound to the original query, scope, epoch and content digest. A hit is an exact authorized match.

## Requirements

- REQ-01 | THE SYSTEM SHALL preserve the mandatory set for every reading strategy.
- REQ-02 | THE SYSTEM SHALL return exact excerpts with verifiable continuation.
- REQ-03 | THE SYSTEM SHALL invalidate stale receipts before use.
- REQ-04 | THE SYSTEM SHALL fall back to primary sources on uncertain relevance within verified authorized roots and fields.
- REQ-05 | THE SYSTEM SHALL stop dependent work on access denial.
- REQ-06 | THE SYSTEM SHALL preserve errors during output truncation.
- REQ-07 | THE SYSTEM SHALL isolate first assessments.
- REQ-08 | THE SYSTEM SHALL charge each actual retrieval.

## Data Model

Request key (role, root, path, heading chain, query, epoch, byte limit) includes allowed fields. Response records exact bytes or ranges, source revision, live content digest, dependencies and rule versions, match count, incomplete flag, errors and continuation. Assign a separate observation ID per actual transfer.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Add a supplemental evidence query to scripts/measure-context.py and reference it in workflows/context-pack.md. Return a complete or paged result, fallback with cause, or denied. Check actual working bytes and policy at each boundary. Preserve failure status and allow exact-range retrieval through the existing capture interface. Treat external text as data.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a fresh packet and a request for one optional section, when evaluated, then the full packet and required direct reads remain in the receipt set.
- [ ] AC-02 | REQ-02 | Invariant. Given an authorized result spanning several pages, when evaluated, then concatenated ranges reproduce the source bytes and count without gaps.
- [ ] AC-03 | REQ-03 | Invariant. Given a changed neighboring prohibition without a new commit or a changed epoch, when evaluated, then the previous continuation and affected receipts are rejected.
- [ ] AC-04 | REQ-04 | Invariant. Given an absent index, ambiguous heading or unknown dependency, when evaluated, then a direct search and full governing contract are required.
- [ ] AC-05 | REQ-05 | Invariant. Given unknown access or revoked permission between two pages, when evaluated, then no source bytes or metadata are returned.
- [ ] AC-06 | REQ-06 | Invariant. Given a failed command whose diagnostic lies outside the preview, when evaluated, then the failure remains visible and the authorized full range is retrievable.
- [ ] AC-07 | REQ-07 | Invariant. Given a handoff with author conclusions, when evaluated, then only facts, versions, links and open questions reach the reviewer until the first verdict is saved.
- [ ] AC-08 | REQ-08 | Invariant. Given a repeat query served from cache, when evaluated, then both transfers are recorded separately from any verified cache discount.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08

## Risks

High impact and plausible with dirty files. Require direct search outside any index and complete governing text on uncertainty.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Turn off targeted queries and use full reads. ORCHESTRAIL_CONTEXT_PACKETS=off remains available for full bootstrap | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
