---
description: Classify quick-flow eligibility using the four unchanged conditions
load: on-demand
---

## The escalation gate

A task may be set to `flow: quick` **only if ALL four conditions hold**. This is a
checklist, not a judgement call — if any one condition fails, the task runs `flow: full`.
No exceptions.

1. **Small surface** — it touches **3 or fewer files, counting test files**. This is a count,
   not an estimate: a fourth file fails the condition and the task runs `full`. The strictness
   costs nothing, because a quick task that turns out to need a fourth file is *promoted* rather
   than failed — see `procedure-quick-flow → ## Mid-flight escalation (quick → full)`.
2. **No new invariant** — it introduces no new invariant (nothing that would become a new
   line under `### Invariants` / `domain.md` / `principles/*`).
3. **No behaviour change to an already-shipped pipeline** — see the definition below.
4. **No schema change** — it requires no DB schema change and no Alembic migration.
   (A migration cannot be undone by a single revert, so migrations are never quick.)

**What "behaviour change to an already-shipped pipeline" means (condition 3).**
A behaviour change is any change to a shipped pipeline's:
- inputs it accepts or rejects (validation, routing, symbol resolution),
- outputs it produces (verdicts, scores, response shape/fields, rendered values),
- data it persists or caches (cache blob contents, cache keys, DB writes),
- control flow (when/whether it calls a provider, ordering of effects), or
- any invariant it upholds.

Explicitly **not** a behaviour change (these stay quick-eligible): log-level or log-message
changes, comments/docstrings, added tests for existing behaviour, dependency-pin bumps with
no code change, and pure UI copy that does not alter what is submitted to the backend.

If the change is to code that has never shipped (still inside the task that created it),
condition 3 does not apply — it is about *already-shipped* pipelines.
