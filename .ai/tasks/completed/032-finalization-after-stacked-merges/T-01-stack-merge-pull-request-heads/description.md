## Goal
Post-merge assessment accepts a merged pull request whose hosted head is a stack-merge head of the candidate under rule C-1, reports it in the new candidate field `stack_merge_heads`, and otherwise refuses with `pr-head-mismatch` plus the C-2 phrase of the first failed condition.

## Context
- Dependencies: none.
- Constraints: spec `.ai/specs/032-finalization-after-stacked-merges.md` REQ-01..REQ-06, REQ-12, REQ-13, REQ-22, REQ-24, REQ-25, C-1, C-2, DM-1; only local read-only Git reads through the existing allowlist (`scripts/finalization_evidence.py:55-68`); Python 3.11+ standard library; no new refusal code, CLI option or hosted read.
- Reason: the C-1 rule and the pull request head path form one coherent acceptance cluster in the helper; the remote-tip path (T-02) and the hook (T-03) build on this rule.

Off-limits: pre-review behaviour (`pre_review`, `check_pr_head` as used there), `scripts/finalization_recovery.py`, `workflows/finalization.md`, `scripts/validate-contracts.sh`, recorded `commits:`/`base_commit:`/`pr:`/`delivery_heads` data, the `branch-tip-changed` check.

## Scope
- **In scope:** a C-1 evaluation function in `scripts/finalization_evidence.py` (conditions 1–6, first-failure phrase, chain merges and brought-in branches computed from candidates of the same repository entry); applying it in `assess` to each actual pull request receipt behind the Final Verification record (`:1732-1734`); `stack_merge_heads` on every candidate of a post-merge assessment (empty list when none; pull-request entries in `pr_receipts` order); tests for AC-01, AC-03 (pull request clause), AC-05, AC-07, AC-08, AC-09, AC-14, AC-15, AC-19.
- **Out of scope:** remote tip acceptance and the remote deletion lease (T-02); hook changes (T-03); documentation and coverage baseline (T-04).
- **Target files:** `scripts/finalization_evidence.py`, `scripts/check-finalization-workflow.py` and/or `scripts/check-phase-finalize.py` (tests and Final Verification fixture helpers).

## Steps
1. Build fixture F-1 (spec Acceptance Criteria preamble) with fake `MERGED` receipts and a Final Verification record, reusing the workflow suite's `record_verification` and `final_verification_receipt` helpers or moving them to the shared fixture.
2. Write the RED tests for AC-01, AC-03 (with Final Verification, no remote), AC-05, AC-07, AC-08, AC-09, AC-15 and AC-19, and the guard test AC-14; observe each RED test fail for its stated reason.
3. Implement C-1 as one function returning either the accepted entry data (chain merges, brought-in branches) or the first failed condition with its C-2 phrase, using `rev-parse`, `rev-list --first-parent --parents`, `rev-list --topo-order --parents ... --not ...` and `merge-base --is-ancestor`.
4. In the `assess` receipt loop, keep `check_pr_head` semantics for equal heads; for a differing head with matching `head_ref`, accept a stack-merge head and append a `pull-request` entry, otherwise refuse with `pr-head-mismatch`, the existing reason text, `; ` and the phrase.
5. Initialize `stack_merge_heads` to `[]` on every candidate of a post-merge assessment; leave pre-review output without the field.
6. Run the three finalization suites in full; all existing tests pass unmodified.

## Acceptance Criteria
- AC-01: F-1 with a Final Verification record and no remote — `inspect` is `ready`; every `integration_method` is `ancestry`; T-01 `stack_merge_heads` is one `pull-request` entry with `head_sha` m2, `chain_merges` [m2], `brought_in` ["feat/next", "feat/third"]; T-02 one entry `head_sha` m3, `brought_in` ["feat/third"]; T-03 `[]`.
- AC-03 (pull request clause): unrecorded single-parent `u` under `m2'` — blocked with `pr-head-mismatch` whose reason contains `unrecorded commit <u>`.
- AC-05: three-parent `x` as T-01 head — `pr-head-mismatch` containing `head is not a merge-only first-parent descendant of the recorded tip`.
- AC-07: head `m2` not in `main` — `pr-head-mismatch` containing `head is not reachable from integration`.
- AC-08: receipt `CLOSED` with head `m2` — `pr-head-mismatch` containing `pull request is not merged`.
- AC-09: mixed stack — `ready`; only T-02 has an entry; T-01 and T-03 have `[]`.
- AC-14 (guard): pre-review with `OPEN` receipts and T-01 head `m2` — blocked with `pr-head-mismatch`.
- AC-15: F-1 without Final Verification and without remote — `ready`, every `stack_merge_heads` is `[]`, task `state.md` bytes unchanged, each `original_tip` equals its last recorded commit.
- AC-19: (a) unrecorded metadata commit `d` without a delivery head — `pr-head-mismatch` for T-01 containing `m2` and `unrecorded commit <d>`; (b) with `feat/third` at `d` and the delivery head entry — `ready`, T-03 `original_tip` is `d`.

## Test Plan
- **Level:** integration (disposable Git repositories driven through the helper CLI with controlled-fixture receipts).
- **Scenarios:**
  - Each criterion above → its exact status, refusal code, reason substring or field values.
- **Edge cases:** boundary of first-parent walk (head equals original tip → not advanced), octopus merge, missing integration ancestry, non-merged state, metadata commit with and without delivery head, mixed advanced and exact heads.
