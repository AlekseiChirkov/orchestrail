# Testing methods v1

For delivery require a verified enabled policy and accepted draft. Outside delivery
use the [standalone route](#standalone-records). Recheck before each leaf and publication attempt.
A changed declaration or instruction digest holds work until restored. A renewed
binding requires owner authorization and renewed independent reviews.

Before planning scenarios, record the affected behavior, guarantees, scope, method
and rationale for each leaf. Use full testing for charging or access decisions,
critical financial calculations (including changed inputs, units and wiring),
credible data loss, corruption, confidentiality breaches, irreversible operations,
material operational harm and unresolved material risk. Check indirect effects
even when a formula stays unchanged. Otherwise use short testing. Keep the existing
test level and review gates. For calibration, seal two independent assessments
of identical inputs before revealing either. Resolve disagreements against the
triggers and retain full testing while material risk remains unresolved.

For short testing, connect each outcome to a plausible defect and a decisive
assertion or explicit gap. Include an adequate boundary check. For full testing,
obtain an independent omission review before exposing the author's risks or tests,
reconcile differences and use independent expected results. Define workloads,
thresholds and sources for material operational guarantees. Demonstrate each
critical guarantee on healthy and isolated faulty implementations.

Keep passing preservation checks separate from new RED assertions. Require
independent approval of the intended assertion failures before implementation.
Collection failures, infrastructure errors, skipped cases and incomplete results
cannot prove a guarantee. Recheck all applicable guarantees on the verified
candidate tree before retarget or merge. Never reuse approval across changed
inputs without renewed review.

## Owner reconciliation

For an enabled delivery in Development or Integration, first resolve any pending
provider effect. Start the delivery session with the usual verified resume arguments
and add `--reconcile-testing-policy`. This one-shot session offers the delivery key,
record digest, verified target tip and old and new enabled policy digests. Present
that exact proposal to the owner. Only after live approval, send a single JSON
line with `authorization` equal to the unchanged proposal object and
`approval_reference` equal to the private review identifier. Never put the
approval or policy material in telemetry. Close the session without answering
if approval is unavailable.

Success archives the previous testing records, increments the generation and
exits. Resume normally. Reassess every affected leaf before planning or coding
and renew every review before publication. Bind new decisions, observations
and candidate checks to both the activation digest and generation even if a
former policy returns.

## Session and authority

The delivery parent alone sends one JSON object per line to its live leased
session. Require `ok: true` and use `result`. Stop on refusal or missing
evidence. Resolve pending effects first. At fresh admission, after ownership,
prior quick checks and `accept-draft`, send `begin-development`. This binds
the verified starting tip, tracked declaration and reviewed draft. On resume
use the existing stage and intent. In active Development or Integration call `testing-policy` by sending
`{"action":"testing-policy"}` before proceeding and on every handoff.
Null retains ordinary behavior. For an object verify repository, base,
base_commit, reviewed_digest and SHA-256 of source against source_digest.
Use the verified delivery source outside the candidate. Hold on mismatch.

Keep private requests, receipts, native reports and review references in
restricted delivery evidence outside the candidate and run log. Never send
secrets. Workers receive only their authorized inputs. The parent verifies
identities, isolation, qualifications and actual observations independently.
The session checks bindings and records attestations. It cannot authenticate
a person or prove a command ran. Never invent identities or approve on
behalf of an unavailable participant. These gates supplement ordinary Git,
TDD, characterization, amendment, composite and Validation checks.

## Before scenarios

Use action `testing-method` for each leaf, shared-PR fix and composite.
Include `op`, stable `leaf` (use the task block ID), `policy_digest` from
policy.digest, integer `generation` and `scope` on every call. Scope is the
lowercase SHA-256 of a retained deterministic manifest of accepted sources,
affected boundaries, dependencies, guarantees and existing checks. Share
identical inputs with separate participants, excluding authored risks, new
tests and other assessments. Recheck the manifest on resume.

1. Send `open` and include the returned `revision` thereafter. Use `read`
   for a completed plan. Preserve receipts for interrupted work.
2. Send `seal` separately for each `role` (author or reviewer) with verified
   distinct `actor`, `qualified: true`, `blind: true` and an `assessment`
   object containing defect, effect, recovery, assertion (or gap), reason
   and a distinct triggers array. Require the reviewer for calibration
   or any full trigger. Include reviewer fields `challenge` and `omissions`
   (distinct strings, possibly empty). Complete the independent challenge
   before writing tests, including for weakly testable work. Inspect the
   affected user or asset, plausible impact, recovery and existing protection.
3. Use exact triggers charging, access or calculation (also each with
   -input or -wiring), calculation-units, data-loss, corruption,
   confidentiality, irreversible, operational or unresolved. Use an empty
   list for a reversible adjacent change with no material risk. With two
   participants send `reveal` only after both seals. Send `select` with
   `resolution` explaining disputed consequences. Only an independently
   resolved unresolved trigger can be cleared by `resolved_material_risk: true`.
   Retain every other trigger from either assessment. Record returned
   method, version, scope and reason before scenarios.
4. Send `plan` with `dispositions` mapping every omission to its resolution
   and `guarantees` keyed by stable name. Include origin, outcome, assertion,
   check, boundary and behavior (changed, preserved or n-a) per entry.
   Cover task invariants and combined effects. Full entries add consequence.
   Mark each critical one with `critical: true` (at least one for full).
   Critical calculations add `calculation` with value and source strings
   and `independent: true` from a separate derivation. Material operations
   add `operational` with workload, threshold and source strings. Return
   unknown thresholds to planning. Carry the returned digest into execution.

On exposure send `expose` with actor and replace that participant in a fresh
context. On authorized amendment send `amend` with old revision, new scope
and reason. Use the returned identity, replace missing seals and repeat
selection and downstream checks. Preserve prior RED and superseded evidence.
Repeat for affected dependents. A changed baseline, fixture, test or plan
requires renewed approval before continuation.

## Evidence and implementation

Use action `testing-evidence` with op, leaf and `decision_digest` (plan digest).
The parent prepares a permitted clean linked checkout in the same repository.
Use the recorded pre-change product plus only authorized frozen tests,
fixtures and collection stubs in a committed test snapshot. Preserve ordinary
RED commit rules. If the live checkout contains task artifacts, observe in
the isolated checkout and verify the actual implementation inputs match
before dispatch. Keep reports, caches and generated files outside it.

For executable observations supply absolute physical `root`, relative `cwd`,
`argv` (array starting with the absolute executable), `environment` (effective
string map), and disjoint root-relative `tests` and `fixtures` path arrays.
Account for all material configuration, dependencies and runner inputs.
Use identical inputs throughout. Hold if anything remains unaccounted for.

1. Send `designate` with the acting `implementer`, baseline commit SHA, inputs and `cases` mapping
   each testable guarantee to a map from exact `classname::name` (including
   parameters) to predicted assertion source such as `assert total == 12`.
   Supply `collection_stubs` by path with authorization if needed. Inspect
   preserved assertions and fixtures. Split new characterization into a
   preservation-only leaf or hold for amendment. For justified no-test work
   use empty cases and omit executable inputs.
2. Send `begin` with inputs and phase `red` for changed cases or `pinned`
   for preservation alone. Run that exact command through the authorized
   verification route. Send `finish` with the same inputs, returned
   invocation, complete true, integer exit_code and native XML string.
   Require every designated changed case to fail at its predicted assertion
   and preserved cases to pass. GREEN-only additions cannot establish RED.
3. For each completed observation send `review` with its returned digest,
   independent actor, qualified true, verdict accept and `reasons` keyed by
   every guarantee. Require actual inspection of frozen bytes, baseline,
   cases, native results and failure causes. Before any product change send
   `continue` with the frozen inputs and any replacement `implementer`. Require approval of this exact run.
4. Repeat begin, finish and review for phase `validation` on the implemented
   result. All cases must pass. For every critical guarantee repeat with
   `isolated: true` and `target` naming that guarantee, first phase `healthy`
   on the same validation tree, then `fault` on a disposable changed tree
   with fault description and affected case ID array. Require only the
   intended assertion failures. Never inject faults in a live environment.
5. For n-a send `manual` with root, justification and actual observation
   on the validation tree and review its digest. Require existing test-level
   justification. Never exempt a mandatory testable guarantee. Before
   Validation passes send `accept`. Retain the digest, tree and per-guarantee
   reviewer and observation references. Review the combined result separately.

Use complete pytest JUnit XML with one testsuite under testsuites, matching
tests, failures, errors and skipped counts, unique testcase names within
classname and no extra output nodes. Compare the last marked source line to the prediction. Accept plain
assertions, unittest assertions and pytest.raises text mismatches ending
in AssertionError, or an expected exception missing with DID NOT RAISE
and a Failed suffix. A literal matching assertion message and body also
qualify. Reject unexpected exceptions.

For Vitest use `report: vitest-junit` and tracked `lockfile` on every
executable request. Match unique classname::name cases across every
file suite. Compare the first frozen test location's trimmed expect or
assert statement with the prediction. Require matching counts throughout.
Install dependencies above the checkout. Record the lock blob outside
frozen inputs and require it unchanged for candidate reuse. Use a permitted
collection stub for dependencies absent from the baseline. Otherwise
freeze the manifest and lockfile as fixtures and preclude later changes. Exit 1 requires assertion failures, otherwise
require 0. No skipped, filtered required, ambiguous or unrelated failing cases.
Timeouts, partial capture, unsupported reports and overlays hold the gate.
Repeat begin and observe anew after an invalid finish. Never synthesize XML.

## Publication and recovery

Include `testing` in `accept-ready-stack` alongside task, readiness and pulls.
Supply an independent actor, qualified true, verdict accept, reason, task_review
and leaves keyed by every plan's leaf. Each row names block and evidence
(accept digest). Include prerequisites mapping guarantee names to extra block
ID arrays and reasons for deferrals. Cover each active block exactly once,
including shared fixes and composites. Review every task invariant. Freeze
against the ordered manifest. Require an obligation at each PR.

In Integration use action `testing-candidate` with op and verified target_tip.
After authorized evidence renewal send `renew` with the same inventory fields
at top level and updated evidence. Preserve the stack and all prior obligations
and deadlines. Never drop, replace or postpone a frozen guarantee.

- Send `status` before each retarget and merge. Inspect required, deferred,
  unresolved and rerun lists. Explain future obligations by prerequisites.
  Require them from the first complete prefix through the final one.
- For each applicable leaf and guarantee pass both names. Materialize the
  verified next-merge tree including target and predecessors in a permitted
  separate linked checkout. Verify actual bytes and index. Use the evidence
  inputs and `begin`, then run and `finish` as above with exit 0, or use
  `manual` for justified n-a. Send `review` with digest, independent actor,
  qualified true, verdict accept and reason. Record impact for prior guarantees
  as affected, uncertain or unaffected. Rerun affected, uncertain and flagged
  cases. Keep the checkout available through reconciliation.
- Only for independently eligible unaffected results use `reuse` with inputs,
  review fields, impact unaffected, eligible true and equivalent true. Verify
  full input equivalence. For an existing approval on the same candidate use
  `restore` with equivalent rematerialized inputs if the checkout was lost.
- Hold and name every unresolved guarantee. Require no deferrals at the final
  prefix. Continue ordinary ancestry, overlap, provider policy and expected
  head checks. Recompute on target movement and stop on conflicts. Read back
  every actual effect with `reconcile-publication` before further writes.
  On uncertainty or a different integrated tree report the actual effect,
  withhold success and follow delivery recovery. Never replay a pending merge.

## Standalone records

Use the verified source's `scripts/testing-advisory.py --root <repository>
--task <task-dir>` with Python 3.11 or later. Send one JSON object on standard
input. Require exit 0 and `ok: true`. Use `{"action":"status"}` to get the
record key, policy generation, digest and leaf positions. Supply the same
`testing-method` and `testing-evidence` requests as above. The status omits
private assessments. Keep reports in the protected Git common directory.

After declaration or guide drift, send `{"action":"renew"}` to archive
decisions and increment the generation. Without an enabled declaration,
creation and renewal accept `--calibration yes|no`. Renewal keeps the old
value by default. Neither operation touches the delivery lease. Use
`--root <repository> --policy` alone to resolve a hook without creating state.

For live edits, commit only relevant files in a separate detached worktree.
Preserve the original baseline, then commit tests and product separately.
Do not push those commits. Include `live_paths` in advisory acceptance,
listing every changed path including deletions. Compare contents and
executable bits. Remove only the worktree you created, without force.

To adopt, start an ordinary owned delivery and use `testing-method` with
`op: adopt` before sealing. Send the common fields without revision, plus
`advisory` with record, leaf and digest, and `confirmation` with a fresh
actor, qualified true, verdict accept and reason. Use an independent actor
with no role in the source leaf. Require identical scope and guide, matching
non-null canonical origin and Git common directory, sufficient assessments
and an identical recomputed selection. The confirmer reviews the new
evidence. No advisory result carries over.

## Review and repair

Use one fresh blind reviewer per challenged leaf, including a calibration
leaf, a triggered assessment or a replacement after exposure. Keep that
reviewer for RED and validation on this revision. Use a shared independent
reviewer for unchallenged leaves. Authors and implementers cannot review
their evidence. Assign inventory and candidate review outside every leaf
role, including retired revisions. Stop if a required role is unavailable.

Enabled delivery uses `--repair-policy bounded-local`. After a product
change following validation or a manual observation, send `testing-evidence`
with `op: reopen`, leaf, decision_digest, root, clean descendant head, reason
and optional replacement implementer. Repeat post-implementation observations
and reviews. Renew the candidate inventory in Integration. Before adding a
test, amend, reseal with a fresh reviewer as required and observe all cases
on the original baseline with authorized stubs. Keep the failed native
report and any hold privately. Leave each unresolved guarantee open.

## Comparative pilots

Run `python3 scripts/testing-pilot.py <config> --ledger <path> <operation>`.
Send one JSON object per invocation. Use `begin` with risk, arm and author,
`seal` with risk, arm and base64 tests, then `finish` with risk, arm, reviewer
and evidence. Use `recover` for missed guarantees under the matched protocol
and `report` with an empty object to replay. Keep the configuration byte
identical. Protect the private ledger. For a short panel add `panel: short`,
at least two distinct kebab-case tasks with empty trigger lists, and only
medium, low or minor faults. Comparable panels report per-arm totals.
