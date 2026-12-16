## Goal
`scripts/test-set.json` holds the 19 C-7 units in the DM-1 schema, the runner rejects every invalid definition with exit 2 before any unit starts, `--list`/`--help` work, and `scripts/check-run-tests.py` fails on any untracked-in-definition suite.

## Context
- Dependencies: none (first leaf; creates the launcher, engine skeleton and the fixture suite every later leaf extends).
- Constraints: launcher in the style of `scripts/measure-context.sh` (Python 3.11 probe, `exec <python> -I scripts/run-tests.py`); unknown keys fail DM-1 validation; `{python}` only as `argv[0]`; C-7 starting values with `provisional: true`; exclusion of `scripts/audit-git-matrix/run.sh` with reason "needs Docker and network access; standalone container matrix".
- Reason: the definition and its completeness guard are one component (what "all tests" means) with its own criteria cluster (AC-01–AC-03).

Off-limits: inherited from T-01; no change to any existing suite, `tests/` file or the contract validator.

## Scope
- **In scope:** DM-1 loading and validation with file, JSON path and rule in the diagnostic; the initial definition (U-01–U-19, `excluded`); `run-tests.sh` launcher; `run-tests.py` argument parsing for `--list`, `-h/--help` and the usage-error path; the REQ-03 completeness scan (tracked `scripts/check-*.py|*.sh`, `tests/golden-runs.py`, top-level `tests/*.py|*.sh` reachability by basename reference from the validator or a unit source); the new suite `scripts/check-run-tests.py` with its fixture-checkout helpers.
- **Out of scope:** starting units (T-01c); preconditions of REQ-05 (T-01c); every other option of C-1.
- **Target files:** `scripts/run-tests.sh`, `scripts/run-tests.py`, `scripts/test-set.json`, `scripts/check-run-tests.py`.

## Steps
1. In `scripts/check-run-tests.py`, add fixture helpers that create a temporary git checkout with a copy of the runner and a synthetic definition, and a scrubbed environment without `ORCHESTRAIL_TEST_*`.
2. Write the AC-01 cases: missing file, invalid JSON, each DM-1 violation of the Edge Cases table (duplicate id, unknown key, `{python}` not first, bad id pattern, two validators, timeout below twice expected, shards > 1 for a non-unittest unit), each asserting exit 2, stderr naming `scripts/test-set.json`, the JSON path and the rule, and no unit marker file.
3. Write the AC-02 case against the real definition (`--list` prints `id kind expected_seconds slots shards` for U-01–U-19 in order; `excluded` is exactly the Docker matrix) and the AC-03 cases (extra tracked `scripts/check-extra.py`; orphan `tests/orphan.py`; both pass after adding a unit, an exclusion or a validator reference).
4. Run the suite and record RED for the expected reason (missing launcher/engine behaviour).
5. Implement `scripts/run-tests.sh` (probe, exit 3 on a missing or older Python, `exec`) and the DM-1 validator in `scripts/run-tests.py` reporting the first violation as file, JSON path and rule.
6. Write `scripts/test-set.json` with the C-7 values, defaults applied explicitly where C-7 states them, `provisional: true`, argv forms per C-7 (finalization suites without `-I`).
7. Implement `--list`, `--help` and the REQ-03 scan used by the suite (git `ls-files`, basename reference closure from the validator and unit sources).
8. Run the suite under CPython 3.12.16 and 3.14 until green; `bash -n` and `shellcheck` (when available) on the launcher.

## Acceptance Criteria
- AC-01: each invalid definition makes `bash scripts/run-tests.sh` exit 2 with stderr naming `scripts/test-set.json`, the JSON path of the first violation and the rule, and no fixture unit's marker file exists.
- AC-02: `bash scripts/run-tests.sh --list` on the delivered definition prints exactly the ids U-01–U-19 of C-7 in order with their C-7 slots and shards, and `excluded` holds exactly `scripts/audit-git-matrix/run.sh`.
- AC-03: in a fixture repository with an extra tracked `scripts/check-extra.py`, and separately an unreferenced `tests/orphan.py`, the completeness test fails naming each path; after adding a unit, an exclusion or a validator reference it passes; on the real repository it passes.

## Test Plan
- **Level:** contract (the definition is a schema consumed by the engine; the suite asserts exit codes and diagnostics of the CLI).
- **Scenarios:**
  - AC-01 → one subTest per violation: exit 2, three-part diagnostic, no marker file.
  - AC-02 → exact `--list` lines and `excluded` content.
  - AC-03 → failure naming each path; pass after each remedy; pass on the real tree.
- **Edge cases:** empty and boundary values (empty `units`, id length 48/49, `slots` 64/65, `timeout_seconds` exactly twice `expected_seconds`); unknown keys at every level; unicode in reasons; a definition that is a JSON array.
