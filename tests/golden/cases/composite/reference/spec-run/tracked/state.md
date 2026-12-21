spec_path: .ai/specs/01-money-amounts.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: complete
- validation: complete

## Solution Design

### Decision

Keep each change in its owning module and verify the public behavior with open tests.

### Off-limits

Keep the package layout and the parser and formatter interfaces.

### Invariants

Parsing and formatting share integer cents.

### Acceptance Criteria
- AC-01 Valid strings produce integer cents and invalid strings raise ValueError.
- AC-02 Formatting produces a signed amount with two fractional digits.
- AC-03 Canonical amounts round-trip through the shared integer representation.

## Decomposition

- decomposition: complete
- subtasks: T-01, T-01a, T-01b
- composites: T-01 (T-01a, T-01b)

## Subtask Progress

[composite] T-01 | Parse and format amounts | rollup: done | integration-validation: complete
  children: T-01a, T-01b
  branch: feat/money-amounts
  base_branch: main
  base_commit: acc21d2985949149c7456518ef4d0353ded3587a
  commits: {C3} Merge branch 'feat/money-amounts--parse' into feat/money-amounts, {C4} chore: update task records, {C7} Merge branch 'feat/money-amounts--format' into feat/money-amounts
  pr: none
  blocker: none
  notes: Parser and formatter share an integer cents contract. The canonical amount round-trip test passed.

T-01a | Parse amounts | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/money/parse.py, tests/test_parse.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Parse integer cents → test_parse_amount_returns_cents_and_rejects_invalid_text
  branch: feat/money-amounts--parse
  base_branch: feat/money-amounts
  base_commit: acc21d2985949149c7456518ef4d0353ded3587a
  commits: {C1} test: Cover amount parsing, {C2} feat: Parse integer cents
  merge_commit: {C3}
  pr: none

T-01b | Format amounts | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/money/format.py, tests/test_format.py, tests/test_round_trip.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Format integer cents → test_format_amount_keeps_sign_and_two_fractional_digits, test_canonical_amounts_round_trip
  branch: feat/money-amounts--format
  base_branch: feat/money-amounts
  base_commit: {C4}
  commits: {C5} test: Cover amount formatting, {C6} feat: Format integer cents
  merge_commit: {C7}
  pr: none

## Contract Check

### Invariants
| Invariant | Status |
|-----------|--------|
| Parsing and formatting share integer cents. | PASS |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| AC-01 | PASS: Valid strings produce integer cents and invalid strings raise ValueError. |
| AC-02 | PASS: Formatting produces a signed amount with two fractional digits. |
| AC-03 | PASS: Canonical amounts round-trip through the shared integer representation. |

### Off-limits
| Constraint | Status |
|------------|--------|
| Keep the package layout and the parser and formatter interfaces. | PASS |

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

## Spec Sync

sync: complete
synced_at: 2001-01-01T00:00:00.000Z
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/01-money-amounts.md
