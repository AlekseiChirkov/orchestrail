## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Closure verification | validate candidates → bind the response or receipt to journal, state and archive → build the fact set → derive delivery status → bind corrections → compare with the existing acceptance | — | reviewed | @session-default |
| T-02 | Event registry and leases | open the private registry → register by fact inclusion → lease with a fresh token → store results before acknowledgement → recover expiry and effects → prove crash and race safety | — | reviewed | @session-default |
| T-03 | Assignment sweep | validate roster and signals → build project-scoped review keys → report gaps and expiry → propose cursors → link verified closures → refresh the pinned digests | — | reviewed | @session-default |
| T-04 | Observer reconciliation | read the owner policy → verify and register every authorized closure → store reviews with cursors → link closures → report status → add the command → verify end to end | T-01, T-02, T-03 | reviewed | @session-default |
| T-05 | Optional hints and guide | add the separate hint script → prove isolation from the delivery → extend both workflows → write the guide → register the suites and references → recheck cleanup and stacked merges | T-04 | reviewed | @session-default |
| T-06-fix-reopened-finish-evidence | Evidence of a reopened finish and physical checkout paths | reproduce two finishes at one place → choose the archive by digest → name a checkout that is not physical → complete the guide → test the steps for a late owner | T-05 | reviewed | @session-default |
| T-07-fix-reviewed-audit-record | Reviewed audit record of retained names | observe the failing check → leave out the ten reviewed rows → set the digest → show that other changes still fail | T-05 | reviewed | @session-default |

## Execution Strategy

T-01, T-02 and T-03 have no dependency on each other and no common file. They can run at the same time in separate worktrees once the shapes in the parent design are frozen. T-04 follows after all three, and T-05 follows T-04. The delivered history stays in table order. Quick focused checks run in each leaf. Heavy suites run once after T-05.

The suites are registered only by T-05, so the runner definition check fails on the intermediate branches. This is expected and is not repaired earlier.

Cross-repository dependencies: none

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | A trusted finish is one decision over several formats, separate from storage. |
| T-02 | leaf | S1=12, S2=1, S3=1, S4=false, S5=1 | Uniqueness, order, leases and crash safety share one file format and one lock. |
| T-03 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | A pure judgment of producer sequences with its own keys and no proof logic. |
| T-04 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | One owner operation joins the three interfaces and proves the combined behavior. |
| T-05 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | The critical path and all shared files change last, under one isolation proof. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-01 and T-02 | rejected | separate-results, incompatible-files | Verification reads foreign evidence. The registry orders finished proofs and never opens that evidence. The specification names two modules. |
| B-2 | split | T-02 into registration and leases | rejected | one-result, no-independent-verification | A superseding registration invalidates a lease in the same transaction, so neither half can be accepted alone. |
| B-3 | split | T-03 and T-04 | chosen | separate-acceptance, architectural-boundary | The sweep is pure and belongs to the closure module by specification. Persistence belongs to the registry owner. |
| B-4 | split | T-04 into proof pass and sweep storage | rejected | one-result | The recovery criterion needs both in one pass over one registry revision. |
| B-5 | merge | T-04 and T-05 | rejected | incompatible-risk, separate-results | Recovery without hints must be proven before two critical workflows change. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-01, T-02, T-04 | T-04 |
| AC-02 | T-01, T-04 | T-04 |
| AC-03 | T-01, T-04, T-05 | T-05 |
| AC-04 | T-01, T-04 | T-04 |
| AC-05 | T-01, T-02, T-04 | T-04 |
| AC-06 | T-01, T-04 | T-04 |
| AC-07 | T-02 | — |
| AC-08 | T-01, T-02, T-04 | T-04 |
| AC-09 | T-04, T-05 | T-05 |
| AC-10 | T-01, T-04 | T-04 |
| AC-11 | T-02, T-04 | T-04 |
| AC-12 | T-02, T-04 | T-04 |
| AC-13 | T-03, T-04 | T-04 |
| AC-14 | T-03, T-04 | T-04 |
| AC-15 | T-03, T-04 | T-04 |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| closure-proof | T-01 | T-04 | INV-1 | T-04 |
| event-registry | T-02 | T-04, T-05 | INV-2 | T-05 |
| assignment-sweep | T-03 | T-04 | INV-3 | T-04 |
| observer-pass | T-04 | T-05 | INV-4 | T-05 |
