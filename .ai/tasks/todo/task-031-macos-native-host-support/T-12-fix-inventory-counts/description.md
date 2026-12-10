## Goal
The knowledge base and user documentation describe the delivered macOS host scope accurately:
the architecture inventory states the actual shell and Python file counts, and the macOS host
text states that `scripts/run-tests.sh` is Linux-only.

## Context
- Dependencies: T-10 (stack parent only).
- Constraints: Issue List #5 and #9 (important). Failing inventory tests:
  `check-capture-output.py::DeliveryDocumentationTests.test_architecture_inventory_counts_match_the_tree`,
  `check-context-pack.py::ContextDeliveryContractTests.test_architecture_inventory_counts_match_current_source_files`,
  `check-scoped-verification.py::DeliveryGuidanceContractTests.test_vocabulary_and_inventory_describe_the_delivered_components`.
  Amendment 2026-12-09 (owner decision `run-tests-linux-only`): the host documentation
  (`docs/USAGE.md` §4, `.ai/context/environment.md ## Host`, `.ai/context/runbook.md`) must say the
  test runner needs Linux and must not call the host verified for it.
- Reason: documentation corrections; shared (one component: delivered host description).

Off-limits: changing the tests; the identity-ledger pinned line `docs/USAGE.md:256`.

## Scope
- **In scope:** the inventory sentence; the macOS host paragraphs.
- **Target files:** `.ai/memory/architecture.md`, `docs/USAGE.md`, `.ai/context/environment.md`, `.ai/context/runbook.md`.

## Steps
1. Run the three inventory tests and record their failure (RED, existing tests).
2. Correct the counts to the tree's actual numbers.
3. State in the host text that `scripts/run-tests.sh` requires Linux and exits 3 elsewhere; keep the validator, sync and setup claims.
4. Rerun the three tests and the full validator (identity ledger).

## Acceptance Criteria
- The three named tests pass.
- `docs/USAGE.md` and `.ai/context/environment.md` state that `scripts/run-tests.sh` requires Linux.
- Full validator `Failed: 0`.

## Test Plan
- **Level:** contract (existing inventory tests); documentation text otherwise has no executable behaviour (unit, integration, smoke inapplicable: prose only, checked by the identity ledger and link checks in the validator).
- **Scenarios:** corrected counts → three tests pass; host text read against the delivered behaviour.
- **Edge cases:** ledger pinned line unchanged.
