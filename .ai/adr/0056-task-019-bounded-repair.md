# ADR-0056: Decisions for Task 019 — Bounded local repair policy

## Status

Accepted

## Date

2026-12-23

## Related Task

- Task: 019-local-repair-and-escalation
- Related pull request: https://github.com/AlekseiChirkov/orchestrail/pull/437
- Related files: scripts/repair-episode.py, rules/contract-repair.md, workflows/atomic-execution-repair.md

## Summary

Keep the normal NEEDS WORK stop. Allow an explicit opt-in to a bounded repair on the same leaf with independent revalidation.

## Context

The original implementation is complete when a Validator finds a defect. Restarting implementation could reopen frozen tests. Retrying a lost worker could silently spend a second launch on the same slot.

## Decisions

### Decision 1: Bind each attempt to a review and a durable slot

**What was decided:**

Use `--repair-policy bounded-local` for sequential runs only. The independent Validator supplies a classification for every finding. Require evidence of a local defect or missing test and stop on unresolved scope. Reserve at most one local and one escalated slot. Escalation requires explicit owner policy for the current harness and the usual dispatch checks. A direct escalated start skips local repair.

Keep the protected Repair Episodes ledger in task state. Save detailed evidence in ignored write-once records. The read-only helper checks each transition. The orchestrator alone applies shared changes and reconciles uncertain dispatches. A successful attempt still needs an independent review and canonical close before dependent work can start.

**Why:**

A durable reservation survives process loss. Keeping finding details out of the ledger limits disclosure. Rechecking the exact candidate prevents an unrelated result from releasing the leaf.

**Alternatives:**

A separate fix task for every finding requires another branch and full cycle. A private journal alone would lose the budget when deleted.

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Can a paused episode start over? | No. | Retain its policy identity and ledger across disabled runs. |
| How can tracked setup change without weakening the source guard? | Review the existing invocations and refresh only their approved digests. | Preserve the invocation inventory and rejection checks. |

## Rejected Options

Reusing the original implementation step risks editing the frozen test set. Replacing an uncertain worker would exceed the launch limit.

## Implications for Future Work

No quality, token, cost or time effect of the repair policy has been measured. Comparison belongs to spec 012.

## Verification

The standalone repair suite verified classification, reservation limits, independent rechecks, interruption recovery and default stops. Review also verified both ordinary plan layouts and the explicit composite boundary.

## References

- scripts/check-repair-episode.py
- docs/USAGE.md
