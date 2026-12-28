# Local cost and acceptance report for a delivery

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O1 of revision R2. Explain the resources consumed and independently accepted results of a selected closure without losing failed work or changing delivery.

## Context & Problem

`workflows/retro.md:44–145` snapshots all runs before project filtering and writes the ordinary report to the store at lines 458–462. `scripts/usage_telemetry_report.py:297–340,633–656` already reconciles responses within a corpus. `scripts/usage_telemetry_outcomes.py:90–194` verifies acceptance revisions but cannot recognize a parent total mislabeled as a separate attempt.

## Goal

Explain the resources consumed and independently accepted results of a selected closure without losing failed work or changing delivery.

## Scope

First implement a pure transformation. Then connect the existing retrospective loader. Add optional producer fields only for gaps demonstrated by a reconciliation of authorized runs.

Start with synthetic data. No dependency on a testing-method rollout. Supply the binding to [054](054-finalization-event-recovery.md) and the reports to [055](055-independent-retrospective-review.md) and [058](058-workflow-economics-pilot.md).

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

## Data Model

Binding key (project, task, generation) carries spec, mode, closure reference, source and workflow revisions, cutoff, observation end, exact project paths, expected runs with parents, attempts and obligations. Attempts carry result, run, role, phase, reason, status, actual model/version/effort and response keys. Record ordinary input, cache writes and reads by class, output, tool and reread bytes, work and wait intervals, index, review, repair and maintenance. Quality revisions bind result, delivery revision, contract, obligation, reviewer, decision, authority and evidence digest. Select the highest independently verified decision sequence per obligation observed by cutoff. Equal sequence conflicts block acceptance. Preserve technical outcome, required approvals, first pass, rework, interventions by cause and later defects.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, source and delivery revisions are full Git object IDs, report and quality revisions are positive sequence numbers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

## Contracts & Interfaces

Proposed /retro --delivery BINDING --project ROOT. Validate owner, size against configured bounds, schema, immutable bytes and authorization before opening the store. Pass selected fields by stream to a pure transform in scripts/retro_delivery.py. Use the existing signed frozen-manifest analysis and complete archive validation in scripts/usage-report-publish.py:20–40,95–136. A digest alone grants no authority. Publish versioned local JSON and a summary outside the store by atomic no-replace, linked to the previous report. Report known totals, conflicts, missing fields and reasons, accepted count, closure status and comparability. Retain originals through the agreed dispute window unless earlier deletion is mandatory. Delete temporary extracts after review.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For REQ-01 and every dependent operation, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Equal retries return the saved result. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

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

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11

## Risks

High impact and demonstrated in a synthetic counterexample. Counting a subtotal as work inflates cost. Reconcile across runs before calling the existing calculator.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

## Decisions

D-01 | Disable the new mode and optional producer before reverting the reader. Keep prior reports | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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
3. PASS — 11 numbered requirements use observable SHALL clauses.
4. PASS — All 11 requirement and acceptance pairs are linked in both directions.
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
