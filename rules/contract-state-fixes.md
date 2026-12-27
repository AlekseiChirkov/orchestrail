---
description: Keep fix progress and plan statuses in their canonical locations.
load: on-demand
---

## Fix-task and plan formats

**Fix-task progress blocks:**
Fix-task progress blocks follow the same format as regular T-XX blocks and live under `## Subtask Progress` in the parent `state.md`. `## Fix-Tasks` contains ONLY the `fixes-created` marker, `fixes-count` field, and the `Created` list — never progress blocks.

**`## Fix-Tasks` format:**
```
## Fix-Tasks
fixes-created: complete
fixes-count: <N>
Created: T-XX-fix-<slug>, ...

### Fix Classification
<table written by /validation-classify-fixes — shared vs dedicated branch per issue, with all
four quick-flow gate results recorded so the decision can be audited>
```

When no fix-tasks were created: `fixes-count: 0` and `Created: none`, and no
`### Fix Classification` subsection.

`### Fix Classification` is the ONLY permitted subsection. Progress blocks never go here —
fix-task progress lives in `## Subtask Progress` like any other leaf.

**Subtask statuses in `plan.md`:**

Status values for `plan.md` Status column: `not-started` | `in-progress` | `done` | `reviewed` | `deferred` | `blocked` | `not-reached`.

| Status | Meaning |
|---|---|
| `not-started` | Not started |
| `in-progress` | In progress |
| `done` | Execution complete, validation not started |
| `reviewed` | Validation passed, task closed |
| `deferred` | Postponed by decision after validation |
| `blocked` | External blocker not dependent on code |
| `not-reached` | Execution finished without reaching this subtask |

Extended examples, file-role rationale → `contract-state-files`.
