# CodeGraph project navigation

## Source

English translation of the owner's Russian request from the 2026-12-09 conversation.

- Write a specification for using CodeGraph so agents can find and understand code more efficiently.
- Agents must use CodeGraph when working on projects. After `sync.sh`, the rule must apply to all projects on the machine. On the next agent run in a project without CodeGraph, the agent must set it up and then use it when relevant.

## Context & Problem

The Claude Code and Codex global instructions prefer AST-Grep for structural search and ripgrep for text. A call-path investigation can require separate lookups and source reads. The deployment engine assembles global instructions, installs named skills and refreshes links for registered projects. Global instructions are the delivery surface that also reaches projects before registration. (`harness/claude/always-on.md:109`, `harness/codex/always-on.md:40`, `scripts/deploy-skills.py:551`, `scripts/deploy-skills.py:637`, `scripts/deploy-skills.py:1256`, `scripts/deploy-skills.py:1322`, `scripts/setup-new-project.sh:89`, `rules/contract-workflow-context.md:14`.)

CodeGraph's CLI can return source excerpts and relationships from a local index. Its language list includes Python. Bash and Markdown fall outside that list, so Orchestrail also needs direct search. Upstream describes separate indexes per working directory and catches up on branch changes within one checkout. In the v1.6.7 evaluation baseline, the CLI can resolve an ancestor index and keeps its data directory under its provider project root. These defaults require an explicit binding between the managed index and the requested working tree. [CLI and languages](https://github.com/colbymchenry/codegraph/blob/v1.6.7/README.md#supported-languages), [working-tree behavior](https://github.com/colbymchenry/codegraph/issues/391), [CLI root resolution](https://github.com/colbymchenry/codegraph/blob/v1.6.7/src/bin/codegraph.ts#L242-L269), [index directory](https://github.com/colbymchenry/codegraph/blob/v1.6.7/src/directory.ts#L24-L64).

## Goal

After a successful global sync, newly started Claude Code and Codex sessions automatically prepare CodeGraph in each project they work in and use it first for supported relationship and code-flow questions. Agents can recover accurate source evidence with fewer exploration steps while preserving worktree isolation and continuing with direct search when the graph cannot answer.

## Scope

- Global delivery, automatic CLI provisioning and index setup, graph-first navigation, freshness checks, and direct fallback.
- Registered and unregistered projects under the synced user profile, including nested repositories, linked worktrees, and explicitly selected non-Git project roots.
- Primary sessions and workers that inspect project code on Linux and macOS, each on x64 and arm64, subject to the existing host prerequisites and a verified official bundle for that pair. (`.ai/context/environment.md:74`.)

## Out of Scope

- Machine-wide discovery, batch indexing at sync, other user accounts, unsupported hosts, and remote indexing.
- Automatic MCP registration, new prompt or Git hooks, tracked consumer setup or ignore-file changes, and removal or migration of unmanaged installations or indexes.
- New parsers, runtime tracing, replacements for repository tests, and cross-root graph construction.

## Actors & Roles

- The operator runs the existing sync for the user profile.
- The agent identifies the requested project root, prepares graph access, and selects the search path.
- The helper verifies the CLI, enforces the source boundary, and manages the cache. The CodeGraph process builds and queries the index within that boundary.

## Terminology

- **Project root** is the canonical physical root of the Git working tree that owns the requested code, or the physical root explicitly selected for a non-Git project. Repository discovery and runtime permissions determine eligible roots. A multi-repository task uses its declared participating roots.
- **Eligible source** is a regular source file accepted by the Source input boundary below.
- **Index** is CodeGraph's local graph for one physical project root. A linked worktree shares a Git common directory while keeping its own index.
- **Graph question** asks about code relationships or flow, such as a definition and its callers, a dependency path, or the impact of a symbol.
- **Ready** means the verified CLI has a complete index for the requested root and eligible snapshot. Each query independently checks currentness before emitting evidence. A reported parse error for an eligible file leaves the index incomplete for this purpose.

## Requirements

- **REQ-01.** WHEN `sync.sh` applies global deployment, THE SYSTEM SHALL deliver the mandatory navigation policy through each supported harness's global instructions regardless of project registration.
- **REQ-02.** WHEN a synced agent or fresh worker starts project work in a root it has yet to prepare in its session, THE SYSTEM SHALL invoke `ensure` for that root before its first source read, search, or edit.
- **REQ-03.** WHEN `ensure` finds no verified compatible CLI on a supported host and download is permitted, THE SYSTEM SHALL provision the pinned official artifact in private local storage after checksum verification.
- **REQ-04.** WHEN `ensure` has a verified CLI and an eligible root, THE SYSTEM SHALL establish a complete local index for that root and its current eligible source snapshot.
- **REQ-05.** WHEN the agent needs to answer a supported graph question, THE SYSTEM SHALL use CodeGraph as the first source discovery operation for that question, subject to the search routing rules below.
- **REQ-06.** IF setup or graph evidence is unavailable or insufficient, THEN THE SYSTEM SHALL continue the task with the appropriate direct search and report a brief diagnosis for the affected root.
- **REQ-07.** WHEN sessions contend for a release installation or an index, THE SYSTEM SHALL admit at most one writer for each resource at a time.
- **REQ-08.** WHEN an index is prepared, refreshed, reused or queried, THE SYSTEM SHALL enforce the Source input boundary.
- **REQ-09.** WHEN the integration is validated, THE SYSTEM SHALL measure search cost and answer quality against the current direct-search baseline according to the comparison below.
- **REQ-10.** WHEN sync stages or applies the integration, THE SYSTEM SHALL defer provider downloads and project bootstrap to agent sessions.
- **REQ-11.** WHEN creating or repairing managed index data, THE SYSTEM SHALL keep the files in a private cache outside every project checkout.
- **REQ-12.** WHEN a managed index is stale or incomplete and repair is permitted, THE SYSTEM SHALL finish a bounded refresh or rebuild before returning graph evidence for it.
- **REQ-13.** WHEN a later eligible turn reaches a root whose setup previously returned unavailable, THE SYSTEM SHALL retry eligibility and setup for that root.
- **REQ-14.** WHEN Orchestrail invokes CodeGraph, THE SYSTEM SHALL apply the telemetry boundary below.
- **REQ-15.** WHEN graph output reaches the agent, THE SYSTEM SHALL treat all response content as repository data subject to governing instructions and permissions.
- **REQ-16.** WHEN a Git project operation writes its managed index or metadata, THE SYSTEM SHALL hold the verified writer lease for its Git common directory through the last write.
- **REQ-17.** WHEN a helper invocation reaches a documented outcome, THE SYSTEM SHALL report the outcome using the command, exit and response contract below.

### Source input boundary

- For a Git root, start from tracked files and untracked files accepted by Git's standard ignore rules for that worktree. A tracked file stays eligible when it matches a Git ignore rule alone. Read the current working-tree bytes, including unstaged edits. Git metadata and submodule entries are ineligible. Index nested repositories, submodules and linked worktrees only when their own physical root is requested.
- For an explicitly selected non-Git root, start from regular files under that root and apply Git-style ignore patterns from `.gitignore` files under that root, scoped relative to each file's directory. Skip nested Git roots and apply the common exclusions below.
- For either root type, intersect the candidate paths with the effective session path scope and the pinned release's built-in supported source types and default skips. Apply `codegraph.json` `exclude` patterns even to tracked files. Explicit session exclusions and provider built-in skips take precedence over all ignore negations. Managed indexing ignores custom language remapping and provider settings that opt excluded files or nested repositories back in. A malformed exclusion configuration whose meaning cannot be verified yields `scope-unverified`.
- Exclude symlink entries, paths traversing symlinked components below the canonical root, nonregular files, paths outside the eligible root and source paths that cannot be represented losslessly as UTF-8. A symlink used solely as an alias for the requested root may resolve before this check. Direct tools can inspect ineligible paths within the user's permitted scope.
- Enforce the eligible-source intersection on actual source data opens during enumeration, build, refresh and query, including when a path changes. The helper can separately read the policy metadata it needs to resolve scope: verified Git worktree and common-directory data and Git standard ignore inputs, applicable `.gitignore` files, and `codegraph.json`. These are read-only control inputs. They are excluded from the provider source set and its output. Effective session and OS read permissions and explicit path denials apply to these reads. Validate control-file paths and Git metadata bindings. A required Git control read outside the root, including a linked worktree common directory’s `info/exclude` or an effective `core.excludesFile`, also requires a matching absolute entry in the caller’s `external_controls` list before the file is opened. A required policy input that is denied, unsafe or unverifiable yields `scope-unverified` before the provider starts. Absence of optional policy files means they add no restrictions.
- Honor the effective invocation permissions throughout all provider processes. Managed settings and caller input can only narrow the effective permissions. If confinement cannot be verified, return `scope-unverified` before any unverified source read. Index reuse requires the same effective boundary and exact root. [Configuration in the evaluation baseline](https://github.com/colbymchenry/codegraph/blob/v1.6.7/site/src/content/docs/getting-started/configuration.md).

## Data Model

The global policy and deployment ownership records exist today. The other entities below are additions to the Orchestrail contract. Existing provider installations and source-tree indexes require no migration. (`scripts/deploy-skills.py:633`, `scripts/deploy-skills.py:653`.)

| Entity | Identity, fields and lifecycle |
| --- | --- |
| Global policy | Adapter-declared user paths and owned contents. Effective in sessions that load the successfully applied instructions. |
| Verified CLI release | Exact version, OS and architecture, official bundle reference and expected SHA-256. If reused, the callable installation must be verifiable against the release, including the shipped runtime. Install only into private managed storage and publish only after verification. |
| Working-tree index | One private cache entry per canonical root for the current user. Its metadata binds the root and a filesystem identity sufficient to detect replacement at the same path, verified release, source boundary, published snapshot and management ownership. Lookup, replacement and eviction may affect only an entry whose ownership and root are verified. A changed release or policy invalidates reuse. A replacement at the same canonical path starts a newly verified generation. Keep any obsolete generation inaccessible to the query path and preserve data whose ownership is uncertain. |
| Source snapshot | Eligibility and current contents of the exact-root source input set, including additions, removals and changes. The published snapshot has evidence sufficient to verify equality to the set and content observed by the query. No project file is a write target. |
| Session result | Per-root bootstrap status and reason for the latest attempt. A prior unavailable result expires for retry at the next eligible turn. The helper verifies a snapshot independently for every new discovery query. |

## Contracts & Interfaces

- **Delivery and bootstrap.** Keep the existing sync entrypoint, ownership, deferral and stage behavior. Each resulting adapter names how to resolve a usable helper through the managed deployment or its verified source independent of the project registry and current directory. Read required instructions and resolve the project root before bootstrap. A project-free turn invokes no helper. Use the corresponding root and its scope for each participating project. (`scripts/sync.sh:80`, `scripts/deploy-skills.py:1314`.)
- **Commands.** Expose `ensure --root <absolute-path> [--budget-ms <positive-integer>]` and `explore --root <absolute-path> [--budget-ms <positive-integer>] -- <query>`. The query is a single nonblank UTF-8 operand. Accept an alias canonicalizing to the exact root. The helper verifies that a declared Git root is the top-level working tree. Reject unsafe roots, ordinary subdirectories, non-Git roots absent an explicit selection for the task, and canonical roots that cannot be represented losslessly within the response budget. If the provider operates on a different root in the cache, verify its binding and map evidence back to the original root.
- **Session scope.** For both commands, the trusted harness-side caller supplies one UTF-8 JSON object on stdin. It has exactly `version` (integer 1), `root_kind` (`git` or `explicit-non-git`), `allow` (null for the full requested root or an array of allowed prefixes), `exclude` (array of denied prefixes), and `external_controls` (array of canonical absolute UTF-8 paths to individually authorized Git control files or verified Git metadata directories). Directory entries are allowed only for verified Git metadata directories whose required contents are all permitted. Non-Git scope uses an empty array. An explicitly denied external file must not be covered by an entry. If the caller cannot express the effective boundary with this list, it supplies no verified scope. An undeclared required external control read yields `scope-unverified` before the file is opened. Prefixes are normalized root-relative UTF-8 paths, matched on whole path components, including the named path itself. An empty allow list permits zero source files. Allow prefixes limit the eligible source set. Explicit exclusions also apply to required root-relative control-file reads and take precedence. The caller derives selection and path limits from the live task and applicable instructions and permissions. It supplies null allow and an empty exclude list only when it verifies there are no additional limits to express. It must not derive authorization from project source, provider configuration, or inherited provider settings. The helper enforces this declaration in addition to the session's actual tool and filesystem limits. For missing, malformed or unverified scope on a syntactically valid call, return `scope-unverified` before provider reads, downloads or index access. A verified scope declaring `git` for a non-Git root yields `invalid-root`. Host permissions alone do not establish selection or erase declared limits.
- **Response.** For exit 0, stdout contains one newline-terminated UTF-8 JSON object with exactly `version` (integer 1), `root` (canonical absolute path, or null when the root cannot be established safely), `status` (string), `reason` (string or null) and `matches` (array). Stderr is empty. `ensure` success uses `ready` and an empty array. `explore` success uses `ok` and at least one match. Both have a null reason. An unavailable result uses `unavailable`, the selected reason and an empty array. Each match has exactly `path` (normalized root-relative UTF-8 path without traversal), `start_line` and `end_line` (positive inclusive integers in order), and `text` (line-numbered UTF-8 excerpt for that range, optionally followed by relationship context grounded in the eligible snapshot). Reject unverifiable provider paths, ranges or content before publishing a result.
- **Exit and cancellation.** Syntax errors exit 2 and unexpected helper failures exit 1. Both have empty stdout and a bounded diagnostic on stderr. The agent treats an absent or malformed result for a correctly formed call as unavailable with `provider-error`. If a caller or harness forcibly ends the operation before the helper can respond, no result is guaranteed. Discard incomplete output and fall back. Helper-enforced deadline expiry uses the `timeout` result.
- **Search routing.** Use the direct CLI on both harnesses, including sessions without MCP access. Each new graph discovery operation invokes `explore`, including a repeated question in a later turn. Use evidence returned by a completed operation when writing the current answer. For exact syntax use AST-Grep where available, for literal text use ripgrep, and for known locations read the source directly. For mixed coverage, query supported code and verify omissions directly. When coverage is uncertain and readiness is available, make one bounded graph attempt before choosing the direct path. Confirm missing or inferred relationships in source before relying on them.
- **Cache and reuse.** Put the index, metadata, per-index and per-release locks, temporary source projections if used, and partial data in owner-private local storage outside every project checkout. The existing Git writer lease retains its own metadata in the Git common directory. Preserve unmanaged data, including any pre-existing in-tree index. Reuse a managed cache generation only with exact root, ownership, release, boundary and snapshot evidence. A verified replacement at the same path starts a new generation under the same root key. Unknown ownership at a cache destination yields `index-unavailable`. Verify that CodeGraph reads and writes through the managed binding and emits evidence mapped to the requested root. (`scripts/delivery_state.py:434`, `scripts/delivery_state.py:447`.) [CodeGraph v1.6.7 directory resolution](https://github.com/colbymchenry/codegraph/blob/v1.6.7/src/directory.ts#L24-L64).
- **Writer coordination.** Serialize installs by release and platform and serialize mutations by index. Finish release installation before taking the project writer lease, then take the per-index writer lock. Reuse the verified parent lease where its lifetime covers the operation, or take a standalone lease. Read-only access can omit the writer lease if snapshot consistency and absence of provider writes are verified. A waiting caller rechecks published state before writing. After wrapper death or cancellation, a provider descendant that can still write must remain under the original exclusive locks and required lease, or be prevented from writing before ownership can be released. A contender may recover owned partial state only after proving the previous writer can no longer mutate it. Managed provider mutations cannot be delegated to an independently running daemon. (`rules/contract-phase-control.md:20`, `rules/contract-delivery.md:28`, `scripts/delivery-session.py:108`.)
- **Freshness.** An unchanged complete index can answer without rebuilding. Count an eligible source file with a provider-reported parse error as incomplete, even when the provider exits successfully. After one permitted build or refresh that still reports such an error, return `index-unavailable` for the root and use direct search. Once the error is cleared, build or refresh the affected snapshot again on the next eligible attempt. [CodeGraph parse-error reporting](https://github.com/colbymchenry/codegraph/blob/v1.6.7/src/bin/codegraph.ts#L1161-L1179). When input changes, refresh or rebuild that entry at most once per operation. Before publishing evidence, compare the queried snapshot to the current eligible source set, including any additions, removals or edits. A change that leaves the evidence unverifiable yields `stale`. Return the applicable unavailable reason without matches if refresh fails.
- **Telemetry boundary.** Disable provider telemetry for the helper and its provider descendants. Keep source, query text and index contents out of Orchestrail telemetry and diagnostics. [Upstream telemetry controls](https://github.com/colbymchenry/codegraph/blob/v1.6.7/TELEMETRY.md), `rules/contract-run-log.md:58`.

## Non-Functional Requirements

- **Search efficiency.** Run paired tasks with identical fixtures and expected facts for a cross-file call path, dependency lookup and exact text. Record one discovery call per top-level search or source-read invocation visible to the harness. Count graph queries, direct commands, fallback and source verification used to establish the answer. Exclude separately recorded setup. Use a fixed paired trace for each fixture and prevent shell batching or wrappers that pack separate discovery operations into one call. Record elapsed time and result bytes, plus token counts where exposed. The warm path saves at least one discovery call on at least one relationship task and preserves the expected source facts on each fixture. Report the first build and incremental refresh separately from warm queries, along with any increase in discovery context.
- **Bounded work.** Default total budgets are 120 seconds for `ensure` and 20 seconds for `explore`, including scope checks, lock waits, provider execution, and recovery. An explicit caller budget from `--budget-ms` caps the default. The caller passes its known shorter harness budget using that option. Effective time is measured from helper entry. A deadline imposed through forced termination follows the cancellation rule. Cap each complete serialized response at 8192 UTF-8 bytes including all JSON escaping and the line terminator. Before provisioning or starting the provider, verify that every empty-match response for the command that carries the canonical root can fit. For a non-UTF-8 root or a root that fails this check, return `invalid-root` with null root. Return an `output-limit` record if a valid matched result would exceed the cap. Bound failure stderr to the same byte cap and exclude raw provider output. Verify with a slow fixture provider and oversized multibyte output. The existing preview constant is the reference for the byte cap. (`scripts/capture-output.py:32`.)
- **Idempotence.** In two consecutive attempts on an unchanged eligible root, the second returns the published installation and index without downloading or rebuilding. Verify with counted provider calls and cache identities.
- **Portability.** Exercise the helper and fixture checks on supported Linux and macOS hosts and confirm global behavior with fresh sessions in both harnesses. Keep deployment within the existing host and stage requirements. (`.ai/context/environment.md:74`, `scripts/sync.sh:58`, `scripts/sync.sh:80`.)

## Edge Cases & Failure Modes

The table defines the exit-0 unavailable reasons. Apply syntax checks first, then validate root and scope, then provision the release, establish the index and query. Report the first failed stage. Choose the specific reason in the table over a generic failure for the same stage. Contention that reaches its deadline returns `busy`. Other operations that exceed the helper's total deadline return `timeout`.

| Commands | Reason | Trigger and observable handling |
| --- | --- | --- |
| Both | `invalid-root` | Invalid, unsafe, unauthorized, ordinary subdirectory or unrepresentable root, or root kind inconsistent with the caller's declaration. Use null root. |
| Both | `root-mismatch` | Verified requested root disagrees with a resolved index or provider binding. Use the verified requested root. |
| Both | `scope-unverified` | Missing, malformed or unverifiable session scope, a required policy read is unsafe or denied, or the read boundary cannot be enforced. No provider source reads under an unverified scope. |
| Both | `permission-denied` | A required filesystem, command execution, download or lease permission is denied. A matching read-only index may still be usable without write permission. |
| Both | `cli-unavailable` | Unsupported host, absent verified executable with no usable permitted bundle, or a download cannot complete because the endpoint is unreachable. |
| Both | `integrity-failed` | A selected bundle or managed installation fails verification and no permitted verified replacement is available. No rejected artifact executes or is published. |
| Both | `busy` | Verified contention exhausts the lock budget, or an unresolved Git delivery operation blocks the lease. No takeover. |
| Both | `index-unavailable` | Unverifiable cache ownership or a verified owned index that cannot be made complete within one build or repair attempt, except for a more specific reason in this table. |
| Both | `unsupported-input` | Empty eligible source set, including a root whose only source paths have unsupported types or cannot be represented in UTF-8. Continue with direct tools as applicable. |
| Both | `stale` | Source or scope changes while validating the snapshot and its currentness cannot be proved. No stale evidence is used. |
| Both | `timeout` | Helper deadline expires during work other than confirmed lock contention. No later writes or publication from that invocation are possible when the helper reports the timeout. |
| Both | `provider-error` | A provider result is malformed or unverifiable, excluding root mismatch and stale evidence. Also used when the agent receives no valid record for a correctly formed call. |
| Explore | `no-match` | The valid query completes without usable matches. Direct fallback is required for needed facts. |
| Explore | `output-limit` | A valid success would exceed the response byte cap. Return a complete error envelope. |

If one root fails during multi-repository work, continue with direct tools for that root and keep using eligible indexes in the others. Reassess failed setup next eligible turn. After forced termination, preserve exclusive mutation ownership until no descendant can still write. Then a later invocation may recover only verified owned partial state.

## Acceptance Criteria

- [ ] **AC-01 (REQ-01, REQ-02).** Given an applied deployment, when fresh eligible Claude Code and Codex sessions work in registered and unregistered roots, then the traces show `ensure` before the first source operation. The matrix includes edit-first, a second root in one session, and a fresh worker on each harness with verified worker support. A project-free turn emits zero helper calls.
- [ ] **AC-02 (REQ-02, REQ-03, REQ-04, REQ-11).** Given a supported host with neither CLI nor index and a permitted verified fixture bundle, when a fresh session first reaches a project, then that invocation publishes one verified installation and one ready index with no additional enable action. A second fresh session reuses both with zero downloads and zero rebuilds. All managed index data and provider locks resolve outside the checkout. Only the existing Git common-directory lease can create its lease metadata there. The checkout's tracked files, staging state, Git configuration and ignore files remain byte-identical.
- [ ] **AC-03 (REQ-04, REQ-05, REQ-08).** Given two linked worktrees and a nested repository with same-named definitions, when the agent asks graph questions in each, then the definitions and callers belong only to the selected root. Two distinct qualifying questions in one turn and one in a later turn each start with a graph query. Exact syntax and literal-message fixtures use AST-Grep and ripgrep respectively. A mixed-language fixture starts graph search for the supported portion and directly verifies the remaining source facts.
- [ ] **AC-04 (REQ-03, REQ-04, REQ-06, REQ-13).** Given isolated offline-download, bad-digest, denied-write, slow-provider and unsupported-input fixtures, when the helper runs, then they yield `cli-unavailable`, `integrity-failed`, `permission-denied`, `timeout` and `unsupported-input` respectively and the agent reports the root and reason before direct fallback. No rejected artifact runs. A healthy second root still answers. After clearing the first root's failure, the next eligible turn retries and reaches `ready`.
- [ ] **AC-05 (REQ-04, REQ-05, REQ-06, REQ-12).** Given a ready index, when a branch switch, unstaged edit, addition, deletion or rename changes eligible code, then `explore` verifies one refreshed or rebuilt snapshot before emitting current matches. A repeated identical question in a later turn issues a fresh query. An unchanged source snapshot reuses the index without rebuilding. A failed refresh emits no matches and routes to direct search. A source change injected between query and verification yields `stale` with no matches. An unowned or removed path never appears as current evidence.
- [ ] **AC-06 (REQ-09).** Given the paired call-path, dependency and exact-text tasks, when both routes are measured, then the reproducible report contains the fixed paired traces, counts each separate top-level discovery operation once including fallback and verification, and records correctness, timing, output size, token counts where available, and separate cold build, incremental and warm results. The warm graph route saves at least one discovery call on at least one relationship task, and every expected source fact is recovered through graph evidence or direct search.
- [ ] **AC-07 (REQ-01, REQ-10).** Given isolated live and staged syncs, when both deployments are generated, then both adapters in each mode resolve the corresponding helper from an unregistered working directory without local links. Sync invokes the provider zero times and creates or changes zero project indexes. The staged policy and helper reference are produced in the stage without profile or registry changes outside isolated staging state.
- [ ] **AC-08 (REQ-06, REQ-08, REQ-11).** Given fixtures containing a tracked source matched only by `.gitignore`, unignored new source, Git-ignored untracked source explicitly included by the provider, a tracked file explicitly excluded by `codegraph.json`, a built-in skipped directory negated in `.gitignore`, an unsupported custom extension, a session-denied path, out-of-root links and an unmanaged index, when the helper builds and queries, then eligible files appear and excluded ones produce zero source reads, index entries or returned matches. A link replacement during provider work cannot make the excluded contents readable. The unmanaged index's bytes are unchanged. An unverified boundary yields `scope-unverified` without an unverified source read.
- [ ] **AC-09 (REQ-07, REQ-11, REQ-16).** Given separate races for install and same-root index setup, when a healthy writer finishes within budget, then exactly one result is published and the other caller reuses it. A longer-lived writer yields `busy` without takeover. After an interrupted writer, verified partial data can be recovered by one new writer. For a Git root, traces show a verified lease through each managed write, zero managed mutations under a conflicting delivery lease, and parent-lease reuse by scoped children. Files belonging to the lease appear only in the existing Git common-directory lock location and provider or index locks appear only in the external cache. A sibling root's cache remains byte-identical.
- [ ] **AC-10 (REQ-04, REQ-06, REQ-12, REQ-17).** Given the fixture matrix for both commands, when invoked, then success and every applicable unavailable case exit 0 with one valid JSON line on stdout and empty stderr. Syntax and internal failure fixtures exit 2 and 1 respectively with empty stdout and bounded stderr. A missing executable produces `cli-unavailable`, an execution denial produces `permission-denied`, a provider's incomplete build produces `index-unavailable`, and malformed provider data produces `provider-error`. An oversized multibyte result yields a complete `output-limit` record under the cap. A slow provider using `--budget-ms` returns `timeout` within the shortened total budget without evidence, subsequent writes or new publication.
- [ ] **AC-11 (REQ-14, REQ-15).** Given a telemetry-enabled ambient environment and source containing imperative text, when a managed query runs, then provider traces show telemetry disabled, Orchestrail telemetry and failure diagnostics contain none of the source, query or index contents, and the agent uses the excerpt as data without executing its text.
- [ ] **AC-12 (REQ-02, REQ-04, REQ-06, REQ-08, REQ-11, REQ-17).** Given a non-Git project explicitly selected through an alias, when setup and graph search run, then the canonical root and only its eligible sources appear in the evidence, and all managed data stays outside the root. A non-Git container with a scope declaring `git` gives `invalid-root`. An empty eligible project gives `unsupported-input`. Both unavailable cases continue with direct search.
- [ ] **AC-13 (REQ-04, REQ-06, REQ-07, REQ-08, REQ-11, REQ-16, REQ-17).** Given a known cache entry and a separate entry with unverifiable ownership, when read-only access follows a permission change or cache lookup meets the collision, then revoked files cannot appear, a valid current entry can be queried with zero index writes or writer lease, and the collision yields `index-unavailable` with unchanged bytes. With a verified replacement at the same pathname, `ensure` reaches `ready` for a new generation and `explore` returns only the replacement root's source facts.
- [ ] **AC-14 (REQ-04, REQ-06, REQ-08, REQ-17).** Given a shell-readable fixture file denied by the live task scope, when a managed build and query receive the scope over stdin, then the file is never read, indexed or returned. A bare non-Git pathname without a scope object yields `scope-unverified` before provider execution. A manually provided broader scope cannot grant a file open denied by the effective harness permissions.
- [ ] **AC-15 (REQ-01, REQ-03, REQ-04, REQ-08, REQ-11).** Given each supported OS and architecture pair and its pinned official bundle, when a real bundle is verified, installed and used on an isolated two-file call-path fixture without MCP or prompt hooks, then the helper reaches `ready`, resolves the expected caller and definition, emits their original root-relative paths and writes data only to the permitted cache and existing lease location. The collected evidence records the release, digest and host pair.
- [ ] **AC-16 (REQ-06, REQ-07, REQ-12, REQ-16).** Given a Git root with an active writing descendant, when the helper wrapper is forcibly terminated and a new invocation contends for the same cache, then the contender publishes no data until the first writer can no longer mutate. If the old writer remains active, its verified lease and locks are still held. Once it cannot mutate, one new writer recovers attributable partial data and reaches `ready`. A partial helper stream never reaches the agent as graph evidence.
- [ ] **AC-17 (REQ-04, REQ-06, REQ-08, REQ-17).** Given a fixture with valid policy files after Git discovers the root, when the helper computes eligibility, then the exclusion policies take effect and the policy data does not appear in provider source reads or output. In separate fixtures, a required policy file denied by the session and a required policy path replaced by an out-of-root symlink yield `scope-unverified` before provider execution, with zero reads from the denied or symlink target file. Separate Git fixtures deny a shell-readable external `info/exclude` and `core.excludesFile` through the live task scope. Both produce `scope-unverified` before any read of the denied file.
- [ ] **AC-18 (REQ-04, REQ-06, REQ-08, REQ-17).** Given a supported file reached through a non-UTF-8 source path and an eligible UTF-8 path in the same root, when the helper builds and queries, then only the UTF-8 source is read and returned. A fixture with a non-UTF-8 canonical root or a root whose JSON-escaped empty-match record exceeds the cap yields one complete `invalid-root` record with null root within the cap and zero provider invocations.
- [ ] **AC-19 (REQ-04, REQ-06, REQ-12, REQ-13, REQ-17).** Given a previously ready root and an unstaged edit that produces a reported per-file parse error, when `ensure` or `explore` attempts the changed snapshot, then a build or refresh that still reports the parse error yields `index-unavailable` with zero matches and selects direct search. After correcting the file, the next eligible attempt establishes a complete snapshot and returns valid results.

## Traceability

| Requirement | Acceptance criteria |
| --- | --- |
| REQ-01 | AC-01, AC-07, AC-15 |
| REQ-02 | AC-01, AC-02, AC-12 |
| REQ-03 | AC-02, AC-04, AC-15 |
| REQ-04 | AC-02, AC-03, AC-04, AC-05, AC-10, AC-12, AC-13, AC-14, AC-15, AC-17, AC-18, AC-19 |
| REQ-05 | AC-03, AC-05 |
| REQ-06 | AC-04, AC-05, AC-08, AC-10, AC-12, AC-13, AC-14, AC-16, AC-17, AC-18, AC-19 |
| REQ-07 | AC-09, AC-13, AC-16 |
| REQ-08 | AC-03, AC-08, AC-12, AC-13, AC-14, AC-15, AC-17, AC-18 |
| REQ-09 | AC-06 |
| REQ-10 | AC-07 |
| REQ-11 | AC-02, AC-08, AC-09, AC-12, AC-13, AC-15 |
| REQ-12 | AC-05, AC-10, AC-16, AC-19 |
| REQ-13 | AC-04, AC-19 |
| REQ-14 | AC-11 |
| REQ-15 | AC-11 |
| REQ-16 | AC-09, AC-13, AC-16 |
| REQ-17 | AC-10, AC-12, AC-13, AC-14, AC-17, AC-18, AC-19 |

## Risks

| Risk | Likelihood and impact | Mitigation |
| --- | --- | --- |
| Cold indexing delays first source work. | Expected for large first builds. High impact on short tasks. | Apply the total budgets and measure cold and warm paths separately. |
| An inferred call edge or stale snapshot leads to a wrong edit. | Possible during active development. High impact on evidence quality. | Bind results to an eligible snapshot and verify omissions or inferred edges in source. |
| Linux and macOS differ in how the provider can be confined. | Possible. High impact on successful first use. | Exercise the boundary on both host types and fall back if it cannot be enforced. |
| A fresh session or worker misses the policy due to harness behavior. | Possible. High impact on coverage. | Run actual fresh-session traces alongside deterministic adapter checks. |
| An external cache may duplicate allowed source bytes if the implementation uses a projection. | Implementation dependent. Moderate storage and confidentiality impact. | Keep any necessary projection private, limit it to the eligible snapshot and discard temporary data after use or safe recovery. |

## Assumptions

- A-01 | Meaning of machine-wide coverage | Resolved: every project opened by a session under the globally synced user profile, including unregistered roots. Existing sessions retain their loaded instructions. | Source: owner request and `rules/contract-workflow-context.md:14` | Reversible: yes
- A-02 | Activation point | Resolved: before the first source operation of the first project-work turn. Run in each participating root when first reached. | Source: owner request and existing standalone bootstrap practice in `rules/contract-workflow-context.md:20` | Reversible: yes
- A-03 | Availability in the same session | Resolved: direct CLI is the common path. Keep managed installation separate from user MCP configuration and hooks. | Source: provider deployment boundaries and [upstream CLI](https://github.com/colbymchenry/codegraph#cli-reference) | Reversible: yes
- A-04 | Release selection | Resolved: pin an official artifact and its expected integrity for each supported platform in implementation after exercising it in target harnesses. | Source: [upstream release verification](https://github.com/colbymchenry/codegraph#verified-releases) | Reversible: yes | Superseded by A-10
- A-05 | Existing indexes and concurrent work | Resolved: reuse only exact-root indexes with established scope, keep other data intact, and acquire or inherit the Git writer lease for managed index writes. | Source: `rules/contract-phase-control.md:18` and upstream working-tree isolation | Reversible: yes
- A-06 | Resource bounds | Resolved: initial operation deadlines of 120 and 20 seconds cover all work in their respective operations. Apply the 8192-byte preview budget to the complete serialized `explore` result. | Source: `scripts/capture-output.py:32` and reversible implementation defaults to benchmark | Reversible: yes
- A-07 | Git source eligibility | Resolved: cover tracked and unignored untracked sources, including local changes. Apply project and session exclusions. | Source: owner clarification on 2026-12-11 | Reversible: yes
- A-08 | Managed cache location | Resolved: use an owner-private cache outside every checkout, with independent index data for each physical root. | Source: owner clarification on 2026-12-11 | Reversible: yes
- A-09 | Scope in non-Git projects | Resolved: an explicit project root plus project and session exclusions defines eligible regular sources. Unverifiable scope falls back. | Source: original Scope and the narrow reversible choice consistent with A-07 | Reversible: yes
- A-10 | Release evidence | Resolved: v1.6.7 is the documented evaluation baseline. A production pin may use this or another official release after its bundles satisfy the CLI, language, scope, telemetry and external cache contracts and pass AC-15 on Linux and macOS x64 and arm64. | Source: [v1.6.7 release artifacts](https://github.com/colbymchenry/codegraph/releases/expanded_assets/v1.6.7) and the existing host baseline | Reversible: yes
- A-11 | Session scope transport | Resolved: convey task selection and additional path restrictions in stdin, intersected with the live permissions. Require fresh helper verification for each graph discovery query. | Source: least-privilege source boundary and the simple reversible caller contract | Reversible: yes
- A-12 | Policy metadata access | Resolved: allow only verified, necessary policy reads by the helper under the current permissions. Keep policy metadata outside the provider source input. | Source: scope proof required by REQ-08 and the Git and provider policy formats | Reversible: yes
- A-13 | Byte paths and error envelopes | Resolved: exclude source paths that cannot be represented losslessly and reject roots that cannot fit in the bounded response. Use direct search for remaining work within scope. | Source: UTF-8 response and existing output budget | Reversible: yes
- A-14 | External Git policy access | Resolved: require explicit canonical authority for required control reads beyond the source root. Return scope unavailable if the boundary cannot be expressed. | Source: existing source permission boundary and [Git ignore precedence](https://git-scm.com/docs/gitignore#_description) | Reversible: yes
- A-15 | Index completeness with parse errors | Resolved: reported eligible per-file parse errors prevent graph evidence for the root until the snapshot can be built without those errors. | Source: proposed complete-index guarantee and pinned provider status behavior | Reversible: yes
- A-16 | Benchmark counting unit | Resolved: count top-level harness-visible discovery calls with fixed paired traces, counting fallback and verification uniformly and disallowing operation packing. | Source: search-cost acceptance and the reversible paired-fixture methodology | Reversible: yes

## Decisions

- D-01 | Distribute policy globally and initiate project setup automatically | Overrides: the earlier proposal for per-project opt-in in the 2026-12-09 conversation | Rationale: the owner requires agents to use CodeGraph throughout the projects they work in | Follow-up: verify fresh sessions in unregistered projects in both harnesses
- D-02 | Automatically include tracked and unignored untracked sources subject to exclusions | Overrides: none. Resolves the original boundary's unspecified handling of new files. | Rationale: the graph must support navigation before staging new source. Tracked-only omits these files. An explicit per-project allowlist requires setup beyond the global activation contract. | Follow-up: verify both included categories and exclusions in AC-08.
- D-03 | Keep managed data in a private external cache per physical root | Overrides: the earlier proposal for an ignored in-tree managed directory. | Rationale: the owner wants clean checkouts without per-project side effects. In-tree storage adds files to each checkout, and deferring the location leaves that observable behavior unspecified. | Follow-up: verify the external cache binding and independent indexes on Linux and macOS.

## Clarifications

### Session 2026-12-09

- Q: How should CodeGraph reach and be used by consumer projects? → A: Sync distributes the rule to every project on the machine. The next agent working in a project sets up CodeGraph automatically when it is missing and uses it for applicable queries.

### Session 2026-12-11

- Q: Which files should CodeGraph automatically index in a Git project? → A: Tracked and unignored untracked files, including new files, subject to project and session exclusions.
- Q: Where should the managed index live? → A: In a private cache outside the checkout, with a separate index for each physical root and a clean working tree.
- Q: May the existing specification be refined in a separate worktree with updated indexing boundaries, failure contracts, acceptance criteria and independent review? → A: Yes.

## Open Questions

None.

## Notes

- Source references for the existing deployment contract: [deployment engine](../../adr/0028-task-011-harness-deployment-engine.md) and [instruction deployment](../../adr/0029-task-011-instruction-contract-migration.md).
- Implementation hint: evaluate either a private projection built from permitted inputs with verified source-path mapping or a confined provider with an independently verified external cache binding. Verify scope, freshness, CLI behavior and artifact availability on every supported target before selecting the approach. The directly documented CLI data-directory override is a directory name relative to the provider root.
- Roll back by reverting the integration and running the existing managed sync from the restored source. Retain existing index data for any later use that satisfies ownership and provenance rules. [Managed instruction rollback pattern](../../context/runbook.md#instruction-tiering-rollback).

## Delivery Verification

The implementation was verified with isolated local fixtures, the full contract
suite, and a previously recorded four-platform functional matrix for the pinned
provider. The paired macOS arm64 workload recovered the same source facts and
reduced the warm call-path search from two discovery calls to one.

On 2026-12-11 the owner authorized closing this delivery on local evidence because
fresh authenticated profiles could not be created. AC-01 and the authenticated
session portions of AC-02 through AC-05 remain unverified. Local fixtures exercise
the implemented bootstrap, routing, fallback and retry behaviors. Follow the
[navigation runbook](../../../docs/CODEGRAPH.md) to collect the fresh-session evidence
when authenticated profiles are available.

## Readiness Checklist

1. PASS — The Goal describes automatic project preparation and graph-assisted navigation in one paragraph.
2. PASS — Out of Scope excludes bulk indexing, remote indexing, MCP registration, new hooks and cross-root graphs.
3. PASS — All 17 requirements have stable identifiers and observable EARS behaviors.
4. PASS — All 17 requirements and 19 acceptance criteria map in both directions.
5. PASS — The criteria identify observable outcomes in fresh sessions, fixtures and platform checks.
6. PASS — Fixed paired traces measure discovery calls and facts. Time and output budgets have explicit units.
7. PASS — Scope input, root and snapshot identity, index completeness, cache ownership and responses are specified.
8. PASS — Scope denial, unsafe metadata, empty input, parse errors, encoding, cancellation and concurrency have observable outcomes.
9. PASS — Material choices and assumptions are recorded, including external Git policy access and search measurement.
10. PASS — No blocker question remains.
11. PASS — Existing behavior claims cite verified repository locations and provider sources.
12. PASS — Project root, cache generation, eligible source and snapshot have distinct definitions.
13. PASS — Global delivery, verified releases, input scope, cache coordination, freshness, search and verification fit one feature.
14. PASS — Review: 2 rounds, score 100/100, critic: sub-agent, open: none.

**READY FOR DEVELOPMENT.** This automated verdict records the independent review. The authorized delivery follows the verified handoff.
