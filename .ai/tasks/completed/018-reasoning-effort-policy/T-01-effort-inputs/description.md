## Goal
Build isolated CLI and bounded readers. Validate requests and policy schemas. Exercise invalid and disabled inputs. Check deterministic fallback output.

## Context
- Dependencies: —. Apply the reviewed policy specification including C-4 binding precedence.
- Exclusive resources: none
- Constraints: Frozen test tree and validator, offline fixtures only. Keep selection authority unchanged.
- Purpose: Establish effort input validation before integrated review.

## Scope
- **In scope:** Build isolated CLI and bounded readers. Validate requests and policy schemas. Exercise invalid and disabled inputs. Check deterministic fallback output. Include supporting modules and contract fragments within this boundary.
- **Out of scope:** Live measurement, provider changes and parallel execution.
- **Target files:** scripts/effort-policy.py, scripts/check-effort-policy.py

## Steps
1. Build isolated CLI and bounded readers.
2. Validate requests and policy schemas.
3. Exercise invalid and disabled inputs.
4. Check deterministic fallback output.

## Acceptance Criteria
- Verify effort input validation against every assigned scenario and shared invariant. (covers: AC-05, AC-06, AC-11, AC-15, interface:policy-input)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-05 (REQ-08, REQ-19, REQ-21, REQ-37, REQ-45) — Given a missing policy path and, separately, `--no-policy`, when `resolve` runs for an Implementer with recommendation `medium` for its model and for a Validator, then `requested` equals `medium` and `harness-default`, and `resolved` equals `medium` and `null`, respectively; the same holds with `state: unknown` and the session exposing `medium` (Implementer `resolved: "medium"`); running each request twice yields byte-identical stdout; in-process runs with `socket.socket`, `subprocess.Popen`, `os.system` and `open` in a write mode patched to raise complete with exit 0; and the delivered C-4 text states that any `ORCHESTRAIL_EFFORT_POLICY` value other than empty or `on` (documented `off`) selects `--no-policy`.
  - AC-06 (REQ-11, REQ-12) — Given policy files that are invalid UTF-8, contain a duplicate key, an unknown key, 257 rules, 1,048,577 bytes, or a `target` with `enforce`, each reserved spelling in `levels`, and a policy with two matching minimum rules `m1` `low` and `m2` `high`, when `resolve` runs, then each exits 1 with `outcome: "stop"`, `resolved: null`, a `baseline` computed by step 2, and reason `policy-invalid` with `rules: []` (the malformed cases) or `policy-conflict` with `rules: ["m1","m2"]` (the last).
  - AC-11 (REQ-20) — Given a valid policy, an invalid one, an absent path and a valid policy with a value missing from `--capabilities`, when `check-policy` runs, then the exits are 0, 1, 1, 1, `valid` is `true`, `false`, `false`, `false`, and the `errors` arrays of the last three contain the codes `policy-invalid`, `policy-absent` and `value-not-declared` respectively.
  - AC-15 (REQ-30, C-1 exit 3) — Given requests with a Validator recommendation, role/stage `validator`/`execution`, scope `task` for an Implementer, `leaf_kind` contradicting the scope, `values` with `parameter: "absent"`, each reserved spelling as an escalation value, an unknown key, a repeated option, an unknown option, and both `--policy` and `--no-policy`, when `resolve` runs, then each exits 2 with empty stdout and one stderr line matching `^(invalid-arguments|invalid-request): ` that contains no fixture content or path. Include an unknown argument carrying an absolute path and an unknown key carrying a newline, a path and a unique marker. Stderr contains none of those strings or the actual request file path. An in-process run with `sys.version_info` patched to `(3, 10, 0)` exits 3 with `unavailable: python`.
- **Command:** python3 -I scripts/check-effort-policy.py
