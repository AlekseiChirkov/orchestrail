# ADR-0041: Content-bound checks and independent scoped review

## Status

Accepted

## Date

2026-12-08

## Related Task

- Task: Scoped verification in the [current task index](../memory/state.md).
- Specification: Scoped verification in the [specification index](../specs/README.md).
- Related files: `scripts/scoped-verification.py`, `scripts/scoped_verification_engine.py`, `rules/contract-verification.md`, `templates/.ai/context/runbook.md` and `workflows/validation.md`.

## Summary

Review preparation makes coverage explicit. Independent reviewers can reuse a defined check's
verified outcome when its effective inputs match and focus a repair recheck on
the changed paths, open findings and affected obligations. The existing review entry points
retain their full-review path and their evidence, TDD and approval gates.

## Context

Repeated checks and repeated full inspection consume time even after narrow repairs. The
reviewer still needs an independently established subject, current check results, the full
change manifest and a visible outcome for each obligation. Changing inputs or uncertain
provenance can invalidate earlier evidence even at the same commit.

## Decisions

### Decision 1: Content-bound, review-side check receipts

**What was decided:** Reuse review-side receipts through explicit project opt-in per check.
Fingerprint the whole-tree input surface, including the physical worktree root, tracked and
non-ignored file identities, the command and its established directory, the executable, the
relevant environment and platform. Exclude the task directory where the preparation contract
prescribes it. Require usable output, a current runbook declaration and a reference from an
independent published review before reuse. A reused failure remains a failure.

**Why:** The same Git commit can have different checkout bytes, command resolution or
runtime inputs. An immutable receipt proves one execution, and the published review proves
the receipt was used for an independent determination.

**Alternatives:** Commit-only cache keys and ad hoc reuse omit material inputs. Inputs observed
through another check's working directory or an unaccounted external dependency are ineligible.

**Consequences:** Linked worktrees share receipt storage but have distinct worktree identities.
Capture artifacts retain their own integrity and storage contract. A missing or unverified
receipt requires a fresh check. Checks without a valid reuse declaration always run fresh.

**Related files:** `scripts/scoped_verification_engine.py:1019`, `scripts/scoped_verification_engine.py:1636`, `rules/contract-verification.md:31`.

### Decision 2: Finding-led recheck with explicit expansion

**What was decided:** Keep the complete change manifest and every obligation visible. In a
finding-led recheck, read the fix diff, resolve each open prior finding and carry only eligible
unchanged inspection evidence. Expand for missing or inconsistent evidence, scope or contract
changes, interface or shared invariant effects, or unknown impact. A reviewer may widen scope.
A composite always uses full review of its current combined result. Use the single `standard`
tier until an owner decision backed by independent comparison accepts another tier.

**Why:** A narrow repair may satisfy old findings while introducing unrelated effects. The
review still owns the complete changed surface and needs current evidence for its own result.

**Alternatives:** Unconditionally repeating every inspection loses the advantage for clearly
bounded changes. Treating a previous result or child review as current misses effects outside
that result's proven coverage.

**Consequences:** The original execution audit, required checks and independent roles remain
in force. The workflow blocks on unknown execution completion or a repeated input mutation.
An observed nonzero check creates a finding of at least important severity.

**Related files:** `scripts/scoped_verification_engine.py:738`, `rules/contract-verification.md:36`.

### Decision 3: Write-once records outside shared files

**What was decided:** Publish the review record before writing the verdict or task review
section. Store receipts and direct output under `<git-common-dir>/orchestrail-verification/`
and records under `<task>/verification/reviews/`. Exclude local review data from history
through `/.ai/tasks/*/*/verification/`. Set `ORCHESTRAIL_SCOPED_VERIFICATION=off` to retain
full review with the permitted capture or native check route.

**Why:** Independent review evidence needs an immutable publication boundary. Large local
evidence also needs separate retention from shared progress and the source tree.

**Alternatives:** Embedding records in shared task state would serialize otherwise separate
writes and obscure immutable evidence. Full review remains available for older tasks,
unsupported environments and removed evidence.

**Consequences:** Only the authorized publisher writes a record, and the shared-state writer
verifies it before applying a review delta. Output and record stores can be removed while no
review runs. Their removal forces fresh checks or full review where evidence is missing.

**Related files:** `rules/contract-verification.md:6`, `.gitignore:11`.

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| How does a failing defined check affect review? | A nonzero exit is a finding of at least important severity. Unknown completion blocks. | Identical classification with and without the helper. |
| Who publishes when the caller owns publication? | The reviewer returns the review draft to the caller. | The caller verifies the handoff and publishes before applying shared-state effects. |

## Rejected Options

Reuse based only on a Git revision, dependent review based on the implementer's reasoning,
and mutable shared records were rejected for the reasons in the decisions above.

## Implications for Future Work

Preserve publication identity, current approval gates, and full fallback when adding consumers.
Do not treat reusable review receipts as results of a fresh complete test run.

### Audit dispositions

| Proposal | Disposition |
|---|---|
| AUD-08-047 | Declined. Sharing Discovery's resolution-only result changes task dispatch and lies outside review verification. |
| AUD-08-048 | Declined as proposed. Keep separate contract and code reviews with independent inspection. Both use the same preparation and evidence rules and can reuse a qualifying receipt. |
| AUD-08-049 | Implemented for post-fix review ownership. Validation refreshes the affected review evidence once for the changed surface, and final checks accept it only when it remains current. The finalizer requests a fresh review when current evidence is missing. |
| AUD-08-050 | Declined. A specification critic's source-reading loop is outside check and review evidence on a changed worktree. |

## Verification

The independent workflow review confirmed the current approval gates and archival compatibility.
The default validator passed 902 checks, with two optional skips. The standalone
`python3 -I scripts/check-scoped-verification.py` suite passed 210 cases under CPython 3.12.16
before the documentation acceptance cases were added. Instruction lint and context checks
also passed. These are source and offline fixture results.

## References

- [Review contract](../../rules/contract-verification.md)
- [Source audit](../../docs/audits/2026-11-17-rules-workflows-audit.md)
- [Bounded tool output](0036-task-016-bounded-tool-output.md)
- [Operator guide](../../docs/USAGE.md#scoped-verification)
