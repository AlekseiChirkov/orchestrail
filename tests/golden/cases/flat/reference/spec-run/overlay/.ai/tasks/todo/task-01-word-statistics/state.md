spec_path: .ai/specs/01-word-statistics.md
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

## Decomposition

- decomposition: complete
- subtasks: T-01, T-02, T-03

## Subtask Progress

T-01 | Tokenize words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/tokenize.py, tests/test_tokenize.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Tokenize casefolded words → test_tokenize_casefolds_unicode_and_splits_punctuation
  branch: feat/tokenize-words
  base_branch: main
  base_commit: 6ff00c1ed4c350af52a5576098d2663b256d0674
  commits: {C1} test: Cover tokenization, {C2} feat: Tokenize casefolded words
  pr: none

T-02 | Count words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/counts.py, tests/test_counts.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Count word occurrences → test_word_counts_combines_case_variants
  branch: feat/count-words
  base_branch: feat/tokenize-words
  base_commit: {C2}
  commits: {C3} test: Cover word counts, {C4} feat: Count word occurrences
  pr: none

T-03 | Rank words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/top.py, tests/test_top.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Rank words by frequency → test_top_words_orders_ties_and_handles_limits
  branch: feat/rank-words
  base_branch: feat/count-words
  base_commit: {C4}
  commits: {C5} test: Cover word ranking, {C6} feat: Rank words by frequency
  pr: none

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
spec: .ai/specs/01-word-statistics.md
