spec_path: .ai/specs/completed/051-role-obligation-coverage.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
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
- Where does an item of another role in the same phase go in the before check → to `pending` with the reason `other_role`, because this action does not require it and `missing` must stay empty for a complete decision. That role still reports its own gap in its own check, conflicts still block, and the after check requires every item. This extends the wording of the criterion for `pending` in the reading leaf, which names only later phases. (source: recommended option applied under the owner's delegation, specification A-02 and REQ-10)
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
- How a later change of a finished coverage record is noticed → the record holds `record_digest`, the SHA-256 of its canonical form without that field. It shows accidental change, not authorship. Rows of `interfaces` and `routes` are added before the digest is computed. (source: acceptance evidence leaf)
- What `review_digest` covers → the whole review object with verifier, seal time, assignment and revisions, so that an arm uses the baseline only if all of them match. (source: acceptance evidence leaf)
- Which inputs evidence must name → the owner section and every dependency of the item with the live digest, otherwise `inputs_incomplete`. Without this rule a changed source would not make evidence stale. (source: acceptance evidence leaf, Step 2)
- Which outcome wins in a comparison with several faults → `unknown` before `denied`, and every reason is listed. (source: acceptance evidence leaf, Step 7)
- Whether a higher evidence revision may change more than the verdict → no. Obligation, role, phase, attempt, epoch, delivered revision, kind and actor stay the same, and the observation time does not go back. Otherwise the ID is in conflict, so that nobody replaces the fail of a reviewer with an own pass. New work gets a new evidence ID. (source: check of the acceptance evidence leaf, REQ-13)
- Whether a sealed baseline must list derived loads → yes, this is the duty of its verifier, because the comparison reconciles each arm against that inventory alone. An obligation that only one arm knows is shown as `extra` and does not decide. The guidance states this. (source: REQ-14, comparison Step 7)
- How a surface of a deleted file is closed → only through a recorded exclusion, which is a verified waiver or an obligation whose condition is known to be false, because an obligation for a surface depends on the changed file and a deleted one cannot be read. This is a known limit that the guidance names. (source: change expansion leaf)
- Whether two arms with different changes are comparable → yes. Two ways of one task may change different files. The sealed baseline decides, and items of one arm alone are shown as `extra`. (source: change expansion leaf, REQ-14)
- When publication of a repair may be absent → only through a verified waiver, and never if the change requires publication. A false condition is not enough. (source: change expansion leaf, Step 5)
- Whether a waiver closes publication while it is unknown if the change requires it → no. Unknown counts as required. (source: review of the change expansion, INV on unknown conditions)
- What a change means that names reuse sites without a finding → the input contradicts itself and is refused. An unknown finding can be stated, needs every repair surface and stays a gap. (source: review of the change expansion, AC-07)
- What happens when a change touches a contract file of a recorded interface that it does not name → a visible gap that names the interface. Only naming the interface closes it. The input has no place that records an interface as unaffected, which is a known limit. (source: review of the change expansion, AC-03)
- What an obligation means that names a surface or site its change does not need → a visible gap in every phase, because otherwise a dropped finding or site would hide a contradiction. (source: repair of the change expansion, AC-07)
- When a code change needs a publication obligation → whenever its publication requirement is not known to be false, as on the documentation route. (source: second check of the change expansion, REQ-04)
- What an obligation means that names an interface → for a surface of a change, that change must name the interface too, and an interface that is not recorded is a gap. An obligation that names an interface which no party lists stays a named limit, because an ordinary reading obligation can do so correctly. (source: second check of the change expansion, AC-03)
- How far a finished record is checked → its rows, routes, interfaces, gaps and decision must follow from each other. It is no protection against a deliberate edit with a new digest that stays consistent, because the record does not hold the input. (source: second check of the change expansion, interface coverage-record)
- Which statements about a change stay limits of the expansion → a waiver for an obligation that nobody recorded, one change with a finding on only one route, a repair phase without a finding, and a change of the file that holds a restriction but not the contract. Each occurs in correct records, so a refusal would block ordinary work. The module text names them. (source: second repair of the change expansion)
- Which condition a load has for a role that does not load it itself but whose interface party lists it → the role must read it if any recorded condition is true, the result is unknown if none is true and one is unknown, and the role is free only if all are false. (source: third check of the change expansion, interface obligation-map)
- What it means that a party lists an obligation for a surface of a change that does not name the interface → the gap `interface_unnamed`. (source: third repair of the change expansion)
- What the command does with a load declaration that names a missing or repeated section → it refuses with exit code 2, whatever the condition is, because the whole file is still found and no gap would show the broken reference. A missing file stays a visible gap unless its condition is false. (source: first check of the command, specification risk of renamed headings)
- Which condition texts the command accepts for a listed obligation → comparisons joined with `and`, or several sorted ways exactly as it prints them for a load; an unregistered feature or value is refused with exit code 2, because it would exclude the obligation silently. (source: second check of the command)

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
  commits: 9078f26b0fd147bbf31b12e22550867ccd77d609 chore: update task records, 0edf7fdc938f734efe18249e759c6c6030a3efc3 test: map every obligation to one live source, role and phase, 4cb169b55a5a482b5d124cec48c32ff10152e29f feat: map every obligation to one live source, role and phase, 669d68b6823b81981e0a35579ca6a6b63186c443 chore: update task records
  pr: none

T-02 | Reading receipts, task pin and transfers | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — all 7 criteria met, the revocation finding is closed, 1 Do Now and 3 Optional proposals recorded, none applied
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: accepted follow-ups from the previous review: waiver separation by role and phase gets tests, pins reject two digests for one source, answers of reader and evaluator are checked strictly, the protocol text requires one row for each load path of a scope
  notes: tdd: unit, contract — 69 failing tests, AC coverage 7/7, plus 2 pins of existing behaviour
         tdd: red digest — AC-05, AC-10 and receipts → ReceiptTests (10); named transfers and conflicts → ReceiptTransferTests (6); AC-08, AC-11 → TransferCountTests (8); obligation-map, phases, other roles of one phase and empty map → PhaseTests (16); AC-12 and reading-view → PinTests (9); action purposes → PurposeTests (7); record, order and purity → BeforeRecordTests (3); invalid receipts, transfers, reservation and pins → ReadingInputTests (7); reader and evaluator answers → AnswerTests (3), all in scripts/check-obligation-coverage.py
         tdd: characterize — ConditionTests test_current_waiver_of_another_role_or_phase_removes_nothing and test_waiver_removes_a_shared_obligation_for_its_own_role_only pass on unchanged code; mutants in a temporary copy that ignore the role, the phase or both fail
         tdd: protocol text for loads has no test, because it is documentation without behaviour at unit, integration, contract or smoke level
         tdd: red output — OUTPUT 4f13c6046aefd266d7dce861d95f36e7 | sha256:17d8e8be83c6e78fc50ed487eb30877cc1e1dd22fc34acc55dceb3e2b7874d96 | exit:1 | capture:complete
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: test amended — test_different_bytes_under_one_transfer_id_are_a_conflict and test_deliveries_repeat_only_within_one_role_attempt_epoch_and_range — the subtest path built its transfer from a heading that the other file does not have, so range and digest were null and the input was invalid; it now keeps the range and digest of the first transfer, and no expected value changed
         tdd: 8 tests added during GREEN for rules whose loss no test detected; 40 of 40 mutants in a temporary copy are now detected
         tdd: green output — OUTPUT dd381076fcdd8dc63ce0f8acd2fa7662 | sha256:7a48864aee3d5642863c191a72002ffb6662e6600f677d0df6ab565a42dc12a9 | exit:0 | capture:complete
         verification: 120 of 120 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, 8053 records with one changed node raise only ValueError; validator, lint and the deferred suites not run
         api: check_before(record, reader, evaluate) returns the record as far as it exists; build_map keeps its result; both share _obligation_map and one cached section lookup, so each section is read once in a check
         record: schema_version, kind coverage, check before, project_id, task_id, record_id, revision, cutoff, delivered_revision, action, decision, expected, covered, missing, stale, conflicting, pending, excluded, gaps, scopes, transfers, protective_action_allowed
         still missing in the record: observed, for_review, independent_list, review_digest, interfaces, routes, measurements, input_digest, technical and procedural states, validate_coverage
         rows: expected adds reading (current, missing, stale, pending), receipt, reason and dependencies {source, reading, receipt, reason} to the map row; the other sets hold the obligation key, source and a reasons list; owner, condition and proof conflicts keep their whole map row
         gaps: {reason, role, phase, subject}; scopes: role, phase, attempt_id, epoch, pin_state (unchanged, changed), differences {reason, source, pinned, effective}, eligible_sources; transfers: deliveries, repeats, transmitted_bytes, static_bytes as observations
         reasons of items: receipt_missing, epoch_old, source_changed, transfer_missing, transfer_mismatch, transfer_changed, transfer_conflict, dependency_missing, dependency_stale, dependency_conflicting, phase_later, other_role and the source reasons of the map
         reasons of gaps: obligations_missing, phase_missing, pin_changed, transfer_conflict, authority_missing, authority_changed, authority_revoked, reservation_unknown, reservation_exhausted, source reasons for an authority
         reasons of pins: policy_changed, release_changed, model_changed, source_revoked, source_changed, load_unpinned, source reasons
         input: receipts, transfers and remaining_reservation are now checked; interfaces, changes and evidence are still checked only as lists of objects, measurements not at all, review digest for form only
         open: text with a lone surrogate is valid input but cannot be encoded for an input digest; nesting depth has no limit yet
         architecture: delta returned, not applied
  notes: context-packet: validator none — unavailable
         validation: 120 of 120 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5; no frozen test removed or weakened, both amendments correct a wrong fixture; validator, lint and the deferred suites not run
         validation: AC-12 partial — important: _used_paths and _compare_pin apply a revoked reference only to the items of the scope that lists it, so a source revoked in the acting scope and required through an item or waiver of an earlier phase gives the decision complete, and the revocation is not in the result
         validation: optional: no test detects when an obligation of the acting role in another phase satisfies obligations_missing; a receipt may be older than the transfer that it names; scripts/README.md is changed but not in target_files
         verification: review T-02 check none — unavailable
  notes: repair decision: a reference revoked in any scope of the record counts as revoked for the used and pinned sources, the eligible sources and the authority of every scope; an unused revoked reference still changes nothing
  notes: tdd: repair red — 5 new failing tests (11 subtests), 2 new passing pins, 120 earlier tests pass; test file sha256 835d766a50e7c3f929228b71fb07c7238257e9ba51e810ff886c17299c8add17, frozen from here
         tdd: repair red digest — revocation in any scope → PinTests test_reference_revoked_in_any_scope_blocks_the_scope_that_uses_it, test_source_revoked_in_any_scope_is_eligible_in_none, test_waiver_with_an_authority_revoked_in_another_scope_blocks, PurposeTests test_authority_revoked_in_another_scope_is_not_current; receipt before its transfer → ReceiptTransferTests test_receipt_from_before_its_transfer_does_not_count; pins → ReceiptTransferTests test_receipt_counts_from_the_first_observation_of_its_transfer, PhaseTests test_obligation_of_another_phase_or_role_is_not_one_of_the_acting_role
         tdd: repair red output — OUTPUT 9539d9faedb187461764bf6af31eeabc | sha256:72fba5b39d854d173a8dcdaccf103c68f628d7fd293d066f72ccc83d8c9b4ebb | exit:1 | capture:complete
         tdd: test amended — test_revoked_reference_blocks_every_pinned_source_of_its_path and test_revoked_source_that_is_used_without_a_pin_blocks — the planner obligation used the revoked file too, which had no effect only while a revocation counted for its own scope alone; the input now leaves that obligation out, and no expected value changed
         tdd: repair green output — OUTPUT 6f93af5c6a44e6451f16294af534a5ac | sha256:0f54c0d94a13fe85ed5e0a73e0ce73b687fb311147ca5120259cd4eb420eaf51 | exit:0 | capture:complete
         repair: 127 of 127 pass on Python 3.13 and 3.12, test file unchanged since the repair red; 50 of 50 mutants detected, 8053 records with one changed node raise only ValueError; validator, lint and the deferred suites not run
         repair: revoked references are collected once for the record in _revoked_references and passed to pins, eligible sources and the action authority; source_revoked is listed in every scope that uses the file, not in the scope that only revokes it; no reason code changed
         repair: a receipt observed before the first record of its transfer gets transfer_mismatch; equal times count
         open: build_map alone does not look at revocations, so a waiver with a revoked authority still excludes there and is blocked only by check_before; one file named through two bases counts as two paths for a revocation
  notes: context-packet: validator none — unavailable (second check)
         validation: second check, verdict DONE, all 7 criteria met; 127 of 127 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5; validator, lint and the deferred suites not run
         validation: the revocation finding is closed for owner sources, dependencies, loads, pins, waivers and the grant; 120000 random records against an independent decision gave no wrong complete; the two repair rules explain every changed decision
         validation: no frozen test removed or weakened; the four amendments correct inputs, and no expected value changed
         validation: 48 of 55 own mutants detected, one of the other 7 is equivalent and 6 show test gaps where the code is correct
         Do Later: none
         Optional: accept the next current waiver when the authority of the first one is revoked; decide whether an ordinary action should report a revoked authority that it names; reject or resolve one file named through two bases in the live reader
         verification: review T-02 check none — unavailable
  branch: feat/obligation-reading-receipts
  base_branch: feat/obligation-ownership-map
  base_commit: 669d68b6823b81981e0a35579ca6a6b63186c443
  commits: 8c346898c4a06ab544d63dee79d7ed15dca9ae12 test: require current receipts of the acting role before an action, 19b3892d3df2e2a6463a929e3ed40bc1d03a21c2 feat: require current receipts of the acting role before an action, b3d6a990444a6c30d3535752636e8500e20ebe00 test: apply a revoked reference to every scope that uses it, e7a2b2381fb78f533b9e99ff7ca895a9ba271811 fix: apply a revoked reference to every scope that uses it, d40adab39fc2756dd80bc973beb925bcce7a6160 chore: update task records
  pr: none

T-03 | Acceptance evidence and arm comparison | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — all 6 criteria met, no critical or important finding, 7 proposals recorded, none applied
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: accepted follow-ups: six missing tests and the next current waiver from the previous review; revoked authority also in the check after an action; text that cannot be encoded as UTF-8 is invalid input; an empty map is never complete
  notes: tdd: unit, contract — 86 failing tests, AC coverage 6/6, plus 6 pins of existing behaviour
         tdd: red digest — AC-06 → AfterDecisionTests test_requirement_that_the_author_omits_is_open_until_it_is_proven, test_renamed_owner_heading_is_open_until_it_resolves; AC-09 → AfterDecisionTests test_obligation_of_the_review_list_alone_closes_with_a_verified_exclusion; AC-13 → ComparisonTests test_cheaper_arm_without_verifier_evidence_is_denied; AC-14 → ComparisonTests test_verdict_that_both_arms_omit_is_missing_in_both; reading-view → EvidenceTests (21); revisions → EvidenceRevisionTests (6); after decision → AfterDecisionTests (15); coverage-record → CoverageRecordTests (14); invalid evidence and measurements → EvidenceInputTests (4); arms → ComparisonTests (24); unencodable text → InputValidationTests test_text_that_cannot_be_encoded_is_rejected_everywhere; second waiver → PinTests test_current_waiver_is_enough_next_to_one_with_a_revoked_authority, all in scripts/check-obligation-coverage.py
         tdd: characterize — 6 tests pass on unchanged code, and each fails for its own mutant: ReceiptTransferTests test_named_transfer_of_another_file_with_the_same_range_does_not_count, test_disputed_receipt_is_named_before_a_stale_one; ReceiptTests test_gap_in_the_last_of_several_dependencies_is_found, test_missing_section_decides_before_a_stale_one; PinTests test_load_that_the_author_also_lists_must_be_pinned; ConditionTests test_second_waiver_counts_when_the_first_is_not_current
         tdd: red output — OUTPUT 32242b867bb37d57f0de8472bc8b9c98 | sha256:b77fb7f1dfd09ca110619c0382d89dc99add44c3d92d0a2dd4ba3dbf10cfb131 | exit:1 | capture:complete
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: 2 tests added during GREEN for validator rules whose loss no test detected or that were missing; the frozen tests are unchanged
         tdd: green output — OUTPUT b617ba3428d528c228bcee6d5f853ebe | sha256:0248c34b25ff80e0fc8f48cdffcfc1cf847f18253c0413616758e0af576c9714 | exit:0 | capture:complete
         verification: 221 of 221 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, 66 of 66 mutants detected; validator, lint and the deferred suites not run
         verification: 39000 random records against the module at the base commit — the check before an action differs only in the new fields and in 76 records with a replaced revoked waiver, 13 of them from gaps to complete
         verification: 39000 random records and 39000 pairs of arms against an independent decision — no wrong complete and no wrong equal; one changed node raises only ValueError
         api: check_before, check_after(record, reader, evaluate), validate_coverage(record) raises ValueError, compare_arms(comparison)
         open: the lists interfaces and changes of an input have no effect on a decision, so complete says nothing about changes; interfaces and routes of the record are always [] and the validator accepts any list of objects there, so the next leaf must define and tighten their rows
         record: record_digest is the digest of the canonical record without this field, so new fields are added before it is computed; review_digest covers the whole review object; every gap of a new kind must be in gaps, because the decision follows from gaps and the sets
         rows: expected adds technical, procedural (not_required, pending, passed, failed, inconclusive, conflicting, stale, missing), evidence and evidence_reason; a set row follows from its expected row alone through _placement, which the validator repeats
         reasons of evidence: evidence_missing, evidence_conflict, verdict_fail, verdict_inconclusive, proof_mismatch, epoch_old, epoch_later, revision_other, revision_unknown, input_changed, inputs_incomplete, decision_dependent, source_revoked, the source reasons and the authority reasons
         reasons of gaps after an action: review_absent, review_changed, review_empty, review_dependent, review_late, evidence_conflict; reasons of a comparison: baseline_missing, baseline_changed, baseline_empty, baseline_late, baseline_not_used, task_differs, action_differs, cutoff_differs, arm_repeated, obligation_missing, arm_incomplete, exclusion_differs
         open: input that is nested too deeply still raises RecursionError, the depth limit belongs to the command
         architecture: delta returned, not applied
  notes: proposals: 2 Do Now, 2 Do Later, 3 Optional, none applied
         Do Later: decide whether a higher evidence revision may change actor, attempt or delivered revision; require derived loads in a sealed baseline or compare them between the arms
         Optional: tests for two validator rules, tighter cross-checks of a finished record, two revisions of one record as arms
  notes: context-packet: validator none — unavailable; verification: review T-03 check none — unavailable
  branch: feat/obligation-acceptance-evidence
  base_branch: feat/obligation-reading-receipts
  base_commit: d40adab39fc2756dd80bc973beb925bcce7a6160
  commits: 367076c2b997dfe877703872eafc27463423e9a9 test: accept an obligation only with independent passing evidence, 246b69292a6af237a31bb57bb80abb5441002c3d feat: judge acceptance evidence and compare two arms, 8b0ac8325ac3d35e7420afeee30aa7a7f871a87b chore: update task records
  pr: none

T-04 | Change expansion and separate routes | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — all 7 criteria met, no critical or important finding, 4 new proposals recorded, none applied
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: accepted follow-ups: evidence revisions keep their identity; plain JSON check before sorting; two revisions of one record are not two arms; two validator tests; tighter cross-checks; compare_arms docstring
  notes: tdd: unit, contract — 58 failing new tests, AC coverage 7/7, plus 2 pins of existing behaviour
         tdd: red digest — AC-03 → InterfaceExpansionTests test_contract_and_restriction_of_a_consumer_are_missing_before_implementation; AC-04 → SurfaceTests test_command_example_with_new_behavior_brings_every_surface_into_review; AC-07 → RepairTests test_changed_source_after_a_finding_needs_new_evidence_for_every_surface; obligation-map → InterfaceExpansionTests (15 with AC-03 and the rows); reading-view → InterfaceExpansionTests test_expanded_items_have_the_reading_states_of_listed_items; coverage-record → ChangeRecordTests (6); change-expansion → InterfaceExpansionTests test_record_has_one_row_for_each_changed_interface, SurfaceTests (13 with AC-04); reuse sites, findings and dependencies → RepairTests (12); invalid interfaces, changes and surfaces → ChangeInputTests (5); evidence revisions → EvidenceIdentityTests (2); finished record → FinishedRecordTests (4 failing); two revisions of one record → RepeatedArmTests (1), all in scripts/check-obligation-coverage.py
         tdd: characterize — FinishedRecordTests test_pass_must_name_its_evidence and test_current_reading_must_name_its_receipt pass on unchanged code, and each fails for the mutant that removes its own rule
         tdd: test amended — ComparisonTests test_one_record_cannot_stand_for_both_arms — two revisions of one record gave equal, now unknown with arm_repeated, because the accepted follow-up decides that they are not two arms
         tdd: red output — OUTPUT 3c65f04127ed7c5760794692c70a1fd9 | sha256:c9b5d90664be0667ac63fa493943f729962d9b9bab8b1153c7eb8560179c5508 | exit:1 | capture:complete
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: green output — OUTPUT e584c0df690b70dfdd46176265bc42cf | sha256:11349883755c9a88a6d59f95bdc9710e095bf63cf85376b484ee9f9cfd65aa77 | exit:0 | capture:complete
         verification: 281 of 281 pass on Python 3.13 and 3.12, frozen test file unchanged since its commit, DeliveredDefinitionTest 5 of 5, 67 of 67 mutants detected; validator, lint and the deferred suites not run
         verification: 30000 random records and 30000 pairs without interfaces and changes against the module at the base commit — every difference comes from the evidence identity, two revisions of one record or change_unknown, and none opens a gap less
         verification: 28000 random records, most of them with changes and interfaces, against an independent decision for both checks — equal in every case; one changed node raises only ValueError
         rows: routes holds {route, decision, changes} for code and documentation, or [] without a change; the decision is complete, gaps, pending or no_change; a change keeps its input fields without route and adds surfaces with {surface, site, state, reason, obligations}; interfaces holds the input fields and changes with {change_id, route}
         input: an obligation surface is {change_id, route, surface, site}; a change is identified by change_id and route; after_finding is a text, null or the reserved value unknown; the parties of an interface are exactly producer, consumers and verification owner
         reasons of gaps: interface_unknown, interface_unnamed, change_unknown, surface_unexpected, finding_unknown, surface_missing, surface_shared, publication_excluded, reuse_sites_unknown; the subject joins change, route, surface and site with an arrow; reason of an item: obligation_unlisted; origin of an expanded item: change; ID of a contract: contract:<path> → <heading>
         expansion: each scope from the implementation on reads the contracts and restrictions of changed interfaces; a surface obligation depends on the whole changed file, and with a recorded change dependencies are followed through the owners of their sections
         open: a surface of a deleted file closes only through a waiver or a condition known to be false; the route decision covers surfaces only; validate_coverage cannot notice an absent interface_unnamed gap about an interface that no change names; no input records an interface as unaffected
         architecture: delta returned, not applied
  notes: context-packet: validator none — unavailable
  notes: check: all 7 criteria met, no critical and 3 important findings, each with a wrong complete
         important: publication_required unknown with a waiver closes the publication surface, while the same record with true has the gap publication_excluded
         important: named reuse sites of a change without a finding are dropped without a gap
         important: a change of the file that holds a recorded contract, with an empty list of interfaces, drops the contracts and restrictions without a gap
         verification: 281 of 281 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, 41 of 42 mutants detected, 12000 random records equal to an independent decision in both checks; validator, lint and the deferred suites not run
         verification: review T-04 check none — unavailable
  notes: repair: findings 1 to 3 of the review, then the exclusion surfaces, the text on deleted files, the missing test, sections of a whole file and the separator in paths
         tdd: repair red — unit, contract — 11 of 15 new tests and 1 amended test fail, 4 new tests pin existing behaviour; 296 of 296 pass with a repaired copy outside the repository
         tdd: repair red digest — finding 1 → SurfaceTests test_publication_is_absent_only_with_a_recorded_reason, VagueChangeTests test_waiver_does_not_close_a_publication_that_may_be_required; finding 2 → VagueChangeTests test_reuse_sites_without_a_finding_are_refused, test_unknown_finding_needs_every_repair_surface_and_stays_a_gap; finding 3 → VagueChangeTests test_change_of_a_contract_file_must_name_every_interface_of_it, test_interface_that_another_change_names_is_still_unnamed; class → VagueChangeTests test_no_vaguer_value_of_any_field_turns_a_gap_into_complete, test_obligation_for_a_surface_that_its_change_does_not_need_is_a_gap; exclusion surfaces → ExcludedSurfaceTests (2); sections → ReferenceTests test_dependency_on_a_file_or_section_reaches_the_owners_inside_it; separator → ReferenceTests test_contract_path_that_holds_the_separator_of_an_id_is_refused, all in scripts/check-obligation-coverage.py
         tdd: test amended — SurfaceTests test_publication_is_absent_only_with_a_recorded_reason — a waived publication with an unknown requirement gave complete, now the gap publication_excluded, because unknown counts as required
         tdd: repair red output — OUTPUT bb15459e00e5a491c961749f59a13edd | sha256:5672b10b81eee3ae2a69fa3800d6f6b01891ff6a856102f20ade04b2c342b2ca | exit:1 | capture:complete
         tdd: repair green output — OUTPUT f107d640875653184e9a8ebdca3f3bd9 | sha256:e89bb29c60a851789fa0ed428664b7208dea4b183a8f28f4d8b6a8d87d2d4121 | exit:0 | capture:complete
         verification: 296 of 296 pass on Python 3.13 and 3.12, frozen test file unchanged since its commit, DeliveredDefinitionTest 5 of 5, 91 of 91 mutants detected; validator, lint and the deferred suites not run
         verification: 12000 random records with the new rules, 265 of them refused for sites without a finding, the others equal to an independent decision in both checks; no record with gaps before the repair is complete after it, and each new gap has one of the reasons finding_unknown, interface_unnamed, publication_excluded or surface_unexpected
         verification: 30000 random records and 30000 pairs without interfaces and changes against the module at the base commit — apart from the surfaces field of excluded rows and its digest, every difference comes from the evidence identity, two revisions of one record or change_unknown
         rows: an excluded row also holds surfaces and interfaces
         architecture: corrected delta returned, not applied
  notes: context-packet: validator none — unavailable (second check)
  notes: second check: verdict NEEDS WORK, the 7 written criteria pass their scenarios, no critical and 3 important findings
         important: publication_required is ignored for a change on the code route without a finding; true or unknown gives complete without a publication obligation, and an obligation for that publication gives surface_unexpected, so the correct record cannot be complete
         important: the interfaces that an obligation names are never compared with the changes and parties; a surface obligation that names report-format next to a change with interfaces [] gives complete, while naming the interface gives missing contracts or restrictions; the module docstring promises a gap here
         important: validate_coverage accepts edited records that contradict themselves: all changes removed while rows of origin change stay, another path in a change than its surface rows depend on, and a surface row without the changed file as dependency; each turned gaps into complete
         verification: 296 of 296 pass on Python 3.13 and 3.12; 41 of 42 mutants detected, the other shows a test gap for the changes of an interface row; 6000 random results without changes equal the module at the base commit apart from surfaces of excluded rows and its digest; 3464 malformed values raise only ValueError; validator, lint and the deferred suites not run
         verification: no frozen test removed or weakened; both amendments are recorded and right
         verification: review T-04 check none — unavailable
  notes: second repair: publication on the code route, interfaces that an obligation names, finished records that contradict themselves, the changes of an interface row, and contradictions between two statements as one class
         tdd: second repair red — unit, contract — 15 of 18 new tests fail, 3 pin existing behaviour: one of them detects the surviving mutant and one states a named limit; 314 of 314 pass with a repaired copy outside the repository
         tdd: second repair red digest — publication → StatementTests test_code_change_needs_a_publication_unless_none_is_required; interfaces of an obligation → StatementTests test_change_must_name_every_interface_of_the_items_for_its_surfaces, test_each_change_of_an_item_must_name_its_interfaces, test_item_that_names_an_unrecorded_interface_is_a_gap, test_surface_item_that_names_an_unrecorded_interface_has_both_gaps; finished records → FinishedChangeTests (8 failing); class → StatementTests test_no_statement_changes_alone_without_a_gap; correct records → StatementTests test_correct_record_of_every_kind_of_change_is_complete, all in scripts/check-obligation-coverage.py
         tdd: characterize — FinishedChangeTests test_interface_row_lists_only_the_changes_that_name_it fails for the mutant that lists every change; StatementTests test_code_change_that_needs_no_publication_cannot_have_one and test_interface_that_no_party_connects_with_an_item_is_not_noticed pass before and after
         tdd: test amended — none; the section lookup of the test reader is cached, without a change of any assertion
         tdd: second repair red output — OUTPUT 26cb1ea66f9a3e570e6d52777c10a12f | sha256:dcaff9c22c1dd38a437d63db810658899597c8898953da524f02965c21848384 | exit:1 | capture:complete
         tdd: second repair green output — OUTPUT 834b6abe8a3ae6979501d77f4b3e1cde | sha256:324b91f9a09c4a67f9f6a57be69e026a725cc98b7f8eae8994c794f446224669 | exit:0 | capture:complete
         verification: 314 of 314 pass on Python 3.13 and 3.12, frozen test file unchanged since its commit, DeliveredDefinitionTest 5 of 5, 140 of 140 mutants detected; validator, lint and the deferred suites not run
         verification: 12000 random records, 228 of them refused for sites without a finding, the others equal to an independent decision in both checks; from the first repair to this one a check changes from gaps to complete only where surface_unexpected for a code publication was its only problem, and from complete to gaps only with interface_unknown, interface_unnamed or surface_missing
         verification: 30000 random records and 30000 pairs without interfaces and changes against the module at the base commit — apart from the new fields of excluded rows and the digest, every difference comes from the evidence identity, two revisions of one record or change_unknown
         limits: listed in one place in the module text
         architecture: corrected delta returned, not applied
  notes: context-packet: validator none — unavailable (third check)
  notes: third check: verdict NEEDS WORK, interface:coverage-record and interface:obligation-map are met only in part, no critical and 2 important findings
         important: _check compares interfaces and surfaces for each claim, while the finished row unites both lists; when one list names the interface of an obligation and the other its surface, both checks give complete with unread contracts and no interface_unnamed, and validate_coverage and compare_arms refuse that own result
         important: a load that a party names as restriction and that two workflows load under different conditions gets condition_conflict for every role, because _restriction_claims gives a role without an own record both conditions; the same record without the interface is complete, and only an additional listed load obligation for each later role avoids it, which no text names
         verification: 314 of 314 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, 31 of 31 mutants detected, frozen tests not weakened; validator, lint and the deferred suites not run
         verification: 1908 checks of complete records and single removals for every kind of change without a deviation; 6000 random records without interfaces and changes equal the base commit apart from the new fields of excluded rows and the digest; 7500 malformed values raise only ValueError; 62 of 6000 random records with two different lists give a result that validate_coverage refuses, 0 after a trial merge of the claims of one key outside the repository
         verification: review T-04 check none — unavailable
  notes: third repair: the united obligation is judged in the check and in the validator by one function, the condition of a load that a party lists, and a party that lists an obligation for a surface
         tdd: third repair red — unit, contract — 7 of 9 new tests fail, 2 pin existing behaviour; 323 of 323 pass with a repaired copy outside the repository; test file sha256:f2dd812a8d63d1e745f325159419a47a1d29e97787b257ac5cda28c536ff0b05
         tdd: third repair red digest — united obligation → TwoListTests test_two_lists_that_each_record_a_half_are_judged_together, test_arms_whose_lists_each_record_a_half_can_be_compared, test_every_result_fits_itself_when_two_lists_differ_in_any_field; load as restriction → LoadRestrictionTests test_loads_with_other_conditions_in_two_workflows_do_not_conflict, test_role_without_the_load_reads_it_unless_every_condition_is_false, test_role_with_the_load_keeps_its_own_condition; party → TwoListTests test_party_that_lists_an_item_for_a_surface_needs_the_named_interface
         tdd: characterize — TwoListTests test_conflicting_item_still_shows_what_it_names and LoadRestrictionTests test_other_restriction_with_two_conditions_is_still_a_conflict pass before and after
         tdd: test amended — none
         tdd: third repair red output — OUTPUT daeb0a757093200564b23fc9837de8c8 | sha256:f0429275a42692c3fb837c6780209077fd5f83210f0d3e985d1eeb9b8efe836f | exit:1 | capture:complete
         tdd: third repair green output — OUTPUT 7b15c0e5fe6401f47a91a968344e416a | sha256:80207aa1ee6178cda09ea53acad94e13843b50df281e9c82690fc0148de3d044 | exit:0 | capture:complete
         verification: 323 of 323 pass on Python 3.13 and 3.12, test file unchanged since the red run, DeliveredDefinitionTest 5 of 5; 152 of 153 mutants detected, the other leaves the joined condition text unsorted and is detected in 7 of 12 runs with different hash seeds; validator, lint and the deferred suites not run
         verification: 12000 random records with two different lists and loads as restrictions, 244 of them refused for sites without a finding, the others equal to an independent decision in both checks and accepted by validate_coverage; the generator of the third check gives 0 of 6000 refused own results
         verification: from the second repair to this one a check changes from gaps to complete only where the false conflict of a load was the cause, and from complete to gaps only with interface_unnamed
         verification: 30000 random records and 30000 pairs without interfaces and changes against the module at the base commit — the kinds of difference are the same as after the second repair
         decision: a role without a load that a party lists must read it if any recorded condition is true, has the result unknown if none is true and any is unknown, and is free only if all are false; its row shows the joined conditions as text, which no evaluator reads
         architecture: corrected delta returned, not applied
  notes: context-packet: validator none — unavailable (fourth check)
  notes: fourth check: verdict DONE, all 7 criteria met, no critical or important finding; the two findings of the third check are closed
         verification: 323 of 323 pass on Python 3.13 (8.7 s) and 3.12, DeliveredDefinitionTest 5 of 5; validator, lint and the deferred suites not run
         verification: 7500 random records with two different lists, loads as restrictions and both routes against an independent decision for both checks (4 refused as input) — equal in every case, and validate_coverage accepts every own result; 800 permuted records give identical results
         verification: 36 kinds of change with a finding, publication and promise in every value — the full record is complete, and 954 single removals of an item, evidence, receipt, restriction or interface record are gaps; waivers complete except for a publication that may be required
         verification: 1500 random records without interfaces and changes equal the module at the base commit apart from the new fields of excluded rows, the digest and the gap interface_unknown for an obligation that names an unrecorded interface
         verification: 5600 malformed inputs and finished records raise only ValueError; 55 of 56 mutants detected, the other leaves the joined condition text unsorted and its detection depends on the hash seed
         verification: no frozen test removed or weakened; the last repair changed no test after its red commit
         Do Later: guidance for T-05 on specific restriction IDs, on loads that a party lists and on authorized contract files
         Optional: one deterministic test for the order of joined conditions
  notes: verification: review T-04 check none — unavailable
  branch: feat/obligation-change-expansion
  base_branch: feat/obligation-acceptance-evidence
  base_commit: 8b0ac8325ac3d35e7420afeee30aa7a7f871a87b
  commits: 4e1ba54d7b6007a8eaea3d697711be2a155e17a5 test: expand obligations from the actual changes, d204e55854086128b632e9ca4c805eabf715b03b feat: expand obligations from the actual changes, 727862beff0ca2707e8537c4b04c3cedc80ecc97 test: refuse vaguer descriptions of a change, e17ddfa7fae3fb09c1c3d5969caf787e7492abb0 fix: keep gaps visible when a change is described vaguely, 0993e3427179c4ec2a077f63b1b5e17fcc512d14 test: compare every statement about a change with the others, f730f910b076ff51729eb60013c8cb452693fbb3 fix: hold a change to the obligations and interfaces of its record, 162deb8a26949d2bcabb707f300fb291d55c0ca8 test: judge the lists of the author and the reviewer together, 582e98fcf24c9c6a629d2bbef3a93bc8851a0155 fix: judge united obligations and loads that a party lists, e5d68d52d38651d446f0a837ed66181a4a54b8a9 chore: update task records
  pr: none

T-05 | Coverage command and guidance | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — third check DONE, 9 of 9 criteria met, no critical or important finding
  target_files: scripts/measure-context.py, scripts/check-obligation-coverage.py, docs/OBLIGATION-COVERAGE.md, docs/README.md, docs/USAGE.md, scripts/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: tdd: integration, contract — 46 failing new tests, AC coverage 9/9, plus 3 pins of existing behaviour
         tdd: red digest — AC-02 → CoverageCommandTests test_load_with_an_omitted_feature_is_included_with_an_unknown_condition; AC-06 → CoverageCommandTests test_renamed_owner_heading_is_a_gap_until_it_is_restored; AC-09 → CoverageCommandTests test_obligation_of_the_review_list_alone_is_open_until_it_is_proven; AC-12 → CoverageCommandTests test_changed_pinned_source_blocks_and_is_not_eligible; AC-14 → CoverageCommandTests test_two_arms_without_the_required_verdict_are_denied; source-reader → LiveReaderTests (9), LiveLoadTests (7); coverage-record → CoverageCommandTests test_printed_record_equals_the_direct_call; change-expansion → CoverageCommandTests test_routes_and_interfaces_of_the_printed_record_show_the_changes; boundary → PinnedOperationTests (2 pins), CopiedMeterTests (3), CoverageInputFileTests (7); one name for each file → SecondNameTests (6); changes during the call, repetition, authorized paths and exit codes → CoverageCommandTests (12 in all); guide → GuidanceTests (2), all in scripts/check-obligation-coverage.py
         tdd: characterize — PinnedOperationTests (2) pin output and exit codes of 14 calls of the existing operations, recorded with the unchanged meter; LoadRestrictionTests test_joined_conditions_of_three_loads_have_a_fixed_order passes on unchanged code and fails for the mutant without the sorting
         tdd: red output — OUTPUT 6676fec8625a993ea9415c8127691ae6 | sha256:f9428a6ae7f44a8c27ea4c67ad577dd3fbbef18a344c423eae6632bd15beb3d0 | exit:1 | capture:complete
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: green output — OUTPUT 6367a6875964db8e9021a3a850892d48 | sha256:a04199d0b81dbcc545f9a5d2aaeb5873d5e50e7a6df054133bde349bbf62d269 | exit:0 | capture:complete
         verification: 372 of 372 pass on Python 3.13 and 3.12, frozen test file unchanged since its commit, DeliveredDefinitionTest 5 of 5, 45 of 46 mutants of the meter detected, the survivor changes no result; validator, lint and the deferred suites not run
         verification: on this repository with --root and --work as one tree, three workflows and one changed script, both phases reach complete with 99 expected items in about 0.2 s; the other operations load no new module and start as fast as before
         readings: two names for one file, a missing base option, an unregistered feature value and a broken load declaration are invalid input; loads also return the workflow file; a file that changes during the call is source_unavailable
         open: two checkouts of one repository as --root and --work are different files, so a change in one is not recognized as a change of a contract in the other
         architecture: corrected delta returned, not applied
  notes: context-packet: validator none — unavailable
  notes: check: verdict NEEDS WORK, 8 of 9 criteria met, the boundary criterion only in part, no critical and 3 important findings
         important: a load whose declaration names a renamed or repeated section gives complete with exit code 0, although `measure` reports section-missing for the same root and the guide promises exit code 2 for a broken load declaration; no test covers it (AC-06, broken references after a heading rename)
         important: a feature with the name `path` ends with exit code 3 and internal-error instead of 2, because named_paths also walks the names of features (boundary criterion, exit code table of the guide)
         important: a file whose name holds `|` is source_unavailable for ever, so a correct record that names it can never be complete, and the guide does not name this limit
         verification: 372 of 372 pass on Python 3.13 (10.4 s) and 3.12, DeliveredDefinitionTest passes; validator, lint and the deferred suites not run
         verification: loads of 47 workflows and both harnesses with 40 feature sets each equal the graph in 3760 of 3760 calls; the guide example returns 0 when followed; 17 calls of the other operations equal the base commit in output and exit code; 27 of 30 mutants detected, one survivor is the first finding and one changes no exit code
         verification: no frozen test removed or weakened
  notes: verification: review T-05 check none — unavailable
  notes: repair: findings 1 to 3 of the review and the accepted proposals
         tdd: repair red — integration, contract — 7 of 12 new tests fail, 5 new tests pin existing behaviour, no earlier test amended; 384 of 384 pass with a repaired copy outside the repository
         tdd: repair red digest — finding 1 → LiveLoadTests test_load_of_a_missing_or_repeated_section_is_refused_whatever_its_condition, test_section_that_a_loaded_rule_names_is_checked_too, test_load_without_its_file_is_a_gap_unless_its_condition_is_false, test_missing_link_target_behind_a_false_condition_is_refused; finding 2 → SecondNameTests test_names_that_a_caller_chooses_are_no_paths; second name during the call → SecondNameTests test_second_name_that_appears_during_the_call_never_gives_complete; import of the transform → CopiedMeterTests test_transform_that_fails_while_it_loads_makes_no_decision; pins → LiveLoadTests (2), SecondNameTests (3), all in scripts/check-obligation-coverage.py
         tdd: repair red output — OUTPUT 63ea93ca8d5f0f9ee0a5d03bdf937807 | sha256:b545d4f9ffd29c787bb89b995b0ed4777841fb73712cd808cc1e27a0d0a53c19 | exit:1 | capture:complete
         tdd: repair green output — OUTPUT ac23dcf8d1a2b827021deaddadeef6ff | sha256:deae12e5705c04dce4e3f222043aaaa048ea7e309ab450a4fb371149574ebd4e | exit:0 | capture:complete
         verification: 384 of 384 pass on Python 3.13 and 3.12 with the test file of the red run, every mutant of the changed functions detected, loads of 47 workflows and both harnesses accepted, this repository still reaches complete in about 0.2 s; validator, lint and the deferred suites not run
         readings: a load of a missing or repeated section is invalid input whatever its condition is; a missing loaded file is a gap, and invalid input when its condition is false or the file belongs to no row
         architecture: text of the entry still correct, no new delta
  notes: context-packet: validator none — unavailable (second check)
  notes: check: second verdict NEEDS WORK, all 9 criteria of the leaf met by their tests, findings 1 to 3 of the first check are repaired, no critical and 1 important finding
         important: a list that names a load with several ways and copies its printed condition, as the guide requires, is refused with exit code 2, because evaluate_condition refuses `(first) or (second)`. It concerns atomic-execution-tests and atomic-validation-check of this repository. Any other condition text is a condition_conflict, so the sealed baseline of an arm cannot list this load although the guide says that it must (REQ-14, guide sections Loads and Comparisons). No test lists such a load
         verification: 384 of 384 pass on Python 3.13 (11.5 s) and 3.12 (11.9 s), 23 of 23 mutants of the meter detected, 18 calls of the other operations equal the base commit in output, error text and exit code without the transform, 17 states of load declarations give no unsigned complete, 6 workflows on both harnesses reach complete, loads of all workflows and both harnesses accepted; validator, lint and the deferred suites not run
         verification: no frozen test removed or weakened, the last test commit only adds lines
  notes: verification: review T-05 check none — unavailable
  notes: repair: finding of the second review and the accepted proposals
         tdd: second repair red — integration, contract — 8 of 9 new tests fail, 1 new test pins existing behaviour, no earlier test changed, one test helper got an optional parameter
         tdd: second repair red digest — finding → ListedLoadTests test_listed_load_with_several_ways_has_the_result_of_the_derived_load, test_one_true_way_is_enough_although_another_is_unknown, test_all_derived_loads_can_be_listed_with_their_printed_text, test_sealed_baseline_with_every_derived_load_compares_two_arms, test_listed_load_is_accepted_again_after_a_file_changed, test_condition_that_is_not_the_text_of_a_load_is_refused; unregistered feature or value → ListedLoadTests test_condition_with_an_unregistered_feature_or_value_is_refused, test_registered_comparison_without_an_observation_stays_unknown; pin → ListedLoadTests test_load_declaration_accepts_only_joined_comparisons, all in scripts/check-obligation-coverage.py
         tdd: second repair red output — OUTPUT 6861e0ecdb7973dace3fed53a2c6a21f | sha256:8225ace25b5be4e3b500041a185d169d163517969ea85ccf3ff41b5a86d25bff | exit:1 | capture:complete
         tdd: test added after the code — two surviving mutants showed gaps; test_listed_load_is_accepted_again_after_a_file_changed and one more unregistered text were added, no assertion changed; the final file fails with the committed meter in a copy: OUTPUT db93cddbcd9e973e54c2c4dd495ece94 | sha256:a5e7de37fe6019bb9607c32bee93259e2b3decef0f28afa32e5f6ad700b6d3a2 | exit:1 | capture:complete
         tdd: second repair green output — OUTPUT 09bb3995a7684d63087da7b1e2fb7f98 | sha256:718ff9ea4eb6543e2ff847e774fdd5c90cdaee7635c0838320fbf837b3041057 | exit:0 | capture:complete
         verification: 393 of 393 pass on Python 3.13 and 3.12, all 19 mutants of the changed functions detected, all derived loads of 47 workflows and both harnesses can be listed in 376 calls, a sealed baseline with every derived load compares two arms as equal for atomic-validation-check and atomic-execution-tests; validator, lint and the deferred suites not run
         readings: ways in another order are refused; a feature without a value is accepted under any name
         architecture: text of the entry still correct, no new delta
  notes: context-packet: validator none — unavailable (third check)
  notes: check: third verdict DONE, 9 of 9 criteria met, no critical and no important finding
         verification: 393 of 393 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5; validator, lint and the deferred suites not run
         verification: 60000 generated condition texts, malformed ones included, are accepted, refused and evaluated as an independent reading of the guide expects
         verification: the task of the guide done once on an exported copy with four roles, one code change after a finding, one interface, a sealed list with all derived loads and evidence — before and after complete with 132 items, two arms in separate trees equal, both without the verdict denied
         verification: 30 of 31 mutants of the meter detected by the command tests, the other only lets NaN reach the validators, which refuse it too; 10 of 11 mutants detected by the test of their own criterion, the other (always the check before) by four other tests
         verification: 12 calls of the other operations equal the base commit without the transform, apart from the engine digest, the inputs digest that includes it and the name coverage in the usage text
         verification: no test line removed since the base commit, the test files are unchanged between each test commit and its implementation commit
         Do Now: 1 proposal for the guide. Optional: 3 open
  notes: verification: review T-05 check none — unavailable
  notes: addition: the guide says how a review list is sealed, which fields a comparison has and how to get the digest of a dependency; no code changed
         tdd: characterize — CoverageCommandTests test_obligation_of_the_review_list_alone_is_open_until_it_is_proven has one more case that pins existing behaviour and fails when the check is always `before`
         tdd: addition red — CoverageCommandTests test_digest_command_of_the_guide_seals_an_accepted_list fails without the command in the guide
         verification: 394 of 394 pass on Python 3.13 and 3.12, every statement added to the guide was checked by a run
  branch: feat/obligation-coverage-command
  base_branch: feat/obligation-change-expansion
  base_commit: e5d68d52d38651d446f0a837ed66181a4a54b8a9
  commits: 62fab4bb853af2256b75967955b4479fb8f0355a test: decide obligation coverage of live files with the meter, 06496b976704a54d3e58f40be137e448ddbfaf79 feat: decide obligation coverage of live files with the meter, cca565e83af723dfa943118584b8785e14d1e227 test: refuse broken section references in obligation coverage, a65696d220a612e82897141282a2504de4f2b462 fix: refuse broken section references in obligation coverage, b061d24bc1ab5122a7a5356cfeb6b218e37c2088 test: list derived loads with their printed conditions, a6fd2a844edd0d91353e1a1b18f69b54b244f9c2 fix: read the printed condition of a load in a listed obligation, 497946d390f72ddc99d5dc756deadbab4af9416c docs: explain how a review list is sealed and arms are compared, b2ade6f0da2b19a0d2c8af35398c28ac5e458bee chore: update task records, 656c15341fb2b9090ef0734424634f5e947ecdcf chore: update task records
  pr: none

T-06-fix-dependency-sections | Dependencies across spellings of one section | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — all 5 criteria met, both findings about section spellings resolved
  target_files: scripts/obligation_coverage.py, scripts/check-obligation-coverage.py, docs/OBLIGATION-COVERAGE.md
  blocker: none
  notes: the row and block ID is T-06 while the leaf runs, because the session checkpoint keys the directory by its number; the full fix ID returns after the execution receipt
  notes: context-packet: implementer none — unavailable
  notes: tdd: integration, contract — 15 failing tests and 2 pins, AC coverage 5/5, no earlier line changed; 411 of 411 pass with a repaired copy outside the repository on Python 3.13 and 3.12
         tdd: red digest — stale evidence (AC-07) → SpellingTests test_dependency_and_owner_in_different_spellings_share_what_the_owner_needs, test_owner_of_a_whole_file_is_followed_from_the_heading_that_holds_all_of_it, test_chain_and_cycle_with_mixed_spellings_name_each_section_once, test_revoked_file_behind_another_spelling_blocks, SpelledCommandTests test_changed_dependency_of_a_repaired_owner_makes_every_surface_stale; children → SpellingTests test_owner_of_a_child_is_followed_in_every_spelling, test_only_a_part_of_a_dependency_brings_its_own_dependencies, test_sections_with_equal_headings_stay_apart; spelling → OneSectionTests test_records_that_differ_only_in_a_spelling_have_the_same_rows, test_two_lists_with_two_spellings_name_one_dependency, test_changed_file_and_the_heading_that_holds_all_of_it_are_one_dependency, test_receipt_and_evidence_count_for_every_spelling_of_their_section_alone, test_old_receipt_and_evidence_in_another_spelling_are_stale; unreadable → UnreadableSectionTests test_section_that_only_another_role_may_read_is_still_followed; two arms → SpelledArmTests test_contract_that_one_arm_excludes_and_the_other_requires_is_denied, all in scripts/check-obligation-coverage.py
         tdd: characterize — UnreadableSectionTests test_headings_alone_decide_when_a_section_cannot_be_read and SpelledArmTests test_exclusions_of_other_contracts_or_roles_do_not_decide pin existing behaviour that the repair must keep
         tdd: red output — OUTPUT 0c3736f776ee4ee31668a5abbda73a69 | sha256:1b128e763208f1153b2972c380210977034828a1c56a1ff627340341d28d2986 | exit:1 | capture:complete
  notes: survey of every comparison of headings or places
         | Place | Effect of another spelling | Decision |
         |---|---|---|
         | `_holds`, `_reachable` | false complete: a dependency, a stale state or a revoked file behind it is not seen | correct: live ranges, headings alone if a part cannot be read |
         | `depends_on` of one row (`_links`) | asks twice: two rows for one section | one row for each readable section, the whole file before a heading |
         | receipts (`_receipt_lookup`) | only refuses, asks twice: `receipt_missing` | match by section, because a united row prints one spelling |
         | inputs of evidence (`_input_reason`) | only refuses: `inputs_incomplete` | match by section for the same reason |
         | exclusions of two arms (`compare_arms`) | false equal: the ID of a contract holds its heading, so an excluded contract is not recognized in the other arm | correct from the headings, because a comparison reads no file; what the arm is known to require under another heading is no difference |
         | whole contract file against the heading around all of it, in two arms | can still be `equal`: no finished record shows the length of the file | limit, named in the module and the guide |
         | missing and extra IDs of two arms | only refuses or shows `extra` | keep |
         | owner of one obligation ID (`_conflicts`) | only refuses: `owner_conflict` | keep, the guide says so |
         | waiver of a contract ID | only refuses: the waiver is ignored | keep, the guide says so |
         | contract named in two ways by two parties | two rows, both required | keep, one receipt is enough after the repair |
         | pinned loads (`load_unpinned`) | only refuses: a load is pinned as the whole file | keep, the guide says so |
         | pinned sources, authorities, digests of evidence inputs | none, each is resolved by itself | keep |
         | revocation, used paths, changed contract files, second names in the meter | none, only paths count | keep |
         | transfers, repeats, static size | none, byte ranges count | keep |
         | links of changes, surfaces and interfaces | none, they use IDs and whole files | keep |
         | declared sections of loads in the meter | none, the meter resolves them itself | keep |
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: green output — OUTPUT 1bb7256a0d6f3a7ce1a7b2a401f849bd | sha256:8072c797a5beb592ded5b19a46266871ca7413cd973cf696bdd8fe9cce789bd1 | exit:0 | capture:complete
         tdd: tests added after the frozen set, no earlier line changed — UnreadableSectionTests test_section_that_one_role_alone_may_read_is_still_followed fails with the unrepaired module; test_two_sections_that_cannot_be_read_stay_two_dependencies, SpelledArmTests test_arms_that_waive_one_of_two_overlapping_contracts_alike_are_equal and test_whole_contract_file_and_a_section_of_it_are_two_contracts pin existing behaviour, and each fails for a mutant of the repair
         verification: 415 of 415 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, 26 of 27 mutants of the changed functions detected; the survivor ignores conflicting items of an arm that is incomplete anyway; validator, lint and the deferred suites not run
         verification: seven spellings and both repair routes of the review start with exit code 0 and give exit code 1 after the change; the guide example returns 0; this repository with three workflows and one change is complete with 88 items in about 0.25 s, and the record with one spelling is the same as before
         verification: map of chained obligations from memory, load average 9 to 12 on this machine — 400 take 0.6 to 0.7 s, before 7.3 s in separate files and 20.4 s in one file; 800 take 2.6 to 2.8 s. The review measured 1.6 s and 5.7 s on a loaded machine
         readings: a rule that treats a whole contract file and any heading of it as one contract would deny a correct pair in which the arms change two interfaces of one file, so it stays a limit
         architecture: text of the entry still correct, no new delta
  notes: context-packet: validator none — unavailable
  notes: check: verdict NEEDS WORK, all 5 criteria of the leaf met by their tests and by own runs, no critical and 1 important finding against step 4 of the description
         important: `_excludes_needed` compares the exclusions of two arms by ID after it removes every ID that both arms exclude. Observed with the command, one interface, role reviewer: arm one names a contract only as `## Limit` and waives it, arm two also waives `## Limit` but still requires the same section as `# C → ## Limit`. The result is `equal` with exit code 0 in both orders, although arm one drops a reading that arm two requires (REQ-13, REQ-14). The guide says that two spellings count as one contract and names only the whole file as a limit
         important, same cause: arm two against an arm that requires only `# C → ## Limit` is `denied` with `exclusion_differs`, although both arms require the section. Before the repair this pair was `equal`
         recommendation: an exclusion differs if the arm requires the contract in no spelling and the other arm requires it in any. Add a failing test for both pairs first
         verification: 415 of 415 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, no test line removed
         verification: 6000 generated records agree with an independent rule for followed dependencies, lose none that the former comparison found, name no section twice and keep their rows when only the spelling differs; receipts and evidence of another section with equal bytes, another role, attempt, epoch or revision do not count
         verification: seven spellings and both repair routes of the review start with exit code 0 and give exit code 1 after the change; validator, lint and the deferred suites not run
  notes: verification: review T-06 check none — unavailable
  notes: repair: finding of the review about `_excludes_needed`
         tdd: repair red — integration — 5 of 8 new tests fail with the previous module, 3 pin existing behaviour, no earlier line changed
         tdd: repair red digest — pairs of the finding → SpelledArmTests test_shared_waiver_does_not_hide_what_one_arm_still_requires, test_waiver_of_a_second_spelling_is_no_difference_while_the_section_is_required; place and ID → test_whole_file_and_the_heading_around_all_of_it_are_one_required_contract, test_equal_ids_or_equal_waivers_are_no_difference_in_different_versions, test_conflicting_contract_counts_as_required; pins → test_another_section_with_the_same_last_heading_does_not_replace_a_waived_one, test_required_section_that_the_records_do_not_prove_to_be_the_same_is_denied, test_copy_of_a_file_or_another_obligation_does_not_replace_what_is_waived
         tdd: repair red output — OUTPUT dafb0a1d1a0884138122cacfb39d9336 | sha256:925713bc8e8deb7ce3645dc511fe0ba8e8e4547d6413c5fed4f8c0d560e11a1a | exit:1 | capture:complete (final test file with the previous module in a copy outside the repository)
         tdd: three of the eight tests were written after the first form of the code, because mutants showed gaps; the run with the first five is OUTPUT c25ebdaf929db5a6969fd371bcb1880b | sha256:e018a39833575a2f984f3dbdff303ea9d28ea86c8957de1407c14688c954cb16 | exit:1 | capture:complete
         tdd: repair green output — OUTPUT daeb48190c41a3fa0d5bc0b3b0da96f7 | sha256:f4880e40463ab96c171035a81e54f07b610d3cdcff724e2e3d4cac2712c2ffe8 | exit:0 | capture:complete
         verification: 423 of 423 pass on Python 3.13 and 3.12; 624592 generated cases agree with a model of the real places except for denials out of doubt and the named limit of the whole file, and no other wrong `equal` remains; 21 of 22 mutants of the comparison functions detected or removed with the code, the survivor denies only for ordinary IDs that hold the separator; validator, lint and the deferred suites not run
         readings: a still required contract excuses an exclusion only with an equal ID, or equal bytes at the same place in both records. With headings alone, `# Annex → ### Detail` would excuse a waived `## Keep evidence → ### Detail` and the result would be a wrong `equal`
  notes: context-packet: validator none — unavailable (second check)
  notes: check: second verdict DONE, all 5 criteria of the leaf met, the finding of the first check is repaired, no critical and no important finding
         verification: both pairs of the finding by command, `denied` for the dropped contract in both orders and `equal` for the arm that still requires the section
         verification: 120000 arm decisions agree with a model of the real sections: 28927 dropped contracts are all denied, the only hidden ones are a whole file against the heading around all of its text, and with one spelling, one version and readable rows without a conflict no correct pair was denied
         verification: the limit of the guide is true in both directions, different versions of a file give `denied`
         verification: 423 of 423 pass on Python 3.13 and 3.12, DeliveredDefinitionTest 5 of 5, no test line removed; the seven spellings, both repair routes and the earlier scenarios give the expected results; validator, lint and the deferred suites not run
         Optional: 1 proposal for the guide
  notes: verification: review T-06 check none — unavailable
  branch: fix/obligation-section-spellings
  base_branch: feat/obligation-coverage-command
  base_commit: 656c15341fb2b9090ef0734424634f5e947ecdcf
  commits: 7026ecbefea6757858ee0aab9e08a8661a730cc9 test: follow obligation dependencies across section spellings, e4937e6d3399f6e755c6aedb2278b2fa32ce2113 test: keep unreadable sections and equal waivers apart, 366f6243feb9bff7d5e5cce4eb0da66d27a6f381 fix: follow obligation dependencies by the place of a section, aac06fc5907a4eca87b85646dcfb763f05452069 test: compare waived and required contracts of two arms, b486d642951c9666a91206a4220fd5d5b6d310a9 fix: deny arms when only one still requires a waived contract, 6a84fb4fa1256c70f67e731862882a84dd3330a0 chore: update task records, fd59eb67ebaa3c43555804f1e0c8a292b362589f chore: update task records, ac2bbca1a07a30f106c3a5989ced3e6cacb8c2d4 chore: update task records
  pr: none

## Execution Report
- T-01: reviewed — obligation map and source ownership, final independent verdict DONE
- T-02: reviewed — reading receipts, task pin and transfers, final independent verdict DONE
- T-03: reviewed — acceptance evidence and arm comparison, final independent verdict DONE
- T-04: reviewed — change expansion and separate routes, three repairs, final independent verdict DONE
- T-05: reviewed — coverage command and guidance, two repairs, final independent verdict DONE. The guide gained the sealing rule and the comparison fields after that verdict; the check of the whole specification covers this addition.
- T-06-fix-dependency-sections: reviewed — dependencies, receipts and arms follow the place of a section in every spelling, one repair, final independent verdict DONE

Completed 6, blocked 0, deferred 0, not reached 0. No composite.
spec-run: proposals retained for post-delivery review; no application. Do Now of T-04 and T-05: settled.
Deferred to the single final run of the specification: full contract validator, the new suite on two Python versions, instruction, guard, inventory, packet, capture, deployment and test runner suites on the final revision.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Interface source-reader — section(path, heading) returns a status, the SHA-256 of the exact section bytes and its zero-based half-open byte range, range_digest(path, start, end) returns a digest or null, and loads(workflow, harness, features) returns each load path with its condition and three-valued result. | PASS: LiveReader and `SourceReader`. LiveReaderTests (exact bytes, ranges, statuses), LiveLoadTests. Own run: loads of 47 workflows on both harnesses, 94 calls, every printed condition evaluates to the printed result |
| Interface obligation-map — build_map returns the expected items keyed by role, phase and obligation ID with source, condition result, proof kind and origins, together with the conflicting claims, unresolved sources and excluded items with reasons, all sorted deterministically. | PASS: `build_map`, `_obligation_map`. ObligationMapTests, OwnershipTests, ConditionTests. Own run: 119 rows from four roles, shuffled lists give an equal record |
| Interface reading-view — check_before gives every item one reading state of current, missing, stale or pending with its receipt reference and reason, each scope a pin state with eligible sources, and the transfers a delivery and repeat count or null with a reason. | PASS: `check_before`, `_compare_pin`, `_transfer_summary`. ReceiptTests, PinTests, TransferCountTests. Own run: resumed epoch stale, changed release keeps 32 eligible sources, counts null with a reason without observation |
| Interface coverage-record — check_before and check_after return schema version 1 of kind coverage with the expected and observed sets, covered, missing, conflicting and stale IDs with source references, separate reading, technical and procedural states and the decision complete or gaps, and validate_coverage accepts exactly that shape. | PASS: `_check`, `validate_coverage`. CoverageRecordTests, FinishedRecordTests. Own run: each printed record passed the validation of the command, a tampered decision is refused with exit code 2 |
| Interface change-expansion — the coverage record holds one result for each route with its surface gaps and one row for each changed interface with producer, consumers and combined verification owner. | PASS: `_route_rows`, `_interface_rows`. SurfaceTests, InterfaceExpansionTests. Own run: code `complete` next to documentation `gaps`, interface row with producer, consumer and verification owner |
| An obligation leaves the expected set only through a known false condition or a waiver with a current authority document, and it stays visible with its reason. | PASS: `_obligation_map`. ConditionTests, test_waiver_without_a_current_authority_removes_nothing. Own run: current waiver excludes, wrong authority digest leaves the gap, false condition is shown in `excluded` |
| A receipt counts only for its own role, phase, attempt and epoch, proves delivery of exact bytes and never replaces evidence of an outcome. | PASS: `_receipt_lookup`, `_judge`. test_receipt_that_differs_in_one_part_of_its_scope_does_not_count, test_receipt_never_replaces_evidence. Own run: no reviewer receipts gives 28 gaps, no verdict gives `evidence_missing` |
| The expected set after an action is the union of derived, author and independent items, so a shorter list never removes an obligation and no result changes a baseline. | PASS: `_claims`. test_shorter_author_list_removes_no_item_of_the_review_list. Own run: an empty author list keeps all 119 rows |
| The transform opens no file, the command writes no file, and neither uses the network or a clock. | PASS: No I/O import in the module. test_check_opens_no_file_and_leaves_its_input_unchanged, test_launcher_decides_without_writing_a_file. Own run: `git status` unchanged after every scenario |
| Every existing operation of the instruction meter keeps identical standard output and exit codes, and it needs no new file. | PASS: PinnedOperationTests, which also pass with the meter of the base commit. Own run: 8 calls (check, measure, evidence and one compare without input files) equal the base in exit code, output and error text apart from digests of the engine; a meter copied alone works |
| Token counts, byte sizes, durations and expenses never influence a coverage or equivalence decision. | PASS: `_validate_measurements`, `compare_arms`. test_measurements_are_shown_and_never_decide, test_treatment_differences_and_resources_never_decide. Own run: a candidate with one token is denied without the verdict |
| Equal frozen inputs and live sources give the same record for any order of the input lists. | PASS: `_normalized`, sorted sets. test_permuted_lists_give_an_identical_record. Own run: shuffled scopes, receipts, evidence, obligations and pins give an equal record |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 — Given conflicting owners for one rule, when evaluated, then the map rejects both until reconciled. | PASS: OwnershipTests. Own run: both claims in `conflicting` with `owner_conflict`, exit code 1 |
| AC-02 — Given an unavailable policy feature, when evaluated, then the target is included and its effective condition recorded. | PASS: ConditionTests, test_load_with_an_omitted_feature_is_included_with_an_unknown_condition. Own run: 24 loads with an unknown condition stay expected and show the condition |
| AC-03 — Given a code change affecting an adjacent consumer with a previously unseen restriction, when evaluated, then the consumer contract and restriction appear before implementation. | PASS: InterfaceExpansionTests. Own run: before implementation the contract is `source_unauthorized` and the restriction `obligation_unlisted`; closed after listing and reading |
| AC-04 — Given a changed command example that now promises new behavior, when evaluated, then the page, parser, help, generated pages, links and affected implementation enter review. | PASS: SurfaceTests test_command_example_with_new_behavior_brings_every_surface_into_review. Own run: nine surfaces open, page, parser, help_text, rendered_examples, generation, incoming_links and implementation among them |
| AC-05 — Given a missing testing receipt after planning, when evaluated, then implementation cannot proceed on the planning receipt alone. | PASS: test_missing_tests_receipt_blocks_implementation_until_it_is_current. Own run: exit code 1, `missing` names the tester obligation |
| AC-06 — Given a reviewer finding an omitted requirement or renamed heading, when evaluated, then acceptance stops until the source is resolved and the evidence is supplied. | PASS: test_renamed_owner_heading_is_open_until_it_resolves, test_renamed_owner_heading_is_a_gap_until_it_is_restored. Own run: `source_missing`, exit code 1 |
| AC-07 — Given an updated source after a finding, when evaluated, then reproduction, all reuse sites, integrated revision, memory and required publication proof are rechecked. | PASS: `_with_dependencies`, `_holds`, `_REPAIR_SURFACES`. RepairTests, SpellingTests, test_changed_dependency_of_a_repaired_owner_makes_every_surface_stale. Own run: the updated source leaves 9 stale rows. A changed dependency of the fix leaves 8 stale rows, exit code 1, with one spelling and with two spellings of its section |
| AC-08 — Given the same unchanged fragment delivered twice, when evaluated, then both deliveries and the repeat are reported when observed, otherwise the counts are unknown. | PASS: TransferCountTests. Own run: 2 deliveries and 1 repeat, null with `not_observed` otherwise |
| AC-09 — Given an obligation known only to the reviewer, when the after check runs, then it reports that missing ID and returns 1 until evidence or verified exclusion is supplied. | PASS: test_obligation_of_the_review_list_alone_is_open_until_it_is_proven. Own run: exit code 1 with the ID, 0 after a current waiver |
| AC-10 — Given a complete author receipt and no reviewer receipt, when the reviewer invokes the before check, then the reviewer gap is reported even with identical source digests. | PASS: test_reviewer_needs_a_receipt_of_its_own_for_equal_bytes. Own run: 28 reviewer rows missing although the other roles read the same files |
| AC-11 — Given one delivery recorded twice and one subsequent delivery of the same bytes under a new ID, when summarized, then two deliveries and one repeat are counted. | PASS: test_replayed_record_is_not_a_delivery_of_its_own. Own run: replay of t1 and new t2 give 2 deliveries and 1 repeat |
| AC-12 — Given a new default release during repair, when a worker resumes, then only the original verified sources are eligible and missing sources stop that action. | PASS: PinTests, test_changed_pinned_source_blocks_and_is_not_eligible. Own run: `pin_changed`, exit code 1, unchanged sources stay eligible |
| AC-13 — Given fewer tokens but absent verifier evidence, when compared against the independent baseline, then the change fails even if its own checklist passes. | PASS: test_cheaper_arm_without_verifier_evidence_is_denied, SpelledArmTests. Own run: `denied`, exit code 1, also if one arm alone waives a contract under another heading |
| AC-14 — Given a required review missing from both authors' lists and a reading receipt without the verdict, when coverage is compared, then both arms report the missing decision and equivalence is denied. | PASS: test_verdict_that_both_arms_omit_is_missing_in_both, test_two_arms_without_the_required_verdict_are_denied. Own run: verdict in `missing` of both arms, also when both authors omit it |

### Off-limits
| Constraint | Status |
|---|---|
| No change to the behavior or output of the existing check, measure, compare, obligations and evidence operations. | PASS: the diff of the meter adds one subcommand and functions. PinnedOperationTests and 8 own comparisons with the base commit are equal. The deployment and tiering suites passed in the final run |
| No copied rule text, automatic shortening of mandatory inputs or project-wide content index. | PASS: no rule or workflow file in the diff, rows hold references and digests only, unknown conditions stay required |
| No replacement of independent review and no edit of an obligation baseline by a result or an experimental list. | PASS: an absent or dependent review list is a gap, no code writes a list |
| No call of the new operation from a workflow, rule, hook or installer in this increment. | PASS: search of `rules/`, `workflows/`, `harness/`, `hooks/` and `scripts/` finds no caller |
| No durable store, cache, network access, live data, paid run, deployment or edit of installed copies. | PASS: the diff has no store, cache or network code, the command only prints. No installed copy is in the diff |
| No change to the frozen validator inventory, its baseline or its check identities. | PASS: no file under `tests/` and no validator file in the diff. The validator itself passed in the final run |
| No change to scripts/retro_delivery.py, its report shape or existing delivery reports. | PASS: not in the diff |

### Check Findings
- No check that was run failed. `scripts/check-obligation-coverage.py`: 423 of 423 on Python 3.13 and 3.12. `scripts/check-run-tests.py DeliveredDefinitionTest`: 5 of 5.
- resolved: AC-07 failed at b2ade6f0 for two spellings of one heading, see finding 1 of the code review. Checked again at b486d642.
- The final run on `6a84fb4f` passed: contract validator (1010 passed, 0 failed, 2 skipped), instruction lint, context tiering, deployment, inventory and guard suites. The packet, capture, scoped verification and finalization record suites failed in one test each, which compares the file count in the architecture record. See `### Failed attempts`. `run-tests.sh` supports only Linux and was not run, its own suite passed. See `## Final Verification`.

verification: review task contract none — unavailable

## Code Review

### Findings
1. **important, resolved** — `scripts/obligation_coverage.py`, `_holds` and `_with_dependencies`. Dependencies were followed by the text of headings, so a section named in two accepted spellings hid a changed dependency and the result stayed `complete` (REQ-07, AC-07). Repaired in 366f6243: the live byte ranges decide, and the headings only if a part cannot be read.
   - Evidence: the reproduction of the repair route now gives `gaps`, exit code 1 and 8 stale rows for both spellings. Seven spellings start with exit code 0 and give exit code 1 after the change. 6000 generated records agree with an independent rule, and no dependency that the former comparison found is lost.
2. optional — `docs/OBLIGATION-COVERAGE.md`, Result. `protective_action_allowed` is not mentioned. An allowed protective action still returns exit code 1 with `gaps` (observed), so a caller of the guide alone cannot see that it may proceed.
3. optional — `docs/OBLIGATION-COVERAGE.md`, Evidence. It does not say that a `decision` by the author or by an implementing or repairing actor proves nothing (`decision_dependent`, observed), nor that `approval` and `carried` need an authority document.
4. optional — `docs/OBLIGATION-COVERAGE.md`, Review list. The fields `assignment_id`, `revisions` and `work_started_at` of `review` are required, but the section does not say what to put there or that `revisions` is never compared with the delivered revision.
5. optional — `scripts/obligation_coverage.py`, `_with_dependencies`. The owners are now indexed by path and the cost is much lower: 100 chained obligations take 0.3 s, 400 take 1.6 s and 800 take 5.6 s, before 0.4 s, 8.4 s and 62.6 s. It still grows faster than the length of the chain. No action is needed for present sizes.
6. optional — `scripts/README.md`, row of `obligation_coverage.py`. It repeats most rules and limits of the module text in one table cell, and the knowledge delta repeats them again. A short row with a link to the guide would avoid four copies that must agree.
7. **important, resolved** — `scripts/obligation_coverage.py`, `_excludes_needed`. Found while finding 1 was checked. One arm waived a contract as `## Limit`, the other waived the same ID but still required the section as `# C → ## Limit`, and the result was `equal` (REQ-13, REQ-14). An arm that waived one spelling and required the other was denied against an arm that required the section. Repaired in b486d642.
   - Evidence: by command the first pair is `denied` in both orders and the second is `equal`. In 120000 generated arm decisions all 28927 dropped contracts are denied. The only hidden case is the limit that the guide names, a whole file against the heading around all of its text, true in both directions.

### Summary
Open: 0 critical, 0 important, 5 optional (findings 2 to 6). Resolved: 2 important (findings 1 and 7). Reviewed at b486d642. No contradiction was found between module, command, guide, `scripts/README.md`, decision record and knowledge deltas. The Python file count of the delta (182) equals the tree. No dead code, no planning identifier and no non-English text was found in product files. Untrusted input is limited in size, refused when malformed and read only below its bases. The tests assert behaviour, and no test line was removed by the two repairs. No mutation run was made in this review.

The statements of the last documentation commit before the repairs and the new statements about owners, pinned loads, dependencies and two arms were run and none is false.

verification: review task review none — unavailable

## Issue List

Split applied automatically: critical and important findings are approved, optional findings are deferred.

### Approved
1. Follow dependencies across every spelling of one section
    Reason: approved automatically, important. A changed dependency left a false complete result, against AC-07. Resolved by T-06-fix-dependency-sections and confirmed by the second independent check.
7. Deny two arms when only one still requires a waived contract
    Reason: approved automatically, important finding 7 of the code review. It was found during the first check of T-06-fix-dependency-sections, repaired in the same fix and confirmed by its second independent check.

### Deferred
2. Name the permission field of a protective action in the guide
    Reason: deferred, optional finding 2 of the code review.
3. Say in the guide which decisions and approvals prove nothing
    Reason: deferred, optional finding 3 of the code review.
4. Explain the remaining required fields of the review list in the guide
    Reason: deferred, optional finding 4 of the code review.
5. Index the owners by path when dependencies are followed
    Reason: deferred, optional finding 5 of the code review.
6. Shorten the module row in the script overview
    Reason: deferred, optional finding 6 of the code review.

## Fix-Tasks
fixes-created: complete
fixes-count: 1
Created: T-06-fix-dependency-sections

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|-------|----------|--------|--------|--------|--------|----------|--------|
| #1 Follow dependencies across every spelling of one section | important | pass | pass | pass | pass | shared | T-06-fix-dependency-sections |
| #7 Deny two arms when only one still requires a waived contract | important | pass | pass | pass | pass | shared | T-06-fix-dependency-sections |

Evidence: the module, its suite and the guide are three files. The fix restores an existing criterion without a new invariant. No workflow calls the command. No stored schema changes.

## Deferred
- Name the permission field of a protective action in the guide — optional, no requirement or criterion depends on it. [source: issues]
- Say in the guide which decisions and approvals prove nothing — optional, no requirement or criterion depends on it. [source: issues]
- Explain the remaining required fields of the review list in the guide — optional, no requirement or criterion depends on it. [source: issues]
- Index the owners by path when dependencies are followed — optional, no requirement or criterion depends on it. [source: issues]
- Shorten the module row in the script overview — optional, no requirement or criterion depends on it. [source: issues]

## Final Verification
verification-record: {"observed_at": "2026-12-30T15:13:10Z", "source_tips": {".": "6a84fb4fa1256c70f67e731862882a84dd3330a0"}, "provenance": "Independent task-wide reviewer for the contract and code. The orchestrator, who wrote no implementation or test, ran the commands once.", "coverage": "The complete change on macOS with Python 3.13.18, the coverage suite also with Python 3.12. Only result lines of the combined output are kept as stdout. Not covered: Linux, Python 3.11, scripts/run-tests.sh, which supports only Linux, live data, tests/golden-runs.py and the private hygiene patterns. Four more suites ended with one failed test each and are listed below under Failed attempts, not here.", "commands": [{"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "OK\n  Passed: 1010\n  Failed: 0\n  Skipped: 2", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-obligation-coverage.py"], "exit_code": 0, "stdout": "Ran 423 tests in 14.304s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-obligation-coverage.py"], "exit_code": 0, "stdout": "Ran 423 tests in 14.673s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/lint-instructions.py"], "exit_code": 0, "stdout": "info reserved-names-absent claude\ninfo reserved-names-absent codex", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-lint-instructions.py"], "exit_code": 0, "stdout": "Ran 133 tests in 131.646s\nOK (skipped=1)", "stderr": ""}, {"argv": ["bash", "scripts/measure-context.sh", "check", "--root", "."], "exit_code": 0, "stdout": "Instruction check: passed", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-tiering.py"], "exit_code": 0, "stdout": "Ran 291 tests in 86.335s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-gen-docs.py"], "exit_code": 0, "stdout": "Ran 16 tests in 6.732s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-run-tests.py"], "exit_code": 0, "stdout": "Ran 266 tests in 166.285s\nOK (skipped=88)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-deploy-skills.py"], "exit_code": 0, "stdout": "Ran 101 tests in 280.018s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-inventory-amendment.py"], "exit_code": 0, "stdout": "Ran 5 tests in 78.797s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-oracle.py"], "exit_code": 0, "stdout": "Ran 27 tests in 25.873s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard.py"], "exit_code": 0, "stdout": "Ran 6 tests in 0.168s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-production.py"], "exit_code": 0, "stdout": "Ran 2 tests in 0.006s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-regressions.py"], "exit_code": 0, "stdout": "Ran 24 tests in 0.117s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-allowlist-guard.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.100s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-external-source-guard.py"], "exit_code": 0, "stdout": "Ran 5 tests in 3.393s\nOK", "stderr": ""}]}

### Failed attempts
- In the same run `check-capture-output.py` (187 tests), `check-context-pack.py` (128), `check-scoped-verification.py` (214) and `check-finalization-record.py` (78) returned 1. Each has exactly one failure: the architecture record names 180 Python files and the tree has 182.
- Cause: a specification worktree leaves shared records unchanged until Finalization, which applies the pending text of `knowledge-deltas.json`. No code of this task is involved.
- The four failed tests were repeated in an exported copy of the same tip with exactly this pending text applied, and all four passed. The rest of these suites was not repeated.
- Required before the integrated branch is published after Finalization: the same four tests pass on the real tree.

## Spec Sync
sync: complete
synced_at: 2026-12-30T15:13:41+00:00
deltas: 1 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 1)
spec: .ai/specs/completed/051-role-obligation-coverage.md

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"202757ae7e13955b72b25f59433a722189c705f25e254cbdb7a4377d1b63f97b","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"a04eb55e824276c412cc6dff0f86e4b8fd0452693d845f2294790d802327062c","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"a02009632c163b635b26a17934808759dbed7a84999516c47fc93a2fcbaa0de1","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"02449e9604a9d8f52ca330bee5a67641c06bd6ac1944bdc1e55f6f22cdc09283","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"320a61f113a8e9d194c3c92a648ac721f59f26e8b81e7b8d7281565505e3a5e0","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"41e33e9271e40456d9907062bed4881e8efbe1b7daf8a476886fec5dd4ffc916","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"e85eb0eee81b5dbfb2b5cf3dbe2343355621e97c9811fda7f730f62cc893bafe","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"47e3bb807b7e18628442c38e22004b07ac1f10a4e3c7c64eb0f14ca389c96455","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"fb70a339987c33337360ece8ef8da2de1f4ef4554165e2bca080aa371f872f4e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"f953d3c16b8abe4c4e5b457ad178d84d9d74da4569502d621b9894c3de2d193d","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"04613bcc7c39790497ffe732d3e5f17e301e94a5efcc77545d234a6a3403e30d","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"8c5130c8d91176f8066297411822a720c3fd72c0bb1682ce535812a895b804db","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.validator.3 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.validator.4 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.validator.3 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06-fix-dependency-sections.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06-fix-dependency-sections.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06-fix-dependency-sections.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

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
grant: T-02.implementer.1 execution_id 8bcef381a6014c8c9181edbfadb66e9f

## Improvement Proposals (T-02)
### Do Now
- Add tests for rules whose loss no test detects: a transfer of another file with the same range and a true digest, a gap in the second of two dependencies, an unpinned load that the author also lists, a second waiver that is current when the first is not, missing before stale between sections, and conflicting before stale between receipts. Accepted for T-03.
### Do Later
None
### Optional
- Accept the next current waiver when the authority of the first one is revoked. Accepted for T-03, because the check after an action needs the same rule.
- Decide whether an ordinary action should report a revoked authority that it names. Not adopted: an ordinary action needs no authority.
- Reject or resolve one file named through two bases in the live reader, so that a revocation covers both names. Accepted for T-05.
grant: T-03.implementer.1 execution_id 8372372ffad34fe0a05439365a6eb23a

## Improvement Proposals (T-03)
### Do Now
- Check that a finished record is plain JSON before its rows are sorted, so that validate_coverage raises ValueError and not TypeError. Accepted for T-04.
- Correct the compare_arms docstring: an obligation that only one arm knows is shown as extra, and only an exclusion of what the other arm requires is denied. Accepted for T-04.
### Do Later
- Decide whether a higher evidence revision may change the actor, attempt or delivered revision. Decided: no. Accepted for T-04.
- Decide whether a sealed baseline must list derived loads. Decided: yes, as a duty of its verifier. Accepted for the guidance in T-05.
### Optional
- Add tests for two validator rules whose loss no test detects: a pass names its evidence, and a current reading names its receipt. Accepted for T-04.
- Tighten validate_coverage for records with a recomputed digest: judged rows need a scope row, and passed evidence needs a known delivered revision. Accepted for T-04.
- Decide whether two revisions of one record, or exclusions for different reasons, may count as equal arms. Two revisions of one record are not two arms, accepted for T-04. Different reasons of an exclusion stay allowed.
grant: T-04.implementer.1 execution_id c46d151999b143c3bb8dc1fdbbfdbf77

## Improvement Proposals (T-04)
### Do Now
- Settled by the second repair: a test in which one change names an interface and another does not detects a row that lists every change.
- Settled by the third repair: tests in which the two lists of a record make different statements about one obligation.
### Do Later
- State in the guidance that a role without a scope is not expanded, so a record without the implementer and its obligations can be complete although nobody of that role read the contracts. For T-05.
- State in the guidance that one obligation may close several surfaces or sites of one route, that a surface planned for a later phase leaves its route pending while the decision is complete, and that a waiver can exclude any surface except a required publication. For T-05.
- Resolve one file named through two bases before the comparison of a change with contract files, together with the revocation of such a file. For T-05.
- Validate each own result in the command before it is printed, so that a result that contradicts itself is never shown as complete. For T-05.
- State in the guidance that a party needs a specific ID for each restriction. A general ID such as run-tests, which an obligation for a surface also uses, makes every such change name the interface and read its contracts. For T-05.
- State in the guidance that a load which a party lists but no workflow of the record declares stays obligation_unlisted until a list names it, and that the joined condition of such a load is text for display, not an expression for an evaluator. For T-05.
- State in the guidance that every role from the implementation on needs the contract files of the changed interfaces in its authorized paths. For T-05.
### Optional
- Add a test that compares the joined condition of at least three loads with its sorted text, because the loss of the sorting is now detected only with some hash seeds.
- Settled as a limit in the module text: a change of the file that owns a listed restriction need not name the interface of that restriction.
- Settled as a limit in the module text: a repair phase needs no change after a finding.
- Settled by the third repair: a party that lists an obligation for a surface of a change which does not name the interface gives the gap interface_unnamed.
- Settled by the third repair: the text of validate_coverage names the gaps of a conflicting obligation that it cannot notice.
- Refuse other spellings of the reserved finding value unknown, such as Unknown, which now count as a known finding.
- State that finished records with excluded rows from before this leaf are refused, because the rows now need surfaces while the schema version stays 1.
grant: T-05.implementer.1 execution_id 17752a1ac3d74cada46714d259a8bf11

## Improvement Proposals (T-05)
### Do Now
- Add a test that refuses a second name which only a derived load has. The mutant that compares the names of the input alone survives. Settled: the test exists and the mutant is detected.
- Say in the guide how the list of `review` is sealed: its `digest` is the SHA-256 of the compact JSON of the obligations with sorted keys and sorted items, it is sealed no later than `shared_at` of the author, and its actor neither wrote the author list nor changes the work. Name the fields of a `coverage_comparison` there too. Today a caller finds the digest rule only in the code of the transform, and a wrong digest is the gap `review_changed`. Settled.
### Do Later
None
### Optional
- Name in the guide that an unreadable instruction file returns 3, and that a feature without a value is accepted under any name. Settled.
- Name in the guide that the first heading of a file with a byte order mark cannot be named, while a reference to the whole file works. Settled.
- Return 3 instead of 2 when the import of a broken transform raises ValueError. Settled.
- Compare the names again before a complete record is printed. A changed file that becomes a link to a contract file directly after the comparison is not noticed in that call, and the next call refuses it. Settled.
- Return 3 instead of 2 when the output encoding cannot show the record.
- Name in the guide that a value in the condition of an obligation is not checked against the registered values. With the feature known, a mistyped value makes the condition false and the obligation is only shown in `excluded`. Settled: such a value is refused and the guide says so.
- Say in the guide that a loaded instruction file that is no UTF-8 text is a broken declaration with exit code 2, while the limits call a binary file a gap. Settled.
- Say in the guide how a caller gets the digest of a section that is only a dependency, because no row of `expected` shows it. Settled.
- Extend the test of the review-only obligation with a case that has the receipt but no evidence. Its own mutant, which always runs the check before the action, is detected only by other tests. Settled.
grant: T-06-fix-dependency-sections.implementer.1 execution_id 459cdba52d2f4d8084fc791621e47733

## Improvement Proposals (T-06)
### Do Now
None
### Do Later
None
### Optional
- Say in the guide that two different sections with the same last heading can also give `denied`, if one arm waives the first and does not record the second, for example `## L → ### S` and `# T → ### S`. Arms that record the same contracts are not affected.
