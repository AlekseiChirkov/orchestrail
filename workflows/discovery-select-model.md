---
description: Discovery Step 2.5 — Recommend models from an optional local catalog using current capabilities and independent quality evidence
phase: discovery
step: 2.5
reads:
  - "<spec>"
  - ".ai/memory/state.md"
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "git"
writes:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
called_by:
  - "discovery"
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-model-selection.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/contract-state-files.md
    - path: rules/bootstrap-discovery.md
    - path: rules/protocol-autonomous-decision.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/discovery-select-model <path-to-atomic-description | task-directory> [--refresh]`
Called by: `/discovery` after `/discovery-decompose`, or manually. `/spec-run` verifies the result. Never edit caller wiring during selection.

| Mode | Input | Output |
|---|---|---|
| Single | Existing leaf description | Chat recommendation; no plan writes |
| Bulk | Task directory containing `plan.md` | Chat recommendations and explicit optional model-column updates |

Resolve task paths first: a leaf description's grandparent is its task directory;
composite children are siblings there. Reject other input shapes. Only explicit `--refresh`
authorizes foreground research. Selection remains offline.

## Guard

1. Read task `state.md`: require Task Analysis, complete Decomposition and a nonempty
   `plan.md → ## Subtasks` table. Otherwise **stop**: run `/discovery-analyze` and
   `/discovery-decompose`. Quick flow has no leaves and does not use this command.
2. Single: require the leaf ID in the plan; reject composite containers and select
   their children instead. Bulk: require every non-composite description.
3. Before bulk replacement, inspect legacy and both optional model columns. Existing
   values with any affected Status beyond `not-started` → **stop**: obtain confirmation
   before overwriting. Preserve other columns, sections, row order and statuses.

## Instructions

### Step 0 — Inspect the cache or explicitly refresh

Resolve the configured or already-verified source root: prefer `ORCHESTRAIL_HOME`;
otherwise use an already-known verified absolute `SOURCE_ROOT`. Never infer it from CWD
or an installed skill location. Use the same source root for `scripts/model-catalog.py`
and its siblings `model_selection.py` and `model_plan.py`. Require Python 3.11+ and
readable helper files. Missing Python, source root or helper/siblings → report
"selection unavailable", preserve the current/session model and existing plan/catalog
bytes, and return to the caller. The rubric, policy and schemas below are self-contained;
`$SOURCE_ROOT/docs/MODEL-CATALOG.md` is an optional companion with executable examples,
not a prerequisite for selection. Do not infer missing scores or refresh candidates.
Never bypass explicit-request eligibility; follow `contract-model-selection → ### Model columns and resolution` before any requested model execution. No historical log/store reads are
permitted.

```bash
SOURCE_ROOT="${ORCHESTRAIL_HOME:-${SOURCE_ROOT:-}}"
case "$SOURCE_ROOT" in /*) ;; *) printf '%s\n' 'selection unavailable: configure an absolute source root' >&2; return 2 2>/dev/null || exit 2 ;; esac
python3 -c 'import sys; assert sys.version_info >= (3, 11)' || { printf '%s\n' 'selection unavailable: Python 3.11+ required' >&2; return 2 2>/dev/null || exit 2; }
for relative in scripts/model-catalog.py scripts/model_selection.py scripts/model_plan.py; do
  [ -r "$SOURCE_ROOT/$relative" ] && [ -f "$SOURCE_ROOT/$relative" ] || { printf '%s\n' "selection unavailable: missing $relative" >&2; return 2 2>/dev/null || exit 2; }
done
HELPER="$SOURCE_ROOT/scripts/model-catalog.py"
```

Catalog: `$XDG_CONFIG_HOME/orchestrail/model-catalog.md`, falling back to
`~/.config/orchestrail/model-catalog.md`. Run:

```text
python3 HELPER --catalog CATALOG --workflow-lookup
```

Run once per workflow at first use. Add `--allow-network` only with current
permission for registered public sources. Missing caches initialize offline
from the bundled seed. At 14 days or older the helper schedules a separate
refresh when permitted. Never wait for network completion. Show the notice,
dates, errors, background_refresh and previous_refresh_error when present.
Ages 14–30 show a dated notice and older snapshots a stale warning. Missing,
invalid or future data prevents verified selection only. Continue to automatic
fallback on initialization or scheduling failure. Retry on a later invocation.

With explicit workflow `--refresh`, a missing or invalid prior catalog remains eligible
for initialization or repair. Refresh research does not require selectable current support.
The workflow performs authorized research using provider documentation for exact
IDs/availability/prices and source-supported capability
evidence. Record source dates; unknown evidence stays null. Build a complete candidate
in a separate temporary file using the schema and rubric below.
Keep quality evidence independent from cost bands and price snapshots. Do not evaluate
models, invent defaults or fetch paid comparisons. The helper never browses; helper
`--refresh CANDIDATE` only validates and atomically installs that complete candidate:

```text
python3 HELPER --catalog CATALOG --today YYYY-MM-DD --refresh CANDIDATE
```

A refresh failure preserves the prior catalog. Report rejection even when the old
catalog remains usable; inspect its notice and continue from it if valid. If research
or installation cannot complete, never replace the prior bytes with a partial result.
Keep the last valid snapshot on failure. Never infer execution support.

### Optional fallback configuration

Read `$XDG_CONFIG_HOME/orchestrail/model-fallback.json` or
`~/.config/orchestrail/model-fallback.json` if XDG is unset. Never write it.
Optional `providers` maps `openai` and/or `anthropic` to a section containing
`default` and optional `profiles`. Each choice is
`{"model":{"provider":"openai","id":"OWNER_ID"},"reasoning_effort":"OWNER_LEVEL"}`
using actual same-provider values. Profiles map strings 1–5 to choices.
Prefer the active provider's complexity C profile then its default.
Only if its section is absent, use same-provider legacy top-level profiles
(by quality floor) then legacy default. Report malformed settings. Skip
ineligible choices and continue without prompting.

### Selection rules and input contract

Score each leaf using the following rubric. Columns are complexity C, ambiguity A,
context V, subtle-error risk R, verification Ver, criticality Crit and rework RW.
Choose integers, not interpolated or inferred model scores.

| Score | C complexity | A ambiguity | V context | R subtle errors | Ver verification | Crit blast radius | RW rework |
|---|---|---|---|---|---|---|---|
| 1 | Obvious operation | Fully specified | One file | Immediately obvious | Production needed | Cosmetic | Minutes |
| 2 | Familiar small logic | Inferable gap | A few files | First-run visible | Deep review/staging | Local tooling | Under an hour |
| 3 | Branching edge cases | Judgment needed | Module | Casual review misses | New tests/manual check | User-facing | Hours/dependent |
| 4 | Cross-module invariants | Conflicting requirements | System | Plausible wrong result | Existing tests detect | Auth/data adjacent | Day/dependents |
| 5 | System design | Undefined intent | External/system | Silent corruption | Compiler/linter detects | Finance/security/core | Redesign |

Compute `0.25*C + 0.20*A + 0.15*V + 0.20*R + 0.20*Crit`; round half up,
add one when RW=5, subtract one when Ver=5, and clamp to 1–5. Any of `security`,
`financial`, `architecture`, `core-invariant`, `high-blast-radius` forces floor 5.
Independent catalog quality must meet the floor; it is not a probability and cannot be
inferred from model name, price, cost tier or the task score.

Normalize legacy traits: `long-context`, `coding-heavy`, `web-knowledge` →
`heavy-reasoning`; `cost-efficient-bulk` → `mechanical`; `general` and
`general (default)` → empty; `creative` → `creative`. Creative and heavy-reasoning
may coexist; mechanical conflicts with either, and general conflicts with specializations.
Reject unknown or conflicting traits. Context and tools remain independent requirements.

A refresh candidate is Markdown with exactly one `json model-catalog` fenced payload and
a derived table headed `| tier | anthropic model id | openai model id | relative cost |`.
The version 2 payload has exactly `schema_version`, `refreshed`, `evidence_date`,
`models`; dates are YYYY-MM-DD and cannot be future. Each model has exactly `provider`,
`id`, `tier` (light, standard, frontier), `availability` (available, unavailable, unknown),
`context_window` (positive integer or null), `tools` (array or null), `traits`,
`capability_evidence` and `price_snapshot`, plus `provider_source` with registered provider
`url`, `source_date` through evidence_date and matching `model_id`.
Version 1 remains readable without provider_source. Represent all three tiers; derive table rows
from the payload. Evidence is null or `{reference,date,quality}` with quality integer 1–5;
price is null or `{reference,date,relative_cost}` with positive finite relative cost.
Evidence dates cannot exceed refresh; unknown evidence is null and cannot qualify a verified model.
Never convert prices, names, or tiers into quality. The helper validates the entire candidate.

The selection JSON contains `scores`, `hard_constraints`, `traits`, `task_class`,
`requirements`, `harness`, `owner`, `default_model`, `cost_comparisons`, plus optional
`reasoning_effort` for verified candidates. Scores contain
exactly C, A, V, R, Ver, Crit, RW. Requirements are `{context_tokens, tools}`; context is a
positive integer and tools a unique string array. Identities are `{provider, id}` with
provider `anthropic` or `openai` and an exact ID. `owner` contains `allowed_models`
(null or identity array) and `excluded_models` (identity array); default_model is an
identity or null. `harness` contains `reference`, today's `date`, and `models`: each
entry has provider, id, availability, context_window and tools. Unknown availability,
context or tools is not eligible. Current support must be directly observed, including
permissions and restrictions; a dated catalog or dispatch success is not observation.

Observe the active provider from this invocation. Preserve owner `allowed_models`
and exclusions exactly. Never invent permission or constrain unknown inherited
identities to catalog rows. Include `harness.provider`, each model's supported
`efforts` array and, when observed, `harness.session_default` with boolean
`supported`, `permitted`, nonempty `route_observation` reference and mandatory
`observed_default` identity or null. Both flags must be positively established
for inheritance. Require a known permitted identity under model-specific restrictions.

Filter by catalog and harness availability, context, tools, owner limits, independently
sourced `capability_evidence.quality` and required traits before considering cost. Keep a
suitable default, otherwise choose highest evidenced quality, breaking ties by provider/ID.
Use no cost comparisons unless the owner supplies qualified comparable-task evaluations.
Each comparison requires `reference`, `date`, `qualification`, `task_class`, `quality_floor`,
`traits`, `requirements`, `currency`, `estimates`; qualification must be
`comparable-task-evaluation`. Each estimate has provider, id, `total_cost_lower` and
`total_cost_upper` as nonnegative decimal strings. Require matching task class and traits,
covering requirements and quality, and a baseline estimate. Only an unambiguous cheaper
nonoverlapping interval across comparable candidates can displace the baseline; missing,
conflicting, overlapping or unqualified evidence retains it. Cost bands and token prices
alone never prove equivalent-task total cost. Report uncertainty; never relax eligibility.

For plan compatibility, a present empty active provider column overrides legacy `Model`
and means session default; absent active column falls back to legacy, and absent both means
default. Adding columns to populated legacy rows requires explicit decisions for every new
provider on every populated row. Empty cells are not evidence of a recommendation. Keep
unrelated data and composite rows unchanged; never transfer IDs between providers.

### Step 1 — Prepare evidence once, then score leaves

Read shared Task Analysis/design once, then each leaf's Goal, Context, Scope, Steps,
Acceptance Criteria and Test Plan. If design is absent, identify that limitation.
Score C, A, V, R, Ver, Crit and RW as integers 1–5 using the rubric above;
Ver=5 means cheap immediate verification. Resolve adjacent scores conservatively:
higher demand/risk or lower Ver. Missing product intent follows the caller's escalation
protocol. Normalize traits as above; context and tools remain separate requirements.

Create an explicit selection JSON input using the contract above; the runnable example is in
[MODEL-CATALOG.md](../docs/MODEL-CATALOG.md). Observe current invocation-specific model
support and permissions from the actual tool; provider labels, catalog TTL and logging
profiles do not establish support. Include requirements, owner constraints, exact
provider/ID default if known, scores, hard categories, traits and task class.
Use `cost_comparisons: []` unless an owner supplies qualified comparable total-cost
exports; never read historical stores directly. Uncalibrated quality is null and
cannot qualify a candidate. No price snapshot establishes capability or equivalent-task cost.

### Step 2 — Recommend through the offline helper

```text
python3 HELPER --catalog CATALOG --auto-select REQUEST.json --fallback-config FILE
```

Use this for every automatic leaf. Reserve `--select` for legacy advisory requests.
The helper tries verified candidates, currently supported configured choices,
then observed permitted same-provider inheritance. Missing catalog or configuration
alone never prompts. Require `status: selected`. Report all reasons and unknowns,
including preliminary cost and quality uncertainty. Unknown provider or no
permitted route leaves selection incomplete. Stop and report the missing evidence.
Never replace an explicit owner request via automatic fallback.

### Reasoning effort recommendation

For each leaf assess reasoning effort using actual current supported levels and
their observed meanings. Demand 1–2 favors low, 3 medium, 4 high and 5 the
highest justified level. Favor high for hard constraints. Explain adjustments.
Reasoning support unknown or unavailable prevents a named recommendation.
Configured choices require their own supported effort. For inheritance keep
model and effort null even when configurable. Report support and rationale.
Actual reasoning remains unknown without a separate observation.

### Selection checkpoint (bulk mode)

Use the live delivery-session lease from the canonical contract. Before rewriting,
recover a pending pair via `selection-recover` and verify with `selection-read`.
On resume reuse a valid checkpoint only after rechecking current decisions.
Treat any failed, partial or unsupported selection as `selection: incomplete`.
Report recovery instructions and keep discovery in progress without reverting
a previously completed phase. Never hand-edit the pair or its digests.

Send `selection-write` with task, provider and `decisions` keyed by every leaf
ID. Use the selected CLI result minus `catalog_status`, `errors` and `notice`.
Record these diagnostics separately in the report. The helper binds description
bytes and plan scope to each decision in `## Model Selection`. Require
`selection: complete` from `selection-read` after writing and before finalization.
Preliminary decisions count with disclosed unknowns. Only `@session-default`
plus complete inherited evidence counts as a default. Empty cells never suffice.

### Step 3 — Report and optionally persist

Show each leaf's scores, hard floor, normalized traits, catalog notice, eligible or
excluded identities/reasons, recommendation and uncertainty. Recommendation is advisory;
show requested/resolved/actual separately when resolving a plan, with actual unknown
until separately observed execution evidence. This workflow never spawns or switches models.

Single mode stays chat-only for recommendations. Bulk mode writes only explicit
decisions for the active provider through the paired writer `selection-write`.
`anthropic` maps to `Model (Claude)` and `openai` maps to `Model (Codex)`.
Preserve legacy IDs, unrelated provider columns, statuses and blank composite
cells. Reserve `--update-plan PLAN --updates UPDATES.json` for
separate manual migrations with explicit decisions.

Changed scope invalidates populated recommendations. Rerun bulk selection to persist
replacement; a single recommendation cannot refresh a stale plan cell. Return visible
results to the caller; `/spec-run`, `/execution-execute` and `/atomic-execution` perform
capability-aware resolution before requesting execution. Missing optional columns retain
visible session-default behavior.
