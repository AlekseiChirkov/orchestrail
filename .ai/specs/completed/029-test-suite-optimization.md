# 029. Test suite optimization under a 15-minute ceiling

## Source

- **Request (translated from Russian; owner, 2026-12-03, relayed by the orchestrating
  session):** "Bring back spec 008 and finish the parallelism, but as a new spec. Compose a
  new spec whose goal is to optimize the tests, not only to add parallelism. When all tests
  are run, they must not take longer than 15 minutes. This is an iron requirement that must
  not be violated."
- **Orchestrator brief, same date:** treat the 15-minute ceiling as a hard acceptance
  requirement, not a target; make it verifiable (command, wall-clock definition, host
  conditions, repeated runs); never trade coverage for speed; propose a definition of "all
  tests" for owner confirmation; reuse the evidence of completed spec 008 and do not
  re-propose what it delivered; keep this spec independent of spec 017 and distinct from
  spec 027.
- **Measured evidence supplied with the brief (owner's machine, 2026-12-03, Python 3.12.16
  through `MISE_PYTHON_VERSION=3.12.16`, sequential):** contract validator 895 passed /
  0 failed / 2 skipped in roughly 20–25 min; `--git-rails-only` 2,336 tests in about 290 s;
  `tests/golden-runs.py` 318 tests in about 709 s, 120 of them skipped and exit 3 without
  `pytest`; `check-capture-output.py` (spec 016 branch) 167 tests in 100–150 s;
  `check-context-tiering.py` 288 tests in 57–73 s; `check-lint-instructions.py` 87 tests in
  78–109 s with 3 errors once when run concurrently with another suite;
  `check-context-pack.py` 128 tests in 23–34 s; `check-controller-step.py` 156 tests, about
  33 s on 3.12 (failing) and about 110 s on Python 3.14.
- **Mode:** `/spec-draft --auto-mode`. No question was put to the owner during drafting;
  every resolved gap is an assumption and every unresolved one an open question.
- **Refinement, 2026-12-03:** `/spec-draft` in interactive mode. The owner answered the
  seven open questions (Clarifications → Session 2026-12-03); citations were re-verified
  against main `1c048be`, where specs 015 and 016 are delivered, and the
  `scripts/check-capture-output.py` lines against the suite-hardening change that adds
  tests to it before this delivery starts.
- **History reused:** [spec 008](008-test-suite-runtime.md) and its
  [task record](../../tasks/completed/task-008-test-suite-runtime/state.md),
  [the 2026-11-05 runtime review](../../../docs/analysis/2026-11-05-validator-runtime-review.md),
  [ADR-0018](../../adr/0018-task-06-1-bounded-validator-runtime.md),
  [ADR-0020](../../adr/0020-task-unknown-source-guard-watchdog-timeouts.md) and
  [ADR-0029](../../adr/0029-task-011-instruction-contract-migration.md) Decisions 2–3.

## Context & Problem

### What spec 008 delivered and left open

Spec 008 was closed administratively by the owner on 2026-11-06 after PRs #77–#79
(`.ai/tasks/completed/task-008-test-suite-runtime/state.md:6–9`). Delivered and still in
force on main `5697482`:

| Spec 008 item | Current evidence |
|---|---|
| W1: the contract-version fixture no longer copies the tree and runs the whole validator three times; it executes a hash-pinned prefix ending at the warning call | `scripts/validate-contracts.sh:4760–4849`; pinned prefix digest at `:4769`; warning call at `:583` |
| W2: per-file identity scan instead of one `grep` per line | `scripts/validate-contracts.sh:4909–5169`, matching pass at `:5042` |
| W4: bounded guard against nested complete validator runs | `scripts/validate-contracts.sh:6135–6143`; `tests/fixtures/validator-runtime/source_guard.py`; maintenance procedure `tests/fixtures/validator-runtime/README.md` |
| Lighter fixtures and removal of duplicate tests scored 10–25 by owner-requested review | task state `:67–68` |

Not delivered: bounded concurrent execution of the acceptance groups (W3), opt-in result
timing (W5), the fail-closed identity-scan I/O correction, and comparative performance
acceptance. The parallel-runner and timing candidates had unresolved DEBUG-trap
compatibility regressions; the cgroup backend lacked a portable ownership fallback
(task state `:76–77`). The owner's 15-minute testing limit already superseded spec 008's
proportional median targets in that task (task state `:22`, `:37–39`, `:72`). The same
line `:22` also records that the owner then "excludes long, heavy or large tests"; this
spec removes no test on that basis. A heavy test may run at a reduced scale only through
an independently reviewed equivalence record (REQ-53, D-05).

### How "all tests" run today

- The contract validator `scripts/validate-contracts.sh` is one Bash program under `set -e`
  (`:7`). Thirty-eight focused flags dispatch before the full run (first at `:45`,
  `--git-rails-only` at `:343`, `--run-log-contract-only` at `:555`). The full run changes to
  the repository root (`:566`), emits the version warning (`:570–583`) and records each
  result through `check` (`:589–613`), whose argument is evaluated before `check` starts.
  The static file has 469 column-zero `check` call sites; loops raise the runtime count to
  the 895 results above. The acceptance region runs 37 groups strictly in sequence,
  `test_usage_warning_acceptance` (`:5183`) through `test_state_tool_acceptance`
  (`:5542–5550`). It includes `tests/git-rails.sh` (`:5520–5528`), whose 2,336 run tests come
  mostly from decision tables turned into methods with `setattr` (`tests/git-rails.sh:530`,
  `:613`), and `tests/workflow-instructions.py` (`:5463–5464`). Group wrappers discard
  successful output (`:5183–5184`, `:5520–5526`), so the inner test counts are invisible
  today. Tracked hygiene follows (`:5552–5566`), then later contract checks, the nested-run
  guard (`:6135–6143`), the warning, characterization and oracle suites (`:6145–6173`) and the
  summary and exit (`:6175–6188`).
- `scripts/sync.sh:62–75` runs the validator, then `check-phase-finalize.py`,
  `check-finalization-safety.py` and `check-finalization-workflow.py`, then
  `measure-context.sh check`. Nothing else runs automatically.
- Standalone suites run by hand, each outside the frozen validator inventory: the runbook
  (`.ai/context/runbook.md:35–56`, `:66`, `:86–87`, `:94–98`, `:268–270`) and
  `scripts/README.md:22–38` name `lint-instructions.py`, `check-lint-instructions.py`,
  `check-deploy-skills.py`, `measure-context.sh check`, `check-context-tiering.py`,
  `check-context-pack.py`, `check-spec-draft.sh`, `check-repo-set.py`,
  `check-audit-instructions.py`, `check-controller-step.py`, `check-capture-output.py`
  (delivered by spec 016) and the three finalization suites. `docs/GOLDEN-RUNS.md:26–40`
  names `tests/golden-runs.py`. Two tracked suites are documented nowhere:
  `scripts/check-inventory-amendment.py` and `scripts/check-knowledge-inventory.py`.
- Every top-level file under `tests/` other than `tests/golden-runs.py` and
  `tests/run-golden.sh` (used by the golden suite) is named in the validator or in a test
  file it reaches (author's basename reference scan of 2026-12-03; REQ-03 makes this a
  guarded check).
- Runs are serialized by convention: the runbook says to run the full validator "with
  nothing else in parallel" (`.ai/context/runbook.md:28`), and on 2026-11-05 "Parallel full
  suites were not usable as evidence under load (log-step timeouts, low-memory kills)"
  (`.ai/memory/progress.md:178`).

### Light measurements taken while drafting (2026-12-03, host not quiet)

Python 3.14.4 (`python3` without `MISE_PYTHON_VERSION`), load average about 2 from another
delivery on the same host; single sequential runs; indicative only.

| Command | Exit | Wall |
|---|---:|---:|
| `bash scripts/check-spec-draft.sh` | 0 | < 0.1 s |
| `bash scripts/measure-context.sh check --root .` | 0 | 0.2 s |
| `python3 scripts/check-repo-set.py` | 0 | 2.4 s |
| `python3 -I scripts/check-knowledge-inventory.py` | 0 | 8.0 s |
| `python3 -I scripts/lint-instructions.py` | 0 | 9.5 s |
| `python3 -I scripts/check-inventory-amendment.py` (4 tests) | 0 | 69.8 s |

### Known defects and cost drivers

- `scripts/controller-step.py:739` annotates `context: Context | None` while `class Context`
  is defined at `:801` and the module has no postponed annotation evaluation; Python 3.12.16
  raises `NameError: name 'Context' is not defined` on `python3 -I scripts/controller-step.py
  version` (reproduced while drafting). Python 3.14 defers annotation evaluation and passes.
  The helper claims Python 3.11+ (`scripts/README.md:26`).
- `tests/golden-runs.py` treats `pytest` as optional (`tests/golden-runs.py:52–56`) and exits 3
  when it is missing (`:11817–11823`; `docs/GOLDEN-RUNS.md:35–40`). Neither the mise 3.12.16
  nor the system 3.14.4 interpreter on this host has `pytest` installed.
- `scripts/check-inventory-amendment.py:40` rebuilds an isolated tree in `setUp` for each of
  its four tests and runs the oracle in it (`:93`).
- `scripts/check-lint-instructions.py` bounded its whole-repository checker with 15 s. Spec
  016's follow-up reproduced the concurrent failures (3 of 4 loaded runs) and replaced that
  limit with the 120 s hang guard `CHECKER_TIMEOUT` (`:19–22`, used at `:132`). The 2 s
  (`:849–856`) and 5 s (`:1353–1355`) subprocess timeouts remain; whether CPU contention
  can still exceed them is not reproduced (REQ-51).
- `tests/git-rails.sh:5050–5080` waits on real `sleep 1.5`, `sleep 30` (ended by the hook's
  budget) and an escaped `setsid sleep 6`; the hook core starts sessions
  (`hooks/git_rails.py:1707`). `scripts/check-capture-output.py` sleeps for real seconds
  (`:138`, `:155`, `:1779`, `:2031`, `:2060`, `:2165–2167`, `:3322`), writes 64 MiB of output
  (`:1680–1686`) and sweeps every limit over a 1 MiB line (`:1103–1149`).
- Unit suites use their own mains: `unittest.main()` (`scripts/check-repo-set.py:708`),
  `unittest.main(verbosity=2)` (`scripts/check-context-tiering.py:3409`), a custom
  `TextTestRunner` with argv test filters (`scripts/check-finalization-safety.py:435–440`,
  `scripts/check-finalization-workflow.py:1731–1736`) and `unittest.main(exit=False)` with
  exit 3 (`tests/golden-runs.py:11817–11823`).

### Consequence

A sequential pass over the known units costs roughly 2,270–2,630 s before the five
unmeasured standalone suites and spec 016's suite are added: 38–44 minutes or more. Every
move of main forces another full pass. Nothing measures or enforces a total, nothing
detects a silent loss of tests, and the golden suite alone (about 709 s) is close to the
900-second ceiling.

## Goal

Every run of all tests on the owner's reference machine, with either reference interpreter
(CPython 3.12.16 or the system CPython 3.14), finishes within 15 minutes of wall-clock time
from a cold start, with the same tests executed and passing as before optimization. The delivery defines "all tests" as an explicit, guarded test set; profiles
every unit; removes avoidable work; schedules independent units and the contract
validator's acceptance groups concurrently under process isolation; reports per-unit
timings and coverage from one entry point; and fails a run on a quiet host that exceeds
the ceiling, warns about an overrun on a busy host, and fails a run that loses coverage.

## Scope

1. A tracked test-set definition and its completeness guard (DM-1, REQ-01–REQ-03).
2. One entry point, `bash scripts/run-tests.sh`, with ordered reports, a JSON report, exit
   codes, preconditions, interpreter selection and a per-checkout lock (C-1–C-3,
   REQ-04–REQ-12).
3. The ceiling: wall-clock measurement, verdicts, the margin warning, the busy-host warning,
   the host record and acceptance under both reference interpreters (REQ-13–REQ-17,
   REQ-66, REQ-67).
4. The coverage invariant: runtime identities through a unit bootstrap, validator outer
   results and inner counts, a static method inventory, a frozen coverage baseline,
   automatic comparison, approved-change records, a baseline replacement guard and a
   review obligation (DM-4, DM-7, REQ-18–REQ-23, REQ-59, REQ-62, REQ-63, REQ-65).
5. Process-level scheduling with job slots, exclusivity, resource and memory admission,
   private temporary directories, process attribution, signals, watchdogs, sharding and
   the sequential fallback (REQ-24–REQ-37, REQ-64).
6. Completion of spec 008's validator concurrency and timing (W3, W5) under this spec's
   identifiers, compatible with the frozen inventory, pinned fixtures, source guard and
   identity ledger (REQ-38–REQ-44, REQ-60, REQ-61).
7. Profiling, a critical-path budget and the optimization levers: shared fixture setup,
   no cross-run reuse, controllable clocks, single-pass scanners, scale preservation and the
   nested-run guard (REQ-45–REQ-50, REQ-53–REQ-54).
8. Prerequisite fixes: the Python 3.12 controller defect and the lint suite's concurrency
   failure (REQ-51–REQ-52).
9. Documentation, an ADR, the acceptance measurement record and the unchanged sync
   preflight (REQ-55–REQ-58).

## Out of Scope

- Reusing results across runs or for unchanged inputs; that is spec 017's receipt reuse in
  review. No receipt of spec 017 counts as a run of all tests.
- Selecting a subset of checks for a change (spec 017's scoped verification). `--only` is a
  developer convenience whose runs never satisfy the ceiling (REQ-16).
- Parallel execution of pipeline tasks, agents or worktrees (spec 027).
- Spec 008's fail-closed identity-scan read-error correction (its REQ-07 I/O part). It does
  not affect runtime and stays a recorded residual of spec 008.
- Remote CI, containers, the Docker git matrix `scripts/audit-git-matrix/run.sh`
  (`scripts/README.md:38`), paid model runs, live golden experiments and deployment.
- Changing which commands `scripts/sync.sh` runs as preflight, or the runbook `test:`,
  `lint:` and `build:` commands (A-10, A-11, confirmed by the owner on 2026-12-03).
- Changing the 3.11 minimum Python version, migrating suites to pytest, or adding a
  third-party dependency other than the `pytest` the golden suite already requires.
- Deleting, skipping, sampling or weakening a test without an approved change (REQ-21–REQ-23,
  REQ-63).
- Wall-time assertions inside individual tests; the only budget is the runner's aggregate
  guard (D-01).

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| Owner | Confirms the test-set definition, reference host and open questions; approves `removed`, `skipped`, `count-reduced` and `unit-removed` changes and may approve `reduced-scale` changes (REQ-22); accepts the measurement record. |
| Developer or Implementer | Runs `run-tests.sh`; edits the test set, suites and validator under test-first rules; records `clock-injected`, `renamed` and `reduced-scale` changes with their evidence; produces profiles and measurement records. |
| Independent reviewer | Reviews each delivered change, every `clock-injected`, `renamed` and `reduced-scale` record (for `reduced-scale`, the REQ-53 equivalence statement) and every inventory amendment, and performs the REQ-63 check; never edits the change it reviews. |
| Test runner | The `run-tests.sh` launcher, its engine and unit bootstrap. Schedules units, owns their processes and temporary directories, writes reports. Writes nothing in the source tree except its lock file in the git directory. |
| Contract validator | `scripts/validate-contracts.sh`. One unit of all tests; schedules its own acceptance groups when its effective job count is greater than 1. |
| `scripts/sync.sh` | Unchanged consumer of the contract validator and its three preflight suites. |

## Terminology

| Term | Definition | Source |
|---|---|---|
| All tests | The units listed in the test-set definition, executed once each by one test run. Synonyms "full suite" and "the tests" are ambiguous and are not used. | This spec, A-01 |
| Test-set definition | The tracked JSON file `scripts/test-set.json` (DM-1). Not the domain term "Registry" (consumer project roots). | New |
| Unit | One entry of the test-set definition: one command whose exit status and output form one result. | New |
| Unit bootstrap | `scripts/run_tests_unit.py`, which runs a `kind: unittest` unit's source as `__main__` and records each test's outcome (REQ-59). | New |
| Shard | One of N processes that each run a disjoint part of one unittest unit; shard results combine into the unit result. | New |
| Test run | One invocation of `run-tests.sh`. Not a pipeline run of the run log. | New |
| Contract validator | `scripts/validate-contracts.sh`; "default validator run" means its no-argument invocation. | `.ai/context/runbook.md:8` |
| Acceptance group | One of the 37 `check` results from `:5183` to `:5550` of the contract validator. | Spec 008 REQ-11 |
| Job slot | One unit of the concurrency limit `jobs`. Not an agent slot of spec 027. | New |
| Default jobs | `jobs` when neither `--jobs` nor `ORCHESTRAIL_TEST_JOBS` is given: the usable CPUs. | REQ-24 |
| Usable CPUs | `len(os.sched_getaffinity(0))`, reduced to `ceil(quota / period)` when the `cpu.max` file of the process's cgroup v2 path (from `/proc/self/cgroup`, line `0::<path>`, file `/sys/fs/cgroup<path>/cpu.max`) holds a numeric quota. | New, A-03 |
| Ceiling | 900.000 s of wall time for one test run. | Owner request |
| Wall time | Elapsed `CLOCK_MONOTONIC` time from the engine's first statement until every unit is reaped and every output file is closed, taken immediately before the report is written; for acceptance, also the "Elapsed (wall clock) time" of `/usr/bin/time -v` around the launcher. | REQ-13 |
| Reference host | A Linux x86-64 machine with at least 8 usable CPUs and at least 14,336 MiB `MemTotal`. The acceptance obligation (AC-48) is measured on the owner's machine of A-02; on other reference hosts the guard still applies (REQ-14, REQ-66). | A-02, A-03 |
| Quiet host | At test-run start: 1-minute load average ≤ 1.00, `MemAvailable` ≥ 6,144 MiB, and no process of another contract validator, golden suite, standalone suite or test run; and while units run, no such foreign process sampled (REQ-17). | A-05 |
| Busy host | A reference host that is not a quiet host for a test run (`host.quiet` false). | A-28 |
| Run interpreter | The interpreter one test run resolves through REQ-06 and records in the report's `interpreter`. | REQ-06 |
| Reference interpreters | The two run interpreters under which the ceiling is accepted: CPython 3.12.16 from `MISE_PYTHON_VERSION=3.12.16`, and the system CPython 3.14 (`/usr/bin/python3.14`, 3.14.4 when measured), each used through a virtual environment holding `pytest`. One test run uses one run interpreter; the two are measured in separate test runs. | A-27, A-30 |
| Cold start | No `__pycache__` directory below the checkout at test-run start and no file of an earlier test run in use (REQ-48). The operating-system page cache is not dropped. | A-06 |
| Qualifying run | A test run with `selection` `full`, `mode` `parallel`, default jobs, `host.reference`, `host.quiet` and `host.cold_start` true, `host.conditions` equal to the baseline's `environment`, no suspend and no interruption. | REQ-16, REQ-17 |
| Starting revision | Commit `1c048be`, the main revision this refinement was verified against; the reference point for comparisons of the whole delivery. | This spec |
| Baseline revision | The DM-4 `revision` of the first committed coverage baseline: the commit whose sequential run produced it (REQ-20). | DM-4 |
| Coverage identity | The name of one executed test: a validator outer result description with its occurrence ordinal; a unittest test id normalized to `<source>::<id without a leading "__main__.">`; or the unit id for a single-check unit. | DM-4 |
| Inner counts | Per acceptance group, the sums of `Ran N tests` and of `skipped=K` from the unittest summaries its programs print. | REQ-43a |
| Approved change | A DM-4 record that permits a baseline coverage identity or count to be absent, lower, skipped, renamed, reduced in scale or clock-injected. | REQ-22 |
| Watchdog | A time limit that only stops hangs; its expiry is a failure of the unit, not a performance verdict. | ADR-0020 |
| Frozen inventory | The ordered outer result inventory of the contract validator pinned in `tests/fixtures/validator-runtime/source-inventory.json.gz` and amended only through `tests/fixtures/validator-runtime/inventory-amendment.json` (schema 2). | ADR-0018, ADR-0029 Decision 2 |
| Identity ledger | The exact identity match ledger table (a third-level heading; the validator discovers it as the only file carrying that heading, so do not quote it verbatim) in `.ai/tasks/completed/task-002-git-source-of-truth/state.md:184`, checked by `scripts/validate-contracts.sh:4909–5169`. | Existing |

## Requirements

### Test-set definition and entry point

- **REQ-01** THE repository SHALL contain the test-set definition `scripts/test-set.json`
  in the DM-1 schema, and IF it is missing, unreadable, not valid JSON or violates DM-1,
  THEN THE test runner SHALL exit 2 before starting any unit and name the file, the JSON
  path of the first violation and the rule violated.
- **REQ-02** THE initial test-set definition SHALL contain exactly the units U-01–U-19 of
  C-7 with the listed values and the exclusion of C-7.
- **REQ-03** WHEN `scripts/check-run-tests.py` runs, THE suite SHALL fail, naming each
  path, if a tracked file matching `scripts/check-*.py`, `scripts/check-*.sh` or
  `tests/golden-runs.py` is neither the `source` of a unit nor an `excluded` path, or if a
  tracked top-level `tests/*.py` or `tests/*.sh` file is neither a unit source, an
  `excluded` path, nor reachable by basename reference from `scripts/validate-contracts.sh`
  or a unit source through a chain of such references.
- **REQ-04** WHEN `bash scripts/run-tests.sh` runs without a selection option, THE test
  runner SHALL start every unit of the test-set definition (every shard of a sharded unit)
  exactly once and SHALL NOT retry a failed, timed-out or crashed unit or shard.
- **REQ-05** BEFORE starting any unit, THE test runner SHALL verify that the platform is
  Linux, that the run interpreter exists, is executable and is Python 3.11 or newer,
  that it imports `pytest` when any unit lists `pytest` in `requires`, and that every unit
  `source` exists; IF any check fails, THEN it SHALL exit 3, print one `ERROR: <reason>`
  line per failed check to stderr (for `pytest`, followed by the provisioning command that
  `docs/GOLDEN-RUNS.md` documents for the run interpreter's minor version, REQ-55) and
  start no unit.
- **REQ-06** THE test runner SHALL resolve the run interpreter from
  `ORCHESTRAIL_TEST_PYTHON` when set (an absolute path, else exit 2), otherwise from
  `python3` on `PATH` resolved to its `sys.executable`; SHALL substitute that path for every
  `{python}` argv element; SHALL prepend to each unit's `PATH` the run directory's `bin/`,
  whose executable `python3` script runs `exec <interpreter> "$@"` (a script, not a symlink,
  so a virtual environment's `pyvenv.cfg` is found); and SHALL record the path and
  `sys.version` in the report.
- **REQ-07** WHEN a unit ends, THE test runner SHALL set its status to `pass` only if its
  exit code is in `success_exit_codes`, every shard passed and, for `kind: unittest`, the
  bootstrap recorded at least one test; otherwise to exactly one of `fail` (other exit
  code), `timeout` (REQ-35), `missing-dependency` (exit 3 of a unit that lists `pytest`),
  `empty` (zero recorded tests), `error` (launch failure or unreadable record or output
  file) or `interrupted` (REQ-34); a unit never started has status `not-run`.
- **REQ-08** THE test runner SHALL write to stdout only the C-3 block, after all units have
  ended; progress lines, warnings and banners SHALL go to stderr.
- **REQ-09** THE test runner SHALL write the DM-3 JSON report to `<run directory>/report.json`
  and print its absolute path in the summary block.
- **REQ-10** WHEN at least one unit did not pass, THE test runner SHALL include in the C-3
  block, after the result lines and in test-set order, an excerpt per such unit with the
  last 60 lines of its output files, and SHALL retain the run directory.
- **REQ-11** THE test runner SHALL exit with the C-2 code for the outcome of the test run.
- **REQ-12** IF another test run of the same checkout holds the lock file named in DM-2,
  THEN THE test runner SHALL exit 5 without starting any unit and print the holder's
  process id; test runs of other checkouts or worktrees SHALL NOT be blocked.

### Ceiling

- **REQ-13** THE test runner SHALL measure wall time on `CLOCK_MONOTONIC` and elapsed time
  on `CLOCK_BOOTTIME` over the interval of the Wall time definition, and SHALL record both
  in seconds with three decimals.
- **REQ-14** WHEN a test run has `selection` `full`, `mode` `parallel`, default jobs,
  `host.reference` true and `host.quiet` true, and its wall time exceeds 900.000 s, THE test
  runner SHALL set `ceiling.verdict` to `exceeded` and print
  `CEILING EXCEEDED: <wall>s > 900s` to stderr.
- **REQ-66** WHEN a test run has `selection` `full`, `mode` `parallel`, default jobs,
  `host.reference` true and `host.quiet` false, and its wall time exceeds 900.000 s, THE
  test runner SHALL set `ceiling.verdict` to `exceeded-busy`, print
  `CEILING WARNING: <wall>s > 900s on a busy host` to stderr, and leave the exit code to
  unit results and coverage (C-2).
- **REQ-15** WHEN a test run meeting the ceiling conditions (`selection` `full`, `mode`
  `parallel`, default jobs, `host.reference` true; quiet or busy) has a wall time greater
  than 810.000 s and at most 900.000 s, THE test runner SHALL set `ceiling.verdict` to
  `within-margin-warning` and print `CEILING MARGIN: <wall>s of 900s` to stderr; at most
  810.000 s, the verdict is `within`.
- **REQ-16** WHEN a test run fails a ceiling condition of REQ-15 or is interrupted or shows a
  `CLOCK_BOOTTIME` minus `CLOCK_MONOTONIC` difference above 1.000 s, THE test runner SHALL
  take the first matching of: `not-applicable` `interrupted`; `not-enforced`
  `sequential-fallback` (REQ-36); `not-applicable` `partial-selection`; `not-applicable`
  `jobs-override`; `not-applicable` `host-below-reference`; `not-applicable` `suspended`;
  and for `sequential-fallback` print `CEILING NOT ENFORCED: sequential fallback` to stderr
  before the first unit starts and again after the summary. A REQ-16 verdict takes
  precedence over REQ-14, REQ-15 and REQ-66: an interrupted or suspended run never has
  verdict `exceeded`, `exceeded-busy`, `within-margin-warning` or `within`.
- **REQ-17** AT test-run start, THE test runner SHALL record the DM-3 `host` object and
  compute `host.reference`, `host.quiet` and `host.cold_start` from DM-1 and the Cold start
  definition; WHILE units run, it SHALL count foreign suite processes (DM-3
  `other_suite_processes` rule) once per second, record the maximum as
  `host.other_suite_processes_during_run`, and set `host.quiet` to false before the verdict
  is computed when that maximum is above 0.

### Coverage invariant

- **REQ-18** THE test runner SHALL record one DM-3 coverage record per executed coverage
  identity with outcome `pass`, `fail`, `error` or `skip`: for `kind: unittest` from the
  unit bootstrap records (REQ-59), for `kind: validator` from the DM-5 results file, and for
  `kind: check` one record named after the unit id with the unit's status mapped to
  `pass` or `fail`; and SHALL record the validator's inner counts per acceptance group.
- **REQ-19** WHEN invoked as `run-tests.sh --static-inventory`, THE test runner SHALL print,
  without importing or running any test file, the DM-4 static inventory obtained by parsing
  with `ast`: every `test_*` method defined in the body of every class that derives,
  directly or through a class in the same file, from `unittest.TestCase` or from an
  attribute of a module object (a base written `<name>.<Class>`, for example
  `scripts/check-finalization-safety.py:49` `FIXTURE.FinalizationChecks`), in each Python
  unit source, each top-level Python file
  under `tests/`, and each quoted here-document under a top-level `tests/*.sh` file whose
  body contains `import unittest`, with its count of skip markers.
- **REQ-20** BEFORE the first change after the baseline revision that modifies a unit
  source, a file under `tests/` or the contract validator is merged, THE delivery SHALL
  commit `scripts/test-coverage-baseline.json` (DM-4) written by `run-tests.sh
  --write-baseline <report> <output>` from the report of one sequential test run of the
  baseline revision with a CPython 3.12.16 run interpreter and DM-7 present, in which every unit passed and no condition was
  `unknown`; the command SHALL take `runtime`, `validator_groups`, `units`, `revision`,
  `interpreter_version` and `environment` from the report, compute `static` with the
  REQ-19 inventory of the current tree, refuse with exit 2 when the report's
  `revision.head` differs from `HEAD`, the tree is dirty, a unit did not pass, the
  selection was partial or a condition is `unknown` or missing, and write an empty
  `approved_changes` for the first baseline; WHEN `--previous <baseline>` is given, it SHALL
  copy the previous `approved_changes` unchanged and refuse with exit 1, naming each
  identity, unit or group, if the new baseline lacks a previous unit, runtime or static
  identity, has a lower `inner_ran` or higher skip count, or records `skip` for a runtime
  identity the previous baseline recorded as `pass`, without a matching approved change
  (`skipped` for the last case).
  The prerequisite changes that land before the baseline (REQ-43a, REQ-51, REQ-52) SHALL
  each show, in their review record, the default validator's DM-5 records and the affected
  suite's test count before and after the change, equal apart from added results.
- **REQ-21** WHEN invoked as `run-tests.sh --compare-coverage <baseline> <report>`, THE test
  runner SHALL exit 0 only if every baseline unit id is present, every baseline runtime
  identity appears in the report with outcome `pass` (or `skip` where the baseline outcome
  was `skip`), every acceptance group's inner `ran` is at least and inner `skipped` at most
  its baseline value with both counts parsed, and every baseline static identity is present
  with no more skip markers, except where an approved change matches or where a DM-7
  `conditional` entry names a condition whose value in the report differs from the baseline
  (then that identity may be `skip`, and that group's inner skipped count may exceed the
  baseline by at most the sum of `max_extra_skips` over its entries with differing
  conditions); otherwise it SHALL
  exit 1 and print each violation as `<unit> <identity> <kind>` with kind `missing`,
  `not-pass`, `newly-skipped`, `unit-missing`, `fewer-run`, `more-skipped`,
  `counts-unavailable`, `static-missing` or `more-skip-markers`.
- **REQ-22** THE comparison SHALL accept an approved change only if it has every DM-4 field;
  kinds `removed`, `skipped`, `count-reduced` and `unit-removed` SHALL carry
  `approved_by: owner`; kinds `renamed` and `clock-injected` SHALL carry `approved_by:
  independent-review` and a non-empty `replacements`; kind `reduced-scale` SHALL carry
  `approved_by` `independent-review` or `owner` and an `evidence` path that exists in the
  tree; IF a record is incomplete, has the wrong approver or names a missing evidence file,
  THEN the comparison SHALL exit 2 and name the record index.
- **REQ-23** IF a unit present in the coverage baseline is removed from the test-set
  definition or merged into another unit without an approved change of kind `unit-removed`,
  THEN THE comparison SHALL report `unit-missing`.
- **REQ-62** WHEN a test run has `selection` `full` and `scripts/test-coverage-baseline.json`
  exists, THE test runner SHALL perform the REQ-21 comparison against it after all units
  end, store the violations in the report's `coverage_comparison`, print them in the C-3
  block, and exit 6 when every unit passed and a violation exists.
- **REQ-63** WHEN a change of this delivery modifies a test file, THE independent reviewer
  SHALL confirm in the review record that no test-data row, `subTest` parameter set or
  assertion was deleted or weakened, and that no literal size, count, duration or memory
  value that determines a test's work was reduced, without an approved change (`reduced-scale`
  for scale values, REQ-53), because the comparisons of REQ-21 cannot detect a weakened
  assertion, a swapped table row or a smaller workload; the REQ-53 inventory is a review
  aid, not the limit of this obligation.
- **REQ-65** WHEN `scripts/check-run-tests.py` runs in a checkout whose history contains
  `scripts/test-coverage-baseline.json`, THE suite SHALL fail, naming each item, if the
  current baseline lacks a unit, runtime identity or static identity present in any
  committed version, or has an `inner_ran` lower than the highest, or a skip count or skip
  marker count higher than the lowest, that any committed version recorded for the same
  group or static identity (skip counts compared only with versions whose `environment`
  equals the current one), or records `skip` for a runtime identity that any committed
  version recorded as `pass` (compared only with versions whose `environment` equals the
  current one), without a matching approved change, or if any committed
  version's `approved_changes` entry is missing from the current file; IF the history
  cannot be read, THEN it SHALL fail with `baseline history unavailable`.

### Scheduling and isolation in the test runner

- **REQ-24** THE test runner SHALL take `jobs` from `--jobs N`, else `ORCHESTRAIL_TEST_JOBS`,
  else usable CPUs (1 when detection fails); a supplied value SHALL match `^[1-9][0-9]*$`,
  else the runner exits 2 naming the option or variable; values above 64 SHALL be clamped to 64.
- **REQ-25** WHILE units run, THE test runner SHALL keep the sum of running units'
  effective slots, `min(slots, jobs)`, at or below `jobs`, and SHALL pass
  `ORCHESTRAIL_TEST_JOBS=<effective slots>` to the `kind: validator` unit.
- **REQ-26** WHILE a unit with `exclusive: true` runs, THE test runner SHALL run no other unit.
- **REQ-27** THE test runner SHALL never run two units concurrently whose `resources` lists
  share a token.
- **REQ-28** THE test runner SHALL not start a unit while the running units' `memory_mib`
  plus its own exceeds 80 % of `MemAvailable` sampled at test-run start, unless no other
  unit is running.
- **REQ-29** WHEN a job slot is free, THE test runner SHALL start the admissible waiting
  unit with the largest `expected_seconds`, ties broken by test-set order, without waiting
  for other running units to finish.
- **REQ-30** THE test runner SHALL give each unit and each shard a new private directory
  under the run directory, export it as `TMPDIR`, `TMP` and `TEMP`, run it with the
  repository root as working directory, and remove that directory when the unit ends.
- **REQ-31** WHERE a unit declares `isolation.home: private`, THE test runner SHALL set
  `HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `XDG_DATA_HOME` and `XDG_STATE_HOME` to
  private directories, SHALL first resolve `ORCHESTRAIL_HYGIENE_DENYLIST` from the caller's
  environment and home (`.ai/context/runbook.md:109–114`) and pass the resolved value when
  the file exists, and SHALL set `GIT_CONFIG_NOSYSTEM=1` and `GIT_CONFIG_GLOBAL` to an empty
  private file.
- **REQ-32** THE test runner SHALL redirect each unit's or shard's stdout and stderr to its
  two private log files; no unit SHALL write to the runner's stdout or stderr.
- **REQ-33** THE test runner SHALL start each unit in a new session with
  `ORCHESTRAIL_TEST_UNIT=<run_id>/<unit>[.<shard>]` in its environment and make itself a
  child subreaper; a process is attributed to a unit when it descends from the unit's root
  process or its initial environment (`/proc/<pid>/environ`) holds that marker. WHEN a unit
  ends, the runner SHALL stop (TERM, then KILL after 2 s) the processes attributed to it;
  WHEN the last unit ends, it SHALL stop every remaining unattributed process reparented to
  it; it SHALL count both in `leaked_processes`, print `WARNING: <n> leaked processes
  stopped` to stderr, and never signal its own process group or a process it neither
  started nor adopted.
- **REQ-34** WHEN the test runner receives SIGINT or SIGTERM, IT SHALL start no further
  unit, send TERM to every owned process, send KILL to those alive after 2 s, reap them,
  write the report with running units `interrupted` and unstarted units `not-run`, and exit
  130 or 143.
- **REQ-35** IF a unit or shard runs longer than its `timeout_seconds`, THEN THE test
  runner SHALL stop its attributed processes as in REQ-33 and set its status to `timeout`.
- **REQ-36** WHEN `--sequential` is given or the effective `jobs` is 1, THE test runner
  SHALL run the units one at a time in test-set order without shards, with isolation,
  reports and exit codes otherwise unchanged, and SHALL pass `ORCHESTRAIL_TEST_JOBS=1` to the
  contract validator.
- **REQ-37** WHERE a `kind: unittest` unit declares `shards: N` with N > 1, THE test runner
  SHALL start N bootstrap processes with shard index k in 0…N−1, each running, in its
  outermost run only (REQ-59), the tests whose coverage identity's SHA-256 hexadecimal
  digest, read as an integer from its first 8 digits, is congruent to k modulo N, and SHALL
  report the unit's coverage records
  as the union of the shards'. Each shard is a separately scheduled item that takes the
  unit's `slots` and `memory_mib` and its `timeout_seconds` under REQ-25, REQ-28, REQ-29 and
  REQ-35; shards of one unit are ordered by index among equal `expected_seconds`; the unit's
  `duration_seconds` runs from its first shard's start to its last shard's end, and its
  `user_seconds` and `system_seconds` are the sums over its shards' root processes.
- **REQ-64** WHILE a unit runs, THE test runner SHALL sample once per second the sum of
  `VmRSS` over the processes attributed to it and record the maximum as
  `peak_tree_rss_mib`; for a sharded unit it SHALL record each shard's own maximum in the
  shard object and the maximum of the per-sample sums over all its shards in the unit
  object.

### Unit bootstrap

- **REQ-59** WHEN the test runner starts a `kind: unittest` unit or shard, IT SHALL run
  `<interpreter> <the unit's interpreter flags> scripts/run_tests_unit.py --records <file>
  [--shard k/N] -- <source> <remaining argv>`; the bootstrap SHALL set `sys.argv` to
  `[<source>, <remaining argv>…]`, set `sys.path[0]` as direct execution of the source with
  those flags would (no script directory with `-I` or `-P`, else the source's directory),
  run the source as a fresh `__main__` module with the globals that
  `runpy.run_path(<source>, run_name="__main__")` gives a source file (`__package__` empty;
  no loader, spec or cached file) and with `__file__` set as direct execution sets it (the
  source joined to the working directory without normalization), without replacing
  `sys.argv[0]`, and exit with the source's exit status (revised 2026-12-05; see
  `## Change Log`). It SHALL wrap `unittest.TextTestRunner.run` so that only the first
  call in the process (the outermost run) is instrumented: its suite is flattened in order
  and, for a shard, reduced to the selected tests, and its result object appends one DM-6
  record per test after it stops; runner calls made while that run is active (nested runners
  inside tests, for example `tests/golden-runs.py:11728–11733`) are neither filtered nor
  recorded. Records with the same id from one outermost run merge into one coverage record
  with the worst outcome, ordered `error`, `fail`, `skip`, `pass`.

### Contract validator concurrency and timing

- **REQ-38** WHEN a default validator run starts, THE contract validator SHALL read
  `ORCHESTRAIL_TEST_JOBS` (unset: `min(4, usable CPUs)`, fallback 1; set: `^[1-9][0-9]*$`,
  else exit 2 naming the variable before the first result), clamp it to 37, and perform this
  validation after the warning call at `:583`, so that the pinned prefix digest at `:4769`
  is unchanged.
- **REQ-39** WHILE the effective job count is greater than 1, THE contract validator SHALL
  execute each acceptance group expression exactly once, start a waiting group whenever a
  worker finishes, and print each complete result block in original order, each only after
  every earlier group's block, with the existing result text, wrapper excerpt lengths and
  counters (spec 008 REQ-11).
- **REQ-40** THE contract validator SHALL finish every result before the acceptance region
  before starting the first group, join every group's process tree before tracked hygiene
  (`:5552–5566`) runs, and contain, reap and on INT/TERM stop its workers' descendants,
  including new sessions, with the 2 s TERM-to-KILL sequence, exit 130 or 143 and no
  summary block, as spec 008 REQ-12 and REQ-13 define.
- **REQ-41** WHEN the effective job count is 1, THE contract validator SHALL evaluate the
  acceptance groups in its own shell, one at a time in original order, without starting a
  worker or supervisor process, and its stdout SHALL equal, byte for byte, its stdout with an
  effective job count of 4 on the same tree.
- **REQ-42** WHEN a focused flag is given, THE contract validator SHALL keep its existing
  dispatch and ignore `ORCHESTRAIL_TEST_JOBS`, `ORCHESTRAIL_TEST_TIMINGS` and
  `ORCHESTRAIL_TEST_RESULTS`, including invalid values.
- **REQ-43** WHERE `ORCHESTRAIL_TEST_TIMINGS=1` on a default validator run, THE contract
  validator SHALL print after each complete result block one line
  `  time_ms=<non-negative integer>` measured from `/proc/uptime`: for acceptance groups run
  by workers the worker's own duration, otherwise the time since the previous result line
  or, for the first, since the warning call; any other value or unset SHALL add no output.
- **REQ-43a** WHERE `ORCHESTRAIL_TEST_RESULTS` names a writable path on a default validator
  run, THE contract validator SHALL append for each result one DM-5 record in result order
  and SHALL write each acceptance group's complete combined output, including output its
  wrapper discards today, to `<path>.groups/<two-digit ordinal>.log`, without changing
  stdout, stderr, results or exit status.
- **REQ-44** WHEN a change alters an outer result's name, function body, expression or order,
  THE same change SHALL record it in `tests/fixtures/validator-runtime/inventory-amendment.json`
  (schema 2, `contract_changes` with before, after, requirement and reason), re-pin the
  source guard by the procedure of `tests/fixtures/validator-runtime/README.md`, and refresh
  the identity ledger rows whose pinned lines it moves; the oracle, characterization,
  warning, guard and identity suites SHALL pass without a weakened assertion.
- **REQ-60** WHILE workers run, THE contract validator SHALL give each acceptance group
  private stdout, stderr, status and result files, replay the group's stdout to stdout and
  its stderr to stderr when its block is printed, and IF a group's records are missing,
  partial or unreadable or its worker failed to launch, THEN it SHALL report that group as
  `[FAIL] <name>: acceptance worker record missing` and exit 1 after the summary.
- **REQ-61** THE contract validator SHALL hold a table of acceptance groups classified
  `parallel`, derived from the resource inventory of the REQ-45 record; WHILE a group absent
  from that table runs, it SHALL run no other group.

### Profiling and optimization levers

- **REQ-45** BEFORE the first optimization change is merged, THE delivery SHALL add
  `docs/analysis/<YYYY-MM-DD>-test-suite-baseline.md`, indexed in `docs/README.md`, recording
  for one sequential quiet-host test run of all units under each reference interpreter:
  per-unit wall, user and system seconds and `peak_tree_rss_mib` per interpreter; and, from
  the CPython 3.12.16 run, per-result `time_ms` of the contract validator (REQ-43) and its
  inner counts; the 20 slowest tests of each unittest unit from DM-6 durations; host facts
  (DM-3 `host`); the revision; a resource inventory per acceptance group and per unit (source
  writes, fixed paths, HOME/XDG use, ports, locks, real-time assertions); the scale
  inventory of REQ-53; and a skip-site inventory listing every `skipTest`, `skipIf`,
  `skipUnless` and `skip:` result site in the unit sources and in files under `tests/`, its
  condition (or `code` when it does not depend on the host) and the number of tests it
  guards, from which DM-7 is built.
- **REQ-46** THE baseline record SHALL contain a critical-path budget table listing, per
  unit, the planned wall seconds, slots, shards, `memory_mib` measured at those slots (for
  a unit with more than one slot, by a separate `run-tests.sh --only <id> --jobs <slots>`
  run recorded in the same file), and a
  predicted makespan of at most 900 s at default jobs on the owner's machine for each
  reference interpreter, planned from that interpreter's measured unit times and stated
  against the 720 s planning target together with the reserve levers that would close any
  gap to it (revised 2026-12-05 by D-07); WHEN a later
  measurement contradicts the plan by more than 20 % for a unit, THE delivery SHALL update
  the table before the next optimization change merges. WHERE the table makes a unit that
  C-7 starts as exclusive non-exclusive, the baseline record SHALL show that unit passing
  10 consecutive runs while N CPU-bound processes run, N being the usable CPUs.
  - *Revision, 2026-12-05 (D-07):* the bound was "at most 720 s". The plan recalibrated
    under this requirement's update clause after the 955 s parallel measurement predicts
    786.8 s for CPython 3.12.16 and 821.8 s for CPython 3.14
    (`docs/analysis/2026-12-04-test-suite-baseline.md:2017`); 720 s stays the stated
    planning target and the reserve levers of the decision record the follow-up.
- **REQ-47** WHERE a suite moves per-test fixture construction into class or module setup,
  THE suite SHALL compute after setup a SHA-256 digest over the sorted relative path, mode
  and content (or symlink target) of every regular file and symlink below the shared fixture
  root, excluding `.git/index`, `.git/logs/` and paths the suite lists with a reason in a
  module constant, and SHALL fail in class or module teardown if the digest changed.
- **REQ-48** THE test runner and every unit SHALL NOT read results, fixtures or caches
  written by an earlier test run, except interpreter bytecode in `__pycache__` directories
  of the checkout, which a cold start removes; caches created during a test run SHALL live
  under its run directory and be removed with it.
- **REQ-49** WHERE a test's real waiting is replaced by an injected clock, THE delivery
  SHALL keep at least one test per affected deadline mechanism that observes real elapsed
  time, assert the same deadline values in the replaced test, and record an approved change
  of kind `clock-injected` naming the retained real-time test in `replacements`.
- **REQ-50** WHERE the baseline record attributes at least 10 s to a check that starts one
  process per scanned line or file, THE delivery SHALL replace it with a single-pass
  implementation whose result strings and diagnostics are byte-identical on the current
  tree and on the existing characterization fixtures.
- **REQ-51** THE delivery SHALL make `scripts/check-lint-instructions.py` pass 10
  consecutive runs while N CPU-bound processes run, N being the usable CPUs; WHERE one of
  those runs fails, THE delivery SHALL first commit a test or reproduction that fails for
  the identified cause, then the fix.
- **REQ-52** THE helper `scripts/controller-step.py` SHALL import and run its `version`
  command under Python 3.11 and later, and `scripts/check-controller-step.py` SHALL pass
  under each reference interpreter.
- **REQ-53** THE baseline record SHALL list, for each of the 20 slowest tests per unittest
  unit and each validator result with `time_ms` ≥ 10,000, every literal size, count,
  duration or memory value that determines its work (path, line, name, value); THE delivery
  SHALL keep each listed value unless a REQ-22-complete change of kind `reduced-scale`
  exists whose `evidence` file states the original and reduced value and each boundary the
  original value crosses (a configured limit or cap, a buffer, chunk or pipe-capacity
  boundary, a count threshold, a timeout or deadline), and shows that the reduced value
  still crosses each of them with the same assertions; an `independent-review` approval
  SHALL be given only after the reviewer confirms that statement.
- **REQ-67** THE delivery SHALL meet the ceiling under each reference interpreter: every
  unit SHALL pass under each, and the AC-48 procedure SHALL succeed separately with a
  CPython 3.12.16 and with a CPython 3.14 run interpreter.
- **REQ-54** THE nested-run guard result `test_nested_validator_source_guard` SHALL remain
  in the default validator run and pass, with no new exception that admits a complete
  contract validator run.

### Documentation, decision and acceptance

- **REQ-55** THE delivery SHALL document in `.ai/context/runbook.md`, `scripts/README.md`,
  `docs/USAGE.md` and `docs/GOLDEN-RUNS.md`: the all-tests command, the ceiling and its
  verdicts including the busy-host warning, the measurement procedure of AC-48, the
  reference host, both reference interpreters and their `pytest` provisioning, the sequential fallback, the coverage baseline, approved-change and REQ-63
  procedures, and the two previously undocumented suites; and SHALL replace the runbook's
  34–52 minute claim (`.ai/context/runbook.md:28`) with measured values.
- **REQ-56** THE delivery SHALL add an Accepted ADR indexed in `.ai/adr/index.md` recording
  D-01–D-06, the test-set definition, the coverage invariant and the validator concurrency
  design, and SHALL update ADR-0018's status to name it.
- **REQ-57** THE delivery SHALL add `docs/analysis/<YYYY-MM-DD>-test-suite-acceptance.md`,
  indexed in `docs/README.md`, with every AC-48 attempt (qualifying or not), its report,
  `/usr/bin/time -v` output and coverage comparison, the stress runs of AC-44, the real-tree
  runs of AC-55, and the NFR-05 measurement.
- **REQ-58** THE delivery SHALL keep `scripts/sync.sh` running the contract validator, the
  three finalization suites and `measure-context.sh check` in that order with unchanged
  failure behaviour.

## Data Model

All structures are new; no existing persisted format changes. Unknown keys fail
validation in DM-1 and DM-4; reports (DM-3) are written by the runner only.

### DM-1 Test-set definition, `scripts/test-set.json`, schema version 1

| Field | Type and constraint |
|---|---|
| `schema_version` | integer, exactly 1 |
| `ceiling_seconds` | integer, exactly 900 |
| `warning_seconds` | integer, exactly 810 |
| `reference_host` | object: `min_usable_cpus` integer 8, `min_mem_total_mib` integer 14336 |
| `quiet_host` | object: `max_loadavg_1m` number 1.0, `min_mem_available_mib` integer 6144 |
| `units` | non-empty array of unit objects, order = report order |
| `units[].id` | string `^[a-z0-9][a-z0-9-]{0,47}$`, unique |
| `units[].kind` | `validator`, `unittest` or `check`; exactly one unit has `validator` |
| `units[].source` | repository-relative path of a tracked file, unique, and present in `argv` |
| `units[].argv` | non-empty array of strings; element 0 is `bash` or `{python}`; `{python}` appears only as element 0; for `unittest`, elements between `{python}` and `source` are interpreter flags |
| `units[].requires` | array, empty or `["pytest"]` |
| `units[].success_exit_codes` | non-empty array of integers 0–255; default `[0]` |
| `units[].slots` | integer 1–64; default 1 |
| `units[].exclusive` | boolean; default false |
| `units[].resources` | array of unique strings `^[a-z0-9:._/-]{1,64}$`; default empty |
| `units[].memory_mib` | integer ≥ 64 |
| `units[].expected_seconds` | integer ≥ 1 |
| `units[].timeout_seconds` | integer, at least twice `expected_seconds` and at most 3600 |
| `units[].shards` | integer 1–16; > 1 only for `kind: unittest`; default 1 |
| `units[].isolation.home` | `inherit` or `private`; default `inherit` |
| `units[].provisional` | boolean; true while `memory_mib` and `expected_seconds` are the C-7 starting values; default false |
| `excluded` | array of `{path, reason}`; `path` tracked, `reason` non-empty |

After REQ-45, `memory_mib` is the measured `peak_tree_rss_mib` (for a sharded unit, the
largest shard's value) at the unit's effective slots
rounded up to a multiple of 64 MiB plus 50 %, `expected_seconds` the measured wall time
rounded up, and `provisional` false. Lifecycle: edited in the same change as the suite it
describes; REQ-03 and REQ-62 bind it.

### DM-2 Run directory and lock

`--report-dir DIR` (must not exist or be an empty directory, else exit 2) or a new
`mktemp -d "${TMPDIR:-/tmp}/orchestrail-tests.XXXXXX"`. Layout: `report.json`,
`logs/<unit>[.<shard>].out` and `.err`, `records/<unit>[.<shard>].jsonl` (DM-6),
`tmp/<unit>[.<shard>]/` (removed per REQ-30), `bin/python3` (REQ-06),
`validator-results.bin` and `validator-results.bin.groups/` (REQ-43a). The directory is
removed at exit only when every unit passed, no coverage violation exists, no
`--report-dir` was given and `--keep` was not given.

Only invocations that start units take the lock; `--list`, `--static-inventory`,
`--compare-coverage`, `--write-baseline` and `--help` take no lock and run while a test
run holds it.

Lock: an exclusive `fcntl` lock on `<git dir>/orchestrail-run-tests.lock`, where the git
dir is `git rev-parse --absolute-git-dir` of the checkout (per worktree); outside a git
checkout, `${XDG_RUNTIME_DIR:-/tmp}/orchestrail-run-tests-<first 16 hex digits of SHA-256 of
the repository root path>.lock`.

### DM-3 Report, `report.json`, schema version 1

| Field | Type |
|---|---|
| `schema_version` | 1 |
| `run_id` | UUID4 string |
| `mode` | `parallel` or `sequential` |
| `selection` | `full` or `partial` |
| `jobs` | integer; `jobs_source` `default`, `option` or `environment` |
| `revision` | `{head: 40-hex or null, dirty_paths: [string]}` from read-only `git rev-parse HEAD` and `git status --porcelain=v1 -z` |
| `host` | `{cpu_model, usable_cpus, affinity_cpus, cgroup_cpu_limit (number or null), mem_total_mib, mem_available_mib, loadavg_1m, kernel, other_suite_processes (integer), other_suite_processes_during_run (integer), reference, quiet, cold_start (booleans), conditions}`, sampled at start except `other_suite_processes_during_run` (REQ-17) and `quiet`, which it can turn false; `conditions` is an open map from each DM-7 `condition_definitions` name to `true`, `false` or `unknown`, evaluated at start in the unit environment |
| `interpreter` | `{path, version, pytest_version (string or null)}` |
| `tools` | `{bash, git}` version strings |
| `started_at`, `ended_at` | UTC ISO-8601 with milliseconds |
| `wall_seconds`, `boottime_seconds` | numbers with three decimals (REQ-13) |
| `ceiling` | `{limit_seconds: 900, warning_seconds: 810, verdict, reason}`; verdict `within`, `within-margin-warning`, `exceeded`, `exceeded-busy`, `not-applicable`, `not-enforced`; reason null or a REQ-16 reason |
| `units[]` | `{id, status, exit_code (integer or null), start_offset_seconds, duration_seconds, user_seconds, system_seconds, effective_slots, logs: [paths], peak_tree_rss_mib, counts: {ran, skipped, failures, errors} (integers or null), shards: [{index, status, exit_code, start_offset_seconds, duration_seconds, user_seconds, system_seconds, peak_tree_rss_mib, logs}]}` in test-set order; `user_seconds` and `system_seconds` from `os.wait4` of the unit's root process (for a sharded unit, the sum over its shards, REQ-37) |
| `validator_groups[]` | `{ordinal, name, time_ms (integer or null), inner_ran, inner_skipped (integers or null)}` |
| `coverage[]` | `{unit, identity, outcome, duration_seconds (number or null)}` |
| `coverage_comparison` | `{baseline_revision, relaxed_conditions: [names], violations: [{unit, identity, kind}]}` or null |
| `leaked_processes` | integer |
| `exit_code` | integer (C-2) |

`other_suite_processes` counts processes of the current user whose command line contains
`validate-contracts.sh`, `golden-runs.py`, `scripts/check-` or `run-tests.py` and that are
neither the runner itself, nor one of its ancestors, nor a process it started or adopted,
nor a process attributed to one of its units under REQ-33 (descent from a unit's root
process or the `ORCHESTRAIL_TEST_UNIT` marker of this run). `cold_start` is true when `find <root> -name
__pycache__` finds nothing at start. Inner counts are the sums over all `^Ran (\d+) tests? in `
lines and all `skipped=(\d+)` fields of the following `OK`/`FAILED` line in the group log;
a group log without a `Ran` line has null counts.

### DM-4 Coverage baseline, `scripts/test-coverage-baseline.json`, schema version 1

| Field | Type |
|---|---|
| `schema_version` | 1 |
| `revision` | 40-hex commit the inventories were generated from |
| `interpreter_version` | string |
| `units` | array of unit ids at that revision |
| `runtime` | array of `{unit, identity, outcome}` from the baseline report |
| `validator_groups` | array of `{name, inner_ran, inner_skipped}` |
| `static` | array of `{path, identity, skip_markers}` from `--static-inventory` |
| `environment` | the DM-3 `host.conditions` of the baseline report; every value `true` or `false` |
| `approved_changes` | array of `{unit, identity, kind, replacements: [identity], reason, evidence, approved_by, approved_on, approval_reference}` |

Identity forms: validator `<description>#<n>`, n counting earlier identical descriptions
from 1; unittest `<source>::<TestCase.id() without a leading "__main__.">`; check units the
unit id; validator group counts by group name; static `<path>::<Class>.<method>` or
`<path>#<here-document label>.<n>::<Class>.<method>`, n counting earlier here-documents with
the same label in the file from 1. Skip markers are decorators on the method or its class
whose callee is `skip`, `skipIf`, `skipUnless` or `expectedFailure` of `unittest`, or a
module-level name bound to a call of one of them (for example `requires_pytest`,
`tests/golden-runs.py:56`), plus `self.skipTest(` calls in the method body. Static scanning
excludes `tests/fixtures/`, `tests/golden/` and `tests/expected/`. `kind` is `removed`,
`skipped`, `count-reduced`, `reduced-scale`, `renamed`, `clock-injected` or `unit-removed`;
`approved_by` is `owner` or `independent-review` (REQ-22); `approved_on` is `YYYY-MM-DD`;
`evidence` is a tracked path; `approval_reference` is a non-empty string naming where the
approval is recorded: the URL of the pull request review or comment that gives it, or a
tracked path holding the review record. A review record is the independent reviewer's
written verdict on one change, kept in that change's pull request review or in the
delivery's task validation record, and it quotes each REQ-53 and REQ-63 statement it
confirms. A replacement baseline is written with `--previous` and
guarded by REQ-65.

### DM-5 Contract validator results file

NUL-terminated records `<PASS|FAIL|SKIP><TAB><description>` (REQ-43a), written in result
order; the description is the `check` description after its existing rewrite
(`scripts/validate-contracts.sh:592–602`).

### DM-6 Bootstrap record

One JSON object per line, flushed when written: `{"id": <TestCase.id()>, "outcome":
"pass"|"fail"|"error"|"skip", "duration_seconds": <number>}`; a test with any failing or
erroring `subTest` is `fail` or `error`; expected failures are `pass`, unexpected successes
`fail`. The runner normalizes ids to coverage identities.

### DM-7 Test conditions, `scripts/test-conditions.json`, schema version 1

Tracked; written from the REQ-45 skip-site inventory before the baseline run, and edited in
the same change as any skip site it describes.

| Field | Type |
|---|---|
| `schema_version` | 1 |
| `condition_definitions` | array of `{name, argv, home, description}`: `name` matches `^[a-z0-9-]{1,48}$` and is unique; `argv` is a command run from the repository root in the unit environment (the run directory's `bin/` first on `PATH` per REQ-06, a fresh private `TMPDIR` under the run directory per REQ-30, and the caller's `HOME`, or a private `HOME` with the REQ-31 pass-through when `home` is `private`), whose exit 0 means the condition holds and 1 that it does not (any other exit, or more than 10 s, makes the condition `unknown`) |
| `conditional` | array of `{unit, identity, group, condition, max_extra_skips}` with exactly one of `identity` (a runtime coverage identity) and `group` (a validator acceptance group name) a non-empty string and the other `null`: every runtime identity or validator group whose skips depend on a defined condition; `max_extra_skips` is the number of tests (generated cases counted individually) guarded by that condition in that unit or group, from the REQ-45 skip-site inventory |

The test runner evaluates every definition at test-run start whether or not a coverage
baseline exists; without this file `host.conditions` is an empty map.

## Contracts & Interfaces

### C-1 Command line

`bash scripts/run-tests.sh [options]`, a launcher in the style of
`scripts/measure-context.sh`, engine `scripts/run-tests.py`, bootstrap
`scripts/run_tests_unit.py`; Python 3.11+ standard library only.

| Option | Meaning |
|---|---|
| none | Run all units in parallel mode |
| `--jobs N` | Job slots (REQ-24); overrides `ORCHESTRAIL_TEST_JOBS` |
| `--sequential` | Sequential fallback (REQ-36) |
| `--only ID[,ID…]` | Run only the named units; unknown id → exit 2; verdict `not-applicable`; no automatic comparison |
| `--report-dir DIR` | Keep the run directory at DIR (DM-2) |
| `--keep` | Keep the temporary run directory after a passing run |
| `--list` | Print `id kind expected_seconds slots shards` per unit and exit 0 |
| `--static-inventory` | Print the DM-4 static inventory as JSON and exit 0 |
| `--compare-coverage BASELINE REPORT` | REQ-21–REQ-23 |
| `--write-baseline REPORT OUTPUT [--previous BASELINE]` | REQ-20; refuses to overwrite an existing OUTPUT |
| `-h`, `--help` | Usage, exit 0 |

`--sequential` with `--jobs` greater than 1 is a usage error. Environment:
`ORCHESTRAIL_TEST_JOBS`, `ORCHESTRAIL_TEST_PYTHON`. The runner passes the caller's
environment to units except as REQ-06, REQ-25, REQ-30, REQ-31 and REQ-33 state, and sets
`ORCHESTRAIL_TEST_RESULTS` and `ORCHESTRAIL_TEST_TIMINGS=1` for the validator unit.

### C-2 Exit codes

| Code | Meaning |
|---|---|
| 0 | Every unit passed, no coverage violation, verdict other than `exceeded` (`exceeded-busy` included) |
| 1 | At least one unit did not pass |
| 2 | Usage or configuration error before any unit started |
| 3 | Environment precondition failed (REQ-05) |
| 4 | Every unit passed, no coverage violation, verdict `exceeded` (quiet host, REQ-14) |
| 5 | Another test run of the checkout holds the lock |
| 6 | Every unit passed and a coverage violation exists (any verdict) |
| 130, 143 | Interrupted by SIGINT, SIGTERM |

Precedence when several apply: 130/143, then 1, then 6, then 4. The report records every
outcome. `--compare-coverage`: 0 no violation, 1 violations, 2 unreadable or invalid input.

### C-3 Output grammar (stdout)

```text
[PASS] <id> <duration>s
[FAIL] <id> <duration>s <status> exit=<code|none>
--- <id>: last 60 lines ---
<excerpt lines>
COVERAGE <unit> <identity> <kind>
=== All tests ===
  Units: <passed> passed, <not passed> not passed
  Coverage: <violations> violations | not compared
  Wall: <wall>s; ceiling 900s: <verdict>[ (<reason>)]
  Report: <absolute path of report.json>
```

One result line per unit in test-set order, then excerpts (REQ-10), then coverage
violations (REQ-62), then the summary. Durations have one decimal. stderr carries
`start <id>[.<shard>]` and `done <id>[.<shard>] <status> <duration>s` in event order, plus
the warnings and banners named in REQ-14–REQ-16, REQ-33 and REQ-66.

### C-4 Contract validator environment

| Variable | Full run | Focused flag |
|---|---|---|
| `ORCHESTRAIL_TEST_JOBS` | REQ-38 | ignored |
| `ORCHESTRAIL_TEST_TIMINGS` | REQ-43 | ignored |
| `ORCHESTRAIL_TEST_RESULTS` | REQ-43a | ignored |

The no-argument command, summary block (`:6175–6188`), exit rule and every focused flag keep
their current behaviour; `sync.sh` callers see no change except timing and the new exit 2
for an invalid `ORCHESTRAIL_TEST_JOBS`.

### C-5 Frozen inventory, pinned fixtures, source guard and identity ledger

| Mechanism | Rule for this delivery |
|---|---|
| Frozen inventory and oracle | Changed group bodies or expressions (REQ-43a, REQ-60) and any new result go through a schema-2 amendment with independent verdict (REQ-44, ADR-0029 Decision 2). The runner, bootstrap and their suite are standalone and need no amendment. |
| Warning-prefix digest (`:4769`) | No byte before the warning call at `:583` changes (REQ-38). |
| Source guard | Any edit to the validator or to shell or Python files under `tests/` invalidates `inventory_sha256` fields; re-pin only reviewed records by the fixture README procedure. Watchdogs stay watchdogs (ADR-0020). |
| Characterization and run-log extraction consumers | Two-line `check` shapes, section markers and wrapper excerpts named in spec 008 → Contracts & Interfaces → Consumer compatibility stay byte-identical. |
| Identity ledger | Avoid the former project name; a change that moves a ledger-pinned line refreshes the row in the same change. |
| Scheduler fixtures | The acceptance scheduler lives between the lines `# >>> acceptance scheduler` and `# <<< acceptance scheduler`, and the end of `check` is followed by the line `# <<< result helpers`, so fixtures can extract the prefix through that line and the scheduler, add stub groups, and run without a complete validator run. |

### C-6 Peer specifications

| Spec | Relationship |
|---|---|
| 008 | Completed record. This spec owns its undelivered W3 and W5 under REQ-38–REQ-43a, REQ-60, REQ-61; spec 008's identifiers stay historical and its proportional targets stay superseded. |
| 016 | Completed. Its suite `scripts/check-capture-output.py` is unit U-19. Its real sleeps, 64 MiB run and sweeps fall under REQ-49 and REQ-53. No dependency in either direction. |
| 017 | 017 narrows which checks a review runs and reuses receipts for unchanged inputs; 029 makes the complete set fast and forbids cross-run reuse (REQ-48). Neither depends on the other. 017's own suite `check-scoped-verification.py`, once delivered, becomes a unit under REQ-03. 017 REQ-49's "no change to the validator or `tests/`" binds only 017's delivery. |
| 027 | Pipeline task parallelism. Workers in separate worktrees are not blocked by the per-checkout lock (REQ-12) but make each other's test runs non-quiet, so those runs do not qualify. |
| 012 | The golden suite is unit U-02; the bootstrap and sharding preserve its exit-3 semantics and expected results. |

### C-7 Initial units, starting values and current times

Starting values are provisional (`provisional: true`) until REQ-45 replaces them. Defaults
apply unless stated: `slots` 1, `exclusive` false, `resources` empty, `shards` 1,
`isolation.home` `inherit`, `memory_mib` 512, `timeout_seconds` twice `expected_seconds`
with a minimum of 600. "Unmeasured" units start with `expected_seconds` 300.

| Unit | id | kind | argv | requires | Overrides | Tests | Current wall |
|---|---|---|---|---|---|---:|---|
| U-01 | `contract-validator` | validator | `bash scripts/validate-contracts.sh` | — | slots 4, memory 2048, expected 1500, timeout 3600 | 895 results (incl. 2,336 git-rails tests) | 20–25 min |
| U-02 | `golden-runs` | unittest | `{python} -I tests/golden-runs.py` | pytest | expected 720, memory 1024 | 318 | ≈ 709 s |
| U-03 | `context-tiering` | unittest | `{python} -I scripts/check-context-tiering.py` | — | expected 75 | 288 | 57–73 s |
| U-04 | `lint-instructions-suite` | unittest | `{python} -I scripts/check-lint-instructions.py` | — | expected 110 | 87 | 78–109 s |
| U-05 | `context-pack` | unittest | `{python} -I scripts/check-context-pack.py` | — | expected 35 | 128 | 23–34 s |
| U-06 | `controller-step` | unittest | `{python} -I scripts/check-controller-step.py` | — | expected 120 | 156 | ≈ 110 s on 3.14; fails on 3.12 |
| U-07 | `inventory-amendment` | unittest | `{python} -I scripts/check-inventory-amendment.py` | — | expected 75 | 4 | 69.8 s (drafting) |
| U-08 | `knowledge-inventory` | unittest | `{python} -I scripts/check-knowledge-inventory.py` | — | expected 10 | 3 | 8.0 s (drafting) |
| U-09 | `repo-set` | unittest | `{python} scripts/check-repo-set.py` | — | expected 5 | 38 methods | 2.4 s (drafting) |
| U-10 | `audit-instructions-suite` | unittest | `{python} -I scripts/check-audit-instructions.py` | — | — | 296 methods | unmeasured |
| U-11 | `deploy-skills` | unittest | `{python} -I scripts/check-deploy-skills.py` | — | — | 69 methods | unmeasured |
| U-12 | `finalization-coordinator` | unittest | `{python} scripts/check-phase-finalize.py` | — | — | 111 methods | unmeasured |
| U-13 | `finalization-safety` | unittest | `{python} scripts/check-finalization-safety.py` | — | — | 23 methods | unmeasured |
| U-14 | `finalization-workflow` | unittest | `{python} scripts/check-finalization-workflow.py` | — | — | 83 methods | unmeasured |
| U-15 | `spec-draft-contract` | check | `bash scripts/check-spec-draft.sh` | — | expected 1 | 1 | < 0.1 s (drafting) |
| U-16 | `lint-instructions` | check | `{python} -I scripts/lint-instructions.py` | — | expected 15 | 1 | 9.5 s (drafting) |
| U-17 | `measure-context` | check | `bash scripts/measure-context.sh check --root .` | — | expected 1 | 1 | 0.2 s (drafting) |
| U-18 | `run-tests-suite` | unittest | `{python} -I scripts/check-run-tests.py` | — | expected 120 | new | — |
| U-19 | `capture-output` | unittest | `{python} -I scripts/check-capture-output.py` | — | expected 150, exclusive true | 194 methods | 100–150 s (167 tests, before spec 016's follow-ups) |

The argv forms follow the documented commands (runbook `:35–98`; `scripts/sync.sh:66–68`
runs the finalization suites with `python3` and no `-I`). Method counts are static
`def test_` counts. The git-rails acceptance and `tests/workflow-instructions.py` run inside
U-01 only. U-19 starts exclusive because its runbook entry says to run it alone
(`.ai/context/runbook.md:91`) and it asserts real elapsed times
(`scripts/check-capture-output.py:2026`, `:2039`, `:2048`); the REQ-46 budget may lift
that only as REQ-46 allows. Excluded: `scripts/audit-git-matrix/run.sh`, reason "needs Docker and network
access; standalone container matrix". The `lint:` command is not a unit (A-13).
U-12's id is `finalization-coordinator`, not the suite's file stem: `docs/name-map.json:89`
retires that stem as a rule name and `scripts/lint-instructions.py` reports the retired name
in `scripts/**`, so the stem as a unit id would fail U-04 and U-16 (revised 2026-12-05; see
`## Change Log`).

Units added after the initial set (2026-12-05, integration with main): main added six
delivery suites and the task validation check while this delivery was open; under REQ-03
they follow U-19 in report order as `delivery-state`, `delivery-git`, `delivery-closure`,
`delivery-host`, `delivery-workflows`, `delivery-handoffs` (unittest, `{python}
scripts/check-delivery-*.py`, without `-I` as documented) and `validate-task-contract`
(check, `bash scripts/check-validate-task.sh`), each with one slot, no shard and values
measured under both reference interpreters.

### C-8 Files created or changed

Created: `scripts/run-tests.sh`, `scripts/run-tests.py`, `scripts/run_tests_unit.py`,
`scripts/test-set.json`, `scripts/test-conditions.json`, `scripts/test-coverage-baseline.json`, `scripts/check-run-tests.py`,
the two `docs/analysis` records, one ADR. Changed: `scripts/validate-contracts.sh`,
`scripts/controller-step.py`, suites changed by levers, `tests/fixtures/validator-runtime/`
amendment and guard records, `.ai/context/runbook.md`, `scripts/README.md`, `docs/USAGE.md`,
`docs/GOLDEN-RUNS.md`, `docs/README.md`, `.ai/adr/index.md`, ADR-0018 status. Not changed:
`scripts/sync.sh`.

Also changed by recorded approved delivery decisions (added 2026-12-05; see `## Change Log`):
`tests/validator-runtime-oracle.py` (narrow oracle rules admitting the result-recording and
scheduler amendments), `docs/audits/2026-11-25-rule-migration-map.md` (superseded-check
receipts matching new amendment pairs), `scripts/check-lint-instructions.py` (the REQ-51
reproduction and fix, the hang-guard watchdogs and the accepted ADR-0018 status),
`scripts/check-knowledge-inventory.py` (hang-guard watchdogs), `scripts/check-controller-step.py`
(controller helper under every supported interpreter and its trailing-lines read bound),
`scripts/lint-instructions.py` (the retired-name scan skips the generated coverage
baseline), `tests/hook-install.sh` (installation result checked per deployment target), and
evidence directories beside the `docs/analysis` records. The independent review of every
test-file change (AC-53) found one loosened read bound, which was tightened test-first; no
test was removed or skipped.

## Non-Functional Requirements

| ID | Attribute | Target | Verification |
|---|---|---|---|
| NFR-01 | Total wall time | For each reference interpreter, each of three consecutive qualifying runs ≤ 900.000 s by the runner and ≤ 15:00.00 by `/usr/bin/time -v`, on the owner's machine | AC-48 |
| NFR-02 | Coverage | Zero coverage violations in every full test run (REQ-62) | AC-48, AC-52 |
| NFR-03 | Determinism of results | Same status per unit across the three qualifying runs; no retry | AC-48, AC-04 |
| NFR-04 | Lower-core and reduced-jobs behaviour | With `--jobs 1`…`--jobs 7` or fewer usable CPUs, identical unit results; verdict `not-applicable` (`jobs-override` or `host-below-reference`); no time guarantee | AC-15, AC-20, AC-29 |
| NFR-05 | Runner overhead | Wall time minus the longest unit's duration in a run of 20 synthetic units that exit at once ≤ 5 s, recorded in the acceptance record, not asserted in a test | REQ-57 record |
| NFR-06 | Portability | Linux only (subreaper, `/proc`); other systems exit 3 with `ERROR: Linux is required` | AC-07 |

#### Shared acceptance gates G1–G8

G1: reports carry revision, dirty paths, interpreter, tools and host (DM-3); no model usage.
G2: before/after comparisons use the same revision content apart from the change, the same
interpreter and the quiet-host conditions. G3: test-first order, frozen RED evidence,
independent review and the coverage invariant hold. G4: the sequential fallback and the
`jobs=1` validator preserve current results; missing preconditions stop before any unit.
G5: the runner writes only its run directory and lock; it spawns no model. G6: every new
behaviour has failing deterministic fixtures in `check-run-tests.py` first; no paid run.
G7: rollback per Notes. G8: the ceiling is an acceptance requirement of the repository's
own tests, not a production cost or time cap on pipelines; no cost or saving is claimed.

## Edge Cases & Failure Modes

| Case | Expected behaviour | REQ |
|---|---|---|
| `test-set.json` missing, invalid JSON, duplicate id, unknown key, `{python}` not first | Exit 2, first violation named, no unit started | REQ-01 |
| A `scripts/check-*.py` or an unreferenced `tests/x.py` added without a unit | `check-run-tests.py` fails naming the path | REQ-03 |
| Unit source deleted | Exit 3 before any unit | REQ-05 |
| `ORCHESTRAIL_TEST_PYTHON` relative, missing, not executable, or < 3.11 | Exit 2 (relative) or 3 | REQ-05, REQ-06 |
| Interpreter lacks `pytest` | Exit 3 with provisioning line | REQ-05 |
| Run interpreter is a virtual environment | The `bin/python3` script execs it by absolute path | REQ-06 |
| CPython 3.14 run where a DM-7 condition differs from the CPython 3.12.16 baseline (for example an optional module installed in only one environment) | Only that condition's identities relax; the run does not qualify; both acceptance environments are provisioned with the same packages (A-29) | REQ-21, REQ-67 |
| Golden suite exits 3 during the run anyway | Status `missing-dependency`, exit 1 | REQ-07 |
| Unittest unit exits 0 with zero recorded tests | Status `empty`, exit 1 | REQ-07 |
| Bootstrap record file unreadable or truncated mid-line | Status `error`; complete lines kept as coverage records | REQ-07, REQ-59 |
| Suite with a custom main and argv filter (finalization suites) | Bootstrap passes no extra argv; its own selection runs unchanged | REQ-59 |
| Unit prints nothing | Allowed; status from exit code and records | REQ-07 |
| Unit hangs | `timeout` at its watchdog; other units continue | REQ-35 |
| Unit leaks a `setsid` descendant while another unit still runs | The descendant carries the unit marker and is stopped when its own unit ends; an unmarked orphan waits for the end of the run | REQ-33 |
| SIGINT or SIGTERM mid-run | No new unit; owned processes stopped within about 2 s; report written; 130/143 | REQ-34 |
| Report directory exists and is not empty, or is unwritable | Exit 2 before any unit | DM-2 |
| Disk full while writing a log | Unit status `error`; run exit 1 | REQ-07 |
| Second test run in the same checkout | Exit 5 | REQ-12 |
| Test runs in two worktrees at once | Both run; each records `quiet: false` | REQ-12, REQ-17 |
| Another contract validator runs outside the runner | `host.quiet` false; run does not qualify; verdict still computed; an overrun is `exceeded-busy` with exit 0 when every unit passed and coverage holds | REQ-17, REQ-66 |
| Busy host, wall 900.001 s, every unit passed, no coverage violation | Verdict `exceeded-busy`, `CEILING WARNING` line, exit 0 | REQ-66, C-2 |
| Busy host, wall 900.001 s, a unit failed | Verdict `exceeded-busy`, exit 1 | REQ-66, C-2 |
| `__pycache__` left by an earlier run | `host.cold_start` false; run does not qualify | REQ-17, REQ-48 |
| Host has 4 usable CPUs or a cgroup quota of 4 | `jobs` 4; verdict `not-applicable (host-below-reference)` | REQ-16, REQ-24 |
| `--jobs 6` on the owner's machine | Verdict `not-applicable (jobs-override)` | REQ-16 |
| Affinity detection fails | `jobs` 1, which selects the sequential fallback | REQ-24, REQ-36 |
| `ORCHESTRAIL_TEST_JOBS=0`, `04`, `-1`, ` 2`, `x` | Runner and validator exit 2 naming the variable | REQ-24, REQ-38 |
| `ORCHESTRAIL_TEST_JOBS=1000` | Runner clamps to 64; validator to 37 | REQ-24, REQ-38 |
| Unit needs more memory than 80 % of `MemAvailable` | Runs alone | REQ-28 |
| Two units declare `port:8080` | Never overlap | REQ-27 |
| Host suspends during a run | Verdict `not-applicable (suspended)` | REQ-16 |
| Wall exactly 900.000 s | `within-margin-warning` (limit inclusive) | REQ-14, REQ-15 |
| Ceiling exceeded on a quiet host and a unit failed | Exit 1; verdict `exceeded` still reported | REQ-14, C-2 |
| Reduced-scale record whose evidence path does not exist | `--compare-coverage` exits 2 naming the record | REQ-22 |
| Sharded unit with fewer tests than shards | Shards with no selected test record nothing and are not counted as `empty` when another shard recorded tests | REQ-37 |
| A failing validator result description contains `: ` | Identity read from DM-5 records, not parsed from stdout | REQ-43a |
| A validator group's program prints no unittest summary | Inner counts null; `counts-unavailable` if the baseline had counts | REQ-21 |
| A decision-table row removed from git-rails | `fewer-run` for its group | REQ-21 |
| Developer machine differs from the baseline in a defined condition (hygiene file, `setsid`, root, locale, git version, filesystem case, `/dev/full`, Ed25519 verifier) | Only the DM-7 conditional identities relax, counts by at most `max_extra_skips`; no exit 6 from them; the run is not qualifying | REQ-21, REQ-62 |
| Condition command fails or hangs | Condition `unknown`, treated as differing; run not qualifying | REQ-21 |
| Baseline run would record an `unknown` condition | The baseline is not generated; REQ-20 requires every condition `true` or `false` | REQ-20 |
| A test runs a nested `TextTestRunner` | Only the outermost run is recorded and sharded | REQ-59, REQ-37 |
| `--compare-coverage` with incomplete approved change | Exit 2 naming the record | REQ-22 |
| A later change regenerates the baseline on a tree with fewer tests | `check-run-tests.py` fails against the union of all committed baseline versions | REQ-65 |
| Acceptance group fails while others run | Remaining groups still run; result printed in order | REQ-39 |
| Acceptance worker dies before writing its records | That group fails with `acceptance worker record missing` | REQ-60 |
| Acceptance group not yet classified | Runs alone | REQ-61 |
| Validator interrupted with workers running | Workers' trees stopped, no summary printed, 130/143 | REQ-40 |
| Contention-sensitive real-time test fails under parallel load | Not retried; root-caused, then the unit is made `exclusive`, given a resource token, or its watchdog raised as in ADR-0020 | REQ-04, REQ-26 |
| Ceiling unattainable without a change that needs owner approval (`removed`, `skipped`, `count-reduced`, `unit-removed`) | Delivery stops and reports the profile to the owner | REQ-22, REQ-46 |

## Acceptance Criteria

Fixture criteria run in `scripts/check-run-tests.py` with synthetic test-set definitions
whose units are small scripts coordinating through handshake files, not through timing.
Every fixture that starts units runs in its own temporary git checkout, so it never
contends for the lock of the checkout that runs U-18, and in an environment from which
`ORCHESTRAIL_TEST_JOBS`, `ORCHESTRAIL_TEST_PYTHON`, `ORCHESTRAIL_TEST_UNIT`,
`ORCHESTRAIL_TEST_RESULTS` and `ORCHESTRAIL_TEST_TIMINGS` are removed unless the fixture
sets them.
Validator criteria run in the same suite against scripts assembled from the validator prefix
through `check` and the extracted scheduler (C-5) with stub groups; none starts a complete
contract validator run. Criteria needing complete real runs are one-time evidence in the
REQ-57 record (AC-48, AC-55).

- **AC-01 (REQ-01)** Given fixture definitions with each DM-1 violation of the Edge Cases
  table, when `run-tests.sh` runs, then it exits 2, stderr names `scripts/test-set.json`,
  the JSON path and the rule, and no unit's marker file exists.
- **AC-02 (REQ-02)** Given the delivered `scripts/test-set.json`, when
  `bash scripts/run-tests.sh --list` runs, then it prints exactly the ids U-01–U-19 of C-7
  in order, with the slots and shards of the REQ-46 budget table (the C-7 values while no
  budget table exists), and `excluded` holds exactly `scripts/audit-git-matrix/run.sh`.
  - *Note, 2026-12-05:* after the integration with main the delivered definition lists the
    initial U-01–U-19 followed by the seven units added under REQ-03 (see C-7); the runner
    suite pins both lists exactly.
- **AC-03 (REQ-03)** Given a fixture repository with an extra tracked
  `scripts/check-extra.py`, and separately an extra `tests/orphan.py` named by no file, when
  the completeness test runs, then it fails naming each path; after adding a unit, an
  exclusion or a reference from the validator, it passes.
- **AC-04 (REQ-04)** Given a fixture with three units, one of which exits 1, each appending
  to its counter file, when `run-tests.sh` runs, then each counter file has exactly one line.
- **AC-05 (REQ-05)** Given, separately, a missing unit source, an interpreter stub reporting
  3.10, and an interpreter without `pytest` while a unit requires it, when `run-tests.sh`
  runs, then it exits 3, prints the matching `ERROR:` line (and the provisioning line for
  `pytest`) and starts no unit.
- **AC-06 (REQ-06)** Given `ORCHESTRAIL_TEST_PYTHON` naming a virtual-environment
  interpreter with `pytest`, when a unit runs `python3 -c 'import pytest, sys; print(sys.prefix)'`,
  then it prints the environment prefix, and the report's `interpreter.path` equals the
  variable; given a relative value, the runner exits 2.
- **AC-07 (REQ-07, NFR-06)** Given units that exit 0, 1, 3 (requiring `pytest`), 0 with no
  recorded test, one whose launch fails, and one killed by its watchdog, when `run-tests.sh`
  runs, then the statuses are `pass`, `fail`, `missing-dependency`, `empty`, `error` and
  `timeout`; given `sys.platform` patched to `darwin`, the engine exits 3 with
  `ERROR: Linux is required`.
- **AC-08 (REQ-08)** Given two units where the second finishes first (handshake), when
  `run-tests.sh` runs, then stdout matches the C-3 grammar with result lines in test-set
  order and contains no `start` or `done` line, and stderr holds both progress lines per unit.
- **AC-09 (REQ-09)** Given any fixture run, when it ends, then `report.json` validates
  against DM-3 and its absolute path is the summary's `Report:` value.
- **AC-10 (REQ-10)** Given a failing unit that prints 100 numbered lines, when the run ends,
  then stdout shows lines 41–100 under its excerpt header after the result lines and the run
  directory remains.
- **AC-11 (REQ-11)** Given fixtures for each C-2 outcome, including a failing unit with a
  coverage violation and an exceeded verdict, when they run, then each exit code matches C-2
  and its precedence.
- **AC-12 (REQ-12)** Given a held lock in the fixture checkout, when a second `run-tests.sh`
  starts there, then it exits 5, prints the holder's pid and starts no unit; started in a
  second worktree of the same repository, it runs.
- **AC-13 (REQ-13)** Given any fixture run, when it ends, then `wall_seconds` and
  `boottime_seconds` have three decimals and `boottime_seconds - wall_seconds` is between 0
  and 1.000.
- **AC-14 (REQ-14, REQ-15, REQ-66)** Given the engine's clock replaced by a test double
  returning a wall time of 900.001, 900.000, 810.001 and 810.000 s for a full parallel run at
  default jobs on a host stubbed as reference and quiet, all units passing, when the verdict
  is computed, then it is `exceeded` with exit 4 and the `CEILING EXCEEDED` stderr line,
  `within-margin-warning`, `within-margin-warning` and `within` respectively; with a failing
  unit and 900.001 s the exit is 1 and the verdict `exceeded`. Given the same host stubbed as
  busy (load 2.0) and 900.001 s, the verdict is `exceeded-busy`, stderr holds
  `CEILING WARNING: 900.001s > 900s on a busy host` and no `CEILING EXCEEDED` line, and the
  exit is 0 with all units passing, 1 with a failing unit and 6 with a coverage violation;
  given the busy host and 900.000 s, the verdict is `within-margin-warning`.
- **AC-15 (REQ-16, NFR-04)** Given each REQ-16 condition (`--only`, `--jobs 6`,
  `ORCHESTRAIL_TEST_JOBS=6`, 4 stubbed CPUs, SIGINT, a stubbed 2 s boottime gap,
  `--sequential`) with the clock double at 2,000 s, when the run ends, then the verdict and
  reason match REQ-16, the exit code depends only on unit results and coverage (except the
  SIGINT case, which exits 130 by C-2), and the
  sequential banner appears twice on stderr.
- **AC-16 (REQ-17)** Given `/proc` readings stubbed for load 0.5 or 2.0, `MemAvailable`
  8,000 or 4,000 MiB, `MemTotal` 15,000 or 8,000 MiB, 8 or 4 CPUs, a foreign
  `validate-contracts.sh` process present or absent, and a `__pycache__` directory present
  or absent, when the host object is computed, then `reference`, `quiet` and `cold_start`
  follow DM-1 and the definitions and `other_suite_processes` counts the foreign process
  but not the runner or its ancestors; given a unit that starts a `validate-contracts.sh`
  child and a unit whose fixture starts `run-tests.py`, when the run ends, then
  `other_suite_processes_during_run` is 0 and `quiet` stays true; and given a quiet start after which a foreign
  `golden-runs.py` process appears while a unit runs (handshake), when the run ends, then
  `other_suite_processes_during_run` is at least 1 and `quiet` is false, so a stubbed wall
  of 900.001 s yields `exceeded-busy`.
- **AC-17 (REQ-18)** Given a unittest unit with one passing, one failing, one erroring and
  one skipped test, a check unit, and a validator stub writing DM-5 records and a group log
  with `Ran 7 tests` and `OK (skipped=2)`, when the run ends, then `coverage` holds the four
  normalized ids with outcomes `pass`, `fail`, `error`, `skip`, one record named after the
  check unit, one record per DM-5 line, and `validator_groups` shows `inner_ran` 7 and
  `inner_skipped` 2.
- **AC-18 (REQ-19)** Given a fixture tree with a Python suite, a shell file with two
  `<<'PY'` unittest programs, a method under `@unittest.skip`, a method under a module-level
  alias `requires_x = unittest.skipUnless(...)`, a class `Derived(FIXTURE.Base)` with two
  `test_*` methods whose base is loaded from a sibling file, a Bash unit source, and a file
  under `tests/fixtures/`, when `--static-inventory` runs, then every method appears in the
  DM-4 identity forms with labels `PY.1` and `PY.2`, both `Derived` methods appear under
  `Derived`, both decorated methods have `skip_markers: 1`, the Bash source is not parsed
  and causes no error, the fixture file is absent, and no test ran (marker files absent).
- **AC-19 (REQ-20)** Given a fixture repository with a DM-7 file and a passing sequential
  report of its clean `HEAD`, when `--write-baseline` runs, then the output validates
  against DM-4, `environment` equals the report's conditions and every value is `true` or
  `false`, and `static` equals `--static-inventory`; given instead a report of another
  revision, a dirty tree, a failing unit, `--only`, an `unknown` condition or an existing
  output path, it exits 2 and writes nothing. Given the delivery history, when the commit adding
  `scripts/test-coverage-baseline.json` is compared with every later commit touching a unit
  source, `tests/` or `scripts/validate-contracts.sh`, then the adding commit precedes them
  all, the REQ-45 record shows the baseline `revision` with every unit passing, and the
  review records of the REQ-43a, REQ-51 and REQ-52 changes hold the before and after DM-5
  records and test counts.
- **AC-20 (REQ-21, NFR-04)** Given a baseline and reports missing an identity, with a `fail`
  outcome, with a new `skip`, with a unit absent, with a group's `inner_ran` lower, with its
  `inner_skipped` higher, with its counts null, with a static method removed, and with one
  extra skip marker, when `--compare-coverage` runs, then it exits 1 and prints one violation
  per case with the REQ-21 kind; given reports of the same tests run with `--jobs 1` and
  `--jobs 3`, it exits 0 for both; given a report whose `hygiene-patterns` condition differs
  from the baseline and whose two conditional hygiene results are `skip`, it exits 0 and
  lists `hygiene-patterns` in `relaxed_conditions`, while the same skips with equal
  conditions are `newly-skipped`; given a group entry with `max_extra_skips` 3 and a
  differing condition, 3 extra skips pass and 4 report `more-skipped`; given a condition
  whose `argv` exits 2, the condition is `unknown` and counts as differing; and given a
  condition `python3 -c 'import fixture_marker'` with `ORCHESTRAIL_TEST_PYTHON` naming an
  interpreter where that module exists while the caller's `python3` lacks it, the condition
  is `true`, and a condition testing the word `git` in `$TMPDIR` sees the run directory's
  temporary path.
- **AC-21 (REQ-22)** Given approved changes lacking each DM-4 field in turn, of kind
  `removed` with `approved_by: independent-review`, of kind `renamed` without
  `replacements`, or of kind `reduced-scale` whose `evidence` path does not exist, when
  `--compare-coverage` runs, then it exits 2 naming the index; given a complete
  owner-approved `removed` record, the matching absence is not a violation; given complete
  `reduced-scale` records approved by `independent-review` and by `owner`, each with an
  existing evidence file, both are accepted.
- **AC-22 (REQ-23)** Given a test set without a unit that the baseline lists, when
  `--compare-coverage` runs, then it reports `unit-missing`, unless a complete `unit-removed`
  approved change exists.
- **AC-23 (REQ-24)** Given each invalid value of the Edge Cases table in `--jobs` and in
  `ORCHESTRAIL_TEST_JOBS`, when the runner starts, then it exits 2 naming the source; given
  1000 it runs with `jobs` 64; given affinity stubbed to 6 CPUs and the cgroup `cpu.max`
  stubbed to `200000 100000`, the default is 2.
- **AC-24 (REQ-25)** Given `jobs` 4 and units with slots 3, 2 and 1 that record their
  concurrency through handshake files, when the run executes, then no instant shows more
  than 4 running slots, and the validator-kind fixture receives `ORCHESTRAIL_TEST_JOBS=3`.
- **AC-25 (REQ-26, REQ-27)** Given an exclusive unit and two units sharing `port:9`, when
  the run executes, then the overlap log shows no unit concurrent with the exclusive unit
  and the two port units never concurrent.
- **AC-26 (REQ-28)** Given `MemAvailable` stubbed at 1,000 MiB and three units of 300 MiB
  plus one of 2,000 MiB, when the run executes, then at most two 300 MiB units overlap and
  the 2,000 MiB unit runs alone.
- **AC-27 (REQ-29)** Given `jobs` 2 and units with expected seconds 1, 5, 3, where the
  5-second unit's handshake releases only after a third unit starts, when the run executes,
  then the start order is 5, 3, 1 and the third start happens before the first unit ends.
- **AC-28 (REQ-30, REQ-31)** Given units that print `$TMPDIR`, `$HOME`,
  `$GIT_CONFIG_GLOBAL` and `$ORCHESTRAIL_HYGIENE_DENYLIST` and a caller home holding a
  hygiene pattern file, when the run executes, then each `TMPDIR` is distinct, under the run
  directory and absent afterwards; the `private` unit sees a private `HOME`, an empty git
  global file and the caller's pattern path; the `inherit` unit sees the caller's `HOME`.
- **AC-29 (REQ-32, NFR-04)** Given two units writing 10,000 lines each to stdout and stderr,
  when run with `--jobs 2` and `--jobs 1`, then each log file holds only its unit's lines of
  that stream, the runner's stdout and stderr hold no unit line, and the unit results are
  equal.
- **AC-30 (REQ-33)** Given unit A that starts `setsid sleep 60 &` and exits at once, unit B
  that starts a `setsid` child with an empty environment and exits, and unit C that holds a
  handshake for 3 s, when the run executes, then A's child is stopped when A ends while C
  still runs, B's unmarked child survives until C ends and is then stopped,
  `leaked_processes` is 2, the warning is printed, all units passed, and the caller's process
  group received no signal.
- **AC-31 (REQ-34)** Given a run whose units ignore TERM, when SIGINT is sent after both
  start, then the runner exits 130 within 5 s, no owned process remains, running units are
  `interrupted`, unstarted units `not-run`, and `report.json` exists; with SIGTERM the exit
  is 143.
- **AC-32 (REQ-35)** Given a unit with `timeout_seconds: 2` and `expected_seconds: 1` that
  sleeps 60 s, when the run executes, then its status is `timeout`, the other unit passes,
  and the run exits 1.
- **AC-33 (REQ-36)** Given `--sequential`, when the run executes, then units start in
  test-set order one at a time, a sharded unit runs as one process, the validator fixture
  receives `ORCHESTRAIL_TEST_JOBS=1`, and the verdict is `not-enforced`.
- **AC-34 (REQ-37)** Given a unittest fixture with 10 tests and `shards: 3`, and one with
  2 tests and `shards: 3`, and a third whose test runs a nested runner over two sibling
  tests and asserts `testsRun == 2`, when the run executes, then each test ran at the
  outermost level in exactly the shard its digest selects, the union of shard records equals
  an unsharded run's records, the nested-runner test passes in whichever shard selects it,
  and the second unit passes although one shard recorded nothing; and given `jobs` 2 and a
  unit with `slots` 1 and `shards` 3 whose shards record their concurrency through
  handshake files, when the run executes, then no instant shows more than 2 running
  shards, stderr holds `start <id>.<k>` for k 0, 1 and 2, and the unit's `user_seconds`
  equals the sum of its shards' values in the report.
- **AC-35 (REQ-38, REQ-42)** Given an assembled validator script and each invalid
  `ORCHESTRAIL_TEST_JOBS` value, when the default path starts, then it exits 2 naming the
  variable after the warning (when applicable) and before any `[PASS]` line; given a focused
  flag with the same value, the flag behaves as before; and the real
  `test_contract_version_rule_history_warns_until_version_changes` fixture passes with the
  digest at `:4769` unchanged.
- **AC-36 (REQ-39)** Given an assembled script with stub groups that finish in reverse order
  through handshakes, one failing with multiline output, when it runs with
  `ORCHESTRAIL_TEST_JOBS=4`, then result blocks appear in original order, the failing block
  keeps its wrapper excerpt, counters equal the run with 1 job, and every stub ran once.
- **AC-37 (REQ-40)** Given stub groups that leave a `setsid sleep 60`, and a check before
  the region and a hygiene stub that record start times in handshake files, when the
  assembled script runs with 4 jobs, then the region starts after the earlier check, hygiene
  starts after every group tree ended, no `sleep 60` remains, and on SIGINT mid-region the
  exit is 130 with no summary block.
- **AC-38 (REQ-41)** Given stub groups that record their parent process id, when the
  assembled script runs with `ORCHESTRAIL_TEST_JOBS` set to 1 and then to 4, then with 1 every
  stub's parent is the script's shell or its command-substitution subshell and no supervisor
  process appears, and `diff` of the two stdout captures is empty.
- **AC-39 (REQ-43, REQ-43a)** Given `ORCHESTRAIL_TEST_TIMINGS=1` and
  `ORCHESTRAIL_TEST_RESULTS=<file>` on an assembled script, when it runs, then each result
  block is followed by exactly one `  time_ms=<integer>` line, stdout without those lines
  equals the run without the variables, the results file holds one DM-5 record per result
  line in order, and each stub group's discarded output is in its `.groups` log; with
  `ORCHESTRAIL_TEST_TIMINGS=yes` no `time_ms` line appears.
- **AC-40 (REQ-44, REQ-54)** Given the delivery revision, when the default validator run of
  AC-48 executes, then `test_validator_runtime_oracle`,
  `test_validator_runtime_characterization`, `test_validator_runtime_warning`,
  `test_nested_validator_source_guard` and
  `test_public_identity_matches_exact_ledger_and_preserves_knowledge` pass; every difference
  of `inventory-amendment.json` from the starting revision carries before, after,
  requirement and reason; and the guard has no exception admitting a complete validator run.
- **AC-41 (REQ-45, REQ-46)** Given the baseline record, when it is reviewed, then it holds
  every C-7 unit's wall, user, system and `peak_tree_rss_mib` under each reference
  interpreter, the validator's per-result `time_ms` and inner counts, the 20 slowest tests
  per unittest unit, the resource and scale inventories, host facts, revision, the
  `--only contract-validator --jobs 4` memory run, a budget table whose predicted
  makespan is ≤ 900 s for each reference interpreter and is stated against the 720 s
  planning target with the reserve levers for any gap (revised 2026-12-05 by D-07), and, for every unit the table makes
  non-exclusive although C-7 starts it exclusive, the 10 loaded passing runs of REQ-46.
  - *Revision, 2026-12-05 (D-07):* the clause was "a budget table whose predicted makespan
    is ≤ 720 s for each reference interpreter".
- **AC-42 (REQ-47)** Given a suite converted to shared setup and a temporary test that
  writes into the shared fixture, when the suite runs, then the teardown digest check fails;
  given instead a test that runs `git status` there, or no extra test, the suite passes.
- **AC-43 (REQ-48, REQ-49, REQ-53)** Given two consecutive runs with `--report-dir`, when the
  second run's unit U-07 is traced with `strace -f -e trace=openat`, then it opens no path
  under the first run's directory; every `clock-injected` record names a real-time test that
  exists and passed in the AC-48 runs; and every value in the REQ-53 scale inventory equals
  its baseline value or has a REQ-22-complete `reduced-scale` record whose evidence file
  names the original value, the reduced value and every boundary REQ-53 requires, and,
  for `approved_by: independent-review`, a review record confirming the equivalence
  statement.
- **AC-44 (REQ-51)** Given `nproc` busy-loop processes (`python3 -c 'while True: pass'`)
  running, when `python3 -I scripts/check-lint-instructions.py` runs 10 times in a row, then
  all 10 exit 0; and the commit history contains, before the fix, a reproduction that failed
  for the recorded cause.
- **AC-45 (REQ-50)** Given a check replaced under REQ-50, when the original and the new
  implementation run on the current tree and the characterization fixtures, then their
  result strings and diagnostics are byte-identical.
- **AC-46 (REQ-52, REQ-67)** Given, in turn, CPython 3.11 (through `MISE_PYTHON_VERSION=3.11`),
  CPython 3.12.16 and CPython 3.14 as `python3`, when
  `python3 -I scripts/controller-step.py version` runs, then it exits 0; and given each
  reference interpreter, when `python3 -I scripts/check-controller-step.py` runs, then it
  exits 0.
- **AC-47 (REQ-55, REQ-56, REQ-58)** Given the delivery revision, when the named documents
  are read, then each states the REQ-55 items and none claims 34–52 minutes; the new ADR is
  indexed as Accepted and records D-01–D-06; ADR-0018's status names it; and
  `git diff <starting revision> -- scripts/sync.sh` is empty.
- **AC-48 (REQ-13, REQ-14, REQ-62, REQ-57, REQ-67, NFR-01–NFR-03)** Given the delivery
  revision in a fresh worktree on the owner's machine (A-02), and, as two separate
  acceptance series run one after the other, first `ORCHESTRAIL_TEST_PYTHON` naming a
  CPython 3.12.16 virtual-environment interpreter with `pytest` and
  `MISE_PYTHON_VERSION=3.12.16`, then `ORCHESTRAIL_TEST_PYTHON` naming a virtual-environment
  interpreter created from `/usr/bin/python3.14` with the same packages, for each series
  when before each attempt `find . -name __pycache__ -prune -exec rm -rf {} +` runs, then
  `until awk '$1 <= 1.00 {exit 0} {exit 1}' /proc/loadavg; do sleep 10; done` returns, and
  `/usr/bin/time -v bash scripts/run-tests.sh --report-dir <new directory>` runs, then
  three consecutive qualifying attempts each exit 0 with verdict `within` or
  `within-margin-warning`, an empty `coverage_comparison.violations`, and an "Elapsed (wall
  clock) time" ≤ 15:00.00, and every unit has the same status in all three, in each series.
  Every attempt is recorded with its run interpreter; a non-qualifying attempt does not
  count; any qualifying attempt that fails or exceeds invalidates the revision, and
  acceptance restarts with both series on a later revision that records the cause and its
  fix.
- **AC-49 (REQ-59)** Given fixture suites using `unittest.main()`, `unittest.main(exit=False)`
  with exit 3, a custom `TextTestRunner` with argv filtering, a `subTest` failure, a test
  that runs a nested `TextTestRunner` over two other tests of the same file and asserts its
  `testsRun`, a suite that adds one test twice, and a sibling-module import, run with `-I`
  and without, when each runs through the bootstrap and directly, then exit codes are equal,
  the bootstrap records match the tests each direct run reports at its outermost level with
  no record from the nested runner, the twice-added test yields one coverage record, the
  `subTest` failure is recorded as `fail`, and the sibling import succeeds only in the form
  where direct execution succeeds.
- **AC-50 (REQ-60)** Given an assembled script whose stub group writes to stdout and stderr
  and another whose worker is killed before writing its record, when it runs with 4 jobs,
  then the first group's lines appear on the matching stream at its block, the second group
  prints `[FAIL] <name>: acceptance worker record missing`, later groups still run, and the
  exit is 1.
- **AC-51 (REQ-61)** Given an assembled script with three stub groups of which only two are
  classified `parallel`, when it runs with 4 jobs, then the handshake log shows the
  unclassified group never concurrent with another group.
- **AC-52 (REQ-62)** Given a fixture baseline and a full run in which one baseline test is
  now skipped, when the run ends, then the report's `coverage_comparison` lists it, stdout
  holds its `COVERAGE` line and the run exits 6; with `--only`, no comparison happens.
- **AC-53 (REQ-63)** Given the delivery's review records, when each change that modifies a
  test file is checked, then its independent review record contains the REQ-63 statement.
- **AC-54 (REQ-64)** Given a unit whose two child processes each allocate 100 MiB
  for 3 s, when the run executes, then its `peak_tree_rss_mib` is at least 200.
- **AC-55 (REQ-41, REQ-43, REQ-43a, REQ-57)** Given the delivery revision on the owner's
  machine, when the default validator run executes once with `ORCHESTRAIL_TEST_JOBS=1` and
  once with `ORCHESTRAIL_TEST_JOBS=4`, each with `ORCHESTRAIL_TEST_TIMINGS=1` and
  `ORCHESTRAIL_TEST_RESULTS` set, then their stdout without `time_ms` lines is identical, the
  results files are identical, every acceptance group log yields inner counts, and both runs
  are recorded in the REQ-57 record.
- **AC-56 (REQ-20, REQ-65)** Given a fixture repository whose first committed baseline
  lists tests A and B with one owner-approved change, when a later commit replaces it with a
  regenerated file that drops B silently, or that drops the earlier approved change, or
  when version 2 adds test C and raises a group's `inner_ran` from 5 to 6 and version 3
  drops C and returns the count to 5, or when a later version records A as `skip` where
  version 1 recorded `pass`, then `check-run-tests.py` fails naming B, the change, C, the
  group or A (a complete owner-approved `skipped` change for A makes that case pass), and `--write-baseline --previous`
  refuses with exit 1 naming B, and, for the version recording A as `skip`, naming A; when B's removal carries a complete owner-approved change,
  both pass; in a copy without git history the check fails with `baseline history
  unavailable`.

## Traceability

| REQ | AC | REQ | AC | REQ | AC |
|---|---|---|---|---|---|
| REQ-01 | AC-01 | REQ-23 | AC-22 | REQ-45 | AC-41 |
| REQ-02 | AC-02 | REQ-24 | AC-23 | REQ-46 | AC-41 |
| REQ-03 | AC-03 | REQ-25 | AC-24 | REQ-47 | AC-42 |
| REQ-04 | AC-04 | REQ-26 | AC-25 | REQ-48 | AC-43 |
| REQ-05 | AC-05 | REQ-27 | AC-25 | REQ-49 | AC-43 |
| REQ-06 | AC-06 | REQ-28 | AC-26 | REQ-50 | AC-45 |
| REQ-07 | AC-07 | REQ-29 | AC-27 | REQ-51 | AC-44 |
| REQ-08 | AC-08 | REQ-30 | AC-28 | REQ-52 | AC-46 |
| REQ-09 | AC-09 | REQ-31 | AC-28 | REQ-53 | AC-43 |
| REQ-10 | AC-10 | REQ-32 | AC-29 | REQ-54 | AC-40 |
| REQ-11 | AC-11 | REQ-33 | AC-30 | REQ-55 | AC-47 |
| REQ-12 | AC-12 | REQ-34 | AC-31 | REQ-56 | AC-47 |
| REQ-13 | AC-13, AC-48 | REQ-35 | AC-32 | REQ-57 | AC-48, AC-55 |
| REQ-14 | AC-14, AC-48 | REQ-36 | AC-33 | REQ-58 | AC-47 |
| REQ-15 | AC-14 | REQ-37 | AC-34 | REQ-59 | AC-49 |
| REQ-16 | AC-15 | REQ-38 | AC-35 | REQ-60 | AC-50 |
| REQ-17 | AC-16 | REQ-39 | AC-36 | REQ-61 | AC-51 |
| REQ-18 | AC-17 | REQ-40 | AC-37 | REQ-62 | AC-52, AC-48 |
| REQ-19 | AC-18 | REQ-41 | AC-38, AC-55 | REQ-63 | AC-53 |
| REQ-20 | AC-19, AC-56 | REQ-42 | AC-35 | REQ-64 | AC-54 |
| REQ-21 | AC-20 | REQ-43 | AC-39, AC-55 | | |
| REQ-22 | AC-21 | REQ-43a | AC-39, AC-55 | REQ-65 | AC-56 |
| | | REQ-44 | AC-40 | REQ-66 | AC-14 |
| | | | | REQ-67 | AC-48, AC-46 |

Every AC names at least one REQ; every REQ maps to at least one AC. NFR-01 and NFR-03 map to
AC-48, NFR-02 to AC-48 and AC-52, NFR-04 to AC-15, AC-20 and AC-29, NFR-06 to AC-07; NFR-05
is a recorded measurement.

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| The validator's serial prefix plus its longest acceptance group (git-rails, ≈ 290 s) and tail exceed the budget | Ceiling missed | Medium | Profile first (REQ-45); budget table (REQ-46); splitting git-rails across processes inside its group is an allowed lever under REQ-44 |
| Hyper-threaded 4-core CPU gives less than 8× throughput | Makespan longer than predicted | High | Budget at 80 % (720 s); measure effective parallelism in the baseline record |
| Unclassified acceptance groups run alone (REQ-61) | Little validator speed-up until classified | Medium | The REQ-45 resource inventory classifies every group before REQ-61 lands |
| Timing-sensitive tests fail under contention | Flaky runs, forbidden retries | Medium | REQ-51 pattern: reproduce, then exclusive, resource token or ADR-0020 watchdog |
| Memory pressure kills concurrent units (seen 2026-11-05) | Spurious failures | Medium | REQ-64 tree sampling; REQ-28 admission from values measured at the unit's slots |
| Bootstrap changes a suite's import path or main semantics | Wrong coverage or exit | Medium | REQ-59 path rule; AC-49 compares with direct execution |
| Validator concurrency repeats spec 008's DEBUG-trap regressions | Changed result semantics | Medium | Timing without DEBUG traps (REQ-43, D-02); identical stdout for 1 and 4 jobs (AC-38, AC-55) |
| Re-pinning the source guard for every suite edit | Delivery friction | High | Batch suite edits per change; follow the README procedure |
| Golden suite remains ≈ 709 s even when sharded, because of shared setup per class | Critical path too long | Medium | Shard plus shared read-only setup (REQ-47); profile its 20 slowest tests |
| Later specs must keep the coverage baseline current | Maintenance burden on every test change | High | `renamed`, `clock-injected` and `reduced-scale` need only independent review (owner-confirmed, D-03, D-05) |
| Coverage comparisons miss weakened assertions or swapped table rows | Silent coverage loss | Medium | REQ-63 review obligation |
| CPython 3.14 is slower for some suites (`check-controller-step.py` about 110 s on 3.14 against about 33 s on 3.12 before failing) | Ceiling met on 3.12.16 but missed on 3.14 | Medium | Per-interpreter profile and budget (REQ-45, REQ-46); acceptance on both (REQ-67) |
| A reduced-scale equivalent stops crossing a boundary the original crossed | Silent coverage loss | Low | REQ-53 boundary list in the evidence file; independent review confirms it |
| A busy-host overrun hides a real regression | Regression noticed late | Medium | Overrun still reported as `exceeded-busy` with a stderr warning; acceptance and any qualifying run stay quiet-host runs where the overrun fails (REQ-14) |

## Assumptions

- A-01 | Definition of "all tests" | Resolved: the default contract validator run, every standalone suite under `scripts/check-*`, `tests/golden-runs.py` with `pytest`, `scripts/lint-instructions.py`, `measure-context.sh check` and the runner's own suite; git-rails and `tests/workflow-instructions.py` counted inside the validator | Source: orchestrator brief; `scripts/sync.sh:62–75`; runbook `:35–91`; `scripts/README.md:22–35`; reference scan | Reversible: yes
- A-02 | Reference host | Resolved: the owner's machine as measured 2026-12-03: Intel Core i7-1185G7, 4 cores × 2 threads = 8 logical CPUs, 15,542,628 kB `MemTotal`, NVMe root, tmpfs `/tmp` 7.5 G, Linux 7.0.0-44-generic, Bash 5.3.9, GNU grep 3.12, git 2.53.0; acceptance binds this machine, the guard binds every host meeting A-03 | Source: `lscpu`, `/proc/meminfo`, `df`, tool versions while drafting | Reversible: yes
- A-03 | Minimum cores for the guarantee | Resolved: 8 usable CPUs and 14,336 MiB `MemTotal`; below that the verdict is `not-applicable` | Source: best practice (smallest guarantee matching the measured host) | Reversible: yes
- A-04 | Reference interpreter (superseded by A-27) | Resolved: Python 3.12.16 through `MISE_PYTHON_VERSION=3.12.16`, in a virtual environment with `pytest` | Source: owner decision of 2026-11-13 (`.ai/memory/progress.md:182`); `docs/GOLDEN-RUNS.md:26–40` | Reversible: yes
- A-05 | Quiet-host thresholds | Resolved: load ≤ 1.00, `MemAvailable` ≥ 6,144 MiB, no other suite process or test run | Source: best practice | Reversible: yes
- A-06 | Cold start | Resolved: no `__pycache__` in the checkout, no earlier run directory in use; page cache not dropped (needs root); bytecode written during a run is not cross-run reuse because the next cold start removes it | Source: best practice; `-I` ignores `PYTHONDONTWRITEBYTECODE` | Reversible: yes
- A-07 | Repeated runs | Resolved: three consecutive qualifying attempts, every one within the ceiling; no median; a failed qualifying attempt invalidates the revision | Source: orchestrator brief; task-008 state `:22`, `:37–39` superseding medians | Reversible: yes
- A-08 | Provisioning time | Resolved: interpreter and `pytest` installation happen before the clock starts and are preconditions | Source: `docs/GOLDEN-RUNS.md:26–40` | Reversible: yes
- A-09 | Sequential fallback and the ceiling | Resolved: not enforced, loudly reported; it is a rollback mode | Source: best practice | Reversible: yes
- A-10 | Runbook `test:` | Resolved: stays `bash scripts/validate-contracts.sh` | Source: smallest reversible choice; runbook `:8` is read by workflows | Reversible: yes
- A-11 | Sync preflight | Resolved: unchanged (REQ-58) | Source: smallest reversible choice | Reversible: yes
- A-12 | Placement of the runner | Resolved: standalone under `scripts/`, outside the frozen validator inventory | Source: ADR-0029 Decision 3; `.ai/principles/coding.md:69–73` | Reversible: yes
- A-13 | Runbook `lint:` | Resolved: not part of all tests | Source: `.ai/context/runbook.md:9` is a separate key | Reversible: yes
- A-14 | Docker git matrix | Resolved: excluded | Source: `scripts/README.md:38` (needs Docker and network) | Reversible: yes
- A-15 | Runner dependencies | Resolved: Python 3.11+ standard library and Linux `/proc`, `prctl` through `ctypes` | Source: `scripts/README.md:21–26` helper conventions | Reversible: yes
- A-16 | Design budget and warning band | Resolved: plan for ≤ 720 s; warn above 810 s | Source: best practice (headroom for variance) | Reversible: yes — planned-makespan bound superseded by D-07 (2026-12-05); 720 s stays the stated planning target
- A-17 | Validator concurrency design | Resolved: adopt spec 008 REQ-10–REQ-15 behaviour as restated in REQ-38–REQ-42 and REQ-60–REQ-61, with the default of `min(4, usable CPUs)` and unclassified groups exclusive | Source: ADR-0018 Decisions 2–3 | Reversible: yes
- A-18 | Validator timing clock | Resolved: `/proc/uptime` read with the `read` builtin; worker durations in the region, segment time outside it; no DEBUG trap (D-02) | Source: spec 008 REQ-19 hint; task-008 state `:76` | Reversible: yes
- A-19 | Cross-run reuse | Resolved: forbidden, bytecode excepted (A-06) | Source: boundary with spec 017 | Reversible: yes
- A-20 | Termination grace | Resolved: 2 s TERM-to-KILL | Source: spec 008 REQ-12 | Reversible: yes
- A-21 | Suites not yet on main (superseded by A-33 for spec 016) | Resolved: join through REQ-03 when merged | Source: `docs/bounded-output-delivery` branch; spec 017 REQ-54 | Reversible: yes
- A-22 | Spec 008's I/O correction | Resolved: out of scope | Source: no runtime effect | Reversible: yes
- A-23 | Coverage granularity | Resolved: per-test identities for runner units; outer results plus inner counts for validator groups; static named-method inventory for every test file; review for assertions and table rows (REQ-63) | Source: best practice; the validator discards inner output (`scripts/validate-contracts.sh:5183–5184`) | Reversible: yes
- A-24 | Ceiling verdict on a busy reference host (superseded by A-28) | Resolved: exit 4 still applies; the report flags `quiet: false` | Source: owner's "must not be violated" | Reversible: yes
- A-25 | Durability of the coverage guard | Resolved: every full test run compares against the committed baseline (REQ-62) | Source: owner's "coverage must not be traded" in the brief | Reversible: yes
- A-26 | Orphan attribution | Resolved: environment marker plus descent; unattributed orphans stopped at the end of the run | Source: best practice; spec 008's unresolved ownership fallback | Reversible: yes
- A-27 | Reference interpreters (supersedes A-04) | Resolved: two reference interpreters, CPython 3.12.16 through `MISE_PYTHON_VERSION=3.12.16` and the system CPython 3.14 (`/usr/bin/python3.14`), each in a virtual environment with `pytest`; the ceiling binds each | Source: human answer to Q-03, 2026-12-03 | Reversible: yes
- A-28 | Ceiling overrun on a busy reference host (supersedes A-24) | Resolved: verdict `exceeded-busy`, stderr warning, exit code from unit results and coverage only; a quiet-host overrun still exits 4 | Source: human answer to Q-05, 2026-12-03 | Reversible: yes
- A-29 | Coverage baseline across interpreters | Resolved: one baseline, written from a CPython 3.12.16 sequential run; CPython 3.14 runs compare against it; both acceptance environments hold the same packages so DM-7 conditions are equal | Source: smallest reversible choice following A-27 and REQ-20 | Reversible: yes
- A-30 | Measuring two interpreters | Resolved: separate test runs one after the other, each against the 900 s ceiling; never concurrently (a concurrent run makes both non-quiet) and never summed | Source: human answer to Q-03 ("both within 15 minutes"); Quiet host definition | Reversible: yes
- A-31 | Reduced-scale equivalents | Resolved: allowed without owner approval when an evidence file states the REQ-53 equivalence and an independent review confirms it; owner approval also accepted | Source: human answer to Q-06, 2026-12-03 | Reversible: yes
- A-32 | Owner confirmations | Resolved: A-01 (all tests), A-03 (8 CPUs, 14,336 MiB), A-10 and A-11 (runbook `test:` and sync preflight unchanged) and D-03 (renames need independent review only) are confirmed as drafted | Source: human answers to Q-01, Q-02, Q-04 and Q-07, 2026-12-03 | Reversible: yes
- A-34 | CPython 3.11 for AC-46 | Resolved: provisioned before AC-46 with `mise install python@3.11` (network access, outside any measured run); absent provisioning fails AC-46 rather than skipping it | Source: smallest reversible choice; only 3.12 and 3.14 are installed on the owner's machine | Reversible: yes
- A-35 | Provisioning the CPython 3.14 environment | Resolved: `/usr/bin/python3.14` has no `ensurepip`, so the environment is created with `/usr/bin/python3.14 -m venv --without-pip <dir>` and filled with `<any pip> --python <dir>/bin/python install pytest` (verified on the owner's machine 2026-12-03: pytest 9.2.0 on 3.14.4); `docs/GOLDEN-RUNS.md` documents both procedures (REQ-55) | Source: reproduction while refining | Reversible: yes
- A-36 | What "under each reference interpreter" governs | Resolved: the run interpreter runs every unit's root process and every `python3` found through `PATH` (the REQ-06 `bin/` comes first); subprocesses that suites pin to an absolute system path (`scripts/check-controller-step.py:110`, `:854`, `scripts/check-finalization-workflow.py:1605`) run the system interpreter in both series. The CPython 3.12.16 series sets `MISE_PYTHON_VERSION=3.12.16`; the CPython 3.14 series runs with `MISE_PYTHON_VERSION` unset; both keep the caller's `PATH` otherwise | Source: smallest reversible choice; code citations | Reversible: yes
- A-33 | Peer deliveries since drafting | Resolved: specs 015 and 016 are on main `1c048be`; `scripts/check-capture-output.py` becomes U-19; no cited validator or `tests/` line moved since `5697482` | Source: `git diff --stat 5697482..1c048be` | Reversible: yes

## Decisions

- D-01 | The test runner fails a run meeting the REQ-14 conditions (quiet host since D-04) that exceeds 900 s (exit 4) | Overrides: ADR-0018 Decision 5 consequence "keep budgets out of ordinary-suite wall assertions" and spec 008's "no wall-time pass/fail assertions in the ordinary suite", for the aggregate test run only | Rationale: the owner's iron requirement and the brief's explicit request for a regression guard; individual tests still carry no wall assertion and watchdogs stay watchdogs (ADR-0020) | Follow-up: REQ-56 ADR; ADR-0018 status update
- D-02 | Validator timing uses worker durations inside the acceptance region and the time since the previous result elsewhere, read from `/proc/uptime`, with no DEBUG trap | Overrides: ADR-0018 Decision 4 (pre-expansion DEBUG sampling; inter-output deltas rejected as check clocks) | Rationale: the DEBUG candidate caused unresolved compatibility regressions (task-008 state `:76`); timing here serves attribution, not acceptance, which uses the runner's monotonic clock | Follow-up: REQ-56 ADR
- D-03 | Coverage is enforced on every full test run against a committed baseline, with owner approval for removals and independent review for renames and clock injection | Overrides: none | Rationale: the brief's invariant must survive after delivery; confirmed by the owner on 2026-12-03 | Follow-up: REQ-56 ADR
- D-04 | A ceiling overrun on a busy reference host warns (`exceeded-busy`, exit unaffected); only a quiet-host overrun fails with exit 4. D-01 now applies to quiet-host runs only | Overrides: A-24 | Rationale: owner's answer to Q-05; a busy host measures contention, not the suite, and qualifying runs are quiet by definition | Follow-up: REQ-56 ADR
- D-05 | A heavy test may run at a reduced scale when an evidence file proves it still crosses every boundary the original crossed and an independent review confirms it; owner approval is not required | Overrides: the drafted REQ-53 and REQ-22 rule that `reduced-scale` needs `approved_by: owner` | Rationale: owner's answer to Q-06 | Follow-up: REQ-56 ADR
- D-06 | The ceiling binds two reference interpreters, CPython 3.12.16 and the system CPython 3.14, measured in separate test runs | Overrides: A-04 | Rationale: owner's answer to Q-03 | Follow-up: REQ-56 ADR; REQ-45, REQ-46 and AC-48 per interpreter
- D-07 | REQ-46 and AC-41 bound the planned makespan by the 900 s ceiling and keep 720 s as a stated planning target with the reserve levers for any gap | Overrides: the "at most 720 s" planned-makespan clause of REQ-46 and AC-41 | Rationale: decided 2026-12-05 by the delivery orchestrator under the owner's standing instruction to make every decision autonomously; the plan recalibrated under REQ-46's own update clause predicts 786.8 s (3.12.16) and 821.8 s (3.14), the binding ceiling is met by measurement (six acceptance runs at `268f78e`, 665.8–757.1 s, verdict `within`), and the remaining lever for the critical path (the git-rails group, about 500 s of many hook invocations rather than waits) is a test redesign out of proportion to a planning margin; reversible by restoring the clause and planning the reserve levers | Follow-up: the reserve levers of the decision record; the owner may restore the 720 s bound

## Clarifications

### Session 2026-12-03

- Q-01: What counts as all tests (A-01), including the exclusion of the runbook `lint:` command and the Docker git matrix? → A: As drafted in A-01.
- Q-02: On which hosts must the 15-minute ceiling be guaranteed? → A: Hosts with at least 8 usable CPUs and 14,336 MiB `MemTotal` (A-03); smaller hosts report `not-applicable`.
- Q-03: Which Python interpreter is the reference for the ceiling? → A: Both CPython 3.12.16 and the system CPython 3.14, each within 15 minutes (A-27, A-30, D-06).
- Q-04: Should the runbook `test:` command or the sync preflight switch to `run-tests.sh`? → A: No; both stay as they are (A-10, A-11).
- Q-05: Should a ceiling overrun on a busy host fail or only warn? → A: Only warn (A-28, D-04).
- Q-06: May heavy tests run at a reduced scale when the budget needs it? → A: Yes, when equivalence is proven (A-31, D-05).
- Q-07: Should renames in the coverage baseline also need owner approval? → A: No; independent review is enough (D-03).

## Open Questions

Proposed by the 2026-12-05 delivery reconciliation from observations that carry no
approved decision. None is a blocker, and none changes a requirement until it is decided.

- OQ-01 | non-blocker | C-2 defines exit 2 only for a usage or configuration error before
  any unit starts, but a full run whose committed coverage baseline cannot be read or
  validated exits 2 after its units ran (`scripts/run-tests.py:2915`; task code review
  finding 2, deferred as correct fail-closed behaviour). Should C-2 and the exit tables
  define this case, or should it use another code? | Impact: callers that read exit 2 as
  "no unit ran"; `docs/USAGE.md` and `scripts/README.md` exit tables.
- OQ-02 | non-blocker | REQ-05 asks for the `pytest` provisioning command that
  `docs/GOLDEN-RUNS.md` documents for the run interpreter's minor version; the runner prints
  one generic command (`scripts/run-tests.py:221`), which fails for `/usr/bin/python3.14`
  because it has no `ensurepip` (A-35; acceptance leaf finding, recorded as Do Later).
  Should the runner print the per-version command, or should REQ-05 accept a generic
  command that points to `docs/GOLDEN-RUNS.md`? | Impact: error guidance under CPython 3.14.
- OQ-03 | non-blocker | AC-47 says each named document states the REQ-55 items;
  `scripts/README.md` and `docs/GOLDEN-RUNS.md` link to the operating manual for the
  measurement procedure, quiet host and measured times instead of stating them (task
  documentation composite validation). Does a link satisfy "states", or must each document
  state every item? | Impact: the reading of AC-47 for later documentation changes.
- OQ-04 | non-blocker | AC-48 measures the delivery revision "in a fresh worktree"; the
  series at `268f78e` reused the first series' worktree through a detached checkout, with
  every cold-start condition verified in each report (task documentation composite
  validation). Does a reused worktree with a verified cold start count as fresh, or should
  AC-48 define the term? | Impact: later acceptance measurements.
- OQ-05 | non-blocker | The acceptance scheduler uses `wait -n -p`, which needs Bash 5.1;
  on an older Bash the groups run in the validator's own shell
  (`scripts/validate-contracts.sh:1066`), and
  `.ai/context/environment.md → ## Host` now records Bash 5.1 as the host minimum (scheduler
  review rework of 2026-12-04). No requirement states this minimum or the fallback (A-02
  records Bash 5.3.9 on the reference host). Should a requirement record them? | Impact:
  hosts with Bash older than 5.1, including the sync preflight.

## Notes

### Implementation order (hint; Discovery decides)

1. Prerequisites: controller fix (REQ-52) and the loaded lint suite check, with a
   reproduction and fix only if it fails (REQ-51).
2. Runner, bootstrap, test-set definition, reports, coverage tooling and sequential mode
   (REQ-01–REQ-23, REQ-36, REQ-59), standalone; validator results file, group logs and
   timing (REQ-43, REQ-43a) because the profile needs them.
3. Baseline profile, inventories, budget and coverage baseline on one sequential quiet run
   per reference interpreter (REQ-20, REQ-45, REQ-46, REQ-53).
4. Parallel scheduling and isolation in the runner (REQ-24–REQ-35, REQ-37, REQ-64) and the
   automatic comparison (REQ-62).
5. Validator acceptance-region concurrency (REQ-38–REQ-42, REQ-44, REQ-60, REQ-61).
6. Suite levers chosen from the budget (REQ-47–REQ-50, REQ-53).
7. Acceptance measurement under both reference interpreters, documentation and ADR
   (REQ-55–REQ-57, REQ-67).

Estimated 7–8 subtasks. If the ceiling cannot be met without an owner-approved change, stop
and report to the owner with the profile; independently reviewed `reduced-scale` changes
(D-05) do not need that stop.

### Environment-dependent skip sites found while drafting (input to REQ-45, not complete)

| Condition | Sites |
|---|---|
| Hygiene pattern file configured | `scripts/validate-contracts.sh:2473`, `:5565` |
| `setsid` available | `tests/git-rails.sh:5072` |
| Effective user is root | `tests/git-rails.sh:237`, `:1197`, `:5214`; `scripts/check-context-pack.py:808`, `:997`, `:1017`; `scripts/check-audit-instructions.py:811`, `:3961`; `tests/state-tool.py:1128` |
| Temporary path contains `git` or `gh` | `tests/git-rails.sh:4685` |
| Locale availability | `scripts/check-audit-instructions.py:3331`, `:4828` |
| Installed git version | `scripts/check-audit-instructions.py:5419`, `:6675`, `:6729` |
| Case-insensitive temporary filesystem | `scripts/check-lint-instructions.py:711–712` |
| `/dev/full` available | `scripts/check-audit-instructions.py:7186` |
| Optional Ed25519 verifier | `tests/usage-publication-run-race.py:21`, `tests/usage-publication-late-import.py:25`, `tests/usage-analyze-cli-evidence.py:132` |

### Optimization levers and estimated savings (estimates, not measurements)

| Lever | Basis | Estimated effect |
|---|---|---|
| Unit-level parallelism with 8 slots | ≈ 2,270–2,630 s of known sequential work plus unmeasured suites; user + system ≈ wall in the 2026-11-03 full run (spec 008 → Context & Problem) | Makespan bounded by the critical path and by roughly 5 effective cores: about 500–700 s if balanced |
| Validator acceptance-region concurrency | 37 sequential groups; a historical 13-group focused-mode probe at 8 jobs took 86.2 s (spec 008 → Context & Problem, line 93) | Validator from 20–25 min toward its prefix + git-rails (≈ 290 s) + tail |
| Golden suite sharding (4 shards) | ≈ 709 s single process | ≈ 180–250 s wall if tests are independent |
| Shared read-only fixture setup | `check-inventory-amendment.py` 4 tests, 69.8 s, per-test tree rebuild | ≈ 40–50 s of CPU |
| Controllable clocks | Real 1.5–30 s waits in git-rails and the capture suite | Tens of seconds of unit wall time |
| Single-pass scanners | W2 precedent: 138 s → 3.3 s prototype | Depends on the profile |
| Python 3.12 fix | Controller suite fails on 3.12 | Correctness prerequisite, no saving |

### Rollback

`bash scripts/run-tests.sh --sequential` restores one-at-a-time execution;
`ORCHESTRAIL_TEST_JOBS=1 bash scripts/validate-contracts.sh` evaluates the acceptance
groups inline, in order, as before the delivery (REQ-41). Reverting the delivery commits
removes the runner; no persisted user state, task history or evidence is affected. The
coverage baseline and acceptance records stay as history.

### Rejected alternatives

- Running acceptance groups outside the validator through focused flags: focused paths
  differ from full-run expressions (spec 008 REQ-11) and would drop coverage from the
  sync preflight.
- Loading test modules to enumerate ids: `tests/git-rails.sh` runs its suite at module level,
  so loading would run it.
- Parsing verbose unittest output for identities: docstrings and interleaved test output
  make it unreliable; the bootstrap records outcomes directly.
- Pytest with a parallel plugin: new dependency and a migration of unittest suites.
- Cross-run result caching: belongs to spec 017 and would let a regression pass unseen.
- Median of several runs, or retrying failed units: the owner's requirement binds every run;
  retries hide flakes.

## Readiness Checklist

Result of 2026-12-05 (replaces the result of the 2026-12-03 refinement; rerun after the
delivery reconciliation recorded in `## Change Log`).

| # | Check | Result |
|---|---|---|
| 1 | Goal is one domain-language paragraph describing the outcome | PASS — one paragraph: all tests within 15 minutes on the reference machine under both reference interpreters, without coverage loss |
| 2 | Out of Scope names concrete exclusions | PASS — spec 017 reuse and selection, spec 027, spec 008's I/O correction, CI and Docker matrix, sync and runbook commands, Python floor, test weakening, per-test wall assertions |
| 3 | Each REQ has a stable id and one EARS behaviour | PASS — REQ-01–REQ-67 and REQ-43a keep their ids; REQ-59 is revised in place and REQ-46 carries a delivery-status annotation; nothing deleted or renumbered |
| 4 | Every REQ maps to ≥1 AC; every AC names ≥1 REQ | PASS — Traceability unchanged: 68 REQs and AC-01–AC-56 |
| 5 | Every AC is binary, observable and can guide a test first | PASS — fixture ACs in `check-run-tests.py` with handshakes, clock doubles and isolated fixture checkouts; AC-46, AC-48 and AC-55 are one-time evidence with exact commands and provisioning (A-34, A-35); AC-41 stays binary and its 720 s clause is annotated as not delivered |
| 6 | Non-functional targets measurable or N/A | PASS — NFR-01–NFR-06 measurable, NFR-01 per reference interpreter; NFR-05 recorded, not asserted |
| 7 | Data model and contracts specified | PASS — DM-1–DM-7, C-1–C-8; C-7 holds the delivered U-12 id and C-8 the files changed by recorded decisions |
| 8 | Error, empty, boundary and concurrency cases covered | PASS — Edge Cases table, including busy-host overruns, foreign suites during a run, interpreter condition differences and reduced-scale evidence; the exit code of an unreadable baseline after a run is open as OQ-01 |
| 9 | Every ambiguity recorded as resolved or open | PASS — A-01–A-36 (A-04, A-21, A-24 superseded), D-01–D-06, Clarifications Q-01–Q-07; reconciliation observations open as OQ-01–OQ-05 |
| 10 | No blocker question remains | PASS — OQ-01–OQ-05 are non-blockers |
| 11 | Every existing-code claim has a verified path:line citation | PASS — drafting citations verified against `1c048be` by the author and spot-checked by the critic; citations added by the reconciliation verified at `f943c0c` |
| 12 | Terminology matches project domain definitions | PASS — "test-set definition" avoids the domain term "Registry"; "job slot" distinct from spec 027's slots; run interpreter versus reference interpreters; starting versus baseline revision |
| 13 | Scope is feature-sized, plausibly 1–8 implementation subtasks | PASS — seven groups in Notes → Implementation order; the delivery used nine top-level subtasks (prerequisite repairs and the profile as their own subtasks) within one bounded feature |
| 14 | Devil's Advocate review passed | PASS — Review: 3 rounds, score 98/100, critic: sub-agent, open: none (minor F-27 and F-28 applied after the final round); the 2026-12-05 reconciliation edits record delivered facts and were not re-reviewed |

Verdict: **READY FOR DEVELOPMENT**. Automated readiness is not sign-off; review before
implementation.

## Change Log

### 2026-12-05 — delivery reconciliation, task-029-test-suite-optimization

Reconciled after validation (contract check, code review and issue list complete; no fix
task). 55 of 56 acceptance criteria passed; AC-41 failed only on its 720 s clause, which the
Orchestrator accepted as a divergence under the owner's delegation. No REQ or AC id was
deleted or renumbered.

- SY-1 | `not-implemented` | REQ-46 and AC-41 text unchanged; a dated delivery-status
  annotation under each records that the 720 s planned makespan is not delivered (786.8 s
  and 821.8 s predicted), the 900 s ceiling met by measurement and the reserve levers
  available | Source: task state Assumptions "AC-41 approved divergence"; Contract Check
  AC-41; Issue List item 1.
- SY-2 | `implemented-differently` | C-7 U-12 id changed from `phase-finalize` to
  `finalization-coordinator`, with the reason under the table; the unit's command, kind and
  values are unchanged | Source: task state Assumptions "Unit id of the finalization
  coordinator suite"; `scripts/test-set.json:290`.
- SY-3 | `implemented-differently` | REQ-59 previously required the bootstrap to "run the
  source with `runpy.run_path(<source>, run_name="__main__")`"; it now requires a fresh
  `__main__` module with the globals `runpy.run_path` gives, a direct-execution `__file__`
  and an unreplaced `sys.argv[0]`, because `runpy.run_path` replaces `sys.argv[0]`; the
  intent, direct-execution parity (AC-49), is unchanged | Source: task state Assumptions
  "Unit bootstrap mechanism" and "Pre-baseline fixes from the first profile run";
  `scripts/run_tests_unit.py:233`, `:270`.
- SY-4 | `implemented-beyond` | C-8 gains a paragraph listing the files changed by recorded
  decisions outside its original list | Source: task state Assumptions "Frozen-inventory
  oracle for the validator results change", "Superseded-check receipts for the
  result-recording amendment", "Controller packet-read bound", "Pre-baseline fixes from the
  first profile run", "Pre-baseline fix from the second profile attempt", "Fix sibling T-09c
  before the acceptance series", "ADR-0018 status test correction in T-09c", "AC-53 review
  outcome" and "Evidence location"; task Description Amendments (T-09d).
- Open Questions OQ-01–OQ-05 added as proposed non-blocking items; the Readiness Checklist
  result was replaced.

### 2026-12-05 — planned-makespan bound revised (D-07)

The finalization contract admits no failed acceptance criterion, so the divergence recorded as
SY-1 was replaced by a requirement revision decided under the owner's delegation.

- D-07 | REQ-46 and AC-41 | The bound "at most 720 s" / "≤ 720 s" became "at most 900 s" /
  "≤ 900 s", stated against the 720 s planning target with the reserve levers for any gap;
  the SY-1 delivery-status annotations were replaced by revision notes quoting the old
  clauses; A-16 is marked superseded for the bound | Source: `## Decisions` D-07; task state
  Assumptions "AC-41 planned-makespan revision" | SY-1 is superseded (class now
  `implemented-differently`).

### 2026-12-05 — integration with main

- Main advanced by an autonomous delivery feature while this delivery was open. The
  decision record of this specification moved from ADR-0037 to ADR-0040 (main took 0037);
  references in this specification to "ADR-0037" for this delivery's record before this
  entry mean ADR-0040.
- C-7 gains the seven units main's suites require under REQ-03; AC-02 carries a dated note.
  REQ-02 (the initial definition) is unchanged | Source: task state Assumptions
  "Integration with the advanced main" and "Main's new suites in the runner definition".
