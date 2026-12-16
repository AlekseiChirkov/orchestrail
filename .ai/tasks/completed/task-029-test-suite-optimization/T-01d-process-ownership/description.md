## Goal
The runner owns every process it starts: each unit runs in a new session with private temporary (and optionally home) directories and the `ORCHESTRAIL_TEST_UNIT` marker, its attributed processes are stopped at its end, at its watchdog or on SIGINT/SIGTERM, leaked processes are counted, and per-unit tree RSS and CPU times are recorded.

## Context
- Dependencies: T-01c (sequential execution, run directory and report).
- Constraints: Linux only; child subreaper through `prctl` via `ctypes`; attribution by descent from the unit root or the `ORCHESTRAIL_TEST_UNIT=<run_id>/<unit>[.<shard>]` marker in `/proc/<pid>/environ`; stop sequence TERM, then KILL after 2 s (A-20); never signal the runner's own process group or a process it neither started nor adopted; `user_seconds`/`system_seconds` from `os.wait4` of the unit root; `VmRSS` sum over attributed processes sampled once per second; watchdog expiry is a failure (`timeout`), never a performance verdict (ADR-0020); exit 130/143 on SIGINT/SIGTERM with the report written.
- Reason: process ownership is one component with its own criteria cluster (AC-28, AC-30–AC-32, AC-54); spec 008's experimental supervisor failed on ownership, so it is reviewed separately.

Off-limits: inherited from T-01; cgroup backends; concurrent scheduling (T-06).

## Scope
- **In scope:** REQ-30 (private TMPDIR/TMP/TEMP per unit and shard under the run directory, removed at unit end, working directory the repository root), REQ-31 (`isolation.home: private` with private HOME/XDG directories, `ORCHESTRAIL_HYGIENE_DENYLIST` resolved from the caller and passed when the file exists, `GIT_CONFIG_NOSYSTEM=1`, empty private `GIT_CONFIG_GLOBAL`), REQ-33, REQ-34, REQ-35, REQ-64, `leaked_processes`, `user_seconds`, `system_seconds`, `peak_tree_rss_mib` in DM-3.
- **Out of scope:** the concurrent clauses of AC-30 ("while C still runs") and AC-31 ("after both start"), which T-06 completes; foreign-process sampling for `host.quiet` (T-01e, reusing this sampler).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
1. Add AC-28 fixtures (units printing `$TMPDIR`, `$HOME`, `$GIT_CONFIG_GLOBAL`, `$ORCHESTRAIL_HYGIENE_DENYLIST`; caller home holding a hygiene pattern file; one `private` and one `inherit` unit).
2. Add the sequential form of AC-30 (unit A starts `setsid sleep 60 &` and exits; unit B starts a `setsid` child with an empty environment and exits; unit C runs last): A's child stopped when A ends, B's unmarked child stopped when the last unit ends, `leaked_processes` 2, the warning printed, all units pass, the caller's process group receives no signal (observed through a sentinel in the caller's group).
3. Add the sequential form of AC-31 (a unit ignoring TERM; SIGINT while it runs: exit 130 within 5 s, no owned process remains, running unit `interrupted`, remaining units `not-run`, report exists; SIGTERM exits 143), AC-32 (`timeout_seconds: 2`, `expected_seconds: 1`, sleeping 60 s: `timeout`, the other unit passes, exit 1) and AC-54 (two children allocating 100 MiB for 3 s: `peak_tree_rss_mib` ≥ 200).
4. Run and record RED.
5. Implement the environment construction for private directories and the hygiene pass-through; remove each private directory at unit end.
6. Implement new sessions, the marker, subreaper registration, the attribution scan over `/proc`, and the per-second sampler for RSS.
7. Implement unit-end and run-end stops, leak counting and the warning; watchdog expiry; SIGINT/SIGTERM handling with report writing and 130/143 exit codes.
8. Run the suite under CPython 3.12.16 and 3.14 until green; confirm no fixture leaves a process behind (`ps` check in the test teardown).

## Acceptance Criteria
- AC-28: each unit's `TMPDIR` is distinct, under the run directory and absent afterwards; the `private` unit sees a private `HOME`, an empty git global file and the caller's hygiene pattern path; the `inherit` unit sees the caller's `HOME`.
- AC-30 (sequential form): A's `setsid` child is stopped when A ends; B's unmarked child is stopped when the last unit ends; `leaked_processes` is 2; `WARNING: 2 leaked processes stopped` is on stderr; all units pass; the caller's process group received no signal.
- AC-31 (sequential form) / AC-32: SIGINT exits 130 within 5 s with no owned process left, the running unit `interrupted`, later units `not-run` and `report.json` present; SIGTERM exits 143; a unit over its `timeout_seconds` is `timeout` while the other unit passes and the run exits 1.
- AC-54: a unit whose two children each hold 100 MiB for 3 s reports `peak_tree_rss_mib` ≥ 200.

## Test Plan
- **Level:** integration (real processes, sessions, signals and `/proc` on Linux).
- **Scenarios:** one per criterion above with handshake files, never timing, for ordering.
- **Edge cases:** a descendant that exits before the scan; a process that ignores TERM; a unit root that exits while children remain; marker spoofing by a foreign process of another run id (not attributed); PID reuse within one sampling interval; signals arriving during report writing.
