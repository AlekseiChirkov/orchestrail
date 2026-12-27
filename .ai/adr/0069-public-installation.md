# ADR-0069: Recoverable installation and explicit project profiles

## Status

Accepted

## Date

2026-12-27

## Context

The deployment engine described in ADR-0028 can recognize unchanged skills after
installation. It cannot prove which bytes a user had before that first installation.
Global stack standards also applied to consumers using different technologies.

## Decision

Keep Bash entry points and require Python 3.11 and its standard library for planning,
file replacement and recovery. This extends the runtime requirement in ADR-0009.
Both public installation and maintainer sync use one global writer. The adapter
engine supplies a read-only deployment set and a separate locked project pass.
The project pass retains the registry and active-consumer rules from ADR-0029.

Keep the manifest, transaction journal and locks in the private XDG configuration
area. Keep recovery images in XDG state. Adopt foreign or edited bytes only after
explicit selection and backup. Retain the original across upgrades, separate from
adopted edits and short-lived rollback copies. A matching foreign file remains
user-owned. Import validated per-adapter ownership without inferring directory
ownership or inventing an original backup.

Recover an interrupted installation by comparing each target with both recorded
images. Roll back until a guarded hook update establishes the new generation.
Complete removals and project updates from staged images. A third image always
requires review. Hook receipts own individual contributions. Hook plans and their
guarded application keep the global writer out of unrelated settings.

Preserve the stage boundary in ADR-0025, the validation reuse policy in ADR-0064 and
the freshness check and composition in ADR-0066. Staged exports use isolated scratch
state and fixed hook availability. Project setup applies the selected profile only
on request and records baselines, provenance and managed regions in the project.

## Consequences

Users can inspect the plan before granting replacement authority. Uninstall restores
verified originals and reports unresolved entries. After migrating, returning to an
older writer requires completing removal first. Per-file atomic replacement still
allows a reader to observe a partially completed transaction. A task that starts
during deployment remains outside the active-consumer check.

## Verification

The standalone installer suite uses disposable homes, source trees and projects.
It exercises interruption, adoption, upgrade, removal, migration, profile switching,
hook comparison and staging. Deployment to live provider paths is a separate step.
