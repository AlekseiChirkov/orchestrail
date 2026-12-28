# ADR-0045: Decisions for Task 032 — Finalization After Stacked Per-Pull-Request Merges

## Status

Accepted

## Date

2026-12-10

## Related Task

- Task: [032-finalization-after-stacked-merges](../tasks/todo/032-finalization-after-stacked-merges/state.md)
- Related pull request: #290, #291, #292, #296 (stacked)
- Related files: `scripts/finalization_evidence.py`, `hooks/git_rails.py`, `scripts/phase-finalize.py`,
  `rules/contract-git-finalization.md`, `scripts/check-phase-finalize.py`,
  `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py`,
  `.ai/memory/architecture.md`, `scripts/test-coverage-baseline.json`,
  `docs/audits/2026-11-25-rule-migration-map.md`,
  `tests/fixtures/validator-runtime/source_guard_exceptions.json`,
  `tests/fixtures/validator-runtime/source_guard.py` (re-pinned when the helper evidence module changed)

## Summary

This record amends ADR-0025 (post-merge finalization) for stack-merge heads and leases. A stacked
delivery merged one pull request at a time with two-parent merge commits leaves every lower pull
request head and remote branch at the merge commit of the pull request above. Finalization accepts
such a head when it is a stack-merge head under one rule (C-1), reports it in a new candidate
field `stack_merge_heads`, and leases the remote deletion on it; the git-rails hook verifies that
lease independently. Recorded audit fields and recovery stay bound to original tips.

## Context

The finalization helper required every live pull request head and remote branch of a candidate
to equal its recorded tip (`scripts/finalization_evidence.py:1570-1574`, `:1713-1715`,
`:1077-1083`), and the hook accepted a remote deletion only with a lease on the original tip
(`hooks/git_rails.py:3406-3417`). After a top-down per-pull-request merge, every lower branch was
refused (`pr-head-mismatch`, `remote-tip-changed`), so the test suite optimization task could not
be closed. Recorded `commits:` and `pr:` fields must not be rewritten
(`rules/contract-git-finalization.md:31`, ADR-0025 Consequences).

## Decisions

### Decision 1: Accept stack-merge heads by one rule (C-1)

**What was decided:**
An advanced head is accepted only when the pull request is merged (pull request heads only), the
head object exists, its first-parent path reaches the recorded tip through two-parent commits only,
every such chain merge brings in another recorded candidate of the same repository, every commit
not reachable from recorded tips has exactly two parents, and the head is an ancestor of the
integration tip. Failures reuse `pr-head-mismatch` and `remote-tip-changed` with a descriptive
phrase of the first failed condition appended.

**Why:**
It is the smallest rule that accepts the observed hosted merge shape without accepting unrecorded
single-parent work (spec A-01, A-09; principle P3, additive contracts).

**Alternatives:**
Rewriting `commits:`/`pr:` (forbidden by the Git ownership rule); adding merge heads as
`delivery_heads` (that field accepts one single-parent metadata commit only); new refusal codes
(not additive).

**Consequences:**
Squash, rebase, fast-forward and octopus shapes stay refused; merge-commit content is not inspected
(the head must be integrated); pre-review is unchanged.

**Related files:**
- `scripts/finalization_evidence.py`

### Decision 2: Independent hook verification; original tips alone define recovery

**What was decided:**
The remote deletion lease may name a verified stack-merge tip. The hook re-establishes C-1
conditions 2–6 itself from the bound journal's candidates and local read-only Git (at most 4 + N
added reads per evaluation) and never reads `stack_merge_heads` or receipts as evidence. Recovery
packs, recovery commands, local deletion and candidate `expected_tip` stay on original tips.

**Why:**
The hook must never trust helper output alone (`rules/contract-git-finalization.md:16-24`); a
stack-merge tip stays reachable from the protected integration branch, so recovery needs no new
objects.

**Alternatives:**
A shared C-1 module imported by helper and hook (couples the enforcement boundary to helper code
and breaks the hook's read budget); trusting the journal classification (forgery risk).

**Consequences:**
The rule exists twice and is covered by tests on both sides; conditions 4 and 5 in the hook depend
on the digest-bound journal's candidate set, as every existing finalization check does.

**Related files:**
- `hooks/git_rails.py`
- `rules/contract-git-finalization.md`

## Questions and Answers

No external questions and answers were recorded during this task.

## Rejected Options

Shared C-1 module; hook trust in `stack_merge_heads`; rewriting recorded fields; delivery-head reuse;
new refusal codes.

## Implications for Future Work

Merge-content verification (spec Q-01) and fast-forwarded lower branches (spec Q-02) remain open.
Any change to C-1 must change the helper and the hook together, with tests on both sides.

## Verification

Verified on the delivered stack at 98575197 (2026-12-11): helper C-1 order and phrases in
`scripts/finalization_evidence.py` (`stack_merge_head`, `merged_pr_head`, `assess`); hook conditions
2–6 at 4 + N reads in `hooks/git_rails.py` (`finalization_stack_merge`), with conditions 4–6 also
checked by a validator probe; policy and helper header checked by
`test_policy_and_helper_header_document_stack_merge_heads_and_original_tip_recovery`. Finalization
suites on macOS: safety 28 OK, coordinator 124 OK, workflow 93 OK. Contract validator on a clean
clone: 925 passed, 0 failed, 2 skipped. Full runner in an ubuntu:24.04 container on a fresh clone of
the tip: sequential 27/27 units, 0 coverage violations (2065 s); parallel default 27/27 units, 0
coverage violations, 562 s. Limitation: the runner's ceiling verdict was `not-applicable
(host-below-reference)` because the container had 7934 MiB of memory against the 14336 MiB
reference, so the 900 s ceiling was met by measurement, not enforced.

## References

- Task: `.ai/tasks/todo/032-finalization-after-stacked-merges/state.md`
- Pull request: #290, #291, #292, #296
- Related documents: `.ai/specs/completed/032-finalization-after-stacked-merges.md`, ADR-0025
