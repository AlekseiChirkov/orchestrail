## Goal
Operators find bounded tool output documented in the usage manual, runbook, scripts index, domain vocabulary, architecture snapshot and an Accepted decision record, and the delivered tree passes the unchanged validator, context meter, instruction lint, offline regression suite and staged deployment of the new rule.

## Context
- Dependencies: T-01–T-06 (documents describe delivered behaviour; the gates run on the complete tree).
- Constraints: spec 016 C-9 content list, REQ-57, REQ-59 (size diagnostics only, no statement that the helper saves tokens, cost or time), AC-36's sentence search; `.ai/principles/coding.md → Documentation` (quoted counts updated in the same change; the identity ledger in `.ai/tasks/completed/task-002-git-source-of-truth/state.md` pins lines of `docs/USAGE.md`, so a line inserted above a pinned line refreshes that ledger row in the same change, and only the full validator detects a miss); ADR schema of `/validation-finalize → ## Instructions → ### ADR schema`; take the next free ADR number at implementation time (0035 at `e732e29`, unless the parallel orchestrator-overhead delivery has claimed it); delivery gates AC-34, AC-35 and AC-37 run outside the fixture runner (C-8), the full validator alone with nothing else in parallel (about 34–52 minutes, `.ai/context/runbook.md`), isolated PATH guidance for a mise shim per the runbook.
- Reason: documentation and the integrated delivery gates are one verification component that only makes sense on the complete tree.

Off-limits: no change to `scripts/validate-contracts.sh` or any file under `tests/`; no change to `tests/golden` expected results; no installation into the operator's home (staging only); no claim of savings or paid comparison.

## Scope
- **In scope:** `docs/USAGE.md` "Bounded tool output" section (capture, preview lines, retrieval, verification, disable switch, storage and manual removal); `scripts/README.md` rows for the helper and its suite; `.ai/context/runbook.md` suite command, disable switch and store removal; `.ai/principles/domain.md` terms "Captured run", "Output artifact", "Preview", "Output reference"; `.ai/memory/architecture.md` scripts table, inventory counts and rule count; a new Accepted ADR with the C-9 content and its `.ai/adr/index.md` row; the identity-ledger row refresh when a pinned `docs/USAGE.md` line moves; AC-36 suite cases; the four delivery gates.
- **Out of scope:** behaviour changes to the helper, hook, rule or workflows (earlier leaves); `docs/PIPELINE.md` and other documents not named in C-9.
- **Target files:** `docs/USAGE.md`, `scripts/README.md`, `.ai/context/runbook.md`, `.ai/principles/domain.md`, `.ai/memory/architecture.md`, `.ai/adr/index.md`, `.ai/adr/<next number>-bounded-tool-output.md`, `.ai/tasks/completed/task-002-git-source-of-truth/state.md` (ledger row only, when required), `scripts/check-capture-output.py`

## Steps
1. Add the AC-36 documentation cases to the suite: listed items present, ADR indexed as Accepted, and no added sentence containing `sav` together with `token`, `cost` or `time` under the AC-36 sentence split.
2. Write the `docs/USAGE.md` section and refresh any identity-ledger row whose pinned line moved.
3. Add the `scripts/README.md` rows for `capture-output.sh`, `capture-output.py` and `check-capture-output.py`.
4. Add the runbook entries: `python3 -I scripts/check-capture-output.py`, `ORCHESTRAIL_OUTPUT_CAPTURE=off`, and manual removal of `<git-common-dir>/orchestrail-output/` while no task runs.
5. Add the four domain terms and update the architecture snapshot's scripts table, inventory counts and rule count from the actual tree.
6. Write the Accepted ADR (optional helper and native fallback, store location, git/gh/log-step refusal and why, exit mapping, 8192-byte initial preview policy, no automatic deletion, no spec 013 evidence-format registration, disable switch, not-a-permission-boundary limitation, wrapper recognition in git rails) and index it.
7. Run the suite and `bash scripts/measure-context.sh check --root .`, `python3 -I scripts/lint-instructions.py`, `python3 -I tests/golden-runs.py`, `bash scripts/sync.sh --from "$(pwd)" --stage <empty temporary directory>` with byte comparison of both staged `rule-contract-output/SKILL.md` files, and finally the full `bash scripts/validate-contracts.sh` alone.
8. Record the `measure --workflow` mandatory-word figures of the five workflows before and after the delivery (NFR "Instruction load", recorded, not gated) and the suite's elapsed times for 1-byte and 64 MiB runs (NFR "Runtime overhead").

## Acceptance Criteria
- AC-01 (spec AC-36): the C-9 files contain the listed items (four domain terms, script rows, runbook suite command, disable switch and store removal, the USAGE section), the new ADR is indexed with status Accepted, and no added sentence states that the helper saves tokens, cost or time by the AC-36 search.
- AC-02 (spec AC-34): `bash scripts/validate-contracts.sh`, `bash scripts/measure-context.sh check --root .` and `python3 -I scripts/lint-instructions.py` exit 0, and `git diff --name-only <first leaf base_commit>..HEAD -- scripts/validate-contracts.sh tests/` is empty.
- AC-03 (spec AC-35): `python3 -I tests/golden-runs.py` exits 0 with its expected results unchanged.
- AC-04 (spec AC-37): staging the declared adapters into an empty temporary directory produces `<dir>/.claude/skills/rule-contract-output/SKILL.md` and `<dir>/.codex/skills/rule-contract-output/SKILL.md`, both byte-identical to `rules/contract-output.md`, without installing into the operator's home.

## Test Plan
- **Level:** contract, smoke — documentation text contracts in the suite (contract) and the delivered-tree validator, meter, lint, offline regression and deployment staging gates (smoke).
- **Scenarios:**
  - AC-01 → suite cases for each listed item, the index row status and the sentence search over added lines.
  - AC-02 → three commands exit 0; frozen-path diff empty.
  - AC-03 → offline suite exit 0; expected-results diff empty.
  - AC-04 → staged files exist and compare byte-identical to the source rule.
- **Edge cases:** a pinned ledger line shifted by the USAGE insertion, ADR number taken by a parallel delivery, a mise shim breaking isolated-PATH fixtures, sentences split across lines, a skipped optional hygiene check reported as a skip rather than a failure.
