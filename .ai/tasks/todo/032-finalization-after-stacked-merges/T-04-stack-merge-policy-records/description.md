## Goal
The canonical finalization Git policy, the helper header, a new decision record amending ADR-0025, the architecture snapshot and the committed coverage baseline all describe and cover stack-merge heads, verified by a policy-text test.

## Context
- Dependencies: T-03 (all behaviour and tests delivered before the baseline is regenerated).
- Constraints: spec REQ-18, REQ-19, REQ-20, REQ-26, REQ-27, AC-16, AC-17, AC-18; ADR-0040 Decision 4 (baseline regenerated with `--previous`); the decision record takes the next free ADR number; English only.
- Reason: documentation, the decision record and the coverage baseline are the closing records of the delivered behaviour.

Off-limits: `scripts/validate-contracts.sh` inventory, `workflows/finalization.md`, historical ADR bodies (ADR-0025 itself is amended only by the new record), behaviour code.

## Scope
- **In scope:** `rules/contract-git-finalization.md → ## Finalization Git ownership` (a lease may name a verified stack-merge tip; original tips alone define recovery); the `scripts/phase-finalize.py` module docstring (C-1, the six C-2 phrases, `stack_merge_heads`, the hook's duty); confirming that the provisional decision record ADR-0045 (created at Discovery and indexed; promoted at task Validation) still matches the delivered behaviour, reporting any needed correction as a delta; the finalization paragraph of `.ai/memory/architecture.md`; the AC-17 test in `scripts/check-finalization-safety.py`; `scripts/test-coverage-baseline.json` regenerated with `--previous`.
- **Out of scope:** behaviour changes (T-01..T-03).
- **Target files:** `scripts/check-finalization-safety.py`, `rules/contract-git-finalization.md`, `scripts/phase-finalize.py`, `.ai/memory/architecture.md`, `scripts/test-coverage-baseline.json`.

## Steps
1. Write the AC-17 test reading the policy section like the existing policy test (`scripts/check-finalization-safety.py:320-326`) and the module docstring; observe it fail on the absent terms.
2. Update the policy section and the module docstring until the test passes.
3. Check ADR-0045 against the delivered behaviour (report corrections as a delta; the orchestrator owns `.ai/adr/`); add the stack-merge sentence to the architecture finalization paragraph.
4. Regenerate `scripts/test-coverage-baseline.json` with `--previous` and run `bash scripts/run-tests.sh` (Linux) or the three finalization suites plus the validator (macOS host, where the runner is Linux-only by ADR-0043 Decision 5).

## Acceptance Criteria
- AC-17: the policy section contains `stack-merge` and `original tips`; the docstring contains `stack_merge_heads`, `stack-merge head` and each of the six C-2 phrases with `<full sha>` written literally.
- AC-18: `.ai/adr/index.md` lists a new record whose file states that it amends ADR-0025 for stack-merge heads; `.ai/memory/architecture.md` contains `stack-merge` in its finalization paragraph.
- AC-16 contribution: the regenerated baseline holds every previous identity plus every identity added by this task.

## Test Plan
- **Level:** unit (policy and docstring text test in the safety suite); review for AC-18; smoke for the baseline (runner coverage comparison).
- **Scenarios:**
  - AC-17 → the test fails before the text change and passes after.
  - AC-18 → reviewer reads the index row, the record and the paragraph.
  - Baseline → comparison reports no missing, newly skipped or reduced identity.
- **Edge cases:** literal `<full sha>` placeholder, exact section boundary of the policy heading.
