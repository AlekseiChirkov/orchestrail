# ADR-0038: Decisions for Task 030 — Autonomous delivery authority

## Status

Accepted

## Date

2026-12-03

## Related Task

- Task: [Autonomous specification delivery](https://github.com/AlekseiChirkov/orchestrail/blob/a2c4d3f247dbd344c3bb5edbc6e40e8e2163d72b/.ai/tasks/todo/task-030-autonomous-spec-delivery/state.md)
- Related files: `workflows/spec-run.md`, `workflows/finalization.md`, `rules/contract-git-flow.md`

## Summary

Allow a separate owner-authorized parent workflow to hand one task between existing development and closure stages. Bind publication to an authenticated host which retains credentials and verifies the exact requested operation.

## Context

The existing stack workflow ends with reviewed PRs. Its protected-branch and merge rules continue to govern standalone usage. An agent can write task records, so the records establish stage evidence but cannot authenticate owner authority.

## Decision

**Owner revision, 2026-12-04.** Direct invocation of `/deliver-spec` supplies the
workflow authorization for the complete task scope. Use existing session Git and
GitHub access for public or private repositories. Apply the current branch rules
and platform permissions. The controller records the exact operation, checks the
latest PR and target and verifies the resulting commit before proceeding. This
revision supersedes the separate host and exclusive writer boundary below.

### Original decision

Use a versioned local record and exclusive ownership of the physical Git common directory. Keep the stage orchestration in Markdown, verify local Git and closure evidence with scoped helpers, and use a separately authenticated host for permitted GitHub mutations. Require authoritative GitHub and Git evidence before recording ordered integration. Preserve all standalone authorization routes.

## Alternatives

A single scripted pipeline would duplicate independent review and TDD behavior. An agent-written grant would not prove the owner authorized an operation.

## Consequences

The stage record can resume after interruption or archival. The synchronous GitHub
operation guards the head SHA. Fresh reads and verification detect changes to the
base around the request and preserve any unexpected provider effect for recovery.
The workflow cannot grant tool or repository permissions outside the active account.

## Verification

Verified on 2026-12-04 using isolated Git and controlled provider evidence. The fixture exercises three stacked merges, the ordinary Finalization helper and exact closure publication. GitHub confirmed the integrated source through PR #254.
