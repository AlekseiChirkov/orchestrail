# Capability contract checks

## Goal
Validate the canonical rule reference, bootstrap table and capability behavior table against declared source and harness records.

## Context
- Dependencies: T-02. The stack preserves the preceding verified source and check surfaces.
- Constraints: Use exact REQ-14/15 and DM-4 contracts. Any extension key must be present in every declared harness. A fixture must use valid declaration records.
- Reason: Freeze capability fixtures → validate required rows and extensions → verify strict output.

Off-limits: Prior phase evidence, real harness destinations, frozen check identities,
historical task and journal bytes, and authorization or protected-status behavior.

## Scope
- **In scope:** Validate the canonical rule reference, bootstrap table and capability behavior table against declared source and harness records.
- **Out of scope:** Live deployment, task cleanup, compatibility aliases, and subsequent specifications.
- **Target files:** `scripts/lint-instructions.py`, `scripts/check-lint-instructions.py`

## Steps
1. Add failing fixture cases for anchor absence or duplication, a wrong or excess bootstrap row, a missing capability behavior, invalid workflow and undeclared extension.
2. Validate the contract-phases sections and the exact required table structure from parsed instruction sources.
3. Check canonical keys and the intersection of declared extension keys across harnesses. Keep missing tools and the sequential fallback explicit in the delivered contract.
4. Rerun standalone tests with accepted, missing and misspelled extension keys.

## Acceptance Criteria
- AC-08/09: Bad anchors and bootstrap/behavior tables report the specified checker codes. The six exact rows and five required behaviors pass when all named files exist.
- AC-47: A shared valid extension key passes. A misspelling or a record missing from any harness reports `capability-behaviour-table-invalid`.

## Test Plan
- **Level:** unit, contract, smoke
- **Scenarios:** Exercise each named diagnostic and valid control in temporary roots with two adapter declarations. Support legacy phase paths only through the canonical future rename stage, without a production checker bypass.
- **Edge cases:** Missing, ambiguous, legacy, relocated or otherwise invalid inputs at each affected boundary.
