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
`testing-standards`. No autonomous mode — including `/pipeline` — suspends it.

**File updates after each phase.** After completing any phase, update relevant state/plan files and run `/compress-state --auto`. Only update files relevant to the completed phase. Current phase status must always be present in `state.md`. Finalization preserves its bound task snapshots and protected history; its helper owns the additive phase marker and mechanical relocation instead of running `/compress-state` on those artifacts.

**Direct child-workflow invocation for partial reruns.** To re-run a specific step, call its child workflow directly (for example `/discovery-analyze`, `/atomic-execution-implement`). There is no `--step=N` flag. Each child workflow has a `## Guard` section that detects already-completed work and asks for explicit confirmation before overwriting.
