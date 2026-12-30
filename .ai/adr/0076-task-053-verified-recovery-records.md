# ADR-0076: Decisions for Task 053 — Recovery records and separate read-back permission

## Status

Provisional

## Date

2026-12-30

## Related Task

- Task: 053-verified-resume-and-reuse
- Related pull request: none
- Related files: [specification](../specs/053-verified-resume-and-reuse.md)

## Summary

Keep recovery facts beside the existing records, use one decision function for reuse, rerun or stop, and separate the permission to read back from the permission to submit.

## Context

The delivery controller blocks a second request while one is pending. After confirmed nonapplication it hands out a new request without a new permission, and its attempt limit restarts with each session. The verification helper records a run only after it ends and does not record undeclared inputs. No part compares the loaded runtime with the original one.

## Decisions

### Decision 1: Store recovery facts next to their source

**What was decided**

Provider operations are kept in an optional field of the delivery record and are written together with the pending effect. Worker and check operations are immutable revisions in a private journal in the Git common directory. Checkpoints, receipts and the repair ledger keep their formats.

**Why**

One atomic write leaves no gap between the intent and the pending effect. The journal is not a check input, so it does not change receipts.

**Alternatives**

One new store needs a transaction with the delivery record. New fields in closed formats break strict readers and old receipts.

**Consequences**

A resume reads two places through one projection. Old records stay valid and get no stronger claim.

**Related files**

- `scripts/delivery_controller.py`
- `scripts/delivery_state.py`
- `scripts/scoped_verification_engine.py`

### Decision 2: Separate permission to submit and to read back

**What was decided**

A new submission needs authoritative nonapplication, a valid submit grant, an unchanged runtime and an attempt left. A submit grant allows one attempt, and a new plan on a later base stays the same request. Read-back needs only its own grant. A recovery record also blocks an ordinary submission of the same request.

**Why**

An expired permission or an upgrade must stop new effects but must not hide or lose an effect that may exist.

**Alternatives**

One common grant would stop reconciliation together with submission. A plain flag proves nothing.

**Consequences**

Grants are supplied records without a signature. Live use needs an owner-controlled host. The part is off by default.

**Related files**

- `scripts/delivery-session.py`
- `workflows/spec-run.md`
- `rules/contract-checkpoint-manual.md`

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Does this record permit live use? | No | Fixtures stay synthetic and offline. |
| Does the default attempt limit change? | No | Only operations with recovery records count attempts durably. |

## Rejected Options

Reject a new coordinator, changed receipt formats and rules in prose alone.

## Implications for Future Work

Later hosts can reuse the fake receiver, the record and the read-back permission. They must supply trusted grants.

## Verification

Not verified yet. Confirm after execution.

## References

- Task: 053-verified-resume-and-reuse
- Pull request: none
- Related documents: [bounded improvement](0070-task-unknown-bounded-improvement.md)
