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
- Text the parser cannot verify passes when every git and gh command in it is known to read,
  comment, review or open a pull request. Everything else is still denied.
- Earlier parts of a command no longer block a later push as a whole. The core follows the
  branch they check out and the configuration, tags or pull request base they change.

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
same repository as `origin`. gh resolves the pull request exactly as the merge would, and the
hook compares the repository in the answer. A failed, slow or missing answer asks. All reads of
one command share three seconds.

**Why:** The command text does not name the base branch.

### Decision 3: Lost work still asks

**What was decided:** Hard reset, clean, tag and bulk pushes, and force pushes or deletion of a
shared branch ask in every project. In a scoped repository, moving, renaming or overwriting a
shared branch locally asks as well. Commit-message rules are unchanged. Staging differs only for a
new file that an earlier part of the same command may create.

**Why:** These protect work and commit hygiene, not an environment.

### Decision 4: Deployment and database commands ask by name and text

**What was decided:** A fixed list of programs asks when the command may reach production.
`orchestrail.productionTarget` adds project-specific text.

**Why:** A program name with a target in its text is the only evidence a hook has. Matching every
program would bring back the prompts this change removes.

**Consequences:** This is a guard against mistakes. Text cannot identify every production target,
so credentials and hosting-service protection remain the main control.

### Decision 5: Allow-lists decide what is harmless

**What was decided:** Unverifiable text, REST writes and GraphQL mutations pass only when they are
on a list of known harmless forms.

**Why:** Review found many ways around a list of risky words. An unknown form must ask or be
denied, not pass.

### Decision 6: Other repositories pay nothing

**What was decided:** The core looks for the setting in the repository's configuration file before
it starts git. Without the setting, results, failure conditions and git reads stay as they were.

## Known limits

Writes to the `orchestrail.*` configuration are not checked. No setting marks a branch as shared
only. A deployment without production text is not recognised, and query text is not read as a
target; deployment commands in a heredoc are not seen. A message file for `git commit -F` that the
same command writes is checked only when the command shows its text (a literal heredoc, `echo`,
`printf` or `tee`); any other text, or a program that may change the file, denies the commit.
Functions and `case` bodies with a git or gh command are denied. gh commands outside the rules,
such as `gh repo delete` or `gh repo sync --force`, are not checked, and neither is
`git worktree add -B <shared branch>`. A script or program that moves branches or opens pull
requests by itself is not followed. The capability record lists the residual risks.

A result that depends on something the command itself may change is not guessed: after a pull
request is opened, reopened, closed or merged, only a merge by number passes; a pushed name that is
no known branch counts as a possible tag after any earlier part, unless it is an ancestor
expression, a commit id or a remote-tracking branch with an explicit destination; a forced push to
a destination that is no known branch keeps the question about a tag; and a missing
path is staged only when its name or the command that makes it shows that it is a file: a
redirection, `tee`, or a copy or move of one file to a path no directory occupies. A program that
runs after the file is written ends that knowledge.

A pull request opened by the same command is merged by branch only when the base it gets and the
base of every pull request already open for that branch are outside production. That base is the
literal `--base`, the recorded merge base of the branch, or the default branch. The clone may record
an outdated default branch, so both its record and the answer from GitHub must be outside production.

A pull that brings a production branch only its own upstream passes, because it adds nothing the
remote branch does not hold; a rebase passes only over commits that no remote has. When the
checked-out branch is unknown, this must hold for every production branch. A later push, merge or
amend is still judged by its own rule.

The repository path of `origin` and `upstream` is no evidence of production, because a project may
simply be named so; the remote name, the server and the configured targets are. For other remotes
on an unknown server the path still counts, and so does the application name on a Dokku server.

A program named only by a quoted variable passes when its literal arguments would be harmless for
git, gh, a shell and a runner alike.

## Verification

`tests/git-rails.sh` holds the scope table, including cases that prove unscoped projects keep
their results.
