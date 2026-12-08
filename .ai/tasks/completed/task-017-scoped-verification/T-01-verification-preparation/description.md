# Prepare review evidence and manifests

## Goal

A preparation from the reference leaf fixture includes every accepted obligation, defined check and exact path digest, and repeated calls produce identical JSON.

## Context

- Dependencies: —.
- Constraints: Maintain Python standard-library portability, exact provenance and the existing review gates.
- Reason: CLI, Git and runbook parsing, exact source and evidence hashing, coverage and subject preparation. Review history and verdict enforcement follow in the record slice.

## Scope

- **In scope:** CLI, Git and runbook parsing, exact source and evidence hashing, coverage and subject preparation. Review history and verdict enforcement follow in the record slice.
- **Out of scope:** A new checker, policy or schema outside the accepted scoped-verification specification.
- **Target files:** scripts/scoped-verification.py, scripts/check-scoped-verification.py, scripts/test-set.json.
- **Source acceptance coverage:** AC-01, AC-03, AC-06, AC-07, AC-08, AC-10, AC-12, AC-21, AC-23, AC-24, AC-31, AC-32, AC-36. Verify each part that belongs to this leaf; verify shared cases end to end when its consumers are present.

## Steps

1. Resolve worktree, task, description, knowledge and runbook paths and reject invalid ownership before reading inputs.
2. Build the canonical obligation and check plan from exact section bytes and recognized placeholders.
3. Build the ordered review subject and publish one deterministic JSON response.

## Acceptance Criteria

- A preparation from the reference leaf fixture includes every accepted obligation, defined check and exact path digest, and repeated calls produce identical JSON.
- Changes and listed paths coexist with the expected status, and a nested or escaped path is refused with path-invalid.
- Disabled, invalid and unsupported invocations return their specified JSON result without a store write.

## Test Plan

- **Level:** integration.
- **Scenarios:**
  - A preparation from the reference leaf fixture includes every accepted obligation, defined check and exact path digest, and repeated calls produce identical JSON.
  - Changes and listed paths coexist with the expected status, and a nested or escaped path is refused with path-invalid.
  - Disabled, invalid and unsupported invocations return their specified JSON result without a store write.
- **Edge cases:** Empty or invalid inputs, changed evidence, failure recovery and stable existing behavior within this leaf.
