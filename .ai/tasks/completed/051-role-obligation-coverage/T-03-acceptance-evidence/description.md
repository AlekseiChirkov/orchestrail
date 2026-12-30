## Goal
Decide after an action whether every independently expected obligation has a current reading receipt and passing evidence, and whether two arms are equivalent.

## Context
- Dependencies: T-02 (shared module, suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The exact input and result shapes are in the parent state under Solution Design → Decision.
- Reason: The judgment of outcomes and equivalence has its own authority rules and fails separately from delivery of material.
- Exclusive resources: none

Off-limits: No change to the behavior of the existing `check`, `measure`, `compare`, `obligations` and `evidence` operations. No copied rule text, no shortened mandatory input, no edit of an obligation baseline by a result. No file writes, network, live activation, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** Evidence and its revisions, independent decisions, approvals, carried evidence, the after decision, the `coverage` record with its validator and the `coverage_comparison` transform.
- **Out of scope:** Change expansion, surface tables and the command line.
- **Target files:** scripts/obligation_coverage.py, scripts/check-obligation-coverage.py

## Steps
1. Validate evidence records for a check, decision, approval or carried result with verdict pass, fail or inconclusive. Keep the highest revision of each evidence ID and treat different bytes at one revision as a conflict.
2. Accept evidence only for the same obligation, role, phase, attempt and epoch, for the delivered revision, with unchanged input digests and an observation time not after the cutoff.
3. Match the proof kind of the obligation. A decision needs an actor other than the author and the workers of the implementation. Carried evidence and approvals need a current authority document. Any current fail or inconclusive verdict withholds coverage.
4. After an action require the union of the derived, author and review items up to the phase of the action. A missing review list, a review by the author or a list sealed after the author list was shared is a named gap.
5. Build the `coverage` version 1 record with the expected and observed sets, separate reading, technical and procedural states, the ID sets, `for_review`, exclusions, measurements and input digest. Add `validate_coverage` for finished records.
6. Add `compare_arms` for two finished records and one sealed baseline with its verifier, time, revisions and digest. Compare by role, phase and obligation ID.
7. Return `denied` when an arm lacks a baseline ID or has a gap, `unknown` when the baseline is missing, late, altered or not used by an arm, or when the cutoffs differ, and `equal` otherwise. Report missing, extra, disputed and stale IDs for each arm. Show token counts and treatment differences without using them.

## Acceptance Criteria
- An omitted requirement in the author list or a renamed owner heading leaves the decision `gaps` until the section resolves and passing evidence is supplied. (covers: AC-06)
- An obligation only in the review list is in `missing` and the decision is `gaps`. Passing evidence with a current receipt, or a verified exclusion, closes it. (covers: AC-09)
- An arm with fewer tokens and no verifier evidence gives `denied` although its own list is fully covered. (covers: AC-13)
- A required review that both author lists omit, with a reading receipt but no verdict, is a missing decision in both arms and the result is `denied`. Without a sealed baseline the result is `unknown`. (covers: AC-14)
- Evidence never replaces a missing or stale reading state from the reading view, and a reading receipt never replaces evidence. (covers: interface:reading-view)
- `validate_coverage` accepts every built record and rejects one with a moved ID, a changed count or an unsupported version. (covers: interface:coverage-record)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-obligation-coverage.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-06 → An omitted requirement in the author list or a renamed owner heading leaves the decision `gaps` until the section resolves and passing evidence is supplied.
  - AC-09 → An obligation only in the review list is in `missing` and the decision is `gaps`. Passing evidence with a current receipt, or a verified exclusion, closes it.
  - AC-13 → An arm with fewer tokens and no verifier evidence gives `denied` although its own list is fully covered.
  - AC-14 → A required review that both author lists omit, with a reading receipt but no verdict, is a missing decision in both arms and the result is `denied`. Without a sealed baseline the result is `unknown`.
  - reading-view → Evidence never replaces a missing or stale reading state from the reading view, and a reading receipt never replaces evidence.
  - coverage-record → `validate_coverage` accepts every built record and rejects one with a moved ID, a changed count or an unsupported version.
- **Edge cases:** empty review list, later fail after a pass, inconclusive verdict, self-made decision, evidence of another revision, carried evidence without authority, extra obligation of one arm, equal arms, different cutoffs, baseline sealed after the start of work

### Deferred to the final check of the specification
Full contract validator, `scripts/check-context-tiering.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py` and the new suite on Python 3.12. Run them once after all leaves and report them as not run until then.
