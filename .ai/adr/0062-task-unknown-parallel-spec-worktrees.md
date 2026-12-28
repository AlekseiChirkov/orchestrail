# ADR-0062: Parallel specifications in separate worktrees with narrow locks

## Status

Provisional

## Date

2026-12-25

## Related Task

- Task: direct owner request; specification `.ai/specs/completed/044-parallel-spec-worktrees.md`
- Related files: `scripts/delivery_state.py`, `scripts/delivery-session.py`,
  `scripts/delivery_controller.py`, `scripts/delivery_closure.py`,
  `scripts/finalization_evidence.py`, `scripts/codegraph_cache.py`, `scripts/sync.sh`,
  `hooks/git_rails.py`, `rules/contract-phase-control.md`, `rules/contract-delivery.md`,
  `rules/contract-delivery-recovery.md`

## Summary

Each specification runs in its own worktree inside the repository root. The one long lease on the Git
common directory is replaced by locks for the worktree, the specification and the integration into one
base branch. The specification holds the full contract. This record holds the choices and their
effect on earlier decisions.

## Context

A delivery holds an exclusive lock in the Git common directory until it ends, so it stops writers in
every worktree of the repository for hours. An unresolved operation of one delivery also refuses all
others. Removing the lock alone is not enough: shared knowledge files overlap in almost every pair
of deliveries, Finalization needs the base branch checked out, and its deletion receipts are bound to
that checkout.

## Decisions

### Decision 1: Kernel locks with a compatibility gate

- Decision: exclusive `flock` locks for one worktree, one specification, and one origin and base
  branch, plus a short allocation lock. New sessions hold the existing lock file in shared mode.
- Reason: the kernel releases locks when a process dies. Earlier sessions take the same file
  exclusively, so the two versions exclude each other during rollout and rollback.
- Rejected: an owner registry with PID and heartbeat, because liveness after a crash is a guess.
- Rejected: a clone per specification, because records, numbers and merge locks would need another
  shared place.

### Decision 2: The integration lock covers only the merge

- Decision: it is held for the final fresh check, the merge request and the confirmation, not during
  development, tests, review or waiting for checks. A lost merge result blocks later merges into that
  base through its delivery record.
- Reason: this orders merges without extending one run's wait to the others.

### Decision 3: Worktrees inside the repository root

- Decision: `<repo>/.worktrees/<spec-stem>`, hidden by `info/exclude`.
- Reason: git-rails and telemetry cover directories inside a registered root.
- Rejected: a sibling directory, because git-rails does not govern it in projects without a
  production scope.

### Decision 4: Shared knowledge files change at closure

- Decision: a run records deltas in its task and renders them on the current base at closure. If the
  base moves again, the closure is rebuilt from its first commit on a new branch.
- Reason: reviewed heads stay unchanged and no forced push is needed.
- Rejected: merging the base into the stack, because it changes reviewed heads.
- Rejected: one file per specification with generated indexes, because it changes the format in
  every project.

### Decision 5: Finalization separates its checkout from the integration branch

- Decision: Finalization in a spec worktree runs on an unpublished home branch at a pinned base
  commit. A version 2 hook receipt binds that branch, and the other deletion checks remain.
- Reason: Git allows a branch in one worktree only, and the owner's checkout must not change.

## Effect on earlier decisions

These changes take effect when this record is accepted. Until then the earlier records govern.

| Record | Change |
|---|---|
| ADR-0038 | Exclusive ownership of the physical Git common directory is replaced by Decisions 1 and 2. Authority, evidence and publication rules remain. |
| ADR-0050 | The single writer lease becomes the locks of Decision 1, and an unresolved record blocks only overlapping work. Recovery and abandonment rules remain. |
| ADR-0025, ADR-0031, ADR-0045 | Finalization can use a home branch and `origin/<base>` as in Decision 5. Evidence, lease and cleanup checks remain. |
| ADR-0017 | Restack, composite and Finalization records gain a worktree scope. The rail policies remain. |
| ADR-0054 | The composite journal gains a worktree scope. The sequential model remains. |
| ADR-0046 | The CodeGraph cache no longer borrows the exclusive lease. |
| ADR-0028 | Deployment holds the compatibility gate of every registered project while it writes. |
| ADR-0026 | Specification numbers are reserved under a lock. The format remains. |

ADR-0004 and the principle of one writer per shared file remain: work inside one specification is
sequential, and shared files are written once, at closure.

## Consequences

- Different specifications can be developed and reviewed at the same time in one repository.
- Shared knowledge files lag behind work in progress until closure.
- Projects with an untracked knowledge base and multi-repository projects run in place.
- An unfinished delivery of the new version must be completed or abandoned before rollback.
- Tools that scan the repository root may need an exclusion for `.worktrees/`.
- Different clones and machines are coordinated only by the checks before a merge.

## Verification

Not yet verified — decision recorded before implementation completed.

## References

- Related specification: `.ai/specs/completed/044-parallel-spec-worktrees.md`
- Adjacent program: `.ai/specs/completed/027-parallel-execution-program.md`
