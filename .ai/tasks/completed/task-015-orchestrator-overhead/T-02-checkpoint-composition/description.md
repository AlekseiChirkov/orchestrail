# Compose checkpoint attempts and messages

## Goal

Implement write-free attempt and composition including strict report forms, canonical report bytes, active lineage, note-entry parsing, exact dirty and staged test paths, frozen tests, deltas and latest role packet fields.

## Context

- Dependency: T-01.
- Canonical specification: `.ai/specs/015-orchestrator-overhead.md`. Read the named acceptance criteria and the related Data Model and Contracts & Interfaces tables before editing.
- Follow the repository's test-first, read-only evidence and single-writer contracts. The coordinator owns Git operations and shared records. The worker owns its scoped implementation and standalone tests.

## Scope

- **In scope:** Implement write-free attempt and composition including strict report forms, canonical report bytes, active lineage, note-entry parsing, exact dirty and staged test paths, frozen tests, deltas and latest role packet fields.
- **Out of scope:** Other leaves, changing existing test expressions or expectations, new run-log vocabulary or effects outside the declared helper interface.
- **Target files:** scripts/controller-step.py, scripts/check-controller-step.py

## Steps

1. Add scoped assertions to the standalone suite and capture the expected failed results. Report the stable digest, failure evidence and test paths for the test-only checkpoint.
2. Implement the smallest complete behavior after the test checkpoint is committed.
3. Run the new and existing applicable checks, retain their exact output and return the adopted trade-offs and evidence.

## Acceptance Criteria

- Verify AC-01 composition, AC-07, AC-09, AC-10 composition, AC-15 attempt and message, AC-16, AC-19, AC-20, AC-21, using exact source observations and isolated Git fixtures when called for.
- Preserve all previously verified checkpoint behavior and byte-preservation rules.

## Test Plan

- **Level:** integration and contract.
- **Scenarios:** AC-01 composition, AC-07, AC-09, AC-10 composition, AC-15 attempt and message, AC-16, AC-19, AC-20, AC-21.
- **Edge cases:** malformed artifacts, repeated execution, absent or changed prerequisites and containment, as applicable to this slice.
