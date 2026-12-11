## Goal
Verify release and discovery evidence as a verified part of local project navigation.

## Context
- Dependencies: T-04, T-05.
- Constraints: Preserve existing permissions, Git history, project settings and direct-search fallback.
- Reason: One end-to-end verification path with runbook and reproducible observations.

Off-limits: External project roots, unverified installations, user services and unrelated workflow behavior.

## Scope
- **In scope:** REQ-09 and system evidence for REQ-01, REQ-03, REQ-08, REQ-11 and REQ-14. AC-01, AC-06 and AC-15.
- **Out of scope:** Behavior owned by the other leaves and automatic modifications to consumer configuration.
- **Target files:** `scripts/check-codegraph-acceptance.py`, `docs/CODEGRAPH.md`

## Steps
1. Define the fixed paired workloads and capture normalized harness-visible discovery operations.
2. Exercise real release setup, query and source mapping for Linux and macOS on both architectures.
3. Capture fresh Claude Code and Codex session and supported worker evidence against staged instructions.
4. Document approved operation, direct fallback and exact verification commands without machine-specific paths.

## Acceptance Criteria
- The paired benchmark reports identical expected facts and at least one fewer warm discovery call for a relationship task.
- All four real platform release traces and the required fresh-session traces show the specification’s observed setup, evidence and fallback outcomes.
- Record observed host, runtime, discovery-call counts and test command output accurately and mark any unavailable measurement explicitly.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - Scenario 1: The paired benchmark reports identical expected facts and at least one fewer warm discovery call for a relationship task.
  - Scenario 2: All four real platform release traces and the required fresh-session traces show the specification’s observed setup, evidence and fallback outcomes.
  - Scenario 3: Record observed host, runtime, discovery-call counts and test command output accurately and mark any unavailable measurement explicitly.
- **Edge cases:** Permission denial, invalid or missing data, interference and retry where they affect this boundary.
