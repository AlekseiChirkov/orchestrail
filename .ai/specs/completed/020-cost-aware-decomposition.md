---
status: done
completed_task: 020-cost-aware-decomposition
completed_at: 2026-12-20
---

# 020. Economical decomposition with complete acceptance coverage


## Source

- Owner's decomposition and efficiency request of 2026-10-21; the complete earlier
  translation and identifier history are available in Git history.
- Scope updated 2026-11-25: scheduling-specific evidence and requirements belong
  exclusively to the execution specification. Coverage, interface, boundary,
  ordering, resume and overhead requirements remain in this specification.

### Source reconciliation (2026-12-20)

Original numeric ranges below refer to the December 2 source snapshot at 27a8ae50 unless
explicitly updated. Use the current named sections on main at 78fac02a for implementation.
The protection list is in `rules/contract-spec-phases.md:50-54`, reached through
`rules/contract-state-files.md → ## Protected Sections Contract`. The classifier and
decomposition rules are separate. Use the table in `rules/contract-task-plan.md` and
progress blocks in `rules/contract-state-progress.md`. Follow the current model checkpoint
in `workflows/discovery-select-model.md → ### Selection checkpoint (bulk mode)`.
The batch gate is now in `workflows/spec-run.md:301-326`, with resume in Step 0 and
stack resolution in Step 3. Apply the gate after the validator and before compression
in `workflows/discovery-finalize.md:113-127`. Preserve testing-method declarations.
In delivery mode retain the actual delegated decision source and receipt for batch
answers. Only direct user answers have user provenance.

## Context & Problem

Discovery decompose drafts independently verifiable units, applies the classifier and records the
result and signal evidence (`workflows/discovery-decompose.md:25-38`, `:145-153`;
`rules/protocol-subtask-classifier.md:12-49`). The decomposition rules reject operation-type splits
and combinations made solely to reach the minimum size (`rules/protocol-subtask-classifier.md:83-103`).
Discovery finalization checks each description's acceptance criteria and test scenarios
(`workflows/discovery-finalize.md:44-61`). The documented plan and finalization checks leave
criterion-to-subtask traceability and responsibility for combined results implicit
(`workflows/discovery-decompose.md:108-153`; `workflows/discovery-finalize.md:34-65`).

The plan records dependencies and carries some ordering policy in Execution Strategy
(`workflows/discovery-decompose.md:124-143`). The existing execution phase reads those dependencies
and the orchestrator builds its sequential stack from them
(`workflows/execution-execute.md:33-45`; `workflows/spec-run.md:222-230`). Design records invariants
after decomposition and selection (`workflows/discovery.md:168-176`;
`workflows/discovery-design.md:47-67`). Task Validation judges design invariants and criteria
(`workflows/validation-contract.md:30-34`). The documented flows leave shared-interface verification
and the evidence for selecting a merge or split implicit.

The orchestrator creates branch and validation checkpoints for each leaf
(`workflows/spec-run.md:224-230`, `:272-279`, `:383-395`). Specs 014, 015 and 017 supply shipped evidence. Spec 019 defines planned repair records (C-6). The roadmap records no
established monetary or percentage saving (`.ai/specs/README.md:62-65`). This spec makes those
sources inspectable together without assigning a cost or changing decomposition policy.

The current targets have migrated to the canonical workflow names and split rules.
The migration map locates the plan and protection contract, classifier rules and public command
migration (`docs/audits/2026-11-25-rule-migration-map.md:74`, `:81`, `:86-88`, `:347-349`).
The frozen validator and the standalone test pattern are documented in Decision 3
(`.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-80`).

## Goal

Make each new full-flow plan show which subtasks verify every in-scope specification criterion
and shared interface, who verifies combined results, and why each boundary was chosen. Verify the
contract before execution and keep ordering explicit for existing sequential consumers. Keep all
boundary decisions structural and give the owner a read-only report of observed setup, review and
repair evidence per leaf.

## Scope

- Criterion identities, coverage and integration ownership, shared interface agreements, leaf
  covers tags and exclusive resource declarations, structural boundary rationale and economics label.
- Valid dependency references and explicit order needed by existing sequential workflows. Spec 027
  consumes plan records for its parallel projection and owns scheduling decisions and readiness.
- Discovery writing and validation, the pre-branch batch reconciliation, and compatibility with
  started records and legacy plans. Canonical delivery targets are in C-5 and C-8.
- An optional, offline standard-library helper with `verify` and `overhead` subcommands, a
  standalone deterministic suite, vocabulary, a design decision record and operating instructions.

## Out of Scope

- Classifier signals, leaf health, depth cap, Type 2/Type 3 rules and the 3–15 step standard
  (`rules/protocol-subtask-classifier.md:12-49`, `:81-103`).
- Parallel graph projection, write/interface/resource claims, conflict admission, scheduling,
  worktrees or stack readiness (spec 027 DM-1 and C-1–C-2). Sequential branch and composite
  integration models, quick flow and existing quality gates.
- Cost, token, probability or duration estimates in plan records, alternative-policy configuration,
  automated granularity changes and the execution or approval of comparative experiments.
- Per-leaf money, token or tool-output accounting. Per-leaf effort classification stays with
  spec 018. See C-6 for the evidence boundaries.
- Changes to the validator inventory, sync, CI entry points or tests under `tests/`.
- Backfills of already-completed Discovery, or rewriting started records to make checks pass.

## Actors & Roles

| Actor | Responsibility |
|---|---|
| Owner | Reads overhead evidence, approves golden-run comparisons under their existing rules and decides any later policy through a separate specification. |
| `/discovery-analyze` | Assigns derived criterion identities in the recorded assumptions when the task statement supplies no in-scope criteria. |
| `/discovery-decompose` | Writes the plan tables, covers tags, leaf declarations, dependencies and boundary records. Preserves started records on rerun. |
| `/discovery-design` | Writes interface agreements and links each to its invariant. Records provisional batch questions under `/spec-run`. |
| `/discovery-finalize` | Applies the verification gate and reports recovery instructions. |
| `/spec-run` Orchestrator | Reconciles answered contracts and reapplies the gate before branch creation for applicable plans. |
| Decomposition helper | Reads task artifacts or optional diagnostic files and emits evidence. The workflow retains decisions and writes. |
| Standalone suite | Exercises offline helper fixtures and text contracts. |

## Terminology

| Term | Definition |
|---|---|
| Spec criterion | One in-scope acceptance criterion, identified by its own `AC-<digits>` identifier, by a `SPEC-<n>` ordinal, or by a derived `DC-<n>` identity (DM-1). |
| Coverage | The plan table linking spec criteria to verifying subtasks and any integration owner (DM-2). |
| Covers tag | A reference in a subtask acceptance criterion declaring what it verifies (DM-4). |
| Interface | A named agreement such as a signature, file format, schema or command produced by one subtask and consumed by others. |
| Interface contract | The one item under Solution Design → Invariants that records the interface shape, referenced as `INV-<n>` (DM-3). |
| Integration owner | The subtask or task Validation responsible for checking a combined result (DM-2). |
| Dependency path | A chain of one or more `Depends On` edges, directed from the dependent to the prerequisite (DM-10). |
| Exclusive resource | A named resource a leaf declares it must use alone (DM-5). |
| Boundary alternative | A considered merge or split recorded with its outcome, structural codes and evidence (DM-6). |
| Economic basis | The structural basis under which a boundary is selected, recorded as `economics: structural-only` (DM-6). |
| Overhead report | Observed counts and packet part bytes for setup, review and repair (DM-9). |

## Requirements

Discovery artifact requirements apply to full flow. Notes retain the identifier history.
REQ-28 defines the quick-flow verifier result.

### Coverage and shared contracts

- **REQ-01 Coverage table.** WHEN `/discovery-decompose` writes a full-flow plan, THE workflow SHALL
  write `plan.md → ## Coverage` (DM-2) with exactly one row per spec criterion of DM-1.
- **REQ-42 Derived acceptance criteria.** WHEN full-flow analysis derives missing acceptance
  criteria, THE workflow SHALL write each as a distinct `DC-<n>` assumption item (DM-1).
- **REQ-43 Interfaces table.** WHEN decomposition writes a full-flow plan, THE workflow SHALL
  write its shared interfaces in the DM-3 section, using `None` if there are no interfaces.
- **REQ-02 Interface contract recorded once.** WHEN `/discovery-design` writes `## Solution Design`,
  THE workflow SHALL record the agreed shape of each interface listed in `## Interfaces` as one
  item of `### Invariants` linked by its `INV-<n>` in the interface's `Contract` cell (DM-3).
- **REQ-09 Pending contracts block finalization.** IF an `## Interfaces` row has `Contract`
  invalid under DM-3 or the verifier mode, THEN `verify` SHALL report the matching C-4
  violation.
- **REQ-10 Batch-gate recheck.** WHEN an execution entry point starts the first work for a new-contract full-flow plan, THE
  workflow SHALL apply the strict gate in C-5 on fresh and resumed paths before a branch or
  execution worker.
- **REQ-40 Answered interface questions.** WHEN the batch answers resolve a question named by a
  `pending:Q<n>` contract, THE Orchestrator SHALL, during that reconciliation, add one
  `### Invariants` item recording the answered shape and replace `pending:Q<n>` with its
  `INV-<n>`.
- **REQ-41 Batch entry for interface questions.** WHEN `/discovery-design` writes `pending:Q<n>`, THE
  workflow SHALL ensure `## Open Questions (batch)` holds a `- Q<n>:` entry in the format of
  `workflows/discovery-analyze.md:92-102`.
- **REQ-15 Criteria identity.** WHEN `verify` runs, THE helper SHALL derive the spec criteria
  exactly as DM-1 defines and report them in DM-7 `criteria`.
- **REQ-16 Criterion completeness.** IF a spec criterion has no `## Coverage` row, a row names
  an id that is not a spec criterion, or two rows name the same id, THEN `verify` SHALL report
  `criterion-uncovered`, `criterion-unknown` or `criterion-duplicate-row` respectively.
- **REQ-17 Tags agree with tables.** WHEN evaluating a covers tag association for a present table, THE verifier SHALL report
  the missing or unlisted association defined by DM-4.
- **REQ-18 Integration owner.** IF a syntactically valid owner cell fails DM-2's owner eligibility tests,
  THEN `verify` SHALL report `owner-missing` or `owner-invalid` as C-4 assigns.
- **REQ-39 Well-formed tables.** IF a cell of DM-2, DM-3 or DM-6 violates its grammar, or a
  section of DM-2, DM-3 or DM-6 occurs twice, THEN `verify` SHALL report `cell-invalid` or
  `section-duplicate` (C-4).
- **REQ-19 Withdrawn and deferred criteria.** IF a `## Coverage` row is `withdrawn — amendment`
  without authorized withdrawal evidence, or `deferred — phase <K>` without a valid
  later-phase assignment (DM-2), THEN `verify` SHALL report `withdrawal-unrecorded` or
  `deferral-invalid`.

### Order, files and resources

- **REQ-11 Interface order.** IF a consumer of an interface has no dependency path to its
  producer, THEN `verify` SHALL report `interface-order-missing`.
- **REQ-12 Shared-file order.** IF two Discovery leaves declare the same explicit target-file path in the
  same repository and neither has a dependency path to the other, THEN `verify` SHALL report
  `shared-file-unordered` (DM-10).
- **REQ-13 Ordering through dependencies only.** WHEN `/discovery-decompose` records an ordering
  constraint between named subtasks, THE workflow SHALL encode it as a `Depends On` edge.
- **REQ-35 Execution Strategy.** WHILE a plan has `## Execution Strategy`, THE workflow SHALL
  treat that section as a statement of task-wide policies and derived display (C-5).
- **REQ-14 Topology validity.** IF a reference or cycle violates DM-10, THEN `verify` SHALL report
  the matching C-4 violation.

- **REQ-44 Composite integration fix origin.** WHEN composite validation creates a D8 fix
  sibling for a new-contract plan, THE workflow SHALL record its composite provenance in the
  DM-10 declaration whether it writes directly or returns the description in a delta.
- **REQ-20 Exclusive resources line.** IF a Discovery leaf description's `## Context` lacks exactly one
  DM-5 line or that line violates DM-5, THEN `verify` SHALL report `resources-line-invalid`.

### Boundaries and economics

- **REQ-03 Merge conditions.** IF a `### Boundary Alternatives` row records `merge` with outcome
  `chosen` and its Codes do not contain all five merge conditions of DM-6, THEN `verify` SHALL
  report `boundary-row-invalid`.
- **REQ-04 Split triggers.** IF a row records `split` with outcome `chosen` and its Codes are
  empty or contain a code outside the split-trigger set of DM-6, THEN `verify` SHALL report
  `boundary-row-invalid`.
- **REQ-06 Boundary record.** WHEN `/discovery-decompose` writes `## Decomposition Decisions`, THE
  workflow SHALL include `### Boundary Alternatives` (DM-6) with one row per merge or split it
  considered between candidate units, or the single line `None — <reason>`.
- **REQ-05 Structural economic basis.** WHEN `/discovery-decompose` writes `## Decomposition Decisions`,
  THE workflow SHALL write exactly one line `economics: structural-only` as DM-6 places it.
- **REQ-33 No estimates.** THE Discovery workflows SHALL write no cost, token, probability or
  duration estimate into `plan.md` or any description.
- **REQ-31 Canonical rule text.** THE delivery SHALL publish one canonical rule definition of
  each plan contract using the rule placement and heading links in C-5.

### Compatibility and evaluation

- **REQ-07 Existing decomposition types.** THE delivery SHALL retain the existing classifier
  and subtask types under `rules/protocol-subtask-classifier.md → ## Autonomous Subtask Classifier`.
- **REQ-34.** Withdrawn. Spec 027 owns scheduling safety (C-6).

- **REQ-24 Resume preservation.** WHEN Discovery or batch reconciliation revisits an existing
  plan, THE workflow SHALL enforce the started-subtask preservation gate in C-5.

- **REQ-08 Evaluation boundary.** WHERE a different decomposition policy is evaluated, THE
  evaluation SHALL use a separately approved golden-run comparison under C-6. Ordinary
  Discovery, validation, sync and the standalone suite are offline with respect to evaluation.
- **REQ-28 Quick-flow applicability.** WHILE a task has `flow: quick`, THE verifier SHALL return
  `status: not-applicable` under C-3. Quick-flow Discovery retains its existing no-plan behavior
  (`workflows/discovery.md:175-177`).

- **REQ-29 No second complexity classification.** THE SYSTEM SHALL produce no per-leaf
  complexity value; the per-leaf complexity input of spec 018 remains its DM-4 `effort-input:`
  line written by `/discovery-select-model`.

### Helper and finalization

- **REQ-21.** Withdrawn. Spec 027 owns the parallel evidence artifact (C-6).

- **REQ-22 Verify interface.** WHEN `verify` is invoked, THE helper SHALL follow C-1 and C-2 and
  print exactly one DM-7 line on exit 0 or 1.
- **REQ-23 Finalization gate.** WHEN `/discovery-finalize` verifies full-flow artifacts, THE
  workflow SHALL apply the deterministic gate and recovery policy in C-5.
- **REQ-27 Legacy plans.** WHILE resuming Execution or Validation of completed legacy Discovery,
  THE workflow SHALL accept the absence of the 020 plan contract. Explicit `verify` on a
  legacy full-flow plan uses the same checks as a new plan (C-3).

- **REQ-30 Frozen validator.** THE delivery SHALL change no byte of
  `scripts/validate-contracts.sh`, `scripts/validate-task.sh`, `scripts/sync.sh` or any file
  under `tests/`.
- **REQ-36 Preserved anchors.** THE delivery SHALL preserve existing rule, workflow and template
  lines except for the explicit shared-file sentence replacement in C-5.

- **REQ-32 Vocabulary.** THE delivery SHALL add the terms Spec criterion, Coverage, Covers tag,
  Integration owner, Interface contract and Boundary alternative to the vocabulary table of
  `.ai/principles/domain.md`.
- **REQ-37 Decision record.** THE delivery SHALL add an Accepted ADR for the plan contract and
  index it in `.ai/adr/index.md`.
- **REQ-38 Operating documentation.** THE delivery SHALL name `scripts/decomposition.py` in the
  contract surface of `.ai/memory/architecture.md`, list it in `scripts/README.md`, and describe
  in `docs/USAGE.md` how to run `overhead` and how to obtain its two option files (C-6).

### Overhead evidence

- **REQ-25 Overhead report.** WHEN `overhead` runs, THE helper SHALL print one DM-9 line built
  only from the task directory and the files named by its options.
- **REQ-26 Unknown is not zero.** IF an optional observation is unavailable after C-2 input validation, THEN THE helper SHALL write `null` for that value and add one `unavailable`
  entry using the reason rules in DM-9 and C-2. Zero requires observed evidence.

## Data Model

All structures are new unless marked existing. Parse Markdown headers, section extents, list
items and progress blocks as specified in spec 017 C-3
(`.ai/specs/completed/017-scoped-verification.md` (DM-1, DM-2, DM-7, C-3 and row 020)). These are format rules for the helper and
its fixtures, so verification can run without any optional verification records or runtime.
Tables: the first line of the section starting with `|` is the header, the next line the
separator; each following line starting with `|` is a row; the table ends at the first later
line that does not start with `|`. Cells are split on `|` and trimmed. A header other than the
one shown for its section, or a row whose cell count differs from the header, is
`table-malformed`. Fixed headers apply to `## Coverage`, `## Interfaces` and
`### Boundary Alternatives` only. In `## Subtasks` (existing, headers vary,
`rules/contract-state-files.md:195-205`, `workflows/discovery-decompose.md:108-122`) columns are found by header name: `ID` and `Depends On`
are required (absent → `table-malformed` for `## Subtasks`), `Status` and `Type` are read when
present. Repository resolution is in DM-10. A table row needs one unique valid ID from DM-2;
otherwise report `table-malformed`.

### DM-1 Spec criteria (derived, not stored)

1. **Specification text.** `spec_path:` from the top of task `state.md`, resolved against the
   parent of the nearest ancestor directory of the task named `.ai`; absolute paths are used as
   is. Without `spec_path:`, the task's legacy `description.md` (`workflows/discovery-analyze.md:22-24`).
2. **Scope.** Without an `active_phase:` line: the whole text. With `active_phase: N`: the text
   before the first phase heading (the preamble) plus the section from the phase heading of N to
   the next phase heading (`workflows/discovery-analyze.md:22-28`). A phase heading is an ATX
   heading of level 2 or 3 outside fences matching `^#{2,3} Phase ([0-9]+)\b`. A malformed
   `active_phase:` or zero or multiple matching phase headings is `input-invalid`.
3. **Sections.** Every heading in scope whose text, after removing an optional leading
   `<digits>. `, equals `Acceptance Criteria` compared case-insensitively.
4. **Items.** The top-level list items of those sections in document order (spec 017 C-3). A
   section with non-blank content and no list item contributes one item (its whole body), and
   `criteria.notes` contains `unstructured`; such items always get ordinal ids.
5. **Source withdrawals.** A source list item whose leading `AC-<digits>` label is followed by
   optional closing emphasis/backticks, optional parenthesized requirement IDs, then `—` or
   `:` and the word `Withdrawn` (case-insensitive) is withdrawn. Keep the source as the
   historical identity and exclude that item from active coverage, ordinals and duplicate
   detection. This matches, for example, the labels in completed 009 and 011
   (`.ai/specs/completed/009-state-tool.md:935`, `.ai/specs/completed/011-model-only-harnesses-and-rule-naming.md:1499`).
   A mention elsewhere in a criterion does not affect its scope.
6. **Identifiers.** For each active item, strip the list marker, an optional `[ ] `/`[x] ` checkbox and
   leading `*`, `_` and `` ` `` characters. If every item then starts with `AC-<digits>` followed
   by a non-alphanumeric character or end of text, and these ids are unique, each item's id is
   that token (`source: spec-ids`). Otherwise items are `SPEC-1`, `SPEC-2`, … in order
   (`source: spec-ordinals`; `criteria.notes` contains `duplicate-ids` when two leading ids are
   equal).
7. **Derived.** With no active item in scope, including an all-withdrawn scope: the distinct tokens `DC-<digits>` in document order in
   `## Task Analysis → ### Assumptions` (`source: derived`). Read only assumption items beginning with `DC-<digits>` after the list marker. With none of those either:
   `source: none`, no criteria, violation `criteria-absent`.

### DM-2 `plan.md → ## Coverage` (protected)

```
## Coverage

| Criterion | Subtasks | Integration owner |
|-----------|----------|-------------------|
| AC-01 | T-01 | — |
| AC-02 | T-03a, T-03b | T-03 |
| AC-04 | withdrawn — amendment | — |
```

- `Criterion`: one spec criterion id.
- `Subtasks`: one or more distinct comma-separated subtask ids (pattern
  `T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?`), or exactly `withdrawn — amendment`, or
  exactly `deferred — phase <K>`. Any other cell value is `cell-invalid`.
  - Withdrawal requires an `- Amended: withdraw <id>` item in a `### Description Amendments`
    record authorized under the existing amendment contract
    (`rules/contract-state-files.md:71-96`). A mere reference to the ID does not qualify.
  - Deferral requires a preamble criterion, an active phase N, exactly one source phase K
    (DM-1 phase grammar), K greater than N, exactly one status entry for K in
    `## Spec Phases` starting `- phase <K>: deferred — `, and one assumption item
    `- Defer <id> to phase <K> — <source and rationale>` assigning that preamble criterion to K.
    Use the recorded phase list format (`workflows/discovery.md:115-126`). Any failure of these
    conditions yields `deferral-invalid`.
- `Integration owner`: `—`, a subtask id, or `task` (verified at task Validation, O-4).
- Owner rules, where S is the listed subtasks (Interfaces: producer plus consumers):
  - **O-1** For withdrawn or deferred rows, `—` is the only syntactically valid owner. Any
    other value yields only `cell-invalid` for the owner check. For an active Coverage row
    `—` is eligible when S contains exactly one leaf.
  - **O-2** When S has two or more members or contains a composite, the row requires a named owner
    (`owner-missing` otherwise).
  - **O-3** An ID X satisfies owner eligibility when (a) X is a composite and every member
    of S is X or a child of X, or (b) X is in S and X has a dependency path to every other
    member. A failed eligibility test gives `owner-invalid`. DM-4 independently checks the
    owner's required covers tag. An otherwise eligible owner missing its tag yields only
    `tag-missing`.
  - **O-4** `task` is valid in `## Coverage` only when the criterion id occurs as a token
    (regex `(?<![A-Za-z0-9-])<id>(?![A-Za-z0-9-])`, so `AC-1` does not match `AC-10`) in an
    item of `## Solution Design → ### Acceptance Criteria` (so `/validation-contract` judges it,
    `workflows/validation-contract.md:30-34`), and in `## Interfaces` only when the `Contract` cell is a
    resolving `INV-<n>` (judged as an invariant there). An interface whose contract is valid
    provisionally under DM-3 may also name `task`; the post-batch gate then requires its
    resolved invariant. Otherwise report `owner-invalid`.
- Composite children are read from the `children:` line of the `[composite] <id> |` block in
  `state.md → ## Subtask Progress` (`rules/contract-phases.md:232-236`, `:264`); a subtask is a composite
  exactly when such a block exists.
- Body may not be `None`; a task always has at least one criterion or reports `criteria-absent`.

### DM-3 `plan.md → ## Interfaces` (protected)

```
## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|-----------|----------|-----------|----------|-------------------|
| token-schema | T-01 | T-02, T-03a | INV-2 | T-03a |
```

- Body is this table or the single line `None`.
- `Interface`: unique, `^[a-z0-9]+(-[a-z0-9]+)*$`, a domain name (a violation is `cell-invalid`).
- `Producer`: one subtask id. `Consumers`: one or more distinct ids, none equal to the producer
  (`interface-party-invalid`).
- `Contract` (any other value is `cell-invalid`): `INV-<n>` (the n-th item of `## Solution Design → ### Invariants`, numbered as spec
  017 DM-2, obligation `INV-<n>` counted from 1 in source order), `pending-design` (written by
  `/discovery-decompose`), or `pending:Q<n>` (one matching open batch question under `/spec-run`, allowed only at
  the pre-batch Discovery gate). A single item represents each resolved interface. Linking two
  interfaces to the same invariant is `interface-contract-shared`. Missing or duplicate
  question identifiers are `interface-question-unknown`.
- `Integration owner`: rules O-2–O-4 of DM-2.

### DM-4 Covers tag (extends description `## Acceptance Criteria`, existing section)

`(covers: <ref>[, <ref>]…)` anywhere in one top-level item of a description's
`## Acceptance Criteria`, where `<ref>` is a spec criterion id or `interface:<name>`. An item may
carry several tags. Tags elsewhere are ignored. Every listed subtask and subtask owner
requires at least one matching reference. A reference to a present table is valid only if its
row names the tagging subtask as a party or owner. Report `tag-missing` for the former mismatch
and `tag-unlisted` for the latter. Withdrawn and deferred rows authorize no tag. Example item:
`- Given a stored token, the route returns 200 with the token body (covers: AC-02, interface:token-schema)`.
Match each task subdirectory to the longest plan-row ID equal to its basename or followed
by `-` at the start of its basename (the route convention at `scripts/repo-set.py:460-467`).
Read the one matching subdirectory's `description.md`. Zero or several directories, or
an unreadable description, is `description-unresolved` for a subtask whose description is
needed by the checks. Fix descriptions with a `-fix-<slug>` ID suffix are read only when a Coverage or Interfaces
row explicitly names the fix. Read a bare-ID child description to identify the DM-10 provenance
line before applying Discovery-only checks.

### DM-5 Exclusive resources line (extends description `## Context`, existing section)

Write exactly one line in each Discovery leaf description's `## Context`:
`- Exclusive resources: none` or `- Exclusive resources: <name>[, <name>]…`, each name non-empty
after trimming, without `,`, and not `none`. Names are case-sensitive and unique within the line. Composite descriptions carry no such
line. The declaration is human-authored plan evidence. Spec 027 owns normalization, claim
completeness and admission based on exclusive resources.

### DM-6 `## Decomposition Decisions → ### Boundary Alternatives` and the `economics:` line

```
## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-02 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | one module |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|-------------|------|------------|---------|-------|----------|
| B-1 | merge | config loader + config validator → T-02 | chosen | one-result, compatible-files, context-fits, no-intermediate-gate, compatible-risk | one module, one AC cluster |
| B-2 | split | T-04 | rejected | one-result | single verifiable output |
```

- The `economics:` line is the first non-blank line after the `## Decomposition Decisions`
  heading, before the existing classifier table (`workflows/discovery-decompose.md:145-153`).
- Body of `### Boundary Alternatives` (blank lines ignored) is the table or one line
  `None — <non-empty reason>`. An invalid body gives `boundary-row-invalid` for the section.
  A malformed table header or row width gives `table-malformed`.
- `Alternative`: unique `B-<n>`. `Kind`: `merge` | `split`. `Outcome`: `chosen` | `rejected`.
  `Candidates` and `Evidence` are non-empty. Candidates names the units or IDs. Evidence
  names the observed conditions supporting the codes. Invalid values in these four fields or
  a duplicate alternative ID give `cell-invalid`; a disallowed or missing code combination
  gives `boundary-row-invalid` for the alternative ID.
- `Codes`: comma-separated, from the set for its kind and outcome:

| Kind / outcome | Allowed codes | Rule |
|---|---|---|
| merge / chosen | `one-result`, `compatible-files`, `context-fits`, `no-intermediate-gate`, `compatible-risk` | All five required (merge conditions) |
| merge / rejected | `separate-results`, `leaf-health`, `incompatible-files`, `context-too-wide`, `intermediate-gate`, `incompatible-risk`, `architectural-boundary` | At least one |
| split / chosen | `separate-acceptance`, `architectural-boundary`, `incompatible-conditions`, `context-too-wide`, `contended-interface`, `uncertainty` | At least one (split triggers) |
| split / rejected | `one-result`, `no-independent-verification`, `leaf-health`, `below-minimum-steps` | At least one |

  Meanings: `one-result` — the units serve one coherent result with joint acceptance;
  `compatible-files` — their target files and interfaces have compatible ownership and the required order;
  `context-fits` — the merged unit's context needs no hidden part of the specification;
  `no-intermediate-gate` — the merge preserves each required intermediate approval and
  independent verification boundary; `compatible-risk` — risks and quality floors are compatible and no
  critical part is masked among mechanical changes; `separate-results`/`separate-acceptance` —
  independent acceptance results; `architectural-boundary` — an architectural seam allowing
  meaningful separate verification; `incompatible-conditions` — different roles, approvals or
  execution conditions; `context-too-wide` — context too wide or impact hard to establish;
  `contended-interface` — several changes compete for one schema, interface or file and need
  ordered stages; `uncertainty` — uncertainty, criticality or expected rework confined to part
  of the unit; `leaf-health` — the result would violate S2 = 1 and S5 = 1;
  `no-independent-verification` — a part would have no verifiable done-state;
  `below-minimum-steps` — a part would have fewer than 3 steps. A cheaper model is not a split code.
- `economics:` line: exactly one line in `## Decomposition Decisions` starting `economics:`; it
  must be `economics: structural-only` in the position above. This version defines no other
  value.

### DM-7 `verify` result (stdout, one canonical JSON line)

Canonical JSON: `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`
followed by `\n`.

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | `1` | — |
| `kind` | `"decomposition_verification"` | — |
| `status` | `pass` \| `fail` \| `not-applicable` | `not-applicable` for `flow: quick` |
| `criteria` | `{source, scope, ids, notes}` or `null` | `source` ∈ `spec-ids`, `spec-ordinals`, `derived`, `none`; `scope` `whole` or `phase <N>`; `ids` in document order; `notes` a sorted list, subset of `duplicate-ids`, `unstructured`; `null` when `not-applicable` |
| `subtasks` | `{leaves: int, composites: int}` or `null` | From `## Subtasks` and composite blocks; `null` when the plan table is unavailable or `not-applicable` |
| `violations` | list of `{code, subject, detail}` | C-4 codes and subjects; `detail` is one human-readable line that tests do not compare; sorted by `code`, then `subject`; `[]` on pass and when `not-applicable` |

### DM-8

Withdrawn. Spec 027 DM-1 owns the parallel plan and claim evidence. Historical DM-8 is in
`42325d2:.ai/specs/18-cost-aware-decomposition.md:734`. This specification defines no producer
or consumer for that historical format.

### DM-9 Overhead report (stdout of `overhead`, DM-7 canonical JSON)

| Field | Type and order |
|---|---|
| `schema_version`, `kind` | `1`, `decomposition_overhead` |
| `subtasks` | `{leaves, composites}`, counts of listed rows |
| `sources` | `[{input, sha256}]` sorted by `input`. The option name without `--` and SHA-256 lowercase hex of the exact file bytes. Empty with neither option. |
| `leaves` | One `{id, composite, atomic_validation, attempts, reviews, packets, repairs}` per leaf in plan order. `composite` is its parent ID from DM-10 or `null`. |
| `composites` | One `{id, reviews}` per composite in plan order. |
| `unavailable` | `[{subject, field, reason}]`, ordered by the subject's plan row then field. One entry per unavailable field. |
| `not_reported` | `["cost","tokens","tool_output_bytes"]` |

| Field | Source and calculation | Missing or invalid observation |
|---|---|---|
| `atomic_validation` | Exactly one leaf header `atomic-validation:` status from rules/contract-state-progress.md | `null`, reason `no-validation-status` for missing, duplicate or noncanonical values |
| `attempts` | `{"implementer":n,"validator":n}` from spec 015 DM-10 `leaves[<id>].attempts`. Integers ≥ 0, excluding Booleans. No use of event or total counts. | `null` with `controller-summary-absent` when omitted, `not-in-summary` for an absent leaf, `summary-attempts-invalid` for an invalid leaf value |
| `reviews` | `{records, scopes, checks_executed, checks_reused}`. Enumerate `<task>/verification/reviews/<id>/` once; consume only filenames matching `^[1-9][0-9]*\.json$`. Count records, observed scope values and occurrences of `executed` or `reused` in every `checks[].action`. Leaf scopes are `finding-led` and `full-leaf`; composite scope is `full-integration`. Task scope `full-task` stays with task evidence. | `null` with `no-records` for no matching names. Inaccessible directory gives `reviews-unreadable`. An unreadable, malformed or incompatible record gives `review-record-invalid:<n>.json` for the first such name (numeric order), with no partial count. Require an object with version 1, kind `review_record`, matching `scope_key`, allowed `scope`, and a `checks` array of objects with valid actions. |
| `packets` | `{count, bytes}`. Parse the leaf's `notes:` entries per spec 014 DM-11. Count each built/passed or successor packet entry carrying a digest, including repeat use of a digest. | `null` with `no-packet-entries` if none. Otherwise preserve the observed count independently of byte availability. |
| `packets.bytes` | `{stable, contract, view}`. Match each counted entry's `sha256:<hex>` to `--context-records` DM-8 role-packet records of spec 014 and sum `parts.<part>.bytes` once per counted entry. Only matching version 1, `command: verify`, `status: ok`, `verdict: fresh`, `kind: role-packet` records with all three nonnegative integer byte counts qualify. Repetitions of the same digest and counts coalesce. | `null` for the whole byte object with `context-records-absent` when the option is omitted, `context-record-conflict` when a requested digest has differing qualifying counts, or `context-record-missing` when any digest has no qualifying record, in that precedence. |
| `repairs` | `{episodes, attempts: {local, escalated}, closed}`. For leaf ID `<id>`, count `- <id>.E<n> \| opened \|`, `- <id>.E<n>.A<m> \| reserved \| slot <local\|escalated> \|` and `- <id>.E<n> \| closed \|` in `state.md → ## Repair Episodes`. Match positive integer episode/attempt ordinals after a literal dot and the exact prefixes followed by a space. Count reservations including cancellations. A present ledger with no matching lines reports zeros for those counts. | `null` with `no-repair-ledger` when the section is absent. Zero indicates absence of matching ledger lines. The repair producer owns validation and its own non-cancelled slot accounting. |

`unavailable.field` uses the field label in the table (including `packets.bytes`) and only applies
to fields present on the subject's row. Report diagnostics from captured task inputs. The helper
enumerates published review records once and reads each input once. It derives no totals across
leaves, valuation, ratios or savings. It never follows a symlink in the review store
(spec 017 DM-1, `.ai/specs/completed/017-scoped-verification.md` (DM-1, DM-2, DM-7, C-3 and row 020)). If a selected record is a symlink,
report that record as invalid. A symlink on the way to the review directory is `reviews-unreadable`.

### DM-10 Existing topology and local file comparison

The `## Subtasks` table is the sole source of named prerequisite edges. A dependency cell is
empty, `—`, `-`, or a comma-separated list of distinct valid DM-2 IDs. Other forms give
`depends-on-malformed`. Every ID referenced in a valid cell of `Depends On`, `## Coverage`
or `## Interfaces` must resolve to a row. For sequential cycle validation, augment the explicit edges in memory with a prerequisite
from each composite to each child, reflecting that a composite dependency is ready only after
its children validate and integration completes (`workflows/execution-execute.md:33-38`;
`workflows/atomic-validation-close.md:57-69`). Every cyclic strongly connected component of
this effective relation, including a self-edge, gives one `graph-cycle`. Use only the
explicit edges for dependency paths in owner, file and interface checks. The implicit
completion prerequisites are never stored and create no ordering between siblings. Composite membership comes from the progress
blocks (DM-2). A child ID must resolve to one leaf and appear under at most one composite.
An unknown ID gives `id-unresolved`. Repeated membership or marking a composite as a child
gives `composite-membership-invalid`. A plan row's `Type`, when present, must agree with the
presence of a composite block (the field accepts `leaf` or `composite`). A missing `Type`
defaults to leaf for a row without a composite block.

A post-Discovery fix leaf is either a row with a `-fix-<slug>` ID suffix, as in task Validation
(`workflows/validation-create-fixes.md:70-80`, `:106-113`), or a D8 composite child whose
description Context contains one `- Integration fix for: <composite ID>` line naming its
recorded parent. D8 uses an ordinary child ID and adds the fix prefix only to the directory
slug (`workflows/composite-validation.md:126-135`). The explicit line distinguishes it from
a Discovery slug that begins with `fix-`. A malformed, duplicate or mismatched line yields
`fix-origin-invalid` for the leaf, which does not qualify for the exemption.
Keep fixes in ID and topology validation and in the overhead report. The Discovery resource
and file-comparison checks exempt fixes, which can revisit an existing file in later work.
Coverage and interface checks apply when the fix is explicitly named in their rows.

For REQ-12, read the first DM-4 description `## Scope` line matching
`^\s*-?\s*(\*\*)?Target files:(\*\*)?\s*(.*)$`. Split the captured list on commas and trim
whitespace and surrounding backticks. Compare both file paths in `old -> new` entries.
Only consider explicit relative files. Skip empty values, placeholders `—`, `-`, `none`,
absolute paths, entries containing glob characters `*?[]{}`, `..` segments or backslashes,
trailing slashes and directories on disk. Strip repeated separators and `.` segments, keep
case, and compare the resulting path in the same repository. Apply the check to exact files
even if a leaf also lists an imprecise entry. Resolve each repository from a single `working_dir:` field
in the description's Context, resolving a relative value from that description directory.
The result must resolve to an existing directory. If the task has no `## Repositories`,
the field may be omitted and the project root containing the nearest `.ai` is used.
A present empty, duplicate or invalid field fails. If `## Repositories` exists, accept
only the row's single `Repo` matching a unique declared name and the required `working_dir:`
resolving to the same existing directory as `<project-root>/<Repo>`, following the canonical
declaration and route (`rules/contract-phases.md:201-215`; `scripts/repo-set.py:448-489`).
A failed lookup, missing or wrong route gives `repository-unresolved` for the leaf and
suppresses its file comparison. This input is used only for the explicit
sequential ordering check. Spec 027 owns its separate parallel claim projection and normalization.

**Migration impact.** Completed legacy plans remain valid for Execution and Validation.
The new Discovery rule applies on fresh decomposition and to authorized Discovery reruns.
A manually requested verifier check always applies the new contract. C-5 defines resume behavior.

## Contracts & Interfaces

### C-1 Command line

```text
python3 -I scripts/decomposition.py verify --task DIR [--allow-pending-interface-questions]
python3 -I scripts/decomposition.py overhead --task DIR [--controller-summary FILE] [--context-records FILE]
```

Use the standard library and Python 3.11 or newer. The entry module parses under
`ast.parse(source, feature_version=(3, 7))`, checks `sys.version_info >= (3, 11)` before
engine import, and loads `scripts/decomposition_engine.py` by file path under `-I`, with bytecode writes
disabled before loading it, including on error.
Each option is accepted at most once and only for its declared subcommand. Early runtime
unavailability follows C-2. The helper operates offline and is read-only.

Required inputs for both commands are `DIR` and its UTF-8 `state.md`. Full-flow `verify`
also requires UTF-8 `plan.md` and the task statement from DM-1. Relative `spec_path:`
requires a containing project `.ai` root. A description missing for one subtask is a
`description-unresolved` violation. `overhead` requires the plan and any option file
explicitly passed by the caller. `--controller-summary` is one JSON object of schema version 1,
kind `checkpoint_summary`, a string `task_id` and object `leaves`. The `task_id` must equal
the basename of canonical task DIR, following spec 015's task identity
(`.ai/specs/completed/015-orchestrator-overhead.md:597`, `:861-866`). A mismatch gives `summary-mismatch`
even when every leaf ID exists in the task. `--context-records` holds a series of JSON
objects, one per nonblank line. The command reports an input error for a malformed option file
as a whole and applies DM-9 to absent or unusable observations in a valid input.

### C-2 Exit codes

| Code | Meaning | Output |
|---|---|---|
| 0 | `verify`: pass or not-applicable. `overhead`: report printed. | One DM-7 or DM-9 line on stdout, empty stderr |
| 1 | `verify`: at least one plan violation | One DM-7 line on stdout with `status: fail`, empty stderr |
| 2 | Invalid arguments, missing/unreadable/invalid required input, a controller summary for another task or naming a leaf without a leaf row in the plan, or unexpected engine error | Empty stdout. One stderr line beginning respectively `invalid-arguments:`, `input-invalid:`, `summary-mismatch:`, or `internal-error:`. The suffix identifies the input kind, command option or exception class without file contents. |
| 3 | Python older than 3.11 | Empty stdout, stderr line `unavailable: python` |

Reject an invalid `## Subtasks` table or membership as `input-invalid` for `overhead`
because it cannot produce complete subject identities. For `verify`, these are plan
violations per C-4.

### C-3 Verification procedure

`flow: quick` reads only `state.md` and returns `status: not-applicable`, with `criteria`
and `subtasks` set to `null` and `violations: []`. A missing `flow:` is full flow
(`rules/contract-phases.md:173-175`). Any other value is `input-invalid`.

Full-flow `verify` reads each applicable input once and reports independent violations in one
result. Report each missing required plan section. Suppress checks that depend on an absent,
duplicated or structurally malformed table. If only a row cell is invalid, suppress checks using
that cell. When a dependency cell is malformed, a dependency is unresolved or a cycle exists,
suppress path-dependent owner, interface and shared-file checks until repaired. If `## Subtasks`
cannot be parsed, `subtasks` is `null` and checks requiring it are suppressed. For an unresolvable
description, suppress its tag, resource-line and file comparisons after reporting
`description-unresolved`. A missing decomposition heading produces `section-missing` for the
heading and suppresses its two subordinate checks. Tags for an invalid or absent table are ignored.
`--allow-pending-interface-questions` allows only valid provisional references under DM-3.
Use it solely when Discovery is running before the `/spec-run` batch gate. Strict verification
after the gate and outside that path requires a resolving invariant for every interface.

### C-4 Violation codes

| Code | Subject | Raised by | Responsible step |
|---|---|---|---|
| `section-missing` | Section name | REQ-27 | `/discovery-decompose` |
| `table-malformed` | Section name | Data Model preamble | `/discovery-decompose` |
| `criteria-absent` | `criteria` | DM-1 | `/discovery-analyze` |
| `criterion-uncovered`, `criterion-unknown`, `criterion-duplicate-row` | Criterion id | REQ-16 | `/discovery-decompose` |
| `withdrawal-unrecorded`, `deferral-invalid` | Criterion id | REQ-19 | `/discovery-decompose` |
| `tag-missing`, `tag-unlisted` | `<subtask> <ref>` | REQ-17 | `/discovery-decompose` |
| `owner-missing`, `owner-invalid` | Criterion id or `interface:<name>` | REQ-18 | `/discovery-decompose` |
| `interface-party-invalid` | `interface:<name>` | DM-3 | `/discovery-decompose` |
| `interface-order-missing` | `interface:<name> <consumer>` | REQ-11 | `/discovery-decompose` |
| `interface-contract-pending`, `interface-contract-unknown`, `interface-question-unknown`, `interface-contract-shared` | `interface:<name>` | REQ-09 | `/discovery-design` (question: batch reconciliation) |
| `shared-file-unordered` | `<path> <id> <id>` | REQ-12 | `/discovery-decompose` |
| `id-unresolved`, `depends-on-malformed`, `graph-cycle` | Unresolved ID, row ID, or cycle members respectively | REQ-14 | `/discovery-decompose` |
| `composite-membership-invalid` | Row ID of the child or inconsistent row | REQ-14 | `/discovery-decompose` |
| `repository-unresolved` | Leaf ID | REQ-12 | `/discovery-decompose` |
| `fix-origin-invalid` | Leaf ID | REQ-44 | `/composite-validation` |
| `description-unresolved` | Subtask id | DM-4 | `/discovery-decompose` |
| `resources-line-invalid` | Subtask id | REQ-20 | `/discovery-decompose` |
| `boundary-row-invalid` | `B-<n>` or `### Boundary Alternatives` | REQ-03, REQ-04, DM-6 | `/discovery-decompose` |
| `economics-line-invalid` | `## Decomposition Decisions` | REQ-05 | `/discovery-decompose` |
| `cell-invalid` | `<section> <row key>` (row key = first cell, or `body`) | REQ-39 | `/discovery-decompose` (a `Contract` cell: `/discovery-design`) |
| `section-duplicate` | Section name | REQ-39 | `/discovery-decompose` |

`interface-contract-pending` covers `pending-design` in either mode and `pending:Q<n>` in
strict mode. `interface-contract-unknown` covers an `INV-<n>` with no corresponding item.
`interface-question-unknown` covers a provisional `pending:Q<n>` that lacks one unique
batch entry. For `interface-contract-shared`, report each row that claims the same resolved
invariant. When `task` is an invalid owner because its criterion is missing from the
design criteria, the responsible step is `/discovery-design`.

For `graph-cycle`, the subject is the affected component's IDs sorted and joined by a single
space. For `shared-file-unordered`, the subject is the path followed by the two leaf IDs in
sorted order. Join other multi-part subjects with one space. Report one violation per distinct
`(code, subject)`.

### C-5 Rule placement, writing and gates

Publish the new contract in on-demand canonical rules using these entry headings. The protection
list remains in the canonical plan protection section
(`rules/contract-spec-phases.md:50-54`). The classifier remains at
`rules/protocol-subtask-classifier.md → ## Autonomous Subtask Classifier` and
`rules/contract-subtask-decomposition.md → ## Decomposition Rules`.

| Rule entry | Source to implement |
|---|---|
| `rules/contract-decomposition-coverage.md → ## Coverage and Interfaces` | DM-1–DM-5, with owner and tag checks. |
| `rules/protocol-decomposition-boundaries.md → ## Structural boundaries` | DM-6 and REQ-33. Add a heading link from the existing contract-subtask-decomposition Decomposition Rules. |
| `rules/contract-decomposition-topology.md → ## Sequential plan order` | DM-10, REQ-11–REQ-14 and REQ-35. |
| `rules/protocol-decomposition-verification.md → ## Verify a decomposition` | C-3, C-4, and the gate and resume rules below. Add linkable subsections for the pre-branch gate and started-record preservation. |

Each occurrence of a format or rule has one source. Use heading citations for consumers.
Add `## Coverage`, `## Interfaces` and explicit protection for `### Boundary Alternatives`
and the `economics:` marker to the existing **`plan.md`:** list. If spec 013 has moved the
list or classifier heading, amend the unique canonical successor using its heading and current
`loads:` contracts. Each new top-level rule stays within the 700-word cap (spec 013 REQ-01 and
Rules and workflows created after this spec). Split an owned rule on an existing subsection boundary,
with its citations and loads updated together, if needed. The rule distribution introduces no
always-on load or legacy alias.

**Writers.** In `workflows/discovery-analyze.md` step 3, ensure each derived acceptance criterion
in all full-flow modes is an assumption item beginning `DC-<n>`. In
`workflows/discovery-decompose.md` steps 1, 4, 5 and 8, read the in-scope criterion sections per
DM-1, add covers tags and the leaf declaration to descriptions, write the new plan tables,
then check their shape. The Interfaces contract starts `pending-design`. In its existing step 5
order guidance, replace only “Describe any shared-file constraints.” with a citation to
`contract-decomposition-topology → ## Sequential plan order`; its required text is
“Express each named shared-file or interface ordering constraint as a `Depends On` edge.”
Keep the existing sentence about unsupported parallel execution. Keep the cross-repository
summary in Execution Strategy as a display derived solely from cross-repository plan edges.
Task-wide Type 3 and composite integration policies stay in that section. Listed composite
integration order alone creates no new dependency edge in either direction. No existing
consumer changes its behavior for a legacy plan.

In `workflows/discovery-design.md` step 3, write one invariant per resolved interface and link
its position in the row. Carry each `task`-owned criterion ID into the design Acceptance Criteria.
Use `pending:Q<n>` only in orchestrated Discovery and ensure one matching question entry.
Step 4 can call decomposition under its existing Guard when it needs coverage changes.
Design edits no covers tag or exclusive-resource line directly. Whenever a description or a
selection-relevant plan cell changes, rerun model selection as currently required
(`workflows/discovery.md:170-174`; `workflows/discovery-select-model.md:242-247`).

#### Started-record preservation

Before any decomposition, design or batch reconciliation writes, compare
its proposed changes with the saved records. A subtask is started when its present plan Status
or any present status field in its progress block differs from `not-started`. The proposal
under this gate preserves every Coverage or Interfaces row naming a started subtask in any
subtask or owner cell, the covers tags and resource declaration in its description, and the
invariant text and ordinal to which a preserved interface row points. An incompatible proposal
stops before writing the affected records and reports a reconciliation blocker naming the row,
subtask or invariant. Existing Guards and protection of status, branch and test history still
apply (`workflows/discovery-decompose.md:155-162`, `:184-193`;
`workflows/discovery-design.md:69-81`).

#### Discovery and pre-execution gates

Both execution entry points require `rules/contract-execution-control.md → ## Execution control → ### Initial execution of a full plan`.
That section loads the verification protocol and its dependencies on the applicable route.
All batch, resume, standalone, and preservation instructions below apply through this mandatory
rule. Preserve the existing workflow files byte-for-byte for the frozen source guard.

After the current task-validator block and before compression or
`discovery: complete`, `workflows/discovery-finalize.md` applies C-1. With configured
`ORCHESTRAIL_HOME`, a readable `$ORCHESTRAIL_HOME/scripts/decomposition.py` and `python3`,
run `python3 -I "$ORCHESTRAIL_HOME/scripts/decomposition.py" verify --task <task-directory>`.
In the pre-batch `/spec-run` Discovery path only, append
`--allow-pending-interface-questions`. Exit 0 continues. Exit 1 or 2 stops with violations and
their owners from C-4, or the input/runtime diagnostic and responsible step for exit 2.
Report unreadable or invalid source inputs at the writer step (specification or state metadata
to analyze, plan/options to their producer); report invocation and internal errors as verifier
failures. Preserve recorded progress. Exit 3 or missing configuration, helper or Python
reports unavailability once and applies the same gate manually. Recovery uses the existing
flow's consistency route (`workflows/discovery-finalize.md:64-87`).

During the `workflows/spec-run.md:160-176` batch path, persist each accepted answer in
`## Task Analysis → ### Assumptions` as
`- Q<n>: <question> → <self-contained resolution> (source: user)` for direct answers or with `(source: delivery <receipt>)` for authorized parent decisions. Expand lettered answers
to the selected option's full meaning, including any user amendments. In the same state update
record `- Interface <name> (Q<n>) — <agreed shape>` for each interface resolved by that question.
Use the exact accepted invariant shape text, including any details needed to stand alone.
Keep the batch entry until these records are saved. If the answer leaves necessary intent
unknown, retain the unresolved question through the existing batch gate.
For parent answers verify the bound receipt, options, authority, answer and rationale against the current delivery before writing or replaying. Retain unresolved stops for missing or conflicting evidence. Reuse saved answers and shapes on resume and allocate new question IDs above those in
recorded answers and the open batch. Write each resolved invariant as
`- Interface <name> — <agreed shape>` using that saved shape verbatim, then bind the row to
its ordinal. Append in Interfaces row order, preserving existing invariant identities. If an
interrupted run already wrote an item for the interface name, reuse it only when one item
with that name records the exact saved shape. Conflicting records stop with a reconciliation
blocker. If the accepted assumption persists but the corresponding batch entry has been cleared,
resumption can recover the answer from its ID without reopening the question.
Before routing a new-contract plan to its first executable step, apply strict verification
in both fresh `/spec-run` Step 1 and the Step 0 resume route
(`workflows/spec-run.md:127-138`). Ask only for unresolved intent, repeat any unfinished
reconciliation from the persisted answers and retry the strict gate. A failed gate never
authorizes execution. Apply the same initial strict check at the start of
`/execution-execute` for a new-contract plan already finalized by Discovery, so standalone
execution cannot start with a provisionally finalized contract. It does not answer questions
or reconcile unfinished batch data. “First” means no saved branch checkpoint or atomic
execution/test progress for the plan. In all paths, a still-pending contract fails the strict verification
gate before branches or subtask execution. Even an empty batch checks newly completed
Discovery strictly. A previously completed legacy plan with none of `## Coverage`,
`## Interfaces`, `### Boundary Alternatives` or `economics:` uses its legacy path with no
new automatic recheck. Presence of any of the new artifacts requires the full contract at the initial gate.
Subsequent execution resumes keep the existing checkpoint rules. Explicit verifier calls
remain available for inspection under C-3.
Archiving preserves Assumptions and Invariants (`workflows/discovery-archive.md:47-55`).

**Composite fixes.** In D8 of `workflows/composite-validation.md`, add the DM-10 provenance
declaration to the new sibling description when its plan carries the new contract. An
orchestrated D8 delta includes the same line in the proposed description. Preserve existing
fix IDs, directory layout, approval and integration checks.

**Template.** Add the DM-5 line under Context and a covers-tag example under Acceptance Criteria
in `templates/subtask-description.md`.

**Preserved anchors.** Keep the existing Type 3 and sequential integration text, `decomposition:
complete`, `## Subtask Progress` initialization, composite block and `children:`, classifier
signals and depth, range-collision algorithm, model-selection checkpoints, existing task
validation and batch stop. Current validator examples are
`scripts/validate-contracts.sh:621`, `:746-839`, `:1991-1994` and `:5464`. Keep current
rule and workflow citation checks (`tests/workflow-instructions.py:20-35`). Maintain the
existing validation suite as a compatibility test, with no new inventory entry.

### C-6 Peer contracts

Shipped producers at 78fac02a are `scripts/context-pack.py:341-342`,
`scripts/controller-step.py:2811-2833` and
`scripts/scoped_verification_engine.py:1642-1664`, `:1707-1711`, `:2500`.
Use current amendments from `rules/contract-task-description.md:80-86`
and phase definitions from `rules/contract-phases.md:22-43`.

| Spec | Contract and boundary |
|---|---|
| 006 (completed) | Usage valuation and opaque leaf identifiers stay in the existing reports and adapters (`scripts/usage_telemetry_report.py:697-714`; `scripts/usage_telemetry_adapter.py:20-24`). DM-9 has no 006 payload. |
| 011 (completed) | Use current paths and headings in the 2026-11-25 migration map. No frozen validator amendment is needed for this additive delivery. |
| 012 (completed) | Compare only through the golden-run process (completed 012, Variant switches and Promotion rule). A comparison holds task, seed, roles, gates and other policy fixed; document the one decomposition-policy difference in `strategy_details` and pin evidence of the actual policy used for each arm. The field is descriptive. This delivery defines no switch or evaluation runner. Follow the completed contract for approved, comparable attempts, its advisory `promote` verdict and the existing calculator. DM-9 can serve as diagnostic evidence for a captured attempt. A different production policy requires a separate owner decision and specification after `promote` (`.ai/specs/completed/012-golden-run-tests.md:376-379`, `:1186-1197`, `:1261-1274`; `docs/GOLDEN-RUNS.md:212`, `:469`). |
| 013 | New or amended rule loads follow its on-demand schema and cap when available (C-5). Deliver independent text and helper tests even without the context meter. |
| 014 | Use Task Contract DM-5 for the leaf description and invariant, and the peer's design-basis rule for workers. The owner may produce `--context-records` by saving stdout of `bash scripts/context-pack.sh verify --packet <stored-packet>` once per digest recorded in leaf notes, using the peer's DM-10 packet store. DM-9 takes DM-8 `digest`, `parts.*.bytes` and DM-11 notes (`.ai/specs/completed/014-task-context-and-reuse.md:992-1014`, `:1050-1072`, `:1082-1090`, `:1305`). |
| 015 | The owner may save stdout of `python3 -I scripts/controller-step.py summary --work W --task T` as `--controller-summary`. Use DM-10 `leaves[<id>].attempts` (`.ai/specs/completed/015-orchestrator-overhead.md:861-866`, `:938-955`, `:1186`). |
| 016 | Artifact observations reach 006 only through its adapter. DM-9 reports no tool-output bytes (`.ai/specs/completed/016-bounded-tool-output.md:1242`). |
| 017 | Read DM-1 per-leaf and per-composite DM-7 records to count scopes and check actions. Reuse its C-3 Markdown conventions and DM-2 `INV-<n>` numbering. The verifier needs no review record and writes none (`.ai/specs/completed/017-scoped-verification.md` (DM-1, DM-2, DM-7, C-3 and row 020)). |
| 018 | The model-selection workflow owns the `effort-input:` record with `quality_floor` and `hard_constraints`. Boundary codes carry no model-effort classification (`.ai/specs/018-reasoning-effort-policy.md:1034`). |
| 019 | Read its DM-2/DM-3 repair ledger prefixes as evidence in DM-9. The repair policy owns slot state, cancellation semantics and validation. DM-9's reservation counts include cancelled reservations (.ai/specs/019-local-repair-and-escalation.md → DM-2, DM-3 and C-10 row 020). |
| 027 | 020 supplies the Coverage and Interfaces rows, covers tags, exclusive-resource declarations, boundary rationale and existing dependency rows. The parallel program consumes these as planning inputs while owning invariant coverage projection, revision-bound graph and claims, critical-path evaluation, admission and stack readiness (`.ai/specs/027-parallel-execution-program.md:63-66`, `:104-119`, `:152-185`). In 027 REQ-01, criterion coverage starts with 020's mapping; the parallel projection adds the invariant evidence. DM-7 is a Discovery verification result. The former 020 DM-8 and parallel readiness have no 020 implementation path. |

### C-7 Acceptance suite

`python3 -I scripts/check-decomposition.py` is a standard-library Python 3.11+ `unittest`
program holding helper fixtures and text assertions from `## Acceptance Criteria`.
The workflow-level cases in AC-08 (interruption and resume) and AC-24 (preservation),
and the delivery diff checks in AC-20 and AC-22, run at task Validation. Run workflow cases
against disposable fixtures using the existing sequential entry points with recorded tool calls
and a snapshot of the relevant files before the attempt. Stop the run before any substantive
work by discarding the fixture when a branch or execution-worker action would be issued. No paid,
published or real-product run is required. It builds fixture task
directories under `tempfile.TemporaryDirectory()`, runs the helper as a subprocess with
`python3 -I`, compares stdout JSON and exit codes, checks repository text contracts by reading
files of the source checkout (resolving rule headings as C-5 states), and exits 0 only when every case passes. It is never called by
`scripts/validate-contracts.sh`, `scripts/sync.sh` or CI defaults. Fixture **F0**: a spec with
items `AC-01`–`AC-03`; `state.md` with `spec_path:`, `flow: full`, `## Phases`,
`## Task Analysis → ### Assumptions`, `## Solution Design → ### Acceptance Criteria` (three
items beginning `AC-01`, `AC-02`, `AC-03`), `## Solution Design → ### Invariants` (two items) and
`## Subtask Progress` with leaf blocks T-01, T-02, T-03a, T-03b and a composite block T-03
(`children: T-03a, T-03b`); `plan.md` with `## Subtasks` (T-02 depends T-01; T-03, T-03a and
T-03b each depend T-02), `## Coverage` (AC-01 → T-01, owner `—`; AC-02 → T-03a, T-03b, owner
T-03; AC-03 → T-02, owner `—`), `## Interfaces` (`token-schema`, producer T-01, consumers T-02,
T-03a, contract `INV-2`, owner T-03a), `### Boundary Alternatives` with B-1 (chosen merge, five
codes) and the `economics:` line; descriptions whose covers tags match exactly these rows (T-03's
composite criteria carry `(covers: AC-02)`; T-01, T-02 and T-03a carry
`interface:token-schema`), explicit target files with no path shared by two leaves, and
`- Exclusive resources: none` in every leaf. The fixture places the specification and the task
under one temporary root as `<root>/.ai/specs/…` and `<root>/.ai/tasks/todo/task-f0/`.

### C-8 Delivery surface

Created: the two helper modules and `scripts/check-decomposition.py`, the four on-demand rule
entries from C-5, and one indexed Accepted ADR for the plan contract. Edited: canonical
protection and subtask decomposition rules, the four Discovery child workflows, `rules/contract-execution-control.md` (mandatory in both execution entry points) and `workflows/composite-validation.md`,
`templates/subtask-description.md`, `.ai/principles/domain.md`, `.ai/adr/index.md`,
`.ai/memory/architecture.md`, `docs/USAGE.md` and `scripts/README.md`. C-5 identifies
the placement rule for any successor produced by spec 013.

## Non-Functional Requirements

| ID | Attribute | Target | Verification |
|---|---|---|---|
| NFR-01 | Offline, no models | The entry and engine import only standard-library modules and none of `subprocess`, `socket`, `urllib`, `http`, `ssl`, `multiprocessing`; the suite may import `subprocess` to run the helper | AC-05 (source scan) |
| NFR-02 | Read-only | Neither command creates, removes or changes files, their bytes, modes or mtimes in either the fixture tree or the isolated helper directory | AC-15 |
| NFR-03 | Determinism | Two runs on the same inputs print identical bytes | AC-15 |
| NFR-04 | Privacy | Stderr lines contain no input file content; DM-9 contains no notes text other than digests and counts | AC-15, AC-17 |
| NFR-05 | Performance | N/A — no runtime target is set: none is measured, and no product runtime budget is defined here | — |
| NFR-06 | Gates G1–G8 | G1: DM-9 file digests and controller task identity; G2/G8: no cost or saving claim (REQ-05, `not_reported`), comparison only through completed 012 (REQ-08); G3: coverage never drops and no review step is removed (REQ-16–REQ-18, C-5 adds no skip); G4: legacy plans readable (REQ-27), unknown is `null` (REQ-26); G5: helper read-only, workflows remain writers (NFR-02, C-5 → Writers); G6: suite RED first, no paid run (C-7, REQ-08); G7: rollback in Notes; G8: no production cap | AC-03, AC-05, AC-17–AC-19 |

## Edge Cases & Failure Modes

| ID | Case | Expected behaviour | REQ |
|---|---|---|---|
| E-01 | Spec has no `## Acceptance Criteria`, discovery-analyze derived `DC-1`, `DC-2` | Criteria `derived`; rows for DC ids required | REQ-15 |
| E-02 | No criteria and no DC ids | `criteria-absent`; finalization stops, responsible `/discovery-analyze` | REQ-15, REQ-23 |
| E-03 | Some spec items have `AC-` ids, others not | Ordinals `SPEC-<n>` for all | REQ-15 |
| E-04 | Duplicate `AC-` ids | Ordinals, `notes` contains `duplicate-ids` | REQ-15 |
| E-05 | `Acceptance Criteria` heading inside a fenced block | Ignored | REQ-15 |
| E-06 | Multi-phase spec, preamble and phase 2 both have criteria, `active_phase: 2` | Both sets in scope; a preamble criterion that belongs to a later phase may be `deferred — phase <K>`; criteria of other phase sections are out of scope and a row for one is `criterion-unknown` | REQ-15, REQ-19 |
| E-07 | Criterion withdrawn by a Description Amendment | `withdrawn — amendment` with id in the amendments section | REQ-19 |
| E-08 | One criterion verified by two top-level leaves, neither depends on the other | With no common composite, use `task` under O-4 or `owner-invalid` | REQ-18 |
| E-09 | Criterion verified only by a composite | owner is the composite under O-3a or `task` under O-4 | REQ-18 |
| E-10 | Interface consumer earlier than producer in the graph | `interface-order-missing` | REQ-11 |
| E-11 | Two leaves share `docs/USAGE.md` with no dependency path | `shared-file-unordered` | REQ-12 |
| E-12 | Two leaves share a path but in different repositories (Type 3 `working_dir`) | No violation | REQ-12 |
| E-13 | Target files contain a directory or glob | Ignore the imprecise claim and compare any other exact files declared by that leaf | REQ-12 |
| E-14 | Cycle T-02 → T-03 → T-02 | `graph-cycle` naming all members of the effective component | REQ-14 |
| E-15 | `Depends On` cell "T-01 (schema)" | `depends-on-malformed` | REQ-14 |
| E-16 | Description directory missing or two match | `description-unresolved` | REQ-17 |
| E-17 | Interface contract still `pending-design` at finalization | `interface-contract-pending`; stop, responsible `/discovery-design` | REQ-09 |
| E-18 | `pending:Q3` under `/spec-run` with batch entry Q3 | Pass in the pre-batch mode. Strict verification reports `interface-contract-pending` until reconciled | REQ-09, REQ-10 |
| E-19 | A chosen split with codes `cheaper-model` | `boundary-row-invalid` | REQ-04 |
| E-20 | No alternative was considered | `None — <reason>` passes; empty reason fails | REQ-06 |
| E-43 | A provisional contract survives interrupted batch reconciliation | Resume from the recorded answer and reapply strict verification before starting execution | REQ-10, REQ-40 |
| E-44 | A new fix targets an existing leaf's file | The fix participates in topology and overhead. Its Discovery-only checks are inapplicable | REQ-12, REQ-20 |
| E-45 | A child depends on its own composite gate | `graph-cycle` in effective sequential prerequisites | REQ-14 |
| E-21 | Plan written before this delivery | Execution/Validation unaffected; `verify` reports `section-missing` | REQ-27 |
| E-22 | `flow: quick` | `not-applicable`, exit 0 | REQ-28 |
| E-23 | Rerun of decomposition after T-01 started | T-01 cells and tags unchanged; required change is a reconciliation blocker | REQ-24 |
| E-24 | Overhead without options and without `verification/` | Unavailable attempts, review aggregates and packet bytes use the separate DM-9 reasons | REQ-26 |
| E-25 | Controller summary lists `T-09` absent from the plan | Exit 2 `summary-mismatch` | REQ-25 |
| E-26 | A review record is malformed | That leaf's `reviews` null, `review-record-invalid:<n>.json` | REQ-26 |
| E-27 | Non-UTF-8 `plan.md` | Exit 2 `input-invalid` | REQ-22 |
| E-28 | Concurrent writer edits `plan.md` while `verify` reads | Workflow verification runs after the single writer stops editing. Concurrent writer synchronization for a manual report is out of scope. Run it on a captured directory (DM-9) | REQ-22 |
| E-29 | Fix-task rows present (after Validation) | Treated as leaves; no row requires them in Coverage | REQ-16 |
| E-30 | Python 3.10 | Exit 3; `/discovery-finalize` applies manual checks | REQ-23 |
| E-33 | `Acceptance criteria` heading in lower case or numbered | Matched (case-insensitive, optional `<digits>. `) | REQ-15 |
| E-34 | Acceptance Criteria section holds a table or paragraph only | One criterion with ordinal id, `notes` contains `unstructured` | REQ-15 |
| E-35 | Batch answer resolves `pending:Q2` | Orchestrator adds the Invariants item and `INV-<n>`, then reruns `verify` | REQ-40, REQ-10 |
| E-36 | Started subtask shares a Coverage row with an unstarted one and a rerun wants to drop the unstarted one | Row frozen; reconciliation blocker | REQ-24 |
| E-37 | Unexpected exception in the engine | Exit 2 `internal-error: <class>`; `/discovery-finalize` stops | REQ-22, REQ-23 |
| E-38 | `## Repair Episodes` present, leaf has no lines | `repairs` zeros | REQ-26 |
| E-31 | `spec_path:` names a missing file | Exit 2 `input-invalid`; `/discovery-finalize` stops (exit 2) | REQ-22, REQ-23 |
| E-32 | Legacy task without `spec_path:` and without `description.md` | Exit 2 `input-invalid` | REQ-22 |
| E-39 | Two review files exist and one has the wrong scope or fails to parse | That subject's aggregate is null, with its first invalid filename | REQ-26 |
| E-40 | One context packet digest appears twice in notes or has competing result records | Count both entries. Identical byte tuples coalesce on lookup; conflicting tuples make the byte aggregate unavailable | REQ-26 |
| E-41 | Resuming with a started interface participant after a proposed Invariants reorder | Preserve the row, its invariant ordinal and text, and its tags. Report a reconciliation blocker before writing if those records would change | REQ-24 |
| E-42 | An explicit option file does not exist or is invalid JSON | C-2 exit 2 without a partial report | REQ-25 |

## Acceptance Criteria

C-7 assigns helper fixtures and text assertions to `scripts/check-decomposition.py` and
designates the workflow-level and delivery-diff checks for Validation. A verifier violation
means exit 1 and a DM-7 `violations` entry with the given code and subject.

- [ ] **AC-01** (REQ-01, REQ-15, REQ-16, REQ-22) — Given F0, when `verify` runs, then it exits 0
  with `status: pass`, `criteria.source: spec-ids`, `criteria.ids: ["AC-01","AC-02","AC-03"]`
  and `violations: []`; given F0 without the AC-02 row, a row `AC-09`, or a second AC-01 row,
  then violations `criterion-uncovered` (`AC-02`), `criterion-unknown` (`AC-09`) and
  `criterion-duplicate-row` (`AC-01`) respectively.
- [ ] **AC-02** (REQ-03, REQ-04, REQ-06) — Given F0 variants where B-1 (chosen merge) lacks
  `compatible-risk`; a chosen split with codes `uncertainty`; a chosen split with code
  `cheaper-model`; a rejected merge with no codes; the section body `None — single module`; the
  body `None —`; when `verify` runs, then results are violation `boundary-row-invalid` (`B-1`),
  pass, violation, violation, pass and violation (`### Boundary Alternatives`) respectively.
- [ ] **AC-03** (REQ-05, REQ-33) — Given F0 without the `economics:` line, with
  `economics: calibrated`, with the line twice, or with the line after the classifier table,
  when `verify` runs, then each yields `economics-line-invalid`. When the delivered text is
  checked, then `## Structural boundaries` prescribes the exact marker and prohibits cost,
  token, probability and duration estimates in plans and descriptions.
- [ ] **AC-04** (REQ-07, REQ-13, REQ-35) — Given the baseline and delivered rules, when their
  classifier bodies are compared, then `## Autonomous Subtask Classifier` is unchanged.
  When Discovery's writing instructions are inspected, then `Depends On` carries each named
  shared-file and interface ordering constraint, the cross-repository summary is derived from
  those edges, and listed composite integration order alone requires no sibling edge. In F0,
  the two children with no dependency between them remain valid.
- [ ] **AC-05** (REQ-08, NFR-01) — Given the delivered tree, when imports are scanned by AST,
  then both helper files use only standard-library modules and neither imports `subprocess`,
  `socket`, `urllib`, `http`, `ssl` or `multiprocessing`. When entry-point references are
  checked, then no validator, sync or CI invokes the helper or suite, only `verify` appears in
  the changed Discovery/batch workflows, and the usage documentation directs alternate policy
  evaluation to the completed golden-run process. The structural rule forbids splitting solely
  for a cheaper model.

- [ ] **AC-06** (REQ-18) — Given F0 variants: AC-02 owner `—`; AC-02 owner `T-01`; AC-02 owner
  `task` with T-03's `AC-02` tag removed; AC-03 listing T-02 and T-01 with owner T-02 (T-01's criteria also tagged `AC-03`);
  AC-02 listing only composite T-03 with owner `—`; the interface owner `T-02` (no dependency
  path from T-02 to T-03a); the interface owner `T-03`; then results are `owner-missing`
  (`AC-02`), `owner-invalid` (`AC-02`), pass, pass, `owner-missing` (`AC-02`), `owner-invalid`
  (`interface:token-schema`) and `owner-invalid` (`interface:token-schema`) respectively.
- [ ] **AC-07** (REQ-17) — Given F0 with the `AC-02` reference removed from T-03a's tag, F0 with
  `(covers: AC-01)` added to a criterion of T-02, and F0 unchanged (T-03 tagged `AC-02` as owner
  only), then the results are violation `tag-missing` (`T-03a AC-02`), violation `tag-unlisted`
  (`T-02 AC-01`) and pass respectively. Removing the otherwise eligible composite owner
  T-03's `AC-02` tag gives only `tag-missing` (`T-03 AC-02`) for that fixture.
- [ ] **AC-08** (REQ-02, REQ-09, REQ-10, REQ-11, REQ-40, REQ-41) — Given F0 variants in
  strict mode with `pending-design`, `INV-3`, or `pending:Q1`, when `verify` runs, then the
  respective violations are `interface-contract-pending`, `interface-contract-unknown` and
  `interface-contract-pending`. Given F0 with `pending:Q1` and one matching question, the
  pre-batch mode passes. Removing or duplicating the question gives `interface-question-unknown`.
  In a two-interface case with both rows pointing to one invariant, both yield
  `interface-contract-shared`. Removing T-02's prerequisite T-01 gives
  `interface-order-missing` for `interface:token-schema T-02`. Listing T-01 as its own
  consumer gives `interface-party-invalid`. When delivery instructions are inspected,
  they require one question entry for a provisional contract, one invariant per answered
  interface and the strict gate before any branch in fresh and resumed execution.
  Given an answered fixture with the invariant appended and its contract updated, strict
  verification passes. At Validation, give the batch a letter-only answer `(a)`, then
  interrupt an orchestrated F0 run after recording the answer and exact shape, after clearing
  the batch, after writing the invariant, after updating the contract, and after a failed
  strict check separately. Resume each fixture and require no branch or execution-worker
  call before a passing strict gate, exactly one invariant with the saved shape verbatim,
  and no repeated request for a persisted answer. A failed strict check still blocks a subsequent resume with no new evidence.
  Standalone execution of a provisional plan stops before starting a worker.
  Repeat for direct user and verified delivery decisions. Require correct provenance, matching receipt and no replay when parent authority is missing.

- [ ] **AC-09** (REQ-12, REQ-44) — Given F0 with T-03a and T-03b both targeting `src/app.py` in the
  same repository, when `verify` runs, then it reports `shared-file-unordered` with subject
  `src/app.py T-03a T-03b`. An additional glob in either leaf's target line preserves that
  diagnostic. Adding T-03a as T-03b's prerequisite, routing the leaf to another repository,
  or replacing the second exact file with `src/` each passes. Listing `./src//app.py` or
  listing the file as one side of a rename still reports the same unordered path.
  A validation fix targeting the same file as a previously delivered leaf passes the
  Discovery checks without resource or dependency declarations for that fix. Given a bare-ID
  D8 child revisiting an existing file, its correct DM-10 declaration likewise exempts it.
  A wrong parent or duplicate declaration reports `fix-origin-invalid`, and a Discovery child
  with a directory slug starting `fix-` and no declaration is still checked. The D8 writer and
  its delta both produce the declaration under C-5. With declared repositories, missing, duplicate, nonexistent or mismatched `working_dir:` and an
  undeclared `Repo` each yield `repository-unresolved`; two valid routes to different
  directories produce no unordered-file violation.
- [ ] **AC-10** (REQ-14) — Given F0 variants with missing dependency T-07, cell `T-01 (schema)`,
  a T-02/T-03 cycle, or T-01 depending on itself, when `verify` runs, then the respective
  topology violations are `id-unresolved` (`T-07`), `depends-on-malformed` (`T-02`),
  `graph-cycle` (`T-02 T-03 T-03a T-03b`) and `graph-cycle` (`T-01`). The cyclic variants produce no
  path-dependent violations. Adding a child to two composite blocks yields
  `composite-membership-invalid` for the child's ID. Given T-03a explicitly depends on its
  own composite T-03, the result contains `graph-cycle` for `T-03 T-03a`; a new external
  leaf depending on T-03 with a valid unique description and resource line passes.

- [ ] **AC-11** (REQ-19) — Given F0 with AC-03 `withdrawn — amendment` (T-02's `AC-03` tag
  removed) and no amendments section, then `withdrawal-unrecorded` (`AC-03`); with
  `### Description Amendments` with `- Amended: withdraw AC-03` under the existing amendment contract, pass. Merely mentioning
  AC-03 in an amendment still yields `withdrawal-unrecorded`; given a multi-phase F0 whose spec has
  AC-01–AC-03 in the preamble's `## Acceptance Criteria`, a `## Phase 1` and a `## Phase 2`
  section without criteria, `state.md` lines `active_phase: 1` and `## Spec Phases` with
  `- phase 1: in-discovery — Core — <dir>` and `- phase 2: deferred — Later — —`, and AC-03
  `deferred — phase 2` (tag removed), with a matching cited phase assignment, passes.
  Missing the assignment, referencing the active phase, a nonexistent phase even if a status
  line names it, or an earlier phase marked deferred each yields `deferral-invalid` (`AC-03`).
- [ ] **AC-12** (REQ-15, REQ-42) — Given spec variants: items without ids (three items); mixed ids;
  duplicate `AC-01`; an `Acceptance Criteria` heading only inside a fenced block with
  Assumptions with two items beginning `DC-1` and `DC-2`; no criteria and no DC ids; a multi-phase spec with
  criteria in phases 1 and 2 and `active_phase: 2`; a heading `## 12. Acceptance criteria`
  with items `AC-01`, `AC-02`; a heading `## Acceptance Criteria` whose body is one paragraph;
  then `criteria` is `spec-ordinals` `["SPEC-1","SPEC-2","SPEC-3"]`; `spec-ordinals`;
  `spec-ordinals` with `notes: ["duplicate-ids"]`; `derived` `["DC-1","DC-2"]`; `none` with violation
  `criteria-absent`; scope `phase 2` with only preamble and phase-2 items; `spec-ids`
  `["AC-01","AC-02"]`; and `spec-ordinals` `["SPEC-1"]` with `notes: ["unstructured"]`; every
  other case has `notes: []`. Given the source withdrawal forms in DM-1 and
  `**AC-14** — Withdrawn` alongside an active item, only the active ID belongs in Coverage.
  With all items withdrawn, the supplied `DC-<n>` items are the derived criteria; without
  them report `criteria-absent`. When the analyzer text is inspected, it writes one
  distinctly labeled assumption item for each criterion derived in full-flow mode.
- [ ] **AC-13** (REQ-20) — Given F0 with T-02's resources line removed, duplicated, or
  `- Exclusive resources: none, port 8080`, then `resources-line-invalid` (`T-02`) each time; with
  `- Exclusive resources: port 8080`, pass.
- [ ] **AC-14** — Withdrawn with REQ-21.

- [ ] **AC-15** (REQ-22, NFR-02–NFR-04) — Given F0, two `verify` runs print identical bytes and
  leave every fixture and temporary helper directory entry unchanged, including bytes, mode and
  mtime for files and no added or removed entries. Apply the same snapshot assertion to
  two `overhead` runs. An unknown option, a repeated
  `--task`, a missing `plan.md` and a non-UTF-8 `plan.md` each exit 2 with empty stdout and one
  stderr line matching C-2 that contains no fixture text; `ast.parse` of
  `scripts/decomposition.py` with `feature_version=(3, 7)` succeeds; running the entry
  in-process with `sys.version_info` patched to `(3, 10, 0)` exits 3 with `unavailable: python`
  before the engine is loaded; and an engine replaced (in a temporary copy) by one raising
  `RuntimeError` exits 2 with `internal-error: RuntimeError`.
- [ ] **AC-16** (REQ-23) — Given the delivered workflows and rules, when the full-flow
  finalization instructions are read, then the C-5 gate precedes compression and completion,
  exits 1 and 2 stop with the C-4 or C-2 diagnostic, and exit 3 and unavailable helper fall back
  to the same manual checks. The only allowance for pending contracts is the pre-batch
  orchestrated path. The canonical verification rule maps every C-4 code to its responsible step.

- [ ] **AC-17** (REQ-25, REQ-26) — Given F0 after execution with a spec 015 DM-10 summary file
  (T-01 attempts 1/1), `verification/reviews/T-01/1.json` (a valid 017 DM-7 `review_record` object, `scope: full-leaf`, two
  checks `executed`) and `2.json` (likewise valid, `scope: finding-led`, one `executed`, one `reused`), T-01 notes with two
  `context-packet:` entries, spec 014 DM-8 records for both digests, a valid composite
  `full-integration` record for T-03, and `## Repair Episodes` holding
  `- T-01.E1 | opened | …`, `- T-01.E1.A1 | reserved | slot local | …` and
  `- T-01.E1 | closed | …` lines, when `overhead` runs with both options, then T-01 shows
  `attempts {"implementer":1,"validator":1}`, `reviews {"records":2,
  "scopes":{"finding-led":1,"full-leaf":1},"checks_executed":3,"checks_reused":1}`, `packets.count`
  2 with per-part byte sums equal to the records, `repairs {"episodes":1,"attempts":{"local":1,
  "escalated":0},"closed":1}`, T-02 shows `repairs` with all zeros, `sources` lists both files
  with their SHA-256 sorted by `input`, and `not_reported` is
  `["cost","tokens","tool_output_bytes"]`. T-03 reports one `full-integration` record.
  Rerunning on identical evidence produces byte-identical stdout with no raw note text.
- [ ] **AC-18** (REQ-26) — Given the same task without options, without `verification/`, with
  no `context-packet:` entries and without `## Repair Episodes`, then every leaf has `attempts`,
  `reviews`, `packets` and `repairs` `null`, `unavailable` holds one entry per leaf and field
  with reasons `controller-summary-absent`, `no-records`, `no-packet-entries` and
  `no-repair-ledger`, `sources` is `[]`, and none of those absent observations is represented as a zero. Given a records file
  missing one digest, `packets.bytes` is `null` with `context-record-missing`; given a summary
  naming `T-09`, exit 2 `summary-mismatch`. A summary with the same leaf IDs and a different
  `task_id` also exits 2 `summary-mismatch`. A malformed explicit option file exits 2 with
  `input-invalid` and empty stdout. A wrong-scope review record at `2.json` makes that subject's
  `reviews` null with `review-record-invalid:2.json`. A duplicate packet digest with conflicting
  counts makes the aggregate bytes null with `context-record-conflict` while preserving the count.
  Invalid, missing and duplicate validation statuses yield null with no-validation-status and expose no raw text.
- [ ] **AC-19** (REQ-27) — Given the archived task 007 and its archived specification under a
  temporary root in their existing relative layout, when explicitly verified the result contains
  `section-missing` for Coverage, Interfaces and Boundary Alternatives, and
  `economics-line-invalid`, with no `criterion-uncovered`. When the updated batch instructions are
  checked, then they preserve the completed legacy path whenever all four new artifacts are
  absent and apply the full contract if any is present. For the legacy fixture, the
  standalone initial execution path and Validation keep their existing behavior without
  requiring any 020 record. AC-08 covers the separate standalone gate for new-contract tasks.

- [ ] **AC-20** (REQ-28) — Given a task with `flow: quick` and no `plan.md`, `verify` exits 0 with
  `status: not-applicable` and `violations: []`; and `rules/contract-quick-flow.md` is unchanged by the
  delivery (`git diff <base> -- rules/contract-quick-flow.md` empty, where `<base>` is
  `git merge-base HEAD main` of the delivery branch; this part is checked at Validation, not by
  the suite).
- [ ] **AC-21** (REQ-29) — Given the delivered tree, then `workflows/discovery-decompose.md`,
  `workflows/discovery-design.md`, `scripts/decomposition.py` and `scripts/decomposition_engine.py`
  contain neither `effort-input` nor
  `quality_floor`, and no DM-7 or DM-9 key contains `complexity`.
- [ ] **AC-22** (REQ-30, REQ-36) — Given the implementation branch, when compared with its
  merge base as in AC-20, then the diff under the frozen validator paths and `tests/` is empty.
  In updated C-5 rules, workflows and templates the only removed baseline line is the one
  containing the shared-file sentence, whose adjacent parallelism sentence remains. All C-5
  anchors remain, and both `python3 tests/workflow-instructions.py` and
  `bash scripts/validate-contracts.sh` exit 0.
- [ ] **AC-23** (REQ-31, REQ-01, REQ-06, REQ-20, REQ-43) — Given the delivered tree, when the contract
  is inspected, then each of C-5's current rule headings resolves uniquely, including the protection list in contract-spec-phases and Decomposition Rules in contract-subtask-decomposition, the
  protected plan list contains both tables, the boundary subsection and marker, and the
  workflows cite their canonical rules. The decompose instructions require the DM-2 table, a DM-3 section with a table or `None`,
  and DM-6,
  analyze requires prefixed `DC-<n>` items, and the subtask template gives DM-4 and DM-5 syntax.
  The merge-code list is defined once.
- [ ] **AC-24** (REQ-24) — When the standalone suite checks the delivered text, then
  decompose, design and batch reconciliation each link to the canonical started-record rule,
  which covers both status sources, all five preserved record categories and the pre-write stop.
  At Validation, run each writer against an authorized disposable F0 rerun where T-01 has a
  started status and the proposed change touches a protected row, covers tag, resource
  declaration, or invariant text/ordinal. Require a blocker naming the affected record,
  no write call targeting it, and byte equality for its owning files (plan, description
  or state). A proposal affecting only unstarted records proceeds under the existing Guard.

- [ ] **AC-25** (REQ-32, REQ-37, REQ-38) — Given the delivered tree, then
  `.ai/principles/domain.md` has vocabulary rows (lines starting `| **<term>** |`) for Spec
  criterion, Coverage, Covers tag, Integration owner, Interface contract and Boundary
  alternative; `.ai/adr/index.md` has a row with status `Accepted` whose title contains
  "decomposition"; `.ai/memory/architecture.md` and `scripts/README.md` contain
  `scripts/decomposition.py`; and `docs/USAGE.md` contains `decomposition.py overhead`,
  `--controller-summary` and `--context-records`.
- [ ] **AC-26** (REQ-39, REQ-18) — Given F0 variants: an `## Interfaces` name `Token_Schema`;
  two rows named `token-schema`; `Contract` `TBD`; a `## Coverage` `Subtasks` cell `T-01 and
  T-02`; owner `T-01` on a withdrawn row with valid amendment and no covers tag; a second `## Coverage` heading; a `## Coverage` header
  `| Criterion | Leaves | Owner |`; owner `task` for AC-01 with the `AC-01` item removed from
  the Solution Design criteria; owner `task` for AC-01 with F0's Solution Design criteria; then results are `cell-invalid` (`## Interfaces Token_Schema`),
  `cell-invalid`, `cell-invalid`, `cell-invalid`, `cell-invalid`, `section-duplicate`
  (`## Coverage`), `table-malformed` (`## Coverage`), `owner-invalid` (`AC-01`) and pass
  respectively. In the otherwise valid withdrawn-owner fixture, the full violation set is
  the single `cell-invalid` for the Coverage row.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01, AC-23 |
| REQ-02 | AC-08 |
| REQ-03 | AC-02 |
| REQ-04 | AC-02 |
| REQ-05 | AC-03 |
| REQ-06 | AC-02, AC-23 |
| REQ-07 | AC-04 |
| REQ-08 | AC-05 |
| REQ-09 | AC-08 |
| REQ-10 | AC-08 |
| REQ-11 | AC-08 |
| REQ-12 | AC-09 |
| REQ-44 | AC-09 |
| REQ-13 | AC-04 |
| REQ-14 | AC-10 |
| REQ-15 | AC-01, AC-12 |
| REQ-42 | AC-12 |
| REQ-43 | AC-23 |
| REQ-16 | AC-01 |
| REQ-17 | AC-07 |
| REQ-18 | AC-06, AC-26 |
| REQ-19 | AC-11 |
| REQ-20 | AC-13, AC-23 |
| REQ-21 | AC-14 (both withdrawn, spec 027) |
| REQ-22 | AC-01, AC-15 |
| REQ-23 | AC-16 |
| REQ-24 | AC-24 |
| REQ-25 | AC-17 |
| REQ-26 | AC-17, AC-18 |
| REQ-27 | AC-19 |
| REQ-28 | AC-20 |
| REQ-29 | AC-21 |
| REQ-30 | AC-22 |
| REQ-31 | AC-23 |
| REQ-32 | AC-25 |
| REQ-33 | AC-03 |
| REQ-34 | Withdrawn (spec 027) |
| REQ-35 | AC-04 |
| REQ-36 | AC-22 |
| REQ-37 | AC-25 |
| REQ-38 | AC-25 |
| REQ-39 | AC-26 |
| REQ-40 | AC-08 |
| REQ-41 | AC-08 |

Every AC names at least one REQ above; AC-01–AC-26 appear as active mappings or recorded withdrawals.

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| New Discovery records increase instruction and packet size | Medium | Medium | Use on-demand rules and concise tables. Report observed packet bytes, and keep savings claims out of the plan. |
| The two verification consumers drift on Markdown parsing or invariant ordinals | Medium | Low | Cite spec 017's parsing and ordinal conventions and pin cases in the offline suite. |
| Ordinal identities shift when a source without explicit IDs changes | Medium | Low | Follow the existing immutable task statement and authorized amendment path (`rules/contract-state-files.md:71-96`). Reconcile before creating work. |
| New tags or dependencies stale model selection | Medium | Medium | Rerun current model selection on a selection-relevant change (C-5). |
| Optional evidence is mistaken for an economic baseline | Medium | Low | Report each unknown explicitly and use the qualified evaluation process for policy comparisons (C-6). |

## Assumptions

- A-01 | Meaning of cost-aware before measurement | Resolved: structural boundaries, observed overhead and no production advice | Source: `.ai/specs/README.md:62-65`, `:94-101` | Reversible: yes
- A-02 | Adoption of another policy | Resolved: separate owner decision and spec after a qualifying golden-run comparison | Source: completed 012, C-6 of this spec | Reversible: yes
- A-03 | Invariants and coverage | Resolved: criterion and interface mapping here, invariant review in existing Validation and spec 017, parallel invariant projection in 027 | Source: `workflows/validation-contract.md:30-34`, C-6 | Reversible: yes
- A-04 | Writer timing | Resolved: decompose writes tags before selection, design links contracts, and authorized scope changes rerun selection | Source: `workflows/discovery.md:170-174`, `workflows/discovery-design.md:69-81` | Reversible: yes
- A-05 | Source intake | Resolved: only in-scope criterion sections supplement Task Analysis | Source: `workflows/discovery-analyze.md:22-28`, `workflows/discovery-decompose.md:23-29` | Reversible: yes
- A-06 | Missing input criteria | Resolved: prefix each derived assumption item with its own `DC-<n>` | Source: `workflows/discovery-analyze.md:34-39`; DM-1 | Reversible: yes
- A-07 | Invariant identity | Resolved: retain the numbered item contract used by spec 017 | Source: `.ai/specs/completed/017-scoped-verification.md` (DM-1, DM-2, DM-7, C-3 and row 020) | Reversible: yes
- A-08 | Interface agreements location | Resolved: one Invariants item with delivery via spec 014 | Source: `.ai/specs/completed/014-task-context-and-reuse.md:1305` | Reversible: yes
- A-09 | Ordering expression | Resolved: use Depends On for every named edge and retain a derived cross-repository display | Source: `workflows/discovery-decompose.md:126-143`, C-5 | Reversible: yes
- A-10 | Joint criterion ownership | Resolved: O-1–O-4 govern the allowed owners | Source: `workflows/validation-contract.md:30-34`, DM-2 | Reversible: yes
- A-11 | Tool form | Resolved: standalone read-only helper and suite | Source: `.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-80` | Reversible: yes
- A-12 | Finalization integration | Resolved: use equivalent manual checks when the optional helper is unavailable | Source: `workflows/discovery-finalize.md:66-77` | Reversible: yes
- A-13 | Legacy plans | Resolved: existing completion is grandfathered, explicit verify uses current checks | Source: `.ai/principles/architecture.md:25-31`, C-5 | Reversible: yes
- A-14 | Decomposition switch or rollback | Resolved: no policy switch, revert source delivery and resume from the last verified checkpoint | Source: `.ai/specs/README.md:100-101`, Notes → Rollback | Reversible: yes
- A-15 | Complexity classification | Resolved: rely on spec 018's own workflow | Source: `.ai/specs/018-reasoning-effort-policy.md:1034` | Reversible: yes
- A-16 | Per-leaf money | Resolved: leave monetary valuation with 006's opaque-ID report | Source: `scripts/usage_telemetry_report.py:697-714`, `scripts/usage_telemetry_adapter.py:20-24` | Reversible: yes
- A-17 | Review evidence | Resolved: read published per-subject records from the task directory | Source: `.ai/specs/completed/017-scoped-verification.md` (DM-1, DM-2, DM-7, C-3 and row 020) | Reversible: yes
- A-18 | Attempt evidence | Resolved: consume a caller-provided 015 summary | Source: `.ai/specs/completed/015-orchestrator-overhead.md:861-866`, `:1186` | Reversible: yes
- A-19 | Packet evidence | Resolved: count digest-bearing note entries and measure bytes from matching verified packet records | Source: `.ai/specs/completed/014-task-context-and-reuse.md:992-1014`, `:1050-1072` | Reversible: yes
- A-22 | Frozen checks | Resolved: preserve anchors and run the inventory unchanged | Source: `.ai/adr/0019-task-unknown-spec-draft-devils-advocate-review.md:68-80`, C-5 | Reversible: yes
- A-23 | Composite children | Resolved: read membership from recorded composite blocks | Source: `rules/contract-phases.md:233-239` | Reversible: yes
- A-24 | Boundary vocabulary | Resolved: retain finite codes and require explanatory evidence | Source: DM-6, existing classifier comparison in `rules/protocol-subtask-classifier.md:67-81` | Reversible: yes
- A-25 | Synthetic arithmetic | Resolved: use the completed 012 calculator | Source: `docs/GOLDEN-RUNS.md:469` | Reversible: yes
- A-26 | Python compatibility | Resolved: optional Python 3.11+ under isolated invocation with a compatible launcher | Source: spec 014 precedent `.ai/specs/completed/014-task-context-and-reuse.md:1093-1096`, C-1 | Reversible: yes
- A-27 | Optional-peer delivery order | Resolved: verifier operates on task artifacts alone, overhead fixtures synthesize absent peers' formats | Source: `.ai/specs/README.md:125-132`, C-6 | Reversible: yes
- A-28 | Recovery after a stop | Resolved: return to the artifact's owner under its existing Guard and rerun stale selection | Source: `workflows/discovery-finalize.md:64-76`, `workflows/discovery.md:170-174` | Reversible: yes
- A-29 | Task integration owner | Resolved: require the criterion or invariant in the task design used for Validation | Source: `workflows/validation-contract.md:30-34`, DM-2 | Reversible: yes
- A-30 | Zero repair counts | Resolved: a present ledger can have no lines for a leaf, while an absent ledger makes counts unknown | Source: spec 019 C-10 row 020 | Reversible: yes
- A-31 | Composite order | Resolved: preserve existing integration policy while opening no extra dependency edges | Source: `workflows/discovery-decompose.md:137-143`, C-5 | Reversible: yes
- A-32 | Parallel boundary | Resolved: preserve human-authored evidence and sequential topology here. Spec 027 alone owns scheduler schema, normalized claims, graph projection, admission and readiness | Source: `.ai/specs/027-parallel-execution-program.md:104-119`, `:152-185` | Reversible: yes
- A-33 | Canonical rule placement | Resolved: publish four on-demand contract entries, preserve the migrated classifier and plan-protection anchors, and use their canonical successors if already split | Source: `docs/audits/2026-11-25-rule-migration-map.md:74-88`, C-5 | Reversible: yes
- A-34 | Provisional interface gate | Resolved: an explicit verifier mode scopes pending contracts to pre-batch Discovery. Strict verification always runs after the applicable batch | Source: `workflows/spec-run.md:160-176`, C-3 and C-5 | Reversible: yes
- A-35 | Concurrency, partial evidence and replay | Resolved: verify after the single writer, measure captured inputs read once, report absent optional observations and preserve incomplete resume state | Source: `.ai/principles/architecture.md:33-38`, DM-9 and C-3 | Reversible: yes
- A-36 | Experiment metadata and activation | Resolved: record the actual policy for each approved arm, since strategy_details is descriptive and 020 offers no activation switch | Source: `.ai/specs/completed/012-golden-run-tests.md:1186-1197`, `scripts/golden_runner.py:656-660`, `:810-815` | Reversible: yes
- A-37 | Dormant source criteria and post-Discovery fixes | Resolved: ignore explicitly withdrawn source items for coverage and exempt later fixes from Discovery-only declarations | Source: DM-1, DM-10, `workflows/validation-create-fixes.md:106-113` | Reversible: yes
- A-38 | Effective readiness for sequential plans | Resolved: reject implicit composite-completion cycles during verification, without storing those implicit edges | Source: `workflows/execution-execute.md:33-38`, `workflows/atomic-validation-close.md:57-69` | Reversible: yes
- A-39 | Audit identity and route | Resolved: bind controller summary to the task directory identity and require declared routes to agree with an existing directory | Source: spec 015 DM-10, `scripts/repo-set.py:448-489` | Reversible: yes
- A-40 | Composite fix provenance | Resolved: use one parent-bound description line for D8 fixes whose IDs do not identify their origin | Source: `workflows/composite-validation.md:126-135`, DM-10 | Reversible: yes
- A-41 | Batch replay | Resolved: persist the expanded answer and exact accepted interface shapes before clearing the batch, and replay them from Assumptions | Source: `workflows/spec-run.md:160-176`, C-5 | Reversible: yes

## Decisions

N/A — autonomous refinement applies the current contracts and records resolutions in Assumptions.

## Clarifications

### Session 2026-11-14

- No question was put to the owner (auto mode under standing authorization). Gaps are resolved
  in A-01–A-31.

### Session 2026-12-20

Reconciled the shipped source locations, delegated answer provenance and invalid status handling. Earlier review remains historical.

### Session 2026-12-02

- In-place autonomous refinement authorized. Current canonical rule paths and ownership
  boundaries with the parallel program were reconciled. No new owner answer was required.

## Open Questions

None. Historical Q-01 about per-leaf repair evidence is withdrawn. Spec 019 exposes the
read-only ledger lines described in DM-9 and C-6.

## Notes

### Implementation hints (nonbinding)

Six plausibly independent implementation subtasks cover (1) criteria/coverage, (2) interface
and local order verification, (3) boundary evidence, (4) the read-only overhead report,
(5) canonical rules, template and workflow gates, and (6) the ADR and operating docs.
Each implementation slice can use deterministic fixtures from C-7. Align the plan inputs with
spec 027 without requiring parallel execution to deliver these contracts.

### Rollback

Revert the delivery commits and synchronize the resolved source guidance if already installed.
Retain plan records as evidence and resume from the last verified checkpoint using the previous
workflow. Finish affected Discovery from decomposition under its existing Guard before starting
execution. Preserve current branch, test and review history.

### Rejected alternatives

- A decomposition policy switch or calibrated cost formula requires qualified comparison evidence
  and a separate owner decision (A-02).
- Coverage written in design would make description tags stale after model selection (A-04).
- Adding a mandatory validation inventory entry conflicts with the standalone contract test
  pattern (A-11, A-22).

### Identifier history

- REQ-01: was "link every AC, invariant and interface obligation to leaves and an integration
  check"; now the Coverage table for spec criteria; invariants are covered per A-03; interfaces
  by DM-3 (REQ-02, REQ-11).
- REQ-02: was "shared decisions stored once in 014's contract"; now the interface contract as
  one Invariants item, delivered by 014 C-8; the blocking clause moved to REQ-09 and REQ-10.
- REQ-03, REQ-04: merge and split rules kept; now checkable code sets (DM-6).
- REQ-05: was "calibrated comparison when available, else structural"; calibrated comparison
  moved to spec 012 (REQ-08, A-02); this spec records `structural-only`.
- REQ-06: decision record kept; the "signals for 04/16" clause is satisfied by
  `/discovery-select-model` (REQ-29); integration owner moved into DM-2/DM-3.
- REQ-07 preserves the canonical task kinds and resume history.

- REQ-08: evaluation kept under spec 012; the "disable advice" clause is moot (A-14).
- AC-01–AC-05 keep their subjects with fixture-level wording; the synthetic sums of previous
  AC-03 moved to spec 012's calculator (A-25). REQ-09–REQ-41 and AC-06–AC-26 are new. Split out
  of compound statements in this refinement: REQ-33 from REQ-05, REQ-34 from REQ-07, REQ-35
  from REQ-13, REQ-36 from REQ-30, REQ-37 and REQ-38 from REQ-32.

- REQ-42 and REQ-43 make the previously implicit criterion and interface writer duties explicit.
  REQ-44 identifies D8 integration fixes whose IDs follow ordinary child numbering.

### Peer follow-up

Use C-6 for the current handoffs. The 020 verification helper publishes no parallel evidence.
Spec 027's plan projection and staged rollout can consume the declared coverage, boundaries and
interfaces once both contracts are available. This refinement created no task or delivery plan.

### Change log

- 2026-12-20 — Reconciled current rule locations, delivery authority and archived verification references.

- 2026-12-02 — current workflow migration, sequential gates and peer handoffs reconciled.
- 2026-11-06 — implementation/state reconciliation (see Source).
- 2026-11-14 — auto-mode refinement into English: requirements made checkable, coverage and
  interface tables, boundary vocabulary, overhead report,
  standalone helper and suite.
- 2026-11-14 — reconciliation with refined peer specs. Spec 017: DM-9 example, AC-17 and the
  `reviews` mapping use the real scope values (`finding-led`, `full-leaf`, `full-task`,
  `full-integration`), cover per-composite records, and cite DM-1, DM-2, DM-7, C-3 and C-6 by id.
  Spec 019: `repairs` cites DM-1 to DM-3 and C-10 and states the read-only use. Spec 011: C-5 "Rule-file names after spec 011" records the successor files and
  resolving checks. Spec 012: C-6 row restates that no switch exists and the `promote` precondition.
  Spec 013: one-line `loads:` statement in C-5. All peer-spec line-number citations replaced by
  section, requirement, data-model or contract ids. No requirement, acceptance criterion or
  assumption id was added, renumbered or removed; no verdict changed.
- 2026-11-14 — independent final review: README and completed-spec 006 citations by heading or id; C-5 and AC-23 name the protected list labelled `**plan.md:**`; DM-9 `repairs` attempt counts include cancelled reservations; repository citations corrected.

## Change Log

- 2026-12-20 — 020-cost-aware-decomposition, D-1 implemented-differently. C-5 and C-8 use the shared mandatory execution rule for initial and resumed routing. Description Amendments and approved issue 1 preserve three frozen source bindings and all entry behavior. The original plan placed these instructions inline.

## Readiness Checklist

| # | Result | Evidence |
|---|---|---|
| 1 | PASS | Goal is one paragraph covering acceptance responsibility, sequential order, structural decisions and observed overhead. |
| 2 | PASS | Out of Scope excludes parallel scheduling, calibrated policy, changed quality gates and legacy backfills. |
| 3 | PASS | Each active REQ has a stable ID and one observable EARS behavior. Withdrawn IDs are retained with their successor scope. |
| 4 | PASS | Traceability maps all 42 active requirements to the 25 active acceptance criteria and back. REQ-21, REQ-34 and AC-14 are recorded withdrawals. |
| 5 | PASS | C-7 designates the standalone and workflow-level cases. Each active criterion has an observable result before implementation. |
| 6 | PASS | NFRs name offline, write-freedom, byte determinism and privacy assertions. Performance is explicitly inapplicable without a measured target. |
| 7 | PASS | DM-1–DM-7 and DM-9–DM-10 define the records, C-1–C-8 define interfaces and lifecycle, and withdrawn DM-8 has a documented owner. |
| 8 | PASS | Explicit source withdrawals, malformed records, incomplete evidence, effective cycles, interruption and legacy inputs have defined outcomes. Manual reporting uses a captured directory under the single-writer contract. |
| 9 | PASS | Assumptions record the resolved scope, data, interaction, audit, integration, naming and validation choices. |
| 10 | PASS | Open Questions has no blocker. |
| 11 | PASS | Source reconciliation maps original ranges to current canonical targets. Peer contracts use named sections and record IDs. |
| 12 | PASS | Terms and entry points follow the current classifier, phase and state contracts. |
| 13 | PASS | Notes define six bounded implementation subtasks. |
| 14 | PASS | Review: 3 rounds, score 100/100, critic: sub-agent, open: none. The compatibility correction received independent review. |

**Verdict: READY FOR DEVELOPMENT.**
