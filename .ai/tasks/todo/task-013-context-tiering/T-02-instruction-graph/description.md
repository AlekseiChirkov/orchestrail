# Measure and validate the instruction graph

## Goal

Measure and validate the instruction graph for the instruction-tiering delivery.

## Context

- Dependencies: T-01.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Measure and validate the instruction graph.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** scripts/measure-context.sh, scripts/measure-context.py, scripts/check-context-tiering.py.

## Steps

1. Freeze fixture coverage for graph, heading, reference, report, word and comparison behavior.
2. Resolve declared edges, select regions, measure each harness, and detect graph and source defects.
3. Implement deterministic comparisons and read-only command orchestration.

## Acceptance Criteria

- Size boundaries, textual coverage, cycles, missing references, sections, conditional expansion and unknowns match the complete fixture matrix (AC-01, AC-04, AC-09, AC-11–AC-14, AC-18, AC-19, AC-22, AC-24, AC-25).
- Strict comparison fixtures independently report every documented reason and the exact cutoff (AC-10); graph outputs agree with complete fixture expectations.

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - Size boundaries, textual coverage, cycles, missing references, sections, conditional expansion and unknowns match the complete fixture matrix (AC-01, AC-04, AC-09, AC-11–AC-14, AC-18, AC-19, AC-22, AC-24, AC-25).
  - Strict comparison fixtures independently report every documented reason and the exact cutoff (AC-10); graph outputs agree with complete fixture expectations.
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
