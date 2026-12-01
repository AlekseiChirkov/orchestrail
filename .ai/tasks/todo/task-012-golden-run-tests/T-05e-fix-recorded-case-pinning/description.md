## Goal
Refuse repeat recorded imports when the selected case no longer matches the approved case fingerprint. Every attempt in an experiment must use the same approved acceptance contract.

## Context
- Validation finding 1 concerns recorded evidence intake in T-05a. The first import initialized the experiment with the approved full case and hidden-tree identity. The next import accepted modified hidden evidence under the earlier identity.
- Approved integration witness on aa67bd604a51f6ff9474e74b24af1cf495161d00: after one accepted import, a revised hidden test with an unchanged seed produced a second finished attempt. The subsequent report pooled both attempts. Independent witness output SHA-256 4434bedad4ec3d59ef0c7aa20d5fa1106fc32e106394f69c6730297f153d0121.
- Dependencies: T-05a, T-05b, T-05c, T-05d; delivery branch follows the reviewed operating manual.
- Constraints: use Python 3.11+ standard library and existing case fingerprinting, test-only RED and retained prior test bytes, canonical ledger and result shapes, and exact source-guard re-pin. Use local synthetic recorded data only.

Off-limits: changes to approval, manifest, result or ledger schemas, existing seed comparability diagnostics, previously published evidence, live adapter behavior, workflow rules, CI, validator or sync scripts, earlier tests, real adapter invocation, or runtime dependency installation.

## Scope
- Check the selected case fingerprint on admission of a repeat recorded import into an initialized experiment.
- Preserve recorded-seed comparability and its existing refusal ordering, approval authorization, plan binding, reservation limits and normal repeat imports.
- Target files: `scripts/golden_runner.py`, `tests/golden-runs.py`, `tests/fixtures/validator-runtime/source_guard.py`, `tests/fixtures/validator-runtime/source_guard_exceptions.json`.

## Steps
1. Add a public CLI integration test with an approved recorded-only manifest and an initially accepted import. Change only the selected synthetic hidden corpus while leaving the matching recorded seed intact. Observe that the current second import proceeds under the stale approved identity.
2. Reuse the approved full case fingerprint check on a repeat import, inside the experiment lock and before the next reservation. Report the same `case-digest` preflight error used for an unapproved case fingerprint during initialization.
3. Verify that the refusal leaves the archived workspace, run log, ledger, existing attempts, approval and outcome evidence byte-identical. Restore the exact pinned case bytes and verify normal admission.
4. Re-pin the source guard as the last source operation. Run the paired offline suite, focused guard suites and full contract validation. Revalidate the combined recorded, limits, cancellation and resume paths after independent leaf closure.

## Acceptance Criteria
- With an unchanged recorded seed and a changed selected case fingerprint, a repeat `import-recorded` exits 5 with `case-digest`, publishes no attempt reservation or artifact, and leaves the existing experiment and recorded input unchanged.
- With the approved case restored, import of the previously refused unit proceeds normally. The original successful attempt, coherent ledger order and original accepted evidence are retained.
- A mismatched recorded seed continues to exit 2 with `incomparable`. Scope stays limited to repeat recorded intake with the same approved evidence plan.
- The source guard, companion suites, inventory oracle and full contract validator pass with the updated pin. All prior golden-run tests retain their bytes.

## Test Plan
- Level: public CLI integration and guard smoke.
- Primary scenario: imported evidence with one accepted unit, restored-source retry after the selected case changes, and exact pre-refusal experiment tree hash.
- Boundary: comparing an independently changed recorded seed preserves `incomparable`; no launch invocation is recorded.
- Combined rerun: import followed by limit refusal, exact resume, changed input refusal, cancellation, and idempotent resume.
