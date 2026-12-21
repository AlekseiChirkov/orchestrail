---
description: Bind effort evidence to the current provider and invocation.
load: on-demand
---

## Effort inputs

On bulk `selection: complete`, after verified `selection-read`, have the sole
writer atomically replace only the active provider block in protected
`## Effort Inputs` and preserve other providers and every checkpoint byte.
Use header `provider: <openai|anthropic> sha256 <hex64>` with lowercase SHA-256
of the ordered active provider selection rows including row and description hashes
as UTF-8 JSON with sorted keys, compact separators and ensure_ascii=True.
Write one line per current leaf matching

`^effort-input: (T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?) floor [1-5] hard (none|[a-z-]+(,[a-z-]+)*) recommended ([A-Za-z0-9][A-Za-z0-9._-]{0,31}|not-configurable|none) for ((anthropic|openai)/[^\s|;]{1,256}|session-default)$`

Use the verified bulk quality floor and hard constraints in `HARD_CONSTRAINTS`
order, none for empty, and the checkpoint recommendation with its exact
identity, none without a single level. Require current provider, digest,
verified scopes, complete ordered leaf set and consistent values. Treat
interrupted, malformed, duplicate or stale input as missing. Invalid automatic
selection always stops.

Build a UTF-8 JSON object with exactly these fields except optional ones.
Reject duplicate keys and nonfinite numbers. Limit files to 1,048,576 bytes.

- `schema_version` 1, `harness` claude or codex, `model` resolved provider/id
  or session-default without override. Only for the latter optionally supply
  `default_model` from independently observed exact current default worker identity.
- `dispatch` with role/stage pairs arbiter/context, implementer/execution or
  validator/validation. Set scope to task and leaf_kind null for Arbiter.
  Otherwise use leaf ID and fix for IDs containing -fix-, ordinary elsewhere.
- `complexity` with quality_floor integer and hard_constraints array from
  that leaf. Use `quality_floor: null` and `hard_constraints: null` without
  usable input and for Arbiter.
- `recommendation` null except for Implementer. Use {"value": level, "for": identity}
  from usable input, null for none. Without input, read the applicable current
  leaf in `## Model Selection` without migrating it. Require verified current
  scope and one explicit recommendation bound to one exact identity. Map
  “not configurable” to not-configurable. Use null for missing, stale, duplicate,
  incompatible or ambiguous evidence. Pass explicit identity for exact comparison.
  Never send mismatched levels. Inherited automatic omission takes precedence.
- `escalation` null unless supplied by repair as value and reference
  (reference matches `^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$`). Optional
  `retry_floor` only under refusal recovery.
- `session` from fresh permitted tool schema and restrictions for this
  role, model, tier and invocation. Set parameter to absent if unavailable
  without changing arguments or permissions, unknown if uncertain, exposed
  only for an unambiguous applicable field. Set `session.parameter_name` to
  its exact name matching `^[A-Za-z_][A-Za-z0-9_]{0,63}$` and values to
  its unique proven enumeration. Use `values: null` without applicable
  enumeration or if filtering leaves none. Unless exposed set both name and
  values null. Use optional runtime only from verified local version evidence,
  never declarations, stale observations or paid/network probes.

Effort levels match `^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$` excluding
harness-default, session-default, none, unknown and not-configurable.
