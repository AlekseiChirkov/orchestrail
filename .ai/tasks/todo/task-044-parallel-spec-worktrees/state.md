spec_path: .ai/specs/044-parallel-spec-worktrees.md
contract_version: 0.9.0
flow: full
branch_model: per-composite
adr: .ai/adr/0062-task-unknown-parallel-spec-worktrees.md (Provisional)

## Phases
- discovery: complete
- execution: not-started
- validation: not-started

## Task Analysis

→ archived to state-archive.md


### Assumptions
- Base of the stack → `origin/main` at `26651210`; the local `main` is behind and belongs to the owner's checkout (source: user, ADR-0062)
- Approval → the owner approved the specification and ADR-0062 on 2026-12-25; merge of the implementation and deployment need separate approval (source: user)
- Work location → a separate worktree; the source checkout stays unchanged while it serves live runs (source: specification Notes)
- Order of subtasks → the split in the specification Notes, one stacked branch per subtask (source: specification Notes)
- flow: full — gate: 1fail 2fail 3fail 4fail (more than three files, public contracts, several modules, irreversible operations)

## Open Questions (batch)
None

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Variant 1, chosen by the owner on 2026-12-25 and recorded in ADR-0062. New behaviour goes into small modules for locks, workspaces, numbers, knowledge and cleanup, and the existing session, controller and hook call them.

### Scope
#### In
Locks, overlap rules, worktree lifecycle, numbers, merge order, knowledge rendering, Finalization and closure from a worktree, scoped hook records, CodeGraph, deployment and workflow contracts.
#### Out
Parallel subtasks inside one specification, coordination between clones or machines, automatic conflict resolution, deployment of this change.

### Rejected
→ archived to state-archive.md

### Off-limits
- Do not change the source checkout, deployed copies, or processes, records and locks of live runs.
- Do not weaken git-rails, base branch protection, the forced push ban or exact pull request head checks.
- Do not use `--force`, `git clean`, stash or repository-wide configuration writes in the new behaviour.

### Invariants
- Interface session-locks — sessions obtain the gate, specification, worktree, allocation and integration locks only through the lock module, in the C-3 order, and receive the C-4 refusal fields
- Interface record-overlap — one decision function receives the requesting identity, checkout and operation and returns the blocking record or none under REQ-22 to REQ-25
- Interface workspace-record — the C-2 workspace record in the shared Git directory is the only source of worktree path, home branch, origin, setup and removal data
- Interface number-collision — one read-only function compares numbers added by a stack with a base commit and returns every number that the base holds under another name
- Interface knowledge-rendering — a function of file bytes, ordered deltas, replacements and relocation paths returns rendered bytes or named conflicts and writes nothing
- Interface scoped-records — records of a spec worktree live below a directory named by the SHA-256 of its physical path, and matches are counted there and in the unscoped location together
- Interface closure-attempts — the ordered C-9 attempts in the delivery record hold branch, parent, tree, head, number and state
- Subtask order, test-first evidence, independent review and recovery inside one specification stay unchanged.
- Existing delivery records, unscoped journals and version 1 receipts keep their current meaning.

### Acceptance Criteria
- Every criterion of the specification passes in temporary repositories with real processes where it names them.
- The full contract validator passes on the stack tip.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08, T-09, T-10, T-11, T-12, T-13

## Subtask Progress

T-01 | Session locks and compatibility gate | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: branch created
  target_files: scripts/delivery_locks.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-locks.py, scripts/check-delivery-state.py
  blocker: none
  notes: context-packet: implementer none — unavailable
  branch: feat/session-locks
  base_branch: main
  base_commit: 26651210d3775e3d1c3a5fafcda0f6bc3f842bf3
  commits:
  pr: none

T-02 | Overlap rules for unresolved records | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_state.py, scripts/delivery_controller.py, scripts/check-delivery-state.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes:

T-03 | Worktree provisioning and environment | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_workspace.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-workspace.py, templates/.ai/context/runbook.md
  blocker: none
  notes:

T-04 | Number reservation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_numbers.py, scripts/delivery-session.py, scripts/check-delivery-numbers.py
  blocker: none
  notes:

T-05 | Integration lock and moved base | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_controller.py, scripts/delivery_git.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/testing_candidate.py, scripts/testing_evidence.py, scripts/check-delivery-git.py, scripts/check-delivery-integration.py
  blocker: none
  notes:

T-06 | Knowledge deltas and rendering | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_knowledge.py, scripts/finalization_archive.py, scripts/check-delivery-knowledge.py
  blocker: none
  notes:

T-07 | Worktree-scoped restack and composite records | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: hooks/git_rails.py, scripts/composite_run.py, workflows/restack.md, tests/git-rails.sh, scripts/check-composite-run.py
  blocker: none
  notes:

T-08 | Finalization from a spec worktree | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/finalization_evidence.py, scripts/finalization_knowledge.py, scripts/finalization_archive.py, scripts/phase-finalize.py, hooks/git_rails.py, tests/git-rails.sh, scripts/check-phase-finalize.py, scripts/check-finalization-worktree.py
  blocker: none
  notes:

T-09 | Closure on a moving base | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_closure.py, scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-delivery-closure.py
  blocker: none
  notes:

T-10 | Worktree cleanup | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_cleanup.py, scripts/delivery-session.py, scripts/check-delivery-cleanup.py
  blocker: none
  notes:

T-11 | CodeGraph builds beside open sessions | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/codegraph_cache.py, scripts/codegraph-navigation.py, scripts/check-codegraph-cache.py
  blocker: none
  notes:

T-12 | Deployment gate | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery-session.py, scripts/sync.sh, scripts/deploy-skills.py, scripts/check-delivery-deployment.py, scripts/check-deploy-skills.py
  blocker: none
  notes:

T-13 | Workflows, rules and documentation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: workflows/deliver-spec.md, workflows/spec-run.md, workflows/spec-draft.md, workflows/bugfix.md, workflows/discovery-finalize.md, workflows/execution-finalize.md, workflows/validation-finalize.md, workflows/finalization.md, rules/contract-phase-control.md, rules/contract-delivery.md, rules/contract-delivery-recovery.md, docs/USAGE.md, .ai/context/runbook.md, .ai/specs/027-parallel-execution-program.md, scripts/check-delivery-workflows.py, scripts/validate-contracts.sh
  blocker: none
  notes:

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"372d5c44c346d7b92a2e493dd3ff7aea3cfda52f3d0dcf4709d89885797fb339","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"cb97b26416b3f863e379b66c5fce25d0ed3ebab24fef39a8b62e94f4b4d5c924","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"2dd976410b421b7498488d817835ae7ea49c09d7eb4633f922610d548aa14ab2","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"2262579cf7a04e5a3e93668b44324d9806dc3651a8088cc920befe00b2a0d921","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"9a43182c99544a43034eedb31f4146be6c92224151a42171d22c3d21740386cf","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"842115a41801df646c1997a9ede7dcc71201e454572c93108e906adadfed69e8","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"835ea27b6e36aa10a527ca354067b31a573b7aab500a040113e68568b8c19324","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"cac64eeab0e62617348874c06416841693979eeecac6035551156a63e35ece76","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"a5a163f394efbea5e4a0d1898a493734a24660a08db7c83521f8b2c42e56b357","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"0ceb746f6fae9323ee518a0e46a560b4bf01b0005cf16da1b52a7a3804061028","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"268ad26b86b3867cf519d042722d66a5e63cb448cdaf81c14be5d1f73e2bf874","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"c3472f40c1300c62a3aa350b5d9b438e5bf348f996385220a750467998c3302c","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"b7299bbd2ae6806bd41ed29ca4e7d4374f9a854bd1e97f392640527c69544085","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"7b1af7d495e8987a702664d6adf53553477a06bcd3db6185a76537ed51f0fc5b","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-08":{"confidence":"preliminary","description_sha256":"aef77b104a6deca1af10007e24fb07c00d246a1ecfdf1af6979675bd02091d20","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"2eab8473d9cc474e9b8c284baa2040ab05576a1e87c91ff91778f59002d829ae","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-09":{"confidence":"preliminary","description_sha256":"06a8f7cf9d436a6fd00b1fe07da3fff56442a9279c6aca42dbf4427d0448c473","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"246e0d880024c7c078863af541c9b9d7d6984895a6d69871c02acce610c90088","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-10":{"confidence":"preliminary","description_sha256":"b40cb5ac4fc75ca106d84a9b01a0acd5b178ebf55c99a5544965ffcdc0b1a40a","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"d5190d4f76c5cf69655761ef8a7426a296ec46c9afd690695bffa904822aee98","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-11":{"confidence":"preliminary","description_sha256":"5390f7f1b1855fd9d7a59929eafbc796a23e7c445ac57ef618ce0659f9d230e7","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"da2503ed8acd81ce6660a8fd07b87449a9409e9a1f549bb91dcdd94c2a74deff","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-12":{"confidence":"preliminary","description_sha256":"bb4557ff63620dfd597b6f801ca7f890e0a3a4b9ca86e1bc462408fe328b9721","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"14f27604a090366e270b24f9725a9b12a6e14267592f6517306ac815e40ee807","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-13":{"confidence":"preliminary","description_sha256":"4802dce3df36021651598d8fefb189922c811606c2b528d8503d4cf6549764fe","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"1be524e83e2f540b50e70e268b1f49ee9f0eb38ecced62b95d749ef1688b16b3","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}
