## Goal
Offer the offline protocol as one optional private command with safe revisions, clear guidance and registered fast suites.

## Context
- Dependencies: T-06 (absolute savings view and end-to-end evaluation)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Exact record shapes, formulas and worked examples are in the parent state under Solution Design → Decision.
- Reason: File access, authority, durable revisions and shared registration form the public boundary and are accepted after the pure view exists.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No access to the testing-method reserve and no change of `scripts/testing_pilot.py` or its policy. No change to the behavior or output of existing golden methods, delivery reports or coverage records. No float in a decision, no dropped or replaced draw, and no new check in the frozen validator inventory.

## Scope
- **In scope:** The operations `plan`, `size` and `evaluate`, safe reading, document-bound authority, serialized linked revisions, exit codes, guidance, rollback, registration and reviewed digest refresh.
- **Out of scope:** Running a trial, changing `scripts/golden-eval.py`, calls from workflows, signatures, deployment and changes of the frozen inventory.
- **Target files:** scripts/workflow-economics.py, scripts/check-economics-report.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md, docs/WORKFLOW-ECONOMICS.md, docs/README.md, docs/GOLDEN-RUNS.md, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py

## Steps
1. Add `scripts/workflow-economics.py` with `plan` (validate and print the register), `size` (sample size before evaluation) and `evaluate` (the view). Print one canonical JSON record. Without `--reports` nothing is written.
2. Read inputs as private regular files without links, with size limits, no duplicate keys and no nonfinite numbers. Refuse every invalid argument before a file is read.
3. Check the authority document: digest in the plan, plan digest, operation, budget and expiry against an injected clock. Check again directly before saving or returning a saved result.
4. Save under a directory lock with the existing no-replace installation. Name the file by series and revision and link the predecessor digest. Equal bytes return the saved result, different bytes give `revision_conflict`, and a missing predecessor is refused. A revision that drops a replication ID of its predecessor gives `replication_removed`.
5. Map exit codes: 0 for a finished record with any outcome, 2 for refused input and 3 for a failure whose effect is unknown. After an interruption read the durable file before any retry.
6. Write `docs/WORKFLOW-ECONOMICS.md` with inputs, one short example, formulas, meaning of outcomes, limits, separate approvals for every real run and rollback. Link it from `docs/README.md`, `docs/GOLDEN-RUNS.md` and `scripts/README.md`.
7. Register the six suites in `scripts/test-set.json` and in the ordered list of `scripts/check-run-tests.py`, after the last unit of the present base, with isolated Python and the values 96 and 5 for memory and seconds. Count the Python files again for the architecture overview.
8. Refresh the reviewed digest of `scripts/golden_report.py` in the source guard exceptions and the manifest digest in the guard by the documented procedure. Change no other entry.
9. Run all operations end to end on a synthetic series and compare the digests of the tracked inputs before and after.

## Acceptance Criteria
- An expired or foreign authority, a spent budget or a stop reason in the input refuses further work with exit 2 and leaves every saved revision and its expenses unchanged. (covers: AC-12)
- `plan` prints the register that `build_register` returns for the same plan. (covers: interface:pilot-protocol)
- `evaluate` prints the bytes of the direct view call, and the saved revision passes `validate_savings_view`. (covers: interface:savings-view)
- Equal retries return the saved revision, different bytes at one revision give `revision_conflict`, two concurrent writers leave one valid file, and an interrupted save leaves either no file or a complete one.
- A new revision without a failed replication that its predecessor lists is refused with `replication_removed`, and the saved revision stays unchanged. (covers: interface:savings-view)
- The six suites are registered once as isolated units, and every example in the guidance is accepted by the command.

## Test Plan
- **Level:** integration, contract
- **Quick command:** `python3 -I -B scripts/check-economics-report.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-12 → An expired or foreign authority, a spent budget or a stop reason in the input refuses further work with exit 2 and leaves every saved revision and its expenses unchanged.
  - pilot-protocol → `plan` prints the register that `build_register` returns for the same plan.
  - savings-view → `evaluate` prints the bytes of the direct view call, and the saved revision passes `validate_savings_view`.
  - Boundary → Equal retries return the saved revision, different bytes at one revision give `revision_conflict`, two concurrent writers leave one valid file, and an interrupted save leaves either no file or a complete one.
  - savings-view → A new revision without a failed replication that its predecessor lists is refused with `replication_removed`, and the saved revision stays unchanged.
  - Boundary → The six suites are registered once as isolated units, and every example in the guidance is accepted by the command.
- **Edge cases:** missing file, link, duplicate key, oversized input, revoked authority between reading and saving, missing predecessor, full directory, lost acknowledgement, unavailable module

### Deferred to the final check of the specification
Full contract validator, `tests/golden-runs.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py`, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
