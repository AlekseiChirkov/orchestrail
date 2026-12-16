## Goal
`--write-baseline` writes a DM-4 baseline only from a passing, clean, full sequential report of `HEAD`; `--compare-coverage` reports every REQ-21 violation kind with approved-change and DM-7 relaxation rules; every full run compares automatically and exits 6 on a violation; and `scripts/check-run-tests.py` fails when a later baseline version silently loses coverage.

## Context
- Dependencies: T-02a (static inventory), T-01 (reports, conditions).
- Constraints: REQ-20 refusals with exit 2 and no output written (revision mismatch, dirty tree, failing unit, partial selection, unknown or missing condition, existing output); `--previous` copies `approved_changes` and refuses with exit 1 naming each loss; `--compare-coverage` exit 0/1/2 per C-2; relaxation only for DM-7 `conditional` entries whose condition differs (unknown counts as differing), bounded by `max_extra_skips`; history check compares `environment`-equal versions for skip counts and pass→skip; `baseline history unavailable` when git history cannot be read; read-only git.
- Reason: baseline writing, comparison and the history guard share one data model and form one criteria cluster (AC-19 fixture part, AC-20–AC-22, AC-52, AC-56).

Off-limits: inherited from T-02.

## Scope
- **In scope:** REQ-20 (the command), REQ-21, REQ-22, REQ-23, REQ-62, REQ-65; DM-4 validation; the C-3 `COVERAGE` lines and `Coverage:` summary; exit 6 end to end.
- **Out of scope:** generating the real baseline (T-05); sharded and `--jobs 3` reports (T-06 repeats that clause).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
1. Add AC-19 fixture-part tests: a fixture repository with a DM-7 file and a passing sequential report of its clean `HEAD` → valid DM-4, `environment` equal to the report's conditions with only `true`/`false`, `static` equal to `--static-inventory`; another revision, dirty tree, failing unit, `--only`, `unknown` condition and existing output each exit 2 and write nothing.
2. Add AC-20 comparison tests (missing identity, `fail`, new `skip`, absent unit, lower `inner_ran`, higher `inner_skipped`, null counts, removed static method, extra skip marker → exit 1 with one line per kind; `--jobs 1` report exits 0; `hygiene-patterns` relaxation with `relaxed_conditions`; same skips with equal conditions → `newly-skipped`; `max_extra_skips` 3 passes 3 and reports `more-skipped` at 4; an `unknown` condition counts as differing), AC-21 (each missing field, wrong approver, `renamed` without `replacements`, missing `evidence` → exit 2 naming the index; complete owner `removed` accepted; `reduced-scale` by `independent-review` and by `owner` accepted) and AC-22 (`unit-missing` unless a complete `unit-removed`).
3. Add AC-52 (a fixture baseline and a full run where one baseline test is now skipped → `coverage_comparison` lists it, stdout has its `COVERAGE` line, exit 6; with `--only` no comparison) and AC-56 (history versions dropping B, dropping an approved change, adding then dropping C with `inner_ran` 5→6→5, A recorded `skip` after `pass`; owner-approved `skipped` for A passes; `--write-baseline --previous` refuses with exit 1 naming B and A; a copy without git history fails with `baseline history unavailable`).
4. Run and record RED.
5. Implement DM-4 validation and `--write-baseline` with `--previous` semantics.
6. Implement `--compare-coverage` with approved-change matching and DM-7 relaxation; violation printing and exit codes.
7. Implement automatic comparison for `selection: full` when the baseline file exists, `coverage_comparison` in the report, `COVERAGE` lines, `Coverage:` summary and exit 6 precedence.
8. Implement the REQ-65 history check as a test in `scripts/check-run-tests.py` reading every committed version of `scripts/test-coverage-baseline.json` with read-only git (vacuous pass while no version exists).
9. Run the suite under CPython 3.12.16 and 3.14 until green.

## Acceptance Criteria
- AC-19 (fixture part): the written baseline validates against DM-4 with `environment` equal to the report's conditions and `static` equal to `--static-inventory`; each refusal case exits 2 and writes nothing.
- AC-20: each listed loss prints exactly one violation of its REQ-21 kind with exit 1; `--jobs 1`-shaped reports exit 0; differing `hygiene-patterns` relaxes only its conditional identities and lists it in `relaxed_conditions`; `max_extra_skips` 3 accepts 3 and rejects 4 as `more-skipped`; an `unknown` condition counts as differing.
- AC-21 / AC-22: every incomplete or wrongly approved record exits 2 naming its index; complete owner `removed` and both `reduced-scale` approvals are accepted; an absent unit is `unit-missing` unless a complete `unit-removed` exists.
- AC-52: a full fixture run with a newly skipped baseline test exits 6, lists it in `coverage_comparison` and prints its `COVERAGE` line; `--only` performs no comparison.
- AC-56: the history check fails naming B, the dropped change, C, the group and A in their respective versions, passes with the owner-approved changes, `--write-baseline --previous` refuses with exit 1 naming B and A, and a copy without history fails with `baseline history unavailable`.

## Test Plan
- **Level:** integration (CLI subprocesses over fixture git repositories with committed baseline versions).
- **Scenarios:** one per criterion above as listed in Steps 1–3.
- **Edge cases:** baseline and report from different interpreters with equal conditions; duplicate identities; empty `approved_changes`; approval dates malformed; evidence path outside the tree; a baseline whose `revision` is not an ancestor (reported by AC-19's later evidence, not refused here).
