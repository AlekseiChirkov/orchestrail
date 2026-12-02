# Build and verify immutable role packets

## Goal

Build and verify immutable role packets within the documented packet interface and workflow constraints.

## Context

- Dependencies: T-01.
- Constraints: One sequential branch and one independent validation boundary. The coordinator alone owns commits and shared records.

Off-limits: Weaken frozen assertions, change checkpoint semantics, alter protected sections, perform paid evaluation, or expand the feature beyond the specified context contracts.

## Scope

- **In scope:** Add Task Contract, Execution View, basis, bounded Git evidence, requested-part verification and immutable content-addressed storage. Preserve the public stable pack behavior.
- **Out of scope:** Other leaves and unrelated changes.
- **Target files:** scripts/context-pack.py, scripts/check-context-pack.py

## Steps

1. Write and observe failing standalone acceptance or text-contract tests.
2. Implement the scoped change while preserving prior verified behavior.
3. Run the new and existing applicable checks and report exact evidence.

## Acceptance Criteria

- Satisfy the named acceptance criteria for this slice: AC-02, AC-03 fixture, AC-04 fixture, AC-05 packet isolation, AC-06 packet records, AC-07 packet rename, AC-08 packet race, AC-10–AC-12, AC-18 fixture, AC-19 packet determinism, AC-20 full isolation, AC-24, AC-27, AC-29 packet rows, AC-30, AC-31 and AC-35 fixture.
- A composite leaf's packet includes exactly its contract and dependency view; the stable prefix is unchanged across leaves.
- Concurrent identical publishers produce one immutable file; view-only changes do not invalidate stable and contract verification.

## Test Plan

- **Level:** contract and integration.
- **Scenarios:** AC-02, AC-03 fixture, AC-04 fixture, AC-05 packet isolation, AC-06 packet records, AC-07 packet rename, AC-08 packet race, AC-10–AC-12, AC-18 fixture, AC-19 packet determinism, AC-20 full isolation, AC-24, AC-27, AC-29 packet rows, AC-30, AC-31 and AC-35 fixture.
  - A composite leaf's packet includes exactly its contract and dependency view; the stable prefix is unchanged across leaves.
  - Concurrent identical publishers produce one immutable file; view-only changes do not invalidate stable and contract verification.
- **Edge cases:** Absent, invalid and changed inputs and concurrent publication where applicable.
