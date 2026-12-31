---
description: Reference documentation — pipeline map and command index; not an executable workflow
---

# AI-Assisted SDLC Pipeline

Run Discovery → Execution → Validation as standalone phases or use `/spec-run` for
context-bounded development. After owner integration, invoke `/finalization` separately.
For eligible end-to-end delivery including integration and closure, invoke `/deliver-spec`.
This file is a navigation reference;
workflow headers own invocations, rules own contracts. Do not load the entire reference
as a prerequisite for an individual child.

## How to Pass Task Context

| Operation | Argument |
|---|---|
| New Discovery | Spec path, e.g. `.ai/specs/01-add-oauth.md` |
| Parent phases and children | Task directory, e.g. `.ai/tasks/todo/001-add-oauth/` |
| Atomic execution/validation and their children | Leaf `description.md` path |
| Composite validation | Composite `description.md` path |
| Finalization | Exact task directory or uniquely mapped spec path; only `--dry-run` is optional |

`discovery` owns task naming, multi-phase selection and prefix collision checks.
Resolve `working_dir:` before file operations; umbrella context is relative to the
resolved project. See each command for supported flags.

## Task Structure Types

Canonical classifier: `protocol-subtask-classifier → ## Autonomous Subtask Classifier`.

| Type | Shape and execution |
|---|---|
| **1 — Flat** | Dependency-ordered leaves, one atomic cycle per leaf. |
| **2 — Nested** | Composite container with leaf children; integrate after every child is reviewed. |
| **3 — Vertical re-sliced** | Shared-contract tracks become capability producer→consumer leaf pairs; extract common setup once. |

Only Type 2 creates a composite parent. Depth is capped at two: children are always
leaves. Classifier decisions and dependencies are explicit in the plan.

## File Structure

```text
.ai/
  specs/<NN>-<slug>.md                 original task statement
  memory/{architecture,state,progress}.md
  principles/                         constraints and domain language
  adr/index.md                        decision index
  context/                            runbook, integrations, environment
  tasks/todo/<task-name>/         project convention, default NNN-<slug> with -p<N> for phases
    state.md                          phase markers, decisions, progress blocks
    plan.md                           subtasks, dependencies, strategy
    state-archive.md                  archived verbose Discovery evidence
    T-XX-<slug>/description.md         leaf or composite contract
    T-XXa-<slug>/description.md        composite child: sibling directory
    T-XX-fix-<slug>/description.md     top-level validation fix
    T-XXc-fix-<slug>/description.md    composite fix sibling
  tasks/completed/                    completed task records
```

There is no state or plan inside subtask directories. Progress lives in parent state.
Leaf descriptions have six sections: `## Goal`, `## Context`, `## Scope`, `## Steps`,
`## Acceptance Criteria`, `## Test Plan`. Composite descriptions declare `type: composite` and integration criteria;
pass them to composite validation, never atomic execution. Specification changes after
Discovery follow the authorized reconciliation/completion exceptions; implementation
never rewrites requirements to hide a failure.

The [testing skills](TESTING-METHODS.md) apply automatically only under v1.
Use `/test-method-select` before test design, `/test-method-review` for
independent challenges and verdicts, and `/test-method-evidence` before
implementation and closure. An explicit standalone request creates advisory
records without publication authority. Disabled hooks write no method records.
The earlier unconditional recording proposal is superseded. Run comparisons
separately with `/test-method-pilot`.

## Phase 1 — Discovery

`/discovery <spec-path> [--step-by-step] [--phase N]`

Autonomous by default, with research-backed assumptions and scored design decisions.
`--step-by-step` enables review pauses. Orchestrated mode reserves class-B intent
questions for the batch gate. The phase resolves task state, then runs analysis →
decomposition → design → finalization; quick tasks skip decomposition/design/archive.
Outputs: contract and phase markers in state, plus plan and descriptions for full tasks.

For `/spec-run`, `/execution` and `/execution-execute`, use `--sequential`
to prevent overlap or `--max-workers N` to cap the number of workers.
Both shipped profiles currently run sequentially. See the
[qualification and recovery guide](PARALLEL-EXECUTION.md).

## Phase 2 — Execution

`/execution <task-directory>`

Require Discovery complete. For each ready leaf run atomic execution, then independent
atomic validation; resume `done` leaves at validation. Composite containers run no
implementation cycle. Finalize the execution report and proposal decisions before
marking the phase complete. Quick tasks use inline TDD against their quick contract.

## Phase 3 — Validation

`/validation <task-directory>`

Require Execution complete. Verify contract → review code → decide issues → create and
execute approved fixes → finalize, record qualifying decisions and reconcile the spec.
Quick tasks retain contract/review/approval but use inline repairs. Failed invariants or
Off-limits always stop. A deferred item remains visible; it is never reported as delivered.

### Scoped verification

Leaf, task and composite reviewers follow `contract-verification`. They run every defined
check, prepare the coverage plan, inspect the required surface and publish a review record
before recording a verdict. Content-bound receipts may reuse checks explicitly opted in by
the project; they preserve the original outcome, including failures. The independent review
and the separate leaf GREEN audit remain required. Only the `standard` tier is implemented.

A finding-led recheck answers every open finding and freshly inspects the fix diff and
required obligations. Changes to an interface or shared invariant, unknown impact, or a
helper-required expansion restore full review; composites always receive full review of
the combined tree. Missing history or an unavailable or disabled helper also means full
review. Failed checks remain findings, and unusable execution evidence blocks publication.
See the [operating guide](USAGE.md#scoped-verification) for opt-in, commands, provenance,
output handling, and the distinction between safe preflight fallback and a blocked check.

## Finalization — after owner integration

`/finalization <task-directory|spec-path> [--dry-run]`

Close one independently validated task after every original recorded branch/stack is
proven integrated. Ordinary invocation authorizes mandatory task-scoped safe cleanup;
there are no children or other public flags. Required deterministic helpers preserve
original snapshots, command failures/retries, recovery packs and locked revision-checked
journals outside moving artifacts. Git mutations stay explicit under
`contract-git-finalization → ## Finalization Git ownership`.

Report Validation, integration, checkout, cleanup, knowledge, archival, audit and deployment
separately. Archive the task losslessly and only an eligible whole spec; unfinished phases
retain the active spec. Post-archive audit verifies state, manifests and links. Untracked
consumer/umbrella metadata stays local. Deployment is unverified without dated revision and
environment proof; required deployment without that proof blocks closure. Dry-run writes
no output files, state, Git data or telemetry. Existing parents only suggest this command.

## Atomic Workflows

```text
/atomic-execution <leaf-description>
  /atomic-execution-tests → /atomic-execution-implement → /atomic-execution-finalize
/atomic-validation <leaf-description>
  /atomic-validation-check → /atomic-validation-propose → /atomic-validation-close
```

Test-first execution: establish RED before GREEN, or admitted characterization (`pinned`)
before preservation work. `none` needs the recorded gate justification. The frozen test
set cannot be deleted, skipped or weakened to pass. Canonical process: `contract-tdd`.
Once all children pass review and any required local integration, the composite receives independent validation. Approved
integration fixes are new sibling leaves and keep the composite open until rechecked.

## Status Glossary

Canonical fields and vocabulary: `contract-phases`; translations and protection:
`contract-state-files`. Distinguish plan status from atomic fields:

| Record | Meaning |
|---|---|
| `atomic-tests: red / pinned / green / n-a / failed` | Observed test evidence, characterization baseline, success, justified absence, or failure to establish valid evidence. Missing field reads `not-started`. |
| Plan `done` | Execution complete; validation still pending. |
| Plan `reviewed` | Execution and validation complete. |
| Composite `reviewed` | All children reviewed and `integration-validation: complete`. |
| `composite-reviewed` | Execution-report summary: children and integration passed. |
| `composite-blocked` | Execution-report summary: a child is blocked. |
| `composite-stalled` | Execution-report summary: reviewed children lack completed integration validation. |

Never copy a plan `done` value into an atomic-status field. Field names, protected lines,
status transitions and backward compatibility come from the canonical rules.

## Child Workflows (Direct Step Access)

Children are callable independently and perform their phase bootstrap when no parent
has loaded context. Their Guards detect completed work before overwrite.

| Group | Commands in execution order |
|---|---|
| Discovery | `/discovery-analyze`, `/discovery-decompose`, `/discovery-select-model` (full flow), `/discovery-design`, `/discovery-finalize`, `/discovery-archive` |
| Execution | `/execution-execute`, `/execution-finalize` |
| Atomic execution | `/atomic-execution-tests`, `/atomic-execution-implement`, `/atomic-execution-finalize` |
| Atomic validation | `/atomic-validation-check`, `/atomic-validation-propose`, `/atomic-validation-close` |
| Composite integration | `/composite-validation` |
| Validation | `/validation-contract`, `/validation-review`, `/validation-issues`, `/validation-create-fixes`, `/validation-classify-fixes` (always called by fix creation), `/validation-execute-fixes`, `/validation-finalize` |
| Context-bounded delivery | `/spec-run`, `/restack` |
| Autonomous end-to-end delivery | `/deliver-spec <spec-path> [--base <branch>]` with the session's existing GitHub permissions |
| Entry points | `/spec-draft`, `/bugfix`, `/onboard-legacy-project` |
| Knowledge utilities | `/context-pack`, `/compress-state`, `/adr-new`, `/spec-sync`, `/retro`, `/retro-review` |
| Suggested delivery text | `/suggest-commit-message`, `/suggest-pr-description`, `/suggest-commit-pr` |

`/discovery-select-model <path-to-atomic-description | task-directory> [--refresh]`
uses an optional local catalog. Bulk selection writes optional provider columns, and
only `--refresh` authorizes research and validated replacement. Missing or unusable
evidence preserves the session default.
Executors resolve active provider cells, legacy `Model` or missing columns against
current invocation support before requesting a model. Unsupported explicit requests
need an authorized eligible fallback or stop; actual execution identity remains
unknown without a separate matching current receipt. The operating contract and
offline examples are in [MODEL-CATALOG.md](../docs/MODEL-CATALOG.md).

## Orchestrated Mode — one spec to review-ready pull requests

`/spec-run <spec-path> [--repo <directory>=<base-branch> ...] [--allow-pr] [--dry-run]`

`contract-orchestration` defines Orchestrator, Arbiter, Implementer and independent Validator.
Workers run sequentially and return shared-file deltas; the Orchestrator owns shared
state and git. Class-B questions are answered before the first branch, and leaks stop.

For fresh single-repository runs, `per-composite` orders permanent branches by dependency.
Each top-level leaf or composite starts at its reviewed predecessor's tip. Legacy branched
tasks and multi-repository runs use `per-leaf`, where each leaf owns a stack position.
A fresh task can also fall back to this model if grouping creates a cycle in a valid
leaf order. A cycle in a recorded composite stack stops execution.

The root commits the RED tests before implementation, except for justified `n-a` work.
It creates each temporary child from the current composite tip, merges it locally with
`--no-ff` after review and checks the combined tree. For tracked task files, record the
child before switching and commit acceptance on the composite before the next child.
The next base therefore includes that record. Keep untracked consumer state local.
A fresh reviewer verifies the combined result before the next permanent branch starts.
On interruption, reconcile the journal against the checkout and recorded evidence
before resuming. Unexplained movement or dirty paths stop execution.

With `--allow-pr`, only permanent branches receive draft PRs. Task validation and
verified stack evidence precede promotion. The owner integrates PRs.
With `--repo` flags a shared spec in a project root that is not a git repository runs
across the declared repositories: per-repository preflight, one stack per repository,
one shared sequential order and explicit cross-repository dependencies
(`contract-git-repositories → ## Multi-repository runs`).

`/restack <task-directory> [--repo <directory>] [--allow-pr]` repairs the remaining stack using recorded
branch points after integration. Missing branches alone do not prove a merge.

## Utility

`/compress-state [path] [--auto]` preserves protected markers and current decisions.
`/context-pack` uses content-hash verification before reusing verbatim stable context.
Role packets add the Task Contract and an Execution View captured at dispatch.
Workers verify the required parts and read canonical sources when more context is needed.
See the [context helper reference](USAGE.md#context-packs-and-role-packets) for commands,
receipts, fallback and worktree handling. `/retro` is the only run-log reader and
recommends workflow changes without applying them. Its optional `--delivery` mode
reports the cost and acceptance of one closed delivery under signed authority. See
[delivery reports](USAGE-TELEMETRY.md#delivery-reports).
`/retro-review` reviews one verified finish or notice under a private policy, with a critic who
judges the facts before the draft. It never opens the run log and starts no trial. See
[the review guide](RETROSPECTIVE-REVIEW.md).

## Full Cycle Example

```text
/discovery .ai/specs/01-add-oauth.md
/execution .ai/tasks/todo/001-add-oauth/
/validation .ai/tasks/todo/001-add-oauth/
```

## Quick Start

Create a spec with H1 and acceptance criteria. Configure real verification commands in
the runbook before testable execution. Run the standalone cycle above and invoke
Finalization after owner integration. Quick eligibility and promotion are
owned by `contract-quick-flow`; a small diff alone does not qualify.

## Known Limitations

### Type 3 — no whole-group integration validation

Flat capability pairs have **no automatic whole-group integration validation**. When
cross-capability behavior needs checking, add a dedicated integration leaf with its own
criteria and dependency edges; do not assume a composite trigger exists.

## Optional sequential repair

Add `--repair-policy bounded-local` to `/spec-run` to let a fresh Implementer run `/atomic-execution-repair` after a sequential leaf receives NEEDS WORK. Without the flag the run stops as usual. By default one local attempt is available. Only an explicit owner policy in `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/repair-policy.json` can authorize escalation. Independent validation must accept the change before dependent work can continue.

Use `ORCHESTRAIL_REPAIR_POLICY=off` to disable new attempts. Resume unfinished work with the original policy and preserve the ledger and private evidence. For tracked knowledge ignore `.ai/tasks/*/*/repairs/`. Use `--dry-run` to inspect the policy without opening an episode.

No quality, token, cost or time effect of the repair policy has been measured. Comparison belongs to spec 012.
