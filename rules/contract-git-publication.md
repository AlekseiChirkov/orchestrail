---
description: Publish draft pull requests and retain their original Git history.
load: on-demand
---

## Pull requests

PRs are created only when `--allow-pr` was passed.

In `per-composite`, apply subtask publication rules to permanent units only.
Only composite branches and top-level leaf branches are pushed; child branches are never pushed.
A composite gets one draft pull request whose base is the previous top-level stack branch.
Use the verified base for the first unit. Keep child PR fields at `none`.

```markdown
Stack position 2 of 3 — based on feat/token-schema. Merge that dependency first.

### Token parser
Unit coverage of valid and expired tokens (unit, test: a312b4d).

### Session endpoint
Session creation and denial (integration, test: 9f3ea41).
```

- **Base** = the previous subtask's branch (the stack parent). For T-01, base = `<base>`.
- **State during the run** = draft. A draft PR cannot be merged, which protects the run from
  the stack shifting underneath it while later subtasks are still being built.
- **Promotion to ready** happens once, as a batch, after `/validation` completes for the
  whole task. Every subtask ends the run with a PR ready for review.
- A subtask whose status is `blocked`, or whose `atomic-validation` is `failed`, gets **no
  PR** — and since the stack is sequential, the run stops there anyway.
- **The orchestrator never merges a PR.** Local child integration is separate. No `gh pr merge`, no local merge into `<base>`, ever.
  Merging is the human's action and the human's alone.
  A directly invoked `/deliver-spec` parent can integrate its own verified PR stack through
  `contract-delivery → ## Protected publication` after this child returns.

**PR body** — assembled via `/suggest-pr-description`, then extended with:

1. The subtask's `## Goal` and `## Acceptance Criteria`.
2. Test evidence: the test level, the RED commit sha, and the tests that cover each criterion.
3. Its position in the stack and what it is based on, stated explicitly so a reviewer sees the
   dependency before pressing merge:
   `Stack position 3 of 8 — based on feat/oauth-token-service.`
   `Cannot merge into <base> before feat/oauth-token-schema and feat/oauth-token-service.`
   Name predecessors by branch. Task numbers may accompany the branch names.

The no-attribution rule in `contract-git-commits` applies verbatim to PR titles and bodies: no tool markers, no
"generated with", no model or agent names.

## Recorded state — required for resume and for restack

Each leaf `## Subtask Progress` block carries these fields (canonical definition in
`contract-phases → ## Canonical Status Formats`; protected per
`contract-state-files → ## Protected Sections Contract`):

```
branch:       feat/oauth-token-service
base_branch:  feat/oauth-token-schema
base_commit:  <sha of the branch point, written when the branch is created>
commits:      <full test SHA>, <full implementation SHA>
pr:           https://github.com/OWNER/REPO/pull/142
```

`base_commit` is written at branch-creation time and is **never** recomputed later. It cannot
be derived after the fact: once the parent branch is squash-merged and deleted, the merge base
no longer reflects the true branch point. It is the single input that makes `/restack`
strategy-agnostic — see `restack`.

Append each full SHA to `commits:` as it is created, including shared-branch fix and
metadata commits. SHA-with-summary entries remain readable as archived audit evidence.
Write the canonical GitHub URL in `pr:` or `none` for a local-only delivery. Retain
an external `delivery_heads` entry for the last metadata commit if it contains its
own progress record. Verify the actual hosted head before promotion. All recorded
commits are **pre-merge** hashes. After squash or rebase integration, report them as such.
