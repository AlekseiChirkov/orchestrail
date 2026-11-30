# Preserve completed phase evidence through whole-spec closure

## Goal
Read the completed earlier phase after the same specification is completed and archived.

## Context
- Dependencies: T-07 and the prior phase's completed journal.
- The owner's 2026-11-30 direction authorizes this compatibility repair and integration.
- The current exact identity ledger's locator follows the approved spec without changing its approved occurrence.

## Scope
- **In scope:** Exact read-only earlier-phase inspection, eligible whole-spec archival, and the exact ledger location.
- **Out of scope:** New cleanup authority, changes to historical task/journal bindings or snapshots, broad hash exceptions, or unrelated path migration.
- **Target files:** scripts/check-phase-finalize.py, scripts/phase-finalize.py, scripts/finalization_archive.py, scripts/README.md, and the precise current ledger and completion metadata.

## Steps
1. Reproduce refusal on metadata-only successor inspection, unresolved historical handoff, and stale archive locator.
2. Implement and verify the bounded read-only path and mechanical ledger relocation.
3. Independently verify preserved original authority and the changed surface, then apply the completion metadata.

## Acceptance Criteria
- Earlier-phase historical inspection uses immutable original evidence and accepts only a proven completion metadata successor and its journaled archive.
- Mutation, tampering, ambiguous or incorrect successor, and genuinely deferred scope remain blocked.
- Eligible spec archival updates only its exact current ledger locator. The protected validator and journal semantics remain intact.

## Test Plan
- **Level:** integration and contract.
- **Scenarios:** Exercise unchanged, completed and archived spec paths, competing and altered evidence, exact ledger update, and the full isolated stage.
- **Edge cases:** Incomplete phases, duplicate evidence, wrong completion header, moved spec without its exact later journal, and unrecognized locator rows.
