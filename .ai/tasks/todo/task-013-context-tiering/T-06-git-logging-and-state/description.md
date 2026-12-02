# Split Git, logging, and state instruction contracts

## Goal

Split Git, logging, and state instruction contracts for the instruction-tiering delivery.

## Context

- Dependencies: T-05.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Split Git, logging, and state instruction contracts.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** rules/*.md, rules/reference/*.md, affected consumers, docs/name-map.json, docs/USAGE.md, scripts/validate-contracts.sh, tests/fixtures/validator-runtime/*, tests/validator-runtime-oracle.py, scripts/check-context-tiering.py.

## Steps

1. Pin exact grouped policy, status and vocabulary readers and split only on coherent semantic boundaries.
2. Preserve current enforcement and state semantics with declared scope and legacy path handling.
3. Repoint approved verifier paths without changing assertions or creating new exemptions.

## Acceptance Criteria

- Each touched top-level rule fits 700 words and all its pre-existing exact template and enforcement checks pass (AC-05c, AC-08).
- Every changed instruction section has verifiable obligation-map coverage, and moved historical material adds no normative reference content (AC-03).

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - Each touched top-level rule fits 700 words and all its pre-existing exact template and enforcement checks pass (AC-05c, AC-08).
  - Every changed instruction section has verifiable obligation-map coverage, and moved historical material adds no normative reference content (AC-03).
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
