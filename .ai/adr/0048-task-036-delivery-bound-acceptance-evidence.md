# ADR-0048: Decisions for Task 036 — Delivery-bound acceptance evidence and invariant acceptance criteria

## Status

Provisional

## Date

2026-12-15

## Related Task

- Task: 036 (`.ai/tasks/todo/task-036-delivery-bound-acceptance-evidence/`)
- Related pull request: not recorded
- Related files: `scripts/finalization_evidence.py`, `scripts/phase-finalize.py`, `scripts/lint-instructions.py`, `scripts/check-phase-finalize.py`, `scripts/check-lint-instructions.py`, `workflows/composite-validation.md`, `workflows/finalization.md`, `rules/contract-git-finalization.md`

## Summary

Finalization accepts a composite's recorded integration verdict only when its binding equals the subject computed from the recorded revision, and never re-runs criteria. Acceptance criteria are authored as invariants or explicitly marked pinned or measured. Tasks validated before the binding existed can be closed through an owner-approved, visibly marked retroactive binding.

## Context

A task validated correctly but finalized later was blocked with `composite-incomplete`, because its composites carried a recorded complete verdict and no binding, and re-running criteria on a later tree cannot be honest for snapshots of living artifacts or delivery-time measurements.

## Decisions

### Decision 1: Accept recorded evidence bound to a recorded revision

**What was decided:**
Finalization compares the last binding, with any provenance suffix removed, with the subject computed from the recorded revision and executes no criterion.

**Why:**
Delivery-time measurements cannot be reproduced; post-delivery drift is the regression suite's job.

**Alternatives:**
Re-verify criteria at the recorded revision (not reproducible, would start processes other than `git`); exclude legacy tasks from the check (silently weakens the contract).

**Consequences:**
Fail-closed finalization independent of later integration-branch commits.

**Related files:**
- `scripts/finalization_evidence.py`

### Decision 2: Retroactive binding with owner confirmation

**What was decided:**
A recorded-repository composite with a recorded complete verdict, no binding and no review marker may carry a binding with a provenance suffix, authorized by a single-use owner decision persisted in the journal list `retroactive_bindings`. A branchless composite needs an owner-named commit reachable from the integration branch and descending from its recorded base.

**Why:**
Keeps finalization fail-closed while allowing closure of tasks validated before the binding format existed. The per-kind attestation dict cannot hold several single-use decisions without `source_tips`.

**Alternatives:**
Decision stored as an attestation kind (rejected for the reasons above); warning-only handling (does not prevent recurrence).

**Consequences:**
A visible provenance suffix and a trust limitation record that the verdict was not re-verified.

**Related files:**
- `scripts/phase-finalize.py`

### Decision 3: Criterion kinds enforced at creation time in the instruction suite

**What was decided:**
Criteria are invariant, pinned (`[pinned @ <revision token>]`) or measured (`[measured @ <revision token>]` with a record path); the lint rejects unmarked snapshot patterns and malformed markers in `templates/spec.md` and specifications numbered 036 or higher.

**Why:**
The principles freeze the contract validator's inventory and direct instruction contracts to the standalone suite.

**Alternatives:**
Check in `scripts/validate-contracts.sh` (rejected by the principles).

**Consequences:**
Authoring friction limited to new specifications; marker escape hatch.

**Related files:**
- `scripts/lint-instructions.py`

## Questions and Answers

No external questions and answers were recorded during this task.

## Rejected Options

Re-verifying criteria on the recorded revision; excluding legacy tasks from the binding check; a warning-only authoring rule.

## Implications for Future Work

Leaf review evidence and native-format bindings of branchless composites remain tree-based and may need a follow-up.

## Verification

Not yet verified — decision recorded before implementation completed.

## References

- Task: 036
- Pull request: not recorded
- Related documents: `.ai/specs/036-delivery-bound-acceptance-evidence.md`
