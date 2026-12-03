## Goal
A captured preview of a failing pytest, unittest, contract-validator or compiler-style run shows the recognized failure records first, with counts taken only from the tool's own summary and an exact pointer to the first record not shown.

## Context
- Dependencies: T-01 (preview layout, budget, `--parser auto|none`, manifest `diagnostics` and `preview` objects, the `parse` seam).
- Constraints: DM-5 patterns, summary rules, parser order (stderr then stdout, by offset) and the 20-digit count bound; REQ-31 auto-selection order; REQ-32/REQ-33 counts only from summaries, `unknown` otherwise; REQ-34 long lines are never matched and are counted; DM-4.4 step 1 (records get `⌊T/2⌋` only when records exist, block omitted when header plus first record do not fit); deterministic, versioned parser identifiers.
- Reason: diagnostic extraction is a separate component with its own acceptance cluster (selection, counts, record placement); it plugs into the existing `parse` seam and the excerpts budget.

Off-limits: no change to `scripts/validate-contracts.sh` or any file under `tests/`; a parser never changes the command outcome, the capture status or the exit code; no parser is added beyond the four of DM-5 (Q-04 stays open).

## Scope
- **In scope:** explicit `--parser <id>` values `pytest@1`, `unittest@1`, `orchestrail-validator@1`, `locations@1`; the four parsers' record and summary patterns; auto-selection; counts and `unknown`; `long_lines`; the diagnostics block in the excerpts layout with fitting record prefix, `shown`, and `next=<stream>:<offset>`; manifest `records_shown` and `next_record`; parsing from the stored files in bounded memory.
- **Out of scope:** stream layout, rendering and binary handling (T-01); retrieval of the next record with `read` (T-04 adds that assertion).
- **Target files:** `scripts/capture-output.py`, `scripts/check-capture-output.py`

## Steps
1. Accept the four parser identifiers for `--parser` and record `selection: explicit` for any explicit value.
2. Implement a streaming line reader over the stored text streams: split at LF, count raw bytes before LF against the limit, skip and count long lines, decode eligible lines with `errors="replace"` after removing one trailing CR, in stderr-then-stdout order.
3. Implement `pytest@1`: `FAILED`/`ERROR` records and the last summary line with its count items.
4. Implement `unittest@1`: `FAIL:`/`ERROR:` records, the last `Ran` line and the first later result line, item counts, and `passed` derived or `unknown`.
5. Implement `orchestrail-validator@1` (`[FAIL] ` records and the summary block after the last `=== Contract Validation ===`) and `locations@1` (`path:line[:col]: ` records, all counts unknown).
6. Implement REQ-31 auto-selection by first summary occurrence, then `locations@1` with at least one record, otherwise none; apply duplicate-field and over-20-digit rules.
7. Render the diagnostics block in the excerpts layout per DM-4.4 step 1 with exact record ranges, compute `shown` and `next`, and reduce the stream budget `E` by the emitted bytes; keep the `whole` layout's `shown = records`.
8. Add the parser and placement suite cases, including a real `python3 -m unittest` fixture module, and run the whole suite.

## Acceptance Criteria
- AC-01 (spec AC-02, without the `read` assertion): 4,000 passing lines, 500 `FAILED tests/test_a.py::test_<i> - AssertionError` lines and `==== 500 failed, 4000 passed in 1.23s ====` with exit 1 at `M+2048` give exit 1, `command: exit:1`, `parser=pytest@1 records=500`, `failed=500 passed=4000 errors=0 skipped=0`, `0 < shown < 500`, record lines equal to the first `shown` FAILED lines with correct ranges, `next=stdout:<start>` where the stored stdout bytes at that offset begin with `FAILED tests/test_a.py::test_<shown+1>`, and `truncated: yes`; at limit `M` with the padded `FAILED test_zero_fit` record and explicit `pytest@1`, the result has `records=1 shown=0 next=stdout:0`, no diagnostics block and a well-formed OUTPUT line.
- AC-02 (spec AC-22): pytest, unittest, validator, location and free-text outputs auto-select `pytest@1`, `unittest@1`, `orchestrail-validator@1`, `locations@1` and none; `--parser none` on the pytest output selects none with `selection: explicit`.
- AC-03 (spec AC-23): the unittest case gives `failed=2 errors=1` and `passed` equal to the module's passing count; the validator case with `Passed: 7`, `Failed: 2`, `Skipped: 1` gives `passed=7 failed=2 skipped=1 errors=unknown`; free text `All tests passed` with exit 1 gives `parser=none records=0`, all four counts `unknown`, label `exit:1` and helper exit 1.
- AC-04 (spec AC-24): at `M+512` with `--parser pytest@1`, a `FAILED x` line followed by 10 KiB of `y` and a second line `FAILED z` gives `records=1` and `diagnostics.long_lines` 1.

## Test Plan
- **Level:** integration, contract — real captured runs (including a real unittest process) asserting preview and manifest fields.
- **Scenarios:**
  - AC-01 → large pytest-shaped output; counts, record prefix, ranges, `next` offset checked against stored bytes; zero-fit case.
  - AC-02 → five output kinds under auto-selection; explicit `none`.
  - AC-03 → unittest, validator and free-text count assertions.
  - AC-04 → long-line exclusion and count.
- **Edge cases:** summaries in stderr versus stdout, CRLF lines, missing unittest result line, duplicate count fields, counts over 20 digits, binary streams supplying no diagnostics, records that do not fit the diagnostics budget.
