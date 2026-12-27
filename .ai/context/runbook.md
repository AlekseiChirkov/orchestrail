# runbook.md — operational procedures for Orchestrail

## Purpose
How to validate, deploy, audit, and recover the workflow system. The `## Commands` keys
are read by `/atomic-execution-implement` and `/bugfix` for the automated verification step.

## Commands
test:      bash scripts/validate-contracts.sh
lint:      for f in scripts/*.sh hooks/*.sh tests/*.sh; do bash -n "$f" || exit 1; done; command -v shellcheck >/dev/null && shellcheck -S warning scripts/*.sh hooks/*.sh tests/*.sh || true
typecheck: (none — no standalone checker configured; focused acceptance checks mandatory Python annotations)
build:     bash scripts/sync.sh --from "$(pwd)"

Notes:
- On macOS, put the [host prerequisites](environment.md#host) on PATH before invoking
  these commands. GNU coreutils and a manual `TMPDIR` export are not needed; the entry
  points resolve `TMPDIR` to its physical path themselves. `bash scripts/run-tests.sh`
  requires Linux; elsewhere it exits 3 with `ERROR: Linux is required`.
- On macOS two cases of `python3 scripts/check-scoped-verification.py` skip with a stated host
  limitation, probed at run time and not inferred from the platform name: the case that needs a
  file name that is not valid UTF-8 (the file system rejects it) and the case that runs a copied
  shell without read permission (the host cannot execute it). The unmerged and unreadable path
  cases run on every host in a separate test. The finalization check suites resolve `TMPDIR` to
  its physical path themselves, so a symbolic-link temporary root such as `/var/folders` needs no
  manual export.
- `test:` is the `smoke`-level validating tool for this repository. A new contract check
  that fails before a change and passes after it is the RED test (`rules/contract-tdd.md`).
- `python3 scripts/delivery-session.py --provision --root <checkout> --spec <path> --base <branch>`
  creates, adopts or returns the worktree of a specification. The optional key
  `setup: <command>` in this section names the command that prepares a new worktree; this
  repository configures none. Run `python3 scripts/check-delivery-workspace.py` for the focused
  tests.
- `python3 scripts/delivery-session.py --cleanup --root <main checkout> --spec <path>` archives the
  evidence of a finished worktree and removes it. Fetch the base first. Run
  `python3 scripts/check-delivery-cleanup.py` for the focused tests.
- `python3 scripts/delivery-session.py --allocate <spec|adr|bugfix> --root <checkout> --slug <slug>`
  reserves the next number of one kind for all worktrees of the repository. An unused number
  leaves a gap. Keep a damaged reservation file and correct its content, because it can hold
  numbers that no file shows. When the main checkout cannot be located, reserve from it, or record
  its path with `git --git-dir=<git-common-dir> config core.worktree <path>`. When the file is full
  and no session of the repository is open, remove entries whose numbers are committed on the base.
  Run `python3 scripts/check-delivery-numbers.py` for the focused tests.
- A delivery session merges only while it holds the integration lock of its base: send
  `{"action":"acquire-integration"}`, repeat it after `wait_seconds` while `acquired` is false,
  fetch the base after it was acquired, and send `replan-merge` when the base moved. Run
  `python3 scripts/check-delivery-integration.py` for the focused tests.
- Changes of shared knowledge files are recorded in `<task>/knowledge-deltas.json`. In the worktree of
  a specification the Finalization command `render` applies them. For the status `conflicts`, get a reviewed
  replacement for each named change, check it with `render --dry-run`, and render again with
  `knowledge_delta_replacements` in the evidence. Run `python3 scripts/check-delivery-knowledge.py`
  and `python3 scripts/check-finalization-worktree.py` for the focused tests.
- If the first Finalization `prepare` in the worktree of a specification refuses with
  `knowledge-file-unusable`, `archive-collision` or `archive-link-broken`, correct the named file on the
  base branch, fetch, and run `prepare` again. For `protected-content-changed` or `requirements-changed`,
  restore the file on the base branch, or bring the home branch to the base tip and start from there.
  For a decision index, keep one table without blank lines between its rows and without text directly
  above or below it. After `prepare` succeeded, a correction on the base branch has no effect on this
  Finalization.
- If Finalization in the worktree of a specification stops with `protected-content-changed`,
  `requirements-changed` or `knowledge-content-changed` because Git converts line endings, add the rule
  `.ai/** -text` to `info/attributes` in the common Git directory. It applies to every worktree of the
  repository. Save any own changes below `.ai` first: Git must write the tracked files there again
  before the step is repeated. It is better to add the rule before the first `prepare`.
- The conflict `structure-unclear` names a line and a construct of a shared knowledge file. If the detail
  names a line that may show the heading, entry or row, or says that the change would make the file
  unclear, get a reviewed replacement for the change.
- `bash scripts/run-tests.sh` runs all tests, the validator included, within a 900 s ceiling
  (`### Run all tests` below); `test:` stays the validator alone.
- `build:` deploys to the current machine's harness directories. To produce reviewable
  provider artifacts without installing them, use
  `scripts/sync.sh --from <source-tree> --stage <empty-directory>`.
  Staging runs the required preflight and never refreshes consumer projects.
- `scripts/validate-task.sh <task-dir>` checks one task's artifacts; run it manually when working
  on a task under `.ai/tasks/`. Run `bash scripts/check-validate-task.sh` for focused
  quick and full execution regressions outside the frozen validator inventory.
- Focused hook suites use `scripts/validate-contracts.sh --hook-adapter-only`,
  `--hook-install-only`, `--hook-workflow-only`, `--hook-timing-only` and
  `--hook-shell-quality-only`. Runtime scenarios use disposable
  home/config/state/project/log roots rather than real user settings. The shell
  source contract uses syntax-only inspection, bounded named exceptions and
  fingerprinted unchanged baseline functions; it has no AST-Grep runtime dependency.
- `--git-rails-only` runs `tests/git-rails.sh`: the decision core and the hook entrypoint `hooks/git-rails.sh` end to end, in disposable repositories with isolated HOME/XDG and a Python-free PATH for the fast-path cases; about 4.5 min on the macOS host. The default validator run took 9 min 51 s there on 2026-12-25 with other work running (load average about 30); the target is at most 15 min. On the Linux reference host the default validator run took 459.0 s with four acceptance groups at a time and 666.9 s with one under CPython 3.12.16 when measured alone on the reference host (2026-12-04); run it with nothing else in parallel, because its fixtures bound single commands by 2 s and a loaded host can exceed that. The contract-version fixture runs only the startup part of a validator copy, never a nested full run. The git-rails hook uses bash; head, tr and sed only for its fast path (without them the core decides alone); Python 3.11+ for relevant commands.
- The registered git-rails entrypoint runs from this checkout and blocks on failure. Before checking out a revision without `hooks/git-rails.sh`, or before an earlier installer touches the receipt, run `bash scripts/install-hooks.sh uninstall` from the current checkout; otherwise every Bash call in every project is blocked until uninstall. Earlier installers refuse a receipt that holds PreToolUse or permission state.
- When `python3` resolves to a mise shim without a configured installed version,
  isolated-PATH fixtures cannot start Python and several suites fail. Use a
  verified system interpreter, e.g. `PATH=/usr/bin:/bin bash scripts/sync.sh
  --from <source-tree> --stage <empty-directory>`. Selecting an unknown mise
  version can start an installation; it is not required for verification.
- Run `python3 -I scripts/lint-instructions.py` directly for rule and workflow metadata,
  executable references, adapter and capability declarations, and the delivered name map.
  Run `python3 -I scripts/check-lint-instructions.py` and
  `python3 -I scripts/check-deploy-skills.py` for their isolated acceptance suites.
  All three are standalone under [ADR-0029](../adr/0029-task-011-instruction-contract-migration.md)
  and run outside the frozen validator and sync preflight.
- Run `bash scripts/measure-context.sh check --root .` to validate instruction loads,
  reference reachability, report citations and size budgets. Sync runs this check before
  writing provider artifacts. Run `python3 -I scripts/check-context-tiering.py` for the
  separate fixture suite. Use `measure --root . --workflow <name> --format json` with the
  launcher to inspect a workflow's mandatory and conditional closures by harness.
- Run `python3 scripts/check-delivery-state.py`, `python3 scripts/check-delivery-git.py`,
  `python3 scripts/check-delivery-closure.py`, `python3 scripts/check-delivery-host.py` and
  `python3 scripts/check-delivery-workflows.py` for the offline delivery checks.
  `python3 scripts/check-delivery-handoffs.py` joins the stage checks in a disposable repository.
- Run `for check in scripts/check-testing-*.py; do python3 -B "$check" || exit 1; done`
  for the standalone policy, decision, native evidence, candidate, pilot and packaging
  checks. Use a physical temporary directory for Git fixtures. If asynchronous global
  Git integrations write to disposable repositories after teardown starts, set
  `GIT_CONFIG_GLOBAL=/dev/null` for these fixtures only. See
  [Testing methods](../../docs/TESTING-METHODS.md) for the opt-in procedure.
- Run `python3 -I scripts/check-context-pack.py` after changes to the context helper,
  packet rules, dispatch or packet documentation. This standard-library Python 3.11+
  suite uses isolated offline fixtures. Run the full validator and deployment separately.
- `bash scripts/check-spec-draft.sh` pins the `/spec-draft` review contract (critic, round
  limit, rubric and threshold) in about 30 ms. It runs standalone, outside the frozen validator
  inventory, so run it after every change to `workflows/spec-draft.md`.
- `python3 scripts/check-repo-set.py` runs the multi-repository `/spec-run` acceptance suite
  (the read-only `scripts/repo-set.py` helper against disposable git repositories, plus the
  instruction contract) in a few seconds. It is standalone, outside the frozen validator
  inventory, so run it after every change to `scripts/repo-set.py`, `workflows/spec-run.md`,
  `contract-git-flow → ## Multi-repository runs` or the `## Repositories` state format.
- `python3 -I scripts/audit-instructions.py extract|verify|render` is the read-only audit tool
  for rules, workflows and harness adapters;
  `python3 -I scripts/audit-instructions.py verify --root . --report docs/audits/<date>-rules-workflows-audit.md`
  must print nothing in the delivery repository at the delivery commit of an audit. On a later
  tree or a clone it may print `inventory-stale` (audited files changed),
  `review-commit-unknown` (the reviewed commit is absent, for example after a squash merge),
  `spec09-unavailable` (no single `.ai/specs/09-*.md`, for example once spec 09 is archived),
  `amendment-invalid` or `amendment-target-unknown` (spec 09 edited) and `req21-invalid` (the
  discovery rule renamed or changed); these do not reopen the audit. `render --write`
  regenerates the report's generated region. `python3 -I scripts/check-audit-instructions.py` runs its acceptance suite
  against disposable fixture roots. Both are standalone, outside the frozen validator
  inventory; run the suite after every change to `scripts/audit-instructions.py`, with
  `MISE_PYTHON_VERSION` set as above.
- Run `git update-index --refresh` in the root before
  `python3 -I scripts/audit-instructions.py extract`. The tool's git reads apply neither
  the attributes of the tree nor the user's or the system's attributes file, so a Git LFS,
  `ident` or eol-converted file whose index stat data is stale can read as changed; the
  refresh records it as unchanged first. The refresh is an ordinary git command with the
  repository's own attributes and filters, so run it only in a repository you trust.
- `--state-tool-only` runs `tests/state-tool.py` (the state tool's acceptance suite, about 30 s) through `scripts/validate-contracts.sh`; the default run includes it as `test_state_tool_acceptance`.
- Optional model helpers use offline focused suites `--model-catalog-only`,
  `--model-selection-only` and `--model-plan-only` through `scripts/validate-contracts.sh`.
  `--model-workflow-only` runs catalog, selection, plan, workflow and unchanged general
  instruction suites together, including temporary installed-skill guidance fixtures and
  worker-role authorization. They use fictional disposable catalogs and never execute
  a model or refresh the web. The complete isolated CLI example is in docs/MODEL-CATALOG.md.
- Installer and offline timing engines require Python 3.11 or newer, using only the
  standard library. Timing also requires jq-backed producer lint. Native hooks retain
  Bash/jq/flock dependencies; saved-state uninstall does not require jq/flock.
- Run `python3 -I scripts/check-capture-output.py` after changes to the capture helper
  (`scripts/capture-output.sh`, `scripts/capture-output.py`), the capture-wrapper recognition
  in `hooks/git_rails.py`, `rules/contract-output.md`, the five workflows that cite it or
  the bounded tool output documentation. This standard-library Python 3.11+ suite uses
  isolated fixture repositories and reads the instruction files read-only; it takes about
  two minutes. Run it alone, not beside another heavy suite, when running it directly; the
  test runner runs it beside other units, where it takes about five minutes under full load.
  Run the full validator and deployment separately.

- Run `python3 -I scripts/check-scoped-verification.py` after changes to review preparation,
  check reuse, review records or their workflow consumers. It uses disposable repositories
  and runs on Python 3.11 or newer. The complete test runner also includes it.

- Run `python3 -I scripts/check-controller-step.py` for checkpoint command, Git interruption
  and workflow acceptance. Its fixtures run offline in temporary repositories. The
  standalone suite stays outside the default validator and sync preflight. For real
  recovery, preserve the task's `checkpoints/` journal, review the reported next action,
  and resume the current specification with the same branch and task.

## Local configuration

Keep machine settings under `~/.config/orchestrail/`. Export `ORCHESTRAIL_HOME`
to select the shared checkout for setup helpers and workflow helper resolution.
Setup and sync scripts default to the repository root (the parent of `scripts/`) when the source override is unset or empty;
`scripts/sync.sh --from <dir>` and `--from=<dir>` take precedence over the environment.
Export `ORCHESTRAIL_LOG_ROOT` to select a shared log store; unset or empty values
use the helper checkout's `logs/` directory. Inspect it without creating files with
`bash "$ORCHESTRAIL_HOME/scripts/log-step.sh" path`.
Keep private hygiene patterns outside the repository and set
`ORCHESTRAIL_HYGIENE_DENYLIST` to their local file. The default is
`$XDG_CONFIG_HOME/orchestrail/hygiene-patterns.txt` or
`~/.config/orchestrail/hygiene-patterns.txt`. The full suite reports exact scans as
`SKIP` when no local pattern file exists; `bash scripts/validate-contracts.sh --hygiene-only`
requires a configured file and fails closed.

## Procedures

### Worktree rollout and rollback

Before updating the source checkout, list registered projects, their direct repositories and
running delivery-session processes. Inspect `python3 scripts/delivery-session.py --locks --root <checkout>`
for each project. A shared gate alone is invisible to the listing. Wait for all sessions to
finish. Never terminate holders or remove locks. With owner approval update the source and
run `bash scripts/sync.sh`. Its `--deployment-gate` refuses busy projects with exit 4 even
with `--force`. Exit 3 signals active tasks, including linked checkouts. Staging remains isolated.
Check that a new session excludes deployment and a deployment excludes a new session in a
disposable registry. To roll back, finish or reconcile open deliveries, repeat the gate and
process checks, restore the previous source revision and sync again. Keep archived evidence.


### Manage derived context

Use `/context-pack [--refresh] [--check] [--task <task-directory>]` for the stable
pack. The command reference in [the operating manual](../../docs/USAGE.md#context-packs-and-role-packets)
covers helper inputs, exit codes, receipts and worktree handling. Set `ORCHESTRAIL_HOME`
to the source checkout so workflows can resolve the optional helper.

Set `ORCHESTRAIL_CONTEXT_PACKETS=off` to disable the helper and use the full bootstrap.
The generated stable pack is `<knowledge root>/context-pack.md`. The repository's
worktrees share immutable role packets in `<git-common-dir>/orchestrail-context/packets/`.

Operators manage packet retention. Resolve the Git common directory for the intended
repository and manually remove only `<git-common-dir>/orchestrail-context/packets/`
after every active worker and continuation has finished using its packets.
Later dispatches can rebuild packets from canonical knowledge or use direct loading.

### Manage captured output

Check-running workflows capture authorized checks through
`bash "$ORCHESTRAIL_HOME/scripts/capture-output.sh" run … -- <program> …` with the
resolved literal path (`contract-output → ## Capture`). Set
`ORCHESTRAIL_OUTPUT_CAPTURE=off` to stop capturing: `run` refuses with `disabled` before
launch and workflows run their checks through the native path, while `read` and `verify`
keep working on existing artifacts.

Artifacts live in `<git-common-dir>/orchestrail-output/`, shared by every worktree of the
repository and never shown by `git status`. In a linked worktree `<git-common-dir>` is the
main checkout's `.git`, so captures made from a scratch or orchestrated worktree land in the
primary checkout's `.git/orchestrail-output/` and survive removal of that worktree. The
helper never deletes an artifact. Operators
manage retention: resolve the Git common directory with
`git rev-parse --path-format=absolute --git-common-dir` and manually remove
`<git-common-dir>/orchestrail-output/` (or single artifact directories inside it) while no
task runs. Output references to removed artifacts then fail `verify` with
`artifact-missing`; they are evidence gaps, never a pass.

### Manage scoped verification

Set `ORCHESTRAIL_SCOPED_VERIFICATION=off` to use full review and run required checks through
the permitted capture or native path. A check with a known failed result remains a finding.
A check that cannot start, is killed or lacks usable completion evidence blocks the review.
Record the blocker and the `none — blocked` verification entry without a verdict. Preserve
the evidence and avoid replaying a possibly started check whose outcome is unavailable.

Resolve the Git common directory with `git rev-parse --path-format=absolute --git-common-dir`.
Receipts and direct output are stored in `<git-common-dir>/orchestrail-verification/`, shared
by linked worktrees. Review records and drafts are stored in `<task>/verification/` and ignored
by Git. Remove either directory manually while no review is running, after retaining evidence
needed for an audit. A missing receipt or output prevents reuse, and a missing review record
forces full review. For delegated output, manage its separate store as described above.

### Run all tests

`bash scripts/run-tests.sh` runs every unit of `scripts/test-set.json` exactly once: the
default contract validator, the offline golden suite, every standalone suite under
`scripts/check-*` (including `scripts/check-inventory-amendment.py`, the frozen-inventory
amendment suite, and `scripts/check-knowledge-inventory.py`, the knowledge inventory
resolution suite, which had no documented command before), the instruction checker, the
instruction meter's `check` and the runner's own suite. `--list` prints the units. The
`test:` key above and the sync preflight stay on the contract validator. Options, exit
codes and the coverage procedures are in
[repository scripts](../../scripts/README.md#test-runner).

**Ceiling.** A full run (no `--only`) in parallel mode at default jobs (the usable CPUs) on a
reference host, a Linux x86-64 machine with at least 8 usable CPUs and 14,336 MiB
`MemTotal`, must finish within 900 s of wall time. The verdict in the summary and the report:

- `within`: at most 810 s.
- `within-margin-warning`: above 810 s and at most 900 s; stderr `CEILING MARGIN: <wall>s of 900s`.
- `exceeded`: above 900 s on a quiet host; stderr `CEILING EXCEEDED: <wall>s > 900s`, and exit 4
  when every unit passed and coverage holds.
- `exceeded-busy`: above 900 s on a busy host; stderr
  `CEILING WARNING: <wall>s > 900s on a busy host`; the exit code depends only on the units
  and coverage.
- `not-enforced` (`sequential-fallback`): a `--sequential` run or any run with an
  effective job count of 1 (`--jobs 1`, `ORCHESTRAIL_TEST_JOBS=1` or a host with one usable CPU).
- `not-applicable`: an interrupted run, a partial selection, a `jobs-override` (a `--jobs` or
  `ORCHESTRAIL_TEST_JOBS` value above 1), a host below the reference, or a suspend during the run.

A quiet host has a one-minute load average of at most 1.00 and at least 6,144 MiB
`MemAvailable` at the start, and no other contract validator, golden suite, standalone
suite or test run at the start or while units run; any other reference host is busy.

**Reference interpreters.** The ceiling binds CPython 3.12.16 and the system CPython 3.14
(`/usr/bin/python3.14`), each measured in its own run. Each runs from a virtual environment
holding `pytest`, whose interpreter `ORCHESTRAIL_TEST_PYTHON` names (an absolute path;
unset, `python3` on `PATH`):

```bash
MISE_PYTHON_VERSION=3.12.16 python3 -m venv <dir> && <dir>/bin/pip install pytest
/usr/bin/python3.14 -m venv --without-pip <dir> && <other dir>/bin/pip --python <dir>/bin/python install pytest
```

The system 3.14 has no `ensurepip`, so another environment's pip fills it. The
[golden-run manual](../../docs/GOLDEN-RUNS.md#offline-suite-and-pytest-provisioning) gives
the same procedures. Create the environments before any measured run.

**Measurement procedure.**

1. Check out the revision in a fresh worktree with a clean tree and remove every
   `__pycache__` directory below it (cold start).
2. Wait for a quiet host: load at most 1.00, at least 6,144 MiB available, no other suite.
3. Run `MISE_PYTHON_VERSION=3.12.16 ORCHESTRAIL_TEST_PYTHON=<3.12.16 dir>/bin/python /usr/bin/time -v bash scripts/run-tests.sh`,
   then, as a separate run with `MISE_PYTHON_VERSION` unset,
   `ORCHESTRAIL_TEST_PYTHON=<3.14 dir>/bin/python /usr/bin/time -v bash scripts/run-tests.sh`.
   Never run the two at once.
4. A run qualifies when its report shows a full parallel run at default jobs with
   `host.reference`, `host.quiet` and `host.cold_start` true, test conditions equal to the
   coverage baseline's, no suspend and no interruption. Acceptance needs three consecutive
   qualifying runs per interpreter, each exiting 0 with verdict `within` or
   `within-margin-warning`, no coverage violation and a `/usr/bin/time -v` elapsed time of at
   most 15:00.00. Record every attempt, qualifying or not.

**Measured.** The acceptance series at default jobs (8) on a quiet reference host took
665.8, 757.1 and 756.6 s under CPython 3.12.16 and 751.3, 750.5 and 681.5 s under CPython 3.14,
verdict `within`, every unit passed and no coverage violation (2026-12-04, recorded in
[the test suite acceptance](../../docs/analysis/2026-12-04-test-suite-acceptance.md)). The
contract validator is the critical path. The sequential fallback of the same test set took
2188.9 s (CPython 3.12.16) and 2252.5 s (3.14) at the coverage baseline's revision.

**Sequential fallback.** `bash scripts/run-tests.sh --sequential`, and any run whose
effective job count is 1 (`--jobs 1`, `ORCHESTRAIL_TEST_JOBS=1` or one usable CPU), runs the
units one at a time in test-set order without shards and passes `ORCHESTRAIL_TEST_JOBS=1` to
the validator; it prints `CEILING NOT ENFORCED: sequential fallback` before the first unit
and after the summary. It is the rollback mode.
`ORCHESTRAIL_TEST_JOBS=1 bash scripts/validate-contracts.sh` runs the validator's acceptance
groups one at a time in its own shell.

**Coverage.** Every full run compares itself with `scripts/test-coverage-baseline.json` and
exits 6 when every unit passed but a test, count or pass is missing. A failing unit keeps the
run directory, and the summary prints its last 60 lines.

### Verify bounded local repair

Run `python3 -I scripts/check-repair-episode.py` offline with Python 3.11+ and Git. Run `python3 -I scripts/check-lint-instructions.py` for the source and deployment inventories. Neither suite requires a paid worker.

By default a failed leaf review stops the run. To opt in, pass `--repair-policy bounded-local` to `/spec-run`. Use `--dry-run` to inspect activation. The optional owner file is `$XDG_CONFIG_HOME/orchestrail/repair-policy.json`, falling back to `~/.config/orchestrail/repair-policy.json` for an empty or unset config root. Without an owner entry there is no escalation.

Set `ORCHESTRAIL_REPAIR_POLICY=off` to pause repair. Keep the ledger and private records. Restore the original policy bytes or recorded absence and use the same flag with the switch unset or `on` to resume. Investigate mismatched ownership or tracked changes before retrying.

### Verify model selection

Run `bash scripts/validate-contracts.sh --model-workflow-only` for offline checks across both providers. Use `--workflow-lookup` on the catalog CLI to inspect the snapshot and the previous refresh outcome. Network refresh requires explicit permission. For an interrupted write, recover through the original delivery session or the standalone writer, then read both artifacts. A pending dispatch requires independent execution evidence before reconciliation. See [the catalog guide](../../docs/MODEL-CATALOG.md).

### Refresh generated references

Run `python3 -I scripts/gen-docs.py --write` after changing workflow metadata, rule
vocabularies, adapter headers, the shared core or capability declarations. Check the
diff and run `python3 -I scripts/gen-docs.py --check`. Sync requires this check before
the context meter. Keep the selected source stable throughout sync.

After interruption, retry `--write`. An active lock is released by its writer. For an
ownership conflict, save local edits and move intended changes to canonical sources
before using `--write --force`. Inspect unexpected temporary files separately.
Run `python3 -I scripts/check-gen-docs.py` for the standalone fixture suite.

### Install or update a profile

Use `bash scripts/install.sh --dry-run` to inspect existing provider targets. Pass
`--harness claude` or `--harness codex` to include a missing provider. Repeat the
command without `--dry-run` to apply it. Review every conflicting file before adding
`--adopt`. `--force` bypasses the active-consumer check only.

From a project root run `bash /path/to/orchestrail/scripts/setup-new-project.sh
--profile python-fastapi` for project standards. Reapply to upgrade or select a
different profile to switch. A local edit and an upstream change to the same file
require review. Omitting the option leaves the selection unchanged. Run
`python3 -I scripts/check-install.py` for the isolated acceptance suite.

### Deploy a change

After successful deployment, sync attempts offline catalog initialization. For a warning, check directory permissions and run `python3 -IB scripts/model-catalog.py --initialize`. Existing files are preserved. Inspect invalid files before deciding how to recover them.

1. `bash scripts/validate-contracts.sh` — must report 0 failed.
2. `bash scripts/sync.sh` (or `scripts/sync.sh --from <dir>`). Sync validates the source,
   deploys managed files to the declared Claude Code and Codex targets, and refreshes
   existing skill-link directories in eligible projects from the registry at
   `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/projects`. Active consumers defer
   global changes. `--force` overrides that deferment and the active-project skip.
   Ownership checks, input validation and the deployment lock still apply.
   Sync looks for active consumers before its checks and again before writing.
   After an interrupted or deferred sync, `--reuse-validation` skips the contract
   validator when it passed in a sync of the same unchanged inputs within 24 hours.
   Sync verifies the CodeGraph helper source before hook installation and checks
   it again when assembling managed instructions. Choose a durable source
   checkout because the generated instructions retain its absolute address.
3. Check the target paths printed by sync and confirm `/discovery` is available.
4. Restart open sessions to load the refreshed global instructions.
   Fresh sessions prepare CodeGraph when eligible project work begins.

### Add a workflow
1. Create `workflows/<name>.md` following `.ai/principles/coding.md → Workflow file shape`.
2. Require the workflow basename to differ from every rule basename. Check the workflow
   name and installed skill prefixes before adding it.
3. Add its row to `docs/USAGE.md → ## 7` and `## 9`, and to `docs/PIPELINE.md` if it is a pipeline step.
4. If it writes a `state.md` section, add a "has writer" check to `scripts/validate-contracts.sh`
   group 1 and list the section in the Protected Sections Contract if `/compress-state`
   must preserve it.
5. If it is an orchestrator, add run-log calls per `rules/contract-run-log.md`.
6. Deploy.

### Add or change a rule
1. Write and observe a failing check before editing the rule. Follow
   [Changing a contract](../principles/coding.md#changing-a-contract) for the
   standalone check and frozen validator inventory policy.
2. Edit the rule. Keep vocabulary on anchored definition lines.
3. Grep `workflows/ rules/ docs/ templates/` for every reader of the
   changed text; update them.
4. For an essential policy, update its summary in the applicable harness always-on
   source. Sync assembles each source with that harness’s capability declaration and
   hook installation result.
5. Update the rule inventory in `docs/USAGE.md`. Sync installs top-level rules as
   prefixed skills and refreshes registered project links through the harness declarations.
6. Record an ADR if a format, stop, or mode override changed. Deploy.

### Change a canonical status format
Follow `.ai/principles/coding.md → Changing a contract`. Additionally:
- Add the backward-compatibility sentence for readers in `contract-phases`.
- Update `scripts/validate-task.sh` so existing task directories in other repositories still pass
  (or are reported as legacy, not failed).
- Update `compress-state.md` if the field is protected.

### Run the independent audit
1. Open a fresh agent session in this directory.
2. Paste `docs/audits/AUDIT-PROMPT.md` (everything below its first rule).
3. The auditor writes a report file only; it must not edit anything or run `scripts/sync.sh`.
4. Turn findings into a spec in `.ai/specs/` (the 2026-07 example is `docs/audits/2026-07-21-logic-audit-fixes.md`).

### Run a retro
1. `ls logs/runs/*.jsonl | wc -l` — below 5 the findings are anecdotes.
2. `/retro [--since <date>] [--pipeline <name>]` in an agent session. Requires `jq`;
   exact interval analysis additionally uses Python 3.11+. The offline timing helper
   accepts only explicitly selected files and never discovers or repairs history.
3. The report lands in `logs/retro-<date>.md`. Findings that name a file become specs.
4. `bash scripts/log-step.sh active` lists runs never closed with `run-end`.

### Initialize a consumer project
1. `cd <project>`; `bash <orchestrail>/scripts/setup-new-project.sh`. New project guidance
   points to the seeded `.ai/roadmap.md`. Finalization accepts an existing `docs/ROADMAP.md`
   or `.ai/memory/roadmap.md` as the project's roadmap inventory path.
2. Fill `.ai/context/runbook.md → ## Commands` (`test:` is required — `/atomic-execution-tests` stops
   without it), `CLAUDE.md → ## Standards`, `AGENTS.md → ## Project Context` and `## Commands`.
3. For an existing codebase run `/onboard-legacy-project` once.
4. Multi-repo: `scripts/setup-umbrella.sh` at the root first, then `scripts/setup-all-repos.sh` or
   `scripts/setup-new-project.sh` per service.
   One shared spec in a root that is not a git repository runs across its repositories with
   `/spec-run .ai/specs/<spec>.md --repo <directory>=<base-branch> …` from that root
   (`contract-git-flow → ## Multi-repository runs`); start with `--dry-run`.
5. Respect repository-owned tracking policy. New consumers keep `.ai/` ignored by default; existing tracked knowledge is preserved and is not a preflight failure.
6. A consumer that tracks `.ai/` gets the two state-tool ignore entries by adding `.state-tool.lock` and `.state.md.*.tmp` to its `.gitignore` by hand, or by rerunning `scripts/setup-new-project.sh`, which appends both and skips its `.ai/` entry where files under `.ai/` are tracked.

### Recover from a bad deploy
- Fix the canonical source and preview the same installation. Review `user-modified`
  and `foreign-target` findings before adopting. Restore damaged backups from a trusted
  local copy. A `target-changed` finding during recovery identifies an unexpected image.
  Preserve that file and the journal, compare with the recorded previous and next
  images, and retry after restoring a proven image. Leave lock files in place.
- For `legacy-journal-present`, finish recovery with the checkout that wrote that journal
  before migrating to the current installer.
- If a workflow skill shadows a rule skill (or vice versa), check that `rule-` prefixes
  are present: `ls -d ~/.claude/skills/rule-* | wc -l` must equal the count of `rules/*.md`.
- A project-local directory at `.claude/skills/<name>` can shadow the global skill. Sync
  preserves existing directories. Review the local contents before restoring the skill link.

### Deployment rollback

For an earlier checkout supporting the same ownership schema, preview its installer
and apply the ordinary upgrade rules. Before returning to an older deployment engine
that cannot read the ownership manifest, run `bash scripts/install.sh --uninstall
--dry-run`, then `bash scripts/install.sh --uninstall`. Resolve retained claims.
Confirm both `install-manifest.json` and `install-journal.json` are absent under
`${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail` before deploying the old checkout.
An older writer may assume permission to replace files when its own manifests are absent.

Consumer task history stays intact through rollback and re-delivery.

### Instruction-tiering rollback

Revert the delivery with ordinary commits and run sync from the restored source. Its
ownership manifest allows the deployer to remove unchanged installed `ref-` skills whose
sources disappeared. Review any edited reference that sync preserves and reports.
Workflows with missing or invalid load declarations use the full top-level rule and
principle set when invoked. Preserve task history, state and existing evidence records.

### Recover a task whose state is corrupt
1. `bash scripts/validate-task.sh <task-dir>` — read every `[FAIL]`.
2. Repair the `## Subtask Progress` block by hand to the canonical format
   (`contract-phases → ## Canonical Status Formats`); never delete `base_commit`, `commits`,
   `notes:`, or `tdd:` lines.
3. Re-run the same phase command; Guards will find the resume point.
4. Under `/spec-run`, Step 0 reconciles recorded branches against git; if a branch tip
   moved, decide by hand whether to reset the recorded `commits:` or the branch.

### Verify finalization changes without deploying
1. Run `/usr/bin/python3 scripts/check-phase-finalize.py`,
   `/usr/bin/python3 scripts/check-finalization-safety.py` and
   `/usr/bin/python3 scripts/check-finalization-workflow.py` sequentially.
   These standalone suites remain outside the frozen validator inventory; sync
   requires all three in addition to its complete existing preflight.
2. Complete independent scenario and cross-file contract review. Preserve actual
   failed attempts and recovered errors; a later pass does not erase them.
3. Follow the nested source-guard maintenance procedure in
   `tests/fixtures/validator-runtime/README.md` when reviewed dependencies change.
   Never expand its exceptions without inspecting the affected callsites.
4. Run `PATH=/usr/bin:/bin bash scripts/sync.sh --from <source-tree>
   --stage <empty-directory>` with no competing heavy checks. This performs the
   mandatory full validator and generates all provider artifacts.
5. Compare staged workflows, prefixed rules, principles and capability-appended
   global instructions with their canonical source. Retain the source revision,
   actual results and optional-tool limitations in task evidence.

### Continue a merge that stopped
- `integration-lock-timeout` names the holder. Let that run finish or end its session, then resume.
  Do not delete the lock file; the kernel frees the lock when the holder exits.
- `base-moving`: the base invalidated three candidate checks, before or after the first plan, or moved
  over the closure paths after three rebuilds. Resume when it is quieter; the count starts again.
- A closure that stopped: send `{"action":"closure-step"}` and run the `command` of the answer exactly as
  given. Then ask again. Do not repeat an old command, because the next answer contains only what is still
  open. Without a `command`, do the session action of the step. After `publish`, find or open the pull
  request and send `plan-closure`; after `close`, send `accept-superseded-closure`.
- `changes that are not part of the closure are in the checkout`: somebody changed the named files. Run the
  commands of the message; it names them only where no text is lost. Where it says that no commit holds a
  text, save the file and its staged text (`git show :<path>`) elsewhere first. Then run
  `git restore --source=<tree> --staged --worktree -- <path>` with the tree of the message for a path of the
  closure, `git restore --source=HEAD --staged --worktree -- <path>` for another tracked file, or
  `git restore --staged -- <path>` for an added file. Move a file away when the message says so, also a file
  or a link that stands in place of a directory. Ask again.
- `the checkout is at … and not at the parent … of the first closure`: somebody or a hook made another
  commit. Run the commands of the message in their order and ask again. The commit keeps a name, and no file
  changes. A file that a hook changed is named next, with the command that restores it. Correct the hook
  before the next commit, or it changes the file again.
- `the closure branch … is not the expected commit`: rename it with the command of the message and ask again;
  the step `create` follows. For a branch with a recorded commit, also run the `git branch <branch> <commit>`
  of the message.
- `create` or `switch` fails because Git would overwrite an untracked file: the target commit tracks its
  path. Move the file away and ask again.
- `these files of the closure have no Git object and are not as Finalization wrote them`: an earlier version
  began the closure, or Git removed the unreferenced objects, and the named files changed since then. Restore
  their text and mode by hand to what Finalization wrote and repeat the request. It stores intact files again
  by itself.
- `the tree … of the closure is no Git object`: Git removed the unreferenced objects after the reservation.
  Repeating the request does not store them. Restore the named files by hand to the text that Finalization
  wrote.
- `no branch, tag or remote-tracking branch reaches the commit … of the detached checkout`: somebody committed while no branch was checked out.
  Run the `git branch <new name> <commit>` of the message and ask again. The step then continues.
- `the superseded closure pull request … is not shown as closed with the recorded head`: when it is still
  open, close it and send its new state. When its head changed, somebody pushed to its branch and the record
  cannot be completed. Check that commit, close the open closure pull requests and abandon the record as
  described below.
- The reviewer rejects a rebuilt closure: send `rebuild-closure` with the fetched tip and the complete list
  of `replacements`, each new one with 64 zeros as `subject`. Give the reviewer the text in `previews`, then
  repeat the request with its `sha256` as `subject` and continue with `closure-step`.
- `the closure pull request … is already merged` or `the archived files are already on the base with equal
  contents`: somebody merged it without the delivery, and the record
  cannot be completed. Check the shared knowledge files and the archived files on the base, correct them with
  an ordinary change, close a rebuilt closure pull request that is still open, and abandon the record as
  described below. The record then keeps the stage `closure` and blocks no other delivery. The worktree, its
  workspace record in state `ready`, the home branch and the closure branches stay. Closure files that were
  not committed are still staged there.
- `finish the candidate check … before the integration lock is acquired`: send `finish` for the open
  check, with `complete` false if its run was dropped, then repeat `acquire-integration`.
- `ledger-busy`: another session is storing its request. Repeat the request.
- `awaiting-candidate` in the intent: the merge is on the base. Resume, run the candidate check with
  the recorded `target_tip`, then repeat `reconcile-publication` with the same observation.
- `merged-candidate-failed`: a complete run on the merged tree failed, also by an import error or
  another exception. Repeat the check on the same tree after an environment failure, or
  abandon the record as described below and deliver a fix or revert as a new run.
- A check of a merged tree that ends with exit code 4 and no report is only refused. Read the output
  of the runner: correct a wrong command line and repeat the check. If `conftest.py` cannot be
  imported, the merged tree is broken; treat it like `merged-candidate-failed`. Delete an older
  report file before each run.

### Remove a finished worktree
Run the cleanup call. With `removed: true`, delete the home branch with `home_branch_command` when you
no longer need it. Otherwise the worktree is complete and `reasons` says what to do:

| Reason | What to do |
|---|---|
| `changed path`, `untracked path`, `index hides tracked path` | Commit and merge the file, move it away or restore it. After a removal that Git left half done, restore the deleted files. |
| `unknown ignored path` | Move the file away, or add its directory name with `git config --add orchestrail.disposablePath <name>` when it can always be deleted. |
| `evidence that is no regular file` | Replace the link by its content or remove it. |
| `evidence changed after it was archived` | Something still writes in the worktree. End it and repeat; the next cleanup makes a new archive. |
| `has commits that origin/<base>, as last fetched, lacks` | Fetch and repeat. If the commits are still named, merge them or keep the worktree. |
| `only the HEAD log of the worktree names the commit` | Run the named `git branch <new name> <commit>` to keep the commit, then repeat. The branch stays after the removal. |
| `a path that Git does not list` | Move the file or repository elsewhere, or delete it. |
| `a directory that cannot be read`, `a path that cannot be read` | Correct its permissions and repeat. |
| `the worktree uses a submodule`, `holds repositories of submodules` | Push or save the commits of the submodule, then remove the worktree yourself; Git does not remove it without force. |
| `refs/… has commits that …`, `MERGE_AUTOSTASH has commits that …` | Keep the commit with `git branch <new name> <commit>`, then delete the reference in the worktree with `git update-ref -d <name>`. |
| `only the reference <name> of the worktree names the …` | Save the object under a shared reference, then delete this one. |
| `the HEAD log of the worktree cannot be read` | Correct the permissions of the log and repeat. |
| `a file with text that its filter hides from Git`, `a file with a filter that cannot be compared` | Save the file elsewhere and restore it, or correct the filter. |
| `the closure of the delivery is not confirmed` | Resume the delivery and finish it, or abandon it. |
| `no delivery confirms a closure` | Repeat with `--without-delivery` when the work is merged or was never started. |
| `the closure <commit> is not on origin/<base>` | Fetch and repeat. If it is still missing, the base was rewound; compare both tips. |
| `was adopted` | The run did not create this worktree. Remove it yourself. |
| `is registered at another path` | Move it back with `git worktree move`. |
| `the path is no registered worktree` | Check the directory; it belongs to something else or its registration is lost. |
| `the directory is missing and no archive holds its evidence` | Bring it back, or create it again with `--provision --recreate <path>` and repeat. |
| `registration … is locked`, `unfinished Git operation` | Unlock it, or finish or abort the operation. |
| `the scoped records stay in the archive` | The named archive was changed. Compare it with its `manifest.json`; until then the hook asks before planned deletions. |

`worktree-busy` or `spec-busy`: end the named session and repeat. `is ahead of the clock`: correct the
clock and repeat.

When somebody else merged the closure with a squash:
1. Abandon the delivery as described below.
2. Compare the archived task and specification files of the closure branch with the fetched base.
3. If they are equal, switch the worktree to its home branch.
4. Delete the closure branches under the usual approval rule, because their commits never reach the base.
5. Repeat the cleanup with `--without-delivery`.

After a merge commit instead of a squash, steps 2 to 4 are not needed.

### Recover or abandon a blocked delivery
A new delivery refused with an unresolved prior record names its first blocker.
1. List blockers read-only: `python3 scripts/delivery-session.py --root <repo> --inspect`,
   then send `{"action":"blockers"}`. Each row shows identity, stage, intent, pending
   provider effects, record digest and file name (the record key is the file stem).
2. Open a recovery session for one record, holding stdin open for the whole procedure:
   `python3 scripts/delivery-session.py --root <repo> --recover <key> --spec <requested spec>
   --origin <url> --target-tip <tip> --repository-id <id> [--base <branch>] [--run <id>]`.
   Another writer holding the lease refuses the session; wait or end it.
3. Recover when the pull requests were integrated outside the controller: send
   `{"action":"recover","authorization":{"action":"recover","record":<key>,"record_digest":<digest>},
   "observations":[<provider pull request observations>],"live_tip":<target tip>[,"spec_current":<archived path>]}`.
   The authorization is given by you live in this session; nothing stored counts. Success
   reports `integrated` or `resolved` with a continuation; a gap reports `blocked` with the
   unmet evidence and changes nothing about a moved spec. Resume the original gates with
   `--resume --spec <current spec path>` and finish finalization and closure.
4. Abandon only when recovery is impossible and no provider outcome is uncertain: send
   `{"action":"abandon","authorization":{...,"reason":<text>},"confirmation":{"action":"abandon",
   "record_digest":<digest>,"reason":<text>},"evidence":{"references":[...],"gaps":[...]}}`.
   Never put credentials in the reason or evidence. The record keeps its stage, is never
   complete and stays on disk. A retry before it persisted needs a fresh confirmation.
5. Send `{"action":"recheck"}`. It lists remaining blockers and repeats the preflight of the
   requested delivery; continue only on `continue`. A later delivery of an abandoned spec
   needs a new `--run`.
6. When the provider outcome is unknown (pending provider effect, no authoritative
   observation, provider unavailable): abandonment is refused and nothing overlapping runs.
   Obtain an authoritative observation from the provider (merged, open or closed) and
   recover with it, or, for an effect the provider confirms was never applied, recover with `"outcome":"transient-no-effect"`; never
   edit the record by hand.

### Close a merged consumer task
Use `/finalization <task-directory|spec-path> --dry-run` for a read-only plan,
then the same invocation without `--dry-run` for the entire finalization.
Cleanup is mandatory and the ordinary invocation authorizes only the resolved
task's proven resources. Rerun the same command after resolving a blocker; the
versioned journal resumes unfinished work, including an original path after
archival. Finalization never merges PRs, commits knowledge or authorizes deployment.
Keep untracked umbrella knowledge local; never stage it in a participating child
repository. Missing required deployment evidence leaves task closure incomplete.

## Sequential standalone checks

Run `bash scripts/run-standalone-suites.sh` with Python 3.11+, Bash 5.1+, Git,
jq and flock. Supply file names such as `check-testing-report.py` to select
suites. Use `--timeout SECONDS` to replace each default limit of four times
its registered timeout. Each result links to its private log. A failure
does not prevent the remaining suites from running.

Review [host limitations by case](../../docs/analysis/2026-12-27-standalone-suite-skips.md).
Probes cover rejection of non-UTF-8 names, excessive path length, absent CPU
affinity support and the Linux-only runner's explicit exit 3. Usage and
platform-refusal tests still apply. Each approved skip requires the listed failure on the current host. Treat a new Linux skip as a coverage regression.

Other standalone cases can also skip on macOS. Match the reason in the suite
log to the operation under test before investigating a failure.

| Operation | Why the case can skip |
|---|---|
| File names and lookup | The volume rejects non-UTF-8 names or deep paths. Case-only spellings can refer to the same file or to two files. Each case requires one of those behaviors. |
| File permissions | A case needs Linux directory permissions without root bypass. Other cases require read restrictions to apply to the current user, execution without read access, or access to a known file through a search-only directory. |
| Capture and device I/O | Peak memory checks use Linux resource usage accounting. Unnamed files need both `O_TMPFILE` and file system support. Device tests require the specific facility they exercise, such as `/dev/fd`, `/dev/full` or a character device at `/dev/null`. |
| Runner and process controls | The Linux runner refuses the platform, process identity needs `/proc/self/stat`, or CPU affinity is unavailable. Scheduling cases may require two or three usable CPUs, `systemd-run` and a working user scope with a CPU quota. |
| Git behavior | Tests for ignored environment configuration need Git before 2.31. Tests for ignored or honored attribute sources run on opposite sides of Git 2.41. The overlong attribute case needs Git 2.31 or later without the attribute line limit. The missing partial-clone object case needs Git 2.45 or later. |
| Locale and tools | A requested locale may be absent. Direct suite invocations can also skip when Git, jq or flock is missing. The standalone command checks these prerequisites before starting any suite. |
