# Document and verify context packet delivery

## Goal

Document and verify context packet delivery within the documented packet interface and workflow constraints.

## Context

- Dependencies: T-04.
- Constraints: One sequential branch and one independent validation boundary. The coordinator alone owns commits and shared records.

Off-limits: Weaken frozen assertions, change checkpoint semantics, alter protected sections, perform paid evaluation, or expand the feature beyond the specified context contracts.

## Scope

- **In scope:** Document the delivered contracts, finish the architecture record and run the integrated acceptance, validation, instruction, deployment and offline regression checks.
- **Out of scope:** Other leaves and unrelated changes.
- **Target files:** scripts/check-context-pack.py, scripts/README.md, docs/USAGE.md, docs/PIPELINE.md, .ai/principles/domain.md, .ai/memory/architecture.md, .ai/context/runbook.md, .ai/context/environment.md, .ai/adr/index.md

## Steps

1. Write and observe failing standalone acceptance or text-contract tests.
2. Implement the scoped change while preserving prior verified behavior.
3. Run the new and existing applicable checks and report exact evidence.

## Acceptance Criteria

- Satisfy the named acceptance criteria for this slice: AC-21–AC-23 and AC-36, plus a full-suite rerun and requirement traceability.
- The standalone packet suite, default validator, instruction checker and isolated deployment report no failures.
- The offline golden suite passes with byte-identical expectations and the documentation covers all required terms and operational details.

## Test Plan

- **Level:** contract and integration.
- **Scenarios:** AC-21–AC-23 and AC-36, plus a full-suite rerun and requirement traceability.
  - The standalone packet suite, default validator, instruction checker and isolated deployment report no failures.
  - The offline golden suite passes with byte-identical expectations and the documentation covers all required terms and operational details.
- **Edge cases:** Absent, invalid and changed inputs and concurrent publication where applicable.
