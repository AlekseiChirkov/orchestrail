## Goal
Verify and provision CodeGraph releases as a verified part of local project navigation.

## Context
- Dependencies: none.
- Constraints: Preserve existing permissions, Git history, project settings and direct-search fallback.
- Reason: One verified release lifecycle, exercised without a live provider in the deterministic test suite.

Off-limits: External project roots, unverified installations, user services and unrelated workflow behavior.

## Scope
- **In scope:** REQ-03 and the release portion of REQ-07, AC-02, AC-04 and AC-09.
- **Out of scope:** Behavior owned by the other leaves and automatic modifications to consumer configuration.
- **Target files:** `scripts/codegraph_release.py`, `scripts/check-codegraph-release.py`, `scripts/check-codegraph-release-safety.py`

## Steps
1. Define the exact official release, artifact names and immutable bundle digests for the four supported host pairs.
2. Implement private release directories, an exclusive install lock and admissible artifact reuse.
3. Validate archive entries and published installation digests before any provider execution.
4. Apply the caller deadline and distinguish unsupported, denied, unavailable and corrupt artifact outcomes.

## Acceptance Criteria
- An official fixture bundle for each supported pair is selected by exact identity and installed only after digest and member validation.
- A second caller reuses the verified installation with zero downloads. A malformed, tampered or denied fixture never executes or replaces unrelated files.
- An interrupted or contended install leaves no partially published release and respects the caller deadline.

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - Scenario 1: An official fixture bundle for each supported pair is selected by exact identity and installed only after digest and member validation.
  - Scenario 2: A second caller reuses the verified installation with zero downloads. A malformed, tampered or denied fixture never executes or replaces unrelated files.
  - Scenario 3: An interrupted or contended install leaves no partially published release and respects the caller deadline.
  - Regression checks: Bind extracted bytes to the verified digest and enforce the total deadline at publication and on reuse. Exercise deadline and interruption behavior with controlled clocks and explicit readiness signals.
- **Edge cases:** Permission denial, invalid or missing data, interference and retry where they affect this boundary.
