## Goal
`bash scripts/run-tests.sh` starts every unit once in test-set order, assigns each exactly one REQ-07 status, collects coverage records, writes the C-3 stdout block, the DM-3 report and the C-2 exit code, and refuses a second run of the same checkout with exit 5.

## Context
- Dependencies: T-01a (definition and launcher), T-01b (bootstrap records for `kind: unittest`).
- Constraints: units run one at a time in test-set order (the only mode until T-06; `--sequential` accepted); no retries; stdout carries only the C-3 block after all units end, progress `start <id>`/`done <id> <status> <duration>s` goes to stderr; run directory per DM-2 (`--report-dir`, `--keep`, removal rules); lock per DM-2 (`fcntl` on `<git dir>/orchestrail-run-tests.lock`, outside git the hashed runtime path); `ORCHESTRAIL_TEST_PYTHON` must be absolute (exit 2); `bin/python3` wrapper is an executable script; the validator unit receives `ORCHESTRAIL_TEST_RESULTS=<run dir>/validator-results.bin`, `ORCHESTRAIL_TEST_TIMINGS=1` and `ORCHESTRAIL_TEST_JOBS=1`.
- Reason: execution, status mapping and reporting form one component with one criteria cluster (AC-04–AC-12, AC-17).

Off-limits: inherited from T-01; process-group signalling, leak handling and watchdog stops beyond a plain per-unit timeout status hook (T-01d); clocks, host and verdict logic (T-01e).

## Scope
- **In scope:** REQ-04–REQ-12, REQ-18 and REQ-32 in sequential form, REQ-36's order and `ORCHESTRAIL_TEST_JOBS=1` for the validator; REQ-05 preconditions (Linux, interpreter ≥ 3.11, `pytest` importable when required with the provisioning line from `docs/GOLDEN-RUNS.md`, unit sources exist); REQ-06 interpreter resolution; DM-2 layout; DM-3 fields other than `host` and `ceiling` content (placeholders filled by T-01e); C-2 exit-code precedence as one function covering every outcome; C-3 grammar including 60-line excerpts; DM-5 parsing and DM-3 `validator_groups` inner counts from group logs; `--only` (partial selection, no comparison).
- **Out of scope:** private TMPDIR/HOME, sessions, subreaper, leaked-process handling, signals, RSS sampling (T-01d); `wall_seconds`/`boottime_seconds`, host facts and verdicts (T-01e); `--jobs` and concurrency (T-06).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
1. Add fixture tests for AC-04 (three units appending to counter files, one exits 1: one line each), AC-05 (missing source; interpreter stub reporting 3.10; interpreter without `pytest` while a unit requires it: exit 3, `ERROR:` lines, provisioning line, no unit started), AC-06 (virtual-environment `ORCHESTRAIL_TEST_PYTHON` seen as `sys.prefix` by a unit's `python3`; relative value exit 2).
2. Add AC-07 status cases (exit 0, 1, 3 with `pytest` required, 0 with no recorded test, launch failure, `sys.platform` patched to `darwin` exits 3 with `ERROR: Linux is required`), AC-08 (stdout grammar and order, stderr progress lines), AC-09 (report validates against a DM-3 checker in the suite; `Report:` path), AC-10 (100-line failing unit: lines 41–100 excerpted, run directory retained).
3. Add AC-11 as a table test of the exit-code function over every C-2 outcome and precedence, plus end-to-end 0/1/2/3/5; AC-12 (held lock in a fixture checkout: exit 5 with holder pid; second worktree runs); AC-17 (unittest unit with pass/fail/error/skip, a check unit, a validator stub writing DM-5 records and a group log with `Ran 7 tests` and `OK (skipped=2)`).
4. Add the sequential-order scenario of REQ-36 (start order equals test-set order, one at a time; validator stub receives `ORCHESTRAIL_TEST_JOBS=1`) and the REQ-32 log-separation scenario in sequential form.
5. Run and record RED for the expected reasons.
6. Implement preconditions, interpreter resolution and the `bin/python3` wrapper; the run directory and lock.
7. Implement sequential launching with stdout/stderr redirected to the unit's log files, bootstrap invocation for `kind: unittest`, status mapping and record collection (complete lines kept on truncation; unreadable records → `error`).
8. Implement DM-5 and group-log parsing, coverage identities (validator `<description>#<n>`), report writing, the C-3 block, excerpts and the exit-code function.
9. Run the suite under CPython 3.12.16 and 3.14 until green.

## Acceptance Criteria
- AC-04: each fixture counter file has exactly one line after a run in which one unit exits 1.
- AC-05: a missing source, a 3.10 interpreter stub or a missing `pytest` each exit 3 with the matching `ERROR:` line (plus the provisioning line for `pytest`) and start no unit.
- AC-06: a unit's `python3 -c 'import pytest, sys; print(sys.prefix)'` prints the virtual environment prefix and `interpreter.path` equals `ORCHESTRAIL_TEST_PYTHON`; a relative value exits 2.
- AC-07: statuses are `pass`, `fail`, `missing-dependency`, `empty` and `error` for the respective fixtures, and a patched `darwin` platform exits 3 with `ERROR: Linux is required`.
- AC-08 / AC-09 / AC-10: stdout matches C-3 in test-set order with no progress line; stderr has both progress lines per unit; `report.json` validates against DM-3 and its absolute path is the `Report:` value; a failing unit's lines 41–100 follow its excerpt header and the run directory remains.
- AC-11 / AC-12: the exit-code function returns the C-2 code and precedence for every outcome combination; a held lock exits 5 printing the holder's pid with no unit started, while a second worktree runs.
- AC-17: coverage holds the four normalized unittest ids with outcomes `pass`, `fail`, `error`, `skip`, one record named after the check unit, one record per DM-5 line, and `validator_groups` shows `inner_ran` 7 and `inner_skipped` 2.

## Test Plan
- **Level:** integration (the engine is run as a subprocess against fixture units in temporary git checkouts).
- **Scenarios:** one per criterion above, as listed in Steps 1–4, including the sequential-order and log-separation scenarios.
- **Edge cases:** empty output units; disk-full simulation for log writes (`error`); report directory existing and non-empty or unwritable (exit 2); truncated record line; description containing `: ` read from DM-5 not stdout; duplicate validator descriptions numbered `#1`, `#2`.
