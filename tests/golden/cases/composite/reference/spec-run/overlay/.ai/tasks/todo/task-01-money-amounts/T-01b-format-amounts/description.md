# Format amounts

## Goal

Format signed integer cents and preserve canonical strings through a round trip.

## Context

- Dependencies: T-01a supplies the parser for the round-trip tests.
- Constraints: Accept integer cents and emit a signed decimal with exactly two fractional digits.
- Reason: Formatting owns display and verifies compatibility with the shared representation.

Off-limits: Keep changes within this module and its listed tests.

## Scope

- **In scope:** Format signed integer cents and preserve canonical strings through a round trip.
- **Out of scope:** Changes to the public behavior of neighboring modules.
- **Target files:** src/money/format.py, tests/test_format.py, tests/test_round_trip.py

## Steps

1. Observe the formatting and round-trip tests fail before the formatter exists.
2. Split absolute cents into whole and fractional parts, then apply the sign.
3. Run the open tests and verify the unchanged neighboring behavior.

## Acceptance Criteria

- Formatting produces a signed amount with two fractional digits.
- Parsing and formatting preserve representative canonical amounts.

## Test Plan

- **Level:** unit
- **Scenarios:**
  - Format -5, 2300, and 0 cents → '-0.05', '23.00', and '0.00'.
  - Parse and format canonical positive, zero, and negative amounts → their original strings.
- **Edge cases:** Zero, whole units, negative fractions, and canonical round trips.
