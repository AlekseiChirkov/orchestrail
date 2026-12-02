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

Use `fix:` for fix-subtasks, and the type that matches the change (`refactor`, `perf`,
`docs`, `chore`) when neither fits. Additional commits within a subtask are allowed when a
step is independently meaningful; fewer than two are not, because the separate RED commit is
the reviewable evidence that the tests came first.

An optional scope is permitted when it names a **feature or module** in domain language —
`feat(auth): …`, `test(billing): …`. It is never a subtask, spec, or task identifier.

When the test-level gate returned `none` (`atomic-tests: n-a`) there is no RED commit — the
subtask has a single implementation commit, and the justification lives in `state.md`.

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

**This overrides any tool default.** Some agent harnesses append an attribution trailer to
commit messages automatically; when this rule is in force, that trailer is not written. If a
harness has already added one, remove it before committing. The same applies to pull request
bodies — see below.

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

**Why this is a correctness rule, not a style preference.** An internal planning reference
can be a dangling reference when the knowledge base is local or no longer contains the
original artifact. Product content must explain the decision itself so readers can understand
it independently of the planning record. This remains true when the repository tracks its
knowledge base.

Permitted instead: feature and module names, the branch name, and a plain description of what
changed and why.

**Traceability:** the mapping from a commit back to its subtask lives in
`state.md → branch:`. Its availability to collaborators follows the repository's tracking
policy; it does not belong in commit or pull request text.

**Staging — never blanket-add.** `git add -A`, `git add .`, `git add --all`, and
`git commit -a` are **forbidden**. Stage an explicit path list, derived from
`## Subtask Progress → target_files:` for the current T-XX, plus reviewed knowledge and state
updates allowed by the repository's tracking policy. A blanket add can publish unrelated
changes or local state that the repository has not chosen to track.

Before each commit, inspect the staged paths and diff. Include `.ai/` paths only when they
are intentional changes to tracked knowledge or state, or the user has explicitly authorized
tracking them. Unstage unrelated or unauthorized paths and record the incident in the
subtask's `notes:`. Preserve untracked consumer state as local-only by default.
