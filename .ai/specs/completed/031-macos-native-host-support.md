# macOS Native Host Support

## Source

Owner request, 2026-12-08 (original in Russian, faithful English translation): "Write a new
spec that adds full macOS support and fixes the bug." It followed a failed `scripts/sync.sh`
run on the maintainer's macOS host (macOS 26.3.2, Darwin 25.3; Bash 5.3, Git 2.56.1 and
Python 3.13 from pixi; `/usr/bin/python3` is 3.9, `/usr/bin/git` is Apple Git 2.50.1). Session
evidence from four full validator runs:

| Run | Environment | Passed | Failed |
|---|---|---|---|
| 1 | Default shell environment | 720 | 182 |
| 2 | Physical `TMPDIR` with a trailing slash | 887 | 15 |
| 3 | Run 2 plus GNU coreutils first on `PATH` | 898 | 4 |
| 4 | Physical `TMPDIR` without a trailing slash, GNU coreutils first | 901 | 1 |

The "bug" is the run-4 failure: a race between the Git-rails fixtures and Git's detached
automatic maintenance.

## Context & Problem

- `scripts/sync.sh:62` runs `scripts/validate-contracts.sh` and refuses to deploy on any
  failure, so every macOS portability defect in the validator blocks deployment.
- `scripts/deploy-skills.py:1049-1050` rejects a registry line whose `os.path.realpath`
  differs from the line. Fixtures create projects under
  `mktemp -d "${TMPDIR:-/tmp}/…"` (for example `scripts/validate-contracts.sh:1459` and
  `:1791`). On macOS `TMPDIR` is `/var/folders/…/T/` and `/var` is a symbolic link to
  `/private/var`, so every fixture registry line is non-canonical (167 failures in run 1).
  A trailing slash in `TMPDIR` produces `T//name` and fails the same check (run 3).
- The current workaround is documented, not enforced: `docs/USAGE.md:263-268`,
  `.ai/context/environment.md:75-80` and `.ai/context/runbook.md:14-15` ask macOS users to
  put GNU coreutils and Bash 5 ahead of the system tools and to export a physical `TMPDIR`.
- macOS 26 system tools already provide `date +%s%N` (verified: `/bin/date +%s%N` prints 19
  digits), `/bin/realpath`, `/sbin/sha256sum` and `/usr/bin/truncate`. They do not provide
  `timeout`, `setsid` or `nproc`, and BSD `stat` rejects `-c`.
- Shipped runtime defect: `hooks/log-step-hook.sh:304` sizes the transcript with GNU
  `stat -c %s`. On the stock tools it fails, `transcript_skill` returns 1 and the hook emits
  `warn transcript-evidence` (`hooks/log-step-hook.sh:435`), losing step/skill attribution.
  The clocks at `hooks/log-step-hook.sh:35` and `scripts/log-step.sh:397` (`date … +%s%N`) work
  on macOS 26. `scripts/log-step.sh:261` requires `truncate`, which macOS 26 has.
- Hooks are started as `"command": "bash"` (`harness/claude/hooks.json:7`), so the harness
  process `PATH` decides which Bash runs them, and the hook requires `jq` and `flock`.
- Validator defects on macOS:
  - `scripts/validate-contracts.sh:5503` runs `tr -d '\000'` under the caller's locale; BSD
    `tr` fails with "Illegal byte sequence" on non-UTF-8 bytes in a UTF-8 locale.
  - `scripts/validate-contracts.sh:3376`, `:3414`, `:3461` and `:3656` run a bare
    `timeout 2 bash …/log-step.sh`; macOS has no `timeout`.
  - Test fixtures use GNU `stat -c %a` at `scripts/validate-contracts.sh:4780` and
    `tests/hook-timing.sh:614`, and `sha256sum` at `scripts/validate-contracts.sh:3410-3462`.
  - `scripts/validate-contracts.sh:743` calls `nproc`, falling back to `getconf` on failure;
    the fallback already works on macOS.
- The acceptance scheduler's cleanup helper `acceptance_stop_owned`
  (`scripts/validate-contracts.sh:814`) builds its process table from `/proc` (`:837`) and
  identifies workers by reading `/proc/<pid>/environ` (`:851`). macOS has no `/proc`: the helper
  raises `FileNotFoundError`, its callers swallow the error (`|| :`), and worker processes are
  never stopped. The interrupt sweep (`:902`) and the final sweep (`:1038`) rely only on the
  environment marker, so even a `/proc`-free table would own nothing there.
- `read_result_uptime_ms` (`scripts/validate-contracts.sh:598-600`) reads `/proc/uptime`;
  on macOS it fails and worker durations are recorded as 0.
- When the four runs above were recorded, the fixture Git environment in `tests/git-rails.sh`
  gave fixture Git an isolated environment (`HOME`, `XDG_CONFIG_HOME`, `GIT_CONFIG_NOSYSTEM`)
  but did not turn off automatic maintenance. Git 2.56 runs detached maintenance after fixture
  commits, and `snapshot` (`tests/git-rails.sh:62`) saw `.git/objects/maintenance.lock` appear
  and disappear: `FileNotFoundError` in `lstat` (run 4) or changed directory mtimes (run 3). It
  failed in both runs where it was reached.
- Since then, on main (2026-12-08), the fixture Git environment (`tests/git-rails.sh:138-147`)
  passes `maintenance.auto=false` and `gc.auto=0` through `GIT_CONFIG_COUNT`
  (`tests/git-rails.sh:144-147`). Every fixture Git call in the file uses that environment
  (`tests/git-rails.sh:158`, `:844`, `:2243`, `:2373`, `:2896`, `:3199`).
  `FixtureGitMaintenance` (`tests/git-rails.sh:840-853`) pins both settings and pins that the
  hook's whitelisted environment (`tests/git-rails.sh:154-155`) and the fixture `HOME` carry
  neither. REQ-11 and AC-12 are therefore already met; AC-13's repeated macOS runs have not been
  recorded.
- Coverage: `scripts/run-tests.py:1146-1152` relaxes skips for conditions from
  `scripts/test-conditions.json` whose value differs from the baseline host. Conditions that differ
  on macOS include `setsid-available`, `unshare-user-network-namespace`,
  `temporary-filesystem-case-insensitive`, `dev-full-present` and `unnamed-temporary-files`;
  the exact set is whatever the host reports.
- ADR-0037 already provides native macOS filesystem operations for publication and
  archival; this specification covers the remaining host dependencies.

Consequence: on a stock macOS host `scripts/sync.sh` cannot deploy, the runtime hook loses
step attribution, and the validator can leave orphaned worker processes.

## Goal

Make macOS 26 or later a first-class host. The validator,
`scripts/sync.sh`, `scripts/setup-new-project.sh` and the shipped hooks pass and behave the same
as on Linux when `PATH` holds a short list of named prerequisites (Bash 5.1+, Python 3.11+, Git,
`jq`, `flock`) ahead of the macOS system tools, with no GNU coreutils. Fix the Git-rails
fixture race so the suite is deterministic on current Git versions. `scripts/run-tests.sh` stays
a Linux-only runner and reports that requirement on macOS (amended 2026-12-09, D-05).

## Scope

- Removing GNU coreutils as a requirement from the shipped runtime (hooks and `scripts/*.sh`)
  and from the validator and its tests.
- Canonicalizing the temporary directory at the validator, test-runner and sync entry points.
- A portable process table, worker tracking and duration clock for the acceptance scheduler.
- A shared Python timeout helper for validator fixtures.
- Turning off Git automatic maintenance in the Git-rails fixture Git environment (already on
  main; this specification adds only the AC-13 repetition evidence on macOS).
- A static portability guard for shipped runtime shell code.
- Updating the macOS host documentation and recording the host baseline in an ADR.

## Out of Scope

- macOS versions before 26; Bash before 5.1; Python before 3.11; the macOS system Python 3.9
  and `/bin/bash` 3.2.
- Replacing `flock` or `jq`; both remain named prerequisites.
- Making tests portable that skip through any condition already defined in
  `scripts/test-conditions.json`; adding new conditions or `max_extra_skips`.
- Windows, other BSDs, and non-APFS filesystems on macOS (ADR-0037 still applies).
- A CI service or hosted macOS runners.
- Changing `scripts/deploy-skills.py`'s canonical registry check; it stays strict.
- Harness hook runtimes other than the shared `hooks/` scripts.
- `scripts/audit-git-matrix/Dockerfile`, which runs in a Linux container.

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| Maintainer on macOS | Runs the validator and `scripts/sync.sh`; `scripts/run-tests.sh` reports that it requires Linux (D-05) |
| Consumer on macOS | Runs `scripts/setup-new-project.sh`; the harness runs the shipped hooks |
| Harness process | Runs `hooks/*.sh` with `bash` resolved from its own `PATH` |
| Acceptance scheduler | Starts, waits for and stops validator worker processes |

## Terminology

| Term | Definition |
|---|---|
| Prerequisite directory | One directory holding only links to `bash` (5.1+), `python3` (3.11+), `git`, `jq` and `flock`; it holds no GNU coreutils, `gawk`, GNU `sed` or GNU `timeout` |
| Stock macOS PATH | The prerequisite directory first, then `/usr/bin:/bin:/usr/sbin:/sbin`, and nothing else |
| Physical temporary directory | `TMPDIR` (or `/tmp` when `TMPDIR` is unset or empty) resolved with all symbolic links removed, without a trailing or doubled slash |
| Portability scope | Shell files `hooks/*.sh` and `scripts/*.sh`, excluding `scripts/validate-contracts.sh` (test code) |
| Banned form | A command, at command position, that macOS 26 system tools lack or interpret differently: `stat -c`/`stat --format`, `timeout`, `setsid`, `nproc`, `find … -printf`, `sed -i` not immediately followed by a suffix in the same word (so `sed -i`, `sed -i ''`, `sed -i -e …` and `sed --in-place` are banned and only an attached `sed -i.<ext>` is allowed), `date -d` |
| Command position | The first word of a simple command: at line start or after `;`, `&`, `|`, `&&`, `||`, `(`, `{`, `$(` or a backquote, including inside double quotes; skipping leading `VAR=value` assignments, `!`, and the wrappers `env` (with its options and assignments), `command`, `exec`, `nice`, `nohup` and `xargs` (with their options). Text inside single quotes, in a comment, or in a here-document body is not at command position |
| Allow marker | A trailing comment `# portability: allow <reason>` on the same line, exempting that line |
| Worker | A validator acceptance group process started by `acceptance_start_worker` (`scripts/validate-contracts.sh:909`), its process group and its descendants |

## Requirements

- **REQ-01** WHEN `scripts/validate-contracts.sh`, `scripts/run-tests.sh` or `scripts/sync.sh`
  starts, THE SYSTEM SHALL replace `TMPDIR` with the physical temporary directory and export it
  before any fixture or child process is created; `scripts/sync.sh --stage` SHALL create its stage
  state directory (today a fixed `/tmp/orchestrail-stage.XXXXXX`, `scripts/sync.sh:81`) under that
  `TMPDIR`.
- **REQ-02** IF the temporary directory does not exist, cannot be resolved or is not a writable
  directory, THEN THE SYSTEM SHALL print `ERROR: TMPDIR is not a usable directory: <value>` to
  stderr before running any check, and exit 2 from `scripts/validate-contracts.sh`, 3 from
  `scripts/run-tests.sh` and 1 from `scripts/sync.sh`.
- **REQ-03** WHILE running under the stock macOS PATH, THE SYSTEM SHALL complete
  `scripts/validate-contracts.sh` with `Failed: 0`, `scripts/sync.sh --stage` with exit 0, and
  `scripts/setup-new-project.sh` for a new Git project with exit 0.
- **REQ-04** WHILE the harness runs `hooks/log-step-hook.sh` under the stock macOS PATH, THE SYSTEM
  SHALL extract transcript skill evidence without emitting `transcript-evidence`, using a file
  size source that macOS 26 provides.
- **REQ-05** THE SYSTEM SHALL contain no banned form in the portability scope, except on a line
  carrying an allow marker.
- **REQ-06** WHEN the validator runs, THE SYSTEM SHALL fail the check
  `PORTABILITY: no GNU-only command in shipped shell code` and print `<file>:<line>: <form>` for
  every banned form in the portability scope that lacks an allow marker. The check runs the new
  portability checker (Contracts & Interfaces) with the repository root.
- **REQ-07** THE SYSTEM SHALL run the byte-oriented filters of the validator's identity scan
  (`tr`, `grep -a`) under `LC_ALL=C`.
- **REQ-08** WHERE `/proc` is unavailable, THE SYSTEM SHALL build the acceptance cleanup's process
  table from `ps -A -o pid=,ppid=,pgid=,stat=,lstart=`, treat a process as ended when the first
  character of `stat` is `Z`, key ownership caching by `(pid, lstart)`, and identify worker-marked
  processes from `ps -E -ww -A -o pid=,command=` output with the same matching as the Linux helper (`scripts/validate-contracts.sh:822`, `:855`): an
  exact token `ORCHESTRAIL_ACCEPTANCE_WORKER=<marker>` followed by a space or the line end, or, when
  `<marker>` ends with `/`, that token followed by any characters up to the next space or the line end.
- **REQ-09** WHEN acceptance cleanup ends a worker, THE SYSTEM SHALL leave no live process in that
  worker's process group or among its descendants, sending TERM and then KILL after the existing
  2 s grace (`scripts/validate-contracts.sh:824`).
- **REQ-10** IF the cleanup helper cannot build a process table, THEN THE SYSTEM SHALL print exactly
  one line `WARNING: acceptance cleanup unavailable: <reason>` to stderr and no traceback.
- **REQ-11** THE SYSTEM SHALL run every fixture Git command in `tests/git-rails.sh` that writes to a
  fixture repository with `maintenance.auto=false` and `gc.auto=0`, so that no background Git
  process writes to a repository between snapshots.
- **REQ-12** THE SYSTEM SHALL state in `docs/USAGE.md` and `.ai/context/environment.md` that macOS
  26 or later is supported with Bash 5.1+, Python 3.11+, Git, `jq` and `flock` on `PATH` ahead of
  the system tools, that the harness process `PATH` must contain them for hooks, and that neither
  GNU coreutils nor a manual `TMPDIR` export is required.
- **REQ-13** WHILE running on Linux, THE SYSTEM SHALL keep every existing check result unchanged.
- **REQ-14** WHILE running under the stock macOS PATH, WHEN `scripts/run-tests.sh` starts, THE SYSTEM
  SHALL exit 3 with `ERROR: Linux is required` before running any test, and SHALL leave
  `scripts/test-conditions.json` unchanged. (Amended 2026-12-09 by owner decision D-05; it previously
  required a passing coverage verdict on macOS.)
- **REQ-15** THE SYSTEM SHALL run every shell invocation of a time-bound command in
  `scripts/validate-contracts.sh` (currently `:3376`, `:3414`, `:3461`, `:3656`) through one shared
  Python helper, `scripts/run-with-timeout.py`, that starts the child in a new session, sends
  `SIGKILL` to the child's process group and exits 124 when the bound expires, and otherwise exits
  with the child's status.
- **REQ-16** WHEN the acceptance scheduler starts a worker, THE SYSTEM SHALL record the worker's pid,
  process group and the start identity of its group leader (the `starttime` field of
  `/proc/<pid>/stat` where `/proc` exists, otherwise `ps` `lstart`), and pass every recorded group
  with its start identity to the interrupt sweep and the final sweep; the cleanup helper SHALL own
  a recorded group only while its leader is absent or the live leader's start identity equals the
  recorded one.
- **REQ-17** WHERE `/proc/uptime` is unavailable, THE SYSTEM SHALL have `read_result_uptime_ms`
  (`scripts/validate-contracts.sh:598-609`) set `RESULT_UPTIME_MS` in milliseconds from Bash's
  `$EPOCHREALTIME`, so that every caller (timing enablement `:613`, per-check `time_ms` `:664`,
  worker start and finish `:919`, `:921`, replay adjustment `:942`) reads one clock in one run.

## Data Model

N/A — no persisted entity, registry format or log schema changes. The registry format checked
at `scripts/deploy-skills.py:1049-1050` and the run-log fields written by
`hooks/log-step-hook.sh` and `scripts/log-step.sh` are unchanged. The scheduler's recorded
worker set with its group start identities (REQ-16) lives only in the validator process.

## Contracts & Interfaces

| Interface | Change |
|---|---|
| `scripts/validate-contracts.sh` | Canonicalizes `TMPDIR` (REQ-01); exits 2 with the REQ-02 message when it is unusable; new check named in REQ-06 |
| `scripts/run-tests.sh` | Canonicalizes `TMPDIR`; exits 3 (environment precondition, `scripts/run-tests.sh:3-4`) with the REQ-02 message |
| `scripts/sync.sh` | Canonicalizes `TMPDIR`; exits 1 with the REQ-02 message |
| `scripts/run-with-timeout.py` (new, validator test support) | `python3 -I scripts/run-with-timeout.py <seconds> <argv…>`; `<seconds>` a positive decimal number; child started in a new session; on expiry `SIGKILL` to the child's process group and exit 124; exit 2 on a malformed bound or missing argv; otherwise the child's status (128+N for a child killed by signal N); stdin/stdout/stderr pass through. Not deployed by `scripts/sync.sh`; validator source-guard and runtime-oracle pins are updated as in Risks |
| `scripts/portability-scan.py` (new, validator check; deliberately not named `check-*`, so the test-set completeness rule at `scripts/run-tests.py:728-748` does not require a `scripts/test-set.json` unit or exclusion for it, and the validator remains its only caller) | `python3 -I scripts/portability-scan.py --root <dir>`; scans `<dir>/hooks/*.sh` and `<dir>/scripts/*.sh` except `<dir>/scripts/validate-contracts.sh`; prints `<relative file>:<line>: <form>` per finding to stdout; exit 0 with no finding, 1 with findings, 2 on a usage error or unreadable root. Not deployed by `scripts/sync.sh` |
| Acceptance cleanup arguments | `acceptance_stop_owned <marker> [<group>:<start identity>…]`; a bare `<group>` (current form) stays accepted and owns the group without a leader check |
| Acceptance cleanup stderr | REQ-10 warning line; no traceback |
| `hooks/log-step-hook.sh`, `scripts/log-step.sh` | Inputs, outputs and exit codes unchanged on both hosts |
| Git-rails fixture Git environment | Carries the two REQ-11 settings; the hook's whitelisted environment (`tests/git-rails.sh:154-155`) is unchanged |

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Suite duration on macOS | Not applicable since D-05: `scripts/run-tests.sh` is Linux-only; the validator on macOS stays within its existing run time | Timed validator run on the maintainer's macOS host |
| Hook overhead | No additional process per hook event compared with `stat -c` | Code review of the size helper |
| Determinism | `test_git_rails_acceptance` passes 5 consecutive runs on macOS with Git ≥ 2.47 | Repeated run log |

## Edge Cases & Failure Modes

| Case | Expected behaviour | REQ |
|---|---|---|
| `TMPDIR` unset or empty | `/tmp` resolved (`/private/tmp` on macOS) | REQ-01 |
| `TMPDIR` with trailing slash or `//` | Resolved without trailing or doubled slashes | REQ-01 |
| `TMPDIR` missing, unresolvable or read-only | REQ-02 message and per-entry exit code; no checks run | REQ-02 |
| `TMPDIR` path contains spaces | Quoted throughout; fixture paths still canonical | REQ-01 |
| GNU coreutils also on `PATH` ahead of system tools | Same results | REQ-03, REQ-13 |
| Banned word inside a quoted string, comment or test data | Not reported (not at command position) | REQ-06 |
| Banned form that must stay (for example a detected-tool branch) | Line carries an allow marker | REQ-05 |
| Binary file with invalid UTF-8 under a UTF-8 locale | Identity scan reads it without error | REQ-07 |
| macOS `stat` values such as `Ss+`, `R+`, `Z` | Only the first character decides liveness | REQ-08 |
| PID reused between table builds | Distinct `lstart` gives a new cache key; reuse within the same second is not distinguished (accepted: the cache only avoids re-reading markers) | REQ-08 |
| Worker child moved to a new session or group, then reparented to launchd | Owned through the inherited environment marker read with `ps -E` | REQ-08, REQ-09 |
| Marker value contains a space | Token match on the full `NAME=value` followed by a space or line end | REQ-08 |
| Sweep marker `<run dir>/` (interrupt and final sweeps) | Prefix match owns every `<run dir>/<index>` worker | REQ-08, REQ-16 |
| A process whose argv (not environment) names the marker, such as a `grep` for it | May be matched and stopped; accepted, because only processes of the validator run name a run-specific marker under its private temporary directory | REQ-08 |
| `ps` missing or failing | REQ-10 warning; the run continues | REQ-10 |
| A recorded group id reused by an unrelated process after the worker's group ended | The new leader's start identity differs; the group is not owned and nothing is signalled | REQ-16, REQ-13 |
| Group id reused by a new leader started within the same second as the recorded `lstart` (macOS) | Not distinguished; accepted, because reuse needs the pid space to wrap to that exact id within one second while the original group has no members | REQ-16 |
| Worker exits before its leader start identity can be read | Its group is not recorded; its descendants are still owned through the environment marker (REQ-08) | REQ-16 |
| Recorded group whose leader exited but members remain | The id cannot be reused while the group has members; the group is owned | REQ-16 |
| `ORCHESTRAIL_TEST_TIMINGS` unset or not `1` | Timing stays disabled on both hosts, as today | REQ-17 |
| Stage state directory of `scripts/sync.sh --stage` | Created under the canonical `TMPDIR`, so staged `XDG_*` paths are physical | REQ-01 |
| Timed child exceeds its bound | Process group killed, exit 124 | REQ-15 |
| Git older than 2.47 (no detached maintenance) | Settings are accepted and harmless | REQ-11 |
| A user's global Git config enables maintenance | Fixture `HOME` isolation plus the explicit settings override it | REQ-11 |

## Acceptance Criteria

Every macOS run below logs `bash --version`, `python3 --version` and `git --version` as resolved on
the stock macOS PATH.

- **AC-01** (REQ-01) Given macOS and the default `TMPDIR` (an existing `/var/folders/…/T/` path), when
  the validator starts, then a fixture registry line written under it begins with `/private/var/` and
  contains no `//`.
- **AC-02** (REQ-01) Given `TMPDIR` unset, when `scripts/sync.sh --stage <empty dir>` runs, then its
  validation children see `TMPDIR` equal to the resolved `/tmp`, and the staged `XDG_CONFIG_HOME`
  begins with that resolved path.
- **AC-03** (REQ-02) Given `TMPDIR=/nonexistent`, when each of the three entry points starts, then it
  prints the REQ-02 message, prints no `[PASS]` or `[FAIL]` line, and exits 2, 3 and 1 respectively;
  the same holds for an existing directory with mode `0555`.
- **AC-04** (REQ-03) Given the stock macOS PATH and the default `TMPDIR`, when
  `bash scripts/validate-contracts.sh` runs on macOS 26, then the summary reports `Failed: 0`.
- **AC-05** (REQ-03) Given the stock macOS PATH, when `bash scripts/sync.sh --stage <empty dir>` runs on
  macOS 26, then it exits 0.
- **AC-06** (REQ-04) Given the stock macOS PATH and a transcript fixture containing a skill dispatch,
  when `hooks/log-step-hook.sh` processes the event, then the recorded skill equals the fixture's skill
  and stderr does not contain `transcript-evidence`.
- **AC-07** (REQ-06) Given a temporary root whose `hooks/fixture.sh` contains each banned form at
  command position on its own line, plus `x="$(stat -c %s f)"`, `env -u X nproc`,
  `a | timeout 5 b` and `sed -i '' s/a/b/ f`, when `scripts/portability-scan.py --root <that root>`
  runs, then it exits 1 and prints one `hooks/fixture.sh:<line>: <form>` per line.
- **AC-08** (REQ-05, REQ-06) Given the repository after the change, when the check runs with the
  repository root, then it exits 0; and given a temporary root whose `scripts/fixture.sh` holds only
  `echo 'timeout 5 git add -A'`, a comment `# uses stat -c on Linux`, `sed -i.bak s/a/b/ f` and
  `nproc # portability: allow detected`, when the check runs with that root, then it exits 0.
- **AC-09** (REQ-07) Given `LC_ALL=en_US.UTF-8` and a scanned file containing byte `0xFF`, when the
  identity scan runs, then it does not print `Identity scan failed`.
- **AC-10** (REQ-08, REQ-09) Given macOS and a worker that started a sleeping child and grandchild, when
  the scheduler ends the worker, then within 10 s no process of that worker's group or descendants is
  alive.
- **AC-11** (REQ-10) Given a host where `/proc` is absent and `ps` is not on `PATH`, when cleanup runs,
  then stderr contains exactly one `WARNING: acceptance cleanup unavailable:` line and no `Traceback`.
- **AC-12** (REQ-11) Given the Git-rails fixture Git environment, when `git config --get maintenance.auto`
  and `git config --get gc.auto` run in a fixture repository, then they print `false` and `0`.
- **AC-13** (REQ-11) Given macOS with Git ≥ 2.47, when `test_git_rails_acceptance` runs 5 times in a row,
  then all 5 runs pass.
- **AC-14** (REQ-12) Given `docs/USAGE.md` and `.ai/context/environment.md`, when read, then both name
  macOS 26 or later, list Bash 5.1+, Python 3.11+, Git, `jq` and `flock`, state the harness `PATH`
  requirement, and neither requires GNU coreutils or a manual physical `TMPDIR`.
- **AC-15** (REQ-13) Given a Linux host, when the full validator runs before and after the change, then
  the set of `[PASS]` names after is a superset of the set before, and `Failed: 0` holds after.
- **AC-16** (REQ-14) Given the stock macOS PATH, when `bash scripts/run-tests.sh` runs on macOS 26, then
  it exits 3 and prints `ERROR: Linux is required` before any test, and `scripts/test-conditions.json`
  is unchanged. (Amended 2026-12-09, D-05.)
- **AC-17** (REQ-15) Given the timeout helper, when it runs `sleep 5` with bound 1, then it exits 124
  within 3 s and no `sleep` from that run is alive; when it runs `sh -c 'exit 7'` with bound 5, then it
  exits 7; when the bound is `0` or `x`, then it exits 2.
- **AC-18** (REQ-08, REQ-16) Given macOS and a worker whose child calls `os.setsid()` and sleeps 60 s,
  when the worker ends and the scheduler's final sweep runs with the `<run dir>/` marker, then within
  10 s that child, whose marker is `<run dir>/<index>`, is not alive;
  and given a worker interrupted with INT, then the interrupt sweep leaves no process of any recorded
  worker group alive; and given a recorded `<group>:<start identity>` whose live leader has a
  different start identity, when cleanup runs, then that process is not signalled.
- **AC-19** (REQ-17) Given macOS and `ORCHESTRAIL_TEST_TIMINGS=1`, when an acceptance group that sleeps
  1 s finishes, then its recorded worker duration is at least 900 ms, and a check that sleeps 1 s
  reports `time_ms` of at least 900.
- **AC-20** (REQ-03) Given the stock macOS PATH and isolated `HOME`, `XDG_CONFIG_HOME` and
  `XDG_STATE_HOME`, when `scripts/setup-new-project.sh` initializes a new Git project, then it exits 0
  and the project's rule skill links resolve.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01, AC-02 |
| REQ-02 | AC-03 |
| REQ-03 | AC-04, AC-05, AC-20 |
| REQ-04 | AC-06 |
| REQ-05 | AC-08 |
| REQ-06 | AC-07, AC-08 |
| REQ-07 | AC-09 |
| REQ-08 | AC-10, AC-18 |
| REQ-09 | AC-10 |
| REQ-10 | AC-11 |
| REQ-11 | AC-12, AC-13 |
| REQ-12 | AC-14 |
| REQ-13 | AC-15 |
| REQ-14 | AC-16 |
| REQ-15 | AC-17 |
| REQ-16 | AC-18 |
| REQ-17 | AC-19 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Portable replacements change run-log values on Linux | Run-log drift | Low | AC-15 Linux regression |
| macOS acceptance is verified only on the maintainer's host (no CI) | Regressions reappear unnoticed | Medium | REQ-06 static guard on every host; ADR records the verified baseline |
| A future macOS release changes a system tool | macOS breakage | Low | Baseline pinned to macOS 26 in the ADR |
| Pinned digests (validator runtime oracle, source guard, coverage baseline) change with the edits | Unrelated check failures | High | Re-pin in the same change with reviewed diffs |

## Assumptions

- A-01 | Meaning of "full macOS support" | Resolved: drop the GNU coreutils dependency in runtime and tests | Source: owner answer 2026-12-08 | Reversible: yes
- A-02 | TMPDIR handling | Resolved: canonicalize at the three entry points | Source: owner answer 2026-12-08 | Reversible: yes
- A-03 | Cleanup on macOS | Resolved: `ps`-based table with process-group ownership; the environment marker is read with `ps -E` (verified on macOS 26.3 for a `setsid` child of the same user) | Source: owner answer 2026-12-08 | Reversible: yes
- A-04 | Git race fix | Resolved: disable maintenance and auto gc for fixture Git only | Source: owner answer 2026-12-08 | Reversible: yes
- A-05 | `flock` and `jq` stay prerequisites | Resolved: keep both | Source: `.ai/context/environment.md:75`; smallest change | Reversible: yes
- A-06 | Minimum Bash stays 5.1 | Resolved: keep it | Source: `.ai/context/environment.md:76-77` (`wait -n -p`) | Reversible: yes
- A-07 | Minimum macOS version | Resolved: macOS 26 or later | Source: owner answer 2026-12-08 | Reversible: yes
- A-08 | GNU `timeout` replacement | Resolved: shared Python helper | Source: owner answer 2026-12-08 | Reversible: yes
- A-09 | Final sweep on macOS | Resolved: track every started worker's pid and group | Source: owner answer 2026-12-08 | Reversible: yes
- A-10 | Coverage skips on macOS | Resolved: accept skips relaxed by existing conditions | Source: owner answer 2026-12-08 | Reversible: yes
- A-11 | Exit codes for an unusable `TMPDIR` | Resolved: follow each entry point's existing convention (2, 3, 1) | Source: `scripts/run-tests.sh:3-4`, `scripts/sync.sh:62-65`, `scripts/validate-contracts.sh` configuration errors exit 2 | Reversible: yes
- A-12 | Guard scope | Resolved: shipped runtime shell only; test portability is enforced by the macOS validator run (AC-04; AC-16 since D-05 covers only the runner's Linux requirement) | Source: best practice; avoids false positives on classifier data in `tests/git-rails.sh` and `tests/hook-install.sh` | Reversible: yes
- A-13 | REQ-11 delivered before development | Resolved: keep REQ-11, AC-12 and AC-13 unchanged as
  binding behavior; treat REQ-11 and AC-12 as met by the existing fixture settings and tests, and
  plan no implementation subtask for them; AC-13 is verified by the macOS acceptance runs | Source:
  `tests/git-rails.sh:144-147`, `:840-853`; `.ai/memory/state.md` → `## Done` (Claude capability
  declaration, 2026-12-08) | Reversible: yes

## Decisions

- D-01 | Drop the GNU coreutils dependency instead of a preflight-only check | Overrides: the macOS coreutils prerequisite in `docs/USAGE.md:263-268` and `.ai/context/environment.md:76-77` | Rationale: the harness `PATH` must already hold the five prerequisites for hooks; one fewer tool set to install and order | Follow-up: ADR recording the macOS 26 host baseline, superseding only the coreutils part of current guidance
- D-02 | Canonicalize `TMPDIR` at entry rather than per fixture or by preflight | Overrides: runbook note `.ai/context/runbook.md:14-15` | Rationale: one fix point, no manual step | Follow-up: update the runbook note
- D-03 | Keep `deploy-skills.py`'s strict registry check | Overrides: none | Rationale: the check is correct; the fixtures were wrong | Follow-up: none
- D-04 | Support macOS 26 or later only | Overrides: none | Rationale: the only verified host; its tools provide `%N`, `realpath`, `sha256sum`, `truncate` | Follow-up: record in the ADR
- D-05 | Keep `scripts/run-tests.sh` Linux-only; on macOS it exits 3 with `ERROR: Linux is required` instead of crashing | Overrides: REQ-14 and AC-16 as written on 2026-12-08 (passing coverage verdict on macOS) | Rationale: the runner engine relies on `/proc`, `CLOCK_BOOTTIME` and a child subreaper by design; its suites pin a Linux `PATH`; the validator, sync and setup remain verified on macOS | Source: owner decision 2026-12-09 during validation | Follow-up: documentation states the Linux requirement

Rejected alternatives: preflight-only coreutils detection (keeps an extra install and ordering
step); per-fixture canonicalization (about 18 shell call sites plus Python tests to keep
consistent); skipping cleanup on macOS (leaked workers); tolerating lock files in the Git-rails
snapshot (could mask a real write by the hook under test); macOS 14+ support (no host to verify
it); keeping GNU `timeout` as a prerequisite (reintroduces part of coreutils); making
condition-skipped tests portable (separate, larger scope).

## Clarifications

### Session 2026-12-08

- Q: What should full macOS support mean? → A: Drop the GNU dependency; runtime and tests work with stock macOS tools plus Bash 5.1+, Python 3.11+, jq, flock and git.
- Q: How should a non-physical or trailing-slash TMPDIR be handled? → A: Canonicalize at entry in the validator, run-tests and sync.
- Q: How should worker cleanup behave on macOS? → A: Portable process table via `ps` with process-group ownership. (Refined after review: the environment marker is also read on macOS with `ps -E`, because a `setsid` child is otherwise unreachable once reparented.)
- Q: How should the Git-rails maintenance race be fixed? → A: Disable maintenance and auto gc in the fixture Git environment.
- Q: What is the minimum supported macOS version? → A: macOS 26 or later.
- Q: What replaces GNU `timeout` in validator fixtures? → A: A shared Python helper.
- Q: How should the final cleanup sweep behave on macOS? → A: Track every started worker's pid and process group.
- Q: What counts as passing coverage on macOS? → A: Skips relaxed by existing conditions are accepted; no new conditions.

### Session 2026-12-09

- Q: REQ-11 was delivered on main after this specification was written; does it stay in scope? →
  A: Yes, as binding behavior already met; development adds only the AC-13 macOS evidence (A-13,
  auto-mode, from the recorded delivery on main).
- Q: Should `scripts/run-tests.sh` become portable to macOS, or stay Linux-only? → A: Stay
  Linux-only; on macOS it exits 3 with `ERROR: Linux is required`, and the documentation says so
  (owner decision during validation; D-05 amends REQ-14 and AC-16).

## Open Questions

None.

## Notes

- Hint: the size helper can use `wc -c < "$path"` (one process, like `stat`).
- REQ-11 is already met on main (`tests/git-rails.sh:144-147`) and pinned by
  `FixtureGitMaintenance` (`tests/git-rails.sh:840-853`). Do not reimplement it; keep the settings
  out of the fixture `HOME` and out of the hook's whitelisted environment
  (`tests/git-rails.sh:154-155`). The remaining REQ-11 work is the AC-13 run log on macOS.
- Hint: `stat -c %a` in Python-built fixture scripts → `python3 -c 'import os,sys;print(oct(os.stat(sys.argv[1]).st_mode & 0o777)[2:])'`
  or a portable `ls`-free equivalent; `sha256sum` already exists on macOS 26 (`/sbin/sha256sum`).
- Hint: a shared `TMPDIR` canonicalization helper can be sourced by the three entry points, for
  example `TMPDIR="$(cd -P -- "${TMPDIR:-/tmp}" && pwd -P)"` plus a writability test.
- `scripts/validate-contracts.sh:743` keeps `nproc` with its `getconf` fallback; it is test code outside
  the portability scope and already works on macOS.
- Pinned digests in `tests/fixtures/validator-runtime/` and `scripts/test-coverage-baseline.json` will need
  re-pinning; expected churn, not a scope change.

## Readiness Checklist

| # | Check | Result |
|---|---|---|
| 1 | Goal is one domain-language paragraph | PASS |
| 2 | Out of Scope names concrete exclusions | PASS |
| 3 | Each REQ has a stable id and one EARS behavior | PASS — REQ-01..REQ-17 |
| 4 | REQ ↔ AC trace both ways | PASS — Traceability table and AC labels agree |
| 5 | Every AC is binary and testable before implementation | PASS — AC-01..AC-20 |
| 6 | Non-functional targets measurable | PASS — 900 s ceiling, process count, 5 consecutive runs |
| 7 | Data model and contracts specified or N/A | PASS — Data Model N/A with reason; Contracts table |
| 8 | Error, empty, boundary, concurrency cases | PASS — Edge Cases table |
| 9 | Every ambiguity recorded | PASS — A-01..A-13, D-01..D-05 |
| 10 | No blocker question remains | PASS — Open Questions: none |
| 11 | Existing-code claims cited and verified | PASS — re-verified by author and critic on 2026-12-09, including the moved `tests/git-rails.sh` lines |
| 12 | Terminology matches project definitions | PASS |
| 13 | Feature-sized (1–8 subtasks) | PASS — plausibly 6: TMPDIR entry, hook size source, portability guard, timeout helper, scheduler cleanup and durations, docs and ADR (the Git-rails fixture change is already on main, A-13) |
| 14 | Devil's Advocate review passed | PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none (2026-12-09 refinement; earlier session: 4 rounds, 100/100) |

Verdict: READY FOR DEVELOPMENT.

## Change Log

| Date | Task | Delta | Class | Edit | Source |
|---|---|---|---|---|---|
| 2026-12-10 | task-031-macos-native-host-support | S-01 | implemented-differently | REQ-14 and AC-16 now require `scripts/run-tests.sh` to exit 3 with `ERROR: Linux is required` on macOS instead of a passing coverage verdict; Goal, Actors, Non-Functional and A-12 wording aligned; D-05 and a 2026-12-09 clarification added | Owner decision `run-tests-linux-only` (task state Assumptions; Issue List #3 amended, #4 withdrawn); verified by the platform-report test in `scripts/check-run-tests.py` and an observed exit 3 on macOS |
