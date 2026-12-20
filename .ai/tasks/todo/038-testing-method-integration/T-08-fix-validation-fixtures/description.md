## Goal
Restore the frozen validation suite against the reviewed delivery entry points.

## Context
- Dependencies: T-07. The combined check failed the bound session fixture and two validator inventory groups.
- A synthetic commit is not a readable Git base. The executable source review pins cover all imported delivery code.
- Keep original assertions, resource constraints and guard coverage.

## Scope
- **In scope:** Supply a valid baseline to the existing bound model session fixture. Review all changed classified dependencies and refresh exact runtime hashes and lexical resource evidence.
- **Out of scope:** Relaxing policy admission, bypassing any guard, dropping checks, deploying, or changing model behavior.
- **Target files:** scripts/check-testing-validation.py, tests/model-plan.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json

## Steps
1. Capture the failures in standalone regression coverage.
2. Restore the fixture using a real disposable Git commit and review affected source dependencies.
3. Refresh reviewed inventory evidence and rerun the affected groups.

## Acceptance Criteria
- The original bound session test exercises its authority assertions on an actual Git baseline.
- Guarded dependencies and the exact runtime oracle pass without weakened checks or broader exemptions.

## Test Plan
- **Level:** integration, contract
- **Scenarios:** Run the original bound session test, guard and inventory oracle against the changed sources. Exercise the existing negative mutation contracts.
- **Edge cases:** Preserve rejected cross-task requests, drift and unknown commands.
