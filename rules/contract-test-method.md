---
description: Assign independent testing reviewers and enforce method checkpoints.
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-test-policy.md
---

## Reviewers

Follow `contract-test-policy → ## Authority`. The coordinator may author,
never review. Require a fresh leaf reviewer before any new test for
calibration, author triggers or exposure. Send only blind inputs via
`/test-method-review`. Reuse this reviewer for that revision's evidence
while eligible and available. Otherwise use one shared reviewer across
unchallenged leaves. Adopted plans use their confirmer. Record exposure
through `expose`, replace lost or exposed reviewers, preserve superseded
records. Never let any current or earlier author or Implementer review
that leaf. Keep code validation independent. Hold and name any missing role.

## Planning

Use `/test-method-select` before each test plan, composites before children.
Require accepted selection, seals and plan before authoring tests.

## Test authoring

The assigned Implementer writes only planned tests. Use
`/test-method-evidence --phase red` for RED or preservation before reporting
continuation. Never mix preservation passes with predicted failures.

## Implementation

Require recorded continuation for the unchanged inputs before product edits.
Record replacement Implementers through `continue`. All-manual plans skip RED.

## Repairs

Before adding tests, `amend`, reseal the author assessment and repeat
planning with a fresh blind reviewer when required. Withhold existing tests.
Observe every old and new case on the original baseline with authorized
collection stubs before product edits. Stop and preserve evidence unless
each predicted failure or preservation pass is approved at RED. After GREEN
on a changed tree with prior validation or manual observations, `reopen`
with the clean head, reason and decision digest. Preserve RED, continuation
and history. Require fresh observations and reviews. Renew candidate checks
in Integration. NEEDS WORK precedes post-implementation observation.

## Leaf closure

After independent DONE run `/test-method-evidence --phase validation`.
Require acceptance before closure. A separate Validator returns only a
closure delta for the Orchestrator to gate before applying. On failure or
hold retain earlier evidence and failed reports privately. Stop outside
bounded repair with "Testing evidence for <leaf> is unresolved: <guarantee>.
Amend its test plan or authorize a product fix, then resume." Retry only
execution failures. Product fixes require fresh independent validation.

## Fix plans

Apply Planning to every dedicated and shared fix before its test plan.

## Fix evidence

Require accepted evidence for each fix. Apply Repairs to affected earlier
leaves and renew observations and approval before closing them again.

## Combined guarantees

After combined checks pass, observe and accept combined guarantees on the
integrated tree independently of child evidence before marking passed.

## Contract acceptance

Require current acceptance for every active leaf, fix and composite before passing.

## Quick

Apply Planning to `quick` after its inline contract. The quick session authors
tests and obtains continuation before implementation. Observe after GREEN
before `/validation-contract`, accept before passing and reopen after inline repair.

## Dispatch

Recheck policy before Discovery, each dispatch and resume. Supply each
worker the verified binding and applicable guide without hidden assessments.
Start assigned reviewers. Apply Leaf closure after DONE. Obtain composite RED before the first child
on the original baseline from a fresh tests-only Implementer
unless all guarantees are manual. Keep tests detached. After the last accepted
child merge commit identical tests by journaled intent on the composite
branch. For per-leaf commit on the last child's branch after composite-ready.
For standalone uncommitted work add them to live files and the product snapshot.
Then start composite validation.

## Delivery

Bind policy and pass bounded-local repair. Verify guide bytes on lookup and resume.
Start one independent candidate reviewer
with no role in any inventoried leaf, including archived and superseded records.
Use `/test-method-review` inventory for `accept-ready-stack` or renewal,
then candidate for each applicable guarantee and prefix. Require inventory
approval and `testing-candidate` approval before retarget/merge.
