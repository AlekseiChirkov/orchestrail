# ADR-0051: Decisions for Task 041 — Provider-aware model selection

## Status

Accepted

## Date

2026-12-19

## Related Task

- Task: .ai/tasks/todo/041-provider-aware-model-selection
- Related pull requests: #395 through #402
- Related files: scripts/model-catalog.py, scripts/model_selection.py, scripts/model_plan.py

## Summary

Separate local catalog availability from permission to run a model. Keep provider identity, route evidence and execution observations distinct.

## Context

The configured fallback in workflows/discovery-select-model.md:102-113 can belong to a different provider. Full Discovery requires recommendations at workflows/discovery-finalize.md:60. The version 1 model keys at scripts/model-catalog.py:41-43 lack a dedicated field for provider provenance when quality and price are unknown.

## Supersedes

This replaces the explicit-only refresh constraint of ADR-0015 Decision 1 and the treatment of empty cells as sufficient intent for new automatic selections. Existing manual inputs, evidence filters and cost rules remain supported.

## Decisions

### Decision 1: Maintain a validated local snapshot

**What was decided:** Seed absent files offline without replacement. Keep version 1 readable and publish version 2 snapshots with registered per-model provenance. Start a separate bounded refresh after 14 days when permitted. Publish a complete validated snapshot under the catalog lock.

**Why:** Offline workflows must proceed during outages. A date stored with the snapshot cannot advance ahead of its contents.

**Alternatives:** Blocking research would delay lookups. A resident service would add process management and installation dependencies.

**Consequences:** Registry changes require offline parser fixtures. A failed configured source preserves the prior snapshot. Independent evidence may remain absent.

**Related files:**
- scripts/model-catalog.py
- scripts/sync.sh
- scripts/catalog_sources.py
- scripts/catalog_refresh.py

### Decision 2: Bind selection and dispatch to the current provider

**What was decided:** Evaluate verified models, eligible configured fallbacks and finally an observed permitted session route. Use `@session-default` with null effort and a separate observation. Persist the plan and checkpoint with a recoverable intent under the existing lease. Recheck identity and permissions before launch.

**Why:** A blank cell cannot distinguish a completed decision from unfinished work. An observation can change after restart.

**Alternatives:** Reusing another provider's default violates provider isolation. Guessing an identity would make exclusions unreliable.

**Consequences:** Readers must distinguish explicit IDs from inherited routes and refuse partial writes and unknown dispatch outcomes.

**Related files:**
- scripts/model_selection.py
- scripts/model_plan.py
- scripts/selection_checkpoint.py
- scripts/delivery-session.py
- rules/contract-model-selection.md

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| How should offline callers obtain an initial catalog? | Bundle a validated seed for both providers. | Installation and first use must not need network access. |

## Rejected Options

A persistent routing service, synchronous research during selection and implicit cross-provider fallback.

## Implications for Future Work

Keep recommendation confidence, execution eligibility and actual observations independently verifiable. Never treat a cache update as authorization.

## Verification

Accepted on 2026-12-20. At a1a3e882 all 145 focused model checks and the workflow instruction checks passed. The repository validator passed 920 checks and skipped two checks requiring local private patterns. Independent leaf reviews covered both providers, inherited and explicit requests, recovery of interrupted writes and dispatch reconciliation. No independent quality source is registered. Refresh relies on cooperating writers for serialization.

## References

- Task: .ai/tasks/todo/041-provider-aware-model-selection
- Pull requests: #395 through #402
- Related documents: .ai/specs/041-provider-aware-model-selection.md, ADR-0015
