## Goal
A new `scripts/portability-scan.py --root <dir>` reports every banned form at command position in
`<dir>/hooks/*.sh` and `<dir>/scripts/*.sh` (excluding `scripts/validate-contracts.sh`), and the
validator check `PORTABILITY: no GNU-only command in shipped shell code` passes on the repository.

## Context
- Dependencies: T-02 (the hook's `stat -c` must be gone before the guard can pass on the repository).
- Constraints: spec REQ-05, REQ-06, AC-07, AC-08; Terminology "Banned form", "Command position",
  "Allow marker", "Portability scope"; Contracts row for `scripts/portability-scan.py` (exit 0/1/2,
  `<relative file>:<line>: <form>` on stdout, not named `check-*`, not deployed). Python 3.11+,
  standard library, run with `python3 -I`.
- Reason: one static guard component with its own criteria cluster; enforcement moves toward a
  validating script (principle P10).

Off-limits: scanning test code or `scripts/validate-contracts.sh`; reporting words in single
quotes, comments or here-document bodies; naming the file `check-*`; new entries in
`scripts/test-set.json`.

## Scope
- **In scope:** the scanner (command-position tokenizer with wrappers and assignments, banned
  forms list including the exact `sed -i` rule, allow marker), the validator check that runs it
  with the repository root, fixture-root acceptance checks for AC-07/AC-08, guard/oracle re-pin.
- **Out of scope:** fixing test-code portability (T-04); documentation (T-07).
- **Target files:** `scripts/portability-scan.py`, `scripts/validate-contracts.sh`,
  `tests/fixtures/validator-runtime/*`, `tests/validator-runtime-oracle.py`.

## Steps
1. Add failing validator checks: a temporary root whose `hooks/fixture.sh` holds every banned form
   at command position on its own line plus `x="$(stat -c %s f)"`, `env -u X nproc`,
   `a | timeout 5 b` and `sed -i '' s/a/b/ f` → exit 1 and one `hooks/fixture.sh:<line>: <form>` per line.
2. Add a failing check: a temporary root whose `scripts/fixture.sh` holds only
   `echo 'timeout 5 git add -A'`, `# uses stat -c on Linux`, `sed -i.bak s/a/b/ f` and
   `nproc # portability: allow detected` → exit 0; and the repository root → exit 0.
3. Add a failing check for the named validator check
   `PORTABILITY: no GNU-only command in shipped shell code`.
4. Implement the scanner: line reader that tracks single quotes, comments and here-document bodies;
   command-position detection after `;`, `&`, `|`, `&&`, `||`, `(`, `{`, `$(` and backquote,
   including inside double quotes; skip `VAR=value`, `!`, and `env` (options, assignments),
   `command`, `exec`, `nice`, `nohup`, `xargs` (options); match banned forms; honor the allow marker.
5. Implement usage errors (missing/unreadable root → exit 2) and stable output order (file, line).
6. Wire the validator check with the repository root; print the scanner output on failure.
7. Re-pin guard and oracle; run the full validator and `bash -n`/`shellcheck`.

## Acceptance Criteria
- AC-07: the banned-forms fixture root makes the scanner exit 1 with exactly one
  `hooks/fixture.sh:<line>: <form>` per fixture line.
- AC-08: the allowed fixture root and the repository root each make the scanner exit 0, and the
  validator check `PORTABILITY: no GNU-only command in shipped shell code` passes.
- A missing root makes the scanner exit 2 with a usage message on stderr.
- The full validator reports `Failed: 0` with re-pinned guard and oracle.

## Test Plan
- **Level:** unit (the scanner is pure text analysis over fixture files), executed through validator checks.
- **Scenarios:**
  - AC-07 → exit 1, one diagnostic per banned line, including wrapped and piped forms.
  - AC-08 → exit 0 for quoted, commented, suffixed `sed -i.bak` and allow-marked lines; exit 0 on repository.
  - usage → exit 2 for a missing root.
- **Edge cases:** here-document bodies, quoted-string banned words, nested `$(`, backquotes,
  `env` with options and assignments, multiple forms on one line, CRLF line endings, empty files.
