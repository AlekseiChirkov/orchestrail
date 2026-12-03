## Goal
A captured run reports a truthful outcome and never starts its child twice when it times out, is interrupted, cannot store a stream, cannot publish its artifact, hits an internal error, or cannot deliver its preview.

## Context
- Dependencies: T-01 (the capture run, its seams `store_write`, `publish`, `store_sync`, `parse`, `deliver_preview`, and the suite's seam driver).
- Constraints: C-3 steps R3–R6, F5–F6 and "Internal errors"; DM-3 precedence (an interruption recorded first wins over a later timeout); C-2 exit rows for `interrupted`, `timeout`, `exit:0` with `partial` or `failed`, and the preview-delivery rule; signals only to the process group this run created; no automatic retry (original invariant 4).
- Reason: interruption and failure handling is one component with its own fault-injection acceptance cluster, testable through the seams without changing the normal capture path.

Off-limits: no change to `scripts/validate-contracts.sh` or any file under `tests/`; the helper never removes a published artifact and never signals processes outside its own child's process group; no automatic rerun of the child under any failure (REQ-19).

## Scope
- **In scope:** `--timeout-seconds` option (decimal 1–999999999) and REQ-14 timeout with `SIGKILL` to the process group, including a timeout pending only on draining after the child exited; forwarding of `SIGINT`, `SIGTERM` and `SIGHUP` with outcome `interrupted` (REQ-15, R6) and a second signal handled as R3; bounded forced drain and `drained: false`; REQ-17 write errors (short-write prefix accounting, `partial`, `capture-partial` diagnostic); REQ-18 unpublished form for `publish-failed` and `internal-error` with own staging removed; post-rename `store-sync-failed`; F6 `preview-io-error` with the nonzero-preserving exit rule; C-2 exits 124, 128 + n and 125 for these cases.
- **Out of scope:** the normal capture path, refusals and preview layout (T-01); parsers (T-03); `verify` (T-04 adds the verify assertions for these artifacts).
- **Target files:** `scripts/capture-output.py`, `scripts/check-capture-output.py`

## Steps
1. Add `--timeout-seconds` to the `run` grammar and record `timeout_seconds` in the manifest.
2. Implement the timeout across the child's lifetime and pending drain: on expiry send `SIGKILL` to the process group, reap, attempt one nonblocking drain of at most one chunk per open pipe, close pipes, mark undrained streams `drained: false`, and record kind `timeout` with the child's actual status.
3. Install handlers for `SIGINT`, `SIGTERM` and `SIGHUP` while the child runs: forward the first to the process group, keep it as `interrupted_by`, continue draining and waiting; treat a second such signal as R3.
4. Handle `store_write` failures: count the accepted prefix of a short write, record the errno name as `write_error`, keep reading and discarding the stream until end of file without affecting the child, and set capture status `partial` with one `capture-partial` diagnostic.
5. Catch publication failure before the rename and any unexpected exception after launch: keep draining and discarding both pipes while honouring the timeout and signals, wait for the child, remove only the own staging directory, print the unpublished preview with `capture-status: failed` and `OUTPUT none — <code>`, and emit one `publish-failed` or `internal-error` diagnostic with `started=yes`.
6. Keep a published artifact when the post-rename `store_sync` fails and emit one `store-sync-failed` diagnostic; keep it when `deliver_preview` fails, emit one `preview-io-error` diagnostic, preserve a nonzero C-2 exit and turn an otherwise zero exit into 125.
7. Extend the exit mapping with the `interrupted`, `timeout`, `partial` and `failed` rows and verify DM-3 row precedence.
8. Add the fault and signal suite cases (spawned grandchildren, trapped signals, seam replacements raising `ENOSPC`, `OSError`, `RuntimeError`, `EIO` and `BrokenPipeError`) and run the whole suite.

## Acceptance Criteria
- AC-01 (spec AC-04, fault part): with `store_write` raising `ENOSPC` after 1,000 bytes while the emitter performs one `count` and writes 1 MiB, and separately with `publish` raising `OSError`, `T/counter` holds exactly one byte in each fresh run.
- AC-02 (spec AC-09): a 30-second emitter with a 3-second grandchild run with `--timeout-seconds 1` exits 124 within 10 seconds with `command: timeout:1s` and `T/late` absent 5 seconds later; an emitter that exits 0 while a grandchild holds the pipes, run with `--timeout-seconds 2`, exits 124 within 10 seconds with `kind: timeout` and `exit_code: 0`; an emitter closing both streams before sleeping 30 seconds times out within 10 seconds with a one-second timeout.
- AC-03 (spec AC-10): `SIGTERM` sent to the helper after 1 second gives exit 143, `kind: interrupted`, `interrupted_by: SIGTERM`, `signal: 15`, `command: interrupted:SIGTERM` and a published valid manifest; an emitter trapping `SIGTERM` with exit 0 gives the same exit and label with `exit_code: 0`.
- AC-04 (spec AC-12, AC-15 partial part): `store_write` accepting exactly 1,000 bytes then raising `ENOSPC` while the emitter writes 1 MiB and exits 0 gives exit 125, `capture-status: partial`, `write_error: "ENOSPC"`, `observed_bytes` 1,048,576, `drained: true`, and stored bytes, size, lines and SHA-256 of the first 1,000 emitted bytes; an emitter exiting 3 gives exit 3; stderr is exactly one `capture-output: capture-partial: started=yes: ` line containing neither emitted content nor the unique argument marker.
- AC-05 (spec AC-13, without the verify assertion): `publish` raising `OSError` gives first line `capture: v1 unpublished`, `capture-status: failed`, last line `OUTPUT none — publish-failed`, exit 125 for an exit-0 emitter, and no artifact or `.tmp-` entry; `parse` raising `RuntimeError` gives `OUTPUT none — internal-error`, one `internal-error` line with `started=yes`, and exit 4 for an exit-4 emitter; `store_write` raising `RuntimeError` on its first call while 1 MiB goes to each stream and the emitter exits 5 ends within 120 seconds with exit 5, `internal-error` and a one-byte `count`; `store_sync` raising `EIO` gives one `store-sync-failed` line, a published artifact whose manifest digest equals the OUTPUT digest, exit 0 and no staging entry; `deliver_preview` emitting seven lines then raising `BrokenPipeError` leaves a published artifact, one `preview-io-error` line, exit 125 for an exit-0 emitter or 4 for an exit-4 emitter, and no final OUTPUT line on stdout.

## Test Plan
- **Level:** integration — real child processes, process groups, signals and filesystem faults injected through the declared seams.
- **Scenarios:**
  - AC-01 → seam drivers with a counting emitter; counter size equals one byte.
  - AC-02 → timeout with grandchild, pipe-holding grandchild and closed-stream sleeper; elapsed-time bounds, labels, manifest kind and late-file absence.
  - AC-03 → signal sent to the helper; exit code, manifest fields and preview label for plain and trapping emitters.
  - AC-04 → short-write-then-fail seam; manifest stream record and exit codes; stderr line pattern and absence of content.
  - AC-05 → five seam failures; preview first and last lines, diagnostics, exit codes, store contents and stdout truncation.
- **Edge cases:** signal during drain, second signal, timeout after child exit with open pipe, short writes, exception while pipes are full, stdout closed by the reader, interruption precedence over timeout.
