## Goal
In a registered project the git-rails hook recognizes the literal capture-wrapper call, lets supported capture, read, verify and limits calls proceed to normal permissions, and denies malformed, dynamic, relative or Git-bearing wrapper forms with `unsupported-form`, while every decision outside the wrapper stays unchanged.

## Context
- Dependencies: T-01 (the suite file and its isolated fixtures; the REQ-40 refusal expression this hook mirrors). Sequenced after T-04 in the stack.
- Constraints: spec 016 C-6 and REQ-64; ADR-0017 Decision 6 and its future-work obligation (named wrapper recognition with tests); reuse the existing fast path, registry anchoring, recursive Bash parser (`bash -c '<literal>'` only) and the existing `unsupported-form` reason — no new reason code, rule id or `NEXT_STEPS` entry unless the core's tables require one; the existing hook acceptance suite `tests/git-rails.sh` must pass unchanged (run through `bash scripts/validate-contracts.sh --git-rails-only`, about 3.5 minutes); the Claude capability record must keep every field that `scripts/validate-contracts.sh` pins exactly once (`## git-rails` section, `limitations:`, risks X1–X10) and pass `python3 -I scripts/lint-instructions.py`.
- Test-first partition (resolved from `contract-tdd-tests → ## RED — what counts` and `contract-tdd-characterization → ### When it applies` item 3): before writing tests, observe the unchanged hook's decision for every AC-38 and AC-40 event with the F4 fixture. The RED set contains only events whose expected decision differs from the observed current one (expected: relative helper path, missing `--` delimiter and dynamic child invocation, each now allowed and expected `unsupported-form`). Events whose current decision already equals the expected one (AC-38, the native harmless Git event, the description-only mention, and any AC-40 event observed unchanged) are pins: add them as the first implementation step, run them against the unchanged hook, record `tdd: characterize — <N> pins of capture-wrapper hook decisions verified passing before the change`, and keep them passing through the change (`/atomic-execution-implement → ## Test Set Discipline (GREEN)` allows added tests).
- Reason: the hook change is a separate component in a different module (`hooks/`) with its own end-to-end acceptance cluster.

Off-limits: no change to `tests/` (including `tests/git-rails.sh`) or `scripts/validate-contracts.sh`; no change to hook behaviour outside the named wrapper; Git and gh keep their native command path; no change to permission files, logging hooks or the hook installer; no event in the fixtures launches its command.

## Scope
- **In scope:** the raw prefilter in `hooks/git-rails.sh` forwarding events that contain the literal `capture-output.sh` name to the core; supported-wrapper recognition in the Bash script-operand handling of `hooks/git_rails.py`; the literal grammar of `bash <absolute path ending in /scripts/capture-output.sh> run|read|verify|limits …` with `run` options, the `--` delimiter and a literal child vector (C-1), the nested `bash -c '<literal runbook value>'` child inspected by the existing recursive parser; `unsupported-form` for malformed, dynamic, opaque, Git/gh-bearing (REQ-40 expression), relative-path and executable-position wrapper forms in registered projects; one capability-record line in `harness/claude/capabilities.md` naming the recognized wrapper form; F4 fixture and AC-38/AC-40 cases in the suite.
- **Out of scope:** the helper's own refusals (T-01); Codex rails (textual only); unregistered projects; any other wrapper or residual-risk change.
- **Target files:** `hooks/git-rails.sh`, `hooks/git_rails.py`, `harness/claude/capabilities.md`, `scripts/check-capture-output.py`

## Steps
1. Add fixture F4 to the suite: a registry file under the isolated `XDG_CONFIG_HOME`, PreToolUse Bash event objects with `permission_mode: default`, `cwd: T/repo`, optional `tool_input.description`, fed to `bash hooks/git-rails.sh`; the helper path is a literal `<fixture root>/scripts/capture-output.sh`.
2. Add the pin cases (see Context) and run them against the unchanged hook; record the characterization note.
3. Extend the prefilter so the raw event's literal `capture-output.sh` name forwards it to the core even without a git or gh word.
4. In the core's Bash script-operand handling, before operands are treated as opaque or skipped, recognize a literal absolute operand ending in `/scripts/capture-output.sh`; accept literal `read`, `verify` and `limits` with their data arguments unexamined.
5. For `run`, accept only literal C-1 options and a literal child vector after `--`; inspect a literal `bash -c '<value>'` child with the existing recursive parser; deny `unsupported-form` for a missing delimiter, any dynamic word, an opaque nested form, any Git or gh command found by inspection, or an argument matching the REQ-40 expression, for direct and nested command strings alike.
6. Treat a wrapper basename in executable position without Bash, and a Bash script operand whose literal suffix names the wrapper but whose path is relative or dynamic, as recognized unsupported forms; keep a mention outside command position or the script operand without a wrapper decision.
7. Add the capability-record line for the recognized wrapper form inside the `## git-rails` section without duplicating any pinned field.
8. Run the suite, `bash scripts/validate-contracts.sh --git-rails-only`, `bash -n hooks/git-rails.sh` and `python3 -I scripts/lint-instructions.py`.

## Acceptance Criteria
- AC-01 (spec AC-38): with F4, `bash <absolute helper> run -- git status`, `bash <absolute helper> run -- python3 -I x.py`, and `bash "$ORCHESTRAIL_HOME/scripts/capture-output.sh" run -- python3 x.py` with description `check git state` give exits 2, 0 and 2 before and after the change, each denial with reason `unsupported-form`.
- AC-02 (spec AC-40): with F4, an exact literal `run` of `python3 -I x.py`, a literal wrapped Bash runbook command with no Git operation, and supported `read`, `verify` and `limits` events exit 0 without a denial; a wrapped `git status` via a literal Bash runbook expression, a dynamic child invocation, a relative helper path and an argument vector without the `--` delimiter exit 2 with `unsupported-form`; a native harmless Git event and an unrelated command carrying the wrapper name only in its description keep their pre-change decisions.
- AC-03: `bash scripts/validate-contracts.sh --git-rails-only` passes with `tests/git-rails.sh` unchanged, and `python3 -I scripts/lint-instructions.py` exits 0 with the capability-record line present once.

## Test Plan
- **Level:** integration — the real hook entry point is run end to end on JSON events with an isolated registry; no event launches its command.
- **Scenarios:**
  - AC-01 → three pinned events; exit codes and denial reason before and after.
  - AC-02 → supported events exit 0; four unsupported forms exit 2 with `unsupported-form`; two unchanged-decision pins.
  - AC-03 → focused git-rails acceptance and instruction lint pass; grep of the capability line count.
- **Edge cases:** wrapper name only in a description, quoted versus unquoted literal paths, `$`-expansion in the path or child, nested `bash -c` with `git` inside, `/usr/bin/git` and `gh` words, executable-position basename, unregistered project (no decision change), events without head or tr on `PATH` reaching the core unchanged.
