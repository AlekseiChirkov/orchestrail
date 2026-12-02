---
description: Apply the finalization obligations after loading context
load: on-demand
---

# Finalization Conduct

## Conduct after bootstrap

Canonical state, checkpoints and authorization: `contract-finalization-state → ## Finalization`.
Git authority: `contract-git-finalization → ## Finalization Git ownership`. Preservation and relocation:
`contract-state-files → ## Protected Sections Contract`. Logging remains best effort;
its failure cannot become a successful test or deployment measurement.

Run the single `finalization` workflow through its own Guard; no automatic entry from
Validation or its parents. Ordinary invocation already authorizes mandatory proven cleanup.
Retain independent review and shared-file ownership. Reconcile every rerun against current
facts; report prior validation, integration, cleanup, archival and deployment separately.
