## Goal
A branchless composite receives a retroactive binding only when its decision names a full commit reachable from the integration branch and descending from (or equal to) the composite's recorded base, the subject is computed from the selected paths at that commit, and the commit appears in the suffix.

## Context
- Dependencies: T-02b, T-03a
- Constraints: Recorded base is the composite's own `base_commit` or the oldest common leaf `base_commit` as `composite_subject` derives it; integration branch is the `base_branch` recorded for the owning repository; exactly one owning repository is supported, several is not authorized; the subject uses `selected_snapshot` at the commit so later checkout edits do not change it; native-format suffix-less bindings of branchless composites stay unchanged.
- Reason: One component: commit validation and subject computation for branchless composites.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** Decision `revision` validation, reachability and ancestry checks with read-only `git`, the one-repository restriction, revision carried in the suffix (`revision=<40 hex>`), and tests.
- **Out of scope:** Authorization core (T-03a), journal and result fields (T-03c), CLI option (T-02b).
- **Target files:** scripts/finalization_evidence.py, scripts/check-phase-finalize.py

## Steps
1. Write tests in `scripts/check-phase-finalize.py`: a valid commit accepted and the digest equal to the one printed by `--composite-revision`; a selected file edited in the checkout after the decision leaves the digest and result unchanged; blocked for a decision with no revision, a commit not reachable from the integration branch, a commit not descending from the recorded base, a suffix revision different from the decision, and a composite spanning two owning repositories.
2. Run them with the Docker command and observe failures for the right reason.
3. Validate the decision revision against the integration branch and recorded base using read-only `git` only.
4. Compute the subject at that commit and require the suffix to carry the same `revision=`.
5. Reject several owning repositories and all other defects with `retroactive binding is not authorized`.
6. Run the whole finalization suites green.

## Acceptance Criteria
- Given a branchless composite and a decision naming a full commit reachable from the integration branch and a descendant of the recorded base, when the helper runs `inspect`, then it accepts the binding computed at that commit, and after a selected file changes in the checkout a second `inspect` returns the same digest and the same accept result (AC-18, REQ-21).
- Given a decision with no revision, an unreachable commit, or a commit that is not a descendant of the base, when the helper runs, then it blocks with `retroactive binding is not authorized` (AC-18, REQ-11, REQ-21).
- Given a decision naming a commit, when `--composite-revision` prints its digest for that commit, then it equals the digest `inspect` computes from the decision (AC-19, REQ-22).
- Given a branchless composite spanning more than one owning repository, when a retroactive binding is presented, then it is not authorized (REQ-21).

## Test Plan
- **Level:** integration; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - Valid commit -> accepted, digest stable after checkout edit
  - No revision / unreachable / not a descendant of base -> blocked
  - Printed digest equals inspected digest
  - Two owning repositories -> blocked
- **Edge cases:** Commit equal to the recorded base, commit on a branch not integrated, abbreviated commit, revision in suffix differing from decision, oldest common base among several leaves.
