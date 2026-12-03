# Build bounded checkpoint inspection

## Goal

Implement version, read-only Git facts, progress and plan readers, independent inspection, strict CLI and error envelope. Provide a shared path, journal and JSON foundation.

## Context

- Dependency: —.
- Canonical specification: `.ai/specs/015-orchestrator-overhead.md`. Read the named acceptance criteria and the related Data Model and Contracts & Interfaces tables before editing.
- Follow the repository's test-first, read-only evidence and single-writer contracts. The coordinator owns Git operations and shared records. The worker owns its scoped implementation and standalone tests.

## Scope

- **In scope:** Implement version, read-only Git facts, progress and plan readers, independent inspection, strict CLI and error envelope. Provide a shared path, journal and JSON foundation.
- **Out of scope:** Other leaves, changing existing test expressions or expectations, new run-log vocabulary or effects outside the declared helper interface.
- **Target files:** scripts/controller-step.py, scripts/check-controller-step.py

## Steps

1. Add scoped assertions to the standalone suite and capture the expected failed results. Report the stable digest, failure evidence and test paths for the test-only checkpoint.
2. Implement the smallest complete behavior after the test checkpoint is committed.
3. Run the new and existing applicable checks, retain their exact output and return the adopted trade-offs and evidence.

## Acceptance Criteria

- Verify AC-02 and AC-16 applicable base cases, AC-13 version, AC-17, AC-20 containment, AC-21 inspection, using exact source observations and isolated Git fixtures when called for.
- Preserve all previously verified checkpoint behavior and byte-preservation rules.

## Test Plan

- **Level:** integration and contract.
- **Scenarios:** AC-02 and AC-16 applicable base cases, AC-13 version, AC-17, AC-20 containment, AC-21 inspection.
- **Edge cases:** malformed artifacts, repeated execution, absent or changed prerequisites and containment, as applicable to this slice.
