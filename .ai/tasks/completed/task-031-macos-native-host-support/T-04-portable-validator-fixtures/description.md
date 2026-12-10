## Goal
Validator fixtures run on stock macOS 26 tools: every time-bound shell invocation goes through the
new `scripts/run-with-timeout.py`, GNU `stat -c %a` fixtures are replaced, and the identity scan's
byte filters run under `LC_ALL=C`.

## Context
- Dependencies: T-03 (stack parent only).
- Constraints: spec REQ-07, REQ-15, AC-09, AC-17; Contracts row for `scripts/run-with-timeout.py`
  (argv form, positive decimal bound, new session, `SIGKILL` to the process group, exit 124 on
  expiry, 2 on malformed bound or missing argv, child status otherwise with 128+N for a signalled
  child, streams pass through, not deployed). Call sites: `scripts/validate-contracts.sh:3376`,
  `:3414`, `:3461`, `:3656` (`timeout 2 bash …/log-step.sh`); `stat -c %a` at
  `scripts/validate-contracts.sh:4780` and `tests/hook-timing.sh:614`; identity scan
  `scripts/validate-contracts.sh:5503`, `:5507`. `sha256sum` exists on macOS 26 and is kept.
- Reason: one component — validator fixture portability — with one criteria cluster (fixtures
  succeed without GNU tools).

Off-limits: changing what any existing fixture asserts; GNU `timeout` as a prerequisite; new
`scripts/test-conditions.json` conditions; Linux result changes.

## Scope
- **In scope:** the helper and its acceptance checks; replacing the four bare `timeout` call sites
  with `python3 -I "$REPO_ROOT/scripts/run-with-timeout.py" 2 …`; portable permission-mode reads
  in the two fixtures; `LC_ALL=C` for the identity scan's `tr` and `grep -a`; guard/oracle re-pin.
- **Out of scope:** the acceptance scheduler cleanup and clock (T-05, T-06).
- **Target files:** `scripts/run-with-timeout.py`, `scripts/validate-contracts.sh`,
  `tests/hook-timing.sh`, `tests/fixtures/validator-runtime/*`, `tests/validator-runtime-oracle.py`.

## Steps
1. Add failing checks for AC-17: `sleep 5` with bound 1 exits 124 within 3 s and leaves no `sleep`
   from that run alive; `sh -c 'exit 7'` with bound 5 exits 7; bounds `0` and `x` and a missing
   argv exit 2; a child killed by a signal yields 128+N.
2. Add a failing check for AC-9: with `LC_ALL=en_US.UTF-8` and a scanned file containing byte
   `0xFF`, the identity scan does not print `Identity scan failed`.
3. Implement `scripts/run-with-timeout.py` (header docstring with contract and exit codes;
   `subprocess.Popen(start_new_session=True)`, `os.killpg(SIGKILL)` on expiry, reap, exit 124).
4. Replace the four `timeout 2` call sites; replace `stat -c %a` in both fixtures with a portable
   Python mode read; prefix the identity-scan `tr` and `grep -a` with `LC_ALL=C`.
5. Run the full validator on this host with GNU coreutils first and again without them on PATH
   for the affected checks; re-pin guard and oracle; `bash -n`/`shellcheck`.

## Acceptance Criteria
- AC-17: the helper exits 124 within 3 s for `sleep 5` with bound 1 and no `sleep` from that run is
  alive; exits 7 for `sh -c 'exit 7'` with bound 5; exits 2 for bound `0`, `x` or missing argv.
- AC-09: the identity scan under `LC_ALL=en_US.UTF-8` over a file containing `0xFF` does not print
  `Identity scan failed`.
- `scripts/validate-contracts.sh` and `tests/hook-timing.sh` contain no bare `timeout` invocation
  and no `stat -c`.
- The full validator reports `Failed: 0` with re-pinned guard and oracle.

## Test Plan
- **Level:** unit for the helper's argument and exit contract; integration for real child
  processes and the identity scan over a real file; executed through validator checks.
- **Scenarios:**
  - AC-17 → three exit-code cases plus process-absence check after expiry.
  - AC-09 → identity scan over a `0xFF` file under a UTF-8 locale passes.
  - source check → no bare `timeout` or `stat -c` in the two files.
- **Edge cases:** fractional bound (`0.5`), negative bound, child that ignores TERM (KILL is used),
  grandchild in the same group, stdin passthrough, signalled child exit status.
