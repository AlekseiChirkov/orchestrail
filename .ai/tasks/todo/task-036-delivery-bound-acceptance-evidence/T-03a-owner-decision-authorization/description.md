## Goal
A suffixed retroactive binding of a recorded-repository composite is accepted only when an owner decision row names the project root, task directory name and composite, carries the computed digest, and every eligibility condition holds; otherwise the helper blocks with `retroactive binding is not authorized`.

## Context
- Dependencies: T-02a
- Constraints: Decision row schema is the specification Data Model (`kind: retroactive-binding`, 32 lowercase hexadecimal id, absolute project root, task name, composites with digest, ISO-8601 UTC `observed_at`, non-empty provenance); the evidence rows must be threaded through `assess`, `validation`, `validation_details` and `check_composite_bindings` because they are not passed today; the review-marker predicate is a new separate predicate (`verification: review|withdrawn`, not `integration`) while `has_review_markers` keeps its meaning; cross-journal single use reads journals through `scripts/finalization_archive.py`; revision-bound composites only here, branchless handling is T-03b.
- Reason: One component: the authorization decision function and its plumbing.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** Evidence plumbing, decision parsing and validation, eligibility (`integration-validation: complete`, `rollup: done`, latest integration-validation note begins `integration validation passed`, no binding of its own at selection time, no review marker anywhere, recorded-repository mode), single-use decision id across journals of other tasks (same task may repeat), and tests.
- **Out of scope:** Branchless commit validation (T-03b), journal persistence and result fields (T-03c), archive audit (T-03d), workflow prompt text (T-04b).
- **Target files:** scripts/finalization_evidence.py, scripts/check-phase-finalize.py

## Steps
1. Write tests in `scripts/check-phase-finalize.py` with revision-bound fixture composites: accepted with a matching decision; blocked for each of missing decision, other task name, other composite, different digest, decision id present in another task's journal, native-mode task, latest note not a pass (`NEEDS WORK` or `due`), any review marker in the state; accepted when the same task's journal repeats the decision id; two composites where one is unauthorized names the unauthorized one.
2. Run them with the Docker command and observe failures for the right reason.
3. Add the separate review-marker predicate and keep `has_review_markers` unchanged.
4. Thread the evidence rows through `assess`, `validation`, `validation_details` and `check_composite_bindings`.
5. Implement decision validation, eligibility checks and the cross-journal single-use scan.
6. Make `check_composite_bindings` accept a suffixed binding only through that authorization and name the reason `retroactive binding is not authorized` otherwise.
7. Run the whole finalization suites green.

## Acceptance Criteria
- Given a recorded-repository composite with a recorded complete verdict, no binding, no review marker and an owner decision whose digest equals the computed one, when the helper runs `inspect`, then it accepts the retroactive binding (AC-08, REQ-10).
- Given the same composite, when the decision is missing, names another task or composite, carries a different digest, was already used by another journal, the task is in native mode, or the latest integration-validation note is not a pass, then the helper blocks with `retroactive binding is not authorized` (AC-09, REQ-11).
- Given a state that holds a review marker, when a composite in it carries a retroactive binding, then the helper blocks with `retroactive binding is not authorized` (AC-10, REQ-12).
- Given a retried finalization of the same task repeating its decision id, when it runs, then it is accepted (REQ-11).

## Test Plan
- **Level:** unit and integration; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - Valid decision -> accepted
  - Each of seven defects -> `composite-incomplete: ... retroactive binding is not authorized`
  - Review marker present -> blocked
  - Same-task journal repeats id -> accepted; other-task journal holds id -> blocked
  - Nested composite: each composite needs its own note
- **Edge cases:** Decision for another project root, non-hex id, journal whose task name differs only by location, composite with blocker other than none (existing check first), several composites.
