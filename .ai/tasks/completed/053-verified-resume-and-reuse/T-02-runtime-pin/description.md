## Goal
Compare the runtime that is really in use with the original immutable pin and report unchanged, changed or unknown with every difference.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact record and result shapes are in the parent state under Solution Design → Decision.
- Reason: An unchanged manifest does not prove that the loaded files are the original ones. The measurement has its own inputs and failures.
- Exclusive resources: none

Off-limits: No second coordinator, no blanket permission to retry, no change to provider authority and no wider repair concurrency. No change to the behavior of existing helper commands, delivery actions or records when the new field is absent. No upgrade of an old receipt, no restored repair attempt and no retry of an unknown outcome. No network, live data, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** The pin of schema version 1, creation of a pin, measurement of helper, rules, profile, tools and harness version, and the comparison.
- **Out of scope:** The decision that follows from a difference, storage of the pin and qualification of a runtime.
- **Target files:** scripts/recovery_runtime.py, scripts/check-recovery-runtime.py, scripts/check-recovery-decision.py

## Steps
1. Define the `runtime_pin` record with release, creation time and one component for each measured item. Require at least one component of each kind: helper, rules, profile, tool and harness.
2. Resolve the location of each file component and record the resolved target and the SHA-256 of its bytes. Hash a directory over its sorted relative paths, types and bytes, and refuse links that leave it.
3. Read the harness and tool versions through an injected probe. The default probe runs the resolved program with a fixed version argument and a time limit. A missing answer is unknown.
4. Compare the path in `loaded` with the pinned helper target, so a copy from another place is found even if its manifest is unchanged. The argument has no default, and a helper without an entry is unmeasured.
5. Compare all components with the pin. Report target_moved, loaded_elsewhere, bytes_changed, version_changed, target_missing, unreadable or unmeasured for each difference, sorted by component.
6. Return `unchanged` only when every component was measured and equals the pin. A null pin is unknown with `pin_missing`, and an invalid pin raises an error. Return `unknown` when a measurement is missing and no difference is proven, and `changed` otherwise. Never write to the pin.
7. Add one test to `scripts/check-recovery-decision.py`: the decision accepts a measurement with each documented difference reason. The results of `measure` for all reasons are valid input of the decision; prove it in the new suite with the real `decide`.

## Acceptance Criteria
- With an unchanged manifest, a helper at another resolved target, one changed byte in the loaded profile, changed rules, another tool or another harness version each give the state changed and name the component. (covers: AC-14)
- measure returns the state, the pin digest and all differences for a pin of schema version 1, treats an unavailable measurement as unknown and leaves pin and measured files byte-identical. (covers: interface:runtime-pin)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-recovery-runtime.py` (target below 5 seconds)
- **Scenarios:**
  - AC-14 → With an unchanged manifest, a helper at another resolved target, one changed byte in the loaded profile, changed rules, another tool or another harness version each give the state changed and name the component.
  - runtime-pin → measure returns the state, the pin digest and all differences for a pin of schema version 1, treats an unavailable measurement as unknown and leaves pin and measured files byte-identical.
- **Edge cases:** helper reached through a changed symbolic link, equal bytes at another target, missing file, unreadable file, empty directory, link that leaves the directory, probe timeout, probe without output, missing component kind, duplicate component, null pin, invalid pin, unknown version, one changed beside one unknown component, measurement for another process

### Deferred to the final check of the specification
Full contract validator, `scripts/check-controller-step.py`, `scripts/check-repair-episode.py`, `scripts/check-scoped-verification.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-locks.py`, `scripts/check-delivery-workflows.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-retro-closure.py`, `scripts/check-retro-sweep.py`, `scripts/check-context-tiering.py`, `scripts/check-lint-instructions.py`, `scripts/check-inventory-amendment.py`, `scripts/check-run-tests.py` and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then. The new suites are registered in the last leaf, so the completeness check of `scripts/check-run-tests.py` reports them until then.
