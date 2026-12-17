## Goal
`phase-finalize.py export-record <task> --root <root> --journal <path> --authorize` writes a record with `origin: exported` for a completed task from exactly the named journal's rows, and refuses every unsafe input with exit 1.

## Context
- Dependencies: T-01
- Constraints: Only rows that already exist in the named journal are copied; rows must equal the task notes (spec REQ-15) before the write; no Git write command runs; `--authorize` is mandatory.
- Reason: One component: the export subcommand and its refusals.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Export subcommand for earlier tasks.
- **Out of scope:** Running the export for tasks 029 and 036, closure and rule text.
- **Target files:** scripts/phase-finalize.py, scripts/finalization_record.py, scripts/check-finalization-record.py

## Steps
1. Add failing tests: a completed task without a record and its genuine journal produces an exported record whose rows equal the notes; a journal of another task, `complete: false`, no rows, a missing `--authorize` or rows that differ from the notes write nothing and exit 1 with the reason.
2. Add the `export-record` command and argument grammar to the helper.
3. Reuse the record writer and the REQ-12 equality check (via the shared validator function) before writing.
4. Print the written path as an untracked file and run no Git write command.
5. Run the new checks and the three finalization suites unchanged.

## Acceptance Criteria
- Given a completed task without a record and its genuine journal, when `export-record` runs with `--authorize`, then a record with `origin: exported` is written only if its rows equal the notes; given a journal of another task, an incomplete journal or one without rows, nothing is written and the exit code is 1 (AC-07, REQ-13, REQ-14, REQ-15).
- Given the export wrote a record, its output names the path, `git status` lists it as untracked and no Git write command ran; a second run is a no-op if identical and refused if different (AC-12 part 2, REQ-19, REQ-04).

## Test Plan
- **Level:** unit and integration (the real subcommand on disposable tasks); contract level is the exit codes and output; smoke is inapplicable until T-07 runs it on real data
- **Scenarios:**
  - Genuine journal, rows equal notes -> record written, exit 0
  - Foreign journal / incomplete / no rows / no authorize / rows differ -> exit 1, nothing written
  - Second identical export -> no-op; different -> refused
  - Output names untracked path
- **Edge cases:** Journal unreadable, journal path outside the root, existing record, symlinked record directory.
