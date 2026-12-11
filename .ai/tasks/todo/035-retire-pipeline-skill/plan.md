# Retire the legacy pipeline skill

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status |
|---|---|---|---|---|
| T-01 | Retire live dispatch of historical golden workflows | Resolve dispatch by workflow entry, make retired rows inert, and preserve historical experiment reads | — | reviewed |
| T-02 | Retire managed legacy skill files and project links | Keep ownership paths safe, retire exact project targets, and report preserved legacy objects | — | not-started |
| T-03 | Preserve guarded standalone recovery | Diagnose the first unusable capability and route valid fresh or resumed quick tasks | — | not-started |
| T-04 | Remove the retired workflow from active instructions | Remove the entry and exclusive behavior and reconcile the exact verification inventory | T-01, T-02, T-03 | not-started |

## Execution Strategy

Run the leaves sequentially in table order, honoring the listed dependencies. Preserve test-only commits before implementation and obtain independent review at each boundary. Closing the active command relies on the separate golden and deployment protections.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One retirement boundary with tightly coupled evidence. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One retirement boundary with tightly coupled evidence. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One supported recovery boundary for both stack entry paths. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Active source removal and its pinned verification changes must pass together. |
