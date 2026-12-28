---
status: done
completed_task: 049-stacked-merge-followup
completed_at: 2026-12-28
---
# Regression coverage for finalization after stacked merges

## Source
Owner follow-up as relayed by the portfolio coordinator, 2026-12-28. Resolve the deferred review
items for stacked merges and prepare an archive handoff to the portfolio coordinator.
The source of scope is `.ai/tasks/completed/032-finalization-after-stacked-merges/state.md:321-380`,
including the optional proposals for each leaf.

## Context & Problem
At revision 0cb2e87b the hook checks merge structure and ancestry independently
(`hooks/git_rails.py:3994-4023`). The hook tests cover absent objects and a forged
classification (`scripts/check-finalization-safety.py:383-414`). The coordinator
test checks the rejection code after a lease substitution
(`scripts/check-phase-finalize.py:3090-3098`). The verified receipt test checks
pull requests alone (`scripts/check-finalization-workflow.py:1731-1745`).
A change to a reason, evidence order or independent check can escape those tests.

## Goal
Make the reported failure reasons, lease checks and evidence order reproducible
in isolated regression tests so maintainers can close the outstanding review.

## Scope
Cover the safety hook, verified pull requests, resumed cleanup, evidence order,
recovery documentation and a checked archive plan for the original specification.

## Out of Scope
Actual archive publication, changes to shared records, changes to runtime policy, journal formats, merge content verification, accepting
fast-forwards, hosted deletion, deployment and new performance claims.

## Actors & Roles
Maintainers run tests on disposable Git repositories. The helper reports evidence.
The hook independently determines whether a deletion qualifies for an exception.

## Terminology
An original tip is the recorded branch commit. A stack-merge head is an advanced
tip satisfying the ordered checks in `scripts/phase-finalize.py:177-189`.
A lease binds remote deletion to a specific object.

## Requirements
- REQ-01 THE safety suite SHALL test independent refusal of each invalid lease described in AC-01.
- REQ-02 THE workflow suite SHALL verify the first failing condition for missing and unrelated pull request heads.
- REQ-03 THE coordinator suite SHALL verify the reason for refusing a substituted journal lease.
- REQ-04 THE coordinator suite SHALL verify rejection when a retained lease loses integration ancestry.
- REQ-05 THE workflow suite SHALL verify both sources in order when they report the same head.
- REQ-06 THE safety suite SHALL pin the original-tip recovery statement in the coordinator header.
- REQ-07 THE hook documentation SHALL explain the verified SHA read and per-merge output limits.
- REQ-08 THE maintainers SHALL record a verified archive handoff in the follow-up task state.

## Data Model
Existing candidate evidence at `scripts/phase-finalize.py:190-196` is an ordered
list named `stack_merge_heads` with source, reference, head SHA, chain merges and
branches brought in. A candidate keeps its original expected tip across assessments.
No persisted fields or migrations are added.

## Contracts & Interfaces
The hook keeps the existing ask or deny outcome on failure
(`scripts/phase-finalize.py:197-200`). The helper exposes a failure check and reason
(`scripts/check-finalization-workflow.py:1724-1729`). No CLI changes.

## Non-Functional Requirements
Use disposable local repositories with no hosted calls. Retain the existing hook
read budget checked by `scripts/check-finalization-safety.py:415-422`. Verify via
the safety, workflow and coordinator suites and the repository contract validator.

## Edge Cases & Failure Modes
An absent object must have valid SHA syntax (REQ-02). A rebound lease changes the
recorded binding (REQ-03), whereas moving integration preserves it (REQ-04).
Identical head values keep distinct source entries (REQ-05). A read timeout
prevents the exception (REQ-07). Existing ordinary leases and valid stack
leases serve as controls (REQ-01). Shared concurrent writes are inapplicable
because each fixture owns a fresh repository. No new input collection exists.

## Acceptance Criteria

All eight criteria are invariants.
- AC-01 (REQ-01) Given a valid journal and matching command, when each lease is tested separately, then the hook guards a merge bringing in no other candidate, a merge bringing in a candidate plus an unrecorded single-parent commit, and an otherwise valid merge outside integration. Isolate each failed check and allow the valid control.
- AC-02 (REQ-02) Given verified merged receipts, when the head is absent locally or a chain merge brings in no other candidate, then tests require `pr-head-mismatch` and respectively `head object is unavailable` or `merge <full sha> brings in no other recorded branch` with the fixture SHA.
- AC-03 (REQ-03) Given a rebound lease on a single-parent descendant, when recording cleanup, then tests require `remote-tip-changed` with `head is not a merge-only first-parent descendant of the recorded tip`.
- AC-04 (REQ-04) Given a kept journal binding and unchanged remote lease, when integration loses the merge but retains original tips, then tests require `remote-tip-changed` with `has unrelated work; head is not reachable from integration`.
- AC-05 (REQ-05) Given a verified receipt and remote reporting one advanced head, when assessed, then tests require the remote entry followed by the pull request entry with matching SHA and distinct references.
- AC-06 (REQ-06) Given the coordinator header, when the recovery sentence is absent, then the safety text check fails for loss of the original-tip guarantee for expected_tip, recovery_command, recovery packs and local deletion.
- AC-07 (REQ-07) Given the hook documentation, when reviewed, then it explains why unsupported `--end-of-options` fails closed even for validated SHAs and why the Git timeout does not bound the volume of per-merge `rev-list` output.
- AC-08 (REQ-08) Given the original specification and deferred items, when the handoff is checked, then the recorded SHA-256 matches the original file, each finding and proposal has a disposition, and the plan identifies affected links, retained historical evidence and the portfolio coordinator as owner of publication under `.ai/specs/completed/` after integration.

## Traceability
REQ-01 → AC-01, REQ-02 → AC-02, REQ-03 → AC-03, REQ-04 → AC-04,
REQ-05 → AC-05, REQ-06 → AC-06, REQ-07 → AC-07, REQ-08 → AC-08.

## Risks
An invalid journal can mask the lease check (medium likelihood, false confidence).
Recompute plan digests and verify the valid control. Archive edits can break
links (low likelihood, lost navigation). Inventory current references before the coordinated move.

## Assumptions
- A-01 | Compatibility flag | Resolved: document its failure behavior and keep the command unchanged | Source: archived task optional hook proposal | Reversible: yes
- A-02 | Future policy | Resolved: retain the accepted semantics | Source: ADR-0045 Decisions 1 and 2 | Reversible: yes

## Decisions
N/A — no new design decision.

## Clarifications
N/A — the archived review lists the cases.

## Open Questions
None.

## Notes
Keep the original timing measurement and ADR status as recorded in ADR-0045.
Coordinate shared roadmap changes with the other archive work.

## Readiness Checklist
1. PASS — one paragraph states the regression goal.
2. PASS — runtime, deployment and archive publication are excluded.
3. PASS — stable EARS requirements describe individual checks.
4. PASS — each requirement maps to its corresponding criterion.
5. PASS — each invariant describes a fixture and observable result.
6. PASS — the existing read budget and offline checks apply.
7. PASS — the existing evidence order and outcomes remain unchanged.
8. PASS — absent objects, invalid ancestry, repeated heads and isolation are covered.
9. PASS — compatibility and policy choices have recorded sources.
10. PASS — no blocker remains.
11. PASS — the cited source locations match the base revision.
12. PASS — terminology follows the coordinator header.
13. PASS — one regression suite change and its documentation fit one leaf.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.

READY FOR DEVELOPMENT

## Change Log

- 2026-12-28 — Reconciled 8 criteria with the [contract check](../../tasks/completed/049-stacked-merge-followup/state.md#contract-check)
  and the completed plan. No implementation differences, outstanding scope or
  requirement changes. All 14 readiness checks passed again on 2026-12-28.
