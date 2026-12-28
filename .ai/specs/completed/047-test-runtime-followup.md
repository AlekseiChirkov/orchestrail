---
status: done
completed_task: 047-test-runtime-followup
completed_at: 2026-12-28
---
# Finish test runtime and runner guidance

## Source

The owner requested closure of the deferred work in
`.ai/tasks/completed/task-029-test-suite-optimization/state.md:1272–1278`
on 2026-12-28. ADR-0040 lines 304–309 distinguish the planning target
from the acceptance ceiling. Preserve the original decisions and receipts.

## Context & Problem

The fixture reconstructs the validator in per-case setup
(`scripts/check-inventory-amendment.py:39–46`). The two exit tables omit
a post-run error path (`scripts/README.md:105`, `docs/USAGE.md:955`).

## Goal

Reduce repeated inventory verification work while preserving every coverage
check and explain how to diagnose a failed baseline comparison and prepare
each supported Python environment.

## Scope

Inventory fixture, runner provisioning and documentation, performance evidence.

## Out of Scope

Live deployment, changing the Linux runner platform, reference thresholds,
protocols, coverage waivers and rewriting historical measurements.

## Actors & Roles

Contributors run the suite. Maintainers review timing and coverage.

## Terminology

A full run selects the entire test set. The comparison checks coverage
against the committed baseline (`scripts/run-tests.py:2963–2979`).

## Requirements

- REQ-1. When the amendment suite runs, it shall reconstruct the immutable
  synthetic validator once per class and isolate mutable fixtures per case.
- REQ-2. When an automatic comparison fails after all units pass, runner
  guidance shall explain that exit 2 replaces exit 0 or 4.
- REQ-3. When the target interpreter lacks pip, setup guidance shall identify
  the external pip environment and the interpreter receiving pytest.
- REQ-4. When reporting performance, the record shall distinguish planning,
  historical acceptance and current host measurements.
- REQ-5. Before closure, the record shall account for deferred issues and
  proposals without changing earlier receipts.

## Data Model

No persistent data changes. Immutable text lives for one test class.

## Contracts & Interfaces

Retain runner options, status codes, report fields and approval rules.

## Non-Functional Requirements

Measure elapsed time and reconstruction count under one interpreter.
Keep the ceiling defined by ADR-0040.

## Edge Cases & Failure Modes

REQ-1 isolates concurrent processes. REQ-2 covers missing input and
comparison failure. REQ-3 covers interpreters without bundled pip.

## Acceptance Criteria

- AC-1 (REQ-1, invariant). Instrument the real fixture. Verify one reconstruction
  across multiple cases, distinct writable roots and independent amendments.
  All original inventory tests and mutation checks pass unchanged.
- AC-2 (REQ-2, invariant). Both exit tables distinguish no comparison for a missing
  baseline from exit 2 on comparison error after all units pass, overriding
  exit 0 or 4. Keep interruption, failed units and violations separate.
- AC-3 (REQ-3, invariant). Verify setup instructions for both reference
  interpreters, including the external pip prerequisite and install target.
- AC-4 (REQ-4, invariant). Report before and after reconstruction counts and
  focused timing on one host. Compare against the 720 s planning target and
  900 s ceiling only with eligible evidence. Preserve scheduling, unit
  membership, skips, signal deadline and coverage baseline.
- AC-5 (REQ-5, invariant). Trace deferred rows and proposal dispositions,
  including the conditional signal investigation. Preserve original history
  and identify the source specification for coordinated archive publication.

## Traceability

REQ-1 through REQ-5 correspond to AC-1 through AC-5 respectively.

## Risks

Shared mutations could contaminate later cases (medium likelihood, high
impact). Probe independence directly and retain private working directories.

## Assumptions

- A-01 | Runtime evidence | Resolved: report non-reference runs separately | Source: ADR-0040 | Reversible: yes

## Decisions

N/A — retain the prior performance decision.

## Clarifications

N/A — autonomous follow-up.

## Open Questions

None.

## Notes

The affected paths are `scripts/check-inventory-amendment.py:39–79`,
`scripts/run-tests.py:2913–2926,2963–2979`, `scripts/README.md:105` and `docs/USAGE.md:955–982`.
No new schema or service is needed. Concurrent suite processes remain isolated.
Assume an external pip supporting --python. Unavailable reference hardware
does not qualify as a fresh acceptance run. The historical results and
later changes are recorded in `.ai/memory/progress.md:542–544`.

## Readiness Checklist

1. PASS — one paragraph describes runtime and guidance outcomes.
2. PASS — platform, thresholds and deployment are excluded.
3. PASS — five stable identifiers specify observable behaviors.
4. PASS — each of the five criteria names its matching requirement.
5. PASS — binary invariants cover isolation, guidance and evidence.
6. PASS — elapsed time and construction counts use the same interpreter.
7. PASS — class lifetime and preserved runner interfaces are specified.
8. PASS — concurrent processes, absent inputs and comparison failures are covered.
9. PASS — ADR-0040 resolves the timing assumption.
10. PASS — no question remains open.
11. PASS — fixture, tables and runner citations match the development base.
12. PASS — comparison and baseline terms follow the runner.
13. PASS — fixture and guidance changes fit one implementation task.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.

READY FOR DEVELOPMENT

## Change Log

- 2026-12-28 — Reconciled 5 criteria with the [contract check](../../tasks/completed/047-test-runtime-followup/state.md#contract-check)
  and the completed plan. No implementation differences, outstanding scope or
  requirement changes. All 14 readiness checks passed again on 2026-12-28.
