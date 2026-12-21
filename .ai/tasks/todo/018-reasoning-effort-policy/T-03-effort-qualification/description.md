## Goal
Verify evidence and owner approval. Bind report and manifest to the exact comparison. Check lowering and rejection paths.

## Context
- Dependencies: T-02. Apply the reviewed policy specification including C-4 binding precedence.
- Exclusive resources: none
- Constraints: Frozen test tree and validator, offline fixtures only. Keep selection authority unchanged.
- Purpose: Establish effort qualification before integrated review.

## Scope
- **In scope:** Verify evidence and owner approval. Bind report and manifest to the exact comparison. Check lowering and rejection paths. Include supporting modules and contract fragments within this boundary.
- **Out of scope:** Live measurement, provider changes and parallel execution.
- **Target files:** scripts/effort-policy.py, scripts/check-effort-policy.py

## Steps
1. Verify evidence and owner approval.
2. Bind report and manifest to the exact comparison.
3. Check lowering and rejection paths.

## Acceptance Criteria
- Verify effort qualification against every assigned scenario and shared invariant. (covers: AC-04, interface:policy-input, interface:effort-decision, interface:verified-lowering)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-04 (REQ-06, REQ-07) — Given a Validator target `low` under the fixture capability, when `resolve` runs with no qualification, with a report whose digest differs, with verdict `insufficient-data`, with a manifest whose candidate's validator effort is `medium`, with a manifest whose variants differ in validator model, a report from a different manifest with the same experiment ID, a manifest model differing from the dispatch model, an unknown default-worker model, and with a verifying reference, then the first keeps the baseline with `rule-unqualified`, the mismatches keep it with `qualification-invalid`, and the last applies the rule with `rule-qualified`; every decision has `actual: "unknown"`, a C-5 `dimension_source`, no numeric reasoning measure, and no fixture path.
- **Command:** python3 -I scripts/check-effort-policy.py
