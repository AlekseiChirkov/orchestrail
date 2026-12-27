## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status |
|----|------|---------------------|------------|--------|
| T-01 | Tokenize words | Freeze open tests → tokenize casefolded words → verify | — | reviewed |
| T-02 | Count words | Freeze open tests → count word occurrences → verify | T-01 | reviewed |
| T-03 | Rank words | Freeze open tests → rank words by frequency → verify | T-02 | reviewed |

## Execution Strategy

Execute tokenization, counting, then ranking as each prerequisite passes validation. Stack one branch per leaf.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Own the shared tokenization behavior. |
| T-02 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Own word counts over canonical tokens. |
| T-03 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Own ranking and result limits. |
