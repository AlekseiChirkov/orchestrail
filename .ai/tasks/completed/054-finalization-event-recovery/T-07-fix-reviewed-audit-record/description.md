## Goal
Let the check of the rule migration audit accept the ten reviewed rows for the new finalization scripts, and nothing else.

## Context
- Dependencies: T-05 (it added the ten rows to the audit)
- Constraints: Python 3.11 standard library. English files without planning identifiers.
- Reason: The audit lists each retained use of the former finalization name, and one check requires a row for every such line. The new scripts and one workflow line added ten rows. Another check pins the digest of the audit file and rebuilds the original audit without later rows. Its digest and its filter were not updated, so it fails.
- Exclusive resources: none

Off-limits: No change to the audit file, to the pinned digest of the original audit, to another assertion or to product code. No filter that would also hide a changed or an unrelated row.

## Scope
- **In scope:** The digest of the reviewed audit and the filter that rebuilds the original audit, in one test.
- **Out of scope:** Every other check and the audit itself.
- **Target files:** scripts/check-lint-instructions.py

## Steps
1. Observe the failing test and compare the audit with its earlier version. Confirm that exactly ten rows were added and no other byte changed.
2. Leave out exactly these ten rows when the original is rebuilt, as narrowly as the existing filters do, and set the digest of the reviewed file.
3. Show with changed copies that an extra, a missing and an edited row still fail.

## Acceptance Criteria
- The test passes on the present audit, and the rebuilt original still has its unchanged digest.
- A copy of the audit with an added, removed or edited row fails, also when the row names one of the new scripts.
- No other line of the suite changes.

## Test Plan
- **Level:** contract
- **Quick command:** `python3 -I -B scripts/check-lint-instructions.py MigrationEvidenceContract`
- **Scenarios:**
  - Present audit → The test passes on the present audit, and the rebuilt original still has its unchanged digest.
  - Changed audit → A copy of the audit with an added, removed or edited row fails, also when the row names one of the new scripts.
  - Scope → No other line of the suite changes.
- **Edge cases:** a row for a new script in another table, line order, the workflow row beside older rows of the same workflow
