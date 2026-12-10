# Project-defined parent task directories

## Status

Accepted in this change, 2026-12-10.

## Decision

The project that owns the task can describe its basename convention in its
knowledge-base README. Discovery and standalone bug fixes default to
`NNN-<slug>` when creating new work. A directory is a storage location.
The source pointer and phase fields identify the task for subsequent workflows.
Archival retains the actual basename and the journal's original paths.

## Consequences

A convention change affects future directories. Existing projects can keep
legacy prefixes or use issue keys. Two tasks claiming the same single-phase
specification are ambiguous. Historical relocation receipts and explicitly
evidenced exceptions remain bound to their recorded paths.
