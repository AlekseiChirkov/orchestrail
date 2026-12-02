# Verify exact report evidence and obligation maps

## Goal

Verify exact report evidence and obligation maps for the instruction-tiering delivery.

## Context

- Dependencies: T-02.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Verify exact report evidence and obligation maps.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** scripts/measure-context.py, scripts/check-context-tiering.py.

## Steps

1. Freeze evidence reference and map validation successes and failures.
2. Implement bounded scope resolution and byte hashing and validate obligation-map dispositions and reach.
3. Verify filesystem, process and output determinism across all supported invocations.

## Acceptance Criteria

- Evidence construction and verification accept exact matching bytes and reject malformed, missing and ambiguous sources as specified (AC-16).
- Coverage fixtures reject omitted sections, missing recipients and unjustified scope narrowing, and every command passes the read-only determinism audit (AC-06, AC-17, AC-26, AC-27).

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - Evidence construction and verification accept exact matching bytes and reject malformed, missing and ambiguous sources as specified (AC-16).
  - Coverage fixtures reject omitted sections, missing recipients and unjustified scope narrowing, and every command passes the read-only determinism audit (AC-06, AC-17, AC-26, AC-27).
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
