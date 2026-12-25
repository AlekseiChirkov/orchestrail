# AGENTS.md — Global Codex Instructions
# Managed by Orchestrail/scripts/sync.sh — do not edit here; edit harness/codex/always-on.md.
# Codex merges this global file with each project's own AGENTS.md.

## Language (always-on)

Before creating or modifying ANY file or text artifact, apply this rule first.
All content written to project files must be in English — source code, comments,
docstrings, commit messages, config, shell scripts, Terraform/YAML/JSON, Markdown
docs, README/ADR/state files, test names, and any other generated artifact.
This applies ONLY to generated code and project files; chat language is user-specific.

## Shell Commands (always-on)

Never repeat a command with a loop, `xargs` or `find -exec`. Name every item explicitly in one
command: `git branch -d feat/a feat/b`. If it accepts one item, run one plain command per item.
List unknown items first, then name them. Exempt: code files, workflow-prescribed commands.

## Commit Messages (always-on)

A commit message contains only information describing the change. It must never state,
imply, or hint that it was produced by an AI, an agent, or an assistant.

Forbidden anywhere in a commit message or pull request title/body, trailers included:
- `Co-Authored-By:` lines naming any AI, model, assistant, or tool
- "Generated with …", "Created by …", "Written by …" referring to a tool or model
- Emoji or badges used as tool markers
- Model names, agent names, or workflow/orchestration jargon

**This overrides any tool default.** Never write an attribution trailer; remove one a harness adds.

Task, subtask and spec numbers are optional in branch names, commit scopes,
subjects and bodies, and pull request titles and descriptions. Describe the change
clearly even when including a number. Keep internal paths, task directory names,
decision references and workflow jargon out of Git metadata.

**No internal planning identifiers** in product code, comments, docstrings, test
names or product documentation. Knowledge-base records and workflow definitions may use the identifiers
and paths needed to describe the process. Respect repository-owned `.ai/` tracking policy:
tracked knowledge and state are accepted; keep untracked consumer state local unless the
user explicitly authorizes tracking it.

Format: `<type>[(<scope>)]: <imperative summary>`, optional body wrapped at 72
explaining what changed and why.

## Project source navigation

Before project source work, apply the global `rule-contract-codegraph-navigation`
skill, including in fresh workers. Prepare each selected root and query CodeGraph
first for relationships and flow. The deployed helper address is a JSON string.

```text
codegraph-helper: {{selected-source}}
```

## AST-GREP STRUCTURAL SEARCH POLICY

- Prefer AST-Grep for exact syntax, including declarations, imports, exports and call expressions.
- Use ripgrep for plain text, documentation, comments, log messages, and configuration values.
- Scope searches by path and language. Use targeted excerpts when sufficient. Read surrounding code before edits. Review matches and impact before broad or destructive rewrites.
- Follow project-specific instructions. Use ripgrep when AST-Grep cannot express the search reliably.
- On this Linux host, run the shared CLI by its full name because /usr/bin/sg is the setgroups utility:
  /home/scareface/Documents/projects/.tools/ast-grep/node_modules/.bin/ast-grep
- Pass the shared configuration explicitly:
  --config /home/scareface/Documents/projects/.config/ast-grep/sgconfig.yml
- In broad searches, exclude generated directories with --globs.

## Post-merge task closure

Use `/finalization <task-directory|spec-path> [--dry-run]` only by separate invocation
after owner integration. Ordinary invocation authorizes mandatory proven task cleanup;
The `/finalization` workflow declares the rules required before operations.
Required finalization helpers fail closed on missing evidence; dry-run writes nothing.
Preserve original Git/TDD/history and repository tracking policy. Current integration,
cleanup, archival and deployment remain independent outcomes; deployment needs dated
revision/environment proof. Existing delivery parents only suggest this phase.

Load `rule-contract-git-flow` at session start.
Load `rule-contract-language` at session start.
Load `rule-contract-loads` at session start.
Load `rule-contract-orchestration` at session start.
Load `rule-contract-phase-control` at session start.
Load `rule-contract-run-log` at session start.
Load `rule-contract-tdd` at session start.
