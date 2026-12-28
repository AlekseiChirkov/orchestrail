# Controlled pilot for workflow economics

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. General pilot protocol, P.1–P.8. Determine whether the complete workflow reduces cost per independently accepted result while preserving quality, autonomy and operational safeguards.

## Context & Problem

`scripts/golden_report.py:715–760` computes paired cost ratios and cluster intervals. `docs/GOLDEN-RUNS.md:132–136,296–312` limits executable settings and recorded imports. `scripts/testing_pilot.py:13–44` fixes separate method arms. These cannot directly measure absolute savings across the full delivery population.

## Goal

Determine whether the complete workflow reduces cost per independently accepted result while preserving quality, autonomy and operational safeguards.

## Scope

Freeze the design, measure baseline variability, test individual mechanisms, confirm a locked combination on fresh tasks, then replicate independently.

Prepare the protocol before any experiments. Local measurement needs [050](050-delivery-cost-report.md) and [051](051-role-obligation-coverage.md). Evaluate available candidates from [052](052-targeted-context-requests.md) through [057](057-improvement-decision-registry.md) separately before the joint decision. No candidate depends on a favorable pilot outcome for its fixture tests.

## Out of Scope

No access to the testing-method reserve, changes to its policy, paid execution by default, shared work logs or automatic deployment.

## Actors & Roles

The owner fixes costs, risk reserve, horizon, limits and permissions. An independent custodian controls new holdouts. The operator isolates sessions. A blinded reviewer records initial judgments. An analyst reproduces arithmetic independently.

## Terminology

An assignment is a preregistered task, arm and repetition. A task cluster includes every attempt in every arm. Full acceptance requires technical and procedural evidence at the common cutoff.

## Requirements

- REQ-01 | THE SYSTEM SHALL freeze scope and safety controls before observations.
- REQ-02 | THE SYSTEM SHALL measure ordinary versus ordinary variability within class and cache state.
- REQ-03 | THE SYSTEM SHALL size the trial before candidate evaluation.
- REQ-04 | THE SYSTEM SHALL isolate reading modes and rotate their order.
- REQ-05 | THE SYSTEM SHALL verify actual exposure independently of assignment.
- REQ-06 | THE SYSTEM SHALL separate individual effects from joint effects.
- REQ-07 | THE SYSTEM SHALL retain all attempts including work without a closure.
- REQ-08 | THE SYSTEM SHALL fail an arm with no verified acceptance.
- REQ-09 | THE SYSTEM SHALL separate estimates from bills and time.
- REQ-10 | THE SYSTEM SHALL estimate uncertainty by stratified paired task resampling.
- REQ-11 | THE SYSTEM SHALL require a lower savings bound strictly above H and intact safeguards.
- REQ-12 | THE SYSTEM SHALL stop unsafe or exhausted variants.
- REQ-13 | THE SYSTEM SHALL replicate without tuning on a separately authorized second project.
- REQ-14 | THE SYSTEM SHALL report sensitivity and feedback value.

## Data Model

Private plan/v1 binds source and installed digests, environment, workload classes, snapshots, permissions, model, effort, cache mode, order, controls, hidden faults, valid alternatives, seed, draws, power target, effect size, observation window, limits and decision contrast. Assignment rows record assigned, started, mode observed, first and final acceptance, omissions, regressions, reopenings, rework, interventions by cause, approvals, execution and waiting times. Link response and service IDs to role, attempt, token classes, tool volume, human time, infrastructure, measurement coverage and price basis.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Use private tables over authorized results and preregistered assignments. Return failure, inconclusive, local-only or eligible for owner review with denominators and exclusions. Compute regular price C as disjoint recurring expenses divided by unique fully accepted results. Include preparation, failed work, coordination, checks, recovery, indexing, experiments, review and maintenance. Report pilot expenditure and full price including allocated one-time costs separately. Freeze H as the larger of the baseline noise bound and (one-time investment including pilot plus risk reserve) divided by conservative future acceptances. Never charge a cost twice. Use a single verified cost basis per contrast. In each draw resample paired whole tasks with replacement within class and cache strata at original sizes. Compute absolute savings as control C minus candidate C. Use sorted nearest ranks ceil(p times draw count) at p = 0.025 and 0.975. Define noise as the 0.95 nearest rank of absolute differences from identically resampled ordinary versus ordinary trials. Freeze a minimum independent pair count per stratum, maximum added delay, draw count and positive conservative acceptance forecast before disclosure. Withhold the tail estimate below that minimum. Missing thresholds, undefined draws, incompatible units or a missing positive forecast prohibit promotion. Report break-even volume for positive savings if the forecast is missing. Repeat both arms once for an external disruption only within budget and retain all incurred costs.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given interface, documentation, repair and multi-task closure fixtures with a hidden fault and correct alternative, when evaluated, then a control missing the fault or rejecting the alternative blocks the series.
- [ ] AC-02 | REQ-02 | Invariant. Given independent paired clean sessions, when evaluated, then median and interquartile range of absolute paired price gaps are shown and the 95th percentile is withheld below the preregistered minimum or when that minimum is missing.
- [ ] AC-03 | REQ-03 | Invariant. Given a fixed budget and target probability of detecting a useful effect above H, when evaluated, then resampling whole baseline tasks selects a feasible sample size or labels the series exploratory.
- [ ] AC-04 | REQ-04 | Invariant. Given full permitted reading, preset sections and targeted requests, when evaluated, then all permutations are balanced, mandatory inputs agree and a different ordinary practice has a separate control.
- [ ] AC-05 | REQ-05 | Invariant. Given cold, repeated and unknown cache states or a mode violation, when evaluated, then each is reported separately and assigned costs remain in the primary population.
- [ ] AC-06 | REQ-06 | Invariant. Given several promising changes, when evaluated, then single-factor trials and removal of doubtful contributors precede a frozen joint contrast on an untouched reserve.
- [ ] AC-07 | REQ-07 | Invariant. Given one acceptance per arm with control costs 8 plus 1 stopped and candidate costs 6 plus 5 stopped, when evaluated, then prices are 9 and 11, reversing the apparent saving.
- [ ] AC-08 | REQ-08 | Invariant. Given the only accepted flag loses its independent evidence, when evaluated, then all expenses remain, the denominator is zero and price is undefined.
- [ ] AC-09 | REQ-09 | Invariant. Given unverified subscription prices or labor rates, when evaluated, then tokens, human and infrastructure time remain separate without invented payments.
- [ ] AC-10 | REQ-10 | Invariant. Given a fixed seed and complete observations, when evaluated, then the 95 percent interval recomputes both ratios of sums in every draw and undefined draws prevent promotion.
- [ ] AC-11 | REQ-11 | Invariant. Given equal bounds, worse first or full acceptance, new regressions, more rework, missed defects, delay beyond the frozen limit or an absent limit or reduced autonomy, when evaluated, then no adoption is recommended.
- [ ] AC-12 | REQ-12 | Invariant. Given a stale rule, unauthorized transfer, missed approval, critical failure or spent budget, when evaluated, then further attempts stop and prior expenses remain.
- [ ] AC-13 | REQ-13 | Invariant. Given a local advantage that fails to transfer, when evaluated, then the finding remains local and export stays disabled.
- [ ] AC-14 | REQ-14 | Invariant. Given a costly outlier and audited ordinary outcomes, when evaluated, then the primary result retains the outlier alongside a leave-one-out result, audit miss rate, duplicate rate, tested hypothesis share, level costs and realized net benefit.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11 · REQ-12 → AC-12 · REQ-13 → AC-13 · REQ-14 → AC-14

## Risks

Selection bias is likely if stopped assignments disappear. Register the entire population first and reconcile response identities across reports. Undefined prices or uncertain allocations prevent promotion.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Keep ordinary practice and record a negative or inconclusive decision. Preserve the sealed reserve until authorized disclosure | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
3. PASS — 14 numbered requirements use observable SHALL clauses.
4. PASS — All 14 requirement and acceptance pairs are linked in both directions.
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
