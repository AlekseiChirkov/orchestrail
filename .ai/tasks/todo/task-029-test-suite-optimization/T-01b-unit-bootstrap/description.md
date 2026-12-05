## Goal
`scripts/run_tests_unit.py` runs any unittest suite as `__main__` with the same exit status and import path as direct execution and writes one DM-6 record per test of the outermost `TextTestRunner.run` call, with optional `--shard k/N` selection.

## Context
- Dependencies: T-01a (the fixture suite `scripts/check-run-tests.py` exists).
- Constraints: `sys.argv` and `sys.path[0]` exactly as direct execution with the unit's interpreter flags (no script directory with `-I` or `-P`, else the source's directory); only the first `TextTestRunner.run` call in the process is instrumented; nested runners are neither filtered nor recorded; records flushed per line; duplicate ids merge to the worst outcome (`error`, `fail`, `skip`, `pass`); shard selection by the first 8 hex digits of the SHA-256 of the coverage identity modulo N (REQ-37), applied only in the outermost run. Python 3.11+ standard library.
- Reason: the bootstrap is a standalone module with its own criteria cluster (AC-49) that the execution leaf and sharding consume.

Off-limits: inherited from T-01; no edit to any existing suite to make it bootstrap-friendly.

## Scope
- **In scope:** the bootstrap CLI `--records <file> [--shard k/N] -- <source> <argv…>`; `runpy.run_path(..., run_name="__main__")`; wrapping `unittest.TextTestRunner.run`; DM-6 record writing including `subTest` failures (`fail`/`error`), expected failures (`pass`) and unexpected successes (`fail`); exit-status propagation (including `SystemExit` codes and `unittest.main(exit=False)` programs that call `sys.exit(3)`); shard filtering and the identity normalization helper shared with the engine.
- **Out of scope:** scheduling shards (T-06); mapping records to report coverage (T-01c).
- **Target files:** `scripts/run_tests_unit.py`, `scripts/check-run-tests.py`.

## Steps
1. Add AC-49 fixture suites to `scripts/check-run-tests.py`: `unittest.main()`, `unittest.main(exit=False)` with exit 3, a custom `TextTestRunner` with argv filtering, a `subTest` failure, a nested `TextTestRunner` over two sibling tests asserting `testsRun == 2`, a suite adding one test twice, and a sibling-module import; each run directly and through the bootstrap, with `-I` and without.
2. Add shard-selection cases: a 10-test suite over `--shard k/3` for k = 0..2 whose union equals the unsharded records and whose per-test shard equals the digest rule; a 2-test suite where one shard records nothing.
3. Run and record RED (module missing).
4. Implement argument parsing, `sys.argv`/`sys.path[0]` setup per the interpreter flags, and `runpy` execution with exit-status propagation.
5. Implement the outermost-run wrapper: flatten the suite in order, filter for a shard, record each test after it stops, mark the run active so nested calls pass through untouched.
6. Implement DM-6 writing with per-line flush and the worst-outcome merge for duplicate ids; implement the identity normalizer (`<source>::<id without a leading "__main__.">`).
7. Run the suite under CPython 3.12.16 and 3.14 until green.

## Acceptance Criteria
- AC-49: for every fixture form, the bootstrap exit code equals direct execution; records equal the tests the direct run reports at its outermost level with no record from the nested runner; the twice-added test yields one record; the `subTest` failure is `fail`; the sibling import succeeds only in the form where direct execution succeeds.
- Shard selection: for N = 3, each test of the 10-test fixture is recorded only in the shard its digest selects, the union of shard records equals the unsharded records, and a shard selecting no test of the 2-test fixture exits 0 with an empty record file.

## Test Plan
- **Level:** integration (real interpreter subprocesses executing real unittest programs through the bootstrap).
- **Scenarios:**
  - AC-49 forms → equal exit codes; equal outermost test sets; nested runner unrecorded; duplicate merged; `subTest` failure `fail`; import-path parity with and without `-I`.
  - Shard selection → digest-selected placement; union equality; empty shard tolerated.
- **Edge cases:** truncated record line on crash (complete lines kept); test ids with dots and unicode; a suite with zero tests; `SystemExit` with a non-integer code; expected failure and unexpected success mapping.
