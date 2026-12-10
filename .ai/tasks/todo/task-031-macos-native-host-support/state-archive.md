# state-archive — task-031-macos-native-host-support

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis
### Goal
Make macOS 26 or later a first-class host: the contract validator, `scripts/run-tests.sh`,
`scripts/sync.sh`, `scripts/setup-new-project.sh` and the shipped hooks pass and behave as on
Linux with only Bash 5.1+, Python 3.11+, Git, `jq` and `flock` ahead of the macOS system tools
(no GNU coreutils), keeping every Linux result unchanged (spec REQ-01..REQ-17; REQ-11 already met).

### Affected Parts
- Entry points: `scripts/validate-contracts.sh`, `scripts/run-tests.sh`, `scripts/sync.sh` —
  physical `TMPDIR` canonicalization and the REQ-02 refusal (REQ-01, REQ-02); `sync.sh --stage`
  state directory under `TMPDIR`.
- Shipped hook: `hooks/log-step-hook.sh` transcript size source (REQ-04).
- Validator internals: identity scan locale (REQ-07); time-bound fixture calls through the new
  `scripts/run-with-timeout.py` (REQ-15); `stat -c %a` fixtures (`scripts/validate-contracts.sh:4780`,
  `tests/hook-timing.sh:614`); acceptance cleanup helper `acceptance_stop_owned` process table,
  marker reading, warning and recorded groups (REQ-08..REQ-10, REQ-16); uptime clock (REQ-17);
  new portability check calling the new `scripts/portability-scan.py` (REQ-05, REQ-06).
- Documentation and knowledge: `docs/USAGE.md`, `.ai/context/environment.md`,
  `.ai/context/runbook.md`, a new ADR and `.ai/adr/index.md` (REQ-12, D-01).
- Pinned artifacts that change with any validator or `tests/` edit:
  `tests/fixtures/validator-runtime/source_guard_exceptions.json`, `source_guard.py`,
  `inventory-amendment.json`, `tests/validator-runtime-oracle.py`, and possibly
  `scripts/test-coverage-baseline.json`.
- Expected surface: about 15 product, test and pinned files plus documentation.

### Codebase Analysis
- `scripts/sync.sh` — read to verify the entry order (argument parsing, `require_python`,
  validation at `:62`) and the fixed `/tmp` stage state at `:81`; `set -euo pipefail`.
- `scripts/run-tests.sh` — read to verify the launcher's exit conventions (3 = environment
  precondition) and that it execs `scripts/run-tests.py`; the canonicalization belongs before the exec.
- `scripts/validate-contracts.sh` (6845 lines) — read the head (`set -e`, `SCRIPT_DIR`/`REPO_ROOT`
  at `:9-10`), the uptime clock `:598-616`, `time_ms` `:660-667`, the cleanup helper `:814-870`,
  the interrupt/start/replay functions `:898-945`, the scheduler end `:1030-1042`; grep located
  every `mktemp -d "${TMPDIR:-/tmp}/…"` fixture and the identity-scan filters `:5503`, `:5507`.
- `hooks/log-step-hook.sh` — read `:296-312`: `stat -c %s` is the only banned form in the
  portability scope (repository grep over `hooks/*.sh scripts/*.sh`).
- `tests/fixtures/validator-runtime/README.md` — read to verify the re-pin procedure: any shell or
  Python change under `tests/` or in the validator changes the inventory fingerprint; contexts,
  manifest digest and oracle amendment are re-pinned after review (precedent: commit 307abc9e).
- `.ai/context/runbook.md` — read for `test:`/`lint:` and the run-all procedure (`scripts/run-tests.sh`,
  coverage baseline, `scripts/test-set.json` completeness).
- Files read: 6/12 (4 entry-points, 2 deeper).

### Open Questions
None.

## Archived Solution Design — Variants
- V1 — Shared executable helper `scripts/physical-tmpdir.sh`: prints the physical, slash-normalized
  temporary directory (unset/empty → `/tmp`, `cd -P` + `pwd -P`, writable-directory test) on stdout,
  or the REQ-02 line on stderr with exit 1; each entry point runs it with `bash` before any other
  work that creates files, exports the result and maps failure to its own exit code (2, 3, 1).
  The other spec components follow the spec's named contracts: `scripts/run-with-timeout.py`,
  `scripts/portability-scan.py` run by a validator check, a `ps`-based branch of the existing
  inline cleanup helper with recorded `<group>:<start identity>` arguments, `$EPOCHREALTIME` fallback
  inside `read_result_uptime_ms`, and `wc -c` in the hook. Advantages: one canonical location (P6),
  matches the existing sibling-script invocation pattern, testable in isolation. Disadvantages: one
  extra short process per entry-point start. Risk: the helper itself must be portable (it is in the
  portability scope).
- V2 — Inline canonicalization in each of the three entry points, same other components.
  Advantages: no new file. Disadvantages: three copies of the same rule (P6 defect), drift risk.
- V3 — A sourced shell function library for the canonicalization. Advantages: no subprocess.
  Disadvantages: introduces a sourcing pattern absent from the repository; sourcing into
  `set -e`/`set -euo pipefail` scripts with different option sets.

## Archived Solution Design — Rejected
- V2 inline canonicalization — duplicates one rule in three files (P6).
- V3 sourced library — introduces an unused sourcing pattern and option-set coupling.
- Per-fixture canonicalization, preflight-only coreutils detection, skipping cleanup on macOS, keeping GNU `timeout`
  — rejected by the spec (Notes, rejected alternatives).
