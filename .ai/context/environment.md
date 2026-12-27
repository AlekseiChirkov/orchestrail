# environment.md — environments, paths, and configuration

## Purpose
Where the workflow system runs and what it assumes about the host. Read before any
change to `scripts/sync.sh`, `scripts/setup-*.sh`, `scripts/log-step.sh`, or to a path mentioned in a rule.

## Model harnesses

The source declares Claude Code and Codex in `harness/<name>/`. Each
`harness/<name>/deploy.env` declares the global `skills_dir` and `always_on_path`, and
may declare a relative `project_skills_link_dir`. The same directory holds
`always-on-header.md`, `capabilities.md` and the generated `always-on.md`, plus any optional `hooks.json`,
`permissions.json` or `reserved-names.txt`. Project setup initializes consumer
repositories and creates declared skill links.

### Claude Code (primary)
- Workflows → `~/.claude/skills/<name>/SKILL.md`
- Rules → `~/.claude/skills/rule-<name>/SKILL.md`; principles → `principle-<name>`
- The Claude adapter assembles `~/.claude/CLAUDE.md` from its always-on source,
  capability declaration and hook installation result. Sync checks ownership before replacing it.
- Per project: `CLAUDE.md` (pointer or two-level protocol), `.claude/skills/<name>` symlinks
  to the global skills (workaround: a project-local `.claude/skills/` hides global skills)
- Workflows invoke skills when needed. Capability records and current tooling govern
  whether a run can use sub-agents and messaging.
- Protected delivery requires an owner-authenticated Claude host with an isolated
  SDK client, a credential outside the agent sandbox and a private repository
  whose effective writer access can be verified for the operation. Installing the
  Markdown workflow alone does not provide those capabilities.

### OpenAI Codex
- Same three skill layouts under `~/.codex/skills/`
- The Codex adapter assembles `~/.codex/AGENTS.md` from its always-on source and
  capability declaration and unavailable native-hook result. Sync checks ownership before replacing it.
- Project setup seeds `AGENTS.md` from `templates/AGENTS.md` and preserves existing files.
- Check worker and messaging support in the current session.

### Deployment records
- Set `<config>` to the non-empty `XDG_CONFIG_HOME` value or use `$HOME/.config`.
- `<config>/orchestrail/install-manifest.json` records installed files, directory
  identities, original backups and delegated hook claims. The installer migrates
  previous `deploy/<harness>.json` records after verifying every adapter.
- `install.lock` and `deploy.lock` serialize installation. `install-journal.json`
  records unfinished work beside the manifest.
- `${XDG_STATE_HOME:-$HOME/.local/state}/orchestrail/` holds `install-backups/`,
  `adopted-backups/`, `profile-transactions/` and `profile-backups/`. Keep them private.
- The optional project record `.ai/profile` tracks the selected standards and managed
  regions in project instructions. Only explicit setup updates this record.
- `scripts/report-legacy-artifacts.sh` reports retired paths for owner review.
- Navigation instructions in both harnesses record a verified absolute helper
  address in the selected physical source checkout. Keep that checkout
  available while using the deployed instructions.
- CodeGraph releases and indexes use `${XDG_CACHE_HOME:-$HOME/.cache}/orchestrail/codegraph`.
  Sync verifies helper sources and writes instructions. The session starts
  provider setup when eligible project work begins.

### Consumer projects
- Seeded by `scripts/setup-new-project.sh`: `CLAUDE.md`, `AGENTS.md`, `.ai/` including
  `.ai/roadmap.md` (from
  `templates/.ai/`, never overwrites), `.gitignore` entries (`.ai/`, `.claude/skills/`,
  `.env`, `*.pyc`, `__pycache__/`, and the state tool's `.state-tool.lock` and
  `.state.md.*.tmp`); the script skips the `.ai/` entry where `git ls-files .ai` lists a tracked file.
- Setup registers physical project roots in
  `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/projects`. Sync reads that registry to
  refresh existing declared link directories in eligible projects. The registry can
  also protect global skills while a registered consumer is active.

## Configuration

The user catalog lives at `$XDG_CONFIG_HOME/orchestrail/model-catalog.md` or `~/.config/orchestrail/model-catalog.md`. Real sync seeds an absent file from `docs/model-catalog-seed.md` offline. Staging skips this step.

| Variable / path | Used by | Default | Notes |
|---|---|---|---|
| `ORCHESTRAIL_HOME` | `scripts/sync.sh`, `scripts/setup-*.sh` | the repository root (parent of `scripts/`) | Empty values use the default; `scripts/sync.sh --from <dir>` and `--from=<dir>` override it; relative paths resolve from the caller directory |
| `ORCHESTRAIL_LOG_ROOT` | `scripts/log-step.sh`, `/retro` | `<repo>/logs` | store is gitignored |
| `ORCHESTRAIL_CONTEXT_PACKETS` | `scripts/context-pack.sh`, packet-aware workflows | Enabled when unset and available | Set `off` to disable the helper (exit 4) and use the full workflow bootstrap. Packet retention is manual. |
| `ORCHESTRAIL_HOME` helper resolution | `rules/contract-run-log.md`, orchestrator workflows, artifact checks | unset: skip optional logging | Configure one shared checkout; required artifact checks need a configured source |
| `$HOME/.claude`, `$HOME/.codex` | `scripts/sync.sh`, `scripts/setup-new-project.sh` | — | declared harness locations |
| `.ai/context/runbook.md → ## Commands` (per consumer project) | `atomic-execution-implement`, `atomic-execution-tests`, `bugfix` | — | `test:` required for TDD |

Local configuration belongs under `~/.config/orchestrail/`. Keep machine settings
outside the checkout; configure `ORCHESTRAIL_HOME` with the checkout location and
`ORCHESTRAIL_LOG_ROOT` when selecting a different shared log store. These variables
are read from the environment; scripts do not automatically source configuration files.
Setup helpers normalize the selected source before invoking children. A missing
source directory fails before project initialization. `scripts/log-step.sh path` only prints
the selected path and never creates the store; an empty log override uses `<root>/logs`.

## Host
- Linux and macOS 26 or later use Bash 5.1+, Python 3.11+, Git, `jq` and `flock`.
  Bash 5.1 or newer is required because the contract validator's acceptance
  scheduler uses `wait -n -p`. On macOS put these five tools on PATH ahead of the
  system tools; the harness process PATH must contain them too, because hooks run
  with it. GNU coreutils are not required: a static portability check in the
  validator (`scripts/portability-scan.py`) rejects GNU-only forms in shipped shell
  code. No manual `TMPDIR` export is required: the validator and `scripts/sync.sh`
  export the physical path from `scripts/physical-tmpdir.sh` and refuse an unusable
  directory. Verified host for the validator, `scripts/sync.sh` and
  `scripts/setup-new-project.sh`: macOS 26.3 (Darwin 25.3). `scripts/run-tests.sh`
  requires Linux; on other hosts it exits 3 with `ERROR: Linux is required`.
  See [initial setup](../../docs/USAGE.md#4-initial-setup-new-machine--standalone-project).
  `gh` is required for authoritative finalization PR reads and authorized PR
  publication. `shellcheck` is optional.
- Finalization requires atomic no-overwrite rename on the shared source and
  archive filesystem. On macOS, use APFS for telemetry publication and
  owner-controlled destination directories without extended ACLs.
- Development host: the maintainer's workstation.
- Local Git history exists. Publication authority is task-specific. On 2026-11-18
  the owner authorized merging the validated finalization stack and its pinned
  multi-repository dependency into main, followed by ordinary origin/main publication.
  This does not authorize live consumer installation or unrelated work integration.
- The optional context helper requires Bash and Python 3.11+ with the standard library.
  Role packets also require Git. Their store is `<git-common-dir>/orchestrail-context/packets/`,
  shared by worktrees. Missing dependencies preserve the workflow bootstrap fallback.
- Isolated verification uses `PATH=/usr/bin:/bin` and `/usr/bin/python3` on this host.
  Do not select an uninstalled mise version to run checks.

## Scrub note (2026-09-17)

Mutable repository content uses neutral placeholders and configured helper paths.
The public-hygiene validator scans tracked files with maintainer-local patterns; only the
source specification is exempt. Local logs, machine settings, and Git internals are
outside the manual sweep. The local checkout location remains private.

## Isolated provider generation

`scripts/sync.sh --from <source-tree> --stage <directory>` runs mandatory preflight
and generates the declared Claude Code and Codex outputs in the selected empty
directory. Staging preserves live hook settings and consumer projects. The exported
files are review artifacts. The source checkout remains the implementation authority.
