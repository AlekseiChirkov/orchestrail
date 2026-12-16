## Goal
The archive audit of a task moved to the completed location passes when its state holds a retroactive binding and a journal holds a decision naming the same project root and task directory name.

## Context
- Dependencies: T-03c
- Constraints: The audit path (`archive_audit=True`, no journal argument) must find decisions by scanning `.ai/context/finalization/*/journal.json`; a task holding any binding note is not a historical archive; the same binding rules apply, nothing is relaxed.
- Reason: One component: decision lookup for the archive audit.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** Lookup of persisted decisions for the audit by project root and task name, behaviour after the move between `tasks/todo` and `tasks/completed`, and tests.
- **Out of scope:** Authorization rules themselves (T-03a, T-03b), journal field creation (T-03c).
- **Target files:** scripts/finalization_evidence.py, scripts/check-phase-finalize.py

## Steps
1. Write tests in `scripts/check-phase-finalize.py`: prepare a task with a retroactive binding, move it to the completed location, run the audit and expect pass; a decision naming another task name, a missing journal and a changed digest each fail the audit with `retroactive binding is not authorized`.
2. Run them with the Docker command and observe failures for the right reason.
3. Add the journal lookup keyed by project root and task name to the audit path of `validation_details`.
4. Make the lookup the same one the authorization uses, so the rules are not duplicated.
5. Run the whole finalization suites green.

## Acceptance Criteria
- Given a task moved to the completed location whose state holds a retroactive binding and whose journal holds a decision naming the same project root and task name, when the archive audit runs, then it passes (AC-17, REQ-20).
- Given the same state without the journal or with a decision naming another task, when the archive audit runs, then it fails with `retroactive binding is not authorized` (REQ-11, REQ-20).

## Test Plan
- **Level:** integration; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - Moved task with matching journal decision -> audit passes
  - Missing journal or other task name -> fails
- **Edge cases:** Task moved back, journal for the task original path only, several journals present.
