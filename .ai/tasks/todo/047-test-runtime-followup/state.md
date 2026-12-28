spec_path: .ai/specs/047-test-runtime-followup.md
contract_version: 0.9.0
flow: full
base_branch: main

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started
- finalization: not-started

## Task Analysis

### Goal
Share read-only inventory setup, preserve coverage and clarify runner guidance.

### Affected Parts
Read scripts/check-inventory-amendment.py to verify validator reconstruction
and independent mutable inputs. Read scripts/check-run-tests.py for documentation
and signal checks, scripts/run-tests.py for precedence, docs/USAGE.md and
scripts/README.md for the two exit tables. Read ADR-0040 for the planning limit.

### Assumptions
- Full flow required by the delivery binding. Quick checks fail on file count
  and a new reconstruction invariant. Runner behavior and schema stay unchanged.
- Discovery context includes architecture, state, principles and decision index.
  Preserve P4 single-writer ownership, P7 test-first delivery and P9 measured evidence.
- The historical acceptance series remains pinned. Current macOS is not a reference
  host. The portfolio owner publishes the original archive after verification.
- Review round 1 scored 92. Round 2 scored 100 after clarifying comparison
  precedence and citing both tables. Independent critic found no remaining issues.
  Readiness checks pass for goal, scope, requirements, traceability, binary
  criteria, timing, interfaces, boundary cases, ambiguity resolution, absence
  of blockers, source locations, language, leaf count and independent review.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01

## Solution Design

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Class-scoped immutable validator | 5 | 5 | 5 | 5 | 5 | 25 |
| Persistent cross-run cache | 2 | 3 | 2 | 3 | 2 | 12 |

Share immutable text for one class. A persistent cache adds invalidation and
concurrency risks without an identified need. ADR-0040 names shared setup as
a reserve lever. Test mutation isolation and retain every existing check.

### Off-limits
No test removals, waiver changes, scheduling changes or historical receipt edits.

### Invariants
Keep independent files, nested mutable inputs, original coverage and signal limits.

## Subtask Progress
T-01 | Test runtime and operating guidance | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery
  target_files:
  blocker: none
  notes:
  branch: perf/share-validator-reconstruction
  base_branch: main
  base_commit: 0cb2e87b19cc1f50d8858c19989f7f6f6b697e9c
  commits:
  pr: none

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"1e5cd3ae1c9287656f10c0b9acd4ea0a240a322834c3c1c9b0a43b003f598ddf","effort":null,"evidence":["Codex Work fresh worker and follow-up probes","Codex Work inherited worker probe 2026-12-28"],"kind":"session-default","model":null,"observation_date":"2026-12-28","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex Work inherited worker probe 2026-12-28","row_sha256":"45a4d271239f8073e8e6df0984b2c528f5eb1e922eaf8c0df9ae5f63e8070a18","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}
