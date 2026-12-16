# T-11-fix-main-integration — Integration with the advanced main

## Goal
The delivery stack lands on the current main: main's changes since the stack base are merged into the top stack branch, the merged tree passes the complete test runner under both reference interpreters within the 900 s ceiling with a clean coverage comparison, and the complete default validator passes.

## Context
- Source: task state `## Issue List → ### Approved` item 7. main advanced from af4596d to 9ed114f (autonomous specification delivery, macOS host compatibility, scoped capability evidence) while the stack was in review.
- Decisions: task state Assumptions "Integration with the advanced main", "Main's instruction-lint suite failures", "Main's new suites in the runner definition" (Orchestrator); the owner's 2026-12-05 approval of the two macOS-only skips.
- Off-limits: inherited task Off-limits; no retry; no assertion, table row or `subTest` parameter set weakened; every test-file change gets an independent review record.

## Scope
- **In scope:** the merge resolution (decision record renumbered to 0040, guard and oracle digests re-pinned over the unions); the seven suites main added as runner units; main's instruction-lint, context-pack, controller and source-guard failures on the merged tree; the coverage approvals for the macOS-only skips; the records of the integration.
- **Out of scope:** main's own features; the intermittent cleanup failure seen once in main's delivery-state suite.
- **Target files:** `scripts/check-lint-instructions.py`, `scripts/check-run-tests.py`, `scripts/test-set.json`, `scripts/check-context-pack.py`, `scripts/test-coverage-baseline.json`, `rules/contract-phases.md`, `workflows/spec-run.md`, `docs/audits/2026-11-25-rule-migration-map.md`, `tests/validator-runtime-oracle.py`, `tests/fixtures/validator-runtime/source_guard.py`, `tests/fixtures/validator-runtime/source_guard_exceptions.json`, `.ai/` records.

## Steps
1. Merge main into the top stack branch and resolve conflicts as unions with recomputed digests.
2. RED: runner completeness and definition tests against the merged suites; the full runner on the merged tree.
3. Register main's suites as units; repair the instruction sources and stale pins; record the owner-approved skips.
4. Independent review of every test-file change; full runner under both interpreters and the complete validator on the final tree.

## Acceptance Criteria
- The full runner on the final tree passes every unit under CPython 3.12.16 and 3.14 within 900 s with no coverage violation.
- The complete default validator exits 0 on the final tree.
- Every test-file change carries an independent review record stating that no row, parameter set or assertion was deleted or weakened.

## Test Plan
- **Level:** integration (the runner and the suites themselves) and smoke (the complete validator).
- **Edge cases:** suites added by main that the coverage baseline does not contain; platform-only tests that skip on Linux.
