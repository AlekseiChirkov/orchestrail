# ADR-0074: Decisions for Task 054 — Recoverable events for completed finalizations

## Status

Accepted

## Date

2026-12-30

## Related Task

- Task: 054-finalization-event-recovery
- Related pull request: none
- Related files: [specification](../specs/completed/054-finalization-event-recovery.md)

## Summary

Record each accepted finalization as one versioned event in a private registry outside Git, prove it only from retained evidence, and keep the optional notification apart from the delivery.

## Context

The finalization helper prints its response and stores only the journal. The delivery record keeps the accepted receipt of a managed finalization, and cleanup keeps the journal in an archive. No durable handoff to a later review exists. A review must survive lost notifications, several worktrees, relocation and crashes, and must never turn an interruption into a success.

## Decisions

### Decision 1: Trust only an exact finish response or an accepted receipt

**What was decided:**
`scripts/retro_closure.py` accepts a standalone finish only with the exact retained output of the helper, and a managed finish only with the finalization receipt in the delivery record. It compares them with the journal, state file and cleanup archive. It never runs or completes a finalization.

**Why:**
A complete marker or journal does not show that the helper accepted the result.

**Alternatives:**
Calling `accepted_finish` directly needs the live worktree that cleanup removes. Repeating the finish would manufacture evidence.

**Consequences:**
A standalone finalization whose response was not saved stays unresolved. A comparison test must keep the verdicts of both verifiers equal.

**Related files:**
- `scripts/retro_closure.py`
- `scripts/delivery_closure.py`

### Decision 2: Keep one JSON registry under one kernel lock

**What was decided:**
Each project has one private directory outside Git and the log store. One registry file is replaced atomically. Proofs and results are immutable files named by their digest and are written first. Fact sets are ordered by strict inclusion, never by arrival time.

**Why:**
A lease and its successor, or a review key and its cursor, need one commit point. The repository already has the lock and publication helpers.

**Alternatives:**
SQLite adds a second storage mechanism with side files. Separate files for each event have no common commit point.

**Consequences:**
Every change rewrites the file. A busy lock returns at once. A damaged or unknown registry refuses writes and is repaired only by the owner. A later format needs a verified migration.

**Related files:**
- `scripts/retro_events.py`

### Decision 3: Recover by explicit passes and keep hints optional

**What was decided:**
The owner lists projects, tasks and closures in a private policy and starts a pass. A separate small script can leave a pointer after a finish. It prints the finish output first, takes no lock and always exits with 0. The delivery code does not know the observer.

**Why:**
A lost hint must cost nothing, and an observer failure must not reach a delivery.

**Alternatives:**
A call from the delivery controller could delay or fail a delivery. A daemon or scheduler needs a separate approval.

**Consequences:**
Nothing happens without the policy. Observation is only as recent as the last pass.

**Related files:**
- `scripts/retro_hint.py`
- `workflows/finalization.md`
- `workflows/deliver-spec.md`

## Questions and Answers

No external questions and answers were recorded during this task.

## Rejected Options

An SQLite database, one file for each event without a common file, a call from the delivery controller, a stored response inside the finalization helper and automatic repair of a damaged registry.

## Implications for Future Work

Consumers lease one event version and store the result before acknowledgement. They must settle uncertain effects before another attempt. Digests prove equal bytes and not their author. Live use needs an owner decision about retention, interval and evidence sources.

## Verification

Verified on 2026-12-30 with synthetic data and with real finalizations and cleanups in disposable repositories. An independent review found every invariant, criterion and limit met after two fixes. The contract validator passed with 1010 checks, 0 failures and 2 skipped, and the 481 tests of the four new suites passed on Python 3.13 and 3.12. Four other suites failed only in their comparison with the file count of the architecture record, which Finalization updates.

Not verified: Linux, a power loss and live data. A finish without a saved response stays unresolved. A second mount of the same directory is not recognized. A reopening must be registered before the next finish, or the owner follows the late steps of the guide.

## References

- Task: 054-finalization-event-recovery
- Pull request: none
- Related documents: [ADR-0071](0071-task-050-delivery-report-authority.md)
