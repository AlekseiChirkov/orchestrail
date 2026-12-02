---
description: Bootstrap context for standalone /atomic-validation or /atomic-validation-check (without parent /validation)
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/protocol-atomic-validation-conduct.md
---

# Phase: Atomic Validation — Context Rules

## Context Bootstrap

This phase runs inside a parent context or standalone. Reuse sources already loaded
in this session for the same resolved project only while their content remains available
and current. Reload changed sources and missing phase-specific context. Standalone and
fresh sub-agent invocations perform the full bootstrap unless `contract-context → ## Packet consumption` applies; another agent's receipt alone
does not provide context.

**Step 0 — Resolve paths first:**
Read `T-XX/description.md → ## Context → working_dir:` before loading any context.
- If `working_dir:` present: `WORK_DIR = <resolved absolute path>`, `AI_DIR = WORK_DIR/.ai`
- If absent: `WORK_DIR = <absolute invocation directory>`, `AI_DIR = WORK_DIR/.ai`
- Umbrella: if `<WORK_DIR>/../.ai/` exists → load umbrella FIRST, then `AI_DIR` (local overrides)
- Runbook: resolved as in `bootstrap-atomic-execution → ## Context Bootstrap` (umbrella fallback included)

Report before continuing: "WORK_DIR=<path>, AI_DIR=<path>"

**Then load in order** (skip missing files, report what was loaded):

| # | File | What to extract |
|---|------|-----------------|
| 1 | `AI_DIR/memory/architecture.md` | System invariants, integration contracts |
| 2 | `AI_DIR/memory/state.md` | What was executed, last known state |
| 3 | `AI_DIR/principles/architecture.md` | Patterns the implementation must conform to |
| 4 | `AI_DIR/principles/coding.md` | Code standards — deviations = findings |
| 5 | `AI_DIR/principles/domain.md` | Domain correctness rules |
| 6 | `AI_DIR/adr/index.md` | Past decisions — violations = critical findings |
| 7 | `AI_DIR/context/runbook.md` | Commands to run for verification |

Report: "Atomic validation context loaded from AI_DIR=<path>: [files read]"

After loading: state the validation criteria derived from principles and ADRs before reading any implementation files.

## Phase Behaviors

Load the `protocol-atomic-validation-conduct` rule before acting.
