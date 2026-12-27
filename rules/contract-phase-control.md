---
description: Preserve phase stops, resume semantics and explicit mode overrides.
load: always
---

# Workflow Global Principles

## Phase control

### Phase transitions

**Never auto-advance between phases.** After completing a phase (`/discovery`, `/execution`, `/validation`, `/finalization`), STOP completely and display the next command. Standalone phase transitions require a user invocation. `/spec-run` advances within its authorized development phases. Delivery adds the scoped parent handoffs below.

### Resume

**Continue, never restart.** Read state before every workflow and use its saved checkpoint.

### Writer lease

Before Git-project mutations resolve workspace ownership. Include `--spec` for task writers.
Start verified `scripts/delivery-session.py --standalone --root <repository>` with persistent stdin.
Hold through the last write. Close stdin on release or partial failure. Scoped children share their live parent's lease.

### Decisions

**Wait for user decisions.** Present 2–3 options with trade-offs for ambiguous choices.

### Workflow-declared mode overrides

**Workflow-declared mode overrides.** A workflow may declare an autonomous mode that overrides "Wait for user decisions" and, during execution, the Trust-mechanism stop rule in `contract-execution-control → ## Execution control`, for the duration of that workflow only. When it does, the workflow decides independently via `protocol-autonomous-decision → ## Autonomous Decision Protocol` and records the rationale in `state.md`. Currently declared by:

| Workflow | Autonomous when | Interactive when |
|---|---|---|
| `/discovery` (+ `/discovery-analyze`, `/discovery-decompose`, `/discovery-design`, `/discovery-finalize`) | default | `--step-by-step` passed |
| `/atomic-validation-propose` | `--batch` passed | default |
| `/compress-state` | `--auto` passed | default |
| `/spec-draft`, `/spec-sync`, `/bugfix` | `--auto-mode` passed | default |
| `/spec-run` (+ `/restack`) | always, except the Discovery batch gate | never — the batch gate is its only planned stop |
| `/deliver-spec` | direct owner invocation authorizes the scoped run | external prerequisite or decision outside the verified scope stops |

`/spec-run` defers the `/execution-finalize` batched proposal decision without
prompting: retain pending proposals and report them at delivery; apply none.

`/spec-run --repair-policy bounded-local` defers the step 4.3 NEEDS WORK stop for the bounded repair loop of `contract-repair`; the stop applies when the loop ends without acceptance.

### Batch proposals

**`--batch` — proposal behavior.** `--batch` is `/atomic-validation-propose`'s flag, passed down
unchanged by `/atomic-validation`, `/execution-execute`, `/validation-execute-fixes`, and
`/spec-run`. It means: **record every proposal, prompt for nothing, apply nothing.** No
caller may redefine it — in particular, no autonomous mode may read it as
apply-without-asking.
`/atomic-execution-tests --batch` is output-only: suppress duplicate digest display while recording
the same evidence. It never adds or removes a review gate, skips RED or applies proposals.

Direct `/deliver-spec` invocation authorizes its scoped handoffs under `contract-delivery`. Resolve and record evidenced decisions autonomously. Preserve independent gates and out-of-scope escalation.

For full task scheduling apply `contract-parallel → ## Release and resume` without changing phase boundaries.
