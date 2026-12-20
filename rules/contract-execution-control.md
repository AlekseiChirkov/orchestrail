---
description: Preserve execution gates and state updates in every mode.
load: on-demand
---

## Execution control

### Trust mechanism

**Trust mechanism in execution.**
- Trivial task (clear plan, no dependencies, no ambiguity) → execute autonomously without stopping.
- Non-trivial task (ambiguity, architectural choice, Off-limits risk, blocker) → stop immediately, describe the problem, propose 2–3 options with trade-offs, wait for user decision.
- AI evaluates triviality based on the plan from atomic-discovery. Any doubt → treat as non-trivial.
- Number of stops is unlimited: an extra stop is always better than a silent wrong decision.

### Strict artifacts

**Strict adherence to artifacts.** Execution at any level follows the plan and architecture from the corresponding Discovery exactly. No deviations.

### Initial execution of a full plan

Apply the following instructions after full Discovery (absent flow means full)
when the plan contains any of `## Coverage`, `## Interfaces`,
`### Boundary Alternatives` or `economics:`. Preserve existing routing for
quick flow and completed legacy plans without these artifacts. Load the
protocol with its mandatory dependencies per `contract-loads → ## Runtime resolution`
only on the applicable route. Require strict verification only before first
execution, with no saved branch checkpoint or atomic test or execution progress.

`/spec-run` Step 0 — Before resolving pending questions or routing a resume, load
and apply `protocol-decomposition-verification → ## Verify a decomposition → ### Started-record preservation`
before any reconciliation write. Follow
`protocol-decomposition-verification → ## Verify a decomposition → ### Pre-branch gate`
to replay saved decisions and finish Step 1 reconciliation even for an empty batch.
Require a strict pass before any branch or execution worker on initial execution.

`/spec-run` Step 1 — At the batch gate load and apply
`protocol-decomposition-verification → ## Verify a decomposition → ### Started-record preservation`
before any reconciliation write. Follow
`protocol-decomposition-verification → ## Verify a decomposition → ### Pre-branch gate`
for both human and delivery answers. Save exact interface shapes with answers
before clearing questions. Count only unresolved questions. Even for an empty batch,
finish reconciliation and require a strict pass before any branch or execution worker.

`/execution-execute` — On initial execution, including standalone invocation, load and apply
`protocol-decomposition-verification → ## Verify a decomposition → ### Pre-branch gate`.
Do not answer questions or reconcile batch data here. Require a strict pass
before any branch or execution worker.

### Orchestrated mode

**Orchestrated mode.** `/spec-run` carries one spec from Discovery to review-ready pull
requests using context-bounded sub-agents, one stacked branch per subtask. It is strictly
sequential — no workflow may introduce concurrent subtask execution, because the single
`## Subtask Progress` section has no locking. Roles, context boundaries, and the class A/B
escalation protocol are defined in **`contract-orchestration`**; branching, commits, and git safety
rails in **`contract-git-flow`**. Orchestrated mode does not suspend the escalation conditions, the
Guard confirmations, or the test-first rule below.

### Test-first execution

**Test-first execution.** Implementation is never the first step of an atomic cycle. Every
leaf subtask passes through `/atomic-execution-tests` (RED) before `/atomic-execution-implement` (GREEN) — the failing
tests are written from `## Acceptance Criteria` and become a frozen contract the
implementation must satisfy rather than edit. The step is additive: it precedes the existing
cycle and replaces nothing. Work that is genuinely not testable passes an explicit,
recorded gate rather than skipping silently. Full contract → the **`contract-tdd`** rule; test style →
`testing-standards`. Autonomous modes retain this gate.

**File updates after each phase.** After completing any phase, update relevant state/plan files and run `/compress-state --auto`. Only update files relevant to the completed phase. Current phase status must always be present in `state.md`. Finalization preserves its bound task snapshots and protected history; its helper owns the additive phase marker and mechanical relocation instead of running `/compress-state` on those artifacts.

**Direct child-workflow invocation for partial reruns.** To re-run a specific step, call its child workflow directly (for example `/discovery-analyze`, `/atomic-execution-implement`). There is no `--step=N` flag. Each child workflow has a `## Guard` section that detects already-completed work and asks for explicit confirmation before overwriting.
