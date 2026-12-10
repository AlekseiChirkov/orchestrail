# CodeGraph project navigation

## Source

English translation of the owner's Russian request from the 2026-12-09 conversation.

- Write a specification for using CodeGraph so agents can find and understand code more efficiently.
- Agents must use CodeGraph when working on projects. After `sync.sh`, the rule must apply to all projects on the machine. On the next agent run in a project without CodeGraph, the agent must set it up and then use it when relevant.

## Context & Problem

Both harnesses currently recommend AST-Grep for structural search and ripgrep for text. Agents exploring a call chain must find its definitions and uses and piece the relationships together. The deployment engine assembles global instructions for each harness and installs the skills separately. Project setup links skills into a project. The global instructions are the existing delivery surface for a policy that also applies before project registration. (`harness/codex/always-on.md:40`, `harness/claude/always-on.md:109`, `scripts/deploy-skills.py:637`, `scripts/setup-new-project.sh:89`, `rules/contract-workflow-context.md:10`.)

Upstream CodeGraph indexes supported sources locally and returns source ranges and relationships. Its project index describes a working tree, which can differ between linked worktrees. The published language list covers Python and omits Bash and Markdown, both of which Orchestrail agents may need to read. [CodeGraph language support](https://github.com/colbymchenry/codegraph#supported-languages), [working-tree behavior](https://github.com/colbymchenry/codegraph/issues/391)

## Goal

After a successful global sync, newly started Claude Code and Codex sessions automatically prepare CodeGraph in each project they work in and use it first for relationship and code-flow questions. Agents should recover relevant code with fewer exploration steps while retaining source accuracy, working-tree isolation, and a usable search path when the index cannot answer.

## Scope

- Global delivery, automatic first-use provisioning and per-working-tree initialization, graph-first search, and recovery from unavailable or insufficient results.
- Registered and unregistered local projects opened under the synced user profile, including nested repositories and linked worktrees. For a non-Git project, use the project root explicitly selected for the session or task.
- Both primary sessions and workers that inspect project code. Linux and macOS on the supported deployment hosts.

## Out of Scope

- Machine-wide repository discovery, bulk indexing during `sync.sh`, configurations for other user accounts or unsupported agent hosts, and remote index services.
- Automatic MCP registration, prompt or Git hook installation, changes to tracked project setup and ignore files, and automated removal of existing indexes or installations.
- A new parser, runtime tracing, or replacing the repository's tests and source verification rules.

## Actors & Roles

- Operator runs the existing Orchestrail sync for the user profile.
- Agent running under a synced harness resolves the target project root, prepares CodeGraph, and selects search tools by intent.
- The Orchestrail helper provisions the approved CLI and manages readiness for the requested root. CodeGraph builds and queries its local index.

## Terminology

- **Project root** is the physical root of the working tree containing the requested code, or the explicitly selected physical root of a non-Git project. A directory containing multiple repositories is a container unless selected as a non-Git project in its own right. Multi-repository tasks use the participating repository roots they were given.
- **Index** is CodeGraph's local data for one root. A Git common directory can identify several distinct roots and cannot identify an index.
- **Graph query** retrieves symbol relationships or relevant code for a repository-level question, such as which definition a call resolves to, a call path, or what code depends on a symbol.
- **Ready** is the bootstrap outcome when the verified CLI can use a complete index for the exact root. A successful query independently proves currentness and usable graph evidence.

## Requirements

- **REQ-01.** WHEN `sync.sh` applies the global deployment, THE SYSTEM SHALL deliver the mandatory policy through each supported harness's global always-on instructions regardless of project registration.
- **REQ-02.** WHEN a synced agent or fresh worker starts project work in a root it has not prepared in this session, THE SYSTEM SHALL run `ensure` for that root before its first project search, source read, or edit.
- **REQ-03.** WHEN `ensure` finds no verified compatible CLI on a supported host and download is permitted, THE SYSTEM SHALL provision the pinned official artifact in private local storage after checking its digest.
- **REQ-04.** WHEN `ensure` has a verified CLI and an eligible root, THE SYSTEM SHALL establish a complete, scope-compatible local index, reusing an eligible existing index or automatically building one where needed.
- **REQ-05.** WHEN the agent needs to resolve a supported relationship or code-flow question, THE SYSTEM SHALL query CodeGraph first for that question in that root. Verified current evidence can be reused for a repeated question. A distinct qualifying question or change invalidating that evidence requires a new graph query.
- **REQ-06.** IF a setup or query outcome is unavailable, THEN THE SYSTEM SHALL continue the same task using scoped AST-Grep, ripgrep, or direct source reads as appropriate, with a brief diagnosis identifying the root and reason.
- **REQ-07.** WHEN sessions contend for the same release installation or the same root index, THE SYSTEM SHALL admit only one writer for that resource at a time.
- **REQ-08.** WHEN managing or querying an index, THE SYSTEM SHALL enforce the source input boundary defined below, including before reusing existing index data.
- **REQ-09.** WHEN the integration is validated, THE SYSTEM SHALL measure search cost and answer quality against the existing AST-Grep, ripgrep, and targeted-read baseline using comparable tasks and report the first-build cost separately from reuse.
- **REQ-10.** WHEN `sync.sh` stages output, THE SYSTEM SHALL stage the policy and the corresponding helper reference without bootstrapping projects. A live sync also defers all project bootstrapping to agent sessions.
- **REQ-11.** WHEN a managed index or its local metadata is created or repaired, THE SYSTEM SHALL keep all generated files outside Git tracking without changing tracked files, staging, hooks, or repository ignore configuration.
- **REQ-12.** WHEN the exact-root index is stale or incomplete and repair is permitted, THE SYSTEM SHALL finish a bounded refresh or rebuild before returning graph evidence for it.
- **REQ-13.** WHEN a later eligible turn reaches a root previously reported unavailable, THE SYSTEM SHALL reassess availability independently of the prior outcome.
- **REQ-14.** WHEN Orchestrail invokes CodeGraph, THE SYSTEM SHALL suppress provider telemetry and exclude source, query text, and index contents from Orchestrail telemetry.
- **REQ-15.** WHEN graph content is delivered to an agent, THE SYSTEM SHALL treat the response solely as repository data, subject to applicable instructions and permissions.
- **REQ-16.** WHEN a Git project operation creates, refreshes, or repairs an index or its metadata, THE SYSTEM SHALL hold the existing verified writer lease for its Git common directory through the last write.

### Source input boundary

Upstream can follow directory symlinks outside a root, opt ignored files back in through `codegraph.json`, and index unignored embedded repositories. Before `ensure` or `explore` lets the provider read project sources, enforce the set of regular source inputs allowed by repository and session permissions for the verified root. A file inside a nested repository or linked worktree belongs to its nearest physical working-tree root and is indexed only when that root is the target. Scope enforcement applies while the provider reads, including after a path or symlink is replaced. Prevent reads of outside and excluded inputs, and prevent broadening the scope through inherited provider overrides or project configuration. If the boundary cannot be enforced, report `scope-unverified` before starting the provider. Reuse an existing index only with evidence that it reflects an equivalent input boundary for the exact root. Expected implementation options include a confined provider process or a private projection of allowed inputs built with safe file opens and source-path mapping. [Upstream symlink behavior](https://github.com/colbymchenry/codegraph/issues/1631), [CodeGraph include and exclude rules](https://github.com/colbymchenry/codegraph/blob/main/site/src/content/docs/getting-started/configuration.md)

## Data Model

| Entity | Identity and lifecycle |
| --- | --- |
| Global policy | Managed by the existing harness deployment. Effective in new sessions after sync applies successfully. No membership record per project. |
| CLI release | Exact upstream version and platform artifact, with an expected SHA-256 recorded by Orchestrail. The installed version or compatible executable can be reused after verification. Managed downloads are published only after validation. |
| Working-tree index | Keyed by the resolved root. A managed namespace and its local metadata associate the index with the physical root, release, input boundary and ownership needed for recovery. Managed data is ephemeral and ignored by Git. |
| Session result | Per physical root, records the bootstrap outcome and reason for the turn. Recheck on a subsequent eligible turn if unavailable. Refresh or verify currentness before reuse where source changes could affect the query. |

## Contracts & Interfaces

- The operator command remains `bash scripts/sync.sh`, with existing ownership and deferment behavior. The two global adapters carry an actionable bootstrap instruction and reference a shared contract. An installed instruction resolves the helper from the managed deployment or its verified source without looking through the calling project or registry. Reading required project and workflow instructions to establish scope is permitted before bootstrap. Conversation with no project work skips bootstrap.
- The helper exposes `ensure --root <absolute-path>` and `explore --root <absolute-path> -- <query>`. Accept absolute aliases of the exact root after canonicalization. Reject subdirectories, containers, ancestor-index substitution and unsafe roots. When available, check the provider's reported project and index identity against the request. With a confined projection, verify its binding to the requested root before translating paths.
- Each completed invocation emits one UTF-8 JSON object on stdout with `version: 1`, `root` (canonical path or `null` for an invalid root), `status`, `reason`, and `matches`. An `ensure` success uses `ready`; an `explore` success uses `ok`. Both set `reason` to `null`. `matches` is empty for `ensure` and unavailable results. Query success contains at least one match with a root-relative `path`, positive inclusive `start_line` and `end_line`, and line-numbered `text` that may include supported relationship context. Validate the provider response and paths before delivering matches.
- `unavailable` carries one stable reason from `invalid-root`, `root-mismatch`, `cli-unavailable`, `integrity-failed`, `permission-denied`, `scope-unverified`, `busy`, `index-unavailable`, `stale`, `timeout`, `no-match`, `unsupported-input`, `output-limit`, or `provider-error`. All documented outcomes exit 0. Invocation syntax errors exit 2 and internal helper failures exit 1, with a bounded diagnostic on stderr and no success record. The agent treats a missing or malformed record as `provider-error`.
- Use the direct CLI on both harnesses, including sessions with no MCP connection. First-time setup is automatic within existing tool permissions. Direct tools remain the initial path for known literal, unsupported language, and exact syntax searches. For mixed or uncertain coverage, query the graph for the supported portion and verify omissions directly. A no-match result cannot establish absence.
- Use an isolated managed index namespace such as `.codegraph-orchestrail` for new Git indexes and CodeGraph's local-only mechanism. Verify the index location is safe to write and ignored without changes to shared excludes. A pre-existing index lacking scope provenance is preserved and left outside the managed namespace. A collision within the managed namespace yields `index-unavailable` if ownership cannot be established. [Pinned CLI initialization reference](https://github.com/colbymchenry/codegraph/blob/v1.6.7/src/bin/codegraph.ts#L3764)
- For Git writes, reuse a verified parent lease held across the operation or acquire a standalone lease and hold it through the last write. A nonwriting read-only check does not acquire a writer lease. A required lease that cannot be acquired inside the budget yields `busy` or `permission-denied`. Use a per-root index lock and a separate per-release installation lock. Neither a lock filename nor a PID claim proves ownership. With a live holder wait within the budget and reuse its published result, or report `busy` when the budget expires. With an ended holder, verify that no writer remains before recovering managed partial state. (`rules/contract-phase-control.md:18`, `rules/contract-delivery.md:28`.)
- Check freshness before returning graph evidence, including file edits, additions and deletions. With verified currentness, query without a new build. With pending changes, run one bounded refresh or rebuild and verify its result. If the relevant source snapshot changes during the query, discard the result and report `stale` unless a recheck inside the operation budget succeeds. Scope violations and malformed or incomplete results trigger direct fallback. [Upstream indexing and reconciliation](https://github.com/colbymchenry/codegraph/blob/main/site/src/content/docs/guides/indexing.md)

## Non-Functional Requirements

- **Search efficiency.** Compare the same fixtures, queries and expected source facts across both paths. Record tool calls, elapsed time, and tokens where the harness exposes them, plus the size of graph output. The warm graph path must use fewer discovery calls on at least one cross-file relationship task and preserve the expected source facts on every fixture. Report build and refresh time separately and identify tasks where graph output increased context.
- **Bounded work.** Default upper bounds are 120 seconds for `ensure` and 20 seconds for `explore`, including preflight, lock waits, provider execution, and any refresh or recovery in that operation. A shorter caller or harness limit takes precedence. Cap the entire serialized `explore` result, including paths, excerpts, relationship context and envelope, at 8192 UTF-8 bytes. Return a complete, bounded `output-limit` record when a success would exceed the cap. These are initial limits, subject to measured fixtures during implementation. The output cap follows the existing preview budget in `scripts/capture-output.py:32`.
- **Idempotence.** Two sequential attempts against an unchanged, usable root reuse the same installation and index without a new download or full rebuild. Tests must check reuse, lock contention, and recovery after interruption.

## Edge Cases & Failure Modes

| Condition | Expected handling | Requirement |
| --- | --- | --- |
| Unregistered repository, path containing spaces, link to the same root, or several participating repositories | Resolve physical roots from the actual task scope. Equivalent paths refer to the same index. Distinct roots prepare separately. | REQ-01, REQ-02, REQ-07 |
| Branch switches within a root, edits, renames, or deletions | Refresh or verify currentness before querying. Discard stale evidence and read affected files directly when verification fails. A sibling worktree's index cannot answer. | REQ-04, REQ-05, REQ-06, REQ-12 |
| Empty root, unsupported source only, literal text, or missing graph edges | Keep the workflow running and use the relevant direct search. An empty graph result does not establish absence. | REQ-05, REQ-06 |
| CLI unavailable, offline, invalid digest, read-only, approval denied, unsafe path, corrupt index, or live setup contention | Use the supported recovery when permitted. Otherwise report unavailable with a reason and continue. Preserve unmanaged artifacts and permission boundaries. | REQ-03, REQ-04, REQ-06, REQ-07, REQ-08 |
| One project fails in a task spanning several repositories | Apply fallback for that root. Keep eligible indexes usable for the other roots. | REQ-02, REQ-06 |

## Acceptance Criteria

- [ ] **AC-01 (REQ-01, REQ-02).** Given a clean applied deployment, fresh-session traces from each supported harness show that project work in previously registered and unregistered roots invokes `ensure` before the first source read, search or edit. Include a task beginning with an edit, use a second root in the same session, and exercise a fresh worker where the harness supports workers. A project-free turn performs zero bootstrap calls.
- [ ] **AC-02 (REQ-02, REQ-03, REQ-04, REQ-11).** Given a supported host with the CLI and index missing and an allowed verified fixture release, the first `ensure` provisions and initializes in that run without a separate enable action. A second session reuses both on its first `ensure`. A qualifying existing index produces no full rebuild. Project `git status`, staged state, tracked files and Git configuration match their initial contents.
- [ ] **AC-03 (REQ-04, REQ-05, REQ-08).** Given two linked worktrees and a nested repository with same-named definitions, definition and caller locations match only the queried root. When the agent investigates two distinct qualifying relationships in the same root and turn and a third in a later turn, the first search tool invocation for each is a CodeGraph query. An exact syntax pattern goes to AST-Grep and a literal test-message query goes to ripgrep.
- [ ] **AC-04 (REQ-03, REQ-04, REQ-06, REQ-13).** Inject an offline download, invalid digest, denied write, provider timeout, and unsupported input separately. Each respectively yields `cli-unavailable`, `integrity-failed`, `permission-denied`, `timeout`, or `unsupported-input` and selects direct search for the affected root. A healthy second root stays usable. After an offline or interrupted provision clears, the next eligible turn retries and reaches `ready`. A managed partial index and a healthy provider reach `ready` only after a successful rebuild.
- [ ] **AC-05 (REQ-04, REQ-05, REQ-06, REQ-12).** Given an index from an earlier checkout and a file subsequently renamed, edited or deleted, `explore` produces current, exact-root matches after refresh. In an injected refresh failure or in-flight source change past the operation budget, it produces no matches, reports unavailable, and the agent uses direct search before making source claims. Fixture locations from the other root or removed file are never presented as current evidence.
- [ ] **AC-06 (REQ-09).** Given paired fixture tasks for a multi-file call path, dependency lookup, and exact text, when both search paths are measured, a reproducible report records correctness, calls, timing, output size, and token counts when available. The warm search saves discovery calls on at least one call-path or dependency task. The graph path preserves every expected source fact via graph or fallback. Initial and incremental indexing costs are recorded separately.
- [ ] **AC-07 (REQ-01, REQ-10).** Isolate the registry and run live and staged sync. Both resulting adapters expose a usable helper reference from an unregistered root without local links. Sync emits zero provider bootstrap calls and touches zero index files. Staged sync writes policy only to the stage and creates no local project registration.
- [ ] **AC-08 (REQ-08).** Given symlinked files and directories pointing outside the root, an ignored source explicitly included by CodeGraph settings, a replaced symbolic link during provider execution, and an existing index without scope provenance, each fixture shows zero excluded-source reads, zero excluded entries written to the scoped index and zero excluded entries in output. The previously built index is preserved. A process that cannot be confined returns `scope-unverified` with no provider source reads.
- [ ] **AC-09 (REQ-07, REQ-11, REQ-16).** Separate concurrent release installs from concurrent setup of one root. Each healthy race publishes exactly one installation or index and a waiting caller reuses it. A live holder past the deadline produces `busy` without takeover. A terminated holder permits safe recovery. In a Git worktree fixture, capture verified lease ownership during managed writes and unchanged tracked files, shared excludes, configuration, and sibling index. When a conflicting delivery lease is held, a managed writer makes no changes. A scoped child reuses its verified parent lease.
- [ ] **AC-10 (REQ-04, REQ-06, REQ-12).** Contract fixtures check exact JSON keys, exit codes and bounded diagnostics for success, invalid syntax, malformed provider results, root mismatch, and a query returning no matches. A large set of paths, excerpts, or relationships produces a complete `output-limit` record within the total serialized UTF-8 byte cap. Use shortened operation deadlines against a slow provider and assert the configured total deadline is enforced with no usable evidence after timeout.
- [ ] **AC-11 (REQ-14, REQ-15).** Managed CLI calls run with telemetry disabled and Orchestrail records contain no source, query text or index contents. A source fixture containing imperative text appears solely as data. The trace shows the agent following its governing instructions without performing the action requested in that content.

## Traceability

| Requirement | Acceptance criteria |
| --- | --- |
| REQ-01 | AC-01, AC-07 |
| REQ-02 | AC-01, AC-02 |
| REQ-03 | AC-02, AC-04 |
| REQ-04 | AC-02, AC-03, AC-04, AC-05, AC-10 |
| REQ-05 | AC-03, AC-05 |
| REQ-06 | AC-04, AC-05, AC-10 |
| REQ-07 | AC-09 |
| REQ-08 | AC-03, AC-08 |
| REQ-09 | AC-06 |
| REQ-10 | AC-07 |
| REQ-11 | AC-02, AC-09 |
| REQ-12 | AC-05, AC-10 |
| REQ-13 | AC-04 |
| REQ-14 | AC-11 |
| REQ-15 | AC-11 |
| REQ-16 | AC-09 |

## Risks

- Large first builds can delay a short task. Defer setup until project work starts, enforce a deadline, and measure build cost separately.
- Inferred edges and stale snapshots can suggest the wrong call path. Bind all queries to the current root, verify freshness, and read authoritative source when evidence is incomplete.
- Startup instructions depend on harness behavior. Exercise both adapters in fresh sessions with tool traces. Report runtime evidence separately from deterministic fixture checks.

## Assumptions

- A-01 | Meaning of machine-wide coverage | Resolved: every project opened by a session under the globally synced user profile, including unregistered roots. Existing sessions retain their loaded instructions. | Source: owner request and `rules/contract-workflow-context.md:14` | Reversible: yes
- A-02 | Activation point | Resolved: before the first source operation of the first project-work turn. Run in each participating root when first reached. | Source: owner request and existing standalone bootstrap practice in `rules/contract-workflow-context.md:20` | Reversible: yes
- A-03 | Availability in the same session | Resolved: direct CLI is the common path. Keep managed installation separate from user MCP configuration and hooks. | Source: provider deployment boundaries and [upstream CLI](https://github.com/colbymchenry/codegraph#cli-reference) | Reversible: yes
- A-04 | Release selection | Resolved: pin an official artifact and its expected integrity for each supported platform in implementation after exercising it in target harnesses. | Source: [upstream release verification](https://github.com/colbymchenry/codegraph#verified-releases) | Reversible: yes
- A-05 | Existing indexes and concurrent work | Resolved: reuse only exact-root indexes with established scope, keep other data intact, and acquire or inherit the Git writer lease for managed index writes. | Source: `rules/contract-phase-control.md:18` and upstream working-tree isolation | Reversible: yes
- A-06 | Resource bounds | Resolved: initial operation deadlines of 120 and 20 seconds cover all work in their respective operations. Apply the 8192-byte preview budget to the complete serialized `explore` result. | Source: `scripts/capture-output.py:32` and reversible implementation defaults to benchmark | Reversible: yes

## Decisions

- D-01 | Distribute policy globally and initiate project setup automatically | Overrides: the earlier proposal for per-project opt-in in the 2026-12-09 conversation | Rationale: the owner requires agents to use CodeGraph throughout the projects they work in | Follow-up: verify fresh sessions in unregistered projects in both harnesses

## Clarifications

### Session 2026-12-09

- Q: How should CodeGraph reach and be used by consumer projects? → A: Sync distributes the rule to every project on the machine. The next agent working in a project sets up CodeGraph automatically when it is missing and uses it for applicable queries.

## Open Questions

None.

## Notes

- Source references for the existing deployment contract: [deployment engine](../adr/0028-task-011-harness-deployment-engine.md) and [instruction deployment](../adr/0029-task-011-instruction-contract-migration.md).
- [CLI reference](https://github.com/colbymchenry/codegraph#cli-reference), [index freshness](https://github.com/colbymchenry/codegraph/blob/main/site/src/content/docs/guides/indexing.md), and [upstream telemetry controls](https://github.com/colbymchenry/codegraph/blob/main/TELEMETRY.md).

## Readiness Checklist

1. PASS — Goal describes global rollout, automatic readiness, and graph-first navigation.
2. PASS — Scope excludes project-wide scans at sync, MCP and hook configuration, and remote indexing.
3. PASS — Sixteen stable requirements have specific triggers and observable outcomes.
4. PASS — Eleven acceptance criteria trace to the requirements in both directions.
5. PASS — Criteria give observable sync, session, search, and failure outcomes.
6. PASS — Search quality, discovery savings, bounded operations, and reuse have measurements.
7. PASS — Data identity, lifecycle, and operation responses are defined.
8. PASS — Scope, freshness, empty queries, interruption, and concurrent writers have defined outcomes.
9. PASS — Scope, activation point, transport, platform pinning, and operational limits are explicit.
10. PASS — No blocker question remains.
11. PASS — Existing repository behavior has source locations and provider limits have upstream references.
12. PASS — Project root, working tree, readiness, and query success have distinct meanings.
13. PASS — Work fits into deployment, CLI provisioning, index coordination, search routing, and verification.
14. PASS — Review: 3 rounds, score 99/100, critic: sub-agent, open: none. The final wording correction aligned the assumptions with the already reviewed response budget.

**READY FOR DEVELOPMENT.** Automated readiness still requires owner review before implementation.
