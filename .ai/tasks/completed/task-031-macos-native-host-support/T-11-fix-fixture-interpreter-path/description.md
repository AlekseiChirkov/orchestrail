## Goal
Fixture subprocesses in `scripts/check-context-tiering.py`, `scripts/check-controller-step.py`
and `scripts/check-context-pack.py` find the prerequisite Python 3.11+ instead of the system
`/usr/bin/python3` 3.9 on macOS, while Linux keeps its results.

## Context
- Dependencies: T-10 (stack parent only).
- Constraints: Issue List #4 (important, AC-16). Pins at `scripts/check-context-tiering.py:406`,
  `scripts/check-controller-step.py:31,112,255,3100,3115,3366`, `scripts/check-context-pack.py:123,772,1387,1517`;
  `measure-context.sh` exits 3 under Python 3.9 so ReferenceDeploymentTests fail 5/5 on macOS.
- Reason: one fixture-environment concern across three suites; classified shared.

Off-limits: putting arbitrary user PATH entries into fixtures (keep the fixtures hermetic:
only the directory of the running interpreter and of required tools ahead of `/usr/bin:/bin`).

## Scope
- **In scope:** fixture `PATH` construction in the three suites.
- **Out of scope:** product scripts.
- **Target files:** `scripts/check-context-tiering.py`, `scripts/check-controller-step.py`, `scripts/check-context-pack.py`.

## Steps
1. Run the three suites on macOS under the stock PATH and record failures caused by Python 3.9 (RED).
2. Prepend the running interpreter's directory (`sys.executable`'s parent) to the pinned fixture PATH.
3. Rerun the three suites on macOS stock PATH and in a Linux container.

## Acceptance Criteria
- On macOS stock PATH, the three suites report no failure caused by the system Python version.
- On Linux, the three suites' results equal main.

## Test Plan
- **Level:** integration (existing suites).
- **Scenarios:** macOS stock PATH → suites pass; Linux → unchanged.
- **Edge cases:** interpreter already in `/usr/bin` (no duplicate harm).
