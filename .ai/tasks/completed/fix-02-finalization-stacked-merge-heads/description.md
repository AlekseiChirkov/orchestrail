## Goal
Task finalization accepts a stacked delivery that was merged one pull request at a time, where each lower pull request head and remote branch is left at the merge commit of the pull request above it, without rewriting the recorded `commits:` and `pr` fields.

## Context
- Source: owner request 2026-12-05 ("complete the finalization") after finalization of the test suite optimization task blocked with `pr-head-mismatch` and `remote-tip-changed`.
- Cause: the finalization evidence checks require every live pull request head and remote branch to equal the recorded tip; reproduction and diagnosis are recorded in `state.md`.
- Flow: the quick gate failed on three conditions, so the record was closed and its scope handed over to `.ai/specs/032-finalization-after-stacked-merges.md`, whose own task carries execution and validation. This record is not a task of that specification.

## Acceptance Criteria
- Defined by the follow-up specification; this record keeps only the reproduction, diagnosis and handover.
