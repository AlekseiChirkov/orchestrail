## Goal
Install a validated bundled catalog on first use or installation without replacing owner files.

## Context
- Dependencies: T-01. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Offline catalog initialization has a separately observable result.
- Coverage: AC-13, AC-16, AC-17, AC-18, AC-19.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Install a validated bundled catalog on first use or installation without replacing owner files.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** scripts/model-catalog.py, scripts/sync.sh, docs/model-catalog-seed.md, tests/model-catalog.py

## Steps
1. Build a dated seed covering both providers and all tiers from verified references.
2. Validate before taking the shared catalog lock and recheck absence under it.
3. Publish without replacement from the same directory and preserve the build date.
4. Invoke from installation and first lookup with offline diagnostics.

## Acceptance Criteria
- Two simultaneous initializers expose one complete valid file and preserve a racing owner creation.
- Unreadable, corrupt and existing valid files remain unchanged, and an unwritable directory leaves no partial file.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-13 (REQ-13, REQ-17) → Given no catalog and a writable configuration directory, when the first workflow starts offline, then a validated bundled seed containing both providers is installed and no catalog entry alone authorizes execution.
  - AC-16 (REQ-13, REQ-16) → Given a missing catalog and an unwritable directory or unavailable seed, when selection runs, then initialization reports its failure, creates no partial catalog and uses an otherwise permitted fallback or session default.
  - AC-17 (REQ-13, REQ-15, REQ-16) → Given an existing valid owner catalog, when Orchestrail is installed or starts offline, then the seed does not overwrite it; a corrupt existing catalog is preserved and reported.
  - AC-18 (REQ-13, REQ-15) → Given simultaneous initialization, refresh or owner creation, when competing operations run, then the shared lock and no-replace initialization expose only a complete validated catalog, and initialization never overwrites an owner-created catalog; a later valid refresh may replace it.
  - AC-19 (REQ-14, REQ-15, REQ-16) → Given a seed whose catalog refresh date is 14 or more days old, when a workflow starts, then refresh is scheduled; when replacement is interrupted, the catalog and its embedded refresh timestamp remain a matching old or new version. Invalid or future dates cause fallback with preserved bytes.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
