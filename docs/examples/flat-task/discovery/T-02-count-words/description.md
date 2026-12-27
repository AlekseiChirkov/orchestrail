# Count words

## Goal

Count occurrences of each token in a dictionary.

## Context

- Dependencies: T-01 provides the canonical tokenizer.
- Constraints: Reuse the tokenizer and return a plain dictionary of word counts.
- Reason: Ranking consumes the count representation without tokenizing again.

Off-limits: Keep changes within this module and its listed tests.

## Scope

- **In scope:** Count occurrences of each token in a dictionary.
- **Out of scope:** Changes to the public behavior of neighboring modules.
- **Target files:** src/textstats/counts.py, tests/test_counts.py

## Steps

1. Observe the new counting test fail before the function is implemented.
2. Count the normalized tokens and return the dictionary.
3. Run the open tests and verify the unchanged neighboring behavior.

## Acceptance Criteria

- Counting combines occurrences of each token.

## Test Plan

- **Level:** unit
- **Scenarios:**
  - Count 'Red, blue RED' → red occurs twice and blue once.
- **Edge cases:** Case variants and repeated words.
