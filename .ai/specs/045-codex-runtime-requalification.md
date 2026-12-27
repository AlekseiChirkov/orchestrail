# Codex runtime requalification

> **Status on 2026-12-27.** Planned. [Autonomous delivery](completed/030-autonomous-spec-delivery.md)
> has shipped. OQ-01 still calls for checking where Codex exposes `CODEX_VERSION`.

## Source

Owner request of 2026-12-25 (language: Russian, translated). The owner first asked that
`/deliver-spec` work "fully autonomously, without stops and without returning to the user".
A follow-up list named one remaining stop: after a Codex CLI update its capabilities must be
verified again by hand. The owner asked for a specification of that item, without
implementation.

## Context & Problem

- `/spec-run` checks `sub-agents`, `agent-messaging` and `git` before any side effect and
  requires `state: yes` plus a permitted session tool (`workflows/spec-run.md:84`). A scoped
  positive record that does not match the session cannot satisfy the guard
  (`workflows/spec-run.md:91`). `/deliver-spec` verifies the same capabilities before
  binding (`workflows/deliver-spec.md:29`).
- The Codex declaration requires the session to match each record's runtime and treats a
  mismatch as `unknown` (`harness/codex/capabilities.md:21`). Its three positive records name
  one version, `codex-cli 0.179.0` (`harness/codex/capabilities.md:27`, `:40`, `:61`).
- On 2026-12-19 this stopped two Codex sessions on the owner's machine, one in this repository
  and one in another project: version `0.179.0-alpha.5.1` was installed and
  `0.173.0-alpha.4.1` was recorded. Both sessions had the needed tools.
- On 2026-12-25 the installed binary reports `0.180.0-alpha.5.1`, so the records do not match
  it. Session metadata of the preceding days shows several versions in use on one machine,
  because the desktop application and the editor extension carry their own binaries.
- Requalification today is a manual procedure (`harness/codex/capabilities.md:84`) followed by
  an edit, a merge and a deployment. It holds one version at a time, so sessions on another
  version still mismatch.

- Codex exposes its session version to commands as the environment variable `CODEX_VERSION`. In
  a session of 2026-12-21 a recorded digest of that variable equals the digest of
  `0.179.0-alpha.5.1`, the `cli_version` in the metadata of the same session. This is an
  observation from local session logs on the owner's machine, which are not in the repository;
  Discovery must reproduce it. Other versions were not checked.

The consequence is that a routine application update stops autonomous delivery although every
required mechanism works.

## Goal

A delivery or orchestrated run that starts on a Codex version without matching evidence
verifies the required mechanisms itself, inside the current session and before any project
side effect, then continues when they work. It still stops when a mechanism is missing,
forbidden or fails its probe, when the version is unavailable and the declared records do not
pass today's check, and when the record store is unavailable. No capability is assumed from a version number.

## Scope

- Requalification of `sub-agents`, `agent-messaging` and `git` for the Codex harness.
- A machine-local store of qualification records, one per runtime identity.
- A helper that issues probe challenges, checks results and writes and reads records.
- The capability guards of `/spec-run` and `/deliver-spec`, and the rule text they cite.
- The scoping paragraph at `harness/codex/capabilities.md:21-23` and the test that pins it,
  `test_codex_positive_records_are_scoped_at_dispatch` (`scripts/check-lint-instructions.py:2758`).
  Its new meaning: a mismatch is `unknown` unless a stored or fresh qualification covers it.
- The new line `runtime-requalification: supported` in the Codex declaration, placed directly
  after `always-on-path:` and before the first `name:` line, so no record digest includes it.

## Out of Scope

- `concurrent-sub-agents`, `worktrees`, `hooks`, `delivery-host` and `sub-agent-effort`.
- Turning a declared `no`, `unknown` or absent record into an available capability.
- The Claude Code harness; its declaration and guards keep their behavior.
- Editing, committing or deploying `harness/codex/capabilities.md` automatically.
- Installing, updating or pinning Codex versions.
- Permissions, GitHub access and target checkout checks, which stay separate.

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| Orchestrator | Reads capability records, runs the probe through the session tools, calls the helper |
| Probe worker | Creates a marker, returns its commitment, then returns the marker; touches no project |
| Qualification helper | Issues challenges, runs the Git probe, validates results, writes and reads records |
| Owner | Reads or deletes records; decides what to do after a failed probe |

## Terminology

- **Declared record**: a capability record in the deployed always-on instructions.
- **Runtime identity**: harness name, client version, operating system name and version, and
  architecture of the current session, plus the version of the Git executable first on the
  session `PATH`.
- **Declared runtime**: the values read from a declared record's `runtime:` line under
  `## Contracts & Interfaces → Declared runtime`.
- **Runtime mismatch**: a declared record with `state: yes` whose declared runtime differs from
  the runtime identity or cannot be read. A record whose state is `no`, `unknown` or absent is
  not a mismatch.
- **Qualification**: a successful run of the probe for one runtime identity.
- **Qualification record**: the machine-local file that stores a qualification.
- **Commitment**: the SHA-256 of a marker that only the probe worker knows at that time.

## Requirements

- REQ-01: WHERE the deployed declaration contains the line `runtime-requalification: supported`, WHEN `/spec-run` or `/deliver-spec` checks a required capability, THE SYSTEM SHALL treat the capability as declared available if its declared record is `yes` and either that record or a valid qualification record matches the runtime identity.
- REQ-02: WHEN a required capability has a runtime mismatch, its session tool is present and permitted, and no valid qualification record matches, THE SYSTEM SHALL run the probe once in the current session without asking the owner.
- REQ-03: THE SYSTEM SHALL complete the capability decision, the probe included, before it edits a spec, creates delivery or task state, creates a branch or commit in a project, or writes a run-log record.
- REQ-04: THE SYSTEM SHALL take the client version from the session's `CODEX_VERSION` environment variable and SHALL NOT take it from a `codex` executable found on `PATH`.
- REQ-05: IF the runtime identity cannot be established, THEN THE SYSTEM SHALL apply the present check of the declared records alone, start no probe, and stop with reason `runtime-identity-unavailable` only when that check does not pass.
- REQ-06: WHEN the probe runs, THE SYSTEM SHALL verify `sub-agents` by receiving a well-formed commitment from one freshly dispatched worker that inherits no conversation.
- REQ-07: WHEN the probe worker's first turn has ended, THE SYSTEM SHALL verify `agent-messaging` by asking the same worker, in a second message, for its marker and comparing the SHA-256 of the answer with the earlier commitment.
- REQ-08: WHEN the probe runs, THE SYSTEM SHALL verify `git` by creating a commit and a branch in a new disposable repository outside every project and resolving that branch.
- REQ-09: WHEN every probed capability passes, THE SYSTEM SHALL publish one qualification record atomically and continue the invocation.
- REQ-10: IF a probe step fails, returns malformed data, or its worker gives no response within 5 minutes of a message, THEN THE SYSTEM SHALL write no qualification record and stop with the existing capability stop message extended by the failed capability and a reason code.
- REQ-11: THE SYSTEM SHALL NOT repeat a failed probe within the same invocation.
- REQ-12: IF a declared record is `no`, `unknown` or absent, or the session tool is absent or not permitted, THEN THE SYSTEM SHALL stop as it does today and SHALL NOT start a probe.
- REQ-13: IF a stored qualification record is malformed, is a symbolic link, belongs to another runtime identity, or names another probe version or another digest of the declared records, THEN THE SYSTEM SHALL ignore it.
- REQ-14: THE SYSTEM SHALL store no marker text, project path, account name, email address or conversation content in a qualification record.
- REQ-15: WHEN a decision uses a qualification record or a fresh probe, THE SYSTEM SHALL name the runtime identity and the evidence source, `declared`, `stored` or `probed`, in the final report of the invocation.
- REQ-16: WHEN `ORCHESTRAIL_RUNTIME_REQUALIFICATION` is `off`, THE SYSTEM SHALL neither read qualification records nor start a probe, and SHALL apply the present check of the declared records alone.
- REQ-17: WHEN `/deliver-spec` starts its `/spec-run` child on the same runtime identity, THE SYSTEM SHALL reuse the qualification obtained by the parent.
- REQ-18: WHILE `/spec-run` runs with `--dry-run`, THE SYSTEM SHALL read stored qualification records but, when a probe is required, SHALL report that, start no worker and write no record.
- REQ-19: IF the record store cannot be written, THEN THE SYSTEM SHALL stop with reason `store-unavailable` before it starts a probe worker.
- REQ-20: WHEN `begin` runs, THE SYSTEM SHALL remove challenges older than 24 hours.

## Data Model

New entity, **qualification record**, one JSON file per runtime identity in
`<state root>/orchestrail/runtime-qualifications/<key>.json`. The state root is
`XDG_STATE_HOME`, or `~/.local/state` when it is unset, as deployment already resolves it
(`scripts/deploy-skills.py:818`). `<key>` is the SHA-256 of the canonical JSON of `identity`.

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | integer | Format version, starting at 1 |
| `probe_version` | integer | Version of the probe procedure; a change invalidates older records |
| `identity` | object of strings | `harness`, `client_version`, `os_name`, `os_version`, `arch`, `git_version` |
| `declared_digest` | string | SHA-256 over the declared `sub-agents`, `agent-messaging` and `git` records, in that order, joined by one LF. A record runs from its `name:` line up to the next `name:` line or heading, without trailing blank lines, so it includes `Limitations:` |
| `capabilities` | object | The keys `sub-agents`, `agent-messaging` and `git`, all required, each with the value `passed`. A probe always covers all three |
| `verified_at` | string | UTC time stamped by the helper, RFC 3339 with seconds |

Lifecycle: created by a passed probe; replaced by a later passed probe of the same identity;
never edited. It has no time limit, because it is bound to the identity, probe version and
declared records. The owner may delete it at any time, which causes a new probe. There is no
migration: no such record exists today.

A **challenge** is a temporary directory, private to the user, that holds the identity, the
commitment and the Git probe result of one running probe. It lives at
`<state root>/orchestrail/runtime-qualifications/challenges/<id>/`, where `<id>` is 32
lowercase hexadecimal digits. It is removed when the probe ends; REQ-20 covers a session that
ended first.

## Contracts & Interfaces

New command, `python3 -I "$SOURCE_ROOT/scripts/runtime-qualification.py" <action>`, where
`SOURCE_ROOT` is the configured or independently verified source root that `/spec-run` uses for
its own helper (`workflows/spec-run.md:119-120`). Without one the helper is unavailable. It is
never resolved from the working directory. Every action prints one JSON object on standard output:

| Field | Present | Value |
|---|---|---|
| `outcome` | Always | The outcome listed below, or `rejected`, `invalid` or `unavailable` for exit codes 1, 2 and 3 |
| `reasons` | Always | List of reason codes, empty on success |
| `identity` | `status`, `begin`, `complete`, when it is established | The `identity` object of the data model |
| `capability` | `probe-required` and exit codes 1 and 3 | The capability to name in the stop message, or `null` when none can be computed |
| `source` | `outcome: qualified` | `declared`, `stored` or `probed` |
| `challenge` | `begin` | The challenge identifier |
| `record` | `complete` | Absolute path of the published record |

| Action | Input | Result on success |
|---|---|---|
| `status` | `--declaration <file>`; the environment variable `CODEX_VERSION` | `outcome: qualified`, `source: declared` or `stored`; or `outcome: probe-required`. An ineligible record exits 1 with `record-not-eligible` |
| `begin` | Same as `status` | `outcome: started`, `challenge` identifier; the Git probe has passed |
| `commit` | `--challenge <id> --commitment <hex>` | `outcome: committed` |
| `complete` | `--challenge <id>`, marker on standard input | `outcome: qualified`, `source: probed`, record path |
| `abort` | `--challenge <id> --reason <worker-dispatch-failed or worker-no-response>` | `outcome: aborted` with that reason; the challenge is removed |

| Exit code | Meaning |
|---|---|
| 0 | Completed, `probe-required` included |
| 1 | Rejected: a probe step failed or its data is invalid |
| 2 | Invalid invocation |
| 3 | Unavailable: disabled, or the store or identity cannot be read or written |

The declaration file is the harness's deployed always-on file. `git_version` is the third word of
`git --version`; the operating system values come from `sw_vers` and `uname -m` on macOS and
from `uname` elsewhere.

**Declared runtime.** The line is read as
`<surface> with codex-cli <version> on <os name> <os version> <arch>[, Git <version>]`. The
surface text is not compared, because session tools are checked separately. A part that the
line omits is not compared, so a record without `Git <version>` matches any Git version. Each
present part must be equal to the identity value. Text of any other shape is a runtime mismatch.

| Reason code | Capability named in the stop message |
|---|---|
| `worker-dispatch-failed`, `commitment-invalid` | `sub-agents` |
| `worker-no-response` | `sub-agents` before the commitment, `agent-messaging` after it |
| `commitment-missing`, `marker-mismatch` | `agent-messaging` |
| `git-probe-failed` | `git` |
| `record-not-eligible` | The first ineligible capability in guard order |
| `store-unavailable`, `challenge-unknown` | The first mismatched capability in guard order |
| `runtime-identity-unavailable`, `requalification-disabled` | `null`; the guard names the first capability that fails the present declared-record check |

The stop message of `/spec-run` keeps its text (`workflows/spec-run.md:93`) and appends
`requalification: <reason code>`. `/deliver-spec` has no literal message today, so it uses the
same format with its own name. A session that cannot run the helper behaves as today.

The probe worker receives only these instructions: create a marker with
`openssl rand -hex 16`, return the SHA-256 of its text without a trailing newline, keep the
marker, and return it when asked in a later message.

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Cost | A probe starts one worker with two turns; a matching record starts none | Contract check of the guard text and helper tests |
| Privacy | A record contains only the fields of the data model | Schema test that rejects any other field |
| Isolation | Records are readable and writable by the user only (mode `0600`, directory `0700`) | Helper test |
| Offline | The helper makes no network request | Helper test with network access disabled |
| Duration | Each of the two worker turns ends or is abandoned within 5 minutes | Instruction check of the guard text |

## Edge Cases & Failure Modes

| Case | Expected behavior | Requirement |
|---|---|---|
| Two client versions alternate on one machine | Each has its own record; neither invalidates the other | REQ-01, REQ-09 |
| `CODEX_VERSION` is unset or empty | The present declared-record check decides; if it does not pass, stop with `runtime-identity-unavailable` | REQ-04, REQ-05 |
| The worker never answers | The probe is aborted after 5 minutes with `worker-no-response` | REQ-10 |
| Only the operating system or Git version changed | The identity differs, so a new probe runs | REQ-02 |
| The worker returns its marker in the first turn | `commitment-invalid`; the text is not 64 lowercase hexadecimal digits | REQ-06, REQ-10 |
| A recreated worker answers the second message | Its marker does not match the commitment, so `agent-messaging` fails | REQ-07, REQ-10 |
| The session ends during a probe | No record exists; the next invocation starts a new probe, and the old challenge is removed after 24 hours | REQ-09, REQ-20 |
| Two sessions probe the same identity at once | Each publishes a complete file atomically; the last one remains | REQ-09 |
| The state directory cannot be written | `begin` stops with `store-unavailable` before a worker starts. If the store fails later, `complete` exits 3 with the same reason, writes no record, and the run stops | REQ-10, REQ-19 |
| A declared limitation changes in a later release | `declared_digest` differs, so the old record is ignored | REQ-13 |
| The client is updated while a session runs | Each guard run reads `CODEX_VERSION` again, so a resumed run is checked against the version it runs on | REQ-01, REQ-04 |

## Acceptance Criteria

- AC-01 (REQ-01): Given declared records that match the runtime identity, when `status` runs, then it returns `qualified` with source `declared` and no challenge is created.
- AC-02 (REQ-01, REQ-09): Given a completed probe for an identity, when `status` runs again for that identity, then it returns `qualified` with source `stored`.
- AC-03 (REQ-02, REQ-03): Given a runtime mismatch with eligible records, when the guards of `/spec-run` and `/deliver-spec` are read by the instruction checks, then each runs the probe without an owner question and places it before the first listed side effect.
- AC-04 (REQ-04): Given `CODEX_VERSION` with one version and a `codex` executable on `PATH` that reports another, when `status` runs, then the identity contains the version from the variable.
- AC-05 (REQ-05): Given `CODEX_VERSION` unset and, separately, empty, when `status` runs, then it exits 3 with `runtime-identity-unavailable`; and when the guard text is read by the instruction checks, then this result leads to the present declared-record check, which passes for a matching declaration and stops otherwise.
- AC-06 (REQ-06, REQ-07, REQ-08): Given a working Git, a commitment and its marker, when `begin`, `commit` and `complete` run in order, then the result is `qualified` with source `probed`.
- AC-07 (REQ-07, REQ-10): Given a marker that does not match the commitment, when `complete` runs, then it exits 1 with `marker-mismatch` and no record exists.
- AC-08 (REQ-06, REQ-10): Given a commitment that is not 64 lowercase hexadecimal digits, when `commit` runs, then it exits 1 with `commitment-invalid`.
- AC-09 (REQ-08): Given a Git executable that cannot commit, when `begin` runs, then it exits 1 with `git-probe-failed`, and no repository outside the challenge directory has changed.
- AC-10 (REQ-10, REQ-11): Given a failed probe, when the guard text is read by the instruction checks, then it stops with the capability, the reason code and no second probe.
- AC-11 (REQ-12): Given a declared record that is `no`, `unknown` or absent, when `status` and `begin` run, then each exits 1 with `record-not-eligible`.
- AC-12 (REQ-12): Given a session tool that is absent or not permitted, when the guard text is read by the instruction checks, then the existing stop precedes the probe.
- AC-13 (REQ-13): Given, in turn, a truncated record, a symbolic link, a record of another identity, another probe version and another declared digest, when `status` runs, then each case returns `probe-required`.
- AC-14 (REQ-14): Given a completed probe, when the record is read, then it contains only the fields of the data model and not the marker.
- AC-15 (REQ-15): Given a decision from each evidence source, when the report contract is read by the instruction checks, then it requires the runtime identity and the source.
- AC-16 (REQ-16): Given the variable set to `off` and a valid stored record, when `status` runs on a mismatch, then it exits 3 with `requalification-disabled`, and the guard text leads from this result to the present declared-record check.
- AC-17 (REQ-17): Given a record published by a parent delivery, when the child runs `status` on the same identity, then it returns source `stored` and starts no worker.
- AC-18 (REQ-02, REQ-09): Given a live Codex session whose version has no matching record, when `/deliver-spec` is started on a disposable project, then it passes the capability guard without an owner message; the observation is recorded under `docs/analysis/`.
- AC-19 (REQ-06, REQ-07, REQ-10): When the probe text is read by the instruction checks, then it requires a new worker that inherits no conversation, a second message to the same worker after its first turn, the 5-minute limit for each turn, and `abort` on dispatch failure or no response.
- AC-20 (REQ-10): Given each `abort` reason, when `abort` runs, then it exits 1 with that reason and the challenge and any record for it are absent.
- AC-21 (REQ-18): Given a dry run that needs a probe, when the guard text is read by the instruction checks, then it reports `probe-required` and forbids `begin`.
- AC-22 (REQ-19): Given a store that cannot be written, when `begin` runs, then it exits 3 with `store-unavailable` and issues no challenge.
- AC-23 (REQ-20): Given one challenge older than 24 hours and one newer, when `begin` runs, then only the older one is removed.
- AC-24 (REQ-01): Given declared lines with a matching version, without a Git part, with a different Git part, and with an unreadable shape, when `status` runs, then the first two match and the last two are runtime mismatches.
- AC-25 (REQ-01): Given a declaration without `runtime-requalification: supported`, when the guard text is read by the instruction checks, then the guard follows the present behavior and never calls the helper.

## Traceability

| Requirement | Acceptance |
|---|---|
| REQ-01 | AC-01, AC-02, AC-24, AC-25 |
| REQ-02 | AC-03, AC-18 |
| REQ-03 | AC-03 |
| REQ-04 | AC-04 |
| REQ-05 | AC-05 |
| REQ-06 | AC-06, AC-08, AC-19 |
| REQ-07 | AC-06, AC-07, AC-19 |
| REQ-08 | AC-06, AC-09 |
| REQ-09 | AC-02, AC-18 |
| REQ-10 | AC-07, AC-08, AC-10, AC-19, AC-20 |
| REQ-11 | AC-10 |
| REQ-12 | AC-11, AC-12 |
| REQ-13 | AC-13 |
| REQ-14 | AC-14 |
| REQ-15 | AC-15 |
| REQ-16 | AC-16 |
| REQ-17 | AC-17 |
| REQ-18 | AC-21 |
| REQ-19 | AC-22 |
| REQ-20 | AC-23 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| A new version passes the probe but breaks another behavior | A run fails later | Medium | The probe grants only the three capabilities; every later gate still applies |
| A Codex version or surface does not set `CODEX_VERSION` | No requalification there; the run passes or stops exactly as today | Medium | The present declared-record check remains the route; the reason code names the cause |
| The orchestrator reports a probe it did not perform | A false record | Low | The commitment is fixed before the second turn; deliberate forgery by the agent is outside the threat model, as for the registry and journals |
| Guard text grows past an instruction limit | The instruction check fails | Medium | Put the procedure in its own conditionally loaded rule |

## Assumptions

- A-01 | Where evidence for a new version is kept | Resolved: machine-local state, not the repository | Source: P1 forbids editing deployed copies, and one tracked record cannot hold several local versions | Reversible: yes
- A-02 | Whether a small version change can be trusted without a probe | Resolved: no, any identity change needs a probe | Source: ADR-0039 | Reversible: yes
- A-03 | Whether the owner confirms a probe | Resolved: no confirmation | Source: the owner's request for autonomous delivery | Reversible: yes
- A-04 | Whether Claude Code is covered | Resolved: excluded; the record keeps a `harness` field so it can be added | Source: the request names Codex; smallest reversible choice | Reversible: yes
- A-05 | Record lifetime | Resolved: no expiry, bound to identity, probe version and declared records | Source: best practice, smallest reversible choice | Reversible: yes
- A-06 | Retry after a failed probe | Resolved: none in the same invocation; a new invocation may probe again | Source: P5, declared stops | Reversible: yes
- A-07 | How shared guard text stays unchanged for Claude Code | Resolved: a declaration line that only the Codex adapter carries enables the path | Source: P3, additive contracts | Reversible: yes
- A-08 | Wait limit of 5 minutes and challenge cleanup after 24 hours | Resolved: chosen limits, not measurements | Source: best practice, smallest reversible choice | Reversible: yes
- A-09 | A full pass with an unwritable store | Resolved: stop before the probe, because a child run could not reuse the result | Source: REQ-17 | Reversible: yes

## Decisions

N/A — no human-resolved design choice beyond the request.

## Clarifications

N/A — autonomous drafting.

## Open Questions

- OQ-01 | non-blocker | Is `CODEX_VERSION` set on every Codex version and surface in use? It was confirmed for `0.179.0-alpha.5.1` only, and no public documentation was checked. Impact: where it is absent, REQ-05 applies and the run passes or stops on the declared records, as today. Check the installed versions during Discovery.

## Notes

- Implementation needs an ADR that extends ADR-0039: a scoped record can also be satisfied by a
  local qualification of the same mechanisms.
- `rules/contract-phases.md` says "Check without network probing" at line 79. The helper is
  offline; the ADR must state that dispatching the probe worker is a permitted exception to the
  order "before repository mode, Step 0, and any write, branch, commit, spawn or run-log
  record" at `workflows/spec-run.md:86-87`.
- Hint: `rules/contract-phases.md` is near its size limit, so a separate rule loaded only on a
  runtime mismatch is the likely shape.
- Rejected: accepting a version range, because it assumes behavior from a number.
- Rejected: probing on every run without a record, because it starts a worker each time.
- Rejected: updating the tracked declaration automatically, because it needs a merge and a
  deployment during a delivery and still holds one version.

## Readiness Checklist

| # | Result | Reason |
|---|---|---|
| 1 | PASS | The goal is one paragraph that states the outcome |
| 2 | PASS | Exclusions name capabilities, harness and automatic edits |
| 3 | PASS | Every requirement has a stable id and one behavior |
| 4 | PASS | The traceability table covers every REQ and AC |
| 5 | PASS | Criteria are invariant and carry no snapshot value |
| 6 | PASS | Targets are measurable |
| 7 | PASS | Record, challenge, command, fields and reason codes are defined |
| 8 | PASS | Failure, malformed, concurrent and interrupted cases are listed |
| 9 | PASS | Gaps are recorded as assumptions or as OQ-01 |
| 10 | PASS | No blocker question remains |
| 11 | PASS | Repository claims cite verified lines; local observations are labelled |
| 12 | PASS | Terms are defined and used consistently |
| 13 | PASS | One helper, two guards, one rule and one declaration change |
| 14 | PASS | Review: 3 rounds, score 96/100, critic: sub-agent, open: none |

Verdict: READY FOR DEVELOPMENT. Automated readiness is not owner sign-off. Confirm OQ-01
first: where `CODEX_VERSION` is missing, the feature has no effect.
