---
description: Gate task concurrency, preserve legacy runs and select the journal reader.
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-parallel-plan.md
    - path: rules/procedure-parallel-execution.md
    - path: rules/contract-parallel-recovery.md
---

## Entry gate

Parse scheduling flags before mutation. Allow one `--sequential` and one
`--max-workers N` with positive ASCII decimal N. On duplicates, missing or invalid
values **stop**: "invalid-options". Correct the flags. Ignore valid controls for
quick flow. Preserve existing worker, Git, model, repair, owner and publication
gates. Dry runs inspect declarations only, report unperformed probes as unverified
and create no locks, workspaces, probes or journals.

For new full plans load `contract-parallel-plan`. Validate the graph and test
composite collapse before selection. Report the first matching reason in order.

1. `owner-disabled` for sequential, one requested worker or an owner restriction.
2. `rollout-disabled` unless this source release approves the exact profile.
3. `legacy` for missing evidence, an existing sequential model or started work
   without a parallel journal. Never retrofit an existing task.
4. `repair-policy-serial` for repair without concurrent support.
5. `unsupported-stack-order` for cyclic unit collapse in stack mode.
6. `checkout-ineligible` for unsupported or dirty checkout integration.
7. `capability-unverified` for incomplete live proof or unknown capacity.
8. `capacity-insufficient` for fewer than two effective slots.
9. `no-independent-pair` for a serial start within a journal.
10. `parallel-ready` otherwise.

For reasons 1–8 use the intact sequential path on fresh work. Regardless of
headline reason a fresh cyclic collapse uses per-leaf delivery. For 9–10 run
`procedure-parallel-execution`. Empty graph returns `empty-plan` to the caller's
completion check. Preserve earlier reasons and limits in the report.

## Release and resume

Released profiles: none. Both shipped adapters use fallback. Require a versioned,
reviewed source approval in `scripts/parallel_evidence.py` RELEASED_PROFILES,
owner approval for same-repository private checkpoints and merge ownership,
updated readers, offline recovery tests and dated real disposable rehearsal of
overlap and negative probes for that exact adapter, runtime, permission and
workspace policy. Synthetic proof cannot enable a profile. Read
`procedure-parallel-execution` for fresh probes only after approval.

An existing `parallel-run.json`, `parallel_delivery_digest:` or journal model
takes precedence over sequential readers. Under the project lease and task lock
load `procedure-parallel-execution` and `contract-parallel-recovery` before
changing anything. Never reinterpret a damaged, missing or mixed-version record.
Require all matching readers and an authenticated profile capable of safe
reconciliation. On failure **stop**: "reconciliation-required". Preserve evidence
and restore the compatible release. A lower limit, revoked concurrency or disable
flag drains existing roles and continues one at a time with the recorded model
only if still safe. Never downgrade to the legacy path.
