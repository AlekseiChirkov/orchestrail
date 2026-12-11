# Retire the legacy pipeline skill

Date: 2026-12-11
Status: Accepted

## Context

Autonomous specification delivery now covers refinement, development, verified integration, and closure. The original autonomous phase entry still had exclusive overrides and producers, and historical records kept both names while some current consumers treated them as executable.

## Decision

Use the existing autonomous delivery entry. Remove the legacy source and its exclusive overrides. Preserve standalone guarded recovery and the independent review-ready stack route.

Match retired names exactly at each affected boundary. Managed skill cleanup uses the existing ownership manifest and removes only exact generated retired links. The golden runner separates executable selection from offline history and stores null adapter arguments for historical entries in new mixed plans. Keep original historical names in logs, case data, and the pinned name map.

## Alternatives considered

A forwarding command would keep the retired entry active and would need a new contract for authorization and task recovery. A broad text filter would conflate the command name, generic terminology, and historical labels. The selected changes reuse the existing ownership, selection, and reporting contracts.

## Consequences

Existing valid phase records can resume through their separately invoked phase. Foreign installation objects and recorded golden bytes remain readable. The exact validator changes are documented in the [verification record](../../docs/analysis/2026-12-11-legacy-workflow-retirement.md).
