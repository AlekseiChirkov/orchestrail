---
description: Preserve phase stops, resume semantics and explicit mode overrides.
load: always
---

# Workflow Global Principles

These rules govern ALL phase workflows (`/discovery`, `/execution`, `/validation`, `/finalization` and their atomic counterparts) without exception.

## Phase control

### Phase transitions

**Never auto-advance between phases.** After completing a phase (`/discovery`, `/execution`, `/validation`, `/finalization`), STOP completely and display the next command. Conventional phase transitions require a user invocation, except `/pipeline` and `/spec-run` within their authorized phases. Delivery adds the scoped parent handoffs below.

### Resume

**Continue, never restart.** Before any workflow, read state files. If progress exists — continue from stopping point. Never restart from scratch.

Before workflow mutations in a Git repository apply `contract-delivery → ## Invocation and ownership` for the shared writer lease.

### Decisions

**Wait for user decisions.** Architectural / technical / ambiguous choice → present 2–3 options with trade-offs, wait for user decision. Never decide independently in ambiguous situations.

### Workflow-declared mode overrides

**Workflow-declared mode overrides.** A workflow may declare an autonomous mode that overrides "Wait for user decisions" and, during execution, the Trust-mechanism stop rule in `contract-execution-control → ## Execution control`, for the duration of that workflow only. When it does, the workflow decides independently via `protocol-autonomous-decision → ## Autonomous Decision Protocol` and records the rationale in `state.md`. Currently declared by:

| Workflow | Autonomous when | Interactive when |
|---|---|---|
| `/pipeline` | always | never |
| `/discovery` (+ `/discovery-analyze`, `/discovery-decompose`, `/discovery-design`, `/discovery-finalize`) | default | `--step-by-step` passed |
| `/atomic-validation-propose` | `--batch` passed | default |
| `/compress-state` | `--auto` passed | default |
| `/spec-draft`, `/spec-sync`, `/bugfix` | `--auto-mode` passed | default |
| `/spec-run` (+ `/restack`) | always, except the Discovery batch gate | never — the batch gate is its only planned stop |
| `/deliver-spec` | direct owner invocation authorizes the scoped run | external prerequisite or decision outside the verified scope stops |

`/pipeline` additionally overrides these named steps, and only these — the full table with
rationale is `/pipeline → ## Pipeline Overrides`, and its `### Declared stops` subsection
lists every step it deliberately does **not** override:

| Step | Pipeline behaviour |
|---|---|
| `/validation-issues` step 4 — approve/defer prompt | approve `critical` + `important`, defer `optional` |
| `/execution-finalize` step 5 — batched `Do Now` prompt | choose option 2 (apply now, before validation) and record that the choice was automatic |
| `/execution-execute`, `/validation-execute-fixes` — "wait for user's choice" on an ambiguity | resolve via the Autonomous Decision Protocol; a *blocker* still stops |
| `/composite-validation` step 2 — approve/defer prompt on integration failures | approve `critical` + `important`, defer `optional`, and record that the split was automatic |

`/spec-run` additionally defers the `/execution-finalize` batched proposal decision without
prompting: retain pending proposals and report them at delivery; apply none.

### Batch proposals

**`--batch` — proposal behavior.** `--batch` is `/atomic-validation-propose`'s flag, passed down
unchanged by `/atomic-validation`, `/execution-execute`, `/validation-execute-fixes`, `/spec-run`, and
`/pipeline`. It means: **record every proposal, prompt for nothing, apply nothing.** No
caller may redefine it — in particular, no autonomous mode may read it as
apply-without-asking. A workflow that wants the `Do Now` items applied applies them at a step of
its own and declares that step as an override (`/pipeline` → `/execution-finalize` step 5).
`/atomic-execution-tests --batch` is output-only: suppress duplicate digest display while recording
the same evidence. It never adds or removes a review gate, skips RED or applies proposals.

Direct `/deliver-spec` invocation authorizes its scoped handoffs under `contract-delivery`. Resolve and record evidenced decisions autonomously. Preserve independent gates and out-of-scope escalation.
