---
description: Resolve optional model requests against current support and provenance.
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-model-guidance.md
    - path: rules/contract-model-reasoning.md
    - path: rules/contract-task-plan.md
---

## Parent `plan.md` Table Format

### Model columns and resolution

Never infer the source root from CWD.
Use the verified/configured source root; use that same source root for helper and guide.
Resolve and verify guidance per `contract-model-guidance → ## Source guidance` before this preflight. Missing guidance makes selection unavailable and preserves session, plan and catalog without bypassing explicit-request eligibility.

```bash model-catalog-guidance
guidance_unavailable() {
  printf '%s\n' 'Catalog selection unavailable; preserve session, plan and catalog; do not infer scores or candidates.'
  exit 2
}
SOURCE_ROOT="${ORCHESTRAIL_HOME:-${SOURCE_ROOT:-}}"
case "$SOURCE_ROOT" in /*) ;; *) guidance_unavailable ;; esac
for relative in scripts/model-catalog.py scripts/model_selection.py scripts/model_plan.py docs/MODEL-CATALOG.md; do
  [ -f "$SOURCE_ROOT/$relative" ] && [ -r "$SOURCE_ROOT/$relative" ] || guidance_unavailable
done
GUIDE="$SOURCE_ROOT/docs/MODEL-CATALOG.md"
grep -Fqx -- '## Schema and public operations' "$GUIDE" || guidance_unavailable
grep -Fqx -- '## Quality rubric, traits and uncertainty' "$GUIDE" || guidance_unavailable
printf 'guidance: available\nhelper: %s\nguide: %s\n' "$SOURCE_ROOT/scripts/model-catalog.py" "$GUIDE"
```

Optional model columns: `Model (Claude)` maps to provider `anthropic`; `Model (Codex)`
maps to `openai`. Read columns by header, never position. A legacy `Model` cell applies
to the active provider only when its provider column is absent. A present empty provider
cell overrides legacy and requests the session default. Missing model columns also use
the session default visibly. Preserve unknown columns, statuses, row order, unrelated
Markdown and composite blank cells.

Manual updates use `--update-plan PLAN --updates UPDATES.json`. When adding columns to a
populated legacy table, supply an explicit value or intentional `null` for every newly
added provider on every populated legacy row. Never infer that one legacy ID works for
both providers or silently clear an existing request. A changed scope makes any populated
model cell stale; rerun bulk selection before requesting a model for that scope.

Reasoning effort: apply `contract-model-reasoning → ## Reasoning effort` for the recommendation, current support, request and independently observed actual reasoning.

At first catalog use run `--workflow-lookup` once. Add `--allow-network` only
when online with current permission for registered sources. Continue from
local evidence without waiting. Missing catalog data alone permits preliminary
automatic routes through `/discovery-select-model`.
Automatic decisions require the live writer lease and `selection-read` for every
current leaf of the active provider. Only `@session-default` with matching evidence
means inheritance. Bare `session-default` remains a named ID. Missing, stale,
blank or inconsistent automatic decisions stop execution. Recover pending writes
before reselection. Never revert to legacy behavior on failure.

Before launch recheck current provider, permission, route and `observed_default`
(required even if null). On drift stop and reselect. Require `selection-dispatch`
success and `dispatch: true` once. Apply exactly its overrides, empty for inheritance.
Keep the `execution_id` through nested steps. Reconcile independent receipt evidence
via `selection-reconcile`. Unknown prior outcome blocks another launch.

On restart reconcile before attempting execution. Never reuse authorization
across changed scopes, permissions or tool capabilities. Check any observed
identity against current owner restrictions before reporting it.

Apply these safeguards to all requests:

1. Observe fresh current invocation support, permissions and restrictions through
   actual tools. Record today's `harness.date` and observation reference. Dates alone,
   catalog age, provider names and logging capabilities are not support evidence.
   Check availability, context, tools, owner limits, independent quality and traits
   before economics. Missing support cannot authorize explicit requests.
2. For manual or legacy requests use `--read-plan PLAN --provider PROVIDER` then
   `--catalog CATALOG --today YYYY-MM-DD --resolve-plan PLAN --provider PROVIDER
   --row ID --resolution REQUEST.json` with `selection`, `fallback` and `execution: null`
   per [the guide](../docs/MODEL-CATALOG.md). Missing dependencies preserve the
   session. Explicit requests require eligibility or an independently eligible
   authorized fallback, otherwise stop. Never silently switch models. Inline
   execution requires matching current settings for named requests and the
   permitted route for inheritance.
3. Separate recommendation, resolution and actual execution. Display requested,
   resolved and actual identities, reasons and status. Actual stays unknown without
   a separate matching current execution receipt. The caller owns provenance.
   Spawn alone, tool arguments, plan cells and historical logs cannot prove identity.
   Never fabricate receipts or infer actual reasoning from model identity.
