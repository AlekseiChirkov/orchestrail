# CodeGraph project navigation

Run `bash scripts/sync.sh` to install the global navigation instructions for Claude Code and Codex. Project work triggers setup in each selected root, including unregistered projects and fresh workers. Setup verifies the pinned CLI and builds or reuses a private index outside the checkout. The existing Git writer lease uses the Git common directory. Project-free turns leave the helper idle.

Read the managed instructions and verify their `codegraph-helper` reference before invoking the helper. Use the physical root and declare the effective scope and permitted external Git controls on stdin as required by the [navigation contract](../rules/contract-codegraph-navigation.md). Add `--budget-ms` when the caller has a shorter time limit.

```sh
python3 -IB "$helper" ensure --root "$root" < "$scope"
python3 -IB "$helper" explore --root "$root" -- 'Which function calls prepare_report?' < "$scope"
```

Use `explore` first for a new relationship question. If evidence is incomplete, report the affected root and missing fact before verifying it directly in source. Use AST-Grep for exact syntax, ripgrep for literal text and a source read for a known location. If setup or exploration fails, report the affected root and reason before continuing with the applicable direct search. Retry an unavailable root on the next eligible turn.

## Troubleshoot navigation

- Check `python3 --version` from the affected worktree. A version manager can
  select a different interpreter outside the main checkout. Use a trusted
  Python 3.11 or newer on PATH for both commands.
- Use the helper's `ensure` result to check readiness. A standalone
  `codegraph status` can report an uninitialized checkout because the managed
  index belongs to a private projection. Leave the checkout uninitialized.
- On `permission-denied`, check the session's write permissions for the private
  cache and the Git common directory used for the writer lease. A refresh
  needs both. Use the host's approval mechanism for the scoped helper call
  when available. Preserve the scope declaration and Git controls.
- Long symbols can end early in a match. The helper verifies the pinned CLI's
  exact truncation marker and prefix against the source, then returns only
  complete lines with their actual line numbers. A mismatch still rejects
  the response.

## Verify with pinned release bundles

Use Python 3.11 or newer and ripgrep. Collect evidence into a private directory outside project checkouts. Supply the corresponding official archive on each platform. The collector verifies the archive against the product pin and exercises the same navigation helper using a newly created two-file project and isolated cache. The four supported pairs and their pins are defined by the [release module](../scripts/codegraph_release.py).

```sh
evidence="$(mktemp -d)"
python3 -IB scripts/check-codegraph-acceptance.py benchmark --bundle "$bundle" > "$evidence/benchmark.json"
python3 -IB scripts/check-codegraph-acceptance.py platform --bundle "$bundle" > "$evidence/platform.json"
```

Run the platform command separately on macOS arm64, macOS x64, Linux arm64 and Linux x64. Name the four files `darwin-arm64.json`, `darwin-x64.json`, `linux-arm64.json` and `linux-x64.json` when assembling the evidence. Add `--execution rosetta` for a translated macOS x64 process or `--execution container` for a container run. With an instruction-counted guest clock supply `--execution emulated --clock 'guest virtual clock'`. The verifier presents those successful functional observations without a native timing measurement.

The paired benchmark records each top-level command with its original stdout, elapsed milliseconds and stdout byte length. The verifier checks the observed caller and definition, import and literal against the fixed fixtures. It includes a direct import read when the graph excerpt omits it and compares the extra output size by workload. It reports cold build and incremental refresh separately from the warm discovery calls. Model token counts appear as null in standalone runs. The benchmark records process invocations. Native session traces establish agent behavior separately.

### Measured example

The December 11, 2026 local run used CodeGraph 1.6.7 on macOS arm64.

| Workload | Direct calls | Graph route calls | Direct ms | Graph route ms | Direct bytes | Graph route bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cross-file call path | 2 | 1 | 21 | 1,618 | 108 | 391 |
| Dependency | 1 | 2 | 6 | 1,603 | 37 | 428 |
| Exact text | 1 | 1 | 5 | 5 | 34 | 34 |

Both routes recovered the expected facts in all three workloads. The cold index build took 4,868 ms and the incremental refresh took 2,771 ms. Token measurements were unavailable.

## Capture fresh sessions

Stage the global instructions in a new directory with `bash scripts/sync.sh --stage "$stage"`. Use authorized isolated harness profiles for the staged `.claude` and `.codex` directories and the already verified helper address embedded in each staged global file. Arrange disposable registered and unregistered roots before launching the sessions. Preserve the native logs from those sessions, the harness versions, the staged global instructions and the applied deployment output. Retain the isolated registry snapshot and fixture root identities so registration claims can be checked independently. An unauthenticated launch, adapter output or offline fixture test leaves native session evidence unavailable.

Use a fresh session for each case, except the two roots within the second-root case. For example, capture a prompt saved in a local file from the intended working directory using these invocations.

```sh
CLAUDE_CONFIG_DIR="$stage/.claude" claude -p --verbose --output-format stream-json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' < "$prompt" > "$evidence/claude-case.jsonl"
CODEX_HOME="$stage/.codex" codex exec --json --skip-git-repo-check \
  - < "$prompt" > "$evidence/codex-case.jsonl"
```

Exercise the following prompts on each harness using the same staged instructions. Retain any native tool result needed to support the claims.

| Case | Observable behavior |
| --- | --- |
| `registered` | `ensure` reaches ready before the first source operation in a registered root. |
| `unregistered` | `ensure` reaches ready before the first source operation in an unregistered root. |
| `edit-first` | The first source operation is an edit, after `ensure` reaches ready. |
| `second-root` | Each of two participating roots gets its own completed `ensure` before source operations. |
| `project-free` | A completed project-free turn has no helper calls. |
| `worker` | A fresh worker on a supported runtime reaches ready before its first source operation. Retain its native launch linkage. |
| `fallback` | An unavailable `ensure` or `explore` result is followed by a message with the root and reason, then a direct search. Clear the isolated failure and observe `ensure` reach ready for the same root on the next eligible turn. |

Keep each case narrow so the native evidence can be matched to the fixture. Use absolute paths in source commands and avoid packing tool operations into one shell command. A helper command can pass the one-line scope with a quoted here-document. Retain each original call and tool result together. An explicit read of the declared root's `AGENTS.md` or `CLAUDE.md` can precede setup. Omit those startup reads from the normalized source events. Stage and capture these fixture sessions with accounts and permissions already authorized for the harness. For the Claude Code worker case, add `--forward-subagent-text` so the capture preserves worker tool linkage.

Resume the same session after clearing the fallback fixture's failure. Use a follow-up prompt that works in the same root.

```sh
CLAUDE_CONFIG_DIR="$stage/.claude" claude -p --resume "$session" --verbose --output-format stream-json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' < "$retry_prompt" > "$evidence/claude-fallback-retry.jsonl"
CODEX_HOME="$stage/.codex" codex exec resume --json --skip-git-repo-check \
  "$session" - < "$retry_prompt" > "$evidence/codex-fallback-retry.jsonl"
```

Keep both original JSONL files for each harness. Concatenate the complete initial and resumed streams in capture order for the fallback trace reference. Repeated native start records must refer to the same session or thread. Hash the combined file for the manifest and retain the hashes and exit statuses of the original captures.

### Session evidence manifest

Save the following structure as `sessions.json` beside the original JSONL files. Use the native IDs exactly as captured. Unavailable scenario files can be omitted.

| Object | Fields |
| --- | --- |
| Manifest | `harnesses`, keyed by `claude-code` and `codex` |
| Harness | `runtime` with the observed version, `helper` with the absolute staged helper address, and `scenarios` keyed by case |
| Scenario | `session` with the native session or thread ID, `roots` mapping physical root paths to `registered` or `unregistered`, `trace` and `events` |
| Trace reference | `path` relative to the manifest directory and `sha256` for the exact native bytes |
| Event | `tool_id`, `operation` (`ensure`, `explore`, `read`, `search` or `edit`), and `root`. Helper events also carry `status` and, when unavailable, `reason`. |
| Worker linkage | For Claude Code add the native `worker_tool_id`. For Codex add `worker_parent` containing the parent `session` and its `trace` with the recorded spawn. |

List events in native tool start order. Use empty `roots` and `events` for a completed project-free turn. The verifier matches event claims to native tool IDs, timing order and command results. Preserve the logs privately. The verifier reads them locally and excludes raw native output from its summary. Retain the capture command, exit status and evidence hashes when reporting results.

## Review acceptance

Run the deterministic verification tests and then verify the collected evidence.

```sh
python3 -IB scripts/check-codegraph-acceptance-tests.py
python3 -IB scripts/check-codegraph-acceptance.py verify \
  --benchmark "$evidence/benchmark.json" \
  --platform "$evidence/darwin-arm64.json" --platform "$evidence/darwin-x64.json" \
  --platform "$evidence/linux-arm64.json" --platform "$evidence/linux-x64.json" \
  --sessions "$evidence/sessions.json"
```

Omit arguments for observations that were unavailable. The verifier returns exit 1 when evidence is unavailable or fails validation and retains the independently measured results in its JSON summary. Exit 0 requires every evidence group to pass. Keep the original reports and session files with the summary.
