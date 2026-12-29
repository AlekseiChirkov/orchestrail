# Scoped recall of verified practices

## Source

English rendering of the Russian owner brief on autonomous continuous improvement, 2026-12-29. Design only. Supply affordable, current advice for a new decision without weakening mandatory inputs or independent judgment.

## Context & Problem

`rules/contract-context.md:10–23` preserves bootstrap and expansion duties. `scripts/context-pack.py:1120–1188` checks context validity. A current packet cannot establish whether a past recommendation still applies.

## Goal

Supply affordable, current advice for a new decision without weakening mandatory inputs or independent judgment.

## Scope

Requires 052 and 063 including 057. Build projections, bounded lookup, expiry and outcome feedback. Distribution of central practices optionally uses a verified 061 release.

## Out of Scope

No global memory load, live cross-project search, autonomous change of instructions, raw observation retrieval or suggestions during blind assessment.

## Actors & Roles

057 owns facts and decisions. An independent reviewer certifies applicability. The local resolver filters permitted advice. The worker may decline it and records the outcome.

## Terminology

A practice is a confirmed method. A recommendation is an independently approved scoped use of that method. An accepted change requires a separate decision and release evidence.

## Requirements

- REQ-01 | WHEN advice is requested, THE SYSTEM SHALL admit only current approved recommendations.
- REQ-02 | WHEN selecting advice, THE SYSTEM SHALL bound all retrieval costs.
- REQ-03 | IF a dependency changes, THEN THE SYSTEM SHALL invalidate affected advice before use.
- REQ-04 | WHILE a first assessment is blind, THE SYSTEM SHALL suppress recommendations.
- REQ-05 | WHEN a practice is used, THE SYSTEM SHALL link subsequent outcomes to its revision.
- REQ-06 | IF catalog trust is uncertain, THEN THE SYSTEM SHALL withhold external advice.
- REQ-07 | WHEN applying a practice, THE SYSTEM SHALL limit it to currently verified scope cells.
- REQ-08 | WHEN a linked defect invalidates advice, THE SYSTEM SHALL reconcile a single recheck against available funding.
- REQ-09 | WHEN a local practice is evaluated in a project without central enrollment, THE SYSTEM SHALL use local evidence and revocation checks.

## Data Model

knowledge/v1 is a rebuildable index over 057. Each opaque ID and integer revision names kind, permitted provenance reference, project or universal scope, task class, phase, role, model and tool versions, release range, conditions, exclusions, confidence category, independent proof IDs, validity interval, decision links, revisit trigger, cost basis, application cost and measured effect or unknown. Keep raw temporary signals in 050 until retention expiry. Index verified facts, hypotheses, experimental outcomes, confirmed practices, local and universal recommendations, rejected proposals, accepted changes and obsolete or withdrawn decisions separately. Retain negative history according to policy.

## Contracts & Interfaces

Add scripts/practice_lookup.py alongside scripts/context-pack.py. On authorized new task preparation after mandatory bootstrap, lookup(pin, class, phase, role, limits) uses a local composite index on scope, class, phase and role. Query only permitted exact and universal buckets. Return at most configured K summaries and evidence handles within combined byte, token, time and lookup-cost limits. Before truncation require a generation-bound conflict certificate maintained on every bucket update over all applicable local and universal entries. Hold on missing coverage and invalidate certificates whenever membership, scope or policy changes. Fetch at most the configured row cap, ordered by conservative benefit after retrieval and application costs, ties by ID. Require positive verified lower benefit in comparable units, independent approval, exact applicability and live authorization. Unknown relevance, conflicting advice, blind mode or overdue applicable revocation feed returns empty. No text interpolation into controlling instructions. Recheck decision generation immediately before use.

Local advice stays on its project. Universal advice needs independent replication and an owner-approved inert catalog in a pinned release. Verify catalog scope and freshness locally. Never pull another project's records. At expiry (now ≥ valid_until), revocation, conflicting defect or model, tool or rule drift invalidate the projection before lookup and request one bounded recheck through 063. Archive obsolete decisions. Log shown, used, declined, cost and subsequent result_id privately. Link adverse outcomes to 055 and 057. Distinguish observational reuse from causal evidence.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Bind each summary to its current 057 level, verified cells and decision revision. L0 never supplies advice. L1 stays in its original project. L2 and L3 require exact cell membership and all existing catalog and approval checks for wider use. Universal denotes catalog distribution only. Immediately before display and application verify scope, applicable catalog digest, decision generation, validity, policy, model, tools, revocation status and the full conflict certificate. Treat missing proof as empty. Coalesce a linked defect recheck by decision and triggering revision across consumers. Keep one deferred record if 063 cannot fund it.

Apply central catalog verification and central revocation-feed freshness only to distributed advice. For L1 use the authorized local decision generation, local revocation status and local index proof. Central enrollment and connectivity are unnecessary. Missing proof suppresses the affected recommendation. If a stale distributed bucket can conflict with a local result and cannot be safely excluded, return empty. Never query a central service to fill a gap.

## Non-Functional Requirements

Replay the same ordered fixtures with a frozen clock and policy. Require identical outcomes and expense references, zero live calls, zero writes to legacy inputs and no additional committed effect on duplicate delivery. Measure processing time, bytes and occupancy against the configured caps. Missing limits disable automation.

## Edge Cases & Failure Modes

Apply REQ-01 at entry and resume. Reject empty, malformed or unauthorized requests without disclosing stored state. A busy writer defers without spinning. Persist intent before external effects and verify postconditions on restart. An unknown effect holds its reservation and blocks overlap. A stale writer cannot commit after lease replacement. Record a private incident on conflicting evidence.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a local approved practice, hypothesis and rejected variant, when a matching task starts, then only the approved summary can appear.
- [ ] AC-02 | REQ-02 | Invariant. Given two eligible summaries and capacity for the higher net benefit only, when queried, then only that summary fits and mandatory input is unchanged.
- [ ] AC-03 | REQ-03 | Invariant. Given a model update between lookup and action, when rechecked twice, then no old recommendation is used and one re-evaluation is queued.
- [ ] AC-04 | REQ-04 | Invariant. Given a matching remedy, when the critic opens evidence, then neither remedy nor lookup hints appear. Outside blind mode with a row cap of one and two opposing eligible entries, the full-bucket conflict still returns empty.
- [ ] AC-05 | REQ-05 | Invariant. Given an accepted result later reopened, when reconciled, then the adverse revision suspends the recommendation without changing the previous history.
- [ ] AC-06 | REQ-06 | Invariant. Given foreign local advice or an expired universal catalog, when queried, then no such content or external lookup appears.
- [ ] AC-07 | REQ-07 | Invariant. Given an L3 catalog covering two classes, when an untested combination or a policy, scope or catalog change appears after lookup, then no advice is applied even if the original bucket was conflict-free.
- [ ] AC-08 | REQ-08 | Invariant. Given duplicate defect notifications and a paused budget, when replayed, then advice stays suspended with one deferred record and no spend. On authorized funding one recheck starts without restoring advice automatically.
- [ ] AC-09 | REQ-09 | Invariant. Given an approved L1 practice with current local authorization, positive benefit, complete local conflict proof and no distributed scope, when looked up without a catalog or central feed, then it is eligible locally. Local withdrawal suppresses it before use.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06

REQ-07 → AC-07 · REQ-08 → AC-08

REQ-09 → AC-09

## Risks

Stale guidance can bias many tasks. Limit input size and invalidate on uncertain scope or proof.

## Assumptions

- A-01 | Activation | Resolved: offline fixtures first, owner provisioning separately | Source: owner brief §22 | Reversible: yes
- A-02 | Design | Resolved: Use an indexed projection rather than injecting all history into every prompt. | Source: provisional ADR-0070 | Reversible: yes

## Decisions

D-01 | Disable lookup and discard the derived index, preserving authoritative decisions | Overrides: none | Rollback: retain evidence for reconciliation.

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

1. PASS — One outcome covers bounded recommendation retrieval.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 9 numbered requirements specify observable SHALL behavior.
4. PASS — All 9 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, unsupported or expired advice stays unavailable.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover practice selection within the existing feature boundary.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.
