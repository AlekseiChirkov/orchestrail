## Goal
Offer the review as one optional local command and workflow with a clear guide and registered fast suites.

## Context
- Dependencies: T-07 (guarded review operations)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: The public boundary and all shared files have one owner after the operations are accepted.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Command line of the review, local warning, workflow `/retro-review`, operating guide, script table, workflow list of the instruction suite, generated references and registration of seven suites.
- **Out of scope:** New operations, automatic dispatch, calls from other workflows, rules, always-on files, deployment and changes to `workflows/retro.md`.
- **Target files:** scripts/retro_review.py, scripts/check-retro-review.py, workflows/retro-review.md, docs/RETROSPECTIVE-REVIEW.md, docs/README.md, docs/PIPELINE.md, docs/USAGE.md, docs/reference/commands.md, docs/reference/manifest.json, scripts/README.md, scripts/check-lint-instructions.py, scripts/test-set.json, scripts/check-run-tests.py

## Steps
1. Extend `scripts/check-retro-review.py` with command and text checks and add `retro-review` to the workflow list of `scripts/check-lint-instructions.py`. Confirm that they fail first.
2. Add the command line to `scripts/retro_review.py`: `--policy`, one operation, `--input` and `--expected-head`. Refuse invalid arguments before a file is read.
3. Read inputs as private regular files with a size limit and without repeated keys. Print one canonical JSON record with the new head.
4. Print an escalation as the first line and as a short warning on the error stream before any write. Use exit code 0 for a finished operation, 1 for a visible gap or refusal, 2 for invalid input, 3 for an unknown effect and 4 for a finished operation with an escalation.
5. Write `workflows/retro-review.md` with Guard, roles, order of the operations, fresh critic with the packet only, separate experimenter and declared stops. Name the observer commands in their order: `claim`, `start-effect` before work that must not run twice, `settle-effect`, `save-result` and `acknowledge`. Use the front matter of a utility with step `-` and one `Invocation:` line.
6. State in the workflow that it never opens the run log and that a missing critic leaves the review unverified. State that the command has no verifier of economic evidence, so a trial stays undecided there and only a stated loss is reported as a warning. Do not start a trial, model call or escalation outside this host.
7. Write `docs/RETROSPECTIVE-REVIEW.md` with the depth table, roles, budgets, manual trial register, audit, limits of a local record, separate approvals and rollback. Link it from `docs/README.md`.
8. Name `/retro-review` in `docs/PIPELINE.md` and in sections 7 and 9 of `docs/USAGE.md`. New lines are allowed there only below line 289, whose number the identity ledger pins, and above it only a text inside an existing line. Extend the table in `scripts/README.md`.
9. Extend the closed lists of `scripts/check-lint-instructions.py` that the new text touches: names of utilities, protected stop lines and citations of mapped rules. Avoid retired command names, because the digest of their map is pinned. Record each change as `tdd: test amended`.
10. Register `retro-triage`, `retro-assessment`, `retro-trials`, `retro-audit`, `retro-summary`, `retro-journal` and `retro-review` in `scripts/test-set.json` and in the ordered list and starting values of `scripts/check-run-tests.py`, after the last unit that is then in the list.
11. Regenerate the references with `python3 -I scripts/gen-docs.py --write` and confirm with `--check`. Run `python3 -I scripts/check-run-tests.py DeliveredDefinitionTest`.
12. Disable the policy, review one fixture by hand with the saved decisions as input and show that every saved byte is unchanged.

## Acceptance Criteria
- With an unwritable journal the command still prints the critical finding first, warns on the error stream and exits with 3, and it opens no connection. (covers: AC-05)
- The command reaches every operation with the bytes of the direct call and maps each refusal to its documented exit code. Without an enabled policy it writes nothing, and a settled trial stays `undecided` because the command supplies no verifier. (covers: interface:review-operations)
- The workflow keeps the seal before the draft, names each stop, reads no log store and is listed in the instruction suite, the references and the guide.
- The seven suites are registered once as nonexclusive units with one slot and 96 MiB, and every example of the guide is accepted by the command.
- After the policy is disabled the manual review of the same fixture reaches the same conclusion, and all earlier records keep their bytes.

## Test Plan
- **Level:** integration, contract, smoke
- **Quick command:** `python3 -I -B scripts/check-retro-review.py` (target below 20 seconds for the whole suite)
- **Scenarios:**
  - AC-05 → With an unwritable journal the command still prints the critical finding first, warns on the error stream and exits with 3, and it opens no connection.
  - review-operations → The command reaches every operation with the bytes of the direct call and maps each refusal to its documented exit code. Without an enabled policy it writes nothing, and a settled trial stays `undecided` because the command supplies no verifier.
  - Boundary → The workflow keeps the seal before the draft, names each stop, reads no log store and is listed in the instruction suite, the references and the guide.
  - Boundary → The seven suites are registered once as nonexclusive units with one slot and 96 MiB, and every example of the guide is accepted by the command.
  - Boundary → After the policy is disabled the manual review of the same fixture reaches the same conclusion, and all earlier records keep their bytes.
- **Edge cases:** missing option, repeated option, linked input file, oversized input, unknown operation, closed output stream, disabled policy with `status`, wrong expected head, escalation together with a refusal

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py`, `scripts/check-gen-docs.py`, `scripts/check-deploy-skills.py`, `scripts/check-install.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-delivery-cost.py`, the suites of the observer and of the economic protocol, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
