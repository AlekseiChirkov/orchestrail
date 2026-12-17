## Goal
The record, its precedence over the journal and the active-task rule are defined once in the finalization Git rule and the trust-model change is recorded in a new indexed ADR.

## Context
- Dependencies: T-02, T-03, T-04, T-05
- Constraints: One canonical definition (P6); the ADR states the weaker, deliberately accepted trust anchor; no planning identifier reaches the rule text (P8).
- Reason: One component: the canonical rule section and the ADR record.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Rule text and ADR for the record.
- **Out of scope:** Code and tests.
- **Target files:** rules/contract-git-finalization.md, .ai/adr/0049-finalization-record-trust-model.md, .ai/adr/index.md, .ai/memory/architecture.md

## Steps
1. Add failing anchor checks to the instruction-lint or contract validation for the single record definition and the ADR index line.
2. Add a section to `rules/contract-git-finalization.md` defining the record, its path, precedence (record, then journal comparison), the active-task rule and the export gate.
3. Write the ADR (context, decision, rejected alternatives, consequences) and index it.
4. Add the record to the architecture memory finalization paragraph and reader pointers.
5. Run the instruction lint and the ADR-index checks.

## Acceptance Criteria
- Given the change, then `rules/contract-git-finalization.md` contains one definition of the record and `bash scripts/validate-contracts.sh` passes the instruction-lint and ADR-index checks (AC-10, REQ-18).

## Test Plan
- **Level:** smoke (instruction-lint and ADR-index checks through `scripts/validate-contracts.sh` groups); unit and integration are inapplicable because the deliverable is rule and record text with no executable behavior
- **Scenarios:**
  - One definition of the record in the rule -> lint passes
  - ADR indexed -> index check passes
- **Edge cases:** Duplicate definition, dangling reference, planning identifiers in rule text, rule word limit.
