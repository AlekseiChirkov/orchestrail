## Goal
`scripts/validate-contracts.sh`, `scripts/run-tests.sh` and `scripts/sync.sh` export a physical,
slash-normalized `TMPDIR` before creating any fixture or child, and refuse an unusable one with
`ERROR: TMPDIR is not a usable directory: <value>` and exit 2, 3 and 1 respectively.

## Context
- Dependencies: none (first leaf of the stack).
- Constraints: spec REQ-01, REQ-02 and Contracts rows for the three entry points; edge rows for
  unset/empty, trailing or doubled slash, missing/unresolvable/read-only, spaces, and the
  `sync.sh --stage` state directory (`scripts/sync.sh:81`). `scripts/sync.sh` runs under
  `set -euo pipefail`; `scripts/run-tests.sh` exits 3 for environment preconditions
  (`scripts/run-tests.sh:3-4`); the validator runs under `set -e` (`scripts/validate-contracts.sh:7`).
  `scripts/deploy-skills.py:1049-1050` keeps its strict canonical registry check (spec D-03).
- Reason: one fix point for every fixture registry path (spec D-02); independently verifiable
  through the three entry points.

Off-limits: changing `scripts/deploy-skills.py`'s registry check; per-fixture canonicalization;
any change to Linux results (REQ-13); pipeline identifiers in product content.

## Scope
- **In scope:** canonicalization of `TMPDIR` (unset or empty → `/tmp`; symbolic links resolved;
  no trailing or doubled slash; quoted paths) and the writability check at the start of the
  three entry points, before any check, fixture or child; the REQ-02 message and per-entry exit
  code; `scripts/sync.sh --stage` state directory created under the canonical `TMPDIR`;
  validator acceptance checks for AC-01, AC-02 and AC-03; re-pinning the validator source guard,
  manifest digest and runtime oracle if the validator or `tests/` changes.
- **Out of scope:** hook, cleanup, timeout and documentation changes (other leaves).
- **Target files:** `scripts/validate-contracts.sh`, `scripts/run-tests.sh`, `scripts/sync.sh`,
  `scripts/physical-tmpdir.sh` (new shared helper),
  `tests/fixtures/validator-runtime/source_guard_exceptions.json`,
  `tests/fixtures/validator-runtime/source_guard.py`,
  `tests/fixtures/validator-runtime/inventory-amendment.json`, `tests/validator-runtime-oracle.py`.

## Steps
1. Add failing validator checks: for each entry point with `TMPDIR` set to `/nonexistent` and to
   an existing mode-0555 directory, assert the exact REQ-02 stderr line, no `[PASS]`/`[FAIL]`
   line and exit 2 (validator), 3 (`run-tests.sh`), 1 (`sync.sh`).
2. Add a failing check that a `TMPDIR` reached through a symbolic link and ending in `/` is seen
   by a child of each entry point as the physical path without a trailing or doubled slash, and
   that an unset `TMPDIR` yields the resolved `/tmp`.
3. Add a failing check that `scripts/sync.sh --stage <empty dir>` exports a staged
   `XDG_CONFIG_HOME` beginning with the canonical `TMPDIR`.
4. Implement `scripts/physical-tmpdir.sh` (header comment with contract and exit codes): print the
   physical, slash-normalized directory on stdout, or the REQ-02 line on stderr with exit 1; run it
   with `bash` at the start of each entry point, export the result, and map failure to 2, 3 or 1.
5. Create the sync stage state directory under the canonical `TMPDIR`.
6. Run the full validator; re-pin the source guard, manifest digest and runtime oracle per
   `tests/fixtures/validator-runtime/README.md` and rerun the guard suites.
7. Run `bash -n` and `shellcheck -S warning` on changed shell files.

## Acceptance Criteria
- AC-01: with `TMPDIR` set to a symbolically linked directory path ending in `/`, a fixture path
  created by the validator under it is physical (no symbolic-link component) and contains no `//`.
- AC-02: with `TMPDIR` unset, children of `scripts/sync.sh --stage <empty dir>` see `TMPDIR`
  equal to the resolved `/tmp`, and the staged `XDG_CONFIG_HOME` begins with it.
- AC-03: with `TMPDIR=/nonexistent`, and separately with an existing mode-0555 directory, each
  entry point prints `ERROR: TMPDIR is not a usable directory: <value>` on stderr, no `[PASS]` or
  `[FAIL]` line, and exits 2 (validator), 3 (`run-tests.sh`), 1 (`sync.sh`).
- The full validator reports `Failed: 0` on this host with the source guard and oracle re-pinned.

## Test Plan
- **Level:** integration (real filesystem, symbolic links and child processes through the entry
  points), run by the `test:` command.
- **Scenarios:**
  - AC-01 → validator child reports a physical `TMPDIR` without `//`.
  - AC-02 → stage run's child sees resolved `/tmp`; staged `XDG_CONFIG_HOME` prefix matches.
  - AC-03 → six runs (three entry points × two bad directories) print the exact line and exit codes.
- **Edge cases:** empty/unset input, trailing and doubled slash, symbolic links, path with spaces,
  read-only directory, nonexistent directory; mode-0555 is ineffective for a root user (skip only
  through an existing condition if one applies).
