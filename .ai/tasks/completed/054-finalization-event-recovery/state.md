spec_path: .ai/specs/completed/054-finalization-event-recovery.md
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
- What is a trusted finish response → the exact output bytes of a real `finish` call that the caller saved, or the finalization receipt that the delivery controller accepted. The helper prints the response and does not store it, so a journal alone stays unresolved. (source: `scripts/phase-finalize.py`, `scripts/delivery_closure.py:74–106`, specification Edge Cases)
- What about an answer that `finish` returns again for a completed journal → it is a real response of the trusted helper and is accepted when it matches. The observer itself never asks for it. (source: `scripts/phase-finalize.py`, specification Out of Scope)
- Is a new journal revision an update or a conflict → an update when the verified facts grow. Equal facts with different finish bytes cannot be ordered and need reconciliation. (source: specification Terminology and Contracts)
- Where does the sweep live → in `scripts/delivery_closure.py`, as the specification says, as one pure function with imports inside it. (source: specification Continuous improvement boundary)
- Which digests change with that file → the entries of `scripts/delivery_closure.py` in the source guard exceptions and the manifest digest in the guard. No check identity changes. (source: `tests/fixtures/validator-runtime/README.md`)
- Where do the new checks go → four standalone suites in `scripts/`, registered in `scripts/test-set.json` by the last leaf. (source: `.ai/principles/coding.md`, frozen validator inventory)
- What does the cost status of an event say → always `provisional` in this increment. The final cost belongs to the delivery report of the same project, task and generation. (source: AC-04, `scripts/retro_delivery.py`)
- How are corrections linked to the delivery report → through the project, task and generation, the result ID and the finish revision. No expense is created or copied. (source: specification Residual risk controls)
- When do heavy checks run → once after all leaves. Leaves run the quick commands and report the others as not run. (source: user)
- Which file count belongs in the architecture inventory → 187 Python files after this task on the current base of 180. If the obligation coverage task is integrated first, the text must change from 182 to 189. (source: `.ai/memory/architecture.md`, parallel worktree)
- Where is the registry → options: (a) an absolute private directory named by the owner policy, (b) the Git common directory beside the delivery records, which the specification excludes, (c) a fixed user state directory, which starts a location nobody chose. Option (a), recommended option applied under the owner's delegation.
- How does a workflow find the policy → options: (a) the environment variable `ORCHESTRAIL_OBSERVER_POLICY`, unset by default, (b) a Git configuration key, which needs a Git call on the critical path, (c) a fixed path, which could activate by accident. Option (a), recommended option applied under the owner's delegation.
- How is the standalone response saved → options: (a) pass the `finish` output through a small relay that prints first and saves second, (b) let the session write the printed JSON again, which is not the exact output, (c) store it in the finalization helper, which is out of scope. Option (a), recommended option applied under the owner's delegation. Without the variable the call is unchanged.
- How does the owner state corrections → options: (a) a list in the private policy with authority, evidence digest and time, (b) detection from tracked records or issues, which nobody verified. Option (a), recommended option applied under the owner's delegation. A digest proves equal bytes and does not prove who wrote them.
- What happens when the lock is held → options: (a) return `busy` at once and leave the work to the next pass, (b) wait. Option (a) needs no waiting code, recommended option applied under the owner's delegation.
- How is an uncertain clock settled → options: (a) an explicit owner command that confirms the time and limits open leases, (b) continue when the time looks normal again, which hides a jump. Option (a), recommended option applied under the owner's delegation. A clock that is only too fast is not detectable and is a documented limit.
- Who runs the pass at the configured interval → the owner or a later scheduler. This task delivers the command and the policy value, and starts nothing. (source: specification A-01 and Clarifications)
- What happens to a managed closure without its finalization receipt → it is `unresolved` with `receipt_missing`. The rule that a removed receipt gives `provisional` applies to the other stage receipts, because without the finalization receipt no finish is trusted. (source: AC-03, AC-04, AC-10)
- Who binds the task ID of a proof to its evidence → the observer pass, which compares the task path of the proof with the aliases of the policy. The proof only states the ID that the owner gave. (source: closure tests, specification Data Model)
- Whether a pass can restore a lost proof file of the registry → no. Every write is refused with `registry_damaged` and the file name, and the owner restores the file. This narrows the design table. (source: event registry leaf, Step 3)
- What an unproven reopening leaves behind → the status `reopening_unproven` and no write. The gap shows again in every pass. (source: event registry leaf, refused operations change no file)
- Whether a refusal may store an uncertain clock → yes, once. The first sight of an earlier time is stored so that the state survives a restart, and later refusals change no byte. (source: event registry leaf, Step 11)
- How the sweep shows a writer epoch that is lost completely → as the gap `epoch_missing` with a range of epochs, as the signal contract of the cost report requires. (source: independent check of the assignment sweep, Step 6)
- Which journal is read first → always the one at the place that the finish recorded. An archive is used only if that place is provably empty. (source: independent check of the closure leaf)
- What a missing or repeated draft receipt means → the delivery is `provisional`, because the writer files every stage once and in order. (source: delivery controller, closure repair)
- Whether a registry that lost its file before the first stored result is a new one → no. The loss is reported as `registry_damaged`, because a restart from empty would permit a started effect twice. (source: independent check of the event registry)
- How a delivery record is judged that the first controller of 2026-12-04 wrote, with a revised draft and no recorded write → provisional. The rule fails closed, the present writer cannot produce such a record, and the finish itself stays verified. (source: second repair of the closure verification, AC-04)
- How far a delivery record must agree with itself to be `complete` → every value that decides the present result must agree wherever the writers repeat it: identity, the draft, development, merge and finalization receipts with their intents, the current closure and its attempt, and the terminal report. History that decides nothing (refused requests, superseded plans and closure attempts before the current one) keeps its present comparisons, and other contradictions in it are a named limit. The verifier is no protection against a deliberate edit of the private record, because values that one place holds can never be checked. The earlier wording for the checks, no contradiction anywhere in the record, went beyond AC-04 and had no end. (source: AC-04, REQ-04, third check of the closure verification)
- How the closure proof decides that a closure is complete → it derives the rows that the closure must and may have from the journal and the receipts and compares the recorded rows once, instead of adding a rule for each omission; values that decide come from the journal, and a field that belongs to the generation of the record must be present. (source: fifth independent check of the closure proof, repeated class of omissions)
- Where the observer pass lives → in its own module `scripts/retro_observer.py`, with the policy, the mapping, the hints, the pass, the status and the command line. `scripts/retro_events.py` stays the pure registry and does not know the observer. One file would have about 1,700 lines and two responsibilities. The target files of the observer leaf grow by this module, the last leaf adds eight scripts to the table, and the inventory becomes 188 Python files on the base of 180, or 190 after the obligation coverage task. (source: measured draft of the observer leaf, `.ai/principles/coding.md`)
- What a pass does when the policy changes → it compares the policy bytes before the lock is taken, before each proof or result file, before the registry is replaced and once at the end. The single commands do the same. A difference gives `inconclusive`, and what was stored before stays, because each stored change was authorized when it was made. (source: observer leaf, Step 6)
- When a pass ends with code 0 → only when nothing is open. Provisional deliveries, reconciliation items, held effects, results without a roster item and open interruptions give 1. The stored registry decides this by one rule for the pass and `status`. An unsettled effect counts under a live lease and for a replaced version too. Stored cursors or findings without a configured roster give `roster_incomplete`. (source: observer leaf, Step 8, AC-15)
- Whether a hint without a response digest can be settled → no. It stays unresolved in every pass, because it can point to a later finish that nobody else named. The shipped relay always writes the digest of a standalone response. The guide says so. (source: observer leaf, Edge Cases)

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. One private JSON registry for each project, changed by atomic replacement under one kernel lock, with proofs and results as separate immutable files. It reuses the lock, private file and publication helpers of the repository. Verification, storage and the sweep are independent of each other and meet only in the observer pass. All records below have `schema_version` 1 and a `kind`. All names are exact. Unknown fields and versions are refused. Digests are lowercase SHA-256, times are UTC RFC 3339, and unknown observations are `{value: null, reason}`.

Candidate. `project_id`, `task_id`, `mode` (standalone or managed), `response`, `delivery_record`, `journal`, `state`, `archives`, `parent_run` and `corrections`. Paths are absolute or null. A standalone candidate uses `response`, a managed one `delivery_record`. `read_bytes(path)` returns bytes or raises `OSError`, and the caller limits size and access.

Closure proof (`kind: closure_proof`).
- `project_id`, `task_id`, `mode`, `spec_path`, `task_path`.
- `finish`: `closure_id` (digest of journal ID, original task and specification paths, creation time, manifest and snapshot path), `created_at`, `revision` (digest of the exact journal bytes) and `source_digest` (response or delivery record bytes).
- `facts`: sorted unique items `{kind, digest}` with kind `closure`, `command_attempt`, `stage_receipt`, `terminal_report`, `abandonment` or `correction`.
- `delivery`: `{status, reason}` with status `not_managed`, `provisional`, `complete` or `abandoned`. `parent_run`: `{status, reason}` with status `open`, `closed` or null.
- `corrections`: items `{correction_id, decision, finish_revision, authority, evidence_digest, recorded_at}` with decision `defect` or `reopened`.
- `evidence`: sorted items `{role, digest, path}` with role `response`, `delivery_record`, `journal`, `state` or `archive_manifest`.

`verify_candidate` returns `{status, reasons, proof}`. Reason codes: `finish_response_missing`, `finish_not_complete`, `dry_run_response`, `journal_missing`, `journal_changed`, `journal_invalid`, `journal_incomplete`, `outcome_mismatch`, `state_missing`, `state_changed`, `marker_incomplete`, `record_invalid`, `identity_mismatch`, `receipt_missing`, `correction_invalid`, `evidence_unavailable`.

Registry directory, mode 0700, all files 0600. `registry.json`, `lock`, `proofs/<digest>`, `results/<digest>`, `responses/<digest>.json` and `hints/<digest>.json`. The registry file has `revision`, `project_id`, `last_time`, `clock` (`ok` or `uncertain`), `events`, `reconciliation`, and from the observer pass `triage`, `links` and `cursors`. The registry leaf writes the last three as empty lists, so the format does not change later.
- An event has `event_id`, `project_id`, `task_id`, `generation`, `versions` and `effects`. A version has `version`, `state` (pending, leased, done or superseded), `proof_digest`, `finish_revision`, `closure_id`, `facts`, `mode`, `spec_path`, `delivery_status`, `parent_status`, `cost_status`, `registered_at`, `lease` (`token`, `claimed_at`, `expires_at`) and `result_digest`. Only the last version can be pending or leased.
- `event_id` is the digest of the canonical JSON of project ID, task ID and generation.
- Results of operations: `created`, `superseded`, `unchanged`, `reconciliation_required`, `leased`, `saved`, `acknowledged`, `settled`, `recovered`, and the refusals `busy`, `stale_token`, `not_pending`, `effects_outstanding`, `clock_uncertain`, `digest_mismatch`, `reopening_unproven`, `registry_damaged`, `registry_unmapped`, `unsupported_version`. A pass adds the row reasons `proof_beyond_limits` and `registry_full`.
- `register(proof, now)`, `claim(event_id, version, now, lease_seconds)`, `save_result(event_id, version, token, data, now)`, `acknowledge(event_id, version, token, result_digest, now)`, `start_effect(event_id, version, token, effect_id, now)`, `settle_effect(event_id, effect_id, evidence_digest, now)`, `recover(now)`, `confirm_clock(now, expected_revision)`, `snapshot()`.

Sweep. `sweep_assignments(roster, signals, watermarks, closures, cursors, reviewed, now, deadline_seconds)`. A roster item has `project_id`, `task_id`, `heartbeat_at` or null, `started_at` or null, `closed`, the `assignment` record and its `attempts` with expected phases. Signals and watermarks are the records of the delivery cost report. The result has `reviews`, `cursors`, `gaps`, `conflicts` and `links`. A review has `key` (`project_id`, `result_id`, `attempt`, `revision`, `kind`), `state` (`provisional` or `interrupted-unconfirmed`), `signal_digest` and `observed_at`. A cursor is `{project_id, result_id, attempt, writer_epoch, last_sequence}`. A link is `{project_id, result_id, task_id, finish_revision}`.

Policy (`kind: observer_policy`). `policy_id`, `revision`, `enabled`, `project_id`, `registry`, `checkouts`, `tasks` (`task_id`, `aliases`, `result_ids`), `closures` (candidates), `roster` (path or null), `hints` (true or false), `retention` (`{confirmed, reference}`), `interval_seconds`, `lease_seconds` and `deadline_seconds`. The last two are at most 100 × 366 days, and more is `policy_invalid`. A hint (`kind: finalization_hint`) has `mode`, `checkout`, `spec_path`, `task_path` or null, and `response_digest` or null.

What survives and who may repair it.

| State | After a crash or damage | Who repairs |
|---|---|---|
| Registry file | The old or the new complete revision. Damaged or unknown versions refuse every write. | Only the owner, by restoring a retained copy or starting an empty directory and running a pass |
| Proof and result files | Written before the registry names them. An unnamed file is harmless and is reused by an equal retry. | A pass can restore a proof from retained evidence. A lost result stays lost and is reported. |
| Lease and token | Stored with the expiry. An expired lease ends as done with a stored result, otherwise as pending. | `recover` in the next pass |
| Effect | Stays unsettled and holds the event. | The owner with evidence |
| Hint and saved response | A lost hint costs nothing when the policy lists the closure. A lost response leaves the finish unresolved. A stored provisional event stays open when its hint is lost. A saved response stays verified when the registry holds the standalone proof of its revision and its journal, task state or evidence was lost or changed later. It becomes unresolved when only an archive of another worktree is left, when an archive manifest is damaged or when the finish is registered only as managed. The gap is then visible and the event is kept. | Nobody creates a replacement |
| Review keys and cursors | Change together in one replacement. | The next pass repeats the sweep |

Critical path. `scripts/retro_hint.py` prints the complete `finish` output before it does anything else. It opens no registry, takes no lock and stops after one second. The delivery session, controller and finalization helper do not know it.

Rollback. Unset the variable or disable the policy, keep the registry and use the manual binding of the delivery report.

adr: 0074 Provisional — private registry, trusted finish evidence and isolated hints (`.ai/adr/0074-task-054-recoverable-finalization-events.md`)
design-basis: v1 local:adr/index.md=ff8c2cce15de052878e86b0eb848478b74acf6487580b6232f1e095771b0e97e; local:principles/architecture.md=b28a3bb618a9702f2238f3f7495df88f24f13f8145d72efa6f8783880bac6bc7; local:principles/coding.md=d914fec43cabd2ac15616466e09eeb30356113e50ba52a2712706ee07055372d; local:principles/domain.md=113ce1534e0c26ce06834e883544df788ab553f457761d76bf084dfd062db4fc; spec:054-finalization-event-recovery.md=fe9a8df8f36c81a1a0cd379608e767a5c1256a81812e5e68146471ebfbd54886

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| V1 | 4 | 5 | 5 | 5 | 4 | 23 |
| V2 | 4 | 3 | 2 | 4 | 3 | 16 |
| V3 | 2 | 4 | 3 | 2 | 4 | 15 |

**Winner:** V1 — one replacement gives every invariant one commit point, and all mechanisms already exist in the repository.
**Anti-overengineering check:** passed. There is no daemon, scheduler, migration, plugin interface or second store. The separate hint script exists because it is the only code on the critical path.
**Evidence:** specification Data Model and Contracts, `scripts/delivery_locks.py`, `scripts/atomic_filesystem.py`, `scripts/retro_delivery_report.py`, `scripts/delivery_closure.py:74–106`.

### Scope
#### In
- Verification of standalone and managed finish evidence, also after relocation.
- One private registry with versions, generations, leases, results and effects.
- A pure sweep over assignment metadata and its stored triage.
- One explicit observer pass with status output, optional hints and an operation guide.
#### Out
- Review of events, trials and release selection of later specifications.
- Scheduling, live activation, collection of rosters or signals and final cost.
- Automatic repair, migration or deletion of registry data.

### Rejected
→ archived to state-archive.md

### Off-limits
- No change to scripts/phase-finalize.py, the finalization journal, its response or any cleanup archive. No finalization is started, repeated or completed by the observer.
- No synthesized finish response, receipt, completion marker or closure result. A missing proof stays missing.
- No import or call of the observer from delivery or finalization code, and no change to the results of the existing functions of scripts/delivery_closure.py.
- No access to the run log, its store or a loader dataset, and no expense, price or resource claim is created, copied or changed.
- No active behavior without an explicit owner policy. No scheduler, daemon, service, hook, network access, live data, paid run, deployment or edit of installed copies.
- No deletion of events, proofs, results or hints, and no automatic migration or repair of a damaged or unknown registry.
- No new check in the frozen validator inventory and no change to its baseline. Only the source guard digests forced by the changed dependency are refreshed.
- No new stop line in a workflow and no change to the order of finalization or delivery stages.

### Invariants
- Interface closure-proof — verify_candidate(candidate, read_bytes) returns status verified or unresolved, sorted reason codes and either null or one closure_proof version 1 record with identity, finish evidence, the sorted fact set, delivery status, parent run observation, corrections and the digests of the bytes to retain.
- Interface event-registry — Registry(directory, project_id=None, token_source, guard) offers proof, sweep, preview, register, claim, save_result, acknowledge, start_effect, settle_effect, recover, confirm_clock and snapshot, takes the current time as an argument, accepts any closure_proof version 1 record, and returns a status with event ID, generation and version or refuses without a write. With a project ID every operation, `proof` included, refuses the registry of another project; `proof` raises OSError.
- Interface assignment-sweep — sweep_assignments(roster, signals, watermarks, closures, cursors, reviewed, now, deadline_seconds) is pure and returns new reviews with project-scoped keys, the next cursors, visible signal gaps, conflicts and links from closures to results.
- Interface observer-pass — one pass over an observer_policy version 1 file returns the rows of all accepted finishes and one row for each refused source, with status verified, provisional or unresolved and its causes, never joins two policy entries, the triage and gap rows and the pass coverage, and a hint is one finalization_hint version 1 file in the hints directory. Every proven entry is registered, whatever its source. A found source joins an existing row of a version only when the registry answers `unchanged` for that event and version; every other answer keeps its own row. Proofs are registered by creation of their finish, then the one with more facts first, then by content, so the kind and name of a source decide nothing about what is stored. A policy row shows the stored delivery status, but the mode, finish revision and parent run of its own proof. The parent run and the places of the evidence in a stored proof come from the proof that is registered first. A pass also reads the journal of each listed task at its fixed places in the listed checkouts. A complete one whose closure no proof of this pass or of the registry has gives one row: source kind `journal`, reference = absolute path of each copy, reason `finish_response_missing`, mode, closure and event null, exit code 1. It stores nothing. A damaged journal gives `journal_invalid`, an unreadable one `evidence_unavailable`, an alias of two tasks `task_ambiguous`, and an incomplete one gives no row. A refused source replaces the journal row only if it names the digest of the same journal. A hint, or an entry that gives only a path, stands beside it, so one finish can have two rows. A listed checkout whose journals cannot be read gives one row: source kind `journal`, reference = the checkout, task null, reason `evidence_unavailable`. `status` covers the registry and the roster and reads no evidence. It can end with 0 while a pass ends with 1.
- Only an exact retained finish response or the saved finalization receipt of a delivery record proves a finish. A marker, journal, archive or tracked record alone never does.
- The project, stable task and generation determine the event ID. No identity comes from a checkout path, and an unmapped checkout or task is unresolved.
- Verified fact sets are ordered by strict inclusion only. A strict superset creates a pending successor, an equal set with equal finish bytes or a subset changes nothing, and every other relation keeps the current version and records a reconciliation item.
- Every accepted change is one atomic replacement of the registry file under one exclusive kernel lock, after the referenced proof or result bytes are durable. A crash leaves either the old or the new complete registry.
- Only the active token of the current leased version can save a result, start an effect or acknowledge. A stale token changes no byte.
- An event with an unsettled effect or an uncertain clock is never leased again automatically.
- A generation advances only for a new closure whose journal was created after a verified reopening of the latest generation. A late defect is a new version of the old event.
- An interruption, timeout or missing signal never creates a finish, a terminal cursor or an expense. Finish evidence and signal cursors are stored apart, and a recovered finish leaves the earlier gap visible.
- A hint writes at most one private file, takes no registry lock, always exits with 0 and is bounded by its own deadline. The delivery result is identical with the hint disabled, failing or blocked.
- Equal frozen inputs, policy and time give equal decisions and evidence references, and no operation changes its input files.

### Acceptance Criteria
- AC-01 — Given a matching trusted complete result, stable validated journal and unique completion marker, when evaluated, then a single event becomes pending.
- AC-02 — Given a dry run, a tracked record alone or an archived task still in validation, when evaluated, then no event is created.
- AC-03 — Given a saved finalization receipt followed by interrupted publication, when evaluated, then the observation remains available with provisional delivery status.
- AC-04 — Given verified development, integration, finalization and published or verified-no-op closure with an open parent run, when evaluated, then delivery is complete but cost remains provisional.
- AC-05 — Given the same completion sent from two worktrees and again after relocation, when evaluated, then the registry returns the same event ID.
- AC-06 — Given a crash before registration and a retained trusted finish, when evaluated, then reconciliation restores the missing event while missing proofs remain unresolved.
- AC-07 — Given a crash after result storage before acknowledgement, when evaluated, then recovery reuses the saved result and a stale token cannot close a newer version.
- AC-08 — Given a late defect followed later by proven reopening and closure, when evaluated, then the defect updates the old observation and the later closure creates a distinct generation.
- AC-09 — Given a full disk, unavailable channel or locked queue, when evaluated, then the delivery result is identical to the disabled case without waiting for the observer.
- AC-10 — Given a complete marker and a journal without a trusted response, when reconciling, then no event is leased and the gap remains visible.
- AC-11 — Given a leased event and later publication evidence, when the old token is submitted, then the successor remains pending under the original event ID.
- AC-12 — Given an acknowledged terminal event and a replay of its earlier provisional proof, when reconciled, then the terminal version remains done and no new review is queued.
- AC-13 — Given a lost session and no archive, when swept twice past expiry, then one provisional triage item exists and no finish is emitted. Sequence one in a new epoch creates a distinct signal while replay in the same epoch does not.
- AC-14 — Given an interrupted assignment later finalized, when the cursor is replayed, then one linked finish survives and prior expense IDs are unchanged.
- AC-15 — Given a dropped final event and expired heartbeat, when swept twice without proof and twice after a valid finish appears, then the first sweeps record one interruption and zero finishes, the later sweeps recover one finish, and the signal gap and original expenses remain visible.

### Boundary Traceability

| Specification part | Owner | Planned test |
|---|---|---|
| Unique project, task and generation, no identity from a path | T-02, T-04 | Two worktrees, relocation, unmapped and doubly mapped alias |
| Finish revision survives relocation | T-01 | Live and archived evidence give equal proofs |
| Strict extension, equal or older subset, incomparable evidence | T-02 | One case for each relation in pending, leased and done state |
| Unknown clock suspends reassignment | T-02 | Earlier time, confirmation with a wrong and a right revision |
| Equal retry valid only with valid inputs and policy | T-02, T-04 | Changed policy revision, changed result bytes |
| Contradictory bytes at one revision | T-02, T-03 | Reconciliation item, quarantined signal |
| Unauthorized, empty, malformed or unsupported input | T-01, T-02, T-03, T-04 | Rejection before any write in each suite |
| Unavailable dependency or timeout is inconclusive | T-01, T-04 | Unreadable file gives a cause and no success |
| Authorization checked again before replay | T-04 | Closure withdrawn from the policy during a pass |
| Uncertain effect is never repeated | T-02 | Expired lease with an unsettled effect |
| Crash after journal and before the trusted response | T-01, T-04 | Unresolved in every pass |
| Failed publication and abandonment | T-01 | Status `provisional` and `abandoned`, never complete |
| Sweep over authorized metadata only, project-scoped key | T-03, T-04 | Equal result ID in another project, roster outside the policy |
| Cursor only after the stored review key | T-04 | Failure before the replacement leaves both old |
| Expired liveness, `unstarted` marker, reserved revision | T-03 | Started, unstarted and restarted assignment |
| Finish evidence and signal cursors separate | T-03, T-04 | Closure moves no cursor, timeout creates no finish |
| Independent roster against cursors and closure inventory | T-04 | Missing final signal stays visible after recovery |
| Corrections linked without new expenses | T-01, T-03, T-04 | Expense digests before and after |
| Disabled start, legacy callers unchanged | T-03, T-04, T-05 | Absent policy, pinned closure functions, workflow text |
| Old bytes read-only, unknown versions held | T-02, T-04 | Input digests before and after |
| Reason, revision, coverage and duration recorded | T-04 | Shape of the pass result |
| Enabled and disabled comparison with equal guarantees | T-05 | Delivery fixture result with and without hints. The trial itself belongs to a later specification. |
| Missing grant or stale evidence stops new work, recovery stays available | T-04 | Disabled policy with working `status` and `check` |
| Manual review without retention or permission | T-04 | Unconfirmed retention refuses a pass and allows `check` |
| Rollback keeps the registry | T-04, T-05 | Manual binding works on the same fixture |
| Recheck of cleanup and stacked merges before notifications | T-05 | Named suites in the final check |

## Subtask Progress
T-01 | Closure verification | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — verdict DONE, 9 of 9 criteria met, no critical or important finding
  target_files: scripts/retro_closure.py, scripts/check-retro-closure.py
  blocker: none
  notes: difficulty 4 of 5. Trust decision over several existing record formats and relocated evidence. An error would accept a false finish.
  notes: context-packet: implementer none — unavailable
  notes: tdd: contract — 48 tests, AC coverage 9/9. Unit cases cover the same function. No smoke or integration level is needed, because the function is pure over retained bytes.
         tdd: red digest — AC-01 → StandaloneFinishTests.test_accepted_response_gives_one_proof_with_the_journal_digest; AC-02 → test_dry_run_of_a_completed_journal_is_no_finish, test_tracked_finalization_record_alone_is_no_finish, test_archived_task_in_validation_is_no_finish; AC-03 → test_saved_receipt_with_interrupted_publication_is_provisional; AC-04 → test_whole_delivery_is_complete_while_the_parent_run_is_open, test_delivery_without_one_receipt_is_provisional; AC-05 → test_worktrees_and_archive_give_the_same_completion; AC-06 → test_retained_finish_is_verified_after_the_worktree_is_gone, test_missing_or_changed_archive_file_leaves_its_reason; AC-08 → CorrectionTests; AC-10 → test_marker_and_journal_without_a_response_stay_unresolved; closure-proof → ProofShapeTests, AcceptedFinishComparisonTests; edge → JournalAndStateTests, CandidateTests and the other tests of the suite
         tdd: red command — python3 -I -B scripts/check-retro-closure.py: 48 failures, 0 errors, all by assertion because scripts/retro_closure.py does not exist
  notes: context-packet: implementer successor none — no-packet
  notes: tdd: green — 57 tests pass on Python 3.13 and 3.12 in about 1 s. The 48 frozen tests are intact, and 9 tests for damaged content were added. Seven of their cases failed first and led to stricter receipt checks. The other cases pin behavior that already held.
  notes: observer: `verify_candidate(candidate, read_bytes)` in scripts/retro_closure.py. `archives` lists archive directories, each with its manifest.json. `journal` is the path that the finish recorded, or null. `state` can be in any checkout and must come from another one after a cleanup. `read_bytes` raises FileNotFoundError only for a proven absence, any other OSError is inconclusive.
  notes: observer: a later finish of the same journal has a new revision, so an older correction gives `correction_invalid` until the policy names the new revision.
  notes: observer: a proof does not show that the task ID or project ID belongs to the evidence, who wrote the bytes, or whether receipt content that no other file repeats was edited. Compare `task_path` with the policy aliases.
  notes: the prepared architecture entry `054-closure` in knowledge-deltas.json describes the delivered module, no change needed
  notes: context-packet: validator none — unavailable
  notes: check NEEDS WORK — AC-04 partial: a delivery is `complete` although a merge receipt contradicts the development stack, the identity or the terminal report of the same record (important)
  notes: check NEEDS WORK — AC-08 partial: a reopening is accepted although `action_receipts` and `knowledge_rendered_at` of the journal are later (important)
  notes: check NEEDS WORK — a number such as 1e999 in a journal or receipt raises ValueError from `encoded` instead of returning a reason (important)
  notes: check NEEDS WORK — no test fails when the receipt order is ignored or a development receipt is repeated (important)
  notes: verification: review T-01 check none — unavailable
  notes: repair: first check NEEDS WORK, findings 1 to 7 are repaired test-first by the same implementer, then a fresh check follows
         tdd: repair red — python3 -I -B scripts/check-retro-closure.py: 79 tests, 159 failures by assertion and 1 ValueError (the overflowing number itself) in 20 of 22 new tests; the 57 frozen tests pass
         tdd: repair red digest — finding 1 → DeliveryConsistencyTests; 2 → FinishTimeTests; 3 → test_number_beyond_the_range_is_refused_with_a_reason; 4 → test_stages_that_the_controller_never_records_are_provisional; 5 → KnowledgeBaselineTests; 6 → test_live_journal_is_read_although_the_candidate_names_none; 7 → test_manifest_is_accepted_up_to_the_limit_of_its_writer
         tdd: repair green — 89 tests pass on Python 3.13 and 3.12 in 2 to 3 s. 10 tests were added after the freeze: 2 failed first (state of a retarget receipt, closure attempts), 8 pin rules whose mutants survived.
         tdd: amendment — removed only the `manifest.json` case of JournalAndStateTests.test_unreadable_evidence_is_inconclusive. Its input left the live journal in place, which contradicts the rule that the recorded place is read first. test_unreadable_manifest_is_inconclusive_after_the_worktree_is_gone keeps the expectation.
  notes: repair: `_receipt_values` and `_closure_values` name what is compared with what. The controller supplies the draft and finalization intents, the stack, the closure pull request check and the report through a read-only lease. A change of its report format makes older complete records `provisional`.
  notes: limit: a proof does not show Git facts (commits, trees, ancestry, position of the target, content of the knowledge index), the exact bytes of the state file, or values that only one place records. The module documentation has the full list.
         tdd: review red — 91 tests, 17 failures by assertion in test_rebuilt_closure_needs_a_passed_review_of_its_tree and test_number_does_not_repeat_a_truth_value. Green: 91 tests pass on Python 3.13 and 3.12, tests unchanged after red.
         tdd: amendment — the last attempt in test_closure_must_be_the_last_recorded_attempt and test_attempts_repeat_their_publication_and_end_before_the_next_one now has the passed review of its tree, because the controller cannot publish a rebuilt closure without one. Expected results are unchanged.
  notes: repair: a rebuilt closure needs the review that `needs_review` and `check_review` of the delivery accept. Repeated values are compared as JSON, so 1 is not true.
  notes: limit: whether the reviewer recorded a change of the closure stays outside, because only Git names the authors
  notes: observer: scripts/retro_closure.py imports the delivery controller but takes no lock, runs no Git and writes only a temporary copy of the record
  notes: context-packet: validator none — unavailable (second check)
  notes: second check NEEDS WORK — AC-04 partial: a delivery is `complete` although an intent contradicts its own receipt. `retarget` and `merged` of a merge intent repeat values of the merge receipt, and `write.after` of the draft intent repeats the reviewed digest, but none is compared. No documented limit names them, and the suite fixture omits these fields, which the real writers record (important)
  notes: second check: findings 2 to 7 of the first check are closed. Records of the real writers with stacked, external, rebuilt and unchanged closures are recognized as complete.
  notes: verification: review T-01 check none — unavailable
  notes: second repair: the fixture must carry the shapes of the real writers, then every repeated value is compared. The optional findings on readiness, state digest, closure identity, closure values, stack rules and the clock are part of it
         tdd: second repair red — python3 -I -B scripts/check-retro-closure.py: 110 tests, 72 failures by assertion and no error in 12 of 19 new tests, on Python 3.13 and 3.12. The 91 earlier tests pass.
         tdd: second repair red digest — intent against receipt → RealDeliveryTests.test_every_value_is_compared_or_named, RepeatedValueTests.test_draft_without_a_write_keeps_its_original_digest, test_shapes_of_a_merge_outside_the_delivery_stay_complete; readiness → test_readiness_names_the_stack; state digest → test_state_is_the_file_that_the_delivery_accepted; closure identity → ClosureIdentityTests (pins existing behavior); closure values → test_rebuilt_closure_repeats_its_plan; stack rules → test_rules_of_the_stack_that_need_no_git; clock → test_review_precedes_the_recorded_merge
         tdd: amendment — the fixture has the shapes of the real writers. Three earlier tests change the added copies too, so that each case keeps one cause. Expected results are unchanged.
         tdd: second repair green — 111 tests pass on Python 3.13 and 3.12. One test was added after the freeze: every top-level field that a writer names must occur in a real delivery or be classified. It failed first for `abandonment`.
  notes: observer: a new record field makes RealDeliveryTests fail until it is classified. The steps are above `UNCOMPARED_IN_BOTH` in scripts/check-retro-closure.py.
  notes: limit: corrected — in managed mode the exact digest of the state file is bound, apart from line endings. The `testing_*` fields and `candidate_digest` are not compared. A host clock behind the local one can make a genuine rebuilt closure `provisional`.
  notes: context-packet: validator none — unavailable (third check)
  notes: third check NEEDS WORK — [INCOMPLETE] AC-04: a delivery is `complete` although its record contradicts itself in values that the writers repeat and nothing compares (important). The table of uncompared values gives a false reason for each one that it names:
         1. `target_tip` and `tree` of a refused request repeat the current or a superseded plan of the same pull request
         2. an integration intent with `external: true` repeats the starting tip or the previous merge commit as `target_tip`, and its receipt repeats `external`
         3. `replacements` of the first closure attempt repeat `knowledge_delta_replacements` of the finish
         4. `before` in the delta of the first closure repeats `knowledge_baseline` of the finish for each path in both
         5. `tip` of an intermediate closure plan repeats the parent of its publication, and all plans of one publication repeat `tip` and `delta`
         6. with a recorded `workspace` the first closure has `tip` equal to its parent
         7. each admitted path of the draft is the specification
         8. `superseded_at` is set exactly for a superseded attempt, and the first attempt has no review
         9. the path of `finalization_record` repeats the task name and `untracked_files`
  notes: third check: the real deliveries of the suite have an empty knowledge baseline, no replacements, no merge outside the delivery and no rebuilt closure. test_refused_request_repeats_its_pull_request pins a request on a tip that no plan has, so its fixture needs an amendment. All other criteria are met.
  notes: verification: review T-01 check none — unavailable
         tdd: third repair red — python3 -I -B scripts/check-retro-closure.py: 124 tests, 50 failures by assertion and no error in 11 tests, on Python 3.13 and 3.12, in about 12 s. Ten of the 13 new tests fail, and RealDeliveryTests.test_every_value_is_compared_or_named fails in all four deliveries.
         tdd: third repair red digest — outside merge → test_merge_outside_the_delivery_starts_at_the_accepted_target; replacements → test_first_closure_repeats_the_replacements_of_the_finish; knowledge baseline → test_first_closure_starts_from_the_knowledge_of_the_finish, test_closure_keeps_the_mode_of_a_shared_file; workspace → test_closure_in_a_workspace_starts_at_the_accepted_tip; admitted paths → test_draft_changes_only_its_own_specification; current attempt → test_published_attempt_is_neither_superseded_nor_refused; finalization record → test_finish_names_one_record_of_its_task; closure files → test_closure_changes_only_what_the_finish_names; journal name → test_finish_repeats_the_name_of_its_journal
         tdd: third repair — three new tests pass before the change: test_receipts_have_the_order_of_the_stages pins the existing order rule whose mutant survived, and two tests check the table of uncompared values itself
         tdd: amendment — the refused requests in test_refused_request_repeats_its_pull_request name the tip and tree of the current plan. The synthetic closure archives the specification with both halves of the move. Expected results are unchanged.
  notes: observer: the steps for a new record field are now above `UNCOMPARED` in scripts/check-retro-closure.py. Each entry names its kind, its writer and the reason, and a test searches the real records for equal values that the entry does not name.
         tdd: third repair green — 130 tests pass on Python 3.13 and 3.12 in about 12 s. Six tests were added after the freeze. The one for shared files of a rebuilt closure failed first, and five pin rules whose mutants survived. One case was added to test_first_closure_repeats_the_replacements_of_the_finish. No frozen expectation changed.
  notes: repair: a closure may change only the files that its finish names. A rebuilt one may also change every shared file, because the rebuild renders all of them on the later base.
  notes: limit: the history (refused requests, superseded plans, earlier closure attempts) can contradict itself in tips, trees, changed files and texts. The first closure of a delivery in a workspace that starts after the accepted tip is `provisional`.
  notes: context-packet: validator none — unavailable (fourth check)
  notes: fourth check NEEDS WORK — [INCOMPLETE] AC-04: a delivery is `complete` although its closure leaves out a tracked knowledge file that the finish changed, or is `verified-no-op` in spite of such a change (important). For a first or unchanged closure, `knowledge_changes` with a non-null `knowledge_baseline` entry and different digests name a path that `closure_delta` always writes. Nothing compares that, and no limit names it.
  notes: fourth check NEEDS WORK — malformed evidence: `observed_at` = `0001-01-01T00:00:00+10:00` in the review of the current closure attempt raises OverflowError from `verify_candidate`, because `_holds` does not catch it (important)
  notes: fourth check: all other criteria are met. No genuine record of the present controller was refused, and all 45 mutants of the verifier fail the suite.
  notes: improvements, Do Later: name in the limits that a missing archive row and the journal copy of the branch tips are not compared. Optional: change whole rows and types in the test of the real deliveries, and check an empty `after` of the finalization record.
  notes: verification: review T-01 check none — unavailable
         tdd: fourth repair red — python3 -I -B scripts/check-retro-closure.py: 135 tests, 15 failures by assertion and 2 OverflowError (the finding itself) in 5 tests, on Python 3.13 and 3.12. Test file SHA-256 87c0c6a2868926bae7eb18f432da90d4c11677355edec55a2fd85cb61d89aa30.
         tdd: fourth repair red digest — omitted knowledge file → test_closure_holds_every_knowledge_file_that_the_finish_changed; removed rows and empty values → test_missing_or_empty_value_is_refused_or_named, test_every_value_is_compared_or_named; time → test_time_at_the_edge_of_the_calendar_gives_a_reason; record row → test_closure_adds_the_record_as_a_file
         tdd: fourth repair green — 135 tests pass on Python 3.13 and 3.12 in about 20 s, the test file is unchanged after red
         tdd: fourth repair amendment — the test of the omitted file expected `complete` for a rebuilt closure without a file that only its delivery may change. It now expects `closure_unconfirmed`, because the controller refuses a base that changed such a file, so a genuine rebuilt closure always has the row. The cases moved to test_rebuilt_closure_holds_every_file_that_only_the_finish_may_change, and two table entries that excused the missing row and the unread index history were removed.
         tdd: fourth repair amendment red — 136 tests, 3 failures by assertion on Python 3.13 and 3.12 against the former module. Test file SHA-256 74970047be0fda25506e444017b7c74e386462ec5eed1c8acf7d755fb59b06c2.
         tdd: fourth repair amendment green — 136 tests pass on Python 3.13 and 3.12. The entry for the index history was removed after a first red run with 2 failures, because the new code compares the value; red was then observed again with the final file.
  notes: repair: a first or unchanged closure must change every knowledge file that its finish changed. The rule is skipped when the index of the finish moved, because the owner can then have committed the texts. A real delivery with such an unchanged closure is in the suite.
  notes: limit: a shared file can be missing from a rebuilt closure, because the later base may already hold its text. Every other changed file is required. A closure is `provisional` if the finish only undid the line endings of a Git filter.
  notes: context-packet: validator none — unavailable (fifth check)
  notes: suite time of about 20 seconds is accepted above the target of 10; it goes into five deliveries that the real controller drives
  notes: fifth check NEEDS WORK — [INCOMPLETE] AC-04, three wrong `complete` results on records of the real deliveries, observed with a renewed report (important):
         1. The archive is missing: `advanced` and `retargeted` stay `complete` as `verified-no-op`, and `outside` stays `complete` without both rows of the specification or of the task file. The closure starts at the accepted target of the last merge, and the stack names these files with mode and blob, so the record does show that Git tracked them. The limit that this is not recorded is false for such a closure.
         2. The exception for a moved index reads `knowledge_index_history` and `knowledge_indexes` from the receipt and not from the journal. A history that only the receipt has permits a closure without a changed file. The module text says that the proof takes these fields from the journal.
         3. A receipt without `knowledge_baseline` switches off the rule for changed files, also in a record with `closure_attempts`, which only later controllers write. The module text names no such limit.
  notes: fifth check: all other criteria are met. 22974 malformed values gave no exception, all 22 mutants fail the suite, and no earlier test was removed.
  notes: verification: review T-01 check none — unavailable
  notes: fifth repair design — one function derives the rows of the closure, and the delta is compared once with them.
         files known on the base: start with the original object of the specification, add the changes of each stack entry, forget all of them when a merge starts at another tip than the previous accepted target, and use them only if the first closure starts at the last accepted target. Otherwise the closure alone names the object.
         archive move (task files, specification): `must` if the source is known, no row if Git is known not to track it, else `may`; both halves together, same mode, same object unless the state file or a moved link changes the text.
         knowledge and moved links: `must` if the baseline or the known files name the object, the digests differ and the index did not move; no row if the baseline is null; else `may`. The baseline must agree with the files that the pull requests name.
         finalization record: `may`, as a new file, only if the finish names it. Every other path is unknown and refused.
         first closure: all of the above. Rebuilt closure: the same, but every shared file is `may` with an unknown start. No-op: no row, so nothing may be `must`, and no closure attempt may exist.
         one source: the decisions read the journal. All fields that the helper copies into its answer are compared once, for both modes; a copy that only one side has is refused.
         generations, from the history of the writers: finish with a finalization record or recorded replacements (needs the baseline) < record with `testing_policy` (needs the provider fields, the baseline, the answer version and the retroactive bindings) < `checkout` (needs `testing_policy`) and optional `workspace` (needs `checkout`) < `closure_attempts` (needs the baseline and all nine fields of each attempt).
         `provisional` on purpose: a finish accepted before the baseline existed and closed by a controller with attempts; a pull request that an owner merged outside the delivery, if somebody else changed one of its files on the base before the next merge.
  notes: context-packet: validator none — unavailable (sixth check)
  branch: feat/finalization-closure-proof
  base_branch: main
  base_commit: a234ddbede1d6e4b639483425162270d7ed9c6ec
         tdd: fifth repair red — python3 -I -B scripts/check-retro-closure.py: 153 tests, 116 failures by assertion and 4 errors for the two missing names of the module in 20 tests, on Python 3.13 and 3.12. 15 of the 17 new tests fail; two pin accepted or refused cases that already held. Test file SHA-256 74bd876e510e6d52d7863c92e562504335dcd8ee43d0c016d91dc03fa8d82e9b.
         tdd: fifth repair red digest — derived files → test_derived_files_are_the_files_of_the_controller, test_closure_without_any_set_of_its_files_is_refused, test_published_closure_is_not_a_closure_without_changes; one source → CopiedFieldTests, test_changed_copy_of_the_journal_never_excuses_a_missing_file; generations → test_record_has_the_fields_of_its_version, test_each_later_field_proves_the_knowledge_baseline
         tdd: fifth repair green — 153 tests pass on Python 3.13 and 3.12 in 22 to 24 s, the test file is unchanged after the last red. Three cases for surviving mutants were added after a first green; red was then observed again with the final file against the committed module.
         tdd: fifth repair fixtures — no test was removed. Fixtures that changed only the receipt copy now change the journal too; records of an earlier controller now lack its later fields; the attempts of one test have all nine fields. 22 table entries went (11 in each table), because the values are compared now.
  notes: fifth repair: the module has 1100 lines (965 before). It is not smaller, because the table of versions and the limits are new; `_moves`, `_linked_files`, `_shared_files` and `_missing_values` are gone.
  notes: sixth check NEEDS WORK — three genuine records are refused without a documented reason, each observed with the real writers (important):
         1. [INCOMPLETE] AC-01, copies: a finish that is repeated on the closure branch gives `outcome_mismatch`. `recorded_answer` of the helper returns `actions: []` on purpose, while the journal keeps its actions. `accepted_finish` accepts the answer, and the module before the fifth repair verified it. The copy test reads only `response` and not `recorded_answer`.
         2. [INCOMPLETE] AC-04, derivation and limits: a pull request that the owner merged outside the delivery, after somebody changed the specification on the base, gives `closure_unconfirmed`. The original object of the specification stays `must`, but no receipt shows the later base. The documented reason names only files of the pull requests and only a change between two merges. The module before the fifth repair gave `complete`.
         3. [INCOMPLETE] AC-03 and AC-04, identity check: if the owner archived the specification before the finish, the journal has the archived path as `spec_original`, and the record gives `identity_mismatch` and no verified finish. The controller supports this through `spec_current`. The fault is older than the fifth repair.
  notes: sixth check: the generations are sound. 8390 malformed values gave no exception. 31 of 34 mutants fail the suite. No earlier test was removed.
  notes: verification: review T-01 check none — unavailable
  notes: sixth repair design — three rules follow the writers.
         repeated finish: an answer with empty `actions` is accepted beside a journal with actions, only without `hook_receipts`, `finalization_record` and `untracked_files`, which each finish that ran adds. A partial list is refused. No other copied field differs.
         outside merge: once one merge is external, the original object of the specification is unknown and its row is `may`. A file that a pull request names keeps its rule. `knowledge_baseline` stays known, because the finish reads it after the merges.
         specification: the pair of original and current path in the journal is (spec, spec), (spec, archive) or (archive, archive), the places that the lease accepts. Without a move there is no row for it.
         unknown files: the second comparison is gone; the lookup of the row refuses them.
  notes: sixth repair paths — path → run and result with the new module. The probes ran before red, but this table was written after green.
         helper, first finish → 199 tests of check-finalization-record.py, 11 of check-phase-finalize.py, 37 of check-finalization-workflow.py, 4 of check-finalization-worktree.py: verified (former module)
         helper, repeat on the home branch → new suite, test_answer_of_every_path_of_the_helper_is_accepted: verified
         helper, repeat on the closure branch → the same test: verified, refused before
         helper, record write failed and finish run again → test_record_write_failure_leaves_the_marker_unset_and_a_rerun_completes: verified (former module)
         helper, retroactive binding → test_a_completed_retroactively_bound_task_reinspects_without_evidence: verified (former module)
         helper, specification kept for a later phase → test_phase_history_*: verified (former module)
         helper, adopted archive → its test ends at prepare; own run through archive and finish: verified (former module)
         controller, own merges, retry, new plan after a base move, workspace, rebuilt closure, no-op → the five real deliveries of the suite: complete
         controller, three stacked pull requests with the real helper → test_finalizes_three_stacked_pulls_and_publishes_the_tracked_spec_archive: complete
         controller, closure without a move of the specification → test_bound_closure_commit_on_verified_target: complete
         controller, no-op after a resume → test_resume_between_integration_and_verified_noop: complete
         controller, outside merge with a deleted branch, no-op → test_manual_integration_with_a_deleted_branch_resumes_finalization_and_closure: complete
         controller, recovery with an archived specification, no-op → test_manual_integration_branch_deletion_and_archival_recover_and_resume_to_closure: complete
         controller, specification edited on the base before an outside merge → new suite, delivery `edited`: complete, refused before; the same after the delivery had planned the merge → own run: complete
         controller, specification archived before the finish → new suite, delivery `archived`, real helper and controller in one run: complete, refused before; the same after an own merge → own run: complete
         controller, own merge and then an outside merge; squash merge outside; later base after an outside merge → own runs: complete
         controller, `reconcile_recovered` for the merge and for the closure → own run: complete
         controller, specification edited between two outside merges, named by the first → own run: `provisional`, documented
         controller, rebuilt, rejected, earlier form without attempts, no workspace → eight scenarios of check-delivery-rebuild.py: complete
         read only, no run compared: archive alias (its test stops before the closure), active testing policy, delivery identity with `run`, untracked specification in a real delivery, confirmed merge of an older plan
         tdd: sixth repair red — python3 -I -B scripts/check-retro-closure.py: 160 tests, 19 failures by assertion and no error in 5 tests, on Python 3.13 and 3.12, against the module with SHA-256 ccefbe336b3500520fa6d10e77f9ebb224215406e82d560cdd50bf08c9736e1d. Test file SHA-256 fcee6549aecabae3962c5d8e703374de1745fdb7a3b2bbf5a255024fd7eed11d.
         tdd: sixth repair red digest — repeated finish → test_answer_of_every_path_of_the_helper_is_accepted; outside merge → test_original_specification_is_unknown_before_a_merge_outside_the_delivery; archived specification → test_specification_can_be_archived_before_the_finish, test_specification_that_stays_in_its_place_is_no_change; both owner deliveries → test_deliveries_with_a_changed_specification_are_complete
         tdd: sixth repair order — a first red (159 tests, 18 failures) and green came before two surviving mutants. One test and one case were added for them, the former module was put back, and red was observed again with the final test file.
         tdd: sixth repair green — 160 tests pass on Python 3.13 and 3.12 in about 36 s (22 to 24 s before), the test file is unchanged after the last red. All 23 mutants of the changed functions fail the suite. The earlier proofs of false records still refuse each false record.
  notes: sixth repair limits — new: an answer without the three fields of a run and with empty `actions` can come from a repeated finish or from a changed answer of an earlier helper. Wider: after an outside merge a missing or other specification row is accepted if no pull request names the specification. The reason for `provisional` after an outside merge now covers each file that an earlier pull request names.
  notes: context-packet: validator none — unavailable (seventh check)
  notes: seventh check DONE — 9 of 9 criteria met, no critical or important finding. The three findings of the sixth check are closed with the real writers. 160 tests pass on Python 3.13 and 3.12, 8390 malformed values gave no exception, 19 of 23 mutants of the changed functions fail the suite. Three survivors change no result, one shows a missing test (P-7).
  notes: seventh check, paths that were read only — now run and `complete`: resume under the archive path before the finish is accepted, delivery identity with `run`, untracked specification after an own merge, after an outside merge, and tracked by the owner before an outside merge. Still read only: active testing policy, confirmed merge of an older plan.
  notes: seventh check, correction — an answer with empty `actions` can be told apart. Each helper that repeats a finish on a closure branch needs `checkout` in the first repository of the journal, and each helper that writes `checkout` adds the record fields to a finish that ran. Such an answer hides only the actions (P-8).
  notes: Do Later: P-4 for the observer leaf. Optional: P-7 test of an archive place outside the usual directory, P-8 require `checkout` beside empty actions, P-9 shorter suite.
  notes: verification: review T-01 check none — unavailable
  commits: 65b1eccca0663b9231d1de798bbcf664709681ae chore: update task records, bf19da387d465cc45046c3bebeea909579aece8a test: accept a finish only from its retained evidence, 5460b771f4346b9ab2a1bc1df8510e50fc9a2f5a feat: verify a finish from its retained evidence, 6905e6e23dc4f00b08b938069e8200718fe77175 test: hold a complete delivery to its own record, 9f1abb37c655950b247c140a125104defc78266f fix: compare every repeated value of a delivery record, fb730f1e221835180dbc4eace8a2a48563e071bc test: require the review of a rebuilt closure, 04f72cc508c054f0183706bd0f796141b7fae05e fix: require the review of a rebuilt closure, 4781b6704d6c4bfa5392e3b06b1e56b0e616d1f8 test: verify closures against real delivery records, 854eb8ff66dbbc7606efb471739a4d70f34e603e test: report record fields that no real delivery shows, b5eac3c4b8190eeb9a763e47985c3ee42a6ffeea fix: compare closures with every value that a delivery repeats, 897d59a52fdda1803d3fbce66633027965f2882c test: verify rebuilt closures and merges outside the delivery, c11d3b69042b9b92a04d930dd17c18fcd062b0af test: pin what a rebuilt closure may change, 4cfba4f435b3e41fd0e484e1370ad5b8bee74578 fix: compare every value that decides a delivery, abebdee43d1c55f89b24ee2e360b5721da7f0315 test: remove every value that a closure must hold, 4eef39322c81c5d3cbdc954a0f7550081e309200 fix: refuse a closure that leaves out a change of its finish, e596212b515eba8700297f4ac01104db8b5b1fc4 test: compare a closure with the files that its receipts prove, bbcf7f7ec363960f87d356537304ee46f5295c0c fix: derive the files of a closure from its receipts, e9d5b8addb576449a85978eb4710cad467f077cb test: accept repeated finishes and specifications changed by an owner, 6091ce6326198fc4ff4cdc94a043c323ffbb3a2c fix: accept every finish and specification place that the controller accepts, cad9abfcc59e336083278877743ce4d972bf5809 chore: update task records
  pr: none

T-02 | Event registry and leases | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — verdict DONE, 7 of 7 criteria met, no critical or important finding
  target_files: scripts/retro_events.py, scripts/check-retro-events.py
  blocker: none
  notes: difficulty 4 of 5. Concurrent writers, crash points, tokens and expiry in one durable format. Existing lock and publication helpers reduce the risk.
         tdd: unit, contract, integration — 69 tests, AC coverage 7/7
         tdd: red digest — AC-01 → RegistrationTests.test_one_proof_creates_one_pending_event_that_a_new_open_shows; AC-05 → ProcessTests.test_two_writers_of_one_proof_leave_one_event_and_one_lease, StorageTests.test_held_lock_is_reported_at_once_and_a_retry_succeeds; AC-07 → ProcessTests.test_kill_between_the_stored_result_and_its_acknowledgement, RecoveryTests.test_saved_result_closes_the_version_at_expiry, LeaseTests.test_token_*; AC-08 → GenerationTests (5 tests); AC-11 → LeaseTests.test_more_evidence_during_a_lease_leaves_the_successor_pending; AC-12 → RegistrationTests.test_replay_after_the_terminal_version_is_done_queues_nothing; event-registry → StorageTests, DurabilityTests, DirectoryTests, ClockTests, RecoveryTests, remaining LeaseTests and RegistrationTests
  notes: context-packet: implementer successor none — no-packet
         tdd: green — 69 frozen tests intact, 2 tests added (closed version permits no more work, public directory refuses every operation), 71 pass on Python 3.13 and 3.12
         limit: the fsync of the staging file stays, but no test on macOS detects its loss, because the publication helper synchronizes the clone itself
         observer: Registry(directory, token_source=...) from scripts/retro_events.py; every answer has status, event_id, generation and version; refusals for files add file; ValueError is malformed input, Blocked an unsafe directory, OSError a failed read or write whose change may be stored
         observer: register closures in order of finish.created_at, otherwise a reopening is proven only in the next pass; reopening_unproven writes nothing; reconciliation_required adds reason finish_changed or facts_incomparable
         observer: start_effect answers saved, confirm_clock settled, snapshot unchanged with the document in registry; snapshot contains lease tokens, which a status output must leave out
         observer: recover answers recovered, effects_outstanding, unchanged or clock_uncertain; except for clock_uncertain and refusals it has events (event_id, generation, version, state, result_digest) and held (event IDs)
         observer: triage, links and cursors are only checked to be lists; that leaf adds their item checks and its replacement in the same module
         cost: each operation reads and verifies every referenced proof and result, so its time grows with the registry
         architecture.md: entry 054-events in knowledge-deltas.json already describes the module, no new delta; verification: review T-02 check none — unavailable
         Do Later: P-2 a pass takes its time as late as possible and reports an uncertain clock, because two honest writers that commit in the reverse order of their times suspend all claims; P-3 one reconciliation item for one contradiction seen from several checkouts
         Optional: P-4 tests for the size limit of the registry and for a lost proof of a reconciliation item; P-5 the module text says that refusals by token, digest or reopening do not store an earlier time
  notes: context-packet: implementer none — unavailable
  notes: parallel by order of the owner of 2026-12-30: written in an own worktree at 65b1eccc, replayed onto the reviewed tip before validation
  notes: context-packet: validator none — unavailable
  notes: commits before the replay: 420e4267 test, ed49233e feat; validated on these bytes, replayed onto the reviewed tip afterwards
  notes: replay: the reviewed commits 420e4267 and ed49233e were built beside the first leaf and carried onto its reviewed tip without a conflict; both files are byte-identical and 71 of 71 tests pass on Python 3.13 and 3.12
  branch: feat/finalization-event-registry
  base_branch: feat/finalization-closure-proof
  base_commit: cad9abfcc59e336083278877743ce4d972bf5809
  commits: 2dcf9f34ef49cfaa200deda99b2c30822867c4a9 test: keep one durable event for each verified finish, 99de515debaae4ab1475411e7be0cd15cad2b015 feat: keep finish events in a durable registry with leases
  pr: none

T-03 | Assignment sweep | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed — all six criteria are met, and a lost writer epoch is a visible gap
  target_files: scripts/delivery_closure.py, scripts/check-retro-sweep.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: difficulty 3 of 5. A pure function with exact keys. The delicate parts are epochs, gaps and the digests pinned for the changed module.
         tdd: unit, contract — 42 tests in scripts/check-retro-sweep.py, AC coverage 6/6. The digest criterion is covered by the source guard command.
         tdd: red digest — AC-13 → test_lost_session_swept_twice_gives_one_interruption_and_no_finish, test_first_sequence_of_a_new_epoch_is_distinct_and_its_replay_is_not; AC-14 → test_later_closure_gives_one_link_and_leaves_the_expenses_alone; AC-15 → test_lost_final_signal_stays_a_gap_after_the_finish_is_recovered; assignment-sweep → ContractTests, CursorAndGapTests, ScopeTests; existing functions and import → ExistingFunctionTests (2 pins, pass before the change), ImportTests; edge → other InterruptionTests, SignalTests, RefusalTests
         tdd: green — 45 of 45 on Python 3.12 and 3.13. The 42 frozen tests are unchanged. 3 tests added: test_a_signal_that_waited_behind_a_gap_is_not_queued_as_late_by_a_repeated_sweep, test_a_watermark_below_a_received_signal_hides_no_gap, test_interruption_with_a_signal_digest
         context-packet: implementer successor none — no-packet
         source guard: only the scripts/delivery_closure.py dependency digest changed in 7 entries (6 of tests/model-plan.py: call, interrupt, exchange, test_bound_session_requires_matching_spec, and 2 in test_writer; 1 of tests/model-workflow.py: action), plus the manifest digest in source_guard.py. After a replay take the first value of `shasum -a 256 scripts/delivery_closure.py` for the 7 entries, then `shasum -a 256 tests/fixtures/validator-runtime/source_guard_exceptions.json` for the guard.
         for the observer: replace the stored cursors with the returned complete set, append the returned reviews (only new ones), and rebuild links, gaps and conflicts from each result. Pass the stored review records, not only their keys. Pass all retained signals, otherwise a finished phase appears as phase_missing.
         for the observer: ValueError refuses the whole call for a malformed or unknown record, a signal or watermark of an unlisted attempt or result, an attempt ID used twice in the roster or named unstarted, and a repeated result, watermark, cursor or review.
         for the observer: gap rows are sequence_missing (scope, writer_epoch, first_sequence, last_sequence), phase_missing (scope, phase) and liveness_unknown (project_id, result_id). Scope is project_id, result_id and attempt.
         tdd: repair red digest — lost epoch → EpochGapTests (9), test_a_watermark_without_any_signal_is_a_gap; pins, each proved by a mutant → test_the_highest_stored_epoch_decides_in_every_order, test_a_disputed_end_does_not_finish_a_phase, test_a_disputed_start_reopens_a_phase, test_nothing_behind_the_cursor_lowers_the_start_of_the_next_gap, test_the_newest_signal_selects_the_open_attempt, test_creation_time_of_a_finish, test_a_heartbeat_at_this_moment_is_known, test_a_signal_observed_exactly_at_the_deadline_is_not_late, test_a_signal_observed_after_the_deadline_is_queued_behind_a_gap
         tdd: test amended — test_a_watermark_without_any_signal_is_a_gap — a watermark of epoch 3 alone now also expects epoch_missing 1 to 2. The original expected only the sequence gap, which hid two lost epochs.
         tdd: repair green — 63 of 63 on Python 3.12 and 3.13. The set frozen with the repair tests is unchanged. The source guard entries named above are refreshed again.
         lost epochs agree with epoch_missing of project_signals. That function also names an epoch that has a watermark or a disputed signal but no usable signal. The sweep shows such an epoch as a sequence gap or a conflict.
         for the observer: a lost epoch gives the gap row epoch_missing (scope, first_epoch, last_epoch). It does not hold the cursor of a later epoch, because each cursor belongs to one epoch.
         for the observer: pass only proofs that verify_candidate returned. Keep a result in the roster and mark it closed, because one that leaves the roster gets no link.
         limits: a positive signal that waited behind a gap may stay unqueued after the heartbeat resumes, while the gap was visible. A positive signal behind a gap is queued as a late arrival only when the cursor reaches it, because its arrival time is unknown. The sweep does not check the closure fields that it does not read.
         architecture: row for scripts/delivery_closure.py returned as a proposed delta, not applied
         check: NEEDS WORK — [INCOMPLETE] interface assignment-sweep: important: a writer epoch that is lost completely gives no gap, although project_signals reports epoch_missing for the same records (scripts/delivery_closure.py, _sequence_gaps). Example: only epoch 2 sequence 1 with outcome completed and its watermark gives gaps []. All other criteria are met.
         verification: review T-03 check none — unavailable
         recheck: DONE — a lost writer epoch is a gap whenever a signal, watermark or cursor of a later epoch is passed. No criterion is open. An independent calculation agrees on 32,585 random sweeps with feedback. Optional points only.
         Do Later: The observer guide names what the sweep does not report, which is an attempt without expected phases, signals and watermark, and a stream without a watermark.
         Optional: Let a stored review make its epoch and sequence known. Remove the second blank line after test_cursors_of_other_results_are_kept.
         verification: review T-03 check none — unavailable
  notes: context-packet: implementer none — unavailable
  notes: parallel by order of the owner of 2026-12-30: written in an own worktree at 65b1eccc, replayed onto the reviewed tip before validation
  notes: commits before the replay: 0899f63e test, e1470365 feat; validated on these bytes, replayed onto the reviewed tip afterwards
  notes: context-packet: validator none — unavailable
  notes: context-packet: validator none — unavailable (second check)
  notes: commits before the replay: 0899f63e test, e1470365 feat, 02017475 test, 9b2a975e fix
  notes: replay: the reviewed commits 0899f63e, e1470365, 02017475 and 9b2a975e were built beside the first leaf and carried over without a conflict; all files are byte-identical, 63 of 63 tests pass on Python 3.13 and 3.12, the source guard passes
  branch: feat/assignment-gap-sweep
  base_branch: feat/finalization-event-registry
  base_commit: 99de515debaae4ab1475411e7be0cd15cad2b015
  commits: 090b2ad0415053069e20a17aacec69cbee59c21e test: triage lost and negative assignment signals without a finish, 2d62d0ef8f3c175cffd5a709c548dc983998c5ae feat: sweep assignments for lost and negative signals, 7888afd74febf988a702de5d058aea514d35f9ea test: show a completely lost writer epoch as a gap, 2068da14c2108c550b5e9449fe5cc6390a654808 fix: report a completely lost writer epoch, 1fc28b89dc96051db871fee3f4a85a56b3c911b2 chore: update task records
  pr: none

T-04 | Observer reconciliation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed — all criteria met; every proven source reaches the registry, and gaps, contradictions and open work are visible
  target_files: scripts/retro_events.py, scripts/retro_observer.py, scripts/check-retro-observer.py, scripts/check-retro-events.py
  blocker: none
  notes: difficulty 5 of 5. Joins three interfaces, owns most integration criteria and must stay correct after every interruption.
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — 70 tests in scripts/check-retro-observer.py, AC coverage 18/18; 9 tests added to scripts/check-retro-events.py for the accepted follow-ups, its 71 earlier tests are unchanged
         tdd: red digest — AC-01 → ClosurePassTests.test_verified_finish_gives_one_pending_event_and_an_equal_pass_changes_nothing; AC-02 → test_evidence_without_a_finish_stays_in_the_result_and_creates_nothing; AC-03 → test_interrupted_publication_is_provisional_until_the_closure_receipt_arrives, RetainedEvidenceTests.test_real_delivery_is_followed_from_its_receipt_to_its_publication; abandoned delivery → test_abandoned_delivery_is_a_verified_finish_that_names_its_end; AC-04 → test_complete_delivery_keeps_a_provisional_cost_while_its_parent_is_open; AC-05 → test_two_worktrees_and_the_archive_give_one_event; AC-06 → test_pass_restores_a_lost_event_and_lists_what_has_no_proof, HintTests.test_saved_response_restores_the_event_without_a_policy_entry_or_a_hint; AC-08 → GenerationTests; AC-09 → FailureTests, PolicyTests.test_pass_without_a_grant_does_nothing_and_names_the_cause, test_unreadable_evidence_is_inconclusive_and_named; AC-10 → test_marker_and_journal_without_a_response_are_visible_and_never_leased; AC-11, AC-12 → ReplayTests; AC-13 → TriageTests.test_lost_session_gives_one_item_and_a_new_epoch_adds_one, FailureTests.test_every_interrupted_write_is_completed_by_the_next_pass; AC-14 → TriageTests.test_recovered_finish_is_linked_once_and_the_lost_signal_stays_visible, RetainedEvidenceTests.test_cost_report_stays_available_and_its_records_do_not_change; AC-15 → the same TriageTests test; closure-proof → test_every_proof_of_the_verifier_is_registered_unchanged; event-registry → CommandTests; assignment-sweep → test_sweep_receives_the_roster_and_the_verified_proofs_and_its_result_is_stored; observer-pass → test_result_names_the_policy_the_registry_the_times_and_the_coverage, HintTests; edge → IdentityTests, PolicyTests, ProcessTests and the other tests
         tdd: red digest, registry — lost file → LostRegistryTests; one contradiction → ContradictionTests; size limit → SizeTests; rows of the sweep → StoredTriageTests
         tdd: red command — python3 -I -B scripts/check-retro-observer.py: 70 failures, 0 errors, all by assertion because scripts/retro_observer.py does not exist; python3 -I -B scripts/check-retro-events.py: 80 tests, 5 of the 9 new ones fail by assertion, 4 pin existing behavior (size limit, lost proof of a contradiction, two different contradictions, rows of a sweep are accepted)
         tdd: green — 70 of 70 in scripts/check-retro-observer.py and 80 of 80 in scripts/check-retro-events.py on Python 3.13 and 3.12; both frozen files are unchanged. scripts/check-retro-closure.py 160 of 160, scripts/check-retro-sweep.py 63 of 63 (3.13), the source guard passes. The full validator and the deferred suites were not run.
         mutants: 29 of 34 killed. Survivors, each shown to matter by a probe outside the suites: the result of the last registry read, too deep nesting, a stored proof lost after the snapshot, and the two sources of missing results (cursors, triage), of which the tests need only one. Tests for them were added afterwards.
         tdd: added characterization — 5 tests that pass on the committed code; each fails with its mutant and passes without it. In scripts/check-retro-observer.py: test_registry_damaged_before_the_last_look_ends_the_pass_as_unavailable (result of the last registry read dropped), test_too_deeply_nested_input_is_invalid (RecursionError not caught), test_result_that_only_a_stored_cursor_names_is_missed (cursors dropped as a source), test_result_that_only_a_stored_finding_names_is_missed (triage dropped as a source). In scripts/check-retro-events.py: test_lost_or_damaged_proof_is_a_failed_read (refusal not turned into OSError). Now 74 of 74 and 81 of 81 on Python 3.13 and 3.12; the 150 frozen tests and the production files are unchanged. No survivor is left of the 34 mutants.
         limits: a busy lock is tried three times without a pause. A hint without a response digest and without a delivery record stays unresolved in every pass. --token is visible in the local process list. The guide should say so.
         architecture: rows for scripts/retro_events.py and scripts/retro_observer.py returned as a proposed delta, not applied
  notes: context-packet: validator none — unavailable
  notes: check: NEEDS WORK — [INCOMPLETE] interface observer-pass and interface event-registry, AC-06 partly (a provable finish is not registered beside a bad hint)
         important F-1: a refused managed hint is joined with a good entry of the same delivery record (Pass._collect, _joins by evidence_path). If its file name sorts first, the provable finish stays unregistered in every pass. If it sorts later, or the policy lists the record, the contradiction disappears and the pass ends with 0.
         important F-2: the pass ends with 0 although something is open (Pass.open_reasons, _open_reasons): an unsettled effect of a superseded version, a provisional event whose hint was lost, and a stored interruption after the policy names no roster. The status command names the first two, but not the third.
         important F-3: a text of more than 4096 characters in one policy candidate (correction_id, authority or the reason of parent_run) passes the verifier, but Registry.register raises ValueError. The pass ends with 2 and arguments_invalid, without a pass result, and good candidates are not registered.
         important F-4: proof and result bytes are written before the guard reads the policy. After a withdrawal the pass leaves a new file in proofs, and save-result refuses with policy_changed after it wrote a file in results. The registry file itself is protected.
         important F-5: claim and status do not compare the project of the registry with the policy. A policy of another project leases an event, and status answers complete, while a pass refuses the same pair with registry_unmapped.
         test gaps: 4 of 21 mutants survive — the guard of the single commands, the comparison of a managed hint with its record, the checkout of the record, and the reason evidence_unavailable of an unreadable record
         verification: review T-04 check none — unavailable
         tdd: repair red digest — F-1 → SourceTests.test_each_source_keeps_its_answer_beside_every_other_one_in_both_orders (12 kinds of sources, 78 pairs, both orders), test_dry_run_stays_unresolved_after_its_finish_is_registered; F-2 → OpenItemTests.test_every_open_item_is_named_by_the_pass_and_by_the_status (10 kinds, 5 policies); F-3 → LimitTests.test_every_field_of_a_proof_has_the_limit_of_the_registry, test_size_of_a_proof_and_of_the_registry_is_the_answer_of_its_candidate, test_duration_that_no_time_can_hold_is_no_policy; F-4 → AuthorityTests.test_withdrawn_policy_leaves_the_whole_directory_as_it_is; F-5 → test_no_command_uses_the_registry_of_another_project; exit codes → test_one_cause_has_one_exit_code_for_every_command; other names → SourceTests.test_entry_with_another_name_is_reported
         tdd: repair red command — python3 -I -B scripts/check-retro-observer.py: 89 tests, 10 of the 15 new ones fail by assertion, 0 errors, on Python 3.13 and 3.12; the 74 earlier tests are unchanged and pass
         tdd: repair characterization, pass before the change — each proved by a mutant: test_hint_for_the_record_of_another_checkout_finds_none, test_unreadable_delivery_record_is_named_as_unavailable, test_policy_is_read_again_between_a_saved_file_and_the_registry, test_settled_effect_is_open_for_neither; without a mutant: test_long_specification_path_ends_at_the_verifier
         tdd: repair green — 95 of 95 in scripts/check-retro-observer.py and 81 of 81 in scripts/check-retro-events.py on Python 3.13 and 3.12. The 89 frozen tests are unchanged. 6 tests added with the repair: test_only_an_empty_staging_file_is_no_entry and test_policy_withdrawn_after_the_lock_is_taken_prevents_the_first_file (both failed before the change), and four that a surviving mutant asked for: test_staging_name_of_another_file_type_is_reported, test_staging_file_that_vanishes_hides_no_other_entry, test_hint_to_a_damaged_response_has_the_cause_of_the_response, test_dropped_roster_is_named_for_a_cursor_and_for_a_finding_alone. Closure 160 of 160, sweep 63 of 63 (3.13), the source guard passes.
         repair: each source is judged alone and joined only after its proof is registered; _stored_reasons decides what is open for the pass and for status; a refusal of the registry becomes the reason of its row (proof_beyond_limits, registry_full); the policy is read before the lock, before each proof or result file and before the replacement; Registry(project_id=...) refuses a registry of another project in _load.
         repair: also fixed — a saved dry run took the proof of its registered finish; start-effect gave exit code 1 for invalid input and for an unusable registry.
         mutants of the repair: 42 of 42 killed
         limits: the registry does not store that an assignment was closed, so a finished project keeps its roster entries. lease_seconds and deadline_seconds are at most 3,162,240,000 (DURATION_LIMIT).
         recheck: NEEDS WORK — F-1 to F-5 are repaired and the four test gaps are closed. [INCOMPLETE] interface observer-pass, AC-03 partly (one new finding in the joining of sources)
         important F-6: a found managed source is joined with a policy entry of the same finish without a comparison of their facts (Pass._register, Entry.key). If the policy names a retained copy of the delivery record, a published record that a hint finds is never registered and the event stays provisional. If the two records contradict each other, the pass ends with 0 and shows no reconciliation. The gap is older than the repair and was missed in the first check.
         verification: review T-04 check none — unavailable
         tdd: repair red digest, joining — AgreementTests in scripts/check-retro-observer.py (6 tests: publication beside an older copy, next version of the registered copy, contradicting records, equal facts in one row, every proof reaches the registry and a pass equals single registrations, stored facts independent of the kind of a source); project of a stored proof → StorageTests.test_no_operation_reads_the_registry_of_another_project in scripts/check-retro-events.py
         tdd: repair red command, joining — python3 -I -B scripts/check-retro-observer.py: 102 tests, the 6 new ones fail (75 subtests), 0 errors; python3 -I -B scripts/check-retro-events.py: 82 tests, 1 fails (subtest proof), 0 errors; equal on Python 3.13 and 3.12. The 95 and 81 earlier tests are unchanged and pass.
         tdd: repair characterization, joining — test_reopening_comes_first_although_the_next_closure_proves_more passes before the change and fails without the order of creation
         decision: proofs with one creation time are registered with more facts first, then by content, because creation time alone lets the kind of a source decide the stored versions and rows
         tdd: repair green, joining — 105 of 105 in scripts/check-retro-observer.py and 82 of 82 in scripts/check-retro-events.py on Python 3.13 and 3.12; the frozen tests are unchanged. 3 tests added: test_policy_entry_beside_a_richer_source_names_the_same_finished_version, and two that a surviving mutant asked for: test_source_that_agrees_with_the_registry_never_joins_a_contradicting_one, test_policy_withdrawn_after_the_last_change_ends_the_pass_as_inconclusive. The closure and sweep suites (3.13) and the source guard pass. The full validator and the deferred suites were not run.
         repair, joining: Pass._register gives every proof to the registry and joins a found source only after the answer unchanged; _registration_order replaces Entry.key; Registry.proof refuses a proof of another project
         mutants of the final code: 84 of 87 killed. Survivors: the test for unchanged and the version in the row key are equivalent under this order; the finish revision as the last sort key is untested, because no pass is known that reaches it.
         limits: a policy entry that is registered after a richer source keeps its own row. It has the delivery status of the stored version, but the mode, finish revision and parent run of its own proof.
         recheck: DONE — F-6 is repaired and no criterion is open. In 360 random layouts of agreeing, older, abandoned and contradicting records with corrections and a later closure, the stored facts, the refusals and the exit code did not depend on the role or the order of the sources, and an equal pass changed no byte. The three surviving mutants change no result that a pass can store.
         Optional: P-5 is settled by the design text and P-6 by the repair. P-7 Correct the comment about the revision in the registration order. P-8 Say that the parent run and the places in a stored proof come from the proof that is registered first. P-9 The guide says that corrections belong to the managed candidate if the finish has a delivery record.
         verification: review T-04 check none — unavailable
  branch: feat/finalization-observer-pass
  base_branch: feat/assignment-gap-sweep
  base_commit: 1fc28b89dc96051db871fee3f4a85a56b3c911b2
  commits: cf94dd49ec00cfb8c85bcae765d7a205b89c9415 test: reconcile finish evidence, assignments and results in one pass, 590cf7c0b5691578a350828f13920b60f6a30a5f feat: reconcile finish evidence and assignments in one observer pass, 6ae6e5787b380c0ca6579de5610143ccc9deaff0 test: cover late registry damage, lost proofs and single result sources, 44af16ede52064671aa0d3ce07253897e4a63ccb test: agree on open work and judge every finish source alone, 10fd51127973995bb6de357769d49df6a653e17f test: tell staging rests from foreign files and keep a dropped roster open, c2f156ed67091f10d004a5c3c326a1a6407b64aa fix: judge every finish source alone and share one rule for open work, ea8d41d2860497b02ce7a75eae70120ecb99fc47 test: let the registry decide which finish sources agree, 90cf0d7c0f6b90687042ff2c881cb623046abbc7 test: pin the row of a policy entry beside a richer source, 17ef1c454b7d3717b3052575842a9e7d17ea9273 fix: let the registry decide which finish sources agree, e640d150c7eaa792edb14ed75cb0ea1622841ea5 chore: update task records
  pr: none

T-05 | Optional hints and guide | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: closed — verdict DONE, 6 of 6 criteria met, no critical or important finding
  target_files: scripts/retro_hint.py, scripts/retro_observer.py, scripts/check-retro-observer.py, workflows/finalization.md, workflows/deliver-spec.md, docs/FINALIZATION-EVENTS.md, docs/README.md, docs/reference/manifest.json, docs/reference/commands.md, scripts/README.md, scripts/test-set.json, scripts/check-run-tests.py, scripts/check-delivery-closure.py
  blocker: none
  notes: difficulty 3 of 5. Small code, but it touches the critical path of two workflows and all shared registration files.
  notes: context-packet: implementer none — unavailable
  notes: tdd: contract — 29 failing tests and 1 pin (test_order_of_steps_and_stages_is_unchanged), AC coverage 6/6. The promise is about output, exit codes and killed processes, so the relay tests use real processes. No separate unit or smoke level is needed.
         tdd: red digest — AC-03 → test_parent_hint_is_enough_from_the_receipt_to_the_publication, test_parent_step_leaves_a_hint_that_the_pass_reads; AC-09 → test_every_fault_of_the_owner_leaves_the_finish_and_the_files_as_they_are, test_fault_during_the_save_changes_neither_the_output_nor_the_exit_code, test_output_is_complete_before_the_save_starts, test_save_ends_at_its_deadline_and_a_signal_does_not_end_the_relay, test_closed_or_slow_output_never_reaches_the_finish, test_held_lock_is_neither_taken_nor_waited_for, test_wrong_arguments_cost_no_output, test_copy_needs_no_other_file_of_the_repository, test_relay_step_keeps_the_output_and_the_exit_code, test_command_ends_at_its_deadline_and_never_reads_its_input; event-registry → test_saved_response_and_hint_have_the_paths_and_shapes_of_the_registry, test_existing_file_is_kept_and_a_link_is_not_followed, test_save_that_is_killed_at_any_step_leaves_only_whole_files, test_only_a_complete_finish_response_is_saved; observer-pass → test_a_hint_costs_nothing_when_it_is_lost_and_proves_nothing_alone, test_hint_is_one_pointer_without_a_receipt, test_nothing_is_saved_without_a_grant_or_with_wrong_arguments; workflows → WorkflowStepTests; guide and registration → GuideTests, ScriptTableTests, DeliveredDefinitionTest
         tdd: red command — python3 -I -B scripts/check-retro-observer.py: 133 tests, 27 failed test methods, 0 errors, all by assertion; python3 -I scripts/check-run-tests.py DeliveredDefinitionTest: 5 tests, 2 failures
  notes: tdd: green output — python3 -I -B scripts/check-retro-observer.py: 133 tests pass on Python 3.13 (42 to 49 s at load 23) and on 3.12 (47 s at load 34); DeliveredDefinitionTest 5, check-delivery-workflows 21, check-delivery-closure 23 pass; frozen tests unchanged
  notes: open: scripts/lint-instructions.py exits with 1 until ten rows for the name of the finalization script are added to the migration record. The rows are returned as a delta, because that file is outside the target files.
  notes: finding: install_publication_file on macOS follows a dangling link at its destination. The hint script links a staged file from the registry root instead. Separate follow-up.
  notes: context-packet: validator none — unavailable
  notes: target added with this reason: the lint of old names needs one recorded row for each new line that names the finalization coordinator file, docs/audits/2026-11-25-rule-migration-map.md
  notes: check: criterion 6 (guide) is partial. Criteria 1 to 5 are met.
  notes: important: docs/FINALIZATION-EVENTS.md, Limits and Retention, say that a finish whose response nobody saved stays unresolved with finish_response_missing. This holds only if a hint or an entry in closures names it. Otherwise the pass gives status complete, exit code 0 and no row, also beside a complete journal in a listed checkout. This is the state after a save that failed before its first file.
  notes: Optional: P-1 to P-6 in Improvement Proposals (T-05). The former open note about the lint of old names is settled, scripts/lint-instructions.py exits without a finding for the ten rows.
  notes: verification: review T-05 check none — unavailable
  notes: amendment: scripts/retro_observer.py is opened for one addition. Reason: a complete journal without a trusted response must stay a visible gap (AC-10), also when no hint and no entry names it.
  notes: repair: tdd: red digest — AC-10 → test_complete_journal_without_a_response_is_a_gap_and_stores_nothing, test_one_finish_in_several_checkouts_and_under_several_aliases_is_one_row, test_later_finish_is_visible_beside_every_trace_of_the_earlier_one, test_refused_source_that_names_the_finish_is_its_only_row, test_unfinished_journal_is_silent_and_an_unusable_one_is_named, test_alias_of_two_tasks_names_no_task, test_only_the_fixed_places_of_listed_tasks_are_used; guide and P-1 to P-3 → test_guide_says_what_a_pass_finds_without_a_pointer, test_guide_gives_every_option_and_mode_that_a_command_needs; P-4 → five new entries of SILENT; P-6 → test_modes_of_a_save_do_not_depend_on_the_umask. Pins, passed before the change: test_registered_finish_gives_no_row_after_its_source_is_gone, test_finish_that_ends_during_the_pass_is_no_gap, test_save_that_lost_its_relay_ends_by_itself_and_holds_no_output (P-5)
         tdd: red command — python3 -I -B scripts/check-retro-observer.py with the code of a9c91865: all new failures by assertion, 0 errors
  notes: repair: green output — python3 -I -B scripts/check-retro-observer.py: 146 tests pass on Python 3.13 (47 s, load 22) and 3.12 (51 s, load 22); lint-instructions 0, gen-docs --check 0, check-delivery-workflows pass
  notes: repair: frozen tests corrected because a complete journal that nothing names is now a gap — fixture projects `other` and `later` get their journal only when a test asks for their evidence; three tests expect one more row; six tests take the unrelated journal away; one drops an unrelated task from its policy
  notes: second check at 7d0e6881: the first finding and P-1 to P-6 are settled. Criterion 6 (guide) is partial, criteria 1 to 5 are met.
  notes: important: scripts/retro_observer.py, Finish.is_named_by, compares only checkout and specification of a bare hint. A hint whose task_path names one task hides the open finish of another task of the same specification. A hint with the digest of a lost earlier response hides a later finish of the reopened task. The pass shows only the row of the hint, without a task, and ends with exit code 1 as before. The guide says that only a source that names the same finish replaces the gap.
  notes: important: docs/FINALIZATION-EVENTS.md says that status shows everything that is open. With an unregistered complete journal reconcile gives closures_unresolved and exit code 1, and status gives complete and exit code 0. The same holds for each refused source. The sentence is older than the repair and was missed in the first check.
  notes: Optional: P-7 and P-8 in Improvement Proposals (T-05).
  notes: second repair: tdd: red digest — test_hint_for_one_task_hides_no_finish_of_another_task_of_its_specification, test_trace_of_a_registered_finish_hides_no_later_one, test_only_the_digest_of_the_journal_puts_the_gap_into_the_row_of_a_refused_source, test_checkout_that_cannot_be_read_is_one_row, test_guide_separates_the_status_from_a_pass; pins, passed before the change: test_status_does_not_look_for_a_finish_without_a_proof, test_source_without_a_digest_does_not_hide_an_unreadable_journal
         tdd: red command — python3 -I -B scripts/check-retro-observer.py with the code of 7d0e6881: the new failures are assertions
  notes: second repair: green output — python3 -I -B scripts/check-retro-observer.py: 152 tests pass on Python 3.13 (51 s) and 3.12 (56 s) at load 24 to 28; lint-instructions 0, gen-docs --check 0
  notes: second repair: expectations corrected because a source without the digest of the journal stands beside its row — one more row in eleven tests; test_refused_source_that_names_the_finish_is_its_only_row is replaced by the test of the digest
  notes: third check at d67522a5: DONE. Both findings of the second check are settled, no source hides a complete journal of another finish. Optional: P-9 in Improvement Proposals (T-05). The four finalization and cleanup suites and the other deferred suites are not run yet.
  notes: verification: review T-05 check none — unavailable
  branch: feat/optional-finish-hints
  base_branch: feat/finalization-observer-pass
  base_commit: e640d150c7eaa792edb14ed75cb0ea1622841ea5
  commits: 011edc342ea876d2df3648987038008a88a424a6 Merge branch 'main' into feat/optional-finish-hints, f3b2ee53c2344ffe33c9c4a6fc61897a0e9acc14 test: tell the observer about a finish without touching its output, a9c91865356c70d773e1dfce98f46beedb580274 feat: let a finish leave an optional pointer for the observer, 2063078dcaf8fe48f0e4c57579f5500daaac3d2e test: show a finished task whose response nobody saved, 7d0e6881aa763991deafb56c8b0e418fcfd0f059 fix: show a finished task whose response nobody saved, ecf4ba67ba28ab4714b7400e6c8bb15d8ddc6d4e test: never hide an open finish behind a hint, d67522a5abc474c3fb2aa965b3142f9657af7e8e fix: never hide an open finish behind a hint, c4227351cb81f80f64881a4add1b61cc0b9dcab2 chore: update task records, 7cf0cf406413290f6a94e3d9d048ad395af3ac6e Merge branch 'main' into feat/optional-finish-hints, 40fa2969a0c8acb55c1b632b16331b3c9566e918 chore: update task records, 8b0001f6f16fe124f938a869473ce99155a2e564 chore: update task records
  pr: none

T-06-fix-reopened-finish-evidence | Evidence of a reopened finish and physical checkout paths | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met after one repair: each finish at a reused place is proven from its own archive, an unphysical or unreachable checkout is one named gap, and the guide steps for a late owner work as written
  target_files: scripts/check-retro-closure.py, scripts/check-retro-observer.py, scripts/retro_closure.py, scripts/retro_observer.py, docs/FINALIZATION-EVENTS.md
  blocker: none
  notes: the row and block ID is T-06 while the leaf runs, because the session checkpoint keys the directory by its number; the full fix ID returns after validation
         tdd: integration, contract — 11 tests, AC coverage 6/6 (the sixth is the unchanged existing set)
         tdd: red digest — right generation after both cleanups → test_each_finish_at_one_place_is_proven_from_its_own_archive, test_receipt_of_each_finish_is_proven_from_its_own_archive, test_equal_archives_of_one_finish_are_one_proof_beside_another_finish, test_second_finish_is_the_next_generation_after_both_cleanups; wrong archive → test_unusable_archive_proves_nothing_and_hides_no_intact_one, test_second_finish_is_the_next_generation_after_both_cleanups; physical path → test_pass_names_a_checkout_whose_path_is_not_physical, test_check_and_pass_name_the_path_of_an_entry_below_a_link; relay → test_relay_is_silent_about_a_linked_checkout_and_the_pass_names_it; guide → test_guide_gives_the_order_of_a_reopening_and_the_end_of_an_entry, test_guide_prints_the_physical_path_that_a_checkout_needs, test_steps_for_a_late_reopening_work_as_written
         tdd: green — 11 frozen tests unchanged, 8 added: test_other_bytes_of_the_same_closure_leave_only_that_finish_unresolved, test_pass_names_a_checkout_in_another_spelling, test_check_names_an_entry_in_another_spelling, test_command_of_the_guide_prints_the_spelling_that_a_pass_accepts, test_parent_that_cannot_be_listed_leaves_the_comparison_of_the_resolved_path, test_name_that_its_parent_does_not_list_is_no_other_spelling, test_linked_checkout_never_replaces_the_physical_place_of_a_state, test_guide_names_the_limits_of_archives_and_spellings
         intact archives with other bytes of the same closure keep that finish unresolved; a second mount of one directory is not recognized (limit in the guide)
         repair: a path that cannot be examined is again the gap of its own checkout or entry, and a row without a proof is never verified; the guide tells a closure from the commit that moved the task back
         tdd: repair red then green — 5 tests added: test_listed_checkout_is_one_gap_and_the_pass_goes_on, test_entry_is_one_gap_in_the_pass_and_in_check, test_link_that_cannot_be_read_is_no_physical_path, test_no_error_leaves_a_verified_row_without_a_proof, test_guide_tells_a_closure_from_the_commit_that_moved_the_task_back
         architecture: no change of a module or an exported interface
         check: all acceptance criteria met, one important bug — `_is_misnamed` in scripts/retro_observer.py lets the OSError of `Path.exists()` escape. One listed checkout, or one `closures` entry, below a directory without search permission or with a name that is too long stops the whole pass with exit 3 `registry_unavailable` and registers nothing; `check` answers exit 2 `candidate_unavailable`. Before the fix the pass gave one row `evidence_unavailable`, exit 1, and registered the other finish. For the entry the stopped pass also prints the row as `verified` without a proof
         check: optional — the first command of the late steps in docs/FINALIZATION-EVENTS.md also lists the commit that moved the task back, not only closures; verification: review T-06 check none — unavailable
         recheck at 6490dbad: DONE, both findings above are repaired. Thirteen kinds of unusable or removed paths, each as a listed checkout, as an entry and in check, stopped or hid no other finish
         ### Optional: a checkout that is removed between two calls of the path check is named checkout_not_physical in that one pass, and the next pass is clean; verification: review T-06 check none — unavailable
  branch: fix/reopened-finish-evidence
  base_branch: feat/optional-finish-hints
  base_commit: 8b0001f6f16fe124f938a869473ce99155a2e564
  commits: 64d0229110089fbed3527b6dae4901e3e10bb280 test: prove a reopened finish from its own archive, 391a9f4e48bc2834003e1064330f1fd9d1c294a3 test: name a checkout that is listed in another spelling, 7df05812e83432e1c28098a3fdd0defa7bea5fcc fix: choose the archived journal by the digest of the finish, eabce595181d7e0bdb820cd3a2971b8aedd092f7 test: keep a pass going when one checkout cannot be reached, 6490dbadabbd24a076eacf4fa549294c2c80701f fix: keep a pass going when one checkout cannot be reached, 44f175518f8c203a579af4d690d684d94091d556 chore: update task records
  pr: none

T-07-fix-reviewed-audit-record | Reviewed audit record of retained names | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met: the check accepts exactly the ten reviewed rows, the rebuilt original keeps its digest, and every changed copy fails
  target_files: scripts/check-lint-instructions.py
  blocker: none
  notes: the row and block ID is T-07 while the leaf runs, because the session checkpoint keys the directory by its number; the full fix ID returns after validation
  notes: context-packet: implementer none — unavailable
         tdd: contract — 1 existing test, no test added, AC coverage 3/3
         tdd: red digest — reviewed audit → test_migrated_sections_name_current_readers_and_evidence: AssertionError, audit digest 663c267e... instead of the pinned 9befe1e5...; the other 4 tests of the class pass
         tdd: red command — python3 -I -B scripts/check-lint-instructions.py MigrationEvidenceContract
         tdd: green — the same command: 5 tests pass on Python 3.13 and 3.12 (1.6 s each); lint-instructions 0
         test correction: the test was wrong, because the reviewed audit really gained ten rows that the stale-name check of scripts/lint-instructions.py requires: without them it reports exactly these ten lines. Old expectation: audit digest 9befe1e56185edef6447ccb103a25a1efeaad7bf5fc936424b8f90738d5a44a9, the audit at 95cdc4c7. New expectation: 663c267ee74eee6e2c834cf1769dbb3879fdef1fe56282079f4dd12af47d6dff. The rebuilt original also leaves out the nine rows of the three new scripts and the one finish command row of workflows/finalization.md; its digest 90f677a1... is unchanged
         proof with changed copies outside the repository: 15 added, removed, edited or swapped rows all fail, also for the new scripts, and the older workflow row stays in the original. The file digest alone catches changes within the ten rows, as with the earlier filters
         architecture: no change of a module or an exported interface
         check at 096b18c1: DONE. The ten rows are the whole difference to the audit at 95cdc4c7, each names a present line, and seven changed copies fail
         ### Optional: the filter leaves out every row of the three new scripts and does not count them, so only the file digest guards these rows; verification: review T-07 check none — unavailable
  branch: fix/reviewed-audit-record
  base_branch: fix/reopened-finish-evidence
  base_commit: 44f175518f8c203a579af4d690d684d94091d556
  commits: 096b18c1e52f7de085da451137aa9087edda1bdb test: accept the reviewed audit rows of the closure observer, 7b21d8b541380afef76c9de8de9f65c9305a8192 chore: update task records, 31637ba8d6f102fe541c153fa187f7b1fa37b379 docs: record verified finalization events and their limits, 386ab4f1c950a01b2a2653498cd60d2049a8f0ff chore: update task records
  pr: none

## Execution Report
- T-01: reviewed — verification of retained finish evidence without a live worktree, final independent verdict DONE
- T-02: reviewed — private event registry with leases and recovery, final independent verdict DONE
- T-03: reviewed — sweep of the assignment roster, final independent verdict DONE
- T-04: reviewed — observer pass over the owner policy, repairs for joining and exit codes, final independent verdict DONE
- T-05: reviewed — optional hints, workflow steps and guide, two repairs for finishes that nobody named, final independent verdict DONE
- T-06-fix-reopened-finish-evidence: reviewed — second finish of a reopened task, visible gap for a checkout path that is not physical, guide for late reopening, one repair, final independent verdict DONE
- T-07-fix-reviewed-audit-record: reviewed — the migration check accepts the ten reviewed audit rows, independent verdict DONE

Completed 7, blocked 0, deferred 0, not reached 0. No composite.
spec-run: proposals retained for post-delivery review; no application. Proposals that a repair settled are marked in their sections.
Deferred to the single final run of the specification: full contract validator, both Python versions of the new suites, and all cleanup, integration, finalization, delivery, instruction, guard, inventory, packet, capture, deployment and test runner suites on the final revision.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Interface closure-proof — verify_candidate(candidate, read_bytes) returns status verified or unresolved, sorted reason codes and either null or one closure_proof version 1 record with identity, finish evidence, the sorted fact set, delivery status, parent run observation, corrections and the digests of the bytes to retain. | PASS: `verify_candidate`, `_prove`. ProofShapeTests, CandidateTests, RealDeliveryTests. Own run: a real finish in a spec worktree, its response checked by `check` and by a pass |
| Interface event-registry — Registry(directory, project_id=None, token_source, guard) offers proof, sweep, preview, register, claim, save_result, acknowledge, start_effect, settle_effect, recover, confirm_clock and snapshot, takes the current time as an argument, accepts any closure_proof version 1 record, and returns a status with event ID, generation and version or refuses without a write. With a project ID every operation, `proof` included, refuses the registry of another project; `proof` raises OSError. | PASS: `Registry`. check-retro-events.py 82 of 82, AuthorityTests test_no_command_uses_the_registry_of_another_project. Own run: every operation except `confirm-clock` by command, refusals `stale_token`, `not_pending`, `effects_outstanding` |
| Interface assignment-sweep — sweep_assignments(roster, signals, watermarks, closures, cursors, reviewed, now, deadline_seconds) is pure and returns new reviews with project-scoped keys, the next cursors, visible signal gaps, conflicts and links from closures to results. | PASS: `sweep_assignments`. check-retro-sweep.py 63 of 63. Own run: one interruption, a new epoch, its replay and a later finish through the commands |
| Interface observer-pass — one pass over an observer_policy version 1 file returns the rows of all accepted finishes and one row for each refused source, with status verified, provisional or unresolved and its causes, never joins two policy entries, the triage and gap rows and the pass coverage, and a hint is one finalization_hint version 1 file in the hints directory. Every proven entry is registered, whatever its source. A found source joins an existing row of a version only when the registry answers `unchanged` for that event and version; every other answer keeps its own row. Proofs are registered by creation of their finish, then the one with more facts first, then by content, so the kind and name of a source decide nothing about what is stored. A policy row shows the stored delivery status, but the mode, finish revision and parent run of its own proof. The parent run and the places of the evidence in a stored proof come from the proof that is registered first. A pass also reads the journal of each listed task at its fixed places in the listed checkouts. A complete one whose closure no proof of this pass or of the registry has gives one row: source kind `journal`, reference = absolute path of each copy, reason `finish_response_missing`, mode, closure and event null, exit code 1. It stores nothing. A damaged journal gives `journal_invalid`, an unreadable one `evidence_unavailable`, an alias of two tasks `task_ambiguous`, and an incomplete one gives no row. A refused source replaces the journal row only if it names the digest of the same journal. A hint, or an entry that gives only a path, stands beside it, so one finish can have two rows. A listed checkout whose journals cannot be read gives one row: source kind `journal`, reference = the checkout, task null, reason `evidence_unavailable`. `status` covers the registry and the roster and reads no evidence. It can end with 0 while a pass ends with 1. | PASS: `Discovery.finishes`, `Pass`, `Entry.cause`. PhysicalCheckoutTests, UnreachablePathTests, UnnamedFinishTests. Own run: thirteen kinds of unusable or removed paths, as a listed checkout and as an entry, gave one row each at most and never stopped or hid the other finish. A checkout listed through a link or in other letter case gives `checkout_not_physical` and exit code 1. This cause is newer than the text of the item. A second mount of the same directory is not recognized, which the guide states as a limit |
| Only an exact retained finish response or the saved finalization receipt of a delivery record proves a finish. A marker, journal, archive or tracked record alone never does. | PASS: `_standalone_finish`, `_managed_finish`. test_marker_and_journal_without_a_response_stay_unresolved, test_tracked_finalization_record_alone_is_no_finish. Own run: a journal alone gives `finish_response_missing` and no event |
| The project, stable task and generation determine the event ID. No identity comes from a checkout path, and an unmapped checkout or task is unresolved. | PASS: `_event_id`, `Policy.task_of`, `require_checkout`. IdentityTests. Own run: the event ID stayed equal after the cleanup of the worktree and in a rebuilt registry |
| Verified fact sets are ordered by strict inclusion only. A strict superset creates a pending successor, an equal set with equal finish bytes or a subset changes nothing, and every other relation keeps the current version and records a reconciliation item. | PASS: `Registry._extend`. RegistrationTests, AgreementTests. Own run: publication during a lease made version 2 pending, an older copy changed nothing |
| Every accepted change is one atomic replacement of the registry file under one exclusive kernel lock, after the referenced proof or result bytes are durable. A crash leaves either the old or the new complete registry. | PASS: `_change`, `_store`, `_replace`. DurabilityTests, ProcessTests. Own run: 25 rounds of three passes at once with one of them killed left one event, one version and a readable registry each time |
| Only the active token of the current leased version can save a result, start an effect or acknowledge. A stale token changes no byte. | PASS: `_Token.find`. LeaseTests. Own run: the old owner of an expired and renewed lease got `stale_token` for `save-result` and `acknowledge`, the new owner was accepted |
| An event with an unsettled effect or an uncertain clock is never leased again automatically. | PASS: `_recover_version`, `claim`. RecoveryTests, ClockTests. Not repeated by an own run |
| A generation advances only for a new closure whose journal was created after a verified reopening of the latest generation. A late defect is a new version of the old event. | PASS: `_create`, `_is_reopened`. GenerationTests of both suites. Own run: a real second finish of a reopened task became generation 2 only with the registered reopening, otherwise `reopening_unproven`, and a third finish became generation 3 |
| An interruption, timeout or missing signal never creates a finish, a terminal cursor or an expense. Finish evidence and signal cursors are stored apart, and a recovered finish leaves the earlier gap visible. | PASS: `_interruptions`, `_closure_links`. InterruptionTests, TriageTests. Own run: two passes without proof gave one interruption and no event, and the gap `phase_missing` stayed after the recovered finish |
| A hint writes at most one private file, takes no registry lock, always exits with 0 and is bounded by its own deadline. The delivery result is identical with the hint disabled, failing or blocked. | PASS: `retro_hint.py`. RelayTests, ManagedHintTests. Own run: the workflow step gave the exact output and exit code 0 for real finishes, and the relay took 0.04 to 0.06 s with a held lock, a registry without access and a pipe as policy. The relay saves the response beside its one hint file, as the guide says |
| Equal frozen inputs, policy and time give equal decisions and evidence references, and no operation changes its input files. | PASS: `_registration_order`, sorted results. test_what_is_stored_does_not_depend_on_the_kind_of_a_source, test_order_of_the_inputs_does_not_matter. Own run: repeated passes changed nothing and the roster kept its bytes |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 — Given a matching trusted complete result, stable validated journal and unique completion marker, when evaluated, then a single event becomes pending. | PASS: test_verified_finish_gives_one_pending_event_and_an_equal_pass_changes_nothing. Own run: real finish, one event `created`, then `unchanged` |
| AC-02 — Given a dry run, a tracked record alone or an archived task still in validation, when evaluated, then no event is created. | PASS: test_evidence_without_a_finish_stays_in_the_result_and_creates_nothing, test_archived_task_in_validation_is_no_finish |
| AC-03 — Given a saved finalization receipt followed by interrupted publication, when evaluated, then the observation remains available with provisional delivery status. | PASS: test_interrupted_publication_is_provisional_until_the_closure_receipt_arrives. Own run: receipt without closure gives `provisional`, `stage_open`, exit code 1 |
| AC-04 — Given verified development, integration, finalization and published or verified-no-op closure with an open parent run, when evaluated, then delivery is complete but cost remains provisional. | PASS: test_whole_delivery_is_complete_while_the_parent_run_is_open, test_complete_delivery_keeps_a_provisional_cost_while_its_parent_is_open, and the no-op delivery of RealDeliveryTests |
| AC-05 — Given the same completion sent from two worktrees and again after relocation, when evaluated, then the registry returns the same event ID. | PASS: test_two_worktrees_and_the_archive_give_one_event. Own run: equal event ID before and after the real cleanup of the worktree |
| AC-06 — Given a crash before registration and a retained trusted finish, when evaluated, then reconciliation restores the missing event while missing proofs remain unresolved. | PASS: test_pass_restores_a_lost_event_and_lists_what_has_no_proof, test_second_finish_is_the_next_generation_after_both_cleanups, test_receipt_of_each_finish_is_proven_from_its_own_archive. Own run: three real finishes at one place with three real cleanups gave generations 1, 2 and 3 from the saved responses. A wrong archive alone gives `journal_changed` and no event |
| AC-07 — Given a crash after result storage before acknowledgement, when evaluated, then recovery reuses the saved result and a stale token cannot close a newer version. | PASS: test_saved_result_closes_the_version_at_expiry, test_kill_between_the_stored_result_and_its_acknowledgement. Own run: a token of version 1 is refused after version 2 appeared |
| AC-08 — Given a late defect followed later by proven reopening and closure, when evaluated, then the defect updates the old observation and the later closure creates a distinct generation. | PASS: test_defect_updates_the_event_and_a_reopening_permits_the_next_one. Own run with two real finishes: version 2 of generation 1, then generation 2 with another event ID. The guide gives the order and the steps for a late owner, and both worked as written |
| AC-09 — Given a full disk, unavailable channel or locked queue, when evaluated, then the delivery result is identical to the disabled case without waiting for the observer. | PASS: test_every_fault_of_the_owner_leaves_the_finish_and_the_files_as_they_are, test_held_lock_is_neither_taken_nor_waited_for, test_fault_during_the_save_changes_neither_the_output_nor_the_exit_code. Own run: held lock, no access and pipe as policy |
| AC-10 — Given a complete marker and a journal without a trusted response, when reconciling, then no event is leased and the gap remains visible. | PASS: test_marker_and_journal_without_a_response_are_visible_and_never_leased. Own run: exit code 1 with `finish_response_missing`, no event |
| AC-11 — Given a leased event and later publication evidence, when the old token is submitted, then the successor remains pending under the original event ID. | PASS: test_publication_during_a_lease_leaves_the_successor_pending. Own run: `stale_token`, version 2 pending under the same event ID |
| AC-12 — Given an acknowledged terminal event and a replay of its earlier provisional proof, when reconciled, then the terminal version remains done and no new review is queued. | PASS: test_earlier_proof_after_the_terminal_version_queues_nothing, test_replay_after_the_terminal_version_is_done_queues_nothing |
| AC-13 — Given a lost session and no archive, when swept twice past expiry, then one provisional triage item exists and no finish is emitted. Sequence one in a new epoch creates a distinct signal while replay in the same epoch does not. | PASS: test_lost_session_swept_twice_gives_one_interruption_and_no_finish, test_first_sequence_of_a_new_epoch_is_distinct_and_its_replay_is_not. Own run by command with the same result |
| AC-14 — Given an interrupted assignment later finalized, when the cursor is replayed, then one linked finish survives and prior expense IDs are unchanged. | PASS: test_later_closure_gives_one_link_and_leaves_the_expenses_alone, test_cost_report_stays_available_and_its_records_do_not_change. Own run: one link after two passes |
| AC-15 — Given a dropped final event and expired heartbeat, when swept twice without proof and twice after a valid finish appears, then the first sweeps record one interruption and zero finishes, the later sweeps recover one finish, and the signal gap and original expenses remain visible. | PASS: test_recovered_finish_is_linked_once_and_the_lost_signal_stays_visible. Own run: one interruption and no event, then one event and one link, and the gap stays |

### Off-limits
| Constraint | Status |
|---|---|
| No change to scripts/phase-finalize.py, the finalization journal, its response or any cleanup archive. No finalization is started, repeated or completed by the observer. | PASS: none of `phase-finalize.py`, `finalization_*.py` and `delivery_cleanup.py` is in the diff. The observer starts no process |
| No synthesized finish response, receipt, completion marker or closure result. A missing proof stays missing. | PASS: no writer of such a record in the four scripts. The relay saves only the bytes that it received |
| No import or call of the observer from delivery or finalization code, and no change to the results of the existing functions of scripts/delivery_closure.py. | PASS: a search finds the observer only in its own scripts, suites, `scripts/README.md` and the two workflow steps. All 26 definitions of `delivery_closure.py` of the base are unchanged by syntax tree |
| No access to the run log, its store or a loader dataset, and no expense, price or resource claim is created, copied or changed. | PASS: no import of a log or cost store. Paths in a log store are refused (test_log_store_is_never_read) |
| No active behavior without an explicit owner policy. No scheduler, daemon, service, hook, network access, live data, paid run, deployment or edit of installed copies. | PASS: the steps run only with the variable, the example policy is refused with `policy_disabled` in an own run, and no scheduler, hook, network code or installed copy is in the diff |
| No deletion of events, proofs, results or hints, and no automatic migration or repair of a damaged or unknown registry. | PASS: no code removes them. A damaged registry ended with exit code 3 and stayed as it was in an own run |
| No new check in the frozen validator inventory and no change to its baseline. Only the source guard digests forced by the changed dependency are refreshed. | PASS: no validator file or baseline is in the diff. Only the digest of `delivery_closure.py` and of the manifest changed in the source guard. The two digests in check-lint-instructions.py belong to the rule migration audit, which is no part of the inventory. The validator itself passed in the final run |
| No new stop line in a workflow and no change to the order of finalization or delivery stages. | PASS: the diff of the two workflows only adds lines. test_optional_step_adds_no_stop_and_keeps_its_place, test_order_of_steps_and_stages_is_unchanged |

### Check Findings
- Reviewed at 096b18c1, with the fix leaves T-06 and T-07. Own runs at this tip: check-lint-instructions.py MigrationEvidenceContract 5 tests on Python 3.13 and 3.12, and lint-instructions.py, all with exit code 0.
- Own runs at 6490dbad: check-retro-events.py 82, check-retro-sweep.py 63, check-retro-closure.py 165 and check-retro-observer.py 171 tests on Python 3.13 and 3.12, DeliveredDefinitionTest 5 and gen-docs.py --check, all with exit code 0. Outside the task records only check-lint-instructions.py changed after that, so these results still apply.
- 14 invariants, 15 criteria and 8 constraints pass. The first review at 40fa2969 had two failures, AC-06 and the invariant of the observer pass. Both were repaired in T-06 and confirmed by the same reproductions.
- AC-02, AC-12 and the recovery after an uncertain clock or an unsettled effect rest on the suites and were not repeated by an own scenario.
- The knowledge deltas render without a conflict. They give 196 Python and 22 shell files, 47 workflows and 104 rules, which equals the tree, and the row 0074 after 0073.
- Reported by the coordinator for the first part of the complete run at 44f17551, not repeated in this review: all commands passed except check-lint-instructions (finding 10, resolved by T-07), check-delivery-git (one failure of 19 by a foreign reference `refs/notes/ai` in its disposable repository, 19 OK when repeated) and the four suites that compare the file count 188 with 196. The architecture record names 188 Python files until the delta is applied, so these four fail before that.
- The final run passed, its last part on `7b21d8b5`: contract validator (1010 passed, 0 failed, 2 skipped), all cleanup, integration, finalization and delivery suites, instruction lint, context tiering, deployment, inventory and guard suites. The packet, capture, scoped verification and finalization record suites failed in one test each, which compares the file count in the architecture record. See `### Failed attempts`. `run-tests.sh` supports only Linux and was not run, its own suite passed. See `## Final Verification`.

verification: review task contract none — unavailable

## Code Review

### Findings
1. **important, resolved** — `scripts/retro_closure.py`, `_archived_journal`. A second finish of a reopened task could not be proven after both cleanups, because the archives of one journal name had to be equal.
   - Evidence: `e2e.py correction-first` and `late.py` with real finalizations and cleanups. The second and third finish are verified as generations 2 and 3 from their responses. `more.py` shows a delivery receipt with two archives. `two.py`: a wrong archive alone proves nothing, in both orders.
   - Expected and now so: the digest in the accepted finish chooses the journal. Different bytes of the same closure stay unresolved.
2. **important, resolved** — `scripts/retro_observer.py`, `Discovery`. A checkout that was listed through a symbolic link hid a finished task with exit code 0.
   - Evidence: `more.py`, part 3, and `attack.py`. A link, a link in a parent and other letter case give one row `checkout_not_physical` and exit code 1. Removed checkouts and similar legal names give no row.
   - Expected and now so: such a checkout is a visible gap in a pass, and an entry below it also in `check`.
3. **important, resolved** — `docs/FINALIZATION-EVENTS.md`, Corrections. The guide did not say that a reopening must be registered before the next finish, and gave no way out for a late owner.
   - Evidence: `late.py` follows the steps literally after two real finishes. Step 4 registers the reopening and generation 2, and step 5 leaves a complete pass.
   - Expected and now so: the order and the steps are in the guide.
4. **important, resolved** — `scripts/retro_observer.py`, `_is_misnamed`, found in the check of T-06. One path that could not be examined stopped the whole pass with exit code 3, registered nothing, and could show an entry as `verified` without a proof.
   - Evidence: `closed.py` and `paths.py`, no search permission, too long, loop, file in the path, link without access and removal. The other finish is registered in every case, and no row without a proof is `verified`. A closed, absent, locked or damaged registry still ends with 3.
   - Expected and now so: such a path is the gap of its own checkout or entry.
5. optional, resolved — `scripts/retro_observer.py`, entries in `closures`. An entry becomes unresolved when its task is finished again. The guide now says that it can be removed after its registration, and `late.py` confirms a complete pass after that.
6. optional, resolved — `knowledge-deltas.json`, row of `scripts/retro_observer.py`. It now names the look at the journals.
7. optional, resolved — `docs/FINALIZATION-EVENTS.md`, late reopening, step 2. The listing also contains the commit that moved the task back. The guide now gives a command that tells them apart, and it did so for the three commits of `late.py`.
8. optional, open — `scripts/retro_observer.py`, `_is_misnamed`. A checkout that is removed between the existence check and `os.path.realpath` is named `checkout_not_physical` in that pass.
   - Evidence: `paths.py` with a removal forced at this point. The next pass is clean, and the other finish is registered in both.
   - Expected: no row, as for any removed checkout.
9. optional, open — `knowledge-deltas.json`, entry `054-active`. The note says that all 6 subtasks are reviewed. With T-07 there are 7.
10. **important, resolved** — `scripts/check-lint-instructions.py`, `MigrationEvidenceContract`. The specification added ten rows to the rule migration audit, but the pinned digest and the filter that rebuilds the original audit were not updated, so the suite failed. The complete run found this, and the earlier reviews had not run the suite.
   - Evidence: `audit.py`. The ten rows are the whole difference to the audit at 95cdc4c7, and the filter leaves out exactly these. The older row of `workflows/finalization.md` stays, and the original keeps its digest 90f677a1. Each row names one present line and a true reason. Seven copies with an added, repeated, removed, edited or moved row fail.
   - Expected and now so: the test passes on the reviewed audit and refuses every other content.
11. optional, open — the same test. The new filter matches every row of the three new scripts and does not count them. After the file digest is set again, an added, edited or missing row of them passes this test. The older filter for `scripts/check-finalization-worktree.py` has the same form.
   - Evidence: `audit.py`, second part. A changed older row still fails there by the digest of the original.
   - Expected: also require that exactly ten rows are left out.

### Summary
0 critical, 0 important open, 3 optional open. Reviewed at 096b18c1. No finish was lost or applied twice with intact evidence, nothing was granted by observation alone, and the output of a finish was byte-identical in every run. Tokens appear only in the answer of `claim`, files have mode 0600 and directories 0700. The frozen tests of T-06 were only extended, and T-07 changed one pinned digest and one filter because the reviewed audit itself had changed. A second mount of one directory is not recognized, which the guide states. No mutation run was made in this review.

verification: review task review none — unavailable

## Issue List

The numbers are those of the findings in the code review. Important findings are approved by the orchestrator under the delegation of the owner, including the decision to continue after the failed invariant of the first review.

### Approved
1. Prove a second finish at the same place after cleanup
    Reason: approved, important. A retained finish must be registered, and the digest already decides which archive belongs to it.
2. Name a listed checkout whose path is not physical
    Reason: approved, important. A pass must not end as complete while a finish is hidden.
3. Say in the guide when a reopening must be registered
    Reason: approved, important. An owner who follows the guide can lose the proof of the second finish.
4. Keep a pass going when one path cannot be examined
    Reason: approved, important. Found in the check of the first fix and repaired in the same leaf.
5. Say in the guide that a registered entry in closures can be removed
    Reason: approved, raised to important together with issue 3, one sentence in the same guide section.
7. Tell the commits of a late reopening apart in the guide
    Reason: approved, optional. Repaired with issue 3 in the same guide section.
10. Accept the reviewed audit rows of the new scripts in the migration check
    Reason: approved, important. The complete run at the end found it: one test of check-lint-instructions.py failed, because its pinned audit digest was older than the ten new rows.

### Deferred
6. Name the journals of listed tasks in the pending architecture row
    Reason: withdrawn as a fix. The orchestrator corrected the pending shared records directly, no product file is involved.
8. Ignore a checkout that is removed during the look at its path
    Reason: deferred, optional. It is named as a gap in one pass at most, and the next pass is clean.
9. Name all subtasks in the pending active entry
    Reason: withdrawn as a fix. The orchestrator corrected the pending shared record directly.
11. Require exactly ten left-out rows in the migration check
    Reason: deferred, optional. The pinned digest already catches every change of the present audit.

## Fix-Tasks
fixes-created: complete
fixes-count: 2
Created: T-06-fix-reopened-finish-evidence, T-07-fix-reviewed-audit-record

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|-------|----------|--------|--------|--------|--------|----------|--------|
| #1 Prove a second finish at the same place after cleanup | important | pass | pass | pass | pass | shared | T-06-fix-reopened-finish-evidence |
| #2 Name a listed checkout whose path is not physical | important | pass | pass | pass | pass | shared | T-06-fix-reopened-finish-evidence |
| #3 Say in the guide when a reopening must be registered | important | pass | pass | pass | pass | shared | T-06-fix-reopened-finish-evidence |
| #4 Keep a pass going when one path cannot be examined | important | pass | pass | pass | pass | shared | T-06-fix-reopened-finish-evidence |
| #5 Say in the guide that a registered entry in closures can be removed | important | pass | pass | pass | pass | shared | T-06-fix-reopened-finish-evidence |
| #7 Tell the commits of a late reopening apart in the guide | optional | pass | pass | pass | pass | shared | T-06-fix-reopened-finish-evidence |
| #10 Accept the reviewed audit rows of the new scripts in the migration check | important | pass | pass | pass | pass | shared | T-07-fix-reviewed-audit-record |

Evidence: each issue changes at most one module, its suites and the guide, three files each and five together. The proof keeps its rule and only finds the right file. No stored format and no workflow changes.

## Improvement Proposals (T-01)

### Do Now
None

### Do Later
- P-1 Name two more limits in the module text: a closure that leaves out the move of the specification, the move of a task file or the finalization record, because only Git shows whether the file was tracked, and `repositories` of the finish, which copies the branch tips from the journal and is not compared with the development stack. Settled by the fifth repair.
- P-4 For the observer (T-04): keep the first accepted response of a finish. A repeated answer has the same finish revision but other bytes, so a different answer for the same revision is no second completion.

### Optional
- P-2 Let the test of the real deliveries also remove whole rows and change types, because it changes only single values and could not show the missing row. Settled by the fifth repair.
- P-3 Refuse an empty `after` for the finalization record in the delta, because its writer always adds the file. Settled by the fourth repair.
- P-5 Remove the separate comparison of unknown files in `_delta_values` or test it alone. Its mutant survives, and the lookup of the row that follows refuses such a file too. Settled by the sixth repair.
- P-6 Add a real delivery whose specification was archived before the finish. The branch for an unmoved specification in `_archive_rows` has no test. Settled by the sixth repair.
- P-7 Test the archive place for a specification outside `.ai/specs`. A mutant with a fixed directory survives in `_check_record_identity`.
- P-8 Accept empty `actions` only if the first repository of the journal has `checkout`, as `left_home` of the helper requires. An answer beside a journal of the main checkout is now accepted without its actions, which the limit in the module text does not name. The finish itself stays proven, and the existing acceptance takes this answer too.
- P-9 Shorten the suite: `test_missing_or_empty_value_is_refused_or_named` takes about 6 s and `test_every_value_is_compared_or_named` about 3 s of 34 s. Most of the rest is the setup of the real deliveries.

## Improvement Proposals (T-02)
### Do Now
- P-1 Detect a lost registry file also before the first stored result. Accepted for T-04.
### Do Later
- P-2 The observer pass takes its time as late as possible, takes a fresh time for each retry after busy, and reports an uncertain clock visibly. Accepted for T-04.
- P-3 Keep one reconciliation item for one contradiction that is seen from several checkouts. Accepted for T-04.
### Optional
- P-4 Add tests for the size limit of the registry and for a lost proof that only a reconciliation item names. Accepted for T-04.
- P-5 Correct the module text: a refusal by token, digest or reopening does not store an earlier time. Accepted for T-04.

## Improvement Proposals (T-03)

### Do Now
None

### Do Later
- The observer guide names what the sweep does not report, which is an attempt without expected phases, signals and watermark, and a stream without a watermark.

### Optional
- Let a stored review make its epoch and sequence known, so that a caller that lost retained signals still sees the gap.
- Remove the second blank line after test_cursors_of_other_results_are_kept in scripts/check-retro-sweep.py.

## Improvement Proposals (T-04)

### Do Now
- P-1 Add tests for the four surviving mutants: a policy that changes during claim, a managed hint that contradicts its record, a record of another checkout, and an unreadable record. Settled by the repair.

### Do Later
None

### Optional
- P-2 Verify a saved response on its own when the policy candidate that names the same response fails. The repaired pass does this for a stale state path: the policy entry stays unresolved and the response is verified in its own row.
- P-3 Name a file in hints or responses whose name does not end in .json. Settled by the repair.
- P-4 Refuse a deadline_seconds beyond the range of the sweep as policy_invalid. Settled by the repair.
- P-5 Narrow the design line that a saved response with a registered finish stays verified when its evidence is lost. Settled by the design text.
- P-6 Let Registry.proof compare the project ID too. Settled by the repair. The observer checks the project before a first registration.
- P-7 Correct the comment in _registration_order that no pass is known in which two proofs with equal facts reach the revision. A registered response whose journal was rewritten later, beside a response with the new revision, reaches it. The result does not change, because the first proof is already stored.
- P-8 Say in the design that the stored parent run and the places of the evidence come from the proof that is registered first. With equal facts that is the policy entry. Beside a richer hint an open parent run of the policy is only in the row of the policy, not in the stored version.
- P-9 The guide says that the owner puts corrections on the managed candidate if the finish has a delivery record. A correction on a standalone candidate beside it is reported as facts_incomparable, and a later closure then stays reopening_unproven.

## Improvement Proposals (T-05)

### Do Now
- P-1 Name `--effect` for `settle-effect` in the guide. Settled by the repair.
- P-2 Say in the guide that the file for `check --candidate` needs mode 0600. Settled by the repair.

### Do Later
None

### Optional
- P-3 Widen the guide sentence about lost output. Settled by the repair.
- P-4 Name the smaller check of the hint script in the guide. Settled by the repair, which also refuses a retention without a reference and a registry inside a Git repository.
- P-5 Test that a save without its relay ends by itself and holds no output. Settled by the repair.
- P-6 Make the modes of a save independent of the umask. Settled by the repair.
- P-7 Say in the guide that one finish can have two rows. Settled by the second repair.
- P-8 Name a listed checkout that cannot be read once. Settled by the second repair.
- P-9 Compare the digest of a source only with complete journals. If the bytes of one journal are copied over the journal of another task, the place is `journal_invalid`, but the row is missing and the pass can end with 0 as long as a source of the first task is there. It needs a manual change of the evidence and hides no complete journal.

## Improvement Proposals (T-06-fix-reopened-finish-evidence)

### Do Now
None

### Do Later
None

### Optional
- In `_is_misnamed` of `scripts/retro_observer.py`, return False for `FileNotFoundError` from `os.path.realpath`. A checkout that is removed between the existence check and this call is named `checkout_not_physical` in that one pass. The next pass is clean, and no other finish is affected.

## Improvement Proposals (T-07-fix-reviewed-audit-record)

### Do Now
None

### Do Later
None

### Optional
- In `test_migrated_sections_name_current_readers_and_evidence`, also require that exactly ten rows of the new scripts and the workflow are left out. The filter matches every row of the three scripts, so after the file digest is set again an added, edited or missing row of them passes this test. The older filter for `scripts/check-finalization-worktree.py` has the same form.

## Deferred
- Ignore a checkout that is removed during the look at its path — optional, no requirement or criterion depends on it. [source: issues]
- Require exactly ten left-out rows in the migration check — optional, no requirement or criterion depends on it. [source: issues]

## Final Verification
verification-record: {"observed_at": "2026-12-30T22:51:09Z", "source_tips": {".": "7b21d8b541380afef76c9de8de9f65c9305a8192"}, "provenance": "Independent task-wide reviewer for the contract and code. The orchestrator, who wrote no implementation or test, ran the commands once, and repeated four of them on the final tip.", "coverage": "The contract validator, check-delivery-git, lint-instructions, check-obligation-coverage and check-lint-instructions ran on 7b21d8b5, all other commands on 44f17551, which differs only in one check file and in records of this task. The complete change on macOS with Python 3.13.18, the four new suites also with Python 3.12. Only result lines of the combined output are kept as stdout. Not covered: Linux, Python 3.11, scripts/run-tests.sh, which supports only Linux, a power loss, live data, tests/golden-runs.py and the private hygiene patterns. Four more suites ended with one failed test each and are listed below under Failed attempts, not here.", "commands": [{"argv": ["python3", "-I", "-B", "scripts/check-retro-closure.py"], "exit_code": 0, "stdout": "Ran 165 tests in 34.890s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-closure.py"], "exit_code": 0, "stdout": "Ran 165 tests in 34.324s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-events.py"], "exit_code": 0, "stdout": "Ran 82 tests in 3.189s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-events.py"], "exit_code": 0, "stdout": "Ran 82 tests in 3.070s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-sweep.py"], "exit_code": 0, "stdout": "Ran 63 tests in 0.952s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-sweep.py"], "exit_code": 0, "stdout": "Ran 63 tests in 0.913s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-observer.py"], "exit_code": 0, "stdout": "Ran 171 tests in 47.888s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-retro-observer.py"], "exit_code": 0, "stdout": "Ran 171 tests in 50.661s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-phase-finalize.py"], "exit_code": 0, "stdout": "Ran 198 tests in 97.688s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-safety.py"], "exit_code": 0, "stdout": "Ran 30 tests in 27.806s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-workflow.py"], "exit_code": 0, "stdout": "Ran 103 tests in 108.342s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-worktree.py"], "exit_code": 0, "stdout": "Ran 67 tests in 270.216s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-closure.py"], "exit_code": 0, "stdout": "Ran 23 tests in 6.780s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-cleanup.py"], "exit_code": 0, "stdout": "Ran 60 tests in 213.321s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-integration.py"], "exit_code": 0, "stdout": "Ran 73 tests in 343.905s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-handoffs.py"], "exit_code": 0, "stdout": "Ran 71 tests in 141.714s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-state.py"], "exit_code": 0, "stdout": "Ran 66 tests in 45.999s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-workflows.py"], "exit_code": 0, "stdout": "Ran 21 tests in 1.046s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-workspace.py"], "exit_code": 0, "stdout": "Ran 91 tests in 310.396s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-knowledge.py"], "exit_code": 0, "stdout": "Ran 146 tests in 1.048s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-git.py"], "exit_code": 0, "stdout": "Ran 19 tests in 10.134s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-locks.py"], "exit_code": 0, "stdout": "Ran 73 tests in 157.374s\nOK (skipped=1)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-delivery-cost.py"], "exit_code": 0, "stdout": "Ran 391 tests in 74.992s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-rebuild.py"], "exit_code": 0, "stdout": "Ran 134 tests in 529.092s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-obligation-coverage.py"], "exit_code": 0, "stdout": "Ran 423 tests in 14.493s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/lint-instructions.py"], "exit_code": 0, "stdout": "info reserved-names-absent claude\ninfo reserved-names-absent codex", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-lint-instructions.py"], "exit_code": 0, "stdout": "Ran 133 tests in 141.072s\nOK (skipped=1)", "stderr": ""}, {"argv": ["bash", "scripts/measure-context.sh", "check", "--root", "."], "exit_code": 0, "stdout": "Instruction check: passed", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-tiering.py"], "exit_code": 0, "stdout": "Ran 291 tests in 91.445s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-gen-docs.py"], "exit_code": 0, "stdout": "Ran 16 tests in 6.376s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-run-tests.py"], "exit_code": 0, "stdout": "Ran 266 tests in 228.569s\nOK (skipped=88)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-deploy-skills.py"], "exit_code": 0, "stdout": "Ran 101 tests in 301.395s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-query.py"], "exit_code": 0, "stdout": "Ran 112 tests in 6.393s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-inventory-amendment.py"], "exit_code": 0, "stdout": "Ran 5 tests in 76.021s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-oracle.py"], "exit_code": 0, "stdout": "Ran 27 tests in 25.326s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard.py"], "exit_code": 0, "stdout": "Ran 6 tests in 0.164s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-production.py"], "exit_code": 0, "stdout": "Ran 2 tests in 0.006s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-regressions.py"], "exit_code": 0, "stdout": "Ran 24 tests in 0.122s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-allowlist-guard.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.093s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-external-source-guard.py"], "exit_code": 0, "stdout": "Ran 5 tests in 3.434s\nOK", "stderr": ""}, {"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "OK\n  Passed: 1010\n  Failed: 0\n  Skipped: 2", "stderr": ""}]}

### Failed attempts
- In the same run `check-capture-output.py` (187 tests), `check-context-pack.py` (128), `check-scoped-verification.py` (214) and `check-finalization-record.py` (78) returned 1. Each has exactly one failure: the architecture record names 188 Python files and the tree has 196.
- Cause: a specification worktree leaves shared records unchanged until Finalization, which applies the pending text of `knowledge-deltas.json`. No code of this task is involved.
- In the first part of the run, on `44f175518f8c203a579af4d690d684d94091d556`, `check-lint-instructions.py` returned 1 with one failure of 133 tests: its pinned digest of the rule migration audit was older than ten new audit rows. T-07 corrected the check. The complete suite passed on `7b21d8b541380afef76c9de8de9f65c9305a8192`.
- In the same part `check-delivery-git.py` returned 1 with one failure of 19 tests. A reference `refs/notes/ai` appeared in its disposable repository during the test. No code of this repository writes it, and a background tool of the host is the likely source. The complete suite passed when it was repeated on `7b21d8b541380afef76c9de8de9f65c9305a8192`.
- The contract validator and the four repeated commands ran on `7b21d8b541380afef76c9de8de9f65c9305a8192`, all others on `44f175518f8c203a579af4d690d684d94091d556`. Between them only `scripts/check-lint-instructions.py` and records of this task changed.
- The four failed tests were repeated in an exported copy of `386ab4f1c950a01b2a2653498cd60d2049a8f0ff` with exactly this pending text applied, and all four passed. The rest of these suites was not repeated.
- Required before the integrated branch is published after Finalization: the same four tests pass on the real tree.

## Spec Sync
sync: complete
synced_at: 2026-12-30T22:53:04+00:00
deltas: 1 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/completed/054-finalization-event-recovery.md

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"b3e4524fdc8ac0470ca89a700ba2c380b22f13754e3fc35590802512523b868b","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"81086331a1b1195ff2bff3f0984d449168bf0d43cef450c38a1272828347d763","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"3033e029e195b1614745e2fb6fedfaf5040e882c5cccb2a7b41e609026aef510","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"777fbaa46aff6b6d5e476698beaf65dfd47a3083726ea7c49af0b77e81217151","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"4b5cc2b3a13632bf6ca73eedfe7c9173e621ffff268a31e7205cf4a37ccf2aa8","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"b730036474e2270c022defc8f6e8c2d6bc1e36349ae3bfe58d29e8259c1bace8","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"dfb247e22811a02d70d803dd10d44cd5725ecbaf012dbf70c68778bd9737b9d0","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"3ee11471d09b9a9b149495a581f8806f9a3e36f062c97fb6fbc62657881b0179","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"4e8420c4cf5a3a451930e71413b01a818c72959b6781ec418c2d8cd19e3bd1e3","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"a83fac355c35618734fb2fcbc389d01b5bc02326bf9a0170f0f673c773a4c53f","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"dd3bbcb84f3e1d88bef3d6e6089c8fcdcd6cc2b0f4e08041de950c1bd01900f6","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"205d8898d5bc67c132fa58740d2c947b64d3af44d546c2bdaaef5c7273dc53f8","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"db437c1d688700d1da90ad3150faef89f1d0c85df07910a5e2cdd3b00bf89d9e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"0da242836035547ca54a18c3c62ffc772a56633bfffbcd57b1df7a6d7e63f2f8","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.2 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.3 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.4 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.5 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.6 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.7 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-07.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id 000978e0c07d46bcb4ea4813216db14d
grant: T-02.implementer.1 execution_id 42fd9ac6eb9d435e8e27749f9441e611
grant: T-03.implementer.1 execution_id 813265259d804890b9681b7d4e78d21c
grant: T-04.implementer.1 execution_id b83fbd9d1782487fb0b21d024bab5263
grant: T-05.implementer.1 execution_id b1be536c545c4f1189e489627e2657e2
grant: T-06.implementer.1 execution_id 8f2a93d074504050b53fa324b5f389ea
grant: T-07.implementer.1 execution_id 3c8d2fef0f094534919d48cdf51b64f1
