## Goal
The `.ai/memory/architecture.md` "Current inventory" sentence states the actual shell and Python
file counts (18 and 94), so the three inventory tests pass.

## Context
- Dependencies: T-11 (stack parent only).
- Constraints: Issue List #5 (important). Failing tests:
  `check-capture-output.py::DeliveryDocumentationTests.test_architecture_inventory_counts_match_the_tree`,
  `check-context-pack.py::ContextDeliveryContractTests.test_architecture_inventory_counts_match_current_source_files`,
  `check-scoped-verification.py::DeliveryGuidanceContractTests.test_vocabulary_and_inventory_describe_the_delivered_components`.
- Reason: knowledge-file correction; shared (one file).

Off-limits: changing the tests.

## Scope
- **In scope:** the inventory sentence.
- **Out of scope:** other architecture text.
- **Target files:** `.ai/memory/architecture.md`.

## Steps
1. Run the three tests and record their failure (RED, existing tests).
2. Correct the counts to the tree's actual numbers.
3. Rerun the three tests.

## Acceptance Criteria
- The three named tests pass.
- The sentence matches `ls scripts/*.sh hooks/*.sh` and the Python file count the tests compute.

## Test Plan
- **Level:** contract (existing inventory tests).
- **Scenarios:** corrected counts → three tests pass.
- **Edge cases:** none.
