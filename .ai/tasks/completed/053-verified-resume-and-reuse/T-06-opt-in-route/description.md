## Goal
Offer the recovery path behind one switch, apply the same external-effect guard by hand when the helper is missing, and prove both over all interruption points.

## Context
- Dependencies: T-03 (interface recovery-journal), T-04 (interface provider-recovery), T-05 (interface resume-projection)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact record and result shapes are in the parent state under Solution Design → Decision.
- Reason: The command, the instructions and the shared registration depend on all finished parts, and only here can the parts be tested together.
- Exclusive resources: none

Off-limits: No second coordinator, no blanket permission to retry, no change to provider authority and no wider repair concurrency. No change to the behavior of existing helper commands, delivery actions or records when the new field is absent. No upgrade of an old receipt, no restored repair attempt and no retry of an unknown outcome. No network, live data, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** The command `scripts/recovery.py`, the switch in the resume path of `/spec-run`, the manual guard, guidance, registration of all new suites and the end-to-end interruption tests.
- **Out of scope:** A default change, an automatic retry, changes to the delivery workflow, a second mutation path, live operation and deployment.
- **Target files:** scripts/recovery.py, scripts/check-recovery.py, rules/contract-checkpoint-manual.md, workflows/spec-run.md, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md, docs/VERIFIED-RECOVERY.md, docs/README.md, docs/USAGE.md, docs/reference/commands.md, docs/reference/manifest.json, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py

## Steps
1. Add `scripts/recovery.py` with `pin`, `prepare`, `check`, `resume` and `decide`. It prints one JSON object. Exit 0 means reuse, rerun or a completed read, 1 means stop, 2 means invalid input and 3 means that a needed part is unavailable.
2. Add the switch `ORCHESTRAIL_VERIFIED_RECOVERY` to the resume part of `workflows/spec-run.md`. Only the value `on` uses the command at entry, worker creation and resume. Every other value keeps the present text path.
3. Add a section `## External effects` to `rules/contract-checkpoint-manual.md`. Before a push, pull request, merge or other external action the manual route reads the saved intent and the live state. With an unavailable helper and an ambiguous earlier action it stops, names the operation and issues nothing.
4. State in the same section that the native route has the same two-launch limit, spends no repair slot twice and needs a current grant for a repeated action.
5. Write `docs/VERIFIED-RECOVERY.md` with setup, records, decisions, grants, trust limits, private data and rollback. Link it from the documentation pages and the script index.
6. Regenerate the command reference and manifest with `scripts/gen-docs.py --write`.
7. Register the six new suites in `scripts/test-set.json` and in the pinned order of `scripts/check-run-tests.py` with provisional values.
8. Test an interruption before and after each saved write and each request with real parts, a disposable repository and the fake receiver. Count submissions and check launches.
9. Compare enabled and disabled runs on the same frozen inputs without times and generated IDs. Turn the switch off and prove that safe checks run again and unsettled effects stay pending. Compare tracked input digests before and after.
10. Refresh only the digests that the changed workflow text affects, after inspection of each difference. Calculate them on the tree of that moment. Check that the field `recovery_operations` is classified in the field tests of 054 when that suite is on the base, and report it as open otherwise. Return the architecture rows and the recalculated file count as knowledge deltas.

## Acceptance Criteria
- For an interruption at each saved step of a worker, check and provider operation, resume returns the last verified reference and the open obligations. (covers: AC-01)
- End to end, an unchanged published check is reused with no check process, and the instructions still start the independent review. (covers: AC-02)
- With the helper unavailable and an ambiguous earlier action, the command returns no decision with exit 3, and the manual rule tells the coordinator to stop without the action, including push and pull request creation. (covers: AC-08)
- An applied merge with a lost reply and one repair left is settled after the quota returns with one effect, no new request and one repair left. (covers: AC-12)
- After an upgrade with an unchanged manifest and a moved helper or changed profile, a new worker gets no reuse and no submission, the pending intent stays, and an authorized read-back settles it. (covers: AC-14)
- The command reads and writes the journal only through its functions, and equal retries return the saved result while inputs and policy stay valid. (covers: interface:recovery-journal)
- The enabled path sends each request through the delivery controller only, and the disabled path gives the same normalized delivery result as before. (covers: interface:provider-recovery)
- `resume` prints the projection unchanged, and no output of it is accepted as a grant. (covers: interface:resume-projection)
- Records of worker, check and provider operations written by different parts validate with one function and join without a second format. (covers: interface:recovery-record)
- At every interruption point the check, provider and resume parts report the same decision for the same record and facts. (covers: interface:recovery-decision)
- `pin` creates the only pin of a run, and checks, provider operations and the command compare with the same pin digest. (covers: interface:runtime-pin)

## Test Plan
- **Level:** integration, contract, smoke
- **Quick command:** `python3 -I -B scripts/check-recovery.py` (target below 30 seconds)
- **Scenarios:**
  - AC-01 → For an interruption at each saved step of a worker, check and provider operation, resume returns the last verified reference and the open obligations.
  - AC-02 → End to end, an unchanged published check is reused with no check process, and the instructions still start the independent review.
  - AC-08 → With the helper unavailable and an ambiguous earlier action, the command returns no decision with exit 3, and the manual rule tells the coordinator to stop without the action, including push and pull request creation.
  - AC-12 → An applied merge with a lost reply and one repair left is settled after the quota returns with one effect, no new request and one repair left.
  - AC-14 → After an upgrade with an unchanged manifest and a moved helper or changed profile, a new worker gets no reuse and no submission, the pending intent stays, and an authorized read-back settles it.
  - recovery-journal → The command reads and writes the journal only through its functions, and equal retries return the saved result while inputs and policy stay valid.
  - provider-recovery → The enabled path sends each request through the delivery controller only, and the disabled path gives the same normalized delivery result as before.
  - resume-projection → `resume` prints the projection unchanged, and no output of it is accepted as a grant.
  - recovery-record → Records of worker, check and provider operations written by different parts validate with one function and join without a second format.
  - recovery-decision → At every interruption point the check, provider and resume parts report the same decision for the same record and facts.
  - runtime-pin → `pin` creates the only pin of a run, and checks, provider operations and the command compare with the same pin digest.
- **Edge cases:** unset, empty, `off` and unknown switch values, missing sibling module, missing interpreter, unwritable journal, unauthorized path, malformed input, timeout, switch turned off with a pending effect, repository path with spaces, no network access

### Deferred to the final check of the specification
Full contract validator, `scripts/check-controller-step.py`, `scripts/check-repair-episode.py`, `scripts/check-scoped-verification.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-locks.py`, `scripts/check-delivery-workflows.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-retro-closure.py`, `scripts/check-retro-sweep.py`, `scripts/check-context-tiering.py`, `scripts/check-lint-instructions.py`, `scripts/check-inventory-amendment.py`, `scripts/check-run-tests.py` and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then. Run only `DeliveredDefinitionTest` of `scripts/check-run-tests.py` in this leaf.
