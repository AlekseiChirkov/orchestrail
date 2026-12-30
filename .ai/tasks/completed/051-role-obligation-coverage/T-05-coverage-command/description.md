## Goal
Offer the coverage decision as an optional local operation of the instruction meter while every existing operation keeps its exact behavior.

## Context
- Dependencies: T-04 (shared module, suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The exact input and result shapes are in the parent state under Solution Design → Decision.
- Reason: Live reading, exit codes and compatibility of the shared engine are accepted together after the transform exists.
- Exclusive resources: none

Off-limits: No change to the behavior of the existing `check`, `measure`, `compare`, `obligations` and `evidence` operations. No copied rule text, no shortened mandatory input, no edit of an obligation baseline by a result. No file writes, network, live activation, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** The `coverage` operation, the live source reader, safe input reading, exit codes, operating guidance, rollback and compatibility checks.
- **Out of scope:** Calls from workflows or rules, durable storage, signatures, deployment and the later supplemental context query.
- **Target files:** scripts/measure-context.py, scripts/check-obligation-coverage.py, docs/OBLIGATION-COVERAGE.md, docs/README.md, docs/USAGE.md, scripts/README.md

## Steps
1. Before changing the engine, pin the standard output and exit codes of `check`, `measure`, `compare`, `obligations`, `evidence make` and `evidence verify` on one small synthetic root. Replace only the engine digest of `measure` in the comparison.
2. Add the `coverage` subcommand with required `--input` and `--phase before|after` and optional `--root`, `--work` and `--task`. Print one JSON record on standard output.
3. Load the transform by path inside this branch only, as `scripts/decomposition.py` does, with bytecode writing off. An engine copied without the transform must keep all other operations.
4. Implement the live reader with the existing evidence scope, section and instruction graph functions. Accept `root:`, `work:` and `task:` paths, read each file once and stop with a named gap if a file changes during the call.
5. Derive loads with the existing graph for true and unknown conditions, including always-loaded sources of the harness. Pass the existing condition evaluator to the transform.
6. Read a `coverage_input` or, only with `--phase after`, a `coverage_comparison`. Refuse special files, duplicate JSON keys, nonfinite numbers and oversized input. Return 0 for complete coverage or equal arms, 1 for gaps, 2 for invalid input. Keep 3 for an unavailable transform or interpreter.
7. Write `docs/OBLIGATION-COVERAGE.md` with the input fields, one short example, result meaning, limits, handoff to delivery reports and rollback. Link it from `docs/README.md`, `docs/USAGE.md` and `scripts/README.md`. In `docs/USAGE.md` add lines only below the pinned identity line 289.
8. Run the command end to end for both phases and both arms, and compare the digests of all fixture inputs before and after.

## Acceptance Criteria
- With an instruction root whose workflow has a load conditional on a feature that the input omits, the command includes this load and records its condition as unknown. (covers: AC-02)
- Renaming the owner heading in a real file changes the exit code from 0 to 1 and names the obligation. Restoring it gives the first output again. (covers: AC-06)
- With an obligation only in the review list, `coverage --phase after` prints its ID and returns 1. Adding a current receipt and passing evidence returns 0. (covers: AC-09)
- With a changed pinned source file, `coverage --phase before` returns 1 and does not list this file as eligible. (covers: AC-12)
- Two arm records made by the command, both without the required verdict, give `denied`, name the same missing decision and return 1. (covers: AC-14)
- The live reader fulfills the reader protocol for files with CRLF, repeated headings and headings in code fences, and refuses links that leave their base. (covers: interface:source-reader)
- The printed record equals the record of the direct call with the same inputs and passes `validate_coverage`. (covers: interface:coverage-record)
- Route results and interface rows of the printed record equal the direct call. (covers: interface:change-expansion)
- All pinned operations keep identical output and exit codes, also with an engine copied without the transform, and invalid coverage input returns 2 without standard output.

## Test Plan
- **Level:** integration, contract
- **Quick command:** `python3 -I -B scripts/check-obligation-coverage.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-02 → With an instruction root whose workflow has a load conditional on a feature that the input omits, the command includes this load and records its condition as unknown.
  - AC-06 → Renaming the owner heading in a real file changes the exit code from 0 to 1 and names the obligation. Restoring it gives the first output again.
  - AC-09 → With an obligation only in the review list, `coverage --phase after` prints its ID and returns 1. Adding a current receipt and passing evidence returns 0.
  - AC-12 → With a changed pinned source file, `coverage --phase before` returns 1 and does not list this file as eligible.
  - AC-14 → Two arm records made by the command, both without the required verdict, give `denied`, name the same missing decision and return 1.
  - source-reader → The live reader fulfills the reader protocol for files with CRLF, repeated headings and headings in code fences, and refuses links that leave their base.
  - coverage-record → The printed record equals the record of the direct call with the same inputs and passes `validate_coverage`.
  - change-expansion → Route results and interface rows of the printed record equal the direct call.
  - Boundary → All pinned operations keep identical output and exit codes, also with an engine copied without the transform, and invalid coverage input returns 2 without standard output.
- **Edge cases:** missing input file, empty file, duplicate key, comparison with the before phase, file changed during the call, absent work base, run-log path, missing transform file, two identical calls

### Deferred to the final check of the specification
Full contract validator, `scripts/check-context-tiering.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py` and the new suite on Python 3.12. Run them once after all leaves and report them as not run until then.
