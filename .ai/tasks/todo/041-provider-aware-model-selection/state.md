spec_path: .ai/specs/041-provider-aware-model-selection.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: not-started
- validation: not-started
- finalization: not-started

## Task Analysis

→ archived to state-archive.md

### Assumptions
- flow: full — gate: 1fail 2fail 3fail 4pass. More than three files, new provider and recovery invariants and changed shipped selection behavior. No required database migration. The verified delivery child requires full Discovery.
- Integrate into main because origin advertises main as its default and no dev branch exists (source: GitHub repository and Git remote preflight).
- A temporary OpenAI fallback of gpt-6.3-astra with medium effort applies to this delivery only (source: user). Preserve permanent provider settings.
- Preserve legacy catalogs on read and bind provenance in version 2 per the reviewed Data Model. Unknown quality never becomes verified evidence (source: ADR-0015 and AC-20).
- Use offline fixture inputs for network cases and keep independent execution checks (source: Non-Functional Requirements and P7).

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08

## Subtask Progress

T-01 | Catalog provenance | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: scripts/model-catalog.py, tests/model-catalog.py
  blocker: none
  notes: Execution pending current model eligibility. Temporary fallback recommendation is not execution authorization.
  branch: feat/catalog-provenance
  base_branch: main
  base_commit: 702c3eeabac0a6b35fe5230527b7055d3ed0be8e
  commits:
  pr: none
T-02 | Offline catalog initialization | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: scripts/model-catalog.py, scripts/sync.sh, docs/model-catalog-seed.md, tests/model-catalog.py
  blocker: none
  notes:
T-03 | Refresh candidate construction | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: scripts/catalog_sources.py, scripts/catalog_sources.json, tests/model-catalog.py
  blocker: none
  notes:
T-04 | Background refresh | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: scripts/model-catalog.py, scripts/catalog_refresh.py, tests/model-catalog.py
  blocker: none
  notes:
T-05 | Provider fallback policy | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: scripts/model_selection.py, scripts/model-catalog.py, tests/model-selection.py
  blocker: none
  notes:
T-06 | Selection persistence | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: scripts/model_plan.py, scripts/model-catalog.py, scripts/selection_checkpoint.py, tests/model-plan.py
  blocker: none
  notes:
T-07 | Dispatch eligibility | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: scripts/model_plan.py, scripts/model-catalog.py, tests/model-plan.py
  blocker: none
  notes:
T-08 | Workflow integration | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Scope and acceptance scenarios prepared.
  target_files: rules/contract-model-selection.md, rules/contract-model-reasoning.md, workflows/discovery-select-model.md, workflows/discovery-finalize.md, workflows/spec-run.md, workflows/execution-execute.md, workflows/atomic-execution.md, docs/MODEL-CATALOG.md, tests/model-workflow.py, scripts/validate-contracts.sh
  blocker: none
  notes:

## Model Selection
selection: complete
provider: openai
catalog: isolated XDG_CONFIG_HOME/orchestrail/model-catalog.md (absent, refresh date unknown)
support: list_agent_models on 2026-12-19 exposed gpt-6.3-astra and medium effort. Context and tool availability for the model remain unknown. Owner authorized this temporary recommendation only. No independent quality, trait, cost or optimality evidence. No verified eligible candidates. Recommendation precedes design. All rows require fresh execution resolution. Requested, resolved and actual execution identities and actual effort remain unknown.
scores: C,A,V,R,Ver,Crit,RW in order. All rows use core-invariant floor 5 and heavy-reasoning. Medium is the supported owner preference for this fallback, independent of the quality score.
- T-01 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,2,3,4,3,4,3 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: b7713518b649e0793d90a485ea56fccaaa2eb52e1d61efb25a000988680889a3 | row_sha256: 2bcfbeccb73440e3bfd92dc9a967bde9f631b0dcfe17347639aa29ac7c22b8b8
- T-02 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,2,3,5,3,4,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: aed6f36b64e1696d9dbcf9a7586073fd96a853fca812f13b6b1af4d0d7910d2b | row_sha256: dc9b0663c8d29bd924e0c0124920a9439d4024c830b6a4b0b2dd0f01f68bc7f7
- T-03 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,5,5,3,5,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: b43e16070f376ddf524242a18e66978095679a44b9fb5bfb783ee3967f237aa1 | row_sha256: a6375cd1e34d14429948f40aaf7b7d43e44077ea27997605264c512a50b7a7e6
- T-04 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,5,3,5,5 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: 879a5c3d45bbc9a86666bbc0030ef886989c79337ed1e323e6bc320cf5a600c4 | row_sha256: f800adf2d86969940b5cc8754cf3eed77a034495c8ec187891c642750fbc99f9
- T-05 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,2,3,4,3,5,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: 92bd32b055512904267c503a63fb4a6c4a01b62eb6ff4eb4169cf5ad253cc20c | row_sha256: 1bb6ec37aec78e16c8d28cc2b2f5a3ea19997c5ea9b300eba1c02bc2bb974cb9
- T-06 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,5,3,5,5 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: e981544a830f4686ddec8b54d4db59351986da494324a7380cea94cdbedd6d6e | row_sha256: ce20bf3bbd03ec453a6e639edb80f990f151b1a2f0173212d6f4a3da7afbdba4
- T-07 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,5,3,5,5 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: 303b25476694a557a4d5950d26a3b1a126f5d37951706653b7c2a9f085282188 | row_sha256: 1eb2f38057ccd073b92675f339ba7e22e29abc0ee4b8e993cd354076ded1e177
- T-08 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,4,3,5,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: af3fc900366a17a8564842ba7afae8006853d873a76bd1d3ecb49c2cbac2144a | row_sha256: 1307f9f0bc85f2581a9bc335cd5b64e807fd9ebdf1a39b75787bdb3a9da846c1

## Solution Design

### Variants

→ archived to state-archive.md

### Decision
Keep the CLI and its sibling modules as the single decision boundary. Validate legacy reads separately from version 2 publication. Use a shared catalog lock for offline no-replace initialization and a detached, permission-aware refresh worker for due lookups. Validate registered HTTPS sources and atomically replace the complete catalog with its timestamp. Keep the last usable snapshot on failure. Resolve named and inherited routes with the same provider evidence. Use an explicit reserved marker and recover both files by exact hashes under the existing Git lease. Recheck authorization and the previous dispatch result before execution.
adr: ADR-0051 (Provisional) — .ai/adr/0051-task-041-provider-aware-selection.md

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Offline helpers and detached refresh | 4 | 5 | 5 | 5 | 4 | 23 |
| Persistent routing service | 1 | 2 | 1 | 3 | 1 | 8 |

**Winner:** Offline helpers and detached refresh preserve offline operation and isolate network failures.
**Anti-overengineering check:** passed. Background execution and recoverable publication solve explicit requirements.
**Evidence:** P2, P3, P4, P6, ADR-0015 and the reviewed catalog and checkpoint contracts.

### Scope
#### In
Seed installation, verified source registry, nonblocking refresh, provider-specific fallback and eligibility, plan readers, recoverable checkpoints, tests and operating guidance.
#### Out
Paid comparisons, provisioning, live credential collection and relaxing owner or provider constraints.

### Rejected

→ archived to state-archive.md

### Off-limits
- Do not overwrite owner configuration or a corrupt catalog during initialization.
- Do not bypass explicit request eligibility or use paid comparisons.
- Do not weaken existing acceptance assertions or rewrite historical decisions.

### Invariants
- Every selected route belongs to the observed live provider and respects owner restrictions.
- Unverified catalog data cannot authorize execution.
- A partial update or unknown dispatch outcome prevents a new dispatch.
- Unrelated provider fields and legacy named IDs remain intact.

### Acceptance Criteria
- AC-01 (REQ-01, REQ-02): Given both provider configurations, when each harness selects the same complexity in separate runs, then it chooses only its own profile or provider default.
- AC-02 (REQ-03, REQ-11): Given legacy fallback and a mixed-provider plan, when the other provider selects, then legacy settings and unrelated provider values remain unchanged.
- AC-03 (REQ-04, REQ-08): Given an initially missing catalog, after a valid seed with no eligible candidate is installed, and a permitted active-provider fallback, when bulk selection runs, then every leaf records a preliminary fallback and its missing evidence without asking the owner.
- AC-04 (REQ-05, REQ-06, REQ-07, REQ-08): Given no usable catalog or active-provider fallback and an observed permitted session-default route, when bulk selection and execution run, then all leaves persist explicit preliminary session-default decisions, execution uses that provider's default without a model override, and actual model remains unknown until observed.
- AC-05 (REQ-09, REQ-10): Given an unknown or prohibited session-default route and no eligible named model, when selection runs, then it blocks with the specific missing or contradictory fact and never chooses another provider's model.
- AC-06 (REQ-10): Given a known-incompatible configured model and a permitted session default, when selection runs, then it skips the incompatible model and chooses the default without prompting.
- AC-07 (REQ-11, REQ-12): Given a crash before or after selection persistence, when the workflow resumes, then it preserves unrelated plan fields, produces one valid decision per leaf and does not duplicate execution.
- AC-09 (REQ-05, REQ-09): Given a model-specific allowlist or exclusion and an unobserved default identity, when selection is attempted, then it blocks; with an observed permitted identity and route, it selects the default.
- AC-10 (REQ-03, REQ-05, REQ-11, REQ-12): Given a legacy profile for another provider and a same-provider legacy default, when selection runs, then it chooses that default; given a crash between plan and checkpoint writes or an active concurrent writer, then no partial state is dispatched and recovery reconciles both artifacts; an unknown prior dispatch outcome blocks a second dispatch.
- AC-11 (REQ-06, REQ-11): Given an existing plan cell containing the valid explicit model ID `session-default`, when the updated reader resolves it, then it retains that explicit ID; `@session-default` alone denotes the new route.
- AC-12 (REQ-04, REQ-09): Given an eligible configured named fallback and unknown session-default support, when selection runs, then it selects the named fallback without requiring session-default evidence.
- AC-13 (REQ-13, REQ-17): Given no catalog and a writable configuration directory, when the first workflow starts offline, then a validated bundled seed containing both providers is installed and no catalog entry alone authorizes execution.
- AC-14 (REQ-14, REQ-15): Given a valid catalog at least 14 days old, when a workflow starts and refresh produces a fully valid candidate with dated sources, then selection continues without waiting and the candidate atomically replaces the cache after validation.
- AC-15 (REQ-15, REQ-16): Given an existing valid catalog, when refresh encounters an outage, malformed or future-dated evidence, concurrent lock, process interruption or failed replacement, then the original bytes remain usable, selection continues and the failure is reported or recorded for the next invocation.
- AC-16 (REQ-13, REQ-16): Given a missing catalog and an unwritable directory or unavailable seed, when selection runs, then initialization reports its failure, creates no partial catalog and uses an otherwise permitted fallback or session default.
- AC-17 (REQ-13, REQ-15, REQ-16): Given an existing valid owner catalog, when Orchestrail is installed or starts offline, then the seed does not overwrite it; a corrupt existing catalog is preserved and reported.
- AC-18 (REQ-13, REQ-15): Given simultaneous initialization, refresh or owner creation, when competing operations run, then the shared lock and no-replace initialization expose only a complete validated catalog, and initialization never overwrites an owner-created catalog; a later valid refresh may replace it.
- AC-19 (REQ-14, REQ-15, REQ-16): Given a seed whose catalog refresh date is 14 or more days old, when a workflow starts, then refresh is scheduled; when replacement is interrupted, the catalog and its embedded refresh timestamp remain a matching old or new version. Invalid or future dates cause fallback with preserved bytes.
- AC-20 (REQ-15, REQ-17): Given registered provider sources and no independent quality source, when refresh constructs a schema-valid candidate with both providers and null quality, then installation succeeds but those entries cannot qualify as verified recommendations without independent quality and current runtime evidence.
- AC-21 (REQ-15, REQ-16): Given a candidate dated today with no future source evidence and an installed catalog no newer than today, when refresh validates it, then the temporal check passes; a candidate dated before today or with future source evidence is rejected without replacing the installed bytes.
- AC-08 (REQ-02, REQ-03): Given both legacy and provider-specific settings, when the same provider has both, then its provider-specific profile or default is selected and legacy settings remain usable by their own provider.
- AC-22 (REQ-02, REQ-04, REQ-05, REQ-10): Given a profile with unknown required tool support and an eligible provider default, select the provider default. With missing required execution evidence for both and null seed quality, select a permitted session default. An explicit owner request never silently changes to that route.
- AC-23 (REQ-07, REQ-09, REQ-12): Given provider drift, revoked permission or a restart between selection and execution with two different individually permitted observed defaults or a missing observed_default field, execution stops for reselection without dispatching a worker.
- AC-24 (REQ-02, REQ-03, REQ-11): Given provider-only settings and an invalid inactive section, retain the valid active default and report the error. Reject an active ID of `@session-default` or an unknown provider key without modifying the file.
- AC-25 (REQ-06, REQ-07): Given configurable effort and a complete permitted session-default checkpoint, full Discovery accepts null effort and dispatch omits both model and effort overrides.
- AC-26 (REQ-13, REQ-15, REQ-16): With null price and quality, the installed seed and refresh retain validated per-model source URLs, dates and IDs. A mismatched ID or failure of a configured independent source leaves existing bytes unchanged.
