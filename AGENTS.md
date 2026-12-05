# Orchestrail project instructions

Orchestrail is the source repository for the workflows, contracts, harness adapters, and helper scripts used by Claude Code and Codex.

Follow the repository-specific instructions in [CLAUDE.md](CLAUDE.md) and the context-loading order in [.ai/README.md](.ai/README.md). Use [.ai/context/runbook.md](.ai/context/runbook.md) for the project commands. Edit workflow sources in this repository and deploy with `bash scripts/sync.sh`.

## Commands

test: bash scripts/validate-contracts.sh
build: bash scripts/sync.sh
