# Delivery plan

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status |
|---|---|---|---|---|
| T-01 | Bind and recover a delivery run | Bind a clean repository and spec to one upstream → lock the common directory → persist immutable identity and stage intents | — | reviewed |
| T-02 | Hand the reviewed draft to development | Carry the checked draft and base → select full flow → apply sourced in-scope decisions | T-01 | reviewed |
| T-03 | Prove an ordered integration outcome | Bind the ready manifest → verify predecessor and target generation → verify candidate and reachable outcome | T-01 | reviewed |
| T-04 | Enforce host-bound publication authority | Bind the owner's session grant → verify exclusive provider access → apply a bounded operation and reconcile | T-01, T-03 | reviewed |
| T-05 | Verify the closure publication delta | Require an accepted finalization → derive the owned exact delta → validate staging and integrated closure | T-01, T-03 | reviewed |
| T-06 | Orchestrate the complete delivery | Connect authenticated stages → preserve evidence on retry → report both successful and blocked outcomes | T-02, T-03, T-04, T-05 | reviewed |
| T-07 | Preserve verified publication across interrupted handoffs | Freeze exact provider requests and reconcile a lost result before retrying. | T-06 | reviewed |
| T-08 | Verify finalization with ordinary tools and exact draft recovery | Bind finalization evidence and exclusive writers, then recover reviewed draft bytes after interruption. | T-06 | reviewed |
| T-09 | Honor provider waiting and retry limits | Enforce per-operation polling windows and preserve confirmed retry delays across process restarts. | T-06 | reviewed |

| T-10 | Verify the current delivery session acceptance routes | Verify canonical checkpoint, provider preflight and terminal reports | T-06, T-09 | reviewed |

## Execution Strategy

Execute sequentially in the listed topological order. Reuse existing child journals and recorded Git evidence. Keep the controller independent of the host credential and the provider boundary. Recommendations are recorded in state; execution keeps the current session default.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=N, S2=1, S3=N, S4=false, S5=1 | One evidence or orchestration boundary with focused acceptance scenarios. |
| T-02 | leaf | S1=N, S2=1, S3=N, S4=false, S5=1 | One evidence or orchestration boundary with focused acceptance scenarios. |
| T-03 | leaf | S1=N, S2=1, S3=N, S4=false, S5=1 | One evidence or orchestration boundary with focused acceptance scenarios. |
| T-04 | leaf | S1=N, S2=1, S3=N, S4=false, S5=1 | One evidence or orchestration boundary with focused acceptance scenarios. |
| T-05 | leaf | S1=N, S2=1, S3=N, S4=false, S5=1 | One evidence or orchestration boundary with focused acceptance scenarios. |
| T-06 | leaf | S1=N, S2=1, S3=N, S4=false, S5=1 | One evidence or orchestration boundary with focused acceptance scenarios. |
