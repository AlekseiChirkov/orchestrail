# ADR-0039: Require a runtime match for scoped capability evidence

## Status

Accepted

## Date

2026-12-04

## Context

After a Codex Work session demonstrated isolated worker dispatch, follow-up
context retention and local Git writes, the deployed declarations still marked
the three mechanisms unknown. The observations cover one runtime configuration.

## Decision

Use the existing capability records to declare verified mechanisms and express
their scope in the runtime and limitations fields. At dispatch, a positive
record applies only if its stated scope can be established in the current
session. Use `unknown` when the scope cannot be established. Tool exposure and
session permission remain separate dispatch checks.

## Consequences

The ordinary sync installation carries the scoped declaration without a new
profile or deployment format. The local repository probe grants no authority
over a target checkout or GitHub. Publication and finalization retain their
existing checks and authority.

The precise runtime and probe procedure are in the
[Codex capability declaration](../../harness/codex/capabilities.md#reproduction).
