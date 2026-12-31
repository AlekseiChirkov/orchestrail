## Goal
Store review records in one private order that no regular operation can change, insert into or repeat.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: Order, durability and concurrent writers are a storage question with their own failure points.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Record `journal_record`, chain check, append, equal retry, revision order, time order, damage report and head digest.
- **Out of scope:** Meaning of record kinds, policy, locks across several commands, repair, deletion and external anchoring.
- **Target files:** scripts/retro_journal.py, scripts/check-retro-journal.py

## Steps
1. Create `scripts/check-retro-journal.py` with a temporary private directory, an injected time and injected failures.
2. Open an absolute directory with mode 0700 that belongs to the user, outside every Git directory and every log store. Reuse the existing directory and store checks, and turn `Blocked` and `OSError` into `journal_unavailable`.
3. Read the files in number order. Check name, size, exact fields, sequence, predecessor digest and time order. Any gap, foreign file or changed byte gives `journal_damaged` and refuses every write. Ignore only an empty private regular file with the exact name of a staging file.
4. Return the records with their digests and the current head. An empty directory has the head null.
5. Append one record with the next number and the digest of the previous one through the existing publication helpers, which never replace a file. Synchronize the directory before reporting success.
6. Return `unchanged` for an equal kind, key, revision and body, `conflict` for another body and `stale_revision` for a revision that is not the next one.
7. Return `stale_head` when the expected head differs or another writer took the number, and `clock_earlier` for a time before the last record. Write nothing in both cases.
8. Test each write boundary with an injected failure and two processes that append at once.

## Acceptance Criteria
- Records come back in the order of their numbers, each names the digest of its predecessor, and a changed, removed, swapped or added file in the middle is reported and refuses writes. (covers: interface:review-journal)
- Of two concurrent writers with one expected head exactly one succeeds, and the other gets `stale_head` without a write.
- After a failure at each boundary the directory holds either the old or the new complete chain, and an equal retry returns the saved record. A staging file that the failure leaves is ignored, and a file with a similar name is damage.
- A removed last record is not visible in the chain itself and is detected as soon as the caller supplies the earlier head.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-retro-journal.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - review-journal → Records come back in the order of their numbers, each names the digest of its predecessor, and a changed, removed, swapped or added file in the middle is reported and refuses writes.
  - Boundary → Of two concurrent writers with one expected head exactly one succeeds, and the other gets `stale_head` without a write.
  - Boundary → After a failure at each boundary the directory holds either the old or the new complete chain, and an equal retry returns the saved record. A staging file that the failure leaves is ignored, and a file with a similar name is damage.
  - Boundary → A removed last record is not visible in the chain itself and is detected as soon as the caller supplies the earlier head.
- **Edge cases:** link instead of a directory or file, foreign owner or mode, full disk, empty file, oversized record, unknown version, directory in a repository or log store, equal time, revision 1 twice, a list, number, null, boolean or nested object in place of each container, key and ID, a boolean as a count, a repeated key, a lone surrogate, a change of the input after the call, rows in reversed order

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py`, `scripts/check-gen-docs.py`, `scripts/check-deploy-skills.py`, `scripts/check-install.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-delivery-cost.py`, the suites of the observer and of the economic protocol, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
