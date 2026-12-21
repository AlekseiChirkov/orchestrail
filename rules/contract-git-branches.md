---
description: Check Git preconditions and construct the reviewed branch stack.
load: on-demand
---

# Git Flow Contract

Governs every workflow that creates a branch, writes a commit, or opens a pull request.
Owners: `/spec-run` (builds the stack) and `/restack` (repairs it). No other workflow performs
git write operations.

This rule is about *mechanics and safety rails*. Orchestration roles and the escalation
protocol live in `contract-orchestration`; the test-first cycle lives in `contract-tdd`.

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
  `## Goal`. It never encodes the subtask identifier, the spec number, or the task directory
  name. See `contract-git-commits → ## Commits → ### Pipeline identifiers stay out of the repository`.
- Sanitize to `[a-z0-9./-]`, collapse repeats, strip leading and trailing `-`.

**Collisions.** If two subtasks would produce the same slug, extend each with the part of its
Goal that distinguishes it (`feat/oauth-token-schema` and `feat/oauth-token-rotation`), not
with a numeric suffix that mirrors execution order.

**Stack order is not encoded in the branch name.** It lives in `plan.md`, in each subtask's
`base_branch:` field, and in the stack-position line of every pull request. Naming branches
after features rather than after their position is what keeps the repository readable to
someone who has never seen this pipeline.

**Consequence to state plainly, never hide:** because branch N contains branches 1…N-1, a PR
cannot be merged into `<base>` without its predecessors. The human chooses the merge
*strategy* (merge commit / rebase / squash) and *when* to merge; the dependency order is
fixed by the code itself. Any deviation is recoverable with `/restack`.
