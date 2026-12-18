## Goal
Recovery proves externally integrated changes from authoritative provider and Git evidence, binds verified moved specification and task paths to the original identity, and permits finalization after branch deletion only with independent evidence, otherwise reporting the gap.

## Context
- Dependencies: T-03
- Constraints: Match each recorded PR and head to provider data, verify the merge commit and target ancestry, verify integrated content against the recorded changes; moved paths are established only from archive receipts or Git history proving a content-preserving move from the bound original; checkpoint and file/index evidence is required for interrupted child writes; missing, contradictory or unavailable evidence retains the block and reports the gap; nothing is inferred from a branch merely being absent.
- Reason: One component: evidence verification and path binding (REQ-03, REQ-04, REQ-05).

Off-limits: No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened; the unit inventory of `scripts/check-run-tests.py` and the frozen inventory of `scripts/validate-contracts.sh` are unchanged (new cases go into existing registered check scripts); the exclusive writer lease and the fail-closed provider reconciliation contract are not weakened; no repository merge policy, provider protection or history is changed; no Git write command, push or provider call is made by any helper under test; existing `/deliver-spec` invocation and resume behavior stays compatible; `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited.

## Scope
- **In scope:** Evidence verification functions and receipts, `spec_current` and task path binding for verified relocations, deleted-branch rule, resume of Finalization and closure gates from the verified state.
- **Out of scope:** Abandonment transport and session actions (T-05), workflow text (T-06).
- **Target files:** scripts/delivery_controller.py, scripts/delivery_git.py, scripts/delivery_state.py, scripts/check-delivery-git.py, scripts/check-delivery-handoffs.py

## Steps
1. Add failing tests in disposable repositories: manual PR integration plus branch deletion plus spec archival resumes the original Finalization and closure gates with the original identity intact; an unreachable commit, conflicting PR evidence or content mismatch stays blocked naming the gap; a path move without receipt or history proof is refused; a deleted branch with proven integration and all remaining finalization obligations permits finalization while insufficient evidence does not.
2. Add the verification of PR, head, merge commit, target ancestry and integrated content against the recorded changes.
3. Add moved-path verification and the binding of current paths to the original identity (the existing `completed/` relocation rule is reused, not widened).
4. Add the deleted-branch decision and the resume of Finalization and closure gates.
5. Run the delivery check scripts and the finalization check scripts that read delivery receipts.

## Acceptance Criteria
- Given authoritative matching merge evidence and verified relocated paths, when recovery runs under the lease, then it resumes the original finalization and closure gates with the original identity intact (AC-02, REQ-03).
- Given a deleted recorded branch, when integration and all remaining obligations are independently proven, then finalization resumes (AC-03 part 1, REQ-04).
- Given a deleted recorded branch with insufficient or contradictory evidence, then it remains blocked and identifies the gap (AC-03 part 2, REQ-05).
- Given unavailable provider evidence needed for the outcome, then no finalization mutation occurs (AC-05 part, REQ-05).

## Test Plan
- **Level:** unit and integration (disposable origin, merged PR fixtures, archive relocation)
- **Scenarios:**
  - Merged externally, branch removed, spec archived -> resumes at Finalization with the original identity
  - Unreachable commit -> blocked, gap named
  - Conflicting PR evidence -> blocked
  - Move without proof -> refused
  - Evidence provider unavailable -> blocked, no write
- **Edge cases:** Squash or rebase merge of the recorded PR, target advanced after merge, multiple PRs oldest first, partially integrated stack, archived task directory.
