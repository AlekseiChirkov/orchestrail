# Tokenize words

## Goal

Tokenize casefolded words and numbers across punctuation and underscores.

## Context

- Dependencies: None.
- Constraints: Keep the tokenization interface and return a list of strings.
- Reason: Counting and ranking share the tokenizer's word boundaries.

Off-limits: Keep changes within this module and its listed tests.

## Scope

- **In scope:** Tokenize casefolded words and numbers across punctuation and underscores.
- **Out of scope:** Changes to the public behavior of neighboring modules.
- **Target files:** src/textstats/tokenize.py, tests/test_tokenize.py

## Steps

1. Observe the new tokenization test fail before the function is implemented.
2. Casefold the input and return each word or number run.
3. Run the open tests and verify the unchanged neighboring behavior.

## Acceptance Criteria

- Tokenization handles Unicode casefolding and punctuation.

## Test Plan

- **Level:** unit
- **Scenarios:**
  - Tokenize 'Straße, STRASSE_42!' → ['strasse', 'strasse', '42'].
- **Edge cases:** Unicode casefold expansion and underscore separators.
