## Goal
The git-rails hook grants the finalization exception for a planned remote deletion leasing a stack-merge tip only after independently establishing C-1 conditions 2–6 from the bound journal's candidates and local read-only Git, within 4 + N added reads per evaluation, and grants nothing on any failure.

## Context
- Dependencies: T-02 (journals that bind a stack-merge `expected_remote_tip`).
- Constraints: spec REQ-14..REQ-17, REQ-28, C-4, NFR hook time (`GIT_READ_SECONDS` 2.0, `WALL_CLOCK_SECONDS` 5.0, no new limit), A-13, A-17, A-19; the hook never reads `stack_merge_heads`, receipts or other journal classifications as evidence; no network read; no per-decision cache.
- Reason: the hook is a separate enforcement component with its own suite and trust boundary.

Off-limits: the hook receipt field set and protocol, local deletion decisions, remote deletions whose `expected_remote_tip` equals the original tip, recovery pack binding, every non-finalization rule.

## Scope
- **In scope:** the remote deletion branch of `finalization_bound` (`hooks/git_rails.py:3406-3417`): accept `tip == original` or a verified stack-merge tip; match the planned row's `expected_tip` against `expected_remote_tip` for remote deletions; evaluate C-1 only for the candidate whose planned command equals the invocation, with the journal's `integration.tip`; tests for AC-11, AC-12, AC-22, AC-23.
- **Out of scope:** helper assessment (T-01, T-02); documentation (T-04).
- **Target files:** `hooks/git_rails.py`, `scripts/check-finalization-safety.py`.

## Steps
1. Build the AC-11 prepared journal in the safety suite from the F-1 fixture with remote, after the `prepared` flow with verified recovery packs.
2. Write the RED tests for AC-11 (stack-merge leases allow), AC-12 (b) and AC-23 together with the guard clauses of AC-11, AC-12 (a) and AC-22; observe the RED clauses fail because the decision is not `allow`.
3. Implement the stack-merge lease verification with `finalization_git`/`finalization_ancestor`: one existence read, the two `rev-list` reads, one read per chain merge for condition 4, one ancestry read — at most 4 + N reads per evaluation.
4. Keep every existing check before it; any failed condition or failed read yields no exception.
5. Run the safety suite and the git-rails suites touched by finalization decisions in full.

## Acceptance Criteria
- AC-11: deletions of `feat/delivery` leasing `m2` and of `feat/next` leasing `m3` are `allow`; `feat/third` leasing `t3` and the local deletion of `feat/delivery` are `allow`; the `feat/delivery` push leasing `t1` is `ask` or `deny`.
- AC-12: (a) journal and receipt rewritten to lease `t2` with a forged `stack_merge_heads` entry — `ask` or `deny`; (b) `stack_merge_heads` removed from the untampered journal and receipt — the `m2` lease is `allow`.
- AC-22: lease naming a full SHA absent locally — `ask` or `deny`.
- AC-23: with `read_git` counted, the `feat/delivery` decision is `allow` and its read count exceeds the `feat/third` count by at most 10.

## Test Plan
- **Level:** integration (in-process hook core decisions against disposable repositories and journals, as the safety suite does).
- **Scenarios:**
  - Each criterion above → its exact decision and read-count bound; the suite's `decision` helper also asserts unchanged project bytes.
- **Edge cases:** tampered journal with recomputed digests, forged classification field, absent object, original-tip lease, local deletion unchanged.
