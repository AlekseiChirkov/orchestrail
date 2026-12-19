## Goal
Apply the provider decision contract consistently from installation through full Discovery and worker dispatch.

## Context
- Dependencies: T-04, T-07. Use the preceding public contracts in dependency order.
- Constraints: Preserve legacy inputs, provider isolation and independent execution evidence. Use offline test fixtures and Python standard library helpers.
- Reason: Workflow integration has a separately observable result.
- Coverage: AC-01, AC-03, AC-04, AC-07, AC-13, AC-14, AC-16, AC-20, AC-23, AC-25.

Off-limits: No live credential access, paid evaluation, new execution authority, owner configuration rewrites or weaker existing assertions.

## Scope
- **In scope:** Apply the provider decision contract consistently from installation through full Discovery and worker dispatch.
- **Out of scope:** Changes to other providers' stored selections, unrelated workflow behavior and automatic migration of owner files.
- **Target files:** rules/contract-model-selection.md, rules/contract-model-reasoning.md, workflows/discovery-select-model.md, workflows/discovery-finalize.md, workflows/spec-run.md, workflows/execution-execute.md, workflows/atomic-execution.md, docs/MODEL-CATALOG.md, tests/model-workflow.py, scripts/validate-contracts.sh

## Steps
1. Add failing offline workflow checks for both provider paths.
2. Define the canonical completion and execution rules and align each reader.
3. Exercise installation, scheduling, selection, restart and dispatch through the shipped interfaces.
4. Document configuration, migration, offline operation and failure recovery.

## Acceptance Criteria
- Both harnesses accept a complete provider-bound default with inherited effort and reject a blank recommendation or stale checkpoint.
- An offline full-flow fixture preserves owner files, applies the live provider and continues through a permitted route without prompts.
- The full validator passes with existing explicit request and independent review guarantees intact.

## Test Plan
- **Level:** smoke, contract
- **Scenarios:**
  - AC-01 (REQ-01, REQ-02) → Given both provider configurations, when each harness selects the same complexity in separate runs, then it chooses only its own profile or provider default.
  - AC-03 (REQ-04, REQ-08) → Given an initially missing catalog, after a valid seed with no eligible candidate is installed, and a permitted active-provider fallback, when bulk selection runs, then every leaf records a preliminary fallback and its missing evidence without asking the owner.
  - AC-04 (REQ-05, REQ-06, REQ-07, REQ-08) → Given no usable catalog or active-provider fallback and an observed permitted session-default route, when bulk selection and execution run, then all leaves persist explicit preliminary session-default decisions, execution uses that provider's default without a model override, and actual model remains unknown until observed.
  - AC-07 (REQ-11, REQ-12) → Given a crash before or after selection persistence, when the workflow resumes, then it preserves unrelated plan fields, produces one valid decision per leaf and does not duplicate execution.
  - AC-13 (REQ-13, REQ-17) → Given no catalog and a writable configuration directory, when the first workflow starts offline, then a validated bundled seed containing both providers is installed and no catalog entry alone authorizes execution.
  - AC-14 (REQ-14, REQ-15) → Given a valid catalog at least 14 days old, when a workflow starts and refresh produces a fully valid candidate with dated sources, then selection continues without waiting and the candidate atomically replaces the cache after validation.
  - AC-16 (REQ-13, REQ-16) → Given a missing catalog and an unwritable directory or unavailable seed, when selection runs, then initialization reports its failure, creates no partial catalog and uses an otherwise permitted fallback or session default.
  - AC-20 (REQ-15, REQ-17) → Given registered provider sources and no independent quality source, when refresh constructs a schema-valid candidate with both providers and null quality, then installation succeeds but those entries cannot qualify as verified recommendations without independent quality and current runtime evidence.
  - AC-23 (REQ-07, REQ-09, REQ-12) → Given provider drift, revoked permission or a restart between selection and execution with two different individually permitted observed defaults or a missing observed_default field, execution stops for reselection without dispatching a worker.
  - AC-25 (REQ-06, REQ-07) → Given configurable effort and a complete permitted session-default checkpoint, full Discovery accepts null effort and dispatch omits both model and effort overrides.
- **Edge cases:** Exercise absent, malformed and conflicting evidence as applicable. Check preserved bytes and observable reasons on failure.
