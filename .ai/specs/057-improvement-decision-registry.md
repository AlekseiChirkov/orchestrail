# Improvement decisions and controlled evidence exchange

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O8 of revision R2. Consolidate evidence about recurring causes, retain negative decisions and transfer only approved anonymous evidence for adoption under explicit owner policy.

## Context & Problem

`workflows/spec-draft.md:62–73` reserves numbers for new specifications via `scripts/delivery_numbers.py:282–298`. The fixed enumeration at lines 149–171 does not establish that a nested proposal directory is safe for every search and archival path.

## Goal

Consolidate evidence about recurring causes, retain negative decisions and transfer only approved anonymous evidence for an explicit owner decision.

## Scope

Separate the local decision register, owner adoption and later review from optional manual exchange.

Use outcomes from [055](completed/055-independent-retrospective-review.md) and event identity from [054](completed/054-finalization-event-recovery.md). Start locally. Gate exchange on independent local reproduction and synthetic second-project channel qualification under [058](completed/058-workflow-economics-pilot.md).

Delivery order — Verify local grouping and reservations, exercise owner adoption and forecast review, then test optional intake with synthetic payloads before any authorized exchange.

Build prerequisites — 054 and 055.

## Out of Scope

No network service, automatic rollout, unrestricted text export, automatic numbering of observations or direct consumer edits to Orchestrail.

## Actors & Roles

The source owner grants analysis and export separately. The recipient grants intake for a named destination. One central writer alone records central proposals. In manual mode only the owner adopts. A separately enabled 060 policy may produce an explicit scoped adoption receipt under prior owner authority.

## Terminology

A group represents phase, cause, affected property and conditions. Remedies are variants. A transfer ID identifies a single immutable anonymous payload across retries.

## Requirements

- REQ-01 | THE SYSTEM SHALL search active, rejected and closed groups before opening a candidate.
- REQ-02 | THE SYSTEM SHALL prevent duplicate or over-budget trials.
- REQ-03 | THE SYSTEM SHALL retain negative and local findings without promotion.
- REQ-04 | THE SYSTEM SHALL reopen only on new evidence or changed conditions.
- REQ-05 | THE SYSTEM SHALL produce a single local draft only for a checked candidate when enabled.
- REQ-06 | THE SYSTEM SHALL gate numbering on explicit adoption.
- REQ-07 | THE SYSTEM SHALL reassess forecasts after implementation.
- REQ-08 | THE SYSTEM SHALL deny transfer by default and recheck permission before every attempt.
- REQ-09 | THE SYSTEM SHALL repeat semantic and identity matching inside the central transaction.
- REQ-10 | THE SYSTEM SHALL retry only the same immutable envelope within budget.

- REQ-11 | IF a transfer ID is reused with different bytes, THEN THE SYSTEM SHALL quarantine the conflict.
- REQ-12 | IF a nested field or small cohort violates disclosure policy, THEN THE SYSTEM SHALL reject the payload.
- REQ-13 | WHEN a previously rejected idea is reconsidered, THE SYSTEM SHALL require new evidence or changed conditions.

- REQ-14 | WHEN independent submissions match one cause, THE SYSTEM SHALL reserve at most one active specification binding.
- REQ-15 | WHEN simplifying a rule, THE SYSTEM SHALL require an independent equivalence receipt.
- REQ-16 | IF an existing specification is under development or closed, THEN THE SYSTEM SHALL preserve its original statement.
- REQ-17 | WHEN recording an applicability claim, THE SYSTEM SHALL restrict its level to independent support within the declared scope.
- REQ-18 | IF claimed replications share unresolved dependencies, THEN THE SYSTEM SHALL exclude them from independent replication counts.
- REQ-19 | WHEN evidence loses validity, THE SYSTEM SHALL suspend dependent decisions before further use.
- REQ-20 | WHEN a manual handoff is requested, THE SYSTEM SHALL enforce the cumulative disclosure and portability checks across routes.

## Data Model

Local private decision/v1 records event and version, group, variants, evidence, counterarguments, outcome, reason, revisit condition, forecast, limits, trial reservation, actual effect and prior revision. Store long-lived decisions and permitted references under owner retention rules. Temporary extracts expire after review. Delete derived indexes on version change. Evidence expires after the dispute window or earlier mandatory deletion with an explicit coverage gap.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

Keep source event IDs and the group lookup index local. The group key uses normalized controlled vocabulary IDs for phase, cause, property and conditions. Unknown equivalence requires human review before creation. A new local revision links to the previous one. A pending transfer stores recipient, exact payload digest, grant references, attempt count, next eligible retry and acknowledgement privately.

## Contracts & Interfaces

Proposed scripts/improvement_registry.py supports lookup, reserve_trial and decide. Keep proposals outside .ai/specs until numbering, recursive search and archive isolation pass. scripts/improvement_exchange.py accepts exchange/v1 containing only a random opaque ID, generalized example using approved enumerations and permitted group aggregates. Validate size, types, ranges, duplicate keys and reidentification risk on both ends. Treat incoming content as inert data. Bind the exact payload digest at intake to privately verified origin permissions and an independent-source attestation held only by the recipient. Never infer replication from different transfer IDs or export local identifiers. Commit decision and receipt in the same transaction.

The proposed exchange/v1 payload has only schema_version, transfer_id, example and aggregates. The example is an object of allowlisted phase, generalized cause, property, condition and action codes. Require separate approval of the generalized cause and an unambiguous recipient mapping before grouping. Hold ambiguous mappings for review. Aggregates contain nonnegative assigned, accepted and missing counts with accepted and missing disjoint and their sum bounded by assigned. Reject unknown fields at every depth. Enforce the stricter of the two authorized size limits and the larger minimum cohort size. Missing policy disables transfer. Validate independently at intake and return received, duplicate, review-required or denied. A recipient receipt does not approve an implementation.

### Continuous improvement boundary

Use one local private SQLite database per authority domain on a qualified local filesystem. One trusted writer owns transactions for groups, trial reservations, admission, expense references and receipts. Require unique group key, evidence origin plus revision, trial fingerprint and live specification binding. Search normalized synonyms, aliases and overlap in cause, scope and safeguards across active, archived and rejected decisions. Never merge uncertain matches automatically. Scan the specification registry before reservation and recheck at publication. Store alternatives including removal, with rule count and mandatory context delta. An independent check must preserve the complete obligation set before consolidation. Archive by expiry retaining minimal permitted tombstones.

A-02 remains the default. 059 replaces only transport under bilateral policy. 060 may supply delegated adoption under separately approved authority, preserving REQ-06. 061 owns automatic reversal. Local replication and independent second-project channel qualification use synthetic fixtures before exchange. Candidate replication uses independently authorized local tests. Counts alone cannot establish replication.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Extend each private decision revision with applicability level, enumerated scope cells, independent lineage and evidence references, assessor, validity end (UTC), dependency digests and next decision owner. A cell combines project class, harness, stack, task type and difficulty, cache state, model and tool revisions, safeguards and frozen workload mix. An independent replication reviewer groups shared authors, templates, fixtures and data by documented dependence. Unresolved dependence cannot add support.

- L0 is a hypothesis, including any external nomination. Revisit on new authorized evidence.
- L1 requires a positive independently verified 058 result for one project. Restrict use to that project and its proven cells.
- L2 requires the 058 central replication gate within one predefined project class. Require two separately authorized independent managed holdouts with direct support for each claimed cell.
- L3 requires L2 in at least two independently supported classes with disjoint independent lineages. Limit claims to the union of verified cells. Never infer untested combinations.

Use the highest directly supported level per claim. Levels describe evidence only. On expiry, drift, withdrawal or a linked adverse revision suspend the affected claim before reuse. Require fresh independent verification at the claimed level to renew it. A verified narrower claim needs its own current revision. In the same transaction retain history and record one durable invalidation per decision and triggering revision for 059–063. Consumers check current generation before acting and hold on uncertainty. Link the 055 assessment and 063 recheck by the same revision.

Keep local evidence references for cohort and version digests, evaluator independence, authority, planned and observed inventory, exclusions, quality history, cost basis, primary result, sensitivities, frozen thresholds, adverse cases, fence and restore times, unresolved gaps and next owner. Require explicit reasons for inapplicable fields. A missing applicable proof prevents advancement. Never project this packet into exchange/v1.

Apply the same disclosure gate before any manual handoff or retry as for 059 transport. Serialize reservations per recipient across all routes and overlapping scopes. Check prior, pending and possibly delivered projections jointly, including lost acknowledgements. Hold before disclosure on missing history, unverifiable overlap, differencing risk, withdrawn approval or failed portability. Mark withdrawal against the original contribution across transfers, suspend dependent decisions and reject replay as support. Preserve permitted history without promising erasure. Independent origin attestation distinguishes nominations only. Imported signals never count as 058 replications.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-05–10 require explicit admission. Persist the manual or delegated decision and reconcile an interrupted number reservation before any new allocation. Use a manual intake queue by default outside active specification search. After budget exhaustion retain unsent work locally. Recheck both grants and the preview digest on each retry. Revocation prevents sending even a previously approved payload. A corrected payload requires a new ID and review.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a different remedy for the same cause, when evaluated, then the existing group receives a variant and uncertain matches await manual review. At intake, two mapped causes with one action stay separate. Two actions with one mapped cause and otherwise equal keys share a group.
- [ ] AC-02 | REQ-02 | Invariant. Given a matching pending reservation or exhausted cap, when evaluated, then the new trial is withheld and the reason recorded.
- [ ] AC-03 | REQ-03 | Invariant. Given a reproduced problem with an ineffective remedy, when evaluated, then the problem and failed remedy remain searchable with a revisit condition.
- [ ] AC-04 | REQ-04 | Invariant. Given a repeated observation with unchanged evidence, when evaluated, then the decision and observation count remain unchanged.
- [ ] AC-05 | REQ-05 | Invariant. Given an independently replicated benefit preserving safeguards, when evaluated, then the draft contains applicability, alternatives, objections, reproduction, spread, cost, risks, criteria, rollback and evidence without reserving a working number.
- [ ] AC-06 | REQ-06 | Invariant. Given a rejected candidate and a separately accepted candidate, when evaluated, then only the accepted candidate enters the existing allocation path and a lost allocation reply triggers reconciliation.
- [ ] AC-07 | REQ-07 | Invariant. Given a follow-up window showing regression, when evaluated, then a linked revision records actual cost and a request for owner rollback unless a valid 061 rollback receipt already covers that regression.
- [ ] AC-08 | REQ-08 | Invariant. Given an absent recipient grant, revoked consent or payload containing a path, raw prompt, code, log, personal data or secret, when evaluated, then nothing leaves the source.
- [ ] AC-09 | REQ-09 | Invariant. Given competing submissions for one cause from two sources, when evaluated, then one group contains both contributions and counts two independent nominations only with proven independence. Neither attested nor unknown origins earn replication credit.
- [ ] AC-10 | REQ-10 | Invariant. Given a lost reply after commit, when evaluated, then replay returns the stored receipt and changed bytes under the same ID are quarantined.

- [ ] AC-11 | REQ-11 | Invariant. Given a previously acknowledged ID and a changed aggregate, when the recipient receives it, then no second contribution is registered and the original receipt remains unchanged.
- [ ] AC-12 | REQ-12 | Invariant. Given an unapproved example key or a group below either party’s minimum, when previewed, then no envelope is released.
- [ ] AC-13 | REQ-13 | Invariant. Given only a new remedy name and no new evidence, when a closed group is matched, then it remains closed and no working number is issued.

- [ ] AC-14 | REQ-14 | Invariant. Given synonymous submissions from two projects racing with separate remedies, when the writer commits, then one group retains both variants and only one live binding.
- [ ] AC-15 | REQ-15 | Invariant. Given two overlapping rules with one unique duty, when removal loses that duty, then reject removal and preserve the failed variant.
- [ ] AC-16 | REQ-16 | Invariant. Given a verified new cause linked to completed work, when admitted, then the follow-up links the immutable record and a repeated event creates no second follow-up.
- [ ] AC-17 | REQ-17 | Invariant. Given a nomination, then a qualifying local study, then two qualifying fresh managed holdouts in that class, then equivalent disjoint proof for a second independent class, when assessed in sequence, then the levels are L0, L1, L2 and L3 respectively and a third class stays unsupported.
- [ ] AC-18 | REQ-18 | Invariant. Given L1 and two new transfer IDs backed by the same template, author and fixture without independent holdouts, when assessed, then the claim stays L1.
- [ ] AC-19 | REQ-19 | Invariant. Given an active claim and the same linked defect delivered twice, when decisions are read, then the prior proof remains historical, one invalidation exists, advice and rollout cannot advance and no recheck is charged twice.
- [ ] AC-20 | REQ-20 | Invariant. Given an outstanding automated disclosure for 101 members, when a manual total excluding one member is requested, then no handoff occurs. Missing history, a failed portability trial or withdrawal also blocks a previously queued manual retry.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09 · REQ-10 → AC-10

REQ-11 → AC-11 · REQ-12 → AC-12 · REQ-13 → AC-13

REQ-14 → AC-14 · REQ-15 → AC-15 · REQ-16 → AC-16

REQ-17 → AC-17 · REQ-18 → AC-18 · REQ-19 → AC-19

REQ-20 → AC-20

## Risks

High impact even for rare disclosure. Deny unknown fields and rare identifying combinations. Bound active groups, experiment spend and retry counts by prior owner policy.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Transport | Resolved: use a bounded manual handoff with separate destination authorization. Keep raw text, internal identifiers and paths out of the exchange. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Use database uniqueness and review for semantic ambiguity instead of allocating on every signal. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Disable sending and intake independently and preserve local decisions and pending receipts | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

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

Baseline `58f467d8`. Test number isolation against `scripts/delivery_numbers.py:149–171,282–298` using active, archived and nested fixtures. Exercise two simultaneous intakes in one local temporary database. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers decision grouping and adoption.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 20 numbered requirements specify observable SHALL behavior.
4. PASS — All 20 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, a repeated adverse revision invalidates one decision once.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover applicability and expiry within the existing feature boundary.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.
