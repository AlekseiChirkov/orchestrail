# Require concise atomic reports with exact evidence

## Goal

Require concise atomic reports with exact evidence for the instruction-tiering delivery.

## Context

- Dependencies: T-04.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Require concise atomic reports with exact evidence.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** rules/contract-reports.md, workflows/atomic-execution-tests.md, workflows/atomic-execution-implement.md, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/spec-run.md, scripts/check-context-tiering.py.

## Steps

1. Freeze missing and invalid report-anchor regression scenarios.
2. Add the canonical four report forms, citations and workflow load coverage.
3. Wire rejection of truncated deltas and unverified evidence without changing review or TDD status.

## Acceptance Criteria

- The four workflows load and cite their precise form and consumption requirements, and the coordinator checks the complete delta (AC-04, AC-25).
- Every report field and evidence contract appears exactly in its assigned section and invalid or truncated evidence fails the fixture.

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - The four workflows load and cite their precise form and consumption requirements, and the coordinator checks the complete delta (AC-04, AC-25).
  - Every report field and evidence contract appears exactly in its assigned section and invalid or truncated evidence fails the fixture.
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
