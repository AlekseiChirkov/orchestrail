# Installed name and bootstrap checks

## Goal
Enforce source kinds, collision-free installed names, and ordered bootstrap limits under the existing strict instruction checker.

## Context
- Dependencies: T-01. The stack preserves the preceding verified source and check surfaces.
- Constraints: Use DM-1, DM-2 and DM-15–DM-19. Phase 1 fixtures rely on executable references and exact diagnostic codes. Intermediate delivered-tree failures must be explicit.
- Reason: Freeze naming and bootstrap fixtures → implement checker rules → verify negatives.

Off-limits: Prior phase evidence, real harness destinations, frozen check identities,
historical task and journal bytes, and authorization or protected-status behavior.

## Scope
- **In scope:** Enforce source kinds, collision-free installed names, and ordered bootstrap limits under the existing strict instruction checker.
- **Out of scope:** Live deployment, task cleanup, compatibility aliases, and subsequent specifications.
- **Target files:** `scripts/lint-instructions.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py` where installation fixtures need new names

## Steps
1. Add failing fixture cases for missing and invalid kinds, stem and casefolded install collisions, required bootstrap headings and lengths, and reserved-name evidence.
2. Implement checks in the existing checker, reusing name-map, Markdown, and installation parsing. Distinguish installed names from any alternate naming suggested by a reservation.
3. Keep exact retained-line matching, valid fenced samples, and reference diagnostics. Register named bootstrap overflow exceptions only at their exact audited word count.
4. Run strict fixtures for valid and invalid sources and a disposable stage case exercising installed names.

## Acceptance Criteria
- AC-10/11/14/16/21/29/44: Each malformed name, collision, invalid bootstrap count or reference fixture produces the specified diagnostics. The exact allowed count, valid names and supported references pass.
- AC-21/29: The checker reports a collision for a recorded reserved name until the map uses the required prefixed name, and it rejects an invocation of the uninstalled unprefixed name.

## Test Plan
- **Level:** unit, contract, smoke
- **Scenarios:** Use isolated fixtures for phase and install namespace collisions, 300/301-word boundaries, exact/mismatched exceptions, malformed references, explicit reservation and its absence.
- **Edge cases:** Missing, ambiguous, legacy, relocated or otherwise invalid inputs at each affected boundary.
