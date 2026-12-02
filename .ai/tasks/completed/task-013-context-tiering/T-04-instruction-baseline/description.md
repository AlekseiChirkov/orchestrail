# Capture the baseline instruction closure

## Goal

Capture the baseline instruction closure for the instruction-tiering delivery.

## Context

- Dependencies: T-03.
- Constraints: Keep production stops, protected state, frozen acceptance and existing tool behavior outside the documented changes.
- Reason: A separate observable contract and test-first checkpoint.

Off-limits: Editing the task specification or unrelated workflows, weakening existing checks, changing policy behavior, altering paid-run expectations or faking evidence.

## Scope

- **In scope:** Capture the baseline instruction closure.
- **Out of scope:** Other planned delivery slices and unrelated behavior.
- **Target files:** workflows/*.md, rules/*.md, harness/claude/always-on.md, harness/codex/always-on.md, scripts/check-context-tiering.py.

## Steps

1. Freeze a checker for the original load inventory and approved baseline source changes.
2. Declare current loads and name global rules while preserving original instruction prose.
3. Pin the clean baseline commit and validate isolated deployment and current-loading evidence.

## Acceptance Criteria

- Every workflow has a declaration and canonical citation with existing prose unchanged apart from authorized baseline lines (AC-23).
- The only baseline is the reviewed declaration commit; its measured load reasons are backed and its deployment manifests bind both harnesses to that full commit (AC-03, AC-23).

## Test Plan

- **Level:** contract, integration.
- **Scenarios:**
  - Every workflow has a declaration and canonical citation with existing prose unchanged apart from authorized baseline lines (AC-23).
  - The only baseline is the reviewed declaration commit; its measured load reasons are backed and its deployment manifests bind both harnesses to that full commit (AC-03, AC-23).
- **Edge cases:** Malformed or missing input, boundary values, interrupted actions and unchanged legacy input where applicable.
