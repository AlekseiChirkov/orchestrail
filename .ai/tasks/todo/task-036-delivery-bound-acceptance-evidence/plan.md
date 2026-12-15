# Plan — Delivery-bound acceptance evidence

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Type | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------|------| --- | --- |
| T-01 | Criterion kinds authoring | (children: T-01a, T-01b) | — | not-started | composite |  |  |
| T-01a | Snapshot pattern check | failing check tests → scope and item extractor → patterns and marker grammar → repository false-positive run | — | not-started | leaf | claude-opus-5-5 |  |
| T-01b | Authoring rule and gates | failing anchor tests → coding principles section → readiness gate and decomposition guidance → template | T-01a | not-started | leaf | claude-opus-5-5 |  |
| T-02 | Binding by recorded revision | (children: T-02a, T-02b) | — | not-started | composite |  |  |
| T-02a | Binding match rule | characterization tests → suffix parser → stripped comparison and reasons → git-only subprocess test | — | not-started | leaf | claude-opus-5-5 |  |
| T-02b | Composite revision option | failing CLI tests → option and usage errors → subject at commit | T-02a | not-started | leaf | claude-opus-5-5 |  |
| T-03 | Retroactive binding | (children: T-03a, T-03b, T-03c, T-03d) | T-02 | not-started | composite |  |  |
| T-03a | Owner decision authorization | failing authorization tests → review-marker predicate → evidence plumbing → decision validation and single use | T-02a | not-started | leaf | claude-opus-5-5 |  |
| T-03b | Branchless revision binding | failing commit tests → reachability and ancestry → subject at commit and suffix revision | T-02b, T-03a | not-started | leaf | claude-opus-5-5 |  |
| T-03c | Journal and result fields | failing field tests → result field → journal persistence → trust limitation | T-03a | not-started | leaf | claude-opus-5-5 |  |
| T-03d | Archive audit binding | failing audit tests → journal lookup in audit → shared rules | T-03c | not-started | leaf | claude-opus-5-5 |  |
| T-04 | Workflow and policy text | (children: T-04a, T-04b, T-04c) | T-03 | not-started | composite |  |  |
| T-04a | Composite validation kinds | failing text tests → criterion kinds section → Guard wording | T-03 | not-started | leaf | claude-opus-5-5 |  |
| T-04b | Finalization retroactive prompt | failing text tests → retroactive binding section → execution reference | T-03c | not-started | leaf | claude-opus-5-5 |  |
| T-04c | Policy section | failing anchor test → canonical policy section → reader references | T-03c | not-started | leaf | claude-opus-5-5 |  |
| T-05 | Records | failing memory and index tests → ADR update → architecture memory and specification index → readers | T-01, T-04 | not-started | leaf | claude-opus-5-5 |  |
| T-06 | Coverage baseline | sequential run → compare → write baseline → recompare | T-01, T-02, T-03, T-04, T-05 | not-started | leaf | claude-opus-5-5 |  |

## Execution Strategy

Strictly sequential in table order under `/spec-run`; each leaf branches from the previous reviewed tip, and a composite runs its children in listed order, then its integration validation. Every leaf is test-first: failing tests derived from the acceptance criteria, observed failing for the right reason, then implementation, then the affected suites. The suites and the runner run only on Linux, so every verification uses the Docker command recorded in each leaf Test Plan. Shared-file constraints: `scripts/finalization_evidence.py` and `scripts/check-phase-finalize.py` are changed by T-02a, T-02b, T-03a to T-03d in that order and by no other leaf; `scripts/check-lint-instructions.py` is changed by T-01a, T-01b, T-04a, T-04c and T-05; the coverage baseline is touched only by T-06 after all test changes. No parallel execution is claimed.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | composite (Type 2) | S1=11, S2=2, S3=2, S4=false, S5=2 | The mechanical check and the authoring and gate text are separate components with separate acceptance clusters |
| T-01a | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One scanner in the lint, one test class |
| T-01b | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | One body of authoring text verified by anchors |
| T-02 | composite (Type 2) | S1=11, S2=2, S3=2, S4=false, S5=2 | Matching rule and the command-line option are separately testable |
| T-02a | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | One matching function in the helper |
| T-02b | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One option and its subject computation |
| T-03 | composite (Type 2) | S1=26, S2=4, S3=4, S4=false, S5=4 | Authorization, branchless commit validation, journal and result fields and archive audit are independently verifiable |
| T-03a | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | One authorization function with its plumbing |
| T-03b | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | One commit validation for branchless composites |
| T-03c | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | One output and persistence component of the coordinator |
| T-03d | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One audit lookup |
| T-04 | composite (Type 2) | S1=12, S2=3, S3=3, S4=false, S5=3 | Three documents with separate readers and anchors |
| T-04a | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One workflow text |
| T-04b | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One workflow section |
| T-04c | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One canonical policy section |
| T-05 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | Knowledge records verified by an anchor test |
| T-06 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One mechanical baseline procedure |

Decisions and rejected alternatives (autonomous scoring recorded in the state file): top-level count is 6, within the target of 8. Rejected: one composite for the whole helper with six children (mixes the matching rule with the owner-approved path, which the specification offers as a possible later split); a single leaf per natural seam (S2 and S5 above 1, unhealthy leaf); merging the archive audit into the journal leaf (different code path and acceptance cluster). The records and the baseline stay separate because the baseline needs a Linux sequential run after every test change.

Design reconciliation: the provisional decision record 0048 was written at design time, so T-05 updates it in place instead of creating it; T-03c persists the decision details (project root, task name, revision) in the journal list as chosen in the design. No other description changed scope.
