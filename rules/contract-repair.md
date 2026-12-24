---
description: Repair contract — bounded local repair after NEEDS WORK, escalation and ledger
load: on-demand
---

# Sequential repair

Resolve the following sections through their named siblings. Load all five before running a repair. The Orchestrator alone saves records, journals changes, commits and advances the ledger. The helper only reads evidence and returns decisions. Use the commands, receipt formats and tracked recovery procedure in `scripts/README.md` under Sequential repair before any action.

## Repair loop

`contract-repair-loop → ## Repair loop` owns admission through release.
## Classification

`contract-repair-classification → ## Classification` owns the Validator draft.
## Repair attempt

`contract-repair-attempt → ## Repair attempt` owns bounded edits and resolution.
## Ledger

`contract-repair-ledger → ## Ledger` owns replay, permissions and refusal tables.
## Stop classes

`contract-repair-stop-classes → ## Stop classes` owns stop messages.

**Registry and policy resolution**

```text
Repair policies: bounded-local
Repair slots: local 1 | escalated 1
Repair classes: local-defect | test-missing | missing-context | test-basis | infrastructure | contract-divergence | hard-stop
Repair reproductions: frozen-test | failing-check | new-test | coverage | inspection
Repair outcomes: accepted | rejected | no-change | worker-lost | worker-blocked | provider-stopped | scope-exceeded | frozen-tests-changed | foreign-change | contract-changed | recheck-blocked | recheck-unrecorded
Repair terminals: accepted | exhausted | ineligible | escalation-unavailable | violation | contract-changed | stopped | resolved-outside
Repair blockers: contract-mismatch | not-reproduced | infrastructure | evidence-gap | red-not-established | repair-scope | test-basis | contract-question
Repair disable: ORCHESTRAIL_REPAIR_POLICY=off
Repair exit codes: 0 completed | 1 refused | 2 invalid-invocation | 3 unavailable | 4 disabled
```

Without explicit opt-in preserve the sequential NEEDS WORK stop. Before writing, reject any other policy value. With the flag, probe `version` once when resolving the task. For a missing or unsuccessful helper report "repair policy unavailable: <cause>" once. For any nonempty switch value except `on` report "repair policy disabled by ORCHESTRAIL_REPAIR_POLICY=<value>" once. Either makes repair inactive. With no outstanding evidence take the ordinary stop without drafting or recording anything.

Otherwise check an existing `${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/repair-policy.json` before writes using `check-policy --policy FILE --harness H`. Invalid configuration stops with `repair-policy-invalid`. Never create this optional file. Without it use `--no-policy` and local only. Pin its identity through outcome and resume. Absence of a matching escalation keeps escalation unauthorized. An inactive policy never discards unfinished work.

**Owner evidence**

Only record explicit owner decisions in the task's Assumptions section. Preserve each full line.

```text
- repair-reopen: <episode_id> — <reason> (source: user)
- repair-cancel: <attempt_id> — not dispatched (source: user)
- repair-resolved-outside: <episode_id> — <HEAD> — review #<seq> sha256:<hex> (source: user)
```

Reopening authorizes one later episode. Cancellation requires positive confirmation of non-dispatch without contradictory evidence. Never cancel a possibly live worker. Before outside resolution reconcile pending writers and any dispatched outcome or accepted finalization. Require the original branch, worktree and contract, clean current candidate, complete validation, reviewed plan row and a later independent published DONE review bound to that exact commit and file digest. Status fields alone cannot authorize continuation.
