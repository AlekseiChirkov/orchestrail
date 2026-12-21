# Worker reasoning effort

Use an optional policy to request reasoning settings for sequential workers.
[Model selection](MODEL-CATALOG.md) still determines the worker and allowed overrides.
An inherited automatic launch omits both overrides. A named launch must match its
authorized model and effort exactly. A policy cannot authorize a different pair.

A decision records the **requested** setting before the capability check and the
**resolved** parameter value or `none` before dispatch. **Actual** effort stays
`unknown`. A successful tool call alone cannot establish what the worker used.

## Try both commands offline

Run this Bash example from the repository root. The fictional adapter and local
request simulate an Arbiter with a known default. Neither command launches a worker
or installs the policy.

```bash
(
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir "$d/claude"
cat > "$d/claude/capabilities.md" <<'CAP'
## Capability records

### sub-agent-effort

name: sub-agent-effort
state: yes
runtime: Example 1
verified: 2026-01-01
evidence: docs/example.md

Limitations: A resolved parameter cannot establish actual effort.

sub-agent-effort values: low, high
sub-agent-effort order: ascending
sub-agent-effort default: low
sub-agent-effort parameter: effort
CAP
cat > "$d/policy.json" <<'POLICY'
{
  "schema_version": 1,
  "policy_id": "example",
  "policy_version": "1",
  "rules": [{
    "rule_id": "context-floor", "kind": "minimum", "enforce": true,
    "match": {"roles": ["arbiter"], "stages": ["context"],
              "quality_floors": null, "hard_constraints": "any",
              "leaf_kinds": null},
    "levels": {"claude": "high"}
  }]
}
POLICY
cat > "$d/request.json" <<'REQUEST'
{
  "schema_version": 1, "harness": "claude", "model": "anthropic/example",
  "dispatch": {"role": "arbiter", "stage": "context",
               "scope": "task", "leaf_kind": null},
  "complexity": {"quality_floor": null, "hard_constraints": null},
  "recommendation": null, "escalation": null,
  "session": {"parameter": "exposed", "parameter_name": "effort",
              "values": ["low","high"], "runtime": "Example 1"}
}
REQUEST
python3 -B -I scripts/effort-policy.py check-policy --policy "$d/policy.json" \
  --capabilities "$d/claude/capabilities.md"
python3 -B -I scripts/effort-policy.py resolve --policy "$d/policy.json" \
  --capabilities "$d/claude/capabilities.md" --request "$d/request.json"
)
```

Expect a valid policy and a decision resolving to `high`. Replace the second
command's `--policy "$d/policy.json"` with `--no-policy` to see the omitted default.

## Capability declaration

The resolver reads `harness/<harness>/capabilities.md` from the source checkout.
Use the example's single final subsection under `## Capability records`.
A positive declaration requires evidence for the specific worker spawn mechanism
and runtime. The session must independently expose the permitted parameter and
value. CLI settings alone cannot establish spawn support.

- Set `state` to `yes`, `no` or `unknown`. Except for unknown, supply the runtime,
  verification date (YYYY-MM-DD) and at least one whitespace-free evidence reference.
  Follow the record with a limitations paragraph.
- For `yes`, list unique values separated by comma and space and the exact parameter
  name. Use `ascending` only for two or more values with proven ordering. Set the
  default only when omission reliably selects that listed level. Otherwise use
  `unknown` for each unproven fact.
- For `unknown` or `no`, use `none` for values and `unknown` for order, default and
  parameter. Both shipped declarations start unknown. An eligible standalone
  Implementer recommendation can still use exact session evidence unless denied.

## Owner policy

The dispatcher looks for `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/effort-policy.json`.
Create it yourself only after checking it. Use the closed JSON shape above with
integer schema version 1, a policy ID, a version of one to four dot-separated
decimal components and up to 256 rules. IDs match `^[a-z0-9][a-z0-9-]{0,63}$`.
Rule IDs must be unique and cannot be `none`.

Every rule has a nonempty `levels` map keyed by `claude`, `codex` or both.
Tokens are exact and harness-specific. All five match fields are required.
Arrays are nonempty with unique members. A null filter accepts unknown inputs.

| Field | Allowed values |
| --- | --- |
| roles | Array of arbiter, implementer or validator |
| stages | null or array of context, execution or validation |
| quality_floors | null or array of integers 1–5 |
| hard_constraints | any, present or absent. Only any matches unknown |
| leaf_kinds | null or array of ordinary or fix |

A `minimum` requires boolean `enforce`. An unmet enforced floor stops dispatch.
A `target` omits `enforce` and may include boolean `owner_raise` (default false)
and a `qualification` object. Reserve owner raises for the verified highest
level. Lowering a protected baseline requires approved comparison evidence.
The baseline is the applicable Implementer recommendation or the harness default.
Escalation and capability checks still apply.

## Qualification for a target

Pin both local artifacts after adopting a [golden-run comparison](GOLDEN-RUNS.md)
for the applicable roles, runtime and spawn mechanism. Supply all six fields.

| Field | Required value |
| --- | --- |
| report, manifest | Absolute paths to regular JSON files of at most 1,048,576 bytes each |
| report_sha256, manifest_sha256 | SHA-256 of each file's exact bytes in 64 lowercase hex characters |
| candidate, baseline | Distinct variant IDs matching `^[A-F][a-z0-9-]{0,15}$` |

Both documents use schema version 1 and share an experiment ID. The observed
report must bind the canonical manifest without approval via `config_sha256`,
measure both variants and contain exactly one matching `promote` comparison
against the manifest baseline. Each variant must occur once, use the requested
adapter, be recorded or executable and define all four roles. Every matched
role needs identical model IDs across variants, candidate effort equal to the
target and baseline effort `session-default`. The dispatched identity must
match, including independent evidence for an inherited default.

Executable variants can change effort across all roles. Decide whether the
comparison supports the intended role before adopting it. The current golden-run
adapter schema cannot supply Codex qualification. Invalid evidence prevents lowering.

## Disable and rollback

Set `ORCHESTRAIL_EFFORT_POLICY=off` for new runs or move the file aside.
Only unset, empty and `on` enable policy lookup. The dispatcher passes
`--no-policy` when disabled. Direct CLI calls use their explicit flags.
Keep the ordinary recommendation and capability checks. Correct an invalid policy
before enabling it again. Reconcile interrupted grants before resuming.
For full rollback, restore and deploy the previous release. Preserve recorded
inputs, decisions and bindings as readable history.
