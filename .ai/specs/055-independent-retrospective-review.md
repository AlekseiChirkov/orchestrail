---
status: done
completed_task: 055-independent-retrospective-review
completed_at: 2026-12-31
---
# Independent retrospective review of completed work

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O6 of revision R2. Turn successful and failed work into bounded, independently checked decisions with a reason for the depth of review.

## Context & Problem

`workflows/retro.md:432–462` separates observations from hypotheses and reports weak evidence. `workflows/spec-draft.md:231–235` reviews an existing draft. Neither path supplies a blind initial assessment for each completed delivery.

## Goal

Turn successful and failed work into bounded, independently checked decisions with a reason for the depth of review.

## Scope

Classify findings, conduct independent assessment, then aggregate completed specifications and audit selection quality.

Use [050](completed/050-delivery-cost-report.md) manually, then [054](completed/054-finalization-event-recovery.md) for automatic processing. Supply checked outcomes to [057](057-improvement-decision-registry.md). Use a local manual trial register until that registry exists.

Delivery order — Classify per finding, seal independent assessments, control experimental spend, then reconcile the specification summary and follow-up revisions.

Build prerequisites — 050, 054 and the offline protocol of 058.

## Out of Scope

No run-store access by reviewers, production reproduction of dangerous effects, recursive analysis, autonomous rollout or rewriting closed tasks.

## Actors & Roles

A coordinator selects depth and recomputes results. A fresh critic independently assesses evidence before reading the draft. A separate experimenter tests levels 3 and 4 and only safe authorized cases at level 5.

## Terminology

A finding is a distinct observation within an event. A hypothesis binds mechanism, forecast, rejection condition, safeguards and budget. Independent tasks exclude repeated opinions on the same input.

## Requirements

- REQ-01 | THE SYSTEM SHALL evaluate every verified closure in an enabled project.
- REQ-02 | THE SYSTEM SHALL assign level 2 to uncertainty or a departure outside the inclusive cohort range up to and including the noise threshold, unless a higher level applies.
- REQ-03 | THE SYSTEM SHALL assign level 3 to a positive or negative departure beyond the preregistered cohort noise threshold on a specified metric with a plausible mechanism.
- REQ-04 | THE SYSTEM SHALL assign level 4 to repeated independent signals or generalization claims.
- REQ-05 | THE SYSTEM SHALL prioritize level 5 on critical risk.
- REQ-06 | THE SYSTEM SHALL seal the critic’s first assessment before exposing the draft.
- REQ-07 | THE SYSTEM SHALL preserve independent experimental evidence.
- REQ-08 | THE SYSTEM SHALL enforce a shared finite budget.
- REQ-09 | THE SYSTEM SHALL issue a summary only for confirmed complete scope.
- REQ-10 | THE SYSTEM SHALL measure missed signals and review overhead.

- REQ-11 | IF a critical defect and missing metrics coexist, THEN THE SYSTEM SHALL prioritize investigation without authorizing a trial.
- REQ-12 | WHEN a summary or draft is saved, THE SYSTEM SHALL suppress recursive review.
- REQ-13 | IF a trial outcome is unresolved, THEN THE SYSTEM SHALL retain its budget reservation.

- REQ-14 | WHEN the critic seals its first judgment, THE SYSTEM SHALL preserve that judgment through rebuttal.
- REQ-15 | IF a signal has no verified closure, THEN THE SYSTEM SHALL prohibit success promotion.
- REQ-16 | WHEN a trial is imported, THE SYSTEM SHALL retain its identity across registers.
- REQ-17 | WHEN provisional notices repeat, THE SYSTEM SHALL coalesce only duplicate discretionary work.
- REQ-18 | WHEN auditing low-priority judgments, THE SYSTEM SHALL reproduce the independent sample and missed signals.

## Data Model

Key (event, input revision, finding, hypothesis revision). Store cohort, evidence coverage, level, rationale, cost cap, remaining trials, stop condition, alternatives, first assessment, objection, experiment protocol, all outcomes, independent recalculation, status and follow-up deadline. Preserve each revision and its predecessor.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

An observation belongs to one event. Each new report revision supersedes the prior assessment for the same observation while retaining its history. Freeze cohort membership, metric direction, noise bound, budget and stop rule before exposing the outcome. The trial key combines hypothesis, cohort, variants and criterion digests. Record reserved and consumed spend separately. New evidence cannot reset the shared budget.

## Contracts & Interfaces

Proposed workflows/retro-review.md consumes only authorized report fields. scripts/retro_review.py classifies, records and summarizes. The operation `decision` reads a saved decision with its digest and says whether it still holds. A confirmed audit miss opens its event until a later judgment, without changing the draw, the rate or the expenses. `docs/RETROSPECTIVE-REVIEW.md` describes use and limits. Return reasoned no-signal, refuted, missing-data, local problem, conditional success, replicated practice, ineffective remedy, unresolved investigation or supported general candidate. Record exclusions and evidence references separately from the short decision. Use the deepest applicable level. Missing baseline or mechanism routes a deviation to level 2 unless level 4 or 5 applies. Require the frozen expected task inventory, verified closures, scope acceptance and any managed terminal receipts before summarizing. No automatic trial without a prior budget and duplicate check.

The proposed review/v1 input contains a delivery report, applicable safeguards and policy. Return level, rationale, action, evidence gaps and status per finding. Freeze the cohort range inside the noise bounds around the same reference. With complete evidence, no uncertainty and no higher trigger, an in-range result including endpoints yields one event-level no-signal at level 1 with an empty findings list. Apply precedence 5, 4, 3, 2, 1. Incomplete evidence permits triage and immediate escalation but prevents a positive recommendation. An open parent makes the review provisional. If the independent critic is unavailable, retain the assessment as unverified. Freeze the initial objection before releasing the author’s proposed explanation. Experiments require a separate authorized operator and a recorded cap.

### Continuous improvement boundary

Add provisional signal review to scripts/retro_review.py. Critical losses always enter level 5, all other pre-closure signals enter level 2 for triage only, overriding recurrence and level 4 until closure. Apply ordinary precedence to verified closures. With complete evidence test both tails. Seal a fresh critic's assessment of redacted primary facts before revealing arm labels, cause, author hypothesis or proposed fix. Then record the strongest rival, cheapest distinguishing test within budget, expected outcome under each cause and a falsifier. For wins isolate cache, model, workload and omitted duties. For failures distinguish symptom from earliest reproducible cause. Require independent replication for broad claims. On enabling 057 import existing trials once by frozen trial ID and digest. A conflict suspends both copies.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Classify critical risk before queueing. Coalesce only identical provisional triage work under (project, root assignment, finding ID, evidence revision). Preserve all distinct evidence references and mandatory event, role and critic obligations. Changed evidence at the same identity requires reconciliation and immediate escalation on any critical indication.

Before outcomes freeze the low-priority population rule (levels 1 and 2), audit interval, random seed, sample size and independent audit budget. Draw without replacement from ordered eligible IDs after each interval, retaining draw indices. Audit all when fewer qualify. Compare blinded independent reassessment to original judgments. Report audited and eligible counts, missed higher levels including critical misses, expense and unresolved cases. Missing or incomplete audit means unknown miss rate.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-06–10 cover audit and replay. For an ambiguous interrupted trial, reconcile reservations before attempting another trial. An unchanged outcome updates no counts. Reopening removes the earlier result from the current accepted total until verified again. Do not dispatch reviews for a report, a summary or a draft. A later independently closed implementation is a new observation linked to its forecast.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a complete ordinary result inside its preregistered cohort range, when evaluated, then level 1 verifies cost and quality with the critic and produces no draft.
- [ ] AC-02 | REQ-02 | Invariant. Given missing history or a possible saving explained by cache warmth, when evaluated, then the review identifies a baseline or missing measurement and checks competing explanations. With complete data, reference 10, range [9,11], noise distance 2, a plausible mechanism and no higher trigger, values 11, 12 and 13 yield levels 1 (no findings), 2 and 3 respectively.
- [ ] AC-03 | REQ-03 | Invariant. Given a plausible mechanism for unusually good or poor performance beyond measured noise, when evaluated, then an authorized experiment changes only the proposed factor on isolated copies of the same task.
- [ ] AC-04 | REQ-04 | Invariant. Given a proposed general rule, when evaluated, then an untouched task and a separately authorized second project are required for cross-project claims.
- [ ] AC-05 | REQ-05 | Invariant. Given a lost guarantee with incomplete metrics, when evaluated, then the approved escalation route is invoked immediately or the owner is warned locally without unsafe reproduction.
- [ ] AC-06 | REQ-06 | Invariant. Given a proposed saving from skipping a mandatory review, when evaluated, then the critic sees only facts and criteria first and the saving is rejected.
- [ ] AC-07 | REQ-07 | Invariant. Given an authorized trial, when evaluated, then the experimenter returns settings, commands, sample, full outcomes and costs separately from the critic’s objection and the coordinator recomputes the comparison.
- [ ] AC-08 | REQ-08 | Invariant. Given a changed hypothesis, exhausted limit or vanished signal, when evaluated, then old confirmation cannot transfer, spent budget remains spent and no unauthorized retry occurs.
- [ ] AC-09 | REQ-09 | Invariant. Given an initially missing task event followed by a complete inventory with replays, a shared response and a later defect, when evaluated, then no summary appears until complete and the final summary counts each observation and response once, links the revision and triggers no further review.
- [ ] AC-10 | REQ-10 | Invariant. Given a frozen random sample of ordinary results, when evaluated, then the report gives missed signals over audited cases and cost by level with unknowns explicit.

- [ ] AC-11 | REQ-11 | Invariant. Given a missing baseline and a lost guarantee, when classifying, then level 5 wins and no unsafe experiment is scheduled.
- [ ] AC-12 | REQ-12 | Invariant. Given one reviewed event and its summary and draft, when the consumer scans again, then the event count and review dispatch count remain unchanged.
- [ ] AC-13 | REQ-13 | Invariant. Given a timeout after a trial began, when the event is leased again, then the same trial cannot restart until its outcome is reconciled.

- [ ] AC-14 | REQ-14 | Invariant. Given a cheap success potentially explained by cache, when the hypothesis is disclosed, then a sealed prior digest precedes a warm versus cold test with opposing predictions.
- [ ] AC-15 | REQ-15 | Invariant. Given a critical missed guarantee before cancellation, when triaged, then level 5 records the failure and emits no accepted practice. Repeated noncritical pre-closure findings stay at level 2 without a trial.
- [ ] AC-16 | REQ-16 | Invariant. Given the same experiment in two registers, when digests agree, then it contributes once and disagreement blocks further trials.
- [ ] AC-17 | REQ-17 | Invariant. Given 100 identical notices followed by a critical indication and two distinct required reviews, when triaged, then at most one provisional job is funded, level 5 is routed immediately ahead of queued work and both required reviews remain.
- [ ] AC-18 | REQ-18 | Invariant. Given two audited cases drawn from five and one independently confirmed missed critical signal, when replayed from the frozen indices, then the same cases yield one miss in two, immediate escalation and no duplicate audit charge.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10

REQ-11 → AC-11 · REQ-12 → AC-12 · REQ-13 → AC-13

REQ-14 → AC-14 · REQ-15 → AC-15 · REQ-16 → AC-16

REQ-17 → AC-17 · REQ-18 → AC-18

## Risks

High impact if a cheap result hides a missed guarantee. Use the deepest applicable level per finding and audit a preregistered random sample of ordinary outcomes.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Trigger and outcome | Resolved: treat classification, authority to experiment and confidence in the conclusion as separate decisions. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Use sealed assessment before rebuttal instead of author-led review. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Pause the consumer and review the same reports manually while preserving all prior decisions | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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

Baseline `58f467d8`. Use synthetic reports from 050 and verified events from 054. Check the ordinary no-finding case against `workflows/retro.md:432–454` and exercise every level, including success and incomplete evidence. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Change Log

- 2026-12-31 — Reconciled 18 criteria with the contract check of task 055-independent-retrospective-review. All are met. Two implemented-beyond deltas, both added under Contracts & Interfaces: the reading operation `decision`, and an event that a confirmed audit miss opens again. Source: ADR 0077 and the guide. No requirement or criterion changed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers independent assessment.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 18 numbered requirements specify observable SHALL behavior.
4. PASS — All 18 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, repeated notices preserve critical escalation and required reviews.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover bounded independent review within the existing feature boundary.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
