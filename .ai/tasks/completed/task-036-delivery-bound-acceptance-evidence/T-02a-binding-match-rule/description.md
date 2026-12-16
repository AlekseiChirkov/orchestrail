## Goal
`check_composite_bindings` compares the last integration binding, with any provenance suffix removed, with the subject computed from the recorded revision and blocks with the stale reason on any difference, while suffix-less bindings keep strict equality and run no criterion.

## Context
- Dependencies: none
- Constraints: Characterize REQ-02 first: if the digest changes when the integration branch advances, the subject computation must change before REQ-01 can hold; the suffix grammar is the one defined in the specification Data Model (trailing ` provenance=retroactive decision=[0-9a-f]{32}(?: revision=[0-9a-f]{40})?$`); a suffixed binding with no authorization supplied blocks with `retroactive binding is not authorized` (fail closed until the authorization child exists).
- Reason: One component: the last-binding matching rule in the helper.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** Suffix parsing, the matching rule (suffix-less equals computed; suffixed compares the stripped part), the distinct reasons `lacks current integration evidence`, `integration evidence is stale` and `retroactive binding is not authorized`, characterization tests for the revision-bound and branchless native-format cases, and the no-subprocess-other-than-git test.
- **Out of scope:** Owner decision rows, eligibility, journal and result fields, archive audit (T-03*), the `--composite-revision` option (T-02b).
- **Target files:** scripts/finalization_evidence.py, scripts/check-phase-finalize.py

## Steps
1. Write characterization tests in `scripts/check-phase-finalize.py`: valid binding accepted with only `git` subprocesses recorded, digest stable after the integration branch gains commits, stale binding for a changed selected path or changed active children, branchless suffix-less binding stale after a selected file changes and accepted after restoring it, a later suffix-less note superseding an earlier suffixed note.
2. Run them with the Docker command; observe which fail for the right reason (a passing characterization of existing behaviour is expected; a failing REQ-02 test selects a subject-computation change before continuing).
3. Add a pure parser that splits a note into computed binding and optional provenance suffix.
4. Rewrite the last-binding comparison in `check_composite_bindings` to compare the stripped part and to raise the three distinct reasons; a suffixed note without authorization raises `retroactive binding is not authorized`.
5. Add the subprocess-recording test asserting the first word of every started process is `git` during `inspect`.
6. Run `scripts/check-phase-finalize.py` and the other finalization suites unchanged and green.

## Acceptance Criteria
- Given a revision-bound composite whose last binding equals the subject computed from its recorded revision, when the helper inspects the task, then it reports no composite failure and every started subprocess has `git` as its first word (AC-01, REQ-01).
- Given a revision-bound composite with a valid binding, when the integration branch gains commits and the helper runs again, then the digest is identical and the evidence is accepted (AC-02, REQ-02).
- Given a last binding, with any suffix removed, computed from different selected paths or active children, when the helper inspects the task, then it blocks with `composite-incomplete` and `integration evidence is stale` (AC-03, REQ-03).
- Given a branchless composite with a suffix-less binding computed from the current checkout, when a selected file changes the helper blocks as stale and with the file restored it accepts (AC-20, REQ-14).
- Given the existing finalization fixtures, when the existing suites run unchanged, then they pass (AC-11, REQ-14).

## Test Plan
- **Level:** integration and unit; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - Valid revision-bound binding -> accepted, subprocess argv log all start with `git`
  - Integration branch advance -> same digest, accepted
  - Changed selected path -> `composite-incomplete` stale
  - Branchless suffix-less binding: edit file -> stale; restore -> accepted
  - Suffixed note without authorization -> `retroactive binding is not authorized`
  - Later suffix-less note after a suffixed one -> later note decides
- **Edge cases:** Recorded branch deleted after merge, spec or task state edited after binding, selected paths in two repositories, composite with `blocker` other than none or rollup not done (existing checks block first).
