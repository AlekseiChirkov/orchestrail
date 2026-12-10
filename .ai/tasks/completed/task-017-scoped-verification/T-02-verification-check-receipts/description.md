# Execute checks and verify their receipts

## Goal

An exact reusable referenced receipt is reused. Input changes, open receipt integrity errors or conflicting results cause the command to run.

## Context

- Dependencies: T-01.
- Constraints: Maintain Python standard-library portability, exact provenance and the existing review gates.
- Reason: Test capture delegation, portable launch interruption, exact tree and output verification, bounded reuse. Reuse fixtures may provide a previous accepted record from exact specimen data; public record production follows.

## Scope

- **In scope:** Test capture delegation, portable launch interruption, exact tree and output verification, bounded reuse. Reuse fixtures may provide a previous accepted record from exact specimen data; public record production follows.
- **Out of scope:** A new checker, policy or schema outside the accepted scoped-verification specification.
- **Target files:** scripts/scoped-verification.py, scripts/check-scoped-verification.py.
- **Source acceptance coverage:** AC-04, AC-13, AC-14, AC-15, AC-16, AC-22, AC-23, AC-27, AC-32, AC-38, AC-39, AC-40. Verify each part that belongs to this leaf; verify shared cases end to end when its consumers are present.

## Steps

1. Hash effective check inputs and preflight the receipt store before launching a check.
2. Execute the authorized command or capture wrapper exactly once and verify captured streams and metadata.
3. Store immutable receipts, enforce the prior-reference reuse rule and classify impossible or stale evidence.

## Acceptance Criteria

- An exact reusable referenced receipt is reused. Input changes, open receipt integrity errors or conflicting results cause the command to run.
- Direct and delegated executions return precise command and evidence states, including known start errors and uncertain publication failures.
- Prelaunch refusal, interruption and post-launch failures preserve the bounded execution contract and do not replay a possibly started check.

## Test Plan

- **Level:** integration.
- **Scenarios:**
  - An exact reusable referenced receipt is reused. Input changes, open receipt integrity errors or conflicting results cause the command to run.
  - Direct and delegated executions return precise command and evidence states, including known start errors and uncertain publication failures.
  - Prelaunch refusal, interruption and post-launch failures preserve the bounded execution contract and do not replay a possibly started check.
- **Edge cases:** Empty or invalid inputs, changed evidence, failure recovery and stable existing behavior within this leaf.
