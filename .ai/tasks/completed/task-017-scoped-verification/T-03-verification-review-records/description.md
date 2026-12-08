# Publish review records and plan rechecks

## Goal

An unchanged eligible review carries only valid inspection evidence and applies finding-led scope. Changed contracts, ownership, stale evidence and merged results select the exact full scope.

## Context

- Dependencies: T-02.
- Constraints: Maintain Python standard-library portability, exact provenance and the existing review gates.
- Reason: Review record provenance and immutable publication, finding-led carry and expansion, exact failure outcomes. The workflow owner and state-marker integration follow.

## Scope

- **In scope:** Review record provenance and immutable publication, finding-led carry and expansion, exact failure outcomes. The workflow owner and state-marker integration follow.
- **Out of scope:** A new checker, policy or schema outside the accepted scoped-verification specification.
- **Target files:** scripts/scoped-verification.py, scripts/check-scoped-verification.py, .gitignore.
- **Source acceptance coverage:** AC-01, AC-02, AC-03, AC-04, AC-05, AC-06, AC-07, AC-09, AC-11, AC-12, AC-17, AC-21, AC-22, AC-29, AC-30, AC-33, AC-34, AC-43, AC-44, AC-45, AC-48, AC-49. Verify each part that belongs to this leaf; verify shared cases end to end when its consumers are present.

## Steps

1. Load and validate one review history snapshot and derive its prior, sequence and minimum scope.
2. Compute finding-led recheck obligations, validate coverage and outcomes, and enforce check, cross-path and verdict rules.
3. Publish the canonical record at the reserved sequence without replacing any prior publication.

## Acceptance Criteria

- An unchanged eligible review carries only valid inspection evidence and applies finding-led scope. Changed contracts, ownership, stale evidence and merged results select the exact full scope.
- Missing or stale coverage, wrong verdict or finding disposition, and incomplete receipts are refused with the specified reasons.
- Two concurrent records cannot overwrite or race past their reserved name, and eligible records are reused only after publication.

## Test Plan

- **Level:** integration.
- **Scenarios:**
  - An unchanged eligible review carries only valid inspection evidence and applies finding-led scope. Changed contracts, ownership, stale evidence and merged results select the exact full scope.
  - Missing or stale coverage, wrong verdict or finding disposition, and incomplete receipts are refused with the specified reasons.
  - Two concurrent records cannot overwrite or race past their reserved name, and eligible records are reused only after publication.
- **Edge cases:** Empty or invalid inputs, changed evidence, failure recovery and stable existing behavior within this leaf.
