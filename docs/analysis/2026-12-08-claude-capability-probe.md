# Claude Code capability probe — 2026-12-08

Evidence for the Claude harness capability records `sub-agents`,
`concurrent-sub-agents`, `agent-messaging`, `worktrees` and `git` in
`harness/claude/capabilities.md`. The scope rule is ADR-0039: a positive record
applies only where its runtime can be established in the current session; tool
exposure and permission remain separate dispatch checks.

## Runtime

| Item | Value |
|---|---|
| `claude --version` | 2.1.339 (Claude Code) |
| `sw_vers -productVersion` | 26.3.2 |
| `uname -m` | arm64 |
| `git --version` | git version 2.56.1 (Pixi Git first on the session `PATH`) |
| Session tools | Agent (background workers, optional `isolation: worktree`), SendMessage (deferred; loaded with ToolSearch), Bash |

## Procedure and observations

1. **`sub-agents`, `concurrent-sub-agents`, `worktrees`.** In one message, two
   background Agent workers were started, the second with `isolation: worktree`.
   Each was asked to remember a distinct token and report `pwd -P`; the isolated
   worker also reported `git rev-parse --show-toplevel`, the current branch,
   `HEAD` and `git worktree list`. Both ran at the same time and returned their
   tokens. The isolated worker's top level was
   `<repository>/.claude/worktrees/agent-<id>` on branch `worktree-agent-<id>`,
   at the parent `HEAD` `3bb8660532648ec35b353c17b81c7ee19d21ff42`, listed by
   `git worktree list` as `locked`. The other worker ran in the repository root.
2. **`agent-messaging`.** After the non-isolated worker finished, SendMessage
   asked it, without running a command, for its token and the date line from its
   first turn. The resumed worker returned both unchanged (`SA-4402`,
   `2026-12-08T14:27:17Z`), so it retained its earlier context.
3. **`git`.** A local probe ran as separate plain commands, because the
   installed git-rails hook denies compound shell forms:

   ```bash
   git init -q --initial-branch=probe-base <probe>
   git -C <probe> -c user.name=Probe -c user.email=probe@example.invalid \
     commit -q --allow-empty -m "test: record disposable capability probe"
   git -C <probe> branch probe-worker
   git -C <probe> show-ref --verify refs/heads/probe-worker
   ```

   Git 2.56.1 created the commit and `probe-worker` resolved to
   `c03c1b4ee0f3efc493f7695ad7a909700917d729`. The commit ID varies across runs.

## Limits

- The probe grants no authority over a target checkout or GitHub; publication
  and finalization keep their own checks.
- The worktree is created from the parent's current `HEAD`; choosing a stack
  base and integrating the result remain orchestrator duties.
- Concurrent workers share the filesystem unless isolated; the orchestrator
  keeps single-writer ownership of shared files.
- `delivery-host` stays `unknown`: no protected delivery host path was probed.
