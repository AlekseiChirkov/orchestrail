---
description: Preserve multi-phase specification sequencing and scope.
load: on-demand
---

## Multi-Phase Spec Rules

When a spec defines ≥2 phase markers (`## Phase N` or `### Phase N` headings),
`/discovery` enters multi-phase mode:

**Invocation argument `--phase N`**
Pass `--phase N` to target a specific phase. If omitted, the lowest phase number
with no existing task directory is selected automatically.

**Task directory naming**
- Single-phase (0–1 phase markers): `task-<spec-basename>/`
- Multi-phase: `task-<spec-basename>-p<N>/` where N is the active phase number.
  Example: spec `client-issue-13.md`, phase 2 → `task-client-issue-13-p2/`

Each phase gets its own task directory and runs through a full Discovery →
Execution → Validation cycle independently. Subsequent phases are started with
`/discovery <spec_path> --phase <N+1>` after the previous phase completes
validation.

---

**Composite-specific protected lines (within `## Subtask Progress`):**
- `[composite]` prefix line — identifies the block as a composite; must not be removed or relabeled
- `children:` line — list of leaf IDs; must not be removed
- `rollup:` field — derived execution status; must not be removed
- `integration-validation:` field — must not be removed

**`plan.md`:**
- `## Subtasks` table and all `Status` column values
- `Type` column values — must not be removed when present
- `Slice` column values — must not be removed when present
- `## Decomposition Decisions` section — must not be removed or summarized (classifier rationale record)

**Protected fields — never remove even when empty:**
- `notes:` — required field in `## Subtask Progress` (both leaf and composite blocks)
- `target_files:` — required field in leaf `## Subtask Progress` blocks
- `blocker:` — required field in composite `## Subtask Progress` blocks
- `atomic-tests:` — required field in leaf `## Subtask Progress` blocks once `/atomic-execution-tests` has
  run; never removed, never downgraded to an earlier state by a later workflow
- `notes:` lines beginning with `tdd:` — the TDD audit trail (test level, `none`
  justification, test amendments). Never removed or summarized.
- `branch:`, `base_branch:`, `base_commit:`, `commits:`, `pr:` — the git audit trail in
  orchestrated mode. Only `/restack` may rewrite `base_commit` and `commits`; no workflow may
  remove them. `base_commit` cannot be recovered once the parent branch is squash-merged and
  deleted, so losing it makes the branch stack unrepairable.
- `notes:` lines beginning with `arbiter:` — recorded class-A resolutions with their source
  citation (`contract-orchestration`). Never removed or summarized.

Inside a protected section, stale bullet points may be shortened, but headers and marker lines must remain verbatim.
