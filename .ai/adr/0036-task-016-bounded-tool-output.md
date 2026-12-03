# ADR-0036: Bounded tool output with full local evidence

## Status

Accepted

## Date

2026-12-03

## Related Task

- Task: [task-016-bounded-tool-output](../tasks/completed/task-016-bounded-tool-output/state.md)
- Specification: [016 Bounded tool output with full local evidence](../specs/completed/016-bounded-tool-output.md)
- Related pull requests: #213, #215, #216, #218, #219, #221 and the documentation step of the same stack
- Related files: `scripts/capture-output.sh`, `scripts/capture-output.py`, `scripts/check-capture-output.py`, `rules/contract-output.md`, `hooks/git-rails.sh`, `hooks/git_rails.py`, `harness/claude/capabilities.md`, five check-running workflows

## Summary

Check-running workers capture an authorized test, lint, build or validator command through an optional standard-library helper that runs it exactly once, stores both output streams byte for byte in the repository's Git common directory and prints a bounded preview ending in a verifiable output reference. Workers read exact ranges instead of rerunning a check, and every report can cite the evidence it relied on.

## Context

Long check output either floods the worker's context or is cut by the harness, and a cut transcript cannot show which failures were hidden or whether the command really passed. Rerunning a check to see more output costs a second execution with possibly different results. Spec 016 requires single execution, a bounded preview, exact retrieval, an outcome reported separately from capture completeness, and no change to the frozen validator, `tests/`, the run log or Git handling. Discovery chose one optional launcher and engine with named fault seams (Solution Design Variant 1), following the optional-helper precedents of ADR-0001, ADR-0009 Decision 6 and ADR-0034.

## Decisions

### Decision 1: An optional helper with the native path as fallback

**What was decided:** `scripts/capture-output.sh` checks for Python 3.11 or newer and execs the standard-library engine `scripts/capture-output.py` with the subcommands `run`, `read`, `verify` and `limits`. Workflows resolve the launcher under the configured `ORCHESTRAIL_HOME` and call it by its literal absolute path. When the helper is disabled, missing, refuses before launch (`started=no`) or the permission for the wrapped form is unknown, the worker runs the check through its ordinary native path.

**Why:** Capture must never become a prerequisite for running a check; a project without the helper keeps the existing workflow behaviour.

**Alternatives:** A required runtime, or splitting the engine into modules (Variant 2), solved no stated problem and widened the blast radius.

**Consequences:** Two paths exist. Results of a capture that did not complete are evidence gaps, never passes, and a step does not rerun after an unknown outcome.

### Decision 2: The store lives in the Git common directory and is never deleted automatically

**What was decided:** Artifacts are published by rename into `<git-common-dir>/orchestrail-output/<artifact id>/` with `stdout`, `stderr`, `manifest.json` (schema version 1), `preview.txt` and, after the first read, `reads.jsonl`. Directories are mode 0700 and files 0600, opened descriptor-relative without following links. A published artifact is immutable apart from read-log appends and repair of an incomplete trailing record. The helper never deletes an artifact; operators remove the store, or single artifact directories, by hand while no task runs, which makes older references fail `verify` with `artifact-missing`.

**Why:** Every worktree of one repository shares the store, `git status` never shows it, and immutable artifacts keep cited references verifiable.

**Alternatives:** A store in the working tree or the home directory would be visible to Git or shared across unrelated repositories; automatic retention could delete evidence a report still cites.

**Consequences:** Disk use grows until an operator removes the store. Retention, pinning and automatic cleanup remain out of scope.

### Decision 3: Git, gh and run-logging commands are refused

**What was decided:** `run` refuses an argument vector carrying a git or gh word (`git-command-refused`) or the logging helper (`log-step-refused`) with exit 125, empty stdout and `started=no`, before any Git lookup or launch. Its only Git calls are read-only `git rev-parse` lookups (Git common directory, top level and HEAD) with the Git environment stripped.

**Why:** Git and gh operations must stay visible to the git-rails hook and their own permission rules, and run logging has its own never-block contract; wrapping them would hide them behind the helper.

**Consequences:** Workers run Git, gh and logging through their native paths. A delimiter-joined word that is not a separate git word is captured normally.

### Decision 4: The command outcome and the capture status map to distinct exits

**What was decided:** `run` exits 0 only for a complete capture of a zero exit. It returns the child's status n for `exit:n`, 128 + n for a signal or a forwarded interruption (SIGINT, SIGTERM, SIGHUP), 124 for a `--timeout-seconds` timeout that kills the child's process group, 127 for `launch-error:ENOENT` and 126 for other launch errors, and 125 for a refusal or for `exit:0` with a partial or failed capture. `read`, `verify` and `limits` exit 0, 1 (missing, corrupt or changed artifact, reference mismatch), 2 (usage, range, malformed reference, no repository) or 3 (I/O error, missing runtime). Post-launch failures (`capture-partial`, `publish-failed`, `internal-error`, `store-sync-failed`, `preview-io-error`) are reported with `started=yes` so that no caller falls back to a second launch.

**Why:** Exit 0 must never claim a pass that the stored evidence cannot support, and a child's own exit 125 stays distinguishable by the preview on stdout.

**Consequences:** Readers check the `command:` and `capture-status:` lines separately; words such as passed or OK in the output never override the outcome.

### Decision 5: An initial preview limit of 8192 bytes

**What was decided:** The whole preview is at most the limit, 8192 bytes by default; `--limit-bytes` accepts any value of at least the `minimum_limit_bytes` that `limits` reports. The limit never cuts stored bytes. Failing records from the versioned parsers `pytest@1`, `unittest@1`, `orchestrail-validator@1` and `locations@1` come first, then whole streams or head and tail excerpts, then the `retrieve:` line and the output reference. Byte, line and record counts are size diagnostics only.

**Why:** A fixed initial bound keeps the preview small and deterministic while exact retrieval covers anything not shown.

**Consequences:** No claim about reduced model usage is made or measured; changing the default is a later decision backed by evidence.

### Decision 6: The output reference is not registered as an instruction-loading evidence format

**What was decided:** The output reference `OUTPUT <artifact id> | sha256:<manifest digest> | <outcome> | capture:<status>` is verified by `verify` and cited through the `tdd: red output` and `tdd: green output` notes of `contract-output → ## Evidence`. It is not registered as an evidence format of the spec 013 report contract and is not a spec 013 `EVIDENCE` line.

**Why:** Evidence reuse and its formats belong to later specifications; registering a format here would bind them prematurely.

**Consequences:** Reports carry the reference as quoted evidence; a later specification may register it additively.

### Decision 7: A disable switch

**What was decided:** `ORCHESTRAIL_OUTPUT_CAPTURE=off` (any value other than empty or `on`) makes `run` refuse with `disabled` before launch; `read`, `verify` and `limits` keep working on existing artifacts.

**Why:** Operators need one switch to return every workflow to the native path without editing instructions.

### Decision 8: The helper is not a permission boundary; git rails recognise only the literal wrapper

**What was decided:** Wrapping a command requires permission for the full wrapped invocation and for the original operation; no blanket allow rule is used for the helper. The git-rails prefilter forwards events that name `capture-output.sh`, and the core recognises only `bash <literal absolute path ending in /scripts/capture-output.sh>` with `read`, `verify` or `limits`, or `run` with the helper's options, `--` and a literal child free of git or gh words whose walk, a literal `bash -c '<string>'` included, finds no Git invocation or opaque form. Every other wrapper form, a relative or dynamic wrapper path and the wrapper as the program word deny `unsupported-form` in a registered project. No new reason code is added.

**Why:** The helper must not become a way around the hook or around permission prompts.

**Consequences:** Residual risks are recorded on the `capture-wrapper:` line of the Claude capability record: the nested-script example of X1, the literal-name prefilter limit of X12 and the ordinary core decision for any event that names the wrapper.

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Open class-B questions in Discovery | None | Seven sequential leaves under the recorded design |
| Where do the residual-risk notes for the wrapper go, given the pinned capability prefix? | On the single `capture-wrapper:` line (orchestrator decision, option A) | The X1 and X12 rows and the pinned prefix stay unchanged |

## Rejected Options

- A module split of the engine (Variant 2) and an in-hook capture (Variant 3): see the task's archived Solution Design.
- Automatic deletion, retention or pinning; preview masking; interleaved logs; progress output; Windows support.
- Hook enforcement of helper use; capture of Git, gh or logging commands.

## Implications for Future Work

- Keep `run` to at most one child launch per invocation under every failure.
- Additive manifest or preview changes need a new schema or preview version.
- Evidence reuse, orchestrator inspections, repair policy and parallel scheduling build on the output reference without changing this contract.
- A change to the git-rails wrapper recognition updates the capability record and the capture suite together.

## Verification

- `python3 -I scripts/check-capture-output.py` passed every case at each step of the stack; the documentation step's results are recorded in the task state.
- The earlier steps also ran `bash scripts/validate-contracts.sh --git-rails-only`, `python3 -I scripts/lint-instructions.py`, `bash scripts/measure-context.sh check --root .`, `python3 -I scripts/check-lint-instructions.py`, `python3 -I scripts/check-context-tiering.py` and `python3 tests/workflow-instructions.py`.
- The delivery gates (full validator, offline golden-run suite and isolated staging of `rule-contract-output`) are recorded in the task state of the documentation step.

## References

- Task: [state](../tasks/completed/task-016-bounded-tool-output/state.md)
- Specification: [016](../specs/completed/016-bounded-tool-output.md)
- Related decisions: ADR-0001, ADR-0009, ADR-0017, ADR-0033, ADR-0034
