## Goal
Build isolated CLI, registry, policy parsing and disposable R1 fixtures. Verify append-only ledger grammar and saved evidence. Bind open and classify to actual review, obligations, notes and committed frozen paths. Exercise refusal, reopen, conservative overrides and mixed history.

## Context
- Dependencies: —. Read the task spec at .ai/specs/019-local-repair-and-escalation.md for exact schemas and caller semantics. C-1 through C-3 and C-11 apply throughout.
- Exclusive resources: none
- Constraints: Preserve every earlier assertion. Extend the same helper and unittest suite incrementally. Use only standard library and disposable fixtures. Never touch real Git state in tests.
- Purpose: Verify episode eligibility within the sequential repair policy.

## Scope
- **In scope:** Build isolated CLI, registry, policy parsing and disposable R1 fixtures. Verify append-only ledger grammar and saved evidence. Bind open and classify to actual review, obligations, notes and committed frozen paths. Exercise refusal, reopen, conservative overrides and mixed history. Include C-4 split rules where required. Return shared knowledge changes to the parent.
- **Out of scope:** Other leaves, parallel admission, changing test expectations, real external calls. The final leaf may refresh only the five approved guard digests per REQ-68.
- **Target files:** scripts/repair-episode.py, scripts/check-repair-episode.py

## Steps
1. Build isolated CLI, registry, policy parsing and disposable R1 fixtures.
2. Verify append-only ledger grammar and saved evidence.
3. Bind open and classify to actual review, obligations, notes and committed frozen paths.
4. Exercise refusal, reopen, conservative overrides and mixed history.

## Acceptance Criteria
- AC-08 (REQ-16, REQ-17) — Given R1, `open` exits 0 with an `OPENED` line naming `#1` and the record digest; given the DM-8 entry replaced by `verification: review T-01 check none — unavailable`, `open` exits 1 `review-unavailable`; given one byte of the record changed, exit 1 `review-invalid`.
- Require episode eligibility to satisfy all enumerated scenarios with exactly the stated outputs and no other effects. (covers: AC-08, AC-09, AC-10, AC-11, AC-12, AC-13, AC-29, AC-38, AC-39, AC-42, interface:eligibility)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-08 (REQ-16, REQ-17) — Given R1, `open` exits 0 with an `OPENED` line naming `#1` and the record digest; given the DM-8 entry replaced by `verification: review T-01 check none — unavailable`, `open` exits 1 `review-unavailable`; given one byte of the record changed, exit 1 `review-invalid`.
  - AC-09 (REQ-18, REQ-19) — Given an open episode, `open` exits 1 `episode-open`; given a closed `exhausted` episode with the same contract digest, `open` exits 1 `reopen-required`, and after a DM-4 `repair-reopen: T-01.E1 — owner fixed the test data (source: user)` line it exits 0 with `prior T-01.E1`; given a record with a different contract digest, it exits 0 without a decision.
  - AC-10 (REQ-20, REQ-21) — Given a valid draft, `classify` prints `eligible: true`, a `CLASSIFIED` line with `eligible yes`; given no draft, a draft naming `#2`, or a draft omitting `T-01/F1`, `eligible: false` with reason `draft-invalid` and exit 0.
  - AC-11 (REQ-22) — Given the finding with severity `critical`, or obligation `INV-1`, or an obligation with risk `security`, the effective class is `hard-stop`; with risk `uncertain`, or a location `src/b.py`, it is `contract-divergence`; each with `eligible: false`, `class-ineligible` and the override code listed.
  - AC-12 (REQ-23, REQ-24, REQ-25) — Given `AC-2` changed to `unverified`, reason `unlinked-obligation`; given a second finding with status `owner-decision`, `owner-decision-pending`; given `atomic-tests: n-a` and `new-test`, or a `tdd: characterize — ` note and `new-test`, or `frozen-test` naming `tests/test_z.py::test_x` (a path outside the frozen set), `reproduction-invalid`.
  - AC-13 (REQ-26, REQ-28) — Given an ineligible classification, `classify` prints `close_line` `- T-01.E1 | closed | ineligible | <first reason>`; given the rule, it holds the C-5 `Class B:` verbatim line; and `close --terminal ineligible --detail intent-unresolved` exits 0.
  - AC-29 (REQ-61) — Given a ledger line with an extra field, two `## Repair Episodes` headings, a `DISPATCHED` line before its `RESERVED`, or a contract file whose SHA-256 differs from its line, every subcommand except `version` and `check-policy` exits 1 `ledger-invalid`.
  - AC-38 (REQ-42, REQ-49) — Given R1 with the `commits:` value `<C1> test: f returns two, three and four, <C2> feat: f returns two` (a summary with commas) and abbreviated 12-character shas, the frozen set is `[tests/test_a.py]`; given a piece `zz test: x` as the first piece, `reserve` exits 1 `commits-invalid`. Full bare C1 and C2 IDs and mixed bare and legacy entries freeze the same paths. A legacy `feat` label hiding C1 fails with `commits-invalid`.
  - AC-39 (REQ-41, REQ-42, REQ-25) — Given an R1 variant whose C2 also edits `tests/test_a.py`, the frozen set contains `tests/test_a.py` and `allowed_paths` does not; given a variant whose C1 also adds the stub `src/c.py` that C2 implements and a finding located only in `src/c.py`, the frozen set contains `src/c.py` and `classify` reports `eligible: false` with `frozen-location`.
  - AC-42 (REQ-25, REQ-20) — Given R1 with `T-01/F1` reclassified `test-missing` with a `coverage` reproduction and located only at `tests/test_a.py`, `classify` reports `eligible: true`; given a `local-defect` finding with an empty `locations` list, `eligible: true`; given a `local-defect` finding located only at `tests/test_a.py`, `eligible: false` with `frozen-location`.
- **Command:** python3 -I scripts/check-repair-episode.py
