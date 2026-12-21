---
description: Request reasoning effort only with current support evidence.
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-effort-inputs.md
    - path: rules/contract-effort-resolver.md
    - path: rules/contract-effort-records.md
    - path: rules/contract-effort-recovery.md
---

## Reasoning effort

For a complete `@session-default` checkpoint, null effort means inherited even
when configurable. Omit both overrides. Report actual effort only if independently
observed. Never use an inherited route to bypass explicit instructions.

For each named leaf, read its reasoning effort recommendation and support evidence from
`## Model Selection`. Before dispatch, observe the current tool's supported effort levels
for the resolved model again; request the recommended level only if currently supported
and configurable. If the model changes, reassess effort for that model. If support is
unknown or the recommended level is unavailable, report the mismatch and stop that
explicit effort request; never silently substitute a level. If effort is explicitly not
configurable, use the tool's default and report it as unknown. Legacy tasks without a
recommendation retain their existing execution behavior without claiming a level was
selected. Inline execution cannot switch its own reasoning setting. Report recommended,
requested and actual reasoning separately; actual remains unknown unless separately
observed for this execution. Model identity receipts alone do not establish reasoning.

### Reasoning effort resolution

Apply the recommendation guidance above to the baseline. Use this procedure for
every authorized sequential worker dispatch. Read [model selection](../docs/MODEL-CATALOG.md)
and [effort policy](../docs/EFFORT-POLICY.md) under the verified source root.

**Binding precedence applies throughout, including fallback and retries.**
For automatic Implementers, require successful active provider `selection-read`
first. Prepare effort before selection-dispatch. Keep explicit eligibility,
permissions, fork, model and the exact authorized pair including omission.
For `@session-default`, use `session-default` and null recommendation and omit
both overrides even with a known default. A literal provider/session-default
is named. Stop conflicting policy, escalation or fallback before authorization.
Never reinterpret an invalid automatic route as manual. Arbiter and independent
Validator keep their session-default models. Neither they nor eligible unpaired
manual routes get an automatic Implementer grant.

1. Resolve once per spawn or recreation in sequential `/spec-run` including
   composite leaves and fixes. Cover the early Arbiter before Step 1 launch,
   Implementer after eligibility at 4.2 and independent Validator at 4.3.
   Apply at the `execution-execute` model handoff into `atomic-execution`,
   including direct atomic invocation, only for an already authorized worker
   call. The calling dispatcher owns one decision and state write across nested
   steps. Add no calls. Skip inline work, messages to a live worker, dry runs
   and parallel scheduling.
2. Build the invocation request under `contract-effort-inputs`.
3. Run the offline preflight and helper under `contract-effort-resolver`.
4. Validate its response there. Route unusable results to step 8.
5. Record and report under `contract-effort-records` before spawning or
   stopping. For repair, prepare steps 1–4 before admission. Record a usable stop
   with no reservation. A declined runnable candidate gets no key, record or
   call. On admission record once and bind that key before reservation.
   Preserve all repair guards.
6. On stop, **stop**: "Effort decision <key> stopped the spawn: <reasons>.
   Correct or disable the policy and resume." For automatic launch require
   fresh successful `selection-dispatch` with `dispatch: true` once and
   persist the grant binding. Immediately recheck all inputs, model, runtime,
   schema, field, permissions, reservation and overrides. Apply exactly
   `resolved_parameter: resolved` for requested, or omit the argument
   entirely for not-requested. Never alter the authorized overrides. Withhold
   launch on drift and apply `contract-effort-recovery`.
7. Handle explicit refusal there. After a grant, drift, refusal, interruption,
   persistence failure or uncertainty blocks launch or retry and requires
   selection reconciliation via `selection-reconcile`. Keep execution_id
   across nested calls. Never retry with changed arguments and never reuse a
   spent grant even after reconciliation.
8. Apply the unusable resolver procedure in `contract-effort-recovery` only
   within these authority limits.
