# Plan — parallel specifications in separate worktrees

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Session locks and compatibility gate | Add the lock module with private files, shared and exclusive kernel locks and holder descriptions → Replace the exclusive lease in every session mode with gate, specification lock and worktree lock in contract order → Return refusal codes and holder fields through the session protocol | — | not-started | @session-default |
| T-02 | Overlap rules for unresolved records | Add one overlap decision that every session mode uses → Admit only resume or recovery for the owning delivery → Limit the effect of an unreadable record to new deliveries and merges | T-01 | not-started | @session-default |
| T-03 | Worktree provisioning and environment | Add the workspace record with one writer under the specification lock → Create a worktree and home branch from the fetched base and hide its directory → Adopt a suitable linked worktree and refuse unsuitable ones without changes | T-02 | not-started | @session-default |
| T-04 | Number reservation | Collect numbers from worktrees, local branches, origin branches and reservations → Reserve the next number durably under the allocation lock → Expose the reservation command | T-03 | not-started | @session-default |
| T-05 | Integration lock and moved base | Add acquire and release with the wait limit and pending-effect guard → Require the lock for merge publication → Refuse merges and publications that overlap a pending effect | T-04 | not-started | @session-default |
| T-06 | Knowledge deltas and rendering | Define and validate the delta file → Apply each operation to its allowed files → Report conflicts without writing | T-05 | not-started | @session-default |
| T-07 | Worktree-scoped restack and composite records | Resolve the scoped store from the physical worktree path → Read scoped and unscoped records for the current worktree → Continue an existing unscoped record in place | T-06 | not-started | @session-default |
| T-08 | Finalization from a spec worktree | Record the checkout branch separately from the integration target → Pin the verified live tip and keep it while the base advances → Plan the home branch switch and fast-forward | T-07 | not-started | @session-default |
| T-09 | Closure on a moving base | Commit the first closure on the pinned tip → Store attempts with parent, tree and state → Restore specification-owned paths and render shared files on the live tip | T-08 | not-started | @session-default |
| T-10 | Worktree cleanup | Check every condition without writing → Copy and verify evidence and move scoped hook records → Remove the worktree without force | T-09 | not-started | @session-default |
| T-11 | CodeGraph builds beside open sessions | Take the gate in shared mode for a build → Rely on the entry lock for one root → Ignore the borrowed descriptor setting | T-10 | not-started | @session-default |
| T-12 | Deployment gate | Add the gate command that runs one child → Run every write step of synchronization below it → Report missing paths and gate child repositories | T-11 | not-started | @session-default |
| T-13 | Workflows, rules and documentation | Add failing contract checks for the new wording → Provision and record the workspace at workflow entry → Record deltas instead of writing shared knowledge files in spec worktrees | T-12 | not-started | @session-default |

## Execution Strategy
Strictly sequential in the listed order on one stacked branch per subtask. Each unit starts from the reviewed tip of the previous one because most units change the session or controller modules.

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-03 | — |
| AC-02 | T-01 | — |
| AC-03 | T-01 | — |
| AC-04 | T-05 | — |
| AC-05 | T-05 | — |
| AC-06 | T-05 | — |
| AC-07 | T-05 | — |
| AC-08 | T-02 | — |
| AC-09 | T-02, T-05 | T-05 |
| AC-10 | T-02 | — |
| AC-11 | T-05 | — |
| AC-12 | T-05 | — |
| AC-13 | T-05 | — |
| AC-14 | T-09, T-13 | T-13 |
| AC-15 | T-06 | — |
| AC-16 | T-09 | — |
| AC-17 | T-04 | — |
| AC-18 | T-04, T-05 | T-05 |
| AC-19 | T-07, T-08 | T-08 |
| AC-20 | T-07 | — |
| AC-21 | T-13 | — |
| AC-22 | T-08 | — |
| AC-23 | T-03 | — |
| AC-24 | T-03 | — |
| AC-25 | T-10 | — |
| AC-26 | T-10 | — |
| AC-27 | T-02 | — |
| AC-28 | T-01 | — |
| AC-29 | T-12 | — |
| AC-30 | T-12 | — |
| AC-31 | T-11 | — |
| AC-32 | T-03 | — |
| AC-33 | T-03 | — |
| AC-34 | T-03 | — |
| AC-35 | T-01 | — |
| AC-36 | T-02 | — |
| AC-37 | T-08 | — |
| AC-38 | T-08 | — |
| AC-39 | T-05 | — |
| AC-40 | T-03 | — |
| AC-41 | T-03 | — |
| AC-42 | T-03 | — |
| AC-43 | T-09 | — |
| AC-44 | T-07 | — |
| AC-45 | T-10 | — |
| AC-46 | T-08 | — |
| AC-47 | T-05 | — |
| AC-48 | T-08, T-10 | T-10 |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| session-locks | T-01 | T-03, T-04, T-05, T-11, T-12 | INV-1 | T-12 |
| record-overlap | T-02 | T-05 | INV-2 | T-05 |
| workspace-record | T-03 | T-10, T-12, T-13 | INV-3 | T-13 |
| number-collision | T-04 | T-05 | INV-4 | T-05 |
| knowledge-rendering | T-06 | T-08, T-09 | INV-5 | T-09 |
| scoped-records | T-07 | T-08, T-10 | INV-6 | T-10 |
| closure-attempts | T-09 | T-10 | INV-7 | T-10 |

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | The lock primitive is the base of every later unit |
| T-02 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | The decision is testable without worktrees or merges |
| T-03 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | Provisioning has its own record and lifecycle |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Numbers are independent of worktree lifecycle |
| T-05 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Merging is the only shared critical section |
| T-06 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | Rendering is pure and used by two later units |
| T-07 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | The hook change is verified before Finalization uses it |
| T-08 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | This is the highest-risk change to protection code |
| T-09 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | Rebuild depends on rendering, Finalization and the integration lock |
| T-10 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | Removal is irreversible and needs its own evidence |
| T-11 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | The cache is a separate component |
| T-12 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Deployment safety is verified on isolated homes |
| T-13 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | Readers change after the behaviour exists |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-07, T-08 | rejected | incompatible-risk, separate-results | Restack and composite records change separately from deletion receipts, and each hook change needs its own review |
| B-2 | merge | T-11, T-12 | rejected | separate-results | Index builds and deployment have different entry points and tests |
| B-3 | merge | T-01, T-02 | rejected | separate-results, intermediate-gate | Lock exclusion with earlier code is verified before the rules for unresolved records are relaxed |
| B-4 | split | T-13 | rejected | one-result, no-independent-verification | The workflow texts are accepted together by the contract checks |
