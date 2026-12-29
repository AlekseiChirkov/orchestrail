## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Expense reconciliation | validate the delivery envelope → key and collapse responses → exclude subtotals and share expenses → report gaps → register the suite | — | not-started | @session-default |
| T-02 | Acceptance decisions and price | validate quality revisions → select the latest verified decision → keep results across generations → price accepted results | T-01 | not-started | @session-default |
| T-03 | Coverage and valuation report | build population sets → expose evidence flags → separate valuation bases and waits → assemble the report | T-02 | not-started | @session-default |
| T-04 | Assignment and phase signals | add typed assignment and signal records → enforce consent and capacity → derive gaps → project spend | T-03 | not-started | @session-default |
| T-05 | Guarded selection and publication | reject filters first → verify binding and signed authority → select exact runs → publish linked revisions | T-04 | not-started | @session-default |
| T-06 | Retrospective integration | pin ordinary loader output → add the delivery route and exact selection → document operation → verify both modes end to end | T-05 | not-started | @session-default |

## Execution Strategy

Sequential table order. Every leaf extends one standalone suite, so each depends on its predecessor. Pure reconciliation comes first, then quality, coverage, the optional source adapter, the guarded command and the loader. The complete stack is verified at task level.

Cross-repository dependencies: none

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Identity and expense accounting has its own inputs, conflicts and totals before any quality decision exists. |
| T-02 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | Quality evidence has separate authority and revision rules from expense identity. |
| T-03 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | Population and coverage reporting is accepted separately from cost identity and quality decisions. |
| T-04 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | The live source boundary has its own consent, capacity and privacy guarantees and stays disabled by default. |
| T-05 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Trust, argument rejection and durable publication form a security boundary around the pure transform. |
| T-06 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | The workflow, its documentation and end-to-end compatibility are accepted together after the command exists. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-01 and T-02 | rejected | separate-results, incompatible-risk | Expense identity and independent decisions have different authorities and fail separately. |
| B-2 | split | T-05 and T-06 | chosen | separate-acceptance, architectural-boundary | The command enforces trust in code. The workflow change is judged by unchanged ordinary output. |
| B-3 | merge | T-04 and T-06 | rejected | intermediate-gate | The adapter stays disabled and needs its own nonblocking proof before guidance describes it. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-05, T-06 | T-06 |
| AC-02 | T-05, T-06 | T-06 |
| AC-03 | T-01 | — |
| AC-04 | T-01 | — |
| AC-05 | T-02 | — |
| AC-06 | T-02, T-05 | T-05 |
| AC-07 | T-03 | — |
| AC-08 | T-03 | — |
| AC-09 | T-03 | — |
| AC-10 | T-01, T-04 | T-04 |
| AC-11 | T-06 | — |
| AC-12 | T-01 | — |
| AC-13 | T-02, T-05 | T-05 |
| AC-14 | T-05 | — |
| AC-15 | T-02 | — |
| AC-16 | T-04 | — |
| AC-17 | T-04 | — |
| AC-18 | T-01, T-02 | T-02 |
| AC-19 | T-02 | — |
| AC-20 | T-03 | — |
| AC-21 | T-02, T-05 | T-05 |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| expense-view | T-01 | T-02, T-03 | INV-1 | T-03 |
| decision-view | T-02 | T-03 | INV-2 | T-03 |
| delivery-report | T-03 | T-05, T-06 | INV-3 | T-06 |
| signal-records | T-04 | T-06 | INV-4 | T-06 |
| report-command | T-05 | T-06 | INV-5 | T-06 |
