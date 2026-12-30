## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Obligation map and source ownership | validate the input → add the source reader → derive loads and conditions → merge the author and review lists → reject conflicting owners → register the suite | — | reviewed | @session-default |
| T-02 | Reading receipts, task pin and transfers | match receipts to scope and live bytes → check earlier phases → verify the pin → count transfers → return the before decision | T-01 | reviewed | @session-default |
| T-03 | Acceptance evidence and arm comparison | validate evidence → require independent proof for each obligation → reconcile the review list → build the coverage record → compare two arms with the sealed baseline | T-02 | reviewed | @session-default |
| T-04 | Change expansion and separate routes | link changes to interfaces → expand consumer restrictions → apply the documentation and code tables → recheck after a finding | T-03 | reviewed | @session-default |
| T-05 | Coverage command and guidance | pin existing operations → add the command with a live reader → map exit codes → document use and rollback → verify end to end | T-04 | reviewed | @session-default |
| T-06-fix-dependency-sections | Dependencies across spellings of one section | reproduce the stale evidence with two spellings → decide containment from the resolved sections → keep an unread section conservative → check all other section comparisons | T-05 | reviewed | @session-default |

## Execution Strategy

Sequential table order. The first four leaves extend one module and every leaf extends one standalone suite, so each depends on its predecessor. Ownership comes first, then delivery of material, evidence, change expansion and the command. Quick focused checks run in each leaf. Heavy suites run once after T-05.

Cross-repository dependencies: none

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Ownership and applicability have their own inputs and conflicts before any receipt exists. |
| T-02 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Delivery of current material to one role is one decision, made before an action. |
| T-03 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Both the after decision and the arm comparison judge evidence against the independent list. |
| T-04 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Fixed tables and interface links expand the map from actual changes. |
| T-05 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Live reading, exit codes and unchanged existing operations form one public boundary. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-02 and T-03 | rejected | separate-results, incompatible-risk | A receipt proves delivery only. The specification keeps the before and after decisions separate. |
| B-2 | split | T-03 into evidence and arm comparison | rejected | one-result | The comparison reads the coverage record and applies the same independent list. Both fail for the same missing verdict. |
| B-3 | split | T-04 and T-05 | chosen | separate-acceptance, architectural-boundary | Expansion is pure. The command opens files and must keep existing operations unchanged. |
| B-4 | merge | T-01 and T-05 | rejected | incompatible-files, incompatible-risk | The engine is shared with a later specification and is changed only once the transform is reviewed. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-01 | — |
| AC-02 | T-01, T-05 | T-05 |
| AC-03 | T-04 | — |
| AC-04 | T-04 | — |
| AC-05 | T-02 | — |
| AC-06 | T-03, T-05 | T-05 |
| AC-07 | T-04 | — |
| AC-08 | T-02 | — |
| AC-09 | T-03, T-05 | T-05 |
| AC-10 | T-02 | — |
| AC-11 | T-02 | — |
| AC-12 | T-02, T-05 | T-05 |
| AC-13 | T-03 | — |
| AC-14 | T-03, T-05 | T-05 |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| source-reader | T-01 | T-05 | INV-1 | T-05 |
| obligation-map | T-01 | T-02, T-04 | INV-2 | T-04 |
| reading-view | T-02 | T-03, T-04 | INV-3 | T-04 |
| coverage-record | T-03 | T-04, T-05 | INV-4 | T-05 |
| change-expansion | T-04 | T-05 | INV-5 | T-05 |
