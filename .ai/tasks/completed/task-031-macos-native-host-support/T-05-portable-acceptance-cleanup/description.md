## Goal
The acceptance scheduler's cleanup helper owns and stops workers without `/proc`: it builds its
process table from `ps`, reads the worker marker with `ps -E`, honors recorded groups only while
their leader's start identity matches, and prints one warning line instead of a traceback when no
table can be built.

## Context
- Dependencies: T-04 (stack parent only).
- Constraints: spec REQ-08, REQ-09, REQ-10, REQ-16, AC-10, AC-11, AC-18; Contracts row
  "Acceptance cleanup arguments" (`acceptance_stop_owned <marker> [<group>:<start identity>…]`,
  bare `<group>` still accepted without a leader check); edge rows for `stat` first character,
  PID reuse, same-second `lstart` reuse, unreadable identity, marker with spaces, sweep marker
  prefix, argv false match, `ps` missing. Current helper `scripts/validate-contracts.sh:814-870`
  (marker matching `:822`, `:855`; grace `:824`), interrupt sweep `:902`, worker start `:909-929`,
  per-worker stop `:1033`, final sweep `:1038`.
- Reason: one component (the cleanup helper and the scheduler's worker records) with one criteria
  cluster (no worker survives cleanup; no unrelated process is signalled).

Off-limits: changing Linux ownership results (REQ-13); signalling a process whose recorded group
leader has a different start identity; new skips or conditions.

## Scope
- **In scope:** `/proc`-free table (`ps -A -o pid=,ppid=,pgid=,stat=,lstart=`), liveness by first
  `stat` character `Z`, cache key `(pid, lstart)`, marker reading from `ps -E -ww -A -o pid=,command=`
  with token matching, REQ-10 warning, recording each worker's group and leader start identity at
  start and passing them to the interrupt and final sweeps, leader start-identity check in the helper,
  acceptance checks for AC-10, AC-11, AC-18, guard/oracle re-pin.
- **Out of scope:** the duration clock (T-06).
- **Target files:** `scripts/validate-contracts.sh`, a standalone test file under `tests/` if the
  scenarios are clearer as a Python suite reached from the validator,
  `tests/fixtures/validator-runtime/*`, `tests/validator-runtime-oracle.py`.

## Steps
1. Add failing checks for AC-10 and AC-18 on the host without `/proc` semantics (force the `ps`
   path where `/proc` exists): a worker that starts a sleeping child and grandchild, and a worker
   whose child calls `os.setsid()` and sleeps 60 s, are gone within 10 s of cleanup and the final
   sweep with the `<run dir>/` marker.
2. Add a failing check: a recorded `<group>:<start identity>` whose live leader has a different
   start identity is not signalled; add a failing check for AC-11 (`ps` absent and no `/proc` →
   exactly one `WARNING: acceptance cleanup unavailable:` line, no `Traceback`).
3. Implement the `ps`-based table, liveness and cache key; keep the `/proc` path where `/proc` exists.
4. Implement marker reading via `ps -E -ww` with exact token matching and the `/`-prefix rule.
5. Record each started worker's group and leader start identity (skip when unreadable) and pass
   them to the interrupt and final sweeps; accept bare groups as before.
6. Implement the REQ-10 warning path for table failures with no traceback.
7. Run the full validator, re-pin guard and oracle, `bash -n`/`shellcheck`.

## Acceptance Criteria
- AC-10: on the `ps` path, a worker's sleeping child and grandchild are not alive within 10 s
  after the scheduler ends the worker.
- AC-18: a `setsid` child with marker `<run dir>/<index>` is not alive within 10 s after the final
  sweep; after an INT the interrupt sweep leaves no process of any recorded worker group alive;
  a recorded group whose live leader has a different start identity is not signalled.
- AC-11: with no `/proc` and no `ps`, cleanup prints exactly one
  `WARNING: acceptance cleanup unavailable:` line on stderr and no `Traceback`.
- The full validator reports `Failed: 0` with re-pinned guard and oracle.

## Test Plan
- **Level:** integration (real processes, sessions and process groups).
- **Scenarios:**
  - AC-10 → child and grandchild absent after cleanup.
  - AC-18 → setsid child absent after final sweep; interrupt sweep clears recorded groups;
    mismatched leader identity untouched.
  - AC-11 → single warning, no traceback.
- **Edge cases:** zombie states, process exit between table build and signal, marker with spaces,
  same-second reuse (accepted), worker exiting before identity read, the cleanup's own ancestors
  are never signalled.
