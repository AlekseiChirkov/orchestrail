# Delegated admission and delivery of improvements

## Source

English rendering of the Russian owner brief on autonomous continuous improvement, 2026-12-29. Design only. Turn a replicated benefit into one reviewed specification and deliver the verified change through ordinary development under narrowly delegated authority.

## Context & Problem

`rules/contract-delivery.md:15–32` requires a live owner invocation. `rules/contract-phase-control.md:10–40` restricts advancement. `workflows/spec-draft.md:62–78` leaves drafts uncommitted. `scripts/delivery_state.py:269–296` checks base and tracked cleanliness. A stored proposal cannot start delivery.

## Goal

Turn a replicated benefit into one reviewed specification and deliver the verified change through ordinary development under narrowly delegated authority.

## Scope

Build after 053 and 063 including 057 and 058. Implement classification, offline grants, admission, specification publication and existing parent handoff as independently testable increments. Require 061 containment before enabling integration. Routing changes also require 056.

## Out of Scope

No implicit authority, direct push, automatic change to protected controls, second development engine, mutation of started task statements, production deployment or bypass of a provider prompt.

## Actors & Roles

Only the owner can commission the trusted host, grant policy and change protected contracts. Independent parties assess impact and review evidence. The host alone holds provider authority. Candidate code and its workers cannot write grants, attestations, trusted checks or selection state.

## Terminology

Risk is the maximum effective impact of the entire change including generated outputs, transitive readers and combined effects. An action is one scoped operation, separate from the evidence authorizing consideration.

## Requirements

- REQ-01 | WHEN a dispatch is requested, THE SYSTEM SHALL verify live scope for the exact action.
- REQ-02 | WHEN effective impact changes, THE SYSTEM SHALL apply the highest applicable risk.
- REQ-03 | WHEN an A change qualifies, THE SYSTEM SHALL bind one independently reviewed specification to its authorized parent.
- REQ-04 | IF B conditions or individual C approval are missing, THEN THE SYSTEM SHALL withhold publication.
- REQ-05 | WHEN candidates overlap, THE SYSTEM SHALL serialize impact reservations.
- REQ-06 | WHEN preparation restarts, THE SYSTEM SHALL reconcile the existing reservation.
- REQ-07 | IF readiness or independent validation fails, THEN THE SYSTEM SHALL hold advancement.
- REQ-08 | WHEN a release is handed off, THE SYSTEM SHALL require verified closure and equivalent tested content.
- REQ-09 | IF an operation is uncertain, THEN THE SYSTEM SHALL preserve its exclusion across resume.
- REQ-10 | WHEN submitting an external effect, THE SYSTEM SHALL consume its exact single-use authority at the trusted host boundary.
- REQ-11 | IF the approved base changes, THEN THE SYSTEM SHALL withhold integration until the new delta is independently qualified and authorized.
- REQ-12 | WHEN dispatching a delegated merge, THE SYSTEM SHALL require provider enforcement of both head and base conditions.

## Data Model

admission/v1 binds group and variant revisions, evidence and obligation digests, normalized write and dependency sets, release target, risk and rationale, dependency DAG, priority, spec path and digest, original and current tips, grant ID and epoch, action nonce, expiry, quota reservation and operation receipts. Use unique active group and overlapping impact reservations in 057 until 061 settles. States are proposed, held, admitted, reviewed, published, bound, validated, integrated, closed, handed-off or rejected. An unverified result stays pending at its last intent.

## Contracts & Interfaces

Add an owner-controlled adapter to workflows/deliver-spec.md and scripts/delivery_controller.py. First require separate owner changes to rules/contract-delivery.md, rules/contract-phase-control.md, workflows/spec-draft.md and publication guards to recognize live scoped dispatch and a specification-only prerequisite PR. This bootstrap is D and cannot run through delegation. Until then return proposal-only. Preserve `rules/contract-git-enforcement.md:36–55`, platform refusals, mandatory confirmations, testing policy, runtime qualification and live owner recovery under `rules/contract-delivery-recovery.md:8–30`.

authorize(action, evidence, expected revision) queries the isolated owner host for a single-use principal, repository, project, base, environment, operation, allowed effect set and exact input digest, epoch, time window and remaining cap. Reserve with prepared intent and consume only at dispatch under a revocation fence. Recheck before each side effect, child handoff and resume. A prior receipt permits reconciliation only. Unknown influence or disagreement holds for owner review. Classify before drafting and again on every effective diff, review or base change.

- A permits reversible cosmetic changes on an explicit allowlist with proven equal meaning and no functional impact. Separate grants can cover adoption through narrow rollout.
- B covers optional context, handoff, reuse or model changes within existing guarantees. Permit isolated development under grant. Require owner-frozen domain, independent thresholds, model policy and exposure limits before publication, integration and rollout.
- C covers architecture, mandatory checks, security, finalization and independence changes. Require an individual owner decision bound to the diff before any publication, integration or activation. Never delegate these actions.
- D covers own authority or limits, trusted acceptance criteria, consent, disabling review, decision logging, stopping or rollback. Emit a proposal only. Owner work proceeds separately. Any protected component dominates A–C.

On 063 dispatch require replicated 058 eligibility, net benefit, counterevidence and 057 adoption. Rank ready groups by safety urgency then conservative net benefit per remaining cost, ties by oldest reservation. Hold unknown economics, unmet dependencies, cycles and overlapping effects. Recheck the active index and immutable archive. Update a matching unstarted draft only with explicit edit authority. Otherwise link an authorized follow-up or hold for reconciliation. For new work only, the admission publisher is the sole allocator. Reserve once via `scripts/delivery_numbers.py:282–298`. On lost reply reconcile matching allocation evidence or hold. Never consume another number speculatively.

Amend the delegated draft Guard to consume the existing reservation under --output with matching group, workspace, slug, path and recorded intent, refusing a second allocation. Existing drafts use --in-place without allocation. Run /spec-draft --auto-mode in an owned workspace with problem, evidence, dependencies, priority, criteria, risks and reversal. Require fresh independent review, correction and READY FOR DEVELOPMENT with all gates and exact bytes. A distinct authorized publisher validates the specification and index delta by ordinary independent checks, then uses the protected PR protocol of `rules/contract-delivery.md:67–87` against a quarantined nonproduction branch. Persist resulting spec blob and merged tip. A crash resumes by read-back. Bind a clean checkout at this tip to /deliver-spec with explicit base. Reject changed draft bytes until new review and publication. Use the existing draft, /spec-run, independent validation, ready stack, integration, Finalization and closure path in `workflows/deliver-spec.md:93–165`. No deployment-required candidate is eligible on this path.

Before implementation merge only, require a fresh 058 comparison of exact implementation and baseline on sealed tasks in isolation. A base change invalidates dependent results. Verify merged content, ordered PR receipts and closure before release to 061 outside delivery locks. Record failed post-merge checks as quarantined for owner disposition. No automatic history rewrite.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Require independent qualification of the actual host, harness and version for every delegated operation. Only the trusted host holds submission capability. Persist prepared intent without exporting executable authority. Immediately at submission under the same fence as revocation, verify the live grant, nonce, expected base, exact operation and content, current 057 eligibility, cap and expiry. Consume once and durably mark possible submission before handing off the request under that fence. Require provider-enforced expected revisions for base-sensitive effects. If atomic exclusion or provider preconditions are unavailable, hold. After a crash retain exclusion until authoritative read-back under 053. A proven non-send still requires fresh authority to retry.

Replicated prototype evidence can support scoped draft and isolated development admission only under the existing classification and grants. Require fresh exact implementation versus current baseline proof before implementation merge. On base drift refresh the full delta, reservations, classification, independent evidence and grants before proceeding.

For both specification and implementation merges, the expected-head guard and before/after base reads in `rules/contract-delivery.md:67–87` do not establish an atomic base condition. Require demonstrated provider enforcement of the expected head plus either an atomic expected-base check or an exclusive provider-side base lock covering tip verification through merge. Local locks and read-back alone cannot qualify this capability. Preserve the owner route if delegation is unavailable.

## Non-Functional Requirements

Replay the same ordered fixtures with a frozen clock and policy. Require identical outcomes and expense references, zero live calls, zero writes to legacy inputs and no additional committed effect on duplicate delivery. Measure processing time, bytes and occupancy against the configured caps. Missing limits disable automation.

## Edge Cases & Failure Modes

Apply REQ-01 at entry and resume. Reject empty, malformed or unauthorized requests without disclosing stored state. A busy writer defers without spinning. Persist intent before external effects and verify postconditions on restart. An unknown effect holds its reservation and blocks overlap. A stale writer cannot commit after lease replacement. Record a private incident on conflicting evidence.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given an approved proposal but no host grant or missing protected amendment, when invoked, then only a proposal remains.
- [ ] AC-02 | REQ-02 | Invariant. Given a report patch that disables decision logging through generated output, when assessed, then class D blocks all autonomous delivery.
- [ ] AC-03 | REQ-03 | Invariant. Given a replicated optional decoration removal, qualified head and base enforcement and valid grants, when completed, then one reviewed spec PR precedes the clean bound delivery and closure receipt.
- [ ] AC-04 | REQ-04 | Invariant. Given a routing change outside its approved class or a new mandatory gate, when isolation succeeds, then neither may publish without its required decision.
- [ ] AC-05 | REQ-05 | Invariant. Given two groups touching the same downstream reader, when claiming together, then one waits and revalidates against the resulting base.
- [ ] AC-06 | REQ-06 | Invariant. Given a lost spec merge response, when the verified merged blob exists, then no second PR or number is created and a new draft has one allocator call across restart.
- [ ] AC-07 | REQ-07 | Invariant. Given an open major issue, changed draft or failed original test, when the next stage is requested, then it cannot start.
- [ ] AC-08 | REQ-08 | Invariant. Given an untested base advance or missing closure receipt, when rollout is requested, then no exposure is authorized.
- [ ] AC-09 | REQ-09 | Invariant. Given quota loss during merge and revoked authority, when resumed, then only authorized reconciliation runs and no duplicate mutation occurs.
- [ ] AC-10 | REQ-10 | Invariant. Given expiry or revocation after preparation but before dispatch, when submitted, then the simulated provider sees zero sends. With valid authority and lost reply after submission, replay keeps exclusion and the send count stays one.
- [ ] AC-11 | REQ-11 | Invariant. Given replicated prototype success and prior implementation approval, when the base advances before merge, then old proof and grants cannot integrate the revised combination.
- [ ] AC-12 | REQ-12 | Invariant. Given matching fresh reads and an expected-head guard but no atomic base check or provider-side base lock, when either delegated merge is requested, then the trusted host sends zero merge requests.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09

REQ-10 → AC-10 · REQ-11 → AC-11

REQ-12 → AC-12

## Risks

Misclassification could grant unintended authority. Treat any uncertain reach as ineligible even when the nominal file looks harmless.

## Assumptions

- A-01 | Activation | Resolved: offline fixtures first, owner provisioning separately | Source: owner brief §22 | Reversible: yes
- A-02 | Design | Resolved: Choose a separately verified specification PR over depending on unpublished draft state. | Source: provisional ADR-0070 | Reversible: yes

## Decisions

D-01 | Revoke dispatch, reconcile outstanding effects and leave integrated candidates isolated | Overrides: none | Rollback: retain evidence for reconciliation.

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

1. PASS — One outcome covers admission to ordinary delivery.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 12 numbered requirements specify observable SHALL behavior.
4. PASS — All 12 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, submission depends on current authority.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover delegated publication within the existing feature boundary.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.
