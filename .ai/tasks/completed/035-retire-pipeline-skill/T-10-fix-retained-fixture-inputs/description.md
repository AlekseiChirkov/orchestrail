# Verify retained deployment fixture inputs

## Goal

Keep the existing standalone retirement and source deployment checks valid when the current source also contains project navigation.

## Context

- Dependencies: T-07-fix-retirement-verification-fixtures and T-09-fix-migration-audit-uniqueness.
- The release run observed missing selected-source dependencies in the isolated navigation fixtures and stale architecture inventory figures. The same failures reproduced on the integration base.

## Scope

Update the two affected test fixture packages and the shared architecture inventory. Preserve the live installer, project navigation implementation, migration receipts, and test identities.

Target files: scripts/check-context-tiering.py, scripts/check-lint-instructions.py, .ai/memory/architecture.md

## Steps

1. Assert exact required source fixture inputs and observe the missing paths.
2. Package the navigation sources and model the source binding and native rule in the existing fixtures.
3. Record the actual source inventory and verify the affected standalone checks.

## Acceptance Criteria

- The isolated source fixtures contain all required navigation sources and retain the retirement registry.
- Installed guide bytes and the native rule are checked without changing canonical rename records.
- Architecture inventory counts agree with the actual files and the modified test methods retain their identities.
- Navigation production files and the separate runner inventory issue remain as recorded on the integration base.

## Test Plan

- **Level:** contract
- **Scenarios:** Run exact fixture source and installed instruction comparisons, current inventory projections, and the affected Linux standalone units.
- **Edge cases:** Missing source files, independently named rules, and source-bound helper paths.
