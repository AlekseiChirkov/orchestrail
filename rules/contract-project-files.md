---
description: Define project knowledge sources and their locations.
load: on-demand
---

## Project .ai/ Contract

All projects using these workflows MUST define the following in `.ai/`:

### .ai/specs/ — spec files (required for new workflow)
- `<NN>-<kebab-name>.md` — one file per task. H1 required. Numeric prefix must be unique.
- Immutable during implementation except for explicit owner-authorized edits. Post-validation reconciliation and completion metadata follow `## File Responsibility`.
- Consumed by `discovery` to create the task directory.
- Naming standard: `<NN>-<kebab-name>.md` where NN is zero-padded two digits (01, 02...).

### .ai/context/runbook.md — ## Commands (required for test/lint automation)
- `test:` — command to run full test suite
- `lint:` — command to run linter
- `typecheck:` — command for type checking (optional)
- `build:` — command to build (optional)

`test:` is **required** for testable work: `/atomic-execution-tests` stops when it is missing or still a
placeholder, because RED cannot be observed without a runner. Classify the level first;
independently justified `none` retains its manual evidence and needs no runner. Never
select `none` because a command is missing.

### .ai/principles/coding.md — ## Standards (optional but recommended)
- `architecture:` — key patterns, e.g. "repository pattern, no business logic in routers"
- `naming:` — standards
- `error-handling:` — approach
- `forbidden:` — what never to do

Workflows read these sections by key — never by hardcoded command strings.

## File Location Reference

| File | Path | Purpose |
|------|------|---------|
| Task state | `.ai/tasks/todo/task-NN-slug/state.md` | Per-task progress, decisions, phase markers |
| Task plan | `.ai/tasks/todo/task-NN-slug/plan.md` | Subtask decomposition table |
| Task registry | `.ai/memory/state.md` | Cross-task registry (Active Tasks / Done) |
| Architecture | `.ai/memory/architecture.md` | System-level architecture description |
| Project inventory | `.ai/project_state.md` | What exists in the codebase right now |
| Principles | `.ai/principles/coding.md` | Project-specific coding standards |
| Runbook | `.ai/context/runbook.md` | Commands for test/lint/build/deploy |
| ADR index | `.ai/adr/index.md` | Index of all architectural decisions |

Note: `.ai/memory/state.md` and `.ai/project_state.md` are at different nesting levels
by design — `memory/` groups session-context files, `project_state.md` is a technical
inventory updated more frequently. Do not move either without updating all finalize workflows.
