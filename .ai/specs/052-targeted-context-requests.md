---
status: done
completed_task: 052-targeted-context-requests
completed_at: 2026-12-30
---
# Targeted requests for supplemental context

## Source

English translation of the owner’s Russian request of 2026-12-28 to specify the reviewed Orchestrail improvement plan. Workstream O3 of revision R2. Retrieve exact additional material on demand while preserving mandatory reading, access boundaries and independent judgment.

## Context & Problem

`rules/contract-context.md:8–13` governs packet consumption. `scripts/context-pack.py:1120–1188` evaluates packet validity. `scripts/measure-context.py:1701–1765` locates evidence and `rules/contract-output.md:16–30` preserves access to captured output. A reference alone cannot demonstrate current content at a later decision.

## Goal

Retrieve exact additional material on demand while preserving mandatory reading, access boundaries and independent judgment.

## Scope

Implement bounded section lookup first, then integrate validity checks at issue, role handoff, resume and decision.

Requires the coverage checks in [051](completed/051-role-obligation-coverage.md) and measurement from [050](completed/050-delivery-cost-report.md). Evaluate adoption through [058](058-workflow-economics-pilot.md).

Delivery order — Resolve authorized ranges, add continuation, then revalidate on handoff and resume. Compare against ordinary section reading before considering an index.

Build prerequisites — 050 and 051.

## Out of Scope

No change to mandatory loads, complete fresh packet consumption or direct reading of modified files. No global index or additional access grants.

## Actors & Roles

Each role requests only authorized material. The coordinator validates freshness. An independent reviewer records an initial assessment before seeing hypotheses.

## Terminology

An epoch is a context validity generation. A continuation is bound to the original query, scope, epoch and content digest. A hit is an exact authorized match.

## Requirements

- REQ-01 | THE SYSTEM SHALL preserve the mandatory set for every reading strategy.
- REQ-02 | THE SYSTEM SHALL return exact excerpts with verifiable continuation.
- REQ-03 | THE SYSTEM SHALL invalidate stale receipts before use.
- REQ-04 | THE SYSTEM SHALL fall back to primary sources on uncertain relevance within verified authorized roots and fields.
- REQ-05 | THE SYSTEM SHALL stop dependent work on access denial.
- REQ-06 | THE SYSTEM SHALL preserve errors during output truncation.
- REQ-07 | THE SYSTEM SHALL isolate first assessments.
- REQ-08 | THE SYSTEM SHALL charge each actual retrieval.

- REQ-09 | WHEN a cursor no longer matches the live source, THE SYSTEM SHALL invalidate the paged result.
- REQ-10 | IF access cannot be verified, THEN THE SYSTEM SHALL suppress all lookup metadata.
- REQ-11 | WHEN a direct query has an authorized unique match and known dependencies, THE SYSTEM SHALL serve it without requiring an index.

- REQ-12 | WHEN two eligible optional reads match, THE SYSTEM SHALL report a candidate for controlled comparison.
- REQ-13 | IF a repeated read is required or ambiguous, THEN THE SYSTEM SHALL exclude it from avoidable work.

## Data Model

Request key (role, root, path, heading chain, query, epoch, byte limit) includes allowed fields. Response records exact bytes or ranges, source revision, live content digest, dependencies and rule versions, match count, incomplete flag, errors and continuation. Assign a separate observation ID per actual transfer.

New local records use schema version 1. IDs and references are nonempty strings scoped to the project, revisions are positive integers, times are UTC RFC 3339, counts are nonnegative integers and costs are decimal strings with a unit and basis. Unknown observations require null with a reason. Preserve older inputs without rewriting them.

Use an exact heading path within an authorized UTF-8 file. Match complete headings outside code fences and include the selected heading through the byte before the next equal or higher level heading. Offsets are zero-based half-open byte ranges. A page covers consecutive bytes without normalizing whitespace or line endings. Return only complete UTF-8 characters. Bind the opaque continuation to caller, authorization scope, next offset and all frozen request inputs.

## Contracts & Interfaces

Add a supplemental evidence query to scripts/measure-context.py and reference it in workflows/context-pack.md. Return a complete or paged result, fallback with cause, or denied. Check actual working bytes and policy at each boundary. Preserve failure status and allow exact-range retrieval through the existing capture interface. Treat external text as data.

Proposed measure-context.py evidence query --input FILE returns JSON with status complete, page, fallback, invalid or denied. A page contains an exclusive end offset and cursor. Complete has a null cursor. Fallback carries the reason and only authorized metadata. Denied returns status alone. Verify permissions before existence checks and again before emitting data. With no safe page boundary return invalid rather than an empty continuation. Exit 0 only for complete or page, 1 for fallback or denied, 2 for invalid input and 3 if no answer is possible because the module is unavailable. Two more optional commands of the packet helper, `context-pack.sh boundary` and `context-pack.sh reads`, check a boundary and diagnose repeated reads. They are described in `docs/CONTEXT-REQUESTS.md`.

### Continuous improvement boundary

Add diagnostic read pairs in scripts/context-pack.py using actual receipts for the same worker, epoch, authority, digest, range, purpose and dependencies. Exclude required full reads, changed interfaces, direct-read duties, independent assessments, successor bootstrap, compaction and resume. Count missing reasons as unknown. Supply 055 with verified excess bytes and elapsed time only. For 062 allow one optional bounded lookup after mandatory loads and outside blind assessment.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

## Non-Functional Requirements

Compare normalized outputs on identical frozen inputs and policy, excluding observation timestamps and generated IDs. Require identical decisions and evidence references. Verify unchanged tracked inputs by digest before and after the offline fixtures. No network access in these fixtures.

## Edge Cases & Failure Modes

For all operations, reject empty, malformed, unauthorized or unsupported input before publishing a result. Record unavailable dependencies and timeouts as inconclusive. A single local writer serializes updates by key and revision. Recheck authorization before any replay. Equal retries return the saved result only while its inputs and policy remain valid. Conflicting bytes at the same revision require reconciliation. After interruption verify durable state before retrying. Never infer success from a missing reply.

REQ-02–05 require a single match for automatic extraction. Direct section lookup does not require an index. An optional accelerated path must fall back to direct search and the full governing contract if its index is unavailable or incomplete. Zero or multiple matches trigger a direct authorized search. A stale cursor must never join old and new bytes. A changed role, revoked scope or escaping link denies access. Do not carry the sender’s reading receipt into independent review.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a fresh packet and a request for one optional section, when evaluated, then the full packet and required direct reads remain in the receipt set.
- [ ] AC-02 | REQ-02 | Invariant. Given an authorized result spanning several pages, when evaluated, then concatenated ranges reproduce the source bytes and count without gaps.
- [ ] AC-03 | REQ-03 | Invariant. Given a changed neighboring prohibition without a new commit or a changed epoch, when evaluated, then the previous continuation and affected receipts are rejected.
- [ ] AC-04 | REQ-04 | Invariant. Given a requested indexed lookup without verified index coverage, an ambiguous heading or an unknown dependency, when evaluated, then a direct search and full governing contract are required.
- [ ] AC-05 | REQ-05 | Invariant. Given unknown access or revoked permission between two pages, when evaluated, then no source bytes or metadata are returned.
- [ ] AC-06 | REQ-06 | Invariant. Given a failed command whose diagnostic lies outside the preview, when evaluated, then the failure remains visible and the authorized full range is retrievable.
- [ ] AC-07 | REQ-07 | Invariant. Given a handoff with author conclusions, when evaluated, then only facts, versions, links and open questions reach the reviewer until the first verdict is saved.
- [ ] AC-08 | REQ-08 | Invariant. Given a repeat query served from cache, when evaluated, then both transfers are recorded separately from any verified cache discount.

- [ ] AC-09 | REQ-09 | Invariant. Given a valid first page and an uncommitted edit, when continuation is requested under unchanged rights, then fallback returns no further excerpt and the partial result is discarded.
- [ ] AC-10 | REQ-10 | Invariant. Given a forbidden path and an absent path outside the permitted root, when queried, then both return the same denied status without counts, filenames or offsets.
- [ ] AC-11 | REQ-11 | Invariant. Given no index and a directly verified unique heading, when a bounded direct query is issued, then the first page contains the requested bytes.

- [ ] AC-12 | REQ-12 | Invariant. Given three matching optional reads, when assessed, then two repeats enter a replay fixture without changing the current task.
- [ ] AC-13 | REQ-13 | Invariant. Given an independent reviewer and a resumed worker reading identical bytes, when classified, then neither read is a saving.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08

REQ-09 → AC-09 · REQ-10 → AC-10 · REQ-11 → AC-11

REQ-12 → AC-12 · REQ-13 → AC-13

## Risks

High impact and plausible with dirty files. Require direct search outside any index and complete governing text on uncertainty.

## Assumptions

- A-01 | Rollout | Resolved: start with isolated fixtures and explicit local opt-in. Retain existing behavior elsewhere. | Source: R2 pilot boundaries | Reversible: yes

- A-02 | Pagination | Resolved: preserve original UTF-8 bytes and avoid lossy normalization. Reject a limit that cannot advance. | Source: reversible design choice for the offline fixtures | Reversible: yes

- A-03 | Integration | Resolved: Test optional duplicate suppression against direct rereads before adding any cache. | Source: continuous improvement brief, 2026-12-29 and reversible architecture proposal | Reversible: yes

## Decisions

D-01 | Turn off targeted queries and use full reads. ORCHESTRAIL_CONTEXT_PACKETS=off remains available for full bootstrap | Overrides: none | Rationale: preserve the existing recovery path. | Follow-up: verify rollback against the same fixtures.

## Clarifications

N/A — the owner authorized specification publication only. Operational approvals remain separate.

### Session 2026-12-29

The owner requested another readiness review of every active specification. No new operating permissions were requested or granted.

### Session 2026-12-29 — Continuous improvement

The owner requested a design only. The new boundary governs optional automation and leaves the original manual route available. No operational grant follows.

## Open Questions

None.

## Notes

Baseline `58f467d8`. Add tests at the evidence parser boundary in `scripts/measure-context.py:2094–2106`. Reassemble a multibyte file with CRLF and a nested heading, then invalidate it between pages. Preserve the failing fixture, passing result and rollback comparison. No deployment or live trial is part of acceptance.

## Change Log

- 2026-12-30 — Reconciled 13 criteria with the contract check of task 052-targeted-context-requests. All are met. One implemented-beyond delta: the exit codes and the two commands of the packet helper, added under Contracts & Interfaces. Source: Solution Design of the task and the guide. No requirement or criterion changed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers optional reading diagnostics.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 13 stable requirements state observable SHALL behaviors.
4. PASS — All 13 requirement and acceptance pairs map in both directions.
5. PASS — Each invariant supplies a fixture, action and observable result.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — A-01 through A-03 record the scope and reversible design choices.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — Optional reading diagnostics fits one increment with separate fixture, integration and failure checks.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
