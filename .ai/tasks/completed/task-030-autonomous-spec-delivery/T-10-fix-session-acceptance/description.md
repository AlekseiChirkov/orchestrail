# Verify the current delivery session acceptance routes

## Goal
Report verified complete and blocked deliveries, retain the accepted RED checkpoint
through scoped decisions, and refuse incompatible provider rules before mutations.

## Context
- Dependencies: T-06, T-09
- Constraints: Preserve the owner-approved scope, active account permissions and branch rules.

## Scope
- **In scope:** Session report, draft policy preflight, and canonical RED checkpoint binding.
- **Out of scope:** Live deployment or new hosting permissions.

## Steps
1. Exercise the placement and evidence of each gate in a disposable repository.
2. Verify the three-PR success and the real pre-review refusal through the session.

## Acceptance Criteria
- Exact terminal evidence, retained RED commits and protected branch rule refusal pass.

## Test Plan
- **Level:** smoke
- **Scenarios:** Controlled provider data, real Git history and real checkpoint and Finalization helpers.
