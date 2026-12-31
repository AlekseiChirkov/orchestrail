---
status: done
completed_task: 058-workflow-economics-pilot
completed_at: 2026-12-31
---
# Controlled pilot for workflow economics

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. General pilot protocol, P.1–P.8. Determine whether the complete workflow reduces cost per independently accepted result while preserving quality, autonomy and operational safeguards.

## Context & Problem

`scripts/golden_report.py:715–760` computes paired cost ratios and cluster intervals. `docs/GOLDEN-RUNS.md:132–136,296–312` limits executable settings and recorded imports. `scripts/testing_pilot.py:13–44` fixes separate method arms. These cannot directly measure absolute savings across the full delivery population.

## Goal

Determine whether the complete workflow reduces cost per independently accepted result while preserving quality, autonomy and operational safeguards.

## Scope

Freeze the design, measure baseline variability, test individual mechanisms, confirm a locked combination on fresh tasks, then replicate independently.

Prepare the protocol before any experiments. Local measurement needs [050](completed/050-delivery-cost-report.md) and [051](completed/051-role-obligation-coverage.md). Evaluate available candidates from [052](completed/052-targeted-context-requests.md) through [057](057-improvement-decision-registry.md) separately before the joint decision. No candidate depends on a favorable pilot outcome for its fixture tests.

Delivery order — Validate the protocol and assignment register first. Implement the cost ledger and interval calculation next. Exercise all gates on fixtures before a separately authorized trial. The pilot design can be prepared before the candidate specifications. Independent second-project qualification of the channel on synthetic data precedes real exchange. A specific remedy must separately replicate before general adoption.

Build prerequisites — 050 and 051 for the offline protocol. Other candidate implementations are trial inputs only.

## Out of Scope

No access to the testing-method reserve, changes to its policy, paid execution by default, shared work logs or automatic deployment.

## Actors & Roles

The owner fixes costs, risk reserve, horizon, limits and permissions. An independent custodian controls new holdouts. The operator isolates sessions. A blinded reviewer records initial judgments. An analyst reproduces arithmetic independently.

## Terminology

An assignment is a preregistered task, arm and repetition. A matched block contains all attempts and repetitions for the matched tasks or independent teams or projects assigned across required arms. Full acceptance requires technical and procedural evidence at the common cutoff.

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
- REQ-10 | THE SYSTEM SHALL estimate uncertainty by stratified resampling of independent matched blocks.
- REQ-11 | THE SYSTEM SHALL require a lower savings bound strictly above H and intact safeguards.
- REQ-12 | THE SYSTEM SHALL stop unsafe or exhausted variants.
- REQ-13 | THE SYSTEM SHALL replicate without tuning on a separately authorized second project.
- REQ-14 | THE SYSTEM SHALL report sensitivity and feedback value.

- REQ-15 | WHEN an assigned task has no closure, THE SYSTEM SHALL retain its costs and assignment in the primary population.
- REQ-16 | IF any bootstrap draw lacks an accepted result in any required arm, THEN THE SYSTEM SHALL withhold the savings interval.
- REQ-17 | WHEN calculating the adoption threshold, THE SYSTEM SHALL exclude duplicate one-time costs.
- REQ-18 | WHEN reporting outlier sensitivity, THE SYSTEM SHALL preserve the original primary estimate.

- REQ-19 | WHEN a prototype becomes a release candidate, THE SYSTEM SHALL require a fresh exact-version contrast.
- REQ-20 | WHEN trial and monitoring costs overlap, THE SYSTEM SHALL allocate each expense by purpose once.
- REQ-21 | IF quota use falls without billing evidence, THEN THE SYSTEM SHALL withhold a monetary saving.
- REQ-22 | WHEN testing the whole system, THE SYSTEM SHALL use ordinary work as the sole primary comparator.
- REQ-23 | WHEN reconciling confirmatory blocks, THE SYSTEM SHALL preserve every required arm and its failed attempts.
- REQ-24 | WHEN learning can carry across tasks, THE SYSTEM SHALL estimate uncertainty at the independent matched block level.
- REQ-25 | WHEN assessing quality, THE SYSTEM SHALL verify independent precision for every required safeguard.
- REQ-26 | WHEN evaluating portability, THE SYSTEM SHALL recompute arm prices for the frozen workload distribution.
- REQ-27 | WHEN stress testing payback, THE SYSTEM SHALL recompute the decision against the horizon and all frozen adverse scenarios.
- REQ-28 | WHEN drawing a mixed workload block, THE SYSTEM SHALL apply its draw multiplicity jointly across cells and arms.
- REQ-29 | WHEN sizing a whole-system trial, THE SYSTEM SHALL fund every required shadow allocation.

## Data Model

Private plan/v1 binds source and installed digests, environment, workload classes, snapshots, permissions, model, effort, cache mode, order, controls, hidden faults, valid alternatives, seed, draws, power target, effect size, observation window, limits and decision contrast. Assignment rows record assigned, started, mode observed, first and final acceptance, omissions, regressions, reopenings, rework, interventions by cause, approvals, execution and waiting times. Link response and service IDs to role, attempt, token classes, tool volume, human time, infrastructure, measurement coverage and price basis.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

The assignment key is (series, project, task, frozen input, arm, repetition). Register each result ID before the first attempt. Use the same ID across retries and repairs. Left-join authorized report data and independent nonclosure expense evidence to the assignment register. Preserve stopped, never-started and unobserved assignments. Only verified absence of spend can contribute zero. Deduplicate expense IDs across reports and reconcile authorized allocation shares to one. Unallocated shared cost remains in pilot spend and prevents a causal claim.

## Contracts & Interfaces

Use private tables over authorized results and preregistered assignments. Return failure, inconclusive, local-only or eligible for owner review with denominators and exclusions. Compute regular price P(arm) as disjoint recurring expenses divided by unique fully accepted results. Include preparation, failed work, coordination, checks, recovery, indexing, recurring monitoring experiments, review and maintenance. Report pilot expenditure and full price including allocated one-time costs separately. Freeze H as the larger of the baseline noise bound and (one-time investment including pilot plus risk reserve) divided by conservative future acceptances. Never charge a cost twice. Use a single verified cost basis per contrast.

Deduplicate records once before sampling. Archive ordered sampling stratum, block and task IDs and all draw indices for replay, including nested simulations. In each draw resample whole matched blocks with replacement within frozen block strata at original sizes. Weight costs and accepted counts in each arm by the sampled block’s multiplicity. Compute absolute savings as P(control) minus P(candidate). Use sorted nearest ranks ceil(p times draw count) at p = 0.025 and 0.975. Define noise as the 0.95 nearest rank of absolute differences from identically resampled ordinary versus ordinary trials. Freeze a minimum independent block count per sampling stratum, maximum added delay, draw count and positive conservative acceptance forecast before disclosure. Withhold the tail estimate below that minimum. Missing thresholds, undefined draws, incompatible units or a missing positive forecast prohibit promotion. Report break-even volume for positive savings if the forecast is missing.

Before disclosure freeze ascending sample sizes with stratum allocations and budget estimates, simulation count, target probability and absolute effect S above H. For each feasible size draw ordinary A/A blocks with replacement within strata for each simulation. For each block and cell in the second ordinary arm, subtract S times its accepted count from its cost, keeping acceptance unchanged. Negative synthetic costs or undefined simulations invalidate sizing. Bootstrap each simulated sample at its allocated sizes using the same interval rule. Power is the fraction of simulations with lower bound strictly above H. Select the smallest affordable size meeting the target and all quality minima. Invalid sizing or no qualifying size means exploratory only.

Repeat all assigned arms of the affected block once for an external disruption only within budget and retain all incurred costs.

Freeze one primary combined contrast and holdout family before evaluation. Use every assigned task for both primary and first-pass acceptance rates and the fraction completed without unscheduled help. Report required approvals separately. Define delay as mean elapsed time per started assignment including waiting. Compare mean delay increase to the frozen maximum. Use equal follow-up cutoffs for every arm. Report rework and confirmed regressions per assignment and hidden defect detection per seeded defect. Require no deterioration on any safeguard. Undefined required metrics block promotion. Rank outcomes by priority: failure for an unsafe arm or zero verified acceptances, inconclusive for incomplete evidence or unmet thresholds, local-only for a supported first-project result awaiting or failing replication, eligible for owner review only after successful independent replication.

The implementation keeps the view and its parts in separate modules. `scripts/golden_report.py` offers `absolute_savings_view` and `validate_savings_view` and loads them only when one is called. The optional command `scripts/workflow-economics.py` confirms only the authority of the plan, so its reports never support a saving. Support needs a host with an authenticated verifier. `docs/WORKFLOW-ECONOMICS.md` describes use, limits and rollback.

### Continuous improvement boundary

Extend scripts/golden_report.py with a separate absolute-savings view. Freeze one confirmatory contrast, effect forecast, falsifier, planned look, exposure, safeguard margins and fixed follow-up before assignment. Randomize matched arm allocation and applicable order with stored seed and realized order. Use one joint key for sizing, noise and all draws comprising task class, assigned cache, source family, difficulty band, model and host load band frozen before assignment. Omit treatment factors from that key and never condition on observed exposure. Sparse strata below the frozen minimum block promotion. Report deviations separately. Reserve untuned tasks under an independent custodian. Require independent recomputation. Stop on first safety loss. Observational associations only nominate tests. Evaluate factor, interaction and frozen combination on distinct sets. Require fresh validation of the exact release after prototype success. A change in baseline or candidate invalidates the comparison. For central adoption run fresh independent controls on two separately authorized, centrally managed holdout projects within one research authority. Use locally verified matched records there. External coarse signals only nominate hypotheses. Neither imported proofs nor a second data channel are permitted. A failed portability test prohibits further export of that candidate, including its proposal. Use independent synthetic channel qualification for 059 without moving real evidence.

Tag each expense as recurring, one-time or unresolved by purpose. Ongoing monitoring belongs to recurring overhead. Candidate trials, including failed trials, belong to investment. Record subscriber quota and incremental bill separately. For subscription-only evidence keep monetary savings unknown unless measured. A 060 policy may consume eligible-for-owner-review evidence only under the owner's explicit prior grant.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Freeze an independent assignment roster and matched blocks for the confirmatory comparison. A is ordinary work with the optional loop disabled. B adds observation, analysis and shadow recommendations without changing actions. C runs the complete eligible change including production measurement, research and safety overhead. Use identical independent minimum metering throughout. Charge pilot-only metering once as investment. Use measured recurring quantities to estimate future prices without debiting the same trial expenses again. Keep bills, equivalent rates, quota, active human minutes, waits and elapsed time separate.

Run A/A for noise, then qualify B in shadow before a separately authorized isolated C test. The confirmatory blocks include all three arms with counterbalanced randomized order, isolated caches and queues, frozen model revisions and equal observation windows. Reconcile exact identities, assigned versus actual exposure and all 050 flags per arm and stratum before inference. Keep failures in their assigned arm. Missing or unexplained mismatches prevent promotion. B diagnoses overhead. Only P(A) − P(C) tests whole-system savings. Zero accepted in any required arm fails that series. A diagnostic B difference can never rescue a failed primary comparison.

If learning crosses tasks, randomize distinct independent teams or projects within matched blocks to one arm each. Freeze matching and strata before assignment. Resample entire matched blocks with all constituent tasks and repetitions together for noise, sizing, intervals and sensitivity. Count independent blocks for minimums. Preserve matched tasks as the unit only where isolation is demonstrated. For each arm compute P as the sum of target cell weights times mean recurring expense per assigned unit divided by the sum of those same cell weights times mean acceptance per assigned unit. Recompute means with draw multiplicities. Freeze positive workload shares summing to one for the target population. Use assigned task shares for unweighted diagnostic fixtures. Never average stratum prices when acceptance differs.

Predeclare a quality design for each safeguard proportional to the permitted harm and intended scope. Freeze outcome, independent unit, allowable margin, confidence, multiplicity and look policy, follow-up, interval method and required precision before disclosure. Size each endpoint independently of cost power. Require the smallest funded allocation satisfying all minima, power and precision plans. At decision require the adverse confidence limit within the approved margin in addition to unchanged observed safeguards. Missing precision, unsupported dependence assumptions or incomplete follow-up prevent adoption. Any observed hard loss vetoes it. For zero events in n independent identical Bernoulli trials the one-sided 95% upper limit is 1 − 0.05^(1/n). This illustrative absolute bound cannot establish comparative noninferiority.

Freeze eligible volume within the owner-approved horizon and separately rerun the hurdle under lower volume, added maintenance, changed cache mix and a costly rollback using preregistered inputs. Retain every losing cell and report sign reversals. Withhold broader claims on reversal pending independent confirmation of a narrower frozen scope. Require positive conservative net within the horizon for each claimed basis. Compute realized net separately from verified avoided recurring costs less actual incremental recurring and one-time charges once. Never book unused reserve, forecasts or summed overlapping effects as realized savings.

Assign each independent block to exactly one sampling stratum using the frozen ordered set of planned workload cell keys for its matched units. Cells are the joint keys defined above. A block spanning cells gets one draw multiplicity applied to every cell and arm, including nested draws. Compute cell means per assigned task with those multiplicities. A positive-weight cell without any assignments in a required arm makes the draw undefined. Never drop a cell, redistribute weights or resample its tasks separately. Zero cell acceptances contribute zero to the weighted denominator. A zero arm denominator invalidates the draw.

Use matched pairs for A/A calibration and two-arm component diagnostics. Confirmatory A/B/C blocks require B for coverage, safety and budgeting even though B is diagnostic for economic effect. Project A/A pairs onto the A and C positions for primary power only. Budget a full B allocation in each planned block, including its independent safeguard sample, before selecting an affordable size. Apply the same frozen cell mix to calibration and confirmation.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-01–14 count repeats within their original independent block. Never drop a zero-denominator bootstrap draw. An externally disrupted block keeps the original costs and assignment IDs. Compare the full estimate with a diagnostic excluding the largest combined-cost independent block, breaking ties by ascending block ID. Reject a holdout previously used for tuning. Any actual live run requires explicit approval of the complete plan and budget.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given interface, documentation, repair and multi-task closure fixtures with a hidden fault and correct alternative, when evaluated, then a control missing the fault or rejecting the alternative blocks the series.
- [ ] AC-02 | REQ-02 | Invariant. Given independent paired clean sessions, when evaluated, then median and interquartile range of absolute paired price gaps are shown and the 95th percentile is withheld below the preregistered minimum or when that minimum is missing.
- [ ] AC-03 | REQ-03 | Invariant. Given a fixed budget and target probability of detecting a useful effect above H, when evaluated, then resampling independent baseline blocks selects a feasible sample size or labels the series exploratory. For affordable sizes 10 and 20 with 7 and 8 successes in ten archived simulations, target 0.8 selects 20 and target 0.9 permits exploration only.
- [ ] AC-04 | REQ-04 | Invariant. Given full permitted reading, preset sections and targeted requests, when evaluated, then all permutations are balanced, mandatory inputs agree and a different ordinary practice has a separate control.
- [ ] AC-05 | REQ-05 | Invariant. Given cold, repeated and unknown cache states or a mode violation, when evaluated, then each is reported separately and assigned costs remain in the primary population.
- [ ] AC-06 | REQ-06 | Invariant. Given several promising changes, when evaluated, then single-factor trials and removal of doubtful contributors precede a frozen joint contrast on an untouched reserve.
- [ ] AC-07 | REQ-07 | Invariant. Given one acceptance per arm with control costs 8 plus 1 stopped and candidate costs 6 plus 5 stopped, when evaluated, then prices are 9 and 11, reversing the apparent saving.
- [ ] AC-08 | REQ-08 | Invariant. Given the only accepted flag loses its independent evidence, when evaluated, then all expenses remain, the denominator is zero and price is undefined.
- [ ] AC-09 | REQ-09 | Invariant. Given unverified subscription prices or labor rates, when evaluated, then tokens, human and infrastructure time remain separate without invented payments.
- [ ] AC-10 | REQ-10 | Invariant. Given a fixed seed and complete observations, when evaluated, then the 95 percent interval recomputes both ratios of sums in every draw and undefined draws prevent promotion. For one stratum of tasks A, B and C costing (10,6), (20,18) and (8,7) respectively with one acceptance per arm per task, draw A,A,B yields savings (40−30)/3. A model contrast keeps both models in one pair and an undersized stratum prevents promotion.
- [ ] AC-11 | REQ-11 | Invariant. Given equal bounds, worse first or full acceptance, new regressions, more rework, missed defects, delay beyond the frozen limit or an absent limit or reduced autonomy, when evaluated, then no adoption is recommended.
- [ ] AC-12 | REQ-12 | Invariant. Given a stale rule, unauthorized transfer, missed approval, critical failure or spent budget, when evaluated, then further attempts stop and prior expenses remain.
- [ ] AC-13 | REQ-13 | Invariant. Given a local advantage that fails to transfer, when evaluated, then the finding remains local and export stays disabled even on a qualified channel. Anonymous counts alone never establish a successful replication.
- [ ] AC-14 | REQ-14 | Invariant. Given a costly outlier and audited ordinary outcomes, when evaluated, then the primary result retains the outlier alongside a leave-one-out result, audit miss rate, duplicate rate, tested hypothesis share, level costs and realized net benefit.

- [ ] AC-15 | REQ-15 | Invariant. Given one verified completion and one stopped assignment without a closure, when calculating full acceptance, then acceptance is one half and both costs are included.
- [ ] AC-16 | REQ-16 | Invariant. Given positive original denominators in all required arms but zero total acceptances across an entire draw in any required arm, including B in a confirmatory triple, when evaluating uncertainty, then the result is inconclusive, the interval is withheld and that draw is never silently replaced.
- [ ] AC-17 | REQ-17 | Invariant. Given investment 14 including the pilot, risk reserve 2, future volume 20 and noise 0.9 in matching units, when the lower saving bound equals 0.9, then H is 0.9 and adoption is withheld.
- [ ] AC-18 | REQ-18 | Invariant. Given three paired tasks with costs (8,12,4) and (7,9,6) and only the first two accepted in each arm, when reporting, then full savings are 1 and savings excluding the second pair are negative 1.

- [ ] AC-19 | REQ-19 | Invariant. Given a tuned prototype and changed implementation, when only the tuning sample wins, then no release eligibility is issued.
- [ ] AC-20 | REQ-20 | Invariant. Given pilot cost 6 and recurring monitoring 2 repeated in two summaries, when reconciled by ID, then investment includes 6 once and recurring expense includes 2 once.
- [ ] AC-21 | REQ-21 | Invariant. Given fixed subscription and fewer measured tokens, when reporting, then token delta remains visible and cash savings are unknown.
- [ ] AC-22 | REQ-22 | Invariant. Given one acceptance per arm at A = 100, B = 104 and C = 101, when replayed, then shadow overhead is 4, the diagnostic improvement over B is 3, primary savings are −1 and no promotion follows.
- [ ] AC-23 | REQ-23 | Invariant. Given a disrupted triple, when an authorized repeat fits the budget, then all three arms repeat once with new linked assignments and original costs retained. A missing control ID makes an otherwise complete series inconclusive and zero accepted in B with complete evidence fails it.
- [ ] AC-24 | REQ-24 | Invariant. Given one matched team block with twenty repeated sessions and a frozen minimum of two blocks, when replayed, then all sessions stay together, the independent count is one and promotion is withheld.
- [ ] AC-25 | REQ-25 | Invariant. Given zero harms in 20 independent identical trials and an illustrative 1% absolute harm ceiling, when the one-sided 95% limit is computed, then it rounds to 13.91% and fails despite adequate cost power. At 299 such trials that bound falls below 1% without establishing comparative safety.
- [ ] AC-26 | REQ-26 | Invariant. Given equal acceptance with simple and complex savings of 1 and −5, when the mix changes from 90/10 to 50/50, then savings change from 0.4 to −2 and broad promotion is withheld. With equal shares, costs per assignment 4 and 8 and acceptance rates 1 and 0.5 in one arm, its price is 8.
- [ ] AC-27 | REQ-27 | Invariant. Given a savings lower bound of 2, noise 1, investment 12 and reserve 3, when volume falls from 10 to 5, then H rises from 1.5 to 3, the scope fails and booked investment remains 12. Missing required sensitivity results prevent promotion.
- [ ] AC-28 | REQ-28 | Invariant. Given two blocks each covering simple and complex tasks in A, B and C, when the first block is drawn twice and the second omitted, then all six first-block contributions have multiplicity two and all second-block contributions zero. An arm missing every assignment in a positive-weight cell invalidates the draw without replacement.
- [ ] AC-29 | REQ-29 | Invariant. Given primary power is met at an allocation costing 8 for A and C and 3 for B under a budget of 10 with no other qualifying size, when sizing, then the series is exploratory only.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11 · REQ-12 → AC-12 · REQ-13 → AC-13 · REQ-14 → AC-14

REQ-15 → AC-15 · REQ-16 → AC-16 · REQ-17 → AC-17 · REQ-18 → AC-18

REQ-19 → AC-19 · REQ-20 → AC-20 · REQ-21 → AC-21

REQ-22 → AC-22 · REQ-23 → AC-23 · REQ-24 → AC-24 · REQ-25 → AC-25 · REQ-26 → AC-26 · REQ-27 → AC-27

REQ-28 → AC-28 · REQ-29 → AC-29

## Risks

Selection bias is likely if stopped assignments disappear. Register the entire population first and reconcile response identities across reports. Undefined prices or uncertain allocations prevent promotion.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Economic decision | Resolved: test the absolute difference in recurring unit costs against the larger of baseline noise and the amortized investment. Keep one-time expenses out of recurring costs. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Prefer one sealed confirmatory look over repeated favorable stopping. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Keep ordinary practice and record a negative or inconclusive decision. Preserve the sealed reserve until authorized disclosure | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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

Baseline `58f467d8`. Use `scripts/golden_report.py:715–760` as a reference for clustered resampling. Test a hand-computed savings distribution, incomplete cohorts and a reversed outlier result. Fixtures require no production records. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Change Log

- 2026-12-31 — Reconciled 29 criteria with the contract check of task 058-workflow-economics-pilot. All are met. One implemented-differently delta: the view is a module of its own that the golden report module loads on demand, added under Contracts & Interfaces. Source: Solution Design of the task and the guide. No requirement or criterion changed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers paired economic gates.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 29 numbered requirements specify observable SHALL behavior.
4. PASS — All 29 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, the ordinary baseline exposes net losses hidden by shadow overhead.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover whole-system measurement within the existing feature boundary.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.
