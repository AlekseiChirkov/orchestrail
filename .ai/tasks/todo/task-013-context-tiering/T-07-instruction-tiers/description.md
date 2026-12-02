# Apply the instruction tiers and preserve atomic obligations

## Goal

Apply the instruction tiers and preserve atomic obligations for the instruction-tiering delivery.

## Context

- Dependencies: T-06.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Apply the instruction tiers and preserve atomic obligations.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** rules/*.md, rules/reference/*.md, workflows/*.md, harness/*/always-on.md, docs/name-map.json, docs/USAGE.md, scripts/validate-contracts.sh, tests/fixtures/validator-runtime/*, tests/validator-runtime-oracle.py, tests/workflow-instructions.py, docs/analysis/*.

## Steps

1. Freeze acceptance of the remaining required limits and reachability.
2. Split remaining rules and declare only the obligations used by each applicable consumer.
3. Map all changed baseline sections and document disposition of every assigned audit finding.

## Acceptance Criteria

- Every rule and harness closure meets its hard word budget without removing obligations and every active rule/reference remains reachable (AC-08, AC-23).
- Every audit finding and scope change has evidence and a valid obligation-map disposition; changed frozen reader expressions retain their assertion and name (AC-03, AC-05c, AC-23).

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - Every rule and harness closure meets its hard word budget without removing obligations and every active rule/reference remains reachable (AC-08, AC-23).
  - Every audit finding and scope change has evidence and a valid obligation-map disposition; changed frozen reader expressions retain their assertion and name (AC-03, AC-05c, AC-23).
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
