## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------|----------------|---------------|
| T-01 | Episode eligibility | Build isolated CLI, registry, policy parsing and disposable R1 fixtures → Verify append-only ledger grammar and saved evidence → Bind open and classify to actual review, obligations, notes and committed frozen paths → Exercise refusal, reopen, conservative overrides and mixed history | — | in-progress |  | @session-default |
| T-02 | Attempt reservation | Resolve slots, constraints and escalation evidence → Bind contracts to frozen paths, context, policy and model reports → Check dispatch, cancellation, stage boundaries and status → Prove limits and no substitution across refusals | T-01 | not-started |  | @session-default |
| T-03 | Reviewed outcomes | Verify attempt changes and independent recheck receipts → Compute progress, violations and remaining eligibility → Derive close, status and continuation decisions → Reject unauthenticated or missing review evidence | T-02 | not-started |  | @session-default |
| T-04 | Dispatch recovery | Implement pending, recovery-only, next-action and durable finalization → Verify worker lifecycle, RED and tracked bookkeeping transactions → Simulate interruption around every boundary → Audit subprocess use and denied actions | T-03 | not-started |  | @session-default |
| T-05 | Sequential repair workflow | Define on-demand repair rules, stop contracts and attempt workflow → Wire guarded caller and validator handoffs with protected state → Check exact added inventory and deployment boundaries → Document entry points, install private ignore rule and review the five approved digests | T-04 | not-started |  | @session-default |

## Execution Strategy
Sequential in dependency order. Run the growing offline suite on each branch, then the complete validator and staged deployment on the assembled tree.

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One observable boundary for episode eligibility with shared fixtures. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One observable boundary for attempt reservation with shared fixtures. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One observable boundary for reviewed outcomes with shared fixtures. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One observable boundary for dispatch recovery with shared fixtures. |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One observable boundary for sequential repair workflow with shared fixtures. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-01 and T-02 | rejected | incompatible-risk | Eligibility precedes irreversible attempt attribution. |
| B-2 | split | T-03 and T-04 | chosen | separate-acceptance | Review content and lifecycle authority have different failure fixtures. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-08 | T-01 | — |
| AC-09 | T-01 | — |
| AC-10 | T-01 | — |
| AC-11 | T-01 | — |
| AC-12 | T-01 | — |
| AC-13 | T-01 | — |
| AC-29 | T-01 | — |
| AC-38 | T-01 | — |
| AC-39 | T-01 | — |
| AC-42 | T-01 | — |
| AC-02 | T-02 | — |
| AC-03 | T-02 | — |
| AC-04 | T-02 | — |
| AC-14 | T-02 | — |
| AC-16 | T-02 | — |
| AC-17 | T-02 | — |
| AC-19 | T-02 | — |
| AC-20 | T-02 | — |
| AC-36 | T-02 | — |
| AC-40 | T-02 | — |
| AC-45 | T-02 | — |
| AC-54 | T-02 | — |
| AC-22 | T-03 | — |
| AC-23 | T-03 | — |
| AC-24 | T-03 | — |
| AC-25 | T-03 | — |
| AC-26 | T-03 | — |
| AC-27 | T-03 | — |
| AC-28 | T-03 | — |
| AC-46 | T-03 | — |
| AC-51 | T-03 | — |
| AC-43 | T-04 | — |
| AC-44 | T-04 | — |
| AC-48 | T-04 | — |
| AC-49 | T-04 | — |
| AC-50 | T-04 | — |
| AC-53 | T-04 | — |
| AC-55 | T-04 | — |
| AC-56 | T-04 | — |
| AC-57 | T-04 | — |
| AC-58 | T-04 | — |
| AC-59 | T-04 | — |
| AC-60 | T-04 | — |
| AC-61 | T-04 | — |
| AC-62 | T-04 | — |
| AC-01 | T-05 | — |
| AC-05 | T-05 | — |
| AC-06 | T-05 | — |
| AC-07 | T-05 | — |
| AC-15 | T-05 | — |
| AC-18 | T-05 | — |
| AC-21 | T-05 | — |
| AC-30 | T-05 | — |
| AC-31 | T-05 | — |
| AC-32 | T-05 | — |
| AC-33 | T-05 | — |
| AC-34 | T-05 | — |
| AC-35 | T-05 | — |
| AC-37 | T-05 | — |
| AC-41 | T-05 | — |
| AC-47 | T-05 | — |
| AC-52 | T-05 | — |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| eligibility | T-01 | T-02 | INV-1 | task |
| reservation | T-02 | T-03 | INV-2 | task |
| outcomes | T-03 | T-04 | INV-3 | task |
| recovery | T-04 | T-05 | INV-4 | task |
