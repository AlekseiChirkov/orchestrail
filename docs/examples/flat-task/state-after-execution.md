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
  commits: f4e2a563cd57c6f15c284d27d5be9554c40d22fc test: Cover tokenization, 3a49b9b7885b4d44fe85e7e28f7c37a7ee53d825 feat: Tokenize casefolded words
  pr: none

T-02 | Count words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/counts.py, tests/test_counts.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Count word occurrences → test_word_counts_combines_case_variants
  branch: feat/count-words
  base_branch: feat/tokenize-words
  base_commit: 3a49b9b7885b4d44fe85e7e28f7c37a7ee53d825
  commits: 65422c3235c88e495296bdafff266da972656e0c test: Cover word counts, 2b45ef057631a565185e2d6d9c078c0d3d6ea2a6 feat: Count word occurrences
  pr: none

T-03 | Rank words | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the complete open test set.
  target_files: src/textstats/top.py, tests/test_top.py
  blocker: none
  notes: The behavior test failed on its seed and passed after implementation.
         tdd: red digest — Rank words by frequency → test_top_words_orders_ties_and_handles_limits
  branch: feat/rank-words
  base_branch: feat/count-words
  base_commit: 2b45ef057631a565185e2d6d9c078c0d3d6ea2a6
  commits: 99c166b89fcec55b0a5fd0647f06c42a34e6a31b test: Cover word ranking, 920743cf00735e681be0807ba7b75e399a7ac4bc feat: Rank words by frequency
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
