# state-archive — task-016-bounded-tool-output

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis
### Goal
Let workers run test, lint, build and validator commands through an optional standard-library helper that executes the exact argument vector once, stores both output streams unmodified with an integrity manifest under the repository's Git common directory, and returns a bounded preview with separate command and capture outcomes; workers find failure details first and retrieve or verify the exact stored bytes, the git-rails hook recognizes the literal wrapper form, five check-running workflows cite one new on-demand output rule, and the helper stays optional with the authorized native path preserved.

### Affected Parts
- New helper: `scripts/capture-output.sh` (Bash launcher) and `scripts/capture-output.py` (Python 3.11+ standard-library engine with `run`, `read`, `verify`, `limits`), artifact store `<git-common-dir>/orchestrail-output/` (outside the work tree).
- New standalone acceptance suite `scripts/check-capture-output.py`, outside the frozen validator inventory and the `tests/` source guard.
- Git rails: `hooks/git-rails.sh` raw prefilter and `hooks/git_rails.py` Bash script-operand handling (capture-wrapper recognition only); one line in `harness/claude/capabilities.md`.
- Instructions: new `rules/contract-output.md` (kind `contract`, `load: on-demand`); insertions and `loads:` entries in `workflows/atomic-execution-tests.md`, `workflows/atomic-execution-implement.md`, `workflows/atomic-validation-check.md`, `workflows/bugfix.md`, `workflows/composite-validation.md`; additive rule-inventory expectations in `scripts/check-lint-instructions.py`.
- Documentation and knowledge: `docs/USAGE.md`, `scripts/README.md`, `.ai/context/runbook.md`, `.ai/principles/domain.md`, `.ai/memory/architecture.md`, a new ADR and `.ai/adr/index.md`; identity-ledger row in `.ai/tasks/completed/task-002-git-source-of-truth/state.md` only if a pinned `docs/USAGE.md` line moves.
- Effects: new optional behaviour only; no change to the validator, `tests/`, the run log, permission files, status vocabularies or test-first order.

### Codebase Analysis
Prerequisites verified at `e732e29`: specs 007, 011, 012, 013 and 014 are completed (`.ai/specs/completed/`); `scripts/measure-context.sh`, `scripts/lint-instructions.py`, `tests/golden-runs.py` and `tests/workflow-instructions.py` exist. Spec 017 is not delivered, so C-5 rows 3a and 5 use spec 016's own text. Nothing named `capture-output` exists in `scripts/`, `hooks/`, `rules/`, `workflows/`, `harness/` or `tests/`.

Files read (reason):
1. `hooks/git-rails.sh` — read to verify the raw git/gh prefilter (`relevant()`, delimiter class) and the fast-path exit before Python.
2. `hooks/git_rails.py` (lines 1395–1475, 1690–1710) — read to verify script-operand scanning, `exact_command_string`, opaque handling and registry anchoring (`resolve_items` → `unsupported-form`).
3. `workflows/atomic-execution-tests.md` — read to verify the C-5 anchors (Step 4 items, characterization items, both fenced templates) and the 013 `loads:` block; spec line citations have shifted, anchors are by section.
4. `workflows/atomic-execution-implement.md` (`## Final Verification`, `## Test Set Discipline (GREEN)`) — read to verify the C-5 row 2 anchor and that added tests are allowed during GREEN.
5. `workflows/atomic-validation-check.md` — read to verify step 5 and the `green` TDD check anchors.
6. `workflows/bugfix.md` (headings) — read to verify Steps 1, 3, 4, 5 and `## Reproduction`.
7. `workflows/composite-validation.md` — read to verify `## Context Bootstrap` and its `loads:` list.
8. `scripts/context-pack.sh` — read to verify the launcher precedent (Python check, CDPATH-safe directory, `exec python3 -I`).
9. `scripts/validate-contracts.sh` (targeted greps) — read to verify that the hook acceptance (`tests/git-rails.sh`) runs inside the default validator and which capability-record fields are pinned exactly once.
10. `tests/hook-shell-quality.sh` (targeted) — read to verify that function fingerprints cover only the logging scripts, not `hooks/git-rails.sh`.
11. `harness/claude/capabilities.md` (targeted) — read to verify the `## git-rails` section layout and residual-risk rows.
12. `scripts/measure-context.py` and `scripts/check-lint-instructions.py` (targeted) — read to verify the `rule-unreachable` finding for an unloaded on-demand rule and the two closed rule inventories.

Files read: 12/12 (8 entry-points, 4 deeper). Knowledge, spec and task-record files are outside the budget (spec 015 file table, task-014 records, `tests/fixtures/validator-runtime/README.md` and its dependency list, `docs/MODEL-CATALOG.md`).

Findings:
- An on-demand rule outside every workflow's load closure is a `rule-unreachable` finding of `measure-context.sh check`, which sync runs before writing; the rule and its first workflow loads must land in one change.
- `scripts/check-lint-instructions.py` asserts the exact rule set twice; a new rule needs additive expectations there (precedent: task-014 amendment for `contract-context`). This file is in `scripts/`, so REQ-55 does not forbid it.
- The nested source guard under `tests/fixtures/validator-runtime/` hashes no file this delivery changes (none of the five workflows, neither hook file); no `tests/` change is needed.
- `scripts/check-context-tiering.py` pins whole lines in `/atomic-execution-tests`, `/atomic-execution-implement` and `/atomic-validation-check`; C-5 insertions must not split them.
- The pipeline has no mixed RED/characterization mode and requires at least two commits per subtask; AC-38's pre-existing hook decisions are therefore pins inside the hook leaf, added before its first code change.
- The `## git-rails` capability section is pinned by exactly-once field checks; one added line is safe if it duplicates none of them.

### Open Questions
None. The specification's Q-01, Q-02, Q-04 and Q-06 are non-blocking with recorded defaults (no permission-rule reading, manual removal only, four parsers, no shipped allow rules); Q-03 and Q-05 are resolved.

## Archived Solution Design — Variants
**Variant 1 — Single-file standard-library engine behind a Bash launcher (the specification's design).**
`scripts/capture-output.sh` checks Python and execs `scripts/capture-output.py`, one typed standard-library module holding `run`, `read`, `verify`, `limits` and the six C-8 seams as module-level functions; artifacts under `<git-common-dir>/orchestrail-output/`; one on-demand rule; hook recognition in the existing script-operand path. Advantages: matches the specification's named files and seam contract exactly; mirrors `scripts/context-pack.sh`/`context-pack.py` and the single-file `hooks/git_rails.py`; one import path for fault drivers. Disadvantages: one large engine file (estimated 1,500–2,000 lines). Risks: file size makes review heavier; mitigated by seven sequential leaves each adding one concern.

**Variant 2 — Engine split into stage modules behind one dispatcher.**
Separate `capture_store.py`, `capture_preview.py`, `capture_parsers.py` and `capture_retrieval.py` behind `scripts/capture-output.py`, following the golden-run stage-module precedent (ADR-0032). Advantages: smaller files, clearer ownership per leaf. Disadvantages: four extra top-level files outside C-9's list; the seam driver must patch functions across modules; the AC-29 import and subprocess scan covers several files. Risks: divergence from the specification's file contract and the AC-29/AC-30 assertions.

**Variant 3 — Shell-only wrapper using tee, head and tail.**
Advantages: no Python. Disadvantages: no concurrent bounded draining, no exact unit-aligned layout, no integrity verification or strict manifest; contradicts Scope item 1 (Python 3.11+ engine) and the rejected alternatives in the specification's Notes. Risks: lost exit statuses and unverifiable evidence.

## Archived Solution Design — Rejected
- Variant 2 (stage modules) and Variant 3 (shell-only wrapper) for the reasons above.
- Five leaves following the implementation-order hint literally; a pins-only characterization leaf; separate rule and workflow leaves (plan.md → Decomposition Decisions).
