# Rank words

## Goal

Return at most the requested number of words in frequency order.

## Context

- Dependencies: T-02 provides normalized word counts.
- Constraints: Use the shared count dictionary and return word-count pairs.
- Reason: Ordering is independently verifiable once the count interface exists.

Off-limits: Keep changes within this module and its listed tests.

## Scope

- **In scope:** Return at most the requested number of words in frequency order.
- **Out of scope:** Changes to the public behavior of neighboring modules.
- **Target files:** src/textstats/top.py, tests/test_top.py

## Steps

1. Observe the ranking test fail before the function is implemented.
2. Sort by decreasing count then alphabetical word, and apply the limit.
3. Run the open tests and verify the unchanged neighboring behavior.

## Acceptance Criteria

- Ranking sorts ties alphabetically and respects the limit.

## Test Plan

- **Level:** unit
- **Scenarios:**
  - Rank tied words with a limit of two → the higher count first and the alphabetical winner second.
  - Rank with a nonpositive limit → an empty list.
- **Edge cases:** Ties, zero and negative limits, and limits above the vocabulary size.
