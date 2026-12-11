spec_path: .ai/specs/035-retire-pipeline-skill.md
flow: full
base_branch: main

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

## Task Analysis

→ archived to state-archive.md

### Assumptions

- Coverage retirement → the owner explicitly approved removing the 16 validator identities listed in the specification on 2026-12-11. The specification records the exact scope and authority.
- flow: full — gate: 1fail 2fail 3fail 4pass. The change touches multiple code and test files, makes retired plans incapable of dispatch, changes shipped eligibility, and needs no database migration. The verified delivery child uses full Discovery before any inline contract.

## Open Questions (batch)

None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04

## Model Selection
- selection: owner-exception
- authority: On 2026-12-11 the owner explicitly authorized session-default Codex workers without catalog selection for this delivery only.
- provider: openai
- requested: none
- resolved: session default
- actual: unknown
- evidence: delivery decision session-model-approval. The local catalog remains unavailable. The plan intentionally has no model-specific request.

## Solution Design

### Variants

→ archived to state-archive.md

### Decision

Apply retirement at the existing boundaries. Match exact names and workflow entry identities. Keep historical provider evidence and offline fixtures, and verify retired executable behavior is absent from current workflows.

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Local retirement | 5 | 4 | 5 | 5 | 4 | 23 |
| Common dispatcher | 2 | 3 | 2 | 3 | 2 | 12 |

**Winner:** Local retirement reuses the existing selection, link, and source checks without adding a callable endpoint.
**Anti-overengineering check:** passed. No new dispatch layer.
**Evidence:** Specification contracts, deployment ownership implementation, golden stored-plan validation, and the pinned validator inventory.

### Scope

Retire the two installed names, related runtime-only behavior, and exact owner-approved obsolete assertions. Verify the existing supported routes and live dispatch protection for historical golden cases.

### Off-limits

Delivery eligibility, integration policy, checkpoint formats, historical fixture bytes, foreign installation content, and unapproved coverage changes.

### Invariants

Preserve historical identities, surviving tests and workflow gates, exact project ownership, and independent acceptance.

### Acceptance Criteria

Apply all thirteen specification criteria on the complete stack. Record focused evidence for each leaf and the complete validator and staged export before publication.

### Rejected

→ archived to state-archive.md

## Subtask Progress

T-01 | Retire live dispatch of historical golden workflows | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed the retirement and same-case selection coverage
  target_files: scripts/golden_cases.py, scripts/golden_runner.py, tests/golden-runs.py
  blocker: none
  notes: tdd: integration, four focused tests with 18 intended failures; frozen test file SHA-256 f70e5f97dfef9bff3aa8b8a1cc81fbd75abddd610a4e4250b61d3509df7d2931. Initial host interpreter lacked waitid; recovered with Python 3.13.18. The four frozen methods and decorators match the RED bytes and passed. Independent review confirmed no actual coverage reduction after restoring same-case workflow discrimination. Focused Linux workspace isolation, filtered-critical, and loopback checks passed.
  branch: feat/retire-golden-workflow-dispatch
  base_branch: main
  base_commit: 341b25fe739bd227446ba6cb04fd19b997cba303
  commits: 338cdd309172ffa6346ed43429feb9d9d435bffc, a75f9489d5e3f0fe4e471c82cddbf29e18cfc756, e4c2df37afee5b536a0dee5ab0a5498133326ade, e3c64de67ccdf247154f2a6e8d1d9186f9434def, cf3b1017af4158d919e0d7e15058bf7c95332390
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/298

T-02 | Retire managed legacy skill files and project links | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified exact diagnostics and companion preservation
  target_files: scripts/check-deploy-skills.py, scripts/deploy-skills.py, scripts/link-skills.sh
  blocker: none
  notes: tdd: integration, six original tests reached RED with 15 intended failures and no errors, then passed unchanged. Independent review found exact-path, unsafe-companion, and owned-companion omissions. Two corrective tests observed three intended RED failures; all eight focused tests then passed unchanged. Full deployment checker 77/77 under physical TMPDIR with isolated homes. The case-insensitive alias and physical TMPDIR failures were recovered. Independent recheck passed.
  branch: fix/retire-managed-skill-links
  base_branch: feat/retire-golden-workflow-dispatch
  base_commit: cf3b1017af4158d919e0d7e15058bf7c95332390
  commits: 0ae523983acd21d92f2dc4c42f42f8c552ad4722, b30f361cf3a12e9f82ad24fac5e75d43ef0b9caa, 8b02316c8353722f26276702c99fd477da6c8cd3, d43de6cc91b7c55701fdf37662e8e0cb2a33d523, ea112ba5580b4f32303b45af857e352e48b13f34, 7bd8c650298b2a1d1b81df4fdc619b735ff60f2e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/299

T-03 | Preserve guarded standalone recovery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified capability diagnostics and ordered handoff preflight
  target_files: workflows/spec-run.md, scripts/check-lint-instructions.py, scripts/check-context-pack.py
  blocker: none
  notes: tdd: smoke, three initial and two corrective tests failed for the expected reason, then passed unchanged. Independent review required applying held tracked cleanliness and validating present optional Finalization markers. Both corrections passed focused recheck and existing context fingerprint checks. Related retired-name lint references remain for the source removal leaf.
  branch: fix/preserve-standalone-recovery
  base_branch: fix/retire-managed-skill-links
  base_commit: 7bd8c650298b2a1d1b81df4fdc619b735ff60f2e
  commits: 377b1623bbf5d852a999f461daa606ff4a684bf2, de09c4be40ed93df661d2f0c89954b3d18a2ffb0, c164fa7dc8d84e1b768517b8123017dc086ee0b4, aa4755a08170daedb2e4cce5cb98d3cd523c2379, 5971cccf099b9de49ff9a9a4ac0c847bae50a1a8
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/301

T-04 | Remove the retired workflow from active instructions | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Decomposed during Discovery
  target_files:
  blocker: none
  notes: none
