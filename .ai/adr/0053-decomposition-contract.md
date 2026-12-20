# ADR-0053: Decisions for Task 020 — Acceptance coverage in decomposition

## Status

Accepted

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

### Decision 1: Validate a single protected plan

**What was decided:**

New full plans record criterion coverage, interfaces, structural alternatives and explicit ordering.
The same contract applies manually when the optional offline verifier is unavailable.
A separate report reads recorded overhead without interpreting missing data as zero.

**Why:**
An isolated reader can verify the plan without introducing a second write during recovery.

**Alternatives:**
A mutable registry would need its own consistency checks.

**Consequences:**
Writers preserve started records and verify answered contracts before execution. Observed counts provide no calibrated savings model.

**Related files:**
- scripts/decomposition.py
- rules/protocol-decomposition-verification.md

## Questions and Answers

No external questions and answers were recorded during this task.

## Rejected Options

A mutable derived registry introduces a second source of truth and recovery races.
Retrofitting historical plans would fabricate intent.

## Implications for Future Work

Scheduling may consume explicit dependencies independently. Preserve stable criteria and interface invariants.

## Verification

The final `python3 -I scripts/check-decomposition.py` run passed 55 tests. After moving the two initial checks into mandatory execution control, `bash scripts/validate-contracts.sh` passed 932 checks with two private-pattern skips. Both pinned workflows match the base. Instruction lint and context checks passed.

## References

- Task: .ai/tasks/todo/020-cost-aware-decomposition
- Pull request: #413 through #419
- Related documents: .ai/specs/020-cost-aware-decomposition.md, ADR-0019
