spec_path: .ai/specs/completed/048-macos-host-followup.md
contract_version: 0.9.0
flow: full
base_branch: main
branch_model: per-composite

## Phases
- discovery: complete
- execution: complete
- validation: complete
- finalization: complete

## Solution Design

Keep the public cleanup interface. Withhold unknown group IDs after wait and
match recorded start identities in the test fixtures. Pin process observations
to the C locale. Use bracket arithmetic frames to preserve command substitutions.
Resolve the standalone hook fixture path before deriving its environment.

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Share fixture identity checks | 4 | 5 | 5 | 5 | 4 | 23 |
| Duplicate identity checks | 4 | 5 | 3 | 4 | 5 | 21 |

**Winner:** Shared fixture checks keep both suites consistent.
**Anti-overengineering check:** passed, both suites need the same signal guard.
**Evidence:** ADR-0043 and the existing recorded-group test.

### Off-limits
- No expanded command bans, Linux runner port, deployment or historical receipt edits.

### Invariants
- Preserve worker ownership checks, explicit bare-group support, genuine redirections and inventory coverage.

### Acceptance Criteria
- AC-01 (REQ-01) Given a recorder that returns no identity, when a worker is reaped, then its cleanup receives a marker without a bare group and explicit bare group tests still pass.
- AC-02 (REQ-02) Given a ps shim checking the locale, when recording a group and sweeping processes, then every ps call sees LC_ALL=C and a mismatched live leader is spared.
- AC-03 (REQ-03) Given matching, changed and missing identities, when both fixture suites clean up survivors, then only matches receive SIGKILL and all survivors are reported.
- AC-04 (REQ-04) Given the helper description, when reviewed, then it states that a new session lacks a controlling terminal and recommends a pipe or file for input.
- AC-05 (REQ-05) Given a symlink TMPDIR, when running the standalone hook suite, then it exits zero with a physical fixture root.
- AC-06 (REQ-06) Given `a[x<<2]=1` and `y=$[ x << 2 ]` in separate scripts, when followed by nproc and a real here-document containing nproc, then the scanner reports only the command outside the body in each script.
- AC-07 (REQ-07) Given the timeout status and expiry scenarios, when run, then true succeeds under 2.5 seconds and the 0.5 second sleep bound still expires with status 124.
- AC-08 (REQ-08) Given the staged archive plan, when checking it against the checkout, then its SHA-256 matches the original file, its completed destination is unused, every live link is listed, each finding has verification evidence and the original task is unchanged.

## Decisions

Full Discovery applies because the change touches more than three files and the
delivery session requires it. The reviewed digest is eede2ea45f04580b32f17b54886e3d9a70bda8bfce634da35c75cb1ca906dbd7.
Testing policy is off. Use the inherited model and effort. No explicit switch.
The portfolio owner handles archive publication after integration.

## Subtask Progress

T-01 | Validator portability | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Focused GREEN after RED against d20826e. Test commit 9295190fad0e33fe9243583448bef26cbbe9e2b3.
  target_files: scripts/validate-contracts.sh, scripts/run-with-timeout.py, scripts/portability-scan.py, tests/acceptance-cleanup.py, tests/fixture_process.py, tests/validator-fixture-portability.py, tests/log-step-hook.sh, tests/portability-guard.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py
  blocker: none
  notes: Smoke. RED digest — recorded-groups passed an extra bare group and inherited POSIX for all three ps calls. Both recorded-groups and timeout-expiry signalled mismatched and missing identities. Scanner edges missed nproc in both cases. Hook dispatch under TMPDIR=/tmp used a symbolic root. Sandbox denied ps, so the two process probes ran outside the sandbox.
         GREEN 2026-12-28 on macOS with system utilities, Bash 5.3 and Python 3.13.18. Frozen assertions retained. No deployment.
         AC-01/02 (#10, locale proposal) — recorded-groups verifies marker-only cleanup, explicit bare groups, matching leaders and C locale. All five acceptance cleanup scenarios passed.
         AC-03 (#16) — both private-child probes preserve mismatched and unknown identities, kill only the match and report all survivors.
         AC-04 (#11) — helper describes the missing controlling terminal and redirected input. Piped payload preserved in timeout-status.
         AC-05 (#12) — TMPDIR=/tmp bash tests/log-step-hook.sh passed all 41 tests.
         AC-06 (#15) — scanner banned, allowed, edges, usage and repository checks passed. Review reproduced false negatives for literal brackets before a semicolon and across a pipeline. Both added regressions passed with nested substitutions and real here-documents.
         AC-07 (fractional margin proposal) — timeout-status permits 2.5 seconds for true, timeout-expiry retained the 0.5 second limit. All five fixture scenarios passed.
         AC-08 — source digest and unused destination verified. Git reference search matched the archive plan plus base-bound citations. Historical task state unchanged.
         Pin scope approved for direct consumers. Stale scheduler bytes and guard classifications failed before refresh. Frozen inventory unchanged. Oracle passed 27 checks, guard suites passed 41 checks, final source guard passed. Runner completeness returned no violations.
         Scheduler and hook amendment SHA-256 61868447e7a90723ac0e7d4fef136b208a7e8c7933b2725cdd76187d9b19c02b to dabc4988998c2b9e283f30e81d08ff0b37d4c4e7ba668edb88e85c5e52d0a7a8. Hook observation hashes preserved.
         Reviewed source inventory 718acc44ded81b862b407f682af7b5c6d0f9339447ca99ee47db6bf3ff0afe1c to 792bc3002552e77e46e8d477420832e04c667dc41ecda001f7f1f52799581434.
         Guard manifest f745e9afdacbb6592d1cb687157d9d9cbdf589f8c02e4a5a4407601f07bb2131 to 8c2bbb5077db1bb1f43875227948c90644652f0536b58e33d5e75d0dd08e5019. Replaced two removed process queries with four scoped sleep and ps call records in the shared helper.
         Corrected only the plan’s no-dependency syntax from None to an em dash. Selection read-back confirmed the same inherited decision and description. Dispatch d76749c202a34b70913ffe48558743bd remains the sole completed execution.
         verification: review T-01 check none — full review, ORCHESTRAIL_HOME unavailable
  branch: fix/validator-portability
  base_branch: main
  base_commit: 0cb2e87b19cc1f50d8858c19989f7f6f6b697e9c
  commits: d20826e47b56ba319b9516848d4b5c52fadc4ae0, 9295190fad0e33fe9243583448bef26cbbe9e2b3, 7bd1fc67ebe1b8b18960f050938cb27f8a5e16f8, 7d1ccd5ed76799e8d93d98a7b08104177729514c, fecb91ce774fa8076332d0acff13e6f2004c9338
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/474

## Archive handoff

Source .ai/specs/031-macos-native-host-support.md at 0cb2e87b19cc1f50d8858c19989f7f6f6b697e9c.
SHA-256 40b2b564d48e5a7b7b7dac02a55b711913e961f6407f9457ac95c7d7546d5f8e.
Destination .ai/specs/completed/031-macos-native-host-support.md.
Coordinate current links in .ai/specs/README.md and .ai/adr/0043-task-031-macos-host-baseline.md.
Preserve the historical task's source identity and finalization evidence.
Reconcile the current pointer at .ai/tasks/completed/task-031-macos-native-host-support/state.md:1
separately from the recorded original path at line 771.
Keep original citations in the follow-up specification and this record bound to the base.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"49359faaba9a3dacdfe6c58dff3007fa5f72697a1e6b557c3b456522b40e9812","effort":null,"evidence":["Codex Work fresh worker and follow-up probes","Codex Work inherited worker probe 2026-12-28"],"kind":"session-default","model":null,"observation_date":"2026-12-28","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex Work inherited worker probe 2026-12-28","row_sha256":"7e54c3b6a3393154f913e5e4d85c3650a826a0f70bf384ef75e844e81fa8e31c","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}

## Open Questions (batch)
None

## Execution Report

Restrict cleanup after wait to a recorded identity or marker. Check launch identity before signaling leftover fixture processes, normalize physical paths, and preserve command detection after arithmetic shifts.

All 41 hook tests, five cleanup scenarios, five timeout scenarios, scanner checks, 41 guard checks and 27 oracle checks passed.

The full native macOS validator passed 1,010 checks with zero failures. Two optional private hygiene checks were skipped. The original tests and approved inventory were preserved.

Full review used the native commands because the scoped launcher was unavailable. The optional run log was unavailable. The inherited execution route did not set model or effort overrides. No deployment or release.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Preserve worker ownership checks, explicit bare-group support, genuine redirections and inventory coverage. | PASS: Independent review found that an initial bracket scan could cross a command separator or pipeline. Added regressions and restricted recognition to assignment positions. The reviewed source pins replace two process checks with four explicit fixture calls. The scheduler bytes, hook source hash and 60 observation offsets were checked independently. No coverage waiver changed. |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 (REQ-01) Given a recorder that returns no identity, when a worker is reaped, then its cleanup receives a marker without a bare group and explicit bare group tests still pass. | PASS: The empty recorder uses marker-only cleanup. Explicit bare-group checks still pass. |
| AC-02 (REQ-02) Given a ps shim checking the locale, when recording a group and sweeping processes, then every ps call sees LC_ALL=C and a mismatched live leader is spared. | PASS: Recorded group and sweep observations use the C locale and preserve mismatched leaders. |
| AC-03 (REQ-03) Given matching, changed and missing identities, when both fixture suites clean up survivors, then only matches receive SIGKILL and all survivors are reported. | PASS: Private children with unknown or changed identities survive both probes. Only the match receives SIGKILL. |
| AC-04 (REQ-04) Given the helper description, when reviewed, then it states that a new session lacks a controlling terminal and recommends a pipe or file for input. | PASS: Piped input works and the helper documents the absence of a controlling terminal. |
| AC-05 (REQ-05) Given a symlink TMPDIR, when running the standalone hook suite, then it exits zero with a physical fixture root. | PASS: The hook suite passed all 41 tests under a symbolic temporary root. |
| AC-06 (REQ-06) Given `a[x<<2]=1` and `y=$[ x << 2 ]` in separate scripts, when followed by nproc and a real here-document containing nproc, then the scanner reports only the command outside the body in each script. | PASS: Scanner edges cover shifts, nested substitution, ordinary brackets, pipelines and real here-documents. |
| AC-07 (REQ-07) Given the timeout status and expiry scenarios, when run, then true succeeds under 2.5 seconds and the 0.5 second sleep bound still expires with status 124. | PASS: The success fixture now uses 2.5 seconds. The original fractional expiry still returns 124. |
| AC-08 (REQ-08) Given the staged archive plan, when checking it against the checkout, then its SHA-256 matches the original file, its completed destination is unused, every live link is listed, each finding has verification evidence and the original task is unchanged. | PASS: The handoff records the original digest, unused destination and affected links. |

### Off-limits
| Constraint | Status |
|---|---|
| No expanded command bans, Linux runner port, deployment or historical receipt edits. | PASS: Independent review of the complete product diff against 0cb2e87b confirmed scope. |

## Code Review

### Findings
None

### Summary
Independent review found that an initial bracket scan could cross a command separator or pipeline. Added regressions and restricted recognition to assignment positions. The reviewed source pins replace two process checks with four explicit fixture calls. The scheduler bytes, hook source hash and 60 observation offsets were checked independently. No coverage waiver changed.

## Issue List

### Approved
None

### Deferred
None

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Deferred
(none)

## Final Verification
verification-record: {"observed_at":"2026-12-28T02:55:11Z","source_tips":{".":"fecb91ce774fa8076332d0acff13e6f2004c9338"},"provenance":"Independent review and exact committed delta verification","coverage":"The scanner regression and edge cases passed at the final reviewed tip. Verified the complete delivery diff and rendered task history against current memory. The only change after the product tests was the task-local history file. Full product checks and limitations are recorded separately.","commands":[{"argv":["git","diff","--check","0cb2e87b","HEAD"],"exit_code":0,"stdout":"","stderr":""},{"argv":["python3","-IB","-c","from pathlib import Path\nimport sys\nsys.path.insert(0,\"scripts\")\nfrom delivery_knowledge import STATE,PROGRESS,parse_deltas,render\ndelta=parse_deltas(Path(sys.argv[1]).read_bytes())\nassert len(delta)==2\nfiles={STATE:Path(STATE).read_bytes(),PROGRESS:Path(PROGRESS).read_bytes()}\npreview=render(files,delta)\nassert not preview.conflicts and all(files[item.path]!=preview.files[item.path] and item.after.encode() in preview.files[item.path] for item in delta)\nassert preview.files[PROGRESS].startswith(files[PROGRESS])\nprint(\"Verified task history and append-only progress.\")",".ai/tasks/todo/task-048-macos-host-followup/knowledge-deltas.json"],"exit_code":0,"stdout":"Verified task history and append-only progress.\n","stderr":""},{"argv":["python3","-IB","tests/portability-guard.py","edges"],"exit_code":0,"stdout":"","stderr":""}]}

## Reconciliation
No architectural change or revised requirements. The task-local deltas update memory and progress after integration. Shared roadmap and original archive publication belong to the portfolio owner.

## Spec Sync
sync: complete
synced_at: 2026-12-28T03:57:54+00:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/completed/048-macos-host-followup.md
