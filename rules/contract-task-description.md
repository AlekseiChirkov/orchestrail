---
description: Define immutable task descriptions and auditable amendments.
load: on-demand
---

## File Responsibility

**Parent task directory (`.ai/tasks/todo/task-<NN>-<slug>/`):**
- `state.md` — current state, all decisions (including architectural), phase statuses,
  execution report, fix-tasks marker, `## Subtask Progress` (per-T-XX atomic execution/
  validation status). Contains `spec_path:` pointing to the current location of the original spec; its original identity remains in the finalization snapshot/journal.
- `plan.md` — decomposition only: subtask table (with `Key Steps` column), dependencies,
  execution strategy. No architectural decisions.

Task specification lives in `.ai/specs/<NN>-<slug>.md` — immutable after creation.
The task directory contains no top-level `description.md`. To read the original task
statement, follow `spec_path:` in `state.md`.

**Controlled exceptions:** `/validation-finalize` prepares `status: done`, `completed_task:`
and `completed_at:` in step 2.5 and merges them into existing frontmatter only after
successful final checks and reconciliation. This is a completion marker, not a change to the task statement. Preserve unrelated frontmatter fields;
existing frontmatter alone does not mean completion. `/spec-sync` may reconcile content
at verified finalization, after Validation, or under explicit user authorization.
Failed acceptance criteria remain defects and must never be weakened by reconciliation.
During implementation, requirement changes use the Description Amendment procedure on
subtask descriptions; they do not silently alter the source spec.

Finalization may relocate the task and eligible whole spec losslessly through its required
helper. This is a mechanical location/link exception, never authority to change requirements;
`/spec-sync` retains content-edit ownership and its evidence/approval gates. Keep unfinished
phases and deferred requirements active. Preserve original snapshots and original audit fields.

**Subtask directory (`T-XX-<slug>/`):**

Each T-XX directory contains exactly ONE file: `description.md`.

`description.md` structure (T-XX level):
```
## Goal
One sentence describing the done-state of this subtask.

## Context
Why this subtask exists, dependencies on other T-XX, constraints.

## Scope
In scope, out of scope, and the target files this subtask creates or modifies.
Read by `/atomic-execution-implement` before any code is written — a missing `## Scope` stops it.

## Steps
Numbered implementation steps (3–15 items).
Each step must be atomic enough to verify but grouped by domain, not by file operation.

## Acceptance Criteria
Explicit, checkable conditions that define completion.
These are used verbatim during atomic-validation.

## Test Plan
Test level (unit | integration | contract | smoke | none), one scenario per Acceptance
Criterion, applicable edge-case categories, and — when the level is `none` — the
justification. Consumed by `/atomic-execution-tests` to write the failing tests before implementation.
```

`plan.md` and `state.md` are NOT created at the T-XX level.
All progress tracking lives in the parent task's `state.md → ## Subtask Progress`.
All step listings live in the parent task's `plan.md` table (summary) and in `T-XX/description.md → ## Steps` (full).

## Description Amendment

The spec file (`.ai/specs/<NN>-<slug>.md`) may be amended after creation only when:
- A requirement turns out to be technically impossible as stated.
- Discovery reveals a fundamental misunderstanding of the task scope.
- User explicitly decides to change the task definition mid-execution.

**Amendment procedure:**

Do NOT edit the spec file directly. (The completion frontmatter written by `/validation-finalize`
step 2.5 is not an amendment and is not covered by this prohibition.) Post-validation
`/spec-sync` and explicit owner-authorized reconciliation are controlled content-edit
exceptions under File Responsibility; neither may weaken a failed criterion.
Add a `### Description Amendments` section to the task-level `state.md`:

```
### Description Amendments
- [date if known] <what changed and why>
- Original: <original statement>
- Amended: <new statement>
```

Treat the amended version as authoritative for all subsequent workflow steps.
If decomposition (T-XX subtasks) is affected — re-run `/discovery-decompose` after recording the amendment.

Amendments are a permanent record — never delete them from `state.md`.
