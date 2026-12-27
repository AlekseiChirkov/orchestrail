# ADR-0065: Qualify scoped Codex capabilities for the current runtime

## Status

Accepted

## Date

2026-12-27

## Context

ADR-0039 binds positive declarations to one observed runtime. Several Codex
clients can coexist on one machine. Updating the declaration for one of them
would invalidate the others. A version range would assume unobserved behavior.

## Decision

Extend ADR-0039 for the three required mechanisms in the orchestration and
delivery guards. Only the explicit Codex declaration opts in. A successful
local probe can cover a runtime mismatch for positive records. All other
limitations, permissions, checkout checks and publication gates remain in force.

Use the session's CODEX_VERSION, operating system and architecture, and the Git
version on PATH. Never substitute the version of a separate Codex executable.
Missing identity, missing helper or explicit opt-out retains the declared-only
check. A dry run may inspect local evidence but cannot initiate a probe.

Allow one exception to the pre-dispatch ordering in the spec-run guard.
Before any project or log mutation, the helper may write private local probe
state and use a disposable Git repository. The orchestrator may start one
fresh worker and ask it to disclose its committed marker on a second turn.
The helper runs offline. A failed attempt stops the invocation.

## Consequences

The state root holds a separate atomic record per runtime. Probe version and
the digest of the three declarations, including limitations, invalidate stale
evidence. A delivery child can reuse matching evidence. No marker, transcript
or project reference enters the record. The owner can remove records to force
a fresh check or set ORCHESTRAIL_RUNTIME_REQUALIFICATION=off to disable it.
No automatic change to installed instructions or source declarations occurs.
