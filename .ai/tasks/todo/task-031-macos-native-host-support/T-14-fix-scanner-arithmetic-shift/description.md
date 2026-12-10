## Goal
`scripts/portability-scan.py` does not treat `<<` inside arithmetic (`(( … ))`, `$(( … ))`) as a
here-document start, so a later banned form is still reported.

## Context
- Dependencies: T-13 (stack parent only).
- Constraints: Issue List #7 (important; T-03 Do Now). Reproduction: `(( y = x << 2 ))` followed by
  `nproc` reports nothing. Adding a scenario to `tests/portability-guard.py` requires the validator
  inventory re-pin.
- Reason: one scanner defect; dedicated because the re-pin exceeds three files.

Off-limits: weakening the scanner's here-document handling for real here-documents.

## Scope
- **In scope:** here-document detection in the scanner; a failing scenario; re-pin.
- **Target files:** `scripts/portability-scan.py`, `tests/portability-guard.py`, `tests/fixtures/validator-runtime/*`, `tests/validator-runtime-oracle.py`.

## Steps
1. Add a failing scenario: a fixture with `(( y = x << 2 ))` and `$(( x << 1 ))` before `nproc`
   expects one `nproc` finding; observe RED.
2. Skip here-document detection inside arithmetic contexts.
3. Run all scanner scenarios and the repository scan; re-pin; full validator.

## Acceptance Criteria
- The arithmetic-shift fixture yields exactly one finding, for `nproc`, exit 1.
- Existing banned/allowed scenarios and the repository scan keep their results.

## Test Plan
- **Level:** unit (scanner on fixture roots).
- **Scenarios:** arithmetic shift then banned form → reported; real here-document body → still ignored.
- **Edge cases:** `<<<` here-strings, `<<-` here-documents, shift inside `$(( ))`.
