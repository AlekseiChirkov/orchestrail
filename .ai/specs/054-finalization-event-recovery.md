---
status: done
completed_task: 054-finalization-event-recovery
completed_at: 2026-12-30
---
# Recoverable events for completed finalizations

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O5 of revision R2. Provide one recoverable local observation per successful finalization without delaying delivery or claiming premature success.

## Context & Problem

`scripts/phase-finalize.py:721–741,1011–1021` separates completion and response. `scripts/delivery_closure.py:74–106` verifies finish evidence. `scripts/delivery_controller.py:226–269,527–547` distinguishes finalization from closure. `scripts/delivery_cleanup.py:400–420` retains evidence after workspace cleanup. No durable review handoff exists in these paths.

## Goal

Provide one recoverable local observation per successful finalization without delaying delivery or claiming premature success.

## Scope

First implement idempotent registration and reconciliation. Then add optional notifications outside the critical path in workflows/finalization.md and workflows/deliver-spec.md.

Start with the binding from [050](completed/050-delivery-cost-report.md). Publish verified events for [055](055-independent-retrospective-review.md). Recheck worktree cleanup and stacked-merge regressions before enabling notifications.

Delivery order — Verify closure proofs, implement durable registration, exercise leased consumption, then add optional signals and recovery after workspace cleanup.

Build prerequisites — 050.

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

- REQ-10 | IF finish proof is incomplete, THEN THE SYSTEM SHALL keep the candidate unresolved.
- REQ-11 | WHEN proof changes during a lease, THE SYSTEM SHALL reject acknowledgement of the superseded version.
- REQ-12 | WHEN a superseded proof is delivered again, THE SYSTEM SHALL preserve the latest verified state.

- REQ-13 | WHEN an assignment outlives its heartbeat, THE SYSTEM SHALL route incomplete evidence separately from finish events.
- REQ-14 | WHEN a later verified closure arrives, THE SYSTEM SHALL link prior triage without copying its expenses.
- REQ-15 | WHEN a final notification is lost, THE SYSTEM SHALL recover closure only from verified durable evidence.

## Data Model

Private project-wide registry outside Git and the log store. Unique (project ID, stable task ID, generation) determines event ID. Keep spec, mode, finish revision (exact journal file digest preserved across relocation), proof references, delivery and parent status, version, pending/leased/done state, lease token, expiry and result reference. Retain evidence beyond the reconciliation and dispute windows. Migrate only after verifying all keys against the original snapshot.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, event versions and generations are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

Use the delivery/v1 key from 050. Derive neither project identity nor task identity from a checkout path. The owner maps known worktrees to a common project and preserves alias history across relocation. Each accepted proof references immutable bytes and a verified task identity. Lease expiry uses a stored UTC instant. Unknown clock validity suspends reassignment until reconciliation.

## Contracts & Interfaces

Proposed scripts/retro_events.py register, reconcile, claim and acknowledge with transactional uniqueness. scripts/retro_closure.py validates standalone and managed evidence. A nonblocking hint carries a local pointer only. A verified strict extension of the accepted proof set supersedes a leased or done version with a pending successor. An equal or older subset is a no-op, even after acknowledgement. Incomparable or contradictory evidence requires reconciliation without overwriting the current version. Order by verified proof inclusion, never arrival time. Claim pending work with a fresh lease token. Only a matching acknowledgement marks it done. On expiry recover an exact persisted result for that version or return it to pending after checking outstanding effects. Reconcile at observer startup and the owner-configured interval against the authorized list of durable closure proofs, including relocated evidence. Return verified, provisional or unresolved with cause.

Proposed register(proof) returns the canonical event and version under a unique project/task/generation constraint. claim(event, version) atomically changes pending to leased. acknowledge(event, version, token, result_ref) checks the stored result digest and active token before marking done. Reject stale tokens without mutation. reconcile(proofs) reports gaps and replays only verified input. In managed mode only the parent emits a hint after saving the finalization receipt. Publication updates the same event. Standalone mode signals after verified finish. Without retention or permission keep manual review available. The owner starts every pass with `scripts/retro_observer.py reconcile`. The configured interval only states the intention, and nothing starts a pass by itself. Exit 0 means a complete pass or an accepted operation, 1 visible gaps or a refused operation. The hint is `scripts/retro_hint.py`, which never changes the output or the exit code of a finish. Both are described in `docs/FINALIZATION-EVENTS.md`.

### Continuous improvement boundary

Add a separate sweep in scripts/delivery_closure.py over authorized assignment metadata only. On an idle wake compare durable producer watermarks with expected phases. Advance the local cursor only after persisting the review key (result_id, attempt, signal revision, kind). Scope the key by project. Use (writer epoch, sequence) for signal revision and phase plus outcome code for kind. For absent heartbeat signals use the reserved synthetic revision (timeout, assignment revision), attempt from inventory or the reserved unstarted marker, and kind expired. Mark expired liveness as interrupted-unconfirmed under the configured deadline. Route negative and late operational signals to provisional triage. Correlate subsequent verified finish by result_id. Keep finish evidence and signal cursors separate.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

At reconciliation compare the independent assignment roster against both signal cursors and the separate inventory of authorized closure proofs. Keep missing final signals visible even after proof recovery. A timeout alone never advances a terminal cursor. Link corrections by result and proof revision to 050 without minting expenses.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-01–08 distinguish the completion marker, journal digest and trusted finish response. A crash after journal persistence but before a trusted response leaves an unresolved candidate. Never synthesize the response. A failed publication leaves managed delivery provisional. Abandonment is terminal without delivery success. Expiry does not authorize repeating an experiment whose outcome is uncertain.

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

- [ ] AC-10 | REQ-10 | Invariant. Given a complete marker and a journal without a trusted response, when reconciling, then no event is leased and the gap remains visible.
- [ ] AC-11 | REQ-11 | Invariant. Given a leased event and later publication evidence, when the old token is submitted, then the successor remains pending under the original event ID.
- [ ] AC-12 | REQ-12 | Invariant. Given an acknowledged terminal event and a replay of its earlier provisional proof, when reconciled, then the terminal version remains done and no new review is queued.

- [ ] AC-13 | REQ-13 | Invariant. Given a lost session and no archive, when swept twice past expiry, then one provisional triage item exists and no finish is emitted. Sequence one in a new epoch creates a distinct signal while replay in the same epoch does not.
- [ ] AC-14 | REQ-14 | Invariant. Given an interrupted assignment later finalized, when the cursor is replayed, then one linked finish survives and prior expense IDs are unchanged.
- [ ] AC-15 | REQ-15 | Invariant. Given a dropped final event and expired heartbeat, when swept twice without proof and twice after a valid finish appears, then the first sweeps record one interruption and zero finishes, the later sweeps recover one finish, and the signal gap and original expenses remain visible.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09

REQ-10 → AC-10 · REQ-11 → AC-11 · REQ-12 → AC-12

REQ-13 → AC-13 · REQ-14 → AC-14

REQ-15 → AC-15

## Risks

High impact on coverage, particularly after cleanup. A lost hint is recoverable only while trusted evidence survives. Disable automatic registration when that retention cannot be established.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Delivery guarantee | Resolved: allow repeated delivery with one durable result per event version. Surviving proof is a prerequisite for recovery. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Prefer recovery scans over relying on transient completion hooks. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Stop the observer and hints, preserve the queue and return to manual binding | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

## Clarifications

N/A — the owner authorized specification publication only. Operational approvals remain separate.

### Session 2026-12-29

The owner requested another readiness review of every active specification. No new operating permissions were requested or granted.

### Session 2026-12-29 — Continuous improvement

The owner requested a design only. The new boundary governs optional automation and leaves the original manual route available. No operational grant follows.

### Session 2026-12-29 — Risk review

The owner requested independent critique and correction of the [residual risks](../../docs/analysis/2026-12-29-improvement-risk-review.md). Use deterministic fixtures for development. Operational thresholds and permissions require separate approval.

## Open Questions

None.

## Notes

Baseline `58f467d8`. Exercise the verification boundary at `scripts/delivery_closure.py:74–106` with a missing response and with a changed journal digest. Test competing observers and interruption before and after acknowledgement. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Change Log

- 2026-12-30 — Reconciled 15 criteria with the contract check of task 054-finalization-event-recovery. All are met. One implemented-differently delta: no timer or startup hook starts a reconciliation, the owner does, added under Contracts & Interfaces. Source: Solution Design of the task and the guide. No requirement or criterion changed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers finish and incident reconciliation.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 15 numbered requirements specify observable SHALL behavior.
4. PASS — All 15 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, a recovered finish does not erase an observed gap.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover durable closure within the existing feature boundary.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
