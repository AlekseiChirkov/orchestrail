## Goal
`test_wall_clock_budget_is_limit_exceeded` in `tests/git-rails.sh` reaches the five-second core
budget without any single fake read approaching the two-second per-read bound, so slow process
start no longer fails it.

## Context
- Dependencies: T-12 (stack parent only).
- Constraints: Issue List #6 (important, AC-13). Fake git sleeps 1.5 s (`tests/git-rails.sh:5095-5100`)
  against `GIT_READ_SECONDS = 2.0` (`hooks/git_rails.py:61`); run 3 of 5 measured 2.104 s < 4.5.
  Editing a shell file under `tests/` requires the validator inventory re-pin (source guard
  exceptions, manifest digest, amendment, oracle).
- Reason: test fixture margin; dedicated because the re-pin exceeds three files.

Off-limits: changing `hooks/git_rails.py` limits; weakening the 4.5 s / 5.9 s assertions.

## Scope
- **In scope:** the fake read duration and command count of that test; validator re-pin.
- **Out of scope:** other git-rails tests.
- **Target files:** `tests/git-rails.sh`, `tests/fixtures/validator-runtime/*`, `tests/validator-runtime-oracle.py`.

## Steps
1. Demonstrate RED: run the test with process start delayed (e.g. a fake git that sleeps 1.6 s,
   modelling 0.5 s start latency) and observe the 2.1 s failure.
2. Shorten each fake read (≈1.0 s) and add enough reads that the total still exceeds the budget.
3. Run `bash tests/git-rails.sh` five times under the stock macOS PATH; re-pin and run the validator.

## Acceptance Criteria
- The test passes in five consecutive `tests/git-rails.sh` runs under the stock macOS PATH.
- Its assertions (`>= 4.5`, `< 5.9`, deny `limit-exceeded`) are unchanged.
- Full validator `Failed: 0` with re-pinned guard and oracle.

## Test Plan
- **Level:** integration.
- **Scenarios:** five consecutive runs → pass; added start latency of 0.5 s → still pass.
- **Edge cases:** loaded host.
