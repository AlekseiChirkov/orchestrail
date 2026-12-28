## Goal

Avoid repeated validator reconstruction and document full-run comparison errors and interpreter setup.

## Context

- type: leaf
- ADR-0040 preserves the planning target and acceptance ceiling.
- Share immutable text for one class. Every test owns its mutable inputs.

## Scope

Edit scripts/check-inventory-amendment.py, scripts/check-run-tests.py,
scripts/README.md and docs/USAGE.md. Update scripts/run-tests.py provisioning
help and exit description if needed. The parent records dispositions in state.
Do not change scheduling, baseline, deadlines or approved skips.

## Steps

1. Count and time reconstructions with unchanged fixture setup.
2. Add tests for reuse, independent writable roots and nested data, both exit tables and pip guidance.
3. Verify RED and pause for the test commit.
4. Share immutable inputs and explain runner outcomes and provisioning.
5. Repeat the same measurements and smoke checks. Review deferred scope.

## Acceptance Criteria

- AC-1 (REQ-1, invariant). Instrument the real fixture. Verify one reconstruction
  across multiple cases, distinct writable roots and independent amendments.
  All original inventory tests and mutation checks pass unchanged.
- AC-2 (REQ-2, invariant). Both exit tables distinguish no comparison for a missing
  baseline from exit 2 on comparison error after all units pass, overriding
  exit 0 or 4. Keep interruption, failed units and violations separate.
- AC-3 (REQ-3, invariant). Verify setup instructions for both reference
  interpreters, including the external pip prerequisite and install target.
- AC-4 (REQ-4, invariant). Report before and after reconstruction counts and
  focused timing on one host. Compare against the 720 s planning target and
  900 s ceiling only with eligible evidence. Preserve scheduling, unit
  membership, skips, signal deadline and coverage baseline.
- AC-5 (REQ-5, invariant). Trace deferred rows and proposal dispositions,
  including the conditional signal investigation. Preserve original history
  and identify the source specification for coordinated archive publication.

## Test Plan

Smoke. AC-1 and AC-4 run the amendment suite, including nested mutation,
and instrument setup. AC-2 and AC-3 run OperatingDocumentationTest against
both manuals, including missing input and failure precedence. AC-5 compare
each disposition with the original ledger and confirm unchanged historical files.
