# Validate instruction load metadata

## Goal

Validate instruction load metadata for the instruction-tiering delivery.

## Context

- Dependencies: —.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Validate instruction load metadata.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** scripts/measure-context.py, scripts/check-context-tiering.py, scripts/lint-instructions.py, scripts/check-lint-instructions.py, rules/contract-loads.md.

## Steps

1. Write failing parser and lint extension fixtures before implementation.
2. Implement the closed declaration grammar, condition registry and exact runtime contract.
3. Integrate the shared declaration validator with instruction lint and reference recognition.

## Acceptance Criteria

- Malformed, missing and valid load blocks produce the specified single findings and successful fixture outcome (AC-02, AC-21).
- The declared reference namespace resolves exact files and heading paths, and the runtime rule carries every required anchored line (AC-15, AC-28).

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - Malformed, missing and valid load blocks produce the specified single findings and successful fixture outcome (AC-02, AC-21).
  - The declared reference namespace resolves exact files and heading paths, and the runtime rule carries every required anchored line (AC-15, AC-28).
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
