# Research budgets and lifecycle control

## Source

English rendering of the Russian owner brief on autonomous continuous improvement, 2026-12-29. Design only. Limit total self-improvement work and stop unproductive research while preserving user capacity and independent safety monitoring.

## Context & Problem

`scripts/decomposition_engine.py:898–916` counts work but excludes direct cost and tokens. `scripts/usage_telemetry_outcomes.py:164–193` computes result prices. Neither reserves capacity across competing studies.

## Goal

Limit total self-improvement work and stop unproductive research while preserving user capacity and independent safety monitoring.

## Scope

After 057 and the 058 protocol implement transactional reservations, bounded idle scheduling, outcome accounting and periodic consolidation. Connect optional consumers only after their own gates.

## Out of Scope

No new telemetry reader, mandatory background service, unbounded descendants, change of testing methodology or production spend authorization.

## Actors & Roles

Owner sets budgets and pause policy. One trusted 057 writer per overlapping resource domain admits research. An independent monitor has reserved safety capacity. User tasks have priority over research.

## Terminology

A root is an original operational assignment. Depth counts improvement generations, including descendants of review jobs. A trial fingerprint identifies an experiment independently of retries.

## Requirements

- REQ-01 | WHEN research requests capacity, THE SYSTEM SHALL reserve all dimensions atomically.
- REQ-02 | IF ancestry exceeds policy, THEN THE SYSTEM SHALL defer the descendant.
- REQ-03 | WHEN a user task arrives, THE SYSTEM SHALL yield research capacity.
- REQ-04 | WHEN a trial repeats, THE SYSTEM SHALL reconcile its fingerprint before funding.
- REQ-05 | WHEN expected marginal benefit no longer covers cost, THE SYSTEM SHALL end discretionary study.
- REQ-06 | IF portfolio losses persist, THEN THE SYSTEM SHALL pause discretionary dispatch.
- REQ-07 | WHEN expenses settle, THE SYSTEM SHALL reconcile by unique expense ID.
- REQ-08 | WHILE research is paused, THE SYSTEM SHALL retain bounded deferred work.
- REQ-09 | WHEN settling research, THE SYSTEM SHALL enforce independent lifetime loss and payback stops at both scopes.
- REQ-10 | WHEN reserving capacity, THE SYSTEM SHALL account for outstanding exposure and revised benefits across windows.
- REQ-11 | WHEN user demand arrives, THE SYSTEM SHALL enforce the approved yield bound independently of worker responsiveness.
- REQ-12 | WHEN reporting contention, THE SYSTEM SHALL retain the delay distribution for small cohorts.
- REQ-13 | WHEN a queue entry expires during a pause, THE SYSTEM SHALL preserve its original age and prevent dispatch.
- REQ-14 | WHEN a reservation settles partially, THE SYSTEM SHALL deduct each verified charge from outstanding exposure exactly once.

## Data Model

budget/v1 stores domain, epoch, time window, project sublimits, root set, depth, parent, candidate revision, trial fingerprint, grant, expiry, lease generation, reserved and actual resource vectors, cost IDs and disposition. States are queued, reserved, running, suspended, settled, declined or unresolved. Use integer base units per dimension for tokens, money by currency, tool time, human time, bytes and concurrency slots. No conversion of subscription units into bills. One writer or preallocated disjoint child envelopes whose sum cannot exceed the parent. Uncoordinated domains sharing capacity must stay disabled.

## Contracts & Interfaces

Extend proposed scripts/improvement_registry.py with reserve, settle and pause. Add scripts/research_tick.py as an optional local entry point invoked at owner-configured idle intervals by a separately provisioned scheduler. Each wake checks the stop switch, reconciles prior intents, sweeps bounded 054 cursors, consolidates due groups and claims up to the configured batch and slot limits. No inline task waits. Yield at the next safe checkpoint on user arrival. Permit only interruptible research or isolated spare capacity with hard ceilings. On pause prevent new claims and renewals. Resume after revalidation. Recovery, incident records, monitoring and rollback have separate bounded capacity and grants.

reserve(fingerprint, lineage, upper bound, epoch) atomically checks spent + outstanding + request ≤ limit in every applicable global, project, root and window dimension. Include all unfinished holds across rollover. At equality no further positive spend fits. Missing caps, authority, reliable clock or finite upper bound denies. Use the stable 055 trial ID (hypothesis, cohort, variants and criterion digests in that order). Bind its fingerprint to canonical 057 cause and remedy, frozen protocol and effective versions. Evidence revisions link to the same identity. Reconcile all predecessor holds including imported manual IDs before any new funding even if the protocol changes. Missing mappings block. Replicates occupy allocated slots within one plan. Preserve rejected fingerprints until material new evidence. Use maximum parent depth plus one on derived improvement, union roots and enforce every ancestor cap. Charge actual spend once globally by expense ID. Ancestor limits constrain the same charge without adding it again. Reject cycles, unknown lineage and depth above cap. Completion of research updates its forecast first. New findings enter deferred consolidation only.

settle(intent, receipts) debits actuals and releases verified remainder once. Lost outcomes hold the full reservation. Unexpected excess records debt and freezes expansion. Include collection, storage, processing, lookup, analysis, critics, experimenters, controls, drafting, implementation, verification, release, maintenance, reversal, context and human time. Separate investment from recurring overhead per 058. Report both research share of same-basis spend and full cost per accepted result. At admission and each funded checkpoint require conservative remaining gross benefit above remaining cost plus reserve. For unknown benefit allow only an explicitly capped exploratory tranche with a fixed deadline and no automatic renewal. Close on futility, expiry or exhausted cap. At each configured portfolio window suspend new discretionary work after the configured number of consecutive complete nonpositive net windows. Missing windows hold expansion. Record negative evidence, revisit condition and alternative reductions. Never restart merely because a new budget window opened.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Before unattended research freeze lifetime loss ceilings and UTC payback deadlines separately for each cohort and the portfolio on a verified basis. Preserve ledger identity through restart, rollover, renaming and scope changes. Reconcile predecessor obligations before splitting or combining cohorts. Recompute cumulative net under 058 at reservation, renewal, settlement, deadline and linked correction. Credit only verified realized benefits once and include losses, investment and actual safety costs. Keep unresolved exposure at its remaining reserved upper bound outside posted net.

Atomically deny requests if cumulative net less outstanding and proposed costs would fall below the negative ceiling at either scope. At the ceiling block additional loss exposure. Pause immediately on breach or at the deadline without verified positive cumulative net, independently of consecutive window results. Missing controls hold discretionary admission. A late correction supersedes its prior benefit and can trigger a pause. Never reset an existing stop through a new window.

Require independent enforcement of user priority and an owner-set yield deadline. Block claims and renewals on user arrival. Yield at a safe checkpoint or require the independent monitor to fence the worker by the yield deadline even if no checkpoint occurs. Reject post-fence effects, retain holds and reconcile uncertain submissions. Deny work if independent fencing cannot be guaranteed. Isolate potentially hung work in hard-capped spare capacity before starting it or deny it. On expiry fence the worker and reconcile its effects and holds. Preserve separately authorized monitoring, critical escalation and reversal capacity. Record arrival-to-service and arrival-to-yield durations, queue age at expiry, occupancy and research share by resource, full overhead per acceptance, missed critical signals and actual net. Report count, nearest-rank p95 and worst delay with the full ordered distribution for small samples under the frozen reporting rule. Missing observations stay unknown.

Cumulative net uses posted actuals only. Keep outstanding reservations separate. On partial settlement atomically debit the verified expense and reduce its outstanding upper bound by that same amount. Retain the unresolved remainder. For payback require positive net after deducting all unresolved exposure. Missing proof cannot release a hold.

Store immutable enqueue time and expiry in UTC. Pauses, restarts and duplicate notices do not reset age or extend expiry. Check expiry before claim and renewal, recording age at expiry as expiry minus enqueue time. If processing resumes after expiry, keep the entry expired and reconcile any prior effects before releasing holds.

## Non-Functional Requirements

Replay the same ordered fixtures with a frozen clock and policy. Require identical outcomes and expense references, zero live calls, zero writes to legacy inputs and no additional committed effect on duplicate delivery. Measure processing time, bytes and occupancy against the configured caps. Missing limits disable automation.

## Edge Cases & Failure Modes

Apply REQ-01 at entry and resume. Reject empty, malformed or unauthorized requests without disclosing stored state. A busy writer defers without spinning. Persist intent before external effects and verify postconditions on restart. An unknown effect holds its reservation and blocks overlap. A stale writer cannot commit after lease replacement. Record a private incident on conflicting evidence.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given limit 10, spent 3 and two concurrent requests for 5, when admitted, then only one succeeds and pending spend survives rollover.
- [ ] AC-02 | REQ-02 | Invariant. Given cap one and a level-one improvement producing another improvement, when finalized, then only outcome evaluation runs and no child starts.
- [ ] AC-03 | REQ-03 | Invariant. Given queued studies and a running interruptible study, when user work appears, then claims stop and the study yields at the next safe checkpoint.
- [ ] AC-04 | REQ-04 | Invariant. Given an unresolved reservation and expired lease, when another worker wakes, then no duplicate spend is admitted even with a new evidence revision for the same imported trial.
- [ ] AC-05 | REQ-05 | Invariant. Given remaining benefit 4 and remaining cost plus reserve 4, when reviewed, then the study closes with a negative decision and no new trial.
- [ ] AC-06 | REQ-06 | Invariant. Given a two-window threshold and complete net effects of zero and minus one, when the second closes, then new reservations stop and authorized rollback remains available.
- [ ] AC-07 | REQ-07 | Invariant. Given one shared charge of 3 under two roots and repeated settlement, when totaled, then global spend rises by 3 and both ancestor limits reflect that charge.
- [ ] AC-08 | REQ-08 | Invariant. Given excess observations and a pause, when the queue fills, then coverage loss is explicit and no user task waits.
- [ ] AC-09 | REQ-09 | Invariant. Given a loss ceiling of 18 and settled changes −10 and +1, when another 10 is requested, then admission is denied. If a late correction instead debits 10, cumulative loss 19 pauses work despite no consecutive losses. A later credit leaving loss 18 permits no additional loss exposure. At the payback deadline net zero also pauses work.
- [ ] AC-10 | REQ-10 | Invariant. Given net −6, ceiling 10 and an unresolved hold of 3 after rollover, when another 2 is requested, then admission is denied. A late correction removing 5 of previously credited benefit triggers a pause even after restart.
- [ ] AC-11 | REQ-11 | Invariant. Given a hung tool without hard isolation, when qualifying the workload, then admission fails. With isolated capacity, user arrival during a duplicate burst and no subsequent checkpoint, new claims stop, the monitor fences the worker by the approved deadline, post-fence submissions and renewals fail, critical escalation remains available and outstanding holds survive.
- [ ] AC-12 | REQ-12 | Invariant. Given a configured small cohort with queue delays of 1, 2 and 9 seconds, when reported, then count is 3, p95 and worst are 9 seconds, all three observations remain visible and unavailable yield time stays unknown.
- [ ] AC-13 | REQ-13 | Invariant. Given a queue lifetime of 10 seconds and a pause from second 3 through second 12 after enqueue, when resumed, then the item is expired, recorded age at expiry is 10 seconds and no claim runs.
- [ ] AC-14 | REQ-14 | Invariant. Given posted net zero and a hold of 8, when a charge of 3 is posted twice under one ID, then posted net is −3, outstanding exposure is 5 and projected net is −8.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08

REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11 · REQ-12 → AC-12

REQ-13 → AC-13 · REQ-14 → AC-14

## Risks

Recursive work can starve delivery. Unknown utilization closes admission and dedicated safety capacity remains isolated.

## Assumptions

- A-01 | Activation | Resolved: offline fixtures first, owner provisioning separately | Source: owner brief §22 | Reversible: yes
- A-02 | Design | Resolved: Use bounded local wakes and atomic reservations instead of a perpetual improvement loop. | Source: provisional ADR-0070 | Reversible: yes

## Decisions

D-01 | Pause dispatch, preserve outstanding holds and finish authorized reconciliation only | Overrides: none | Rollback: retain evidence for reconciliation.

## Clarifications

### Session 2026-12-29

No operating authority was granted. All live paths are conditional on explicit future approval.

### Session 2026-12-29 — Risk review

The owner requested independent critique and correction of the [residual risks](../../docs/analysis/2026-12-29-improvement-risk-review.md). Use deterministic fixtures for development. Operational thresholds and permissions require separate approval.

## Open Questions

None.

## Notes

Baseline `58f467d8`. Exercise local fakes first, record the failing case, passing evidence and disabled-mode comparison. Do not touch the testing-method reserve or require production data.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers portfolio admission and settlement.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 14 numbered requirements specify observable SHALL behavior.
4. PASS — All 14 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, losses and user priority constrain new work.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover research limits within the existing feature boundary.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.
