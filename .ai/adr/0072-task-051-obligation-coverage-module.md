# ADR-0072: Decisions for Task 051 — Obligation coverage module

## Status

Accepted

## Date

2026-12-30

## Related Task

- Task: 051-role-obligation-coverage
- Related pull request: none
- Related files: [specification](../specs/completed/051-role-obligation-coverage.md)

## Summary

Decide obligation coverage in a separate pure module and offer it as one optional, read-only operation of the instruction meter.

## Context

`scripts/measure-context.py` checks instruction declarations and a migration map. It does not show which role read which source before a decision, or whether each obligation has outcome evidence. Several suites and the deployment checks copy or load this engine without its neighboring files, and its existing operations must stay unchanged. [ADR-0033](0033-task-013-instruction-loading-and-evidence.md) keeps the meter read-only and outside workflow execution.

## Decisions

### Decision 1: Keep the decisions in a separate pure module

**What was decided**

`scripts/obligation_coverage.py` receives records and a source reader and returns a result. It opens no file. The `coverage` operation of the meter supplies live sources with the existing safe reads and loads the module only when called.

**Why**

Tests need no files, the shared engine changes little, and a copied engine keeps its other operations.

**Alternatives**

Logic inside the engine would mix two responsibilities in one long file. An extended `obligations` operation would change a legacy interface.

**Consequences**

Both files must be delivered together. A missing module gives exit code 3 for this operation only.

**Related files**

- `scripts/measure-context.py`
- `scripts/obligation_coverage.py`

### Decision 2: Store nothing and start without callers

**What was decided**

The operation prints one record and writes no file. No workflow, rule or hook calls it in this increment.

**Why**

Coverage is derived from current sources and must be rebuilt after a change. A stored result could be used after its inputs changed.

**Alternatives**

A local store would need locks, recovery and retention without a present reader. An immediate workflow call would change mandatory instructions.

**Consequences**

Rollback means not calling the operation. A later caller must keep its own records.

**Related files**

- `docs/OBLIGATION-COVERAGE.md`

### Decision 3: Bind authority to the current bytes of a document

**What was decided**

Waivers, approvals, carried evidence and grants name an authority document and its digest. They count only while the document has these bytes.

**Why**

This detects changed or withdrawn authority without a key procedure for an offline helper.

**Alternatives**

A signed envelope as for delivery reports gives stronger proof and needs key management. A plain flag proves nothing.

**Consequences**

A matching digest does not prove who wrote the document. Live use needs an owner-controlled verifier.

**Related files**

- `scripts/obligation_coverage.py`

## Questions and Answers

No external questions and answers were recorded during this task.

## Rejected Options

Reject counting a receipt of another role, a token saving as proof of equivalence, and a baseline that the author of a change can shorten.

## Implications for Future Work

Later context requests and recovery use the record and keep its rules for roles, epochs and changed sources.

## Verification

Verified on 2026-12-30 with synthetic data. An independent review found every invariant, criterion and limit met. The contract validator passed with 1010 checks, 0 failures and 2 skipped, and the 423 coverage tests passed on Python 3.13 and 3.12. Four other suites failed only in their comparison with the file count of the architecture record, which Finalization updates.

Not verified: Linux and live data. Two arms are compared without their files, so a whole file and the heading around all of its text count as two contracts.

## References

- Task: 051-role-obligation-coverage
- Pull request: none
- Related documents: [instruction loading and evidence](0033-task-013-instruction-loading-and-evidence.md), [delivery report authority](0071-task-050-delivery-report-authority.md)
