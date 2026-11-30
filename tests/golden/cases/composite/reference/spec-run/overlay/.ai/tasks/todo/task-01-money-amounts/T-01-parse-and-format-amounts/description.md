# Parse and format amounts

## Goal

The parser and formatter exchange integer cents.

## Context

type: composite

## Scope

Parse text, format integer cents, and verify their shared representation.

## Steps

1. Parse valid amount strings.
2. Format integer amounts and run the round-trip test.

## Acceptance Criteria

- A canonical amount returns unchanged after parsing and formatting.
