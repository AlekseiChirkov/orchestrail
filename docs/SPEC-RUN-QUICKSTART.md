# `/spec-run` — quickstart

One spec → stacked branches → review-ready pull requests, run by context-bounded sub-agents.
Full contracts: `rules/contract-orchestration.md` (roles, escalation) and `rules/contract-git-flow.md` (branches,
commits, safety rails). This page is the operating procedure only.

Use it when a task is big enough that one session would run out of context. For a small change,
use the quick tier instead (`rules/contract-quick-flow.md`).

---

## Before you start

| Check | How |
|---|---|
| Clean working tree (tracked files) | `git status` — untracked files are permitted |
| Repository-owned `.ai/` policy | Inspect `git ls-files .ai` and repository instructions; tracked knowledge and state are accepted |
| Local consumer state stays local | Keep untracked `.ai/` excluded from commits unless the user explicitly authorizes tracking it |
| `test:` command is filled in | `.ai/context/runbook.md → ## Commands` — the TDD step stops without it |
| Spec exists | `.ai/specs/<NN>-<slug>.md`, H1 title required, `## Acceptance Criteria` strongly recommended |
| Only for `--allow-pr` | remote `origin` exists and `gh auth status` succeeds |

A spec covers one repository, or — in a **multi-repository project** — several git
repositories that share one knowledge base. See below.

### Multi-repository projects

Use this when the project root holds the shared `.ai/` (spec, task state) but is **not** a
git repository, and the code lives in git repositories directly under it:

```
project/            ← not a git repository; holds .ai/specs/05-user-dashboard.md
├── .ai/
├── backend/        ← git repository, base branch dev
└── frontend/       ← git repository, base branch dev
```

Declare every participating repository and its local base branch, from the project root:

```bash
/spec-run .ai/specs/05-user-dashboard.md --repo backend=dev --repo frontend=dev --dry-run
/spec-run .ai/specs/05-user-dashboard.md --repo backend=dev --repo frontend=dev
```

- Only the named repositories take part; other nested repositories are listed as ignored.
- The preflight runs in each repository (clean tracked tree, no unfinished merge or rebase,
  local base branch, no branch collision; with `--allow-pr` also `origin` and
  `gh auth status`). Any failure stops before the first branch and names the repository.
- One plan and one shared order; every leaf belongs to one repository (`Repo` column and
  `working_dir:`). Work that touches both is split into one leaf per repository, the
  consumer depending on the producer.
- One stack per repository: its first leaf branches from that repository's base branch,
  each later leaf from the previous reviewed leaf of the same repository.
- A cross-repository dependency is recorded in `plan.md`, in `state.md → ## Repositories`
  and in the PR body. It is a merge and deployment order — the repositories share no git
  history, and no PR is based on another repository's branch.
- The set is recorded in the task state, so a resume may omit the `--repo` flags. Each
  recorded branch is checked against its own repository; a missing branch or an unexpected
  tip stops for you to resolve.
- The read-only facts come from `scripts/repo-set.py` (`mode`, `preflight`, `route`,
  `reconcile`); run `python3 scripts/check-repo-set.py` in the source checkout to test it.

---

## Run it

```bash
/spec-run .ai/specs/01-add-oauth.md --dry-run     # print preflight + branch stack, change nothing
/spec-run .ai/specs/01-add-oauth.md               # full run, everything stays local
/spec-run .ai/specs/01-add-oauth.md --allow-pr    # also push branches and open draft PRs
```

Start with `--dry-run` on a repository you have not used it in before: it prints the preflight
result and the stack it would build, and creates nothing.

Without `--allow-pr`, no `git push` and no `gh` command runs at any point.

---

## What it does, in order

| Step | What happens |
|---|---|
| 0 | Preflight; if the task directory exists, work out the resume point and reconcile recorded branches against the actual repository |
| 1 | Discovery (`discovery-analyze` → `discovery-decompose` → `discovery-design` → `discovery-finalize`), autonomous. The Arbiter is spawned here and kept alive for the whole run. **→ the batch gate, see below** |
| 2 | `/discovery-select-model` in bulk mode recommends from the local catalog and updates optional `Model (Claude)` / `Model (Codex)` columns in `plan.md` |
| 3 | Resolve execution order and print the branch stack before touching anything |
| 4 | For each leaf, cut the branch → Implementer writes RED tests → **orchestrator commits `test:`** → same agent implements GREEN → orchestrator commits `feat:` → a **separate** Validator reviews → integrate temporary children locally or prepare a permanent draft PR with `--allow-pr` |
| 5 | Task-level validation on the stack tip (`/validation`) |
| 6 | Fix-tasks, if the review produced any — grouped into shared or dedicated branches |
| 7 | Verified permanent draft PRs promoted to ready for review, in stack order |
| 8 | Final report: branches, commits, tests, PRs, merge order |

Execution is strictly sequential — one subtask at a time. Sub-agents exist to bound context,
not to parallelise.

Leaf plan models govern Implementers, including recreation. Before requesting their
model, resolve the active provider's cell using fresh support and permission evidence.
Legacy `Model` and missing columns remain supported; an empty present provider cell
means session default. The Arbiter starts before model selection, and independent
Validators use session-default role workers without inheriting the implementation model.

When overrides are unavailable, spawn a fresh default worker only for missing/empty
model intent or an explicitly authorized independently suitable fallback matching its
verified default. Never convert an unsupported explicit request into an unverified
default. With no explicit model request, unknown default identity/support allows an
ordinary default worker without claiming selection. Check current worker capabilities,
permissions and restrictions for every role. If worker spawning is unavailable, stop;
never implement inline in the Orchestrator.

Display requested, resolved and actual identities; actual stays unknown until a separate
matching current execution receipt is available. Missing helper/Python/catalog or
guide/schema/rubric evidence preserves the session and plan and cannot waive explicit
request eligibility. Installed skills use the canonical guidance preflight and
`$SOURCE_ROOT/docs/MODEL-CATALOG.md` from the configured or verified source root, the same
root as the helper; never infer that root from CWD. See [MODEL-CATALOG.md](MODEL-CATALOG.md)
in the source checkout for dependency checks, explicit `--refresh`, rollback and examples.

---

## The one planned stop

After Discovery, `/spec-run` presents **`## Open Questions (batch)`** — the ambiguities no
agent may resolve, because the answer is product intent that is not in the spec, the codebase,
or the principles. Each comes with 2–3 options and the Arbiter's recommendation.

Answer them, and the run continues unattended.

This gate is deliberately placed **before the first branch is created**: at that point an
answer that changes the design costs one re-run of decomposition, while the same answer during
Execution would invalidate every branch already stacked on top of the wrong assumption.

---

## Everything else that can stop it

Not planned stops — each means something needs your decision:

- A violated invariant or an Off-limits breach (`/validation-contract` critical-failure gate).
- `atomic-tests: failed` — RED was never established.
- A validator verdict of NEEDS WORK: the subtask does not close and the run stops there,
  because nothing above it can be built on a failing base.
- A composite-promotion tripwire.
- Any `## Guard` that would overwrite existing artifacts.
- A preflight or git-rail violation.
- A class-B question discovered during Execution (Discovery missed it) — branches and commits
  are left intact, and the question is recorded.

---

## What you get

Fresh single-repository runs use `per-composite`. For example, if the parser and
formatter belong to `feat/money-amounts`, the root merges `feat/money-amounts--parse`
locally before starting `feat/money-amounts--format` from the new tip. The composite
receives one independent review and, with `--allow-pr`, one PR. Temporary branches
stay local. Legacy branched tasks, multi-repository tasks and fresh tasks where
grouping would introduce a cycle use `per-leaf`.

Each permanent branch starts at the previous reviewed tip:

```
main
└── feat/oauth-token-schema      PR #141 ready
    └── feat/oauth-token-service PR #142 ready
        └── feat/oauth-login-route  PR #143 ready
```

Each testable leaf normally adds at least two commits, `test:` with the failing tests, then `feat:` with the
implementation. The separate RED commit is the reviewable evidence that the tests came first.
When the test-level gate returned `none`, there is one implementation commit and the
justification lives in `state.md`.

Task numbers are optional in branch names, commits and pull requests.
For example, `feat/019-token-refresh` and `fix(T-04b): handle expired tokens` are valid.
Keep internal paths, ADR references and tool attribution out of Git metadata.
The mapping in `state.md` follows repository tracking policy.
Stage explicit paths, including intentional tracked knowledge updates when applicable.

---

## Merging, and `/restack`

**You merge the pull requests.** The orchestrator never pushes to the base
branch and never force-pushes outside `/restack`. Local cleanup of an accepted child
requires the verified journal and a matching ref. Text-only enforcement requires
owner approval. A retained child branch remains outside the delivery stack.

Because branch N contains branches 1…N-1, merge them bottom-up. Any strategy is fine —
merge commit, rebase, or squash. After a rebase or squash merge, replay what is left:

```bash
/restack .ai/tasks/todo/001-add-oauth/              # local only
/restack .ai/tasks/todo/001-add-oauth/ --allow-pr   # and update the open PRs
```

In a multi-repository project, merge each repository's stack bottom-up in the integration
order of the final report (a producer change before the changes that consume it), and
restack one repository at a time: `/restack <task-directory> --repo backend`.

`/restack` works with any strategy because each branch's `base_commit` was recorded when the
branch was created and is never recomputed. On a conflict it stops and hands the rebase to you —
a conflict is a content decision, not a mechanical one.

Commit hashes in the final report are pre-merge and will not survive a squash or rebase merge.

---

## If it is interrupted

Re-run the same command with the same flags:

```bash
/spec-run .ai/specs/01-add-oauth.md --allow-pr
```

Step 0 checks permanent branches and reconciles the current attempt against the
journal. An accepted child may already have lost its temporary ref. Keep the
journal and both branches on a failed check. A failed post-merge command leaves
the merge in place. After fixing the cause and committing the cleared blocker,
resume to rerun the checks. A merge conflict instead aborts the merge. Commit
the clearance on the composite and merge its tip into the child to resolve the
conflict before resuming child validation. If a tracked record was interrupted,
inspect the reported dirty paths and checkpoint. Restore the proven checkpoint
or attest the exact metadata-only commit and paths. Unrelated changes block resume.

After `/restack` linearizes a composite, retain child records as historical evidence.
A completed local-only replay cannot authorize publication. Trying to publish
with its receipt alone stops with `replay-publication-not-authorized`.

For a replay started with `--allow-pr` that stops at `replay-verification-required`,
keep its journal. Resume `/spec-run` and confirm review of the replayed base and tip.
After review passes, resume `/restack --allow-pr` for that pending replay.
A ready PR requiring a base change blocks publication.

---

## Where to look while it runs

Everything is in the task-level `state.md → ## Subtask Progress`:

```
T-02 | token service | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  branch:       feat/oauth-token-service
  base_branch:  feat/oauth-token-schema
  base_commit:  <sha of the branch point>
  commits:      <sha> test: cover token refresh rules, <sha> feat: add token refresh service
  pr:           #142 draft
```

`base_commit` is the one field that cannot be recovered after a squash merge — never remove it.
`notes:` lines beginning with `tdd:` and `arbiter:` are the audit trail: test level, `none`
justifications, test amendments, and every class-A resolution with its cited source.

## Close the task after integration

After the owner merges the delivered branches into their intended integration bases, run:

```text
/finalization .ai/tasks/todo/001-add-oauth/ --dry-run
/finalization .ai/tasks/todo/001-add-oauth/
```

The separate phase verifies original commit/PR evidence for every recorded repository,
returns explicit checkout/refresh and cleanup commands, preserves self-contained recovery
packs, reconciles current knowledge and archives without overwrite. Ordinary invocation
authorizes mandatory proven task cleanup, without another cleanup approval. A refused
normal deletion remains incomplete. There are no additional public flags or child commands.

Dry-run writes no files, Git data or telemetry. Repeat the same command after interruption;
the stable journal resolves old task/spec paths and preserves failed and recovered attempts.
Only an eligible whole spec moves; future phases and unfinished product scope stay active.
An independent post-archive audit verifies current references and protected state. Deployment
remains separate and unverified without dated revision/environment evidence. This phase
never commits untracked umbrella state or publishes metadata. `/spec-run` still stops at
review-ready delivery and only suggests finalization. Helper schemas and recovery details:
[repository scripts](../scripts/README.md#post-merge-finalization).

## Checkpoint helper and recovery

For a single-repository run, set `ORCHESTRAIL_HOME` to the source checkout before launching
the harness. `ORCHESTRAIL_CONTROLLER_STEP=on` enables the helper probe; an unset or empty
value does the same. The helper requires Python 3.11+, Git and a successful `version` probe.
Set `ORCHESTRAIL_CONTROLLER_STEP=off` to use the manual route. Multi-repository runs use
manual handling without a probe; a later helper exit 3 also switches the remainder of a
single-repository run to that route.

The orchestrator retains write-once evidence under `<task>/checkpoints/`: attempts, reports,
messages, proposals and receipts. Keep this journal when disabling the helper. Project setup
ignores its working and archived location and the private checkpoint subtree of the
finalization recovery snapshot, including in projects that track other knowledge files.
Finalization preserves these files byte-for-byte, including historical report links.

After interruption, repeat the original command with the same flags:

```text
/spec-run <spec-path>
```

The helper route runs `reconcile` before further effects and follows its recovery action.
It recognizes an already verified commit without repeating it. Manual recovery inspects
saved attempts, reports and receipts and applies only unfinished effects. Preserve existing
evidence and resolve a reported checkpoint stop before continuing. Details and both ignore
patterns are in the [operating manual](USAGE.md#deterministic-checkpoints).

No token, cost or time saving of the helper route has been measured; comparisons belong to
spec 012 and its [Golden Runs procedure](GOLDEN-RUNS.md).

## Optional sequential repair

Add `--repair-policy bounded-local` to `/spec-run` to let a fresh Implementer run `/atomic-execution-repair` after a sequential leaf receives NEEDS WORK. Without the flag the run stops as usual. By default one local attempt is available. Only an explicit owner policy in `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/repair-policy.json` can authorize escalation. Independent validation must accept the change before dependent work can continue.

Use `ORCHESTRAIL_REPAIR_POLICY=off` to disable new attempts. Resume unfinished work with the original policy and preserve the ledger and private evidence. For tracked knowledge ignore `.ai/tasks/*/*/repairs/`. Use `--dry-run` to inspect the policy without opening an episode.

No quality, token, cost or time effect of the repair policy has been measured. Comparison belongs to spec 012.
