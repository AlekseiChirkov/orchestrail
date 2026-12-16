## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------| --- | --- |
| T-01 | Record the refined contract | roadmap entry → state line → progress entry → run existing checks | — | not-started | claude-opus-5-5 |  |

## Execution Strategy
Single leaf, executed sequentially under the stacked-branch model. Shared files
(`.ai/specs/README.md`, `.ai/memory/state.md`, `.ai/memory/progress.md`) are written only by
this leaf; the Orchestrator owns task state.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=3, S2=1, S3=3, S4=false, S5=1 | Three knowledge records edited with one verification step; one coherent documentation unit. Splitting by file would create leaves below the minimum step count. |
