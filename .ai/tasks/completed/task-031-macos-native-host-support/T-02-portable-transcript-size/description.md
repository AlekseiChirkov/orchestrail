## Goal
`hooks/log-step-hook.sh` sizes the transcript with a source that macOS 26 system tools provide,
so transcript skill evidence is extracted under the stock macOS PATH without a
`transcript-evidence` warning, with unchanged inputs, outputs and exit codes.

## Context
- Dependencies: T-01 (stack parent only; no functional dependency).
- Constraints: spec REQ-04, AC-06, Contracts row for `hooks/log-step-hook.sh` (unchanged
  behavior on both hosts), NFR "no additional process per hook event compared with `stat -c`"
  (hint: `wc -c < "$path"`). Current code: `hooks/log-step-hook.sh:304` (`stat -c %s`), failure
  path `:435`. Hooks run with `bash` from the harness `PATH` (`harness/claude/hooks.json:7`).
- Reason: the only shipped runtime defect; isolated in one function with its own criterion.

Off-limits: run-log schema or field changes; changing the 16 MiB bounded tail; adding a process
per event; pipeline identifiers in product content.

## Scope
- **In scope:** replace the size source in `transcript_skill`; an acceptance test that runs the
  hook's transcript evidence path under a PATH without GNU `stat` (a directory exposing only the
  five prerequisites plus `/usr/bin:/bin:/usr/sbin:/sbin`, or an equivalent shim that makes
  `stat -c` fail) and asserts the recorded skill and no `transcript-evidence`; guard/oracle re-pin
  when tests or the validator change.
- **Out of scope:** the portability guard (T-03); other hook behavior.
- **Target files:** `hooks/log-step-hook.sh`, the hook workflow test file that already covers
  transcript evidence (`tests/hook-*.sh` or the validator's `--hook-adapter-only` fixtures),
  `tests/fixtures/validator-runtime/*` and `tests/validator-runtime-oracle.py` when re-pinning.

## Steps
1. Locate the existing transcript-evidence fixture and add a failing case that runs it with a
   `stat` that rejects `-c` (stock-tool PATH) and asserts the recorded skill equals the fixture's
   skill and stderr lacks `transcript-evidence`.
2. Replace `stat -c %s` with a portable single-process size source (for example `wc -c < "$path"`
   with whitespace stripped by parameter expansion) keeping the numeric validation.
3. Run the hook adapter suites (`bash scripts/validate-contracts.sh --hook-adapter-only` and the
   workflow fixtures) on this host.
4. Re-pin the source guard and oracle if tests or the validator changed, then run the full validator.

## Acceptance Criteria
- AC-06: with a PATH on which `stat -c` fails and a transcript fixture containing one skill
  dispatch, the hook records that skill and stderr does not contain `transcript-evidence`.
- With GNU `stat` first on PATH, the same fixture records the same skill (unchanged behavior).
- `hooks/log-step-hook.sh` no longer contains `stat -c` and starts no more processes for the size
  than before.
- The full validator reports `Failed: 0` with re-pinned guard and oracle.

## Test Plan
- **Level:** integration (the shipped hook script with a real transcript file and PATH).
- **Scenarios:**
  - AC-06 → stock-tool PATH run records the fixture skill; no `transcript-evidence`.
  - unchanged behavior → GNU-first PATH run records the same skill.
  - source check → grep finds no `stat -c` in the hook.
- **Edge cases:** empty transcript, transcript larger than the tail bound, unreadable file (existing
  failure path still returns 1), file name with spaces.
