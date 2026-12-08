# ADR-0042: Declare verified Claude Code worker, messaging, worktree and Git capabilities

## Status

Accepted

## Date

2026-12-08

## Context

The Claude harness declared `sub-agents`, `concurrent-sub-agents`,
`agent-messaging`, `worktrees` and `git` as `unknown`. Unknown records count as
unavailable, so `/spec-run` and `/deliver-spec` stopped at their capability
guards although the session exposed the Agent, SendMessage and Bash tools. The
owner asked to declare them available. ADR-0039 already requires a positive
record to be scoped to a verified runtime.

## Decision

Declare the five records `yes` for Claude Code 2.1.339, verified on 2026-12-08
by live probes recorded in
`docs/analysis/2026-12-08-claude-capability-probe.md`. Keep each limitation to
one short line, because the always-on instruction budget (6000 words) leaves
little room; the probe document carries the procedure and scope. Leave
`delivery-host` `unknown`, because no protected delivery host path was probed.
Codex records are unchanged.

## Consequences

`/spec-run` can run the orchestrated path and `/deliver-spec` passes its
capability check on the recorded runtime after `scripts/sync.sh` deploys the
records. Parallel children become eligible where `/spec-run` allows them. A
different runtime version needs the probe repeated before relying on the
records. Tool exposure, permission, GitHub access and publication checks remain
separate gates.
