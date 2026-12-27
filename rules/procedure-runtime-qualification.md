---
description: Verify scoped Codex runtime evidence before orchestration or delivery.
load: on-demand
---

## Guard

Check sub-agents, agent-messaging, git in order. For any absent or non-yes
record, unmet non-runtime limitation, missing tool or permission, apply the
spec-run capability stop immediately (substitute deliver-spec when applicable).
Keep checkout and host checks separate.

Use `python3 -I "$SOURCE_ROOT/scripts/runtime-qualification.py"` from configured
or independently verified source only, never CWD. Run `status --declaration`
with the deployed always-on file every invocation, including resumes and
delivery children (reuse stored evidence). For missing helper,
`runtime-identity-unavailable` or `requalification-disabled`, use the ordinary
declared-record check alone. Continue if matched, otherwise stop on its first
failure. On qualification include runtime identity and source (declared, stored
or probed) in the final report.

## Probe

On probe-required, save the capability from `status` as the first mismatch.
Then, without asking, run `begin` with the same declaration.
Exception for dry runs: report probe-required only, never begin, no worker
or writes. Only local probe state, disposable Git and this worker may precede
guard success. Use the returned `--challenge` throughout.

1. Dispatch one new worker inheriting no conversation (`fork_turns: none`).
   Send only “Create a marker with `openssl rand -hex 16`. Return only its
   SHA-256 over ASCII text without trailing newline. Keep the marker and
   return it when asked later.”
2. Only after its first turn ends pass the exact response as a single option
   value with `commit --commitment="$reply"`, even if it starts with a dash.
   On success send a second message to the same worker asking for
   the marker. Pass its response on stdin to `complete`.
3. Limit waiting to 5 minutes per turn. On dispatch failure or timeout
   `abort --reason` with `worker-dispatch-failed` or `worker-no-response` respectively.

On any failure **stop** with the capability message above for the returned
capability. If null, use the saved capability for `challenge-unknown` or
`store-unavailable`. Append `requalification: <reason code>`
when supplied. Allow no retry this invocation.
