# Sample pull requests for word statistics

## Summary

Normalize words once so counts and rankings agree on punctuation and case.
Review the changes in order. The test results below describe the reference history.

## Goal

1. Tokenize casefolded words and numbers across punctuation and underscores.
2. Count occurrences of each token in a dictionary.
3. Return at most the requested number of words in frequency order.

## Acceptance Criteria

- Tokenization handles Unicode casefolding and punctuation.
- Counting combines occurrences of each token.
- Ranking sorts ties alphabetically and respects the limit.

## Validation

### Tokenize words

Stack position 1 of 3 — based on main.
Unit test `test_tokenize_casefolds_unicode_and_splits_punctuation` checks that
`Straße, STRASSE_42!` yields two matching words and a number.
RED `f4e2a563cd57c6f15c284d27d5be9554c40d22fc`, green `3a49b9b7885b4d44fe85e7e28f7c37a7ee53d825`.

### Count words

Stack position 2 of 3 — based on feat/tokenize-words.
Cannot merge into main before feat/tokenize-words.
Unit test `test_word_counts_combines_case_variants` checks repeated words across cases.
RED `65422c3235c88e495296bdafff266da972656e0c`, green `2b45ef057631a565185e2d6d9c078c0d3d6ea2a6`.

### Rank words

Stack position 3 of 3 — based on feat/count-words.
Cannot merge into main before feat/tokenize-words and feat/count-words.
Unit test `test_top_words_orders_ties_and_handles_limits` checks alphabetical ties,
nonpositive limits and a limit larger than the vocabulary.
RED `99c166b89fcec55b0a5fd0647f06c42a34e6a31b`, green `920743cf00735e681be0807ba7b75e399a7ac4bc`.
