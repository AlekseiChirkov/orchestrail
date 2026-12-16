spec_path: .ai/specs/033-project-task-directory-names.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: not-started
- validation: not-started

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

T-01 | Record the refined contract | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  branch: docs/record-task-directory-names-contract
  base_branch: main
  base_commit: 0553269f6e11304ecdd41c97c5079518034bf0ee
  commits: 20a38627 docs(specs): refine project-defined task directory names
  last_action: none
  target_files: .ai/specs/README.md, .ai/memory/state.md, .ai/memory/progress.md
  blocker: none
  notes:
