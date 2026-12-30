---
status: done
completed_task: 050-delivery-cost-report
completed_at: 2026-12-30
---
# Local cost and acceptance report for a delivery

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O1 of revision R2. Explain the resources consumed and independently accepted results of a selected closure without losing failed work or changing delivery.

## Context & Problem

`workflows/retro.md:44–145` snapshots all runs before project filtering and writes the ordinary report to the store at lines 458–462. `scripts/usage_telemetry_report.py:297–340,633–656` already reconciles responses within a corpus. `scripts/usage_telemetry_outcomes.py:90–194` verifies acceptance revisions but cannot recognize a parent total mislabeled as a separate attempt.

## Goal

Explain the resources consumed and independently accepted results of a selected closure without losing failed work or changing delivery.

## Scope

First implement a pure transformation. Then connect the existing retrospective loader. Add optional producer fields only for gaps demonstrated by a reconciliation of authorized runs.

Start with synthetic data. No dependency on a testing-method rollout. Supply the binding to [054](../054-finalization-event-recovery.md) and the reports to [055](../055-independent-retrospective-review.md) and [058](../058-workflow-economics-pilot.md).

Delivery order — Reconcile synthetic responses, bind quality evidence, connect the loader, then verify compatibility and identify any missing producer fields.

Build prerequisites — None.

## Out of Scope

No second log reader, live collection activation, provider calls, archive repair, new shared store or change to pricing arithmetic.

## Actors & Roles

The owner selects the project and authorizes a frozen inventory. A preparer verifies closure and evidence outside the loader. Only /retro reads the run store. A reviewer independent of the work verifies every required decision against original evidence and assigned authority.

## Terminology

A result is a preregistered work assignment retained across retries and reopening. A response is identified by provider, provider scope and response ID. A parent subtotal describes its covered responses.

## Requirements

- REQ-01 | THE SYSTEM SHALL reject delivery selection combined with date, pipeline or limit filters before reading any run.
- REQ-02 | THE SYSTEM SHALL restrict selection to authorized exact project and run pairs.
- REQ-03 | THE SYSTEM SHALL deduplicate identical responses and exclude inclusive totals.
- REQ-04 | THE SYSTEM SHALL quarantine conflicting identities and unexplained overlaps.
- REQ-05 | THE SYSTEM SHALL count only unique results with complete independent technical and procedural evidence.
- REQ-06 | THE SYSTEM SHALL apply the latest verified quality revision at the cutoff.
- REQ-07 | THE SYSTEM SHALL withhold comparisons for incomplete evidence.
- REQ-08 | THE SYSTEM SHALL preserve the coverage limits of usage evidence.
- REQ-09 | THE SYSTEM SHALL separate billed amounts, dated estimates and resource quantities.
- REQ-10 | THE SYSTEM SHALL retain every stopped attempt independently of the last leaf summary.
- REQ-11 | THE SYSTEM SHALL preserve the previous invocation and evidence threshold.

- REQ-12 | WHEN an expected attempt is missing, THE SYSTEM SHALL report incomplete coverage even if all observed responses are priced.
- REQ-13 | WHEN a result reopens, THE SYSTEM SHALL retain a single result identity across closure generations.
- REQ-14 | IF a report write was interrupted, THEN THE SYSTEM SHALL reconcile the destination before publishing.
- REQ-15 | WHEN a closure includes unsuccessful assignments, THE SYSTEM SHALL include their verified expenses in the price per accepted result.

- REQ-16 | WHEN a phase signal arrives before closure, THE SYSTEM SHALL project expenses without granting acceptance.
- REQ-17 | IF observation fails, THEN THE SYSTEM SHALL keep the task independent of capture.
- REQ-18 | WHEN terminal status changes, THE SYSTEM SHALL retain the assignment history.
- REQ-19 | WHEN computing a delivery price, THE SYSTEM SHALL require independent resolution of every required decision.
- REQ-20 | WHEN reconciling a population, THE SYSTEM SHALL expose coverage gaps within each planned group.
- REQ-21 | WHEN new quality evidence changes acceptance, THE SYSTEM SHALL issue a predecessor-linked correction.

## Data Model

Binding key (project, task, generation) carries spec, mode, closure reference, source and workflow revisions, cutoff, observation end, exact project paths, expected runs with parents, attempts and obligations. Attempts carry result, run, role, phase, reason, status, actual model/version/effort and response keys. Record ordinary input, cache writes and reads by class, output, tool and reread bytes, work and wait intervals, index, review, repair and maintenance. Quality revisions bind result, delivery revision, contract, obligation, reviewer, decision, authority and evidence digest. Select the highest independently verified decision sequence per obligation observed by cutoff. Equal sequence conflicts block acceptance. Preserve technical outcome, required approvals, first pass, rework, interventions by cause and later defects.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, source and delivery revisions are full Git object IDs, report and quality revisions are positive sequence numbers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

The proposed delivery/v1 envelope uses project_id, task_id and generation as the immutable event key. A positive generation is assigned once per verified closure. Each assignment has a result_id stable through reopening and a frozen set of required obligation IDs. Each attempt has a distinct attempt_id unique within project_id and a nullable parent_attempt_id. The attempt tree must be acyclic. Use independent lists for expected attempts and observed attempts. A shared expense has a single expense_id and an explicit coverage set. Each price basis has its own totals.

Reconciled 2026-12-30: the delivery envelope does not record the attempt reason, model version, effort, first pass, rework or interventions by cause, and it refuses unknown fields. The report identifies the closure by its binding digest and holds no separate closure status. No requirement or criterion depends on these fields. Add them only for a gap shown by authorized runs, as Scope states.

## Contracts & Interfaces

Proposed /retro --delivery BINDING --project ROOT. Validate owner, size against configured bounds, schema, immutable bytes and authorization before opening the store. Pass selected fields by stream to a pure transform in scripts/retro_delivery.py. Use the existing signed frozen-manifest analysis and complete archive validation in scripts/usage-report-publish.py:20–40,95–136. A digest alone grants no authority. Publish versioned local JSON and a summary outside the store by atomic no-replace, linked to the previous report. Report known totals, conflicts, missing fields and reasons, accepted count, closure status and comparability. Retain originals through the agreed dispute window unless earlier deletion is mandatory. Delete temporary extracts after review.

Return status invalid before selection for rejected inputs. Otherwise return a private report with status provisional or complete, missing and unexpected IDs, verified counts, known cost, accepted count, nullable price and exclusion reasons per basis.

Use the last verified revision per obligation on the same delivered object and contract. A pending dispute prevents comparison. Missing quality never discards observed spend. For each price basis, sum all unique disjoint in-scope costs, including failures, cancellations, stops, retries and shared charges once. Divide by distinct fully accepted result IDs. Use null for a zero denominator or incomplete numerator or unresolved quality, with known subtotals retained. A zero denominator is a failed economic outcome even on a complete report. Publish with a predecessor digest and input digest. Resolve conflicts before appending a new version.

### Continuous improvement boundary

Add an optional source adapter in scripts/usage_telemetry_outcomes.py for assignment/v1, distinct from the closure report. At intake mint project-local result_id before work. Bind release, root, parent, depth, assignment revision and start status. On each phase boundary emit bounded signal/v1 (result_id, attempt, writer epoch, sequence, phase, outcome code, resource and expense IDs, observed time, policy revision). Cover intake, research, requirements, drafting, architecture, planning, decomposition, model and role selection, context, coding, testing, independent checks, repair, approval, merge, finalization, operation and reopen. Source adapters only enqueue typed fields, never prompt bodies. Require local collection consent. On contention or capacity loss drop without waiting, expose gaps by expected phases, watermarks and independent assignment inventory. Absent inventory means unknown coverage. Preserve ordinary nonblocking log writes. Forbid pipeline reads and any additional adapter access to the log store per `rules/contract-run-log.md:69–75`. Only post-run retro can enrich the view. 058 owns experimental assignment, referencing the same result_id.

[Shared contract and scenarios](../../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Reconcile the independently frozen assignment list before checking observed attempts. Publish private ID sets and counts for assigned, started, observed, priced by basis, quality resolved and accepted, plus overlapping cancellation, interruption and reopening flags. Cross-tabulate by planned arm, phase, class and model, retaining unknowns, actual model deviations and unmatched IDs. A verified nonstart contributes zero only with independent proof of no work. Preserve every other missing amount as unknown.

For each assignment and aggregate expose inventory, usage, attribution, valuation by basis, independent decisions, exposure and follow-up as complete, incomplete or unknown with evidence or reason. An observed gap dominates uncertainty. Require complete applicable flags at the common cutoff for comparison. Applicability comes from the frozen protocol. Keep unaffected descriptive measures. Reconcile expense shares to exactly one before pricing. Implement the following synthetic cases before connecting the loader.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-03–07 cover cost and quality separately. A response assigned to unrelated attempts is a conflict even when the amounts match. An aggregate without itemization can supply a single known total only when its scope is verified and disjoint. A missing run cannot be inferred from dates. For an older installation, disable new fields until reader compatibility is proven.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a delivery and a limit, when evaluated, then no store access occurs and an argument error is returned.
- [ ] AC-02 | REQ-02 | Invariant. Given equal task numbers in different projects and authority for only part of a shared store, when evaluated, then the full-store scan is refused unless an authorized isolated corpus is provided.
- [ ] AC-03 | REQ-03 | Invariant. Given child amounts 2 and 3, a duplicate of the first, parent subtotal 5 and failed retry 4 with a distinct response, when evaluated, then the known total is 9 and a separate coordinator response of 1 raises it to 10.
- [ ] AC-04 | REQ-04 | Invariant. Given different amounts for the same response or an unknown parent breakdown, when evaluated, then both claims remain visible and no saving is asserted.
- [ ] AC-05 | REQ-05 | Invariant. Given cost 9 and an accepted flag missing its independent decision or mandatory approval, when evaluated, then cost remains 9, the denominator is zero and the price is undefined.
- [ ] AC-06 | REQ-06 | Invariant. Given a verified acceptance followed by a verified revocation, when evaluated, then the later report removes the result and preserves the earlier report and costs.
- [ ] AC-07 | REQ-07 | Invariant. Given an open parent, unstable lint snapshot, unmatched attempt or missing price, when evaluated, then the report names the gap and is provisional.
- [ ] AC-08 | REQ-08 | Invariant. Given disabled collection or only an authorized aggregate, when evaluated, then no collection is enabled and no role allocation is inferred.
- [ ] AC-09 | REQ-09 | Invariant. Given a subscription without a verified tariff and overlapping waits [1,5) and [3,7) on one clock, when evaluated, then the wait union is 6 and no payment is inferred.
- [ ] AC-10 | REQ-10 | Invariant. Given a stop and resume with only the latest leaf-quality row available, when evaluated, then missing attempts are identified against the inventory and collection failure cannot block delivery.
- [ ] AC-11 | REQ-11 | Invariant. Given ordinary filters and a selected corpus below five runs, when evaluated, then the old mode has identical output and the new findings are labeled weak evidence.

- [ ] AC-12 | REQ-12 | Invariant. Given a frozen list A, B and only a priced A, when the report is built, then B appears in missing attempts, A remains in known cost and comparison is disabled.
- [ ] AC-13 | REQ-13 | Invariant. Given two generations for the same result, when the later decision revokes acceptance, then both reports remain available and the current result contributes zero acceptances.
- [ ] AC-14 | REQ-14 | Invariant. Given a persisted report with a lost acknowledgement, when the same authorized snapshot is submitted again, then the saved revision is returned without adding another report.
- [ ] AC-15 | REQ-15 | Invariant. Given one verified accepted assignment costing 6 and a separate stopped assignment costing 5 in the same complete scope, when priced together, then the denominator is one and the price is 11.

- [ ] AC-16 | REQ-16 | Invariant. Given a blocked run costing 4 and a repeated signal, when projected, then spend is 4 and accepted count is zero until separate verified closure.
- [ ] AC-17 | REQ-17 | Invariant. Given a full queue at design or test time, when the task advances, then ordinary logging continues with zero adapter log reads, no retry delays the task and missing coverage prohibits savings claims.
- [ ] AC-18 | REQ-18 | Invariant. Given cancellation, failed attempts, quota stops, owner intervention, rejection or a late defect, when reconciled, then each retained expense appears once and a reopened result loses current acceptance.
- [ ] AC-19 | REQ-19 | Invariant. Given disjoint costs 10 and 20, the first result accepted and all other checks complete, when the second decision is absent, rejected or accepted, then known spend stays 30 and prices are respectively null, 30 and 15.
- [ ] AC-20 | REQ-20 | Invariant. Given a wholly missing control assignment, a repeated inclusive subtotal and a candidate with measured tokens but no bill, when reconciled, then the control ID appears as missing, the subtotal adds nothing, tokens remain visible and no cash comparison appears.
- [ ] AC-21 | REQ-21 | Invariant. Given two accepted results costing 30 in total, when a verified reopening of the second precedes replay of its older acceptance, then the corrected report retains 30, counts one acceptance and withholds price pending resolution.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11

REQ-12 → AC-12 · REQ-13 → AC-13 · REQ-14 → AC-14 · REQ-15 → AC-15

REQ-16 → AC-16 · REQ-17 → AC-17 · REQ-18 → AC-18

REQ-19 → AC-19 · REQ-20 → AC-20 · REQ-21 → AC-21

## Risks

High impact and demonstrated in a synthetic counterexample. Counting a subtotal as work inflates cost. Reconcile across runs before calling the existing calculator.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Closure versus assignment | Resolved: report only a selected closure here. The pilot owns the full pre-start assignment list, including work that never closed. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Choose direct optional event capture over a live log reader. A-02 still limits closure reports. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Disable the new mode and optional producer before reverting the reader. Keep prior reports | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

## Clarifications

N/A — the owner authorized specification publication only. Operational approvals remain separate.

### Session 2026-12-29

The owner requested another readiness review of every active specification. No new operating permissions were requested or granted.

### Session 2026-12-29 — Continuous improvement

The owner requested a design only. The new boundary governs optional automation and leaves the original manual route available. No operational grant follows.

### Session 2026-12-29 — Risk review

The owner requested independent critique and correction of the [residual risks](../../../docs/analysis/2026-12-29-improvement-risk-review.md). Use deterministic fixtures for development. Operational thresholds and permissions require separate approval.

## Open Questions

None.

## Notes

Baseline `58f467d8`. Regression anchors are `tests/usage-accepted-outcomes.py:37–47` and the retrospective loader in `workflows/retro.md:73–145`. Compare both delivery and ordinary selection on a synthetic private store. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Change Log

- 2026-12-30 — Reconciled 21 criteria with the contract check of task 050-delivery-cost-report. All are met. One not-implemented delta: optional data model fields, annotated under Data Model. Source: code review finding 4. No requirement or criterion changed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers assignment and closure accounting.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 21 numbered requirements specify observable SHALL behavior.
4. PASS — All 21 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, missing, rejected and accepted decisions yield different price outcomes.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover independent pricing and coverage within the existing feature boundary.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
