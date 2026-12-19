## Goal
Run one due refresh without blocking selection and preserve the previous usable catalog on failure.

## Context
- Dependencies: T-02, T-03. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Background refresh has a separately observable result.
- Coverage: AC-14, AC-15, AC-16, AC-18, AC-19, AC-21.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Run one due refresh without blocking selection and preserve the previous usable catalog on failure.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** scripts/model-catalog.py, scripts/catalog_refresh.py, tests/model-catalog.py

## Steps
1. Evaluate UTC age and network permission once per invocation.
2. Spawn a detached bounded worker without inherited lease handles or credentials.
3. Recheck under the shared lock and publish a validated candidate atomically.
4. Record a sanitized failure for later retry and keep explicit refresh observable.

## Acceptance Criteria
- A 13-day catalog schedules nothing and a 14-day catalog schedules one attempt while lookup returns before the worker finishes.
- Lock contention, offline mode, timeout, interruption and failed replacement preserve matching data and date, with a later retry.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-14 (REQ-14, REQ-15) → Given a valid catalog at least 14 days old, when a workflow starts and refresh produces a fully valid candidate with dated sources, then selection continues without waiting and the candidate atomically replaces the cache after validation.
  - AC-15 (REQ-15, REQ-16) → Given an existing valid catalog, when refresh encounters an outage, malformed or future-dated evidence, concurrent lock, process interruption or failed replacement, then the original bytes remain usable, selection continues and the failure is reported or recorded for the next invocation.
  - AC-16 (REQ-13, REQ-16) → Given a missing catalog and an unwritable directory or unavailable seed, when selection runs, then initialization reports its failure, creates no partial catalog and uses an otherwise permitted fallback or session default.
  - AC-18 (REQ-13, REQ-15) → Given simultaneous initialization, refresh or owner creation, when competing operations run, then the shared lock and no-replace initialization expose only a complete validated catalog, and initialization never overwrites an owner-created catalog; a later valid refresh may replace it.
  - AC-19 (REQ-14, REQ-15, REQ-16) → Given a seed whose catalog refresh date is 14 or more days old, when a workflow starts, then refresh is scheduled; when replacement is interrupted, the catalog and its embedded refresh timestamp remain a matching old or new version. Invalid or future dates cause fallback with preserved bytes.
  - AC-21 (REQ-15, REQ-16) → Given a candidate dated today with no future source evidence and an installed catalog no newer than today, when refresh validates it, then the temporal check passes; a candidate dated before today or with future source evidence is rejected without replacing the installed bytes.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
