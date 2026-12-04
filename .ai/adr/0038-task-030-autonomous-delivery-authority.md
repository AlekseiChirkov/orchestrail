# ADR-0038: Decisions for Task 030 — Autonomous delivery authority

## Status

Provisional

## Date

2026-12-03

## Related Task

- Task: [Autonomous specification delivery](../tasks/todo/task-030-autonomous-spec-delivery/state.md)
- Related files: `workflows/spec-run.md`, `workflows/finalization.md`, `rules/contract-git-flow.md`

## Summary

Allow a separate owner-authorized parent workflow to hand one task between existing development and closure stages. Bind publication to an authenticated host which retains credentials and verifies the exact requested operation.

## Context

The existing stack workflow ends with reviewed PRs. Its protected-branch and merge rules continue to govern standalone usage. An agent can write task records, so the records establish stage evidence but cannot authenticate owner authority.

## Decision

Use a versioned local record and exclusive ownership of the physical Git common directory. Keep the stage orchestration in Markdown, verify local Git and closure evidence with scoped helpers, and use a separately authenticated host for permitted GitHub mutations. Require authoritative GitHub and Git evidence before recording ordered integration. Preserve all standalone authorization routes.

## Alternatives

A single scripted pipeline would duplicate independent review and TDD behavior. An agent-written grant would not prove the owner authorized an operation.

## Consequences

Unsupported installations must stop before mutating the spec. Provider configuration must offer an independently verified exclusive writer boundary. The stage record can resume after interruption or archival.

## Verification

Not yet verified — decision recorded before implementation completed.
