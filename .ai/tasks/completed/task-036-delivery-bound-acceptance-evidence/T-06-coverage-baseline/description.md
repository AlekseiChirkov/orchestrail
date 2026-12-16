## Goal
The new tests are accounted in `scripts/test-coverage-baseline.json` through the runner's baseline procedure and the runner's coverage comparison reports no violation.

## Context
- Dependencies: T-01, T-02, T-03, T-04, T-05
- Constraints: Only the runner's `--write-baseline` and `--compare-coverage` procedure may change the baseline; the baseline is written from a sequential full run of the clean revision under Linux in Docker; the exact approved-change rules of the runner apply; no test is removed, renamed, skipped or weakened.
- Reason: One component: baseline regeneration and its verification.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** Sequential full run in Docker, baseline write with `--previous`, comparison, and a check that every new test identity is present.
- **Out of scope:** Any code, test or text change outside the baseline file.
- **Target files:** scripts/test-coverage-baseline.json

## Steps
1. Run the full runner sequentially in Docker on the clean integrated tree and keep the report.
2. Run `--compare-coverage` of the committed baseline against that report and observe that it flags only the new tests or reports nothing (the failing starting evidence).
3. Write the new baseline with `--write-baseline REPORT OUTPUT --previous scripts/test-coverage-baseline.json` and install it.
4. Run `--compare-coverage` of the new baseline against the report and confirm no violation.
5. Confirm the new test identities appear in the baseline and the baseline history guard passes.

## Acceptance Criteria
- Given the delivered change, when the runner compares coverage against the baseline, then no coverage violation is reported and the new tests are present (AC-12, REQ-15).

## Test Plan
- **Level:** smoke; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && bash scripts/run-tests.sh --sequential --report-dir /tmp/report && python3 -I scripts/run-tests.py --compare-coverage scripts/test-coverage-baseline.json /tmp/report/report.json'`
- **Scenarios:**
  - Coverage comparison -> empty output, exit 0
  - Every new test identity is in the baseline -> pass
- **Edge cases:** Condition values unknown, previous approved changes preserved, a unit failing in the run (then stop).
