# state-archive — 034-codegraph-project-navigation

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Make CodeGraph available automatically for applicable project work in Claude Code and Codex. Keep data local and root-specific, enforce the active scope and fall back to direct search when the graph cannot reliably answer.

### Affected Parts
- Verified release provisioning, scope and source projection, cache generation and writer lifetime, and the direct navigation helper.
- Harness instructions and existing managed deployment, including live and staged environments with no project registration.
- Deterministic safety fixtures, real artifact matrix, fresh-session traces and a paired discovery benchmark.

### Codebase Analysis
- `harness/claude/always-on.md` and `harness/codex/always-on.md` ship the existing search instructions. Use their global delivery surface and keep direct tools available.
- `scripts/sync.sh` owns contract preflight, staging and the transition to deployment. `scripts/deploy-skills.py` assembles global instructions and binds installed objects in its ownership plan.
- `scripts/check-deploy-skills.py` is the isolated deployment acceptance entry point. `scripts/validate-contracts.sh` has a frozen check inventory.
- `scripts/delivery-session.py` and `scripts/delivery_state.py` verify readiness and hold the common-directory exclusion lease for a live writer.
- Files read: 8/12 (6 entry-points, 2 deeper).

### Open Questions
None affecting product intent. A live Codex model-selection prerequisite is tracked in Model Selection.

## Archived Solution Design — Variants
- A: Build a private projection from descriptor-verified inputs. Reuse complete cache generations and verify physical root identity and source equality before serving results. Native permission boundaries remain in effect. It makes portable path control and external index placement straightforward. Copying admitted source costs storage and requires careful synchronization.
- B: Confine the provider against each original root with native OS-specific controls and a separate cache-binding layer. It avoids source copies but relies on different runtime controls and needs a supported out-of-root binding beyond the evaluated direct CLI directory override.

## Archived Solution Design — Rejected
- Native per-host confinement needs additional platform-specific dependencies and still leaves external cache binding unresolved for the evaluated CLI.
