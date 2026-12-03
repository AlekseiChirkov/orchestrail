# Integrate checkpoints into the review workflow

## Goal

Write the five bounded rule owners, worker delta references, vocabulary before rule usage, exact workflow routes and save transaction. Preserve inherited frozen assertions, packet handoff, manual flow, markers, and all known stop behavior.

## Context

- Dependency: T-04.
- Canonical specification: `.ai/specs/015-orchestrator-overhead.md`. Read the named acceptance criteria and the related Data Model and Contracts & Interfaces tables before editing.
- Follow the repository's test-first, read-only evidence and single-writer contracts. The coordinator owns Git operations and shared records. The worker owns its scoped implementation and standalone tests.

## Scope

- **In scope:** Write the five bounded rule owners, worker delta references, vocabulary before rule usage, exact workflow routes and save transaction. Preserve inherited frozen assertions, packet handoff, manual flow, markers, and all known stop behavior.
- **Out of scope:** Other leaves, changing existing test expressions or expectations, new run-log vocabulary or effects outside the declared helper interface.
- **Target files:** scripts/check-controller-step.py, .ai/principles/domain.md, rules/contract-checkpoints.md, rules/contract-checkpoint-stops.md, rules/contract-checkpoint-manual.md, rules/contract-delta-operations.md, rules/contract-delta-policy.md, rules/contract-orchestration-state.md, rules/protocol-orchestration-escalation.md, workflows/spec-run.md, workflows/atomic-execution-finalize.md, workflows/atomic-validation-close.md, workflows/atomic-validation-propose.md, workflows/composite-validation.md

## Steps

1. Add scoped assertions to the standalone suite and capture the expected failed results. Report the stable digest, failure evidence and test paths for the test-only checkpoint.
2. Implement the smallest complete behavior after the test checkpoint is committed.
3. Run the new and existing applicable checks, retain their exact output and return the adopted trade-offs and evidence.

## Acceptance Criteria

- Verify AC-06, AC-08, AC-10 workflow, AC-13 drift, AC-20 route, AC-21 rule, AC-22 rule, using exact source observations and isolated Git fixtures when called for.
- Preserve all previously verified checkpoint behavior and byte-preservation rules.

## Test Plan

- **Level:** integration and contract.
- **Scenarios:** AC-06, AC-08, AC-10 workflow, AC-13 drift, AC-20 route, AC-21 rule, AC-22 rule.
- **Edge cases:** malformed artifacts, repeated execution, absent or changed prerequisites and containment, as applicable to this slice.
