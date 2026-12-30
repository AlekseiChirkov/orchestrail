# ADR-0071: Decisions for Task 050 — Delivery report authority and location

## Status

Accepted

## Date

2026-12-29

## Related Task

- Task: 050-delivery-cost-report
- Related pull request: none
- Related files: [specification](../specs/completed/050-delivery-cost-report.md)

## Summary

Verify a signed delivery authority before any run is read, keep one log reader and publish delivery reports outside the log store.

## Context

`workflows/retro.md` snapshots and lints the whole store before it filters. A report for one closure can cover private evidence of several projects. The signed analysis authority in `scripts/usage-telemetry.py` binds a corpus manifest only.

## Decisions

### Decision 1: Guard selection with a separate signed authority

**What was decided**

A guarded command rejects incompatible filters, verifies the frozen binding and checks a signed envelope in its own message domain. Partial authority allows only an authorized isolated corpus. A failed guard is a new stop of the delivery mode of `/retro`.

**Why**

A digest proves equal bytes and grants no authority. A separate domain prevents reuse of an analysis authority for another purpose.

**Alternatives**

Extending the corpus analysis would change shared report schemas. Checks inside the jq loader would run after the store snapshot.

**Consequences**

The owner prepares one more signed envelope for each binding. Existing invocations and analysis authorities are unaffected.

**Related files**

- `scripts/retro_delivery_report.py`
- `workflows/retro.md`

### Decision 2: Publish delivery reports outside the store

**What was decided**

Delivery reports form a chain of immutable revisions in a protected directory outside the log store. Ordinary retrospective reports keep their location.

**Why**

The specification requires publication outside the store, and predecessor links need files that are never replaced.

**Alternatives**

Keeping them in the store root would mix private quality evidence with the shared log.

**Consequences**

The document placement table names this exception. Rollback disables the mode and keeps earlier reports.

**Related files**

- `scripts/atomic_filesystem.py`
- `.ai/principles/coding.md`

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Does this record permit live use? | No | Fixtures stay synthetic and offline. |

## Rejected Options

Reject trust by digest alone and a second reader of the run store.

## Implications for Future Work

Later consumers use published reports and never read the store.

## Verification

Verified on 2026-12-30 with synthetic data. An independent review found every invariant, criterion and limit met. The contract validator passed with 1010 checks, 0 failures and 2 skipped, and the 391 delivery tests passed on Python 3.13 and 3.12.

Not verified: Linux, a real root-owned key registry and live data. A correction can still omit an attempt that an earlier revision listed as missing. Close this gap before live use.

## References

- Task: 050-delivery-cost-report
- Pull request: none
- Related documents: [bounded improvement](0070-task-unknown-bounded-improvement.md)
