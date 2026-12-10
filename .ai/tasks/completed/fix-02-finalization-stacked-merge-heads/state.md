spec_path: .ai/specs/032-finalization-after-stacked-merges.md
flow: full
kind: bugfix

## Phases
- discovery: in-progress
- execution: not-started
- validation: not-started

## Defect
source: owner request 2026-12-05 ("complete the finalization") after `/phase-finalize` of task 029 blocked
description: the finalization inspection rejects a stacked delivery that was merged one pull request at a time into each base branch (asynchronous merge per pull request, top-down). Each lower pull request's head becomes the merge commit of the pull request above it, so the live head no longer equals the recorded branch tip; before the merged remote stack branches are deleted, each remote branch also points at that merge commit.
expected: a merged pull request whose head is reached from the recorded tip only through merge commits that bring in other recorded stack candidates, and which is an ancestor of the integration tip, is accepted as delivered without rewriting the original `commits:` and `pr` fields; the same holds for a remote branch left at such a merge commit (source: owner request; `git-flow → ## Finalization Git ownership` keeps original fields immutable).

## Reproduction
trigger: task 029 after #230–#261 were merged top-down into main fa1ecbc and the 22 merged remote stack branches were deleted; `inspect` with the pre-review evidence (delivery head 1bd1771)
observed: `blocked`, `pr-head-mismatch: https://github.com/AlekseiChirkov/orchestrail/pull/230: headRefOid 15b6fe370e4610622614d66988092e550606a4c3 differs from recorded commits/delivery_heads 57ced1d6b356863f13c6c3f50ee9a9373050e178`; before the remote deletion, `remote-tip-changed: Remote refs/heads/feat/test-set-definition has unrelated work`. `OUTPUT 9a965e4cc48900d2d96278d06bc65f8d | sha256:f8e9d53293a561a8fbecdc7b4195a277c2e75be11432241395a3be8b39e49d52 | exit:1 | capture:complete`
expected: inspection reaches the cleanup plan (`ready`)
verified_by: `python3 scripts/phase-finalize.py inspect .ai/tasks/todo/task-029-test-suite-optimization --root <project root> --evidence <pre-review evidence> --dry-run`, 2026-12-05

## Diagnosis
cause: `scripts/finalization_evidence.py:1020-1024` — `check_pr_head` requires `headRefOid == original_tip` for every live receipt whenever a Final Verification record exists (called at `:1191`); `scripts/finalization_evidence.py:1171-1172` requires the remote branch to equal the recorded tip or be absent; `verify_merged_pull` (`:581-587`) has the same exact-head condition.
callers: `inspect`, `prepare` and every later finalization command through the shared inspection; deletion leases and recovery packs bind the expected remote tip (persisted data: none — the refusal happens before any journal write).

## Contract (quick)

### Gate
1. files (incl. tests): 3+ (`scripts/finalization_evidence.py`, `scripts/check-finalization-safety.py` or `scripts/check-finalization-workflow.py`, `scripts/phase-finalize.py` header, documentation) → fail
2. new invariant: yes (acceptance rule for heads advanced by stack merge commits; deletion lease against a merge-commit remote tip) → fail
3. behaviour change to a shipped pipeline: yes (finalization inspection) → fail
4. schema change / migration: no → pass
verdict: full

## Closure
status: closed — handed over to a full-tier specification (2026-12-05)
reason: the quick gate failed on conditions 1–3; by owner decision ("option 1, full cycle; write only the spec now, close the current task, do not start implementation") the defect continues as `.ai/specs/032-finalization-after-stacked-merges.md` (READY FOR DEVELOPMENT, critic review 3 rounds, 100/100). Execution and validation of the fix belong to that specification's task; this record keeps the reproduction and diagnosis.
follow-up: `/spec-run .ai/specs/032-finalization-after-stacked-merges.md --allow-pr`, then `/phase-finalize .ai/tasks/todo/task-029-test-suite-optimization`.
