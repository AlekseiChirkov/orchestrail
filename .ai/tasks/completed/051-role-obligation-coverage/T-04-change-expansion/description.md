## Goal
Expand the expected map from the actual changes so that affected consumers, documentation surfaces and repair steps cannot be left out.

## Context
- Dependencies: T-03 (shared module, suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The exact input and result shapes are in the parent state under Solution Design → Decision.
- Reason: The fixed surface tables and interface expansion depend on changes, not on the lists of any author, and each route is accepted separately.
- Exclusive resources: none

Off-limits: No change to the behavior of the existing `check`, `measure`, `compare`, `obligations` and `evidence` operations. No copied rule text, no shortened mandatory input, no edit of an obligation baseline by a result. No file writes, network, live activation, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** Interface parties and restrictions, change records, the documentation, code and repair surface tables, route results and invalidation through dependencies.
- **Out of scope:** Parsing of real documentation or code, automatic discovery of consumers and the command line.
- **Target files:** scripts/obligation_coverage.py, scripts/check-obligation-coverage.py

## Steps
1. Validate interface records with one producer, distinct consumers, one combined verification owner, the contract section of each party and its restriction IDs. Validate change records with route, path, interfaces, finding reference and reuse sites.
2. For each changed interface add the contract section and every restriction of the producer, the consumers and the verification owner to the expected map before implementation. An ID without an obligation record is missing with the contract source as reference.
3. Define the code surfaces interface consumers, tests and integration.
4. Define the documentation surfaces audience, page, parser, help text, rendered examples, incoming links, generation and publication. Add the affected implementation unless the change is known to promise no new behavior.
5. Define the repair surfaces reproduction, reuse sites, integrated revision, memory and publication for each change that follows a finding. Require an obligation for each named reuse site and report an unknown site list as a gap. Publication is absent only with a recorded nonapplicability reason.
6. From the review phase on, require at least one expected or excluded obligation for each surface of each change. Report a missing surface as a gap that names the change and surface.
7. Return a separate result for the code and documentation route. Evidence of one route never closes a surface of the other.
8. Mark receipts and evidence stale when a source that they depend on changed, and repeat this check for review, repair, closure and memory.

## Acceptance Criteria
- A change of an interface whose consumer has a restriction that no list names puts the consumer contract and the restriction in `missing` in the before check for implementation. (covers: AC-03)
- A changed command example that promises new behavior requires the page, parser, help text, generated pages, links and affected implementation in review. Complete evidence on the code route leaves the documentation route incomplete. (covers: AC-04)
- After a source changes following a finding, earlier evidence is stale and closure needs new evidence for reproduction, every reuse site, the integrated revision, memory and required publication. (covers: AC-07)
- Expanded items follow the same ownership, condition and exclusion rules as listed items of the map. (covers: interface:obligation-map)
- Expanded items appear in the reading states of the before check like listed items. (covers: interface:reading-view)
- Surface gaps are part of the coverage record, keep it valid and prevent the decision `complete`. (covers: interface:coverage-record)
- The record holds one result for each route and one row for each changed interface with producer, consumers and verification owner. (covers: interface:change-expansion)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-obligation-coverage.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-03 → A change of an interface whose consumer has a restriction that no list names puts the consumer contract and the restriction in `missing` in the before check for implementation.
  - AC-04 → A changed command example that promises new behavior requires the page, parser, help text, generated pages, links and affected implementation in review. Complete evidence on the code route leaves the documentation route incomplete.
  - AC-07 → After a source changes following a finding, earlier evidence is stale and closure needs new evidence for reproduction, every reuse site, the integrated revision, memory and required publication.
  - obligation-map → Expanded items follow the same ownership, condition and exclusion rules as listed items of the map.
  - reading-view → Expanded items appear in the reading states of the before check like listed items.
  - coverage-record → Surface gaps are part of the coverage record, keep it valid and prevent the decision `complete`.
  - change-expansion → The record holds one result for each route and one row for each changed interface with producer, consumers and verification owner.
- **Edge cases:** change without an interface, interface without consumers, one change on both routes, unknown behavior promise, unknown reuse sites, several findings, chain of dependencies, surface excluded by a verified waiver

### Deferred to the final check of the specification
Full contract validator, `scripts/check-context-tiering.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py` and the new suite on Python 3.12. Run them once after all leaves and report them as not run until then.
