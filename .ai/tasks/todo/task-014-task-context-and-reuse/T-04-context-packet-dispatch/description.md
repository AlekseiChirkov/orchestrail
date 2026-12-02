# Wire context packs into workflow dispatch

## Goal

Wire context packs into workflow dispatch within the documented packet interface and workflow constraints.

## Context

- Dependencies: T-03.
- Constraints: One sequential branch and one independent validation boundary. The coordinator alone owns commits and shared records.

Off-limits: Weaken frozen assertions, change checkpoint semantics, alter protected sections, perform paid evaluation, or expand the feature beyond the specified context contracts.

## Scope

- **In scope:** Integrate stable pack check and build, packet dispatch and successor fallback, and design-basis capture after ADR creation. Preserve checkpoints and all frozen assertions. Refresh a dependency digest only where the frozen source guard hashes the legitimately changed workflow bytes.
- **Out of scope:** Other leaves and unrelated changes.
- **Target files:** workflows/context-pack.md, workflows/spec-run.md, workflows/discovery-design.md, scripts/check-context-pack.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py

## Steps

1. Write and observe failing standalone acceptance or text-contract tests.
2. Implement the scoped change while preserving prior verified behavior.
3. Run the new and existing applicable checks and report exact evidence.

## Acceptance Criteria

- Satisfy the named acceptance criteria for this slice: AC-04 text, AC-15 workflow, AC-16, AC-18 text and AC-35 text.
- Both role dispatch paths pass an optional packet and record their status; RED continuation verifies stable and contract first.
- Unavailable and disabled helper paths retain existing stops and bootstraps; design basis capture follows ADR creation.

## Test Plan

- **Level:** contract and integration.
- **Scenarios:** AC-04 text, AC-15 workflow, AC-16, AC-18 text and AC-35 text.
  - Both role dispatch paths pass an optional packet and record their status; RED continuation verifies stable and contract first.
  - Unavailable and disabled helper paths retain existing stops and bootstraps; design basis capture follows ADR creation.
- **Edge cases:** Absent, invalid and changed inputs and concurrent publication where applicable.
