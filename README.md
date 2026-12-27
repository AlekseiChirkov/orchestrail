# Orchestrail

Orchestrail helps developers using Claude Code or Codex take a written specification
through Discovery, test-first implementation, validation and review. The AI workflow
keeps decisions and evidence in your project so you can resume interrupted work.

Versions below 1.0.0 are unstable and may change without compatibility guarantees.

## Get started

1. Put Bash 5.1+, Python 3.11+, Git, jq and a compatible flock on your PATH.
   Configure your coding assistant and follow the [clone instructions](docs/USAGE.md#4-initial-setup-new-machine--standalone-project).
2. From the Orchestrail checkout, preview installation. Check the destinations
   and resolve conflicts before applying changes to your global instructions and skills.

   ```bash
   export ORCHESTRAIL_HOME="$PWD"
   bash scripts/install.sh --dry-run
   bash scripts/install.sh
   ```

3. In a new or existing Git project, run the setup command below. It seeds the
   project knowledge base and registers the project. Leave out the optional profile
   for a technology-neutral project or append `--profile python-fastapi` for Python,
   FastAPI and infrastructure standards.

   ```bash
   bash "$ORCHESTRAIL_HOME/scripts/setup-new-project.sh"
   ```

4. Fill in the project commands in [section 5](docs/USAGE.md#5-adding-the-system-to-a-project).
   Open your coding assistant in the project with `ORCHESTRAIL_HOME` set.
   Save a specification in `.ai/specs/` with the desired behavior and acceptance criteria.
   Run `/discovery <path-to-spec>` with its path to plan the work. To preview the
   plan before creating task files, append `--dry-run`.

## Guides

- [Operating manual](docs/USAGE.md) covers updates, backups and removal.
- [Spec-run quickstart](docs/SPEC-RUN-QUICKSTART.md) covers end-to-end delivery.
  After the owner merges the changes, run `/finalization <task-directory>` separately.
- [Command reference](docs/reference/commands.md) lists workflow entry points.
- [Worked example](docs/examples/flat-task/README.md) shows the artifacts of a completed task.
- [Optional features](docs/OPTIONAL-FEATURES.md) and [harness matrix](docs/harness-matrix.md) explain prerequisites and limits.
- [Specifications index](.ai/specs/README.md) tracks planned improvements.
- [Contributing](docs/CONTRIBUTING.md) explains the checks and review process.

Maintainers use `scripts/sync.sh` to validate and update managed files under
`~/.claude` and `~/.codex` and refresh links in registered projects.
