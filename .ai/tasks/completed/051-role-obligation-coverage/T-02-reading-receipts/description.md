## Goal
Decide before an action whether every applicable obligation has a current reading receipt of its own role and phase under an unchanged task pin.

## Context
- Dependencies: T-01 (shared module, suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The exact input and result shapes are in the parent state under Solution Design → Decision.
- Reason: Delivery of current material is a separate fact from the outcome of work and is needed before any evidence exists.
- Exclusive resources: none

Off-limits: No change to the behavior of the existing `check`, `measure`, `compare`, `obligations` and `evidence` operations. No copied rule text, no shortened mandatory input, no edit of an obligation baseline by a result. No file writes, network, live activation, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** Receipts, role and phase separation, epochs, dependencies between sources, the task pin with revocation, deliveries and repeats, byte counts, action purposes and the before decision.
- **Out of scope:** Checks, verdicts, change expansion, arm comparison and the command line.
- **Target files:** scripts/obligation_coverage.py, scripts/check-obligation-coverage.py

## Steps
1. Match a receipt only when its role, phase, attempt, epoch, path and heading equal the obligation scope and its digest equals the live section. Report an older epoch or changed bytes as `stale`.
2. Require current receipts for the owner section and for every listed dependency section of an obligation.
3. Define the fixed phase order research, specification, planning, tests, implementation, review, repair, closure, memory. Before an action require the receipts of the acting role in its phase and of every role in earlier phases. List items of later phases as `pending`.
4. Report the gap `phase_missing` when implementation has no expected or excluded obligation of the tests phase.
5. Compare the pin of each scope with its effective policy, release and model snapshot, its revoked references and the live digest of every pinned source. Require each derived load to be pinned. Any difference blocks the action, and only unchanged pinned sources are listed as eligible.
6. Count one delivery for each distinct transfer ID and one repeat for each further delivery of the same path, range and digest within a role, attempt and epoch. Different bytes under one transfer ID are a conflict. Return null counts with a reason when transfers were not observed.
7. Report transmitted bytes from deliveries and static bytes from expected sections as separate values. A receipt that names a transfer needs one that covers its section.
8. For a research action also require a current grant document and a positive remaining reservation. For a protective action report `protective_action_allowed` from its own current authority, while the gaps stay visible.

## Acceptance Criteria
- With a current planning receipt and no tests receipt, the before check for implementation returns gaps that name the tests obligation. A current tests receipt closes exactly that gap. (covers: AC-05)
- Two observed deliveries of one unchanged fragment give two deliveries and one repeat. Without transfer observation both counts are null with a reason, and the static size stays a separate value. (covers: AC-08)
- With a complete author receipt and no reviewer receipt, the before check of the reviewer reports the reviewer gap although both digests are equal. (covers: AC-10)
- One transfer recorded twice and one later transfer of the same bytes under a new ID give two deliveries and one repeat. (covers: AC-11)
- A new effective release, a changed pinned source or a revoked reference blocks the action of a resumed worker. The result names the difference and lists only unchanged pinned sources as eligible. A missing pinned source also blocks. (covers: AC-12)
- Every expected item of the map is in exactly one of covered, missing, conflicting or stale, or in `pending` when its phase is later. (covers: interface:obligation-map)
- The reading view gives each item its reading state, receipt reference and reason, and the acting scope gives the pin state and eligible sources. (covers: interface:reading-view)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-obligation-coverage.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-05 → With a current planning receipt and no tests receipt, the before check for implementation returns gaps that name the tests obligation. A current tests receipt closes exactly that gap.
  - AC-08 → Two observed deliveries of one unchanged fragment give two deliveries and one repeat. Without transfer observation both counts are null with a reason, and the static size stays a separate value.
  - AC-10 → With a complete author receipt and no reviewer receipt, the before check of the reviewer reports the reviewer gap although both digests are equal.
  - AC-11 → One transfer recorded twice and one later transfer of the same bytes under a new ID give two deliveries and one repeat.
  - AC-12 → A new effective release, a changed pinned source or a revoked reference blocks the action of a resumed worker. The result names the difference and lists only unchanged pinned sources as eligible. A missing pinned source also blocks.
  - obligation-map → Every expected item of the map is in exactly one of covered, missing, conflicting or stale, or in `pending` when its phase is later.
  - reading-view → The reading view gives each item its reading state, receipt reference and reason, and the acting scope gives the pin state and eligible sources.
- **Edge cases:** no receipts, receipt of an earlier epoch, two receipts for one section, one transfer for several obligations, zero-length range, overlapping ranges, exhausted reservation, protective action with gaps, load missing from the pin

### Deferred to the final check of the specification
Full contract validator, `scripts/check-context-tiering.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py` and the new suite on Python 3.12. Run them once after all leaves and report them as not run until then.
