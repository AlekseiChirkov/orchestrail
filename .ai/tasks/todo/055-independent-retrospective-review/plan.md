## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Review depth and triage of notices | validate cohort and input → place each value → apply the depth table → name gaps and action → route notices | — | reviewed | @session-default |
| T-02 | Sealed assessment, rival predictions and conclusion | build the facts packet → validate the seal → validate the hypothesis → select the cheapest distinguishing test → check general claims → conclude | — | reviewed | @session-default |
| T-03 | Trial identity, budget and import | derive the identity → check isolation and grant → admit within the budget → start, release or mark unresolved → settle with evidence → import and reconcile → check results | — | reviewed | @session-default |
| T-04 | Repeatable audit of low-priority judgments | validate the plan → list eligible judgments → draw without replacement → build blinded packets → compare → report | — | reviewed | @session-default |
| T-05 | Summary of a complete scope | validate the scope → prove completeness → keep the latest assessments → count once → link the revision | — | reviewed | @session-default |
| T-06 | Ordered immutable journal | open a private directory → verify the chain → append with an expected head → keep equal retries → refuse conflicts and damage | — | reviewed | @session-default |
| T-07 | Guarded review operations | read policy and foreign records → scan closures → guard the order → save each step → reserve and settle → conclude → summarize → audit | T-01, T-02, T-03, T-04, T-05, T-06 | reviewed | @session-default |
| T-08 | Command, workflow, guide and registration | parse arguments first → print escalations first → map exit codes → write workflow and guide → register suites → refresh references | T-07 | reviewed | @session-default |
| T-09 | Reservation record of an imported trial | import the reserved row → check it like an own reservation → save the record without a new hold → judge its later result | T-08 | reviewed | @session-default |
| T-10-fix-review-guards | Guards between the parts of a review | reproduce each gap → hold back summaries with open work → check the auditor → show a confirmed miss → enforce both limits → keep the way to a sealed review open | T-09 | reviewed | @session-default |
| T-11-fix-critic-packet | Metric of the bounds in the packet of the critic | reproduce the misleading bounds → name metric, unit and direction → give the gap of the depth table → keep the other fields withheld | T-02 | reviewed | @session-default |
| T-12-fix-decision-reader | Reading a saved decision and explained reasons | read a saved decision → say whether it is still the present one → complete the status rows → explain every reason code → name the missing limits | T-10-fix-review-guards, T-11-fix-critic-packet | reviewed | @session-default |

## Execution Strategy

Table order is the delivery order and a valid sequential order. The specifications 050 to 054 and 058 are merged. T-01 to T-06 share no file and use no module of the economic protocol, so they can start now and at the same time, each in its own worktree and at most five at once. T-07 joins the reviewed parts and starts after them. T-08 follows T-07, because both change `scripts/retro_review.py` and its suite. It adds the command, the workflow and all shared files. T-08 must not run while another specification changes the same shared files. Each finished leaf is replayed onto the reviewed tip before its validation, so the delivered history stays linear. Quick focused checks run in each leaf. T-09 was added after the review of T-07. It is written beside T-08 in its own worktree and replayed onto its reviewed tip. Heavy suites run once after T-09.

Cross-repository dependencies: none

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | One ordered rule over plain facts, proven over every combination. |
| T-02 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | Independence, falsifiability and conclusion are judged on records without money or storage. |
| T-03 | leaf | S1=11, S2=1, S3=1, S4=false, S5=1 | One register with identity, holds and spent amounts, which fail separately from the review. |
| T-04 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | One sample with one rate, checked by small hand-made populations. |
| T-05 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Completeness and unique counting over a whole scope form one result. |
| T-06 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Order and durability are one storage property with their own failure points. |
| T-07 | leaf | S1=14, S2=1, S3=1, S4=false, S5=1 | All proofs of order need one journal and all parts, so they are accepted together. |
| T-08 | leaf | S1=12, S2=1, S3=1, S4=false, S5=1 | The public boundary and all shared files have one owner. |
| T-09 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | One way of a trial between two registers, found while the later registry was planned against the finished operations. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-01 and T-02 | rejected | separate-results, context-too-wide | Depth is proven over all combinations of seven facts. Redaction, rival predictions and conclusions need other examples and refusals. |
| B-2 | merge | T-04 and T-05 | rejected | separate-results, leaf-health | A random sample of low-priority judgments and the summary of a complete scope have different inputs and can fail alone. |
| B-3 | split | T-03 into identity and budget | rejected | one-result | Admission decides on both at once, and a hold belongs to one trial ID. |
| B-4 | merge | T-06 and T-07 | rejected | separate-results, architectural-boundary | The chain is tested by crashes and concurrent writers without any meaning of its records. |
| B-5 | split | T-07 and T-08 | chosen | separate-acceptance, architectural-boundary | Operations are accepted by proofs of order. The command, workflow and registration change shared files. |
| B-6 | split | Readers of foreign records from T-07 | rejected | no-independent-verification, one-result | A reader is correct only when its result reaches an operation, and each is one small function. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-01, T-07 | T-07 |
| AC-02 | T-01, T-07 | T-07 |
| AC-03 | T-03, T-07, T-09 | T-09 |
| AC-04 | T-02, T-07 | T-07 |
| AC-05 | T-01, T-07, T-08, T-09 | T-09 |
| AC-06 | T-02, T-07 | T-07 |
| AC-07 | T-03, T-07 | T-07 |
| AC-08 | T-03, T-07, T-09 | T-09 |
| AC-09 | T-05, T-07 | T-07 |
| AC-10 | T-04, T-07 | T-07 |
| AC-11 | T-01, T-07 | T-07 |
| AC-12 | T-01, T-07 | T-07 |
| AC-13 | T-03, T-07, T-09 | T-09 |
| AC-14 | T-02, T-07, T-09 | T-09 |
| AC-15 | T-01, T-07 | T-07 |
| AC-16 | T-03, T-07, T-09 | T-09 |
| AC-17 | T-01, T-07 | T-07 |
| AC-18 | T-04, T-07 | T-07 |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| depth-decision | T-01 | T-07 | INV-1 | T-07 |
| sealed-assessment | T-02 | T-07 | INV-2 | T-07 |
| trial-register | T-03 | T-07, T-09 | INV-3 | T-09 |
| audit-sample | T-04 | T-07 | INV-4 | T-07 |
| scope-summary | T-05 | T-07 | INV-5 | T-07 |
| review-journal | T-06 | T-07, T-09 | INV-6 | T-09 |
| review-operations | T-07 | T-08 | INV-7 | T-08 |
