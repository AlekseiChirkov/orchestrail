## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Targeted query and continuation | validate the request → authorize before any source read → resolve one heading → cut safe pages → bind and check the cursor → describe captured output | — | reviewed | @session-default |
| T-02 | Boundary checks and first assessment | keep the mandatory set → revalidate receipts at four boundaries → filter a blind handoff → admit one optional lookup → charge transfers | — | reviewed | @session-default |
| T-03 | Diagnostic read pairs | validate actual reads → group by the full key → exclude required and ambiguous reads → build the replay fixture → total excess bytes and time | — | reviewed | @session-default |
| T-04 | Commands, guidance and rollback | pin existing operations → add the live source and `evidence query` → add the boundary and reads commands → register suites → document use → compare with full reading | T-01, T-02, T-03 | reviewed | @session-default |
| T-05-fix-boundary-sources | Run logs closed to the boundary check and a complete guide | reproduce the different answers for a run log → use the existing rule → correct the guide → test one example from pages to a read | T-04 | reviewed | @session-default |

## Execution Strategy

T-01, T-02 and T-03 have separate modules and suites and can run at the same time, each in its own worktree. They need only the shapes frozen in the parent state. T-04 owns every shared file and starts after all three are reviewed. Finished leaves are replayed onto the reviewed tip in table order, so the delivered history is linear. Quick focused checks run in each leaf. Heavy suites run once after T-04.

Cross-repository dependencies: none

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | Access, exact bytes and continuation form one security boundary that fails as a whole. |
| T-02 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | These decisions judge receipts and handoffs, not source excerpts, and are accepted without the query. |
| T-03 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | The diagnosis works on finished records only and has consumers outside this specification. |
| T-04 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | Live files, exit codes, shared engines and guidance are accepted together after the decisions exist. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-01 and T-02 | rejected | separate-results, incompatible-risk | The query returns source bytes. The boundary check judges receipts and handoffs and returns no source text. |
| B-2 | merge | T-02 and T-03 | rejected | separate-results, incompatible-risk | A boundary decision can stop work. Read pairs are a diagnosis of finished work and change nothing. |
| B-3 | split | T-01 into lookup and continuation | rejected | one-result | The first page issues the cursor, and both calls share authorization, digests and page limits. |
| B-4 | split | T-01 and T-04 | chosen | separate-acceptance, architectural-boundary | The decision opens no file. The command reads live files and must keep existing operations unchanged. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-02, T-04 | T-04 |
| AC-02 | T-01, T-04 | T-04 |
| AC-03 | T-02, T-04 | T-04 |
| AC-04 | T-01 | — |
| AC-05 | T-01, T-04 | T-04 |
| AC-06 | T-01, T-04 | T-04 |
| AC-07 | T-02 | — |
| AC-08 | T-02 | — |
| AC-09 | T-01 | — |
| AC-10 | T-01, T-04 | T-04 |
| AC-11 | T-01 | — |
| AC-12 | T-03, T-04 | T-04 |
| AC-13 | T-03 | — |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| targeted-query | T-01 | T-04 | INV-1 | T-04 |
| query-source | T-01 | T-04 | INV-2 | T-04 |
| context-boundary | T-02 | T-04 | INV-3 | T-04 |
| read-pairs | T-03 | T-04 | INV-4 | T-04 |
