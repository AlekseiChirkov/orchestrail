# Require current review evidence at completion and publication

## Goal

Guard completion and publication with current, exactly identified approvals, current combined evidence and a consistent check-input snapshot.

## Context

- Dependencies: T-06-fix-review-blockers.
- Independent task review reproduced five acceptance defects against the exact tested source. The owner directed autonomous correction of all findings.
- Preserve the old replay, approval and archive proofs. Current completion and delivery reject missing or unbound evidence.

## Scope

- **In scope:** Exact task and integration approval identities, explicit handling of unapproved started fixes, complete descriptions for active approved fixes, current composite member and source bindings, and a stable publication snapshot for all check receipts.
- **Out of scope:** New lifecycle statuses, new approval policy, parallel scheduling, additional protected fixture changes, and rewriting finalized archive history.
- **Target files:** scripts/finalization_evidence.py, scripts/scoped_verification_engine.py, scripts/check-scoped-verification.py, workflows/composite-validation.md, workflows/validation-issues.md, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py.

## Steps

1. Reproduce each independent finding in the real completion, delivery or publication reader.
2. Enforce current approvals, full decision subject identity and complete fix descriptions.
3. Bind composite acceptance to current membership and current reviewed bytes.
4. Verify all receipts against one current input snapshot before the immutable write.
5. Replay the focused regressions and independently validate the corrected source.

## Acceptance Criteria

- A classified started fix with revoked approval cannot enter completion or delivery, and an approved fix requires its complete assigned description.
- Meaningful punctuation in a finding title survives identity comparison; a different decision title cannot authorize the old fix.
- Active composite completion requires current independently verifiable membership and combined inputs. A stale or absent binding stops the active reader and leaves historical archive behavior intact.
- The publisher refuses a draft assembled from different check input trees, including a change while it verifies the receipts. Current stable results remain publishable.

## Test Plan

- **Level:** contract and integration.
- **Scenarios:** Authoritative approval removal, similar titles, missing descriptions, stale or missing composite evidence after membership and source changes, and two real receipts with a controlled source change during publication.
- **Edge cases:** Inactive never-started fixes, existing archives, correct approved titles, and valid stable records must retain their observed behavior.
