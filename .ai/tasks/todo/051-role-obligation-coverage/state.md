spec_path: .ai/specs/051-role-obligation-coverage.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: not-started
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- flow: full — gate: 1<fail> 2<fail> 3<fail> 4<pass>
- Where does the logic live → in an own pure module, loaded only by the new operation. (source: `scripts/check-context-tiering.py` copies the engine alone, `scripts/decomposition.py`)
- Where are the checks registered → one standalone suite in `scripts/test-set.json`. (source: `.ai/principles/coding.md`, frozen validator inventory)
- Must the inventory amendment or source guard change → no, because no file under `tests/`, the validator or a listed dependency changes. (source: `tests/fixtures/validator-runtime/source_guard.py`)
- Which file count belongs in the architecture inventory → 182 Python files after this task. The file still says 177, while the preceding task left 180. Four existing suites compare this count, and the one that was run already fails on it before this task. The delta expects the text with 177 and needs a new `before` if the closure of the preceding task corrects it first. (source: one run of `test_architecture_inventory_counts_match_the_tree` on 2026-12-30, `.ai/memory/architecture.md`)
- When do heavy checks run → once after all leaves. Leaves use the quick suite and report the others as not run. (source: user)
- Which obligations does the before check require → those of the acting role in its phase and of every role in earlier phases. Later items are pending. (source: AC-05, AC-10, specification A-02)
- How is identity carried → each scope names role, phase, attempt and epoch once, and obligations refer to role and phase. The full key of the specification follows from both. Arms compare by role, phase and obligation ID, because their attempts differ. (source: specification Data Model and Residual risk controls)
- What happens with an unreadable or changing source → the item is a gap with an inconclusive reason, never a pass. (source: specification Edge Cases)
- What does exit code 3 mean → the existing meaning of an unavailable interpreter or engine part. It is never a coverage decision. (source: `scripts/measure-context.sh`, specification Contracts)
- How are restarts, retries and conflicting bytes handled → the operation stores nothing, so an equal retry computes the same record from current inputs. Different bytes under one record ID and revision are a conflict. (source: specification D-01 and Edge Cases, P2 in `.ai/principles/architecture.md`)
- How does 050 receive the arm results → as the finished record. Its digest can be the evidence digest of a coverage claim or decision, and the delivery report stays unchanged. (source: `scripts/retro_delivery.py`, specification Residual risk controls)
- How do 052 and 053 use the result → 052 uses the byte ranges, transfer identities and reading states. 053 uses the pin state and the staleness of evidence. (source: specifications 052 and 053)
- How is an authority proven → options: (a) a reference to an authority document whose current bytes match, simple but silent about who wrote it, (b) a signed envelope as for delivery reports, stronger but a new key procedure for an offline helper, (c) a plain flag, which proves nothing. Option (a), recommended option applied under the owner's delegation. The guidance states the limit, and live use needs an owner-controlled verifier.
- Does a missing review list block the before check → options: (a) report `independent_list: absent` before an action and block only the after check, (b) block both. Option (a) lets preparation continue as the separate timing of A-02 intends, recommended option applied under the owner's delegation. An arm comparison still needs a list sealed before work.
- Does a receipt count when transfers were not observed → options: (a) yes, with unknown delivery counts, (b) no, which makes the check unusable on hosts without observation. Option (a), recommended option applied under the owner's delegation. A receipt that names a transfer must match it.
- Which surfaces are fixed → options: (a) closed tables in the module for the documentation, code and repair routes, (b) tables supplied by the caller, who could omit a surface. Option (a), recommended option applied under the owner's delegation. The tables list exactly the items that the specification names.
- Do workflows call the operation now → options: (a) no caller, only guidance, (b) an optional call in the validation workflows, which changes mandatory instructions. Option (a) keeps the increment off by default, recommended option applied under the owner's delegation.
- Which overview text does the inventory delta expect → the text with 180 Python files. The closure of the preceding task sets this count, so the earlier note about a new `before` is settled. (source: orchestrator, 2026-12-30)

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. The specification fixes the command in the instruction meter and forbids changed behavior of `obligations`. The meter already owns declarations, section lookup, conditions and safe reads, so the operation reuses them through a small reader. The transform decides and opens no file.

Input. A `coverage_input` record of schema version 1 has `project_id`, `task_id`, `record_id`, `revision`, `cutoff`, `delivered_revision`, `action`, `scopes`, `features`, `author`, `review`, `interfaces`, `changes`, `receipts`, `transfer_observation`, `transfers`, `evidence`, `waivers` and `measurements`. All names below are exact.

- Observation: `{value, reason}`, where exactly one of the two is null. `transfer_observation`, `delivered_revision`, `promises_behavior`, `publication_required` and feature values use it.
- Reference: `{path, heading}`, with a null heading for the whole file. Paths start with `root:`, `work:` or `task:`. A pinned or evidence reference also has `digest`.
- `action`: `action_id`, `boundary` (entry, worker_start, continuation or decision), `role`, `phase`, `purpose` (ordinary, research or protective), `authority` and `remaining_reservation`.
- `scopes`: one item for each role and phase with `attempt_id`, `epoch`, `actor`, `workflow`, `harness`, `authorized_paths`, `pin` and `effective`. A pin has `policy`, `release`, `model` and `sources`. `effective` has the first three and `revoked`.
- `author`: `actor`, `shared_at` and `obligations`. `review`: null or `actor`, `sealed_at`, `work_started_at`, `assignment_id`, `revisions`, `digest` and `obligations`. The digest covers the canonical JSON of the sorted obligations.
- Obligation: `obligation_id`, `role`, `phase`, `source`, `condition`, `proof` (reading, check, decision or approval), `interfaces`, `depends_on` and `surfaces`. A derived load has the ID `load:<path>` and the proof `reading`.
- Receipt: `receipt_id`, `role`, `phase`, `attempt_id`, `epoch`, `source` with digest, `transfer_id` and `observed_at`. Transfer: `transfer_id`, `role`, `attempt_id`, `epoch`, `path`, `start`, `end`, `digest` and `observed_at`.
- Evidence: `evidence_id`, `revision`, the obligation key, `attempt_id`, `epoch`, `actor`, `kind` (check, decision, approval or carried), `verdict`, `delivered_revision`, `inputs`, `authority` and `observed_at`.
- Interface: `interface_id`, `producer`, `consumers`, `verification_owner` and `parties` with `party_id`, `contract` and `obligation_ids`. Change: `change_id`, `route`, `path`, `interfaces`, `promises_behavior`, `after_finding`, `reuse_sites` and `publication_required`. `reuse_sites` is an observation with a list of site IDs, and an obligation surface can name one site.

Result. A `coverage` record of schema version 1 has the project, task, record and revision fields, `check` (before or after), `action`, `delivered_revision`, `cutoff`, `decision`, `expected`, `observed`, `covered`, `missing`, `conflicting`, `stale`, `pending`, `excluded`, `gaps`, `for_review`, `independent_list`, `review_digest`, `scopes` with pin state and eligible sources, `interfaces`, `routes`, `transfers`, `protective_action_allowed`, `measurements` and `input_digest`. Rows carry the obligation key, source reference, the reading, technical and procedural states and fixed reason codes. `gaps` holds problems without an obligation ID, such as a missing phase, surface or review list. A comparison result has `equivalence`, `reasons`, the ID sets of each arm, both record digests, `treatment_differences` and `resources`.

A `coverage_comparison` record has the sealed `baseline` in the shape of `review` or null, `arms` with the finished `control` and `candidate` records, `treatment_differences` and `resources`. Each arm is checked in its own tree with this baseline as its review list, so the comparison reads no source.

Trust. Digests prove equal bytes. They do not prove who wrote a record. The record says so, grants no authority and never changes its inputs. Later callers must supply records from an owner-controlled source before live use.

adr: 0072 Provisional — separate coverage transform, read-only operation and document-bound authority (`.ai/adr/0072-task-051-obligation-coverage-module.md`)
design-basis: v1 local:adr/index.md=ff8c2cce15de052878e86b0eb848478b74acf6487580b6232f1e095771b0e97e; local:principles/architecture.md=b28a3bb618a9702f2238f3f7495df88f24f13f8145d72efa6f8783880bac6bc7; local:principles/coding.md=d914fec43cabd2ac15616466e09eeb30356113e50ba52a2712706ee07055372d; local:principles/domain.md=113ce1534e0c26ce06834e883544df788ab553f457761d76bf084dfd062db4fc; spec:051-role-obligation-coverage.md=75fade7097f393824530abb83ae7bf726a820fba1a7800a236679d7efabe56c1

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| V1 | 4 | 5 | 5 | 5 | 4 | 23 |
| V2 | 4 | 3 | 3 | 3 | 3 | 16 |
| V3 | 2 | 1 | 2 | 3 | 1 | 9 |

**Winner:** V1 — it isolates the decisions, leaves the shared engine nearly unchanged and keeps rollback to not calling the operation.
**Anti-overengineering check:** passed. The reader interface has two real uses, the live command and the in-memory tests. There is no store, cache, signature layer or plugin mechanism.
**Evidence:** specification Contracts, ADR-0033, ADR-0029, `scripts/decomposition.py`, `scripts/check-context-tiering.py`.

### Scope
#### In
- Expected obligations with unique owners, conditions, exclusions and independent list.
- Reading receipts, task pin, transfers, evidence and the before and after decisions.
- Interface, documentation, code and repair expansion from actual changes.
- Comparison of two arms with a sealed baseline.
- One optional command, guidance and standalone checks.
#### Out
- Supplemental context queries, recovery and reuse, economic trials and release selection of later specifications.
- Calls from workflows, live collection of receipts, signatures, durable records and deployment.
- Automatic discovery of consumers, links or examples in real code and documents.

### Rejected
→ archived to state-archive.md

### Off-limits
- No change to the behavior or output of the existing check, measure, compare, obligations and evidence operations.
- No copied rule text, automatic shortening of mandatory inputs or project-wide content index.
- No replacement of independent review and no edit of an obligation baseline by a result or an experimental list.
- No call of the new operation from a workflow, rule, hook or installer in this increment.
- No durable store, cache, network access, live data, paid run, deployment or edit of installed copies.
- No change to the frozen validator inventory, its baseline or its check identities.
- No change to scripts/retro_delivery.py, its report shape or existing delivery reports.

### Invariants
- Interface source-reader — section(path, heading) returns a status, the SHA-256 of the exact section bytes and its zero-based half-open byte range, range_digest(path, start, end) returns a digest or null, and loads(workflow, harness, features) returns each load path with its condition and three-valued result.
- Interface obligation-map — build_map returns the expected items keyed by role, phase and obligation ID with source, condition result, proof kind and origins, together with the conflicting claims, unresolved sources and excluded items with reasons, all sorted deterministically.
- Interface reading-view — check_before gives every item one reading state of current, missing, stale or pending with its receipt reference and reason, each scope a pin state with eligible sources, and the transfers a delivery and repeat count or null with a reason.
- Interface coverage-record — check_before and check_after return schema version 1 of kind coverage with the expected and observed sets, covered, missing, conflicting and stale IDs with source references, separate reading, technical and procedural states and the decision complete or gaps, and validate_coverage accepts exactly that shape.
- Interface change-expansion — the coverage record holds one result for each route with its surface gaps and one row for each changed interface with producer, consumers and combined verification owner.
- An obligation leaves the expected set only through a known false condition or a waiver with a current authority document, and it stays visible with its reason.
- A receipt counts only for its own role, phase, attempt and epoch, proves delivery of exact bytes and never replaces evidence of an outcome.
- The expected set after an action is the union of derived, author and independent items, so a shorter list never removes an obligation and no result changes a baseline.
- The transform opens no file, the command writes no file, and neither uses the network or a clock.
- Every existing operation of the instruction meter keeps identical standard output and exit codes, and it needs no new file.
- Token counts, byte sizes, durations and expenses never influence a coverage or equivalence decision.
- Equal frozen inputs and live sources give the same record for any order of the input lists.

### Acceptance Criteria
- AC-01 — Given conflicting owners for one rule, when evaluated, then the map rejects both until reconciled.
- AC-02 — Given an unavailable policy feature, when evaluated, then the target is included and its effective condition recorded.
- AC-03 — Given a code change affecting an adjacent consumer with a previously unseen restriction, when evaluated, then the consumer contract and restriction appear before implementation.
- AC-04 — Given a changed command example that now promises new behavior, when evaluated, then the page, parser, help, generated pages, links and affected implementation enter review.
- AC-05 — Given a missing testing receipt after planning, when evaluated, then implementation cannot proceed on the planning receipt alone.
- AC-06 — Given a reviewer finding an omitted requirement or renamed heading, when evaluated, then acceptance stops until the source is resolved and the evidence is supplied.
- AC-07 — Given an updated source after a finding, when evaluated, then reproduction, all reuse sites, integrated revision, memory and required publication proof are rechecked.
- AC-08 — Given the same unchanged fragment delivered twice, when evaluated, then both deliveries and the repeat are reported when observed, otherwise the counts are unknown.
- AC-09 — Given an obligation known only to the reviewer, when the after check runs, then it reports that missing ID and returns 1 until evidence or verified exclusion is supplied.
- AC-10 — Given a complete author receipt and no reviewer receipt, when the reviewer invokes the before check, then the reviewer gap is reported even with identical source digests.
- AC-11 — Given one delivery recorded twice and one subsequent delivery of the same bytes under a new ID, when summarized, then two deliveries and one repeat are counted.
- AC-12 — Given a new default release during repair, when a worker resumes, then only the original verified sources are eligible and missing sources stop that action.
- AC-13 — Given fewer tokens but absent verifier evidence, when compared against the independent baseline, then the change fails even if its own checklist passes.
- AC-14 — Given a required review missing from both authors' lists and a reading receipt without the verdict, when coverage is compared, then both arms report the missing decision and equivalence is denied.

### Boundary Traceability

| Specification part | Owner | Planned test |
|---|---|---|
| Interface links with producer, consumers and verification owner | T-04 | One row for each changed interface |
| Exit codes 0, 1 and 2, existing `obligations` unchanged | T-05 | Pinned output of all operations, invalid input |
| Task pin with policy, release, model, role, phase, source digest and epoch | T-02 | One changed pin part at a time |
| Verification at entry, worker start, continuation and decision | T-02 | Same decision for all four boundaries |
| Revoked dependency with a valid old pin | T-02 | Revocation blocks the action |
| Missing or contradictory IDs go to independent review | T-03 | `for_review` holds exactly these IDs |
| Experimental list never edits the baseline | T-01, T-03 | A shorter author list keeps the expected set |
| Unknown versions held, old bytes unchanged | T-01, T-05 | Rejected version, input digests before and after |
| Restart, serialization and conflicting bytes | T-02, T-03, T-05 | Equal repeated calls, conflicting bytes under one ID |
| Reason, revision, coverage, duration and disjoint expense references | T-03 | Echoed measurements, repeated expense ID rejected |
| Missing grant or exhausted reservation stops research, protective stops stay available | T-02 | Research and protective purposes |
| Sealed baseline, equal cutoff, treatment differences | T-03 | Late, altered or absent baseline, different cutoffs |
| Reading, technical and procedural states by delivered revision | T-03 | Each state missing alone |
| Missing, extra, disputed and stale IDs for each arm | T-03, T-05 | One arm with each kind |
| Unavailable dependency, timeout, unauthorized input | T-01, T-03, T-05 | Unreadable source, inconclusive verdict, path outside the scope |
| Waiver with authority and nonapplicability condition | T-01, T-04 | Current and changed authority document |
| Renamed heading with a neighboring prohibition | T-01, T-05 | Renamed heading in memory and in a real file |
| Rollback | T-05 | Engine without the transform keeps all other operations |

## Subtask Progress

T-01 | Obligation map and source ownership | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — all 5 criteria met, 1 Do Now, 1 Do Later and 2 Optional proposals recorded, none applied
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 41 tests, AC coverage 5/5
         tdd: red digest — AC-01 → OwnershipTests (8 tests); AC-02 → ConditionTests (7 tests); source-reader → SourceReaderTests (7 tests); obligation-map → ObligationMapTests (7 tests); invalid input → InputValidationTests (12 tests), all in scripts/check-obligation-coverage.py; registration → DeliveredDefinitionTest in scripts/check-run-tests.py
         tdd: red output — OUTPUT b0b73fdd4ac15711ac933df4c31d320d | sha256:be4956663aeef0e72ddd6ff8d6e15d514bee2afc8db033dbf0b57bc667978f06 | exit:1 | capture:complete
  notes: context-packet: implementer successor none — no-packet
         tdd: green output — OUTPUT 9d9b12da545279f457290bfbeaed727a | sha256:03c1c6fcb7235cdbccd37460e6818ea0cd65775a8ef14060d6e3c3b0c872fafc | exit:0 | capture:complete
         verification: 41 of 41 pass on Python 3.13 and 3.12, frozen set intact, DeliveredDefinitionTest 5 of 5; validator and the deferred suites not run
         api: build_map(record, reader, evaluate) returns expected, conflicting, unresolved, excluded; validate_input(record) raises ValueError; SourceReader; PHASES is ordered; the input also has schema_version and kind coverage_input, and features is an object keyed by name
         rows: each has role, phase, obligation_id, source; expected adds condition, condition_result (true, false, unknown as text), proof, origins, interfaces, depends_on, surfaces, digest, start, end; conflicting adds condition, proof, origins, reasons; unresolved adds reason; excluded adds condition, condition_result, proof, origins, reason, waiver
         reasons: owner_conflict, condition_conflict, proof_conflict; source_missing, source_repeated, source_unavailable, source_unauthorized, scope_missing; condition_false, waived
         reader: section status is found, missing, repeated or unavailable with digest, start, end; loads returns path with base, condition and result true, false or null; a load ID is load:<path with base>
         waiver: waiver_id, role, phase, obligation_id, nonapplicability, authority {path, heading, digest}; it counts only when its authority is in authorized_paths and has these bytes, otherwise it has no effect and is not listed
         conflicts: judged per obligation ID over all roles, except the condition of a load (role and phase) and the proof kind (role and phase); every claim of the ID moves to conflicting, no waiver settles it; an exact duplicate in one list is invalid input
         scopes: authorized_paths match exactly; an unlisted path is a gap, a path outside root:, work:, task: or with .. is invalid input; an item without a scope stays expected with scope_missing; the action needs its own scope
         open for later leaves: receipts, transfers, evidence, interfaces, changes and obligation surfaces are checked only as lists of objects; remaining_reservation and measurements are not checked; review digest is checked for form only; effective.revoked holds plain references
         architecture: delta returned, not applied
  notes: context-packet: validator none — unavailable
         validation: 41 of 41 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, frozen tests unchanged since their commit; validator, lint and the deferred suites not run
         validation: no critical or important findings; optional: waiver role separation is correct but no test detects its loss, a load returned with two conditions in one scope always conflicts, answers of the reader and evaluator are only partly checked
         Do Later: let the live reader return one row for each load path of a scope, with a merged condition and result
         Optional: check the types of reader and evaluator answers; add tests for nested input fields
         verification: review T-01 check none — unavailable
  branch: feat/obligation-ownership-map
  base_branch: main
  base_commit: a234ddbede1d6e4b639483425162270d7ed9c6ec
  commits: 9078f26b0fd147bbf31b12e22550867ccd77d609 chore: update task records, 0edf7fdc938f734efe18249e759c6c6030a3efc3 test: map every obligation to one live source, role and phase, 4cb169b55a5a482b5d124cec48c32ff10152e29f feat: map every obligation to one live source, role and phase
  pr: none

T-02 | Reading receipts, task pin and transfers | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action:
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py
  blocker: none
  notes:

T-03 | Acceptance evidence and arm comparison | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action:
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py
  blocker: none
  notes:

T-04 | Change expansion and separate routes | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action:
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py
  blocker: none
  notes:

T-05 | Coverage command and guidance | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action:
  target_files: scripts/measure-context.py, scripts/check-obligation-coverage.py, docs/OBLIGATION-COVERAGE.md, docs/README.md, docs/USAGE.md, scripts/README.md
  blocker: none
  notes:

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"202757ae7e13955b72b25f59433a722189c705f25e254cbdb7a4377d1b63f97b","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"a04eb55e824276c412cc6dff0f86e4b8fd0452693d845f2294790d802327062c","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"a02009632c163b635b26a17934808759dbed7a84999516c47fc93a2fcbaa0de1","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"02449e9604a9d8f52ca330bee5a67641c06bd6ac1944bdc1e55f6f22cdc09283","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"320a61f113a8e9d194c3c92a648ac721f59f26e8b81e7b8d7281565505e3a5e0","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"41e33e9271e40456d9907062bed4881e8efbe1b7daf8a476886fec5dd4ffc916","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"e85eb0eee81b5dbfb2b5cf3dbe2343355621e97c9811fda7f730f62cc893bafe","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"47e3bb807b7e18628442c38e22004b07ac1f10a4e3c7c64eb0f14ca389c96455","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"fb70a339987c33337360ece8ef8da2de1f4ef4554165e2bca080aa371f872f4e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"f953d3c16b8abe4c4e5b457ad178d84d9d74da4569502d621b9894c3de2d193d","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id 487f3cd1d8d4472f8bfae8f1fbcae793

## Improvement Proposals (T-01)
### Do Now
- Add a test in which a waiver of another role or phase has an authorized, current document and still removes nothing, and one in which two roles share an obligation and only one is waived. Accepted for T-02.
### Do Later
- Let the live reader return one row for each load path of a scope with a merged condition and result, and state this in the reader protocol. The protocol text is accepted for T-02 and the live reader for T-05.
### Optional
- Reject reader and evaluator answers that are not true, false or null, and byte ranges that are null or reversed for a found section. Accepted for T-02.
- Add tests for the nested input fields whose checks can be removed unnoticed, and turn too deep input into ValueError. Accepted for T-02 where it reads the field and for T-05 for the depth limit.
