spec_path: .ai/specs/034-codegraph-project-navigation.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- Applicable source scope and external private cache placement follow the owner-confirmed specification.
- The real release matrix exercises a verified bundle for Linux and macOS, each on x64 and arm64. Provider assets for all four were observed in upstream release metadata.
- Existing user permissions remain in force for every invoked process.
- flow: full — gate: 1fail 2fail 3fail 4pass. More than three files, new worktree invariants, and changed shipped search and deployment behavior. Managed provider indexing needs no project database migration. Full route is required for this verified delivery.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Use a private source projection, versioned official release records, and one bounded helper with scoped modules. Separate provider and caller I/O. Preserve the existing verified Git common-directory lease and use private external locks for our data. Give writing descendants a lifetime bound to lease ownership, including interrupted callers. The deployment transaction records or binds recovery-safe absolute helper provenance and exposes one canonical navigation contract to both harnesses.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
| --- | --- | --- | --- | --- | --- | --- |
| Private projection | 4 | 5 | 5 | 5 | 4 | 23 |
| Native per-host confinement | 2 | 3 | 2 | 3 | 3 | 13 |

**Winner:** Private projection, with eligibility checks before each admitted source read and immutable publication of complete cache generations.
**Anti-overengineering check:** passed. The projection is needed for external storage and input confinement on both host types.
**Evidence:** Existing deployment ownership and verified-lock patterns, supported host baseline, official provider root and storage contracts, and the scoped source requirement.

### Scope
#### In
- Exact runtime verification, safe source admission, external caching, bounded graph operations, global policy, and end-to-end evidence.
#### Out
- Remote indexing, MCP or hook registration, bulk indexing, cross-root graphs, and changes to tracked consumer files.

### Rejected
→ archived to state-archive.md

### Off-limits
- Preserve existing tracked consumer project files and existing unmanaged CodeGraph data.
- Do not weaken runtime permissions, provider publication policy, or the existing writer lease and deferral rules.
- Exclude cross-root and out-of-scope source input and never include source, query or index content in telemetry.

### Invariants
- Every graph result belongs to the requested physical worktree and its verified current eligible source snapshot.
- Every managed writing process remains serialized under verified ownership through its last permitted write.
- Existing project work can proceed through direct scoped search when graph setup or evidence is unavailable.

### Acceptance Criteria
- Both staged and live harnesses bootstrapping fresh projects find the managed helper and defer provider calls until project work.
- The managed release and cache are verified, scoped to one physical root, and stay outside consumer worktrees except for existing Git writer-lease metadata.
- The helper returns the specified bounded protocol and no stale, denied or unsafe source evidence after failure.
- Paired search runs and all real platform and fresh-session traces satisfy the specification's evidence criteria.

## Model Selection
- selection: complete
- provider: openai
- catalog: /private/tmp/orchestrail-codegraph-resume-5vi3vtt9/model-config/orchestrail/model-catalog.md
- refreshed: 2026-12-11
- fallback: openai/gpt-6.2-sol, high, confirmed by the owner for this delivery.
- support observation: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11.
- T-01 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:2db7b8f4323478362a6ac8baf98900f6d570afc1b59ba6a461d7afd20294ea84 | row: sha256:44d27797a174c8f09bbefc4e6133d0dbe7fb011118473559c3e0a33dbcbc8c56 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-02 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:f2eb94e00280e86d85ec27e25094c64390dc287e1228cd50286129ebcc3fbc9e | row: sha256:5c0720be483ca28e9681710bf0147da8827214ef402d28aa018a9ae3a910d27c | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-03 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:51059ee19325ba6c32b87f72fb36be5ba5d98267d6cd21182a50c0dd4381d752 | row: sha256:d7d7b84ad1b3873cc9ba7b66714a5e1122b07f602ec8d4b14adb7b53bdc234b3 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-04 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:8a257a031f235908c1f24d2f6c2c98157ed33dbdb6ebb160bdd0106506368090 | row: sha256:bcd8e182220e41bc37af77a8650869b03af3541920d57ff8148425d0406928a6 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-05 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:73f666015288aa37154b44206a2a3002f9a8acb907e3554bf88e38b88c8c38cc | row: sha256:d4d03f9132b33b179535b1fe5f8fa7204b90da9bf543c95b2a1f7c562d83a03f | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-06 | recommendation: openai/gpt-6.2-sol | confidence: verified | quality floor: 3 | reasoning: high (Cross-module acceptance with independently runnable checks, currently supported) | requested: none | actual: unknown | description: sha256:ac51857fb9dff519de3fbd2084f9cfbd26964ae3fa30a437c0b0046b91efdea4 | row: sha256:74d0f5f515b7c7c70b23a86a62380ec98101072addfdbfa7cdce2ef54a377636 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models

## Prior verification

- The first development attempt was based on f3ea19fbde1b3f346473d7f69e58faffee349932. Its original test commit 3e331307acfd5f2a23521a5ad82744eef3906807 and implementation commit 06dd84254e7ab06ec26f8dc0986bcc05e387bae4 remain unchanged in the isolated original checkout.
- The independent release review required rework on archive verification at extraction, deadline enforcement at publication and deterministic timing fixtures. The ten existing acceptance test cases and their scope are retained. The successor run explicitly establishes new failing evidence for the repaired base.
- The owner merged the independently published archive repair in PR #294. The new delivery starts at verified main 341b25fe739bd227446ba6cb04fd19b997cba303. The reviewed specification and its thirteen cited local sources have unchanged bytes.

## Subtask Progress
T-01 | Verify and provision CodeGraph releases | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/codegraph_release.py, scripts/check-codegraph-release.py, scripts/check-codegraph-release-safety.py
  blocker: none
  notes: none
  branch: feat/codegraph-release
  base_branch: main
  base_commit: 341b25fe739bd227446ba6cb04fd19b997cba303
  commits: none
  pr: none

T-02 | Build confined source snapshots | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/codegraph_scope.py, scripts/check-codegraph-scope.py
  blocker: none
  notes: none

T-03 | Coordinate private index generations | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/codegraph_cache.py, scripts/check-codegraph-cache.py
  blocker: none
  notes: none

T-04 | Serve bounded graph navigation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/codegraph-navigation.py, scripts/codegraph_provider.py, scripts/check-codegraph-navigation.py
  blocker: none
  notes: none

T-05 | Deploy graph navigation to both harnesses | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: harness/claude/always-on.md, harness/codex/always-on.md, rules/contract-codegraph-navigation.md, scripts/deploy-skills.py, scripts/check-deploy-skills.py, docs/name-map.json
  blocker: none
  notes: none

T-06 | Verify release and discovery evidence | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/check-codegraph-acceptance.py, docs/CODEGRAPH.md
  blocker: none
  notes: none
