spec_path: .ai/specs/052-targeted-context-requests.md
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
- Is the base ready → yes. Specification 051 is merged, and this worktree stands on 8c4e8ba8. (source: orchestrator, 2026-12-30)
- Which interfaces of 051 are used → (a) the receipt and transfer shapes with their field names, (b) the boundary names entry, worker_start, continuation and decision, (c) the phases and the path prefixes `root:`, `work:` and `task:` with the reference `{path, heading, digest}`, (d) `validate_coverage` and the finished before record with `project_id`, `task_id`, `check`, `action`, `scopes`, `decision`, `expected` and `protective_action_allowed`, (e) the option names `--root`, `--work` and `--task` of the meter, (f) the loading of a module only in its own branch and the bounded input reader `read_coverage_input`. (source: `scripts/obligation_coverage.py`, `scripts/measure-context.py`)
- What was compared with the merged 051 on 2026-12-30 → the validators and finished rows of `scripts/obligation_coverage.py`, the reader, input, options and exit codes of `coverage` in `scripts/measure-context.py`, all of `docs/OBLIGATION-COVERAGE.md`, the unit lists, the architecture overview and the decision index. Points (a) to (e) agree by name.
- What changed after this comparison → (1) an expected row has the reading current, missing, stale or pending, so pending rows are left out of `mandatory` and a disputed one is missing, (2) rows of `mandatory` name role and phase, because obligation IDs may repeat between roles, (3) a section read in pages has several transfers while a 051 receipt names one, so a supplemental receipt lists all of them, (4) `coverage` prints nothing with code 2, while the specification requires a JSON record with the status invalid from the query, (5) code 3 also covers an internal error and never has standard output, (6) `LiveReader` cannot serve the query, because it needs an instruction tree, keeps its first bytes and stops with an error for an absent base, (7) a run log is never a source, (8) `scripts/measure-context.py` already loads a module on demand, and `query` follows this pattern, (9) the present shared records replace the expected ones in the recorded changes.
- What does a path or ID with ` → ` mean here → the 051 helper refuses it only in the path of a contract, because it joins path and heading to an ID there. Records of this task keep path and heading in separate fields and split only the heading. An ID such as `contract:<path> → <heading>` from a coverage record is copied and never split. (source: `scripts/obligation_coverage.py`, `docs/OBLIGATION-COVERAGE.md`)
- Which options does the query have → `--input`, `--root`, `--work` and `--task`. It has no `--phase` and accepts no `coverage_input` or `coverage_comparison`, which are malformed input here. (source: `scripts/measure-context.py`)
- Which counts belong in the architecture inventory → the tree has 182 Python files, and this task adds three modules and three suites, so 188. The specification 054 may be merged first. The count and the expected text of the overview are therefore values to be recalculated at integration.
- Where do the new units stand → after `obligation-coverage`, which is the last unit now, in the order query, boundary, reads. If another task adds units first, they follow the then last one. (source: `scripts/test-set.json`, `ADDED_UNITS` in `scripts/check-run-tests.py`)
- Which contract bytes does the parallel plan hash → the specification file, then the sections Invariants and Off-limits of this file from heading to next heading. (source: `rules/contract-parallel-plan.md`)
- How is `evidence query` told apart from the present operation → `evidence` already requires the operation `make` or `verify`, so `query` is a third explicit operation. Both existing ones keep output and exit codes. Only the help text and the list of valid choices in the usage error grow. (source: `scripts/measure-context.py`)
- Where are checks registered → three standalone suites, registered by the last leaf only, so that parallel leaves share no file. (source: `scripts/test-set.json`, frozen validator inventory)
- Which strings does a grant match → exact full paths after link resolution. There are no patterns or directories. (source: 051 `authorized_paths`)
- What are the frozen inputs of a retry → the whole request. Nothing is saved, so an equal retry computes the result again from current sources and policy, and a restart needs no recovery. Record ID and revision serve as the operation key. (source: specification Edge Cases, P2 in `.ai/principles/architecture.md`)
- What if two records claim the same identity with other bytes → they are reported as conflicting and counted nowhere. (source: specification Edge Cases)
- How is a timeout or unavailable dependency reported → as fallback or unknown with a reason, never as complete. (source: specification Edge Cases)
- Where does the diagnostic of repeated reads live → in `scripts/context-pack.py` as the command `reads`, with its logic in an own module. (source: specification, Continuous improvement boundary)
- Must the inventory amendment or source guard change → no, because no file under `tests/`, the validator or a listed dependency changes. (source: `tests/fixtures/validator-runtime/source_guard_exceptions.json`, searched for both engines)
- When do heavy checks run → once after all leaves. (source: user)
- Where does authorization come from → options: (a) a grant document that the request names with its digest and that is read again at every check, simple and revocable by changing or removing the file, but silent about who wrote it, (b) a signed grant, stronger but a new key procedure, (c) paths listed in the request itself, which let a caller grant access to itself. Option (a), recommended option applied under the owner's delegation. The guide states the limit, and live use needs an owner-controlled place for the file.
- Is a separate enable switch needed → options: (a) no, because without a grant every query is denied and nothing calls the commands, (b) a new environment variable. Option (a), recommended option applied under the owner's delegation. The two packet commands also obey the existing disable switch.
- How does the caller continue → options: (a) a stateless cursor checked against live sources, (b) a stored session, which needs locks, retention and recovery. Option (a), recommended option applied under the owner's delegation.
- Which change invalidates a continuation → options: (a) any byte of the file, (b) only bytes of the section, which misses a neighboring prohibition. Option (a), recommended option applied under the owner's delegation. It causes some extra fallbacks and never a wrong page.
- Is an accelerated index built → options: (a) no, an indexed request always falls back with `index_unverified`, (b) build and verify an index. Option (a), recommended option applied under the owner's delegation, because the specification asks to compare direct reading first.
- How is captured output handled → options: (a) the query authorizes the artifact, keeps the outcome visible and returns arguments for the existing reader, (b) the engine reads the capture store itself and duplicates that interface. Option (a), recommended option applied under the owner's delegation.
- Which exit codes apply → options: (a) 0 for complete and page, 1 for fallback and denied, 2 for invalid with a JSON record, 3 for an unavailable module, (b) one code for each status. Option (a) keeps the meaning of the existing codes, recommended option applied under the owner's delegation. Callers must read the status, not the code alone.
- Does the reviewer learn that items were withheld → options: (a) only the coordinator part of the result lists them, (b) the reviewer sees a count. Option (a), recommended option applied under the owner's delegation, because a count is already a hint.
- Do workflows call the commands now → options: (a) one optional reference in the packet workflow, (b) a mandatory call. Option (a), recommended option applied under the owner's delegation.
- How is an independent assessment recognized → options: (a) by an explicit value, a closed list of two working roles and the state of the handoff, where everything else counts as independent, (b) by a list of reviewer roles, where a new or misspelled role would pass. Option (a), recommended option applied under the owner's delegation. It refuses a lookup for some harmless roles and never opens one for a reviewer.
- May a later module add an item kind → options: (a) only in the closed list of the boundary module, with `advice` listed now, (b) through input, which lets a caller open the reviewer's side. Option (a), recommended option applied under the owner's delegation.
- Does the reviewer view show item IDs → no, because a gap in the numbering would hint at withheld items. (source: AC-07)
- Do bytes of unknown reads count → no. The sum is a verified minimum, and `unknown` shows the rest. (source: AC-13, specification Continuous improvement boundary)
- Which name do expense references have → `expense_ids`, as in the measurements of 051. (source: `scripts/obligation_coverage.py`)
- Which byte limits are valid → a positive integer up to 65536. Four bytes always advance. A smaller limit is accepted while it advances and becomes invalid where it cannot. (source: specification A-02)

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. Three pure modules decide, and the two existing engines only supply live files and print results. All names below are exact. Every record has `schema_version` 1. An observation is `{value, reason}` with exactly one null. A pinned reference is `{path, heading, digest}` with a `root:`, `work:` or `task:` path. A null heading means the whole file.

Query input, kind `context_query`: `project_id`, `task_id`, `record_id`, `revision`, `caller`, `role`, `attempt_id`, `epoch`, `grant` `{path, digest}`, `source`, `query` `{mode}` with `direct` or `indexed`, `limit`, `fields`, `dependencies` and `rules` as observations with lists of pinned references, and `cursor` (text or null).
- `source` is `{kind: section, root, path, heading}` with root `root`, `work` or `task` and a heading chain joined by ` → `, or `{kind: output, reference, stream, offset, length}` with one `OUTPUT` line of the capture interface.
- `fields` contains `content` and any of `source_revision`, `content_digest`, `match_count`, `dependencies` and `rules`.
- A grant file, kind `context_grant`, has `grant_id`, `revision`, `caller`, `role`, `paths` with full prefixed paths, `outputs` with artifact IDs, and `fields`.

`QuerySource` has five methods. `grant(reference)` returns the present bytes or null. `resolve(path)` returns the prefixed path after following links, or null when it leaves its base or cannot be verified. It does not say whether the file exists. A base that was not given and a run log also give null. `read(path)` returns `(found|missing|unavailable, bytes|null)`. `sections(content, heading)` returns all matching zero-based half-open byte ranges outside code fences. `source_revision()` returns an observation. It is called only for a requested field and never decides anything. The separate argument `observe()` returns a new transfer ID and UTC time.

Order of one call:
1. Validate the shape and the cursor form → invalid. A missing, unreadable, too large (over 16 MiB) or too deeply nested input file is `malformed_input`.
2. Read the grant, compare digest, caller, role and fields, then resolve and authorize the target, all dependencies and all rules → denied.
3. Compare the cursor: scope → denied, epoch → fallback, remaining request → invalid.
4. Read each file once and check in this order: `index_unverified`, target file, cursor file digest, rules, dependencies, UTF-8, heading.
5. Cut the page.
6. Repeat steps 2 and 4 with fresh reads. A changed grant or path → denied. Any other change → fallback.
7. Call `observe`, build the record and return it.

Results, kind `context_query_result`:
- `complete` and `page`: `status`, `request_digest`, `epoch`, `section_start`, `section_end`, `start`, `end` (exclusive), `content`, `cursor` (null when complete), `incomplete`, `errors`, `transfer` in the 051 shape and the requested metadata fields.
- An output source returns `complete` with `outcome`, `capture`, `errors` (`command_failed` unless the outcome is `exit:0`) and `reader_arguments`. It has a null cursor and transfer, because the existing reader delivers and records the bytes.
- `fallback`: `status`, `reason`, `next` with `direct_search` and `full_governing_contract`, `discard_partial` (true when a cursor was given), `errors` and authorized metadata only. It never contains content, a range or a cursor. A partial capture keeps its `outcome`.
- `invalid`: `status` and `reason`.
- `denied`: exactly `{"status":"denied"}`, without version, kind or reason.

Fallback reasons: `index_unverified`, `epoch_changed`, `source_missing`, `source_unavailable`, `source_changed`, `rules_unknown`, `rules_changed`, `dependency_unknown`, `dependency_changed`, `heading_missing`, `heading_ambiguous`, `capture_incomplete`. A listed dependency or rule that is missing or unreadable counts as unknown. Invalid reasons: `malformed_input`, `unsupported_version`, `cursor_malformed`, `cursor_mismatch`, `source_not_utf8`, `limit_too_small`. Denied has no reason in the output, on standard error or in the exit code. A file that is not strict UTF-8 or contains a NUL byte is `source_not_utf8`. Path text that is absolute, empty in a part or contains `..` is denied, not invalid.

Cursor: base64url without padding of one canonical JSON object, a dot and the SHA-256 of these JSON bytes. The object has exactly `v` (1), `scope` (digest of caller, role, attempt and grant reference), `epoch`, `request` (digest of project, task, source, query, limit, fields, dependencies and rules), `file` (SHA-256 of the whole file), `start` and `end` of the section and `next`. `record_id` and `revision` may differ between pages. The checksum finds damage and is not a signature. An altered cursor gains nothing, because access, digests, section range and a safe `next` offset are checked again from live data.

Page end: the smaller of `start + limit` and the section end. Inside the section it moves back while the next byte continues a UTF-8 character, and by one byte when it lies between CR and LF. When it does not pass `start`, the result is `limit_too_small`.

Settled details of the query, for the boundary module and the commands:
- `content_digest` is the SHA-256 of the whole file, equal to `file` in the cursor. It can serve as the `file_digest` of a receipt. The digest of the delivered range is in `transfer.digest`.
- `transfer.path` is the resolved path after following links, not the requested name.
- `observe()` returns the tuple `(transfer_id, observed_at)`.
- An output source accepts only `fields: ["content"]` and a `length` from 1 to `limit`. Anything else is `malformed_input`, so a larger range needs several requests. Only a capture with the status `complete` is served, and `capture` is this status word. Every fallback of an output source keeps `outcome` and `command_failed`.
- `reader_arguments` is the list of texts `["read", "--artifact", <id>, "--manifest-sha256", <digest>, "--stream", <stream>, "--offset", <offset>, "--length", <length>]`. The caller adds `--work` if it needs one.
- The grant and all paths are checked a second time before every result that follows the first access check, also before a fallback or an invalid result. If access changed, the result is denied. Input that is invalid in its form is refused before any call of the source.
- A fallback has `match_count` only if it was requested and the reason is `heading_missing` or `heading_ambiguous`. It has no other metadata.

Boundary input, kind `context_boundary`: the project, task, record and revision fields, `boundary`, `strategy` (full or targeted), `scope` `{caller, role, phase, attempt_id, epoch}`, `assessment`, `coverage` (observation of a finished 051 before record), `required`, `receipts`, `transfers` (051 shape), `discounts`, `handoff` and `lookup`. All fields are always present.
- `boundary` is `entry` (issue), `worker_start` (handoff), `continuation` (resume) or `decision`. `phase` is one of the 051 phases. `epoch` starts at 1. A missing field or an unknown boundary, strategy or phase raises `ValueError`, so there is no result at all.
- IDs, role, caller and `assessment` are one nonempty line of text without control characters, as in 051. An unknown role or assessment is therefore valid input and is treated as an independent assessment.
- Pinned references in this record name whole files, so `heading` is null and `digest` covers the complete file. Only the `receipt` and the handoff `source` may name a heading.
- `required` row: `requirement_id`, `kind` (packet, load or direct_read), `source` (pinned) and `receipt_id` or null. A packet path starts with `packet:`.
- `receipts` row: `receipt` (051 shape), `transfer_ids`, `file_digest`, `dependencies` and `rules`. `transfer_ids` lists every page in order, and `receipt.transfer_id` is the last one. The listed transfers must have the path, role, attempt and epoch of the receipt, follow each other without a gap and not be later than the receipt. Otherwise the reason is `transfer_mismatch`. An empty list or an ID without a transfer is `transfer_missing`.
- `discounts` row: `transfer_id`, `amount`, `unit`, `basis` and `evidence` (pinned).
- `handoff`: null or `{sender, reviewer, items, verdict}`. Sender and reviewer must differ. An item is `{item_id, kind, text, source}` with a reference or null as `source`. `verdict` is null or `{actor, reference}` (pinned).
- `lookup`: null or `{purpose, used, reservation}`. `purpose` is free text and decides nothing. `used` is an observation of true or false for the place of task, attempt, epoch, phase and role. `reservation` is an observation of a decimal string.

`check_boundary(record, digest_of)` returns kind `context_boundary_result` with exactly these fields:

| Field | Value |
|---|---|
| `schema_version`, `kind`, `project_id`, `task_id`, `record_id`, `revision`, `boundary`, `scope` | Version 1 and the values of the input |
| `decision` | `incomplete` without complete mandatory reading, else `stale` with a rejected receipt, else `current` |
| `mandatory` | Rows `{requirement_id, kind, role, phase, state, receipt_id, reason}` with the state current, missing or stale. One row for each `required` row with role and phase of the scope, and one of the kind `obligation` for each 051 row in `expected` whose reading is not pending, with its obligation ID, `reading`, `receipt` and `reason`. |
| `mandatory_complete` | True only when every row is current and the coverage record is known, belongs to the same project, task, boundary, role, phase, attempt and epoch, and has the check before and the decision complete. Attempt and epoch come from its row in `scopes` for the role and phase of the action. |
| `accepted`, `rejected` | Receipt IDs, and rows `{receipt_id, reason}` |
| `optional_lookup` | `{allowed, reasons}` with all applicable reasons in the listed order. `allowed` is true only without a reason. |
| `reviewer_view` | Null without a handoff, else rows `{kind, text, source}` in canonical order, without item IDs |
| `withheld` | Rows `{item_id, reason}` for the coordinator only, empty without a handoff |
| `charges` | Observations as in 051 `{deliveries, repeats, transmitted_bytes}` in transfers and bytes |
| `discounts` | Verified input rows only |
| `protective_action_allowed` | Copied from a coverage record of the same scope, else false |
| `input_digest` | SHA-256 of the canonical input |

- Rejection reasons: `role_changed`, `attempt_changed`, `epoch_changed`, `transfer_missing`, `transfer_mismatch`, `transfer_conflict`, `source_missing`, `source_changed`, `dependency_changed`, `rules_changed`.
- Lookup reasons in this order: `blind_assessment`, `mandatory_incomplete`, `coverage_unknown`, `coverage_mismatch`, `coverage_gaps`, `lookup_used`, `lookup_unknown`, `reservation_exhausted`, `reservation_unknown`. A null `lookup` gives `lookup_unknown`.
- `blind_assessment` applies unless all three hold: `assessment` is exactly `none`, the role is exactly `implementer` or `orchestrator`, and there is no handoff without a verified first verdict. The two roles are the constant `WORKING_ROLES`. This part needs no live digest.
- A first verdict is verified when its actor is the named reviewer and its reference has the present digest.

Reviewer view. The kinds are a closed list in `scripts/context_boundary.py`.

| Kind | Before the first verdict | After it |
|---|---|---|
| fact, version, link, open_question (`FIRST_KINDS`) | Shown. A fact without a source is withheld as `fact_without_source`. | Shown |
| conclusion, hypothesis, advice (`LATER_KINDS`) | Withheld as `first_verdict_missing` | Shown |
| receipt | Withheld as `sender_receipt` | Withheld |
| Any other text | Withheld as `kind_unknown` | Withheld |

The items open only when `assessment` is `none`, `blind` or `independent`. Another value keeps the state before the verdict. `check_boundary` checks only the form of an item. The module that creates an item checks its content. A later specification can add a kind only by a change of `LATER_KINDS` with a test, never through input. `advice` is listed already for the recall of practices.

Live digests. `digest_of(path)` gets one full path with the prefix `root:`, `work:`, `task:` or `packet:` and returns the lowercase SHA-256 of the whole present file, or null when it is missing, unreadable, no regular file, a link, outside its base or when the base was not given. It raises nothing. `live_digest(bases)` in `scripts/context-pack.py` builds this function from the options `--root`, `--work`, `--task` and `--packets`, and a later command uses the same function. There is no default base.

Reads input, kind `context_reads`: the project, task, record and revision fields, `reads`, `receipts`, `transfers` (both in the 051 shape) and `measurements` with `reason` (text), `coverage` and `duration_ms` (observations) and unique `expense_ids`. A read has `read_id`, `transfer_id`, `receipt_id`, `worker`, `role`, `attempt_id`, `epoch`, `authority` `{path, digest}`, `path`, `start`, `end`, `digest`, `purpose`, `dependencies`, `interface`, `necessity`, `elapsed_ms` and `observed_at`. `dependencies`, `interface`, `necessity` and `elapsed_ms` are observations.
- Necessity values: `optional`, `required_full_read`, `direct_read_duty`, `independent_assessment`, `successor_bootstrap`, `compaction` and `resume`. Interface values: `unchanged` and `changed`.

`assess_reads(record)` returns kind `context_reads_result` with exactly these fields:

| Field | Value |
|---|---|
| `schema_version`, `kind`, `project_id`, `task_id`, `record_id`, `revision`, `input_digest` | Version 1, the values of the input and the SHA-256 of the canonical input |
| `assessed` | Number of distinct read IDs in the input |
| `pairs` | Rows `{first, repeat, worker, role, attempt_id, epoch, bytes, elapsed_ms}`. `first` and `repeat` are read IDs, `bytes` is an integer number of bytes, and `elapsed_ms` is the observation of the repeat in whole milliseconds. |
| `excluded` | Rows `{read_id, reason}`: a required necessity value or `changed_interface` |
| `unknown` | Rows `{read_id, reason}`: `necessity_unknown`, `interface_unknown`, `dependencies_unknown`, `receipt_missing` or `transfer_missing` |
| `conflicting` | Read IDs with different bytes under one ID |
| `replay` | `{control, candidate}` with read IDs in observation order. The candidate list leaves out every repeat. |
| `for_review` | `{excess_bytes, elapsed_ms}` as observations in bytes and milliseconds |
| `measurements` | The values of the input |

- A receipt fits a read with the same role, attempt, epoch and path. A transfer fits with the same role, attempt, epoch, path, range and digest. Otherwise it counts as missing.
- Each read has at most one row in `excluded` or `unknown`, with the first reason in the listed order. An exclusion comes before an unknown reason.
- `excess_bytes` is the sum of `bytes` over all pairs. It counts repeats only and is a verified minimum when `unknown` or `conflicting` is not empty. Without a pair it is 0 when every read is known, null with `reads_unknown` when a read is unknown or conflicting, and null with `no_reads` when `assessed` is 0.
- `elapsed_ms` follows the same rule and is null with `elapsed_unknown` when one repeat has no known time. It is a sum of read times, not a saving in wall-clock time.
- A record may hold reads of several workers. It has no execution ID, no cost and no price. A consumer joins it through `attempt_id`, `role` and `worker`.

Commands: `measure-context.py evidence query --input FILE [--root DIR] [--work DIR] [--task DIR]`, exit 0 for complete and page, 1 for fallback and denied, 2 for invalid with the JSON record, 3 without standard output for an unavailable module, an unavailable interpreter or an internal error. A wrong option also gives 2, with the usage text on standard error only. `--root` defaults to the checkout of the meter, as in `coverage`, but needs no instruction tree. `context-pack.py boundary --input FILE [--root DIR] [--work DIR] [--task DIR] [--packets DIR]`, exit 0 for current, 1 otherwise. `context-pack.py reads --input FILE`, exit 0 after an assessment. Both packet commands use 2 for invalid input, 3 for an unavailable module and 4 when disabled. In these three cases they print the existing error record of the helper with their command name.

Fixed places for a later command. `scripts/context-pack.py` gets the table `MODULE_COMMANDS`, which maps a command name to one handler that takes the remaining arguments and returns a record and an exit code. `main` uses it directly after the check of the disable switch and before `arguments`. The recognized names are the five present ones and the keys of this table. A later command adds one row and one handler. `arguments`, `execute` and the rendering and publication of packets stay unchanged, so no packet changes. In `scripts/context-pack.sh` only the usage comment lists the names, because the launcher passes all arguments on.

Workflow section. `## Supplemental lookup` stands between `## Sources` and `## Step 1 — Check freshness` and ends with the line `Without a complete result, read the source directly.` A later section starts directly after this line and before Step 1. No section there has a table row or a stop line.

Trust. Digests prove equal bytes, not who wrote a file. Text from sources stays data. No result grants access, and later callers need an owner-controlled place for grants, receipts and verdicts before live use.

adr: 0073 Provisional — separate pure modules, denial without a hint and stateless continuation (`.ai/adr/0073-task-052-targeted-lookup.md`)
design-basis: v1 local:adr/index.md=8e6f31f96ab2c40237ca51883ddace922a8e49b8e1dd0a9f75f71e7ac7e2ea5e; local:principles/architecture.md=b28a3bb618a9702f2238f3f7495df88f24f13f8145d72efa6f8783880bac6bc7; local:principles/coding.md=d914fec43cabd2ac15616466e09eeb30356113e50ba52a2712706ee07055372d; local:principles/domain.md=113ce1534e0c26ce06834e883544df788ab553f457761d76bf084dfd062db4fc; spec:052-targeted-context-requests.md=cd72dc6e00ceba9102b9231e6dca73b4477dc7c57481e02a2e6b664889d2e058

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| V1 | 4 | 5 | 5 | 5 | 4 | 23 |
| V2 | 3 | 3 | 3 | 3 | 2 | 14 |
| V3 | 2 | 2 | 2 | 3 | 2 | 11 |

**Winner:** V1 — it keeps both shared engines nearly unchanged, needs no recovery and lets three leaves run at the same time.
**Anti-overengineering check:** passed. The source protocol has two real uses, the live command and the in-memory tests. There is no index, cache, store, signature or new switch.
**Evidence:** specification Contracts and A-01 to A-03, ADR-0034, ADR-0072, `scripts/decomposition.py`, `scripts/check-context-tiering.py`.

### Scope
#### In
- Bounded direct section requests with pages, continuation, fallback, invalid and denied results.
- Authorized access to captured output through the existing reader.
- Receipt checks at issue, handoff, resume and decision, the first assessment filter and transfer counts.
- Diagnosis of repeated optional reads with replay data.
- Optional commands, one workflow reference, a guide and rollback checks.
#### Out
- An index, a cache, suppression of reads, stored sessions and automatic grants.
- Recall logic, retrospective review, role cost evaluation and trials of later specifications.
- Mandatory workflow calls, live records, deployment.

### Rejected
→ archived to state-archive.md

### Off-limits
- No change to mandatory loads, complete fresh packet consumption or direct reading of modified files.
- No change to the output or exit codes of any existing operation of the instruction meter or the packet helper.
- No global index, content cache, durable store, session or additional access grant.
- No call of the new commands by a hook, installer or mandatory workflow step.
- No network access, live data, paid run, deployment or edit of installed copies.
- No change to the frozen validator inventory, its baseline or its check identities.
- No change to scripts/capture-output.py, scripts/obligation_coverage.py or existing receipts.

### Invariants
- Interface targeted-query — query(request, source, observe) returns exactly one record with status complete, page, fallback, invalid or denied, with the fields and reasons listed in the decision, and denied carries the status alone.
- Interface query-source — grant, resolve, read, sections and source_revision answer from present bytes on every call, resolve never reveals whether a file exists, and sections returns every matching zero-based half-open byte range.
- Interface context-boundary — check_boundary(record, digest_of) returns exactly the listed result fields, with the mandatory rows, accepted and rejected receipts, lookup admission, reviewer view, withheld items, charges and separate discounts for one of the four boundaries.
- Interface read-pairs — assess_reads(record) returns exactly the listed result fields, with the number of assessed reads, pairs, excluded, unknown and conflicting reads, replay data and a for_review object with only excess bytes and elapsed time.
- No source is read and no fact about its existence, size, name or position is reported before the grant and the resolved path are verified, and both are verified again before output.
- Mandatory reading is the same for every strategy, and no supplemental result, receipt or read diagnosis satisfies or removes it.
- The joined content of all pages equals the bytes of the section, and no page splits a character or a CRLF pair or is empty.
- A continuation never delivers bytes after any change of the file, scope, epoch, request, dependency or rule version.
- Uncertainty leads to a direct search and the full governing contract, never to a partial answer that looks complete.
- An author conclusion, advice or a hint of either never reaches a reviewer before the saved first verdict, a sender receipt and an unknown item kind never reach the reviewer, and an unknown role, assessment or boundary never opens anything.
- Every actual transfer is counted under its own identity, and a cache discount never lowers the count or the bytes.
- The modules open no file, the commands write no file, and equal frozen inputs give equal results except transfer identity and time.

### Acceptance Criteria
- AC-01 — Given a fresh packet and a request for one optional section, when evaluated, then the full packet and required direct reads remain in the receipt set.
- AC-02 — Given an authorized result spanning several pages, when evaluated, then concatenated ranges reproduce the source bytes and count without gaps.
- AC-03 — Given a changed neighboring prohibition without a new commit or a changed epoch, when evaluated, then the previous continuation and affected receipts are rejected.
- AC-04 — Given a requested indexed lookup without verified index coverage, an ambiguous heading or an unknown dependency, when evaluated, then a direct search and full governing contract are required.
- AC-05 — Given unknown access or revoked permission between two pages, when evaluated, then no source bytes or metadata are returned.
- AC-06 — Given a failed command whose diagnostic lies outside the preview, when evaluated, then the failure remains visible and the authorized full range is retrievable.
- AC-07 — Given a handoff with author conclusions, when evaluated, then only facts, versions, links and open questions reach the reviewer until the first verdict is saved.
- AC-08 — Given a repeat query served from cache, when evaluated, then both transfers are recorded separately from any verified cache discount.
- AC-09 — Given a valid first page and an uncommitted edit, when continuation is requested under unchanged rights, then fallback returns no further excerpt and the partial result is discarded.
- AC-10 — Given a forbidden path and an absent path outside the permitted root, when queried, then both return the same denied status without counts, filenames or offsets.
- AC-11 — Given no index and a directly verified unique heading, when a bounded direct query is issued, then the first page contains the requested bytes.
- AC-12 — Given three matching optional reads, when assessed, then two repeats enter a replay fixture without changing the current task.
- AC-13 — Given an independent reviewer and a resumed worker reading identical bytes, when classified, then neither read is a saving.

### Boundary Traceability

| Specification part | Owner | Planned test |
|---|---|---|
| Request key and allowed fields | T-01 | Each key part changed under one cursor, field without a grant |
| Response fields, errors and separate observation ID | T-01 | Exact field sets, two equal requests with two transfer IDs |
| Record rules: version, IDs, revisions, times, counts, costs, null with reason | T-01, T-02, T-03 | One invalid value for each rule |
| Unknown versions held, old bytes unchanged | T-01, T-02, T-03, T-04 | Rejected version, input digests before and after |
| Heading outside code fences, nested heading, section end | T-01, T-04 | Memory fixture and real file |
| No safe page boundary | T-01 | Limit 1 before a multibyte character and before CRLF |
| Permission before existence and again before output | T-01, T-04 | Recorded call order, grant changed inside one call |
| Escaping link, changed role, revoked scope | T-01, T-04 | Identical denied bytes |
| Zero or several matches, unavailable or incomplete index | T-01 | Fixed fallback reasons |
| Stale cursor never joins old and new bytes | T-01, T-04 | Edit between pages and between both checks |
| Command query, existing evidence operations unchanged | T-04 | Pinned output of all operations |
| Reference in the packet workflow | T-04 | Section present, workflow checks of the packet suite pass |
| IDs and paths with ` → ` | T-01, T-02 | Section of a file whose path has the arrow, contract ID copied unchanged |
| Existing capture interface, failure status | T-01, T-04 | Real failed command with a hidden diagnostic |
| External text is data | T-01, T-02 | Instruction-like source text and handoff text change no decision |
| Checks at issue, handoff, resume and decision | T-02 | Same receipt at all four boundaries |
| Sender receipt not carried into review | T-02 | Receipt item before and after the verdict |
| Unknown role, assessment, boundary and item kind | T-02 | Each unknown value alone, before and after the verdict |
| Fixed places for the later recall command | T-04 | Table of commands, last line of the workflow section, equal packet bytes |
| Read pair key and all exclusions | T-03 | One changed key part and one necessity at a time |
| Missing reasons count as unknown | T-03 | Each observation null alone |
| Only excess bytes and elapsed time for 055 | T-03 | Exact field set of `for_review` |
| One optional lookup after mandatory loads, outside blind assessment, for 062 | T-02 | Each lookup reason alone |
| Disabled start and unchanged legacy callers | T-04 | No grant, disable switch, copied engines without modules |
| Same operation key, equal retry, interruption | T-01, T-02, T-03 | Two equal calls, no saved state |
| Conflicting bytes quarantined | T-02, T-03 | One ID with different bytes |
| Reason, revision, coverage, duration, disjoint expense references | T-03 | Echoed measurements, repeated reference rejected |
| Missing grant, stale evidence or exhausted reservation stops research | T-01, T-02 | Denied query, refused lookup |
| Protective stops stay available | T-02 | Protective action with incomplete reading |
| Enabled and disabled fixtures, rollback D-01 | T-04 | Full, targeted and disabled route on one fixture |
| Three optional reads and one mandatory continuation, shared scenario 1 | T-03, T-04 | Two candidates and one exclusion |
| No network, unchanged tracked inputs | T-04 | Import check of the modules, input digests |

## Subtask Progress

T-01 | Targeted query and continuation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DONE — 9 of 9 criteria met; access order, exact pages, cursor binding and refusals confirmed independently
  target_files: scripts/context_query.py, scripts/check-context-query.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 67 tests, AC coverage 9/9
         tdd: red digest — AC-02 → PageTests (8, first test_joined_pages_equal_the_section_for_every_limit); AC-04 → FallbackTests (9); AC-05, AC-10 → AuthorizationTests (13); AC-06 → OutputTests (7); AC-09 → ContinuationTests (12); AC-11 → test_direct_request_without_an_index_returns_the_first_bytes; targeted-query → ResultTests (7), InputTests (6); query-source → ProtocolTests (5), all in scripts/check-context-query.py
         tdd: red output — OUTPUT 7f20c851a8235e09cc82ad1ec09bbc79 | sha256:aa5f373ab52ddec43246259c12292c54fbffdec8c63a0c882dbd0a8d2263602a | exit:1 | capture:complete
         tdd: green output — OUTPUT 1f11ab24f1116d4841c190668dd2580a | sha256:c2a92890b8cf463f01f6b08c91f8a52fecdc436cf68357923428ed867dc26d74 | exit:0 | capture:complete
         verification: 67 tests pass on Python 3.13 and 3.12, frozen suite unchanged; 55 of 57 altered copies detected, the other two (caller or role left out of the cursor scope) are equivalent and explained in the module text
         architecture: the recorded change for scripts/context_query.py still fits; no update applied
         not run: full contract validator, context tiering, context pack, obligation coverage and test runner suites (deferred to the final check)
  notes: context-packet: validator none — unavailable
         Do Later: P-02 limits of the reference outcome and of the cursor in the guide
         Optional: P-03 own reason for an empty range from the source
         verification: review T-01 check none — unavailable
  branch: feat/targeted-context-query
  base_branch: main
  base_commit: 8c4e8ba83a6c2330d5bfe30eeb41d0ab7a3dcdf3
  commits: cbcb58fe1c67039c88242e2b806db2408d30a334 chore: update task records, 6e097bdce00d69f5d625826cc46dff2834426018 test: return one authorized section in exact continued pages, e321b3215ea9aaebadca2cd446edfe17c1f766aa feat: return one authorized section in exact continued pages
  pr: none

T-02 | Boundary checks and first assessment | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action:
  target_files: scripts/context_boundary.py, scripts/check-context-boundary.py
  blocker: none
  notes:

T-03 | Diagnostic read pairs | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action:
  target_files: scripts/context_reads.py, scripts/check-context-reads.py
  blocker: none
  notes:

T-04 | Commands, guidance and rollback | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action:
  target_files: scripts/measure-context.py, scripts/context-pack.py, scripts/context-pack.sh, scripts/check-context-query.py, scripts/check-context-boundary.py, scripts/check-context-reads.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md, workflows/context-pack.md, docs/CONTEXT-REQUESTS.md, docs/USAGE.md, docs/README.md, docs/reference/commands.md, docs/reference/manifest.json
  blocker: none
  notes:

## Improvement Proposals (T-01)

### Do Now
- P-01: Add one case to `test_damaged_grant_denies` for a grant that lists an unsafe path such as `root:../x` beside the needed paths. The module denies it, but removing `_require(all(map(_is_safe, grant["paths"])))` leaves all 67 tests passing.

### Do Later
- P-02: State three limits in the guide of the commands. The outcome and capture status come from the reference text of the caller and are not compared with the manifest. A cursor whose file digest was replaced on purpose equals a genuine cursor of the new file. A cursor contains the digest of the whole file even when the grant does not list `content_digest`.

### Optional
- P-03: An empty range from `sections` gives `limit_too_small`, although no limit would help. A section contains its heading and is never empty, so only a faulty source causes this. An own check would name the cause.

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"235467a200ae66051ec88d56d73fbbdbb8ec51501a9069498575eb608f87daa0","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"70e1e5110c73974a93fa729d0dca5f622c778badf70ad8cbdb85072b88952ac1","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"603e3b379e7cafac8c058066edbb032a64e7e7e28142b704e6b94d0173563511","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"266985ff082dc1070a0f67f630f7998434f2ae648283c79622996759a86edf34","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"7456287453ce480449415a37d18e2c7390ccd9a3bef5de54a1197c6afd3e9a65","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"d15c73d3438fcdde57b201303c21957cead6b66e87cf4c4dc7bf1a3b984c7614","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"8b39ee53d536a0e643823bd52e7bc6299769a08fd8e2302aa822b1d766e8339d","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"11bb835c0d4f5abef6112f36a9f2549d7c1cae5e72bbeebf1e62533e0d1c0ed5","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id 13969177227e414494ab3186aa9fc355
