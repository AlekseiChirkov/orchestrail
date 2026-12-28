spec_path: .ai/specs/049-stacked-merge-followup.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: not-started
- validation: not-started
- finalization: not-started

## Task Analysis
The prior review left failure-path and evidence-order checks to manual probes.
Replace those probes with tests in the existing disposable Git fixtures.
Read hooks/git_rails.py to verify the independent check order and Git timeout.
Read scripts/phase-finalize.py to verify the recovery guarantee.
Read scripts/finalization_evidence.py to verify refusal reasons and binding reuse.
Read scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py
and scripts/check-phase-finalize.py to verify fixture boundaries and controls.

### Assumptions
- Full delivery. The quick gate fails on four affected files, including three test files. Existing invariants and runtime behavior stay unchanged. No schema change or migration.
- Retain the optional Git flag and document compatibility under ADR-0045. Do not change the accepted policy.
- Draft e1bb97ed7670b9b7c3acdc1440a954530fb502624e4d899091cbe0eb97c5cb8b reviewed independently. Scores 93 and 100. The handoff and attribution findings are resolved.

## Open Questions (batch)
None.

## Solution Design
### Decision
Use the existing public helper and hook fixtures. A single leaf covers the shared
stack graph and policy text, avoiding separate changes to the same safety suite.
A second fixture framework would duplicate journal and recovery setup.
No architectural change. Use the current session without model or effort overrides.

### Off-limits
No Git behavior changes, shared knowledge writes, publication of the archive,
real project cleanup, installation or deployment.

### Invariants
The hook checks leases independently. The coordinator retains original tips for
recovery and reports remote evidence first. Preserve the existing Git read budget.

## Subtask Progress
T-01 | Stacked merge regression coverage | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Defined the fixture and documentation checks
  target_files: scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py, scripts/check-phase-finalize.py, hooks/git_rails.py
  blocker: none
  notes: Preserve all existing policy decisions and exercise local fixtures only.

## Archive handoff
The portfolio coordinator owns publication after integration. Move
`.ai/specs/032-finalization-after-stacked-merges.md` under `.ai/specs/completed/`.
The verified original SHA-256 is `14e4321c6a8bf7b1a5e75fc3cb2476f27a68b88ee3551400f8c9dacc6e894909`.
Refresh the roadmap at .ai/specs/README.md, the current spec_path in
.ai/tasks/completed/032-finalization-after-stacked-merges/state.md and the
deferred index in .ai/memory/state.md. Preserve the audit history in that
state, T-01's description, ADR-0045 and fix-02-finalization-stacked-merge-heads.
The historical timing was measured without an enforced ceiling. ADR-0045 and
the recorded commit normalization were already settled at validation.
The remaining items map to AC-01 (hook), AC-02 (receipts), AC-03 and AC-04
(journal), AC-05 (ordering), AC-06 (recovery) and AC-07 (both Git read notes).

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"759e09fcbdb57b64bcb74da37e75825b7a1af4c0520396ecf2859b62f8b7a86c","effort":null,"evidence":["Codex session with authorized inherited worker, messaging and shell","Active worker inherits parent configuration without overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-28","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Active worker inherits parent configuration without overrides","row_sha256":"e0dd7c15317e0daee45e50688fc953f34bae6e2fc56ed023a865120f17cfb085","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}
