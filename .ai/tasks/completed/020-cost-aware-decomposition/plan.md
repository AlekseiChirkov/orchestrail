## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------|----------------|---------------|
| T-01 | Criterion coverage | Verify source scopes and derived fallback → Exercise quick and explicit legacy reads | — | reviewed |  | @session-default |
| T-02 | Sequential interface order | Check interface shape and contract references → Check fix provenance and pending question modes | T-01 | reviewed |  | @session-default |
| T-03 | Structural alternatives | Validate boundary alternatives and codes → Exercise malformed and duplicate decisions | T-02 | reviewed |  | @session-default |
| T-04 | Observed overhead | Read bounded explicit observations and local review records → Test canonical output, privacy and input errors | T-03 | reviewed |  | @session-default |
| T-05 | Plan verification gates | Define protected coverage, topology and decision rules → Test legacy paths and preservation across writers | T-04 | reviewed |  | @session-default |
| T-06 | Decomposition guidance | Document coverage vocabulary and architectural rationale → Test operating references and decision links | T-05 | reviewed |  | @session-default |
| T-07-fix-execution-control | Execution control compatibility | Verify both entry points → preserve mandatory gates | T-06 | reviewed |  | @session-default |

## Execution Strategy

One repository, one branch per leaf, sequential table order. Each slice extends the same standalone suite after its predecessor passes review. No composite or parallel execution. The parent owns task state and publication. The final writer owns the indexed decision after the contract is stable.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Verify scoped acceptance identities, owners and exact description coverage offline. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Validate shared interfaces and dependency order across composites and local files. |
| T-03 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Require structural evidence for each recorded boundary and reject unsupported economics. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Summarize recorded attempts, reviews, packet sizes and repairs without estimating cost. |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Apply the plan contract at Discovery and before initial execution while preserving started records. |
| T-06 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Explain decomposition obligations and how to inspect observed evidence. |
| T-07-fix-execution-control | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One compatibility fix to the shared execution rule. |
