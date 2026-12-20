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

Use the owning project's convention for new parent task directories, including
standalone bug fixes. Projects can document it under `## Task directory naming`
in their `.ai/README.md`. For an umbrella task, use the umbrella knowledge base.
For example, a project may use its issue key (`OPS_47`) as the basename.
Require one nonempty filename component other than `.` or `..`, with no
line breaks or control characters. Check the actual destination for collisions.

The default is `NNN-<slug>` (for example, `007-add-oauth`). Use the spec's
numeric prefix when present, padded to at least three digits. Otherwise use
the next task number after the largest numbered parent task in todo and
completed, counting legacy `task-N-` and `fix-N-` names too. Start at 001.
Reuse the assigned number for later phases of the same unnumbered spec.
Use the remaining spec stem or the defect's short domain slug. For multiple
phases append `-p<N>` by default. A custom convention must distinguish phases.

Look up existing tasks by their top-level `spec_path:` and, for a phased spec,
`active_phase:`. For bug fixes match the recorded defect source. Use the actual
directory throughout resume, delivery and archival. A changed naming preference
only applies to future tasks. Reject ambiguous matches and occupied destinations.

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
- `## Coverage` and `## Interfaces` tables or the explicit absence of interfaces
- `### Boundary Alternatives` and the `economics:` marker within Decomposition Decisions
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
