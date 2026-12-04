spec_path: .ai/specs/completed/030-autonomous-spec-delivery.md
flow: full
base_branch: main

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis

→ archived to state-archive.md

### Assumptions
- Development route → use the documented single-session fallback for this implementation (source: spec-run capability guard and the owner's instruction to resolve blockers).
- Full route → multiple components and mandatory independent evidence make the quick gate ineligible (source: contract-flow-tiers).
- Publication authority → use the owner's direct skill invocation and existing account access for the verified operation (source: owner amendment on 2026-12-04 and ADR-0038).
- Matching branch → default to dev in the new workflow; retain main as the target requested for delivery of this change (source: specification and owner invocation).

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06

## Subtask Progress

T-01 | Bind and recover a delivery run | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Recorded focused execution evidence
  target_files: scripts/delivery_state.py, scripts/check-delivery-state.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; 13 isolated Git scenarios pass for identity, clean index, reviewed bytes, common-directory ownership, resume and child writes. Retrospectively verified on 2026-12-04 under the task-specific owner exception. The original test-commit chronology remains unverified.
  branch: feat/autonomous-spec-delivery
  base_branch: main
  base_commit: 8d1e5653287c4e5d2a26cac55bc46fac921d8937
  commits: 6621b22007d4a155110fe07f92490c0069973494
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/243

T-02 | Hand the reviewed draft to development | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Recorded focused execution evidence
  target_files: workflows/spec-draft.md, workflows/spec-run.md, workflows/discovery.md, workflows/discovery-analyze.md, scripts/check-delivery-workflows.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; source guards cover the full route and reviewed-draft handoff. The amended child uses existing session publication access. Retrospectively verified on 2026-12-04 under the task-specific owner exception. The original test-commit chronology remains unverified.
  branch: feat/autonomous-spec-delivery
  base_branch: main
  base_commit: 8d1e5653287c4e5d2a26cac55bc46fac921d8937
  commits: 6621b22007d4a155110fe07f92490c0069973494
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/243

T-03 | Prove an ordered integration outcome | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Recorded focused execution evidence
  target_files: scripts/delivery_git.py, scripts/check-delivery-git.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; 9 Git scenarios verify expected parents and trees, stack order, readiness, disjoint changes and receipt rejection. Retrospectively verified on 2026-12-04 under the task-specific owner exception. The original test-commit chronology remains unverified.
  branch: feat/autonomous-spec-delivery
  base_branch: main
  base_commit: 8d1e5653287c4e5d2a26cac55bc46fac921d8937
  commits: 6621b22007d4a155110fe07f92490c0069973494
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/243

T-04 | Enforce host-bound publication authority | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Applied the owner amendment to use direct invocation authority
  target_files: workflows/deliver-spec.md, rules/contract-delivery.md, rules/contract-git-flow.md, scripts/delivery_controller.py, scripts/check-delivery-handoffs.py, scripts/check-delivery-workflows.py
  blocker: none
  notes: tdd: the first amended workflow and publication checks failed against the prior host requirements and missing command generator. The revised generator matches ordinary literal GitHub requests to a frozen checkpoint and fresh PR and target facts. Hosted behavior remains unverified. Retrospectively verified on 2026-12-04 under the task-specific owner exception. The original test-commit chronology remains unverified.
  branch: fix/delivery-invocation
  base_branch: main
  base_commit: be72f65758f32454129e5414b5a8067c9d1fea0d
  commits: 88b393593f410a98127911d9c7f04c3d88d011f1, fe9a1c8a38f5bda5f4edabfb657bc13471b02936
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/246

T-05 | Verify the closure publication delta | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Recorded focused execution evidence
  target_files: scripts/delivery_closure.py, scripts/check-delivery-closure.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; 5 Git scenarios pass for exact archive, local-only, incomplete marker and staged mismatch cases. Retrospectively verified on 2026-12-04 under the task-specific owner exception. The original test-commit chronology remains unverified.
  branch: feat/autonomous-spec-delivery
  base_branch: main
  base_commit: 8d1e5653287c4e5d2a26cac55bc46fac921d8937
  commits: 6621b22007d4a155110fe07f92490c0069973494
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/243

T-06 | Orchestrate the complete delivery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Recorded focused execution evidence
  target_files: workflows/deliver-spec.md, rules/contract-delivery.md, scripts/delivery_controller.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; joined fixtures exercise recorded merge, interruption at Finalization and exact closure publication or no-op. A run with live GitHub access remains to be verified. Retrospectively verified on 2026-12-04 under the task-specific owner exception. The original test-commit chronology remains unverified.
  branch: feat/autonomous-spec-delivery
  base_branch: main
  base_commit: 8d1e5653287c4e5d2a26cac55bc46fac921d8937
  commits: 6621b22007d4a155110fe07f92490c0069973494
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/243

T-07 | Preserve verified publication across interrupted handoffs | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified on integrated source
  target_files: scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: red and green observed for the regression fixes in PR #250.
  branch: fix/delivery-checkpoint-handoffs
  base_branch: main
  base_commit: 891b0dd64d29f346aee5b6baa5c503aed2585e7f
  commits: 37c44fee51cbff1c08159e6f6cd2e124387c2f04, 2103653cd701b84db34aa4f4368d91bcbde28f53, 4727cce9d95ab1c27140265e263df944f8b82444, 21e894e5b47645455ed8a96f7f08e72aa2c18988, 2fd699dc454d02c58816cc8eddeda2b39e546310, 59f03949b22710d8495c0fa30d0089d6778b0d26, f8bc45b8e3f833691c3e153e43744f868e953004
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/250

T-08 | Verify finalization with ordinary tools and exact draft recovery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified on integrated source
  target_files: scripts/finalization_evidence.py, scripts/delivery_state.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: red and green observed for the regression fixes in PR #252.
  branch: fix/finalization-pr-evidence
  base_branch: main
  base_commit: 7a092ff358a931eabdb477001e5d4f8d5218e511
  commits: e4bdd4f55bbf7e676f74793cf624013d37979438, 9b3a8d44cfe1e1ffe23d0a7d3acbd84d785ca837, 09340286b5a067b4b29246ffdcfa3c3d1164a1c7, 2861536f2509553f3691e8f99d19d1747672b9cf, 78f299c0029e2048c75da021420bee3224067537, 49b170084b1c736920d3b1c08a6c3579e91b02e3, bceed6054a334146e1a11f0a8bf0933ca0c7cc95, 721a45c5ce1da3ede12b0d3c6cde4b4b63bf1236, 25368f6df098de9b88eac90c93bd3e0566b34373, 4c14d461198356c07d4cc2070ef45cc1bc25b76b, c9ad2d7a22506edda12f425056745fc3564305eb
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/252

T-09 | Honor provider waiting and retry limits | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified on integrated source
  target_files: scripts/delivery_controller.py, scripts/delivery_state.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: red and green observed for the regression fixes in PR #253.
  branch: fix/delivery-reconciliation-budget
  base_branch: main
  base_commit: d1c26460075ed09accb9c7687aa23227bb8f2082
  commits: 9256c8407861dd15afac6785be7b2db7c012457f, 5d36b551ff50f976a3f6e2f4cf1b633db853f05a, cca5a89c1a1ebb42784f0e98376cbb3dcd5c68f3, 2a0725226c129e5186f3626744d3d14a90c9d074, 61661ec10b4b37977e684ffcdad943a958a27398, 5e8cee5939e234f0a9b6a0438fb9087293764a71, 94851b90b91f4f99e5080bc21268c051871825f3
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/253

T-10 | Verify the current delivery session acceptance routes | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Rechecked exact behavior on the integrated version
  target_files: scripts/delivery_controller.py, scripts/delivery-session.py, scripts/delivery_closure.py, scripts/controller-step.py
  blocker: none
  notes: tdd: observed red failures for missing session reporting, stale provider preflight, and unresolved checkpoint evidence. The accepted fix-leaf RED commit remained intact on resumed execution.
  branch: fix/delivery-acceptance-routes
  base_branch: main
  base_commit: a2c4d3f247dbd344c3bb5edbc6e40e8e2163d72b
  commits: 514f4685940b179608b2257e8f014e74b4519d88, 09313abe888039c84015cb1ebc16ceb8f924c351, d52552c797cf9bc0ad3be4233c4a0a2ee3383ab1, 4701dbfc62d84a78139b333ce352fd4081db43d8, 2083b6158e11b30152d250309886f137978bb574, bf2abb5103f82e0ddfabb94956bd3e70dc7c848c, 3539fb7bdaeb0595d9a3c723749c8df8111cf7d9, fb464fc548ff5df0fb330b0be5b2d759a0c52eeb
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/254

## Model Selection
- selection: complete
- Active provider: openai.
- Catalog unavailable; fallback uses the existing owner-configured Codex model and effort in a task-specific offline configuration.
- Harness support, independent quality, supported effort and cost optimality are unverified as of 2026-12-03.
- The recommendations below do not request a model change. The single-session pipeline keeps its current configuration under the owner's instruction to continue independently.

- T-01 | model: `gpt-6.2-sol` | confidence: preliminary | reasoning: `high` | actual: unknown
  description_sha256: 449becacbb2c8f80e1ff8fec649785daa72580abd265567b96af319eb60bde40
  plan_row_sha256: da932e704602ac68810a2587c86575f509744a2b51bab52c8a29565ae13a670b
- T-02 | model: `gpt-6.2-sol` | confidence: preliminary | reasoning: `high` | actual: unknown
  description_sha256: 21105a7e1f99519de3f1dcc16c52b05dd6ecfc2a903dbfb07324fe6524718f4b
  plan_row_sha256: 40dd6e9df726c61b7473cba71ee6ad869ed6fbfe111cd8746e5c5b9a81f2d0e1
- T-03 | model: `gpt-6.2-sol` | confidence: preliminary | reasoning: `high` | actual: unknown
  description_sha256: ba7cfc415c8e64e1259de1fb6eea2180a44e4b46427cf55732f1eda3a5cd07e9
  plan_row_sha256: 67082fd9908ec1d761a8db4f64816d6de92ee68bc1b24f6b6141588f21cda2b2
- T-04 | model: `gpt-6.2-sol` | confidence: preliminary | reasoning: `high` | actual: unknown
  description_sha256: 444d1187ff5d89e3573cda7755f58001907236f51880ab4ca94f5678295daae2
  plan_row_sha256: 1c9b58c530d712c76ef2241ba9bc6dc77817a660cc37700cac946b0c360ec274
- T-05 | model: `gpt-6.2-sol` | confidence: preliminary | reasoning: `high` | actual: unknown
  description_sha256: 468231e2a6ce5919eb56ac6752ea27cd1c5c3ff70b618ca9c062f2d5795b612d
  plan_row_sha256: 5e9bf6f86afbac432caf3edb93d8060383160272d2adbd06a4f507d0727d2030
- T-06 | model: `gpt-6.2-sol` | confidence: preliminary | reasoning: `high` | actual: unknown
  description_sha256: 1430e4f259fb6d7f460264ffc2809924ef1f10090ba306e9a8631d51be66ca31
  plan_row_sha256: 61b81df52672e067def8c6e0f6cbe7c598085301a960aea01bdfe7cfdcc6c0de

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Use the direct owner invocation for workflow authority and normal session tools for external operations. The workflow owns stage transitions. Deterministic helpers verify local evidence and prepare bounded GitHub requests. See the Description Amendments and ADR-0038 for the superseded design.

### Scope
#### In
One existing local specification, one repository, one target, existing test-first development, verified integration and publication of owned closure.

#### Out
Multi-repository delivery, merge queues, forced Git updates, provider permission changes, and source deployment.

### Rejected
→ archived to state-archive.md

### Off-limits
- Keep standalone merge rules and protected-branch pushes unchanged.
- Do not authorize a mutation using a file or environment value the agent can forge.
- Preserve unowned workspace edits and local-only knowledge.

### Invariants
- The selected origin, repository identity, spec, target and immutable operation scope stay bound throughout the run.
- A direct owner invocation authorizes its scoped provider operation, verified at the exact checkpoint.
- Every accepted merge preserves the expected source and target parents and exact reviewed tree.
- A missing receipt or an unverified child result never counts as a pass.

### Acceptance Criteria
- **AC-01 (REQ-01, REQ-02).** Given a clean supported repository with default branch `main` and an existing `dev` upstream, when invoked without `--base`, then all child delivery and integration target `dev`. When an explicit valid base is supplied, it is used throughout. Invalid or ambiguous input, a missing upstream, a spec without the refinement headings, a multi-phase input or unknown required capability produces `blocked` before any spec, task, Git or PR mutation.
- **AC-02 (REQ-03, REQ-05).** Given a tracked spec that needs refinement, when drafting succeeds, then the exact reviewed digest reaches Discovery, its permitted change enters delivery history, and the RED commit contains only tests. A non-ready draft, stale draft receipt or additional dirty path creates no implementation branch.
- **AC-03 (REQ-04, REQ-06).** Given a fresh quick-eligible spec and a delegated, resolvable batch question, when delivery reaches Discovery, then the recorded route is full, the quick eligibility facts remain accurate, the assumption names its actual decision source, and execution starts without a prompt. With a materially out-of-scope question, no new implementation starts until the blocker is resolved under existing rules.
- **AC-04 (REQ-07, REQ-08, REQ-09).** Given three ready stacked PRs with one PR shared by two leaves, when the stack is integrated, then exactly three PRs merge oldest-first into the selected branch. Each retarget follows verified predecessor integration, each merge uses the recorded head and observes server rules. Each dated PR receipt names the bound repository, PR and target. Each reachable merge commit has the expected target and frozen head as parents, with the verified tree. Historical bases and commits are preserved. A false receipt, wrong-parent commit, drifted head or closed-unmerged PR cannot pass.
- **AC-05 (REQ-10, REQ-11, REQ-12).** Given the verified stack and an accepted closure delta containing a tracked archive move, when Finalization completes, then one closure PR publishes the exact eligible delta, including both sides of the move, to the same branch. With no eligible files, record a no-op. With an incomplete Finalization marker or a foreign path in the proposed set, no closure publication occurs.
- **AC-06 (REQ-13).** Given a direct owner invocation and a verified delivery plan, only the bound operation passes the workflow's authorization gate. A standalone invocation, forged record, stale plan, wrong PR, direct integration push, force update or refused platform operation does not authorize a mutation. A concurrent effect is preserved and later writes wait for exact reconciliation.
- **AC-07 (REQ-09, REQ-14, REQ-15).** Given timeouts after retargeting, after merge acceptance, after closure publication and at a Finalization boundary, when the same invocation resumes, then it proves any completed effect before issuing a mutation and continues from the first unverified step. A confirmed transient failure with no effect retries within the attempt limit. Pending status times out with `blocked` after the reconciliation budget. A different-target invocation sharing the checkout or Git common directory, a refusal or unresolved drift stops with exact recovery evidence and performs no duplicate mutation.
- **AC-08 (REQ-06, REQ-15, REQ-16).** Given one supported end-to-end run and a second run with an unsatisfied required review or deployment criterion, when each reaches its terminal outcome, then the first reports `complete` with no prompt, both resolved paths, all PRs and full integration revisions, Finalization and closure outcomes, decisions, recovered errors and deployment status. The second reports `blocked` at the unmet criterion, preserves partial work and identifies its same-target resume command.
- **AC-09 (REQ-03, REQ-05, REQ-14, REQ-17).** Given interruptions after writing the tracked draft before its verdict is stored, tracked Discovery state, an accepted child checkpoint, or a metadata commit intent with exact pre-action and current-state receipts, when invoking the same delivery again, then only the verified owned changes resume through the original checkpoint policy. An extra tracked path, staged mismatch or identical path with different bytes blocks the run without staging or committing the differences.
- **AC-10 (REQ-06).** Given a resolvable class-B ambiguity first encountered after an accepted RED checkpoint, when the run handles it, then the record contains the alternatives, rationale and cited source, the run resumes at the affected checkpoint without prompting, and already accepted RED bytes and commits remain intact when the decision permits it.
- **AC-11 (REQ-02, REQ-08, REQ-09, REQ-13).** Given a strict up-to-date rule incompatible with the frozen stack, a linear-history rule or provider auto-deletion of required stack refs, no merge starts when the conflict is known at preflight. Re-read the intended PR, head and target before mutation. Reject verification when a race changes the resulting base, parent or tree. Preserve the observed effect and stop later writes until it is reconciled.
- **AC-12 (REQ-08, REQ-09, REQ-12, REQ-18).** Given an unplanned descendant advance before a stack merge or closure branch creation, when the advance is disjoint and independent checks pass, then the merge uses the newly accepted parent and exact expected result tree. With overlapping paths or invalid ancestry, the next mutation is blocked and accepted closure bytes remain recoverable. A stale expected result cannot satisfy post-merge proof.

### Autonomous Decision

| Variant | Fit | Simplicity | Maintainability | Risk control | Verifiability |
|---|---:|---:|---:|---:|---:|
| Markdown stages with protected host and evidence helpers | 5 | 4 | 5 | 5 | 5 |
| Single executable pipeline | 2 | 2 | 2 | 4 | 4 |
| Markdown with an agent-maintained grant | 2 | 5 | 3 | 1 | 1 |

Selected the first variant. It preserves the repository's workflow ownership boundaries and adds executable checks only where evidence or authority must be enforced. Standalone behavior remains the compatibility baseline.

adr: ../../../adr/0038-task-030-autonomous-delivery-authority.md | Accepted

## Delivery status

The entries in this section preserve the implementation history. Current verification is recorded below.

- Source implementation and isolated verification are in progress. The ordinary invocation route uses live session capabilities and existing repository access. Full hosted execution remains to be verified.
- The earlier Claude host prototype remains in source as historical implementation. The current workflow and children use the ordinary Git and GitHub routes.
- The initial implementation `6621b22007d4a155110fe07f92490c0069973494` is integrated into `main` through PR #243 at `be72f65758f32454129e5414b5a8067c9d1fea0d`. Hosted execution and a Finalization receipt for this task remain unverified.
- The initial GNU-toolchain contract run reported 896 passes, 3 failures and 2 skips before the phase-control wording and the three reviewed dependency fingerprints were corrected. The workflow check, nested source guard and its five fixture suites, and all 23 runtime-oracle tests passed on the corrected source at that point.

### Continuation evidence — 2026-12-04

- On macOS the state fixture initially used a symlinked temporary root where the checkpoint helper expects a physical root. With that fixture corrected, all 50 focused delivery tests passed: state 14, Git evidence 9, closure 5, protected host 13, workflow contracts 5, joined handoffs 4.
- Recorded regressions for a detached checkout accepted at the target tip, missing target access preflight, unbound closure publication, a disjoint target advance and recovery after a lost closure merge response. The local guards now require an attached checkout, verify protected target rules and the authoritative revision before drafting, and bind closure branch, parent, tree and head before PR publication. A disjoint descendant can become the closure parent before branch creation, and the original closure merge plan can be reconstructed after interruption. Delivery routes scoped class-B decisions to the parent while standalone execution retains its existing gate.
- The pre-amendment acceptance gaps involved native owner binding, exclusive provider access and verified hosted operation recovery. The revised scope removes the host and exclusivity prerequisites. Shared-writer exclusion for standalone entry points and recovery through the live tool remain to be verified.
- The first staged run found a standalone class-B rail wording regression and was stopped. The corrected `scripts/sync.sh --stage` run passed the full validator (899 passed, 0 failed, 2 skipped), the three Finalization suites (111, 23 and 83 tests), source instruction lint and context budget checks. Staged Claude and Codex delivery workflows and rules matched their source bytes. The task artifact validator reported 17 passes and 3 lifecycle skips. The staged outputs provide packaging evidence only. Live installation, protected host capability and hosted integration remain unverified.

### Description Amendments

- 2026-12-04 — The owner rejected the extra launcher and requested one invocation with every required workflow approval, autonomous decisions and automatic recovery.
- Original: REQ-01, REQ-02, REQ-08, REQ-13 and REQ-18 and AC-01, AC-04, AC-06, AC-08 and AC-11 tied publishing to a separate authenticated host, a dedicated publisher and provider-enforced exclusive write access.
- Amended: A direct user invocation of `/deliver-spec` supplies all workflow authorization for the exact selected task. Use existing permitted session tools and account rights on public or private GitHub repositories. The children inherit only their authorized task operations. Routine decisions, phase transitions, publishing, ordered integration, Finalization and closure need no further workflow approval. Apply independent validation, current provider rules and exact operation checks. Read the live PR and target immediately before mutations and re-read the authoritative result afterward. A race can produce an external effect; retain it and halt later writes until reconciled if the target, parents or tree differ. Existing platform refusals remain binding. Preserve the task identity, evidence and recovery behavior.
- Scope impact: The publication subtask still owns exact authorization, verification and reconciliation. Replace its separate host implementation requirement with the direct-invocation route and test the normal session path on either repository visibility. The dependencies, decomposition and historical evidence remain applicable.
- Verification: 51 focused delivery tests passed, including literal retarget and merge preparation, wrong-target and wrong-PR rejection, and suppression of duplicate requests while an effect is pending. Instruction lint and context checks, the nested source guard and the standalone Finalization instruction tests passed. The current session has no live GitHub publication tool. The existing Claude Bash hook can still require merge approval independently of the workflow. A hosted run and revised packaging remain open.

### Closure readiness review — 2026-12-04

- GitHub and local history confirm that PRs #243 and #246 merged into `main`. An independent review found no separate historical test-only commit or accepted independent Validation receipt for those deliveries. Preserve the original execution status and evidence. The Finalization dry run reports `validation-incomplete` at `execution must be complete`.
- Follow-up regressions exposed rejected reviewed drafts during standalone-style preflight, a missing callable session for the lease, and a Finalization result that could supply a manifest or semantic change list different from the persisted journal. The repaired controller holds the lease over a live JSON session, records the exact provider operation before handing it off, and reconciles the real result before another operation. Closure now checks the result against the journal. The original delivery's evidence gap stays open.
- Follow-up test-only commits `37c44fe` and `2103653` preserve the preflight, missing session, unbound closure receipt and retry reproductions. The first test commit also reproduces the preflight and absent controller entry point in an isolated source archive. These receipts cover the follow-up fixes.
- Independent review of the follow-up found a retarget replay failure when GitHub recalculated the provisional merge SHA and structured input errors that released the session lease. The test-only commit `21e894e` preserves the reproductions. The repair compares stable retarget fields, keeps the session alive after input rejection and preserves the previous journal if an update exceeds the reader limit.
- Outstanding acceptance includes a fresh hosted run of the full skill, enforced exclusion of competing standalone writers, and authoritative named PR reads for Finalization in sessions that lack `gh`. Hosted connector access is available in this session. The Finalization helper still requires authoritative reads from its configured route.

### Retrospective TDD decision — 2026-12-04

- The owner explicitly approved a task-specific exception for the missing contemporaneous test-only commits. Preserve the actual commit order and original RED notes. Current GREEN means dated retrospective behavior and separately verified repair regressions.
- At 2026-12-04T14:36:12Z, independent `git cat-file -e` checks returned 128 for `workflows/deliver-spec.md` and `scripts/delivery-session.py` at `8d1e5653287c4e5d2a26cac55bc46fac921d8937` and returned 0 for both paths at `c9ad2d7a22506edda12f425056745fc3564305eb`. The baseline workflow stopped at ready PRs and required separate owner integration and Finalization. This is a dated baseline observation.
- The final behavioral verification is bound to the exact committed source below. Isolated provider fixtures cover orchestration and recovery. Public GitHub reads and merged repository history supply separate live evidence. Source deployment is outside the approved scope.

### Verified integration on GitHub

| Pull request | Delivered head | Merge commit | Merged at (UTC) |
|---|---|---|---|
| [#243](https://github.com/AlekseiChirkov/orchestrail/pull/243) | `6621b22007d4a155110fe07f92490c0069973494` | `be72f65758f32454129e5414b5a8067c9d1fea0d` | 2026-12-04T04:37:19Z |
| [#246](https://github.com/AlekseiChirkov/orchestrail/pull/246) | `fe9a1c8a38f5bda5f4edabfb657bc13471b02936` | `891b0dd64d29f346aee5b6baa5c503aed2585e7f` | 2026-12-04T10:13:25Z |
| [#250](https://github.com/AlekseiChirkov/orchestrail/pull/250) | `f8bc45b8e3f833691c3e153e43744f868e953004` | `7a092ff358a931eabdb477001e5d4f8d5218e511` | 2026-12-04T14:11:49Z |
| [#252](https://github.com/AlekseiChirkov/orchestrail/pull/252) | `c9ad2d7a22506edda12f425056745fc3564305eb` | `d1c26460075ed09accb9c7687aa23227bb8f2082` | 2026-12-04T14:37:00Z |
| [#253](https://github.com/AlekseiChirkov/orchestrail/pull/253) | `94851b90b91f4f99e5080bc21268c051871825f3` | `a2c4d3f247dbd344c3bb5edbc6e40e8e2163d72b` | 2026-12-04T14:47:59Z |
| [#254](https://github.com/AlekseiChirkov/orchestrail/pull/254) | `fb464fc548ff5df0fb330b0be5b2d759a0c52eeb` | `972fdfd908b07d635e87f08848a18d90ba8e56c3` | 2026-12-04T15:10:36Z |

## Execution Report

Execution complete for the amended scope. Historical approval and delivery records remain above.

## Contract Check

contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| The selected origin, repository identity, spec, target and immutable operation scope stay bound throughout the run. | PASS: The isolated binding and Git suites reject origin, spec, upstream, head and scope drift. |
| A direct owner invocation authorizes its scoped provider operation, verified at the exact checkpoint. | PASS: The owner revision delegates only the live verified operation. Handoff tests reject the wrong PR, target and generation. |
| Every accepted merge preserves the expected source and target parents and exact reviewed tree. | PASS: The three-PR fixture verifies the reachable original target parent, reviewed head and result tree. |
| A missing receipt or an unverified child result never counts as a pass. | PASS: Rejected readiness, unknown draft bytes and incomplete Finalization prevent stage advancement. |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| **AC-01 (REQ-01, REQ-02).** Given a clean supported repository with default branch `main` and an existing `dev` upstream, when invoked without `--base`, then all child delivery and integration target `dev`. When an explicit valid base is supplied, it is used throughout. Invalid or ambiguous input, a missing upstream, a spec without the refinement headings, a multi-phase input or unknown required capability produces `blocked` before any spec, task, Git or PR mutation. | PASS: Delivery state and workflow checks exercise dev defaults, exact origin/upstream, attachment and rejected input. |
| **AC-02 (REQ-03, REQ-05).** Given a tracked spec that needs refinement, when drafting succeeds, then the exact reviewed digest reaches Discovery, its permitted change enters delivery history, and the RED commit contains only tests. A non-ready draft, stale draft receipt or additional dirty path creates no implementation branch. | PASS: Draft recovery binds intended and reviewed bytes, rejects a stale verdict and preserves the clean index. Existing worker rules separate test-only commits. |
| **AC-03 (REQ-04, REQ-06).** Given a fresh quick-eligible spec and a delegated, resolvable batch question, when delivery reaches Discovery, then the recorded route is full, the quick eligibility facts remain accurate, the assumption names its actual decision source, and execution starts without a prompt. With a materially out-of-scope question, no new implementation starts until the blocker is resolved under existing rules. | PASS: Workflow and instruction checks verify full-flow selection and delegated class-B routing, with the standalone stop intact. |
| **AC-04 (REQ-07, REQ-08, REQ-09).** Given three ready stacked PRs with one PR shared by two leaves, when the stack is integrated, then exactly three PRs merge oldest-first into the selected branch. Each retarget follows verified predecessor integration, each merge uses the recorded head and observes server rules. Each dated PR receipt names the bound repository, PR and target. Each reachable merge commit has the expected target and frozen head as parents, with the verified tree. Historical bases and commits are preserved. A false receipt, wrong-parent commit, drifted head or closed-unmerged PR cannot pass. | PASS: The three-PR handoff fixture uses shared membership, retargets only after predecessors, and verifies all exact two-parent merges. |
| **AC-05 (REQ-10, REQ-11, REQ-12).** Given the verified stack and an accepted closure delta containing a tracked archive move, when Finalization completes, then one closure PR publishes the exact eligible delta, including both sides of the move, to the same branch. With no eligible files, record a no-op. With an incomplete Finalization marker or a foreign path in the proposed set, no closure publication occurs. | PASS: Real isolated Finalization creates the archive and closure fixtures prove its exact tracked staged delta and merged tree. |
| **AC-06 (REQ-13).** Given a direct owner invocation and a verified delivery plan, only the bound operation passes the workflow's authorization gate. A standalone invocation, forged record, stale plan, wrong PR, direct integration push, force update or refused platform operation does not authorize a mutation. A concurrent effect is preserved and later writes wait for exact reconciliation. | PASS: The owner revision replaces the exclusive host condition. Existing publication tests and scoped workflow checks preserve transport permissions and reject drift or foreign effects. |
| **AC-07 (REQ-09, REQ-14, REQ-15).** Given timeouts after retargeting, after merge acceptance, after closure publication and at a Finalization boundary, when the same invocation resumes, then it proves any completed effect before issuing a mutation and continues from the first unverified step. A confirmed transient failure with no effect retries within the attempt limit. Pending status times out with `blocked` after the reconciliation budget. A different-target invocation sharing the checkout or Git common directory, a refusal or unresolved drift stops with exact recovery evidence and performs no duplicate mutation. | PASS: The handoff fixture tests equivalent recovery and confirmed retries. Fake clocks verify intervals, deadline, provider cooldown and resumed cooldown. |
| **AC-08 (REQ-06, REQ-15, REQ-16).** Given one supported end-to-end run and a second run with an unsatisfied required review or deployment criterion, when each reaches its terminal outcome, then the first reports `complete` with no prompt, both resolved paths, all PRs and full integration revisions, Finalization and closure outcomes, decisions, recovered errors and deployment status. The second reports `blocked` at the unmet criterion, preserves partial work and identifies its same-target resume command. | PASS: The three-PR isolated fixture performs real Git integration and Finalization, then reopens the production session to verify original and archived paths, all PR URLs, revisions, decision, recovery, deployment and closure. A real pre-review refusal reaches the blocked report and preserves the exact same-target command. Hosting responses are controlled fixture inputs. |
| **AC-09 (REQ-03, REQ-05, REQ-14, REQ-17).** Given interruptions after writing the tracked draft before its verdict is stored, tracked Discovery state, an accepted child checkpoint, or a metadata commit intent with exact pre-action and current-state receipts, when invoking the same delivery again, then only the verified owned changes resume through the original checkpoint policy. An extra tracked path, staged mismatch or identical path with different bytes blocks the run without staging or committing the differences. | PASS: Draft interruption is checked through the session CLI. Git state and checkpoint suites reject unknown bytes and index paths, and the development child retains its exact existing reconciliation route. |
| **AC-10 (REQ-06).** Given a resolvable class-B ambiguity first encountered after an accepted RED checkpoint, when the run handles it, then the record contains the alternatives, rationale and cited source, the run resumes at the affected checkpoint without prompting, and already accepted RED bytes and commits remain intact when the decision permits it. | PASS: The real checkpoint controller accepts a failing fix-leaf test commit. The session binds the delegated decision to its canonical receipt and rejects absent or mismatched RED evidence. A reopened run keeps the accepted commit and reruns the frozen test after the fixture implementation. |
| **AC-11 (REQ-02, REQ-08, REQ-09, REQ-13).** Given a strict up-to-date rule incompatible with the frozen stack, a linear-history rule or provider auto-deletion of required stack refs, no merge starts when the conflict is known at preflight. Re-read the intended PR, head and target before mutation. Reject verification when a race changes the resulting base, parent or tree. Preserve the observed effect and stop later writes until it is reconciled. | PASS: The first publication route rejects linear history, incompatible strict updates, automatic head deletion and stale target input before saving any provider effect. The session rejects a stale pre-draft grant after a refused policy recheck or an advanced upstream. The owner amendment retains provider rules and replaces exclusivity with exact live checks and outcome reconciliation. |
| **AC-12 (REQ-08, REQ-09, REQ-12, REQ-18).** Given an unplanned descendant advance before a stack merge or closure branch creation, when the advance is disjoint and independent checks pass, then the merge uses the newly accepted parent and exact expected result tree. With overlapping paths or invalid ancestry, the next mutation is blocked and accepted closure bytes remain recoverable. A stale expected result cannot satisfy post-merge proof. | PASS: Git and closure fixtures accept a proven disjoint descendant, reject overlap, and verify the new parents and resulting tree. |

### Off-limits
| Constraint | Status |
|---|---|
| Keep standalone merge rules and protected-branch pushes unchanged. | PASS: Existing standalone merge and protected branch checks remain in the contract suite. |
| Do not authorize a mutation using a file or environment value the agent can forge. | PASS: The direct invocation supplies authority. Files and journal evidence retain their verification role. |
| Preserve unowned workspace edits and local-only knowledge. | PASS: The isolated state and closure suites preserve unowned and local-only paths. |

## Code Review

### Findings

1. Publication intent replay and checkpoint errors interrupted verified handoffs.
2. Finalization and standalone entry points needed repository-bound reads, shared writer ownership and exact draft recovery.
3. Polling and Retry-After needed enforceable limits and durable restart behavior.
4. Terminal outcomes, accepted RED decisions and provider preflight needed runtime evidence on the normal session route.

### Summary

Independent review verified the recorded repairs and the scoped historical exception. No open required findings.

## Issue List

### Approved

1. Preserve exact publication handoffs and reconciliation.
2. Verify removal of evidence and recovery blockers within the authorized tool route.
3. Enforce waiting budgets and retain confirmed provider delays.
4. Verify the final reports, decision checkpoint and supported provider rules.

### Deferred

None

## Fix-Tasks

fixes-created: complete
fixes-count: 4
Created: T-07-fix-durable-handoffs, T-08-fix-finalization-recovery, T-09-fix-bounded-reconciliation, T-10-fix-session-acceptance

## Final Verification

verification-record: {"observed_at":"2026-12-04T15:12:15.926879+00:00","provenance":"Independent clean committed-source handoff review and integration checkout replay.","coverage":"Delivery binding, shared writers, checked draft recovery, Git integration, controlled provider results, retry timing, tracked closure, public PR evidence, denied deployment, and instruction contracts. Provider fixtures are isolated; public repository observations are recorded separately.","source_tips":{".":"fb464fc548ff5df0fb330b0be5b2d759a0c52eeb"},"commands":[{"argv":["python3","-B","scripts/check-delivery-state.py"],"exit_code":0,"stdout":"","stderr":"................\n----------------------------------------------------------------------\nRan 16 tests in 6.413s\n\nOK\n"},{"argv":["python3","-B","scripts/check-delivery-git.py"],"exit_code":0,"stdout":"","stderr":".........\n----------------------------------------------------------------------\nRan 9 tests in 4.493s\n\nOK\n"},{"argv":["python3","-B","scripts/check-delivery-closure.py"],"exit_code":0,"stdout":"","stderr":".....\n----------------------------------------------------------------------\nRan 5 tests in 1.074s\n\nOK\n"},{"argv":["python3","-B","scripts/check-delivery-host.py"],"exit_code":0,"stdout":"","stderr":"............\n----------------------------------------------------------------------\nRan 12 tests in 0.001s\n\nOK\n"},{"argv":["python3","-B","scripts/check-delivery-workflows.py"],"exit_code":0,"stdout":"","stderr":"......\n----------------------------------------------------------------------\nRan 6 tests in 0.002s\n\nOK\n"},{"argv":["python3","-B","scripts/check-delivery-handoffs.py"],"exit_code":0,"stdout":"","stderr":"...............\n----------------------------------------------------------------------\nRan 15 tests in 42.755s\n\nOK\n"},{"argv":["python3","-B","scripts/check-controller-step.py","ControllerInspectionTests.test_version_exact_registry_and_repeatability","ControllerRecoveryTests.test_reconcile_red_commit_boundary_has_empty_proposal_before_receipt"],"exit_code":0,"stdout":"","stderr":"test_version_exact_registry_and_repeatability (__main__.ControllerInspectionTests.test_version_exact_registry_and_repeatability) ... ok\ntest_reconcile_red_commit_boundary_has_empty_proposal_before_receipt (__main__.ControllerRecoveryTests.test_reconcile_red_commit_boundary_has_empty_proposal_before_receipt) ... ok\n\n----------------------------------------------------------------------\nRan 2 tests in 1.838s\n\nOK\n"},{"argv":["python3","-B","scripts/check-phase-finalize.py","FinalizationChecks.test_public_pr_read_without_github_cli_remains_repository_bound","FinalizationChecks.test_shared_branch_reads_each_recorded_pull_request_once_per_assessment","FinalizationChecks.test_shared_fix_branch_members_collapse_to_unique_maximal_recorded_tip","FinalizationChecks.test_required_deployment_without_dated_revision_environment_evidence_blocks_finish"],"exit_code":0,"stdout":"","stderr":"test_public_pr_read_without_github_cli_remains_repository_bound (__main__.FinalizationChecks.test_public_pr_read_without_github_cli_remains_repository_bound) ... ok\ntest_shared_branch_reads_each_recorded_pull_request_once_per_assessment (__main__.FinalizationChecks.test_shared_branch_reads_each_recorded_pull_request_once_per_assessment) ... ok\ntest_shared_fix_branch_members_collapse_to_unique_maximal_recorded_tip (__main__.FinalizationChecks.test_shared_fix_branch_members_collapse_to_unique_maximal_recorded_tip) ... ok\ntest_required_deployment_without_dated_revision_environment_evidence_blocks_finish (__main__.FinalizationChecks.test_required_deployment_without_dated_revision_environment_evidence_blocks_finish) ... ok\n\n----------------------------------------------------------------------\nRan 4 tests in 9.185s\n\nOK\n"}]}

## Deferred

None

## Spec Sync

sync: complete
synced_at: 2026-12-04T14:51:31.970450+00:00
deltas: 2 (implemented-differently: 2, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/030-autonomous-spec-delivery.md
