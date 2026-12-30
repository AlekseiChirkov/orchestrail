spec_path: .ai/specs/054-finalization-event-recovery.md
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
- Results of operations: `created`, `superseded`, `unchanged`, `reconciliation_required`, `leased`, `saved`, `acknowledged`, `settled`, `recovered`, and the refusals `busy`, `stale_token`, `not_pending`, `effects_outstanding`, `clock_uncertain`, `digest_mismatch`, `reopening_unproven`, `registry_damaged`, `unsupported_version`.
- `register(proof, now)`, `claim(event_id, version, now, lease_seconds)`, `save_result(event_id, version, token, data, now)`, `acknowledge(event_id, version, token, result_digest, now)`, `start_effect(event_id, version, token, effect_id, now)`, `settle_effect(event_id, effect_id, evidence_digest, now)`, `recover(now)`, `confirm_clock(now, expected_revision)`, `snapshot()`.

Sweep. `sweep_assignments(roster, signals, watermarks, closures, cursors, reviewed, now, deadline_seconds)`. A roster item has `project_id`, `task_id`, `heartbeat_at` or null, `started_at` or null, `closed`, the `assignment` record and its `attempts` with expected phases. Signals and watermarks are the records of the delivery cost report. The result has `reviews`, `cursors`, `gaps`, `conflicts` and `links`. A review has `key` (`project_id`, `result_id`, `attempt`, `revision`, `kind`), `state` (`provisional` or `interrupted-unconfirmed`), `signal_digest` and `observed_at`. A cursor is `{project_id, result_id, attempt, writer_epoch, last_sequence}`. A link is `{project_id, result_id, task_id, finish_revision}`.

Policy (`kind: observer_policy`). `policy_id`, `revision`, `enabled`, `project_id`, `registry`, `checkouts`, `tasks` (`task_id`, `aliases`, `result_ids`), `closures` (candidates), `roster` (path or null), `hints` (true or false), `retention` (`{confirmed, reference}`), `interval_seconds`, `lease_seconds` and `deadline_seconds`. A hint (`kind: finalization_hint`) has `mode`, `checkout`, `spec_path`, `task_path` or null, and `response_digest` or null.

What survives and who may repair it.

| State | After a crash or damage | Who repairs |
|---|---|---|
| Registry file | The old or the new complete revision. Damaged or unknown versions refuse every write. | Only the owner, by restoring a retained copy or starting an empty directory and running a pass |
| Proof and result files | Written before the registry names them. An unnamed file is harmless and is reused by an equal retry. | A pass can restore a proof from retained evidence. A lost result stays lost and is reported. |
| Lease and token | Stored with the expiry. An expired lease ends as done with a stored result, otherwise as pending. | `recover` in the next pass |
| Effect | Stays unsettled and holds the event. | The owner with evidence |
| Hint and saved response | A lost hint costs nothing when the policy lists the closure. A lost response leaves the finish unresolved. | Nobody creates a replacement |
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
- Interface event-registry — Registry(directory) offers register, claim, save_result, acknowledge, start_effect, settle_effect, recover, confirm_clock and snapshot, takes the current time as an argument, accepts any closure_proof version 1 record, and returns a status with event ID, generation and version or refuses without a write.
- Interface assignment-sweep — sweep_assignments(roster, signals, watermarks, closures, cursors, reviewed, now, deadline_seconds) is pure and returns new reviews with project-scoped keys, the next cursors, visible signal gaps, conflicts and links from closures to results.
- Interface observer-pass — one pass over an observer_policy version 1 file returns one row for each authorized closure with status verified, provisional or unresolved and its causes, the triage and gap rows and the pass coverage, and a hint is one finalization_hint version 1 file in the hints directory.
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
T-01 | Closure verification | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: planned
  target_files: scripts/retro_closure.py, scripts/check-retro-closure.py
  blocker: none
  notes: difficulty 4 of 5. Trust decision over several existing record formats and relocated evidence. An error would accept a false finish.

T-02 | Event registry and leases | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: planned
  target_files: scripts/retro_events.py, scripts/check-retro-events.py
  blocker: none
  notes: difficulty 4 of 5. Concurrent writers, crash points, tokens and expiry in one durable format. Existing lock and publication helpers reduce the risk.

T-03 | Assignment sweep | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: planned
  target_files: scripts/delivery_closure.py, scripts/check-retro-sweep.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: difficulty 3 of 5. A pure function with exact keys. The delicate parts are epochs, gaps and the digests pinned for the changed module.

T-04 | Observer reconciliation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: planned
  target_files: scripts/retro_events.py, scripts/check-retro-observer.py
  blocker: none
  notes: difficulty 5 of 5. Joins three interfaces, owns most integration criteria and must stay correct after every interruption.

T-05 | Optional hints and guide | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: planned
  target_files: scripts/retro_hint.py, scripts/check-retro-observer.py, workflows/finalization.md, workflows/deliver-spec.md, docs/FINALIZATION-EVENTS.md, docs/README.md, docs/reference/manifest.json, docs/reference/commands.md, scripts/README.md, scripts/test-set.json, scripts/check-run-tests.py
  blocker: none
  notes: difficulty 3 of 5. Small code, but it touches the critical path of two workflows and all shared registration files.

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"b3e4524fdc8ac0470ca89a700ba2c380b22f13754e3fc35590802512523b868b","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"81086331a1b1195ff2bff3f0984d449168bf0d43cef450c38a1272828347d763","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"3033e029e195b1614745e2fb6fedfaf5040e882c5cccb2a7b41e609026aef510","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"777fbaa46aff6b6d5e476698beaf65dfd47a3083726ea7c49af0b77e81217151","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"4b5cc2b3a13632bf6ca73eedfe7c9173e621ffff268a31e7205cf4a37ccf2aa8","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"b730036474e2270c022defc8f6e8c2d6bc1e36349ae3bfe58d29e8259c1bace8","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"dfb247e22811a02d70d803dd10d44cd5725ecbaf012dbf70c68778bd9737b9d0","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"3ee11471d09b9a9b149495a581f8806f9a3e36f062c97fb6fbc62657881b0179","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"fc4d27d0dedb28764c9609384253a2594a10c9779e853b75fbcb5db627365cce","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"a83fac355c35618734fb2fcbc389d01b5bc02326bf9a0170f0f673c773a4c53f","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}
