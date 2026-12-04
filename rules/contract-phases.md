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

**Leaf:**
```
T-XX | <name> | atomic-tests: <status> | atomic-execution: <status> | atomic-validation: <status>
  last_action: <one line — what was done last>
  target_files: <comma-separated list of files modified, test files included — required, write even if empty>
  blocker: <none | description of blocker>
  notes: <key decisions or deviations — required, write even if empty>
  repo: <participating repository directory name — multi-repository orchestrated mode only>
  branch: <branch name — orchestrated mode only>
  base_branch: <branch this one was cut from — orchestrated mode only>
  base_commit: <sha of the branch point — orchestrated mode only>
  commits: <ordered, comma-separated full SHAs — orchestrated mode only>
  pr: <canonical GitHub pull request URL or none — orchestrated mode only>
```

Repository set line: `- repo: <directory name under the project root> | base_branch: <local base branch>` — one line per participating repository, in declaration order; written once by `/discovery` from the set `/spec-run` supplies, never edited by another workflow.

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

**Mandatory for every phase invocation.** Before reading any codebase file or modifying any project file, load `.ai/` context using the phase-specific rule skill:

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

Read the declared capability records in the always-on instructions. Treat `no`, `unknown`
or an absent record as unavailable. At dispatch, even a declared `yes` requires the
session to expose the tool and permission to use it. Check without network probing.
Require new evidence when a record changes. Use the listed fallback or stop before any
side effect when a required mechanism is unavailable. Report only mechanisms the run
actually uses.

| Behaviour | Workflow | Requires | Without it |
| --- | --- | --- | --- |
| Orchestrated run with Implementer, Validator and Arbiter workers | `spec-run` | `sub-agents`, `agent-messaging`, `git` | Stop before Step 0 and use `/pipeline <task-directory>`. |
| Parallel children | `spec-run` | `worktrees`, `concurrent-sub-agents` | Run sequentially and record the reason while parallel support is unavailable. |
| Devil's Advocate critic | `spec-draft` | `sub-agents`, `agent-messaging` | Review inline and record `critic: inline`. |
| Model-specific worker for a leaf | `atomic-execution`, `execution-execute` | `sub-agents` | Run inline when no explicit switch is required. Stop when the switch is required. |
| Hook-covered step logging | `discovery`, `execution`, `validation`, `finalization`, `pipeline`, `spec-run`, `retro` | `hooks` | Log from the prompt with `note: approximate`. |
| Autonomous specification delivery | `deliver-spec` | `sub-agents`, `agent-messaging`, `git` | Report unavailable required tools before editing the spec or creating delivery state. |

## Flow tiers

Quick gate: 3 or fewer files, counting test files; apply `contract-flow-tiers`.
