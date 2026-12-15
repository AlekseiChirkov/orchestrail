## Goal
Finalization accepts a revision-bound composite's recorded binding by comparing it with the subject computed from its recorded revision, without executing any criterion, and a later integration branch advance never changes that subject; the helper can also print the binding at an owner-named commit for a branchless composite.

## Context
- type: composite
- children: T-02a, T-02b
- Dependencies: none
- Constraints: Existing bindings keep their meaning; the helper starts no process other than `git`.
- Reason: Two independently testable components: the matching rule and the `--composite-revision` option.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** the integrated result of the children.
- **Out of scope:** work outside the children's scope.
- **Target files:** scripts/finalization_evidence.py, scripts/check-phase-finalize.py

## Steps
See children: T-02a, T-02b

## Acceptance Criteria
- A composite binding in the current format, computed from the recorded revision, is accepted before and after the integration branch advances, with an identical digest, and every subprocess recorded during `inspect` starts with `git`.
- The option that prints the binding at a commit refuses misuse with a usage error and its digest, for a branchless composite, equals the digest the matching rule computes for the same commit (REQ-01, REQ-02, REQ-14, REQ-22).

## Test Plan
- **Level:** integration (executed by `/composite-validation`); run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - Existing finalization suites run unchanged -> green
  - Advance the integration branch and print the subject again -> identical digest
  - Print the binding at a commit and recompute it through the matching path -> equal
- **Edge cases:** Recorded branch deleted after merge, nested composites, selected paths in two repositories.
