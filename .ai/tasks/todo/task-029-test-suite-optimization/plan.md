# Plan — test suite optimization under a 15-minute ceiling

## Subtasks

| ID | Name | Type | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|------|---------------------|------------|--------| --- | --- |
| T-01 | Sequential test runner | composite | (children: T-01a, T-01b, T-01c, T-01d, T-01e) | — | reviewed |  |  |
| T-01a | Test-set definition, launcher and completeness guard | leaf | fixture checkouts → DM-1 validation RED → launcher and engine skeleton → C-7 definition → --list and completeness scan | — | reviewed |  |  |
| T-01b | Unit bootstrap | leaf | AC-49 fixture suites → shard fixtures → runpy and import path → outermost-run recording → DM-6 merge | T-01a | reviewed |  |  |
| T-01c | Sequential execution and reporting | leaf | precondition and status fixtures → report and stdout fixtures → exit codes and lock → run directory and execution → DM-5 parsing and report | T-01a, T-01b | reviewed |  |  |
| T-01d | Process ownership and watchdogs | leaf | isolation fixtures → leak and signal fixtures → private directories → sessions, marker and subreaper → stops, timeouts and RSS | T-01c | reviewed |  |  |
| T-01e | Wall clock, host facts, conditions and ceiling verdicts | leaf | clock and verdict fixtures → host and foreign-process fixtures → condition fixtures → host object → verdicts → DM-7 evaluation | T-01d | reviewed |  |  |
| T-02 | Coverage invariant tooling | composite | (children: T-02a, T-02b) | T-01 | reviewed |  |  |
| T-02a | Static test inventory | leaf | AC-18 fixture tree → real-tree check → file set → class resolution → skip markers and identities | T-01 | reviewed |  |  |
| T-02b | Coverage baseline writing, comparison and history guard | leaf | write-baseline fixtures → comparison fixtures → automatic comparison and history fixtures → DM-4 and write → compare → exit 6 → history check | T-02a | reviewed |  |  |
| T-03 | Validator results file, group logs and opt-in timing | leaf | parent evidence → assembler and AC-39 RED → results and timing in check → group logs → amendment and guard re-pin → full-run equivalence | T-01a | reviewed |  |  |
| T-04 | Baseline prerequisites | composite | (children: T-04a, T-04b, T-04c) | T-01, T-03 | reviewed |  |  |
| T-04a | Controller helper under Python 3.11 and later | leaf | before evidence → regression RED on 3.12 → annotation fix → remaining 3.12 failures → 3.11/3.12/3.14 runs → after evidence | T-03 | reviewed |  |  |
| T-04b | Lint suite under CPU contention | leaf | 10 loaded runs → evidence or reproduction → fix → repeat stress → evidence | T-03, T-04a | reviewed |  |  |
| T-04c | Controller packet read bound under the runner | leaf | reproduction with a long TMPDIR → test bound correction → runner command under 3.12.16 and 3.14 → evidence | T-04a, T-04b | reviewed |  |  |
| T-05a | Unit bootstrap keeps the program file absolute | leaf | fixture RED → absolute run_path source → runner suite and real unit | T-04 | reviewed |  |  |
| T-05b | Hook installation test independent of the directory name | leaf | reproduction under a claude path → target comparison → guard re-pin → complete validator | T-05a | reviewed |  |  |
| T-05c | Retired-name scan skips the coverage baseline | leaf | fixture RED → exclusion → lint on the tree with the pending baseline → complete validator | T-05b | reviewed |  |  |
| T-05 | Baseline profile, budget and coverage baseline | leaf | RED via runner → skip-site inventory and conditions → two sequential profiles → write baseline → inventories → budget → decision point 1 → record and measured definition | T-02, T-03, T-04, T-05c | reviewed |  |  |
| T-06 | Parallel scheduling and sharding | leaf | jobs and slot fixtures → shard and concurrent-form fixtures → jobs resolution → scheduler loop → shards and aggregation → real-tree equivalence | T-05 | reviewed |  |  |
| T-07 | Validator acceptance concurrency | composite | (children: T-07a, T-07b) | T-05, T-03 | reviewed |  |  |
| T-07a | Acceptance scheduler core | leaf | scheduler assembler → AC-35/37/50/51 RED → jobs validation → workers and replay → containment and signals → amendment and re-pin | T-05, T-03 | reviewed |  |  |
| T-07b | Validator integration of the scheduler | leaf | AC-36/38 RED → real groups through scheduler → parallel table → amendment, re-pin, ledger → jobs 1 vs 4 full runs → validator budget update | T-07a | reviewed |  |  |
| T-08 | Suite optimization levers and budget verification | leaf | lever plan → shared setup → clocks → single-pass scanners → reduced scale → definition changes → approved changes → measurement → decision point 2 | T-05, T-06, T-07 | reviewed |  |  |
| T-09 | Documentation, decision record and acceptance | composite | (children: T-09a, T-09c, T-09b, T-09d) | T-08 | reviewed |  |  |
| T-09a | Documentation and decision record | leaf | documentation test RED → runbook → scripts README and USAGE → GOLDEN-RUNS → ADR delta → validator and lint | T-08 | reviewed |  |  |
| T-09c | Suite subprocess watchdogs are hang guards | leaf | classification → watchdog RED → raise to hang guards → suites under both interpreters → loaded runs → complete validator | T-09a | reviewed |  |  |
| T-09b | Acceptance measurement and record | leaf | delivery revision → environments → 3.12.16 series → 3.14 series → AC-55/44/43/46 → history and overhead → decision point 3 and record | T-09c | reviewed |  |  |
| T-09d | Controller packet-read bound without slack | leaf | scratch over-reading helper passes → bound without extra chunk → helper fails, suite passes at four TMPDIR lengths under both interpreters | T-09b | reviewed |  |  |
| T-10-fix-planned-makespan-bound | Planned-makespan bound record | leaf | revise the bound in the specification and task contract → state it in the decision record → independent review | T-09 | reviewed |  |  |
| T-11-fix-main-integration | Integration with the advanced main | leaf | merge main → RED on the merged tree → register suites and repair sources and pins → owner-approved skips → independent reviews → full runs and validator | T-10-fix-planned-makespan-bound | reviewed |  |  |

## Execution Strategy

Strictly sequential, one branch per leaf in this order: T-01a, T-01b, T-01c, T-01d, T-01e,
T-02a, T-02b, T-03, T-04a, T-04b, T-05, T-06, T-07a, T-07b, T-08, T-09a, T-09c, T-09b. Composites
execute their children in listed order; each composite's integration validation runs after
its last child is reviewed. Dependencies above are all satisfied by this order.

Ordering rules that the order encodes:
- The validator results file (T-03) precedes the prerequisite repairs (T-04) so their review
  records can show DM-5 records before and after (REQ-20).
- The coverage baseline (T-05) is committed before any later change to a unit source, a file
  under `tests/` or `scripts/validate-contracts.sh`; T-05 itself changes none of them.
- The baseline record (T-05) precedes every optimization change: runner parallelism (T-06),
  validator concurrency (T-07) and suite levers (T-08) (REQ-45).

Decision points (the run stops and reports the profile to the owner): T-05 step 8 (budget
cannot plan ≤ 720 s per interpreter with levers that need no owner approval), T-08 step 9
(measurement still over the ceiling with no such lever left), T-09b step 7 (a qualifying
acceptance attempt fails; a fix needing owner approval stops the run, any other fix is a
separate test-first change followed by a new pair of series).

Heavy-run discipline: never run two heavy suites at once on the host; the full contract
validator (about 20–25 min) and every profile, stress or acceptance run execute alone.
Full validator runs are required where a leaf changes the validator, a file under `tests/`
or ledger-pinned documentation (T-03, T-07a, T-07b, T-08 when it edits such files, T-09a),
where criteria need complete runs (T-03 and T-04 evidence, T-05 profiles, T-07 AC-55,
T-08 measurement, T-09b), and once on the final tree; runner-only leaves (T-01*, T-02*,
T-06) verify with `scripts/check-run-tests.py` and focused checks.

Shared files: `.ai/adr/*`, `.ai/adr/index.md` and `.ai/memory/*` are written only by the
Orchestrator from returned deltas; T-09a returns the delivery ADR delta.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | composite (Type 2) | S1=n/a, S2=5, S3=5, S4=false, S5=5 | Definition, bootstrap, execution/reporting, process ownership and ceiling/host are each verifiable alone with their own AC clusters (AC-01–03; AC-49; AC-04–12/17; AC-28/30–32/54; AC-13–16) |
| T-01a | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | One component (what "all tests" means) and one cluster |
| T-01b | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Standalone module with one cluster (AC-49 plus shard selection) |
| T-01c | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | Execution, statuses and reporting share one engine path and are tested together |
| T-01d | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Ownership of processes is one mechanism; separate review because spec 008's supervisor failed here |
| T-01e | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Verdict and host facts are one guard; DM-7 evaluation belongs to the host object |
| T-02 | composite (Type 2) | S1=n/a, S2=2, S3=2, S4=false, S5=2 | Static inventory and baseline/comparison are separately verifiable (AC-18; AC-19–22/52/56) |
| T-02a | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Pure AST inventory, one cluster |
| T-02b | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | One data model (DM-4) with writer, comparator and history guard tested together |
| T-03 | leaf | S1=8, S2=1, S3=1, S4=true, S5=1 | One component in the frozen validator (S4: frozen inventory contract) with one cluster (AC-39, REQ-42 clause) |
| T-04 | composite (Type 2) | S1=n/a, S2=2, S3=2, S4=false, S5=2 | Two independent repairs (AC-46; AC-44) jointly required by the baseline |
| T-04a | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | One defect in one helper |
| T-04b | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One suite's contention behaviour, conditional repair |
| T-05 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | One measured baseline; must not be split because the baseline revision, the profile runs and the record must agree |
| T-06 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | One scheduler with sharding as schedulable items |
| T-07 | composite (Type 2) | S1=n/a, S2=2, S3=2, S4=true, S5=2 | Scheduler core proven on stubs vs integration with the real groups (AC-35/37/50/51; AC-36/38/40) |
| T-07a | leaf | S1=8, S2=1, S3=1, S4=true, S5=1 | Scheduler mechanism inside the frozen validator |
| T-07b | leaf | S1=7, S2=1, S3=1, S4=true, S5=1 | Integration with the 37 real groups and equivalence |
| T-08 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | One component (making the budget real); if the lever plan spans several independent suites with separate criteria, the runtime tripwire promotes it to a composite with one child per suite |
| T-09 | composite (Type 2) | S1=n/a, S2=2, S3=2, S4=false, S5=2 | Documentation/decision record vs acceptance measurement (AC-47; AC-48/55) |
| T-09a | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | Documents and ADR delta, one cluster |
| T-09c | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | Fix sibling: two suites' fixed subprocess timeouts expired under load during T-09a; one cause, one criteria cluster, required before the acceptance series |
| T-09b | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Acceptance evidence for one revision |
| T-09d | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Fix sibling: the independent REQ-63 review found the controller packet-read test loosened by one chunk; one test expression, one criterion cluster |
| T-10-fix-planned-makespan-bound | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Fix task: approved task-level issue 1 (AC-41 planned-makespan bound), records-only, one criteria cluster |
| T-11-fix-main-integration | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | Fix task: approved task-level issue 7 (integration with the advanced main), one cause, one criteria cluster |

Top-level count: nine subtasks (five composites, four leaves; seventeen leaves in total),
above the soft target of eight. Merging candidates were scored with the Autonomous Decision
Protocol:

| Option | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| A — nine top-level subtasks as listed | 3 | 4 | 4 | 5 | 4 | 20 |
| B — eight: fold T-04 children into T-05 | 4 | 3 | 3 | 2 | 4 | 16 |
| C — eight: fold T-06 into T-01 as a sixth child | 4 | 3 | 3 | 4 | 4 | 18 |

Winner: A. B would put code repairs into the measurement leaf whose revision must contain no
unit-source change after the baseline candidate, and would mix a conditional repair with the
baseline (fails leaf health). C would land runner parallelism before the baseline record,
against REQ-45 and the spec's implementation order. Rejected alternatives also include one
leaf for the whole runner (S2=5, an unhealthy and unreviewable leaf) and one leaf per
requirement group of the spec (fewer than three steps for several, e.g. REQ-12 alone).
Evidence: `contract-subtask-decomposition → ## Decomposition Rules`, `protocol-subtask-classifier → ## Autonomous Subtask Classifier`,
spec Notes → Implementation order, REQ-20, REQ-45.
