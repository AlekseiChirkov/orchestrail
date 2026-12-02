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
journal verifies it, and `text only` means the hook does not check it. A harness without
the hook applies the whole table as text.

The rules check no read-only or unlisted operation. In a registered project the hook still
denies any git or gh command it cannot verify: opaque forms such as `xargs git …`,
`zsh -c '…'`, `git submodule foreach` and `git bisect run`, and commands over its size limit.
It also denies every relevant command while the project registry or the hook runtime is
unusable. The harness capability record lists these and what the hook does not see.


**Backward compatibility.** The Policy column keeps its meaning for every workflow; the
Enforcement column only records the hook's result. A reader that knows only the two-column
table reads the Policy cell as before.
