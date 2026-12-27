---
description: Preserve attempt transitions, durable intents and replay after interruption.
load: on-demand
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

## Intent protocol

Persist exact artifacts before digests. Compare prior revision, write a
temporary sibling, flush, replace atomically and flush directory. Keep one
pending operation with UUID, kind, target, subject, old, new and artifacts.
Persist intent before external action. Complete once with input digest and
result checkpoint or token plus receipt changes in the same revision.
Reuse identical completed IDs only. On contention, divergence, malformed
evidence or unknown status **stop**: "reconciliation-required". Preserve
everything. Reconcile all destinations, receipts and roles before new work.

- Dispatch or GREEN authorization: query operation ID, workspace and role.
  Reattach running, verify exited evidence, retry only proved absence or
  proved unissued GREEN. Missing lookup is unknown. Never duplicate a writer.
- Ref update: store complete single-private-ref bundle, repository, object
  format, proof and bundle digests, parents, tree and expected old and new OIDs.
  Verify advertised ref and OID, `git bundle verify <bundle>` then
  `git bundle unbundle <bundle>` in the declared target when closure is missing.
  Verify full reachable closure without alternates or replacements on every
  replay. Reject corrupt proof or checked-out destination. At old only use
  `git update-ref <ref> <new> <old>` with all zeros for absence. At new verify
  and finish. Refuse third states. Include private candidate and assembly refs.
- Checkout apply: record ordered paths and old/new entries (null or SHA-256,
  executable mode and kind), exact bytes or symlink targets, created directories
  and complete expected tree. Validate HEAD, index, all untouched entries and
  the entire old/new mix before writing. Use directory-relative no-follow
  access, exclusive creation, atomic replacement or exact owned removal.
  Flush data and directories. Apply only remaining old entries. Reverify.
  Never revert external work.
- Project state: persist exact old/new file bytes. Replay only matching old,
  skip exact new. Project in-progress on launch, atomic test outcome at freeze,
  execution complete and done on candidate pass, validation complete and
  reviewed on integrated pass. Parent pass projects integration-validation
  complete, rollup done and reviewed. Clear stale completion and apply canonical
  failure states. Project original commits on leaves, receipts on members and
  branch/base/PR only on materialized owners after confirmation. Keep assembly
  in manifest only. Finish pending projections before acceptance.
- Push, draft, promotion or retarget: without current `--allow-pr` preserve
  pending intent and invoke no publication tool. Bind repository, remote,
  refs, prior observation, head, base, PR state and known URL. Observe before
  retry. Complete push only on exact OID, draft on one open matching draft,
  promotion on same open ready URL, retarget on same URL and unchanged draft
  status. Require exact head and base. Reject duplicates and conflicting or
  unprovable states. Only verified prior state permits retry under current
  gates. Recheck pre-review before promotion. Publish accepted changed units
  as drafts against local predecessors only. Never publish private refs.

## Stops and measurement

Stop global admission and acceptance on human gates, pauses, revoked permission,
timeouts, cancellation, atomic stop, failed checks, stale inputs, invariant,
conflict, scope or composite failure. Capture cause and last checkpoint,
request safe stop for all live roles, poll through documented response deadline
and quarantine unresolved tokens. Release only after confirmed exit and durable
disposition. Preserve every failed attempt and pending intent. Never clean
branches or workspaces here. Reuse only independently current unaffected work.

Append observations with monotone index, time or null, subject and operation
or receipt when present. Record mode and limits, role-start, role-exit,
role-unknown with role, worker and attempt, run-pause, run-resume,
integration-start, integration-end and retry. Replay in order via
`parallel_evidence.summary`. Count observed live attempts once, unknowns
separately, paired intervals only, accepted receipts once. Report peak,
elapsed, paused and active time, integration time, retries, repository
positions and independent quality verdicts. Use validated usage provenance
or null with reason. Telemetry stays nonblocking.
