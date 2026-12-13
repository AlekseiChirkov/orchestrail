# Retain unique migration audit entries

## Goal

Check that each approved change appears exactly once in the canonical migration audit.

## Context

- Dependencies: T-07-fix-retirement-verification-fixtures and T-08-fix-replaced-retired-skill-files.
- Reason: The new integration base added the task naming receipt that the existing retirement fixture used to supply synthetically. The Linux lint suite observed two identical pairs.

## Scope

Read the canonical migration audit in the existing lint test. Preserve its exact count equality and task naming assertions. Keep the recorded receipt, source fixture, and coverage inventory intact.

Target file: scripts/check-lint-instructions.py

## Steps

1. Assert exactly one counted task naming receipt and observe the combined source fail.
2. Use the rows read from the canonical audit and remove the duplicated synthetic row.
3. Verify the existing audit class and the full relevant checks.

## Acceptance Criteria

- Every superseded check still matches the amendment by exact identity and multiplicity.
- The existing task naming receipt is counted once and the exact historical and current command naming checks pass.
- The canonical audit remains byte-identical to the integration base.

## Test Plan

- **Level:** contract
- **Scenarios:** Observe a duplicate receipt before the repair, then run the same test with the unchanged canonical audit.
- **Edge cases:** Missing or duplicated rows fail the count check or multiset equality.
