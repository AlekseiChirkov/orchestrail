---
description: Report exact stops and preserve uncertain evidence.
load: on-demand
---

## Stop classes

Report the matching message and stop. Keep uncertain episodes open.

| Code | Message |
|---|---|
| `repair-policy-unknown` | "Unknown repair policy <value>. Use --repair-policy bounded-local or omit it." |
| `repair-policy-invalid` | "Repair policy file <path> is invalid: <errors>. Correct it, move it aside, or set ORCHESTRAIL_REPAIR_POLICY=off, and resume." |
| `repair-save-failed` | "Repair record <path> could not be saved (<result>). Inspect <task>/repairs/ and resume." |
| `repair-ledger-invalid` | "Repair ledger of <leaf> is invalid: <reasons>. Restore the section or records and resume." |
| `repair-dispatch-unknown` | "Repair attempt <attempt_id> may have been dispatched. Confirm with a repair-cancel line if it was not, and resume." |
| `repair-permission-unavailable` | "Repair action <action> is unavailable for <leaf> (<reason>). Preserve the checkpoint and resume when the action is authorized and supported." |
| `repair-worker-unknown` | "Worker for <attempt_id> may still write to <leaf>. Reconcile positive lifecycle evidence before resuming." |
| `repair-policy-changed` | "Policy identity differs from the open episode <episode_id>. Restore the recorded policy or its recorded absence to continue." |
| `repair-recovery-required` | "Leaf <leaf> has an unfinished repair checkpoint. Re-enable repair to reconcile it or use existing owner recovery." |
| `repair-continuation-unknown` | "Delivery of the RED continuation for <attempt_id> is uncertain. Reconcile that delivery before proceeding." |
| `repair-close-recovery-required` | "Canonical close effects for <attempt_id> cannot be established. Recover the bound original worker response to resume this repair route." |
| `repair-reopen-required` | "Leaf <leaf> already used episode <episode_id>. Record a repair-reopen decision to allow a new episode." |
| `repair-state` | "Repair helper <subcommand> refused for <leaf>: <exit code> <reasons>. The episode stays open; correct the cause named and resume." |

NEEDS WORK at termination retains the ordinary stop and adds the repair report and terminal.
