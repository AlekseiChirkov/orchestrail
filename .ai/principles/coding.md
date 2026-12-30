# coding.md — standards for writing workflow, rule, principle, and script files

## Purpose
How files in this repository are written so that an LLM can execute them, a human can
audit them, and `scripts/validate-contracts.sh` can check them. These are the "coding standards"
of a codebase whose language is instructional markdown plus bash.

## Standards

### Language and tone
- English only, in every file (`rules/contract-language.md`).
- Imperative, second person to the agent ("Read `state.md`", "**stop**: …"). No hedging
  ("try to", "ideally") in a contract — a rule either holds or does not.
- Explain *why* once, next to the rule, in one paragraph. Do not repeat the rationale in
  each workflow that cites the rule.
- Keep planning identifiers out of product content. Branch, commit and PR examples may include task numbers.

### Workflow file shape (`workflows/*.md`)
1. Front matter: a one-line `description:` starting with the step name, plus the
   workflow’s `phase:`, `step:`, `reads:`, `writes:`, `called_by:` and `loads:` values.
2. `Invocation:` line with the exact argument form; `Called by:` line for children.
3. Working-directory resolution when the workflow touches files (`working_dir:` handling,
   `WORK_DIR` / `AI_DIR`).
4. `## Guard` — detect prerequisites and already-completed work; ask before overwriting;
   never silently redo.
5. Numbered steps. Each step names what it reads, what it writes, and where.
6. Every stop is written `**stop**: "<message>"` followed by what the user should do.
7. A final report line ("Step N (Name) complete. …") and, for children of an autonomous
   parent, an explicit "progress marker, not a handoff" note.
8. Cite rules as `` `rule-name` `` and sections as `` `file → ## Section` ``. Never paste a
   rule's body into a workflow.

### Rule file shape (`rules/*.md`)
- The first line and the line closing front matter are both `---`. Every non-empty
  line between them uses `<key>: <value>` at column 0, with a key matching
  `[a-z_]+`. A value starting with a double quote is a JSON string that consumes
  the rest of the line. A plain value is the non-empty remainder with trailing
  spaces removed. Its first character must be outside the set
  `` ' [ { | > & * ! % @ ` ``.
  The scalar grammar rejects tabs, comments, duplicate keys and continuation lines.
- Required keys are a non-empty one-line `description:` and `load:` with either
  `always` or `on-demand`. The registered extension is `loads`. An empty value or
  `[]` on its column-0 line opens a block through the next column-0 line or
  closing delimiter. The owning validator checks block contents under its own
  grammar. Until that validator is registered in `scripts/lint-instructions.py`,
  the checker reports `metadata-unknown-field` for the extension.
- The stem starts with one of the rule kinds defined in
  [the domain vocabulary](domain.md#vocabulary). Sync installs the file as a
  `rule-<stem>` skill. Bootstrap rules use only the two prescribed level-two
  headings. The checker applies the 300-word limit and accepts an audited size
  exception only while its word count equals the recorded value.
- Contract first, rationale second, worked examples last. Target: a rule readable in one
  screen before its first example.
- Any vocabulary (status values, field names, enum) is defined on **one anchored line**
  that `scripts/validate-contracts.sh` can grep for, e.g.
  `Status values for atomic-execution / atomic-validation: …`.
- When a rule changes a canonical format, it also states the backward-compatibility rule
  for readers.

### Cross-references
- Syntax: `` `file → ## Section` `` or `` `file → ## Section → ### Subsection` ``. The
  section must exist with that exact heading text.
- Check references to new instruction sections with `scripts/lint-instructions.py`.
  Add focused coverage in the standalone suite when the contract requires it.
- A concept has exactly one canonical definition. If two files must mention it, one of
  them says "canonical definition: `file → ## Section`".

### Acceptance criterion kinds
Every acceptance criterion is one of three kinds, so a criterion cannot silently freeze a
count or an id range that later work changes. This is the canonical definition.
- **Invariant** — an invariant criterion states a property that stays true as the code evolves. It carries no marker and
  no snapshot pattern: no id range (`U-01-U-19`, `AC-01..AC-10`), no `exactly <integer>`
  quantity.
- **Pinned** — a value deliberately fixed at one revision. Marker `[pinned @ <hex>]`, where
  `<hex>` is the 7 to 40 hex digit commit the value was observed at.
- **Measured** — a value read from a recorded result. Marker `[measured @ <hex>]`, and the
  same item names the record by a repository-relative path with a file extension, for
  example `.ai/records/result.json`.
- Place the marker inside the criterion item. A marker quoted in a code span documents the
  syntax and does not mark the item.
- Scope of the check: at creation time `scripts/lint-instructions.py` flags an unmarked
  snapshot pattern and a malformed marker in `templates/spec.md` and in specifications
  numbered 036 and later; earlier specifications are not rewritten.

### Changing a contract
1. Write and observe the failing check first. Preserve the frozen inventory of
   `scripts/validate-contracts.sh`. For independently verified instruction or
   deployment contracts, extend the corresponding standalone suite
   (`scripts/check-lint-instructions.py` or `scripts/check-deploy-skills.py`).
2. Update the canonical definition.
3. Update every reader and writer — grep for the old value across `workflows/`, `rules/`,
   `docs/USAGE.md`, `docs/PIPELINE.md`, `templates/`.
4. Add the backward-compatibility rule if artifacts in the old shape may exist.
5. Run `scripts/validate-contracts.sh`, then `scripts/sync.sh`.
6. Record the change in `.ai/adr/` if it alters a format, a stop, or a mode override.

### Shell scripts
- `#!/bin/bash` (or `#!/usr/bin/env bash`), `set -uo pipefail`; `set -e` only where a
  failure must abort (`scripts/sync.sh`, `setup-*.sh`). Logging helpers exit 0 on every path.
- A header comment: what the script does, its contract, usage, exit codes.
- No hard-coded home paths in new code; read `ORCHESTRAIL_HOME` / `ORCHESTRAIL_LOG_ROOT`
  with the current default as fallback.
- Every check in `scripts/validate-contracts.sh` uses the `check "<desc>" "$(… && echo pass || echo '<reason>')"` form and is anchored to a definition line, not a bare substring.
- `bash -n` before committing; `shellcheck` when available.

### Document placement (mandatory)
Every document that is *about* the project rather than *part of* the pipeline goes under
`docs/`, never in the repository root and never in `.ai/` or `workflows/`:

| Kind | Location | Naming |
|---|---|---|
| Analysis, comparison, research, review of the system | `docs/analysis/` | `YYYY-MM-DD-<slug>.md` (`.ru.md` suffix for a Russian original) |
| Audit prompts, audit reports, audit fix specs | `docs/audits/` | prompts by name (`AUDIT-PROMPT.md`); reports and fix specs `YYYY-MM-DD-<slug>.md` |
| Retro reports produced by `/retro` | `logs/` (untracked, per `contract-run-log`) — copy a report to `docs/retros/YYYY-MM-DD-retro.md` only when it drives a spec |
| Delivery reports published by `/retro --delivery` | a private directory outside the log store and outside the repository | names set by the command; linked revisions that are never edited, moved or deleted |
| Operating manuals, quickstarts, harness matrices, guides | `docs/` root | descriptive upper-case names (`USAGE.md`, `SPEC-RUN-QUICKSTART.md`) |
| Worked examples of finished tasks | `docs/examples/<slug>/` | — |

The repository root holds only `CLAUDE.md` (the harness reads it there), `README.md`
(once spec 21 creates it), `LICENSE`, the scripts, and the source directories
(`workflows/`, `rules/`, `principles/`, `profiles/`, `templates/`, `.ai/`, `docs/`, `logs/`).

An agent asked to "analyse", "audit", "compare", "review", "summarise", or "write up"
anything about this repository creates the file under `docs/` in the matching
subdirectory, dated, and links it from `docs/README.md`. It never creates such a file in
the root, in `.ai/`, or next to the workflows. Improvement *specs* are the exception: an
actionable change goes to `.ai/specs/<NN>-<slug>.md` so the pipeline can pick it up, and
the analysis that motivated it stays in `docs/`.

### Documentation
- Keep operating guidance in `docs/USAGE.md` and link to generated references.
  Declare `reads`, `writes` and `called_by` in workflow front matter using `[]` or
  indented JSON strings. Keep the single backticked invocation authoritative.
  Run `python3 -I scripts/gen-docs.py --write` after source changes and commit the
  references, harness instructions and manifest together. Verify with `--check`.
- Numbers quoted in docs (check counts, file counts) are updated in the same change that
  changes them.
- The identity ledger in `.ai/tasks/completed/task-002-git-source-of-truth/state.md` pins
  exact line numbers in other files, `docs/USAGE.md` among them. A change that adds or
  removes a line above a pinned line refreshes that ledger row in the same change. No other
  file that git does not ignore may contain the ledger's heading line, because the contract
  validator requires exactly one file to carry it. Only the complete
  `bash scripts/validate-contracts.sh` run detects either mistake, so run it before the tip
  of a branch stack.

### Commits (once the repository is under git)
- `<type>[(<scope>)]: <imperative summary>`; scope names a layer or workflow in plain words
  (`rules`, `spec-run`, `sync`), never a task or spec identifier.
- No authorship attribution trailers of any kind (`contract-git-flow → ## Commits`).
- One contract change per commit where possible: rule + its readers + its check together.
