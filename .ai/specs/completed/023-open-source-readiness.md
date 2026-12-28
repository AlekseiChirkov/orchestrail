# 023. Public materials and first stable release readiness

> **Status on 2026-12-27.** Integrated in #467 at `fb11863b`.
> Public documentation, the example, local previews and offline release checks are implemented. Live onboarding, release approval and publication are separate gates.

## Source

- **Split (2026-11-16):** at commit `e3ba41a000c927ac157fd2207df413107ed54cb5` this file
  held Parts A and B of one specification and failed readiness check 13 (feature size). On the
  owner's request of 2026-11-16 (translated from Russian: "they are very large and must be
  split in two if this can be done logically; then run each resulting spec through
  `/spec-draft`") Part A, installer and profiles, moved to
  `.ai/specs/022-public-installer-and-profiles.md`; Part B, public materials and release
  readiness, stays here. Identifiers keep their numbers and each is defined in exactly one of
  the two files. The Source history below, including the translation of the original request,
  covers both parts and is the canonical copy that spec 022 cites.
- **Origin:** owner decisions in ADR-0009 Decision 1 and Decision 6
  (`.ai/adr/0009-task-unknown-roadmap-decisions-2026-09.md:47-75`, `:215-253`): spec 023 keeps
  the installer, profiles, examples and the re-verification of the scrub; "`sync.sh` replaced
  for external users by an installer with `--dry-run`, `CLAUDE.md` backup, and `--uninstall`"
  (`:240-242`); "Technology-neutral core … `setup-new-project.sh --profile <name>` … the
  selection is recorded in `.ai/profile` (name + source version)" (`:223-229`); "Russian
  originals kept with English translations alongside" (`:240-241`).
- **Previous revision:** 2026-10-28, written in Russian, verified against
  `8c2fa08c18115ffcf38a1798742c41e53a2c7461`. The complete Russian text is retrievable with
  `git show 060ce6dbc7116002ac5e6cd47981cfd3c13d60ff:.ai/specs/21-open-source-readiness.md`.
  Its pinned source links pointed at `scripts/sync.sh`, `scripts/install-hooks.py` and
  `scripts/setup-new-project.sh` at that commit; they are cited below as repository paths.
- **Roadmap position:** `.ai/specs/README.md` → "Dependency order" — order 17 after the split (16 before it), prerequisites 01, 10, 19, 20,
  disposition "Accurate docs; license/release remain explicit owner actions".
- **This revision:** 2026-11-13, refined in place in autonomous specification-authoring mode
  with the owner's authorization to replace the file. No human questions were asked; every
  resolved gap is recorded under Assumptions with its source.

### Translation of the 2026-10-28 request (translated from Russian, spec 023 §1–§3 and §7)

§1 Goal and status: "Revision: 2026-10-28. The goal is to give a new user a reproducible
installation, a technology-neutral core, an explicit choice of profile, safe update and
removal, sufficient examples and a verifiable release procedure. The first-contact target is
15 minutes from a ready environment to a prepared project and a clear next action. Verified
source snapshot: `8c2fa08…`. The repository is already public; minimal materials, the
version, portable roots and the tracked knowledge base exist. `scripts/install-hooks.py`
provides ownership and recovery of individual hook settings but is not a general installer.
`scripts/sync.sh` still copies the global instructions directly. Profiles, the full
installer, generated references and the full release process remain planned. Actual user
installations were not checked. Branch protection state is a mutable service setting and is
re-checked before release. Dependencies: completed 01, then 10, 19 and 09. Basis of the
decisions: ADR-0009, decisions 1 and 6; public-history constraints are refined by ADR-0010.
The completed cleanup and project rename are not repeated."

§2 Scope: "In scope: the common installation mechanism, the external `install.sh`, a
compatible call from `scripts/sync.sh`, profiles, project preparation, examples, a
contribution guide, issue and change templates, a public hygiene check and release
readiness. Existing consumers keep their tasks, local content and their decisions about
which `.ai/` files are tracked. Out of scope: a documentation site, a third runtime
environment, renaming the project again, changing publication history and migrating
commands again. Renaming commands belongs to 09. Preparing a release does not mean
permission to bump the version, create a tag, publish a release or change remote
repository settings."

§3 Requirements (each translated faithfully; restated as EARS below):

- REQ-01 Capability documentation. Describe installed optional tools, ways of working
  without them, actual capability declarations, disabling and resuming. Do not present a
  plan as a delivered function. Examples with model calls are subject to separate
  authorization under 012.
- REQ-02 Economics and privacy of examples. Distinguish subscription payment, the notional
  cost of an equivalent API, unknown counters and measured or hypothetical savings. Publish
  only synthetic anonymized examples; do not carry over real sessions, client context,
  secrets or private check patterns.
- REQ-03 Preservation of user changes. Installation, update and removal preserve files
  changed by the user. A restore conflict is shown explicitly. The preview writes nothing.
  The readiness check does not run paid models and does not publish tags.
- REQ-04 Common installer. `install.sh` serves external users and supports `--dry-run` and
  `--uninstall`. `scripts/sync.sh` remains the maintainer's command and uses the same
  ownership, planning, backup and restore operations, without a separate unsafe
  implementation.
- REQ-05 Complete write plan. Before changes, compute all affected paths: global
  instructions, skill directories, hook settings, manifests, backups and project fragments.
  The plan contains the action, source, previous and new hash, ownership basis and
  conflict. Unknown actions are not performed.
- REQ-06 Ownership and reversibility. Before an authorized replacement of an existing global
  instruction, keep a byte-for-byte backup. Remove only unchanged objects from the own
  manifest. Restoring a backup does not overwrite later content. For directories, every
  element belonging to the installer is checked; a foreign added file prevents removal of
  the directory.
- REQ-07 Neutral core. Technology standards and the stack template move to
  `profiles/python-fastapi/`. The root `principles/` keeps `code-quality.md` and
  `testing-standards.md` as universal standards. Maintenance tools may be written in
  Python; this does not make the language a mandatory stack of a consumer project.
- REQ-08 Explicit profile. `setup-new-project.sh --profile <name>` selects an existing
  profile, transfers its files per the manifest, adds a managed fragment only to project
  instructions and records the name and source version in `.ai/profile`. Without a profile
  the neutral core is used. Profiles are not installed as global skills.
- REQ-09 Profile update. Re-applying the same profile is idempotent. Changing the version
  or the profile compares the original, the previously installed and the current content;
  user changes are preserved. Removing the old profile does not delete files that the new
  profile or the user still use.
- REQ-10 Getting-started documentation. `README.md` does not exceed 120 lines and explains
  purpose, audience, environment preparation, installation, project creation, profile
  choice and starting task discovery. Links lead to `docs/USAGE.md`,
  `docs/SPEC-RUN-QUICKSTART.md`, `docs/reference/` and `.ai/specs/README.md`.
- REQ-11 Example of a completed task. `docs/examples/flat-task/` contains a synthetic
  specification, discovery results, the state after execution, a proposed merge
  description and a log summary from the verified `flat` example of spec 012. Provenance
  and version of the example are mandatory. A manually composed example is not called an
  actual model run.
- REQ-12 Contribution and harness matrix. Create `CONTRIBUTING.md` with the change
  procedure, file shapes, commit rules, offline checks, audit method and deployment
  boundary. The matrix `docs/harness-matrix.md` is generated by 021 from actual
  declarations, distinguishing support, installation and coverage.
- REQ-13 Procedure preview. For task discovery and bug fixing, define `--dry-run`: reading
  inputs and producing a plan without changing the project, state, branches, commits,
  registration and pushes. It runs no tests with unknown side effects and starts no
  additional models. A step that cannot be determined without execution is shown as an
  uncertainty.
- REQ-14 Hygiene re-check. Pass the forbidden-data check from 001 with the local private
  pattern source. Do not copy the patterns into the repository. Distinguish a skipped check
  from a successful result. The check does not authorize rewriting published history.
- REQ-15 Contribution materials and languages. Prepare issue and proposed-change templates
  in `.github/`. For Russian analytical documents under `docs/analysis/`, keep the
  originals and place English translations alongside with an unambiguous version
  correspondence. Translation does not change normative decisions.
- REQ-16 Remote repository readiness. Before release, verify mandatory review of changes,
  the prohibition of direct pushes to the protected branch and the offline checks of 10. If
  a setting cannot be read or changed, it is an incomplete release item, not an assumed
  success. It may be changed only within permission the owner has already given.
- REQ-17 Release. The checklist contains all criteria, the exact source version, the
  license decisions and the deferred Apache-2.0 copyright-holder wording from 002.
  `VERSION = 1.0.0`, the tag and publication happen only after the owner's explicit
  permission for the specific release. Absence of permission does not block preparing a
  fully verifiable candidate.

§7 Acceptance criteria (translated): AC-01 documentation of minimal and full configuration
honestly describes availability and the provenance of economic data; examples are
synthetic (REQ-01, REQ-02). AC-02 later user edits are preserved at removal; the preview
changes no file; the release check calls no model and creates no tag (REQ-03). AC-03 the
external installation and the maintainer command use the same ownership logic; the same
plan gives the same result (REQ-04). AC-04 the plan lists all real writes including
settings and backups; no hidden additional paths (REQ-05). AC-05 temporary scenarios of
clean install, update, removal, conflict, damaged backup and interruption preserve user
bytes and give an exact outcome; the chain "user original → version 1 → version 2 →
removal" returns the original; rollback of a failed update returns version 1 without
replacing the original backup (REQ-06). AC-06 a search for active prescriptions in the
core finds no mandatory application stack; the profile holds all moved technology
standards (REQ-07). AC-07 an explicit profile creates only the intended local files and
the `.ai/profile` record; a run without a profile leaves the neutral core (REQ-08). AC-08
re-application does not duplicate fragments; a version or profile change does not delete
user edits and reveals conflicts (REQ-09). AC-09 `README.md` ≤120 lines, all links
resolve; the getting-started procedure is performed with time and constraints recorded
(REQ-10). AC-10 the example has all five artifact kinds, verifiable provenance and an
authorized source; no real client data (REQ-11). AC-11 `CONTRIBUTING.md` allows
reproducing the offline checks; the harness matrix matches generator 19 and claims no
planned capability (REQ-12). AC-12 the preview of discovery and bug fixing preserves a
snapshot of all mutable areas, starts no side execution and marks uncertainties (REQ-13).
AC-13 the local hygiene check is performed and its source is not published; missing
private configuration yields "not verified", not success (REQ-14). AC-14 templates are
present; each Russian analytical document has a current translation with the same
normative meaning (REQ-15). AC-15 the state of mandatory review, branch protection and
checks is confirmed by available current information or named as an explicit release
blocker (REQ-16). AC-16 a complete release checklist is prepared, the deferred license
decision is resolved, the version bump and publication are separated from verification
and require specific permission (REQ-17).

§4–§6 (installation contract, profiles, documentation and release) and §8–§9 (execution
order, recovery, remaining decisions) are incorporated into Requirements, Data Model,
Contracts and Notes below; nothing in them is dropped without an Assumption.

### Implementation review — 2026-11-06 (preserved)

- **Disposition:** Planned; public-source foundations delivered.
- **Verified source scope:** main at `23bded3d96d9c562d16eb7e90285414f4412ac79`; owner-authorized specification/state reconciliation on 2026-11-06.
- **Delivered evidence:** The public README, version, operating manuals, portable source-root helpers, and hook-specific ownership installer exist.
- **Outstanding scope and limits:** The common install.sh lifecycle, neutral/profile split, profile manifests, generated references, measured onboarding, and complete release gate are not delivered. Hook ownership does not establish ownership for all deployed files; license/tag decisions remain deferred.
- **Sources:** [`README.md`](../../../README.md), [`VERSION`](../../../VERSION), [`scripts/setup-new-project.sh`](../../../scripts/setup-new-project.sh), [`scripts/install-hooks.py`](../../../scripts/install-hooks.py), [`principles/python-standards.md`](https://github.com/AlekseiChirkov/orchestrail/blob/23bded3d96d9c562d16eb7e90285414f4412ac79/principles/python-standards.md), [`templates/stacks/python-fastapi.md`](https://github.com/AlekseiChirkov/orchestrail/blob/23bded3d96d9c562d16eb7e90285414f4412ac79/templates/stacks/python-fastapi.md).
- Existing requirement and acceptance identifiers remain binding. Source inspection and historical validation records do not constitute a fresh full-suite or deployed-environment certification.

## Context & Problem

Reviewed at `a91f627abecc5044f4e7ad29138c807f7b0d8da7` on 2026-12-02.

- `README.md:1-27` identifies the project, its maintainer sync path and manuals.
  `VERSION:1` is `0.9.0`. The validator requires a README of at most 60 lines, the
  deferred release items and the live clone and tag text
  (`scripts/validate-contracts.sh:4707-4709,4842-4843,4853-4871,4887-4905`).
  The baseline tree has no `LICENSE`, public installer, profiles, generated reference
  outputs, example or CI workflow. No tag is present in local Git.
- Archived [instruction migration](011-model-only-harnesses-and-rule-naming.md)
  established the canonical `/discovery` command and `contract-*` rule names
  (`docs/name-map.json:25-44,249-255`). Sync delegates to `deploy-skills.py`; its
  `--stage` exports files in an isolated home without live hook installation or
  registered-project refresh (`scripts/sync.sh:48-69,71-103`). Setup links skills via
  the adapter engine (`scripts/setup-new-project.sh:86-94`). The engine derives
  prefixed names and bytes from sources (`scripts/deploy-skills.py:24,520-544`).
  Historical validator labels now check deployed evidence and command seams
  (`scripts/validate-contracts.sh:1092-1098,1442-1477`;
  `docs/audits/2026-11-25-rule-migration-map.md:165-187,369-374`).
  [Spec 022](022-public-installer-and-profiles.md#scope) owns the subsequent installer
  and profile lifecycle, including the staged export interface.
- `/spec-run --dry-run` reports preflight, an existing plan and a proposed stack,
  including local read-only helpers in multi-repository mode and optional telemetry
  (`workflows/spec-run.md:7-18,101-104`). The `/discovery` and `/bugfix` invocations
  lack previews (`workflows/discovery.md:7`, `workflows/bugfix.md:7`). Their normal guards
  can ask questions or initialize state, and the defect resolver can fetch a URL
  (`workflows/discovery.md:51-67,86-99`, `workflows/bugfix.md:16-28`,
  `workflows/spec-draft.md:27-33`). Publication preflight can run `gh auth status`
  in each repository (`workflows/spec-run.md:108-115`, `rules/contract-git-flow.md:19-36`,
  `scripts/repo-set.py:390-397`). The public
  installer preview, workflow previews and staged file export have separate contracts.
- Archived [golden-run specification](012-golden-run-tests.md#contracts--interfaces)
  supplies the shipped offline suite and reference builder
  (`docs/GOLDEN-RUNS.md:26-39,60-74`, `scripts/golden-eval.py:42-46,303`,
  `tests/golden-runs.py:11817-11824`, `.ai/specs/README.md:124`). The `flat` case
  declares itself public (`tests/golden/cases/flat/case.json:1`).
  [Spec 021](021-generated-reference-docs.md#command-line) defines the planned
  generation, freshness check and profile renderer. Its specification readiness is
  independent of delivery.
- English translations keep the historical `.ru.md` names (`docs/README.md:35-37`).
  The Russian originals are at commit `8c2fa08c18115ffcf38a1798742c41e53a2c7461` in blobs
  `a260b0048a2639f0cd2f2e6cbc34953bba1a7742` (full) and
  `522a8a5c7659ca13a94f529554ba5ab384ebd9b7` (TL;DR). The identity ledger pins the
  retired repository token by path, line and count, including those translations
  and the clone command (`.ai/tasks/completed/task-002-git-source-of-truth/state.md:184-208`).
- Standalone hygiene mode resolves an explicit file, environment setting, or local
  configuration source and fails closed when none is configured
  (`scripts/validate-contracts.sh:356-373,375-460`). The runbook records the standalone
  migration checks and typical full-validator duration (`.ai/context/runbook.md:28-43`).
  Inventory amendments use a closed requirement set and a verified schema
  (`tests/validator-runtime-oracle.py:67-74,189-216`); source guards use the re-pinning
  procedure in `tests/fixtures/validator-runtime/README.md:9-27`.

External users need an accurate onboarding path, contribution guide and worked example.
Maintainers need offline checks and a way to record release evidence. Actual deployment,
hosted CI, branch protection, live onboarding and release results require separate evidence.

## Goal

On top of the installer and profiles of spec 022, the repository offers the getting-started,
optional-feature, contribution, worked-example and preview (dry-run) materials, an offline CI
workflow and a release checklist with an offline release check, so that the owner can
authorize a first stable release from a fully verified candidate, without this work bumping
the version, tagging, publishing or changing remote settings.

## Scope

Requirements carry the tag **[B]** of the earlier combined specification; every requirement
of this file is a [B] requirement. Scope items 1–7 moved to spec 022; the numbering of the
remaining items is kept.

8. `README.md` rewrite, `docs/USAGE.md` sections 1, 2, 4, 5, 8 and 9, `docs/OPTIONAL-FEATURES.md`,
   `docs/CONTRIBUTING.md`, `.github/` issue and pull-request templates, translation
   provenance lines in the two `.ru.md` analysis records.
9. `docs/examples/flat-task/` built from spec 012's `flat` reference workspace.
10. The dry-run contract as the new on-demand rule `rules/contract-dry-run.md`, applied by the
    Discovery orchestrator and `/bugfix` and cited by `/spec-run`.
11. `docs/RELEASE-CHECKLIST.md`, `scripts/release-check.sh`, the onboarding measurement record
    and the first release-candidate report. The report and the onboarding record are made after
    this spec's pull requests are merged, on a `main` commit, and land in a follow-up pull
    request that changes only `docs/audits/`; they are release preparation, not part of the
    implementation's acceptance (AC-15 and AC-16 test them on synthetic fixtures; their first
    real instances are release gates).
12. The standalone acceptance suite `scripts/check-public-readiness.py`.
13. The offline CI workflow `.github/workflows/offline-checks.yml` (REQ-81).

**Delivery records:** the generated references regenerated with
`python3 -I scripts/gen-docs.py --write --root .` after the REQ-61 and REQ-62 edits and
committed with them (spec 021 REQ-06; the implementer runs it, this spec's scripts never do);
the root-listing amendment of
`.ai/principles/coding.md → Document placement` (`:90-111`) adding `.github/` (spec 022 adds
`profiles/`), naming its `workflows/` and `ISSUE_TEMPLATE/` subdirectories and the pull-request template, `scripts/README.md` and `docs/README.md` rows,
`.ai/memory/architecture.md`, `.ai/context/environment.md`, `.ai/context/runbook.md`, the
re-pinned source-guard records, the identity-ledger rows of every edited file that holds a
ledger token, and one ADR recording the decisions marked "ADR at delivery" under
Assumptions. The ADR also records the departure from the literal wording of ADR-0009
Decision 6 (originals kept only in history at pinned blobs, D-02) and the CI workflow decision
(D-03); if the ADR process prefers a note appended to ADR-0009 instead, the departure is
recorded there and the ADR cites it. The record also states that the optional CI secret and manual dispatch of ADR-0009 Decision 6 are not used by REQ-81.

## Out of Scope

- Creating `LICENSE`, supplying the copyright-holder wording (D-01), setting `VERSION` to `1.0.0`,
  creating any tag, publishing a release, changing remote repository settings or branch
  protection: owner actions (REQ-17, REQ-16). The release checklist records them.
- CI configuration beyond the one offline workflow of REQ-81 (`.github/workflows/`; D-03):
  no further workflow, no job that holds a secret, no manual-dispatch paid run. Enabling the
  workflow's job as a required status check in the remote repository is an owner action
  (RC-13).
- Paid or live model runs of any kind, including spec 012 release golden runs.
- A documentation site, a third harness, renaming the project or canonical commands (already migrated by spec 011),
  rewriting history (ADR-0010), packaging (pip, Homebrew, npm), a `curl | sh` bootstrap,
  Windows support.
- The installer, ownership manifest, uninstall, `sync.sh` delegation, neutral core and
  profiles belong to [spec 022](022-public-installer-and-profiles.md#scope). This spec
  documents and verifies their public interfaces, including staged sync.
- The generator, the always-on composition bytes and `docs/harness-matrix.md`: owned by [spec 021](021-generated-reference-docs.md#managed-outputs-new). This spec consumes `--check` and the generated references.
- Registering checks in `scripts/validate-contracts.sh` (frozen inventory).
- Re-creating the Russian originals in the working tree (A-27; owner-confirmed, D-02).

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| External user | Reads `README.md`, `docs/USAGE.md` and `docs/OPTIONAL-FEATURES.md`; runs the commands of spec 022 they describe |
| Maintainer | Runs `scripts/check-public-readiness.py` and `scripts/release-check.sh`; prepares release-candidate reports |
| Owner | Supplies the copyright-holder wording, authorizes a specific version, tag, publication, golden runs and any remote-setting change |
| Contributor | Follows `docs/CONTRIBUTING.md`; opens issues and pull requests with the `.github/` templates |
| Generator (`scripts/gen-docs.py`, spec 021) | Answers `--check`; never invoked with `--write` by this spec's scripts |
| Implementer / reviewer | Builds and validates this spec in disposable directories; never deploys into a real home during tests |

## Terminology

| Term | Definition | Source |
|---|---|---|
| Harness | A directory `harness/<name>/` holding spec 011's `deploy.env`; `skills_dir` and `always_on_path` are its deploy paths | Spec 011 REQ-35 |
| Profile | A directory `profiles/<name>/` with `profile.json`, its files and `always-on-fragment.md` | ADR-0009 Decision 6 |
| Optional feature | A capability that works only with an extra prerequisite or explicit enablement (rows of `docs/OPTIONAL-FEATURES.md`) | Original REQ-01 |
| Delivery state | `delivered`, `partial` or `planned` for an optional feature | This spec |
| Cost basis label | `subscription billing`, `API-equivalent`, `unknown`, `measured`, `hypothetical` | Original REQ-02; `.ai/specs/README.md` → "Shared acceptance gates" (G8) |
| Reference workspace | Spec 012's hand-authored correct result of a golden case and its run-log store, built by `golden-eval.py build-reference` from `reference/<workflow>/overlay/` and `history.json` | Spec 012 DM-1 |
| Dry-run contract | The canonical `## Dry-run contract` section defined by REQ-61 | This spec |
| Release candidate | One source commit proposed for release, with its candidate report | This spec |
| Release item | One row `RC-NN` of `docs/RELEASE-CHECKLIST.md` | This spec |
| Candidate report | `docs/audits/<date>-release-candidate-<version>.md` | This spec |
| Onboarding measurement | `docs/audits/<date>-onboarding-measurement.md` | Original §6 |

Installer and profile terms (engine, ownership manifest, installed state, managed fragment and
others) are defined in spec 022 → Terminology.

Rejected synonyms: "stack overlay" for a profile; "golden test" for the example (it is a copy
of a reference workspace, not a test). Spec 022 lists the installer synonyms it rejects.

## Requirements

Identifiers REQ-01–REQ-17 keep their 2026-10-28 subjects; behaviours the earlier text bundled
into one item are split into REQ-18 onward, noted in parentheses. "The engine" is spec 022's
`scripts/install.py` reached through `scripts/install.sh`; "suite A" is spec 022's
`scripts/check-install.py` and "suite B" is `scripts/check-public-readiness.py`. Identifiers
are unique across this file and spec 022: a new identifier takes the next number unused in
either file.

### Identifiers defined in spec 022

REQ-03–REQ-09, REQ-18, REQ-20–REQ-53, REQ-64–REQ-71 and REQ-73–REQ-80; AC-02–AC-08, AC-17,
AC-19–AC-33 and AC-38–AC-42; A-02–A-23, A-38–A-40 and A-42; Q-04 and Q-06. A citation of one
of them in this file names spec 022. A-01, A-30 and A-31 apply to both files and are repeated
in each.

### Original requirements, restated

- **REQ-01 [B] Optional-feature documentation.** THE SYSTEM SHALL provide
  `docs/OPTIONAL-FEATURES.md` with one table row per required optional feature (Data Model →
  Optional-feature table) stating its delivery state, prerequisites, how to enable it, how
  work proceeds without it, how to disable and resume it, and evidence paths.
- **REQ-02 [B] Cost labelling.** THE SYSTEM SHALL carry, on every line of `README.md`,
  `docs/*.md` and `docs/examples/**` that contains a money figure (Data Model → Money
  figure), at least one backticked cost basis label.
- **REQ-10 [B] Getting-started README.** THE SYSTEM SHALL provide a `README.md` of at most 60
  lines that passes the existing check `test_public_package_overview_and_release_policy` and
  states purpose, audience, prerequisites, installation, project creation, profile choice and
  the first Discovery command, `/discovery <path-to-spec>`, linking `docs/USAGE.md`, `docs/SPEC-RUN-QUICKSTART.md`,
  `docs/reference/commands.md`, `.ai/specs/README.md`, `docs/OPTIONAL-FEATURES.md`,
  `docs/CONTRIBUTING.md` and `docs/harness-matrix.md`.
- **REQ-11 [B] Worked example.** THE SYSTEM SHALL provide `docs/examples/flat-task/` with the
  files listed under Data Model → Example layout, built from spec 012's `flat` reference
  workspace for the `spec-run` workflow, whose `README.md` states that the content is a
  hand-authored reference result and not a model run.
- **REQ-12 [B] Contribution guide.** THE SYSTEM SHALL provide `docs/CONTRIBUTING.md` with the
  six sections under Data Model → Contribution guide, in which every repository path
  token (Data Model → Contribution guide) exists.
- **REQ-13 [B] Discovery and bug-fix previews.** WHEN `/discovery` or `/bugfix`
  is invoked with `--dry-run`, THE SYSTEM SHALL follow the dry-run contract (REQ-61) and
  report the workflow-specific items of REQ-62.
- **REQ-14 [B] Hygiene re-check.** WHEN `scripts/release-check.sh` runs, THE SYSTEM SHALL
  report release item RC-08 as `pass` when the standalone hygiene scan with a resolved local
  pattern file exits 0, `fail` when it exits nonzero, and `not-verified` when the
  resolution in Contracts → Release check yields no readable regular file.
- **REQ-15 [B] Contribution templates.** THE SYSTEM SHALL provide
  `.github/ISSUE_TEMPLATE/bug_report.md`, `.github/ISSUE_TEMPLATE/change_request.md` and
  `.github/PULL_REQUEST_TEMPLATE.md` with the content under Data Model → Contribution
  templates.
- **REQ-16 [B] Remote-setting items.** THE SYSTEM SHALL list in `docs/RELEASE-CHECKLIST.md`
  release items RC-11 (required review), RC-12 (no direct push to the protected branch) and
  RC-13 (required status checks), each with a read-only verification command and the rule
  that an unreadable setting is `not-verified` and a missing one is `blocked`; spec 012's
  offline checks are verified locally as RC-07 (`python3 -I tests/golden-runs.py`). RC-13 is
  satisfiable by REQ-81: it is `pass` when the default branch requires the status check
  `offline-checks` (the job of the workflow REQ-81 creates), `blocked` while that setting is
  missing or the workflow file is absent, and `not-verified` when the setting cannot be read.
  Local verification of RC-02–RC-07 stays the fallback evidence for the checks themselves and
  does not by itself turn RC-13 into `pass`.
- **REQ-17 [B] Owner-gated release.** THE SYSTEM SHALL list in `docs/RELEASE-CHECKLIST.md`
  release items RC-14 (license and copyright-holder wording), RC-15 (version and tag
  authorization) and RC-16 (publication), each stating that only the owner's explicit
  authorization of the specific version changes it from `owner-decision-pending`.

### Release check

- **REQ-19 [B] Release check is read-only and offline (split from REQ-03).** WHEN
  `scripts/release-check.sh` runs, THE script SHALL NOT itself invoke `gh`, `claude`,
  `codex`, `curl` or `wget`, SHALL leave refs, tags, index, tracked files and nonignored untracked
  files in the caller checkout unchanged. Only the disposable check repository may
  create scoped fixture refs and files. The script SHALL run
  every sub-suite with `PYTHONDONTWRITEBYTECODE=1` and every git command with
  `GIT_OPTIONAL_LOCKS=0`. (Test doubles that a sub-suite
  places on its own `PATH` are part of that suite.)

### Public materials and release

- **REQ-54 [B] Links resolve.** THE SYSTEM SHALL resolve every relative Markdown link target
  in `README.md`, `docs/OPTIONAL-FEATURES.md`, `docs/CONTRIBUTING.md`,
  `docs/RELEASE-CHECKLIST.md`, `.github/**/*.md` and `docs/examples/flat-task/*.md` to an
  existing file or directory of the repository, after removing any `#fragment` (fragments
  are not checked).
- **REQ-55 [B] Example provenance.** THE SYSTEM SHALL record every other regular example
  file in `provenance.json` following Data Model → Example provenance.
- **REQ-56 [B] Example privacy.** THE SYSTEM SHALL keep `docs/examples/**` free of the
  patterns under Data Model → Example privacy patterns.
- **REQ-57 [B] Onboarding measurement.** THE SYSTEM SHALL provide one onboarding measurement
  record per release candidate with every field under Data Model → Onboarding measurement.
- **REQ-58 [B] Translation provenance.** THE SYSTEM SHALL end each `docs/analysis/*.ru.md`
  file with one line naming its Russian original's commit and blob (Data Model →
  Translation provenance line).
- **REQ-59 [B] Candidate report.** WHEN a release candidate is prepared, THE SYSTEM SHALL
  provide a candidate report listing every release item RC-01–RC-16 with exactly one status
  from the release status vocabulary and evidence, and SHALL state verdict `ready` if and only if
  every item RC-01–RC-15 is `pass` (RC-16, publication, follows the verdict).
- **REQ-60 [B] Release check output.** WHEN `scripts/release-check.sh` completes, THE SYSTEM
  SHALL print the table under Contracts → Release check and exit 0 only if RC-01–RC-08 are
  all `pass`.
- **REQ-61 [B] Dry-run contract.** THE SYSTEM SHALL define the dry-run contract once, as the
  section `## Dry-run contract` with the seven numbered clauses under Contracts → Dry-run
  contract, in the new on-demand rule `rules/contract-dry-run.md`, and SHALL cite it from `/discovery`, `/bugfix` and `/spec-run`.
- **REQ-62 [B] Workflow-specific dry-run items.** WHEN `/discovery` or `/bugfix`
  runs with `--dry-run`, THE workflow SHALL report the items listed for it under Contracts →
  Dry-run contract → Workflow items.
- **REQ-63 [B] Operating manual.** THE SYSTEM SHALL describe in `docs/USAGE.md` section 4 the
  preview, install, adopt and uninstall commands of `scripts/install.sh` and where `--adopt`
  stores original backups in `install-backups` and adopted edits in `adopted-backups`.
  Explain automatic restoration of verified originals on removal of unchanged owned
  targets, preservation of later edits, and manual recovery from retained adopted-edit
  backups, following [spec 022 → Locations](022-public-installer-and-profiles.md#locations-new)
  and its [uninstall classification](022-public-installer-and-profiles.md#uninstall-classification-per-entry).
  Section 5 describes explicit profile selection. Section 8 covers installer upgrades and
  `scripts/sync.sh --stage <directory>`, with its preflight and isolated output.
  Sections 1, 2, 8 and 9 identify `code-quality.md` and `testing-standards.md` as universal
  and put the Python and infrastructure standards under `python-fastapi`. Section 4
  preserves the current setup guide validator contract.
### Requirements added in the 2026-11-13 and 2026-11-14 reviews

- **REQ-72 [B] Release sequence.** WHEN the owner authorizes a specific version and supplies
  the copyright-holder wording (D-01), THE RELEASE SEQUENCE SHALL require verification of
  a new release-preparation candidate before tagging. The owner controls the commit that
  updates `VERSION`, Apache-2.0 `LICENSE` and the post-release tag text in `docs/USAGE.md`.
  Update the prior release validator expectations
  (`scripts/validate-contracts.sh:4707-4709,4842-4843,4853-4871,4887-4905`). Changed
  registered expressions follow archived spec 011 → DM-9 and DM-20, with
  `spec-023 REQ-72` admitted to the closed set and re-pinning where required. The
  owner confirms third-party rights before supplying the holder line. Any placeholder
  draft stays outside committed trees.
- **REQ-86 [B] Deployment validation.** WHEN `rules/contract-dry-run.md` is added,
  THE SYSTEM SHALL pass the existing validator with the new rule deployed as
  `rule-contract-dry-run` at each global skill target and project link target
  declared by its adapter (`harness/claude/deploy.env:1-3`, `harness/codex/deploy.env:1-2`).
  Use the adapter-based contract shipped by 011 and migrated by 022 (its REQ-90).
  Adding one on-demand source rule needs no hand-maintained deployment list or
  registered-expression change.

- **REQ-81 [B] Offline CI workflow (D-03, D-04).** THE SYSTEM SHALL provide one
  read-only CI workflow, `.github/workflows/offline-checks.yml`, with the event,
  job and failure contract in Contracts → Offline CI workflow.

## Data Model

All JSON files below are UTF-8, written with sorted keys, two-space indentation and a final
`\n`; readers key on field names and reject unknown keys (the rule of spec 022 REQ-41). Hashes are lowercase hex
SHA-256 of exact bytes. All files and directories below are new unless marked existing.

### Optional-feature table (`docs/OPTIONAL-FEATURES.md`)

Header row exactly `| Feature | State | Prerequisites | Enable | Without it | Disable and resume | Evidence |`.
Required rows (first cell exact): `Native logging hooks`, `Git rails hook`, `Model catalog
and selection`, `Usage telemetry`, `Exact run timing`, `Stack profiles`, `Generated
references`, `Golden runs`, `State tool`. `State` is one of `delivered`, `partial`,
`planned`: `delivered` when the feature's owning specification is under `.ai/specs/completed/`;
`partial` when it is not but at least one implementing file the row names exists; `planned`
when no implementing file exists. `Evidence` names the owning specification first, as the path under `.ai/specs/` or
`.ai/specs/completed/` that exists; an implementing file is any other Evidence path. Owning
specifications: `Native logging hooks` and `Exact run timing` — 004;
`Git rails hook` — 007; `Model catalog and selection` — 005; `Usage telemetry` — 006;
`Stack profiles` — 022; `Generated references` — 021; `Golden runs` — 012; `State tool` — 009.
Use `profiles/python-fastapi/profile.json` and `docs/reference/manifest.json` as implementing
evidence for 022 and 021 once integrated. Use the current owner path even before it has been archived. A change
that archives an owning specification to `.ai/specs/completed/` updates the row's `State` and
Evidence path in the same change; suite B failing on a stale row is the intended signal. `Evidence` lists backticked
repository paths; for `delivered` and `partial` every path exists. For `planned`, `Enable`
is exactly `not available`. Each row has nonempty `Prerequisites`, `Enable`, `Without it` and
`Disable and resume` cells. Include both disable and resume instructions in the
last cell. For an inapplicable item record `not applicable — <reason>`, except
where planned enablement has the exact value `not available`. The document also has `## Cost and usage figures` defining the
five cost basis labels and `## Capability declarations` linking `harness-matrix.md` and
stating that declared support, installation result and checkpoint coverage are distinct, and
`## Platform support` stating that Linux local filesystems are verified and that macOS is a
design target this release does not verify (spec 022 → Non-Functional Requirements,
Portability).

### Money figure

A line matching `\$\s?[0-9]` or `\b[0-9][0-9.,]*\s?USD\b` after fenced code blocks and inline
code spans are removed from it.

### Example layout (`docs/examples/flat-task/`)

| File | Kind | Content |
|---|---|---|
| `README.md` | authored | Provenance summary, artifact index, statement "hand-authored reference result of a correct run; not produced by a model run", synthetic-data statement, independent checks applied |
| `spec.md` | copied | The specification file under `.ai/specs/` of the built reference workspace (from the seed project or the overlay) |
| `discovery/plan.md` and `discovery/<subtask>/description.md` | copied | The task's `plan.md` and subtask `description.md` files of the built workspace |
| `state-after-execution.md` | copied | The task's final `state.md` of the built workspace |
| `pull-request.md` | authored | Pull-request description for the reference commits in the `/spec-run` body format |
| `run-log-summary.md` | authored | Table `| Step | Subtask | Outcome | Tests | Duration | Tokens | Cost |`, one row per run-log step event in the built store's order; `Step`, `Subtask`, `Outcome` and `Tests` are the events' `step`, `subtask`, `outcome` and `tests` values (the `gate` value, when present, is not shown); `Duration`, `Tokens`, `Cost` are `unknown` |
| `provenance.json` | authored | Example provenance |

The example is produced by spec 012's
`python3 -I scripts/golden-eval.py build-reference --case flat --workflow spec-run --out <dir> --date-base <timestamp>`.
Copied files are the built bytes (after spec 012's `finalize` has replaced the `{C<n>}`/`{c<n>}`
placeholders), never the raw overlay; `run-log-summary.md` is derived from the run-log store
the command builds, taking only the deterministic event fields of [archived spec 012 → Reference build determinism](012-golden-run-tests.md#reference-build-determinism).
Read the single JSONL file under the build's `run-log/runs/` in file order and select
`event == "step"`. Use an em dash for an absent subtask or tests field and preserve a
tests count of zero. Exclude paths, timestamps and run identifiers. A missing or multiple
JSONL stream or malformed event fails example verification.
The `flat` case declares `published: true` (`tests/golden/cases/flat/case.json:1`).
Manifest validation allows this published case for tuning and rejects its use as a
holdout case (`scripts/golden_manifest.py:662-663`).

### Example provenance (`provenance.json`, `schema_version` 1)

`{"schema_version":1, "source_kind":"reference workspace", "case":"flat",
"workflow":"spec-run", "source_commit":40-hex, "version":VERSION or null, "date_base":
timestamp passed to build-reference, "files":[{"path":example path, "built_path":path
relative to build output or null, "sha256":hex, "authored":bool}]}`.
`files` lists every regular example file other than the manifest, sorted by unique
`path`. Use forward-slash relative paths with no empty, `.` or `..` components and
no symlink traversal. `built_path` starts with `workspace/` for copied files and
is null for the three authored files README, pull-request and run-log-summary.
Map the sole built specification to `spec.md`, the sole built task's plan to
`discovery/plan.md`, each immediate subtask's description to its matching subtask
directory under `discovery/`, and that task's final state to `state-after-execution.md`.
A missing or ambiguous source, unrecognized example path or mismatched file kind
fails verification.

Build from a clean committed snapshot. Use the builder receipt's `source_revision`
as `source_commit` and its committed `VERSION` value, or null when absent. Suite B
verifies that the commit exists in the current source's ancestry and the version
agrees. Rebuild from the recorded revision and the current committed source with
the same date base. Compare mapped workspace bytes and summary event projection
with both rebuilds. Intentionally changed fixture bytes require a reviewed refresh.
The builder reads overlay files separately from HEAD (`scripts/golden_cases.py:681-697`),
so dirty case files cannot establish provenance.

### Example privacy patterns

Regular expressions, any match fails: `/home/`, `/Users/`, `[A-Za-z]:\\`, `\bsk-[A-Za-z0-9]{16,}`,
`\bghp_[A-Za-z0-9]{20,}`, `\bAKIA[0-9A-Z]{16}\b`, `-----BEGIN [A-Z ]*PRIVATE KEY-----`,
`hygiene-patterns`, `settings\.local\.json`. The tracked-file hygiene scan (RC-08) covers the
private patterns.

### Contribution guide (`docs/CONTRIBUTING.md`)

Sections, in order: `## Change procedure` (spec → Discovery → test-first execution →
validation; link `.ai/README.md`), `## File shapes` (link `.ai/principles/coding.md`),
`## Commits` (format, no attribution trailers, optional task, subtask and spec numbers, no internal paths or decision references; link the git-flow
rule at `rules/contract-git-flow.md`), `## Offline checks` (each command in backticks: the contract validator,
the remaining commands of RC-03–RC-08 in Release items and statuses, and the private
local input needed for `--hygiene-only`),
`## Audit method` (in its own words: an audit is run by a reviewer independent of the change,
its report is `docs/audits/YYYY-MM-DD-<slug>.md` indexed in `docs/README.md`, and actionable
findings become specs; it links `.ai/context/runbook.md` for the audit commands), `## Deployment boundary`
(never edit deployed copies; `sync.sh` is the maintainer command; contributors use
`install.sh --dry-run`; tests use disposable homes).

Repository path token (REQ-12, AC-11): inside a backticked span, each whitespace-separated
word whose first `/`-separated segment is a top-level entry of the repository (`.ai`,
`.github`, `docs`, `harness`, `hooks`, `principles`, `profiles`, `rules`, `scripts`,
`templates`, `tests`, `workflows`) or that equals `README.md` or `VERSION`; a word containing
`<`, `>`, `*`, `{` or `~`, or starting with `-` or `$`, is not a path; a trailing `:` and line
suffix (`:12`, `:12-20`) is removed before the check.

### Contribution templates

- `bug_report.md`: front matter `name`, `about`, `labels: bug`; headings `## Version`,
  `## Harness`, `## Steps to reproduce`, `## Expected`, `## Actual`; the line
  `Do not paste secrets, private code or real session logs.`
- `change_request.md`: front matter `name`, `about`; headings `## Problem`,
  `## Proposed change`, `## Affected files`.
- `PULL_REQUEST_TEMPLATE.md`: headings `## Summary`, `## Checks run`, `## Documentation`; a
  checklist line stating that commits follow the git-flow rule (linked as `[Git flow](../rules/contract-git-flow.md)`) with no attribution trailers, internal paths or decision references. Task, subtask and spec numbers are optional under the [commit rules](../../../rules/contract-git-commits.md#task-numbers-and-internal-references).

### Translation provenance line

`Translation of the Russian original <path> at commit 8c2fa08c18115ffcf38a1798742c41e53a2c7461 (blob <40-hex>); the translation does not change normative content.`
appended as the last line, preceded by one blank line. Appending keeps every ledger-pinned
line number unchanged.

### Onboarding measurement (`docs/audits/<YYYY-MM-DD>-onboarding-measurement.md`)

Fields as a two-column table: `Candidate commit` (full lowercase hash), `Recorded on`
(the UTC calendar date as `YYYY-MM-DD`), `Operating system`, `Shell`, `Python`,
`Git`, `Harness and version`, `Environment` (fresh `HOME` and XDG directories, fresh clone),
`Prerequisites ready (minutes)`, `Install (minutes)`, `Project setup (minutes)`, `Waiting for
external access (minutes)`, `Total to first Discovery command (minutes)`, `Blocking
dependencies`, `Target 15 minutes` (`met` or `not met`, with the cause when not met). Times
are wall-clock minutes from a stopwatch; no field is left empty (`none` is allowed for
`Blocking dependencies`).

### Release items and statuses

Status vocabulary: `pass`, `fail`, `not-verified`, `blocked`, `owner-decision-pending`.
`docs/RELEASE-CHECKLIST.md` holds the item table below, the verification command and status
rules of each item, `## Onboarding procedure` (fresh `HOME` and XDG directories, fresh clone,
the README steps up to the first Discovery command, a stopwatch, and the record fields of Data
Model → Onboarding measurement) and `## Release sequence` (Contracts → Release check and
REQ-72).

| Item | Subject | Kind |
|---|---|---|
| RC-01 | Clean working tree; candidate commit recorded | automated |
| RC-02 | `bash scripts/validate-contracts.sh` exits 0 | automated |
| RC-03 | `python3 -I scripts/gen-docs.py --check --root .` exits 0 | automated |
| RC-04 | `python3 -I scripts/check-install.py` exits 0 | automated |
| RC-05 | `python3 -I scripts/check-public-readiness.py` exits 0 | automated |
| RC-06 | `bash scripts/check-spec-draft.sh`, `python3 -I scripts/check-gen-docs.py`, `python3 -I scripts/lint-instructions.py`, `python3 -I scripts/check-lint-instructions.py`, and `python3 -I scripts/check-deploy-skills.py` exit 0 in that order | automated |
| RC-07 | Spec 012 offline suite `python3 -I tests/golden-runs.py` exits 0 (`not-verified` when `tests/golden-runs.py` is absent or the suite exits 3 because `pytest` is unavailable, 012 REQ-35) | automated |
| RC-08 | Public hygiene (REQ-14) | automated |
| RC-09 | Onboarding measurement for this candidate | manual |
| RC-10 | Separate owner-authorized release golden-run evidence under archived spec 012 | owner |
| RC-11 | Required pull-request review on the default branch | manual |
| RC-12 | No direct push to the default branch | manual |
| RC-13 | Required status check `offline-checks` (REQ-81, REQ-16) | manual |
| RC-14 | `LICENSE` Apache-2.0 with the owner's holder wording | owner |
| RC-15 | Authorization of the specific version and tag | owner |
| RC-16 | Publication | owner |

The candidate report basename is `<YYYY-MM-DD>-release-candidate-<version>.md`.
The onboarding basename is `<YYYY-MM-DD>-onboarding-measurement.md`. For either
record type, if its base path under `docs/audits/` already belongs to another
candidate, append `-<candidate hash>` before `.md`. The onboarding collision rule
is date-only and applies across versions. Never replace a record for a different
candidate. Each basename date matches the record's `Recorded on`. The report
version also matches its `Intended version`. Any hash suffix matches its
`Candidate commit`.

Candidate report fields in order: `Candidate commit: <40 lowercase hex>`,
`Intended version: <major.minor.patch>`, `Recorded on: <YYYY-MM-DD>`, table
`| Item | Status | Evidence |` with RC-01–RC-16 in order and one nonempty evidence
cell per row, `Verdict: ready` or `Verdict: not ready`, and
`Blocking items: <comma-separated RC IDs or none>`. Blockers are every non-passing
RC-01–RC-15 item in ascending order. Report and onboarding identity are the candidate
commit. Reject duplicate records of each type for a commit. Keep records at their original paths. Reject
renames. Find the first adding commit for the current path. The candidate must be
on the first-parent history of `refs/remotes/origin/main` when present, otherwise
`refs/heads/main`, and an ancestor of that adding commit. A missing main ref with
records present fails. Fixtures create their own main ref. The adding commit differs
from the candidate only below `docs/audits/`. Subsequent product changes preserve
historical records. Suite B checks synthetic records and any committed records.

Run the initial checks on candidate C, the integrated `main` commit, then add its
audit-only report as commit R on `main`. Repeat for REQ-72's new release-preparation
candidate. The authorized candidate's report must have RC-01–RC-15 all `pass`.
Before an authorized tag on report commit R, run RC-01–RC-08 on the exact
R hash and retain the result outside the tagged tree. Missing or failed verification
blocks tagging R. Manual and owner evidence stays tied to C and carries forward to
R only across that verified audit-only delta. The owner controls authorization,
tagging and publication.

RC-09 is `pass` with one complete measurement linked to the candidate, regardless
of whether the 15-minute target was met. RC-10 is `owner-decision-pending` before
separate authorization, `not-verified` when evidence is missing after authorization,
`fail` for a recorded unsuccessful release evaluation, and `pass` with an authorized
successful evaluation for the candidate. RC-14 and RC-15 are `owner-decision-pending`
until the applicable owner evidence and candidate artifacts are present. RC-16 stays
`owner-decision-pending` in the pre-publication report. For RC-14 and RC-15, a
passing evidence cell holds a single-line JSON object with exact string keys.
RC-14 uses `decision_ref`, `date`, `version` and `holder_line`. RC-15 uses
`decision_ref`, `date` and `version`. References are nonempty locators of separately
retained owner approvals. Use valid UTC calendar dates in `YYYY-MM-DD`. Both versions
must match the intended version and candidate VERSION. For RC-14 verify the
complete Apache-2.0 license body from its title through `END OF TERMS AND CONDITIONS`.
Collapse ASCII whitespace runs to one space, trim leading and trailing whitespace,
then require SHA-256
`59d8f0ba87ad9a2f1a431123c8d16646e5b89ba53653e818f16d136d77263c99`.
After the end marker, the only nonblank line is the exact non-placeholder
`holder_line` approved by the owner. Suite B uses the pinned digest offline and
checks artifact and field consistency using synthetic evidence. The owner or
authorized maintainer confirms authentic approvals.
[Apache License 2.0 canonical text](https://www.apache.org/licenses/LICENSE-2.0.txt).

For RC-11–RC-13, a maintainer reads the applicable default-branch protection and
active rules in the authorized GitHub session and records the UTC observation time,
branch and relevant evidence without secrets. The checklist lists
`gh api 'repos/{owner}/{repo}/branches/{branch}/protection'` and
`gh api 'repos/{owner}/{repo}/rules/branches/{branch}'`. When ruleset bypass details
are needed, use `gh api 'repos/{owner}/{repo}/rulesets/{ruleset_id}'` or an authorized
read-only settings view. Substitute actual identifiers for placeholders. RC-11 passes
when at least one approving review is required. RC-12 passes when the pull-request
requirement disallows direct pushes including administrator and other bypasses.
RC-13 passes when the workflow exists and `offline-checks` is required. An observed
missing requirement or prohibited bypass is `blocked`. A permission or service error,
or any ambiguous policy result, is `not-verified`. A definite missing workflow alone
blocks RC-13. GitHub documents the [rules endpoints](https://docs.github.com/en/rest/repos/rules)
and [classic protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches).

## Contracts & Interfaces

### Command lines

Install, setup and staged sync use [spec 022 → Command lines](022-public-installer-and-profiles.md#command-lines).

```text
bash scripts/release-check.sh [--denylist <file>]
python3 -I scripts/check-public-readiness.py
```

### Dry-run contract

`rules/contract-dry-run.md` is a new rule that follows spec 011's Notes → Files and sections
created after this spec: stem `<kind>-<subject>` with kind `contract` (it states obligations
that hold across workflows, spec 011 DM-2), front matter of exactly `description:` and
`load: on-demand` (no `loads:` of its own), and no `docs/name-map.json` row, because it never
had an old name. It is deployed like every rule. Spec 013 applies to it in full: the whole file
stays within the 700-word limit of every top-level rule (spec 013 REQ-01), so the seven clauses
are kept short. Its section
`## Dry-run contract` holds exactly these numbered clauses:

1. **Reads.** Any project file and read-only git commands (`status`, `log`, `diff`, `show`,
   `rev-parse`, `ls-files`, `for-each-ref`) are allowed.
2. **No writes.** Use `GIT_OPTIONAL_LOCKS=0` for read-only Git commands. Project files, `.ai/`, task state, the index, branches, tags, stashes,
   commits, the project registry, deployed files and the model catalog stay unchanged;
   nothing is pushed and no pull request is created.
3. **Telemetry only.** The only write exception is optional, best-effort run-log telemetry
   under the workflow's own `--pipeline` value when it already logs runs: `run-start`, one
   `--step dry-run --outcome skipped --note approximate`, `run-end --outcome completed`. A dry
   run nested under a parent run logs nothing of its own.
4. **No execution.** No test, build, lint or project command runs; no sub-agent or
   additional model is started; no web request is made.
5. **Report.** The report has the headings `Inputs read`, `Would write`, `Would run`,
   `Uncertain`, `Next command`.
6. **Uncertain.** A step whose outcome needs execution, an unanswered question or an
   unavailable input is listed under `Uncertain` with its reason; questions are not asked.
7. **No resume state.** A dry run leaves nothing that a later resume reads.

Each workflow dispatches to a terminal `## Dry-run` branch after local argument
parsing and before ordinary guards. The branch ends with
`**Stop after the dry-run report.**`. Ordinary execution bypasses it.

| Workflow | Required report labels | Preview behavior |
|---|---|---|
| `/discovery` | `Resolved spec`, `Task directory`, `Children`, `Derived analysis` | Reuse the read-only parts of resolution-only Step 0. Report missing or invalid input, unresolved phase, duplicate tasks and overwrite confirmations as uncertain. `--step-by-step` asks no preview question. |
| `/bugfix` | `Task directory`, `Quick-gate verdict`, `Reproduction test`, `Reproduction result` | Read a local defect file or literal report. Report URLs as uncertain without fetching them. Missing input and multiple matching tasks are uncertain. Reproduction result stays uncertain. Include a proposed `--no-repro` decision only if locally determinable. |
| `/spec-run` | Existing local preflight, current plan and proposed stack for each repository | Preview takes precedence over `--allow-pr` in both modes. Report authentication and publication prerequisites under `Uncertain`. Preserve local read-only helper calls and omit `--allow-pr` from `repo-set.py preflight`. Start no Discovery and ask no batch question. |

Each branch cites `contract-dry-run → ## Dry-run contract`. All three workflows
declare a mandatory section load under 021 → Workflow metadata and 013 DM-1.
Report unavailable inputs and concurrent input changes under `Uncertain`.

### Release check (`scripts/release-check.sh`)

Run from the repository root. A duplicate option, unknown option or missing nonempty
value exits 2 with usage. After argument validation, missing Git or Python 3.11+
exits 3. A directory other than the root of a Git working tree with a resolvable
`HEAD` exits 2 with usage. No suites run in these cases. Run RC-01–RC-08 in order despite failed items. RC-01 pins `HEAD^{commit}` and
requires a successful, empty `git status --porcelain=v1 --untracked-files=all`.
Repeat HEAD and status reads before returning. A Git failure, dirty result or
changed HEAD fails RC-01. All suite evidence, including hygiene, comes from the
immutable pinned commit. RC-02–RC-06 are `pass` on exit 0 and `fail` otherwise. An absent RC-07 suite or exit 3 is
`not-verified`. Other nonzero exits are `fail`.

Resolve RC-08's path by explicit `--denylist`, then set `ORCHESTRAIL_HYGIENE_DENYLIST`,
then `$XDG_CONFIG_HOME/orchestrail/hygiene-patterns.txt` (HOME's `.config` when XDG
config is empty). With no explicit option, an empty environment setting disables fallback. A missing,
nonregular or unreadable file gives `not-verified` without a scan. With a readable file,
`bash scripts/validate-contracts.sh --hygiene-only --denylist <file>` scans a clean
copy of the pinned commit under isolated configuration with `GIT_OPTIONAL_LOCKS=0` and scratch.
Exit 0 gives `pass`; other exits give `fail`. Evidence identifies the hygiene
command using a redacted path and omits patterns, matching text and raw scan output.

Run RC-02–RC-08 in a fresh independent Git repository populated through read-only
local object transfer of the pinned commit and required history/refs, including
the verified main ref. Build its worktree and index from the pinned tree. Exclude
the original operational config, hooks, filters, alternates, credentials and untracked
paths. Remove inherited Git overrides before reading the physical source. Disable
system and user Git config and interactive credential prompts, use only local Git
protocols and reject source reads that need inherited external commands. Pass a
trusted local executable path, C locale, UTC, isolated HOME/XDG/TMPDIR,
`GIT_OPTIONAL_LOCKS=0` and `PYTHONDONTWRITEBYTECODE=1`, excluding inherited provider
and GitHub credential variables. Expose only the selected hygiene file resolved
before isolation. Fixtures commit stub files. Each invocation owns fresh scratch
and cleans it on exit. When the snapshot cannot be built, mark its checks
`not-verified` and exit 1. An interrupted check cannot produce a passing report.
Retry from fresh scratch.

Print only the ordered `| Item | Status | Evidence |` table RC-01–RC-16. RC-09 and
RC-11–RC-13 print `not-verified` with evidence `manual item; record in the candidate report`.
RC-10 and RC-14–RC-16 print `owner-decision-pending` with evidence `owner item`.
RC-02–RC-08 evidence gives the command and exit status or absence reason. Exit 0 only
when RC-01–RC-08 are all `pass`, otherwise 1.

### Offline CI workflow

Use `pull_request`, `push` restricted to `main`, and one weekly schedule. Set workflow
`permissions: contents: read`. Job id and displayed name `offline-checks` are the
required check context. Run it when `github.event_name != 'schedule'` and run
`full-validator` when `github.event_name == 'schedule'`. Both jobs provision a
full-history checkout without persisted Git credentials and provide Bash, Git, jq,
flock, Python 3.12 and pytest. A system interpreter keeps isolated-PATH fixtures
independent of a developer's mise shim (`.ai/context/runbook.md:28-34`). Check commands
run offline after hosted checkout and dependency provisioning. No configured secret,
manual dispatch, `pull_request_target` or harness executable is used.

Run literal RC-03–RC-06 commands in order in `offline-checks`, then
`python3 -I tests/golden-runs.py`. Preserve the historical missing-file guard
`[ -f tests/golden-runs.py ]`, with notice `Offline golden-run suite absent` in
an incomplete fixture. The suite is present in a complete checkout. When present,
any nonzero exit including 3 fails the check. Run only RC-02 after provisioning in
`full-validator`. Independently verify the remote required-check setting as RC-13.

### Existing-check obligations

- Preserve the README terms and guide links in
  `scripts/validate-contracts.sh:4853-4865`, including the maintainer sync sentence
  naming `~/.claude` and `~/.codex`. Keep the clone command in
  [USAGE §4](../../../docs/USAGE.md#4-initial-setup-new-machine--standalone-project).
- Preserve prior-release checks until the separate REQ-72 owner sequence. REQ-86
  uses adapter deployment inherited from 011 and 022; adding the on-demand rule
  requires neither a new inventory entry nor copies in project rule lists.
- Update the identity ledger in the same change when a listed line moves or a
  recorded token is added. Append translation provenance after existing content.

## Non-Functional Requirements

| Attribute | Target / standard | Verification |
|---|---|---|
| Network and models | No network connection, model or harness CLI invocation by `release-check.sh` or suite B | AC-18, real network-denied process-tree tracing and recording `PATH` fakes |
| Isolation of tests | Suite B uses disposable `HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, never the real home | AC-18: suite B run under a fake `HOME` leaves the checkout and that `HOME` unchanged outside its temporary directory |
| Performance | N/A — no owner-given target; the 15-minute onboarding figure is a recorded target, not a gate (A-33) | RC-09 |

## Edge Cases & Failure Modes

| Case | Expected behaviour | REQ |
|---|---|---|
| Release check without a local pattern file | RC-08 `not-verified`, exit 1 | REQ-14 |
| `--denylist` names a missing or unreadable file | RC-08 `not-verified` with evidence `pattern file unreadable`, exit 1 | REQ-14 |
| `ORCHESTRAIL_HYGIENE_DENYLIST` set but empty | RC-08 `not-verified` (explicitly disabled, as in the validator resolver), exit 1 | REQ-14 |
| `ORCHESTRAIL_HYGIENE_DENYLIST` names a missing file | RC-08 `not-verified` with evidence `pattern file unreadable` (the scan is not started), exit 1 | REQ-14 |
| Squash or rebase merge of the candidate's pull request | The default-branch commit that results is the candidate; RC-01 and the report are made on it | REQ-59 |
| `tests/golden-runs.py` absent (incomplete checkout or fixture), or the suite exits 3 (012 REQ-35) | RC-07 `not-verified` | REQ-60 |
| Remote setting unreadable (token lacks permission) | Candidate report item `not-verified`; verdict `not ready` | REQ-16, REQ-59 |
| Concurrent real workflow and preview | Preview writes no workflow state and reports input changes observed during reading under `Uncertain` | REQ-61, REQ-62 |
| Invalid release arguments or non-Git root | Exit 2 with usage before running suites | REQ-60 |
| Git or Python 3.11+ unavailable | Exit 3 before running suites | REQ-60 |
| Dirty checkout, failed Git read or checkout change | Fail RC-01, run independent checks when possible, exit 1 | REQ-60 |
| Forbidden token added only in audit report commit | Exact tag-target hygiene fails and tagging remains blocked | REQ-14, REQ-72 |
| URL input, authenticated preflight or confirmation during preview | Report under `Uncertain` before the terminal stop | REQ-13, REQ-61, REQ-62 |
| Concurrent release checks or interrupted suite | Distinct scratch roots, no pass from partial results, fresh root on retry | REQ-19, REQ-60 |

## Acceptance Criteria

Suites build fixtures in temporary directories with isolated `HOME` and XDG variables.
A tree snapshot records path, type, mode, size, mtime and content hash, or symlink
target text. Criteria marked **release gate** require real release evidence.
Implementation acceptance exercises their structure and decisions with synthetic inputs.

- **AC-01** (REQ-01, REQ-02) — Given `docs/OPTIONAL-FEATURES.md` and
  `docs/examples/flat-task/`, When suite B runs, Then the header row is exact, the section
  `## Platform support` contains `Linux` and `macOS`, each of the nine
  required features has exactly one row, every `State` is in the vocabulary and agrees with
  the state rule of Data Model → Optional-feature table, every evidence
  path of a `delivered`/`partial` row exists, every `planned` row's `Enable` is `not
  available`, each operating cell is nonempty and documents its named behavior or
  uses the specified inapplicable reason. The last cell explicitly addresses both
  disable and resume. Each money-figure line has a cost basis label and each summary
  `Duration`, `Tokens` and `Cost` cell is `unknown`. Independently clear a required
  operating cell, omit either disable or resume instructions, omit the inapplicability
  reason, change planned enablement, or introduce an unlabelled `$5` line or a `0` cost
  cell. Each mutation makes suite B identify the failing file.
- **AC-09** (REQ-10, REQ-54) — Given the delivered tree, When the existing validator check
  `test_public_package_overview_and_release_policy` and suite B run, Then the check passes,
  `README.md` has at most 60 lines, the onboarding steps and seven links of REQ-10, every relative link target
  of REQ-54's files exists, and `README.md` contains no occurrence of the former repository
  name.
- **AC-10** (REQ-11, REQ-55, REQ-56) — Given the example and its committed source
  snapshots, When suite B runs, Then all expected files exist, their kind, path mapping
  and SHA-256 match the manifest, and workspace bytes and summary events agree with
  both rebuilds. The README identifies the hand-authored reference and no privacy
  pattern matches. Separately mutating a copied byte, swapping a file kind or mapping,
  substituting an unrelated commit or changing the version fails with a diagnostic.
- **AC-11** (REQ-12) — Given `docs/CONTRIBUTING.md`, When suite B runs, Then the six headings
  appear in order, their required content and literal offline commands are present, and
  every repository path token exists. RC-03 independently verifies the generated matrix.
- **AC-12** (REQ-13, REQ-61, REQ-62, REQ-86) — Given the delivered instructions and
  an isolated deployment fixture, When suite B and the delivery validator run, Then
  the single `## Dry-run contract` has the specified rule, clauses and metadata.
  All three workflows include the flag, labels, rule citation and section load.
  Preview dispatch precedes ordinary guards and the branch ends with the terminal
  marker. Moving dispatch after a write or removing the stop fails the source fixture.
  Drive the offline fixture from the preview branch's ordered decisions and report
  labels for local, missing and URL input and both repository modes with
  `--allow-pr`. The fixture exercises only local operations explicitly named in
  the branch and tests the fail-closed decisions without adding a workflow runtime. The specified uncertainty rows
  appear, remote or mutating stubs remain unused and project, state, Git and registry
  snapshots are unchanged. Each global target contains the exact new rule bytes
  under `rule-contract-dry-run/SKILL.md`. New and refreshed project links work where
  declared. Staging exports those bytes and preserves consumers and registry.
  The standalone validator exits 0. These checks establish the offline instruction
  contract; live agent adherence requires separate evidence.

- **AC-13** (REQ-14) — Given committed fixture suites and candidate files, When the
  release checker runs, Then RC-08 is `pass` for a readable clean denylist, `fail` for
  a tracked match or an empty pattern file, and `not-verified` for missing configuration,
  an empty environment setting, a missing file or a nonregular path. An explicit
  readable `--denylist` overrides a disabled or conflicting environment setting.
  The fixture validator delegates its hygiene invocation to the real mode with
  `--root` set to its pinned scratch checkout. Other suite commands return 0.
  The aggregate exit is 0 only for passing fixtures. Output excludes the pattern,
  source path and matching bytes. The delivered tree tracks no private pattern file.
- **AC-14** (REQ-15, REQ-58) — Given the delivered tree, When suite B runs, Then the three
  template files have the required front matter, headings and lines. Both translations end
  with the declared provenance line. Resolve the recorded `<commit>:<path>` and require
  the actual object ID and declared blob to match the pinned mapping in Context & Problem.
  The blob is readable and contains Cyrillic text. Heading and fence line counts agree
  with the translation. Replacing the declared path or its blob independently fails
  even if the replacement is a different readable Russian blob.
- **AC-15** (REQ-16, REQ-57) — Given `docs/RELEASE-CHECKLIST.md`, When suite B runs, Then it
  has a section `## Onboarding procedure` naming every field of Data Model → Onboarding
  measurement, and RC-11, RC-12
  and RC-13 name the read-only commands and status predicates in Data Model → Release
  items and statuses. The documented `gh api` commands have no method override, field or
  input flags; and suite B, run on a synthetic candidate report
  fixture, accepts it only when each of them has a status in the vocabulary with evidence
  (the first real report is a **release gate**, Scope item 11).
- **AC-16** (REQ-17, REQ-59) — Given synthetic pending and authorized candidate
  reports, When suite B validates them, Then report fields, main ancestry,
  introducing commit, verdict, blockers and RC-14/RC-15 evidence satisfy Data Model
  → Release items and statuses. Reject each case independently: mismatched authorized
  version, mismatched holder, valid holder with absent or incompatible license text,
  malformed evidence, incorrect verdict, duplicate or renamed report, and candidate
  outside first-parent main history. Later unrelated
  product commits preserve an established report. The delivering tree still has
  VERSION `0.9.0`, no LICENSE and no `v1.0.0` tag. The first real report is a **release gate**.
- **AC-18** (REQ-19) — Given a fixture checkout with stubbed suites that record their
  environment and a `PATH` whose `gh`, `claude`, `codex`, `curl` and `wget` append to a record
  file, When `release-check.sh` runs, Then the record file is empty, every stub saw
  `PYTHONDONTWRITEBYTECODE=1` and `GIT_OPTIONAL_LOCKS=0`, `git for-each-ref` output and the
  snapshot of every tracked file and every untracked file not matched by `.gitignore` are
  unchanged (`.git/` and ignored paths are outside the snapshot), and the printed table has
  rows RC-01–RC-16; and Given the real suite B run once under the same recording `PATH` and a
  fake `HOME`, Then the record file stays empty and the checkout snapshot and the fake `HOME`
  outside the suite's temporary directory are unchanged. Sentinels in inherited
  `GIT_DIR`, `GIT_INDEX_FILE`, `GIT_CONFIG_COUNT`, provider credentials and caller
  configuration show that suites use none of them, caller hooks, filters or alternates.
  Run the real release-check subprocess tree, including suite B, under a
  process-tree syscall trace in a network-denied Linux sandbox. Observe zero
  outbound network connection attempts. This delivery verification can run outside
  the required pull-request job.
- **AC-34** (REQ-57) **release gate** — Given a person who performs the onboarding procedure
  of `docs/RELEASE-CHECKLIST.md` in a fresh environment with a stopwatch, When suite B runs
  afterwards, Then one measurement record exists for the pinned `Candidate commit`
  with all fields populated, the prescribed date and filename, and a `met` or `not met`
  target result with a cause when missed. AC-15 checks the procedure. Suite B accepts
  synthetic pending and authorized candidates of different versions on the same
  date using distinct onboarding paths, and rejects a duplicate for one candidate
  or a mismatched date or hash suffix.
- **AC-35** (REQ-60) — Given a fixture checkout built as in AC-13 with the readable clean denylist, with every other
  automated item's command stubbed to exit 0 and `tests/golden-runs.py` a stub exiting 0, When `release-check.sh` runs, Then it exits 0 and prints RC-01–RC-08 as `pass`,
  RC-09 and RC-11–RC-13 as `not-verified`, and RC-10 and RC-14–RC-16 as
  `owner-decision-pending`; with RC-03's command stubbed to exit 1, Then RC-03 is `fail`,
  the remaining items still run, and the exit code is 1. Repeat with a dirty checkout,
  a failed Git status command or a checkout change during a blocked suite and
  observe RC-01 `fail`. An absent RC-07 suite or RC-07 exit 3 yields `not-verified`. Invalid CLI arguments return 2 and a missing Python or
  Git returns 3 before suites start. Two simultaneous fixtures have distinct temporary
  roots. Force one interrupted check and verify a retry uses a fresh root.
- **AC-36** (REQ-63) — Given `docs/USAGE.md`, When suite B and the existing check
  `test_public_setup_guide_uses_orchestrail_release_instructions` run, Then the check passes,
  section 4 contains `scripts/install.sh --dry-run`, `--adopt`, `--uninstall`, `install-backups`
  and `adopted-backups`, section 5
  contains `--profile`, section 8 contains `scripts/install.sh` and
  `scripts/sync.sh --stage` with its preflight and isolated output, and in sections 1, 2, 8 and 9 every line (prose
  line, table row or tree entry) that contains `python-standards.md` or `infra-standards.md`
  also contains `python-fastapi` or `profiles/`. Each of those sections states that
  `code-quality.md` and `testing-standards.md` are universal. Section 4 explains
  verified original restoration for unchanged owned targets, preservation of later
  edits, and manual recovery from retained adopted-edit backups. A section is the text from its `## <n>.`
  heading to the next `## <m>.` heading, fenced blocks included in the text but headings
  inside fences ignored.
- **AC-37** (REQ-17, REQ-72) **release gate** — Given the copyright-holder wording the owner
  supplied at the gate (after confirming that no third party holds rights, D-01) and an
  explicit authorization naming a version, When the release sequence of REQ-72 runs, Then
  the release-preparation commit holds `LICENSE` (Apache License 2.0 with that wording and no
  placeholder token), the
  new `VERSION`, the post-release tag text in `docs/USAGE.md` section 4 and the updated bodies
  of the checks listed in REQ-72, `scripts/validate-contracts.sh` passes on it, a fresh
  `release-check.sh` on it reports RC-01–RC-08 `pass`, and its candidate report shows RC-14 and
  RC-15 `pass`. In a synthetic authorized candidate fixture, commit a forbidden token
  solely in the report commit and verify hygiene fails on its exact hash despite the
  earlier candidate passing. The fixture creates no release tag.

- **AC-43** (REQ-81, REQ-16) — Given the delivered workflow, When suite B checks
  the YAML source and runs the extracted golden-suite step in disposable fixtures,
  Then the triggers, schedule, permissions, provisioning, job names, conditions,
  command order and prohibited invocations match Contracts → Offline CI workflow.
  The absent fixture prints the specified notice and exits 0. The present fixture
  returning 3 fails the step. Replacing the expected main branch, a job condition or a
  command with a conflicting value makes the checker fail. The release checklist names `offline-checks` as the
  required context and defines the missing and unreadable cases. A hosted run
  or a remote policy update remains outside implementation acceptance.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-01 |
| REQ-10 | AC-09 |
| REQ-11 | AC-10 |
| REQ-12 | AC-11 |
| REQ-13 | AC-12 |
| REQ-14 | AC-13 |
| REQ-15 | AC-14 |
| REQ-16 | AC-15, AC-43 |
| REQ-17 | AC-16, AC-37 |
| REQ-19 | AC-18 |
| REQ-54 | AC-09 |
| REQ-55 | AC-10 |
| REQ-56 | AC-10 |
| REQ-57 | AC-15, AC-34 |
| REQ-58 | AC-14 |
| REQ-59 | AC-16 |
| REQ-60 | AC-35 |
| REQ-61 | AC-12 |
| REQ-62 | AC-12 |
| REQ-63 | AC-36 |
| REQ-72 | AC-37 |
| REQ-81 | AC-43 |
| REQ-86 | AC-12 |

Every AC names at least one REQ; AC-34 and AC-37 are release gates outside implementation acceptance.

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Frozen validator and source guard | Implementation blocked by fingerprint failures | High | Standalone suites; re-pinning procedure; no new `check` lines |
| Identity ledger line pins | Validator fails after USAGE or analysis edits | High | Append-only provenance lines; ledger rows updated in the same change |
| Publishing the `flat` reference result | Later experiments on `flat` may be contaminated | Low | Spec 012 treats `flat` as `tuning` (`published: true`; a holdout task on it is rejected, its REQ-50) |
| Full validator takes 34–52 minutes (`.ai/context/runbook.md:28`) | Slow release check | High | Accepted; release check runs once per candidate |
| Dry-run behaviour of agents is untestable offline | A workflow could still write | Medium | Contract check (AC-12); a golden case can cover it later (spec 012) |

## Assumptions

- A-01 | Language | Resolved: English spec; the Russian text stays in history at `060ce6d`, translated under Source | Source: `rules/contract-language.md`; `.ai/principles/coding.md:11` | Reversible: yes
- A-24 | README length | Resolved: at most 60 lines | Source: `scripts/validate-contracts.sh:4855-4856` (existing, frozen expression) is stricter than and satisfies original REQ-10's 120 | Reversible: yes
- A-25 | Clone URL in README | Resolved: not in README; link to USAGE section 4 | Source: identity ledger (`.ai/tasks/completed/task-002-git-source-of-truth/state.md:184-208`) | Reversible: yes
- A-26 | `CONTRIBUTING.md` location | Resolved: `docs/CONTRIBUTING.md` | Source: `.ai/principles/coding.md:90-111` | Reversible: yes
- A-27 | Russian originals (ADR-0009 Decision 6 "kept alongside" vs `rules/contract-language.md`) | Resolved: originals stay byte-exact in history at pinned blobs; each translation names its blob; no Russian text is written to the tree; names keep `.ru.md` | Source: `rules/contract-language.md` and `.ai/principles/coding.md:11` (principles precede ADRs); delivered state `docs/README.md:35-37`; ledger and legend checks pin the names | Reversible: yes (Q-02 resolved 2026-11-14: owner accepted, D-02; ADR at delivery)
- A-28 | CI for required status checks | Resolved 2026-11-14 (supersedes the earlier "not created"): this spec creates one offline workflow, REQ-81; RC-13 is `blocked` only while the workflow or the required-check setting is missing | Source: owner decision D-03 (Q-03); spec 012 Out of Scope and A-24 (that spec creates none); G6 | Reversible: yes
- A-29 | Example source | Resolved: spec 012 `flat` reference workspace for `spec-run`, labelled as not a model run | Source: original REQ-11; spec 012 DM-1; `.ai/specs/README.md` → "Shared acceptance gates" (G6, no paid runs) | Reversible: yes
- A-30 | Test location | Resolved: standalone `scripts/check-install.py` and `scripts/check-public-readiness.py`, not registered in the validator | Source: ADR-0019 Decision 3; spec 021 Scope item 8 | Reversible: yes
- A-31 | Validator edits | Resolved: bodies only, outside the pinned region, expressions untouched, then re-pin | Source: `tests/fixtures/validator-runtime/oracle.py:160-252`; ADR-0020 Decision 2 | Superseded for the separate release-preparation commit by REQ-72 | Reversible: yes
- A-32 | Remote-setting verification | Resolved: manual items with read-only commands; `release-check.sh` stays offline | Source: original REQ-03, REQ-16; G6 | Reversible: yes
- A-33 | 15-minute onboarding target | Resolved: measured and recorded as `met`/`not met`; not a pass/fail gate of this spec | Source: original §1 ("target") and §6 (record blocking dependencies) | Reversible: yes
- A-34 | Optional-feature document | Resolved: `docs/OPTIONAL-FEATURES.md` with nine required rows | Source: `.ai/principles/coding.md:90-100`; original §6 paragraph 3 | Reversible: yes
- A-35 | Cost vocabulary | Resolved: five labels | Source: original REQ-02; `.ai/specs/README.md` → "Shared acceptance gates" (G8) | Reversible: yes
- A-36 | Where the dry-run contract lives | Resolved: a new on-demand rule `rules/contract-dry-run.md`, not an always-on rule; telemetry exception as in `/spec-run` | Source: P6 (`.ai/principles/architecture.md`, one canonical statement; finite always-on budget); spec 011 rule kinds (ADR-0009 Decision 3); `workflows/spec-run.md:14-18,101-104` | Reversible: yes
- A-37 | Feature size | Resolved: two parts with an explicit boundary; superseded 2026-11-16 by the split into spec 022 and this spec | Source: readiness check 13; original §8 order | Reversible: yes
- A-41 | Old repository URLs in this spec | Resolved: replaced by repository paths and the pinned commit; the identity-ledger row for this file was removed at `e3ba41a` (done) | Source: precedent of the 2026-11-13 state-tool refinement (`.ai/memory/progress.md:128`) | Reversible: yes
- A-43 | Copyright holder and third-party rights (2026-11-14) | Resolved: the implementer never chooses a holder; the holder line is supplied by the owner at the REQ-72 gate, after the owner confirms no third party holds rights (D-01) | Source: owner decision D-01 (Q-01); ADR-0009 Decision 1 | Reversible: no once published under a licence
- A-44 | What CI provisions (2026-11-14) | Resolved: Bash, Git, jq, flock, Python 3.12 and pytest under the scheduled full-validator and pull-request job split | Source: `.ai/context/runbook.md:28-43`; `docs/GOLDEN-RUNS.md:26-44`; D-04 | Reversible: yes
- A-53 | Canonical preview placement | Resolved: apply the rule to `/discovery` and exercise adapter-discovered `rule-contract-dry-run` globally and in linked projects | Source: migration audit → Superseded checks; 022 → Relationship to spec 011's deployment engine | Reversible: yes
- A-54 | Offline CI baseline | Resolved: the shipped 012 suite runs in PR CI with the historical absence guard; standalone migration checks join RC-06; keep the full validator scheduled | Source: D-03, D-04; `.ai/context/runbook.md:28-43`; `docs/GOLDEN-RUNS.md:26-39` | Reversible: yes
- A-55 | Isolation and retry | Resolved: run all suites against a pinned clean Git snapshot with caller configuration and credentials excluded | Source: REQ-19; `scripts/validate-contracts.sh:375-460`; smallest reversible isolation | Reversible: yes
- A-56 | Prerequisite contracts | Resolved: consume 021's outputs and 022's installed/profile interfaces after integration; document staged sync separately | Source: 021 → Contracts & Interfaces; 022 → Command lines | Reversible: yes

- A-57 | Record identity and collisions | Resolved: key evidence by candidate commit and preserve older reports when date/version repeats | Source: architecture P1 and P2; REQ-57 and REQ-59 | Reversible: yes

- A-58 | Preview precedence | Resolved: use a terminal pre-guard branch; record authenticated and other unavailable evidence as uncertain | Source: REQ-13; `workflows/spec-run.md:108-115`; `workflows/discovery.md:51-67`; `workflows/bugfix.md:16-28` | Reversible: yes
- A-59 | Release evidence | Resolved: bind owner evidence to version and holder, require main provenance and recheck the exact tag target | Source: D-01; REQ-17, REQ-59 and REQ-72; architecture P1 and P2 | Reversible: yes
- A-60 | Rebuild provenance | Resolved: compare precise example paths and bytes at recorded and current source revisions | Source: REQ-55; `scripts/golden_cases.py:681-697` | Reversible: yes

## Decisions

Owner decisions of 2026-11-14 (the refinement itself ran in autonomous mode; these three answered Q-01–Q-03):

- D-01 | The copyright holder is whoever legally owns the code, by default the owner personally under the name in the repository's git authorship; the owner first confirms that no employer or other third party holds rights; the holder line is supplied by the owner at the REQ-72 release gate, never invented by the implementer | Overrides: none | Rationale: a legal question, not a technical one; rights cannot be repaired after publication under a licence | Follow-up: REQ-72, AC-37, A-43; RC-14 stays owner-gated
- D-02 | The Russian originals stay only in git history; each English translation ends with a line naming the original's pinned commit and blob; Russian text does not return to the tree | Overrides: ADR-0009 Decision 6, literal wording ("Russian originals kept with English translations alongside") | Rationale: the language rule forbids non-English text in project files, and a pinned reference keeps the original recoverable | Follow-up: an ADR, or a note appended through the ADR process, records the departure from ADR-0009 Decision 6 (delivery record, Notes); REQ-58 and A-27 unchanged
- D-03 | Spec 023, Part B, creates the CI that required status checks need, as an explicit requirement and not a separate spec; minimum: one offline workflow running the validator and the standalone offline suites, no paid run, no secrets | Overrides: A-28 as first written, and the earlier Out of Scope entry that no spec owns CI (spec 012 keeps its own exclusion) | Rationale: a required status check needs a workflow that produces it, and gate G6 forbids paid runs in default CI | Follow-up: REQ-81, AC-43, RC-13 and REQ-16 updated (the Part B of that date is this spec); spec 012's Out of Scope and A-24 wording should cite REQ-81 (Notes)
- D-04 | The required check `offline-checks` runs the fast offline subset (RC-03–RC-06 and the guarded golden-run suite); the full validator (RC-02) runs in the scheduled job `full-validator` of the same workflow and in the release checklist | Overrides: REQ-81 and A-44 as first written (full validator inside the required check) | Rationale: the full validator takes 34–52 minutes, too slow for every pull request; a weekly full run plus the release gate keeps it enforced | Follow-up: REQ-81, AC-43, A-44 updated; RC-02 stays a release-candidate item

## Clarifications

Autonomous refinement: no questions were asked before 2026-11-14.

### Session 2026-11-14

- Q: What exact copyright-holder wording does the owner want in `LICENSE` (Q-01)? → A: The holder is whoever legally owns the code, by default the owner personally under the name in the repository's git authorship; the owner first confirms that no employer or other third party holds rights (D-01).
- Q: Does the owner accept keeping the Russian originals only in history at pinned blobs (Q-02)? → A: Yes; each translation ends with a line naming the original's commit and blob, and the Russian text does not return to the tree; this departs from the literal wording of ADR-0009 Decision 6 and is recorded by an ADR or an ADR-process note (D-02).
- Q: Which specification creates the CI that required status checks need (Q-03)? → A: This spec, Part B, as REQ-81, with no separate spec; offline only, no paid run, no secrets (D-03).

### Session 2026-11-16

- N/A — autonomous refinement after the split; no question was asked. Resolved gaps are folded
  into REQ-14, REQ-19, REQ-81, REQ-86 (new), Q-07 and the Data Model rules.

### Session 2026-12-02

- N/A — autonomous in-place reconciliation. No question was asked. A-53–A-60
  record decisions derived from current and planned interfaces.

## Open Questions

- Q-01 | non-blocker | What exact copyright-holder wording does the owner want in `LICENSE`?
  Impact: RC-14 and AC-37 stay open; implementation proceeds (ADR-0009 Decision 1; spec 002
  Change Log). Resolved 2026-11-14: the holder is whoever legally owns the code, by default
  the owner personally under the name in the repository's git authorship, after the owner
  confirms that no third party holds rights; the owner supplies the holder line at the
  REQ-72 gate (D-01). RC-14 and AC-37 remain owner gates.
- Q-02 | non-blocker | Does the owner accept keeping the Russian originals in history at
  pinned blobs (A-27) instead of restoring them beside the translations? Impact: if not,
  two files are restored and the identity ledger, legend check and language rule need an
  exception. Resolved 2026-11-14: accepted; originals stay only in history, each translation
  names the pinned commit and blob; an ADR or ADR-process note records the departure from
  ADR-0009 Decision 6 (D-02).
- Q-03 | non-blocker | Which specification owns CI configuration for required status checks?
  Impact: RC-13 is `blocked` until one exists. Resolved 2026-11-14: this spec, Part B, REQ-81
  (D-03); RC-13 becomes satisfiable once the owner requires the `offline-checks` status check.
- Q-05 | resolved 2026-11-16 | Should the roadmap index list Part A and Part B as separate entries
  (21 and 21b)? Impact: Discovery runs two tasks either way. Resolved: the owner split the
  specification; the roadmap lists spec 022 and this spec as separate entries.
- Q-07 | resolved | The adapter-based checks expand over rules and verify
  installed and linked bytes. REQ-86 adds a canonical on-demand file without
  changing their expressions. Spec 022 owns the installer-entry-point migration.
  See the audit's [Superseded checks](../../../docs/audits/2026-11-25-rule-migration-map.md#superseded-checks).

No open implementation question remains. Owner wording, release authorization, remote
settings, onboarding measurements and any live golden-run evidence are release inputs.

## Notes

- **Delivery prerequisites.** 011 and 012 are archived and their instruction and
  offline contracts are shipped. Integrate [021's generator](021-generated-reference-docs.md#contracts--interfaces)
  and [022's installer and staged sync](022-public-installer-and-profiles.md#command-lines)
  before verifying 023's implementation. Their integration is a roadmap dependency.
- Nonbinding subtask grouping: (1) public materials and translation provenance,
  (2) fixture example, (3) workflow preview and reference refresh, (4) offline
  release verification and record validators, (5) offline CI.
- Apply shared acceptance gates G1–G8 ([roadmap](../README.md#shared-acceptance-gates)).
  Deterministic fixtures establish implementation acceptance. Actual onboarding,
  remote protection, separately authorized golden-run evidence and the first
  candidate report remain release gates.
- Record D-02 through the ADR process. The pinned originals remain in history.

## Change Log

### 2026-11-06 — implementation/state reconciliation

- Owner-authorized source review at `23bded3d96d9c562d16eb7e90285414f4412ac79`: record delivered scope, remaining obligations, and verification limits in the Implementation review above. Preserve requirement/acceptance identifiers and historical decisions; repair current local references where needed.

### 2026-11-13 — English refinement

- Rewritten in English. REQ-01–REQ-17 and AC-01–AC-16 keep their subjects; bundled
  behaviours split into REQ-18–REQ-64 and AC-17–AC-37. Original §4–§6 contracts made
  concrete (manifest, journal, plan, classification, recovery, profile three-way rules,
  markers). README limit aligned with the existing 60-line check; `CONTRIBUTING.md` placed
  under `docs/`; old repository URLs replaced by repository paths.
- Same day, review loop: an independent Devil's Advocate review (4 rounds: 54, 83, 92,
  99/100) added REQ-65–REQ-78 and AC-38–AC-40, defined the relationship to spec 011's
  `deploy-skills.py`, the release sequence, retired targets, adopted-edit backups and
  uninstall roll-forward; spec 012's offline suite is referenced as
  `python3 -I tests/golden-runs.py`.

### 2026-11-14 — reconciliation with refined peer specs

- Spec 011: Q-05 recorded as resolved; the relationship section now states 011's engine as the
  interim state, maps each preserved contract of 011's Notes → Relationship to spec 022 to a
  requirement, and lists the explicit changes with reasons. Added REQ-79 (leftover skills,
  reported by the installer through `deployment-set`'s `leftover_candidates`; A-42) and REQ-80
  (registry, lock and project-pass boundaries), AC-41, AC-42 and the plan field `leftover`.
  Q-06 now cites 011's DM-9, REQ-51, REQ-52 and A-02 and records that the precondition is met
  by 011's text for the mechanism only; the closed `requirement` set must be extended by Part A.
  The dry-run rule's name, kind, load value, absence of a name-map row and the 700-word limit
  of spec 013 REQ-01 are stated; its declaration in the workflows' `loads` is a `mandatory`
  section entry. Spec 011's REQ-57 is the leftover requirement; this spec's REQ-57 is the
  onboarding measurement and is unchanged.
- Spec 012: the example's run-log summary takes only the deterministic event fields; REQ-55's
  comparison covers workspace files only; `flat` is `tuning` with `published: true`
  (012 REQ-49, REQ-50). The offline check stays `python3 -I tests/golden-runs.py` (REQ-16, RC-07).
- Spec 021: the gate command and `--profile` output are 021's; the gate's position in `sync.sh`
  after this spec is this spec's (REQ-64; 021 REQ-22, A-48). Spec 013's meter gate is kept next
  to it.
- Spec 013: citations updated to REQ-02, DM-1, DM-3, REQ-12, REQ-19. No tiering interaction with
  the 60-line `README.md` limit (the meter covers rules, workflows and always-on bodies).
- Open questions Q-01, Q-02 and Q-03 are unchanged.
- 2026-11-14 — independent final review: `--adopt` of a `user-modified` target uses the adopted-edit backup (REQ-23); closed-set values `spec-023 REQ-NN` under 011 REQ-69 (Q-06, REQ-72); RC-07 maps a missing-pytest exit 3 to `not-verified`; README and repository citations corrected.

### 2026-11-14 — owner decisions recorded

- D-01–D-03 recorded under Decisions with a Clarifications session; Q-01, Q-02 and Q-03
  marked resolved (ids and text kept). REQ-72 and AC-37 carry the holder rule (owner supplies
  the line at the release gate after confirming third-party rights). A-27 resolved, A-28
  superseded, A-43 and A-44 appended. Added REQ-81 (offline CI workflow, Part B), AC-43,
  Traceability row, Scope item 13, split-boundary membership; REQ-16, RC-13, Out of Scope and
  Notes updated; the Part B ADR also records the departure from ADR-0009 Decision 6.

### 2026-11-16 — split into spec 022 and this spec

- Part A (installer and profiles: REQ-03–REQ-09, REQ-18, REQ-20–REQ-53, REQ-64–REQ-71,
  REQ-73–REQ-80; AC-02–AC-08, AC-17, AC-19–AC-33, AC-38–AC-42; A-02–A-23, A-38–A-40, A-42;
  Q-04, Q-06; their Context, Data Model, Contracts, Edge Cases and Risks) moved to
  `.ai/specs/022-public-installer-and-profiles.md` without renumbering. This file keeps
  Part B, the Source history and this Change Log. Q-05 resolved by the split; Q-07 added for
  the inventory entry REQ-61 needs; A-37 marked superseded.
- Same day, `/spec-draft --auto-mode` review loop with an independent critic (4 rounds: 68, 90,
  94, 99/100): new REQ-86 (the new rule file is deployed like every other rule; no check
  expression changes); Q-07 restated; AC-16 made state-relative; REQ-81's triggers, permissions
  and per-job conditions specified; literal RC commands; the release-check pattern resolution,
  candidate-commit definition, validator wrapper seam, optional-feature state rule with owning
  specifications, repository path-token rule, `## Platform support` and the USAGE backup text
  added; the first real candidate report placed after merge as a release gate.

### 2026-12-02 — public readiness reconciliation

- Reconciled canonical instruction and deployed skill names, independent golden-run
  fixtures and CI, and the 021 and 022 prerequisite interfaces. Preserved legacy
  requirement, acceptance and decision identifiers and the original Source.

## Readiness Checklist

Reviewed on 2026-12-02 in autonomous refinement mode.

| # | Check | Result |
|---|---|---|
| 1 | Goal is one domain-language outcome paragraph | PASS — describes onboarding, public materials, offline CI and release verification |
| 2 | Out of Scope names concrete exclusions | PASS — identifies the owner actions, paid runs, installer and reference boundaries |
| 3 | Stable EARS requirement identities | PASS — 24 preserved requirement IDs with observable behaviors |
| 4 | Requirements and acceptance criteria trace both ways | PASS — all 24 requirements and 15 criteria map in both directions |
| 5 | Acceptance criteria are observable before implementation | PASS — deterministic fixtures exercise each implementation contract and release-record validator |
| 6 | Non-functional targets are measurable or justified N/A | PASS — verifies offline subprocesses and isolation; onboarding time is a recorded target |
| 7 | Data and interface contracts are specified | PASS — defines output, paths, provenance, evidence, statuses, exit codes and preview decisions |
| 8 | Errors, boundaries and concurrency are addressed | PASS — covers missing inputs, concurrent checkout changes, interruption and record collisions |
| 9 | Ambiguities are resolved or recorded | PASS — preserves prior resolutions and records current assumptions A-53–A-60 |
| 10 | No blocker question remains | PASS — implementation prerequisites and genuine release inputs are identified |
| 11 | Existing-code claims have verified citations | PASS — checked the shipped entry points, migration evidence and offline fixture anchors at `a91f627` |
| 12 | Terminology matches the project domain | PASS — uses the migrated command and adapter names and the installer and generator peer contracts |
| 13 | Scope is feature-sized | PASS — five plausible implementation subtasks in Notes |
| 14 | Devil's Advocate review passed | PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none |

**Verdict: READY FOR DEVELOPMENT (14/14).** Implementation depends on delivery of
specs 021 and 022. Actual onboarding, remote policy verification, owner authorization,
tagging and publication remain release activities. Review the specification before
implementation. Automated readiness does not constitute sign-off.
