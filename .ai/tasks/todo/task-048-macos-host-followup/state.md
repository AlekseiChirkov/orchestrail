spec_path: .ai/specs/048-macos-host-followup.md
flow: full

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started
- finalization: not-started

## Solution Design

Keep the public cleanup interface. Withhold unknown group IDs after wait and
match recorded start identities in the test fixtures. Pin process observations
to the C locale. Use bracket arithmetic frames to preserve command substitutions.
Resolve the standalone hook fixture path before deriving its environment.

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Share fixture identity checks | 4 | 5 | 5 | 5 | 4 | 23 |
| Duplicate identity checks | 4 | 5 | 3 | 4 | 5 | 21 |

**Winner:** Shared fixture checks keep both suites consistent.
**Anti-overengineering check:** passed, both suites need the same signal guard.
**Evidence:** ADR-0043 and the existing recorded-group test.

## Decisions

Full Discovery applies because the change touches more than three files and the
delivery session requires it. The reviewed digest is eede2ea45f04580b32f17b54886e3d9a70bda8bfce634da35c75cb1ca906dbd7.
Testing policy is off. Use the inherited model and effort. No explicit switch.
The portfolio owner handles archive publication after integration.

## Subtask Progress

T-01 | Validator portability | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Reviewed specification accepted for development.
  target_files: scripts/validate-contracts.sh, scripts/run-with-timeout.py, scripts/portability-scan.py, tests/acceptance-cleanup.py, tests/fixture_process.py, tests/validator-fixture-portability.py, tests/log-step-hook.sh, tests/portability-guard.py
  blocker: none
  notes: Smoke through existing validator scenarios.
  branch: fix/validator-portability
  base_branch: main
  base_commit: 0cb2e87b19cc1f50d8858c19989f7f6f6b697e9c
  commits:
  pr: none

## Archive handoff

Source .ai/specs/031-macos-native-host-support.md at 0cb2e87b19cc1f50d8858c19989f7f6f6b697e9c.
SHA-256 40b2b564d48e5a7b7b7dac02a55b711913e961f6407f9457ac95c7d7546d5f8e.
Destination .ai/specs/completed/031-macos-native-host-support.md.
Coordinate current links in .ai/specs/README.md and .ai/adr/0043-task-031-macos-host-baseline.md.
Preserve the historical task's source identity and finalization evidence.
Reconcile the current pointer at .ai/tasks/completed/task-031-macos-native-host-support/state.md:1
separately from the recorded original path at line 771.
Keep original citations in the follow-up specification and this record bound to the base.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"49359faaba9a3dacdfe6c58dff3007fa5f72697a1e6b557c3b456522b40e9812","effort":null,"evidence":["Codex Work fresh worker and follow-up probes","Codex Work inherited worker probe 2026-12-28"],"kind":"session-default","model":null,"observation_date":"2026-12-28","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex Work inherited worker probe 2026-12-28","row_sha256":"0f887535c13a552c9232b080c0ed417d44bebab60a51add5f92c27935feeb09a","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}
