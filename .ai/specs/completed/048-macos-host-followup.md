---
status: done
completed_task: task-048-macos-host-followup
completed_at: 2026-12-28
---
# macOS validator and fixture cleanup

## Source

Owner follow-up on 2026-12-28 to resolve the remaining macOS findings and archive
the original specification. See .ai/tasks/completed/task-031-macos-native-host-support/state.md:759-764
and the related proposals at lines 559-593.

## Context & Problem

At 0cb2e87, scripts/validate-contracts.sh:1203 substitutes a bare process group
after a worker exits. The process table and recorder inherit the locale at
scripts/validate-contracts.sh:927-944,1067. The fallback cleanup in
tests/acceptance-cleanup.py:114 and tests/validator-fixture-portability.py:86
signals saved PIDs without verifying their identity. PID reuse can target an
unrelated process. The hook fixture retains a symbolic temporary root at
tests/log-step-hook.sh:47. The scanner treats shifts outside its parenthesized
arithmetic frames as possible here-documents at scripts/portability-scan.py:277-285,374-375.
The timeout description omits terminal restrictions at scripts/run-with-timeout.py:5-8.
The successful fractional fixture allows half a second at tests/validator-fixture-portability.py:123.

## Goal

Keep worker cleanup tied to ownership, make standalone tests reliable on
macOS and keep shell portability checks effective after arithmetic shifts.

## Scope

Resolve findings 10, 11, 12, 15 and 16. Include the related locale and
fractional success margin proposals. Record dispositions and prepare a verified archive plan for coordinated
publication by the portfolio owner after integration.

## Out of Scope

No deployment, new host prerequisites, expanded banned command list,
general Bash parser, Linux runner port, archive publication or historical task edits.

## Actors & Roles

Contributors run the validator and standalone fixtures. The scheduler owns
worker cleanup. Maintainers reconcile archive links after verification.

## Terminology

A recorded group pairs a process group ID with its leader's start identity.
A marker identifies a worker through its inherited environment. See
.ai/specs/031-macos-native-host-support.md:195-200,222,256.

## Requirements

- REQ-01 WHEN a reaped worker lacks a recorded identity, THE SYSTEM SHALL use only its marker for per-worker cleanup.
- REQ-02 WHEN running ps for cleanup or group recording, THE SYSTEM SHALL use the C locale.
- REQ-03 IF a fixture survivor's launch identity is absent, unreadable or different at cleanup, THEN THE SYSTEM SHALL withhold SIGKILL and report the survivor.
- REQ-04 WHEN documenting inherited streams, THE SYSTEM SHALL state the terminal limitation of a new session and explain redirected input.
- REQ-05 WHEN the standalone hook suite uses a symbolic temporary path, THE SYSTEM SHALL use the physical fixture root.
- REQ-06 WHEN an array assignment subscript or legacy arithmetic expansion contains a left shift, THE SYSTEM SHALL continue scanning commands after the expression.
- REQ-07 WHEN testing fractional success, THE SYSTEM SHALL allow 2.5 seconds for true.
- REQ-08 WHEN preparing the archive handoff, THE SYSTEM SHALL verify the original digest, source and destination paths, affected links and finding dispositions for the portfolio owner.

## Data Model

Private fixture records associate a positive PID with its launch start identity
in C-locale ps lstart format or Linux start ticks. Missing identity grants no
permission to signal. Records expire with each temporary directory. No migration.

## Contracts & Interfaces

Preserve explicit bare group support and matching recorded groups, timeout
exit status and stream inheritance, scanner output and validator inventory.
The test fixture reports surviving processes as failures regardless of cleanup.

## Non-Functional Requirements

Verify with existing validator scenarios on supported hosts under ADR-0043.
Require zero signals to simulated reused PIDs. Retain the existing expiry deadline.

## Edge Cases & Failure Modes

- REQ-01, REQ-02 — an empty record uses a marker even under a localized parent environment.
- REQ-03 — tolerate concurrent exit, withhold signals on lookup failure and ignore zombies.
- REQ-04, REQ-07 — pipes work in a new session. The expiry fixture still tests a short fractional bound.
- REQ-05, REQ-06 — spaces survive root resolution. Real here-document bodies remain exempt.
- REQ-08 — keep the source active if any finding remains unresolved.

## Acceptance Criteria

All eight criteria are invariants.

- AC-01 (REQ-01) Given a recorder that returns no identity, when a worker is reaped, then its cleanup receives a marker without a bare group and explicit bare group tests still pass.
- AC-02 (REQ-02) Given a ps shim checking the locale, when recording a group and sweeping processes, then every ps call sees LC_ALL=C and a mismatched live leader is spared.
- AC-03 (REQ-03) Given matching, changed and missing identities, when both fixture suites clean up survivors, then only matches receive SIGKILL and all survivors are reported.
- AC-04 (REQ-04) Given the helper description, when reviewed, then it states that a new session lacks a controlling terminal and recommends a pipe or file for input.
- AC-05 (REQ-05) Given a symlink TMPDIR, when running the standalone hook suite, then it exits zero with a physical fixture root.
- AC-06 (REQ-06) Given `a[x<<2]=1` and `y=$[ x << 2 ]` in separate scripts, when followed by nproc and a real here-document containing nproc, then the scanner reports only the command outside the body in each script.
- AC-07 (REQ-07) Given the timeout status and expiry scenarios, when run, then true succeeds under 2.5 seconds and the 0.5 second sleep bound still expires with status 124.
- AC-08 (REQ-08) Given the staged archive plan, when checking it against the checkout, then its SHA-256 matches the original file, its completed destination is unused, every live link is listed, each finding has verification evidence and the original task is unchanged.

## Traceability

Each REQ maps to the AC with the same number. The reverse links appear in each criterion.

## Risks

Second-resolution process identity may collide on rapid reuse (low likelihood,
high impact, accepted in ADR-0043). Reject ambiguous records. A broad scanner
change could mask commands (medium likelihood and impact). Test real redirections.

## Assumptions

- A-01 | Bare group interface | Resolved: preserve explicit callers | Source: original specification line 222 | Reversible: yes
- A-02 | Related proposals | Resolved: include locale and success margin, retain existing parenthesized shift coverage | Source: original task proposal sections T-03 through T-05 | Reversible: yes
- A-03 | Archive scope | Resolved: stage the plan only, leaving archive and shared links to the portfolio owner after integration | Source: project archive policy | Reversible: yes

## Decisions

N/A — no change to host policy.

## Clarifications

N/A — autonomous draft from recorded findings.

## Open Questions

None.

## Notes

Keep the implementation and archive review separate so failed verification
does not close an active specification. Revert the corresponding changes to roll back.

## Readiness Checklist

1. PASS — one outcome paragraph.
2. PASS — explicit exclusions.
3. PASS — stable EARS identifiers.
4. PASS — matching identifiers in both directions.
5. PASS — binary invariants without snapshots.
6. PASS — signal and timing checks.
7. PASS — temporary identities and interfaces defined.
8. PASS — missing, concurrent and boundary cases covered.
9. PASS — assumptions recorded.
10. PASS — no blockers.
11. PASS — current behavior cited at the base revision.
12. PASS — original ownership terms retained.
13. PASS — cleanup, hook, timeout, scanner and archive work.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.

READY FOR DEVELOPMENT

## Change Log

- 2026-12-28 — Reconciled 8 criteria with the [contract check](../../tasks/completed/task-048-macos-host-followup/state.md#contract-check)
  and the completed plan. No implementation differences, outstanding scope or
  requirement changes. All 14 readiness checks passed again on 2026-12-28.
