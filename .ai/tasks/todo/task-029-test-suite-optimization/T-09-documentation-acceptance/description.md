## Goal
The delivery revision is documented, its decisions are recorded in an Accepted ADR, and the acceptance record shows three consecutive qualifying runs within 900 s with no coverage violation under each reference interpreter.

## Context
- type: composite
- children: T-09a, T-09b
- Dependencies: T-08 (every lever applied and the pre-acceptance measurement within the plan).
- Constraints: AC-48's exact procedure (fresh worktree on the owner's machine, two series one after the other, cold start and load wait before each attempt, `/usr/bin/time -v`); a failed qualifying attempt invalidates the revision and restarts both series on a later revision that records the cause and its fix; `scripts/sync.sh` unchanged from the starting revision (REQ-58); the delivery ADR, `.ai/adr/index.md` and `.ai/memory/*` are written by the Orchestrator from returned deltas (`contract-orchestration-state → ## Shared-file discipline`).
- Reason: two components — documentation with its decision record, and the acceptance measurement — whose combined output is a delivery whose documented numbers and procedure match the measured acceptance evidence.

Off-limits: inherited task Off-limits; changing `scripts/sync.sh` or the runbook `test:`/`lint:`/`build:` keys; claiming any saving or cost (G8).

## Scope
- **In scope:** REQ-55–REQ-58 and REQ-67 evidence; the acceptance record and its index line.
- **Out of scope:** further optimization (a failing acceptance attempt returns to root-cause analysis and a fix before a new series).
- **Target files:** union of T-09a and T-09b target files.

## Steps
See children: T-09a (documentation and decision record), T-09b (acceptance measurement and record).

## Acceptance Criteria
- The measured values and the measurement procedure stated in `.ai/context/runbook.md`, `scripts/README.md`, `docs/USAGE.md` and `docs/GOLDEN-RUNS.md` equal those in `docs/analysis/<date>-test-suite-acceptance.md`, and none of those documents claims 34–52 minutes.
- On the same delivery revision, AC-47 holds (documents, Accepted ADR recording D-01–D-06, ADR-0018 status naming it, empty `git diff 1c048be -- scripts/sync.sh`) and AC-48 holds (three consecutive qualifying attempts per reference interpreter, each exit 0, verdict `within` or `within-margin-warning`, empty violations, elapsed ≤ 15:00.00, equal unit statuses).

## Test Plan
- **Level:** integration (executed by `/composite-validation` by reading the documents and record together and re-checking the evidence files against the revision).
- **Scenarios:**
  - Documents vs record → identical numbers and procedure; no 34–52 minute claim.
  - Same-revision check → AC-47 and AC-48 evidence both name the delivery revision (the record commit differing only in documentation).
- **Edge cases:** a series interrupted by a busy host (non-qualifying attempts recorded, not counted); a documentation-only follow-up after the measurement.
