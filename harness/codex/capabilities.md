# Codex logging capabilities

hooks: no

This release installs no native Codex logging adapter. This declaration describes
the shipped implementation and does not assert a permanent platform limitation.
Installation and native checkpoint coverage are unavailable here. Every workflow
step retains prompt logging with `note: approximate`; run start and run end remain
prompt driven. Unknown capabilities are unavailable. Mechanism support, installation
status and accepted checkpoint coverage must be assessed separately.

git-rails: none (textual rules only)

This release installs no command-level git enforcement for Codex. Git safety rails
apply as textual rules only.

## Capability records

always-on-path: $HOME/.codex/AGENTS.md
runtime-requalification: supported

For each scoped positive record, require the current session to match its
runtime and limitations. Treat a mismatch or unverified scope as `unknown`
unless a stored or fresh qualification covers the runtime mismatch under
`procedure-runtime-qualification`. Keep all other limitations.
At dispatch, still check session tool availability and permission.

name: sub-agents
state: yes
runtime: Codex Work with codex-cli 0.179.0 on macOS 26.3.2 arm64
verified: 2026-12-23
evidence: harness/codex/capabilities.md#reproduction

Limitations: Scoped to this runtime and a session with fresh worker dispatch (`fork_turns: none`). Confirm the session exposes and permits that operation.

name: concurrent-sub-agents
state: unknown

Limitations: Multiple simultaneous workers lack versioned verification.

name: agent-messaging
state: yes
runtime: Codex Work with codex-cli 0.179.0 on macOS 26.3.2 arm64
verified: 2026-12-23
evidence: harness/codex/capabilities.md#reproduction

Limitations: Scoped to this runtime and a session with follow-up delivery to the same worker. Confirm the session exposes and permits that operation.

name: hooks
state: no
runtime: Codex CLI 0.170.0
verified: 2026-11-25
evidence: tests/hook-install.sh

Limitations: The shipped adapter uses prompt logging. Assess installation and checkpoint coverage separately.

name: worktrees
state: unknown

Limitations: Isolated Git worktrees for workers lack versioned verification.

name: git
state: yes
runtime: Codex Work with codex-cli 0.179.0 on macOS 26.3.2 arm64, Git 2.56.1
verified: 2026-12-23
evidence: harness/codex/capabilities.md#reproduction

Limitations: Scoped to local command execution using this runtime. The probe verifies a commit and a branch in a disposable repository. Check write permissions for the target checkout and GitHub access separately.

name: delivery-host
state: unknown

Limitations: No protected delivery host path has been verified for Codex.

### sub-agent-effort

name: sub-agent-effort
state: unknown

Limitations: Spawn support is unverified. A resolved setting cannot establish actual effort.

sub-agent-effort values: none
sub-agent-effort order: unknown
sub-agent-effort default: unknown
sub-agent-effort parameter: unknown

## Reproduction

On the recorded runtime, check `codex --version`, `sw_vers -productVersion`,
`uname -m`, and `git --version` in the session. The Git probe used the Pixi
Git executable selected on the session PATH.

1. Spawn one worker with `fork_turns: none`. Instruct it to create a private
   marker with `openssl rand -hex 16` and return only the SHA-256 of its ASCII
   text without a trailing newline. Keep the plaintext in the worker context.
2. After the first turn ends, use `followup_task` on the same worker. Ask for
   the original plaintext from its prior turn. Hash the returned text with
   `printf '%s' "$marker" | shasum -a 256` and compare it with the commitment.
   On 2026-12-23, `4e8cbad50c9174046a6d5d2a0d5f4c38` matched the commitment
   `6f7ec651e3975b10d3b29d9fcf89c92c0dca83caa02692206f6935d1205ad1ea`.
3. In a disposable directory, run the local Git probe:

   ```bash
   probe=$(mktemp -d)
   cd "$probe" || exit 1
   git init --initial-branch=probe-base
   git -c user.name='Capability Probe' -c user.email='probe@example.invalid' \
     commit --allow-empty -m 'test: record disposable capability probe'
   git branch probe-worker
   git show-ref --verify refs/heads/probe-worker
   ```

   On 2026-12-23, Git 2.56.1 created the commit and `probe-worker` resolved to
   `68fec655c922af5e93808a5f9b7e0e3a25406d0a`. The commit ID varies across runs.
