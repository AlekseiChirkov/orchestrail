## Goal
`scripts/check-context-tiering.py` `ReferenceDeploymentFixture` copies `scripts/physical-tmpdir.sh`
with `scripts/sync.sh`, so `ReferenceDeploymentTests` deploy again on Linux and macOS.

## Context
- Dependencies: T-08 (stack parent only).
- Constraints: Issue List #2 (critical, Off-limits REQ-13). `ReferenceDeploymentFixture.setUp`
  at `scripts/check-context-tiering.py:3159-3162`; reproduced 4/5 ReferenceDeploymentTests failing
  because `sync.sh` exits 1 before deployment.
- Reason: one fixture; dedicated because critical.

Off-limits: changing `scripts/sync.sh`; weakening assertions.

## Scope
- **In scope:** the fixture's copied file list.
- **Out of scope:** the fixture `PATH` pin (separate fix).
- **Target files:** `scripts/check-context-tiering.py`.

## Steps
1. Reproduce on Linux (container) and record the failing `ReferenceDeploymentTests` (RED).
2. Copy `scripts/physical-tmpdir.sh` into the fixture source with `sync.sh`.
3. Rerun `scripts/check-context-tiering.py` on Linux and the macOS physical-TMPDIR environment.

## Acceptance Criteria
- On Linux, `ReferenceDeploymentTests` report 5/5 passing, matching main.
- No fixture output contains `physical-tmpdir.sh: No such file`.

## Test Plan
- **Level:** integration (existing fixture runs real `sync.sh`).
- **Scenarios:** Linux container → ReferenceDeploymentTests OK.
- **Edge cases:** none beyond the existing fixture.
