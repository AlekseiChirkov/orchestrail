## Goal
Stop a repeated provider request after any interruption unless nonapplication, a valid grant and an unchanged runtime are all proven.

## Context
- Dependencies: T-01 (interfaces recovery-record and recovery-decision), T-02 (interface runtime-pin)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact record and result shapes are in the parent state under Solution Design → Decision.
- Reason: The delivery controller is the only path for provider requests. It already blocks a second request while one is pending, but after confirmed nonapplication it asks for no new permission, and its attempt limit restarts with every session.
- Exclusive resources: none

Off-limits: No second coordinator, no blanket permission to retry, no change to provider authority and no wider repair concurrency. No change to the behavior of existing helper commands, delivery actions or records when the new field is absent. No upgrade of an old receipt, no restored repair attempt and no retry of an unknown outcome. No network, live data, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** An optional `recovery` part in the delivery actions, recovery records inside the delivery record, durable attempt counts, settlement by read-back, a fake receiver and the forced digest refresh.
- **Out of scope:** Provider permissions, merge planning, closure sweeps, the default attempt limit of ordinary deliveries, new transport code and the delivery workflow text.
- **Target files:** scripts/delivery_controller.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/recovery_provider_fixture.py, scripts/check-recovery-provider.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, tests/validator-runtime-oracle.py

## Steps
1. Pin the present behavior first: a second request is refused while one is pending, an applied effect is accepted by read-back, a replay writes nothing, and requests without the new part give the same record and answers.
2. Write the fake receiver in `scripts/recovery_provider_fixture.py`. It stores each submission with its effect ID and can lose a reply, refuse, time out, apply the effect or stop before it.
3. Add the optional `recovery` part to `begin-publication`, `confirm-unapplied`, `reconcile-publication` and `recover` with the recorded signatures in `scripts/delivery_controller.py` and `scripts/delivery-session.py`. Check its fields before any write.
4. Save the prepared recovery record in the same atomic write as the pending provider effect. Form the recorded provider identity in `request_identity` without target tip and tree, so a new plan keeps the request. Accept a null number for push and create only. Mark it uncertain before the request is returned.
5. Load the decision and measurement modules only when the part is present or the record already holds recovery operations. Keep `scripts/delivery_state.py` free of new imports, because copied dependency lists name its files.
6. Before a submission require an unchanged runtime, a valid unused submit grant and fewer than three saved attempts of this request. On a stop raise `RecoveryStop` and answer with the decision, which has the pending operation key and the next action.
7. Refuse a submission without the part when the delivery record holds an open or unapplied recovery operation for the same request, so an ordinary call cannot pass the guard. Refuse the command preview in the same case. With the part, read-back needs a valid read-back grant. Without it, read-back and settlement stay allowed under the present session authority.
8. Settle applied and verified-unapplied together with the pending effect at every place that clears it: `provider_pending`, `accept`, `replace_plan` and the external integration path. Keep recovery facts out of intent, receipts and report. If a crash separates two writes, the next read-back completes the record without a request. Do not touch the repair ledger.
9. Inspect each difference and refresh only the affected digests in the amendment, the exceptions, the source guard and the oracle, following `tests/fixtures/validator-runtime/README.md`. Calculate them on the tree of that moment, because 054 changes digests in the same files, and again after a replay on a new base. Leave the frozen baseline and the check identities unchanged.
10. If `scripts/check-retro-closure.py` is on the base, classify the field `recovery_operations` there by the steps above its table `UNCOMPARED`. That file then becomes a target of this leaf through a recorded amendment. Otherwise report it as open, because the specification that integrates second does it.

## Acceptance Criteria
- After a crash at each point between preparation and reply, the delivery record gives the intended target, payload digest, last verified reference and open obligations. (covers: AC-01)
- After a crash with an unknown outcome the receiver count stays unchanged over repeated resumes until authoritative nonapplication and a valid submit grant both exist. (covers: AC-05)
- When the receiver applied the effect and the reply is lost, read-back settles the record, the receiver holds exactly one effect, and a repeat writes nothing. (covers: AC-06)
- A confirmed unapplied operation with an expired, revoked or missing grant gives no submission in five resumed sessions, and the attempt limit of three holds across sessions and across a new plan on a later base. (covers: AC-10)
- An applied merge with a lost reply is settled by read-back after the session returns, with no new request and an unchanged repair ledger. (covers: AC-12)
- An expired grant after an interruption writes no new effect, and the answer contains the pending operation key. (covers: AC-13)
- With a changed runtime a new session refuses the submission, keeps the pending intent and still settles it through a valid read-back grant. (covers: AC-14)
- Records inside the delivery record validate, carry the provider identity and survive acceptance of the stage. (covers: interface:recovery-record)
- The controller submits only when the decision allows it, and settles only when the decision accepts the evidence. (covers: interface:recovery-decision)
- The controller measures the runtime itself before a submission and does not accept a state from the caller. (covers: interface:runtime-pin)
- Push and creation intents with a null number are valid in `request_identity`, `authorize_attempt` and `recovery_attempts`. Requests that differ only in the source branch or only in the action have different operation IDs. A null number for a retarget or merge, and a number for a push or creation, are refused. (covers: interface:provider-recovery)
- A creation keeps its operation ID, target and external reference after its number is known, the number appears only in the evidence, and a later merge of this pull request is another operation. A grant is accepted only for the target form of its request. (covers: interface:provider-recovery)
- Actions without the part give byte-identical answers and records apart from generated values. With the part the recorded signatures and answers apply, a further field of another module stays unchanged in the record, and the terminal report is equal with and without recovery records. The fixture reports exact submissions and effects for its readers. (covers: interface:provider-recovery)

## Test Plan
- **Level:** integration, contract, unit
- **Quick command:** `python3 -I -B scripts/check-recovery-provider.py` (target below 30 seconds)
- **Scenarios:**
  - AC-01 → After a crash at each point between preparation and reply, the delivery record gives the intended target, payload digest, last verified reference and open obligations.
  - AC-05 → After a crash with an unknown outcome the receiver count stays unchanged over repeated resumes until authoritative nonapplication and a valid submit grant both exist.
  - AC-06 → When the receiver applied the effect and the reply is lost, read-back settles the record, the receiver holds exactly one effect, and a repeat writes nothing.
  - AC-10 → A confirmed unapplied operation with an expired, revoked or missing grant gives no submission in five resumed sessions, and the attempt limit of three holds across sessions and across a new plan on a later base.
  - AC-12 → An applied merge with a lost reply is settled by read-back after the session returns, with no new request and an unchanged repair ledger.
  - AC-13 → An expired grant after an interruption writes no new effect, and the answer contains the pending operation key.
  - AC-14 → With a changed runtime a new session refuses the submission, keeps the pending intent and still settles it through a valid read-back grant.
  - recovery-record → Records inside the delivery record validate, carry the provider identity and survive acceptance of the stage.
  - recovery-decision → The controller submits only when the decision allows it, and settles only when the decision accepts the evidence.
  - runtime-pin → The controller measures the runtime itself before a submission and does not accept a state from the caller.
  - provider-recovery → Push and creation intents with a null number are valid in `request_identity`, `authorize_attempt` and `recovery_attempts`. Requests that differ only in the source branch or only in the action have different operation IDs. A null number for a retarget or merge, and a number for a push or creation, are refused.
  - provider-recovery → A creation keeps its operation ID, target and external reference after its number is known, the number appears only in the evidence, and a later merge of this pull request is another operation. A grant is accepted only for the target form of its request.
  - provider-recovery → Actions without the part give byte-identical answers and records apart from generated values. With the part the recorded signatures and answers apply, a further field of another module stays unchanged in the record, and the terminal report is equal with and without recovery records. The fixture reports exact submissions and effects for its readers.
- **Edge cases:** crash before the write, between the two writes, after the submission, after the reply and before settlement, retarget and merge actions, integration and closure stages, a moved base with a new plan, a merge that landed on a later tip, an external integration, a command preview, a used grant, a grant that another request used, two branches with one head, one branch with two bases, a branch name with `@` or `#`, a second attempt of a creation after proven nonapplication, a missing intent field, a session in recovery mode, ambiguous external reference, retry delay, record without recovery operations, abandonment while an operation is uncertain, disabled part after use

### Deferred to the final check of the specification
Full contract validator, `scripts/check-controller-step.py`, `scripts/check-repair-episode.py`, `scripts/check-scoped-verification.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-locks.py`, `scripts/check-delivery-workflows.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-retro-closure.py`, `scripts/check-retro-sweep.py`, `scripts/check-context-tiering.py`, `scripts/check-lint-instructions.py`, `scripts/check-inventory-amendment.py`, `scripts/check-run-tests.py` and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then. The new suites are registered in the last leaf, so the completeness check of `scripts/check-run-tests.py` reports them until then.
