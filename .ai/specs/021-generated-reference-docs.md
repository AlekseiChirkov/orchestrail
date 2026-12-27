# 021. Reproducible generation of reference documents and always-on instructions

> **Status on 2026-12-27.** Planned. The prerequisites for generation have shipped in
> [011](completed/011-model-only-harnesses-and-rule-naming.md) and
> [013](completed/013-context-tiering.md). The generator is the next dependency for 022.

## Source

- **Origin:** owner decision, ADR-0009 Decision 6 (2026-09-17),
  `.ai/adr/0009-task-unknown-roadmap-decisions-2026-09.md:233-235`: "Generated docs
  (spec 021): separate files under `docs/reference/`, linked from `USAGE.md`; always-on
  files generated from a core body plus per-harness header template; generator in Python."
  The same decision allows Python 3 for optional tools such as generators (`:243-244`).
- **Previous revision:** 2026-10-28, written in Russian. Its goal statement, translated
  from Russian (spec 021, revision 2026-10-28, §1): "The goal is to obtain the references of
  commands, rules and states, and the always-on instructions of both supported harnesses,
  from single canonical sources. Identical input bytes must yield identical output bytes;
  a stale generation must be detected before installation." The Russian text, including
  REQ-01–REQ-15 and AC-01–AC-12, is retrievable from git history of this file at
  `060ce6dbc7116002ac5e6cd47981cfd3c13d60ff`. Every identifier is preserved below; the
  requirements are restated in English and refined.
- **Roadmap position:** `.ai/specs/README.md` → "Dependency order" — order 15, prerequisites 09 and 11,
  disposition "Render metadata without inlining optional context".
- **This revision:** 2026-11-13, refined in place under `/spec-draft --auto-mode` with the
  owner's authorization to replace the file. No human questions were asked; every
  resolved gap is recorded under Assumptions with its source.

### Implementation review — 2026-11-06 (preserved)

- **Disposition:** Planned; limited assembly already exists.
- **Verified source scope:** main at `23bded3d96d9c562d16eb7e90285414f4412ac79`; owner-authorized specification/state reconciliation on 2026-11-06.
- **Delivered evidence:** Sync assembles existing global instruction templates and appends harness capability declarations.
- **Outstanding scope and limits:** The bin/gen-docs.py generator, full workflow metadata schema, generated reference set, reproducible provenance, and stale-output check mode are not delivered.
- **Sources:** [`scripts/sync.sh`](../../scripts/sync.sh), [`templates/codex-global-AGENTS.md`](https://github.com/AlekseiChirkov/orchestrail/blob/61845ecb147fa4e41cfdf241216114d85ea35c55/templates/codex-global-AGENTS.md), [`harness/claude/capabilities.md`](../../harness/claude/capabilities.md), [`harness/codex/capabilities.md`](../../harness/codex/capabilities.md).
- Existing requirement and acceptance identifiers remain binding. Source inspection and historical validation records do not constitute a fresh full-suite or deployed-environment certification.

## Context & Problem

Verified at `a91f627` on 2026-12-02. The dependency numbers preserved under Source
predate renumbering. The current roadmap names 011 and 013 (`.ai/specs/README.md:133`).

- Both phases of the instruction migration are integrated (`.ai/specs/README.md:117-118`).
  ADR-0029 Decisions 1–3 establish adapter-declared targets, canonical names and standalone
  instruction verification. The migration audit records the authoritative rule sections
  and their consumers (`docs/audits/2026-11-25-rule-migration-map.md:118-137`). The current
  linter defines the canonical kinds, load modes, workflow phases and scalar step grammar
  (`scripts/lint-instructions.py:15-39`), and rejects unregistered metadata keys
  (`scripts/lint-instructions.py:719-748`). Runnable source examples include the finalization
  phase (`workflows/finalization.md:1-8`) and the canonical caller and invocation lines
  (`workflows/atomic-execution-tests.md:1-8`).
- `scripts/sync.sh:48-69` checks Python, performs read-only stage target validation when
  requested, then runs contract validation and three finalization checks. It prepares
  the stage or invokes native hook installation and legacy reporting before delegating
  deployment (`scripts/sync.sh:71-95`). The engine reads `always-on.md` and
  `capabilities.md` separately and adds one installation record
  (`scripts/deploy-skills.py:547-552`). The destination comes from each adapter
  (`harness/claude/deploy.env:1-3`, `harness/codex/deploy.env:1-2`). The run-log contract
  uses the declaration and installation result at runtime (`rules/contract-run-log.md:117-124`).
- Canonical capability records and a behaviour table are already present
  (`harness/claude/capabilities.md:106-142`, `harness/codex/capabilities.md:17-53`,
  `rules/contract-phases.md:362-377`). Static declaration and the runtime dispatch check
  have separate meanings (`rules/contract-phases.md:364-369`). The linter already
  excludes one exact declaration occurrence from its body word count
  (`scripts/lint-instructions.py:956-961`).
- `rules/contract-phases.md:158-319` owns the canonical status section. General phase
  states and the plan column still need anchored lines (`:167-174`, `:306-316`). The
  existing finalization status anchor belongs to its distinct section (`:320-329`).
  Two anchored leaf vocabularies are repeated with identical values in
  `rules/contract-state-files.md:231-232`. `docs/USAGE.md:532-605`, `:775-851` and
  `:862-905` repeat command, rule, workflow and status material. The `reviewed` plan
  status wording in `docs/USAGE.md:871` differs from `rules/contract-phases.md:313`.
- The migration uses schema 2 for scoped changes to the frozen validation inventory
  (`tests/validator-runtime-oracle.py:71-74,191-192`,
  `tests/fixtures/validator-runtime/inventory-amendment.json:10362`). The validator
  already points its global instruction checks at the harness paths
  (`scripts/validate-contracts.sh:1172-1183`). A comparable standalone tool keeps
  audited content separate from its generated region (`scripts/README.md:25-26`).
- The roadmap schedules this generator after the delivered migration and planned
  context tiering (`.ai/specs/README.md:125,133-135`). The context-tiering spec defines
  `loads` schema version 1 and the separate preflight meter (`.ai/specs/completed/013-context-tiering.md:421-468,855-865`),
  with a planned handover of always-on counting when the declaration becomes embedded
  (`.ai/specs/completed/013-context-tiering.md:928-931`).

The operating manual can drift from canonical workflow and rule data. Sync consumes
assembled instructions without a freshness proof for the source checkout. This delivery
generates reproducible references and source instructions and checks them before deployment.

## Goal

Maintainers get the command, rule and status references, the harness capability matrix and
the always-on instruction file of each supported harness from one deterministic generator
that reads only canonical sources, so that identical inputs always produce identical bytes,
sync preflight stops deployment when it detects stale, missing or hand-edited derived files,
and the operating manual links to the generated references instead of keeping
hand-made copies.

## Scope

1. `scripts/gen-docs.py`: a standard-library Python 3.11+ generator with `--check`,
   `--write [--force]` and `--profile <name>` modes and an optional `--root <dir>`.
2. The workflow metadata fields `reads`, `writes` and `called_by` (schema, validation and
   their population in every `workflows/*.md`).
3. Generated outputs: `docs/reference/commands.md`, `docs/reference/rules.md`,
   `docs/reference/statuses.md`, `docs/harness-matrix.md`, `harness/<name>/always-on.md`
   for every harness directory, and the provenance manifest `docs/reference/manifest.json`.
4. New always-on sources: `templates/always-on-core.md` (shared body) and
   `harness/<name>/always-on-header.md` (harness-specific part), created by splitting
   the delivered `harness/<name>/always-on.md` bodies and preserving their instructions.
5. Two new anchored vocabulary lines in the canonical status-formats section (phase
   statuses and `plan.md` statuses) so that every task-state vocabulary is machine-readable.
6. Safe publication: validation before writing, a write lock, atomic per-file replacement,
   a recovery journal, ownership protection of hand-edited outputs.
7. Deployment preflight in `scripts/sync.sh` and the byte assembly change in
   `scripts/deploy-skills.py`, with the isolated fixture and inventory maintenance specified
   under Contracts → Deployment contract.
8. A standalone acceptance suite `scripts/check-gen-docs.py`, outside the frozen validator
   inventory (ADR-0019 Decision 3 precedent). `scripts/validate-contracts.sh` is not
   changed.
9. `docs/USAGE.md`: replace the duplicated reference tables and vocabulary lines with links.
10. Delivery records: `.gitignore` lines for auxiliary files, two `scripts/README.md` rows,
    `docs/README.md` index entries, the `.ai/principles/coding.md → ### Documentation`
    update, `.ai/memory/architecture.md`, and one ADR recording the decisions marked
    "ADR at delivery" under Assumptions.
11. In the same change that embeds the capability declaration in `always-on.md` (added
    2026-11-14): spec 013's meter (`scripts/measure-context.sh`) counts
    `harness/<h>/always-on.md` alone as the harness part of its always-on set and no longer
    adds `harness/<h>/capabilities.md`; the "Always-on set" definition that spec 013 places
    in `.ai/principles/domain.md` (its REQ-21) is updated to match, with a meter fixture
    (REQ-50). Update the existing Always-on body row (`.ai/principles/domain.md:38`) to
    distinguish the counted body, embedded declaration and installation record. Spec 013 agrees with this allocation: its A-11 and the always-on composition
    paragraph in its Contracts → Graph resolution state that the meter counts the generated
    `always-on.md` alone "from spec 021's delivery", a change spec 021 makes (021 REQ-50); the
    meter is changed by this delivery, not by spec 013.
12. Registration of `reads`, `writes` and `called_by` with workflow-only block
    validation in `scripts/lint-instructions.py` (REQ-51).


## Out of Scope

- Renaming rules and workflows, rule metadata (`description`, `load`), workflow `phase` and
  `step`, the capability declaration format, `harness/<name>/deploy.env`, moving
  `workflows/PIPELINE.md` to `docs/PIPELINE.md`: owned by spec 011.
- The `loads` schema, its condition language, the context-load meter
  `scripts/measure-context.sh` (except the composition change of Scope item 11), the 300/700/6,000-word limits and `ref-<name>` deployment:
  owned by spec 013 (and 09 for the 300-word bootstrap limit).
- Profile files, the managed-fragment markers in project `CLAUDE.md`/`AGENTS.md`, merging
  with user content, `.ai/profile`, the public installer: owned by spec 022.
- Rendering status transitions or a transition engine; the run-log vocabulary
  (`rules/contract-run-log.md`, `scripts/log-step.sh`) and reviewer verdicts in `statuses.md`.
- Deduplicating `docs/PIPELINE.md` and the `principles/` and `templates/` role tables in
  `docs/USAGE.md` (§9 `principles/`, `templates/`).
- A structured JSON diagnostic report, a dry-run plan mode, a diff printer.
- Rewriting historical material: `.ai/tasks/completed/`, `.ai/specs/completed/`,
  `docs/audits/`, `docs/analysis/`, existing ADRs.
- Deploying to a real user home, running models or paid evaluations.
- Registering new checks in the frozen full-validator inventory (ADR-0029 Decision 3, Q-05).
- Verifying the stop condition of a call cycle (prose; REQ-20).

### Preconditions (checked at Discovery)

Use the integrated instruction migration as the baseline. Confirm that spec 013 has
delivered `loads` schema version 1 on every workflow, reference document deployment, and
the separate context-meter preflight before beginning implementation. Discovery can plan
against the published contracts while that predecessor remains scheduled. If the source
at implementation differs from those contracts, reconcile the affected interfaces before
generation. The generator reports missing required inputs or metadata with exit 2.

## Actors & Roles

| Actor | Allowed actions |
|---|---|
| Maintainer | Edits canonical sources; runs `--write` (and `--write --force` after reviewing a conflict); commits sources and outputs together |
| Sync (`scripts/sync.sh`) | Runs the validator (`scripts/sync.sh:61-65`) and the read-only preflight gates, then invokes the deployment engine. It never runs `--write` |
| Deployment engine (`scripts/deploy-skills.py`) | Installs generated always-on bytes plus one installation record at each adapter-declared target |
| Acceptance suite (`scripts/check-gen-docs.py`) | Run directly by maintainers and implementers; builds disposable fixture roots |
| Project installer (spec 022, `scripts/setup-new-project.sh`) | Calls `--profile <name>` and owns what it does with the bytes |
| Generator (`scripts/gen-docs.py`) | Reads inputs; writes only managed outputs, the manifest and its auxiliary files under `--write` |
| Implementer / reviewer | Builds and validates this spec; populates workflow metadata |

## Terminology

| Term | Definition | Source |
|---|---|---|
| Source root | The directory all input and output paths are relative to: `--root` or the parent of the directory holding `gen-docs.py` | This spec |
| Generation input | Canonical consumed bytes, extracted values, file name or membership as listed under Data Model → Inputs. The generator digest is recorded separately. Mode-specific manual and profile reads are outside the manifest | This spec |
| Managed output | A file the generator owns and writes: the four reference documents and every `harness/<name>/always-on.md` | This spec |
| Manifest | `docs/reference/manifest.json`; the last file written in a publication; lists the generator digest, inputs and managed outputs | This spec |
| Generation | The set of managed outputs plus the manifest produced by one `--write` | This spec |
| Publication | The `--write` step that replaces managed outputs on disk | This spec |
| Journal | `docs/reference/.gen-docs.journal.json`; exists only while a publication is incomplete | This spec |
| Owned file | A managed output path whose current bytes equal a digest the generator itself recorded (manifest or journal) | This spec |
| Edited output | A managed output whose bytes differ from both its expected bytes and its recorded digest | This spec |
| Orphaned output | A path listed in the current manifest's outputs that the current inputs no longer produce | This spec |
| Capability declaration | `harness/<name>/capabilities.md`; its facts and record syntax are defined by spec 011 DM-4, which adopted this spec's record form (A-32, A-45). Replaces the earlier phrase "capability table" | Spec 011; this spec |
| Capability record | A `name:`-started block of lines in a capability declaration (Data Model) | This spec |
| Leading caller list | The backticked commands at the start of a `Called by:` line (Data Model) | This spec |
| Retired harness | A former harness directory whose `deploy.env`, `capabilities.md` and header were deleted (spec 011 DM-5) | Spec 011 DM-5; this spec |
| Call cycle | A strongly connected component of the `called_by` graph with more than one workflow or a self-edge; distinct from a load cycle | This spec; spec 013 REQ-11 for load cycles |
| Installation record | The `## Current hook installation` section with `installation-result: <json>` appended by the engine at deploy time | `scripts/deploy-skills.py:547-552` |
| Always-on file | `harness/<name>/always-on.md`, deployed to the harness's `always_on_path` (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`) | Spec 011 REQ-35, DM-5; ADR-0009 Decision 2 |
| Always-on body | The always-on file without its embedded capability declaration: provenance line, header and shared core | Spec 011 REQ-54 and Terminology |
| Shared core | `templates/always-on-core.md` | This spec; ADR-0009 Decision 6 |
| Harness header | `harness/<name>/always-on-header.md` | This spec; ADR-0009 Decision 6 |
| Profile fragment | `profiles/<name>/always-on-fragment.md` | Spec 022 |
| Anchored vocabulary line | A `Status values for` line defining one vocabulary | `.ai/principles/coding.md:55-57` |
| Vocabulary namespace | The subject of one anchored line, with backticks removed | This spec |
| Word | Maximal non-empty run of non-whitespace Unicode characters in the whole UTF-8 text (Python `str.split()` with no argument) | Spec 011 DM-19; spec 013 A-09 |
| Workflow, Rule, Spec | As defined in `.ai/principles/domain.md:14,21,41` | Domain |

"Template" in this spec means a plain text file concatenated verbatim; it never has
placeholders or expansion.

## Requirements

Identifiers REQ-01–REQ-15 are the 2026-10-28 identifiers, restated in English; behaviours
that the earlier text bundled into one item were split into new identifiers, noted in
parentheses. "The generator" is `scripts/gen-docs.py`.

- **REQ-01 Lazy references.** THE generator SHALL compose each always-on file only from
  its provenance line, its harness header, the shared core and its capability declaration,
  and SHALL NOT insert the content of any other file into it.
- **REQ-02 Provenance.** WHEN `--write` completes successfully, THE generator SHALL leave a
  manifest whose fields match Data Model → Manifest, including the SHA-256 of every managed
  output and the digest of every manifest-tracked generation input.
- **REQ-03 Honest availability.** IF a capability declaration lacks a canonical capability
  key, THEN THE generator SHALL render that capability as `unknown` in the harness matrix.
- **REQ-04 Offline operation.** THE generator SHALL complete every mode without opening a
  network connection, invoking a model, or creating a subprocess.
- **REQ-05 Workflow metadata.** IF a workflow's front matter lacks any field listed under
  Data Model → Workflow metadata, THEN THE generator SHALL report `metadata-missing-field`
  once per missing field, naming the file and the field, and SHALL NOT substitute a default.
- **REQ-06 References.** WHEN `--write` runs on valid inputs, THE generator SHALL write
  `docs/reference/commands.md`, `docs/reference/rules.md`, `docs/reference/statuses.md`
  and `docs/harness-matrix.md` with the layouts under Contracts, listing every workflow
  in `commands.md` exactly once and every top-level rule in `rules.md` exactly once.
- **REQ-07 Always-on files.** WHEN `--write` runs on valid inputs, THE generator SHALL
  write `harness/<name>/always-on.md` for every harness directory, laid out as provenance
  line, harness header, shared core, capability declaration, with the capability
  declaration occurring exactly once.
- **REQ-08 Profiles.** WHEN invoked with `--profile <name>`, THE generator SHALL write the
  normalized bytes of `profiles/<name>/always-on-fragment.md` to standard output and SHALL
  NOT create, modify or delete any file.
- **REQ-09 Stale check.** WHEN invoked with `--check`, THE generator SHALL report every
  missing, stale, edited and orphaned managed output and a stale manifest, exit 1 if it
  reported any, and SHALL NOT create, modify or delete any file.
- **REQ-10 Counts.** THE generator SHALL state in `commands.md` the number of workflows and
  in `rules.md` the numbers of rules and reference documents, computed from the enumerated
  inputs, and SHALL NOT publish any count of validator checks.
- **REQ-11 Strict parsing.** IF front matter contains a duplicate key, an unknown key, a
  value of the wrong type, an unsupported `loads` schema version, or a rule file name
  without a kind prefix, THEN THE generator SHALL report the code listed under Contracts →
  Diagnostic codes and exit 2.
- **REQ-12 Validate before writing.** WHILE any input or rendered output fails
  validation, THE generator SHALL leave every managed output, the manifest and the journal
  unchanged.
- **REQ-13 Edit protection.** IF, during `--write` without `--force`, a managed output's
  current bytes differ from its expected bytes and the path is not an owned file, THEN THE
  generator SHALL report `ownership-conflict` for that path, exit 3 and modify no file
  other than creating the lock file.
- **REQ-14 Compatibility.** THE generator SHALL open every input read-only and SHALL NOT
  create, modify or delete any file other than managed outputs, the manifest, the lock
  file, the journal and its own temporary files.
- **REQ-15 Input safety.** IF an input path is a symbolic link, contains a `..` segment,
  resolves outside the source root, or does not exist, THEN THE generator SHALL report
  `unsafe-input-path` or `input-missing` and exit 2.
- **REQ-16 Manual without copies (split from REQ-06).** WHEN `--check` runs, THE generator
  SHALL report `usage-link-missing` for each generated reference that `docs/USAGE.md` does
  not link, and `usage-duplicate` for each duplicated line defined under Contracts →
  Manual duplication rule.
- **REQ-17 Size limit (split from REQ-01; aligned 2026-11-14).** IF the always-on body of a
  rendered always-on file — its provenance line, header and shared core joined as in the
  layout, without the embedded capability declaration — exceeds 1,200 words, THEN THE
  generator SHALL report `size-limit` with the word count and exit 1 (spec 011 REQ-54).
- **REQ-18 Single declaration on deployment (split from REQ-02).** WHEN sync deploys an
  always-on file, THE component that writes the harness's `always_on_path` (Contracts →
  Deployment contract) SHALL write the generated bytes of `harness/<name>/always-on.md`
  followed by exactly one installation record, and SHALL NOT append the capability
  declaration.
- **REQ-19 Core is not deployed (split from REQ-07).** THE deployment SHALL NOT deploy
  `templates/always-on-core.md` or any `harness/<name>/always-on-header.md` as a skill, a
  rule or a standalone file.
- **REQ-20 Structured fields only (split from REQ-03).** THE generator SHALL derive
  reference content only from the fields listed under Data Model and SHALL NOT derive any
  value from prose outside them.
- **REQ-21 Profiles stay out of global outputs (split from REQ-04).** WHILE running
  `--check` or `--write`, THE generator SHALL NOT read any path under `profiles/`.
- **REQ-22 Deployment gate (split from REQ-09).** WHEN the existing sync contract and
  finalization checks pass, THE sync script SHALL require a successful
  `python3 -I "$ROOT/scripts/gen-docs.py" --check --root "$ROOT"` before the context meter
  and deployment, using the failure response under Contracts → Deployment contract.
- **REQ-23 Missing targets (split from REQ-11; narrowed 2026-11-14).** IF a `called_by` name
  does not name an existing workflow, THEN THE generator SHALL report `missing-target` and
  exit 2. Existence of `loads` paths and sections is checked by spec 013's meter only
  (013 REQ-18, REQ-20; A-46).
- **REQ-24 Load cycles (split from REQ-11; restated 2026-11-14).** THE generator SHALL NOT
  traverse the `loads` graph; load-cycle detection over the whole load graph (workflows and
  top-level rules) is owned by spec 013's meter (013 REQ-11), which sync runs as its own gate
  step next to this one (013 REQ-08). The code `load-cycle` is withdrawn from this spec (A-46).
- **REQ-25 Call cycles (split from REQ-11).** WHEN the `called_by` relation contains a
  cycle, including a workflow naming itself, THE generator SHALL accept it and list it
  under `## Call cycles` in `commands.md` (Contracts → Output layouts), separately from
  load cycles.
- **REQ-26 Metadata is data (split from REQ-11).** THE generator SHALL treat metadata
  values and template text as literal data, without evaluating, executing, importing or
  expanding any part of them.
- **REQ-27 Atomic publication (split from REQ-12).** WHEN `--write` publishes, THE
  generator SHALL replace each changed managed output by renaming a fully written and
  flushed temporary file in the same directory, replace the manifest after every other
  output, and delete the journal last.
- **REQ-28 Recovery (split from REQ-12).** WHEN `--write` starts and a journal exists, THE
  generator SHALL treat every path whose current bytes match the journal's old or new
  digest for that path as owned, remove the temporary files the journal lists, and then
  perform a complete publication.
- **REQ-29 Forced regeneration (split from REQ-13).** WHERE `--force` is given with
  `--write`, THE generator SHALL replace edited outputs, delete edited orphaned outputs,
  and resolve a journal per Contracts → Publication algorithm step 4, printing one
  `forced <path>` line to standard error for each path it overrides.
- **REQ-30 Inputs changed during generation (split from REQ-15).** IF, after acquiring
  the write lock, the re-enumerated input identity or digest set differs from the set used
  for rendering, THEN THE generator SHALL report `input-changed` and exit 3.
- **REQ-31 Deterministic order (split from REQ-15).** THE generator SHALL produce output
  bytes that depend only on the generator digest and the generation input identities and
  consumed bytes or values,
  independent of directory enumeration order,
  locale, time zone, current working directory, `HOME` and `PYTHONHASHSEED`.
- **REQ-32 Single writer.** IF another process holds the write lock, THEN THE generator
  SHALL report `lock-held` and exit 3 without waiting, and SHALL NOT delete or take over the
  lock.
- **REQ-33 Status source.** THE generator SHALL render status vocabularies from the anchored
  lines in the canonical sections defined under Data Model → Anchored vocabulary lines.
- **REQ-34 Vocabulary agreement.** IF an anchored vocabulary line in any other
  `rules/*.md` file has the same subject but different values or order, THEN THE generator
  SHALL report `vocabulary-conflict` naming both locations and exit 2.
- **REQ-35 Caller agreement.** IF a workflow has a `Called by:` line and the set of
  workflow names in its leading caller list (Data Model → Leading caller list) differs
  from the workflow names in its `called_by` field, THEN THE generator SHALL report
  `metadata-conflict` and exit 2.
- **REQ-36 Invocation.** IF a workflow does not contain exactly one line matching
  `` ^Invocation: `(.+)`$ `` outside fenced code blocks, THEN THE generator SHALL report
  `invocation-missing` and exit 2.
- **REQ-37 Diagnostics.** THE generator SHALL print every diagnostic of the failing stage
  to standard error in the format under Contracts → Diagnostics, without truncation, and
  exit with that stage's code.
- **REQ-38 Idempotent write.** WHEN `--write` finds every managed output and the manifest
  equal to their expected bytes and no journal exists, THE generator SHALL write no file
  other than creating the lock file if absent, and exit 0.
- **REQ-39 Orphans.** WHEN `--write` finds an orphaned output, THE generator SHALL delete
  it if its bytes equal the digest recorded in the current manifest, and otherwise report
  `ownership-conflict` unless `--force` is given.
- **REQ-40 Adoption.** WHEN `--write` finds a managed output path that exists, has no
  recorded digest and equals its expected bytes, THE generator SHALL treat it as owned.
- **REQ-41 Incomplete publication on check.** IF `--check` finds a journal, THEN THE
  generator SHALL report `publication-incomplete` and exit 3.
- **REQ-42 Line-preserving split.** WHEN the delivery splits the hand-written
  `harness/<name>/always-on.md` into header and shared core, THE delivery SHALL preserve
  the multiset of non-empty lines per harness, allowing only the edit-location substitution
  specified under Data Model → Lifecycle and migration.
- **REQ-43 Command line.** IF the arguments name zero or several of `--check`, `--write`,
  `--profile`, give `--force` without `--write`, give an unknown option, or give a profile
  name not matching `^[a-z0-9]+(-[a-z0-9]+)*$`, THEN THE generator SHALL report `usage` and
  exit 2.
- **REQ-44 Runtime guard.** IF the interpreter is older than Python 3.11, THEN THE
  generator SHALL report `runtime-unavailable` and exit 3 before importing any module other
  than `sys`. The check is the module-level function
  `runtime_guard(version_info: tuple[int, ...]) -> int | None`, returning `3` after
  printing the diagnostic for versions below `(3, 11)` and `None` otherwise; the entry point
  calls it with `sys.version_info`.
- **REQ-45 Content checks keep passing.** THE delivery SHALL preserve the existing validator
  checks on each canonical `harness/<name>/always-on.md` path, with the migrated body text
  satisfying those checks under REQ-42 and the full-validator driver byte-identical.
- **REQ-46 Location grammar.** IF a `reads` or `writes` entry does not match Data Model →
  Location grammar, THEN THE generator SHALL report `metadata-invalid-value` naming the
  entry and exit 2.
- **REQ-47 Capability records.** IF a capability record violates Data Model → Capability
  declaration, THEN THE generator SHALL report `capability-schema` naming the file and
  line, and exit 2.
- **REQ-48 Behaviour availability (added 2026-11-14).** WHEN `--write` runs on valid inputs,
  THE generator SHALL render in `docs/harness-matrix.md` a `## Behaviours` section with one
  row per row of the spec 011 DM-4 behaviour table, marking a harness `available` only if
  every key in the row's `Requires` cell (a canonical key or an extension record name,
  spec 011 REQ-67) has a record with `state: yes` in that harness's declaration; a record
  with `state: no` or `state: unknown`, and an absent record, give `unavailable` (for
  example spec 018's `sub-agent-effort` record while its state is `unknown`).
- **REQ-49 Loads on rules (added 2026-11-14).** WHEN a top-level rule's front matter holds a
  `loads` block, THE generator SHALL parse it with the same grammar as a workflow's (spec 013
  DM-1, REQ-22; spec 011 DM-2 registered extension key) and SHALL NOT render it.
- **REQ-50 Declaration counted once (added 2026-11-14).** WHEN spec 013's meter computes a
  harness's always-on set after this delivery, THE meter SHALL count
  `harness/<h>/always-on.md` and SHALL NOT also count `harness/<h>/capabilities.md`, so the
  embedded capability declaration is counted exactly once.
- **REQ-51 Extension keys registered (added 2026-11-14).** THE instruction checker SHALL
  recognize and validate the three workflow-only extension keys using Data Model →
  Workflow metadata (spec 011 DM-2, DM-3).

## Data Model

### Inputs (new; read-only)

| Input | Consumed content | Hash scope in manifest |
|---|---|---|
| `workflows/*.md` (top level, regular files) | Front matter, the `Invocation:` line, the `Called by:` line if present | `extract` |
| `rules/*.md` (top level) | Front matter, parsed anchored vocabulary lines, attached canonical meaning tables and the behaviour rows under `rules/contract-phases.md → ## Capabilities` | `extract` |
| `rules/reference/*.md` (spec 013) | File name only | `extract` |
| `harness/<name>/deploy.env` | Existence and regular-file type select harness directories (spec 011 DM-5). The generator does not interpret deployment settings | `extract` |
| `harness/<name>/always-on-header.md` | Whole file | `file` |
| `templates/always-on-core.md` | Whole file | `file` |
| `harness/<name>/capabilities.md` | Whole file | `file` |
| `scripts/gen-docs.py` | Whole file (generator digest, not listed under `inputs`) | `file` |
| `profiles/<name>/always-on-fragment.md` | Whole file; `--profile` only; never in the manifest | — |
| `docs/USAGE.md` | Read by `--check` only for REQ-16; never in the manifest | — |

A harness directory is defined by spec 011 DM-5 (aligned 2026-11-14): a directory directly
under `harness/` whose name matches `^[a-z0-9]+(-[a-z0-9]+)*$` and that contains `deploy.env`.
Each harness directory must also contain `capabilities.md` (otherwise `adapter-incomplete`)
and `always-on-header.md` (otherwise `input-missing`); other files there are ignored. A
directory matching the name pattern that holds `capabilities.md` but no `deploy.env` is
`adapter-incomplete` (exit 2), the code spec 011 uses for the same condition. Hidden
directories, and a directory holding only an orphaned `always-on.md`, are not harnesses
and are not reported; such an `always-on.md` is still an orphan of this generator when the
manifest lists it (REQ-39). At least one harness directory must exist; otherwise
`input-missing` with location `harness/`. Retiring a harness means deleting its
`deploy.env`, `capabilities.md` and `always-on-header.md` (spec 011 DM-5); the next
`--write` deletes its owned `always-on.md`.

Every input whose content is consumed must be valid UTF-8 without a byte-order mark, a
carriage return or any of U+001C–U+001F (as spec 011 DM-19 and spec 013 A-09 require);
otherwise `input-encoding` (exit 2). Inputs are never normalized silently.

`extract` digest: SHA-256 of the UTF-8 bytes of
`json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))`, where
`record` is `{"front_matter": ..., "invocation": "...", "caller_names": [...]}` for a
workflow (`caller_names` is null when absent), `{"front_matter": ..., "vocabularies": [...],
"behaviours": [...]}` for a rule (empty arrays when absent), `{"name": "<filename>"}` for
a reference document, or `{"adapter_present": true}` for `deploy.env`. A vocabulary
record contains `section`, `subject`, `values` and `meanings` (ordered array of `[status,
meaning]` or empty). A behaviour record contains `behaviour` and `requires` (ordered key
array). Diagnostic line numbers are excluded. An edit that changes none of these values
leaves the digest unchanged. A `file` digest is SHA-256 of the file bytes.

### Workflow metadata (fields `reads`, `writes`, `called_by` new; others existing contracts)

| Field | Type | Owner | Rule |
|---|---|---|---|
| `description` | string | Spec 011 REQ-12/13 | Non-empty, single line |
| `phase` | token | Spec 011 REQ-13, DM-3 | One of DM-3's phases: `discovery`, `execution`, `validation`, `atomic-execution`, `atomic-validation`, `finalization`, `orchestrated`, `entry`, `utility` |
| `step` | string | Spec 011 REQ-13, DM-3 | Plain value matching `^[1-9][0-9]*(\.[1-9][0-9]*|[a-z])?$` (for example `1`, `2.5`, `4a`) or the JSON string `"-"` |
| `loads` | mapping | Spec 013 DM-1 | `schema_version` the generator supports: `1` |
| `reads` | list of strings | This spec | Required; `[]` means the workflow reads no canonical file; every entry matches Location grammar; possible reads of conditional branches included |
| `writes` | list of strings | This spec | Same as `reads`, for writes |
| `called_by` | list of strings | This spec | Required; each item is a workflow name (file stem in `workflows/`, no slash) or the literal `user` (direct invocation); no duplicates |

The front matter is delimited by a first line `---` and the next line `---`. Spec 011
DM-2/DM-3 define the top-level scalar grammar (stated compatible with this one) and spec 013
DM-1 the `loads` block grammar; the generator accepts exactly the following line grammar,
which reproduces both.
Every non-empty line inside the delimiters must match one rule; anything else is
`metadata-syntax`. Literal tabs, comments, anchors and multi-line scalars are
`metadata-syntax`. A comment marker is `#` at the start of an unquoted value or after a
space in unquoted text. Inside a JSON string, `#` is data. A suffix after the closing
quote violates the full-line grammar. The delivered linter makes the same distinction
(`scripts/lint-instructions.py:685-691`).
After JSON decoding, every metadata string, including each `loads.sections` item, must
encode as strict UTF-8 and contain no NUL or line-boundary character recognized by
`str.splitlines()`. A violation yields `metadata-invalid-value` with exit 2 before hashing
or rendering. This byte and line safety rule leaves heading-path validation with the meter.

- **Top-level scalar:** `<key>: <value>` at column 0, `<key>` matching `[a-z_]+`. A value
  starting with `"` is a JSON string parsed with `json.loads` (it must be the whole rest of
  the line). Otherwise the value is plain: the rest of the line with trailing spaces
  removed, non-empty, not starting with `'`, `[`, `{`, `|`, `>`, `&`, `*`, `!`, `%`, `@`
  or `` ` `` (spec 011 DM-2). `step` must match the DM-3 pattern above as a plain value, or be
  the JSON string `"-"`; any other `step` value is `metadata-invalid-value`.
  Colons inside a plain value are allowed (`description: Step 1 — check: verdict`).
- **`loads` block** (spec 013 DM-1), two-space indentation steps:

  ```yaml
  loads:
    schema_version: 1
    mandatory:
      - path: rules/contract-example.md
        sections: ["## Safety rails"]
    conditional:
      - condition_id: composite_task
        condition: "leaf.type == composite"
        path: rules/reference/example.md
        sections: ["## Integration"]
        on_unknown: load
  ```

  The block grammar and field table are spec 013 DM-1's (aligned 2026-11-14): `loads:`
  alone on its line; at indent 2 only `schema_version` (required, only `1`), `mandatory`
  (required, may be `[]`) and `conditional` (optional, absent equals `[]`); a list is `[]`
  on the key's line or items at indent 4 starting `- <key>: <value>` with further keys of
  the same item at indent 6. Inside the block a plain value matches `[A-Za-z0-9_./-]+`
  (narrower than top-level scalars, as DM-1 requires); a value starting with `"` is a JSON
  string that is the whole rest of the line; `sections`, when present, is a one-line non-empty
  JSON array of strings, rendered verbatim; the generator checks only that form, and
  whether each string is a valid heading path (`["## Safety rails"]`) is spec 013's check
  (013 REQ-18). Item keys, field
  rules other than heading-path validity (`path` grammar, `condition_id` pattern,
  `on_unknown` only `load`) and the
  merging of duplicate paths are DM-1's. The generator maps DM-1 violations to its own
  codes: subset violation → `metadata-syntax`, unknown key → `metadata-unknown-field`,
  repeated key → `metadata-duplicate-key`, absent required key →
  `metadata-missing-field`, field-rule violation → `metadata-invalid-value`,
  `schema_version` other than `1` → `unsupported-schema-version`, all exit 2. The meter
  reports the same defects as findings with exit 1 (013 A-13); the difference is
  intentional, because the generator refuses to render while the meter measures. The
  generator does not resolve paths or sections, evaluate conditions against the 013 DM-2
  registry, or detect cycles (REQ-23, REQ-24).
- **List fields** `reads`, `writes`, `called_by` use exactly one of two forms:

```yaml
reads: []
writes:
  - "<task-dir>/state.md → ## Subtask Progress"
  - "code"
called_by:
  - "atomic-execution"
```

Each block item is two spaces, `- `, and one JSON double-quoted string parsed with
`json.loads`. A list field whose value on its own line is anything other than `[]` or
empty (for example `reads: "x"` or `reads: x`) has the wrong type and is
`metadata-invalid-value`; a malformed item line (flow list with items, unquoted item,
wrong indentation) is `metadata-syntax`. Any key outside the table is
`metadata-unknown-field`; a repeated key is `metadata-duplicate-key`; a wrong type is
`metadata-invalid-value`. Missing keys are `metadata-missing-field`, one diagnostic per key,
so a workflow carrying only 011's fields receives an exact migration list.

### Location grammar (new)

A `reads`/`writes` entry is `<location>` optionally followed by one or more section
segments ` → ## <heading>` or ` → ### <heading>` (cross-reference syntax of
`.ai/principles/coding.md:61-64`; `→` is U+2192 with one space on each side).

`<location>` is one of:

- an area token: `code` (production source of the consumer project), `tests` (its test
  files), `git` (its refs, branches and commits), `run-log` (the central run log written
  through `scripts/log-step.sh`);
- a path relative to the consumer project root, with `/` separators, segments of
  `[A-Za-z0-9._*-]+` or one of the placeholders `<spec>` (the spec file path),
  `<task-dir>` (the task directory), `<subtask-dir>` (a subtask directory),
  `<config>` (`${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail`), `<source>` (the Orchestrail
  source root); a placeholder may only be the first segment; no empty, `.` or `..`
  segment, no leading `/`, no backtick, no `|`.

The generator validates the grammar only; it never resolves these paths on disk.

### Leading caller list (new)

In a line starting `Called by: `, the leading caller list is the longest prefix of the
remaining text matching
`` `/<name>[^`]*`((, | or | and )`/<name>[^`]*`)* `` where `<name>` is `[a-z0-9-]+` — that is,
backticked commands joined only by `, `, ` or ` or ` and `. Names after the first other word are
prose and not compared (for example `` `/phase-atomic-execution` as Step 2, after `/pae-tests` ``
has the leading list `{phase-atomic-execution}`). Only names of existing workflows count.
For current examples with prose after the leading list, see
`workflows/atomic-execution-tests.md:8`, `workflows/discovery-archive.md:8`,
`workflows/suggest-commit-message.md:8` and `workflows/discovery-select-model.md:8`.

### Rule metadata (existing contract, spec 011)

Top-level `rules/*.md` carry the fields of spec 011 REQ-12 and DM-2 (`description`, `load`)
and may carry the registered extension key `loads` (spec 013 DM-1 and REQ-22; REQ-49), parsed
but not rendered; any other key is `metadata-unknown-field`. The kind is the file-stem prefix before the first `-` and must be one of `bootstrap`,
`contract`, `protocol`, `procedure` (spec 011 REQ-24); otherwise `metadata-invalid-value`.
The deployed skill name is `rule-<stem>`. Reference documents are `rules/reference/*.md`
(spec 013 DM-3, deployed by 013 REQ-02) with skill name `ref-<stem>`; their content is not rendered.

### Anchored vocabulary lines (existing convention; two lines added)

Grammar: `^Status values for (?P<subject>.+?): (?P<values>`[a-z0-9-]+`( \| `[a-z0-9-]+`)*)`
followed by end of line, `.`, or text starting with `.` or ` —`. The namespace is the
subject with backticks removed. Require exactly one `## Canonical Status Formats` section
across top-level rules and exactly one `## Finalization` section in the same file, outside
fenced code. A section ends at the next H1 or H2 outside fenced code, or end of file. Missing
or repeated source sections yield `status-source-missing`. Render all anchors from the first
section and the `finalization` anchor only from the second. The finalization anchor is
required exactly once and the first section must contain at least one anchor. Duplicate
rendered namespaces yield `vocabulary-conflict`. Anchors outside the selected source regions
are agreement checks when their namespace matches a rendered namespace. Finalization
operation checkpoints retain their existing authority and stay outside the render set.
The delivered source is `rules/contract-phases.md:158-329`.

The delivery adds, inside that section, after the `## Phases` code block:

```text
Status values for `## Phases` entries: `not-started` | `in-progress` | `complete`.
```

and, between the line `**Subtask statuses in `plan.md`:**` and its table:

```text
Status values for `plan.md` Status column: `not-started` | `in-progress` | `done` | `reviewed` | `deferred` | `blocked` | `not-reached`.
```

A meaning table belongs to an anchored line when, after at most one blank line, the next
line is `| Status | Meaning |`. Its first-column values (backticks removed), in order,
must equal the anchored values; otherwise `vocabulary-conflict`.

### Capability declaration (existing; format owned by spec 011 DM-4)

Spec 011 DM-4 adopted the record form below for every canonical key, in a trailing
`## Capability records` section of each declaration (aligned 2026-11-14). The generator
reads only **capability records**, the line form the git-rails section already uses
(`harness/claude/capabilities.md:31-37`):

```text
name: <key>
state: yes | no | unknown
runtime: <text>
verified: <YYYY-MM-DD>
evidence: <URL or root-relative path>
```

Any column-0 line starting `name:` starts a record and must match `name: <key>`,
where `<key>` matches `[a-z0-9-]+`. The record ends at the first empty line or end of
file. It accepts column-0 fields `state`, `runtime`, `verified` and `evidence`. State
is required and accepts only `yes`, `no` or `unknown`. Only `evidence` may repeat.
Runtime must contain non-whitespace text and the verified date must be a valid calendar
date in `YYYY-MM-DD` form whenever present. Runtime, date and evidence are required
for `yes` and `no`. A violation or duplicate record name gives `capability-schema` and
exit 2. The field rules match `scripts/lint-instructions.py:835-878,890-908`.
Every line outside records — headings, prose, tables, other `key: value`
lines such as `hooks: yes` at `harness/claude/capabilities.md:3` — is ignored (REQ-20).
Limitations stay prose in the declaration (DM-4's `Limitations:` paragraph after a record
lies outside the record) and are not rendered. An `evidence` value must be
non-empty and contain no whitespace; it is rendered verbatim and never fetched or resolved.
`always-on-path` is not a record: spec 011 DM-4 declares it as a plain location line
(`always-on-path: <path>`), which falls outside records and is ignored like other lines; a
record named `always-on-path` is `capability-schema`.

Canonical keys, in spec 011 DM-4's order: `sub-agents`, `concurrent-sub-agents`,
`agent-messaging`, `hooks`, `worktrees`, `git`. Every other record name is an extension
record (for example `git-rails`, or spec 018's `sub-agent-effort`) and is rendered like a
canonical record (REQ-03, REQ-48); the generator needs no list of extension names.
Completeness of canonical records is spec 011's checker finding (`capability-key-missing`);
the generator renders an absent key as `unknown`. Heading placement, limitations,
the plain `always-on-path` declaration and consistency with hook support and deployment
settings remain instruction-linter checks under 011 DM-4.

**Behaviour table (spec 011 DM-4, REQ-67).** In `rules/contract-phases.md`, the first table
after the heading `## Capabilities` (outside fenced code) whose header row is
`| Behaviour | Workflow | Requires | Without it |`. Each data row's `Requires` cell is one or
more backticked keys joined by `, `. A missing file, heading or table is `input-missing`;
a `Requires` cell not of that form is `capability-schema`. Whether a key is a canonical key
or an extension record declared by every harness is spec 011's check
(`capability-behaviour-table-invalid`); the generator treats a key a harness does not
declare as unavailable on that harness.

### Managed outputs (new)

`docs/reference/commands.md`, `docs/reference/rules.md`, `docs/reference/statuses.md`,
`docs/harness-matrix.md`, `harness/<name>/always-on.md` for each harness directory.
All are UTF-8, LF line endings, exactly one trailing `\n`, tracked in git. The manifest is
written with them but is not itself listed among the outputs.

### Manifest `docs/reference/manifest.json` (new)

```json
{
  "generator": {"path": "scripts/gen-docs.py", "sha256": "<64 lowercase hex>"},
  "inputs": [{"hash_scope": "extract", "path": "rules/contract-tdd.md", "sha256": "<hex>"}],
  "metadata_schema": {
    "loads_schema_versions": [1],
    "rule_fields": ["description", "load", "loads"],
    "workflow_fields": ["called_by", "description", "loads", "phase", "reads", "step", "writes"]
  },
  "outputs": [{"path": "docs/harness-matrix.md", "sha256": "<hex>"}],
  "schema_version": 1
}
```

Serialized as `json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"`.
`inputs` and `outputs` are sorted by `path` (Python string order on normalized POSIX
relative paths). No timestamp, absolute path, user name or random value appears. The
manifest never contains its own digest. The reader rejects duplicate JSON keys, duplicate
paths in either array, missing or extra keys, unknown versions, wrong types and invalid
digests. For ownership, an invalid manifest supplies no digests. Managed output paths in
the manifest are restricted to the four named Markdown references or
`harness/<valid-name>/always-on.md`. This allowlist also covers retired harnesses. The
manifest does not authorize access to any input path listed in it.

### Journal `docs/reference/.gen-docs.journal.json` (new; untracked)

```json
{
  "entries": [{"new_sha256": "<hex or null>", "old_sha256": "<hex or null>",
               "path": "docs/reference/rules.md", "temp": "docs/reference/.rules.md.gen-docs.tmp"}],
  "schema_version": 1
}
```

One entry per path the publication changes, sorted by `path`. The manifest follows the same
journal protocol as the managed outputs and has an entry when replaced. `old_sha256` is
null for expected absence. `new_sha256` null means deletion of an orphan (then `temp` is
null). Both cannot be null. Otherwise `temp` is the deterministic adjacent temporary path.
An unreadable journal is one with invalid JSON, duplicate keys or paths, unknown version,
invalid entry shape or digest, or a `path` or `temp` outside the allowlist. Allowed paths
are the same as for manifest outputs, plus `docs/reference/manifest.json`. The journal is
published atomically before output staging and removed after the manifest is durable.

### Auxiliary files (new; untracked)

Lock file `docs/reference/.gen-docs.lock` (kept between runs; held with an exclusive
non-blocking `fcntl.flock`, released by the kernel at process exit, never deleted or taken
over — same policy as ADR-0021 Decision 2). Reserve temporary files
`<dir>/.<basename>.gen-docs.tmp` next to each target, including a journal scratch at
`docs/reference/..gen-docs.journal.json.gen-docs.tmp`. `.gitignore` gains `/docs/reference/.gen-docs.lock`,
`/docs/reference/.gen-docs.journal.json` and `*.gen-docs.tmp`.

### Lifecycle and migration

The delivery adds the three list fields to every workflow, splits each harness body and
adds the two anchored lines. REQ-42 preserves the instruction lines and their meaning
and keeps the order within each moved section. The Codex managed-file notice
at `harness/codex/always-on.md:2` may change its self-referential edit target to the core
and header sources. This is the only non-empty line exemption in the initial split.

For the first publication only, use a clean isolated checkout, verify that each existing
managed path is either absent or a prior handwritten body byte-identical to the pre-split
revision, record the comparison, then run `--write --force`. This is the explicit handover
of the two previously handwritten paths. Routine regeneration uses plain `--write`, which
protects unowned bytes. Commit the new sources, generated files and manifest together.
Revert the complete delivery to restore the prior sources and assembly, following the
existing deploy rollback and ownership contract when resyncing an installed environment.
This migration changes no consumer-project data.

## Contracts & Interfaces

### Command line

```text
python3 scripts/gen-docs.py --check [--root <dir>]
python3 scripts/gen-docs.py --write [--force] [--root <dir>]
python3 scripts/gen-docs.py --profile <name> [--root <dir>]
python3 scripts/gen-docs.py -h | --help
```

- `--root <dir>`: an existing directory (missing, not a directory, or no argument →
  `usage`); default is the physical parent of the directory holding the script. `ORCHESTRAIL_HOME` is not consulted; callers address the script
  through it, as with other helpers. In generation modes the executing script's bytes
  and the selected root's `scripts/gen-docs.py` must have identical SHA-256 digests.
  A mismatch yields `generator-source-mismatch` and exit 2 before rendering. Identical
  copies can run from separate paths. `--profile` reads its fragment without generating
  provenance.
- `-h`/`--help`: usage text on standard output, exit 0.
- Standard output: `--check` prints nothing on success; `--write` prints `written <path>`
  and `removed <path>` lines in publication order and nothing when unchanged; `--profile`
  prints the fragment bytes and nothing else.
- Profile normalization: trailing `\n` characters are stripped and exactly one `\n` is
  appended. A missing `profiles/<name>/always-on-fragment.md` is `profile-not-found`; the
  fragment is subject to the same input safety and encoding rules as every input
  (`unsafe-input-path`, `input-encoding`).

### Stages and exit codes

| Code | Meaning |
|---|---|
| `0` | Check passed, write completed or unchanged, profile printed, or help |
| `1` | Inputs are valid but an output is stale, missing, edited, orphaned, too large, or the manual duplicates reference content |
| `2` | Invalid request, input, metadata, vocabulary or capability declaration |
| `3` | Runtime unavailable, lock held, ownership conflict, inputs changed, incomplete publication, unsafe output path or I/O error |

Stages run in this order; the first stage with a diagnostic ends the run with its code
after printing all of that stage's diagnostics: (1) runtime → 3; (2) arguments → 2;
(3) profile mode only: fragment safety, existence and encoding → 2, print → 0;
(4) input safety and parsing → 2;
(5) rendering and size → 1; then `--check`: (6c) read guard and journal → 3, (7c) comparison
and manual rule → 1; or `--write`: (6w) lock → 3, (7w) input re-read → 3, (8w) recovery and
ownership → 3, (9w) publication → 3. Unsafe output or auxiliary paths and I/O errors
have exit 3 in any stage. A re-read that fails input validation has exit 3 `input-changed`.

### Diagnostics

One line per finding on standard error:
`gen-docs: <code>: <location>: <message>`, where `<location>` is the root-relative POSIX
path, optionally `:<line>` (1-based) and `#<field>`, or `-` when no file applies. Lines are
sorted by path, line (absent sorts as 0), code, field, then message. `<message>` states the expected condition and the
observed value.

### Diagnostic codes

| Code | Exit | Trigger |
|---|---|---|
| `usage` | 2 | REQ-43 |
| `runtime-unavailable` | 3 | REQ-44 |
| `profile-not-found` | 2 | Fragment file missing |
| `input-missing` | 2 | Required input or harness file absent |
| `unsafe-input-path` | 2 | REQ-15 |
| `input-encoding` | 2 | Invalid UTF-8, BOM, CR or U+001C–U+001F in a consumed input |
| `metadata-syntax` | 2 | Front matter missing or outside the grammar |
| `metadata-duplicate-key` | 2 | Repeated key |
| `metadata-missing-field` | 2 | REQ-05 |
| `metadata-unknown-field` | 2 | Key outside the schema |
| `metadata-invalid-value` | 2 | Wrong type, empty or multi-line description, bad phase or step, bad kind prefix, REQ-46 |
| `unsupported-schema-version` | 2 | `loads.schema_version` not `1` |
| `generator-source-mismatch` | 2 | Running script bytes differ from the selected root's generator |
| `missing-target` | 2 | REQ-23 |
| `load-cycle` | — | Withdrawn 2026-11-14 (REQ-24; load cycles are spec 013's `cycle` finding) |
| `adapter-incomplete` | 2 | A harness directory without `capabilities.md`, or a `capabilities.md` directory without `deploy.env` (spec 011 DM-5) |
| `invocation-missing` | 2 | REQ-36 |
| `metadata-conflict` | 2 | REQ-35 |
| `status-source-missing` | 2 | Zero or several canonical sections |
| `vocabulary-conflict` | 2 | REQ-34, duplicate namespace, meaning table mismatch |
| `capability-schema` | 2 | REQ-47 |
| `size-limit` | 1 | REQ-17 |
| `output-missing` | 1 | Expected output absent |
| `output-stale` | 1 | Output differs from expected and equals its manifest digest; also the manifest itself differs |
| `output-edited` | 1 | Output differs from expected and from its manifest digest (or has none) |
| `output-orphaned` | 1 | Orphaned output still exists |
| `usage-link-missing` | 1 | REQ-16 |
| `usage-duplicate` | 1 | REQ-16 |
| `publication-incomplete` | 3 | REQ-41 |
| `lock-held` | 3 | REQ-32 |
| `input-changed` | 3 | REQ-30 |
| `ownership-conflict` | 3 | REQ-13, REQ-39, recovery mismatch |
| `unsafe-output-path` | 3 | A managed, manifest or auxiliary path or its ancestor is a symlink, wrong type or escapes the physical source root |
| `temporary-conflict` | 3 | A reserved temporary exists without a valid recovery record authorizing cleanup |
| `io-error` | 3 | Any other read or write failure |

### Publication algorithm (`--write`)

1. Parse and validate inputs, render all outputs and the manifest in memory, and enforce
   the size limit. Reject unsafe managed and auxiliary paths before accessing them. Reject
   symlinks in every component below the physical source root, including reserved paths,
   and check targets again before replacement or deletion. `--force` keeps these checks.
2. Create `docs/reference/` if absent and acquire the exclusive non-blocking write lock
   (REQ-32). Until validation and ownership checks complete, the directory and lock are
   the only objects that may be created.
3. Re-enumerate and re-read the inputs, including the generator, and compare their
   identities and digests with the render snapshot (REQ-30).
4. Read and validate the manifest and journal. For a valid journal, a path matching either
   its old or new digest is owned. Null matches absence. A third byte value is an ownership
   conflict, with the journal kept. `--force` permits repair of those listed managed paths.
   An unreadable journal gives `publication-incomplete` unless forced. A forced repair
   ignores its contents and uses the current managed set plus valid manifest entries.
5. Classify every expected output and orphan (the union of manifest and valid journal output
   paths outside the current set). Skip expected byte matches and absent orphans. An
   unowned path with different bytes requires `--force`. The manifest is a generated
   receipt and can be replaced directly, subject to journal conflict checks. Validate the
   entire plan before cleanup. Remove only regular reserved temps named by a valid journal
   and its journal scratch. With an unreadable journal, `--force` can remove the exact
   reserved temp for each current or manifest-owned target, the journal scratch, and the
   unreadable journal. If no journal exists, an unexpected target temp yields
   `temporary-conflict` even under `--force`. The journal scratch can be discarded because
   its rename is the first publication step, before any target temp or output changes.
   Emit `forced <path>` for each force-authorized override. Leave unrelated files untouched.
6. If nothing changes, delete a valid recovery journal after verified cleanup or return
   without writing under REQ-38 when no journal exists. Otherwise write and flush a new
   journal scratch and atomically rename it over the journal, preserving the recorded
   pre-write digests for each remaining action. Flush the journal directory before staging
   any output temp. Write and flush each output temp. Replace outputs in path order, then
   remove orphans in path order, then replace the manifest. Immediately before each action,
   compare the current target digest or absence with the approved plan. If it differs,
   exit 3 with `ownership-conflict`, retain the intervening bytes and the journal, and
   skip the remaining actions. This also applies with `--force`, which only approves the
   bytes seen in its own plan. Flush each changed directory before deleting the journal.
   Delete the journal, flush its directory and exit 0.

Failures before the journal rename leave output bytes unchanged. A failure after the journal
rename and before journal deletion leaves enough information to republish from current
inputs. Recovery does not read prepared bytes from any temp. `--check` opens an existing
regular lock file read-only and takes a non-blocking shared lock through its comparison.
If the lock is held exclusively, report `publication-incomplete` when a journal is present,
otherwise `lock-held`. With no lock initially, compare without creating one and verify
absence again before returning. If a writer has created it, retry the comparison using
the existing lock or return a lock or journal failure. A journal found during comparison
always prevents a pass. Neither check nor force follows output symlinks.

Test seam (documented, inert unless set): `ORCHESTRAIL_GEN_DOCS_TEST_FAULT=<boundary>`
makes `--write` terminate with `os._exit(3)` at `after-temp` (after every temporary file
and the journal are flushed), `after-replace-<k>` (after the k-th replacement, 1-based),
`before-manifest` or `before-journal-delete`; at every boundary a journal exists;
`ORCHESTRAIL_GEN_DOCS_TEST_RESUME=<path>` makes `--write` wait after step 1 until `<path>`
exists, for at most 10 s. With `ORCHESTRAIL_GEN_DOCS_TEST_RESUME_AT=before-action:<root-relative path>`,
the same wait occurs immediately before the target's ownership comparison, after planning
and staging. Other values are ignored. Cooperating processes use the lock for publication.
An arbitrary write between the final digest comparison and the atomic filesystem operation
is outside the concurrent-editor guarantee.

### Output layouts

**General byte rules.** Every Markdown output is a sequence of blocks joined by exactly one
empty line, ending with one `\n`. The first block of the four reference documents is the
line `<!-- Generated by scripts/gen-docs.py; edit the sources, not this file. -->`.
A table block is a header row, a delimiter row of `|` followed by `---|` once per column,
and one row per item, each row written `| c1 | c2 | … |` with single spaces. In cells
`|` is written `\|`. A list cell renders its items in declared order, each in backticks,
joined by `, `; an empty list renders `none`. Scalars render verbatim. The Called by and
Loads rules for `commands.md` below override this list rule for those two columns.

**`docs/reference/commands.md`** — example for one workflow (`<N>` is the workflow count):

```text
<!-- Generated by scripts/gen-docs.py; edit the sources, not this file. -->

# Command reference

<N> workflows.

## discovery

| Command | Step | Invocation | Description | Called by | Reads | Writes | Loads |
|---|---|---|---|---|---|---|---|
| `/discovery-analyze` | 1 | `/discovery-analyze <task-directory> [--step-by-step]` | Discovery Step 1 — Analyze task | `/discovery`, user | `<spec>`, `<task-dir>/state.md` | `<task-dir>/state.md → ## Task Analysis` | mandatory: `rules/bootstrap-discovery.md`; conditional: `rules/reference/x.md` (## Integration) when `composite_task` |

## Call cycles

none
```

One `## <phase>` section per phase that has workflows, in spec 011 DM-3's phase order
(`discovery`, `execution`, `validation`, `atomic-execution`, `atomic-validation`,
`finalization`, `orchestrated`, `entry`, `utility`); rows sorted by step in spec 011 DM-3's order (`"-"`
first, then the integer part, then the decimal part with absent read as 0, then the
letter with absent first: `-`, `1`, `2`, `2.5`, `4`, `4a`, `4b`, `5`), then name. The Step
cell shows the parsed value (`-` for `"-"`). Called by (override): workflow names sorted, each as `` `/<name>` ``, then the
unquoted word `user` when present, joined by `, `; `none` when empty. Loads (override):
the side `mandatory: <entries>` and the side `conditional: <entries>`, a side with no
entries omitted, the remaining sides joined by `; `; both empty → `none`. An
entry is the backticked path, then ` (` + sections joined by `; ` + `)` when `sections` is
present, and for conditional entries ` when ` + the backticked `condition_id`. Entries keep
declared order, joined by `, `. `## Call cycles` is always the last section: `none`, or one
line per strongly connected component of the caller graph (edges caller → workflow, `user`
excluded) that has more than one workflow or a self-edge, written as its `` `/<name>` ``
members sorted and joined by `, `, lines sorted by their first member.

**`docs/reference/rules.md`**:

```text
<!-- Generated by scripts/gen-docs.py; edit the sources, not this file. -->

# Rule reference

<N> rules, <M> reference documents.

## Rules

| Rule | Kind | Load | Skill | Description |
|---|---|---|---|---|
| `contract-tdd` | contract | always | `rule-contract-tdd` | TDD contract |

## Reference documents

| Document | Skill |
|---|---|
| `rules/reference/tdd.md` | `ref-tdd` |
```

Rules sorted by kind (`bootstrap`, `contract`, `protocol`, `procedure`), then name;
reference documents by name. With no reference documents the second table is replaced by
the line `none`.

**`docs/reference/statuses.md`**:

```text
<!-- Generated by scripts/gen-docs.py; edit the sources, not this file. -->

# Status reference

Source: `rules/<canonical file> → ## Canonical Status Formats` and `## Finalization`.

## `atomic-tests`

Values: `not-started` | `red` | `pinned` | `green` | `n-a` | `failed`

## `plan.md` Status column

Values: `not-started` | `in-progress` | `done` | `reviewed` | `deferred` | `blocked` | `not-reached`

| Status | Meaning |
|---|---|
| `not-started` | Not started |
```

One `## <subject as written>` section per selected anchored line, in canonical document
order followed by finalization. Copy cell text from the attached meaning table.

**`docs/harness-matrix.md`**:

```text
<!-- Generated by scripts/gen-docs.py; edit the sources, not this file. -->

# Harness capability matrix

Declared support from `harness/<name>/capabilities.md`. `unknown` represents an explicit unknown state or an absent record. Both are unavailable for behaviour selection. At dispatch, verify actual session tools and permissions. See each declaration and the deployed installation record for limitations, installation and checkpoint coverage.

| Capability | claude | codex |
|---|---|---|
| `sub-agents` | yes | unknown |

## claude

| Capability | State | Runtime | Verified | Evidence |
|---|---|---|---|---|
| `git-rails` | yes | Claude Code 2.1.317 | 2026-11-03 | `https://code.claude.com/docs/en/hooks`, `https://code.claude.com/docs/en/permissions` |
```

After the harness sections comes `## Behaviours`: a table with header
`| Behaviour | Requires | <harness 1> | <harness 2> |`, one row per behaviour-table row in
table order, the Behaviour cell verbatim, Requires as backticked keys joined by `, `, and
each harness cell `available` or `unavailable` (REQ-48).

Rows: canonical keys in spec 011 DM-4's order, then extensions sorted by name; harness columns
and `## <harness>` sections sorted by name. The summary table has a row for every canonical
key and every extension declared by any harness; a key a harness does not declare shows
`unknown`. A harness section lists only the records that harness declares; an empty
runtime, verified or evidence cell (state `unknown`) renders `none`.

**`harness/<name>/always-on.md`**: the line
`<!-- Generated by scripts/gen-docs.py; edit the sources, not this file. -->`, then the
header, the shared core and the capability declaration, each with trailing `\n`
characters removed, joined by `\n\n`, followed by one `\n`. The file therefore contains
the capability declaration exactly once, and nothing else besides the body. Its always-on
body (spec 011 REQ-54) is the provenance line, header and core joined the same way; the
provenance line counts 11 words toward the 1,200-word limit (REQ-17). A word counter over
the file (spec 013's meter) must count this file alone and must not add
`harness/<name>/capabilities.md` again, or the declaration is counted twice.

### Manual duplication rule (`docs/USAGE.md`)

`--check` requires the relative link targets `reference/commands.md`,
`reference/rules.md`, `reference/statuses.md` and `harness-matrix.md` (as `](<target>)`).
A missing `docs/USAGE.md` yields `usage-link-missing` for all four. Outside fenced code it
reports `usage-duplicate` (location = the line) for (a) a table row whose first cell
starts with a backticked slash command, (b) a table row whose first cell contains a
backticked token equal to the stem or file name of a top-level workflow or rule, (c) a
table row whose first cell is exactly one backticked status from `statuses.md` within
the status quick reference section, or (d) a non-table line holding two or more
backticked tokens joined by ` | ` that all belong to one namespace. Table delimiter
rows are ignored. The delivery replaces the duplicated inventories in
`docs/USAGE.md:532-605,775-851,862-905` with links. Retain the Subtask Progress example
and workflow names required by `scripts/validate-contracts.sh:1497-1511`. Move the
`/compress-state` default into prose with the literal wording
`` Default target: `.ai/memory/state.md` `` (`docs/USAGE.md:604`, pre-delivery).

### Deployment contract (`scripts/sync.sh`)

After the existing runtime, contract and finalization preflights (`scripts/sync.sh:48-69`)
and before the spec 013 meter gate, normal and staged sync run
`python3 -I "$ROOT/scripts/gen-docs.py" --check --root "$ROOT"` using the selected source.
If the check exits 1, sync prints
`ERROR: generated files are not current. Run: python3 scripts/gen-docs.py --write`.
For other failures, including an unavailable script, sync prints
`ERROR: generated-file check failed (exit <code>); see the diagnostics above`.
Either failure exits 1 before stage creation, hook installation, legacy reporting or
deployment (`scripts/sync.sh:71-95`). The generator certifies the selected source at
preflight and releases its read lock on exit. Sync consumes a source kept stable for
the invocation. Regeneration after preflight is outside the deployment guarantee.
The generator check and context meter are separate
gates. After installer delivery, spec 022 controls its placement in sync and its own
install gate (022 REQ-40, REQ-64). Spec 023's release checks consume the generator's
unchanged `--check` response and reference artifacts (023 RC-03, RC-06).

Always-on bytes and handover: for each harness, the bytes written to
its `always_on_path` are exactly
`<bytes of harness/<name>/always-on.md>` + `"\n## Current hook installation\n\ninstallation-result: " + <result> + "\n"`,
where `<result>` follows spec 011 REQ-65: the hook installer's JSON for a harness whose
directory has `hooks.json`, else `{"reason":"no-native-adapter","status":"unavailable"}`.
This replaces spec 011's DM-14 assembly (011 REQ-36: "Spec 021 later replaces the assembly with
its generated file without a second append"): the component that writes `always_on_path`
— spec 011's `scripts/deploy-skills.py deploy` until spec 022, then spec 022's engine (its
REQ-39, which already states these bytes) — drops DM-14's marker line and appended
declaration. `harness/<name>/always-on.md` keeps its path and becomes a generated output in
the delivery that splits it (REQ-42); spec 011's checks keep applying to it (011 REQ-36,
REQ-54). Paths come from `deploy.env` (011 DM-5) and are not changed by this spec.

Fixture updates are part of this change. Real sync cases copy the generator, canonical
inputs, generated files, manifest and `docs/USAGE.md`, or construct and generate a valid
minimal source in a disposable directory. Update `tests/hook-install.sh:70-73,135-143,785-800`
and the applicable cases in `scripts/check-deploy-skills.py:240-244,2006-2010,2086-2094`
and `scripts/check-lint-instructions.py:1789-1793`. Assert the generated file and one
installation record byte for byte. Preserve stage isolation, adapter target resolution,
native hook results, clean resync, and engine ownership and recovery semantics. Exercise
the generator and meter gates separately. A synthetic fixture that isolates a downstream
behaviour may stub an unrelated gate within its fixture root and must identify that stub.
Update the shared source copy in `scripts/check-finalization-safety.py:329-338` with the
generated artifacts and manual so its staged and normal sync cases still run the generator
gate (`:358-368,407-419`). Preserve the separate-home and stage parity assertions in
`scripts/check-finalization-workflow.py:1611-1635`, which uses that same fixture. Run both
standalone suites against the migrated source. Sync already requires both preflight suites
(`scripts/sync.sh:66-69`).

Update the touched pinned resource in the schema-2 amendment and refresh
`AMENDMENT_SHA256` (`tests/validator-runtime-oracle.py:27,71-74,307-318`). Review exact
source-guard changes, including the added preflight invocation and affected dependency
digests, using `tests/fixtures/validator-runtime/README.md:9-28`. For example, current
`sync.sh` and deployment-engine digests appear in the exceptions at `:308,332` of
`tests/fixtures/validator-runtime/source_guard_exceptions.json`. Keep existing check
identities and the full validator driver unchanged under ADR-0029 Decisions 2 and 3.

### Acceptance suite (`scripts/check-gen-docs.py`)

A standard-library Python 3.11+ `unittest` program, run as
`python3 scripts/check-gen-docs.py`; exit 0 when every case passes, 1 otherwise. It builds
each fixture source root in a temporary directory with an isolated `HOME` (here and in the
acceptance criteria: `HOME`, `XDG_CONFIG_HOME` and `XDG_STATE_HOME` set to temporary paths,
011 REQ-47), copies
`scripts/gen-docs.py` into it, and runs the generator as a subprocess with `--root`. It
never runs `scripts/validate-contracts.sh`. In AC-12 and AC-15 it stubs the validator
and unrelated finalization checks in the private copy, following `tests/hook-install.sh:135-141`.
AC-12 uses a passing meter fixture or a named passing meter stub. AC-15 uses a meter stub
that fails the test if reached. The suite stays standalone (A-33). `scripts/README.md`
lists it as standalone.

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Determinism | Byte-identical outputs and manifest for identical inputs under different `LC_ALL`, `TZ`, `HOME`, working directory, `PYTHONHASHSEED` and reversed directory enumeration | AC-01, AC-11 |
| Offline | Zero network connections, model calls and subprocesses in every mode | AC-02 (socket and subprocess creation patched to raise) |
| Portability | Python 3.11+, standard library only. Publication and recovery work on Linux and macOS local filesystems | Run `python3 -I scripts/check-gen-docs.py` on each platform and record both results, OS, Python version and filesystem in delivery evidence (AC-19) |
| Safety | Zero modified or deleted files outside the managed set and auxiliary files; preserve unowned bytes and changes detected before mutation under the publication contract | AC-08, AC-09, AC-10 |
| Size | Each always-on body (provenance line, header and core; spec 011 REQ-54) ≤ 1,200 words, counted per spec 011 DM-19 | AC-14 |
| Performance | N/A — the generator and its suite are outside `scripts/validate-contracts.sh` (A-33), so the validator budgets of ADR-0018 do not apply to them, and no owner-approved target exists for sync or the generator. The delivery records the measured wall time of `--check` on this repository and of the suite, with machine and Python version, as evidence only | Delivery record |

## Edge Cases & Failure Modes

| Case | Expected behaviour | REQ |
|---|---|---|
| No manifest yet, outputs absent | `--write` creates all; `--check` reports `output-missing` for every output and the manifest | REQ-09, REQ-40 |
| No manifest, an output exists with expected bytes | Adopted | REQ-40 |
| No manifest, an output exists with other bytes | `--write`: `ownership-conflict`; `--check`: `output-edited` | REQ-13 |
| Manifest unreadable or not matching its schema | `--check`: `output-stale` for the manifest; `--write`: treated as absent (no path owned through it) | REQ-09, REQ-13 |
| Hand-edited output | `--check` exit 1 `output-edited`; `--write` exit 3, bytes kept; `--write --force` replaces | REQ-13, REQ-29 |
| Unrelated file inside `docs/reference/` | Never read, listed or deleted | REQ-14 |
| Harness retired (its `deploy.env`, `capabilities.md` and header deleted) | Its `always-on.md` is orphaned: `--check` `output-orphaned`; `--write` deletes it when owned, else `ownership-conflict` | REQ-09, REQ-39 |
| Harness directory with `capabilities.md` but no header | `input-missing` | Data Model |
| Directory with `capabilities.md` but no `deploy.env`, or with `deploy.env` but no `capabilities.md` | `adapter-incomplete` | Data Model |
| Directory holding only an orphaned `always-on.md` | Not reported as a harness; `--check`: `output-orphaned` when the manifest lists it; `--write` deletes it when listed and owned | REQ-09, REQ-39 |
| No harness directory at all; hidden directory under `harness/` | `input-missing` (location `harness/`); hidden directory ignored | Data Model |
| Workflow body edit only | Outputs and manifest unchanged; `--check` exit 0 | REQ-02 |
| Empty `reads`/`writes`/`called_by` | Valid; rendered `none` | REQ-05 |
| Missing field in a workflow with only spec 011 fields | One `metadata-missing-field` per missing field | REQ-05 |
| Two `Invocation:` lines, or one only inside a code fence | `invocation-missing` | REQ-36 |
| `\|` inside an invocation or description | Escaped `\|` in the table | Contracts |
| `Called by:` prose naming a non-caller after the leading list | Not compared | REQ-35 |
| Self-call or mutual callers | Accepted; listed under `## Call cycles` | REQ-25 |
| `loads` cycle, missing `loads` target or section | Not checked by the generator; spec 013's meter reports it in its own sync gate step (013 REQ-08) | REQ-23, REQ-24 |
| Step values `2.5`, `4a`, `4b`, `-` | Sorted `-`, `2.5` after `2`, `4a`, `4b` after `4` | Contracts |
| `Requires` key not declared by a harness | That harness `unavailable` for the behaviour | REQ-48 |
| Top-level rule with a `loads` block | Parsed, not rendered | REQ-49 |
| Duplicate anchored line in another rule with equal values | Accepted; reference cites canonical file only | REQ-34 |
| Status value mentioned only in prose | Not listed | REQ-20, REQ-33 |
| Capability key undeclared | `unknown` | REQ-03 |
| Malformed capability record (bad state, missing evidence, duplicate name, bad date) | `capability-schema` | REQ-47 |
| Symlinked input or profile fragment, `..`, outside root | `unsafe-input-path` | REQ-15 |
| Output path is a symbolic link | `unsafe-output-path`, nothing written | Contracts |
| Input changes after rendering | `input-changed`, nothing written except the lock file | REQ-30 |
| Second concurrent `--write` | `lock-held` | REQ-32 |
| `--check` during a `--write` | An exclusive lock gives `publication-incomplete` with a journal or `lock-held` before it. No pass over a mixed generation | REQ-09, REQ-41 |
| Crash at each publication boundary | Journal left; next `--write` completes; `--check` exit 3 until then | REQ-27, REQ-28 |
| Journal lists a path edited after the crash | `ownership-conflict`, journal kept; `--write --force` replaces the path | REQ-28, REQ-29 |
| Unreadable or unsafe journal content | `--check` and plain `--write` report `publication-incomplete`. Forced recovery confines cleanup to exact reserved paths authorized by the current set or a valid manifest | REQ-29, REQ-41 |
| Reserved target temp exists without a journal | `temporary-conflict`, including with `--force` | REQ-14, REQ-27 |
| Rendered always-on over 1,200 words | `size-limit`, nothing written | REQ-17 |
| Input with CRLF or BOM | `input-encoding` | Data Model |
| Profile missing or bad name | `profile-not-found` / `usage` | REQ-08, REQ-43 |
| `--root` missing or not a directory | `usage` | REQ-43 |
| `docs/USAGE.md` missing on `--check` | `usage-link-missing` for all four links | REQ-16 |
| Python older than 3.11 | `runtime-unavailable` | REQ-44 |
| Disk full or permission denied during publication | `io-error` exit 3. Before journal rename all output bytes remain. After it, recovery uses the retained journal until deletion | REQ-27, REQ-28 |
| Metadata value `$(touch x)` or `{{ x }}` | Rendered literally; no file `x` | REQ-26 |
| Stale outputs when sync runs | Sync exits 1 before installing hooks or copying anything | REQ-22 |

## Acceptance Criteria

Implement the fixture cases first as failing tests in `scripts/check-gen-docs.py`,
using disposable roots and isolated `HOME`. Record delivery-only checks as task evidence
on the final delivery revision, including source preservation, both platform runs, the
full validator and the delivered meter and linter checks. "Tree unchanged" means identical
bytes, modes and mtimes of every file under the fixture root, ignoring
`docs/reference/.gen-docs.lock` and creation of an empty `docs/reference/` directory.

- **AC-01** (REQ-01, REQ-07, REQ-31) — Given a fixture with harnesses `alpha` and `beta`, a
  marker string present only in a rule file, When `--write` runs twice and once more under
  different `LC_ALL`, `TZ`, `HOME`, working directory and `PYTHONHASHSEED`, Then all three
  runs give byte-identical outputs and manifest, each `harness/<h>/always-on.md` equals the
  layout under Contracts, the capability text with trailing `\n` removed occurs exactly
  once, and the marker does not occur in any always-on file.
- **AC-02** (REQ-03, REQ-04, REQ-08, REQ-20, REQ-21) — Given `alpha` declares a record for
  every canonical key and `beta` declares only a `git` record plus a prose sentence naming a
  price and a model, and profile `p1` whose fragment holds a unique marker, When `--write`, `--check` and
  `--profile p1` run with in-process instrumentation that records and fails on any
  socket or subprocess creation, Then all succeed with zero such attempts. The matrix
  shows `unknown` for each undeclared `beta` key. The price and model text appear in beta's
  embedded declaration and in none of the four structured references. The marker appears
  in no managed output or manifest input, `--profile p1` prints exactly the normalized
  fragment, and the tree is unchanged by `--profile`. Instrument fixture filesystem
  access to assert zero path probes, opens or enumeration under `profiles/` in `--write`
  and `--check`, and confirm the probe can observe `--profile p1` reading its selected
  fragment. A symlinked fragment gives `unsafe-input-path`.
- **AC-03** (REQ-05, REQ-11, REQ-12) — Given a valid fixture, When separately (a) each
  required workflow field is removed, (b) a key is repeated, (c) `reads: "x"`, (d)
  `loads.schema_version` is `2`, (e) an unknown key is added, (f) a rule is named
  `misc-x.md`, (g) a `reads` item is written unquoted, Then each run exits 2 with exactly
  the code `metadata-missing-field` naming that field, `metadata-duplicate-key`,
  `metadata-invalid-value`, `unsupported-schema-version`, `metadata-unknown-field`,
  `metadata-invalid-value`, `metadata-syntax` respectively, and the tree is unchanged.
  An unquoted description with an inline comment gives `metadata-syntax`. A quoted
  description with the same `#` text and the quoted section location of AC-22 pass.
  JSON-escaped LF or a lone surrogate in a `loads.sections` string and JSON-escaped
  NUL in a description each give `metadata-invalid-value` and leave the tree unchanged.
- **AC-04** (REQ-06, REQ-10, REQ-16, REQ-36) — Given a fixture with W workflows, including
  a finalization workflow, R rules
  and M reference documents, one invocation containing `[--a | --b]`, and a
  `docs/USAGE.md` with the four links, When `--write` then `--check` run, Then each
  workflow name appears in exactly one `commands.md` row and each rule in exactly one
  `rules.md` row, the count lines state W, R and M, the finalization row is in
  `## finalization` between atomic validation and orchestrated sections when present,
  the invocation cell contains `\|`, and
  `--check` exits 0. Then, separately, each of these USAGE edits makes `--check` exit 1
  with the named code at that line: a row `` | `/x` | y | `` (`usage-duplicate`, a); a row
  whose first cell is the backticked file name of a fixture workflow (`usage-duplicate`,
  b); a row whose first cell is the backticked stem of a fixture rule (`usage-duplicate`, b);
  a row whose first cell is `` `red` `` within the status quick reference section
  (`usage-duplicate`, c);
  the line `` `red` | `green` `` (`usage-duplicate`, d); one link removed
  (`usage-link-missing`); USAGE deleted (four `usage-link-missing`). A row whose first cell
  is `` `code-quality.md` `` and a line `` `red` | `done` `` mixing two namespaces pass. A
  workflow with two `Invocation:` lines gives `invocation-missing` exit 2.
- **AC-05** (REQ-06, REQ-33, REQ-34) — Given a canonical section with four anchored lines,
  one followed by a meaning table, a status word used only in prose, and a second rule
  file repeating one anchored line, plus the canonical file's `## Finalization` section
  with its finalization anchor and operation checkpoints, When `--write` runs, Then
  `statuses.md` lists the four namespaces in document order followed by `finalization`,
  with values in declared order and one meaning table. Prose-only words and finalization
  operation checkpoints are absent. Changing the repeated line's order gives
  `vocabulary-conflict` naming both files; zero or two `## Canonical Status Formats`
  sections or omitting the finalization anchor give `status-source-missing`; a meaning table whose rows differ from its line
  gives `vocabulary-conflict`.
- **AC-06** (REQ-09) — Given a fixture after `--write`, When separately the metadata of
  one workflow changes, one byte of the generator changes, one output is deleted, one
  output is hand-edited, and `beta`'s `deploy.env`, `capabilities.md` and header are deleted, Then
  `--check` exits 1 reporting respectively `output-stale` (affected outputs and manifest),
  `output-stale` (manifest), `output-missing`, `output-edited`, `output-orphaned` for
  `harness/beta/always-on.md`; the tree is unchanged in every case; the unmodified fixture
  gives exit 0 and empty output.
- **AC-07** (REQ-10) — Given the outputs of AC-04, When they are searched, Then no output
  contains a match of `\b[0-9]+ (checks?|tests?)\b`, and the stated counts equal the number
  of fixture files of each kind after adding and after removing one workflow.
- **AC-08** (REQ-12, REQ-27, REQ-28, REQ-29) — Given a generation and changed inputs, When
  `--write` is terminated through the fault seam at each boundary in turn, Then after every
  termination `--check` exits 3 (`publication-incomplete`) and never 0, and the next
  `--write` exits 0 leaving outputs byte-equal to an uninterrupted run with no journal or
  temporary file left; a path edited after the termination yields `ownership-conflict`
  with the journal kept, and `--write --force` then exits 0 and prints `forced <path>`; a
  journal replaced by `{` gives `publication-incomplete` on `--write`, and `--write --force`
  deletes it and the reserved temporary files for expected or manifest-owned paths and
  exits 0. Given a journal entry pointing to `docs/USAGE.md` or to a foreign temporary,
  forced recovery leaves that foreign object unchanged. A symlink at an authorized temp
  path fails with `unsafe-output-path`, even under force. With a reserved target temp and
  no journal, plain and forced writes fail with `temporary-conflict` and retain its bytes.
  In separate trials pause immediately before the replacement of an owned output and
  deletion of an owned orphan. Edit the target and release the pause. Each run exits 3
  `ownership-conflict` with the intervening bytes and journal retained.
- **AC-09** (REQ-13, REQ-29, REQ-39, REQ-40) — Given a generation, When (a) an output is
  hand-edited and `--write` runs, (b) `--write --force` runs after (a), (c) a foreign file
  sits in `docs/reference/`, (d) `beta` is retired, (e) `beta` is retired after its output
  was hand-edited, (f) `--write --force` runs after (e), (g) no manifest exists and one
  output already holds the expected bytes, (h) no manifest exists and one output holds
  other bytes, Then (a) exits 3 `ownership-conflict` with the edit preserved, (b) replaces
  it and prints `forced <path>`, (c) leaves the foreign file untouched, (d) deletes
  `harness/beta/always-on.md`, (e) exits 3 `ownership-conflict` with the file kept, (f)
  deletes it and prints `forced <path>`, (g) adopts it and exits 0, (h) exits 3
  `ownership-conflict`.
- **AC-10** (REQ-14, REQ-42) — Given a fixture, When `--write` runs, Then every input and
  every file outside the managed set, the manifest and the auxiliary files is unchanged.
  On the delivery commit: for each harness the multiset of non-empty lines of
  `always-on-header.md` plus `always-on-core.md` equals that of `harness/<name>/always-on.md`
  at the pre-split revision after applying only the allowed notice substitution. The
  order within each moved section is preserved. The delivery records the pre-force byte
  comparison and `git diff` against the pre-delivery revision shows no change under
  `.ai/tasks/completed/`, `.ai/specs/completed/`, `docs/audits/`, `docs/analysis/` or
  `.ai/adr/` other than the new ADR and its index line.
- **AC-11** (REQ-15, REQ-23, REQ-24, REQ-25, REQ-30, REQ-31) — Given a valid fixture,
  When separately an input is a symlink to a file outside the root, a `loads` path contains
  `..`, a `called_by` names a missing workflow, a `loads` path names a missing rule file and
  another names a missing section, two rules load each other, workflow `a` lists itself and
  workflows `b` and `c` list each other in `called_by`, an input is modified while
  `--write` waits on the resume seam, and directory enumeration is reversed, Then the runs
  give `unsafe-input-path`, `metadata-invalid-value` (013 DM-1 path rule),
  `missing-target`, exit 0 for each of the missing-file, missing-section and mutual-load
  fixtures (no generator diagnostic; those are spec 013's findings), exit 0 with
  `## Call cycles` holding exactly the lines `` `/a` `` and `` `/b`, `/c` ``,
  `input-changed` exit 3 with the tree unchanged, and output identical to the unreversed
  run.
- **AC-12** (REQ-07, REQ-18, REQ-19) — Given the isolated acceptance fixture under
  Contracts → Acceptance suite, When normal sync runs twice and staged sync runs in a
  separate destination, Then in each mode each deployed always-on file equals the generated
  bytes plus exactly one installation record per Contracts and the capability text occurs
  once. The second normal run leaves the files byte-identical. No deployed skill or file
  equals the core or header bytes. Staged sync does not alter normal deployment targets.
- **AC-13** (REQ-02, REQ-38) — Given a generation, Then the manifest parses with the keys
  and sorting under Data Model, every output digest equals the SHA-256 of the file,
  `generator.sha256` equals the running script's digest, and no absolute path or timestamp
  occurs. Independently calculate the expected path, scope and SHA-256 of every generation
  input from the fixture's raw bytes or Data Model projection and assert equality of the
  manifest's full input array. Editing unconsumed workflow prose outside front matter,
  invocation and caller lines leaves the manifest unchanged and check exits 0. Unchanged
  write exits 0 silently without modifying files. A byte-distinct generator invoked against
  this root exits 2 `generator-source-mismatch` before changing any file.
- **AC-14** (REQ-12, REQ-17) — Given a fixture whose always-on body (provenance line,
  header and core) has 1,200 words and whose capability declaration has 500 words, When
  `--write` runs, Then it succeeds; with a 1,201-word body it exits 1 with `size-limit`
  stating `1201` and the tree is unchanged. Words are counted with Python `str.split()`.
- **AC-15** (REQ-22) — Given the isolated acceptance fixture under Contracts → Acceptance
  suite and one workflow's `reads` changed without regeneration, When normal and staged
  sync run separately, Then each exits 1 with `Run: python3 scripts/gen-docs.py --write`
  and the meter, hook installer, legacy reporter and deploy action are not reached. The
  isolated home, state, config, registered projects and stage destination have unchanged
  snapshots. The checked source remains stable during the fixture run. A missing generator returns sync exit 1 with the `generated-file check
  failed` message and the same snapshots.
- **AC-16** (REQ-26) — Given metadata values `$(touch pwned)`, `__import__('os')` and
  `{{ core }}`, When `--write` runs, Then they appear verbatim in `commands.md` and no file
  `pwned` exists anywhere under the fixture root or the working directory.
- **AC-17** (REQ-32) — Given another process holding the exclusive lock, When `--write`
  and `--check` run in separate trials with no journal, Then both exit 3 with `lock-held`
  while the lock is still held. The lock file persists afterwards.
- **AC-18** (REQ-35) — Given existing workflows `a` and `b` and a workflow whose
  `Called by:` line is `` Called by: `/a` or `/b` as Step 2. `` with `called_by` listing
  only `a`, When `--write` runs, Then it exits 2 with `metadata-conflict`; listing `a`,
  `b` and `user` passes; a line `` Called by: `/a`, `/b`. `` with `called_by` listing `a` and
  `b` passes; a line `` Called by: `/a` as Step 2, after `/b`. `` with `called_by` listing
  only `a` passes.
- **AC-19** (REQ-37, REQ-43, REQ-44) — Given three independent metadata errors in two
  files, When `--write` runs, Then standard error holds exactly three lines matching
  `^gen-docs: [a-z-]+: [^:]+(:[0-9]+)?(#[a-z_]+)?: .+$` sorted by path, line and code;
  invocations with no mode, two modes, `--force` with `--check`, an unknown option,
  `--root` naming a missing directory and `--profile Bad_Name` each exit 2 with `usage`;
  `runtime_guard((3, 10))` returns `3` and prints `runtime-unavailable`,
  `runtime_guard((3, 11))` returns `None`, and the module's top-level statements before the
  guard call import only `sys` (checked with `ast`). At delivery, run the full standalone
  fixture suite on Linux and macOS local filesystems to exercise actual publication and
  recovery in both environments. Record each result with the OS, Python version and
  filesystem, and verify standard-library imports in the suite.
- **AC-20** (REQ-41) — Given a journal file, When `--check` runs, Then it exits 3 with
  `publication-incomplete` and the tree is unchanged.
- **AC-21** (REQ-45) — Given the delivery commit, When the full validator runs, Then it
  passes and `scripts/validate-contracts.sh` is byte-identical to the pre-delivery
  revision. When the phrase `overrides any tool default` is removed from each harness
  body source in a scratch copy and `--write` runs there, Then each harness's unchanged
  no-attribution check fails (`scripts/validate-contracts.sh:1172-1183`). In the unmodified
  delivery the default-target, Subtask Progress and per-workflow discovery checks at
  `scripts/validate-contracts.sh:1497-1511` pass.
- **AC-22** (REQ-46) — Given entries `../x`, `/abs`, `<unknown>/x`, `code → # Bad`,
  `` a`b ``, `a|b` and `x/<task-dir>`, When `--write` runs on each, Then each exits 2 with
  `metadata-invalid-value` naming the entry; `<task-dir>/state.md → ## Subtask Progress`,
  `code`, `run-log` and `.ai/adr/*.md` pass.
- **AC-23** (REQ-47) — Given a fixture, When separately a record has `state: maybe`, a
  `yes` record lacks `evidence`, a record has `verified: 2026-13-01`, two records share a
  name, a record holds an unknown key, a harness directory lacks its header, and
  `harness/` has no harness directory, Then each run exits 2 with `capability-schema` for
  the first five and `input-missing` for the last two; a hidden directory `harness/.x/`
  holding a `capabilities.md` is ignored; a directory with `capabilities.md` but no
  `deploy.env`, and one with `deploy.env` but no `capabilities.md`, each give
  `adapter-incomplete` exit 2; a directory holding only an `always-on.md` not listed in the
  manifest is ignored. A malformed `name:` line, a repeated singular field and a
  whitespace-only runtime each yield `capability-schema` at the offending line.
- **AC-24** (REQ-48) — Given harness `alpha` declaring `sub-agents`, `git` and an extension
  record `sub-agent-effort` with `state: yes`, harness `beta` declaring `sub-agents` with
  `state: yes` only, and a behaviour table with rows requiring `` `sub-agents` ``,
  `` `sub-agents`, `git` `` and `` `sub-agent-effort` ``, When `--write` runs, Then
  `## Behaviours` lists the three rows in table order with `alpha` `available` in all three
  and `beta` `available` only in the first; the extension record `sub-agent-effort` also
  appears as a matrix row (`yes` for `alpha`, `unknown` for `beta`); a harness `gamma` whose
  `sub-agent-effort` record holds only `name:` and `state: unknown` (no `runtime`, `verified`
  or `evidence`, added 2026-11-14) is accepted, shows `unknown` in that matrix row and
  `unavailable` in the third behaviour row; a `Requires` cell
  `sub-agents` without backticks gives `capability-schema`; a fixture without the
  `## Capabilities` table gives `input-missing`.
- **AC-25** (REQ-06, REQ-49) — Given workflows in one phase with steps `5`, `4b`, `"-"`,
  `2.5`, `4a`, `2` and `4`, and a top-level rule carrying a valid `loads` block, When
  `--write` runs, Then the rows appear in the order `-`, `2`, `2.5`, `4`, `4a`, `4b`, `5`
  with the Step cells showing the parsed values (`-` for `"-"`), the rule's row in `rules.md` is unchanged by its `loads`
  block, and the run exits 0; a step `2.0` or `4ab` gives `metadata-invalid-value`; a rule
  `loads` block with `sections: ["Safety rails"]` passes the generator (heading-path rules
  are 013 REQ-18's) and one with `sections: []` gives `metadata-invalid-value`.
- **AC-26** (REQ-50) — Given a fixture harness whose `always-on.md` embeds a 500-word
  capability declaration that its `capabilities.md` also holds, When spec 013's
  `measure-context.sh measure --workflow <id>` runs (013 REQ-04), Then the measurement
  record's `always_on_words` for that harness
  equals the word count of `always-on.md` plus the `load: always` rules and their closure,
  with the 500 declaration words counted once; on the delivery commit the domain
  "Always-on set" row counts the generated file once. The "Always-on body" row defines the
  provenance, header and core as the counted body, locates the declaration in the generated
  file and locates the installation record in the installed file only.
- **AC-27** (REQ-51) — Given the delivery commit and a valid fixture workflow with all
  registered fields, When `python3 -I scripts/lint-instructions.py` runs, Then the
  delivery and fixture pass. Adding `foo` to the fixture still gives
  `metadata-unknown-field`, and malformed `reads`, `writes` or `called_by` blocks still
  give the appropriate metadata finding. A stray indented line under an unregistered
  key cannot bypass the checker.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-13 |
| REQ-03 | AC-02 |
| REQ-04 | AC-02 |
| REQ-05 | AC-03 |
| REQ-06 | AC-04, AC-05, AC-25 |
| REQ-07 | AC-01, AC-12 |
| REQ-08 | AC-02 |
| REQ-09 | AC-06 |
| REQ-10 | AC-04, AC-07 |
| REQ-11 | AC-03 |
| REQ-12 | AC-03, AC-08, AC-14 |
| REQ-13 | AC-09 |
| REQ-14 | AC-10 |
| REQ-15 | AC-11 |
| REQ-16 | AC-04 |
| REQ-17 | AC-14 |
| REQ-18 | AC-12 |
| REQ-19 | AC-12 |
| REQ-20 | AC-02 |
| REQ-21 | AC-02 |
| REQ-22 | AC-15 |
| REQ-23 | AC-11 |
| REQ-24 | AC-11 |
| REQ-25 | AC-11 |
| REQ-26 | AC-16 |
| REQ-27 | AC-08 |
| REQ-28 | AC-08 |
| REQ-29 | AC-08, AC-09 |
| REQ-30 | AC-11 |
| REQ-31 | AC-01, AC-11 |
| REQ-32 | AC-17 |
| REQ-33 | AC-05 |
| REQ-34 | AC-05 |
| REQ-35 | AC-18 |
| REQ-36 | AC-04 |
| REQ-37 | AC-19 |
| REQ-38 | AC-13 |
| REQ-39 | AC-09 |
| REQ-40 | AC-09 |
| REQ-41 | AC-20 |
| REQ-42 | AC-10 |
| REQ-43 | AC-19 |
| REQ-44 | AC-19 |
| REQ-45 | AC-21 |
| REQ-46 | AC-22 |
| REQ-47 | AC-23 |
| REQ-48 | AC-24 |
| REQ-49 | AC-25 |
| REQ-50 | AC-26 |
| REQ-51 | AC-27 |

Every AC-01–AC-27 names at least one REQ above.

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Spec 013 delivers interfaces that differ from its planned contract | Generator and meter disagree on input | Medium | Reconfirm the predecessor contracts and pin them in fixtures before implementation |
| Additional always-on load instructions approach the 1,200-word limit | Generation fails | Low | Verify the post-013 source before the split and use the measured body count in the size diagnostic |
| An operator bypasses sync with direct deployment or manual copying | The freshness gate is bypassed | Medium | Apply the gate to the supported sync entry point and spec 022 install; keep the standalone suite for maintainers |
| Deployment changes affect pinned sources | The guard or oracle rejects the delivery | High | Review and update exact inventory and dependency records under the Deployment contract |
| A sync fixture omits generated artifacts | Fixture fails at the gate | High | Use the complete or valid minimal source fixture defined in the Deployment contract |
| Every metadata change requires regeneration; stacked branches touching metadata conflict on generated files | Extra `--write`; restack conflicts | Medium | Extract-scoped input digests limit churn to real metadata changes; resolve a conflict by `--write` |
| Incorrect read or write metadata | Reference misleads | Medium | Review each entry against the workflow and exercise grammar and caller checks |
| Auxiliary files committed by accident | Noise in history | Low | `.gitignore` lines; AC-13 tree checks |

## Assumptions

- A-01 | Language of the spec | Resolved: English, with the original request preserved under Source | Source: owner instructions and `.ai/principles/coding.md:10-17` | Reversible: yes
- A-02 | Generator location (`bin/gen-docs.py` in the old text) | Resolved: `scripts/gen-docs.py`; no `bin/` | Source: ADR-0021 Decision 3 (`.ai/adr/0021-task-07-schedule-state-tool.md:74-86`); `scripts/README.md`; ADR at delivery | Reversible: yes
- A-03 | Runtime | Resolved: Python 3.11+, standard library only | Source: ADR-0009 Decision 6 (`:243-244`); existing helpers (`scripts/README.md` run-log timing) | Reversible: yes
- A-04 | Source root | Resolved: `--root` or the script's own checkout; `ORCHESTRAIL_HOME` not consulted | Source: best practice, smallest choice (a maintainer tool must not write into another checkout implicitly) | Reversible: yes
- A-05 | Machine-readable status format | Resolved: existing anchored vocabulary lines plus the phase and plan anchors, with meanings from an adjacent table | Source: `.ai/principles/coding.md:55-57`; spec 009 C-4; ADR at delivery | Reversible: yes
- A-06 | Canonical status file after 011 | Resolved: locate the canonical file by its unique headings and preserve its separate finalization anchor (A-55) | Source: `rules/contract-phases.md:158-329`, 011 DM-10 | Reversible: yes
- A-07 | Transitions in `statuses.md` | Resolved: not rendered; the reference links to the canonical section | Source: old §4.2 ("not a new transition engine"); spec 009 D-05 (no transition table) | Reversible: yes
- A-08 | Duplicate status anchors | Resolved: tolerate repeated values in the same order and reject divergence | Source: `rules/contract-phases.md:218-220`, `rules/contract-state-files.md:231-232`; canonical owner remains the phase contract | Reversible: yes
- A-09 | Input hashing | Resolved: extract-scoped digests for workflows and rules, whole-file digests for always-on parts | Source: best practice — whole-file digests would stale the manifest on every body edit and conflict across stacked branches (`rules/contract-git-flow.md` stack model); ADR at delivery | Reversible: yes
- A-10 | `generator_version` in the manifest | Resolved: omitted; `generator.sha256` identifies the generator | Source: best practice (a version without a bump rule adds nothing) | Reversible: yes
- A-11 | Lock policy | Resolved: `fcntl.flock`, non-blocking, no stale takeover | Source: ADR-0021 Decision 2 | Reversible: yes
- A-12 | Recovery strategy | Resolved: treat journal-recorded old/new digests as owned and republish from current inputs; no roll-forward from temporary files | Source: best practice, smallest correct choice (generation is deterministic) | Reversible: yes
- A-13 | List-field grammar | Resolved: `[]` or block items of JSON strings | Source: best practice (parseable with the standard library) | Reversible: yes
- A-14 | `reads`/`writes` semantics and grammar | Resolved: Location grammar with four area tokens and five placeholders, no conditions | Source: old §4.1 ("relative paths or named area patterns"); `docs/USAGE.md:510-565` shows the kinds of entries in use | Reversible: yes
- A-15 | External entry point in `called_by` | Resolved: literal `user` | Source: old §4.1 ("external entry point distinguishable from an internal name"); best practice | Reversible: yes
- A-16 | Consistency with prose `Called by:` lines | Resolved: name sets must match when the line exists | Source: `.ai/principles/architecture.md` P6 ("a statement in two places is a defect"); `.ai/principles/coding.md:22` keeps the line | Reversible: yes
- A-17 | Size limits enforced by the generator | Resolved: only 1,200 words per always-on body (A-42); 300/700/6,000 remain with their owners | Source: spec 011 REQ-32 (300) and REQ-54 (1,200); spec 013 REQ-01 (700, 6,000); `.ai/principles/architecture.md` P6 (one owner per statement) | Reversible: yes
- A-18 | Installation record and the 1,200-word limit (superseded by A-42) | Resolved: the limit applies to the generated file; the appended installation record is not counted by the generator | Source: best practice; deployed-file limits belong to 09 | Reversible: yes
- A-19 | Templating | Resolved: plain concatenation, no placeholders | Source: old REQ-11 (template is not code) | Reversible: yes
- A-20 | Installation record location | Resolved: deployment engine appends the existing record to generated instructions | Source: `rules/contract-run-log.md:117-124`, `scripts/deploy-skills.py:547-552` | Reversible: yes
- A-21 | Capability declaration in always-on instructions | Resolved: embed the declaration text as one block and derive the matrix from its records | Source: original request, `scripts/deploy-skills.py:547-552`, 013 always-on composition | Reversible: yes
- A-22 | Harness discovery (superseded by A-43) | Resolved: every non-hidden directory under `harness/` that contains `capabilities.md` (refined by A-40) | Source: ADR-0009 Decision 2 ("`sync.sh` iterates the directory") | Reversible: yes
- A-23 | Reference documents in `rules.md` | Resolved: names and skill names only | Source: spec 013 owns their schema; smallest choice | Reversible: yes
- A-24 | Manual deduplication scope | Resolved: `docs/USAGE.md` command, rule and workflow tables and status vocabulary lines; `docs/PIPELINE.md` excluded | Source: old REQ-06 names `docs/USAGE.md` only | Reversible: yes
- A-25 | Plan mode, JSON report, diff output | Resolved: not delivered | Source: old §5 marks them optional ("may") | Reversible: yes
- A-26 | Read-only check concurrency | Resolved: superseded by A-57 | Source: mixed-generation race during publication | Reversible: yes
- A-27 | Input normalization | Resolved: reject invalid UTF-8, BOM and CR | Source: old REQ-05 ("silent filling is forbidden"), best practice | Reversible: yes
- A-28 | Test seams | Resolved: two environment variables, inert unless set | Source: spec 009 precedent (`STATE_TOOL_TEST_RESUME`) | Reversible: yes
- A-29 | Validator registration | Resolved: superseded by A-33 | Source: ADR-0029 Decision 3 | Reversible: yes
- A-30 | Content checks after the split | Superseded by A-36 | Source: spec 011 DM-10 already maps both pre-split files to `harness/<name>/always-on.md` | Reversible: yes
- A-31 | Step ordering (superseded by A-44) | Resolved: integers ascending then `-`; follows whatever 09 permits | Source: spec 011 REQ-13 | Reversible: yes
- A-32 | Capability declaration syntax (the previous 09 text listed facts only) | Resolved: `name:`-started capability records as in `harness/claude/capabilities.md:31-37`; other lines ignored; limitations not rendered | Source: existing record form in the repository; best practice, smallest choice; adoption requested from 011 (Q-04) | Reversible: yes
- A-33 | Check placement and suite | Resolved: sync gates deployment with `--check`; the suite is standalone and keeps the full validator unchanged | Source: ADR-0029 Decisions 2 and 3 and ADR-0019 Decision 3 | Reversible: yes
- A-34 | Bounded call repetition (old REQ-11 and AC-11: "preserved stop condition, checked separately") | Resolved: call cycles are accepted and listed separately under `## Call cycles`; their stop conditions are prose and are not verified by the generator | Source: REQ-20 (no prose parsing); old REQ-11 (metadata is data); narrowing recorded here | Reversible: yes
- A-35 | Caller agreement | Resolved: compare only the leading caller list | Source: `workflows/atomic-execution-tests.md:8`, `workflows/suggest-commit-message.md:8` | Reversible: yes
- A-36 | Validator content checks on always-on text | Resolved: no validator change; the generated file keeps spec 011's path and full text | Source: spec 011 DM-10 (`rules/global-claude.md`, `templates/codex-global-AGENTS.md` → `harness/<name>/always-on.md`); ADR-0019 Decision 3 (frozen inventory) | Reversible: yes
- A-37 | Front matter grammar (the previous 09 and 11 texts gave examples only; now 011 DM-2/DM-3 and 013 DM-1, A-51) | Resolved: the line grammar under Data Model → Workflow metadata, covering both examples | Source: best practice (standard-library parser, strict rejection per old REQ-11) | Reversible: yes
- A-38 | Provenance line and the size limit | Resolved: one 11-word provenance line, counted toward 1,200 | Source: best practice (short line); counted as part of the body per spec 011 REQ-54 (A-42) | Reversible: yes
- A-39 | Way out of a stuck journal | Resolved: `--write --force` resolves mismatches and unreadable journals | Source: old REQ-13 (explicit regeneration after review) | Reversible: yes
- A-40 | Retiring a harness (superseded by A-43) | Resolved: delete `capabilities.md` and the header; the owned `always-on.md` becomes an orphan | Source: best practice; makes REQ-39 reachable | Reversible: yes
- A-41 | Python at deploy time | Resolved: use the existing Python 3.11+ sync preflight for the generator | Source: `scripts/sync.sh:48-56`; ADR-0009 Decision 6 for workflow runtime boundaries | Reversible: yes
- A-42 | What the 1,200-word limit counts (2026-11-14) | Resolved: the always-on body — provenance line, header and core — without the embedded declaration and without the installation record | Source: spec 011 REQ-54, Terminology (Always-on body) and Notes → Spec 021 alignment | Reversible: yes
- A-43 | Harness definition and retirement (2026-11-14) | Resolved: spec 011 DM-5 — non-hidden pattern-named directory with `deploy.env`; `capabilities.md` without `deploy.env` is `adapter-incomplete`; an orphaned `always-on.md` alone is ignored as a harness; retiring deletes `deploy.env`, `capabilities.md` and the header | Source: spec 011 DM-5 ("the only harness definition") | Reversible: yes
- A-44 | Step grammar and order (2026-11-14) | Resolved: spec 011 DM-3 pattern and sort order (`"-"`, integer, decimal, letter) | Source: spec 011 DM-3 ("binding for every listing of workflows, spec 021's command reference included") | Reversible: yes
- A-45 | Capability records adopted (2026-11-14) | Resolved: the A-32 grammar is now spec 011 DM-4's; extension records render like canonical ones | Source: spec 011 DM-4, A-04, REQ-67 | Reversible: yes
- A-46 | Owner of `loads` graph checks (2026-11-14) | Resolved: spec 013's meter owns target, section and cycle checks over the whole load graph; the generator parses `loads` for rendering only | Source: spec 013 REQ-11, REQ-18, REQ-20, A-04 (workflows are never load targets); single-owner rule, `.ai/principles/architecture.md` P6 | Reversible: yes
- A-47 | Behaviour availability in the matrix (2026-11-14) | Resolved: `## Behaviours` section computed from the DM-4 behaviour table and records; validity of `Requires` keys stays spec 011's check | Source: spec 011 DM-4, REQ-67 and Notes → Spec 021 alignment | Reversible: yes
- A-48 | Gate location after spec 022 (2026-11-14) | Resolved: spec 022 owns the position (its REQ-64) and also gates its engine (its REQ-40); this spec owns the command and exit semantics | Source: spec 022 REQ-39, REQ-40, REQ-64 | Reversible: yes
- A-49 | Rules and workflows added by later specs (12–18) (2026-11-14) | Resolved: no per-spec knowledge — the generator enumerates `workflows/*.md` and top-level `rules/*.md`, takes kinds from the DM-2 prefix and phases/steps from DM-3, so files named under spec 011's Notes → Files and sections created after this spec (for example `atomic-execution-repair`, step `4`) render without change | Source: spec 011 Notes → Files and sections created after this spec; DM-2, DM-3 | Reversible: yes
- A-50 | `loads` on rules (2026-11-14) | Resolved: accepted and parsed, not rendered | Source: spec 013 DM-1, REQ-22; spec 011 DM-2 registered extension key | Reversible: yes
- A-51 | Plain-value grammar (2026-11-14) | Resolved: inside `loads`, 013 DM-1's `[A-Za-z0-9_./-]+`; top-level scalars keep spec 011 DM-2's broader grammar, because 011 owns those fields and descriptions contain spaces and colons | Source: spec 013 DM-1; spec 011 DM-2 | Reversible: yes
- A-52 | Who changes the meter's always-on composition (2026-11-14) | Resolved: this delivery (Scope item 11, REQ-50), in the change that embeds the declaration | Source: spec 013 A-11 and its always-on composition paragraph (Contracts → Graph resolution), which name 021 REQ-50 as the change; spec 013 Notes → "Ownership statements for spec 021"; spec 013 is delivered first (Preconditions). No conflict between the specs | Reversible: yes
- A-53 | Registration of spec 021's front-matter keys in spec 011's checker (2026-11-14) | Resolved: part of this delivery (Scope item 12, REQ-51) | Source: spec 011 DM-2 ("Until the owning spec registers its validator in the checker, an extension key is `metadata-unknown-field`") and DM-3 | Reversible: yes
- A-54 | Metadata of files added by specs 014–17, and the parts of 09, 11, 16 and 20 this spec depends on (2026-11-14) | Resolved: the rule parser (REQ-49) accepts every key those specs prescribe for rules — `description`, `load: on-demand` and an optional `loads` (014 REQ-46, 017 REQ-38, 016 REQ-47, 019 REQ-63; 015 A-02 for `contract-checkpoints` and `contract-delta-operations`); the workflow parser (REQ-23, REQ-51) accepts `description`, `phase` and `step` for the workflow 019 adds (`atomic-execution-repair`, `phase: atomic-execution`, `step: 4`, matching 011 DM-3) and `loads` where 13, 15, 14 and 17 add entries. No prescribed key is rejected. One consequence: those specs do not prescribe `reads`, `writes` or `called_by` for that workflow, which this spec requires of every workflow, so its front matter gets `metadata-missing-field` until the delivery that adds the file also adds the three keys (`called_by` naming `spec-run`, with its `Called by:` line starting with the backticked command, REQ-35); the generator needs no change. Nothing in this design depends on the 13 items under revision in parallel (the stop wording of 011 REQ-37, the rule for extending its closed `requirement` set in 011 REQ-69, a decision on split targets that 09 cites from spec 013); 09 is cited only by the ids already used. Spec 011 itself holds no Q-07 (verified). Spec 018's `sub-agent-effort` record is accepted with `state: unknown` and renders `unavailable` in `## Behaviours` (REQ-48, AC-24). Spec 013 agrees with A-52. Spec 022 keeps both gates (REQ-22) | Source: specs 014, 015, 017, 016, 019 front-matter sections; 011 DM-2, DM-3; 018 DM-1; 013 A-11; 022 REQ-64 | Reversible: yes

- A-55 | Finalization status scope | Resolved: include its existing anchored status, preserving its dedicated authority section and leaving operation checkpoints out of the reference | Source: `rules/contract-phases.md:320-329` and ADR-0029 migration rules | Reversible: yes
- A-56 | First publication over handwritten bodies | Resolved: allow the managed notice target substitution and preserve other instruction lines; use one verified force publication in an isolated checkout, with the ordinary ownership checks thereafter | Source: ADR-0009 Decision 6 and P4, smallest reversible ownership handover | Reversible: yes
- A-57 | Concurrent checks and interrupted writes | Resolved: read-only lock or absence check, schema-checked bounded ownership, journal durable before target staging, manifest last | Source: P4, ADR-0021 Decision 2 and ADR-0028 deployment recovery precedent | Reversible: yes
- A-58 | Current preflight order and peer boundary | Resolved: generator follows existing finalization checks, precedes the separate context gate, and leaves installer and release ownership with their specs | Source: `scripts/sync.sh:48-95`, 013 Contracts → Deployment, 022 REQ-39, REQ-40, REQ-64, and 023 RC-03 and RC-06 | Reversible: yes
- A-59 | Source metadata and provenance | Resolved: require the 013 schema-1 predecessor and keep its load graph checks separate, validate workflow-only extension blocks, include adapter membership in the manifest without parsing target assignments | Source: 013 DM-1, 011 DM-2–DM-5 and current linter `scripts/lint-instructions.py:15-39,709-749` | Reversible: yes
- A-60 | Manual inventory detection | Resolved: recognize delivered rule stems and restrict status table detection to the status quick reference | Source: `docs/USAGE.md:775-792,862-905`, scope of original REQ-06 | Reversible: yes

- A-61 | Generator identity for an alternate source root | Resolved: generation modes require byte equality between the executing and source-root generators; profile mode has no generation provenance | Source: REQ-02 and ADR-0009 Decision 6 | Reversible: yes
- A-62 | Concurrent writes and deployment | Resolved: require a stable selected source for sync after point-in-time preflight and repeat ownership comparison before each publication mutation | Source: ADR-0029 preflight model and P4 | Reversible: yes
- A-63 | Manual and domain alignment | Resolved: preserve the operational manual text required by existing checks and update both always-on domain entries | Source: `scripts/validate-contracts.sh:1497-1511`, `.ai/principles/domain.md:38`, 013 REQ-21 | Reversible: yes
- A-64 | Decoded metadata safety | Resolved: reject values that cannot encode into single-line UTF-8 records; keep heading validation with the context meter | Source: REQ-02, REQ-11 and 013 DM-1 | Reversible: yes
- A-65 | Regression fixtures and supported platforms | Resolved: preserve the mandatory finalization sync suites and demonstrate publication and recovery on Linux and macOS with the same fixture suite | Source: `scripts/sync.sh:66-69`, the Deployment contract and portability target | Reversible: yes

## Decisions

N/A — this refinement used auto mode. Binding historical decisions include ADR-0009
Decisions 2 and 6, ADR-0021 Decisions 2 and 3, and ADR-0029 Decisions 1–3.

## Clarifications

### Session 2026-11-13

No questions were asked (auto mode, owner unavailable by standing instruction). Gaps were
resolved as A-01–A-41; unresolved items are Q-01–Q-05.

### Session 2026-11-14

No questions were asked. A reconciliation pass aligned this spec with the final specs 011,
11 and 21 (A-42–A-54); Q-01, Q-02 and Q-04 were resolved by those specs.

### Session 2026-12-02

No questions were asked in auto mode. The owner authorized in-place refinement and requested
alignment with the delivered instruction migration, current canonical sources and adjacent
specifications. A-55–A-65 record the remaining choices.

## Open Questions

- Q-01 | Resolved 2026-11-14 (A-44) | Spec 011 DM-3 defines step values and ordering.
- Q-02 | Resolved 2026-11-14 (A-42) | The 1,200-word limit applies to the body only.
- Q-03 | Non-blocker | Should the command index and status glossary in `docs/PIPELINE.md`
  also link to generated references? Those sections remain out of scope here.
- Q-04 | Resolved 2026-11-14 (A-45) | Spec 011 DM-4 defines capability records.
- Q-05 | Non-blocker | Should a future separately approved inventory change register the
  freshness gate in the full validator? This spec's release and sync gates do not depend on it.

## Notes

- Dependencies: delivered 011 for naming, workflow and adapter metadata, capability
  records and deployment. Spec 013 supplies `loads`, reference skills and the context meter
  before implementation. Workflows do not invoke the generator at runtime.
- Shared acceptance gates G1–G8 apply (`.ai/specs/README.md` → "Shared acceptance gates"); G6 is met by the
  fixture suite; no paid run is needed.
- Hint (nonbinding): parse, render, compare and publish as separate functions testable
  without the command line. The `loads` parser lives inside `gen-docs.py` (the generator
  digest covers only that file and runs under `python3 -I`).
- Hint (nonbinding): suggested subtasks — (1) metadata schema and parser with fixtures,
  (2) renderers, (3) check/publish/recovery, (4) always-on split and sync change with
  source-guard re-pinning, (5) manual cleanup and delivery records.
- Rejected: a dedicated data block for statuses (a second vocabulary definition beside the
  anchored lines); whole-file input digests (churn); deleting edited outputs without
  `--force`; rendering the installation result into the generated file (it is dynamic).
- Peer contracts: 022 consumes `--profile <name>`, `--check` and the generated always-on
  bytes (022 REQ-39, REQ-40, REQ-64). It owns the profile sources and installer.
  023 consumes the current generated references and capability matrix and calls the check
  in its release gate (023 RC-03, RC-06). It owns public documentation and release verification.
  This delivery owns the 013 meter composition change under REQ-50.

### Change log

- 2026-11-06 — implementation/state reconciliation: Owner-authorized source review at
  `23bded3d96d9c562d16eb7e90285414f4412ac79`: record delivered scope, remaining
  obligations, and verification limits in the Implementation review above. Preserve
  requirement/acceptance identifiers and historical decisions; repair current local
  references where needed.
- 2026-11-13 — English refinement: REQ-01–REQ-15 and AC-01–AC-12 restated; REQ-16–REQ-47
  and AC-13–AC-23 added; status source, generator path, manifest and publication contracts
  fixed.
- 2026-11-14 — reconciliation with final specs 011, 013 and 023: peer citations by REQ/DM id;
  size limit counts the always-on body (011 REQ-54); step grammar and order (011 DM-3);
  harness definition and retirement (011 DM-5, `adapter-incomplete`); records adopted (09
  DM-4) with extension records and a `## Behaviours` matrix section (REQ-48, 011 REQ-67);
  `loads` grammar, heading-path sections and plain values per 013 DM-1; `loads` accepted on
  rules (REQ-49); `loads` target, section and cycle checks left to 11 (REQ-23 narrowed,
  REQ-24 restated, `load-cycle` withdrawn); deployment handover and gate ownership after
  21 stated; AC-24–AC-27, REQ-48–REQ-51 and A-42–A-53 added; Scope items 11 (meter counts the
  embedded declaration once) and 12 (extension-key registration) added; Q-01, Q-02, Q-04
  resolved.
- 2026-11-14 — second reconciliation pass: A-52 and Scope item 11 cite spec 013's A-11 and its
  always-on composition paragraph (11 agrees that this delivery changes the meter, REQ-50),
  not the withdrawn "013 Q-03 point 1"; REQ-22 and Notes state that the deployment keeps both
  the generator gate and spec 013's meter gate (023 REQ-64 owns their position); REQ-48 and
  AC-24 settle `state: unknown` records (`unavailable`, accepted without runtime, verified or
  evidence); metadata of files added by specs 014–17 checked against REQ-23, REQ-49 and REQ-51,
  no key rejected, missing `reads`/`writes`/`called_by` on `atomic-execution-repair` recorded
  (A-54); spec 011's open decisions do not affect this design; spec 013's `loads` citation
  changed from REQ-03 to DM-1; no line-number citations of specs 012 and 015–18 exist in
  this spec.
- 2026-11-14 — independent final review: A-08 states that spec 011 keeps the duplicate status line; citations of 013 DM-3 and 011 DM-3 corrected; gate order and environment isolation aligned with 11 and 09; examples use delivered names; identity-ledger follow-up; stale citations corrected.

- 2026-12-02 — reconciled canonical rule and adapter sources with delivered 011, preserved
  the 013 implementation dependency and installer/release boundaries, and specified
  generation ownership, crash recovery and preflight coverage for both sync paths.

## Readiness Checklist

| # | Check | Result |
|---|---|---|
| 1 | Goal is one outcome paragraph | PASS — states the generated reference and freshness outcome |
| 2 | Concrete exclusions | PASS — peer contracts, omitted content and historical scope are explicit |
| 3 | Stable EARS requirements | PASS — REQ-01–REQ-51 have observable behaviour |
| 4 | Two-way traceability | PASS — every requirement and acceptance identifier is mapped |
| 5 | Observable acceptance criteria | PASS — disposable fixture cases and named delivery checks |
| 6 | Measurable non-functional targets | PASS — deterministic, offline, portability, safety and size checks; performance target N/A |
| 7 | Data model and interfaces | PASS — source schema, manifest, recovery, CLI, rendering and deployment are specified |
| 8 | Boundary and failure modes | PASS — includes stale and malformed state, concurrency, crash, retry and force |
| 9 | Ambiguities resolved or recorded | PASS — A-01–A-65 and Q-01–Q-05 |
| 10 | No blocker question | PASS — both open questions concern separate follow-up work |
| 11 | Verified existing-source citations | PASS — deployment, metadata, rule, manual and fixture anchors checked at `a91f627` |
| 12 | Domain terminology | PASS — workflow, rule, capability and provenance terms defined |
| 13 | Feature-sized scope | PASS — five plausible implementation subtasks in Notes |
| 14 | Devil's Advocate review | PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none |

Verdict: **READY FOR DEVELOPMENT**. Implementation follows delivery of spec 013.
Review the specification before implementation. Automated readiness does not constitute sign-off.
