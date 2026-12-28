## Goal
Make the stacked merge review reproducible with local regression checks.

## Context
type: leaf
The accepted policy in ADR-0045 is unchanged. No dependencies.

## Scope
Extend scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py
and scripts/check-phase-finalize.py. Document read limits in hooks/git_rails.py.
Keep executable policy and original task history unchanged.

## Steps
1. Require the hook read limitations in the safety documentation check.
2. Document the verified SHA flag and the per-merge output behavior.
3. Exercise matching bound commands with separately invalid lease graphs.
4. Assert verified receipt failures, remote ordering and journal failures.
5. Check the recovery guarantee and verify the archive handoff.

## Acceptance Criteria
- AC-01 (REQ-01) Given a valid journal and matching command, when each lease is tested separately, then the hook guards a merge bringing in no other candidate, a merge bringing in a candidate plus an unrecorded single-parent commit, and an otherwise valid merge outside integration. Isolate each failed check and allow the valid control.
- AC-02 (REQ-02) Given verified merged receipts, when the head is absent locally or a chain merge brings in no other candidate, then tests require `pr-head-mismatch` and respectively `head object is unavailable` or `merge <full sha> brings in no other recorded branch` with the fixture SHA.
- AC-03 (REQ-03) Given a rebound lease on a single-parent descendant, when recording cleanup, then tests require `remote-tip-changed` with `head is not a merge-only first-parent descendant of the recorded tip`.
- AC-04 (REQ-04) Given a kept journal binding and unchanged remote lease, when integration loses the merge but retains original tips, then tests require `remote-tip-changed` with `has unrelated work; head is not reachable from integration`.
- AC-05 (REQ-05) Given a verified receipt and remote reporting one advanced head, when assessed, then tests require the remote entry followed by the pull request entry with matching SHA and distinct references.
- AC-06 (REQ-06) Given the coordinator header, when the recovery sentence is absent, then the safety text check fails for loss of the original-tip guarantee for expected_tip, recovery_command, recovery packs and local deletion.
- AC-07 (REQ-07) Given the hook documentation, when reviewed, then it explains why unsupported `--end-of-options` fails closed even for validated SHAs and why the Git timeout does not bound the volume of per-merge `rev-list` output.
- AC-08 (REQ-08) Given the original specification and deferred items, when the handoff is checked, then the recorded SHA-256 matches the original file, each finding and proposal has a disposition, and the plan identifies affected links, retained historical evidence and the portfolio coordinator as owner of publication under `.ai/specs/completed/` after integration.

## Test Plan
Smoke and integration checks. Use the safety suite for invalid and valid leases
(AC-01), recovery text (AC-06) and missing compatibility or timeout notes (AC-07).
Use the workflow suite for absent and unrelated PR heads (AC-02) and matching
remote heads (AC-05). Use the coordinator suite for changed and retained bindings
(AC-03 and AC-04). Compare the original digest and current references with the
recorded handoff (AC-08). Run the contract validator at the combined gate.
