---
description: Refine, validate, integrate and close one specification from a single owner invocation.
phase: orchestrated
step: "-"
reads:
  - "<spec>"
  - "git"
  - ".ai/memory/state.md"
writes:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<spec>"
  - "code"
  - "tests"
  - "git"
  - ".ai/memory/state.md"
  - "run-log"
called_by:
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-delivery.md
    - path: rules/contract-delivery-recovery.md
    - path: rules/contract-phase-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-git-flow.md
    - path: rules/contract-git-publication.md
    - path: rules/contract-git-finalization.md
    - path: rules/contract-git-finalization-evidence.md
    - path: rules/protocol-autonomous-decision.md
    - path: rules/procedure-run-log.md
    - path: rules/procedure-runtime-qualification.md
  conditional:
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/deliver-spec <spec-path> [--base <branch>]`

## Guard

Before any spec edit, state creation, lease, project write or run-log record,
apply the spec-run capability check. Only with `runtime-requalification: supported`
in the deployed declaration, apply `procedure-runtime-qualification` here.
Otherwise skip the helper and retain the ordinary declared-record check.

Also accept `--in-place`. Apply the phase-control writer lease and `--provision` after read-only
checks, before binding. Resolve absent input in its recorded checkout. Verify the live tip against
`refs/remotes/origin/<base>`, independently of the local branch. Draft and development resume
from their recorded tip only when the fetched base descends from it. Use the workspace for every
child and run required setup under the parent session before development.

Resolve the physical project, requested spec and target, then apply
`contract-delivery → ## Invocation and ownership`. Bind the direct user request
to the selected scope and give each child only its part of that authorization.
Use the session's existing Git and GitHub access. Verify the live development,
publication, integration and cleanup routes, including the worker capabilities
required by `/spec-run`. Resolve the numeric repository ID and authoritative
target tip from GitHub and match them to `origin` and the selected base. Match
the fresh local run to both identities.

Resolve the Discovery destination read-only. Verify the authoritative repository
and target tip, local branch and upstream, checked-out generation, clean starting
index and tracked working tree. Discover blockers before binding: list prior
deliveries with `scripts/delivery-session.py --inspect --root <repository>` (no
lease, `blockers` action). List all records. Only an overlapping blocker **stops** the request. Report each record
and the choices under `contract-delivery-recovery → ## Recovery and abandonment`. Open a
recovery session with `--recover <key>` plus the request's binding arguments
(`--spec`, `--origin`, `--target-tip`, `--repository-id`, and `--run` when
given); abandon only through that session's `abandon` action on live owner
authorization. Then repeat the original request in its own form: `--resume` only
when it resumes, else a fresh bind, with a distinct `--run` after abandonment of
the same spec. Otherwise check
prior delivery records before deciding whether the run is fresh. On resume
reconcile accepted receipts and outstanding intents, including original and
relocated spec and task paths. A mismatched
target, unowned child run or unresolved competing effect **stops** here.

Start the verified source's `scripts/delivery-session.py` in a tool session with
persistent stdin. Pass the bound root, spec, base, origin URL, target SHA and
repository ID, plus `--resume` for an existing binding. Use its JSON actions
for the checkpoints below. Keep the same process and lease until the report.
Send `check-policy` with fresh repository ID, target generation, merge method,
linear-history, strict-update and automatic head deletion observations before drafting.
Unknown effective rules stop before development.
Open an optional prompt run log under
`contract-run-log`; log accepted boundaries and report actual retries.

## Stage 1 — Draft

Record the original spec and intended write before invoking `/spec-draft --auto-mode`
with the verified child binding. Before each child write, persist the intended
SHA-256 with `begin-draft-write`. On resume call `recover-draft-write` before
editing. With `before` perform the exact pending write. With `needs-review`
repeat independent review of those bytes before accepting the verdict. Apply
`contract-delivery → ## Child handoffs`. Unattributed edits, a non-ready draft,
or a mismatched receipt **stop** before any development branch.

For `method.policy == v1` apply `contract-test-method → ## Delivery`.

## Stage 2 — Development

After ownership and prior quick checks, send `begin-development` then `testing-policy`.
Resolve method.policy from this result before child dispatch. On null
keep the existing route unchanged. Pass the verified binding to the child.
On resume reconcile pending effects first and repeat the lookup in active
Development or Integration. Errors hold work.

Invoke `/spec-run --allow-pr` with the verified single-repository child binding
and exact selected base and draft digest. Only for `v1` append `--repair-policy bounded-local`
to this invocation. Record sourced autonomous decisions
within the delegated task boundary. Send `record-decision` with the alternatives,
source, rationale and accepted checkpoint evidence. If a RED commit already exists,
bind it and preserve its bytes when resuming. Preserve TDD, independent review and PR
promotion. On interruption reconcile the exact child evidence before resuming.
Let the child return a correctable report to its worker under
`contract-checkpoint-stops → ### Worker correction`; it does not end the delivery.
Require completed task Validation and authoritative verified ready PRs.

## Stage 3 — Integration

Finish candidate checks and retargets outside the lock. After checks pass, send
`acquire-integration`. Retry after wait_seconds until acquired or integration-lock-timeout
(1200 seconds). Fetch again under the lock and read live rules, checks, PR and base.
For pending checks or another candidate run, send `release-integration`, finish checks and
acquire again. On base advance with no pending effect, use `replan-merge` with target_tip
and verified_tree. Stop on overlap or base-moving. Merge only under the lock. Never release
beside a pending effect. After confirmation release before waiting. For awaiting-candidate,
check the actual merged tree against its first parent outside the lock and repeat reconciliation
with the original observation. Report merged-candidate-failed with commit and failed check
for owner decision. Apply this sequence to closure too.

For enabled runs include reviewed obligations in `accept-ready-stack` and
verify each applicable guarantee on the current prefix before publication.
Freeze the manifest under `contract-delivery → ## Protected publication`.
For each distinct PR oldest first, independently verify the accepted predecessors,
live generation and merge result tree. Record the exact operation intent, then
re-read the hosted PR and target immediately before each retarget or merge.
Send `begin-publication` with the fresh facts and effective provider policy. It saves the pending
effect before returning a literal CLI command and scoped GitHub arguments.
Use the arguments for the connector's update pull request or expected-head merge
operation, or the literal command through a permitted CLI. Read back the PR and
target after each attempt and use `reconcile-publication` to record
the verified effect. When a prior effect is pending, reconcile it first.
For pending checks or an uncertain effect, send `schedule-poll` with the
provider's retry delay in seconds after the response. Read GitHub again only
when `poll-pending` reports ready. Wait for its reported delay or stop this
invocation when it reports a spent reconciliation budget.
For a provider-confirmed transient refusal with no effect, reread the unchanged
PR and target and send its delay in seconds as `retry_after` to `confirm-unapplied`.
Wait for that delay before retrying the unchanged operation.
If a concurrent change or uncertain outcome prevents verification, resolve it
under `contract-delivery → ## Protected publication` before the next mutation.

## Stage 4 — Finalization

Verify the complete manifest on the integration branch, then invoke
`/finalization <task-directory>` for that exact task with ordinary evidence and
authorization. Keep its deployment criterion gate. Resume the existing journal
after interruptions. Require helper `complete: true` and re-read the persisted
`finalization: complete` marker before transferring ownership back.

Only when `ORCHESTRAIL_OBSERVER_POLICY` is set, run this once after `accept-finalization` saved
the receipt, with the bound root and the spec path relative to it:

```bash
python3 -I -B "<verified-source>/scripts/retro_hint.py" managed --checkout "<root>" --spec "<spec-path>"
```

Ignore its result. Publication needs no further hint.

## Stage 5 — Closure publication

Resume at `closure-step`. In a spec worktree commit the first closure on the pinned tip
before checking for base movement. For changed closure paths use `rebuild-closure` on the new target_tip,
resolve reported conflicts with reviewed replacements and repeat on the same inputs.
Restore spec-owned files from the first commit and verify staged bytes and modes against the plan.
Independently review the staged difference and submit `accept-closure-review` for that tree.
Then commit and publish the replacement before closing the old PR without merging. Verify with
`accept-superseded-closure` and preserve prior branches and evidence. Stop on further movement after three rebuilds.

Resolve the accepted exact closure delta under
`contract-delivery → ## Protected publication`. Record a verified no-op for
an empty eligible delta. Otherwise independently check the candidate archive
and links. Reserve the closure branch and expected tree in the delivery record
before creating the branch from its recorded parent. Stage literal
eligible paths and verify the complete staged delta. Record the verified closure
commit before opening its bound PR. Use the same protected integration and
reconciliation process. On resume restore the persisted pre-merge plan before
comparing the live PR and target to its expected effect.
Verify the exact closure on the live branch.

## Terminal report

Use `report` from the active session. Give the exact blocker when the outcome is
`blocked`. Report `complete` only after integration, Finalization and verified
closure or no-op. Include the returned original/current paths, PRs, integration
revisions, decisions, recovered errors and deployment outcome. Include any blocked
gate and its same-target resume command. Release the lease after persisting the
outcome and retaining any unresolved operation. Close optional telemetry.

Only after confirmed closure or verified no-op and session release, invoke
`scripts/delivery-session.py --cleanup --root <main checkout> --spec <path>`.
Report retained paths and reasons or the returned home branch command for separate approval.
