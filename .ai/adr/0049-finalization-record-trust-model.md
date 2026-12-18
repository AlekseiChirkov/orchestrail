# ADR-0049: Finalization record and its trust model

## Status

Accepted

## Date

2026-12-17

## Related Task

- Related files: `scripts/finalization_record.py`, `scripts/finalization_evidence.py`, `scripts/phase-finalize.py`, `scripts/delivery_closure.py`, `rules/contract-git-finalization.md`, `.ai/memory/architecture.md`

## Summary

Completed tasks are verified from a tracked, immutable finalization record instead of a machine-local journal. The record is self-asserted, which is a deliberately weaker trust anchor than an owner-attested journal; rows must still equal the tracked task notes.

## Context

Verification of a completed task read the persisted binding rows from the finalization journal, a machine-local file. A fresh clone has no journal, so the same completed task validated in one checkout and failed in another, and a recorded composite binding could not be reproduced where the tree had since changed.

## Decision

Persist the journal's composite and retroactive binding rows in `.ai/finalization-records/<task-name>.json`, written by `finish` before the completion marker, immutable, tracked and carried to the integration branch by delivery closure. The validator takes persisted rows from the record first and from a local journal only when no record exists; an active task ignores any record. A record for an earlier task is created by an owner-authorized export from a named journal, accepted only when its rows equal the task notes. The definition lives once in the Git finalization rule.

## Alternatives

- Narrow the completed-task conformance test so it skips tasks lacking a journal: rejected because it silently weakens the check that protects exactly these tasks.
- Journal-only evidence: rejected because it keeps verdicts machine-dependent and unreproducible in a clone.
- Store the record inside the task directory: rejected because the archived task directory is integrity-checked and must not change.

## Consequences

- A completed task validates identically in any checkout that holds its record.
- The trust anchor is weaker: a tracked record is self-asserted, unlike an owner-attested machine-local journal. This is accepted deliberately. Mitigations: every row must equal the tracked notes, a decision id is single use across tasks, and export needs the owner's explicit authorization and a genuine journal of the same task.
- A record is one more tracked file per finalized task; `finish` fails when it cannot be written.
- Tasks finalized before this decision need a one-time owner-authorized export.
- The Git finalization rule was at its size limit, so the section on integration evidence bound to the recorded revision moved unchanged into its own rule, `contract-git-finalization-evidence`, loaded wherever the Git finalization rule is loaded; the record definition stays in `contract-git-finalization`.

## Verification

Covered by the standalone finalization record, finalization helper and delivery closure suites, and by the documentation checks in the record suite.

## References

- Related documents: `.ai/specs/completed/039-reproducible-completed-task-verification.md`
