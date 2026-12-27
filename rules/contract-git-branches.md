---
description: Check Git preconditions and construct the reviewed branch stack.
load: on-demand
---

# Git Flow Contract

Apply to every branch, commit and PR. Only `/spec-run` and `/restack` perform stack writes.

## Preflight (mandatory, before any branch is created)

Refuse to start unless **all** of these hold. Report which check failed and stop — never
proceed on a partial pass.

1. `WORK_DIR` is a git repository (`git rev-parse --git-dir` succeeds).
2. The working tree is clean — no staged, unstaged, or conflicted **tracked** changes.
   Untracked files are permitted. A verified delivery child applies its reviewed-draft admission
   or exact interrupted-write evidence under `contract-delivery → ## Child handoffs` before
   deciding this check. Every unrelated change still blocks preflight. See `/spec-run`
   Step 0 for verified stopped composites.
3. **Respect repository-owned `.ai/` tracking policy.** Inspect `git ls-files .ai` and
   repository instructions. Tracked knowledge and state are accepted; their presence is
   not a preflight failure. Keep untracked consumer state excluded from commits unless
   the user explicitly authorizes tracking it. Never require removing tracked knowledge
   or changing the repository's ignore policy to start a run.
4. The base branch exists and is checked out or resolvable.
5. No existing branch collides with a branch this run would create — unless this is a resume
   (the branch is recorded in `state.md → branch:` for that T-XX).
6. **`--allow-pr` only:** a remote named `origin` exists, and `gh auth status` succeeds.
   Without the flag, neither `git push` nor any `gh` command is executed at any point.
   For a verified delivery child, use the permitted GitHub route in place of CLI authentication
   when it supplies the required repository-bound actions and evidence reads.

In a multi-repository run (`contract-git-repositories → ## Multi-repository runs`) every check above applies to each
participating repository separately; `WORK_DIR` is that repository. A single-repository run
is unchanged.

## Branch model — the stack

For `per-composite`, apply the stack rules to permanent units only. The root owns each
temporary `<composite-branch>--<child-slug>` in its worktree. Use the naming rules below
for each slug independently, preserving the double separator. Cut each child from its
recorded composite tip, integrate by a two-parent `--no-ff` merge with the composite
first and child second, and never publish the temporary branch. Require the recorded
tips and clean checkout before integration. Keep both branches on a failed check.
For `per-leaf`, retain the ordinary subtask stack.

Subtask branches chain off one another in dependency order. This is a hard requirement, not a
default.

```
<base>                              (repository default branch)
└── feat/oauth-token-schema         ← branched from <base>
    └── feat/oauth-token-service    ← branched from feat/oauth-token-schema
        └── feat/oauth-login-route  ← branched from feat/oauth-token-service
```

The verified delivery parent can supply an explicit single-repository base
under `contract-delivery → ## Child handoffs`.

- Branch N is created from the **tip of branch N-1** after N-1 reaches `reviewed`, never from
  `<base>` and never from an unvalidated tip.
- The tip of the stack is the integration point: it holds the whole task. Task-level
  validation (`/validation-contract`, `/validation-review`) runs there.
- No separate integration branch exists — the stack tip is it.
- Independent subtasks still stack. Execution is strictly sequential, so a dependency-free
  subtask gains nothing from branching off `<base>`, and stacking keeps one linear review order.

**Naming:** `<type>/<feature-slug>`.

- `<type>` is the change type — `feat`, `fix`, `refactor`, `perf`, `docs`, `chore` — chosen to
  match what the branch actually delivers.
- `<feature-slug>` names that deliverable in **domain language**, derived from the subtask's
  `## Goal`. Task, subtask and spec numbers are optional. Examples include
  `feat/019-token-refresh`, `fix/T-04b-token-expiry` and `feat/token-cache`.
- Sanitize the domain words to `[a-z0-9./-]`, collapse repeats and strip leading
  and trailing `-`. Preserve the case of an optional work-item key.
  See `contract-git-commits → ## Commits → ### Task numbers and internal references`.

**Collisions.** Distinguish branches with a task number or a more specific goal.

Keep order in `plan.md`, `base_branch:` and each PR’s stack position.

Explain that branch N contains all predecessors and cannot be merged into `<base>` before them. The owner chooses timing and strategy. Any deviation is recoverable with `/restack`.

Only for qualified journaled stacks use `contract-parallel-integration → ## Integration` for original candidate history and repository-local materialization. The root alone owns private checkpoints, merges and ref CAS.
