# Parse and format amounts

## Goal

Parsing and formatting preserve canonical decimal amounts through a shared integer-cents interface.

## Context

type: composite
children: T-01a, T-01b

- Dependencies: None.
- Constraints: Keep the shared integer-cents representation in both modules.
- Reason: The parser and formatter can be verified independently and through their shared interface.

Off-limits: Do not alter the amount grammar or use a second representation for formatting.

## Scope

- **In scope:** Parse and format amounts and verify the shared representation.
- **Out of scope:** Currency symbols, rounding, and localization.
- **Target files:** src/money/parse.py, src/money/format.py, tests/test_parse.py, tests/test_format.py, tests/test_round_trip.py

## Steps

See children: T-01a parses integer cents and T-01b formats them and verifies round trips.

## Acceptance Criteria

- Canonical positive and zero amounts return unchanged after parsing and formatting.
- Canonical negative amounts smaller than one unit return unchanged with their sign and leading zero.

## Test Plan

- **Level:** integration
- **Scenarios:**
  - Parse and format '20.01' and '0.00' → the original decimal strings.
  - Parse and format '-0.05' → '-0.05' with the sign and two fractional digits.
- **Edge cases:** Zero, positive and negative values, and negative amounts below one unit.
