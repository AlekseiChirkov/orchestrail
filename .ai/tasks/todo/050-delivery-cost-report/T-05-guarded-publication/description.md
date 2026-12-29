## Goal
Provide a command that verifies authority before any run is read and publishes linked immutable reports outside the store.

## Context
- Dependencies: T-04 (shared suite and preceding interface)
- Constraints: Python 3.11 standard library with annotations. Integers and Fraction only for money, never float. Fixtures are synthetic, offline and independent of the clock. English files without planning identifiers.
- Reason: Trust, argument rejection and durable publication form a security boundary around the pure transform.
- Exclusive resources: none

Off-limits: No second log reader, live collection activation, provider call, archive repair, new shared store or change to pricing arithmetic. Existing usage records and reports keep their bytes and meaning. Installed copies and deployment stay untouched.

## Scope
- **In scope:** Argument guard, bounded binding reading, signed authority, exact run selection, atomic publication, predecessor links and recovery after a lost acknowledgement.
- **Out of scope:** Reading the run store from Python, changes to the existing archive publisher and the retrospective workflow text.
- **Target files:** scripts/retro_delivery_report.py, scripts/check-delivery-cost.py

## Steps
1. Add scripts/retro_delivery_report.py with check and publish operations. Reject date, pipeline or limit filters with exit 2 before opening the binding or the store.
2. Read the binding and evidence through descriptors with owner, type, mode and size checks. Verify frozen digests, schema and project before selection.
3. Verify a signed delivery authority with the trusted key and RSA functions of usage_telemetry_ingest.py under a separate message domain. A digest alone grants nothing.
4. Allow the full store only with full-store authority. With partial authority require an authorized isolated corpus path. Emit exact project and run pairs only after every check passes.
5. Accept the loader dataset on standard input, verify that it holds only authorized pairs and build the report from it with the frozen evidence.
6. Publish versioned JSON and a summary with mode 0600 through atomic no-replace installation in a protected directory outside the store, with predecessor and input digests.
7. On an equal retry return the saved revision only while inputs and authority remain valid. Stop on different bytes for the same revision and require the predecessor to exist unchanged.

## Acceptance Criteria
- A binding combined with a date, pipeline or limit filter exits 2 with an argument error and opens neither the binding nor any store path. (covers: AC-01)
- Equal task numbers in two projects with authority for only one refuse the shared store. The same request with an authorized isolated corpus selects only the authorized project and run pairs. (covers: AC-02)
- Publishing the report after a revocation leaves the earlier report file byte-identical and links it as predecessor. (covers: AC-06)
- Reports of both generations remain readable and the current one shows zero acceptances for the revoked result. (covers: AC-13)
- After a persisted report with a lost acknowledgement, the same authorized snapshot returns the saved revision and the directory still holds one report for it. (covers: AC-14)
- New verified quality evidence produces a new revision that names the digest of its predecessor and withholds the price while unresolved. (covers: AC-21)
- The published JSON contains the built report unchanged and passes validation on reading. (covers: interface:delivery-report)
- Exit codes are 0 for success, 2 for rejected input and 3 for an input or output failure. Errors never print private values. (covers: interface:report-command)

## Test Plan
- **Level:** integration, contract
- **Scenarios:**
  - AC-01 → A binding combined with a date, pipeline or limit filter exits 2 with an argument error and opens neither the binding nor any store path.
  - AC-02 → Equal task numbers in two projects with authority for only one refuse the shared store. The same request with an authorized isolated corpus selects only the authorized project and run pairs.
  - AC-06 → Publishing the report after a revocation leaves the earlier report file byte-identical and links it as predecessor.
  - AC-13 → Reports of both generations remain readable and the current one shows zero acceptances for the revoked result.
  - AC-14 → After a persisted report with a lost acknowledgement, the same authorized snapshot returns the saved revision and the directory still holds one report for it.
  - AC-21 → New verified quality evidence produces a new revision that names the digest of its predecessor and withholds the price while unresolved.
  - delivery-report → The published JSON contains the built report unchanged and passes validation on reading.
  - report-command → Exit codes are 0 for success, 2 for rejected input and 3 for an input or output failure. Errors never print private values.
- **Edge cases:** symbolic link, wrong owner or mode, oversize input, bad signature, revoked authority on retry, concurrent writers, interruption before and after installation
