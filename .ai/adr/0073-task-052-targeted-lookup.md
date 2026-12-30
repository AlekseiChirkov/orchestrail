# ADR-0073: Decisions for Task 052 — Targeted lookup

## Status

Accepted

## Date

2026-12-30

## Related Task

- Task: 052-targeted-context-requests
- Related pull request: none
- Related files: [specification](../specs/completed/052-targeted-context-requests.md)

## Summary

Serve exact additional sections through a stateless, authorized query, and decide receipts, first assessments and repeated reads in separate pure modules.

## Context

Roles sometimes need one more section or output range after their mandatory reading. The present evidence operations prove the bytes of a known section, but they report missing and forbidden paths differently and have no pages. [ADR-0034](0034-task-014-reusable-context-packets.md) keeps full packet consumption, and [ADR-0072](0072-task-051-obligation-coverage-module.md) defines receipts, transfers and document-bound authority.

## Decisions

### Decision 1: Keep three decisions in separate pure modules

**What was decided**

`scripts/context_query.py`, `scripts/context_boundary.py` and `scripts/context_reads.py` open no file. The instruction meter and the packet helper supply live files and load a module only for its own command.

**Why**

Existing operations stay unchanged, tests need no files, and the parts can be built and reviewed separately.

**Alternatives**

Logic inside both engines would mix responsibilities and collide with later changes of the same files.

**Consequences**

Engine and modules are delivered together. A missing module gives exit code 3 for the new command only.

**Related files**

- `scripts/measure-context.py`
- `scripts/context-pack.py`

### Decision 2: Verify access before any fact about a source

**What was decided**

A grant document with exact paths is read again at every check. Access is verified before a source is read and again before output. Every refusal of access returns the same record with the status alone.

**Why**

Different messages for forbidden, missing and escaping paths would reveal what exists.

**Alternatives**

Detailed errors help operators and leak names. Paths listed in the request would let a caller grant access to itself. A signed grant needs key management.

**Consequences**

An operator cannot see why a request was denied and must inspect the grant. A matching digest does not prove who wrote the grant, so live use needs an owner-controlled place for it.

**Related files**

- `scripts/context_query.py`

### Decision 3: Continue without stored state

**What was decided**

The cursor carries digests of the scope, the request and the whole file, the epoch, the section range and the next offset. Its checksum finds damage and is not a signature. Every page is checked against live sources, and any change of the file ends the continuation with a fallback.

**Why**

A digest of the whole file also detects a changed prohibition next to the section. Without a store there is nothing to lock, expire or recover.

**Alternatives**

A stored session or an index needs recovery and could serve bytes after access was withdrawn. A digest of the section alone misses neighboring changes.

**Consequences**

Each page reads its file again, and an unrelated edit in the file forces a new start.

**Related files**

- `scripts/context_query.py`

### Decision 4: Diagnose repeated reads and suppress none

**What was decided**

Repeated optional reads become candidates in replay data. Required and ambiguous reads never count as avoidable.

**Why**

A saving must be shown against direct rereading before a cache is considered.

**Alternatives**

Immediate suppression could hide a required read.

**Consequences**

This change saves nothing by itself. Later reviews receive excess bytes and elapsed time only.

**Related files**

- `scripts/context_reads.py`

## Questions and Answers

No external questions and answers were recorded during this task.

## Rejected Options

Reject an index before a comparison with direct reading, a count of withheld items in the reviewer view, and a second reader for captured output.

## Implications for Future Work

Recall of earlier practices may use one admitted optional lookup. Reviews and role cost evaluation use the read diagnosis as evidence, not as a proven saving.

## Verification

Verified on 2026-12-30 with synthetic data. An independent review found every invariant, criterion and limit met. The contract validator passed with 1010 checks, 0 failures and 2 skipped, and the 286 tests of the three new suites passed on Python 3.13 and 3.12. Four other suites failed only in their comparison with the file count of the architecture record, which Finalization updates.

Not verified: Linux and live data. The grant, the requested limits and the reason for a read are statements of the caller. No saving was measured.

## References

- Task: 052-targeted-context-requests
- Pull request: none
- Related documents: [reusable packets](0034-task-014-reusable-context-packets.md), [obligation coverage](0072-task-051-obligation-coverage-module.md)
