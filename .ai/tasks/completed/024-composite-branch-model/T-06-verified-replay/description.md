## Goal
Preflight replay eligibility and retain historical evidence. Verify active generation bindings and leased publication. Exercise interrupted publication and post-merge recovery.

## Context
- Dependencies: T-05. Apply the reviewed source specification and the contract for replay generation verification.
- Exclusive resources: none
- Constraints: Preserve old tasks and existing refusal paths. Keep writes with the root and use disposable Git fixtures.
- Purpose: Verify replay generation verification independently before advancing the stack.

## Scope
- **In scope:** Preflight replay eligibility and retain historical evidence. Verify active generation bindings and leased publication. Exercise interrupted publication and post-merge recovery. Include necessary companion modules and fixtures within this boundary.
- **Out of scope:** Parallel scheduling, live fixture publication and branch migration.
- **Target files:** workflows/restack.md, workflows/spec-run.md, workflows/composite-validation.md, scripts/finalization_evidence.py, scripts/check-composite-run.py, scripts/check-composite-branch-model.sh

## Steps
1. Preflight replay eligibility and retain historical evidence.
2. Verify active generation bindings and leased publication.
3. Exercise interrupted publication and post-merge recovery.

## Acceptance Criteria
- Verify replay generation verification for the assigned scenarios and interface obligations below. (covers: AC-24, AC-51, AC-53, interface:stack-order, interface:integrated-subject, interface:delivery-chain)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-24 (REQ-34) [C] Given the changed `workflows/restack.md`, then it contains "In a `per-composite` task, skip child blocks; collect only composite blocks and top-level leaf blocks with `branch:`.", the note text `restack <date>: merge history linearized; child commit and merge hashes superseded`, and "Report that the composite's merge commits were linearized." [H] With an owner conflict-resolution merge containing content absent from both parents, or `rebase.rebaseMerges` or `rebase.forkPoint` enabled, restack's preflight reports the offending merge or setting, leaving refs and the replay journal byte-identical.
  - AC-51 (REQ-08, REQ-34, REQ-68) [H][C] Given a single repository with one top-level leaf and one reviewed composite with two accepted children, when Step 7 and the shared evidence reader resolve delivery, then the composite and leaf are the only candidates in stack order and only their canonical URLs can be promoted. Using the same state and Git history, the reader returns the same candidates when both child refs are absent, or when one child ref remains after cleanup failed. The composite's recorded first-parent list includes both merge commits and its test/implementation commits remain in child records. A correct PR base name paired with an unrelated branch-point SHA or with an older on-chain SHA that omits a reviewed predecessor product commit fails pre-review. If the only later predecessor commit is verified task metadata in `delivery_heads`, the captured base passes. A missing merge in the active composite list, a wrong second parent, a changed PR base/head or a temporary child in `delivery_heads` prevents ready promotion and Finalization cleanup planning. With authorized post-merge evidence, candidate cleanup contains permanent branches only. Given a squash-merged predecessor with matching canonical merged evidence and an OPEN composite PR retargeted to the integration branch after verified restack, pre-review checks the replayed first-parent chain, skips promoting the earlier merged unit and permits only the verified OPEN one once fresh composite and task verification exists. An old Validation verdict, unrelated product commit, mixed supersession record or bad merged receipt blocks promotion. Given completed local replay with the original composite journal absent and an already-ready remote PR, `/restack` refuses to push or retarget before current verification. Resumed `/spec-run` with owner confirmation reads historical child records, writes the separate replay receipts, and leaves completed phase records unchanged. Resumed `/restack --allow-pr` then publishes only the verified pending generation with the prior ready state when the verified base already matches the ready PR. Declined confirmation, failed review, or receipt tied to another base/tip leaves the old ready head and base intact. With a different planned base and any ready PR in the batch requiring retarget, `ready-pr-base-change` stops before any remote mutation. With a draft in the same case, interrupt after push and before retarget. The PR stays draft, and a retry with the remote ref already at the verified tip completes the retarget once without another push. A local-only replay that has completed and cleared its journal returns `replay-publication-not-authorized` if asked to publish using its local receipt alone, preserving remote heads and bases. Post-merge Finalization can verify the new integrated generation even after the historical merge objects disappear. An unfinished composite cannot be replayed. Given a remotely created matching draft whose URL was not recorded, resumption records that URL and opens no duplicate PR.
  - AC-53 (REQ-34, REQ-68) [H] After replay with a different base and deleted child refs, only the new binding passes pre-review and Finalization. Substitution of historical evidence or changed membership fails before cleanup. After local-only journal removal, recover from the marker and record a fresh local binding without remote writes. Refuse a mismatched marker.
  - stack-order — Ordered units have one permanent owner per leaf and retain explicit internal dependencies.
  - integrated-subject — The review binds the active child set, base and selected paths to a verified combined tip with metadata-only successors.
  - delivery-chain — Each permanent candidate binds a first-parent range and active member set to one canonical pull request.
