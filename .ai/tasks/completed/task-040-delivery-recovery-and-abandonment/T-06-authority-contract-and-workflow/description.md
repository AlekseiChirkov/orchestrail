## Goal
The delivery authority rule and the `/deliver-spec` workflow state the recovery and abandonment contract: blocker discovery before binding, owner authorization naming the prior record for recovery including scoped child handoffs, explicit confirmation and reason for abandonment, and the retained fail-closed exclusion for uncertain provider effects.

## Context
- Dependencies: T-05
- Constraints: Rule and workflow text stay within the instruction size and tiering budgets; existing assertions of `scripts/check-delivery-workflows.py` stay intact; canonical definition lives in `rules/contract-delivery.md`, the workflow only points to it; no pipeline identifiers or spec numbers in product text.
- Reason: One component: canonical rule text and workflow wiring (Contracts & Interfaces authority update).

Off-limits: No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened; the unit inventory of `scripts/check-run-tests.py` and the frozen inventory of `scripts/validate-contracts.sh` are unchanged (new cases go into existing registered check scripts); the exclusive writer lease and the fail-closed provider reconciliation contract are not weakened; no repository merge policy, provider protection or history is changed; no Git write command, push or provider call is made by any helper under test; existing `/deliver-spec` invocation and resume behavior stays compatible; `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited.

## Scope
- **In scope:** New recovery and abandonment section in `rules/contract-delivery.md`, Guard wording in `workflows/deliver-spec.md`, additive checks in `scripts/check-delivery-workflows.py`, instruction lint and tiering suites kept green.
- **Out of scope:** Session code (T-05), ADR and architecture records (T-07).
- **Target files:** rules/contract-delivery.md, workflows/deliver-spec.md, scripts/check-delivery-workflows.py

## Steps
1. Add failing anchor checks in `scripts/check-delivery-workflows.py` for the new rule section (blocker discovery, live owner authorization naming the prior record, abandonment with reason, REQ-08 prohibition, replay) and the workflow Guard pointer.
2. Write the canonical rule section.
3. Update the `/deliver-spec` Guard to discover blockers before binding and to stop with the recovery and abandonment choices.
4. Run `scripts/check-delivery-workflows.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py` and `bash scripts/validate-contracts.sh` sections for rules.

## Acceptance Criteria
- The rule states that a new delivery request alone does not authorize mutating a different delivery and that recovery needs live owner authorization naming the prior record and scoped child handoffs (REQ-02, Contracts & Interfaces).
- The rule states that abandonment needs an explicit live confirmation and nonempty reason, is prohibited while a provider effect is unresolved, and is terminal but never complete (REQ-06, REQ-07, REQ-08).
- The workflow Guard names blocker discovery before binding and the resume command for the original request (REQ-01, REQ-09).
- Instruction lint and tiering checks pass.

## Test Plan
- **Level:** contract (anchor checks on shipped text) and smoke (lint and tiering suites)
- **Scenarios:**
  - New anchors present in rule and workflow -> pass
  - Existing delivery workflow assertions -> still pass
  - Lint and tiering -> pass
- **Edge cases:** Instruction size limits, duplicate canonical definition, retained non-pipeline wording.
