---
status: done
completed_task: 053-verified-resume-and-reuse
completed_at: 2026-12-31
---
# Verified recovery and reuse of checks

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O4 of revision R2. Avoid redundant safe checks while preventing repeated external effects and retaining independent review after interruption.

## Context & Problem

`workflows/spec-run.md:340–347` routes checkpoint reconciliation. `rules/contract-verification.md:9–40` defines review and reuse. `scripts/delivery_controller.py:1157–1214` tracks pending provider actions. A cached input or an incomplete receipt cannot establish an external outcome.

## Goal

Avoid redundant safe checks while preventing repeated external effects and retaining independent review after interruption.

## Scope

Reproduce input invalidation, checkpoint interruption and repair exhaustion independently. Extend only a demonstrated gap in the relevant helper or manual route.

Use [050](completed/050-delivery-cost-report.md) and [051](completed/051-role-obligation-coverage.md). Independent of [052](completed/052-targeted-context-requests.md). Preserve the existing sequential repair policy.

Delivery order — Characterize the existing helper, verify invalidation, inject interruptions around external effects and check remaining repair slots on resume.

Build prerequisites — 050 and 051.

## Out of Scope

No new transaction coordinator, blanket permission to retry, changes to provider authority or expansion of concurrent repairs.

## Actors & Roles

The coordinator records intent and reconciles external state. Only the verification helper authorizes reuse. An independent reviewer judges the current change. The owner controls escalation.

## Terminology

Reuse means omitting an eligible check on valid evidence. A cache hit discounts input transfer. Pending means the external effect has no authoritative disposition.

## Requirements

- REQ-01 | THE SYSTEM SHALL save outstanding work before worker dispatch, check execution or external mutation.
- REQ-02 | THE SYSTEM SHALL reuse only explicitly eligible checks with matching effective inputs and published evidence.
- REQ-03 | THE SYSTEM SHALL invalidate evidence on changed dependencies or execution conditions.
- REQ-04 | THE SYSTEM SHALL reject compromised receipts.
- REQ-05 | THE SYSTEM SHALL reconcile prior intent before sending any external mutation, allowing authorized read-only reconciliation.
- REQ-06 | THE SYSTEM SHALL recover an applied effect without resubmission.
- REQ-07 | THE SYSTEM SHALL preserve bounded repair consumption across resume.
- REQ-08 | THE SYSTEM SHALL preserve manual fallback.

- REQ-09 | IF effective inputs change again during the same review, THEN THE SYSTEM SHALL block the review without a further launch.
- REQ-10 | IF a provider confirms nonapplication without retry authority, THEN THE SYSTEM SHALL keep mutation suspended.
- REQ-11 | WHEN two roles use the same local attempt number, THE SYSTEM SHALL isolate their operation records.

- REQ-12 | WHEN a model quota interrupts publication, THE SYSTEM SHALL reconcile the same operation before continuing.
- REQ-13 | IF the original release or authority cannot be revalidated, THEN THE SYSTEM SHALL suspend mutation.
- REQ-14 | WHEN a pinned operation resumes, THE SYSTEM SHALL verify the effective runtime before reuse or mutation.

## Data Model

Project a local recovery record keyed by the canonical operation identity from existing checkpoint and verification receipts. Bind expected and observed effect, input and dependency digests, requirements, policy, command, environment, intermediate artifact reference, outstanding obligations, repair budget and review reference. Do not migrate old receipts to stronger claims.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

Operation identity is (project_id, task_id, assignment_id, role, attempt_id, operation_id). Bind assignment_id to the stable delivery result ID. For provider-only operations outside a worker assignment, use the reserved role provider, the owning delivery ID as assignment_id and the durable intent ID as attempt_id. Map the exact external request reference to this tuple before submission. An ambiguous mapping blocks reconciliation. Keep the same ID across reconciliation. Persist intended target and payload digest before dispatch. Effect states are prepared, uncertain, applied and verified-unapplied. Only authoritative evidence for the exact target and request may resolve uncertainty. An applied receipt is immutable. A replacement dispatch is a distinct authorized attempt linked to its predecessor.

## Contracts & Interfaces

Use `scripts/controller-step.py:2929–2934,3008–3022` for inspect and reconcile, scoped-verification.py run --reuse and the delivery controller’s existing pending state. Return reuse with validated reference, safe rerun, or stop with missing evidence and next reconciliation action. Manual recovery must apply the same external-effect guard. The implementation adds the optional command `scripts/recovery.py`, which works only while `ORCHESTRAIL_VERIFIED_RECOVERY` is `on`. Provider attempts are stored in the delivery record, worker and check operations in a private journal. A submission and a read-back need separate permissions. Exit code 0 of a check means usable evidence and not a passed check. `docs/VERIFIED-RECOVERY.md` describes use, limits and rollback.

The proposed recovery decision takes the current input snapshot, existing receipt and observed provider state. Return reuse, rerun or stop with reason and next permitted action. A read-only observation is allowed during reconciliation. Apply the guard before any mutation, including on manual fallback. A verified-unapplied result alone grants no retry permission. Refresh stale checks once within the original review budget. Missing evidence after a possible launch blocks a verdict.

### Continuous improvement boundary

Use scripts/delivery_controller.py and workflows/spec-run.md as the sole mutation and resume path. Attach release pin, policy generation, lineage and reserved cost reference to the checkpoint. Freeze on limit, timeout or unknown provider state. On wake reacquire ownership and verify current authority, effective inputs, consumed attempts and actual postconditions. Preserve live-owner recovery and abandonment rules in `rules/contract-delivery-recovery.md:8–30`.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

For release-bound operations compare independent measurements of loaded helper target and bytes, rules, profile, tools and harness version to the original immutable pin on entry, worker creation and resume. A moved target, missing measurement or mismatch stops reuse and effects even when the manifest is unchanged. Retain intent and exclusion for independently authorized read-back through the trusted controller. A revoked or expired grant cannot authorize a replacement attempt.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-03–07 cover both helper and manual routes. Capture changes to ignored dependencies and the execution environment even when HEAD is unchanged. An unprovable dependency disables reuse. A second input change within a review blocks further launches. A timeout after submission leaves the effect uncertain.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given an interruption after preparation, when evaluated, then the last verified intermediate reference and open obligations are recoverable.
- [ ] AC-02 | REQ-02 | Invariant. Given a valid published check and unchanged inputs under project permission, when evaluated, then the check is reused and independent review still runs.
- [ ] AC-03 | REQ-03 | Invariant. Given an unchanged target with changed dependency, policy, runtime, command or requirement, when evaluated, then a safe authorized check reruns within the two-launch limit even if tokens were cached, otherwise review blocks without a verdict.
- [ ] AC-04 | REQ-04 | Invariant. Given a damaged artifact or new risk, when evaluated, then reuse is refused and review expands, blocking without a verdict if the launch limit or uncertain prior execution prevents a safe check.
- [ ] AC-05 | REQ-05 | Invariant. Given a crash after intent but before a known outcome, when evaluated, then no request is repeated until authoritative evidence establishes nonapplication and retry permission.
- [ ] AC-06 | REQ-06 | Invariant. Given a lost reply after a successful external write, when evaluated, then the receiver observes a single effect and the saved receipt is reconciled.
- [ ] AC-07 | REQ-07 | Invariant. Given an exhausted local repair budget without authorized escalation, when evaluated, then the coordinator stops with the original spent slots and unresolved findings.
- [ ] AC-08 | REQ-08 | Invariant. Given an unavailable helper and an ambiguous prior action, when evaluated, then the manual route stops without issuing the action.

- [ ] AC-09 | REQ-09 | Invariant. Given a refreshed check whose dependency changes again, when preparing the verdict, then no third launch occurs and the review records a blocker.
- [ ] AC-10 | REQ-10 | Invariant. Given a verified-unapplied operation with expired permission, when resumed, then the receiver sees no additional submission.
- [ ] AC-11 | REQ-11 | Invariant. Given identical attempt and operation numbers for two roles, when one role supplies proof, then the other role remains pending.

- [ ] AC-12 | REQ-12 | Invariant. Given an applied merge with lost response and one repair left, when quota returns under valid authority, then read-back establishes the merge with no new request and one remaining repair.
- [ ] AC-13 | REQ-13 | Invariant. Given an expired action grant after interruption, when resumed, then no new write occurs and the operator receives the pending operation key.
- [ ] AC-14 | REQ-14 | Invariant. Given an unchanged manifest after upgrade and a relocated helper or changed loaded profile, when a new worker resumes, then reuse and mutation stop, the pending intent survives and independently authorized reconciliation remains possible.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08

REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11

REQ-12 → AC-12 · REQ-13 → AC-13

REQ-14 → AC-14

## Risks

High impact even if interruption is rare. Inject failures immediately before and after the provider call and count submissions at a fake receiver.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Recovery ownership | Resolved: derive from the existing checkpoint and provider records. Never let an analytical projection grant a retry. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Prefer provider reconciliation over redispatch after quota loss. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Disable reuse and recompute safe checks. Keep unresolved external effects pending | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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

Baseline `58f467d8`. Use a fake receiver that records exact effect IDs. Verify both safe launch limits in `rules/contract-verification.md:11–14` and the pending-effect route in `scripts/delivery_controller.py:1165–1186`. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Change Log

- 2026-12-31 — Reconciled 14 criteria with the contract check of task 053-verified-resume-and-reuse. All are met. One implemented-differently delta: the recovery record has two places instead of one local store, joined by one projection, added under Contracts & Interfaces. Source: Solution Design of the task and the guide. No requirement or criterion changed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers checkpoint recovery.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 14 numbered requirements specify observable SHALL behavior.
4. PASS — All 14 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, changed loaded bytes invalidate reuse under an unchanged manifest.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover runtime recovery within the existing feature boundary.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
