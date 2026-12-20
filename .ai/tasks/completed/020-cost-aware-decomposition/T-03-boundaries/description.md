## Goal
Require structural evidence for each recorded boundary and reject unsupported economics.

## Context
- Dependencies: T-02. Use the accepted specification, current workflow contracts and preceding interfaces.
- Constraints: Offline standard library only. Keep the default validator and existing tests unchanged. Preserve prior test assertions.
- Purpose: Structural alternatives has a single independently verifiable outcome.

## Scope
- **In scope:** Require structural evidence for each recorded boundary and reject unsupported economics.
- **Out of scope:** Scheduling, price estimates, legacy migrations and live deployment.
- **Target files:** scripts/decomposition_engine.py, scripts/check-decomposition.py

## Steps
1. Validate boundary alternatives and codes.
2. Check structural evidence and economics.
3. Exercise malformed and duplicate decisions.

## Acceptance Criteria
- Require structural evidence for each recorded boundary and reject unsupported economics. All applicable scenarios below pass for this component.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-02 (REQ-03, REQ-04, REQ-06) — Given F0 variants where B-1 (chosen merge) lacks `compatible-risk`; a chosen split with codes `uncertainty`; a chosen split with code `cheaper-model`; a rejected merge with no codes; the section body `None — single module`; the body `None —`; when `verify` runs, then results are violation `boundary-row-invalid` (`B-1`), pass, violation, violation, pass and violation (`### Boundary Alternatives`) respectively.
  - AC-03 (REQ-05, REQ-33) — Given F0 without the `economics:` line, with `economics: calibrated`, with the line twice, or with the line after the classifier table, when `verify` runs, then each yields `economics-line-invalid`. When the delivered text is checked, then `## Structural boundaries` prescribes the exact marker and prohibits cost, token, probability and duration estimates in plans and descriptions.
  - AC-04 (REQ-07, REQ-13, REQ-35) — Given the baseline and delivered rules, when their classifier bodies are compared, then `## Autonomous Subtask Classifier` is unchanged. When Discovery's writing instructions are inspected, then `Depends On` carries each named shared-file and interface ordering constraint, the cross-repository summary is derived from those edges, and listed composite integration order alone requires no sibling edge. In F0, the two children with no dependency between them remain valid.
- **Edge cases:** Exercise invalid, absent and conflicting evidence affecting this component. Shared cases cover only the current boundary until combined Validation.
