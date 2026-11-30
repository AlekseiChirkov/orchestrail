spec_path: docs/word-statistics.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

## Solution Design

### Decision

Keep each change in its owning module and verify the public behavior with open tests.

### Off-limits

Change only the three word statistics modules and their paired tests.

### Invariants

Each module uses the agreed input and output types.

### Acceptance Criteria
- AC-01 Tokenization handles Unicode casefolding and punctuation.
- AC-02 Counting combines occurrences of each token.
- AC-03 Ranking sorts ties alphabetically and respects the limit.

## Subtask Progress

T-01 | Tokenize words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/tokenize.py, tests/test_tokenize.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Tokenize casefolded words → test_tokenize_casefolds_unicode_and_splits_punctuation

T-02 | Count words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/counts.py, tests/test_counts.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Count word occurrences → test_word_counts_combines_case_variants

T-03 | Rank words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/top.py, tests/test_top.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Rank words by frequency → test_top_words_orders_ties_and_handles_limits

## Contract Check

### Invariants
| Invariant | Status |
|-----------|--------|
| Each module uses the agreed input and output types. | PASS |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| AC-01 | PASS: Tokenization handles Unicode casefolding and punctuation. |
| AC-02 | PASS: Counting combines occurrences of each token. |
| AC-03 | PASS: Ranking sorts ties alphabetically and respects the limit. |

### Off-limits
| Constraint | Status |
|------------|--------|
| Change only the three word statistics modules and their paired tests. | PASS |

## Code Review

No findings.

## Issue List

### Approved

None

### Deferred

None
