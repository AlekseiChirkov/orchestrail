---
description: Maintain project memory and current implementation inventory.
load: on-demand
---

## .ai/memory/state.md Entry Format

When any workflow updates `.ai/memory/state.md`, use this exact format for task status entries under `## Active Tasks`:

```
[task-id / task-name] | phase: <discovery|execution|validation|finalization> | status: <in-progress|complete|blocked|reviewed> | note: <one line — what changed>
```

Examples:
```
task4b_integration_test | phase: validation | status: complete | note: all subtasks reviewed, no deferred items
task5_auth_layer | phase: execution | status: blocked | note: waiting for client GCP credentials
task6_billing | phase: discovery | status: in-progress | note: decomposition complete, design pending
```

When a task reaches `validation: complete` with no deferred items:
- Move its entry from `## Active Tasks` to `## Done` (create section if absent).
- Format: `- [task-id] | completed | note: <one line summary of what was delivered>`

**Sections and where each status lives.** The file carries exactly three task sections, and each
one has a writer: `## Active Tasks` (every task in flight, written by the phase finalize
workflows), `## Done` (written by `/validation-finalize`), and `## Deferred` (written by `/discovery-finalize`
for later phases of a multi-phase spec, and by `/validation-finalize` for deferred items). There is no
`## Blocked` section: `blocked` is a `status:` value **inside** an `## Active Tasks` entry, which
keeps a blocked task in the list a reader actually scans. Do not add a section no workflow
writes — `/compress-state` cannot distinguish an empty section from a stale one.

`/finalization` reconciles the existing entry and current links surgically after integration;
retain the Validation result and unfinished scope. Its independent closure outcomes live in the
stable finalization journal (canonical definition: `contract-finalization-state → ## Finalization`).

**Upsert rule:** if the task entry already exists — update it in place. If it does not exist — append to the relevant section. Never create duplicate entries for the same task.

## .ai/project_state.md Update Rules

`project_state.md` answers "what exists in the codebase right now?" — technical inventory, not task progress.
Update it surgically at each phase boundary. If the file does not exist — skip without error.

| Phase complete | Section(s) to update | What to write |
|---|---|---|
| discovery | `## In-flight work` | Add entry for this task: planned modules, endpoints, architecture changes. Code does not yet exist. |
| execution | `## Module inventory`, `## HTTP surface`, `## In-flight work` | Add/update implemented modules with key exports; add/update new endpoints; remove the in-flight entry for this task. |
| validation | `## Module inventory`, `## What doesn't exist` | If deferred items affect the system boundary — add them to `## What doesn't exist` with `planned but deferred` note. If no deferred items — no update required. |

**Update principle:** surgical edits only — never rewrite unrelated sections. Describe system state factually: what exists, what it exports, what it exposes. Do not write task IDs, phase statuses, or progress information in `project_state.md` — that belongs in `.ai/memory/state.md`.
