# Project Roadmap

## Planned outcomes

Use the [specification index](specs/README.md) for official status, scope,
prerequisites and order. This page separates implementation evidence from
task acceptance. Checked against source at `b8876d78` and the local drafts
on 2026-12-29. For current blockers read [state](memory/state.md).

### Planned work

[050](specs/completed/050-delivery-cost-report.md), [051](specs/completed/051-role-obligation-coverage.md), [052](specs/completed/052-targeted-context-requests.md), [053](specs/completed/053-verified-resume-and-reuse.md), [054](specs/completed/054-finalization-event-recovery.md), [055](specs/completed/055-independent-retrospective-review.md) and [058](specs/completed/058-workflow-economics-pilot.md) are delivered. The others of [050–063](specs/README.md#continuous-improvement) are designs under
[provisional ADR-0070](adr/0070-task-unknown-bounded-improvement.md).
The [risk review](../docs/analysis/2026-12-29-improvement-risk-review.md)
and [parallel plan](../docs/analysis/2026-12-29-parallel-implementation-prompt.md)
are inputs. The latter covers only those fourteen designs. No implementation
acceptance was found for 056, 057 and 059–063. Verify again before dispatch.
Read the selected original in full, including its exclusions and acceptance criteria.

| Proposed work | Existing starting point | Still to prove |
|---|---|---|
| 050 cost, 051 obligations | `workflows/retro.md`, `scripts/measure-context.py` | Use of the delivered cost report and coverage command with live data |
| 052 context, 053 reuse | `scripts/context-pack.py`, `rules/contract-verification.md` | Use of the delivered context requests and of the verified recovery with live data |
| 054 events, 055 review | `scripts/phase-finalize.py`, `workflows/retro.md` | Use of the delivered finalization events and of the independent review with live data and a real critic |
| 056 roles, 058 pilot | `scripts/selection_checkpoint.py`, `scripts/golden_report.py` | Controlled comparison of cost per accepted result, with the delivered offline protocol and an authorized trial |
| 057 decisions, 059 transfer | `scripts/delivery_numbers.py`, `rules/contract-run-log.md` | Retained negative decisions and consent-bound exchange |
| 060 delegation, 061 reversal | `rules/contract-delivery.md`, `scripts/install_transactions.py` | Scoped authority and reversible release selection |
| 062 recall, 063 budgets | `rules/contract-context.md`, `scripts/decomposition_engine.py` | Current advice and enforceable research limits |

[064](specs/064-testing-methodology.md) is a separate design extending 038 and
043. Keep the [candidate](../docs/testing-methodology.md) distinct from the
[shipped protocol](../docs/testing-methods-v1.md). Public redistribution
clearance and live pilot decisions remain open. No deployment is implied.

## Evidence by archived specification

Join by ID to the [official dependency table](specs/README.md#dependency-order)
for delivered behavior, approvals, exceptions and successors. Paths are relative
to the repository root. A check is a place to verify behavior, not a new result.
Use the [task records](tasks/completed/) for exact phase history and the
[decision index](adr/index.md) for rationale.

- **F** — recorded Validation and Finalization complete for the stated scope.
  Both phases of 011 have records. Rechecking the first journal remains unresolved.
- **V** — Validation complete. Finalization requires verification. The
  [archive review](memory/progress.md#2026-12-27--specification-and-task-archive-review)
  records missing adoption evidence, including 025 with finalization not started.
- **N** — no bound task found. Source exists, formal task acceptance requires
  verification. See also [028 readiness](context/finalization-readiness-delivery.md)
  and the [integration review](memory/progress.md#2026-12-28--integrated-specification-archive).
- **P** — 008 owner-closed before Validation, timing work succeeded by 029.
  044 integrated with Validation in progress. Neither is formally finalized.

| ID | Task evidence | Implementation or artifact | Check |
|---|---|---|---|
| 001 | V | `scripts/validate-contracts.sh` | `scripts/validate-contracts.sh` |
| 002 | V | `VERSION` | `scripts/validate-contracts.sh` |
| 003 | V | `scripts/log-step.sh` | `tests/log-step.sh` |
| 004 | V | `hooks/log-step-hook.sh` | `tests/hook-timing.sh` |
| 005 | V | `scripts/model-catalog.py` | `tests/model-catalog.py` |
| 006 | V | `scripts/usage-telemetry.py` | `tests/usage-offline-acceptance.py` |
| 007 | V | `hooks/git_rails.py` | `tests/git-rails.sh` |
| 008 | P | `scripts/validate-contracts.sh` | `tests/validator-runtime-oracle.py` |
| 009 | V | `scripts/state-tool.py` | `tests/state-tool.py` |
| 010 | F | `scripts/audit-instructions.py` | `scripts/check-audit-instructions.py` |
| 011 | F | `scripts/deploy-skills.py` | `scripts/check-deploy-skills.py` |
| 012 | F | `scripts/golden_runner.py` | `tests/golden-runs.py` |
| 013 | F | `scripts/measure-context.py` | `scripts/check-context-tiering.py` |
| 014 | F | `scripts/context-pack.py` | `scripts/check-context-pack.py` |
| 015 | F | `scripts/controller-step.py` | `scripts/check-controller-step.py` |
| 016 | F | `scripts/capture-output.py` | `scripts/check-capture-output.py` |
| 017 | F | `scripts/scoped-verification.py` | `scripts/check-scoped-verification.py` |
| 018 | F | `scripts/effort-policy.py` | `scripts/check-effort-policy.py` |
| 019 | F | `scripts/repair-episode.py` | `scripts/check-repair-episode.py` |
| 020 | F | `scripts/decomposition.py` | `scripts/check-decomposition.py` |
| 021 | N | `scripts/gen-docs.py` | `scripts/check-gen-docs.py` |
| 022 | N | `scripts/install.py` | `scripts/check-install.py` |
| 023 | N | `scripts/release_public.py` | `scripts/check-public-readiness.py` |
| 024 | F | `scripts/composite_run.py` | `scripts/check-composite-run.py` |
| 025 | V | `scripts/phase-finalize.py` | `scripts/check-phase-finalize.py` |
| 026 | F (phase 1) | `docs/offline-review/fixtures/rehearsal_fixture.py` | `docs/offline-review/fixtures/test_rehearsal.py` |
| 027 | N | `scripts/parallel_journal.py` | `scripts/check-parallel-execution.py` |
| 028 | N | `scripts/phase-finalize.py` | `scripts/check-finalization-workflow.py` |
| 029 | F | `scripts/run-tests.py` | `scripts/check-run-tests.py` |
| 030 | F | `scripts/delivery_controller.py` | `scripts/check-delivery-handoffs.py` |
| 031 | F | `scripts/physical-tmpdir.sh` | `tests/portability-guard.py` |
| 032 | F | `scripts/finalization_evidence.py` | `scripts/check-finalization-workflow.py` |
| 033 | F | `scripts/delivery_state.py` | `scripts/check-delivery-state.py` |
| 034 | F | `scripts/codegraph_provider.py` | `scripts/check-codegraph-navigation.py` |
| 035 | F | `scripts/retired-workflows.txt` | `scripts/validate-contracts.sh` |
| 036 | F | `scripts/finalization_evidence.py` | `scripts/check-phase-finalize.py` |
| 037 | N | `scripts/finalization_evidence.py` | `scripts/check-phase-finalize.py` |
| 038 | F | `scripts/testing_candidate.py` | `scripts/check-testing-candidate.py` |
| 039 | F | `scripts/finalization_record.py` | `scripts/check-finalization-record.py` |
| 040 | F | `scripts/delivery-session.py` | `scripts/check-delivery-state.py` |
| 041 | F | `scripts/model_selection.py` | `tests/model-selection.py` |
| 042 | N | `scripts/check-scoped-verification.py` | `scripts/check-phase-finalize.py` |
| 043 | N | `scripts/testing_advisory.py` | `scripts/check-testing-workflows.py` |
| 044 | P | `scripts/delivery_workspace.py` | `scripts/check-delivery-workspace.py` |
| 045 | N | `scripts/runtime-qualification.py` | `scripts/check-runtime-qualification.py` |
| 046 | N | `scripts/run-standalone-suites.sh` | `scripts/check-run-tests.py` |
| 047 | F | `scripts/check-inventory-amendment.py` | `scripts/check-run-tests.py` |
| 048 | F | `scripts/portability-scan.py` | `tests/portability-guard.py` |
| 049 | F | `hooks/git_rails.py` | `scripts/check-finalization-safety.py` |

### Reading historical results

- The [December plan](../docs/analysis/2026-12-27-autonomous-delivery-plan.md)
  predates archival. Resolve its old 021–023, 027 and 043–046 links under
  [completed specifications](specs/completed/) using the same filenames.
  For the tracked 044 hashes see the [adoption manifest](context/2026-12-28-archive-manifest.json).
- [047–049](memory/progress.md#2026-12-28--deferred-review-closure) closed the
  outstanding reviews of 029, 031 and 032. Preserve the original deferrals and
  the distinction between supplemental review and journal attestation for 048.
  The combined ARM64 result was functional evidence only. Use the
  [reference procedure](context/runbook.md#run-all-tests) for the 900 s ceiling.
- A historical pass does not certify the current checkout. Read the
  [release checklist](../docs/RELEASE-CHECKLIST.md) before making release claims.
