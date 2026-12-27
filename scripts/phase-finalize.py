#!/usr/bin/env python3
"""Evidence-backed finalization mechanics (Python 3.11+, standard library).

Public workflow: /finalization TARGET [--dry-run]. This internal CLI is its
required mechanics, not a Git policy bypass. It never mutates project Git state.
Project Git mutations are returned as argv arrays for explicit hook-governed execution.
Recovery verification initializes/writes only disposable isolated temporary Git storage.

CLI (one JSON object on stdout, exit 0 success / 1 blocked / 2 usage):
  phase-finalize.py inspect TARGET --root ROOT [--evidence JSON] [--relocation-evidence FILE] [--dry-run]
  pre-review TARGET --root ROOT [--evidence JSON]
  export-record COMPLETED_TASK --root ROOT --journal FILE --authorize   (record for an earlier task)
  inspect ARCHIVED_TASK --root ROOT --completed-phase-history [--dry-run]
  phase-finalize.py prepare|attempt|record|render|knowledge|archive|finish TARGET --root ROOT
      [--evidence JSON] --authorize --expected-revision absent|SHA256 [--dry-run]
No implicit project root/repository discovery, project Git initialization, checkout, fetch, PR/history merge,
push, branch deletion, reset, stash, clean, worktree removal or logging occurs.
Explicit safe checkout plans may include literal pull --ff-only on the recorded
existing origin/integration upstream. No PR or history merge is permitted.
The caller's ordinary workflow invocation authorizes --authorize only for this task.
Dry-run always performs inspection only: no project/Git/telemetry writes or locks.
pre-review checks canonical Validation, the declared knowledge inventory, ordered
delivery commits and live open PR identity/head before promotion. It returns no
finalization actions and does not prove integration.
Optional evidence.delivery_heads is a bounded array of {repository,branch,head_sha}.
Repository is the recorded name ('.' for a single root repository). An entry binds
one final metadata-only commit immediately after the recorded branch history when
that commit contains its own state. Keep it outside the delivered commits. Prepare
binds these entries to the journal; later input cannot revise them.
Read-only ls-remote obtains current remote refs; stale remote-tracking refs are not
merge/lease proof. Missing local objects block; no automatic fetch occurs.

JSON result schema v1: schema_version, command, status, failures[{check,reason}],
resolution{task_path,spec_path,original_task_path}, id, journal_path, revision (sha256
of actual journal bytes; 'absent' initially), plan_digest, repositories, actions,
outcomes{validation,integration,checkout,cleanup,recovery,knowledge,archival,audit,deployment,
spec_archival?}, complete, validation_evidence, action_receipts and trust_limitations.
Statuses: ready, recovery-required, prepared, recorded, rendered,
conflicts, archived, complete, blocked. A ready inspection
is not completion. record rechecks each actual ref/checkout postcondition; command
exit codes or caller success flags never establish cleanup. Surviving remote refs
remain incomplete. Local branch -d refusal MUST preserve that branch; never use -D.

After completion in a spec worktree, inspect and finish also answer while another branch that contains
the pinned integration tip is checked out, such as the branch of the closure. They read the complete
journal, write nothing and return no actions. Every other command still needs the home branch.

Relocation evidence applies to one pinned historical relocation. Its regular UTF-8 JSON
file (up to 1 MiB) contains exactly schema_version ("1"), journal_id, journal_sha256,
task_old, task_new, spec_old, spec_new and evidence_commit, all strings. The two journal
values are lowercase SHA-256 strings; paths are exact project-relative locations.
Inspect verifies the journal, immutable Git provenance, tracked current bytes and original
specification snapshot. It returns the same identity and verified paths for each of the
four selectors, with relocation: verified-read-only and no lifecycle action plan.

Completed phase history requires the exact archived earlier task directory. It verifies
the immutable first-phase evidence and the unchanged requirements at the current canonical
specification location. The only active successor variation is the tracked completion header
of the completed final phase. Archive variations require the final phase's completed journal
and the exact mechanical link transformation of its saved specification. The result carries
completed_phase_history: verified-read-only, complete: false, and no action plan. This mode
cannot be combined with other evidence or authorization inputs.
Mutating subcommands refuse those selectors and the relocation option before any writes.

Internal attempt input: evidence.command_attempt is exactly {attempt_id, operation_id,
checkpoint, repository, argv, exit_code, stdout, stderr, observed_at, provenance,
source_tips}. operation_id is an exact planned action id (argv/repository must match)
or validation/integration/recovery/verification/knowledge/audit/deployment/archival for
an externally executed check. source_tips equals the journal's integration bindings.
Checks may run at the physical project root or an exactly recorded repository path;
planned Git actions retain their exact repository/argv scope. Other paths are rejected.
Attempts are immutable; exact replay is a no-op and conflicting attempt ids block.
attempt requires an existing authorized bound journal, lock and expected revision,
but makes no Git/network observations and writes only the journal. Old hook receipts
remain stale until normal fresh reconciliation republishes them. It records applied
(exit zero), blocked or preserved, never verified. The operations mapping additionally
uses pending/prepared/verified; only read-back postconditions can verify Git actions.
Failed and recovered checks remain separate attempts; a later pass attestation retains
the original failure and states the actual coverage and recovery limitations.
The recorder may preserve a check before current semantic edits have been independently
accepted. It still verifies original task/spec/knowledge snapshots and exact index/scope
bindings; it grants no acceptance to those edited bytes. Normal record/archive/finish
continue to require exact accepted current knowledge digests.
Every new attested-kind check invalidates that kind's older pass; only an independently
valid attestation dated strictly after its latest command attempt can recover it.
Outputs up to 64 KiB remain strings. Larger stdout/stderr become exact UTF-8 immutable
references {path,sha256,bytes,encoding:'utf-8'} under journal-dir/outputs/<sha>.utf8.
Idempotent replay normalizes the same input strings to the same references. Every
reconciliation/audit/attempt checks artifact integrity; interrupted unreferenced artifacts
remain preserved. All journal writers refuse over 1 MiB before replacement, matching
the hook's reader bound; no truncation or widening of other journal readers occurs.

Optional evidence.knowledge_inventory is an array of {path,kind}, project-root-relative
existing Markdown current records, bounded to 128. kind is current-record (architecture,
current state/project_state, domain, runbook/environment/integrations or specs/README),
progress (memory/progress.md), adr-index (adr/index.md), guidance (README/CLAUDE/AGENTS.md),
roadmap (.ai/roadmap.md, .ai/memory/roadmap.md or docs/ROADMAP.md), or delivery-notes
(.ai/context/<scope>-delivery.md with one safe filename component),
under ROOT or a recorded repository. Prepare requires the existing clean tracked baseline
and preserves immutable original bytes in knowledge snapshots. After all checkout/refresh
postconditions pass, it binds clean Git index bytes, canonical entries and integration HEAD.
Normal reconciliation may refresh metadata or a descendant integration generation only after
fresh verification of that exact checkout and index entries identical to HEAD, with all
stages zero. Original baselines/history remain retained; staged/unmerged/unowned/rewound
generations block. No index or Git object writes occur. Offline attempt recording requires
the existing exact baseline until normal reconciliation. A knowledge attestation may
then supply file_changes:[{path,before_sha256,after_sha256}] with independent dated task,
state and source provenance. Only inventoried exact bytes become tracked-dirty exceptions;
staging, product/config/executable files, tasks/specs/history/ADR bodies and other paths
remain forbidden. Progress is append-only; ADR indexes retain titles/links/history and may
update current status cells or append pointers. Unresolved ADR semantic changes block and
require their own authority; this helper never rewrites historical decisions. Repeated
knowledge changes preserve prior deltas and cannot omit already bound changed paths.
All inventoried current files, including unchanged ignored/untracked records, must equal
their original or latest independently accepted digest; only exact journaled archive-link
relocation is allowed. A new changed binding needs strictly newer independent evidence.
Unsupported relevant knowledge layouts block closure rather than being silently skipped.
If a clean owner commit changes an inventoried record together with integration source,
internal knowledge first independently verifies that clean descendant source generation,
then validates the exact delta against its observed tips, all in one journal transaction.

Journal: ROOT/.ai/context/finalization/<stable-id>/journal.json, stable-id = sha256
(absolute physical root + NUL + original task path relative to root). The journal
stores original full SHA/ref/recovery commands, immutable original-state/spec/tree
hashes, complete manifests (empty directories included), byte-exact snapshots,
current paths, explicit action plan, independently attributed attestations, phase
outcomes, archive intent and per-action observations. flock serializes writers;
expected revisions are mandatory even on replay. Writes fsync files, atomically
replace, then fsync the directory. Archive uses a native no-replace rename with
same-device checks and no copy/delete fallback. Interrupted intents resolve old
paths and resume; unknown/missing destinations never prove success. Current
spec_path and the additive finalization phase marker are the only state edits.
Original snapshots never change. Markdown relocation journals exact destination edits for moved current task/spec files and explicit current indexes; historical state-archive/progress/snapshot bytes stay exact. Protected state links requiring relocation block archival explicitly rather than silently breaking. Sparse/duplicate phase numbering keeps the spec active with an ambiguity report. finish writes/verifies '- finalization: complete'
only after required postconditions; deployment remains unverified unless required
by '## Delivery Contract / deployment: required' and independently evidenced.

Recovery gating: first prepare returns recovery-required with recovery_actions[].
Each action has repository, pack_path/stdout_path, exact read-only pack-objects argv,
stdin containing only original maximal full tips, restore_command, restore_stdin,
and branch_recovery_commands. The caller writes stdout to the exact pack_path,
first validating all existing path components and creating only the exact missing recovery
parent under the stable journal. Use exclusive/no-clobber file creation; preserve any
existing pack and any failed command/redirection attempt before a corrected retry.
then reruns prepare with the returned revision. No deletion-authorizing receipt is
published until every self-contained pack is verified. No --all or unrelated ref
selection occurs. Verification runs Git init/index-pack/fsck ONLY in isolated /tmp
object storage (30-second subprocess bounds), without templates, global/system
config, alternate objects, replacements, lazy fetch or network. Project Git objects,
refs, index and worktree remain unchanged. Dry-run emits this plan without writes.
Journal recovery[] records repository, immutable pack_path/sha256, original tips,
closure_verified, verified_at, verification provenance, restore_command and explicit
restore_stdin path plus original branch recreation commands. Existing corrupt or
incomplete material is preserved and blocks authorization; it is never replaced by
chmod/removal/regeneration. Every published receipt additionally includes its exact
repository recovery record; hooks must check the journal-bound pack SHA before any
deletion. Explicit restore uses index-pack --stdin --strict < PACK followed by the
recorded branch command; original object existence alone is not durable recovery.

Hook receipt v1: <git-common-dir>/orchestrail-finalize/<stable-id>.json, with exact
fields schema_version=1, kind='task-finalization', id, task_path(original absolute),
project_root, repository(absolute), common_dir, journal_path, journal_revision,
plan_digest, authorization={invocation:'phase-finalize',task_path,cleanup:true},
integration={branch,ref,tip}, candidates (same canonical candidate objects as journal),
and recovery (the exact verified repository recovery record from the journal).
Each candidate has leaf, branch, local_ref, original_tip, expected_tip, base_commit,
original_commits, remote, remote_ref, expected_remote_tip, integration_method,
pr, pr_receipt and recovery_command. plan_digest = sha256(canonical JSON bytes
of {repositories,actions}); canonical bytes are sorted-key indent=2 JSON + newline.
Candidates additionally retain members[] with each original audit range and pr_receipts[] with every actual PR outcome, including closed/unmerged states.
The journal is authoritative for scope, not a free-standing receipt. Hooks MUST
independently validate journal hash and plan digest, exact candidate membership,
authorization, current full tips/integration/protection/worktrees, original ancestry
or matching authoritative reachable PR evidence, and explicit remote compare/delete.
Receipts never authorize any other mutation. Old-path resolution requires the exact
original identity; no branch/task names are guessed.

Stack-merge heads: a stacked delivery merged one pull request at a time leaves a lower
pull request head or remote branch advanced past its original tip. An advanced head H of
a candidate is a stack-merge head when every applicable condition holds, checked in order;
the first failure appends '; ' and its phrase to pr-head-mismatch or remote-tip-changed:
  1. pull request heads only, the receipt state is MERGED: 'pull request is not merged';
  2. H is a full SHA whose commit exists locally: 'head object is unavailable';
  3. first parents from H reach the original tip through two-parent commits only, at least
     one: 'head is not a merge-only first-parent descendant of the recorded tip';
  4. every chain merge brings in another candidate of the task in the same repository:
     'merge <full sha> brings in no other recorded branch';
  5. every commit outside the original and other recorded tips has exactly two parents:
     'unrecorded commit <full sha>' (first offender in rev-list --topo-order order);
  6. H is an ancestor of, or equal to, the integration tip: 'head is not reachable from integration'.
The rule is evaluated afresh on every assessment. Every candidate carries stack_merge_heads,
a list of {source:'remote'|'pull-request', reference, head_sha, chain_merges, brought_in}:
the remote entry first (expected_remote_tip is then the stack-merge tip, also after the remote
ref was deleted), then pull request entries in pr_receipts order. The field travels into the
journal and hook receipts under the plan digest; pre-review results do not carry it. The
remote deletion action leases expected_remote_tip, so it may name a stack-merge tip, while
expected_tip, recovery_command, recovery packs and local deletion stay on original tips.
The hook has one additional duty: for the planned remote deletion whose lease differs from
the original tip, it re-establishes conditions 2 to 6 itself from the bound journal's
candidates and local read-only Git (at most 4 + N reads for N chain merges) and never reads
stack_merge_heads as evidence; any failed read or condition keeps the existing ask/deny.

Worktree of a specification: when a ready workspace record names ROOT, the first prepare adds
checkout={branch,ref}, the home branch, to the repository in the journal. It pins the live base
tip, which must exist locally and be reachable from refs/remotes/origin/<base>. The journal
decides after that: a later base must descend from the pinned tip and changes nothing. The local
base branch is neither read nor changed. The plan switches to the home branch and merges the full
pinned tip with --ff-only. The receipt has schema_version=2 and the field checkout, and is stored
in orchestrail-finalize/<sha256 of the repository path>/. Every other run keeps version 1.

The first prepare also refuses a base on which a later step would stop, because no correction reaches
the pinned tip: knowledge-file-unusable names a file that is absent, unclear or that neither a recorded
change nor a permitted replacement fits. Other refusals have the code of the later step.

render works only there, after checkout and cleanup and before archive. It applies knowledge-deltas.json of
the task to the pinned contents of the inventoried files and writes them. Optional evidence
knowledge_delta_replacements[] holds reviewed replacements, stored in the journal as given. The
journal binds knowledge_rendering={files:[{path,before_sha256,after_sha256}],
conflicts:[{id,path,reason,detail}]} before the first file changes, so a repeated render completes
an interrupted one. The status is conflicts while one is left; knowledge, archive and finish then
stop with knowledge-delta-conflict. knowledge accepts exactly the rendered contents. render
--dry-run returns knowledge_previews[{path,sha256,text}] and knowledge_conflicts[] in the form of the
journal; a review names that sha256 as subject. knowledge_rendered_at is the time of the last changed
rendering; older knowledge and audit attestations do not count.

Evidence JSON v1: schema_version=1, provenance object, pull_requests[],
attestations[], optional delivery_records[]. Caller PR claims are not authoritative:
canonical pr: none means no PR. #N draft/#N ready resolve via this repository's exact configured GitHub origin; explicit GitHub URLs must match that identity. Production re-reads gh pr view N --repo OWNER/REPO, verifies returned URL identity, and preserves the original pr audit string unchanged.
SSH aliases use the GitHub CLI's exact ssh -G hostname translation followed by explicit
canonical-URL gh repo view metadata. Journal repository.hosting_identity and the PR receipt
bind successful origin-specific resolution to full remote_identity; the hook independently
matches that hashed journal binding without SSH, gh or network calls. No alias binding in
an older journal means no alias PR-only exception; no automatic migration exists.

Remote rebinding: repositories[].remote_identity is the original binding and never changes.
A changed origin refuses (remote-identity-changed) unless it equals that original or the
'to' of a recorded rebinding for the repository, or a fresh hosting rename is verified:
both sides have exactly one configured fetch URL and no push URL; expanded destinations
equal the configured URL on both sides or stay identical; both URLs parse as GitHub
owner/repository identities with the same transport prefix (scheme or form, user, host or
SSH alias) and suffix, differing only in owner/repository; a non-github.com host must be
an SSH alias that ssh -G translates to GitHub; GH_REPO/GH_HOST are refused; gh api
--hostname github.com repos/OLD and the same read of repos/NEW (pinned, never gh's
configured default host) both exit 0 with JSON objects carrying the same positive integer
id and full_name equal (case-insensitively) to NEW; a later rename must keep the id of the
first entry, which was read for the original name. Journal remote_rebindings[] is
append-only, outside the plan digest; each entry has exactly repository (a journal
repository path), from and to (full remote_identity objects), from_identity, to_identity,
repository_id, host_resolution ({kind:'literal-github'} or {kind:'ssh-alias', ssh_argv,
ssh_exit_code:0, resolved_hostname}), checks (exactly the two pinned reads, each
{argv,exit_code:0,response}, response keeping only {id,full_name,node_id}), verified_at
(dated) and provenance. Entries chain per repository: each 'from' equals the previous 'to'
(first: the original binding); a further change needs its own verified entry. Every
reconciliation revalidates recorded entries offline under all of these rules, including
identities derived from the URLs and ids equal to repository_id; any violation is
journal-invalid. PR evidence is re-read through the current origin; an explicit recorded
PR URL naming an earlier name in the verified chain resolves to the current name. Hook
receipts keep the original binding, so after a rebinding they match no current origin and
authorize no deletion.
Rewritten history requires exact original head/ref, intended integration base,
MERGED state, dated merge and reachable merge object. An ordinary closed PR or a
merge only into a stack feature does not qualify. Ancestry checks all original
commits, not just a missing ref. Offline controlled-fixture PR data is accepted only
under the explicit FINALIZATION_TEST_ROOT temporary fixture root, dated matching
provenance and git config orchestrail.fixture=true; never a production authority.

Attestations: {kind:'knowledge'|'audit'|'verification'|'deployment', task_path,
state_sha256 (original raw state hash or current raw hash), observed_at (dated ISO
with timezone), result:'pass', provenance (named independent source), source_tips:
{absolute repo: current integration full SHA}}. Verification additionally supplies
commands:[{argv:[...],exit_code:0,stdout,stderr}], coverage, and optional
reuse:{permitted:true,original_state_sha256,validated_tips:{repo: original task-branch SHA},
limitations}. The helper never runs arbitrary receipt commands: external attestation
trust is disclosed explicitly, not mislabeled as observed fresh test execution.
Verification coverage must cover the changed surface; a reused prior result needs
explicit prior-tip/state provenance and runtime/dependency limits. Same-invocation checks
retained after metadata-only movement keep their actual command timestamps/source coverage;
they need no prior-Validation reuse object. Completed reruns prefer persisted journal evidence;
do not resubmit stale raw-state-bound input as fresh. Knowledge/audit attestations attest
semantic reconciliation/review; they never rewrite history.
Deployment additionally needs revision (one of current source tips), environment,
and dated provenance. Caller checkpoint flags alone have no success semantics.
A required deployment without evidence blocks finish; unknown optional deployment
is reported as unverified and does not block. Missing optional tools/logging never
become successful measurements; no telemetry is emitted here.

Quick tasks retain their ordinary state without synthetic leaves. An optional
## Delivery section can hold original branch/base_branch/base_commit/commits/pr
(and repo in umbrellas). Equivalent explicit delivery_records input receipts may
supply those fields with task_path, observed_at and ownership provenance; they are
persisted in this journal only. Missing ownership evidence blocks, never guesses.
Full tasks require supporting normative contract PASS tables, issue decisions,
reviewed plan/leaf/fix/composite progress and final verification. Recorded prior
validation remains labeled prior evidence; finish additionally requires source-bound
verification with honest fresh/reuse provenance. Future undiscovered spec phases
keep the whole spec active even when all existing tasks have validated.
Canonical ## Final Verification contains verification-record (observed_at, provenance,
coverage, source_tips and successful commands with argv, exit_code, stdout and stderr).
Finalization still requires independent integration-bound verification with the exact
task/raw-state hash, integration source tips, date and coverage. Legacy dated narrative
with that external receipt, and legacy Execution Report final PASS markers, remain readable.

Test fault seams FINALIZATION_TEST_FAULT=before-journal-replace|after-journal-replace|
after-task-rename|after-spec-rename|after-pointer-update|after-moving-links|after-index-update
only terminate a process under FINALIZATION_TEST_ROOT in /tmp;
they cannot grant authorization or change evidence. Fixtures mutate disposable Git
repositories directly; the helper writes Git objects only inside isolated temporary recovery verification storage.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import re
import sys
from typing import Callable

sys.dont_write_bytecode = True
# Isolated mode (-I) leaves the script directory off sys.path; the sibling modules live there.
_SCRIPTS = str(Path(__file__).resolve().parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from delivery_knowledge import OPERATIONS, Rendering, parse_deltas, parse_replacements, preview, render, unresolvable
from finalization_attempts import observe_operations, record_attempt, receipt_is_newer
from finalization_archive import (LINK_FILES, PinnedTree, PlannedCheckout, Relocation, apply_moving_links, apply_pointer_plans, identity, integrity, move_no_replace, moving_link_plans,
                                  naming, pointer_plans, resolve, snapshot, spec_eligible)
from finalization_evidence import ancestor, assess, commit, evidence_file, git, pre_review, process, remote_refs
import finalization_record
from finalization_history import inspect_completed_phase
from finalization_recovery import check_verified, prepare_recovery, recovery_plan
from finalization_knowledge import (capture as capture_knowledge, capture_indexes, changes as knowledge_changes,
                                    index_observations, precedes_rendering, reconcile_indexes, record_rendering,
                                    require_rendered, validate_inventory)
from finalization_relocation import inspect_relocation, matches_alias
from finalization_support import (Refusal, atomic_write, dated, digest, encoded, expect_revision,
                                  edit_current_state, fault, field, independent, locked, manifest, normalized_state, now, read_json, require, safe_path, section, text)


def plan_digest(document: dict) -> str:
    return digest(encoded({'repositories': document['repositories'], 'actions': document['actions']}))


def publish(journal: dict, path: Path, root: Path) -> list[str]:
    if journal['outcomes'].get('recovery') != 'verified':
        return []
    require(check_verified(journal, root, path), 'recovery-required', 'Verified self-contained recovery material is required before deletion receipts')
    revision = digest(path.read_bytes())
    receipts: list[str] = []
    for repository in journal['repositories']:
        common = safe_path(Path(repository['common_dir']))
        directory = safe_path(common / 'orchestrail-finalize')
        directory.mkdir(exist_ok=True)
        checkout = repository.get('checkout')
        if checkout:
            # The hook reads this directory only for commands in this worktree.
            directory = safe_path(directory / digest(repository['path'].encode()))
            directory.mkdir(exist_ok=True)
        destination = safe_path(directory / (journal['id'] + '.json'))
        receipt = {'schema_version': 2 if checkout else 1, **({'checkout': checkout} if checkout else {}),
                   'kind': 'task-finalization', 'id': journal['id'],
                   'task_path': journal['task_original'], 'project_root': str(root),
                   'repository': repository['path'], 'common_dir': str(common), 'journal_path': str(path),
                   'journal_revision': revision, 'plan_digest': journal['plan_digest'],
                   'authorization': journal['authorization'], 'integration': repository['integration'],
                   'candidates': repository['candidates'],
                   'recovery': next(record for record in journal['recovery'] if record['repository'] == repository['path'])}
        atomic_write(destination, encoded(receipt), common)
        receipts.append(str(destination))
    return receipts


def store(journal: dict, path: Path, root: Path) -> list[str]:
    if journal['outcomes'].get('recovery') == 'verified':
        require(check_verified(journal, root, path), 'recovery-required', 'Verified recovery material is unavailable')
    journal['plan_digest'] = plan_digest(journal)
    data = encoded(journal)
    if not path.exists() or path.read_bytes() != data:
        atomic_write(path, data, root, journal=True)
    return publish(journal, path, root)


def postconditions(journal: dict) -> list[dict]:
    receipts: list[dict] = []
    advertised: dict[str, dict[str, str]] = {}
    for action in journal['actions']:
        repo = Path(action['repository'])
        kind = action['kind']
        if kind == 'local-delete':
            actual = commit(repo, 'refs/heads/' + action['branch'])
            satisfied = actual is None
        elif kind == 'remote-delete':
            if str(repo) not in advertised:
                advertised[str(repo)] = remote_refs(repo)[0]
            actual = advertised[str(repo)].get(action['remote_ref'])
            satisfied = actual is None
        elif kind == 'refresh':
            actual = commit(repo, 'refs/heads/' + action['branch'])
            satisfied = actual == action['expected_tip']
        elif kind == 'checkout':
            actual = git(repo, 'symbolic-ref', '--quiet', '--short', 'HEAD', codes=(0, 1))
            satisfied = actual == action['branch'] and commit(repo, 'HEAD') == action['expected_tip']
        else:
            raise Refusal('journal-invalid', 'Unknown planned action kind')
        receipts.append({'id': action['id'], 'kind': kind, 'repository': str(repo), 'satisfied': satisfied,
                         'actual': actual, 'observed_at': now(), 'provenance': 'fresh read-only Git postcondition'})
    return receipts


def update_postconditions(journal: dict) -> None:
    fresh = postconditions(journal)
    previous = journal.get('action_receipts', [])
    without_time = lambda rows: [{key: value for key, value in row.items() if key != 'observed_at'} for row in rows]
    if previous and without_time(previous) != without_time(fresh):
        journal.setdefault('action_history', []).append(previous)
    journal['action_receipts'] = previous if without_time(previous) == without_time(fresh) else fresh
    observe_operations(journal, journal['action_receipts'])
    journal['outcomes']['cleanup'] = 'complete' if all(row['satisfied'] for row in journal['action_receipts'] if row['kind'].endswith('delete')) else 'incomplete'
    journal['outcomes']['checkout'] = 'complete' if all(row['satisfied'] for row in journal['action_receipts'] if row['kind'] in {'checkout', 'refresh'}) else 'incomplete'
    capture_indexes(journal, git)


PREDATES = 'Composite verdict predates the retroactive binding and was not re-verified: '


def add_retroactive_limitation(result: dict) -> None:
    """State that a retroactively bound composite verdict was not re-verified."""
    rows = result.get('retroactive_bindings') or []
    if rows:
        line = PREDATES + ', '.join(str(row['composite']) for row in rows)
        limits = result.setdefault('trust_limitations', [])
        if line not in limits:
            limits.append(line)


def accept_attestations(journal: dict, evidence: dict, task: Path) -> None:
    expected = {repo['path']: repo['integration']['tip'] for repo in journal['repositories']}
    current_hash = digest((task / 'state.md').read_bytes())
    saved_hash = digest((Path(journal['snapshot_path']) / 'task/state.md').read_bytes())
    accepted: dict = dict(journal.get('attestations', {}))
    stale: list[str] = []
    for row in evidence.get('attestations', []):
        require(isinstance(row, dict), 'attestation-invalid', 'Attestation must be an object')
        kind = row.get('kind')
        if kind == 'retroactive-binding':
            continue  # an owner decision for the composite binding, authorized during assessment, never an attestation
        require(kind in {'knowledge', 'audit', 'verification', 'deployment'}, 'attestation-invalid', 'Unknown attestation kind')
        if dated(row.get('observed_at')) and not receipt_is_newer(journal, kind, row):
            stale.append(str(kind) + ' evidence predates a recorded command/check attempt; a newly dated pass is required')
            continue
        if precedes_rendering(journal, row):
            stale.append(str(kind) + ' evidence predates the rendered shared files; a newly dated review is required')
            continue
        if row.get('source_tips') != expected:
            stale.append(str(kind) + ' source binding is stale; new verification/reconciliation evidence required')
            continue
        require(row.get('task_path') in {journal['task_original'], str(task)} and row.get('state_sha256') in {current_hash, saved_hash}
                and dated(row.get('observed_at')) and row.get('result') == 'pass' and isinstance(row.get('provenance'), str)
                and len(row['provenance'].strip()) >= 8 and row.get('source_tips') == expected,
                'attestation-invalid', f'{kind} attestation lacks dated task/state/source provenance')
        if kind == 'verification':
            commands = row.get('commands')
            require(isinstance(commands, list) and commands and isinstance(row.get('coverage'), str) and row['coverage'].strip(),
                    'verification-unverified', 'Verification needs command/results and stated coverage')
            for command in commands:
                require(isinstance(command, dict) and isinstance(command.get('argv'), list) and command['argv']
                        and all(isinstance(word, str) for word in command['argv']) and type(command.get('exit_code')) is int
                        and command['exit_code'] == 0 and isinstance(command.get('stdout'), str) and isinstance(command.get('stderr'), str),
                        'verification-unverified', 'Verification command/result is incomplete or failed')
            reuse = row.get('reuse')
            if reuse is not None:
                original_tips = {repo['path']: repo['candidates'][-1]['original_tip'] for repo in journal['repositories']}
                require(isinstance(reuse, dict) and reuse.get('permitted') is True and reuse.get('original_state_sha256') == saved_hash
                        and reuse.get('validated_tips') == original_tips and isinstance(reuse.get('limitations'), str) and len(reuse['limitations']) >= 12,
                        'verification-unverified', 'Reused prior evidence lacks original tips/state or runtime/dependency limits')
        if kind == 'deployment':
            require(row.get('revision') in expected.values() and isinstance(row.get('environment'), str) and row['environment'].strip(),
                    'deployment-unverified', 'Deployment needs dated revision and environment evidence')
        accepted[kind] = row
    # Existing receipts do not silently attest newly advanced source tips.
    accepted = {kind: row for kind, row in accepted.items() if row.get('source_tips') == expected}
    journal['attestations'] = accepted
    for kind in ('knowledge', 'audit', 'deployment'):
        journal['outcomes'][kind] = 'attested' if kind in accepted else 'unverified'
    journal['outcomes']['verification'] = 'attested' if 'verification' in accepted else 'unverified'
    journal['trust_limitations'] = [
        'Validation was recorded earlier; the helper has not rerun product tests.',
        'Semantic knowledge/audit, verification commands and deployment are externally attested; the helper verifies bindings and postconditions, not execution of arbitrary receipt commands.',
        'No telemetry is emitted. Optional unavailable logging/tools are not measured successes.',
        *(['Adopted preexisting archive: snapshots cover observed adoption bytes; earlier raw state is unavailable.'] if journal.get('adoption') else []),
    ]
    journal['trust_limitations'].extend(stale)
    add_retroactive_limitation(journal)
    if any(journal['outcomes'].get(kind) != 'attested' for kind in ('knowledge', 'audit', 'verification')):
        journal['complete'] = False
    for kind, row in accepted.items():
        if row.get('reuse'):
            journal['trust_limitations'].append(kind + ' prior evidence reuse: ' + row['reuse']['limitations'])


def bind(journal: dict, current: dict) -> None:
    """Adopt a fresh assessment; verified rebindings are appended, never replaced."""
    journal.update({key: current[key] for key in ('repositories', 'actions', 'validation_evidence')})
    if current.get('remote_rebindings'):
        journal.setdefault('remote_rebindings', []).extend(current['remote_rebindings'])


def recorded_deltas(task: Path) -> tuple:
    """The changes of shared files that the steps of a task recorded."""
    path = task / 'knowledge-deltas.json'
    return parse_deltas(path.read_bytes()) if path.exists() else ()


def check_start(root: Path, task: Path, spec: Path, evidence: dict, current: dict) -> None:
    """Refuse a base on which a later step would stop for good, because the pinned tip stays.

    The contents come from that tip. The task and the specification must be equal there, so the
    archive planners read them on disk. Files that Git does not track stay in the worktree.
    """
    repository = current['repositories'][0]
    tree, here = PinnedTree(root, repository['integration']['tip']), PinnedTree(root, 'HEAD')
    planned = PlannedCheckout(tree, here)
    for path, check in ((task, 'protected-content-changed'), (spec, 'requirements-changed')):
        ours, theirs = ({(name, entry[2]) for name, entry in side.below(path).items()} for side in (here, tree))
        changed = sorted({name for name, _ in ours ^ theirs})
        require(not changed, check, 'The base has other versions than this checkout: ' + ', '.join(changed))

    inventory, deltas = evidence.get('knowledge_inventory', []), recorded_deltas(task)
    names = sorted({delta.path for delta in deltas})
    files = {name: content for name in names if (content := tree.read(name)) is not None}
    for name, content in files.items():
        try:
            content.decode()
        except UnicodeDecodeError as error:
            raise Refusal('knowledge-file-unusable', f'{name} is not UTF-8 on the base: {error}') from error
    conflicts = [f'{conflict.path} ({conflict.id}): {conflict.detail}' for conflict in unresolvable(files, deltas)]
    require(not conflicts, 'knowledge-file-unusable',
            'The base has files that a recorded change or a replacement of it cannot fit: ' + '; '.join(conflicts))
    missing = [name for name in names if name not in {row['path'] for row in inventory}]
    require(not missing, 'knowledge-change-invalid', 'knowledge_inventory lacks changed files: ' + ', '.join(missing))
    validate_inventory(root, inventory, [repository], tree.read)

    original_task, original_spec = original_paths(task, spec, evidence.get('adoption'))
    archived_task, archived_spec = root / '.ai/tasks/completed' / task.name, root / '.ai/specs/completed' / spec.name
    journal = {'task_original': str(original_task), 'spec_original': str(original_spec),
               'manifest': {'task_files': manifest(task)}, 'repositories': [repository]}
    moves, _ = spec_eligible(root, task, spec, journal, planned)
    for path, destination in ((task, archived_task), *(((spec, archived_spec),) if moves else ())):
        if path == destination:
            continue
        name = destination.relative_to(root).as_posix()
        existing = sorted(tree.below(destination))
        if not existing and planned.exists(destination):
            existing.append(name)
        elif not existing and destination.is_dir():
            # Tracked files can disappear on checkout while local and ignored siblings remain.
            local = git(root, 'ls-files', '--others', '--directory', '-z', '--', name)
            existing.extend(entry for entry in local.split('\0') if entry)
        require(not existing, 'archive-collision',
                'The archive destination is occupied: ' + ', '.join(existing))
    archived_spec = archived_spec if moves else original_spec
    moving_link_plans(root, journal, task, spec, archived_task, archived_spec, planned.exists)
    linking = [*(root / name for name in LINK_FILES), *(planned.states() if moves else ())]
    contents = {path.relative_to(root).as_posix(): planned.text(path).encode() for path in linking if planned.exists(path)}
    kept = {path.relative_to(root).as_posix() for path in (spec, *(task / name for name in manifest(task)))}
    paths = [path.relative_to(root).as_posix() for path in (original_task, archived_task, original_spec, archived_spec)]
    Relocation(*paths, frozenset({*tree.files, *kept})).relocate(contents)

    state = text(task / 'state.md')
    if moves:
        with naming(f'spec_path in {task / "state.md"}'):
            moved_pointer(root, state, journal, archived_spec)
    require_marker(edit_current_state(state, phase='complete').decode())
    requires_deployment(spec)
    record = finalization_record.build_record(task.name, 'finish', '', *finalization_record.rows_from_journal(current))
    stored = finalization_record.record_path(root, task.name)
    if planned.exists(stored):
        finalization_record.reconcile(stored, record, tree.read(stored.relative_to(root).as_posix()))


def original_paths(task: Path, spec: Path, adoption: object) -> tuple[Path, Path]:
    """The paths before the archive step, which an adoption names for a task that is already archived."""
    original_task = Path(adoption['original_task_path']) if isinstance(adoption, dict) and task.parent.name == 'completed' else task
    return original_task, Path(adoption['original_spec_path']) if original_task != task else spec


def assess_run(root: Path, task: Path, spec: Path, evidence: dict, journal: dict | None) -> dict:
    """Assess the run. In the worktree of a specification a start also checks the base that it would pin."""
    current = assess(root, task, spec, evidence, journal)
    if journal is None and 'checkout' in current['repositories'][0]:
        check_start(root, task, spec, evidence, current)
    return current


def knowledge_input(journal: dict, evidence: dict) -> tuple[dict[str, bytes], tuple, list, tuple]:
    """Return the original shared files, the deltas, and the replacements as given and as checked."""
    require('checkout' in journal['repositories'][0], 'checkout-invalid',
            'Only Finalization in the worktree of a specification renders shared files')
    files = {row['path']: Path(row['snapshot_path']).read_bytes()
             for row in journal.get('knowledge_files', []) if row['path'] in OPERATIONS}
    deltas = recorded_deltas(Path(journal['snapshot_path']) / 'task')
    given = evidence.get('knowledge_delta_replacements', journal.get('knowledge_delta_replacements', []))
    return files, deltas, given, parse_replacements(given, deltas)


def knowledge_previews(journal: dict, evidence: dict) -> dict:
    """The changed files as a reviewer of the replacements must see them, and the changes that they lack."""
    files, deltas, _, replacements = knowledge_input(journal, evidence)
    result = preview(files, deltas, replacements)
    paths = sorted({delta.path for delta in deltas} & set(result.files))
    return {'knowledge_previews': [{'path': path, 'sha256': digest(result.files[path]), 'text': result.files[path].decode()}
                                   for path in paths],
            'knowledge_conflicts': [vars(conflict) for conflict in result.conflicts]}


def render_knowledge(journal: dict, evidence: dict, path: Path, root: Path, task: Path, spec: Path) -> tuple[Rendering, list[str]]:
    """Write the shared files with the recorded changes that fit. Return the result and the hook receipts."""
    files, deltas, given, replacements = knowledge_input(journal, evidence)
    authors = {delta.source_step for delta in deltas}
    for item in replacements:
        require(independent(item.observed_at, item.provenance, authors),
                'knowledge-replacement-invalid',
                f'{item.id}: the review needs a past time and a reviewer who recorded none of the changes')
    # The hook allows no planned deletion once tracked files differ.
    require(journal['outcomes']['checkout'] == 'complete' and journal['outcomes']['cleanup'] == 'complete',
            'required-operation-incomplete', 'Finish the planned checkout and cleanup before rendering')
    require(not journal.get('archive_intent'), 'knowledge-change-invalid', 'The archive step already relocated links')
    # The index baseline exists now, so this also compares the files on disk.
    integrity(root, task, spec, journal)
    result = render(files, deltas, replacements)
    journal['knowledge_delta_replacements'] = given
    record_rendering(journal, [{'path': name, 'before_sha256': digest(files[name]), 'after_sha256': digest(content)}
                               for name, content in sorted(result.files.items())],
                     [vars(conflict) for conflict in result.conflicts])
    # The journal comes first: after an interruption it tells which contents belong to this step.
    receipts = store(journal, path, root)
    for name, content in result.files.items():
        if (root / name).read_bytes() != content:
            atomic_write(root / name, content, root)
    return result, receipts


def moved_pointer(root: Path, value: str, journal: dict, spec: Path) -> bytes:
    """The state of the task after the move of its specification to the given path."""
    pointer = field(value, 'spec_path', top=True)
    require(pointer in {Path(journal['spec_original']).relative_to(root).as_posix(), spec.relative_to(root).as_posix()},
            'protected-content-changed', 'Unexpected current spec pointer')
    return edit_current_state(value, spec=spec.relative_to(root).as_posix())


def archive(journal: dict, path: Path, root: Path, task: Path, spec: Path) -> tuple[Path, Path]:
    require(journal['outcomes']['cleanup'] == 'complete' and journal['outcomes']['checkout'] == 'complete'
            and journal['outcomes']['knowledge'] == 'attested' and journal['outcomes']['audit'] == 'attested',
            'required-operation-incomplete', 'Finish cleanup, knowledge reconciliation and independent audit before archival')
    task_destination = root / '.ai/tasks/completed' / Path(journal['task_original']).name
    spec_destination = root / '.ai/specs/completed' / Path(journal['spec_original']).name
    intent = journal.get('archive_intent')
    if not intent:
        eligible, reason = spec_eligible(root, task, spec, journal)
        safe_path(task_destination, root)
        safe_path(spec_destination, root)
        require(task == task_destination or not task_destination.exists(), 'archive-collision', 'Task archive destination already exists')
        require(spec == spec_destination or not eligible or not spec_destination.exists(), 'archive-collision', 'Spec archive destination already exists')
        # Destination directories are created only after all collision checks.
        task_destination.parent.mkdir(parents=True, exist_ok=True)
        if eligible:
            spec_destination.parent.mkdir(parents=True, exist_ok=True)
        pointers = pointer_plans(root, journal, task_destination, spec_destination, eligible)
        moving_links = moving_link_plans(root, journal, task, spec, task_destination, spec_destination if eligible else spec)
        intent = {'task_destination': str(task_destination), 'spec_destination': str(spec_destination),
                  'move_spec': eligible, 'spec_status': reason, 'current_links': pointers, 'moving_links': moving_links}
        journal['archive_intent'] = intent
        store(journal, path, root)
    else:
        require(intent['task_destination'] == str(task_destination) and intent['spec_destination'] == str(spec_destination), 'journal-invalid', 'Archive intent escapes canonical destinations')
    if task != task_destination:
        move_no_replace(task, task_destination, root)
        task = task_destination
        fault('after-task-rename', root)
    journal['task_current'] = str(task)
    if intent['move_spec'] and spec != spec_destination:
        eligible_now, reason_now = spec_eligible(root, task, spec, journal)
        if not eligible_now:
            # The task rename is durable progress; only downgrade the now-unsafe spec move.
            intent['move_spec'] = False
            intent['spec_status'] = reason_now
            intent['current_links'] = pointer_plans(root, journal, task_destination, spec_destination, False)
            intent['moving_links'] = moving_link_plans(root, journal, task, spec, task_destination, spec)
            store(journal, path, root)
    if intent['move_spec']:
        if spec != spec_destination:
            move_no_replace(spec, spec_destination, root)
            spec = spec_destination
            fault('after-spec-rename', root)
        # Only this current-location pointer changes; original raw state is recoverable.
        state_path = task / 'state.md'
        value = text(state_path)
        updated = moved_pointer(root, value, journal, spec)
        if updated != value.encode():
            atomic_write(state_path, updated, root)
        fault('after-pointer-update', root)
    apply_moving_links(root, journal, task, spec)
    fault('after-moving-links', root)
    apply_pointer_plans(root, intent['current_links'])
    fault('after-index-update', root)
    journal['spec_current'] = str(spec)
    journal['outcomes']['archival'] = 'complete'
    journal['outcomes']['spec_archival'] = intent['spec_status']
    integrity(root, task, spec, journal)
    return task, spec


def requires_deployment(spec: Path) -> bool:
    return field(section(text(spec), '## Delivery Contract'), 'deployment') == 'required'


def require_marker(state: str) -> None:
    require(re.search(r'^- finalization: complete$', section(state, '## Phases'), re.M), 'required-operation-incomplete', 'Finalization phase marker was not persisted')


def finish(journal: dict, root: Path, task: Path, spec: Path) -> None:
    required = {'validation': 'complete', 'integration': 'complete', 'checkout': 'complete', 'cleanup': 'complete',
                'knowledge': 'attested', 'archival': 'complete', 'audit': 'attested', 'verification': 'attested', 'recovery': 'verified'}
    require(all(journal['outcomes'].get(key) == value for key, value in required.items()),
            'required-operation-incomplete', 'Required finalization operations remain incomplete')
    if requires_deployment(spec):
        require(journal['outcomes']['deployment'] == 'attested', 'deployment-unverified', 'Required deployment has no dated revision/environment evidence')
    for plan in journal.get('archive_intent', {}).get('current_links', []):
        require(digest((root / plan['path']).read_bytes()) == plan['after_sha256'], 'current-link-changed', 'Current links no longer match archive receipt')
    integrity(root, task, spec, journal)
    record = finalization_record.build_record(task.name, 'finish', finalization_record.journal_revision(encoded(journal)),
                                              *finalization_record.rows_from_journal(journal))
    written = finalization_record.write_record(root, record)
    state_path = task / 'state.md'
    value = text(state_path)
    updated = edit_current_state(value, phase='complete')
    if updated != value.encode():
        atomic_write(state_path, updated, root)
    require_marker(text(state_path))
    integrity(root, task, spec, journal)
    journal['complete'] = True
    return written


def export_record(root: Path, task: Path, journal_file: Path) -> dict:
    """Write an exported record for a completed task from the rows of the named journal."""
    from finalization_evidence import unused_record_rows, validation

    require(task.parent == root / '.ai/tasks/completed' and task.is_dir() and (task / 'state.md').is_file(),
            'task-invalid', 'Export needs a completed task directory under the project root')
    journal_file = Path(journal_file)
    if not journal_file.is_absolute():
        journal_file = root / journal_file
    journal_file = safe_path(journal_file, root)
    require(journal_file.is_file(), 'journal-unreadable', f'Journal is not a readable file: {journal_file}')
    data = journal_file.read_bytes()
    try:
        journal = json.loads(data)
    except ValueError as error:
        raise Refusal('journal-unreadable', f'Journal is not valid JSON: {journal_file}: {error}') from error
    require(isinstance(journal, dict), 'journal-unreadable', f'Journal is not an object: {journal_file}')
    require(Path(str(journal.get('task_original', ''))).name == task.name, 'journal-foreign',
            f'Journal belongs to another task: {journal.get("task_original")}')
    require(journal.get('complete') is True, 'journal-incomplete', 'Journal is not complete')
    composite, retroactive = finalization_record.rows_from_journal(journal)
    require(composite or retroactive, 'journal-rows-missing',
            'Journal holds no composite or retroactive rows to export')
    record = finalization_record.build_record(task.name, 'exported', finalization_record.journal_revision(data),
                                              composite, retroactive)
    # The rows must satisfy the validator's row checks against the task's notes before anything is written.
    validation(text(task / 'state.md'), task, archive_audit=True, record=record)
    unused = unused_record_rows(text(task / 'state.md'), record)
    require(not unused, 'composite-incomplete', 'Journal rows not used by the task notes: ' + ', '.join(unused))
    written = finalization_record.write_record(root, record)
    relative = str(written.path.relative_to(root))
    return {'schema_version': 1, 'command': 'export-record', 'status': 'exported' if written.created else 'unchanged',
            'failures': [], 'finalization_record': {'path': relative, 'sha256': written.sha256},
            'untracked_files': [relative] if written.created else []}


def response(command: str, status: str, root: Path, task: Path, spec: Path, path: Path,
             current: dict, journal: dict | None = None, receipts: list[str] | None = None) -> dict:
    original_task = Path(journal['task_original']) if journal else root / '.ai/tasks/todo' / task.name if task.parent.name == 'completed' else task
    result = {'schema_version': 1, 'command': command, 'status': status, 'failures': [],
              'resolution': {'task_path': str(task), 'spec_path': str(spec),
                             'original_task_path': str(original_task)},
              'id': journal['id'] if journal else identity(root, original_task), 'journal_path': str(path),
              'revision': digest(path.read_bytes()) if path.exists() else 'absent', 'complete': False}
    result.update(current)
    if journal:
        for key in ('repositories', 'actions', 'outcomes', 'manifest', 'snapshot_path', 'plan_digest', 'action_receipts',
                    'validation_evidence', 'trust_limitations', 'attestations', 'action_history', 'recovery', 'recovery_actions',
                    'operations', 'command_attempts', 'remote_rebindings', 'retroactive_bindings'):
            if key in journal:
                result[key] = journal[key]
        for key in ('knowledge_files', 'knowledge_indexes', 'knowledge_indexes_original', 'knowledge_index_history',
                    'knowledge_changes', 'knowledge_change_history', 'knowledge_rendering',
                    'knowledge_rendering_history', 'knowledge_rendered_at', 'knowledge_delta_replacements'):
            if key in journal:
                result[key] = journal[key]
        result['complete'] = journal.get('complete', False) if command == 'finish' else False
    else:
        result['plan_digest'] = plan_digest(current)
    result['retroactive_bindings'] = [{key: row[key] for key in ('composite', 'decision', 'subject_digest')}
                                      for row in result.get('retroactive_bindings') or []]
    add_retroactive_limitation(result)
    if 'recovery_actions' not in result:
        result['recovery_actions'] = recovery_plan(path, result['repositories'])
    result['outcomes'].setdefault('recovery', 'required')
    if receipts is not None:
        result['hook_receipts'] = receipts
    return result


def committed_progress_prepend(journal: dict, path: Path, before: bytes, after: bytes) -> bool:
    marker = b'\n## Log\n\n'
    preamble, separator, history = before.partition(marker)
    header = preamble + separator
    if not separator or not history or not after.startswith(header) or not after.endswith(history):
        return False
    inserted = after[len(header):-len(history)]
    if not re.fullmatch(rb'(?:- [^\n]+(?:\n {2,}[^\n]+)*\n\n)+', inserted):
        return False
    for repository in journal['repositories']:
        checkout = Path(repository['path'])
        if not path.is_relative_to(checkout):
            continue
        original = journal.get('knowledge_indexes_original', {}).get(str(checkout), {}).get('head')
        current = journal.get('knowledge_indexes', {}).get(str(checkout), {}).get('head')
        if not original or current == original or current != repository['integration']['tip']:
            return False
        name = path.relative_to(checkout).as_posix()
        observed = process(['git', 'cat-file', 'blob', f'{current}:{name}'], checkout, binary=True)
        return observed.returncode == 0 and observed.stdout == after
    return False


def reconcile_knowledge_input(command: str, dry_run: bool, root: Path, task: Path,
                              spec: Path, journal: dict, evidence: dict, observations: dict) -> None:
    if command != 'knowledge' or dry_run:
        return
    bound = {repo['path']: repo['integration']['tip'] for repo in journal['repositories']}
    advanced = any(isinstance(row, dict) and row.get('kind') == 'knowledge' and 'file_changes' in row
                   and row.get('source_tips') != bound for row in evidence.get('attestations', []))
    if advanced:
        # A clean owner commit can change an inventoried record and its source together.
        # Observe the actual integration generation before accepting any caller delta;
        # assess still uses only the old exact dirty-file allowances.
        integrity(root, task, spec, journal, indexes=False, current_knowledge=False)
        fresh = assess(root, task, spec, evidence, journal)
        reconcile_indexes(journal, observations, fresh['repositories'], git)
        bind(journal, fresh)
    knowledge_changes(journal, evidence, root, task,
                      lambda path, before, after: committed_progress_prepend(journal, path, before, after))


def left_home(root: Path, journal: dict) -> bool:
    """Tell whether a finished spec worktree is on another branch that contains the pinned tip."""
    repository = journal['repositories'][0]
    if not journal.get('complete') or 'checkout' not in repository:
        return False
    branch = git(root, 'symbolic-ref', '--quiet', '--short', 'HEAD', codes=(0, 1))
    return bool(branch) and branch != repository['checkout']['branch'] \
        and ancestor(root, repository['integration']['tip'], commit(root, 'HEAD') or '')


def recorded_answer(args: argparse.Namespace, root: Path, task: Path, spec: Path, path: Path, journal: dict) -> dict:
    """Answer from a complete journal after its closure left the home branch. This writes and plans nothing.

    The shared files are not compared, because a closure on a later base holds another rendering of them.
    """
    integrity(root, task, spec, journal, indexes=False, current_knowledge=False)
    status = 'ready'
    if args.command == 'finish' and not args.dry_run:
        require(args.authorize, 'authorization-required', 'An explicit invocation of /finalization for this task is required')
        expect_revision(path, args.expected_revision)
        status = 'complete'
    return {**response(args.command, status, root, task, spec, path, {}, journal), 'actions': []}


def execute(args: argparse.Namespace) -> dict:
    root = safe_path(Path(args.root))
    require(root.is_dir(), 'root-invalid', 'Explicit project root does not exist')
    if args.command == 'export-record':
        require(args.authorize, 'authorization-required', 'export-record requires --authorize from the owner')
        require(args.journal is not None, 'journal-required', 'export-record requires --journal')
        target = Path(args.target)
        return export_record(root, safe_path(target if target.is_absolute() else root / target, root), Path(args.journal))
    selected = Path(args.target)
    if args.completed_phase_history:
        require(args.command == 'inspect' and not args.authorize and args.expected_revision is None,
                'completed-phase-history-inspect-only', 'Completed phase history supplies no mutation authority')
        require(args.evidence is None and args.relocation_evidence is None,
                'completed-phase-history-invalid', 'Completed phase history cannot use other evidence inputs')
        return inspect_completed_phase(root, selected)
    if args.command != 'inspect':
        require(args.relocation_evidence is None and not matches_alias(root, selected),
                'relocation-inspect-only', 'Archived relocation selectors and evidence are only supported by inspect')
    elif args.relocation_evidence is not None:
        require(len(args.relocation_evidence) == 1, 'relocation-evidence-invalid', 'Provide exactly one relocation evidence file')
        return inspect_relocation(root, selected, Path(args.relocation_evidence[0]))
    evidence = evidence_file(Path(args.evidence) if args.evidence else None)
    selected_absolute = safe_path(selected if selected.is_absolute() else root / selected, root)
    adoption = evidence.get('adoption')
    if isinstance(adoption, dict) and str(selected_absolute) == adoption.get('original_task_path') and not selected_absolute.exists():
        selected = Path(adoption.get('task_path', ''))
        require(args.command == 'inspect' or not matches_alias(root, selected),
                'relocation-inspect-only', 'An adoption selector cannot enable mutation of an archived relocation')
    task, spec, path, prior = resolve(root, selected)
    if args.command == 'pre-review':
        require(not args.authorize and args.expected_revision is None and prior is None
                and task.parent == root / '.ai/tasks/todo',
                'pre-review-invalid', 'pre-review requires an active task and grants no finalization authorization')
        return pre_review(root, task, spec, evidence)
    if prior is None and task.parent == root / '.ai/tasks/completed':
        require(isinstance(adoption, dict) and adoption.get('task_path') == str(task)
                and adoption.get('original_task_path') == str(root / '.ai/tasks/todo' / task.name)
                and adoption.get('original_spec_path') == str(root / '.ai/specs' / spec.name)
                and dated(adoption.get('observed_at')) and isinstance(adoption.get('provenance'), str)
                and len(adoption['provenance']) >= 8 and adoption.get('task_files') == manifest(task)
                and adoption.get('spec_sha256') == digest(spec.read_bytes()),
                'adoption-evidence-missing', 'Preexisting archives need explicit dated original-path/manifest/provenance evidence')
    if args.command == 'attempt' and not args.dry_run:
        require(args.authorize, 'authorization-required', 'An explicit invocation of /finalization for this task is required')
        require(prior is not None, 'journal-missing', 'Run prepare before recording attempts')
        with locked(path.with_name('journal.lock'), root):
            expect_revision(path, args.expected_revision)
            task, spec, path, journal = resolve(root, selected)
            require(journal is not None, 'journal-missing', 'Authorized journal is unavailable')
            integrity(root, task, spec, journal, current_knowledge=False)
            record_attempt(journal, evidence.get('command_attempt'), path, root)
            data = encoded(journal)
            if path.read_bytes() != data:
                atomic_write(path, data, root, journal=True)
            return response(args.command, 'recorded', root, task, spec, path, {}, journal)
    if prior and args.command in {'inspect', 'finish'} and left_home(root, prior):
        return recorded_answer(args, root, task, spec, path, prior)
    if prior:
        observations = index_observations(prior, git)
        reconcile_knowledge_input(args.command, args.dry_run, root, task, spec, prior, evidence, observations)
        integrity(root, task, spec, prior, indexes=False)
        if prior['outcomes'].get('recovery') == 'verified':
            require(check_verified(prior, root, path), 'recovery-required', 'Recovery material is unavailable')
    current = assess_run(root, task, spec, evidence, prior)
    if prior:
        reconcile_indexes(prior, observations, current['repositories'], git)
    if args.command == 'inspect' or args.dry_run:
        observed = copy.deepcopy(prior) if prior else None
        if observed:
            bind(observed, current)
            update_postconditions(observed)
            accept_attestations(observed, evidence, task)
        result = response(args.command, 'ready', root, task, spec, path, current, observed)
        if args.command == 'render':
            require(observed is not None, 'journal-missing', 'Run prepare before rendering')
            result.update(knowledge_previews(observed, evidence))
        return result
    require(args.authorize, 'authorization-required', 'An explicit invocation of /finalization for this task is required')
    with locked(path.with_name('journal.lock'), root):
        expect_revision(path, args.expected_revision)
        # Re-resolve and re-read under the lock; stale snapshots cannot authorize writes.
        task, spec, path, prior = resolve(root, selected)
        if prior:
            observations = index_observations(prior, git)
            reconcile_knowledge_input(args.command, args.dry_run, root, task, spec, prior, evidence, observations)
            integrity(root, task, spec, prior, indexes=False)
        current = assess_run(root, task, spec, evidence, prior)
        if prior:
            reconcile_indexes(prior, observations, current['repositories'], git)
        if args.command == 'prepare':
            if prior:
                require(prior['authorization']['task_path'] == prior['task_original'], 'authorization-required', 'Journal scope authorization differs')
                journal = prior
                bind(journal, current)
            else:
                repository = current['repositories'][0]
                pinned = PinnedTree(root, repository['integration']['tip']).read if 'checkout' in repository else None
                snapshot_path = path.parent / 'snapshot'
                stored_manifest = snapshot(root, task, spec, snapshot_path)
                original_task, original_spec = original_paths(task, spec, adoption)
                journal = {'schema_version': 1, 'id': identity(root, original_task), 'project_root': str(root),
                           'task_original': str(original_task), 'task_current': str(task), 'spec_original': str(original_spec), 'spec_current': str(spec),
                           'snapshot_path': str(snapshot_path), 'manifest': stored_manifest,
                           'original_state_sha256': digest(normalized_state(text(task / 'state.md'))),
                           'authorization': {'invocation': 'phase-finalize', 'task_path': str(original_task), 'cleanup': True},
                           'created_at': now(), 'complete': False, **current}
                journal['knowledge_files'] = capture_knowledge(root, path.parent,
                    evidence.get('knowledge_inventory', []), journal['repositories'], pinned)
            if isinstance(adoption, dict) and task.parent.name == 'completed':
                journal['adoption'] = adoption
                journal['trust_limitations'] = ['Adopted preexisting archive: snapshots preserve bytes observed at adoption; pre-archive raw bytes and prior execution are not independently recoverable or verified.']
            update_postconditions(journal)
            recovered = prepare_recovery(journal, root, path)
            receipts = store(journal, path, root)
            return response(args.command, 'prepared' if recovered else 'recovery-required', root, task, spec, path, current, journal, receipts)
        require(prior is not None, 'journal-missing', 'Run prepare before recording or archiving')
        require(prior['outcomes'].get('recovery') == 'verified' and check_verified(prior, root, path), 'recovery-required', 'Create and verify the exact recovery pack plan before cleanup or archival')
        journal = prior
        bind(journal, current)
        update_postconditions(journal)
        if args.command == 'render':
            rendering, receipts = render_knowledge(journal, evidence, path, root, task, spec)
            return response(args.command, 'conflicts' if rendering.conflicts else 'rendered',
                            root, task, spec, path, current, journal, receipts)
        accept_attestations(journal, evidence, task)
        if args.command in {'knowledge', 'archive', 'finish'}:
            require_rendered(root, journal)
        if args.command == 'knowledge':
            require(journal['outcomes']['knowledge'] == 'attested' and journal['outcomes']['audit'] == 'attested',
                    'knowledge-unverified', 'Dated independent reconciliation and audit evidence are required')
        if args.command == 'archive':
            task, spec = archive(journal, path, root, task, spec)
        written = None
        if args.command == 'finish':
            written = finish(journal, root, task, spec)
        receipts = store(journal, path, root)
        status = 'complete' if args.command == 'finish' else 'archived' if args.command == 'archive' else 'recorded'
        result = response(args.command, status, root, task, spec, path, current, journal, receipts)
        if written is not None:
            relative = str(written.path.relative_to(root))
            result['finalization_record'] = {'path': relative, 'sha256': written.sha256}
            result['untracked_files'] = [relative]
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('inspect', 'pre-review', 'prepare', 'attempt', 'record', 'render', 'knowledge', 'archive', 'finish', 'export-record'))
    parser.add_argument('target')
    parser.add_argument('--root', required=True)
    parser.add_argument('--evidence')
    parser.add_argument('--relocation-evidence', action='append')
    parser.add_argument('--completed-phase-history', action='store_true')
    parser.add_argument('--authorize', action='store_true')
    parser.add_argument('--journal')
    parser.add_argument('--expected-revision')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        result = execute(args)
    except Refusal as error:
        result = {'schema_version': 1, 'command': args.command, 'status': 'blocked', 'complete': False,
                  'failures': [{'check': error.check, 'reason': error.reason}]}
    except (OSError, ValueError, TypeError, KeyError, IndexError) as error:
        result = {'schema_version': 1, 'command': args.command, 'status': 'blocked', 'complete': False,
                  'failures': [{'check': 'invalid-or-unavailable-state', 'reason': str(error)}]}
    sys.stdout.buffer.write(encoded(result))
    return 1 if result['status'] == 'blocked' else 0


if __name__ == '__main__':
    raise SystemExit(main())
