---
description: Preserve sequential orchestration and canonical role boundaries
load: always
---


# Orchestration Contract

Governs `/spec-run` — the orchestrated mode in which one spec is carried from Discovery to
finished pull requests by a set of agents with deliberately narrow context.

Execution remains strictly sequential outside a release-qualified run under
`contract-parallel → ## Entry gate`. Only that route may overlap isolated
leaves. Keep one root writer for all shared state and Git operations.

Canonical role boundaries: `contract-orchestration-roles → ## Roles`.
Shared writes and finalization ownership: `contract-orchestration-state`.
Ambiguity and stop routing: `protocol-orchestration-escalation → ## Escalation protocol`.
