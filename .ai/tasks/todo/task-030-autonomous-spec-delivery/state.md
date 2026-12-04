spec_path: .ai/specs/030-autonomous-spec-delivery.md
flow: full

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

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

T-01 | Bind and recover a delivery run | atomic-tests: red | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Recorded focused execution evidence
  target_files: scripts/delivery_state.py, scripts/check-delivery-state.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; 13 isolated Git scenarios pass for identity, clean index, reviewed bytes, common-directory ownership, resume and child writes.

T-02 | Hand the reviewed draft to development | atomic-tests: red | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Recorded focused execution evidence
  target_files: workflows/spec-draft.md, workflows/spec-run.md, workflows/discovery.md, workflows/discovery-analyze.md, scripts/check-delivery-workflows.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; source guards cover the full route and reviewed-draft handoff. The amended child uses existing session publication access.

T-03 | Prove an ordered integration outcome | atomic-tests: red | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Recorded focused execution evidence
  target_files: scripts/delivery_git.py, scripts/check-delivery-git.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; 9 Git scenarios verify expected parents and trees, stack order, readiness, disjoint changes and receipt rejection.

T-04 | Enforce host-bound publication authority | atomic-tests: red | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Applied the owner amendment to use direct invocation authority
  target_files: workflows/deliver-spec.md, rules/contract-delivery.md, rules/contract-git-flow.md, scripts/delivery_controller.py, scripts/check-delivery-handoffs.py, scripts/check-delivery-workflows.py
  blocker: none
  notes: tdd: the first amended workflow and publication checks failed against the prior host requirements and missing command generator. The revised generator matches ordinary literal GitHub requests to a frozen checkpoint and fresh PR and target facts. Hosted behavior remains unverified.

T-05 | Verify the closure publication delta | atomic-tests: red | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Recorded focused execution evidence
  target_files: scripts/delivery_closure.py, scripts/check-delivery-closure.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; 5 Git scenarios pass for exact archive, local-only, incomplete marker and staged mismatch cases.

T-06 | Orchestrate the complete delivery | atomic-tests: red | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Recorded focused execution evidence
  target_files: workflows/deliver-spec.md, rules/contract-delivery.md, scripts/delivery_controller.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: red digest — focused delivery checks first failed with the missing verification interface or instruction contract; joined fixtures exercise recorded merge, interruption at Finalization and exact closure publication or no-op. A run with live GitHub access remains to be verified.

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
- Only a verified checkpoint and active host grant authorize its exact provider operation.
- Every accepted merge preserves the expected source and target parents and exact reviewed tree.
- A missing receipt or an unverified child result never counts as a pass.

### Acceptance Criteria
- **AC-01 (REQ-01, REQ-02).** Given a clean supported repository with default branch `main` and an existing `dev` upstream, when invoked without `--base`, then all child delivery and integration target `dev`. When an explicit valid base is supplied, it is used throughout. Invalid or ambiguous input, a missing upstream, a spec without the refinement headings, a multi-phase input or unknown required capability produces `blocked` before any spec, task, Git or PR mutation.
- **AC-02 (REQ-03, REQ-05).** Given a tracked spec that needs refinement, when drafting succeeds, then the exact reviewed digest reaches Discovery, its permitted change enters delivery history, and the RED commit contains only tests. A non-ready draft, stale draft receipt or additional dirty path creates no implementation branch.
- **AC-03 (REQ-04, REQ-06).** Given a fresh quick-eligible spec and a delegated, resolvable batch question, when delivery reaches Discovery, then the recorded route is full, the quick eligibility facts remain accurate, the assumption names its actual decision source, and execution starts without a prompt. With a materially out-of-scope question, no new implementation starts until the blocker is resolved under existing rules.
- **AC-04 (REQ-07, REQ-08, REQ-09).** Given three ready stacked PRs with one PR shared by two leaves, when the stack is integrated, then exactly three PRs merge oldest-first into the selected branch. Each retarget follows verified predecessor integration, each merge uses the recorded head and observes server rules. Each dated PR receipt names the bound repository, PR and target. Each reachable merge commit has the expected target and frozen head as parents, with the verified tree. Historical bases and commits are preserved. A false receipt, wrong-parent commit, drifted head or closed-unmerged PR cannot pass.
- **AC-05 (REQ-10, REQ-11, REQ-12).** Given the verified stack and an accepted closure delta containing a tracked archive move, when Finalization completes, then one closure PR publishes the exact eligible delta, including both sides of the move, to the same branch. With no eligible files, record a no-op. With an incomplete Finalization marker or a foreign path in the proposed set, no closure publication occurs.
- **AC-06 (REQ-13).** Given a verified delivery plan versus a standalone invocation or a forged, stale or out-of-scope plan, when requesting the same merge operation, then only the verified plan can pass the workflow's Git authorization gate. Alternate transport, a synthetic or revoked grant, a concurrent PR editor, direct base push, force update, arbitrary PR and platform refusal cases produce no mutation. Existing standalone stops remain observable.
- **AC-07 (REQ-09, REQ-14, REQ-15).** Given timeouts after retargeting, after merge acceptance, after closure publication and at a Finalization boundary, when the same invocation resumes, then it proves any completed effect before issuing a mutation and continues from the first unverified step. A confirmed transient failure with no effect retries within the attempt limit. Pending status times out with `blocked` after the reconciliation budget. A different-target invocation sharing the checkout or Git common directory, a refusal or unresolved drift stops with exact recovery evidence and performs no duplicate mutation.
- **AC-08 (REQ-06, REQ-15, REQ-16).** Given one supported end-to-end run and a second run with an unsatisfied required review or deployment criterion, when each reaches its terminal outcome, then the first reports `complete` with no prompt, both resolved paths, all PRs and full integration revisions, Finalization and closure outcomes, decisions, recovered errors and deployment status. The second reports `blocked` at the unmet criterion, preserves partial work and identifies its same-target resume command.
- **AC-09 (REQ-03, REQ-05, REQ-14, REQ-17).** Given interruptions after writing the tracked draft before its verdict is stored, tracked Discovery state, an accepted child checkpoint, or a metadata commit intent with exact pre-action and current-state receipts, when invoking the same delivery again, then only the verified owned changes resume through the original checkpoint policy. An extra tracked path, staged mismatch or identical path with different bytes blocks the run without staging or committing the differences.
- **AC-10 (REQ-06).** Given a resolvable class-B ambiguity first encountered after an accepted RED checkpoint, when the run handles it, then the record contains the alternatives, rationale and cited source, the run resumes at the affected checkpoint without prompting, and already accepted RED bytes and commits remain intact when the decision permits it.
- **AC-11 (REQ-02, REQ-08, REQ-09, REQ-13).** Given a strict up-to-date rule incompatible with the eventual frozen stack, a linear-history rule or provider auto-deletion of stack refs, when known before the first merge, then no merge occurs. When competing PR base editing or competing writes to a relevant ref are available, preflight blocks integration. With the verified boundary active, simulated external attempts to retarget the PR or move the target tip after the last read are refused by that boundary. No PR merges into an unauthorized branch or against an unverified target tip.
- **AC-12 (REQ-08, REQ-09, REQ-12, REQ-18).** Given an unplanned descendant advance before a stack merge or closure branch creation, when the advance is disjoint and independent checks pass, then the merge uses the newly accepted parent and exact expected result tree. With overlapping paths or invalid ancestry, the next mutation is blocked and accepted closure bytes remain recoverable. A stale expected result cannot satisfy post-merge proof.

### Autonomous Decision

| Variant | Fit | Simplicity | Maintainability | Risk control | Verifiability |
|---|---:|---:|---:|---:|---:|
| Markdown stages with protected host and evidence helpers | 5 | 4 | 5 | 5 | 5 |
| Single executable pipeline | 2 | 2 | 2 | 4 | 4 |
| Markdown with an agent-maintained grant | 2 | 5 | 3 | 1 | 1 |

Selected the first variant. It preserves the repository's workflow ownership boundaries and adds executable checks only where evidence or authority must be enforced. Standalone behavior remains the compatibility baseline.

adr: ../../../adr/0038-task-030-autonomous-delivery-authority.md | Provisional

## Delivery status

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
