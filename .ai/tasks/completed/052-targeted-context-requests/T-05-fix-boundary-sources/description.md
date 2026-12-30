## Goal
Keep run logs closed to the boundary check, and let a user build its input from the guide alone.

## Context
- Dependencies: T-04 (the reviewed commands, suites and guide)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Input and result shapes stay as they are.
- Reason: The query refuses run logs, but the boundary check compares a receipt with any file below its bases. So it tells whether a run log exists and accepts a receipt of one. The guide does not show how pages of a query become a receipt and a read.
- Exclusive resources: none

Off-limits: No change to the output or exit codes of the existing `check`, `build`, `packet`, `verify` and `basis` operations and of the existing operations of the instruction meter. No new dependency of these operations on a new module. No weaker existing test. No new check in the frozen validator inventory. No activation, network, deployment or edit of installed copies.

## Scope
- **In scope:** The digest function of the boundary command, its tests, and the guide sections about the boundary check, repeated reads and limits.
- **Out of scope:** The shared helpers of the two modules, new input fields and changed result shapes.
- **Target files:** scripts/context-pack.py, scripts/check-context-boundary.py, docs/CONTEXT-REQUESTS.md

## Steps
1. Add failing tests: a receipt of an existing and of an absent run log, with a right and with a wrong digest, give the same result, for every base and for each spelling that the query refuses.
2. Return no digest for a run log. Use the existing rule for run logs and do not copy it. If it cannot be reached, refuse instead of answering.
3. Say in the guide that the boundary check tells whether a named file exists, that only the coordinator runs it, and that a restricted role gets only the reviewer view.
4. Say in the guide that a query whose section covers a whole file can be recorded as the reading of that file, because the role received all bytes.
5. Add one short example to the guide that goes from two query pages to a receipt, a transfer, a boundary input and a read. Test that the example works as written.

## Acceptance Criteria
- For a run log no result of the boundary command depends on whether the file exists or on its bytes, in every base and spelling that the query refuses. (covers: AC-02)
- A receipt of a run log is never accepted. (covers: AC-02)
- Results for all other files are unchanged, and the command still works when the caller starts it from another directory.
- The example of the guide runs as written and gives the stated results.
- All existing tests pass without a changed assertion.

## Test Plan
- **Level:** integration, contract
- **Quick command:** `python3 -I -B scripts/check-context-boundary.py`
- **Scenarios:**
  - AC-02 → For a run log no result of the boundary command depends on whether the file exists or on its bytes, in every base and spelling that the query refuses.
  - Receipt → A receipt of a run log is never accepted.
  - Other files → Results for all other files are unchanged, and the command still works when the caller starts it from another directory.
  - Guide → The example of the guide runs as written and gives the stated results.
- **Edge cases:** base that is itself inside a run log folder, external log store named by the environment, letter case and folded spelling, link to a run log, missing instruction meter beside the launcher
