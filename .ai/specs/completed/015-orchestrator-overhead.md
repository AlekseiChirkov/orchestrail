---
status: done
completed_task: task-015-orchestrator-overhead
completed_at: 2026-12-03
---

# 015. Orchestrator overhead: deterministic checkpoints, inspection and delta rendering

> **Scope reconciliation, 2026-11-25:** The former spec 23 was consolidated into
> [the parallel execution specification](../027-parallel-execution-program.md). References
> below to its numbered requirements or data models describe a historical design preserved
> at Git revision `42325d2` and require reconciliation before implementation.
> **Reconciled 2026-12-02:** this revision carries no requirement that depends on the former
> spec 23; the handoff digests of REQ-41 are optional fields without a current producer
> (A-15, A-53, Q-04).

## Source

- **Origin:** workstream 4 ("orchestrator overhead") of the owner's token-optimization
  request of 2026-10-21. Roadmap row 4 of `.ai/specs/README.md` → "Nine token optimization workstreams" — "Fewer status turns,
  bounded history, deterministic inspection and delta rendering; shared state stays
  single-writer" — and order row of `.ai/specs/README.md` → "Dependency order" (order 9, prerequisites 007, 012,
  014, disposition "New workstream 4; no general state engine"). The shared acceptance gates
  G1–G8 (`.ai/specs/README.md` → "Shared acceptance gates") are part of this specification's acceptance contract.
- **Previous revision:** 2026-10-28 (reconciled 2026-11-06), written in Russian. The full
  Russian text, including REQ-01–REQ-08 and AC-01–AC-05, is retrievable from git history of
  this file at `060ce6dbc7116002ac5e6cd47981cfd3c13d60ff`. Every identifier is preserved
  below. Faithful English translation of its request (translated from Russian; previous
  revision §2, §3 and §9):
  - Goal (§2): "Leave to the orchestrator the decisions that require judgement, and perform
    repeated checks and the preparation of proposals deterministically. Reduce unnecessary
    loads and polls while keeping the sequence of verifiable actions."
  - Scope (§2): "Checkpoint messages, an optional check of source facts and preparation of
    patches, merging of independent reads, application receipts and recovery after
    interruption." Out of scope: "the general state-changing tool 07, an agent-launch
    service, a change of the ownership model, automatic execution of dependent tasks on an
    unverified base, top-level parallelism and bypassing the rules of 06."
  - Roles (§2): Orchestrator — "verify facts, accept or reject a proposal, change shared
    files sequentially and perform permitted repository operations"; Implementer — "return
    the full result of its boundary and the proposed delta; never present a proposal as
    applied state"; independent Validator — "return a verdict and evidence, keeping
    independence from the Implementer's reasoning"; helper — "only read, compute and print a
    check or a proposal; never change state, the index, branches or commits, never start
    models".
  - REQ-01: "Define complete RED, GREEN, review and completion messages with task/leaf, role,
    event and attempt identifiers, source and checked tree, AC/evidence, exact change/test
    paths, check outcomes, findings and the proposed delta. Short text per 013 does not
    shorten the structured content."
  - REQ-02: "Merge repeated polls and retellings up to the next significant boundary,
    keeping RED before implementation, GREEN before independent review and every
    owner/blocker stop. A worker without a new checkpoint does not force a reread of the
    full state. The legitimate `none/n-a` path is kept without a false RED."
  - REQ-03: "Provide an optional deterministic helper to check branch/base, prepare the list
    of explicit paths for the index, extract the progress block and propose a canonical
    delta. It performs no changes and offers no arbitrary field writes; application belongs
    to the orchestrator."
  - REQ-04: "Before application, check task/leaf, the hash of the source state, the current
    branch/base, permission of the transition and evidence. Protected fields and unrelated
    blocks are preserved. A duplicate is recognized as already applied; a stale or
    contradictory proposal is rejected before change. The helper grants no extra
    permissions."
  - REQ-05: "Limit the active context to the current boundary, the leaf contract/view, open
    findings, short dependency facts and relevant repository evidence. The full history is
    kept with hashes and a retrieval method; a new orchestrator verifies it before using an
    old decision."
  - REQ-06: "Merge independent safe reads into one check with a separate status and
    identity for each result. Dependent changes, approvals, test commits and implementation
    stay sequential. Merging never skips a checkpoint."
  - REQ-07: "Pass to 05 orchestrator requests, tool calls, loaded state bytes and the number
    of boundaries. Compare the full cost and time of the whole chain; moving work into an
    unaccounted child is not a saving."
  - REQ-08: "Keep the manual procedure when the helper is absent, recovery at every boundary
    and G1–G8. New behavioural interfaces are recorded by a decision at implementation; a
    mandatory execution mechanism and the promotion of 07 out of the backlog are not
    authorized."
  - AC-01: "A synthetic chain contains one logical message per actual boundary; redelivery
    creates no new one. Applicable test boundary, test commit, GREEN and independent review
    are ordered. The `none/n-a`, `pinned` and already-started historical paths create no
    false RED. Waiting without an event does not reread the whole history."
  - AC-02: "On identical inputs the helper returns identical proposals. The failure of one
    read is preserved. Files, the index, branches and state are unchanged; no model starts.
    Dependent actions are not merged into one opaque step."
  - AC-03: "Stale state, a wrong branch, another leaf, an invalid transition, a conflicting
    duplicate and damaged evidence change no state. A correct patch preserves protected and
    unrelated bytes; an identical repeat is not applied twice."
  - AC-04: "Interruption before/after each boundary, between files and before the receipt is
    written recovers without invented success or repeated effects. The manual path without
    the helper satisfies the same conditions."
  - AC-05: "Before/after, orchestrator calls, bytes, boundaries and delegated work are
    visible. Enabling, disabling and resuming are described. Synthetic traces are not
    presented as monetary savings of live models."
  - The previous revision also contained a target message schema (§4), a target helper
    interface `scripts/controller-step.sh inspect|render` (§5), an eight-step message
    processing sequence (§6), an interruption table (§7) and read-merging rules (§8). Their
    content is carried into this revision's Data Model, Contracts and Edge Cases; deviations
    are recorded under Assumptions.
  - Spec numbers inside this quoted translation use the numbering of its date (05 = 006,
    06 = 007, 07 = 009, 13 = 015; `.ai/specs/README.md` → "Renumbering — 2026-11-25").
- **Implementation review — 2026-11-06 (preserved):**
  - **Disposition:** Planned; textual checkpoint discipline delivered.
  - **Verified source scope:** main at `23bded3d96d9c562d16eb7e90285414f4412ac79`;
    owner-authorized specification/state reconciliation on 2026-11-06.
  - **Delivered evidence:** RED/GREEN handoffs, separate validation, resume checkpoints, and
    single-writer shared-state rules exist.
  - **Outstanding scope and limits:** The versioned complete checkpoint envelope,
    deterministic inspection/delta helper, input-bound idempotence receipts, and measured
    overhead reduction are not delivered. Native logging markers have a different scope.
  - **Sources:** `workflows/spec-run.md`, `rules/orchestration.md`, `rules/run-log.md` (names
    of that revision; now `rules/contract-orchestration.md` and `rules/contract-run-log.md`).
  - Existing requirement and acceptance identifiers remain binding. Source inspection and
    historical validation records do not constitute a fresh full-suite or
    deployed-environment certification.
- **Revision of 2026-11-14:** refined in place in an autonomous refinement under the
  owner's standing authorization to replace this file. No question was put to the owner;
  every resolved gap is recorded under Assumptions with its source.
- **This revision:** 2026-12-02, `/spec-draft --auto-mode` refinement in place at main
  `09b8e5e`, after spec 011 (canonical rule and workflow names, delivered 2026-11-30),
  spec 012 (golden-run framework) and the multi-repository `/spec-run` mode (ADR-0024) were
  integrated. Every existing-code citation was re-verified against that tree and rewritten
  to the current names; spec references use the three-digit numbers of
  `.ai/specs/README.md` → "Renumbering — 2026-11-25". No question was put to the owner;
  new gaps are recorded as A-52–A-65 and Q-04–Q-06.

## Context & Problem

Verified at main `09b8e5e` (2026-12-02), with the canonical names of spec 011:

1. **Roles and single writer.** `/spec-run` has four roles; the Orchestrator writes
   `state.md`, `plan.md`, shared `.ai/` files and git; the Implementer writes code, tests and
   its own `## Subtask Progress` block; the Validator writes its verdict into its own block
   (`rules/contract-orchestration.md:23-28`). Execution is strictly sequential, one agent at a time
   (`rules/contract-orchestration.md:11-15`). Sub-agents return shared-file changes as a proposed
   delta "in its report" (`rules/contract-orchestration.md:108-110`); the delta cases are listed in
   free prose (`rules/contract-orchestration.md:112-117`). No machine-readable delta syntax exists.
2. **Checkpoints.** The Implementer runs `/atomic-execution-tests`, stops and reports the RED
   digest and test files; the Orchestrator commits exactly those paths as `test:`. `target_files:` is
   seeded from the description's Scope at decomposition (`workflows/discovery-decompose.md:176`) and
   `/atomic-execution-tests` appends test files to it (`workflows/atomic-execution-tests.md:210`, `:225`), so at RED it
   can also list planned implementation files that do not yet differ from `HEAD`, although
   `workflows/spec-run.md:338-339` says it "holds test files only"; a collection-only stub
   recorded in `target_files:` is the one permitted non-test file at RED
   (`workflows/atomic-execution-tests.md:154-158`). One message resumes
   the same agent for `/atomic-execution-implement` → `/atomic-execution-finalize`; the Orchestrator commits the
   implementation as `feat:` (`workflows/spec-run.md:335-363`). `atomic-tests: n-a` has no
   RED report and a single implementation commit (`workflows/spec-run.md:365-368`,
   `rules/contract-git-flow.md:104-105`); `pinned` uses the same test-first commit handoff without
   claiming RED (`workflows/spec-run.md:375-376`). The Validator is a separate agent that
   receives the description path, the test files and `git diff <base_commit>..HEAD`, never the
   Implementer's report (`workflows/spec-run.md:378-387`); NEEDS WORK stops the run
   (`workflows/spec-run.md:392-394`). Workers never run git (`workflows/spec-run.md:336`).
3. **Re-reads after every delta.** After each checkpoint the Orchestrator applies returned
   deltas, then "Re-read[s] the plan and recompute[s] the pending dependency order"
   (`workflows/spec-run.md:278-282`), verifies that the progress block is structurally intact
   after every sub-agent return (`rules/contract-orchestration.md:132-134`) and compresses state
   (`workflows/spec-run.md:417-423`). Each of these is done by reading whole files in the
   Orchestrator's own context; no helper extracts the facts in a single-repository run. The
   only script `/spec-run` calls for plan facts is `scripts/repo-set.py`, and only in
   multi-repository mode (`workflows/spec-run.md:41-50`, `scripts/README.md:23`); no script
   renders deltas. `scripts/validate-task.sh` checks one task directory's conformance and is
   run by `/discovery-finalize` and `/execution-finalize`, not by the Orchestrator itself
   (`docs/USAGE.md:752`); `scripts/state-tool.py` edits progress blocks and no workflow calls
   it (`docs/USAGE.md:753`).
   Staging takes explicit paths from `target_files:` "plus reviewed knowledge and state updates
   allowed by the repository's tracking policy" (`rules/contract-git-flow.md:158-162`).
4. **Recovery has no application record.** Resume reads `state.md`, reconciles recorded
   branches and commit tips, and resumes "at its existing atomic/git checkpoint"
   (`workflows/spec-run.md:119-138`, `:274-278`, `:522-527`). Nothing records whether a
   returned delta was already applied, partially applied, or applied against a state that
   later changed; a lost worker is recreated from current artifacts
   (`workflows/spec-run.md:277-278`).
5. **Status turns.** The workflow says nothing about how the Orchestrator waits for a worker;
   the only "no polling" sentence concerns telemetry (`workflows/spec-run.md:351`).
6. **Telemetry boundaries.** The run log is write-only during a run and nothing may read it to
   decide (`rules/contract-run-log.md:585-586`). The `/spec-run` RED return is the only named-step
   candidate; GREEN and validation batches stay approximate (`rules/contract-run-log.md:176-181`).
   Spec 006 registers the diagnostics `context.loaded_bytes` and `orchestration.tool_calls`
   (`scripts/usage_telemetry_contract.py:304-306`) whose identifiers must be opaque
   `sha256:` values (`scripts/usage_telemetry_contract.py:350-353`, `:1406-1431`), but no
   producer emits a `diagnostic_measurement` record: the adapter emits only `source_issue`
   diagnostics (`scripts/usage_telemetry_adapter.py:209-214`, `:309-313`).
7. **Report shape.** Spec 013 (order 7, a prerequisite of spec 014 and therefore delivered
   before this spec, `.ai/specs/README.md` → "Dependency order"; not delivered at `09b8e5e`:
   `rules/contract-reports.md` does not exist) defines four concise report forms with anchored field lists,
   fenced `delta` blocks and a rejection rule for truncated deltas
   (spec 013 DM-8 "Report forms" and its delta rule), and names this spec's checkpoint message
   as the "full structured result" on the helper route only (spec 013 Terminology row "Full
   structured result"). It leaves the inner syntax of a `delta` block and the general envelope
   to this spec (spec 013 DM-8, delta paragraph).
8. **Validator inventory frozen.** New checks cannot be added to
   `scripts/validate-contracts.sh`; standalone checks live in `scripts/`
   (`.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-77`); the source guard
   binds every shell and Python file under `tests/` (`tests/fixtures/validator-runtime/source_guard.py:812-825`).
   Many frozen checks grep exact sentences of `workflows/spec-run.md` and
   `rules/contract-orchestration.md` (for example `scripts/validate-contracts.sh:1195`,
   `:1201`, `:1220-1229`, `:1660-1671`).
9. **Multi-repository runs.** Since ADR-0024 a `/spec-run` may run in a project root that is
   not a git repository; its `.ai/`, specification and task directory stay in that root,
   outside every participating repository, and are never staged
   (`workflows/spec-run.md:55-60`, `rules/contract-git-flow.md:332-337`). Each leaf's
   `WORK_DIR` is its own repository, and leaf blocks carry `repo:` before the git fields
   (`rules/contract-phases.md:185`).
10. **Rule size.** `rules/contract-orchestration.md` is `load: always` and has 1,758 words
    (`wc -w` at `09b8e5e`); spec 013 REQ-01 limits every top-level rule to 700 words, so
    013's delivery splits it, and the sections this spec edits (`## Shared-file discipline`,
    `### Conditions that always stop the run, regardless of class`,
    `rules/contract-orchestration.md:98`, `:182`) may then live in another rule file. The
    current linter knows no `loads:` front-matter field (`scripts/lint-instructions.py:734-735`
    reports `metadata-unknown-field`); spec 013 DM-1 registers it.

Consequence: the Orchestrator spends its own context re-reading whole state and plan files
after every boundary, applies free-text deltas by judgement, and after an interruption cannot
tell an applied delta from an unapplied one except by re-reading and guessing. Duplicate or
late worker results have no identity. None of this is measured, and nothing makes the
checks repeatable.

## Goal

The `/spec-run` Orchestrator of a single-repository run keeps the decisions that need judgement and hands every
repeatable check to a deterministic, read-only helper: it inspects task and repository facts
in one bounded call, turns each worker report into one versioned checkpoint message bound to
observed facts, renders the worker's structured deltas into an exact patch whose
preconditions are checked against current bytes, applies that patch itself, and records a
verified receipt — so that each boundary is accepted exactly once, duplicates and late
results have no effect, an interruption at any point resumes without repeated or invented
effects, and the Orchestrator neither polls nor re-reads whole files between boundaries.
Test-first order, independent validation, git rails, owner stops and the single-writer rule
stay as they are; without the helper the existing manual procedure continues unchanged.

## Scope

1. A checkpoint journal per task directory holding write-once attempt records, worker
   reports, checkpoint messages, proposals and receipts.
2. A versioned checkpoint message for the four `/spec-run` boundaries (`red`, `pinned`,
   `green`, `review`), composed deterministically from the worker's spec 013 report and observed
   repository and task facts.
3. A structured syntax for the content of `delta` blocks (five operations) with a closed
   per-checkpoint policy, and its use by the four worker workflows that return deltas under
   `/spec-run`.
4. The optional read-only helper `scripts/controller-step.py` with subcommands `version`,
   `inspect`, `attempt`, `compose`, `render`, `receipt`, `reconcile` and `summary`.
5. The `/spec-run` helper route: attempt records before spawns, report persistence,
   compose → commit → render → apply → receipt per boundary, the acceptance gate, resume
   through `reconcile`, no polling while a worker runs, one progress line per accepted
   boundary.
6. The manual route used when the helper is unavailable or disabled, and for every
   multi-repository run: today's procedure plus the two additions of C-8.
7. Five on-demand contract rules (`rules/contract-checkpoints.md`,
   `rules/contract-checkpoint-stops.md`, `rules/contract-checkpoint-manual.md`,
   `rules/contract-delta-operations.md`, `rules/contract-delta-policy.md`), one citation
   sentence and one stop bullet in the orchestration rule,
   documentation, an ignore rule, a decision record, and the standalone acceptance suite
   `scripts/check-controller-step.py`.
8. The interfaces this spec exposes to specs 006, 009, 012, 013, 014, 016, 017, 018, 019, 020
   and 027 (Contracts → C-10).
9. The disposition of the two `checkpoint-repeat` findings that the spec 010 audit assigns
   to this spec (REQ-40).
10. Fix-task leaves of `/spec-run` Step 6, which reuse Step 4's handoffs
    (`workflows/spec-run.md:444-446`) and therefore the same route and boundaries.

## Out of Scope

- A general state-changing tool or arbitrary field writes (spec 009, ADR-0021). The helper
  neither imports nor invokes `scripts/state-tool.py`.
- Parallel execution, worktrees, leaf coordinators, handoff objects and their scheduling
  checkpoints (spec 027, which consolidated the former spec 23); this spec only carries
  optional handoff digests (REQ-41).
- A helper route for multi-repository runs: their task directory lies outside every
  repository, so they always use the manual route (REQ-52).
- Project and task context packets, their freshness and content (spec 014); reviewer packets
  and review scope (spec 017); bounded tool-output capture (spec 016); reasoning effort (spec
  018); repair limits (spec 019); decomposition (spec 020).
- New run-log events, step names, markers or `/pipeline` per-leaf events (spec 012 Q-05);
  any spec 006 producer or new spec 006 metric.
- Changes to `/pipeline`, `/execution`, `/validation`, `/execution-execute` or any
  workflow other than those listed in C-9; Discovery, the Arbiter and the batch gate.
- Changing status vocabularies, protected sections, test-first order, the two-commit rule,
  stop conditions other than the one added by REQ-24, or git rails.
- Structured operations for architecture entries, D8 fix-sibling creation, `children:` lists,
  `## Fix-Tasks` counters and `.ai/memory/*` entries: they stay free-text deltas applied by
  the manual route (REQ-20).
- Measured savings, paid model runs and comparative evaluation (spec 012).
- Locks against a second concurrent Orchestrator on the same task.

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| Orchestrator (`/spec-run`) | Runs the helper; writes journal records, worker reports and patches it receives from the helper; applies patches; commits; writes git fields; decides on stops. Sole writer of shared files and of the journal |
| Implementer | Unchanged rights (own progress block, code, tests). Returns its spec 013 report with deltas in DM-4 syntax |
| Validator | Unchanged rights (own block). Returns its spec 013 reports with deltas in DM-4 syntax; never receives Implementer reports, messages or journal paths |
| Arbiter | Unchanged; not part of checkpoints |
| `scripts/controller-step.py` | Reads files and runs read-only git subcommands; prints JSON; writes nothing, starts no model, uses no network |
| `scripts/check-controller-step.py` | Acceptance suite; creates and removes disposable fixture repositories under a temporary directory only |
| Owner | Sets `ORCHESTRAIL_CONTROLLER_STEP=off` to disable the helper route; resolves stops |

## Terminology

| Term | Definition | Source |
|---|---|---|
| Boundary | One of the four points at which a `/spec-run` worker returns: Implementer RED/pinned return, Implementer GREEN return, Validator return | `workflows/spec-run.md:299-394` |
| Checkpoint kind | `red`, `pinned`, `green` or `review` | This spec (A-09) |
| Attempt | One spawned worker instance for one leaf and role; numbered from 1 per leaf and role; a recreated worker is a new attempt | This spec |
| Active attempt | The attempt with the highest number for its leaf and role | This spec |
| Checkpoint report | The worker's final response for a boundary, without run-log marker lines, saved verbatim in the journal | This spec; 013 DM-8 |
| Checkpoint message | The canonical JSON record (DM-3) composed by the helper from one checkpoint report and observed facts; spec 013's "full structured result" for that boundary on the helper route only; on the manual route and outside `/spec-run` the canonical state-file writes plus complete `delta` blocks stay that result | This spec; 013 Terminology row "Full structured result" |
| Delta operation | One JSON line of DM-4 inside a `delta` block | This spec |
| Proposal | The helper's rendering (DM-6) of a message's operations against current file bytes, with an exact patch | This spec |
| Derived proposal | A proposal rendered against bytes that differ from the message's `source_digests` while every operation still holds | Previous revision §6 |
| Checkpoint receipt ("receipt" in this spec) | The verified record (DM-7) that a boundary's patch and commit took effect | This spec |
| Checkpoint journal | `<task>/checkpoints/` (DM-1) | This spec |
| Helper route / manual route | Boundary handling with the helper (C-5) / without it (C-8) | This spec |
| Leaf, RED, Pinned, `n-a`, Orchestrator, Implementer, Validator | As defined | `.ai/principles/domain.md:46-62` |
| `WORK_DIR`, task directory | As resolved by `/spec-run` Step 0; 013 DM-7 bases `work:` and `task:` | `workflows/spec-run.md:41-60`, `:110-118`; 013 DM-7 |
| `AI_DIR` | `WORK_DIR/.ai` | `rules/bootstrap-atomic-execution.md:18-19` |
| Single-repository run / multi-repository run | A `/spec-run` whose project root is / is not inside a git work tree | `workflows/spec-run.md:41-60`; `.ai/principles/domain.md:68` |
| Dirty path | A path that `git status --porcelain=v1 --untracked-files=all` reports as modified, added, deleted or untracked (ignored files excluded) | This spec |
| Canonical completion | A boundary whose effects the canonical state already shows (DM-9 predicates), with or without a journal record | This spec |

Rejected synonyms: "envelope" (the former spec 23 used it for the checkpoint message; this
spec says checkpoint message), "transaction" or "commit" for a receipt, "status" for a
receipt result, "close" as a checkpoint kind (folded into `review`, A-09). "Receipt" in
this spec never means spec 014's "Context receipt" (a `context-receipt:` notes entry, 014
DM-11), spec 009's `state_receipts:` entries (`rules/contract-phases.md:270`) or the run-log
adapter's acceptance receipt (`workflows/spec-run.md:348-349`); in rules and `domain.md` the
term is "Checkpoint receipt" (A-54).

## Requirements

Names are the canonical names delivered by spec 011 (`docs/name-map.json`). Where spec 013's
delivery moves a section this spec edits into another rule file, the edit applies to the
file that then holds that heading (A-55). Requirements REQ-01–REQ-08
keep the previous revision's identifiers and subjects; each is restated as one behaviour,
and the remainder of each previous requirement is split into later identifiers.

### Previous identifiers, restated

- **REQ-01 Checkpoint message.** WHEN the Orchestrator runs `compose` for a saved checkpoint
  report on the helper route, THE SYSTEM SHALL print exactly one checkpoint message containing
  every DM-3 field, derived from that report, the active attempt record and facts observed at
  that moment.
- **REQ-02 No polling.** WHILE a worker of the current boundary is running, THE Orchestrator
  SHALL read no task state, plan, journal or repository fact and send no status query, except
  on one of the triggers of C-7.
- **REQ-03 Read-only helper.** WHEN any `controller-step.py` subcommand runs, THE SYSTEM SHALL
  leave every file, the git index, refs and configuration unchanged, start no model and no
  network connection, and run git only with the subcommands of C-2 and the environment
  `GIT_OPTIONAL_LOCKS=0`.
- **REQ-04 Preconditions before change.** WHEN `render` runs, THE SYSTEM SHALL classify every
  structured operation of the message as `apply`, `already-applied`, `conflict` or `rejected`
  against current bytes (DM-5, DM-6) and print a patch only when no operation is `conflict` or
  `rejected`.
- **REQ-05 Durable history.** THE Orchestrator SHALL store every attempt record, checkpoint
  report, checkpoint message, proposal and receipt of the helper route in the checkpoint
  journal as a write-once file (C-5 save procedure), and SHALL never modify or delete a
  journal file other than its own `*.tmp` files.
- **REQ-06 Independent reads.** WHEN `inspect` runs, THE SYSTEM SHALL perform each read of
  DM-8 independently and report it with its own `status`, `source` and `sha256`, so that a
  failed read neither stops nor hides the others.
- **REQ-07 Journal counts only.** WHEN `summary` runs, THE SYSTEM SHALL print counts derived
  only from journal records (DM-10) and no field for model requests, tool calls, tokens,
  cost, duration or savings.
- **REQ-56 Unreceipted reports on the manual route.** WHEN the manual route handles a leaf
  whose checkpoint journal holds `reports/<event_id>.md` of an active attempt without
  `receipts/<event_id>.json` and that event's canonical completion predicate (DM-9) does not
  hold, THE Orchestrator SHALL apply that report's `delta` blocks by the manual route (C-8,
  reading each target before changing it) before any later step of that leaf; an event whose
  predicate holds is never applied again.
- **REQ-08 Manual route.** IF the helper route is unavailable, disabled or not applicable
  (REQ-33, REQ-34, REQ-52), THEN THE Orchestrator SHALL handle every boundary by the manual
  route (C-8), writing no journal record and keeping every existing checkpoint, commit, check
  and stop.

### Attempts and reports

- **REQ-09 Attempt before spawn.** WHEN the Orchestrator is about to spawn or recreate an
  Implementer or Validator on the helper route, THE Orchestrator SHALL save the attempt record
  printed by `attempt` (DM-2) before the spawn.
- **REQ-10 Report persistence.** WHEN a worker's final response arrives on the helper route,
  THE Orchestrator SHALL save its canonical form (C-5: the response text with lines starting
  with `ORCHESTRAIL_REPORT_V1 ` or `ORCHESTRAIL_DISPATCH_V1 ` removed, line endings converted
  to LF, exactly one trailing LF, written with the harness file-write tool) as
  `reports/<event_id>.md` before running `compose`.
- **REQ-11 Duplicate report.** IF `reports/<event_id>.md` already exists with bytes identical to
  the new report, THEN THE Orchestrator SHALL discard the new copy and produce no new effect.
- **REQ-12 Conflicting report.** IF `reports/<event_id>.md` already exists with different bytes,
  THEN THE Orchestrator SHALL keep the new report as `reports/<event_id>.conflict-<12 hex>.md`
  and stop the run (REQ-24).
- **REQ-53 Checkpoint kind selection.** WHEN a worker's final response arrives on the helper
  route, THE Orchestrator SHALL choose the checkpoint kind before saving the report: `review`
  for a Validator; `green` for an Implementer response to the continuation message or for an
  Implementer attempt with no due test boundary (DM-9 "Due events"); otherwise the leaf's
  `atomic-tests` value reported by `inspect --leaf` — `pinned` for `pinned`; `red` for `red`,
  `failed`, `not-started` (a return before RED) or `green` (a return that did not pause), the
  last two being rejected by `compose` under REQ-14; and `green` for `n-a` or an absent field.
- **REQ-13 Superseded attempt.** IF `compose` is given an attempt that is not the active
  attempt of its leaf and role, THEN THE SYSTEM SHALL exit 1 with `attempt-superseded`, and THE
  Orchestrator SHALL change no task state for that report.

### Composition

- **REQ-14 Checkpoint consistency.** IF the leaf block state contradicts the requested
  checkpoint kind (C-4 consistency table, column "Required block state"), THEN `compose` SHALL
  exit 1 with `checkpoint-mismatch` (or `red-not-established` for `atomic-tests: failed`); IF
  the report forms contradict it (column "Required forms"), THEN `compose` SHALL exit 1 with
  `report-form-unexpected`, or `report-form-missing` when the report holds no form. `compose`
  runs the block-state check before the forms check and reports every failing code of both in
  `reasons`; the outcome class is the most severe class among them (C-6).
- **REQ-15 Frozen test set.** WHEN `compose` builds a `green` message and a `red` or `pinned`
  receipt exists for the leaf, THE SYSTEM SHALL set `frozen_tests` by comparing the test-path
  digests of that receipt's message with current bytes and its `amendment_notes` count with
  the current one (DM-3).
- **REQ-16 No false RED.** WHERE the leaf block records `atomic-tests: n-a` or is a pre-TDD
  block, THE SYSTEM SHALL accept a `green` message without any `red` or `pinned` receipt or
  `test:` commit, and THE Orchestrator SHALL create no `red` or `pinned` event for that leaf.
- **REQ-17 Explicit staging paths.** WHEN `compose` builds a `red`, `pinned` or `green` message,
  THE SYSTEM SHALL list in `stage_paths` exactly the dirty `target_files:` entries (DM-3).
- **REQ-54 Unlisted changes.** IF a dirty path under `WORK_DIR`, outside the task directory and
  `AI_DIR`, is not a `target_files:` entry when `compose` runs for `red`, `pinned` or `green`,
  and is not an untracked path that the attempt record's `dispatched.untracked` lists with the
  same digest,
  THEN `compose` SHALL exit 1 with `unlisted-changes` naming every such path in the rejection
  details (a fallback for the boundary, C-6), so that the manual route's staged-diff
  inspection (`rules/contract-git-flow.md:164-167`) decides.
- **REQ-55 Reported test paths.** IF a `red` or `pinned` boundary's dirty `target_files:`
  entries include a path that no item of the RED form's `Tests:` field names — an item names a
  path when, after removing a leading `work:` and everything from its first space, it equals
  that path relative to `WORK_DIR` — THEN
  `compose` SHALL exit 1 with `test-paths-unreported` naming those paths (a fallback for the
  boundary, C-6).
- **REQ-20 Unstructured delta.** IF a `delta` block's first non-blank line does not start with
  `{`, THEN `compose` SHALL record the block in `manual_deltas` with reason
  `delta-unstructured`, and THE Orchestrator SHALL apply it by the manual route after the
  boundary's commit and before running `render` (C-5 step 4).

### Rendering and application

- **REQ-18 Derived proposal.** WHEN a target file's current digest differs from the message's
  `source_digests` entry and every operation is `apply` or `already-applied`, THE SYSTEM SHALL
  print a proposal with `derived: true`, a new `proposal_id`, and the message's `event_id`
  and `payload_digest`, without changing the message.
- **REQ-19 Operation policy.** IF an operation falls outside the DM-5 policy for the message's
  checkpoint kind and role, or would change a protected field, THEN `render` SHALL classify it
  `rejected` with the matching reason code (C-3).
- **REQ-21 Patch application.** WHEN a proposal has a non-empty patch, THE Orchestrator SHALL
  apply it with `git apply --check` followed by `git apply` run from the repository top level,
  in a Bash call that contains no other git command.
- **REQ-22 Receipt verification.** WHEN `receipt` runs, THE SYSTEM SHALL print a receipt only if
  every target file of the event's last proposal has its `after_sha256`, the commit given with
  `--commit` satisfies the C-4 commit rule (required for `red`, `pinned`, `green`; forbidden for
  `review`), and `--manual-applied` is given exactly when `manual_deltas` is non-empty;
  otherwise, or when no proposal of the event is saved, it SHALL exit 1 with `not-applied`,
  `partial`, `diverged`, `commit-mismatch`, `commit-missing`, `manual-unconfirmed` or
  `proposal-missing`.
- **REQ-23 Acceptance gate.** WHILE a boundary is handled on the helper route, THE Orchestrator
  SHALL NOT resume or spawn the next worker step, run the Validator, create the next branch or
  open a pull request for that leaf until the boundary's receipt is saved.
- **REQ-24 Declared stop.** IF a helper subcommand or the save procedure ends with an outcome
  classified `stop` in C-6, THEN THE Orchestrator SHALL stop the run, keep the branch, commits
  and journal, and report the event id, the exit code and every reason code.

### Resume

- **REQ-25 Reconcile first.** WHEN `/spec-run` resumes on the helper route, THE Orchestrator SHALL
  run `reconcile` before Step 0 item 3's clean-tree decision (`workflows/spec-run.md:119-126`),
  include every entry's `next_action` in a stop that item reports, and, when no stop occurs,
  follow each `next_action` (DM-9) before any other mutation.
- **REQ-26 Event classification.** WHEN `reconcile` runs, THE SYSTEM SHALL classify every due
  event (DM-9) into exactly one state, taking the first matching row of DM-9 in table order,
  using only journal records, current file bytes and read-only git facts, and SHALL never
  re-render an event that has a receipt.
- **REQ-27 Commit found.** IF `reconcile` finds that the tip of the leaf's recorded `branch:`
  is a commit satisfying the C-4 commit predicate for a received `red`, `pinned` or `green` event without receipt, and its sha is
  absent from the leaf's `commits:`, THEN THE SYSTEM SHALL report state `commit-found` with
  `next_action: "record-commit"` naming that commit, and THE Orchestrator SHALL append it to
  `commits:` and continue at C-5 step 4 instead of committing again.

### Orchestrator conduct

- **REQ-28 Bounded view.** WHEN the Orchestrator needs plan, leaf, branch or dependency facts
  after a boundary on the helper route, THE Orchestrator SHALL obtain them from `inspect`
  instead of reading `state.md` or `plan.md` whole.
- **REQ-29 One progress line.** WHEN a boundary's receipt is saved, THE Orchestrator SHALL report
  it to the user in one line naming the event id, the leaf's resulting statuses and the
  message's `next_gate`, without restating the worker report.
- **REQ-30 Validator isolation.** THE Orchestrator SHALL NOT pass an Implementer report,
  checkpoint message, proposal, receipt or journal path to a Validator.
- **REQ-31 Run log unchanged.** THE delivery SHALL add no run-log event, step name, field or
  marker, and THE Orchestrator SHALL keep every run-log call of `workflows/spec-run.md`; a
  checkpoint message is never a run-log record.
- **REQ-42 Dry run.** WHILE `/spec-run` runs with `--dry-run`, THE Orchestrator SHALL save no
  journal record.

### Route selection

- **REQ-33 Disable switch.** WHERE the environment variable `ORCHESTRAIL_CONTROLLER_STEP` is set
  to a value other than the empty string or `on` (documented value `off`; the rule of spec 014
  REQ-32), THE Orchestrator SHALL use the manual route for the whole run.
- **REQ-34 Availability probe.** WHEN `/spec-run` Step 0 item 2 completes in a
  single-repository run, THE Orchestrator SHALL resolve
  `CONTROLLER_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/controller-step.py}"`
  (the resolution `workflows/spec-run.md:49` uses for `repo-set.py`), run
  `python3 -I "$CONTROLLER_HELPER" version` once when that value is non-empty, and use the
  helper route only on exit 0 (an empty value counts as unavailable); IF any later
  subcommand exits 3, THEN THE Orchestrator SHALL switch to the manual route for the rest of
  the run and report the switch once.
- **REQ-45 Unavailable environment.** IF Python is older than 3.11, `git` cannot be executed,
  or spec 013's report-field lines cannot be read from the source checkout, THEN the helper
  SHALL exit 3 with `unavailable` and a reason code on stderr; IF the attempt record that
  `attempt` would print exceeds 1,048,576 bytes, THEN `attempt` SHALL exit 3 with
  `unavailable` and reason `record-too-large`.
- **REQ-52 Multi-repository runs.** WHERE `/spec-run` runs in multi-repository mode
  (`workflows/spec-run.md:55-60`), THE Orchestrator SHALL run no availability probe and no
  helper subcommand and SHALL use the manual route for the whole run.

### Canonical contract and delivery

- **REQ-32 Contract drift.** THE contract rules SHALL contain the anchored lines of C-1, and
  `version` SHALL print the same registries; THE acceptance suite SHALL fail when any
  anchored line and the `version` output differ.
- **REQ-35 Frozen validator.** THE delivery SHALL change no expression of
  `scripts/validate-contracts.sh`, SHALL keep every existing check passing, and SHALL place
  its new checks in the standalone `scripts/check-controller-step.py`, which neither
  `scripts/validate-contracts.sh` nor `scripts/sync.sh` calls.
- **REQ-36 Worker delta syntax.** THE workflows `atomic-execution-finalize`, `atomic-validation-close`,
  `atomic-validation-propose` and `composite-validation` SHALL instruct the worker, under `/spec-run`, to return each
  shared-file change that a DM-4 operation expresses as a DM-4 line in a fenced `delta` block,
  and every other shared-file change as a free-text `delta` block. Outside `/spec-run` these
  workflows keep today's behaviour and no consumer applies the rejection rule (013 DM-8).
- **REQ-37 Ignore rule.** THE repository's `.gitignore` SHALL contain the line
  `/.ai/tasks/*/*/checkpoints/`, and THE entry list that `scripts/setup-new-project.sh` appends
  to a consumer's `.gitignore` and the entry list in `docs/USAGE.md` SHALL contain
  `.ai/tasks/*/*/checkpoints/`.
- **REQ-38 Decision record.** THE delivery SHALL add an Accepted ADR recording the checkpoint
  journal, message, delta operations, the stop of REQ-24 and the helper route, indexed in
  `.ai/adr/index.md`.
- **REQ-39 Golden regression.** THE delivered change SHALL pass spec 012's offline suite
  (`python3 -I tests/golden-runs.py`) with no change to its expectations.
- **REQ-40 Audit proposals.** THE ADR of REQ-38 SHALL list as declined, each with the reason
  A-62 records, the two proposals that the spec 010 audit assigns to owner `13` (this spec's
  number at audit time; 010 REQ-02 and DM-7 give owner `13` the proposal type
  `checkpoint-repeat`): AUD-08-045 (one compression checkpoint per leaf cycle) and AUD-08-046
  (one location for improvement proposals)
  (`docs/audits/2026-11-17-rules-workflows-audit.md:1544-1545`).
- **REQ-41 Handoff digests.** WHERE the Orchestrator passes `--input-handoff-digest` to
  `attempt` or `--output-handoff-digest` to `receipt`, THE SYSTEM SHALL copy the given digest
  into the attempt record (and from it into the message) or into the receipt, and SHALL
  otherwise set the field to `null`; no journal record SHALL contain a handoff object. The
  sequential `/spec-run` of this delivery passes neither option (A-53).
- **REQ-43 Input bound.** IF a report, journal record or patch read by the helper exceeds
  1,048,576 bytes, THEN the helper SHALL exit 2 with `input-too-large`.
- **REQ-44 Determinism.** WHEN a subcommand runs twice on identical file bytes and git state,
  THE SYSTEM SHALL print byte-identical stdout and use no clock, random value or environment
  value other than those C-2 names.
- **REQ-46 Operating documentation.** THE delivery SHALL document in `docs/USAGE.md` and
  `docs/SPEC-RUN-QUICKSTART.md` how to enable, disable and resume the helper route and where
  the journal lives.
- **REQ-47 No savings claim.** THE delivered documentation, ADR and reports SHALL state that no
  token, cost or time saving of the helper route has been measured and that comparisons
  belong to spec 012.
- **REQ-48 Vocabulary entries.** THE delivery SHALL add the terms Checkpoint report,
  Checkpoint message, Checkpoint journal, Proposal, Checkpoint receipt and Attempt to
  `.ai/principles/domain.md` before the rules use them.
- **REQ-50 Final response composition.** THE `/spec-run` spawn instructions for the
  Implementer's GREEN batch and for the Validator SHALL require a final response that contains,
  in step order, every spec 013 report form the batch produced (GREEN; Check, then Completion
  when `/atomic-validation-close` ran), followed by every `delta` block the batch produced.
- **REQ-51 Context packet fields.** WHEN `attempt` or `compose` runs, THE SYSTEM SHALL set
  `packet_digest` to the `sha256:<hex>` digest of the leaf's latest Orchestrator
  `context-packet:` notes entry for the role (spec 014 DM-11; a `successor sha256:` entry
  counts) and `task_contract_hash` to `sha256:` plus `parts.contract.sha256` of the manifest
  of the packet file `<git-common-dir>/orchestrail-context/packets/<hex>.md` (spec 014 DM-4,
  DM-10), and set both to `null` when the entry is absent, is a `none` or `successor none`
  entry, or the packet file is missing, unreadable or has no parseable DM-4 manifest.
- **REQ-49 Rule size.** Each of the five new rule files of C-1 SHALL be `load: on-demand`
  and SHALL raise no `rule-size-exceeded` finding of spec 013's meter (013 REQ-01: at most 700
  words per top-level rule, whatever its `load:` mode); IF the content C-1 assigns to one of
  them would exceed that limit, THEN the delivery SHALL stop before writing that file and
  return to this specification through `/spec-sync` instead of moving sections.

## Data Model

All entities are **new**. JSON records are UTF-8 with sorted keys, `ensure_ascii=False`,
separators `,` and `:` and one trailing LF ("canonical JSON"). A digest is `sha256:` followed
by 64 lowercase hex characters. A record's self-digest (`payload_digest`, `proposal_id`) is
computed over the canonical JSON of the record without that key and without the trailing LF.
A file digest covers the file's raw bytes; an absent file has digest `null`.

### Identifiers

| Identifier | Form | Example |
|---|---|---|
| `leaf_id` | `^T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?$` (header id of `.ai/specs/completed/009-state-tool.md` `## Data Model`; forms from `workflows/validation-create-fixes.md:61`, `:77`) | `T-04d-fix-rounding` |
| `role` | `implementer` or `validator` | |
| `attempt` | integer ≥ 1 without leading zeros | `2` |
| `attempt_id` | `<leaf_id>.<role>.<attempt>` | `T-03.implementer.1` |
| `event_id` | `<attempt_id>.<checkpoint kind>` | `T-03.implementer.1.red` |
| `task_id` | base name of the canonical task directory | `task-12-oauth-login` |
| `repository_id` | digest of the UTF-8 canonical absolute path of `git rev-parse --git-common-dir` | |
| `worktree_id` | digest of the UTF-8 canonical absolute path of `git rev-parse --show-toplevel` | |
| Path reference | 013 DM-7 form `work:<relative POSIX path>` or `task:<relative POSIX path>`; no `..`, no leading `/` | `work:src/token.py` |

### Note entries (parsing rule, new)

The note entries of a leaf block are obtained by taking every `notes` field group (spec 009 grammar,
`.ai/specs/completed/009-state-tool.md` → "Section and block grammar"),
its field line without the `notes:` label and each of its continuation lines; splitting each
of these lines on `; `, except that a piece which follows a `tdd: red digest —` piece on the same
line, matches `^.+ → test_\w+(, test_\w+)*$` and starts with none of `tdd:`, `context-` or `verification:` is joined to
that digest entry (the digest separates its behaviours with `; `, `workflows/atomic-execution-tests.md:228`,
while spec 014 DM-11 appends other entries to the same line); and trimming spaces from each piece. Every non-empty piece is one entry, in file order. This covers separate `notes:` groups, continuation lines
(`workflows/atomic-execution-tests.md:212-213`, `:227-228`) and `; `-joined entries (spec 014 DM-11, append rule). "A note starting with X" means an entry
starting with X. `amendment_notes`, the C-4 note checks and REQ-51 use this rule.

### DM-1 Checkpoint journal (new; local, ignored)

```text
<task>/checkpoints/
  attempts/<attempt_id>.json
  reports/<event_id>.md
  reports/<event_id>.conflict-<first 12 hex of the report digest>.md
  messages/<event_id>.json
  proposals/<event_id>.<proposal_seq>.json
  proposals/<event_id>.<proposal_seq>.patch      (only when the patch is non-empty)
  receipts/<event_id>.json
```

Created by the Orchestrator on the first helper-route spawn of the task. Files are created
once and never rewritten; readers ignore names ending in `.tmp`. The journal moves with the
task directory and is never committed (REQ-37); `/finalization` snapshots and renames every
file of the task directory, ignored files included, so archival keeps it. Finalization
excludes this top-level subtree from Markdown link rewriting and preserves every report
byte, including historical links, in the archive and its task snapshot. Git ignores
the journal in both task locations and under `.ai/context/finalization/*/snapshot/task/checkpoints/`.
Consumer setup lists both narrow patterns and installs them for tracked knowledge.
In the default consumer layout its existing `.ai/` or `.ai` rule already covers both paths.
`/compress-state` does not touch it. No cleanup is defined. Migration: none; a task without
a journal is a manual-route task.

### DM-2 Attempt record (`checkpoint_attempt`)

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | `1` | |
| `kind` | `"checkpoint_attempt"` | |
| `attempt_id`, `leaf_id`, `role`, `attempt` | as Identifiers | `attempt` = 1 + highest existing attempt for leaf and role |
| `supersedes` | `attempt_id` or `null` | The previous attempt of this leaf and role |
| `dispatched` | object | `repository_id`, `worktree_id`, `branch` (string or `null` when detached), `head_revision` (full object name), `state_sha256`, `plan_sha256`, `description_sha256`, and `untracked` (list of `{"path", "sha256"}` sorted by path: every untracked, non-ignored path under `WORK_DIR` outside the task directory and `AI_DIR`) at the time `attempt` ran |
| `packet_digest`, `task_contract_hash` | digest or `null` | Spec 014 packet in effect at dispatch (REQ-51) |
| `input_handoff_digest` | 64 hex or `null` | Opaque handoff digest passed with `--input-handoff-digest` (REQ-41); `null` in the sequential `/spec-run` |
| `telemetry_ref` | string or `null` | The run-log adapter `checkpoint_id` issued for this spawn (`workflows/spec-run.md:299-321`), passed with `--telemetry-ref`; opaque, never read to decide |

### DM-3 Checkpoint message (`checkpoint_message`)

| Field | Type | Meaning |
|---|---|---|
| `schema_version`, `kind` | `1`, `"checkpoint_message"` | |
| `event_id`, `attempt_id`, `leaf_id`, `role`, `attempt`, `checkpoint` | Identifiers | `checkpoint` ∈ `red`, `pinned`, `green`, `review` |
| `task_id`, `repository_id`, `worktree_id` | Identifiers | Must equal the attempt record's `dispatched` values, else `worktree-changed` |
| `branch`, `head_revision` | observed | Current branch (or `null`) and `HEAD` |
| `base_commit` | string or `null` | The leaf block's `base_commit:` value |
| `block` | object | Observed `atomic_tests`, `atomic_execution`, `atomic_validation` (string or `null` when absent), `blocker` (string), `amendment_notes` (number of note entries starting with `tdd: test amended — `) |
| `test_mode` | `ordinary`, `characterize`, `n-a`, `pre-tdd` or `null` | `red` → `ordinary`; `pinned` → `characterize`; `green` → `n-a` when `atomic-tests: n-a`, `pre-tdd` when the field is absent, else the `test_mode` of the message of the leaf's latest `red`/`pinned` receipt, else `null`; `review` → `null` |
| `verdict` | `"DONE"`, `"NEEDS WORK"` or `null` | Check form `Verdict:` value; `review` only |
| `test_paths` | list of `{"path", "sha256"}` sorted by path (`path` in `work:` form; `sha256` `null` for a deleted path) | `red`/`pinned`: the dirty `target_files:` entries; `green`: the `test_paths` of the message of the leaf's latest `red`/`pinned` receipt, else the changed paths of the leaf's test commit (C-4), else (`n-a`, `pre-tdd`) `[]`, each hashed now; `review`: `[]` |
| `changed_paths` | same shape | `green`: the dirty `target_files:` entries (implementation files and any amended test files); otherwise `[]` |
| `stage_paths` | list of strings sorted | Paths relative to `WORK_DIR` for `git add`, run in `WORK_DIR`: `red`/`pinned` → `test_paths`; `green` → `changed_paths`; `review` → `[]`. A deleted path is staged by `git add <path>` like any other. `target_files:` entries that are not dirty are not staged |
| `expected_parent` | string or `null` | `red`, `pinned`, `green`: the last sha of the leaf's `commits:` at compose time, else the attempt's `dispatched.head_revision`; `review`: `null` (C-4 commit rule) |
| `frozen_tests` | `intact`, `amended`, `changed-unrecorded`, `not-applicable`, `unknown` | `green` only: `intact` when every `test_paths` digest equals the digest in the receipt's message; `amended` when some differ and `block.amendment_notes` is greater than in that message; `changed-unrecorded` when some differ and it is not; `unknown` when the test paths came from a `test:` commit instead of a receipt; `not-applicable` for `n-a`, `pre-tdd` and the other kinds |
| `source_digests` | object | `task:state.md` and `task:plan.md` (the only DM-4 targets) → file digest at compose time |
| `description_sha256` | digest | The leaf's `description.md` |
| `report_sha256` | digest | `reports/<event_id>.md` |
| `report_forms` | list of strings in report order | Form names detected (C-4): `RED`, `GREEN`, `Check`, `Completion` |
| `acceptance_criteria`, `findings`, `blockers`, `decisions_needed`, `evidence` | lists of strings | Verbatim list items of the corresponding form fields, all forms in report order |
| `empty_reasons` | object | For each of the five lists above that is empty: the verbatim field value (`none`, `unknown — …`, `not applicable — …`) of the first form |
| `next_gate` | string | `Next:` value of the last form |
| `proposed_delta` | list | Structured operations (DM-4) in report order, each with its original DM-4 fields plus `block_index` (0-based index of its `delta` block) and `line` (1-based line within the block) |
| `manual_deltas` | list of `{"block", "sha256", "reason"}` | Unstructured or empty `delta` blocks; `reason` ∈ `delta-unstructured`, `delta-empty` |
| `packet_digest`, `task_contract_hash` | digest or `null` | Packet in effect when `compose` runs (REQ-51); differs from the attempt record after a spec 014 successor packet at the RED continuation |
| `context_receipt` | string or `null` | The leaf's latest worker `context-receipt:` notes entry for the role, verbatim (spec 014 DM-11) |
| `input_handoff_digest`, `telemetry_ref` | copied | From the attempt record |
| `payload_digest` | digest | Self-digest |

`acceptance_criteria` replaces the previous revision's `ac_ids`: subtask descriptions carry no
criterion identifiers today (`templates/subtask-description.md:32-37`); when a spec 014 contract
supplies identifiers, they appear verbatim in the items.

### DM-4 Delta operations (worker-authored; one JSON object per line)

| `op` | Other keys (all required) | Target and effect |
|---|---|---|
| `plan-status` | `row`, `from`, `to` | `plan.md` `## Subtasks` table row whose `ID` cell equals `row`; the `Status` cell (columns located by header name) changes from `from` to `to`; both in the `plan.md` status vocabulary (`rules/contract-phases.md:306-316`) |
| `block-field` | `block`, `field`, `from`, `to` | Composite block `block` in `## Subtask Progress`; `field` ∈ `rollup`, `integration-validation` (header segments, vocabularies `rules/contract-phases.md:241-242`) or `blocker` (field line; `to` non-empty single line) |
| `block-notes-append` | `block`, `text` | Adds the field line `  notes: <text>` after the last `notes` field group of composite block `block` |
| `section-append` | `section`, `lines` | Task `state.md` section whose heading line equals `section`, which must be `## Improvement Proposals (<leaf>)` or `## Integration Issues (<composite>)`; appends `lines` (non-empty list) at the end of the section, or creates the section at the end of the file when absent. It expresses only an addition: a change that rewrites or marks existing lines of the section (for example the upsert of `workflows/atomic-validation-propose.md:62-64`) is returned as a free-text `delta` block (REQ-36) |
| `request` | `action` | `action` = `compress-state`; produces no patch; satisfied by the existing compression of `workflows/spec-run.md:419` |

Every string value is single-line UTF-8 without CR, LF or NUL; unknown or missing keys, a
non-string value or a duplicate key make the line invalid (`delta-invalid`). An operation
whose `from` equals `to` is valid and is classified `already-applied` when the current value
equals it (a routine "unchanged" result of `workflows/atomic-execution-finalize.md:55-61`), else
`conflict`. Lines are parsed
in order; later operations see the effects of earlier ones.

Rendering rules: a `Status` cell is rewritten as one space, `to`, and spaces padding the cell to
its previous character length (no padding when `to` is longer, then one trailing space). A
header segment `field: value` keeps its position. `section-append` keeps one blank line before
the next `## ` heading and separates a created section from preceding content by one blank
line. Blocks are parsed with the grammar of `.ai/specs/completed/009-state-tool.md` → `## Data
Model` → "Section and block grammar" (a formalization of `rules/contract-phases.md:176-283`); unknown
fields, including `state_receipts:`, are preserved byte for byte.

Idempotence: an operation is `already-applied` when its effect already holds — `to` equals the
current value (including `from` = `to`), the exact `notes` text exists in a `notes` group of the
block, or `lines` already occur contiguously in the section; it is `apply` when `from` equals
the current value (or the append target lacks the text); otherwise `conflict`.

### DM-5 Operation policy

"Own leaf" is the message's `leaf_id`; "own composite" is the composite block whose actual
`children:` list contains it (`workflows/atomic-execution-finalize.md:55-56`). Any operation not listed is
`rejected` (`op-not-allowed`); an allowed operation with an unlisted transition is `rejected`
(`transition-not-allowed`). The policy check runs first, then the DM-4 idempotence
classification. An operation whose `from` equals `to` passes the transition check whenever its
operation, target row or block and field are allowed for the checkpoint at all, and is then
classified by idempotence.

| Checkpoint / role | Allowed operations and transitions |
|---|---|
| `red`, `pinned` / implementer | none |
| `green` / implementer | `plan-status` own leaf `not-started`/`in-progress` → `done`; `plan-status` own composite from `not-started`, `in-progress`, `done`, `blocked` to `in-progress`, `done` or `blocked`; `block-field` own composite `rollup` (any → any value) and `blocker`; `block-notes-append` own composite; `request` |
| `review` / validator | `plan-status` own leaf `done` → `reviewed` when `verdict` is `DONE`, `done` → `blocked` when `NEEDS WORK`; `plan-status` own composite `done`/`in-progress` → `reviewed` only when its `integration-validation` is `complete` after the preceding operations, and `reviewed`/`done` → `in-progress`; `block-field` own composite `integration-validation` (any value → any other value of its vocabulary, including the D8 revert to `not-started`, `workflows/composite-validation.md:135-136`), `rollup` (any → any value) and `blocker` (any text → any text); `block-notes-append` own composite; `section-append` for `## Improvement Proposals (<own leaf>)` and `## Integration Issues (<own composite>)`; `request` |

Protected (`protected-field`, always `rejected`): any leaf block field; git fields; `children:`;
any block or row other than own leaf and own composite; removal of any line.

### DM-6 Proposal (`checkpoint_proposal`) and patch

| Field | Meaning |
|---|---|
| `schema_version`, `kind` | `1`, `"checkpoint_proposal"` |
| `event_id`, `payload_digest` | Of the message (the "original event" of the previous revision) |
| `proposal_seq` | 1 + number of proposals of this event already in the journal |
| `derived` | `true` when any target's current digest differs from `source_digests` |
| `operations` | One `{"index", "op", "classification", "reason"}` per structured operation; `reason` is `null` for `apply`/`already-applied` |
| `files` | Per changed target, in operation order of first use: `{"target", "before_sha256", "after_sha256"}` |
| `requests` | Actions of `request` operations |
| `manual_deltas` | Copied from the message |
| `patch_sha256` | Digest of the patch bytes, or `null` when no file changes |
| `apply_root` | Absolute repository top level |
| `proposal_id` | Self-digest |

The patch is a unified diff with `a/` and `b/` prefixes, paths relative to the repository top
level, one file section per `files` entry, three context lines, LF endings, and nothing else.
`render --emit json` prints the proposal; `render --emit patch` prints the patch; both read the
same inputs.

### DM-7 Receipt (`checkpoint_receipt`)

| Field | Meaning |
|---|---|
| `schema_version`, `kind` | `1`, `"checkpoint_receipt"` |
| `event_id`, `payload_digest` | Of the message |
| `seq` | 1 + number of receipts already in the journal |
| `proposal_ids` | Every proposal of the event, in `proposal_seq` order |
| `files` | Of the proposal with the highest `proposal_seq`: `{"target", "before_sha256", "after_sha256"}` |
| `manual_deltas` | Of the message, each with `"applied": "asserted"` (`--manual-applied`; applied before `render`, REQ-20) |
| `commit` | `null`, or `{"sha", "parent", "paths": [{"path", "sha256"}], "bookkeeping_paths": [...]}` verified by C-4 (paths top-level relative) |
| `state_sha256`, `plan_sha256` | Current digests when the receipt is printed |
| `output_handoff_digest` | 64 hex or `null` (REQ-41) |

### DM-8 Inspection (`controller_inspection`)

| Field | Meaning |
|---|---|
| `schema_version`, `kind` | `1`, `"controller_inspection"` |
| `reads` | One entry per read, in this fixed order: `git-repository`, `git-head`, `git-status`, `task-state`, `plan`, `leaf-block` (only with `--leaf`), `leaf-description` (only with `--leaf`), `journal`; each `{"name", "status": "ok"\|"error", "source", "sha256", "error_code"}`; `error_code` is `null` or one of `missing`, `unreadable`, `too-large`, `invalid-utf8`, `parse-error`, `git-failed` |
| `repository` | `repository_id`, `worktree_id`, `top_level`, `branch`, `head_revision`, `dirty_paths` (sorted, relative to `WORK_DIR`, ignored files excluded) |
| `task` | `task_id`, `flow`, `phases` (the `## Phases` values) |
| `plan_rows` | `{"id", "type", "status", "depends_on", "dependencies_satisfied"}` per row in table order; `type` `leaf` when the column is absent; `depends_on` `[]` for `—`, `-` or empty; `dependencies_satisfied` by `workflows/execution-execute.md:36-37` (leaf `done`/`reviewed`; composite also `integration-validation: complete`) |
| `leaf` | With `--leaf`, else `null`: object below |
| `journal` | With `--leaf`, else `null`: `{"active_attempts": {"implementer": <attempt_id or null>, "validator": <attempt_id or null>}, "events": {<kind>: {"event_id", "state"}}}`; `events` holds one entry per checkpoint kind that has any record for the leaf, naming the event of the highest attempt and its DM-9 state |
| `obstacles` | Sorted codes: `branch-mismatch` (current branch ≠ block `branch:`), `base-commit-not-ancestor`, `block-invalid`, `plan-row-missing`, `plan-table-invalid`, `dependency-unknown`, `dependency-cycle`, `description-missing`, `description-ambiguous`, `journal-record-invalid` |
| `sufficient` | `true` only when every read is `ok` |

`leaf` object (every key always present; `null` when the field is absent from the block):
`id` (string), `atomic_tests`, `atomic_execution`, `atomic_validation`, `last_action`,
`blocker`, `repo`, `branch`, `base_branch`, `base_commit`, `pr` (string or `null`),
`target_files` (list of strings: split on `,`, trimmed, empty pieces dropped, as spec 017 C-3),
`commits` (list of strings, split on `,` and trimmed), `notes` (list of note entries by the
note-entry rule), `unknown_fields` (sorted list of field names), `composite_parent` (id of the
composite whose `children:` lists the leaf, or `null`), `description_path` (`task:` path
reference or `null`).

### DM-9 Reconciliation (`checkpoint_reconciliation`)

Output: `{"schema_version": 1, "kind": "checkpoint_reconciliation", "journal": "present" | "absent",
"events": [...]}`; each entry `{"attempt_id", "event_id", "expected", "state", "next_action",
"details"}`, sorted by `attempt_id` then by kind order (`red`/`pinned`, `green`, `review`).
`expected` is the event's kind when `event_id` is set and `test-boundary`, `green` or `review`
when it is `null`; `details` is `{"reasons": [<sorted reason codes of the check that decided
the row, C-3>], "commit": <the sha named by rows 2 and 7, else null>}`.

**Due events.** For each attempt record: a validator attempt is due `review`; an implementer
attempt is due its test boundary (`red` or `pinned`) and `green`, except that no test
boundary is due when the leaf block records `atomic-tests: n-a` or is pre-TDD, or when a
`red`/`pinned` receipt of an earlier attempt of the leaf exists (a recreated Implementer
resumes at `green`, `workflows/spec-run.md:274-278`). Every due event that has a report,
message or receipt gets an entry with its `event_id`. In addition, the first due event of the
active attempt without any record gets one entry with `event_id: null` and `expected` set to
`test-boundary`, `green` or `review`; later due events without records get none.

**Canonical completion predicates** (read from the leaf block, its `commits:` and the plan row;
"test commit" as defined in C-4): test boundary — `commits:` has a test commit; `green` —
`atomic-execution: complete`, plan row `done` or `reviewed`, and `commits:` has an entry that
is not a test commit (`rules/contract-git-flow.md:91-98`); `review` —
`atomic-validation` is `complete` or `failed` and the plan row is `reviewed` or `blocked`.

**Branch tip.** "Branch tip" below is the commit that `git rev-parse --verify
refs/heads/<branch>` prints for the leaf block's recorded `branch:` value; `reconcile` never
uses `HEAD`, because it runs before Step 0 has checked out the leaf branch. For a leaf whose
plan row is not `reviewed`, a missing `branch:` field or ref makes every receipted event of
that leaf `receipt-contradicted`. For a `reviewed` leaf no branch or ancestry check is made:
after integration `/restack` may replay its commits under new shas and rewrite `commits:`
(`rules/contract-phases.md:256-257`, `workflows/spec-run.md:494-495`) and its branch may be
deleted, and Step 0 reconciliation stays the authority for that git state.

**Commit requirement** (`red`, `pinned`, `green`): a commit satisfying the C-4 commit
predicate lies between the attempt's `dispatched.head_revision` (exclusive) and the branch tip
(inclusive) and its sha is in `commits:`. `review` has no commit requirement.

States, evaluated in table order; the first matching row applies:

| # | `state` | Condition | `next_action` |
|---|---|---|---|
| 1 | `invalid` | A record of the event fails its schema, self-digest or bound | `stop` |
| 2 | `receipt-contradicted` | Plan row of the leaf not `reviewed`, and a receipt whose commit is not an ancestor of the branch tip or no longer exists | `stop` |
| 3 | `receipted` | Valid receipt | `none` |
| 4 | `superseded` | Attempt is not active | `none` |
| 5 | `conflicted` | A `reports/<event_id>.conflict-*` file exists, or a message exists and `render` would classify an operation `conflict` or `rejected` | `stop` |
| 6 | `manual-route` | A message exists and `render` would exit 1 with a fallback code (C-6); or no message exists and the canonical completion predicate holds; or a report but no message exists and `compose` would exit 1 with a fallback code | `none` when the canonical completion predicate holds, else `manual` |
| 7 | `commit-found` | Message exists; a commit satisfying the commit predicate is the branch tip but its sha is not in `commits:` | `record-commit` (REQ-27) |
| 8 | `received` | Message exists and the commit requirement is not met | `commit` |
| 9 | `committed` | Message exists, commit requirement met, no proposal saved | `manual-then-render` when `manual_deltas` is non-empty, else `render-and-apply` |
| 10 | `applied-unreceipted` | A proposal is saved and a fresh render classifies no operation `apply` | `receipt` |
| 11 | `partially-applied` | A proposal is saved and a fresh render classifies some operations `already-applied` and others `apply` | `render-and-apply` |
| 12 | `proposed` | A proposal is saved and every operation is still `apply` | `render-and-apply` |
| 13 | `reported` | Report, no message | `compose` |
| 14 | `dispatched` | No record for the due event (`event_id: null`) | `await-or-recreate` (recreate per `workflows/spec-run.md:277-278` when the worker is gone) |

"Would exit" means `reconcile` runs the same checks as that subcommand in-process, read-only,
without printing its output. Every event therefore has at least one saved proposal before its
receipt; an event without structured operations gets a proposal with empty `files`.

An event of kind `review` meets the commit requirement trivially, so it goes from `reported`
to `committed`. Manual deltas applied before an interruption are
re-checked by the manual route, which reads each target before changing it (C-8).

Without a journal, `reconcile` prints `{"events":[],"journal":"absent","kind":"checkpoint_reconciliation","schema_version":1}`
and exits 0; the Orchestrator then uses the manual route's existing reconciliation (C-8).

### DM-10 Summary (`checkpoint_summary`)

`{"schema_version": 1, "kind": "checkpoint_summary", "task_id", "leaves": {<leaf_id>:
{"attempts": {"implementer": n, "validator": n}, "events": {<event_id>: <DM-9 state>}}},
"totals": {"attempts", "reports", "messages", "proposals", "derived_proposals", "receipts",
"operations_applied", "operations_already_applied", "manual_deltas", "conflict_reports"}}`. Every count is an integer ≥ 0 computed from journal records only.

## Contracts & Interfaces

### C-1 Contract rules and anchored lines

Five new rules, each `load: on-demand`, each with exactly one section, and each a mandatory
entry of `spec-run`'s spec 013 `loads:` declaration (the manual route needs the last three):

| Rule | Section | Content |
|---|---|---|
| `rules/contract-checkpoints.md` | `## Helper route` | C-5 including the save procedure and REQ-53's kind selection, C-7's waiting triggers as its last paragraph, and the first four anchored lines below |
| `rules/contract-checkpoint-stops.md` | `## Stop classes` | C-6 and the `Checkpoint stop codes:` line |
| `rules/contract-checkpoint-manual.md` | `## Manual route` | C-8 including the `Unreceipted reports:` line |
| `rules/contract-delta-operations.md` | `## Delta operations` | DM-4 and the `Delta operations:` line |
| `rules/contract-delta-policy.md` | `## Operation policy` | DM-5 |

The two delta rules are also declared in the `loads:` of the four workflows of REQ-36. The
layout is fixed; a file that would exceed spec 013's 700-word limit stops the delivery
(REQ-49). The rules state the contract in the fewest words that keep it unambiguous (P6); they
cite this spec's tables by content, not by restating its rationale.
`rules/contract-orchestration.md → ## Shared-file discipline` (or the rule file that holds
that heading after spec 013's split, A-55) gains one sentence citing the two delta rules and
`contract-checkpoints` as the canonical definitions. The records of DM-2, DM-3 and DM-6–DM-10 are defined by this spec's Data
Model and produced only by the helper, whose `version` output names their schema versions;
agents never author them.

Anchored lines, each exactly once in the named file:

| File | Line |
|---|---|
| `rules/contract-checkpoints.md` | `Checkpoint kinds: red \| pinned \| green \| review` |
| `rules/contract-checkpoints.md` | `Checkpoint journal: attempts \| reports \| messages \| proposals \| receipts` |
| `rules/contract-checkpoints.md` | `Controller-step exit codes: 0 completed \| 1 rejected \| 2 invalid-invocation \| 3 unavailable` |
| `rules/contract-checkpoints.md` | `Controller-step disable: ORCHESTRAIL_CONTROLLER_STEP=off` |
| `rules/contract-checkpoint-stops.md` | `Checkpoint stop codes: ` followed by the exit 1 and exit 2 codes of the C-6 stop row, separated by ` \| `, in table order |
| `rules/contract-delta-operations.md` | `Delta operations: plan-status \| block-field \| block-notes-append \| section-append \| request` |

The journal line names the subdirectories of `<task>/checkpoints/` (DM-1).

Anchored lines in `workflows/spec-run.md`, each exactly once (Step 0 for the first two, Step 4
for the others):

```text
Checkpoint route: in a single-repository run, after Step 0 item 2, probe `$ORCHESTRAIL_HOME/scripts/controller-step.py version` once; use `contract-checkpoints → ## Helper route` only on exit 0 and only while `ORCHESTRAIL_CONTROLLER_STEP` is unset, empty or `on`; otherwise, in multi-repository mode and after any later exit 3, use `contract-checkpoint-manual → ## Manual route`.
Checkpoint resume: on the helper route, run `controller-step.py reconcile` before item 3's clean-tree decision, name its next actions in any stop, and otherwise follow them before any other mutation.
Checkpoint waiting: while a worker runs, act only on the waiting triggers of `contract-checkpoints → ## Helper route`.
Checkpoint acceptance: on the helper route, a leaf's next worker step, its Validator, the next branch and any pull request wait for the saved receipt of the preceding boundary.
Checkpoint facts: on the helper route, take plan, leaf, branch and dependency facts after a boundary from `controller-step.py inspect`, not from whole-file reads.
Checkpoint progress: report each accepted boundary in one line — event id, resulting statuses, next gate — without restating the worker report.
Checkpoint isolation: never pass an Implementer report, checkpoint message, proposal, receipt or journal path to a Validator.
Checkpoint final response: end the GREEN batch and the validation batch with every report form of the batch in step order, then every delta block.
Checkpoint dry run: `--dry-run` saves no journal record.
```

`version` prints exactly (one line, canonical JSON; shown wrapped here):

```text
{"kind":"controller_version","record_schemas":{"checkpoint_attempt":1,"checkpoint_message":1,
"checkpoint_proposal":1,"checkpoint_receipt":1,"checkpoint_reconciliation":1,"checkpoint_summary":1,
"controller_inspection":1},"registries":{"checkpoint_kinds":["red","pinned","green","review"],
"delta_operations":["plan-status","block-field","block-notes-append","section-append","request"],
"disable":"ORCHESTRAIL_CONTROLLER_STEP=off","exit_codes":{"0":"completed","1":"rejected",
"2":"invalid-invocation","3":"unavailable"},"journal":["attempts","reports","messages","proposals",
"receipts"],"stop_codes":[<stop codes in table order>]},"schema_version":1}
```

The drift check (AC-13) takes the text after the first `: ` of each rule line; a line without
` | ` compares as a string (`disable`); others split on ` | ` into a list, and the exit-code
items split once more on their first space into the `exit_codes` map; the result must equal the
registry of the same name.

### C-2 Command line

```text
python3 -I scripts/controller-step.py version
python3 -I scripts/controller-step.py inspect   --work W --task T [--leaf ID]
python3 -I scripts/controller-step.py attempt   --work W --task T --leaf ID --role R
                                                [--input-handoff-digest H] [--telemetry-ref S]
python3 -I scripts/controller-step.py compose   --work W --task T --attempt-id A --checkpoint K
python3 -I scripts/controller-step.py render    --work W --task T --event E --emit json|patch
python3 -I scripts/controller-step.py receipt   --work W --task T --event E [--commit SHA]
                                                [--manual-applied] [--output-handoff-digest H]
python3 -I scripts/controller-step.py reconcile --work W --task T
python3 -I scripts/controller-step.py summary   --work W --task T
```

- `--work` and `--task` resolve to canonical absolute directories; the task directory and every
  DM-4 target must lie inside `git rev-parse --show-toplevel` of `WORK_DIR`
  (`target-outside-repository`, exit 2).
- `compose` reads `reports/<event_id>.md` and the attempt record; `render` and `receipt` read
  `messages/<event_id>.json` and, for `receipt`, the event's proposals. If
  `messages/<event_id>.json` already exists, `compose` prints it and exits 0 when its bytes
  equal the message it would print, and otherwise exits 1 with `event-exists`.
- `--checkpoint` takes a kind of DM-3; `--role` `implementer` or `validator`; `--emit` `json` or
  `patch`; handoff digests 64 lowercase hex; `--telemetry-ref` matches
  `^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$` (`rules/contract-run-log.md:213`, `hook.identity_pattern`). Any other value, a repeated option or a missing required
  option → exit 2 `invalid-arguments`.
- The source checkout is `ORCHESTRAIL_HOME` when set and non-empty, otherwise the parent of the
  helper's own directory (the existing script convention, `.ai/memory/architecture.md:255`);
  spec 013's `rules/contract-reports.md` is read from it.
- For REQ-51 the packet store is `<git-common-dir>/orchestrail-context/packets/` with
  `<git-common-dir>` from `git rev-parse --path-format=absolute --git-common-dir` in `WORK_DIR`
  (spec 014 DM-10); only the last three lines of a packet file (the DM-4 manifest of spec 014)
  are read, from the end of the file, so REQ-43 does not bound the packet size.
- Git subcommands used, always with `GIT_OPTIONAL_LOCKS=0`, `GIT_TERMINAL_PROMPT=0`, `LC_ALL=C`
  and no pager: `rev-parse`, `status --porcelain=v1 -z --untracked-files=all --no-renames`,
  `merge-base --is-ancestor`, `cat-file`, `diff-tree -r -z --no-commit-id --name-status`,
  `ls-files`, `check-attr`. Environment values read: `PATH`, `HOME`, `ORCHESTRAIL_HOME`.
- stdout carries exactly one canonical JSON document (or, for `--emit patch`, the patch) on
  exit 0 and on exit 1; it is empty on exits 2 and 3. stderr carries one line `<code>:
  <detail>` per reason, without file contents.

### C-3 Exit and reason codes

| Exit | Meaning | Reason codes |
|---|---|---|
| 0 | Completed; facts may include obstacles; never a permission to advance | — |
| 1 | Rejected; stdout `{"schema_version":1,"kind":"controller_rejection","command","event_id","reasons":[{"code","detail","index"}]}` (`command`: subcommand name; `event_id`: string or `null`; `reasons` sorted by `index` then `code`; `detail`: one line naming paths, fields or values, never file contents; `index`: 0-based position in `proposed_delta` for an operation-level reason, else `null`); for `inspect`, stdout is the DM-8 document with `sufficient: false` | `attempt-superseded`, `attempt-unknown`, `report-not-canonical`, `commit-missing`, `manual-unconfirmed`, `proposal-missing`, `checkpoint-mismatch`, `worktree-changed`, `block-invalid`, `red-not-established`, `report-form-missing`, `report-form-unexpected`, `report-contains-marker`, `delta-truncated`, `delta-invalid`, `event-exists`, `conflict`, `op-not-allowed`, `transition-not-allowed`, `protected-field`, `target-missing`, `unsupported-line-endings`, `invalid-utf8`, `not-applied`, `partial`, `diverged`, `commit-mismatch`, `journal-record-invalid`, `unsupported-content`, `unlisted-changes`, `test-paths-unreported`; `inspect`: any DM-8 read `error_code` |
| 2 | Invalid invocation | `invalid-arguments`, `unknown-command`, `target-outside-repository`, `input-too-large`, `file-missing` |
| 3 | Unavailable | `unavailable` with `python-unsupported`, `git-unavailable`, `report-contract-unavailable` or `record-too-large` (an attempt record that would exceed REQ-43's bound, for example through a long `dispatched.untracked` list) |

### C-4 Composition rules

**Report forms.** `compose` reads the four `Report fields — <Form>:` lines of spec 013's
`rules/contract-reports.md` (013 DM-8) from the source checkout (C-2). A form is a run of field lines
`<Field>:` or `<Field>: <value>` whose names equal one anchored list in order, starting at
`Boundary:`; list items are the following lines that start with one or more spaces and `- `.
Fenced `delta` blocks are recognized with the fence rules of `rules/contract-run-log.md:409-419`
applied to the info string `delta`. Spec 013's rejection rule for truncated blocks (013 DM-8,
"Delta block" rule) is applied first on the helper route; a block it
cannot bring to a complete report yields `delta-truncated` (C-6).

**Consistency table (REQ-14).**

| Kind | Required forms | Required block state |
|---|---|---|
| `red` | exactly one RED form with `Mode: ordinary`; no GREEN | `atomic-tests: red` (`failed` → `red-not-established`) |
| `pinned` | exactly one RED form with `Mode: characterize`; no GREEN | `atomic-tests: pinned` |
| `green` | exactly one GREEN form; optionally one preceding RED form with `Mode: n-a`, or, for a block without `atomic-tests:`, with `Mode: not applicable — pre-TDD task` (013 Edge Cases, legacy block) | `atomic-execution: complete`, `blocker: none`, and `atomic-tests` `green`, or `n-a` with a `tdd: none — ` note, or absent with a `pre-TDD task, TDD step skipped` note; with `green`, a test-path source of DM-3 (`red`/`pinned` receipt or recorded `test:` commit) must exist |
| `review` | exactly one Check form, optionally followed by one Completion form | `atomic-validation: complete` with `Verdict: DONE`, or `failed` with `Verdict: NEEDS WORK` |

No form at all → `report-form-missing`; any other combination → `report-form-unexpected`.

**Test commit.** A sha of `commits:` is a test commit when the subject line of
`git cat-file commit <sha>` matches `^test(\([^)]*\))?!?: `; the leaf's test commit is the
last such entry in `commits:` order. A sha that `cat-file` cannot read is neither.

**Commit rule.** The *commit predicate* holds for a commit when it has exactly one parent, its
parent is the message's `expected_parent` (DM-3: the last sha of the leaf's `commits:` when
`compose` ran, else the attempt's `dispatched.head_revision`, so a test commit made on the
manual route is a valid parent of a helper-route `green` commit), and its changed paths, as printed by `diff-tree` relative to the
repository top level, equal the message's `stage_paths` each prefixed with `git rev-parse
--show-prefix` of `WORK_DIR`, plus any paths inside the task directory or `AI_DIR`
(bookkeeping allowed by `rules/contract-git-flow.md:158-167`, listed in `bookkeeping_paths`). A path
with status `D` must have digest `null` in the message; for every other path of `stage_paths`
the SHA-256 of the committed blob equals the message digest (bookkeeping paths are not
digest-checked). `receipt --commit` additionally requires the commit to be `HEAD` (it runs in
the ordinary flow on the leaf branch); DM-9 `commit-found` requires it to be the branch tip
(DM-9); the DM-9 commit requirement uses the predicate alone. A `review` event takes no
`--commit`.

**Content the digest rule cannot cover.** Because a committed blob equals the working file only
without content conversion, `compose` exits 1 with `unsupported-content` (a fallback for the
boundary, C-6) when any `stage_paths` entry is a symbolic link, contains a CR byte, or has a
`filter`, `ident`, `text`, `eol` or `working-tree-encoding` attribute set to anything but
unspecified or unset (`git check-attr filter ident text eol working-tree-encoding --
<paths>`).

**Check order.** `compose` runs its checks in five stages and stops after the first stage
that fails: (1) argument, existence and size checks (exit 2) and the report contract
(`report-contract-unavailable`, exit 3); (2) attempt identity —
`attempt-unknown`, then `attempt-superseded` — each returned alone; (3) report form on disk —
`report-contains-marker`, `report-not-canonical`, `invalid-utf8` — every failing code of this
stage; (4) `event-exists`, then `worktree-changed`, each returned alone; (5) the content
checks — `block-invalid`, then block state (REQ-14), forms (REQ-14), `unsupported-content` (C-4), `unlisted-changes`
(REQ-54), `test-paths-unreported` (REQ-55), `delta-truncated` and `delta-invalid` — collecting
every failing code. The C-6 precedence rule applies only to the codes one stage returns, so a
late report of a superseded attempt is always the no-op `attempt-superseded`, whatever its
block state.

**Report canonical form.** LF line endings only, exactly one trailing LF, no line starting with
`ORCHESTRAIL_REPORT_V1 ` or `ORCHESTRAIL_DISPATCH_V1 `; otherwise `report-not-canonical`
(or `report-contains-marker` for a marker line).

### C-5 Helper route in `/spec-run`

**Save procedure.** `## Helper route` contains exactly one fenced block with info string
`sh checkpoint-save`, holding this function (AC-08 extracts and runs it):

```sh
checkpoint_save() {  # checkpoint_save TMP FINAL KEEP_CONFLICT(yes|no)
  if [ ! -e "$2" ] && [ ! -L "$2" ] && ln "$1" "$2" 2>/dev/null; then
    rm -f "$1"; echo saved
  elif [ ! -L "$2" ] && [ -f "$2" ] && cmp -s "$1" "$2"; then
    rm -f "$1"; echo duplicate
  elif [ -e "$2" ] || [ -L "$2" ]; then
    if [ "$3" = yes ]; then
      if h=$(sha256sum "$1" 2>/dev/null) || h=$(shasum -a 256 "$1" 2>/dev/null); then
        d=$(printf '%s' "$h" | cut -c1-12)
        case "$d" in ''|*[!0-9a-f]*) ;; *)
          if [ "${#d}" -eq 12 ]; then
            c="${2%.md}.conflict-$d.md"
            if [ ! -e "$c" ] && [ ! -L "$c" ] && ln "$1" "$c" 2>/dev/null; then
              rm -f "$1"
            elif [ ! -L "$c" ] && [ -f "$c" ] && cmp -s "$1" "$c"; then rm -f "$1"; fi
          fi ;;
        esac
      fi
    else rm -f "$1"; fi
    echo conflict
  else rm -f "$1"; echo link-failed; fi
}
```

`KEEP_CONFLICT` is `yes` for reports and `no` for every other record. An already published
regular copy may be reused only on byte equality. A conflict name collision, invalid hash
or unpublishable conflict preserves the existing copy and incoming temporary evidence.
Symlinks are never accepted as matching copies. A report is written to
`<final>.tmp` with the harness file-write tool in canonical form (C-4); helper output is
written as `python3 -I … > <final>.tmp` and saved only when the helper exited 0. The journal
directories are created with `mkdir -p` on the first save.

**Per boundary** (each numbered item a separate Bash call unless stated; a git command never
shares a Bash call with a write of another step, because a same-command write makes the git
rails deny later reads, `.ai/memory/architecture.md:280-281`):

1. Before the spawn, after any spec 014 packet is built and its `context-packet:` entry
   recorded: `attempt …` → save `attempts/<attempt_id>.json` (REQ-09).
2. On the final response: choose the kind (REQ-53, using `inspect --leaf` when the leaf's
   `atomic-tests` value decides); save the report (REQ-10–REQ-12); `compose` → save
   `messages/<event_id>.json`. Outcomes follow C-6.
3. `red`/`pinned`/`green`: commit exactly `stage_paths` (and any bookkeeping paths the
   repository's tracking policy allows) under `contract-git-flow → ## Commits`
   (`workflows/spec-run.md:352-363`), then append the sha to the leaf's `commits:`.
4. Apply `manual_deltas`, if any, by the manual route.
5. `render --emit json` → save `proposals/<event_id>.<proposal_seq>.json`; when its `files` is
   non-empty, `render --emit patch` → save the `.patch` (both renders may share one call).
6. Non-empty patch: `cd <apply_root> && git apply --check <patch> && git apply <patch>`
   (REQ-21). A failed `--check` → repeat step 5 once against current bytes; a second failure →
   stop.
7. `receipt --event E [--commit SHA] [--manual-applied] [--output-handoff-digest H]` → save
   `receipts/<event_id>.json`. Only now is the boundary accepted (REQ-23); report one line
   (REQ-29); continue with the existing flow (resume the same Implementer, build the Validator
   packet and spawn the Validator, pull request, 4.6 compression, which also satisfies
   `request` operations).

Steps 3 and 4 come before rendering so that the receipt's digests include the Orchestrator's
own git-field writes and the manual deltas.

### C-6 Outcome classes

| Class | Outcomes | Orchestrator action |
|---|---|---|
| no-op | exit 1 `attempt-superseded`; save result `duplicate` | Keep the report; no state change |
| fallback (boundary) | exit 1 `report-form-missing`, `attempt-unknown`, `report-not-canonical`, `unsupported-line-endings`, `invalid-utf8`, `unsupported-content`, `unlisted-changes`, `test-paths-unreported` | Manual route for this boundary |
| fallback (facts) | `inspect` exit 1 (`sufficient: false`) | Read the needed files directly for this decision, as the manual route does; no stop |
| fallback (run) | exit 3 (any code); save result `link-failed`; exit 2 `target-outside-repository` | Manual route for the rest of the run, reported once |
| stop | exit 1 `checkpoint-mismatch`, `worktree-changed`, `block-invalid`, `red-not-established`, `report-form-unexpected`, `report-contains-marker`, `delta-truncated`, `delta-invalid`, `event-exists`, `conflict`, `op-not-allowed`, `transition-not-allowed`, `protected-field`, `target-missing`, `not-applied`, `partial`, `diverged`, `commit-mismatch`, `commit-missing`, `manual-unconfirmed`, `proposal-missing`, `journal-record-invalid`; exit 2 `input-too-large`, `file-missing`, `invalid-arguments`, `unknown-command`; save result `conflict`; a second failed `git apply --check` | REQ-24 stop; added to `rules/contract-orchestration.md → ### Conditions that always stop the run, regardless of class` (or the rule file holding that heading after spec 013, A-55) as "a checkpoint outcome classified stop by `contract-checkpoint-stops → ## Stop classes`" |

The `Checkpoint stop codes:` line lists the exit 1 and exit 2 codes of the stop row. An exit 1
whose `reasons` hold codes of several classes takes the most severe class: stop, then fallback
(run), fallback (boundary), fallback (facts), no-op.

`delta-truncated` follows spec 013's consuming rule first; it stops only when that rule does not
obtain a complete report.

### C-7 Waiting triggers (REQ-02)

While a worker of the current boundary runs, the Orchestrator acts only on: (1) the worker's
final response; (2) the harness reporting the worker finished, failed or unknown without a
final response; (3) a worker message that needs a relay or an answer; (4) an owner message;
(5) a resume. On (2), on the helper route, it runs `reconcile` and follows `await-or-recreate`;
on the manual route it recreates the worker per `workflows/spec-run.md:277-278`; it never infers
success from a missing response.

### C-8 Manual route

Today's procedure, with two additions (the rejection rule before DM-5 application, and the
unreceipted-report rule, both below): `workflows/spec-run.md` Steps 0–8 as delivered before this
spec, including Step 0 reconciliation (`:108-140`), the RED/GREEN commit handoff (`:335-376`),
delta application by the Orchestrator (`:278-282`, `:417-423`) and the structural block check
(`rules/contract-orchestration.md:132-134`). No journal record is written. Structured `delta` blocks
are applied by reading their operations as instructions under DM-5, after spec 013's rejection rule (013 DM-8, "Delta block" rule) has been applied to each received block. A task that switched route
keeps its journal; `reconcile` reports events without receipts, and Step 0 reconciliation
remains the authority for boundaries handled manually. `contract-checkpoint-manual → ## Manual
route` contains this line exactly once:

```text
Unreceipted reports: on the manual route, for every reports/<event_id>.md of an active attempt without receipts/<event_id>.json whose canonical completion predicate does not hold, apply its delta blocks as that boundary's received deltas before any later step of that leaf; never apply them once the predicate holds.
```

### C-9 Changed files

| File | Change |
|---|---|
| `scripts/controller-step.py` (new) | The helper; Python 3.11+ standard library only |
| `scripts/check-controller-step.py` (new) | Acceptance suite (C-11) |
| `rules/contract-checkpoints.md`, `rules/contract-checkpoint-stops.md`, `rules/contract-checkpoint-manual.md`, `rules/contract-delta-operations.md`, `rules/contract-delta-policy.md` (new) | C-1 |
| `rules/contract-orchestration.md` (or the rule files holding these headings after spec 013's split, A-55) | One citation sentence in `## Shared-file discipline`; one bullet in `### Conditions that always stop the run, regardless of class`. Neither addition may raise a spec 013 `rule-size-exceeded` finding (A-55) |
| `workflows/spec-run.md` | `loads:` entries for the five new rules; the nine C-1 anchored lines; in `## Repository mode`, "and the helper is never used" (`workflows/spec-run.md:44`) becomes "and `repo-set.py` is never used"; Step 6 is unchanged because it reuses Step 4's handoffs (`:444-446`); the spawn instructions of 4.2 (GREEN batch) and 4.3 gain REQ-50's final-response composition; the sentence "Re-read the plan and recompute the pending dependency order after each delta" (`workflows/spec-run.md:279-280`) becomes "On the manual route, re-read the plan and recompute the pending dependency order after each delta"; 4.2a's "`target_files:` holds test files only" stays verbatim (a frozen check greps it, `scripts/validate-contracts.sh:1665`) and is followed by "On the helper route the commit takes `stage_paths` from `compose`." Every other sentence existing frozen checks grep stays verbatim |
| `workflows/atomic-execution-finalize.md`, `workflows/atomic-validation-close.md`, `workflows/atomic-validation-propose.md`, `workflows/composite-validation.md` | REQ-36 citation and `loads:` entries for both delta rules |
| `docs/USAGE.md`, `docs/SPEC-RUN-QUICKSTART.md`, `scripts/README.md`, `.ai/context/runbook.md` | REQ-46, REQ-47; script row; command for the suite |
| `.gitignore`, `scripts/setup-new-project.sh` (`GITIGNORE_ENTRIES`, `:177-186`); the entry list at `docs/USAGE.md:303` | REQ-37 |
| `.ai/principles/domain.md`, `.ai/adr/` | REQ-48, REQ-38 |
| `scripts/finalization_archive.py`, `scripts/check-phase-finalize.py` | Preserve and verify the immutable DM-1 subtree during the existing snapshot and archive operation |

### C-10 Contracts exposed to and consumed from other specs

| Spec | Relationship |
|---|---|
| 006 | Consumed: none required. Exposed: `event_id`, `attempt_id` as plain identifiers; a 006 producer maps them to opaque `sha256:` identifiers with its keyed mapping (`scripts/usage_telemetry_adapter.py:20-24`). No 006 record is written here |
| 013 | Consumed: report forms, `delta` fences and rejection rule, DM-7 path bases, `loads:`. Exposed: the checkpoint message is the "full structured result" on the helper route only (013 Terminology row "Full structured result"); under `/spec-run` the four workflows of REQ-36 return `delta` blocks whose lines are DM-4, 013's rejection rule applies first (helper route: `delta-truncated`; manual route: by the Orchestrator before it applies each block by hand under DM-5); outside `/spec-run` there is no consumer. No evidence format is registered: journal files satisfy `text@1` and are referenced as `task:checkpoints/…` with scope `file` |
| 012 | Consumed: offline suite (REQ-39). Exposed: the journal inside the captured task directory records per-leaf order (`seq`, commits) for `/spec-run` runs; `/pipeline` emissions are unchanged |
| 027 | Exposed, without a current consumer: the optional DM-2 `input_handoff_digest` and DM-7 `output_handoff_digest` (REQ-41), the derived-proposal rule (REQ-18) for deltas returned against an older state, and `attempt` numbering per leaf and role. These were offered to the former spec 23 (its DM-6 handoff and E-32, preserved at `42325d2`); spec 027 now owns handoffs, checkpoints and recovery for parallel execution (027 → "Implementation plan", delivery B) and decides whether to adopt, amend or withdraw them (Q-04). A repair Implementer of a composite child under 024 REQ-54 spawned on the helper route is an ordinary further attempt of the leaf; repair boundaries have no receipt. No handoff object is carried |
| 014 | Consumed (spec 014 C-8 row 015 and DM-11): `packet_digest` from the Orchestrator's `context-packet:` notes entry and `task_contract_hash` = `sha256:` + `parts.contract.sha256` of that packet's manifest in `<git-common-dir>/orchestrail-context/packets/` (014 DM-10); `context_receipt` from the worker's `context-receipt:` entry. Adopted as spec 014 C-8 requests: DM-2 holds the packet at dispatch, DM-3 the packet in effect at compose, so a successor packet sent at the RED continuation (014 REQ-42) appears in the `green` message. Packets exist only for Implementers and Validators under `/spec-run`; without one both fields are `null` |
| 017 | Exposed and consumed (017 C-6 row 015): the note-entry parsing rule, canonical JSON and the `worktree_id` definition. Not consumed by 017 (017 C-6, row for 015; 017 A-14): accepted `green` messages and `red`/`pinned` receipts are not offered as fact sources, because REQ-30 forbids passing any Implementer report, checkpoint message, proposal, receipt or journal path to a Validator; the reviewer re-derives test paths, digests and commits from git and its own leaf block. Validator inputs stay `workflows/spec-run.md:378-387` plus 017's reviewer inputs. 015 needs no amendment |
| 016 | Consumed: none; matches 016 C-7 row 015 (OUTPUT lines copied verbatim inside report `Evidence`, no envelope field, no registered 013 evidence format). Report `Evidence:` items referencing 016 artifacts are copied verbatim |
| 018 | Not used: 018 declined DM-2 as its dispatch record (018 C-6, row for 015; 018 A-13), because the attempt record exists only on the helper route and for Implementer and Validator and is written once before the spawn, so it cannot hold a later rejection; 018 keeps per-spawn effort facts in the append-only `## Effort Decisions` section of the task `state.md`. This spec adds no effort field and no schema version for one |
| 019 | Exposed: `checkpoint_save` (C-5), canonical JSON and the note-entry rule, attempt lineage (`supersedes`), `attempt-superseded`, duplicate handling by `event_id`; limits stay 019's. Repair resume is governed by 019's `status` alone: repair boundaries are not checkpoint kinds, so `compose`, `render` and `receipt` are not used for them; `reconcile` may report a repair Implementer's due `green` event as `manual-route` with `none` (DM-9 state row 6: no message, canonical completion predicate holds from the leaf's original commits and a `done` plan row), and its entries for repair attempts are ignored. 019's Orchestrator rewrites a `blocked` plan row as `done` by hand before saving the repair Implementer's attempt record and the spawn (019 REQ-35) and again before the recheck (019 C-5 step 12); DM-5 has no `blocked` → `done` transition for a leaf plan row, and this helper does not perform or verify that write. No change to the helper for ordinary leaves |
| 020 | Exposed: `summary` per-leaf attempt counts (DM-10 `leaves[<leaf_id>].attempts`), which 020 reads as the `attempts` of its overhead report; 020 does not use the event counts |
| 009 | None: the helper does not use `scripts/state-tool.py`; 009's `state_receipts:` field is preserved as an unknown field |

### C-11 Acceptance suite

`python3 -I scripts/check-controller-step.py` builds disposable git repositories in a temporary
directory (tracked and ignored `.ai/` variants, real `state.md`/`plan.md` shapes copied from
`.ai/tasks/completed/task-007-harness-git-rails/`), a scripted spec 013
`rules/contract-reports.md` and synthetic worker reports, runs the helper as a subprocess with
`ORCHESTRAIL_HOME` pointing at a temporary checkout copy, and exits 0 only when every AC case
passes. It reads, never edits, the repository's rules and workflows for the contract cases.

## Non-Functional Requirements

| Id | Attribute | Target or standard | Verification |
|---|---|---|---|
| NFR-01 | Determinism | Byte-identical stdout for identical inputs (REQ-44) | AC-02 |
| NFR-02 | Non-interference | No change to bytes, modes or mtimes of any fixture file, `.git/index`, refs or config (REQ-03) | AC-02 |
| NFR-03 | Portability | Python 3.11+ standard library; Bash, `git`, `ln`, `cmp`, `sha256sum` or `shasum` for the save procedure; no network | AC-16, review of imports |
| NFR-04 | Bounded input | 1,048,576 bytes per report, journal record or patch (REQ-43), matching `rules/contract-run-log.md:456`; packet files are read only for their last three lines (C-2) | AC-16 |
| NFR-05 | Performance | N/A — no owner target exists and none is invented; measured effects belong to spec 012 (REQ-47) | — |
| NFR-06 | Privacy | stderr and summaries carry no file contents; journal files stay in the ignored task directory | AC-05, AC-09, AC-14 |

## Edge Cases & Failure Modes

| Case | Expected behaviour | Requirement |
|---|---|---|
| Worker response contains the run-log REPORT marker | Saved report omits marker lines; a saved report still containing one → `report-contains-marker` | REQ-10 |
| Same report delivered twice | `duplicate`; no new record | REQ-11 |
| Different report for the same event | Conflict file kept; stop | REQ-12 |
| Late report from a recreated worker's predecessor | `attempt-superseded`; no change | REQ-13 |
| Implementer did not pause (RED and GREEN forms in one return) | `report-form-unexpected`; stop | REQ-14, REQ-24 |
| `atomic-tests: failed` at RED | `red-not-established`; existing stop (`rules/contract-orchestration.md:185`) | REQ-14 |
| Worker reports a blocker | Block state contradicts the kind → `checkpoint-mismatch`; stop (already a stop, `rules/contract-orchestration.md:189`) | REQ-14 |
| `n-a` leaf, pre-TDD block | No red event; `green` accepted without receipt | REQ-16 |
| RED test file changed during GREEN without amendment note | `frozen_tests: changed-unrecorded` recorded; no stop; the Validator's existing test-set audit decides (`rules/contract-orchestration.md:92-94`) | REQ-15 |
| So many untracked, non-ignored files that the attempt record would exceed 1,048,576 bytes | `attempt` exits 3 `record-too-large`; manual route for the run | REQ-45, REQ-34 |
| Untracked, non-ignored file present before the attempt and left unchanged | Ignored by REQ-54 (listed in `dispatched.untracked`); never staged | REQ-54 |
| Worker edited a file not in `target_files:` | `compose` exits 1 `unlisted-changes`; the boundary falls back to the manual route, whose staged-diff inspection and `notes:` record apply (`rules/contract-git-flow.md:164-167`) | REQ-54 |
| A planned implementation file in `target_files:` is changed at RED but not named in the RED form's `Tests:` | `test-paths-unreported`; manual route for the boundary | REQ-55 |
| Working files under a clean/smudge filter, `ident`, `text`/`eol` conversion or `working-tree-encoding`, a symbolic link, or CR bytes among `stage_paths` | `unsupported-content`; manual route for the boundary | C-4 |
| RED handled on the manual route, GREEN of the same attempt on the helper route | `expected_parent` is the manual test commit; `test_paths` come from it; `frozen_tests: unknown` | C-4, REQ-15 |
| Leaf integrated and later restacked or its branch deleted, then the run resumes (for example for Step 7) | Its plan row is `reviewed`, so its receipts stay `receipted` without ancestry checks; Step 0 reconciles git state as today | REQ-26 |
| Owner switched the checkout to another branch before a resume | `reconcile` compares receipts with each leaf's recorded branch tip, not `HEAD`; Step 0 reconciles the checkout as today | REQ-26, REQ-27 |
| Helper disabled or unavailable on a resume while the journal holds unreceipted reports | The manual route applies their `delta` blocks before the leaf's next step | REQ-56 |
| Fix-task leaf of Step 6 on a shared fix branch | Same route and boundaries as a Step 4 leaf; `expected_parent` is the branch tip at its attempt | REQ-53, C-4 |
| Redelivered report transcribed with different bytes | `conflict`; stop (safe, never a silent second application) | REQ-12 |
| `target_files:` seeded from Scope lists files not yet changed at RED | Not dirty → not in `test_paths`/`stage_paths` | REQ-17 |
| RED needed a collection-only stub recorded in `target_files:` (`workflows/atomic-execution-tests.md:154-158`) | Staged with the tests when the RED form's `Tests:` names it; otherwise `test-paths-unreported` and the manual route commits it as today | REQ-17, REQ-55 |
| RED test amended during GREEN with a `tdd: test amended — ` note | Dirty → in `changed_paths` and staged with the implementation; `frozen_tests: amended` | REQ-15, REQ-17 |
| Implementation deletes a file | Staged by `git add <path>`; commit rule expects status `D` and digest `null` | REQ-17, REQ-22 |
| `WORK_DIR` is a subdirectory of the repository | `stage_paths` relative to `WORK_DIR`; commit rule prefixes them with `--show-prefix` | REQ-22 |
| Tracked `.ai/` bookkeeping included in a commit | Allowed as `bookkeeping_paths`; patches applied after the commit leave tracked bookkeeping dirty, as the Orchestrator's own git-field writes already do; Step 0 item 3 handles it on resume | REQ-22, REQ-25 |
| Resume with tracked uncommitted implementation files | Step 0 item 3 stops as today; its report names `reconcile`'s next actions | REQ-25 |
| Interruption while applying manual deltas | State `committed`, next action `manual-then-render`; the manual route checks each target before changing it | REQ-20, REQ-26 |
| Boundary handled by the manual route, helper available on a later resume | `manual-route` state; `none` when canonical completion holds | REQ-26 |
| Successor spec 014 packet at the RED continuation | `green` message carries the successor's digests; the attempt record keeps the dispatch packet | REQ-51 |
| Successor packet could not be built (`context-packet: implementer successor none — <code>`) | `green` message has `packet_digest` and `task_contract_hash` `null`; no stop | REQ-51 |
| Packet file present but its manifest is missing or malformed | Both packet fields `null`; no stop | REQ-51 |
| Worker response with CRLF endings or two trailing newlines | Saved in canonical form; a non-canonical file → `report-not-canonical` fallback | REQ-10 |
| Orchestrator wrote git fields after compose | Proposal `derived: true`; applies normally | REQ-18 |
| Human edited the same plan cell | `conflict`; stop | REQ-04, REQ-24 |
| Worker proposes a write to another leaf's block or to `commits:` | `protected-field`; stop | REQ-19 |
| Free-text delta | `manual_deltas`; manual application after the commit, before `render`; receipt needs `--manual-applied` | REQ-20, REQ-22 |
| `delta` block truncated or with `…` line | Spec 013 consuming rule, else `delta-truncated` stop | REQ-24 |
| CRLF or non-UTF-8 target | Fallback for this boundary | C-6 |
| Multi-repository run (`--repo`, project root not a git repository) | No probe, no helper call; manual route for the whole run | REQ-52, REQ-08 |
| Task directory outside the repository in a single-repository run (leaf `working_dir:` names another repository) | Exit 2 `target-outside-repository` at `attempt`; manual route for the run | C-2, REQ-08 |
| Crash between patch and receipt | `applied-unreceipted` → `receipt` | REQ-26 |
| Crash between two files of one patch | `partially-applied` → render remainder | REQ-26 |
| Crash after the test commit, before `commits:` and receipt | `commit-found` → record commit, no second commit | REQ-27 |
| Branch reset by a human after a receipt | `receipt-contradicted`; stop | REQ-26 |
| Worker gone without a response | `dispatched` → recreate as a new attempt; never success | C-7, REQ-26 |
| `git apply --check` fails twice | Stop | C-5 |
| Filesystem without hard links | `link-failed` → manual route for the run | C-5, C-6 |
| Python < 3.11, git missing, spec 013 report-field lines missing | Exit 3 → manual route | REQ-34, REQ-45 |
| `ORCHESTRAIL_HOME` unset or empty | No probe; manual route for the run | REQ-34 |
| `ORCHESTRAIL_CONTROLLER_STEP=off` | Manual route; no journal writes | REQ-33 |
| Oversized report or record | Exit 2 `input-too-large`; Orchestrator stops at that boundary | REQ-43 |
| Task archived by `/finalization` | The journal moves with the task directory and is part of its recovery snapshot (DM-1) | REQ-05 |
| The orchestration-rule additions would push the rule holding the section over spec 013's 700-word limit | Delivery stops before that edit and returns to the owning specification through `/spec-sync` (spec 013's rule for word-limited rules) | REQ-49, A-55 |
| Two Orchestrators on one task | Not supported; write-once saves surface `conflict`/`event-exists`, which stop; no lock | Out of Scope |
| `--dry-run` | No journal write; `inspect` may run | REQ-42 |
| Empty `delta` block | `manual_deltas` with `delta-empty`; nothing to apply | REQ-20 |
| Composite leaf whose parent is unknown | Composite operations target no own composite: `rejected` (`protected-field`) | REQ-19 |
| Unknown plan dependency or cycle | `inspect` obstacle; existing `/execution-execute` stop semantics unchanged | REQ-06 |
| Concurrency inside one run | Not applicable: one Orchestrator applies sequentially (`rules/contract-orchestration.md:11-15`) | — |
| Authorization | Not applicable beyond git rails: the helper runs read-only git outside the Bash hook; mutations stay Orchestrator Bash calls under the hook | REQ-03, REQ-21 |

## Acceptance Criteria

All criteria are checked by `python3 -I scripts/check-controller-step.py` (C-11) unless stated.
Each is written first and observed failing before implementation (G6).

- **AC-01** (REQ-01, REQ-09, REQ-10, REQ-11, REQ-16, REQ-23, REQ-50) — Given a fixture task
  whose leaves have `target_files:` seeded from Scope (planned implementation paths present but
  unchanged at RED): an ordinary leaf (red → green → review), a characterization leaf (pinned →
  green → review), an `n-a` leaf and a pre-TDD leaf (green → review each), with worker
  responses shaped as REQ-50 requires (GREEN responses: GREEN form, finalize text, `delta`
  blocks; validation responses: Check form, Completion form, `delta` blocks), When the suite
  drives `attempt`, report saving, `compose`, scripted commits of `stage_paths`, `render`, patch
  application and `receipt` for every boundary and then re-saves every report a second time,
  Then every `red`/`pinned` message's `stage_paths` lists only the test files written, every
  `compose` exits 0, and `messages/` contains exactly the
  ten expected event files, no `red` or `pinned` event exists for the `n-a` and pre-TDD leaves,
  receipt `seq` values per leaf are increasing in the order test boundary < `green` < `review`,
  every message has all DM-3 keys, and the repeated saves report `duplicate` and add no file.
- **AC-02** (REQ-03, REQ-06, REQ-44) — Given the AC-01 fixture at any point, When each
  subcommand runs twice with identical inputs, Then the two stdouts are byte-identical, every
  fixture file (including `.git/index`, refs and config) keeps its bytes, mode and mtime, a
  recording `PATH` shows only `git` executed; and given `plan.md` made unreadable, `inspect`
  exits 1 with the `plan` read `error` and every other read `ok`.
- **AC-03** (REQ-04, REQ-18, REQ-19) — Given messages whose operations meet, in turn, a changed
  `Status` cell, another leaf's block, a disallowed transition, a git field, an operation not in
  DM-5 and a message journal record with a corrupted `payload_digest`, When `render` runs, Then
  it exits 1 with `conflict`, `protected-field`, `transition-not-allowed`, `protected-field`,
  `op-not-allowed` and `journal-record-invalid` respectively and every file is unchanged; given
  a valid message, the applied patch changes only the targeted lines (every other byte equal);
  given the same message rendered again after application, every operation is
  `already-applied` and the patch is empty; given the state digest changed by an unrelated
  `commits:` edit, the proposal has `derived: true` and a different `proposal_id`; given a
  `review` message of a composite's last child carrying `block-field integration-validation
  in-progress → complete` followed by `plan-status` composite `done → reviewed`, both are
  `apply`, and the D8 sequence `integration-validation complete → not-started` with composite
  `reviewed → in-progress` is also `apply`; given an operation with `from` equal to `to` and to
  the current value, it is `already-applied` and contributes no file change, including a
  `review` `block-field` composite `blocker` `none → none` and a `green` `plan-status` composite
  `reviewed → reviewed`.
- **AC-04** (REQ-05, REQ-20, REQ-25, REQ-26, REQ-27) — Given the `green` boundary of a composite child,
  handled by a recreated Implementer (attempt 2) after attempt 1's `red` receipt, whose message
  carries a `plan-status` and a `block-field` operation (two target files) and one
  free-text `delta` block, interrupted after each of: attempt saved, report saved, message saved,
  implementation commit created, commit appended to `commits:`, proposal saved, `plan.md` alone
  patched, both files patched, receipt saved, When `reconcile` runs, Then the states are
  `dispatched` (`event_id` `null`, `expected` `green` because a `red` receipt exists),
  `reported`, `received`, `commit-found`, `committed` (next action `manual-then-render`),
  `proposed`, `partially-applied`, `applied-unreceipted` and `receipted`; given a `red` event
  interrupted after its commit was appended to `commits:` and before `render`, the state is
  `committed` with `render-and-apply`, and following it yields a proposal with empty `files`
  and a receipt; following each
  `next_action` to the end (manual deltas applied by a scripted step) yields exactly one
  implementation commit and final `state.md`/`plan.md` bytes identical to the uninterrupted
  run; given the later `review` receipt of the same leaf, the `green` event stays `receipted`;
  given a receipt whose commit was reset away from the leaf branch, the state is
  `receipt-contradicted`; given `HEAD` checked out on another branch while the leaf branch is
  intact, every receipted event stays `receipted`; given a `reviewed` leaf whose branch was
  deleted and whose commits were replayed under new shas, its events stay `receipted`; given no journal, the output is the DM-9
  absent document.
- **AC-05** (REQ-07, REQ-33, REQ-46, REQ-47) — Given the completed AC-01 journal, When `summary`
  runs, Then every DM-10 count equals the count of the corresponding records and the output has
  no key containing `token`, `cost`, `duration`, `request`, `tool` or `saving`; and the delivered
  `docs/USAGE.md` and `docs/SPEC-RUN-QUICKSTART.md` each name `ORCHESTRAIL_CONTROLLER_STEP=off`,
  the journal path and the resume command, and `docs/USAGE.md` and the ADR of REQ-38 each state
  that no saving has been measured and that comparisons belong to spec 012.
- **AC-06** (REQ-02, REQ-08, REQ-23, REQ-24, REQ-25, REQ-28, REQ-29, REQ-30, REQ-33, REQ-34,
  REQ-42, REQ-49, REQ-50, REQ-52, REQ-53, REQ-56) — Given the delivered repository, When the suite reads `workflows/spec-run.md`,
  the five C-1 rules and
  `rules/contract-orchestration.md` (or the rule files holding its two edited headings after
  spec 013, A-55), Then each C-1 anchored line occurs exactly once in its named file, each C-1
  rule has exactly its one C-1 section, `rules/contract-checkpoints.md` has one `sh
  checkpoint-save` block, `spec-run.md` declares all five rules in `loads:`,
  `rules/contract-checkpoint-manual.md` contains the C-8 `Unreceipted reports:` line, and `spec-run.md`
  contains "On the manual route, re-read the plan and recompute the pending dependency order
  after each delta" in place of the unqualified sentence, `## Shared-file discipline` contains
  the C-1 citation sentence naming `contract-checkpoints`, `contract-delta-operations` and
  `contract-delta-policy`, and
  `### Conditions that always stop the run, regardless of class` contains the C-6 bullet; removing or altering any
  one of these lines in a temporary copy makes the suite fail.
- **AC-07** (REQ-09, REQ-13) — Given two `attempt` records for one leaf and role, When `compose`
  runs for the first, Then it exits 1 with `attempt-superseded` as its only reason (no-op
  class), also when that report's checkpoint kind contradicts the current leaf block; the second
  record has `attempt: 2` and `supersedes` naming the first.
- **AC-08** (REQ-10, REQ-11, REQ-12) — Given the save procedure extracted from
  `rules/contract-checkpoints.md`, When it saves a report to a free name, to a name with equal
  bytes, and to a name with different bytes, Then it prints `saved`, `duplicate` and `conflict`,
  and the conflict file is named with the first 12 hex digits of the new report's digest; with
  `ln` replaced by a failing stub it prints `link-failed`.
- **AC-09** (REQ-10, REQ-14, REQ-15, REQ-17, REQ-54, REQ-55) — Given the block-state column
  of each C-4 consistency row violated in turn with matching forms, `compose` exits 1 with
  `checkpoint-mismatch` (or `red-not-established` for `failed`); given the forms column violated
  in turn with a matching block, it exits 1 with `report-form-unexpected`, and with no form,
  `report-form-missing`; given a pre-TDD block with a RED form `Mode: not applicable — pre-TDD
  task` before the GREEN form, the `green` message is composed;
  given a RED test changed without, then with, a new `tdd: test amended — ` note, `frozen_tests`
  is `changed-unrecorded`, then `amended`, and the amended test path is in `changed_paths` and
  `stage_paths`; given an extra modified source file outside `target_files:`, `compose` exits 1
  with `unlisted-changes` naming it; given an untracked scratch file that existed unchanged
  when `attempt` ran, `compose` succeeds, and given the same file changed after `attempt`, it
  exits 1 with `unlisted-changes`; given a RED whose dirty `target_files:` include a path the
  `Tests:` items do not name, it exits 1 with `test-paths-unreported`; given a stage path with a
  `filter` attribute, a symbolic link or a CR byte, it exits 1 with `unsupported-content`; given
  a `target_files:` entry deleted during GREEN, the path is in `stage_paths` and its
  `changed_paths` entry has `sha256: null`; in every failing case of this criterion stderr
  contains no line of the fixture report bodies; given a `green` report without a RED
  receipt but with a recorded `test:` commit, `frozen_tests` is `unknown` and `test_paths` are
  that commit's paths; given a report with CRLF endings, `compose` exits 1 with
  `report-not-canonical`; given the amendment recorded as a continuation line under `notes:`,
  and separately as a `; `-joined entry on the `notes:` line, `frozen_tests` is `amended` in both.
- **AC-10** (REQ-20, REQ-36) — Given a report with one structured and one free-text `delta`
  block, `compose` puts the second into `manual_deltas` with `delta-unstructured`; and the four
  workflows of REQ-36 (`atomic-execution-finalize`, `atomic-validation-close`,
  `atomic-validation-propose`, `composite-validation`) each cite
  `` `contract-delta-operations → ## Delta operations` `` and declare it and
  `rules/contract-delta-policy.md` in `loads:`.
- **AC-11** (REQ-20, REQ-21, REQ-22) — Given a rendered patch, When the suite runs `git apply --check` and
  `git apply` from `apply_root` against an ignored untracked `.ai/` and against a tracked one,
  Then both succeed and `receipt` prints a receipt; given one target edited after application,
  `receipt` exits 1 with `diverged`; given nothing applied, `not-applied`; given one of two
  files applied, `partial`; given a commit containing an extra path outside the task directory
  and `AI_DIR`, `commit-mismatch`; given a commit that also contains the tracked task
  `state.md`, a receipt listing it in `bookkeeping_paths`; given `WORK_DIR` a subdirectory of
  the repository, a commit of the `stage_paths` passes; given a deletion, the commit passes with
  status `D`; given a RED committed on the manual route (test commit in `commits:`, no `red`
receipt) and a helper-route `green` of the same attempt, the `feat:` commit on that test commit
passes and the receipt is printed; given a `green` event without `--commit`, `commit-missing`; given manual deltas
  and no `--manual-applied`, `manual-unconfirmed`.
- **AC-12** (REQ-31, REQ-35, REQ-39) — Given the delivered tree, When `bash
  scripts/validate-contracts.sh` and `python3 -I tests/golden-runs.py` (offline) run, Then both
  finish with zero failures; `tests/fixtures/validator-runtime/oracle.py` passes with no new
  `inventory-amendment.json` entry; `scripts/log-step.sh contract` prints the same bytes as at
  the parent revision. An exact byte comparison preserves the validator, every test
  expression, the inventory and all expectations. Under `tests/`, only three existing
  workflow dependency digests, four existing setup dependency digests and their single
  manifest seal are refreshed to bind the required source bytes.
- **AC-13** (REQ-32, REQ-49) — Given the delivered rules, `version` prints exactly the C-1
  document and each registry equals its anchored line split by the C-1 rule; given a temporary copy with one anchored value changed, the suite fails naming that
  line; spec 013's `measure-context.sh check` reports no `rule-size-exceeded` for any of the
  five new rules, and all five declare `load: on-demand`.
- **AC-14** (REQ-37, REQ-38, REQ-40, REQ-48) — Given the delivered tree, `.gitignore` contains
  `/.ai/tasks/*/*/checkpoints/` and `git check-ignore` matches a file in a fixture task's
  journal; `GITIGNORE_ENTRIES` in `scripts/setup-new-project.sh` and the entry list in
  `docs/USAGE.md` contain `.ai/tasks/*/*/checkpoints/`; `.ai/adr/index.md` lists an Accepted ADR that names the journal, the message, the
  delta operations and the REQ-24 stop, and names AUD-08-045 and AUD-08-046 each as declined
  with a reason; `.ai/principles/domain.md` defines the six REQ-48 terms, including
  "Checkpoint receipt" as a term distinct from spec 014's "Context receipt".
- **AC-15** (REQ-41) — Given `attempt --input-handoff-digest H1` and `receipt
  --output-handoff-digest H2`, the attempt record, message and receipt carry `H1`/`H1`/`H2`;
  given neither option, all three fields are `null`; and no attempt record, message or receipt
  contains a key other than those DM-2, DM-3 and DM-7 define.
- **AC-16** (REQ-43, REQ-45) — Given a 1,048,577-byte report, `compose` exits 2 with
  `input-too-large`; given `PATH` without `git`, `version` exits 3 with `git-unavailable`; given
  spec 013's four `Report fields — <Form>:` lines removed from the temporary checkout, `compose` exits 3 with
  `report-contract-unavailable`; given the helper module loaded by path with `importlib` (the
  only in-process seam) and its version-check function `require_python((3, 10, 0))` called, it
  raises the `python-unsupported` exit (status 3) while `(3, 11, 0)` passes; given enough
  untracked, non-ignored files with long names that the attempt record would exceed 1,048,576
  bytes, `attempt` exits 3 with `record-too-large` and prints nothing on stdout.
- **AC-17** (REQ-06, REQ-28) — Given a plan with a composite, its children, a `—` dependency, an
  unknown dependency and a cycle, `inspect` reports `dependencies_satisfied` per
  `workflows/execution-execute.md:36-37`, `type: leaf` for rows without the column, and the obstacles
  `dependency-unknown` and `dependency-cycle`; with `--leaf` and a checked-out branch differing
  from `branch:`, `branch-mismatch` is listed; given `plan.md` unreadable, `plan` has
  `error_code: unreadable` and `sufficient` is `false`.
- **AC-18** (REQ-08, REQ-26) — Given a task whose `red` boundary was handled on the manual
  route (report saved, `compose` exited 1 `report-form-missing`, test commit recorded in
  `commits:`, `atomic-tests: red`) and whose `green` boundary has an attempt record only,
  When `reconcile` runs, Then the `red` event is `manual-route` with `next_action: none` and the
  next entry is `dispatched` with `expected: green`; given the same without the test commit,
  `manual-route` with `next_action: manual` (row 6, `compose` would exit with
  `report-form-missing`).
- **AC-19** (REQ-51) — Given a leaf whose notes hold `context-packet: implementer sha256:P1` and
  then `context-packet: implementer successor sha256:P2 — source-changed` with packet files P1
  and P2 in the store, When `attempt` runs before the second entry and `compose` builds the
  `green` message after it, Then the attempt record carries P1 and P1's contract hash and the
  message carries P2 and P2's `sha256:` + `parts.contract.sha256`; given `context-packet:
  implementer none — disabled`, both fields are `null`; given `context-packet: implementer
  successor none — unavailable` as the latest entry, the `green` message's fields are `null`;
  given an entry whose packet file is absent, or present without a parseable DM-4 manifest,
  both fields are `null`.
- **AC-20** (REQ-52, REQ-08) — Given a multi-repository fixture (a project root that is not a
  git repository, holding `.ai/` with a task directory, and one declared child repository), When
  the suite runs `attempt --work <root>/<repository> --task <root task directory>`, Then it exits
  2 with `target-outside-repository`, writes nothing and prints nothing on stdout; and given the
  delivered `workflows/spec-run.md`, its `Checkpoint route:` line names the single-repository
  condition and the multi-repository manual route.
- **AC-21** (REQ-53) — Given the delivered `rules/contract-checkpoints.md`, When the
  suite reads `## Helper route`, Then it contains the kind-selection rule naming `review`,
  `green`, `pinned`, `red` and `inspect --leaf`; and given a fixture leaf block with each of
  `atomic-tests: red`, `pinned`, `failed`, `not-started`, `green`, `n-a` and no field, `inspect
  --leaf` reports that value (`null` for no field), and `compose` with the kind REQ-53 derives
  from it accepts the matching fixture report for `red`, `pinned`, `n-a` and no field, and
  rejects `failed` with `red-not-established`, `not-started` (blocker return with a RED form)
  with `reasons` holding `checkpoint-mismatch`, and `green` (RED and GREEN forms in one return)
  with `reasons` holding both `checkpoint-mismatch` and `report-form-unexpected`; given the
  `not-started` block with no form at all, `reasons` holds `checkpoint-mismatch` and
  `report-form-missing` and the outcome class is stop.
- **AC-22** (REQ-56, REQ-26) — Given the delivered `rules/contract-checkpoint-manual.md`, its
  `Unreceipted reports:` line names the canonical completion predicate condition; and given a
  journal whose `green` report has no message and no receipt because `compose` fell back with
  `unlisted-changes`, When `reconcile` runs with the leaf's plan row still `in-progress`, Then
  the event is `manual-route` with `next_action: manual`; and after a scripted manual
  application (plan row `done`, implementation commit in `commits:`), followed by a later
  `review` fallback of the same leaf, `reconcile` reports the `green` event `manual-route` with
  `none`, so the rule selects it for no second application.

## Traceability

| Requirement | Acceptance criteria |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-06 |
| REQ-03 | AC-02 |
| REQ-04 | AC-03 |
| REQ-05 | AC-04 |
| REQ-06 | AC-02, AC-17 |
| REQ-07 | AC-05 |
| REQ-08 | AC-06, AC-18, AC-20 |
| REQ-09 | AC-01, AC-07 |
| REQ-10 | AC-01, AC-08, AC-09 |
| REQ-11 | AC-01, AC-08 |
| REQ-12 | AC-08 |
| REQ-13 | AC-07 |
| REQ-14 | AC-09 |
| REQ-15 | AC-09 |
| REQ-16 | AC-01 |
| REQ-17 | AC-09 |
| REQ-18 | AC-03 |
| REQ-19 | AC-03 |
| REQ-20 | AC-04, AC-10, AC-11 |
| REQ-21 | AC-11 |
| REQ-22 | AC-11 |
| REQ-23 | AC-01, AC-06 |
| REQ-24 | AC-06 |
| REQ-25 | AC-04, AC-06 |
| REQ-26 | AC-04, AC-18, AC-22 |
| REQ-27 | AC-04 |
| REQ-28 | AC-06, AC-17 |
| REQ-29 | AC-06 |
| REQ-30 | AC-06 |
| REQ-31 | AC-12 |
| REQ-32 | AC-13 |
| REQ-33 | AC-05, AC-06 |
| REQ-34 | AC-06 |
| REQ-35 | AC-12 |
| REQ-36 | AC-10 |
| REQ-37 | AC-14 |
| REQ-38 | AC-14 |
| REQ-39 | AC-12 |
| REQ-40 | AC-14 |
| REQ-41 | AC-15 |
| REQ-42 | AC-06 |
| REQ-43 | AC-16 |
| REQ-44 | AC-02 |
| REQ-45 | AC-16 |
| REQ-46 | AC-05 |
| REQ-47 | AC-05 |
| REQ-48 | AC-14 |
| REQ-49 | AC-06, AC-13 |
| REQ-50 | AC-01, AC-06 |
| REQ-51 | AC-19 |
| REQ-52 | AC-06, AC-20 |
| REQ-53 | AC-06, AC-21 |
| REQ-54 | AC-09 |
| REQ-55 | AC-09 |
| REQ-56 | AC-06, AC-22 |

Shared gates: G1 — REQ-07, REQ-31, C-10 (006); G2 — REQ-47; G3 — REQ-14–REQ-16, REQ-23, REQ-30, REQ-54, REQ-55,
REQ-35; G4 — REQ-08, REQ-16, REQ-33, REQ-34, REQ-52; G5 — REQ-03, REQ-05, REQ-19; G6 — AC-01–AC-22,
REQ-35, REQ-39; G7 — REQ-33, REQ-46, C-8; G8 — REQ-47, NFR-05.

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| The Orchestrator model skips or reorders C-5 steps | Unverified acceptance | Medium | REQ-23 gate, `reconcile` on resume, contract checks (AC-06) |
| More tool calls per boundary than today | Overhead may rise | Medium | No saving claimed (REQ-47); spec 012 measures |
| Spec 013's delivered forms differ from its spec text | `compose` falls back | Medium | Forms read from the delivered anchored lines at run time; fallback is the manual route |
| `git apply` behaviour differs across git versions | Patch rejected | Low | AC-11 on the installed git; failure is a stop, never a silent change |
| Frozen validator checks grep sentences in edited workflows | Validator failures | Medium | REQ-35, AC-12; additive edits only |
| Journals grow without cleanup | Disk use | Low | Small text files; deletion only with the task directory |
| A second Orchestrator on the same task | Interleaved records | Low | Write-once saves surface conflicts as stops; documented as unsupported |
| The Orchestrator transcribes a worker response with the file-write tool | Output tokens per boundary; a redelivered response transcribed with other bytes stops as a conflict | Medium | Canonical form normalizes line endings and the trailing newline (C-4); a conflict is a declared stop, never a second application; no saving is claimed (REQ-47) |
| A rule of C-1 exceeds spec 013's 700-word limit | Delivery stops (REQ-49) | Low | Five single-section files sized from this spec's text (the largest, `contract-checkpoints`, is about 630 words here); rules restate no rationale (P6) |
| New fallback codes (`unlisted-changes`, `test-paths-unreported`, `unsupported-content`) fire often in real repositories | More boundaries take the manual route | Medium | Each is a per-boundary fallback to today's procedure, never a stop; `summary` and the journal show which boundaries were receipted |

## Assumptions

- A-01 | Language and identifiers | Resolved: English refinement in place; REQ-01–REQ-08 and AC-01–AC-05 keep their ids and subjects; remainders split into new ids | Source: `/spec-draft` Step 5 id rule; owner authorization | Reversible: yes
- A-02 | File names | Superseded by A-52 (2026-12-02) | Resolved: today's names in text; 011's map at implementation; new rules named `contract-checkpoints` and `contract-delta-operations`, `load: on-demand` | Source: `.ai/specs/README.md` → "Dependency order" (09 precedes 012 precedes 015); spec 011 DM-10, DM-11 and Notes → Files and sections created after this spec | Reversible: yes
- A-03 | Helper language and name | Resolved: one Python 3.11+ standard-library file `scripts/controller-step.py`, run with `python3 -I` without a Bash launcher; the previous `.sh` name becomes `.py`. Consequence: the single file uses only syntax older Python 3 interpreters parse and imports any 3.11-only module after the check, so that REQ-45's version check, not a syntax error, decides; there is no separate engine module, and the suite's in-process seam (AC-16) loads the file with `sys.dont_write_bytecode = True`, so no `__pycache__` is written | Source: ADR-0021 Decision 3 (`scripts/`); delivered precedents that check the version before any 3.11-only import (`scripts/state-tool.py:78-84`, `scripts/golden-eval.py:254-263`); spec 011 Scope item 3 (standard-library Python 3.11+ engine precedent) | Reversible: yes
- A-04 | Who writes the journal | Resolved: the Orchestrator through Bash redirection and the save procedure; the helper writes nothing | Source: previous revision §2 helper row and AC-02 ("files unchanged") | Reversible: yes
- A-05 | Journal location | Resolved: `<task>/checkpoints/`, ignored in this repository and in the consumer entries of project setup | Source: previous revision §6 ("durable in the task's local data"); spec 009 REQ-26 ignore precedent | Reversible: yes
- A-06 | Who builds the message | Resolved: the helper, run by the Orchestrator, from the worker's spec 013 report and observed facts; worker rights unchanged | Source: previous revision §2 ("new messages do not extend worker rights"); spec 013 Terminology "Full structured result" | Reversible: yes
- A-07 | Event identity | Resolved: deterministic readable `event_id` from attempt and kind; attempts numbered per leaf and role | Source: previous revision §4 (`event_id` stable across redelivery); best practice | Reversible: yes
- A-08 | Acceptance-criterion identity | Resolved: verbatim report items plus `description_sha256` | Source: `templates/subtask-description.md:32-37` (no ids) | Reversible: yes
- A-09 | Checkpoint kinds | Resolved: `red`, `pinned`, `green`, `review`; `close` folded into `review` | Source: `workflows/spec-run.md:386-387` (one Validator return covers check to close) | Reversible: yes
- A-10 | Delta operation set | Resolved: five operations; architecture, D8, children, Fix-Tasks and memory entries stay free text | Source: `rules/contract-orchestration.md:112-117`; smallest reversible set | Reversible: yes
- A-11 | Application tool | Resolved: `git apply --check` then `git apply` from the top level | Source: previous revision §6 step 6 (existing tool with expected-source check); local experiment with git 2.53.0 confirmed application to ignored untracked files | Reversible: yes
- A-12 | Staleness | Resolved: operation-level preconditions decide; file-digest change alone yields a derived proposal | Source: previous revision §6; former spec 23 E-32 at `42325d2` (derived proposal when a delta was composed against an older state) | Reversible: yes
- A-13 | New stop | Resolved: one declared stop class (C-6) added to the orchestration stop list | Source: P5 (`.ai/principles/architecture.md:40-45`); previous revision §6 steps 2–3 | Reversible: yes
- A-14 | Telemetry | Resolved: no run-log change, no spec 006 producer, counts from the journal only | Source: `rules/contract-run-log.md:585-586`; `scripts/usage_telemetry_adapter.py:209-214`; P9 | Reversible: yes
- A-15 | Spec 23 handoffs | Superseded by A-53 (2026-12-02) | Resolved: digests only | Source: former spec 23 DM-6 Handoff, REQ-22 (at `42325d2`) | Reversible: yes
- A-16 | Evidence format | Resolved: none registered; `text@1` suffices | Source: 013 DM-7 (neither spec 015 nor spec 016 registers a format) | Reversible: yes
- A-17 | Input bound | Resolved: 1,048,576 bytes | Source: `rules/contract-run-log.md:456` | Reversible: yes
- A-18 | Timeouts | Resolved: none of its own; harness command timeout applies; the helper is safe to rerun | Source: ADR-0020 (timeouts are watchdogs, not budgets) | Reversible: yes
- A-19 | Disable switch | Resolved: `ORCHESTRAIL_CONTROLLER_STEP=off`; any value other than unset, empty or `on` disables (spec 014 REQ-32 rule); only the Orchestrator reads it | Source: `ORCHESTRAIL_*` variable convention (`.ai/principles/coding.md:85-86`) | Reversible: yes
- A-20 | Test placement | Resolved: standalone `scripts/check-controller-step.py` | Source: ADR-0019 Decision 3 (`.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-77`) | Reversible: yes
- A-21 | Spec 009 | Resolved: not used; its grammar cited as the parsing definition | Source: ADR-0021 Decision 1 consequences; gate G5 | Reversible: yes
- A-22 | Spec 014 fields | Resolved: read from the notes entries and packet manifest, never passed by hand; nullable | Source: spec 014 C-8 row 015 ("015's checkpoint message carries them"), DM-11, REQ-42 (successor) | Reversible: yes
- A-23 | Validator inputs | Resolved: unchanged until 017 | Source: `workflows/spec-run.md:378-387`; previous revision §8 | Reversible: yes
- A-24 | Other orchestrators | Resolved: unchanged | Source: spec 012 Q-05 (separate run-log change recommended) | Reversible: yes
- A-25 | Gates | Resolved: G1–G8 | Source: `.ai/specs/README.md` → "Shared acceptance gates"; previous revision §10 | Reversible: no
- A-26 | Line endings | Resolved: LF targets only; CR → fallback | Source: `.ai/specs/completed/009-state-tool.md` grammar ("Line endings are LF") | Reversible: yes
- A-27 | Waiting | Resolved: trigger list without a numeric polling interval | Source: previous revision §8; no owner target | Reversible: yes
- A-28 | Unlisted changes | Superseded by A-61 (2026-12-02) | Resolved: reported, not staged, no stop | Source: `workflows/spec-run.md:352-354` (exact paths only); P5 (no undeclared new stop) | Reversible: yes
- A-29 | Frozen tests | Resolved: recorded, no stop | Source: `rules/contract-orchestration.md:92-94` (Validator audits the test set) | Reversible: yes
- A-30 | Write-once mechanism | Resolved: hard link with `cmp` comparison | Source: best practice (atomic create without overwrite) | Reversible: yes
- A-31 | Duplicate definition | Resolved: identical report bytes | Source: previous revision §6 step 2 | Reversible: yes
- A-32 | Ordering field | Resolved: `seq` from record count; no timestamps | Source: P9 (no model-written time) | Reversible: yes
- A-33 | Plan cell rewrite | Resolved: width-preserving padding | Source: `rules/contract-state-files.md:195-204` table shape; best practice | Reversible: yes
- A-34 | Spec 010 audit proposals | Resolved: REQ-40 (the concrete findings: A-56) | Source: spec 010 REQ-02 (owner `13`, this spec's number at audit time); spec 013 precedent (013 Scope item 9) | Reversible: yes
- A-35 | Golden regression | Resolved: REQ-39 | Source: spec 013 REQ-26 and spec 014 REQ-48 precedents; `.ai/specs/README.md` → "Dependency order" (012 prerequisite) | Reversible: yes
- A-36 | Dry run | Resolved: no journal write | Source: `workflows/spec-run.md:14-15` | Reversible: yes
- A-37 | Forms per kind | Resolved: C-4 table; no form → fallback | Source: 013 DM-8 "Report forms"; `workflows/spec-run.md:338-351`, `:386-387` | Reversible: yes
- A-38 | Repository identity | Resolved: path digests of git common dir and top level | Source: previous revision §4 (`repository_id`, `worktree_id`) | Reversible: yes
- A-39 | Staging path form | Resolved: plain paths relative to `WORK_DIR` | Source: `workflows/spec-run.md:352-354` | Reversible: yes
- A-40 | Task outside repository | Resolved: exit 2, manual route | Source: `rules/contract-git-flow.md:22` (`WORK_DIR` is a git repository); `rules/contract-git-flow.md:332-337` (a knowledge base outside every repository exists only in multi-repository runs); smallest choice | Reversible: yes
- A-41 | Test-path source at RED | Resolved: dirty `target_files:` entries, not all entries | Source: `workflows/discovery-decompose.md:176` (seeded from Scope); `workflows/atomic-execution-tests.md:210`, `:225` (appended) | Reversible: yes
- A-42 | Final response shape | Resolved: every report form of the batch in step order, then every `delta` block (REQ-50) | Source: 013 DM-8, delta paragraph (finalize deltas outside the forms); `workflows/spec-run.md:338-351`, `:386-387` | Reversible: yes
- A-43 | Manual deltas | Resolved: applied after the commit and before `render`, confirmed by `--manual-applied` | Source: previous revision §7 (no step may be lost on resume); smallest change keeping one receipt | Reversible: yes
- A-44 | Resume gate | Resolved: Step 0 item 3's clean-tree stop is kept; `reconcile` runs read-only first and its next actions go into the stop report | Source: `workflows/spec-run.md:119-126`; P5 (no new silent exception) | Reversible: yes
- A-45 | `AI_DIR` | Resolved: `WORK_DIR/.ai` | Source: `rules/bootstrap-atomic-execution.md:18-19` | Reversible: yes
- A-46 | Tracked bookkeeping in commits | Resolved: allowed in the commit rule as `bookkeeping_paths`; commit policy unchanged | Source: `rules/contract-git-flow.md:158-167` | Reversible: yes
- A-47 | Report bytes | Resolved: canonical form (LF, one trailing LF, markers removed) written with the file-write tool | Source: best practice (byte-stable duplicate detection) | Reversible: yes
- A-48 | Manual-route boundaries in the journal | Resolved: no extra record; `reconcile` reads canonical completion predicates | Source: P2 (state on disk is authoritative, `.ai/principles/architecture.md:19-23`) | Reversible: yes
- A-49 | `inspect` failure | Resolved: facts fallback to direct reads, no stop | Source: previous revision §5 ("absence leads to manual execution of the same checks") | Reversible: yes
- A-50 | Version test seam | Resolved: `require_python(version_info)` called in-process after loading the module by path | Source: spec 014 C-9 precedent | Reversible: yes
- A-51 | Peer reconciliation 2026-11-14 | Resolved: C-10 states what each final peer spec consumes; repair resume stays 019's `status` and the helper is unchanged for ordinary leaves; no repair receipt and no `output_handoff_digest` for a 23 `repair` handoff | Source: 019 C-10 row 015, A-18; 024 REQ-54, 23 REQ-63, 23 DM-6; 018 C-6, A-13; 017 C-6, A-14; 016 C-7; 020 DM-9 | Reversible: yes
- A-52 | File names after spec 011 | Resolved: every path and workflow name is the canonical name at `09b8e5e`; the five new rules of C-1 (`rules/contract-checkpoints.md`, `rules/contract-checkpoint-stops.md`, `rules/contract-checkpoint-manual.md`, `rules/contract-delta-operations.md`, `rules/contract-delta-policy.md`) use the `contract` kind prefix and `load: on-demand` and need no `docs/name-map.json` row; supersedes A-02 | Source: `.ai/specs/README.md` → "Dependency order" (011 Done (2a–2b)); `docs/name-map.json`; `.ai/principles/domain.md:15`, `:18` (rule kinds) | Reversible: yes
- A-53 | Handoff digests after the consolidation of the former spec 23 | Resolved: REQ-41 keeps two optional, opaque, nullable digest fields set only from explicit options; the sequential `/spec-run` passes neither; spec 027 decides adoption (Q-04); supersedes A-15 | Source: this spec's reconciliation note of 2026-11-25; `.ai/specs/027-parallel-execution-program.md` → "Implementation plan" (delivery B owns handoffs, checkpoints and recovery); smallest reversible choice | Reversible: yes
- A-54 | Receipt term | Resolved: the domain term is "Checkpoint receipt"; this spec says "receipt" for short | Source: `.ai/principles/domain.md:5-6` (new term needs an entry) and invariant 11 (`:95`); spec 014 Terminology row "Receipt" and REQ-49 term "Context receipt" | Reversible: yes
- A-55 | Edits to rule sections that spec 013 moves | Resolved: each edit targets its heading in whichever rule file holds it after 013's split; an addition that would raise a `rule-size-exceeded` finding stops the delivery for `/spec-sync` | Source: Context item 10; 013 REQ-01; 013 Edge Cases row for word-limited rules | Reversible: yes
- A-56 | Audit proposals owned by this spec | Resolved: exactly AUD-08-045 and AUD-08-046 (type `checkpoint-repeat`, owner `13`) | Source: `docs/audits/2026-11-17-rules-workflows-audit.md:62-63`, `:1544-1545`; `.ai/specs/completed/010-rules-workflows-audit.md:715`, `:722` (owner of `checkpoint-repeat`) | Reversible: yes
- A-57 | Multi-repository runs | Resolved: manual route for the whole run, without a probe | Source: `workflows/spec-run.md:55-60` (task files outside every repository, never staged); C-2 `target-outside-repository`; smallest reversible choice | Reversible: yes
- A-58 | Helper resolution | Resolved: `${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/controller-step.py}`; an empty value means unavailable | Source: `workflows/spec-run.md:49` (`repo-set.py`), `:82` (`log-step.sh`) | Reversible: yes
- A-59 | Packet manifest failures | Resolved: `null` packet fields, no stop | Source: spec 014 DM-4 (manifest in the last three lines), DM-11 (`successor none` entry); the fields are informational (C-10 row 014) | Reversible: yes
- A-60 | Prerequisites at implementation | Resolved: implementation starts only after specs 013 and 014 are delivered (`rules/contract-reports.md`, the `loads:` field, the packet store); an implementing task that finds `rules/contract-reports.md` absent stops before its first leaf | Source: `.ai/specs/README.md` → "Dependency order" (order 9 after 014; 014 after 013); Context items 7 and 10 | Reversible: yes
- A-61 | Unlisted changes and unreported test paths | Resolved: a per-boundary fallback to the manual route (`unlisted-changes`, `test-paths-unreported`), not a stop and not a silent omission; supersedes A-28 | Source: `rules/contract-git-flow.md:91-98` (test commit holds test files only), `:164-167` (inspect the staged diff, record incidents in `notes:`); G3; P5 (no new stop) | Reversible: yes
- A-62 | Audit proposals AUD-08-045 and AUD-08-046 | Resolved: declined in this delivery. AUD-08-045 needs edits to the compression passes of `/execution-execute` and `/validation-execute-fixes`, which Out of Scope excludes (REQ-36 edits `atomic-execution-finalize` and `atomic-validation-close` only for the delta syntax); on the helper route `request` operations add no compression pass (they are satisfied by step 4.6's single pass). AUD-08-046 concerns the Validator's mirror of proposals into its own `notes:`, which REQ-36's edit of `atomic-validation-propose` does not touch; `section-append` keeps `## Improvement Proposals (<leaf>)` the only shared location | Source: Out of Scope; `docs/audits/2026-11-17-rules-workflows-audit.md:1544-1545`; `workflows/spec-run.md:419` | Reversible: yes
- A-63 | Checkpoint kind | Resolved: chosen by the Orchestrator from role, continuation state and the leaf's `atomic-tests` (REQ-53); the forms are checked afterwards by `compose` | Source: `workflows/spec-run.md:338-363` (RED pause, then continuation); `rules/contract-phases.md:220-224` (`atomic-tests` values and writers) | Reversible: yes
- A-64 | Content conversions | Resolved: fallback when a stage path is a symbolic link, holds a CR byte or has a conversion attribute (`unsupported-content`) | Source: smallest reversible choice; the helper runs no filter program (REQ-03) | Reversible: yes
- A-65 | Ancestry reference for `reconcile` | Resolved: each leaf's recorded `branch:` tip, never `HEAD` | Source: `workflows/spec-run.md:119-126` (Step 0 reconciles recorded branches), `:284-287` (the leaf branch is checked out only in 4.1) | Reversible: yes

## Decisions

N/A — auto mode; no choice overrides a principle, accepted ADR or shipped invariant. The added
stop (A-13) extends the declared stop list as P5 requires and is recorded by REQ-38.

## Clarifications

### Session 2026-11-14

- No question was put to the owner (auto mode under standing authorization). Gaps are resolved
  in A-01–A-51.

### Session 2026-12-02

- No question was put to the owner (`--auto-mode` refinement requested by the owner's
  orchestration session). New gaps are resolved in A-52–A-65 and recorded as Q-04–Q-06.

## Open Questions

- Q-01 | non-blocker | Should this repository track checkpoint journals as knowledge under
  ADR-0012 instead of ignoring them (REQ-37)? Impact: evidence retention versus repository
  noise. Recommended: ignore (A-05) until a consumer needs them.
- Q-02 | non-blocker | Should `/pipeline` adopt `inspect` for its re-reads? Impact: possible
  context reduction in single-session runs. Recommended: a follow-up after spec 012 measures the
  `/spec-run` route.
- Q-03 | withdrawn | Spec 014's final names were confirmed by its refined text (A-22).
- Q-04 | non-blocker | Should spec 027 adopt REQ-41's `input_handoff_digest` and
  `output_handoff_digest` for its parallel handoffs, amend them, or have this spec withdraw them?
  Impact: until decided they are two always-`null` fields and two unused options. Recommended:
  keep them (A-53) and let 027 delivery B decide; any change goes through `/spec-sync`.
- Q-05 | non-blocker | Should a later change give multi-repository runs a helper route (journal
  in the project root, per-repository commit verification)? Impact: those runs keep today's
  manual overhead (REQ-52). Recommended: decide after spec 012 has measured the single-repository
  helper route.
- Q-06 | non-blocker | The previous revision's REQ-07 and AC-05 asked this spec to pass
  Orchestrator requests, tool calls, loaded state bytes and boundary counts to spec 006 and to
  show them; this revision's REQ-07 counts only journal records and A-14 leaves those
  measurements to a spec 006 producer, because the run log is write-only during a run
  (`rules/contract-run-log.md:585-586`) and no producer emits `diagnostic_measurement` today
  (Context item 6). Should the owner confirm that narrowing, or schedule a spec 006 producer
  for `orchestration.tool_calls` and `context.loaded_bytes`? Impact: until then the overhead
  this spec targets is not measured outside spec 012's comparisons. Recommended: confirm the
  narrowing; measurement belongs to spec 006 and spec 012.

## Notes

### Names (spec 011, delivered)

Every name in this revision is the canonical name at `09b8e5e`. Earlier revisions of this
spec, the preserved Source text and some peer specs still cite the earlier names
(`rules/orchestration.md`, `rules/workflow-globals.md`, `rules/workflow-reference.md`,
`rules/git-flow.md`, `rules/run-log.md`, `rules/phase-atomic-execution.md`, `pae-*`, `pav-*`,
`pd-*`, `pe-*`, `pv-*`, `phase-*`); `docs/name-map.json` maps them. Every edit of this spec to
an existing file is stated as a section, sentence or `loads:` entry, cited as
`<file> → ## <heading>`, so that it survives spec 013's rule split (A-55).

### Implementation hints (nonbinding)

- Hint: order of work — (1) contract rules and anchored lines with failing drift cases; (2)
  `inspect` and identifiers; (3) `attempt`/`compose` with the C-4 parser; (4) DM-4/DM-5 and
  `render`; (5) `receipt`, `reconcile`, `summary`; (6) workflow edits, docs, ignore rule, ADR.
- Hint: keep parsing, policy, rendering and verification in separate functions testable without
  the command line.
- Hint: fixtures can reuse the disposable-repository pattern of `tests/git-rails.sh` without
  adding files under `tests/`.

### Rejected alternatives

- Workers write their reports or messages to files and return a pointer — rejected: extends
  worker rights (previous revision §2) and moves spec 013's report out of the response.
- Helper applies patches or writes the journal — rejected: previous revision §2 and AC-02.
- Carrying a handoff object inside the message — rejected (C-10, row 027): the object is built
  after the checkpoint commit, and storing it twice would create a second definition.
- Generic text-replace operations on `state.md` — rejected: protected fields could not be
  checked reliably.
- Using spec 009's state tool for application — rejected: it is optional and unwired (ADR-0021).
- A helper route for multi-repository runs in this delivery — rejected for now: the task
  directory lies outside every repository, so the commit rule and the patch root need a
  per-repository design (REQ-52, Q-05).
- Letting `reconcile` bypass Step 0's clean-tree stop — rejected: it would be an undeclared
  exception to an existing stop (A-44).
- A separate journal record for manually handled boundaries — rejected: canonical state already
  shows completion (A-48).

### Follow-ups outside this spec (not edited here)

- Former spec 23: superseded by spec 027 (its 2026-11-14 DM-6 note and E-32 citation are
  historical at `42325d2`). Spec 027 delivery B: decide Q-04.
- Spec 013: no change needed for this revision; its Terminology row "Full structured result"
  and DM-8 delta paragraph cite DM-3, DM-4, REQ-08, REQ-36, REQ-50 and DM-5, which keep their
  meaning. Its own path:line citations into `workflows/spec-run.md` and
  `rules/phase-atomic-execution.md` predate spec 011 and are that spec's to refresh.
- Spec 014: its Terminology row "Receipt" names the `context-receipt:` entry while its REQ-49
  adds the domain term "Context receipt"; naming the row "Context receipt" would avoid any
  overlap with this spec's "Checkpoint receipt" (A-54). No change to its C-8 row 015.
- Specs 016, 017, 018, 019, 020: their contract rows still agree with this spec's C-10 rows
  (017 declines messages and receipts; 018 declines the attempt record; 019 owns repair
  resume; 020 reads DM-10 `attempts`). Their line-number citations into this spec and into
  pre-rename workflow paths drift and should become id citations.
- `.ai/specs/README.md` row for spec 015 and `.ai/memory/state.md`: no change required by this
  revision.

### Change log

- 2026-11-06 — implementation/state reconciliation (preserved in Source).
- 2026-11-14 — English refinement: REQ-01–REQ-08 and AC-01–AC-05 restated; REQ-09–REQ-51 and
  AC-06–AC-19 added; data model (including the note-entry rule and the DM-9 state order),
  contracts and edge cases specified; spec 014's packet fields adopted (REQ-51); the
  Devil's Advocate review findings folded in.
- 2026-11-14 — reconciliation with refined peer specs: 11 citations by id (DM-7, DM-8,
  Terminology row "Full structured result"), the checkpoint message is the full structured
  result on the helper route only, and the delta route statements restated (Terminology, C-4,
  C-8, C-10, REQ-36); C-10 rows 23, 017, 016, 018, 019, 020 aligned with the final peer texts (018 does
  not use DM-2; 017 does not consume messages or receipts; repair resume is 019's `status`; 23
  `repair` handoffs carry no receipt digest); spec 011 file-naming and rename note added; A-51
  appended; Context item 7, the Name mapping row and paragraph, and REQ-49's citation of 11
  REQ-01 added. No requirement id, acceptance criterion or id changed; REQ-36 gained one
  sentence and REQ-49 an explicit citation of 013 REQ-01.
- 2026-11-14 — independent final review: disable switch follows the spec 014 REQ-32 rule; A-03 states the no-launcher consequence; Note entries keep a red digest whole; `target_files` split rule aligned with 15; citations by id (012 Q-05, 23 E-32, 014 C-8/DM-11/REQ-42, 09 Notes).
- Entries above use the spec numbers of their date (`.ai/specs/README.md` → "Renumbering —
  2026-11-25").
- 2026-12-02 — `/spec-draft --auto-mode` refinement at main `09b8e5e`: every existing-code
  citation re-verified and rewritten to spec 011's canonical names (Context items 1–8, DM, C,
  Edge Cases, Assumptions); Context items 9 (multi-repository runs) and 10 (rule size and the
  `loads:` field) added; spec numbers normalized to three digits; the former spec 23 replaced
  by spec 027 in Scope, Out of Scope and C-10, with REQ-41 restated as optional digests without
  a current producer; REQ-52 (multi-repository runs use the manual route) and AC-20 added;
  REQ-34 resolves the helper like `repo-set.py`; REQ-40 names AUD-08-045 and AUD-08-046;
  REQ-48 uses "Checkpoint receipt"; REQ-51 covers `successor none` and malformed manifests;
  edge cases for the collection stub, finalization archival and the 013 rule split; A-02 and
  A-15 superseded by A-52 and A-53; A-52–A-60 and Q-04–Q-05 added. Requirement and acceptance
  ids are unchanged; none was withdrawn.
- 2026-12-02 — review rounds of the same refinement: REQ-53–REQ-56 (kind selection, unlisted
  changes, reported test paths, unreceipted reports on the manual route) and AC-21–AC-22
  added; DM-3 `expected_parent` replaces `unlisted_changes`; DM-2 `dispatched.untracked`;
  C-4 test-commit, commit-parent and content-conversion rules; DM-9 ancestry against each
  unreviewed leaf's recorded branch tip; five fixed on-demand rules (C-1); REQ-14, REQ-17,
  REQ-27, REQ-40 and REQ-49 restated; A-28 superseded by A-61; A-61–A-65 and Q-06 added;
  output fields of DM-8, DM-9 and C-3 defined.


- 2026-12-03 — Verified delivery reconciliation at `6e2c52baee24afeb019c65ce9ee7b13e7ae9c187`. The complete task
  retained independent reviews and frozen acceptance evidence for all 22 criteria.
  The cited prerequisite paths above describe the original design evidence.
  - DM-3: `block_index` distinguishes source coordinates from the string DM-4 `block`
    target. Both values are preserved and independently exercised.
  - C-2/C-4: the read-only Git command family now suppresses configured filters, hooks,
    filesystem monitors and lazy fetch during observation. Unknown repository roots
    cannot authorize task reads. Branch drift stops composition; ambiguous active
    conversion attributes and nonregular selected content yield the manual boundary.
  - C-5: canonical and conflict names are write-once. The portable publication procedure
    retains incoming bytes when a conflicting copy cannot be safely published.
  - DM-1/C-9: finalization snapshots the complete journal and retains its original
    checkpoint bytes and historical links through archive. The default broad ignore
    covers both directories for untracked knowledge. Tracked knowledge gets both
    narrow entries with distinct diagnostics. The existing installer suite verifies
    the original defaults and their exact diagnostic boundary unchanged.
  - AC-12: the existing guard rejected seven source-bound references on the required
    workflow and setup edits. The seven dependency digests and dependent manifest seal
    were refreshed exactly. Validator expressions, inventory, all prior test assertions
    and Golden Runs expectations retain their original bytes.
  - C-9: existing source-slice hashes, exact instruction fixture inventories and the
    migration audit map were updated to the actual approved reader sources. Exact
    comparisons and standalone suites preserve their previous checks.

## Readiness Checklist

Result of 2026-12-02 (replaces the result of 2026-11-14).

| # | Check | Result |
|---|---|---|
| 1 | Goal is one domain-language paragraph | PASS — one paragraph stating problem and outcome for single-repository runs |
| 2 | Out of Scope names concrete exclusions | PASS — state tool (009), parallel execution and handoffs (027), multi-repository helper route, specs 014 and 016–020 scopes, run-log and spec 006 changes, other orchestrators, unstructured delta kinds, measured savings, locking |
| 3 | Each REQ has a stable id and one EARS behaviour | PASS — REQ-01–REQ-56, previous ids preserved, none withdrawn |
| 4 | Every REQ maps to an AC and back | PASS — Traceability covers all 56 REQs and 22 ACs; AC headers and table agree |
| 5 | Every AC is binary and can guide a test first | PASS — fixture or exact-text Given/When/Then in `scripts/check-controller-step.py` |
| 6 | Non-functional targets measurable or N/A | PASS — NFR-01–NFR-04 and NFR-06 measurable; NFR-05 N/A with reason |
| 7 | Data model and contracts specified | PASS — DM-1–DM-10 with output fields, note-entry rule, C-1–C-11 including the check order |
| 8 | Error, empty, boundary, concurrency cases | PASS — Edge Cases table; concurrency limited to the single Orchestrator and recorded |
| 9 | Every ambiguity resolved or open | PASS — A-01–A-65 (A-02, A-15, A-28 superseded); Q-01, Q-02, Q-04–Q-06 non-blocker; Q-03 withdrawn |
| 10 | No blocker question | PASS |
| 11 | Existing-code claims cited and verified | PASS — every citation re-verified against main `09b8e5e` by the author and sampled by the critic |
| 12 | Terminology matches the domain | PASS — domain terms reused; six new terms, including "Checkpoint receipt", added by REQ-48 |
| 13 | Feature-sized (1–8 subtasks) | PASS — about seven subtasks (Notes → Implementation hints); Discovery verified both integrated prerequisites (A-60) |
| 14 | Devil's Advocate review | PASS — Review: 5 rounds, score 99/100, critic: sub-agent, open: none (minor F-46 applied after the final round) |

Authoring verdict: **READY FOR DEVELOPMENT**. The completed delivery and independent
verification are recorded in the task named by the frontmatter.
