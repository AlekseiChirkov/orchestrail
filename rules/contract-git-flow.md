---
description: Safety.
load: always
---

## Commits

`contract-git-commits`.

## Safety rails

Enforcement values for the safety rails: `hook: deny` | `hook: ask` | `hook: allow with restack journal` | `hook: allow with composite journal` | `text only`.

Protected branches for the safety rails: the target remote's default branch, `main`, `master`, `release/*`, `git config orchestrail.protectedBranch` patterns. `*` matches `/`. Local: `origin` or fixed/configured names. Unknown default: a rule that needs the protected set denies with `default-branch-unknown`; use `git remote set-head <remote> --auto`.

| Operation | Policy | Enforcement |
|---|---|---|
| `git push` to a subtask branch | `--allow-pr` | `text only` |
| `git push` to any protected branch (protected set above); a non-forced dry run (`--dry-run` or `-n`) is allowed | **Forbidden, always** | `hook: ask` |
| `git push` to an unprotected `<base>` | **Forbidden, always** | `text only` |
| `git push --force`; a dry run (`--dry-run` or `-n`) of any forced push is allowed | **Forbidden** | `hook: ask` |
| `git push --force-with-lease=refs/heads/<b>:<sha> origin <b>`, the restack journal verifies for every destination | `/restack`, `--allow-pr` | `hook: allow with restack journal` |
| Lease the restack journal does not verify, `+` refspec, `--force-if-includes` without verified lease | **Forbidden** | `hook: ask` |
| Bulk/tag/delete push: `--all`, `--mirror`, `--tags`, `--follow-tags`, `--delete`, `:<branch>` | Owner approval | `hook: ask` |
| Unresolved push remote/destination/default | **Forbidden** | `hook: deny` |
| `git update-ref -d refs/heads/<child> <full-sha>` | `/spec-run` verified child | `hook: allow with composite journal` |
| Branch deletion (otherwise forbidden): `git branch -d`/`-D`, `git update-ref -d`; gh: harness capability record | **owner approval required unless verified child cleanup or Finalization applies** | `hook: ask` |
| `gh pr merge`, `gh api` merge endpoints | **Forbidden** except `/deliver-spec` REST | `hook: ask` |
| `git add -A`/`.`/`--all`, `git commit -a` | **Forbidden**; explicit paths | `hook: deny` |
| Directory/glob/pathspec-magic/missing-path/interactive staging | **Forbidden** | `hook: deny` |
| `git add -f` | Owner approval | `hook: ask` |
| `Co-Authored-By:`, decision identifier, unreadable message | **Forbidden**; `-m`/`-F <file>` | `hook: deny` |
| git/gh governed by a row of this table: `GIT_*` assignments, git aliases, unsupported globals, dynamic arguments | **Forbidden**; literals | `hook: deny` |
| `git rebase` outside `/restack` | **Forbidden** | `hook: ask` |
| `git rebase --onto <new-sha> <old-sha> <branch>`; journal's next branch | `/restack` | `hook: allow with restack journal` |
| `git reset --hard`, `git clean -xfd` | **Forbidden** | `hook: ask` |
| protected branch (protected set) move/rename/copy/overwrite: `branch -f`/`-m`/`-c`, `checkout -B`, `switch -C`, `update-ref` | Owner approval | `hook: ask` |
| `git merge` or `git pull` into a protected branch (protected set), except `git pull --ff-only` from the configured upstream | **Forbidden** | `hook: ask` |
| `git commit --amend` of a commit already pushed in an open PR | `/restack` | `hook: ask` |
| Other local rewrites of a pushed branch: `git reset --soft`/`--mixed`/`--keep`/`--merge` on any branch, protected ones included; unprotected `git branch -f <b> <rev>`, `git checkout -B <b> <rev>`, `switch -C`, `update-ref`, `git pull --rebase` | Only inside `/restack`; gated forced push | `text only` |
| PRs/attribution | `--allow-pr`; no attribution | `text only` |

The rules check no read-only or unlisted operation; the hook still denies any git or gh command it cannot verify and relevant commands while the project registry or the hook runtime is unusable (harness capability record).
`contract-git-enforcement → ## Enforcement scope`; when `git config --local orchestrail.productionBranch` is set, its `## Production scope` overrides this table.

### Owner approval protocol

Hook asks, or denies it with `owner-approval-unavailable` where no person can be prompted.
A `hook: ask` row grants no right. Before each command explain in chat: the exact command, which rail it crosses, why it is needed, what can be lost, and how to undo it.
Approval covers that one execution only. A rejection is final for that operation:
stop and report; do not retry or rephrase the command.
On `owner-approval-unavailable`, stop; give the owner the explanation and the exact command.
Owner: (`! <command>`) or gives other instructions.
Never wrap or rephrase a denied command to evade the check.
Fix denials first.

## Finalization Git ownership

`contract-git-finalization`.
