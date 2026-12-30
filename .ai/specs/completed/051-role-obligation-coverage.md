---
status: done
completed_task: 051-role-obligation-coverage
completed_at: 2026-12-30
---
# Role and phase obligation coverage

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O2 of revision R2. Make missing obligations visible before an action and missing evidence visible before its acceptance.

## Context & Problem

`rules/contract-loads.md:37–60` defines conditional loading and full-skill handling. `scripts/measure-context.py:1962–2065` checks a baseline obligation map. This does not prove which source each participant consulted at a decision.

## Goal

Make missing obligations visible before an action and missing evidence visible before its acceptance.

## Scope

Derive ownership from declarations and references, then reconcile reading receipts and independent evidence across research, specification, planning, tests, implementation, review, repair, closure and memory updates.

Build both routes independently. Use [050](050-delivery-cost-report.md) for costs and pass the verified coverage map to [052](../052-targeted-context-requests.md) and [053](../053-verified-resume-and-reuse.md).

Delivery order — Resolve owners and applicability, collect phase receipts, compare independent evidence, then exercise code and documentation routes.

Build prerequisites — 050.

## Out of Scope

No copied rule bodies, automatic shortening of mandatory inputs, replacement of independent review or project-wide content index.

## Actors & Roles

The rule maintainer owns canonical text. The coordinator assembles the map. The reviewer derives expected obligations from original requirements before seeing the author’s list.

## Terminology

An obligation is a criterion, invariant or scope restriction. Coverage requires both a current source receipt and applicable outcome evidence. A section identifies the governing passage within a loaded skill.

## Requirements

- REQ-01 | THE SYSTEM SHALL resolve a unique canonical source for each obligation.
- REQ-02 | THE SYSTEM SHALL load conditional material whenever the condition is unknown.
- REQ-03 | THE SYSTEM SHALL expand reading on interface or scope change.
- REQ-04 | THE SYSTEM SHALL cover the documentation route independently.
- REQ-05 | THE SYSTEM SHALL verify phase-specific inputs before every action.
- REQ-06 | THE SYSTEM SHALL reconcile independently derived obligations against evidence.
- REQ-07 | THE SYSTEM SHALL recheck affected dependencies during repair and closure.
- REQ-08 | THE SYSTEM SHALL distinguish actual transmission from static size.

- REQ-09 | WHEN the independently derived list differs from the author list, THE SYSTEM SHALL reconcile the union before acceptance.
- REQ-10 | IF the same obligation applies to two roles, THEN THE SYSTEM SHALL require separate current role receipts.
- REQ-11 | WHEN a transfer observation is replayed, THE SYSTEM SHALL deduplicate by transfer ID.

- REQ-12 | WHEN effective sources drift from a pin, THE SYSTEM SHALL block the affected action.
- REQ-13 | IF an optimization drops a mandatory check, THEN THE SYSTEM SHALL deny equivalence.
- REQ-14 | WHEN comparing coverage, THE SYSTEM SHALL reconcile each arm against the independently frozen obligation inventory.

## Data Model

Key (project, task, attempt, role, phase, epoch, obligation) maps to owner path, heading chain, condition and evaluated value, interface IDs, dependencies, source digest, receipt reference, check and evidence references. Store dynamic results separately from reusable context. Rebuild derived maps after source changes.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

Define the proposed coverage/v1 record as a pair of sets expected and observed keyed by the obligation identity above. Each expected item has a condition result (true, false or unknown), canonical source and role. Only false removes the item, retaining an exclusion reason. Link every interface to producer, consumers and combined verification owner. An authorized reading receipt binds exact bytes, section, role and epoch. It proves delivery of material, never understanding.

Link receipts to distinct transfer IDs rather than counting obligation rows. One transfer can cover multiple obligations. Within project, role, attempt and epoch group deliveries by authorized path, byte range and live digest. Count a repeat for every distinct delivery after the first in each group. Replaying an observation reuses its ID.

## Contracts & Interfaces

Extend the existing measure-context.py obligations interface with a local coverage operation. Inputs are the frozen declarations, task requirements and separately prepared receipts and review list. Return covered, missing, conflicting and stale IDs with source references. Missing required sources stop the dependent action. Legacy clients retain full loading.

Proposed measure-context.py coverage --input FILE --phase before|after returns JSON. Before action require current receipts for each applicable ID. After action also require a passing check or authorized carried evidence for each ID derived independently. Exit 0 only for complete coverage, 1 for gaps with the affected IDs and 2 for invalid input. Exit 3 if no decision is possible, for example because the transform or a source reader is unavailable. With `--phase after` a `coverage_comparison` input compares two finished records against the sealed baseline. The existing obligations operation remains unchanged. A role receipt cannot discharge another role’s independent reading.

### Continuous improvement boundary

Extend scripts/measure-context.py with a task pin joining policy, release, model capability snapshot, role, phase, source digest and epoch. Verify effective mandatory loads at entry, every worker start, continuation and decision. A revoked dependency stops affected actions even with a valid old pin. Send missing or contradictory requirement IDs to independent review. Never let an experimental checklist or recommendation edit the baseline.

[Shared contract and scenarios](../../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Before work an independent verifier seals expected role, phase and obligation identities with the assignment and control or candidate revision. Compare both arms against that baseline at the same follow-up cutoff, preserving explicit treatment differences. Join current reading receipts and independent technical and procedural decisions separately by delivered revision. Retain missing, extra, disputed and stale IDs per arm for 050. A missing roster leaves equivalence unknown.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-03–05 apply at every transition. For documentation, check audience, source promises, help text, rendered examples, incoming links, generation and required publication evidence. For code, include interface consumers, tests and integration. In either route an edited dependency invalidates affected receipts before the next decision. A waiver requires explicit authority and a recorded nonapplicability condition.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given conflicting owners for one rule, when evaluated, then the map rejects both until reconciled.
- [ ] AC-02 | REQ-02 | Invariant. Given an unavailable policy feature, when evaluated, then the target is included and its effective condition recorded.
- [ ] AC-03 | REQ-03 | Invariant. Given a code change affecting an adjacent consumer with a previously unseen restriction, when evaluated, then the consumer contract and restriction appear before implementation.
- [ ] AC-04 | REQ-04 | Invariant. Given a changed command example that now promises new behavior, when evaluated, then the page, parser, help, generated pages, links and affected implementation enter review.
- [ ] AC-05 | REQ-05 | Invariant. Given a missing testing receipt after planning, when evaluated, then implementation cannot proceed on the planning receipt alone.
- [ ] AC-06 | REQ-06 | Invariant. Given a reviewer finding an omitted requirement or renamed heading, when evaluated, then acceptance stops until the source is resolved and the evidence is supplied.
- [ ] AC-07 | REQ-07 | Invariant. Given an updated source after a finding, when evaluated, then reproduction, all reuse sites, integrated revision, memory and required publication proof are rechecked.
- [ ] AC-08 | REQ-08 | Invariant. Given the same unchanged fragment delivered twice, when evaluated, then both deliveries and the repeat are reported when observed, otherwise the counts are unknown.

- [ ] AC-09 | REQ-09 | Invariant. Given an obligation known only to the reviewer, when the after check runs, then it reports that missing ID and returns 1 until evidence or verified exclusion is supplied.
- [ ] AC-10 | REQ-10 | Invariant. Given a complete author receipt and no reviewer receipt, when the reviewer invokes the before check, then the reviewer gap is reported even with identical source digests.
- [ ] AC-11 | REQ-11 | Invariant. Given one delivery recorded twice and one subsequent delivery of the same bytes under a new ID, when summarized, then two deliveries and one repeat are counted.

- [ ] AC-12 | REQ-12 | Invariant. Given a new default release during repair, when a worker resumes, then only the original verified sources are eligible and missing sources stop that action.
- [ ] AC-13 | REQ-13 | Invariant. Given fewer tokens but absent verifier evidence, when compared against the independent baseline, then the change fails even if its own checklist passes.
- [ ] AC-14 | REQ-14 | Invariant. Given a required review missing from both authors' lists and a reading receipt without the verdict, when coverage is compared, then both arms report the missing decision and equivalence is denied.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08

REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11

REQ-12 → AC-12 · REQ-13 → AC-13

REQ-14 → AC-14

## Risks

High impact, plausible after a heading rename. Detect broken references with a neighboring prohibition fixture and a second independent coverage list.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Coverage timing | Resolved: keep the before and after decisions separate so a missing future test result cannot block legitimate preparation. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Use a per-task immutable map instead of following the latest installation. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Disable the map and load the full required sources. Discard derived indexes after invalidation | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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

Baseline `58f467d8`. Extend the checks around `scripts/measure-context.py:2075–2106` with a changed command option and a changed consumer contract. Check direct fallback against `rules/contract-context.md:8–22`. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Change Log

- 2026-12-30 — Reconciled 14 criteria with the contract check of task 051-role-obligation-coverage. All are met. One implemented-beyond delta: exit code 3 and the input kind that compares two arms, added under Contracts & Interfaces. Source: Solution Design of the task and the guide. No requirement or criterion changed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers obligation and pin verification.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 14 numbered requirements specify observable SHALL behavior.
4. PASS — All 14 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, reading evidence cannot replace a missing independent verdict.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover equivalent obligations within the existing feature boundary.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
