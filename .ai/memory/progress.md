# progress.md — chronological log of completed work

## Purpose
Append-only log of completed tasks and notable events for agentic_workflows itself,
newest first. Entries before 2026-09-16 are reconstructed from file contents, run logs,
and the audit spec — dates are those recorded in the sources.

## Log

### 2026-12-28 — Integrated specification archive

The owner requested archival after integration through `81eb279e`. The no-overwrite
archive operation moved 021, 022, 023, 027, 043, 044, 045 and 046 and the
[worktree task](../tasks/completed/task-044-parallel-spec-worktrees/state.md).
The [roadmap](../specs/README.md#dependency-order) retains each open gate.
The seven specifications other than 044 had no bound task. Inspection of 044
reported incomplete validation. Two independent reviews of AC-01 through AC-25
and AC-26 through AC-48 found all 48 supported by the tests and prior reports.
The original phase state, 13 descriptions, plan and history are preserved.
Only the current specification pointer changed in the task. The
[archive manifest](../context/2026-12-28-archive-manifest.json) records its observed
hashes. Resolve the three paths against the physical checkout before supplying
the adoption evidence to Finalization. No finalization
receipt, cleanup, deployment or release is claimed.

- Linux at `b8a8c767` passed 64 units with zero coverage violations.
  The seven-job run does not qualify as a reference timing measurement.
- macOS at `3de58829` passed all 57 standalone suites in one run.
  The full validator at `70b0739b` passed 1010 checks with two private hygiene skips.
- [Main checks](https://github.com/AlekseiChirkov/orchestrail/actions/runs/52151130029)
  passed at `81eb279e`. The identical candidate tree at `cbf68be2` passed RC-01
  through RC-07. Private patterns and manual release gates remained outstanding.

- **2026-12-27 — Public readiness integrated.** PR #467 merged at `fb11863b`.
  The merged tree matched `7a26cd43` and offline checks passed on the pull request.
  An isolated Linux ARM64 run at `146b12f9` passed 64 units with zero coverage
  violations. The contract validator passed 1010 checks and skipped two private
  hygiene checks without a local pattern file. The run took 1362 seconds with
  seven jobs. It does not establish the reference host ceiling. Comparison with
  eleven earlier suites at `2d80e02d` found no lost case, lost pass or new
  skip across 1626 outcomes. The later changes to the release environment
  and the archive fixes require separate verification.
  Finalization inspection found incomplete validation for 044 and no bound task
  for the other seven specifications. Keep the records in place. Live rollout,
  reference timing, concurrency qualification and release decisions stay separate.

- **2026-12-27 — Source integration and combined verification.** Worktree isolation
  (#460), runtime qualification (#461), generated references (#462), standalone
  checks (#463), testing methods (#464), parallel execution contracts (#465)
  and the installer (#466) merged into main. Public readiness brings the changes
  together. Fresh and refreshed project deployment checks ran with disposable
  homes. The live installation remains unchanged. No concurrency profile has
  been enabled. See the [roadmap](../specs/README.md#dependency-order).

- **2026-12-25 — Two specifications added, not implemented.** [Codex runtime requalification](../specs/completed/045-codex-runtime-requalification.md)
  lets a run check a new Codex CLI version itself instead of stopping. [Standalone suite
  reliability](../specs/completed/046-standalone-suite-reliability.md) records ten check suites that fail on
  macOS at `4ef1c6ba`, with causes, and 13 check scripts missing from the test-set definition.

- **2026-12-20 — Decomposition coverage passed validation.** All 25 active criteria passed. Mandatory execution control now routes both initial entry points through the same checks while retaining the frozen workflow fingerprints. The complete suite passed 932 checks with two private-pattern skips. All 55 focused tests passed. See the [decision](../adr/0053-decomposition-contract.md).

- **2026-12-20 — Risk-based testing passed validation.** All 17 criteria matched after one fixture repair. The full suite on f17dccd4 passed 920 checks with two private-pattern skips. All 63 focused checks passed. The [isolated comparison](../../docs/analysis/2026-12-20-testing-method-pilot.md) found no additional detection over ordinary review. See the [decision](../adr/0052-task-038-testing-methods.md).

- **2026-12-20 — Provider-aware selection passed validation.** An offline seed, permitted background refresh, explicit inherited routes and recoverable checkpoints now span both harnesses. All 26 criteria matched the specification. Full validation on 94bff795 passed 920 checks, with two skips for absent local private patterns. No required scope outstanding. See [the decision](../adr/0051-task-041-provider-aware-selection.md).

- **2026-12-11 — Legacy workflow retirement passed validation.** Both staged harnesses retain the supported autonomous delivery entry and omit the retired names. The combined validator passed 914 checks. All five affected standalone units passed on the final source. The remaining static test registry failure reproduces on the untouched integration base.

- **2026-12-08 — Scoped verification passed delivery validation.** The reviewed tree at `7a264cf2ae4437f6f3d08b3d98fb45a99aebb636` passed all 27 registered units, including 213 scoped verification and 318 golden cases, with no coverage violations. The scoped review checks enforce current reuse permission, completed and current check evidence, and bounded recovery with exact local and hosted bookkeeping. The task and scope index link to the specification for post-merge closure.

- **2026-12-04 — Quick execution validation and scoped capability evidence.**
  The focused regression first failed because a valid quick task lacked atomic
  progress. After the fix, all 14 cases passed, covering both execution states,
  the inline contract and test evidence, and full tasks with or without an
  explicit tier. A fresh worker reproduced retained context using a private
  marker commitment, and Git created a commit and branch in a disposable
  checkout. The [capability decision](../adr/0039-scoped-capability-evidence.md)
  records the scope and preserves session and target permission checks.

- **2026-11-25 — Harness infrastructure and inventory validated.** Both harnesses
  deploy declared targets with ownership manifests, active-project deferral and
  recoverable transactions. Source instructions carry structured metadata. The
  validator preserves the pinned inventory while recognizing tracked relocations.
  The exact candidate `06236d4e8a6b188fc235481255ab69af7c2c73d4` passed 725 contract checks,
  both standalone suites and an isolated staged byte comparison. Two optional
  private-hygiene checks were skipped. PRs #139–#157 await owner integration.
  The final name table, renames and finalization-journal relocation belong to Phase 2.

- **2026-11-25 — Parallel capability direction reconciled.** The owner selected the
  automatic-parallel program direction for the harness migration. Its undelivered
  preflight retains the sequential capability gate and defers parallel admission and
  fallback to the program. Discovery remains blocked by newly unmapped finalization
  sources; no implementation or completed validation is claimed.

- **2026-11-25 — Specification references reviewed.** Corrected stale numbered references
  and the accepted audit heading without renumbering specifications or report schema fields.
  Former parallel specification references still require semantic reconciliation with the
  current program; see the [reference review](../../docs/analysis/2026-11-25-specification-reference-review.md).

- **2026-11-25 — Specification references and inventory reconciled.** Remaining
  contextual references use the new numbering, while historical report-schema labels
  retain their established wire form. The owner approved the prior source-file deletion;
  the knowledge ledger now pins the renumbering commit. Full contract validation:
  725 passed, 0 failed, 2 skipped; inventory and authoring checks repeated after the
  final contextual-reference edits.

- **2026-11-25 — Specification filenames renumbered.** The owner requested a
  consistent three-digit sequence for active and completed records. The 27 current
  specifications now use prefixes 001–027; the former runtime record `06-1` receives
  its own number. The roadmap records the mapping, the audit lookup and authoring
  convention were updated, and ADR-0026 records the decision and pending inventory
  baseline update. No deployment or integration is implied.

- **2026-11-25 — Parallel specification ownership consolidated.** The owner requested
  one specification for parallel execution. Spec 027 owns that scope; the former spec 23
  was removed with its earlier design retained in Git history. Specs 020 and 22 retain
  their independent decomposition and sequential composite-branch scope. Their previous
  readiness verdicts were withdrawn pending review. Peer citations to the former spec's
  identifiers are historical and require reconciliation with spec 027 before implementation.

- **2026-11-25 — Parallel execution direction recorded.** The owner chose automatic
  safe parallelism across eligible leaves for both execution entry points, Discovery
  designed to expose independent work, and temporary branches followed by sequential
  PR-stack materialization. The program spec and staged ownership map identify unresolved
  Git, capability and recovery contracts; existing specs 020, 22 and 23 carry reconciliation
  notices. Runtime behavior and accepted ADRs have not yet changed.

- **2026-11-24 — Earlier parallel execution draft preserved.** A composite-only
  scheduler and candidate-side conflict resolution were explored and independently
  reviewed. The original draft and provisional decision remain in Git at `40b8b4b`;
  the later owner direction and current specification supersede their scope. Historical
  analysis remains indexed under `docs/analysis/`.

- **2026-11-24 — Offline paired-review procedure validated.** Implemented the manual protocol, pinned packets, independently isolated synthetic review sessions, due/future coverage, bounded dispatch, blinded paired scoring, and integrated rehearsal. Repaired queued cutoff capture after stack review. Twenty-seven focused tests passed and all six phase-one criteria were independently verified. Repository contract suite: 725 passed, zero failed and 2 skipped. Review stack: PRs #132–#137. Historical execution and the standalone service remain deferred.
- **2026-11-06 — All-specification delivery review and branch cleanup.** Reviewed all 23 specification records at main 23bded3 against current source/interfaces, tests and task evidence. Retained seven historically completed foundations with their deferrals; runtime remains partial delivery under owner-directed administrative closure; fifteen other specifications remain planned/backlog with existing foundations distinguished from their missing contracts. Added a per-spec Implementation review and `docs/audits/2026-11-06-specification-delivery-review.md`; corrected stale index counts, active-task/merge claims, archived task source paths and broken local links. Requirements and acceptance identifiers were preserved, including unresolved runtime obligations. Deleted all remaining runtime branch names at the owner's request while retaining detached worktree contents. No model runs, deployment or performance acceptance occurred.
- **2026-11-05 — Enforced git rails delivered for review (spec 007).** `/spec-run --allow-pr` carried spec 007 through Discovery, Execution and Validation as 12 stacked PRs (#64–#75): a Claude Code `PreToolUse` hook for Bash (bash prefilter + single-file stdlib core), owner-approval asks limited to the `default`/`auto` permission modes, a deny-only permissions fragment with installer receipt version 2, the Enforcement column and owner-approval protocol in the git-flow safety rails, and the `/restack` recovery journal. Every subtask was test-first and independently validated; task-level review produced two fix groups (push/pull/shell resolution gaps after five validations, installer hardening). Shell strings are analysed only in the exact `-c` literal form through an allowlist of bash's option grammar, checked against real bash/dash/busybox with generated differential matrices (0 silent protected pushes). Owner decisions: 06 before 08/09; strictly sequential run; delegation of later questions; late shell findings (busybox startup-file options, startup and prompt code) recorded as residuals. Full checks 717/0/2; `--git-rails-only` 2346/0. ADR-0017 accepted (amends ADR-0009 Decisions 5 and 7). Outstanding: merge in stack order; residual risks X1–X20.

- **2026-11-05 — Validator runtime specification reviewed and corrected.** Inspected the current validator, all focused dispatch and acceptance wrappers, fixture isolation, and the static structure of 142 test files. Independent review cycles scored 7.0, 9.3, 9.6 and finally 9.7/10. The revised specification corrects historical workload/count assumptions, warning-fixture coverage claims, NUL/read-error semantics, monotonic timing, exact wrapper output, snapshot barriers and escaped-session cleanup. Fresh `--git-rails-only`: 2,346 tests passed, 288.15 s wall, 194.31 s user, 84.53 s system, exit 0. Full baseline/optimized performance acceptance remains future implementation work; no test/runtime code or installed settings changed. Evidence: `docs/analysis/2026-11-05-validator-runtime-review.md`.

- **2026-11-03 — Validator runtime specified.** A timed full run of `scripts/validate-contracts.sh` at `a6cdaf1` took 1,171 s wall (653 passed, 0 failed, 2 skipped). The contract-version fixture alone took 710 s: it runs the whole validator three times. The public identity scan took 138 s: one `grep` process per scanned line. The 36 tail acceptance suites run sequentially (~202 s). A single-pass identity prototype matched the exact ledger in 3.3 s, and a parallel probe of 13 suites finished in 86 s. Spec 008 records the baseline, the behaviour-preserving rewrites, a bounded concurrent tail, a recursion guard and four open owner decisions. Nothing is implemented.

- **2026-10-26 — Hook logging final review and integration complete.** Seven independent original PR reviews and a separate producer repair review are complete. Three important defects and one advisory regression were fixed with separate regression commits; fresh complete validation passes 594 checks with zero failures and two optional skips. PRs #22–#29 were merged in dependency order with pinned heads and verified complete trees; product delivery is integrated at 8184bfe87a4c696e5c100032ebdf0f5fd8af64ee. History and original branch points are preserved; real settings and historical telemetry remain untouched.

- **2026-10-26 — Hook logging review stack published.** PRs #22–#28 are ready for review in dependency order. All source, specification, accepted decisions and validation evidence are committed; no merge or default-branch update was performed. Integration remains an owner action.

- **2026-10-26 — Hook logging specification reconciled.** All five requirements and ten source acceptance criteria remain fulfilled; zero implemented-differently, not-implemented or implemented-beyond deltas. Completion metadata is recorded without changing requirement intent.

- **2026-10-26 — Hook logging implementation validated.** Explicit identities/receipts, native correlation, owned user settings recovery, coverage-aware fallback and exact offline timing are complete. Six leaves and the tracking-policy prerequisite are independently reviewed; one important shell standards finding was repaired. Final full gate: 591 passed, 0 failed, 2 optional hygiene skips; contract mapping: 32 passes. Existing decision record accepted in place. PRs #22–#28 are published; review promotion follows. No automatic merge or real-home deployment.

- **2026-10-21 — Run-log validation completed.** Producer validation, exact legacy normalization, read-only lint, usable retrospective metrics, structured drift checks and isolated acceptance are reviewed. Four integrated findings were repaired in three fix leaves. Verification: 25 focused checks; full suite 576 passed, 0 failed, 2 configured hygiene skips. Specification reconciled with zero requirement deltas; ADR-0011 accepted. PRs #13–#20 remain stacked for owner review and integration.

- **2026-10-20 — Local hygiene configuration and merge authorization.** The tracked pattern file remains deleted; exact scans now read maintainer-local patterns, and the full suite reports two explicit skips when they are unavailable. Validation: 551 checks passed with local patterns; 549 passed and 2 skipped without them. The owner authorized merging the reviewed changes while preserving existing history.

- **2026-10-20 — Source-of-truth release stack.** Versioned contracts, portable runtime
  paths, public package materials, identity checks, and validation metadata are complete.
  The reviewed stack is published without rewriting existing history; license wording and
  the release tag remain owner-deferred. The reconciled spec records three implemented-
  differently and two not-implemented deltas; the full validator passes 551 checks.

- **2026-10-19 — Public-hygiene delivery completed.** The owner authorized merging PRs #2, #3, and #4 in dependency order. Review corrections preserve source overrides in suggested child setup commands and make readability fixtures deterministic for root. Validation passes 542 checks as the normal user and UID 0. Task records moved to `tasks/completed/task-001-sensitive-data-scrub/`; the source specification moved to `specs/completed/001-sensitive-data-scrub.md`. Its exact scanner exception moved with it; the former path is scanned. Existing history is retained. Optional fixture isolation remains a separate followup.

- **2026-10-19 — Public hygiene and local-only delivery.** Three reviewed local branches remove private references and add an indexed literal-token guard. All 44 baseline knowledge files are preserved; all 45 current files are included. Validation: 542 checks pass, 23 contract requirements pass, manual sweep 152 files with zero matches/errors. Five source differences reconciled (four implemented differently, one additional inclusion requirement); ADR-0010 accepted. Existing history remains unchanged and remote publication is withheld. One optional fixture-isolation improvement is deferred.

- **2026-09-17 — Scrub moved ahead of everything.** The owner required sensitive data to
  be removed before any work starts. `specs/completed/001-sensitive-data-scrub.md` added as the first
  task: client and employer project names, internal source-file references from client
  code, PR and workflow-run identifiers, host name, and `$HOME` paths, plus a
  forbidden-token check group in `validate-contracts.sh` and a `scrub-denylist.txt`.
  ADR-0009 Decision 1 amended; spec 002 now depends on 00; spec 023's scrubbing criterion
  reduced to re-verification.
- **2026-09-17 — Roadmap decisions.** Three rounds of owner questions over specs 002–07, 09–11, 19, 21 and 23
  (76 + 28 + 12) answered in full. ADR-0009 records the decisions: public name
  Orchestrail with SemVer from `0.9.0`; Windsurf/Devin dropped in favour of a
  `harness/<name>/` abstraction with declared capabilities; full `<kind>-<subject>` rule
  naming and command renames inside spec 011, audit split out as 08; composites get one
  branch + one PR with parallelism only among their children; telemetry instead of
  budgets; state tool deferred to backlog; profiles replace the Python-centric core;
  execution order fixed. Specs 002–07, 09–11, 19, 21 and 23 amended (05 and 23 renamed, 08 added, 07 marked
  backlog); ADR-0008 accepted; ADR-0004/0005 annotated; question files deleted.

- **2026-09-16 — Repository layout for open source.** Owner decisions: `.ai/` is committed
  in full (ADR-0007 accepted); all documents about the system moved from the root into
  `docs/` (`USAGE.md`, `SPEC-RUN-QUICKSTART.md`, `audits/`, `analysis/`); the document
  placement rule added to `principles/coding.md`, `.ai/README.md`, and `CLAUDE.md`;
  `validate-contracts.sh` retargeted to `docs/USAGE.md`. The former root `specs/`
  directory (one audit fix spec) is gone — it lives in `docs/audits/`.
- **2026-09-16 — Comparative analysis and knowledge base.** Full analysis of the system
  against BMAD, Spec Kit, Kiro, OpenSpec, Superpowers, Agent OS, Conductor and native
  Claude Code features (`docs/analysis/2026-09-16-comparative-analysis.ru.md`, `docs/analysis/2026-09-16-comparative-analysis-tldr.ru.md`). Findings from the run log:
  spec-run wall-clock 21–26 h, one subtask 15 h, `pd-select-model` 3 h, one implementer
  killed by spend limit, one run logged retroactively (12 steps at 0 s), vocabulary
  violations in 4 of 10 logs. Created `.ai/` for the repository, 8 ADRs reconstructing the
  decisions embedded in the rules, and 11 improvement specs (`specs/README.md`).
- **2026-09-09 — bugfix runs 8a1ffd0d, 0ac36f8f (a consumer repository).** Quick-tier defect path
  used for a CI image-tag race and a documentation consistency fix; 10 and 9.5 min; the
  `--no-repro` path exercised for documentation-only work.
- **2026-09-01 … 09-02 — bugfix runs bd24a6df, a16e6622, 7d3ca8fa, 3da5d689 (consumer repositories).** First production use of `/bugfix`: smoke-level RED tests
  against CI workflows and Terraform; 3–21 min each; `resolve` is consistently the slowest
  step.
- **2026-08-31 — spec-run 4029e93a → 4305eda1 (a consumer repository).** Batch gate stopped the
  first run: a user instruction (`same-branch`) conflicted with three gated rollout phases.
  The second run resumed with an adoption-only scope, delivered a pull request, deferred two
  subtasks behind live evidence gates. All step lines were written at run-end with
  duration 0 — evidence that prompt-driven logging is not real-time.
- **2026-08-31 — spec-run 41b4496e (a consumer repository).** 10 subtasks, 21.7 h. T-01 went
  blocked → NEEDS WORK → PASS; T-02's implementer was terminated by a spend limit and the
  scratch implementation reverted; T-10 took 10 h. Non-vocabulary outcomes (`implemented`,
  `restarted`, `needs-work`) appear in the log.
- **2026-08-27 — spec-run b905a8a5 (a consumer repository).** First full orchestrated run:
  9 subtasks, all PASS, PRs promoted, `--allow-pr`. 26 h wall-clock; `pd-select-model`
  alone 3 h; T-06 15.4 h. Model selection ran between two batch-gate lines.
- **2026-08-26 — Audit prompt and orchestration hardening.** `docs/audits/AUDIT-PROMPT.md` written for
  an independent audit of `/spec-run`; `orchestration.md`, `git-flow.md`, `run-log.md`,
  `spec-run.md`, `restack.md`, `retro.md`, `log-step.sh`, `validate-task.sh` in their
  current form; `sync.sh` gained `--from`.
- **2026-08 (undated) — Orchestrated mode.** `/spec-run` with Arbiter/Implementer/Validator
  roles, class A/B escalation, Discovery batch gate, stacked branches, two-commit TDD
  evidence, `/restack`, run log and `/retro`; `pd-select-model` bulk mode writes the
  `Model` column.
- **2026-07-22 — Incident: out-of-pipeline macro fix.** Four behaviour changes to a
  shipped forex/macro pipeline were made ad hoc with no contract, no `pv-contract`, no ADR.
  Together with the earlier subscription repair case (23 `fix-NN` directories for
  single-file changes) this motivated the quick tier (`rules/quick-flow.md`) and later
  `/bugfix`.
- **2026-07-21 — Independent logic audit.** 20 findings (4 blocker, 9 major, 7 minor):
  `/pd-archive` unreachable, composite progress blocks never created, phase rule files not
  deployed to Claude Code/Codex, composite validation triggered twice, execution ↔
  validation deadlock, inconsistent `--batch`, corrupt ADR index schema, and more. All
  re-verified and fixed per `docs/audits/2026-07-21-logic-audit-fixes.md`; three new check groups added to
  `validate-contracts.sh`.
- **Before 2026-07 — Foundation.** Three-phase pipeline with per-T-XX atomic cycles,
  state on disk, Guard sections, multi-repo umbrella `.ai/`, deployment to Windsurf +
  Claude Code + Codex via `sync.sh`, Python/FastAPI/GCP principles, TDD contract with
  `pinned` characterization mode.

- **2026-10-28 — Workflow clarity and instruction-size maintenance.** Reviewed all 42 workflow files, corrected scope/resume/ownership/test/finalization contradictions, and completed a separate reduction pass: 58,093 to 40,425 words (30.4% fewer). Reconciled eighteen active/backlog specs and the index while preserving four completed records and prior telemetry changes. Offline workflow/reference checks and five hook-workflow fixtures pass; full acceptance: 589 passed, one pre-existing unstaged archive condition, two optional hygiene skips. The unchanged strict archive scan passed with only the eleven byte-identical archive moves staged in a disposable index; the real index hash stayed unchanged. Details: `docs/audits/2026-10-28-workflow-clarity-and-size.md`; decisions recorded in the index. No deployed or model-usage savings are claimed.

- **2026-10-28 — Cached catalog delivery and reconciliation.** Optional local catalog, independent conservative selection, compatible plan resolution and installed guidance are independently reviewed; final commit 41b627c passes 594 required checks with 0 failures and 2 optional hygiene skips; 87 focused model tests pass. One validation wording repair is reviewed; one optional example-predicate enhancement is deferred. Spec 005 reconciled with 1 dependency-sequencing delta, 0 unmet requirements, 0 expanded requirements. No live model or savings measurement is claimed.

- **2026-10-28 — Independent catalog review and integration.** Fresh lead plus two bounded reviewers passed all six PRs without required repairs. New full clean-checkout regression exited0:594 passed,0 failed,2 optional private-hygiene skips;20 bounded probes and five original RED checkpoints independently confirmed. PRs #31–#36 merged sequentially with expected heads and merge commits. Independent post-integration audit verifies exact merge parents, ancestry and final tree equality to tested41b627c. Local main and origin/main are 111455ac171c7356d083e00d4d307a7285ed2e35; all17 unrelated owner specification edits are preserved. No direct main push, force push, branch deletion or deployment.

- 2026-10-30: Reconciled the cost and duration telemetry specification with three implemented interface and trust-boundary changes; validation passed on the review stack.

- **2026-10-30 — Usage telemetry final validation.** All 27 PRs received isolated reviews; all 18 repairs and both composites are reviewed. Independent rechecks caught and corrected quarantine, supersession, pricing-input and buffered-output failures. Full combined source checks at 524367a446c2456ac2c81ddfa143cd2da47bd51e: 619 passed, 0 failed, 2 optional hygiene skips. Complete knowledge and protected historical audit fields are retained. Details: `docs/audits/2026-10-30-usage-telemetry-review.md`.

- **2026-11-03 — Git-rails specification revision.** Rewrote `.ai/specs/007-harness-git-rails.md` in English as an implementation-ready contract: explicit threat model (agent mistakes, not evasion), a four-outcome decision model (`not_applicable`/`allow`/`deny`/`ask`), a closed supported shell grammar, a numbered rule matrix with reason codes, push-target and protected-ref resolution, three exact commit-message patterns, a minimum `/restack` journal schema as the only exception evidence, numeric limits, a harness mapping to be confirmed against the pinned Claude Code version, installer/receipt changes, table-driven acceptance criteria and a residual-risk register. Owner decisions: Bash entrypoint with a Python 3.11 standard-library core; no in-band bypass, owner-authorizable operations use the harness ask decision with an explanation, falling back to deny plus a chat request; `.ai/` staging follows `git check-ignore` with no cache (amends ADR-0009 Decision 5 at implementation); `git add` accepts literal file paths only. The child-branch deletion exception stays with spec 23 behind an extension point. Not implemented or installed.

- **2026-11-05 — Enforced git rails delivered and archived.** A fresh read-only re-check of all 12 subtasks, one independent validator per subtask on its own branch, confirmed every verdict as DONE with no critical or important findings; new optional observations (commit `-p`, dashed `git-<name>` programs, the closed-list wording of the pushed-branch rewrite row, the dry-run qualifier, the refused-install lock file and the runtime pin 2.1.317 against an installed 2.1.318) stay unrecorded backlog candidates. Parallel full suites were not usable as evidence under load (log-step timeouts, low-memory kills); one full run on an idle machine at the stack tip gave 717 passed, 0 failed, 2 optional skips. The owner authorized merging: the token could not mark the drafts ready, so the 12 branches were merged locally into main in stack order as merge commits and pushed (main tree identical to the tested tip); #64 is recorded as merged and #65–#75 were closed with their merge commit noted. Task and specification moved to the completed archives.

- **2026-11-13 — Specification review loop.** `/spec-draft` Step 6 now runs a bounded review between the author and one persistent read-only Devil's Advocate critic that never sees the conversation: at most 10 rounds, a 10-criterion 100-point rubric, an 80/94 score cap for open critical/major findings, minor findings capped at 5 points and never starting a round, early stop on stagnation, cited rejections and disputes routed to the human or open questions. Readiness check 14 and the report carry the review result; the full round log stays out of the spec. The owner asked for one fast focused test: `scripts/check-spec-draft.sh` failed with 15 named failures before the change, passes in about 30 ms after it and rejects three mutations. It runs standalone because the validator check inventory is frozen. ADR-0019.

- **2026-11-13 — Contract suite repair.** Six full-suite failures had three causes, all reproduced on the clean parent. (1) The identity ledger named an audit file the owner deleted and line numbers shifted by later spec edits; per-file token totals were verified unchanged before the row was removed and 14 rows re-lined. (2) The guard scan takes 7.6–9.3 s against a 5 s regression timeout, and the wrappers around it 23 s against 15 s; watchdogs were raised to 30/90/180 s and the guard manifest re-pinned (133 inventory fields, 3 contexts, manifest digest) under the fixture procedure. ADR-0020. (3) A mise `python3` shim without a configured version cannot start in isolated-PATH fixtures; per owner decision runs use `MISE_PYTHON_VERSION=3.12.16` instead of changing tests or global machine settings.

- **2026-11-13 — State tool specification refinement.** `/spec-draft` (interactive) rewrote `.ai/specs/completed/009-state-tool.md` from Russian into the English spec-draft structure, with the original text translated under `## Source`. Owner decisions: backlog with an implementation-ready design (REQ-14/AC-12 withdrawn into constraint C-1); `fcntl.flock` per-task lock with no stale takeover, ten minutes only reported as a possible hang (amends ADR-0009 Decision 5); durable receipts in an additive in-block `state_receipts:` field capped at 20; checks limited to canonical invariants and lifecycle rules; `scripts/state-tool.py` on Python 3.11+ (amends the ADR-0009 `bin/` path); tool only, no workflow wiring. The section grammar was checked against all 98 completed block headers with no malformed line. Old-repository URLs replaced by relative paths at the pinned commit, and the two identity-ledger rows for the file removed. Devil's Advocate review: 4 rounds, 75 → 93 → 94 → 100/100, 29 findings resolved, none rejected; verdict READY FOR DEVELOPMENT as a design. A superseding ADR for the lock and path amendments is due when the work is scheduled.

- **2026-11-13 — State tool scheduled.** The owner scheduled spec 009 and waived the corruption-evidence precondition: `scripts/validate-task.sh` exits 0 on all eight completed tasks, so no corruption is on record. ADR-0021 supersedes the state-tool paragraph of ADR-0009 Decision 5 (schedule, `fcntl.flock` without stale takeover, `scripts/state-tool.py`) and adds ignore rules for the lock and temporary files to the scope (REQ-26, AC-23), which closes Q-01. The scheduling amendment to the spec was owner-directed and not re-reviewed by the critic. Roadmap and state updated; deployed skills match the canonical sources; next step is `/spec-run .ai/specs/completed/009-state-tool.md`.

- **2026-11-13 — State tool specification re-reviewed.** A fresh read-only critic reviewed the amended spec 009 in autonomous mode: 80/100 in round 1 (one critical, six major, six minor findings), 98/100 in round 2 with no critical or major finding open; the two remaining minor findings were fixed afterwards. Resolved as assumptions A-24–A-29: refused writes leave `state.md` unchanged but may create or rewrite the lock file; block and child ids are validated; repeated inputs are defined; output keys without a value are `null` and `changed_fields` has a fixed order; read commands refuse unsafe paths; `scripts/sync.sh` stays unchanged for existing consumers. The spec now names the validator fixture that pins the digest of `scripts/setup-new-project.sh`. `ORCHESTRAIL_HOME` was added to the user-level harness settings so run logging resolves the helper; this repository is not in the project registry, so native hook timing stays inactive here.

- **2026-11-14 — Roadmap specifications 010–19, 21 and 23 refined.** Each of the fourteen remaining roadmap specifications (11, 10, 19, 21, 23, 09, 08, 12–18) was rewritten in English with stable requirement, acceptance-criterion, assumption and question ids, then reviewed in a bounded loop by a separate read-only critic (scores 97–100/100 after 3–5 rounds; 23 passed review and is ready with reservations after the owner decisions). Two reconciliation passes aligned every peer contract, and a final independent review checked all specs together: about 118 unique findings, about 95 fixed (contradictions between specs, stale code citations, line-number citations of other specs replaced by ids, terminology unified). Key decisions recorded in the specs: new checks are standalone scripts or sync gates because the validator inventory is frozen; spec 011 owns the validator amendment mechanism; all helpers are optional with today's behaviour as the fallback and one shared disable-switch rule; no saving is claimed anywhere. Owner decisions were then answered and recorded in the specs: parallelism only within one composite (23), licence holder supplied at the release gate, Russian originals kept only in history, and an offline CI workflow (21), the always-on word-limit reading (09), and the stricter handling of failing checks (15). One new question remains: whether CI runs the full validator or a subset. The work is uncommitted on branch `docs/spec-refinement` in a separate worktree so the state-tool implementation was not disturbed. The identity ledger rows for specs 012, 19, 21 and 23 were removed because the refined specs no longer contain the pinned tokens.

- **2026-11-16 — State tool delivered.** `/spec-run` carried spec 009 from Discovery to validated, stacked pull requests #80–#92: the optional standard-library helper `scripts/state-tool.py` (six commands, per-task advisory lock, expected revision, line-preserving writes, idempotent receipts, interruption recovery), the additive `state_receipts:` field with its validator checks, the acceptance suite (232 tests) registered once through an exact extension of the frozen validator inventory, ignore rules and the manual section. Owner decisions during the run: register the suite once and late; specification labels are planning identifiers; guard cases in test-first sets are acceptable when named and shown non-vacuous; `set` refuses a field whose value continues. Five subtasks and no fix needed one correction after independent validation. Task-level validation found one critical failure — the identity ledger pinned a manual line that the last change moved, which only the complete validator sees — and two important defects; all three were fixed on the stack. Lesson recorded: a change that moves lines in a ledger-pinned file refreshes the ledger in the same change, and the complete validator (about 10 minutes here) is worth running before the stack tip, not only at task validation. Complete validator on the tested tip `fc63efb`: 721 passed, 0 failed, 2 skipped. Spec 009 reconciled (two approved additions). Improvement proposals from the reviews are pending with the owner; no workflow is wired to the tool.

- **2026-11-16 — State tool proposals decided and follow-up changes delivered.** On the owner's request every pending improvement proposal and deferred finding of the state tool was decided, with the rulings delegated to four independent analysts (parser and reads; write rules; lock and signals; validators, setup script and documents), each item verified against the code at the stack tip first: 78 applied, 19 rejected, 11 already delivered. Five follow-up changes on stacked branches delivered the applied ones: guard cases for delivered but unpinned behaviour; one rule for in-block fences and file shape; write-rule refusals and message hygiene; the lock owner report and termination signals; setup ignore lines, contract checks and manual corrections. Key rulings: a fence opened inside a block, with the blank lines before it, is opaque block content, and one that is never closed makes its block malformed; a blank line is an empty line; NUL bytes in a task state file are refused; `add-file` refuses a `target_files` value that continues; whitespace-only notes, names and paths are refused; a tests-status change may not break a completed leaf, which narrows an accepted gap; a state file the caller cannot write is not replaced; the lock owner is reported only when the whole lock file is one reportable JSON object, and a start time in the future gives no age; a signal that ends the process is treated as a kill, with no handler and no output; project setup compares whole ignore lines and keeps a tracked knowledge base tracked. No exit code, error code or warning code was added and no existing test was weakened. Acceptance suite 232 → 347 tests. Spec 009 reconciled a second time (REQ-28, AC-25–AC-29); ADR-0022 gained Decisions 6–10; the identity-ledger rule is now a coding principle. The follow-up series awaits review; no workflow is wired to the tool.
- **2026-11-16 — Review follow-ups of the state tool fixed.** The optional findings left by the independent reviews of the follow-up series were fixed in one more stacked change: silent start-up interrupts (main program only), one-line diagnostics, ignore-file termination in both setup scripts with whole-line comparison in the umbrella setup, two corrected manual sentences. The first review returned the change for rework (an interrupt during an in-process load ended the loading program); the rework passed. A safety classifier stopped a sub-agent from rewording two reviewed source-guard records; the owner approved the rewording and the orchestrator applied it. Suite 347 → 357 tests; complete validator 721 passed, 0 failed, 2 skipped.

- **2026-11-16 — Specifications 023 and 23 split.** At the owner's request the two specs that failed readiness check 13 (feature size) were split along the boundaries they had recorded: 21 → `022-public-installer-and-profiles.md` (Part A) and `023-open-source-readiness.md` (Part B); 23 → `024-composite-branch-model.md` (stage 23A, effective limit 1) and `23-composite-branch-model-and-parallel-children.md` (stage 23B). The original paths keep the second halves because the identity-ledger knowledge check (`scripts/validate-contracts.sh:4842-4854`, baseline `0c7e46f`) requires every baseline `.ai` path to exist. Identifiers were kept and each is defined in one file; clauses of 23 that applied only above an effective limit of 1 became REQ-57–REQ-63 and AC-39–AC-46 of spec 23. Each half then ran `/spec-draft --auto-mode` with its own read-only critic: 20 56 → 92 → 99, 21 68 → 90 → 94 → 99, 22 53 → 73 → 80 → 88 → 99, 23 59 → 87 → 98; all four READY FOR DEVELOPMENT. New contracts added during review include the installer pause test seam and recovery step object (20), the validator-green rule for the dry-run rule file (023 REQ-86), the composite journal field table with `pending_commits`, reconcile root actions and four record-commit points for tracked task records (22), and the reconcile delta, spawn-refusal capacity and superseded-attempt disposal for parallel runs (23). Peer specs 013, 10, 19, 09, 12, 13, 15 and 17 now cite 20/22 for moved identifiers; spec 011 REQ-69 accepts `spec-20`/`spec-22` values; the roadmap lists 20 and 22 as their own rows.
- **2026-11-16 — State tool merged and archived.** By owner instruction the state tool stack (pull requests #80–#98) was merged into main in order; main's refined roadmap specifications were first merged into the stack tip, with conflicts only in this log, the state index and the roadmap table, resolved by keeping both sides. Spec 009 and its task moved to the completed archives and every cross-reference was repointed. The stack branches were deleted after the merge. Four locked experimental worktrees under `/tmp` that do not belong to this work were left untouched by owner decision. Owner action still open: run `scripts/sync.sh` to deploy the changed rule text.
- **2026-11-16 — Open specifications renumbered in execution order.** Discovery of the context-tiering specification stopped before creating a task because its two prerequisites were not delivered; the owner asked for the numbers to follow the delivery order instead. The sixteen open specifications took the numbers 08–23 (table in `.ai/specs/README.md → ## Renumbering — 2026-11-16`), files were renamed and 4,201 references under `.ai/` and `docs/` were rewritten, historical records included (ADR-0023). A classifier accepted references by form, about 700 ambiguous ones were decided by reading them, and numeric ranges were reworded as the equivalent sets. Checks: 3,091 references of the forms `spec N`, `N REQ-k`, `N's` and `N-<slug>.md` resolve to the same specification file before and after; no `N <id>` reference names a missing identifier; the complete validator on the uncommitted tree gave 720 passed, 1 failed, 2 skipped, the one failure being the identity-ledger knowledge check, which still reads the old baseline. The ledger file then received a dedicated baseline line naming the renaming commit; the complete validator result on the committed tree follows in the next entry.
- **2026-11-16 — Renumbering validated.** With the ledger baseline line naming the renaming commit `0d96b07`, the complete validator on the committed tree (`e07a3df`) gave 721 passed, 0 failed, 2 skipped. This entry was added after that run and changes no checked content. The branch reaches main through a merge commit so that the baseline commit stays reachable.
- **2026-11-16 — Discovery of the rules and workflows audit.** After the renumbering, Discovery ran on `.ai/specs/010-rules-workflows-audit.md` in autonomous mode on branch `docs/discover-rules-workflows-audit`: full flow, ten sequential leaves (six for the tool and its suite, three for extraction, reading and synthesis, one for index, knowledge and the review line), models selected with verified confidence, design decision for one tool file in layers of pure functions, no decision record triggered. Line citations in the specification that had drifted are recorded as assumptions in the task state. Execution was not started.
- **2026-11-17 — Multi-repository spec-run.** At the owner's request `/spec-run` gained a multi-repository mode for a project whose root holds the shared knowledge base but is not a git repository (the motivating case: one dashboard specification over `backend/` and `frontend/`, both on `dev`). The owner chose explicit `--repo <directory>=<base-branch>` flags, a tested read-only helper, a local branch with test-first commits, and deployment by sync after green validation. Delivered: `scripts/repo-set.py` (`mode`, per-repository `preflight`, plan `route`, checkpoint `reconcile`; read-only, `gh auth status` only with `--allow-pr`); `scripts/check-repo-set.py` (38 tests against disposable repositories plus the instruction contract; red before each change); `git-flow → ## Multi-repository runs`; the `## Repositories` section and leaf `repo:` field (additive, protected); routing rules in `/phase-discovery`, `/pd-decompose`, `/pv-classify-fixes`, `/pv-create-fixes`; `/restack --repo`; an umbrella runbook fallback for atomic workers; docs and ADR-0024. The subtask template and umbrella README `working_dir:` examples were one level short and were corrected. A read-only run against the real InvestAI layout passed preflight in both repositories with refs, HEAD and index unchanged, and a rehearsal on disposable clones built two independent stacks, resumed after an interruption and stopped on an unexpected tip.
- **2026-11-17 — Multi-repository spec-run validated.** The first full validator run on the implementation reported two failures: two reviewed nested-call records of the model workflow checks pin `workflows/spec-run.md` and `rules/workflow-reference.md` by digest. Their executed guidance and catalog fragments were confirmed byte-identical to main, and only those dependency digests and the manifest digest were refreshed by the fixture procedure; the guard, regression, external-source and oracle suites passed. The complete validator on `5cd7666` gave 721 passed, 0 failed, 2 skipped (no local hygiene pattern file). This entry was added after that run and changes no checked content.
- **2026-11-17 — Rules and workflows audit: execution paused.** `/spec-run` of task 08 with `--allow-pr`. The owner chose to stack the run on the unmerged multi-repository branch (pushed as draft #104) so the audit covers the current rules and workflows. Four leaves are reviewed and in draft PRs: the deterministic inventory (#105), reference edges (#106), the candidate lists (#107) and the assessment verifier (#108). The fifth leaf, verification of the migration map, amendments and statement coverage, is implemented test-first (178 tests pass) on a local branch; its independent validation was stopped by the owner before a verdict. Owner decision during execution: home-directory prefixes in text copied from audited files are written as `~/` (the spec's verbatim-copy rule conflicted with its output-hygiene rule because two audited files hold an absolute tool path); DM-6 is to be amended by spec-sync, and the audit is to record a finding for the two files. The assessment verifier needed three review rounds, all for crash paths on unusual input (unbounded recursion, uncaught parse errors, unescaped output); all output now passes one escaping boundary. Improvement proposals from each review are recorded in the task state and none is applied. Resume with `/spec-run .ai/tasks/todo/task-08-rules-workflows-audit --allow-pr`.
- **2026-11-18 — Rules and workflows audit executed.** `/spec-run` of task 08 resumed and finished its ten leaves on the stack based on the multi-repository branch (draft #104). Delivered: the read-only standard-library tool `scripts/audit-instructions.py` (`extract`, `verify`, `render`) and its standalone suite `scripts/check-audit-instructions.py`, both outside the validator inventory; the inventory, assessment and [report](../../docs/audits/2026-11-17-rules-workflows-audit.md) extracted at `8d7e484` on a clean tree. Results: 72 findings (major 15, minor 57, 71 open and 1 historical-fixed), 9 of which block the naming migration (spec 011) because an amendment cites them; a migration map of 61 entries with no deviation; 18 duplicate groups; REQ-21 statement coverage `not-covered`, so the default `protocol-discovery-conduct` stands; 7 proposed amendments to spec 011 in two sets (references AMD-08-01, 02, 05; bootstrap size AMD-08-03, 04, 06, 07), none requiring an ADR. Owner decision recorded rather than guessed: AUD-08-065, nine findings with owner 11 outside the proposal types have no intake in spec 013. The synthesis leaf passed independent validation on its third round at `0add2fa`; the report carries `Reviewed: Validator 2026-11-18 pass 0add2fad3323fc427546b94d62f07e0951d013a5` and `Accepted: pending`. No audited file and no specification was changed.
- **2026-11-18 — Rules and workflows audit validated.** Task-level validation of task 08 on the stack tip, run in a separate git worktree because the primary checkout was in use on `main`. Contract check 16 of 17: the absolute-path Off-limits line failed as written (system paths copied verbatim, placeholder fixture paths); the owner chose to narrow REQ-25 to machine-specific home paths with no code or output change. Code review: 7 findings; approved and fixed: git reads could lazily fetch from a promisor remote or run attribute-selected filters (fix branch `fix/audit-git-read-isolation`, PR #115, two review rounds: wrong git version, a SHA-256 regression and an overclaiming docstring corrected; 228 tests); contradictory task records corrected; four optional findings deferred. `/spec-sync` applied four approved divergences (DM-6 home rewrite, REQ-25 narrowing, REQ-03 file-name clarification, AC-02 base annotation), recorded decisions D-01–D-03 and flagged unapproved behaviour beyond the spec as Q-03/Q-04 with the remaining proposals in Q-05. The spec's done marker waits for archival because the identity ledger pins its line 23. Final checks at the stack tip `7974dcf`: complete validator 721 passed, 0 failed, 2 skipped; audit suite 228 tests OK; `verify` silent. Pull requests #105–#115 promoted to ready. The stack base #104 was already merged into main by the owner, so #105 needs retargeting or `/restack` before the stack is merged; owner acceptance of the report and archival remain.
- **2026-11-18 — Rules and workflows audit: review follow-ups fixed.** At the owner's request ("fix all findings") the four optional review findings deferred at validation were reopened. Finding 6 was already closed by `/spec-sync`; findings 4, 5 and 7 became fix-task T-12 on `fix/audit-blockers-and-evidence-checks` (PR #116): `verify` checks the blockers section in both directions (`blocker-extra`, the `None.` rule as `report-layout`) and resolves well-formed evidence against the inventory's paths and line counts (`evidence-unresolved`); the runbook limits the silent `verify` to the delivery commit. Three earlier test cases were amended because the stricter rules made them wrong (recorded in the T-12 block). The first independent review found a traceback on an over-long line number and a finding id passing as evidence; both were fixed test-first and the re-validation passed. Spec 010 re-synced (D-04). Final checks at `2769bb4`: validator 721/0/2, suite 237 OK, `verify` silent. PRs #105–#116 ready; #105 still needs retargeting because its base #104 is merged.

## 2026-11-17 — Post-merge closure implementation started

Owner approved the complete finalization plan with mandatory cleanup and only --dry-run. An isolated worktree starts from multi-repository support 488edb11b37c3028b720d7de06cfe64cf7fe30c1; paused audit work is excluded. The new development task is not itself merged, deployed or archived.

## 2026-11-18 — Post-merge closure implementation validated

Delivered `/phase-finalize <task-directory|spec-path> [--dry-run]`, mandatory proven cleanup, immutable recovery and revision-checked journal, safe checkout/lease-scoped hooks, typed knowledge reconciliation and lossless resumable archival. Separate leaf/contract/safety reviewers and an independent two-repository forward scenario passed. Clean source 9e5b062a22cf919d39d86f1e7c38d62ac9d4fd23 completed the supported staged sync: full validator 725 passed, 0 failed, 2 optional private-pattern skips; fresh 77 core, 23 safety and 56 workflow cases passed; 188 provider artifacts generated only in /tmp. Earlier failed/stopped runs, fixture corrections, runtime and evidence limits remain in task state. An unrelated canonical validator overlapped externally; no exclusive-performance result is claimed. Accepted ADR-0025 reused and requirements unchanged. Local implementation is not published, merged, installed, deployed or itself archived/finalized; its dependency on 488edb11b37c3028b720d7de06cfe64cf7fe30c1 remains. Other roadmap work stays unfinished.

## 2026-11-18 — Owner-authorized integration into main

Merged the verified multi-repository dependency and all three task-closure implementation branches in order using ordinary merge commits f330eb4, fa24923, 3730119 and 75168ca. The final integration tree exactly matches the validated 8e57267 delivery; all original commits and branch points remain reachable. Fresh repository-set/core/safety/workflow checks passed 38/77/23/56 (194 total). Prior full validator 725/0/2 remains dated earlier evidence, not a new full-suite execution. Refreshed current integration/authorization records; ordinary origin/main publication is owner-authorized and verified separately after push. The audit branch and its local commit remain unchanged, task refs/worktrees are retained, and no live consumer installation, task archival or deployment is claimed. Exact tips and test-log digest are in task state.

## 2026-11-18 — Rules and workflows audit: proposals applied, report accepted

By owner instruction the audit stack (#105–#116) was merged into main: main was first merged into the stack tip (conflicts only in knowledge records, complete validator 725/0/2), then `merge-async` merged one PR per call top-down because the first call did not cascade. The owner then ordered all retained improvement proposals applied, spec 013 to take in every owner-11 finding, and accepted the report. Follow-ups T-13–T-19 ran test-first with independent validation, partly in parallel worktrees by owner instruction: extraction edge cases (#117), git metadata reads, `unknown` roots and a git version matrix in containers (#120; boundary versions 2.30.6, 2.30.7, 2.40.1, 2.41.0 run, others left by owner decision), verify input and amendment rules (#121), output escaping, unwritable output and render fixes (#122), corrected outputs with a re-extracted inventory (one false adapter edge removed), a fresh review and the acceptance line plus the amendments applied to spec 011 (#123), the spec 010 reconciliation D-05 (#124), a fix for a shadowed separator pattern the reconciliation found (#125), and a state-tool warning when the memory overstates a task's reviewed work (#119, with the validator-runtime pins refreshed by the fixture procedure). Spec 013 intake: #118. During a pause the session scratchpad was wiped and an uncommitted GREEN was redone; branches are now pushed after every commit. Integration tree (stack + #118 + #119) complete validator 725/0/2; audit suite 296 OK. Open for the owner: merging #117–#125 in order and #118, #119; spec 010 Q-06 (b) and (c); archival.

## 2026-11-19 — Audit follow-ups merged; archival deferred

By owner instruction #118, #119 and the follow-up stack #125 … #117 were merged into main top-down with one asynchronous merge per pull request (main dc665bc). The owner decided the two open reconciliation conflicts (spec 010 D-06: the corrected inventory keeps `method_version` `08-extract-1` as a recorded exception; REQ-11 lists the git version matrix files). A `/phase-finalize --dry-run` inspection of task 08 then led to record alignment: contract-check rows now quote the recorded criteria exactly, issue decisions are numbered, fix-task leaves use full identifiers (T-18's directory renamed to `-fix-`), `base_branch: main` and a final verification line are recorded. The next blocker is that every leaf's `commits:` field must hold full SHAs. The owner deferred archival; the task stays under `todo/` with Validation complete.

## 2026-11-19 — Rules and workflows audit closed

`/phase-finalize` closed task 08 after its delivery and follow-ups were merged into main (4884aaa). Cleanup removed the 19 stack branches on origin and locally with one exact-lease command each, after a verified recovery pack of their original tips; every command is recorded in the local finalization journal. The complete validator ran fresh on the integration checkout: the first run failed one check because the untracked local journal holds the repository name, so the journal directory was excluded locally (`.git/info/exclude`), and the rerun passed 725/0/2. Follow-up: ignore `.ai/context/finalization/` in the project's `.gitignore`. Knowledge reconciled: the roadmap row of 08 is Done and the task moved to Done in the state index.

## 2026-11-19 — Finalization archive: inline code links

Defect found while archiving task 08: the archive's Markdown link relocation skipped fenced blocks but not inline code, so an example such as `[/home/x](/home/x/y)` in a task record refused archival with `unsafe-path`. Cause: `relocated_document` applied the link patterns to whole lines. Fix: code spans are masked and links are found on the masked line and relocated on the original, retrying from the next bracket when a masked match crosses code. The quick-path gate failed condition 3 (shipped pipeline); the owner approved the exception. Three independent review rounds caught two regressions in earlier attempts (links whose text holds code; a link after a stray bracket and code) before merge. Evidence: three failing-first tests, finalization suites 65 and 77 OK, complete validator 725/0/2, fuzz against a CommonMark parser and a whole-repository comparison.

## 2026-11-23 — Finalization evidence compatibility

A consumer dry run reproduced a refusal on a three-column review table. Nine isolated regression tests produced 15 failing assertions before implementation. The reader now binds acceptance criteria by ID, requires unique evidenced matches for shortened review labels, resolves approved fix aliases against reviewed plan and progress records, and validates paired PR numbers and URLs before consulting GitHub. The unchanged consumer task then reached the integration-object check. Its two advertised remote integration commits were absent from their local repositories. No consumer files or refs were changed during diagnosis.

- **2026-11-25 — Offline pilot integration verified and stack branches cleaned up.** GitHub reports PRs #132–#137 merged at `04f2c35`. The clean `main` checkout at `cb7b720` passed 27 offline fixture tests and 23 task checks. Finalization verified a self-contained recovery pack and confirmed removal of six local and six remote stack refs. Historical execution and standalone service work remain pending.

## 2026-11-25 — Task and specification numbering review

Compared task state pointers with all specification files and aligned eleven task directory numbers. The phase-one review task retains its earlier number because the local finalization journal binds its original path. See `docs/analysis/2026-11-25-task-specification-numbering.md` for scope and exceptions.

## 2026-11-25 — Archive implemented specifications

Archived the rules and workflows audit and task finalization specifications after reviewing their completed validation and integration evidence. The audit identity-ledger row and current task pointers now name the archived paths; the finalization task itself remains unarchived and deployment remains unverified. The archived review-pilot specification still contains an explicitly deferred second phase and is not evidence of whole-spec delivery.


## 2026-11-25 — Harness infrastructure integrated and stack cleanup verified

All 19 PRs were merged. Phase 1 is integrated at `c7e986fbd79b01868efb8adc54dd1ba6ff379204`.
After verifying a self-contained recovery pack, finalization confirmed removal of all 19
local and remote stack refs. The owner separately authorized deletion of the remote
legacy reporter branch after it advanced to an integrated merge commit.

Fresh isolated verification passed 103 focused tests, 725 contract checks with two
optional skips, and 189 finalization acceptance tests. Both staged harnesses matched
their canonical sources byte-for-byte. The strict checker returned the single expected
`usage-map-mismatch` diagnostic for the deferred Phase 2 rename table.

Phase 2 retains the naming migration, read-only
journal relocation, and whole-spec verification.

## 2026-11-30 — Validated instruction migration closure

Verified historical phase inspection across specification completion and archival.
The final phase retains the original requirements body and exact identity occurrence.
The completion follow-up passed independent review and isolated staging. Owner
integration and archival are tracked separately.

## 2026-11-30 — Integrated the instruction migration and completion repair

All eight reviewed pull requests merged into main. The integrated source tip
is 2ba93324043ae5210d22354a095f07f65ee0de3c. Independent verification compared the source tree, both staged
harness outputs and the unchanged read-only historical journal. The native
stack operation rebuilt six server tips. The reconciliation preserves both
the original and server commit ancestry, verified in a local recovery pack.


## 2026-11-30 — Finalization readiness before PR review

Fixed the SHA-list reader and added support for the existing InvestAI roadmap path.
New projects seed a default roadmap. Validation, the readiness gate and finalization
share the evidence checks. The final tracked metadata commit is bound separately
when it contains its own record. The [task record](../context/finalization-readiness-delivery.md)
retains the RED and GREEN evidence with isolated cleanup and archival.

## 2026-11-30 — Resume golden-run delivery

Adopted the independently reviewed specification and its Discovery checkpoint from `39ff84f`. Reconciled the plan with the integrated workflow names and retained the stage-module decision. The design record was later renumbered to ADR-0032 after an independent integration.

## 2026-11-30 — Verified the golden-run offline evaluator

Accepted reviewed expectations for all five synthetic references. Repeated offline checks produced identical canonical facts and projections with zero adapter calls. The suite passed all 111 tests with pytest, and the full contract validator passed 739 checks with two optional hygiene skips. The manifest and runner work remain open.

## 2026-11-30 — Verified experiment manifests and provenance

Verified strict manifest and adapter validation, current source and instruction digests, and structured diagnostics for malformed inputs. All 133 offline tests and 739 contract checks passed, with two optional hygiene skips in the contract suite and zero adapter calls. Approval and launch gates remain open.

## 2026-11-30 — Verified terminal approval and the early run gate

Verified that terminal confirmation binds the configuration hash and approved limits before workspace or adapter activity. Approval output preserves declared owner policies, and interrupted publication reports the actual result. All 146 offline tests and 739 contract checks passed, with two optional hygiene skips. Preflight remains pending.

## 2026-11-30 — Verified the manifest, approval and dry-run preflight gate

Validated a pinned flat/spec-run manifest, approved it in a terminal, and confirmed that dry-run prints the unit plan with unchanged files and an empty model launch ledger. Combined faults exited in the required 2, 4, and 5 order. All 160 offline tests and 739 contract checks passed, with two optional contract skips. Experiment execution remains pending.

## 2026-12-01 — Verified experiment storage and the durable ledger

Verified private initialization, unchanged reopening, exact approved input snapshots, and contention without file changes. Abrupt failures during publication and a truncated ledger tail preserved recoverable data. All 175 offline tests and 739 contract checks passed, with two optional contract skips. Attempt execution remains pending.

## 2026-12-01 — Verified approved adapter attempt execution

Verified the approved argv, workspace, child environment, reservation, capture, usage, and results with disposable recording adapters across all five catalog pairs. Live checks used the preflight-probed Python. Invalid output kept raw evidence and a finished incomplete attempt. All 189 offline tests and 739 contract checks passed, with two optional contract skips.

## 2026-12-01 — Verified defensive launch isolation

Verified protected reads, reachable controls, matching weaker approvals, and prefixed launch, hidden, and replay commands with disposable loopback fixtures. All five catalog pairs preserved evaluator-only file boundaries. The 198 offline cases and 739 contract checks passed, with two optional contract skips.

## 2026-12-01 — Verified variant switches and exercised runner integration

Verified approved prompt and environment switches, immutable overlay digests, seed provenance, and protected source boundaries. All 209 offline cases and 739 contract checks passed, with two optional contract skips. All five catalog replays and both switched arms passed comparison. The integrated layout still needs the comparison directory for matching attempts.

## 2026-12-01 — Verified the integrated live runner

All five approved catalog replays and both switched arms passed on disposable recording fixtures. Matching attempts publish a private comparison directory, mismatch preserves its exact diff, and standalone output and reviewed expectations stayed byte-identical. All 210 offline cases and 739 contract checks passed, with two optional contract skips.

## 2026-12-01 — Verified recorded imports and usage evidence

Approved recorded imports share the durable mixed plan, preserve original evidence, and reach the same comparison outcome as the offline check. Mismatched models, incomparable or grafted seed history, and unsupported parallel cases fail before reservation. Usage attachment preserves provenance and its retry recovers an interrupted publication. All 219 offline tests and 739 contract checks passed, with two optional contract skips.

## 2026-12-01 — Verified launch limits and variant halts

Verified counted reservations, exact cost bounds and precedence, and active wall intervals. Critical missed defects immediately stop the affected variant throughout the approved plan, including filtered units. Existing runs and imports reject a missing or changed stored unit before additional events or adapter launches. All 235 offline tests and 739 contract checks passed, with two optional contract skips.

## 2026-12-01 — Verified process group cancellation and attempt deadlines

Disposable adapter groups demonstrated SIGINT and SIGTERM cancellation, TERM and KILL ordering, descendant termination after leader exit, capture retention, and timeout with subsequent scheduling. Exact tests covered a natural exit observed past the deadline and cancellation at the capture boundary. All 242 offline tests and 739 contract checks passed, with two optional contract skips.

## 2026-12-01 — Verified explicit resume and orphan recovery

Resume checks the actual directory, approval, full plan, private workspace locations and current preflight. Recovery is idempotent, preserves original inputs and prior result evidence, and repairs an incomplete capture. Explicit retry honors prior outcomes and attempt limits. All 256 offline cases and 739 contract checks passed, with two optional contract skips. Combined runner validation is in progress.

## 2026-12-01 — Verified combined runner policies

An approved recorded import and live attempt exhausted the count limit. The ledger retained each attempt and refusal, unchanged approval resumed without additional launches, and altered input bytes were refused. Actual SIGTERM cancellation produced the highest applicable exit code and an explicit resume launched only the pending eligible unit.

## 2026-12-01 — Verified independent evaluations and attempt outcomes

Verified all ordered outcome rules, immutable evaluation revisions, permission to resolve disputes, inclusive late-defect windows, and manifest exclusions. Replayed prior resolver outcomes and guarded resume against malformed policy evidence. All 268 offline tests and 739 contract checks passed, with two optional contract skips.

## 2026-12-01 — Verified the blinded queue and independent evaluation

The blinded review queue passed all 273 offline tests and 739 contract checks. Independent comparison and evaluation verified six-field redaction, immutable queue and review evidence, resolver authorization, consistent unit outcomes, and ordered dispute events. Two optional hygiene checks were skipped.

## 2026-12-01 — Verified observed experiment reports

Verified canonical reports, exact cost and usage coverage, blinding maps, retry aggregation, and seeded acceptance intervals. Verified the experiment case identity after the original relative catalog moved. Exact wide amounts and current default cost consumers passed, with 282 offline tests and 739 contract checks. Two optional hygiene checks were skipped.

## 2026-12-01 — Verified report safeguards

Verified explicit holdout disclosure, cross-configuration contamination, private report fields, exact retention and recorded timing, and evidence refusal before publication. Legacy ledger collisions preserve existing artifacts. All 291 offline tests and 739 contract checks passed with two optional hygiene checks skipped.

## 2026-12-01 — Verified advisory promotion verdicts

Independent tests verified the strict verdict rules, seeded paired intervals, full precision, declared comparison correction and holdout privacy. All 300 offline tests and 739 contract checks passed with two optional hygiene checks skipped.

## 2026-12-01 — Verified the combined report stages

A scripted live attempt and a recorded import produced matching shared-reducer costs, an advisory verdict and sealed holdout. Repeat reports preserved all attempts and omitted the raw fixture marker.

## 2026-12-01 — Verified the hypothetical scenario calculator

Exact cost, range and break-even tests passed, including an independent 95-scenario oracle, 311 offline tests and 739 contract checks. The calculator reads local scenario files and computes hypothetical figures without loading observed experiments.

## 2026-12-01 — Verified the disabled manifest and offline boundary

The shipped manifest validates with all owner choices unset and cannot run. Independent verification recorded four refusal paths, four normal offline command results, zero adapter calls and five reference checks under local network isolation. All 314 installed tests and 739 contract checks passed with two optional hygiene skips.

## 2026-12-01 — Verified the operating manual

Verified 15 sections, both index rows, 20 parser-valid examples spanning the 11 commands, and the expected promotion cases. All 317 installed tests and 739 contract checks passed with two optional hygiene skips.

## 2026-12-01 — Verified calculator, template and operating manual together

The shipped template validates as disabled, the calculator returns exact worked-example results, and all 20 documented commands and the promotion matrix match the parser and evaluator. The combined installed, host and contract receipts passed on the reviewed product.

## 2026-12-01 — Verified recorded case identity on repeat intake

Repeated recorded imports verify the approved case before reservation. Independent checks proved refusal without modifying prior evidence, successful restoration, and unchanged seed comparability, cancellation, limits and resume. All 318 installed tests and 739 contract checks passed with two optional hygiene skips.

## 2026-12-01 — Completed Golden Runs validation and specification reconciliation

All 28 leaves and eight composite validations passed. The exact source `5f37efb82d87c012048b2c83aaa8412c3457664a` passed 318 installed offline tests, all five network namespace reference checks, 739 official contracts with two optional hygiene skips, and independent source guard and runtime checks. The repaired recorded-case boundary and reconciled approval, report, calculator and operating contracts are in the review stack.

## 2026-12-02 — Closed the Golden Runs task after integration

The 28-PR delivery stack (#171–#198) was merged into main on 2026-12-01 at `09b8e5ea1856395facdb06e5d083dec02eda99a2`; its branches were already removed on origin. A fresh run at that tip in a clean detached checkout passed all 318 offline tests with pytest available, the shell syntax lint and 739 contract checks with two optional hygiene skips. A first run in the shared checkout is preserved as failed evidence: the suite exited 3 without pytest and one identity check tripped on untracked agent worktrees created during the run. The earlier planning pull request #167 was closed unmerged because main already carried its content in a later form. The task and its specification were archived under `completed/` with a verified recovery pack. Deployment was not part of the delivery and remains unverified.

## 2026-12-03 — Reconciled the instruction measurement example

The complete declaration and citation yield a 70-word test workflow. The
reconciled example preserves all requirement and criterion IDs and the measured
counting behavior.

## 2026-12-03 — Validated instruction tiering and reference deployment

Eight branches passed independent review. The clean validator passed 874
checks, the standalone suites passed 87, 288 and 69 tests, and the offline
regression suite passed 318 tests. Both providers verified 115 owned objects
in isolated installs. The four mandatory comparisons meet the half-baseline
target and the obligation map covers 178 rows across 137 changed sections.
The stack is prepared for integration and post-merge finalization.

## 2026-12-03 — Integrated and verified instruction tiering

PRs #199–#206 merged into `main` at `fc7ce91ebda3b3e2233f47b757193feb3e1b0134`
with their reviewed histories intact. Fresh checks on the integrated revision
passed all 874 required default checks, all three synchronization preflight
suites and both isolated provider installations. The verified recovery pack
retains the original tips for all eight local and eight remote branches, each
of which was removed after integration.

## 2026-12-03 — Verified reusable context and role packets

The optional helper verifies content hashes across stable context and role packet
parts. The workflow produces immutable packets, checks continuation freshness and
records source expansion and fallback. Actual worker receipts include a verified
initial packet, successor and validator packet. All 128 maintained tests, 318
offline Golden Runs, 877 default checks, 87 instruction tests and 69 deployment
tests passed on the sealed delivery revision. Two optional private hygiene checks
were skipped.

- **2026-12-03 — Reusable project context integrated and verified.** PRs #207–#211 were merged at `ec03eeed41613888c3905b0caa877bf8b28bf1ec`. Exact integrated-tree verification passed, including isolated synchronization for Claude Code and Codex. A verified recovery pack retains all five delivery tips. Read-back confirmed that the five local and five origin delivery branches were removed. The task and specification are eligible for lossless archival.


## 2026-12-03 — Verified deterministic checkpoint delivery

The read-only helper and exact checkpoint contracts passed independently on `6e2c52baee24afeb019c65ce9ee7b13e7ae9c187`.
The release passed 156 controller tests, 107 finalization tests,
318 offline Golden Runs and 892 required default contracts, with 2
optional skips. The instruction, context and isolated adapter suites passed.
The specification now records exact digest scope and archive privacy evidence.
Six reviewed pull requests are ready for the integration gate.

- **2026-12-03 — Deterministic checkpoints integrated and verified.** PRs #212, #214, #217, #220, #222, #223 merged at `5ed94179ede9413e4424401cfcc53ae4313664dc`. The integrated tree passed fresh verification and isolated synchronization for Claude Code and Codex. A verified recovery pack retains all six original delivery tips. Read-back confirmed removal of all six local and six origin delivery branches. The task and specification are eligible for lossless archival.

- **2026-12-03 — Discovery of spec 016 (bounded tool output).** Completed in autonomous orchestrated mode at `e732e29`: full flow, seven sequential leaves (capture run, interruption and failure, diagnostic parsers, retrieval and verification, git-rails wrapper recognition, output rule and workflow citations, documentation and delivery gates). Design: a single-file standard-library engine behind a Bash launcher. No owner questions. Model selection left at the session default because the fallback configuration lacks an Anthropic profile and a quality-floor-5 profile.

- **2026-12-03 — Bounded tool output documented and delivery gates passed.** The usage manual gained section 12 (capture, preview lines, retrieval, verification, disable switch, storage and manual removal); the scripts index, runbook (suite note and captured-output procedure), domain vocabulary (Captured run, Output artifact, Preview, Output reference) and architecture snapshot (68 rules, 15 shell, 72 Python files; delivered Bounded tool output section) were updated; ADR-0036 records the decisions as Accepted; the capture-wrapper capability line carries the X1, X12 and core-decision residual risks. Gates: capture suite 167 OK, check-context-pack 128, check-lint-instructions 87, check-context-tiering 288, lint, meter and workflow-instruction checks exit 0; golden runs 318 OK with pytest provisioned in a scratch environment; isolated staging exit 0 with validator preflight 880/0/2 and both output-rule skills byte-identical to the source rule. Recorded, not gated: mandatory workflow words rose by about 820–880 (Claude) and 720–780 (Codex) per guided workflow; a captured run costs about 70 ms (1 byte) to 190 ms (64 MiB) over the native call.

- **2026-12-03 — Bounded tool output validated.** Task-level validation of the seven-leaf stack on the final integrated tip `42be61f68edaf05b45487a1a7626dba20511b992` (main merged again at `5697482`): contract check 7/7 invariants, 3/3 acceptance criteria and 5/5 off-limits PASS; code review 0 critical, 0 important, 3 optional (strict `--limit-bytes` grammar, documented wrapper-name prefilter forwarding, 19 retained leaf proposals), all deferred by the automatic split, so no fix-tasks. Final verification run alone on the tip: `scripts/validate-contracts.sh` 895 passed, 0 failed, 2 skipped; golden runs 318 OK; capture 167, context-pack 128, lint-instructions 87 and tiering 288 OK; lint, meter and workflow-instruction checks exit 0. Spec reconciled (C-5 row 3b and AC-32 lowercase "run" after the `green` label; C-9 lists the approved `check-lint-instructions.py` amendments; Q-07 added) and marked done; ADR-0036 reused unchanged. Outside this task: `check-controller-step.py` fails under Python 3.12 with a NameError at `scripts/controller-step.py:739` and passes under 3.14.

- **2026-12-03 — Bounded tool output integrated and verified.** PRs #213, #215, #216, #218, #219, #221, #224 merged at `1483dd9a9a1bfbc0ecdd1f1869dd388d3bb20472`. The integrated tree equals the validated delivery tree and passed a fresh full contract validation. A verified recovery pack retains all seven original delivery tips. Read-back confirmed removal of all seven local and seven origin delivery branches. The task and specification are eligible for lossless archival.

- **2026-12-03 — Finalization archive link check narrowed; test suite optimization specified.** Archiving a task whose specification stays active failed with `archive-link-broken` on a long-stale link the archive neither moves nor repairs; `relocated_document` now rewrites and checks only the links of a document kept in place whose target moves with the archived task (PR #225, test-first, `check-phase-finalize.py` 110 OK in runbook form). Under `python3 -I` three historical-review tests of that suite error with `ModuleNotFoundError` because they import the module directly; this predates the change. At the owner's request, specification 029 resumes the undelivered runtime scope of 008: it optimizes the whole local test set and makes a run of all tests within 15 minutes on the reference host a hard requirement, guarded by a permanent coverage baseline.

- **2026-12-03 — Bounded tool output follow-ups and specification archival.** Post-merge finalization had kept spec 016 active (`unfinished-scope`: three deferred optional items). Resolved on the follow-up branch `fix/bounded-output-follow-ups` from main at 868f847, test-first (f470e56 failing cases, 01b70c1 fix): a `--limit-bytes` value with a trailing line feed is now `usage`; staging descriptors close on failure; diagnostic details are capped at 200 UTF-8 bytes on a character boundary; a drain-loop failure still enforces the deadline and a second signal while discarding output; a signal after the child was reaped changes no outcome; a repeated validator count line is unknown (Q-07, owner decision "duplicates are unknown"); read responses open with `O_TMPFILE` and fall back to the named path only when unnamed files are unsupported; a response write failure has its own `io-error` detail. c79b18d removes specification labels from suite docstrings, asserts that a held read-log lock blocks the read, pins the `capture-wrapper:` capability line by size and digest (the owner accepts the wrapper-name prefilter forwarding as that line's residual risk), and replaces the 15-second lint timeout that failed under concurrent load with a 120-second hang guard; ae7e80f documents where captures from linked worktrees are stored. Suites with MISE_PYTHON_VERSION=3.12.16: capture 183 OK, instruction suite 87 OK, context-pack 128 OK, context-tiering 288 OK. The specification was reconciled (DM-4.1, DM-5, C-1, C-2, C-3, Q-07; no identifier changed) and moved to `specs/completed/` with its relative links rewritten; the task records `## Deferred` as `(none)` with a `## Deferred Resolution` section and an outcome under every proposal.

- **2026-12-03 — macOS host compatibility.** Run-log verification uses the Bash selected by the host. The identity scan rejects shell redirection failures before reading matches. APFS publication uses a no-replace clone by descriptor, and finalization uses the native exclusive rename for archival. Host prerequisites and filesystem requirements are recorded in ADR-0037 and the usage guide.

- **2026-12-04 — Autonomous delivery verification continued.** Added failing cases for a detached checkout, missing target access verification, a closure PR without a bound commit and recovery after an interrupted merge. The corrected preflight verifies the hosted target before drafting. The closure journal records the intended branch and exact commit before PR publication and restores the expected merge after interruption. Scoped class-B decisions keep their delivery-parent routing and the standalone gate remains in force. All 50 focused delivery checks passed. After correcting a standalone gate wording regression found on the first staged attempt, the full validator reported 899 passes and two skips. Finalization test suites passed and isolated Claude and Codex packaging matched the delivery sources. Trusted host wiring and verified exclusive GitHub access remain open for live acceptance.

- **2026-12-04 — Autonomous delivery authority amended.** The owner chose one direct invocation with no further workflow approvals. Delivery now uses existing session Git and GitHub access for either repository visibility. It prepares exact retarget and merge requests from the verified checkpoint and reconciles their effects before continuing. The amended task record retains the initial requirements and their rationale. Hosted verification remains open.

- **2026-12-04 — Autonomous delivery closure review.** Added a callable controller session with a live lease, connected GitHub publication arguments and durable result reconciliation. Applied the reviewed-draft exception before the ordinary preflight and bound closure evidence to the persisted Finalization journal. Independent review confirmed the original deliveries are integrated and the required historical test and Validation records remain incomplete.

- **2026-12-04 — Autonomous delivery reconciled.** Recorded the owner-approved direct invocation and fresh provider verification in the specification. Verified the ordered Git and Finalization handoffs and bounded recovery in isolated repositories. GitHub confirmed the five implementation PRs on main. The owner accepted dated retrospective evidence for the missing original test-only commits.

- **2026-12-05 — Test suite optimization delivered and validated.** Spec 029 ran as a 21-position stacked delivery (PRs #230–#259; 23 leaves, 5 composites, all independently reviewed). One runner (`scripts/run-tests.sh`) now runs all 19 test units in parallel with a committed coverage baseline and ceiling verdicts; the contract validator runs its acceptance groups concurrently with byte-identical output. Acceptance at `268f78e`: three cold, quiet runs per interpreter, 665.8–757.1 s under CPython 3.12.16 and 681.5–751.3 s under 3.14, all `within` the 900 s ceiling with no coverage violation. An independent review of every test-file change found one loosened controller bound; it was tightened test-first and the series repeated. Task-level validation: all invariants and off-limits pass, 55 of 56 criteria pass; AC-41's 720 s planned-makespan target is not met (plan 786.8/821.8 s) and was accepted as a recorded divergence under the owner's instruction to decide autonomously. Spec sync: 4 deltas (REQ-59 bootstrap wording, U-12 unit id, C-8 file list, the AC-41 annotation) and five non-blocking open questions. Proposals retained for post-delivery review.

- **2026-12-05 — Test suite optimization integrated with main.** AC-41's planned-makespan clause was revised by decision D-07 (≤ 900 s predicted, stated against the 720 s target with the reserve levers), closed by a records-only fix (PR #260). main had advanced to 9ed114f; it was merged into the stack (decision record renumbered to 0040, guard and oracle digests re-pinned over the unions) and the runner gained main's six delivery suites and the task validation check (26 units). The merged tree exposed main's own failing instruction suites and stale protected-section pins; they were repaired on a fix branch (PR #261) with independent reviews of every test-file change. Final product tree 7711ddf: 26/26 units, 662.6 s under CPython 3.12.16 and 675.1 s under 3.14, coverage clean after the owner approved two macOS-only skips, complete validator exit 0. Known: main's delivery-state suite failed once in 42 runs in a temporary-directory cleanup.

- **2026-12-05 — Test suite optimization merged; finalization deferred.** By owner instruction the 23 pull requests (#230–#261) were promoted after the pre-review gate passed and merged top-down with one asynchronous merge per pull request (main fa1ecbc, tree identical to the verified delivery tip). The owner approved deleting the 22 merged remote stack branches. `/phase-finalize` then blocked with `pr-head-mismatch`: each lower pull request's head is now the merge commit of the one above it, and the helper accepts only the recorded tip. Archival is deferred as for task 08; the follow-up is a helper change for stacks merged one pull request at a time.

- **2026-12-08 — Delivery prerequisites for macOS host support.** `/deliver-spec` for spec 031 stopped at its Guard: the Claude records for `sub-agents`, `agent-messaging` and `git` were `unknown`, and `scripts/sync.sh` could not deploy on the macOS host. At the owner's request, live probes on Claude Code 2.1.339 (macOS 26.3.2, Git 2.56.1) demonstrated concurrent background workers, an isolated worktree worker, a follow-up message to a resumed worker and disposable Git writes; the five records are now `yes` (ADR-0042, probe in `docs/analysis/2026-12-08-claude-capability-probe.md`). The limitations were shortened because the change otherwise exceeded the 6000-word always-on budget. The one validator failure on main under the documented macOS workaround was the Git-rails fixture race with detached maintenance (three snapshot assertions); fixture Git now passes `maintenance.auto=false` and `gc.auto=0` through `GIT_CONFIG_COUNT`, test-first, without touching the hook's environment. This delivers spec 031 REQ-11 ahead of the rest of the specification.


- **2026-12-10 — macOS native host support validated.** Spec 031 delivered as a 15-position stack (PRs #273–#287, base `main` @ 0bc77b97): seven leaves (physical `TMPDIR` at entry, portable hook sizing, portability guard, GNU-free validator fixtures, `/proc`-free acceptance cleanup, `$EPOCHREALTIME` durations, host documentation) and eight fixes from task validation — run-tests and reference-deployment fixtures copy the `TMPDIR` helper (two critical Linux regressions), the runner reports `ERROR: Linux is required` on macOS (owner decision: `run-tests.sh` stays Linux-only; spec D-05 amends REQ-14/AC-16), architecture counts and host documentation, the git-rails budget test margin, the scanner's arithmetic-command bypass, and a zombie-aware liveness check that failed under the runner's subreaper (found by the Linux recheck), plus the Linux baseline record and the architecture memory statement. Final evidence at e0f340f0: macOS stock-PATH validator 925/0/2; git-rails 5/5 runs; Linux history-bearing clones: validator main 902/0 vs tip 925/0 (superset), `run-tests.sh` identical to main (golden-runs fails on both; same 12 coverage violations). ADR-0043 accepted with Decision 5. Deferred optional: bare-PGID stop, run-with-timeout stdin note, standalone hook suite with raw TMPDIR, rarer scanner shift forms, cleanup identity check. Outstanding: integration and finalization.

- **2026-12-10 — macOS native host support integrated and its delivery branches cleaned up.** `/deliver-spec` merged PRs #273–#287 into `main` oldest first with expected-head merge commits, retargeting each onto `main`; the integrated tip `094f96eb` has the same tree as the delivered stack tip. A fresh full validator on that checkout first failed one check (`test_native_hook_adapter_acceptance`, two hook calls over the 12 s bound under concurrent group load), passed 3/3 standalone, and passed on rerun (925/0/2); both attempts are in the finalization journal. A verified recovery pack holds all 15 original branch tips; the 15 remote and 15 local delivery branches were deleted with expected-tip leases (one remote deletion was refused by the git-rails time budget, misrecorded as applied, corrected in the journal and retried). The delivery session holder expired once after 24 hours and was resumed without losing the pending merge.

- **2026-12-10 — Project-defined task directory names.** Discovery and standalone bug fixes honor the owning project’s naming convention. Delivery and completed phase inspection follow recorded identities. Existing task paths remain available in place.

- **2026-12-10 — CodeGraph project navigation specification recorded.** Added the [specification](../specs/completed/034-codegraph-project-navigation.md) for automatic setup and graph-assisted navigation in Claude Code and Codex.

- **2026-12-10 — Knowledge record repairs before the stacked-merge finalization delivery.** The closed stacked-merge defect record carried a `spec_path:` pointer to the specification it handed over to, so the delivery session took it for a second task of that specification and refused to start; like the earlier inline-code defect record it now keeps a `description.md` and no specification pointer (the handover stays in its closure). Current records no longer link to missing files: the task finalization entries point at its completed task, the macOS host decision record points at its archived task, and index entries for audit documents removed on 2026-11-06 (and the never-committed specification delivery review) are marked unavailable instead of linked. The macOS host specification is listed in the specification index.

- **2026-12-11 — Legacy pipeline skill retirement specification recorded.** Added the [specification](../specs/completed/035-retire-pipeline-skill.md) for removing the legacy command and routing autonomous delivery through `/deliver-spec`.

- **2026-12-11 — Test suite optimization records archived.** Moved the specification and task record to their archive locations and updated current links. The recorded integration and pending finalization outcomes remain separate.

- **2026-12-11 — Test suite optimization records returned to active locations.** The archived task lacks verified finalization evidence. Restored the [specification](../specs/completed/029-test-suite-optimization.md) and [task record](../tasks/completed/task-029-test-suite-optimization/state.md) to their active locations. The integration, validation and historical Git evidence are preserved.

- **2026-12-11 — Finalization after stacked per-pull-request merges validated.** The finalization helper accepts a lower pull request head or remote branch advanced only by two-parent merges that bring in other recorded branches (stack-merge heads), reports them in `stack_merge_heads`, and leases the remote deletion on that tip; the git-rails hook re-verifies the lease from the bound journal and local Git in at most 4 + N reads; original tips alone define recovery. Policy text, coordinator header, architecture paragraph, migration map rows (including the superseded task-naming check missing since the naming change) and the coverage baseline were updated. Validation: contract 29/29 PASS, review 0 critical and 0 important with 7 optional findings deferred; full runner in an ubuntu:24.04 container 27/27 units with 0 coverage violations (parallel 562 s, ceiling verdict not applicable on a host below the reference memory); clean-clone contract validator 925 passed. ADR-0045 accepted. Draft PRs #290, #291, #292 and #296 await integration; the closure of the test suite optimization task follows.

- **2026-12-11 — CodeGraph project navigation verified locally.** The pinned release, private index, verified source mapping and both global adapters passed the agreed verification scope. The [delivery record](../tasks/completed/034-codegraph-project-navigation/state.md) retains the authenticated-session evidence exception.

- **2026-12-12 — Finalization after stacked merges integrated and closed.** PRs #290, #291, #292 and #296 were merged into `main` one at a time with expected-head checks, after main was carried up the stack by merge commits. Finalization accepted each lower branch as a stack-merge head. It deleted the four remote branches with leases on those merge tips, which the hook re-verified, and deleted the four local branches. Recovery packs keep the original tips. The three finalization suites passed on a clean clone of the integrated main. The full contract validator on macOS currently fails one unrelated CodeGraph check, which writes a non-UTF-8 file name that APFS rejects.

- **2026-12-15 — Delivery-bound acceptance evidence integrated and closed.** PRs #345–#356 and #358 were merged into `main` one at a time with expected-head checks; PR #357, a pins-only branch, was closed unmerged and its commits were folded into #358. Finalization accepts recorded acceptance evidence bound to a recorded revision, checks criterion kinds at authoring, and supports owner-approved retroactive binding, recorded in the journal as `retroactive_bindings`. The affected suites passed on a clean clone of the integrated main (lint 131, finalization helper 185, workflow 101, safety 28, delivery closure 9, validator oracle 27); the full contract validator still has five failures that are identical on main before this work and is not recorded as passing. ADR-0048 accepted. The closure of the test suite optimization task is unblocked.

- **2026-12-16 — Test suite optimization finalized.** The five branchless composites were closed with revision-pinned retroactive bindings at the merge of the last delivery pull request, by owner decision of 2026-12-15; the snapshot and measurement criteria of those composites are recorded as pinned or measured divergences instead of being re-run. The final stack branch was deleted from the remote with a verified recovery pack. Archival of the task and specification records follows in the closing change.

- **2026-12-16 — Persisted composite bindings in finalization.** Closing two tasks with retroactive composite binding showed that branchless composite digests hash the current checkout, so archival and knowledge updates made them stale after `prepare`, and that re-inspecting a completed task without evidence refused its retroactive binding. `prepare` now persists each verified binding in the journal list `composite_bindings`; later phases and re-inspection of an archived task accept a composite whose last note equals the persisted binding and read retroactive decisions from the `retroactive_bindings` rows, refusing any mismatch with `composite-incomplete`. Behavior before `prepare` and without a journal is unchanged; the review-marker eligibility rule is unchanged. The validator-runtime inventory amendment and source guard were re-pinned to the changed evidence script. Specification [037](../specs/completed/037-persisted-composite-bindings.md).

- **2026-12-16 — Risk-based testing integration specified.** Recorded project opt-in, method selection, independent review, integration-candidate evidence, and the InvestAI comparison protocol in the [specification](../specs/completed/038-testing-method-integration.md).

- **2026-12-16 — Delivery-bound acceptance evidence finalized.** The task was closed natively, without a retroactive decision: the four composite subject digests were re-recorded in the existing note format after later script changes made the earlier ones stale, then `prepare` persisted them in the journal. The delivery of the final pull request was bound through a recorded `delivery_heads` entry, the recovery pack of the 13 already-deleted delivery branches was created and verified, and the integration suites plus the validator-runtime oracle, integrated and source guard passed in separate fresh containers on the merged tip. Archival of the task record follows in the closing change.

- **2026-12-16 — Project-defined task directory names specification refined.** The [specification](../specs/completed/033-project-task-directory-names.md) was rewritten with numbered requirements and acceptance criteria for Discovery, bug fixes, delivery and historical phase inspection, and passed an independent review. Two non-blocking open questions remain recorded in it: control-character handling in archived-inspection names, and numbering of a custom-named first phase. No workflow, rule, script or template changed; the roadmap, active-work line and this entry record the refinement.

- **2026-12-16 — Task directory names delivery completed.** The refined specification, its three knowledge records and the validation evidence were delivered through one reviewed branch. The artifact validator passed for execution; the contract validator's only failure is a nested state-tool test over the completed record of an earlier task, which this change does not touch. Open questions about control characters in archived names and numbering of a custom-named first phase remain recorded in the specification; deployment to the harness stays separate.

- **2026-12-17 — Reproducible verification of completed tasks delivered.** A tracked finalization record per completed task, written outside the archived task directory by `finish` and checked by the validator, now carries the composite bindings and retroactive-binding rows that earlier lived only in machine-local journals, so completed task directories verify on any checkout. Record design: a single immutable record file bound by digest, refused when symlinked, outside its directory or mismatched; the closure delta carries the record path and digest; an export subcommand reproduces a record for an earlier task through the same writer and equality check. By owner decision the records for tasks 029 and 036 were exported, and task 036 received a Spec Sync record. The validator source guard was re-pinned to the reviewed evidence script, the record suite was registered in the test set and the frozen validator inventory was amended for the two changes this caused. The coverage baseline was not regenerated: the runner refuses while container units that also fail on the base commit remain, so regeneration is deferred to a reference Linux host (owner decision); the full host validator passed (917 passed, 0 failed), which is the acceptance criterion. Spec sync recorded two non-blocking open questions (the integrity confirmation of the earlier task's journal after its Spec Sync edit, and the export's surplus-row strictness). Six optional findings stay deferred. Finalization suites (finalization helper 196, workflow 101, delivery closure 21, handoffs 16) pass at the tested tip; the delivery-closure suite shows an intermittent temporary-directory cleanup error on this host that also occurs on the base commit. ADR-0049 accepted. Nine draft pull requests (#374-#382) await integration.

- **2026-12-17 — Reproducible verification of completed tasks integrated and closed.** The nine pull requests #374-#382 were merged into `main` one at a time as merge commits. The full contract validator was re-run on the merged tip (917 passed, 0 failed, 2 skipped; coverage-baseline comparison exit 0). The nine delivery branches were removed from the remote with expected-tip leases and deleted locally with `branch -d` after a verified recovery pack was created. Regeneration of the coverage baseline stays deferred to a reference Linux host by owner decision. Deployment is not part of this change and stays unverified; archival of the task and specification records follows in the closing change.

- **2026-12-17 — Coverage baseline regeneration closed as won't do.** The owner decided not to regenerate the coverage baseline for the finalization record work; the last open item of that task is closed and no follow-up is planned.

- **2026-12-18 — Finalization record follow-ups closed; macOS failures specified; specification 039 archived.** By owner instruction the six deferred findings of the record work are closed. `read_record` refuses symbolic links like `write_record`; a write sweeps stale temporary files of its own record; the missing-record reason is added only to stale-evidence refusals; the record read cache keys on file identity and change time as well as size and modification time; the rule text states the retroactive-suffix rule, the completed-task export precondition and the `row_sources` report. The strict export refusal of surplus journal rows is kept by owner decision. The coverage baseline item stays won't do. The pre-existing macOS failures became specification 042. The frozen inventory amendment, the source guard manifest and the amendment digest were re-pinned to the changed scripts. Specification 039 moved to `.ai/specs/completed/`.

- **2026-12-18 — Last open question of the record work closed.** By owner decision the `integrity()` confirmation is dropped from the requirement about the Spec Sync edit of an archived task; the specification records it as a decision and no question remains open.

- **2026-12-18 — macOS host test failures resolved.** By owner decision the work was done directly rather than through the delivery pipeline. The scoped verification suite skips the case that needs a non-UTF-8 file name and the case that runs an unreadable copied shell when a run-time probe shows the host cannot support them, and a new test keeps the unmerged and unreadable path checks running everywhere. The scoped verification and finalization check suites resolve `TMPDIR` to its physical path, so a symbolic-link temporary root needs no manual export. The runbook lists each skip and its host reason. The pair of lint-instruction oracle failures that the earlier review listed did not reproduce and was not changed.

- **2026-12-18 — Specification 042 closed.** The macOS host test failures specification is archived under `.ai/specs/completed/`; it was delivered directly in the two commits above, so it has no archived task directory.

- **2026-12-19 — Delivery recovery and abandonment validated.** Seven stacked draft pull requests (#386–#392) deliver read-only discovery of unresolved delivery records before binding, a recovery lease under the single writer lock with fail-closed reconciliation, proof of externally integrated changes and content-preserving moves from Git history, a terminal abandonment disposition bound to the record digest and reason, a recovery session with live owner authorization and a recheck before the requested delivery continues, the authority text, and end-to-end acceptance with ADR-0050. Task validation found two regressions caused by the delivery (the delivery rule exceeded its 700-word limit, and the validator runtime oracle pins shifted); both were fixed test-first on a fix branch (the recovery section moved into its own rule, the oracle re-pinned) and the earlier claim that these failures also occur on the base was corrected, since that comparison used a base that already contained the stack. The full contract validator on the tip passed (920 passed, 0 failed, 2 skipped). Six optional findings are deferred. Integration, finalization and closure remain.

- **2026-12-19 — Delivery recovery and abandonment integrated and closed.** The eight pull requests #386–#393 were merged into `main` in stack order as merge commits, the first at `41ba1f1b` and the last at `5db43502`. The full contract validator was re-run on the merged tip: 920 passed, 0 failed, 2 skipped; the Linux-only run-tests suite is excluded on the macOS host. The eight delivery branches no longer exist locally or on the remote, and their original tips are kept in one verified recovery pack. The six optional findings stay deferred in the task record. Deployment of the harness is not part of this change and stays unverified; archival of the task and specification records follows in the closing change.

- **2026-12-20 — Provider-aware model selection integrated.** Eight pull requests (#395–#402) merged into main in dependency order through 4153fcc0. The complete integrated tree matched the reviewed tip. Full validation passed 920 checks, with two local private pattern checks skipped. Shell syntax, instruction lint and context budgets passed. The eight delivery branches were removed locally and remotely after recovery pack verification. Deployment remained unverified at the integration checkpoint.

- **2026-12-19 — Specification 040 archived.** Moved the [delivery recovery and abandonment specification](../specs/completed/040-delivery-recovery-and-abandonment.md) to the completed archive and updated the roadmap, decision record and task references.

## 2026-12-21 — Sequential composite delivery validation

Verified one permanent branch per composite, journal recovery, scoped temporary cleanup and replay after historical pruning. The staging check exposed an obsolete deletion interface assertion. The corrected fixture also verifies refusal without evidence. Full validation passed 932 checks with two unavailable private patterns. Both offline reference histories matched.

- **2026-12-21 — Reasoning effort policy passed validation.** Verified all 18 criteria, including protected baselines, inherited calls, grant recovery and qualification. No live effort or savings inferred.

- **2026-12-24 — Bounded local repair passed validation.** Verified the optional sequential policy, independent recheck, frozen tests, dispatch limits and interruption recovery. Staged installation and offline golden checks passed. Reconciled the instruction suite readers with the existing migration baseline. No outstanding scope.

- **2026-12-24 — Optional Git task numbers.** Aligned branch, commit and pull request guidance with the hook and both harnesses. Focused checks verified task number acceptance and retained decision and attribution refusals.

- **2026-12-24 — Production scope for the git rails.** A repository can opt in through its local configuration to keep strict checks for production only. Merges read their base branch from the hosting service, read-only shell forms pass, and deployment and database commands ask. Projects without the setting are unchanged. See [ADR-0058](../adr/0058-production-scoped-git-rails.md).

- **2026-12-25 — Everyday commands in the production scope.** Files, messages and pull requests that a command creates itself, pulls of a branch's own upstream, pushes of explicit commits, self-hosted servers and quoted program variables no longer ask or deny needlessly. Projects without the setting are unchanged. See [ADR-0058](../adr/0058-production-scoped-git-rails.md).

- **2026-12-25 — Repository names in the production scope.** The hook recognised its own repository only when the name had one letter, as in the test fixtures, so merges in real repositories still asked. The whole name is compared now, and a test covers the usual address forms with a realistic name. See [ADR-0058](../adr/0058-production-scoped-git-rails.md).

- **2026-12-25 — Explicit items instead of shell loops.** Agents name every item in one command, or run one plain command per item, instead of using loops, `xargs` or `find -exec`. The rule is loaded in every session for both harnesses, the hook gives the same advice, and the validator keeps it. See [ADR-0059](../adr/0059-explicit-items-instead-of-loops.md).

- **2026-12-25 — Correctable worker reports.** A delivery stopped because a worker returned two list fields on one line and left its progress block unwritten after an incorrect assignment. Such a report now returns to its worker as a new attempt, at most twice per boundary. The report rule names the list fields, assignments state block ownership, and rejection details name what to fix. Blockers and safety gates still stop. See [ADR-0060](../adr/0060-worker-report-correction.md).

- **2026-12-25 — Faster full check.** The git hook tests run every table case in the decision core and a sample through the hook, fixtures are built once, and the run-log contract checks share runs. Task validation reads a Git revision in batches, and the logging hook reads long transcripts in blocks. No distinct check was removed. See [ADR-0061](../adr/0061-bounded-check-duration.md).

- **2026-12-25 — Faster deployment checks.** The finalization suites run their tests in up to four worker processes, and the finalization helper starts fewer Git reads. See [ADR-0061](../adr/0061-bounded-check-duration.md).

- **2026-12-25 — Commit entries in checkpoint records.** The checkpoint helper used a whole `commits:` entry, summary included, as the parent revision, so a composed GREEN message could not be rendered or recovered. One reader now serves every consumer in the helper, composition refuses a message that its readers would refuse, and messages saved by earlier releases resume without being rewritten. The stack resolver and the repair helper no longer cut a summary at its commas, and the repair helper reads titled SHA-256 entries. Two tests no longer need the Linux descriptor directory. See [ADR-0063](../adr/0063-checkpoint-commit-entries.md).

- **2026-12-25 — Faster repeated deployment.** Sync looks for active consumers before its checks and again before writing. With `--reuse-validation` it skips the contract validator when that passed for the same inputs within 24 hours. See [ADR-0064](../adr/0064-reuse-of-a-passed-validation.md).

## 2026-12-27 — Specification and task archive review

Reviewed the main checkout at `a02bb4d7`. All 38 task directories were already in
`completed`. Twenty-six recorded complete finalization. No task was moved.
For [037](../specs/completed/037-persisted-composite-bindings.md), PR #363 was merged
and the seven binding tests introduced by `c19506ae` passed. No task records this
specification. Used Orchestrail's no-overwrite archive operation for the specification
alone. No task finalization, cleanup or deployment is implied.

- The completed journals for 029, 031 and 032 retain `unfinished-scope`.
  The archive eligibility check independently confirmed all three deferrals.
  Fresh inspection of 029 and 032 also reported `knowledge-content-changed`.
  The local journals for 039 and 040 still reference their earlier specification paths.
  Phase one of 011 preserves the original path to the shared specification
  now archived by phase two. A read-only history check lacked the required
  phase-one journal (`completed-phase-history-invalid`).
  No journal, original decision or protected task history was changed.
- Finalization inspection of 001–007, 009 and 025 stopped at
  `adoption-evidence-missing`. Their historical paths predate the current naming
  scheme. For example, `32a608fc` moved `todo/task-24-task-finalization` to
  `completed/task-025-task-finalization`. The original and archived basenames
  differ. The quick fix `fix-01` has no recorded specification (`spec-not-recorded`).
- The owner closed 008 and transferred the stacked-merge defect from `fix-02`
  without completed validation of those original tasks. Neither qualifies for
  ordinary finalization. The deferred phase of 026 remains outside delivered scope.

## 2026-12-27 — Generated reference documents

Added deterministic generation, protected publication, sync freshness and a single
embedded capability declaration. Preserved the installed CodeGraph path binding and
the tiered status sources. Targeted macOS Python 3.12 checks covered generation,
lint, context measurement and disposable normal and staged installation. No live
installation, Linux run or full validation was performed in this worktree.

The recovered branch passed all 16 standalone generator tests on macOS 26.3.2,
Python 3.13.18, local APFS. Added offline and profile access checks, runtime import
checks, reversed enumeration, input changes before locking and intervening edits
before orphan deletion. Corrected plain step parsing for trailing spaces and
verified the regenerated manifest with the freshness check.

- **2026-12-28 — Inventory setup and runner guidance.** The amendment suite shares immutable validator text and isolates writable roots. A two-case macOS setup probe reduced reconstruction calls from two to one. Runner guidance now covers external pip and comparison errors. Historical Linux reference results remain separate. No live deployment or release.

- **2026-12-28 — Stacked merge evidence.** Regression checks cover independently rejected stack leases, pull request heads, resumed cleanup, evidence order and original-tip recovery. The hook documents its Git read limits. Runtime policy is unchanged. No live deployment or release.

- **2026-12-28 — Validator portability.** Worker cleanup uses recorded identity or an owned marker. Fixture cleanup verifies launch identities. Portability checks recognize arithmetic shifts and preserve subsequent command detection. The all-tests runner remains Linux-only. No live deployment or release.

## 2026-12-28 — Deferred review closure

The [runner follow-up](../specs/completed/047-test-runtime-followup.md) (#472 and #475),
[macOS follow-up](../specs/completed/048-macos-host-followup.md) (#474 and #477) and
[stacked merge follow-up](../specs/completed/049-stacked-merge-followup.md) (#473 and #476)
resolve the outstanding review of 029, 031 and 032 respectively. The original task
journals retain their historical deferral lists. Only the current specification pointers changed.

Combined Linux ARM64 verification used CPython 3.12.16 and the product revisions
`5c6a07e8`, `7d1ccd5e` and `7dce289a` on `0cb2e87b`. The first seven-job run hit
installation timeouts in six units. After isolated retries, the same source tree
(`aed00044420ec85550cd064c0d879cb3fb8bea58`) passed all 64 units with six jobs
and a memory-backed report directory. No deadlines or coverage allowances changed.
The report recorded 4,862 passes, 57 skips and zero coverage violations. It preserved
all 4,911 earlier outcomes at `b8a8c767`, including multiplicity. The 1,426.069 s
wall time used a jobs override on a non-reference host. The original acceptance
measurements remain revision-specific. No live deployment or release.

### Standalone specification reconciliation

The three task records had narrative reconciliation but lacked the required
`Spec Sync` sections. After closure, the review compared the completed plans,
contract checks, decisions and verified implementation. It found no requirement
changes across the five runner criteria, eight host criteria and eight stacked
merge criteria. The new entries document that later reconciliation. The original
receipts, review results and completion timestamps remain unchanged.

The host follow-up journal accepted the pre-archive audit at 03:50:44 UTC.
The separate post-archive review passed at 03:52:51 UTC before finish, but its
record step was missed. The completed journal was left intact. A supplemental
review at 03:54:14 UTC verified the final state and archive against `92836eb6`.
The reviewed state before the later reconciliation had SHA-256
`7f534379f245d7d4f1afad5d3ea32d63a48f338d021ee3fed505efa10ed04179`.
This supplemental evidence is separate from the journal's accepted attestations.

## 2026-12-29 — CodeGraph excerpt verification

Reproduced a provider error on long Python symbols with the pinned 1.6.7
release. The CLI retained the symbol range while truncating the content at
1500 UTF-16 code units. Verify that representation against the projection and
return complete lines only. The regression failed before the fix. All 14
navigation tests passed afterward, including forged prefixes and split
surrogates. Two live queries each returned five matches on macOS arm64.
A cold rebuild required permission for the private cache and Git lease.

## 2026-12-29 — Project memory review

Reviewed the source at `b8876d78` alongside the local planning documents.
Use the [evidence map](../roadmap.md) to distinguish the specification index
from task phases. Four older links now resolve in the archives. The original
034, 035 and 038 specification paths were under `../specs/` and the original
034 task path was under `../tasks/todo/`. Their filenames and record text
are unchanged.

### Historical operating conditions

The 2026-11-06 runtime cleanup superseded the 2026-11-03 branch inventory.
Experimental worktrees from that period require fresh inspection before reuse.
The 2026-10-19 publication decision covered the reviewed ancestry and exceptions.
The 2026-10-26 approval covered hook logging (#22–29) without live deployment.
The 2026-10-28 approvals covered the pending knowledge changes and catalog
review (#31–36, `111455ac171c7356d083e00d4d307a7285ed2e35`, 594/0/2,
17 unrelated edits preserved). Example-oracle precision remained optional.
Earlier scrub integration covered #2–9. None of these authorizations carries
forward. The runtime parent recorded 717/0/2. Earlier log inventory found
four noncanonical runs among ten. Lint without rewriting and exclude
unusable observations from retrospective metrics.

### Validator baseline

After the CodeGraph excerpt fix, the host contract run at `b8876d78`
reported 1009 passes, one failure and two private-pattern skips.
The frozen resource inventory still records earlier line locations in
`scripts/check-codegraph-navigation.py`. Three assertions in
`tests/validator-runtime-oracle.py` failed on a clean export of that
revision and passed on `58f467d8`. Resolve the inventory mismatch under
independent review before treating a build as verified. Preserve the frozen
baseline. Compare the [oracle](../../tests/validator-runtime-oracle.py) with
the [amendment precedent](../adr/0029-task-011-instruction-contract-migration.md#decision-2-record-the-scoped-inventory-amendment)
and [contract policy](../principles/coding.md#changing-a-contract).

- **2026-12-30 — Delivery cost and acceptance report.** `/retro --delivery` reports one closed delivery from signed private evidence. It counts every expense once, prices only independently accepted results and publishes linked immutable revisions outside the log store. Optional phase signals stay disabled. Verified with synthetic data on macOS. Six optional findings are deferred, and two of them are recommended before live use. No live use or deployment.

- **2026-12-30 — Specification 050 archived.** Moved the [delivery cost and acceptance report](../specs/completed/050-delivery-cost-report.md) to the completed archive after integration at `ddc8efec` and corrected its references. The six optional findings stay deferred in the task record.

- **2026-12-30 — Role and phase obligation coverage.** The `coverage` operation of the instruction meter compares the obligations of each role and phase with current reading receipts and independent evidence, expands them from the actual change and compares two arms against one sealed list. It writes no file and no workflow calls it. Verified with synthetic data on macOS. Five optional findings are deferred. No live use or deployment.

- **2026-12-30 — Specification 051 archived.** Moved the [role and phase obligation coverage](../specs/completed/051-role-obligation-coverage.md) to the completed archive after integration at `79359532` and corrected its references. The five optional findings stay deferred in the task record.

- **2026-12-30 — Targeted context requests.** The instruction meter returns one exact section or captured output range in pages under a grant, and any change of the source ends the continuation. Two commands of the packet helper check a boundary and find repeated optional reads. They write no file and no workflow requires them. Verified with synthetic data on macOS. One optional finding is deferred. No saving was measured. No live use or deployment.

- **2026-12-30 — Specification 052 archived.** Moved the [targeted context requests](../specs/completed/052-targeted-context-requests.md) to the completed archive after integration at `deabc96a` and corrected its references. One optional finding stays deferred in the task record.

- **2026-12-30 — Finalization events.** An observer that the owner starts registers one private event for each verified finish, also after cleanup of the worktree, and names every finish that it cannot prove. A sweep turns lost assignments into provisional reviews. Two optional workflow steps save the response of a finish and leave a pointer. Off by default. Verified with synthetic data and disposable repositories on macOS. Two optional findings are deferred. No live use or deployment.

- **2026-12-30 — Specification 054 archived.** Moved the [recoverable finalization events](../specs/completed/054-finalization-event-recovery.md) to the completed archive after integration at `0568d7ba` and corrected its references. Two optional findings stay deferred in the task record.

- **2026-12-31 — Verified recovery.** An optional command joins checkpoint, delivery record, private journal, runtime pin and repair budget after an interruption and answers with reuse, rerun or stop. Guarded provider requests keep their intent in the delivery record, and an unknown outcome is only read back. Off by default. Verified with synthetic data and a fake receiver on macOS. Follow-up: the closure proof of the finalization events must read the saved attempts. No live use or deployment.

- **2026-12-31 — Specification 053 archived.** Moved the [verified resume and reuse](../specs/completed/053-verified-resume-and-reuse.md) to the completed archive after integration at `e8b232f8` and corrected its references. One optional finding stays deferred in the task record.

- **2026-12-31 — Finish proof reads saved attempts.** The closure proof of the finalization events now reads the guarded provider attempts of a delivery record. An open attempt gives `stage_open` and an unreadable table `receipt_missing`, so neither counts as a proven finish. This closes the follow-up of the verified recovery. Records without attempts are judged as before. An independent check on a copy found no false alarm in nine real deliveries.

- **2026-12-31 — Workflow economics.** A frozen plan, a cost ledger, exact resampling, planning, safeguards and an ordered verdict give one checked savings report. Two reviews of the whole specification found ways to support a false saving, which five repairs closed. Only a host with an authenticated verifier can get a supporting verdict. Verified with synthetic data on macOS. No trial was run and no saving was measured.

- **2026-12-31 — Specification 058 archived.** Moved the [workflow economics pilot](../specs/completed/058-workflow-economics-pilot.md) to the completed archive after integration at `137d9749` and corrected its references. The offline golden suite still fails 43 of 323 tests on macOS, with and without this change.

- **2026-12-31 — Independent retrospective review.** A private chain of records proves that the critic judged before reading the explanation. One table gives the depth, and trials share one budget that never resets. Two reviews of the whole specification led to twelve approved issues, which three repair tasks closed. Verified with synthetic data on macOS. No real critic and no trial was run.

- **2026-12-31 — Specification 055 archived.** Moved the [independent retrospective review](../specs/completed/055-independent-retrospective-review.md) to the completed archive after integration at `fd5e355b` and corrected its references.
