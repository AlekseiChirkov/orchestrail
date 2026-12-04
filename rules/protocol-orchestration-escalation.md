---
description: Route ambiguity and preserve the orchestration stop conditions
load: on-demand
---

## Escalation protocol

Every ambiguity is one of two classes. Route by class — never by how important it feels.

**Class A — missing context.** The answer exists in the project's artifacts but not in the
asking agent's window. Examples: which layer owns validation, what error shape the API
returns, which naming standard applies, whether a pattern already exists.

→ Ask the **Arbiter**. It answers with a citation. The resolution is recorded in the
subtask's `notes:` in the form `arbiter: <question> → <answer> (source: <citation>)`.
The run does not stop.

**Class B — missing intent.** The spec does not determine it, the codebase does not imply it,
and two reasonable answers produce a materially different product. Examples: should an
expired token refresh or force re-login; is a partial import an error or a warning; which of
two behaviours is the product actually meant to have.

→ **The human decides.** No agent may resolve it, the arbiter included.

**The decisive design consequence:** in a strictly sequential dependency chain, parking a
subtask does not let the others proceed — parking is stopping. Therefore class B must be
harvested *before* execution begins, not discovered during it.

### Where class B is harvested — the Discovery batch gate

During Discovery, `/discovery-analyze` collects every class-B ambiguity into
`state.md → ## Open Questions (batch)` instead of resolving it. Class A ambiguities continue
to be resolved autonomously and recorded in `### Assumptions` with their source, unchanged.

Before creating the first branch, the orchestrator presents the batch to the human as one
list — each question with 2–3 options and the arbiter's recommendation — and **waits**. The
answers are written into `### Assumptions` and become part of the task contract.

The human is asked **once**, at the point where answering is cheapest: before any branch,
any test, any line of code. This is also a review of the spec itself, which is where a
spec-driven flow wants its quality gate.

### Class B discovered during Execution

A leak means Discovery missed something. The run **stops**: record the question in
`## Open Questions (batch)` with the subtask that hit it, leave the branch and its commits
intact, report, and wait. Do not guess. A wrong requirement invalidates every phase built on
top of it, and in a stack it invalidates every branch above it too.

### Conditions that always stop the run, regardless of class

Verified delivery children send scoped class-B decisions to their parent under
`contract-delivery → ## Child handoffs`. The parent preserves accepted RED
evidence and stops on a missing or out-of-scope decision.

- A checkpoint outcome classified stop by `contract-checkpoint-stops → ## Stop classes`.

- A violated invariant or Off-limits breach (`/validation-contract` critical-failure gate).
- `atomic-tests: failed` — RED was never established (see `contract-tdd`).
- A composite-promotion tripwire firing in `/atomic-execution-implement`.
- Any `## Guard` that would overwrite existing artifacts.
- A preflight or git-rail violation (see `contract-git-flow`).
- A sub-agent reporting a blocker it could not resolve.

Autonomy in this mode licenses *unblocked* decisions, never *unrecorded* ones, and never
decisions the pipeline has deliberately reserved for a human.
