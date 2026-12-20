## Goal
Validate shared interfaces and dependency order across composites and local files.

## Context
- Dependencies: T-01. Use the accepted specification, current workflow contracts and preceding interfaces.
- Constraints: Offline standard library only. Keep the default validator and existing tests unchanged. Preserve prior test assertions.
- Purpose: Sequential interface order has a single independently verifiable outcome.

## Scope
- **In scope:** Validate shared interfaces and dependency order across composites and local files.
- **Out of scope:** Scheduling, price estimates, legacy migrations and live deployment.
- **Target files:** scripts/decomposition_engine.py, scripts/check-decomposition.py

## Steps
1. Check interface shape and contract references.
2. Validate effective dependencies and ancestry.
3. Resolve file conflicts and resource claims.
4. Check fix provenance and pending question modes.

## Acceptance Criteria
- Validate shared interfaces and dependency order across composites and local files. All applicable scenarios below pass for this component.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-08 (REQ-02, REQ-09, REQ-10, REQ-11, REQ-40, REQ-41) — Given F0 variants in strict mode with `pending-design`, `INV-3`, or `pending:Q1`, when `verify` runs, then the respective violations are `interface-contract-pending`, `interface-contract-unknown` and `interface-contract-pending`. Given F0 with `pending:Q1` and one matching question, the pre-batch mode passes. Removing or duplicating the question gives `interface-question-unknown`. In a two-interface case with both rows pointing to one invariant, both yield `interface-contract-shared`. Removing T-02's prerequisite T-01 gives `interface-order-missing` for `interface:token-schema T-02`. Listing T-01 as its own consumer gives `interface-party-invalid`. When delivery instructions are inspected, they require one question entry for a provisional contract, one invariant per answered interface and the strict gate before any branch in fresh and resumed execution. Given an answered fixture with the invariant appended and its contract updated, strict verification passes. At Validation, give the batch a letter-only answer `(a)`, then interrupt an orchestrated F0 run after recording the answer and exact shape, after clearing the batch, after writing the invariant, after updating the contract, and after a failed strict check separately. Resume each fixture and require no branch or execution-worker call before a passing strict gate, exactly one invariant with the saved shape verbatim, and no repeated request for a persisted answer. A failed strict check still blocks a subsequent resume with no new evidence. Standalone execution of a provisional plan stops before starting a worker. Repeat for direct user and verified delivery decisions. Require correct provenance, matching receipt and no replay when parent authority is missing.
  - AC-09 (REQ-12, REQ-44) — Given F0 with T-03a and T-03b both targeting `src/app.py` in the same repository, when `verify` runs, then it reports `shared-file-unordered` with subject `src/app.py T-03a T-03b`. An additional glob in either leaf's target line preserves that diagnostic. Adding T-03a as T-03b's prerequisite, routing the leaf to another repository, or replacing the second exact file with `src/` each passes. Listing `./src//app.py` or listing the file as one side of a rename still reports the same unordered path. A validation fix targeting the same file as a previously delivered leaf passes the Discovery checks without resource or dependency declarations for that fix. Given a bare-ID D8 child revisiting an existing file, its correct DM-10 declaration likewise exempts it. A wrong parent or duplicate declaration reports `fix-origin-invalid`, and a Discovery child with a directory slug starting `fix-` and no declaration is still checked. The D8 writer and its delta both produce the declaration under C-5. With declared repositories, missing, duplicate, nonexistent or mismatched `working_dir:` and an undeclared `Repo` each yield `repository-unresolved`; two valid routes to different directories produce no unordered-file violation.
  - AC-10 (REQ-14) — Given F0 variants with missing dependency T-07, cell `T-01 (schema)`, a T-02/T-03 cycle, or T-01 depending on itself, when `verify` runs, then the respective topology violations are `id-unresolved` (`T-07`), `depends-on-malformed` (`T-02`), `graph-cycle` (`T-02 T-03 T-03a T-03b`) and `graph-cycle` (`T-01`). The cyclic variants produce no path-dependent violations. Adding a child to two composite blocks yields `composite-membership-invalid` for the child's ID. Given T-03a explicitly depends on its own composite T-03, the result contains `graph-cycle` for `T-03 T-03a`; a new external leaf depending on T-03 with a valid unique description and resource line passes.
  - AC-13 (REQ-20) — Given F0 with T-02's resources line removed, duplicated, or `- Exclusive resources: none, port 8080`, then `resources-line-invalid` (`T-02`) each time; with `- Exclusive resources: port 8080`, pass.
  - AC-26 (REQ-39, REQ-18) — Given F0 variants: an `## Interfaces` name `Token_Schema`; two rows named `token-schema`; `Contract` `TBD`; a `## Coverage` `Subtasks` cell `T-01 and T-02`; owner `T-01` on a withdrawn row with valid amendment and no covers tag; a second `## Coverage` heading; a `## Coverage` header `| Criterion | Leaves | Owner |`; owner `task` for AC-01 with the `AC-01` item removed from the Solution Design criteria; owner `task` for AC-01 with F0's Solution Design criteria; then results are `cell-invalid` (`## Interfaces Token_Schema`), `cell-invalid`, `cell-invalid`, `cell-invalid`, `cell-invalid`, `section-duplicate` (`## Coverage`), `table-malformed` (`## Coverage`), `owner-invalid` (`AC-01`) and pass respectively. In the otherwise valid withdrawn-owner fixture, the full violation set is the single `cell-invalid` for the Coverage row.
- **Edge cases:** Exercise invalid, absent and conflicting evidence affecting this component. Shared cases cover only the current boundary until combined Validation.
