# ADR-0066: Reproducible references and harness instructions

## Status

Accepted

## Date

2026-12-27

## Context

Manual inventories drift from workflow declarations. Deployment previously appended a
second source to each harness body. Maintainers need to review the actual instruction
content and check it before updating an installation.

## Decision

Use an isolated standard-library Python generator. Hash the consumed projections of
metadata and whole template bytes. Keep workflow file locations and callers explicit.
The generator accepts the original combined status contract and the tiered checkout's
dedicated plan and finalization rules. The meter retains ownership of load resolution.
Check the manual for links and duplicate inventories outside fenced examples.

Version the derived files with their manifest. A kernel lock serializes writers.
Validate all ownership before publication, stage adjacent flushed files under a durable
journal and publish the manifest last. Recover from recorded old or new digests.
Refuse unowned changes by default and limit explicit overrides to managed targets.

Generate instructions from header, core and capability declaration. Count the declaration
once. Sync verifies freshness before the meter even on reused validation, binds the
existing installation-specific CodeGraph helper address and appends only the hook result.
Production sources must remain stable between preflight and deployment.

## Consequences

Source edits affecting generation require regeneration. A failed check leaves the
installation untouched. Publication is atomic per file. Interrupted sets require recovery
before a check can pass. To roll back, restore the generator, all inputs and outputs,
the meter and deployment assembly together, then follow the deployment rollback runbook.

## Verification

Both handwritten harness files matched revision `6f729370` byte for byte before the
initial forced publication. No managed reference paths existed. Comparing non-empty
line multisets after the Codex edit-target substitution confirmed the split preserved
each harness's instructions. Only those two handwritten files required an override.
