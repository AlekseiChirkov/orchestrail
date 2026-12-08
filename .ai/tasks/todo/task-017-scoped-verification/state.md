spec_path: .ai/specs/017-scoped-verification.md
flow: full
adr: .ai/adr/0041-scoped-verification.md (Accepted)

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

## Task Analysis

→ archived to state-archive.md

### Assumptions

- The verified delivery target is main at e35d135e5eecf838bc829a554aaba14aad090c70, with a clean starting index and an admitted reviewed draft only. Source: current GitHub repository and local upstream evidence.
- The independent draft review accepted SHA-256 654141a3e9b318d96219152aa6f1f449ee31196081f12942394019aad808c66d in four rounds with 100/100 and no open findings.
- The macOS capability record does not apply to this run. Fresh dispatch and a follow-up matched a committed random value on the scoped Codex session. The active app server is codex-cli 0.169.0-alpha.11.1 on Linux 7.0.0-44-generic x86_64 via the OpenAI VS Code extension. Git 2.53.0 demonstrated commit and branch creation in a disposable repository; distinct checks verified local checkout access and the authorized GitHub route.
- This is one repository and one specification. Use the existing manual checkpoint route because ORCHESTRAIL_HOME is unset. Keep test-only and implementation commits distinct.

### Description Amendments

- 2026-12-08 — The owner asked to continue after the exact exception to REQ-49 and AC-25 was explained. C-5 requires bytes authenticated by the frozen source guard to change. The delivery decision `refresh-source-dependency-fingerprints` records the scope and evidence.
- Original: Keep every file under `tests/` unchanged while passing the unchanged validator and golden expectations.
- Amended: Refresh the three `workflows/spec-run.md` fingerprints and one `scripts/finalization_evidence.py` fingerprint in `tests/fixtures/validator-runtime/source_guard_exceptions.json`, and its one embedded seal in `tests/fixtures/validator-runtime/source_guard.py`. Keep all other bytes under `tests/`, validator logic, cases and expectations unchanged. The unchanged validator and golden suite must both pass.
- 2026-12-08 — The first clean release run found protected workflow compatibility and runner registration defects that block the required complete coverage baseline. The delivery decisions `preserve-protected-review-boundaries` and `preserve-test-runner-registration-and-isolation` record the bounded recovery.
- Original: The delivery guidance leaf changes the documented surfaces and produces full release verification.
- Amended: That leaf also preserves the original report, shared runbook, live stop/status anchors and registered test order, explicitly tests the additive verification guards and provisional suite, and isolates detached Git maintenance only in the failing disposable fixture. The existing test identities, assertions, histories and frozen acquisition scope remain binding.

## Open Questions (batch)

None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05

## Model Selection

selection: complete
provider: openai
catalog: /home/scareface/.config/orchestrail/model-catalog.md (refreshed 2026-11-09)
support: active collaboration tool and active Codex 0.169.0 model cache fetched 2026-12-07T12:45:13Z
uncertainty: comparable total cost and actual execution identity are not observed

- T-01 | model: gpt-6-astra | confidence: verified | floor: 4 | reasoning: high (supported by the active model cache; recommended based on scope and risk) | description_sha256: 379eb9a3ebeb7d889b44f2fb9e09428a321acb45aaa6ccb3dc3e21834ac01a38 | plan_row_sha256: dc30efb4108f8f1244cd569eb65b125ae44bcc60c50ce45ca10d6d23fc3cf2e7
- T-02 | model: gpt-6-astra | confidence: verified | floor: 5 | reasoning: high (supported by the active model cache; recommended based on scope and risk) | description_sha256: dad0dfced993ebc4cc300b3c2667d214d7e75a720e0d495079632179bbdb774f | plan_row_sha256: 7a37c10597d27c4543718db0d3e793c0f845a0cfaac39fddc3851ee1bdee48b8
- T-03 | model: gpt-6-astra | confidence: verified | floor: 5 | reasoning: high (supported by the active model cache; recommended based on scope and risk) | description_sha256: cd2dabc459a6e4a6a684b91daeb503b4e025ccc04c2cd78ec3ca7b7d80d8acab | plan_row_sha256: e00f36677c2ed9d50ac87d1f79121d1c3c77b8c7b7571b6da57f7f4f6abad0a0
- T-04 | model: gpt-6-astra | confidence: verified | floor: 4 | reasoning: high (supported by the active model cache; recommended based on scope and risk) | description_sha256: 47365332f447bdd49d8a5d23414b6ec378ae134acc9433d140549c8fd2f8c10e | plan_row_sha256: 55f90967fe2c624dfaa6d73ef911c5a75f43fa06f206f1396346f8056b6cb907
- T-05 | model: gpt-6-astra | confidence: verified | floor: 3 | reasoning: medium (supported by the active model cache; recommended based on scope and risk) | description_sha256: eae9ee846c5b6598db052c8b40b278365ef5bb92bdb52d52d8e75b9de9a8ff0d | plan_row_sha256: fd5abd723feae17ffffeab3efdf0c86f972397347aa8808ebd50de8b2ac3eab0

## Solution Design

### Variants

→ archived to state-archive.md

### Decision

Use the single optional standard-library helper specified in DM-1–DM-10 and C-1–C-8. Keep Git and runbook reads, execution and receipt verification, and review history and publication in separate internal functions. Apply one shared contract at the existing independent review entry points. Keep the output helper responsible for verifying its own artifacts. This design preserves the existing scope and fallback.

### Scope

Deliver preparation, check receipts, bounded rechecks and immutable review records, existing confirmation and recovery gates, workflow integration, documentation, audit disposition, and named tests. Generate the test coverage baseline with the existing additive-update procedure.

### Rejected

→ archived to state-archive.md

### Off-limits

- Keep the default contract validator, tests directory and frozen inventory unchanged.
- Preserve original independent review, TDD evidence, severity classifications, critical-failure gate and sole composite trigger.
- Keep repair policy, scheduling, provider and telemetry changes outside the contracted scope.
- Never pass an implementer's report or checkpoint path to a validator.
- Preserve reviewed description bytes after Discovery under the existing amendment rules.

### Invariants

- A verdict or task review section uses current, complete required-check evidence and independent inspection.
- Reuse needs exact effective inputs, explicit opt-in and intact evidence from a published independent review.
- Uncertain evidence and changed scope widen or block according to the accepted contract.
- Review records are immutable and bound to the reviewed subject and evidence.
- Persisted verification blockers or stale decisions gate all downstream execution.

### Acceptance Criteria

Fixture cases run in `scripts/check-scoped-verification.py`; text cases read the delivered files.

- **AC-01** (REQ-01, REQ-02, REQ-07, REQ-33) — Given V1, when `prepare --level leaf --scope-key T-01
  --description …/T-01-alpha/description.md` runs, then it exits 0 and lists `AC-1`–`AC-3`,
  `INV-1`, `OFF-1`, `defined` = `test` (reusable), `lint` (reusable), `undefined` = `typecheck`, and
  `atomic_tests` equal to the block's value; and given drafts stating `DONE` with (a) the `test`
  receipt exit code 1 and an `important` finding naming `test`, (b) no `lint` receipt, (c) a leaf
  block `atomic-tests: n-a` and `tdd_audit.atomic_tests: n-a`, then (a) is refused
  `verdict-inconsistent`, (b) is refused `check-missing`, and (c) is accepted when all else holds.
- **AC-02** (REQ-03, REQ-15) — Given V1, a draft with `tier: economy` is refused `tier-invalid`; a
  composite preparation has `minimum_scope: full-integration` and reason `merged-result`; and
  `rules/contract-verification.md` contains the `Tier:` line of C-4 verbatim.
- **AC-03** (REQ-04, REQ-44) — Given V1 at the second commit, a full-scope leaf draft whose
  `reviewed_paths` omit `src/a.py` is refused `coverage-incomplete`; and the delivered
  `workflows/spec-run.md` step 4.3 still contains "Do **not** give it the Implementer's reasoning or
  report" and cites `` `contract-verification → ## Reviewer inputs` ``, as does the `### Validator`
  section of `rules/contract-orchestration-roles.md`.
- **AC-04** (REQ-05, REQ-17, REQ-18, REQ-21) — Given V1, `run --check test --reuse` prints
  `action: executed`, `reusable: true` and `reuse_refused` containing `no-receipt`; a second run
  before any record prints `executed` with `not-referenced`; after an accepted T-01 draft
  referencing the first receipt is published (state S), the next run prints `action: reused` with
  the first `receipt_id`. Each of the following starts from state S with every other variant's
  change reverted: after (a) editing `src/b.py`, (b) adding untracked `src/c.py`, (c) setting an
  extra environment variable, (d) changing the runbook `test:` text, (e) running with `--work` set
  to a second `git worktree` of `R`, the run prints `action: executed`; after (f) writing `cache/x`
  (ignored) in `R` it prints `reused`. `run --check typecheck` exits 2 `check-undefined`.
- **AC-05** (REQ-06, REQ-07, REQ-28, REQ-30) — Given a published leaf record with verdict
  `NEEDS WORK`, a clean subject, finding `T-01/F1` (severity `important`, obligations `["AC-2"]`)
  open, all obligations verified through `method: ["inspection"]`, evidence path `src/a.py` for
  `AC-2` and `tests/test_a.py` for every other obligation, a matching final DM-8 notes entry and a later commit changing
  only `src/a.py`, when `prepare` runs, then
  `minimum_scope` is `finding-led`, `fix_diff` lists `src/a.py`, `open_findings` is `["T-01/F1"]`,
  `rereview` contains `AC-2` with `evidence-changed`, and `carry_eligible` contains the other
  verified obligations; a draft without an outcome for `T-01/F1` is refused `prior-outcome-missing`;
  a finding-led draft with `interface_impact` `unknown` for `src/a.py` is refused `scope-too-narrow`;
  the corrected draft with scope `full-leaf`, no `interface_impact` classifications, no carried
  obligation and `reviewed_paths` covering the change manifest is accepted with `expansion_reasons` containing `reviewer-widened`. In a task code
  review variant with matching prior evidence, adding an unchanged file to `--listed` that was
  outside both the prior subject and the fix diff requires `full-task` with `review-surface-expanded`.
  For a deleted fix-diff path with no `--base`, the reviewer reads from the prior reviewed head.
- **AC-06** (REQ-08, REQ-34, REQ-37) — Given an accepted record, it contains `scope`,
  `minimum_scope`, `expansion_reasons`, and per check `action` and `receipt_id`, and per obligation
  `state`; with `ORCHESTRAIL_SCOPED_VERIFICATION=off`, `prepare`, `run` and `record` each exit 4
  `disabled`, the store and `verification/` directories are byte-identical before and after, and
  `version` exits 0; every subcommand prints exactly one line on standard output.
- **AC-07** (REQ-09, REQ-13) — Given V1 and a published finding-led-eligible prior record, editing
  (a) the T-01 description or (b) `### Invariants` makes leaf `prepare` report
  `contract-changed`. With a published task-contract prior using that spec, (c) editing
  the spec file makes the task-level invocation report `contract-changed`; passing `--task-contract-hash` different from the prior record's does too;
  passing it to only one of the two does not.
- **AC-08** (REQ-10) — Given V1 at the second commit with untracked `src/c.py`, a modified tracked
  file inside the task directory and `--listed src/b.py`, `subject.entries` are
  `M src/a.py`, `listed src/b.py`, `A src/c.py` with digests, and no task-directory path; without
  `--base` only `listed src/b.py` appears; `--listed ../outside` exits 2 `path-invalid`.
- **AC-09** (REQ-11, REQ-12) — Given `reviews/T-01/1.json` valid (step `check`, open finding
  `T-01/F1`) and `2.json` whose JSON is damaged, `prepare` reports reasons exactly
  `["prior-record-invalid"]`, `prior.seq: 1` and `open_findings: ["T-01/F1"]`; given a valid latest
  record and a T-01 notes value whose last `verification: review T-01 check` entry is (a) missing,
  (b) `none — disabled`, (c) a different digest, `prepare` lists `prior-not-latest` in each case,
  and with the matching entry it does not.
- **AC-10** (REQ-16) — Given V1, two `prepare` runs with identical arguments print byte-identical
  lines.
- **AC-11** (REQ-14) — Given a NEEDS WORK record for T-01 and a later commit changing `src/b.py`
  (in T-02's `target_files:`), `prepare` reports `cross-leaf-change` and `minimum_scope:
  full-leaf`.
- **AC-12** (REQ-15) — Given a leaf prior record with verdict `DONE`, `prepare` reports
  `prior-accepted`; given a prior whose subject `clean` is false, `prior-subject-dirty`; given a
  prior whose head object was removed from a cloned fixture, `prior-subject-unavailable`.
- **AC-13** (REQ-19, REQ-20) — Given two stored receipts for the current inputs with exit codes 0
  and 1, `run --reuse` reports `conflicting-receipts` and executes; given one receipt whose stdout
  file was altered, it reports `receipt-damaged:<file>`, executes, and the altered receipt's bytes
  are unchanged.
- **AC-14** (REQ-18, REQ-32) — Given runbook `test:` commands that (a) end via `kill -9 $$`,
  (b) are run with the helper's `PATH` set to a directory holding only a symbolic link `git` to the
  real git (so `bash` does not resolve), (c) create the non-ignored file `src/gen.py`, the receipts
  show (a) `command_status {"kind":"signal","signal":9}` and `abnormal-exit`, (b) `start-error` and
  `abnormal-exit`, (c) an exit status and `inputs-changed-during-run`; and an otherwise accepted draft
  referencing (a) is refused `check-incomplete`.
- **AC-15** (REQ-17, REQ-22, NFR-04) — Given V1 with a command printing `out` to stdout and `err` to
  stderr and exiting 3, the receipt has `command_status {"kind":"exit","code":3}`, two output files
  with the exact bytes and mode 0600, an environment digest but no environment value, and the
  result line contains no output text; with the store directory unwritable before launch, `run`
  exits 3 `store-unwritable` with `started: false` and the command's marker file is not created.
  If the test denies final receipt publication after a command starts, `run` exits 3 with
  `started: true`, no usable receipt and exactly one command launch. With case C and uncertain
  command start, failed receipt publication reports `started: null` and also forbids replay.
  A proven check launch failure with `started: false` and `command_status.kind: start-error`
  blocks the workflow without another execution.
- **AC-16** (REQ-23) — Given a command `sleep 30` and SIGTERM sent to the helper after the command
  starts, the helper exits 4 `interrupted`, the command's process group is gone, and no receipt
  exists.
- **AC-17** (REQ-24, REQ-25, REQ-26, REQ-27, REQ-29, REQ-31) — Given V1: an accepted draft
  publishes `reviews/T-01/1.json` and the next accepted draft publishes `2.json`; with a dangling
  symbolic link `reviews/T-01/2.json` planted next to `1.json` before `prepare`, an accepted
  full-scope draft makes `record` exit 3 `record-conflict`; editing `src/a.py` after `prepare` makes
  `record` refuse `preparation-stale`; drafts that omit `INV-1`, mark `AC-1` carried in a full
  scope, reuse id `T-01/F1` for a new finding, or leave a failing `lint` receipt unnamed by any
  finding are refused `obligations-mismatch`, `carry-invalid`, `finding-id-invalid` and
  `check-failure-unreported` respectively.
- **AC-18** (REQ-38, REQ-39, REQ-40, REQ-41, REQ-42, REQ-43, REQ-46, REQ-47) — Given the delivered
  tree, `rules/contract-verification.md` has the C-4 front matter and every anchored line verbatim;
  `/atomic-validation-check`, `/validation-contract`, `/validation-review` and `/composite-validation` cite
  `` `contract-verification → ## Review procedure` `` and contain `run --reuse`, `prepare` and
  `record`; `/validation-issues` contains `Findings: <ids>`; `/validation-execute-fixes` and `/validation` cite
  `` `contract-verification → ## Recheck` ``; `/atomic-validation-check` names `typecheck`, `Verified
  obligations` and `Unverified obligations`; `templates/.ai/context/runbook.md` contains the line
  `reusable:` inside `## Commands`; each of those six workflows lists `rules/contract-verification.md`
  under `loads:` → `mandatory`; and no workflow gains a line matching
  `call ./composite-validation`.
- **AC-19** (REQ-38, NFR-05) — Given the delivered rule, spec 013's `measure-context.sh check`
  reports no `rule-size-exceeded` and no `textual-load-undeclared` finding for any edited file.
- **AC-20** (REQ-45) — Given the delivered tree, `rules/contract-verification.md` contains the
  `Availability:`, `Mutation:` and `Record:` lines of C-4 verbatim, and each of `/atomic-validation-check`,
  `/validation-contract`, `/validation-review` and `/composite-validation` contains the C-5 fallback sentence
  verbatim.
- **AC-21** (REQ-33, NFR-06) — Given V1 with T-01's block lacking `atomic-tests:`, `prepare` reports
  `atomic_tests: absent`, and a draft with `tdd_audit {"atomic_tests":"absent","outcome":"performed"}`
  is accepted when all else holds; a task-level draft with `outcome: performed` is refused
  `tdd-audit-invalid`.
- **AC-22** (REQ-48) — Given the delivered `.gitignore`, it contains `/.ai/tasks/*/*/verification/`
  and `git check-ignore` reports `.ai/tasks/todo/task-x/verification/reviews/T-01/1.json` ignored.
- **AC-23** (REQ-36, NFR-02) — Given the helper source, a static scan finds no import of `socket`,
  `http`, `urllib`, `ssl`, `ftplib`, `smtplib` or `asyncio` and no `subprocess` call naming
  `claude`, `codex` or `windsurf`; given snapshots (path, type, bytes) of `R` and of the receipt
  store taken before and after a call, `prepare` changes nothing, an accepted `record` adds exactly
  one file under `<task>/verification/reviews/`, and `run` of the V1 `test:` command adds files only
  under the receipt store.
- **AC-24** (REQ-35) — Given the helper imported by path, its function
  `version_supported(version_info: tuple[int, ...]) -> bool` returns false for `(3, 10, 0)` and true
  for `(3, 11, 0)`, and `main(argv, version_info=(3, 10, 0))` returns 4 after printing error
  `runtime-unavailable`; given `--work` in a directory that is not a git work tree, `prepare` exits
  4 `not-a-repository`.
- **AC-25** (REQ-49, REQ-50, REQ-51, REQ-54) — Given the delivered tree, `bash
  scripts/validate-contracts.sh` passes with no change to that file, to `tests/` or to
  `inventory-amendment.json` (including its `DEPLOY:` checks); `python3 -I tests/golden-runs.py` passes with
  unchanged expectations; `python3 -I scripts/lint-instructions.py` exits 0; a disposable deployment fixture installs
  `rule-contract-verification`; and neither
  `scripts/validate-contracts.sh` nor `scripts/sync.sh` names `check-scoped-verification`.
- **AC-26** (REQ-52, REQ-53) — Given the delivered tree, every file of C-8 is changed as listed,
  `.ai/adr/index.md` has an Accepted row for the new ADR, and the ADR names each item of C-8's ADR
  content and either each spec 010 proposal assigned to the audit owner value `15` with its disposition or the statement
  that no audit proposal was available.
- **AC-27** (REQ-21, REQ-37) — Given V1, `run --check build` exits 2 `check-undefined`, the
  `build:` command is not executed and no receipt is created; every failure line carries `error`
  and `detail`.
- **AC-28** (REQ-55, REQ-45) — Given the delivered tree, `rules/contract-verification.md` contains
  the `Checks:` line of C-4 verbatim, and `/atomic-validation-check`, `/validation-contract`, `/validation-review` and
  `/composite-validation` each cite `` `contract-verification → ## Review procedure` `` in
  the same paragraph that names their fallback, so the classification applies with and without the
  helper.
- **AC-29** (REQ-28, REQ-07) — Given a NEEDS WORK T-01 record with open `important` finding
  `T-01/F1`, an empty fix diff, and a `## Task Analysis → ### Assumptions` section (outside every
  DM-2 contract source) added to `state.md` whose line `<n>` reads
  `- owner: T-01/F1 accepted as intended`: a draft giving `owner-accepted` with `decision: null`,
  with `decision: task:state.md:<m>` where line `<m>` is a copy of that text inside
  `## Subtask Progress` or `## Code Review`, or with `decision: task:verification/drafts/d.json:1`
  is refused `owner-decision-unreferenced`; with `decision: task:state.md:<n>`
  and every other DONE condition met, `DONE` is accepted; a new finding `T-01/F2` with status
  `owner-accepted` is refused `finding-id-invalid`; with outcome `owner-decision` (finding kept as
  `owner-decision`), `DONE` is refused `verdict-inconsistent` and `NEEDS WORK` is accepted.
- **AC-30** (REQ-27) — Given the AC-05 situation (so `AC-1` is carry-eligible), a finding-led draft
  marking `AC-1` `carried` with non-empty `evidence_paths` is refused `carry-invalid`; with `[]` it
  is accepted and the record's `AC-1` carries the prior record's evidence paths and digests and
  `carried_from` equal to the prior `seq`.
- **AC-31** (REQ-01) — Given V1, `prepare --level task --scope-key task --step contract` lists
  `AC-1`, `AC-2`, `INV-1`, `OFF-1`; `--step review` lists no obligations; with `flow: quick` and a
  `## Contract (quick)` holding one acceptance item, `--step contract` lists `AC-1` from it; and a
  `### Invariants` section with text but no list item yields one `INV-1` with `unstructured: true`.
- **AC-32** (REQ-10, REQ-18) — Given a second worktree `W` of `R` in which
  `.ai/tasks/todo/task-01-demo/state.md` is modified, `prepare --work W --task
  R/.ai/tasks/todo/task-01-demo` lists no path under `.ai/tasks/todo/task-01-demo/` and reports
  `clean: true`; given an untracked nested repository `R/vendor/x/` (with its own `.git`),
  `run --check test` publishes a receipt with `unknown-input:nested-repository` and
  `reusable: false`.
- **AC-33** (REQ-11, REQ-13, REQ-06) — Given a NEEDS WORK T-01 record with open finding
  `T-01/F1`, a matching final DM-8 notes entry and an edited T-01 description, `prepare` reports reasons exactly `["contract-changed"]`,
  `minimum_scope: full-leaf` and `open_findings: ["T-01/F1"]`; given no record, reasons are exactly
  `["no-prior-record"]`; given `reviews/task/1.json` (step `contract`) and `2.json` (step `review`),
  `prepare --level task --step contract` selects `1.json`.
- **AC-34** (REQ-12) — Given T-01 notes split over two `notes:` field groups whose last group has a
  continuation line ending with `; verification: review T-01 check #1 full-leaf sha256:<digest of
  1.json>`, `prepare` does not list `prior-not-latest`; when a later entry
  `verification: review T-01 check none — disabled` follows it, `prepare` lists `prior-not-latest`.
- **AC-35** (REQ-55) — Given the delivered tree, `/atomic-validation-check` and `/composite-validation`
  contain the C-5 replaced sentences verbatim and, after joining lines and collapsing whitespace,
  no longer contain "reported as evidence gaps;
  do not claim" or "report unavailable checks."; `/atomic-validation-check`, `/composite-validation`,
  `/validation-contract` and `/validation-review` each contain the C-5 blocker text for their level, including
  `verification check <name> could not complete`.
- **AC-36** (REQ-10, REQ-45) — Given V1 plus a T-02 description whose `working_dir:` (relative to its own
  directory) resolves to `R/svc`, a directory of the same repository holding `x.py`, and T-02
  `target_files: x.py`, `prepare --level task --step contract
  --listed R/src/a.py --listed R/svc/x.py` (absolute paths) lists both as top-level-relative
  entries, and a cross-leaf check for T-01 resolves T-02's `target_files:` against `R/svc`; a
  `--listed` path inside a different Git repository, including an independent nested repository
  at `R/nested`, exits 2 `path-invalid`.
- **AC-37** (REQ-56, REQ-66, REQ-67, REQ-68, REQ-69) — Given persisted verification
  blockers, the C-5 guards select these actions: (a) a leaf or composite resets
  only its verification blocker at startup; (b) the task parent resumes the blocked writer;
  (c) standalone code review stops on the contract blocker; (d) issue collection sees
  a present Code Review but stops if either task review section is blocked, with no
  decision write; (e) the leaf parent resumes at check despite an older `pav-propose done`,
  and standalone proposals and closure stop. After interruption immediately after clearing
  the blocker, the same persisted update contains `last_action: verification check pending`,
  so the parent still resumes at check and standalone proposals and closure still stop. For a task
  contract blocker with pre-existing completed review, issue and fix evidence, interrupt after the
  contract succeeds. Resume at code review, then refresh issues before using their decisions.
  Direct fix creation, fix execution and validation finalization stop on those stale sections.
  Preserve valid prior assignments and completed fixes. The suite checks the exact guards and
  placement against blocked, stale and clean cases.
- **AC-38** (REQ-57, REQ-17) — Given V1 with `ORCHESTRAIL_OUTPUT_CAPTURE` unset and
  `ORCHESTRAIL_HOME` pointing at a copy of the delivered checkout (spec 016's helper present),
  `run --check test` publishes a receipt with `output.mode: capture-output`, an `artifact_id` that
  names a directory under `<git common dir>/orchestrail-output/`, a `manifest` with exactly the
  nine DM-4 keys, `purpose: test` and `argv_sha256` equal to the SHA-256 of
  `["bash","-c",<test value>]` in spec 016's DM-2 canonical form; nothing is created under the receipt store's `outputs/`; the result
  line's `output_reference` matches spec 016's DM-6 grammar. After an accepted record references
  it: deleting the artifact directory makes the next `run --reuse` report `receipt-damaged:<file>`
  and execute; renaming `scripts/capture-output.sh` inside the same `ORCHESTRAIL_HOME` copy (switch
  still unset, so the environment digest is unchanged) makes it report `capture-unverifiable`,
  execute in mode `direct`, record `fallback: unavailable`, and publish a receipt whose
  `inputs_digest` equals the capture-mode receipt's. With the real artifact intact, a receipt whose manifest copy or
  mapped command status disagrees with the verified artifact has unusable evidence even if its
  receipt self-digest is recomputed.
- **AC-39** (REQ-58) — Given V1 with `ORCHESTRAIL_OUTPUT_CAPTURE` unset, spec 016's helper present and the runbook `test:` value
  `printf x >> cache/launches; echo git` and a pre-existing ignored `cache/` directory,
  `run --check test` publishes a mode-`direct` receipt with `fallback: git-command-refused`
  and `cache/launches` contains exactly one byte `x`; with
  `ORCHESTRAIL_OUTPUT_CAPTURE=off` the receipt records `fallback: disabled`; with a regular file at
  `<git common dir>/orchestrail-output` it records `fallback: store-unsafe`.
- **AC-40** (REQ-59) — Given V1 with `ORCHESTRAIL_OUTPUT_CAPTURE` unset and `ORCHESTRAIL_HOME` pointing at a fixture copy where
  the runbook command appends one byte `x` to `cache/launches` in a pre-existing ignored
  `cache/` directory, and `scripts/capture-output.sh` starts that exact command, prints `capture: v1 unpublished` and
  `OUTPUT none — publish-failed` on standard output and exits 125, `run --check test` publishes a
  mode-`capture-output` receipt with `command_status {"kind":"aborted","label":"unknown"}` and
  reasons `abnormal-exit` and `capture-failed`, the counter contains exactly one byte `x`, and an otherwise accepted
  draft referencing it is refused `check-incomplete`; with the switch still unset and a stub that publishes a manifest whose
  `capture_status` is `partial` and whose `verify` exits 0 with a conforming JSON reply for
  that artifact and digest, the receipt retains its artifact id and reference, lists
  `capture-failed` and has `unusable` evidence.
- **AC-41** (REQ-60) — Given the delivered tree after specs 016 and 017, step 5 of
  `workflows/atomic-validation-check.md` contains the C-5 resulting first sentence (naming `test:`, `lint:` and
  `typecheck:`) and the C-5 resulting sentence verbatim and retains the separate GREEN audit;
  `workflows/composite-validation.md` contains its C-5 resulting sentence verbatim.
- **AC-42** (REQ-61) — Given the delivered tree, `python3 -I scripts/check-capture-output.py` passes
  and its cases for spec 016's C-5 rows 3a and 5 contain this spec's C-5 resulting sentences.
- **AC-43** (REQ-62) — Given V1 and a coordinator-owned T-01 review, when the reviewer
  returns a valid draft and the root records it from a separate process using the pinned
  workspace and options, then only the root publishes `reviews/T-01/1.json` and applies
  the state delta. Give one reply an invalid JSON draft, another a different real worktree at the same head,
  and another the same worktree after a candidate commit. Each publishes no record or verdict.
  A second refused draft selects full review under C-4. In a separate sequential composite
  variant, the assigned reviewer publishes its record and returns a delta; only the orchestrator
  verifies and applies the shared state change. The fixture needs no scheduler.
- **AC-44** (REQ-63) — Given V1 and a full leaf draft citing the reviewed byte digest
  of `tests/test_a.py` outside the listed paths, using only `--listed src/a.py` and no `--base`,
  make a fixed worktree edit to `src/a.py` before preparation so the subject already reports
  `clean: false`. When only the test file's worktree bytes change before `record`, the
  recomputed preparation digest still matches and the draft is refused with `preparation-stale`.
- **AC-45** (REQ-64) — Given the AC-05 prior record with `AC-1` verified by a usable
  successful `method: ["check:test"]` instead of inspection, its evidence paths unchanged and
  no linked finding, when `prepare` computes the recheck, then `AC-1` is absent from
  `carry_eligible` and present in `rereview` with `why: check-evidence`.
- **AC-46** (REQ-65) — Given a task-level lint exit 1, the delivered C-5
  workflow contract exposes a check finding with severity at least `important`
  in the task review section and instructs `/validation-issues` to read it even
  with a `none` record marker. The standalone suite checks the named headings,
  fields and fallback instructions in all three workflow sources.
- **AC-47** (REQ-70) — Given a defined check appending to a tracked file every run,
  the first and second executions report `inputs-changed-during-run`. The C-4
  mutation rule applies the C-5 blocker after the second result. The counter contains
  two bytes, neither verdict nor record is published, and the marker is `none — blocked`. In a
  variant where lint mutates once after test succeeds, both reports need results on the final
  inputs. The earlier test is run again and the variant covers the native path as well. Changing
  the inputs again before the native verdict blocks publication and starts no third check.
- **AC-48** (REQ-24, REQ-25) — Given two drafts from one preparation, interleave their
  recomputed snapshots before either writes, then publish the first. The second exits
  3 `record-conflict` without publishing the next number. If it begins recomputation
  after the first publishes, it is refused `preparation-stale` even before the state
  marker is written.
- **AC-49** (REQ-72) — Given otherwise valid V1 drafts with a verified obligation,
  `record` refuses `evidence-missing` for (a) an empty method, (b) inspection with
  neither a path nor a note and (c) a `check:typecheck` method for an undefined check.
  A passing current test receipt satisfies `check:test`.
- **AC-50** (REQ-71) — Given task files from two service directories with a local
  runbook in the first and an umbrella runbook selected by the second, execute two
  distinct `test` instances in their established directories through full fallback.
  Repeating a file yields no duplicate instance. A non-zero second check persists at
  `important` or higher even if the first passes.

## Subtask Progress

T-01 | Prepare review evidence and manifests | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent review complete and preparation accepted
  target_files: scripts/scoped-verification.py, scripts/scoped_verification_engine.py, scripts/check-scoped-verification.py, scripts/test-set.json
  blocker: none
  notes: tdd: red digest — AC-1 → test_leaf_preparation_has_exact_contract_obligations_and_checks, test_preparation_is_deterministic_self_digested_and_read_only; AC-2 → test_changed_and_listed_paths_merge_and_exclude_task_files, test_nested_and_foreign_linked_repositories_are_refused; AC-3 → test_disabled_subcommands_do_nothing_and_version_still_works, test_runtime_version_interface_rejects_older_python; integration, 25 cases collected before implementation, 43 expected missing-helper assertion failures, zero errors; OUTPUT 4ae03b2b9fe57a3b868f69444c091a6e | sha256:fd15a150a2ce10cf3bbeb5bc4f5ef536e2e2443efdd5d9e88064c4fc111f39ef | exit:1 | capture:complete; tdd: test amended — test_preparation_is_deterministic_self_digested_and_read_only — exclude the terminal LF only from the preparation self-digest, as scoped verification DM-7 uses the self-digest definition in the accepted orchestrator-overhead Data Model. The exact digest assertion and all other assertions stay enforced.; tdd: green — 25 cases pass under CPython 3.12.16 and 3.14.4. Exact source and frozen test hashes verified. OUTPUT 050cbb86d747a0ec169b38dea5f7646f | sha256:a3668d1feb58345304cd4a5ccf635f909e196400a1a8132201aa745bde2b54d4 | exit:0 | capture:complete; Independent review returned NEEDS WORK due to path rebinding through parent navigation and divergence from Git user excludes. Initial full validator was intentionally interrupted with SIGTERM. Added two regression tests before product edits and observed four exact failing subcases. OUTPUT ea44f5ee8e4505e465fef9ede4b01cd8 | sha256:dade378017ef975aff234b7da55b8d4a135d6f34b13e6083375fe1fd014c5169 | exit:1 | capture:complete; tdd: green — 27 cases pass under CPython 3.12.16 and 3.14.4 after correcting effective Git ignores and preventing path rebinding. Retained the frozen proof of both regressions.; Fresh independent review confirmed the first repairs and found missing file-directory transition handling, incorrect rejection of final directory symlinks, and raw description path rebinding. Retained the canceled full validator OUTPUT 1edf886644f1562262c231550f04a45c | sha256:18f93d4f8d4f658eee7a64c685eedd1c2d746faea0c18dc5e35e0161a4afde82 | interrupted:SIGTERM | capture:complete. Three new tests failed in four subcases before product edits. OUTPUT 4f6e613545c1597355632f51da09aebb | sha256:3bed8633fa47c16e7102d55680d21c03db8185fd84346b3f2e0b15088041fddf | exit:1 | capture:complete; The three path repairs pass all 30 frozen cases on CPython 3.12.16 and 3.14.4. REQ-35 and A-02 require a parse-safe entry point before loading the modern engine. Confirmed three expected failures on the existing entry. tdd: test amended — test_helper_has_no_network_imports_or_model_launches — keep the earlier source inspection and extend its identical checks to the private module so moving implementation cannot reduce coverage. OUTPUT 0d8e511d6ab1ffde4ca37ecf55cf7d9f | sha256:beddac8337c19aff81cf4c2c80bd171263e1e8102b0365a52a4ea8d6faa54bc6 | exit:1 | capture:complete; tdd: test amended — test_old_runtime_reports_before_loading_the_engine — execute the launcher source as __main__ directly inside the constrained fixture. On CPython 3.12 runpy imports pkgutil and typing before opening the launcher, so the original fixture failed before reaching the subject. Preserve the simulated legacy runtime, modern-import blocker and exact exit/JSON assertions.; tdd: green — 32 cases pass on CPython 3.12.16 and 3.14.4. The amended legacy fixture independently reproduces the prior failure and reaches the corrected launcher without loading the private engine. The test amendments preserve case identity and add coverage.; Focused independent review confirmed the earlier repairs and found present ignored bytes misrepresented as absent after staged deletion and invalid parent traversals rebound to normalized paths. No full validator was started. Two added tests failed in seven precise subcases before product changes. OUTPUT 4f3ce42dff979468c5a5892a17bc3f58 | sha256:f15a710365200d16454502398beb42b22f99623a662e3031a219b7f7890e4de2 | exit:1 | capture:complete; tdd: green — 34 frozen cases pass on CPython 3.12.16 and 3.14.4. Source hashes match the independent handoff candidate. The manifest distinguishes staged removal from absence, and raw traversal checks precede normalization.; tdd: test amended — test_contract_hashes_change_only_with_owned_source_bytes — replace the unrelated synthetic progress text in the fixture with a neutral marker and update its matching edit. The invariant still compares both contract digests before and after an out-of-contract progress update. Actual full validator at 2b59b94 exited 1 with 896 passes, three dependency-path fixture failures, and two optional skips. The retained complete stdout digest is 8b2ea79edc1fa859f15de80f7b83250dc7af58c89da70df89e1627d8a7e56d1e. Retry the documented physical Python interpreter path and retain earlier outcomes.; Independent review DONE at 9533dfc4d0b9d6d9d8c691c6d2218d836beba782. Focused suite 34/34, instruction lint and Bash syntax passed. PATH=/usr/bin:/bin bash scripts/validate-contracts.sh exited 0 after 496 s with 899 passed, 0 failed and 2 optional hygiene skips. The retry fixed the verified mise shim failures in isolated PATH fixtures. Source-bound output SHA-256 ea89d10b0a55e54a4b224f3d5ef810ccbb4b410be758a90d760f21caaf5113fe under /tmp/orchestrail-preparation-retry.50apfx87. No open important findings or improvement proposals.; Draft pull request verified on main at the reviewed source head. Subsequent documentation-only state commit records this URL and the review result.
  branch: feat/verification-preparation
  base_branch: main
  base_commit: e35d135e5eecf838bc829a554aaba14aad090c70
  commits: 1354099c58cd7c0ffa7f224a792707b278f4300e, 23f5eb495d0ed55ccde843046477db615fded46e, d58568af33dc9d4383cd0221833639ea0e8df8f2, c2d1a9e45c984925b8388d2bdf3f647977a86604, 05c935e11f51ec51ffc6508aaba42083b4188294, a8e78611b6c12c913a9384334338eac66f50dc8b, d0cace618d77041a64d80d89415648cd8b889e95, 28fcc50e8e60030a4f5f5602c94f37392c360c67, 6ef4b9f0c934a516509768d757a88f0300273558, 7fa55f6fcf3031c9e91035b4c3853fcc7f89acc8, e7cccf7f76c6ee9fbb2d9dfb4c29739a78b7bbae, ad07392337564142b648dd459709f2e73045fffb, 2b59b94356bcb2cce4e9ae2b8bf3179d62354003, 9533dfc4d0b9d6d9d8c691c6d2218d836beba782
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/264


T-02 | Execute checks and verify their receipts | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent receipt review complete and verified draft pull request published.
  target_files: scripts/scoped_verification_engine.py, scripts/check-scoped-verification.py
  blocker: none
  notes: The private engine owns check execution and receipt storage. The approved public entry point and test suite carry forward from the reviewed preparation branch.; tdd: red digest — AC-1 → test_only_a_verified_same_task_reference_enables_reuse, test_conflicting_usable_receipts_force_execution_even_without_two_references; AC-2 → test_direct_result_is_canonical_private_and_preserves_nonzero_exit, test_real_capture_binds_manifest_command_and_stream_evidence; AC-3 → test_post_launch_publication_failure_reports_started_without_replay, test_interrupt_terminates_child_group_and_publishes_no_receipt. All original 34 tests pass and all 34 new cases fail for the missing run behavior, producing 38 assertion failures and zero errors. OUTPUT 92da9af4e53d2a9c3649d51102a0f042 | sha256:0d8737af0fd6cb784681b8e3a945f63fa2e235e29728817e18ef3bd613831bd1 | exit:1 | capture:complete; tdd: green — 68 cases pass under CPython 3.12.16 and 3.14.4. Root independently verified the 68-case capture, clean instruction lint and exact frozen test and engine hashes. OUTPUT 34a4cd1cc7f3a2fab2242e1f7d89b61d | sha256:a48df5455d466ff5a65460f0b289c689e9815b5de2481402750fc6cee18a1ea9 | exit:0 | capture:complete; Independent receipt review NEEDS WORK at de04c75, with the original 68 focused cases passing. Frozen repair RED 777d71f preserves all original tests and reproduces six findings in 8 cases with 0 errors. OUTPUT 23f31b9790d91a35dbd37a587b66a5ac | sha256:0d57c33634e3696115a755b92d2d74e52fdb4ae324557b53db08d188dfc77b91 | exit:1 | capture:complete.; Repair GREEN 3a17557 retains the frozen tests and launcher, changes only the private engine, and passes all 76 cases on CPython 3.12.16 and 3.14.4. Independent focused capture: OUTPUT 91522ee70b326317c45fb6858ca293e7 | sha256:36e7fa3ad54ac5a5af5b5efc30d8e57c058dfc31f8f8b60302bc69917207aa60 | exit:0 | capture:complete. Instruction lint and whitespace checks passed.; Independent re-review NEEDS WORK at 3a17557 with 76 passing cases. Frozen RED 0af1f9b adds five expected failures for exact shell launches, signal handling through stdout, and invalid review fields. The original 76 test bodies are unchanged; the fixture now preserves its caller PATH. 8 existing boundary tests pass and 0 errors. OUTPUT 911fd37171fc66b922b3d4b3c63f78db | sha256:e9b75180dc77e01e0b392ac4d4d430faad665c9fa2f1f033bcf0aed0e38137b5 | exit:1 | capture:complete.; The unreadable selected executable reproduced a usable command outcome with a null executable digest and incorrect reuse eligibility. Additive frozen RED 5a4d3d6 preserves earlier tests. OUTPUT e6481361ec6684b0a4672891d8f7ee0c | sha256:08a9a3c641a85735c6a920d79dc7f34d792984dc8239c78cc88b8e60da87b107 | exit:1 | capture:complete.; GREEN 781071c changes only the engine and passes all 82 tests on CPython 3.12.16 and 3.14.4, including the frozen residual and unreadable-identity cases. Independent focused capture: OUTPUT a4a5b60235fdb232b958d842490b441b | sha256:2737f8028b027206107e5e8fb1b3c316e98d28e92a2703f72b5341d35b6e9799 | exit:0 | capture:complete. Canonical instruction lint and whitespace checks passed.; Independent validation DONE at 781071c2018d25be534d6721a1a2b04cf0139bc5. Archived RED replays at 0af1f9b and 5a4d3d6 produced exactly five and six expected failures respectively with zero errors, preserving all 76 earlier methods. Archived GREEN passed 82 cases. Signals during write and flush preserved a single immutable receipt and one actual launch. Full runbook validator passed 899 checks, failed 0 and skipped 2 optional checks, with the pre-existing unreleased contract version warning. OUTPUT 4a11f79381eb74d5cf0c8a4e01751fe7 | sha256:503dca7ff1df1902dd051a94e78219ba3e433e32c6b6ada05fddc0a8ce756bbf | exit:0 | capture:complete. Shell syntax passed; optional ShellCheck is unavailable. Hosted draft 265 was verified open on the exact branch and predecessor c6c58ce07440af24714fa40829a2a6e954370d23.
  branch: feat/verification-check-receipts
  base_branch: feat/verification-preparation
  base_commit: c6c58ce07440af24714fa40829a2a6e954370d23
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/265
  commits: 11e0b9fce9e0277523142951c0b521844c6b964b, de04c75e647b1960775574813cb569fd6acf18f8, 777d71fcd97f63c3508ea63661b0d5ded18b00f7, 3a17557c70198419bc657fe5681b9714447667b0, 0af1f9ba83777cb065a8a53ada74f774af312b87, 5a4d3d65a30d6a72883175eacdc656640409c710, 781071c2018d25be534d6721a1a2b04cf0139bc5


T-03 | Publish review records and plan rechecks | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent record and recheck review complete. Verified draft pull request published.
  target_files: scripts/scoped_verification_engine.py, scripts/check-scoped-verification.py, .gitignore
  blocker: none
  notes: The public entry point already delegates to the private engine. The record and recheck implementation extends that engine and its registered acceptance suite. The predecessor's exact hosted head is pull request 265 at 4c99fd56fe2ad824eaf76172835bf5b43b3695c7.; TDD RED 16b47fb adds 49 integration cases covering immutable publication, exact history, eligibility and carry, new and prior finding obligations, exact check receipts, fail-closed owner decisions, concurrency and the source ignore rule. Original 82 tests and fixtures are byte-identical and pass. The independent RED run reports 95 expected assertion or subcase failures, zero errors, and one intentionally passing specimen-provenance fixture. OUTPUT 062b129b1bd9c5e4abe72f4125fa7566 | sha256:50c658a20573cee2efede20bb80ecb2e6d0ef7d889d1faef39a10cef42657b25 | exit:1 | capture:complete. Frozen suite SHA-256 d8257845baf8b59452698139081952086b7a6d40953f668bda471ff20c8b9a52.; TDD GREEN 7c5aa5b passes all 131 tests with frozen suite bytes under CPython 3.14.4 and 3.12.16. Raw log SHA-256 values are 374ed46ad01b4c0cb73416c76a1212b6e9fbb333bf5a2136f15966170ae4579a and d739988da1358ca62212f424de2ec0b869a6129098af986a7245188b029fc17b. Launcher and earlier product files are unchanged. The candidate adds record and recheck implementation in the private engine and the exact generated-evidence ignore line. Whitespace and instruction lint passed.; Independent review at 7c5aa5b passed 131 existing scoped cases and returned NEEDS WORK for pathless inspection notes, Unicode JSON, invalid stored history, physical owner decision sources and exact refusal reasons. Frozen defensive RED e4665d9 adds 8 methods without modifying the earlier 131 cases or fixtures. Independent run reproduced 19 intended assertion or subcase failures, zero errors, and a passing prose-note control. OUTPUT 2c5e3bdaed58f1feb9ce0a25afede476 | sha256:65a8cdbb531c5b66e55d979bb252f5eb139bf96fe1c0b0d6e31d6e046a97f5ea | exit:1 | capture:complete.; Defensive GREEN 323ff64 changes only the private engine. All 139 scoped tests pass under CPython 3.14.4 and 3.12.16 with unchanged frozen tests. Raw logs sha256:c4de219437e9a1ff3e4c4ec270a051ffc0f9db1251d89646011e9b1d391c33b2 and sha256:b71c57c233ed6fd807df112128dc32740c95741d2f424766a6f4bdbcd5f57136 match the verified runs. Instruction lint and whitespace checks pass. Decision files use direct physical paths, and notes remain free prose while requiring a contract source and an observation.; Independent re-review at 323ff64 passes 139 cases but returns NEEDS WORK on valid description prose, a vacuous stored note, and a non-UTF-8 path error. Test-only commit 859d5e4 preserves all earlier 139 cases and fixtures. Independently observed four expected assertions with zero errors across three cases. OUTPUT 2f1a8e9473d31fef681293736e9b75a8 | sha256:e14afa851c201b23630254cff1d40e3f6be94baffc3f2bf21bd1434384aadab1 | exit:1 | capture:complete.; GREEN 168d199 changes only the private engine. All 142 scoped tests pass under CPython 3.14.4 and 3.12.16. Exact raw logs sha256:6c703604f8b5c390b2a109601b9b1900ff2f3b1334923dc110a8d02017e73c60 and sha256:31dd859201f86df4db61dcbb4cf2ceaddae62989cada7b08bcbfb5a19e4d19bd match the verified runs. Frozen tests remain sha256:850fd2ea280fb1e62931a0fa1c96be74a7765a1ad1e38feaf0fb15ec051b627e; instruction lint and whitespace checks pass.; Independent re-review DONE at 168d19991d593011e7a235a9c4c395de3e311b96. Twelve targeted checks passed and isolated 859d5e4 reproduced four assertions with no baseline changes. Valid prose published, enabled finding-led scope and supported receipt reuse. A vacuous stored note forced full review and a fresh check. The two raw-byte paths each returned one canonical JSON error. The unchanged default validator passed 899 checks, failed 0, and skipped two optional checks. OUTPUT 68405285b9ae9eb3639c38b739eeed34 | sha256:6f90bb39aac8ea7e18390bd70cc3da2de0e6dab9d6e993e6597af4cf0ed8a939 | exit:0 | capture:complete. Shell syntax passed and optional ShellCheck is unavailable. Hosted draft 266 was verified open and stacked on the exact predecessor 4c99fd56fe2ad824eaf76172835bf5b43b3695c7.
  branch: feat/verification-review-records
  base_branch: feat/verification-check-receipts
  base_commit: 4c99fd56fe2ad824eaf76172835bf5b43b3695c7
  commits: 16b47fb40180fdcc6223b062b1ed94d2db5f2444, 7c5aa5b30719fc0b4c125fc5a87e5e475d943ddd, e4665d9401df1dd4d83064991f7968d3ee8d547f, 323ff64ae81e2a7b4a9c3576607cdaee606600d4, 859d5e4c467ef67507e0511f065e7626b0add4d1, 168d19991d593011e7a235a9c4c395de3e311b96
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/266


T-04 | Apply verification across review workflows | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent review complete. Full contract validation passed and exact draft pull request verified.
  target_files: rules/contract-verification.md, rules/contract-orchestration-roles.md, rules/contract-orchestration-state.md, workflows/spec-run.md, workflows/atomic-validation.md, workflows/atomic-validation-check.md, workflows/atomic-validation-propose.md, workflows/atomic-validation-close.md, workflows/composite-validation.md, workflows/validation.md, workflows/validation-contract.md, workflows/validation-review.md, workflows/validation-issues.md, workflows/validation-create-fixes.md, workflows/validation-execute-fixes.md, workflows/validation-finalize.md, templates/.ai/context/runbook.md, scripts/check-capture-output.py, scripts/check-scoped-verification.py, .ai/memory/architecture.md, workflows/validation-classify-fixes.md, scripts/finalization_evidence.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: The verified predecessor is draft pull request 266 at exact source head 49df43e8aaa11c6c4ccfa63d96d4e9ba8442b0c8. Preserve the existing frozen validator, golden fixtures, review stops, TDD audit and composite trigger while adding the required review instructions.; Test-only RED b31ac5d adds 23 scoped contract cases, preserves 142 earlier cases and fixtures, and aligns exactly two existing capture methods while retaining all 187 capture test IDs. Independent RED: the scoped cases show 138 expected assertions and zero errors with the existing critical, GREEN and composite trigger case passing. OUTPUT 6e14776f1487616d1078c0dee4411eb4 | sha256:7555daf02cbd84dfb15e486cef4e536bb52a6fcc32d01e19ef8cc35b9cb5b1b5 | exit:1 | capture:complete. The two capture assertions fail for the required sentence and placement changes, with zero errors. OUTPUT 9a2ac27420a3ccf2cd1aafcad2729689 | sha256:d419d3591fd92b5aed1d44dc0f4634d241f205fb0597db8ef65a6416cdd4b85b | exit:1 | capture:complete.; The first complete capture run passed 186 of 187 cases. The existing inventory assertion measured 43 workflows, 75 rules, 4 principles, 17 shell and 92 Python files, requiring the owner to refresh the exact project-memory count with this rule. This advances only the mechanical inventory line from the planned guidance changes. The isolated inventory check passed immediately; complete capture recheck is in progress.; TDD GREEN 884bf15 changes the 17 authorized instruction files and the exact architecture inventory line needed for capture documentation. Frozen tests unchanged. All 165 scoped and 187 capture cases passed. Twenty source-dependent capture guidance and documentation checks passed after the final instructions froze. Instruction lint, context budgets and whitespace passed. Verified result summary sha256:2d263989a04f288de78326de469c95f3fef17cab5dc0dc8a14fede22a966e196 and final instruction manifest sha256:02eda35702301807f83e9d9dbc72d151cb0016ab0ef49f0e4fd3394aa2a45e1b. The preserved first capture attempt failed only on the then-stale inventory, with sha256:d6a12766f58f8ec141287b5ab739bd26f79f517a219d038f6b338bdc0e6a549a.; Independent review NEEDS WORK at 884bf15. Prior scoped 23 and focused capture 4 cases passed. Follow-up RED 0e57da6 preserves all 165 earlier methods, fixtures and capture assertions. Independent 12-case run reproduced 33 intended failures with zero errors across refreshed approval reconciliation, independent GREEN ordering and coordinator acceptance. OUTPUT 8c7a3849d9cd583d917204dd6606f367 | sha256:fd2034d14a914437e74c64354dd22568b1fb0f3761501b6b3949a2a510b47e2a | exit:1 | capture:complete.; GREEN 97815d9 changes only ten workflow sources. All 177 scoped tests and 20 capture source cases passed with test bytes sha256:8fb73a325857fb60ad047a8e38524927ae1ffc8caccade78d10516e8e9ba2ba4 and sha256:67207dd03c07c51d791aeeffc3e1c26796d4748bb81cde9b8ab7e7e53a7772ba unchanged. Instruction lint, context budgets and whitespace passed. Exact result summary sha256:09eace7f94b61a941e99b37d53aff81ad153649a6504076569d54f1dea68c69a; workflow digest manifest sha256:635b6bcd88ba02b062aa21b9dc590d71422e4788ace830b4327f11c4c998e039. The full 187-case functional capture proof is retained with all source-dependent cases freshly checked after the final instructions.; The controller recorded the owner-delegated compatibility decision after 97815d9. The existing fix classification append route and authoritative Validation/finalization delivery readers must apply current approval evidence to provably unstarted inactive history. This extends only the necessary consumers of the existing C-5 gate. Current-plan and progress history, frozen validators, test directories, existing statuses, critical and TDD gates and the single composite trigger remain protected.; Independent 97815d9 re-review verified the GREEN and publication ordering repairs and reproduced machine approval rejection, classifier stale-mapping reuse and missing composite proof. Test-only RED 280c918 adds 17 cases for actual before-completion and delivery readers plus producer instructions, preserving all 177 earlier cases and capture suite bytes. Independent run recorded 21 expected assertions with zero errors. OUTPUT 89cb1f35185ba24d991691e0d879d2e0 | sha256:c37b757aa41e9b63889c24e941009a9ba70e4958aa29d7e2eaf9dc97175bca4b | exit:1 | capture:complete.; Additive test-only RED 2d5513e exercised the in-progress consumer repair before the boundary predicates changed. A successful current decision set with no issues was incorrectly rejected, and a distinct composite's still-approved issue number was incorrectly treated as approval for an unrelated withdrawn task fix. Both are deterministic expected failures with zero errors. OUTPUT 20a7f3fa074eb19c54bb6bfb79f150c6 | sha256:2c978cdfbd17469edc2c2d99614659d65c731ba83e1760871527d9deb88e91 | exit:1 | capture:complete.; Additive test-only RED 4da3ac5 proves an active reviewed task-approved Case B fix must remain deliverable even though it belongs to a composite. The in-progress predicate rejected the legitimate current task approval with both absent and empty integration issue decisions. Two expected subcase failures and zero errors. OUTPUT 1e3a08614b892e94a10aba88a8315cd6 | sha256:73d27ca0cad49d2d15b1d4bbe11bf30f4e3f4275728d128ce4ba9792001fc30f | exit:1 | capture:complete.; GREEN 8df6d42 changes only the five authorized compatibility consumers. 197 scoped, 20 capture source, and standalone 113 phase behavior / 23 safety / 83 finalization workflow cases passed. Final source changes for initial lifecycle text were followed by 38 scoped source cases, 20 capture source cases, 5 finalization instruction checks, instruction lint and context check. Verified full evidence sha256:54f5885d60ed1e95e7aa596e7ca5b6c1e636c1ad19fd0f0d45c66939adca8089 and final source checks sha256:ed25e2beb2bf6ae44ec12454ae002c089aca8cf9fa8e2bf5e1c67d40321a252e. Frozen tests retained and whitespace valid. Withdrawn history keeps the canonical initial lifecycle and only current exact evidence permits it to leave active validation or delivery scope.; Independent 8df6d42 re-review confirmed original readiness, producer and membership repairs but identified ordinary pre-execution routing metadata rejection and acceptance of duplicate active mappings. Test-only RED d3bbe36 preserves all 197 earlier cases, fixtures and capture suite. Independent allocation cases reproduced 11 assertions, zero errors. OUTPUT 08684040a88a8c43496dcf7963d5d1e6 | sha256:8ff3021f57f9979fc5c7b1004661d6f49e01061749e77f4651d5ac6b681c1985 | exit:1 | capture:complete. Task and composite mapping cases reproduced 8 assertions, zero errors. OUTPUT eaf81161e72c185a119e8bc2b060c06f | sha256:c8ef738956965b49ca5191820253c8ddd7ab45fb9832258695d3bcd1ddc008ac | exit:1 | capture:complete.; GREEN 02db7c3 changes the finalization evidence reader and fix execution instruction only. Full 207 scoped and 20 capture source checks passed. Existing 113 finalization behavior, 23 safety and 83 workflow checks, lint and context budgets also passed on stable final bytes. Verified command/source/result manifest sha256:ada6b3b3ea85232b0dee4bc44a011103ddc8edb1b4ad9f40f8c69b5d9bb9a393, frozen scoped test sha256:35e6bb74a4080228a8cb326fd7c0b60212dff36eb61265acb8a3fab84075b16e. Metadata-only completion remains offline; delivery separately verifies the exact unused local ref at its recorded base and leaves historical allocations outside grouping and cleanup.; Independent 02db7c3 re-review passed 27 scoped controls and reproduced a remaining linked-checkout defect. Test-only RED 8c060f1 preserves all earlier tests and verifies pristine checkout, tracked edit and untracked source cases with an unchanged base ref. Independent result shows two expected failures and zero errors. OUTPUT 1e9f8357c5501fa18f5e0e6f6db34f83 | sha256:03cfbff99637320097db93adc7a8797f5c3a2a882b9a109ca6bb8d84a33d4b4e | exit:1 | capture:complete.; GREEN f5c2997 changes only the finalization evidence reader. Eleven targeted assurance checks, 113 standalone finalization behavior and 23 safety checks passed. The exact source sha256:816e0e8b925913144a5a89dcb6c20e45ce67e1d4779757dc3e699d560716fc68 and retained evidence manifest sha256:86e5644e3c079081f902800a296c7f2c78967aba0bac6fdb99b5bda0e5e5cca0 verify the final change. Metadata-only completion is unchanged. Delivery validates existing checkout identities and detects tracked or non-ignored untracked source evidence without mutating any checkout.; Full default validator at f5c299718fe2adc5a4ca12adbda70799142bfa63 passed 899 checks, failed 3 and skipped two optional checks. All three failures come from the same unchanged nested-validator source guard. OUTPUT f98a7733807250bbf7a0fe0c6b8ffc9a | sha256:c220bfaea4b0cb09aa7df3cebd6deda84c8f31d4e2fd487c03921780272163a4 | exit:1 | capture:complete. Independent read-only dependency inspection found exactly four pinned mismatches: three for the required workflows/spec-run.md update and one for scripts/finalization_evidence.py. Approval requested for updating those four dependency digests and the integrity digest of the unchanged guard manifest schema. No frozen test files were changed.; Read-only validation diagnosed the exact conflict with REQ-49 and AC-25. A source-guard diagnostic using only four proposed dependency digest updates in memory produced zero remaining guard findings; its candidate manifest digest is 04923c62593c31ec14494689b06365a33921c196327345eb34eaa4d0ebc648ad. The actual guard manifest and its seal remain unchanged pending owner approval. The standalone golden attempt with system Python hit the identical source guard and lacked pytest. OUTPUT 5889745fc353a95ecc27ee43523aa4dc | sha256:1f7234fd61c47b841fd0ac2c1c6c1996d77f7acceff5c94940caf8ea29e02df7 | exit:3 | capture:complete. Retrying with the pre-provisioned supported CPython 3.12.16 and pytest.; Supported CPython 3.12.16 golden suite with pytest 9.2.0 discovered 318 cases, passed 317 and failed only the nested source guard, with no skips. OUTPUT 9f8ca19300079f95e7fc617fdd01dc2a | sha256:1049c6d1496ee4e3c034e47f32845b8c52baace2fbb936cefa965323cbd99200 | exit:1 | capture:complete. The specific owner decision on the dependency fingerprint exception remains pending.; Owner-directed continuation recorded in the delivery controller under refresh-source-dependency-fingerprints. Independent verification DONE at e0b678d109f02686b60310341ec4f29e685a2930, whose sole parent is f5c299718fe2adc5a4ca12adbda70799142bfa63. Reconstructed both files byte for byte and matched raw Git source blobs, four original reference identities, and the sole seal. No coverage, case or assertion changed. Sealed source guard passed and validator runtime integration ran 2 cases with no failure on CPython 3.12.16.; After the authorized fingerprint refresh the CPython 3.12.16 full validator passed 901, skipped 2 and failed only the existing state-tool archive contract. OUTPUT daa05dae2864838c116d0e0d5614d1a1 | sha256:f75e6ee9cf533f916b2cc314427bf0f5201ec3ce6c8bd311b7435a8347ca25dd | exit:1 | capture:complete. Historical approval and classification titles differ and one composite resolves through an ordinary child. Canonical archive-only RED c92a77f failed only the finalized historical variant. OUTPUT 1004c14ed0be1d9778c8497aab9e9fbd | sha256:9b2b5ff6cb0d82c1acafcbc026ec88de1117fea0bb46fc3c861b6c639571fb93 | exit:1 | capture:complete. Current completion and delivery remain strict. Focused GREEN at 199e29cdd71afb2040cab30e9b24fcb068d31734 passed all eight archive, uniqueness, source and linked checkout cases. The actual archived task returned 25 pass, zero fail. Source guard passed with the same four pin positions and manifest seal e46b3a5e7318f4eff6db174aaee2bbce23f84eb177305abf03a4ff9a9d69baca.; Previous validator rerun was interrupted to cover additional observed archive path and malformed duplicate-marker regressions. OUTPUT c09a445df6ace28941ac13c25d2a3af6 | sha256:b7d3b25bf423ebae6c19cf5290a09d31a5dff97103bcbc0e8fcd5cef62ee90c3 | interrupted:SIGINT | capture:complete. The two intentional RED failures at 1bbbe59 proved those boundaries. OUTPUT a95c86cfe78dde845f37776327720673 | sha256:19cb07135bf06ba35057f6330dec12e70a9e28384da6a648900cf9928fa69e50 | exit:1 | capture:complete. Independent DONE at 9c9e7ad7b5606526000c3036f108cfd907574f8b: five focused tests passed, actual archive 25 checks passed, relative CLI passed, invalid and empty duplicate markers and withdrawal evidence refused. Active before-completion and delivery retain exact assignment checks. The total tests/ diff remains exactly four source hash values and manifest seal 347433df5273df49a081b7cbd017589fa0ca63c23d6eb0023bfe2e0d7babdc76.; Unchanged validator on 9c9e7ad7b5606526000c3036f108cfd907574f8b passed 902, failed 0 and skipped 2 optional checks. OUTPUT 196e6a5cd458884f7609501131fec5c3 | sha256:15f4ecdbae95cff026beff18c20890a2e9c17f7479778974049cecac0b6e44a8 | exit:0 | capture:complete. All 210 scoped tests passed on CPython 3.12.16. OUTPUT 90047bbe4cb99ce8d66179d10b906671 | sha256:66523c6b53c55d09cd50acc18068912a6548981556a91275d713e05111e07e77 | exit:0 | capture:complete. Lint and context checks passed.
  branch: feat/verification-review-gates
  base_branch: feat/verification-review-records
  base_commit: 49df43e8aaa11c6c4ccfa63d96d4e9ba8442b0c8
  commits: b31ac5d8d2c8b73af72dee18b97ca68f69d2edae, 884bf1598350d133c7906af5fe15cb49de42375e, 0e57da642f86010a113988eaa95ad9fa5bfdb5ba, 97815d91de51a8145c6397504d8f4971a811625b, 280c918f1f5ffdc8dfccd1c9d611c41690b2d783, 2d5513e96f2a34b628bad2c5fd0f06c84c468f63, 4da3ac5672596ccee3b775cd5e3e3624bb4ed540, 8df6d426e7b07e2bd3fb9c7ea3a8ae51a7063bf2, d3bbe36e3c66abfb88d9889aa20af8218a56a2a3, 02db7c32bbf07ac5e1cfb90bdce662178bb85fde, 8c060f14bc3ef22c9d55eb2a76bc8441004f962f, f5c299718fe2adc5a4ca12adbda70799142bfa63, e0b678d109f02686b60310341ec4f29e685a2930, c92a77f66aafbd9bca518f688c70548751f304b3, 199e29cdd71afb2040cab30e9b24fcb068d31734, 1bbbe59cb1c64e1334dbdf5947c0c4c8877db104, 9c9e7ad7b5606526000c3036f108cfd907574f8b
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/267


T-05 | Document and verify scoped verification delivery | atomic-tests: green | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Restored independently reviewed release compatibility. Retrying the complete sequential coverage run from committed sources.
  target_files: scripts/check-scoped-verification.py, scripts/README.md, docs/USAGE.md, docs/PIPELINE.md, .ai/principles/domain.md, .ai/memory/architecture.md, .ai/context/runbook.md, .ai/adr/index.md, .ai/adr/0041-scoped-verification.md, scripts/test-coverage-baseline.json, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/composite-validation.md, workflows/validation-create-fixes.md, scripts/check-context-pack.py, scripts/check-delivery-git.py, scripts/check-lint-instructions.py, scripts/check-run-tests.py, scripts/test-set.json
  blocker: none
  notes: TDD contract. Exact predecessor hosted as open draft pull request 267. The additive coverage refresh will run the as-shipped full sequential suite on a clean committed source head with CPython 3.12.16 and pytest.; Contract RED: DeliveryGuidanceContractTests (three cases, 27 expected assertion failures and zero errors caused by missing documented surfaces). CPython 3.12.16. File SHA-256 971e4377dd74fb711bd152e3c5e08ae7818c3661b23571f19d06a8d467f22886. Class SHA-256 a0e6bf48bfa97e19a9827edc28a90dccf8a554c38a3d011f893fc704c17ce9f8. OUTPUT 9db0659e24bb59f7c7ed6fd58db1ec92 | sha256:3b0f1c0bb9f8f988aa28a93c7ae35525f91e14c62b18caf922e2da22bc9f6b3d | exit:1 | capture:complete.; Documentation GREEN is the exact previously frozen suite at 3206bde with all 3 cases passing. OUTPUT 9d6af89d269632d2daf7e475c0598a2b | sha256:2fbb44a0a0557ecd338ff0a29a05c9f6eeb79bf92a2f52d6cdaeec24c7c921d5 | exit:0 | capture:complete. Accepted ADR 0041 records the design and all four source audit dispositions. Full sequential test evidence will bind the clean committed documentation generation.; First full sequential run at clean 72cf83a7e747c8ac5425af8df707f7e4cf18089c ended exit 1, 21 units passed and 6 failed, report SHA-256 84449e698f9c45a3667ef6a73c162dd13ff3b22a09cd8b7104e8f2159eb6bda6. Default validator passed 902 and all 318 golden cases passed. Remaining failures were limited to context/report anchors, migrated rule inventory and protected stops, the shared state digest, runbook citation, registration order and temporary Git maintenance cleanup. Preserved exact historical lines/scopes and digest, and independently verified 8 delivery report, 91 instruction lint, 128 context packet, 38 current workflow/guidance, 5 runner definition, 1 repository routing, and 9 disposable Git checks. No changes under tests/ beyond the five already recorded fingerprint and seal values. Isolated deployment fixture copied the exact rule to both declared provider skill paths. OUTPUT 9be02d874006d1131fbce3b8ebfdf6b2 | sha256:06be5255bff171fb5efac655232c1f827f6e548abbd9ec20ebaaa25f79e5ff86 | exit:0 | capture:complete.
  branch: docs/scoped-verification
  base_branch: feat/verification-review-gates
  base_commit: 9adf0d568bba435e66aaeccda93e0bbc61950fc5
  commits: c094cabdeed478e9904e3ed5e8629444849c62af, 3206bde23e63b0ffa12343399b673256cb41cb1e, 72cf83a7e747c8ac5425af8df707f7e4cf18089c, 9b1e93d513dcfc103fb6d0159436d2713f810926, c9eb749eb1f41b3665c46a556d367681aa95d290, 97e797ef6d8de2706f2965c8fcb2a6ebc00fd14e
