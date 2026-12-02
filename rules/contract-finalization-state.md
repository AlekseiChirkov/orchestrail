---
description: Preserve finalization outcomes independently of historical delivery.
load: on-demand
---

## Finalization

`/finalization <task-directory|spec-path> [--dry-run]` is a separately invoked phase.
Ordinary invocation authorizes mandatory cleanup only for the resolved task's proven
resources; no repeated cleanup approval, public children or additional flags exist.
Neither `/pipeline` nor `/spec-run` advances into it. Validation completion retains
its existing meaning; task closure does not imply whole-product completion or deployment.

Status values for finalization: `not-started` | `in-progress` | `complete`.
Operation checkpoints for finalization: `pending` | `prepared` | `applied` | `verified` | `blocked` | `preserved`.

The stable journal lives outside moving artifacts at
`.ai/context/finalization/<stable-id>/journal.json`; the helper header defines its schema,
identity, revision and evidence bindings. Keep validation, integration, checkout, cleanup,
recovery, knowledge, verification, archival, audit and deployment outcomes independent.
Immutable command attempts retain exact argv/exit/stdout/stderr, date and source provenance,
including failures and successful retries. A zero exit or caller checkpoint cannot verify
a postcondition. The supported internal recorder works from an authorized bound journal
without Git/network observations; normal reconciliation rechecks facts and refreshes receipts.

Required deterministic mechanics need Python 3.11+ and all finalization helper modules from
the configured or independently verified source checkout. This narrow mutation prerequisite
extends the optional-helper policy; missing evidence/helpers blocks finalization mutation.
Optional tooling and logging failures remain nonblocking unless the project's own required
verification depends on them. Dry-run writes no state, locks, outputs, Git data or telemetry.
Preserve repository tracking policy: no staging, commits or metadata publication. Untracked
consumer/umbrella state stays local. Deployment remains unverified without dated revision
and environment proof; an explicitly required deployment blocks closure without that proof.

Canonical `## Final Verification` records contain dated independent execution evidence and
coverage, with exact task/state/source-bound successful receipts available to Finalization;
no hidden prose marker is required. Legacy recorded final PASS evidence remains supported.
New verification/knowledge/audit/deployment attempts invalidate older passes of the same
kind; only a strictly newer valid independent attestation recovers them. Large command
outputs remain exact immutable artifacts, and all journal writes honor the shared 1 MiB
reader bound. Current knowledge changes require predeclared immutable originals, exact
independently attested before/after hashes and an unchanged accepted-generation index;
clean owner descendant integration advances may reconcile only through fresh read-only
checkout/source and canonical stage-zero index proofs, preserving original baselines/history.
No staging, unmerged index or unowned/rewound generation exception is granted; no broad dirty-tree
exception exists. Schema authority remains the finalization helper header.
