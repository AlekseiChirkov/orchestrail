# ADR-0030: Preserve completed phase evidence through specification archival

## Status

Accepted

## Date

2026-11-30

## Context

An earlier phase can close while later work still shares its specification.
The earlier journal binds the original task, requirements, authorization,
snapshots and recovery material. A final-phase completion header changes the
specification checksum. Archival can also relocate relative Markdown links and
the precise locator in the current public identity ledger.

## Decisions

### Historical inspection uses the original journal

Expose an explicit read-only inspection for the exact archived earlier task.
Check its original authority, immutable snapshots and recovery material. A
tracked active successor must add only the canonical completion metadata to
the original requirements. For an archived successor, require its unique
completed journal and verify the exact mechanical link relocations. Ordinary
mutation checks keep their original requirements.

### Whole-spec archival verifies the successor and moves its current locator

Treat the known historical phase handoff as fulfilled only with the distinct
matching completed phases and the original exact handoff evidence. Preserve
open deferments. When the canonical identity ledger records the spec, archive
only the matching locator through the existing journaled current-link plan.
Keep the line number, token count and other ledger entries exact.

## Alternatives

Rebinding an earlier journal to newer bytes would replace durable authority.
Leaving a finished specification at its active path would leave the closure
contract and ledger unresolved.

## Verification

Six initial regressions cover active and archived successor inspection,
ambiguous and tampered evidence, earlier handoff, and exact ledger relocation.
Additional focused checks cover recognized ledger discovery and the stable
handoff slug. Standalone verification uses disposable repositories. The earlier
real journal replay was read-only and its exact bytes and Git refs were checked.

## References

- [Finalization mechanics](../../scripts/README.md)
- [Post-merge task finalization](0025-task-24-post-merge-finalization.md)
