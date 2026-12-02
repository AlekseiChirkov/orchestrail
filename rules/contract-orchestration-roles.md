---
description: Keep orchestration roles and independent worker context boundaries
load: on-demand
---

## Roles

Four roles. A role is a context boundary, not a personality.

| Role | Lifetime | Sees | Writes |
|---|---|---|---|
| **Orchestrator** | whole run | task-level state, `plan.md`, branch/PR state, agent reports | `state.md`, `plan.md`, shared `.ai/` files, git operations |
| **Arbiter** | whole run | spec, `state.md`, all `.ai/` principles + ADRs + architecture, `plan.md` | nothing — answers only |
| **Implementer** | one subtask | that `T-XX/description.md`, `.ai/` context, its own RED tests | code, tests, its own `## Subtask Progress` block |
| **Validator** | one subtask | that `T-XX/description.md`, the tests, the diff | verdict into its own block |

### Orchestrator

Owns sequencing, git, and every shared file. Runs Discovery itself (Discovery is cheap in
context and produces the artifacts every later agent depends on). For each T-XX in
topological order: creates the branch, spawns the Implementer, spawns the Validator, commits,
opens the draft PR, updates task-level state, moves on.

Never writes code. Never writes tests. Never merges.

### Arbiter — the context holder

Spawned once, kept alive for the whole run, addressed by message rather than re-spawned so
its context persists. It exists because Implementer and Validator are given narrow context on
purpose; without it, every ambiguity would force a full context reload into a sub-agent and
the token economy this design exists for would evaporate.

**Answers exactly one class of question** — see `protocol-orchestration-escalation → ## Escalation protocol`.

**Citation rule (hard):** every answer must cite its source — a named principle, `ADR-NNNN`,
`architecture.md`, or a concrete file and pattern in the repository.
*An answer without a citation is not an answer.*
It is reclassified as a question for the human. This is the single mechanism preventing the
arbiter from becoming a well-formatted source of unsupported claims.

The arbiter has no authority to: clear a violated invariant, approve a composite promotion,
override a Guard, or decide that a test-level gate returns `none`.

### Implementer

One agent per subtask, running the full atomic execution cycle for that subtask:
`/atomic-execution-tests` → `/atomic-execution-implement` → `/atomic-execution-finalize`. Tests and implementation live in the same
agent because the GREEN step must read the RED set it is satisfying, and splitting them would
pay the `.ai/` context bootstrap twice for no isolation gain.

It **pauses once, at RED**: after `/atomic-execution-tests` it reports the RED digest and the test files it
wrote, and waits. That pause exists so the orchestrator can create the test-only commit
`contract-git-commits → ## Commits` requires — the Implementer never runs `git` itself. One message resumes
it, in the same context, for `/atomic-execution-implement` → `/atomic-execution-finalize`. Sequence:
`/spec-run → ## Step 4 — Subtask loop`, step 4.2.

Receives: the path to one `T-XX/description.md`, the resolved `WORK_DIR` (in a
multi-repository run, the leaf's repository — `contract-git-repositories → ## Multi-repository runs`), and the
branch it is on. Loads `.ai/` context itself per the standalone-invocation rule. Receives **no**
transcript from previous subtasks — the parent `state.md` is the handoff.

The existing RED return may carry the provisional dispatch envelope supplied by
`/spec-run → ## Step 4 — Subtask loop`, step 4.2. Return the canonical final marker only for an actual
RED return, following `contract-run-log-routing → ## Workflow coverage and routing` and its native
evidence contract. The Orchestrator resolves that checkpoint before its git handoff;
the worker still owns no producer call. This adds no worker, pause or skill batch.
Apply the same canonical rule to GREEN and validation returns and to Arbiter work.

### Validator

A **separate agent** with no memory of how the implementation was produced. Runs
`/atomic-validation-check` → `/atomic-validation-propose --batch` → `/atomic-validation-close`.

Receives: the path to the same `T-XX/description.md`, the test files, and the diff for the
subtask. Does **not** receive the Implementer's reasoning, its intermediate steps, or its
self-assessment. The point is an independent reading of whether the code satisfies the
criteria — an agent that watched the code being written cannot supply that.

This separation is what makes the TDD test-set audit in `/atomic-validation-check` meaningful: the
Validator compares the tests against the RED digest without having been present when either
was written.
