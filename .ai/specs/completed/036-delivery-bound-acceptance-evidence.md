# Delivery-bound acceptance evidence and invariant acceptance criteria

## Source

Owner request of 2026-12-15 (language: Russian, translated), after task 029 could not be
finalized: "Make it so that a criterion can never become stale", then the decision to
accept the combination of (A) acceptance criteria written as invariants and (B) acceptance
evidence bound to the delivery revision. Related evidence: the dry-run of the finalization
helper on task 029 (`composite-incomplete: Composite T-01 lacks current integration
evidence`) and a Linux-container run of the T-01 criteria on the current main.

## Context & Problem

- Finalization verifies each composite's integration evidence through a machine binding
  note `verification: integration <id> subject_digest=… active_children=…`
  (`scripts/finalization_evidence.py:679`). It requires at least one such note and
  requires the last one to equal the binding recomputed now, by strict string equality
  (`scripts/finalization_evidence.py:711-715`).
- The requirement applies whenever the state records `contract-format: exact` or any
  `verification: review|withdrawn|integration` note (`scripts/finalization_evidence.py:683-691`),
  and it is enforced in validation details and in delivery scope
  (`scripts/finalization_evidence.py:788-793`, `scripts/finalization_evidence.py:1459-1460`).
  An archived task whose state holds any such note is not treated as a historical archive
  (`scripts/finalization_evidence.py:782-786`).
- In recorded-repository mode the subject is computed from the composite's recorded branch
  tip or, when the local branch is gone, from the recorded delivery commits proven
  integrated (`scripts/finalization_evidence.py:532-562`, `scripts/finalization_evidence.py:613`).
  In native mode (no repository, branch, base or commit recorded anywhere in the state,
  `scripts/finalization_evidence.py:600-604`) it hashes the working tree instead
  (`scripts/scoped_verification_engine.py:481-490`). It executes no criterion in either mode.
- A composite that records no `branch:` has no recorded revision: `composite_checkout` returns
  no revision for it (`scripts/finalization_evidence.py:539-540`), and the snapshot then reads
  the bytes of the selected files in the current checkout (`scripts/scoped_verification_engine.py:556-566`).
  Its subject therefore drifts whenever those files change.
- Task 029 was validated before this binding existed. It records `base_branch: main` and
  per-leaf branches (`.ai/tasks/todo/task-029-test-suite-optimization/state.md:4`, `:98`),
  so it is a recorded-repository task, but none of its five composite blocks records a
  `branch:` (`.ai/tasks/todo/task-029-test-suite-optimization/state.md:90-93`, `:242-245`,
  `:333-336`, `:594-597`, `:759-762`). Its five composites carry
  `integration-validation: complete` (`.ai/tasks/todo/task-029-test-suite-optimization/state.md:90`,
  `:242`, `:333`, `:594`, `:759`) and the Contract Check is `contract-format: exact`
  (`.ai/tasks/todo/task-029-test-suite-optimization/state.md:1418`), but no composite has a
  `verification: integration` note. The helper therefore blocks finalization with
  `composite-incomplete`.
- The only way the workflows offer to produce the missing note is to run
  `/composite-validation` again, which re-evaluates the criteria on the combined current
  tree (`workflows/composite-validation.md:56`, `workflows/composite-validation.md:103-112`,
  `workflows/composite-validation.md:240`).
- Re-evaluation on a later tree cannot be honest for two kinds of criteria.
  (1) Snapshots of living artifacts: the criterion "prints exactly the ids U-01–U-19"
  (`.ai/tasks/todo/task-029-test-suite-optimization/T-01-sequential-test-runner/description.md:24`)
  is false on the current main, where `bash scripts/run-tests.sh --list` prints 33 units
  (observed 2026-12-15 in an Ubuntu 24.04 container). (2) Delivery-time measurements:
  runs under specific CPython builds, three timed attempts on the reference host, and two
  complete validator runs at different job counts cannot be reproduced on another host.
- Consequence: a task that is validated correctly but finalized later is blocked or must
  be closed by hand, and every future delayed delivery meets the same obstacle.

## Goal

Make acceptance of a delivered task independent of the state of the integration branch
after delivery: acceptance criteria are written so that they either remain true as the
repository evolves or are explicitly pinned to the revision and measurement record they
describe, and finalization accepts the recorded verdict only when it is bound to the
recorded revision, never by re-running criteria. Recorded-repository tasks validated
before the binding existed can be closed through a bounded, owner-approved, visibly
marked retroactive binding that keeps finalization fail-closed.

## Scope

- Authoring rule: three criterion kinds (invariant, pinned, measured), the marker syntax
  for the latter two, and an enforcement check at specification-creation time.
- Finalization of recorded-repository tasks: acceptance of composite integration evidence
  bound to a recorded revision, with no criterion execution at finalization.
- Workflow text: `/composite-validation` (criterion kinds, already-bound evidence), the
  `/finalization` owner confirmation for a retroactive binding, the `/spec-draft` readiness
  gate, and the composite criteria guidance of `/discovery-decompose`.
- Legacy migration: retroactive binding for composites that carry a recorded
  `integration-validation: complete` verdict and no binding, including the helper option that
  computes the binding at an owner-named commit.
- Records: canonical policy text, an ADR, architecture memory and the specification index.

## Out of Scope

- Closing task 029 itself; it follows this specification as a separate invocation.
- Native-mode tasks (no recorded repository): their subject is the working tree, so no
  retroactive binding is offered for them.
- Rewriting, renumbering or editing existing specifications, task descriptions or archived
  records; task descriptions stay immutable.
- Re-verifying any measured criterion, and changing the validator's frozen check inventory
  or the test set.
- Changes to git-rails hook behaviour or to branch and pull-request deletion rules.
- Evidence other than composite integration bindings (leaf review records, contract
  checks).

## Actors & Roles

- Author: writes specifications and task descriptions and marks pinned or measured criteria.
- Validator (`/composite-validation`, `/atomic-validation`): produces and persists the verdict
  and the binding.
- Finalization helper: verifies the binding and reports provenance; never runs criteria.
- Finalization workflow: obtains the owner's confirmation and writes the retroactive entry.
- Owner: approves a retroactive binding for a named task.

## Terminology

| Term | Definition |
|---|---|
| Recorded revision | For a composite that records `branch:`, its combined tip, or the recorded delivery commits proven integrated when the branch no longer exists (`scripts/finalization_evidence.py:532-562`). For a composite without `branch:`, only the full commit that an owner decision names. |
| Revision-bound composite | A composite that records `branch:` and therefore has a recorded revision without any decision. |
| Branchless composite | A composite that records no `branch:`; its native-format subject reads the current checkout and is outside REQ-01 to REQ-03. |
| Selected paths | The helper's selection for a composite: the children's target files, the specification file and the task directory handling already defined at `scripts/finalization_evidence.py:655-668`; unchanged by this specification. |
| Binding | The note `verification: integration <id> subject_digest=… active_children=…` persisted in a composite's notes. |
| Review marker | A state note beginning `verification: review` or `verification: withdrawn`. A `verification: integration` note is a binding, not a review marker. |
| Invariant criterion | A criterion whose truth is a relation to a source of truth that evolves with the repository (for example "the list equals the ids in the test-set definition"). It can be re-verified at any revision. |
| Pinned criterion | A criterion intentionally true at one revision, marked `[pinned @ <revision token>]`; verified at that revision only. |
| Measured criterion | A criterion about a delivery-time measurement, marked `[measured @ <revision token>]` and citing a retained measurement record by path; never re-run. |
| Revision token | A hexadecimal commit identifier of 7 to 40 characters. |
| Retroactive binding | A binding computed after the fact, at a recorded revision, for a composite whose verdict predates the binding format; it carries a provenance suffix and an owner decision. |
| Owner decision | An evidence row of kind `retroactive-binding` (see Data Model), produced only after the owner confirms. |
| Snapshot pattern | Inside an acceptance criterion that is not marked pinned or measured: an enumerated id range matching `\b([A-Za-z]{1,4})-?\d+\s*(?:–|—|-|\.\.|to)\s*\1-?\d+\b` (for example `U-01–U-19`, `AC-01..AC-10`) or a quantity matching `\bexactly\s+\d+\b`. |
| Criterion item | A line beginning `- ` or `* ` (optionally followed by `[ ]` or `[x]`) under `## Acceptance Criteria`, with its indented continuation lines, up to the next `##` heading. Numbered items and tables are not scanned. |
| Criterion marker | Text matching `\[(?:pinned|measured)\s*@[^\]]*\]`. It is well formed only as `[pinned @ <revision token>]` or `[measured @ <revision token>]`. |

## Requirements

- REQ-01: WHEN finalization evaluates a revision-bound composite whose last binding has no provenance suffix, THE SYSTEM SHALL accept the integration evidence if that binding equals the subject computed from the recorded revision, without executing any acceptance criterion.
- REQ-02: WHEN the integration branch advances after delivery without altering the recorded revision, THE SYSTEM SHALL compute the same subject digest for a revision-bound composite as before the advance.
- REQ-03: IF the last binding, with any provenance suffix removed, differs from the subject computed from the recorded revision, THEN THE SYSTEM SHALL block with `composite-incomplete` and the stale-evidence reason.
- REQ-04: THE SYSTEM SHALL define three criterion kinds (invariant, pinned, measured) in the coding principles, with the marker syntax `[pinned @ <revision token>]` and `[measured @ <revision token>]`.
- REQ-05: WHERE a criterion is measured, THE SYSTEM SHALL require its criterion item to contain a repository-relative path to the retained measurement record.
- REQ-06: WHEN `/composite-validation` evaluates a pinned criterion, THE SYSTEM SHALL verify it against its stated revision; WHEN it evaluates a measured criterion, THE SYSTEM SHALL verify that the cited record exists at that revision instead of re-running the measurement.
- REQ-07: WHEN a file in the check scope contains a criterion item with a snapshot pattern and no pinned or measured marker, or a marker with a malformed revision token, THE SYSTEM SHALL fail the instruction check with `<path>:<line>: snapshot pattern in acceptance criterion` or `<path>:<line>: malformed criterion marker`.
- REQ-08: THE SYSTEM SHALL define the check scope as `templates/spec.md` and the files matching `.ai/specs/[0-9][0-9][0-9]-*.md` whose numeric prefix is 036 or higher, and SHALL NOT scan task descriptions, files under `.ai/specs/completed/` or lower-numbered specifications.
- REQ-09: THE SYSTEM SHALL add to the `/spec-draft` readiness gate a check that no criterion item has an unmarked snapshot pattern, and SHALL require the `/discovery-decompose` composite guidance to declare the kind of each integration criterion.
- REQ-10: WHERE a recorded-repository composite records `integration-validation: complete` and `rollup: done`, whose latest integration-validation note begins `integration validation passed`, has no binding of its own and no review marker anywhere in the state, and an owner decision names it, THE SYSTEM SHALL accept as its binding a note equal to the binding computed at the recorded revision followed by the suffix defined under Data Model.
- REQ-11: IF a retroactive binding lacks an owner decision naming the task and the composite, or the decision's subject digest differs from the computed one, or the task is in native mode, or the latest integration-validation note does not begin `integration validation passed`, or a branchless composite's decision names no valid revision, or a branchless composite spans more than one owning repository, THEN THE SYSTEM SHALL block with `composite-incomplete` and the reason `retroactive binding is not authorized`.
- REQ-12: IF the state holds any review marker, THEN THE SYSTEM SHALL reject every retroactive binding in it with the reason `retroactive binding is not authorized`.
- REQ-13: WHEN a retroactive binding is accepted, THE SYSTEM SHALL report it in the `retroactive_bindings` field of the helper's `inspect` and `prepare` results.
- REQ-14: THE SYSTEM SHALL keep every binding written in the current format valid and unchanged in meaning, including a suffix-less binding of a branchless composite, which stays compared by strict equality with the subject computed from the current checkout.
- REQ-15: THE SYSTEM SHALL update the canonical finalization policy, the composite-validation and close workflows, the finalization workflow, the readiness gate, the decomposition guidance, the coding principles, the specification template, an ADR, architecture memory and the specification index to describe the change, and SHALL add the new tests to `scripts/test-coverage-baseline.json` through the runner's baseline procedure.
- REQ-16: WHEN a retroactive binding is accepted at `prepare`, THE SYSTEM SHALL record it in the finalization journal field `retroactive_bindings` with its composite id, decision id, digest and the decision's provenance text.
- REQ-17: WHEN a retroactive binding is accepted, THE SYSTEM SHALL add a trust limitation stating that the composite verdict predates the binding and was not re-verified.
- REQ-18: WHEN the `/composite-validation` Guard finds a binding that matches the current computed subject, THE SYSTEM SHALL report integration as current and SHALL re-run criteria only after the owner's explicit confirmation.
- REQ-19: WHEN the helper reports a composite eligible for a retroactive binding, THE SYSTEM SHALL have the finalization workflow ask the owner, naming the task, the composite ids, the latest integration-validation note of each, the recorded revision (or the commit to bind, with its subject line and commit date), the computed digests and the statement that the earlier verdict is not re-verified, and SHALL write the entry and the owner decision only after an explicit yes.
- REQ-20: WHEN a task holding a retroactive binding is archived, THE SYSTEM SHALL keep its archive audit passing under the same binding rules.
- REQ-21: WHERE a branchless composite is given a retroactive binding, THE SYSTEM SHALL require the owner decision to name a full commit that is reachable from the integration branch and is a descendant of, or equal to, the composite's recorded base, SHALL compute the subject from the selected paths at that commit, and SHALL carry the commit in the suffix.
- REQ-22: WHEN `--composite-subject <id> --composite-revision <full commit>` is run for a branchless composite, THE SYSTEM SHALL print the binding computed from the selected paths at that commit, and WHEN the option is combined with a revision-bound composite or without `--composite-subject`, THE SYSTEM SHALL refuse with a usage error.

## Data Model

- Criterion marker (new text convention, no storage): `[pinned @ <revision token>]` or
  `[measured @ <revision token>]` placed anywhere inside a criterion item; a measured item
  also contains a repository-relative path.
- Retroactive binding note (new, in a composite's `notes:`):
  `verification: integration <id> subject_digest=sha256:<hex> active_children=<ids> provenance=retroactive decision=<decision id>[ revision=<full commit>]`.
  Parsing: the suffix is the trailing text matching
  ` provenance=retroactive decision=[0-9a-f]{32}(?: revision=[0-9a-f]{40})?$`; the text before
  it is the computed binding (five space-separated tokens). `revision=` appears only for a
  branchless composite.
- Owner decision (new evidence row passed in `--evidence` attestations; `prepare` does not copy it
  into the journal's `attestations` dict, which keys one row per kind and demands `source_tips`,
  but persists its fields in the journal list `retroactive_bindings`, whose entries carry the
  composite id, decision id, digest and provenance plus the project root, the task name and, for a
  branchless composite, the revision; see the Change Log, delta D-1):
  `{"kind": "retroactive-binding", "id": <32 lowercase hexadecimal characters>, "project_root": <absolute path>,
  "task_name": <task directory name>,
  "composites": [{"id": <composite id>, "subject_digest": "sha256:<hex>", "revision": <full commit, branchless composites only>}],
  "observed_at": <ISO-8601 UTC>, "provenance": <non-empty text recording the owner's confirmation>}`.
  The decision id is generated by the finalization workflow as a fresh random hexadecimal string.
- Single use: the decision is valid only for the project root and task directory name it
  names, so it survives the move between `tasks/todo` and `tasks/completed`. The helper
  scans the journals under `.ai/context/finalization/*/journal.json` and rejects a decision
  id that appears in the `retroactive_bindings` of a journal whose task name differs (the task
  name of a journal is the final path component of its `task_original`); the
  journal of the same task may repeat it, so a retried finalization works.
- Lifecycle: a retroactive binding stays an ordinary visible note after archival (REQ-20);
  no migration of existing journals.

## Contracts & Interfaces

- Helper `inspect` and `prepare` results: add `retroactive_bindings`, a list of
  `{"composite": <id>, "decision": <id>, "subject_digest": <string>}`; `[]` when none.
  Existing fields are unchanged.
- Matching rule: the last `verification: integration <id>` note of the composite decides.
  Without a suffix it must equal the computed binding exactly. With a suffix the part before
  it must equal the binding computed at the recorded revision and the suffix must be
  authorized by an owner decision.
  A later note without a suffix supersedes an earlier retroactive note.
- Failure contract: `composite-incomplete` with reasons `lacks current integration
  evidence` (no binding), `integration evidence is stale` (digest differs, with or without a
  suffix) and the new reason `retroactive binding is not authorized`.
- `scripts/finalization_evidence.py --composite-subject <id>` keeps its output when called as
  today. A new option `--composite-revision <full commit>` is accepted only together with
  `--composite-subject` and only for a branchless composite; it prints the binding computed
  from the selected paths at that commit. The finalization workflow uses its output for the
  owner decision's `subject_digest` and appends the suffix to it to write the retroactive
  entry; `inspect` computes the same digest from the decision's `revision`.
- For REQ-21 the recorded base is the composite's own `base_commit` when it records one, and
  otherwise the oldest common `base_commit` of its leaves, as `composite_subject` already
  derives it (`scripts/finalization_evidence.py:646-654`); the
  integration branch is the `base_branch` the state records for the owning repository.
  A retroactive binding for a branchless composite supports exactly one owning repository;
  with several, it is not authorized.
- Treatment of notes: `has_review_markers` keeps matching `verification: integration`;
  the review-marker definition above is used only by REQ-10 and REQ-12 and is implemented
  as a separate predicate.
- Instruction check: new tests in `scripts/check-lint-instructions.py` report the two
  messages of REQ-07 and exit non-zero.
- Required anchors, each asserted by that suite: heading `### Acceptance criterion kinds` in
  `.ai/principles/coding.md`; heading `## Criterion kinds` in `workflows/composite-validation.md`;
  heading `## Retroactive binding` in `workflows/finalization.md`; heading
  `## Delivery-bound acceptance evidence` in `rules/contract-git-finalization.md`; the phrase
  `no unmarked snapshot pattern` in `workflows/spec-draft.md`; the phrase `declares its kind`
  in `workflows/discovery-decompose.md`; an ADR row whose title contains `delivery-bound`
  in `.ai/adr/index.md`.

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Fail-closed | Every case without a valid binding or authorized retroactive path blocks | Fixture tests for each blocking reason |
| Determinism | The subject is a pure function of the recorded revision and selected paths | Test advancing the integration branch and recomputing |
| Compatibility | Existing bindings and existing tests keep their meaning | Existing finalization suites unchanged and green |
| No execution | The helper starts no process other than `git` | Test that records every subprocess argv during `inspect` and asserts the first word of each is `git` |
| Coverage | New tests appear in the coverage baseline with no violation | Runner coverage comparison against `scripts/test-coverage-baseline.json` |
| Low false positives | The snapshot check passes on every in-scope file of the repository at delivery | Run the check over the repository and expect no failure |

## Edge Cases & Failure Modes

| Case | Expected behaviour | Req |
|---|---|---|
| Integration branch advances after delivery (revision-bound composite) | Same digest, evidence accepted | REQ-02 |
| Recorded branch deleted after merge | Subject computed from the recorded delivery commits, as today | REQ-01 |
| Child target file differs from the recorded revision | Digest differs, blocks as stale | REQ-03 |
| Active children changed after the binding | Digest differs, blocks as stale | REQ-03 |
| Retroactive binding without a decision | Blocks, not authorized | REQ-11 |
| Decision digest differs from the computed digest | Blocks, not authorized | REQ-11 |
| Decision names another task path or composite | Blocks, not authorized | REQ-11 |
| Decision id already present in another journal | Blocks, not authorized | REQ-11 |
| Native-mode task with a retroactive binding | Blocks, not authorized | REQ-11 |
| Branchless composite, decision without a revision, or a revision not reachable from the integration branch or not a descendant of the recorded base | Blocks, not authorized | REQ-11, REQ-21 |
| Branchless composite with a valid decision revision | Subject computed at that commit, accepted | REQ-21 |
| Latest integration-validation note is not a pass (for example `NEEDS WORK` or `due`) although the header says complete | Not eligible, blocks, not authorized | REQ-10, REQ-11 |
| Retried finalization of the same task repeats a decision id | Accepted | REQ-11 |
| Branchless composite already holding a suffix-less native-format binding | Unchanged: strict equality with the current-checkout subject | REQ-14 |
| Branchless composite spanning more than one owning repository | Retroactive binding not authorized | REQ-21 |
| `--composite-revision` used for a revision-bound composite or without `--composite-subject` | Usage error | REQ-22 |
| Task moved from `tasks/todo` to `tasks/completed` | The decision still matches by project root and task name | REQ-20 |
| State holds any review marker and a retroactive binding | Rejected, native binding required | REQ-12 |
| A native-format binding follows an earlier retroactive note | The later note decides | REQ-03 |
| Nested composite | Each composite needs its own binding; a retroactive note applies per composite id | REQ-10 |
| Composite with `blocker` other than `none`, rollup not done, or latest integration review blocked | Existing checks block before the binding is considered | REQ-10 |
| Spec or task state edited after the decision | Digest unaffected (revision fixed); a changed selected path blocks via mismatch | REQ-03 |
| Selected paths span two repositories | The subject covers every repository, as today | REQ-01 |
| Two composites, one authorized and one not | Blocks naming the unauthorized one | REQ-11 |
| Measured criterion without a record path | Instruction check fails | REQ-05, REQ-07 |
| Measured record path absent at the stated revision | `/composite-validation` reports the criterion unmet | REQ-06 |
| Marker with a malformed token such as `[pinned @ ]` | Instruction check fails | REQ-04, REQ-07 |
| Specification numbered below 036 with a snapshot pattern | Not scanned | REQ-08 |
| Empty `## Acceptance Criteria` | Check passes; the readiness gate rejects emptiness separately | REQ-07 |
| Archived task holding a retroactive binding | Archive audit applies the same binding rules | REQ-20 |

## Acceptance Criteria

- AC-01 (REQ-01, REQ-14): Given a revision-bound composite whose last binding equals the subject computed from its recorded revision, When the finalization helper inspects the task, Then it reports no composite failure and every subprocess it started has `git` as its first word.
- AC-02 (REQ-02): Given a revision-bound composite with a valid binding, When the integration branch gains commits and the helper runs again, Then the computed subject digest is identical to the earlier one and the evidence is accepted.
- AC-03 (REQ-03): Given a composite whose last binding, with any suffix removed, was computed from a different set of selected paths or active children, When the helper inspects the task, Then it blocks with `composite-incomplete` and the stale-evidence reason.
- AC-04 (REQ-04, REQ-05, REQ-07): Given a file in the check scope, When a criterion item has a measured marker without a repository-relative path, or a criterion marker (as defined in Terminology) that is not of the form `[pinned @ <token>]` or `[measured @ <token>]` with a token of 7 to 40 hexadecimal characters, Then the instruction check fails with the matching message and line.
- AC-05 (REQ-06): Given `workflows/composite-validation.md`, When the instruction suite reads it, Then it contains the `## Criterion kinds` anchor and a statement that pinned criteria are verified at their stated revision and measured criteria by their cited record, neither re-run on the current tree.
- AC-06 (REQ-07, REQ-08): Given fixture specifications inside and outside the check scope, When the instruction check runs, Then it fails on an unmarked id range or `exactly <integer>` quantity in an in-scope criterion item and passes the same text in an out-of-scope file and the same text when marked.
- AC-07 (REQ-09): Given the readiness gate and the decomposition guidance, When the instruction suite reads them, Then `workflows/spec-draft.md` contains `no unmarked snapshot pattern` and `workflows/discovery-decompose.md` contains `declares its kind`.
- AC-08 (REQ-10, REQ-13): Given a recorded-repository composite with a recorded complete verdict, no binding, no review marker and an owner decision whose digest equals the computed one, When the helper runs `inspect`, Then it accepts the retroactive binding and lists it in `retroactive_bindings`.
- AC-09 (REQ-11): Given the same composite, When the decision is missing, names another task or composite, carries a different digest, was already used by another journal, the task is in native mode, or the latest integration-validation note is not a pass, Then the helper blocks with `retroactive binding is not authorized`.
- AC-10 (REQ-12): Given a state that holds a review marker, When a composite in it carries a retroactive binding, Then the helper blocks with `retroactive binding is not authorized`.
- AC-11 (REQ-14): Given the existing finalization fixtures that use bindings in the current format, When the existing finalization suites run unchanged, Then they pass.
- AC-12 (REQ-15): Given the delivered change, When the runner compares coverage against the baseline and the instruction suite checks the required anchors, Then no coverage violation is reported and every anchor listed under Contracts exists.
- AC-13 (REQ-16): Given an accepted retroactive binding, When `prepare` creates the journal, Then the journal's `retroactive_bindings` holds the composite id, decision id, digest and provenance text.
- AC-14 (REQ-17): Given an accepted retroactive binding, When the helper result is produced, Then its trust limitations include a statement that the verdict predates the binding and was not re-verified.
- AC-15 (REQ-18): Given `workflows/composite-validation.md`, When the instruction suite reads its Guard, Then it states that a matching binding reports integration as current and that re-running needs explicit owner confirmation.
- AC-16 (REQ-19): Given `workflows/finalization.md`, When the instruction suite reads the `## Retroactive binding` section, Then it names the task, composite ids, digests and the not-re-verified statement as the prompt content and requires an explicit yes before writing.
- AC-17 (REQ-20): Given a task moved to the completed location whose state holds a retroactive binding and whose journal holds a decision naming the same project root and task name, When the archive audit runs, Then it passes.
- AC-18 (REQ-21): Given a branchless composite and a decision naming a full commit reachable from the integration branch and a descendant of the recorded base, When the helper runs `inspect`, Then it accepts the binding computed at that commit, and after a selected file is changed in the checkout following the decision, a second `inspect` returns the same digest and the same accept result; and Given a decision with no revision, an unreachable commit or a commit that is not a descendant of the base, Then it blocks with `retroactive binding is not authorized`.
- AC-19 (REQ-22): Given a branchless composite and a full commit, When `--composite-subject <id> --composite-revision <commit>` is run, Then its printed digest equals the digest `inspect` computes from a decision naming that commit, and the option is refused with a usage error for a revision-bound composite or when `--composite-subject` is absent.
- AC-20 (REQ-14): Given a branchless composite with a suffix-less binding computed from the current checkout, When a selected file then changes and the helper inspects the task, Then it blocks as stale, and with the file restored it accepts.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-02 |
| REQ-03 | AC-03 |
| REQ-04 | AC-04 |
| REQ-05 | AC-04 |
| REQ-06 | AC-05 |
| REQ-07 | AC-04, AC-06 |
| REQ-08 | AC-06 |
| REQ-09 | AC-07 |
| REQ-10 | AC-08, AC-09 |
| REQ-11 | AC-09 |
| REQ-12 | AC-10 |
| REQ-13 | AC-08 |
| REQ-14 | AC-01, AC-11, AC-20 |
| REQ-15 | AC-12 |
| REQ-16 | AC-13 |
| REQ-17 | AC-14 |
| REQ-18 | AC-15 |
| REQ-19 | AC-16 |
| REQ-20 | AC-17 |
| REQ-21 | AC-18 |
| REQ-22 | AC-19 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| A retroactive binding asserts a verdict about a tree that was never re-verified | A wrong delivery is accepted | Low | Owner confirmation per task, visible provenance suffix, rejection when any review marker exists, trust-limitation text, limited to composites with a recorded complete verdict |
| The owner decision row cannot be authenticated by the helper | A forged decision defeats the gate | Low | Follows the existing externally attested model of journal attestations; the row must also match the computed digest and a unique id; the workflow asks the owner interactively before writing |
| The snapshot heuristic misses or over-flags phrasing | Hidden fragile criteria, or authoring friction | Medium | Marker escape hatch; readiness-gate critic covers what the pattern misses; scope limited to new specifications; false-positive test |
| Subject computation depends on integration-branch content for a revision-bound composite | Evidence goes stale after merges | Low | REQ-02 test written first; a failing test selects a design change before implementation; branchless composites need an explicit revision (REQ-21) |
| The owner names a valid but wrong commit for a branchless composite | The binding attests a tree that is not the delivered one | Low | The prompt shows the commit's subject and date; the commit must descend from the recorded base and be reachable from the integration branch; the choice is journaled with its provenance |
| Contract change touches several readers | Drift between workflows and helper | Medium | Update every reader per the contract-change rule; anchor tests |

## Assumptions

- A-01 | Where the criteria-kind enforcement runs | Resolved: a test class in the standalone instruction suite `scripts/check-lint-instructions.py`, not `scripts/validate-contracts.sh` | Source: `.ai/principles/coding.md:70-72` (frozen validator inventory) | Reversible: yes
- A-02 | Which files the snapshot check scans | Resolved: `templates/spec.md` and specifications numbered 036 or higher | Source: owner decision of 2026-12-15 (check at creation plus marked exceptions) and the need not to fail on existing specifications | Reversible: yes
- A-03 | Snapshot pattern definition | Resolved: the two patterns of the Terminology table; other phrasings are left to the readiness gate | Source: best practice, smallest reversible check | Reversible: yes
- A-04 | Revision token form | Resolved: hexadecimal, 7 to 40 characters | Source: revisions recorded in task state use short and full ids | Reversible: yes
- A-05 | Where the owner decision is stored | Resolved: an evidence row passed in `--evidence`, persisted in the journal list `retroactive_bindings` and not in the per-kind `attestations` dict (revised 2026-12-17, delta D-1) | Source: `scripts/finalization_evidence.py:1853` | Reversible: yes
- A-06 | Native-mode tasks | Resolved: excluded; their digest hashes the working tree, so no revision binding exists | Source: `scripts/finalization_evidence.py:600-604`, `scripts/scoped_verification_engine.py:481-490` | Reversible: yes
- A-08 | Branchless composites and native-format bindings | Resolved: native-format bindings of branchless composites keep their tree-based subject and are not changed here; only retroactive bindings gain an explicit revision | Source: `scripts/finalization_evidence.py:539-540` | Reversible: yes
- A-07 | Next ADR number | Resolved: the next unused number after 0047 at delivery time | Source: `.ai/adr/index.md` | Reversible: yes

## Decisions

- D-01 | Finalization accepts recorded evidence bound to a recorded revision and never re-runs criteria | Overrides: none | Rationale: delivery-time measurements cannot be reproduced; post-delivery drift is the regression suite's job | Follow-up: finalization policy text and helper
- D-02 | Retroactive binding with an owner confirmation, a visible provenance suffix, limited to recorded-repository composites with a recorded complete verdict and no review marker | Overrides: none | Rationale: keeps fail-closed behaviour while allowing closure of tasks validated before the format existed | Follow-up: evidence row, helper check, finalization workflow text
- D-03 | Creation-time check plus explicit pinned or measured markers, placed in the instruction suite | Overrides: the request to place the check in `scripts/validate-contracts.sh` | Rationale: the principles freeze that validator's inventory and direct instruction contracts to the standalone suite | Follow-up: none
- Rejected: re-verify criteria on the recorded revision (cannot reproduce measurements, OS-bound suites); exclude legacy tasks from the binding check (weakens the contract silently); warning-only authoring rule (does not prevent recurrence).

## Clarifications

### Session 2026-12-15

- Q: Should finalization re-verify recorded acceptance criteria on the delivery revision or accept recorded evidence bound to it? → A: Accept the recorded evidence.
- Q: How should already delivered tasks without a binding be closed? → A: Retroactive binding with an owner decision.
- Q: How should rule A be enforced and how are intentionally revision-bound criteria marked? → A: A check at creation time plus marked exceptions.

## Open Questions

- OQ-01 | non-blocker | Whether the same retroactive path should cover leaf review evidence in other legacy tasks; this specification covers composite bindings only. Impact: later legacy tasks may need a follow-up.
- OQ-02 | non-blocker | Whether native-format bindings of future branchless composites should also be bound to a revision; this specification leaves them tree-based. Impact: later deliveries without composite branches keep the drift this specification removes elsewhere.

## Notes

- Implementation hint: write the characterization test for REQ-02 before any helper change; if it fails, the subject computation must change before REQ-01 can hold.
- Implementation hint: new tests join the coverage baseline through the runner's baseline procedure.
- Task 029 is the first consumer. Its composites are branchless, so the owner names a commit for each (the integrated main commit recorded for its delivery is the natural candidate); they then receive retroactive bindings after the owner approves them, and its snapshot or measurement criteria are recorded in the task as pinned or measured, not re-run.

## Change Log

| Date | Task | Delta | Class | Edit | Source |
|---|---|---|---|---|---|
| 2026-12-17 | task-036-delivery-bound-acceptance-evidence | D-1 | implemented-differently | Data Model owner decision paragraph and A-05 revised: the decision is persisted in the journal list `retroactive_bindings` (entries add project root, task name and revision) instead of being copied into the journal `attestations` dict; REQ-16, REQ-13 and single-use semantics unchanged | Task state `### Assumptions` (owner decision storage) and `### Decision` (adr 0048); implementation in `scripts/phase-finalize.py` (retroactive-binding rows skipped by `accept_attestations`) and `scripts/finalization_evidence.py` (`record_decisions`) |

## Readiness Checklist

| # | Check | Result |
|---|---|---|
| 1 | Goal is one domain-language paragraph | PASS |
| 2 | Out of Scope names concrete exclusions | PASS |
| 3 | Each REQ has a stable id and one EARS behavior | PASS — REQ-01 to REQ-22 |
| 4 | Every REQ maps to at least one AC and every AC names at least one REQ | PASS — traceability table checked by the critic |
| 5 | Every AC is binary and observable | PASS — AC-01 to AC-20 |
| 6 | Non-functional targets are measurable | PASS — six rows with mechanical verification |
| 7 | Data model and contracts specified | PASS |
| 8 | Error, empty, boundary and concurrency cases covered | PASS — edge table; concurrency is covered by the retried-finalization row and the existing journal lock |
| 9 | Every ambiguity recorded as resolved or open | PASS |
| 10 | No blocker question remains | PASS — OQ-01 and OQ-02 are non-blockers |
| 11 | Every existing-code claim has a verified path:line citation | PASS — citations opened by the critic in rounds 1 to 4 |
| 12 | Terminology matches project definitions | PASS |
| 13 | Scope is feature-sized, plausibly 1–8 subtasks | PASS with a note: it spans the helper, the workflows, one instruction check and the records; a split at the retroactive binding (REQ-10 to REQ-13, REQ-16 to REQ-22) is possible if delivery is staged |
| 14 | Devil's Advocate review passed | PASS — Review: 4 rounds, score 97/100, critic: sub-agent, open: F-25 to F-27 (minor, addressed in the final edit) |

Verdict: READY FOR DEVELOPMENT. Automated readiness is not sign-off; review before implementation.
