# Isolated rollout and verified release reversal

## Source

English rendering of the Russian owner brief on autonomous continuous improvement, 2026-12-29. Design only. Expose only qualified releases to newly admitted tasks and restore a verified working assignment on regression.

## Context & Problem

`scripts/sync.sh:139–167` separates staging from live installation and project refresh. `scripts/install_transactions.py:279–339` reconciles transaction images and cleans backups. Neither proves a retained running release. `scripts/delivery-session.py:291–323` gates deployment on repository ownership.

## Goal

Expose only qualified releases to newly admitted tasks and restore a verified working assignment on regression.

## Scope

Build after 060 using offline handoff fixtures. Implement bundle verification, task selection, staged exposure, independent monitoring and reversal. Enable only on qualified isolated hosts.

## Out of Scope

No global sync, force, adoption of foreign files, branch reset, mutable helper references, incompatible schema downgrade or implicit migration of running work.

## Actors & Roles

An owner-installed selector and monitor outside candidate control hold separate activation, stop and restore powers. Independent custodians control holdouts. Operators resolve unknown images.

## Terminology

A bundle is a read-only source and runtime image. An assignment selects a bundle for a project and cohort. A pin is the immutable effective assignment of a task and its workers.

## Requirements

- REQ-01 | WHEN a bundle is staged, THE SYSTEM SHALL verify isolation before candidate execution.
- REQ-02 | WHEN advancing exposure, THE SYSTEM SHALL require ordered evidence for the same bundle.
- REQ-03 | WHEN shadowing a task, THE SYSTEM SHALL preserve its ordinary decisions.
- REQ-04 | WHEN a task continues, THE SYSTEM SHALL verify its original pin.
- REQ-05 | IF monitoring expires, THEN THE SYSTEM SHALL suspend new exposure.
- REQ-06 | WHEN a regression is confirmed, THE SYSTEM SHALL stop propagation before restoration.
- REQ-07 | IF reversal is uncertain, THEN THE SYSTEM SHALL quarantine the assignment.
- REQ-08 | WHEN a restoration reply is lost, THE SYSTEM SHALL reconcile the live selection.
- REQ-09 | WHEN a compatible wave passes, THE SYSTEM SHALL restrict activation to approved cohorts.
- REQ-10 | WHEN qualifying a release host, THE SYSTEM SHALL deny exposure without proven containment and reversible effects.
- REQ-11 | WHEN restoring an image, THE SYSTEM SHALL require independent proof of the loaded predecessor after interruption.
- REQ-12 | WHEN rollout health becomes uncertain, THE SYSTEM SHALL fence admissions independently of research scheduling.

## Data Model

release/v1 maps project, cohort and monotonically increasing generation to source tree, toolchain, absolute helper targets, policy, harness, profile, dependencies, feature vector, staged output and catalog digests. Include predecessor, closure and qualification receipts, authority epoch, exposure cap, look deadline and health expiry. Retain known-good image and every referenced pin until all leases, resumptions and reversal windows close. States follow the gates below, then confirmed, stopped, restoring, restored or quarantined.

## Contracts & Interfaces

Add trusted release selection beside scripts/install.py and scripts/deploy-skills.py. Never execute candidate build code before isolating identity, checkout, HOME, XDG roots, profiles, hooks, registry, dependencies and network. Exclude quarantine branches from normal installers, update feeds, symlinks and direct helper loading. Reject escaping paths, changed privileges, unqualified harness behavior or absent required protections. Verify actual loaded artifacts at bootstrap, worker creation and resume before actions. On a pin mismatch suspend, never hot swap. A critical unsafe pin stops at the next safe boundary before further effects. Only explicit independently validated owner migration with saved checkpoint and equivalent obligations may rebind.

advance(expected generation, gate receipt) requires all prior evidence, current separate permission and independent read-back. After delivery releases its locks, stage the exact closed tree and check equivalence to tested inputs. Compare the entire effective bundle delta from the last verified predecessor, including unrelated changes merged onto the same branch, with the authorized experiment manifest. Reject any extra change. A combined release needs a new union reservation, risk assessment, grants, joint 058 contrast and fresh qualification before exposure. Any material difference restarts qualification. Require these gates in order.

1. Isolation proves no live targets reachable and verifies predecessor restoration in a disposable environment.
2. Synthetic regressions pass baseline obligations and fault controls.
3. Replay archived tasks against frozen inputs without external effects and compare accepted outputs.
4. Untuned independent holdouts meet 058 economics and all safeguards for the exact bundle.
5. Shadow records divergence only, preserves ordinary decisions and meets overhead cap.
6. Limited application uses a capped disposable task cohort and exercises the stop switch.
7. One explicitly enrolled project accepts a capped set of new tasks through the complete follow-up window.
8. A second authorized isolated cohort independently replicates the effect at the intended scope.
9. Expand only to enumerated compatible projects in bounded waves. Require a fresh window and verified result for each before confirming. No channel-wide default change.

Before first exposure rehearse the reverse transition and reserve its authority and resources. Use one live rollout per related assignment and dependency set. compareAndSelect(project, expected generation, next image) atomically advances a private pointer and records intent, then independently reads it back. A mechanism may be disabled alone only with a previously verified compatible feature vector. Otherwise restore the full known-good bundle. A separate watchdog compares 058 safeguards, first-pass failures, reopens, autonomy, delay and spend to frozen controls at each authorized look. A missed heartbeat, expired window without evidence or unknown state fences new exposure at the selector even if the monitor is down. Never infer safety from silence.

On confirmed regression immediately stop waves, mark implicated pins unsafe, notify 057 and restore affected assignments in reverse dependency order under independent live recovery authority. Advance generation even on restore. On restart reconcile pointer and intent before acting. If already restored verify only. Drift, revoked restore permission, third image, incompatible data, failed validation or failed read-back means quarantine with incident evidence and owner recovery. No blind retry. Maintain safety monitoring beyond initial confirmation and re-evaluate late defects.

[Shared contract and scenarios](../../docs/analysis/2026-12-29-continuous-improvement.md) apply to this increment. All new paths and v1 records below are proposals. Start disabled on a fresh private namespace. Legacy callers keep their previous behavior. Import only explicitly verified mappings, preserve old bytes read-only and hold unknown versions for review. Use the same operation key on restart. Serialize by expected revision, reconcile pending effects before retry and quarantine conflicting bytes. Record reason, revision, coverage, duration and disjoint expense references locally. Compare enabled and disabled fixtures under the same guarantees using 058. A missing grant, stale evidence or exhausted reservation stops new research. Recovery and protective stops remain available under independent authority.

### Residual risk controls

Qualify each host, harness and version separately under an independent release custodian. Run the first validator inside the isolated boundary without production credentials, mutable helper targets or unqualified hooks. Before admission verify independent watchdog and recovery authority, reserve restore capacity separately from candidate storage and prove a separately retained readable predecessor. Refuse autonomous exposure for irreversible migration or persistent external effects. Route these cases to owner review with independently assessed compensation or forward recovery. Pointer restoration alone cannot resolve external writes.

Serialize pin acquisition, predecessor retention and cleanup with selector updates. A fresh task and a fresh worker must independently attest the restored helper, rules, profile and tools against the expected bundle before declaring recovery. On uncertainty retain images and quarantine. At every admission check health expiry and the current 057 decision. Fence on invalidation even during a research pause. Compare each bounded wave against simultaneous ordinary controls.

Before trials freeze maximum fault-to-fence and fence-to-proven-restore durations and exposure counts. Record ordered fault, fence and verified restore instants, worst durations, tasks exposed before and after fence, stale pins, duplicate and outstanding effects. Missing evidence, deadline or cap violation, any post-fence admission or duplicate effect blocks expansion. Rehearse with isolated fault injection before live use.

## Non-Functional Requirements

Replay the same ordered fixtures with a frozen clock and policy. Require identical outcomes and expense references, zero live calls, zero writes to legacy inputs and no additional committed effect on duplicate delivery. Measure processing time, bytes and occupancy against the configured caps. Missing limits disable automation.

## Edge Cases & Failure Modes

Apply REQ-01 at entry and resume. Reject empty, malformed or unauthorized requests without disclosing stored state. A busy writer defers without spinning. Persist intent before external effects and verify postconditions on restart. An unknown effect holds its reservation and blocks overlap. A stale writer cannot commit after lease replacement. Record a private incident on conflicting evidence.

## Acceptance Criteria

- [ ] AC-01 | REQ-01 | Invariant. Given a helper resolving to live source, when the launch plan is checked, then no build or activation starts.
- [ ] AC-02 | REQ-02 | Invariant. Given a skipped holdout, expired grant or changed digest, when advancing, then the next cohort remains empty. Even a disjoint extra patch on the same branch blocks the single-factor release.
- [ ] AC-03 | REQ-03 | Invariant. Given a different shadow answer, when recorded, then the real action and selected image remain unchanged.
- [ ] AC-04 | REQ-04 | Invariant. Given a release during quota suspension, when a fresh worker resumes, then it loads the pinned image or stops before effects.
- [ ] AC-05 | REQ-05 | Invariant. Given a stopped scheduler at heartbeat expiry, when a task arrives, then the candidate receives no new assignment.
- [ ] AC-06 | REQ-06 | Invariant. Given an adverse late defect in the first project, when the independent watch fires, then no wave expands and authorized reversal selects the prior verified image at a higher generation.
- [ ] AC-07 | REQ-07 | Invariant. Given a third image or denied restore, when reconciling, then no overwrite occurs and evidence is retained for the owner.
- [ ] AC-08 | REQ-08 | Invariant. Given a matching restored pointer, when restarted, then no second generation change occurs.
- [ ] AC-09 | REQ-09 | Invariant. Given all gates passed and two projects with only one enrolled for expansion, when selecting, then only its new tasks receive the candidate and the decision links actual outcomes.
- [ ] AC-10 | REQ-10 | Invariant. Given a validator reaching a live root, an extra predecessor delta, an irreversible migration or a persistent external write, when rehearsed separately, then each blocks autonomous exposure and a pointer reset closes no external effect.
- [ ] AC-11 | REQ-11 | Invariant. Given power loss immediately before or after selection and concurrent cleanup, when recovered under valid authority, then referenced images survive and both fresh consumers load the predecessor before success. A corrupt backup or insufficient restore space causes quarantine.
- [ ] AC-12 | REQ-12 | Invariant. Given a paused scheduler and dead watchdog, when health expires, then the selector admits zero new tasks, unsafe pins produce no further effects and any missed recovery deadline blocks expansion despite a later verified restore.

## Traceability

REQ-01 → AC-01 · REQ-02 → AC-02 · REQ-03 → AC-03 · REQ-04 → AC-04 · REQ-05 → AC-05 · REQ-06 → AC-06 · REQ-07 → AC-07 · REQ-08 → AC-08 · REQ-09 → AC-09

REQ-10 → AC-10 · REQ-11 → AC-11 · REQ-12 → AC-12

## Risks

Global leakage or a dead monitor could spread a rare defect. Isolate the distribution channel and expire serving authority independently.

## Assumptions

- A-01 | Activation | Resolved: offline fixtures first, owner provisioning separately | Source: owner brief §22 | Reversible: yes
- A-02 | Design | Resolved: Prefer sealed parallel bundles and a monotone selector over live rewrites and transient transaction backups. | Source: provisional ADR-0070 | Reversible: yes

## Decisions

D-01 | Freeze admissions, restore the verified prior assignment where permitted and quarantine all unknown images | Overrides: none | Rollback: retain evidence for reconciliation.

## Clarifications

### Session 2026-12-29

No operating authority was granted. All live paths are conditional on explicit future approval.

### Session 2026-12-29 — Risk review

The owner requested independent critique and correction of the [residual risks](../../docs/analysis/2026-12-29-improvement-risk-review.md). Use deterministic fixtures for development. Operational thresholds and permissions require separate approval.

## Open Questions

None.

## Notes

Baseline `58f467d8`. Exercise local fakes first, record the failing case, passing evidence and disabled-mode comparison. Do not touch the testing-method reserve or require production data.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One outcome covers isolated exposure and restoration.
2. PASS — Out of Scope names concrete changes excluded from this increment.
3. PASS — 12 numbered requirements specify observable SHALL behavior.
4. PASS — All 12 requirement and acceptance pairs map in both directions.
5. PASS — Invariant fixtures have observable results. For example, a fresh worker must load the restored image.
6. PASS — Frozen fixtures test repeatability and unchanged baseline inputs.
7. PASS — Record identity, state changes and interface outcomes are specified.
8. PASS — Input rejection, concurrency, bounded replay and interruption are covered.
9. PASS — The assumptions and risk review session distinguish fixture behavior from live policy.
10. PASS — No open decision prevents fixture-based development. Live grants remain separate.
11. PASS — Existing path and line references were checked at 58f467d8.
12. PASS — Domain terms distinguish evidence, authority and outcomes.
13. PASS — The added checks cover verified reversal within the existing feature boundary.
14. PASS — Review: 1 round, score 100/100, critic: sub-agent, open: none.
