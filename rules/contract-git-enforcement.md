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

The rules check no read-only or unlisted operation. In a registered project without a
production scope the hook still denies any git or gh command it cannot verify: opaque forms such as
`xargs git …`, `zsh -c '…'`, `git submodule foreach` and `git bisect run`, and commands over its size limit.
It also denies every relevant command while the project registry or the hook runtime is
unusable. The harness capability record lists these and what the hook does not see.

**Backward compatibility.** The Policy column keeps its meaning for every workflow; the
Enforcement column only records the hook's result. A reader that knows only the two-column
table reads the Policy cell as before.

## Production scope

A repository opts in with `git config --local orchestrail.productionBranch <pattern>`, once per
pattern, or `none` without an own production branch. Without the setting, or with a global,
blank or malformed value, the whole table applies unchanged.

Production branches are `prod`, `production`, `release/*`, the recorded patterns and
`orchestrail.protectedBranch`; they replace the protected set. `main`, `master` and the default
branch of the pushed remote stay shared. Local operations count every remote. While `origin` has
no known default branch, every branch is shared.

| Operation | Hook result |
|---|---|
| Pull request creation, edit, comment or review; issues, labels | allowed |
| Push, merge or rebase outside production; pull from the own upstream | allowed |
| `gh pr merge` or REST merge, when GitHub reports a base outside production | allowed |
| Merge with a production, unknown or foreign base, or `--admin` | ask |
| Force push, delete or amend the caller's own branch | allowed |
| Force push, delete or amend a shared branch | ask |
| Move, rename or overwrite a shared or production branch locally | ask |
| Push, merge or rebase a production branch | ask |
| Deployment or database command, or push remote, that names production | ask |
| REST write of a new branch, own branch ref or file outside production | allowed |
| Other REST writes and GraphQL mutations | ask |
| `git reset --hard`, `git clean`, bulk and tag pushes | ask |
| Unverifiable text whose visible commands are harmless | allowed |
| Other unverifiable git or gh text | deny |

Staging and commit-message rows keep their results, except that a path or message file
passes when earlier parts visibly write it. Dynamic arguments of staging, commit, push
and forced commands stay denied, except the current branch name as a push source. Later parts
are judged by the branch earlier parts check out; after an earlier change of remotes,
configuration, tags or a pull request base, dependent decisions ask or deny.

An allowed row also lifts the table's Policy for requested work, never for an unrequested
merge: `/spec-run` still needs `--allow-pr` and never merges.

`railway` also asks without a literal environment. `orchestrail.productionTarget` adds
text, such as a host. Text matching misses some targets; also restrict
production credentials and protect production branches on the hosting service.

Never infer a rewrite or cleanup lease from a parallel manifest. Require `contract-parallel-integration → ## History proof` before journaled branch operations. Retain every applicable rail.
