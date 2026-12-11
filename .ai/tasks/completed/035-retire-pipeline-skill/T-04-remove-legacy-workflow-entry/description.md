# Remove the retired workflow from active instructions

## Goal

Active Orchestrail instructions and artifacts expose the surviving delivery routes and preserve every shared verification contract.

## Context

- Dependencies: T-01, T-02, and T-03.
- Constraints: preserve historical identities and the existing approval and delivery gates.
- Reason: The old command is the sole consumer of its exclusive override and production paths. The surviving phase and stack contracts retain their behavior and independent acceptance evidence.
- Specification coverage: AC-01, AC-02, AC-06, AC-10, and AC-12.

## Scope

In scope: Active command retirement, active references, and the exact audited validator and coverage changes needed for removal. Keep supported standalone recovery established by the preceding routing change.

Out of scope: Changes to delivery authority or eligibility, GitHub publication, checkpoint formats, historical evidence bytes, or coverage changes beyond the listed owner approval.

Target files: workflows/pipeline.md, affected workflows and rules, docs/USAGE.md, docs/PIPELINE.md, docs/GOLDEN-RUNS.md, scripts/lint-instructions.py, scripts/validate-contracts.sh, affected verification fixtures and suites, .ai/adr/index.md, .ai/memory/architecture.md

## Steps

1. Write and observe failing contract regressions for the active command retirement.
2. Retire the command source and its exclusive overrides, conditions, and telemetry paths.
3. Update active documentation and checks while retaining historical records.
4. Record the approved validator changes, independently review replacements, and verify the validator and staged distribution.

## Acceptance Criteria

- Given the active source and a staged export, neither retired name can be invoked or recommended and the authorized delivery path retains its prerequisites and signature.
- Given existing standalone and stack proposals, phase checkpoints, and telemetry, the retained paths preserve their guards and outcomes while both historical labels remain readable.
- Given the pinned oracle and coverage baseline, only specifically approved obsolete checks disappear. Shared and replacement assertions, the complete validator, and staged export pass.

## Test Plan

- **Level:** smoke
- **Scenarios:**
- Given the active source and a staged export → neither retired name can be invoked or recommended and the authorized delivery path retains its prerequisites and signature.
- Given existing standalone and stack proposals → phase checkpoints, and telemetry, the retained paths preserve their guards and outcomes while both historical labels remain readable.
- Given the pinned oracle and coverage baseline → only specifically approved obsolete checks disappear. Shared and replacement assertions, the complete validator, and staged export pass.
- **Edge cases:** stale evidence, replay after interruption, unavailable tools, and ineligible input.
