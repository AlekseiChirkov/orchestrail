---
description: Reconcile bounded attempts and release only verified close results.
load: on-demand
---

## Ledger

Only the Orchestrator appends exact helper lines to `## Repair Episodes` after successful write-once record saves. Preserve prior lines and orphans. Never edit prior decisions. Follow the tracked write protocol in `scripts/README.md` for each delta.

Invoke `next-action` with current live permissions, capabilities and candidate before each gated action or recovery. Use only its authorized action. Denial, uncertainty or stale evidence permits no call or Git change. No inline replacement. Prioritize provider limits, Class B and Git rails. For ambiguous dispatch retain the reservation. Confirm worker identity and termination before recheck. Preserve dirty leftovers.

### Resume table
| Next action | Action |
|---|---|
| `none` | Continue the ordinary flow |
| `open` | Step 2 |
| `classify` | Step 3 |
| `reserve-local`, `reserve-escalated` | Step 4 when the classification has `missing-context` findings, else step 5 |
| `cancel` | `cancel --reason owner-confirmed-undispatched`; append; continue with the new `status` |
| `dispatched-pending` | Confirmed live → wait for the monitor trigger; confirmed ended with no final report → `outcome --worker lost`; unknown → stop with repair-worker-unknown |
| `red-checkpoint` | For a matching live worker positively attributable to this attempt and waiting at RED, verify the exact committed tests, keep the saved checkpoint, save a missing continuation intent and apply its delivery gate. A sent receipt only waits. If confirmed ended, use the existing ended-worker outcome path, including a fresh review of any qualifying commit. Unknown ownership stops; no recheck while a worker can still write. |
| `recheck` | Step 12, after worker and receipt reconciliation |
| `finalize` | Step 13 finalization, after worker and receipt reconciliation |
| `outcome` | `outcome --review <newest record>` when the newer verification entry names a record, else `outcome` without `--review` (a `none` entry); worker defaults to reported; step 13 |
| `close` | `close --episode E`; append; `accepted` → `finalize` under phase receipts; `resolved-outside` → continue only after its canonical outside close evidence; otherwise stop and report |
| `stop` | On `dispatch-unknown`, apply the harness’s positive launch reconciliation before giving the Stop classes stop. Other reasons use Stop classes. |

### Reserve-refusal table
| Reason | Action |
|---|---|
| `escalation-unauthorized`, `escalation-identical`, `model-unresolved`, `effort-not-applied` | `close --terminal escalation-unavailable --detail <reason>`; append; stop |
| `tree-changed` | `close --terminal stopped --detail tree-changed`; append; stop |
| `context-answer-missing` | Repeat step 4 once, replacing the context file; a second refusal → stop with the episode open (`repair-state`) |
| `policy-changed` | Stop with the `repair-policy-changed` message; leave the episode open |
| `policy-invalid` | Stop with the `repair-policy-invalid` message (the file changed after Step 0) |
| `slot-exhausted`, `slot-order`, `attempt-pending`, `leaf-state`, `ledger-invalid`, `commits-invalid` | Stop with the episode open (`repair-state`); these mean the ledger, the state or `status` disagree |

After accepted close gate prepare-propose, save intent, gate spawn-propose, run `/atomic-validation-propose --batch`, save dispatch and result, apply through the canonical proposal completion marker. Then independently repeat prepare-close and spawn-close for `/atomic-validation-close` using accepted proof. Reuse applied results. Consume the canonical composite return once after leaf close. Save applied receipt then append `finalize` line. Require durable ready release before dependents. Honor composite-stop and never repeat integration in step 4.4.
