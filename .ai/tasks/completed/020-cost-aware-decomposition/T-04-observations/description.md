## Goal
Summarize recorded attempts, reviews, packet sizes and repairs without estimating cost.

## Context
- Dependencies: T-03. Use the accepted specification, current workflow contracts and preceding interfaces.
- Constraints: Offline standard library only. Keep the default validator and existing tests unchanged. Preserve prior test assertions.
- Purpose: Observed overhead has a single independently verifiable outcome.

## Scope
- **In scope:** Summarize recorded attempts, reviews, packet sizes and repairs without estimating cost.
- **Out of scope:** Scheduling, price estimates, legacy migrations and live deployment.
- **Target files:** scripts/decomposition.py, scripts/decomposition_engine.py, scripts/check-decomposition.py

## Steps
1. Read bounded explicit observations and local review records.
2. Join packet digests and repair events.
3. Preserve missing evidence and sanitize malformed data.
4. Test canonical output, privacy and input errors.

## Acceptance Criteria
- Summarize recorded attempts, reviews, packet sizes and repairs without estimating cost. All applicable scenarios below pass for this component.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-05 (REQ-08, NFR-01) — Given the delivered tree, when imports are scanned by AST, then both helper files use only standard-library modules and neither imports `subprocess`, `socket`, `urllib`, `http`, `ssl` or `multiprocessing`. When entry-point references are checked, then no validator, sync or CI invokes the helper or suite, only `verify` appears in the changed Discovery/batch workflows, and the usage documentation directs alternate policy evaluation to the completed golden-run process. The structural rule forbids splitting solely for a cheaper model.
  - AC-15 (REQ-22, NFR-02–NFR-04) — Given F0, two `verify` runs print identical bytes and leave every fixture and temporary helper directory entry unchanged, including bytes, mode and mtime for files and no added or removed entries. Apply the same snapshot assertion to two `overhead` runs. An unknown option, a repeated `--task`, a missing `plan.md` and a non-UTF-8 `plan.md` each exit 2 with empty stdout and one stderr line matching C-2 that contains no fixture text; `ast.parse` of `scripts/decomposition.py` with `feature_version=(3, 7)` succeeds; running the entry in-process with `sys.version_info` patched to `(3, 10, 0)` exits 3 with `unavailable: python` before the engine is loaded; and an engine replaced (in a temporary copy) by one raising `RuntimeError` exits 2 with `internal-error: RuntimeError`.
  - AC-17 (REQ-25, REQ-26) — Given F0 after execution with a spec 015 DM-10 summary file (T-01 attempts 1/1), `verification/reviews/T-01/1.json` (a valid 017 DM-7 `review_record` object, `scope: full-leaf`, two checks `executed`) and `2.json` (likewise valid, `scope: finding-led`, one `executed`, one `reused`), T-01 notes with two `context-packet:` entries, spec 014 DM-8 records for both digests, a valid composite `full-integration` record for T-03, and `## Repair Episodes` holding `- T-01.E1 | opened | …`, `- T-01.E1.A1 | reserved | slot local | …` and `- T-01.E1 | closed | …` lines, when `overhead` runs with both options, then T-01 shows `attempts {"implementer":1,"validator":1}`, `reviews {"records":2, "scopes":{"finding-led":1,"full-leaf":1},"checks_executed":3,"checks_reused":1}`, `packets.count` 2 with per-part byte sums equal to the records, `repairs {"episodes":1,"attempts":{"local":1, "escalated":0},"closed":1}`, T-02 shows `repairs` with all zeros, `sources` lists both files with their SHA-256 sorted by `input`, and `not_reported` is `["cost","tokens","tool_output_bytes"]`. T-03 reports one `full-integration` record. Rerunning on identical evidence produces byte-identical stdout with no raw note text.
  - AC-18 (REQ-26) — Given the same task without options, without `verification/`, with no `context-packet:` entries and without `## Repair Episodes`, then every leaf has `attempts`, `reviews`, `packets` and `repairs` `null`, `unavailable` holds one entry per leaf and field with reasons `controller-summary-absent`, `no-records`, `no-packet-entries` and `no-repair-ledger`, `sources` is `[]`, and none of those absent observations is represented as a zero. Given a records file missing one digest, `packets.bytes` is `null` with `context-record-missing`; given a summary naming `T-09`, exit 2 `summary-mismatch`. A summary with the same leaf IDs and a different `task_id` also exits 2 `summary-mismatch`. A malformed explicit option file exits 2 with `input-invalid` and empty stdout. A wrong-scope review record at `2.json` makes that subject's `reviews` null with `review-record-invalid:2.json`. A duplicate packet digest with conflicting counts makes the aggregate bytes null with `context-record-conflict` while preserving the count. Invalid, missing and duplicate validation statuses yield null with no-validation-status and expose no raw text.
  - AC-21 (REQ-29) — Given the delivered tree, then `workflows/discovery-decompose.md`, `workflows/discovery-design.md`, `scripts/decomposition.py` and `scripts/decomposition_engine.py` contain neither `effort-input` nor `quality_floor`, and no DM-7 or DM-9 key contains `complexity`.
- **Edge cases:** Exercise invalid, absent and conflicting evidence affecting this component. Shared cases cover only the current boundary until combined Validation.
