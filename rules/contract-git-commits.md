---
description: Preserve commit ordering, content hygiene and explicit staging.
load: on-demand
---

## Commits

**Granularity — at least two commits per subtask**, mirroring the TDD cycle:

| Commit | When | Contents |
|---|---|---|
| `test: <what the tests assert>` | after `/atomic-execution-tests` reaches RED | test files only |
| `feat: <what was implemented>` | after `/atomic-execution-implement` reaches GREEN | implementation |

Use `fix:` for fixes or another matching type. Keep meaningful steps separate. Scopes name domain features or modules, never a subtask, spec, or task identifier. For justified `atomic-tests: n-a` make one implementation commit. Commit pinned tests first.

For tracked task records in sequential composites use these four points.
Commit pending tracked task records as `chore: update task records` on the child branch before switching to its composite branch, and write no tracked task record until the merge commit exists.
Commit them on the composite branch after recording an accepted integration and before cutting the next child branch or dispatching composite validation.
Commit them on the composite branch after applying the composite validation deltas.
The switch that cuts the next stack branch makes no record commit.
Before stopping with a blocker, commit pending tracked task records on the current branch. The owner commits clearance there. Never include unrelated edits.

**Message format:**

```
<type>[(<feature or module>)]: <imperative summary, <= 72 chars>

<body: what changed and why, wrapped at 72 — omit only when the summary is genuinely complete>
```

**No authorship attribution — absolute.** A commit message must contain only information
describing the change. It must never state, imply, or hint that it was produced by an AI,
an agent, or an assistant. Specifically forbidden anywhere in the message, including
trailers:

- `Co-Authored-By:` lines naming any AI, model, assistant, or tool
- `Generated with …`, `Created by …`, `Written by …` referring to a tool or model
- Emoji or badges used as tool markers (e.g. a robot glyph)
- Model names, agent names, workflow names, or subtask-orchestration jargon
- References to this pipeline's internals (`atomic-execution-implement`, `RED`, `sub-agent`, `orchestrator`)

**This overrides any tool default.** Remove automatic attribution trailers from commits and PRs.

### Pipeline identifiers stay out of the repository

Commit messages, product code, comments, docstrings, test names, configuration, product
documentation, branch names, and pull request text must not reference internal planning
artifacts. Knowledge-base records and workflow definitions may use the identifiers and paths
needed to describe the process. Forbidden in product content and git metadata:

- Subtask identifiers: `T-01`, `T-04b`, `T-09-fix-<slug>`, or any `T-NN` form
- Spec identifiers: `spec-01`, `01-add-oauth`, or the spec file name
- Task directory names: `task-01-add-oauth`
- Decision and memory artifacts: `ADR-0007`, `adr/index.md`, `architecture.md`, `state.md`,
  `plan.md`, `progress.md`, `project_state.md`, or any path under `.ai/`
- Workflow and role names: `atomic-execution-implement`, `atomic-validation-check`, `spec-run`, `RED`, `Implementer`

Explain decisions independently to avoid a dangling reference. Use feature or branch names. Keep traceability in `state.md → branch:` under repository tracking policy.

**Staging — never blanket-add.** `git add -A`, `git add .`, `git add --all`, and
`git commit -a` are **forbidden**. Stage an explicit path list, derived from
`## Subtask Progress → target_files:` for the current T-XX, plus reviewed knowledge and state
updates allowed by the repository's tracking policy. A blanket add can publish unrelated
changes or local state that the repository has not chosen to track.

Before each commit, inspect the staged paths and diff. Include `.ai/` paths only when they
are intentional changes to tracked knowledge or state, or the user has explicitly authorized
tracking them. Unstage unrelated or unauthorized paths and record the incident in the
subtask's `notes:`. Preserve untracked consumer state as local-only by default.
