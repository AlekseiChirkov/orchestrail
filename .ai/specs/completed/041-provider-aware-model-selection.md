---
status: done
completed_task: 041-provider-aware-model-selection
completed_at: 2026-12-20
---

# Provider-aware model catalog and selection

## Source

Owner request, translated from Russian, 2026-12-17: Make model selection adapt automatically to the active provider so Codex uses Codex models and Claude uses Claude models, without stopping or asking the owner when a missing shared catalog or another provider's fallback would otherwise block delivery.

Additional owner request, translated from Russian, 2026-12-17: Adapt the specification so Orchestrail initializes a local catalog for both providers, refreshes it automatically in the background from verified sources, preserves the last valid version on failure, and uses the permitted active-session default when no eligible catalog model is available.

## Context & Problem

The selection workflow requires a local catalog or a configured recommendation fallback; its fallback configuration uses one default and optional complexity profiles shared across providers (workflows/discovery-select-model.md:96-98, workflows/discovery-select-model.md:102-113). Bulk selection constrains recommendations to the active provider and treats a missing or incompatible fallback as incomplete (workflows/discovery-select-model.md:166, workflows/discovery-select-model.md:256-258). A fallback configured for only one provider can therefore block the other provider even when its active session can continue with its own default model. Recommendation and execution eligibility are distinct (workflows/discovery-select-model.md:279-280, rules/contract-model-selection.md:67).

## Goal

Keep a usable local model catalog available through initialization and automatic refresh, and allow delivery to continue with the active provider's available models when catalog or fallback evidence is insufficient, while preserving provider boundaries and reporting uncertainty.

## Scope

Bundled initial catalog, local initialization, background refresh and failure recovery; active-provider detection, provider-specific fallback configuration and legacy compatibility, selection without a catalog, session-default routing, plan and checkpoint behavior, execution resolution, tests and operational documentation.

## Out of Scope

Bypassing a provider's restrictions, provisioning paid accounts, inventing model capabilities or quality evidence, silently changing owner exclusions, treating catalog membership as proof of execution permission, and guaranteeing execution when the active runtime cannot run a suitable model.

## Actors & Roles

The owner starts a workflow and may configure preferences or restrictions. The active harness exposes its provider and available routing capabilities. The selector produces recommendations; execution independently verifies its routing and reports actual outcomes.

## Terminology

Active provider is the provider of the current worker runtime, identified from the live invocation. A configured fallback is an owner-chosen model and effort. Session default is the current runtime's own default routing without a named model override. A verified recommendation has independent catalog and current support evidence; a preliminary recommendation or session default does not.

## Requirements

- REQ-01: WHEN model selection begins, THE SYSTEM SHALL determine the active provider from the live invocation rather than a catalog or fallback entry.
- REQ-02: WHEN selecting a fallback and provider-specific configuration exists, THE SYSTEM SHALL choose the active provider's matching complexity profile or that provider's default.
- REQ-03: WHEN reading legacy configuration, THE SYSTEM SHALL preserve the meaning of its default and complexity profiles for their configured provider.
- REQ-04: IF the catalog is unavailable or no verified candidate qualifies, THEN THE SYSTEM SHALL use an eligible configured fallback for the active provider without requesting owner input.
- REQ-05: IF no eligible configured fallback exists, THEN THE SYSTEM SHALL use the active runtime's session-default route without prompting when that route is observed available and positively established as permitted under owner constraints.
- REQ-06: WHEN selecting a session-default route, THE SYSTEM SHALL persist an explicit provider-bound session-default decision for every affected leaf rather than interpreting an empty cell as a completed selection.
- REQ-07: WHEN execution resolves a session-default decision, THE SYSTEM SHALL invoke the same provider's default route without an explicit model override and record the actual model only when observed.
- REQ-08: WHEN a catalog, fallback, model ID, effort support or capability evidence is missing, THE SYSTEM SHALL report the unknown information and classify any fallback or session-default decision as preliminary.
- REQ-09: IF the active provider is unknown, or no eligible named model exists and session-default support or permission is unknown or contradicted, THEN THE SYSTEM SHALL retain the blocker and report the missing fact without inventing a model or bypassing a known prohibition.
- REQ-10: WHEN current support or constraints contradict a named recommendation, THE SYSTEM SHALL exclude that recommendation and evaluate the next permitted route without crossing providers.
- REQ-11: WHEN an existing plan or checkpoint is read, THE SYSTEM SHALL retain unrelated provider values, task state and valid legacy recommendations.
- REQ-12: WHEN the process is interrupted or repeated, THE SYSTEM SHALL resume or recompute selection idempotently from current invocation evidence without duplicating execution.
- REQ-13: WHEN Orchestrail is installed or a workflow first needs a catalog and none exists, THE SYSTEM SHALL initialize a local catalog from a bundled validated seed covering both providers without network access.
- REQ-14: WHEN a workflow needs the catalog, THE SYSTEM SHALL schedule an automatic background refresh when the last successful refresh is at least 14 days old, without delaying that workflow for network research.
- REQ-15: WHEN refreshing, THE SYSTEM SHALL build a complete candidate from dated provider documentation and available independently sourced capability evidence, validate it and atomically replace the local catalog only after validation succeeds.
- REQ-16: IF refresh, source access, validation, locking or persistence fails, THEN THE SYSTEM SHALL retain the last valid local catalog, report the refresh failure and retry on a later invocation without blocking selection.
- REQ-17: WHEN evaluating a catalog model, THE SYSTEM SHALL require current runtime support and owner permission independently of the catalog's model list and evidence.

## Data Model

Read legacy version 1 catalogs as described in workflows/discovery-select-model.md:142. For bundled and refreshed catalogs use schema version 2, adding a required provider_source object per model with exact registered url, source_date (YYYY-MM-DD) and model_id matching that row. Validate the provider, date and ID against the parsed document when building, then verify registry membership and internal consistency on reads. Embed provenance even when price and quality are null. Bundle a schema-valid seed with entries for both `anthropic` and `openai`, source references and dates; mark unknown evidence null rather than inventing quality, current availability or prices. A seed is valid catalog data, not proof of runtime support. Retain the last successfully validated catalog across restarts. The catalog JSON `refreshed` field is the sole successful-refresh timestamp; its atomic replacement also commits that timestamp. The bundled seed retains its build date in that field, never the install date, so an old seed can trigger refresh immediately. Missing, invalid or future timestamps invalidate the cache and invoke the preserved-corrupt-cache fallback path. Initialize using the shared refresh lock and atomic no-replace creation after rechecking absence under the lock; if another writer creates the catalog first, use that catalog. Initialize only when the catalog is absent; never overwrite an existing valid owner catalog with the seed. A corrupt or unreadable existing catalog is preserved for recovery; select with the permitted fallback or session default and report the problem.

Provider-only files are valid. Validate the top-level shape and provider keys first. Unknown keys invalidate the document. Validate each known provider independently, ignoring a malformed inactive section with a diagnostic. An invalid active section disables named fallback for that provider without reviving its legacy settings. Require all configured IDs to match the exact grammar in scripts/model_plan.py:70, excluding the reserved marker. The fallback document gains an optional `providers` object keyed by `anthropic` and `openai`, each with required `default: {model: {provider: string, id: nonempty string}, reasoning_effort: nonempty string}` and optional `profiles`, an object keyed only by complexity strings `1`–`5` with values of that same shape. Reject malformed entries and unknown provider keys. The model provider must match its enclosing key. Existing top-level `default` and `profiles` remain valid for their own provider; for a provider with an entry, its matching profile takes precedence over its default and all legacy entries. Otherwise consider the legacy matching profile only if its model belongs to the active provider, then the legacy default only if it belongs to the active provider. A legacy profile of another provider never masks a matching legacy default. Evaluate the matching profile first and then that provider default if the profile is ineligible; if both fail, evaluate the session default. A provider-bound session-default decision uses the literal plan cell `@session-default` in the active provider column. Its checkpoint entry has `provider` (`anthropic` or `openai`), `kind` (`session-default`), `confidence` (`preliminary`), `model` (null), `effort` (null), `route_observation` (nonempty reference string), `observed_default` (nullable provider/ID object for the observed same-provider default at selection, separate from requested, resolved and actual), `observation_date` (YYYY-MM-DD), `unknowns` (array of strings), `description_sha256` and `row_sha256` (64-hex strings). It is outside the existing model-ID grammar, so the previously valid explicit model ID `session-default` retains its original meaning; it is not an empty cell or invented model ID. Existing named plan cells and their parsing are defined by scripts/model_plan.py:5 and scripts/model_plan.py:70. Preserve old records and migrate only when needed; do not rewrite user configuration automatically.

## Contracts & Interfaces

Bulk selection records, per leaf, the active provider, decision kind (`verified-model`, `configured-fallback`, or `session-default`), confidence, evidence and unknowns. An explicit session-default decision must be distinguishable from an unselected empty cell in readers and checkpoint validation. It carries no invented model ID or effort. Execution resolves it against the same live provider and route, honors owner exclusions, and records requested, resolved and observed actual model separately. The execution resolver accepts `kind`, `provider` and nullable `model` for the decision and returns `requested`, `resolved` and `actual` identities as nullable provider/ID objects plus status `session-default` on a permitted default route or `stopped` with nonempty reasons when it cannot be authorized; session-default has null requested and resolved identities, and actual remains null until independently observed. Accept actual only from a dated receipt bound to the current execution and provider that explicitly identifies the running model; verify that observed identity against applicable restrictions, and report unknown when no such receipt exists. Existing explicit model routes and supported legacy plan columns retain their semantics. Treat a default route as observed only when the current execution tool explicitly supports invoking that provider without an explicit model. When a model-specific allowlist or exclusion list applies, require an observed exact default identity to establish that it satisfies those restrictions; otherwise stop. Never infer it from a provider name. A fallback for a different provider is ignored rather than treated as a contradiction to the active provider's session-default route. A missing catalog triggers offline initialization; age of at least 14 days triggers one nonblocking background refresh attempt per invocation when the refresh lock is available. A bundled unattended refresh executor uses a version-controlled source registry with exact HTTPS provider-documentation URLs, documented source-specific parsers, provenance and verification rules; source registry changes ship with tests. A source is accepted only when it matches its registered provider, URL and parser, passes HTTPS verification and supplies a verifiable source date. It obtains independent quality evidence only from registered independent sources; when none is available, quality remains null and cannot qualify a verified recommendation. Failure of any configured source or incomplete required provider coverage rejects the candidate. The executor never evaluates or infers quality. Refresh uses a temporary candidate in the same filesystem, validates the existing schema and source dates, and atomically replaces the cache under a refresh lock. A candidate is temporally valid when its `refreshed` date equals the current UTC date, no source evidence date is in the future and its `refreshed` date is not earlier than the installed catalog date; otherwise reject it. Failed, interrupted, temporally invalid, malformed or partially sourced candidates never replace valid bytes; preserve prior bytes and report the reason. A concurrent refresh is skipped and retried on a later invocation. With no independent source configured, quality remains null. Failure of a configured independent source preserves the entire prior catalog. provider claims, prices and model names do not establish independent quality. The refresh must respect offline mode and network permissions and never prompt for credentials. Selection proceeds immediately using the last valid catalog or the permitted fallback/default and never waits for refresh. Existing explicit `--refresh` behavior may wait and report its result. Invalid relevant configuration reports a diagnostic and leaves it unchanged; the permitted session default remains available. Selection updates must hold the Git-common-directory writer lease (scripts/delivery_state.py:633-652) and stage the full plan/checkpoint update with a durable recovery intent containing the target paths, complete before and intended after bytes, their SHA-256 hashes and selected provider. Durably record this intent before either replacement, then atomically replace each artifact: after interruption, roll forward each artifact that exactly matches its recorded before bytes to its recorded after bytes; leave an exact after match unchanged; any other bytes block without overwriting. Mark selection complete only when both after hashes match, and never dispatch from partial state. Concurrent writers cannot update. On restart after dispatch, reconcile the existing execution checkpoint before attempting any further execution; if dispatch outcome cannot be established, stop without launching another worker.

For automatic decisions, require current positive support for the named model, required context and tools, selected effort and owner permission. Missing independent quality alone permits a preliminary configured recommendation unless a hard quality floor requires proof. Unknown required evidence excludes that route. Do not weaken execution checks for a named request. If an automatic candidate cannot pass independent execution checks, select the next eligible configured route or permitted session default before dispatch. An explicit owner request retains the separate restrictions in rules/contract-model-selection.md:68-73. Recheck the provider, permissions, applicable restrictions and observed route identity immediately before dispatch. Compare the persisted observed_default with fresh evidence even after restart. A missing field, an identity change or a transition between known and unknown invalidates the decision. Two explicit nulls match only if identity is unnecessary for permission. Any change invalidates the decision and stops for reselection with zero dispatches. Discovery and downstream readers accept a complete session-default checkpoint with null effort even when effort is configurable. It means inherit the runtime setting and omit both overrides.

## Non-Functional Requirements

Verify provider isolation, legacy compatibility, serialization and complete checkpoint persistence with automated offline tests covering both harnesses, interruption between plan and checkpoint writes, and interrupted dispatch. Do not read credentials into records. Preserve existing catalog evidence and owner restrictions. No new numeric latency target is specified.

## Edge Cases & Failure Modes

- Missing catalog and unavailable seed, unreadable config directory or read-only filesystem: report initialization failure, then use a permitted fallback or session default without writing an incomplete catalog (REQ-13, REQ-16).
- Offline, timed out, malformed or concurrently running refresh: preserve the valid cache and continue with it (REQ-14–REQ-16).
- Missing catalog and absent provider configuration: use the observed permitted session-default route (REQ-05–REQ-08).
- Catalog contains only another provider: never route across providers (REQ-01, REQ-10).
- Legacy profiles select a different provider: preserve them and use the active provider's available route (REQ-03, REQ-05).
- Provider unknown, explicitly prohibited route or unavailable default: report a blocker and do not fabricate eligibility (REQ-09).
- Mixed legacy and provider-specific configuration: provider-specific values take precedence for that provider, while legacy values remain intact for the other (REQ-02, REQ-03).
- Malformed relevant configuration or interrupted writes: preserve configuration bytes and do not dispatch from partial plan/checkpoint updates (REQ-11, REQ-12).

## Acceptance Criteria

In fallback tests assume no eligible verified model, no competing route except those stated and positive evidence for required support and permissions unless stated otherwise. A named fallback expected to run passes independent execution checks.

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

## Traceability

REQ-01 → AC-01; REQ-02 → AC-01, AC-24, AC-22, AC-08; REQ-03 → AC-02, AC-24, AC-08, AC-10; REQ-04 → AC-03, AC-22, AC-12; REQ-05 → AC-04, AC-22, AC-09, AC-10; REQ-06 → AC-04, AC-25, AC-11; REQ-07 → AC-04, AC-25, AC-23; REQ-08 → AC-03, AC-04; REQ-09 → AC-05, AC-23, AC-09, AC-12; REQ-10 → AC-05, AC-22, AC-06; REQ-11 → AC-02, AC-24, AC-07, AC-10, AC-11; REQ-12 → AC-07, AC-23, AC-10; REQ-13 → AC-13, AC-26, AC-16, AC-17, AC-18; REQ-14 → AC-14, AC-19; REQ-15 → AC-14, AC-26, AC-15, AC-17, AC-18, AC-19, AC-20, AC-21; REQ-16 → AC-15, AC-26, AC-16, AC-17, AC-19, AC-21; REQ-17 → AC-13, AC-20.

## Risks

A falsely assumed default could violate permissions or select another provider (high impact; require live route evidence and preserve exclusions). New plan values could break old readers (medium impact; cover every reader and legacy fixture). A preliminary default might be less capable than a verified model (medium impact; report uncertainty without inventing quality).

## Assumptions

- A-01 | Missing catalog | Resolved: use a permitted observed session-default route when no provider fallback qualifies | Source: owner request; current invocation remains the authority | Reversible: yes.
- A-02 | Unknown availability | Resolved: stop rather than pretend a route exists | Source: owner restrictions and actual runtime limitations | Reversible: no.
- A-04 | Automatic refresh cadence | Resolved: attempt refresh when the last successful refresh is at least 14 days old | Source: existing catalog freshness threshold in workflows/discovery-select-model.md:75 | Reversible: yes.
- A-05 | Seed quality | Resolved: preserve unknown quality and verify live provider support independently | Source: existing catalog evidence contract and owner request | Reversible: yes.
- A-03 | Configuration migration | Resolved: read old and new forms without rewriting user files | Source: smallest reversible compatibility choice | Reversible: yes.

## Decisions

N/A — provider-specific automatic selection and no unnecessary owner prompt are explicitly requested.

## Clarifications

### Session 2026-12-17

- Q: How should the catalog remain available? → A: Bundle an initial catalog for both providers, refresh it automatically in the background, retain the last valid version on failure, and fall back to the active permitted session default.

### Session 2026-12-19

- Q: Does automatic refresh authorize a network request in an offline session? → A: No. Apply the network restrictions of the invocation and retain any usable local catalog. Installation uses only the bundled seed.

## Open Questions

None.

## Notes

Update installation, the bundled seed, refresh implementation, selection workflow, offline helpers, every plan/checkpoint reader, test fixtures and model catalog documentation together. This changes the existing empty-cell and fallback requirements; update the canonical contract and ADR when implementing.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — goal describes catalog availability and provider-aware selection.
2. PASS — concrete exclusions are identified.
3. PASS — requirements use stable identifiers and observable behavior.
4. PASS — requirements and criteria trace both ways.
5. PASS — acceptance criteria describe testable outcomes.
6. PASS — safety and compatibility are covered by offline tests; no new latency target is specified.
7. PASS — catalog, configuration, checkpoint and resolver contracts are defined.
8. PASS — failures, offline operation, legacy inputs, concurrency and interruption are covered.
9. PASS — assumptions resolve the identified gaps.
10. PASS — no blocker questions remain.
11. PASS — existing behavior cites source locations.
12. PASS — provider, catalog and session-default terms are defined.
13. PASS — scope is bounded to catalog availability and model selection.
14. PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none.
