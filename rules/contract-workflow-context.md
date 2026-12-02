---
description: Resolve bootstrap sources with current, verified context.
load: on-demand
---

## Rule references

Rule names resolve per `contract-phases → ## Rule references`.

`scripts/sync.sh` installs every `rules/*.md` file with the `rule-` prefix on Claude Code
and Codex. Engineering principles use `principle-<name>`. The `ref-<name>` namespace is
reserved for documents under the rule reference directory (`rules/reference/*`).

A skill is model-invoked, not always-on. The `load: always` declaration identifies policies that
apply throughout a session. The essentials stay duplicated in `harness/claude/always-on.md` (→ `~/.claude/CLAUDE.md`)
and `harness/codex/always-on.md` (→ `~/.codex/AGENTS.md`), which those agents read on
every session. The `rule-*` skills carry the full contracts those summaries point at.

Rules define the exact load order, what to extract, and phase-specific behaviors.
**Standalone invocation rule:** when a child workflow runs without its parent orchestrator (e.g., `/atomic-validation-check` without `/atomic-validation`), it must run the full bootstrap as if no parent loaded context. Never assume context was pre-loaded. Within one parent invocation, reuse available,
unchanged context for the same resolved project; load missing sources and recheck changed
ones. A fresh worker bootstraps independently. This is source reuse, not permission to
replace required content with an unverified receipt.

## Context Pack

**Optional optimisation.** `/context-pack` assembles six stable sources —
`principles/architecture.md`, `principles/coding.md`, `principles/domain.md`,
`memory/architecture.md`, `adr/index.md`, and `context/runbook.md` — into one verified
`.ai/context-pack.md`. A step may read the pack **instead of** those sources only after
`check` confirmed the pack fresh in the same session. Stale, absent, or unverified → read
the sources directly. Always read `memory/state.md` directly; it changes with every task.
Conditional loads (`integrations.md`, `environment.md`), full ADR bodies, and `progress.md`
are always read from source. The pack is a cache, never a source of truth; only
`/context-pack` writes it.

Supplied role packets: `contract-context → ## Packet consumption` applies.

**Umbrella-first rule:** in multi-repo projects, check if `../.ai/` exists. If yes, load umbrella before local `.ai/` — local overrides umbrella.

---
