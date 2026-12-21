# ADR-0054: Decisions for Task 024 — Sequential composite delivery

## Status

Accepted

## Date

2026-12-21

## Related Task

- Task: .ai/tasks/todo/024-composite-branch-model

- Related pull request: https://github.com/AlekseiChirkov/orchestrail/pull/421
- Related files: scripts/composite_stack.py, scripts/composite_run.py, scripts/finalization_evidence.py

## Summary

Expose one reviewable permanent branch per sequential composite.

## Context

Treating child branches as delivery candidates separates their review from the combined result and makes cleanup depend on temporary history.

## Decisions

### Decision 1: Share the permanent stack projection

**What was decided:**
Implement ADR-0009 Decision 4 for fresh sequential single-repository tasks. Narrow ADR-0005 Decision 1 to permanent stack units on this route. Keep existing leaf histories unchanged. Cycle fallback precedes any ref creation.

**Why:**
A single review must remain valid after deleting local child branches.

**Alternatives:**
Independent reader projections risk disagreements on order.

**Consequences:**
A cyclic projection can only fall back before selection.

**Related files:**
- scripts/composite_stack.py

### Decision 2: Review the combined tree independently

**What was decided:**
Amend ADR-0004 Decision 1 for this route. The root integrates children and assigns a fresh reviewer. Only verified receipts permit reuse. Replay needs a current binding for its new base.

**Why:**
A child verdict cannot establish that all interfaces work together.

**Alternatives:**
Reusing the child verdict misses interactions and stale subjects.

**Consequences:**
Unsupported composite assignments use verified private evidence.

**Related files:**
- scripts/composite_review.py

### Decision 3: Separate observation from authority

**What was decided:**
Under ADR-0001 a read-only helper makes crash recovery reproducible. Equivalent manual checks remain available. Narrow ADR-0017 only for an exact local compare-and-delete with independently verified journal, current history and protection evidence. Textual rails still require explicit approval.

**Why:**
Observation and deletion have different authority and failure modes.

**Alternatives:**
A mutating recovery utility would require additional trust and introduce competing writers.

**Consequences:**
The command is never retried after refusal. A retained child is not a cleanup candidate.

**Related files:**
- hooks/git_rails.py

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Who selects the route? | Owner delegated the sequential feature decisions. | Preserve compatibility and exclude parallel scheduling. |

## Rejected Options

Separate reader projections could disagree about candidate membership. Publishing temporary branches would change review scope.

## Implications for Future Work

Preserve generation-specific evidence when extending scheduling.

## Verification

The composite contract and disposable Git suites passed. Independent reviews verified hook refusals and recovery after pruning. The final verification record contains combined checks and limitations.

## References

- Task: 024-composite-branch-model
- Pull request: https://github.com/AlekseiChirkov/orchestrail/pull/426
- Related documents: ADR-0009, ADR-0017
