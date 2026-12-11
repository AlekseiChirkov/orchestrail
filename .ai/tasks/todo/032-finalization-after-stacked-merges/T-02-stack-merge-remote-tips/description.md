## Goal
Post-merge assessment accepts a remote branch tip that is a stack-merge head as the candidate's `expected_remote_tip`, plans the remote deletion with a lease on it while recovery stays on original tips, keeps a journal-bound stack-merge tip valid only while C-1 conditions 2–6 hold, and otherwise refuses with `remote-tip-changed` plus the C-2 phrase.

## Context
- Dependencies: T-01 (C-1 evaluation and `stack_merge_heads`).
- Constraints: spec REQ-02, REQ-07..REQ-11, REQ-12, REQ-21, REQ-22, REQ-23, DM-1 (remote entry first), C-1, C-2; journal bindings are never rewritten; local deletion, `expected_tip` and `recovery_command` stay on the original tip.
- Reason: the remote-tip path, the lease and journal-bound reassessment are one acceptance cluster separate from pull request heads and from the hook.

Off-limits: `scripts/finalization_recovery.py`, recovery pack contents and commands, pre-review, `scripts/validate-contracts.sh`, recorded audit fields.

## Scope
- **In scope:** the remote checks in `assess` (`scripts/finalization_evidence.py:1713-1715`): first observation without a journal accepts a stack-merge tip; journal-bound tip differing from the original tip re-checked against C-1 conditions 2–6 when the live tip equals it or is absent; `remote` entry in `stack_merge_heads` following the bound `expected_remote_tip`; the remote deletion action leasing `expected_remote_tip`; tests for AC-02, AC-03 (remote clause), AC-04, AC-06, AC-10, AC-13, AC-20, AC-21.
- **Out of scope:** pull request head acceptance (T-01); hook verification (T-03); documentation (T-04).
- **Target files:** `scripts/finalization_evidence.py`, `scripts/check-phase-finalize.py` (and the workflow suite only if a Final Verification fixture is needed).

## Steps
1. Extend the F-1 fixture with a bare `origin` holding `main` and the stack branches at their last merge tips; add the two-repository variant of AC-10 and the second-clone variant of AC-20.
2. Write the RED tests for AC-02, AC-03 (remote clause), AC-04, AC-06, AC-10, AC-20, AC-21 and the guard AC-13; observe each RED test fail for its stated reason.
3. Without a journal binding, evaluate a differing live remote tip with C-1 (conditions 2–6); accept it as `expected_remote_tip` or refuse with `Remote <ref> has unrelated work; <phrase>`.
4. With a journal binding that differs from the original tip, keep the existing live-tip mismatch refusal; when the live tip equals the binding or is absent, re-check conditions 2–6 and refuse with the REQ-08 reason on failure.
5. Add the `remote` entry (reference `refs/heads/<branch>`) before pull request entries; keep `expected_tip`, local deletion and `recovery_command` on the original tip; confirm recovery plans and packs are unchanged.
6. Run the three finalization suites in full; all existing tests pass unmodified.

## Acceptance Criteria
- AC-02: F-1 with remote, no journal — `prepare` leases `m2`, `m3`, `t3`; each remote action `expected_tip` equals its lease; every candidate `expected_tip` and `recovery_command` name the original tip; `recovery_actions[0].tips` is `[t1, t2, t3]`; T-01 has a `remote` entry `refs/heads/feat/delivery` with `head_sha` m2.
- AC-03 (remote clause): `feat/delivery` at `m2'` without Final Verification — `remote-tip-changed` containing `has unrelated work; unrecorded commit <u>`.
- AC-04: non-candidate merge `mo` — `remote-tip-changed` containing `merge <mo> brings in no other recorded branch`.
- AC-06: squash commit and fast-forward variants — each `remote-tip-changed` containing `head is not a merge-only first-parent descendant of the recorded tip`.
- AC-10: two repositories, merge `mc` bringing in another repository's tip — `remote-tip-changed` containing `merge <mc> brings in no other recorded branch`.
- AC-13 (guard): journal bound at original tips, remote moved to `m2` — `record` blocked with `remote-tip-changed`.
- AC-20: remote tip object absent locally — `remote-tip-changed` containing `head object is unavailable`.
- AC-21: (a) `record` with remote unchanged — `recorded`, remote deletion receipt unsatisfied, `remote` entry for `m2` kept; (b) remote ref deleted — `recorded`, receipt satisfied, entry kept; (c) journal rewritten to lease `t2` with the live remote at `t2` — `remote-tip-changed`.

## Test Plan
- **Level:** integration (disposable repositories with bare remotes through the helper CLI).
- **Scenarios:**
  - Each criterion above → its exact status, refusal code, reason substring, lease, action or field values.
- **Edge cases:** journal-bound versus first observation, deleted remote ref, object missing locally, multi-repository isolation, unchanged recovery data.
