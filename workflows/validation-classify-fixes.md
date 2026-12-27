---
description: Validation Step 4a — Classify approved fix-tasks into shared or dedicated branches using the quick-flow gate
phase: validation
step: 4a
reads:
  - "<spec>"
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "<task-dir>/state.md"
called_by:
  - "validation-create-fixes"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-flow-tiers.md
    - path: rules/contract-execution-control.md
    - path: rules/contract-git-flow.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-fixes.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/protocol-quick-flow-gate.md
  conditional:
    - condition_id: standalone
      condition: "invocation.mode == standalone"
      path: rules/bootstrap-validation.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/validation-classify-fixes <task-directory>`
Called by: `/validation-create-fixes` before it creates fix-task directories.

Task directory = provided argument (trailing slash optional).

---

## Guard

1. Read `state.md`. If `## Issue List → ### Approved` is missing → **stop**: "Run `/validation-issues`
   first."
2. If `### Approved` is empty or `None` → report "No approved issues to classify." and return.
3. Apply current approval readiness from `/validation-execute-fixes → ### Current approval readiness`.
   Reuse only a currently authorized assignment; classify every current approval without one,
   including still-approved issues from a revoked mixed assignment. Preserve historical rows.
   Ask for explicit confirmation before replacing assigned IDs/groups. Load the `bootstrap-validation` rule (`## Context Bootstrap`)
   before project writes on standalone invocation.

---

## Classification

For each approved issue, evaluate the four conditions in
`protocol-quick-flow-gate → ## The escalation gate`: **3 or fewer files, counting test files**;
no new invariant; no shipped-pipeline behaviour change; no schema/migration change.
Record each pass/fail with evidence; unknown scope must be resolved before grouping.

All four pass → `shared`; any fail or severity `critical` → `dedicated`.
This reuses the gate per issue; it does not change the task's `flow:` tier.

For a revoked never-started mixed group, preserve its historical mapping and immutable description;
append a new mapping with a distinct non-colliding fix ID for only the still-approved issues.
The historical mapping remains evidence, not the current assignment. Do not execute the original
mixed description or reuse its ID. Return the new mapping through the existing append creation
route; record withdrawal notes only after the resulting classification is final.

### Naming — one vocabulary, shared with every downstream reader

Allocate non-colliding fix IDs from `plan.md` and composite membership; `/validation-create-fixes`
reuses them in `## Fix-Tasks → Created:`. The legacy `Branch` table column stores that
**fix-task ID**, not a git branch name; actual branch names follow `contract-git-flow`.
`/validation-execute-fixes` uses the Created list, including sibling IDs:

- **Dedicated** — one fix-task per issue: `T-NN-fix-<slug>`, `<slug>` naming the defect.
- **Shared** — one fix-task per group, covering every issue in it: `T-NN-fix-<group-slug>`,
  `<group-slug>` naming in domain language what the group fixes. One branch and one pull
  request per group.
- **Child of a composite** (D8) — `T-NNx-fix-<slug>`, the sibling letter form defined in
  `/validation-create-fixes` step 2 Case B.

Each distinct ID is one group; `Grouping: shared` alone does not identify a group.
Keep top-level fixes separate from composite-child fixes, and never group children of
separate composites. Composite groups use the next available sibling letter.
In a multi-repository task (`state.md → ## Repositories`) never group fixes from different
repositories: a fix that would touch several repositories is split into one fix per
repository, each routed with `Repo` and `working_dir:` like any leaf.

### Splitting the shared group

The shared group is capped so it cannot quietly become the thing it was meant to prevent.
Split it into two or more groups when either limit is exceeded:

- more than **5** fixes in one group, or
- more than **10** files touched in total across the group.

A shared group must also stay within one independently testable component and one coherent
criteria set. Split unrelated components/clusters into separate leaves even below these caps.
Split along issue boundaries — never split a single fix across two branches. Each resulting
group gets its own `T-NN-fix-<group-slug>` name from the form above — the split is expressed as
two differently-named groups, never as a letter suffix on one name.

---

## Output

Write to `state.md` under `## Fix-Tasks`, as a classification table `/validation-create-fixes`
consumes. This step runs **before** `/validation-create-fixes` writes that section, so create
`## Fix-Tasks` if it does not exist yet and write only the `### Fix Classification`
subsection into it — `/validation-create-fixes` fills in `fixes-created`, `fixes-count`, and
`Created:` immediately afterwards and must not overwrite this subsection:

```
### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|-------|----------|--------|--------|--------|--------|----------|--------|
| #3 <title> | important | pass | pass | pass | pass | shared | T-09-fix-<group-slug> |
| #7 <title> | critical  | pass | pass | fail | pass | dedicated | T-10-fix-<slug> |
```

Every row records all four gate results, so a `dedicated` decision can be audited later —
the same discipline `contract-quick-flow` applies to its own tier decision.

Report: "Fix classification complete. <N> shared across <M> groups, <K> dedicated."
Return to the caller; this is a progress marker.
