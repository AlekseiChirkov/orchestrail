# ADR-0048: Decisions for Task 036 — Delivery-bound acceptance evidence and invariant acceptance criteria

## Status

Accepted

## Date

2026-12-15

## Related Task

- Task: 036 (`.ai/tasks/todo/task-036-delivery-bound-acceptance-evidence/`)
- Related pull request: not recorded
- Related files: `scripts/finalization_evidence.py`, `scripts/phase-finalize.py`, `scripts/lint-instructions.py`, `scripts/check-phase-finalize.py`, `scripts/check-lint-instructions.py`, `workflows/composite-validation.md`, `workflows/finalization.md`, `rules/contract-git-finalization.md`, `.ai/principles/coding.md`, `templates/spec.md`, `.ai/memory/architecture.md`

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
A composite, with or without `branch:`, that has a recorded complete integration verdict and no binding of its own may carry a binding with a provenance suffix (`provenance=retroactive decision=<id>`, plus `revision=<commit>` for a composite without `branch:`), authorized by an owner decision (an attestation row of kind `retroactive-binding`). Eligibility: `integration-validation: complete`, `rollup: done`, a latest integration note beginning `integration validation passed`, no `verification: review` or `verification: withdrawn` marker anywhere in the state, and a task that is not in native mode; a later suffix-less note supersedes a retroactive one. The authoritative statement is the policy section `Delivery-bound acceptance evidence` of the Git finalization rule.

Single use is enforced across tasks: a decision id found in a journal of another task name is rejected, while the same task may repeat it (retry and the post-archive path). Authorized decisions are persisted in the journal list `retroactive_bindings` and reported under that name in the helper and coordinator results.

For a composite without `branch:`, the helper option `--composite-revision <full commit>` only prints the binding at that commit and checks that the commit exists in the owning repository. The binding itself is authorized by the owner decision plus the `revision=` suffix; at authorization the reader checks that the commit is reachable from the integration branch, descends from (or equals) the recorded base, and that the composite spans exactly one owning repository. Native-mode tasks gain no retroactive binding. The archive audit re-checks the persisted journal rows.

**Why:**
Keeps finalization fail-closed while allowing closure of tasks validated before the binding format existed. The per-kind attestations dict cannot hold several single-use decisions without `source_tips`, so the shipped design stores decisions in the journal list and keeps them out of the attestations dict.

**Alternatives:**
Decision stored as an attestation kind (rejected for the reasons above); warning-only handling (does not prevent recurrence).

**Consequences:**
A visible provenance suffix and a trust limitation in the results record that the verdict was not re-verified.

**Related files:**
- `scripts/phase-finalize.py`

### Decision 3: Criterion kinds enforced at creation time in the instruction suite

**What was decided:**
Criteria are invariant, pinned (`[pinned @ <revision token>]`) or measured (`[measured @ <revision token>]` with a record path); the check in `scripts/lint-instructions.py` rejects unmarked snapshot patterns and malformed markers in the acceptance criteria of `templates/spec.md` and specifications numbered 036 or higher. The authoring rule is `Acceptance criterion kinds` in the coding principles; the readiness gate, decomposition and the composite-validation workflow read it.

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

This record was promoted to Accepted by the task validation. A retroactive decision becomes durable at the first `prepare` of a task (an existing journal is not refreshed with it), and single use is enforced against journals only, so two tasks inspecting one decision before either prepares both pass until the second `prepare` is refused. Leaf review evidence and native-format bindings of branchless composites remain tree-based and may need a follow-up.

## Verification

Implemented and covered by the instruction suite and the finalization helper suites. Independent task validation found every requirement and acceptance criterion implemented and tested, with no critical or important defect; the validator oracle and source guard pins were refreshed for the reviewed evidence script.

## References

- Task: 036
- Pull request: not recorded
- Related documents: `.ai/specs/036-delivery-bound-acceptance-evidence.md`
