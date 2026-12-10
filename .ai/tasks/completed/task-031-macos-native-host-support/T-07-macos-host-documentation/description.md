## Goal
`docs/USAGE.md`, `.ai/context/environment.md` and `.ai/context/runbook.md` state macOS 26 or later
as supported with Bash 5.1+, Python 3.11+, Git, `jq` and `flock` on PATH ahead of the system tools,
the harness PATH requirement for hooks, and that neither GNU coreutils nor a manual `TMPDIR`
export is required.

## Context
- Dependencies: T-06 (stack parent; documents delivered behavior).
- Constraints: spec REQ-12, AC-14, D-01, D-02; current text `docs/USAGE.md:263-268`,
  `.ai/context/environment.md:75-80`, `.ai/context/runbook.md:14-15`; the identity ledger in
  `.ai/tasks/completed/task-002-git-source-of-truth/state.md` pins line numbers in
  `docs/USAGE.md` — refresh its row if lines above a pinned line move
  (`.ai/principles/coding.md → ### Documentation`).
- Reason: documentation of the host baseline is one unit verified by reading.

Off-limits: pipeline identifiers in `docs/USAGE.md`; documenting unverified macOS versions.

## Scope
- **In scope:** the three documents' macOS host text; the ledger row refresh if needed.
- **Out of scope:** the ADR and its index (written by the orchestrator at design).
- **Target files:** `docs/USAGE.md`, `.ai/context/environment.md`, `.ai/context/runbook.md`,
  `.ai/tasks/completed/task-002-git-source-of-truth/state.md` (only if a pinned line moves).

## Steps
1. Rewrite the macOS host paragraph in `docs/USAGE.md` (prerequisites, harness PATH, no GNU
   coreutils, no manual `TMPDIR`).
2. Update `.ai/context/environment.md → ## Host` with the same facts and the macOS 26 baseline.
3. Replace the runbook macOS workaround note.
4. Refresh the identity ledger row if a pinned `docs/USAGE.md` line moved; run the full validator.

## Acceptance Criteria
- AC-14: both `docs/USAGE.md` and `.ai/context/environment.md` name macOS 26 or later, list Bash
  5.1+, Python 3.11+, Git, `jq` and `flock`, state the harness PATH requirement, and neither
  requires GNU coreutils or a manual physical `TMPDIR`.
- `.ai/context/runbook.md` no longer instructs a manual physical `TMPDIR` or GNU coreutils on macOS.
- The full validator reports `Failed: 0` (identity ledger and links intact).

## Test Plan
- **Level:** none for the prose itself; the existing validator (smoke) still runs for the ledger.
- **Scenarios:**
  - AC-14 → reviewer reads both documents and checks each listed fact.
  - runbook → reviewer confirms the workaround note is replaced.
  - ledger → full validator passes.
- **Edge cases:** moved pinned lines in `docs/USAGE.md`.
- **Justification (only when Level is none):** documentation-only change. unit: no logic;
  integration: no boundary crossed; contract: no interface produced or consumed; smoke: no
  validating tool asserts prose content, and the existing ledger check already runs in the validator.
