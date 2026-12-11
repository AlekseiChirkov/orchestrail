# Preserve guarded standalone recovery

## Goal

Standalone stack invocations with missing capabilities or a valid quick task receive supported recovery guidance before stack effects.

## Context

- Dependencies: none. Routing can be verified independently before the legacy source is retired.
- Constraints: never recommend a phase with unresolved ownership, invalid state, or unanswered batch decisions.
- Reason: fresh Discovery and resumed quick paths currently reach different workflow gates.
- Specification coverage: AC-03, AC-04, and AC-05.

## Scope

In scope: missing-capability guard diagnostics and a common read-only quick checkpoint route in standalone stack runs.

Out of scope: creating quick leaves, changing standalone phase guards, moving existing checkpoints, and changing delivery eligibility.

Target files: workflows/spec-run.md, scripts/check-lint-instructions.py, focused workflow contract checks

## Steps

1. Add failing checks for the first capability refusal and Quick routing on both entry paths.
2. Keep capability checking before writes and report the exact declaration and applicable restoration or phase guidance.
3. Apply the same guarded Quick routing after fresh Discovery and before resumed stack effects.
4. Verify retained decision and ordering guards, including the completed-validation route.

## Acceptance Criteria

- Given several unusable capabilities, the first required failure reports the exact capability, declaration, and tool availability or permissions before writes or worker dispatch.
- Given equivalent valid fresh and resumed quick tasks, both select the applicable standalone phase using the actual task path or report that validation is complete without creating leaves or branches.
- Given malformed, out-of-order, or unanswered quick state, the workflow stops at the blocker and emits no phase recommendation. Valid legacy states continue under the standard standalone guards.

## Test Plan

- **Level:** smoke
- **Scenarios:**
  - Missing or unusable capability → first exact diagnostic and no side effects.
  - Fresh and resumed quick state → same output and no stack effects.
  - Invalid marker or owner question → blocker without inappropriate phase guidance.
- **Edge cases:** absent declaration, unavailable tool, completed phase, and unresolved batch question.
