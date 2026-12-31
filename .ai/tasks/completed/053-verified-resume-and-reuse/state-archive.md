# state-archive — 053-verified-resume-and-reuse

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
After an interruption the coordinator knows what was started, reuses a check only on valid evidence and never repeats an external request whose outcome is unknown or whose permission is gone. Existing helpers, records and default behavior stay unchanged.

### Affected Parts
- `scripts/recovery_decision.py`, `scripts/recovery_runtime.py`, `scripts/recovery_records.py`, `scripts/recovery_resume.py` and `scripts/recovery.py` (new) hold the record, measurement, journal, projection and command.
- `scripts/delivery_controller.py`, `scripts/delivery_state.py` and `scripts/delivery-session.py` gain an optional recovery part.
- `scripts/recovery_provider_fixture.py` and six `scripts/check-recovery*.py` suites (new) hold the fake receiver and the checks.
- `rules/contract-checkpoint-manual.md` and `workflows/spec-run.md` gain the manual guard and the switch.
- `scripts/test-set.json`, `scripts/check-run-tests.py`, `scripts/README.md`, `docs/VERIFIED-RECOVERY.md` (new), `docs/README.md`, `docs/USAGE.md` and generated references register and describe the parts.
- The source-guard files under `tests/fixtures/validator-runtime/` and `tests/validator-runtime-oracle.py` pin digests of changed sources.

### Requirement Status
- REQ-01 — partly met. Worker attempts (`scripts/controller-step.py:1383`) and pending provider effects (`scripts/delivery_controller.py:1134-1168`) are saved first. A check publishes its receipt only after the run (`scripts/scoped_verification_engine.py:2060-2106`). The attempt record holds no obligations, budget, pin or lineage.
- REQ-02 — met by `scripts/scoped_verification_engine.py:1980-2020`. Characterize.
- REQ-03 — partly met. Inputs bind tree, worktree, environment, command, shell and platform (`:1339-1366`), not ignored files, external tools, policy, requirements or runtime. The two-launch limit is prose in `rules/contract-verification.md`.
- REQ-04 — met for damaged and conflicting receipts (`:1608`, `:1980`), and `recheck_plan` (`:938`) widens the scope. Characterize. The block at the launch limit is prose.
- REQ-05 — met for a pending request (`scripts/delivery_controller.py:1049-1056`, `:1170-1187`). Permission for a retry is not asked.
- REQ-06 — met by `scripts/delivery_controller.py:1189-1230` and `:1311`. Characterize.
- REQ-07 — met for repair slots (`scripts/repair-episode.py:650`, `:669`, `:1353`). Characterize. The attempt limit for provider requests (`scripts/delivery_controller.py:62`, `:1161`) lives in memory and restarts with each session.
- REQ-08 — partly met. `rules/contract-checkpoint-manual.md` does not mention external effects.
- REQ-09 — missing in code. No launch or change counter exists.
- REQ-10 — missing. Confirmed nonapplication is enough for a new request.
- REQ-11 — met for checkpoints by event IDs with a role. Characterize. Provider keys have no role.
- REQ-12 — partly met. The pending effect survives and the repair ledger is independent, but no test joins them.
- REQ-13 — missing. No grant and no expiry exist.
- REQ-14 — missing. `scripts/runtime-qualification.py` covers only the identity of one runtime.

### Codebase Analysis
- `scripts/delivery_controller.py` — clocks are injectable, pending effects are exclusive, and settlement ends in `accept`, which clears all pending effects.
- `scripts/delivery_state.py` — keeps unknown record fields, writes atomically with `replace_durably`, and is copied by name in `scripts/check-context-tiering.py:3336` and `scripts/check-lint-instructions.py:2612`. A new import there would break these copies.
- `scripts/delivery_locks.py` and `scripts/atomic_filesystem.py` — short locks, private opening and publication without replacement.
- `scripts/scoped_verification_engine.py` — the run result gives action, receipt, refusal reasons and evidence. Errors give the start fact.
- `scripts/controller-step.py` — closed attempt fields, so new facts cannot be added there without a new schema.
- `scripts/repair-episode.py` — `status` returns used slots, limits and the next action.
- `scripts/check-delivery-integration.py` — disposable repositories and a played provider for tests.
- `scripts/run-tests.py` and `scripts/check-run-tests.py` — each tracked `scripts/check-*.py` must be a unit, and the unit order is pinned.
- `tests/fixtures/validator-runtime/` — pins digests of the three changed delivery files and `workflows/spec-run.md`. `scripts/delivery_state.py` is also in the inventory amendment, partly with line numbers.
- CodeGraph was unavailable for this worktree (`scope-unverified`), so relationships were checked by direct search.
- Focused runs: the provider probe passed with 1 test in 7.7 seconds and showed the missing permission. Four selected tests of `scripts/check-scoped-verification.py` passed in 4.2 seconds. A probe of the launch limit was not run.

### Open Questions
None


## Archived Solution Design — Variants
- V1. Keep all present sources and add small modules: a pure record and decision, a runtime measurement, a private journal around the verification helper, an optional part in the delivery controller and a read-only projection. Advantages: legacy bytes stay equal, one atomic write for provider intent and pending effect, parallel work on separate files. Disadvantage: records live in two places. Risk: an ordinary call could pass the guard, covered by the refusal in the controller.
- V2. Extend the closed formats of checkpoints, receipts and repair ledger with the new fields. Advantage: no new store. Disadvantages: every saved receipt becomes invalid, and strict readers refuse old and new records alternately. Risk: a stronger claim for old evidence.
- V3. One new operation store and coordinator for all workers, checks and requests. Advantage: one place to read. Disadvantages: it needs a transaction between the store and the delivery record, and the specification excludes a new coordinator. Risk: two sources disagree about a sent request.


## Archived Solution Design — Rejected
- V2 breaks strict readers and existing receipts.
- V3 is outside the scope and adds a crash window between two stores.
- Prose rules alone cannot count launches, compare a runtime or keep a permission check across sessions.
