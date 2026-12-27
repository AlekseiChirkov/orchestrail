# Orchestrail — USAGE

## Independent specification worktrees

A new single-repository specification uses a dedicated checkout under `.worktrees/` or an
eligible existing linked checkout. Keep recursive build and test tools out of that directory.
Resume from the recorded checkout. A repository with a separate Git directory, including a
submodule, may lack a usable main checkout. Use explicit `--in-place` for that layout or
untracked knowledge. A multi-repository run uses its participating checkouts directly.

Configure `setup: <command>` under Commands in the project runbook. Check reported missing
environment file names yourself. The session copies no secrets. To inspect contention, run
`python3 scripts/delivery-session.py --locks --root <checkout>`. Leave lock files intact.
An owner can mark expendable directory names with the repeated Git setting
`orchestrail.disposablePath`. Cleanup does not inspect their contents. Keep evidence elsewhere.
Run `python3 scripts/delivery-session.py --cleanup --root <main checkout> --spec <path>`
after standalone integration and closure. Use `--without-delivery` only on explicit owner
request when there is no delivery or it was abandoned. Check retention reasons. Adopted
checkouts stay in place. Review the reported home branch command separately.

Orchestrail is an AI-assisted SDLC pipeline for Claude Code and Codex. Markdown defines
the workflows. Local shell and Python helpers validate and deploy instructions, log runs,
and provide required finalization safety checks.

---

## 1. System Overview

### What this is

A file-based system that turns "do task X" into a deterministic sequence of phases
with explicit state on disk. The AI assistant is constrained by:

- **Workflows** — slash-command definitions (`/discovery`, `/atomic-execution-implement`, …)
  that describe step-by-step what the AI must do.
- **Rules** — shared policies (`contract-phases`, `contract-language`) installed as skills.
  The harness instructions summarize essential policies for every conversation.
- **Principles** — domain-quality standards (`code-quality.md`, `python-standards.md`,
  `testing-standards.md`, `infra-standards.md`) loaded into every conversation.
- **Templates** — boilerplate. `AGENTS.md` and the `.ai/` skeleton are copied into a
  project by `scripts/setup-new-project.sh`; `subtask-description.md` and `spec.md` stay in this
  repository as reference skeletons the workflows reproduce inline.

### What problems it solves

| Problem                                              | Mechanism                                         |
|------------------------------------------------------|---------------------------------------------------|
| AI silently invents architecture                     | `/discovery-design` forces 2–3 variants + user decision  |
| Long tasks lose context across sessions              | All progress in `state.md` / `plan.md` on disk    |
| Phase boundaries get blurred                         | Each phase is a separate slash command, stops at end |
| Inconsistent quality across projects                 | Always-on principles + per-project `CLAUDE.md`    |
| Two model harnesses with distinct configuration | `scripts/sync.sh` uses the target paths declared by each adapter |
| Re-running a single step requires guesswork          | Child workflows callable directly; `## Guard` checks |
| Tests get written after the code, describing what was built instead of what was required | `/atomic-execution-tests` writes failing tests from Acceptance Criteria before `/atomic-execution-implement`; the RED set is frozen during implementation |
| One long session runs out of context halfway through a task    | `/spec-run` gives each subtask a fresh, narrowly-scoped agent; a long-lived Arbiter holds the project context the sub-agents deliberately lack |
| A finished task lands as one giant unreviewable diff            | One stacked branch and one pull request per permanent stack entry, each reviewable on its own |
| Tasks that should be split into pieces get done as one big mess | `/discovery-decompose` enforces 3–15 steps, ≤8 subtasks  |

### How the pieces fit together

```
          ┌──────────────────────────────────────────────────┐
          │ ~/projects/orchestrail/                          │ ← source of truth (edit here)
          │                                                  │
          │ workflows/  rules/  principles/  templates/      │
          │ harness/<name>/deploy.env                        │ ← declares harness targets
          └────────────────────────┬─────────────────────────┘
                                   │
                              scripts/sync.sh
                                   │
                   ┌───────────────┴───────────────┐
                   ▼                               ▼
          ┌─────────────────────┐         ┌─────────────────────┐
          │ Claude Code         │         │ Codex               │
          │ ~/.claude/skills/   │         │ ~/.codex/skills/    │
          │ ~/.claude/CLAUDE.md │         │ ~/.codex/AGENTS.md  │
          └─────────────────────┘         └─────────────────────┘

                       From a project directory
                                   │
                                   ▼

                          scripts/setup-new-project.sh
                                   │
                                   ▼
                    ┌──────────────────────────────┐
                    │ <project>/                   │
                    │   CLAUDE.md                  │
                    │   AGENTS.md                  │
                    │   .claude/skills/ (links)    │
                    │   .ai/ (knowledge base)      │
                    │   .gitignore                 │
                    └──────────────────────────────┘
```

---

## 2. Directory Structure

```
~/projects/orchestrail/
├── docs/USAGE.md                    this file
│
├── scripts/                         repository command-line helpers
│   ├── sync.sh                      validate and deploy sources to declared harness targets
│   ├── setup-new-project.sh         initialize and register a project
│   ├── setup-umbrella.sh            initialize a multi-repository umbrella
│   ├── setup-all-repos.sh           initialize services under an umbrella
│   ├── link-skills.sh               link global Claude skills into a project
│   ├── log-step.sh                  write the append-only pipeline run log
│   ├── install-hooks.sh             manage owned user hook entries
│   ├── run-log-timing.sh            analyze explicit files with exact interval metrics
│   ├── run-log-timing.py            source-only timing engine; Python standard library
│   ├── state-tool.py                optional subtask-progress reader and editor (section 11)
│   ├── validate-contracts.sh        check repository-wide workflow contracts
│   └── validate-task.sh             check one task directory
│
├── rules/                           policies installed as rule-prefixed skills
│   ├── contract-phases.md          canonical status formats and capability table
│   ├── contract-state-files.md     protected state and relocated-contract index
│   ├── contract-tdd.md                       TDD contract: RED→GREEN, test-level gate, frozen test set
│   ├── contract-git-flow.md        Git safety rails and owner approval
│   ├── contract-orchestration.md             agent roles, context boundaries, class A/B escalation
│   ├── contract-quick-flow.md                quick vs full tier, escalation gate
│   └── contract-language.md                English in every project file (chat language is user-specific)
├── harness/                        Claude Code and Codex adapters, each with an always-on source
│
├── principles/                      engineering standards installed as principle-prefixed skills
│   ├── code-quality.md              clean architecture, SOLID, naming, error handling, DI
│   ├── python-standards.md          types, Pydantic, async, FastAPI, SQLAlchemy, structlog
│   ├── testing-standards.md         test style: AAA, InMemory repos, coverage targets
│   └── infra-standards.md           IaC, Terraform layout, IAM, Docker, observability
│
├── docs/PIPELINE.md                 phase order, command map and status glossary
├── workflows/                       slash-command definitions
│   │                                  (installed as skills in Claude Code and Codex)
│   ├── deliver-spec.md        autonomous delivery through integration and closure
│   ├── discovery.md           Phase 1 orchestrator
│   ├── execution.md           Phase 2 orchestrator
│   ├── validation.md          Phase 3 orchestrator
│   ├── finalization.md            separately invoked post-merge closure
│   ├── atomic-execution.md    per-T-XX execution orchestrator
│   ├── atomic-validation.md   per-T-XX validation orchestrator
│   ├── discovery-analyze.md                Discovery step 1
│   ├── discovery-decompose.md              Discovery step 2
│   ├── discovery-select-model.md           Discovery step 2.5 — required full-flow model selection
│   ├── discovery-design.md                 Discovery step 3
│   ├── discovery-finalize.md               Discovery step 4
│   ├── discovery-archive.md                Discovery step 4b — called by discovery-finalize
│   ├── execution-execute.md                Execution step 1
│   ├── execution-finalize.md               Execution step 2
│   ├── validation-contract.md               Validation step 1
│   ├── validation-review.md                 Validation step 2
│   ├── validation-issues.md                 Validation step 3
│   ├── validation-create-fixes.md           Validation step 4
│   ├── validation-execute-fixes.md          Validation step 5
│   ├── validation-finalize.md               Validation step 6
│   ├── atomic-execution-tests.md                 atomic-execution step 1 — TDD RED
│   ├── atomic-execution-implement.md             atomic-execution step 2 — TDD GREEN
│   ├── atomic-execution-finalize.md              atomic-execution step 3
│   ├── atomic-validation-check.md                 atomic-validation step 1
│   ├── atomic-validation-propose.md               atomic-validation step 2
│   ├── atomic-validation-close.md                 atomic-validation step 3
│   ├── spec-draft.md                standalone — raw task → development-ready SDD spec
│   ├── spec-sync.md                 reconcile a shipped implementation back into its spec
│   ├── bugfix.md                    governed defect path — reproduce → RED → fix → record
│   ├── adr-new.md                   write an ADR when the decision is made, not at task end
│   ├── context-pack.md              build one verified context pack from .ai/
│   ├── retro.md                     analyse the run log; report what to change in the workflows
│   ├── spec-run.md                  orchestrator — spec → stacked branches → PRs
│   ├── restack.md                   replay the stack after a merge
│   ├── validation-classify-fixes.md         validation step 4a — fix branch grouping
│   ├── composite-validation.md integration check for a Type 2 composite
│   ├── onboard-legacy-project.md    one-time .ai/ initialization for a legacy project
│   ├── suggest-commit-message.md    utility — copy-ready commit message
│   ├── suggest-pr-description.md    utility — copy-ready PR description
│   ├── suggest-commit-pr.md         utility — both of the above in one call
│   └── compress-state.md            utility — compress a state file
│
└── templates/
    ├── AGENTS.md                    Codex template — copied to project root by setup script
    ├── subtask-description.md       T-XX/description.md skeleton
    ├── spec.md                      task spec template — copy to .ai/specs/<NN>-<slug>.md
    ├── .ai/                         project knowledge-base skeleton (memory/, principles/,
    │                                  context/, adr/, specs/, tasks/) seeded into a project
    │                                  by scripts/setup-new-project.sh — existing files are never touched
    └── .ai-umbrella/                umbrella-root skeleton, seeded by scripts/setup-umbrella.sh
```

### How each category is deployed

| Source | Claude Code | Codex |
| --- | --- | --- |
| `workflows/*.md` | `~/.claude/skills/<name>/SKILL.md` | `~/.codex/skills/<name>/SKILL.md` |
| `rules/*.md` | `~/.claude/skills/rule-<name>/SKILL.md` | `~/.codex/skills/rule-<name>/SKILL.md` |
| `principles/*.md` | `~/.claude/skills/principle-<name>/SKILL.md` | `~/.codex/skills/principle-<name>/SKILL.md` |
| `templates/AGENTS.md` | — | `<project>/AGENTS.md` |
| `harness/<name>/always-on.md` | `~/.claude/CLAUDE.md` | `~/.codex/AGENTS.md` |
| `templates/.ai-umbrella/` | Seeded by `scripts/setup-umbrella.sh` | Seeded by `scripts/setup-umbrella.sh` |

---

## 3. Multi-Repo Projects

For projects that contain multiple service repositories under one umbrella directory
(e.g., `~/projects/acme-platform/`), use two-level `.ai/`:

```
acme-platform/              ← umbrella root
├── .ai/                  ← shared context (architecture, principles, domain)
├── CLAUDE.md             ← umbrella context loading protocol
├── service-api/
│   ├── .ai/              ← service-specific context (state, tasks, overrides)
│   └── CLAUDE.md         ← two-level loading protocol (auto-generated)
├── service-worker/
│   ├── .ai/
│   └── CLAUDE.md
├── service-frontend/
│   ├── .ai/
│   └── CLAUDE.md
└── infra/
    ├── .ai/
    └── CLAUDE.md
```

### Setup sequence

```bash
# 1. Initialize the umbrella root
cd ~/projects/acme-platform
bash ~/projects/orchestrail/scripts/setup-umbrella.sh

# 2. Fill in the umbrella knowledge base
$EDITOR .ai/memory/architecture.md   # describe all services and how they interact
$EDITOR .ai/principles/coding.md     # shared coding standards
$EDITOR .ai/principles/domain.md     # ubiquitous language

# 3. Initialize each service repo (auto-detects ../.ai/)
cd service-api
bash ~/projects/orchestrail/scripts/setup-new-project.sh

cd ../service-worker
bash ~/projects/orchestrail/scripts/setup-new-project.sh
# ... repeat for each service
```

`scripts/setup-new-project.sh` detects `../.ai/` automatically and generates a `CLAUDE.md`
with two-level loading (umbrella first, local overrides second).

### What lives where

| Information | Umbrella `.ai/` | Service `.ai/` |
|---|---|---|
| How services interact | `memory/architecture.md` | — |
| This service's internals | — | `memory/architecture.md` |
| Active tasks | — | `memory/state.md` |
| Cross-service tasks | `memory/state.md` | — |
| Shared principles (all services) | `principles/` | — |
| Stack/domain overrides | — | `principles/` |
| Shared external systems | `context/integrations.md` | — |
| Service-specific integrations | — | `context/integrations.md` |
| How to run/deploy | — | `context/runbook.md` |
| Cross-cutting ADRs | `adr/index.md` | — |
| Service-specific ADRs | — | `adr/index.md` |
| Specs and tasks | — | `specs/`, `tasks/` |

---

## 4. Initial Setup (new machine / standalone project)

Clone the public repository to the Orchestrail checkout path:

```bash
git clone https://github.com/AlekseiChirkov/agentic-workflows.git ~/projects/orchestrail
bash ~/projects/orchestrail/scripts/sync.sh
```

The `v0.9.0` tag is intended for use after release. Once it is published, check it out
with `git -C ~/projects/orchestrail checkout v0.9.0`. Until then, use the default branch.

macOS 26 or later is supported. Put Bash 5.1 or later, Python 3.11 or later,
Git, `jq` and a `flock` CLI that accepts an inherited descriptor and the
`-x -w` options on `PATH` ahead of the macOS system tools. Claude Code hooks
use the `PATH` supplied by the harness process, so that `PATH` must contain the
same tools. GNU coreutils are not required, and no manual `TMPDIR` export is
needed: the validator and `scripts/sync.sh` resolve the temporary directory to
its physical path themselves and refuse an unusable one. The test runner
`scripts/run-tests.sh` requires Linux; on other hosts it exits 3 with
`ERROR: Linux is required`. Check the prerequisites:

```bash
bash --version
python3 --version
command -v git jq flock
```

`scripts/sync.sh` runs `scripts/validate-contracts.sh` first and refuses to deploy if any check fails.
It then performs:

1. Install or verify the Claude Code hooks and report artifacts from removed integrations.
2. Read each adapter's `deploy.env` and install its workflow, rule, and principle skills.
   The `rule-` prefix is required. Six basenames exist in both `workflows/` and `rules/`, so
   an unprefixed rule skill would overwrite the workflow skill of the same name.
3. Refresh `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md` with the corresponding adapter's
   always-on source, capability declaration, and installation record.
4. Refresh skill links in registered projects through adapter-declared project link paths.
   Skip active projects unless `--force` is supplied. Preserve the ignore rules in
   repositories that track `.ai/`. Add `.ai/` to `.gitignore` for untracked consumer state.

Verify deployment:

```bash
ls ~/.claude/skills/ | head
ls ~/.codex/skills/  | head
head ~/.claude/CLAUDE.md
head ~/.codex/AGENTS.md
```

The `discovery` skill is now available to both harnesses.

---

## 5. Adding the System to a Project

```bash
cd <project-root>
bash ~/projects/orchestrail/scripts/setup-new-project.sh
```

The script (idempotent — safe to re-run):

| Step | What it creates / modifies                                                                  |
|------|---------------------------------------------------------------------------------------------|
| 1    | `CLAUDE.md` — pointer form, or the two-level protocol when an umbrella `../.ai/` is detected |
| 2    | `.claude/skills/<name>` symlinks pointing at `~/.claude/skills/<name>` via the Claude Code adapter |
| 3    | `.ai/` knowledge base seeded from `templates/.ai/` (preserves existing files), plus `AGENTS.md` for Codex from `templates/AGENTS.md` |
| 4    | `.gitignore` entries, each appended on its own line only when no existing line equals it: `.ai/` (default for new consumer projects, skipped when `git ls-files .ai` lists a tracked file, see section 11), `.claude/skills/`, `!.claude/skills/.gitkeep`, `.env`, `*.pyc`, `__pycache__/`, `.state-tool.lock`, `.state.md.*.tmp` (state tool lock and temporary files, section 11), `.ai/tasks/*/*/checkpoints/`, `.ai/context/finalization/*/snapshot/task/checkpoints/` (private checkpoint evidence and its recovery snapshot when the consumer does not use the default broad rule, or when the knowledge base is tracked) |
| 5    | Project registration under `$XDG_CONFIG_HOME/orchestrail/projects`, or `~/.config/orchestrail/projects` when `XDG_CONFIG_HOME` is unset |

### Manual steps required after the script runs

These cannot be auto-detected — fill them in by hand:

**`.ai/context/runbook.md → ## Commands`** — actual shell commands for this project:

```markdown
## Commands
test:      pytest tests/ -v
lint:      ruff check src/
typecheck: mypy src/
build:     docker build -t app .
```

Workflows (e.g. `atomic-execution-implement`) look up these by key in
`.ai/context/runbook.md → ## Commands` — not in `CLAUDE.md`. Missing keys are
tolerated, but lint/test automation will be skipped for whatever is missing.

`scripts/sync.sh` manages the global always-on files `~/.claude/CLAUDE.md` and
`~/.codex/AGENTS.md`. An edit to either deployed file makes the next sync stop
with `ownership-conflict`.

Set project-specific preferences such as chat language in the project-local `CLAUDE.md`
for Claude Code or `AGENTS.md` for Codex.

**`CLAUDE.md → ## Standards`** — project-specific overrides. Add overrides such as:

```markdown
## Standards
architecture:   repository pattern, no business logic in routers
naming:         snake_case files, PascalCase classes
error-handling: typed exceptions, no silent fallbacks
forbidden:      no global state, no print() in committed code
```

**`AGENTS.md → ## Project Context`** — what this project is, for Codex:

```markdown
## Project Context
What this project does:  Order management API with async event processing.
Primary stack:           Python 3.12, FastAPI, PostgreSQL, GCP Cloud Run, Terraform.
Key constraints:         Multi-tenant, GDPR, latency < 200ms p95.
```

**`AGENTS.md → ## Commands`** — same `test:` / `lint:` / `typecheck:` / `build:`
values as in `CLAUDE.md`. Codex reads them from `AGENTS.md` directly.

---

## 6. Daily Workflow — Task to Merged Code

### Step 0 — Write the spec

```bash
$EDITOR .ai/specs/01-task-jwt-auth.md
```

Spec filename standard: `<NN>-<kebab-name>.md` (NN = two-digit zero-padded
number, unique across all files in `.ai/specs/`).

Minimum required content:
- `# H1 title` — required. Used as task title in state.md and ADR.
- `## Acceptance Criteria` — strongly recommended. If absent, discovery
  derives them in Step 1 and records them under `### Assumptions` (with
  `--step-by-step` it asks for confirmation instead).

The spec is immutable after Discovery starts. Write it carefully: goal, constraints,
acceptance criteria, out-of-scope. A template is available at `templates/spec.md`.

### Step 1 — Discovery

```
/discovery .ai/specs/01-task-jwt-auth.md                  # autonomous (default)
/discovery .ai/specs/01-task-jwt-auth.md --step-by-step   # review each step
```

By default the whole phase runs end-to-end without stopping: ambiguities are
resolved by research and logged in `### Assumptions`, and the architecture is
chosen by the Autonomous Decision Protocol and logged as `### Autonomous
Decision`. The final report includes a digest of everything decided without you.
Pass `--step-by-step` when you want to be asked — clarifying questions, a choice
between architectural variants, and a review pause after each of the four steps.

Discovery never auto-advances into Execution in either mode.

Sequence inside the phase (each is a callable child workflow):

1. `/discovery-analyze` — reads root state files (`.ai/memory/architecture.md`,
   `.ai/memory/state.md`, `.ai/principles/architecture.md`), reads only the codebase parts that are
   not already described in those, resolves ambiguities by research and records each one in
   `### Assumptions` (asks clarifying questions only with `--step-by-step`), sets the `flow:`
   tier, and writes `## Task Analysis` to `state.md`.
2. `/discovery-decompose` — splits the task into 1–8 T-XX subtasks (each with 3–15
   steps), creates `.ai/tasks/todo/001-task-jwt-auth/T-XX-<slug>/description.md` using
   the six-section template defined in the workflow itself (mirrored by
   `templates/subtask-description.md`), and writes the `## Subtasks` table to `plan.md`.
3. `/discovery-design` — generates 2–3 architectural variants with trade-offs and selects one
   via the Autonomous Decision Protocol, recording `### Autonomous Decision` alongside
   `## Solution Design → ### Decision` in `state.md`. With `--step-by-step` it presents the
   variants and **waits for the user's choice** instead.
4. `/discovery-finalize` — sanity-checks artifacts, runs `/compress-state`, marks
   `discovery: complete`.

**Phase output:**
- `state.md` — phases, task analysis, decision, subtask progress block per T-XX
- `plan.md` — T-XX table with statuses, dependencies, key-steps summary
- `T-XX-<slug>/description.md` for each subtask (only this file — no per-T-XX state)

**The phase STOPS here.** Print the next command for the user.

### Step 2 — Execution

```
/execution .ai/tasks/todo/001-task-jwt-auth/
```

For each T-XX in `plan.md` (in dependency order):

1. `/atomic-execution T-XX/description.md`
   - `/atomic-execution-tests` — **TDD RED.** Classifies the test level (`unit` / `integration` /
     `contract` / `smoke` / `none`), writes tests from `## Acceptance Criteria` following
     `T-XX/description.md → ## Test Plan`, runs them, and verifies each fails for the
     expected reason. Sets `atomic-tests: red`. Writes tests only — no implementation.
   - `/atomic-execution-implement` — **TDD GREEN.** Runs the `## Steps` from `T-XX/description.md` until
     every RED test passes, then refactors while green. The RED set is frozen: no deleting,
     skipping, or weakening tests to reach green. Updates `## Subtask Progress` in parent
     `state.md`. Stops on ambiguity per the trust mechanism in `contract-phases`.
   - `/atomic-execution-finalize` — sets atomic-execution status to `complete`, updates `plan.md` to
     `done`, rolls up a composite parent if this subtask is one of its children, and
     compresses state. The lint/test run happens earlier, in `/atomic-execution-implement → Final
     Verification`, using the commands from `.ai/context/runbook.md → ## Commands`.
2. `/atomic-validation T-XX/description.md`
   - `/atomic-validation-check` — verifies the implementation against `## Acceptance Criteria`, audits the
     RED test set, and issues a verdict: `DONE` or `NEEDS WORK`.
   - `/atomic-validation-propose` — proposes optional improvements categorized `Do Now` / `Do Later` /
     `Optional`. Called from the execution loop it runs with `--batch`: proposals are
     recorded and nothing is applied, and `/execution-finalize` surfaces the `Do Now` items at the
     end of the phase. Invoked standalone it **stops and waits for approval**.
   - `/atomic-validation-close` — marks atomic-validation `complete`, parent `plan.md` status `reviewed`.

After all T-XX done: `/execution-finalize` writes `## Execution Report`, marks
`execution: complete`. **Phase stops.**

### Step 3 — Validation

```
/validation .ai/tasks/todo/001-task-jwt-auth/
```

1. `/validation-contract` — checks every `Invariant`, `Acceptance Criterion`, `Off-limits`
   item from `state.md`. Critical failures block validation.
2. `/validation-review` — code review: readability, architecture consistency vs.
   `principles/code-quality.md`, security, edge cases.
3. `/validation-issues` — compiles numbered issue list with priorities
   (`critical` / `important` / `optional`). **Stops, waits for user approve/defer.**
4. `/validation-create-fixes` — converts approved issues into `T-XX-fix-<slug>/description.md`
   subtasks. Updates `## Fix-Tasks` in `state.md`.
5. `/validation-execute-fixes` — runs atomic-execution + atomic-validation for each
   fix-task (same loop as Execution phase).
6. `/validation-finalize` — writes `## Deferred`, compresses state, marks
   `validation: complete`.

**Phase output:** clean code, all critical/important issues fixed, deferred
list documented, ADR optionally written.

### Step 4 — Ship

Once `validation: complete` — commit, push, open PR. The state files
(`state.md`, `plan.md`, per-T-XX descriptions) double as PR description material.

### Step 5 — Finalize the integrated task

After the owner merges the delivered branches into their intended integration branches:

```text
/finalization .ai/tasks/todo/001-task-jwt-auth/ --dry-run
/finalization .ai/tasks/todo/001-task-jwt-auth/
```

The single separate phase accepts a task directory or uniquely mapped spec path. Ordinary
invocation authorizes mandatory cleanup of the resolved task's proven resources, without
another cleanup approval. It verifies every original recorded branch/stack, preserves
self-contained recovery packs, returns explicit checkout/refresh and remote/local cleanup
commands, reconciles current knowledge and archives losslessly. Refused normal deletion,
changed tips or unsafe checkout leave closure incomplete with evidence retained.

Required Python 3.11+ finalization helpers fail closed on missing evidence. Optional logging
and tools stay nonblocking unless the project's required checks depend on them. Dry-run
writes no output files, locks, project/Git state or telemetry. Rerun the same command after
interruption, including old task/spec paths; the stable journal resolves moves and retains
failed and recovered command/check attempts. Exit zero never proves a postcondition.

Inspect the actual archive, references, state and manifests after movement and refresh
independent audit evidence before closure. Original Git/TDD fields, requirements, historical
decisions and snapshots remain intact. Only an eligible whole spec moves; later phases and
unfinished product scope remain active. Respect tracking policy: untracked umbrella state
stays local. Deployment is independently unverified without dated revision/environment
proof, and required deployment blocks closure without that proof. Internal schemas and
recovery details: [repository scripts](../scripts/README.md#post-merge-finalization).

### Standalone phase recovery

When resuming an existing task outside a delivery binding or orchestrated checkpoint,
read its recorded phase status and invoke the first incomplete standalone phase
whose prerequisites are satisfied. Resolve any outstanding decision before
continuing. Use the recorded task directory for Execution and Validation.

### Interruption recovery

Re-run the same command. Every workflow reads `state.md → ## Phases` and
`## Subtask Progress`, finds the resume point, and continues. No flags. Never
restart.

---

## 7. Slash Commands Reference

Path argument syntax:
- `/discovery`: `<path>` = path to spec file in `.ai/specs/`
- `/deliver-spec`: `<spec-path>` = path to one existing Markdown spec in `.ai/specs/`; `--base` selects an existing `origin` branch and defaults to `dev`
- `/finalization`: `<path>` = exact task directory or uniquely mapped spec path; only optional flag is `--dry-run`
- All other phase and child workflow commands: `<path>` = task directory (`.ai/tasks/todo/<task-name>/`)
- Atomic execution, atomic validation, their children, and `/composite-validation`: `<path>` = `T-XX/description.md`

New parent tasks use names such as `007-add-oauth` by default (phase 2: `007-add-oauth-p2`).
Set the project's convention under `## Task directory naming` in `.ai/README.md`,
for example "Use the issue key, with a phase suffix for phased work."
Use the recorded directory path to resume older tasks.

### Phase orchestrators

| Command                       | What it does                                          | Reads                                          | Writes                                                          |
|-------------------------------|-------------------------------------------------------|------------------------------------------------|-----------------------------------------------------------------|
| `/discovery <path> [--step-by-step]` | Runs Discovery steps 1–4; autonomous by default, `--step-by-step` pauses for review after each step | `spec (.ai/specs/*.md)`, root state files; creates `state.md` with `spec_path:` | `state.md`, `plan.md`, `T-XX/description.md`                    |
| `/execution <path>`     | Runs atomic-execution + atomic-validation per T-XX    | `state.md`, `plan.md`, all `T-XX/description.md`| `state.md → ## Subtask Progress`, code changes                  |
| `/validation <path>`    | Runs Validation steps 1–6                             | `state.md`, `plan.md`, codebase                | `## Contract Check`, `## Code Review`, `## Issue List`, `## Fix-Tasks`, `## Deferred`, fix-task code |
| `/finalization <task-directory\|spec-path> [--dry-run]` | Close one proven integrated task with mandatory safe cleanup and lossless archival | Original state/spec, delivery and current evidence | Stable journal, recovery, relocated current pointers and archive |
| `/deliver-spec <spec-path> [--base <branch>]` | Refine, deliver, integrate and close one specification from one invocation | One spec, the verified GitHub target and child phase evidence | Reviewed stack, verified merge and Finalization receipts, closure PR or verified no-op |
| `/atomic-execution <T>` | Implement one T-XX                                    | `T-XX/description.md`, parent `state.md`       | parent `state.md → ## Subtask Progress`, code                   |
| `/atomic-validation <T>`| Validate one T-XX                                     | parent `state.md`, code                        | parent `state.md → ## Subtask Progress`, `plan.md` status       |

Invoke `/deliver-spec` once to authorize the whole task workflow, including PR
publication, verified merging and Finalization. It uses the available Git and
GitHub account permissions and follows the same checks for public and private
repositories. The workflow handles decisions and recoverable failures within
that scope. Platform permission decisions and repository rules still apply.
The Claude Bash hook can still request approval for GitHub merge commands.

### Discovery children

| Command             | Step | What it does                                                                  | Writes                                                |
|---------------------|------|-------------------------------------------------------------------------------|-------------------------------------------------------|
| `/discovery-analyze <p>`   | 1    | Read spec + root state, minimal code reading, record assumptions, set `flow:` (asks only with `--step-by-step`) | `state.md → ## Task Analysis`, `flow:`  |
| `/discovery-decompose <p>` | 2    | Split into T-XX subtasks (3–15 steps each, ≤8 subtasks total)                 | `plan.md → ## Subtasks`, `T-XX/description.md` files  |
| `/discovery-select-model <description-or-task> [--refresh]` | 2.5 (full flow) | Recommend from the local catalog; explicit `--refresh` authorizes research and validated replacement | Single: chat; bulk: optional `Model (Claude)` / `Model (Codex)` plan columns |
| `/discovery-design <p>`    | 3    | 2–3 variants + trade-offs, decided by the Autonomous Decision Protocol (`--step-by-step` stops for the user) | `state.md → ## Solution Design → ### Decision` |
| `/discovery-finalize <p>`  | 4    | Sanity check, compress, mark `discovery: complete`                            | `state.md → ## Phases`                                |

Model selection normally reads the optional local catalog. Use `--refresh` only when
research and replacement are intended; a rejected refresh retains the prior catalog.
An absent or unusable catalog uses an owner-configured fallback as a preliminary recommendation; missing or prohibited fallback leaves full discovery incomplete. Plan readers
accept legacy `Model`, missing columns and explicit active-provider defaults, and
verify current invocation support before a model request. Requested and resolved
identities do not establish actual execution: actual remains unknown without a
separate matching current receipt. Refresh, rollback, dependency checks, trait
migration and complete offline helper examples are in [MODEL-CATALOG.md](MODEL-CATALOG.md).

### Execution children

| Command            | Step | What it does                                              | Writes                                                  |
|--------------------|------|-----------------------------------------------------------|---------------------------------------------------------|
| `/execution-execute <p>`  | 1    | Loop atomic-execution + atomic-validation per T-XX        | code, `## Subtask Progress`                             |
| `/execution-finalize <p>` | 2    | Summary report, compress                                  | `state.md → ## Execution Report`, `## Phases`           |

### Validation children

| Command                  | Step | What it does                                                      | Writes                                                |
|--------------------------|------|-------------------------------------------------------------------|-------------------------------------------------------|
| `/validation-contract <p>`       | 1    | Check Invariants, Acceptance Criteria, Off-limits                 | `state.md → ## Contract Check`                        |
| `/validation-review <p>`         | 2    | Code review: readability, architecture, security, edge cases      | `state.md → ## Code Review`                           |
| `/validation-issues <p>`         | 3    | Numbered issue list with priorities; stop for user approve/defer  | `state.md → ## Issue List`                            |
| `/validation-create-fixes <p>`   | 4    | Generate `T-XX-fix-<slug>/description.md` subtasks                | `state.md → ## Fix-Tasks`, fix-task directories       |
| `/validation-execute-fixes <p>`  | 5    | Atomic-execute + atomic-validate each fix-task                    | code, `## Subtask Progress`                           |
| `/validation-finalize <p>`       | 6    | Compress, list deferred, mark `validation: complete`              | `state.md → ## Deferred`, `## Phases`                 |

### Atomic children

| Command               | Step | What it does                                                       | Writes                                                |
|-----------------------|------|--------------------------------------------------------------------|-------------------------------------------------------|
| `/atomic-execution-tests <T>`      | 1    | **TDD RED** — test-level gate, write failing tests from `## Acceptance Criteria`, observe them fail | test files, `## Subtask Progress → atomic-tests: red` |
| `/atomic-execution-implement <T>`  | 2    | **TDD GREEN** — execute the `## Steps` until the RED tests pass, then refactor | code, parent `state.md → ## Subtask Progress`         |
| `/atomic-execution-finalize <T>`   | 3    | Set atomic-execution status, update `plan.md`, roll up a composite parent | `## Subtask Progress`, `plan.md` status         |
| `/atomic-validation-check <T>`      | 1    | Verify against `## Acceptance Criteria`, issue verdict             | `## Subtask Progress → notes`                         |
| `/atomic-validation-propose <T>`    | 2    | Propose improvements (Do Now / Do Later / Optional); wait for user | `## Subtask Progress → notes`                         |
| `/atomic-validation-close <T>`      | 3    | Mark atomic-validation complete, `plan.md` status `reviewed`       | `## Subtask Progress`, `plan.md` status               |

### Utility

| Command                  | What it does                                                                |
|--------------------------|-----------------------------------------------------------------------------|
| `/compress-state [path]` | Compress a state file. Default target: `.ai/memory/state.md`. Preserves required-empty fields (`notes:`, `target_files:`) and everything in the Protected Sections Contract. |
| `/context-pack [--refresh] [--check] [--task <task-directory>]` | Check or build verbatim stable context with content-hash verification. `--check` takes precedence over `--refresh` and writes nothing. |

### Context packs and role packets

A stable pack contains six sources from each present knowledge layer, with labelled
verbatim text and a SHA-256 manifest. The source list is maintained in
[`workflows/context-pack.md`](../workflows/context-pack.md#sources). Mutable project
state is read directly. Role packets add a Task Contract and an Execution View that
captures current task and Git facts at dispatch.
Each of `stable`, `contract` and `view` has its own rendered-byte digest.

The optional helper requires Bash and Python 3.11+ with the standard library. Role
packets also require Git. Run these commands from the source checkout with actual
paths and identifiers.

```text
bash scripts/context-pack.sh check  --work <dir> [--ai-dir <dir>] [--allow-root <dir>]...
bash scripts/context-pack.sh build  --work <dir> [--ai-dir <dir>] [--allow-root <dir>]... [--refresh]
bash scripts/context-pack.sh packet --work <dir> --task <dir> --leaf <id> --description <file> --role implementer|validator
                                    [--ai-dir <dir>] [--allow-root <dir>]... [--base-commit <sha>] [--predecessor sha256:<hex>]
bash scripts/context-pack.sh verify --packet <file> [--parts <part>[,<part>]...]
bash scripts/context-pack.sh basis  --work <dir> --task <dir> [--ai-dir <dir>] [--allow-root <dir>]...
```

`check` reads the stable pack at `<knowledge root>/context-pack.md`. Use `build` to
create or reuse it, or add `--refresh` to rebuild it. `packet` publishes an immutable
role packet. `verify` checks the named pack or packet read-only. `basis` prints a
design-basis line for the caller to record in the task's design decision.
The knowledge root defaults to `<work>/.ai`. Use `--ai-dir` to select another root and
repeat `--allow-root` to permit additional source roots. Sources outside the
permitted roots are refused. Task state and plan must exist, and the description
must be inside the task directory. A validator packet requires `--base-commit`.

Workflow callers resolve the helper through `ORCHESTRAIL_HOME`. An unset source
checkout or an unreadable launcher means unavailable. Only `/context-pack` builds
the stable pack in the workflow. The Orchestrator owns role packet builds. Workers
receive a path and verify it before loading. [Packet consumption and receipts](../rules/contract-context.md)

For a role packet, `verify --packet <file> --parts stable,contract` checks the parts
needed for bootstrap and continuation. Omitting `--parts` checks every non-null part.
Selecting a null part or repeating a part is an invocation error. Stable and contract
verification stays fresh when only the view changes. Content hashes determine freshness.
Verdicts are `fresh`, `stale`, `missing`, `invalid` and `unknown`.

| Exit | Meaning |
|---|---|
| 0 | Fresh verification, successful build/reuse, or a printed basis line. |
| 1 | Non-fresh verdict or refused build, packet or basis operation. Inspect `reasons` and `error`. |
| 2 | Invalid invocation or input, including missing knowledge, task or description, an invalid base, or `working-dir-mismatch`. |
| 3 | I/O failure, corrupt packet store, or unavailable Python. Missing Python produces no JSON on stdout. |
| 4 | Disabled by `ORCHESTRAIL_CONTEXT_PACKETS=off`. |

The engine prints one JSON result with `status`, `error`, `verdict`, `reasons`,
`action`, `path`, `digest`, `parts`, `sources`, `source_bytes` and `bytes`, plus its
schema and command fields. Diagnostics go to stderr. On a non-zero packet result,
dispatch without a packet and use the full bootstrap. Setting
`ORCHESTRAIL_CONTEXT_PACKETS=off` also preserves the full bootstrap. A context change
uses a successor packet or direct-source fallback under the existing workflow stops.

A worker records a `context-receipt:` only after loading the fresh packet or completing
the bootstrap. Its context epoch starts at one and increases after compaction or session
resume. The worker loads earlier-epoch content again. A direct read for a missing interface,
invariant, reference or other required evidence records a `context-expansion:` entry.
Read target files and any state to be written directly. A changed design-basis status
requires the listed sources to be read before relying on the design. Canonical sources
and accepted requirements retain precedence over packet text.

#### Worktrees and consumer records

For dispatch from another worktree, set `--work` to the worktree with the attempt's
commit checked out and `--ai-dir` to the shared knowledge root. The helper reads the
branch, head, validator's reviewed revision and changed paths from `--work`.
Use the attempt's recorded base for `--base-commit`. A validator receives those facts
and the Task Contract, then decides whether additional canonical evidence is needed.
A repair attempt receives a fresh implementer packet with `--predecessor` identifying
the prior packet digest. Concurrent publication is safe because packets are immutable.
In multi-repository `/spec-run`, each leaf repository is passed as `--work` without
`--ai-dir`. A leaf without local knowledge uses the full bootstrap.

Role packets live at `<git-common-dir>/orchestrail-context/packets/`, shared across the
repository's worktrees. Operators manage retention. An operator may remove that packet
store manually after confirming all workers have finished using its snapshots.

Downstream checkpoint records can carry `packet_digest` as the packet's
`sha256:<hex>` digest and `task_contract_hash` as `sha256:` plus
`parts.contract.sha256`. The manifest supplies these identities. Worker receipts
establish what was loaded. The stable block, Solution Design
items and design-basis status provide shared architectural context. `parts.*.bytes`
reports the size of each part, while `bytes` reports the complete file and
`source_bytes` reports source input size where available.

A telemetry adapter may emit `context.loaded_bytes` with `quality: measured` only
when that role's receipt says `packet … fresh`, using the packet's `bytes`.
`context_hash` must use the telemetry adapter's keyed mapping of the packet digest.
The adapter owns the telemetry object. Provider cache reads and writes remain
unmeasured by the helper. Use separate usage telemetry for provider caching and token
or cost observations.

Run the standalone acceptance suite with
`python3 -I scripts/check-context-pack.py`. It uses disposable offline fixtures.
Run the full validator and deployment separately.

### Rules every workflow obeys

(Defined in `rules/contract-phase-control.md` — loaded into every conversation.)

- **Standalone phase boundaries** — invoke each standalone phase explicitly. `/spec-run` advances through
  its authorized development phases. The directly invoked `/deliver-spec` parent can
  also invoke Finalization after verifying integration. Standalone Finalization
  requires its own invocation after integration.
- **Test-first execution** — every leaf subtask goes through `/atomic-execution-tests` (RED) before
  `/atomic-execution-implement` (GREEN). The failing tests are a frozen contract, not a draft. Non-testable
  work passes an explicit, recorded gate. Contract: `rules/contract-tdd.md`.
- **Orchestrated mode** — `/spec-run` runs a whole spec with context-bounded sub-agents, one
  stacked branch per permanent unit, strictly sequential. Contracts: `rules/contract-orchestration.md`,
  `rules/contract-git-flow.md`. With `--repo <directory>=<base-branch>` flags one shared spec runs
  across several git repositories under a project root that is not itself a repository,
  one stack per repository (`rules/contract-git-flow.md → ## Multi-repository runs`). It never
  merges a PR or pushes to the base branch. Tracked `.ai/`
  knowledge and state follow repository policy; untracked consumer state stays local unless
  the user explicitly authorizes tracking it.
- **Composite delivery** — fresh single-repository runs use `per-composite`. A top-level
  leaf or a composite occupies one permanent stack position. Children start from the
  current composite tip and merge locally in sequence. Only permanent branches can
  receive PRs with `--allow-pr`. Existing branched tasks and multiple repositories
  retain `per-leaf`. For a fresh task, a cycle caused by grouping can also select
  `per-leaf` before work begins. Resume with the original flags and preserve the journal
  and recorded branch points. See the [recovery guide](SPEC-RUN-QUICKSTART.md#if-it-is-interrupted).
- **Continue, never restart** — read `state.md` first, resume from last completed step.
- **Wait for user on ambiguity** — present 2–3 options with trade-offs.
- **Trust mechanism** — trivial → execute autonomously; non-trivial → stop and ask.
- **Strict adherence to artifacts** — implement exactly what Discovery produced.
- **Direct child-workflow invocation for re-runs** — no `--step=N` flag; each child has a `## Guard` that checks for already-completed work.

---

### Hook coverage and retrospective timing

Project setup registers its canonical root in the user configuration registry. Install
owned Claude hooks with `bash scripts/install-hooks.sh install --from <source-checkout>`;
remove them with `bash scripts/install-hooks.sh uninstall`. Repeated installation is
idempotent and removal preserves unrelated user settings. The hooks activate only in
registered projects and do not discover runs from historical events. Configuration
locations honor `HOME`, `XDG_CONFIG_HOME` and `XDG_STATE_HOME`.

The same installer registers the git-rails `PreToolUse` handler, which checks Bash git
and gh commands in registered projects against `rules/contract-git-flow.md → ## Safety rails`. It runs
`hooks/git-rails.sh` from the source checkout and blocks the call when it cannot run, so
uninstall with the current installer before checking out a revision that lacks that file;
otherwise every Bash call in every project is blocked until you uninstall.

#### Limit strict Git checks to production

By default the hook protects `main`, `master`, `release/*` and the remote default branch, and
every pull request merge asks. To keep strict checks for production only, record the production
branches in the project itself:

```bash
git config --local orchestrail.productionBranch live      # repeat with --add for more patterns
git config --local orchestrail.productionBranch none      # no production branch of its own
git config --local --add orchestrail.productionTarget ep-cold-sun   # optional host or name
git config --local --unset-all orchestrail.productionBranch          # return to the default
```

`prod`, `production` and `release/*` are always production. Pull requests, comments, development
pushes and merges into development branches then pass without a prompt. Changes that may reach
production, loss of shared history and loss of uncommitted work still ask. `railway`, `vercel`,
`psql`, `alembic` and similar programs ask when the command names production. `railway` also asks
when the command names no environment.

One command may also build on its own earlier parts: write a file and stage it, write a commit
message in a literal heredoc and use it, open a pull request and merge it, or return to a
production branch and pull it from its own upstream. When the hook cannot read what an earlier
part did, for example after a script has run, it still asks or denies; use separate commands then.

Record the branch that deploys production even when it is called `dev` or `main`. Before a
merge the hook asks GitHub for the base branch, so an offline merge asks. Run
`git remote set-head origin -a` once if the clone does not record the default branch of `origin`;
until then every branch counts as shared, and a forced push asks. The setting applies to all
worktrees of the repository. The full result table is in
`rules/contract-git-enforcement.md → ## Production scope`.

A controller dispatches an explicit run/session/actor/checkpoint envelope. Native
completion must demonstrate that tuple and one canonical outcome report. Named workflow
coverage requires exactly one native Skill invocation. An unambiguously correlated
session with no Skill invocation may report `step: unknown`, providing observed coverage
without named workflow coverage. Unknown session coverage cannot suppress a named prompt
event. A matching accepted receipt for a named checkpoint suppresses only its corresponding
prompt event.
A pending checkpoint uses the adapter's serialized fallback once; uncertain correlated
delivery retries its frozen payload. Boundaries without demonstrated native evidence,
and harnesses without hooks, keep approximate prompt logging. Hook availability alone
does not prove workflow coverage. Run start/end remain prompt-driven executable calls.

Analyze selected run files from the checkout:

```bash
bash scripts/run-log-timing.sh -- /path/to/selected-run.jsonl /path/to/another-run.jsonl
```

The helper requires Python 3.11 or newer and jq, uses only the Python standard library,
and installs no home scripts. It privately snapshots only those original files without
changing them, reuses the same checkout's producer linter and verifies complete counts
and unchanged bytes. It never accepts jq-reserialized event rows. Failures return safe
structured unavailable results; known invalid observations remain disclosed exclusions.

`wall_ms` is the exact run boundary difference. Inclusive work span sums, work union,
observed work/waiting union, exclusive work union, uncovered gaps, explicit waiting,
raw overlap and distinct-worker parallel overlap are separate measurements. Exclusive
spans subtract all direct children, including waiting. Worker and named-step totals
become unavailable when constituent work has invalid ancestry; independent valid
components can still provide partial union coverage. Same-actor overlap invalidates
that actor's additive total. Spans measure elapsed activity, never CPU work; gaps
never imply waiting. Unknown session spans provide no named workflow-step summary.

All millisecond values are decimal strings, with exact numerator/denominator ratio
pairs. Keep them out of jq arithmetic. Zero wall time has no coverage ratio. Prompt
and legacy steps remain approximate without invented intervals; explicit notes match
exactly `approximate` or the case-sensitive prefix `approximate; `. Retrospectives
label source approximation, invalid observations, gaps and partial or unavailable
lint/graph coverage. See [script usage](../scripts/README.md#exact-run-timing) and
[the retrospective workflow](../workflows/retro.md) for output and denominator details.

---

## 8. Updating the System

Edit only in `~/projects/orchestrail/`. Then re-sync.

```bash
$EDITOR ~/projects/orchestrail/principles/python-standards.md   # or any other file
bash ~/projects/orchestrail/scripts/sync.sh
```

`scripts/sync.sh` is idempotent. It refreshes managed files that changed at the adapter's
declared destinations:

- Claude Code reads `~/.claude/skills/<name>/SKILL.md` and `~/.claude/CLAUDE.md`.
- Codex reads `~/.codex/skills/<name>/SKILL.md` and `~/.codex/AGENTS.md`.
- Projects with their own `AGENTS.md` keep their existing copy. Apply desired changes
  from `templates/AGENTS.md` directly to the project file.

### Stage provider artifacts without live installation

```bash
bash scripts/sync.sh --from /absolute/source --stage /absolute/new-empty-destination
```

Staging runs the complete validator, the three standalone finalization suites and the
instruction meter. It writes generated provider artifacts under the staged destination.
A missing or failing check stops staging before provider writes.
See [repository scripts](../scripts/README.md#focused-checks-and-staged-synchronization).

### Verify instruction loads and size

```bash
bash scripts/measure-context.sh check --root .
bash scripts/measure-context.sh measure --root . --workflow atomic-execution-tests --format json
bash scripts/measure-context.sh compare --before /absolute/before.json --after /absolute/after.json
python3 -I scripts/check-context-tiering.py
```

The meter reports word and UTF-8 byte counts for each harness, including the mandatory
closure and the upper bound with conditional loads. For a revision-bound comparison,
measure each clean checkout with the same engine and pass `--deployed-manifest` with a
manifest from its isolated deployment. `check` also runs before provider writes in normal
sync and staging. The fixture suite is a separate command.

### Run all tests

```bash
bash scripts/run-tests.sh
```

The test runner starts every unit of `scripts/test-set.json` exactly once, in parallel, and
never retries one: the default contract validator, the offline golden suite in shards, every
`scripts/check-*` suite (among them `scripts/check-inventory-amendment.py` for the validator's
frozen-inventory amendment and `scripts/check-knowledge-inventory.py` for knowledge inventory
resolution), the instruction checker, the instruction meter's `check` and the runner's own
suite. Sync's preflight and the runbook's `test:` command still run the contract validator
alone. The [scripts reference](../scripts/README.md#test-runner) holds the full option and
coverage reference.

| Option or variable | Effect |
|---|---|
| `--jobs N`, `ORCHESTRAIL_TEST_JOBS` | Job slots, 1 to 64; default the usable CPUs. A value of 1 selects the sequential fallback; a value above 1 makes the ceiling not applicable. |
| `--sequential` | Sequential fallback: one unit at a time in test-set order, without shards. |
| `--only ID[,ID...]` | Run only the named units; no ceiling and no coverage comparison. |
| `--report-dir DIR`, `--keep` | Keep the run directory at DIR, or keep the temporary one after a passing run. |
| `--list`, `--static-inventory` | Print the units, or every test method found by parsing the test sources. |
| `--compare-coverage BASELINE REPORT` | Compare a report and the current tree with a coverage baseline. |
| `--write-baseline REPORT OUTPUT`, `--previous BASELINE` | Write a coverage baseline, keeping the previous one's approved changes and coverage. |
| `ORCHESTRAIL_TEST_PYTHON` | The run interpreter, an absolute path; unset, `python3` on `PATH`. |

| Exit | Meaning |
|---|---|
| 0 | Every unit passed, no coverage violation, verdict other than `exceeded` |
| 1 | At least one unit did not pass |
| 2 | Usage or definition error before any unit started |
| 3 | Environment precondition failed (platform, interpreter, `pytest`, unit source) |
| 4 | Every unit passed and coverage holds, verdict `exceeded` |
| 5 | Another test run of this checkout holds the lock |
| 6 | Every unit passed and a coverage violation exists |
| 130, 143 | Interrupted by SIGINT or SIGTERM |

**Ceiling.** A full parallel run at default jobs on a reference host, a Linux x86-64 machine
with at least 8 usable CPUs and 14,336 MiB `MemTotal`, must end within 900 s. Verdicts:
`within` (at most 810 s); `within-margin-warning` (up to 900 s, stderr `CEILING MARGIN`);
`exceeded` (above 900 s on a quiet host, stderr `CEILING EXCEEDED`, exit 4); `exceeded-busy`
(above 900 s on a busy host, stderr `CEILING WARNING: <wall>s > 900s on a busy host`, exit
code unaffected); `not-enforced` for `--sequential` and for any run with an effective job
count of 1 (`--jobs 1`, `ORCHESTRAIL_TEST_JOBS=1` or one usable CPU), which runs the units
one at a time without shards and prints `CEILING NOT ENFORCED: sequential fallback` before
the first unit and after the summary; and `not-applicable` for an interrupted run, a partial
selection, a jobs override above 1, a host below the reference or a suspended run. A quiet
host has a one-minute load of at most 1.00 and at least 6,144 MiB `MemAvailable` at the
start and no other suite or test run before or during the run.

**Reference interpreters.** The ceiling binds CPython 3.12.16 (`MISE_PYTHON_VERSION=3.12.16`)
and the system CPython 3.14 (`/usr/bin/python3.14`), each in a virtual environment holding
`pytest` and named by `ORCHESTRAIL_TEST_PYTHON`:

```bash
MISE_PYTHON_VERSION=3.12.16 python3 -m venv <dir> && <dir>/bin/pip install pytest
/usr/bin/python3.14 -m venv --without-pip <dir> && <other dir>/bin/pip --python <dir>/bin/python install pytest
```

**Measurement.** Use a fresh worktree with a clean tree, remove every `__pycache__` below it,
wait for a quiet host (load, memory, no other suite), and run
`/usr/bin/time -v bash scripts/run-tests.sh` once per interpreter, as separate runs one after
the other, with `MISE_PYTHON_VERSION=3.12.16` set only for the 3.12.16 run. Acceptance needs
three consecutive qualifying runs per interpreter, each exiting 0 with verdict `within` or
`within-margin-warning`, no coverage violation and at most 15:00.00 elapsed; record every
attempt. The acceptance series on a quiet reference host took 665.8, 757.1 and 756.6 s under
CPython 3.12.16 and 751.3, 750.5 and 681.5 s under CPython 3.14, verdict `within`
([record](analysis/2026-12-04-test-suite-acceptance.md)).

**Coverage.** Every full run compares itself with `scripts/test-coverage-baseline.json` and
exits 6 on a missing, failing or newly skipped test, a group that runs fewer or skips more
tests, or a lost static test method. Write a new baseline from a sequential full run of a
clean `HEAD` with `--write-baseline <report> <new file> --previous scripts/test-coverage-baseline.json`
and commit it in place of the old one. A test may leave, skip, run less or change identity
only through a complete `approved_changes` entry: `removed`, `skipped`, `count-reduced` and
`unit-removed` need `approved_by` `owner`; `renamed` and `clock-injected` need
`independent-review` and passing `replacements`; `reduced-scale` needs `independent-review`
or `owner` and a tracked `evidence` file proving the smaller workload crosses every boundary
of the original. Every change to a test file also needs an independent review whose record
confirms that no test-data row, `subTest` parameter set or assertion was deleted or weakened
and no literal size, count, duration or memory value that sets a test's work was reduced.

### What NOT to do

- Edit adapter and skill sources in the Orchestrail checkout. Changing a managed
  installation file outside the checkout causes a conflict at the next sync.
- Do **not** edit `templates/AGENTS.md` and expect existing projects to update.
  Existing projects keep their own copy.

### Where each edit lands

| You edit                                    | Effect after `scripts/sync.sh`                                              |
|---------------------------------------------|---------------------------------------------------------------------|
| `workflows/<x>.md`                          | Skill `x/SKILL.md` updated at both declared targets |
| `harness/<name>/always-on.md`              | The harness global instructions are refreshed with its capability declaration |
| `rules/<x>.md`                              | Skill `rule-<x>` updated at both declared targets |
| `rules/reference/<x>.md`                    | Owned on-demand skill `ref-<x>` updated at both declared targets |
| `principles/<x>.md`                         | Skill `principle-<x>` updated at both declared targets |
| `templates/AGENTS.md`                       | New projects get the new template; existing projects unaffected      |
| `scripts/setup-new-project.sh` / `scripts/sync.sh`          | Effective on next invocation                                        |

### Propagating rule changes to existing projects

Run `scripts/sync.sh` after editing an Orchestrail rule. Registered projects use the
installed rules and receive refreshed links at each adapter's declared project link path.

---

## 9. File Roles Quick Reference

### Repository root

| File                       | Role                                                                              |
|----------------------------|-----------------------------------------------------------------------------------|
| `docs/USAGE.md`            | This document.                                                                    |
| `docs/SPEC-RUN-QUICKSTART.md` | Operating procedure for `/spec-run`: preflight, the batch gate, what stops the run, the branch stack you get, merging and `/restack`, interruption recovery. |
| `scripts/validate-contracts.sh`    | Contract checks across the three layers, including optional tracked-file public hygiene. Run by `scripts/sync.sh` before every deploy; any failure blocks deployment. |
| `scripts/run-tests.sh`             | Run all tests: every unit of `scripts/test-set.json` once, in parallel, within a 900 s ceiling and against the committed coverage baseline. See [Run all tests](#run-all-tests). |
| `scripts/sync.sh`                  | Deploy skills and global instructions to declared harness targets. The source tree defaults to the repository root (the parent of `scripts/`). `--from <dir>` takes precedence over `ORCHESTRAIL_HOME`. |
| `scripts/validate-task.sh`         | Applies the canonical contracts to ONE task directory's artifacts (`state.md`, `plan.md`, `description.md`) rather than to the workflow definitions. Run by `/discovery-finalize` and `/execution-finalize`; exit 1 blocks the phase. |
| `scripts/state-tool.py`    | Optional reader and editor of one task's `## Subtask Progress` section: structural parser, per-task lock, expected revision, idempotent operation receipts, one JSON result per call. No workflow calls it yet; see section 11. |
| `scripts/run-log-timing.sh` | Exact offline timing for explicit original run files; source-only Python engine, private validated snapshots and structured coverage. |
| `scripts/capture-output.sh` | Optional bounded tool output: runs one check once, stores both streams byte for byte and prints a bounded preview with an output reference; reads and verifies stored bytes. See section 12. |
| `scripts/log-step.sh`              | Append-only run log writer. Stamps its own timestamps and derives durations, so no duration is ever model-guessed. Exits 0 on every error path — logging never blocks a pipeline. |
| `scripts/setup-new-project.sh`     | Seed project instructions, skill links, the knowledge base and `.gitignore`, then register the project. |
| `scripts/link-skills.sh`           | Workaround for Claude bug: symlink `~/.claude/skills/` into project `.claude/skills/`. |

Keep private hygiene patterns in a local file outside the repository. Set
`ORCHESTRAIL_HYGIENE_DENYLIST` to its path, or place it at
`$XDG_CONFIG_HOME/orchestrail/hygiene-patterns.txt` (default:
`~/.config/orchestrail/hygiene-patterns.txt`). Never commit this file. Patterns are
literal case-insensitive substrings; comments and blank lines are ignored.

Run `bash scripts/validate-contracts.sh --hygiene-only` for the tracked-file scan alone. Use
`--root <repository>` and `--denylist <file>` to select a checkout or override the local
pattern file. Explicit scans fail closed when inputs are missing or unreadable, the
pattern file is empty, scanning fails, or the index is empty. The full contract suite
reports its two private-pattern scans as `SKIP` when no local patterns are configured;
its synthetic scanner fixtures always run. The scanner reads every indexed path,
including newly staged knowledge files and tracked logs, and scans symlink target text
without following it. Only the original source specification is exempt. Empty tracked
files are clean. Logs and local machine settings stay ignored in this repository.

### `rules/`

| File                       | Role                                                                              |
|----------------------------|-----------------------------------------------------------------------------------|
| `contract-phases` | `load: on-demand`. Canonical status templates, receipt anchor, bootstrap and capability tables. |
| `contract-state-files` | `load: on-demand`. Protected task state, relocation constraints, legacy tasks and the file-contract index. |
| `contract-language`              | `load: always`. Every project file in English. Set chat language preferences in the project-local `CLAUDE.md` or `AGENTS.md`. |
| `contract-git-flow` | `load: always`. Every Git safety rail, its Enforcement, owner approval and refusal handling. Commit and finalization anchors point to their full contracts. |
| `contract-orchestration`         | `load: always`. Roles (Orchestrator / Arbiter / Implementer / Validator), context boundaries, shared-file discipline, class A/B escalation, the Discovery batch gate. |
| `contract-tdd`                   | `load: always`. TDD contract: RED→GREEN cycle, test-level gate (unit/integration/contract/smoke/none), what counts as RED, frozen-test-set rule during GREEN, characterization mode (`pinned`) for behaviour-preserving work, `atomic-tests:` status vocabulary. |
| `contract-run-log` | `load: always`. Nonblocking telemetry, exact runtime and legacy vocabulary, privacy and the sole historical reader. |
| `contract-quick-flow`            | `load: always`. Quick vs full tier: four-condition escalation gate, what the quick path skips and still mandates (inline contract + inline TDD step), mid-flight promotion to full. |
| `bootstrap-*.md` | `load: on-demand`. Phase context, load order and behaviour. |
| `protocol-autonomous-decision`, `protocol-subtask-classifier` | `load: on-demand`. Decision criteria and escalation, subtask classification and decomposition. |
| `protocol-*-conduct` | `load: on-demand`. Phase conduct cited by the corresponding bootstrap. |
| `procedure-blocker-reconciliation` | `load: on-demand`. Atomic execution blocker classification and resumption. |
| `harness/<name>/always-on.md` | Source of the global instruction file for each harness. |

Specialized contracts are loaded by their declared consumers. Normative content remains
in top-level rules; no historical or optional reference substitutes for these obligations.

| Family | Scoped owners |
|---|---|
| Phase control | `contract-phase-control` remains always-on. `contract-workflow-context`, `contract-execution-control`, `contract-flow-tiers` and `contract-finalization-state` apply at their declared workflow boundaries. |
| Git operations | `contract-git-branches`, `contract-git-commits`, `contract-git-publication`, `contract-git-repositories`, `contract-git-finalization`, `contract-git-finalization-evidence` and `contract-git-enforcement` define the unchanged operation contracts. |
| Logging | `procedure-run-log`, `contract-run-log-routing`, `contract-run-log-values`, `contract-run-log-writes`, `contract-run-log-intervals` and `procedure-run-log-lint` separate caller routing from producer and historical-reader behavior. `contract-hook-evidence` and `contract-hook-ownership` preserve native evidence and checkpoint ownership. |
| Task state | `contract-task-description`, `contract-task-plan`, `contract-state-progress`, `contract-state-layout`, `contract-state-receipts`, `contract-state-fixes` and `contract-spec-phases` define descriptions, plans and progress. `contract-project-files` and `contract-project-state` cover project knowledge. |
| Model requests | `contract-model-selection` loads `contract-model-guidance`, `contract-model-reasoning` and `contract-task-plan` before resolving supported requests. |
| Context reuse | `contract-context` owns packet consumption, receipts, expansion, epochs and trust. `contract-workflow-context` owns stable-pack substitution. |
| Project navigation | `contract-codegraph-navigation` governs per-root setup, verified source scope, graph-first relationship queries and direct search fallback in Claude Code and Codex. |
| Tool output | `contract-output` owns capture, reading, search sufficiency and evidence of check output for the five check-running workflows. |

### `principles/`

| File                       | Role                                                                              |
|----------------------------|-----------------------------------------------------------------------------------|
| `code-quality.md`          | Always-on. Clean layered architecture, SOLID, naming, functions/classes, error handling, Repository pattern, DI, forbidden list. |
| `python-standards.md`      | Always-on. Type hints, Pydantic v2, async rules, FastAPI patterns, SQLAlchemy 2.0 async, structlog, project structure, Python forbidden list. |
| `testing-standards.md`     | Always-on. Test *style*: behavior-not-implementation, AAA, InMemory repos, layer coverage targets, naming, edge cases. Maps the TDD sequence onto the workflows that execute it (`rules/contract-tdd.md` owns the *process*). |
| `infra-standards.md`       | Always-on. IaC general rules, Terraform layout, IAM least privilege, Docker, observability, config.|

See the [pipeline reference](PIPELINE.md) for phase order, status definitions and the child-command table.

### `workflows/`

| File                            | Role                                                                              |
|---------------------------------|-----------------------------------------------------------------------------------|
| `discovery.md`            | Discovery orchestrator. Sequentially calls `discovery-analyze`, `discovery-decompose`, `discovery-design`, `discovery-finalize`. |
| `execution.md`            | Execution orchestrator. Loops atomic-execution + atomic-validation per T-XX, then `execution-finalize`. |
| `validation.md`           | Validation orchestrator. Sequentially calls `validation-contract` … `validation-finalize`.        |
| `finalization.md`             | Separately invoked post-merge task closure; required evidence/recovery, mandatory safe cleanup, knowledge and audited archival. |
| `atomic-execution.md`     | Single T-XX execution: `atomic-execution-tests` → `atomic-execution-implement` → `atomic-execution-finalize`.            |
| `atomic-validation.md`    | Single T-XX validation: `atomic-validation-check` → `atomic-validation-propose` → `atomic-validation-close`.                |
| `discovery-analyze.md`                 | Discovery step 1: read spec + root state + minimal code, record assumptions, set the `flow:` tier, write `## Task Analysis`. |
| `discovery-decompose.md`               | Discovery step 2: split into 1–8 T-XX subtasks, create `T-XX/description.md` (six sections, incl. `## Test Plan`), write `plan.md → ## Subtasks`. |
| `discovery-select-model.md`            | Discovery step 2.5 (full flow): recommend from the cached catalog; `--refresh` authorizes research. Bulk mode writes optional `Model (Claude)` / `Model (Codex)` columns with explicit legacy migration; `/discovery` calls it after decomposition. |
| `discovery-design.md`                  | Discovery step 3: generate 2–3 architectural variants and decide via the Autonomous Decision Protocol (`--step-by-step` waits for the user). |
| `discovery-finalize.md`                | Discovery step 4: sanity check, compress, set `discovery: complete`, invoke `discovery-archive`, update root files. |
| `discovery-archive.md`                 | Discovery step 4b: move `## Task Analysis` (except `### Assumptions`), `### Variants` and `### Rejected` into `state-archive.md`, leaving pointer lines. Called by `discovery-finalize` — never before `discovery: complete`. |
| `execution-execute.md`                 | Execution step 1: per-T-XX atomic-execution → atomic-validation loop.             |
| `execution-finalize.md`                | Execution step 2: write `## Execution Report`, mark `execution: complete`.        |
| `validation-contract.md`                | Validation step 1: verify Invariants, Acceptance Criteria, Off-limits.            |
| `validation-review.md`                  | Validation step 2: code review (readability, architecture, security, edge cases). |
| `validation-issues.md`                  | Validation step 3: numbered issue list with priorities, wait for user decision.   |
| `validation-create-fixes.md`            | Validation step 4: create fix-task directories from approved issues.              |
| `validation-classify-fixes.md`          | Validation step 4a: route approved fixes to shared or dedicated branches.         |
| `validation-execute-fixes.md`           | Validation step 5: run atomic cycles for each fix-task.                           |
| `validation-finalize.md`                | Validation step 6: compress, list deferred, mark `validation: complete`.          |
| `atomic-execution-tests.md`                  | Atomic-execution step 1 (TDD RED): classify test level, write failing tests from `## Acceptance Criteria`, run them, verify they fail for the expected reason. |
| `atomic-execution-implement.md`              | Atomic-execution step 2 (TDD GREEN): run the `## Steps` from `T-XX/description.md` until the RED tests pass, then refactor. |
| `atomic-execution-finalize.md`               | Atomic-execution step 3: update statuses in parent `state.md` + `plan.md`, roll up a composite parent, compress. |
| `atomic-validation-check.md`                  | Atomic-validation step 1: check against Acceptance Criteria, find bugs, issue verdict. |
| `atomic-validation-propose.md`                | Atomic-validation step 2: propose Do Now / Do Later / Optional improvements; wait for user. |
| `atomic-validation-close.md`                  | Atomic-validation step 3: mark complete, parent `plan.md` status `reviewed`.      |
| `spec-draft.md`                 | Standalone SDD authoring: a raw task (link, text, or file) → one development-ready spec in `.ai/specs/`. Interactive by default, autonomous with `--auto-mode`. A separate Devil's Advocate critic reviews the draft for at most 10 rounds; ready for development needs 95/100 with no open critical or major finding. Isolated — creates no task directory and starts no pipeline. |
| `spec-sync.md`                  | Reconcile a finished task's implementation back into its spec. Owns requirement-content reconciliation after Discovery starts; every edit cites the recorded divergence. Finalization may only relocate the spec and journal mechanical links. Called by `/validation-finalize`, runnable standalone. |
| `bugfix.md`                     | Governed entry point for a defect: reproduce → freeze the reproduction as a failing test → fix → verify → record. Runs the quick tier; hands over to the full path when the quick gate returns `full`. |
| `adr-new.md`                    | Write an ADR at the moment the decision exists, from a task directory or a bare decision. `--provisional` records a Discovery decision before the task finishes; `/validation-finalize` promotes it instead of writing a second record. |
| `context-pack.md`               | Build or check `.ai/context-pack.md` from six stable sources per present knowledge layer. Reuse requires content-hash verification. Role packets add task context under the packet contract. |
| `retro.md`                      | The only reader of the run log. Aggregates runs across projects and reports what to change in the workflows, with the evidence each finding rests on. |
| `spec-run.md`                   | Orchestrator: one spec → stacked branch per permanent unit → review-ready PRs, via context-bounded sub-agents. |
| `deliver-spec.md`               | One-invocation delivery: draft review, validated stack, integration, Finalization and closure publication with existing session access. |
| `restack.md`                    | Replay the branch stack after the human merges part of it — works with merge, rebase, or squash. |
| `validation-classify-fixes.md`          | Validation step 4a: classify fixes into shared vs dedicated branches using the quick-flow gate. |
| `composite-validation.md` | Integration validation for a Type 2 composite, after every child is individually reviewed. The root starts review after local integration in `per-composite`. The last child close triggers it in `per-leaf`. |
| `onboard-legacy-project.md`     | One-time: analyze an existing codebase and fill every `.ai/` file so later phases start from context instead of re-reading the code. Run after `scripts/setup-new-project.sh`. |
| `suggest-commit-message.md`     | Utility: copy-ready commit message for the current changes (session context by default, git with a flag). |
| `suggest-pr-description.md`     | Utility: copy-ready PR description — summary, how it works, how to test. |
| `suggest-commit-pr.md`          | Utility: runs both of the above with the same arguments. |
| `compress-state.md`             | Utility: remove stale state-file content while preserving required-empty fields and the Protected Sections Contract. |

### `templates/`

| File                       | Role                                                                              |
|----------------------------|-----------------------------------------------------------------------------------|
| `AGENTS.md`                | Codex template copied to project root. Contains Role, Project Context (TODO), Commands (TODO), Workflow, full set of standards. |
| `subtask-description.md`   | T-XX subtask description skeleton — all six sections: Goal, Context, Scope, Steps (3–15), Acceptance Criteria, Test Plan. Reference skeleton only; it is not copied into projects. |
| `spec.md`                  | Task spec template: H1 title, Goal, Acceptance Criteria, Out of Scope, Notes. Copy to `.ai/specs/<NN>-<slug>.md`. |

---

## 10. Status & Contract Quick Reference

### Subtask statuses in `plan.md`

| Status        | Meaning                                                  |
|---------------|----------------------------------------------------------|
| `not-started` | Not touched                                              |
| `in-progress` | Atomic execution running                                 |
| `done`        | Execution complete, validation not run                   |
| `reviewed`    | Execution + atomic validation both passed                |
| `blocked`     | External dependency / invariant conflict                 |
| `deferred`    | User chose to postpone                                   |
| `not-reached` | Session ended before this subtask was reached            |

### Phase statuses in `state.md → ## Phases`

`not-started` | `in-progress` | `complete`

Finalization adds `- finalization: not-started | in-progress | complete`; a missing marker
means `not-started` and never invalidates prior Validation. Its stable journal keeps independent
outcomes and operation checkpoints (`pending`, `prepared`, `applied`, `verified`, `blocked`,
`preserved`) plus immutable failed/recovered execution observations. Canonical definition:
`contract-finalization-state → ## Finalization`; schema authority: `scripts/phase-finalize.py` header.

### `## Subtask Progress` block (one per T-XX)

```
T-XX | <name> | atomic-tests: <status> | atomic-execution: <status> | atomic-validation: <status>
  last_action: <one line>
  target_files: <comma-separated, write even when empty>
  blocker: <none | description>
  notes: <decisions or deviations, write even when empty>
```

Atomic statuses (`atomic-execution` / `atomic-validation`):
`not-started` | `in-progress` | `complete` | `blocked` | `skipped` | `failed`.

`atomic-tests` statuses: `not-started` | `red` | `pinned` | `green` | `n-a` | `failed`.
A block written before the TDD step existed has no `atomic-tests:` line; read it as
`not-started` and do not error.

Under `/spec-run` the block also carries `branch:`, `base_branch:`, `base_commit:`,
`commits:`, and `pr:`; a multi-repository run adds `repo:` before them and records the
repository set in a task-level `## Repositories` section. Composite subtasks use a `[composite]` block with
`rollup:` / `integration-validation:` / `children:` instead of the three atomic status fields.

A block may also carry a tool-managed `state_receipts:` line, written only by
`scripts/state-tool.py` (section 11). Never edit or remove it by hand; a block without it
is valid.

### `## Fix-Tasks` block

```
## Fix-Tasks
fixes-created: complete
fixes-count: <N>
Created: T-XX-fix-<slug>, ...
```

When none: `fixes-count: 0` and `Created: none`.

Full canonical formats: `rules/contract-phases.md`.
Extended rationale + examples: `rules/contract-state-files.md`.

---

## 11. State Tool

`scripts/state-tool.py` reads and edits the `## Subtask Progress` section of one task
`state.md` through a structural parser instead of free-text edits. It is optional:
no workflow calls it yet, and the canonical formats in `rules/contract-phases.md` remain
the contract, so the manual procedure below stays valid. It needs Python 3.11 or newer and only
the standard library. `--root` is the project root; `--task` is the task directory
(`.ai/tasks/todo/<task-name>/`), resolved from the current directory, and must lie
inside the root. The tool writes only that task's `state.md`, its lock file and its own
temporary file; it never writes git fields, unknown fields or `children:` after creation,
never creates the section and never deletes or repairs a block.

### Commands

```bash
python3 scripts/state-tool.py get         --root R --task T [--block ID] [--field NAME]
python3 scripts/state-tool.py validate    --root R --task T [--block ID]
python3 scripts/state-tool.py set         --root R --task T --block ID --expected-revision REV \
    --operation-id OP --field NAME=VALUE [--field ...] [--note TEXT ...] [--lock-wait-seconds N]
python3 scripts/state-tool.py append-note --root R --task T --block ID --expected-revision REV \
    --operation-id OP --note TEXT [--note ...] [--lock-wait-seconds N]
python3 scripts/state-tool.py add-file    --root R --task T --block ID --expected-revision REV \
    --operation-id OP --path P [--path ...] [--lock-wait-seconds N]
python3 scripts/state-tool.py init-block  --root R --task T --block ID --kind leaf|composite \
    --name NAME --expected-revision REV --operation-id OP \
    [--target-file P ...] [--children ID,ID...] [--note TEXT ...] [--lock-wait-seconds N]
```

| Command | What it does |
|---|---|
| `get` | Report the blocks (or one block, or one field) with header statuses, fields and continuation lines. Creates, changes and deletes nothing. |
| `validate` | Check structure, status vocabularies, the static lifecycle rules and `state_receipts:` lines without writing; exits 3 before 6 when both kinds of error exist and lists every error. |
| `set` | Change header statuses (`atomic-tests`, `atomic-execution`, `atomic-validation`; `rollup`, `integration-validation` on a composite) and `last_action` / `blocker`, optionally appending notes in the same write. Lifecycle rules (no tests-status downgrade, `pinned` only to `green`, completion needs `green` tests, a justified `n-a`, or the pre-TDD note on a block without `atomic-tests:`) are checked on the fields the write changes. A tests status cannot be changed to a value other than `green` or `n-a` while execution is `complete`. |
| `append-note` | Append notes; existing note text is never changed. A note that is empty or only whitespace is refused. |
| `add-file` | Add paths to `target_files:`; listed paths are kept and a call that adds nothing is `unchanged`. A path that is empty, only whitespace, or has leading or trailing whitespace is refused. |
| `init-block` | Insert a new leaf or composite block with its canonical initial lines at the end of the section; an existing block is never changed. |

For `init-block`, `--kind composite` requires `--children` and `--note` and refuses
`--target-file`; `--kind leaf` refuses `--children` (exit 2, `invalid-arguments`).

stdout carries exactly one JSON object (`schema_version` 1) with `command`, `task`, `result`
(`read`, `valid`, `invalid`, `applied`, `already_applied`, `unchanged` or `rejected`), `errors`,
`warnings`, `source_revision` and `stale_temp_files`; `get` adds `contract_version` and, when it
reads, `blocks`; write commands add `operation_id`, `block_id`, `block_kind`, `result_revision`
and `changed_fields`. Diagnostics go to stderr only. The acceptance suite
runs with `bash scripts/validate-contracts.sh --state-tool-only`.

`get` and `validate` also compare the task's entry in the project memory with its leaf
blocks. They read `.ai/memory/state.md` under the root and take every line under
`## Active Tasks` or `## Done` that names the task directory (a name followed by `.` names
another directory). A claimed number of reviewed leaves (`all ten leaves reviewed`,
`9 of 10 leaves reviewed`; digits or the words one to twenty) must equal the leaves whose
`atomic-validation` is `complete`; `all` also needs every leaf complete and `of M` needs M
leaves; a number after a dash, a letter or another number word (`twenty-one`, `twenty–one`,
`twenty one`) is no claim. A pull request range `#A–#B` (en dash or hyphen, the second `#`
optional) must not hold any `#N` of the `pr:` value of a leaf whose `atomic-validation` is
not `complete`; numbers no leaf records are ignored. Otherwise the warning
`memory-state-mismatch` is added; it never changes the exit code. The memory file is read
only when it is a regular file reached without a symbolic link, of at most 1 MiB of UTF-8,
on a platform that can refuse links; otherwise nothing is compared and no warning or error
results.

### Write protocol

1. Read the current revision: `source_revision` of a `get`, or `result_revision` of the
   previous write (`sha256:` and 64 hex characters).
2. Pass it as `--expected-revision` and choose a fresh `--operation-id` for the change
   (first character a letter or digit, then letters, digits, `.`, `_` or `-`; 64 characters
   at most).
3. The tool takes the per-task lock `<task>/.state-tool.lock`, waiting at most
   `--lock-wait-seconds` (default 5, at most 600), rereads `state.md`, refuses with exit 4
   when its revision differs, changes only the named fields plus the block's
   `state_receipts:` line, and replaces `state.md` by renaming its own temporary file
   `<task>/.state.md.<token>.tmp` after checking that nobody changed the file meanwhile.

Every applied write records its operation id and a digest of its inputs on the block's
`state_receipts:` line, which keeps the 20 newest entries. Repeating a recorded operation id
with the same inputs returns `already_applied` with exit 0 and writes nothing, whatever its
expected revision; the same id with other inputs is exit 8. After a timeout, a crash or a
lost result, repeat the identical command: a write killed before the rename leaves
`state.md` unchanged (its temporary file stays and is listed in `stale_temp_files`) and the
repeat applies once; a write killed after the rename is answered `already_applied`. An
interrupt (Ctrl-C) or a termination signal counts as a kill: the tool ends by the signal
without a JSON object, an exit code from the table or a traceback, also while it waits for
the lock; only an interrupt that arrives before the script's first statement runs — while
the interpreter starts or compiles the script — can still print the interpreter's own
traceback, which may name the script at line 0.

An `unchanged` result writes nothing and records no receipt, so its operation id is not
reserved: the same id may later be applied to that block with any inputs, and the receipts
line lists only applied operations.

A lock still held at the end of the wait is exit 5 with `lock_owner` (the recorded owner
metadata, or null unless the whole lock file is one JSON object of at most 64 KiB that can be
reported as standard JSON), `lock_age_seconds` (null when the start time is missing,
unreadable or in the future) and `stale_suspected` (an age of 600 seconds or more). Age
never proves the owner is gone, so the tool never deletes, truncates or takes over a held
lock. The kernel releases the lock when its holder exits; a lock file left behind with old
metadata does not block the next write.

### Exit codes

| Exit | Meaning | Error codes |
|---|---|---|
| 0 | Read, valid, applied, already applied or unchanged | — |
| 1 | Unexpected internal error | `internal-error` |
| 2 | Invalid invocation | `invalid-arguments`, `unknown-command`, `malformed-revision`, `invalid-operation-id`, `path-outside-root` |
| 3 | Structure or version refused | `state-missing`, `section-missing`, `section-duplicate`, `block-missing`, `block-duplicate`, `malformed-block`, `malformed-receipts`, `unrecognized-prefix`, `unknown-header-field`, `unsupported-contract-version`, `unsupported-encoding` |
| 4 | Revision conflict | `revision-conflict`, `state-file-changed` |
| 5 | Lock busy | `lock-busy` |
| 6 | Field, value or invariant refused | `invalid-value`, `invalid-path`, `read-only-field`, `field-not-applicable`, `n-a-unjustified`, `completion-without-tests`, `downgrade`, `pinned-transition`, `invalid-transition`, `pre-tdd-not-applicable`, `block-exists`; for `validate` also `required-field-missing` |
| 7 | File system or runtime | `io-error`, `unsafe-state-file`, `unsafe-lock-path`, `locking-unavailable`, `python-too-old` |
| 8 | Operation conflict | `operation-conflict` |

Exits 4, 5, 6 and 8 refuse a write, and stderr then carries the sentence
`Do not edit state.md by hand to bypass this refusal.` A refusal is never bypassed by a
manual edit: reread and retry with the current revision, wait for the lock, correct the
value, or choose a new operation id. The manual procedure below is for when the tool is
absent or cannot run in the environment, never for overriding its answer.

### Manual fallback

When the tool is absent or cannot run, edit the block by hand in this order:

1. Stop all concurrent writers of this task's `state.md` (other agents, sessions and tool
   runs) before editing.
2. Read the whole block, including its continuation lines and any `state_receipts:` line.
3. Change only the needed fields, in the canonical format of `rules/contract-phases.md`;
   never remove `notes:`, `target_files:`, `tdd:` or git field lines, and never edit or
   remove a `state_receipts:` line.
4. Review the diff of `state.md` and confirm that nothing outside those fields changed.
5. Run `scripts/validate-task.sh` on the task directory and fix every `[FAIL]` it reports.
6. Record the reason for the manual edit in the block's `notes:`.

### Limits

- External editors and agents that edit `state.md` directly ignore the lock. The check
  before the rename refuses a write whose file changed meanwhile (exit 4,
  `state-file-changed`), but an edit outside that window is not prevented; stop other
  writers while the tool runs as well.
- Local filesystems only: the lock is an advisory `flock` lock (taken through Python's
  `fcntl` module), which network filesystems may not honour. Locking across hosts is not supported.
- Without `fcntl` (for example on Windows) only `get` and `validate` work; write commands
  exit 7 `locking-unavailable`. Read commands on such a platform are not covered by the
  acceptance suite.
- Leftover temporary files `.state.md.*.tmp` are listed in `stale_temp_files` by every
  command and never deleted by the tool, nor read as state. Remove them by hand once no
  write is running.
- `set` refuses to change `last_action` or `blocker` when the value continues on following
  lines (exit 6, `invalid-value`), because it replaces the field line only and never deletes
  text; edit such a block by the manual procedure above, or append a note. Fenced text
  placed under a field line is not a continuation line: `set` replaces the field line and
  leaves the fenced lines, and blank lines directly before them, where they are. `add-file`
  likewise refuses a `target_files:` value that continues on following lines (exit 6,
  `invalid-value`), because it reads entries from the field line only.
- A hand-edited `atomic-tests` value outside the vocabulary counts as `not-started`: `set`
  replaces it with any vocabulary value except `green`.
- A `state.md` the caller cannot open for writing is never replaced (exit 7, `io-error`). An
  applied write replaces the file by rename, so the new file belongs to the user who ran the
  tool; its permission bits are kept, its owner and group are not.
- File shape: `state.md` must be UTF-8 without a byte order mark, carriage returns or NUL
  bytes (exit 3, `unsupported-encoding`). A blank line is an empty line. Inside a block a
  line holding only one or two spaces makes the block malformed (exit 3, `malformed-block`)
  and a line of three or more spaces is a continuation line; `init-block` treats a
  spaces-only line as the last non-blank line of the section.
- Fences inside the section: a fence opened at column 0 ends the block before it. A fence
  opened at one to three spaces inside a block stays part of that block, together with
  blank lines directly before it; its lines are never reported, changed or used as an
  insertion point. An in-block fence that is never closed makes its block malformed (exit
  3, `malformed-block`). A column-0 fence that is never closed hides every later block up
  to the end of the file: `get` and `validate` do not see them and a command that names
  one exits 3 `block-missing`. `init-block` that names the block holding an unclosed
  in-block fence exits 3 `malformed-block`, and `init-block` for a new block id exits 1 in
  both cases; nothing is written either way. Close the fence by hand first.

### Ignore rules for the auxiliary files

The lock file and the temporary files sit next to the task `state.md`. This repository and
new consumer projects ignore `.state-tool.lock` and `.state.md.*.tmp` through `.gitignore`
(`scripts/setup-new-project.sh` adds both entries; `scripts/sync.sh` does not). An existing
consumer project that tracks `.ai/` adds the two lines by hand or reruns
`scripts/setup-new-project.sh`, which appends both and leaves the knowledge base tracked: when
`git ls-files .ai` lists a tracked file, the script skips its `.ai/` entry and says so. No
ignore rule may match a task `state.md`. A project that ignores `.ai/` already ignores both
files.

## 12. Bounded Tool Output

`scripts/capture-output.sh` runs one check exactly once, stores its complete stdout and
stderr byte for byte, and prints a bounded preview instead of the whole output. It is
optional: it needs Python 3.11 or newer and only the standard library, and when it is
disabled, refuses a command before launch or is unavailable, the check runs through its
ordinary native path. The `contract-output` rule tells the check-running workflows when to
use it and how to read and cite its results. Workflows call the launcher by its literal
absolute path under the configured `ORCHESTRAIL_HOME`.

### Commands

```bash
bash /abs/orchestrail/scripts/capture-output.sh run [--limit-bytes N] [--purpose PURPOSE] \
    [--parser auto|none|PARSER] [--timeout-seconds S] -- PROGRAM [ARGUMENT...]
bash /abs/orchestrail/scripts/capture-output.sh read --artifact ID --stream stdout|stderr \
    (--full | --offset B --length N) [--manifest-sha256 HEX] [--work DIR]
bash /abs/orchestrail/scripts/capture-output.sh verify --reference "OUTPUT LINE" [--work DIR]
bash /abs/orchestrail/scripts/capture-output.sh limits
```

| Command | What it does |
|---|---|
| `run` | Starts the child once from the current directory with standard input from `/dev/null`, stores both streams under the repository's store, publishes the artifact and prints the preview. `--purpose` is `test`, `lint`, `build`, `validate`, `search` or `other`; `--parser` selects `pytest@1`, `unittest@1`, `orchestrail-validator@1`, `locations@1`, `none` or `auto` (the default); `--timeout-seconds` kills the child's whole process group after S seconds. |
| `read` | Prints exact stored bytes of one stream, the whole stream with `--full` or one byte range, only after the whole stored stream matches its manifest; each successful read appends one record to the artifact's `reads.jsonl`. It never runs the original command. |
| `verify` | Checks an `OUTPUT` line against the stored artifact and prints one JSON object with `status` `ok` or an error code. |
| `limits` | Prints one JSON object with the default and minimum limit, the parser identifiers and the purposes. |

`run` refuses an argument vector that carries a git or gh word (`git-command-refused`) or
the logging helper (`log-step-refused`), before any Git lookup or launch: Git, gh and run
logging keep their native paths and their own safety checks. A refusal exits 125 with
empty stdout and one `capture-output: <code>: started=no: <detail>` line on stderr, so the
caller knows the child never ran and may use the native path.

### Preview lines

The default limit is 8192 bytes for the whole preview (`--limit-bytes` sets another value
of at least the `minimum_limit_bytes` that `limits` reports). The limit never cuts stored
bytes; it only decides how much of them the preview shows. Every preview has this shape:

```text
capture: v1 <artifact id>
command: <exit:N | signal:NAME | interrupted:NAME | timeout:Ss | launch-error:CODE>
capture-status: <complete|partial|failed|not_started>
stderr: bytes=<observed> stored=<stored> lines=<lines> binary=<yes|no>
stdout: bytes=<observed> stored=<stored> lines=<lines> binary=<yes|no>
diagnostics: parser=<id|none> records=<n> shown=<k> failed=<n|unknown> errors=<n|unknown> passed=<n|unknown> skipped=<n|unknown> next=<stream>:<offset>|none
truncated: <yes|no>
<blocks: failing records first, then whole streams or head and tail excerpts>
retrieve: bash '<absolute helper path>' read --artifact <id> --manifest-sha256 <digest> --stream <stdout|stderr> --offset <byte> --length <bytes>
OUTPUT <artifact id> | sha256:<manifest digest> | <command outcome> | capture:<status>
```

The `command:` line reports how the command ended and `capture-status:` reports whether
every byte was stored; read them separately. `exit:0` with any capture status other than
`complete` is incomplete evidence, never a pass. The byte, line and record counts are size
diagnostics of the stored output, nothing more. `truncated: yes` means part of the stored
output is not shown; use the `retrieve:` line (with the configured launcher path) or
`next=` to read the missing range. The final `OUTPUT` line is the output reference that
reports cite; `verify` confirms it later. A preview that could not be published starts
with `capture: v1 unpublished`, replaces the `retrieve:` line with `retrieve: none — <code>`
and ends with `OUTPUT none — <code>`.

`run` exits 0 only for a complete capture of a zero exit. Otherwise it returns the child's
status, 128 + n for a signal or a forwarded interruption, 124 for a timeout, 127 or 126 when
the program cannot start, and 125 for a refusal or an incomplete capture of a zero exit.
`read`, `verify` and `limits` exit 0 on success, 1 for a missing, corrupt or changed
artifact or a mismatched reference, 2 for usage, range, malformed-reference or
no-repository errors, and 3 for I/O errors or a missing runtime.

### Storage, disabling and removal

Artifacts live under `<git-common-dir>/orchestrail-output/<artifact id>/` (`stdout`,
`stderr`, `manifest.json`, `preview.txt` and, after the first read, `reads.jsonl`), with
directories of mode 0700 and files of mode 0600. Every worktree of the repository shares
the store, and `git status` never shows it. A published artifact never changes except for
appended read records.

Set `ORCHESTRAIL_OUTPUT_CAPTURE=off` to stop capturing: `run` then refuses with `disabled`
and workflows run their checks natively, while `read` and `verify` keep working on existing
artifacts.

The helper never deletes an artifact. To reclaim space, remove
`<git-common-dir>/orchestrail-output/` by hand (or single artifact directories inside it)
while no task runs; older `OUTPUT` lines then fail `verify` with `artifact-missing`.

The helper is not a permission boundary: wrapping a command needs the same permission as
running it, and the Claude git-rails hook recognises only the literal form
`bash <absolute path ending in /scripts/capture-output.sh> run|read|verify|limits …` in a
registered project; it denies every other spelling of the wrapper as `unsupported-form`.
The standalone acceptance suite runs with `python3 -I scripts/check-capture-output.py`.

## Removed integrations

Orchestrail retired its Windsurf and Devin integrations. Files from earlier installations
may still be present in these locations:

- Global Codeium paths `~/.codeium/windsurf/global_workflows` and
  `~/.codeium/windsurf/global_rules`.
- Project paths `.windsurf` and `.devin`.

From the Orchestrail source directory, run `bash scripts/report-legacy-artifacts.sh global`
or `bash scripts/report-legacy-artifacts.sh project <dir>` to list these objects without
changing them. Review each reported path. For an unused object, run the removal command
printed in its report line.

## Renamed commands and rules

| Kind | Old | New |
| --- | --- | --- |
| file | `rules/global-claude.md` | `harness/claude/always-on.md` |
| file | `templates/codex-global-AGENTS.md` | `harness/codex/always-on.md` |
| file | `workflows/PIPELINE.md` | `docs/PIPELINE.md` |
| rule | `git-flow` | `contract-git-flow`, `contract-git-branches`, `contract-git-commits`, `contract-git-enforcement`, `contract-git-finalization`, `contract-git-publication`, `contract-git-repositories` |
| rule | `language` | `contract-language` |
| rule | `orchestration` | `contract-orchestration`, `contract-orchestration-roles`, `contract-orchestration-state`, `protocol-orchestration-escalation` |
| rule | `phase-atomic-execution` | `bootstrap-atomic-execution`, `procedure-blocker-reconciliation`, `protocol-atomic-execution-conduct` |
| rule | `phase-atomic-validation` | `bootstrap-atomic-validation`, `protocol-atomic-validation-conduct` |
| rule | `phase-discovery` | `bootstrap-discovery`, `protocol-discovery-conduct` |
| rule | `phase-execution` | `bootstrap-execution` |
| rule | `phase-finalize` | `bootstrap-finalization`, `protocol-finalization-conduct` |
| rule | `phase-validation` | `bootstrap-validation` |
| rule | `quick-flow` | `contract-quick-flow`, `protocol-quick-flow-gate`, `contract-quick-execution`, `procedure-quick-flow` |
| rule | `run-log` | `contract-run-log`, `contract-hook-evidence`, `contract-hook-ownership`, `contract-run-log-intervals`, `contract-run-log-routing`, `contract-run-log-values`, `contract-run-log-writes`, `procedure-run-log`, `procedure-run-log-lint` |
| rule | `tdd` | `contract-tdd`, `contract-tdd-tests`, `contract-tdd-characterization`, `contract-tdd-green`, `contract-tdd-lifecycle` |
| rule | `workflow-globals` | `contract-phases`, `contract-phase-control`, `contract-execution-control`, `contract-workflow-context`, `contract-flow-tiers`, `contract-finalization-state`, `contract-state-layout`, `contract-state-receipts`, `contract-state-fixes` |
| rule | `workflow-reference` | `contract-state-files`, `protocol-autonomous-decision`, `protocol-subtask-classifier`, `contract-task-description`, `contract-model-selection`, `contract-model-guidance`, `contract-model-reasoning`, `contract-task-plan`, `contract-state-progress`, `contract-spec-phases`, `contract-project-state`, `contract-project-files`, `contract-subtask-decomposition`, `procedure-subtask-promotion` |
| workflow | `pae-finalize` | `atomic-execution-finalize` |
| workflow | `pae-implement` | `atomic-execution-implement` |
| workflow | `pae-tests` | `atomic-execution-tests` |
| workflow | `pav-check` | `atomic-validation-check` |
| workflow | `pav-close` | `atomic-validation-close` |
| workflow | `pav-propose` | `atomic-validation-propose` |
| workflow | `pd-analyze` | `discovery-analyze` |
| workflow | `pd-archive` | `discovery-archive` |
| workflow | `pd-decompose` | `discovery-decompose` |
| workflow | `pd-design` | `discovery-design` |
| workflow | `pd-finalize` | `discovery-finalize` |
| workflow | `pd-select-model` | `discovery-select-model` |
| workflow | `pe-execute` | `execution-execute` |
| workflow | `pe-finalize` | `execution-finalize` |
| workflow | `phase-atomic-execution` | `atomic-execution` |
| workflow | `phase-atomic-validation` | `atomic-validation` |
| workflow | `phase-composite-validation` | `composite-validation` |
| workflow | `phase-discovery` | `discovery` |
| workflow | `phase-execution` | `execution` |
| workflow | `phase-finalize` | `finalization` |
| workflow | `phase-validation` | `validation` |
| workflow | `pv-classify-fixes` | `validation-classify-fixes` |
| workflow | `pv-contract` | `validation-contract` |
| workflow | `pv-create-fixes` | `validation-create-fixes` |
| workflow | `pv-execute-fixes` | `validation-execute-fixes` |
| workflow | `pv-finalize` | `validation-finalize` |
| workflow | `pv-issues` | `validation-issues` |
| workflow | `pv-review` | `validation-review` |

## Deterministic checkpoints

Single-repository `/spec-run` can use the read-only `controller-step.py` helper to compose
worker reports into checkpoint messages, render proposed deltas and verify receipts. The
orchestrator remains the only writer of shared state and the checkpoint journal. Existing
test-first commits, review gates and stops still apply.

Set the environment before starting the harness:

```bash
export ORCHESTRAIL_HOME="$HOME/projects/orchestrail"
export ORCHESTRAIL_CONTROLLER_STEP=on
```

An unset or empty `ORCHESTRAIL_CONTROLLER_STEP` also enables the helper probe. It requires
Python 3.11+, Git and a successful `controller-step.py version` result. To use the manual
route, set `ORCHESTRAIL_CONTROLLER_STEP=off`. Other nonempty values also select the manual
route. Multi-repository runs use the manual route without probing. A later helper exit 3
switches the rest of the run to manual handling and preserves any existing journal.

To resume, run the original command with its original flags:

```text
/spec-run <spec-path>
```

The orchestrator runs `reconcile` before accepting further effects, inspects saved evidence
for receiptless events and follows the returned recovery action. It records an already
verified commit without making it again. When the helper is unavailable or disabled,
the manual route inspects existing attempts, reports and receipts and applies only effects
whose completion predicate is not already satisfied. Preserve the journal when switching
routes; never infer completion from a missing worker response. The canonical procedures
are `contract-checkpoints → ## Helper route`,
`contract-checkpoint-manual → ## Manual route` and
`contract-checkpoint-stops → ## Stop classes`.

A rejected worker report with a correctable form or an unwritten progress block returns to
the worker as a new attempt, at most twice per boundary, without asking the owner. Blockers,
failed tests, changed code or tests and all other stop codes still stop the run. See
`contract-checkpoint-stops → ### Worker correction`.

The private journal lives at `<task>/checkpoints/`, with `attempts/`, `reports/`, `messages/`,
`proposals/` and `receipts/`. Records are written once; do not edit, delete, commit or compress
them. `summary` reports journal counts, not model requests, tokens, cost or elapsed time.
No token, cost or time saving of the helper route has been measured; comparisons belong to
spec 012 and its [Golden Runs procedure](GOLDEN-RUNS.md).

Tracked project knowledge keeps its existing policy, while checkpoint evidence stays
private. Rerun `scripts/setup-new-project.sh` to install the narrow entries below for
tracked knowledge. The default `.ai/` entry already covers both paths in a new consumer project:

- `.ai/tasks/*/*/checkpoints/` covers the working and archived task journal.
- `.ai/context/finalization/*/snapshot/task/checkpoints/` covers its private recovery copy.

The source checkout uses the same patterns anchored with `/`. Finalization snapshots and
renames the entire task tree, including ignored checkpoint files and empty directories.
It preserves checkpoint report bytes and historical links exactly; ordinary task Markdown
links still undergo relocation and validation. The recovery snapshot and public
finalization journal retain their existing checks and tracking policy outside the private
checkpoint subtree.

Run the standalone acceptance suite from the source checkout with
`python3 -I scripts/check-controller-step.py`; run archive regression checks with
`python3 scripts/check-phase-finalize.py`.


## Scoped verification

`scripts/scoped-verification.py` supports independent leaf, task and composite reviews under
[`contract-verification`](../rules/contract-verification.md). It prepares coverage, runs
checks and publishes write-once records. Only the `standard` tier is implemented. A receipt
is evidence of a check's actual outcome; neither a receipt nor a review record turns a
failed check into a pass. The separate leaf GREEN audit and all existing review gates remain.

### Commands and project opt-in

Use Python 3.11+ with Git and Bash available. Set `ORCHESTRAIL_HOME` to the source checkout.
Use the helper only when `version` succeeds, every reviewed file belongs to the Git worktree
of `--work`, the resolved local runbook and command directory match the review, and wrapping
preserves the check's authorization and native controls. Otherwise use full review through
the permitted native route.

In the resolved `.ai/context/runbook.md` under `## Commands`, retain the project's real
`test:`, `lint:` and `typecheck:` commands and add, for example, `reusable: test, lint`.
This opts in those checks individually; omission opts in none. `build` is never eligible.
Missing commands and values beginning with `<` or `(` are undefined evidence gaps.
Declare a check reusable only if the recorded inputs cover everything material to it.
Checks depending on unaccounted tool binaries, ignored files, time, randomness or external
services must run fresh. The helper does not fingerprint every tool invoked by a command.

The public command forms are:

```text
python3 -I "$ORCHESTRAIL_HOME/scripts/scoped-verification.py" version
python3 -I "$ORCHESTRAIL_HOME/scripts/scoped-verification.py" run \
  --task <task-directory> --work <command-directory> --check test [--reuse] [--ai-dir <knowledge-root>]
python3 -I "$ORCHESTRAIL_HOME/scripts/scoped-verification.py" prepare \
  --task <task-directory> --work <review-directory> --level task --scope-key task \
  --step contract [--base <revision>] [--listed <path>] [--ai-dir <knowledge-root>]
python3 -I "$ORCHESTRAIL_HOME/scripts/scoped-verification.py" record \
  --task <task-directory> --work <review-directory> --level task --scope-key task \
  --step contract --draft <draft.json> [--base <revision>] [--listed <path>] [--ai-dir <knowledge-root>]
```

Run each defined check with `--check test`, `lint` or `typecheck`; `--reuse` requests reuse,
while omitting it executes fresh. Task reviews use `--step contract` or `review`. Leaf and
composite reviews instead use `--level leaf|composite`, their actual `--scope-key`, and
`--description <description-path>`, without `--step`. Repeat `--listed` for the complete
selected file set. Preparation and publication also accept `--task-contract-hash` and
`--packet-digest` with verified `sha256:` digests when available. Keep their review arguments
consistent; `record` recomputes preparation and validates the structured reviewer draft.

Run checks before `prepare`, then inspect the selected sources independently of the
Implementer's reasoning, report and self-assessment. Publish with `record` before writing a
verdict or task review section, and append the verification evidence entry last. Task records
carry no verdict. When the coordinator owns publication, the reviewer returns a draft and
state delta; the coordinator verifies the pinned review identity and workspace, publishes
the record, then applies the delta. The helper does not write shared task state.

### Exact inputs and evidence reuse

The input fingerprint binds the check name, exact `bash -c` command vector, resolved Bash
path and executable hash, command directory relative to the worktree, and these facts:

- The whole worktree input digest covers tracked paths, including tracked ignored files, and
  non-ignored untracked paths. The task directory is excluded from both sets when it belongs
  to the same repository. The digest accounts for path type, executable bit, content hash,
  deletions and safe symbolic-link targets.
- The resolved worktree root identity, so equal trees in different worktrees do not reuse.
- A digest of the process environment excluding only `PWD`, `OLDPWD`, `SHLVL` and `_`;
  individual environment values are not written to the receipt.
- Platform system, release and machine identifiers.

Unknown inputs, such as unresolved symlinks, submodules or unmerged paths, prevent reuse.
The input tree is sampled before and after execution; a changed tree prevents reuse of that
result. `--reuse` requires the project's declaration, identical current inputs, an intact
receipt and usable output, no conflicting receipt outcomes, and a valid published review
record in the same task referencing that receipt and its check outcome. An Implementer's
report or a loose receipt is insufficient. The review workflow supplies independence; the
helper checks record structure, digests and provenance rather than proving who read code.
A rejected reuse candidate causes fresh execution. A normal nonzero check outcome can be
reused as failure evidence and remains a finding of at least important severity.

### Scope, output and recovery

`prepare` chooses a minimum scope from current obligations, changes and prior review
evidence. For a finding-led recheck, inspect every fix-diff path in full, answer every open
finding, and re-review each required obligation. Carry only eligible unchanged inspection
evidence. Widen to full review for interface or shared-invariant changes, unknown impact,
or any expansion required by preparation. Missing or invalid prior evidence, changed
contracts and expanded review surfaces can force full review. A composite always reviews
the current combined tree in full; child verdicts do not replace it.

When permitted and available, `run` delegates to the bounded-output helper and verifies its
capture reference. Read and cite complete output using [Bounded Tool Output](#12-bounded-tool-output).
Without that helper, it retains direct stdout and stderr and returns their paths. Read those
streams, not just the JSON summary. A successful helper exit means it returned a result;
inspect `command_status`, `evidence`, and `action` (`executed` or `reused`) to judge the check.

A defined check with nonzero exit remains a finding. A start error, signal termination or
lost usable output blocks review with no verdict. When the helper is unavailable, disabled
or ineligible, execute through the existing permitted route, using capture when permitted.
After attempting the helper, fall back to that route only on a verified refusal before any
launch attempt. A known start error blocks even when `started` is false. Preserve the evidence
and avoid replaying a possibly started check whose outcome is unavailable. Retain current
check evidence during full-review fallback. If inputs change, refresh stale results
and repeat affected inspection; launch each check at most twice in one review. A second
input change or still-stale result blocks publication. Correct or widen a refused draft
once; on a second refusal finish in full scope through the fallback procedure. On a record
conflict, read the latest persisted publication and leave it intact.

### Storage, disabling and removal

Receipts live under `<git-common-dir>/orchestrail-verification/receipts/`, with direct
streams under `orchestrail-verification/outputs/`. Delegated captures remain in the separate
`orchestrail-output/` store. Receipts and direct streams are private files with mode 0600;
new store directories have mode 0700. Review records live under
`<task>/verification/reviews/<scope-key>/<sequence>.json`; drafts use
`<task>/verification/drafts/`. Published records are write-once. This source repository
ignores `/.ai/tasks/*/*/verification/`; consumer projects retain their own tracking policy.

Set `ORCHESTRAIL_SCOPED_VERIFICATION=off` to disable all operations except `version` and use
full review. Unset it or set it to `on` to enable the helper; any other nonempty value also
disables it. While no review is running, removing `orchestrail-verification/` or the task's
`verification/` directory removes reuse evidence and forces fresh checks/full scope as
needed. The helper never removes these stores itself. Keep any evidence still needed for
review or audit, and handle delegated capture cleanup separately.

Run the standalone acceptance suite with `python3 -I scripts/check-scoped-verification.py`.

## Plan coverage and observed overhead

For a new full plan, map each active specification criterion to the leaves that
verify it. Match the Coverage rows to the descriptions’ covers tags. Name an
integration owner for combined outcomes. Record shared interfaces, their producers,
consumers and invariants, explicit dependencies and exclusive resources. Explain
why you grouped or split the work. A cheaper model alone cannot justify a split.

Run these read-only commands from the Orchestrail checkout with Python 3.11 or
newer. Set `task` to the absolute task directory in the project.

```bash
python3 -I scripts/decomposition.py verify --task "$task"
python3 -I scripts/decomposition.py overhead --task "$task"
```

Before initial execution, resolve each violation reported by `verify` and rerun
the check. Exit 1 means the plan failed. Exit 2 indicates a command, input or
internal error. Exit 3 requires a newer Python. On exit 0, check the JSON status
to distinguish a pass from a check that did not apply. If the helper is unavailable,
perform the same checks manually.

Use `overhead` to inspect attempts, review scope, executed and reused checks,
packet use and repair reservations. A `null` observation is unknown. Look up its
subject and field in `unavailable` for the reason. Repair reservations include
cancellations. Either optional input can be omitted.

To include both inputs, set `work` to the project root and `packet` to a stored
role packet. Use a fresh directory for each report. Run the packet verification
line once per distinct digest recorded in leaf notes, updating `packet` each time.

```bash
evidence=$(mktemp -d)
python3 -I scripts/controller-step.py summary --work "$work" --task "$task" > "$evidence/summary.json"
bash scripts/context-pack.sh verify --packet "$packet" >> "$evidence/packets.jsonl"
python3 -I scripts/decomposition.py overhead --task "$task" \
  --controller-summary "$evidence/summary.json" --context-records "$evidence/packets.jsonl"
```

Use a controller summary for the same task. Packet records must contain one JSON
object per line. Only fresh, matching records supply byte counts. Check `sources`
for the digests of the input files.

The report cannot establish savings. To compare decomposition policies, follow
the [golden-run procedure](GOLDEN-RUNS.md). Hold the task, seed, roles, gates and
other policies fixed. Describe the single difference in `strategy_details` and
retain evidence of the policy actually used in each arm. The field does not
switch policies. An advisory `promote` verdict still requires a separate owner
decision and specification before changing production policy.

## Optional sequential repair

Add `--repair-policy bounded-local` to `/spec-run` to let a fresh Implementer run `/atomic-execution-repair` after a sequential leaf receives NEEDS WORK. Without the flag the run stops as usual. By default one local attempt is available. Only an explicit owner policy in `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/repair-policy.json` can authorize escalation. Independent validation must accept the change before dependent work can continue.

Use `ORCHESTRAIL_REPAIR_POLICY=off` to disable new attempts. Resume unfinished work with the original policy and preserve the ledger and private evidence. For tracked knowledge ignore `.ai/tasks/*/*/repairs/`. Use `--dry-run` to inspect the policy without opening an episode.

No quality, token, cost or time effect of the repair policy has been measured. Comparison belongs to spec 012.
