# Inspect archived relocations

## Goal
Resolve the recorded archived task and specification through inspect-only, independently verified relocation evidence.

## Context
- Dependencies: —. The stack preserves the preceding verified source and check surfaces.
- Constraints: REQ-73 / DM-21 fixes the exact four aliases and provenance commits. Preserve journal schema, identity, lock, authorization, snapshots, refs, and completion status.
- Reason: Prove relocation evidence → resolve inspect aliases → verify unchanged journals.

Off-limits: Prior phase evidence, real harness destinations, frozen check identities,
historical task and journal bytes, and authorization or protected-status behavior.

## Scope
- **In scope:** Resolve the recorded archived task and specification through inspect-only, independently verified relocation evidence.
- **Out of scope:** Live deployment, task cleanup, compatibility aliases, and subsequent specifications.
- **Target files:** `scripts/phase-finalize.py`, `scripts/finalization_archive.py` or a focused adjacent proof reader, finalization acceptance suite, `scripts/README.md`

## Steps
1. Write isolated acceptance cases for old and current task/spec selectors, exact success payload, and byte-identical journal and snapshots.
2. Verify the evidence schema and bounded regular-file input. Use the existing safe-path logic and independently verify ancestry, tree identity, tracked files, current spec blob, and historical snapshot provenance.
3. Connect proof to the existing inspect path only. Refuse mutating aliases and preserve all behavior for ordinary selectors.
4. Replay existing finalization fixtures and verify the recorded historic relocation with a temporary copy of its local journal.

## Acceptance Criteria
- AC-54: Either exact old or current selector with complete evidence returns the same verified journal and current paths with `relocation: verified-read-only`. The journal, snapshots, refs and completion bytes match before and after.
- AC-54: Missing, forged, stale, mismatched or ambiguous evidence fails closed. A mutating alias returns `relocation-inspect-only`, including after a successful inspect.

## Test Plan
- **Level:** unit, integration, contract
- **Scenarios:** Inspect both selectors in disposable repositories. Mutate evidence identity, digest, task/spec bytes, ancestry and file inventory one at a time, including symlink and extra-file cases, and compare output and bytes.
- **Edge cases:** Missing, ambiguous, legacy, relocated or otherwise invalid inputs at each affected boundary.
