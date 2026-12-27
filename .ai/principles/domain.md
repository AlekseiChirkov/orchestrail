# domain.md — vocabulary and invariants of the pipeline

## Purpose
The precise meaning of every term the workflows use, and the invariants that must hold
across the system. Use these words exactly; a new term needs an entry here before it
appears in a rule.

## Vocabulary

| Term | Meaning |
|---|---|
| **Harness** | A supported model runtime, declared by a `harness/<name>/` directory containing `deploy.env`. |
| **Adapter files** | The harness files `deploy.env`, `always-on.md`, `capabilities.md` and optional `hooks.json`, `permissions.json` and `reserved-names.txt`. |
| **Rule** | A top-level `rules/<stem>.md` policy deployed as the skill `rule-<stem>`. |
| **Rule kind** | The file-stem prefix before the first hyphen: `bootstrap`, `contract`, `protocol` or `procedure`. |
| **Bootstrap rule** | A `bootstrap-<phase>` rule with exactly two level-two headings, `## Context Bootstrap` and `## Phase Behaviors`. |
| **`bootstrap`** | Lists the ordered context sources a phase loads before acting and the phase behaviours. |
| **`contract`** | States formats, vocabularies, invariants or obligations that hold across workflows regardless of the current decision point. |
| **`protocol`** | Defines how to decide at a named decision point, including inputs, criteria and outcomes. |
| **`procedure`** | Gives ordered actions triggered by a named condition and usable from more than one workflow. |
| **Workflow** | An invocable `workflows/<stem>.md` skill source with front matter and one `Invocation:` line. |
| **Load mode** | The `always` or `on-demand` loading requirement. Actual presence in the current context must be established separately. |
| **Capability** | An operation offered by a harness to shipped workflows. Its record declares state, runtime, date and evidence. At dispatch, verify the actual session tool and permission separately. |
| **Capability record** | A block in `capabilities.md` that starts with `name:`. |
| **Reasoning effort** | A harness-specific setting for reasoning at worker launch. Equal labels across harnesses need independent evidence. |
| **Harness default** | Omit the effort parameter (`harness-default`). The level stays unknown without scoped default evidence. |
| **Effort policy** | Optional versioned owner rules for worker targets and minimums within dispatch authority. |
| **Effort decision** | A pre-dispatch record distinguishing requested and resolved effort from actual effort, which remains unknown without independent observation. |
| **Registry** | The list of physical consumer roots at `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/projects`, written by project setup. |
| **Active project** | A registered root with at least one task phase `in-progress` or an unreadable task state. |
| **Active consumer** | An active project counted when a global deployment change is planned. A registered, active source checkout also counts. |
| **Deploy manifest** | The previous per-harness ownership record `<config>/orchestrail/deploy/<harness>.json`. The generator manifest and hook installer receipt have separate purposes. |
| **Owned object** | An installed path whose content and known mode match its ownership manifest or verified recovery image. |
| **Plan** | The complete list of create, replace and remove actions computed before the first write. |
| **Legacy object** | A path in the fixed set of former integration targets identified by `scripts/report-legacy-artifacts.sh`. |
| **Leftover skill** | An unowned directory under `skills_dir` named by the previous sync from an old workflow, old prefixed rule, or retired skill-producing file in the name map. |
| **Name map** | `docs/name-map.json`, the record of migrated workflow names, rule names and file paths. |
| **Installed name** | The skill directory name derived from a source file and shared across harnesses. |
| **Executable reference** | A reference in an instruction file that the checker resolves as a command, section, rule or repository path under the documented grammar. |
| **Active reference** | Any occurrence of a name in the stale-name scan set. The migration record identifies individual old-name occurrences allowed to stay. |
| **Word** | A maximal non-empty run of non-whitespace characters. |
| **Always-on body** | The counted portion of `harness/<name>/always-on.md` includes provenance, header and core. The generated file also embeds the capability declaration. Only the installed file includes the installation record. |
| **Always-on set** | The generated `harness/<name>/always-on.md` counted once, including its embedded capability declaration, plus every `load: always` rule and its mandatory closure. |
| **Load declaration** | A workflow or rule's structured `loads` list of required and conditional sources, with optional exact section selectors. |
| **Reference file** | On-demand background material under `rules/reference/`, installed as a `ref-` skill. Mandatory workflow obligations stay in rules and workflows. |
| **Obligation map** | The baseline-bound inventory of changed instructions, their dispositions, destinations and workflow consumers. |
| **Evidence reference** | The project-relative path, exact scope and digest that bind an atomic report to previously written evidence. |
| **Report form** | The fixed fields and required evidence or deltas at an atomic execution or validation boundary. |
| **Inventory amendment** | `tests/fixtures/validator-runtime/inventory-amendment.json`, the audited changes to the frozen validator inventory. |
| **Principle** | An engineering standard in `principles/` installed as a `principle-<name>` skill. |
| **Spec** | The immutable task statement, `.ai/specs/<NN>-<slug>.md`; H1 title required; only `/spec-sync` may edit it after Discovery starts. |
| **Task directory** | `.ai/tasks/todo/<task-name>/` holding `state.md`, `plan.md`, `state-archive.md`, and `T-XX-<slug>/description.md` per subtask. |
| **Phase** | Discovery, Execution, Validation, or separately invoked post-merge Finalization. Existing autonomous parents advance only through Validation; transitions into Finalization remain owner-initiated. |
| **Finalization** | Evidence-backed closure of one validated development task after integration, with mandatory safe cleanup, current knowledge reconciliation and lossless archival; it does not close the whole product or imply deployment. |
| **Atomic cycle** | The per-subtask sequence: atomic execution (`atomic-execution-tests` → `atomic-execution-implement` → `atomic-execution-finalize`) then atomic validation (`atomic-validation-check` → `atomic-validation-propose` → `atomic-validation-close`). |
| **Leaf** | A subtask with no children; the unit that runs an atomic cycle. |
| **Composite (Type 2)** | A subtask owning leaf children `T-XXa…`; has integration-level Acceptance Criteria checked by `/composite-validation`; never nested (depth-2 cap). |
| **Type 3 re-slice** | A cross-repo producer/consumer pair split by capability into slices; all leaves, grouped by the `Slice` column. |
| **Tripwire** | Runtime detection in `/atomic-execution-implement` that a leaf is actually a composite; triggers the Composite Promotion Protocol. |
| **Flow tier** | `full` (default, complete pipeline) or `quick` (four-condition gate, inline contract, inline TDD, no decomposition). |
| **Quick gate** | ≤3 files incl. tests; no new invariant; no behaviour change to a shipped pipeline; no schema change/migration. All four must hold. |
| **RED** | A test that exists, was run, and failed for the expected reason. |
| **GREEN** | Every test from the RED set passes; the set is intact and unweakened. |
| **Pinned** | Characterization tests that pass before a behaviour-preserving change and must keep passing. |
| **`n-a`** | The test-level gate returned `none` with a recorded justification. |
| **Test-level gate** | `unit` → `integration` → `contract` → `smoke` → `none`, first match wins. |
| **Guard** | The first section of a child workflow: checks prerequisites, detects done work, asks before overwriting. |
| **Protected section** | A `state.md` field or section `/compress-state` may never remove or summarize. |
| **Orchestrator** | The `/spec-run` agent: owns sequencing, git, every shared file; never writes code. |
| **Arbiter** | Long-lived context holder; answers class-A questions only, always with a citation. |
| **Implementer** | One sub-agent per subtask running the atomic execution cycle; pauses once at RED. |
| **Validator** | A separate sub-agent per subtask running atomic validation without the Implementer's reasoning. |
| **Devil's Advocate** | A read-only `/spec-draft` critic sub-agent that scores a draft spec without the authoring conversation, for at most 10 rounds; it never edits the spec. |
| **Class A** | Missing context — the answer exists in project artifacts; the Arbiter resolves it. |
| **Class B** | Missing intent — only the human may decide; harvested into `## Open Questions (batch)` during Discovery. |
| **Batch gate** | The one planned stop of `/spec-run`: all class-B questions presented at once, before the first branch. |
| **Stack** | Permanent branches in dependency order. Each starts at its reviewed predecessor's tip. A multi-repository run keeps one stack per repository. |
| **Branch model** | `per-composite` gives each top-level leaf and composite a permanent branch and one potential PR. Children integrate locally in sequence. In `per-leaf`, each leaf owns a branch and composites are containers. |
| **Child attempt** | A temporary branch from the current composite tip. The journal records its base, tip, two-parent merge, checks and cleanup. Accepted history remains evidence after ref removal. |
| **Multi-repository run** | A `/spec-run` whose project root holds the shared `.ai/` but is not a git repository; its code lives in declared git repositories directly under that root. |
| **Repository set** | The repositories a multi-repository run declares with `--repo <directory>=<base-branch>`, recorded in task `state.md → ## Repositories`. |
| **Cross-repository dependency** | A `Depends On` edge between leaves of different repositories: an ordering, merge and deployment fact, never a git base. |
| **`base_commit`** | The sha at branch creation, written once, never recomputed; the only input that makes `/restack` merge-strategy-agnostic. |
| **Fix-task** | A `T-XX-fix-<slug>` subtask created by `/validation-create-fixes` from an approved review issue. |
| **Run log** | The central JSONL store written by `scripts/log-step.sh`; read only by `/retro`. |
| **Retro** | `/retro` — aggregates the run log and recommends edits to this repository; never applies them. |
| **Context Bootstrap** | The ordered `.ai/` load list a phase performs before touching any file; defined per phase in `rules/bootstrap-*.md`. |
| **Context pack** | `.ai/context-pack.md` holds six verbatim sources per present knowledge layer. Reuse requires a fresh content-hash check in the same session. |
| **Context packet** | An immutable role packet in the Git common directory combining stable context, Task Contract and Execution View with source labels and a manifest. Workers consume it under `contract-context → ## Packet consumption`. |
| **Stable block** | The identical rendered stable-context prefix shared by a stable pack and role packets built from the same sources. |
| **Task Contract** | The `contract` part of a role packet holds the leaf description and selected design, assumptions and amendments tied to the specification. |
| **Execution View** | The `view` part captures task, project and Git facts at dispatch, alongside the packet's relevant-file and exclusion lists. |
| **Context receipt** | The `context-receipt:` notes entry records a worker's packet load or bootstrap and epoch under `contract-context → ## Receipts and expansion`. |
| **Context expansion** | A direct canonical-source read beyond the packet. Workers record it as `context-expansion:` with its trigger under `contract-context → ## Receipts and expansion`. |
| **Context epoch** | A worker's context generation, starting at one and increasing after compaction or session resume. Reuse follows `contract-context → ## Epochs`. |
| **Design basis** | Source digests recorded with the design decision. A packet reports whether those inputs changed under `contract-context → ## Design basis`. |
| **Checkpoint report** | A worker's structured final response and complete delta blocks, saved in canonical text form for a checkpoint event. |
| **Checkpoint message** | A versioned, self-digested record of one checkpoint event, composed from its saved report, active attempt, and observed task and repository facts. |
| **Checkpoint journal** | The ignored, write-once task directory that retains attempts, reports, messages, proposals, and receipts through archival. |
| **Proposal** | A versioned rendering of a checkpoint message against current bytes, including exact preconditions, the resulting patch digest, and any requested actions. |
| **Checkpoint receipt** | A versioned record verifying that a proposal's effects and any required commit match the checkpoint message. |
| **Attempt** | A numbered dispatch of a worker for one leaf and role, recorded before dispatch and carrying the evidence needed to supersede a previous attempt safely. |
| **Captured run** | One `run` of `scripts/capture-output.sh` that started, or tried to start, its child exactly once; its command outcome and capture status are reported apart. Canonical use: `contract-output → ## Capture`. |
| **Output artifact** | The immutable directory `<git-common-dir>/orchestrail-output/<artifact id>/` of one captured run: both exact streams, the manifest, the preview and the read log. Only read records are ever appended; the helper never deletes it. |
| **Preview** | The bounded text a captured run prints and stores as `preview.txt`: outcome, capture status, size diagnostics, failing records first and stream excerpts within the limit (8192 bytes by default). It never replaces the stored bytes. |
| **Output reference** | The final preview line `OUTPUT <artifact id> \| sha256:<manifest digest> \| <outcome> \| capture:<status>`, cited as evidence and checked with `verify`. A reference that `verify` rejects is unavailable evidence, never a pass. |
| **Review record** | A write-once publication of an independent review's contract, subject, check evidence, findings, obligation outcomes and scope. |
| **Check receipt** | An immutable account of a defined check's effective inputs, result and output provenance. Reuse requires a matching input digest, usable output and a reference from a published review. |
| **Coverage plan** | The ordered set of review obligations and their contract sources returned by review preparation. |
| **Obligation** | An individually tracked acceptance criterion, invariant or scope constraint. Verified or carried outcomes meet an obligation. |
| **Finding-led recheck** | An independent recheck of the fix diff, open findings and selected obligations, with a full review when the evidence or impact requires it. |
| **Fix diff** | The exact added, modified and removed paths between the subject previously reviewed and its current state. |
| **Scope** | The set of paths and obligations the reviewer inspects. A reviewer can widen the minimum reported by preparation. |
| **Umbrella** | The root `.ai/` of a multi-repo project; loaded before the service's own `.ai/`. |
| **Sync** | `scripts/sync.sh` — validate then deploy this repository to all harness locations. |
| **Spec criterion** | An in-scope acceptance obligation identified by an explicit label, an ordinal or a derived assumption. |
| **Coverage** | The mapping from each criterion to responsible subtasks, combined verification or a documented exception. |
| **Covers tag** | A marker on a description criterion naming the spec criterion or interface it verifies. |
| **Integration owner** | The task, composite or eligible participant responsible for checking a combined outcome. |
| **Interface contract** | The invariant that a producer and its consumers must satisfy, linked by ordinal. |
| **Boundary alternative** | A proposed merge or split and the structural evidence supporting its acceptance or rejection. |
| **Repair episode** | The bounded history opened by one eligible failed leaf review. It keeps its budget across interruptions. |
| **Repair attempt** | One reserved slot for one Implementer to address a fixed set of findings on the same leaf. |
| **Repair contract** | Immutable evidence of the candidate, scope, frozen tests, findings and permitted reproduction for an attempt. |
| **Repair classification** | The independent Validator's mapping of every finding to its cause, evidence and reproduction. An uncertain scope prevents local repair. |
| **Repair escalation** | An owner-authorized attempt with a specified model or effort. Class A and B escalation still govern questions and decisions separately. |

## Invariants

1. Implementation is never the first step of an atomic cycle (test-first, all modes).
2. A RED set is frozen during GREEN; any amendment carries a `tdd: test amended` note.
3. A standalone phase stops at its phase boundary. `/spec-run` and `/deliver-spec`
   advance only through their authorized handoffs.
4. Every workflow reads `state.md` before writing anything, and resumes rather than restarts.
5. Exactly one writer per shared file at any moment; sub-agents return deltas.
6. Proposal `--batch` means record, prompt for nothing, apply nothing. The separate
   `/atomic-execution-tests --batch` flag suppresses duplicate digest display only; all evidence gates hold.
7. `notes:` and `target_files:` are always written, even when empty; `atomic-tests:` is
   never removed or downgraded; git fields are touched only by `/spec-run` and `/restack`.
8. No pipeline identifier and no tool attribution ever enters a consumer repository.
9. Repository-owned `.ai/` tracking policy is authoritative. Tracked knowledge and state are accepted; untracked consumer state stays local unless the owner authorizes tracking. This source repository preserves and tracks its complete knowledge base.
10. Logging never blocks a run; durations are never model-written.
11. A rule or vocabulary is defined in exactly one place; every other mention cites it.
12. A `none` test level and a `quick` tier are always justified in writing; an
    unjustified one is a validation finding.
13. `scripts/validate-contracts.sh` must pass before maintainer deployment. Public installation checks generated sources independently.
