# Document and verify checkpoint delivery

## Goal

Add journal ignore defaults, usage and resume instructions and the accepted ADR. Preserve the immutable checkpoint subtree through whole-task archival and verify that report links never rewrite or block it. Run full delivered contract checks, offline Golden Runs, source guard and isolation checks, and reconcile delivery evidence against all 22 criteria.

## Context

- Dependency: T-05.
- Canonical specification: `.ai/specs/015-orchestrator-overhead.md`. Read the named acceptance criteria and the related Data Model and Contracts & Interfaces tables before editing.
- Follow the repository's test-first, read-only evidence and single-writer contracts. The coordinator owns Git operations and shared records. The worker owns its scoped implementation and standalone tests.

## Scope

- **In scope:** Add journal ignore defaults, usage and resume instructions and the accepted ADR. Preserve the immutable checkpoint subtree through whole-task archival and verify that report links never rewrite or block it. Run full delivered contract checks, offline Golden Runs, source guard and isolation checks, and reconcile delivery evidence against all 22 criteria.
- **Out of scope:** Other leaves, changing existing test expressions or expectations, new run-log vocabulary or effects outside the declared helper interface.
- **Target files:** scripts/check-controller-step.py, .gitignore, scripts/setup-new-project.sh, docs/USAGE.md, docs/SPEC-RUN-QUICKSTART.md, scripts/README.md, .ai/context/runbook.md, .ai/adr/0035-task-015-deterministic-checkpoint-boundaries.md, .ai/adr/index.md, scripts/finalization_archive.py, scripts/check-phase-finalize.py

- **Archive compatibility:** Add the two scoped finalization files to the target list. Add a regression covering relocation of an ignored checkpoint directory with a broken historical relative link and a link that would otherwise rebase, asserting byte-identical archived evidence. Preserve finalization snapshots and helper refusal for broken links outside checkpoints. Ignore the same private subtree in the immutable snapshot copy for tracked-knowledge clones and document both journal ignore entries.

## Steps

1. Add scoped assertions to the standalone suite and capture the expected failed results. Report the stable digest, failure evidence and test paths for the test-only checkpoint.
2. Implement the smallest complete behavior after the test checkpoint is committed.
3. Run the new and existing applicable checks, retain their exact output and return the adopted trade-offs and evidence.

## Acceptance Criteria

- Verify AC-05 documentation, AC-12, AC-14, integrated AC-01 through AC-22, using exact source observations and isolated Git fixtures when called for.
- Preserve all previously verified checkpoint behavior and byte-preservation rules.

## Test Plan

- **Level:** integration and contract.
- **Scenarios:** AC-05 documentation, AC-12, AC-14, integrated AC-01 through AC-22.
- **Edge cases:** malformed artifacts, repeated execution, absent or changed prerequisites and containment, as applicable to this slice.
