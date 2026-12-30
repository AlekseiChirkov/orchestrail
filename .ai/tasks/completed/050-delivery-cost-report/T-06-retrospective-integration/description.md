## Goal
Connect delivery selection to the single retrospective loader while ordinary invocations keep identical output.

## Context
- Dependencies: T-05 (shared suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Integers and Fraction only for money, never float. Fixtures are synthetic, offline and independent of the clock. English files without planning identifiers.
- Reason: The workflow, its documentation and end-to-end compatibility are accepted together after the command exists.
- Exclusive resources: none

Off-limits: No second log reader, live collection activation, provider call, archive repair, new shared store or change to pricing arithmetic. Existing usage records and reports keep their bytes and meaning. Installed copies and deployment stay untouched.

## Scope
- **In scope:** The delivery invocation and guard in the retrospective workflow, an optional exact-run selection in its loader, operating guidance, rollback and generated references.
- **Out of scope:** A second loader, producer changes in any pipeline, activation and deployment. The coding principle change is limited to the delivery report location and returns as a shared delta.
- **Target files:** workflows/retro.md, docs/USAGE-TELEMETRY.md, docs/USAGE.md, docs/PIPELINE.md, docs/reference/commands.md, docs/reference/manifest.json, .ai/principles/coding.md, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, scripts/check-delivery-cost.py

## Steps
1. Pin the ordinary loader output for the existing filters on a private synthetic store before changing the workflow.
2. Add the delivery invocation to workflows/retro.md with the guard order: arguments, binding and authority, then the store.
3. Extend the existing loader with one optional exact project and run selection. An empty selection must keep identical output.
4. Describe report status, coverage limits, retention, removal of temporary extracts and the weak evidence label for fewer than five runs. Keep ordinary reports in the log store root and place delivery reports outside the store in a protected directory.
5. Document binding preparation, authority, publication, corrections, phase signals and rollback in docs/USAGE-TELEMETRY.md. Refresh the affected command references through their generator.
6. Run the loader and command end to end on one synthetic store in both modes and compare tracked input digests before and after.
7. Refresh only the affected digest entries of the reviewed validator inventory after inspecting each difference, following tests/fixtures/validator-runtime/README.md. Leave the frozen baseline, check identities and unrelated entries unchanged.

## Acceptance Criteria
- Ordinary filters produce byte-identical loader output before and after the change, and a selection below five runs is labeled weak evidence. (covers: AC-11)
- The documented delivery route calls the argument guard before resolving or listing the store, verified with a store path whose access fails the test. (covers: AC-01)
- End to end, the loader returns only the authorized project and run pairs from an isolated corpus containing equal task numbers. (covers: AC-02)
- The workflow invokes the command with its documented arguments and stops on each nonzero exit code. (covers: interface:report-command)
- Guidance states that signals are optional, disabled by default, lossy and never acceptance evidence. (covers: interface:signal-records)
- The end-to-end report equals the direct build from the same frozen inputs. (covers: interface:delivery-report)

## Test Plan
- **Level:** integration, contract, smoke
- **Scenarios:**
  - AC-11 → Ordinary filters produce byte-identical loader output before and after the change, and a selection below five runs is labeled weak evidence.
  - AC-01 → The documented delivery route calls the argument guard before resolving or listing the store, verified with a store path whose access fails the test.
  - AC-02 → End to end, the loader returns only the authorized project and run pairs from an isolated corpus containing equal task numbers.
  - report-command → The workflow invokes the command with its documented arguments and stops on each nonzero exit code.
  - signal-records → Guidance states that signals are optional, disabled by default, lossy and never acceptance evidence.
  - delivery-report → The end-to-end report equals the direct build from the same frozen inputs.
- **Edge cases:** empty store, one run, malformed line, missing jq, equal task numbers, disabled delivery mode after rollback
