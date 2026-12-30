## Goal
Follow the dependencies of an obligation for every accepted spelling of a section, so that a changed dependency always makes older evidence stale.

## Context
- Dependencies: T-05 (the reviewed module, command and suite)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The input and result shapes stay as they are.
- Reason: The reader accepts a short heading and the full heading path for one section. Containment is decided by comparing the text, so a dependency named the other way is not followed and the record stays complete after a change.
- Exclusive resources: none

Off-limits: No change to the behavior of the existing `check`, `measure`, `compare`, `obligations` and `evidence` operations. No copied rule text, no file writes, network, activation, deployment or edit of installed copies. No new check in the frozen validator inventory. No weaker existing test.

## Scope
- **In scope:** Containment of sections when dependencies are followed, the behavior for sections that cannot be read, and every other place that compares two sections by the text of their headings.
- **Out of scope:** The optional findings of the review, new input fields and changed result shapes.
- **Target files:** scripts/obligation_coverage.py, scripts/check-obligation-coverage.py, docs/OBLIGATION-COVERAGE.md

## Steps
1. Add failing tests for a dependency that names the owner section in another accepted spelling, and for a short child below a short parent. Cover the module and the command.
2. Decide containment from the sections that the reader returns: the same file and a range that holds the other range. Read a section only for a scope that is authorized to read it.
3. Keep a conservative result when one of the two sections cannot be resolved. It must never remove a dependency that the text comparison finds today.
4. Check every other comparison of two headings for a false complete or equal result with the same cause. Correct it or record why it is conservative.
5. State the rule in the module text and in the guide.

## Acceptance Criteria
- An owner section is named by a short heading and a dependency by its full path, or the reverse. After a change of what the owner depends on, the older evidence is stale, the record has gaps and the command returns 1. (covers: AC-07)
- The same holds for a child section below a parent in every combination of short and full names, and a section beside it is not followed.
- For equal content, records that differ only in the accepted spelling of a dependency give the same rows apart from the printed spelling.
- When a section is missing, repeated or not authorized, no dependency found by the present text comparison is lost, and the record is not complete for that reason alone.
- All existing tests pass without a changed assertion.

## Test Plan
- **Level:** integration, contract
- **Quick command:** `python3 -I -B scripts/check-obligation-coverage.py`
- **Scenarios:**
  - AC-07 → An owner section is named by a short heading and a dependency by its full path, or the reverse. After a change of what the owner depends on, the older evidence is stale, the record has gaps and the command returns 1.
  - Children → The same holds for a child section below a parent in every combination of short and full names, and a section beside it is not followed.
  - Spelling → For equal content, records that differ only in the accepted spelling of a dependency give the same rows apart from the printed spelling.
  - Unreadable → When a section is missing, repeated or not authorized, no dependency found by the present text comparison is lost, and the record is not complete for that reason alone.
- **Edge cases:** whole file as owner or dependency, chain across three files with mixed names, cycle, two sections with the same heading text, a section authorized only for another role
