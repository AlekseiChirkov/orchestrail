# Validator portability

## Goal

Keep cleanup tied to process identity and verify the macOS portability fixtures.

## Context

The original host support review left five findings. ADR-0043 governs worker ownership.
Standalone hook and timeout tests must run with system tools and supported prerequisites.

## Scope

Change acceptance scheduling and test cleanup, explain the terminal constraint,
normalize hook fixtures and recognize bracket arithmetic. Preserve historical records,
explicit bare-group support, genuine redirections and the validator inventory.
No deployment or publication of the planned source archive.

### Target files

scripts/validate-contracts.sh, scripts/run-with-timeout.py, scripts/portability-scan.py, tests/acceptance-cleanup.py, tests/fixture_process.py, tests/validator-fixture-portability.py, tests/log-step-hook.sh, tests/portability-guard.py

## Steps

1. Extend existing validator scenarios and observe expected failures.
2. Restrict cleanup to verified groups or markers and pin the process locale.
3. Verify each test PID at launch and before cleanup.
4. Correct hook paths, fractional success margin and terminal guidance.
5. Handle bracket shifts in the scanner and run focused regression tests.
6. Hand off archive evidence for coordinated publication.

## Acceptance Criteria

- AC-01 (REQ-01) Given a recorder that returns no identity, when a worker is reaped, then its cleanup receives a marker without a bare group and explicit bare group tests still pass.
- AC-02 (REQ-02) Given a ps shim checking the locale, when recording a group and sweeping processes, then every ps call sees LC_ALL=C and a mismatched live leader is spared.
- AC-03 (REQ-03) Given matching, changed and missing identities, when both fixture suites clean up survivors, then only matches receive SIGKILL and all survivors are reported.
- AC-04 (REQ-04) Given the helper description, when reviewed, then it states that a new session lacks a controlling terminal and recommends a pipe or file for input.
- AC-05 (REQ-05) Given a symlink TMPDIR, when running the standalone hook suite, then it exits zero with a physical fixture root.
- AC-06 (REQ-06) Given `a[x<<2]=1` and `y=$[ x << 2 ]` in separate scripts, when followed by nproc and a real here-document containing nproc, then the scanner reports only the command outside the body in each script.
- AC-07 (REQ-07) Given the timeout status and expiry scenarios, when run, then true succeeds under 2.5 seconds and the 0.5 second sleep bound still expires with status 124.
- AC-08 (REQ-08) Given the staged archive plan, when checking it against the checkout, then its SHA-256 matches the original file, its completed destination is unused, every live link is listed, each finding has verification evidence and the original task is unchanged.

## Test Plan

Smoke through existing validator scenarios. Check recorded-groups for AC-01 and
AC-02, controlled survivor records and timeout-expiry for AC-03, terminal guidance
and a pipe for AC-04, the standalone hook suite under a symbolic temporary root
for AC-05, scanner edges for AC-06, timeout-status and timeout-expiry for AC-07.
For AC-08 compare SHA-256, links and historical state with the base before handoff.
