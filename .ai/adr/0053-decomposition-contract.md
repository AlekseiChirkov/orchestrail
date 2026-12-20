# ADR-0053: Decisions for Task 020 — Acceptance coverage in decomposition

## Status

Provisional

## Date

2026-12-20

## Related Task

- Task: .ai/tasks/todo/020-cost-aware-decomposition
- Related files: scripts/decomposition.py, scripts/decomposition_engine.py

## Summary

Keep responsibility for combined acceptance explicit and verify it before initial execution.

## Context

Per-leaf criteria alone cannot establish coverage across leaves. Legacy plans lack this evidence.

## Decisions

### 1. Validate one protected plan through a read-only interface

New full plans record criterion coverage, interfaces, structural alternatives and explicit ordering.
The same contract applies manually when the optional offline verifier is unavailable.
A separate report reads recorded overhead without interpreting missing data as zero.

## Questions and Answers

Can observations decide boundaries? No. Available evidence has no calibrated savings model.

## Rejected Options

A mutable derived registry introduces a second source of truth and recovery races.
Retrofitting historical plans would fabricate intent.

## Implications for Future Work

Scheduling may consume explicit dependencies independently. Preserve stable criteria and interface invariants.

## Verification

Pending task validation.

## References

- Task: .ai/tasks/todo/020-cost-aware-decomposition
- Related documents: .ai/specs/020-cost-aware-decomposition.md, ADR-0019
