## Goal
Keep mandatory reading complete and reject stale supplemental receipts at issue, handoff, resume and decision, while a first assessment stays independent.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures without waiting. English files without planning identifiers. The exact shapes and reason codes are in the parent state under Solution Design → Decision.
- Reason: These decisions judge receipts and handoffs, not source excerpts, and are accepted without the query.
- Exclusive resources: none

Off-limits: No change to mandatory loads, full packet consumption or direct reading of modified files. No index, cache, durable store or additional access grant. No network, live activation, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** Mandatory set, receipt revalidation, handoff filter, admission of an optional lookup, transfer charging and cache discounts.
- **Out of scope:** The query itself, repeated read analysis, opening files, the command line, registration and documentation.
- **Target files:** scripts/context_boundary.py, scripts/check-context-boundary.py

## Steps
1. Add `scripts/context_boundary.py` with `check_boundary(record, digest_of)`. Reuse the JSON primitives of `scripts/usage_telemetry_contract.py`. Open no file.
2. Validate the record, including the receipt and transfer shapes and boundary names of the coverage module. Use the text rule of that module for IDs and roles. Check a coverage record with its `validate_coverage`, and accept an unknown one only as null with a reason.
3. Build the mandatory rows from the packet, loads, direct reads and the expected rows of the coverage record that are not pending. Copy obligation IDs unchanged, also with ` → `. The strategy value never removes or satisfies a row. A coverage record of another project, task, boundary, role, phase, attempt or epoch never completes the reading.
4. Revalidate each supplemental receipt against role, attempt, epoch, its complete list of transfers, whole-file digest, dependencies and rule versions. Report one fixed reason for each rejection.
5. Split a handoff into the reviewer view and the withheld items. Keep the item kinds in the closed lists of the decision. Never show a receipt of the sender or an unknown kind. Open the later kinds only for a saved verdict of this reviewer with a matching live digest.
6. Decide the single optional lookup from blind assessment, the mandatory state, prior use and reservation, and return all applicable reasons in the fixed order. Every role outside the two working roles and every assessment value except `none` counts as blind.
7. Count every transfer ID once, report repeats, and list a cache discount separately only with verified evidence.
8. Write `scripts/check-context-boundary.py` with fixtures for all four boundaries.

## Acceptance Criteria
- With a fresh packet and one supplemental receipt, the mandatory rows are identical for the strategies `full` and `targeted`, and removing the packet receipt makes the decision incomplete for both. (covers: AC-01)
- A changed prohibition next to the read section, with the same section bytes and revision, rejects the receipt with `source_changed`. A higher epoch rejects it with `epoch_changed`. Unaffected receipts stay accepted. (covers: AC-03)
- A handoff with facts, versions, links, open questions, a conclusion, a hypothesis and an `advice` item gives the reviewer only the first four kinds and no hint of the others. A saved verdict with a current digest opens the later kinds, but never a sender receipt or an unknown kind. (covers: AC-07)
- Two transfers of the same bytes, the second served from cache, count as two deliveries and one repeat. The discount appears in its own list only with a matching evidence digest and never lowers the transmitted bytes. (covers: AC-08)
- `check_boundary` returns exactly the result fields of the decision for the boundaries entry, worker_start, continuation and decision, independent of the order of input lists. An unknown role or assessment gives `blind_assessment`, and an unknown boundary raises `ValueError`. (covers: interface:context-boundary)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-context-boundary.py` (target below 5 seconds)
- **Scenarios:**
  - AC-01 → With a fresh packet and one supplemental receipt, the mandatory rows are identical for the strategies `full` and `targeted`, and removing the packet receipt makes the decision incomplete for both.
  - AC-03 → A changed prohibition next to the read section, with the same section bytes and revision, rejects the receipt with `source_changed`. A higher epoch rejects it with `epoch_changed`. Unaffected receipts stay accepted.
  - AC-07 → A handoff with facts, versions, links, open questions, a conclusion, a hypothesis and an `advice` item gives the reviewer only the first four kinds and no hint of the others. A saved verdict with a current digest opens the later kinds, but never a sender receipt or an unknown kind.
  - AC-08 → Two transfers of the same bytes, the second served from cache, count as two deliveries and one repeat. The discount appears in its own list only with a matching evidence digest and never lowers the transmitted bytes.
  - context-boundary → `check_boundary` returns exactly the result fields of the decision for the boundaries entry, worker_start, continuation and decision, independent of the order of input lists. An unknown role or assessment gives `blind_assessment`, and an unknown boundary raises `ValueError`.
- **Edge cases:** empty lists, unknown coverage record, coverage with gaps, coverage of another scope, role in other letter case, unknown assessment after a valid verdict, receipt older than its transfer, section read in three pages, gap or wrong order between pages, same obligation ID for two roles, pending and disputed 051 rows, receipt of another role, missing or conflicting transfer, fact without a source reference, unknown item kind, verdict by another actor, verdict with a changed digest, lookup already used, exhausted reservation, discount without evidence, discount for an unknown transfer, sender receipt in a handoff, protective action with incomplete reading

### Deferred to the final check of the specification
Everything outside the quick command: the full contract validator, `scripts/check-context-tiering.py`, `scripts/check-context-pack.py`, `scripts/check-obligation-coverage.py`, `scripts/check-run-tests.py` and this suite on Python 3.12. The suite is registered by the integration leaf, so the completeness check of the test runner fails until then. Report these as not run.
