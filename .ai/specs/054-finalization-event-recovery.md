# Recoverable events for completed finalizations

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O5 of revision R2. Provide one recoverable local observation per successful finalization without delaying delivery or claiming premature success.

## Context & Problem

`scripts/phase-finalize.py:721–741,1011–1021` separates completion and response. `scripts/delivery_closure.py:74–106` verifies finish evidence. `scripts/delivery_controller.py:226–269,527–547` distinguishes finalization from closure. `scripts/delivery_cleanup.py:400–420` retains evidence after workspace cleanup. No durable review handoff exists in these paths.

## Goal

Provide one recoverable local observation per successful finalization without delaying delivery or claiming premature success.

## Scope

First implement idempotent registration and reconciliation. Then add optional notifications outside the critical path in workflows/finalization.md and workflows/deliver-spec.md.

Start with the binding from [050](050-delivery-cost-report.md). Publish verified events for [055](055-independent-retrospective-review.md). Recheck worktree cleanup and stacked-merge regressions before enabling notifications.

## Out of Scope

No writes inside phase-finalize.py, run-log access, archive changes, deployment claims, or automatic replay of finalization.

## Actors & Roles

The owner maps project and task identities across worktrees. A single local observer validates retained evidence, registers events and leases work. A consumer acknowledges only durable results.

## Terminology

Generation denotes a verified closure following initial completion or proven reopening. A changed path, journal revision or publication status is an update to the same event.

## Requirements

- REQ-01 | THE SYSTEM SHALL register standalone completion only after verified finish.
- REQ-02 | THE SYSTEM SHALL ignore dry runs and incomplete archives.
- REQ-03 | THE SYSTEM SHALL bind managed finalization to the accepted parent receipt.
- REQ-04 | THE SYSTEM SHALL confirm delivery only from a complete terminal report and all stage receipts.
- REQ-05 | THE SYSTEM SHALL serialize competing registrations.
- REQ-06 | THE SYSTEM SHALL reconcile missing notifications without manufacturing finish evidence.
- REQ-07 | THE SYSTEM SHALL acknowledge only the matching leased version after result persistence.
- REQ-08 | THE SYSTEM SHALL advance generation only on a verified reopening followed by a new finish.
- REQ-09 | THE SYSTEM SHALL isolate observer failure.

## Data Model

Private project-wide registry outside Git and the log store. Unique (project ID, stable task ID, generation) determines event ID. Keep spec, mode, finish revision (exact journal file digest preserved across relocation), proof references, delivery and parent status, version, pending/leased/done state, lease token, expiry and result reference. Retain evidence beyond the reconciliation and dispute windows. Migrate only after verifying all keys against the original snapshot.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, event versions and generations are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Proposed scripts/retro_events.py register, reconcile, claim and acknowledge with transactional uniqueness. scripts/retro_closure.py validates standalone and managed evidence. A nonblocking hint carries a local pointer only. New proof supersedes a leased or done version with a pending successor. Claim pending work with a fresh lease token. Only a matching acknowledgement marks it done. On expiry recover an exact persisted result for that version or return it to pending after checking outstanding effects. Reconcile at observer startup and the owner-configured interval against the authorized list of durable closure proofs, including relocated evidence. Return verified, provisional or unresolved with cause.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a matching trusted complete result, stable validated journal and unique completion marker, when evaluated, then a single event becomes pending.
- [ ] AC-02 | REQ-02 | Invariant. Given a dry run, a tracked record alone or an archived task still in validation, when evaluated, then no event is created.
- [ ] AC-03 | REQ-03 | Invariant. Given a saved finalization receipt followed by interrupted publication, when evaluated, then the observation remains available with provisional delivery status.
- [ ] AC-04 | REQ-04 | Invariant. Given verified development, integration, finalization and published or verified-no-op closure with an open parent run, when evaluated, then delivery is complete but cost remains provisional.
- [ ] AC-05 | REQ-05 | Invariant. Given the same completion sent from two worktrees and again after relocation, when evaluated, then the registry returns the same event ID.
- [ ] AC-06 | REQ-06 | Invariant. Given a crash before registration and a retained trusted finish, when evaluated, then reconciliation restores the missing event while missing proofs remain unresolved.
- [ ] AC-07 | REQ-07 | Invariant. Given a crash after result storage before acknowledgement, when evaluated, then recovery reuses the saved result and a stale token cannot close a newer version.
- [ ] AC-08 | REQ-08 | Invariant. Given a late defect followed later by proven reopening and closure, when evaluated, then the defect updates the old observation and the later closure creates a distinct generation.
- [ ] AC-09 | REQ-09 | Invariant. Given a full disk, unavailable channel or locked queue, when evaluated, then the delivery result is identical to the disabled case without waiting for the observer.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09

## Risks

High impact on coverage, particularly after cleanup. A lost hint is recoverable only while trusted evidence survives. Disable automatic registration when that retention cannot be established.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Stop the observer and hints, preserve the queue and return to manual binding | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
