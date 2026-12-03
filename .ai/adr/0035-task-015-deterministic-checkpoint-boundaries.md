# ADR-0035: Decisions for Task 015 — Deterministic checkpoint boundaries

## Status

Accepted

## Date

2026-12-03

## Related Task

- [Orchestrator overhead](../tasks/completed/task-015-orchestrator-overhead/state.md)
- [Checkpoint workflow integration](https://github.com/AlekseiChirkov/orchestrail/pull/222)
- Related files include `scripts/controller-step.py`, `workflows/spec-run.md`, and the checkpoint and delta rules.

## Summary

Keep checkpoint decisions and writes with the Orchestrator. A read-only helper observes facts, composes self-digested records, renders closed delta operations as explicit patches, and verifies receipts for a single-repository run. The task retains private checkpoint evidence through archival.

## Context

The review workflow repeats repository and task reads around worker handoffs. It must preserve test-first history, independent validation, existing reporting and worktree ownership. Repository-owned tracking policy and the existing manual route continue to govern every unsupported or unavailable helper case.

## Decisions

### Decision 1: Observe and verify checkpoint evidence through a read-only helper

**What was decided:**
Use a Python standard-library CLI with separate observation, attempt, composition, render, receipt, reconciliation, and summary commands. Bind each event to its active attempt, exact report, role, branch, and observed repository facts. Preserve the string block target in each structured operation and identify the source block using its separate numeric index.

**Why:**
One source of checkpoint facts and exact preconditions lets each stage detect duplicate, superseded, incomplete, and manually completed work. A receipt verifies the actual effects at the boundary.

**Alternatives:**
A mutating state tool or a general patch interface would expand ownership and could bypass existing commit and review gates. Replaying all handoffs by hand would preserve the repeated reads.

**Consequences:**
The Orchestrator applies only allowed deltas after policy and bytes agree. A rejected event preserves its evidence. Resume handles recorded branch evidence before choosing another action.

**Related files:**
- `scripts/controller-step.py`
- `rules/contract-delta-operations.md`
- `rules/contract-delta-policy.md`

### Decision 2: Publish an immutable task-local journal

**What was decided:**
Record attempts before worker dispatch. Save each report, checkpoint message, proposal, and receipt once under the ignored checkpoint journal. Use a portable hard link that preserves existing journal entries and conflict evidence. A declared stop reports the event identifier, exit status, and every reason code. The patch retry stops with “Checkpoint patch failed twice; reconcile current bytes before resuming.” A branch, commit, and checkpoint journal remain available for recovery.

**Why:**
Immutable receipts let interruption recovery distinguish a pending action from an effect that already happened. Conflicting bytes retain their provenance for the next decision.

**Alternatives:**
Replacing an existing record would erase evidence. Automatically replaying an unknown boundary could repeat a staged change or commit.

**Consequences:**
A successful helper boundary requires a saved receipt. The checkpoint directory is private in its active and archived locations, including its recovery snapshot. The archive preserves raw checkpoint report bytes.

**Related files:**
- `rules/contract-checkpoints.md`
- `rules/contract-checkpoint-stops.md`
- `rules/contract-checkpoint-manual.md`
- `scripts/finalization_archive.py`

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Can the helper cover multi-repository runs? | Keep the repository-set manual route. | Each existing repository continues to own its own Git boundaries. |
| How are non-file requests fulfilled? | Retain their action in the proposal and follow the existing post-receipt flow. | Resume measures file effects without repeating a request. |
| Were reductions in tokens, cost, or duration measured? | No token, cost or time saving has been measured. Comparisons belong to spec 012 and its Golden Runs measurement framework. | Report observed verification and counts only. |

## Rejected Options

- AUD-08-045 declined. Removing compression checkpoints would require changes to execution and fix-execution workflows outside this delivery. A compression request on the helper route uses the existing shared-state pass and needs no extra pass.
- AUD-08-046 declined. The validator's local `notes:` field may mirror proposal details. Structured append keeps the task's Improvement Proposals section as the only shared location, and the worker delta change does not remove its own notes.

## Implications for Future Work

Keep the single-writer model, exact commit and blob checks, and independent validation when extending checkpoint behavior. Preserve prior results and bytes when adding later actions. Keep performance comparison evidence in its dedicated measurement workflow.

## Verification

Verified on 2026-12-03. Independent review passed 150 controller and 87 instruction
tests after workflow integration. The archival regression then passed with exact raw
checkpoint links in the completed task and the recovery snapshot. The delivery task
records the independent review of the final candidate.
