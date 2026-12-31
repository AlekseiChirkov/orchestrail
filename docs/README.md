# docs/ — documents about Orchestrail

Everything here is *about* the system; the system itself is `workflows/`, `rules/`,
`principles/`, `templates/`, and `scripts/`. Placement rule:
`.ai/principles/coding.md → Document placement`.

## Manuals

- [Optional features](OPTIONAL-FEATURES.md) — setup, fallbacks and evidence
- [Contributing](CONTRIBUTING.md) — change procedure, offline checks and audits
- [Release checklist](RELEASE-CHECKLIST.md) — candidate evidence and owner approvals
- [Worked example](examples/flat-task/README.md) — a hand-authored reference task

- [Commands](reference/commands.md), [rules](reference/rules.md) and [statuses](reference/statuses.md)
- [Harness capability matrix](harness-matrix.md) and [generation manifest](reference/manifest.json)
- [Pipeline reference](PIPELINE.md) — phase order, command map and status glossary
- [USAGE.md](USAGE.md) — operating manual: setup, project initialisation, daily workflow, command reference, status formats, post-merge finalization, hook coverage and exact retrospective timing
- [Repository scripts](../scripts/README.md#exact-run-timing) — finalization helpers, recovery, staged sync, explicit-file timing and dependencies
- [PARALLEL-EXECUTION.md](PARALLEL-EXECUTION.md) — scheduling controls, release qualification and offline recovery
- [SPEC-RUN-QUICKSTART.md](SPEC-RUN-QUICKSTART.md) — operating procedure for `/spec-run`
- [Golden-run operating manual](GOLDEN-RUNS.md) — offline checks, approved experiments, evaluation and reports
- [CodeGraph navigation](CODEGRAPH.md) — project setup, direct search fallback and acceptance evidence
- [Obligation coverage](OBLIGATION-COVERAGE.md) — optional check of reading and proof for one task, input, exit codes, limits and rollback
- [Context requests](CONTEXT-REQUESTS.md) — optional commands for one more section, checks at a boundary and repeated reads, with limits and rollback
- [Workflow economics](WORKFLOW-ECONOMICS.md) — optional offline command for the register, sample size and savings report of a frozen plan: inputs, example, formulas, outcomes, limits, approvals and rollback
- [Finalization events](FINALIZATION-EVENTS.md) — optional private record of each verified finish: policy, start, leases, triage, repair, limits and rollback
- [Independent retrospective review](RETROSPECTIVE-REVIEW.md) — optional local command and workflow for one verified finish or notice: policy, example, depths, roles, trial register, audit, limits, approvals and rollback
- [Verified recovery](VERIFIED-RECOVERY.md) — optional command for interrupted `/spec-run` tasks, pin, workers, checks, resume, grants, limits and rollback
- [Worker reasoning effort](EFFORT-POLICY.md) — policy rules, qualification, offline examples and rollback
- [MODEL-CATALOG.md](MODEL-CATALOG.md) — optional cached selection, explicit refresh/rollback, provider-column compatibility and offline helper examples
- [Offline review comparison](offline-review/README.md) — operator procedure, synthetic rehearsal and paired decision checks

## Audits (`audits/`)

- [Rule migration semantics record](audits/2026-11-25-rule-migration-map.md) — parent section digests, current readers, superseded checks, retained names, size exceptions and reference repairs
- [Rules and workflows audit](audits/2026-11-17-rules-workflows-audit.md) — pinned audit of every rule, workflow and harness adapter before the naming migration: migration map, statement coverage, 72 findings (15 major, 9 blocking the migration) and seven proposed amendments to the migration specification, with the machine-readable inventory and assessment beside it; independently reviewed and accepted by the owner on 2026-11-18
- Historical specification delivery review (`2026-11-06-specification-delivery-review.md`) — never committed to the repository; the 2026-11-06 progress entry summarizes its conclusions on all 23 specifications
- Historical usage telemetry review (`2026-10-30-usage-telemetry-review.md`) — removed from the tree on 2026-11-06; do not use it as evidence of delivery
- Historical workflow clarity and size audit (`2026-10-28-workflow-clarity-and-size.md`) — unavailable in the current tree; do not use it as evidence of delivery
- Historical hook logging final review (`2026-10-26-hook-logging-final-review.md`) — removed from the tree on 2026-11-06; do not use it as evidence of delivery
- Historical `/spec-run` audit prompt (`AUDIT-PROMPT.md`) — removed from the tree on 2026-11-06
- Historical logic audit and its fix specification (`2026-07-21-logic-audit-fixes.md`) — removed from the tree on 2026-11-06; do not use it as evidence of delivery

## Analysis (`analysis/`)

- [Parallel implementation prompt](analysis/2026-12-29-parallel-implementation-prompt.md) gives a fresh orchestrator the dependency graph, assignments and verification plan for 050–063.

- [Residual improvement risks](analysis/2026-12-29-improvement-risk-review.md) records offline evidence, remaining uncertainties and recommended activation gates.

- [Continuous improvement](analysis/2026-12-29-continuous-improvement.md) covers the source audit, design alternatives, decision authority, delivery sequence, economic tests and independent review.

- [Standalone suite corrections](analysis/2026-12-27-standalone-suite-corrections.md) records prior expectations and contract changes.
- [Host limitations](analysis/2026-12-27-standalone-suite-skips.md) lists owner-approved conditional skips by test.
- [Codex runtime qualification](analysis/2026-12-27-codex-runtime-qualification.md) records cold admission and reuse.

- [InvestAI testing pilot](analysis/2026-12-20-testing-method-pilot.md) compares three testing approaches on two full-risk tasks and records the missed deadline check and recovery.
- [Legacy workflow retirement verification](analysis/2026-12-11-legacy-workflow-retirement.md) records the owner-approved validator changes and the independent evidence.
- [Claude Code capability probe](analysis/2026-12-08-claude-capability-probe.md) — live worker, concurrent, worktree, messaging and local Git probes on Claude Code 2.1.339 that back the Claude capability records
- [Test suite acceptance](analysis/2026-12-04-test-suite-acceptance.md) — three consecutive qualifying cold-start runs per reference interpreter on a quiet host (666–757 s under CPython 3.12.16, 681–751 s under 3.14), the earlier series repeated after one controller test was tightened, the validator at one and four jobs with identical output and results, ten loaded instruction suite runs, a traced report-directory run, interpreter checks of the controller helper, the runner overhead, the coverage baseline's place in history and the review statement of every test-file change
- [Test suite baseline profile and budget](analysis/2026-12-04-test-suite-baseline.md) — one sequential cold-start run of every unit under CPython 3.12.16 and 3.14, validator result times and group counts, the slowest tests, resource, scale and skip-site inventories, the coverage baseline, the first full parallel run (955 s), ten loaded capture helper suite runs, a parallel budget recalibrated on them to 787 s and 822 s, and the second full parallel run at 761 s (3.12.16) and 733 s (3.14)
- [Suite watchdogs under CPU contention](analysis/2026-12-04-suite-hang-guards/suite-watchdogs-under-load.md) — every subprocess timeout of the instruction and knowledge inventory suites classified, the whole-repository calls raised to hang guards with tests that record them, and three loaded runs per suite under one busy loop per CPU
- [Controller helper under Python 3.11 and later](analysis/2026-12-03-test-suite-prerequisite-results/controller-helper-python-311.md) — the forward-reference repair, `version` under three interpreters, controller suite counts and unchanged validator results records
- [Controller packet read bound under the test runner](analysis/2026-12-03-test-suite-prerequisite-results/controller-packet-read-bound.md) — the packet-read test bound derived from the fixture's trailing lines, each read counted once, the suite under four temporary-directory lengths and two interpreters, and the runner command
- [Instruction suite under CPU contention](analysis/2026-12-03-test-suite-prerequisite-results/lint-suite-under-contention.md) — ten loaded runs before and after, the oracle watchdog raised to the hang guard, the restored audit receipts and unchanged validator results records
- [Validator results and timing evidence](analysis/2026-12-03-test-suite-prerequisite-results/validator-results-and-timing.md) — before-and-after validator streams, results records and acceptance group inner counts for the opt-in results file, group logs and timing lines
- [Instruction-tiering measurements](analysis/2026-12-02-context-tiering-measurement.md) — clean before-and-after records, verified provider manifests, scoped obligations and all nineteen audit dispositions
- [Specification reference review](analysis/2026-11-25-specification-reference-review.md) — numbering-related reference corrections, preserved report labels and remaining parallel-program reconciliation
- [Task and specification numbering review](analysis/2026-11-25-task-specification-numbering.md) — task-to-specification mapping, renamed directories and the journal-bound exception
- [Parallel execution specification review](analysis/2026-11-24-parallel-specification-review.md) — historical backlog ownership and the earlier composite-only design
- [Parallel subtask execution design](analysis/2026-11-24-parallel-phase-execution.md) — historical shared composite scheduling and candidate-side conflict recovery
- [Validator runtime specification review](analysis/2026-11-05-validator-runtime-review.md) — current test architecture, measured git-rails cost, corrected runtime requirements and independent validation cycles
- Historical usage telemetry specification review (`2026-10-27-usage-telemetry-spec-review.md`) — unavailable in the current tree, as is the later usage telemetry review; do not use either as evidence of delivery
- [2026-09-16-comparative-analysis.ru.md](analysis/2026-09-16-comparative-analysis.ru.md) — full analysis vs BMAD, Spec Kit, Kiro, OpenSpec, Superpowers, Agent OS, Conductor; pros/cons; fit; improvements (English translation of the historical Russian record)
- [2026-09-16-rules-workflows-naming-review.md](analysis/2026-09-16-rules-workflows-naming-review.md) — why five rule/workflow names collide, what differs, and renaming recommendations
- [2026-09-16-comparative-analysis-tldr.ru.md](analysis/2026-09-16-comparative-analysis-tldr.ru.md) — TL;DR of the above (English translation of the historical Russian record)

## Roadmap
Actionable improvements are specs, not documents: see [`.ai/specs/README.md`](../.ai/specs/README.md).
