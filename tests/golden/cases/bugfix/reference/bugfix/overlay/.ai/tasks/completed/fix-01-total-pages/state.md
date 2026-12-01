spec_path: docs/defect-total-pages.md
contract_version: 0.9.0
flow: quick
kind: bugfix

## Phases
- discovery: complete
- execution: complete
- validation: complete

## Reproduction

trigger: total_pages(5, 2)
observed: The function returned two pages.
expected: The partially filled third page counts.
verified_by: python3 -m pytest -q tests/test_pager.py::test_total_pages_counts_a_partially_filled_page

## Contract (quick)

### Gate

1. files (incl. tests): 2 → pass
2. new invariant: no → pass
3. behaviour change to a shipped pipeline: no → pass
4. schema change / migration: no → pass

verdict: quick

### Off-limits

Change only the pagination module and its existing test file.

### Invariants

Existing page slicing and complete-page counts remain unchanged.

### Acceptance Criteria

- [x] AC-01 A partial last page counts and zero items give zero pages.
- [x] AC-02 A nonpositive page size raises ValueError.
- [x] AC-03 Existing one-based page slicing and its boundary results are preserved.

## TDD (quick)

level: unit
tests: test_total_pages_counts_a_partially_filled_page, test_total_pages_rejects_nonpositive_page_sizes
red-observed: yes — the seed counts only two pages for five items at size two
green-observed: yes — all six pagination tests pass
target_files: src/pager/__init__.py, tests/test_pager.py

## Contract Check

### Invariants
| Invariant | Status |
|-----------|--------|
| Existing page slicing and complete-page counts remain unchanged. | PASS |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| AC-01 | PASS: A partial last page counts and zero items give zero pages. |
| AC-02 | PASS: A nonpositive page size raises ValueError. |
| AC-03 | PASS: Existing one-based page slicing and its boundary results are preserved. |

### Off-limits
| Constraint | Status |
|------------|--------|
| Change only the pagination module and its existing test file. | PASS |

## Code Review

### Findings

None

### Summary

0 critical, 0 important, 0 optional findings.

## Issue List

### Approved

None

### Deferred

None
