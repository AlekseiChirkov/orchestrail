spec_path: .ai/specs/033-project-task-directory-names.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

## Task Analysis

→ archived to state-archive.md

### Assumptions
- Is code change needed? → No; the spec scopes this to documentation and verification (source: spec A-06, `.ai/memory/state.md` records the behavior implemented).
- Which task directory name applies? → `033-project-task-directory-names`, the shipped default `NNN-<slug>` from the spec's number (source: `rules/contract-spec-phases.md:24-30`, sibling tasks such as `032-finalization-after-stacked-merges`).
- Delivery route → full flow with a single documentation leaf, because a verified delivery child records `flow: full` before any inline contract (source: `contract-delivery → ## Child handoffs`).
- flow: full — gate: 1pass 2pass 3pass 4fail (condition 4 fails: the work is a delivery-child task recorded as full by contract; no quick contract is created).

## Open Questions (batch)
None

## Model Selection
selection: complete
provider: anthropic (Claude Code session; workers spawned through the sub-agent tool)
catalog: absent (`~/.config/orchestrail/model-catalog.md`); no refresh authorized
source root: the Orchestrail checkout named by the delivery caller (`ORCHESTRAIL_HOME` was unset in this session)
fallback: the owner's earlier recorded anthropic fallback `anthropic/claude-opus-5-5`, effort `high` (delegated delivery decision `model-fallback-claude`: the current owner file `~/.config/orchestrail/model-fallback.json` lists only an openai identity, which cannot fill the Claude column, and it was left untouched)
support: unknown — exact identities, context windows and tool bounds of the worker tool not observed in this session
economics: no qualified comparable-task cost evidence; `cost_comparisons` empty
actual execution identity and effort: unobserved
note: no model override is requested at spawn unless eligibility is independently established
- T-01 | model: `claude-opus-5-5` | confidence: preliminary | floor 1, no hard category | scores C1 A1 V2 R1 Ver4 Crit2 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: cfffdfa65cd25023c6f20b4d09a601447acbd1107a42d07a8a7d524b909b999e
  plan_row_sha256: 85f22622240d51ca260fab8d9a39ec828d02e2595f4520c385a0eb7ae7410a03

## Solution Design

### Variants

→ archived to state-archive.md

### Decision
Variant 1. It satisfies the specification's scope and assumption A-06 without touching pinned scripts. adr: not triggered — no architectural decision is made; the naming decision is already recorded in an accepted ADR.

### Scope
#### In
- Roadmap entry, active-work line and one session entry describing the refined specification.
- Running the two existing check scripts as verification.
#### Out
- Any change to workflows, rules, scripts, templates or the validator inventory.
- The two open questions recorded in the specification.

### Rejected

→ archived to state-archive.md

### Off-limits
- `workflows/`, `rules/`, `scripts/`, `templates/` and `tests/` stay byte-identical.
- The text of the refined specification file stays byte-identical.

### Invariants
- The roadmap link to `033-project-task-directory-names.md` keeps its target.
- Existing records for other tasks are not edited.

### Acceptance Criteria
- The three knowledge records describe the refined specification and nothing else changes in tracked source.
- `bash scripts/check-spec-draft.sh` passes and `bash scripts/validate-contracts.sh` shows no failure absent at the starting tip.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Variant 1 | 5 | 5 | 5 | 3 | 5 | 23 |
| Variant 2 | 2 | 3 | 3 | 5 | 2 | 15 |
| Variant 3 | 5 | 5 | 2 | 1 | 5 | 18 |

**Winner:** Variant 1 — the smallest reversible change that records and verifies the delivered specification.
**Anti-overengineering check:** passed (rejected the validator change as exceeding the specification's scope)
**Evidence:** specification assumption A-06 and its Out of Scope list; `.ai/principles/coding.md` validator-inventory freeze; the accepted decision record for project-defined task directory names.

## Decomposition
- decomposition: complete
- subtasks: T-01

## Subtask Progress

T-01 | Record the refined contract | atomic-tests: n-a | atomic-execution: complete | atomic-validation: complete
  branch: docs/record-task-directory-names-contract
  base_branch: main
  base_commit: 0553269f6e11304ecdd41c97c5079518034bf0ee
  commits: 20a38627 docs(specs): refine project-defined task directory names, c66f29dbf7cf3c0098b0f9ee0e57bfabd989394f docs(specs): record the refined task directory naming specification, cb5bdff97a81ef5c45db48114536a15c89124641 docs(records): plan the task directory naming delivery, 55188f4b67daa56a94e74f4309721cdb2917c939 docs(records): close the task directory naming delivery
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/367
  last_action: atomic validation complete — DONE (all five criteria met, no findings); implementation complete — three records updated; check-spec-draft passes; validate-contracts shows only failures in the completed record of an earlier task, untouched here
  target_files: .ai/specs/README.md, .ai/memory/state.md, .ai/memory/progress.md
  blocker: none
  notes: tdd: none — unit, integration, contract and smoke considered; no function, interaction or rule text changes, and the two existing check scripts verify the records; verification: review T-01 check none — unavailable

## Execution Report
- T-01 | Record the refined contract | reviewed | three knowledge records updated in one commit; test level none (documentation records); check-spec-draft passes; full validator shows only failures in the completed record of an earlier task, present at the starting tip and outside this change
- Knowledge updates: `.ai/memory/architecture.md` skipped (no module, interface or flow changed); `.ai/principles/architecture.md` skipped (no decision adopted); `.ai/project_state.md` absent.
- Proposals: none; spec-run retains any proposals for post-delivery review.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|-----------|--------|
| The roadmap link to `033-project-task-directory-names.md` keeps its target. | PASS: the roadmap diff is one line and its link target is unchanged; the state link is unchanged. |
| Existing records for other tasks are not edited. | PASS: `git diff --stat 0553269f..HEAD -- .ai/tasks/completed` is empty; the memory changes are one edited line and one appended entry. |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| The three knowledge records describe the refined specification and nothing else changes in tracked source. | PASS: the leaf commit changes exactly the roadmap entry, one state line and one appended progress entry; no source path changed. |
| `bash scripts/check-spec-draft.sh` passes and `bash scripts/validate-contracts.sh` shows no failure absent at the starting tip. | PASS: check-spec-draft printed `[PASS] spec-draft review contract`. The contract validator's only failure is a nested state-tool test over the completed record of an earlier task; that record is byte-identical to the starting tip, so the failure is inferred to be present there (inference, not a starting-tip run). |

### Off-limits
| Constraint | Status |
|------------|--------|
| `workflows/`, `rules/`, `scripts/`, `templates/` and `tests/` stay byte-identical. | PASS: the diff stat for those five paths over 0553269f..HEAD is empty. |
| The text of the refined specification file stays byte-identical. | PASS: `git diff --stat 20a38627 HEAD -- .ai/specs/033-project-task-directory-names.md` is empty after its refinement commit. |

### Check Findings
No check introduced by this change failed. Recorded for transparency: the nested failure described above predates this task.

verification: review task contract none — unavailable

## Code Review

### Findings
no findings — independent review of the delivered diff: all text is English, no planning identifiers or tool attribution in product text, the progress entry matches neighbouring format, the open questions are not claimed resolved, and recorded commit hashes match the repository. 0 critical, 0 important, 0 optional.

### Summary
The change meets every Acceptance Criterion, Invariant and Off-limits constraint.
verification: review task review none — unavailable

## Issue List

### Approved
None

### Deferred
None

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Deferred
(none)

## Final Verification
verification-record: {"observed_at": "2026-12-16T12:20:46+06:00", "provenance": "independent task reviewer agent (contract check and code review), separate from the implementer; orchestrator-run existing check scripts", "coverage": "whole delivered diff 0553269f6e11304ecdd41c97c5079518034bf0ee..c66f29dbf7cf3c0098b0f9ee0e57bfabd989394f (the refined specification and three knowledge records); the full contract validator ran once on this tree and failed only in a nested state-tool test about the completed record of an earlier task, which this change does not touch (inferred present at the starting tip because those files are byte-identical to it); no source, rule, workflow, script or template changed", "source_tips": {".": "c66f29dbf7cf3c0098b0f9ee0e57bfabd989394f"}, "commands": [{"argv": ["bash", "scripts/check-spec-draft.sh"], "exit_code": 0, "stdout": "[PASS] spec-draft review contract", "stderr": ""}, {"argv": ["bash", "scripts/validate-task.sh", ".ai/tasks/todo/033-project-task-directory-names", "--phase", "execution"], "exit_code": 0, "stdout": "Passed: 19 Failed: 0 Skipped: 2", "stderr": ""}]}
earlier-failed-attempt: `bash scripts/validate-contracts.sh` exited 1 on this tree (one nested state-tool test; its sub-failures concern the completed record of an earlier task: stale composite integration evidence and a missing Spec Sync record); it is preserved here separately and is not part of the verified commands.

## Spec Sync
sync: complete
synced_at: 2026-12-16T12:35:00+06:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/033-project-task-directory-names.md
note: every requirement and criterion is delivered as written (spec-was-right): the specification documents behavior already shipped and its proposed extra smoke assertions are labelled proposed, not delivered, in the specification itself; its two open questions remain open non-blockers; no completion marker was added to the specification, keeping its text byte-identical as the task contract requires and following the delivered specs 030 to 032
