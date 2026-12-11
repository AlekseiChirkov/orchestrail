## Goal
Serve bounded graph navigation as a verified part of local project navigation.

## Context
- Dependencies: T-01, T-02, T-03.
- Constraints: Preserve existing permissions, Git history, project settings and direct-search fallback.
- Reason: One direct CLI interface for project preparation and query evidence.

Off-limits: External project roots, unverified installations, user services and unrelated workflow behavior.

## Scope
- **In scope:** REQ-04, REQ-06, REQ-12 through REQ-15 and REQ-17. AC-04, AC-05, AC-10, AC-11, AC-18 and AC-19.
- **Out of scope:** Behavior owned by the other leaves and automatic modifications to consumer configuration.
- **Target files:** `scripts/codegraph-navigation.py`, `scripts/codegraph_provider.py`, `scripts/check-codegraph-navigation.py`

## Steps
1. Parse ensure and explore and validate the scope, deadline and bounded response envelope.
2. Use verified release, scope, index and writer services to prepare source and query the projection.
3. Disable provider telemetry and use only bounded synchronous provider operations.
4. Bind normalized results to verified current source, detect parse errors and translate outcomes into the stable streams and exit codes.

## Acceptance Criteria
- CLI fixture cases produce the documented response, reason, streams and exit codes, including deadline and multibyte byte-limit cases.
- An edit, branch switch or parse error invalidates stale evidence. Correcting the input recovers the graph and emits exact-root locations.
- Telemetry fixtures show no provider telemetry and no source or query content in diagnostics.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - Scenario 1: CLI fixture cases produce the documented response, reason, streams and exit codes, including deadline and multibyte byte-limit cases.
  - Scenario 2: An edit, branch switch or parse error invalidates stale evidence. Correcting the input recovers the graph and emits exact-root locations.
  - Scenario 3: Telemetry fixtures show no provider telemetry and no source or query content in diagnostics.
- **Edge cases:** Permission denial, invalid or missing data, interference and retry where they affect this boundary.
