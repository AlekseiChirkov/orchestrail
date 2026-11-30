# Parse amounts

## Goal

Convert a valid signed amount to integer cents and reject invalid input.

## Context

- Dependencies: None.
- Constraints: Return integer cents for the formatter and raise ValueError for invalid text.
- Reason: Parsing owns the text grammar and normalized input to the shared interface.

Off-limits: Keep changes within this module and its listed tests.

## Scope

- **In scope:** Convert a valid signed amount to integer cents and reject invalid input.
- **Out of scope:** Changes to the public behavior of neighboring modules.
- **Target files:** src/money/parse.py, tests/test_parse.py

## Steps

1. Observe the integer-cents test fail before the parser is implemented.
2. Match the amount grammar and convert the whole and fractional parts to signed cents.
3. Run the open tests and verify the unchanged neighboring behavior.

## Acceptance Criteria

- Valid strings produce integer cents and invalid strings raise ValueError.

## Test Plan

- **Level:** unit
- **Scenarios:**
  - Parse '-0.05' and '23.4' → -5 and 2340 integer cents.
  - Parse a malformed amount → ValueError.
- **Edge cases:** Negative amounts below one unit, one fractional digit, zero, and malformed strings.
