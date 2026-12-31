## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Frozen protocol and assignment register | validate the plan → derive cells and strata → build the register → check controls, order and reading modes → classify exposure → admit contrasts → plan one repeat | — | reviewed | @session-default |
| T-02 | Cost and acceptance ledger | validate input → deduplicate and allocate expenses → separate purposes and bases → settle acceptance → left-join assignments → read delivery reports | — | reviewed | @session-default |
| T-03 | Weighted prices and block resampling | validate the block table → fix the price formula → generate draw indices → compute savings and interval → report undefined draws → leave one block out | — | reviewed | @session-default |
| T-04 | Noise, sample size, threshold and precision | calibrate ordinary pairs → simulate affordable sizes → select a size → compute the threshold → recompute adverse cases → bound safeguard precision → compute realized net | T-03 | reviewed | @session-default |
| T-05 | Safeguards, stop rules and ordered verdict | validate facts → compare safeguards → check continuation → judge replication and channel → apply the ordered verdict → decide export → report feedback value | — | reviewed | @session-default |
| T-06 | Absolute savings view and end-to-end evaluation | pin existing outputs → validate the request → project the register onto ledger and table → run calibration, threshold and safeguards → decide → verify the report | T-01, T-02, T-04, T-05 | reviewed | @session-default |
| T-07 | Private command, guidance and registration | reject arguments first → read private input → check authority → build and validate the view → save linked revisions → document, register and refresh pinned digests | T-06 | reviewed | @session-default |
| T-08-fix-soft-harm | Harm under a soft safeguard | reproduce support beside more harm → compare the candidate with the control → report an adverse reason → keep hard losses as failure | T-07 | reviewed | @session-default |
| T-11-fix-replicated-comparison | Replication of the same comparison | reproduce success of another comparison → digest the frozen comparison → exclude another one → refuse a used holdout family | T-08-fix-soft-harm | reviewed | @session-default |
| T-09-fix-late-plan | Plan frozen after its results | reproduce support by a later plan → flag work before the freezing time → keep corrections possible → bind the frozen content between revisions | T-11-fix-replicated-comparison | reviewed | @session-default |
| T-10-fix-delivery-gaps | Gaps of delivery reports in the verdict | reproduce lost flags → take the finished delivery sets into the request → withhold support for each gap → refuse one proof for two results | T-09-fix-late-plan | reviewed | @session-default |
| T-12-fix-shared-evidence | Shared evidence and harm by cell | reproduce central scope from copied evidence → exclude trials that share evidence → compare harm by cell → state what a finished report cannot prove | T-10-fix-delivery-gaps | reviewed | @session-default |

## Execution Strategy

Table order is the delivery order and a valid sequential order. T-01, T-02, T-03 and T-05 have no common file and no dependency on each other, so they can be prepared at the same time. T-04 follows T-03. T-06 joins the reviewed parts, and T-07 adds the command and all shared files. Each finished leaf is replayed onto the reviewed tip before its validation, so the delivered history stays linear. Quick focused checks run in each leaf. Heavy suites run once after T-07.

Cross-repository dependencies: none

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | Population, identity, order and controls are fixed and refused before any amount exists. |
| T-02 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Money and acceptance have their own identity and evidence rules. |
| T-03 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | One estimator with one resampling rule, checked by a slow oracle. |
| T-04 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | Planning decisions reuse the interval and are judged by feasibility and bounds. |
| T-05 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | One ordered policy over plain facts, judged by a decision table. |
| T-06 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | The joined view is accepted as one report and proves that existing methods stay unchanged. |
| T-07 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | File access, authority, revisions and registration form one public boundary. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-03 and T-04 | rejected | separate-results, context-too-wide | The estimator is checked by hand-made tables. Sample size, threshold and binomial limits have other inputs and refusals. |
| B-2 | split | T-04 into sample size and threshold | rejected | one-result | Both decide feasibility from one noise bound and one interval rule. |
| B-3 | merge | T-02 and T-05 | rejected | separate-results, incompatible-risk | Reconciliation of money and an ordered policy change for different reasons and fail separately. |
| B-4 | split | T-06 and T-07 | chosen | separate-acceptance, architectural-boundary | The view is pure. The command opens files, checks authority and owns all shared registration. |
| B-5 | merge | T-01 and T-02 | rejected | separate-results, incompatible-files | The register exists before any expense. The ledger takes plain assignment rows and needs no plan. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-01, T-06 | T-06 |
| AC-02 | T-04 | — |
| AC-03 | T-04 | — |
| AC-04 | T-01 | — |
| AC-05 | T-01, T-06 | T-06 |
| AC-06 | T-01, T-05, T-06 | T-06 |
| AC-07 | T-02 | — |
| AC-08 | T-02 | — |
| AC-09 | T-02 | — |
| AC-10 | T-03, T-06 | T-06 |
| AC-11 | T-05 | — |
| AC-12 | T-05, T-07 | T-07 |
| AC-13 | T-05, T-06 | T-06 |
| AC-14 | T-03, T-04, T-05, T-06 | T-06 |
| AC-15 | T-02 | — |
| AC-16 | T-03, T-06 | T-06 |
| AC-17 | T-04 | — |
| AC-18 | T-03 | — |
| AC-19 | T-01, T-05, T-06 | T-06 |
| AC-20 | T-02 | — |
| AC-21 | T-02 | — |
| AC-22 | T-03, T-06 | T-06 |
| AC-23 | T-01, T-05, T-06 | T-06 |
| AC-24 | T-03 | — |
| AC-25 | T-04 | — |
| AC-26 | T-03, T-06 | T-06 |
| AC-27 | T-04 | — |
| AC-28 | T-03 | — |
| AC-29 | T-04 | — |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| pilot-protocol | T-01 | T-06, T-07 | INV-1 | T-07 |
| arm-ledger | T-02 | T-06 | INV-2 | T-06 |
| savings-draws | T-03 | T-04, T-06 | INV-3 | T-06 |
| planning-results | T-04 | T-06 | INV-4 | T-06 |
| pilot-verdict | T-05 | T-06 | INV-5 | T-06 |
| savings-view | T-06 | T-07 | INV-6 | T-07 |
