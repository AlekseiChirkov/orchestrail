# Instruction contract guidance and decision record

## Goal
Document the delivered harness, naming, and inventory contracts in the required project knowledge and accepted architectural record.

## Context
- Dependencies: T-05. The stack preserves the preceding verified source and check surfaces.
- Constraints: REQ-33/34 fixes the ADR scope and knowledge surface. Preserve distinct delivery, integration and live deployment evidence. Shared .ai files are parent-owned.
- Reason: Freeze knowledge checks → update guidance and decision → verify complete records.

Off-limits: Prior phase evidence, real harness destinations, frozen check identities,
historical task and journal bytes, and authorization or protected-status behavior.

## Scope
- **In scope:** Document the delivered harness, naming, and inventory contracts in the required project knowledge and accepted architectural record.
- **Out of scope:** Live deployment, task cleanup, compatibility aliases, and subsequent specifications.
- **Target files:** `.ai/memory/architecture.md`, `.ai/context/environment.md`, `.ai/context/integrations.md`, `.ai/context/runbook.md`, `.ai/principles/domain.md`, `.ai/principles/coding.md`, `.ai/adr/` and `.ai/memory/state.md` via Orchestrator deltas

## Steps
1. Check the required knowledge files, terminology and decision references against the current guidance and write a failing contract verification for the missing content.
2. Prepare exact parent-owned deltas for the new contract guidance, including the rollback procedure, adapter, manifest, map, registry and checker paths. The naming waves already own their same-stage retargets to existing guidance.
3. Record the migration as one accepted architectural decision after independent verification. Amend only the applicable portions of the former deployment and runtime decisions.
4. Check guidance against the actual source and verified install stage, then verify exact terms, links and protected knowledge policy.

## Acceptance Criteria
- AC-19: The new accepted ADR, index row and specified scoped changes to earlier index statuses are present. The decision incorporates timed checker verification and actual tool provenance.
- AC-20: All six knowledge files collectively include every required path and concept. The terminology rows and four kinds are present and the legacy integration vocabulary is absent from the specified files.

## Test Plan
- **Level:** contract, integration, smoke
- **Scenarios:** Run isolated Markdown and contract assertions on the six files and decision index, including exceptions and rollback. Compare the paths in the documents with canonical source and staged outputs.
- **Edge cases:** Missing, ambiguous, legacy, relocated or otherwise invalid inputs at each affected boundary.
