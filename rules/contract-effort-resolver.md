---
description: Run the offline resolver and validate the complete response.
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-model-guidance.md
---

## Resolver preflight

Use the read-only `contract-model-guidance` preflight and the model selection
guidance checks even before the first Arbiter call. Reuse only a verified
SOURCE_ROOT under those checks. Resolve POLICY as
`${XDG_CONFIG_HOME}/orchestrail/effort-policy.json` with nonempty XDG_CONFIG_HOME,
otherwise `~/.config/orchestrail/effort-policy.json`. Never create it.
Store REQUEST privately outside the project and remove it afterwards.
Pass paths as separate arguments.

```bash
python3 -B -I "$SOURCE_ROOT/scripts/effort-policy.py" resolve --capabilities "$SOURCE_ROOT/harness/$harness/capabilities.md" --policy "$POLICY" --request "$REQUEST"
```

Any `ORCHESTRAIL_EFFORT_POLICY` value other than empty or on (documented off)
replaces the policy option and path with `--no-policy` for every spawn.

Accept only exit 0 for requested or not-requested and exit 1 for stop,
with one complete matching decision on stdout. Send all other results
to step 8 including malformed output, inconsistent fields, identity mismatch,
other exits, crashes and timeouts. Unsupported harnesses go there directly.
Use resolver-python for exit 3 with stderr `unavailable: python`,
resolver-missing for unavailable guidance, missing interpreter or helper
or inability to start either, resolver-failed otherwise.

Require exactly one UTF-8 JSON object (sorted keys, compact separators,
ensure_ascii=False, trailing LF, no duplicate or extra fields) with these fields:

- schema_version integer 1, kind effort_decision, identical harness, model and
  dispatch, actual unknown, outcome as above.
- baseline and requested each a level or harness-default. Source field
  `source` is baseline, recommendation, policy-target, policy-minimum or
  escalation. For requested outcome require resolved equal to the requested
  level and resolved_parameter the exact exposed field with that level
  enumerated. Otherwise both are null. baseline_resolved is the independently
  eligible baseline level or null. dimension_source equals
  `requested:<harness>:<resolved-or-none>`.
- escalation_check null without escalation, otherwise object with booleans
  declared_supported and resolved_at_least_declared.
- session_runtime_sha256 of observed UTF-8 runtime or null. Check
  capability object with state yes/no/unknown/invalid, runtime and verified
  strings or null and sha256 of complete bounded file bytes or null.
  Require policy null for absent, disabled or invalid, otherwise object with
  policy_id, policy_version and sha256 of policy bytes. Verify lowercase
  SHA-256 digests against the same snapshots.
- rules sorted unique rule ID array. Require reasons unique array in this order:

```text
policy-absent policy-not-used policy-invalid policy-conflict recommendation-unavailable
recommendation-identity-unknown recommendation-model-mismatch recommendation-not-configurable
recommendation-precedes-target owner-raise rule-qualified rule-unqualified qualification-invalid
minimum-raised minimum-unverifiable minimum-unsatisfied baseline-would-lower escalation-raised
escalation-unverifiable harness-default capability-invalid capability-unknown capability-unsupported
value-not-declared session-only-recommendation session-runtime-unverified session-parameter-mismatch
session-unknown session-parameter-absent session-value-absent
```
