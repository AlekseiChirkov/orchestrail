## Goal
Build one expected obligation map in which every obligation has a unique live source, a role, a phase and a recorded condition result.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The exact input and result shapes are in the parent state under Solution Design → Decision.
- Reason: Identity, ownership and applicability are accepted before any receipt or evidence is judged.
- Exclusive resources: none

Off-limits: No change to the behavior of the existing `check`, `measure`, `compare`, `obligations` and `evidence` operations. No copied rule text, no shortened mandatory input, no edit of an obligation baseline by a result. No file writes, network, live activation, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** The `coverage_input` record and its validation, the source reader interface, derived load obligations, condition results, the union of the author and review lists, owner conflicts, exclusions, waivers and the suite registration.
- **Out of scope:** Reading receipts, pins, transfers, evidence, change expansion, arm comparison and the command line.
- **Target files:** scripts/obligation_coverage.py, scripts/check-obligation-coverage.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md

## Steps
1. Create `scripts/check-obligation-coverage.py` with an in-memory source reader and builders for a small synthetic input. Load the module by path and let every test fail, not error, while the file is absent.
2. Add `scripts/obligation_coverage.py` with strict validation of the `coverage_input` version 1 record. Reject unknown fields, unsupported versions, empty identifiers, duplicate identities, nonpositive revisions or epochs, times that are not UTC RFC 3339, and null observations without a reason. Raise `ValueError` before any result exists.
3. Define the `SourceReader` protocol with `section`, `range_digest` and `loads`. The module itself opens no file.
4. Derive one whole-file obligation for every load that the reader returns for the workflow, harness and features of a scope. Keep true and unknown conditions and record the result.
5. Evaluate each listed condition through an injected evaluator. Only a false result, or a waiver whose authority document is current, removes an item. Keep the removed item with its reason in `excluded`.
6. Merge the derived, author and review items by role, phase and obligation ID. Different owners or conditions for one obligation ID put every claim in `conflicting`, and none of them counts as covered.
7. Resolve each owner section through the reader. A missing, renamed, repeated, unavailable or unauthorized section leaves the item uncovered with a fixed reason. Check the authorized paths before the reader is asked.
8. Register the unit `obligation-coverage` in `scripts/test-set.json`, extend the ordered unit list and the provisional starting values in `scripts/check-run-tests.py`, and add both scripts to `scripts/README.md`. Confirm with `python3 -I scripts/check-run-tests.py DeliveredDefinitionTest`, which takes less than one second.

## Acceptance Criteria
- Two list items name different owner sections for one obligation ID. The map contains both claims in `conflicting`, the ID is in no other result set, and removing one claim makes the remaining owner valid. (covers: AC-01)
- A load whose condition uses an absent feature is in the expected map with condition result `unknown` and its expression. The same load with a known false feature is in `excluded` with its reason. (covers: AC-02)
- The reader protocol returns a status, digest and byte range for a section, a digest for a byte range and the derived loads for a scope. A path outside the authorized paths of the scope is never passed to it. (covers: interface:source-reader)
- The map lists each expected item once for each role and phase with source, condition result, proof kind and origins, and permuted input lists give an identical map. (covers: interface:obligation-map)
- An empty, malformed, unauthorized or unsupported input raises `ValueError` and yields no partial result.

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-obligation-coverage.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → Two list items name different owner sections for one obligation ID. The map contains both claims in `conflicting`, the ID is in no other result set, and removing one claim makes the remaining owner valid.
  - AC-02 → A load whose condition uses an absent feature is in the expected map with condition result `unknown` and its expression. The same load with a known false feature is in `excluded` with its reason.
  - source-reader → The reader protocol returns a status, digest and byte range for a section, a digest for a byte range and the derived loads for a scope. A path outside the authorized paths of the scope is never passed to it.
  - obligation-map → The map lists each expected item once for each role and phase with source, condition result, proof kind and origins, and permuted input lists give an identical map.
  - Boundary → An empty, malformed, unauthorized or unsupported input raises `ValueError` and yields no partial result.
- **Edge cases:** empty lists, duplicate IDs, unknown version, heading path with a parent, repeated heading, same obligation for two roles, author list shorter than the review list, waiver with changed authority bytes

### Deferred to the final check of the specification
Full contract validator, `scripts/check-context-tiering.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py` and the new suite on Python 3.12. Run them once after all leaves and report them as not run until then.
