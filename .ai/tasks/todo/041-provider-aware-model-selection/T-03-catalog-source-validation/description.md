## Goal
Build complete candidates from registered, dated provider documents.

## Context
- Dependencies: T-01. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Refresh candidate construction has a separately observable result.
- Coverage: AC-14, AC-15, AC-20, AC-21, AC-26.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Build complete candidates from registered, dated provider documents.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** scripts/catalog_sources.py, scripts/catalog_sources.json, tests/model-catalog.py

## Steps
1. Register exact HTTPS locations, parser names and required provider coverage.
2. Verify transport, final URL, parser-specific dates and model mappings.
3. Separate independent quality from price and availability.
4. Validate complete candidate and temporal constraints against installed data.

## Acceptance Criteria
- Wrong source, redirect outside the registry, future evidence, stale candidate or failed configured source rejects the candidate.
- Without a configured quality source a candidate dated today retains null quality and verified provider provenance.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-14 (REQ-14, REQ-15) → Given a valid catalog at least 14 days old, when a workflow starts and refresh produces a fully valid candidate with dated sources, then selection continues without waiting and the candidate atomically replaces the cache after validation.
  - AC-15 (REQ-15, REQ-16) → Given an existing valid catalog, when refresh encounters an outage, malformed or future-dated evidence, concurrent lock, process interruption or failed replacement, then the original bytes remain usable, selection continues and the failure is reported or recorded for the next invocation.
  - AC-20 (REQ-15, REQ-17) → Given registered provider sources and no independent quality source, when refresh constructs a schema-valid candidate with both providers and null quality, then installation succeeds but those entries cannot qualify as verified recommendations without independent quality and current runtime evidence.
  - AC-21 (REQ-15, REQ-16) → Given a candidate dated today with no future source evidence and an installed catalog no newer than today, when refresh validates it, then the temporal check passes; a candidate dated before today or with future source evidence is rejected without replacing the installed bytes.
  - AC-26 (REQ-13, REQ-15, REQ-16) → With null price and quality, the installed seed and refresh retain validated per-model source URLs, dates and IDs. A mismatched ID or failure of a configured independent source leaves existing bytes unchanged.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
