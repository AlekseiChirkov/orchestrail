---
description: Utility — build or check a manifest-verified cache of shared project context
phase: utility
step: "-"
reads:
  - ".ai/*"
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
writes:
  - ".ai/context-pack.md"
called_by:
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/context-pack [--refresh] [--check] [--task <task-directory>]`

The pack is a derived cache, never a source of truth. Canonical reader permission:
`contract-workflow-context → ## Context Pack`.

## Guard

Resolve `WORK_DIR` from the supplied task's `working_dir:` or the owning project root;
set `AI_DIR=<WORK_DIR>/.ai`. Read existing task state before writing. Without `--task`,
use the current project. Load `<WORK_DIR>/../.ai` before local context when present;
local overrides umbrella. Require the local knowledge base; never create one implicitly.

`--check` is read-only, including when combined with `--refresh`. An unchanged fresh
pack is reused unless refresh was requested. Only this workflow writes the pack.

## Sources

Use these shared sources in the phase's required order; retain provenance and source
boundaries rather than claiming every phase has an identical numbered bootstrap list.

| Source under each applicable `.ai/` | Keep |
|---|---|
| `principles/architecture.md` | Binding constraints, boundaries, off-limits |
| `principles/coding.md` | Naming, standards, forbidden patterns |
| `principles/domain.md` | Domain vocabulary and invariants |
| `memory/architecture.md` | Components, interfaces, data flow |
| `adr/index.md` | Complete index table |
| `context/runbook.md` | `## Commands` verbatim |

All six sources are packed verbatim, with only `## Commands` selected from the runbook.
The helper preserves source boundaries, labels umbrella/local content, and records absent
sources in the content-hash manifest; never invent or summarize their content.

**Never packed:** `memory/state.md` (read directly; it changes with every task),
`context/integrations.md`, `context/environment.md`, full ADR bodies, and
`memory/progress.md`. Readers load conditional context, relevant ADRs and resume
history directly.

## Supplemental lookup

After its mandatory reading a role may request one more section or range of captured output
through the optional commands in `docs/CONTEXT-REQUESTS.md` of the source checkout. They
replace no load, packet or direct read, and no step requires them. The coordinator runs
`boundary` and gives a reviewer only its `reviewer_view`. After `denied` the dependent work
stops and goes back to the coordinator, and the next sentence does not apply.
Without a complete result, read the source directly.

## Step 1 — Check freshness

1. Resolve `CONTEXT_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/context-pack.sh}"`.
   An unset or empty `ORCHESTRAIL_HOME`, an empty value or an unreadable launcher means
   unavailable. Honor `ORCHESTRAIL_CONTEXT_PACKETS`: any set value other than the empty
   string or exact `on` disables the helper; do not fold case. If unavailable or disabled,
   set `<reason>` to `unavailable` or `disabled` and apply this failure instruction:
   Report `verdict: unknown — <reason>` and **stop** without writing.
2. Run exactly `bash "$CONTEXT_HELPER" check --work "$WORK_DIR"` and use its result record;
   do not infer freshness independently. Treat exit 3 as unavailable and exit 4 as disabled;
   apply Step 1's failure instruction with that reason. On exit 2 report its error and
   return without writing. Exit 0 means `fresh`; exit 1 reports a non-fresh verdict with
   its reasons.
3. Give `--check` precedence over `--refresh`; use Step 3 to report the check result.
4. With `--check`, report and **stop** without writes. Otherwise reuse a fresh pack
   unless `--refresh`; obtain both reused and rebuilt results through Step 2's helper.
   Without `--check`, continue to Step 2 even when the pack is fresh.

A same-session check does not cover subsequent source edits: recheck before reuse after
any relevant mutation. Never trust stale or unverified content.

## Step 2 — Build

Run exactly `bash "$CONTEXT_HELPER" build --work "$WORK_DIR"`; append ` --refresh` when
given. Only `build` writes the pack; never construct, summarize or replace it yourself.
The helper verifies sources and publishes a complete pack, or preserves the existing file
on failure. A fresh pack is reused unless refresh was requested.

On exit 3 or 4, apply Step 1's failure instruction with `unavailable` or `disabled`.
On any other non-zero exit, report the returned error/verdict and reasons, then return
without writing. On exit 0 continue to Step 3.

Ignore the derived cache through `.gitignore` only
when it is not already covered; preserve repository tracking policy for source knowledge.

## Step 3 — Report

Report the helper's verdict and reasons, action, source count (`sources`), `source_bytes`,
`bytes`, and path. Keep unavailable result fields explicit as unknown; do not invent values.
Include this line:

`ordering: stable-first (cache-compatible); provider cache reads/writes: not measured here — see usage telemetry`

Call these size diagnostics, not measured token or cost savings. Then **stop**; do not
advance a phase or read implementation source.
