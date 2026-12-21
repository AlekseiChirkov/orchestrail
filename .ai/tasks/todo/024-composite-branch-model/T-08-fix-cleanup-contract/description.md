## Goal
Preserve interface coverage for the verified deletion and lease handlers.

## Context
- Dependencies: T-07. Approved issue 1. Staging failed because the old identity assertion still expects the unconditional deletion stub.
- Exclusive resources: none
- Constraints: Keep refusal and authorization coverage intact.
- Purpose: Validate the actual installed handler without broadening permission.

## Scope
- **In scope:** Finalization interface regression.
- **Out of scope:** Production behavior, new permissions and manifest changes.
- **Target files:** scripts/check-finalization-safety.py

## Steps
1. Reproduce the rejected interface identity with the mandatory safety suite.
2. Pin the approved verifier and prove denial without journal authority.
3. Check that the lease and separate Finalization exception remain unchanged.

## Acceptance Criteria
- Both default interfaces and unauthorized deletion refusals pass the mandatory safety suite.

## Test Plan
- **Level:** contract, integration
- **Scenarios:** Exercise SafetyChecks.test_generic_verifier_interfaces_are_preserved and the full standalone suite with verified and missing evidence.
