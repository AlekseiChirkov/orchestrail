# ADR-0045: Bind CodeGraph to private worktree projections

## Status

Accepted

## Date

2026-12-11

## Context

CodeGraph stores its direct CLI index under the root it indexes. Its default input selection can differ from the session's permitted source boundary. Linked worktrees need independent evidence even when they share Git metadata.

## Decision

Use a private projection of verified eligible source for each physical working-tree cache generation. Pass only the projection to the verified CodeGraph CLI and map verified excerpts back to the original root. Hold the existing Git writer lease through managed writes. Global sync installs the navigation policy and helper reference. Provider setup is deferred until project work.

## Alternatives

Per-platform native confinement against the original root would avoid copying source. It would require distinct isolation controls and a separately verified external index binding.

## Consequences

The projection requires space and freshness verification. It provides a portable boundary for private storage and scoped reads. When the required boundary or current snapshot cannot be established, direct search remains available.
