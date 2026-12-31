# Repository scripts

All executable shell helpers live in this directory. Run project setup helpers from the
target project or umbrella directory. `sync.sh` and setup helpers resolve this repository
root from the parent of `scripts/`, unless `ORCHESTRAIL_HOME` selects another checkout.
`sync.sh --from` takes precedence over `ORCHESTRAIL_HOME`.

| Script | Purpose |
|---|---|
| `gen-docs.py` | Generate references and harness instructions with `--write`, verify with `--check`, or print `--profile NAME`. Specify `--root DIR` for a separate source. |
| `check-gen-docs.py` | Standalone generation, freshness, recovery and ownership acceptance suite. |
| `retro_delivery.py` | Pure validation, expense reconciliation, acceptance decisions, price per accepted result and the coverage report for one delivery, with a consistency check for finished reports. Imported by the delivery report, no command line. |
| `retro_delivery_report.py` | Guarded command for one delivery. `check` verifies a private binding, its evidence and a signed authority before it names the exact runs to load. `publish` verifies them again, reads the loader dataset from standard input and saves a linked immutable report with a summary outside every store. Exit codes: 0 success, 2 rejected input, 3 unknown outcome. |
| `check-delivery-cost.py` | Standalone offline suite for the delivery cost and acceptance report and for the optional assignment and phase signals. |
| `usage_telemetry_outcomes.py` | Pure outcome accounting and comparison, plus an optional in-memory adapter for assignment and phase signals that is disabled without local consent, and a projection of known spend before closure. Imported by other scripts, no command line. |
| `install.sh`, `install.py` | Preview with `--dry-run`, select providers with repeated `--harness NAME`, explicitly back up and replace conflicts with `--adopt`, or restore originals with `--uninstall`. |
| `install_io.py`, `install_transactions.py`, `install_profiles.py` | Descriptor-relative writes, verified backups, journal recovery, and three-way project profile updates. |
| `install-retired.json` | Released hashes eligible for explicit retirement with backup. |
| `deploy-skills.py` | Discover the read-only `deployment-set`, validate stage destinations, and run the separate `project-pass`. |
| `check-install.py` | Offline installer and profile acceptance tests in disposable homes. |
| `sync.sh` | Validate and deploy workflows, rules, and principles to supported coding assistants. |
| `validation-record.py` | Record a passed validation for `sync.sh --reuse-validation` and check that the inputs are unchanged. |
| `setup-new-project.sh` | Initialize one consumer project. Select or upgrade standards with `--profile python-fastapi` and optionally `--adopt`. |
| `setup-umbrella.sh` | Initialize shared context for a multi-repository project. |
| `setup-all-repos.sh` | Initialize service repositories under an umbrella. |
| `link-skills.sh` | Link global Claude skills into a project that has local skills. Run from that project. |
| `log-step.sh` | Append pipeline run and step events to the local log store. |
| `atomic_filesystem.py` | Provide native no-replace publication and archive operations on Linux and macOS. |
| `install-hooks.sh` | Plan, install or uninstall owned user hook entries with the adjacent standard-library Python engine. |
| `run-log-timing.sh` | Analyze only explicit run files with exact millisecond interval and coverage results. |
| `effort-policy.py` | Check owner policy or resolve one worker request offline. See [Worker reasoning effort](../docs/EFFORT-POLICY.md). |
| `check-effort-policy.py` | Run standalone offline acceptance checks with `python3 -I scripts/check-effort-policy.py` in a checkout with local `main`. |
| `validate-contracts.sh` | Check repository-wide workflow contracts. |
| `validate-task.sh` | Validate one task directory passed as an argument. |
| `scripts/decomposition.py` | Check a full plan with `verify` or inspect recorded work with `overhead`. Both commands run offline and leave task files unchanged. See [Plan coverage and observed overhead](../docs/USAGE.md#plan-coverage-and-observed-overhead). |
| `check-decomposition.py` | Run standalone decomposition checks with `python3 -I scripts/check-decomposition.py`. |
| `run-tests.sh` | Run all tests: every unit of `test-set.json` once, in parallel within a 900 s ceiling, with an automatic coverage comparison. See [Test runner](#test-runner). |
| `run-tests.py` | Engine of `run-tests.sh`: definition checks, scheduling, process ownership, ceiling verdict, report and the coverage baseline commands. Python 3.11+ standard library only. |
| `run_tests_unit.py` | Unit bootstrap: runs a unittest unit's source as `__main__`, as direct execution would, and records each test's outcome, for one shard when the unit is sharded. |
| `check-run-tests.py` | Acceptance suite of the test runner, the contract validator's acceptance scheduler and the runner's operating documentation, in temporary fixture checkouts; standalone. |
| `check-inventory-amendment.py` | Acceptance suite of the contract validator's frozen-inventory amendment: runs the inventory oracle in isolated copies to check reviewed replacements, the schema upgrade and bounded contract changes; standalone. |
| `check-knowledge-inventory.py` | Acceptance suite of knowledge inventory resolution in isolated Git repositories: the public identity ledger, recorded task relocations and fallbacks, and rejection of missing, ambiguous or untracked paths; standalone. |
| `measure-context.sh` | Run the read-only instruction meter with the adjacent Python engine. |
| `measure-context.py` | Check instruction loads and budgets, measure or compare workflow closures, and check a baseline-bound obligation map. The optional `coverage` operation checks one coverage input before or after an action, or compares two finished records, and loads `obligation_coverage.py` only then. See [Obligation coverage](../docs/OBLIGATION-COVERAGE.md). The optional operation `evidence query` returns one more section in exact pages and loads `context_query.py` only then. See [Context requests](../docs/CONTEXT-REQUESTS.md). Uses Python 3.11+ and the standard library. |
| `check-context-tiering.py` | Run standalone instruction meter, report, obligation and isolated deployment acceptance tests. |
| `obligation_coverage.py` | Pure validation of a coverage input, the map that gives every expected obligation one live source, role, phase and condition result, and the checks before and after an action. The check before an action requires current reading receipts of the acting role and of all earlier phases, compares task pins and counts transfers. The check after it also requires passing evidence for every role and an independently sealed list. A finished record can be validated, and two of them can be compared against one sealed baseline. A recorded change expands the map with the contracts and restrictions of its interfaces, and from the review phase on each surface of its route needs an obligation or a recorded exclusion. The code and documentation routes have separate results. A publication is a surface of a code change unless it is known that none is required. A surface of a deleted file closes only through a waiver or a condition that is known to be false. A change must name every interface whose contract file it touches, and every interface that an obligation for its surfaces names or whose party lists this obligation. An interface that nobody recorded is a gap. An obligation that is for no surface may name an interface whose parties do not list it. A load may have another condition in each workflow, and a role without a load that a party lists must read it unless every recorded condition is known to be false. The module text lists all limits. It opens no file and needs a source reader and a condition evaluator from its caller. Loaded by the `coverage` operation of `measure-context.py`, no command line of its own. |
| `check-obligation-coverage.py` | Standalone offline suite for the obligation map and its expansion from changes, the checks before and after an action, the finished record, the comparison of two arms and the `coverage` operation with its live reader. It also pins the output of the other operations of the meter. Run it with `python3 -I scripts/check-obligation-coverage.py`. |
| `retro_closure.py` | Prove from retained evidence that one finalization was accepted: an exact finish response, or the finalization receipt of a delivery record, compared with its journal, task state and cleanup archive. Imported by the observer, no command line. The module text lists what a proof does not show. |
| `retro_events.py` | The private registry of one project: one event for each verified finish, with versions, leases, one result per version and effects. Each change replaces one file under one lock. Imported by the observer, no command line. |
| `retro_observer.py` | Explicit pass over a private owner policy that registers verified finishes and shows every gap, with `status`, `check` and the commands for leases, results, effects and the clock. Exit codes: 0 complete or accepted, 1 visible gaps or refused, 2 invalid input, 3 busy or unavailable. See [Finalization events](../docs/FINALIZATION-EVENTS.md). |
| `retro_hint.py` | Optional pointer for the observer. `relay` copies the output of a finish unchanged and then saves it with one hint, `managed` leaves one hint for a delivery. It writes only under a policy that `ORCHESTRAIL_OBSERVER_POLICY` names, for at most one second, and always exits with 0. Uses only the standard library. |
| `check-retro-closure.py` | Standalone offline suite for the proof of an accepted finalization. |
| `check-retro-events.py` | Standalone offline suite for the event registry, its leases and its recovery. |
| `check-retro-sweep.py` | Standalone offline suite for the assignment sweep in `delivery_closure.py`. |
| `check-retro-observer.py` | Standalone offline suite for the observer pass, the hints, the optional workflow steps and the guide. Run it with `python3 -I scripts/check-retro-observer.py`. |
| `retro_triage.py` | Pure depth table of a review, and routing of repeated notices. No command line. |
| `retro_assessment.py` | Pure facts packet, seal, hypothesis and ordered conclusion table of a review. No command line. |
| `retro_trials.py` | Pure trial register with one shared budget, import and check of returned results. No command line. |
| `retro_audit.py` | Pure plan, repeatable draw and report for an audit of low depths. No command line. |
| `retro_summary.py` | Pure linked summary of one complete scope. No command line. |
| `retro_journal.py` | Private chain of immutable review records. No command line. |
| `retro_review.py` | The guarded operations of a review over its journal. No command line. |
| `retro_review_records.py` | Policy, foreign records, folded journal and guards of the operations. No command line. |
| `retro_review_results.py` | Losses, recomputation and decisions of the operations. No command line. |
| `retro-review.py` | Optional private command that runs one operation of a review. It confirms no trial. Exit codes: 0 finished, 1 gap or refusal, 2 invalid input, 3 unknown effect, 4 finished with an escalation. See [the guide](../docs/RETROSPECTIVE-REVIEW.md). |
| `check-retro-triage.py` | Standalone offline suite for the depth table and the notices. |
| `check-retro-assessment.py` | Standalone offline suite for seal, hypothesis and conclusion. |
| `check-retro-trials.py` | Standalone offline suite for the trial register. |
| `check-retro-audit.py` | Standalone offline suite for the audit. |
| `check-retro-summary.py` | Standalone offline suite for the summary. |
| `check-retro-journal.py` | Standalone offline suite for the review journal. |
| `check-retro-review.py` | Standalone offline suite for the guarded operations. |
| `check-retro-review-command.py` | Standalone offline suite for the command, the workflow and the guide of the review. |
| `workflow-economics.py` | Optional private command for one frozen economic plan. `plan` prints its register, `size` finds the sample size, and `evaluate` prints the savings report and saves linked revisions with `--reports`. It confirms only the authority of the plan and can never confirm a saving. Exit codes: 0 finished record, 2 refused input, 3 unknown effect. See [Workflow economics](../docs/WORKFLOW-ECONOMICS.md). |
| `economics_protocol.py` | Pure validation of the frozen plan, its register, its digest and the single repeat of a block. No command line of its own. |
| `economics_ledger.py` | Pure expense ledger of a series, with cost states, nonstarts and late charges. No command line of its own. |
| `economics_statistics.py` | Pure exact estimates of prices and savings, with intervals from draws of whole blocks. No command line of its own. |
| `economics_planning.py` | Pure calibration, sample size, threshold, safeguard limits and break-even of a series. No command line of its own. |
| `economics_decision.py` | Pure verdict about a series, its replications and the reasons against further work. No command line of its own. |
| `economics_view.py` | Pure join of a plan and all its records to one savings report, with a consistency check of finished reports. Loaded by `golden_report.py` only on demand. |
| `check-economics-protocol.py` | Standalone offline suite for the plan, the register and the single repeat of a block. |
| `check-economics-ledger.py` | Standalone offline suite for the expense ledger. |
| `check-economics-statistics.py` | Standalone offline suite for the estimates and intervals. |
| `check-economics-planning.py` | Standalone offline suite for calibration, sample size and safeguard limits. |
| `check-economics-decision.py` | Standalone offline suite for the verdict and the stop reasons. |
| `check-economics-report.py` | Standalone offline suite for the savings report, the private command, its saved revisions and the guide. Run it with `python3 -I scripts/check-economics-report.py`. |
| `context-pack.sh` | Launch the optional Python 3.11+ context engine for `check`, `build`, `packet`, `verify`, `basis`, `boundary` and `reads`. |
| `context-pack.py` | Build verbatim stable packs and immutable role packets, verify content hashes by part, and print design-basis records. The optional commands `boundary` and `reads` load their module only then. See [Context requests](../docs/CONTEXT-REQUESTS.md). Uses the standard library. [Command reference](../docs/USAGE.md#context-packs-and-role-packets) |
| `context_query.py` | Pure decision about one authorized section or range of captured output, with stateless pages. Loaded by the `evidence query` operation of `measure-context.py`, no command line of its own. |
| `context_boundary.py` | Pure check of receipts, handoffs and one optional lookup at a boundary of a task. Loaded by the `boundary` command of `context-pack.py`, no command line of its own. |
| `context_reads.py` | Pure diagnosis of repeated optional reads. Loaded by the `reads` command of `context-pack.py`, no command line of its own. |
| `check-context-query.py` | Standalone offline suite for the query and its live files. It also pins the output of `evidence` and `coverage`. Run it with `python3 -I scripts/check-context-query.py`. |
| `check-context-boundary.py` | Standalone offline suite for the boundary check and its command. It also pins the output of the packet commands. Needs Bash 5.1+. Run it with `python3 -I scripts/check-context-boundary.py`. |
| `check-context-reads.py` | Standalone offline suite for the diagnosis of repeated reads and its command. Run it with `python3 -I scripts/check-context-reads.py`. |
| `recovery.py` | Optional command of `/spec-run` for interrupted work: `pin`, `prepare`, `settle`, `check`, `resume` and `decide`. Works only while `ORCHESTRAIL_VERIFIED_RECOVERY` is `on` and sends no provider request. See [Verified recovery](../docs/VERIFIED-RECOVERY.md). |
| `recovery_decision.py`, `recovery_runtime.py`, `recovery_records.py`, `recovery_resume.py` | Modules without a command line: the record and the one decision, the pin and its measurement, the private journal with guarded checks, and the read-only projection of a resumed task. |
| `recovery_provider_fixture.py` | Provider for offline tests that counts every request and effect. |
| `check-recovery.py`, `check-recovery-decision.py`, `check-recovery-runtime.py`, `check-recovery-records.py`, `check-recovery-provider.py`, `check-recovery-resume.py` | Standalone offline suites of the command with the whole path, and of each part. Run one with `python3 -I -B scripts/check-recovery.py`. |
| `check-context-pack.py` | Run standalone offline packet acceptance and documentation checks in isolated fixtures. Run the repository validator and deployment separately. |
| `controller-step.py` | Read-only checkpoint helper for `version`, `inspect`, `attempt`, `compose`, `render`, `receipt`, `reconcile` and `summary`; Python 3.11+ standard library only. The orchestrator saves immutable records and applies verified effects. [Operating instructions](../docs/USAGE.md#deterministic-checkpoints) |
| `check-controller-step.py` | Run standalone offline checkpoint acceptance checks in disposable repositories and private homes; outside the frozen validator inventory. |
| `capture-output.sh` | Launch the optional Python 3.11+ capture engine for `run`, `read`, `verify` and `limits`; refuses `run` with exit 125 when Python is missing. [Command reference](../docs/USAGE.md#12-bounded-tool-output) |
| `capture-output.py` | Run one check once, store both streams byte for byte under `<git-common-dir>/orchestrail-output/` with an integrity manifest, print a bounded preview ending in an `OUTPUT` reference, and read back or verify exact stored bytes. Refuses git, gh and logging commands; never deletes an artifact. Uses the standard library. |
| `check-capture-output.py` | Run the standalone capture acceptance suite: isolated fixture repositories for capture, faults, parsers, retrieval and git-rails wrapper decisions, plus read-only text contracts of the output rule, workflows and documentation. Run the repository validator and deployment separately. |
| `scoped-verification.py` | Public Python 3.11+ CLI for `version`, `prepare`, `run` and `record`: content-bound check receipts, project opt-in reuse and write-once review records. See [Scoped verification](../docs/USAGE.md#scoped-verification) for configuration, provenance and full-review fallback under `contract-verification`. |
| `check-scoped-verification.py` | Standalone acceptance suite for review preparation, check receipts, record publication, workflow integration and delivery guidance. Run `python3 -I scripts/check-scoped-verification.py`; registered in `test-set.json`, outside the frozen validator inventory. |
| `golden-eval.py` | Build and check offline references, run approved experiments, and evaluate and report results. See the [operating manual](../docs/GOLDEN-RUNS.md). |
| `state-tool.py` | Read and edit one task's subtask-progress section through a structural parser, with a per-task lock, an expected revision and one JSON result per call; optional, Python 3.11+ standard library only. See [the operating manual](../docs/USAGE.md#11-state-tool). |
| `check-spec-draft.sh` | Check the specification-authoring review contract in milliseconds; standalone, outside the validator inventory. |
| `repo-set.py` | Read-only repository-set facts for a multi-repository `/spec-run`: `mode`, per-repository `preflight`, plan `route` (shared order, one stack per repository, cross-repository dependencies) and checkpoint `reconcile`; one JSON result per call; Python 3.9+ standard library only. |
| `check-repo-set.py` | Acceptance suite for `repo-set.py` and the multi-repository instruction contract, against disposable git repositories; standalone, outside the validator inventory. |
| `audit-instructions.py` | Read-only audit tool for rules, workflows and harness adapters: `extract` writes a deterministic inventory of the audited and reader files, their reference edges and candidate findings; `verify` checks the inventory, its hand-written assessment and the audit report and prints one line per violation; `render --write` regenerates the report's generated region. Python 3.11+ standard library only; standalone, outside the validator inventory. |
| `check-audit-instructions.py` | Acceptance suite for `audit-instructions.py`, against disposable fixture roots and git repositories; standalone, outside the validator inventory. |
| `audit-git-matrix/` | `run.sh` runs the `check-audit-instructions.py` suite in one container per git release that the audit tool's git isolation names (git built from its kernel.org source tarball by the `Dockerfile`; the build needs network access and Docker); standalone, outside the validator inventory. |

## Test runner

Run all tests from the source checkout:

```bash
bash scripts/run-tests.sh
```

The launcher needs Linux and Python 3.11 or newer and runs the engine `run-tests.py`. It
starts every unit of `scripts/test-set.json` exactly once and never retries one: the default
contract validator, the offline golden suite in shards, every `scripts/check-*` suite (among
them `scripts/check-inventory-amendment.py` and `scripts/check-knowledge-inventory.py`), the
instruction checker, the instruction meter's `check` and the runner's own suite. Only the
container matrix `audit-git-matrix/run.sh` is excluded. A new `scripts/check-*` suite or
top-level `tests/` file fails the runner's suite until it becomes a unit, an exclusion or a
validator reference. Progress lines, warnings and banners go to stderr; stdout carries one
`[PASS]` or `[FAIL]` line per unit, the last 60 lines of each unit that did not pass,
`COVERAGE` violation lines and a summary naming the absolute path of `report.json`. A run
that did not pass keeps its run directory.

| Option | Effect |
|---|---|
| none | Run the units in parallel: a free job slot starts the waiting unit with the largest expected time whose slots, memory, exclusivity and shared resources fit. |
| `--jobs N` | Job slots from 1 to 64 (larger values count as 64); overrides `ORCHESTRAIL_TEST_JOBS`; default the usable CPUs. A value of 1 selects the sequential fallback; a value above 1 makes the ceiling not applicable. |
| `--sequential` | Sequential fallback: one unit at a time in test-set order, without shards; the validator receives `ORCHESTRAIL_TEST_JOBS=1`. A usage error with `--jobs` above 1. |
| `--only ID[,ID...]` | Run only the named units; no ceiling and no coverage comparison. |
| `--report-dir DIR` | Keep the run directory at DIR, which must not exist or be empty. |
| `--keep` | Keep the temporary run directory after a passing run. |
| `--list` | Print `id kind expected_seconds slots shards` per unit. |
| `--static-inventory` | Print every test method found by parsing the test sources, as JSON, without importing or running them. |
| `--compare-coverage BASELINE REPORT` | Compare a report and the current tree with a coverage baseline. |
| `--write-baseline REPORT OUTPUT` | Write a coverage baseline from a passing full report of the clean `HEAD`; never overwrites OUTPUT. |
| `--previous BASELINE` | With `--write-baseline`: keep the approved changes of BASELINE and refuse to lose its coverage. |

`ORCHESTRAIL_TEST_PYTHON` names the run interpreter, an absolute path; unset, `python3` on
`PATH` is used. It must be Python 3.11 or newer and import `pytest`, which the golden suite
needs; otherwise the run exits 3 and prints a provisioning command. `ORCHESTRAIL_TEST_JOBS`
sets the job slots like `--jobs`. A test run holds a lock per worktree; `--list`,
`--static-inventory` and the coverage commands take none.

| Exit | Meaning |
|---|---|
| 0 | Every unit passed, no coverage violation, verdict other than `exceeded` (`exceeded-busy` included) |
| 1 | At least one unit did not pass (`fail`, `timeout`, `missing-dependency`, `empty`, `error` or `interrupted`) |
| 2 | Usage or definition error before startup, or an automatic coverage comparison error after all units pass |
| 3 | Environment precondition failed: platform, interpreter, `pytest` or a unit source |
| 4 | Every unit passed and coverage holds, verdict `exceeded` |
| 5 | Another test run of this checkout holds the lock |
| 6 | Every unit passed and a coverage violation exists |
| 130, 143 | Interrupted by SIGINT or SIGTERM |

For a full run, a missing baseline means no comparison. If the baseline exists
but the runner cannot read it or compare coverage, it prints `ERROR: coverage not compared`.
Exit 2 then replaces 0 or 4. Interruptions (130 or 143) and failed units (1) take
precedence. A completed comparison that finds a violation yields 6 ahead of 4.
The separate command `--compare-coverage` exits 0
without a violation, 1 with violations and 2 for unreadable or invalid input.

### Ceiling and verdicts

A full parallel run at default jobs on a reference host (at least 8 usable CPUs and
14,336 MiB `MemTotal`) must end within 900 s. The summary's verdict is:

- `within`: at most 810 s.
- `within-margin-warning`: above 810 s and at most 900 s; stderr `CEILING MARGIN: <wall>s of 900s`.
- `exceeded`: above 900 s on a quiet host; stderr `CEILING EXCEEDED: <wall>s > 900s`; exit 4.
- `exceeded-busy`: above 900 s on a busy host; stderr
  `CEILING WARNING: <wall>s > 900s on a busy host`; the exit code is unaffected.
- `not-enforced` (`sequential-fallback`): a `--sequential` run or any run with an effective
  job count of 1 (`--jobs 1`, `ORCHESTRAIL_TEST_JOBS=1` or a host with one usable CPU),
  which runs the units one at a time without shards and prints
  `CEILING NOT ENFORCED: sequential fallback` before the first unit and after the summary.
- `not-applicable`, with the first matching reason of `interrupted`, `partial-selection`,
  `jobs-override` (a `--jobs` or `ORCHESTRAIL_TEST_JOBS` value above 1),
  `host-below-reference` and `suspended`.

The quiet-host conditions, the measurement procedure, the reference interpreters and the
measured times are in the [operating manual](../docs/USAGE.md#run-all-tests).

### Coverage baseline

`scripts/test-coverage-baseline.json` holds every unit, every executed test identity with its
outcome, each validator acceptance group's inner run and skip counts, the static inventory of
test methods with their skip markers, the test conditions and `approved_changes`. A full
uninterrupted run compares coverage when the baseline exists. The runner's suite also fails when
the current baseline loses anything that an earlier committed version recorded.

1. Write a baseline from a sequential full run of a clean `HEAD` in which every unit passed
   and no test condition of `scripts/test-conditions.json` was `unknown`:

   ```bash
   bash scripts/run-tests.sh --sequential --report-dir <run dir>
   bash scripts/run-tests.sh --write-baseline <run dir>/report.json <new baseline> --previous scripts/test-coverage-baseline.json
   ```

   Then replace the committed file with the new baseline in its own commit. With
   `--previous` the command keeps every approved change and refuses with exit 1, naming each
   item, when the new baseline loses a unit, an identity, a group's run count, a pass or a
   skip count or marker without a matching approved change.
2. Compare a report by hand with
   `bash scripts/run-tests.sh --compare-coverage scripts/test-coverage-baseline.json <run dir>/report.json`.
   Each violation prints as `<unit> <identity> <kind>`, the kind being `missing`, `not-pass`,
   `newly-skipped`, `unit-missing`, `fewer-run`, `more-skipped`, `counts-unavailable`,
   `static-missing` or `more-skip-markers`. A test condition whose value differs from the
   baseline's (`unknown` always differs) lets its conditional tests skip, and its groups skip
   at most its `max_extra_skips` more tests.

A test leaves the baseline, skips, runs less or changes identity only through a complete
entry of `approved_changes` (`unit`, `identity`, `kind`, `replacements`, `reason`,
`evidence`, `approved_by`, `approved_on` and `approval_reference`, the URL of the review or
a tracked path holding the review record) with the approver its kind requires:

| Kind | Permits | `approved_by` |
|---|---|---|
| `removed` | a test identity disappears | `owner` |
| `skipped` | a passing test skips | `owner` |
| `count-reduced` | a group runs fewer tests or skips more | `owner` |
| `unit-removed` | a unit leaves the test set or merges into another | `owner` |
| `renamed` | identities replaced by the `replacements`, which must pass | `independent-review` |
| `clock-injected` | a real-time wait replaced by an injected clock; a retained real-time test is among the `replacements` | `independent-review` |
| `reduced-scale` | a smaller workload that a tracked `evidence` file proves still crosses every boundary of the original | `independent-review` or `owner` |

An incomplete entry, a wrong approver or missing evidence makes the comparison exit 2 naming
the entry's index.

**Review obligation.** The comparison cannot see a weakened assertion, a swapped table row
or a smaller workload. Every change that modifies a test file therefore needs an independent
review whose record confirms that no test-data row, `subTest` parameter set or assertion was
deleted or weakened, and that no literal size, count, duration or memory value that
determines a test's work was reduced without an approved change.

## Checkpoint acceptance

From the source checkout, run:

```bash
python3 -I scripts/controller-step.py version
python3 -I scripts/check-controller-step.py
python3 scripts/check-phase-finalize.py
```

The controller suite checks the helper contract, interruption recovery, instruction
boundaries, operating documentation and ignore defaults. The finalization suite also checks
that ignored checkpoint evidence, including empty directories and historical Markdown links,
remains byte-identical in the recovery snapshot and archived task. These standalone checks
complement the repository validator and offline Golden Runs.

No token, cost or time saving of the helper route has been measured; comparisons belong to
the Golden Runs measurement framework.

## Exact run timing

Run `bash scripts/run-log-timing.sh [--] FILE...` from the source checkout, or use
`-h`/`--help`. The small Bash launcher requires Python 3.11 or newer and jq, and
loads the adjacent source-only `run-log-timing.py`. It installs no packages or scripts
into the user's home. Producer writes and hooks keep their existing dependencies.

The helper copies only explicit canonical paths into a private temporary snapshot,
checks unchanged bytes and inventory around this checkout's complete producer lint,
and removes the snapshot afterward. Repeated paths collapse in caller order; distinct
files claiming one run are unavailable. It never discovers a log store or reads active
correlation metadata. Missing dependencies, invalid inputs or unverified checks produce
one versioned unavailable JSON result and exit zero.

Output has `schema_version`, `status`, `coverage`, `runs` and safe `diagnostics`.
Unavailable corpus data uses `runs:null`; an unavailable run uses `metrics:null`.
Coverage counts distinguish exact examined LF lines from inexact known violations.
Run metrics, spans, workers and named steps expose decimal-string milliseconds;
ratios contain exact `numerator_ms` and `denominator_ms` strings. Use Python integers
for arithmetic. Do not convert these totals through jq numeric operations.

Observed coverage unions work and explicit waiting. Gaps are unobserved time;
waiting is never inferred. Exclusive spans subtract every direct child, including
waiting. Invalid dependency components retain raw eligible coverage while disclosing
unavailable exclusive totals; valid disconnected roots remain partial evidence.
Same-actor checkpoint overlap invalidates its additive worker total while preserving
unions and overlap between distinct actors. Span time measures elapsed activity,
never CPU time. Legacy steps remain approximate and receive no synthetic intervals.
See [the retrospective workflow](../workflows/retro.md) for denominators and reporting.

## Post-merge finalization

Public workflow: `/finalization <task-directory|spec-path> [--dry-run]`. Invoke separately
after owner integration; ordinary invocation authorizes mandatory cleanup of proven task
resources. Markdown owns orchestration. Python 3.11+ standard-library helpers are required
for mutation safety; Git mutations remain returned argv for explicit hook-governed commands.
The `phase-finalize.py` header is authoritative for CLI, journal and evidence schemas.

| Helper | Responsibility |
|---|---|
| `phase-finalize.py` | `inspect`, `prepare`, `attempt`, `record`, `render`, `knowledge`, `archive`, `finish`; versioned JSON, locked revision-checked journals, independent outcomes |
| `finalization_evidence.py` | Original full SHAs, independent validation, live origin/integration and repository-bound PR reads; configured/effective transport identity |
| `finalization_attempts.py`, `finalization_outputs.py` | Immutable execution observations/checkpoints, failed-pass invalidation and digest-bound exact outputs; no Git/network reads |
| `finalization_knowledge.py` | Predeclared current-record snapshots, independent exact before/after changes and unchanged-index enforcement; in the worktree of a specification only the rendered content of shared files |
| `finalization_recovery.py` | Self-contained original-object recovery packs, isolated closure verification and immutable digests |
| `finalization_archive.py`, `finalization_support.py` | Stable old-path resolution, snapshots/manifests, no-overwrite archival, mechanical link/pointer relocation, atomic writes |
| `finalization_relocation.py` | Read-only verification of the pinned archival relocation and its original journal identity |
| `finalization_history.py` | Read-only verification of archived earlier phases after the shared specification is completed or archived |
| `check-phase-finalize.py` | Isolated evidence, safety, recovery and archive behavior |
| `check-finalization-worktree.py` | Finalization in the worktree of a specification: plan, version 2 receipts, hook decisions and rendered knowledge |
| `check-delivery-rebuild.py` | Closures of parallel deliveries on a moving base: rebuild, review and rejection, interruption, limit and reserved branches |
| `check-delivery-cleanup.py` | Removal of finished specification worktrees: conditions, evidence archive, scoped records, interruption, owner request and a later phase |
| `delivery_cleanup.py` | Conditions, evidence archive, scoped records and removal of a finished specification worktree |
| `check-finalization-safety.py` | Hook receipts/rails and isolated staged provider parity |
| `check-finalization-workflow.py` | Standalone workflow contracts, failed/recovered commands and checks, SSH aliases, interruption checkpoints and task validation |

Resolve helpers from `ORCHESTRAIL_HOME` or independently verified source provenance,
never a guessed consumer-relative path. No helper merges PRs, initializes project Git,
fetches, checks out, deletes branches, publishes metadata or writes telemetry. Recovery
verification creates disposable isolated object storage only. Optional logging/tools remain
nonblocking unless the project's required verification depends on them.

Finalization reads both two-column contract results and three-column results with separate
evidence. A recorded acceptance criterion ID ties its review row to the full criterion.
Shortened invariant and boundary labels need a unique subject match and a recorded reason.
Fix directory names may resolve to unique short IDs in the plan and progress log, where
review must still be complete. When a PR record includes both a number and a GitHub URL,
both must identify the same PR in the configured repository before the authority read.

Use the bundled helper's `pre-review TARGET --root ROOT --evidence EVIDENCE_JSON`
before promotion. It checks format, inventory and live delivery heads without
authorizing cleanup or requiring a merge.

### Internal command sequence

```text
python3 SOURCE/scripts/phase-finalize.py inspect TARGET --root ROOT [--evidence EXISTING_JSON] [--dry-run]
python3 SOURCE/scripts/phase-finalize.py prepare TARGET --root ROOT --authorize --expected-revision absent
python3 SOURCE/scripts/phase-finalize.py prepare TARGET --root ROOT --authorize --expected-revision ACTUAL_SHA256
python3 SOURCE/scripts/phase-finalize.py attempt TARGET --root ROOT --authorize --expected-revision ACTUAL_SHA256 --evidence ATTEMPT_JSON
python3 SOURCE/scripts/phase-finalize.py record TARGET --root ROOT --authorize --expected-revision ACTUAL_SHA256 --evidence EVIDENCE_JSON
python3 SOURCE/scripts/phase-finalize.py render TARGET --root ROOT --authorize --expected-revision ACTUAL_SHA256 --evidence EVIDENCE_JSON
python3 SOURCE/scripts/phase-finalize.py knowledge TARGET --root ROOT --authorize --expected-revision ACTUAL_SHA256 --evidence EVIDENCE_JSON
python3 SOURCE/scripts/phase-finalize.py archive TARGET --root ROOT --authorize --expected-revision ACTUAL_SHA256 --evidence EVIDENCE_JSON
python3 SOURCE/scripts/phase-finalize.py finish TARGET --root ROOT --authorize --expected-revision ACTUAL_SHA256 --evidence EVIDENCE_JSON
```

Use real paths/argv, not literal placeholders. `recovery-required` from first preparation
means execute the returned exact pack command/stdin/stdout path, then prepare again at the
actual new revision. No deletion receipt exists until immutable pack/closure verification
passes. Preserve existing corrupt/incomplete packs and block; never regenerate over them.
After recording attempts, fresh `record` rechecks facts and refreshes hook receipts before
another mutation. All integration checkout/refresh operations precede cleanup; delete proven
remote refs before local branches, retaining normal local deletion refusal as incomplete.
Follow `rules/contract-git-flow.md → Finalization Git ownership` for the narrowly authorized forms.

### Attempt input and recovery

Evidence JSON adds one `command_attempt` object with exactly `attempt_id`, `operation_id`,
`checkpoint`, `repository`, `argv`, `exit_code`, `stdout`, `stderr`, `observed_at`,
`provenance` and `source_tips`. `operation_id` is a planned action id with exact argv/repository,
or one of the documented check ids (for example `verification`); source tips match the
journal's integration binding. Each actual execution gets a new id. Replaying identical
content is a no-op; conflicting content blocks.
Check working directories may be the physical project root (including an umbrella outside
Git) or an exactly recorded repository; planned Git actions keep their exact bound repository.
`applied` requires exit zero; `blocked` and
`preserved` retain errors/resources. Only fresh postconditions verify Git actions. Caller
exit zero never proves cleanup, coverage or completion.

The supported recorder checks the authorized journal, original snapshots, plan digest,
lock and expected revision without invoking Git/network. It atomically writes only the
journal, so old hook receipts become stale until fresh reconciliation. This permits recording
network failures and failed verification/teardown while observations are unavailable.
Audit/check attempts after current semantic edits may be recorded before independent delta
acceptance, retaining original snapshots/index/scope bindings. This records execution only;
record/archive/finish still enforce current accepted digests, and no new receipts are emitted.
Keep both failed and recovered attempts. A later pass attestation states actual coverage and any
prior-evidence reuse/runtime/dependency limits; it never erases the earlier error.

The journal is `.ai/context/finalization/<stable-id>/journal.json`; it stays in place during
archival. Resume with the same public invocation, including original task/spec paths. Read
an actual journal revision when a write was interrupted; never replay a stale expected hash.

For the recorded review task relocation, `phase-finalize.py inspect TARGET --root ROOT
--relocation-evidence FILE` accepts the corresponding former or current task or specification
path. Supply the journal ID and SHA-256 of independently read journal bytes. Inspection
verifies the archived Git trees, tracked current files and original specification snapshot
before returning `relocation: verified-read-only`. The result carries no lifecycle action
plan or cleanup authorization, and mutating commands refuse the relocation aliases.

Use the helper's `inspect ARCHIVED_TASK --root ROOT --completed-phase-history` subcommand
to verify a completed earlier phase against the current shared specification. Select the
exact archived task directory. Inspection verifies the original snapshots and recovery
bindings, and accepts the tracked final-phase completion header only when the original
requirements remain byte-identical. After the final phase archives the specification, its
completed journal must verify the exact mechanical link changes. The result is read-only
and grants no action authority.

Completed reruns use persisted journal evidence; an old optional evidence file bound to raw
state before the completion marker is stale, and must not be presented as fresh evidence.
Journals bind `remote_identity` to configured fetch/push URLs and expanded effective fetch/push
URLs. Changed bindings or legacy incompatible journals fail closed; no rebinding/migration
command exists. The single exception is a verified rename of the GitHub repository: the origin
changes only in its owner/repository path, and `gh api --hostname github.com repos/<old>` and
the same read of `repos/<new>` return the same repository id with the new name. That proof is
appended to the journal's `remote_rebindings` and revalidated offline on every reconciliation;
the original binding stays unchanged, and hook receipts authorize no deletion under the renamed
origin. SSH alias PR resolution follows GitHub CLI's `ssh -G` translation, then an explicit
canonical `gh repo view` identity check and repo-bound PR read. Reject unsafe host spellings,
`GH_REPO`/`GH_HOST`, other default remotes and mismatched authority identities.
Primary references: [CLI remote resolution](https://github.com/cli/cli/blob/trunk/pkg/cmd/factory/remote_resolver.go),
[SSH translation](https://github.com/cli/go-gh/blob/trunk/pkg/ssh/ssh.go),
[repo view](https://cli.github.com/manual/gh_repo_view).

Only current pointers and journaled mechanical links relocate; snapshots, original Git/TDD
fields, requirements/history and unfinished scope remain intact. Audit actual archived paths,
manifests, state and references after movement and refresh source-bound audit evidence before
finish. Deployment remains unverified without dated revision/environment proof; required
proof blocks closure. Respect repository tracking policy; untracked umbrella state stays local.

### Focused checks and staged synchronization

Run the three standalone acceptance suites sequentially with the supported system Python.
`sync.sh` requires all three suites after the broad validator and then runs the instruction
meter's `check`. For an isolated provider export use:

```bash
bash scripts/sync.sh --from /absolute/source --stage /absolute/new-empty-destination
```

Staging writes only provider artifacts under the destination: no live HOME configuration,
project refresh, hook installation or consumer deployment. Missing/failing required checks
block staging. Validate generated parity in fixtures; do not infer live installation from it.

### Current-record bindings and bounded evidence

Before semantic edits, pass `knowledge_inventory:[{path,kind}]` to preparation. Existing
current Markdown records only are eligible, at root or recorded-repository scope: current
architecture/state/domain/runbook/environment/integrations and the spec scope index;
`progress`, `adr-index` and top-level `guidance` use their documented kinds. `roadmap`
supports `.ai/roadmap.md` or `.ai/memory/roadmap.md`; `delivery-notes` supports existing
`.ai/context/<scope>-delivery.md` records with one safe filename component. Unsupported
relevant layouts block closure explicitly. Original bytes are immutable snapshots.
Finish all integration checkout/refresh operations and record
postconditions to establish the clean index baseline before editing. The independent
knowledge attestation supplies exact `file_changes:[{path,before_sha256,after_sha256}]`.
Only those exact inventoried after bytes enter the dirty-file predicate. Every inventoried
current file, including unchanged ignored/untracked files, retains its bound digest; only
exact journaled archive-pointer changes are allowed. A later independent change needs strictly
newer dated evidence and retains all prior deltas. The clean index binds raw bytes, canonical
entries and integration HEAD. Normal fresh reconciliation may retain metadata-only refreshes
or descendant integration advances only with exact verified checkout and stage-zero entries
equal to HEAD; original baselines/history remain preserved. Offline attempts require the old
exact baseline until that reconciliation. Staged/unmerged/unowned/rewound index generations,
unrelated/product/config/executable edits, task/spec bodies, historical ADR bodies and
unlisted paths block. Progress is append-only. ADR index status pointers may reconcile;
unresolved semantic decision changes need their own authority and block this phase.
For a clean owner commit changing both integration source and inventoried knowledge, internal
`knowledge` independently observes the clean descendant generation before validating the
exact original-before/current-after attestation against its actual tips. Index/source and
semantic bindings persist atomically only after every proof succeeds.
Verification `reuse.validated_tips` contains original validated task-branch tips. Checks from
this same invocation retained after metadata-only archival preserve their actual timestamps,
commands and source coverage; they need no prior-Validation reuse object.

Outputs above 64 KiB become typed `{path,sha256,bytes,encoding:'utf-8'}` references to exact
immutable files under journal-dir/outputs; smaller strings stay inline. Replay normalizes
identically, including prior errors. Verify artifacts at every reconciliation/audit; never
truncate. Interrupted unreferenced artifacts remain preserved. Every authoritative journal
write refuses more than 1 MiB before replacing the previous revision. A newly recorded
verification/knowledge/audit/deployment check invalidates that kind's older pass until a
strictly newer valid source-bound attestation recovers it.

Canonical `## Final Verification` narrative needs matching dated independent successful
command evidence, task/raw-state hash, current integration tips and coverage; it needs no
hidden prose marker or existing journal. Legacy final PASS records remain supported.
The workflow discovers deployment/migration obligations from actual acceptance criteria,
including legacy prose; an absent structured marker cannot downgrade required delivery.
No requirement edit or deployment permission is inferred.

The hook's receipt scan is bounded to 64 files. Report excess files as a recoverable blocker
with exact identities/paths; the owner can archive obsolete receipt files while retaining
stable journals and recovery evidence. Never discard unrelated evidence or bypass the bound.

## Specification delivery evidence

`delivery_state.py` binds a local input and verifies the exact draft handoff.
Its versioned records and live lease stay under the Git common directory.
`delivery_git.py` consumes the existing readiness result and exact promoted PR
observations to verify candidate trees and merge receipts. `delivery_closure.py`
binds the Finalization result to its persisted journal and verifies the complete
closure delta. `delivery_controller.py` records accepted stage boundaries.

Start `python3 -B scripts/delivery-session.py --root <project> --spec <path>
--base <branch> --origin <URL> --target-tip <full-sha> --repository-id <id>`
with persistent stdin. Provide `--resume` when continuing an existing binding.
The first response identifies the bound stage. Each following input line is a
JSON object with an `action` and the named evidence fields below. The response
has `ok` and either `result` or `error`. The process shares the compatibility gate and holds its checkout and specification locks until stdin closes or the process exits.

| Action | Evidence fields |
|---|---|
| `status`, `begin-draft`, `begin-development`, `begin-finalization`, `verify-staged-closure` | None |
| `accept-draft`, `accept-finalization` | `report` from the child workflow |
| `accept-ready-stack` | `task`, `readiness`, `pulls` |
| `next-merge`, `begin-closure` | `target_tip` |
| `begin-merge` | `target_tip`, `verified_tree` |
| `begin-publication`, `reconcile-publication`, `plan-closure` | `pull`, `target_tip` |
| `confirm-unapplied` | saved `intent`, fresh `pull` and `target_tip`, provider-confirmed `provider_outcome` of `transient-no-effect` |
| `reserve-closure-branch` | `branch`, `target_tip` |
| `accept-closure-commit` | `branch`, `head` |

`Checkpoints.begin_publication` verifies the freshly observed PR and target and
persists the pending effect before returning a synchronous CLI request and the
equivalent GitHub connector arguments. `Checkpoints.reconcile_publication` accepts
one authoritative effect and retains the pending operation when verification
fails. The fixture suites use disposable repositories and controlled provider
results.

## Sequential composite checks

For a `per-composite` stack, use the optional read-only helper with Python 3.11+
and the journal, repository, task and plan paths selected by the root. Substitute
the actual composite and child identifiers for the final two arguments.

```sh
python3 scripts/composite_run.py journal-path --kind composite --repo D --task T
python3 scripts/composite_run.py validate --journal J
python3 scripts/composite_run.py reconcile --journal J --repo D --task T
python3 scripts/composite_run.py post-merge-commands --plan P --journal J --composite ID --child ID
```

Inspect the returned JSON before resuming. Only use `--owner-recovery E` with
verified owner evidence. The root runs selected checks and records outcomes.
If the helper is unavailable, perform the same checks manually under Step 4
of [the workflow](../workflows/spec-run.md). Stop on unverifiable evidence.
Existing `per-leaf` runs keep their original stack.

Run `bash scripts/check-composite-branch-model.sh` for contract checks and
`python3 -IB scripts/check-composite-run.py` for offline history and recovery tests.

To reproduce the tracked golden variant, use a disposable checkout with pytest.
From `tests/golden/cases/composite/reference/spec-run/tracked/`, copy `case.json`
over the composite case metadata, `history.json` over the parent history and
`state.md` over the task state in the parent overlay. Copy both documents from
`tests/expected/composite/spec-run/tracked/` into their parent directory in that
checkout. Run the offline reference commands from the operating manual linked
in the `golden-eval.py` table row above with
`--case composite --workflow spec-run`. The original checkout exercises the
legacy history with the same product changes.

## Sequential repair

Run `python3 -I scripts/check-repair-episode.py` for the isolated offline suite. The read-only helper prints one JSON line. Supply absolute work and task paths, the live harness and either the checked policy path or explicit absence. Check exit status and ok before acting.

```text
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" version
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" check-policy --policy FILE [--harness claude|codex]
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" status   --work W --task T --leaf L [--policy FILE | --no-policy] --harness H
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" status   --work W --task T --leaf L --recovery-only
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" pending --task T
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" recover-bookkeeping --work W --task T --leaf L
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" finalize --work W --task T --episode E
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" next-action --work W --task T --leaf L --event EVENT.json
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" open     --work W --task T --leaf L --review R [--policy FILE | --no-policy]
                      [--initial-verdict FILE]
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" classify --work W --task T --episode E --review R --draft D
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" reserve  --work W --task T --episode E --slot local|escalated --harness H
                      [--policy FILE | --no-policy] --model MODEL.json [--local-model LOCAL.json]
                      [--effort DECISION.json] [--context-answers A.json] [--packet-digest D]
                      [--task-contract-hash H]
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" dispatch --work W --task T --attempt A [--worker-ref ID]
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" check    --work W --task T --attempt A --stage red|green
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" outcome  --work W --task T --attempt A [--worker reported|blocked|lost|provider-stopped]
                      [--blocker CODE] [--review R | --recheck-unrecorded] [--policy FILE | --no-policy] --harness H
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" cancel   --work W --task T --attempt A --reason spawn-refused|provider-limit|owner-confirmed-undispatched|permission-denied
python3 -I "$ORCHESTRAIL_HOME/scripts/repair-episode.py" close    --work W --task T --episode E [--terminal CODE --detail CODE]
```

### Admission and restart

Only the sequential Orchestrator writes receipts, commits or advances state. Before choosing a leaf inspect all task evidence with `pending`, including reviewed leaves. Route unresolved `composite_stops` to the existing integration stop first. Multiple pending leaves stop with `repair-state`. For one pending leaf use its recorded repository. Inactive policy with unfinished, invalid or unavailable evidence stops with `repair-recovery-required` without mutation or dispatch. For tasks without evidence retain ordinary preflight. Dry runs probe only version and applicable policy validation.

Keep every preflight and ownership gate. Only a single repository tracking task files can use the following cleanliness exception. Before mutations run `recover-bookkeeping` read-only against the pinned leaf and candidate. After authorization repeat the proof, verify branch, worktree and HEAD, and apply only the remaining `pending_writes` in order. Match the before digest before replacing, verify after, skip a matching completed transition. Never move HEAD or clean unrelated changes. Dirty product files and unprovable state fail ordinary preflight. In multi-repository mode require every repository clean. Reconcile a prospective check and any prepared opening before asking `status`. A finalized dirty transition can finish its bookkeeping once without reopening work.

For each `next-action` use canonical JSON with schema_version 1, action, attempt_id (prospective for prepare-implementer, null only for inactive-resume), permission (allowed, denied or unknown), ownership (not-started, live, ended or unknown), delivery (not-sent, acknowledged, unknown or null when irrelevant), worker_ref (matched identity or null). Require positive harness evidence for each observation. Honor stop and wait without effects. Record authorizes only the missing acknowledgement. Permit at prepare authorizes only preparation. Repeat the armed gate immediately before the exact external action. Never poll or replace an uncertain worker. Recover-dispatch can restore a missing dispatch only on a matching positive acknowledgement. Use normal owner authorization throughout.

### Tracked handoff precedence

During active tracked repair these instructions override the ordinary packet notes, receipt, effort and batch writes. Preserve normal capability, resolution, guard, publication and review checks. Before dispatch durably save the exact packet outcome and ancillary effort audit copies in the private recovery directory under `<git-dir>/orchestrail-review-recovery/`, outside the scanned `repairs/` tree. Bind the candidate, role, attempt or prospective episode, and digests in the private evidence. Return worker read receipts and expansions separately for the same storage. Reconcile those records before retrying. The keyed Implementer decision and rejection lines follow the journal procedure below immediately. They cannot be deferred or supplied by a private copy alone. Never insert extra notes or audit sections into a journaled preimage or postimage. Append deferred entries once through the ordinary authorized writer only after the tracked transaction is fully reconciled and no recovery proof still needs those bytes.

Override the combined validation batch at initial dispatch. Run only the check step. The tracked verdict notes contain just the exact verification marker. Keep findings in the original report and published review. After initial DONE apply check-result and persist retirement before starting the ordinary proposal and close steps. A repair recheck instead uses the accepted finalization gates below.

### Durable evidence

Under the task's private `repairs/` directory save canonical sorted compact UTF-8 JSON with one trailing LF. Hash exact bytes as `sha256:<lowercase hex>`. Create parents and use `checkpoint_save TMP FINAL no`. Accept saved or byte-identical duplicate before the corresponding line only. On conflict or link failure stop with repair-save-failed. Keep evidence and orphan records. Never reuse their numbers. Append exact helper lines under the protected Repair Episodes heading, creating it after the last existing section when first needed.

Save classification, reservation and outcome record objects to `classifications/E.C<n>.json`, `contracts/A.json` and `outcomes/A.json` respectively. E is the episode ID and A the attempt ID. For missing context pass a list of finding, question, answer and source objects in `context/A.json`, replaceable only before reservation. For effort use an immutable temporary resolver envelope outside the numbered directory with schema_version 1, exact request, decision and key. On successful reservation save those same bytes to `effort/A.json` before the contract. Record requested and resolved identities with unknown actual model. Preserve existing decision bindings.

For tracked files journal each replacement first in `bookkeeping/L/N.json` with positive contiguous sequence per leaf L. Store schema_version 1, leaf_id, episode_id, attempt_id (null before reservation), branch, head, worktree_id (digest of physical worktree path bytes), task-relative path, source, before_sha256, after_sha256 and after_base64 (padded standard base64 of exact replacement bytes). Verify the authorized source reproduces the after bytes from the exact before bytes. During an authorized live stage apply only that checked change. Recovery always requires the separate clean-tree proof.

| Source kind | Fields in addition to kind |
|---|---|
| check-init | commit, the exact current implementation commit entry if it is the sole verified pending append, otherwise null |
| opening | verdict, the bound initial verdict object, and output, the exact open response |
| classified, reserved, dispatched, cancelled, outcome, closed, finalized | output, the exact successful helper response for that line. Obtain closed from close even when a preceding result previews it. |
| effort-decision | prospective (next attempt ID), envelope (exact keyed request and decision), envelope_sha256 (digest of canonical envelope bytes). The outer attempt_id remains null. |
| effort-rejected | key and contract_sha256 of the currently reserved attempt, with the outer attempt_id set to that attempt |
| plan-done | phase (`reserved` or `recheck`), contract_sha256 and commit (null after reservation, exact pending HEAD entry before recheck). Change only the bound leaf Status cell from blocked to done before saving the attempt or preparing the independent check. |
| worker-red, worker-green | worker_ref, contract_sha256, check (whole successful stage response), leaf_delta and sent_sha256 |
| green-no-fix | commit (current test HEAD) and sent_sha256, only for coverage-only continuation with no recorded red notes and no fix |
| check-result, propose, close, reviewed, composite, composite-description, composite-fixes, composite-plan | result_sha256 of the bound phase response |

### Tracked effort and reservation

After prepare-implementer permits admission, use the next Implementer key for this leaf. Save the pre-reservation effort-decision intent with the exact resolver envelope. Create `## Effort Decisions` at the end of the task state if absent. Append only the canonical decision line, preserving all earlier rows and audit suffixes. Reconcile that write before passing the same bytes to reserve. Preserve a stop decision and stop without reserving. On success save the original envelope in `effort/A.json`, save the contract, then journal reserved against the exact decision postimage. Never substitute another request yielding similar output or drop the effort argument on resume.

Only a confirmed refusal of a requested effort parameter before worker creation authorizes effort-rejected. Append the one matching rejection line, preserve its binding and cancel with spawn-refused. Never reuse that reservation or key. A permitted retry requires fresh preparation for the next attempt. Keep the same harness and model. Set session parameter to absent with null parameter_name and values. Preserve a distinct prior baseline_resolved as retry_floor and recheck minima, policy and escalation. An unknown response requires dispatch reconciliation.

When plan-done changed a tracked plan after reservation, include that exact verified plan change with the first authorized worker commit. Verify its previous and committed bytes against the journal on recovery. A different status change or sibling edit invalidates the proof.

### Implementer checkpoints

Save dispatch only after a positive start acknowledgement. On RED run check first and verify the same worker and contract. The red leaf_delta has only notes, an ordered list of one reproduction note per finding. On GREEN use notes, last_action and target_files as in the repair workflow. Include red observations before green only when no RED report preceded it. Keep target paths unique in original, new tests, stage_paths order. Join appended notes with semicolon and space. No stage violation permits a commit. For a clean stage commit only its stage_paths plus separately authorized bookkeeping, record the full SHA and subject in the leaf, and never mix Git with another step's writes. A sole nothing-to-stage on GREEN skips the fix commit. A passing coverage addition still needs independent recheck after its test commit.

After committing RED check permission, then save `continuations/A.intent.json` with schema_version 1, attempt_id, worker_ref and test_commit. Require continue-red permission for that exact live waiting worker. Send once. After acknowledged delivery save `continuations/A.sent.json` with schema_version 1 and intent_sha256. Bind its file digest as sent_sha256 only for continued GREEN, otherwise use null. Restore a missing sent receipt only from positive delivery evidence. Unknown delivery stops. Denial preserves the commit and checkpoint.

For a failed stage use outcome with worker reported. Use blocked with its blocker code, lost for confirmed end without response, or provider-stopped for a confirmed provider limit. Never recheck a worker still able to write. On recovery preserve foreign commits or untracked leftovers and stop. A confirmed lost worker with qualifying commits still requires independent recheck. With no commit and unchanged tree record loss. A clean GREEN with no commits reports no change.

### Validator checkpoints and close

Use `validation/A.phase.N.intent.json` and dispatch, result and applied siblings in place of intent. Start each phase at 1. Reuse a proven unlaunched intent. Never duplicate a started check. Replacement proposal or close requires confirmed termination, reconciliation and the next sequence. All envelopes carry schema_version 1.

- Intent binds attempt_id, phase (check, propose or close), seq, branch, worktree_id, head and review (`#<seq> sha256:<hex>` of the answered review or accepted recheck).
- Immediately after acknowledgement save dispatch with intent_sha256 and worker_ref. Require the matching original terminal response and confirmed end before saving result with dispatch_sha256, review, leaf_delta, proposal and close. Keep irrelevant fields null. A marker or independent review file alone cannot reconstruct a result.
- For initial tracked validation use prospective E in filenames and episode_id instead of attempt_id. Intent review is null. After the ordinary guard journal check-init before any checks. Set validation in-progress, include verification check pending on rerun and clear only an existing verification check blocker. Never double-initialize. Use the same initialization after the recheck intent and guard before spawn-check.
- For initial NEEDS WORK with published review, pass schema_version 1, leaf_id, branch, worktree_id, head, review, verdict_delta (exact leaf_delta), validator_ref (result digest) and initialization_sha256 (initializer file digest) to open. Journal the failure, verification notes and opening line together against the exact initialized state. Otherwise apply check-result and save the prospective check's retired sibling with result_sha256 and applied_sha256 (terminal state after digest). DONE proceeds normally. A blocker or unusable review keeps the existing stop. Only a newly authorized rerun can advance the retired sequence.
- For recheck provide only ordinary independent inputs, frozen tests, candidate diff and answered review. Exclude Implementer reports, reasoning, transcript and model overrides. Apply check-result before outcome. Supply the immutable review when published. Preserve blocked verification evidence. A confirmed end without record or blocker uses `--recheck-unrecorded`. Never recursively retry.
- After acceptance apply the proposal result and canonical completion marker before preparing close. For no proposals return an empty list. Otherwise return one section-append operation with section `## Improvement Proposals (<leaf>)` and lines grouped under Do Now, Do Later and Optional third-level headings, using None for empty groups. The leaf delta contains last_action and, for nonempty deferred groups, notes with one exact summary per group in order, for example `Do Later: Expand examples.; Optional: Document alternatives.`. Journal the append, mirrored summaries and marker in one propose replacement. Verify all effects on resume before close. Bind the same accepted review. Close returns the completed leaf delta and a close object with reviewed_delta mapping the leaf to reviewed, plus composite or null. Apply close then reviewed once.
- A full composite return contains id, integration-validation, rollup, blocker, notes, children, description, plan_status, fixes and issues. For a failed integration whose recorded parent block lacks children, the compact return contains only `id` and `"integration-validation": "failed"` and requires `composite-stop`. Preserve existing membership checks against projected closed leaf and unchanged siblings. Apply composite state and any approved issues, then verified fix descriptions (id, title, description, sha256), parent description, sibling blocks and plan through their respective effects. Keep normal approval gates. Never repeat integration on resume.
- After verifying effects save the close applied sibling with result_sha256, task_state_sha256, plan_sha256, release (ready or composite-stop) and composite_id (the parent ID when present). Without a parent, the result uses `"composite": null` inside `close`, and the applied receipt uses `"composite_id": "none"` and `"release": "ready"`. Require finalize to validate the exact result against current files. Append its line before release. Preserve composite-stop until the existing composite route resolves it.


## Installer interruption tests

Use only in disposable homes. `ORCHESTRAIL_INSTALL_TEST_FAULT` stops a transaction
at `before-mark:N`, `after-write:N`, `after-hooks`, `after-manifest`, `after-fragment:N`
or `before-profile-record`. `ORCHESTRAIL_INSTALL_TEST_PAUSE=before-write:N:PATH`
waits up to 30 seconds for PATH before rechecking a target.
`ORCHESTRAIL_INSTALL_TEST_FOREIGN_UID=PATH` adds an ownership conflict.
None grants replacement authority. Run `python3 -I scripts/check-install.py`.
