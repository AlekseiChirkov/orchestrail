# Define context packet consumption rules

## Goal

Define context packet consumption rules within the documented packet interface and workflow constraints.

## Context

- Dependencies: T-02.
- Constraints: One sequential branch and one independent validation boundary. The coordinator alone owns commits and shared records.

Off-limits: Weaken frozen assertions, change checkpoint semantics, alter protected sections, perform paid evaluation, or expand the feature beyond the specified context contracts.

## Scope

- **In scope:** Add the exact consumption, receipts, fallback, expansion, epoch, design-basis and trust contract. Use the rule owners delivered by instruction tiering and preserve the atomic bootstrap outside the specified insertion and any separately recorded equivalent framing compaction.
- **Out of scope:** Other leaves and unrelated changes.
- **Target files:** rules/contract-context.md, rules/contract-workflow-context.md, rules/bootstrap-atomic-execution.md, rules/bootstrap-atomic-validation.md, rules/contract-orchestration-roles.md, rules/contract-orchestration-state.md, docs/audits/2026-11-25-rule-migration-map.md, scripts/check-context-pack.py

## Steps

1. Write and observe failing standalone acceptance or text-contract tests.
2. Implement the scoped change while preserving prior verified behavior.
3. Run the new and existing applicable checks and report exact evidence.

## Acceptance Criteria

- Satisfy the named acceptance criteria for this slice: AC-03 text, AC-15 rule, AC-17, AC-28 and AC-32–AC-34.
- The eight anchored packet lines and seven note patterns occur verbatim in the on-demand rule.
- Reversing the clause leaves the canonical bootstrap bodies equal to base, and both delivered word-count constraints pass.

## Test Plan

- **Level:** contract and integration.
- **Scenarios:** AC-03 text, AC-15 rule, AC-17, AC-28 and AC-32–AC-34.
  - The eight anchored packet lines and seven note patterns occur verbatim in the on-demand rule.
  - Reversing the clause leaves the canonical bootstrap bodies equal to base, and both delivered word-count constraints pass.
- **Edge cases:** Absent, invalid and changed inputs and concurrent publication where applicable.
