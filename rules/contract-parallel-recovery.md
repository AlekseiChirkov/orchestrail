---
description: Preserve attempt transitions, durable intents and replay after interruption.
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-parallel-intents.md
---

## Journal

Hold the project writer lease plus a project coordinator lock and task lock
for the session. Use the trusted source's `scripts/parallel_journal.py` Store or
equivalent kernel locks and CAS. Preserve task-relative private
`parallel-run.json`, `.parallel-run.lock` and immutable SHA-256
`parallel-artifacts/`. Keep locks and evidence outside delivery commits.
Never move or clean active artifacts. Check schema_version 1 and the complete
record on each read. Use canonical JSON, lowercase canonical UUIDs, full OIDs
for the repository format, UTC epoch milliseconds and root-relative identities.
Initialize via `initial` with the plan revisions, immutable run ID, task,
entry point, model, coordinator token, mode decision, times and repositories.
Each repository pins name, checkout, base ref, base and current accepted
commit/tree, ordered units and zero-based next position. Checkout adds original
HEAD and index digest. Use null only before a value exists.

Persist leaf attempts by ID with leaf, positive retry number, repository,
description digest, pinned inputs, claims, reservation, base commit/tree,
workspace, private candidate ref, dispatch ID, worker and validator tokens,
deadline, start/end, handoff digest, red_gate, checkpoint, commit/tree,
accepted receipt ID and failure. Input tuples bind contract and description,
base commit/tree, sorted prerequisite receipt IDs with repository and tree,
ordered check IDs and model/permission identities. Gate attempts bind gate,
tuple digest, workspace, dispatch, validator, deadline, times and receipt.
Key receipts by canonical payload SHA-256. Record kind (candidate, integrated,
composite or anchor), subject, attempt or null for anchor, exact inputs,
commit/tree, ordered checks (ID, pass/fail, artifact digest), role, profile,
and pass/fail verdict.

Reserve before dispatch. Confirm launch before running. Require verified RED
pause before implementing and confirmed exit before submitted. Candidate
requires independent pass. Integrating requires correct position. Accepted
requires integrated pass and finished projections. Gates move from reserved
through running to pass or fail. Halt only after confirmed absence or exit.
Quarantine unresolved roles with prior stage, holding slot and reservation.
Restore only a proven stage. Terminal records persist. Retry with new ID and
incremented ordinal only after reconciliation and applicable owner clearance.
