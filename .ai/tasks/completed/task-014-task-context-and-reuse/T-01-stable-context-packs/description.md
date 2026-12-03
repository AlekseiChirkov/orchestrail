# Build and verify stable context packs

## Goal

Build and verify stable context packs within the documented packet interface and workflow constraints.

## Context

- Dependencies: —.
- Constraints: One sequential branch and one independent validation boundary. The coordinator alone owns commits and shared records.

Off-limits: Weaken frozen assertions, change checkpoint semantics, alter protected sections, perform paid evaluation, or expand the feature beyond the specified context contracts.

## Scope

- **In scope:** Build the standard-library launcher and stable pack reader, deterministic renderer, manifest and atomic publisher. Design the common core for subsequent role parts without implementing those parts here.
- **Out of scope:** Other leaves and unrelated changes.
- **Target files:** scripts/context-pack.sh, scripts/context-pack.py, scripts/check-context-pack.py

## Steps

1. Write and observe failing standalone acceptance or text-contract tests.
2. Implement the scoped change while preserving prior verified behavior.
3. Run the new and existing applicable checks and report exact evidence.

## Acceptance Criteria

- Satisfy the named acceptance criteria for this slice: AC-01, AC-05 stable cases, AC-06 stable records, AC-07 stable cases, AC-08 build race, AC-09, AC-13, AC-14, AC-19 stable comparison, AC-20 stable isolation, AC-25, AC-26 and AC-29 stable cases.
- A same-size stable edit with restored mtime yields stale and task-state edits leave the pack fresh.
- Injected source races leave the existing pack unchanged; fresh builds reuse its bytes, mode, and timestamp.

## Test Plan

- **Level:** contract and integration.
- **Scenarios:** AC-01, AC-05 stable cases, AC-06 stable records, AC-07 stable cases, AC-08 build race, AC-09, AC-13, AC-14, AC-19 stable comparison, AC-20 stable isolation, AC-25, AC-26 and AC-29 stable cases.
  - A same-size stable edit with restored mtime yields stale and task-state edits leave the pack fresh.
  - Injected source races leave the existing pack unchanged; fresh builds reuse its bytes, mode, and timestamp.
- **Edge cases:** Absent, invalid and changed inputs and concurrent publication where applicable.
