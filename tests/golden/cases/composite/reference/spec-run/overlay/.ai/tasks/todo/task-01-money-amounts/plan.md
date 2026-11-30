## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Type |
|----|------|---------------------|------------|--------|------|
| T-01 | Parse and format amounts | (children: T-01a, T-01b) | — | reviewed | composite |
| T-01a | Parse amounts | Freeze open tests → parse integer cents → verify | — | reviewed | leaf |
| T-01b | Format amounts | Freeze open tests → format integer cents → verify | T-01a | reviewed | leaf |

## Execution Strategy

Complete parsing before formatting on sequential branches, then verify the combined round trip.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | composite (Type 2) | S1=6, S2=2, S3=2, S4=false, S5=3 | Parsing and formatting are independently testable and share integer cents. |
| T-01a | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Own the decimal grammar and integer conversion. |
| T-01b | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Own decimal formatting and verify its compatibility with parsing. |
