---
description: Interpret Git enforcement scope and legacy policy readers.
load: on-demand
---

## Enforcement scope

The Policy column says what an agent may do. The Enforcement column says what the git-rails
hook does when the harness runs it (Claude Code, in a registered project): `hook: deny`
blocks the command, `hook: ask` blocks it until the owner approves that one execution, or
denies it with `owner-approval-unavailable` where no person can be prompted,
`hook: allow with restack journal` lets it through only when the `/restack` recovery
journal verifies it. The `text only` value means the hook does not check the operation.
A harness without the hook applies the whole table as text.

`hook: allow with composite journal` applies only to the deletion in
`contract-git-flow → ## Safety rails`. Verify unchanged command state, canonical task-bound
journals, one accepted attempt, matching direct child tip, ordered merge parents and tree,
and passing checked tip and tree on the direct composite first-parent path at or after
the merge. Refuse protected or checked-out children in any worktree. Missing or ambiguous
evidence preserves the ask or deny. Without hook enforcement, require explicit
owner approval after verification.

The rules check no read-only or unlisted operation. In a registered project the hook still
denies any git or gh command it cannot verify: opaque forms such as `xargs git …`,
`zsh -c '…'`, `git submodule foreach` and `git bisect run`, and commands over its size limit.
It also denies every relevant command while the project registry or the hook runtime is
unusable. The harness capability record lists these and what the hook does not see.


## Production scope

A repository opts in with `git config --local orchestrail.productionBranch <pattern>`, once per
pattern, or with `none` when it has no production branch of its own. Without the setting, with a
blank value or with only a global value, the whole table applies unchanged.

In an opted-in repository the production branches are `prod`, `production`, `release/*`, the
recorded patterns and `orchestrail.protectedBranch`. They replace the protected set. The remote
default branch, `main` and `master` stay shared branches.

| Operation | Hook result |
|---|---|
| Open a pull request, comment or review | allowed |
| Push, merge or rebase outside production | allowed |
| `gh pr merge` or a REST merge, when GitHub reports a base outside production | allowed |
| Merge with a production, unknown or foreign-repository base, or `--admin` | ask |
| Force push, delete or amend the caller's own branch | allowed |
| Force push, delete or amend a shared branch | ask |
| Push, merge or rebase a production branch | ask |
| Deployment, migration or database command that may reach production | ask |
| API write to production or shared refs, protection, environments or secrets | ask |
| `git reset --hard`, `git clean`, bulk and tag pushes | ask |
| Unverifiable command that may publish, merge or discard work | deny |
| Other unverifiable commands, such as read loops | allowed |

Staging and commit-message rows keep their results. A row marked allowed here also lifts the
table's Policy for work the owner asked for. It grants no unrequested merge and changes no workflow
boundary: `/spec-run` still needs `--allow-pr` and never merges.

`orchestrail.productionTarget` records extra text, such as a database host, that identifies
production in a command. Text matching cannot recognise every production target. Keep production
credentials away from the agent and protect production branches on the hosting service.

**Backward compatibility.** The Policy column keeps its meaning for every workflow; the
Enforcement column only records the hook's result. A reader that knows only the two-column
table reads the Policy cell as before.
