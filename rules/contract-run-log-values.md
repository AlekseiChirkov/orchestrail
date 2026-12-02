---
description: Preserve runtime field validation and exact legacy normalization.
load: on-demand
---

## Vocabulary semantics

Values are case-sensitive. No trimming, case folding, or conversion occurs except
for the exact step aliases below. These canonical tables use JSON values: arrays
are sets, strings are exact values. `scripts/log-step.sh contract` exports the
shared runtime definitions consumed by writes and lint; contract validation compares
both directions, rejects duplicate rows and values, and checks prefix boundaries.

The contract also emits `usage.availability` as `available` when the optional
Python helper can export its validated registry and `unavailable` otherwise.
When available, `usage.registry` contains compact JSON with versioned kind names,
validator names, byte limits, measurement states and reasons, and the executable
Python schema definitions together with their SHA-256 digest. Consumers must
authenticate the digest against a separately trusted source before executing
the exported definitions; a self-reported digest alone proves no authenticity.
The registry does not validate a payload or establish publication by itself. If
Python is absent or the helper fails, the registry is omitted and lifecycle
logging continues. Exporting the registry does not require jq.

### Runtime vocabulary


`step.outcome` is required; `step.gate`, `step.tests`, and `step.promoted` are optional
closed enums. `run-end.outcome` is required and uses its own enum; `completed` at run
end is never normalized to `ok`. `step.synthetic` lists the additional recognized
step names. Other names are derived at call time from the helper checkout's
`workflows/*.md`, selected through nonempty `ORCHESTRAIL_HOME`. Unknown nonempty
names are stored unchanged with one advisory warning; inaccessible workflows produce
one verification-unavailable warning. Lint does not enforce historical step names.

| Event | Required command arguments | Stored presence |
|---|---|---|
| `run-start` | `--pipeline` | Nonempty `flow`; omitted or empty `--flow` defaults to `unknown`. |
| `step` | `--run`, `--step`, `--outcome` | Nonempty inherited `flow`; required step and outcome. |
| `run-end` | `--run`, `--outcome` | Nonempty inherited `flow`; required end outcome. |

Flow is unrestricted nonempty text, not an enum; preserve its exact value across all
events. Optional enums and counts are omitted only when absent. Explicitly empty
enums or counts are invalid. Empty optional free-text fields are omitted.

Every supplied count named in `count.fields` uses exact CLI decimal syntax `0` or
`[1-9][0-9]*`, from zero through `count.maximum` inclusive. Reject signs, leading
zeros, fractions, exponent notation, whitespace, and larger values. A supplied zero
is a JSON number and must be stored. Omission means not measured; never fabricate a
zero or `unknown` for an unmeasured optional field. Lint checks mathematical JSON
integrality, so `1.0` and `1e0` are valid stored integers, unlike CLI arguments.
Stored `seq` and supplied `duration_s` share the nonnegative integer bound.

Free-text context retains its current meanings: `subtask` identifies the touched
subtask, `blocker` names an impediment, and `note` adds a short clause. Counts measure
human stops, escalations, autonomous decisions, questions, created fixes, amendments,
and written files, respectively.

### Legacy normalization


Only step values normalize. Each outcome alias maps its exact suffix to the table's
value. Gate `PASS` and `escalated` also match exactly; `NEEDS_WORK_EXACT` denotes the
literal `NEEDS WORK`. `NEEDS_WORK_PREFIX` matches that literal followed by whitespace,
`:` or `-` and any text, mapping to `NEEDS_WORK_EXACT`'s value. It rejects
`NEEDS WORKING`, `NEEDS WORK_`, other lookalikes, and other case variants.

Preserve each normalized raw input byte-for-byte in the JSON string `note` as
`raw:<original value>`. Keep an existing note first, then append outcome provenance,
then gate provenance, separated by `; `. Canonical values add no fragment.
For example, outcome `completed`, gate `PASS`, and note `checked` store note
`checked; raw:completed; raw:PASS`. Diagnostics never echo arbitrary raw values.
Provenance remains subject to the privacy restrictions below.
