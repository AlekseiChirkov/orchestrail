# Workflow re-architecture: simpler call tree, tiered context, and reusable testing methods

> Version 10. Supersedes `master-prd-v9.md` (retained). Round-9 critique (`critique-09.md`): 0
> BLOCKER, 1 MAJOR (N21), 0 MINOR; N19/N20 resolved (A.1–A.5 diffed clause-by-clause and found
> faithful). Round-10 changes: N21 — 038's Confidentiality NFR was not reproduced ("synthetic data"
> had 0 hits in v9) and A.6 falsely claimed it was "carried in the NFR table and REQ-T2". Re-audited
> ALL of A.6 and every coverage claim against the text and found the NFR coverage partial beyond
> confidentiality. Fixed: added a **Confidentiality** NFR row (isolated pilot fixtures, synthetic
> data, artifacts under the project evidence policy, run-log within the existing telemetry contract)
> and a **Bounded short method** NFR row, and augmented the **Reproducibility** and **Harness
> compatibility** rows to carry 038's full clauses (content-bound receipts, isolated trees,
> controlled dependencies, all mandatory project checks; test existing quick handoffs; report live
> provider evidence separately). Bound confidentiality to REQ-T12/Appendix A.5 and extended AC-T5 to
> assert it. Corrected A.6's NFR bullet to name each row/appendix precisely and softened the Data
> Model "every field" wording. Round-8 history below.
>
> Version 9. Supersedes `master-prd-v8.md` (retained). Round-8 critique (`critique-08.md`): 0
> BLOCKER, 1 MAJOR (N19), 1 MINOR (N20); N17/N18 resolved. Round-9 changes: N19 — the PRD referenced
> "the selection table" (and "the frozen protocol") but reproduced neither, so an implementer
> driving from the Master PRD alone could not build `test-method-select`/the pilot without opening
> spec 038 (which will NOT be implemented separately). Added a normative **Appendix A — Absorbed
> spec-038 content**, reproducing the selection table + governing rule (A.1), the calibration
> procedure (A.2), the activation & recovery contract (A.3), the review-and-integration rules
> (A.4), and the 4-step pilot comparison protocol (A.5), and bound REQ-T4/T5/T7/T8/T9/T12 and the
> skill contract to the in-document appendix rather than to 038. Verified every normative 038
> passage is now reproduced or restated in the PRD (audit list in the response log). N20 — fixed
> the header-prose mislabel "REQ-C5 + AC-C5" → "REQ-C7 + AC-C7" (REQ-C5 is the budget requirement,
> AC-C4; the relocation is REQ-C7/AC-C7) and swept for similar errors (none). Round-7 history below.
>
> Version 8. Supersedes `master-prd-v7.md` (retained). Round-7 critique (`critique-07.md`): 0
> BLOCKER, 1 MAJOR (N17), 1 MINOR (N18); N15/N16 resolved. Round-8 changes: N17 — verified that
> `measure-context.py:1112` emits `reference-orphan` unless a **top-level rule or workflow** cites a
> `rules/reference/` file, and that the `cited` set is built only from rules'/workflows' `loads:`
> entries and body backtick-spans (`:1048-1068`) — `harness/<h>/capabilities.md` is neither, so
> v7's "cited from `capabilities.md`" would have failed `validate-contracts.sh`. Fixed: REQ-C7/AC-C7
> and the skill-table row now cite the relocated reference in **prose from `contract-git-enforcement`**
> (218 words — room under the 700-word rule cap; `contract-git-flow` is already at 700) via a
> `` `ref-git-rails-residual-risks` `` backtick span, which enters `cited` without a `loads:` entry
> (references cannot declare `loads:` — `:239`), so the ≤4840 saving is preserved; AC-C7 now asserts
> the `reference-orphan` check passes. N18 — added the measured **codex** session core
> (`always_on_words` = 3768, no X1–X20 table, already under the 6000 cap) to the budget and stated
> the goal-2 outcome per harness (claude gets the REQ-C7 cut; codex does not, but shares the other
> levers). Round-6 history below.
>
> Version 7. Supersedes `master-prd-v6.md` (retained). Round-6 critique (`critique-06.md`): 0
> BLOCKER, 1 MAJOR (N15), 1 MINOR (N16). Round-7 changes: the session core is no longer exempted
> from reduction (N15). Verified against the repo that the git-rails **X1–X20 residual-risk table
> + limitations prose (~998 words, measured)** in `harness/claude/capabilities.md` is referenced
> by **no rule and asserted by no test** (the two binding tests pin the `## git-rails` heading and
> the separate `capture-wrapper:` line, both of which stay), while the capability **records**
> (`hooks: yes`, `installation-result`, …) MUST stay always-on because rules read them there
> (`contract-phases` §77, `contract-run-log-routing`, `contract-git-flow`/`-enforcement`). Added a
> **committed** requirement (REQ-C7 + AC-C7) to relocate that residual-risk table to an on-demand
> reference under `rules/reference/`, cutting the per-spawn session core from 5816 to ≤4840 words
> — the **largest committed token win** (×2 spawns/leaf disabled, up to ×4 enabled), recomputed
> through the budget table, enabled-path estimate and bottom line. Deeper trims (git-rails
> semantics; capability records) and the per-leaf **re-spawn count** (2–4) are surfaced as owner
> decisions OQ-8 and OQ-9 with trade-offs, not assumed. N16: swept the three stale merge
> references (call-tree item 3, NFR harness-compatibility, reviewer-closure estimate) and
> reconciled every figure. Round-5 history below.
>
> Version 6. Supersedes `master-prd-v5.md` (retained). Round-5 critique (`critique-05.md`): 0
> BLOCKER, 1 MAJOR (N12), 2 MINOR (N13, N14). Round-6 changes: the state-family merge is **dropped
> from committed scope** — verified that `scripts/deploy-skills.py:487` rejects a reused target
> (`targets.intersection(new)`) and the name-map has no many→one row, so a 3→1 merge is
> structurally unencodable; since the merge saves ~0 words (only −2 objects) it is not worth a
> deploy-tool/validator contract change, so it moves to owner option OQ-6 (gated on a failing-
> check-first name-map extension) and Phase 1 is restructured around the real tiering/conditional
> work (N12). N13: the "spec 013 already shortened prose" claim is corrected — 013 did reports/
> references, not the 42 workflow bodies; body-trimming is surfaced as a measured but unpursued
> lever (Implementer bodies 4661 words, Validator 3810) with its goal-4 risk, as OQ-7. N14: units
> normalized (Problem §1 and Decision 4 label the legacy line figure and give the word figure).
> Round-4 history below.
>
> Version 5. Supersedes `master-prd-v4.md` (retained). Round-4 critique (`critique-04.md`): 0
> BLOCKER, 2 MAJOR (N9, N10), 1 MINOR (N11). Round-5 changes: added an up-front owner bottom-line
> on token spend (N11); replaced the bare "irreducible" claim with a **measured** analysis (N9) —
> section-scoping is proven inert (`contract-loads §56`: a sectioned load loads the whole skill;
> the tool reports `selected == upper` for every workflow), and the per-agent large-rule table
> shows rule-splitting cannot shrink the union because the agent's three steps collectively need
> the core rules; rule-splitting is offered as owner option OQ-5 with its measured ceiling and its
> conflict with goal 3; and the enabled full-method path is now **quantified** (N10: ~9700 words
> per reviewer spawn) with a **consolidated reviewer placement decided** (pre-GREEN omission+RED in
> one retained sealed reviewer, candidate evidence a separate delivery-bound reviewer — 2 spawns
> for a delivery-bound full leaf, 1 standalone, 0 short), preserving 038 independence. Round-3
> history below.
>
> Version 4. Supersedes `master-prd-v3.md` (retained). Round-3 critique (`critique-03.md`): 0
> BLOCKER, 2 MAJOR (N5, N6), 2 MINOR (N7, N8), all accepted. Round-4 changes: **all budget
> numbers re-derived with the canonical `scripts/measure-context.py` (words per harness,
> principles AND `rules/reference/` included)** — the metric the enforcing guard uses — replacing
> the bespoke line scripts that silently dropped `principles/testing-standards.md` (N5). The
> honest finding (N6): the per-leaf mandatory rule load is **largely irreducible** (26635 words;
> the agent unions have no safe mandatory→conditional move left, and spec-run's only genuine
> single-repo drop is `contract-git-repositories`, ~632 words / ~2%). Goal(b) and the budget
> table are reset to these honest numbers; the token story is reframed around preventing
> regression and preserving context-packet reuse, not shaving rule closures. REQ-C4/AC-C4 now
> require the guard to **fail loud** on an unresolved mandatory path (N7); the stale ≤2300 Risks
> row is fixed (N8). Round-1/2 history: both BLOCKERs and N1-N4 resolved in v2/v3.

## Source

Owner request, 2026-12-17: design the best workflow architecture that manages context and
token spend efficiently, implements tasks with as little rework/redesign/bugs as realistically
possible, simplifies the skill call tree started by `/deliver-spec` and `/spec-run`, removes
redundant or over-fragmented skills/rules, and introduces new reusable, standalone-callable
testing-methodology skills. The goals of `.ai/specs/038-testing-method-integration.md` are
**not** to be delivered separately; they are absorbed here (see `## Testing-methodology
skills` and the 038 traceability tables). Measurements in the companion `evidence.md` are the
factual base; every quantitative claim traces there.

## Bottom line for the owner (read this first)

On **token spend (goal 2)**, measured with the repo's own `scripts/measure-context.py` (words,
claude harness, principles included):

- **Reduced — the largest committed cut (session core, per spawn):** the session core is re-paid
  on **every** sub-agent spawn, so at 5816 words it is the biggest repeated per-leaf cost. Most of
  it is obligations and capability records that a worker needs, but the git-rails **X1–X20
  residual-risk table + limitations prose (~998 words, measured)** is pure documentation that no
  rule reads and no test pins. Relocating it to an on-demand reference (REQ-C5) cuts the per-spawn
  core to ≤4840 words — **−976/spawn**, i.e. ~−1952 words/leaf disabled (2 spawns) and up to
  ~−3904/leaf enabled (4 spawns). This single move saves more per leaf than every other committed
  change combined.
- **Reduced:** spec-run's resident rule load also drops ~2% in single-repository mode (one
  multi-repo rule made conditional, 632 of 27655 words).
- **Held flat (not reduced):** the per-leaf agent rule load (26635 words across the Implementer
  and Validator agents) is **not** meaningfully reducible. Two reduction levers were measured and
  found empty: section-scoped loading loads the whole skill by contract (zero reduction), and
  splitting large rules does not shrink the per-agent union because the agent's three steps
  collectively need the core rules. The architecture therefore **holds this flat and guards
  against regrowth** (the guard that spec-run lacked while it grew to 27655 words).
- **The non-rule token win is already shipped and preserved:** the context packet (spec 014) keeps
  the non-rule context (spec, state, code) from being re-read in every sub-agent. The restructure
  **preserves** this; it does not add to it.
- **Spawn count is an owner decision, not a fixed given (OQ-9):** because the session core is paid
  per spawn, the 2–4 spawns/leaf multiply it. Reducing spawns would save the core again but trades
  against the Validator isolation and RED report-and-wait independence that buy goal-4; the owner
  decides the trade-off.
- **Can increase — by design — when testing methods are enabled:** a full-method leaf adds
  independent-reviewer sub-agent spawns (estimated ~8740 words each, with the trimmed core). With
  the consolidated placement chosen here, a delivery-bound full leaf adds ~2 spawns (~+17480 words,
  ~+48% over the ~36315-word per-leaf total incl. the trimmed session core); a standalone full leaf
  ~1 spawn; a short leaf 0. This buys the quality (goal 4). Disabled projects pay nothing (parity).
  The owner should approve goal-4's cost consciously: **quality is bought with tokens here.**

On **fewer skills (goal 3)**: measured honestly, there is almost nothing safe to remove. No rule
file is dead (evidence §4). The only measured-safe consolidation is the state family (−2 of 78
objects), and even that is **not cheaply doable**: the deploy name-map cannot express a many→one
merge (verified against `scripts/deploy-skills.py`), so it would need a tooling contract change
for a ~0-word gain — deferred to OQ-6. Meanwhile the new testing-method skills *add* objects. So
goal 3 nets roughly flat; the honest framing is "nothing redundant to delete," not "many skills
removed."

Net: this PRD delivers goal 2 through (1) a **committed per-leaf cut** from relocating the
session core's residual-risk documentation (~−1952 to −3904 words/leaf, the largest single win),
(2) a ~2% spec-run cut, (3) **regression-prevention + preserved packet reuse** on the rule
closures, and (4) an honest, bounded, optional cost increase on the enabled quality path. It does
**not** claim a large reduction in per-leaf *rule* tokens, because the measurement shows there is
none to claim — the big per-spawn win is in the session core, not the rule unions. If the owner
wants still more, OQ-5 (rule-splitting), OQ-7 (body-prose shortening), OQ-8 (deeper session-core
trim) and OQ-9 (fewer spawns) are the remaining measured routes, each with trade-offs below.

## Context & Problem

Measured in `evidence.md`:

1. **Not loop duplication — loop-definition duplication (corrected in v2).** `spec-run` (1014
   own lines; transitive mandatory closure 41 rules, 27655 words by the canonical tool —
   2400 lines by the superseded line diagnostic) and the standalone
   orchestrators `/atomic-execution` (736) and `/atomic-validation` (511) each state the same
   per-leaf **order and TDD gates**. They are **not** interchangeable control flow:
   `/atomic-execution` runs tests→implement→finalize straight through in one context and
   declares itself "a progress marker for an active caller, not a phase handoff"
   (`workflows/atomic-execution.md`), spawning no sub-agent and returning nothing between RED
   and GREEN. `spec-run` instead spawns a fresh Implementer, interposes a **RED
   report-and-wait checkpoint** (the orchestrator receives the RED digest, creates the
   test-only commit, then sends the GREEN continuation — `spec-run.md:590-654`), binds
   dispatch/report receipts to the literal skill name, and spawns a **separate, isolated
   Validator** forbidden the Implementer's report (`spec-run.md:712`). Those boundaries are
   spec-run's purpose. The genuine duplication is only the **order list + TDD-lifecycle rule
   text**, not the loop control (evidence §6).
2. **Repeated loading is the token cost, and most of it is irreducible.** Measured with the
   canonical `scripts/measure-context.py` (words, claude harness, principles included —
   evidence §2a): a leaf's fixed mandatory rule load is **26635 words** (Implementer agent
   union 14056 + Validator agent union 12579), re-paid per leaf, plus **5816 words of session
   core re-paid on every spawn** (2 spawns/leaf disabled, up to 4 enabled — so the session core
   is the single largest repeated per-leaf cost, larger than the 4661-word Implementer bodies).
   Making *rules* conditional helps little: the agent unions already exclude their mode-specific
   rules, and spec-run's only genuine single-repo drop is `contract-git-repositories` (632 words,
   ~2%). But the session core is **not** all irreducible: its `harness/claude/capabilities.md`
   (2051 words) carries the git-rails **X1–X20 residual-risk table + limitations prose
   (~998 words, measured)** — pure agent-facing documentation that **no rule reads and no test
   pins** (the two tests in `check-capture-output.py` pin the `## git-rails` heading and the
   `capture-wrapper:` line, both of which stay; capability *records* like `hooks: yes` MUST stay
   always-on because `contract-phases` §77 and the run-log/git rules read them there — verified).
   Relocating that table to an on-demand reference cuts the core to ≤4840 words/spawn. So the
   architecture's job on goal 2 is to **cut the session core where it is safe, hold the rule
   closures flat, prevent regression, and preserve the already-shipped context-packet reuse** for
   the non-rule context (spec/state/code).
3. **Over-fragmentation, narrowly — and not cheaply fixable.** No rule file is dead (evidence
   §4), so goal 3 has little to remove. Only the **state family** (`contract-state-files` /
   `-layout` / `-receipts`, all exactly 34 mandatory loaders, 0 conditional — evidence §3,
   re-measured) is loaded identically and would be safe to merge in principle — but the deploy
   name-map cannot encode a many→one merge (`scripts/deploy-skills.py` rejects a reused target —
   verified), and the merge saves ~0 words (the three are co-loaded as a union anyway), so its
   only benefit is −2 deploy/lint objects. It is therefore **not** in the committed scope; it is
   deferred to OQ-6 behind a failing-check-first tooling change. The TDD, run-log and
   orchestration families are **not** uniformly co-loaded (tdd-tests 7m/7c, green 6m/6c,
   lifecycle 8m/6c, characterization 0m/5c; run-log-intervals 2m, run-log-writes 1m;
   orchestration-roles 1m/9c, orchestration-state 2m/9c) and their parent `contract-
   orchestration` is tier-0 — merging them would *raise* the proxy for subset-loaders.
4. **Tiering exists but is under-used.** 21 workflows declare conditional loads and a
   context-packet mechanism ships (specs 013-017, evidence §8), yet `spec-run` declares all
   37 of its rules mandatory with 0 conditional, and sub-agents reload full closures.
5. **Testing methods are welded to one parent.** 038's selection, omission review, RED
   approval, candidate evidence and pilot are specified only inside `/deliver-spec` Stages
   2-3; 038 also binds activation to the **verified parent** and the **integration-branch
   tip**, forbidding a feature-branch/working-checkout declaration (038:167-176). A naive
   "standalone skill" conflicts with that binding (see `## Testing-methodology skills` for the
   two-mode resolution).

No measured escaped-defect or rework-rate baseline exists (evidence §11); the architecture
introduces measurable proxies rather than asserting quality.

## Goal

Deliver one re-architected workflow system in which: (a) `/deliver-spec` and `/spec-run` share
a **single-sourced loop definition** (order + TDD gates) rather than restating it, while
spec-run's checkpoint/spawn/isolation boundaries are preserved intact — the per-leaf control
flow is deliberately NOT collapsed because it is not redundant (see `## Call-tree
simplification: scope and limits`);
(b) instruction context loads in explicit tiers (session core once per agent, role-scoped
context packet for the non-rule context, per-step conditional rules), with declared, numbered,
and guarded per-role **word** budgets measured by the canonical `measure-context.py` — the
honest aim being to hold the largely-irreducible per-leaf rule load flat and prevent regression,
not to claim a large rule-token cut; (c) first-time quality is
raised by earlier, independent, evidence-bound gates with a **self-bounded** repair loop and
recorded quality proxies that include the enabled-path reviewer cost; and (d) the testing
methodologies of spec 038 exist as reusable skills callable in an **advisory-standalone** mode
and a **delivery-bound** mode, with a defined admissibility rule between them, preserving exact
disabled-behavior parity.

## Scope

- Extracting the per-leaf loop **definition** (order + TDD gates) into one cited source;
  preserving spec-run's RED report-and-wait checkpoint, dispatch receipts and isolated
  Validator spawn unchanged (not collapsing them into `/atomic-execution`).
- A tiered context-load model (session core, role packet, per-step conditional) with declared
  **numbered** budgets and a regression guard in `validate-contracts.sh` style.
- Trimming the tier-0 session core: relocating the git-rails residual-risk documentation
  (~998 words) from always-on `capabilities.md` to an on-demand reference (claude harness),
  keeping obligations and rule-read capability records always-on — the largest committed per-leaf
  token cut.
- No rule-family merge in the committed scope (the state-family merge is unencodable in today's
  name-map and saves ~0 words — deferred to OQ-6); plus a review of whether section-conditional
  loading can later reduce the TDD/run-log proxy. Any skill rename/removal is routed through the
  retired-name and name-map machinery for both harness packages.
- New reusable testing-methodology skills with a two-mode activation contract (advisory-
  standalone, delivery-bound) and an admissibility rule, absorbing every requirement **and
  every acceptance criterion** of spec 038.
- Quality gates (selection, omission review, RED approval, candidate evidence, self-bounded
  repair) wired to run standalone and from each orchestrator, plus quality proxies that make
  enabled-path reviewer cost visible.
- A phased, reversible migration compatible with Claude Code and Codex packaging and with
  existing consumers.

## Out of Scope

- Parallel execution across the task graph (spec 027, separate program with open blockers).
- Reasoning-effort policy (018) and cost-aware decomposition (020). Repair **refinement** may
  later adopt spec 019, but REQ-Q5's bound is self-contained here and does not depend on 019.
- Replacing the runner, the telemetry store, git rails, finalization semantics, the golden-run
  framework, or the TDD status vocabulary and frozen-test identities.
- Any default or global activation of testing methods; enrolment of in-progress deliveries.
- Paid live model comparisons and any model-run token savings claim (API-equivalent cost is
  measured under the roadmap's G-gates, not asserted here).
- Merging any rule family (the TDD/run-log/orchestration families were dropped in v2 (F4); the
  state family is deferred to OQ-6 because the name-map cannot encode a many→one merge and the
  gain is ~0 words — N12). No family merge is in the committed scope.
- Changing standalone/quick/unowned entry and handoff behavior except where a requirement
  states it explicitly.

## Actors & Roles

| Actor | Responsibility |
| --- | --- |
| Project owner | Approves the migration phases; enables the versioned testing-method policy per project; decides pilot rollout. |
| Delivery coordinator (`/deliver-spec`) | Owns one spec + one target; hands the branch-tip-verified activation and reviewed draft to development; integrates verified PRs. |
| Development orchestrator (`/spec-run`) | Owns the stack, branches, checkpoints, the RED report-and-wait boundary, fresh-worker spawns, Validator isolation and PRs; cites the shared loop definition but does not delegate its control flow to `/atomic-execution`. |
| Phase/atomic orchestrators | Standalone entry points that cite the same loop definition; the single source of the loop *definition*, not of spec-run's checkpoint boundaries. |
| Implementer / Validator sub-agents | Fresh workers that consume a role context packet; Implementer writes tests then code; Validator reviews independently (never sees the Implementer's report). |
| Independent test-method reviewer | Records independent risk/omission assessment, RED approval and candidate evidence verdicts (full method); a distinct worker identity. |
| Pilot evaluator | Freezes comparison inputs and hidden cases; reports every comparison arm. |

## Terminology

| Term | Meaning |
| --- | --- |
| Control stack | The chain of orchestrator skills that drive a run, distinct from the git branch stack. |
| Loop definition | The ordered step list and TDD gate conditions for the per-leaf or task loop, held once as cited rule text. |
| Checkpoint boundary | spec-run's orchestrator-level interposition between step-skills (RED report-and-wait, test-only commit, dispatch/report receipts, fresh-worker spawn) — not part of the loop definition. |
| Session core | Tier-0 rules a harness loads once per session (language, loads, git-flow, tdd, phases, orchestration, run-log), never re-declared in a workflow's mandatory list. |
| Role packet | A content-hash-verified context packet (`context-pack.py`) carrying the stable + contract + execution-view context a sub-agent needs, passed by path. |
| Closure words | Word count of a workflow's transitive mandatory load closure as measured by the canonical `scripts/measure-context.py` (words, per harness, principles and `rules/reference/` included — evidence §2a); the authoritative, reproducible token proxy and the unit the budget guard uses. (Line counts in §2b are a secondary diagnostic only.) |
| Load budget | A declared maximum closure **word** count per role/step (canonical `measure-context.py`), checked by a regression guard that fails loud on an unresolved load. |
| Advisory-standalone method run | A testing-method skill invoked without a delivery parent: records a method decision or authors evidence; binds no activation; not Stage-3-admissible on its own. |
| Delivery-bound method run | A testing-method run whose activation the verified parent supplies and re-verifies against the integration-branch tip (as 038 requires). |
| Testing method | `short` or `full` test procedure selected for a leaf by its risk (as in spec 038). |
| Quality proxy | A measurable outcome: first-pass RED acceptance, first-pass GREEN acceptance, rework count per leaf, escaped-defect rate, closure-words per leaf, and (enabled) independent-reviewer spawns per full leaf. |

## Requirements

Groups: architecture (REQ-A), context/token (REQ-C), quality (REQ-Q), testing-method skills
(REQ-T). EARS form.

### Architecture simplification

- REQ-A1. THE SYSTEM SHALL hold the per-leaf and task loop **definition** (ordered step list
  and TDD gate conditions) in one cited source, which `/spec-run` and the standalone
  orchestrators both reference, so the order and gates are stated once.
- REQ-A2. THE SYSTEM SHALL preserve, in `/spec-run`, the RED report-and-wait checkpoint, the
  test-only commit, dispatch/report receipts bound to the step-skill name, the fresh-worker
  spawn per leaf, and the isolated Validator spawn; `/spec-run` SHALL NOT replace the
  Implementer or Validator sub-agent with an invocation of `/atomic-execution` or
  `/atomic-validation`, which run straight through in the caller's context.
- REQ-A3. THE SYSTEM SHALL keep `/deliver-spec` as the only owned-delivery entry point,
  delegating draft, development and finalization to their skills without duplicating their
  internal steps.
- REQ-A4. THE SYSTEM SHALL NOT merge any rule family in the committed migration. The deploy
  name-map (`docs/name-map.json`) and its validator (`scripts/deploy-skills.py`, the collision
  check that rejects any target reused across rows — verified) encode only one→one and one→many
  (split) rows; a many→one merge is structurally unrepresentable, and the sole measured-eligible
  candidate (the state family — identical 34-mandatory/0-conditional loaders) saves ~0 words,
  its only benefit being −2 deploy/lint objects. THE SYSTEM SHALL therefore treat any rule-family
  merge as deferred to OQ-6, contingent on first delivering a many→one name-map encoding through a
  failing-check-first contract change to the name-map schema, `deploy-skills.py`, and
  `lint-instructions.py` across both harness packages; it SHALL NOT merge the TDD, run-log or
  orchestration families in any case (non-uniform loaders), and any such consolidation SHALL first
  prove a reduction in the measured closure proxy under section-conditional loading.
- REQ-A5. IF a skill or rule is removed or renamed, THEN THE SYSTEM SHALL record it in the
  retired-name list and name-map, and both harness packages SHALL still deploy and pass
  `validate-contracts.sh`.
- REQ-A6. THE SYSTEM SHALL preserve standalone invocation of every canonical orchestrator and
  child, and quick/unowned handoff behavior, unchanged except where a requirement states
  otherwise.

### Context and token architecture

- REQ-C1. THE SYSTEM SHALL treat the harness always-on set as the tier-0 session core loaded
  once per agent; no workflow SHALL re-declare a rule that is already in that always-on set, and
  tier-0 content SHALL carry no role- or leaf-specific conditional material.
- REQ-C2. WHEN an orchestrator spawns a fresh Implementer or Validator sub-agent, THE SYSTEM
  SHALL pass a role context packet and the sub-agent SHALL load its remaining obligations from
  that packet, loading full closures only on packet unavailability.
- REQ-C3. WHERE a rule applies only under a resolvable condition (flow tier, role, orchestrator
  presence, leaf type, method policy), THE SYSTEM SHALL declare it as a conditional load, not a
  mandatory one.
- REQ-C4. THE SYSTEM SHALL declare a per-role load budget in **words** (see the numbered table
  in `## Contracts & Interfaces`) and SHALL provide a regression guard that computes the closure
  with the canonical `scripts/measure-context.py` and fails `validate-contracts.sh` when a
  workflow's measured closure exceeds its budget, re-declares an always-on rule, **or names a
  mandatory load the tool cannot resolve** (the guard fails loud on a dangling path; it never
  counts an unresolved load as zero — N7).
- REQ-C5. THE SYSTEM SHALL record a baseline and a target word figure per role path (both
  present in this PRD, produced by the same `measure-context.py` the guard uses — principles and
  `rules/reference/` included), so that any reduction is verifiable and not asserted.
- REQ-C6. IF the context-packet helper is unavailable or disabled, THEN THE SYSTEM SHALL fall
  back to full direct loading without blocking the run (existing behavior).
- REQ-C7. THE SYSTEM SHALL relocate the git-rails residual-risk documentation — the X1–X20 table
  and its `limitations:` prose (~998 words, measured) in `harness/claude/capabilities.md` — out of
  the tier-0 session core into an on-demand reference `rules/reference/git-rails-residual-risks.md`.
  THE SYSTEM SHALL make that reference reachable by citing it **in the prose of a top-level git
  rule** — `contract-git-enforcement` (a `` `ref-git-rails-residual-risks` `` backtick span, as
  `contract-quick-flow` cites `ref-quick-flow-rationale`) — so the deploy validator's
  `reference-orphan` check (`measure-context.py:1112`, which requires a rule or workflow, not
  `capabilities.md`, to cite a reference) passes. The citation SHALL be prose only, **not** a
  `loads:` entry (references cannot declare `loads:` — `measure-context.py:239`), so the reference
  is reachable on-demand without re-entering any mandatory or conditional closure and the saving is
  preserved. The citer SHALL be `contract-git-enforcement` (218 words) and not `contract-git-flow`,
  which is already at the 700-word rule-size cap. THE SYSTEM SHALL keep in the always-on path every
  git obligation (the `contract-git-*` rules), the
  `## git-rails` heading, the `capture-wrapper:` line, and all capability **records** that rules
  read in always-on instructions (`hooks:`, `installation-result`, profile and finalization
  records — `contract-phases` §77, `contract-run-log-routing`, `contract-git-flow`/`-enforcement`).
  THE SYSTEM SHALL validate the move with the obligation map (`measure-context.py obligations`) so
  that no prohibition/stop/mandatory-action/vocabulary obligation is removed or placed in a
  reference, and the relocation SHALL preserve both `check-capture-output.py` assertions (the
  `## git-rails` heading and the `capture-wrapper:` residual-risk line). This applies to the claude
  harness only; the codex capabilities file (504 words) carries no such table (X9 — codex rules are
  textual-only).

### Quality architecture

The [testing skills](docs/TESTING-METHODS.md) apply automatically only under v1.
Use `/test-method-select` before test design, `/test-method-review` for
independent challenges and verdicts, and `/test-method-evidence` before
implementation and closure. An explicit standalone request creates advisory
records without publication authority. Disabled hooks write no method records.
The earlier unconditional recording proposal is superseded. Run comparisons
separately with `/test-method-pilot`.

- REQ-Q1. WHEN the policy is active and a leaf is decomposed, THE SYSTEM SHALL record its testing method and selection basis before the leaf's test plan is written.
- REQ-Q2. WHEN full testing is selected, THE SYSTEM SHALL obtain an independent omission
  assessment from the spec, contracts and boundaries before the author's risk list or tests
  are exposed to that reviewer, and reconcile it before RED review.
- REQ-Q3. WHEN a changed-behavior leaf requests GREEN, THE SYSTEM SHALL verify independent
  approval of every designated RED case, observed against the recorded pre-change
  implementation with frozen test bytes, before product implementation; a preserved-guarantee
  witness that already passes SHALL stay outside the frozen new RED set, and a GREEN-only
  assertion SHALL NOT satisfy pre-implementation RED.
- REQ-Q4. WHEN an integration operation (retarget or merge) is proposed, THE SYSTEM SHALL
  require independently accepted evidence for every applicable mandatory guarantee in the
  verified candidate tree prefix, re-proving on candidate change, and SHALL read back the
  actual effect of every publication request, withholding success and sending no duplicate
  merge on a target race.
- REQ-Q5. WHERE a leaf fails review, THE SYSTEM SHALL stop the sequential stack at that leaf
  and SHALL run at most **two** independently re-checked repair attempts on that leaf before
  escalating to an owner stop, preserving the frozen RED set and correct code. (Spec 019, if
  delivered, MAY refine this bound; the default of two holds without it.)
- REQ-Q6. THE SYSTEM SHALL record per-run quality proxies — first-pass RED acceptance,
  first-pass GREEN acceptance, rework count per leaf, closure-words per leaf, and, on the
  enabled method path, independent-reviewer spawns per full leaf (expected ≤2 delivery-bound,
  ≤1 standalone, 0 short — see the reviewer placement decision) and their estimated added words —
  through the existing non-blocking telemetry, without adding a blocking dependency.
- REQ-Q7. WHEN full testing is selected and a material latency or availability requirement has
  no specified threshold, THE SYSTEM SHALL hold planning open until the workload, threshold and
  evidence source are recorded. (Absorbs 038 AC-07.)

### Testing-methodology skills (absorbing spec 038)

- REQ-T1. WHERE a valid versioned project opt-in is present for a fresh owned (delivery-bound)
  delivery, THE SYSTEM SHALL bind its activation (repository, integration branch, base commit,
  runbook path, policy version, source digest, calibration, accepted-draft digest) before
  development starts, per the **activation & recovery contract (Appendix A.3)**; only a verified
  parent SHALL hand that binding to its child, and the binding SHALL be re-verified against the
  current integration-branch tip at resume, before each affected leaf, and before each
  integration operation. A feature-branch or working-checkout declaration SHALL NOT activate a
  delivery-bound run.
- REQ-T2. IF opt-in is absent or off, THEN THE SYSTEM SHALL use existing behavior with no
  method-specific instruction loads, review calls or acceptance records (disabled parity).
- REQ-T3. IF the authoritative policy is invalid or no longer matches a bound activation, THEN
  THE SYSTEM SHALL hold work and publication until it is restored or an owner-authorized
  reconciliation is recorded.
- REQ-T4. WHEN a leaf first reaches scenario selection, THE SYSTEM SHALL record method, policy
  version, scope and reason before that leaf's test plan (the active-policy form of REQ-Q1),
  and SHALL select full testing whenever a mandatory trigger in the **selection table (Appendix
  A.1)** is met, applying its governing rule (full before short; materiality by affected
  user/asset, plausible impact, recovery and existing protection; per leaf for mixed plans;
  independent of the existing test level).
- REQ-T5. WHILE calibration is enabled, THE SYSTEM SHALL keep the author's and reviewer's
  initial assessments independent until both are sealed (per the calibration procedure in
  **Appendix A.2**), and SHALL resolve disagreement by the **selection table (Appendix A.1)**
  with a recorded final method and rationale.
- REQ-T6. WHEN short testing is selected, THE SYSTEM SHALL require a concise record of the
  observable outcome, plausible failure, inspected assertion or gap, and smallest adequate
  check at the affected boundary.
- REQ-T7. WHEN full testing is selected, THE SYSTEM SHALL require an explicit mapping from each
  mandatory guarantee to its consequence, boundary and adequate check, with independent
  expected values for critical calculations, and SHALL require an isolated controlled-fault
  trial that passes on the healthy reference and fails on the intended assertion for each
  critical guarantee (review-and-integration rules: **Appendix A.4**).
- REQ-T8. WHEN Stage-2 validation accepts a leaf or combined result, THE SYSTEM SHALL publish a
  reviewer-bound record for each applicable mandatory guarantee with its verified effective
  input identity and retained native evidence; a preservation-only or **justified** no-test
  leaf SHALL publish an independent verdict and evidence reference, and an **unjustified**
  no-test disposition for a mandatory testable guarantee SHALL hold integration. (Native-evidence
  identity and validation rules: **Appendix A.4**. Absorbs 038 AC-11.)
- REQ-T9. WHEN an integration retarget or merge is proposed, THE SYSTEM SHALL require accepted
  evidence for the applicable guarantees in the verified candidate prefix, reconcile live
  effects on uncertainty or candidate change, and, for a composite stack, record a future
  guarantee as **deferred** in the earlier prefix with its prerequisite PRs and prove the
  newly-applicable composite guarantee (and any affected earlier guarantee) at the first prefix
  that contains its prerequisites. (Per-prefix applicability and candidate-acceptance rules:
  **Appendix A.4**. Absorbs 038 AC-15.)
- REQ-T10. WHEN a delivery encounters a prior quick or unowned task, THE SYSTEM SHALL preserve
  its existing handoff and exclude it from method enrolment.
- REQ-T11. THE SYSTEM SHALL expose the testing methods as skills invocable in two modes:
  (a) **advisory-standalone** — invoked without a delivery parent (e.g. from `/bugfix`,
  `/execution`, standalone `/atomic-execution`, or directly), performing method selection, RED
  authoring/approval and evidence authoring, binding no activation and producing records that
  are advisory inputs only; and (b) **delivery-bound** — the parent supplies the branch-tip-
  verified activation (REQ-T1). The selection, RED and evidence-authoring obligations SHALL
  behave identically in both modes; the integration-time obligations (REQ-T9, candidate
  admission) apply only in delivery-bound mode.
- REQ-T12. WHEN the pilot evaluates rollout, THE SYSTEM SHALL produce a matched comparison
  record for ordinary InvestAI, the proposed integration and BMAD-with-TEA under the frozen
  **pilot comparison protocol (Appendix A.5)** before wider activation; IF a confirmed mandatory miss occurs, THEN THE SYSTEM SHALL
  suspend affected acceptance until the effective check is restored and independently verified,
  versioning the selection rule only when following the rule caused the miss.
- REQ-T13. WHEN an advisory-standalone record (method decision or guarantee evidence) is later
  presented to a delivery-bound run, THE SYSTEM SHALL treat it as an unverified input: the
  delivery-bound run SHALL re-verify it against the bound activation and the current candidate
  tree before it can satisfy any delivery-bound obligation, and SHALL NOT admit it to Stage 3
  on the standalone record alone. (Resolves the F2 admissibility gap.)

## Data Model

| Record | Required fields and lifecycle |
| --- | --- |
| Loop-definition reference | The single rule holding the per-leaf/task order list and TDD gates; the readers (`spec-run`, `/atomic-execution`, `/atomic-validation`) that cite it. |
| State rule merge map (**deferred — OQ-6**) | *Not part of the committed migration.* Would require a many→one name-map encoding (new schema + `deploy-skills.py`/`lint-instructions.py` contract change, failing-check-first). If ever adopted: source files (`contract-state-files`, `-layout`, `-receipts`), target `contract-state`, preserved section anchors, updated readers, name-map and retired-name list. |
| Load manifest (per role/step) | Role, conditional vs mandatory split, declared budget (closure-words), measured baseline, target. Verified by the regression guard. |
| Role context packet | Existing `context-pack` packet (stable + contract + execution-view), content digests, byte counts; passed by path; receipts recorded per context epoch. Unchanged from spec 014. |
| Method policy / activation record | Runbook `## Testing method policy` (`testing-methods: off|v1`, `calibration: yes|no`); activation binds repository, integration branch, base commit, runbook path, policy version, source digest, calibration, accepted-draft digest. **Delivery-bound only.** Full activation/recovery contract: **Appendix A.3**. |
| Advisory-standalone method record | Leaf method decision or draft guarantee evidence produced without a parent; carries `mode: advisory`, the resolving commit it was computed at, and no activation binding; marked not-admissible until re-verified (REQ-T13). |
| Leaf method decision | As spec 038 (policy version/digest, leaf, scope identity, plausible defect/effect, reversibility, assertion locator/gap, method, rationale; calibration adds sealed independent assessments; amendments reset affected gates). |
| Design evidence | As spec 038: guarantee identity and origin, consequence, check or gap, assertion and real boundary; full mode also records independent omissions, reconciled dispositions, and each critical guarantee's healthy and faulty observations; a case may support multiple guarantees when each relevant assertion is observable. (Obligations also in REQ-T6/T7, Appendix A.4.) |
| Validation (guarantee) evidence | As spec 038, per applicable mandatory guarantee: stable criterion/invariant reference, decision digest, repository and tree, command and execution scope, effective input identity (test and material fixture bytes, working directory, relevant environment, runner identity), collected case ID within that invocation, actual result, retained native artifact reference and digest, and the independent verdict over those fields; records approved characterization and justified/unjustified no-test dispositions (REQ-T8). Immutable evidence kept in the existing private review/capture store outside the tested tree; only the ordinary reference and state are committed. |
| Candidate inventory | As spec 038 (per frozen PR prefix: PR, target/proposed tree, applied predecessors, applicable/deferred guarantees and prerequisites, accepted evidence refs, candidate verdict), including the composite deferred-prefix rows (REQ-T9). |
| Pilot comparison | As spec 038 (frozen task/risk class, per-role model/reasoning, versions, references, fault panel, window, budget, rules; per-arm detection, false failures, effort, disposition). |
| Quality-proxy record | Per leaf/run, in the run log: first-pass RED/GREEN pass/fail, rework count, closure-words, and independent-reviewer spawns per full leaf; non-blocking, privacy preserved. |

## Contracts & Interfaces

### Control stack (target) — corrected per F1

```
/deliver-spec  (coordinator: ownership, draft, integration, finalization)
  ├─ /spec-draft --auto-mode
  ├─ /spec-run --allow-pr            (orchestrator: stack, branches, PRs, checkpoints, spawns)
  │    ├─ /discovery  → analyze → decompose → (select-model) → design → finalize
  │    │                                      [+ method-select at decompose, policy-gated]
  │    ├─ per leaf (spec-run spawns, interposes, isolates — UNCHANGED):
  │    │    fresh Implementer sub-agent:  /atomic-execution-tests --batch
  │    │        → STOP & REPORT RED → (orchestrator commits test-only) → continue:
  │    │        /atomic-execution-implement → /atomic-execution-finalize
  │    │        [+ test-method RED-approval gate, policy-gated]
  │    │    separate isolated Validator sub-agent: /atomic-validation-check
  │    │        → /atomic-validation-propose --batch → /atomic-validation-close
  │    │        [+ test-method evidence publish, policy-gated]
  │    └─ /validation  (task-level: contract → review → issues → fixes → finalize)
  ├─ Stage 3 integration             [+ test-method candidate-evidence gate, delivery-bound]
  └─ /finalization (separate authorization) → /spec-sync
```

The simplification is that the **loop definition** (the ordered step list + TDD gates) is
cited from one rule by spec-run and by the standalone `/atomic-execution` / `/atomic-
validation`, instead of being restated in each. spec-run keeps spawning the step-skills with
its interposed RED checkpoint and isolated Validator; it does **not** call `/atomic-execution`
(which would collapse those boundaries — F1). Standalone users still invoke `/atomic-execution`
/ `/atomic-validation` directly. Testing-method behavior enters only at the bracketed,
policy-gated hook points.

### Call-tree simplification: scope and limits (new in v3, N1)

Owner goal 1 is to simplify the `/deliver-spec` and `/spec-run` call tree. The round-1
analysis (F1) established that the per-leaf control flow is **not redundant**: `/atomic-
execution` runs the three step-skills straight through in one context and is explicitly "a
progress marker for an active caller, not a phase handoff," whereas spec-run must spawn a
fresh worker, interpose the RED report-and-wait checkpoint, bind receipts and spawn an
isolated Validator. Collapsing them would break resume/recovery and could *raise* per-leaf
load. **So the per-leaf tree is kept deliberately, not for lack of trying** — and this PRD
does not claim a "shallower stack." The genuine, measurable simplifications are three:

1. **Loop-definition single-sourcing** (REQ-A1): removes the restated order/gate prose
   (~3 lines). Small; honest. The TDD gate value-set is already single-sourced in
   `contract-tdd`, so this is a prose de-dup, not a structural change.
2. **Thin-wrapper merge candidate — owner decision, with a caveat.** `/execution` (76 non-blank
   body lines) delegates to `/execution-execute` + `/execution-finalize` in the **full tier**,
   but in the **quick tier it carries the inline TDD execution path itself** (verified in
   `workflows/execution.md → ## Execution`), so it is *not* a pure pass-through. Merging it into
   `/execution-execute` would move the quick-tier logic too, and `/execution` is also the
   standalone Phase-2 entry and a resume point. So this is a genuine but non-trivial candidate,
   offered as owner options under OQ-4, not decided silently. `/discovery` (239 lines) and
   `/validation` (170 lines) are **not** thin — they carry real sequencing and gates — so they
   are kept.
3. **A smaller tier-0 session core** by relocating the git-rails residual-risk documentation
   (~998 words) to an on-demand reference (REQ-C7) — fewer words re-paid on every spawn, the
   largest committed per-leaf token cut. (No rule-family merge is delivered: the state-family
   merge is deferred to OQ-6 because the name-map cannot encode a many→one target — it is not a
   committed simplification.)

Net: the call tree's **depth and edges are intentionally preserved** because they are
behavior-bearing, except for the single optional `/execution` two-hop (OQ-4). The token goal
is met by tiered/conditional loading (budget table), not by cutting the tree. Goal(a) wording
is corrected accordingly throughout.

### Current → target skill table (revised per F4, F5, F11; wrapper candidate per N1)

| Current | Target | Rationale | Evidence | What breaks | Migration step |
| --- | --- | --- | --- | --- | --- |
| Per-leaf order + TDD gates restated in spec-run, atomic-execution, atomic-validation | one cited loop-definition rule; spec-run keeps its checkpoint/spawn boundaries | Single source of the order/gates; **no** control-flow change | evidence §6; `atomic-execution.md` "progress marker, not a handoff" | spec-run acceptance text; `check-delivery-workflows.py` | Phase 2: extract shared text, keep boundaries, prove with resume fixture |
| `contract-state-files` + `-layout` + `-receipts` (3 skills) | **kept split (deferred to OQ-6)** | Identical 34m/0c loaders, so safe in principle, but a many→one merge is unencodable in today's name-map (`deploy-skills.py` collision check — verified) and saves ~0 words (benefit only −2 objects); not worth a deploy-tool contract change | evidence §3; `deploy-skills.py:487` | — (no committed change) | Deferred to OQ-6; needs a failing-check-first name-map extension first |
| TDD / run-log / orchestration families | **kept split** | Non-uniform loaders; parent is tier-0; whole-file merge would raise the proxy for subset-loaders | evidence §3; F4 counts | — | not merged; revisit only with proven section-conditional loading |
| `/execution` (76 body lines; full-tier delegates, quick-tier carries inline TDD) | owner decision: merge, keep, or thin (OQ-4) | Thin only in full tier; quick tier holds inline execution (`execution.md → ## Execution`) | evidence §6 | `/execution` callers/docs, resume point, quick-tier path, name-map on both harnesses | Deferred to owner (OQ-4); not in the committed phase plan |
| `contract-git-repositories` mandatory in spec-run (632 words, multi-repo only) | declared **conditional** on multi-repository mode | Single-repo run omits it; the one genuine spec-run drop | evidence §2a; `measure4.py` | `measure-context.py` condition features; `check-context-budget.py` | Phase 2 |
| git-rails X1–X20 residual-risk table + limitations prose in always-on `capabilities.md` (~998 words, re-paid every spawn) | moved to on-demand reference `rules/reference/git-rails-residual-risks.md`, cited **in prose from `contract-git-enforcement`** (a `` `ref-git-rails-residual-risks` `` span) | Pure documentation; no rule reads it, no test pins it (both tests pin the `## git-rails` heading + `capture-wrapper:` line, which stay); capability records stay always-on; the rule-prose citation satisfies `reference-orphan` without a `loads:` entry | measured (capabilities.md section scan); `check-capture-output.py:3737,4465`; `measure-context.py:1112,239`; rule grep (none) | Nothing if the heading, capture-wrapper line and records stay and the reference is cited by a top-level rule | Phase 1 (claude harness; codex n/a) |
| testing-method behavior (none shipped) | new skills `test-method-select`, `-review`, `-evidence`, `-pilot` + rules `contract-test-policy`, `contract-test-method` | Reusable, two-mode (goal 5) | spec 038, evidence §9 | new `check-test-method.py`; both harness deploys | Phases 3-4 |
| no load budget / guard | `check-context-budget.py` wrapping `measure-context.py` + per-role word budget (numbers below) | Prevents token regression; fails loud on unresolved loads (goal 2) | evidence §2a | adds a `validate-contracts.sh` check | Phase 2 |

### Context tier contract

- **Tier 0 — session core** = `harness/<h>/always-on.md` + `capabilities.md` (claude: 5816 words
  today → ≤4840 after REQ-C7), measured by `measure-context.py` as `always-on`, loaded once per
  agent **on every spawn** — so it is the single largest repeated per-leaf cost and is minimized,
  not treated as fixed. Tier 0 holds only obligations and the capability **records** that rules
  read in always-on instructions; the git-rails **residual-risk documentation** (X1–X20 table +
  limitations prose) is relocated to an on-demand reference (REQ-C7). The session-core *rules*
  mandated at session start by `CLAUDE.md`/`AGENTS.md` (`contract-language`, `-loads`, `-git-flow`,
  `-tdd`, `-phases`, `-orchestration`, `-run-log`) are **not** removed from workflow frontmatter
  where they are genuinely needed; REQ-C1's bar on re-declaration applies only where a rule is
  already in the always-on set. Tier-0 content carries no role/leaf-specific conditional material
  (so the orchestration-roles/state fold is **rejected**, F4). The always-on set also has a hard
  6000-word cap (`measure-context.py` `always-on-size-exceeded`); at 5816 it has only ~184 words of
  headroom today, which REQ-C7 restores to ~1160 — relevant if any method-rule always-on text is
  ever added.
- **Tier 1 — role packet** (spec 014, shipped) on every fresh sub-agent spawn: carries the
  non-rule context (spec, state, relevant code) so it is not re-read per agent; direct-load
  fallback on unavailability (REQ-C6). This, not rule-closure shaving, is the architecture's main
  token lever, and it is already delivered — the restructure must not regress it.
- **Tier 2 — per-step conditional**; mode-specific and method-specific rules load only when
  their condition holds (method rules only when activation is enabled — REQ-T2 parity).

### Load budgets — baseline and targets (re-derived in v4 with the canonical tool, N5/N6)

**One measurement model**, used for every baseline and target and by the enforcing guard:
`scripts/measure-context.py measure --workflow <wf>`, **words, claude harness, principles and
`rules/reference/` included**. Per-agent figures are the union of the mandatory files across the
step-skills that agent runs. Source: evidence §2a (`measure4.py` drives the tool). These replace
all earlier line-based numbers.

| Role path (words; claude unless the row says codex) | Baseline (measured) | Target | Basis — honest |
| --- | --- | --- | --- |
| session core — **claude** (always-on, per agent) | 5816 | ≤ 4840 | **Reduced (REQ-C7).** Relocate the git-rails X1–X20 residual-risk table + limitations prose (~998 words, measured — pure documentation, no rule reads it, no test pins it) to an on-demand reference. Keep obligations, the `## git-rails` heading, the `capture-wrapper:` line and all rule-read capability records always-on. Largest committed cut: re-paid ×2 spawns/leaf (disabled) to ×4 (enabled). Deeper trims (semantics, records) → OQ-8. |
| session core — **codex** (always-on, per agent) | 3768 | 3768 (unchanged) | codex `always-on.md` (580) + `capabilities.md` (504, no X1–X20 table — X9, codex rules are textual-only) + the always-on rules. **REQ-C7 gives codex no cut** (nothing to relocate), but codex is already well under the 6000 cap and its per-spawn core is smaller than claude's. Goal-2 for codex comes from the shared levers below, not REQ-C7. |
| spec-run resident (mandatory) | 27655 | ≤ 27050 | Move `contract-git-repositories` (632, multi-repo only) to conditional → single-repo omits it (~2%). `checkpoint-manual` (367, used on the single-repo manual route, spec-run.md:218), the delta pair, run-log-values/routing (core, logged every run) and the hook rules (load whenever hooks are installed — true for this owner) all **stay mandatory**. |
| Implementer agent union (mandatory) | 14056 | 14056 (hold) | No safe mandatory→conditional move remains: characterization and git-repositories are already conditional and excluded from the union; `principles/testing-standards` (994) is core to writing tests. |
| Validator agent union (mandatory) | 12579 | 12579 (hold) | Same; no mode-specific mandatory rule to gate. |
| Per-leaf fixed rule load (both agents) | 26635 | ≤ 26635 (hold; no regression) | Not reducible by the two measured levers (see below); held as a regression ceiling. A larger cut needs rule-splitting (OQ-5) or body-prose shortening (OQ-7 — an unaudited lever spec 013 did not touch), both with trade-offs. |
| Per-leaf total incl. session core (2 spawns, disabled) | 38267 (26635 + 2×5816) | ≤ 36315 (26635 + 2×4840) | Drops ~1952 words/leaf from the REQ-C7 core cut alone — the largest committed per-leaf reduction. |
| Enabled full-method **added** cost (estimate) | 0 (disabled) | report-only, bounded | Delivery-bound full leaf ≈ +2 reviewer spawns ≈ +17480 words (~8740 each: ≤4840 trimmed session core + ~3900 reviewer closure, est.); standalone full leaf +1; short leaf +0. Not a saving — the quality cost (goal 4), consciously approved. |

**Why the per-leaf rule load is not reducible (measured, N9).** Two candidate levers were tested
with the canonical tool, not assumed:

1. **Section-scoped loading (`sections:`) — zero reduction, by contract.** `rules/contract-loads.md`
   line 56: "an entry with sections loads its **whole skill**; the named sections are the part
   this workflow must apply." The tool confirms it: for every workflow, `selected == upper`
   (e.g. atomic-execution-tests claude `selected=15698; upper=15698`), so the four step-skills
   that already use `sections:` for `contract-reports`/`contract-output` get no word reduction
   from it. Section-scoping tells a worker which part to *apply*; it does not cut what is
   *loaded*. So v4's conclusion did not ignore a shipped lever — the shipped lever does not cut load.
2. **Rule-splitting — does not shrink the per-agent union.** The large whole-loaded items in each
   agent union (measured, `measure4.py`) are either the **step-skill bodies themselves**
   (atomic-execution-implement 2130, -tests 1901 words — instructions, not splittable rules;
   shortenable only via OQ-7's clause-by-clause audit, with goal-4 risk) or
   **core rules each needed by at least one of the agent's three steps**: `contract-phases` (700),
   `contract-output` (687), `contract-state-layout` (680), `contract-reports` (661),
   `contract-state-files` (654), `contract-state-progress` (648), `contract-context` (611),
   `contract-task-description` (593), `principles/testing-standards` (994). Because one agent runs
   all three steps in one context (F1), the union aggregates their needs; splitting a core rule
   helps only if **no** step needs any part, which does not hold for the state/phase/context/
   reports core. Splitting also *increases* the skill count (against goal 3) and the name-map/
   deploy surface. Measured ceiling of safe per-agent split savings: near zero. Rule-splitting is
   therefore offered as owner option **OQ-5**, not adopted.

**Honest statement of the token result.** The biggest committed cut is on the **session core**:
relocating the git-rails residual-risk documentation (REQ-C7) takes it from 5816 to ≤4840 words
re-paid on every spawn, i.e. ~1952 words/leaf (disabled) to ~3904/leaf (enabled) — larger than
every other committed change combined. On the **rule** axis the architecture delivers ~632 words
(~2%) off spec-run in single-repo mode and **holds the per-leaf agent load flat** at 26635 words
(the two in-rule levers were measured empty). The rest of the discipline is: (a) the shipped
context packet keeps non-rule context from being re-read per agent (preserved, not regressed);
(b) the word-budget guard prevents the silent growth that took spec-run to 27655 words;
(c) disabled testing-method parity adds zero (REQ-T2). The enabled full-method path **adds**
reviewer-spawn cost (quantified above and in the table rows), consciously bought for quality
(goal 4); the PRD does not claim net token savings on that path.

**Per harness (goal 2).** On **claude**, goal 2 is delivered by the REQ-C7 session-core cut
(−976/spawn, the headline), the ~2% spec-run conditional-load drop, the held-flat rule closures
with the regression guard, and preserved packet reuse. On **codex**, the session core is already
smaller (3768 words, measured) and has **no** relocatable table, so REQ-C7 yields nothing there;
codex's goal-2 benefit comes from the **shared** levers — the `contract-git-repositories`
conditional drop (REQ-C3), the regression guard (REQ-C4), and the context packet (where available;
direct-load fallback, REQ-C6). Both harnesses keep per-leaf rule tokens flat under the same guard.

A tokenizer spot-check (Open Question) will convert these word figures to tokens for one leaf,
and will confirm the ~3900-word reviewer-closure estimate once the method rules exist; until then
words (via the canonical tool) are the budgeted proxy, and the PRD and the guard use the **same
tool and unit**.

### Enabled-path cost measure and reviewer placement (quantified in v5, N10)

The quality gates add independent-reviewer sub-agent spawns that the word budget cannot see. Each
spawn re-pays the trimmed session core (≤4840 words, REQ-C7) plus its reviewer closure (estimated
~3900 words: `contract-test-method` + `contract-verification` 685 + `contract-phases` 700 + the
split state rules `contract-state-files` 654 / `-layout` 680 / `-receipts` + `contract-context`
611 — no merged `contract-state` exists in committed scope), ≈ **8740 words per spawn** (estimate,
to be confirmed once the rules exist). The 038 independent gates occur at three points in a leaf's life:
omission assessment (before the author's tests exist), RED approval (after RED, before GREEN), and
candidate evidence (at integration, delivery-bound only).

**Placement decision (chosen): consolidate the two pre-GREEN gates into one retained sealed
reviewer.** Omission and RED approval both occur before GREEN; a single reviewer agent, spawned
once and retained (as the Arbiter already is), performs the omission assessment first — recording
it before it is shown the author's tests, so independence (REQ-Q2/REQ-T11, 038 REQ-11) is
preserved by sealed ordering within the one context — then later approves RED. Candidate evidence
stays a separate reviewer at integration (delivery-bound only). Resulting spawn counts per full
leaf: **delivery-bound = 2** (pre-GREEN reviewer + candidate reviewer), **standalone/execution =
1** (no integration phase, so no candidate gate — REQ-T11), **short leaf = 0**. Estimated added
cost: delivery-bound full leaf ≈ +17480 words (~+48% over the ~36315-word per-leaf total including
the trimmed session core); standalone ≈ +8740; short 0.

Alternatives weighed (Decision 6): (a) three separate spawns (omission, RED, candidate) — rejected,
≈ +26220 words, re-pays the session core an extra time for no independence gain over sealing;
(b) fold omission/RED into the already-spawned **post-GREEN** isolated Validator — rejected,
because omission and RED approval must happen **before** GREEN, so the post-GREEN Validator cannot
host them without breaking the RED-before-GREEN gate (REQ-Q3); (c) the chosen consolidation.
Independence of all three 038 gates is retained in (c): the pre-GREEN reviewer never sees the
author's risk list before recording its own omission assessment, and the candidate reviewer is a
distinct identity at integration.

REQ-Q6 records the actual reviewer-spawn count per full leaf; the ceiling is **2 delivery-bound /
1 standalone**, not 3. A one-off tokenizer spot-check (Open Question) confirms the ~8740-word
estimate and the net per-leaf effect. The disabled path adds zero (REQ-T2 parity). The PRD does
**not** claim the enabled full path is cheaper; it states the magnitude plainly (see the owner
bottom-line and the budget-table enabled-cost row).

### Testing-method skill contract (two modes — revised per F2/F9)

Each new skill is callable as a slash command and as an orchestrator child; its Guard runs the
full context bootstrap when standalone.

- `test-method-select <task-dir> [<T-XX>] [--standalone]` — applies the **selection table
  (Appendix A.1)** per leaf and records the method decision. In delivery-bound mode it reads the
  parent's branch-tip-verified activation; in advisory-standalone mode it records `mode: advisory`
  with the resolving commit and binds no activation.
- `test-method-review <task-dir> <T-XX> --phase {omission|red|candidate}` — independent reviewer
  with sealed inputs. `omission` and `red` run in both modes; `candidate` runs only
  delivery-bound (no Stage 3 exists standalone — F9).
- `test-method-evidence <task-dir> <T-XX>` — assembles/validates guarantee evidence. Standalone
  output is advisory (REQ-T13); delivery-bound output is reviewer-bound and Stage-3-admissible.
- `test-method-pilot <config>` — the frozen comparison protocol (**Appendix A.5**) and report.

**Admissibility (REQ-T13).** An advisory-standalone record is an *input*, never a binding. A
later delivery-bound run re-verifies it against the bound activation and current candidate tree
before it can satisfy a delivery obligation; the standalone record alone never admits a
candidate to Stage 3. This preserves 038's "only the verified parent hands the binding"
(038:167) while giving the owner genuine reuse: the selection and evidence *work* is reusable,
its *admission* is re-earned at delivery.

**Disabled parity.** With policy off/absent, every hook point and skill is a no-op adding no
load, no review call, no record (REQ-T2); the hook-point loads are conditional on
`method.policy == v1`.

Answer to the owner's standalone question: yes — in advisory-standalone mode any orchestrator
or direct invocation that loads `contract-test-method` performs the same selection/RED/evidence
work; only the delivery-bound integration gate needs a parent. The methods are not tied to
`/deliver-spec`, but 038's parent-bound admission is respected.

## Non-Functional Requirements

| NFR | Measure |
| --- | --- |
| Disabled-method parity | A disabled delivery adds 0 method-rule words, 0 extra review calls, 0 acceptance records vs the pre-feature run on the same inputs (fixture comparison). |
| Token/context budget | Per-role words within the numbered budget table (canonical `measure-context.py`); per-leaf fixed rule load ≤ 26635 words (regression ceiling); enforced by `check-context-budget.py`, which fails loud on an unresolved load. Exact tokens `unmeasured` (word proxy, one spot-check planned). |
| Enabled-path cost visibility | Independent-reviewer spawns per full leaf recorded; ≤2 delivery-bound, ≤1 standalone, 0 short (consolidated placement); estimated ~8740 words/spawn and the per-leaf added total reported; tokenizer spot-check confirms it for one representative leaf. |
| Loop-definition single-source | A text contract asserts the order/gates appear once (cited), and that spec-run still spawns step-skills with the RED report-and-wait boundary and isolated Validator (not `/atomic-execution`). |
| Harness compatibility | Supported Claude Code and Codex distributions resolve the **same** policy on the full Discovery route; both `harness/claude` and `harness/codex` deploy the new skills (and the REQ-C7 session-core relocation on claude) and pass `validate-contracts.sh`; section closures resolve identically per harness; **disabled behavior and existing quick handoffs are tested**; **live provider evidence is reported separately from offline qualification**. No rule family is merged in committed scope. (038 NFR Compatibility.) |
| Quality proxies | First-pass RED/GREEN acceptance, rework/leaf, closure-words/leaf, reviewer spawns/leaf recorded per run; non-blocking; privacy preserved. |
| Bounded short method | A short leaf needs only one concise task note plus the existing evidence path when ordinary checks already supply the required observations (REQ-T6); time and tokens are reported through acceptance per observed method and comparator; the short method is marked **unmeasured** until the separate short-eligible pilot work (Appendix A.5 step 1) is evaluated. (038 NFR Bounded short method.) |
| Reproducibility | Every budget, parity, loop-single-source and method check runs offline with disposable fixtures, using the **existing validation commands and content-bound receipts**, comparing checks on **isolated trees** with controlled dependencies where required, and **preserving all mandatory project checks**. (038 NFR Reproducibility.) |
| Confidentiality | Pilot fixtures are kept **isolated** and use **synthetic data**; artifacts are retained under the **project evidence policy**; run-log output stays within the **existing telemetry contract**. Binds REQ-T12 / Appendix A.5; asserted by AC-T5. (038 NFR Confidentiality.) |

## Edge Cases & Failure Modes

| Case | Expected outcome | Requirements |
| --- | --- | --- |
| spec-run sub-agent told to run `/atomic-execution` | Rejected by the loop-single-source contract; sub-agent runs the step-skills with RED report-and-wait | REQ-A2, NFR loop |
| Packet helper unavailable/disabled | Full direct load; run not blocked | REQ-C2, REQ-C6 |
| Someone encodes a rule-family merge in the committed scope | Blocked: the name-map has no many→one row and `deploy-skills.py`'s collision check fails any reused target; a merge needs OQ-6's failing-check-first tooling change first | REQ-A4 |
| OQ-6 is later taken up and a state-merge drops a cited section anchor | The merge keeps the anchor; `lint-instructions.py` cross-reference check fails otherwise | REQ-A4 |
| Someone proposes merging TDD/run-log/orchestration | Rejected regardless of tooling: non-uniform loaders; needs a measured proxy reduction under section-conditional loading first | REQ-A4 |
| Codex lacks a mechanism Claude has | Conservative documented fallback; no selection/evidence divergence | REQ-A5, NFR harness |
| Policy off / older consumer | Existing workflow runs; no method loads or records | REQ-T2, REQ-T10 |
| Invalid/removed policy on resume, or changed scope (delivery-bound) | Hold or reconcile against the integration-branch tip; prior RED/decisions preserved | REQ-T1, REQ-T3 |
| Standalone method run on a feature branch | Advisory record only (`mode: advisory`); binds no activation; not Stage-3-admissible | REQ-T11, REQ-T13 |
| Advisory record presented to a delivery | Re-verified against the bound activation and candidate; standalone record alone never admits | REQ-T13 |
| Reviewer unavailable or initial choices exposed early | Hold the gate; obtain genuinely independent evidence | REQ-Q2, REQ-T5 |
| Mixed RED run with an early pass/wrong reason | Hold GREEN until each changed-behavior case has intended RED; preserved witness stays outside RED | REQ-Q3, REQ-T7 |
| Green suite skips/aggregates a required case, or unjustified no-test | Hold the PR; obtain the executed result or the justified disposition | REQ-Q4, REQ-T8 |
| Material latency/availability with no threshold | Planning held open until workload/threshold/evidence source recorded | REQ-Q7 |
| Candidate tree changed, or composite deferred-prefix | Re-prove affected guarantees; prove the composite guarantee at its first prerequisite prefix | REQ-Q4, REQ-T9 |
| Publication/target race | Read back actual effect; withhold success; stop writes; no duplicate merge | REQ-Q4 |
| Budget exceeded after an edit | `check-context-budget.py` fails deploy naming workflow + overage | REQ-C4 |
| Repair loop does not converge | After 2 independently re-checked attempts, owner stop; RED/correct code preserved | REQ-Q5 |
| Pilot timeout / incomparable arm / confirmed miss | Report uncertain comparison; suspend affected acceptance | REQ-T12 |

## Acceptance Criteria

- AC-A1 (REQ-A1, REQ-A2). Given the restructured source, when `spec-run.md` is scanned, then
  the per-leaf order/gates appear once by citing the loop-definition rule, spec-run still
  spawns the step-skills with the RED report-and-wait checkpoint, test-only commit and isolated
  Validator, and it does not invoke `/atomic-execution` or `/atomic-validation`; a resume
  fixture shows the RED checkpoint, dispatch receipts and Validator isolation intact.
- AC-A2 (REQ-A3). Given `/deliver-spec`, when a delivery runs, then it calls `/spec-draft`,
  `/spec-run` and `/finalization` and restates none of their internal steps; the delivery
  acceptance suite passes.
- AC-A3 (REQ-A4, REQ-A5). Given the committed migration, when `validate-contracts.sh` runs, then
  no rule family has been merged (the name-map contains no many→one row and `deploy-skills.py`'s
  collision check still passes), every renamed/removed skill is recorded in the retired-name list
  and name-map, all `→ ## Section` references resolve, and both harness packages deploy and pass.
  (A later state-family merge is gated by OQ-6 and its own failing-check-first name-map contract
  change, not asserted here.)
- AC-A4 (REQ-A6). Given each canonical orchestrator and child invoked standalone, and a quick
  and an unowned task, when they run, then behavior matches the pre-migration baseline on the
  same inputs (parity fixtures).
- AC-C1 (REQ-C1). Given the migrated workflows, when `measure-context.py` computes closures,
  then no workflow's mandatory `loads:` re-declares a rule already in the harness always-on set,
  tier-0 carries no role/leaf conditional content, and the always-on set is counted once per
  agent.
- AC-C2 (REQ-C2, REQ-C6). Given a fresh Implementer and Validator spawn, when the packet helper
  is available, then each sub-agent receives a role packet and records a packet receipt rather
  than re-resolving the full closure; when unavailable/disabled, the spawn falls back to direct
  load and the run is not blocked.
- AC-C3 (REQ-C3). Given flow-, role- and policy-specific rules, when a disabled-policy quick run
  executes, then the method rules and full-only rules are not loaded (conditions false).
- AC-C4 (REQ-C4, REQ-C5). Given the numbered word-budget table, when a workflow's closure
  measured by `measure-context.py` exceeds its budget, re-declares an always-on rule, or names
  an unresolvable mandatory load, then `check-context-budget.py` fails `validate-contracts.sh`
  naming the workflow and the reason; when within budget, the suite passes and the per-leaf
  fixed rule load is ≤ 26635 words (the regression ceiling) or the frozen Phase-0 target. A
  fixture with a deliberately dangling mandatory path makes the guard fail loud (N7), not pass
  with a zero count.
- AC-C7 (REQ-C7). Given the migrated claude harness, when `measure-context.py` computes the
  always-on set, then `always_on_words` ≤ 4840 and the always-on-size check passes; the git-rails
  X1–X20 residual-risk table and its limitations prose are no longer in the always-on set but in
  `rules/reference/git-rails-residual-risks.md`; that reference is cited in the prose of
  `contract-git-enforcement` (a `` `ref-git-rails-residual-risks` `` span), so `measure-context.py`
  raises **no `reference-orphan` finding** and the reference enters no mandatory/conditional closure
  (it has no `loads:` entry); `check-capture-output.py` still passes (the `## git-rails` heading and
  the `capture-wrapper:` residual-risk line remain in `capabilities.md`); `measure-context.py
  obligations` reports no `obligation-removed` or `obligation-in-reference` finding (no obligation or
  capability record was relocated); `validate-contracts.sh` passes on **both** harness packages; and
  a parity fixture shows an agent reasoning about git-rails enforcement scope resolves the reference.
- AC-Q1 (REQ-Q1, REQ-T4). Given an enabled policy and a decomposed leaf, when its test plan is written, then the
  recorded method precedes the plan; with policy active, selection basis, policy version and
  rationale are recorded first.
- AC-Q2 (REQ-Q2, REQ-T7). Given a full leaf with a critical calculation and an omitted
  historical record, when the independent reviewer analyzes the source before seeing the
  author's tests and evaluates the controlled-fault trials, then the omission is reconciled,
  expected values are independent, and each critical guarantee has a passing healthy
  observation and an intended fault-assertion failure; a fixture failure or timeout leaves the
  evidence open.
- AC-Q3 (REQ-Q3, REQ-T7). Given a changed-behavior leaf, when it requests GREEN, then
  implementation proceeds only after independent approval of every designated RED case against
  the recorded pre-change implementation with frozen test bytes; a passing preserved-guarantee
  witness stays outside the frozen RED set, and a GREEN-only assertion cannot satisfy
  pre-implementation RED.
- AC-Q4 (REQ-Q4, REQ-T8, REQ-T9). Given accepted native results for an old tree, a PR-head
  overlay changing inputs, an unchanged candidate with valid evidence, and a publication target
  race, when integration evaluates the candidate, then it holds until affected guarantees have
  accepted evidence from a verified materialization of the planned merge tree, reuses evidence
  for an unchanged candidate, reads back the actual merge effect, withholds success and sends
  no duplicate merge on a race.
- AC-Q5 (REQ-Q5). Given a leaf that fails review, when the stack reaches it, then the run stops
  there, runs at most two independently re-checked repair attempts, and escalates to an owner
  stop if unresolved, preserving the frozen RED set and correct code.
- AC-Q6 (REQ-Q6). Given a completed run, when the telemetry is read, then first-pass RED
  acceptance, first-pass GREEN acceptance, rework count per leaf, closure-words per leaf and
  (enabled) independent-reviewer spawns per full leaf are present and the run was not blocked by
  their absence.
- AC-Q7 (REQ-Q7). Given a full leaf with a material latency or availability requirement and no
  specified threshold, when full planning runs, then planning stays open until the workload,
  threshold and evidence source are recorded.
- AC-T1 (REQ-T1, REQ-T2, REQ-T3). Given off/absent/malformed/duplicate/unsupported policy
  declarations and a dirty runbook claiming opt-in, when a delivery-bound run is admitted, then
  off/absent preserve existing behavior with no method loads, malformed/duplicate/unsupported
  yield a hold, the dirty/feature-branch copy cannot activate, and an invalid policy at the
  verified branch tip holds progression until restored or reconciled; an identical-input resume
  or an unrelated runbook edit reuses the decision.
- AC-T2 (REQ-T5, REQ-T6). Given calibration enabled and fixtures for each mandatory trigger plus
  an adjacent reversible edit, when selection runs, then initial choices stay hidden until both
  are sealed, the recorded decision follows the table, and a short leaf records the concise
  outcome/defect/assertion/boundary note.
- AC-T3 (REQ-T11, REQ-T13). Given the skills invoked advisory-standalone (from `/bugfix`,
  `/execution`, standalone `/atomic-execution`, or directly) and delivery-bound, when each runs,
  then selection/RED/evidence-authoring behave identically, the standalone run binds no
  activation and marks its records advisory, the candidate gate runs only delivery-bound, and a
  delivery-bound run re-verifies any advisory record before it satisfies a delivery obligation.
- AC-T4 (REQ-T10). Given a prior quick task and an unowned task, when owned delivery meets them,
  then their existing handoffs are preserved and neither is enrolled nor starts a method record.
- AC-T5 (REQ-T12). Given the matched pilot tasks and frozen inputs, when an arm has a nonportable
  case or no accepted delivery, then the report accounts for every arm and metric, marks
  incomparable outcomes, supplies no positive rollout verdict, and a confirmed mandatory miss
  suspends affected acceptance (versioning the rule only when the rule caused the miss); and the
  pilot fixtures are isolated, built from **synthetic data**, with artifacts retained under the
  project evidence policy and run-log output confined to the existing telemetry contract
  (Confidentiality NFR; Appendix A.5).
- AC-T6 (REQ-T1, REQ-T2). Given offline qualification for both harness packages, when enabled
  full-Discovery and disabled fixtures run through Claude Code and Codex, then both apply the
  same selection and evidence rules and the disabled path preserves existing behavior.
- AC-T7 (REQ-T8). Given a preservation-only leaf, a justified no-test leaf, and an unjustified
  no-test for a mandatory testable guarantee, when Stage 2 validates, then the first two publish
  an independent verdict and evidence reference consumed by Stage 3, and the third holds
  integration. (038 AC-11.)
- AC-T8 (REQ-T9). Given a stack where a later PR and its same-PR fix complete a composite, when
  integration verifies each prefix, then the earlier prefix records the future guarantee as
  deferred with its prerequisites and the later prefix proves the newly-applicable composite
  guarantee and any affected earlier guarantee before retarget or merge. (038 AC-15.)

## Traceability (Master REQ ↔ AC)

| Requirement | Acceptance criteria |
| --- | --- |
| REQ-A1 | AC-A1 |
| REQ-A2 | AC-A1 |
| REQ-A3 | AC-A2 |
| REQ-A4 | AC-A3 |
| REQ-A5 | AC-A3, AC-T6 |
| REQ-A6 | AC-A4 |
| REQ-C1 | AC-C1 |
| REQ-C2 | AC-C2 |
| REQ-C3 | AC-C3 |
| REQ-C4 | AC-C4 |
| REQ-C5 | AC-C4 |
| REQ-C6 | AC-C2 |
| REQ-C7 | AC-C7 |
| REQ-Q1 | AC-Q1 |
| REQ-Q2 | AC-Q2 |
| REQ-Q3 | AC-Q3 |
| REQ-Q4 | AC-Q4 |
| REQ-Q5 | AC-Q5 |
| REQ-Q6 | AC-Q6 |
| REQ-Q7 | AC-Q7 |
| REQ-T1 | AC-T1, AC-T6 |
| REQ-T2 | AC-T1, AC-T3, AC-T6 |
| REQ-T3 | AC-T1 |
| REQ-T4 | AC-Q1 |
| REQ-T5 | AC-T2 |
| REQ-T6 | AC-T2 |
| REQ-T7 | AC-Q2, AC-Q3 |
| REQ-T8 | AC-Q4, AC-T7 |
| REQ-T9 | AC-Q4, AC-T8 |
| REQ-T10 | AC-T4 |
| REQ-T11 | AC-T3 |
| REQ-T12 | AC-T5 |
| REQ-T13 | AC-T3 |

### Spec 038 → Master PRD traceability — per requirement AND per AC (F8/F10)

Requirements:

| 038 REQ | Master | Master AC |
| --- | --- | --- |
| REQ-01 | REQ-T1, REQ-T4, REQ-Q1 | AC-T1, AC-Q1 |
| REQ-02 | REQ-T2 + parity NFR | AC-T1, AC-T3, AC-T6 |
| REQ-03 | REQ-T1, REQ-T3 | AC-T1 |
| REQ-04 | REQ-T4, REQ-Q1 | AC-Q1 |
| REQ-05, REQ-07 | REQ-T4, REQ-T5 | AC-T2 |
| REQ-06 | REQ-T5 | AC-T2 |
| REQ-08 | REQ-T3 | AC-T1 |
| REQ-09 | REQ-T6 | AC-T2 |
| REQ-10 | REQ-T7, REQ-Q7 | AC-Q2, AC-Q7 |
| REQ-11 | REQ-Q2, REQ-T7 | AC-Q2 |
| REQ-12 | REQ-T7 | AC-Q2 |
| REQ-13 | REQ-Q3, REQ-T7 | AC-Q3 |
| REQ-14 | REQ-Q4, REQ-T8 | AC-Q4, AC-T7 |
| REQ-15 | REQ-Q4, REQ-T9 | AC-Q4, AC-T8 |
| REQ-16 | REQ-Q4, REQ-T9 | AC-Q4 |
| REQ-17 | REQ-T10 | AC-T4 |
| REQ-18 | REQ-T12 | AC-T5 |
| REQ-19, REQ-20 | REQ-T12 | AC-T5 |

Acceptance criteria (038 AC-01..AC-17):

| 038 AC | Master absorber | Status |
| --- | --- | --- |
| AC-01 | AC-T1, AC-Q1 | COVERED |
| AC-02 | AC-T1 | COVERED |
| AC-03 | AC-T2 | COVERED |
| AC-04 | AC-T1 (resume reuse + feature-branch bar explicit) | COVERED |
| AC-05 | AC-Q3 (preserved witness outside RED now explicit) | COVERED |
| AC-06 | AC-Q2 | COVERED |
| AC-07 | AC-Q7 (new) | COVERED |
| AC-08 | AC-Q4 | COVERED |
| AC-09 | AC-Q4 | COVERED |
| AC-10 | AC-T4 | COVERED |
| AC-11 | AC-T7 (new) | COVERED |
| AC-12 | AC-T5 | COVERED |
| AC-13 | AC-T5 | COVERED |
| AC-14 | AC-T6 | COVERED |
| AC-15 | AC-T8 (new) | COVERED |
| AC-16 | AC-Q4 (read-back + no duplicate merge explicit) | COVERED |
| AC-17 | AC-Q3 + edge case | COVERED |

All 20 038 REQ and all 17 038 AC now map to a Master REQ/AC. The "every 038 goal absorbed"
claim is supported after v2; REQ-T13 additionally adds the standalone-reuse goal beyond 038.

## Risks

| Risk | Impact / likelihood | Mitigation |
| --- | --- | --- |
| Loop-definition extraction accidentally changes spec-run control flow | High | AC-A1 requires a resume fixture proving RED checkpoint, receipts and Validator isolation; the loop-single-source NFR forbids spec-run calling `/atomic-execution` |
| State merge drops an obligation/anchor | High | Not applicable to committed scope (no family merged); if OQ-6 is taken up, anchor-preserving merge + `lint-instructions.py` cross-reference check + per-rule acceptance |
| Per-leaf rule tokens are largely irreducible; goal 2 under-delivers on the rule axis | Medium — acknowledged honestly (N6), but the session-core cut (REQ-C7) now delivers the largest per-leaf reduction | Rule-axis targets are regression ceilings (spec-run ≤27050 words, per-leaf ≤26635), not cuts; the committed session-core relocation cuts ~1952–3904 words/leaf; the already-shipped context packet (non-rule context) is preserved; the word-budget guard prevents future growth |
| Session-core relocation (REQ-C7) drops a safety obligation or breaks a binding test | Medium | The content moved is doc-only (no rule reads it; grep clean); obligation map (`measure-context.py obligations`) fails on any relocated obligation; the `## git-rails` heading and `capture-wrapper:` line stay, so `check-capture-output.py` still passes; AC-C7 requires a parity fixture proving a git-rails-reasoning agent reaches the reference; it is a claude always-on change (codex has no such table) and must still pass both-harness deploy/qualification |
| Relocated reference is flagged `reference-orphan` and fails deploy | Medium (would block REQ-C7) | `reference-orphan` needs a top-level **rule/workflow** citer, not `capabilities.md` (`measure-context.py:1112`, `cited` built at `:1048-1068`); REQ-C7/AC-C7 cite it in the prose of `contract-git-enforcement` via a `` `ref-git-rails-residual-risks` `` span — a non-`loads:` citation (references forbid `loads:`, `:239`), so it is reachable on-demand without re-entering the closure; AC-C7 asserts the `reference-orphan` pass |
| Enabled full-method path raises real tokens while the word budget looks flat | High (F7/N10) | Quantified: ~8740 words/reviewer spawn; consolidated placement caps it at ≤2 spawns delivery-bound (~+48%), ≤1 standalone, 0 short; recorded per leaf (REQ-Q6); owner bottom-line states it up front; PRD does not claim the enabled path is cheaper |
| Word proxy diverges from real tokens | Medium | One tokenizer spot-check before Phase-0 budgets freeze (Open Question) |
| Advisory→delivery admissibility abused | Medium | REQ-T13 re-verification; standalone record never admits a candidate alone |
| Codex lacks packet mechanism | Medium | Tier-1 optional with direct-load fallback (REQ-C6); both-harness qualification (AC-T6) |
| Scope collision with 018/019/020/027 | Medium | Referenced only; REQ-Q5 bound self-contained; parallelism out of scope |

## Assumptions

- A-01 | Context-packet, scoped-verification and bounded-output mechanisms (013-017) are
  delivered and usable | Source: `.ai/specs/README.md` dependency order | Reversible: no
  (prerequisite). (Spec 019 is **not** a prerequisite — REQ-Q5 is self-contained.)
- A-02 | Word closures from the canonical `measure-context.py` are an acceptable interim token
  proxy, to be calibrated by one tokenizer spot-check | Source: roadmap "word/byte reductions
  are diagnostics" | Reversible: yes.
- A-03 | The loop *definition* can be extracted to one cited rule without moving spec-run's
  checkpoint boundaries | Source: evidence §6; `atomic-execution.md` handoff note | Reversible:
  yes (keep the text inline if extraction risks a boundary).
- A-04 | Testing-method activation via a project runbook policy is acceptable (038) | Source:
  spec 038 A-02 | Reversible: yes.
- A-05 | Both harness packages can carry the new skills and the REQ-C7 reference relocation | Source: evidence §10 |
  Reversible: yes.

## Decisions

Alternatives weighed (owner rule: no silent architectural choice).

1. **spec-run vs orchestrator "duplication".**
   - (a) Extract only the loop *definition* to one cited rule; spec-run keeps its spawn +
     RED report-and-wait + isolated Validator boundaries. *Chosen (v2).* Honest: the control
     flow was never duplicated — `/atomic-execution` is a single-context progress marker, not a
     handoff (evidence, F1).
   - (b) Have spec-run's sub-agent run `/atomic-execution`/`/atomic-validation`. *Rejected:*
     collapses the RED checkpoint and Validator isolation and can *raise* per-leaf load (adds
     the orchestrator closure on top of the step-skills).
   - (c) Delete the standalone orchestrators. *Rejected:* loses standalone phase entry.
2. **Rule consolidation.**
   - (a) Merge the state family only (identical 34/34/34 loaders). *Chosen in v2, reversed in v6
     (N12):* the deploy name-map cannot encode a many→one merge (`deploy-skills.py` rejects a
     reused target — verified), and the merge saves ~0 words (−2 objects only), so it is not
     worth a failing-check-first tooling change. **No family merge is in the committed scope;**
     the state merge is deferred to OQ-6.
   - (b) Merge TDD/run-log/orchestration too. *Rejected (v2):* non-uniform loaders; the
     orchestration parent is tier-0; a whole-file merge raises the proxy for subset-loaders (F4).
   - (c) Leave all fragmentation. *Effectively chosen for the committed scope (v6):* no rule is
     dead, and the one safe merge (state family) is both near-zero-benefit and tooling-blocked,
     so the deploy/lint surface is left as-is and goal 3 is met honestly ("nothing redundant").
3. **Testing-method packaging.**
   - (a) Two modes — advisory-standalone (no binding, not admissible alone) and delivery-bound
     (parent branch-tip-verified), with a re-verification admissibility rule. *Chosen (v2).*
     Satisfies owner goal 5 without breaking 038's parent-bound contract (F2).
   - (b) One standalone mode that activates from the runbook directly. *Rejected:* contradicts
     038:167-176 (feature-branch/working-checkout cannot activate).
   - (c) Keep them inside deliver-spec (038 as written). *Rejected by the owner.*
4. **Token budget enforcement.**
   - (a) Numbered per-role word budgets (canonical tool) + regression guard + enabled-path reviewer-spawn
     ceiling. *Chosen (v2).*
   - (b) No guard. *Rejected:* regressions creep back (spec-run grew to 27655 words this way).
   - (c) Real-token budget now. *Deferred:* no in-repo tokenizer; one spot-check planned.
5. **Repair bound — value of the constant (N3).**
   - (a) Two independently re-checked attempts, then owner stop. *Chosen.* Rationale for
     **two** specifically: the first attempt covers a transient or shallow miss (a flaky check,
     a one-line fix); the second covers a genuinely corrected approach after the independent
     recheck of the first; empirically a third attempt rarely converges and mostly burns tokens
     re-treading the same ground, which conflicts with goal 2. Two keeps the sequential stack
     moving without an unbounded loop.
   - (b) One attempt. *Rejected:* a single retry cannot distinguish a transient miss from a
     wrong approach — it forces an owner stop on the common case of a shallow, fixable defect.
   - (c) Three or more. *Rejected:* marginal convergence gain for a disproportionate token cost
     and a longer stall of the blocked stack; if a leaf needs three, the decomposition or the
     RED set is suspect and an owner stop is the right signal.
   - Spec 019, if delivered, MAY refine this bound; the default of two holds without it (F6).
6. **Thin-wrapper merge (N1).** Whether to merge `/execution` into `/execution-execute`
   (remove one hop) is an owner architectural choice with standalone-entry/resume/quick-tier
   trade-offs; presented as options in OQ-4 rather than decided here.
7. **Independent-reviewer placement (N10).** (a) one retained sealed pre-GREEN reviewer for
   omission+RED + one candidate reviewer at integration (2 spawns delivery-bound, 1 standalone,
   0 short). *Chosen.* Lowest token cost that preserves all three 038 independence gates by
   sealed ordering. (b) three separate spawns — *rejected*, +~8740 words for no independence
   gain. (c) fold pre-GREEN review into the post-GREEN Validator — *rejected*, it would run the
   omission/RED gates after GREEN, breaking RED-before-GREEN (REQ-Q3).
8. **Session core — reduce or treat as fixed (N15).**
   - (a) **Relocate the git-rails residual-risk documentation** (X1–X20 table + limitations,
     ~998 words) to an on-demand reference; keep obligations and rule-read capability records
     always-on. *Chosen (v7).* It is the largest repeated per-leaf cost, the content is pure
     documentation (no rule reads it, no test pins it), and the on-demand-reference mechanism and
     obligation map already exist — so it is a committed requirement (REQ-C7), not an exemption.
   - (b) **Treat the session core as fixed** (v6's position). *Rejected (v7):* it declared the
     single largest repeated cost off-limits on an unexamined assertion while auditing smaller
     items — demonstrably too conservative once the content was measured and classified.
   - (c) **Also move the git-rails semantics and capability records.** *Deferred to OQ-8:* the
     records are read by rules in always-on instructions, so moving them is a contract change, not
     a content move; offered to the owner with its cost rather than taken unilaterally.

## Open Questions

- Non-blocker. One tokenizer spot-check on one representative Implementer+Validator leaf to
  calibrate the word proxy and freeze the Phase-0 budget numbers.
- Non-blocker. No rule merge is in the committed migration (REQ-A4); any merge is deferred to
  OQ-6. If OQ-6 is taken up, the merged rule name (`contract-state`) and the exact readers to
  update are decided there.
- Owner decision. Which InvestAI tasks and operating threshold the pilot enrols, and supported
  runner-native case IDs/output formats (carried from 038).
- OQ-4 — Owner decision (N1). Should `/execution` be merged into `/execution-execute` to remove
  one call hop? Options:
  - (a) **Merge.** One fewer skill and hop; `/execution-execute` becomes the Phase-2 entry.
    Trade-off: callers and docs that invoke `/execution` must be redirected; the resume point
    and any `/execution`-specific guard move into `/execution-execute`; retired-name + name-map
    churn on both harnesses.
  - (b) **Keep as-is.** Zero migration risk; preserves the symmetric discovery/execution/
    validation orchestrator trio; the 76-line wrapper (thin only in full tier) cost is negligible.
  - (c) **Keep but thin further** — strip any duplicated prose from `/execution`, leaving a
    minimal dispatcher. Middle ground; small saving, low risk.
  Recommendation: (c) unless the owner wants the hop gone; (a) only if goal 1 is to be shown by
  a concrete tree reduction. No option affects per-leaf token load materially (evidence §6).
- OQ-5 — Owner decision (N9). Does the owner want a larger per-leaf rule-token cut than the ~0%
  the measurement supports? The only measured route is **splitting large core rules into smaller
  skills** so an agent loads only the sub-skill its steps use. Options:
  - (a) **Do not split.** *Recommended.* The per-agent union aggregates the needs of all three
    steps, so the measured safe-split ceiling is near zero (see the budget-table analysis);
    splitting also raises the skill count (against goal 3) and the name-map/deploy surface on both
    harnesses. Rule tokens stay flat with the regression guard.
  - (b) **Split a named set** (e.g. `contract-output` into capture vs evidence, `contract-task-
    description` into read vs amend) only where a per-rule measurement shows a step that needs no
    part — to be produced before any split. Small, measured, with deploy churn.
  The PRD does not split rules on its own; it surfaces the measured ceiling for the owner.
  (Prose-shortening of rule/workflow bodies is a *separate* route — see OQ-7; it was not, as an
  earlier draft implied, already done by spec 013.)
- OQ-6 — Owner decision (N12). Does the owner want the state family (`contract-state-files`,
  `-layout`, `-receipts`) merged into one `contract-state`, for −2 deploy/lint objects (goal 3)?
  This is **not possible in today's tooling**: `docs/name-map.json` encodes only one→one and
  one→many (split) rows, and `scripts/deploy-skills.py` rejects any target reused across rows
  (verified at the collision check), so a 3→1 merge cannot be expressed. Options:
  - (a) **Do not merge.** *Recommended.* The merge saves ~0 words (the three rules are co-loaded
    as a union regardless), so the only benefit is object count; it is not worth a deploy-tool
    contract change. Goal 3 is better served by noting that no rule is dead (nothing to remove).
  - (b) **Extend the tooling, then merge.** Add a many→one name-map encoding via a failing-check-
    first contract change to the schema, `deploy-skills.py` and `lint-instructions.py` on both
    harnesses, then merge. Cost: a tooling/validator change and dual-harness re-qualification for
    a ~0-word, −2-object gain. Only if the owner values the smaller object count for its own sake.
- OQ-7 — Owner decision (N13). Does the owner want to shorten workflow/rule *body prose* to cut
  per-leaf words? This is a real, measured lever that spec 013 did **not** touch (013 did context
  tiering, bounded reports and on-demand references — evidence §8 — not the 42 workflow bodies or
  76 rule bodies). The largest per-leaf items are workflow bodies: the Implementer agent's three
  step-skill bodies total **4661 words** (`atomic-execution-implement` 2130, `-tests` 1901,
  `-finalize` 630) and the Validator's total **3810** (`-check` 2033, `-close` 997, `-propose`
  780). Options:
  - (a) **Do not shorten.** *Recommended for the committed scope.* These bodies carry executable
    contract clauses (gate order, RED/GREEN obligations, receipt formats); trimming risks dropping
    a behavior-bearing clause, which is exactly the first-time-quality regression goal 4 guards
    against. The measured ceiling is unquantified because a safe cut requires a clause-by-clause
    audit that has not been done.
  - (b) **Audit then trim non-contract exposition** (rationale asides, restated examples) with a
    per-skill before/after `measure-context.py` delta and a parity fixture per skill. Bounded,
    measured, but it is net new work with a behavior-regression risk and must gate on the parity
    fixtures. No number is promised until the audit produces one.
- OQ-8 — Owner decision (N15, deeper session-core trim). REQ-C7 relocates the ~998-word git-rails
  residual-risk table (committed, clearly safe). Beyond it, two further chunks of
  `capabilities.md` could in principle move: the git-rails **deny/permission-mode semantics**
  (~597 words) and the **capability records** (logging/finalization/sub-agent records, ~443
  words). Does the owner want either pursued? Options:
  - (a) **Stop at REQ-C7.** *Recommended.* The capability records are read by rules in always-on
    instructions (`contract-phases` §77 treats "`no`/`unknown`/absent capability records in
    always-on instructions"; `contract-run-log-routing`, `contract-git-flow`/`-enforcement` cite
    the harness capability record), so moving them would require redefining those rules — a
    behavior change, not a content move. The deny/permission-mode semantics are the closest thing
    to a git obligation and are safest left beside the `contract-git-*` rules.
  - (b) **Also move the deny/permission-mode semantics** to the residual-risk reference, with a
    cross-reference-preserving fixture and an obligation-map pass proving none is an obligation.
    ~+597 words/spawn saved; moderate risk (the `capture-wrapper:` line and heading must stay for
    `check-capture-output.py`).
  - (c) **Redefine the record-reading rules** to consult an on-demand reference, then move the
    capability records too. Largest additional saving but a genuine contract change to
    `contract-phases`/`-run-log-routing`/`-git-*`, routed failing-check-first. Only if goal 2 is
    worth reopening those rules.
- OQ-9 — Owner decision (N15, re-spawn count). The session core is re-paid on every spawn, so the
  **2–4 spawns/leaf** multiply it (and REQ-C7's saving). This PRD treats the spawn model as a
  given, but the count is itself a token/quality lever. Options:
  - (a) **Keep the current model.** *Recommended.* 2 spawns/leaf disabled (fresh Implementer +
    isolated Validator) and up to 4 enabled (+ reviewers) are what buy goal 4: the Validator's
    isolation and the pre-GREEN reviewer's independence depend on being *separate* fresh agents.
    Collapsing them would re-use context across a boundary 038/F1 deliberately keeps clean.
  - (b) **Collapse a boundary** (e.g. run the pre-GREEN reviewer in the Implementer's context, or
    the Validator in the orchestrator's) to save one session core (~4840 words) per collapse.
    Direct token saving, but it trades away the independence that is the whole point of the gate —
    a goal-4 regression the owner must accept explicitly. Not recommended without an owner call.

## Migration / phasing plan

Each phase is independently shippable, reversible, with a smoke-checkable acceptance; no phase
changes consumer delivery/validation endpoints until its guard passes on both harnesses.

- **Phase 0 — Instrumentation.** Add `measure-context.py` budget output; record the baseline
  (table above) and freeze targets after the tokenizer spot-check. Add quality-proxy + reviewer-
  spawn fields to the run log. Accept: baseline recorded; suite green; telemetry non-blocking.
  Rollback: drop the fields.
- **Phase 1 — Session-core trim + tiering and conditional loading.** Relocate the git-rails
  X1–X20 residual-risk table + limitations prose from always-on `capabilities.md` to an on-demand
  reference `rules/reference/git-rails-residual-risks.md`, cited in the prose of
  `contract-git-enforcement` (so `reference-orphan` passes), keeping the heading, the
  `capture-wrapper:` line and all capability records always-on (REQ-C7); validate with the
  obligation map. Remove tier-0 (always-on) rules from workflow mandatory lists so they are not
  re-declared per step (REQ-C1); convert mode-specific flow/role rules to conditional loads,
  including `contract-git-repositories` → conditional on multi-repo mode (REQ-C3), the one genuine
  spec-run drop. No rule family is merged (REQ-A4): the name-map has no many→one encoding and the
  state merge saves ~0 words, so it is deferred to OQ-6. Accept: AC-C7 (always-on ≤ 4840;
  `check-capture-output.py` + obligation map pass; reference reachable), AC-A3 (no family merged;
  name-map/retired-names consistent; both harnesses deploy and pass), AC-A4 (standalone/quick/
  unowned parity), AC-C1, AC-C3. Rollback: restore the relocated reference into `capabilities.md`
  (and drop the `contract-git-enforcement` citation) and the mandatory declarations from version
  control.
- **Phase 2 — Loop-definition extraction + budget guard.** Extract the per-leaf order/gates to
  one cited rule; keep spec-run's boundaries (REQ-A1/A2) and prove with a resume fixture
  (AC-A1). Add `check-context-budget.py` with Phase-0 numbers (REQ-C4). Ensure role packets on
  spawn (REQ-C2). Accept: AC-A1, AC-A2, AC-C2, AC-C4. Rollback: inline the text again; budget
  advisory until the guard is enabled.
- **Phase 3 — Testing-method skills, disabled by default.** Ship the two rules and four skills
  with two-mode activation and conditional hook points (REQ-T1/T2/T11/T13, REQ-Q1-Q4, REQ-Q7).
  Add `check-test-method.py` incl. disabled-parity and both-harness qualification. Implement the
  consolidated reviewer placement (Decision 7) and measure the actual reviewer-spawn closure with
  `measure-context.py` to confirm the ~8740-word/spawn estimate; record the per-leaf enabled cost
  (REQ-Q6). Accept: AC-T1-T4, AC-T6-T8, AC-Q1-Q4, AC-Q7 for an opted-in fixture; disabled parity
  exact; measured enabled cost within the stated bound. Rollback: policy stays off.
- **Phase 4 — Self-bounded repair + pilot.** Wire the two-attempt repair loop (REQ-Q5) and
  `test-method-pilot` (REQ-T12). Run the InvestAI pilot isolated/reversible. Accept: AC-Q5,
  AC-T5. Rollback: disable policy; pilot artifacts isolated.

## Readiness Checklist

**READY FOR DEVELOPMENT.** The two round-1 BLOCKERs are resolved (F1: loop-definition-only
extraction with boundary-preservation AC and resume fixture; F2: two-mode activation with a
re-verification admissibility rule). The remaining items are non-blocker design/owner questions.

1. PASS. Goal states the four outcomes and their boundary; goal-1 (call-tree) coverage stated
   honestly in `## Call-tree simplification: scope and limits` — the tree is preserved because
   it is behavior-bearing, with one optional wrapper merge offered as OQ-4; no "shallower
   stack" is claimed.
2. PASS. Scope exclusions preserve quick/standalone paths and separate programs; all rule-family
   merges are excluded from the committed scope (TDD/run-log/orchestration on loader grounds; the
   state family deferred to OQ-6 on tooling grounds).
3. PASS. Each requirement has a stable id and EARS behavior; REQ-Q5 now carries its own bound.
4. PASS. Master REQ↔AC trace both ways; 038's 20 REQ and 17 ACs mapped, AND every normative 038
   passage (selection table, calibration, activation/recovery, review-and-integration, pilot
   protocol, data model, NFRs, edge cases) is reproduced or restated in this PRD — **Appendix A**
   plus the Data Model / NFR / Edge-Case tables — so an implementer never needs to open 038.
5. PASS. Each AC specifies an observable outcome with a check.
6. PASS. Budget (with numbers), parity, loop-single-source, enabled-cost, harness and
   quality-proxy checks are verifiable offline. Goal-2's token result is stated plainly up front
   (`## Bottom line for the owner`): the largest committed cut is the session-core relocation
   (REQ-C7, ~−1952 to −3904 words/leaf), plus a ~2% spec-run cut, per-leaf rule load held flat
   (two in-rule levers measured and shown empty), preserved packet reuse, and a quantified ~+48%
   delivery-bound increase on the enabled full-method path — not a hidden claim.
7. PASS. Loop-definition, load-manifest, packet, two-mode method, advisory, and candidate
   records have defined contracts; the deferred state-merge record (OQ-6) is marked not-committed.
8. PASS. Edge cases cover the collapse hazard, packet loss, merges, disabled policy, advisory→
   delivery admissibility, candidate/composite change, publication race, budget overage,
   non-converging repair, pilot failure.
9. PASS. Assumptions and deferred pilot inputs recorded; 019 is not a prerequisite.
10. PARTIAL. Seven owner decisions (pilot inputs, OQ-4 wrapper merge, OQ-5 rule-splitting, OQ-6
    state-merge-via-tooling, OQ-7 body-prose shortening, OQ-8 deeper session-core trim, OQ-9
    re-spawn count) and one non-blocker question (tokenizer spot-check) remain; the reviewer
    placement (N10) and the committed session-core trim (REQ-C7) are decided, not deferred. None
    blocks development — every committed phase has checkable content without them.
11. PASS. Existing-behavior citations verified in the source tree (evidence.md; F1/F4
    re-verified in round 1; the per-agent union figures and tier-0/frontmatter overlap
    re-verified in round 2 via the union model; all budget numbers re-derived in round 3 with the
    canonical `measure-context.py` via `measure4.py`).
12. PASS. Testing methods and workflow tiers use distinct terminology; the two method modes are
    named distinctly.
13. PASS. Architecture, context, quality, methods, migration form a bounded deliverable.
14. PENDING. Independent review continues (round 5+).

Review: rounds 1-4 critiques addressed (v2-v5); budget numbers use the canonical tool and unit
(words); the two reduction levers are measured (not asserted) empty; the enabled-path cost is
quantified with a consolidated-reviewer placement; the owner token bottom line is headlined.
Critic re-review pending.

## Appendix A — Absorbed spec-038 content (normative)

Spec 038 will **not** be implemented separately; its normative content is reproduced here so an
implementer can build the testing-method skills, `check-test-method.py` and the pilot from this
Master PRD alone. This appendix is normative: where a REQ-T cites "Appendix A.x", the rules below
are the binding detail. (Field-list records remain in the Data Model section, which enumerates
every field inline; "As spec 038" there is provenance, not a live dependency.)

### A.1 Selection table (binds REQ-T4, REQ-T5, `test-method-select`)

Select the testing method for each leaf by the most serious observed consequence of the change:

| Observed consequence of the change | Required method |
| --- | --- |
| Direct change to a charging or access decision, or a change to inputs or wiring that can alter either decision | Full |
| Change to a critical financial calculation, or a credible path to data loss or corruption, a confidentiality breach, or an irreversible operation | Full |
| Failure to meet an operational requirement that could materially harm users or operations, or another concrete risk of material harm that remains unresolved | Full |
| Other cases with no mandatory trigger and no unresolved material risk, including a reversible local edit with an adequate boundary check | Short |

Governing rule: apply the full triggers before considering short. Judge materiality by the
affected user or asset, the plausible impact, the recovery available and the existing protection.
For plans with mixed effects, apply the table **per leaf** and record why adjacent changes can
affect a protected outcome. Selection is **independent of the existing test level**.

### A.2 Calibration procedure (binds REQ-T5, REQ-T6/omission gate, `test-method-review --phase omission`)

When calibration is enabled, the coordinator gives the author and the reviewer the **same**
accepted source scope and existing checks **in separate contexts**, and captures each initial
assessment under a **distinct verified worker or qualified human reviewer identity** before
revealing either assessment. For full testing, the independent omission assessment is collected
**before** that reviewer receives the authored risk list or tests. If a reviewer has seen
material meant to remain hidden, a **fresh qualified reviewer** is used and the earlier record is
kept as superseded. An unavailable reviewer **holds** the affected gate. On resume, intact sealed
records are reused **only** for the same inputs and role boundaries; a changed input requires a
fresh assessment where affected.

### A.3 Activation & recovery contract (binds REQ-T1, REQ-T2, REQ-T3)

In the base commit's tracked project runbook, a single `## Testing method policy` section carries
`testing-methods: off` or `testing-methods: v1`; when enabled it also requires `calibration: yes`
or `calibration: no`. The supported policy version resolves to the shipped selection and review
instructions. Activation binds a **digest** of the canonical activation fields and the shipped
policy bytes, with their source identities. An absent section, or explicit `off` at intake,
disables the feature with no method loads. **Duplicate keys or sections, malformed or unsupported
settings, and an unreadable declared source block enrollment** (→ hold). An uncommitted, draft or
feature-branch declaration **cannot** activate the current run.

Only the verified parent hands the bound activation to its development child; method-specific
instructions load **only after** admitting an enabled activation. A delivery already bound before
this feature, or admitted with activation off, stays on its original route. For a bound enabled
run, compare the activation fields from the **current verified integration-branch tip** and the
locally resolved shipped policy bytes against the bound digest at resume, before starting an
affected leaf, and before any Stage-3 retarget or merge; read the branch tip through existing
target verification (the candidate and the working checkout cannot supply the authoritative
declaration). Unrelated runbook edits do not affect this comparison. An unverifiable tip, a new
policy digest, invalid settings or loss of the declaration **holds progression**. Resume only
after the bound versions are restored, or after an owner-authorized reconciliation records a valid
new enabled binding and renews every affected review. **Disabling applies to future deliveries
only; it cannot waive outstanding obligations in an enabled delivery, and required evidence stays
visible if an existing scope amendment changes a guarantee's applicability.**

### A.4 Review & integration rules (binds REQ-T7, REQ-T8, REQ-T9, and the candidate-admission obligations)

- **Preserved-guarantee witness.** A passing existing test can witness a preserved guarantee if
  its assertion and fixture exercise that guarantee; keep it **outside** the frozen new RED set and
  recheck it if material dependencies change. If mixed work needs new characterization of a
  preserved guarantee, use a **separate preservation-only leaf** meeting the existing
  characterization conditions; hold for plan reconciliation if that split cannot be made.
- **RED approval before GREEN.** Before the Implementer's GREEN continuation, the coordinator
  accepts a **distinct reviewer's** verdict over the predicted and observed failure for every
  designated changed-behavior case, binding baseline, any authorized collection-only stub, test
  identity and observed assertion. A changed test or baseline requires renewed approval for
  affected cases. GREEN additions may supplement approved evidence, but a **GREEN-only case cannot
  retrospectively establish RED**; a new changed-behavior obligation lacking a sufficient RED
  witness is reconciled through the existing test-plan amendment or a separate authorized repair.
- **Full-testing thresholds.** Reconcile consequential omitted states and boundaries before RED
  review. When availability or latency is material, establish the **workload, threshold and
  evidence source** before planning completes; send an unresolved material threshold back to
  planning. A controlled-fault trial is **inconclusive** if its healthy control fails, the expected
  assertion is not reached, or a timeout prevents observation.
- **Native evidence identity.** Native execution evidence identifies the invocation and its
  collected case (including parameterization). When a structured result is incomplete, require
  usable native capture and verified effective inputs, or rerun under those conditions. A
  **skipped, filtered, stale, ambiguous, partial, unreviewed or failed** case leaves the guarantee
  unresolved. Reject results from different test or fixture bytes even if the case ID and claimed
  commit match.
- **Per-prefix applicability.** Freeze per-prefix applicability with the ordered publication
  manifest: include mandatory guarantees delivered by the current PR (fixes sharing it included),
  applicable prior guarantees, and task/composite invariants whose prerequisites are now present.
  Defer a future guarantee only with its prerequisite PRs or composite and an explicit reason; at
  the first prefix containing those prerequisites that guarantee enters the required set. **The
  final prefix has no unresolved mandatory guarantee.** The reviewer records impact for each
  applicable prior guarantee; uncertain impact requires current proof. Preserve the existing
  independent combined-result review for composites.
- **Candidate acceptance.** Complete a prefix's candidate acceptance before requesting retarget or
  merge. For an unchanged candidate with valid evidence, reuse the acceptance record. Run any
  required new check in a **permitted isolated checkout materialized from the verified frozen
  publication plan** (its current target and predecessor changes included); verify the checkout's
  index and actual candidate bytes against the expected Git tree, and **fingerprint effective
  inputs before and after** the invocation. Treat unexpected overlays, unaccounted inputs, changes
  during execution, and inability to materialize the candidate as unresolved evidence. **A computed
  tree hash or a passing check at the PR head alone cannot establish what ran.** If a candidate
  changes, rerun affected or ineligible checks and bind their independent verdicts to the new tree;
  carry unaffected results only through the existing eligible-reuse and accepted input-equivalence
  decision. Retain existing ancestry, overlap, expected-head and live-policy checks; a conflicting
  target change follows the existing stop and separately authorized recovery path.
- **Read-back.** Read back the actual effect of every publication request. If the provider has
  already integrated a different tree or the effect is uncertain, report the discrepancy, withhold
  success and hold later writes while reconciling the actual tree and its evidence. A post-request
  target race cannot be treated as prior approval; resume or retry only through the existing
  reconciliation procedure.
- **Evidence storage.** Keep private requirements, assertions and artifacts in task evidence; the
  run log retains process telemetry only. Reuse existing task/review storage, provider artifacts,
  runner output and receipt handling.

### A.5 Pilot comparison protocol (binds REQ-T12, `test-method-pilot`)

1. Start with **two fresh real InvestAI tasks** — one affecting a financial or access decision,
   one with a material operational threshold under load; both exercise full testing. Use isolated
   copies for ordinary InvestAI, the proposed integration and BMAD-with-TEA. Freeze the ordinary
   process and the selected BMAD/TEA route and versions before enrollment. Match the starting tree,
   requirements, tools, model and per-role reasoning settings, and resource budget. These two tasks
   leave **short** performance unmeasured; before claiming a short-method benefit or wider adoption,
   enroll separate fresh short-eligible work under the same protocol and report it by risk class.
2. Before authors see the tasks, an **independent evaluator** freezes the public test interface,
   the healthy reference, and the fault manifest with IDs, severity, expected violated behavior and
   acceptance criteria. Freeze each arm's tests before running them against that shared interface
   and the same healthy and faulty references. **Count a detection only when a healthy control
   passes and the implicated assertion actually fails on the specified fault.** Mark nonportable
   cases, incompatible fixtures and infrastructure failures inconclusive with a reason. A clean
   healthy execution whose relevant assertion misses the fault is a **missed detection**.
3. Report serious misses, false failures on healthy controls, and inconclusive cells per arm; then
   elapsed time and tokens from intake to independent acceptance or termination (planning, review,
   rework and reruns included). Preserve incomplete and unaccepted attempts and their effort.
   **Cost per accepted task** = each arm's total effort ÷ its accepted tasks; if none are accepted,
   report total effort and mark that ratio unavailable. Record test count, distinct guarantees,
   suite runtime and routing mistakes; state the observation window for later escaped defects;
   report the defect, consequence and incremental cost of any observed protection gain in its risk
   class. **Incomparable evidence cannot support wider activation.**
4. Two tasks can justify another trial. A wider rollout requires an **owner decision** backed by
   representative risk classes, preserved mandatory guarantees and measured benefit against a
   comparable process. Suspend the affected scope on a confirmed mandatory miss, restore the
   effective check and obtain independent verification before restart. **Version the selection rule
   only when following the rule caused the miss**; a test-design or fixture failure is corrected in
   its own evidence.

Confidentiality (038 NFR): keep pilot fixtures **isolated**, use **synthetic data**, retain
artifacts under the **project evidence policy**, and keep run-log output within the **existing
telemetry contract**. (Also carried as the Confidentiality NFR row; asserted by AC-T5.)

### A.6 Coverage of 038's other normative sections

- **Data Model** (038 §Data Model) — reproduced inline in this PRD's `## Data Model` (the fields of
  each record listed): project policy/activation, leaf method decision, **design evidence**,
  **validation (guarantee) evidence**, candidate inventory, pilot comparison; plus the
  advisory-standalone record (REQ-T13, beyond 038). All six 038 records are present.
- **Non-Functional Requirements** (038 §NFR, all five) — each has its own row in this PRD's
  `## Non-Functional Requirements` table: **Disabled-method parity** (+ REQ-T2), **Bounded short
  method** (+ REQ-T6, Appendix A.5 step 1), **Reproducibility**, **Harness compatibility**
  (both distributions resolve the same policy; quick handoffs tested; live provider evidence
  reported separately), and **Confidentiality** (isolated fixtures, synthetic data, artifacts under
  the project evidence policy, run-log within the telemetry contract — bound to REQ-T12/A.5,
  asserted by AC-T5).
- **Edge Cases** (038 §Edge Cases, all 12) — carried in this PRD's `## Edge Cases & Failure Modes`
  as edge rows (missing opt-in, invalid/removed policy on resume, reviewer exposure/unavailability,
  mixed RED, aggregate/skipped green, candidate-tree change, deferred-prefix guarantee, target
  race, pilot timeout) or as the governing REQ obligation where no distinct row is needed
  (038 "cheap assertion despite wrong boundary" → short/full record requirements REQ-T6/T7;
  "retry presents valid evidence → reuse" → REQ-T9 unchanged-candidate reuse; "prior quick/unowned
  reaches the guard" → REQ-T10). Each maps through the 038→Master AC traceability.
- **Requirements/AC/Traceability** (038 §§Requirements, AC, Traceability) — all 20 REQ and 17 AC
  mapped in `### Spec 038 → Master PRD traceability`.
