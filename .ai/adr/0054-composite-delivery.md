# ADR-0054: Sequential composite delivery

## Status

Proposed

## Date

2026-12-21

## Related Task

- Task: .ai/tasks/todo/024-composite-branch-model

## Summary

Expose one reviewable permanent branch per sequential composite.

## Context

Treating child branches as delivery candidates separates their review from the combined result and makes cleanup depend on temporary history.

## Decisions

### Decision 1: Share the permanent stack projection

Implement ADR-0009 Decision 4 for fresh sequential single-repository tasks. Narrow ADR-0005 Decision 1 to permanent stack units on this route. Keep existing leaf histories unchanged. Cycle fallback precedes any ref creation.

### Decision 2: Review the combined tree independently

Amend ADR-0004 Decision 1 for this route. The root integrates children and assigns a fresh reviewer. Only verified receipts permit reuse. Replay needs a current binding for its new base.

### Decision 3: Separate observation from authority

Under ADR-0001 a read-only helper makes crash recovery reproducible. Equivalent manual checks remain available. Narrow ADR-0017 only for an exact local compare-and-delete with independently verified journal, current history and protection evidence. Textual rails still require explicit approval.

## Questions and Answers

Parallel scheduling remains outside this decision.

## Rejected Options

Separate reader projections could disagree about candidate membership. Publishing temporary branches would change review scope.

## Implications for Future Work

Preserve generation-specific evidence when extending scheduling.

## Verification

Run the composite contract, disposable Git and hook fixture suites and verify the full delivery stack.

## References

See the related task for acceptance evidence.
