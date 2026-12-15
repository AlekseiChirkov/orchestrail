## Goal
A recorded-repository composite validated before the binding existed can be closed through an owner-approved, visibly marked retroactive binding that stays fail-closed, is reported and journaled, and still passes the archive audit.

## Context
- type: composite
- children: T-03a, T-03b, T-03c, T-03d
- Dependencies: T-02
- Constraints: A retroactive binding carries the provenance suffix and a single-use owner decision; no review marker may exist; native-mode tasks are excluded.
- Reason: Four independently testable components: authorization, branchless commit validation, journal and result fields, and archive audit.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** the integrated result of the children.
- **Out of scope:** work outside the children's scope.
- **Target files:** scripts/finalization_evidence.py, scripts/phase-finalize.py, scripts/check-phase-finalize.py

## Steps
See children: T-03a, T-03b, T-03c, T-03d

## Acceptance Criteria
- A task with a retroactive binding and a valid decision passes `inspect`, `prepare` and the archive audit end to end, and the result and journal report the binding with a trust limitation that the verdict predates the binding.
- Every defect of the decision (missing, other task or composite, different digest, reused id, native mode, non-pass note, review marker, invalid commit, several repositories) blocks with `retroactive binding is not authorized`, and a task moved to the completed location keeps passing under the same rules (REQ-10 to REQ-13, REQ-16, REQ-17, REQ-20, REQ-21).

## Test Plan
- **Level:** integration (executed by `/composite-validation`); run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - Prepare a task with a valid decision then move it to completed and audit -> pass
  - Break each decision property in turn -> blocked, not authorized
- **Edge cases:** Retried finalization repeating a decision id, nested composites, two composites with one unauthorized.
