# Cost and quality of roles and task boundaries

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O7 of revision R2. Compare model, effort, optional handoff and decomposition choices under equivalent obligations without weakening required independence.

## Context & Problem

`scripts/selection_checkpoint.py:333–371` reconciles dispatch. `rules/contract-effort-resolver.md:10–24` governs policy availability. `scripts/decomposition_engine.py:874–916` analyzes overhead. Requested settings and static overhead cannot prove observed cost or marginal review value.

## Goal

Compare model, effort, optional handoff and decomposition choices under equivalent obligations without weakening required independence.

## Scope

Diagnose repeated work first. Evaluate the executor, optional handoff and task boundaries in separate comparisons.

Use [050](completed/050-delivery-cost-report.md) and [051](completed/051-role-obligation-coverage.md) after fixing the context and recovery modes evaluated under [052](completed/052-targeted-context-requests.md) and [053](completed/053-verified-resume-and-reuse.md). Freeze review cost under [055](completed/055-independent-retrospective-review.md). Use the protocol of [058](completed/058-workflow-economics-pilot.md) before experiments.

Delivery order — Measure work by role, compare actual model and effort in separate trials, then test one optional handoff and one task boundary at a time.

Build prerequisites — 052, 053, 055 and 058.

## Out of Scope

No scheduler changes, qualification bypass, removal of independent reviews, automatic default changes or inference of effort from model names.

## Actors & Roles

The owner approves eligible settings and budget. The coordinator records assignments. An independent reviewer checks equal coverage and unique findings before learning the variant.

## Terminology

Actual effort requires runtime evidence for the specific dispatch. A unique finding identifies a confirmed violation first detected by that role. A handoff is optional only if no required duty or permission depends on it.

## Requirements

- REQ-01 | THE SYSTEM SHALL diagnose avoidable work before parameter changes.
- REQ-02 | THE SYSTEM SHALL use only verified dispatch capabilities.
- REQ-03 | THE SYSTEM SHALL distinguish requested and actual settings.
- REQ-04 | THE SYSTEM SHALL change a single eligible factor per contrast.
- REQ-05 | THE SYSTEM SHALL retain every mandatory role and authority boundary.
- REQ-06 | THE SYSTEM SHALL test optional handoff removal only under equal coverage.
- REQ-07 | THE SYSTEM SHALL charge repairs and escalations to their original assignment.
- REQ-08 | THE SYSTEM SHALL compare task sizes under identical integration obligations.
- REQ-09 | THE SYSTEM SHALL require independent outcome evidence before recommending a policy.

- REQ-10 | WHEN roles report the same confirmed defect, THE SYSTEM SHALL assign at most one first discovery.
- REQ-11 | WHEN an already reconciled dispatch receipt is supplied, THE SYSTEM SHALL deny a new execution under that grant.

- REQ-12 | WHEN a cheaper model is observed, THE SYSTEM SHALL bound the recommendation by independently replicated conditions.
- REQ-13 | WHEN assessing fewer handoffs, THE SYSTEM SHALL retain the independent coverage baseline.
- REQ-14 | IF an execution changes model outside its assigned protocol, THEN THE SYSTEM SHALL withhold a model-specific recommendation.

## Data Model

Key (assignment, phase, role, attempt, handoff). Store execution and receipt IDs, runtime, capability scope, requested, resolved and observed model and effort, evidence reference, cost, delay, input/output volume, rereads, rework, finding IDs, escalation cause and integration coverage.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

Use result_id from 050. Bind one preregistered assignment from 058 to one result_id and preserve that mapping across replacement executions. A dispatch receipt maps a single execution to its role, attempt and effective policy. Each confirmed violation has a stable ID scoped to the obligation and observed defect. Preserve all reporting roles. Credit a unique first discovery only with reliable review ordering. Use an unattributed bucket on ties. Shared expenses retain one expense ID across roles.

## Contracts & Interfaces

Start with a private analyst table over authorized report fields. Proposed scripts/retro_roles.py groups by assignment and role, preserving missing measurements. Return eligible, descriptive-only or rejected with failed safeguards. Do not redispatch a reconciled grant. Use separate approved assignments for changed conditions.

For a proposed role comparison bind the baseline and candidate to identical input, obligations, integration checks, environment and review policy, except for the declared factor. Return rejected on a confirmed safeguard loss, descriptive-only on missing evidence or uncontrolled differences, and eligible only for a complete matched contrast. Eligibility alone cannot authorize policy changes. Report per-role known expenses, unresolved shares, queue and work durations, first discoveries, replacements, rework and human assistance separately.

### Continuous improvement boundary

Extend scripts/decomposition_engine.py and scripts/selection_checkpoint.py with offline contrasts keyed by workload class, complexity prediction made before assignment, observed model revision, actual effort, tools, reviewer count and optional message boundaries. Preserve unavailable values. Test one factor against matched independent tasks before joint trials. Include retries, failed tool calls and human rescue. A policy change still needs its own promotion evidence under `scripts/effort-policy.py:425–433`.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Join each execution to independently observed model, effort, tool revision and timestamps. Retain replacements in the assigned arm. A mid-run change outside the declared factor invalidates a model-specific recommendation even if the final attempt matches. Transfer matched contrasts only as inputs to the 058 whole-system test.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-03–09 apply to realized settings. If the runtime cannot verify the changed factor, stop the comparison or report descriptive data only. Do not assign a shared finding to the cheapest role. A reconciled receipt cannot authorize another dispatch. Two alternative decompositions must cover the same interfaces, including the combined review.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a costly role with repeated reads, verbose outputs, retries and idle time, when evaluated, then the report separates each observed contribution and its coverage.
- [ ] AC-02 | REQ-02 | Invariant. Given a missing or mismatched runtime capability, when evaluated, then the ordinary permitted policy or its required stop applies.
- [ ] AC-03 | REQ-03 | Invariant. Given an effort request without independent runtime confirmation, when evaluated, then actual effort is unknown and the comparison is descriptive only.
- [ ] AC-04 | REQ-04 | Invariant. Given a simultaneous model and effort change, when evaluated, then the contrast cannot establish either individual effect.
- [ ] AC-05 | REQ-05 | Invariant. Given a reviewer with no findings on one task, when evaluated, then the mandatory independent assessment is retained.
- [ ] AC-06 | REQ-06 | Invariant. Given a duplicated summary containing a unique required approval, when evaluated, then removal is refused until an equivalent authorized path is demonstrated.
- [ ] AC-07 | REQ-07 | Invariant. Given a failed dispatch and an authorized replacement, when evaluated, then both costs and the escalation reason remain visible.
- [ ] AC-08 | REQ-08 | Invariant. Given a split omitting an interface check or combined review, when evaluated, then the split is rejected even with lower measured cost.
- [ ] AC-09 | REQ-09 | Invariant. Given a cheaper option missing independent evidence with all other conditions equal, when evaluated, then the verdict is descriptive-only with no recommendation. A verified increase in unscheduled assistance also disqualifies a recommendation.

- [ ] AC-10 | REQ-10 | Invariant. Given two unordered reports of the same defect, when aggregating role outcomes, then both reports remain visible and the unique discovery is unattributed.
- [ ] AC-11 | REQ-11 | Invariant. Given a recovered receipt, when estimating a replacement, then no worker is launched and no second expense is inferred.

- [ ] AC-12 | REQ-12 | Invariant. Given success on one class and failure on another, when evaluated, then the latter remains excluded and a model revision expires the recommendation.
- [ ] AC-13 | REQ-13 | Invariant. Given a saved optional exchange with unchanged duties, when repeated on fresh tasks, then the result reports net savings after repairs and a missing mandatory role fails the variant.
- [ ] AC-14 | REQ-14 | Invariant. Given an undeclared model switch followed by a successful retry on the planned model, when evaluated with safeguards intact, then both expenses stay in the original arm, drift is visible and the contrast is descriptive-only.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09

REQ-10 → AC-10 · REQ-11 → AC-11

REQ-12 → AC-12 · REQ-13 → AC-13

REQ-14 → AC-14

## Risks

High likelihood of unobservable actual effort on unqualified installations. Exclude those contrasts from causal conclusions while retaining their costs.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Attribution | Resolved: favor unresolved ownership over arbitrary apportionment, with each shared charge counted once at assignment level. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Prefer measured marginal value over role counts or advertised model capability. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Restore the previous assignment policy, handoff and decomposition for new work. Retain active decisions unchanged | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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

Baseline `58f467d8`. Run synthetic contrasts alongside `scripts/selection_checkpoint.py:333–371`. Compare grouping with and without a duplicated summary, a tied finding and a failed replacement dispatch. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers role and workload contrasts.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 14 numbered requirements specify observable SHALL behavior.
4. PASS — All 14 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, retries cannot hide a mid-run switch.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover observed model drift within the existing feature boundary.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
