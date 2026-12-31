# architecture.md — current snapshot of the workflow system

## Purpose
Describes Orchestrail as it exists now: the layers of markdown, how they are
deployed into agent harnesses, how a task flows through them, and the contracts that
hold the files together. Updated only when a layer, a deployment target, or a contract
surface changes.

## Overview

Orchestrail is a **file-based specification of an AI-assisted SDLC**. Core workflow
behaviour lives in instructions that Claude Code and Codex read and follow. The
repository is the source of truth for validation, deployment and telemetry.
`scripts/sync.sh` installs global instructions and skills at the paths declared by
each harness. `scripts/setup-new-project.sh` seeds `CLAUDE.md`, `AGENTS.md` and a
`.ai/` knowledge base, registers the project and adds available skill links.
Development runs through
Discovery, Execution and Validation. Delivery checks the recorded contract, verification,
knowledge inventory and live PR heads before requesting review. After owner-controlled
integration, a separately invoked Finalization closes the task with safe cleanup and archival. Progress
is persisted in the target project's `.ai/tasks/…/state.md`; ordinary runs attempt
best-effort telemetry to the central store that `/retro` reads, while dry-run emits none.

Current inventory: 48 workflows, 104 rules, 2 principles, 22 shell and 239 Python files
(shell and Python counts are top-level files under `scripts/`). The rule count covers
top-level contracts. `rules/reference/` adds 2 reference files. Including the nested
audit runner gives 23 shell scripts. Automated consistency and smoke checks cover the layers.

## Components

### Layer 1 — `rules/` (rule skills)
The deployment engine installs these policies as skills under the mandatory `rule-`
prefix. The `load` field declares `always` or `on-demand`. Each harness always-on file
summarizes essential policies. Rule and workflow stems are disjoint. Key files:

| File | Owns |
|---|---|
| `contract-phases.md` | Canonical Status Formats and phase vocabulary. Scoped contracts hold phase controls, execution modes and flow tiers. |
| `contract-state-files.md` | Protected Sections Contract and the index of scoped state, task description, specification phase and memory contracts. |
| `contract-context.md` | Optional packet consumption, receipts, self-service expansion, context epochs, design-basis handling and trust. Installed as `rule-contract-context` by the existing deployment engine. |
| `protocol-autonomous-decision.md` and `protocol-subtask-classifier.md` | decision scoring, subtask classification, tripwire and decomposition rules |
| `contract-repair.md` | On-demand bounded repair, evidence, dispatch and stop conditions for sequential leaf reviews. |
| `contract-tdd.md` | Test-first core and links to the test-level gate, frozen RED set, GREEN lifecycle and characterization contracts. |
| `contract-git-flow.md` | Git safety rails and their enforcement values. Scoped Git contracts own preflight, stacked branches, commit requirements, publication and finalization. |
| `contract-orchestration.md` | Strict sequential execution. `contract-orchestration-roles.md` owns role boundaries and `contract-orchestration-state.md` owns shared writes. |
| `contract-quick-flow.md` | On-demand quick-flow guidance, with the gate, inline verification and promotion in their own scoped files. |
| `contract-run-log.md` | Never-block rule, privacy and runtime vocabulary. Scoped rules own write handling, receipt-confirmed routing and exact intervals. Unobserved prompt boundaries remain approximate. |
| `contract-language.md` | English in every project file |
| `contract-output.md` | On-demand bounded tool output: when to capture a check, how to read the preview and how to cite and verify its output reference. Cited with section-selected mandatory loads by the five check-running workflows. |
| `bootstrap-*.md` | per-phase context and behavior load order |
| `protocol-*-conduct.md` and `procedure-blocker-reconciliation.md` | relocated phase behavior and atomic blocker reconciliation |

`rules/reference/` holds on-demand background material installed as owned `ref-` skills.
Top-level rules hold workflow obligations. `scripts/measure-context.sh` launches the
read-only meter in `scripts/measure-context.py`. It checks declared loads and budgets,
measures whole-file and exact-section instruction closures for each harness, compares
clean revision-bound measurements, and checks a migration obligation map against its
baseline. Sync checks the source after its existing preflight and before provider writes.

### Layer 2 — `principles/` (engineering standards, 2 files)
The neutral core consists of `code-quality.md` and `testing-standards.md`, deployed
as `principle-*` skills. Project-only stack standards live in `profiles/python-fastapi/`.
`testing-standards` defines test style. `rules/contract-tdd.md` defines the test process.

### Layer 3 — `workflows/` (slash commands)

```
Orchestrators        discovery  execution  validation
Autonomous delivery  deliver-spec
Post-integration     finalization (separate invocation, no public children)
Atomic orchestrators atomic-execution  atomic-validation  composite-validation
Discovery children   discovery-analyze → discovery-decompose → (discovery-select-model) → discovery-design → discovery-finalize → discovery-archive
Execution children   execution-execute → execution-finalize
Optional repair      atomic-execution-repair
Atomic children      atomic-execution-tests → atomic-execution-implement → atomic-execution-finalize ; atomic-validation-check → atomic-validation-propose → atomic-validation-close
Validation children  validation-contract → validation-review → validation-issues → validation-create-fixes (→ validation-classify-fixes) → validation-execute-fixes → validation-finalize
Orchestrated mode    spec-run, restack
Testing methods      test-method-select, test-method-review, test-method-evidence, test-method-pilot
Entry points         spec-draft, bugfix, onboard-legacy-project, adr-new, spec-sync
Utilities            context-pack, compress-state, retro, suggest-commit-message, suggest-pr-description, suggest-commit-pr
Reference            docs/PIPELINE.md (documentation)
```

Every executable workflow declares a front-matter `description:`, `phase:` and `step:`
and carries an `Invocation:` line and a
`## Guard` section (detects completed work, asks before overwriting), numbered steps,
explicit `**stop**` points, and a report line. Children are callable standalone and must
run the full Context Bootstrap when they are.

### Layer 4 — `templates/`
`.ai/` skeleton (seeded into projects, never overwrites), `.ai-umbrella/` (multi-repo
root), `AGENTS.md` (Codex, per project), `subtask-description.md` and `spec.md`
(reference skeletons).

### Harness adapters

Each model harness declares its targets in `harness/<name>/deploy.env`.
`harness/claude/always-on.md` supplies `~/.claude/CLAUDE.md` and
`harness/codex/always-on.md` supplies `~/.codex/AGENTS.md`. `scripts/gen-docs.py` combines each header, the shared core and
`capabilities.md`. It renders command, rule, status and capability references with a
manifest of consumed values. Sync checks freshness before the context meter, binds
the CodeGraph address and adds one current hook installation result.
Workflows read the declared capability records and verify actual tool access and permission
at dispatch. Hook support, current installation and checkpoint coverage are separate facts.
Sync manages both deployed global instruction files and reports an ownership conflict when
their current bytes differ from the recorded digest.

### Layer 5 — scripts
| Script | Role |
|---|---|
| `scripts/repair-episode.py` | Read-only policy, attempt, review and recovery checks. The orchestrator owns dispatch, tracked updates and write-once private records. |
| `scripts/check-repair-episode.py` | Offline contract and interruption tests with disposable repositories and simulated workers. |
| `scripts/validate-contracts.sh` | Consistency and smoke checks across layers 1–3, including bidirectional canonical JSON-table/runtime contract comparison (`--run-log-contract-only`); includes an optional tracked-file public-hygiene scanner using local patterns (`--hygiene-only`, `--root`, `--denylist`); run by `scripts/sync.sh`; any failure blocks deploy |
| `scripts/validate-task.sh` | applies the same contracts to one task directory's artifacts; run by `/discovery-finalize` and `/execution-finalize` |
| `scripts/lint-instructions.py` | Standalone checker for instruction metadata, capability records, executable references and retired names. It validates canonical rule kinds and casefolded installed names, checks bootstrap headings and audited size exceptions, and checks `docs/name-map.json` against its usage table and declared harness reservations. It checks the canonical phase rule and shared capability extensions across declared harnesses. The frozen validator oracle pins the map digest for path-only changes. It also rejects unmarked snapshot patterns and malformed `[pinned @ <revision>]` or `[measured @ <revision>]` markers in the acceptance criteria of `templates/spec.md` and specifications numbered 036 or higher. |
| `scripts/sync.sh` | Exports the physical `TMPDIR` from `scripts/physical-tmpdir.sh` (exit 1 when unusable), runs contract and finalization preflight, installs hooks, reports retired files, and delegates deployment. `--stage <directory>` renders the declared harness outputs in an isolated destination, with its stage state directory under that `TMPDIR`. |
| `scripts/install.sh`, `scripts/install.py` | Public lifecycle and shared global writer. Validates the complete plan, guards user edits, stages verified backups, delegates hooks, and publishes ownership after durable target changes. |
| `scripts/deploy-skills.py` | Supplies adapter and source discovery, legacy manifest validation, active consumers and a separately locked project pass. |
| `scripts/report-legacy-artifacts.sh` | Reports legacy global and project objects with shell-quoted paths. It uses a non-dereferencing metadata check. |
| `scripts/setup-new-project.sh` | Seeds and registers a project, detects umbrella context, reports legacy objects, and links skills into the directories declared by the adapters. |
| `scripts/setup-umbrella.sh`, `scripts/setup-all-repos.sh` | multi-repo initialization |
| `scripts/link-skills.sh` | workaround: symlink global skills into a project's `.claude/skills/` |
| `scripts/log-step.sh` | validates complete producer arguments and exact legacy aliases before append-only JSONL writes; optional-jq legacy fallback; sorted runtime `contract` export and read-only `lint` diagnostics/summary; executable integer `ts_ms` boundaries; optional correlated identities and spans use bounded per-run flock, private active-only deduplication and matching JSON acceptance receipts; jq is required for lint and correlated writes, with flock/truncate additionally required for correlated writes; exits 0 on every error |
| `hooks/log-step-hook.sh` | Bash/jq/flock dispatch, status and serialized fallback; native Stop/SubagentStop adapter gates the most-specific registered project before private/transcript/log reads, validates canonical markers and native Skill evidence, freezes native/report-bound delivery for receipt-confirmed retries, and retains exclusive fallback ownership; private records under the XDG state directory contain no conversation text |
| `scripts/install-hooks.sh`, `scripts/install-hooks.py` | Bash lifecycle entrypoint guards Python 3.11+ before a typed source-only standard-library engine loads; the engine takes the event set from the manifest and validates each event's single group against its own declared handler (exact field set, `bash` command, one `@ORCHESTRAIL_HOME@/hooks/<name>.sh` argument substituted to the resolved physical path of a readable non-symlink script (unreadable → `invalid-source`); each event's handler declares the one failure mode fixed per event (`PreToolUse` block, `Stop`/`SubagentStop` continue; any other event is `invalid-manifest`); a `PreToolUse` group needs a matcher), requires `hooks/git_rails.py` and `scripts/log-step.sh` in the source, reads `harness/claude/permissions.json` (exact deny-only `Bash(...)` rules with no `*` and no inner `)`) on install only and merges them into `permissions.deny`, keeping user rules and their order, with exact `owned_permissions` counts and `created_permissions` containers; receipt `schema_version` 2 when it holds permission state and version 1 form otherwise, so an earlier installer can still read the receipt after uninstall; version 1 receipts are read and migrated; accepts event-shaped receipt claims so removal never reads the manifest or the fragment; the engine preserves user settings numeric lexemes, tracks exact inserted handler/group multiset quotas, serializes installation and recovers prepared before/after settings replacements without overwriting external edits; Python is required for installation/removal, while jq/flock gate installation only |
| [Git decision core](../../hooks/git_rails.py) | Read-only command, registry, repository, ref and journal verification. See [enforcement](#enforced-git-rails) for ownership and limits. |
| `hooks/git-rails.sh` | Bash PreToolUse entrypoint for the Bash tool: resolves its own directory CDPATH-safe; with head and tr available it reads at most 1 MiB + 1 byte of the event and exits 0 without Python when the registry file is absent or the raw event has neither a git/gh word (the relevance pattern, with a JSON escape also counted as a boundary) nor the literal capture wrapper name `capture-output.sh`; without head or tr it skips the read and the prefilter and hands the unchanged stdin to the core; a registry behind an existing directory without search permission counts as present, so the core answers registry-error; a missing or older python3 denies runtime-unavailable with the rule line and next step read from the core, or a fixed wording without sed; otherwise execs `python3 -I` on the core; writes no file |
| `scripts/run-log-timing.sh`, `scripts/run-log-timing.py` | Explicit-file offline Bash launcher and typed Python 3.11+ standard-library engine; private unchanged snapshots and complete canonical producer lint gate exact integer interval/graph analysis, decimal-string totals and exact ratios; jq is required for eligibility, unavailable inputs/dependencies never become measured zeros |
| `scripts/repo-set.py` | Read-only repository-set facts for a multi-repository `/spec-run`: `mode`, per-repository `preflight`, plan `route` (shared order, one stack per repository, cross-repository dependencies, next leaf) and checkpoint `reconcile`; one JSON result per call; git with `GIT_OPTIONAL_LOCKS=0`, `gh auth status` only with `--allow-pr`; exit 0/1/2; acceptance suite `scripts/check-repo-set.py` (standalone, outside the validator inventory) |
| `scripts/state-tool.py` | Optional standard-library reader and editor of one task's `## Subtask Progress` section: structural parser, per-task advisory lock, expected revision, idempotent operation receipts, atomic replace, one JSON result per call; not wired into any workflow |
| `scripts/context-pack.sh` | Optional Bash launcher for the adjacent Python 3.11+ standard-library context engine. Resolves its own source directory and supports the disable switch. |
| `scripts/context-pack.py` | Verbatim rendering, SHA-256 content-hash verification by part, strict source containment, atomic stable-pack replacement and immutable role-packet publication. Exposes `check`, `build`, `packet`, `verify` and `basis`, plus the optional diagnostic commands `boundary` and `reads`, which load their modules only when called. `boundary` also uses the run log rule of `measure-context.py`. |
| `scripts/check-context-pack.py` | Standalone offline acceptance for stable packs, role packets, instruction contracts and delivery documentation. Uses isolated fixtures. |
| `scripts/controller-step.py` | Read-only checkpoint inspection, attempt and message composition, delta rendering, receipt verification, recovery and journal summary for single-repository specification runs. The workflow publishes records and applies authorized effects. |
| `scripts/check-controller-step.py` | Standalone acceptance for checkpoint records, operation policy, interruption recovery and workflow contracts in temporary Git fixtures. |
| `scripts/capture-output.sh` | Optional Bash launcher for the adjacent Python 3.11+ standard-library capture engine; refuses `run` with exit 125 (`python-unavailable`) and readers with exit 3 when Python is missing. |
| `scripts/capture-output.py` | Capture engine with `run`, `read`, `verify` and `limits`: one child launch per run, a private descriptor-anchored store, manifest schema 1, bounded previews with diagnostics parsers, exit mapping, refusals of git, gh and logging commands, verified retrieval and a locked read log. Replaceable seams for fault fixtures. |
| `scripts/check-capture-output.py` | Standalone acceptance suite for the capture helper, the git-rails wrapper decisions, the output rule and workflow text contracts and the delivery documentation. Uses isolated fixture repositories. |
| `scripts/scoped-verification.py` | Optional Python 3.11+ entry point for `version`, `prepare`, `run` and `record`. It loads the adjacent standard-library engine after checking runtime support. |
| `scripts/scoped_verification_engine.py` | Resolves the authoritative contract, worktree and runbook, fingerprints check inputs, verifies output provenance, prepares finding-led or full review and publishes write-once receipts and records. |
| `scripts/check-scoped-verification.py` | Standalone acceptance suite for review preparation, reuse, review records, workflow integration and operating guidance. Uses disposable fixture repositories. |
| `scripts/run-tests.sh` | Bash launcher of the repository test runner in the style of `scripts/measure-context.sh`: exports the physical `TMPDIR` from `scripts/physical-tmpdir.sh` (exit 3 when unusable), checks for Python 3.11+ (exit 3 with `ERROR: Python 3.11 or newer is required.`) and runs the engine with `python3 -I`. Linux-only: the engine exits 3 with `ERROR: Linux is required` on other hosts. |
| `scripts/physical-tmpdir.sh` | Shared entry helper run with `bash` at the start of `scripts/validate-contracts.sh`, `scripts/run-tests.sh` and `scripts/sync.sh`: prints `TMPDIR` (unset or empty means `/tmp`) with every symbolic link resolved and no trailing or doubled slash; exits 1 with `ERROR: TMPDIR is not a usable directory: <value>` when the directory is missing, unresolvable or not a writable searchable directory. Creates nothing. Callers export the result and map failure to 2, 3 and 1. Validator copies in fixtures copy it beside the validator. |
| `scripts/portability-scan.py` | Static portability guard, run only by the validator check `PORTABILITY: no GNU-only command in shipped shell code` as `python3 -I scripts/portability-scan.py --root <dir>`: scans `<dir>/hooks/*.sh` and `<dir>/scripts/*.sh` except `scripts/validate-contracts.sh` and prints `<relative file>:<line>: <form>` for each banned form (`stat -c`, `stat --format`, `timeout`, `setsid`, `nproc`, `find -printf`, `sed -i` without an attached suffix, `sed --in-place`, `date -d`) at command position: the first word of a simple command after assignments, `!`, reserved words and the wrappers `env`, `command`, `exec`, `nice`, `nohup`, `xargs` with their options, including inside `$(…)`, backquotes and double quotes, never in single quotes, comments or here-document bodies. A trailing `# portability: allow <reason>` exempts the line. Exit 0 clean, 1 findings, 2 usage error or unreadable root. Standard library only; deliberately not named `check-*`; not deployed. Acceptance: `tests/portability-guard.py`. |
| `scripts/run-with-timeout.py` | Validator test support run as `python3 -I scripts/run-with-timeout.py <seconds> <argv…>`: `<seconds>` is a positive decimal number; the child starts in a new session; on expiry SIGKILL goes to the child's process group, the child is reaped and the helper exits 124; exit 2 for a malformed bound or missing argv, 127 command not found, 126 not executable; otherwise the child's status (128+N when killed by signal N); HUP, INT or TERM to the helper kill the group and exit 128+N; standard streams pass through. Bounds the four run-log fixture calls in `scripts/validate-contracts.sh`; `tests/log-step.sh` and the run-log acceptance harness copy it beside the copied validator. Standard library only; not deployed by `scripts/sync.sh`. Acceptance: `tests/validator-fixture-portability.py`. |
| `scripts/run-tests.py` | Standard-library engine: loads `scripts/test-set.json`, validates it against schema version 1 with git-tracked `source` and `excluded.path` checks, reports the first violation as `ERROR: scripts/test-set.json: <JSON path>: <rule>: <detail>` with exit 2, and provides `--list` (`id kind expected_seconds slots shards`), `-h`/`--help`, usage errors with exit 2 and `completeness_violations(root)`, which names each tracked `scripts/check-*.py|sh`, `tests/golden-runs.py` or top-level `tests/*.py|sh` the definition does not account for. `--static-inventory` (exclusive with `--list`, no lock) prints one JSON array of `{path, identity, skip_markers}` in path and then source order: it parses with `ast`, never importing or running a test file, the `.py` unit sources, every tracked top-level `tests/*.py` and each quoted here-document in a tracked top-level `tests/*.sh` whose body contains `import unittest`, skipping `tests/fixtures/`, `tests/golden/` and `tests/expected/`; it lists every `test_*` method defined in a module-level class whose base is `<name>.<Class>` or a same-file such class, as `<path>::<Class>.<method>` or `<path>#<label>.<n>::<Class>.<method>`, with skip markers counting skip decorators (directly or through a module-level alias) and `self.skipTest(` calls; an unparsable source exits 3 with an `ERROR:` line. A test run (`--jobs N`, else `ORCHESTRAIL_TEST_JOBS`, else the usable CPUs give the job count; a malformed value exits 2 naming its source, values above 64 count as 64, and `--sequential` with `--jobs` above 1 is a usage error; `--only ID[,ID…]` selects units, `--report-dir DIR` keeps the run directory, `--keep` keeps a passing temporary one) checks Linux, the run interpreter (`ORCHESTRAIL_TEST_PYTHON` absolute, else exit 2; otherwise `python3` on PATH resolved to its `sys.executable`; probed for Python 3.11+ and pytest), pytest when a selected unit requires it and every selected unit source (one `ERROR:` line each, exit 3), takes an exclusive lock on `<git dir>/orchestrail-run-tests.lock` (exit 5 naming the holder's pid), creates the run directory (`logs/`, `records/`, `bin/python3` exec script) and runs units, and the shards `<id>.<k>` of sharded unittest units (bootstrap `--shard k/N`), as scheduled items from the repository root with their output in `logs/<item>.out|.err`: a free slot starts the admissible waiting item with the largest `expected_seconds` (ties in test-set order, then shard index), refilled whenever an item ends, where admissible means its effective slots `min(slots, jobs)` fit, no exclusive unit runs and it is not exclusive itself, it shares no resource token with a running unit, and running `memory_mib` plus its own stays within 80 % of MemAvailable at start (any item may start alone); with one job or `--sequential`, units run one at a time in test-set order without shards; unittest units run through the bootstrap and the validator with `ORCHESTRAIL_TEST_RESULTS`, `ORCHESTRAIL_TEST_TIMINGS=1` and `ORCHESTRAIL_TEST_JOBS=<effective slots>`; a sharded unit's records are the union of its shards', its CPU times their sums, its duration from first shard start to last shard end, its peak memory the largest per-sample sum over its shards, and the report carries one shard object per shard; it assigns `pass`, `fail`, `missing-dependency`, `empty` or `error`, collects coverage records and `validator_groups`, writes `report.json`, prints `start`/`done` progress to stderr and only the result block with 60-line excerpts and the summary to stdout, removes a passing temporary run directory, and exits with `exit_code(**outcome)`. Each unit runs in a new session with `ORCHESTRAIL_TEST_UNIT=<run id>/<unit>`, a private `TMPDIR`/`TMP`/`TEMP` at `<run dir>/tmp/<unit>` removed when the unit ends and, for `isolation.home: private`, private HOME and XDG directories under `<run dir>/tmp/<unit>.home/`, an empty `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM=1` and the caller's resolved `ORCHESTRAIL_HYGIENE_DENYLIST` as an absolute path when that file exists. The runner is a child subreaper: a process belongs to a unit when it is the unit's root, its initial environment holds the unit marker, or it descends from such a process; at unit end it stops the unit's remaining processes and at run end every other adopted process (TERM, KILL after 2 s, identity by pid and start time), counts them in `leaked_processes` and prints `WARNING: <n> leaked processes stopped`. A unit over `timeout_seconds` is stopped as `timeout`; SIGINT/SIGTERM starts no further item and stops every running item and every other owned process in one TERM/KILL wave (counting only the latter in `leaked_processes`), marks running units `interrupted` and unstarted ones `not-run`, writes the report and exits 130/143. VmRSS of a unit's processes is sampled once per second into `peak_tree_rss_mib`. The bootstrap is loaded without writing bytecode, and an unusable lock or report file exits 3 with an `ERROR:` line. The run's wall and boot times (CLOCK_MONOTONIC and CLOCK_BOOTTIME through `read_clocks()`, from the engine's first statement, three decimals) feed `ceiling_verdict(...)`, which takes the first matching reason (interrupted, sequential fallback, partial selection, jobs override, host below the reference, suspended) or else compares the wall time with 900 and 810 s; `CEILING EXCEEDED`, `CEILING WARNING` and `CEILING MARGIN` lines go to stderr, exit 4 marks an exceeded ceiling on a quiet reference host, and a sequential fallback prints `CEILING NOT ENFORCED: sequential fallback` before the first unit and after the summary. `collect_host(...)` records the host object at start (CPU model, usable CPUs as the affinity reduced to the rounded-up cgroup v2 `cpu.max` quota, memory, load, kernel, reference, quiet, cold start), and `suite_process_ids(...)` counts other suites' processes (neither the runner, its ancestors, its descendants nor holders of the run's marker) at start and once per second while units run; any makes the host busy. `scripts/test-conditions.json`, when present, is validated (a violation exits 2 naming the file) and each condition is evaluated at start from the repository root in the unit environment with its own temporary directory (exit 0 true, 1 false, otherwise or after 10 s `unknown`). Coverage baseline (`scripts/test-coverage-baseline.json`, schema version 1): `--write-baseline REPORT OUTPUT [--previous BASELINE]` writes it from the report of a sequential full run of the clean HEAD in which every unit passed and every condition is true or false (refusing with exit 2, never overwriting OUTPUT); `--previous` copies the earlier approved changes and refuses with exit 1 naming each loss. `--compare-coverage BASELINE REPORT` prints one `<unit> <identity> <kind>` line per violation and a `relaxed condition: <name>` stderr line per differing condition, honouring only complete approved changes from their permitted approver (reduced-scale evidence must be tracked; a rename or injected clock counts only when every replacement passes without more skip markers; a unit removal covers the unit's runtime and static identities and its groups); invalid input exits 2. A full run compares itself with the committed baseline, records `coverage_comparison`, prints `COVERAGE` lines and exits 6 when every unit passed and a violation exists. `baseline_history_violations(root)` checks the current baseline against every version reachable from HEAD, both sides of every merge included, with read-only git and reports `baseline history unavailable` when history cannot be read. Neither baseline command takes the lock. |
| `scripts/test-set.json` | Tracked test-set definition (schema version 1): the 27 units in report order, including the scoped verification suite. Its `memory_mib` and `expected_seconds` are provisional; the other units retain their measured values, the budget's slots and shards (validator 4 slots, golden suite 4 shards; no exclusive unit: the capture helper suite runs beside others after ten passing runs under one busy loop per usable CPU) and the one exclusion `scripts/audit-git-matrix/run.sh`. |
| `scripts/test-conditions.json` | Tracked test conditions (schema version 1): 18 host-condition probes evaluated by the runner at test-run start in the unit environment, and 47 conditional entries naming each runtime identity or validator acceptance group whose skips depend on one of them, with its maximum extra skips. |
| `scripts/test-coverage-baseline.json` | Committed coverage baseline (schema version 1) written by `run-tests.sh --write-baseline` from the sequential CPython 3.12.16 report of its parent revision: units, runtime outcomes, validator group counts, the static inventory, condition values and approved changes; excluded from the retired-name scan of `scripts/lint-instructions.py`. |
| `scripts/run_tests_unit.py` | Standard-library unit bootstrap: `<python> <flags> scripts/run_tests_unit.py --records <file> [--shard k/N] -- <source> <argument …>` runs a unittest program as a fresh `__main__` module whose `__file__` is the source joined to the working directory without normalization (as direct execution sets it), with the globals `runpy.run_path` gives a source file but `sys.argv` `[<source>, …]` kept as written and `sys.path[0]` as direct execution with those flags would set it (left alone under `-I`/`-P`), and exits with the program's status (usage errors exit 2). It instruments only the first `TextTestRunner.run` call: the suite is flattened in order, reduced for a shard to tests whose coverage identity's SHA-256 (first eight hex digits) is congruent to k modulo N, and one JSON line `{id, outcome, duration_seconds}` is flushed per stopped test; nested runners are neither filtered nor recorded. It shares `coverage_identity(source, test_id)` and `read_records(path) -> (records, complete)` (worst-outcome merge of duplicate ids, complete lines kept) with the engine. |
| `scripts/check-run-tests.py` | Standalone acceptance suite for the runner, the definition and the unit bootstrap, using temporary git fixture checkouts with an environment cleared of `ORCHESTRAIL_TEST_*` apart from a default `ORCHESTRAIL_TEST_JOBS=1` (tests of the default job count use a caller environment without it); bootstrap fixtures run each program directly and through the bootstrap under no flag, `-I` and `-P`; process-ownership fixtures coordinate through handshake files and a teardown guard kills and reports any process a fixture leaves behind; concurrent fixtures journal each unit's start and end and hold each other through handshake files, so overlaps are read from line order, never from times; verdict, host and CPU rules run against a fake /proc and cgroup tree, and runs with a replaced clock, job count or host readings go through a driver program that loads the fixture's engine in a separate process; static-inventory fixtures cover every source form with marker files that any execution would create, and a real-tree check runs `--static-inventory` on a temporary copy of the tracked tree; coverage fixtures compare hand-written baselines and reports, write baselines from real fixture runs and check the automatic comparison, and history fixtures commit baseline versions in their own repositories; documentation checks read the runner sections of `.ai/context/runbook.md`, `scripts/README.md`, `docs/USAGE.md` and `docs/GOLDEN-RUNS.md` against the runner's `--help`, its exit codes and change kinds; unit `run-tests-suite` of the test set. |
| `scripts/retro_delivery.py` | Pure transform for one delivery envelope. It validates the frozen inventory, counts each response, aggregate and shared expense once per price basis, and returns attempt gaps, quarantined claims and comparability. It settles each required obligation by the highest verified quality revision at the cutoff and prices accepted results per basis, or returns null with reasons. `build_report` combines these views into one report with populations, planned groups, coverage flags, named gaps, valuation per price basis, resource counts and the wait union. The report is complete only without any gap, and a price appears only when its expenses are proven complete. `validate_report` checks the closed lists and the consistency of a finished report without its inputs. It reads no file and grants no authority. The caller supplies the verifiers that alone judge independence and evidence. `scripts/check-delivery-cost.py` is its standalone suite. |
| `scripts/usage_telemetry_outcomes.py` | Pure calculations over verified outcomes, plus an optional source adapter for unfinished work. `validate_assignment` and `validate_signal` accept only bounded typed version 1 records without free text. `SignalAdapter` is disabled without exact local consent, keeps records in a bounded memory queue, and counts every drop without waiting, retrying or raising an ordinary exception. `project_signals` adds each distinct expense once per price basis, compares the signals with an independent inventory and declared watermarks, requires one consistent root, parent and depth for every result, and names every detected gap and conflict. It always reports zero accepted results and allows savings claims only without any gap. No pipeline calls the adapter, and it reads no file or log store. |
| `scripts/retro_delivery_report.py` | Guarded command around the delivery report. `check` rejects filters first, verifies the private binding, a delivery authority signed by a registered key, the frozen evidence and the authorized store in this order, and returns the exact project and run pairs. `publish` verifies the same inputs before and after it reads the loader dataset, accepts only authorized runs, and installs the report once per revision with the digest of its predecessor. An acceptance or a completeness claim counts only when the signed worker names rule out its author, and any other decision that is not proven independent stops the command. A correction is compared with every earlier revision back to the first, must keep each published decision of its results, and may settle a published withdrawal, conflict or rejection only by a decision made after the published cutoff. A store is protected by the identity of its root and its runs directory, also through links. The JSON file is the commit point and an equal retry returns it. The command never opens a file that it recognizes as a run. Errors are fixed reason codes, and exit 3 means that the outcome is unknown. |
| `workflows/retro.md` (`--delivery`) | Optional route for one closed delivery. `scripts/retro_delivery_report.py check` verifies the arguments, binding, authority, evidence and store first. The retrospective loader, still the only reader of run logs, then takes the saved answer through `SELECTION`, selects only the exact project and run pairs and adds `delivery_runs`. `publish` verifies everything again and saves the report. Filters with a delivery are rejected. A run that cannot be read, copied or checked stops the route and publishes nothing. The private extract also holds the loader's own copies, is removed on exit and is refused inside a store or repository. Without `SELECTION` the loader output is unchanged. `docs/USAGE-TELEMETRY.md` holds the operating guide. |
| `scripts/obligation_coverage.py` | Pure transform for the coverage of role and phase obligations. `validate_input` checks one input record. `build_map` gives every expected obligation one live source, role, phase and condition result, and reports conflicting, unresolved and excluded items with reasons. `check_before` requires current reading receipts of the acting role and of every role in earlier phases, compares each task pin with the effective release and live sources, counts deliveries and repeats, and returns complete or gaps. A protective action can be allowed by its own current authority while the gaps stay visible. `check_after` also requires passing evidence for the delivered revision from every role up to the phase of the action, and a review list sealed independently of the author list. `validate_coverage` rejects a finished record that was changed or contradicts itself. `compare_arms` returns equal, denied or unknown for two finished records and one sealed baseline. A contract that one arm waives counts for every heading that can mean the same section, and a doubt gives denied. A recorded change expands the map: every role from the implementation on must read the contracts and restrictions of a changed interface, and from the review on each surface of the code or documentation route, and of a repair after a finding, needs an obligation or a recorded exclusion. A dependency brings those of the owners of a part of it. The live byte ranges of the sections decide this, not the spelling of a heading. Each route has its own result, and no obligation closes a surface of both. A publication is a surface of a code change unless it is known that none is required. A change that contradicts itself is refused, and what it leaves unknown or what contradicts the obligations and interfaces of the record is a gap: it must name every interface whose contract file it touches, and every interface that an obligation for its surfaces names or whose party lists this obligation. The lists of the author and the reviewer are judged together. A role without a load that a party lists must read it unless every recorded condition is known to be false. An interface that nobody recorded and a surface that its change does not need are gaps too. `validate_coverage` is no protection against a deliberate edit that stays consistent, because the record does not hold its input. The module text lists what the record cannot show. It opens no file and grants no authority. The caller supplies the source reader and the condition evaluator. The `coverage` operation of `scripts/measure-context.py` is its command line. It loads the module only then, reads sources below `--root`, `--work` and `--task` through a live reader, refuses two names for one file and returns 0 for a complete record or equal arms, 1 for gaps, 2 for invalid input and 3 when no decision is possible. No workflow calls it. `docs/OBLIGATION-COVERAGE.md` is the guide. `scripts/check-obligation-coverage.py` is its standalone suite. |
| `scripts/context_query.py` | Pure decision for one bounded request of an exact section or captured output range. It authorizes through a grant document before any source read, cuts pages without splitting a character or CRLF, binds the continuation to all request inputs and repeats every check before output. The caller supplies the live source. It is used by `measure-context.py evidence query`, see `docs/CONTEXT-REQUESTS.md`. `scripts/check-context-query.py` is its standalone suite. |
| `scripts/context_boundary.py` | Pure checks at issue, handoff, resume and decision. It keeps the mandatory reading set, rejects stale supplemental receipts, separates a first assessment from author conclusions, admits one optional lookup and counts each transfer apart from cache discounts. It is used by `context-pack.sh boundary`, see `docs/CONTEXT-REQUESTS.md`. `scripts/check-context-boundary.py` is its standalone suite. |
| `scripts/context_reads.py` | Pure diagnosis of repeated optional reads. It excludes required reads, counts missing reasons as unknown and returns replay data with excess bytes and elapsed time. It suppresses nothing. It is used by `context-pack.sh reads`, see `docs/CONTEXT-REQUESTS.md`. `scripts/check-context-reads.py` is its standalone suite. |
| `scripts/retro_closure.py` | Verifies retained finalization evidence without a live worktree. It binds an exact finish response or the saved finalization receipt of a delivery record to the journal, state file and cleanup archive, and returns one immutable proof with its fact set and delivery status, or the missing evidence. A delivery record with guarded attempts proves a finish only when the controller can read them and each is settled. It never runs finalization. `scripts/check-retro-closure.py` is its standalone suite. |
| `scripts/retro_events.py` | Private registry of verified finalization events. It keeps one event for each project, task and generation, orders proofs by inclusion, leases one version with a fresh token, accepts a result only after it is stored, and stores provisional triage with its cursors and links in one replacement. It never reads evidence or a policy. `scripts/check-retro-events.py` is its standalone suite. |
| `scripts/retro_hint.py` | Optional pointer from a finished finalization or a saved finalization receipt to the observer. It passes the finish output through unchanged first, takes no lock, has its own deadline and always exits with 0. Without the owner policy it writes nothing. |
| `scripts/retro_observer.py` | Command line for one explicit observer pass. It reads the private owner policy, verifies the authorized closures, saved responses and hints, looks for finishes without a source in the journals of the listed tasks, judges each source on its own, registers their proofs, recovers expired leases, sweeps the assignment roster and reports every gap. `status` uses the same rule for open items, and a registry of another project is refused. `status` and `check` work without a grant. It is disabled without a policy, and no delivery code calls it. `scripts/check-retro-observer.py` is its standalone suite. |
| `scripts/delivery_closure.py` | Verifies an accepted finalization and publishes its closure. It also offers `sweep_assignments`, a pure function that turns an assignment roster, retained signals and watermarks into provisional reviews, next cursors, visible gaps, conflicts and links to verified closures. The sweep never creates a finish or an expense and loads the usage modules only when it is called. No delivery code calls it. `scripts/check-retro-sweep.py` is its standalone suite. |
| `scripts/recovery.py` | Optional command of `/spec-run` for interrupted work with the actions `pin`, `prepare`, `settle`, `check`, `resume` and `decide`. It works only while `ORCHESTRAIL_VERIFIED_RECOVERY` is `on`, reads and prints one JSON object, and returns 0 for reuse, rerun or a completed step, 1 for a stop, 2 for invalid input and 3 for an unavailable part. It creates the only pin of a run, reads and writes the journal only through its functions, builds the documents of a resume, sends no provider request and grants nothing. `scripts/check-recovery.py` is its standalone suite. |
| `scripts/recovery_decision.py` | Pure module for the recovery record and the one decision. `prepare`, `transition` and `validate_record` own the record, `operation_key` its identity, and `decide` returns reuse, rerun or stop with a reason and the next action. |
| `scripts/recovery_runtime.py` | `create_pin` records target, bytes and version of every runtime component once. `measure` compares the present runtime with the pin and reports unchanged, changed or unknown. `probe_version` asks a program for its version. |
| `scripts/recovery_records.py` | Private journal in `orchestrail-recovery` of the Git common directory. `prepare_operation` and `settle_operation` save the intent and the proven end of a worker, `run_check` reuses or starts one counted check through `scoped-verification.py`, and `list_operations` returns the latest revisions. |
| `scripts/recovery_resume.py` | Pure read-only projection. `project` joins checkpoint, delivery, journal, coverage, runtime, repair and requests, and returns operations, references, obligations, holds, repair slots and due actions without authority. |
| `scripts/recovery_provider_fixture.py` | Provider for offline tests. `FakeReceiver` counts every request and effect and plays lost replies, refusals and timeouts. |
| `scripts/economics_protocol.py` | Pure checks of one frozen economic plan. It derives the assignment register, strata and balanced order and returns gates for controls, reading modes, exposure, contrast admission and one repeat. |
| `scripts/economics_ledger.py` | Pure ledger that joins disjoint expenses, verified acceptance and separate measures to every registered assignment and reads delivery envelopes with their reports. |
| `scripts/economics_statistics.py` | Exact weighted prices, absolute savings and a seeded bootstrap of whole matched blocks with a replay archive. One undefined draw withholds the interval. |
| `scripts/economics_planning.py` | Noise of ordinary pairs, affordable sample size, adoption threshold with adverse cases, exact safeguard limits and realized net. |
| `scripts/economics_decision.py` | Safeguard comparison, stop rules, ordered verdict, replication scope and feedback value over finished facts. It grants nothing. |
| `scripts/economics_view.py` | Pure view that joins a frozen plan and all its records to one checked `economics_report`: ledger, estimate, planning, safeguards, obligations, recomputation, replications and verdict. `golden_report.py` loads it only for `absolute_savings_view` and `validate_savings_view`. |
| `scripts/workflow-economics.py` | Optional private command for one frozen economic plan. `plan` prints its register, `size` the sample size and `evaluate` the savings report. With `--reports` it saves private revisions that are linked by digest, under a directory lock and without replacement. It needs a bound authority and a continuation statement and reads both again before it saves or returns a result. It confirms only the authority of the plan, so none of its reports supports a saving. Exit 0 is a finished record, 2 refused input and 3 an unknown effect. |
| `scripts/retro_triage.py` | Pure depth table for observations of closures and signals, and routing of repeated notices with critical ones first. `triage` returns one `review_triage` record from a review input and its cohort, `validate_result` derives it again, `decide` applies the table to seven facts, and `route_notices` returns escalations, then required duties, then at most one provisional job for each key. `scripts/check-retro-triage.py` is its standalone suite. |
| `scripts/retro_assessment.py` | Redacted facts packet, checks of a sealed critic judgment, disclosure, rebuttal and a hypothesis with a rival, test selection, support of general claims and the ordered conclusion table. It grants nothing. `scripts/check-retro-assessment.py` is its standalone suite. |
| `scripts/retro_trials.py` | Pure register of trials. `admit_trial`, `start_trial`, `release_trial`, `mark_unresolved`, `settle_trial` and `reconcile_trial` change one row by a fixed state table or withhold with reasons. `import_rows` and `export_rows` keep the ten row fields and all known copies, and `check_result` judges a result of the granted separate operator with a recomputation of the caller. `cohort_reasons` compares holds and expenses with the budget of a cohort. The trial ID ignores the IDs of working copies. `scripts/check-retro-trials.py` is its standalone suite. |
| `scripts/retro_audit.py` | Pure, repeatable random sample of low-priority judgments. `draw` needs a plan from before the interval, `packet` names only the case and its facts, `audit_report` returns the miss rate, the cost by depth and escalations, and `validate_report` checks a finished report. One open case withholds the rate. `scripts/check-retro-audit.py` is its standalone suite. |
| `scripts/retro_summary.py` | Pure summary of one proven complete scope. `summarize` returns `withheld` with every reason or `issued` with one `review_summary`, which counts each observation and expense once and links every correction to its predecessor. `validate_scope` checks the input and `validate_summary` derives a finished summary again. It asks for no review and grants nothing. `scripts/check-retro-summary.py` is its standalone suite. |
| `scripts/retro_journal.py` | Private ordered journal of immutable review records. `Journal(directory)` offers `records`, `head` and `append`. Each numbered file names the digest of the file before it and is installed without replacement, so two writers need no lock. A chain that does not hold refuses every write. A changed or removed last record is visible only through an earlier head. `scripts/check-retro-journal.py` is its standalone suite. |
| `scripts/retro_review.py` | Guarded review operations over one policy, one journal and finished foreign records. `Review(read_policy, verify=None)` offers each operation, and every one returns `status`, `reasons`, `result`, `escalations` and `head`. `decision` reads a saved decision with its digest and says whether it still holds. The journal proves the order of cohort, seal, draft, hypothesis, trial, decision and audit. A record is saved only behind the head that its guards have read. It reads no run log and grants nothing. `scripts/check-retro-review.py` is the standalone suite of the three review modules. |
| `scripts/retro_review_records.py` | Policy, readers of the foreign records, state folded from the journal, order guards and the saving step of the review operations. It names every trial that opens a decided finding again. If another writer has saved a record that no guard has read, the operation starts again from a new reading. |
| `scripts/retro_review_results.py` | The one reader of stated losses, the recomputation of an economic result with a verifier of the caller, the verdict of each trial and the facts of a decision. Without a verifier every trial stays undecided, and only a stated loss is reported. |
| `scripts/retro-review.py` | Optional private command for one operation of `retro_review.py`. It reads the policy and the input as private files and holds no review rule. Before each record one more run without permission to write has to reach that record, and every escalation it finds is printed first. It has no verifier, so it confirms no trial. The exit codes 0 to 4 are explained in its header. `scripts/check-retro-review-command.py` is the standalone suite of the command, its workflow and its guide. |
| `workflows/retro-review.md` | Optional utility `/retro-review` for one finish or notice: claim, input, seal before draft, one hypothesis, conclusion and hand-over. It saves no result while a trial, an effect or another gap of the event is open. It never opens the run log and starts no trial itself. No other workflow calls it. |

`harness/claude/hooks.json` contains the portable native hook fragment: the git-rails `PreToolUse` group for `Bash` (`onFailure: block`) and the Stop/SubagentStop logging groups (`onFailure: continue`). `harness/claude/permissions.json` is the deny-only permission fragment `{"permissions":{"deny":[…]}}`: five exact rules for blanket staging and commit-all, defence in depth beside the hook, each with a positive and a negative fixture under the recorded match semantics. Claude and Codex capability declarations under `harness/` distinguish mechanism support, current installation status and demonstrated checkpoint coverage. Sync rebuilds the existing global instruction bodies and appends each capability block and installation result once; installation unavailability does not interrupt the other deployment targets or consumer refresh. The Claude capability record also carries a verified `git-rails` section (PreToolUse/Bash exit and JSON protocol, the anchored `git-rails ask-capable modes:` allowlist, permission-rule match semantics, the blocking failure option, limitations and residual risks X1–X23); the Codex record declares `git-rails: none (textual rules only)`. Contract checks in `scripts/validate-contracts.sh` pin each field.

Project setup is the sole writer of the physical-root registry at
`${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/projects`. It atomically registers canonical
roots under a dedicated lock. Deployment and the hook adapter read the registry. The
deployment pass uses the registry to refresh owned skill links in eligible projects and
preserves repository-owned knowledge tracking. The ownership manifest at
`<config>/orchestrail/install-manifest.json` records file digests and modes, directory
identities and backup references. The installer takes the installation and deployment
locks and recovers pending work before applying a new plan.

### Golden-run framework

The golden-run framework uses a single Python dispatcher with stage modules, canonical JSON artifacts, a standalone offline suite, synthetic case fixtures, and reviewed expected results. ADR-0032 records the accepted architecture.

The offline case catalog lives in `scripts/golden_cases.py`. It validates strict JSON case and defect records and computes canonical tree, seed, and case digests. `tests/golden-runs.py` runs the standalone fixture and dependency checks. `scripts/golden-eval.py build-reference` creates a deterministic Git workspace, committed helper home, and run-log store using the five catalog histories. The builder stages its output in a temporary directory and refuses to replace a case or the catalog.

The offline check copies the workspace and its local Git and run-log evidence. It runs open tests in an isolated copy with a private home. `scripts/golden_capture.py` owns capture and command evidence. `scripts/golden_semantics.py` writes deterministic versioned facts for later stages. `scripts/golden_normalize.py` reduces those facts to a versioned, canonical projection with workspace-relative paths, stable Git aliases, and machine-readable validation evidence.

`scripts/golden_hidden.py` prepares seed replay for the test-first assertion, then runs the hidden tests on a disposable final-workspace copy after the semantic assertions are published. It maps confirmed failures to declared defects and links command evidence to the capture.

The offline checker compares canonical projections against reviewed expectations. Updates stage digest-addressed candidates, and acceptance validates the projection and its passing evidence before publishing the projection and review together. A build receipt ties synthetic-reference provenance to the captured project, Git state, and run log.

`scripts/golden_manifest.py` validates the experiment manifest and adapter declaration, distinguishes a valid document from a runnable experiment, and computes the canonical configuration hash. The current-source view hashes the declared instruction entries and reports case digests by task ID.

Approval binds the canonical configuration hash and approved limits to the exact terminal confirmation. The run gate validates owner policies and the approval record before handing authorization to the next stage. Approval publication protects the declared policy inputs and reports the record actually installed.

`scripts/golden_runner.py` verifies the pinned Git tree, index and tracked bytes, case and instruction digests, exact model IDs, workspace location, adapter CLI version, and pytest availability. Dry-run returns the preflight results and deterministic unit plan with attempt keys and adapter arguments while preserving the filesystem and launch ledger.

Selected live units whose resolved entry is retired fail before adapter arguments or experiment effects. Mixed plans retain historical unit identities with null arguments for retired entries. Execution updates, resume, retry, recorded import, attempt evaluation, and usage attachment refuse an older plan with arguments for a retired entry. Offline readers and derived reporting still read the historical experiment.

Authorized runs open the experiment under a nonblocking exclusive lock before source and adapter preflight. The runner stores exact manifest and approval bytes, a plan and blinded variant labels. It publishes retention metadata after the other artifacts are durable. Ledger writes flush and fsync before the next action, and a truncated final JSON line leaves all earlier events readable.

The locked runner keeps the full approved schedule on disk and applies invocation filters to the current execution. It reserves each attempt before launch, builds the deterministic seed and helper home, starts the approved adapter in a separate process group, and records raw output and named environment variables. The live path shares the offline evaluation stages and uses the Python interpreter verified by preflight. It publishes an attempt record before syncing the finished event.

Before invoking the adapter, the runner probes protected reads and verified connection controls through the approved command prefix. It preserves each dimension independently and records any explicitly approved weaker boundary. Preflight stages the pinned probe script and private paths, and a synced reservation precedes initialization of the actual attempt. The adapter and the evaluator's hidden and replay commands use that prefix.

Variant switches are validated before execution and applied to the approved prompt and child environment. The runner verifies and snapshots overlay contents before launch, keeps the seed digest from before the overlay, and compares final paths against the seed and approved overlay baseline. Protected paths and inode aliases cannot enter an overlay.

A matching experiment attempt publishes an empty private comparison directory. A mismatched or missing expectation writes its unified diff to that directory. The standalone offline check preserves its existing output layout.

Recorded imports use the shared approved plan and lock and count each reservation. They capture the supplied workspace and run log without changing either input or invoking the adapter. The capture verifies the committed seed outside the task context and rejects grafted history. Repeated imports verify the selected case against its approved identity before reservation. The attempt records the supplied roles and timing in its captured metadata and labels seed context as unverified. Usage attachment journals its evidence before replacing the attempt record. A repeated request can recover an interrupted update without duplicating the latest receipt.

The runner verifies the entire persisted plan before admitting an attempt, including units outside the current filter. Admission counts recorded and live reservations and compares known and capped unknown spend without rounding. The active wall bound uses the experiment start and sums completed live intervals across explicit resumes. A critical missed defect records a policy refusal for every untouched unit of its variant in the approved plan while other variants continue.

The live adapter wait checks the monotonic deadline before accepting process completion. Cancellation and timeout signal the owned adapter group with TERM, then with KILL after the approved grace interval. The runner keeps the leader waitable through capture so group identity remains owned. Cancellation stops new reservations and keeps the finished record and capture. Timeout contributes a policy outcome and the scheduler applies its normal admission rules to subsequent units.

Resume acquires the same exclusive lock on the named experiment, verifies the byte-exact approved inputs and full plan, and runs preflight again. It recovers every unfinished reservation from private owned evidence when available. A new attempt number requires an explicit retry of an incomplete outcome and passes regular admission limits. Completed and refused units preserve their outcomes. The original interrupted input remains available and partial capture evidence stays preserved.

Independent evaluations use append-only numbered revisions beginning at two. The evaluator replays those revisions over original finished evidence, keeps a separate audit for disputes, and publishes the currently derived attempt outcome and ledger receipts under the experiment lock. The unit outcome comes from its latest finished attempt or initial policy refusal. Resume applies validated defect evidence and may recover an interrupted publication from immutable revisions.

Comparison attempts publish a private blinded queue before the finished receipt. The queue contains six identifying fields limited to the attempt key, blinded label, task, case, workflow and split. The copied workspace omits Git metadata, redacts model-selection material, and keeps evidence separate from the raw attempt. Recorded imports and recovered attempts use the same publisher.

Observed reports read the approved plan, finished attempt evidence, append-only evaluations and usage receipts under the experiment lock. Private experiment metadata binds the approved hidden-tree identity independently of the original case path. The reporter shares the acceptance-cost calculation, supplies the observed bound for exact decimal amounts, and retains the default bound for existing callers. Reports publish canonical JSON and Markdown together under distinct UTC directory names.

Holdout evidence stays sealed until the owner requests disclosure. A private family journal serializes disclosures and identifies tasks reused under another approved configuration. Observed reports exclude contaminated holdout units, project safe isolation status, reject inconsistent record evidence, and retain prior artifacts after expiry. Legacy experiments keep their own ledger when its location conflicts with a family journal.

Promotion reports derive advisory outcomes from paired units and exact seeded intervals. The comparison uses registered denominators and charges all started attempts with known cost. Hard safety evidence can block promotion without exposing an individual sealed attempt.

The hypothetical calculator reads strict scenario JSON and uses exact fractions for branch costs, range extrema and break-even results. Range point values and the other inputs in a one-parameter break-even use the declared lower endpoints. The calculator reads no observed attempt data.

### Executable acceptance checks

Run `python3 -I scripts/check-repair-episode.py` separately for bounded local repair. It exercises disabled runs, classification, slot accounting, frozen tests, independent rechecks and recovery.

`tests/log-step.sh` copies the helper, canonical contract and workflows into a disposable checkout and runs the focused producer, lint, retrospective and drift checks in separate Bash processes. Explicit temporary log/workflow roots and per-operation checksums isolate fixtures from real logs; exit and signal traps clean up the temporary tree.

`tests/log-step-hook.sh` exercises native input, explicit dispatch correlation, exact report markers, bounded transcript evidence, private state and competing delivery routes in disposable home/config/state/project/log roots. Run it through `bash scripts/validate-contracts.sh --hook-adapter-only`; the default validator includes the same acceptance suite.

`tests/hook-install.sh` covers owned installation/removal, lossless numeric settings, multiset quotas, malformed inputs, concurrent registration, interrupted replacement recovery and isolated multi-harness sync. The focused `--hook-install-only` mode and default validator run the same lifecycle acceptance suite without real-home deployment.

`tests/hook-workflow-contract.sh` combines instruction-contract assertions with isolated public adapter/producer composition. The focused `--hook-workflow-only` mode and default validator check one-route delivery, canonical receipts, approximate unobserved boundaries and the existing test-definition return's dispatch/report handoff. These are synthetic fixtures; they do not claim live model compliance or event firing. The same worker, return points and GREEN/validation batches remain intact.

`tests/hook-timing.sh` checks exact interval arithmetic, graph quarantine, historical/approximate exclusions, strict snapshot/lint completeness and a two-run installation-to-removal lifecycle. The focused `--hook-timing-only` mode and default validator run the same isolated acceptance suite. The correlated producer fixture also proves actual partial output is rolled back before one accepted retry. Existing adapter/producer fixture bodies retain their behavior after mandatory annotation harmonization.

`tests/hook-shell-quality.sh` uses syntax-only Bash and standard-library inspection to enforce focused native/producer function size and positional APIs. Named predicate/lifecycle exceptions have measured ceilings; unchanged baseline exclusions are fingerprinted. The focused `--hook-shell-quality-only` mode and default validator run the same contract without executing inspected source or requiring AST-Grep.

`tests/git-rails.sh` is the table-driven git-rails suite (decision and resolution tables plus unit cases for options, combination and module surface). It uses disposable repositories, registries and fake slow or recording git with isolated HOME/XDG, and asserts byte, mode and mtime identity of every fixture tree around each call. Every decision table also runs end to end through `hooks/git-rails.sh` (one hook run per case, compared byte for byte with the in-process adapter), plus entrypoint fast-path, protocol, diagnostics, failure-mode, limit and independence classes using a Python-free PATH. The focused `--git-rails-only` mode and default validator run it.

### Layer 6 — `logs/` (central telemetry store)
`logs/runs/<ts>-<pipeline>-<id>.jsonl` + `.md` digest, `.active/` for open runs.
Cross-project by design; gitignored; read only by `/retro`.

### Layer 7 — `docs/` (documents about the system)
`docs/USAGE.md` (operating manual), `docs/SPEC-RUN-QUICKSTART.md`, `docs/audits/`
(`AUDIT-PROMPT.md`, `2026-07-21-logic-audit-fixes.md`), `docs/analysis/`
(`2026-09-16-comparative-analysis.ru.md` and its TL;DR), `docs/README.md` (index).
Placement rule: `.ai/principles/coding.md → Document placement`. The root holds only
`CLAUDE.md`, scripts, and source directories.

## Data Flow

```
author edits rules/ workflows/ principles/ templates/
        │
        ▼
scripts/validate-contracts.sh ──fail──▶ deploy blocked
        │ pass
        ▼
scripts/sync.sh ──▶ scripts/deploy-skills.py
        ├─▶ harness-declared skill directories and global instruction files
        ├─▶ deployment manifests with recorded object digests
        └─▶ registered projects: refresh owned skill links and apply the knowledge ignore policy
        │
        ▼
scripts/setup-new-project.sh (per project) ──▶ CLAUDE.md, AGENTS.md, .ai/ skeleton, .gitignore (.ai/ untracked)
        │
        ▼
spec in .ai/specs/NN-slug.md
  ──▶ /discovery  ──▶ .ai/tasks/todo/task-NN-slug/{state.md, plan.md, T-XX/description.md}
  ──▶ /execution  ──▶ per T-XX: atomic-execution-tests (RED) → atomic-execution-implement (GREEN) → atomic-execution-finalize → atomic-validation-*
  ──▶ /validation ──▶ contract → review → issues → fix-tasks → finalize → ADR, progress.md, spec-sync
  (or /spec-run: same, plus Arbiter, stacked branches, test:/feat: commits, draft→ready PRs;
   with --repo flags, one stack per declared repository under a non-git shared root)
        │
        ▼
scripts/log-step.sh ──▶ logs/runs/*.jsonl ──▶ read-only lint ──▶ /retro usable observations ──▶ recommended edits to this repository
```

## Contract surface (what must stay consistent across files)

Full Discovery records coverage, interfaces, explicit dependencies, resource declarations and boundary decisions.
Before initial execution, `scripts/decomposition.py verify` checks these records against the specification and descriptions.
The optional `overhead` command reports observed attempts, review checks, packet sizes and repair counts with explicit gaps.
Neither command mutates the plan or determines scheduling.

- **Canonical Status Formats** (`contract-phases`) — every reader/writer of `state.md`
  and `plan.md`; readers key on field names, never on position; missing `atomic-tests:`
  is read as `not-started`.
- **Protected Sections Contract** (`contract-state-files`) — what `/compress-state` may never
  remove (`notes:`, `target_files:`, git fields, `tdd:` lines, composite blocks,
  `## Improvement Proposals`, `### Fix Classification`).
- **Cross-reference syntax** — `<file> → ## <Section>`; offline instruction checks
  validate canonical workflow/rule section targets, alongside the existing contract checks.
- **Mode overrides registry** (`contract-phase-control → ## Phase control`) —
  declares the authorized modes and records the scoped handoff from delivery to development.
- **`--batch`** — proposal callers record, prompt for nothing, apply nothing.
  `/atomic-execution-tests --batch` only suppresses duplicate digest display; it grants no authority.
- **Rule-name resolution** — Claude Code and Codex install rules as `rule-<name>` skills.
- **Active-run metadata** — a fixed format header and escaped values preserve multiline caller text without interpreting it as records; ordinary legacy metadata remains readable. JSONL events retain their existing schema.
- **Repository set** (`contract-phases`, `contract-git-flow → ## Multi-repository runs`) — task
  `## Repositories` lines and the leaf `repo:` field; read by `/spec-run`, `/restack`,
  `/discovery-decompose`, `/validation-classify-fixes` and `scripts/repo-set.py`; absent means single-repository.
- **Run-log vocabulary** — the helper enforces event-specific enums, bounded counts, exact legacy aliases, and safe run identifiers through one runtime contract exposed by `contract`; rejected arguments leave accepted event state unchanged.

## External Dependencies

- Agent harnesses: Claude Code (skills, `CLAUDE.md`, sub-agents) and OpenAI Codex
  (`AGENTS.md`, skills).
  Model and worker requestability must be observed from the active session; harness
  names and logging declarations alone do not establish support.
- Tools invoked by workflows: `git`, `gh` (authoritative finalization PR reads; publication only with its own authorization), `jq`
  (`scripts/log-step.sh` digests, `/retro`), `bash`, a web search capability for explicit catalog research and optional HTTPS access for background refresh.
- Script source defaults resolve to the repository root, the parent of `scripts/`. `ORCHESTRAIL_HOME` overrides source selection; `scripts/sync.sh --from` takes precedence. Setup helpers normalize and propagate the selected root to children. `ORCHESTRAIL_LOG_ROOT` overrides the repository-root `logs/` directory. Documentation paths are placeholders.

## Workflow context and reuse

Scoped verification adds review preparation, content-bound check receipts and immutable
review records at the existing review entry points. Receipts and direct output live under the
Git common directory. Review records and drafts live in the task's ignored `verification/`
directory. Reuse needs explicit per-check opt-in and intact evidence referenced by an
independent published review. Finding-led rechecks preserve complete change ownership and
widen to full review on uncertain evidence or impact. Composite reviews always inspect the
combined result in full.

Workflow entry points expose explicit Guards and invocation forms. Context reuse uses
content-hash verification of verbatim sources, with independently verified `stable`,
`contract` and `view` parts. Mutable project state from `memory/state.md` belongs in
the Execution View captured at dispatch. The stable block remains
identical across packets built from the same stable sources.

Only `/context-pack` builds the stable pack. The Orchestrator publishes role packets
under `<git-common-dir>/orchestrail-context/packets/`, passes paths to workers and checks
stable and contract freshness again before continuation. A stale contract yields a
successor or direct-source fallback without adding a workflow stop. Workers verify
before loading, record receipts by context epoch, read target files directly and expand
from canonical sources when needed. Shared-file ownership remains unchanged.

`ORCHESTRAIL_CONTEXT_PACKETS=off` disables the helper and retains the full bootstrap.
Missing helpers or unusable packets also retain direct loading. Canonical phase rules
own loading, and protocol rules own the classifier, promotion stops and permitted
specification writes. The packet helper reports content digests and byte counts.
[Context packet decision](../adr/0034-task-014-reusable-context-packets.md)

## Enforced git rails

Specification 007 delivered a Claude Code `PreToolUse` hook for `Bash` (`hooks/git-rails.sh` prefilter +
single-file stdlib core `hooks/git_rails.py`), a deny-only `harness/claude/permissions.json`,
per-event installer validation with receipt `schema_version: 2`, `tests/git-rails.sh` with a
`--git-rails-only` validator mode, and an `Enforcement` column in the git-flow Safety rails.
Integrated from stacked PRs #64–#75: #64 is marked merged and #65–#75 were closed after local stack integration. Shell strings are analysed only in the exact
`bash|sh -c '<literal>'` form, with option words read through an allowlist of bash's grammar;
every other command-string or stdin spelling is opaque and denies inside registered projects.
Operational hazard: the registered entrypoint runs from this checkout and blocks on failure,
so uninstall before checking out a revision without it (runbook). Without a production scope,
`git commit … && git push` in one Bash call is denied by the same-command state-change mark; run
them separately.
A repository that records `orchestrail.productionBranch` in its local configuration opts in to a
production scope: production branches replace the protected set, a merge reads its base branch
through `gh pr view`, text the parser cannot verify passes only when every git and gh command in it
is known to be harmless, and deployment and database programs are checked. In that scope the core
follows what earlier parts of a command change: the branch, the files and message texts they
write, and the pull requests they open. A combined commit and push of an own branch therefore
passes, and a merge of a just opened pull request reads `gh pr list` and, without a named base,
`gh repo view`. Git reads are cached per event. An event with only a deployment word reaches the core as
`production-only` and has no effect in other repositories. See
[ADR-0058](../adr/0058-production-scoped-git-rails.md).

Use the [safety matrix](../../rules/contract-git-flow.md#safety-rails) for
per-command decisions and [enforcement scope](../../rules/contract-git-enforcement.md)
for production overrides. The installed Claude adapter reports deny, ask or
silent success. An unavailable approval channel turns a required ask into a
denial. Codex uses textual rails. Preserve the [capability limits](../../harness/claude/capabilities.md)
X1–X20, including uncovered aliases and ref writes. Never infer approval from
a missing hook decision.

The core bounds stdin at 1 MiB, command text at 64 KiB and the event at 5 s.
Read-only Git calls use a 2 s bound. The shell parser limits depth to 3 and
tokens to 4096. Keep the strict 1 MiB regular-file limits for message and
restack journal reads. Diagnostics are capped at 1 KiB. See the
[original rationale](../adr/0017-task-06-enforced-git-rails-hook.md) and
[commit policy](../../rules/contract-git-commits.md). Numbers are optional
under ADR-0057. Co-author trailers and decision identifiers remain prohibited.

Lease, deletion and replay checks are distinct. Restack considers shared and
worktree-specific journals together and requires a unique verified match for
every destination. Unusable journals or conflicting leases cannot authorize
replay. Guard against `rebase.updateRefs` and stored update-refs state.
See [restack](../../workflows/restack.md), [finalization](../../rules/contract-git-finalization.md)
and [executable cases](../../tests/git-rails.sh) for exact forms, including
same-command state changes and the narrow child cleanup exception.
Receipt v2 covers the deny fragment and supports v1 migration.

## Usage telemetry

The current source provides optional explicit-input telemetry normalization, immutable usage
publication, evidence-based resolution and exact pricing, retrospective reports, and
owner-controlled warnings. Normalization, analysis and status emit to pipes or sockets.
Report publication and warning delivery require operator-protected directories; warning
state has one authorized cooperative writer. The only built-in reviewed source profile is
synthetic, and an independent signing authority is an external deployment requirement.
Existing lifecycle logging remains nonblocking and optional telemetry failures preserve
accepted evidence. Linux links an anonymous staging file. macOS clones an unlinked file
by descriptor into an owner-controlled, ACL-free APFS destination. Both platforms
install the final name atomically and reject a conflicting existing artifact.

## Optional model catalog helpers

`model_plan.resolve_route` checks current evidence. Under the delivery lease, `selection-dispatch` reserves a launch in a checksummed task ledger in the Git common directory. `selection-reconcile` records dated observations separately from recommendations. Outstanding reservations block retries across providers.

The delivery session holds the common-directory lease for selection-write, selection-read and selection-recover. The selection_checkpoint module validates all leaf scopes and provider records, persists a durable intent for both files and verifies recovery before retiring the intent. model_plan.select_column preserves inherited legacy IDs for inactive providers. Only @session-default explicitly selects inheritance.

`scripts/catalog_sources.py` builds unpublished snapshots from reviewed mappings in `scripts/catalog_sources.json` and the provider URL registry. Network permission, locking and publication belong to the caller. Missing independent evidence leaves quality unknown.

`scripts/model-catalog.py` validates a versioned Markdown payload and its derived tier table,
inspects freshness, and atomically installs an explicitly supplied validated candidate. Public
APIs include validate_catalog, inspect_catalog, refresh_catalog, tier_rows and default_catalog_path.
Version 1 remains readable. Version 2 binds each row to its provider document, source date and model ID independently of quality or availability.
Ordinary inspection stays offline. Run `--workflow-lookup` once per workflow for initialization and UTC age checks. Add `--allow-network` only with live permission while online. The detached catalog_refresh.py worker inherits only the directory lock, has an empty environment and a 45-second alarm, and rechecks the installed snapshot before atomic publication. The background_refresh field reports fresh, offline, busy, scheduled, unavailable or failed. A pending marker supplies previous_refresh_error and a later permitted due lookup retries. Catalog ages below
14 days are fresh, 14–30 dated, and over 30 stale but usable with notice. Invalid evidence
preserves the session and reports selection unavailable.

`scripts/model_selection.py` exposes quality_floor, normalize_traits, select_model, select_route and session_observation.
The CLI accepts --auto-select with optional --fallback-config. It ranks verified models, active-provider configured fallbacks and permitted inherited routes using fresh evidence. Legacy profiles use the quality floor and provider-specific profiles use complexity.
Independent ordinal quality floors and current-invocation support/context/tools/owner limits
precede economics. A suitable default is displaced only by qualified comparable total-cost
intervals; price bands and snapshots do not establish equivalent quality or expected cost.
Unknown evidence remains unknown. The recommendation is advisory and never executes models.

`scripts/model_plan.py` exposes read_plan, update_plan, write_plan and resolve_model.
Optional provider columns take precedence over legacy Model, including explicit empty cells.
Bulk writes preserve unrelated bytes and require explicit legacy migration decisions.
Resolution reports requested/resolved/actual separately; unsupported requests require an
independently suitable declared authorized fallback or stop. Actual identity remains unknown
without separate current-day matching execution evidence.

Focused offline gates are --model-catalog-only, --model-selection-only and --model-plan-only;
the same suites are included in default validation.
The canonical model-column and resolution contract is owned by contract-model-selection. Full Discovery validates provider-bound decisions through selection-read. The launch owner uses selection-dispatch and selection-reconcile once per execution, including inherited routes with no model or effort overrides. The selector
uses a local snapshot, asynchronous refresh and separate execution checks.
All execution and discovery readers reference the same additive contract. Installed skills resolve
the guide from the same configured or already-verified source root as the helper, never CWD.
A read-only canonical preflight verifies helper siblings and guide schema/rubric sections; missing
guidance preserves inputs and reports selection unavailable. Leaf model intent applies to
Implementers; Arbiter and independent Validator workers retain separate session-default roles.
The on-demand catalog
guide contains the rubric, evidence ownership, rollback and executable fictional CLI examples.
The --model-workflow-only gate runs all four model suites plus unchanged instruction contracts;
default validation includes the same suites. Fixture lookup timing
is measured separately from the unmeasured live 60-second target.
Real sync and workflow lookup call initialize_catalog with docs/model-catalog-seed.md.
The catalog_lock directory lock serializes publishers. Initialization uses a no-replace hard link.
Ordinary inspection remains read-only. The helper performs no model execution or paid comparison. External editors must cooperate with the advisory lock to avoid racing the last snapshot check and replacement.


## macOS native host support — delivered

Integrated into `main` at `094f96eb` through pull requests #273–#287
([task 031](../tasks/completed/task-031-macos-native-host-support/plan.md),
[ADR-0043](../adr/0043-task-031-macos-host-baseline.md)). Host baseline: macOS 26 or later
(verified on macOS 26.3, Darwin 25.3) and Linux, with Bash 5.1+, Python 3.11+, Git, `jq` and
`flock` on PATH ahead of the system tools; the harness process PATH must contain them for
hooks. GNU coreutils and a manual physical `TMPDIR` export are no longer prerequisites.

- Physical temporary directory: `scripts/physical-tmpdir.sh` (see its component row) runs at
  the start of `scripts/validate-contracts.sh`, `scripts/run-tests.sh` and `scripts/sync.sh`.
  Each exports the physical `TMPDIR` (no trailing or doubled slash; unset or empty means
  `/tmp`) and refuses an unusable directory with exit 2, 3 and 1 respectively.
- Hook: `hooks/log-step-hook.sh` sizes transcripts with `wc -c` and names dispatch locks
  portably. Hook inputs, outputs, exit codes and the run-log schema are unchanged.
- Portability guard: `scripts/portability-scan.py` runs as the validator check
  `PORTABILITY: no GNU-only command in shipped shell code`. It covers `hooks/*.sh` and
  `scripts/*.sh` (except the validator) and accepts explicit allow markers.
- Validator fixtures: time bounds use `scripts/run-with-timeout.py` instead of GNU
  `timeout`, mode reads are portable, and the identity scan runs under `LC_ALL=C`.
- Acceptance cleanup finds recorded worker groups through `ps` when `/proc` is absent. It
  never signals a leader whose start identity differs, and it prints one
  `WARNING: acceptance cleanup unavailable:` line when neither source exists.
- Timing: result durations fall back to `$EPOCHREALTIME` when no uptime source exists.

- Test runner: `scripts/run-tests.sh` stays Linux-only by owner decision (the engine relies on
  `/proc`, `CLOCK_BOOTTIME` and a child subreaper). On macOS it exits 3 with
  `ERROR: Linux is required` before any test; its suites are not run there.

Verified on the integrated tree: the full validator passes under the stock macOS PATH (925
passed, 0 failed); on Linux the `[PASS]` set is a superset of the previous main's and
`scripts/run-tests.sh` matches it unit for unit. Known timing sensitivity: under concurrent
validator load on macOS, `test_native_hook_adapter_acceptance` can exceed its 12 s per-call
bound (seen once during validation and once during finalization, each under concurrent
load; standalone runs pass).

## Contract validator runtime — 008 partial, 029 delivered

Delivered (2026-12-05): a standalone runner for all tests under a 15-minute ceiling — the
launcher `scripts/run-tests.sh`, the engine `scripts/run-tests.py` (definition validation,
`--list`, completeness scan, static test inventory, coverage baseline writing, comparison
and history guard, parallel scheduling with slots, shards, memory admission and resource
tokens, `--sequential`, process ownership, watchdogs and tree memory, wall and boot clocks,
host facts and ceiling verdicts), the unit bootstrap `scripts/run_tests_unit.py`
(direct-execution parity, outermost-run records, shard selection), the definition
`scripts/test-set.json`, the committed coverage baseline `scripts/test-coverage-baseline.json`
and the suite `scripts/check-run-tests.py`. The contract validator's default run optionally
writes a results file (one NUL-terminated record per result), each acceptance group's
complete output to a numbered log with an index, and per-result `time_ms` lines, and runs
its acceptance groups concurrently up to `ORCHESTRAIL_TEST_JOBS` with output replayed in the
original order. Acceptance: three runs per reference interpreter within 900 s (665.8–757.1 s)
([ADR-0040](../adr/0040-task-029-test-suite-optimization.md),
[plan](../tasks/completed/task-029-test-suite-optimization/plan.md)).

The [archived runtime plan](../tasks/completed/task-008-test-suite-runtime/plan.md)
records the remaining design. Main contains the guarded real warning prefix, per-file
identity matching, lighter isolated fixtures, and bounded source-reference protection
from PRs #77–#79. The owner closed the task administratively on 2026-11-06; this is not
full acceptance of its runtime/performance contract.

At 008 closure the shipped checks ran sequentially. The experimental Linux
supervisor proposed subreaper containment, per-worker ownership, bounded jobs
(one for sequential execution, default capped at four usable CPUs), explicit
results, source-order channel replay, snapshot barriers and measured exclusivity
for conflicting or timing-sensitive groups. Optional pre-expansion monotonic
uptime timing lacked proof of DEBUG handler compatibility. Uniform timing
methods and output never implied equal durations. See the later 029 scheduler
above for current parallel execution.

[Provisional ADR-0018](../adr/0018-task-06-1-bounded-validator-runtime.md) records
the coverage exception and design. Integration, containment, timing and comparative
performance proof remained incomplete for 008. Its owner capped testing and cleanup
at 900 seconds, superseding conflicting repeat gates. Detached worktrees then held
candidate data. Verify current locations and integration independently. Branch
deletion proves neither delivery nor speedup. W6/W7 were excluded.

## State tool

`scripts/state-tool.py` provides the read commands `get` (fence-aware
parser of `## Subtask Progress`, read-only, one JSON object on stdout) and `validate`
(structure, status vocabulary, n-a justification, static completion rule, required fields
and `state_receipts:` format; exit 3 for structure before 6 for invariants). An indented
fence inside a block is opaque block content, and a repeated header status segment makes
the block malformed. Both read commands also compare the task's entry in
`.ai/memory/state.md` (lines under `## Active Tasks` or `## Done` naming the task directory)
with the leaf blocks: a reviewed-leaf count that differs from the leaves whose
`atomic-validation` is `complete` (`all` needs every leaf, `of M` needs M leaves; a number
after a dash, a letter or another number word is no claim), or a `#A–#B` range holding any
`pr:` number of a leaf whose `atomic-validation` is not `complete` (numbers no leaf records
are ignored), adds the non-blocking warning `memory-state-mismatch`; the memory file is read
only as a regular file reached without a symbolic link (each directory opened relative to
its parent; no warning where the platform cannot refuse links), of at most 1 MiB of UTF-8,
and any failure gives no warning. `set` changes the named header
statuses and `last_action` / `blocker` of one block under the per-task lock
(`.state-tool.lock`, owner metadata) and the expected-revision check, inserts a missing
field or the `atomic-tests` segment at its canonical position, appends a `state_receipts:`
entry, re-parses the result and replaces `state.md` by renaming its own temporary file;
it refuses a field whose value has continuation lines (it never deletes existing text),
and text that is not valid UTF-8 is refused by the content rules.
`append-note` and `set --note` append notes (on an empty sole `notes:` line, as a new
`notes:` line at its canonical position, or as 9-space continuation lines after the last
`notes` group, never after an in-block fence) and `add-file` adds lexically checked target
paths once each; existing note text and entries are never changed. Writes check lifecycle rules on
the header fields they change (no downgrade of the `atomic-tests` rank, `pinned` only to
`green`, `green` only from `red` or `pinned`, justified `n-a`, completion preconditions,
the pre-TDD start guard); a rule already broken in an unchanged field never blocks the
write and is reported as `pre-existing-violation` (`required-field-missing` for a missing
required field). `init-block` inserts a new leaf
or composite block with its canonical initial lines after the last non-blank line of the
section (fence lines included; directly after the heading when the section holds nothing
else, otherwise after one blank line), refuses an existing id and never changes an
existing block; a block that would not read back, for example inside an unclosed fence,
exits 1 with nothing written. Every write looks its
operation id up on the target block's `state_receipts:` line before the expected-revision
check: the same id and input digest return `already_applied` (nothing written, whatever
the revision), the same id with other inputs is exit 8 `operation-conflict`; the line
keeps the 20 newest entries and an `unchanged` result records no receipt. `init-block` on
an existing id checks receipts, then the revision, then refuses it as `block-exists`.
A writer that cannot take the lock within the wait bound exits 5 with the recorded
`lock_owner` (parsed metadata or null), `lock_age_seconds` and `stale_suspected` (age of
600 s or more); a held lock is never deleted, truncated or taken over, and metadata
without a held lock never blocks. For tests, `STATE_TOOL_TEST_FAULT` (`kill-before-replace`,
`kill-after-replace`, `pause-before-recheck` with `STATE_TOOL_TEST_RESUME`, at most 10 s)
kills or pauses the tool; any other value is ignored. A state file changed at the recheck
is exit 4 `state-file-changed` with the tool's temporary file removed. The suite `tests/state-tool.py` is registered
through the focused `--state-tool-only` validator mode and the default-run check
`test_state_tool_acceptance`, via one exact, named extension of the frozen validator
inventory. `state_receipts:` is defined on one anchored line in `rules/contract-phases.md`
(blocks without it stay valid) and protected in `rules/contract-state-files.md`;
`scripts/validate-task.sh` checks every receipts line, and the contract validator checks the
definition, the protected entry, and that the tool's vocabulary constants equal the
anchored lines.
This repository's `.gitignore` and the entries `scripts/setup-new-project.sh` appends ignore
`.state-tool.lock` and `.state.md.*.tmp` (never a task `state.md`); `docs/USAGE.md → ## 11.
State Tool` documents the commands, exit codes, the write protocol, the manual fallback,
limits and the step for consumers that track `.ai/` (setup skips its `.ai/` entry
there, so a rerun or two lines added by hand both work); `scripts/README.md` lists
the tool. No workflow is wired to the tool. Decisions: ADR-0021 and ADR-0022 (both Accepted).

## Multi-repository spec-run

`/spec-run <spec> --repo <directory>=<base-branch> …` runs one shared specification of a
project whose root holds the knowledge base but is not a git repository, across the declared
git repositories directly under that root (ADR-0024). Single-repository runs are unchanged
and never call the helper. `scripts/repo-set.py` classifies the root, runs the preflight per
repository (repository root, clean tracked tree, no unfinished operation, local base branch,
planned-branch collisions; with `--allow-pr` `origin` and `gh auth status`), routes every plan
leaf to one repository (`Repo` cell plus a `working_dir:` resolved from the T-XX directory),
builds the shared topological order, one stack per repository and the cross-repository
dependency list, names the earliest unfinished leaf, and reconciles recorded checkpoints
(missing branch, unexpected tip, base not an ancestor, commit off its branch, checkpoint
without `repo:`). Discovery records the set in task `## Repositories`; leaf blocks carry
`repo:`. No branch or pull request is based on another repository's branch; cross-repository
dependencies are recorded in the plan, the state and pull request bodies. `/restack` takes
`--repo`. Atomic workers whose repository has no local `.ai/` fall back to the umbrella
runbook and run its commands from the umbrella root (`bootstrap-atomic-execution → ## Context Bootstrap`). Acceptance: `python3 scripts/check-repo-set.py` (38 tests).

## Autonomous specification delivery

`/deliver-spec` authorizes one specification and one integration target for the
scope of the direct invocation. It keeps its session locks, hands an
exact reviewed draft to the existing development workflow and integrates the
distinct validated PRs in order using the active GitHub account. The session
checks current provider rules, retains unresolved operations and scoped decisions,
and verifies the results before advancing. Ordinary Finalization prepares the
archive; a separate verified PR publishes the eligible tracked closure files.

### Session locks

`scripts/delivery_locks.py` is the only owner of kernel locks for sessions. `SessionLocks`
takes the compatibility gate (`<git-common-dir>/orchestrail-delivery/lock`) in shared mode,
then the exclusive specification lock, then the exclusive worktree locks, each group in
sorted order, and releases all of them when one is refused. The specification lock uses the
name that the directory holds for the original file, or for the archived file when the original
is gone, so a record that names the file in another letter case or Unicode form shares one lock
with every other session. A standalone `--spec` and a binding without a record are refused under
another spelling. Lock files are private, stay in
`<git-common-dir>/orchestrail-locks/` and hold a diagnostic holder description; the kernel
lock alone decides ownership. `LockRefused` carries `spec-busy`, `worktree-busy` or
`legacy-session-active` and the holder fields. `held_locks` backs the read-only
`scripts/delivery-session.py --locks`. Earlier session code holds the gate exclusively, so
both versions exclude each other. `WriterLease` keeps that exclusive mode for CodeGraph
index builds. `SessionLease`, `Lease` and `RecoveryLease` in `scripts/delivery_state.py`
hold the session locks. `SessionLocks.ledger` adds a short exclusive lock around one
request that reads and replaces a dispatch ledger or checks and stores a provider effect or a
closure branch; when it stays busy for one second, the request is refused without a change.

The lock identity also covers tasks: `.ai/tasks/todo/<name>` and `.ai/tasks/completed/<name>`
are one specification, named by the todo path. A start that has yet to choose its worktree
opens `SessionLocks` with `own_checkouts=False` and names the worktree later with
`own_worktree`. `SessionLocks.allocation` holds `allocation.lock` for one short step and waits
at most 30 seconds (`allocation-busy`). A multi-repository run opens a standalone session at
the project root with one `--repo <directory>` per participating repository. `ProjectLease`
then holds the gate and worktree lock of each repository, and one specification lock under
`${XDG_STATE_HOME:-$HOME/.local/state}/orchestrail/locks/`, keyed by the project root and the
specification. The local branch of the base plays no part in a start; only the fetched origin
reference and the live tip are compared.

### Specification worktrees

`scripts/delivery_workspace.py` owns the worktree of a specification.
`scripts/delivery-session.py --provision --root --spec --base [--recreate PATH]` returns the
recorded worktree, adopts a suitable linked worktree, or creates
`<main checkout>/.worktrees/<stem>` on the branch `spec/<stem>` from the fetched base. The
record `<git-common-dir>/orchestrail-worktrees/<sha256 of the specification>.json` is the only
authority; its writer holds the specification lock. It is `intended` before Git creates the
worktree and `ready` after a check of path, branch, tip, lock and clean files. Every session in
a worktree with an `intended` record is refused. A repeated start completes a killed one when
the worktree is whole. An incomplete directory can hold somebody's files, so the refusal asks
the owner to check and delete it and to repeat the command. It prints the delete command only
while Git's own creation lock is there; for any other directory it names the cause and asks the
owner to restore it or move it away. Once it is gone, the repeated
command removes the stale registration and creates the worktree. It unlocks only its own
registration, and only when the lock reason is `initializing`, which Git sets during creation;
any other lock stops it. If the base has advanced, it first moves the home branch forward with
a compare-and-swap update; the optional field `moved_from` holds the earlier tip until the
worktree is ready.

`Provisioning.obstacle` alone decides whether an existing linked worktree is suitable. It runs
before the first write, under the worktree lock and after the wait for the allocation lock. A
lock, an unfinished Git operation or a leftover Git lock file makes a worktree unsuitable. An
adoption that stopped is finished only while its worktree still matches exactly. Otherwise the
run creates its own worktree and reuses the home branch only at the recorded tip and only when
no worktree holds it. If the adopted worktree or its stale registration holds the branch, the
refusal names the owner step. The run never unlocks, removes or switches such a worktree.

The main checkout keeps its branch, HEAD, index and
files; the shared writes are Git's worktree and reference data, the record, lock files and the
line `/.worktrees/` in `info/exclude`. No Git operation is forced. A sparse main checkout is
refused before any write, because Git copies its patterns to a new worktree. Paths are compared
by directory, because Git and the file system can spell one Unicode name differently.

The reply names ignored environment files that the worktree lacks, without reading them, and
the `setup:` command of the runbook in that worktree. `record-setup` stores its result, and
`begin-development` is refused while the last result is a failure and the runbook still
configures a setup command. A new delivery in a worktree
that waits with a drafted specification first fast-forwards its home branch to the live base,
or stops with `workspace-diverged`. When an interrupted fast-forward can have left the changed
paths, the refusal names them, asks the owner to check them and prints restore commands only
for files whose text one of both tips holds; every other file is named and has to be saved first. `--recreate` adds a missing worktree again only at the
recorded path that the owner names, and refuses a detached or locked registration. Before its
first Git write it sets the record to `intended` with the optional field `recreate`, the branch
to check out. Only a repeated `--recreate` finishes it, and then the record has its earlier
content with `setup` null, so the setup command is required again. Delivery
records name the workspace record in an optional `workspace` field and copy nothing from it; a
start or resume stops when that record is missing, damaged, ended or names another checkout.
Recovery and abandonment do not need it, because `root` in the delivery record names the
checkout. `--provision` rebuilds a missing record from the delivery that names it when `root`
is a registered linked worktree, with `created_by_run` false. It never overwrites a damaged one.
`scripts/delivery_state.py` loads the module only when a delivery opens, and it is one of the
deployed CodeGraph helper files. `scripts/check-delivery-workspace.py` holds its tests.

`scripts/delivery_cleanup.py` removes the worktree of a specification. The caller holds the
specification lock and the worktree lock. It checks every condition before the first write, copies
the ignored evidence to `<common-dir>/orchestrail-archive/<sha256 of spec>/<UTC timestamp>/`, writes
`manifest.json`, moves the scoped hook records to `hook-records/<kind>/`, repeats every check and
runs `git worktree remove` without force and sets the workspace record to `removed`. A repeated call
continues from the files alone. Records return to their place when the removal fails or a condition
fails after an interruption. It never fetches, forces or deletes a branch.
It compares the worktree with the lists of Git by its own walk and reads the state that belongs only
to the worktree: its HEAD log, its own references and repositories of submodules.
`scripts/check-delivery-cleanup.py` holds the tests.

### Number reservation

`scripts/delivery_numbers.py` owns the numbers of specifications, decision records and bugfix
tasks. `scripts/delivery-session.py --allocate <spec|adr|bugfix> --root --slug` reserves the next
number of one kind and prints it padded. It holds the shared compatibility gate and the allocation
lock, but no specification or worktree lock, because no checkout changes. All sources are read
after the lock is held: the files of the asking checkout, of every registered worktree and of the
main checkout, the commits of worktrees, local branches and `refs/remotes/origin/*`, and the
earlier reservations in `<git-common-dir>/orchestrail-allocations/<kind>.json`. `main_checkout`
finds the main checkout of a submodule or a separate Git directory through `core.worktree`,
because `git worktree list` names the Git directory there. It stops the reservation when the
checkout cannot be located or belongs to another repository. The number of Git commands does not
grow with the number of branches. The file is replaced durably before the reply, so a killed run
leaves a gap and never a second owner. A damaged or non-private file, a file without room below
`RESERVATION_LIMIT`, a directory that cannot be listed and an unreadable commit or directory
object stop the reservation; the file is never overwritten then.

`collisions(root, merge_base, head, live_tip)` compares the entries that a pull request adds with
the live base and returns kind, number and both paths. It refuses a first commit that is not a
merge base of the other two, such as the start of a stack whose first part is merged.
`refuse_collisions` raises `number-collision` for collisions. Both only read local objects; missing
objects and history are refused and not fetched.
Kinds are numbered independently: the task directory of a specification carries the number of that
specification and collides with no bugfix. `scripts/check-delivery-numbers.py` holds the tests.

### Integration lock and moved base

`Checkpoints` in `scripts/delivery_controller.py` serializes merges into one base of one origin.
`acquire-integration` makes one attempt on the integration lock of `SessionLocks`; the caller
repeats it, and a lock that is still held after 1200 seconds gives `integration-lock-timeout`.
`begin_publication` refuses a merge without the lock, on a fetched base that the plan does not
contain, or with a number collision; a retarget needs no lock. The session frees the lock itself
when a result is confirmed, a check is waited for or started, or the run reports a blocker, and
at its end. A pending provider effect keeps the lock while the session lives and afterwards
protects the base through its record. `exclusive_publication` covers the overlap check and the
stored effect or closure branch with one short lock. With a recovery part it also covers the
measurement of the runtime directly before the first write. A slow version probe can therefore make
another delivery find this lock busy; it sends nothing and can ask again. The guarded attempt is
saved in `recovery_operations` of the delivery record before the request is returned, and its lost
reply stays open until a read-back settles it. `replan_merge` binds the next merge, also
that of a closure, to a tip that contains the planned one. `check_candidate` counts the tips whose
check a moved base invalidated, for the first plan and for later ones, and stops with `base-moving`
at the third. `replace_plan` keeps the earlier intent in `superseded_plans` and gives a plan on
another tip a new polling window; attempts and retry delays carry over. `acquire-integration` is
refused while a candidate check of this session is open on the fetched base tip or on the first
parent of a confirmed merge. A check on a tip that the base left cannot be finished and approves no
plan, so it does not refuse the lock. When the provider merged on a later parent, the same write stores the
confirmed facts in `merged` and settles the effect, so a lost session continues with the same
observation. If the testing policy applies, the intent waits as `awaiting-candidate` for the check
of the merged tree. `unsuccessful` in `scripts/testing_candidate.py` decides whether that check
failed, also by another exception or a collection error. It compares the totals of errors, failures
and skipped cases, but not the total of tests, and accepts repeated cases, because the runner writes
such reports; `parse_native` still accepts only assertion failures as evidence. When the base changed closure paths, `rebuild_closure` plans the closure again on the live tip. It also plans a rebuilt closure again with other replacements while no review is accepted; `check_rebuild` counts only a moved base. `FirstClosure` in `scripts/delivery_closure.py` takes the recorded changes and files only from the first closure commit and renders the shared files with `delivery_knowledge.py` and `Relocation`. `closure_step` compares record, branch, index, worktree and base and names the next step with its exact command, so a lost session continues there; `step_command` is the only place that holds these commands. `open_paths` and `leftover_paths` compare content and mode and refuse foreign changes by name. `way_back` names a restore command only where it can lose no text; `is_committed` asks whether a commit that a ref reaches holds a text, and an unknown answer counts as no. `check_first_checkout` keeps the files of the first closure in the checkout until they are committed, and `begin_closure` stores them as Git objects; `store_first_tree` stores a missing one again while its file is intact. `check_detached_commit` asks for a name for a commit that no ref reaches before `create` or `switch` leaves it. `closure_step` keeps the integration lock only for a merge, and `rebuild_closure` always frees it; a pending provider effect keeps it in both cases. `closure_attempts` keeps every closure with its review. `scripts/check-delivery-rebuild.py` holds the tests.
The transport in `harness/claude/delivery` is not in use and may not send a merge until it takes
the integration lock through the session. `scripts/check-delivery-integration.py` holds the tests;
`tests/fixtures/native-reports.json` holds the recorded pytest reports that they use.

### Knowledge deltas and rendering

`scripts/delivery_knowledge.py` applies the recorded changes of a task to given contents of the shared
knowledge files. `parse_deltas` and `parse_replacements` validate the input, `record_delta` adds or
replaces one change, `render` returns all files with the conflicts by name, and `preview` shows a
reviewer the files before the reviews are checked. The module reads and writes no file and uses no
clock. A change that does not fit is skipped and reported; the other ones still apply. The replacements of a
file are written all together or not at all. A review binds
the SHA-256 of the file after all changes and before link relocation. `Relocation` in
`scripts/finalization_archive.py` relocates links in given contents with the code of the archive step.
The caller passes it to `render`, so `delivery_knowledge.py` imports only `finalization_support.py` and
`knowledge_markdown.py`. `scripts/knowledge_markdown.py` reads headings, sections, entries and tables. It
hides code, comments and raw blocks. Its docstring lists the known forms; a line in any other form, or one
that may show the wanted heading, entry or row, is reported as `structure-unclear`. It imports only the
standard library.
In the worktree of a specification, the Finalization command `render` applies the changes to the files at the
pinned base tip and stores the digests and conflicts in the journal before it writes. A closure rebuild
calls the module for the live base. `scripts/check-delivery-knowledge.py` holds the tests.

Finalization in such a worktree works on the home branch. The journal repository has `checkout`, the
base tip stays pinned, and the hook receipt has version 2 and is stored in
`orchestrail-finalize/<sha256 of the worktree path>/`. Every other run keeps version 1.
Because the tip stays pinned, the first `prepare` refuses a base on which a later step would stop. It
reads the files of that tip through `PinnedTree` and calls the planners of the archive step in
`scripts/finalization_archive.py`, which also count untracked files (`PlannedCheckout`). `unresolvable`
in `scripts/delivery_knowledge.py` names the recorded changes that conflict and that no permitted
replacement can resolve.
`scripts/check-finalization-worktree.py` holds the tests.

### Delivery recovery and abandonment

A record left with an intent or a pending provider effect blocks only the work it overlaps
until it is resumed, recovered or abandoned. `overlap` in `scripts/delivery_state.py` is the
one rule. `SessionLease`, `Lease`, the publication requests and `continuation` ask it with a
`Work` value (`write`, `start`, `resume`, `publish` or `merge`). An unresolved record stops
sessions for its specification or in its checkout. A pending effect stops requests for the
same pull request or branch and, unless it is a retarget, merges into the same base. A closure
branch that an open delivery reserved is refused to others as well. Any other
record of a specification that is not abandoned stops a second delivery of it.
`same_specification` in `scripts/delivery_locks.py` compares directory entries; when a
checkout or file is gone, spellings that some volumes treat as equal count as one
specification. A new record holds an optional `checkout` field, the checkout's Git directory
below the common directory, so a moved checkout still matches its record. A record stops
another checkout only with positive evidence that it belongs there. A linked worktree created
after the record is another one, even when Git gave it the same name. For an earlier record
whose path is gone, a linked worktree matches when Git still knows it at that path, or when it
has the name of that directory and Git rewrote its path after the record. A main checkout that
moved with an unresolved earlier record is not recognized, so it admits other specifications.
An unreadable record stops new deliveries, merges and `continuation`, and is
named; other sessions continue. Draft and development continue when the live base
descends from the recorded starting tip. `WriterLease` still refuses on every unresolved
record. `scripts/delivery-session.py --inspect` (only
`--root`) lists every unresolved record read-only, without the lease. `--recover KEY`
(with the requested `--spec`, `--origin`, `--target-tip`, `--repository-id`, optional
`--base` and `--run`) opens a session for that one record through `RecoveryLease`,
which takes the same session locks; only `blockers`, `status`, `recover`,
`abandon` and `recheck` run there. `recover` and `abandon` need a live authorization
naming the key and the current record digest, `{action, record, record_digest[, reason]}`; abandonment also needs a confirmation
`{action: abandon, record_digest, reason}` and evidence `{references, gaps}`. Stored
records and receipts are never authority. Recovery accepts authoritative
observations plus reachable Git objects and binds a moved spec only when the whole
stack is proven. Abandonment is an additive versioned `abandonment` disposition in
the same record: terminal, never complete, refused while a provider effect is
unresolved, replayed without a write. `recheck` lists every unresolved record, stops only on
one that overlaps the requested delivery or on an unreadable one, and repeats that delivery's
preflight. Decision: ADR-0050.

## CodeGraph project navigation

The managed helper verifies a pinned CLI release and projects eligible sources into a
private cache generation bound to each physical project root. Existing Git writer
leases protect managed index writes. The global Claude Code and Codex instructions
prepare and query the graph during project work and fall back to direct source search.
See [the navigation runbook](../../docs/CODEGRAPH.md) for verification and operation.

## Post-merge task closure mechanics

The finalization coordinator (`scripts/phase-finalize.py`) returns explicit Git action plans and coordinates evidence, locked revision-checked journals and no-overwrite archival. `finalization_support.py` owns strict paths, atomic writes and protected-state normalization; `finalization_evidence.py` owns read-only Git/PR checks; `finalization_archive.py` owns manifests, original snapshots, location resolution and separately recorded Markdown link relocation. Scoped hook authorization now checks the journal, exact action, mutable refs/protection/worktrees, immutable recovery pack and configured/effective remote transport. After a stacked delivery is merged one pull request at a time, a lower pull request head or remote branch advanced only by two-parent merges that bring in other recorded branches is accepted as a stack-merge head and reported in the candidate's `stack_merge_heads`; the remote deletion may lease that tip, the hook re-verifies it independently from the bound journal and local Git, and original tips alone define recovery. The single public phase owns sequence and semantic reconciliation; shared readers preserve the existing development endpoints and treat its additive marker independently. `finalization_attempts.py` records immutable failed/recovered command evidence offline, without issuing new deletion receipts. Per-operation checkpoints distinguish execution attempts from verified postconditions. `finalization_knowledge.py` captures typed current-record inventory before edits and accepts exact independently attested changes without staging or relaxing unrelated dirty-tree checks. `finalization_outputs.py` preserves large exact UTF-8 command output in immutable digest-bound artifacts; every authoritative journal write is bounded before replacement to remain readable by helpers and hooks. The standalone acceptance suites are mandatory sync preflight, outside the frozen validator inventory. Semantic knowledge, test and deployment verification remain externally attested with source provenance; these receipts are not fresh suite execution by the helper. See ADR-0025 and ADR-0045.

The finalization record: `scripts/finalization_record.py` owns the immutable tracked record `.ai/finalization-records/<task-name>.json` that `finish` writes, or that the finalization helper's `export-record --authorize` exports from an earlier journal. Completed tasks verify from it before any journal, an active task ignores it, and `scripts/delivery_closure.py` carries it to the integration branch with the archive move. See [ADR-0049](../adr/0049-finalization-record-trust-model.md) and `## Finalization record` in the Git finalization rule.


The read-only relocation verifier in `scripts/finalization_relocation.py` checks one pinned task
and specification relocation against bounded evidence, the original journal identity, exact
Git provenance, and tracked live bytes. The inspector can report verified current paths
without creating locks, assessing lifecycle actions, or issuing cleanup authorization.

## Harness migration status

Phase 1 integrated at `c7e986fbd79b01868efb8adc54dd1ba6ff379204`. It delivered the deployment engine,
standalone instruction checker and pinned inventory relocation checks. The Phase 2 source
uses the canonical rule names and workflow commands and supports verified read-only
finalization journal relocation. [ADR-0029](../adr/0029-task-011-instruction-contract-migration.md)
records the naming, deployment-target and inventory decisions. Whole-spec verification,
owner integration and live deployment each require their own evidence.

## Bounded tool output

An optional capture helper runs one authorized check exactly once and keeps its complete
output on disk while the model sees a bounded preview. `scripts/capture-output.sh` launches
the standard-library engine `scripts/capture-output.py`; the standalone suite
`scripts/check-capture-output.py` holds the fixture and text-contract cases.

- **Run.** `run` refuses arguments carrying a git, gh or logging word before any Git lookup
  or launch (`git-command-refused`, `log-step-refused`, exit 125, `started=no`), starts the
  child once in its own process group with standard input from `/dev/null`, drains both
  pipes into a staging directory, and publishes the artifact by rename. `--timeout-seconds`
  kills the process group; SIGINT, SIGTERM and SIGHUP are forwarded. Write errors, publish,
  sync, parse and preview-delivery failures keep the single launch and report
  `capture-partial`, `publish-failed`, `internal-error`, `store-sync-failed` or
  `preview-io-error`. The command outcome (`exit`, `signal`, `interrupted`, `timeout`,
  `launch-error`) and the capture status are recorded and reported independently; exit 0
  needs a complete capture of a zero exit.
- **Store.** `<git-common-dir>/orchestrail-output/<artifact id>/` (directories 0700, files
  0600, opened descriptor-relative without following links), shared by every worktree and
  invisible to `git status`. A published artifact is immutable apart from `reads.jsonl`
  appends and repair of an incomplete trailing record. The helper never deletes an
  artifact; operators remove the store while no task runs.
- **Preview.** At most the limit (8192 bytes by default, `limits` reports the minimum):
  header lines with the outcome, capture status, per-stream size diagnostics and parser
  counts, failing records first from the versioned parsers `pytest@1`, `unittest@1`,
  `orchestrail-validator@1` and `locations@1` (auto-selected by summary, counts only from
  tool summaries, long lines excluded, one streaming pass), stream excerpts, a `retrieve:`
  line and the output reference `OUTPUT <id> | sha256:<manifest digest> | <outcome> |
  capture:<status>`.
- **Retrieval.** `read` (an exact range or `--full`) and `verify` emit data only after the
  whole stored stream matches its strictly validated manifest; each read appends one record
  to the locked, self-repairing read log.
- **Guidance.** The on-demand rule `rules/contract-output.md` (Capture, Reading output,
  Evidence) is cited with section-selected mandatory loads by `/atomic-execution-tests`,
  `/atomic-execution-implement`, `/atomic-validation-check`, `/bugfix` and
  `/composite-validation`. `ORCHESTRAIL_OUTPUT_CAPTURE=off` disables `run`; workflows then
  use the native path, and so they do when the helper refuses or is unavailable.
- **Git rails.** The hook prefilter also forwards events naming `capture-output.sh`; the
  core recognises only `bash <literal absolute path ending in /scripts/capture-output.sh>`
  with `read`, `verify` or `limits`, or `run` with the helper's options, `--` and a literal
  child free of git or gh words. Every other wrapper form denies `unsupported-form` in a
  registered project. The helper is not a permission boundary.

[Bounded tool output decision](../adr/0036-task-016-bounded-tool-output.md)

## Sequential composite branches

Fresh single-repository tasks project dependencies into permanent delivery units.
`scripts/composite_stack.py` orders the units and their children and preserves started positions.
Existing branched tasks keep leaf delivery. The root integrates one reviewed child at a time
and runs every applicable post-merge command on the combined tree.

`scripts/composite_run.py` validates journals and reconciles Git facts without mutation. Its
`journal-path` command names the restack or composite journal of a task: the existing one, or a new
one scoped to a specification worktree. The hook reads shared journals and those of the command's
own worktree as one set; a damaged journal of another worktree has no effect.
`scripts/composite_review.py` projects record changes and checks review inputs and recovery boundaries.
The hook resolves the journal reader relative to its own trusted path and independently
checks Git history, local protection and worktrees. Textual enforcement requires owner approval.

`scripts/finalization_evidence.py` and `scripts/testing_candidate.py` select permanent
branches and retain leaf membership. Linear replay binds independent review to the new
generation. Temporary refs are never cleanup candidates for Finalization.

## Delivery-bound acceptance evidence

Finalization accepts a composite's recorded integration verdict only when its last binding note, with any provenance suffix removed, equals the subject computed from the recorded revision; the helper never runs a criterion and starts only `git` subprocesses. Contract surface:

- `scripts/finalization_evidence.py` parses the optional provenance suffix (`provenance=retroactive decision=<id>`, plus `revision=<commit>` for a composite without `branch:`) and matches bindings strictly or by suffix. The option `--composite-revision <full commit>` (valid only with `--composite-subject`, composite without `branch:`) only prints the binding computed at that commit and checks that the commit exists; it authorizes nothing. Authorization comes from the owner decision plus the `revision=` suffix, and at that point the reader checks that the commit is reachable from the integration branch, equals or descends from the recorded base, and that the composite spans one owning repository. A native-mode task gains no retroactive binding.
- A retroactive binding needs an owner decision (an attestation row of kind `retroactive-binding`, with project root, task name, composites and subject digests). Single use is enforced across tasks only: a decision id found in a journal of another task name is rejected, and the same task may repeat it. Authorized decisions are persisted in the journal list `retroactive_bindings`, reported as `retroactive_bindings` in the helper and finalization coordinator results, kept out of the attestations dict, and accompanied by a trust limitation stating that the earlier verdict was not re-verified. The archive audit re-checks the persisted journal rows and fails closed.
- `prepare` persists every verified composite binding in the journal list `composite_bindings` (`composite`, `binding`); later phases and the inspection of an archived task accept a composite when its last note equals the persisted binding, and take a retroactive decision from the matching `retroactive_bindings` row, instead of re-hashing the relocated tree. A differing journal binding or retroactive row is refused with `composite-incomplete`; behavior without a journal is unchanged. Specification 037.
- Instruction check for criterion kinds: `scripts/lint-instructions.py` rejects unmarked snapshot patterns and malformed `[pinned @ <revision>]` or `[measured @ <revision>]` markers in the acceptance criteria of `templates/spec.md` and of specifications numbered 036 or higher. It lives in the standalone lint, not in the frozen validator inventory. Authoring rule: `.ai/principles/coding.md → Acceptance criterion kinds`; readers: the readiness gate, decomposition and `## Criterion kinds` in `workflows/composite-validation.md`.
- [Retroactive binding](../../workflows/finalization.md#retroactive-binding)
  follows the [delivery-bound evidence contract](../../rules/contract-git-finalization-evidence.md#delivery-bound-acceptance-evidence).
  Deletion rules are unchanged. See [composite branches](#sequential-composite-branches).

Decision record: [ADR-0048](../adr/0048-task-036-delivery-bound-acceptance-evidence.md) (accepted).

## Risk-based testing methods

The [v1 protocol](../../docs/testing-methods-v1.md) distinguishes
[opted-in delivery](../../docs/TESTING-METHODS.md) from explicit standalone
advice. Advisory records and pilot results cannot authorize publication.
Adoption requires independent confirmation, current policy and fresh evidence
([ADR-0068](../adr/0068-testing-method-skills.md)).

Owned delivery reads the optional testing declaration from the selected Git base. The lease binds the reviewed draft and the shipped v1 policy. Enabled deliveries recheck the live integration branch, retaining superseded reviews by generation after an owner-approved policy change. Older and disabled deliveries keep their original route.

The coordinator attests separate participant identities and the source scope. The delivery session seals assessments under its lease. After checking live policy, use `testing_methods.current_plan` to bind evidence to a specific decision. Amendments archive the old plan, affected evidence and candidate acceptance.

The delivery session binds pre-change, validation and isolated fault observations to verified decisions and input fingerprints. `testing_evidence` checks regular-file trees and native pytest and Vitest JUnit reports, retains private artifacts and rechecks them on use. The coordinator observes the runner and confirms the independent reviewer's identity and authority.

`testing_candidate` freezes obligations for active tasks, shared branches and composites at the first applicable PR. Isolated checkout checks and independent impact reviews gate each publication attempt. Reconciliation compares the actual effect with the sealed proof.

`testing_pilot.Pilot` records private matched trials, assertion observations, per-arm costs, suspensions and independent recovery. The evaluator freezes tasks and execution conditions before intake, retains native artifacts and confirms their identity.

## Worker reasoning effort

The standalone offline resolver in scripts/effort-policy.py validates bounded requests and owner policy, computes a protected baseline and checks invocation-specific support. Lowering requires a pinned qualifying comparison. The mandatory reasoning rules preserve exact provider grants and separate recommendation, request, resolution and actual observations. Protected Effort Inputs accompany provider selections. Effort Decisions and Effort Bindings preserve dispatch and recovery evidence. The standalone check scripts/check-effort-policy.py exercises this contract separately from the frozen validator.
