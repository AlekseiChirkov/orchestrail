# T-05b — Hook installation test independent of the directory name

## Goal
The hook-installation acceptance test chooses its expectation from the deployment target itself, not from a substring of the absolute path, so it passes when the run directory's path contains `claude` or `codex`.

## Context
- Dependencies: T-05a. Runs on the shared branch `docs/test-suite-baseline-profile` before the baseline candidate.
- Cause: `tests/hook-install.sh:798` picks the expected installation result with `'claude' in str(target)`. Under the runner the target lies below the unit's private TMPDIR; when that path contains `claude` (for example Claude Code's `/tmp/claude-<uid>/…` temporary directories) the Codex target is judged as the Claude one and `test_hook_sync_embeds_capabilities_once_and_preserves_all_deployment_targets` fails (`'installed' not found in … "reason":"no-native-adapter"`). Found by the first sequential profile run (T-05 attempt 1).
- This edits a file under `tests/`: follow the frozen-inventory discipline — source-guard re-pin per `tests/fixtures/validator-runtime/README.md`, an inventory-amendment record only if an outer result changes, superseded-check receipt rows only if amendment records are added, identity-ledger refresh if a pinned line moves.

Off-limits: inherited task Off-limits; weakening or deleting the assertion; any other test change.

## Scope
- **Target files:** tests/hook-install.sh; tests/fixtures/validator-runtime/ guard records as required.

## Steps
1. Reproduce: run the acceptance group with TMPDIR under a path containing `claude` and observe the failure (RED evidence).
2. Compare against the known Claude deployment target path (or its adapter identity) instead of a substring of the absolute path.
3. Re-pin the source guard; run the hook-install suite directly with TMPDIR under `/tmp` and under a `claude`-containing path, then one complete default validator ALONE with 0 failed.

## Acceptance Criteria
- Before the fix the test fails when the run directory path contains `claude`; after it, it passes with and without such a path, and it still fails if the Codex target reports `installed` where `unavailable` is expected (probe).
- One complete default validator run reports 0 failed, with the oracle, characterization and source-guard results passing.

## Test Plan
- **Level:** integration (real installer against temporary homes).
- **Edge cases:** a path containing `codex`; a path containing both words.
