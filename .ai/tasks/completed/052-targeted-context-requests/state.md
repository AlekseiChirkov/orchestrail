spec_path: .ai/specs/completed/052-targeted-context-requests.md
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
- `receipts` row: `receipt` (051 shape), `transfer_ids`, `start`, `end`, `file_digest`, `dependencies` and `rules`. `transfer_ids` lists every page in order, and `receipt.transfer_id` is the last one. The listed transfers must have the path, role, attempt and epoch of the receipt, follow each other without a gap and not be later than the receipt. Otherwise the reason is `transfer_mismatch`. An empty list or an ID without a transfer is `transfer_missing`.
- `start` and `end` of a `receipts` row are the bounds of the read section or file, as the query returns them in `section_start` and `section_end`. The pages begin exactly at `start` and end exactly at `end`. A missing first, middle or last page is `transfer_mismatch`.
- A mandatory file counts as read only by one delivery of the whole file. Pages of it stay `missing`, because no verified size proves the last page. A caller who reads such a file in parts gets no completed row.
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

Settled details of the boundary check, for the commands and the guide:
- Shapes. A `receipts` row has exactly `receipt`, `transfer_ids`, `start`, `end`, `file_digest`, `dependencies` and `rules`. `dependencies` and `rules` are plain lists of pinned whole files, so the caller takes them out of the observations of the query. The `source` of a handoff item is null or `{path, heading, digest}`. `packet:` paths are allowed in every reference and transfer of the record, but not inside the coverage record. In `required` a packet and nothing else has one.
- Bounds are integers from 0. An empty range is valid only as 0 to 0 for a whole file. Anything else raises `ValueError`.
- Rejection reasons in their order, with the state that they give to a mandatory row: `role_changed` missing, `attempt_changed` missing, `epoch_changed` stale, `transfer_missing` missing, `transfer_mismatch` missing, `transfer_conflict` missing, `source_missing` missing, `source_changed` stale, `dependency_changed` stale, `rules_changed` stale. The first one that applies is reported. An epoch that is lower or higher gives `epoch_changed`. A missing dependency or rule file counts as changed.
- A `required` row is `missing` with `receipt_missing` when its receipt is null or not recorded. An accepted receipt can still give `receipt_mismatch` (missing: other phase, path or a heading), `source_changed` (stale: other required digest) or `whole_file_unproven` (missing: read in pages), in this order. Obligation rows keep the reasons of 051.
- Several pages join exactly from `start` to `end`, and none is empty. One delivery has the exact bounds and the digest in the receipt, or it is the whole file from 0 and contains the bounds. A receipt without a heading starts at 0.
- A transfer that is recorded twice counts once and keeps its earliest time. An ID with different deliveries is a conflict, and the three charges are then null with `transfer_conflict`.
- `accepted` and `rejected` list all receipts, also those of mandatory rows.
- A coverage record of another scope or with the check `after` is valid input. Its rows are shown, but it gives `coverage_mismatch`, never completes the reading and never allows a protective action.
- Lookup reasons in their order: `blind_assessment`, `mandatory_incomplete`, `coverage_unknown`, `coverage_mismatch`, `coverage_gaps`, `lookup_used`, `lookup_unknown`, `reservation_exhausted`, `reservation_unknown`. `mandatory_incomplete` applies whenever `mandatory_complete` is false, so it accompanies every coverage reason. A null `lookup` gives only `lookup_unknown`. A rejected supplemental receipt alone does not refuse the lookup.
- Withholding reasons: `sender_receipt`, `kind_unknown`, `first_verdict_missing`, `fact_without_source`. After the verdict a fact without a source is shown.
- A discount is listed only with current evidence and a known transfer without a conflict. Its `amount` is a canonical decimal text, so `1.50` is refused. A `reservation` may be `1.50`, as in 051.
- Repeated IDs of requirements, receipts or items, and a repeated discount with the same transfer, unit and basis, raise `ValueError`.
- The result, including `input_digest`, does not depend on the order of `required`, `receipts`, `transfers`, `discounts`, handoff items, `dependencies` and `rules`. The order of `transfer_ids` has a meaning. The coverage record is taken as it is.
- `digest_of` must be callable, otherwise `ValueError`. No message quotes a refused value, but the chained cause can. The result shares no part with the input.
- Limits for the guide: (1) only the form of an item is checked, so a conclusion in the text of a fact, or a link to a file with a conclusion, reaches the reviewer. (2) Bounds are statements of the caller. If bounds and pages leave out the same part of a supplemental reading, nothing shows it. (3) A mandatory file that needs more than one delivery never completes its row. (4) Obligation rows are not compared with live files again, so the coverage record has to be created directly before the check.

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

Settled details of the read diagnosis:
- The key of a pair is worker, role, attempt, epoch, authority path and digest, path, range, digest, purpose and the set of dependencies. A read of the same path and range with another digest in between starts a new group, whoever made it and whatever its state. A time equal to the first or the repeat counts as in between. Equal times are ordered by read ID.
- One delivery proves one read. Two read IDs with one transfer ID both count as `transfer_missing`, and so does a transfer ID with different deliveries. An exclusion, an earlier unknown reason or a conflict of the read itself comes first. One receipt may serve several reads. A null receipt or transfer ID counts as missing.
- `replay.control` holds every read except conflicting ones, so required and unknown reads stay in both lists. `pairs` and `replay` follow the observation order, the other lists are sorted by ID.
- Copies of one read are equal apart from the order of dependencies. Any other difference is a conflict. A repeated receipt ID or two dependencies with the same path and heading raise `ValueError`.
- `measurements` is returned unchanged. Its `coverage` is one line of text when it is known.
- Limits for the guide: a receipt fits by role, attempt, epoch and path. Its source digest covers a section and not the read range, so only the transfer proves the bytes. Deliveries with a `packet:` path are refused and have to be left out by the caller.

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
- Interface query-source — grant, resolve, read, sections and source_revision answer from present bytes on every call, resolve never reveals whether a file exists, and sections returns every matching zero-based half-open byte range. The live source treats a file above 16 MiB as unavailable, and a grant of that size is denied.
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
  commits: cbcb58fe1c67039c88242e2b806db2408d30a334 chore: update task records, 6e097bdce00d69f5d625826cc46dff2834426018 test: return one authorized section in exact continued pages, e321b3215ea9aaebadca2cd446edfe17c1f766aa feat: return one authorized section in exact continued pages, 796e7fb7b85e4db0ef029afb5f441894cef5f592 chore: update task records
  pr: none

T-02 | Boundary checks and first assessment | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DONE — 5 of 5 criteria met; whole current readings, the first assessment, the lookup and separate file paths confirmed independently after the repair
  target_files: scripts/context_boundary.py, scripts/check-context-boundary.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 69 tests, AC coverage 5/5
         tdd: red digest — AC-01 → MandatoryTests (14, first test_strategies_have_the_same_mandatory_rows); AC-03 → ReceiptTests (13, first test_changed_neighbor_rejects_the_receipt_of_an_unchanged_section); AC-07 → HandoffTests (12, first test_first_assessment_gets_only_the_first_kinds); AC-08 → ChargeTests (6, first test_repeat_from_the_cache_counts_as_a_delivery); context-boundary → ResultTests (8), InputTests (8), LookupTests (8), all in scripts/check-context-boundary.py
         tdd: red output — OUTPUT 7aa0845b2af75552b9abcf54d7440e67 | sha256:74446c827ad00118854749ddb6607249e8b498c139cfb75b1b6cbb995e90ea3c | exit:1 | capture:complete
         tdd: green output — OUTPUT 9b3b3001fa7f73914402f0baae265d5b | sha256:f67b41b04d0ace3b48a3fb868b005deda519ab20308f2bb3a203a5ff515f8fcf | exit:0 | capture:complete
         verification: 69 tests pass on Python 3.13 and 3.12, frozen suite unchanged; 116 of 117 altered copies detected, the other one drops the early JSON type check, which later checks repeat
         architecture: the recorded change for scripts/context_boundary.py still fits; no update applied
         not run: full contract validator, context tiering, context pack, obligation coverage and test runner suites (deferred to the final check)
  notes: context-packet: validator none — unavailable
         check: context-boundary and AC-08 partial, AC-01, AC-03 and AC-07 met
         important: `_with_known_base` in scripts/context_boundary.py maps `packet:x` to `root:packet:/x`, which is also a valid path of its own. One transfer ID recorded with both paths is no conflict, so the reading is `current` and the lookup is allowed. Two IDs with these paths count as one repeat. Expected: `transfer_conflict` with unknown charges, and no repeat. No test covers it.
         verification: review T-02 check none — unavailable
  notes: repair: `root:x` becomes `root:root/x` and `packet:x` becomes `root:packet/x`, so the mapping can be reversed; every malformed path is still refused
         tdd: 6 tests added, 75 in total — failing before the repair: test_two_files_of_one_transfer_never_complete_the_reading, test_different_paths_are_different_files, test_one_transfer_id_with_two_paths_is_always_a_conflict; passing before it as characterization: test_malformed_path_is_refused_with_every_base, test_valid_path_is_accepted_with_every_base, test_every_live_digest_is_asked_for_once
         tdd: red output — OUTPUT aac52798791961a5380fea0dcd30c290 | sha256:e8a71efe26983810e86ddb27438c19200e40ff562f43c749c9f8041c6e1a3068 | exit:1 | capture:complete
         tdd: green output — OUTPUT 82fb59b546d0c53de70c103beb277be1 | sha256:cd6bb75ebfd8c8c33d6dd194a8c2ce73a1115ece5f4aac72039ebbd8eb5e38c5 | exit:0 | capture:complete
         verification: 75 tests pass on Python 3.13 and 3.12, frozen tests unchanged; 131 of 132 altered copies detected, the other one drops the early JSON type check, which later checks repeat
  notes: check: the finding about packet paths is resolved, all criteria met on 84bbca0f
         Do Later: none
         Optional: P-03 case with two paths that differ only in letter case
         verification: review T-02 check none — unavailable
  branch: feat/context-boundary-checks
  base_branch: feat/targeted-context-query
  base_commit: 796e7fb7b85e4db0ef029afb5f441894cef5f592
  commits: e2cb1664f551134ea51b6c11dd51a980d146e04d test: count only current whole readings and keep the first assessment blind, 35474f067ce05cc331bbfa2e926dbc982cb81297 feat: count only current whole readings and keep the first assessment blind, 7db9fced1e82e94b437ba5d4fa1e02109369dc6b test: keep different file paths apart in every check, 84bbca0f142ca1ea9cb48113eef4b56e06dd91a2 fix: keep packet and project paths apart, cefff3c559d1b714365ebd3303d811c4b1747290 chore: update task records
  pr: none

T-03 | Diagnostic read pairs | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DONE — 3 of 3 criteria met; only proven optional equal repeats become candidates, confirmed by an independent reading of the rules
  target_files: scripts/context_reads.py, scripts/check-context-reads.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 56 tests, AC coverage 3/3
         tdd: red digest — AC-12 → PairTests (14, first test_three_matching_reads_give_two_candidates_and_replay_data), OrderTests (8); AC-13 → ExclusionTests (4, first test_reviewer_and_resumed_worker_are_no_saving), UnknownTests (8), ConflictTests (5), CombinationTests (3); read-pairs → ResultTests (8), InputTests (6), all in scripts/check-context-reads.py
         tdd: red output — OUTPUT f951a348382a6bd374b20205128df2c8 | sha256:b66e1ee6b3fbac17530e04b04812c3e889b962fdd9bc538b6f3b0c645de636ee | exit:1 | capture:complete
         tdd: green output — OUTPUT 6f4a269b205decceebbb4470f207aabf | sha256:c7bdd9a985e5b9110c0fd8218d2dd2f69c780a53bf7a857bbae2f9e7e08463a4 | exit:0 | capture:complete
         verification: 56 tests pass on Python 3.13 and 3.12 (OUTPUT d9eaa46df0a64f2071525846ef8b3de0 | sha256:083c1a35ce2c98acbc9c4d50c197557b6424ddd34f2d0240ed58e0a7c5030810 | exit:0 | capture:complete), frozen suite unchanged; 108 of 117 altered copies detected, the other nine are judged equivalent; 29565 malformed records refused with ValueError only; 5000 reads take about 1 s of processor time
         architecture: the recorded change for scripts/context_reads.py still fits; no update applied
         not run: full contract validator, context tiering, context pack, obligation coverage and test runner suites (deferred to the final check)
  notes: context-packet: validator none — unavailable
         check: DONE, 3 of 3 criteria met on 89a96ca8; 115000 generated records equal an independent reading of the rules, 67 of 71 altered copies detected and the other four judged equivalent, 4032 malformed values gave only ValueError or a supported value
         Do Later: P-01 one shared place for the validation helpers; P-02 two more limits in the guide
         Optional: P-03 shorter suite, whose time is close to its target
         verification: review T-03 check none — unavailable
  branch: feat/repeated-read-diagnosis
  base_branch: feat/context-boundary-checks
  base_commit: cefff3c559d1b714365ebd3303d811c4b1747290
  commits: 940b18fec4bc0dff1d0b333e3871564633bce88d test: report only proven optional repeats as read candidates, 89a96ca8ffa516fb41aff8228e542ea2b9d59fc9 feat: report only proven optional repeats as read candidates, 577cb5b6a991cfc85a0df0ef9fa0f378673a3053 chore: update task records
  pr: none

T-04 | Commands, guidance and rollback | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DONE — 12 of 12 criteria met on cf54e768; the six applied proposals work, and the existing operations are unchanged, also with a closed or broken output
  target_files: scripts/measure-context.py, scripts/context-pack.py, scripts/context-pack.sh, scripts/check-context-query.py, scripts/check-context-boundary.py, scripts/check-context-reads.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md, workflows/context-pack.md, docs/CONTEXT-REQUESTS.md, docs/USAGE.md, docs/README.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 72 tests added in the three suites, AC coverage 12/12; 67 of them and 2 changed tests of the unit registration fail, 5 are pins
         tdd: characterize — the 5 pins, one case in test_damaged_grant_denies and one path in RELATIVE pass on the unchanged engines: PinnedMeterTests (3), PinnedHelperTests (2)
         tdd: red digest — AC-01 → RouteTests (4, first test_optional_lookup_leaves_the_mandatory_rows_unchanged); AC-02 → test_pages_of_a_real_file_join_to_its_exact_bytes; AC-03 → test_edited_neighbor_rejects_the_receipt_until_it_is_restored; AC-05 → test_replaced_grant_between_two_pages_prints_only_the_denial; AC-06 → test_hidden_diagnostic_of_a_failed_command_is_retrieved; AC-10 → test_every_refused_path_prints_the_same_without_being_opened, test_refused_paths_look_equal_from_outside_the_process; AC-12 → test_three_optional_reads_and_a_continuation_give_two_candidates; targeted-query → QueryCommandTests (15), QueryInputTests (4), QueryFailureTests (6); query-source → LiveSourceTests (13); context-boundary → BoundaryCommandTests (14), LiveDigestTests (4); read-pairs → CommandTests (7); boundary → PinnedMeterTests, PinnedHelperTests, RouteTests; registration → DeliveredDefinitionTest (2)
         tdd: red output — query OUTPUT fc0865b28c25cd0e6a4dcba65781dea0 | sha256:52169d7bedfbc6f3585bbf42c164a26c771ca0fb95ccbce1634da087272dee9e | exit:1 | capture:complete
         tdd: red output — boundary OUTPUT f47fe2f942189fef71899c7de70a87e5 | sha256:53f600494b0902b7960a23a1328b72aa5d2c492582baa0826a4bba6127855f49 | exit:1 | capture:complete
         tdd: red output — reads OUTPUT b6bc526d9b75e95d9073d1563d0b37b9 | sha256:9f6a6299951354eb6d59692ed863d00c349016ee1c7bf3b00bd5bd17cc605fab | exit:1 | capture:complete
         tdd: red output — registration OUTPUT 03d9299f1a54161117ffb5030ff4b6c5 | sha256:e31e103b0b8c0d08f8b89d51e6ebb6f5516c7221bd64d0677be043c26fe0e846 | exit:1 | capture:complete
         tdd: test added after RED — test_file_above_the_size_limit_is_unavailable; it was not observed failing first, two altered copies without or with a shifted limit fail it; no frozen test changed
         tdd: green output — query OUTPUT 39884913a4fb46b470bc7dcac77c9bc9 | sha256:d9ce3ee8f0cd436834d30715c52ddcd24fc1f92c38e74541e3e9f9833dfd74fd | exit:0 | capture:complete
         tdd: green output — boundary OUTPUT 2386c67a2228780e4fb81491fc0ba44f | sha256:05ba81d04861747cc47df8809f1054f92e5f7f4656e0a861a02feee50aaa18d2 | exit:0 | capture:complete
         tdd: green output — reads OUTPUT e4172de759d22ffaf61618551f01187b | sha256:5d356501a7037acf23d40e57d687180e0fc6a2dfb48879a886f21c71e328a1c9 | exit:0 | capture:complete
         tdd: green output — registration OUTPUT 1205e4ea764c41d603015889158be8cb | sha256:23b9c79f3987d0a963179f0fc318aa40156d243ddb1d077a3a38ff2c5a1d2226 | exit:0 | capture:complete
         verification: 109, 99, 63 and 5 tests pass on Python 3.13 and 3.12; 33 altered copies are all detected; raw results of 90 existing operations compared with the base engines, six differ only in the engine digest or the list of evidence operations
         verification: the generated references needed no change; deferred suites and the full validator were not run
         architecture: proposed delta for six scripts and the inventory count, not applied
  notes: context-packet: validator none — unavailable
         check: DONE, 12 of 12 criteria met on dc4ded36; 138 calls of existing operations compared byte by byte with 577cb5b6, also without the three modules; about 21000 damaged records gave only documented codes without a traceback or a refused value; 0 leaks in 6365 queries during exchanged links and directories
         check: the added size limit test is accepted, both altered copies fail it; no frozen test was weakened; the packet pins do not notice a wrong digest value, which the byte comparison covers
         Do Now: P-01 to P-04 text of the workflow section and the guide, run log spelling
         Optional: P-05 to P-07 closed standard output, limits of the live digest and of the pins
         not run: full contract validator and all suites that the description defers
         verification: review T-04 check none — unavailable
         tdd: accepted proposals — 6 tests added, no earlier test changed; all 6 fail on the files of dc4ded36
         tdd: red output — query OUTPUT 93365a8e7fa8834d8109f804e8bcf2a2 | sha256:d03a044e9253f6f74a15bb0d09142a04843a54267501805df2306e5ab397636e | exit:1 | capture:complete
         tdd: red output — boundary OUTPUT 9b619dac30a2b8b43b589bfa87c5d594 | sha256:35824952133e3bc11b56963ada5c9a7515fe9e51cf9cb3de26f9c9588762df6c | exit:1 | capture:complete
         tdd: red output — reads OUTPUT 077fbe6729a9b50c5f0b9d52be152b8e | sha256:4ad5dc2625b7d0f20bd97cef236c0983cbfc4ffe7a9dc8b1bf657806908538ad | exit:1 | capture:complete
         tdd: green output — query OUTPUT 58806d3a8cea2db6dcb67f44ad8d1953 | sha256:e3e8836c7ff9e9f52c02abbc0a6d6e91edacb49bca32c9cdfc1ce2cb52202856 | exit:0 | capture:complete
         tdd: green output — boundary OUTPUT 7c2e40bb2bd156e442c60e1563db263c | sha256:844b4edfea1b5b69812164f751657af99814daf63a157f55b2836b4ce239dda1 | exit:0 | capture:complete
         tdd: green output — reads OUTPUT 3e35554dd4ce115a612dd92cbef3a3e8 | sha256:61d3aed110d3f40183ca504a4e1d83db8c01138b8f41cf4970e8a12309e92ea8 | exit:0 | capture:complete
         verification: 112, 101 and 64 tests pass on Python 3.13 and 3.12; 19 altered copies of the changed part are all detected; the deferred suites and the full validator were not run
         check: DONE again on cf54e768; 138 calls of existing operations and 224 runs with closed or broken streams compared with 577cb5b6, the only differences are the engine digest, the list of evidence operations and the moment at which a reader stops; all 6 added tests fail on dc4ded36 and 7 altered copies are detected
         check: boundary ends with 0 without a complete record only under `python3 -u` with a short write, never through the launcher or with the documented options
         Optional: P-08 short write of an unbuffered output; P-09 refusal without a usable standard error
         verification: review T-04 check none — unavailable
  branch: feat/context-request-commands
  base_branch: feat/repeated-read-diagnosis
  base_commit: 577cb5b6a991cfc85a0df0ef9fa0f378673a3053
  commits: 3319e7bf6ea948da977d05c3d21a40625930c1c1 test: specify the context request commands and pin existing output, c0f0307fe0b464bf998822ab7a00544633e7d31b test: treat a file above the size limit as unavailable, dc4ded3690d57ee0e4716d5ca2f7cd495b9ab2f6 feat: offer optional commands for one more section of context, 34fea9938460491ff87d4998a5082080f8146054 test: stop after a denied request and report a closed output, cf54e768cb4196de139fdd7b21f22edaaf76696c fix: stop after a denied request and report a closed output, f22060e9ec8bc2f389d49928a4ecd30b35ed68a9 chore: update task records
  pr: none

T-05-fix-boundary-sources | Run logs closed to the boundary check and a complete guide | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — all 5 criteria met, run logs give one answer in every field and the example of the guide works by hand
  target_files: scripts/context-pack.py, scripts/check-context-boundary.py, docs/CONTEXT-REQUESTS.md
  blocker: none
  notes: the row and block ID is T-05 while the leaf runs, because the session checkpoint keys the directory by its number; the full fix ID returns after the execution receipt
         tdd: integration, contract — 9 tests, AC coverage 5/5
         tdd: red digest — AC-1 → test_receipt_of_a_run_log_gets_one_answer_below_every_base, test_base_that_is_or_leads_into_a_run_log_folder_stays_closed, test_link_to_a_run_log_gets_the_same_answer, test_external_log_store_is_closed_only_while_it_is_configured, test_no_other_field_tells_whether_a_run_log_exists; AC-2 → the same receipt tests; AC-3 → test_only_run_logs_are_closed, test_other_working_directory_changes_nothing; AC-4 → test_example_goes_from_two_pages_to_both_commands; AC-5 → whole suite; edge → test_missing_or_broken_meter_gives_no_answer
         tdd: red output — OUTPUT 4aa8f9a18e69142b1b5130341fbb2416 | sha256:5ea43467a8d6e3bbe800053f48618b64adab1444c1534a675908810d45d13ca0 | exit:1 | capture:complete
         tdd: fixtures of two earlier tests now copy the instruction meter beside the helper, because the command needs it; no assertion changed
         tdd: green output — boundary OUTPUT d9b6a818daa7885c3524b0561a41d9cf | sha256:3a8ee87de2c2924b88424cfe9a19ab554afdd90b59f5d7270db5deabbfd8dc07 | exit:0 | capture:complete
         tdd: green output — query OUTPUT 0155fda6d5c700dbca3003b8a60ad3c6 | sha256:b4babba664321c6feeafd0af587c0103831ba4deb6d5d76fba1e151df2cb98b3 | exit:0 | capture:complete
         tdd: green output — reads OUTPUT 8e8aa3f55b9914ffebeec0fc8c4a2550 | sha256:ea5681f031cac123fd56a6031712d3ec085145683a93d1d99cee8354702e6ce9 | exit:0 | capture:complete
         verification: 110, 112, 64 and 5 tests pass on Python 3.13 and 3.12; 12 altered copies are all detected; deferred suites and the full validator were not run
  notes: context-packet: implementer none — unavailable
  notes: context-packet: validator none — unavailable
         check: DONE, 5 of 5 criteria met on c879068c; the digest function gave the former answer for every ordinary file in 9252 comparisons over nine directories, each given as each of the four bases, and refused only run logs
         check: present, changed and absent run logs gave byte-identical results by command in eight kinds of record with a right and a wrong digest; a copy without the new check fails 38 cases
         check: the two changed fixtures only copy the instruction meter, their assertions are unchanged and the reason is sound
         Do Later: None
         Optional: P-01 page order in the example script; P-02 the meter as a requirement of `boundary` in `scripts/README.md`
         verification: review T-05 check none — unavailable
  branch: fix/boundary-run-logs
  base_branch: feat/context-request-commands
  base_commit: f22060e9ec8bc2f389d49928a4ecd30b35ed68a9
  commits: e6f22f15a4be947feee3acd42107b57d0eac63fe test: keep run logs closed to the boundary check, c879068c623d55ea23364eeac58ccc59f6f4aa98 fix: keep run logs closed to the boundary check, 57426c9004781cd982e76b80c24660519463a193 chore: update task records, 3558e15f25cb3291feeb503e8b51cd8c5223e06e docs: record the verified targeted context requests
  pr: none

## Execution Report
- T-01: reviewed — targeted query with authorization, safe pages and continuation, final independent verdict DONE
- T-02: reviewed — boundary decisions, reviewer view and optional lookup, final independent verdict DONE
- T-03: reviewed — repeated read pairs and replay fixture, final independent verdict DONE
- T-04: reviewed — three commands, live source, guide and registration, six accepted corrections, final independent verdict DONE
- T-05-fix-boundary-sources: reviewed — run logs closed to the boundary check and a tested example in the guide, independent verdict DONE

Completed 5, blocked 0, deferred 0, not reached 0. No composite.
spec-run: proposals retained for post-delivery review. P-01 to P-06 of T-04 were applied before its final verdict because they concerned a requirement or a false statement.
Deferred to the single final run of the specification: full contract validator, both Python versions of the three new suites, coverage suite, instruction, guard, inventory, packet, capture, deployment and test runner suites on the final revision.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Interface targeted-query — query(request, source, observe) returns exactly one record with status complete, page, fallback, invalid or denied, with the fields and reasons listed in the decision, and denied carries the status alone. | PASS: `query`, `_answer`, `_result`. ResultTests, InputTests. Own run: all five statuses by command, denied is exactly `{"status":"denied"}` |
| Interface query-source — grant, resolve, read, sections and source_revision answer from present bytes on every call, resolve never reveals whether a file exists, and sections returns every matching zero-based half-open byte range. The live source treats a file above 16 MiB as unavailable, and a grant of that size is denied. | PASS: `LiveSource`. LiveSourceTests, test_file_above_the_size_limit_is_unavailable. Own run: a replaced link, a granted missing file (`source_missing`), a directory and a file above 16 MiB (`source_unavailable`) gave the documented answers |
| Interface context-boundary — check_boundary(record, digest_of) returns exactly the listed result fields, with the mandatory rows, accepted and rejected receipts, lookup admission, reviewer view, withheld items, charges and separate discounts for one of the four boundaries. | PASS: `check_boundary`, `_decide`. ResultTests, MandatoryTests, BoundaryCommandTests, RunLogTests. Own run at c879068c: one record at all four boundaries, `current`, exit code 0, 33 mandatory rows |
| Interface read-pairs — assess_reads(record) returns exactly the listed result fields, with the number of assessed reads, pairs, excluded, unknown and conflicting reads, replay data and a for_review object with only excess bytes and elapsed time. | PASS: `assess_reads`. ResultTests, CommandTests of the reads suite. Own run: 15 page reads from three real queries gave 10 pairs and 812 excess bytes, twice the 406 bytes of the section |
| No source is read and no fact about its existence, size, name or position is reported before the grant and the resolved path are verified, and both are verified again before output. | PASS: `_authorize`, `_confirm`. AuthorizationTests, test_every_refused_path_prints_the_same_without_being_opened. Own run: ten kinds of refused path (existing, absent, links, run log, absolute and others) with two headings gave one single output, exit code and empty error text. The grant removed at each of the 12 source calls gave denied up to the second access check. `boundary` has no grant. It gives no digest for a run log (RunLogTests), and the guide restricts it to the coordinator because it tells whether another named file exists |
| Mandatory reading is the same for every strategy, and no supplemental result, receipt or read diagnosis satisfies or removes it. | PASS: `_required_row`, `_obligation_rows`. test_strategies_have_the_same_mandatory_rows, test_lookup_never_replaces_a_mandatory_reading. Own run: equal rows with and without the lookup, and a section receipt named for a mandatory file is `receipt_mismatch`. One delivery of a whole file through the query can complete its row, because the role received all bytes, and the guide says so |
| The joined content of all pages equals the bytes of the section, and no page splits a character or a CRLF pair or is empty. | PASS: `_page_end`, `_splits`. PageTests. Own run: 783 complete page sequences over generated text with multibyte characters, CR, LF, fences and headings joined to the exact bytes, 417 were refused with `limit_too_small`, all with limits below 4 |
| A continuation never delivers bytes after any change of the file, scope, epoch, request, dependency or rule version. | PASS: `_compare_cursor`, `_read_target`, `_page_start`. ContinuationTests. Own run: caller, role, attempt, epoch, limit, project and mode changed one at a time, and 11 forged cursors with a correct checksum, returned no content |
| Uncertainty leads to a direct search and the full governing contract, never to a partial answer that looks complete. | PASS: `_Fallback`, `_first`. FallbackTests. Own run: indexed mode, unknown and changed dependency and partial capture gave `fallback` with `direct_search` and `full_governing_contract`, and incomplete reading gave exit code 1 |
| An author conclusion, advice or a hint of either never reaches a reviewer before the saved first verdict, a sender receipt and an unknown item kind never reach the reviewer, and an unknown role, assessment or boundary never opens anything. | PASS: `_withholding`, `_optional_lookup`. HandoffTests, LookupTests. Own run: without a verdict, with a verdict of the sender or with a wrong digest only the first four kinds were shown. A receipt and the unknown kind `Conclusion` stayed withheld after the verdict, and the assessment `weird` opened nothing |
| Every actual transfer is counted under its own identity, and a cache discount never lowers the count or the bytes. | PASS: `_deliveries`, charges. ChargeTests. Own run: a repeat with a verified discount gave 8 deliveries, 1 repeat and 435 bytes instead of 7, 0 and 424 |
| The modules open no file, the commands write no file, and equal frozen inputs give equal results except transfer identity and time. | PASS: test_decision_opens_no_file, test_check_opens_no_file, test_assessment_opens_no_file. Own run: two equal queries differed only in `transfer`, reversed lists gave an equal boundary record, and `git status` was unchanged after every scenario |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 — Given a fresh packet and a request for one optional section, when evaluated, then the full packet and required direct reads remain in the receipt set. | PASS: RouteTests, test_optional_lookup_leaves_the_mandatory_rows_unchanged. Own run: packet and direct read rows are equal with and without the optional section |
| AC-02 — Given an authorized result spanning several pages, when evaluated, then concatenated ranges reproduce the source bytes and count without gaps. | PASS: PageTests, test_pages_of_a_real_file_join_to_its_exact_bytes. Own run: 5 pages of a real CRLF file with a nested heading and a fence joined to the source bytes |
| AC-03 — Given a changed neighboring prohibition without a new commit or a changed epoch, when evaluated, then the previous continuation and affected receipts are rejected. | PASS: test_edited_neighbor_rejects_the_receipt_until_it_is_restored. Own run: an uncommitted edit of the next section gave `source_changed` for cursor and receipt, and restored bytes gave the first record again |
| AC-04 — Given a requested indexed lookup without verified index coverage, an ambiguous heading or an unknown dependency, when evaluated, then a direct search and full governing contract are required. | PASS: FallbackTests. Own run: `index_unverified` and `dependency_unknown` by command, each with both next steps. The ambiguous heading is covered by the suite, which passed here |
| AC-05 — Given unknown access or revoked permission between two pages, when evaluated, then no source bytes or metadata are returned. | PASS: AuthorizationTests, test_replaced_grant_between_two_pages_prints_only_the_denial. Own run: replaced grant before the second page gave only the denial, exit code 1 and empty error text |
| AC-06 — Given a failed command whose diagnostic lies outside the preview, when evaluated, then the failure remains visible and the authorized full range is retrievable. | PASS: OutputTests, test_hidden_diagnostic_of_a_failed_command_is_retrieved. Own run: a command with exit code 3 and a diagnostic outside the preview gave `command_failed` and `exit:3`, and the returned arguments retrieved the diagnostic |
| AC-07 — Given a handoff with author conclusions, when evaluated, then only facts, versions, links and open questions reach the reviewer until the first verdict is saved. | PASS: HandoffTests, test_first_assessment_gets_only_the_first_kinds. Own run: conclusion, hypothesis and advice appeared only after the verified verdict of the named reviewer |
| AC-08 — Given a repeat query served from cache, when evaluated, then both transfers are recorded separately from any verified cache discount. | PASS: ChargeTests, test_repeat_from_the_cache_counts_as_a_delivery. Own run: both deliveries counted, the discount listed separately, a discount with outdated evidence left out |
| AC-09 — Given a valid first page and an uncommitted edit, when continuation is requested under unchanged rights, then fallback returns no further excerpt and the partial result is discarded. | PASS: ContinuationTests. Own run: `fallback`, `source_changed`, `discard_partial` true and no content |
| AC-10 — Given a forbidden path and an absent path outside the permitted root, when queried, then both return the same denied status without counts, filenames or offsets. | PASS: test_refused_paths_look_equal_from_outside_the_process. Own run: byte-identical results for the existing forbidden file, the absent file and the path outside the base |
| AC-11 — Given no index and a directly verified unique heading, when a bounded direct query is issued, then the first page contains the requested bytes. | PASS: test_direct_request_without_an_index_returns_the_first_bytes. Own run: the example of the guide, copied unchanged, returned the first 4096 bytes of its section |
| AC-12 — Given three matching optional reads, when assessed, then two repeats enter a replay fixture without changing the current task. | PASS: PairTests, test_three_optional_reads_and_a_continuation_give_two_candidates. Own run: three equal reads of each page gave two repeats each, and no file changed |
| AC-13 — Given an independent reviewer and a resumed worker reading identical bytes, when classified, then neither read is a saving. | PASS: ExclusionTests, test_reviewer_and_resumed_worker_are_no_saving. Own run: 15 reads marked as independent assessment or resume gave 15 exclusions, no pair and 0 bytes |

### Off-limits
| Constraint | Status |
|---|---|
| No change to mandatory loads, complete fresh packet consumption or direct reading of modified files. | PASS: no rule is in the diff, and the workflow section is optional and names no load. PinnedHelperTests. The existing steps of the packet workflow are unchanged in the diff |
| No change to the output or exit codes of any existing operation of the instruction meter or the packet helper. | PASS: PinnedMeterTests and PinnedHelperTests, which also pass with both engines of 8c4e8ba8. Own run, repeated at c879068c: 57 calls compared with that revision without the three modules. Equal apart from the engine digest in two JSON records and the new operation name in one usage text |
| No global index, content cache, durable store, session or additional access grant. | PASS: the diff has no index, cache, store or session code. test_input_stays_unchanged. Own run: `git status` unchanged, cursor recomputed from live files on each page |
| No call of the new commands by a hook, installer or mandatory workflow step. | PASS: search of `hooks/`, `harness/`, `rules/`, `workflows/` and `scripts/sync.sh` finds only the optional section of `workflows/context-pack.md`. test_grant_with_another_digest_or_unsafe_path_denies shows that nothing is delivered without a grant |
| No network access, live data, paid run, deployment or edit of installed copies. | PASS: imports of the three modules and both engine diffs hold no network code. Own run: all scenarios used temporary synthetic files, and no installed copy is in the diff |
| No change to the frozen validator inventory, its baseline or its check identities. | PASS: no file under `tests/` and no validator file in the diff. DeliveredDefinitionTest passed, 5 of 5. The validator itself passed in the final run |
| No change to scripts/capture-output.py, scripts/obligation_coverage.py or existing receipts. | PASS: neither file is in the diff. test_coverage_beside_no_transform_stays_unavailable. Own run: records of the unchanged coverage command and the unchanged capture helper were used without repair |

### Check Findings
- No check that was run failed at c879068c. On Python 3.13 and 3.12: `scripts/check-context-query.py` 112 of 112, `scripts/check-context-boundary.py` 110 of 110, `scripts/check-context-reads.py` 64 of 64. On Python 3.13: `scripts/check-run-tests.py DeliveredDefinitionTest` 5 of 5, `scripts/gen-docs.py --check` and `scripts/lint-instructions.py` exit code 0.
- The final run on `57426c90` passed: contract validator (1010 passed, 0 failed, 2 skipped), instruction lint, context tiering, deployment, inventory and guard suites. The packet, capture, scoped verification and finalization record suites failed in one test each, which compares the file count in the architecture record. See `### Failed attempts`. `run-tests.sh` supports only Linux and was not run, its own suite passed. See `## Final Verification`.

verification: review task contract none — unavailable

## Code Review

### Findings
1. **important, resolved** — `scripts/context-pack.py`, `live_digest`, and `docs/CONTEXT-REQUESTS.md`, Limits. `boundary` has no grant and does not refuse run logs, while the query does. A receipt with an invented digest is rejected with `source_changed` for an existing file and with `source_missing` for an absent one, also for `work:logs/runs/a.jsonl`. With the right digest the receipt of a run log is accepted. No content or name is printed, and the design lets only the coordinator run the command. Expected: `live_digest` returns null for a run log, as the query and the coverage command do, and the guide says that `boundary` tells whether a named file exists and must not be offered to a restricted role.
   - Evidence: raised from optional by the orchestrator and repaired in c879068c. By command, a present, a changed and an absent run log gave byte-identical output, exit code and error text for receipts, section receipts, dependencies, rules, discounts, verdicts, handoff items and requirements, with a right and a wrong digest. 9252 comparisons of the old and new digest function over nine directories, each as `root`, `work`, `task` and `packet`, differ only for run logs. Links, a base inside a log folder, letter case, U+017F and a configured external store are closed. Names such as `my-logs/runs/a.md`, `logs/runs2/a.md` and `logs/runs/a.txt` are still accepted. A missing, broken or older instruction meter gives exit code 3 for `boundary`, and `check` is unchanged. The guide restricts the command to the coordinator.
2. **important, resolved** — `scripts/context_boundary.py`, `_reading_checks`, and the guide. If a section covers a whole file (`# Plan` at the start), one `complete` query result can be recorded with a null heading, and the mandatory `load` row becomes `current`. The same role received all bytes in one delivery, so no reading is lost, but the guide says without this exception that no command replaces a mandatory load. Expected: one sentence about this case.
   - Evidence: raised from optional by the orchestrator. The guide names this special case directly after the statement about mandatory loads, and the behavior equals the statement.
3. **important, resolved** — `docs/CONTEXT-REQUESTS.md`, Check a boundary and Find repeated reads. The guide alone does not show how to build the input. It never names `transfer`, `section_start` and `section_end` of the query result or how pages become one receipt row (`transfer_ids`, `start`, `end`, `file_digest`), and it has no example. It says that the boundary module defines all fields, but the forms of receipts and transfers stand in `scripts/obligation_coverage.py`. This review needed the module source and the task design. Expected: one short example that goes from two pages to a receipt row and a read.
   - Evidence: raised from optional by the orchestrator. The example was followed by hand from the text: two pages, `build.py`, exit codes 0, 1 and 0, `section-1` accepted and no pair, as stated. The guide now names the module that defines receipts and transfers.
4. optional — `scripts/context_boundary.py` and `scripts/context_reads.py`. `_require`, `_fields`, `_list` and `_choice` are identical, and `_Parts` and `_coverage_input` are similar. `discard_output` is identical in both engines. A changed coverage input needs two edits, but a forgotten one is refused and fails the suites, so it cannot give a silent wrong result. The open proposal is no more than optional.
5. **optional, resolved** — `knowledge-deltas.json`, rows of the three modules. They do not name the commands `evidence query`, `boundary` and `reads` or the guide, unlike the row of `scripts/obligation_coverage.py`. The row of `scripts/context-pack.py` names its two commands, but no row names `evidence query`. The active task entry still says that validation follows and needs its usual update.
   - Evidence: the pending rows now name the three commands and the guide, and the row of `scripts/context-pack.py` names the run log rule of the meter. All seven entries fit the present files, and the count of 188 is still right. The entry of the active task still says that all 4 subtasks are reviewed and needs its usual update.

### Summary
Open: 0 critical, 0 important, 1 optional (finding 4, deferred). Resolved: 3 important (findings 1 to 3) and 1 optional (finding 5). Reviewed at c879068c against 8c4e8ba8. The full review was made at f22060e9, and the change since then was read completely. The parts fit together: real query pages, transfers, a coverage record, all four boundaries, a blind handoff and the read diagnosis were joined without changing a value. No leak of content, name or existence was found in the query, its errors, exit codes or cursors. Without the three modules the new commands end with exit code 3 and the existing operations are unchanged. The tree has 188 Python files on the top level of `scripts/`, as the delta says. No planning identifier, non-English text or dead code was found in product files. No test was weakened or skipped without a stated host reason. Two retained proposals about unbuffered output (P-08, P-09 of T-04) were not repeated here. One altered copy without the new run log check was made and is detected. Two optional proposals for the last leaf stand in its own section.

verification: review task review none — unavailable

## Issue List

Critical and important findings are approved, optional findings are deferred. The orchestrator raised issues 1 to 3 to important, because the first touches the closed run logs and the other two leave a user without the needed statements.

### Approved
1. Keep run logs closed to the boundary check
    Reason: approved, raised to important. The query refuses run logs, and the boundary check must not reveal whether one exists.
2. Say in the guide when a section counts as the whole file
    Reason: approved, raised to important together with issue 3, one sentence in the same guide section.
3. Show in the guide how query pages become a receipt and a read
    Reason: approved, raised to important. The input cannot be built from the guide alone.

### Deferred
4. Move the shared input helpers of the two modules into one place
    Reason: deferred, optional finding 4 of the code review. A forgotten edit is refused and fails the suites.
5. Name the commands and the guide in the pending architecture rows
    Reason: withdrawn as a fix. The orchestrator corrected the pending shared records directly, no product file is involved.

## Fix-Tasks
fixes-created: complete
fixes-count: 1
Created: T-05-fix-boundary-sources

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|-------|----------|--------|--------|--------|--------|----------|--------|
| #1 Keep run logs closed to the boundary check | important | pass | pass | pass | pass | shared | T-05-fix-boundary-sources |
| #2 Say in the guide when a section counts as the whole file | important | pass | pass | pass | pass | shared | T-05-fix-boundary-sources |
| #3 Show in the guide how query pages become a receipt and a read | important | pass | pass | pass | pass | shared | T-05-fix-boundary-sources |

Evidence: the command engine, one suite and the guide are three files. The fix applies an existing rule to one more command. No workflow calls the command. No stored schema changes.

## Improvement Proposals (T-01)

### Do Now
- P-01: Add one case to `test_damaged_grant_denies` for a grant that lists an unsafe path such as `root:../x` beside the needed paths. The module denies it, but removing `_require(all(map(_is_safe, grant["paths"])))` leaves all 67 tests passing.

### Do Later
- P-02: State three limits in the guide of the commands. The outcome and capture status come from the reference text of the caller and are not compared with the manifest. A cursor whose file digest was replaced on purpose equals a genuine cursor of the new file. A cursor contains the digest of the whole file even when the grant does not list `content_digest`.

### Optional
- P-03: An empty range from `sections` gives `limit_too_small`, although no limit would help. A section contains its heading and is never empty, so only a faulty source causes this. An own check would name the cause.

## Improvement Proposals (T-02)

### Do Now
None

### Do Later
None

### Optional
- P-03: Add two paths that differ only in letter case, such as `root:A.md` and `root:a.md`, to `RELATIVE` in the suite. The module keeps them apart, but a copy that lowers the relative part passes all 75 tests.

## Improvement Proposals (T-03)

### Do Now
None

### Do Later
- P-01: `_require`, `_fields`, `_list`, `_choice`, `_instant`, `_Parts` and most of `_coverage_input` stand almost equal in `scripts/context_reads.py` and `scripts/context_boundary.py`. Move them to one shared module, so that a changed field of the coverage input needs one edit.
- P-02: State two limits in the guide of the commands. A change of content between two reads shows only through a read of the same path and range, not through a transfer without a read or a read of an overlapping range. When the record loses the transfer ID of one of two reads that share a delivery, the dispute is no longer visible and the other read counts as proven.

### Optional
- P-03: The suite needs about 4.0 s of processor time against its target of 5 s, and took 5.1 s once on a loaded machine. Fewer cases in the largest loops would leave a margin.

## Improvement Proposals (T-04)

### Do Now
- P-01 (applied): Say in `## Supplemental lookup` of `workflows/context-pack.md` that a denied result stops the work that depends on it. The fixed last line sends every result that is not complete to a direct read, also a denial, which contradicts REQ-05. A sentence before the last line keeps the anchor.
- P-02 (applied): In `docs/CONTEXT-REQUESTS.md`, limit the sentence about equal refusals to files that the grant does not list. A granted file that does not exist gives `fallback` with `source_missing` and not `denied`.
- P-03 (applied): In `docs/CONTEXT-REQUESTS.md`, name the finished coverage record as part of the boundary input. Without it the decision is always `incomplete`, although every row is current. Say also that `incomplete` covers a changed mandatory file, and that `boundary` counts a file behind a link as missing.
- P-04 (applied): Use `casefold()` instead of `lower()` for the run log check in `LiveSource.locate`. On APFS a spelling of `logs` with U+017F in place of the last letter names the same file and is delivered when a grant lists exactly this spelling.

### Do Later
None

### Optional
- P-05 (applied): `evidence query` with a closed standard output ends with a traceback and exit code 1 instead of 3, because the write is outside the guarded part of `query_command`.
- P-06 (applied): `live_digest` reads files of any size into memory (700 MB for a file of 700 MB) and lets a `MemoryError` through, although its text says that it raises nothing. The command still gives exit code 3. Hash in blocks or name the missing limit in the guide.
- P-07: The packet pins hide digests and sizes, so a wrong `digest` function passes them. Compare the printed packet digest with the SHA-256 of the packet file in one pinned case.
- P-08: Under `python3 -u` a short write is not noticed. With a file size limit of 1024 bytes `boundary` and `evidence query` leave 1024 bytes and exit with 0. Compare the number of written bytes or always write through a buffer. The launcher and the documented options are not affected.
- P-09: A refusal whose standard error has no reader gives exit code 120 without a record, and with a closed standard error the message stands before the record on standard output. Both are the behavior of the existing operations. Name them in the guide or guard `diagnostic` for the two packet commands.

## Improvement Proposals (T-05)

### Do Now
None

### Do Later
None

### Optional
- P-01: The script of the example sorts the page files by name, so `page-10.json` stands before `page-2.json`. The example has two pages and works. A user who copies the script for ten or more pages gets a receipt with `transfer_mismatch`, never a wrong acceptance. Sort by the `start` of each page.
- P-02: The row of `scripts/context-pack.py` in `scripts/README.md` says that both commands load their module only then. Add that `boundary` also needs `scripts/measure-context.py`, as the guide and the pending architecture row already say.

## Deferred
- Move the shared input helpers of the two modules into one place — optional, no requirement or criterion depends on it. [source: issues]

## Final Verification
verification-record: {"observed_at": "2026-12-30T19:34:49Z", "source_tips": {".": "57426c9004781cd982e76b80c24660519463a193"}, "provenance": "Independent task-wide reviewer for the contract and code. The orchestrator, who wrote no implementation or test, ran the commands once.", "coverage": "The complete change on macOS with Python 3.13.18, the three new suites also with Python 3.12. Only result lines of the combined output are kept as stdout. Not covered: Linux, Python 3.11, scripts/run-tests.sh, which supports only Linux, live data, tests/golden-runs.py and the private hygiene patterns. Four more suites ended with one failed test each and are listed below under Failed attempts, not here.", "commands": [{"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "OK\n  Passed: 1010\n  Failed: 0\n  Skipped: 2", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-query.py"], "exit_code": 0, "stdout": "Ran 112 tests in 5.279s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-context-query.py"], "exit_code": 0, "stdout": "Ran 112 tests in 6.076s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-boundary.py"], "exit_code": 0, "stdout": "Ran 110 tests in 12.621s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-context-boundary.py"], "exit_code": 0, "stdout": "Ran 110 tests in 10.458s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-reads.py"], "exit_code": 0, "stdout": "Ran 64 tests in 4.441s\nOK", "stderr": ""}, {"argv": ["python3.12", "-I", "-B", "scripts/check-context-reads.py"], "exit_code": 0, "stdout": "Ran 64 tests in 4.586s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-obligation-coverage.py"], "exit_code": 0, "stdout": "Ran 423 tests in 17.168s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/lint-instructions.py"], "exit_code": 0, "stdout": "info reserved-names-absent claude\ninfo reserved-names-absent codex", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-lint-instructions.py"], "exit_code": 0, "stdout": "Ran 133 tests in 151.727s\nOK (skipped=1)", "stderr": ""}, {"argv": ["bash", "scripts/measure-context.sh", "check", "--root", "."], "exit_code": 0, "stdout": "Instruction check: passed", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-context-tiering.py"], "exit_code": 0, "stdout": "Ran 291 tests in 116.279s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-gen-docs.py"], "exit_code": 0, "stdout": "Ran 16 tests in 9.581s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-run-tests.py"], "exit_code": 0, "stdout": "Ran 266 tests in 231.200s\nOK (skipped=88)", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-deploy-skills.py"], "exit_code": 0, "stdout": "Ran 101 tests in 322.849s\nOK", "stderr": ""}, {"argv": ["python3", "-I", "-B", "scripts/check-inventory-amendment.py"], "exit_code": 0, "stdout": "Ran 5 tests in 80.367s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-oracle.py"], "exit_code": 0, "stdout": "Ran 27 tests in 28.878s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard.py"], "exit_code": 0, "stdout": "Ran 6 tests in 0.168s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-production.py"], "exit_code": 0, "stdout": "Ran 2 tests in 0.015s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-guard-regressions.py"], "exit_code": 0, "stdout": "Ran 24 tests in 0.139s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-allowlist-guard.py"], "exit_code": 0, "stdout": "Ran 1 test in 0.101s\nOK", "stderr": ""}, {"argv": ["python3", "-B", "tests/validator-runtime-external-source-guard.py"], "exit_code": 0, "stdout": "Ran 5 tests in 5.643s\nOK", "stderr": ""}]}

### Failed attempts
- In the same run `check-capture-output.py` (187 tests), `check-context-pack.py` (128), `check-scoped-verification.py` (214) and `check-finalization-record.py` (78) returned 1. Each has exactly one failure: the architecture record names 182 Python files and the tree has 188.
- Cause: a specification worktree leaves shared records unchanged until Finalization, which applies the pending text of `knowledge-deltas.json`. No code of this task is involved.
- The four failed tests were repeated in an exported copy of the same tip with exactly this pending text applied, and all four passed. The rest of these suites was not repeated.
- Required before the integrated branch is published after Finalization: the same four tests pass on the real tree.

## Spec Sync
sync: complete
synced_at: 2026-12-30T19:35:27+00:00
deltas: 1 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 1)
spec: .ai/specs/completed/052-targeted-context-requests.md

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"235467a200ae66051ec88d56d73fbbdbb8ec51501a9069498575eb608f87daa0","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"70e1e5110c73974a93fa729d0dca5f622c778badf70ad8cbdb85072b88952ac1","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"603e3b379e7cafac8c058066edbb032a64e7e7e28142b704e6b94d0173563511","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"266985ff082dc1070a0f67f630f7998434f2ae648283c79622996759a86edf34","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"7456287453ce480449415a37d18e2c7390ccd9a3bef5de54a1197c6afd3e9a65","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"d15c73d3438fcdde57b201303c21957cead6b66e87cf4c4dc7bf1a3b984c7614","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"a8d2ba191cabe3f69d75754f1b02c0f1c8e4f128794fa8888285c08a69f52e03","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"11bb835c0d4f5abef6112f36a9f2549d7c1cae5e72bbeebf1e62533e0d1c0ed5","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"e83fb04a3a13bf260e539ba2a982aa46204c4101635d5ae848adebb4d8418d16","effort":null,"evidence":["session tool schema and stated session identity, 2026-12-30","fresh worker dispatched without overrides in this session on 2026-12-30"],"kind":"session-default","model":null,"observation_date":"2026-12-30","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"fresh worker dispatched without overrides in this session on 2026-12-30","row_sha256":"7cab2696605fa46e5c58fd78ac6e34dff862ceb633144fac3331f47d8db3fd64","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Effort Decisions
- T-01.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-01.validator.1 | claude | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-02.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-03.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-04.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none
- T-05.implementer.1 | claude | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 1d15a7872359c3aa6a8fae43cb2e9222ddb776b2b68285b367c57c0f4ce9c6fa none none none

## Effort Bindings
grant: T-01.implementer.1 execution_id 13969177227e414494ab3186aa9fc355
grant: T-02.implementer.1 execution_id faf1fd4be3c14bfbb8a212f61248dae6
grant: T-03.implementer.1 execution_id fb5d9f33f9da4444962e69f113ce2063
grant: T-04.implementer.1 execution_id 4d2551ae937046d1b798a40dfd1e8d2e
grant: T-05.implementer.1 execution_id 63f6ef02a95d4a1b8d60aae7369667c5
