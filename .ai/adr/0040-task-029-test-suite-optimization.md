# ADR-0040: All tests in one runner within a 900-second ceiling, with a committed coverage invariant

## Status

Accepted. It amends [ADR-0018](0018-task-06-1-bounded-validator-runtime.md): it delivers that
record's Decisions 2 and 3 in the form below, replaces the timing method of its Decision 4
and limits the "keep budgets out of ordinary-suite wall assertions" consequence of its
Decision 5 to individual tests.

## Date

2026-12-04

## Related Task

- Task: [task-029-test-suite-optimization](../tasks/completed/task-029-test-suite-optimization/state.md)
- Specification: [029 Test suite optimization](../specs/completed/029-test-suite-optimization.md)
- Related pull requests: #230–#240, #242, #244, #245, #247, #248 and the documentation and
  acceptance steps of the same stack
- Related files: `scripts/run-tests.sh`, `scripts/run-tests.py`, `scripts/run_tests_unit.py`,
  `scripts/test-set.json`, `scripts/test-conditions.json`, `scripts/test-coverage-baseline.json`,
  `scripts/check-run-tests.py`, `scripts/validate-contracts.sh` (acceptance scheduler, results
  file and timing), `tests/fixtures/validator-runtime/`, `.ai/context/runbook.md`,
  `scripts/README.md`, `docs/USAGE.md`, `docs/GOLDEN-RUNS.md`,
  `docs/analysis/2026-12-04-test-suite-baseline.md`

## Summary

`bash scripts/run-tests.sh` runs every test of the repository (the default contract validator,
the golden suite, every standalone suite, the instruction checker, the instruction meter and
the runner's own suite) once per run, in parallel, and must finish within 900 s of wall time on
a quiet reference host under each of two reference interpreters. Every full run compares its
executed tests with a committed coverage baseline, so speed cannot be bought with coverage:
removing or skipping a test needs the owner's approval, and renames, injected clocks and
reduced-scale workloads need an independent review. The contract validator runs its 37
acceptance groups four at a time with byte-identical output. The runbook's `test:` command
and the sync preflight are unchanged.

## Context

All tests took about 36 to 38 minutes run one after another on the owner's machine
(2188.9 s under CPython 3.12.16 and 2252.5 s under 3.14 in the 2026-12-04 baseline profile),
no command ran them all, two standalone suites had no documented command, and the runbook
claimed 34 to 52 minutes for the validator alone. The owner required every complete test run
to take at most 15 minutes without trading coverage. Spec 008 had delivered the validator's
warning-prefix guard, the single-pass identity scan and the nested-run guard, but not the
bounded concurrent acceptance groups (ADR-0018 Decisions 2 and 3) or result timing (its
Decision 4), whose DEBUG-trap candidate caused unresolved compatibility regressions. The
validator's outer result inventory is frozen (ADR-0018, ADR-0029 Decision 2), standalone suites
live outside it (ADR-0029 Decision 3), and watchdogs must stay watchdogs (ADR-0020).
Discovery chose one standalone runner with a declarative test-set definition and the
validator scheduler inside the frozen inventory (Solution Design Variant 1), the only variant
that met the requirements while leaving `scripts/sync.sh` and the validator's existing
contract unchanged.

## Decisions

### Decision 1: One standalone runner over a declarative test-set definition

**What was decided:** `scripts/run-tests.sh` launches the standard-library engine
`scripts/run-tests.py` (Python 3.11 or newer, Linux). The tracked definition
`scripts/test-set.json` (schema version 1) lists every unit: its id, kind (`validator`,
`unittest` or `check`), argv with `{python}` substituted by the run interpreter, source,
required modules, job slots, shards, exclusivity, shared resource tokens, memory, expected and
timeout seconds and home isolation, plus the excluded paths with reasons (only the Docker git
matrix). All tests are exactly these 19 units (26 since 2026-12-05: integrating main added six delivery suites and the task validation check as units under the completeness rule). A definition violation exits 2 before any unit
starts, naming the JSON path and the rule. The runner's suite fails when a tracked
`scripts/check-*` suite, `tests/golden-runs.py` or a top-level `tests/` file is neither a unit
source, an exclusion nor reachable from the validator or a unit source, so a new suite cannot
be forgotten. Unittest units run through the bootstrap `scripts/run_tests_unit.py`, which runs
the source as `__main__` as direct execution would and records each test's outcome. A unit is
never retried. The runbook's `test:` key and the sync preflight keep running the validator
alone.

**Why:** A declarative definition makes "all tests" one reviewable list with a completeness
guard; the runner stays outside the frozen validator inventory like the other standalone
suites, and the commands that workflows and deployment already rely on keep their meaning.

**Alternatives:** Running acceptance groups through focused validator flags (their paths
differ from full-run expressions and would drop coverage from the sync preflight); loading
test modules to enumerate tests (`tests/git-rails.sh` runs its suite at module level); a
pytest migration with a parallel plugin (new dependency, rewritten suites); switching the
runbook `test:` command or the sync preflight to the runner (rejected by the owner).

**Consequences:** A new suite joins the definition in the same change that adds it. The
definition's expected seconds and memory are measured values, recalibrated from later
measurements.

### Decision 2: A 900-second ceiling that fails only on a quiet reference host (D-01, D-04)

**What was decided:** A full run (no `--only`) in parallel mode at default jobs on a reference
host (Linux x86-64, at least 8 usable CPUs and 14,336 MiB `MemTotal`) gets the verdict
`within` at most 810 s, `within-margin-warning` up to 900 s, and above 900 s `exceeded` on a
quiet host (exit 4 when every unit passed and coverage holds) or `exceeded-busy` on a busy
host (a stderr warning; the exit code depends only on units and coverage). Any other run
takes the first matching of: `not-applicable` (`interrupted`); `not-enforced`
(`sequential-fallback`) for `--sequential` or an effective job count of 1, which covers
`--jobs 1`, `ORCHESTRAIL_TEST_JOBS=1` and a host with one usable CPU; and `not-applicable`
for a partial selection, a jobs override above 1, a host below the reference or a suspend.
A quiet host has a one-minute load of at most 1.00 and at least 6,144 MiB available at the
start and no foreign suite process sampled at the start or while units run. Wall time is
measured on `CLOCK_MONOTONIC`, boot time on `CLOCK_BOOTTIME`; a gap above 1 s marks a suspend.

**Why:** The owner's requirement needs a regression guard, but a busy host measures
contention rather than the suite, and qualifying runs are quiet by definition.

**Alternatives:** Failing every overrun (A-24, superseded by the owner's answer); medians of
several runs or retries (hide regressions and flakes); per-test wall assertions.

**Consequences:** This overrides ADR-0018 Decision 5's "keep budgets out of ordinary-suite
wall assertions" for the aggregate test run only. Individual tests carry no wall assertion,
and timeouts stay watchdogs whose expiry is a unit failure, not a performance verdict.

### Decision 3: Two reference interpreters, measured in separate runs (D-06)

**What was decided:** The ceiling binds CPython 3.12.16 (selected with
`MISE_PYTHON_VERSION=3.12.16`) and the system CPython 3.14 (`/usr/bin/python3.14`), each run
from a virtual environment holding `pytest` and named by `ORCHESTRAIL_TEST_PYTHON`, measured
one after the other and never summed. The 3.14 environment is created without pip, because
that interpreter has no `ensurepip`, and filled by another environment's pip. Provisioning
happens before the clock starts. A run interpreter below 3.11 or without a required `pytest`
exits 3 before any unit starts.

**Why:** The owner's answer named both interpreters; the 3.11 floor stays the supported
minimum.

**Consequences:** Every measurement, budget and acceptance series is per interpreter.

### Decision 4: Coverage is a committed invariant checked on every full run (D-03, D-05)

**What was decided:** `scripts/test-coverage-baseline.json` (schema version 1) is written by
`run-tests.sh --write-baseline` from a sequential full run of a clean `HEAD` under CPython
3.12.16 in which every unit passed and every test condition was known. It holds the unit ids,
every executed test identity with its outcome, each validator acceptance group's inner run and
skip counts, the statically parsed inventory of test methods with their skip markers, the test
conditions of `scripts/test-conditions.json` and the approved changes. Every full run
compares itself with it and exits 6 when every unit passed but a baseline identity is missing,
not passing or newly skipped, a unit is missing, a group ran fewer or skipped more tests, or a
static method is missing or has more skip markers. A condition whose value differs from the
baseline's lets its listed conditional tests skip within `max_extra_skips`. The runner's suite
fails when the current baseline loses anything that any committed version recorded, and
`--write-baseline --previous` refuses such a version. An approved change counts only when
complete: `removed`, `skipped`, `count-reduced` and `unit-removed` need the owner; `renamed`
and `clock-injected` need an independent review and passing replacements; `reduced-scale`
needs an independent review or the owner and a tracked evidence file proving the smaller
workload still crosses every boundary of the original. Because the comparison cannot see a
weakened assertion, a swapped table row or a smaller workload, every change to a test file
needs an independent review record confirming none of these happened.

**Why:** The owner's invariant that coverage must not be traded has to survive the delivery
and every later change, not only the acceptance runs.

**Alternatives:** Parsing verbose unittest output for identities (docstrings and interleaved
output make it unreliable); counting tests only (a renamed or swapped test passes unseen);
owner approval for reduced-scale workloads (replaced by independent review with evidence, D-05).

**Consequences:** Removing or skipping a test, or shrinking a validator group, is a recorded
owner decision. The baseline is regenerated with `--previous` when tests are added.

### Decision 5: The runner schedules units by expected time within slots, memory and exclusivity, and owns their processes

**What was decided:** Default jobs is the usable CPUs (the affinity reduced to the rounded-up
cgroup v2 quota); `--jobs` or `ORCHESTRAIL_TEST_JOBS` override it, clamped to 64. A free slot
starts the waiting item with the largest expected seconds that fits: its slots, no running
exclusive unit, no shared resource token with a running unit, and the running units' memory
within 80 % of `MemAvailable` (always admissible when nothing runs). A unittest unit with
shards runs as that many bootstrap processes, each selecting its tests by a digest of the test
identity, and its records are their union. Each item runs in its own session with a marker in
its environment, a private temporary directory and, when declared, private home directories;
the runner is a child subreaper, stops a unit's remaining processes when it ends and every
other adopted process when the run ends, counts them as leaked, and on SIGINT or SIGTERM stops
everything, writes the report and exits 130 or 143. `--sequential`, or an effective job count
of 1 (`--jobs 1`, `ORCHESTRAIL_TEST_JOBS=1` or one usable CPU), runs the units one at a time in
definition order without shards as the rollback mode, with the ceiling `not-enforced` and the
validator given one job. The golden suite runs in four
shards, the validator on four slots. The capture helper suite, first exclusive, runs beside
other units since ten consecutive runs under one busy loop per usable CPU passed.

**Why:** Starting the longest admissible work first shortens the critical path, while the
admission rules keep the host from swapping and the ownership rules keep one unit's
processes from outliving it or leaking into another's results.

**Consequences:** A unit becomes non-exclusive only with loaded-run evidence. Results never
depend on job count: reports at one and three jobs compare equal against the baseline.

### Decision 6: The validator runs its acceptance groups concurrently with unchanged output

**What was decided:** The acceptance scheduler lives between `# >>> acceptance scheduler` and
`# <<< acceptance scheduler`, after the result helpers. Each of the 37 acceptance groups keeps
its literal two-line `check` text, wrapped unchanged in a here-document that
`acceptance_literal_group` parses and registers; any other text exits 2 before a group runs,
so the frozen inventory's names, expressions and order and the literal-form consumers stay
unchanged. `ORCHESTRAIL_TEST_JOBS`, read after the version warning and before the first
result, sets the groups that run at once: unset, the usable CPUs up to 4; set, a positive
integer clamped to 37, else exit 2. Focused flags never read it. With one job, or before bash
5.1, every group runs inline in the validator's own shell. With more, each group runs in a
worker with its own process group and a marker in its environment; its streams, result and
group log go to private files and are replayed at the group's block in registration order,
and a worker that leaves no complete record reports `acceptance worker record missing`. When
a worker ends, its remaining processes are stopped (TERM, then KILL after 2 s) before its
slot is reused, and the region returns only after every owned process has ended. Only groups
in the parallel table (all 37, after a resource inventory found no shared tracked file,
port, lock or home write) run beside others; any other group runs alone. The start-first
list starts git-rails, then the state tool, before the others, without changing the printed
order. The stdout of a one-job run equals the four-job stdout byte for byte, and the default
run's summary, exit rule and focused flags are unchanged.

**Why:** This delivers ADR-0018 Decisions 2 and 3 within the frozen inventory. The literal
registration keeps every frozen byte that the oracle and the consumer tests check; the
start-first list moves the longest group (git-rails, about 500 s under load) to the start of
the region.

**Alternatives:** Registration lines replacing the literal checks (break two frozen tests and
need an exception); one function per group (more indirection); retries of a group that fails
under contention (it leaves the parallel table instead).

**Consequences:** A new acceptance group goes through the schema-2 amendment with an
independent verdict, a reviewed source-guard re-pin and refreshed identity-ledger rows, and
joins the parallel table only after its resources are inventoried.

### Decision 7: Validator timing from `/proc/uptime` without a DEBUG trap (D-02)

**What was decided:** `ORCHESTRAIL_TEST_TIMINGS=1` adds one `  time_ms=<n>` line after each
result: inside the acceptance region the worker's own duration, elsewhere the time since the
previous result, both read from `/proc/uptime` with the `read` builtin. `ORCHESTRAIL_TEST_RESULTS`
names a results file with one record per result (status and description) and a group log per
acceptance group, from which the runner takes each group's inner test counts. Without these
variables the output is unchanged; the runner sets both for its validator unit.

**Why:** The DEBUG-trap candidate of ADR-0018 Decision 4 caused unresolved compatibility
regressions; timing serves attribution in profiles, while acceptance uses the runner's
monotonic clock.

**Consequences:** This replaces ADR-0018 Decision 4's pre-expansion sampling. Inter-result
deltas outside the region attribute shared work to the following result, which the profile
states.

### Decision 8: The budget is planned from measured contention

**What was decided:** The plan simulates the scheduler with each unit's sequential wall
multiplied by its slowdown measured in a full parallel run (the validator's prefix, groups and
tail separately, the golden shards from their measured walls, the capture helper suite from
its slowest loaded run), shows every scenario with 10 % longer walls, and plans for 720 s.
Expected seconds and memory in the definition follow the latest measurement when it differs
by more than 20 %. Delivery stops for the owner when the ceiling cannot be met without a
`removed`, `skipped`, `count-reduced` or `unit-removed` change.

**Why:** The first plan, which assumed ideal processor sharing, predicted 586 s; the first
parallel run took 955 s. The recalibrated model reproduced that run at 952.1 s.

**Consequences:** The recalibrated plan predicts 786.8 s (CPython 3.12.16) and 821.8 s (3.14),
within the ceiling but above the 720 s target; the levers in reserve (injected clocks for the
git-rails waits with a retained real-time test, shared fixture setup in the inventory
amendment suite, single-pass validator scanners, isolated golden candidate writes) need no
owner approval and are planned when a measurement departs from the table by more than 20 %.

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Which commands do all tests use? | `bash scripts/run-tests.sh`; the runbook `test:` and the sync preflight stay unchanged (owner, 2026-12-03) | The runner is additive; `scripts/sync.sh` is unchanged against the starting revision |
| Does a busy-host overrun fail? | No, it warns as `exceeded-busy`; only a quiet-host overrun exits 4 (owner, 2026-12-03) | Decision 2 |
| Which interpreters bind the ceiling? | CPython 3.12.16 and the system 3.14, each separately (owner, 2026-12-03) | Decision 3 |
| Who approves reduced-scale workloads and renames? | An independent review with evidence; the owner may also approve reduced scale (owner, 2026-12-03) | Decision 4 |
| How often does a delivery step run the complete validator? | Once per leaf, on the committed tree; the reviewer reuses that run when it is bound to the reviewed revision (owner, 2026-12-04) | Delivery practice only; final acceptance and the run before main stay mandatory |

## Rejected Options

- A separate runner per suite family, or a framework migration (Solution Design Variants 2 and 3).
- Cross-run result reuse beyond interpreter bytecode removed by a cold start; scoped check
  selection belongs to a separate specification.
- Medians, retries, per-test wall assertions and a new exception in the nested-run guard.
- Third-party dependencies other than `pytest` for the golden suite; a change to the Python
  3.11 minimum.

## Implications for Future Work

- A new suite becomes a unit, an exclusion or a validator reference in the change that adds it.
- A change that adds tests regenerates the baseline with `--previous`; a change that removes,
  skips or shrinks tests carries a complete approved change and an independent review.
- A unit's exclusivity, shards or slots change only with measured evidence, and the budget
  table is updated with the measurement.
- The runner prints a single generic `pytest` provisioning command; one per interpreter
  minor version, as documented in `docs/GOLDEN-RUNS.md`, remains a follow-up.

## Verification

- The runner suite `scripts/check-run-tests.py` and the validator runtime, oracle,
  characterization, warning, nested-guard and identity suites passed under both reference
  interpreters at each step of the stack that touched their inputs; complete default
  validator runs with one and four jobs gave identical stdout apart from timing lines and
  identical results files.
- The second full parallel measurement (2026-12-04, revision `b00a436`, default 8 jobs, host
  not quiet) took 760.9 s under CPython 3.12.16 and 732.7 s under 3.14, verdict `within`, all
  19 units passed and no coverage violation
  ([baseline record](../../docs/analysis/2026-12-04-test-suite-baseline.md)).
- Acceptance series (2026-12-05, revision `268f78e`, cold start on a quiet host, default
  8 jobs): three consecutive qualifying runs per reference interpreter took 665.8, 757.1 and
  756.6 s under CPython 3.12.16 and 751.3, 750.5 and 681.5 s under 3.14, every run verdict
  `within`, all 19 units passed and no coverage violation; the controller suite passed under
  both interpreters ([acceptance record](../../docs/analysis/2026-12-04-test-suite-acceptance.md)).
  An earlier series at `4e37104` was repeated after an independent review found one test's
  bound loosened; the record keeps it.
- Planned makespan: the recalibrated budget predicts 786.8 s and 821.8 s, above the 720 s
  planning target. On 2026-12-05 the specification's bound on the planned makespan was
  revised to the 900 s ceiling, with 720 s kept as the stated planning target (decision
  D-07 of the specification), because the ceiling is met by measurement and the critical
  path, the git-rails group, is many hook invocations rather than waits; the reserve levers
  above remain the follow-up for the target.

## References

- Task: [state](../tasks/completed/task-029-test-suite-optimization/state.md)
- Specification: [029](../specs/completed/029-test-suite-optimization.md)
- Related decisions: ADR-0018, ADR-0020, ADR-0029, ADR-0036
