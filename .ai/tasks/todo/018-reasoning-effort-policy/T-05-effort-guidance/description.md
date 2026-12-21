## Goal
Publish capability declarations and behaviour. Document schemas and runnable examples. Define vocabulary and index tools. Verify frozen consumers and shipped guidance.

## Context
- Dependencies: T-04. Apply the reviewed policy specification including C-4 binding precedence.
- Exclusive resources: none
- Constraints: Frozen test tree and validator, offline fixtures only. Keep selection authority unchanged.
- Purpose: Establish capability and usage guidance before integrated review.

## Scope
- **In scope:** Publish capability declarations and behaviour. Document schemas and runnable examples. Define vocabulary and index tools. Verify frozen consumers and shipped guidance. Include supporting modules and contract fragments within this boundary.
- **Out of scope:** Live measurement, provider changes and parallel execution.
- **Target files:** harness/codex/capabilities.md, harness/claude/capabilities.md, rules/contract-phases.md, docs/EFFORT-POLICY.md, docs/README.md, scripts/README.md, .ai/principles/domain.md, scripts/check-effort-policy.py

## Steps
1. Publish capability declarations and behaviour.
2. Document schemas and runnable examples.
3. Define vocabulary and index tools.
4. Verify frozen consumers and shipped guidance.

## Acceptance Criteria
- Verify capability and usage guidance against every assigned scenario and shared invariant. (covers: AC-12, AC-13, AC-16, interface:dispatch-contract)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-12 (REQ-22, REQ-23, REQ-24, REQ-25, REQ-32) — Given the delivered tree, then the four workflows each require contract-model-selection which requires contract-model-reasoning. Its mandatory closure contains ### Reasoning effort resolution and explicitly covers all C-4 sites including early Arbiter and composite leaves. Verify inherited omission, exact named pairs, provider isolation, blocked drift and no grant reuse against the current checkpoint and dispatch contracts. The state-files Protected Sections Contract lists `## Effort Decisions`, `## Effort Inputs` and `## Effort Bindings`. Verify binding persistence failure blocks launch and requires reconciliation; the C-4 capability row is present where the phases contract has `## Capabilities`, and every harness's `capabilities.md` holds the DM-1 extension inside `## Capability records`; `python3 scripts/lint-instructions.py` passes with both extensions and reports `capability-behaviour-table-invalid` on a fixture that moves one extension outside the canonical section; `docs/EFFORT-POLICY.md` exists and is listed in `docs/README.md`, cross-linked with `docs/MODEL-CATALOG.md` in the reasoning rule and both helpers are listed in `scripts/README.md`; and `.ai/principles/domain.md` defines the four REQ-32 terms.
  - AC-13 (REQ-26, REQ-27, REQ-28) — Given the delivered tree and its base commit (the merge-base with `main` at delivery), then `scripts/check-effort-policy.py` exists, neither `scripts/validate-contracts.sh` nor `scripts/sync.sh` names it, `git diff --name-only <base> -- tests/` is empty, `git diff <base> -- scripts/validate-contracts.sh` is empty, `.ai/adr/index.md` lists an Accepted ADR whose title names the effort policy, and `bash scripts/validate-contracts.sh` exits 0.
  - AC-16 (REQ-02) — Given the delivered harness files, then each contains exactly one `### sub-agent-effort` heading positioned inside the canonical capability section per DM-1, one record named `sub-agent-effort` valid under DM-1, a `Limitations:` paragraph containing the words "resolved" and "actual", each of the four anchored lines exactly once and consistent with DM-1 (a `state: unknown` section has `none`/`unknown` values), no `.ai/`, `T-NN` or `ADR-NNNN` text, and the bytes of `harness/claude/capabilities.md → ## git-rails` and the Codex line `git-rails: none (textual rules only)` are unchanged from the AC-13 base commit (the frozen git-rails checks read them; AC-13 runs the validator).
- **Command:** python3 -I scripts/check-effort-policy.py
