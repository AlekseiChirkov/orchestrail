spec_path: .ai/specs/completed/053-verified-resume-and-reuse.md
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
- What does the present code already guarantee → REQ-02 is met by `reuse_receipt` in `scripts/scoped_verification_engine.py`. REQ-04 is met there for damaged and conflicting receipts. REQ-05 is met for a pending provider request and REQ-06 for read-back, both in `scripts/delivery_controller.py`. REQ-07 is met for repair slots by `slots` in `scripts/repair-episode.py`. REQ-11 is met for checkpoints. These parts get characterization tests. (source: code reading and focused runs on 2026-12-30)
- Which gaps are demonstrated → after five confirmed nonapplications in five resumed sessions the controller handed out five requests without any new permission, and its limit of three attempts holds only inside one session. A receipt is reused although an ignored file changed. An interrupted check leaves no trace of its launch. (source: probe with a disposable repository, `scripts/check-scoped-verification.py` tests for ignored files and interruption)
- Which parts are missing or only prose → REQ-09, REQ-10, REQ-13 and REQ-14 have no code. REQ-01, REQ-03, REQ-08 and REQ-12 are partly met. (source: `rules/contract-verification.md`, `rules/contract-checkpoint-manual.md`, `scripts/runtime-qualification.py`)
- Which predecessor interfaces are used → only the finished `coverage` record of 051, as optional plain input of the resume projection: `schema_version`, `kind`, `project_id`, `task_id`, `check`, `action`, `decision`, `missing`, `stale`, `conflicting`, `pending`, `gaps`, `scopes`, `input_digest` and `record_digest`. `validate_coverage(record)` of `scripts/obligation_coverage.py` checks it and raises `ValueError`. The projection loads that module only when such a record is supplied. (source: `scripts/obligation_coverage.py`, `docs/OBLIGATION-COVERAGE.md`)
- What did the comparison with the merged 051 give → base 8c4e8ba8 on 2026-12-30. Compared were the function names, the fields of the finished record and of its rows, the reason codes and the exit codes with `scripts/obligation_coverage.py`, `scripts/measure-context.py` and `docs/OBLIGATION-COVERAGE.md`. All names of this plan exist, and the exit codes 0 to 3 are as planned. Four points were missing here and are now in the design: `gaps` rows name no obligation, a `complete` decision can still have `pending` items, exit code 1 prints a usable record while 2 and 3 print none, and a record of an earlier form is refused by the validator. Decision record 0072 is accepted. The one difference in the specification of this task is the link to 051. The controller, state, session and helper files that this task changes or calls are the same as before the merge.
- What does 054 change for this task → it runs in parallel. Its sweep changes `scripts/delivery_closure.py`, `source_guard_exceptions.json` and `source_guard.py`. Its closure proof compares `terminal_report` with a new `report()` and reads `receipts`. Its suite `scripts/check-retro-closure.py` requires that each top-level field that a delivery writer names occurs in a real delivery or is classified there. `recovery_operations` is such a field. The specification that integrates second classifies it by the steps above `UNCOMPARED` in that suite. The event registry of 054 is `scripts/retro_events.py`, and this task does not use it. (source: reviewed leaves of 054 on 2026-12-30)
- What identifies a provider request → options: (a) stage, action, repository, number, source branch, head and target branch, (b) the present provider key, which also contains target tip and tree. The controller itself treats a new plan on a later base as the same request, so (b) would start a new count and lose the permission check after every move of the base. Option (a). (source: `replace_plan` in `scripts/delivery_controller.py`)
- May a publication intent have no number → yes, for push and create only. The first form of the operation ID left out the source branch, so two creations with one head and base would have been one operation. The branch is now part of it. This changes no ordinary record, because the ID exists only in recovery records and none has been written yet. (source: design of 060, coordinator message)
- How often can a submit grant be used → options: (a) for one attempt, because a replacement is a distinct authorized attempt, (b) until it ends, which would allow repeated attempts with one permission. Option (a). (source: specification Data Model)
- Which later modules depend on these shapes → 060 on the decision, record, grant, recovery part, controller signatures and attempt limit, and 061 on the runtime pin and its measurement. 056 uses no interface. Consumers have to take the shapes from this section. (source: designs of 056, 060 and 061 on 2026-12-30)
- How does the runtime pin relate to the task pin of 051 → they stay separate. The task pin covers reading sources by digest. The runtime pin covers loaded helper, rules, profile, tools and harness. The projection reports both. (source: specification Residual risk controls, 051 Solution Design)
- Which file counts are valid → the shared inventory names 182 Python files, and the tree has 182. This task adds 12 top-level Python files under `scripts/` and no rule, which gives 194. This number is provisional and is recalculated at integration, because 054 and other specifications also add files. Then the text before the change is compared again. The last leaf returns the architecture rows. (source: `.ai/memory/architecture.md`, file list on 2026-12-30)
- Which digests change → the entries for `scripts/delivery_controller.py`, `scripts/delivery_state.py`, `scripts/delivery-session.py` and `workflows/spec-run.md` in the source-guard files, and `scripts/delivery_state.py` also in the inventory amendment with its oracle. 054 changes digests in the same two source-guard files. Values are therefore recalculated on the tree at the moment of the refresh and never copied from this plan or another worktree. (source: search in `tests/fixtures/validator-runtime/` on 2026-12-30)
- When do heavy checks run → once after all leaves. Leaves use their quick suite and report the others as not run. (source: user)
- What is a replacement of a lost worker → a new checkpoint attempt after the existing reconciliation. The private journal stores the intent and links the predecessor, and the checkpoint journal keeps its closed format. (source: `scripts/controller-step.py`, specification Data Model)
- How is the comparison with 058 done → 058 does not exist yet. This task compares enabled and disabled fixture runs itself. The economic comparison belongs to 058. (source: specification Continuous improvement boundary, build prerequisites 050 and 051)
- How is the reserved cost reference filled → from the caller, or null with a reason. Cost never influences reuse or a retry. An exhausted reservation stops only research. (source: specification Data Model and boundary)
- Where are recovery records stored → options: (a) provider records in the delivery record, check and worker records in a private journal, which gives one atomic write with the pending effect, (b) one new store for all, which needs a transaction over two stores, (c) all in the task directory, which changes check inputs. Option (a), recommended option applied under the owner's delegation.
- How is a permission proven → options: (a) a grant record supplied by the caller with an authority reference and digest, simple but silent about who wrote it, (b) a signed envelope, stronger but a new key procedure, (c) a plain flag, which proves nothing. Option (a), recommended option applied under the owner's delegation. The guidance states the limit. Live use needs the trusted host of a later specification.
- Does the durable attempt limit replace the present one → options: (a) only for operations with recovery records, (b) for all deliveries, which changes running deliveries. Option (a), recommended option applied under the owner's delegation. The present reset with each session is reported as a finding for the owner.
- Is the verification helper changed → options: (a) a wrapper that binds a receipt to an extended snapshot, (b) new input fields in the helper, which invalidates every saved receipt. Option (a), recommended option applied under the owner's delegation. The helper stays the only authority for reuse.
- How is the path switched on → options: (a) the environment value `ORCHESTRAIL_VERIFIED_RECOVERY=on` like the present checkpoint switch, (b) a new flag of `/spec-run`, which changes the parsed command line. Option (a), recommended option applied under the owner's delegation. The default is off.
- Does the manual guard depend on the switch → options: (a) no, because it only forbids an ambiguous repeated action, (b) yes, which leaves the manual route without the guard that REQ-08 asks for. Option (a), recommended option applied under the owner's delegation. It allows nothing new.
- Can a call without the new part pass the guard → no. After a recovery record exists for a request, an ordinary submission of the same request is refused. Read-back stays possible. This keeps unresolved effects pending after rollback. (source: specification D-01)
- When are the new suites registered → options: (a) all in the last leaf, so parallel leaves share no file, (b) each in its own leaf, which orders all leaves. Option (a), recommended option applied under the owner's delegation. Until then the completeness check of the test runner names the new suites.

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. The present sources keep their formats and their authority. Four small modules add what they lack, and the delivery controller stays the only path for provider requests. All names below are exact. Each record refuses unknown fields and other schema versions, and digests are lowercase SHA-256 of canonical JSON without a prefix.

**Recovery record.** `recovery_operation`, schema version 1, has `schema_version`, `kind`, `revision`, `identity`, `operation`, `state`, `grant`, `expected_effect`, `observed_effect`, `snapshot`, `policy_generation`, `artifact`, `obligations`, `repair_budget`, `review`, `pin`, `lineage`, `cost_reference`, `evidence`, `reason`, `measurements`, `prepared_at` and `updated_at`.

- Observation: `{value, reason}`, where exactly one of the two is null. It is used for every fact that can be unknown.
- `identity`: `project_id`, `task_id`, `assignment_id`, `role`, `attempt_id` and `operation_id`. The operation key is the digest of its canonical JSON.
- `operation`: `type` (worker, check or provider), `target`, `payload_digest` and `external_reference` as an observation.
- `state`: prepared, uncertain, applied or verified-unapplied. `lineage` holds the key of the predecessor or null.
- `grant`: null, or `grant_id`, `expires_at` and `authority` of the grant that allowed this attempt. The value of `grant_id` is stored as supplied, so a caller with a secret permit supplies its digest.
- `expected_effect` and `observed_effect`: observations with the digest of the described effect. `policy_generation`: observation of a positive integer.
- `snapshot`: observations for `inputs`, `dependencies`, `requirements`, `policy`, `command`, `environment` and `runtime`. The value of `runtime` is the pin digest and is present only when the measured state is unchanged.
- `artifact`: observation of the last verified intermediate reference with `reference` and `digest`. `obligations`: open obligation IDs with their role.
- `repair_budget`: observation of `local` and `escalated`, each with `used` and `limit`. `review`: observation of the review reference. `pin`: observation of `digest` and `release`.
- `cost_reference`: observation of `reference`, decimal `amount`, `unit` and `basis`. `measurements`: observations for coverage and duration and a list of disjoint expense references.
- `evidence`: null or `source`, `reference`, `digest`, `authoritative`, `target`, `payload_digest`, `external_reference` and `observed_at`.

**Provider identity.** `role` is `provider` and `assignment_id` is the key of the delivery record. `operation_id` is the digest of `stage`, `action`, `repository`, `number`, `branch`, `head` and `target` of the publication intent. It leaves out target tip and tree, because a new plan on a later base is still the same request. `attempt_id` is `<operation_id>.<ordinal>`, counted from 1. `payload_digest` is the present provider key of the complete intent and links the record with its pending effect. `target` is `<repository>#<number>:<target branch>`, or `<repository>@<branch>:<target branch>` without a number. `external_reference` is `<action>:<target>:<head>` with this text. `request_identity(intent)` of the controller returns `operation_id`, `target` and `external_reference` and is the only place that forms them.

**Intents without a number.** `request_identity`, `authorize_attempt` and `recovery_attempts` accept the ten present fields of a publication intent with the action `retarget`, `merge`, `push` or `create` and any stage of a delivery.

- `number` is null exactly for push and create, and a positive integer for retarget and merge. Every other combination, a missing or further field and an unknown action raise `ValueError`.
- A push names the pushed branch as `branch` and `target`. A creation names the source branch as `branch` and the base as `target`. The branch keeps two requests with the same head apart, and the action keeps push and creation apart.
- A null number takes part in the digest as JSON null and is never filled in later. The number of a created pull request is stored only as `<repository>#<number>` in `evidence.reference` of the applied record. Intent, identity, target and external reference stay equal, so `recovery_attempts` finds the creation with its original intent. A later retarget or merge has the number, another action and its own operation.
- A submit or read-back grant for such a request names the form without a number, also after the number is known.
- The ordinary actions still form only retarget and merge. `confirm_unapplied` and `reconcile_publication` refuse the two other actions. A later module saves and settles them with `prepare`, `transition` and `provider_pending(..., recovery=...)`.

**Grant.** `recovery_grant`, schema version 1, has `schema_version`, `kind`, `grant_id`, `operation` (submit or read-back), `project_id`, `target`, `policy_generation`, `issued_at`, `expires_at`, `revoked` and `authority` with `reference` and `digest`. It counts while `issued_at ≤ now < expires_at`. A submit grant allows one attempt: its ID is refused for every later attempt in this delivery, also of another request. A read-back grant can be used again until it ends.

**Decision.** `decide(request)` is pure. `recovery_request`, schema version 1, has these fields after `schema_version` and `kind`:

| Field | Content |
|---|---|
| `project_id`, `operation` | Project and operation of the action that is judged |
| `record` | Latest attempt of this operation, or null before the first one |
| `used_grant_ids` | IDs of the submit grants of all earlier attempts in this delivery, also of other requests |
| `snapshot`, `policy_generation` | Current values in the shape of the record |
| `runtime` | Result of `measure`, or null, which counts as unknown |
| `receipt` | Null or `reference`, `digest` and `state` (usable, damaged, conflicting or refused), for a check only |
| `grants` | `submit` and `read_back`, each a grant or null |
| `counters` | `launches`, `input_changes` and `attempts` |
| `purpose`, `remaining_reservation` | ordinary, research or protective, and an observation of a decimal amount |
| `new_risk`, `now` | Boolean and UTC time |

The result `recovery_decision`, schema version 1, has `schema_version`, `kind`, `decision` (reuse, rerun or stop), `reason`, `next_action`, `reference`, `operation_key` (null before the first attempt), `submission_allowed`, `read_back_allowed` and `review_scope` (full or helper). The first matching row counts.

| Row | Condition | Decision and reason | `next_action` |
|---|---|---|---|
| D1 | Provider or worker record is prepared or uncertain | stop, `effect_unknown` | `read_back` with a valid read-back grant or for a worker, otherwise `obtain_read_back_grant` |
| D2 | Check may have started and has no usable evidence | stop, `launch_uncertain` | `record_blocker` |
| D3 | Runtime is changed or unknown | stop, `runtime_changed` or `runtime_unknown` | `restore_runtime` |
| D4 | Provider or worker record is applied | reuse, `effect_applied` | `continue` |
| D5 | Research with unknown or no remaining reservation | stop, `reservation_unknown` or `reservation_exhausted` | `owner_decision` |
| D6 | Submit grant for a provider operation, or for any research, is not valid | stop, `grant_missing`, `grant_not_started`, `grant_expired`, `grant_revoked`, `grant_mismatch` or `grant_used` | `obtain_submit_grant` |
| D7 | Three attempts are recorded for a provider operation | stop, `attempt_limit` | `owner_decision` |
| D8 | Provider or worker operation without a record, or verified-unapplied | rerun, `first_attempt` or `retry_authorized` | `submit` |
| D9 | Second input change of a check in this review | stop, `inputs_changed_again` | `record_blocker` |
| D10 | Check with a usable receipt, equal known snapshot, equal policy generation and no new risk | reuse, `receipt_current` | `continue` |
| D11 | Two launches are recorded for a check | stop, `launch_limit` | `record_blocker` |
| D12 | Any other check | rerun, `receipt_missing`, `receipt_damaged`, `receipt_conflicting`, `receipt_refused`, `snapshot_changed`, `snapshot_unknown` or `new_risk` | `run_check` |

- The table decides for workers: D6 and D7 apply to provider operations, D6 also to any research. A worker that provably had no effect may be started again without a grant and without a limit of this table. Its number of attempts stays with the existing limits of the workflow, the repair slots included. This settles step 8 of the first leaf, which names both conditions for workers as well.
- Evidence must be observed strictly after the last saved step. Callers therefore save times with a fraction of a second and read back only after the uncertain step is saved.
- D2 also covers a check whose counter names a launch while record and receipt are both absent. Such a launch left nothing, so it may have started. The first tests expected a rerun there and are corrected, because they contradicted this row and the rule that an uncertain prior execution blocks.
- The state of a record and its observed effect must agree: null with a reason while the record is prepared, uncertain or verified-unapplied, and the digest of the saved evidence when it is applied.
- D3 compares the runtime with the original pin of the running operation and always stops. A receipt that was made under another pin has another `runtime` value in its snapshot. That is a changed snapshot and leads to a fresh check in row D12.
- `submission_allowed` is true only in row D8. `read_back_allowed` is true only for a provider record that is prepared or uncertain with a valid read-back grant. It does not depend on runtime or submit grant.
- Every stop returns the operation key when a record exists. `rerun` for a provider operation means that one new attempt may be prepared.
- Other functions: `validate_record(record)`, `operation_key(identity)`, `prepare(fields)`, `transition(record, expected_revision, state, evidence, now)` and `map_reference(records, external_reference)`. An invalid argument raises `ValueError` and changes nothing. An unknown version raises it with `unsupported-version`, a wrong revision with `revision-conflict`, and no unique match with `reference-ambiguous` or `reference-missing`.

**Record details for callers.**

- `prepare(fields)` takes exactly `identity`, `operation`, `grant`, `expected_effect`, `snapshot`, `policy_generation`, `artifact`, `obligations`, `repair_budget`, `review`, `pin`, `lineage`, `cost_reference`, `reason`, `measurements` and `prepared_at`. The module sets `schema_version`, `kind`, `revision`, `state`, `observed_effect`, `evidence` and `updated_at` and refuses them as input.
- `measurements` is `coverage` (observation of a text), `duration` (observation of a count) and `expense_references` (list of texts without repeats). A row of `obligations` is `obligation_id` and `role`, without repeats. `reason` is null or text. All values of `snapshot` and both effects are digests. Times end in `Z` and may have a fraction.
- Canonical JSON has sorted keys and no spaces and keeps non-ASCII text, as in `scripts/obligation_coverage.py`. `record_digest` of `scripts/delivery_state.py` escapes such text and gives another digest. Recovery digests never use it.
- A provider operation needs a known `external_reference` in record and request. For a worker or check it may be unknown. `evidence.external_reference` is an observation as well, and only its value is compared.
- State, evidence and observed effect are checked together wherever a record is accepted. An open record has null evidence and a null effect. A settled one needs authoritative evidence that matches. An applied record has the digest of this evidence as its observed effect, and a verified-unapplied one has null with a reason. `transition` sets these values.
- An equal repeat of `transition` names the revision before the saved one, with the same state and evidence. Other content there is `revision-conflict`.
- `decide` raises `ValueError` for facts that contradict each other: recorded attempts without a record for a provider or worker, a provider record with `attempts` 0, a record with another project, type or target, and for a provider another external reference. Another payload digest is allowed, because a new plan keeps the request.
- `decide` also refuses a runtime measurement whose rows lack the documented fields, a component ID, a known state or a known reason, and an unchanged measurement with a difference, without a pin digest or with a component in another state. The values of `resolved`, `digest`, `version`, `pinned` and `effective` are neither checked nor used there.
- The caller supplies a receipt that is not usable with its state and never leaves it out. A counted launch without a record and without any receipt is `launch_uncertain` and stops the check.
- For a provider or worker the measurement must also name the pin of the saved record. Another pin is `runtime_changed`, a record without a pin is `runtime_unknown`. The grant of the saved attempt counts as used also when `used_grant_ids` omits it.
- `map_reference` counts every record it is given. Attempts of one request share the external reference, so the caller passes only the open candidates.
- The caller supplies only the receipt of the launch that the record describes. The request cannot show this link, and an older usable receipt beside an open record would count as its evidence. A usable receipt beside a verified-unapplied check record counts as `receipt_missing`.

**Runtime.** `scripts/recovery_runtime.py`

- `create_pin(components, *, release, now, probe)` returns `runtime_pin`, schema version 1, with `schema_version`, `kind`, `release`, `created_at` and `components`. The pin digest covers the whole record and is its only identity. `release` is free nonempty text and is not checked against the files.
- `components` for creation have `component_id`, `kind` and an absolute `location`. The finished ones also have `resolved`, `digest` and `version`, each an observation. Every kind of helper, rules, profile, tool and harness is present at least once. `resolved` and `digest` need a value except for a harness, and `version` needs a value for tool and harness. Otherwise no pin is created.
- `measure(pin, probe, loaded)` returns `runtime_measurement`, schema version 1, with `schema_version`, `kind`, `state`, `reason`, `pin_digest`, `release`, `components` and `differences`. It writes nothing and reads no clock. A row of `components` has `component_id`, `state`, `resolved`, `digest` and `version`. A difference has `component_id`, `reason`, `pinned` and `effective`.
- `probe(component)` returns an observation of the version text. `probe_version` is the default for callers and runs the resolved program with `--version` and a limit of 10 seconds.
- `loaded` maps the ID of each helper component to an observation of the path that the measuring process really loaded. It has no default. A program that measures for another process supplies what that process reported.

| Finding | State | Reason in `differences` |
|---|---|---|
| Other resolved target | changed | `target_moved` |
| Helper loaded from another path | changed | `loaded_elsewhere` |
| Other bytes | changed | `bytes_changed` |
| Other version text | changed | `version_changed` |
| Pinned file proven absent | changed | `target_missing` |
| File not readable, or link that leaves a directory | unknown | `unreadable` |
| No answer of the probe, or no entry in `loaded` | unknown | `unmeasured` |
| `pin` is null | unknown | None. `reason` is `pin_missing`, `pin_digest` and `release` are null. |

One changed component makes the state changed, also beside unknown ones. Otherwise one unknown component makes it unknown. Only `unchanged` allows reuse or a submission. An invalid pin raises `ValueError`, an unknown version with `unsupported-version`.

**Runtime details for callers.**

- Import `create_pin`, `measure` and `probe_version` from `scripts/recovery_runtime.py`. It needs `recovery_decision.py`, `codegraph_scope.py` and `atomic_filesystem.py` on the same import path.
- `loaded` holds the resolved path, for example `os.path.realpath(__file__)`, taken in the process that loaded the helper. It is compared as text with the pinned `resolved`. A path through a link or with `..` is `loaded_elsewhere`. For another process pass what that process reported. If it reported nothing, leave the entry out or give a null value with a reason, never the pinned path.
- `loaded` is an object also for a null pin. An entry that names no pinned helper, or a relative path, raises `ValueError`.
- The pin is sorted by component ID. Save it as returned. The same rows in another order are valid but have another digest.
- Only tool and harness have a version. A pin with a version for another kind is invalid. In a measurement the version of the other kinds is null with a reason, which is no difference.
- `pinned` and `effective` hold a plain path, digest or version, or null. Differences are sorted by component and then in this order:

| Reason | `pinned` → `effective` | Meaning |
|---|---|---|
| `target_moved` | path → path | The location resolves to another target, also with equal bytes. `pinned` is null when a harness without a file now has one. |
| `loaded_elsewhere` | pinned path → loaded path | The process did not load the pinned target. A helper that moved and was loaded from its new place has both reasons. |
| `bytes_changed` | digest → digest | Other bytes, or in a directory another path, type or link text |
| `version_changed` | version → version | The program at the present target answers with another text |
| `target_missing` | path → null | Location, link target or parent directory is proven absent |
| `unreadable` | digest or null → null | No permission, link loop, pipe, file above 1 GiB, a link in a directory that has no target or whose path touches a place other than the directory, a place below it or its own parents, a chain of links that the system refuses, or a change during the reading. `effective` has a digest only when the pin has none for a known target. |
| `unmeasured` | version or path → null | The probe gave no version, the program was exchanged after the probe, or `loaded` has no path |

- `reason` of a measurement is null except for `pin_missing`. For a null pin `components` and `differences` are empty and no probe runs.
- A directory counts by relative paths, types, bytes and link texts, added empty directories included. File mode and time do not count.
- A harness that was proven absent when pinned is measured by its version alone and can be `unchanged`. One that could not be read when pinned never is.
- `probe(component)` gets a copy with `component_id`, `kind`, `location` and the present `resolved`. It returns `{value, reason}` with one line of text or a null value. Any other answer raises `ValueError`, and an exception of the probe is passed on to the caller.
- `probe_version(component, *, limit=10)` uses the whole standard output as one line. A failure, a time limit, no output or unclear output is a null value. The program gets no input and inherits environment and working directory. `limit` is a number from 0 to 86,400, and anything else raises `ValueError` before the start. An answer above 64 KiB is a null value. `probe_version` starts no program while the SIGCHLD setting of the process is not the default (own handler, ignored, or set outside Python). The setting is seen only if it was made with `signal` or before Python started. C code can change it later without a sign; if the exit code is then lost, the version is still null. The version is null with its own reason, so `measure` reports the component as unmeasured and `create_pin` refuses. In every other caller the process group of the program is stopped after the probe. If a thread collects the program during the probe, the exit code is lost and the version is null; children of the program may stay. If this happens between the last check and the signal, the signal can reach a number that is free or used again. If the system refuses the signal, a program that had already ended keeps its version. One that still runs gets 0.1 seconds to end; its version is null and it may stay. After its own signal, or if the program had already ended, the probe waits at most 5 seconds to reap the program. A child that made its own group or session may stay.
- `create_pin` raises `ValueError` when a required target, digest or version is missing. `measure` raises it only for an invalid argument or probe answer, never for the state of a file. A read-back must not depend on this call.
- Limits: a digest shows equal bytes and not their author. A file with exactly the hashed listing of a directory has the digest of that directory. Each component is measured at its own moment, so measure directly before the decision. A program that is exchanged only during its probe and then restored is not seen. `loaded` is a statement of the caller. Files are read into memory one at a time.

**Recovery part.** The optional object `recovery` in the session actions `begin-publication`, `confirm-unapplied`, `reconcile-publication` and `recover` is `recovery_part`, schema version 1. After `schema_version` and `kind` it has `project_id`, `task_id`, `policy_generation`, `pin` (a `runtime_pin` or null), `grant` (one grant or null), `purpose`, `remaining_reservation`, `snapshot`, `artifact`, `obligations`, `repair_budget`, `review`, `cost_reference` and `measurements`. A submission needs a submit grant there, and the three other actions a read-back grant. Without the part these three actions still settle a saved recovery record under the present session authority. The caller cannot supply identity, attempt, runtime state, evidence or time. The controller sets them.

**Controller.** These signatures are fixed for later modules, and every new argument is null by default:

- `begin_publication(observed, target_tip, policy, recovery=None)`. With the part the answer has the present `action`, `intent`, `argv` and `github` and also `operation_key` and `attempt`. The part changes no present check and runs after all of them.
- `confirm_unapplied(intent, observed, target_tip, provider_outcome, *, retry_after=0, recovery=None)` and `reconcile_publication(observed, live_tip, *, recovery=None)` keep their answers.
- `reconcile_recovered(observed, live_tip, *, outcome=None, retry_after=0, recovery=None)` passes the part on.
- New: `request_identity(intent)` forms the provider identity, `authorize_attempt(intent, recovery)` returns the decision without a write, and `recovery_attempts(intent)` returns the saved attempts of one request in order.
- `provider_pending(..., recovery=None)` and `accept(..., recovery=None)` of the lease take finished recovery records and save them in the same write.
- A refused submission raises `RecoveryStop`, a `Blocked` with `decision`. The session answers `ok: false` with `error`, the reason as `code` and the decision as `recovery`.
- `publication_command` keeps its signature. It refuses the preview for a request with a recovery record that is not applied, because a printed command would pass the guard.

**Attempts.** The limit is three for each `operation_id` in one delivery. Every saved record counts, also one that was only prepared, whose request was refused before it was sent, or that belongs to an earlier plan of the same request. The present limit in memory stays and is checked as before. A higher limit is not a setting.

**Storage.** Provider records are kept in `recovery_operations` of the delivery record, an object from operation key to the latest revision. It is absent until the first part is used. Worker and check records are immutable revisions under `<git common directory>/orchestrail-recovery/`. Neither place is a check input. Recovery facts never enter `intent`, `receipts`, `recovered_errors` or `terminal_report`, because closure proofs compare these exactly.

**Additional fields of later modules.** A delivery record accepts a further top-level field.

| Reader or writer | Behavior |
|---|---|
| `load_record`, `Lease.read`, `Lease.write` and every stage change | Ignore the field and keep it |
| `record_digest` | Covers the field. A change of it makes an earlier owner authorization or abandonment confirmation invalid. |
| `is_unresolved`, overlap checks, blockers and `recovery_report` | See only `intent` and `pending_provider_effects`. An open effect that is saved only in a further field excludes nothing. |
| Action `status` | Returns the field, except when its name starts with `testing_` |
| `report`, finalization evidence and the closure proof | Do not read the field |
| Abandoned record | Accepts no write at all |

No reader refuses the field. The whole record is limited to 4 MiB. A later module uses its own name, never `recovery_operations`, never a name with `testing_`, and stores no secret.

**Controller as built.** `request_identity` alone forms the provider identity, `prepare_attempt` alone builds the next record, and `settled_attempt` alone settles one. `Lease.merge_recovery` puts finished records into the write that sets or clears the pending effect. It accepts only the first or next revision for a pending payload, open while the effect is pending and settled when it is cleared. `begin_publication` writes prepared, then uncertain, and only then returns the request. If the clock steps back between these writes, it refuses with the operation key and the attempt stays prepared. Saved attempts are checked as a whole at every use, and a missing, repeated or contradictory one blocks. The controller measures the runtime only before a submission. A helper file beside the controller that is not loaded is measured as the file that would run, not as proof that it ran. Without the part no recovery module is loaded unless the record holds operations. A pending effect without a recovery record is settled only without the part. With an active testing policy the session refuses `begin-publication` without the part while an effect is pending, and passes one with the part to the controller, which stops it with its full answer. A part has at most 64 KiB in canonical JSON. While a guarded effect is open, every write of the delivery record keeps room for its settlement (`settlement_room`), so a request goes out only if all later writes of the operation fit, and a report that would use this room is refused. The runtime is measured inside the shared lock for provider effects, so a slow version probe can make another delivery find that lock busy.

**Order of an external operation.** Save prepared with the pending effect, mark it uncertain, return the request, read back, settle. A crash before the request also needs read-back, because the caller cannot prove that nothing was sent.

**Fake receiver.** `scripts/recovery_provider_fixture.py` has `FakeReceiver(clock)` with `submit(request)`, `observe(request)`, `fail_next(fault)` and the lists `submissions` and `effects`. Faults are `lost_reply`, `refused`, `timeout_applied`, `timeout_unapplied` and `stop_before`.

**Journal.** `scripts/recovery_records.py` keeps the private journal in the Git common directory. Every call takes the work tree first.

- `list_operations(work, *, project_id, task_id)` returns the latest records in order of preparation and writes nothing.
- `prepare_operation(work, request, *, probe, clock, lock_seconds=1.0)` returns `{schema_version, kind: recovery_preparation, decision, record, independent_review}`. The caller starts the worker only if `decision.submission_allowed`.
- `settle_operation(work, identity, expected_revision, state, evidence, *, clock, lock_seconds=1.0)` returns the record and is for workers only.
- `run_check(work, request, *, helper, probe, clock, limit=3600, lock_seconds=1.0)` returns `{schema_version, kind: recovery_check, decision, action, receipt, evidence, command_status, reuse_refused, blocker, record, open_operation, independent_review: required}`. `action` is `none`, `not-started`, `reused`, `executed` or `unknown`. `evidence` is `current`, `stale` or null. A verdict may use only `current` without a blocker.
- Bad arguments raise `ValueError`. `JournalRefused(code, problems, operations, quarantined)` has the codes busy, capture-mode, children-handled, clock-behind, helper-not-pinned, helper-unavailable, not-a-repository, not-saved, operation-missing, revision-conflict, store-damaged and store-unsafe. Problem reasons are not-private, foreign-entry, unsupported-version, invalid-record, unreadable, too-large and revision-missing.
- Launches count for each task, review and check, across roles and assignments. The caller names the review, so a new name gets a new budget.
- One request: for a check the project, the task and the operation ID, for a worker the whole identity without the attempt ID. The journal numbers the attempts of one request from 1 without a gap, and the projection uses the same key. The attempt ID of a worker comes from the caller. If it is a number or ends in one after a dot, that number is at most one more than the attempts already saved, otherwise it is a bad argument.
- A submit grant is judged again under the task lock directly before the intent is saved, so it allows one start in the whole task, also for checks.
- After a reuse the inputs and the runtime are measured once more, as after a run. A change gives `stale`.
- A start is uncounted only if the answer of the helper proves that nothing began. Every other answer without a result leaves the operation uncertain.
- Inputs and receipt are read a second time directly before the helper is called. A change after that look can start a check although reuse was decided. It is counted, and beyond the limit it is a blocker.
- Only the direct output mode of the helper is supported. SIGCHLD must be at its default, and the pin must name the helper file and should name its directory.

**Resume.** `project(documents)` joins checkpoint, repair, delivery, journal and coverage documents into a `recovery_resume` record. It writes nothing and has `authorizes_retry: false`. The input is `recovery_documents` version 1 with `project_id`, `task_id`, `checkpoint`, `delivery`, `journal` (list of records), `coverage`, `runtime`, `repair` (list of `leaf_id`, `status`, `classification`) and `requests` (list of `recovery_request`). Each document is `{document, digest, reason}` with the digest of its canonical JSON. A wrong outer form raises `ValueError`, and an unusable document is a hold. The result also has `sources`, `checkpoints`, `verified_references` (newest first), `delivery`, `runtime` and `coverage`.

- Only coverage and runtime may be `not_supplied` without a hold, and the caller says so only when a document was really not requested. A missing delivery record stops provider work only, so the caller passes `missing` only when there never was one. A present but unusable delivery stops all new work. The caller always supplies the requests of the open operations, because without a request its counters and its hold are unknown. A missing checkpoint journal and a leaf without repair status are holds.
- `reconcile` and the repair status name no project or task, and the delivery status names only its specification. The caller must pass documents of this task, because another one is not detected there. A foreign saved record is a hold with `record_mismatch` that stops all new work.
- Without a supplied request `decide` gets one without grant, receipt or snapshot. `submission_allowed` and `read_back_allowed` are not shown, and a shown `next_action` never permits anything.
- When sources disagree, the most careful state wins, all obligations stay and a hold names it. The highest used count and the lowest limit count, except that a settled operation is not compared once a leaf without doubt has a later repair episode, and `remaining` is at most 1.
- A hold stops checks and new work of its leaf and phase, or of its role without a phase. Read-back and questions to the owner always stay.
- Checkpoint attempts cannot be matched to worker records. They stay separate rows and never close each other. Obligations of applied records stay listed, because no record shows that they were met.
- A row that was cut out is noticed only if another row names it: a leaf by its checkpoint, an attempt by its successor or by a higher number at the end of an attempt ID. A missing attempt is the hold `attempt_missing`, which stops all checks and new work.
- A later worker on the manual route without a report is read back, because the leaf may look complete by the work of an earlier one.
- Launches of a check are numbered and counted by project, task and operation ID, across roles and assignments. Attempts of a worker or provider are counted by the whole identity without the attempt ID.
- A repair status is believed only in a form that the ledger can print, used slots included. Anything else is `repair_contradictory` with a stop and `remaining` 0. Names, numbers and digests inside the last ledger line are checked for their form only, and the next attempt ID not at all.
- Documents nested more than 100 deep or with more than 1,000,000 values in total raise `ValueError`. One saved operation has about 190 values, so the limit is near 5,000 operations. The caller must not cut the journal, because a missing row is noticed only if another row names it. It stops, starts nothing new and asks the owner.
- The caller supplies a request for each open and each verified-unapplied operation. A row that was judged with one names `requests` in `sources`.
- An unknown delivery stage is a hold. A saved provider delay holds a submit until the time of the request has reached it.
- Coverage passed as `not_supplied` is no hold, and its obligations are not shown.

A coverage document is used like this:

| Part of the record | Use |
|---|---|
| `project_id`, `task_id` | Must equal those of the resume. Otherwise the document is a hold with `coverage_mismatch`. |
| `missing`, `stale`, `conflicting`, `pending` | Open obligations by `role`, `phase` and `obligation_id`, with their set and `reasons`, which are copied and not compared with a list here. Rows of `conflicting` have further fields, which are ignored. `pending` counts also when `decision` is `complete`. |
| `gaps` (`reason`, `role`, `phase`, `subject`) | Holds without an obligation ID |
| `scopes` (`role`, `phase`, `attempt_id`, `epoch`, `pin_state`, `differences`, `eligible_sources`) | Pin state of each scope. `changed` is a hold with `coverage_pin_changed`. |
| `check`, `decision`, `input_digest`, `record_digest` | Shown unchanged |

The record is the output of `measure-context.py coverage` with exit code 0 or 1. Exit codes 2 and 3 print no record. The document is then null with the reason `coverage_invalid` or `coverage_unavailable`. A record that `validate_coverage` refuses, also one of an earlier form, is a hold with `coverage_refused`. A hold stops new work of its role and phase and never the read-back of an effect. If both phases are known, it stops every role in that phase. The projection sorts the reasons and does not show `eligible_sources`.

**Trust.** Digests prove equal bytes, not their author. A caller that can write local records can also forge them. Records and guidance say so, and live use needs an owner-controlled host.

adr: 0076 Provisional — recovery records beside the existing sources, one decision function and separate read-back permission (`.ai/adr/0076-task-053-verified-recovery-records.md`)
design-basis: v1 local:adr/index.md=8e6f31f96ab2c40237ca51883ddace922a8e49b8e1dd0a9f75f71e7ac7e2ea5e; local:principles/architecture.md=b28a3bb618a9702f2238f3f7495df88f24f13f8145d72efa6f8783880bac6bc7; local:principles/coding.md=d914fec43cabd2ac15616466e09eeb30356113e50ba52a2712706ee07055372d; local:principles/domain.md=113ce1534e0c26ce06834e883544df788ab553f457761d76bf084dfd062db4fc; spec:053-verified-resume-and-reuse.md=2331c7d6257303e61743d43a6816749e04746bde270cf4cdb375250e2dfef88d

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| V1 | 3 | 5 | 5 | 5 | 4 | 22 |
| V2 | 3 | 2 | 3 | 3 | 2 | 13 |
| V3 | 2 | 3 | 1 | 4 | 2 | 12 |

**Winner:** V1 — it adds the missing facts beside the present sources, keeps one submission path and is switched off by not using it.
**Anti-overengineering check:** passed. Each module has a consumer in this task. There is no service, plugin mechanism, signature layer or second coordinator. The journal exists because an interrupted check leaves no trace today.
**Evidence:** specification Contracts, A-02 and D-01, ADR-0070, `scripts/delivery_controller.py`, `scripts/delivery_state.py`, `scripts/scoped_verification_engine.py`, `scripts/repair-episode.py`.

### Scope
#### In
- Saved intent before a worker dispatch, check or provider request.
- One decision for reuse, rerun or stop with reason and next action.
- Runtime comparison with the original pin at entry, worker creation and resume.
- Durable attempt count, separate grants for submission and read-back, settlement without a new request.
- Read-only resume projection, optional command, manual guard, guidance and standalone checks.
#### Out
- An event registry, changes to finalization, live hosts, trusted grant issue, economic trials and release selection of other specifications.
- New fields in the checkpoint journal, the verification receipts or the repair ledger.
- A changed default attempt limit for ordinary deliveries.

### Rejected
→ archived to state-archive.md

### Off-limits
- No new transaction coordinator, blanket permission to retry, change to provider authority or expansion of concurrent repairs.
- No change to the format, output or behavior of checkpoint records, verification receipts and review records, repair ledger entries or delivery actions without the new part.
- No stronger claim for an existing receipt, no restored repair attempt and no repeated request after an unknown outcome.
- No change to workflows/deliver-spec.md, scripts/delivery_closure.py or the retrospective event modules, which another specification owns.
- No direct provider request outside the delivery controller and no new transport code.
- No network, live data, paid run, publication, deployment or edit of installed copies.
- No change to the frozen validator inventory, its baseline or its check identities. Only reviewed digests of changed sources are refreshed.

### Invariants
- Interface recovery-record — validate_record accepts exactly schema version 1 of kind recovery_operation, operation_key hashes all six identity fields, and transition moves a record by expected revision so that equal repeats return the saved record and an applied record never changes.
- Interface recovery-decision — decide returns the first matching row D1 to D12 as reuse, rerun or stop with reason, next action, reference, operation key, submission permission, read-back permission and review scope, from supplied facts only.
- Interface runtime-pin — create_pin records helper, rules, profile, tools and harness once, and measure(pin, probe, loaded) returns unchanged, changed or unknown with the pin digest and every difference without writing to the pin.
- Interface recovery-journal — prepare_operation saves the intent before any process starts, run_check calls the verification helper only as decided, and list_operations returns the latest valid revision of each operation while conflicting bytes stay in quarantine.
- Interface provider-recovery — the optional recovery part of begin-publication, confirm-unapplied, reconcile-publication and recover uses the recorded signatures and keeps recovery_operations in the delivery record together with the pending effect, and the fake receiver reports every submission and effect with its ID.
- Interface resume-projection — project returns schema version 1 of kind recovery_resume with operations, last verified references, open obligations, repair slots, holds, ordered next actions, input digest and authorizes_retry false.
- No worker, check or provider request starts before its intent is durable, and an operation with an unknown outcome is never repeated.
- A new submission needs authoritative nonapplication, a valid submit grant that no earlier attempt used, an unchanged runtime and an attempt left. No projection, cache or report supplies any of these.
- A stop keeps the pending intent and its exclusion, returns its operation key and leaves read-back possible under its own grant.
- Evidence counts only for the full identity, target and request that it names.
- Only the verification helper authorizes reuse. Every reuse still needs an independent review, and an old receipt is never given a stronger claim.
- Used repair slots, provider attempts and check launches never decrease across a resume.
- Without the new part or switch every existing command, delivery action and record keeps its behavior and format.
- Equal frozen inputs give equal decisions and evidence references for any list order. Tokens, sizes, times and costs never cause reuse or a retry.

### Acceptance Criteria
- AC-01 — Given an interruption after preparation, when evaluated, then the last verified intermediate reference and open obligations are recoverable.
- AC-02 — Given a valid published check and unchanged inputs under project permission, when evaluated, then the check is reused and independent review still runs.
- AC-03 — Given an unchanged target with changed dependency, policy, runtime, command or requirement, when evaluated, then a safe authorized check reruns within the two-launch limit even if tokens were cached, otherwise review blocks without a verdict.
- AC-04 — Given a damaged artifact or new risk, when evaluated, then reuse is refused and review expands, blocking without a verdict if the launch limit or uncertain prior execution prevents a safe check.
- AC-05 — Given a crash after intent but before a known outcome, when evaluated, then no request is repeated until authoritative evidence establishes nonapplication and retry permission.
- AC-06 — Given a lost reply after a successful external write, when evaluated, then the receiver observes a single effect and the saved receipt is reconciled.
- AC-07 — Given an exhausted local repair budget without authorized escalation, when evaluated, then the coordinator stops with the original spent slots and unresolved findings.
- AC-08 — Given an unavailable helper and an ambiguous prior action, when evaluated, then the manual route stops without issuing the action.
- AC-09 — Given a refreshed check whose dependency changes again, when preparing the verdict, then no third launch occurs and the review records a blocker.
- AC-10 — Given a verified-unapplied operation with expired permission, when resumed, then the receiver sees no additional submission.
- AC-11 — Given identical attempt and operation numbers for two roles, when one role supplies proof, then the other role remains pending.
- AC-12 — Given an applied merge with lost response and one repair left, when quota returns under valid authority, then read-back establishes the merge with no new request and one remaining repair.
- AC-13 — Given an expired action grant after interruption, when resumed, then no new write occurs and the operator receives the pending operation key.
- AC-14 — Given an unchanged manifest after upgrade and a relocated helper or changed loaded profile, when a new worker resumes, then reuse and mutation stop, the pending intent survives and independently authorized reconciliation remains possible.

### Boundary Traceability

| Specification part | Owner | Planned test |
|---|---|---|
| Controller and `/spec-run` as the only mutation and resume path | T-04, T-06 | Every submission of the end-to-end run passes the controller |
| Release pin, policy generation, lineage and cost reference in the record | T-01, T-04 | Required fields, linked predecessor, null cost with reason |
| Freeze on limit, timeout or unknown provider state | T-01, T-04 | Attempt limit over sessions, lost reply, timeout |
| On wake check ownership, authority, inputs, attempts and postconditions | T-04, T-06 | Resume with one changed fact at a time |
| Live-owner recovery and abandonment rules kept | T-04 | Abandonment refused while an operation is uncertain |
| Fresh private namespace, off by default | T-03, T-06 | Private modes, unset and unknown switch values |
| Only verified mappings, unknown versions held, old bytes unchanged | T-01, T-03, T-05 | Unknown version listed as held, digests before and after |
| Same operation key on restart, order by expected revision, quarantine | T-01, T-03 | Restart, two writers, conflicting bytes |
| Reason, revision, coverage, duration and disjoint expense references | T-01 | Echoed measurements, repeated expense reference refused |
| Enabled and disabled comparison | T-06 | Equal normalized results on frozen inputs |
| Missing grant, stale evidence or exhausted reservation stops research | T-01 | Research, ordinary and protective purposes |
| Recovery and protective stops under independent authority | T-01, T-04 | Read-back with an expired submit grant |
| Independent measurement at entry, worker creation and resume | T-02, T-06 | Moved target, changed bytes, missing measurement |
| Mismatch stops reuse and effects with an unchanged manifest | T-02, T-03, T-04 | Each component changed alone |
| Intent and exclusion kept for authorized read-back | T-04 | Settlement with a changed runtime |
| Revoked or expired grant cannot authorize a replacement | T-01, T-04 | Five resumed sessions without a submission |
| Ambiguous external reference blocks reconciliation | T-01, T-04 | No match and two matches |
| Two safe launches and one refresh for each review | T-01, T-03 | Second input change, uncertain launch |
| Changes of ignored dependencies and environment at the same HEAD | T-03 | Ignored file and tool change |
| Invalid, unauthorized or unsupported input, unavailable dependency, timeout | T-01, T-02, T-03, T-06 | Refusal before any write, inconclusive result |
| Equal retry returns the saved result only while inputs and policy hold | T-01, T-03, T-06 | Repeat before and after a policy change |
| Repair consumption unchanged by provider settlement | T-04, T-05 | Ledger digest before and after |
| Manual route with the same guard | T-06 | Rule text and unavailable helper |
| Failure before and after each provider call, counted submissions | T-04, T-06 | Fault points at the fake receiver |
| New plan on a later base keeps the request, its attempts and its guard | T-04 | Replan after a proven nonapplication |
| Requests of a later module without a pull request number | T-04 | Push and creation intents, number known later |
| Rollback | T-06 | Switch off, safe checks run again, effects stay pending |

### Description Amendments
- T-06 (2026-12-30, orchestrator): the command has a sixth action, `settle`, which records the proven end of a worker. Without it a worker that `prepare` saved could never be closed through the command. The action uses the journal function `settle_operation` and grants nothing.
- T-06 (2026-12-30, orchestrator): the command itself enforces the switch. Unless `ORCHESTRAIL_VERIFIED_RECOVERY` is exactly `on`, every action ends with exit 3 and touches nothing.
- T-06 (2026-12-30, orchestrator): after the merge of main two tests of `scripts/check-retro-closure.py` follow the new interface of the delivery record, so this file joins the target files. The field `recovery_operations` is classified there, and the stub of the lease uses the real settlement of guarded attempts. No expectation of the closure proof becomes weaker.
- T-06 (2026-12-30, orchestrator): a change of `scripts/retro_closure.py` was started and withdrawn before any commit, because the Off-limits exclude the retrospective event modules. The proof of a finished delivery does not read the saved guarded attempts, so a damaged or edited record with an open attempt can still count as proven. The guide names this limit, and the repair is a separate follow-up change.
- T-06 (2026-12-31, orchestrator): `scripts/check-controller-step.py`, `scripts/check-lint-instructions.py` and `scripts/check-context-pack.py` join the target files. The final run showed that their closed lists did not know the approved section `External effects`, its stop line and `### Verified recovery`. The lists admit exactly this text, the pinned digest of the old Step 0 is unchanged, and the new section has its own digest. An independent check accepted the change and found no defect of the instructions.

## Subtask Progress

T-01 | Recovery record and decision | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — all 9 criteria hold after the repair, no open finding
  target_files: scripts/recovery_decision.py, scripts/check-recovery-decision.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit — 80 tests, AC coverage 9/9 (contract level for the record and decision shapes)
         tdd: red digest — AC-03 → CheckDecisionTests.test_each_changed_field_runs_the_check_again_within_the_launch_limit, test_receipt_of_another_pin_leads_to_a_fresh_check, test_measurements_change_no_decision; AC-04 → CheckDecisionTests.test_damaged_receipt_or_new_risk_widens_the_review_and_refuses_reuse, test_uncertain_launch_stops_even_when_launches_are_left; AC-05 → EffectDecisionTests.test_only_fit_evidence_leads_from_an_unknown_outcome_to_a_new_attempt, CombinationTests.test_unknown_outcome_never_permits_a_new_attempt, TransitionTests.test_unfit_evidence_never_settles_an_unknown_outcome; AC-09 → CheckDecisionTests.test_second_input_change_blocks_every_launch, CombinationTests.test_check_never_runs_past_a_limit_or_an_uncertain_launch; AC-10 → EffectDecisionTests.test_unusable_submit_grant_stops_an_unapplied_operation; AC-11 → IdentityTests.test_proof_for_one_role_leaves_the_record_of_the_other_role_pending; AC-13 → EffectDecisionTests.test_expired_submit_grant_keeps_the_pending_key_and_the_read_back; recovery-record → RecordShapeTests, IdentityTests, PreparationTests, TransitionTests, ReferenceTests (all); recovery-decision → CombinationTests, EffectDecisionTests, CheckDecisionTests, RequestShapeTests (all); edge → the same classes
         tdd: red output — OUTPUT c4ca2bc6a30032c9b4192d1a06e983af | sha256:e3085d8cf0716fe497ead4b775b7f300761ad1f4b9dd73a89a4df970c9668c19 | exit:1 | capture:complete
         tdd: green output — OUTPUT 136c962e5c8d4e8d639586a02b6ea1bd | sha256:225cd65e07e9e8951ac79ca794a6e96f7bcf8d523e5723111102448655e77b84 | exit:0 | capture:complete
         frozen tests intact; plan status and design text returned as deltas; architecture row comes with the last leaf; validator and deferred suites not run
  notes: context-packet: validator none — unavailable
         check: important F-01 — prepare raises RecursionError for fields nested about 500 levels deep and TypeError for a value that cannot be copied, because it copies before it validates; every unsupported choice also formats the whole value first; ValueError is promised for every invalid argument
         check: important F-02 — validate_record accepts an observed effect that contradicts the state, and decide permits a submission for a verified-unapplied record that names an observed effect; criterion recovery-record is partly met and has no test for this
         check: independent table reading 250000 requests without a difference, 16320 transition cases as described, 72 of 77 mutants found; validator, shell lint and deferred suites not run
         verification: review T-01 check none — unavailable
         tdd: test amended — CombinationTests.test_every_check_combination_gives_the_first_recorded_row — its table reading expected_for_check now stops with launch_uncertain when a launch is counted and record and receipt are both absent; the old expectation of a rerun contradicted the recorded row
         tdd: red digest — F-01 → UnreadableValueTests (3 tests); F-02 → RecordShapeTests.test_prepared_record_with_an_observed_effect_is_refused, test_uncertain_record_with_an_observed_effect_is_refused, test_unapplied_record_with_an_observed_effect_is_refused, test_unapplied_record_with_an_observed_effect_permits_no_submission, test_applied_record_without_an_observed_effect_is_refused, test_applied_record_with_the_effect_of_other_evidence_is_refused; F-03 → VanishedLaunchTests.test_counted_launch_that_left_nothing_stops_the_check, CombinationTests.test_every_check_combination_gives_the_first_recorded_row
         tdd: pins that already pass — VanishedLaunchTests.test_check_without_a_counted_launch_or_with_a_trace_of_it_still_runs, TransitionTests.test_result_shares_no_part_with_the_record_or_the_evidence, ReferenceTests.test_mapped_record_shares_no_part_with_the_supplied_one
         tdd: red output — OUTPUT 8c0db09cf8f30d7a715e81b1e4bf5789 | sha256:80ddd4c3a9899ae1f6c9fa6802b584b2082a397cb0bc23ede9fb90ac5c8c89fc | exit:1 | capture:complete
         tdd: red digest — measurement rows → RequestShapeTests.test_row_of_the_measurement_without_its_documented_shape_is_refused, test_unchanged_measurement_with_another_component_state_is_refused
         tdd: red output — OUTPUT 5b8c0da0ff56dbdf8b16536e4a4aba87 | sha256:a02ef192de9e95b0f4589be01117319cd80a76d9d1fc20162e305cddf0fdf26b | exit:1 | capture:complete
         tdd: test amended — RequestShapeTests.test_equal_facts_in_any_list_order_give_the_equal_result — its component rows now have all five documented fields; the old rows had only component_id, which is not the documented shape; the expectation is unchanged
         tdd: pin added after a surviving mutant — VanishedLaunchTests.test_counted_launch_of_a_check_does_not_stop_another_operation
         tdd: green output — OUTPUT fb53d70193bfbd0c226f0c62353ddc27 | sha256:00c5b0d7160b884ad9f8c2d1cd674c268835eba0bb4521b852d053ade353dc4e | exit:0 | capture:complete
         repair: 96 tests pass on Python 3.13 and 3.12; design text returned as a delta; validator and deferred suites not run
         recheck: F-01, F-02 and the vanished launch are resolved at 8e603f2f; the corrected test expectation follows from the specification and only turns runs into stops
         recheck: 250000 new requests without a difference, 16320 transition cases as described, no other exception for malformed values, 99 of 101 mutants found; validator, shell lint and deferred suites not run
         Do Later: count launches for one check of a review when the journal is built Optional: refuse impossible revisions of a record
         verification: review T-01 check none — unavailable
  branch: feat/recovery-decision-record
  base_branch: main
  base_commit: 8c4e8ba83a6c2330d5bfe30eeb41d0ab7a3dcdf3
  commits: 41ac0b1a1b9b9d13a14a4d47be38646dc8d6be9e chore: update task records, 3ee227c05905230494530e6acf75c7eb0da41d7a test: never permit a second effect while the first outcome is unknown, 253e87ae2ffed90615823af137badf1644672848 feat: decide reuse, repeat or stop from a saved operation record, 0e03c857c0daf29b6f758a5a5c678ca644606182 test: refuse contradictory records and stop after a vanished launch, 64d80dd23a3c744ce205023fd1d355fe6aa584d4 test: refuse runtime measurements without their documented rows, 8e603f2f7489a11101ed8a9f6c0726b73cbf9590 fix: refuse contradictory records and stop after a vanished launch, b70689ab27b1894cbfe01faf6b4567e73813343d chore: update task records
  pr: none

T-02 | Runtime pin and measurement | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — both criteria hold after three repairs, no open finding
  target_files: scripts/recovery_runtime.py, scripts/check-recovery-runtime.py, scripts/check-recovery-decision.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit — 59 tests, AC coverage 2/2 (contract level for the pin, the measurement and the real decision)
         tdd: red digest — AC-14 → DifferenceTests.test_equal_bytes_at_another_target_are_a_moved_target, test_link_on_the_way_to_the_location_moves_the_target, test_one_changed_byte_is_found_in_every_file, test_other_version_is_found_with_equal_bytes, test_helper_loaded_from_a_copy_is_found_with_an_unchanged_manifest, DirectoryTests.test_every_change_of_names_types_and_bytes_is_found; runtime-pin → PinTests, DifferenceTests, MeasureArgumentTests, RemoteHarnessTests, DefaultProbeTests (all); edge → DirectoryTests, ExchangeTests (all), DifferenceTests.test_no_combination_with_a_missing_measurement_is_unchanged
         tdd: red output — OUTPUT 686200b3b34b03341c428e161edae3d5 | sha256:bd3bebbf0c0bc5fac226f77b2db9526827f0e5ae3a52a3f6c1d49bd1b6f8f371 | exit:1 | capture:complete
         tdd: command — python3 -I -B scripts/check-recovery-runtime.py
         tdd: pin that already passes — RequestShapeTests.test_measurement_with_each_documented_difference_is_accepted; it was asked for after a surviving mutant and fails when target_missing is removed from the accepted reasons
         tdd: tests added after GREEN — ExchangeTests.test_file_that_becomes_a_pipe_when_it_is_opened_is_unreadable, DifferenceTests.test_file_above_the_size_limit_is_unreadable, DirectoryTests.test_link_to_another_file_with_equal_bytes_is_found
         tdd: green output — OUTPUT cd31d1584c84719a3582d70a7ec00339 | sha256:8a1a79e72c3f34931bd232127c608e66c7e017f7777d6defda4e3ae86d65f01c | exit:0 | capture:complete
         tdd: green output — OUTPUT 486c084f21ac2339e63ea24284f9761e | sha256:2e0bca867721bbd3181712f7fd8069b23f654dc8a0634831d294d6c135e9105e | exit:0 | capture:complete (decision suite)
         frozen tests intact; plan status and design text returned as deltas; architecture row comes with the last leaf; validator and deferred suites not run
  notes: context-packet: validator none — unavailable
         check: important F-01 — a link in a directory that passes a link outside of it and ends inside is accepted, because only the final target is judged; when the outer link then points to another file of the directory, measure says unchanged although the link delivers other bytes; criterion AC-14 is partly met (changed rules) and has no test for this
         check: important F-02 — probe_version raises TypeError or OverflowError for a limit that is no usable number, and waits without a limit for null; the module text promises ValueError for every invalid argument; criterion runtime-pin is otherwise met
         check: 7000 generated runtimes and 21000 decisions without a difference from an independent reading, 12 exchanges at each of 340 system calls missed only after the last look at the component, 87 of 102 mutants found, 59 frozen tests unchanged; validator, shell lint and deferred suites not run
         verification: review T-02 check none — unavailable
         tdd: red digest — F-01 → DirectoryTests.test_link_that_depends_on_a_place_outside_the_directory_allows_no_pin, test_link_that_depends_on_a_place_outside_the_directory_is_unreadable; F-02 → DefaultProbeTests.test_limit_that_is_no_usable_number_is_refused_before_the_start; process group → DefaultProbeTests.test_no_child_of_the_program_stays_after_any_answer; bounded output → DefaultProbeTests.test_answer_above_the_size_limit_is_unknown, test_program_with_too_much_output_is_stopped_and_not_awaited; link chain → DirectoryTests.test_chain_of_links_that_the_system_refuses_is_unreadable
         tdd: pins that already pass — DirectoryTests.test_link_through_a_file_has_no_target (fails on Python 3.12), test_link_that_only_the_directory_decides_is_measured, test_other_text_of_a_link_counts_with_the_same_target, test_file_that_moves_into_the_directory_before_it_is_found, test_directory_digest_covers_its_canonical_listing, MeasureArgumentTests.test_reason_that_canonical_json_cannot_hold_is_refused, DefaultProbeTests.test_usable_limits_are_accepted, test_no_child_of_the_program_stays_after_the_time_limit, test_no_child_of_the_program_stays_after_an_exception
         tdd: red output — OUTPUT 9f2d54e0bf023bb33bfb0526e50e5d9f | sha256:050ffe41b4524618fd5759972f098e4a1d95d2cf44d2a609be8a23beb4b5cd27 | exit:1 | capture:complete
         tdd: tests added after GREEN — DefaultProbeTests.test_group_is_signalled_only_while_the_program_holds_its_number, test_nothing_is_signalled_when_the_caller_ignores_ended_children
         tdd: green output — OUTPUT a9dc43fd63d720bc98f1982e97c20f40 | sha256:cadc06d3c6b9b63f131f221e1923f36b7904e9fb5506110175048bec4406a0fb | exit:0 | capture:complete
         tdd: green output — OUTPUT 798f2748c29bdb904a0da98f7eb25acf | sha256:c97b3f00496e6c2baa7542f240c5958babdfcf321664627607a763288f246a3a | exit:0 | capture:complete (decision suite)
         repair: F-01, F-02 and the added points are done; 80 tests pass on Python 3.13 and 3.12; frozen tests intact; validator and deferred suites not run
         recheck: F-01 and F-02 are resolved at 90ead910
         recheck: important F-03 — on macOS with Python 3.12 the end of a program is read with kqueue, which answers the same for an ended and for an already collected program; in a caller that collects ended children the free number is signalled, and a program that prints its version, leaves a child and fails counts as answered, so measure says unchanged; module text and caller details promise no signal and an unknown version; criterion runtime-pin is partly met and has no test for collected children
         recheck: 1600 link worlds and 700 generated runtimes without a difference from an independent reading, exchanges at each of 334 system calls missed only after the last look at the component, 31 of 36 mutants found and every earlier gap closed, 59 frozen and 3 added tests unchanged; validator, shell lint and deferred suites not run
         verification: review T-02 check none — unavailable
         tdd: red digest — F-03 → DefaultProbeTests.test_no_program_starts_while_the_caller_handles_ended_children, test_exit_code_that_is_lost_at_the_last_moment_is_no_success, test_program_that_another_thread_collects_is_unknown_and_not_signalled (3.12), test_failing_programs_are_never_unchanged_for_a_collecting_caller (3.12); refused signal → DefaultProbeTests.test_program_that_may_not_be_stopped_is_not_awaited
         tdd: pins that already pass — DefaultProbeTests.test_program_that_closes_its_output_first_is_awaited, test_every_program_is_reaped
         tdd: test amended — DefaultProbeTests.ask and test_group_is_signalled_only_while_the_program_holds_its_number — one shared program file and shorter limits (0.2 to 0.1, 0.5 to 0.2) to save time; no expectation changed
         tdd: red output — OUTPUT 285baf6bc19472c83e515a5e18e8a716 | sha256:8132b1e7e0140a7034eabe4404d5dee9e8ce34cbf67bb6c16b48657385091105 | exit:1 | capture:complete
         tdd: red output — OUTPUT bdd932ed2fc5139f32567a116bf85662 | sha256:1a344d7d05adfebd2b01d3dc821b50e3cc8e912c2ef75563d4af41481c0f08a5 | exit:1 | capture:complete (Python 3.12)
         tdd: test added after the freeze — DefaultProbeTests.test_no_pipe_stays_open_after_a_probe; no frozen line changed
         tdd: green output — OUTPUT 72b103158cc5d091b2a31233ad424bef | sha256:21177ee5cf8c04d44cc8d98fc69f0fe955d5d2f94e27c55b5355275e22362add | exit:0 | capture:complete
         tdd: green output — OUTPUT 89b1f04fcccbdfc127bb5925878c3382 | sha256:2dcc6613f4326aa3c501b40773fce283422f7936a09c177a3c5fc63858b1cab8 | exit:0 | capture:complete (Python 3.12)
         decision suite — OUTPUT 2115e4446af1e52257b3efd7a9ecaf65 | sha256:b78ba0d937f841bb5fb66ca71ce06469466567c392cf33444afd5e3af459329c | exit:0 | capture:complete
         recheck: F-03 is resolved at 78169519 on Python 3.13 and 3.12
         recheck: important F-04 — on macOS a program can have ended for the kqueue answer and for the refused group signal, but not yet for waitpid; _finish then does not wait at all, so in an ordinary caller on Python 3.12 a successful probe becomes exit code lost, 6 of 600 measurements of an unchanged runtime were unknown, and an ended child stays unreaped; near the time limit the unreaped child also appears on Python 3.13; criterion runtime-pin is partly met and no test repeats the ordinary probe
         recheck: collecting, idle and ignoring callers and a thread that collects at five set moments give only unknown versions, a free number is signalled only in the named window, 20 of 22 mutants found on 3.13 and 21 of 22 on 3.12; validator, shell lint and deferred suites not run
         verification: review T-02 check none — unavailable
         tdd: red digest — F-04 → DefaultProbeTests.test_ended_program_that_is_handed_over_late_keeps_its_answer, test_failed_program_that_is_handed_over_late_is_unknown, test_program_that_ends_while_its_signal_is_refused_is_reaped
         tdd: pin that already passes — DefaultProbeTests.test_lost_program_is_not_looked_for_later
         tdd: red output — OUTPUT 0f2c93699784a41358d21902bf7f16e8 | sha256:745ef487a48e5bada2fcd4cc60bc62bba358ab5b7f386a2151f28f1f31a4ec42 | exit:1 | capture:complete
         tdd: red output — OUTPUT f1de6ad76f7b113b00176503dfb7d73d | sha256:e995c55ba1e0dcdeaccb978a1c9b7db31621c3f6b1448acefa232912beca4afa | exit:1 | capture:complete (Python 3.12)
         tdd: green output — OUTPUT 2a631897465f16ec2af5d1176fb7fbb5 | sha256:4632f75f6d72bf69f40c281b08df72d5fa529b06c8f684f4de8e8dce095c4007 | exit:0 | capture:complete
         tdd: green output — OUTPUT 82caf7f0501c98b4f6bcc11a465dfef2 | sha256:5e260d9af600592af187a6498e66d0752c136b39afe3da8497a790e124c982ed | exit:0 | capture:complete (Python 3.12)
         decision suite — OUTPUT 529e90f47bc64d363a53f74ba8ce7515 | sha256:9014cebdcc4f85180bf2e0bbb46ed7de3bac647e69c0cd4902464e2b413023a1 | exit:0 | capture:complete
         decision suite — OUTPUT 787cd0a0b4d5feab2402e22ba86ce40c | sha256:c60a1addaa0cb71ac7d4bad8a3d5bbcd74d6df5a19a214a1a79847ff0fb206cd | exit:0 | capture:complete (Python 3.12)
         recheck: F-04 is resolved at 8246b9c7; both criteria are met and no critical or important finding is open
         recheck: 1000 measurements of an unchanged runtime on each of Python 3.13 and 3.12 are unchanged, no reapable child stayed in 3300 ordinary probes on each, a refused signal with a running program gives null after at most 0.2 s more, 12 of 12 mutants found on both versions, the four new tests passed 40 times on each under load; validator, shell lint and deferred suites not run
         Optional: measure the suite on an idle machine and shorten its fixed waits if it stays above 5 seconds. Give the shared validators of the decision module names without an underscore.
         verification: review T-02 check none — unavailable
  branch: feat/runtime-pin
  base_branch: feat/recovery-decision-record
  base_commit: b70689ab27b1894cbfe01faf6b4567e73813343d
  commits: 62703d8486054901090ca34e7afa0377a55298bd test: compare the runtime in use with its original pin, d54976e08c6bbbd79ecb4c3291fac4af785302f5 test: refuse an exchanged, oversized or redirected runtime file, a9e69e44694aa5db4a21c3c428a499d237c39ada feat: compare the runtime in use with its original pin, b6edd23dee5479266cd291febbab2307313064c1 test: refuse links through other places and unbounded version probes, d43b109fb654c6e7d5e00697412ce98729aca3cc test: never signal a process number that may be reused, 90ead910e73772fc0bea92a63b4a902237525da1 fix: refuse links through other places and unbounded version probes, 96092c04bd137ae3962e6fdc258e42e72142585e test: start no probe while the caller handles ended children, f4752546bf92b13c29ae652a863a4782bad09680 test: leave no pipe open after a version probe, 781695199c7d7270ac0960e4c587c06936b728a1 fix: start no probe while the caller handles ended children, 980d1d89241807b7d3dc798da7994bab3a5b40a2 test: keep the answer of a program that is handed over late, 8246b9c726895cc8318463d204dc9a88a7d9643a fix: keep the answer of a program that is handed over late, 9903dfd40d036155c498bc5675db15e148a7b4d2 chore: update task records
  pr: none

T-03 | Private journal and guarded checks | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — all 10 criteria hold after one repair, no open finding
  target_files: scripts/recovery_records.py, scripts/check-recovery-records.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 70 tests, AC coverage 10/10 (contract level for the results and the store, unit level for arguments)
         tdd: command — python3 -I -B scripts/check-recovery-records.py
         tdd: red digest — AC-01 → InterruptionTests (all); AC-02 → ReuseTests.test_unchanged_published_check_is_reused_without_a_start, test_reuse_uses_no_launch_of_the_review; AC-03 → ReuseTests.test_every_changed_input_starts_one_fresh_check_within_the_limit, test_changed_environment_or_policy_generation_prevents_reuse, test_input_that_cannot_be_determined_prevents_reuse; AC-04 → ReuseTests.test_damaged_receipt_leads_to_a_fresh_run_with_full_scope, test_new_risk_refuses_reuse_and_widens_the_review, InterruptionTests.test_crash_during_the_check_without_an_answer_stops_the_review; AC-09 → CounterTests (all); AC-14 → RuntimeTests.test_moved_helper_or_changed_profile_prevents_reuse_and_every_start; recovery-record → JournalTests.test_everything_in_the_journal_is_private_and_valid, WorkerTests.test_wrong_expected_revision_writes_nothing; recovery-decision → AnswerTests.test_helper_is_called_only_as_decided, ReuseTests.test_check_that_the_helper_starts_in_spite_of_the_decision_is_counted; runtime-pin → RuntimeTests (all); recovery-journal → InterruptionTests.test_intent_is_saved_before_the_check_starts, WorkerTests.test_dispatch_is_permitted_once, JournalTests.test_list_has_the_latest_revisions_in_the_order_of_preparation; edge → AnswerTests, JournalTests, WriterTests, ArgumentTests, RunTests (all)
         tdd: red output — OUTPUT 32e8ef77322d1051c5eab69ec875d4d0 | sha256:075abb8efc715b36414d16c790a0fc7a804ae98afd37d46956ebf3dfcc7fd16e | exit:1 | capture:complete
         tdd: test amended — ReuseTests.test_check_that_the_helper_starts_in_spite_of_the_decision_is_counted — the review is withdrawn directly before the helper starts, not inside the decision, because a second look now finds the earlier change and starts nothing; the expected result is unchanged
         tdd: test amended — AnswerTests — the fixture has the real engine instead of none, because a missing engine now starts nothing; no expectation changed
         tdd: test amended — JournalTests.test_unacceptable_entry_is_reported_and_nothing_starts — one more damage, an answer without an intent; FAKE_HELPER writes no compiled files into the source tree
         tdd: tests added after the freeze — ReuseTests.test_receipt_or_input_that_changes_after_the_decision_starts_nothing, test_start_beyond_the_limit_is_a_blocker_and_never_evidence, HelperTests (2), InterruptionTests.test_reader_beside_a_writer_sees_no_damage, test_interruption_after_the_settlement_loses_nothing; all 76 failed without the module (not captured)
         tdd: green output — OUTPUT bed261cd0ee1c8d930d32fa0a8c40216 | sha256:fa4eb37933680383286d76eaf290b3699ba2f497fd403f7468113e5cbf06bd40 | exit:0 | capture:complete
         76 tests pass on Python 3.13 (80 to 85 s) and 3.12 (76 s) at a load of 21 to 25, above the target of 25 s; 57 of 57 mutants found; plan status and design text returned as deltas; architecture row comes with the last leaf; validator, shell lint and deferred suites not run
         check: NEEDS WORK — 0 critical, 6 important; 76 tests pass on 3.13 and 3.12; 24 of 38 reviewer mutants found
         check: unmet AC — recovery-journal and recovery-decision partial (F1, F2, F3); AC-02 partial (F2); the other criteria hold
         check: F1 important — run_check reads the used grants without the task lock and saves later, so one submit grant of a research check started three checks of three reviews
         check: F2 important — a policy, requirement, ignored dependency or pinned file that changes after the second look gives action reused with evidence current; the module text says the helper would start the check
         check: F3 important — attempts are numbered across roles and assignments, but the resume projection groups by role and assignment, so a second role gets attempt 2 alone and the projection holds all work with attempt_missing
         check: F4 important — settle_operation raises TypeError or RecursionError for evidence that JSON cannot hold
         check: F5 important — settle_operation raises ValueError instead of clock-behind when the clock is behind the saved step
         check: F6 important — the helper reports started false for a ValueError after the check ran, and the journal then counts no launch; a check that links its task directory into another worktree started four times
         verification: review T-03 check none — unavailable
         tdd: red digest — F1 → CounterTests.test_grant_that_is_used_during_the_measurement_allows_no_second_start, test_only_one_of_several_processes_may_use_a_grant; F2 → ReuseTests.test_input_that_changes_during_a_reuse_gives_no_current_evidence; F3 → WorkerTests.test_number_of_an_attempt_leaves_no_gap; F4 → ArgumentTests.test_malformed_settlement_is_refused_with_and_without_a_journal, test_path_that_is_no_usable_text_is_refused; F5 → WriterTests.test_clock_that_stands_still_or_goes_back_is_refused_for_every_step; F6 → RunTests.test_answer_that_wrongly_denies_the_start_is_uncertain, HelperTests.test_every_accepted_refusal_of_the_helper_comes_before_the_start, AnswerTests.test_only_a_proven_end_or_a_proven_refusal_settles_the_attempt; invalid probe → AnswerTests.test_probe_that_fails_after_the_check_leaves_its_result
         tdd: pins that already pass — CounterTests.test_policy_generation_is_an_input_of_the_review, test_instructions_outside_of_the_work_tree_are_an_input_of_the_review, ReuseTests.test_check_that_is_no_longer_declared_as_reusable_is_not_reused, WorkerTests.test_saved_attempt_behind_a_gap_stays_readable, JournalTests.test_step_that_is_not_possible_between_two_revisions_is_refused, WriterTests.test_clock_that_goes_back_during_a_check_leaves_it_to_the_next_call
         tdd: red output — OUTPUT 2124f250e7dd422ec319c5dcd8b77b6a | sha256:978cc2494d4b8d3007d8b2929c8e433b739572dfd15951093af49203552208fa | exit:1 | capture:complete
         tdd: test amended — InterruptionTests.test_interrupted_caller_leaves_no_process_and_an_open_operation — the check also has to record the request to stop, and it waits in short steps instead of at a pipe; no expectation removed
         tdd: test amended — CounterTests.test_other_role_shares_the_limit_and_other_review_and_task_do_not — also expects attempts 1 and 2 of one operation ID across two roles
         tdd: test amended — AnswerTests.test_only_a_proven_end_or_a_proven_refusal_settles_the_attempt — three more answers; no earlier one changed
         tdd: test amended — WorkerTests.test_grant_of_an_earlier_attempt_is_used — the grant comes from a shared fixture; no expectation changed
         tdd: test amended — setUpModule, PrintedCase, AnswerTests fixtures — the real git program is found directly, the loaded engine is shared, and AnswerTests keep the first inputs, all to save time; no expectation changed
         tdd: test amended after the red run — two malformed settlements have evidence, and an equal repeat with a late clock is expected to succeed, both after surviving mutants
         tdd: green output — OUTPUT 15ff19e69decda6a6d0635fd866c0f89 | sha256:747b244498bd6fae36c6abc77701bfed52ff9e12ad8d919d6ee5ae13ac7691a5 | exit:0 | capture:complete
         tdd: green output — OUTPUT eac69239944a35e5813fc2de37b0dd31 | sha256:3859cf0c84af082efce0bcc408724d9d64262e1aba0ba80f63693e2d8b3392aa | exit:0 | capture:complete (Python 3.12)
         repair: 92 tests pass on Python 3.13 (52 s) and 3.12 (51 s) at a load near 18; 28 of 28 mutants of the repair found; bash -n passes, shellcheck is not installed; validator and deferred suites not run
         recheck: DONE — F1 to F6 no longer reproduce; 92 tests pass on 3.13; 20 of 21 reviewer mutants of the repair found; no frozen test weaker
         verification: review T-03 check none — unavailable
         Do Later: Let the verification helper report the recorded fact of the start for every error after the check. It now gives `started: false` for a ValueError there, and each caller has to know which codes prove nothing.
         Optional: State in the module text that an ordinary check with a grant is judged without it, but saves it as used. A research request with the same grant is then refused. An overlong task path makes the helper answer `state-unreadable` before the start, and the review then stops as uncertain although nothing ran. Refuse such a path as a bad argument.
  notes: replay: the commits were replayed onto the reviewed stack tip without a conflict, both files are byte-identical with the reviewed ones, and 92 tests pass there
  branch: feat/verification-journal
  base_branch: feat/resume-projection
  base_commit: 2044231067820dbfe27376df10764213b7d81f9a
  commits: afb7075226a6821b8a08d66d0c1fb8cb81ba3b7b test: save the intent of a check before it starts, d8b9c5253a2b8cf1789563f04098a874a246a2a9 test: cover late changes and the limits of saved checks, 482730b8b865034f911563b51ffcb27d0f562e47 feat: save the intent of a check before it starts, 5a8b73444d34b22a1e2712844ef74586cf49f781 test: start one check for one grant and count every start, 3268fe8052770360ee6a9080afcf68afc9a0fad2 fix: decide about a check under the lock that saves its intent, 0f634f66c560e4ea4c27695d38a0dd5f5ac80f77 chore: update task records
  pr: none

T-04 | Guarded provider operations | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — all 13 criteria hold after one repair, no open finding
  target_files: scripts/delivery_controller.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/recovery_provider_fixture.py, scripts/check-recovery-provider.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, tests/validator-runtime-oracle.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 91 tests, AC coverage 13/13 (contract level for identity, part and session answers, unit level for the receiver)
         tdd: red digest — AC-01 → InterruptionTests.test_crash_at_each_later_write_keeps_target_payload_reference_and_obligations, test_crash_before_the_first_write_leaves_the_record_and_the_grant, test_no_further_write_happens_before_the_request_is_returned; AC-05 → InterruptionTests.test_every_unknown_outcome_keeps_the_count_until_proof_and_permission, test_second_request_needs_nonapplication_and_a_new_submit_grant, OrdinaryGuardTests (without the empty container); AC-06 → SettlementTests.test_lost_reply_is_settled_once_and_a_repeat_writes_nothing, test_interrupted_settlement_is_completed_by_the_next_read_back, SessionTests.test_killed_program_leaves_a_request_that_only_read_back_settles; AC-10 → InterruptionTests.test_five_sessions_without_a_valid_grant_send_nothing, test_three_attempts_are_the_limit_over_sessions_and_a_new_plan, test_new_plan_keeps_the_guard_and_binds_the_new_payload; AC-12 → SettlementTests.test_returned_merge_leaves_the_repair_ledger_and_its_last_slot; AC-13 → InterruptionTests.test_expired_grant_returns_the_pending_key_and_read_back_stays_possible; AC-14 → InterruptionTests.test_changed_runtime_stops_the_request_and_never_the_read_back; recovery-record → SubmissionTests.test_saved_record_names_the_request_and_every_supplied_fact, ClosureSettlementTests, StackSettlementTests; recovery-decision → SubmissionTests, SettlementTests; runtime-pin → RuntimeTests; provider-recovery → RequestIdentityTests, LaterModuleTests, PartShapeTests, SessionTests, FurtherFieldTests, ClosureSettlementTests.test_record_and_report_are_equal_with_and_without_the_part
         tdd: pins that already pass — PresentBehaviorTests, PresentStackTests, OrdinaryGuardTests.test_empty_container_is_no_operation
         tdd: receiver checks that already pass — ReceiverTests
         tdd: command — python3 -I -B scripts/check-recovery-provider.py
         tdd: red output — OUTPUT 53bea0fdacfc19b70d8d72ba4f26a9ac | sha256:1c82d054b5510af8c5038c1a7822ded3d9022a78703b46738610fbc8da3f8952 | exit:1 | capture:complete
         tdd: green output — OUTPUT 9a26723ae6c25ed0c465ca4b718d56ee | sha256:87c5e8b8dc4fa438513e2f30b72f7950b8f69ff70ff390ab6fdf315bb4474e1d | exit:0 | capture:complete
         tdd: tests added after RED — InterruptionTests.test_clock_that_goes_back_between_the_writes_returns_no_request and three refusals in LaterModuleTests.test_lease_refuses_records_that_do_not_fit_and_writes_nothing; no frozen assertion changed
         open: retro-closure classification of recovery_operations, because its script is not on this base; validator and deferred suites not run except scripts/check-delivery-state.py; design text, plan status and architecture returned as deltas
         check: NEEDS WORK at e050ae11 — 0 critical, 2 important, 4 optional
         important F-01 — begin_publication does not reserve room for the settlement in the 4 MiB delivery record. A part with one obligation ID of about 4.18 million characters is accepted, the record then has exactly 4194304 bytes, and read-back with and without the part, recover and external integration all end with `delivery record exceeds byte limit`. A part that is one character longer is refused only at the second write and leaves the prepared attempt pending. The open effect can then be neither settled nor abandoned
         important F-02 — criterion AC-13 is partly met: with an active testing policy the session answers a guarded begin-publication beside a pending effect with only `reconcile the pending provider effect first`, without code, decision or operation key. The key is visible only in status. The design text names this limit, but the criterion has no exception
         optional: no test fails when a pinned helper that is not loaded is measured at its pinned place instead of beside the controller, although a request is then sent for a relocated helper. The code itself refuses it
         optional: no test fails when `repeated` in provider_pending ignores the key of the pending effect, or when an external integration of two pull requests settles at each of them. The code itself is right in both cases
         optional: the runtime is measured inside the shared provider-effects lock. With slow version probes another delivery is refused with a busy ledger after one second
         held: 600 random runs with crashes, faults, unusable grants, changed runtime and new plans, SIGKILL around each record write in three stages, and 8 races of 6 processes gave no doubled request. 116 session requests without the part gave the same answers and records as 9903dfd4. 33 of 38 mutants found, two of the other five are caught by a second guard. Digests recalculated
         not run: validator, shell lint and the deferred suites except scripts/check-delivery-state.py
         verification: review T-04 check none — unavailable
         repair: F-01 — part limit of 64 KiB before any write; Lease.write keeps settlement room while a guarded effect is open. Tests: RoomTests, PartShapeTests.test_part_above_its_size_limit_is_refused_before_a_write
         repair: F-02 — a guarded begin-publication passes the testing policy gate. Tests: three in SessionTests with testing policy or gate in the name
         repair: missing tests — relocated helper, second pending effect, external integration of two pull requests
         repair: red output — OUTPUT 59ac9e22aeaac90450a46ffeab0f5f5d | sha256:d149d878999f43fb0baada8b0e9704c98278dcb845185199b21514b71b1b3ff5 | exit:1 | capture:complete
         repair: green output — OUTPUT 2e67b6b6a0cbb84f4a4299f8921362c2 | sha256:c0d7ed9540603b863f939699adfdc77f6b17c1f28afc8ce6775329d67d7c357d | exit:0 | capture:complete (106 tests, no frozen assertion changed)
         recheck: F-01 and F-02 are resolved at 84b7de0a on Python 3.13 and 3.12, all 13 criteria are met and no critical or important finding is open
         recheck: the kept room is an upper limit in every measured case. With 12 pull requests settlement added at most 8099 of 60692 bytes, with long non-ASCII branch names at most 51505 of 439508 bytes, also after two earlier attempts. 330 random runs near the limit with crashes and reports gave no refused settlement
         recheck: 13 of 14 new mutants found, the other one concerns only an open record without a pending effect. 116 session requests without the part and 24 actions beside a pending effect with a testing policy answer as on 9903dfd4. Digests are derived values only. Validator, shell lint and the deferred suites except scripts/check-delivery-state.py not run
         Optional: Measure the runtime before the shared lock for provider effects is taken, so that a slow version probe does not make another delivery find it busy.
         verification: review T-04 check none — unavailable
  notes: replay: the commits were replayed onto the reviewed stack tip without a conflict, all their files are byte-identical with the reviewed ones, and 106 tests and the source guards pass there
  branch: feat/guarded-provider-requests
  base_branch: feat/verification-journal
  base_commit: 0f634f66c560e4ea4c27695d38a0dd5f5ac80f77
  commits: 343270d74c587835c2ebf1facd50dbda141307c9 test: never repeat a provider request without proof and permission, 0e0e2e7c23ff00ace44fa262cfed1339f6608757 test: return no request when the clock goes back, dda2fe0158714f2cb8cbe68eeb284fb3d318b0ae feat: guard provider requests across sessions, a6e02af4fcceb90dd47e3d151fcfe8a935946fb8 test: keep room to settle every guarded provider request, cdf2a10085d54724ac544674c48d2c480e723a30 fix: keep room to settle every guarded provider request, 5e93d9d923d8ea4bdb2aa9da0a1e2e6c248ab5c2 chore: update task records
  pr: none

T-05 | Resume projection | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — F-01 to F-05 are repaired, no open finding, optional proposals recorded
  target_files: scripts/recovery_resume.py, scripts/check-recovery-resume.py
  blocker: none
  notes: context-packet: implementer none — unavailable
  notes: written in an own detached worktree from b70689ab by order of the owner to work in parallel; its commits are replayed onto the reviewed stack tip
         tdd: unit — 93 tests, AC coverage 7/7 (contract level for the record, decision and projection shapes)
         tdd: red digest — AC-01 → OperationTests.test_stop_after_preparation_returns_the_last_reference_and_every_obligation, test_newest_reference_comes_first_and_an_unknown_one_stays_unknown; AC-07 → RepairTests (all); AC-11 → OperationTests.test_proof_for_one_role_leaves_the_equal_numbers_of_the_other_pending, test_proof_for_any_other_identity_leaves_the_operation_pending, test_identities_that_look_alike_stay_apart, CheckpointTests.test_equal_numbers_of_two_roles_stay_apart; AC-12 → OperationTests.test_settled_merge_leaves_no_effect_and_exactly_one_repair, test_pending_merge_with_one_repair_left_is_read_back_first; recovery-record → OperationTests.test_records_of_all_three_types_are_read_and_an_unknown_version_is_held, test_record_that_the_validator_refuses_is_held; recovery-decision → DecisionTests (all); resume-projection → ResultTests, OrderTests (all); edge → ArgumentTests, SourceDocumentTests, EffectTests, CheckpointTests, CoverageTests, RuntimeTests (all)
         tdd: pins that already pass — SourceTests (6 tests), output of the present checkpoint, repair and delivery status commands
         tdd: red output — OUTPUT d781bab8463832ec526ee754959778f9 | sha256:bbb72d8e06c297bda31f744de8946c910421f96e4c731bc37b2e519cbcb9b2d2 | exit:1 | capture:complete
         tdd: green output — OUTPUT 787b2557c1f35912e28285147c6879ef | sha256:5ea85180ee4727a6d7652182181bf95b1e619609e002e1f56da18ff9d6151923 | exit:0 | capture:complete
         tdd: tests added — 14 new tests for contradictory or lost documents, 11 of them seen failing first and 3 that passed at once (disputed later episode, higher ledger limit, lost or damaged document); one more input in EffectTests.test_effect_that_is_unreadable_or_has_another_key_is_held_and_shown; no expectation of the frozen 93 tests changed
         architecture: entry for recovery_resume.py returned as a delta, not applied
         tdd: command — python3 -I -B scripts/check-recovery-resume.py
  notes: context-packet: validator none — unavailable
         check: important F-01 — a lost earlier attempt is not noticed although the later record names it by its lineage and, for a provider, by its ordinal; with only the third provider attempt the result is submit instead of attempt_limit, and with a lost uncertain predecessor of a worker or check the open operation disappears, both without a hold
         check: important F-02 — a second worker without an answer is shown as none without a hold when the first one was finished on the manual route; reconcile gives superseded or no row for the first and manual-route without an event for the second; the rule looks only for a receipted first attempt, and no test covers it for the validator role
         check: important F-03 — a last ledger line that forbids a further attempt does not stop an offered one; eligible no, a refused provider or permission, and every final outcome give continue with one remaining repair without a hold, and an accepted or finalized episode with no used slot is taken over; criterion AC-07 is partly met
         check: 61266 changed document sets and 765 changed repair states compared with the full set, 750 reordered inputs with equal results, 72 real checkpoint documents and the real repair, delivery and coverage states accepted, 48 of 52 mutants found (3 of the others change nothing visible), 93 frozen tests kept with one more input; validator and deferred suites not run
         check: optional — module text does not name coverage left out as not_supplied, design asks for requests of open operations only although a verified-unapplied record needs one too, a saved provider retry deadline is not shown, an unknown delivery stage is accepted
         verification: review T-05 check none — unavailable
  notes: repair after the check
         tdd: red digest — F-01 → DecisionTests.test_attempt_whose_named_predecessor_is_missing_is_held, test_attempt_with_a_higher_number_than_the_saved_attempts_is_held; F-02 → CheckpointTests.test_later_worker_on_the_manual_route_without_a_report_is_read_back; F-03 → LedgerTests.test_every_other_pair_of_a_last_line_and_an_action_is_a_stop, RepairTests.test_last_line_that_forbids_the_action_or_needs_another_count_is_a_stop; optional → ArgumentTests.test_part_that_is_shared_too_often_is_refused_at_once, SourceDocumentTests.test_unknown_stage_of_the_delivery_is_a_hold, DecisionTests.test_row_shows_whether_the_caller_supplied_its_facts, test_submission_waits_for_the_saved_delay_of_the_provider
         tdd: pins that already pass — SourceTests.test_checkpoints_call_a_second_worker_complete_by_the_manual_work_of_the_first, LedgerTests.test_every_state_that_the_ledger_prints_is_believed
         tdd: red output — final tests against the module of bc466930, 48 failures in 9 tests — OUTPUT 800aadb1913b73addff90afecae7e5b8 | sha256:7c9dda6bb0db0b6e2330ccdfcb399355a1dd6eeed26a1b2cc033f5183a834a77 | exit:1 | capture:complete
         tdd: green output — OUTPUT 7d603bc0da4b4f7ae7eedff98ebce3f6 | sha256:9daa0b2b1b904046e8a643c09aae56a13427d5568b07286849bbb028bd8fdb87 | exit:0 | capture:complete
         tdd: 11 tests added, no line of the 107 earlier tests changed
  notes: context-packet: validator none — unavailable
         check: F-01, F-02 and F-03 are repaired for every case of the first check; no line of the 107 earlier tests changed
         check: important F-04 — a complete journal is held as attempt_missing when two roles or assignments ran the same check of one review; the journal numbers these attempts together, the view groups them by role and assignment; the hold stops all checks and new work of every later resume, and the launches of the other role are not counted
         check: important F-05 — two states that the ledger cannot print are still believed; closed, accepted with another detail and open offers a new episode, and eligible yes with a stop reason offers a repair, both without a hold
         check: 9097 changed document sets and 765 changed repair states, 750 reordered inputs with equal results, real checkpoint, repair and coverage documents accepted, 19 of 19 mutants of the new rules found; validator and deferred suites not run
         check: optional — module text does not name the limit of 1,000,000 values, 2000 attempts of one request take 7 seconds
         verification: review T-05 check none — unavailable
  notes: second repair after the check
         tdd: red digest — F-04 → DecisionTests.test_launches_of_one_check_count_across_roles_and_assignments, test_attempt_of_another_role_replaces_or_blocks_the_earlier_one, test_each_review_has_its_own_launches_of_a_check, test_workers_keep_the_count_of_their_own_role_and_assignment; F-05 → LedgerTests.test_believed_states_are_exactly_the_printed_ones, test_names_and_numbers_inside_a_line_have_the_form_of_the_ledger, test_damaged_name_or_number_is_noticed_in_every_line, test_every_other_pair_of_a_last_line_and_an_action_is_a_stop
         tdd: pins that already pass — DecisionTests.test_lost_launch_of_a_check_is_held_whichever_role_started_the_others, test_grant_counts_as_used_only_by_another_operation
         tdd: red output — final tests against the module of 7fa435a2, 8 failures — OUTPUT a1eb3221f9f83f07ed1967e6de9c6a8e | sha256:8eb63423dbf4826430a52c60580adb35a74af082de0a3a9f1a8ce6badfa42f26 | exit:1 | capture:complete
         tdd: red output — final tests while three unreal lines were still believed, 4 failures in 2 tests (LedgerTests.test_shortened_line_that_the_ledger_never_prints_is_a_stop, test_believed_states_are_exactly_the_printed_ones) — OUTPUT d3b82f896dd3d4edaa22300679756da2 | sha256:85e0c8fdd306390134ff035ac3f969d6c7f454f6627e375276d7adb411c16a24 | exit:1 | capture:complete
         tdd: red output — LedgerTests.test_names_and_numbers_inside_a_line_have_the_form_of_the_ledger against a copy whose 64-digit head admits every letter; the module itself was right and only the test was missing — OUTPUT 8a933980be9a0382b59f21570b8e800f | sha256:51de9dc4dde8c357f5c5117c8f37de8319a2b8c48d3cb7779d4f37d738af9645 | exit:1 | capture:complete
         tdd: green output — OUTPUT f24ad0f2f825849c851468c0fc0f967d | sha256:1b9de39d443ae4dd98e948bd57585cc842c81b46d5cf49d5968d7df0468ac2f9 | exit:0 | capture:complete
         tdd: 10 tests added; the helper LedgerWriter was wrong and is replaced, because it invented ledgers that the commands refuse (classified after a stopping cancellation, an accepted outcome with progress not-assessed, reasons hard-stop); it now follows every episode through the real commands
         tdd: 7 earlier tests corrected, expectations unchanged, reason for each: the test showed a line that the ledger cannot print — RepairTests.test_only_a_resolved_close_has_no_open_finding (closed, accepted, detail is now a finalized line; closed, resolved-outside, detail is now leaf-complete); with the full opening line instead of opened, contract: test_action_that_does_not_follow_the_last_line_is_a_stop, test_last_line_that_forbids_the_action_or_needs_another_count_is_a_stop, test_findings_of_an_episode_that_is_not_classified_are_unknown, test_leaf_with_one_unusable_status_is_a_stop, test_disputed_later_episode_does_not_excuse_a_lost_slot, test_count_that_grew_after_the_operation_is_no_contradiction
  notes: context-packet: validator none — unavailable
         recheck: F-04 and F-05 are resolved at 7b7dacae; the 7 corrected tests only replace lines that the ledger cannot print and keep their expectations
         recheck: 216 complete journals of the real journal module with up to three roles give no hold, and each of 3294 journals with removed rows is held whenever the loss can be seen; 746 printed ledger states from an own walk are all believed and none of 1444872 other combinations is
         recheck: 128 tests pass on Python 3.13 and 3.12, 9097 changed document sets without a new silent loss, 24 of 24 mutants of the changed rules found, limits and malformed input give ValueError or a hold in under 2 seconds; validator and deferred suites not run
         verification: review T-05 check none — unavailable
         Optional: shorten LedgerTests, because the quick command exceeds its target of 15 seconds; use another name for one of the two values called _ATTEMPT
  notes: replay: the commits were replayed onto the reviewed stack tip without a conflict, both files are byte-identical with the reviewed ones, and 128 tests pass there
  branch: feat/resume-projection
  base_branch: feat/runtime-pin
  base_commit: 9903dfd40d036155c498bc5675db15e148a7b4d2
  commits: d36351b91d0fe765c0bd2bc4526214e664825107 test: show a resumed coordinator everything that is still open, d1078c5ba3ef1111c070078904e477d90f660054 test: hold resumed work behind unusable or contradictory documents, e8e115736b68d3a282eaadc6cbb32eaad0d13748 feat: project the open work of an interrupted run, dec84366ac5bd5a9bc9b03ea89841ed2b299e501 test: show lost attempts and forbidden retries on resume, a4033b2a07b2a5f5ab2effdd8206cdc6a91939ed fix: show lost attempts and forbidden retries on resume, 3b5a9d025ae43c10748b46c587304534cdfaacff test: believe only repair states that the ledger prints, 3890eddf3952b2c20669c37b50803a12df2cf428 fix: count the launches of a check across all roles, 2044231067820dbfe27376df10764213b7d81f9a chore: update task records
  pr: none

T-06 | Opt-in route, manual guard and interruption tests | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — all 11 criteria hold after four repairs, no open finding
  target_files: scripts/recovery.py, scripts/check-recovery.py, rules/contract-checkpoint-manual.md, workflows/spec-run.md, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md, docs/VERIFIED-RECOVERY.md, docs/README.md, docs/USAGE.md, docs/reference/commands.md, docs/reference/manifest.json, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, scripts/check-controller-step.py, scripts/check-lint-instructions.py, scripts/check-context-pack.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 57 tests in scripts/check-recovery.py and 2 extended tests in scripts/check-run-tests.py, AC coverage 11/11 (contract and smoke level for guide, rule and workflow text)
         tdd: red digest — AC-01 → InterruptionTests (all), ProviderTests.test_request_that_was_interrupted_at_each_write_stays_visible_and_is_sent_once; AC-02 → CheckTests.test_unchanged_published_check_is_reused_without_a_start, InstructionTests.test_reused_check_still_leads_to_the_independent_review; AC-08 → UnavailableTests.test_missing_part_gives_no_decision_and_keeps_the_open_operation, InstructionTests.test_missing_decision_leads_to_the_guard_by_hand, test_guard_stops_an_ambiguous_action_and_names_it, test_guard_keeps_the_limits_of_the_helper; AC-12 → QuotaTests.test_lost_merge_is_settled_after_the_quota_with_one_repair_left; AC-14 → UpgradeTests.test_new_worker_from_a_moved_installation_gets_no_reuse_and_no_start, ProviderTests.test_changed_profile_stops_every_start_and_keeps_the_read_back; recovery-journal → CheckTests.test_saved_result_is_returned_only_while_inputs_and_policy_hold, WorkerTests (all), UnavailableTests.test_unusable_journal_or_mode_gives_no_decision; provider-recovery → ComparisonTests.test_enabled_and_disabled_path_give_the_same_delivery; resume-projection → ResumeTests (all); recovery-record → ProviderTests.test_records_of_all_writers_join_under_the_one_pin; recovery-decision → InterruptionTests (all), ProviderTests.test_unapplied_request_needs_a_new_grant_in_every_part, InputTests.test_decide_prints_the_decision_and_its_exit_code; runtime-pin → PinTests (all), ProviderTests.test_records_of_all_writers_join_under_the_one_pin; edge → SwitchTests, InputTests, UnavailableTests, GuideTests (all); registration → DeliveredDefinitionTest.test_list_prints_the_initial_units_in_order, test_units_match_the_initial_commands
         tdd: pin that already passes — SecondLookTests.test_probe_without_a_valid_answer_at_the_second_look_starts_nothing, present behavior of the journal
         tdd: red output — OUTPUT c904aeaa480df77dca9ca6dcc7b632c3 | sha256:defadf8c3dc25e737846c3fce1c34a2741e0084a6c107223172e26cce57d9491 | exit:1 | capture:complete
         tdd: green output — OUTPUT 51d907b7d1aab65336d66091d96b88cc | sha256:b7ac33d314b5c32d4488292696e93c91c247a6245aa5cf0c92c21e5c941e3ad0 | exit:0 | capture:complete
         tdd: tests added after RED — WorkerTests.test_check_operation_is_not_settled_by_hand, ProviderTests.test_open_request_is_not_settled_by_the_command, ProviderTests.test_request_of_another_task_is_not_asked_about, ResumeTests.test_grant_that_another_operation_used_permits_nothing, InputTests.test_text_that_is_no_unicode_still_gives_one_object; more assertions in PinTests.test_nothing_starts_without_a_usable_pin and GuideTests.test_every_limit_is_named; read-only status commands start once for equal arguments and task files; no frozen assertion removed or weakened
         31 of 33 defects found in a copy of the real code; the two others (count of input changes in a resume request, output of raw Unicode) have no known visible effect; suite 29 to 31 s at a load of about 14, CPU time 25 s
         open: classification of recovery_operations in scripts/check-retro-closure.py, which is not on this base; architecture rows, file count and lock paragraph returned as deltas; validator and deferred suites not run
  notes: context-packet: validator none — unavailable
         check: important F-01 — `resume` reports a delivery as never started although its record with an open request exists; it happens when the delivery directory cannot be listed (mode 0 or a file in its place) and when `spec_path:` has another form of the same path (`./`, absolute, doubled slash); only `delivery_missing` for the provider role is shown and the open request, its reference and obligations are absent; AC-01 is partly met; the controller still holds the request
         check: important F-02 — the guard for external effects calls an action ambiguous when "the helper is unavailable or" the live state is unclear, while the description needs both; read literally it stops an ordinary first push on the manual route, also with the switch off, and no line permits a first action without an earlier one
         check: important F-03 — the guard needs a grant of the owner for each repetition on every route; `contract-delivery → ## Protected publication` retries a proven transient failure up to three times under the live delivery, `contract-parallel-intents` retries under current gates, and `/spec-run` step 4.5 publishes after a proven absence; the rules contradict each other with the switch off
         check: important F-04 — the choice of the documents for `resume` is not proven; changes of the abandoned, moved or repeated delivery, of the newest classification, of the leaves named only by checkpoints, and of the repair policy option leave all 62 tests green, as do following a link to a valid pin and reporting a lost pin race as saved
         check: optional — `pin` with a linked parent directory gives `not-saved` while the other actions read such a path; the settle example gives `revision-conflict` when it is run again, because its time is new, and the guide does not say so
         check: 62 tests and 5 definition tests pass, documentation and instruction checks pass, 5454 changed inputs without a wrong exit code or repeated value, 6 races of 6 processes with one permission each, guide run three times, 24 defects tried in a copy, 12 not found, 1 of them without an effect; validator, deferred suites and Python 3.12 suite not run
         verification: review T-06 check none — unavailable
         repair: F-01 to F-04 repaired, tests first (21 failures and 20 errors before the code, 12 of the errors from the clean-up of one new test, which was corrected); 83 tests pass on both Python versions
         tdd: test amended — InstructionTests.test_guard_stops_an_ambiguous_action_and_names_it — replaced by six tests of the four cases and the current grant, because it accepted the wrong meaning of F-02
         tdd: test amended — GuideTests.test_examples_work_as_they_are_written — the settle example runs a second time and has to return the same record
         tdd: repair green output — OUTPUT 77bb41e450ab0d53357bdc34fc8da66d | sha256:859c1a914c65286bb696352609e4a443c9ad2a7bd801283bf6ab89d25c6e20ea | exit:0 | capture:complete; the rule was shortened afterwards and its tests ran again
         recheck: F-02, F-03 and F-04 are resolved at b53c4743; F-01 is resolved for closed, replaced and linked places and for every other form of the path
         recheck: important F-01 remains for one case — a `spec_path:` that reaches the specification through a link, as a linked file or below a linked directory of the work tree, still gives `delivery_missing` for the provider role, and the open request is not shown; `specification_of` takes the named path below the root and never compares it with its physical path
         recheck: 83 tests and 5 definition tests pass, 5454 changed inputs without a wrong exit code or repeated value, 18 of 19 defects found, 45 real task states read without a changed leaf list or closed directory, guide run three times; validator, deferred suites and Python 3.12 suite not run
         Optional: no test fails without the walk over all task directories in `is_readable_task`; the guard does not say that a different action after an applied one on the same target, such as a merge after a retarget, is a first action
         verification: review T-06 check none — unavailable
         repair: last case of F-01 repaired, tests first (6 failures and 2 errors before the code); a `spec_path` through a link below the root now gives `delivery_refused`; the guide names the link; 86 tests pass on both Python versions
         repair: the walk over all task directories stays and has a test, which fails for three closed directories without it; the guard names another kind of action after an applied one as a first action, rule at 700 of 700 words
         tdd: second repair green output — OUTPUT 8cb989ddc86e3f29f48a62fb1436dec0 | sha256:5545a2e3f6dce87ce43dc415505b903207cfb275423935a3fa0e66d778d852d7 | exit:0 | capture:complete
         recheck: the linked file and linked directory of F-01 are resolved at 5972a334, and the shortened guard keeps every permission, stop and limit
         recheck: important F-01 remains for one form — a `spec_path:` that is a link loop, such as `loop.md` pointing to itself, gives `delivery_missing` for the provider role beside an open request, although the guide promises `delivery_refused` for a path that cannot be read; the resolved path of a loop is the loop itself, so the comparison in `specification_of` accepts it
         recheck: 86 tests and 5 definition tests pass, 24 forms of the path on Python 3.13 and 3.12 without an exception, 4 of 4 defects found; validator, deferred suites and the whole suite on Python 3.12 not run
         Optional: the guard names another kind of action after an applied one, but not a further push of new commits to the same branch
         verification: review T-06 check none — unavailable
         recheck: F-01 is resolved at a01a5a34, link loops included; no open finding
         recheck: 86 tests pass on Python 3.13, 24 forms of the path and 3 link loops without an exception or a hidden request on Python 3.13 and 3.12; validator, deferred suites and the whole suite on Python 3.12 not run
         Optional: name the hard link as a limit in the guide; name a further push of new commits in the guard
         verification: review T-06 check none — unavailable
         closure suite: the lease stub uses the real `merge_recovery`; `recovery_operations` is classified from a real delivery that guards all five requests; 165 tests pass
         open: `scripts/retro_closure.py` reads no guarded attempt, so a complete record with an open, foreign, misfiled or missing attempt stays `complete`; a check is proposed to the orchestrator, the script is unchanged
         repair: documents only, text tests first — exit code 0 of `check` is usable evidence and not a passed check, forms of `command_status`, compiled files below a pinned directory, settlement before an earlier release, limits of the closure proof and of a hard link
         open: the check of guarded attempts in `scripts/retro_closure.py` was taken back as off-limits and is saved outside the repository for a follow-up change
  branch: feat/verified-recovery-command
  base_branch: feat/guarded-provider-requests
  base_commit: 5e93d9d923d8ea4bdb2aa9da0a1e2e6c248ab5c2
  commits: 9a91cfd1267df7df9b517e858c04b5426f990fc2 test: resume interrupted work behind one switch, 046639fa89e6f53992453a45cf4c651edd29393a test: settle only workers by hand and name the missing pin, 842ed80d0a5cab112cf38ab9c3787240c065baf2 feat: resume interrupted work behind one switch, b837dd392036e0f45b2d0e8476f2a586dcb0a3e5 test: never take an unreadable delivery for an absent one, b53c47439792a5a6641dd400b3334ad0e869896d fix: never take an unreadable delivery for an absent one, 657a69dd0554e5dc04119cff0b0383568dcdf586 test: stop when a specification is named through a link, 5972a3344966c967ca4b9d2cc19cf25e8c2b16f1 fix: stop when a specification is named through a link, b137ec4b8bd5b0d11d585dc3f2c9c41986882feb test: stop when a specification path is a link loop, a01a5a341f7f078b1e231a07d34539de751eebc5 fix: stop when a specification path is a link loop, 320cde8a65032c8a0577cdb76bf20775cedc7cb1 chore: update task records, 5a6f3713234d08fc3fd38634eb0cc4254e5f6187 Merge branch 'main' into feat/verified-recovery-command, f35a56ebe34dfd3c9f29a64b3918bd51a466ab4e test: tell usable evidence from a passed check and guard a finished delivery, 26fbf757d98e1ccbda449d21e3aeeae90ab56bab docs: state that exit code 0 of a recovery check is no passed check, 19ef36de7db941125605480bdaf605b6d48f212e test: admit the recovery instructions in the closed instruction lists, 2f7aeebdc547979da9b658cadb370fcf76161d05 docs: record the validated verified recovery
  pr: none

## Execution Report
- T-01: reviewed — recovery record and the one decision, final independent verdict DONE
- T-02: reviewed — runtime pin and its measurement, final independent verdict DONE
- T-03: reviewed — private journal with guarded checks, repairs of the first check, final independent verdict DONE
- T-04: reviewed — guarded provider requests in the delivery controller, final independent verdict DONE
- T-05: reviewed — read-only projection of a resumed task, two repairs, final independent verdict DONE
- T-06: reviewed — optional command, manual guard and guide, repairs for the choice of the delivery document, final independent verdict DONE

Completed 6, blocked 0, deferred 0, not reached 0. No composite.
spec-run: proposals retained for post-delivery review; no application. Proposals that a repair settled are marked in their sections.
Deferred to the single final run of the specification: full contract validator, both Python versions of the new suites, and all delivery, cleanup, finalization, instruction, guard, inventory, packet, capture, deployment and test runner suites on the final revision.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Interface recovery-record — validate_record accepts exactly schema version 1 of kind recovery_operation, operation_key hashes all six identity fields, and transition moves a record by expected revision so that equal repeats return the saved record and an applied record never changes. | PASS: `validate_record`, `operation_key`, `transition`. RecordShapeTests, IdentityTests, TransitionTests. Own run: an equal settlement repeats the saved record, another state for an applied record is `revision-conflict` |
| Interface recovery-decision — decide returns the first matching row D1 to D12 as reuse, rerun or stop with reason, next action, reference, operation key, submission permission, read-back permission and review scope, from supplied facts only. | PASS: `decide`, `_judge`. CombinationTests compare every combination with the recorded rows. Own run: D1, D3, D4, D6, D8, D9, D10, D11 and D12 seen through the command or the session |
| Interface runtime-pin — create_pin records helper, rules, profile, tools and harness once, and measure(pin, probe, loaded) returns unchanged, changed or unknown with the pin digest and every difference without writing to the pin. | PASS: `create_pin`, `measure`. PinTests, DifferenceTests, DirectoryTests. Own run: five callers at once leave one pin, changed profile gives `runtime_changed`, another release is `pin-exists`, the pin file keeps its bytes |
| Interface recovery-journal — prepare_operation saves the intent before any process starts, run_check calls the verification helper only as decided, and list_operations returns the latest valid revision of each operation while conflicting bytes stay in quarantine. | PASS: `prepare_operation`, `run_check`, `list_operations`, `_quarantine`. JournalTests, WriterTests, InterruptionTests. Own run: eight coordinators give one permitted start, a killed check is found and counted. Quarantine was not reproduced by an own run |
| Interface provider-recovery — the optional recovery part of begin-publication, confirm-unapplied, reconcile-publication and recover uses the recorded signatures and keeps recovery_operations in the delivery record together with the pending effect, and the fake receiver reports every submission and effect with its ID. | PASS: `begin_publication`, `save_attempt`, `settled_attempt`, `Lease.merge_recovery`, `FakeReceiver`. SubmissionTests, SettlementTests, SessionTests, ReceiverTests. Own run with session processes: 2 submissions and 1 effect, the saved keys equal the answers |
| Interface resume-projection — project returns schema version 1 of kind recovery_resume with operations, last verified references, open obligations, repair slots, holds, ordered next actions, input digest and authorizes_retry false. | PASS: `project`. ResultTests, OperationTests, RepairTests, OrderTests. Own run: open worker, check and request are shown with reference, obligation and read-back, `authorizes_retry` is false |
| No worker, check or provider request starts before its intent is durable, and an operation with an unknown outcome is never repeated. | PASS: `save_intent`, `save_attempt`, `prepare_operation`. InterruptionTests of the journal, provider and command suites. Own run: after a killed session and a killed check no second start or request was given before proof |
| A new submission needs authoritative nonapplication, a valid submit grant that no earlier attempt used, an unchanged runtime and an attempt left. No projection, cache or report supplies any of these. | PASS: `_permission_stop`, `decide_attempt`. test_submission_needs_every_condition_at_once, test_second_request_needs_nonapplication_and_a_new_submit_grant. Own run: used, missing, expired grant and missing or changed runtime are refused. A resume output, an operation row, a saved record and an answer are refused as grants |
| A stop keeps the pending intent and its exclusion, returns its operation key and leaves read-back possible under its own grant. | PASS: `RecoveryStop`, `stop_open_attempt`. test_changed_runtime_stops_the_request_and_never_the_read_back. Own run: with a changed runtime the key is returned, abandonment is refused and the read-back settles |
| Evidence counts only for the full identity, target and request that it names. | PASS: `_evidence`, `_grant_problem`, `settled_attempt`. test_proof_for_any_other_identity_leaves_the_operation_pending, test_grant_counts_only_for_its_project_target_and_policy. Own run: a read-back grant for another target and older evidence settle nothing |
| Only the verification helper authorizes reuse. Every reuse still needs an independent review, and an old receipt is never given a stronger claim. | PASS: `carry_out` calls `scoped-verification.py run --reuse`. ReuseTests, test_receipt_from_before_the_journal_stays_and_leads_to_a_fresh_run. Own run: reuse without a launch says `independent_review: required` |
| Used repair slots, provider attempts and check launches never decrease across a resume. | PASS: `launches`, `attempts_of`, `_strictest`. test_three_attempts_are_the_limit_over_sessions_and_a_new_plan, test_two_states_of_one_leaf_keep_the_higher_count. Own run: attempt number 2 after two killed sessions and a new plan, a spent repair slot stays spent in repeated resumes |
| Without the new part or switch every existing command, delivery action and record keeps its behavior and format. | PASS: PresentBehaviorTests, ComparisonTests, SwitchTests. Own run: ten answers of the session and the bytes of the delivery record equal those of the base revision, five other switch values change no file |
| Equal frozen inputs give equal decisions and evidence references for any list order. Tokens, sizes, times and costs never cause reuse or a retry. | PASS: `_without_order`, `_canonical`. test_equal_documents_give_the_equal_result_in_any_list_order, test_measurements_change_no_decision |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 — Given an interruption after preparation, when evaluated, then the last verified intermediate reference and open obligations are recoverable. | PASS: InterruptionTests and ProviderTests of `scripts/check-recovery.py`. Own run: worker lost after `prepare`, two resumes show `commits/test` and the open obligation |
| AC-02 — Given a valid published check and unchanged inputs under project permission, when evaluated, then the check is reused and independent review still runs. | PASS: test_unchanged_published_check_is_reused_without_a_start. Own run: two further reviews reuse the check, no launch, `independent_review` is `required`. The workflow text keeps Step 4.4 |
| AC-03 — Given an unchanged target with changed dependency, policy, runtime, command or requirement, when evaluated, then a safe authorized check reruns within the two-launch limit even if tokens were cached, otherwise review blocks without a verdict. | PASS: test_every_changed_input_starts_one_fresh_check_within_the_limit, test_each_changed_field_runs_the_check_again_within_the_launch_limit. Own run: a changed ignored file at the same HEAD starts one fresh check, a changed profile starts none |
| AC-04 — Given a damaged artifact or new risk, when evaluated, then reuse is refused and review expands, blocking without a verdict if the launch limit or uncertain prior execution prevents a safe check. | PASS: test_damaged_receipt_leads_to_a_fresh_run_with_full_scope, test_new_risk_refuses_reuse_and_widens_the_review. Own run: a shortened receipt gives `receipt_damaged`, a fresh run and scope `full`, new risk also gives scope `full` |
| AC-05 — Given a crash after intent but before a known outcome, when evaluated, then no request is repeated until authoritative evidence establishes nonapplication and retry permission. | PASS: InterruptionTests of the provider suite. Own run: session killed after the request, then four further requests refused. The next one came only after the read-back with its own grant and a new submit grant |
| AC-06 — Given a lost reply after a successful external write, when evaluated, then the receiver observes a single effect and the saved receipt is reconciled. | PASS: test_lost_reply_is_settled_once_and_a_repeat_writes_nothing. Own run: lost reply of an applied merge, 1 effect at the receiver, record `applied` |
| AC-07 — Given an exhausted local repair budget without authorized escalation, when evaluated, then the coordinator stops with the original spent slots and unresolved findings. | PASS: test_spent_slot_without_escalation_stops_with_its_finding. Own run with a real ledger closed as `exhausted \| local`: decision `stop`, 1 of 1 local slots used, `remaining` 0, finding T-01/F1 shown, ledger unchanged |
| AC-08 — Given an unavailable helper and an ambiguous prior action, when evaluated, then the manual route stops without issuing the action. | PASS: UnavailableTests, InstructionTests. Own run: without a module exit code 3 and `part-unavailable`, no decision. The rule names push and pull request creation. That a coordinator follows the text cannot be run |
| AC-09 — Given a refreshed check whose dependency changes again, when preparing the verdict, then no third launch occurs and the review records a blocker. | PASS: test_second_input_change_blocks_every_launch, test_changes_count_for_the_review_and_launches_for_each_check. Own run: second change of an ignored file gives the blocker `inputs_changed_again` and no launch |
| AC-10 — Given a verified-unapplied operation with expired permission, when resumed, then the receiver sees no additional submission. | PASS: test_five_sessions_without_a_valid_grant_send_nothing. Own run: settled as unapplied, expired grant gives `grant_expired`, the receiver count stays 1 |
| AC-11 — Given identical attempt and operation numbers for two roles, when one role supplies proof, then the other role remains pending. | PASS: test_proof_for_one_role_leaves_the_record_of_the_other_role_pending. Own run: equal attempt and operation numbers for implementer and reviewer, the settled implementer leaves the reviewer pending |
| AC-12 — Given an applied merge with lost response and one repair left, when quota returns under valid authority, then read-back establishes the merge with no new request and one remaining repair. | PASS: test_lost_merge_is_settled_after_the_quota_with_one_repair_left, which was run here. Own runs cover the lost merge and the ledger with one slot left separately |
| AC-13 — Given an expired action grant after interruption, when resumed, then no new write occurs and the operator receives the pending operation key. | PASS: test_expired_grant_returns_the_pending_key_and_read_back_stays_possible. Own run: refusal with `operation_key`, record bytes unchanged |
| AC-14 — Given an unchanged manifest after upgrade and a relocated helper or changed loaded profile, when a new worker resumes, then reuse and mutation stop, the pending intent survives and independently authorized reconciliation remains possible. | PASS: UpgradeTests, test_changed_profile_stops_every_start_and_keeps_the_read_back. Own run: a changed profile stops worker, check and request, the intent stays and the granted read-back settles it. A moved helper only by the suite |

### Off-limits
| Constraint | Status |
|---|---|
| No new transaction coordinator, blanket permission to retry, change to provider authority or expansion of concurrent repairs. | PASS: attempt limit, authority checks and repair code are unchanged in the diff. The part adds conditions after all present checks |
| No change to the format, output or behavior of checkpoint records, verification receipts and review records, repair ledger entries or delivery actions without the new part. | PASS: `controller-step.py`, `repair-episode.py` and the verification helper are not in the diff. Own comparison of the delivery session with the base is equal in answers and record bytes. The suites of these helpers are pending the final run |
| No stronger claim for an existing receipt, no restored repair attempt and no repeated request after an unknown outcome. | PASS: old receipts lead to a fresh run, slots only grow, unknown outcomes stop. Own runs as above |
| No change to workflows/deliver-spec.md, scripts/delivery_closure.py or the retrospective event modules, which another specification owns. | PASS: none of these files is in the diff at 26fbf757. `scripts/retro_closure.py` and `scripts/check-retro-observer.py` are equal to the base byte for byte |
| No direct provider request outside the delivery controller and no new transport code. | PASS: `recovery.py` starts only local status commands and the verification helper, requests come from the controller. No transport code in the diff |
| No network, live data, paid run, publication, deployment or edit of installed copies. | PASS: suites and own runs were offline with disposable repositories. No installed copy is in the diff |
| No change to the frozen validator inventory, its baseline or its check identities. Only reviewed digests of changed sources are refreshed. | PASS: only digests and line numbers of changed sources differ in the amendment, the exceptions, the guard and the oracle. The digests of amendment, exceptions and `delivery_state.py` were recalculated and match. The result of the validator is pending the final run |

### Check Findings
- Checked at 26fbf757 (six files changed since 5a6f3713, none of them a program of the feature). No check that was run failed. At 26fbf757, Python 3.13: command 88 tests, closure proof 165, observer 171, DeliveredDefinitionTest 5, `lint-instructions.py` and `gen-docs.py --check` exit 0. At 5a6f3713, with unchanged programs and suites: decision 97, runtime 92, records 92, provider 106 and resume 128.
- Own runs: the examples of the guide in order in a new repository, one interrupted task with 46 checks through real processes, a guarded delivery with five killed sessions, abandonment after a refusal, the ordinary route against the base, three guarded deliveries through finalization and closure with the closure proof of 5a6f3713 (`complete` each), and an exhausted repair.
- Knowledge deltas: all anchors are present, both replaced sections equal the live record, and only the count line and the lock paragraph change. The count 208 equals the tree. The decision record row follows 0074.
- Own runs at 26fbf757: `command_status` as `exit` 0 and 3, `signal`, `start-error` and `null`, a failing check that was reused, compiled files before and after the pin, a hard link to the specification, and a settlement by a session of the base. All agree with the guide. `aborted` was only read in the code, because the supported direct mode never returns it.
- `scripts/check-retro-closure.py`: the diff only adds, no assertion was removed or loosened. The new field is free of comparison in the table, and the guide names that as a limit. Some reasons in the table are inaccurate, see finding 5 of the code review.
- The final run on `26fbf757`, with the three corrected suites and the contract validator on `19ef36de`, passed: contract validator (1010 passed, 0 failed, 2 skipped), both Python versions of the new suites, all delivery, cleanup and finalization suites, instruction lint, context tiering, deployment, inventory and guard suites. The packet, capture, scoped verification and finalization record suites failed in one test each, which compares the file count in the architecture record. See `### Failed attempts`. `run-tests.sh` supports only Linux and was not run, its own suite passed. See `## Final Verification`.

verification: review task contract none — unavailable

## Code Review

### Findings
1. ~~important~~ **resolved at 26fbf757** — `docs/VERIFIED-RECOVERY.md`, Actions and Run or reuse a check, and `workflows/spec-run.md`, Verified recovery. A check whose command fails gives exit code 0, and no text named `command_status`.
   - Evidence: both texts now say that exit code 0 is usable evidence and not a passed check, and that a nonzero `code` is a finding. Own runs through the command: `exit` 0 and 3 give exit code 0 and `current`; `signal` 15 gives exit code 1, `launch_uncertain`, and the next call of the review starts nothing; a missing or broken `bash` gives `start-error` with this blocker; a killed helper and a stop give `null`. A failing check with a published finding was reused with `code` 3, exit code 0 and no start. `aborted` was read in the code: it is no evidence, and only the unsupported capture mode returns it.
2. ~~optional~~ **resolved at 26fbf757** — `scripts/retro_closure.py`. The started change is withdrawn.
   - Evidence: `retro_closure.py` and `check-retro-observer.py` equal the base byte for byte. The guide names the limit, which matches the own run at 5a6f3713 (open or damaged attempts beside a finished delivery are proven as `complete`, real guarded deliveries correctly). The last description amendment records the withdrawal and the follow-up. That amendment is still uncommitted in `state.md`.
3. ~~optional~~ **resolved at 26fbf757** — `docs/VERIFIED-RECOVERY.md`, Pin the runtime. Compiled files of a delivery session stop later steps.
   - Evidence: own run with a pinned copy: the session with `-B` and with `PYTHONDONTWRITEBYTECODE=1` leaves the pin valid, without both the next check stops with `runtime_changed`, and after the removal of the added `__pycache__` the old pin fits again. A check through the command adds no compiled files.
4. ~~optional~~ **resolved at 26fbf757** — `docs/VERIFIED-RECOVERY.md`, Rollback. A session of an earlier revision leaves the attempt `uncertain` for good.
   - Evidence: the guide now asks to settle open guarded requests first. The repeated run with a session of 2018971f confirms the stated reason: pending effect settled, attempt `uncertain`, both forms of the read-back refused.
5. optional — `scripts/check-retro-closure.py`, table `UNCOMPARED`, rows `recovery_operations.#.*`. Two shared reasons are not true for all their fields. No assertion and no result depends on them.
   - Evidence: `expected_effect` has the reason "the caller of the request gives it", but `prepare_attempt` computes it from the operation. The rows of kind `HISTORY` say that the pull request, the refused request or the attempt itself repeats the value. In the real record `prepared_at` has no equal value anywhere, and `pin.value.release`, `identity.project_id` and most of `snapshot` are equal only in other attempts, because the caller or the measurement gave the same value again. No test checks a claim of kind `HISTORY`.
   - Expected: name the computed digest for `expected_effect`, and give these fields the kind `ONCE` or a true reason.

### Summary
Open: 0 critical, 0 important, 1 optional (finding 5). Resolved: findings 1 to 4. Reviewed at 26fbf757, first review at 5a6f3713. No doubled effect, false reuse, lost evidence or assumed permission was found. Two and more coordinators, killed processes, changed runtime, base and inputs, linked and damaged state, oversized input and other switch values ended in a safe stop. Journal, pin and delivery record are readable by their user only. Registrations, their order, the script index, the documentation links and the digests of the source guard agree. The readers of the delivery record in finalization, closure proof, abandonment and resume keep the saved attempts. The worktree cleanup command was read and not run. No mutation run was made in this review.

verification: review task review none — unavailable

## Issue List

The numbers are those of the findings in the code review. Findings 1, 3 and 4 were repaired in the still open last leaf before this decision, and the independent reviewer of the whole task checked the repair. No separate fix task was needed.

### Approved
None

### Deferred
1. Say that exit code 0 of a check means usable evidence and not a passed check
    Reason: resolved before the decision, important. Guide, workflow step and two tests are in f35a56eb and 26fbf757, and the recheck confirmed them.
2. Keep the closure proof of the finalization events unchanged in this task
    Reason: withdrawn as a fix. The change was taken back before any commit, because the Off-limits exclude these modules. The guide names the limit, and the repair is a separate follow-up change.
3. Name the delivery session as a program that changes a pinned directory
    Reason: resolved before the decision, optional, in 26fbf757.
4. Settle open guarded requests before an earlier release is used
    Reason: resolved before the decision, optional, in 26fbf757.
5. Correct two shared reasons in the table of values that the closure suite does not compare
    Reason: deferred, optional. Two explanations in a test table are inexact, and no assertion or result depends on them. It fits into the follow-up change of the closure proof.

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Improvement Proposals (T-01)

### Do Now
- Test that every documented reason of a runtime difference is accepted. Removing `target_missing` from the accepted reasons leaves all tests green, and a documented measurement would then be refused.

### Do Later
- Let the journal count launches for one check of a review, not for all checks of the review together. Otherwise the first request of a second check has a counted launch without a record or receipt and stops with `launch_uncertain`.

### Optional
- Refuse impossible revisions, for example a prepared record at revision 9 or an applied one at revision 1. Left out of the repair on purpose.

## Improvement Proposals (T-02)

### Do Now
None

### Do Later
None

### Optional
- Measure the runtime suite on an idle machine and shorten its fixed waits if it stays above the target of 5 seconds. Under a load average near 30 it took 6.7 to 8.8 seconds with about 2.5 seconds of CPU time.
- Give the validators that the runtime module imports from the decision module names without an underscore, because two modules now depend on them.

## Improvement Proposals (T-05)

### Do Now
None

### Do Later
None

### Optional
- Shorten LedgerTests. The whole suite needs about 28 seconds of processor time, and the quick command has a target of 15 seconds.
- Use another name for one of the two module values called `_ATTEMPT`. The first is a part of the ledger table, the second replaces it later and reads checkpoint attempts.

## Improvement Proposals (T-03)

### Do Now
- Test a probe that gives no valid answer at the second look before a reuse. Without the handling of ValueError in `is_reusable` all tests stay green, and the call would then end with an error and leave an open operation.

### Do Later
- Let the verification helper report the recorded fact of the start for every error after the check. It now gives `started: false` for a ValueError there, and each caller has to know which codes prove nothing.

### Optional
- State in the module text that an ordinary check with a grant is judged without it, but saves it as used. A research request with the same grant is then refused.
- An overlong task path makes the helper answer `state-unreadable` before the start, and the review then stops as uncertain although nothing ran. Refuse such a path as a bad argument.

## Improvement Proposals (T-04)

### Do Now
None

### Do Later
None

### Optional
- Measure the runtime before the shared lock for provider effects is taken, so that a slow version probe does not make another delivery find it busy. The present limit is named in the design and in the module.

## Improvement Proposals (T-06)

### Do Now
None

### Do Later
None

### Optional
- Accepted limit: a hard link to a specification has its own physical path, so `resume` shows `delivery_missing` for it. Git does not keep hard links. Name this in the limits of the guide.
- Name a further push of new commits to the same branch in the guard for external effects. It is a first action too, and nothing in the present text stops it.

## Deferred
- Correct two shared reasons in the table of values that the closure suite does not compare — optional, no requirement or criterion depends on it. [source: issues]

## Final Verification
verification-record: {"observed_at": "2026-12-31T02:02:50Z", "source_tips": {".": "19ef36de7db941125605480bdaf605b6d48f212e"}, "provenance": "Independent task-wide reviewer for the contract and code. The orchestrator, who wrote no implementation or test, ran the commands once. The suites ran on 26fbf757d98e1ccbda449d21e3aeeae90ab56bab, and only three files of tests changed after it. Instruction lint, two guards and the three changed suites were repeated on the source tip, and the contract validator ran only there. See Failed attempts.", "coverage": "The complete change on macOS with Python 3.13.18, the six new suites also with Python 3.12. Only result lines of the combined output are kept as stdout. Not covered: Linux, Python 3.11, scripts/run-tests.sh, which supports only Linux, a power loss, live data, a real provider, tests/golden-runs.py and the private hygiene patterns. Four more suites ended with one failed test each and are listed below under Failed attempts, not here.", "commands": [{"argv": ["python3", "-I", "-B", "scripts/check-recovery-decision.py"], "exit_code": 0, "stdout": "Ran 97 tests in 2.376s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-recovery-decision.py"], "exit_code": 0, "stdout": "Ran 97 tests in 2.450s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-runtime.py"], "exit_code": 0, "stdout": "Ran 92 tests in 6.181s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-recovery-runtime.py"], "exit_code": 0, "stdout": "Ran 92 tests in 5.998s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-records.py"], "exit_code": 0, "stdout": "Ran 92 tests in 40.380s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-recovery-records.py"], "exit_code": 0, "stdout": "Ran 92 tests in 38.810s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-provider.py"], "exit_code": 0, "stdout": "Ran 106 tests in 25.110s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-recovery-provider.py"], "exit_code": 0, "stdout": "Ran 106 tests in 23.179s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery-resume.py"], "exit_code": 0, "stdout": "Ran 128 tests in 35.101s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-recovery-resume.py"], "exit_code": 0, "stdout": "Ran 128 tests in 36.123s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-recovery.py"], "exit_code": 0, "stdout": "Ran 88 tests in 41.559s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-recovery.py"], "exit_code": 0, "stdout": "Ran 88 tests in 39.020s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-closure.py"], "exit_code": 0, "stdout": "Ran 165 tests in 34.093s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-retro-observer.py"], "exit_code": 0, "stdout": "Ran 171 tests in 47.119s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-phase-finalize.py"], "exit_code": 0, "stdout": "Ran 198 tests in 102.534s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-safety.py"], "exit_code": 0, "stdout": "Ran 30 tests in 28.628s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-workflow.py"], "exit_code": 0, "stdout": "Ran 103 tests in 111.137s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-worktree.py"], "exit_code": 0, "stdout": "Ran 67 tests in 253.940s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-closure.py"], "exit_code": 0, "stdout": "Ran 23 tests in 7.076s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-cleanup.py"], "exit_code": 0, "stdout": "Ran 60 tests in 227.547s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-integration.py"], "exit_code": 0, "stdout": "Ran 73 tests in 346.665s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-handoffs.py"], "exit_code": 0, "stdout": "Ran 71 tests in 145.229s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-state.py"], "exit_code": 0, "stdout": "Ran 66 tests in 47.517s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-workflows.py"], "exit_code": 0, "stdout": "Ran 21 tests in 1.115s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-workspace.py"], "exit_code": 0, "stdout": "Ran 91 tests in 311.262s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-knowledge.py"], "exit_code": 0, "stdout": "Ran 146 tests in 1.051s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-git.py"], "exit_code": 0, "stdout": "Ran 19 tests in 9.274s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-locks.py"], "exit_code": 0, "stdout": "Ran 73 tests in 153.350s\nOK (skipped=1)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-delivery-cost.py"], "exit_code": 0, "stdout": "Ran 391 tests in 81.457s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-rebuild.py"], "exit_code": 0, "stdout": "Ran 134 tests in 511.304s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-obligation-coverage.py"], "exit_code": 0, "stdout": "Ran 423 tests in 14.958s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-runtime-qualification.py"], "exit_code": 0, "stdout": "Ran 15 tests in 8.983s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-composite-run.py"], "exit_code": 0, "stdout": "Ran 65 tests in 153.909s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-repair-episode.py"], "exit_code": 0, "stdout": "Ran 103 tests in 651.743s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-controller-step.py"], "exit_code": 0, "stdout": "Ran 169 tests in 354.978s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-host.py"], "exit_code": 0, "stdout": "Ran 12 tests in 0.001s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-numbers.py"], "exit_code": 0, "stdout": "Ran 48 tests in 78.740s\nOK (skipped=3)", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-deployment.py"], "exit_code": 0, "stdout": "Ran 3 tests in 7.628s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-testing-candidate.py"], "exit_code": 0, "stdout": "Ran 15 tests in 89.678s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-testing-workflows.py"], "exit_code": 0, "stdout": "Ran 5 tests in 105.102s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-parallel-execution.py"], "exit_code": 0, "stdout": "Ran 17 tests in 1.049s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-knowledge-inventory.py"], "exit_code": 0, "stdout": "Ran 4 tests in 2.907s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/lint-instructions.py"], "exit_code": 0, "stdout": "info reserved-names-absent claude\ninfo reserved-names-absent codex", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-lint-instructions.py"], "exit_code": 0, "stdout": "Ran 133 tests in 146.468s\nOK (skipped=1)", "stderr": ""}, {"argv": ["bash", "scripts/measure-context.sh", "check", "--root", "."], "exit_code": 0, "stdout": "Instruction check: passed", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-tiering.py"], "exit_code": 0, "stdout": "Ran 291 tests in 91.615s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-gen-docs.py"], "exit_code": 0, "stdout": "Ran 16 tests in 6.574s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-run-tests.py"], "exit_code": 0, "stdout": "Ran 266 tests in 176.322s\nOK (skipped=88)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-deploy-skills.py"], "exit_code": 0, "stdout": "Ran 101 tests in 289.182s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-query.py"], "exit_code": 0, "stdout": "Ran 112 tests in 4.070s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-inventory-amendment.py"], "exit_code": 0, "stdout": "Ran 5 tests in 74.829s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-oracle.py"], "exit_code": 0, "stdout": "Ran 27 tests in 25.338s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard.py"], "exit_code": 0, "stdout": "Ran 6 tests in 0.168s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-production.py"], "exit_code": 0, "stdout": "Ran 2 tests in 0.006s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-regressions.py"], "exit_code": 0, "stdout": "Ran 24 tests in 0.134s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-allowlist-guard.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.092s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-external-source-guard.py"], "exit_code": 0, "stdout": "Ran 5 tests in 3.555s\nOK", "stderr": ""}, {"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "OK\n  Passed: 1010\n  Failed: 0\n  Skipped: 2", "stderr": ""}]}

### Failed attempts
- In the same run `check-capture-output.py` (187 tests), `check-context-pack.py` (128), `check-scoped-verification.py` (214) and `check-finalization-record.py` (78) returned 1. Each has exactly one failure: the architecture record names 196 Python files and the tree has 208.
- Cause: a specification worktree leaves shared records unchanged until Finalization, which applies the pending text of `knowledge-deltas.json`. No code of this task is involved.
- The first run of `check-controller-step.py`, `check-lint-instructions.py` and `check-context-pack.py` on `26fbf757` also found that their closed lists did not know the approved recovery instructions: one failure, two failures with one cause, and one failure beside the file count. The lists were corrected in tests only, an independent reviewer accepted this, and the repeated runs on the source tip pass except for the file count.
- Required before the integrated branch is published after Finalization: the same four tests pass on the real tree.

## Spec Sync
sync: complete
synced_at: 2026-12-31T02:03:15+00:00
deltas: 1 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/completed/053-verified-resume-and-reuse.md

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"b867febdca04633585c6d2e64e1553ccdc6613996b679c6e08f45389f49653b3","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"11227bb1ef5ca48986fb4ca03ad1ba187e75b8b9c97c4e924b5c7d9716f20adf","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"8031e8050a65b047a90e4fee13ea7dc90234057d6d08bbf76604f4e817fb086d","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"9e3d1bef424d207d9260a40096e2e51da791c04bd3fa91007e29774b52781f02","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"4b581425af654c6c6007ea1b7d8529a920d46e63fe7d23615104cfbf66804573","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"33d35b32a97f4f45098ff47e1204a45c66ece74eeb357d0400f870391e92cb4a","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"153f13dd4f7477f58518f075f35b857c733d93e452f6829f3c717b3eba51089f","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"9a93a6c593bb731e1b3034c49605ef0fb25cf98a55c84bf5ea5e8c4d44a6ec1f","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"501781e34bfe693153b95d9d380f3f7162bb4f9823c04d947bb64d3af332ab80","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"ed22014fc64016747e4e4871839b5b7d1aebe0ac59b3f74d8d30540f7379dfd1","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"01f71d208634c50218941a4ba32233abcb6d974d548594199bdc25e62c40d82e","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"d5b34bfa9b255ed3276c589895d1b6533df5882a530b581288af2fabb16499f2","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-06.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id 584115c7cc934011af58c1d70796ecdc
grant: T-02.implementer.1 execution_id 574aa708aa604d0bab55dafef7870f03
grant: T-05.implementer.1 execution_id 662a3934e1564ee4ae62c561304f94bc
grant: T-03.implementer.1 execution_id 048edd33719540f7a24cb04224b1afbd
grant: T-04.implementer.1 execution_id 6f59442367e244f1802eeebbd185c231
grant: T-06.implementer.1 execution_id 70d446aaea3b482a850a79bda93b316e
