## Goal
`finalization_evidence.py --composite-subject <id> --composite-revision <full commit>` prints the binding computed from the selected paths at that commit for a branchless composite and refuses every other use with a usage error.

## Context
- Dependencies: T-02a
- Constraints: Output of `--composite-subject` without the new option is unchanged; the commit must be a full 40-character commit that exists; reuse `selected_snapshot(..., revision=<commit>)`; the option is accepted only with `--composite-subject` and only for a branchless composite.
- Reason: One component: the command-line option and its subject computation at a commit.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** Argument parsing and usage errors, a revision parameter threaded into `composite_subject`, and tests for printed digest, refusals and unchanged default output.
- **Out of scope:** Owner decision validation of reachability and ancestry (T-03b), workflow text (T-04b).
- **Target files:** scripts/finalization_evidence.py, scripts/check-phase-finalize.py

## Steps
1. Write CLI tests in `scripts/check-phase-finalize.py`: printed binding at a commit for a branchless composite, a second print after a selected file changes in the checkout (same digest), refusal for a revision-bound composite, refusal without `--composite-subject`, unchanged output of the plain option.
2. Run them with the Docker command and observe failures for the unknown option.
3. Add `--composite-revision` to the parser and enforce its combinations as usage errors.
4. Thread an optional revision into `composite_subject` and `composite_checkout` so a branchless composite uses `selected_snapshot` at that commit.
5. Run the new tests and the full suite green.

## Acceptance Criteria
- Given a branchless composite and a full commit, when `--composite-subject <id> --composite-revision <commit>` runs, then it prints the binding computed from the selected paths at that commit, unchanged by later checkout edits (AC-19, REQ-22).
- Given a revision-bound composite, or no `--composite-subject`, when `--composite-revision` is passed, then the helper refuses with a usage error (AC-19, REQ-22).
- Given `--composite-subject` without the new option, when it runs, then its output equals the earlier output (REQ-14).

## Test Plan
- **Level:** unit and integration; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - Branchless composite plus commit -> binding printed, stable after checkout edits
  - Revision-bound composite plus commit -> usage error
  - `--composite-revision` alone -> usage error
  - Plain `--composite-subject` -> unchanged output
- **Edge cases:** Short or non-hex commit, nonexistent commit, selected path absent at the commit.
