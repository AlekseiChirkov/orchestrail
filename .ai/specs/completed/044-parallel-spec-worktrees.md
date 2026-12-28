# Parallel work on different specifications in separate worktrees

> **Status on 2026-12-27.** Integrated in #460 at `6f729370`.
> Workspace isolation is integrated. Task validation, finalization and the separately approved rollout remain open.

## Source

- Owner request, 2026-12-25, translated from Russian: allow parallel work on different
  specifications in one repository. Each specification runs in its own Git worktree. The long
  lock on the whole shared `.git` directory must disappear and be replaced by three narrow
  locks: on the worktree, on the specification, and a short one for the merge. An unfinished
  operation of one delivery must not block the development of others. A moved base branch is a
  normal situation. Two runs must not silently take one specification number or overwrite each
  other's records. Secrets and `.env` are not copied without an owner decision. Only a worktree
  created by the run is removed, after a confirmed merge, without `--force`. Existing delivery
  records stay readable and resumable. Old and new versions must never both believe they own one
  repository. git-rails, base branch protection, the force-push ban, the exact pull request head
  check, subtask order inside one specification, test-first development, independent review and
  recovery must not be weakened.
- Owner decisions, 2026-12-25, in the same conversation: see `## Decisions`.
- Reported incident: the delivery of specification 061 in a consumer project blocked the commit
  of one document in a separate worktree for more than three hours.

## Context & Problem

`WriterLease` takes one exclusive non-blocking `flock` on
`<git-common-dir>/orchestrail-delivery/lock` (`scripts/delivery_state.py:644`,
`scripts/delivery_state.py:663`). Every linked worktree shares that directory, and a delivery
session holds the lock until it ends. `rules/contract-phase-control.md:18` requires each workflow
that changes a Git project to hold it, so all other writers in the repository wait or stop. The
lock is cooperative: neither Git nor git-rails checks it.

Further facts found in the code:

- An unresolved intent of any other delivery refuses a new session even after its process has
  died (`scripts/delivery_state.py:677`, `scripts/delivery_state.py:708`).
- `bind` requires the local base branch to equal the origin tip
  (`scripts/delivery_state.py:256`) and the checkout to start at that tip
  (`scripts/delivery_state.py:263`). A run therefore depends on the owner's checkout.
- Finalization plans `git switch <base>` and `git pull --ff-only`
  (`scripts/finalization_evidence.py:2802`, `scripts/finalization_evidence.py:2807`). Git refuses
  the switch while another worktree has the base branch checked out. The hook accepts a
  Finalization deletion only when the current branch is the base branch, its local tip is the
  integration tip, and the journal root is the registered project or the parent of the repository
  (`hooks/git_rails.py:3816`, `hooks/git_rails.py:3873`). It also evaluates every receipt in the
  shared directory and refuses all deletions when one names another repository path
  (`hooks/git_rails.py:3810`, `hooks/git_rails.py:3964`). Receipts stay there after Finalization.
- Draft writes require the shared `origin/<base>` reference to stay at the starting tip
  (`scripts/delivery_controller.py:71`, `scripts/delivery_controller.py:73`), so any fetch after another run's merge stops a draft.
- A closure must start from a `HEAD` equal to the base and a matching knowledge baseline
  (`scripts/delivery_closure.py:142`), so a completed Finalization cannot be repeated on a newer
  base.
- `plan_merge` refuses any path overlap between the target advance and the reviewed changes
  (`scripts/delivery_git.py:203`). The shared knowledge files are written by the finalizing steps
  of every task (`workflows/discovery-finalize.md:141`, `workflows/execution-finalize.md:88`,
  `workflows/validation-finalize.md:71`), so two specifications in progress overlap there.
- git-rails governs a directory inside a registered root (`hooks/git_rails.py:373`). A linked
  worktree outside it is governed only when the repository records a production scope
  (`hooks/git_rails.py:4624`).
- The CodeGraph cache takes the same exclusive lock and verifies a borrowed one by exclusivity
  (`scripts/codegraph_cache.py:133`, `scripts/codegraph_cache.py:153`).
- Specification and bugfix numbers are the next unused prefix in the current checkout
  (`workflows/spec-draft.md:57`, `workflows/bugfix.md:74`). Parallel checkouts can choose the
  same number.
- One unusable restack journal makes every replay in the repository ask the owner, and one
  unusable composite journal rejects every child cleanup (`workflows/restack.md:66`,
  `hooks/git_rails.py:3573`).

The consequence is that independent specifications in one repository run one after another, and
removing the lock alone would only move the stop to the merge or to Finalization.

## Goal

Let several runs develop, review and deliver different specifications in one repository at the
same time, each in its own worktree, while merges into one base branch happen one at a time on
freshly verified state, no run changes the owner's main checkout, and every existing safety,
review and recovery guarantee stays in force.

## Scope

- Worktree provisioning, adoption, resumption and cleanup for one specification.
- Worktree, specification and integration locks, a short allocation lock and the compatibility
  gate, with their diagnostics.
- Overlap rules for unresolved deliveries.
- Re-planning of an integration after the base branch moved.
- Finalization and closure from a worktree against `origin/<base>`.
- Deferred updates of shared knowledge files.
- Number reservation for specifications, decision records and bugfix tasks.
- Per-worktree scoping of restack, composite and Finalization hook records.
- The CodeGraph cache, deployment check, workflows, rules and operating documentation that
  depend on the current lease.

## Out of Scope

- Parallel subtasks inside one specification, parallel Discovery and worker scheduling
  (specification 027).
- Worktrees for multi-repository runs. They keep running in place under the new locks.
- Coordination between different clones or machines beyond the checks before a merge.
- Automatic resolution of content conflicts in product files.
- Copying secrets or other untracked files into a worktree.
- Removing the compatibility gate.
- Stopping other processes or deleting their lock files.

## Actors & Roles

- **Owner** starts runs, resolves conflicts, authorizes recovery, approves deployment and places
  secrets in a worktree when needed.
- **Run** is one owner invocation of a workflow that writes for one specification. It owns the
  worktree it created and its delivery record.
- **Session** is the `scripts/delivery-session.py` process that holds the locks of a run.
- **Standalone writer** is a workflow without a specification that writes in one checkout.

## Terminology

| Term | Meaning |
|---|---|
| Main checkout | The primary working tree of the repository, whose Git directory is the common directory. |
| Spec worktree | The linked worktree that holds all writes of one run. |
| Home branch | `spec/<spec-stem>`, the unpublished branch on which a spec worktree starts and on which Finalization runs. |
| Spec stem | The specification file name without `.md`. |
| Spec identity | The original repository-relative specification path. The `completed/` alias resolves to it. |
| Worktree lock, spec lock, integration lock | Exclusive kernel locks for one worktree, one spec identity, and one origin and base branch. |
| Allocation lock | A short exclusive lock for creating a worktree, reserving a number and editing the exclude file. |
| Compatibility gate | The existing `orchestrail-delivery/lock` file. New sessions hold it shared, earlier versions hold it exclusively. |
| Shared knowledge file | `.ai/memory/state.md`, `.ai/memory/progress.md`, `.ai/memory/architecture.md`, `.ai/project_state.md`, `.ai/adr/index.md` or `.ai/specs/README.md`. |
| Pinned integration tip | The base commit that contains the merged stack and on which one Finalization runs. |
| Link file | A file whose task or specification links archival relocates: `.ai/memory/state.md`, `.ai/memory/architecture.md`, `.ai/specs/README.md`, `.ai/specs/00-remaining-scope-index.md`, `.ai/README.md` or the identity ledger. |
| Rendering | Applying knowledge deltas to the shared knowledge files of a given commit and then the existing link relocation to its link files. A review of a replacement covers the file between these two steps. The result depends only on that commit, the deltas, their reviewed replacements and the recorded old and new task and specification paths. |
| Spec-owned closure path | A closure path that is neither a shared knowledge file nor a link file, such as the archived task and specification. |
| Knowledge delta | The recorded change to a shared knowledge file that a run applies at closure. |

"Lease" remains the name of the earlier single lock and is not used for the new locks.

## Requirements

### Worktree

- **REQ-01** WHEN a workflow starts a new run for one specification in a single-repository
  project, THE SYSTEM SHALL fetch the base branch from origin and create the spec worktree
  `<main checkout>/.worktrees/<spec-stem>` on the home branch at the fetched tip.
- **REQ-02** WHEN a run starts in a linked worktree that satisfies the adoption conditions in
  C-2, THE SYSTEM SHALL use that worktree on the home branch and record that the run did not
  create it.
- **REQ-03** WHEN a run resumes, THE SYSTEM SHALL use the checkout recorded for its
  specification.
- **REQ-04** IF the recorded checkout is missing or the target path or home branch exists without
  a matching record, THEN THE SYSTEM SHALL stop before any write and name the path or branch.
- **REQ-05** WHILE a run works in a spec worktree, THE SYSTEM SHALL leave the branch, index and
  files of the main checkout unchanged.
- **REQ-06** WHEN the first spec worktree is created, THE SYSTEM SHALL add `/.worktrees/` to
  `<git-common-dir>/info/exclude` once and preserve its other content.
- **REQ-07** IF the base tree tracks a path under `.worktrees/`, THEN THE SYSTEM SHALL stop before
  creating a worktree.
- **REQ-08** WHERE the owner passes `--in-place`, or the project is a multi-repository project,
  THE SYSTEM SHALL run in the current checkouts under the same locks without creating a worktree.
- **REQ-09** IF `.ai/` is not tracked on the base branch and `--in-place` is absent, THEN THE
  SYSTEM SHALL stop with `knowledge-untracked` and name `--in-place`.
- **REQ-10** WHEN the requested specification is absent from the current checkout, THE SYSTEM
  SHALL resolve it in the spec worktree with the same spec stem.
- **REQ-11** WHEN a run verifies its base, THE SYSTEM SHALL compare the live origin tip with
  `refs/remotes/origin/<base>` and require no particular state of the local base branch.

- **REQ-56** WHEN the owner authorizes the re-creation of a missing recorded checkout by naming its
  path, THE SYSTEM SHALL create the worktree again at that path as defined in C-2.
- **REQ-57** WHEN a delivery starts in a spec worktree that has no delivery record and is behind the
  live base, THE SYSTEM SHALL fast-forward the home branch if the conditions in C-2 hold.

### Locks

- **REQ-12** WHILE a session is open, THE SYSTEM SHALL hold the compatibility gate in shared mode.
- **REQ-13** WHILE a session is open, THE SYSTEM SHALL hold the worktree lock of every checkout it
  writes to.
- **REQ-14** WHILE a session serves a specification, THE SYSTEM SHALL hold its spec lock.
- **REQ-15** WHEN a run is ready to merge, THE SYSTEM SHALL acquire the integration lock before
  the final fresh read of the pull request and target.
- **REQ-16** THE SYSTEM SHALL send a merge request only while it holds the integration lock.
- **REQ-17** WHEN no provider effect is pending and the run confirms a result, waits for a check,
  runs a candidate check or stops, THE SYSTEM SHALL release the integration lock. WHILE a candidate
  check that this session started is open on the fetched base tip, or on the recorded first parent
  of a confirmed merge, THE SYSTEM SHALL refuse to acquire the lock.
- **REQ-18** WHILE another run holds the integration lock, THE SYSTEM SHALL retry for at most
  1200 seconds and then stop with `integration-lock-timeout`.
- **REQ-19** IF a lock cannot be acquired, THEN THE SYSTEM SHALL report the fields in C-4 and
  leave the holder and its lock file untouched.
- **REQ-20** WHEN a lock holder exits for any reason, THE SYSTEM SHALL let the next session acquire
  the lock without a manual step.
- **REQ-21** THE SYSTEM SHALL acquire locks in the order defined in C-3.
- **REQ-58** WHERE the project is a multi-repository project, THE SYSTEM SHALL hold one spec lock in
  the user state directory defined in C-3 and the gate and worktree lock of every participating
  repository.

### Unresolved operations and a moving base

- **REQ-22** IF a delivery has an unresolved intent, THEN THE SYSTEM SHALL admit for its spec
  identity and checkout only a resume or recovery session of that delivery, and leave sessions for
  other specifications in other checkouts unaffected.
- **REQ-23** IF a delivery has a pending merge effect, THEN THE SYSTEM SHALL refuse merges by other
  runs into the same base branch of the same origin until the effect is reconciled.
- **REQ-24** IF a delivery has any pending provider effect, THEN THE SYSTEM SHALL refuse
  `begin-publication`, `reserve-closure-branch` and `rebuild-closure` requests of other runs that
  name the same pull request or branch. A closure branch that an open delivery reserved is refused
  to other runs in the same way.
- **REQ-25** IF a delivery record is unreadable, THEN THE SYSTEM SHALL refuse new deliveries and
  merges in that repository, name the file, and let running sessions continue development.
- **REQ-26** WHEN the base branch moved and no provider effect is pending, THE SYSTEM SHALL
  replace the planned target tip and tree with a new plan that passes the ancestry, path overlap
  and candidate checks, and retain an accepted retarget receipt. A new plan on a different tip
  starts a new reconciliation budget; attempts, provider retry delays and a demanded fresh poll
  carry over.
- **REQ-27** IF the new plan fails a check, THEN THE SYSTEM SHALL stop before the merge request
  and name the failed check and paths.
- **REQ-28** WHEN a confirmed merge commit has a first parent other than the planned tip, THE
  SYSTEM SHALL settle the provider effect only if that parent is a descendant of the planned tip and
  the merge tree equals a new plan computed for that parent.
- **REQ-68** WHILE the testing policy requires a candidate check that has not passed on the actual
  tree of a merge settled under REQ-28, THE SYSTEM SHALL keep the delivery at that integration step
  in state `awaiting-candidate` without a pending provider effect or integration lock.
- **REQ-69** IF that check fails, THEN THE SYSTEM SHALL stop the delivery with
  `merged-candidate-failed` and report the merge commit and failed check for an owner decision. The
  check fails when a complete run on the unchanged merged tree is unsuccessful for any reason, an
  exception or a collection error included. An incomplete run, a changed tree, or a missing or
  inconsistent report is an ordinary refusal. This includes a run that ends before it writes a
  report, such as an import error in the top-level `conftest.py`, because the session cannot tell
  it from a wrong command line.
- **REQ-29** IF the candidate check was invalidated by a moved base three times in one
  integration, THEN THE SYSTEM SHALL stop with `base-moving`. The count covers distinct target tips
  whose check one invocation started or approved, before and after the first plan of a pull request;
  a resumed run and the next pull request of a stack count anew.
- **REQ-59** WHILE a delivery is in the draft or development stage, THE SYSTEM SHALL continue from
  its recorded starting tip when the live base is a descendant of that tip.
- **REQ-60** WHEN a plan is replaced under REQ-26 or REQ-28, THE SYSTEM SHALL bind the accepted
  intent to the actual target tip and tree and keep the earlier plan in `superseded_plans`.

### Shared state

- **REQ-30** WHILE a run works in a spec worktree before Finalization, THE SYSTEM SHALL record
  changes to shared knowledge files as knowledge deltas in the task directory and leave those
  files unchanged.
- **REQ-31** WHEN Finalization runs, THE SYSTEM SHALL render the recorded knowledge deltas onto the
  shared knowledge files of the pinned integration tip.
- **REQ-32** IF a knowledge delta conflicts as defined in C-8, THEN
  THE SYSTEM SHALL write nothing for that delta until a reviewed replacement is recorded under C-8.
- **REQ-33** WHEN the base branch moves over closure paths before the closure merge, THE SYSTEM
  SHALL rebuild the closure from the live tip on a new branch and pull request under C-9.
- **REQ-34** WHEN a rebuilt closure pull request is open, THE SYSTEM SHALL close the superseded one
  without deleting its branch.
- **REQ-61** THE SYSTEM SHALL commit the first closure on the pinned integration tip before it
  evaluates later base movement.
- **REQ-62** IF a closure was rebuilt three times in one invocation and the base moved over its
  paths again, THEN THE SYSTEM SHALL stop with `base-moving`.
- **REQ-35** WHEN a workflow needs a new specification, decision record or bugfix number, THE
  SYSTEM SHALL reserve one under the allocation lock that is greater than every number of that
  kind listed in C-6.
- **REQ-36** IF a stack adds a numbered file whose number and kind exist under another name on the
  live base, THEN THE SYSTEM SHALL stop before the merge with `number-collision`.
- **REQ-37** WHEN a run in a spec worktree creates a restack, composite or Finalization hook record,
  THE SYSTEM SHALL store it in a directory scoped to that worktree and read it only for commands
  there.
- **REQ-38** THE SYSTEM SHALL read existing unscoped records with their current semantics, except as
  stated in REQ-67.
- **REQ-67** WHEN a deletion is checked from a spec worktree, THE SYSTEM SHALL treat a structurally
  valid Finalization receipt that names another repository path as a non-match.
- **REQ-63** WHEN a task already has an unscoped record, THE SYSTEM SHALL continue that record in
  place and create no scoped copy.
- **REQ-64** WHEN the hook looks for exactly one matching record, THE SYSTEM SHALL count matches in
  the worktree's own scope and in the unscoped location together.
- **REQ-39** THE SYSTEM SHALL use no stash command in a workflow or helper.
- **REQ-40** THE SYSTEM SHALL write no repository-wide Git configuration during a run, except the
  upstream of branches that the run created.

### Finalization, environment and cleanup

- **REQ-41** WHEN Finalization starts in a spec worktree, THE SYSTEM SHALL fast-forward the home
  branch to the verified live base tip and pin that tip for the whole Finalization.
- **REQ-65** WHILE Finalization is incomplete in a spec worktree, THE SYSTEM SHALL keep its pinned
  tip when the live base advances to a descendant.
- **REQ-66** WHEN git-rails checks a deletion planned by Finalization in a spec worktree, THE SYSTEM
  SHALL allow it only when every condition in C-10 holds.
- **REQ-42** WHEN a spec worktree is created, THE SYSTEM SHALL run the setup command defined in C-11
  in it, or report `environment: not configured` when none is recorded.
- **REQ-43** IF a setup command fails, THEN THE SYSTEM SHALL stop before development and retain
  the worktree.
- **REQ-44** WHEN a spec worktree is created, THE SYSTEM SHALL report the names of ignored
  `.env*` files in the main checkout that the worktree lacks and copy none of them.
- **REQ-45** WHEN the first spec worktree of a repository is created, THE SYSTEM SHALL warn that
  commands run from the repository root can include `.worktrees/`, without editing project
  configuration.
- **REQ-46** WHEN closure is confirmed or verified as empty, THE SYSTEM SHALL copy the ignored
  evidence listed in C-7 to `<git-common-dir>/orchestrail-archive/` and verify the copies by
  digest before removing the worktree.
- **REQ-70** WHEN cleanup has verified the archived evidence, THE SYSTEM SHALL move the hook records
  scoped to that worktree into the same archive before it removes the worktree.
- **REQ-47** WHEN every cleanup condition in C-7 holds, THE SYSTEM SHALL remove the spec worktree
  with `git worktree remove <path>`.
- **REQ-48** IF a cleanup condition fails, THEN THE SYSTEM SHALL retain the worktree and report its
  path and the failed condition.

### Compatibility and rollout

- **REQ-49** THE SYSTEM SHALL read and resume delivery records written before this change in their
  recorded checkout.
- **REQ-50** THE SYSTEM SHALL extend delivery records with optional fields only and keep
  `schema_version` 1.
- **REQ-51** WHILE a session of an earlier version holds the compatibility gate, THE SYSTEM SHALL
  refuse a new session, and the reverse.
- **REQ-52** WHEN deployment starts, THE SYSTEM SHALL hold the compatibility gate of every
  registered project exclusively until deployment ends.
- **REQ-53** IF one of those gates is busy, THEN THE SYSTEM SHALL stop deployment before its first
  write, including with `--force`, and list the projects and known holders.
- **REQ-54** WHEN deployment looks for active tasks, THE SYSTEM SHALL include the linked worktrees
  of each registered project.
- **REQ-55** THE SYSTEM SHALL build a CodeGraph index under a shared compatibility gate and the
  existing exclusive cache entry lock of its root, independently of worktree and spec locks.

## Data Model

| Entity | Status | Fields and lifecycle |
|---|---|---|
| Workspace record | New | `<git-common-dir>/orchestrail-worktrees/<sha256 of spec identity>.json`: `schema_version`, `spec`, `base`, `base_tip`, `state` (`intended`, `ready` or `removed`), `path`, `home_branch`, `created_by_run`, `created_at`, `removed_at`, `setup` (`{command_sha256, exit_code, finished_at}` or null). Optional `prior_deliveries` lists the delivery keys that existed before this lifecycle. A reused worktree records an empty list even if an earlier cleanup had no delivery. Earlier closures cannot authorize removal. Optional `recreate`: the branch to check out, present only with state `intended` while a re-creation is unfinished; after success the record has its earlier content with `setup` null, because installed dependencies are gone. Optional `moved_from`: the earlier tip of the home branch, present only with state `intended` and `created_by_run` true while an unfinished creation moves that branch forward to a newer `base_tip`. It is the only authority for the worktree lifecycle and exists for every spec worktree. Its writer holds the spec lock and replaces it atomically. A missing record is rebuilt from a delivery record that names it when `root` is a registered linked worktree of this repository, with `created_by_run` false; a damaged record is never overwritten. REQ-57 updates `base_tip`, `record-setup` updates `setup`, cleanup sets `removed`. Kept after cleanup. |
| Delivery record | Existing (`scripts/delivery_state.py:687`), extended | Optional `workspace`: the file name of the workspace record, stored when the delivery starts and never a copy of its fields. The checkout in `root` must equal the workspace `path`, otherwise a start or resume stops; recovery and abandonment use `root` alone and do not need the workspace record. Optional `checkout`: the Git directory of the checkout relative to the common directory (`.` for the main checkout), so a moved checkout still matches its record; earlier records lack it. A record stops another checkout only with positive evidence that it belongs there, and a linked worktree created after the record is another one. A main checkout moved with an unresolved earlier record is not recognized. Optional `superseded_plans`: ordered earlier integration intents. Optional `closure_attempts`: ordered `{branch, parent, tree, head, number, state, replacements, review, superseded_at}`, with state `planned`, `committed`, `published` or `superseded`; `head` and `number` are null until they exist, and a record without the field has the one closure of its intent. `superseded_plans` also holds earlier closure intents. An integration or closure intent holds the confirmed facts in `merged` when the merge landed on another tip than planned; an integration intent then has state `awaiting-candidate` while the testing policy requires its check. The accepted receipt keeps both fields. The key and existing fields do not change. A record without `workspace` belongs to the checkout in `root` and has no managed worktree. |
| Lock file | New | `<git-common-dir>/orchestrail-locks/<type>-<sha256 of key>.lock`, type `worktree`, `spec`, `integration` or `ledger`, and `allocation.lock`. Keys: physical checkout path; spec identity; canonical origin and base joined by a newline; ledger file name, or `provider-effects` for publications. Mode 0600 in a 0700 directory. Files are never deleted. |
| Holder description | New | One JSON object in the lock file: `type`, `pid`, `spec` or null, `worktree`, `started_at` (UTC). Diagnostic only. The kernel lock alone decides ownership. |
| Compatibility gate | Existing | `<git-common-dir>/orchestrail-delivery/lock`. New sessions create it when absent and never write its content. |
| Number reservation | New | `<git-common-dir>/orchestrail-allocations/<kind>.json`: `schema_version` and `entries` of `{number, slug, worktree, reserved_at}`. Kind is `spec`, `adr` or `bugfix`. `number` is a positive integer, `worktree` the physical root of the requesting checkout and `reserved_at` a UTC time. Mode 0600 in a 0700 directory; a damaged or non-private file is refused and never overwritten. Numbers are not reused, so an interrupted run may leave a gap, and a repeated slug gets a new number. |
| Knowledge delta | New | `<task>/knowledge-deltas.json`: `schema_version` and ordered `entries` of `{id, path, operation, anchor, before, after, source_step}`, see C-8. |
| Evidence archive | New | `<git-common-dir>/orchestrail-archive/<sha256 of spec identity>/<UTC timestamp>/` with the copied files and `manifest.json` (`schema_version`, source worktree, relative path, size and SHA-256 per file). Moved hook records are in its `hook-records/` subdirectory and listed in the manifest. An existing directory is never reused. The owner manages retention. |
| Finalization journal | Existing, extended | Optional per repository `checkout` (`{branch, ref}`), optional `knowledge_delta_replacements`, optional `knowledge_rendering` (`files` with `path`, `before_sha256`, `after_sha256`; `conflicts` with `id`, `path`, `reason`, `detail`), `knowledge_rendered_at` with the time of the last changed rendering, and `knowledge_rendering_history` with the `files` of earlier renderings. A journal without them keeps its current meaning. |
| Finalization hook receipt | Existing version 1, new version 2 | Version 2 has the version 1 fields and `checkout`. Version 1 receipts keep their current checks. |
| Scoped hook records | New location | `<git-common-dir>/orchestrail-{restack,composite,finalize}/<sha256 of worktree path>/<existing file name>`. Document formats change only as stated for the Finalization journal and receipt. |
| Journal path command | New | `scripts/composite_run.py journal-path --kind <restack\|composite> --repo <checkout> --task <task directory>` prints `{"path": "<absolute path>"}` and creates nothing. An existing journal of the task keeps its place, also when it is damaged. A new journal is scoped when a `ready` workspace record names the checkout, and unscoped otherwise. Journals in both locations are refused with `journal-ambiguous`, a missing task directory with `journal-invalid`; a refusal exits with 2. |

No existing record is migrated or rewritten.

### Shared resources

| Resource | Treatment |
|---|---|
| Local branches | Isolated by branch ownership. Git prevents one branch in two worktrees. |
| `refs/remotes/origin/*` | Shared. Git updates each reference atomically. Every decision binds the full tip it read. |
| Delivery and workspace records | One writer through the spec lock, atomic replacement. |
| Selection dispatch ledgers | A short exclusive lock per ledger covers each read and replacement, because a standalone session need not hold the spec lock. |
| Restack, composite and Finalization hook records | Isolated by worktree directory. |
| Captured output, check receipts, context packets | Shared content-addressed or uniquely named files, unchanged. |
| CodeGraph cache | Isolated by root with its own lock. |
| Stash | Not used. |
| Repository Git configuration | Not written, except branch upstreams. |
| `info/exclude` and number reservations | Allocation lock and atomic replacement. |
| Shared knowledge files | Combined at closure from knowledge deltas. |
| Task directory and specification | Owned by one run through the spec lock. |

## Contracts & Interfaces

### C-1 Session command

`scripts/delivery-session.py` keeps its current arguments, line protocol and actions. Additions:

| Interface | Success | Failure |
|---|---|---|
| `--standalone --root <checkout> [--spec <path>] [--repo <directory> ...]` | `{"ok": true, "mode": "standalone"}`; `--spec` also takes the spec lock; `--repo`, only for a multi-repository project root, names each participating repository | `{"ok": false, "error", "code", "holder"}` |
| `--provision --root <checkout> --spec <path> --base <branch> [--recreate <path>]` | `{"ok": true, "workspace": {...}, "created": bool, "warnings": [...], "missing_env": [...], "setup": {"command", "command_sha256", "required"} or null}` | as above, no partial worktree remains registered without a workspace record |
| `--allocate <spec\|adr\|bugfix> --root <checkout> --slug <slug>` | `{"ok": true, "number": "<padded>"}` | as above, nothing reserved |
| `--deployment-gate -- <command>` | exit status of the command, see C-12 | exit 4 and the list of busy projects, command not started; exit 3 keeps its current meaning in `scripts/sync.sh` |
| `--locks --root <checkout>` | read-only list of held locks and their holders; each lock is probed once in shared mode and released at once | `{"ok": false, "error"}` |
| `--cleanup --root <main checkout> --spec <path> [--without-delivery]` | `{"ok": true, "removed": bool, "path", "reasons": [...], "home_branch_command"}`; `home_branch_command` is the deletion command of the home branch as a list of arguments, or null when the worktree stays or the branch is gone; a repeated call after a removal changes nothing. `--without-delivery` is the explicit owner request of C-7 | as above for a busy lock, a missing or unfinished workspace record, an archive that differs from its manifest and a failed removal |
| action `acquire-integration` | `{"acquired": true}` or `{"acquired": false, "holder", "wait_seconds", "remaining_seconds"}` | `integration-lock-timeout` after the limit while the lock is still held; refused before the integration stage and during an own open candidate check |
| action `release-integration` | `{"released": true}`, also without the lock | refused while a provider effect is pending |
| action `record-setup` with `command_sha256` and `exit_code`, in delivery sessions and in standalone sessions with `--spec` | result stored in the workspace record | refused without a workspace record; record unchanged |
| action `replan-merge` with `target_tip` and `verified_tree` | the new plan of the next stack or closure merge; a repeated request returns the same plan | the failed check, record unchanged; `base-moving` under REQ-29, which `begin-merge` gives as well |
| action `closure-step` | changes no record: `{step, branch, parent, tree, paths, number, command}`, where `step` is the first unfinished one: `clear`, `create`, `switch`, `write`, `review`, `commit`, `record`, `publish`, `close`, `merge`, `rebuild` or `reconcile`; `command` is the exact command as a list of arguments, or null when the step is an action of the session; `paths` are the open paths for `clear` and `write`, otherwise all closure paths; `number` is the pull request to close for `close`; every step except `merge` and `reconcile`, and every refusal, frees the integration lock unless a provider effect is pending | refused by name for a foreign change in worktree or index, a checkout that is not at the parent of the first closure, a closure branch at an unexpected commit, a recorded closure branch that moved or is missing, and a closure that is already merged or whose archived files are already on the base |
| action `rebuild-closure` with `target_tip` and optional `replacements`, the complete list | `{status: "planned", branch, parent, tree, delta}`, or `{status: "conflicts", conflicts, previews}` with nothing stored; without `replacements` those of the current attempt apply; a repeated request returns the same plan and is not counted; every answer and every refusal frees the integration lock unless a provider effect is pending | refused while a provider effect is pending, before the first closure is recorded, when the base changed no closure path and C-9 does not permit other replacements, when a pushed closure has no recorded pull request, and when a closure is already merged or its archived files are already on the base; `base-moving` under REQ-62; `knowledge-replacement-invalid` |
| action `accept-closure-review` with `review` `{observed_at, provenance, subject, result}` | the review is stored in the attempt; `subject` is its expected tree | refused for another tree, a result other than `pass`, a future time or an author of a delta |
| action `accept-superseded-closure` with `pull` | the attempt becomes `superseded` | refused unless the recorded pull request is observed as closed without a merge |

An `acquire-integration` request makes one attempt and returns. The caller repeats it after
`wait_seconds`, which is at least 5. Each new wait has the full 1200 seconds, a release ends a
wait, and an attempt after the limit still gets a free lock. Waiting for the lock does not use up
the reconciliation budget for checks; a budget that began during the wait grows only by the rest of
the wait. An open candidate check on a tip that the base left does not refuse the lock: it can no
longer be finished, it approves no plan, and where the testing policy applies a merge needs a check
on the new tip, whose start frees the lock. `begin-publication` for a merge fails with
`integration-lock-required` without the lock. A retarget does not need it. The pending effect is
stored before the lock can be released, so a process lost during a merge leaves the block of
REQ-23.

The session frees the lock itself after a confirmed result, `schedule-poll`, a started candidate
check, `report` and `base-moving`, and at its end, but never beside a pending effect while it
lives. A refusal inside an open session carries `code` when it has one, and `holder` for a lock.
A failed check of a merged tree is `merged-candidate-failed`: a complete report with a failure or
an error and exit code 1 or 2, also when it lists a case several times. Its totals of errors,
failures and skipped cases must match; the total of tests is not compared, because the runner counts
results there that it does not show. Another exit code, a missing report or an incomplete run is not.

`/spec-draft`, `/spec-run`, `/deliver-spec` and `/bugfix` accept `--in-place`. A bugfix task uses
its task directory name as the spec stem and its task path as the spec identity. `/spec-sync`,
`/restack`, `/finalization` and the phase workflows use the checkout recorded for the task.

### C-2 Adoption and resumption

A linked worktree is adopted when all of these hold: it belongs to the same common directory, it
is not the main checkout, it is on a branch that is not protected, its registration is not locked
and no Git operation is unfinished there, its tracked files and index are clean, no other
specification records it, and its `HEAD` equals the fetched base tip. The run then creates
the home branch at that `HEAD` and switches the worktree to it; the previous branch stays where it
was. Otherwise the run creates its own spec worktree and leaves that checkout unchanged. A leftover
`index.lock` or `HEAD.lock` counts as an unfinished operation. The run decides these conditions
before its first write, again under the worktree lock and again after the wait for the allocation
lock.

A repeated start finishes an adoption that stopped after its record was written only while the
worktree still meets these conditions and either the home branch does not exist or the worktree is on
it. Otherwise the run creates its own spec worktree. It reuses the home branch only at the recorded
base tip and only when no worktree has it checked out, rebases it or bisects it. If the adopted
worktree or its stale registration holds the home branch, the start stops and names the owner step.
The run never unlocks, removes or switches that worktree. If only that worktree holds the
specification, the start stops and names it.

A spec worktree whose specification has no delivery record can hold a drafted specification. `/spec-draft` leaves it
uncommitted. When a delivery starts there, the home branch is fast-forwarded if its `HEAD` is an
ancestor of the live base, the index is clean, the only difference is the untracked specification,
and the live base has no file at that path. Otherwise the start stops with `workspace-diverged` and
names the difference. When every changed path differs between `HEAD` and the live base, an interrupted
fast-forward can be the cause. The refusal then names all these paths, asks the owner to check them
and prints commands that restore only them. For a leftover Git lock file it prints the removal
command and says that no Git process may be running there.

Re-creation requires a live owner request that names the recorded path, and a missing directory
there. The run holds the spec lock and stores the branch to check out in the optional field
`recreate`, with state `intended`, before its first Git write. The branch is the one that the
registration recorded, or the home branch when no registration remains. The run then removes the
stale registration with `git worktree remove <path>`, adds the worktree at the same path and
verifies it; after that the record has its earlier content with `setup` null, so the setup command
is required again. A repeated request continues after a
failure or a kill at any step, and a plain start only names that request. A detached or locked
registration stops the request
and is reported, because an unfinished Git operation may be lost. The delivery record and its pending effects stay
unchanged, so resume or recovery opens in the same root. The run reports that uncommitted and
ignored files of the old directory are lost. Missing evidence of an interrupted child write stops
under the existing recovery rules.

The workspace record is written with state `intended` before `git worktree add` and set to `ready`
after the path, branch, tip, lock and files of the worktree are verified; a re-creation accepts the
current tip of its branch. No session opens in a worktree whose record is `intended`. When a kill
left an incomplete directory, the run refuses it, names the path and asks the owner to check it,
delete it and repeat the command. It prints the delete command only while the registration has the
lock reason `initializing`. Any other directory can be an original one: the run names the changed
path or the cause and asks the owner to restore it or move it away. Once the directory is gone, the
repeated command removes the stale registration and finishes. A start whose record has
`created_by_run` true then uses the live base when that descends from the recorded tip. If the home
branch exists, it has to be exactly at the recorded tip and checked out nowhere. The run stores the
new tip in `base_tip` and the earlier one in `moved_from`, and then moves the branch with a
compare-and-swap update. It unlocks only the registration of its own unfinished record, and
only when the lock reason is `initializing`, which Git sets during creation. Any other lock stops
it. It uses no forced option and no general prune.

A sparse main checkout stops creation and re-creation before any write, because Git copies its
patterns to the new worktree. A ready worktree is still returned, and a suitable one is still
adopted. Registered paths are compared by directory, so Unicode spellings of one name are equal.

### C-3 Lock order

Compatibility gates in sorted order of their physical common directories, spec lock, worktree locks
in sorted path order, then either the allocation lock or the integration lock. A session never holds the allocation and integration locks
together. A dispatch ledger lock is taken last, for one request only, and waits at most one second;
a busy ledger stops that request without a reservation. `--locks` lists it with type `ledger`. Failure at any step releases all locks taken so far. All locks except the integration
lock and the allocation lock fail immediately when busy. The allocation lock waits at most 30
seconds. A shared probe by `--locks` can collide with an acquisition, so a busy result is retried
for up to one second before it is reported.

The root of a multi-repository project is not a Git repository. Its spec lock is
`${XDG_STATE_HOME:-$HOME/.local/state}/orchestrail/locks/spec-<sha256>.lock`, keyed by the physical
project root and spec identity joined by a newline, with the same modes and holder description.

### C-4 Lock refusal

The message and the `holder` object name the lock type, PID, specification, worktree and start
time. Codes: `worktree-busy`, `spec-busy`, `integration-lock-timeout`, `allocation-busy`,
`ledger-busy` and `legacy-session-active`. An earlier version records no holder, so `legacy-session-active` reports
the gate path and unknown holder fields. A holder description that is unreadable, or whose PID is not
running, is reported as unknown and does not change the lock decision.

A publication or closure branch reservation takes the ledger lock `provider-effects` as its last
lock, after the integration lock if it holds one, and only while it checks the other records and
stores its own. It waits at most one second for that lock and is then refused with `ledger-busy`
and an unchanged record. A killed holder frees it, because the kernel lock decides.

Consumers of unresolved records follow REQ-22 to REQ-25 as well: the `/deliver-spec` guard, the
discovery rule in `contract-delivery-recovery` and the `continuation` check. They still list every
unresolved record, and stop only for overlapping ones.

### C-5 Integration sequence

1. Wait for required checks without the integration lock.
2. Complete a pending retarget and wait for checks that it triggers, still without the lock.
3. Acquire the integration lock. The merge request in step 6 is refused on a block from REQ-23,
   REQ-24 or REQ-25.
4. Fetch and read the live base, pull request, rules and checks. The caller fetches after it
   acquired the lock; the session does not fetch and only refuses a plan that does not contain the
   fetched base. Without that fetch the provider can merge on an advanced parent, and REQ-28
   settles the result. Checks are pending → release and return to step 1.
5. Re-plan when the base moved. When the testing policy requires a new candidate check, release,
   run it, finish it and return to step 3. The new plan has the whole reconciliation budget for its
   checks; a repeated plan for the same tip and a merge that already landed get no further time.
6. Persist the pending effect, send the merge with the expected head, and confirm the result.
7. Release the lock. A merge onto a tip other than the planned one can enter `awaiting-candidate`:
   the integration intent stays open with the confirmed merge facts, and the candidate check runs on
   the actual tree without the lock. The caller then repeats `reconcile-publication` with the same
   observation. The check uses the recorded first parent as its target and the testing
   policy already accepted by the delivery, not the newer live tip. The code is already on the base at that point, so a failed check
   does not block other runs. It is reported. The owner can ask to repeat the check on the same tree, for example after an
   environment failure, or abandon the record under the existing recovery contract and deliver a fix or
   revert as a new run. An unconfirmed result keeps the lock for the existing 900-second
   reconciliation budget (`RECONCILIATION_SECONDS`), after which the run stops. The end of the
   session frees the lock, and the pending effect in the record still protects the base.

Closure pull requests follow the same sequence, without a candidate or number check. A base that
changed closure paths refuses the new plan and names the paths until C-9 rebuilds the closure.

### C-6 Number sources

The reservation considers active and completed entries of the kind in every registered worktree of
the repository, including untracked files, in every local branch and `refs/remotes/origin/*` tree,
and in existing reservations. Bugfix numbers use task directories in `todo` and `completed`.

Numbered names are `<digits>-<name>.md` in `.ai/specs`, `.ai/specs/completed` and `.ai/adr`, and
task directories `<digits>-<name>`, `task-<digits>-<name>` and `fix-<digits>-<name>`. A name that
begins with a date (`YYYY-MM-DD`) carries no number. Specification and bugfix numbers have at least
three digits, decision numbers at least four. A slug has lower-case ASCII words and digits joined
by single hyphens, at most 100 characters, and may not turn its number into a date.

All sources are read while the allocation lock is held. A reservation takes no specification or
worktree lock and fetches nothing. The commit of a missing registered worktree still counts; its
untracked files cannot. A directory that cannot be listed, or a commit or directory object that
cannot be read, stops the reservation. A reservation that would make its file larger than the read
limit is refused before the write.

The asking checkout always counts, whatever path Git reports for it. The main checkout of a
submodule or of a separate Git directory is the one that Git resolves from `core.worktree`. The
reservation stops when that checkout belongs to another repository, or when Git records no path
for it. It then succeeds from the main checkout, or after the owner records the path in
`core.worktree`. A recorded path that no longer exists counts as a deleted checkout. A bare main
repository has no checkout and stops nothing.

Two cases are not recognized. For a linked worktree that was moved without Git, only the old path
is recorded, so from another checkout it looks deleted: its commit counts and its untracked files
do not. A separate Git directory that is itself named `.git` looks like an ordinary repository in
its parent directory. Without `core.worktree`, a reservation from a linked worktree misses the
untracked files of its real main checkout; a reservation from the main checkout counts them.

The kinds are numbered independently, so a specification and a bugfix can have the same number. A
task directory with the number and name of a specification in the same tree belongs to that
specification and is no bugfix for the collision check. A task directory whose name differs from
its specification counts as a bugfix, so it can collide with a bugfix of the same number.

The check compares the entries that a pull request adds since its merge base with the live base,
whenever the base gained the number. It refuses any other starting commit: after the first part of
a stack is merged, the start of the stack would report records that a later part renamed. The same
name in the other directory, another phase (`-p<N>`), an earlier `task-` or `fix-` prefix and a
rename by the pull request itself are the same entry. The check writes and fetches nothing. Missing
directory objects and unreadable history stop it.

### C-7 Cleanup conditions

- The record states that this run created the worktree, and its path matches the registered one.
- Closure is confirmed on the live base, or Finalization completed with a verified empty closure.
  An explicit owner request can also end a worktree without a confirmed closure when no delivery of
  the specification exists or its last one was abandoned. Then every commit on `HEAD` and on each
  branch created by the run has to be reachable from `origin/<base>`, and the other two cases of the
  commit condition below do not count. Otherwise the worktree stays and the commits are named.
- `git status --porcelain` lists no tracked or untracked path.
- Every commit on `HEAD` and on each branch created by the run is reachable from `origin/<base>`,
  belongs to a pull request that Finalization verified as merged, or is the recorded head of a
  superseded closure attempt when a later attempt of the same delivery was merged and contains the
  same spec-owned paths, modes and blobs.
- Ignored paths are only archived evidence or disposable directories. Evidence is
  `.ai/context/finalization/`, and `checkpoints/`, `repairs/` and `verification/` below a task.
  Disposable names are `node_modules`, `.venv`, `__pycache__`, `.pytest_cache`, `.mypy_cache`,
  `.ruff_cache`, `.DS_Store`, `.state-tool.lock` and values of
  `git config orchestrail.disposablePath`. Disposable directories are not examined.
  A `.env*` file inside a disposable directory is disposable. A `.env*` file or a link inside the
  evidence keeps the worktree.
- The registration of the worktree is not locked and no Git operation is unfinished in it.
- No commit is known only to the HEAD log of the worktree. This covers commits on a detached HEAD
  that a later checkout left and that no ref, `origin/<base>` or accepted head reaches; the reason
  names `git branch <new name> <commit>`. Commits that an amend, a reset or a rebase replaced do not
  count, and a commit without an object is ignored.
- The HEAD log of the worktree can be read. Without any log there is nothing to check.
- The worktree holds no entry that Git does not list, such as a nested repository, a file in an unused
  submodule, an unreadable directory, a pipe or a socket.
- It uses no submodule, and its Git directory holds no repository of one.
- `refs/worktree`, `refs/bisect`, `refs/rewritten` and `MERGE_AUTOSTASH` of the worktree hold no other
  commits; they count as tips under the commit condition.
- No filter of a tracked file hides text that only the file holds, and every filtered file can be
  compared with its commit.
- The session holds the worktree lock and spec lock.

`origin/<base>` is used as last fetched; cleanup does not fetch. A stale reference can keep a
worktree, and the reason says so. Branches created by the run are the home branch, the branches of
the delivered stack, those of the closure attempts, and every branch that the HEAD log of the
worktree shows as checked out. A branch that was never checked out there, was renamed, or was made
with reflogs disabled is not seen.

Cleanup checks all conditions first. It then copies and verifies evidence, moves the scoped record
directories, runs `git worktree remove`, and sets the workspace record to `removed`. After an
interruption a repeated cleanup checks the conditions again and continues at the first step whose
result is absent. When the worktree is already gone and unregistered and the archive is verified, it
only sets the workspace record to `removed`. If removal fails after the records were moved, they are moved back. A later phase
of the same specification can create the worktree again at the same path; its workspace record then
starts a new lifecycle.

The manifest is written after the evidence and lists the scoped records before they are moved. Only
an archive that is younger than the workspace record counts, so an earlier worktree of the
specification proves nothing. Every archive has a manifest, also an empty one. Directly before
`git worktree remove`, all conditions and the evidence are checked again. If a condition fails, also
after an interrupted cleanup, or a file is new or differs from the archive, the records are moved back and the worktree stays with its
reasons; the archive may stay. An existing file is never replaced; the archived one then stays in
the archive. An archive that differs from its manifest is left alone and named. A missing directory
whose registration remains is completed when its archive is verified. A removal that Git left half
done shows as deleted tracked files, so the worktree stays and is reported. For a missing directory, the evidence is
read from the archive and the main checkout. A creation time ahead of the clock stops the cleanup
before any write. Work that appears between the second check and Git's own removal is lost.

Cleanup never uses `--force`, `git clean` or a branch deletion. The home branch remains and is
reported with its deletion command under the existing approval rule. Standalone `/spec-run` and
`/finalization` leave cleanup to an explicit `--cleanup` call after the owner's merge.

### C-8 Knowledge deltas

| Field | Rule |
|---|---|
| `id` | Unique in the task. Writing the same id replaces the entry, which keeps its place in the order. |
| `path` | A shared knowledge file. |
| `operation` | `insert-entry`, `upsert-entry`, `remove-entry` or `replace-section`. |
| `anchor` | `insert-entry`: `end`, or the heading line after which the entry goes. `upsert-entry` and `remove-entry`: `{section, key}`, the heading line and the entry key from the table below. `replace-section`: the heading line. Closing `#` marks and the spaces around the text of a heading do not count. |
| `before` | The exact replaced text, or null when nothing is replaced. Line breaks around `before` and `after` do not count. For `replace-section` it is the text below the heading up to the next heading of the same or a higher level. |
| `after` | The new text. |
| `source_step` | The workflow step that produced it. |

| Shared knowledge file | Allowed operations and entry key |
|---|---|
| `.ai/memory/state.md` | `upsert-entry` and `remove-entry`; the task identifier at the start of an entry line, with or without a list marker or brackets (`rules/contract-project-state.md`). The author of a delta uses the key as the entry shows it: an entry that begins with a link has the link title as its key, so it is not added a second time |
| `.ai/memory/progress.md` | `insert-entry` only |
| `.ai/adr/index.md` | `insert-entry` with anchor `end`, at the end of the table; a number that the table already has is a conflict. Numbers are compared without brackets, link, emphasis and the prefix `ADR-`; a first cell that contains the number in any other form is the conflict `structure-unclear`. `upsert-entry` by ADR number for the status cell only: `before` is the text of the cell and `after` is `Provisional`, `Accepted`, `Superseded` or `Deprecated` |
| `.ai/specs/README.md` | `insert-entry`, `replace-section`; `upsert-entry` by the specification number in a table row: the first cell that begins with a number of three or more digits. A number in an unknown form in or before that cell is the conflict `structure-unclear` |
| `.ai/memory/architecture.md`, `.ai/project_state.md` | `insert-entry`, `replace-section`; `upsert-entry` by the first cell of a table row |

An `upsert-entry` whose key is absent inserts the entry at the end of the section when `before` is
null; a table row goes to the end of the last table of the section. A key that occurs twice in the
section is a conflict.

Deltas apply in order. `insert-entry` changes no existing byte, which keeps progress
history and ADR rows intact whether a file is ordered newest first or last. Finalization accepts an
insertion at a recorded anchor in addition to its current append check. A missing or repeated
anchor, or a different `before`, is a conflict. An absent file is a conflict too and is not created.
A conflicting delta is skipped, the other ones still apply, and one that builds on it conflicts itself.

Headings, entries and rows count as Markdown shows them; text in complete code blocks, comments and raw
HTML blocks is hidden. A file is clear only if every line that opens or ends a block, or that can be a
heading, an underline, an entry or a row, has a known form. Anything else is the conflict
`structure-unclear`, never a creation or an insertion. Its detail names the line and the construct, and
says when the line belongs to the result. Comments and raw HTML blocks are known only from the first
column and without text behind their end. An underline is harmless only below a blank line or a form that
is no paragraph; a list number other than 1 directly below text is not such a form. Code marks whose limits
depend on a list, underlined headings, HTML headings, front matter, a lone carriage return and a byte order
mark make the whole file unclear, so every change of it conflicts. Front matter that holds only lines with
`#` comments is not recognised: those lines count as headings, as Markdown reads them.

Text is created only if its absence is certain. A line that can show the anchor or key in a form that is
not known, for example with HTML, an image, a footnote, or a reference or titled link, is a conflict, even
if a person sees that it is something else. This includes headings in lists and quotes. Marks for emphasis
and code hide only themselves, and a simple link counts by its whole title, so `[T-1 — title](x)` is not
the entry `T-1`. Text nested in an entry is content of that entry and is not compared. A single change also
conflicts when its table has no clear limits, when indented text would continue its new text, or when the
file would be unclear after it. New text with an unclear structure is refused. A replacement cannot resolve
an unclear file: the file itself is corrected on the base branch first. Numbers that differ in leading zeros
(`0061` and `00061`) and names that differ in letter case are different.

In `.ai/memory/state.md`, an `upsert-entry` for an absent section with `before` null creates the
section at the end of the file and inserts the entry. If the section exists by then, only the entry is
inserted. In a file whose entries are table rows, an absent section or a section without a table is a
conflict, because a row alone is no table. A `replace-section` for an absent section is a conflict.

A replacement for a conflict has the `id` and `path` of the delta, its own `operation`, `anchor`,
`before` and `after`, and `review` (`observed_at`, `provenance`,
`subject` as the SHA-256 of the file after all deltas and before link relocation, `result`). The
reviewer is independent of the author. Rendering refuses a result other than `pass`, another subject
and a `provenance` equal to the `source_step`; its caller verifies the independence and the date.
The replacements of a file are decided once, on the file with all of them. If one does not fit or its
review is refused, none of that file is applied and each is reported.
Before `finish` it is stored in the journal as `knowledge_delta_replacements`; after `finish`, in the
closure attempt. The task file `knowledge-deltas.json` does not change after Finalization `prepare`.

In a spec worktree, `phase-finalize.py render` applies the deltas of the task snapshot to the
inventoried files at the pinned tip. It needs a complete checkout and complete cleanup (`required-operation-incomplete`)
and is refused after the archive step started (`knowledge-change-invalid`) and outside a spec
worktree (`checkout-invalid`). The evidence key `knowledge_delta_replacements` supplies the
replacements; without it the ones in the journal apply. A future `observed_at`, or a `provenance`
equal to the `source_step` of any delta, gives `knowledge-replacement-invalid`. The journal stores
`knowledge_rendering` before the first file changes, so a repeated `render` completes an interrupted
one. The status is `rendered` or `conflicts`. While a conflict is left, `knowledge`, `archive` and
`finish` stop with `knowledge-delta-conflict`. Another content of a shared file, or a missing
rendering, gives `knowledge-change-invalid`. After a changed rendering, knowledge and audit
attestations observed before `knowledge_rendered_at` do not count; one with the same time counts.
The response contains `knowledge_rendered_at`.
`render --dry-run` writes nothing and returns `knowledge_previews` (`path`, `sha256`, `text`) and
`knowledge_conflicts` (in the form of the journal) for the reviewer.

The first `prepare` in a spec worktree checks the live base tip before any write, because the pinned
tip stays. A file that a delta changes and that is absent, not UTF-8 or unclear as it is gives
`knowledge-file-unusable` with the file and the problem; for an unclear file this is the line and the
construct. The same code stops a recorded change that conflicts and for which no permitted replacement
can apply. This concerns the decision index: a new row needs exactly one table with clear limits, and a
status needs the row of its decision with one Status column below a heading, or an index that takes a
new row for it. The detail names the line, the number of tables or the missing anchor. An inventoried
file that is missing at that tip, or a changed file outside `knowledge_inventory`, gives
`knowledge-change-invalid`. A conflict that a replacement can resolve does not stop `prepare`; for a
decision number that is already used, this is a row with a free number. An existing journal is not
checked again.

Changes to `.ai/principles/` are ordinary stack changes and conflict like product files.

### C-9 Closure rebuild

1. Finalization finishes on the pinned tip. Its knowledge edits are the applied deltas, covered by
   the existing knowledge attestation, and its archive step relocates links as it does now
   (`scripts/finalization_archive.py:292`). Together they equal the rendering of the pinned tip.
2. Commit the first closure on a reserved branch whose parent is the pinned tip. This commit holds
   every spec-owned byte.
3. If the live base has no change on closure paths, publish that commit and merge it under C-5.
4. Otherwise plan a new attempt from the live tip. Each spec-owned path must have on the live tip
   the identity it had on the pinned tip, or the run stops and names it. Render the live tip,
   including its link files. Store the attempt as `planned` with its parent and expected tree.
5. Create its branch at that parent, restore spec-owned paths from the first closure commit, write
   the rendered files, stage literal paths and compare the index with the expected tree. An
   independent reviewer checks the rendered difference and the receipt is stored in `review`.
   Files that an uncommitted earlier attempt left in the checkout are restored first. Before every
   step up to the commit, each index entry and each file must equal, in content and mode, the
   checked out commit or the expected tree. For the first closure the file must equal the result
   that Finalization recorded. Every other tracked or staged change, another file at a path that
   the closure creates, and a file at a path that it removes are refused by name. Other untracked
   files are ignored.
6. Commit, store `committed`, publish, store `published`, then close the superseded pull request.
7. On resume, compare branch, index and pull request with the stored state and continue at the
   first unfinished step. An uncommitted attempt is repeated from step 5, because all its input is
   in the first closure commit and the record. Each step names its command, which contains only
   paths that are still open. After an interruption the step is asked for again, and the command
   that it names then is run. When another branch is checked out, `switch` comes first. The branch
   of a recorded commit must exist at that commit. `create` and `switch` never replace an ignored
   file. Until the first closure is committed, its files are only in the checkout and, since
   `begin-closure`, in Git objects without a ref. Its steps are therefore named only while the
   checkout is at the recorded parent, or at the accepted tip without a spec worktree. Any other
   commit is refused with commands that keep the commit under a name, change no file and move only
   a branch of this delivery. When the first closure is reserved, a recorded file whose Git object is
   missing is stored again if the file in the checkout still has the recorded content and mode. A
   missing or different file is refused by name, and nothing is reserved. Before `create` or `switch`
   is named, in the first closure and in a rebuild, a detached checkout at a commit that no ref
   reaches is refused with the command `git branch <new name> <commit>`. For this detached
   checkout check, a ref means a branch, tag or remote-tracking branch. A temporary ref such
   as `refs/stash` alone does not preserve the commit. In a rebuild the step
   continues after that command. The first closure also needs the named soft reset to its parent,
   because its files have to stay in the checkout. A detached checkout at a commit that a ref reaches
   is not refused for this reason. A refusal names a restore command only for a path where it can lose
   no text: the file and the index entry are each missing, equal to the checked out commit or the
   expected tree, or in a commit that a ref reaches. Every other text has to be saved first.

If the reviewer rejects a rebuilt closure, it is planned again from step 4 with other replacements
under C-8, also for a recorded change without a conflict. This needs an attempt that is `planned` and
has no accepted review, and a live base that did not change its closure paths since its parent. The
rejected attempt becomes `superseded`. Such a plan does not count for the limit of REQ-62, because the
base did not move over the closure paths. When it did, every new plan counts, with or without other
replacements. For the subject of its review, a replacement is first sent with 64 zeros as `subject`:
the answer lists it as `review-stale` and contains the file with its SHA-256, and nothing is stored.
The first closure is not planned again this way, because Finalization attested its knowledge edits.

The Finalization journal stays complete and unchanged. A rebuild sends no forced push. Standalone
`/finalization` ends after step 1 and leaves publication to the owner, as it does now. While another
branch that contains the pinned tip is checked out, `inspect` and `finish` answer from the complete
journal of a spec worktree, write nothing and plan no action; every other command needs the home branch.

The branch of a rebuilt closure is `<first branch>-<number>`, beginning with 2. Names that exist
locally, on the fetched remote or in another open delivery are skipped. In a spec worktree the first
closure starts at the pinned tip; an in-place delivery may start it at a later tip without a change
on closure paths. A shared file of the first closure with a change that no delta records refuses the
rebuild and is named. An attempt that the base overtakes before it has a pull request becomes
`superseded`, with the head of its commit if one exists. A closure that somebody else merged stops the
delivery for the owner; it is neither recorded as closed nor published again. This also holds when it
was merged as another commit: the archived files are then on the base with equal contents.

### C-10 Finalization from a spec worktree

- The journal keeps `integration.branch`, `integration.ref` and `integration.tip` for the base and
  adds `checkout` for the home branch. The integration tip is verified against the live origin and
  exists locally. The local base branch is neither read nor changed.
- Planned checkout commands are `git -C <worktree> switch --no-overwrite-ignore <home branch>` and
  `git -C <worktree> merge --ff-only <full integration tip>`. The first one replaces the switch to
  the base and the second one replaces the pull.
- The hook accepts a version 2 receipt only when the journal root equals the invocation's
  repository; that repository is a linked worktree of the recorded common directory and lies inside
  a registered project root, also with a production scope; the current branch is `checkout.ref`, is not protected and is not a
  deletion candidate; its tip equals the integration tip; the integration tip is reachable from
  `refs/remotes/origin/<base>`; and all other version 1 checks pass, including recovery packs,
  candidate tips, ancestry or merged pull request evidence, leases and clean tracked files.
- For the hook, a spec worktree is a linked worktree that has its own scope directory
  `<git-common-dir>/orchestrail-finalize/<sha256 of the worktree path>/`. Only there are valid
  receipts of other repositories non-matches. Everywhere else the version 1 reading stays strict.
- The first `prepare` takes `checkout` from the ready workspace record; later the journal decides.
  A journal without `checkout` continues with version 1. Before any write, `prepare` refuses with
  `checkout-diverged` (the home branch cannot be fast-forwarded), `branch-protected`,
  `checkout-invalid` (the home branch is missing or a delivered branch, or the workspace record is
  damaged or unfinished) or `integration-unverified` (the tip is not reachable from
  `refs/remotes/origin/<base>`). A live tip that is not fetched gives
  `integration-object-unavailable` and leaves the pin unchanged. A live base that does not descend
  from the pinned tip gives `integration-diverged` with both tips.
- The first `prepare` also refuses a base on which a later step would stop: the task
  (`protected-content-changed`) or the specification (`requirements-changed`) has other contents than
  the checkout, an archive destination exists (`archive-collision`), or the archive step would leave a
  broken link (`archive-link-broken`). Contents are compared, not history. After a correction on the
  base branch and a fetch, the next `prepare` pins the corrected tip. If the task or the specification
  was changed on the base on purpose, bring the home branch to the base tip and start from there.
  A task record that makes the archive step refuse is refused with the same code; for a record of
  another task the reason names its file. The same holds for the own `spec_path`, the phases, the
  `## Delivery Contract` section and a stored finalization record that archive or `finish` would
  refuse. A specification that is not complete yet is no refusal. Untracked files in the worktree count
  for these checks, because they stay there.
  Not checked at the start: if Git converts files of the task, the specification or the inventory for
  the checkout, for example their line endings, a later step stops with `protected-content-changed`,
  `requirements-changed` or `knowledge-content-changed`. The same limit holds for other tracked files
  that Git wants to convert, and for an archive or record directory that is a link or a file on the base.
- Structurally valid means that the receipt file is readable, has the exact field set of its version,
  its name matches its `id`, and its `repository` and `common_dir` are normalised absolute paths.
  Another spelling of this worktree or of its common directory is malformed. Its journal is
  not opened when the repository differs, because that worktree may be gone. An unreadable or
  malformed receipt, and any binding, journal, plan or recovery error in a receipt that names this
  repository, still refuse the deletion. A valid receipt of this repository that records an older
  integration tip or remote identity remains a non-match, as it is now. The limit of 64 receipt files applies to each location separately.
- Outside a spec worktree the version 1 plan and checks stay as they are. Runs in the main checkout,
  `--in-place` runs and multi-repository runs keep the unscoped location for new records.

### C-11 Setup command

The setup command is the optional line `setup: <command>` in `## Commands` of
`.ai/context/runbook.md`, for example `setup: cd frontend && npm ci`. The runbook template gains the
key. The workflow runs it with Bash from the worktree root as a normal visible command, under the
hooks and the session's command time limit, and stores the result with `record-setup`. Resume runs
it again only when no successful result exists for the current command text.

### C-12 Deployment gate

`scripts/sync.sh` completes its read-only preflight first. It then runs all its write steps, from
hook installation to the end, as the child of one `--deployment-gate` process, which holds the
gates until the child exits. For each registry entry: a missing path is reported and skipped; a Git
repository contributes its gate; another directory contributes the gates of Git repositories
directly below it. Gates are taken in sorted order without waiting. `--stage` takes no gate.
Unregistered projects are not covered, see Notes.

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Isolation | A session in one worktree does not wait for a session in another, except on the integration and allocation locks | Multi-process tests |
| Closure retries | At most three rebuilds per invocation; a resumed run starts a new count | Test with a moving base |
| Integration wait | At most 1200 seconds, attempts at least 5 seconds apart | Test with a controlled clock |
| Recovery | A killed holder's locks are free as soon as the kernel closes its descriptors | Test with SIGKILL |
| Platforms | macOS baseline and Linux, Python 3.11 standard library, local file systems | Test suites on both hosts; an unavailable host is reported as not verified |
| Test budget | The full test set stays within the ceiling of ADR-0040 | Recorded runner duration |
| Privacy | Lock files, records and messages contain no file contents or environment values | Test and review |

## Edge Cases & Failure Modes

| Case | Expected behavior | Requirement |
|---|---|---|
| Two runs start one specification at once | One takes the spec lock, the other gets `spec-busy` | REQ-14, REQ-19 |
| Crash between `git worktree add` and the workspace record | The intent is recorded before the add. A repeated call completes the record only if path, home branch and tip match | REQ-04 |
| Home branch exists from an earlier removed worktree of the same specification | A record with `removed_at` allows reuse only when the branch tip is an ancestor of the fetched base; it is then fast-forwarded | REQ-04 |
| Origin cannot be reached | Stop before creating a worktree | REQ-01 |
| Uncommitted new specification in the main checkout | Stop and name the file; the owner commits it, or drafts it in a spec worktree | REQ-05, REQ-10 |
| Process killed during development | Locks are free; the same command resumes the recorded worktree | REQ-03, REQ-20 |
| Process killed during a merge | Locks are free; the pending effect blocks only the same specification, pull request, branch and merges into that base | REQ-22, REQ-23, REQ-24 |
| A merge outside this system lands between the check and the merge | Settled only through REQ-28, then checked again when the testing policy requires it | REQ-28, REQ-68, REQ-69 |
| Same product file changed by two specifications | The second stops before its merge and names the paths | REQ-27 |
| Same shared knowledge entry changed by two specifications | A new reviewed delta is required at closure | REQ-32 |
| Number taken on another machine | `number-collision` before the merge | REQ-36 |
| Damaged hook record of one worktree | Commands in other worktrees keep their result | REQ-37 |
| PID of a dead holder reused | No effect, because the kernel lock decides | REQ-20 |
| Worktree contains `.env` or an unknown ignored file | The worktree is retained | REQ-48 |
| Worktree directory deleted by hand | Stop and name the path; the owner authorizes re-creation, after which resume or recovery works | REQ-04, REQ-56 |
| Base moves during a draft or development | Work continues from the starting tip | REQ-59 |
| Base is rewound or diverges from the recorded tip | Stop and report both tips | REQ-26, REQ-59, REQ-65 |
| Base moves during Finalization | The pinned tip stays; the difference is handled at closure | REQ-65, REQ-33 |
| Crash during a closure rebuild | Resume from the stored attempt state | REQ-33, REQ-61 |
| Drafted specification waits while the base moves | Fast-forward, or `workspace-diverged` | REQ-57 |
| Task has an unscoped journal from the earlier version | It is continued in place | REQ-63, REQ-64 |
| Old version starts while new sessions run | It is refused by the gate | REQ-51 |

## Acceptance Criteria

Tests use temporary repositories and, where processes are named, separate operating system
processes.

- [ ] **AC-01** (REQ-01, REQ-05, REQ-06, REQ-11, REQ-13, REQ-14) Given a main checkout with a stale
  local base branch, a staged file and an unstaged edit, when two processes provision different
  specifications and commit in their worktrees while both sessions are open, then both commits
  succeed from the live origin tip, the main checkout keeps its `HEAD`, index digest and file
  bytes, and its `git status` output is unchanged.
- [ ] **AC-02** (REQ-14, REQ-19) Given an open session for a specification, when a second process
  starts the same specification from another worktree, then it exits non-zero with `spec-busy` and
  the holder's type, PID, specification, worktree and start time.
- [ ] **AC-03** (REQ-13, REQ-19) Given an open session in a worktree, when a second process opens a
  session there for another specification or as a standalone writer, then it gets `worktree-busy`
  with the same fields.
- [ ] **AC-04** (REQ-15, REQ-16, REQ-17, REQ-26) Given two ready deliveries with disjoint paths and
  one base, when both processes integrate at once, then their merge requests do not overlap in
  time, and the second merge is planned on the tip produced by the first.
- [ ] **AC-05** (REQ-16) Given a session without the integration lock, when it sends
  `begin-publication` for a merge, then it is refused with `integration-lock-required` and stores
  no pending effect.
- [ ] **AC-06** (REQ-17) Given pending required checks, when a run waits for them, then another run
  can acquire the integration lock.
- [ ] **AC-07** (REQ-18) Given a held integration lock and a controlled clock, when the wait passes
  1200 seconds, then the waiting run stops with `integration-lock-timeout` and the holder's fields.
- [ ] **AC-08** (REQ-03, REQ-20, REQ-22) Given a session killed with SIGKILL during development,
  when another specification starts and the first command is repeated, then both sessions open, and
  the first continues in its recorded worktree from its recorded stage.
- [ ] **AC-09** (REQ-20, REQ-22, REQ-23, REQ-24) Given a session killed after storing a pending
  merge effect, when another specification develops and then tries to merge, then development and
  commits succeed, a merge into the same base is refused naming the pending delivery, a merge into
  a different base is allowed, and after reconciliation the refused merge succeeds.
- [ ] **AC-10** (REQ-25) Given an unreadable delivery record, when a running session continues
  development and a new delivery starts, then the first proceeds and the second is refused naming
  the file.
- [ ] **AC-11** (REQ-27) Given a base that advanced over a reviewed path, when the run re-plans,
  then no merge request is sent and the paths are named.
- [ ] **AC-12** (REQ-28, REQ-60) Given a merge commit whose first parent advanced past the planned tip,
  when the result is reconciled, then the effect is settled for a disjoint advance with the
  recomputed tree, the accepted intent names the actual tip and tree, and the effect stays
  unresolved for any other tree.
- [ ] **AC-47** (REQ-68, REQ-69) Given the case of AC-12 with an enabled testing policy, when the
  effect is settled, then other runs can merge into the base, the delivery accepts the merge only
  after the candidate check passes on the actual tree, resume keeps the state, and a failed check,
  whether by an assertion, another exception or a collection error, stops it with
  `merged-candidate-failed`.
- [ ] **AC-13** (REQ-29) Given a base that moves during each candidate check, when the third check
  is invalidated, before or after the first plan, then the run stops with `base-moving` and holds no
  integration lock.
- [ ] **AC-14** (REQ-30, REQ-31) Given two specifications that both record entries for shared
  knowledge files, when both are delivered, then neither stack changes such a file and the final
  base contains the entries of both.
- [ ] **AC-15** (REQ-32) Given a recorded replacement whose original text changed on the base, when
  Finalization applies it, then it writes nothing for that entry and requires a new reviewed delta.
  Given a recorded anchor that the base no longer contains, then a reviewed replacement with another
  anchor or operation resolves the conflict. Given an absent `## Done` section, then an entry for it
  creates the section once, also when two runs do so.
- [ ] **AC-16** (REQ-33, REQ-34, REQ-61) Given an open closure pull request and a base that advanced
  over its shared knowledge files, when closure continues, then a new branch and pull request carry
  the rebuilt delta, the merged tree contains the entries of both runs and every archived file, links of both
  archived tasks and specifications in link files resolve, the Finalization journal is unchanged, the old pull request is closed, its branch remains, and no
  forced push occurs. The same result follows when the process is killed after each stored attempt
  state and resumed.
- [ ] **AC-17** (REQ-35) Given two processes that reserve a number of the same kind at the same
  moment, when both finish, then the numbers differ and exceed every number in local branches,
  origin branches and untracked files of all worktrees.
- [ ] **AC-18** (REQ-36) Given a base that gained the same number under another name, when the stack
  integrates, then it stops with `number-collision` before a merge request.
- [ ] **AC-19** (REQ-37, REQ-38) Given a damaged restack, composite or Finalization record scoped
  to one worktree, when a command in another worktree is checked, then its decision equals the
  decision without the damaged record. A damaged unscoped record keeps the current decision.
- [ ] **AC-20** (REQ-37) Given a valid scoped journal, when a forced push, rebase or branch
  deletion is checked from another worktree, then the hook does not accept that journal.
- [ ] **AC-21** (REQ-39, REQ-40) Given the delivered workflows and scripts, when the contract checks
  run, then they find no stash use and no write of repository-wide configuration other than branch
  upstreams.
- [ ] **AC-22** (REQ-41, REQ-66, REQ-67) Given a main checkout on the base branch, when Finalization runs in
  a spec worktree below a registered project without a production scope, then the real hook allows
  its planned local and remote branch deletions, it completes on the home branch at the pinned tip,
  and the local base branch does not move. The unscoped receipt directory contains a completed
  version 1 receipt for the main checkout and one for a removed worktree.
- [ ] **AC-23** (REQ-42, REQ-43) Given a runbook with a setup command, when a worktree is created,
  then the command runs there; a failing command stops the run and retains the worktree; a runbook
  without one yields `environment: not configured`.
- [ ] **AC-24** (REQ-44, REQ-45) Given an ignored `.env` in the main checkout, when the first
  worktree is created, then the output names the file and the root-command warning, and the
  worktree contains no such file.
- [ ] **AC-25** (REQ-46, REQ-47) Given a confirmed closure and a clean worktree with ignored
  evidence, when cleanup runs, then the archived copies match by digest and the worktree is gone.
- [ ] **AC-26** (REQ-48) Given a worktree with a tracked edit, an untracked file, an unmerged
  commit, an unknown ignored file, or an adopted worktree, when cleanup runs, then in each case it
  remains with all its files and the output names its path and the condition.
- [ ] **AC-27** (REQ-03, REQ-49, REQ-50) Given delivery records written by the version before this
  change at each stage, when the new version lists and resumes them, then each opens in its
  recorded checkout with its receipts and intent unchanged.
- [ ] **AC-28** (REQ-12, REQ-51) Given a process running the earlier session code, when it holds
  its lock, then a new session is refused with `legacy-session-active`; when a new session is open,
  the earlier code is refused. Given complete and abandoned records with the new optional fields
  and no open session, then the earlier code lists no blocker and opens a new session.
- [ ] **AC-29** (REQ-52, REQ-53) Given an open session in a registered project, when deployment
  starts with or without `--force`, then it stops before its first write and names the project;
  while deployment runs, a new session is refused.
- [ ] **AC-30** (REQ-54) Given an active task that exists only in a linked worktree, when
  deployment plans its changes, then the project counts as active.
- [ ] **AC-31** (REQ-55) Given open sessions in two worktrees, when CodeGraph prepares both roots
  from inside and outside those sessions, then both indexes are built, and concurrent builds for
  one root do not overlap.
- [ ] **AC-32** (REQ-02) Given a run started in a suitable linked worktree, then it is used and
  recorded as not created by the run; given one with a dirty tracked file, then a spec worktree is
  created and the dirty one is unchanged.
- [ ] **AC-33** (REQ-04, REQ-07, REQ-09, REQ-10) Given an occupied target path, a missing recorded
  worktree, a tracked `.worktrees/` path or an untracked `.ai/`, when a run starts, then it stops
  before any write and names the cause; given a specification that exists only in its spec
  worktree, then it is resolved there.
- [ ] **AC-34** (REQ-08) Given `--in-place` or a multi-repository project, when a run starts, then
  no worktree is created and a second session in the same checkout gets `worktree-busy`.
- [ ] **AC-35** (REQ-21) Given processes that request overlapping lock sets in opposite argument
  order, when each of four processes makes 25 attempts, then every attempt ends with success or a
  refusal within 60 seconds in total and no process remains blocked.
- [ ] **AC-36** (REQ-59) Given a delivery between two draft writes, when another run merges into the
  base and the reference is fetched, then the next draft write, a resumed session and development
  all succeed from the recorded starting tip.
- [ ] **AC-37** (REQ-65) Given a Finalization with knowledge edits in its worktree, when the base
  advances, then Finalization completes on its pinned tip without a refresh.
- [ ] **AC-48** (REQ-67, REQ-70) Given two phases of one specification finalized one after the other,
  once with the worktree removed between them and once with it kept, when the second phase plans its
  deletions, then the hook allows them in both cases. Given a cleanup killed after each of its
  steps, then a repeated cleanup completes and the archive holds every scoped record.
- [ ] **AC-46** (REQ-67) Given an unreadable or malformed unscoped receipt, or an invalid receipt that
  names the spec worktree, when a deletion is checked there, then the hook does not allow it.
- [ ] **AC-38** (REQ-66) Given a version 2 receipt, when the current branch, its tip, the journal
  root, the common directory or a candidate tip differs from the record, or the integration tip is
  not reachable from the remote-tracking base, then the hook does not allow the deletion. Version 1
  decisions stay unchanged.
- [ ] **AC-39** (REQ-24) Given a pending retarget of one delivery, when another run requests a
  publication or closure branch that names the same pull request or branch, then it is refused, and
  its merge of another pull request into the same base is allowed.
- [ ] **AC-40** (REQ-56) Given a recorded worktree whose directory is gone and a pending merge
  effect, when the owner authorizes re-creation, then the worktree exists at the same path, the
  record is unchanged, recovery settles the effect, and other merges into that base are allowed.
- [ ] **AC-41** (REQ-57) Given a drafted uncommitted specification in a spec worktree and an advanced
  base, when a delivery starts, then the home branch is at the live tip and the specification bytes
  are unchanged; given a committed divergence, then it stops with `workspace-diverged`.
- [ ] **AC-42** (REQ-58) Given a multi-repository project, when two processes start the same
  specification with different repository sets, then the second gets `spec-busy`.
- [ ] **AC-43** (REQ-62) Given a base that moves over closure paths after each rebuild, when the
  third rebuild is invalidated, then the run stops with `base-moving` and resume can continue.
- [ ] **AC-44** (REQ-63, REQ-64) Given a task with an unscoped restack journal, when the new version
  resumes it, then the same file is updated and the hook accepts its planned commands; given a
  second matching scoped record, then the hook does not accept them.
- [ ] **AC-45** (REQ-47) Given a confirmed closure after one and after two rebuilds, with the first closure commit
  published in one case and never published in the other, when cleanup runs, then the superseded
  branch does not prevent the removal of the worktree; a superseded commit with a spec-owned blob
  that the merged closure lacks does prevent it.

## Traceability

| Requirements | Criteria |
|---|---|
| REQ-01, REQ-05, REQ-06, REQ-11 | AC-01 |
| REQ-02 | AC-32 |
| REQ-03 | AC-08, AC-27 |
| REQ-04, REQ-07, REQ-09, REQ-10 | AC-33 |
| REQ-08 | AC-34 |
| REQ-12, REQ-51 | AC-28 |
| REQ-13 | AC-01, AC-03 |
| REQ-14 | AC-01, AC-02 |
| REQ-15, REQ-26 | AC-04 |
| REQ-16 | AC-04, AC-05 |
| REQ-17 | AC-04, AC-06 |
| REQ-18 | AC-07 |
| REQ-19 | AC-02, AC-03 |
| REQ-20, REQ-22 | AC-08, AC-09 |
| REQ-21 | AC-35 |
| REQ-23 | AC-09 |
| REQ-24 | AC-09, AC-39 |
| REQ-25 | AC-10 |
| REQ-27 | AC-11 |
| REQ-28 | AC-12 |
| REQ-67 | AC-22, AC-46, AC-48 |
| REQ-70 | AC-48 |
| REQ-68, REQ-69 | AC-47 |
| REQ-29 | AC-13 |
| REQ-30, REQ-31 | AC-14 |
| REQ-32 | AC-15 |
| REQ-33, REQ-34, REQ-61 | AC-16 |
| REQ-35 | AC-17 |
| REQ-36 | AC-18 |
| REQ-37 | AC-19, AC-20 |
| REQ-38 | AC-19 |
| REQ-39, REQ-40 | AC-21 |
| REQ-41 | AC-22 |
| REQ-42, REQ-43 | AC-23 |
| REQ-44, REQ-45 | AC-24 |
| REQ-46 | AC-25 |
| REQ-47 | AC-25, AC-45 |
| REQ-48 | AC-26 |
| REQ-49, REQ-50 | AC-27 |
| REQ-52, REQ-53 | AC-29 |
| REQ-54 | AC-30 |
| REQ-55 | AC-31 |
| REQ-56 | AC-40 |
| REQ-57 | AC-41 |
| REQ-58 | AC-42 |
| REQ-59 | AC-36 |
| REQ-60 | AC-12 |
| REQ-62 | AC-43 |
| REQ-63, REQ-64 | AC-44 |
| REQ-65 | AC-37 |
| REQ-66 | AC-22, AC-38 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Scripts and the hook run from the source checkout, so updating that checkout activates the change before deployment and can mix versions in a running session | Undefined behavior of live deliveries | High without a procedure | Develop in a separate worktree. Update the source checkout only after the rollout check in Notes |
| Unregistered projects or private copies of the scripts are invisible to deployment | An active old session is not listed | Medium | The gate still excludes both versions. The rollout check also lists session processes |
| A dead delivery with a pending merge blocks merges into its base | Other runs finish development but cannot merge | Low | The refusal names the delivery and its resume command. Recovery follows the existing contract |
| Root-level tools scan `.worktrees/` | Duplicate tests or lint results in the main checkout | Medium | Warning at first creation. The owner adds an exclusion |
| Deferred knowledge files lag behind the work in progress | Another run does not see a planned change | Medium | Each task directory and `--locks` show active work. Real conflicts are checked before a merge |
| Changes to hook record lookup | A weaker or stricter rail | Low | AC-19, AC-20 and the full git-rails suite |

## Assumptions

- A-01 | Location of lock files | Resolved: a new directory in the Git common directory | Source: comparable stores in `.ai/context/environment.md` | Reversible: yes
- A-02 | Integration wait limit | Resolved: 1200 seconds, longer than the 900-second reconciliation budget a holder may use | Source: `scripts/delivery_controller.py:32` | Reversible: yes
- A-03 | Projects with an untracked knowledge base | Resolved: explicit `--in-place`, because a new worktree would not contain `.ai/` | Source: ADR-0002, ADR-0012 | Reversible: yes
- A-04 | Home branch after cleanup | Resolved: retained and reported, because deletion needs owner approval | Source: `rules/contract-git-flow.md` Safety rails | Reversible: yes
- A-05 | Closing a superseded closure pull request | Resolved: allowed inside the closure publication authority of `/deliver-spec` | Source: best practice, smallest reversible choice; a closed pull request can be reopened | Reversible: yes
- A-06 | Missing `.env` | Resolved: report and continue; the owner places the file | Source: owner request | Reversible: yes
- A-07 | Repeated base movement | Resolved: stop after three invalidated candidate checks, the number of provider attempts already allowed | Source: `rules/contract-delivery.md` Protected publication | Reversible: yes
- A-09 | Closure retries | Resolved: three rebuilds per invocation, as in A-07 | Source: best practice, smallest reversible choice | Reversible: yes
- A-10 | Finalization while the base moves | Resolved: pin one tip and reconcile at closure, because a refresh over knowledge edits is refused | Source: `scripts/finalization_evidence.py:2806` | Reversible: yes
- A-08 | Standalone workflows without a specification | Resolved: they write in the current checkout under its worktree lock | Source: owner request, which requires a worktree per specification | Reversible: yes

## Decisions

- D-01 | Kernel `flock` locks for worktree, specification and integration, plus the existing lock file as a shared compatibility gate | Overrides: the exclusive ownership of the Git common directory in ADR-0038 and the single writer lease in ADR-0050 | Rationale: the kernel frees locks after a crash and both versions exclude each other | Follow-up: ADR-0062. Rejected: an owner registry with PID and heartbeat, because liveness after a crash is a guess; a clone per specification, because records, numbers and merge locks would need another shared place
- D-02 | Worktrees in `<repo>/.worktrees/<spec-stem>`, hidden by `info/exclude` | Overrides: none | Rationale: git-rails and telemetry already cover directories inside the registered root; Finalization deletions there need C-10 | Follow-up: none. Rejected: a sibling directory, because worktrees there are outside git-rails in projects without a production scope
- D-03 | Shared knowledge files are written at closure on a fresh base | Overrides: the update steps in `/discovery-finalize`, `/execution-finalize` and `/validation-finalize` for runs in a spec worktree | Rationale: most deliveries change these files, so stacks would always overlap | Follow-up: update those workflows. Rejected: merging the base into the stack, because it changes reviewed heads; one file per specification with generated indexes, because it changes the format in every project

## Clarifications

### Session 2026-12-25

- Q: Which lock design, worktree location and treatment of shared knowledge files should be used? → A: The recommended option for all three, recorded as D-01, D-02 and D-03.
- Q: How can tests and linters enter a nested worktree? → A: Tools that walk the file system from the repository root may include it. The run warns and does not edit project configuration (REQ-45).

## Open Questions

None.

## Notes

- Relation to specification 027: it keeps parallel subtasks inside one specification and excludes
  independent runs. Its statement that it is the sole active specification for parallelism needs
  a reference to this one. Its coordinator holds the spec lock and the worktree locks of its
  workers.
- Rollout: implement in a separate worktree and leave the source checkout unchanged. Before the
  source checkout is updated, list held gates in registered projects and running
  `delivery-session.py` processes. If any exist, stop and report them to the owner. Do not end
  processes, edit records or delete locks. After owner approval, update the source checkout and run
  `scripts/sync.sh`. Both need separate approval from the merge.
- Rollback: first complete or abandon every delivery that the new version started or resumed, and
  check that no gate is held. Then restore the previous revision of the source checkout and
  synchronize again. The previous version opens new sessions beside complete and abandoned records
  with the new optional fields. It is not a supported way to continue an unfinished delivery from a
  spec worktree: it refuses while another record has an intent, and its Finalization needs the base
  branch checked out. If an unfinished delivery must survive, fix forward instead. Remaining spec
  worktrees are ordinary Git worktrees.
- Implementation hint, not binding: subtasks could be locks and overlap rules; provisioning and
  number reservation; integration lock and re-planning; Finalization on the home branch; knowledge
  deltas and closure rebuild; scoped hook records; cleanup and environment; CodeGraph, deployment
  and documentation.
- Tests required by the owner map to these criteria: concurrent commits AC-01,
  repeated specification AC-02, one worktree AC-03, concurrent merges AC-04, killed processes AC-08
  and AC-09, unresolved operation AC-09, numbers AC-17, dirty worktree AC-26, old record AC-27.

## Readiness Checklist

| # | Result | Reason |
|---|---|---|
| 1 | PASS | The Goal is one paragraph that states the outcome |
| 2 | PASS | Exclusions are listed in Out of Scope |
| 3 | PASS | Each requirement has a stable id and one EARS behavior |
| 4 | PASS | A script compared the requirement ids in the criteria with the Traceability table in both directions |
| 5 | PASS | All criteria are invariants without snapshot patterns; the independent review found them binary |
| 6 | PASS | Limits and verification methods are stated |
| 7 | PASS | Data Model and contracts C-1 to C-12 |
| 8 | PASS | Edge Cases covers concurrency, crashes, damaged records and moved bases |
| 9 | PASS | Gaps are recorded as assumptions or decisions |
| 10 | PASS | No open question remains |
| 11 | PASS | Citations were checked by the author and the independent review |
| 12 | PASS | Terms are defined in Terminology |
| 13 | FAIL | About eight subtasks, several of them large, across locks, Finalization, git-rails and deployment. A split is possible after locks, provisioning and the integration lock, but that part alone could not close a delivery from a worktree |
| 14 | PASS | Review: 4 rounds, score 97/100, critic: sub-agent, open: none after three minor wording fixes made without another round |

Verdict: READY WITH RESERVATIONS. Check 13: the size raises review effort and regression risk, most of
all in the git-rails and Finalization changes.
