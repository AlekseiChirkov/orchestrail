# Document and verify scoped verification delivery

## Goal

The documentation describes provenance, reuse opt-in, fallback and storage, and the Accepted ADR records each required design term and audit disposition.

## Context

- Dependencies: T-04.
- Constraints: Maintain Python standard-library portability, exact provenance and the existing review gates.
- Reason: User-facing documentation, the Accepted ADR, audit proposal disposition, full release checks and deployment staging. Add the new ADR file under the next verified index number.

## Scope

- **In scope:** User-facing documentation, the Accepted ADR, audit proposal disposition, full release checks and deployment staging. Add the new ADR file under the next verified index number.
- **Out of scope:** A new checker, policy or schema outside the accepted scoped-verification specification.
- **Target files:** scripts/check-scoped-verification.py, scripts/README.md, docs/USAGE.md, docs/PIPELINE.md, .ai/principles/domain.md, .ai/memory/architecture.md, .ai/context/runbook.md, .ai/adr/index.md, .ai/adr/0041-scoped-verification.md, scripts/test-coverage-baseline.json.
- **Source acceptance coverage:** AC-19, AC-22, AC-25, AC-26. Verify each part that belongs to this leaf; verify shared cases end to end when its consumers are present.

## Steps

1. Document configuration, receipt and record behavior, disable and cleanup procedures, and the relevant source and skill inventory.
2. Record the accepted design and any audit proposal dispositions in the next ADR and update the index.
3. Verify the frozen validator, golden suite, context and lint checks, registered suite and staged deployment path.
4. Run the full sequential suite on a clean committed tip with CPython 3.12.16 and refresh the committed coverage baseline with --previous.

## Acceptance Criteria

- The documentation describes provenance, reuse opt-in, fallback and storage, and the Accepted ADR records each required design term and audit disposition.
- The standalone acceptance suite is registered without editing frozen validator tests, and the required contract tests and staged installation succeed.

## Test Plan

- **Level:** contract.
- **Scenarios:**
  - The documentation describes provenance, reuse opt-in, fallback and storage, and the Accepted ADR records each required design term and audit disposition.
  - The standalone acceptance suite is registered without editing frozen validator tests, and the required contract tests and staged installation succeed.
- **Edge cases:** Empty or invalid inputs, changed evidence, failure recovery and stable existing behavior within this leaf.
