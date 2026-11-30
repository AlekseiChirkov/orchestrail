# Format amounts

## Goal

Format integer cents.

## Context

- Dependency: T-01a

## Scope

Change only src/money/format.py and tests/test_format.py, tests/test_round_trip.py.

## Steps

1. Write the test for the requested behavior and observe the failure.
2. Implement the behavior and verify the open tests.

## Acceptance Criteria

- Formatting produces a signed amount with two fractional digits.
