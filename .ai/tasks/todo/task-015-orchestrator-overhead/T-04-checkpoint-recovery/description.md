# Verify receipts and recover interrupted checkpoints

## Goal

Implement receipt commit verification, ordered due events and exact reconciliation state machine, and journal-only summary. Exercise all listed interruptions, duplicate reports, manual routes and preserved test boundaries with real Git fixtures.

## Context

- Dependency: T-03.
- Canonical specification: `.ai/specs/015-orchestrator-overhead.md`. Read the named acceptance criteria and the related Data Model and Contracts & Interfaces tables before editing.
- Follow the repository's test-first, read-only evidence and single-writer contracts. The coordinator owns Git operations and shared records. The worker owns its scoped implementation and standalone tests.

## Scope

- **In scope:** Implement receipt commit verification, ordered due events and exact reconciliation state machine, and journal-only summary. Exercise all listed interruptions, duplicate reports, manual routes and preserved test boundaries with real Git fixtures.
- **Out of scope:** Other leaves, changing existing test expressions or expectations, new run-log vocabulary or effects outside the declared helper interface.
- **Target files:** scripts/controller-step.py, scripts/check-controller-step.py

## Steps

1. Add scoped assertions to the standalone suite and capture the expected failed results. Report the stable digest, failure evidence and test paths for the test-only checkpoint.
2. Implement the smallest complete behavior after the test checkpoint is committed.
3. Run the new and existing applicable checks, retain their exact output and return the adopted trade-offs and evidence.

## Acceptance Criteria

- Verify AC-01, AC-02, AC-04, AC-05 summary, AC-11, AC-15 receipt, AC-18, AC-22 recovery, using exact source observations and isolated Git fixtures when called for.
- Preserve all previously verified checkpoint behavior and byte-preservation rules.

- Use the same recovery evaluator for populated inspection journal events. Verify that inspection reports the highest attempt for each recorded kind and retains independent read behavior.

## Test Plan

- **Level:** integration and contract.
- **Scenarios:** AC-01, AC-02, AC-04, AC-05 summary, AC-11, AC-15 receipt, AC-18, AC-22 recovery.
- **Edge cases:** malformed artifacts, repeated execution, absent or changed prerequisites and containment, as applicable to this slice.
