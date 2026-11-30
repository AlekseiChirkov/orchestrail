# Canonical workflow commands and compatibility

## Goal
Apply the final command naming stage and validate the complete executable, deployed, and historical compatibility surfaces.

## Context
- Dependencies: T-04. The stack preserves the preceding verified source and check surfaces.
- Constraints: DM-11 is binding. REQ-37 checks required sequential capabilities in order before side effects and REQ-70 preserves journal literals. Update executable names, source references and the published map together.
- Reason: Pin command and compatibility contracts → rename commands last → verify all readers.

Off-limits: Prior phase evidence, real harness destinations, frozen check identities,
historical task and journal bytes, and authorization or protected-status behavior.

## Scope
- **In scope:** Apply the final command naming stage and validate the complete executable, deployed, and historical compatibility surfaces.
- **Out of scope:** Live deployment, task cleanup, compatibility aliases, and subsequent specifications.
- **Target files:** `workflows/`, active readers and callers in `rules/`, `templates/`, `harness/`, `hooks/`, `scripts/`, `tests/`, `docs/` and project guidance, name map, usage table, inventory amendment and audited retention record

## Steps
1. Freeze failing tests for the complete mapped commands, exact invocation paths, capability gate ordering, existing journal compatibility and protected instruction text.
2. Rename and re-point all workflows, invocation lines and active consumers in this last naming stage. Finish the map and usage table without aliases. Update every DM-4 workflow cell and prepare exact Orchestrator deltas for active workflow references in the knowledge scan set in the same wave.
3. Add the specified sequential capability preflight and canonical behavior citations. Preserve single-session fallback and native-logging limitations.
4. Re-point live telemetry names and instruction checks while keeping durable finalization authorization, historical log records and frozen labels readable. Record each retained line and reason.
5. Reconstruct the final frozen inventory, refresh and independently review pins and superseded rows, and verify clean standalone checker, fixture staging, exact invocations and existing journal compatibility.

## Acceptance Criteria
- AC-14/15/21/23/29/30/33/44/47/48: All bindings and documented dispatches use current installed names. The capability refusal checks the first required unavailable key before writes. Standalone lint and the full contract validator have zero failures.
- AC-42/50/51: Existing finalization journals and log records keep their authorization and history, new events use the new workflow name, and the reviewed preservation comparisons and audit defect rows hold.

## Test Plan
- **Level:** contract, integration, smoke
- **Scenarios:** Deploy to an isolated directory, compare paths and bytes, replay capability permutations and legacy authorization, run the independent checklist, and compare exact source and mapped protocols.
- **Edge cases:** Missing, ambiguous, legacy, relocated or otherwise invalid inputs at each affected boundary.
