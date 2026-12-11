# state-archive — 032-finalization-after-stacked-merges

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis
### Goal
Post-merge finalization accepts a stacked delivery that was merged one pull request at a time with
two-parent merge commits: an advanced pull request head or remote branch tip that is a stack-merge
head under rule C-1 (merged, head object present, merge-only first-parent chain down to the
recorded tip, every chain merge bringing in another recorded candidate of the same repository, no
unrecorded single-parent or octopus commit, head integrated) is accepted and reported in a new
candidate field `stack_merge_heads`; the remote deletion is planned with a lease on that head and
the git-rails hook independently verifies the lease; recorded audit fields, recovery packs,
pre-review and every other refusal stay as they are (spec REQ-01..REQ-28, AC-01..AC-23).

### Affected Parts
- Finalization helper `scripts/finalization_evidence.py`: `assess` candidate loop (`:1699-1742`):
  the post-merge pull request head check (`:1732-1734`, `check_pr_head` `:1570-1574` stays for
  pre-review), the remote tip checks (`:1713-1715`, including the journal-bound case of REQ-21),
  the remote deletion action (`:1765-1768`); a new C-1 evaluation using the existing read
  allowlist (`:55-68`; `rev-list`, `rev-parse`, `merge-base --is-ancestor`).
- Git-rails hook `hooks/git_rails.py`: remote deletion branch of `finalization_bound`
  (`:3406-3417`) — accept a lease on a verified stack-merge tip with at most 4 + N added reads per
  evaluation through `finalization_git`/`finalization_ancestor` (`:3231-3238`).
- Documentation: `rules/contract-git-finalization.md → ## Finalization Git ownership`, the
  `scripts/phase-finalize.py` module docstring, a new ADR amending ADR-0025 and its index row,
  `.ai/memory/architecture.md` finalization paragraph.
- Tests (written first): `scripts/check-phase-finalize.py`, `scripts/check-finalization-workflow.py`
  (Final Verification fixtures, `:86-100`, `:445-453`), `scripts/check-finalization-safety.py`
  (hook decisions, policy text); `scripts/test-coverage-baseline.json` regenerated with `--previous`.
- Unchanged by contract: `scripts/finalization_recovery.py`, `workflows/finalization.md`,
  `scripts/validate-contracts.sh` (frozen inventory), pre-review.

### Codebase Analysis
- `scripts/finalization_evidence.py` (1841 lines) — read `assess` `:1696-1795`: candidate loop,
  journal binding, `expected_remote`, the two `remote-tip-changed` refusals, receipt loop, ancestry
  integration and action planning; grep located `verify_merged_pull` `:1077`, `check_pr_head`
  `:1570`, `pre_review` `:1577`, `assess` `:1629`.
- `hooks/git_rails.py` (4305 lines) — read `finalization_bound` `:3311-3418`, `finalization_exception`
  and `finalization_push` `:3421-3448`: journal/receipt binding, candidate validation, integration
  ancestry loop and the exact `tip == original` remote deletion match; grep located
  `check_push_delete` `:2863`, `check_push_lease` `:2883`, `finalization_git` `:3231`,
  `finalization_ancestor` `:3237`.
- `scripts/test-set.json` — grep: the three finalization suites are units `finalization-coordinator`,
  `finalization-safety`, `finalization-workflow`; no registration change needed.
- Every other citation of the spec (test fixtures, recovery, phase-finalize header, rules) was
  re-verified line by line against `main` c65b03c1 on 2026-12-10 by an author sub-agent and an
  independent critic during the delivery draft refresh (98/100, no open finding).
- Files read: 3/12 (2 entry-points, 1 deeper).

### Open Questions
None. Spec Q-01 (merge-content verification) and Q-02 (fast-forwarded lower branch) are recorded
non-blockers outside this delivery.

## Archived Solution Design — Variants
- V1 — Two independent C-1 implementations: a helper function in `scripts/finalization_evidence.py` used by `assess` for pull request heads, first-observed remote tips and journal-bound remote tips, producing `stack_merge_heads`; and a separate bounded check in `hooks/git_rails.py` `finalization_bound` that re-establishes conditions 2–6 for a remote deletion lease with the hook's own `finalization_git`/`finalization_ancestor` reads and limits. Advantages: matches the spec's trust model (hook never trusts helper output, REQ-16), reuses each component's existing Git read wrappers, timeouts and error handling, no new module or import path. Disadvantages: the rule exists twice. Risks: drift between the two copies — mitigated by AC tests on both sides using the same F-1 shapes.
- V2 — One shared module (for example `scripts/finalization_stack.py`) imported by both the helper and the hook. Advantages: one implementation. Disadvantages: the hook core is a standalone file with its own read policy, wall clock and failure semantics; importing a helper module couples the enforcement boundary to helper code, adds an import path the hook installation must ship and breaks the per-read budget accounting of REQ-28. Risks: a helper defect silently authorizes deletions.
- V3 — The hook trusts the journal's `stack_merge_heads` classification (digest-bound) instead of re-checking Git. Advantages: no hook Git reads. Disadvantages: violates REQ-14/REQ-16 and the canonical policy "never trust a receipt alone". Risks: a forged or stale classification authorizes a lease on unrecorded work.

## Archived Solution Design — Rejected
- V2 shared module — couples the enforcement boundary to helper code and breaks the hook's read budget accounting.
- V3 trusting `stack_merge_heads` in the hook — violates REQ-14 and REQ-16.
