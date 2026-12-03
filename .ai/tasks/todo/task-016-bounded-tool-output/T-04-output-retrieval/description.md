## Goal
Workers can retrieve an exact byte range or a whole stored stream and verify an output reference, receiving bytes only after the whole stored stream matches its manifest and an explicit error for any missing, corrupt or changed artifact.

## Context
- Dependencies: T-01 (store, manifest, OUTPUT line), T-02 (fault-case artifacts verified here), T-03 (the `next` record retrieved here).
- Constraints: DM-1 safety checks on open descriptors (owner, mode, type, link count 1, no-follow, non-blocking); C-3 "Retrieval and verification" (strict manifest schema and canonical encoding, whole-stream hash in the same pass that copies the requested bytes into a private bounded-memory response under the store, output only after comparison); DM-7 read log with an exclusive advisory lock, incomplete-suffix repair and single-write append; DM-8 `verify` result object; C-2 codes and exits for `read` and `verify`; `--work` selects the store.
- Reason: retrieval and verification form one read-only component with its own acceptance cluster; they complete the read and verify parts of earlier criteria.

Off-limits: `read` and `verify` never run the original command and never modify an artifact except appending complete `reads.jsonl` records and repairing an incomplete trailing record; no change to `scripts/validate-contracts.sh` or any file under `tests/`; no subcommand deletes artifacts (REQ-45).

## Scope
- **In scope:** `read --artifact <id> --stream stdout|stderr (--full | --offset <B> --length <N>) [--manifest-sha256 <hex>] [--work <dir>]`; `verify --reference "<OUTPUT line>" [--work <dir>]`; DM-6 grammar parsing; artifact-id validation before any open; symbolic-link and unsafe-entry handling; the read log; the usage text naming exactly `run`, `read`, `verify` and `limits`; read and verify assertions that complete earlier criteria.
- **Out of scope:** capture, preview and parser behaviour (T-01–T-03); hook recognition (T-05).
- **Target files:** `scripts/capture-output.py`, `scripts/capture-output.sh` (usage comment only), `scripts/check-capture-output.py`

## Steps
1. Add the `read` and `verify` grammars of C-1 and update the launcher's usage comment and the engine's usage text to name exactly the four subcommands.
2. Resolve the store through the first Git form with `-C <--work>` and open store, artifact directory and files with the DM-1 checks; ignore entries that are not 32 lowercase hex names; map unsafe or missing entries to `artifact-missing`, `artifact-corrupt` or `io-error`.
3. Parse the manifest strictly (exact keys at every level, types, no duplicates, finite numbers, `schema_version` 1, canonical bytes, id equal to the directory name) and compare `--manifest-sha256` when given.
4. Validate the range against the manifest (`range-invalid` for out-of-bounds; `usage` for length 0 or negative forms), hash the whole opened stream while copying the requested bytes into a private temporary response under the store, compare size and digest, then emit the response; leave stdout empty on every earlier failure and return `io-error` on a stdout failure without appending.
5. Append one DM-7 record through `append_read_record` under an exclusive lock on the opened log, repairing an incomplete suffix first; on any log failure keep the successful read and print one `read-log-failed` line.
6. Implement `verify`: parse the reference, compare manifest digest, outcome label and capture status, check both streams' size and digest, and print the DM-8 object (artifact fields only on success; id kept only for a well-formed reference).
7. Add the retrieval, verification, read-log and immutability suite cases and the read/verify assertions for the artifacts of T-01–T-03 criteria, then run the whole suite.

## Acceptance Criteria
- AC-01 (spec AC-03): for an artifact of plan (b), `read --full` of each stream prints exactly the stored bytes and three fixed ranges print exactly their slices; on fresh copies a flipped stdout byte, a deleted artifact directory and a truncated manifest give `artifact-changed`, `artifact-missing` and `artifact-corrupt` with exit 1 and empty stdout; a range ending one byte past the size, `--length 0` and `--offset -1` exit 2 with empty stdout.
- AC-02 (spec AC-25): the preview's OUTPUT line verifies with exit 0 and the exact DM-8 success object; another label, status or digest gives exit 1 `reference-mismatch`; a stderr byte flip gives exit 1 `artifact-changed`; `OUTPUT x` gives exit 2 `reference-malformed`; `read --manifest-sha256 <wrong>` gives exit 1 `reference-mismatch` with empty stdout; `read --artifact ../x` and an uppercase id give exit 2 `usage`; an artifact directory replaced by a symbolic link to a copy reads as `artifact-missing`; the full DM-8 error objects match for malformed, missing, mismatched and changed cases.
- AC-03 (spec AC-26): after `read --offset 0 --length 10` and `read --full`, `reads.jsonl` holds two DM-7 records with `bytes` 10 and the stream size; a directory in place of `reads.jsonl` and a hard-linked log each still give exit 0, the bytes and one `read-log-failed` line, leaving the external file unchanged; eight concurrent reads give eight valid records with correct totals; a seven-byte partial append followed by eight concurrent reads, and an injected incomplete trailing fragment, end with the initial row unchanged plus eight complete rows and no failed row.
- AC-04 (spec AC-30): the usage text names exactly `run`, `read`, `verify` and `limits`; with a store of three artifacts, after every subcommand of the other cases the earlier artifacts' files are byte-, mode- and mtime-identical except appended `reads.jsonl` lines.
- AC-05 (read and verify parts of spec AC-02, AC-05, AC-07, AC-13, AC-39): `read --offset <next start> --length 200` prints bytes beginning with `FAILED tests/test_a.py::test_<shown+1>`; under `ORCHESTRAIL_OUTPUT_CAPTURE=off` `read --full` of an earlier artifact exits 0, and after two reads `reads.jsonl` holds two records whose `bytes` equal the printed counts; all eight concurrent OUTPUT lines verify and `read --work T/repo` returns an artifact created in `T/wt`, including with redirected `GIT_DIR` and `GIT_COMMON_DIR`; the `store-sync-failed` and `preview-io-error` artifacts verify; a full read of a 64 MiB stream into a file peaks below 32 MiB RSS and is byte-exact.

## Test Plan
- **Level:** integration, contract — real artifacts, filesystem faults and concurrency against the CLI and the DM-6, DM-7 and DM-8 contracts.
- **Scenarios:**
  - AC-01 → full and range reads equal stored slices; three corruption fixtures; three invalid ranges.
  - AC-02 → verify success object; mismatch, corruption, malformed, wrong-digest, invalid-id and symbolic-link cases with exact objects.
  - AC-03 → read-log records, unwritable and hard-linked logs, concurrent appends, partial-append and fragment repair.
  - AC-04 → usage text; tree snapshot comparison across all other cases.
  - AC-05 → read/verify assertions over artifacts produced by the earlier leaves' scenarios; RSS driver for a full read.
- **Edge cases:** offset at size, ranges crossing the end, uppercase and path-like ids, entries named `.tmp-*`, link substitution after open, manifest with an extra nested key, stdout closed during a read, lock contention.
