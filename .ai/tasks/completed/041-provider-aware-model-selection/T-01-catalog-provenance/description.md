## Goal
Extend the catalog reader to validate provider provenance without rejecting legacy data.

## Context
- Dependencies: —. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Catalog provenance has a separately observable result.
- Coverage: AC-13, AC-20, AC-26.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Extend the catalog reader to validate provider provenance without rejecting legacy data.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** scripts/model-catalog.py, tests/model-catalog.py

## Steps
1. Accept legacy version 1 and validate version 2 per-row source bindings.
2. Check registered URL, parser, date and model identity.
3. Derive the display table and reject mismatched provenance before installation.

## Acceptance Criteria
- Legacy catalogs retain their existing table and evidence semantics.
- Version 2 rejects an unregistered URL, future source date or mismatched model ID and retains provenance with null quality and price.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-13 (REQ-13, REQ-17) → Given no catalog and a writable configuration directory, when the first workflow starts offline, then a validated bundled seed containing both providers is installed and no catalog entry alone authorizes execution.
  - AC-20 (REQ-15, REQ-17) → Given registered provider sources and no independent quality source, when refresh constructs a schema-valid candidate with both providers and null quality, then installation succeeds but those entries cannot qualify as verified recommendations without independent quality and current runtime evidence.
  - AC-26 (REQ-13, REQ-15, REQ-16) → With null price and quality, the installed seed and refresh retain validated per-model source URLs, dates and IDs. A mismatched ID or failure of a configured independent source leaves existing bytes unchanged.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
