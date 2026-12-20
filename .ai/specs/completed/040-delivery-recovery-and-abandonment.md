# Delivery recovery and abandonment

## Source

Owner request, translated from Russian, 2026-12-17: On starting a delivery, identify a previous unfinished delivery, reconcile it against Git, pull requests and relocated specifications, and resume finalization and closure when evidence suffices. Offer explicit abandonment with a reason and owner confirmation when recovery is impossible. Preserve the journal, do not mark abandoned work complete, retain the block for uncertain external effects, and continue the requested delivery when safe.

## Context & Problem

The delivery guard stops on unresolved competing effects and requires reconciliation on resume (workflows/deliver-spec.md:35-38). The common-directory writer lease refuses another delivery with an outstanding intent or pending provider effect (scripts/delivery_state.py:467, scripts/delivery_state.py:489-491). Resume binds the original identity and accepts only a verified current path (scripts/delivery_state.py:389). Delivery completion requires integrated changes, finalization and verified closure (workflows/deliver-spec.md:92, workflows/deliver-spec.md:116-117). An externally merged delivery with an obsolete intent can therefore block unrelated work indefinitely.

## Goal

Make an interrupted delivery diagnosable and recoverable at the next delivery invocation while preserving evidence, preventing duplicate external effects and keeping abandonment distinct from successful delivery.

## Scope

Preflight discovery, evidence-based reconciliation, recovery after external integration or branch removal, explicitly authorized abandonment, and safe continuation of the initially requested delivery. Include existing records and interrupted recovery.

## Out of Scope

Automatically changing repository merge policies, bypassing provider protection, deleting or rewriting history, resolving ambiguous external effects by assertion, or implementing the feature in this specification.

## Actors & Roles

The owner requests delivery and explicitly confirms abandonment. The delivery controller inspects evidence and performs authorized recovery while holding the common-directory writer lease. The Git provider supplies authoritative PR and target observations.

## Terminology

A delivery record is the persistent controller state for one bound specification and target. An intent is a recorded operation that has not been reconciled. A pending provider effect is a provider operation with an unresolved outcome. Recovery reconciles evidence and continues the original delivery. Abandonment is an audited terminal disposition, not successful completion.

## Requirements

- REQ-01: WHEN preflight detects an unresolved delivery, including one with only pending provider effects, THE SYSTEM SHALL identify its specification, target, stage, outstanding intent and pending provider effects to the owner.
- REQ-02: WHEN recovery is selected, THE SYSTEM SHALL hold exclusive common-directory ownership and reconcile the original record using authoritative repository, PR, commit, specification and task evidence.
- REQ-03: WHEN evidence proves externally integrated changes match the original delivery and the recorded specification or task has moved, THE SYSTEM SHALL bind the verified current paths to the original identity and resume applicable finalization and closure gates.
- REQ-04: WHEN a recorded branch is absent, THE SYSTEM SHALL permit finalization only if independent Git and provider evidence proves the original changes were integrated and all remaining finalization obligations are satisfied.
- REQ-05: IF evidence is missing, contradictory, unavailable or cannot establish the outcome of an external operation, THEN THE SYSTEM SHALL retain the block on recovery and report the specific missing evidence and next recovery action; abandonment remains available only when REQ-08 is satisfied.
- REQ-06: WHEN recovery cannot proceed and no provider effect remains uncertain, THE SYSTEM SHALL offer abandonment of the identified delivery with a nonempty reason and explicit owner confirmation for that exact record.
- REQ-07: WHEN abandonment is confirmed, THE SYSTEM SHALL persist an auditable terminal abandonment record containing the original identity, reason, confirmation, timestamp and evidence disposition without marking finalization or delivery complete.
- REQ-08: WHEN an unresolved provider effect exists, THE SYSTEM SHALL prohibit abandonment and subsequent overlapping delivery mutations until authoritative reconciliation establishes its outcome.
- REQ-09: WHEN recovery completes or a delivery is safely abandoned, THE SYSTEM SHALL recheck all records and the requested delivery's original preflight before automatically continuing that invocation.
- REQ-10: WHEN recovery or abandonment is interrupted or repeated, THE SYSTEM SHALL resume idempotently from persisted evidence without duplicating an external effect or erasing previous records.
- REQ-11: IF a record is malformed, its identity is ambiguous, or ownership cannot be acquired, THEN THE SYSTEM SHALL refuse mutations and report the blocker.

## Data Model

Existing records contain identity, stage, intent, receipts and pending provider effects (scripts/delivery_state.py:496). Add a versioned terminal abandonment disposition with original identity and record digest (strings), nonempty reason (string), UTC timestamp (RFC 3339 string), exact-record owner confirmation (a receipt bound to that digest and reason), and evidence disposition (a list of evidence references and unresolved non-provider gaps). Preserve existing fields and history. Legacy records remain readable; migration must be atomic and restartable. Recovery evidence identifies current paths, PR identities, observed heads, merge commits and target ancestry without replacing original audit identity. An abandoned record is terminal for its original delivery; its preserved intent ceases to exclude other runs only after REQ-08 is satisfied and the terminal disposition is durable. A subsequent run of the same specification requires a new explicit owner invocation and a distinct run identity; it must not overwrite or resume the abandoned record.

## Contracts & Interfaces

The delivery entry point discovers blockers before binding a new run and reports recovery and abandonment choices. Recovery targets the exact persisted identity and keeps the user's requested target separately. A new delivery request alone does not authorize mutations for a different delivery: obtain live owner authorization explicitly identifying that prior record and authorizing its recovery, including scoped child handoffs, before acting. Update the delivery authority contract accordingly. Provide a recovery lease path that can inspect and reconcile the blocking record while excluding other writers; do not bypass the existing lock. Abandonment requires an explicit live owner confirmation and a nonempty reason, never a journal assertion alone. Success reports the resulting disposition and continuation; failures report the identity, unmet evidence and next action. For reconciliation, match repository ID, origin and base to the stored binding; match each recorded PR and head to authoritative provider data, verify its merge commit and ancestry in the target, and verify integrated content against the recorded changes. Establish moved paths using recorded archive receipts or Git history proving a content-preserving move from the bound original. Require attributable checkpoint and file/index evidence for interrupted child writes; if any evidence is unavailable, report the gap rather than infer success. A confirmation is bound to the record digest and reason. Before durable abandonment, a retry requires a new live confirmation; after durable abandonment, replay reports the existing disposition without a new confirmation or write. Concrete command syntax and receipt encoding are implementation choices; existing invocation and resume behavior remain compatible.

## Non-Functional Requirements

Safety: retain the existing exclusive writer lease and fail-closed provider reconciliation contract (rules/contract-delivery.md:22-24). Verify using concurrency and restart tests. Auditability: persisted evidence survives restart and records no credentials; verify by inspecting test records. Availability and performance: no new numeric targets are specified; provider outages must produce a recoverable blocker.

## Edge Cases & Failure Modes

- Multiple blockers: identify each and do not continue until each exclusion is resolved (REQ-01, REQ-09).
- Archived or moved specification: require unambiguous identity and path evidence (REQ-03, REQ-11).
- Deleted branch with unreachable commits or conflicting PR evidence: stop without finalization (REQ-04, REQ-05).
- Provider timeout, concurrent change or unknown merge outcome: retain exclusion, including against abandonment (REQ-05, REQ-08).
- Empty reason, cancellation or confirmation of another record: no abandonment (REQ-06, REQ-07).
- Crash at any persistence boundary, duplicate invocation or concurrent recovery: preserve evidence and serialize writes (REQ-02, REQ-10, REQ-11).
- No blocker: retain existing delivery behavior (REQ-09).

## Acceptance Criteria

- AC-01 (REQ-01): Given a legacy record with an intent or only pending provider effects, when another delivery starts, then its identity, target, stage, intent and provider-effect status are reported before mutation.
- AC-02 (REQ-02, REQ-03): Given authoritative matching merge evidence and verified relocated paths, when recovery runs under the lease, then it resumes the original finalization and closure gates with the original identity intact.
- AC-03 (REQ-04, REQ-05): Given a deleted recorded branch, when integration and all remaining obligations are independently proven, then the controller resumes finalization; when evidence is insufficient, it remains blocked and identifies the gap.
- AC-04 (REQ-06, REQ-07): Given recovery cannot proceed and no provider outcome is uncertain, when the owner confirms the exact record with a nonempty reason, then an auditable abandoned disposition persists and completion remains false; cancellation, empty reason or mismatched confirmation changes nothing.
- AC-05 (REQ-05, REQ-08): Given an unknown provider outcome or unavailable evidence needed to establish a provider outcome, when recovery or abandonment is attempted, then no later overlapping mutation occurs and the record remains blocked.
- AC-06 (REQ-09): Given recovery completes or safe abandonment succeeds, when no other blocker remains, then the original requested delivery repeats preflight and continues; another blocker or failed preflight prevents it.
- AC-07 (REQ-10, REQ-11): Given an interruption, replay, concurrent lease holder, malformed record or ambiguous identity, when recovery is retried, then persisted evidence is preserved, no external operation is duplicated, and unsafe mutations are refused. A crash before durable abandonment requires fresh owner confirmation; a retry after it returns the same disposition without a new write.

- AC-08 (REQ-05, REQ-06): Given all provider effects are resolved but non-provider evidence required for recovery is unavailable, when the owner confirms abandonment of the exact record with a nonempty reason, then the abandoned disposition persists.

## Traceability

REQ-01 → AC-01; REQ-02 → AC-02; REQ-03 → AC-02; REQ-04 → AC-03; REQ-05 → AC-03, AC-05, AC-08; REQ-06 → AC-04, AC-08; REQ-07 → AC-04; REQ-08 → AC-05; REQ-09 → AC-06; REQ-10 → AC-07; REQ-11 → AC-07.

## Risks

False reconciliation could lose unintegrated work (high impact; mitigate with independent authoritative evidence). Permanent exclusion could impair delivery (medium impact; provide explicit audited abandonment after effect reconciliation). Provider retention or outages can prevent proof (medium impact; report a recoverable blocker).

## Assumptions

- A-01 | Recovery scope | Resolved: preserve existing integration and finalization gates while adding evidence-based recovery | Source: owner request and rules/contract-delivery.md | Reversible: no.
- A-02 | Interface spelling | Resolved: choose command syntax during design while retaining existing entry points | Source: smallest reversible choice | Reversible: yes.
- A-03 | Multiple blockers | Resolved: process all blockers under the same fail-closed rule | Source: common-directory exclusion | Reversible: yes.

## Decisions

N/A — the owner accepted the recovery and abandonment behavior in the request.

## Clarifications

N/A — no additional clarification was required.

## Open Questions

None.

## Notes

Implementation must cover existing records and the scenario of manual PR integration followed by branch deletion and specification archival. A receipt alone is not authority to perform a new owner action. Review related finalization and delivery contracts and update documentation and tests together.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — goal states the outcome.
2. PASS — exclusions are explicit.
3. PASS — requirements have stable identifiers and observable behaviors.
4. PASS — requirements and criteria trace both ways.
5. PASS — criteria are observable; AC-03 combines two cases (minor review finding).
6. PASS — safety and auditability reference verifiable checks; numeric targets are not specified.
7. PASS — record fields and interface outcomes are defined.
8. PASS — failure, retry, concurrency and boundary cases are covered.
9. PASS — assumptions resolve the identified gaps.
10. PASS — no blocker remains.
11. PASS — existing-code claims cite source locations.
12. PASS — terms distinguish recovery, intent and abandonment.
13. PASS — scope is bounded to delivery recovery and abandonment.
14. PASS — Review: 3 rounds, score 98/100, critic: sub-agent, open: F-08 (minor; AC-03 combines two outcomes).
