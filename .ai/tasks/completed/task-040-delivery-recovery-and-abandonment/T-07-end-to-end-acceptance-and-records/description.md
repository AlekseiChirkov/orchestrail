## Goal
An end-to-end scenario of manual PR integration, branch deletion and specification archival is verified from blocker discovery to resumed finalization and closure, and the decision and knowledge records (ADR, architecture, runbook, state) describe recovery and abandonment.

## Context
- Dependencies: T-06
- Constraints: The scenario runs in disposable repositories with injected provider observations; records follow the project's knowledge conventions; the ADR is indexed.
- Reason: One component: acceptance of the whole flow and recording of the decision.

Off-limits: No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened; the unit inventory of `scripts/check-run-tests.py` and the frozen inventory of `scripts/validate-contracts.sh` are unchanged (new cases go into existing registered check scripts); the exclusive writer lease and the fail-closed provider reconciliation contract are not weakened; no repository merge policy, provider protection or history is changed; no Git write command, push or provider call is made by any helper under test; existing `/deliver-spec` invocation and resume behavior stays compatible; `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited.

## Scope
- **In scope:** End-to-end tests in `scripts/check-delivery-handoffs.py`, an ADR and its index line, architecture and runbook updates, `.ai/memory/state.md` entry.
- **Out of scope:** New behavior beyond T-01 to T-06.
- **Target files:** scripts/check-delivery-handoffs.py, .ai/adr/0050-delivery-recovery-and-abandonment.md, .ai/adr/index.md, .ai/memory/architecture.md, .ai/context/runbook.md

## Steps
1. Add failing end-to-end tests for the recorded scenario and for abandonment with non-provider gaps, including restart at every persistence boundary.
2. Fix any integration gap through the owning earlier component only via a recorded task amendment.
3. Write the ADR and index it; update architecture and runbook.
4. Run all six delivery check scripts, `bash scripts/validate-task.sh` for this task and the targeted validator sections.

## Acceptance Criteria
- Given an externally merged delivery with an obsolete intent, branch deleted and spec archived, when a new delivery starts and the owner authorizes recovery, then the blocker is reported, the original gates resume with the original identity, and the requested delivery continues (AC-01, AC-02, AC-06).
- Given an unrecoverable record with no provider uncertainty, when the owner confirms, then the abandoned disposition persists, completion stays false and the requested delivery continues (AC-04, AC-06, AC-08).
- The ADR is indexed and the runbook documents the recovery and abandonment procedure.

## Test Plan
- **Level:** integration (end-to-end in disposable repositories) and smoke (documentation presence and link checks)
- **Scenarios:**
  - Recorded external-integration scenario -> recovery and continuation
  - Abandonment with gaps -> terminal disposition and continuation
  - Interruption at each boundary -> idempotent resume
- **Edge cases:** Concurrent second invocation, abandoned record rebound attempt, malformed sibling record.
