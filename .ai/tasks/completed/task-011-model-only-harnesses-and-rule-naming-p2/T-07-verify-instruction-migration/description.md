# Integrated migration evidence

## Goal
Produce the independently reviewed migration record and whole-spec verification on the complete post-rename source tree.

## Context
- Dependencies: T-06. The stack preserves the preceding verified source and check surfaces.
- Constraints: DM-20 requires per-section parent digests, exact superseded checks, retained names, documented exceptions and reference repairs, and independent row and tree signoff. Preserve Phase 1 evidence.
- Reason: Check evidence completeness → independently verify integrated tree → record scoped verdicts.

Off-limits: Prior phase evidence, real harness destinations, frozen check identities,
historical task and journal bytes, and authorization or protected-status behavior.

## Scope
- **In scope:** Produce the independently reviewed migration record and whole-spec verification on the complete post-rename source tree.
- **Out of scope:** Live deployment, task cleanup, compatibility aliases, and subsequent specifications.
- **Target files:** `docs/audits/2026-11-25-rule-migration-map.md`, `docs/README.md` and scoped maintenance of isolated acceptance checks if required

## Steps
1. Freeze executable verification for record completeness, protected lines, required heading evidence and source-bound compatibility.
2. Verify all current and deferred criteria in private fixtures, including strict lint, both standalone suites, frozen oracle and validator, isolated deployment replay and finalization suite.
3. Complete and independently validate each migration row and the final reading of the existing audit record. Capture exact revision, checker runtime, fixture provenance and explicit criterion outcomes.
4. Return shared verification and completion deltas for task-level validation. Leave release deployment to the owner.

## Acceptance Criteria
- AC-17/27/30–33/39/42/47–54: Every final criterion and mixed deferred clause has source-bound evidence with zero unexplained failures. Signed per-section and whole-tree evidence covers all migration and supersession records.
- AC-28/35/46: The existing two-phase boundary and completed original file moves are verifiable from records and history; final policies and documentation agree without writing live destinations.

## Test Plan
- **Level:** contract, integration, smoke
- **Scenarios:** Run the complete isolated matrix against the final source, compare frozen inventory and preserved instruction markers, and verify independent review against record contents and Git base.
- **Edge cases:** Missing, ambiguous, legacy, relocated or otherwise invalid inputs at each affected boundary.
