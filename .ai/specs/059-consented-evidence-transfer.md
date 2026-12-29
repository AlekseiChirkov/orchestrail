# Consent-bound delivery of verified evidence

## Source

English rendering of the Russian owner brief on autonomous continuous improvement, 2026-12-29. Design only. Deliver verified observations and proposals to the designated Orchestrail registry automatically under revocable bilateral consent, preserving local-only operation.

## Context & Problem

`workflows/retro.md:44–145` selects retrospective inputs. The local log boundary in `rules/contract-run-log.md:69–75` precludes a cross-project runtime reader. Anonymous decisions need a narrower channel.

## Goal

Deliver verified observations and proposals to the designated Orchestrail registry automatically under revocable bilateral consent, preserving local-only operation.

## Scope

Requires 057, 058 channel qualification and 063. Build local projection, bounded sender, transactional intake and reconciliation in that order.

## Out of Scope

No daemon, repository commits, remote endpoints, publication of raw evidence, grants from payloads or automatic practice adoption.

## Actors & Roles

Source owner enrolls one physical project and separately grants analysis and export to one installation. Recipient owner grants intake. A trusted local broker outside both checkouts mediates access. Projects cannot open each other's stores.

## Terminology

An envelope is the unchanged 057 exchange/v1 projection. A receipt acknowledges storage or disposition only. Channel qualification means successful independent synthetic replication at two opted-in roots before real export.

## Requirements

- REQ-01 | WHEN a transfer is requested, THE SYSTEM SHALL require current bilateral scope.
- REQ-02 | WHEN an eligible envelope is due, THE SYSTEM SHALL deliver it without per-attempt prompts within the grant.
- REQ-03 | IF projection contains unapproved content, THEN THE SYSTEM SHALL deny release.
- REQ-04 | WHEN delivery repeats, THE SYSTEM SHALL commit a contribution at most once.
- REQ-05 | IF grants change, THEN THE SYSTEM SHALL fence future disclosure.
- REQ-06 | WHEN a destination remains unavailable, THE SYSTEM SHALL bound retries.
- REQ-07 | WHEN evaluating imported signals, THE SYSTEM SHALL withhold replication credit regardless of provenance.
- REQ-08 | WHEN a projection is submitted, THE SYSTEM SHALL assess cumulative disclosure before any send.
- REQ-09 | WHEN portability, consent or contribution status changes, THE SYSTEM SHALL enforce the new restriction on pending and replayed transfers.

## Data Model

Private outbox/v1 keyed by random transfer ID stores immutable bytes, digest, grant epochs, destination binding, attempt count, next eligible instant, expiry, lease generation and status. States are queued, claimed, waiting, acknowledged, held or expired. Recipient keys receipts by channel plus transfer ID and records digest, disposition and decision revision. Preserve replay tombstones through the retry horizon. No retry beyond retention.

## Contracts & Interfaces

Extend proposed scripts/improvement_exchange.py. enqueue(verified decision revision, channel) requires independent local reproduction and review of the projected combination against the approved vocabulary, cohort and disclosure policy. Map proposals to action codes. A failed portability test blocks candidate export including pending retries. For eligible signals without a completed portability trial, permit nomination only. The broker maintains a private immutable origin-and-revision binding to the approved projection independent of transfer ID. Under the intake fence reuse the same recipient-local opaque contribution key for that binding even across new transfer IDs. Missing binding holds intake. Never serialize this key or any origin claim into exchange/v1. Reuse 057's exact closed schema. Never include code, documents, paths, personal or confidential data, secrets, logs, conversations, source IDs or free text. Deny rare combinations and overlapping releases that permit differencing unless the joint disclosure policy explicitly passes. Unknown risk denies.

On an authorized idle wake claim due work by generation and commit before calling receive(channel, bytes). Revalidate both owners, purpose, enrollment, expiry, current digest and authenticity under a broker read fence shared with revocation's exclusive fence. Hold through bounded local intake commit. Never nest source and recipient transactions. Recipient repeats validation and atomically writes the 057 contribution and receipt. Return received, duplicate, review-required or denied. Only received or matching duplicate closes successfully. Hold ambiguous or denied items. Incoming fields never select tools or instructions.

After a lost response use authorized receipt lookup first. Resend identical bytes only for proven absence with fresh grants. On outage schedule delay min(maxDelay, baseDelay × 2^(attempt−1)) with positive configured durations and finite attempt cap including the initial call. Revocation cancels pending sends and disables stale queued data. Permit only separately authorized receipt reconciliation. Without lookup authority hold unknown status locally. Invalidate withdrawn contributions for future decisions and apply agreed retention, without promising erasure of an already disclosed fact.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Serialize disclosure admission by recipient across channels and potentially overlapping scopes. Before transmission durably reserve the approved projection digest, contribution binding and private authorized overlap evidence against all prior, pending and possibly delivered disclosures. Count a lost reply as possible disclosure until authoritative absence. Reuse the reservation for an identical retry. Never transmit cohort membership. A joint release that reveals one member by subtraction fails even when each total passes alone. Missing overlap proof, expired history needed for review or unavailable coordination holds delivery.

Recheck current 057 disposition, portability and both grants at dispatch. Local analysis permission alone grants no transfer. On withdrawal preserve only permitted history, invalidate dependent decisions and advice, and prevent replay from restoring contribution credit. Deny further dependent use while status cannot be verified.

An independent provenance check may distinguish separate nominations. Neither consent, channel qualification nor origin verification grants experimental replication credit under 058.

## Non-Functional Requirements

Replay the same ordered fixtures with a frozen clock and policy. Require identical outcomes and expense references, zero live calls, zero writes to legacy inputs and no additional committed effect on duplicate delivery. Measure processing time, bytes and occupancy against the configured caps. Missing limits disable automation.

## Edge Cases & Failure Modes

Apply REQ-01 at entry and resume. Reject empty, malformed or unauthorized requests without disclosing stored state. A busy writer defers without spinning. Persist intent before external effects and verify postconditions on restart. An unknown effect holds its reservation and blocks overlap. A stale writer cannot commit after lease replacement. Record a private incident on conflicting evidence.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given local analysis alone, when a finding is verified, then no transfer occurs and local review remains available.
- [ ] AC-02 | REQ-02 | Invariant. Given enrolled endpoints and a qualified channel, when the idle worker runs, then a valid projection gains a recipient receipt without invoking any candidate.
- [ ] AC-03 | REQ-03 | Invariant. Given nested instructions, a unique cohort or a raw source field, when checked, then the sender emits no payload and independent intake also rejects the fixture.
- [ ] AC-04 | REQ-04 | Invariant. Given receipt loss after commit, when lookup succeeds, then one decision contribution remains even under a new transfer ID for the same source revision and conflicting bytes are quarantined.
- [ ] AC-05 | REQ-05 | Invariant. Given revocation before a pending retry, when the broker wakes, then it sends zero bytes even if the prior reply was lost.
- [ ] AC-06 | REQ-06 | Invariant. Given cap two and proven nonapplication, when the second call fails, then the item stays held without a third call.
- [ ] AC-07 | REQ-07 | Invariant. Given two IDs with identical unverified provenance or two independently attested nominations, when grouped, then neither case receives replication credit.
- [ ] AC-08 | REQ-08 | Invariant. Given individually permitted nested totals for 101 and 100 members on separate channels to one recipient, when the first reply is lost and the second is attempted, then the second never sends even after restart.
- [ ] AC-09 | REQ-09 | Invariant. Given analysis-only consent or a failed portability trial before retry, when the queue wakes, then no send occurs. Replaying a withdrawn contribution with a new ID adds no support and cannot restore advice.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07

REQ-08 → AC-08 · REQ-09 → AC-09

## Risks

Disclosure has high impact even for rare cohorts. Unknown frequency requires deny-by-default projection and independent intake.

## Assumptions

- A-01 | Activation | Resolved: offline fixtures first, owner provisioning separately | Source: owner brief §22 | Reversible: yes
- A-02 | Design | Resolved: Use a same-host broker over private outboxes instead of shared writable directories or network infrastructure. | Source: provisional ADR-0070 | Reversible: yes

## Decisions

D-01 | Disable the channel independently at either end and preserve permitted receipt tombstones | Overrides: none | Rollback: retain evidence for reconciliation.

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

1. PASS — One outcome covers bilateral evidence receipt.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 9 numbered requirements specify observable SHALL behavior.
4. PASS — All 9 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, joint admission accounts for previous releases.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover cumulative disclosure within the existing feature boundary.
14. PASS — Review: 1 round, score 99/100, critic: sub-agent, open: none.
