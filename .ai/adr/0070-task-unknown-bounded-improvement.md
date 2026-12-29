# ADR-0070: Decisions for Task unknown — Bounded continuous improvement

## Status

Provisional

## Date

2026-12-29

## Related Task

- Task: pre-development design for active specifications 050–063
- Related pull request: none for this proposal
- Related files: [active registry](../specs/README.md#continuous-improvement)

## Summary

Propose bounded local evidence processing and isolated release selection around the existing development workflow. No change to live authority or installations.

## Context

Only post-run retro reads logs under `rules/contract-run-log.md:69–75`. Delivery requires direct invocation under `rules/contract-delivery.md:15–32`. The live route in `scripts/sync.sh:139–167` updates shared installation targets. A verified observation cannot itself authorize publication or select a runtime.

## Decisions

### Decision 1: Separate evidence, permission and exposure

**What was decided**

Use a private local decision writer with scoped reservations, optional same-host evidence transfer and bounded recall. Keep workflow control with the existing parent. Propose owner-provisioned external dispatch, isolated task pins and independent restoration for supported installations only.

**Why**

A delayed or repeated observation must not spend twice, expose private material or change the running task.

**Alternatives**

Manual exchange remains a fallback. A network service adds an operating boundary. Live shared installation cannot provide selective exposure.

**Consequences**

Require explicit protected bootstrap before unattended operation. Preserve the default manual path and all existing stops. Any extension beyond ADR-0001's runtime boundary or ADR-0069's installation contract requires separate owner approval. No accepted ADR is superseded here.

**Related files**

- [Design and audit](../../docs/analysis/2026-12-29-continuous-improvement.md)
- [Recoverable installation](0069-public-installation.md)

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Does the brief grant operational permission? | No | Use offline fixtures and disabled defaults. |

## Rejected Options

Reject direct consumer writes to central sources, unrestricted memory injection and automatic changes to self-governance.

## Implications for Future Work

Qualify isolation, consent, scope, concurrency, recovery and measurable benefit independently. No paid work or deployment follows from this record.

## Verification

Not yet verified — decision recorded before implementation completed.

## References

- Task: design only
- Pull request: none
- Related documents: [roadmap](../specs/README.md#continuous-improvement)
