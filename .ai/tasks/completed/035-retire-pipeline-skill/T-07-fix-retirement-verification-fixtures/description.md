# Reconcile the retained retirement verification fixtures

## Goal

All existing instruction, context, and migration suites verify the current retired command boundary while preserving their original historical evidence and active assertions.

## Context

- Dependencies: T-06-fix-historical-golden-attempts.
- Reason: The complete Linux runner found retained tests still expecting the obsolete executable source or constructing disposable installs without current shared retirement metadata. The current architecture inventory also kept the old workflow count.

## Scope

In scope: exact current and historical fixture inputs in instruction and context suites, reviewed defense of protected assertions, and final script guard pin updates for this task.

Out of scope: live deployment, new removals or skips, historical audit rewriting, unrelated coverage changes, and compatibility changes for supported commands.

Target files: scripts/check-context-tiering.py, scripts/check-lint-instructions.py, relevant reviewed verification metadata, .ai/memory/architecture.md

## Steps

1. Preserve the complete failed run and identify each failing inherited assertion.
2. Give synthetic source packages the exact production metadata they need.
3. Bind historical obligations and repairs to existing exact evidence. Keep active comparisons for surviving sources and verify no retired callable entry remains.
4. Re-run every affected suite and preserve the frozen coverage inventory and exact guard fingerprints.

## Acceptance Criteria

- Unmodified tests that previously failed on incomplete synthetic source fixtures now run through their original assertions and pass.
- Retained migration and context tests verify both historical evidence and present-day source with all their meaningful checks preserved.
- The full runner reports no unapproved coverage drop; the architecture inventory reports the actual current workflow count.

## Test Plan

- **Level:** integration and smoke
- **Scenarios:** reproduce failed Linux suites on the fixed source baseline, verify each exact repair and scope, then run the complete suite.
- **Edge cases:** exported packages without Git metadata, relocated roots, preserved historical source, and active source retirement.
