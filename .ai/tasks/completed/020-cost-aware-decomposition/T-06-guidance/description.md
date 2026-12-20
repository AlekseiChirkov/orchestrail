## Goal
Explain decomposition obligations and how to inspect observed evidence.

## Context
- Dependencies: T-05. Use the accepted specification, current workflow contracts and preceding interfaces.
- Constraints: Offline standard library only. Keep the default validator and existing tests unchanged. Preserve prior test assertions.
- Purpose: Decomposition guidance has a single independently verifiable outcome.

## Scope
- **In scope:** Explain decomposition obligations and how to inspect observed evidence.
- **Out of scope:** Scheduling, price estimates, legacy migrations and live deployment.
- **Target files:** .ai/principles/domain.md, .ai/adr/0053-decomposition-contract.md, .ai/adr/index.md, .ai/memory/architecture.md, docs/USAGE.md, scripts/README.md, scripts/check-decomposition.py

## Steps
1. Document coverage vocabulary and architectural rationale.
2. Explain the offline verifier and report options.
3. Test operating references and decision links.

## Acceptance Criteria
- Explain decomposition obligations and how to inspect observed evidence. All applicable scenarios below pass for this component.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-25 (REQ-32, REQ-37, REQ-38) — Given the delivered tree, then `.ai/principles/domain.md` has vocabulary rows (lines starting `| **<term>** |`) for Spec criterion, Coverage, Covers tag, Integration owner, Interface contract and Boundary alternative; `.ai/adr/index.md` has a row with status `Accepted` whose title contains "decomposition"; `.ai/memory/architecture.md` and `scripts/README.md` contain `scripts/decomposition.py`; and `docs/USAGE.md` contains `decomposition.py overhead`, `--controller-summary` and `--context-records`.
- **Edge cases:** Exercise invalid, absent and conflicting evidence affecting this component. Shared cases cover only the current boundary until combined Validation.
