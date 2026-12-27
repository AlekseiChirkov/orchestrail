# Standalone suite reliability

> **Status on 2026-12-27.** Planned. The required macOS support from
> [031](031-macos-native-host-support.md) and the [042 fixes](completed/042-macos-host-test-failures.md)
> have shipped. Closing this work requires evidence from a Linux reference host (A-05).

## Source

Owner request of 2026-12-25 (language: Russian, translated): specify, without implementing, the
standalone suites that fail on the owner's Mac and the git hook test that fails now and then.

## Context & Problem

The contract validator passes, but standalone suites under `scripts/check-*.py` fail on a clean
`main`. The full-set runner requires Linux (`.ai/context/runbook.md:16-17`), and the suites below
are outside the default validator, so nothing reports these failures. A contributor on macOS
cannot tell them from a regression.

Observed on 2026-12-25 at revision `4ef1c6ba`, on macOS 26.3.2 arm64 with a physical `TMPDIR`
and the host prerequisites from pixi first on `PATH`. Counts are the failures and
errors in each suite's own summary, subtests included.

| Suite | Failures | Causes |
|---|---:|---|
| `check-audit-instructions.py` | 5 | C4 |
| `check-capture-output.py` | 1 | C5 |
| `check-context-pack.py` | 110 | C1 (109), C3 (1) |
| `check-context-tiering.py` | 359 | C1 |
| `check-controller-step.py` | 3 | C1, C2, C3 (one each) |
| `check-delivery-handoffs.py` | 1 | C7 |
| `check-delivery-workflows.py` | 1 | C3 |
| `check-repo-set.py` | 1 | C3 |
| `check-run-tests.py` | 305 | C2 (298), C3 (6), C6 (1) |
| `check-scoped-verification.py` | 1 | C3 |

The other `scripts/check-*.py` suites passed. `check-codegraph-acceptance.py` is a command that
needs arguments, not a suite. The run was sequential on a heavily loaded machine. The failures
of `check-delivery-workflows.py`, `check-scoped-verification.py` and the FIFO test of
`check-context-pack.py` repeated when run alone; the one of `check-delivery-handoffs.py` did not.

Causes:

- **C1 — old system Python.** Most fixtures replace `PATH` with `/usr/bin:/bin`
  (`scripts/check-context-tiering.py:411`, `scripts/check-context-pack.py:123`). On macOS that
  finds Python 3.9.6, below the required 3.11, and the helpers correctly refuse it;
  `/usr/bin/bash` does not exist there. One `check-controller-step.py` fixture instead names
  `/usr/bin/python3` in the first line of its `git` wrapper (`:2903`). There nothing refuses:
  that interpreter writes a cache under the fixture home, and the comparison of the tree fails.
- **C2 — Linux interfaces.** One test finds an open file through `/proc/self/fd`
  (`scripts/check-controller-step.py:1357`), which macOS does not have. Most failures of
  `check-run-tests.py` come from tests that start the Linux-only runner, which refuses the host
  (`scripts/run-tests.py:1614`), read `/proc` (`scripts/check-run-tests.py:3154`) or call
  `os.sched_getaffinity` (`scripts/check-run-tests.py:7979`). The `/proc` read is in a teardown
  guard that many tests share, so it also fails tests whose body works on macOS.
- **C3 — stale expectation.** The test text no longer matches an intended contract change. For
  example, `scripts/check-repo-set.py:634` expects the `/spec-run` invocation without
  `--repair-policy`, which `workflows/spec-run.md:55` has. `scripts/check-delivery-workflows.py:58`
  and `scripts/check-scoped-verification.py:3533` expect sentences that were reworded in
  `rules/contract-git-publication.md:32` and `workflows/spec-run.md:1184`. Six tests share the
  group list at `scripts/check-run-tests.py:8763`, which adds a group that the baseline already
  contains. This cause does not depend on the host.
- **C4 — file system limits.** The host rejects names that are not UTF-8 (errno 92) and paths
  longer than its limit (errno 63), so the fixture cannot be built.
- **C5 — Bash launcher.** `check-capture-output.py` starts the helper with the first `bash` on
  `PATH` (`:65`, `:918`). The one pixi provides is a launcher that crashes on an argument that is
  not UTF-8. The Bash behind it, whose path `$BASH` reports, accepts the same argument.
- **C6 — unregistered suites.** `scripts/check-run-tests.py:788` requires every check script to be
  a unit of `scripts/test-set.json` or an excluded path. It names 13 scripts that are neither:
  `check-composite-branch-model.sh`, `check-composite-run.py`, `check-decomposition.py`,
  `check-effort-policy.py`, `check-repair-episode.py` and the eight `check-testing-*.py` files.
  The all-tests command therefore does not run them on Linux either.
- **C7 — unstable cleanup.** One `check-delivery-handoffs.py` test passed its assertions, then
  removal of its temporary repository failed because `.git/refs` was not empty (errno 66). Five
  reruns passed. The likely cause is detached Git maintenance: `scripts/check-delivery-git.py:21-22`
  and `tests/git-rails.sh:256-259` disable it for this reason, and the fixtures at
  `scripts/check-delivery-handoffs.py:39` and `:1235` do not. The runbook also names global Git
  integrations that write after teardown starts (`.ai/context/runbook.md:66-68`). The cause was
  not observed directly (OQ-01).

Separately, `test_scope_merge_with_deletion_then_pull` in `tests/git-rails.sh` runs inside the
validator. It failed in one full run and passed in another full run and in a rerun of its suite.
The hook allows 3 seconds for GitHub reads (`hooks/git_rails.py:71`) and asks for approval when
the time runs out, which is the safe result. The test starts a stub `gh` process and expects an
answer within that limit. In a copy of the sources with the limit reduced to 0.001 seconds, the
test failed with the same values as in the failed run: `('ask', 'pr-merge')` instead of
`('allow', None)`. This shows that a timeout produces the failure; that machine load caused the
original one is an inference. A failure stops `scripts/sync.sh`, so a deployment has to restart.

## Goal

On a supported macOS host, the standalone suites pass on a clean `main`, so a failure means a
regression. Cases the host cannot run are skipped with a stated reason, stale expectations are
corrected without weakening what the tests protect, and no check script stays outside the test
set unnoticed.

## Scope

- Every suite listed in the table above, and the fixtures they share.
- Registration of the scripts named under C6 in the test-set definition.
- The git hook tests that expect an answer from the stub `gh`.
- A command that runs the standalone suites and reports their state.
- The runbook text about these suites.

## Out of Scope

- Product behavior of the helpers and of the git hook, including its time limits and its
  request for approval after a timeout.
- Running `scripts/run-tests.sh` on macOS; it stays Linux-only by owner decision.
- Adding the standalone suites to the validator or to `scripts/sync.sh`.
- Tests that assert elapsed time or depend on the 2 s Git read limit (`hooks/git_rails.py:70`),
  such as `tests/git-rails.sh:6789` and `scripts/check-codegraph-navigation.py:352`. They can
  still fail on an overloaded machine; no such failure was observed.
- Making the suites faster.
- The shell suites `scripts/check-*.sh`, except their registration under C6; they were not measured.
- Repairing the pixi launchers.

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| Contributor | Runs a suite or the suite command and reads its result |
| Implementer | Changes fixtures, and corrects a stale expectation with its recorded reason |
| Owner | Approves the list of new skips once, before their entries are written; accepts corrected expectations by merging the pull request |

## Terminology

- **Standalone suite**: a file `scripts/check-*.py` that is a unit of `scripts/test-set.json`.
- **Check script**: a file that `is_check_suite` in `scripts/run-tests.py:718` recognizes.
- **Host limitation**: a property of the operating system or file system that makes a fixture
  impossible to build or run, as in specification 042.
- **Platform refusal**: the documented exit 3 with `ERROR: Linux is required` of the all-tests
  runner. It is an owner policy, not a host limitation.
- **Supported interpreter**: a Python 3.11 or later, or a Bash 5.1 or later, that is the real
  executable and not a launcher.
- **Stale expectation**: an assertion that contradicts a contract that was changed on purpose
  and is recorded in a decision, a specification or the history.

## Requirements

- REQ-01: WHEN a fixture starts Python, or starts Bash through `PATH`, THE SYSTEM SHALL start a supported interpreter, also where the fixture names Python by absolute path today.
- REQ-02: WHERE a fixture restricts `PATH` today, THE SYSTEM SHALL add only the supported interpreters to what that `PATH` provides today, through a directory the fixture owns, except in the tests of REQ-03.
- REQ-03: WHEN a test verifies the refusal of a missing or old interpreter, THE SYSTEM SHALL still run that test without a supported interpreter on its `PATH`.
- REQ-04: WHEN a test or a shared teardown guard needs an open file's path or the list of running processes, THE SYSTEM SHALL obtain it in a way that works on Linux and macOS.
- REQ-05: IF the body of a test cannot run because of a host limitation or the platform refusal, THEN THE SYSTEM SHALL skip that test with a reason that names which one, decided by trying the operation and not by the name of the operating system.
- REQ-06: WHEN a stale expectation is corrected, THE SYSTEM SHALL assert the current contract at the same strictness and SHALL record the correction as described under Data Model.
- REQ-07: THE SYSTEM SHALL keep every assertion and case that runs on Linux, except the expectations corrected under REQ-06.
- REQ-08: WHEN a git hook test expects an answer from the stub `gh`, THE SYSTEM SHALL make its result independent of the time the stub process needs to start.
- REQ-09: THE SYSTEM SHALL keep a test that proves the hook asks for approval when a GitHub read exceeds its limit.
- REQ-10: WHEN the suite command runs, THE SYSTEM SHALL run each selected standalone suite with the arguments its test-set unit declares and report the fields under Contracts & Interfaces for each.
- REQ-11: IF a suite fails, cannot start or exceeds its time limit, or, in a run without names, a check script is not registered, THEN THE SYSTEM SHALL name it, continue with the remaining suites and exit 1.
- REQ-12: THE SYSTEM SHALL document in the runbook how to run the suite command and which cases skip for which reason.
- REQ-13: THE SYSTEM SHALL register every check script as a unit of the test-set definition or as an excluded path with a reason.
- REQ-14: WHEN a fixture of `check-delivery-handoffs.py` creates a repository, THE SYSTEM SHALL disable automatic Git maintenance and garbage collection in it and ignore the contributor's global and system Git configuration.
- REQ-15: IF the suite command receives an unknown suite name or option, THEN THE SYSTEM SHALL name it, run nothing and exit 2.
- REQ-16: IF a host prerequisite is missing, THEN THE SYSTEM SHALL name it, run nothing and exit 3.
- REQ-17: THE SYSTEM SHALL leave the repository status unchanged by a run of the suite command.
- REQ-18: WHEN a skip under REQ-05 adds a skip marker to a test, THE SYSTEM SHALL keep the marker visible to the coverage comparison and record an owner-approved entry of kind `skipped` for that test.

## Data Model

No schema changes. The implementer writes two kinds of records:

- **Test-set units** in `scripts/test-set.json`. Each script named under C6 becomes a unit with
  the provisional starting values of specification 029
  ([initial units and starting values](https://github.com/AlekseiChirkov/orchestrail/blob/a02bb4d73adba57c6f5a32ffda676aff1b62d84d/.ai/specs/029-test-suite-optimization.md#L887)) and `provisional: true`; it is added to
  `ADDED_UNITS` (`scripts/check-run-tests.py:170`) and to the starting-value list at `:719`.
  Final values and the coverage baseline need a quiet Linux reference host and are regenerated there by the
  documented procedure; until then the units stay provisional.
- **Correction record**: `docs/analysis/<date>-standalone-suite-corrections.md`, indexed in
  `docs/README.md`. One table row for each corrected expectation: test, old expectation, new
  expectation, and the decision, specification or commit that changed the contract.

The coverage comparison counts skip calls and decorators in each test method
(`scripts/run-tests.py:816-862`) and rejects an increase without an `approved_changes` entry of
kind `skipped`, which only the owner may approve (`scripts/README.md`, "Coverage baseline"). The
skips of REQ-05 stay visible to that count. The implementer prepares one list of all affected
tests with their reasons, the owner approves it once, and the entries cite that approval. The
obligation to review changed test files independently also applies.

## Contracts & Interfaces

New command: `bash scripts/run-standalone-suites.sh [--timeout SECONDS] [suite-file-name ...]`.
It works on Linux and macOS. Without names it runs every standalone suite, one after another,
in the order of the test-set definition. The definition supplies the arguments, including
whether `-I` is used, and the time limit: four times the unit's `timeout_seconds`. The
factor is a watchdog margin, because on the loaded Mac `check-controller-step.py` took 823 s
and `check-repair-episode.py` 677 s against 600 s. `--timeout` replaces the limit for every
suite. The command finds the definition and the suites relative to its own location, so a test
can run a copy in a disposable tree with fixture suites. It resolves `TMPDIR` as the other
entry points do.

Output is one line for each suite, followed by indented skip reasons and the path of the full
log: `<file name> <passed|failed|unavailable|timeout> failures=<n> skipped=<n>`.

- `failures` is the sum of failures and errors in the unittest summary, subtests included.
- For a suite without a unittest summary, such as `check-effort-policy.py`, both numbers are
  `unknown` and the exit status alone decides the result.
- `unavailable` means the process could not be started.
- On timeout the command stops the suite's process group and continues.
- An unregistered check script is reported as `<file name> unregistered`. This check runs only
  when no suite is named, and reads the files in `scripts/`, tracked or not.

| Exit code | Meaning |
|---|---|
| 0 | Every selected suite passed; skips are allowed |
| 1 | A suite failed, could not start or timed out, or a check script is not registered |
| 2 | Unknown suite name or invalid option |
| 3 | A prerequisite listed in `.ai/context/environment.md:83` is missing or too old |

No hook, helper or workflow interface changes.

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Reliability | The hook tests that expect a stub answer give the same result while the stub answers later than the present limit | AC-08 |
| Isolation | A run leaves the repository status unchanged | AC-17 |
| Bounded run | No suite runs longer than its time limit | AC-11 |
| Duration | No target: the sequential run took about 85 minutes on a heavily loaded Mac and was not measured on an idle one | N/A |

## Edge Cases & Failure Modes

| Case | Expected behavior | Requirement |
|---|---|---|
| `python3` or `bash` on `PATH` is a launcher | The fixture uses the executable that the running program itself reports (`sys.executable` with links resolved, `$BASH`) | REQ-01 |
| Python 3.11 or another prerequisite is missing | Exit 3 names it; no suite starts | REQ-16 |
| A probe for a host limitation fails for another reason | The test fails with that error and is not skipped | REQ-05 |
| Only the shared teardown guard needs `/proc` | The guard uses a portable process list; the test runs | REQ-04 |
| A test verifies the platform refusal itself | It runs and passes on macOS | REQ-05 |
| A suite hangs | It is stopped at its limit and reported as `timeout`; the next suite starts | REQ-11 |
| A new check script is added without registration | The command and the completeness test name it | REQ-11, REQ-13 |
| The contract change behind an expectation cannot be found | The test stays red and the finding is reported; the expectation is not changed | REQ-06 |
| The owner does not approve a skip | The test keeps failing on macOS and is reported; the marker is not added; AC-10 stays unmet | REQ-18 |
| A failure fits no listed cause | It is treated as a regression and reported | REQ-11 |
| Two runs at the same time | Each uses its own temporary directory and logs | REQ-17 |

## Acceptance Criteria

- AC-01 (REQ-01, REQ-02): Given a macOS host whose `/usr/bin/python3` is older than 3.11, when the suites affected by C1 run, then no test reports an unsupported interpreter unless that is what it verifies, no fixture starts `/usr/bin/python3`, and a program placed only on the contributor's `PATH` is not found by a fixture that restricts `PATH`; the fixtures' own wrappers, such as the recording `git`, are still used.
- AC-02 (REQ-03): When the tests for a missing and for an old interpreter run on Linux and on macOS, then each observes the refusal and exit code 3.
- AC-03 (REQ-04): When the packet read test runs on Linux and on macOS, then it observes packet reads and enforces its bound on both; and when a fixture leaves a process running, then the teardown guard stops it and fails the test on both.
- AC-04 (REQ-05): Given a host that rejects a name or path length, when the affected test runs, then it is skipped with a reason that names the limitation; given a host that accepts it, the test runs with its original assertions.
- AC-05 (REQ-05): Given a probe that fails for an unrelated reason, when the test runs, then it fails.
- AC-06 (REQ-06): For every corrected expectation, the correction record has a complete row, and the corrected test fails when the contract text it asserts is removed or, for a list, when one expected member is added or removed.
- AC-07 (REQ-07): Given the test identifiers, outcomes and run counts recorded on Linux before and after the change, when they are compared, then none is missing, newly skipped or lower, `--compare-coverage` reports no violation, and every changed assertion has a row in the correction record or only changes how the fixture is built.
- AC-08 (REQ-08): Given a stub `gh` whose start is delayed beyond the hook's GitHub read limit, when the git hook tests that expect its answer run, then they pass.
- AC-09 (REQ-09): Given a GitHub read that exceeds the limit, when the hook decides a pull request merge in a production scope, then it asks for approval with reason `pr-merge`.
- AC-10 (REQ-10): Given a clean `main` on the supported macOS host, when the suite command runs without names, then it exits 0 and prints one result line for every standalone suite.
- AC-11 (REQ-11): Given a disposable tree with, in turn, a failing suite, a suite that cannot start, a suite that exceeds its limit and an unregistered check script, when the command runs, then it names the file with the matching status, still runs a passing suite that follows, leaves no process of the stopped suite, and exits 1.
- AC-12 (REQ-12): When the runbook is read, then it contains the command and every reason for which a test skips on macOS.
- AC-13 (REQ-13): When the completeness test runs on Linux and on macOS, then it reports no violation, and removing any one registration makes it name that script.
- AC-14 (REQ-14): Given a global Git configuration that enables maintenance and a hook, when the fixtures of `check-delivery-handoffs.py` create and use repositories, then the effective settings disable maintenance and garbage collection and the hook does not run.
- AC-15 (REQ-15): Given an unknown suite name and, separately, an unknown option, when the command runs, then it names the value, starts no suite and exits 2.
- AC-16 (REQ-16): Given a `PATH` without a supported Python, when the command runs, then it names the prerequisite, starts no suite and exits 3.
- AC-17 (REQ-17): When the command has run in a clean repository, then the repository status is still clean.
- AC-18 (REQ-05): When `check-run-tests.py` runs on macOS, then its tests of the platform refusal and of usage errors run and pass, and each skipped test names the platform refusal or a host limitation.
- AC-19 (REQ-01): Given a `PATH` whose first `bash` is a launcher that rejects arguments that are not UTF-8, when `test_special_argument_words_reach_child_unchanged` of `check-capture-output.py` runs, then it passes.
- AC-20 (REQ-18): Given the approved list, when the changes are compared with the coverage baseline, then every test with an added skip marker has an entry that cites the owner's approval, and removing one entry makes the comparison report `more-skip-markers` for that test.

## Traceability

| Requirement | Acceptance |
|---|---|
| REQ-01 | AC-01, AC-19 |
| REQ-02 | AC-01 |
| REQ-03 | AC-02 |
| REQ-04 | AC-03 |
| REQ-05 | AC-04, AC-05, AC-18 |
| REQ-06 | AC-06 |
| REQ-07 | AC-07 |
| REQ-08 | AC-08 |
| REQ-09 | AC-09 |
| REQ-10 | AC-10 |
| REQ-11 | AC-11 |
| REQ-12 | AC-12 |
| REQ-13 | AC-13 |
| REQ-14 | AC-14 |
| REQ-15 | AC-15 |
| REQ-16 | AC-16 |
| REQ-17 | AC-17 |
| REQ-18 | AC-20 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Correcting an expectation hides a real regression | A contract loses protection | Medium | REQ-06 requires the source of the change; AC-06 proves the test still detects removal |
| Interpreter failures hide others behind them | More failures appear after the first fix | High | Rerun the inventory after fixing C1 and classify what remains |
| A fixture change alters the Linux results | Loss of coverage | Low | AC-07 compares test identifiers on Linux |
| Newly registered units lengthen the all-tests run beyond its 900 s ceiling | The Linux run reports a ceiling failure | Medium | Measure on the Linux reference host; if exceeded, report it to the owner before excluding a suite |
| Linux evidence is unavailable to an implementer who has only the Mac | AC-02, AC-03, AC-07 and AC-13 stay unproven | Medium | A-05: the work is not reported complete without it |
| A `skipped` entry also lets its test skip on Linux later | Lost Linux coverage goes unreported | Low | REQ-04 keeps the number of entries small; the approved list states that each skip is expected only on hosts with the named limitation |
| Nobody runs the suite command | Failures return | Medium | The runbook names it; making it part of deployment is left to the owner |

## Assumptions

- A-01 | One specification or two | Resolved: one, because both parts concern trust in test results | Source: owner agreement in the request | Reversible: yes
- A-02 | How to make the hook test independent of time | Resolved: change the test, not the hook's limits | Source: the hook's timeout result is safe and is a contract | Reversible: yes
- A-03 | Whether the suite command blocks deployment | Resolved: no | Source: smallest reversible choice; it would lengthen every deployment | Reversible: yes
- A-04 | Whether to raise the hook's limits | Resolved: no | Source: Out of Scope; a longer wait would affect every governed command | Reversible: yes
- A-05 | Where Linux evidence comes from | Resolved: a Linux host is a prerequisite for closing the work; without one, the affected criteria are reported as unverified | Source: `.ai/context/runbook.md:16-17` | Reversible: yes
- A-06 | How the suite command knows suites, arguments and limits | Resolved: from the existing test-set definition, not a second list | Source: `scripts/test-set.json` already declares them | Reversible: yes
- A-07 | Whether the owner accepts each correction separately | Resolved: no, corrected expectations are accepted by merging the pull request; new skips need the approval that REQ-18 describes | Source: ordinary review practice in this repository | Reversible: yes

## Decisions

N/A — no human-resolved design choice beyond the request.

## Clarifications

N/A — autonomous drafting.

## Open Questions

- OQ-01 | non-blocker | Was detached Git maintenance the writer behind C7? Impact: none on the work: REQ-14 applies the precaution that sibling suites already use. If the failure returns afterwards, it is a new finding.

## Notes

- Specification 042 did the same for other suites; its probe-based skips are the pattern for C4.
- Calls of `/bin/bash` by absolute path, as in `check-context-pack.py`, stay: the macOS Bash 3.2
  runs those launchers, and no failure came from them.
- Hint for C1 and C5: build one shared helper that finds the real Python and Bash and creates a
  fixture `bin` directory with links to them, and use it in every affected suite.
- Hint for REQ-08: replace the limit in the loaded hook module, or answer the read in process.
- Rejected: skipping whole suites on macOS, because it removes the signal this work restores.
- Rejected: retrying a failed test, because it hides load-dependent results.

## Readiness Checklist

| # | Result | Reason |
|---|---|---|
| 1 | PASS | One paragraph states the outcome |
| 2 | PASS | Exclusions name concrete files, tests and products |
| 3 | PASS | REQ-01 to REQ-18 have stable ids and one behavior each |
| 4 | PASS | Every requirement and criterion is mapped |
| 5 | PASS | Criteria are binary, unmarked invariants without snapshot patterns |
| 6 | PASS | Targets have a criterion; duration is N/A with its reason |
| 7 | PASS | Records, command, output and exit codes are specified |
| 8 | PASS | Launcher, probe, hang, registration, approval and concurrent cases are covered |
| 9 | PASS | Gaps are recorded as assumptions or OQ-01 |
| 10 | PASS | No blocker question |
| 11 | PASS | Citations were checked by the author and the critic |
| 12 | PASS | Terms are defined and used consistently |
| 13 | PASS | Plausibly six to eight subtasks |
| 14 | PASS | Review: 3 rounds, score 98/100, critic: sub-agent, open: none (F-23 and F-24, both minor, were applied after round 3 without another round) |

Verdict: READY FOR DEVELOPMENT. Automated readiness is not sign-off; review before implementation.
