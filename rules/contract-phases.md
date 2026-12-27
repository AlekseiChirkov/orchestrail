---
description: Preserve the canonical workflow status vocabulary and progress formats.
load: on-demand
---

## Canonical Status Formats

**Task:**
```
spec_path: <path-to-spec>
flow: quick | full

## Phases
- discovery: not-started | in-progress | complete
- execution: not-started | in-progress | complete
- validation: not-started | in-progress | complete
- finalization: not-started | in-progress | complete
```

Status values for `## Phases` entries: `not-started` | `in-progress` | `complete`.

**Leaf:**
```
T-XX | <name> | atomic-tests: <status> | atomic-execution: <status> | atomic-validation: <status>
  last_action: <latest action, one line>
  target_files: <required, possibly empty comma-separated modified paths including tests>
  blocker: <none | description of blocker>
  notes: <decisions or deviations — required even if empty>
  repo: <participating repository directory name — multi-repository orchestrated mode only>
  branch: <branch name — orchestration only>
  base_branch: <parent branch — orchestration only>
  base_commit: <branch-point SHA — orchestration only>
  commits: <ordered, comma-separated full SHAs — orchestration only>
  pr: <canonical GitHub pull request URL or none — orchestration only>
```

Repository set line: `- repo: <directory name under the project root> | base_branch: <local base branch>` — `/discovery` writes one immutable line per repository in `/spec-run` declaration order.

Status values for atomic-execution / atomic-validation: `not-started` | `in-progress` | `complete` | `blocked` | `skipped` | `failed`.
Status values for `atomic-tests`: `not-started` | `red` | `pinned` | `green` | `n-a` | `failed`.

**Composite:**
```
[composite] T-XX | <name> | rollup: <status> | integration-validation: <status>
  children: T-XXa, T-XXb, T-XXc
  blocker: <none | description of blocker>
  notes: <classifier rationale — which signals fired, why nested>
```

Status values for `rollup`: `not-started` | `in-progress` | `done` | `blocked`.
Status values for `integration-validation`: `not-started` | `in-progress` | `complete` | `failed`.

Tool-managed field state_receipts: <operation_id>#<16-hex digest>, … — at most 20 entries, oldest first; written only by scripts/state-tool.py; never edited or removed by hand or by /compress-state.
At creation, place after the last known field (`pr:` or `notes:`); later additions do not move it.

**Backward compatibility:** a block without a `state_receipts:` line is valid.
A missing `atomic-tests:` field means `not-started`; for an in-progress pre-TDD task,
continue without retroactive RED and record `pre-TDD task, TDD step skipped`.

## Context Bootstrap

Load phase-specific `.ai/` context before project reads or edits.

| Phase | Skill | Loaded by |
| --- | --- | --- |
| Discovery | `rule-bootstrap-discovery` | `/discovery`, `/discovery-analyze` |
| Execution | `rule-bootstrap-execution` | `/execution`, `/execution-execute` |
| Validation | `rule-bootstrap-validation` | `/validation`, `/validation-contract`, `/validation-review` |
| Finalization | `rule-bootstrap-finalization` | `/finalization` |
| Atomic Execution | `rule-bootstrap-atomic-execution` | `/atomic-execution`, `/atomic-execution-tests`, `/atomic-execution-implement` |
| Atomic Validation | `rule-bootstrap-atomic-validation` | `/atomic-validation`, `/atomic-validation-check` |

## Rule references

A reference to rule `<name>` resolves to skill `rule-<name>` on every supported harness.

## Capabilities

Treat `no`, `unknown` or absent capability records in always-on instructions as
unavailable. At dispatch, declared `yes` still needs a session tool and permission.
Check without network probing; changed records need new evidence. Without a required
mechanism, use the listed fallback or stop before side effects. Report mechanisms used.

| Behaviour | Workflow | Requires | Without it |
| --- | --- | --- | --- |
| Orchestrated run with Implementer, Validator and Arbiter workers | `spec-run` | `sub-agents`, `agent-messaging`, `git` | Stop before Step 0. Restore capability or use an eligible standalone phase. |
| Parallel children | `spec-run` | `worktrees`, `concurrent-sub-agents` | Run sequentially and record why parallel support is unavailable. |
| Devil's Advocate critic | `spec-draft` | `sub-agents`, `agent-messaging` | Review inline and record `critic: inline`. |
| Model-specific worker for a leaf | `atomic-execution`, `execution-execute` | `sub-agents` | Stop for required explicit switches. Otherwise run inline. |
| Policy- or escalation-chosen reasoning effort for a spawned worker | `spec-run`, `atomic-execution`, `execution-execute` | `sub-agent-effort` | Apply the standalone recommendation gate only where permitted. Otherwise omit effort and record the decision, or stop at a declared floor or policy guard. |
| Hook-covered step logging | `discovery`, `execution`, `validation`, `finalization`, `spec-run`, `retro` | `hooks` | Log from the prompt with `note: approximate`. |
| Autonomous specification delivery | `deliver-spec` | `sub-agents`, `agent-messaging`, `git` | Report unavailable required tools before editing the spec or creating delivery state. |

## Flow tiers

Quick gate: 3 or fewer files, counting test files; apply `contract-flow-tiers`.
