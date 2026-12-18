---
status: done
completed_task: task-039-reproducible-completed-task-verification
completed_at: 2026-12-17
---

# Reproducible verification of completed tasks

## Source

Request (2026-12-17, by the project owner, originally in Russian; English translation): "Draft the specification", in answer to a status report that left the completed-task conformance test failing and offered three options (repeat the evidence honestly for tasks 029 and 036, narrow the test, or write a specification for the check). Task statement supplied to the drafting workflow, in English:

> Make validation of completed task directories independent of machine-local finalization journals. Observed 2026-12-17 on macOS: in a fresh worktree `task-029-test-suite-optimization` fails with "Composite T-01 retroactive binding is not authorized" and `task-036-delivery-bound-acceptance-evidence` fails with "Composite T-01 integration evidence is stale" plus "no ## Spec Sync record exists"; in the primary checkout, which holds the journals, 029 passes while 036 still fails with "Composite selected inputs are unavailable: Invalid selected integration path" and the missing Spec Sync record. `bash scripts/validate-contracts.sh` therefore exits 1 and `scripts/sync.sh`, which runs the full validator first, cannot deploy. Options: (1) persist a tracked, immutable finalization attestation per completed task; (2) verify completed tasks against it only and keep re-derivation for active tasks; (3) narrow the completed-task test. Choose and justify one. Deploying the harness is out of scope.

Related delivered work: [036 — delivery-bound acceptance evidence](completed/036-delivery-bound-acceptance-evidence.md) and [037 — persisted composite bindings](037-persisted-composite-bindings.md).

## Context & Problem

- The suite validates every archived task directory with the current task validator: `tests/state-tool.py:5409-5415` iterates `.ai/tasks/completed/*` and requires exit code 0 from `scripts/validate-task.sh`. That test runs inside `bash scripts/validate-contracts.sh`, and `scripts/sync.sh` runs the full validator before deployment and aborts on failure (observed 2026-12-17: the full validator reported 912 passed and 2 failed and ended with "Fix failures before running scripts/sync.sh"; `sync.sh` itself was not run).
- Two different code paths check composite bindings:
  - Finalization path (`phase-finalize.py`): passes the task's journal to `check_composite_bindings` (`scripts/finalization_evidence.py:857`, call at `:1684`). A journal row in `composite_bindings` must equal the binding in the task notes (`:888-892`) and is not re-derived.
  - Validator path (`scripts/validate-task.sh:277-282` runs `finalization_evidence.py <state> --canonical`, whose entry point calls `validation(...)` with no journal at `scripts/finalization_evidence.py:2136-2139`): on a completed task `journal` is `None`, so the journal's `composite_bindings` list is never read; only retroactive decisions are rebuilt, by scanning every local journal (`persisted = archive_audit and evidence is None` at `:1011`, `persisted_decisions(root, task)` at `:1014`).
- Specification 037 therefore fixed the finalization path only. On the validator path a binding without a retroactive suffix is re-derived from the current tree and reported as "integration evidence is stale" (`:921`); a retroactive binding passes only when a local journal of the same task name holds a decision row whose `project_root` equals the current root (`:778`, helper at `:749-794`), the decision id is unused by journals of other tasks (`:716-731`), and, for a branchless composite, the revision is an integrated commit of the owning repository (`:734-746`).
- The persisted rows live only in the machine-local journal `.ai/context/finalization/<id>/journal.json`; the journal id is derived from the absolute project root and the original task path (`scripts/phase-finalize.py:116-118`), and this repository excludes the directory through its Git common-directory exclude file (`.git/info/exclude`, entry `.ai/context/finalization/`). A fresh clone or a worktree has no journal.
- Observed consequence (read 2026-12-17): journals for task 029 (5 retroactive rows, `project_root` of the primary checkout) and task 036 (4 composite rows) exist only in the primary checkout. In a fresh worktree 029 and 036 fail; in the primary checkout 029 passes but 036 still fails because the validator path re-derives its unsuffixed bindings from the tree instead of reading the persisted rows. Task 036 also has `validation: complete` but no `## Spec Sync` record (`scripts/validate-task.sh:283-290`), which is independent of the journal design.
- The finalization helper pins the archived task's exact file inventory: `integrity()` requires the actual file set to equal the original manifest (`scripts/finalization_archive.py:155`), and `finish` calls it before and after setting the completion marker (`scripts/phase-finalize.py:530-548`). A new file inside the task directory would be refused.
- Specification 037 keeps the refusal for a task with no journal: "Given no journal exists for the task, when a selected file changed after the binding was recorded, then the stale composite digest is still refused" (`.ai/specs/037-persisted-composite-bindings.md`, Acceptance Criteria). That refusal must stay for active work.

## Goal

A completed, finalized task is verified the same way in every checkout — fresh clone, worktree or primary — from a tracked record that finalization writes outside the archived task directory, so that the suite no longer depends on a machine-local journal; checks for active tasks stay exactly as strict as today, no evidence is fabricated or back-dated, and the two completed tasks that currently fail (029 and 036) are brought into conformance only through evidence that really exists.

## Scope

- A tracked, immutable finalization record per completed task holding the composite bindings and retroactive-binding rows that the journal persisted.
- Writing the record when finalization finishes, and reading it on the validator path for a completed task.
- A journal-backed export of the same record for tasks finalized before this change, applied to tasks 029 and 036.
- Task 036's missing `## Spec Sync` record, produced through the existing spec-sync workflow as a separately gated deliverable.
- An ADR for the changed trust model, rule text, and tests that pin the behavior.

## Out of Scope

- Deploying the harness (`scripts/sync.sh` is not changed).
- Changing which composites are eligible for a retroactive binding, or the review-marker rule of specification 036.
- Relaxing, skipping or narrowing `test_completed_task_directories_still_conform`, or any check on active tasks.
- Hand-editing integration notes, decisions or `## Spec Sync` text of any completed task, other than the section written by the `/spec-sync` run under REQ-16.
- Persisting any evidence other than composite bindings and retroactive-binding decisions.
- Changing the finalization-path behavior that specification 037 delivered.

## Actors & Roles

| Actor | Allowed action |
|---|---|
| `phase-finalize.py finish` | Writes the record once, after archival and integrity checks, before the completion marker |
| Task validator (`finalization_evidence.py --canonical`) | Reads the record for a completed task; never writes it |
| Project owner | Runs the export for a pre-existing completed task with `--authorize`, attesting that the journal is the genuine one for that task |

## Terminology

| Term | Definition |
|---|---|
| Completed task | A directory directly under `.ai/tasks/completed/` whose Phases section holds exactly one `- finalization: complete` line (`scripts/finalization_evidence.py:996-1002`) |
| Journal | The machine-local `journal.json` of one task (`scripts/phase-finalize.py:116-118`) |
| Finalization record | The tracked file defined in the Data Model; a copy of the journal's persisted binding rows |
| Binding | The text `subject_digest=sha256:<hex> active_children=<ids>` of the last `verification: integration <id>` note (`rules/contract-git-finalization.md:49-55`) |
| Active task | Any task not under `completed/` or without the completion marker |
| Validator path | `scripts/validate-task.sh` → `finalization_evidence.py <state> --canonical` |

## Requirements

- REQ-01: THE SYSTEM SHALL store each finalization record at `.ai/finalization-records/<task-name>.json`, outside the archived task directory.
- REQ-02: WHEN `phase-finalize.py finish` has passed its integrity checks for a task, THE SYSTEM SHALL write the record before it sets `- finalization: complete`.
- REQ-03: IF writing the record fails, THEN `finish` SHALL fail and leave the completion marker unset.
- REQ-04: THE SYSTEM SHALL keep a record immutable: a second write whose `task_name`, `composite_bindings` and `retroactive_bindings` equal the stored ones leaves the bytes unchanged, including the original `recorded_at`, `journal_revision` and `origin`, and a second write whose rows differ is refused. THE SYSTEM SHALL create the file atomically (temporary file in the same directory, then exclusive link or rename that never replaces an existing record).
- REQ-05: WHEN the validator path verifies a completed task and a record exists for it, THE SYSTEM SHALL take its persisted composite bindings from the record's `composite_bindings` rows and its persisted retroactive decisions from the record's `retroactive_bindings` rows.
- REQ-21: WHEN the validator path checks an unsuffixed binding of a completed task that has a record, THE SYSTEM SHALL NOT re-derive the binding from the current tree.
- REQ-22: WHEN the validator path checks a record-backed retroactive binding, THE SYSTEM SHALL derive the binding at the row's pinned revision and require it to equal the note's digest (`scripts/finalization_evidence.py:912-921`).
- REQ-23: WHEN a record's `composite_bindings` row carries `retroactive: true`, THE SYSTEM SHALL omit that row from the composite bindings it supplies and SHALL check the composite through the matching `retroactive_bindings` row only.
- REQ-06: WHEN the validator path checks a record-backed retroactive row, THE SYSTEM SHALL require the row's `task_name` to equal the task directory name and SHALL NOT compare any machine path.
- REQ-07: WHEN the validator path checks a record-backed retroactive row, THE SYSTEM SHALL refuse a decision id that another task's record or any local journal of another task already holds.
- REQ-08: WHEN a record-backed retroactive row names a revision, THE SYSTEM SHALL apply the existing `revision_in_integration` check (`scripts/finalization_evidence.py:734-746`) unchanged: the single owning repository, its `base_branch` from the task's `state.md` and the composite's snapshot base `entry['base']`; a composite with several owning repositories is refused as today. The predicate stays unchanged; the caller adds the diagnostic by probing the revision and the base branch separately when it returns false, and THE SYSTEM SHALL refuse with a reason naming the missing commit or branch when the checkout lacks either.
- REQ-09: IF a local journal of the task holds retroactive decision rows and the record's `retroactive_bindings` rows for that task differ from them, THEN THE SYSTEM SHALL refuse with `composite-incomplete` naming both sources. The comparison treats each side as an unordered set of rows without the journal's `project_root`; a journal with no retroactive rows does not conflict, and journal composite rows are not compared with the record (the record supplies them).
- REQ-10: IF a completed task has composite bindings but neither a record nor a journal, THEN THE SYSTEM SHALL refuse with the existing reason and add "no persisted record exists".
- REQ-11: WHILE a task is active, THE SYSTEM SHALL ignore any record and keep re-deriving and refusing stale digests as before.
- REQ-12: IF a record row's binding differs from the binding in the task's last integration note, or a retroactive row's digest or decision differs from the note's provenance suffix, THEN THE SYSTEM SHALL refuse with `composite-incomplete`.
- REQ-13: WHEN the owner runs the export subcommand for a completed task that has no record, THE SYSTEM SHALL write a record with `origin: exported` built only from the explicitly named journal's rows.
- REQ-14: IF the named journal's `task_original` basename differs from the task name, or `complete` is not true, or it holds no composite or retroactive rows, THEN THE SYSTEM SHALL write nothing and exit 1 with the reason.
- REQ-15: THE SYSTEM SHALL write an exported record only when its rows already satisfy REQ-12 against the task's notes.
- REQ-16: WHEN the owner's `/spec-sync` run for task 036 completes, THE SYSTEM SHALL hold a `## Spec Sync` section in task 036 with the fields `sync`, `synced_at`, `deltas` and `spec` that this run wrote, recording any delta it found. Editing the archived `state.md` for this purpose is permitted; the implementation shall confirm that `integrity()` (`scripts/finalization_archive.py:155`) still passes afterwards.
- REQ-17: IF the `/spec-sync` run for task 036 finds a failed acceptance criterion, THEN THE SYSTEM SHALL stop and report it without writing the section.
- REQ-19: WHEN `finish` or `export-record` writes a record, THE SYSTEM SHALL report its path as an untracked file for the owner to commit and SHALL run no Git write command; the record is written whether or not the working tree is otherwise dirty.
- REQ-20: WHEN delivery closure derives its eligible paths for a finalized task, THE SYSTEM SHALL include the task's record path as an addition, taking the path and its SHA-256 from the `finalization_record` field of the accepted `finish` result, so that the record reaches the integration branch with the archive move; closure SHALL refuse when the file's digest differs from that value. A `finish` result without the field adds no record path.
- REQ-18: THE SYSTEM SHALL define the record, its precedence and the active-task rule once in `rules/contract-git-finalization.md` and record the trust-model change in a new ADR indexed in `.ai/adr/index.md`.

## Data Model

New file `.ai/finalization-records/<task-name>.json` (tracked, additive):

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | integer | `1` |
| `task_name` | string | Basename of the archived task directory |
| `origin` | string | `finish` or `exported` |
| `journal_revision` | string | 64-hex SHA-256 of the journal bytes the rows came from, hashed after the integrity checks pass; informational, format-checked only |
| `recorded_at` | string | ISO-8601 with timezone, not in the future; informational |
| `composite_bindings` | array | Rows `{composite, binding[, retroactive]}` as in the journal (`scripts/finalization_evidence.py:2086`) |
| `retroactive_bindings` | array | Rows `{composite, decision, subject_digest, revision, provenance, task_name}`; the journal's `project_root` is not stored |

Existing journal lists keep their shape. A task with no record keeps its current behavior (REQ-10). The task directory content is unchanged, so `integrity()` (`scripts/finalization_archive.py:155`) is unaffected.

## Contracts & Interfaces

- `finish` output names the record path and carries `finalization_record: {path, sha256}`; `closure_delta` (`scripts/delivery_closure.py:106`) reads it, adds the path as an addition `Change(path, None, blob)` after the digest check, and treats a result without the field as having no record. If the record write fails, `finish` fails (REQ-03).
- A record that is unparseable, has an unknown `schema_version` or a `task_name` other than its directory name is refused by the validator with `composite-incomplete` and the reason "record is unreadable".
- The validator prints which source supplied each row class: composite bindings come from `record` or `tree` (re-derived); retroactive decisions come from `record` or `journal`.
- Export is a new `phase-finalize.py` subcommand `export-record <task> --root <root> --journal <path> --authorize`; `--authorize` is passed by the owner and attests that the named journal is the genuine one for the task. It exits 1 with a reason when REQ-14 conditions hold, and 0 with the written path otherwise.
- Failure vocabulary stays `composite-incomplete` with the existing reasons plus: "no persisted record exists", "journal and record rows differ", "revision is not present in this checkout".

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Reproducibility | The validator gives the same verdict for a completed task in a clone with no journal directory and in the primary checkout | Acceptance test validates tasks 029 and 036 in a temporary clone that lacks `.ai/context/finalization` |
| Immutability | A record cannot be changed after creation | REQ-04 test |
| Compatibility | `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py` and `scripts/check-finalization-workflow.py` pass without edits to their existing assertions | Run the three scripts |
| Cost | One record read per completed task, plus one read of each other record only when the task has retroactive rows (single-use scan, REQ-07), cached per validator run: at most N+1 record reads for N records | Inspection of the implementation and a read-count test |
| Language | Record, rule text and ADR are English | `validate-task.sh` language check (`scripts/validate-task.sh:296-299`) |

## Edge Cases & Failure Modes

| Case | Expected behavior | REQ |
|---|---|---|
| Journal missing, record present | Record supplies rows | REQ-05 |
| Journal retroactive rows and record retroactive rows differ | Refuse, name both | REQ-09 |
| Working tree dirty when `finish` writes the record | Record is still written and reported as untracked | REQ-19 |
| `/spec-sync` refuses an archived task | Stop and report; no `## Spec Sync` section is written | REQ-16 |
| Neither source | Refuse with the "no persisted record exists" reason | REQ-10 |
| Active task with a stray record | Record ignored | REQ-11 |
| Record row differs from the notes | Refuse | REQ-12 |
| Record holds a composite row with `retroactive: true` | Row is omitted from the composite bindings; the matching retroactive row decides; missing match refuses | REQ-23 |
| Retroactive row whose revision is absent from the clone or whose base branch ref is missing | Refuse, name the missing object | REQ-08 |
| Decision id also present in another task's record | Refuse | REQ-07 |
| Export with a journal of another task | Write nothing, exit 1 | REQ-14 |
| Export with `complete: false` or no rows | Write nothing, exit 1 | REQ-14 |
| Export run twice | Second run is a no-op if identical, refused if different | REQ-04 |
| Record write fails inside `finish` | Marker not set; rerun reconciles | REQ-03 |
| Concurrent `finish` or `export-record` for one task | Atomic exclusive creation (REQ-04): one writer creates the file, the other follows the identical-rows or refusal rule; the validator never sees a partial file | REQ-04 |
| Rerun after a failed write, or a second export | Rows equal: bytes unchanged, original `recorded_at` kept | REQ-04 |
| Record unreadable or unknown `schema_version` | Refuse as "record is unreadable" | REQ-12 |
| `/spec-sync` for 036 finds a failed criterion | Stop and report | REQ-17 |

## Acceptance Criteria

- AC-01 (REQ-01, REQ-02, REQ-03): Given a task finished by the helper, when `finish` returns, then `.ai/finalization-records/<task-name>.json` exists, it was written before the marker line appeared, the archived task directory holds no new file and `integrity()` passes; given a forced write failure, then the marker is not set.
- AC-02 (REQ-04): Given an existing record, when a write with different rows is attempted, then it is refused and the file bytes are unchanged; with identical rows the bytes are unchanged; given two concurrent creations, then exactly one file results and it is complete; given an unreadable record or an unknown `schema_version`, then no write replaces it.
- AC-03 (REQ-05, REQ-06, REQ-21): Given a completed task with a record whose rows equal its notes, and no journal, when `validate-task.sh` runs from a different absolute root than the original, then the check "Validation evidence conforms to the finalization contract" passes, and it still passes after a file selected by one of its composites is changed in the clone, which proves an unsuffixed binding is not re-derived from the tree.
- AC-14 (REQ-23): Given a completed task whose record holds a composite row with `retroactive: true` and its matching retroactive row, when `validate-task.sh` runs with no journal, then that check passes; given the matching retroactive row removed, then it fails with `composite-incomplete`.
- AC-13 (REQ-12): Given a completed task with a record in which one binding, digest or decision differs from the notes, when `validate-task.sh` runs, then that check fails with `composite-incomplete`; given an unparseable record or an unknown `schema_version`, then it fails with "record is unreadable".
- AC-04 (REQ-07, REQ-08, REQ-22): Given a record-backed retroactive row, when its decision id also appears in another task's record, or its revision is missing from the clone, or the binding derived at the pinned revision differs from the note's digest, then the check fails naming the cause; otherwise it passes.
- AC-05 (REQ-09, REQ-10): Given a journal and a record whose retroactive decision rows differ, then the check fails naming both; given neither, then it fails with the existing reason plus "no persisted record exists".
- AC-06 (REQ-11): Given an active task with a stale composite digest and a stray record, when the validator runs, then it fails with the same message as before this change.
- AC-07 (REQ-13, REQ-14, REQ-15): Given a completed task without a record and its genuine journal, when `export-record` runs with `--authorize`, then a record with `origin: exported` is written only if its rows equal the notes; given a journal of another task, an incomplete journal or one without rows, then nothing is written and the exit code is 1.
- AC-08 (REQ-13, REQ-15): Given the exported records for tasks 029 and 036, when `bash scripts/validate-task.sh` runs for each in a temporary clone of this repository that has local branch `main` checked out (the base branch recorded in both states) and no `.ai/context/finalization`, then the output has no `[FAIL] Validation evidence conforms to the finalization contract` line for either.
- AC-09 (REQ-16, REQ-17; manual gate, verified after the owner's `/spec-sync` run for 036): Given task 036 after a completed `/spec-sync`, then `scripts/validate-task.sh` reports no `[FAIL] the spec was reconciled after validation` line for it; given a failed criterion, then no `## Spec Sync` section is written and the defect is reported.
- AC-10 (REQ-18): Given the change, then `rules/contract-git-finalization.md` contains one definition of the record and `bash scripts/validate-contracts.sh` passes the instruction-lint and ADR-index checks.
- AC-12 (REQ-19, REQ-20): Given `finish` or `export-record` has written a record, then its output names the path, `git status` lists it as untracked, and no Git write command ran; given a finalized task, then the closure delta lists the record path as an addition with the digest reported by `finish`, and closure is refused when the file's digest differs; given a `finish` result without `finalization_record`, then the delta lists no record path.
- AC-11 (all REQ; names `test_completed_task_directories_still_conform` among the tests it runs): Given the completed change, when `bash scripts/validate-contracts.sh` runs, then `test_state_tool_acceptance` passes.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-01 |
| REQ-03 | AC-01 |
| REQ-04 | AC-02 |
| REQ-05 | AC-03 |
| REQ-06 | AC-03 |
| REQ-07 | AC-04 |
| REQ-08 | AC-04 |
| REQ-09 | AC-05 |
| REQ-10 | AC-05 |
| REQ-11 | AC-06 |
| REQ-12 | AC-13 |
| REQ-13 | AC-07, AC-08 |
| REQ-14 | AC-07 |
| REQ-15 | AC-07, AC-08 |
| REQ-16 | AC-09 |
| REQ-17 | AC-09 |
| REQ-18 | AC-10 |
| REQ-19 | AC-12 |
| REQ-20 | AC-12 |
| REQ-21 | AC-03, AC-08 |
| REQ-23 | AC-14 |
| REQ-22 | AC-04, AC-08 |
| all | AC-11 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| A tracked record is self-asserted, unlike a machine-local owner-attested journal | Weaker trust anchor for retroactive bindings | Medium | Deliberate and recorded in the ADR (REQ-18); rows must equal tracked notes (REQ-12, REQ-15); export requires the owner's `--authorize` and a genuine journal (REQ-14) |
| 036's persisted rows do not satisfy its notes | AC-08 cannot pass for 036 | Medium | Stop and report; hand-editing notes is out of scope |
| A fresh clone lacks the revision or base branch | Retroactive checks refuse | Low | REQ-08 names the missing object; clones of this repository carry `main` |
| Changing `finish` regresses finalization | Every future task is affected | Medium | Compatibility NFR: three finalization suites run unchanged |
| `/spec-sync` for 036 finds divergences | Spec 036 text changes | Low | The spec-sync workflow records deltas; REQ-17 stops on a failed criterion |

## Assumptions

- A-01 | Gap: which of the three offered options | Resolved: tracked record verified for completed tasks (options 1 and 2 combined), re-derivation kept for active tasks; option 3 rejected | Source: the request forbids weakening checks and fabricating evidence; spec 037 keeps the no-journal refusal for active work | Reversible: yes
- A-02 | Gap: record location | Resolved: `.ai/finalization-records/<task-name>.json`, outside the task directory | Source: `integrity()` pins the task file inventory (`scripts/finalization_archive.py:155`) | Reversible: yes
- A-03 | Gap: whether the journals for 029 and 036 are intact | Resolved: both exist in the primary checkout with rows (read 2026-12-17) | Source: direct read of `.ai/context/finalization/*/journal.json` | Reversible: yes
- A-04 | Gap: owner authority for the export | Resolved: the owner delegated the decision ("decide yourself", originally in Russian) on 2026-12-17 for task 029's authorization; the export copies only rows that already exist and adds no decision | Source: owner message of 2026-12-17 | Reversible: yes
- A-05 | Gap: how the export identifies the task in a journal | Resolved: `task_original` basename equals the task name and `complete` is true | Source: journal fields observed 2026-12-17 (`task_original`, `task_current`) | Reversible: yes
- A-06 | Gap: whether `project_root` is kept in records | Resolved: dropped; the row's `task_name` binds it to the task, because a machine path cannot hold in another checkout | Source: best practice | Reversible: yes
- A-08 | Gap: whether the revision in task 029's retroactive rows is reachable in a clone | Resolved: revision `6ca28cf6e4dca31b2ca988ee7e020b0f5105b9dd` is an ancestor of `main` in this repository (checked 2026-12-17) and both task states record `base_branch: main` | Source: `git merge-base --is-ancestor` and task states | Reversible: yes
- A-09 | Gap: whether `/spec-sync` accepts a task under `completed/` | Resolved: `workflows/spec-sync.md` states no location restriction (its only archive reference is following archive pointers, line 46) and task 036's `spec_path:` already points into `.ai/specs/completed/`; a refusal at run time is still a stop-and-report under REQ-16 | Source: `workflows/spec-sync.md`, `.ai/tasks/completed/task-036-delivery-bound-acceptance-evidence/state.md:1` | Reversible: yes
- A-10 | Gap: authority to export task 036's journal | Resolved: A-04 covers task 029 only; the `--authorize` run for task 036 needs a fresh owner decision at delivery time, and the delivery parent stops there if it has none | Source: A-04 scope | Reversible: yes
- A-11 | Gap: whether 036's journal rows equal its notes | Resolved: not verified when drafting; REQ-15 refuses the export if they differ and the Risks row covers it | Source: review finding | Reversible: yes
- A-07 | Gap: tracking of the new directory | Resolved: tracked, like `.ai/tasks/completed` (`git ls-files` lists it); no ignore rule matches `.ai/finalization-records/` | Source: direct check 2026-12-17 | Reversible: yes

## Decisions

- D-01 | Persist a tracked finalization record and verify completed tasks from it on the validator path | Overrides: none | Rationale: the only option that makes completed-task verification reproducible without weakening checks | Follow-up: ADR and rule text (REQ-18)
- D-02 | Store the record outside the task directory | Overrides: none | Rationale: the archived task's file inventory is pinned by `integrity()` | Follow-up: none
- D-03 | `export-record` refuses journal rows that the task notes do not use | Overrides: none | Rationale: an exported record must reflect the whole journal; a silent partial export would hide rows | Follow-up: rule text states the refusal — it hides real defects such as 036's missing Spec Sync and future drift. Rejected: keeping journal-only evidence — it ties a repository-wide test to one machine. Rejected: a record inside the task directory — `finish` would refuse it.
- Subtask split (hint for decomposition): (1) record writer in `finish`, (2) record reader and precedence on the validator path, (3) export subcommand, (3b) record path in the closure delta (`scripts/delivery_closure.py:106-192` derives the eligible paths from the `finish` result and checks each digest), (4) rule text and ADR, (5) exports for tasks 029 and 036, (6) `/spec-sync` for task 036 as a separate gated step.

## Clarifications

### Session 2026-12-17

- Q: Which design should the specification choose? → A: The request delegated the choice to the specification; resolved as D-01 and A-01.
- Q: Who authorizes exporting the evidence for task 029? → A: The owner delegated it on 2026-12-17; recorded as A-04.

## Open Questions

- OQ-1 (proposed by spec-sync 2026-12-17; source: task-039 state, T-08 known limitation): REQ-16 says the implementation shall confirm that `integrity()` still passes after the `## Spec Sync` edit of task 036. The delivered run recorded that the local journal integrity sub-checks (original state hash, spec hash) report a change after the edit, which the edit itself causes; the journal has no consumer after archival. Decide whether REQ-16 should be amended to drop or narrow that confirmation, or whether the journal should be refreshed.
- OQ-2 (resolved 2026-12-18 by owner decision, see D-03): `export-record` keeps refusing a journal that holds surplus rows beyond the notes; the stricter reading of REQ-14 and REQ-15 is approved.

## Notes

- Hint (nonbinding): pass the record's composite binding rows to `check_composite_bindings` as a synthesized `journal` dictionary holding only `composite_bindings`, and pass the retroactive rows only through the `evidence` argument in the shape `persisted_decisions` returns (`scripts/finalization_evidence.py:797-818`). Rows flagged `retroactive: true` stay out of the synthesized journal (REQ-23). Do not put a `retroactive_bindings` list in the synthesized journal: that takes the persisted-row branch, which skips the pinned-revision derivation, `revision_in_integration` and the single-use scan that REQ-07, REQ-08 and REQ-22 require. The AC-04 test must be written first and must fail against such a naive synthesis.
- The first test to write fails today: validate task 036 in the primary checkout with its journal present and observe the "Invalid selected integration path" failure.

## Readiness Checklist

READY FOR DEVELOPMENT (automated readiness is not sign-off; review before implementation).

| # | Check | Result |
|---|---|---|
| 1 | Goal is one domain-language paragraph describing the outcome | PASS — one paragraph |
| 2 | Out of Scope names concrete exclusions | PASS — six exclusions |
| 3 | Each REQ has a stable id and one EARS behavior | PASS — REQ-01 to REQ-23 |
| 4 | Every REQ maps to at least one AC and every AC names a REQ | PASS — Traceability table covers REQ-01 to REQ-23 and AC-01 to AC-14 |
| 5 | Every AC is binary and observable | PASS — each names the validator line, exit code or file state |
| 6 | Non-functional targets are measurable or N/A | PASS — five attributes, each with a verification |
| 7 | Data model and contracts are specified | PASS — record schema, subcommand and failure vocabulary |
| 8 | Error, empty, boundary and concurrency cases covered | PASS — edge-case table |
| 9 | Every ambiguity is recorded as resolved or open | PASS — A-01 to A-11, D-01, D-02 |
| 10 | No blocker question remains | PASS — OQ-1 and OQ-2 are non-blocking reconciliation questions |
| 11 | Every existing-code claim has a verified path:line citation | PASS — verified by the reviewer and by the author |
| 12 | Terminology matches project domain definitions | PASS — Terminology table |
| 13 | Scope is feature-sized, plausibly 1-8 subtasks | PASS — six subtasks plus sub-item 3b listed in Decisions |
| 14 | Devil's Advocate review passed | PASS — Review: 3 rounds, score 96/100, critic: sub-agent, open: F-11 (minor, cosmetic ordering) |

## Change Log

| Date | Task | Delta | Edit | Source |
|---|---|---|---|---|
| 2026-12-17 | task-039-reproducible-completed-task-verification | D-1 (REQ-16, implemented-differently, unapproved) | Proposed OQ-1; requirement text unchanged | task state, T-08 known limitation |
| 2026-12-17 | task-039-reproducible-completed-task-verification | D-2 (REQ-14/REQ-15, implemented-beyond, unapproved) | Proposed OQ-2; requirement text unchanged | task state, T-04 proposal |
| 2026-12-18 | owner decision | OQ-2 resolved as D-03 (REQ-14/REQ-15, strict export approved) | OQ-2 closed; D-03 added; requirement text unchanged | owner instruction |
