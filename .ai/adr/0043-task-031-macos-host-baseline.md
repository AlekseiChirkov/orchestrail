# ADR-0043: Decisions for Task 031 — macOS Native Host Support

## Status

Provisional

## Date

2026-12-09

## Related Task

- Task: [task-031-macos-native-host-support](../tasks/todo/task-031-macos-native-host-support/state.md)
- Related pull request: not yet created
- Related files: `scripts/physical-tmpdir.sh`, `scripts/validate-contracts.sh`, `scripts/run-tests.sh`,
  `scripts/sync.sh`, `hooks/log-step-hook.sh`, `scripts/portability-scan.py`,
  `scripts/run-with-timeout.py`, `docs/USAGE.md`, `.ai/context/environment.md`

## Summary

macOS 26 or later becomes a first-class host with the system tools plus five named prerequisites
(Bash 5.1+, Python 3.11+, Git, `jq`, `flock`). GNU coreutils stop being a requirement; the
temporary directory is canonicalized at entry; a static guard keeps GNU-only commands out of
shipped shell code.

## Context

`scripts/sync.sh` refuses to deploy when the contract validator fails (`scripts/sync.sh:62`). On the
maintainer's macOS host the validator failed 182 checks with the default environment: fixture
registry lines under `/var/folders/…` are not canonical because `/var` is a symbolic link, and
`scripts/deploy-skills.py:1049-1050` rejects them. Further failures came from GNU-only commands
(`stat -c`, `timeout`, `/proc`). The shipped hook sized transcripts with `stat -c`
(`hooks/log-step-hook.sh:304`) and lost step attribution on stock macOS tools. The documented
workaround (GNU coreutils first on `PATH`, a manual physical `TMPDIR`) was not enforced.
Specification: [031](../specs/031-macos-native-host-support.md).

## Decisions

### Decision 1: macOS 26 host baseline without GNU coreutils

**What was decided:**
Support macOS 26 or later with Bash 5.1+, Python 3.11+, Git, `jq` and `flock` ahead of the system
tools on `PATH`, also on the harness process `PATH` for hooks. GNU coreutils, GNU `timeout`,
`gawk` and GNU `sed` are not required by the shipped runtime or the validator.

**Why:**
The harness `PATH` must already hold the five prerequisites; removing GNU coreutils drops one tool
set to install and order. macOS 26 provides `date +%s%N`, `realpath`, `sha256sum` and `truncate`
(owner decision, spec D-01 and D-04).

**Alternatives:**
Preflight-only GNU coreutils detection (keeps an install and ordering step); macOS 14+ (no host to
verify it); GNU `timeout` as a prerequisite (reintroduces part of coreutils).

**Consequences:**
Shipped shell code must avoid GNU-only forms. The baseline is pinned to macOS 26; a later macOS
release that changes a system tool needs a new verification.

**Related files:**
- `docs/USAGE.md`
- `.ai/context/environment.md`

### Decision 2: physical temporary directory at entry through one shared helper

**What was decided:**
`scripts/validate-contracts.sh`, `scripts/run-tests.sh` and `scripts/sync.sh` run
`scripts/physical-tmpdir.sh` before creating any fixture or child, export its physical,
slash-normalized result as `TMPDIR`, and refuse an unusable directory with
`ERROR: TMPDIR is not a usable directory: <value>` and exit 2, 3 and 1 respectively.

**Why:**
One fix point for every fixture path (spec D-02) and one canonical definition (principle P6),
invoked like the existing sibling scripts.

**Alternatives:**
Inline canonicalization in each entry point (three copies of one rule); a sourced function library
(a sourcing pattern the repository does not use); per-fixture canonicalization (about 18 call sites);
relaxing the registry check (rejected: the check is correct, spec D-03).

**Consequences:**
Each entry-point start runs one short helper process. Fixture paths are physical on every host.

**Related files:**
- `scripts/physical-tmpdir.sh`
- `scripts/validate-contracts.sh`
- `scripts/run-tests.sh`
- `scripts/sync.sh`

### Decision 3: static portability guard for shipped shell code

**What was decided:**
`scripts/portability-scan.py --root <dir>` reports banned forms at command position in
`hooks/*.sh` and `scripts/*.sh` (excluding the validator); the validator check
`PORTABILITY: no GNU-only command in shipped shell code` runs it on the repository. A line may
carry `# portability: allow <reason>`. The scanner is not named `check-*`, so the test-set
completeness rule does not require a separate unit for it.

**Why:**
macOS acceptance is verified only on the maintainer's host; a guard that runs on every host
catches regressions (principle P10).

**Alternatives:**
Relying only on macOS runs (regressions reappear unnoticed); scanning test code (false positives
on classifier data).

**Consequences:**
New shipped shell code must use portable forms or carry an allow marker with a reason.

**Related files:**
- `scripts/portability-scan.py`
- `scripts/validate-contracts.sh`

### Decision 4: `/proc`-free acceptance cleanup and timing in the validator

**What was decided:**
Where `/proc` is absent, the acceptance cleanup builds its process table from `ps`, reads the worker
marker with `ps -E`, and owns a recorded worker group only while its leader's start identity matches;
the timing clock falls back to `$EPOCHREALTIME`; time-bound fixtures use `scripts/run-with-timeout.py`.

**Why:**
On macOS the `/proc`-based helper raised `FileNotFoundError`, its callers swallowed it, and workers
were never stopped; durations were recorded as 0.

**Alternatives:**
Skipping cleanup on macOS (leaked workers).

**Consequences:**
Group-id reuse within the same second as the recorded `lstart` is not distinguished (accepted).

**Related files:**
- `scripts/validate-contracts.sh`
- `scripts/run-with-timeout.py`

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| What should full macOS support mean? | Drop the GNU dependency in runtime and tests | Decision 1, Decision 3 |
| How should a non-physical or trailing-slash `TMPDIR` be handled? | Canonicalize at entry in the validator, run-tests and sync | Decision 2 |
| How should worker cleanup behave on macOS? | `ps`-based table with process-group ownership; marker read with `ps -E` | Decision 4 |
| Minimum supported macOS version? | macOS 26 or later | Decision 1 |
| What replaces GNU `timeout` in validator fixtures? | A shared Python helper | Decision 4 |

## Rejected Options

Preflight-only coreutils detection; per-fixture canonicalization; skipping cleanup on macOS;
tolerating lock files in the Git-rails snapshot; macOS 14+ support; GNU `timeout` as a prerequisite;
making condition-skipped tests portable.

## Implications for Future Work

- Keep `flock` and `jq` as named prerequisites; Bash 5.1 remains the minimum (`wait -n -p`).
- Tests skipped through existing `scripts/test-conditions.json` conditions stay skipped on macOS.
- ADR-0037's native filesystem operations remain the publication and archival mechanism on macOS.

## Verification

Not yet verified — decision recorded before implementation completed.

## References

- Task: [state](../tasks/todo/task-031-macos-native-host-support/state.md)
- Pull request: not yet created
- Related documents: [specification 031](../specs/031-macos-native-host-support.md),
  [ADR-0037](0037-macos-host-compatibility.md)
