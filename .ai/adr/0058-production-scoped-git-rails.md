# ADR-0058: Production-scoped git rails

## Status

Accepted

## Date

2026-12-24

## Related Task

- Task: direct owner request, no task directory
- Related files: `hooks/git_rails.py`, `hooks/git-rails.sh`, `tests/git-rails.sh`,
  `rules/contract-git-flow.md`, `rules/contract-git-enforcement.md`,
  `harness/claude/capabilities.md`

## Summary

A repository can limit the strict git rails to its production environment. The setting is local
and opt-in. Repositories without it keep every earlier result.

## Context

The hook protected the default branch, although in some projects that branch is for development.
It did not protect a branch called `prod`. Local session history held 227 hook denials, of which
173 were `unsupported-form`. About two thirds of those had no write operation in their text. The
hook also ignored deployment and database commands.

## Supersedes

Amends ADR-0017 for repositories with a production scope only:

- The core stays offline, except for one `gh pr view` read that decides a pull request merge.
- An unverifiable command is denied only when its text may publish, merge or discard work.

## Decisions

### Decision 1: An explicit local setting selects the scope

**What was decided:** `orchestrail.productionBranch` in the repository's local configuration holds
production patterns or `none`. `prod`, `production` and `release/*` are always included. A global
or blank value does not opt a repository in.

**Why:** Some projects deploy production from `dev` or `main`. The hook cannot know this, so
relaxing by default would remove protection where it is needed.

**Alternatives:** Relax every project by default, or remove the hook and rely on the hosting
service.

### Decision 2: The base branch decides a merge

**What was decided:** A merge passes only when GitHub reports a base outside production in the
same repository. A failed, slow or missing answer asks. The read is limited to three seconds.

**Why:** The command text does not name the base branch.

### Decision 3: Lost work still asks

**What was decided:** Hard reset, clean, tag and bulk pushes, and force pushes or deletion of a
shared branch ask in every project. Staging and commit-message rules are unchanged.

**Why:** These protect work and commit hygiene, not an environment.

### Decision 4: Deployment and database commands ask by name and text

**What was decided:** A fixed list of programs asks when the command may reach production.
`orchestrail.productionTarget` adds project-specific text.

**Consequences:** This is a guard against mistakes. Text cannot identify every production target,
so credentials and hosting-service protection remain the main control.

## Verification

`tests/git-rails.sh` holds the scope table, including cases that prove unscoped projects keep
their results.
