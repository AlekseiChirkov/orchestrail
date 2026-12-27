---
description: Coordinate sequential repair and independent validation.
load: on-demand
loads:
  schema_version: 1
  mandatory: []
  conditional:
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---

## Repair loop

Tracked repair takes precedence over ordinary writes. Save before dispatch in private sidecars `context-packet:`, `context-receipt:`, `context-expansion:` and effort audit outside `repairs/`. Only defer these tracked state writes until safe. Journal keyed effort decisions before reserve and explicit refusals before cancellation. This overrides 4.3 batch dispatch. Run only `/atomic-validation-check`. On initial DONE apply check-result and save retired receipt before ordinary proposal and close.

For `method.policy == v1` apply `contract-test-method → ## Repairs`.

0. **Step 0.** Resolve policy per `contract-repair` (`version`, `check-policy`). Dry run ends here. Before leaf selection scan all repair evidence via `pending`, including reviewed leaves. Keep preflight and owner gates. Only verified single-repository tracked deltas from `recover-bookkeeping` can satisfy cleanliness. Route unresolved composite_stops first. Reconcile prospective checks, opening and worker ownership before `status`. Inactive outstanding work stops with repair-recovery-required.
1. **Validator spawn.** When active initialize checks and instruct:
   Repair policy active: on NEEDS WORK, write the classification draft per `contract-repair → ## Classification` before stopping.
2. **NEEDS WORK.** Apply tracked `open --initial-verdict` or ordinary `open`. Append line.
3. **Classify.** Pass the published review and `--draft <task>/repairs/drafts/<leaf_id>.classification.json`. Save `classify` record and append line. Ineligible → append close_line and stop.
4. **Context.** Obtain cited Arbiter answers.
5. **Resolve.** Use status slot and ordinary local resolution, then Repair attempt escalation rules.
6. **Pre-dispatch and packet.** Gate `prepare-implementer` before effort resolution. Build `packet --role implementer --predecessor <latest implementer packet digest>`.
7. **Reserve.** Run `reserve`. Save effort envelope then contract before appending line. Duplicate proceeds only before RESERVED.
8. **Plan row and attempt record.** Journal plan-done for blocked rows and save `attempt --role implementer` when supported.
9. **Spawn.** Arm `spawn-implementer` for fresh Implementer with description path, WORK_DIR, branch, contract path and packet path. Give only those and "Run `/atomic-execution-repair <description> --contract <contract path>`; when it reports RED, stop and wait; one message resumes you." On affirmative acknowledgement immediately append `dispatch`'s dispatched line. Cancel proven `spawn-refused`. Explicit pre-worker effort refusal records `- <key> | rejected-by-harness`. Retry only under effort rules with `session.parameter: "absent"`.
10. **RED.** Clean `check --stage red` → apply delta, commit stage_paths as test, record SHA, authorize and journal `continue-red` once.
11. **GREEN.** Clean `check --stage green` → apply delta, commit stage_paths as fix, record SHA. Sole nothing-to-stage skips commit. Violations, blockers or confirmed loss → outcome directly.
12. **Recheck.** With commits or first review-required, journal plan-done for blocked rows, build independent Validator packet, gate prepare-check then intent, initialization and spawn-check. Run only `/atomic-validation-check` with step 1. Save result, apply and run outcome with review. No commits → reported. A second review-required stops with repair-state.
13. **Outcome.** Save `outcome` record and append line. Append close_line when present. Follow status through close and accepted finalization per Ledger. Reclassify a rejected review only when directed. Submit no dependent work before verified release.
14. **Report.**
```text
repair <attempt_id> slot <slot> model <requested> resolved <resolved|none> actual unknown effort <key|none> outcome <outcome> progress <progress> review <#seq|none>
repair <episode_id> closed <terminal> (<detail>)
Scope: the repair loop applies only to a NEEDS WORK verdict of a leaf validated through /spec-run step 4.3, including fix-task leaves and composite children run in the stack, never to a composite integration verdict.
Dependents: start no leaf that depends on the repaired leaf before its episode closes accepted or resolved-outside.
End: when an episode closes with any terminal other than accepted or resolved-outside, stop the run with the step 4.3 NEEDS WORK stop and report the repair lines.
Class B: an Arbiter answer without a citation is a class-B question; record it in ## Open Questions (batch), close the episode ineligible with detail intent-unresolved, and stop.
Saving: if saving a repair record ends with conflict or link-failed, append no line, spawn nothing, and stop with repair-save-failed.
Provider: a provider limit never leads to switching accounts, providers or models.
Dry run: with --dry-run, report the repair policy as active, inactive with its cause, or invalid, and append no ledger line and save no record.
Unlisted: any other helper refusal or failure stops the run with repair-state and leaves the episode open.
```
