# state-archive — 041-provider-aware-model-selection

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Use live provider evidence to select an eligible route without prompting for a missing catalog or another provider's settings. Maintain a validated local catalog offline and refresh it without delaying the caller.

### Affected Parts
The catalog CLI, installation, evidence parsers, selection policy, plan and checkpoint persistence, execution readers and operational guidance must agree on route identity and evidence.

### Codebase Analysis
Files read: 11/12 (8 entry-points, 3 deeper)
- Read scripts/sync.sh to verify the absence of seed installation.
- Read scripts/model-catalog.py to verify closed version 1 keys and refresh publication.
- Read workflows/discovery-select-model.md to verify fallback shape, age thresholds and selection digests.
- Read workflows/discovery-finalize.md to verify the reasoning completion gate.
- Read workflows/spec-run.md to verify pre-dispatch eligibility and separate review roles.
- Read workflows/execution-execute.md and workflows/atomic-execution.md to verify standalone resolution.
- Read rules/contract-model-selection.md to verify explicit intent and live receipt requirements.
- Read scripts/model_selection.py to verify preliminary recommendations tolerate unknown evidence.
- Read scripts/model_plan.py to verify ID grammar and independent eligibility at resolution.
- Read scripts/delivery_state.py to verify the common-directory writer lease.

### Open Questions
None.


## Archived Solution Design — Variants
Extend the existing offline helpers and isolate network research in a short-lived child. Reuse the catalog format and local Git writer lease. The publisher must handle interrupted writes explicitly.
A persistent service could coordinate refresh and dispatch centrally but would add installation, supervision and authentication dependencies even for offline users.


## Archived Solution Design — Rejected
A long-running service adds a runtime dependency to every consumer and requires a distinct lifecycle.
