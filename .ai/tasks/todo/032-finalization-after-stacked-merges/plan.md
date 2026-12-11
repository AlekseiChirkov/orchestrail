# Plan — Finalization after stacked per-pull-request merges

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------| --- | --- |
| T-01 | Stack-merge pull request heads | F-1 fixture with Final Verification → RED head cases → C-1 rule → receipt loop acceptance and `stack_merge_heads` | — | reviewed | claude-opus-5-5 |  |
| T-02 | Stack-merge remote tips and deletion lease | remote fixtures → RED remote cases → first-observation and journal-bound C-1 → lease and remote entry | T-01 | not-started | claude-opus-5-5 |  |
| T-03 | Hook verification of stack-merge leases | prepared journal fixture → RED hook decisions → bounded C-1 in `finalization_bound` | T-02 | not-started | claude-opus-5-5 |  |
| T-04 | Stack-merge policy, decision record and baseline | RED policy-text test → rule and header → ADR check and architecture → coverage baseline | T-03 | not-started | claude-opus-5-5 |  |

## Execution Strategy

Strictly sequential stack in table order under `/spec-run`; each leaf branches from the previous
reviewed tip. T-01 and T-02 both change `scripts/finalization_evidence.py` and the finalization
test fixtures; the stack order serializes them, and T-02 reuses T-01's C-1 function. T-03 needs
journals that T-02 can produce. T-04 regenerates `scripts/test-coverage-baseline.json` last, after
every new test exists. `scripts/validate-contracts.sh` keeps its frozen check inventory. A leaf that changes a file pinned as a
source-guard dependency (`scripts/finalization_evidence.py`, possibly `hooks/git_rails.py`) re-pins the
dependency digest in `tests/fixtures/validator-runtime/source_guard_exceptions.json` and the manifest
digest in `source_guard.py` in the same leaf, following `tests/fixtures/validator-runtime/README.md`
(precedent 50cd3175).
The full test runner is Linux-only (ADR-0043 Decision 5): AC-16's runner gate runs in the Linux
container during task-level Validation; on macOS each leaf runs the three finalization suites and
the contract validator.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=2, S2=1, S3=9, S4=false, S5=1 | One component (helper assessment) and one criteria cluster (pull request heads, C-1 core); 2 product/test files |
| T-02 | leaf | S1=2, S2=1, S3=8, S4=false, S5=1 | Same component but a distinct cluster (remote tips, journal binding, lease); split from T-01 to keep each leaf at about 6 steps and one RED set |
| T-03 | leaf | S1=2, S2=1, S3=4, S4=false, S5=1 | Separate enforcement component (hook) with its own suite and trust boundary |
| T-04 | leaf | S1=7, S2=1, S3=3, S4=false, S5=1 | Records and policy text; one text test plus review; baseline must follow all new tests |

Rejected: one helper leaf for T-01+T-02 (about 12 steps and 17 criteria in one RED set — too large
for one reviewable change); a separate baseline leaf (one regeneration step; it belongs with the
closing records).

Amendment 2026-12-10 (T-01 validation, finding F1): the earlier statement that the pinned
validator-runtime fixtures stay unchanged was a planning error; the spec's Out of Scope forbids only
changes to the validator's frozen inventory. Each leaf that edits a pinned dependency re-pins it
(source: spec Out of Scope; ADR-0032; commit 50cd3175).
