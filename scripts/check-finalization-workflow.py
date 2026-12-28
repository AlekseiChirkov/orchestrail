#!/usr/bin/env python3
"""Check finalization orchestration contracts and behavior in disposable fixtures.

Run: python3 scripts/check-finalization-workflow.py [test name or case ...].
No live GitHub calls, consumer installation, or source Git mutations occur.
"""
from __future__ import annotations

from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
# Fixture projects must live under a physical path: the helpers refuse a symbolic link in it, and the
# default temporary root of some hosts is one.
os.environ['TMPDIR'] = os.path.realpath(tempfile.gettempdir())
tempfile.tempdir = None

SOURCE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('workflow_fixture', SOURCE / 'scripts/check-phase-finalize.py')
assert spec is not None and spec.loader is not None
FIXTURE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FIXTURE)


def project_bytes(root: Path) -> dict[str, bytes]:
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob('*')
            if path.is_file() and not path.is_symlink()}


class WorkflowBehavior(FIXTURE.FinalizationChecks):
    def test_setup_seeds_roadmap_for_readiness(self) -> None:
        environment = self.environment() | {
            'ORCHESTRAIL_HOME': str(SOURCE),
            'XDG_CONFIG_HOME': str(self.root / '.ai/fixture-config'),
            'XDG_STATE_HOME': str(self.root / '.ai/fixture-state'),
            'XDG_DATA_HOME': str(self.root / '.ai/fixture-data'),
        }
        setup = subprocess.run(['bash', str(SOURCE / 'scripts/setup-new-project.sh')],
                               cwd=self.root, env=environment, input="\n", text=True, capture_output=True)
        self.assertEqual(0, setup.returncode, setup.stdout + setup.stderr)
        self.assertTrue((self.root / '.ai/roadmap.md').is_file())
        for guidance in ('AGENTS.md', 'CLAUDE.md', '.ai/README.md'):
            self.assertIn('.ai/roadmap.md', (self.root / guidance).read_text())
        self.check_roadmap_inventory('.ai/roadmap.md')

    def check_roadmap_inventory(self, relative: str) -> None:
        self.github_pr_fixture()
        self.hosted_delivery(self.tip)
        self.write_state(extra='  pr: https://github.com/fixture-org/product/pull/142\n')
        self.record_verification(self.tip)
        self.put_evidence(provenance={'kind': 'caller'}, knowledge_inventory=[{'path': relative, 'kind': 'roadmap'}])
        ready = self.call('pre-review')
        self.assertEqual('ready', ready['status'], ready)
        self.assertEqual([{'path': relative, 'kind': 'roadmap'}], ready['knowledge_inventory'])
        self.assertFalse((self.root / '.ai/context/finalization').exists())

    def test_existing_roadmap_inventory_keeps_exact_path_and_index_guards(self) -> None:
        roadmap = self.root / 'docs/ROADMAP.md'
        roadmap.parent.mkdir()
        roadmap.write_text('# Existing roadmap\n')
        self.check_roadmap_inventory('docs/ROADMAP.md')
        self.git(self.repo, 'add', 'docs/ROADMAP.md')
        self.blocked(self.call('pre-review'), 'knowledge-index-changed')
        self.git(self.repo, 'restore', '--staged', 'docs/ROADMAP.md')
        for relative in ('docs/alternate.md', '../ROADMAP.md', '.git/config'):
            with self.subTest(path=relative):
                self.put_evidence(knowledge_inventory=[{'path': relative, 'kind': 'roadmap'}])
                self.blocked(self.call('pre-review'), 'unsafe-path' if '..' in relative else 'knowledge-change-invalid')
        roadmap.rename(roadmap.with_name('alternate.md'))
        roadmap.symlink_to('alternate.md')
        self.put_evidence(knowledge_inventory=[{'path': 'docs/ROADMAP.md', 'kind': 'roadmap'}])
        self.blocked(self.call('pre-review'), 'unsafe-path')

    def hosted_delivery(self, head: str, merge: str | None = None) -> None:
        tools = self.root / '.ai/fixture-tools'
        row = {'url': 'https://github.com/fixture-org/product/pull/142',
               'state': 'MERGED' if merge else 'OPEN', 'baseRefName': 'main',
               'headRefName': 'feat/delivery', 'headRefOid': head,
               'mergeCommit': {'oid': merge} if merge else None,
               'mergedAt': datetime.now(timezone.utc).isoformat() if merge else None}
        (tools / 'gh').write_text('#!' + sys.executable + '\nprint(' + repr(json.dumps(row)) + ')\n')

    def record_verification(self, tip: str) -> None:
        argv = ['git', 'show', tip + ':product']
        result = subprocess.run(argv, cwd=self.repo, env=self.environment(), text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual('delivered\n', result.stdout)
        receipt = {'observed_at': datetime.now(timezone.utc).isoformat(), 'source_tips': {'.': tip},
                   'provenance': 'independent fixture product verification', 'coverage': 'Exact product contents.',
                   'commands': [{'argv': argv, 'exit_code': result.returncode, 'stdout': result.stdout,
                                 'stderr': result.stderr}]}
        path = self.task / 'state.md'
        state = path.read_text()
        state = state.replace('## Contract Check\n', '## Contract Check\ncontract-format: exact\n')
        state = state.replace('## Execution Report\nFinal verification: PASS — isolated product behavior checks after the final change.',
                              '## Final Verification\nverification-record: ' + json.dumps(receipt))
        path.write_text(state)

    def test_delivery_readiness_keeps_shared_fixes_and_metadata_through_finalization(self) -> None:
        self.github_pr_fixture()
        self.git(self.repo, 'config', 'orchestrail.fixture', 'false')
        self.git(self.repo, 'checkout', 'feat/delivery')
        self.git(self.repo, 'commit', '--allow-empty', '-m', 'test: preserve regression evidence')
        red = self.git(self.repo, 'rev-parse', 'HEAD')
        (self.repo / 'repair').write_text('repair\n')
        self.git(self.repo, 'add', 'repair')
        self.git(self.repo, 'commit', '-m', 'fix: repair delivery')
        repair = self.git(self.repo, 'rev-parse', 'HEAD')
        self.write_state(extra='  pr: https://github.com/fixture-org/product/pull/142\n')
        path = self.task / 'state.md'
        state = path.read_text().replace(
            '## Solution Design',
            'T-02 | Repair | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
            f'  branch: feat/delivery\n  base_branch: main\n  base_commit: {self.tip}\n'
            f'  commits: {red}, {repair}\n  pr: https://github.com/fixture-org/product/pull/142\n'
            '## Solution Design',
        ).replace('fixes-count: 0\nCreated: none', 'fixes-count: 1\nCreated: T-02')
        path.write_text(state)
        plan = self.task / 'plan.md'
        with plan.open('a') as stream:
            stream.write('| T-02 | Repair | T-01 | reviewed |\n')
        self.record_verification(repair)
        self.git(self.repo, 'add', '-f', str(path.relative_to(self.root)))
        self.git(self.repo, 'commit', '-m', 'docs: record validation evidence')
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'push', 'origin', 'feat/delivery')
        self.hosted_delivery(head)
        records = [{'repository': '.', 'branch': 'feat/delivery', 'head_sha': head}]
        self.put_evidence(provenance={'kind': 'caller'})
        stale = self.call('pre-review')
        self.blocked(stale, 'branch-tip-changed')
        self.assertIn('commits', stale['failures'][0]['reason'])
        self.put_evidence(provenance={'kind': 'caller'}, delivery_heads=records)
        self.hosted_delivery(repair)
        stale_host = self.call('pre-review')
        self.blocked(stale_host, 'pr-head-mismatch')
        self.assertIn('headRefOid', stale_host['failures'][0]['reason'])
        self.hosted_delivery(head)
        original = path.read_text()
        invalid = (
            (original.replace('pr: https://github.com/fixture-org/product/pull/142',
                              'pr: #142 draft — https://github.com/fixture-org/product/pull/142'),
             'pr-authority-unverified', 'pr:'),
            (original.replace('| Product delivery is integrated. | PASS: integration fixture verified. |', ''),
             'validation-evidence-missing', 'Acceptance Criteria'),
        )
        invalid += (
            (original.replace(f'{red}, {repair}', repair), 'original-ancestry-invalid', 'commits:'),
            (original.replace(f'"source_tips": {{".": "{repair}"}}', f'"source_tips": {{".": "{red}"}}'),
             'validation-evidence-missing', 'verification-record.source_tips'),
        )
        for changed, check, field in invalid:
            path.write_text(changed)
            rejected = self.call('pre-review')
            self.blocked(rejected, check)
            self.assertIn(field, rejected['failures'][0]['reason'])
        invalid_state, _, _ = invalid[1]
        path.write_text(invalid_state)
        result = subprocess.run(['bash', str(SOURCE / 'scripts/validate-task.sh'), str(self.task),
                                 '--phase', 'validation'], env=self.environment(), text=True, capture_output=True)
        self.assertEqual(1, result.returncode)
        self.assertIn('[FAIL] Validation evidence conforms to the finalization contract', result.stdout)
        self.assertIn('Acceptance Criteria', result.stdout)
        path.write_text(original)
        index = (self.repo / '.git/index').read_bytes()
        ready = self.call('pre-review')
        self.assertEqual('ready', ready['status'], ready)
        self.assertEqual([self.tip, red, repair, head], ready['repositories'][0]['candidates'][0]['original_commits'])
        self.assertEqual(index, (self.repo / '.git/index').read_bytes())
        self.assertEqual(original, path.read_text())
        self.assertFalse((self.root / '.ai/context/finalization').exists())
        self.blocked(self.call(), 'integration-unverified')
        self.git(self.repo, 'checkout', 'main')
        self.git(self.repo, 'merge', '--no-ff', 'feat/delivery', '-m', 'merge: integrate repaired delivery')
        merge = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'push', 'origin', 'main')
        self.hosted_delivery(head, merge)
        argv = ['git', 'show', merge + ':product']
        verified = subprocess.run(argv, cwd=self.repo, env=self.environment(), text=True, capture_output=True)
        self.assertEqual((0, 'delivered\n'), (verified.returncode, verified.stdout))
        receipt = {'kind': 'verification', 'observed_at': datetime.now(timezone.utc).isoformat(),
                   'task_path': str(self.task), 'state_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                   'source_tips': {str(self.repo): merge}, 'result': 'pass',
                   'provenance': 'independent fixture integration verification', 'coverage': 'Integrated product contents.',
                   'commands': [{'argv': argv, 'exit_code': verified.returncode, 'stdout': verified.stdout,
                                 'stderr': verified.stderr}]}
        self.put_evidence(provenance={'kind': 'caller'}, delivery_heads=records, attestations=[receipt])
        prior = self.prepare()
        self.assertEqual([self.tip, red, repair, head], prior['repositories'][0]['candidates'][0]['original_commits'])
        for action in prior['actions']:
            if action['kind'] == 'remote-delete':
                self.git(self.repo, *action['command'][3:])
        prior = self.clean_actions(prior)
        self.assertEqual('complete', prior['outcomes']['cleanup'])
        # Subsequent attestations may omit delivery_heads once prepare binds the record.
        prior = self.attested(prior)
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        saved = self.root / '.ai/tasks/completed' / self.task.name / 'state.md'
        self.assertIn(f'  commits: {red}, {repair}', saved.read_text())
        self.assertIn('verification-record:', saved.read_text())
        self.assertEqual('complete', self.checkpoint('finish', archived)['status'])

    def attempt(self, prior: dict, *, attempt_id: str = 'delete-first', exit_code: int = 128,
                checkpoint: str = 'blocked', **changes: object) -> dict:
        action = prior['actions'][0]
        row = {'attempt_id': attempt_id, 'operation_id': action['id'], 'checkpoint': checkpoint,
               'repository': action['repository'], 'argv': action['command'], 'exit_code': exit_code,
               'stdout': '', 'stderr': 'network unavailable' if exit_code else '',
               'observed_at': datetime.now(timezone.utc).isoformat(),
               'provenance': 'isolated explicit command execution',
               'source_tips': {repo['path']: repo['integration']['tip'] for repo in prior['repositories']}}
        row.update(changes)
        self.attempt_row = row
        self.put_evidence(command_attempt=row)
        return self.checkpoint('attempt', prior)

    def test_failed_attempt_is_persisted_when_git_observation_is_unavailable(self) -> None:
        prior = self.prepare()
        tools = self.root / '.ai/offline-tools'
        tools.mkdir()
        executable = tools / 'git'
        executable.write_text('#!/bin/sh\necho unavailable >&2\nexit 128\n')
        executable.chmod(0o755)
        self.fixture_path = str(tools) + os.pathsep + os.environ['PATH']
        recorded = self.attempt(prior)
        self.assertEqual('recorded', recorded['status'], recorded)
        journal = json.loads(Path(prior['journal_path']).read_bytes())
        self.assertEqual([self.attempt_row], journal['command_attempts'])
        self.assertEqual('blocked', journal['operations'][prior['actions'][0]['id']]['checkpoint'])
        self.assertFalse(journal['complete'])
        self.assertEqual('incomplete', journal['outcomes']['cleanup'])

    def test_attempt_replay_is_idempotent_and_conflicting_identity_is_rejected(self) -> None:
        prior = self.prepare()
        recorded = self.attempt(prior)
        self.assertEqual('recorded', recorded['status'], recorded)
        self.put_evidence(command_attempt=self.attempt_row)
        replay = self.checkpoint('attempt', recorded)
        self.assertEqual(recorded['revision'], replay['revision'])
        changed = dict(self.attempt_row, stderr='different execution')
        self.put_evidence(command_attempt=changed)
        self.blocked(self.checkpoint('attempt', replay), 'attempt-conflict')
        self.assertEqual(replay['revision'], hashlib.sha256(Path(replay['journal_path']).read_bytes()).hexdigest())

    def test_attempt_requires_cas_lock_authorization_and_exact_action_scope(self) -> None:
        prior = self.prepare()
        self.blocked(self.attempt(prior, argv=['git', 'branch', '-D', 'unrelated']), 'attempt-invalid')
        self.attempt(prior)
        self.blocked(self.checkpoint('attempt', prior), 'revision-conflict')
        current = json.loads(Path(prior['journal_path']).read_bytes())
        revision = hashlib.sha256(Path(prior['journal_path']).read_bytes()).hexdigest()
        self.blocked(self.call('attempt', args=('--expected-revision', revision)), 'authorization-required')
        with Path(prior['journal_path']).with_name('journal.lock').open('a') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.blocked(self.call('attempt', args=('--authorize', '--expected-revision', revision)), 'journal-locked')
        self.assertEqual(current, json.loads(Path(prior['journal_path']).read_bytes()))

    def test_successful_command_cannot_claim_verified_postcondition(self) -> None:
        prior = self.prepare()
        recorded = self.attempt(prior, exit_code=0, checkpoint='applied')
        self.assertEqual('recorded', recorded['status'], recorded)
        self.assertEqual('applied', recorded['operations'][prior['actions'][0]['id']]['checkpoint'])
        self.assertEqual('incomplete', recorded['outcomes']['cleanup'])
        self.assertFalse(recorded['complete'])
        self.blocked(self.attempt(recorded, attempt_id='claim', exit_code=0, checkpoint='verified'), 'attempt-invalid')
        observed = self.checkpoint('record', recorded)
        self.assertNotEqual('verified', observed['operations'][prior['actions'][0]['id']]['checkpoint'])

    def test_failed_then_recovered_execution_keeps_error_and_fresh_postcondition(self) -> None:
        prior = self.attempt(self.prepare())
        self.assertEqual('recorded', prior['status'], prior)
        self.git(self.repo, 'branch', '-d', 'feat/delivery')
        recovered = self.attempt(prior, attempt_id='delete-retry', exit_code=0, checkpoint='applied')
        observed = self.checkpoint('record', recovered)
        self.assertEqual('complete', observed['outcomes']['cleanup'])
        self.assertEqual('verified', observed['operations'][prior['actions'][0]['id']]['checkpoint'])
        self.assertEqual([128, 0], [row['exit_code'] for row in observed['command_attempts']])
        self.assertIn('network unavailable', observed['command_attempts'][0]['stderr'])

    def test_failed_verification_and_recovered_teardown_keep_exact_evidence(self) -> None:
        prior = self.prepare()
        argv = ['python3', '-m', 'unittest', 'product_behavior']
        failed = self.attempt(prior, attempt_id='verification-first', operation_id='verification',
                              argv=argv, stdout='product assertion passed\n',
                              stderr='teardown failed: fixture resource unavailable\n', exit_code=1)
        self.assertEqual('recorded', failed['status'], failed)
        original = dict(self.attempt_row)
        recovered = self.attempt(failed, attempt_id='verification-retry', operation_id='verification',
                                 argv=argv, stdout='product assertion and teardown passed\n',
                                 stderr='', exit_code=0, checkpoint='applied')
        self.assertEqual('recorded', recovered['status'], recovered)
        self.assertEqual('unverified', recovered['outcomes'].get('verification', 'unverified'))
        self.assertEqual('incomplete', recovered['outcomes']['cleanup'])
        self.assertFalse(recovered['complete'])
        observed = self.attested(self.clean_actions(recovered))
        self.assertEqual(original, observed['command_attempts'][0])
        self.assertEqual([1, 0], [row['exit_code'] for row in observed['command_attempts']])
        self.assertEqual('attested', observed['outcomes']['verification'])
        self.assertIn('fixture product', observed['attestations']['verification']['coverage'])
        self.assertIn('prior', ' '.join(observed['trust_limitations']))
        self.assertEqual('unverified', observed['outcomes']['deployment'])

    def test_new_failed_verification_invalidates_older_pass_until_fresh_attestation(self) -> None:
        prior = self.attested(self.clean_actions(self.prepare()))
        earlier = json.loads(self.evidence.read_bytes())['attestations']
        failed = self.attempt(prior, attempt_id='later-check', operation_id='verification',
                              argv=['python3', '-m', 'unittest', 'product_behavior'],
                              exit_code=1, stderr='later teardown failed\n')
        self.assertEqual('recorded', failed['status'], failed)
        self.assertEqual('unverified', failed['outcomes']['verification'])
        self.assertNotIn('verification', failed.get('attestations', {}))
        self.put_evidence(attestations=earlier)
        replayed = self.checkpoint('record', failed)
        self.assertFalse(replayed['complete'])
        self.assertNotEqual('attested', replayed.get('outcomes', {}).get('verification'))
        revision = hashlib.sha256(Path(prior['journal_path']).read_bytes()).hexdigest()
        current = dict(failed, revision=revision)
        fresh = self.attested(current)
        self.assertEqual('attested', fresh['outcomes']['verification'])
        self.assertEqual('later teardown failed\n', fresh['command_attempts'][-1]['stderr'])

    def knowledge_fixture(self, *, kind: str = 'current-record',
                          relative: str = '.ai/memory/architecture.md',
                          original: str = '# Architecture\n\nOriginal current record.\n') -> tuple[dict, Path, bytes]:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(original)
        self.git(self.repo, 'add', '-f', str(path))
        self.git(self.repo, 'commit', '-m', 'docs: record current knowledge')
        self.put_evidence(knowledge_inventory=[{'path': relative, 'kind': kind}])
        prior = self.attested(self.clean_actions(self.prepare()))
        return prior, path, original.encode()

    def knowledge_delta(self, prior: dict, path: Path, original: bytes, updated: bytes) -> dict:
        rows = json.loads(self.evidence.read_bytes())['attestations']
        path.write_bytes(updated)
        knowledge = next(row for row in rows if row['kind'] == 'knowledge')
        knowledge['observed_at'] = datetime.now(timezone.utc).isoformat()
        knowledge['file_changes'] = [{'path': path.relative_to(self.root).as_posix(),
                                     'before_sha256': hashlib.sha256(original).hexdigest(),
                                     'after_sha256': hashlib.sha256(updated).hexdigest()}]
        self.put_evidence(attestations=rows)
        return self.checkpoint('knowledge', prior)

    def test_tracked_current_knowledge_uses_bound_before_after_changes_without_staging(self) -> None:
        prior, path, original = self.knowledge_fixture()
        updated = b'# Architecture\n\nVerified delivered current record.\n'
        changed = self.knowledge_delta(prior, path, original, updated)
        self.assertEqual('recorded', changed['status'], changed)
        entry = next(row for row in changed['knowledge_files'] if row['path'] == '.ai/memory/architecture.md')
        self.assertEqual(original, Path(entry['snapshot_path']).read_bytes())
        self.assertEqual(hashlib.sha256(updated).hexdigest(), changed['knowledge_changes'][0]['after_sha256'])
        self.assertEqual('', self.git(self.repo, 'diff', '--cached', '--name-only'))
        archived = self.checkpoint('archive', changed)
        self.assertEqual('archived', archived['status'], archived)
        self.assertTrue(self.checkpoint('finish', archived)['complete'])
        self.assertEqual(updated, path.read_bytes())

    def test_scope_index_current_record_accepts_bound_delivery_status(self) -> None:
        prior, path, original = self.knowledge_fixture(relative='.ai/specs/00-remaining-scope-index.md')
        updated = b'# Scope index\n\nPosition sizing delivered; tracker remains pending.\n'
        changed = self.knowledge_delta(prior, path, original, updated)
        self.assertEqual('recorded', changed['status'], changed)
        self.assertEqual(original, Path(changed['knowledge_files'][0]['snapshot_path']).read_bytes())
        self.assertEqual('', self.git(self.repo, 'diff', '--cached', '--name-only'))

    def test_knowledge_inventory_rejects_product_protected_and_executable_paths(self) -> None:
        for relative, kind in (('product', 'current-record'), ('.ai/specs/delivery.md', 'current-record'),
                               ('.ai/tasks/todo/task-delivery/state.md', 'current-record'),
                               ('.ai/context/finalization/history.md', 'current-record'),
                               ('.ai/adr/accepted-decision.md', 'current-record'),
                               ('scripts/reconcile.py', 'current-record')):
            with self.subTest(path=relative):
                self.put_evidence(knowledge_inventory=[{'path': relative, 'kind': kind}])
                result = self.call('prepare', args=('--authorize', '--expected-revision', 'absent'))
                self.blocked(result, 'knowledge-change-invalid')

    def test_knowledge_change_cannot_accept_unrelated_or_staged_edits(self) -> None:
        prior, path, original = self.knowledge_fixture()
        updated = b'# Architecture\n\nVerified current record.\n'
        changed = self.knowledge_delta(prior, path, original, updated)
        self.assertEqual('recorded', changed['status'], changed)
        (self.repo / 'product').write_text('unrelated edit\n')
        self.blocked(self.checkpoint('record', changed), 'worktree-dirty')
        (self.repo / 'product').write_text('delivered\n')
        self.git(self.repo, 'add', '-f', str(path))
        self.blocked(self.checkpoint('record', changed), 'knowledge-index-changed')

    def test_knowledge_change_needs_exact_snapshot_and_independent_source_binding(self) -> None:
        prior, path, original = self.knowledge_fixture()
        updated = b'# Architecture\n\nVerified current record.\n'
        self.knowledge_delta(prior, path, original, updated)
        rows = json.loads(self.evidence.read_bytes())['attestations']
        knowledge = next(row for row in rows if row['kind'] == 'knowledge')
        knowledge['file_changes'][0]['before_sha256'] = '0' * 64
        self.put_evidence(attestations=rows)
        self.blocked(self.checkpoint('knowledge', prior), 'knowledge-change-invalid')
        knowledge['file_changes'][0]['before_sha256'] = hashlib.sha256(original).hexdigest()
        knowledge['source_tips'] = {str(self.repo): self.base}
        self.put_evidence(attestations=rows)
        rejected = self.checkpoint('knowledge', prior)
        self.assertEqual('blocked', rejected['status'], rejected)
        self.assertFalse(rejected['complete'])

    def test_progress_history_is_append_only_and_snapshot_is_immutable(self) -> None:
        prior, path, original = self.knowledge_fixture(kind='progress', relative='.ai/memory/progress.md',
                                                       original='# Progress\n\nHistorical delivery.\n')
        self.blocked(self.knowledge_delta(prior, path, original, b'# Progress\n\nRewritten history.\n'),
                     'knowledge-change-invalid')
        appended = original + b'\n2026-11-17: Verified task closure; deployment remains unknown.\n'
        changed = self.knowledge_delta(prior, path, original, appended)
        self.assertEqual('recorded', changed['status'], changed)
        entry = next(row for row in changed['knowledge_files'] if row['path'] == '.ai/memory/progress.md')
        Path(entry['snapshot_path']).write_bytes(b'changed original snapshot\n')
        self.blocked(self.checkpoint('record', changed), 'snapshot-conflict')

    def test_failed_attested_checks_invalidate_matching_older_evidence(self) -> None:
        for kind in ('knowledge', 'audit', 'deployment'):
            with self.subTest(kind=kind):
                if kind != 'knowledge':
                    self.doCleanups()
                    self.setUp()
                prior = self.attested(self.clean_actions(self.prepare()))
                rows = json.loads(self.evidence.read_bytes())['attestations']
                deployment = dict(next(row for row in rows if row['kind'] == 'knowledge'), kind='deployment',
                                  revision=prior['repositories'][0]['integration']['tip'], environment='isolated fixture')
                rows = [row for row in rows if row['kind'] != 'deployment'] + [deployment]
                self.put_evidence(attestations=rows)
                prior = self.checkpoint('record', prior)
                failed = self.attempt(prior, attempt_id='later-' + kind, operation_id=kind,
                                      argv=['fixture-check', kind], exit_code=1, stderr=kind + ' check failed\n')
                self.assertEqual('recorded', failed['status'], failed)
                self.assertEqual('unverified', failed['outcomes'][kind])
                self.assertNotIn(kind, failed.get('attestations', {}))
                self.put_evidence(attestations=rows)
                replayed = self.checkpoint('record', failed)
                self.assertNotEqual('attested', replayed.get('outcomes', {}).get(kind))
                actual = hashlib.sha256(Path(prior['journal_path']).read_bytes()).hexdigest()
                prior = self.attested(dict(failed, revision=actual))

    def final_verification_receipt(self) -> dict:
        source_tip = self.git(self.repo, 'rev-parse', 'main')
        output = self.git(self.repo, 'show', source_tip + ':product')
        return {'kind': 'verification', 'task_path': str(self.task),
                'state_sha256': hashlib.sha256((self.task / 'state.md').read_bytes()).hexdigest(),
                'observed_at': datetime.now(timezone.utc).isoformat(), 'result': 'pass',
                'provenance': 'independent executed final verification', 'source_tips': {str(self.repo): source_tip},
                'commands': [{'argv': ['git', 'show', source_tip + ':product'], 'exit_code': 0,
                              'stdout': output, 'stderr': ''}], 'coverage': 'Committed product after final repair.'}

    def canonical_final_verification(self) -> None:
        value = self.state_text.replace('## Execution Report\nFinal verification: PASS — isolated product behavior checks after the final change.\n',
                                        '## Final Verification\nIndependent dated product checks after the final repair; exact receipts supplied.\n')
        (self.task / 'state.md').write_text(value)

    def test_canonical_final_verification_accepts_exact_independent_receipt_without_hidden_phrase(self) -> None:
        self.canonical_final_verification()
        self.put_evidence(attestations=[self.final_verification_receipt()])
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertFalse(result['validation_evidence']['fresh_tests'])
        self.assertIn('receipt', result['validation_evidence']['source'])

    def test_canonical_final_verification_rejects_missing_failed_or_unbound_receipt(self) -> None:
        self.canonical_final_verification()
        receipt = self.final_verification_receipt()
        for change in ('missing', 'failed', 'state', 'source', 'undated', 'coverage'):
            with self.subTest(change=change):
                row = json.loads(json.dumps(receipt))
                if change == 'failed': row['commands'][0]['exit_code'] = 1
                if change == 'state': row['state_sha256'] = '0' * 64
                if change == 'source': row['source_tips'] = {str(self.repo): self.base}
                if change == 'undated': row['observed_at'] = ''
                if change == 'coverage': row['coverage'] = ''
                self.put_evidence(attestations=[] if change == 'missing' else [row])
                self.assertEqual('blocked', self.call()['status'])

    def test_large_cumulative_outputs_keep_exact_artifacts_and_readable_journal(self) -> None:
        prior = self.prepare()
        outputs = []
        for number in range(3):
            output = 'line: ' + ('évidence\n' * 160000) + str(number)
            outputs.append(output.encode())
            prior = self.attempt(prior, attempt_id='large-' + str(number), stdout=output,
                                 stderr='retained failure ' + str(number))
            self.assertEqual('recorded', prior['status'], prior)
        journal_path = Path(prior['journal_path'])
        self.assertLessEqual(journal_path.stat().st_size, 1024 * 1024)
        for row, original in zip(prior['command_attempts'], outputs):
            artifact = row['stdout']
            self.assertIsInstance(artifact, dict, 'Large output must use an immutable exact-byte artifact')
            self.assertEqual({'path', 'sha256', 'bytes', 'encoding'}, set(artifact))
            self.assertEqual('utf-8', artifact['encoding'])
            self.assertEqual(len(original), artifact['bytes'])
            self.assertEqual(hashlib.sha256(original).hexdigest(), artifact['sha256'])
            self.assertTrue(Path(artifact['path']).is_relative_to(journal_path.parent / 'outputs'))
            self.assertEqual(original, Path(artifact['path']).read_bytes())
        self.assertEqual('ready', self.call()['status'])
        replay = self.checkpoint('attempt', prior)
        self.assertEqual(prior['revision'], replay['revision'])
        artifact_path = Path(prior['command_attempts'][0]['stdout']['path'])
        artifact_path.write_bytes(b'changed output\n')
        self.blocked(self.checkpoint('record', prior), 'output-artifact-changed')

    def test_oversized_journal_refusal_preserves_previous_revision_for_all_writers(self) -> None:
        prior = self.prepare()
        path = Path(prior['journal_path'])
        original = path.read_bytes()
        result = self.attempt(prior, provenance='independent named source ' + 'x' * (1024 * 1024))
        self.blocked(result, 'journal-too-large')
        self.assertEqual(original, path.read_bytes())
        support_spec = importlib.util.spec_from_file_location('workflow_support_bound', SOURCE / 'scripts/finalization_support.py')
        assert support_spec is not None and support_spec.loader is not None
        support = importlib.util.module_from_spec(support_spec)
        support_spec.loader.exec_module(support)
        with self.assertRaises(support.Refusal) as refused:
            support.atomic_write(path, b'x' * (1024 * 1024 + 1), self.root, journal=True)
        self.assertEqual('journal-too-large', refused.exception.check)
        self.assertEqual(original, path.read_bytes())

    def test_checkpoint_vocabulary_and_new_journal_initial_operation_state(self) -> None:
        prior = self.prepare()
        self.assertIn('operations', prior)
        self.assertEqual({row['id'] for row in prior['actions']}, set(prior['operations']))
        for row in prior['operations'].values():
            self.assertIn(row['checkpoint'], {'pending', 'prepared', 'applied', 'verified', 'blocked', 'preserved'})
        self.blocked(self.attempt(prior, checkpoint='complete'), 'attempt-invalid')
        preserved = self.attempt(prior, checkpoint='preserved')
        self.assertEqual('recorded', preserved['status'], preserved)

    def alias_fixture(self, *, returned_identity: str = 'fixture-org/product',
                      resolved_host: str = 'github.com', merged: str | None = None) -> Path:
        self.github_pr_fixture()
        remote = self.root / '.ai/fixture-origin.git'
        self.git(self.repo, 'remote', 'set-url', 'origin', 'git@github-personal:fixture-org/product.git')
        self.git(self.repo, 'config', 'url.' + remote.as_uri() + '.insteadOf', 'git@github-personal:fixture-org/product.git')
        self.git(self.repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
        tools = self.root / '.ai/fixture-tools'
        log = self.root / '.ai/alias-calls.jsonl'
        row = {'url': 'https://github.com/' + returned_identity + '/pull/142', 'state': 'CLOSED',
               'baseRefName': 'main', 'headRefName': 'feat/delivery', 'headRefOid': self.tip,
               'mergeCommit': None, 'mergedAt': None}
        if merged is not None:
            row.update(state='MERGED', mergeCommit={'oid': merged}, mergedAt=datetime.now(timezone.utc).isoformat())
        executable = tools / 'gh'
        executable.write_text('#!' + sys.executable + '\nimport json, sys\nfrom pathlib import Path\n'
                              + 'with Path(' + repr(str(log)) + ').open("a") as handle: handle.write(json.dumps(sys.argv[1:]) + "\\n")\n'
                              + 'print(json.dumps(' + repr({'url': 'https://github.com/' + returned_identity,
                                                           'nameWithOwner': returned_identity}) + ') if sys.argv[1:3] == ["repo", "view"] else '
                              + repr(json.dumps(row)) + ')\n')
        executable.chmod(0o755)
        ssh = tools / 'ssh'
        ssh.write_text('#!' + sys.executable + '\nimport json, sys\nfrom pathlib import Path\n'
                       + 'with Path(' + repr(str(log)) + ').open("a") as handle: handle.write(json.dumps(["ssh", *sys.argv[1:]]) + "\\n")\n'
                       + 'print(' + repr('hostname ' + resolved_host) + ')\n')
        ssh.chmod(0o755)
        return log

    def alias_pr(self, audit: str, *, returned_identity: str = 'fixture-org/product') -> tuple[dict, Path]:
        log = self.alias_fixture(returned_identity=returned_identity)
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: ' + audit + '\n## Solution Design'))
        return self.call(), log

    def test_ssh_alias_resolves_numbered_and_url_pr_from_exact_origin(self) -> None:
        result, log = self.alias_pr('#142 ready')
        self.assertEqual('ready', result['status'], result)
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        resolve = next(row for row in calls if row[:2] == ['repo', 'view'])
        self.assertIn(['ssh', '-G', 'github-personal'], calls)
        self.assertIn('https://github.com/fixture-org/product', resolve)
        self.assertEqual('fixture-org/product', result['repositories'][0]['candidates'][0]['pr_receipt']['repository_identity'])
        self.assertEqual(['git@github-personal:fixture-org/product.git'], result['repositories'][0]['remote_identity']['configured_fetch_urls'])
        for audit in ('#142 draft', 'https://github.com/fixture-org/product/pull/142'):
            (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: ' + audit + '\n## Solution Design'))
            observed = self.call()
            self.assertEqual('ready', observed['status'], observed)
            self.assertEqual(audit, observed['repositories'][0]['candidates'][0]['pr'])

    def test_ssh_alias_preserves_legacy_status_and_url_pr_audit(self) -> None:
        audit = '#142 ready for review — https://github.com/fixture-org/product/pull/142'
        result, _ = self.alias_pr(audit)
        self.assertEqual('ready', result['status'], result)
        self.assertEqual(audit, result['repositories'][0]['candidates'][0]['pr'])

    def test_ssh_alias_rejects_legacy_pr_number_url_mismatch(self) -> None:
        audit = '#141 ready for review — https://github.com/fixture-org/product/pull/142'
        result, log = self.alias_pr(audit)
        self.blocked(result, 'pr-authority-unverified')
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        self.assertFalse(any(row[:2] == ['pr', 'view'] for row in calls))

    def test_ssh_alias_rejects_legacy_pr_repository_mismatch(self) -> None:
        audit = '#142 ready for review — https://github.com/unrelated-org/product/pull/142'
        result, log = self.alias_pr(audit)
        self.blocked(result, 'pr-repository-mismatch')
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        self.assertFalse(any(row[:2] == ['pr', 'view'] for row in calls))

    def test_legacy_pr_audit_rejects_arbitrary_trailing_text(self) -> None:
        audit = '#142 ready for review — https://github.com/fixture-org/product/pull/142 extra'
        result, _ = self.alias_pr(audit)
        self.blocked(result, 'pr-authority-unverified')

    def test_ssh_alias_mismatched_authority_never_selects_other_repository(self) -> None:
        result, _ = self.alias_pr('#142 ready', returned_identity='unrelated-org/product')
        self.blocked(result, 'pr-repository-mismatch')

    def test_ssh_alias_option_spelling_cannot_become_ssh_arguments(self) -> None:
        log = self.alias_fixture()
        self.git(self.repo, 'remote', 'set-url', 'origin', 'git@-F:fixture-org/product.git')
        self.git(self.repo, 'config', 'url.' + (self.root / '.ai/fixture-origin.git').as_uri() + '.insteadOf',
                 'git@-F:fixture-org/product.git')
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: #142 ready\n## Solution Design'))
        self.blocked(self.call(), 'pr-authority-unverified')
        self.assertFalse(log.exists(), 'Invalid SSH host must fail before invoking any resolver')

    def test_ssh_alias_without_github_translation_fails_closed(self) -> None:
        self.alias_fixture(resolved_host='other.invalid')
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: #142 ready\n## Solution Design'))
        self.blocked(self.call(), 'pr-authority-unverified')

    def test_ssh_alias_environment_repository_overrides_are_rejected(self) -> None:
        self.alias_fixture()
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: #142 ready\n## Solution Design'))
        original = self.environment
        for key, value in (('GH_REPO', 'other/project'), ('GH_HOST', 'other.invalid')):
            with self.subTest(key=key):
                self.environment = lambda: dict(original(), **{key: value})
                self.blocked(self.call(), 'pr-authority-unverified')
        self.environment = original

    def test_remote_identity_change_rejects_existing_journal_without_migration(self) -> None:
        prior = self.prepare()
        self.git(self.repo, 'remote', 'add', 'origin', 'git@github-personal:fixture-org/product.git')
        self.blocked(self.checkpoint('record', prior), 'remote-identity-changed')

    RENAMED = 'git@github-personal:fixture-org/renamed.git'
    SAME_REPOSITORY = {'id': 4242, 'full_name': 'fixture-org/renamed', 'node_id': 'R_fixture'}
    HOSTED_RESPONSE = dict(SAME_REPOSITORY, private=True, temp_clone_token='fixture-clone-token')
    PINNED = ['gh', 'api', '--hostname', 'github.com']

    def hosting(self, api: dict[str, list], unpinned: dict[str, list] | None = None) -> None:
        """Answer gh api repos/<name> reads pinned to github.com from api, unpinned reads (gh's
        configured default host) from unpinned; an absent name is an unreadable repository."""
        self.rename_table.write_text(json.dumps({'api': api, 'unpinned': unpinned or {}, 'pr': {
            'state': 'CLOSED', 'baseRefName': 'main', 'headRefName': 'feat/delivery',
            'headRefOid': self.tip, 'mergeCommit': None, 'mergedAt': None}}))

    def rename_fixture(self, *, pr: str | None = None) -> dict:
        """Prepare a journal behind an SSH alias origin whose hosting answers are table driven."""
        self.rename_tools(pr=pr)
        return self.prepare()

    def rename_tools(self, *, pr: str | None = None) -> None:
        if pr is not None:
            (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: ' + pr + '\n## Solution Design'))
        self.alias_fixture()
        self.rename_calls = self.root / '.ai/rename-calls.jsonl'
        self.rename_table = self.root / '.ai/rename-responses.json'
        self.hosting({'repos/fixture-org/product': [0, self.HOSTED_RESPONSE],
                      'repos/fixture-org/renamed': [0, self.HOSTED_RESPONSE]})
        script = '\n'.join((
            '#!' + sys.executable, 'import json, sys', 'from pathlib import Path',
            'argv = sys.argv[1:]',
            'with Path(' + repr(str(self.rename_calls)) + ').open("a") as handle: handle.write(json.dumps(argv) + "\\n")',
            'table = json.loads(Path(' + repr(str(self.rename_table)) + ').read_text())',
            'if argv[:1] == ["api"]:',
            '    answers = table["api"] if argv[1:3] == ["--hostname", "github.com"] else table["unpinned"]',
            '    code, body = answers.get(argv[-1], [1, {"message": "Not Found"}])',
            '    print(body if isinstance(body, str) else json.dumps(body))',
            '    raise SystemExit(code)',
            'if argv[:2] == ["repo", "view"]:',
            '    identity = argv[2].removeprefix("https://github.com/")',
            '    print(json.dumps({"url": "https://github.com/" + identity, "nameWithOwner": identity}))',
            '    raise SystemExit(0)',
            'if argv[:2] == ["pr", "view"]:',
            '    identity = argv[argv.index("--repo") + 1]',
            '    print(json.dumps(dict(table["pr"], url="https://github.com/" + identity + "/pull/" + argv[2])))',
            '    raise SystemExit(0)',
            'raise SystemExit(2)', ''))
        executable = self.root / '.ai/fixture-tools/gh'
        executable.write_text(script)
        executable.chmod(0o755)

    def rename_origin(self, configured: str) -> None:
        """The hosting rename keeps the same fixture storage behind the new configured name."""
        self.git(self.repo, 'remote', 'set-url', 'origin', configured)
        self.git(self.repo, 'config', '--add', 'url.' + (self.root / '.ai/fixture-origin.git').as_uri() + '.insteadOf', configured)

    def api_calls(self) -> list[list[str]]:
        if not self.rename_calls.exists():
            return []
        return [row for row in map(json.loads, self.rename_calls.read_text().splitlines()) if row[:1] == ['api']]

    def assert_rename_refused(self, prior: dict) -> None:
        original = Path(prior['journal_path']).read_bytes()
        self.blocked(self.checkpoint('record', prior), 'remote-identity-changed')
        self.assertEqual(original, Path(prior['journal_path']).read_bytes(), 'A refused rebinding must leave the journal byte-exact')

    def test_verified_hosting_rename_continues_and_is_recorded_append_only(self) -> None:
        prior = self.rename_fixture()
        original = prior['repositories'][0]['remote_identity']
        self.assertEqual(['git@github-personal:fixture-org/product.git'], original['configured_fetch_urls'])
        self.rename_origin(self.RENAMED)
        recorded = self.checkpoint('record', prior)
        self.assertEqual('recorded', recorded['status'], recorded)
        journal = json.loads(Path(prior['journal_path']).read_bytes())
        self.assertEqual(original, journal['repositories'][0]['remote_identity'], 'The original binding is never rewritten')
        self.assertEqual(prior['plan_digest'], journal['plan_digest'])
        rows = journal['remote_rebindings']
        self.assertEqual(1, len(rows), rows)
        row = rows[0]
        self.assertEqual(str(self.repo), row['repository'])
        self.assertEqual(original, row['from'])
        self.assertEqual({'name': 'origin', 'configured_fetch_urls': [self.RENAMED], 'configured_push_urls': [],
                          'effective_fetch_urls': [(self.root / '.ai/fixture-origin.git').as_uri()],
                          'effective_push_urls': [(self.root / '.ai/fixture-origin.git').as_uri()]}, row['to'])
        self.assertEqual(('fixture-org/product', 'fixture-org/renamed', 4242),
                         (row['from_identity'], row['to_identity'], row['repository_id']))
        self.assertEqual([[*self.PINNED, 'repos/fixture-org/product'], [*self.PINNED, 'repos/fixture-org/renamed']],
                         [check['argv'] for check in row['checks']])
        self.assertEqual([0, 0], [check['exit_code'] for check in row['checks']])
        self.assertEqual([self.SAME_REPOSITORY, self.SAME_REPOSITORY], [check['response'] for check in row['checks']],
                         'Only id, full_name and node_id are kept; tokens in the full response are never stored')
        self.assertIsNotNone(datetime.fromisoformat(row['verified_at']).tzinfo)
        self.assertIsInstance(row['provenance'], str)
        self.assertTrue(row['provenance'].strip())
        self.assertEqual(rows, recorded['remote_rebindings'])
        reads = len(self.api_calls())
        again = self.checkpoint('record', recorded)
        self.assertEqual('recorded', again['status'], again)
        self.assertEqual(rows, json.loads(Path(prior['journal_path']).read_bytes())['remote_rebindings'],
                         'A recorded rebinding is reused, never duplicated or rewritten')
        self.assertEqual(reads, len(self.api_calls()), 'An accepted recorded rebinding needs no new hosting read')

    def test_rename_with_different_repository_id_refuses(self) -> None:
        prior = self.rename_fixture()
        self.hosting({'repos/fixture-org/product': [0, self.SAME_REPOSITORY],
                      'repos/fixture-org/renamed': [0, dict(self.SAME_REPOSITORY, id=4343)]})
        self.rename_origin(self.RENAMED)
        self.assert_rename_refused(prior)

    def test_rename_to_another_host_or_form_refuses_before_hosting_reads(self) -> None:
        for configured in ('git@github-work:fixture-org/renamed.git', 'ssh://git@github-personal/fixture-org/renamed.git',
                           'https://github.com/fixture-org/renamed.git', 'git@gitlab.example:fixture-org/renamed.git'):
            with self.subTest(configured=configured):
                self.doCleanups()
                self.setUp()
                prior = self.rename_fixture()
                self.rename_origin(configured)
                self.assert_rename_refused(prior)
                self.assertEqual([], self.api_calls())

    def test_rename_with_failed_or_invalid_hosting_read_refuses(self) -> None:
        prior = self.rename_fixture()
        self.rename_origin(self.RENAMED)
        unredirected = dict(self.SAME_REPOSITORY, full_name='fixture-org/product')
        for name, api in (('old name unreadable', {'repos/fixture-org/renamed': [0, self.SAME_REPOSITORY]}),
                          ('new name unreadable', {'repos/fixture-org/product': [0, self.SAME_REPOSITORY]}),
                          ('failed exit with body', {'repos/fixture-org/product': [1, self.SAME_REPOSITORY],
                                                     'repos/fixture-org/renamed': [0, self.SAME_REPOSITORY]}),
                          ('invalid JSON', {'repos/fixture-org/product': [0, 'not json'],
                                            'repos/fixture-org/renamed': [0, self.SAME_REPOSITORY]}),
                          ('old name not redirected', {'repos/fixture-org/product': [0, unredirected],
                                                       'repos/fixture-org/renamed': [0, self.SAME_REPOSITORY]}),
                          ('non-integer id', {'repos/fixture-org/product': [0, dict(self.SAME_REPOSITORY, id='4242')],
                                              'repos/fixture-org/renamed': [0, dict(self.SAME_REPOSITORY, id='4242')]})):
            with self.subTest(case=name):
                self.hosting(api)
                self.assert_rename_refused(prior)

    def test_rename_with_added_pushurl_refuses(self) -> None:
        prior = self.rename_fixture()
        self.rename_origin(self.RENAMED)
        self.git(self.repo, 'config', 'remote.origin.pushurl', self.RENAMED)
        self.assert_rename_refused(prior)

    def test_rename_that_also_changes_the_expanded_destination_refuses(self) -> None:
        prior = self.rename_fixture()
        other = self.root / '.ai/other-origin.git'
        self.git(self.root, 'clone', '--bare', '--quiet', str(self.root / '.ai/fixture-origin.git'), str(other))
        self.git(self.repo, 'remote', 'set-url', 'origin', self.RENAMED)
        self.git(self.repo, 'config', 'url.' + other.as_uri() + '.insteadOf', self.RENAMED)
        self.assert_rename_refused(prior)

    def test_rename_proof_refuses_hosting_environment_overrides(self) -> None:
        prior = self.rename_fixture()
        self.rename_origin(self.RENAMED)
        original = self.environment
        for key, value in (('GH_REPO', 'fixture-org/renamed'), ('GH_HOST', 'github.com')):
            with self.subTest(key=key):
                self.environment = lambda: dict(original(), **{key: value})
                self.assert_rename_refused(prior)
        self.environment = original
        self.assertEqual([], self.api_calls())

    def test_rename_proof_is_pinned_to_github_com(self) -> None:
        prior = self.rename_fixture()
        self.hosting({'repos/fixture-org/product': [0, self.HOSTED_RESPONSE],
                      'repos/fixture-org/renamed': [0, dict(self.HOSTED_RESPONSE, id=7777)]},
                     unpinned={'repos/fixture-org/product': [0, self.HOSTED_RESPONSE],
                               'repos/fixture-org/renamed': [0, self.HOSTED_RESPONSE]})
        self.rename_origin(self.RENAMED)
        self.assert_rename_refused(prior)
        self.assertTrue(self.api_calls())
        self.assertTrue(all(row[:3] == self.PINNED[1:] for row in self.api_calls()), self.api_calls())

    def transport(self, configured: str, effective: str | None = None) -> dict:
        effective = effective or (self.root / '.ai/fixture-origin.git').as_uri()
        return {'name': 'origin', 'configured_fetch_urls': [configured], 'configured_push_urls': [],
                'effective_fetch_urls': [effective], 'effective_push_urls': [effective]}

    def recorded_rebinding(self, before: dict, after: dict, old: str, new: str, repository_id: int = 4242) -> dict:
        """A well-formed entry exactly as a verified rename records it."""
        response = dict(self.SAME_REPOSITORY, id=repository_id, full_name=new)
        return {'repository': str(self.repo), 'from': before, 'to': after, 'from_identity': old, 'to_identity': new,
                'repository_id': repository_id,
                'host_resolution': {'kind': 'ssh-alias', 'ssh_argv': ['ssh', '-G', 'github-personal'],
                                    'ssh_exit_code': 0, 'resolved_hostname': 'github.com'},
                'checks': [{'argv': [*self.PINNED, 'repos/' + name], 'exit_code': 0, 'response': dict(response)}
                           for name in (old, new)],
                'verified_at': datetime.now(timezone.utc).isoformat(),
                'provenance': 'fresh GitHub API reads in the isolated fixture'}

    def with_rebindings(self, prior: dict, rows: list[dict]) -> dict:
        path = Path(prior['journal_path'])
        journal = json.loads(path.read_bytes())
        journal['remote_rebindings'] = rows
        data = (json.dumps(journal, sort_keys=True, indent=2) + '\n').encode()
        path.write_bytes(data)
        return dict(prior, revision=hashlib.sha256(data).hexdigest())

    def other_storage(self, configured: str) -> str:
        """Point the configured origin at different physical storage."""
        other = self.root / '.ai/other-origin.git'
        self.git(self.root, 'clone', '--bare', '--quiet', str(self.root / '.ai/fixture-origin.git'), str(other))
        self.git(self.repo, 'remote', 'set-url', 'origin', configured)
        self.git(self.repo, 'config', '--add', 'url.' + other.as_uri() + '.insteadOf', configured)
        return other.as_uri()

    def test_recorded_rebinding_is_revalidated_offline(self) -> None:
        def unpinned(row: dict) -> None:
            for check in row['checks']:
                check['argv'] = ['gh', 'api', check['argv'][-1]]

        def elsewhere(row: dict) -> None:
            row['from_identity'] = 'fixture-org/elsewhere'
            row['checks'][0]['argv'][-1] = 'repos/fixture-org/elsewhere'

        tampers = {
            'valid': lambda row: None,
            'mismatched check ids': lambda row: row['checks'][1]['response'].update(id=4343),
            'repository id differs from checks': lambda row: row.update(repository_id=4343),
            'unpinned argv': unpinned,
            'failed check': lambda row: row['checks'][0].update(exit_code=1),
            'identity not derived from its URL': elsewhere,
            'recorded new identity alone differs from its URL': lambda row: row.update(to_identity='fixture-org/elsewhere'),
            'full_name is not the new name': lambda row: [check['response'].update(full_name='fixture-org/product') for check in row['checks']],
            'full response retained': lambda row: row['checks'][0]['response'].update(temp_clone_token='fixture-clone-token'),
            'another repository path': lambda row: row.update(repository=str(self.root / 'elsewhere')),
            'undated verification': lambda row: row.update(verified_at='recently'),
            'other host resolution': lambda row: row['host_resolution'].update(resolved_hostname='other.invalid'),
        }
        for name in [*tampers, 'forged entry for other storage', 'changed expanded destination']:
            with self.subTest(case=name):
                self.doCleanups()
                self.setUp()
                prior = self.rename_fixture()
                original = prior['repositories'][0]['remote_identity']
                self.hosting({})
                if name == 'forged entry for other storage':
                    evil = 'git@github-personal:evil-org/other.git'
                    row = {'repository': str(self.repo), 'from': original, 'to': self.transport(evil, self.other_storage(evil)),
                           'from_identity': 'x', 'to_identity': 'y', 'repository_id': 1, 'host_resolution': {},
                           'checks': [{}, {}], 'verified_at': datetime.now(timezone.utc).isoformat(), 'provenance': 'forged'}
                elif name == 'changed expanded destination':
                    row = self.recorded_rebinding(original, self.transport(self.RENAMED, self.other_storage(self.RENAMED)),
                                                  'fixture-org/product', 'fixture-org/renamed')
                else:
                    self.rename_origin(self.RENAMED)
                    row = self.recorded_rebinding(original, self.transport(self.RENAMED), 'fixture-org/product', 'fixture-org/renamed')
                    tampers[name](row)
                result = self.checkpoint('record', self.with_rebindings(prior, [row]))
                if name == 'valid':
                    self.assertEqual('recorded', result['status'], result)
                    self.assertEqual([row], result['remote_rebindings'])
                else:
                    self.blocked(result, 'journal-invalid')
                self.assertEqual([], self.api_calls(), 'Recorded entries are revalidated offline')

    def test_later_rebinding_keeps_the_original_repository_id(self) -> None:
        third = 'git@github-personal:fixture-org/third.git'
        for repository_id in (4242, 5555):
            with self.subTest(repository_id=repository_id):
                self.doCleanups()
                self.setUp()
                prior = self.rename_fixture()
                original = prior['repositories'][0]['remote_identity']
                first = self.recorded_rebinding(original, self.transport(self.RENAMED), 'fixture-org/product', 'fixture-org/renamed')
                prior = self.with_rebindings(prior, [first])
                answer = dict(self.HOSTED_RESPONSE, id=repository_id, full_name='fixture-org/third')
                api = {'repos/fixture-org/renamed': [0, answer], 'repos/fixture-org/third': [0, answer]}
                self.hosting(api, unpinned=api)
                self.rename_origin(self.RENAMED)
                self.rename_origin(third)
                if repository_id == 4242:
                    result = self.checkpoint('record', prior)
                    self.assertEqual('recorded', result['status'], result)
                    self.assertEqual(['fixture-org/renamed', 'fixture-org/third'],
                                     [row['to_identity'] for row in result['remote_rebindings']])
                else:
                    self.assert_rename_refused(prior)

    def test_recorded_later_rebinding_keeps_the_original_repository_id(self) -> None:
        third = 'git@github-personal:fixture-org/third.git'
        for name, (entry_id, check_id) in {'same id': (4242, 4242), 'new id throughout': (5555, 5555),
                                           'entry id differs from checks': (5555, 4242)}.items():
            with self.subTest(case=name):
                self.doCleanups()
                self.setUp()
                prior = self.rename_fixture()
                original = prior['repositories'][0]['remote_identity']
                self.hosting({})
                first = self.recorded_rebinding(original, self.transport(self.RENAMED), 'fixture-org/product', 'fixture-org/renamed')
                second = self.recorded_rebinding(self.transport(self.RENAMED), self.transport(third),
                                                 'fixture-org/renamed', 'fixture-org/third', check_id)
                second['repository_id'] = entry_id
                self.rename_origin(third)
                result = self.checkpoint('record', self.with_rebindings(prior, [first, second]))
                if name == 'same id':
                    self.assertEqual('recorded', result['status'], result)
                else:
                    self.blocked(result, 'journal-invalid')
                self.assertEqual([], self.api_calls())

    def test_second_rename_without_its_own_proof_refuses(self) -> None:
        prior = self.rename_fixture()
        self.rename_origin(self.RENAMED)
        recorded = self.checkpoint('record', prior)
        self.assertEqual('recorded', recorded['status'], recorded)
        self.rename_origin('git@github-personal:fixture-org/third.git')
        self.assert_rename_refused(recorded)
        self.assertEqual(1, len(json.loads(Path(prior['journal_path']).read_bytes())['remote_rebindings']))

    def test_pr_receipts_resolve_under_the_verified_new_name(self) -> None:
        for audit in ('#142 ready', 'https://github.com/fixture-org/product/pull/142'):
            with self.subTest(audit=audit):
                self.doCleanups()
                self.setUp()
                prior = self.rename_fixture(pr=audit)
                self.assertEqual('https://github.com/fixture-org/product/pull/142',
                                 prior['repositories'][0]['candidates'][0]['pr_receipt']['url'])
                self.rename_origin(self.RENAMED)
                recorded = self.checkpoint('record', prior)
                self.assertEqual('recorded', recorded['status'], recorded)
                repository = recorded['repositories'][0]
                candidate = repository['candidates'][0]
                self.assertEqual(audit, candidate['pr'], 'The original audit string is preserved')
                self.assertEqual('https://github.com/fixture-org/renamed/pull/142', candidate['pr_receipt']['url'])
                self.assertEqual('fixture-org/renamed', candidate['pr_receipt']['repository_identity'])
                self.assertEqual('fixture-org/renamed', repository['hosting_identity']['repository'])
                self.assertEqual(prior['repositories'][0]['remote_identity'], repository['remote_identity'])
                pr_reads = [row for row in map(json.loads, self.rename_calls.read_text().splitlines()) if row[:2] == ['pr', 'view']]
                self.assertEqual('fixture-org/renamed', pr_reads[-1][pr_reads[-1].index('--repo') + 1])

    def test_old_name_pr_url_without_verified_rebinding_is_another_repository(self) -> None:
        self.rename_tools(pr='https://github.com/fixture-org/product/pull/142')
        self.rename_origin(self.RENAMED)
        self.blocked(self.call(), 'pr-repository-mismatch')
        calls = [json.loads(line) for line in self.rename_calls.read_text().splitlines()]
        self.assertIn(['repo', 'view', 'https://github.com/fixture-org/renamed', '--json', 'url,nameWithOwner'], calls)
        self.assertFalse(any(row[:2] == ['pr', 'view'] for row in calls), 'The recorded URL must be refused before any PR read')

    def test_verified_rename_grants_no_hook_deletion_authority(self) -> None:
        prior = self.rename_fixture()
        home = self.root / '.ai/rename-hook-home'
        config = home / '.config'
        registry = config / 'orchestrail/projects'
        registry.parent.mkdir(parents=True)
        registry.write_text(str(self.repo) + '\n')
        import shlex

        def hook(kind: str) -> tuple[int, str, str]:
            action = next(row for row in prior['actions'] if row['kind'] == kind)
            event = {'session_id': 'isolated-rename', 'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',
                     'tool_input': {'command': shlex.join(action['command'])}, 'cwd': str(self.repo),
                     'permission_mode': 'default'}
            env = dict(self.environment(), HOME=str(home), XDG_CONFIG_HOME=str(config))
            result = subprocess.run([sys.executable, '-I', str(SOURCE / 'hooks/git_rails.py')],
                                    input=json.dumps(event), text=True, capture_output=True, env=env, timeout=10)
            return result.returncode, result.stdout, result.stderr

        self.assertEqual((0, '', ''), hook('local-delete'), 'Control: the bound receipt authorizes before any rename')
        self.rename_origin(self.RENAMED)
        recorded = self.checkpoint('record', prior)
        self.assertEqual('recorded', recorded['status'], recorded)
        self.assertTrue(recorded['hook_receipts'])
        for kind in ('local-delete', 'remote-delete'):
            with self.subTest(kind=kind):
                self.assertNotEqual((0, '', ''), hook(kind), 'A rebinding must not let a receipt authorize a deletion')

    def test_dry_run_has_no_output_writes_or_operation_receipts(self) -> None:
        prior = self.prepare()
        before = project_bytes(self.root)
        self.put_evidence(command_attempt={'invalid': True})
        before = project_bytes(self.root)
        result = self.checkpoint('attempt', prior, '--dry-run')
        self.assertEqual('ready', result['status'], result)
        self.assertEqual(before, project_bytes(self.root))

    def test_archive_interruptions_preserve_old_path_resolution_and_audit(self) -> None:
        for fault in ('before-journal-replace', 'after-journal-replace', 'after-task-rename',
                      'after-spec-rename', 'after-pointer-update', 'after-moving-links', 'after-index-update'):
            with self.subTest(fault=fault):
                if fault != 'before-journal-replace':
                    self.tearDown() if hasattr(self, 'tearDown') else None
                    self.doCleanups()
                    self.setUp()
                original = (self.task / 'state-archive.md').read_bytes()
                prior = self.attested(self.clean_actions(self.prepare()))
                result = self.checkpoint('archive', prior, fault=fault)
                self.assertEqual('interrupted', result['status'], fault)
                revision = hashlib.sha256(Path(prior['journal_path']).read_bytes()).hexdigest()
                resumed = self.call('archive', args=('--authorize', '--expected-revision', revision))
                self.assertEqual('archived', resumed['status'], resumed)
                self.assertEqual(original, (Path(resumed['resolution']['task_path']) / 'state-archive.md').read_bytes())
                finished = self.checkpoint('finish', resumed)
                self.assertTrue(finished['complete'], finished)

    def test_umbrella_untracked_state_remains_local_after_closure(self) -> None:
        self.test_recorded_multi_repository_set_checks_every_stack()
        client = self.root / 'client'
        (client / 'product').write_text('delivered\n')
        self.git(client, 'add', 'product')
        self.git(client, 'commit', '-m', 'chore: expose delivered product')
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        self.assertTrue(self.checkpoint('finish', archived)['complete'])
        self.assertFalse((self.root / '.git').exists())
        for repo in (self.root / 'service', client):
            self.assertEqual('', self.git(repo, 'ls-files', '.ai'))
        self.assertTrue((self.root / '.ai/context/finalization').is_dir())

    def test_all_repository_checkouts_precede_remote_then_local_cleanup(self) -> None:
        self.test_recorded_multi_repository_set_checks_every_stack()
        for name, branch in (('service', 'feat/delivery'), ('client', 'feat/client')):
            repo = self.root / name
            remote = self.root / '.ai' / (name + '-origin.git')
            self.git(repo, 'init', '--bare', str(remote))
            self.git(repo, 'remote', 'add', 'origin', str(remote))
            self.git(repo, 'push', 'origin', 'main', branch)
            self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
            self.git(repo, 'checkout', branch)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        actions = result['actions']
        self.assertEqual({'service', 'client'}, {repo['name'] for repo in result['repositories']})
        self.assertEqual(2, sum(row['kind'] == 'checkout' for row in actions))
        self.assertEqual(2, sum(row['kind'] == 'remote-delete' for row in actions))
        self.assertEqual(2, sum(row['kind'] == 'local-delete' for row in actions))
        order = {'checkout': 0, 'refresh': 0, 'remote-delete': 1, 'local-delete': 2}
        ranks = [order[row['kind']] for row in actions]
        self.assertEqual(sorted(ranks), ranks,
                         'Every integration checkout/refresh must precede any cleanup; remote deletion precedes local deletion')

    def test_pending_refresh_on_integration_checkout_is_incomplete(self) -> None:
        self.test_local_integration_behind_live_remote_gets_safe_refresh_plan()
        self.git(self.repo, 'checkout', 'main')
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertTrue(any(row['kind'] == 'refresh' for row in result['actions']))
        self.assertFalse(any(row['kind'] == 'checkout' for row in result['actions']))
        self.assertEqual('incomplete', result['outcomes']['checkout'],
                         'An integration branch still awaiting FF refresh is not a completed checkout')

    def test_legacy_empty_deferred_scope_archives_only_without_required_entries(self) -> None:
        declaration = '(none) — no issue or required subtask scope deferred; optional hardening proposals retained separately.'
        for index, (heading, body, expected) in enumerate((
                ('Deferred', declaration, 'complete'),
                ('Deferred', declaration + '\n- Required export remains deferred.', 'unfinished-scope'),
                ('Deferred', '(none) — required export deferred', 'unfinished-scope'),
                ('Outstanding Scope', declaration, 'unfinished-scope'))):
            with self.subTest(heading=heading, body=body):
                if index:
                    self.doCleanups()
                    self.setUp()
                (self.task / 'state.md').write_text(self.state_text + '\n## ' + heading + '\n' + body + '\n')
                prior = self.attested(self.clean_actions(self.prepare()))
                archived = self.checkpoint('archive', prior)
                self.assertEqual('archived', archived['status'], archived)
                self.assertEqual(expected, archived['outcomes']['spec_archival'])

    def test_scope_index_link_relocates_through_journaled_archive_plan(self) -> None:
        path = self.root / '.ai/specs/00-remaining-scope-index.md'
        path.write_text('[Delivered product](delivery.md)\n')
        self.put_evidence(knowledge_inventory=[{'path': '.ai/specs/00-remaining-scope-index.md', 'kind': 'current-record'}])
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        self.assertEqual('[Delivered product](completed/delivery.md)\n', path.read_text())
        self.assertTrue(self.checkpoint('finish', archived)['complete'])

    def test_link_inside_inline_code_is_text_and_never_relocated_or_refused(self) -> None:
        example = 'A rewrite example: `[/home/x](/home/x/y)` and ``[b](../../../../b.md)`` stay text.\n'
        (self.task / 'state.md').write_text(self.state_text + '\n' + example)
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        moved = self.root / '.ai/tasks/completed/task-delivery/state.md'
        self.assertIn(example, moved.read_text())

    def test_link_whose_text_holds_inline_code_is_still_relocated_and_checked(self) -> None:
        sys.path.insert(0, str(SOURCE / 'scripts'))
        from finalization_archive import relocated_document
        from finalization_support import Refusal
        task, done = self.root / '.ai/tasks/todo/t', self.root / '.ai/tasks/completed/t'
        spec, moved = self.root / '.ai/specs/s.md', self.root / '.ai/specs/completed/s.md'
        task.mkdir(parents=True)
        spec.write_text('spec\n')
        source = task / 'state.md'

        def relocate(value: str) -> str:
            return relocated_document(source, done / 'state.md', value, self.root, task, done, spec, moved)
        cases = (('[`s.md`](../../../specs/s.md)\n', '[`s.md`](../../../specs/completed/s.md)\n'),
                 ('[`r`]: ../../../specs/s.md\n', '[`r`]: ../../../specs/completed/s.md\n'),
                 ('\\`[s](../../../specs/s.md)\\`\n', '\\`[s](../../../specs/completed/s.md)\\`\n'))
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(expected, relocate(value))
        with self.subTest(value='code text, destination outside the project'):
            with self.assertRaises(Refusal):
                relocate('[`x`](/abs/outside)\n')
        prefix = 'Half-open [0, n) range; regex `[^]]` and '
        with self.subTest(value='stray bracket before code holding a closing bracket'):
            self.assertEqual(prefix + '[spec](../../../specs/completed/s.md)\n', relocate(prefix + '[spec](../../../specs/s.md)\n'))
        with self.subTest(value='stray bracket before code, destination outside the project'):
            with self.assertRaises(Refusal):
                relocate(prefix + '[x](/abs/outside)\n')

    def test_outstanding_scope_in_any_completed_phase_keeps_whole_spec_active(self) -> None:
        for heading in ('Deferred', 'Outstanding Scope'):
            with self.subTest(heading=heading):
                if heading != 'Deferred':
                    self.doCleanups()
                    self.setUp()
                self.spec.write_text('# Delivery\n\n## Phase 1\nFirst component.\n## Phase 2\nSecond component.\n')
                (self.task / 'state.md').write_text(self.state_text.replace('flow: full', 'active_phase: 2\nspec_phase_count: 2\nflow: full'))
                other = self.root / '.ai/tasks/completed/task-first-phase'
                other.mkdir(parents=True)
                (other / 'state.md').write_text('spec_path: .ai/specs/delivery.md\nactive_phase: 1\n'
                                                'flow: full\n## Phases\n- execution: complete\n- validation: complete\n'
                                                + '## ' + heading + '\n- Required report export remains outstanding.\n')
                prior = self.attested(self.clean_actions(self.prepare()))
                archived = self.checkpoint('archive', prior)
                self.assertEqual('archived', archived['status'], archived)
                self.assertTrue(self.spec.is_file(), 'Unfinished sibling phase scope keeps the whole spec active')
                self.assertEqual('unfinished-scope', archived['outcomes']['spec_archival'])
                self.assertTrue((other / 'state.md').is_file())

    def test_ssh_alias_merged_squash_receipt_authorizes_only_bound_hook_cleanup(self) -> None:
        self.git(self.repo, 'reset', '--hard', self.base)
        self.git(self.repo, 'cherry-pick', '--no-commit', 'feat/delivery')
        self.git(self.repo, 'commit', '-m', 'feat: integrate squashed delivery')
        merged = self.git(self.repo, 'rev-parse', 'HEAD')
        self.alias_fixture(merged=merged)
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: #142 ready\n## Solution Design'))
        prior = self.prepare()
        self.assertEqual('pr', prior['repositories'][0]['candidates'][0]['integration_method'])
        home = self.root / '.ai/hook-home'
        config = home / '.config'
        registry = config / 'orchestrail/projects'
        registry.parent.mkdir(parents=True)
        registry.write_text(str(self.repo) + '\n')
        import shlex
        action = next(row for row in prior['actions'] if row['kind'] == 'local-delete')
        event = {'session_id': 'isolated-squash-alias', 'hook_event_name': 'PreToolUse',
                 'tool_name': 'Bash', 'tool_input': {'command': shlex.join(action['command'])},
                 'cwd': str(self.repo), 'permission_mode': 'default'}
        env = dict(self.environment(), HOME=str(home), XDG_CONFIG_HOME=str(config))
        result = subprocess.run([sys.executable, '-I', str(SOURCE / 'hooks/git_rails.py')],
                                input=json.dumps(event), text=True, capture_output=True, env=env, timeout=10)
        self.assertEqual((0, '', ''), (result.returncode, result.stdout, result.stderr),
                         'A helper-verified origin-bound SSH alias merged receipt must pass the independent hook checks')

    def test_ssh_alias_hook_accepts_helper_verified_canonical_identity_casing(self) -> None:
        self.git(self.repo, 'reset', '--hard', self.base)
        self.git(self.repo, 'cherry-pick', '--no-commit', 'feat/delivery')
        self.git(self.repo, 'commit', '-m', 'feat: integrate squashed delivery')
        merged = self.git(self.repo, 'rev-parse', 'HEAD')
        self.alias_fixture(merged=merged)
        configured = 'git@github-personal:Fixture-Org/Product.git'
        self.git(self.repo, 'remote', 'set-url', 'origin', configured)
        self.git(self.repo, 'config', 'url.' + (self.root / '.ai/fixture-origin.git').as_uri() + '.insteadOf', configured)
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: #142 ready\n## Solution Design'))
        prior = self.prepare()
        repository = prior['repositories'][0]
        self.assertEqual('pr', repository['candidates'][0]['integration_method'])
        self.assertEqual([configured], repository['remote_identity']['configured_fetch_urls'])
        response = repository['hosting_identity']['resolution']['repository_response']
        self.assertEqual('fixture-org/product', response['nameWithOwner'])
        self.assertEqual('Fixture-Org/Product', repository['hosting_identity']['repository'])
        home = self.root / '.ai/casing-hook-home'
        config = home / '.config'
        registry = config / 'orchestrail/projects'
        registry.parent.mkdir(parents=True)
        registry.write_text(str(self.repo) + '\n')
        import shlex
        action = next(row for row in prior['actions'] if row['kind'] == 'local-delete')
        event = {'session_id': 'isolated-canonical-casing', 'hook_event_name': 'PreToolUse',
                 'tool_name': 'Bash', 'tool_input': {'command': shlex.join(action['command'])},
                 'cwd': str(self.repo), 'permission_mode': 'default'}
        env = dict(self.environment(), HOME=str(home), XDG_CONFIG_HOME=str(config))
        result = subprocess.run([sys.executable, '-I', str(SOURCE / 'hooks/git_rails.py')],
                                input=json.dumps(event), text=True, capture_output=True, env=env, timeout=10)
        self.assertEqual((0, '', ''), (result.returncode, result.stdout, result.stderr),
                         'The independent reader must accept the same authoritative GitHub identity casing as the helper')

    def test_completed_receipts_do_not_veto_unique_current_task_generation(self) -> None:
        for branch in ('feat/next', 'feat/delivery', 'feat/transport'):
            with self.subTest(branch=branch):
                if branch != 'feat/next':
                    self.doCleanups()
                    self.setUp()
                first = self.attested(self.clean_actions(self.prepare()))
                first = self.checkpoint('archive', first)
                first = self.checkpoint('finish', first)
                self.assertTrue(first['complete'])
                old_receipt = Path(first['hook_receipts'][0])
                old_bytes = old_receipt.read_bytes()
                self.base = self.git(self.repo, 'rev-parse', 'HEAD')
                self.git(self.repo, 'checkout', '-b', branch)
                self.git(self.repo, 'commit', '--allow-empty', '-m', 'feat: deliver next behavior')
                self.tip = self.git(self.repo, 'rev-parse', 'HEAD')
                self.git(self.repo, 'checkout', 'main')
                self.git(self.repo, 'merge', '--no-ff', branch, '-m', 'merge: integrate next behavior')
                self.task = self.root / '.ai/tasks/todo/task-next'
                self.task.mkdir(parents=True)
                self.spec = self.root / '.ai/specs/next.md'
                self.spec.write_text('# Next delivery\n\n## Requirements\n- Preserve product scope.\n')
                self.write_state()
                (self.task / 'state.md').write_text(self.state_text.replace('spec_path: .ai/specs/delivery.md', 'spec_path: .ai/specs/next.md').replace('branch: feat/delivery', 'branch: ' + branch))
                (self.task / 'plan.md').write_text('## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n| T-01 | Deliver | — | reviewed |\n')
                leaf = self.task / 'T-01-deliver'
                leaf.mkdir()
                (leaf / 'description.md').write_text('## Goal\nDeliver next behavior.\n')
                self.put_evidence()
                if branch == 'feat/transport':
                    remote = self.root / '.ai/new-origin.git'
                    self.git(self.repo, 'init', '--bare', str(remote))
                    self.git(self.repo, 'remote', 'add', 'origin', str(remote))
                    self.git(self.repo, 'push', 'origin', 'main', branch)
                    self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
                    self.git(self.repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
                current = self.prepare()
                home = self.root / '.ai/generation-home'
                config = home / '.config'
                registry = config / 'orchestrail/projects'
                registry.parent.mkdir(parents=True)
                registry.write_text(str(self.repo) + '\n')
                import shlex
                action = next(row for row in current['actions'] if row['kind'] == 'local-delete')
                event = {'session_id': 'isolated-task-generations', 'hook_event_name': 'PreToolUse',
                         'tool_name': 'Bash', 'tool_input': {'command': shlex.join(action['command'])},
                         'cwd': str(self.repo), 'permission_mode': 'default'}
                env = dict(self.environment(), HOME=str(home), XDG_CONFIG_HOME=str(config))
                result = subprocess.run([sys.executable, '-I', str(SOURCE / 'hooks/git_rails.py')],
                                        input=json.dumps(event), text=True, capture_output=True, env=env, timeout=10)
                self.assertEqual((0, '', ''), (result.returncode, result.stdout, result.stderr),
                                 'Valid older receipts are contextual nonmatches, including a reused branch name with a new full SHA')
                self.assertEqual(old_bytes, old_receipt.read_bytes())
                malformed = json.loads(old_bytes)
                malformed['journal_revision'] = '0' * 64
                old_receipt.write_text(json.dumps(malformed))
                denied = subprocess.run([sys.executable, '-I', str(SOURCE / 'hooks/git_rails.py')],
                                        input=json.dumps(event), text=True, capture_output=True, env=env, timeout=10)
                self.assertNotEqual((0, '', ''), (denied.returncode, denied.stdout, denied.stderr),
                                    'A malformed old binding must invalidate the scan rather than being skipped')
                old_receipt.write_bytes(old_bytes)

    def test_two_current_matching_task_receipts_remain_ambiguous(self) -> None:
        first = self.prepare()
        import shutil
        duplicate = self.task.parent / 'task-overlapping'
        shutil.copytree(self.task, duplicate)
        self.task = duplicate
        self.prepare()
        home = self.root / '.ai/ambiguous-home'
        config = home / '.config'
        registry = config / 'orchestrail/projects'
        registry.parent.mkdir(parents=True)
        registry.write_text(str(self.repo) + '\n')
        import shlex
        action = next(row for row in first['actions'] if row['kind'] == 'local-delete')
        event = {'session_id': 'isolated-ambiguous-generations', 'hook_event_name': 'PreToolUse',
                 'tool_name': 'Bash', 'tool_input': {'command': shlex.join(action['command'])},
                 'cwd': str(self.repo), 'permission_mode': 'default'}
        env = dict(self.environment(), HOME=str(home), XDG_CONFIG_HOME=str(config))
        result = subprocess.run([sys.executable, '-I', str(SOURCE / 'hooks/git_rails.py')],
                                input=json.dumps(event), text=True, capture_output=True, env=env, timeout=10)
        self.assertNotEqual((0, '', ''), (result.returncode, result.stdout, result.stderr),
                            'Two exact current task scopes cannot authorize a unique cleanup decision')

    def test_existing_tracked_roadmap_and_named_delivery_notes_reconcile_exactly(self) -> None:
        records = (('roadmap', '.ai/roadmap.md'), ('delivery-notes', '.ai/context/reporting-delivery.md'))
        for kind, relative in records:
            with self.subTest(path=relative):
                if kind != 'roadmap':
                    self.doCleanups()
                    self.setUp()
                original = '# Current delivery\n\nCurrent integration pending.\nFuture reporting remains planned.\n'
                prior, path, before = self.knowledge_fixture(kind=kind, relative=relative, original=original)
                after = original.replace('Current integration pending.', 'Current integration verified.').encode()
                changed = self.knowledge_delta(prior, path, before, after)
                self.assertEqual('recorded', changed['status'], changed)
                self.assertIn(b'Future reporting remains planned.', path.read_bytes())
                self.assertEqual('', self.git(self.repo, 'diff', '--cached', '--name-only'))
                self.assertEqual(before, Path(next(row for row in changed['knowledge_files'] if row['path'] == relative)['snapshot_path']).read_bytes())

    def test_roadmap_delivery_kinds_cannot_relabel_progress_or_protected_namespaces(self) -> None:
        records = (('roadmap', '.ai/memory/progress.md'), ('delivery-notes', '.ai/memory/progress.md'),
                   ('delivery-notes', '.ai/tasks/todo/task-delivery/report-delivery.md'),
                   ('delivery-notes', '.ai/specs/report-delivery.md'),
                   ('delivery-notes', '.ai/context/finalization/report-delivery.md'),
                   ('delivery-notes', '.ai/context/history/report-delivery.md'),
                   ('delivery-notes', 'config/report-delivery.md'))
        for kind, relative in records:
            with self.subTest(path=relative, kind=kind):
                self.put_evidence(knowledge_inventory=[{'path': relative, 'kind': kind}])
                result = self.call('prepare', args=('--authorize', '--expected-revision', 'absent'))
                self.blocked(result, 'knowledge-change-invalid')

    def test_umbrella_check_attempts_bind_root_without_broadening_git_action_scope(self) -> None:
        self.test_recorded_multi_repository_set_checks_every_stack()
        prior = self.prepare()
        recorded = self.attempt(prior, attempt_id='umbrella-audit', operation_id='audit',
                                repository=str(self.root), argv=['fixture-audit', 'current-indexes'],
                                exit_code=0, checkpoint='applied', stdout='current indexes inspected\n', stderr='')
        self.assertEqual('recorded', recorded['status'], recorded)
        self.assertEqual(str(self.root), recorded['command_attempts'][-1]['repository'])
        self.assertEqual('unverified', recorded['outcomes']['audit'])
        self.assertFalse(recorded['complete'])
        for repository in (str(self.root / 'unrecorded-service'), str(self.root.parent / 'unrelated-project')):
            with self.subTest(repository=repository):
                self.blocked(self.attempt(recorded, attempt_id='unrelated-audit', operation_id='audit',
                                          repository=repository, argv=['fixture-audit'], exit_code=0,
                                          checkpoint='applied'), 'attempt-invalid')
        self.blocked(self.attempt(recorded, attempt_id='misbound-action', repository=str(self.root)), 'attempt-invalid')
        self.assertFalse((self.root / '.git').exists())
        self.assertEqual({str(self.root / 'service'), str(self.root / 'client')},
                         {row['repository'] for row in recorded['actions']})

    def ignored_knowledge_fixture(self) -> tuple[dict, Path, bytes]:
        path = self.root / '.ai/memory/architecture.md'
        original = b'# Architecture\n\nOriginal current record.\n'
        path.write_bytes(original)
        self.put_evidence(knowledge_inventory=[{'path': '.ai/memory/architecture.md', 'kind': 'current-record'}])
        prior = self.attested(self.clean_actions(self.prepare()))
        self.assertEqual('', self.git(self.repo, 'ls-files', str(path)))
        return prior, path, original

    def test_ignored_accepted_knowledge_drift_blocks_later_lifecycle_operations(self) -> None:
        for operation in ('record', 'archive', 'finish'):
            with self.subTest(operation=operation):
                if operation != 'record':
                    self.doCleanups()
                    self.setUp()
                prior, path, original = self.ignored_knowledge_fixture()
                changed = self.knowledge_delta(prior, path, original, original + b'\nReviewed delivery.\n')
                self.assertEqual('recorded', changed['status'], changed)
                if operation == 'finish':
                    changed = self.checkpoint('archive', changed)
                    self.assertEqual('archived', changed['status'], changed)
                path.write_bytes(b'# Architecture\n\nUnreviewed replacement.\n')
                self.put_evidence()
                before = Path(changed['journal_path']).read_bytes()
                rejected = self.checkpoint(operation, changed)
                self.blocked(rejected, 'knowledge-content-changed')
                self.assertEqual(before, Path(changed['journal_path']).read_bytes())

    def test_ignored_unchanged_inventory_drift_blocks_without_new_attestation(self) -> None:
        prior, path, original = self.ignored_knowledge_fixture()
        path.write_bytes(original + b'\nUnreviewed current claim.\n')
        self.put_evidence()
        self.blocked(self.checkpoint('archive', prior), 'knowledge-content-changed')
        self.assertTrue(self.task.is_dir())
        self.assertTrue(self.spec.is_file())

    def test_newer_independent_knowledge_delta_rebinds_exact_bytes_and_preserves_history(self) -> None:
        prior, path, original = self.ignored_knowledge_fixture()
        first = self.knowledge_delta(prior, path, original, original + b'\nFirst reviewed change.\n')
        self.assertEqual('recorded', first['status'], first)
        old = json.loads(Path(first['journal_path']).read_bytes())
        rows = json.loads(self.evidence.read_bytes())['attestations']
        stale_date = next(row for row in rows if row['kind'] == 'knowledge')['observed_at']
        updated = original + b'\nNew independently reviewed delivery.\n'
        path.write_bytes(updated)
        knowledge = next(row for row in rows if row['kind'] == 'knowledge')
        knowledge['file_changes'][0]['after_sha256'] = hashlib.sha256(updated).hexdigest()
        self.put_evidence(attestations=rows)
        self.blocked(self.checkpoint('knowledge', first), 'knowledge-change-invalid')
        knowledge['observed_at'] = datetime.now(timezone.utc).isoformat()
        self.assertGreater(knowledge['observed_at'], stale_date)
        self.put_evidence(attestations=rows)
        rebound = self.checkpoint('knowledge', first)
        self.assertEqual('recorded', rebound['status'], rebound)
        self.assertEqual(old['knowledge_changes'], rebound['knowledge_change_history'][-1])
        self.assertEqual(original, Path(rebound['knowledge_files'][0]['snapshot_path']).read_bytes())
        self.assertEqual(hashlib.sha256(updated).hexdigest(), rebound['knowledge_changes'][0]['after_sha256'])
        self.put_evidence()
        archived = self.checkpoint('archive', rebound)
        self.assertEqual('archived', archived['status'], archived)
        self.assertTrue(self.checkpoint('finish', archived)['complete'])

    def test_every_spec_phase_needs_unambiguous_positive_completion_evidence(self) -> None:
        variants = ('', '- execution: complete\n',
                    '- execution: complete\n- execution: complete\n- validation: complete\n')
        for markers in variants:
            with self.subTest(markers=markers):
                if markers != variants[0]:
                    self.doCleanups()
                    self.setUp()
                self.spec.write_text('# Delivery\n\n## Phase 1\nFirst component.\n## Phase 2\nSecond component.\n')
                (self.task / 'state.md').write_text(self.state_text.replace('flow: full', 'active_phase: 2\nspec_phase_count: 2\nflow: full'))
                other = self.root / '.ai/tasks/completed/task-first-phase'
                other.mkdir(parents=True)
                (other / 'state.md').write_text('spec_path: .ai/specs/delivery.md\nactive_phase: 1\nflow: full\n## Phases\n' + markers)
                prior = self.attested(self.clean_actions(self.prepare()))
                archived = self.checkpoint('archive', prior)
                self.assertEqual('archived', archived['status'], archived)
                self.assertTrue(self.spec.is_file(), 'Directory placement and phase number cannot prove completion')
                self.assertEqual('phase-completion-unverified', archived['outcomes']['spec_archival'])
                self.assertTrue((other / 'state.md').is_file())

    def test_clean_owner_progress_prepend_preserves_the_original_log(self) -> None:
        header = '# Progress\n\n## Log\n\n'
        history = '- Historical delivery.\n'
        prior, path, original = self.knowledge_fixture(kind='progress', relative='.ai/memory/progress.md',
                                                       original=header + history)
        updated = (header + '- Recent owner delivery.\n\n' + history).encode()
        uncommitted = self.knowledge_delta(prior, path, original, updated)
        self.blocked(uncommitted, 'knowledge-change-invalid')
        self.git(self.repo, 'add', '-f', str(path))
        self.git(self.repo, 'commit', '-m', 'docs: add current progress to the newest-first log')
        advanced = self.git(self.repo, 'rev-parse', 'HEAD')
        rows = json.loads(self.evidence.read_bytes())['attestations']
        for row in rows:
            row['source_tips'] = {str(self.repo): advanced}
        self.put_evidence(attestations=rows)
        reconciled = self.checkpoint('knowledge', prior)
        self.assertEqual('recorded', reconciled['status'], reconciled)
        self.assertEqual(original, Path(reconciled['knowledge_files'][0]['snapshot_path']).read_bytes())
        self.assertEqual(updated, path.read_bytes())
        archived = self.checkpoint('archive', reconciled)
        self.assertEqual('archived', archived['status'], archived)
        self.assertTrue(self.checkpoint('finish', archived)['complete'])

    def test_clean_owner_progress_prepend_cannot_rewrite_history(self) -> None:
        header = '# Progress\n\n## Log\n\n'
        prior, path, original = self.knowledge_fixture(kind='progress', relative='.ai/memory/progress.md',
                                                       original=header + '- Historical delivery.\n')
        updated = (header + '- Recent owner delivery.\n\n- Rewritten historical record.\n').encode()
        path.write_bytes(updated)
        self.git(self.repo, 'add', '-f', str(path))
        self.git(self.repo, 'commit', '-m', 'docs: alter the existing log')
        rows = json.loads(self.evidence.read_bytes())['attestations']
        advanced = self.git(self.repo, 'rev-parse', 'HEAD')
        for row in rows:
            row['source_tips'] = {str(self.repo): advanced}
        self.put_evidence(attestations=rows)
        self.blocked(self.knowledge_delta(prior, path, original, updated), 'knowledge-change-invalid')

    def test_clean_owner_source_advance_refreshes_index_generation_and_requires_fresh_evidence(self) -> None:
        prior, path, original = self.knowledge_fixture()
        old = json.loads(Path(prior['journal_path']).read_bytes())['knowledge_indexes']
        (self.repo / 'owner-addition').write_text('New independently owned source.\n')
        self.git(self.repo, 'add', 'owner-addition')
        self.git(self.repo, 'commit', '-m', 'feat: integrate independent source')
        advanced = self.git(self.repo, 'rev-parse', 'HEAD')
        self.put_evidence()
        refreshed = self.checkpoint('record', prior)
        self.assertEqual('recorded', refreshed['status'], refreshed)
        self.assertEqual(advanced, refreshed['repositories'][0]['integration']['tip'])
        self.assertEqual('unverified', refreshed['outcomes']['knowledge'])
        self.assertEqual('unverified', refreshed['outcomes']['audit'])
        self.assertEqual('unverified', refreshed['outcomes']['verification'])
        self.assertFalse(refreshed['complete'])
        stored = json.loads(Path(refreshed['journal_path']).read_bytes())
        self.assertIn(old, stored['knowledge_index_history'])
        self.assertEqual(advanced, stored['knowledge_indexes'][str(self.repo)]['head'])
        self.assertEqual(original, path.read_bytes())
        verified = self.attested(refreshed)
        archived = self.checkpoint('archive', verified)
        self.assertEqual('archived', archived['status'], archived)
        self.assertTrue(self.checkpoint('finish', archived)['complete'])

    def test_clean_owner_knowledge_commit_reconciles_only_fresh_verified_source_binding(self) -> None:
        prior, path, original = self.knowledge_fixture()
        initial = json.loads(Path(prior['journal_path']).read_bytes())
        updated = original + b'\nOwner committed current delivered architecture.\n'
        path.write_bytes(updated)
        self.git(self.repo, 'add', '-f', str(path))
        self.git(self.repo, 'commit', '-m', 'docs: reconcile delivered architecture')
        advanced = self.git(self.repo, 'rev-parse', 'HEAD')
        rows = json.loads(self.evidence.read_bytes())['attestations']
        knowledge = next(row for row in rows if row['kind'] == 'knowledge')
        knowledge['file_changes'] = [{'path': path.relative_to(self.root).as_posix(),
                                     'before_sha256': hashlib.sha256(original).hexdigest(),
                                     'after_sha256': hashlib.sha256(updated).hexdigest()}]
        for row in rows:
            row['source_tips'] = {str(self.repo): 'f' * 40}
            row['observed_at'] = datetime.now(timezone.utc).isoformat()
        self.put_evidence(attestations=rows)
        rejected = self.checkpoint('knowledge', prior)
        self.assertEqual('blocked', rejected['status'], rejected)
        self.assertEqual(initial, json.loads(Path(prior['journal_path']).read_bytes()))
        for row in rows:
            row['source_tips'] = {str(self.repo): advanced}
        verification = next(row for row in rows if row['kind'] == 'verification')
        output = self.git(self.repo, 'show', advanced + ':product')
        verification['commands'] = [{'argv': ['git', '-C', str(self.repo), 'show', advanced + ':product'],
                                     'exit_code': 0, 'stdout': output, 'stderr': ''}]
        self.put_evidence(attestations=rows)
        reconciled = self.checkpoint('knowledge', prior)
        self.assertEqual('recorded', reconciled['status'], reconciled)
        self.assertEqual(advanced, reconciled['repositories'][0]['integration']['tip'])
        self.assertEqual(initial['knowledge_files'], reconciled['knowledge_files'])
        self.assertEqual(original, Path(reconciled['knowledge_files'][0]['snapshot_path']).read_bytes())
        stored = json.loads(Path(prior['journal_path']).read_bytes())
        self.assertIn(initial['knowledge_indexes'], stored['knowledge_index_history'])
        self.assertEqual(hashlib.sha256(updated).hexdigest(), reconciled['knowledge_changes'][0]['after_sha256'])
        self.assertEqual('', self.git(self.repo, 'diff', '--cached', '--name-only'))
        self.assertEqual(advanced, self.git(self.repo, 'rev-parse', 'HEAD'))
        archived = self.checkpoint('archive', reconciled)
        self.assertEqual('archived', archived['status'], archived)
        self.assertTrue(self.checkpoint('finish', archived)['complete'])

    def test_offline_audit_attempt_preserves_execution_before_semantic_change_acceptance(self) -> None:
        prior, path, original = self.knowledge_fixture()
        rows = json.loads(self.evidence.read_bytes())['attestations']
        updated = original + b'\nCurrent delivery awaiting independent audit acceptance.\n'
        path.write_bytes(updated)
        receipt_paths = list((self.repo / '.git/orchestrail-finalize').glob('*.json'))
        receipt_bytes = {str(item): item.read_bytes() for item in receipt_paths}
        result = self.attempt(prior, attempt_id='prearchive-audit', operation_id='audit',
                              argv=['fixture-audit', str(path)], exit_code=0, checkpoint='applied',
                              stdout='Current claims independently inspected.\n', stderr='')
        self.assertEqual('recorded', result['status'], result)
        self.assertEqual('unverified', result['outcomes']['audit'])
        self.assertFalse(result['complete'])
        self.assertEqual(receipt_bytes, {str(item): item.read_bytes() for item in receipt_paths})
        self.assertEqual([], result.get('knowledge_changes', []))
        self.put_evidence()
        self.blocked(self.checkpoint('record', result), 'knowledge-content-changed')
        for row in rows:
            row['observed_at'] = datetime.now(timezone.utc).isoformat()
        self.put_evidence(attestations=rows)
        accepted = self.knowledge_delta(result, path, original, updated)
        self.assertEqual('recorded', accepted['status'], accepted)
        self.assertEqual('prearchive-audit', accepted['command_attempts'][-1]['attempt_id'])
        self.assertEqual('Current claims independently inspected.\n', accepted['command_attempts'][-1]['stdout'])
        archived = self.checkpoint('archive', accepted)
        self.assertEqual('archived', archived['status'], archived)
        self.assertTrue(self.checkpoint('finish', archived)['complete'])

    def test_clean_index_metadata_refresh_is_read_only_and_staged_content_stays_blocked(self) -> None:
        prior, _, _ = self.knowledge_fixture()
        index_path = Path(self.git(self.repo, 'rev-parse', '--path-format=absolute', '--git-path', 'index'))
        old = index_path.read_bytes()
        baseline = self.repo / 'baseline'
        info = baseline.stat()
        os.utime(baseline, ns=(info.st_atime_ns, info.st_mtime_ns + 2000000000))
        self.git(self.repo, 'update-index', '--refresh')
        self.assertNotEqual(old, index_path.read_bytes(), 'Fixture must change raw index metadata only')
        after_refresh = index_path.read_bytes()
        self.put_evidence()
        current = self.checkpoint('record', prior)
        self.assertEqual('recorded', current['status'], current)
        self.assertEqual(after_refresh, index_path.read_bytes(), 'Reconciliation must not write Git index/objects')
        (self.repo / 'baseline').write_text('Unrelated staged replacement.\n')
        self.git(self.repo, 'add', 'baseline')
        self.blocked(self.checkpoint('record', current), 'knowledge-index-changed')

    def test_index_reconciliation_rejects_unmerged_unowned_and_rewound_generations(self) -> None:
        for case in ('unmerged', 'unowned', 'rewound'):
            with self.subTest(case=case):
                if case != 'unmerged':
                    self.doCleanups()
                    self.setUp()
                if case == 'rewound':
                    (self.repo / 'owner-addition').write_text('Later integrated source.\n')
                    self.git(self.repo, 'add', 'owner-addition')
                    self.git(self.repo, 'commit', '-m', 'feat: integrate later source')
                prior, _, _ = self.knowledge_fixture()
                if case == 'unmerged':
                    blob = self.git(self.repo, 'rev-parse', 'HEAD:baseline')
                    result = subprocess.run(['git', 'update-index', '--index-info'], cwd=self.repo,
                                            input='0 ' + '0' * 40 + '\tbaseline\n' +
                                            ''.join('100644 ' + blob + ' ' + str(stage) + '\tbaseline\n'
                                                    for stage in (1, 2, 3)),
                                            text=True, capture_output=True, env=self.environment())
                    self.assertEqual(0, result.returncode, result.stderr)
                    self.assertTrue(self.git(self.repo, 'ls-files', '--unmerged'))
                elif case == 'unowned':
                    self.git(self.repo, 'checkout', '-b', 'unrelated-work')
                else:
                    self.git(self.repo, 'reset', '--hard', 'HEAD~2')
                self.put_evidence()
                rejected = self.checkpoint('record', prior)
                self.assertEqual('blocked', rejected['status'], rejected)
                self.assertFalse(rejected['complete'])

    def test_inventoried_current_links_allow_only_exact_journaled_archive_relocation(self) -> None:
        path = self.root / '.ai/memory/state.md'
        before = path.read_bytes()
        self.put_evidence(knowledge_inventory=[{'path': '.ai/memory/state.md', 'kind': 'current-record'}])
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        relocated = path.read_bytes()
        self.assertNotEqual(before, relocated)
        current = self.checkpoint('record', archived)
        self.assertEqual('recorded', current['status'], current)
        path.write_bytes(relocated + b'\nUnreviewed current claim.\n')
        self.put_evidence()
        self.blocked(self.checkpoint('finish', current), 'knowledge-content-changed')
        path.write_bytes(relocated)
        self.assertTrue(self.checkpoint('finish', current)['complete'])

    def test_dry_run_imports_create_no_bytecode_or_other_output_files(self) -> None:
        import shutil
        directory = self.root / '.ai/copied-helper'
        directory.mkdir()
        scripts = SOURCE / 'scripts'
        for source in [FIXTURE.HELPER, scripts / 'atomic_filesystem.py',
                       scripts / 'delivery_knowledge.py', scripts / 'knowledge_markdown.py',
                       scripts / 'delivery_workspace.py', scripts / 'delivery_locks.py', scripts / 'delivery_state.py',
                       *scripts.glob('finalization_*.py')]:
            shutil.copyfile(source, directory / source.name)
        before = project_bytes(directory)
        env = self.environment()
        env.pop('PYTHONDONTWRITEBYTECODE', None)
        result = subprocess.run([sys.executable, str(directory / FIXTURE.HELPER.name), 'inspect',
                                 str(self.task), '--root', str(self.root), '--evidence', str(self.evidence),
                                 '--dry-run'], text=True, capture_output=True, env=env)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual('ready', json.loads(result.stdout)['status'], result.stderr)
        self.assertEqual(before, project_bytes(directory), 'Dry-run must not emit import caches beside the helper')

    def test_normal_and_staged_rule_skills_preserve_provider_artifact_parity(self) -> None:
        safety_spec = importlib.util.spec_from_file_location('deployment_parity_fixture', SOURCE / 'scripts/check-finalization-safety.py')
        assert safety_spec is not None and safety_spec.loader is not None
        safety = importlib.util.module_from_spec(safety_spec)
        safety_spec.loader.exec_module(safety)
        fixture = safety.StagingChecks('test_staging_generates_every_provider_without_live_writes_or_hook_install')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        # Compare rendering with installation unavailable in both modes; only this
        # disposable source copy changes, and its preflights remain instrumented.
        (fixture.source / 'scripts/install-hooks.sh').unlink()
        before = project_bytes(fixture.home)
        staged = fixture.sync()
        self.assertEqual(0, staged.returncode, staged.stdout + staged.stderr)
        self.assertEqual(before, project_bytes(fixture.home), 'Stage mode must preserve the separate normal deployment tree')
        stage_bytes = project_bytes(fixture.stage)
        normal = subprocess.run(['bash', str(fixture.source / 'scripts/sync.sh'), '--from', str(fixture.source)],
                                cwd=fixture.root, env=fixture.environment, capture_output=True, text=True, timeout=30)
        self.assertEqual(0, normal.returncode, normal.stdout + normal.stderr)
        self.assertEqual(['validator', *fixture.preflights] * 2, fixture.calls.read_text().splitlines())
        self.assertEqual(stage_bytes, project_bytes(fixture.stage), 'Normal deployment must not mutate staged output')
        self.assertFalse((fixture.stage / '.codeium').exists())
        self.assertFalse((fixture.home / '.codeium').exists())
        for provider in ('.claude', '.codex'):
            self.assertEqual(project_bytes(fixture.stage / provider), project_bytes(fixture.home / provider), provider)
        for rule in (fixture.source / 'rules').glob('*.md'):
            for provider in ('.claude', '.codex'):
                deployed = fixture.home / provider / 'skills' / ('rule-' + rule.stem) / 'SKILL.md'
                self.assertEqual(rule.read_bytes(), deployed.read_bytes())
                workflow = fixture.source / 'workflows' / rule.name
                if workflow.is_file():
                    self.assertEqual(workflow.read_bytes(),
                                     (fixture.home / provider / 'skills' / rule.stem / 'SKILL.md').read_bytes())
        sentinel = fixture.home / 'projects/product/.devin/rules/sentinel'
        self.assertEqual(b'preserve live project\n', sentinel.read_bytes())

    def test_required_deployment_unknown_remains_independent(self) -> None:
        self.test_required_deployment_without_dated_revision_environment_evidence_blocks_finish()

    def test_source_bound_verification_retains_honest_reuse_limits(self) -> None:
        prior = self.attested(self.clean_actions(self.prepare()))
        receipt = prior['attestations']['verification']
        self.assertTrue(receipt['reuse']['permitted'])
        self.assertIn('runtime', receipt['reuse']['limitations'])
        self.assertIn('prior', ' '.join(prior['trust_limitations']))
        self.assertEqual('unverified', prior['outcomes']['deployment'])

    def put_stack_evidence(self, receipts: list[dict], *, verified: bool, **fields: object) -> None:
        attestations = [self.final_verification_receipt()] if verified else []
        self.put_evidence(pull_requests=receipts, attestations=attestations, **fields)

    def merged_stack(self, *, verified: bool) -> dict:
        """Three leaves merged one pull request at a time, the lowest into integration."""
        next_tip, third_tip = self.stack_branches()
        upper = self.detached_merge(next_tip, third_tip)
        lower = self.detached_merge(self.tip, upper)
        integration = self.integrate(lower)
        self.write_stack_state(next_tip, third_tip)
        if verified:
            self.record_verification(third_tip)
        self.put_stack_evidence([self.stack_receipt(0, lower, integration), self.stack_receipt(1, upper, lower),
                                 self.stack_receipt(2, third_tip, upper)], verified=verified)
        return {'next': next_tip, 'third': third_tip, 'upper': upper, 'lower': lower, 'integration': integration}

    def refused_head(self, result: dict, *fragments: str) -> None:
        self.blocked(result, 'pr-head-mismatch')
        failure = result['failures'][0]
        self.assertEqual('pr-head-mismatch', failure['check'], result)
        for fragment in fragments:
            self.assertIn(fragment, failure['reason'], result)

    def test_verified_stack_merge_heads_are_accepted_and_reported(self) -> None:
        stack = self.merged_stack(verified=True)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual({'ancestry'}, {candidate['integration_method']
                                        for candidate in result['repositories'][0]['candidates']})
        self.assertEqual({
            'feat/delivery': [{'source': 'pull-request', 'reference': self.STACK_PULL_REQUESTS[0],
                               'head_sha': stack['lower'], 'chain_merges': [stack['lower']],
                               'brought_in': ['feat/next', 'feat/third']}],
            'feat/next': [{'source': 'pull-request', 'reference': self.STACK_PULL_REQUESTS[1],
                           'head_sha': stack['upper'], 'chain_merges': [stack['upper']],
                           'brought_in': ['feat/third']}],
            'feat/third': [],
        }, self.stack_merge_heads(result))

    def test_missing_and_unrelated_merged_heads_report_the_first_failed_check(self) -> None:
        stack = self.merged_stack(verified=True)
        missing = hashlib.sha1(b'absent pull request head').hexdigest()
        tree = self.git(self.repo, 'rev-parse', self.tip + '^{tree}')
        unrelated = self.git(self.repo, 'commit-tree', tree, '-p', self.tip, '-p', self.base,
                             '-m', 'merge: bring in no candidate')
        for head, reason in ((missing, 'head object is unavailable'),
                             (unrelated, 'merge ' + unrelated + ' brings in no other recorded branch')):
            with self.subTest(head=head):
                self.put_stack_evidence([self.stack_receipt(0, head, stack['integration']),
                                         self.stack_receipt(1, stack['upper'], stack['lower']),
                                         self.stack_receipt(2, stack['third'], stack['upper'])], verified=True)
                self.refused_head(self.call(), reason)

    def test_remote_and_pull_request_entries_for_one_head_keep_source_order(self) -> None:
        stack = self.merged_stack(verified=True)
        self.publish_stack(stack['lower'], stack['upper'], stack['third'])
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        remote = self.remote_entry('feat/delivery', stack['lower'], ['feat/next', 'feat/third'])
        receipt = dict(remote, source='pull-request', reference=self.STACK_PULL_REQUESTS[0])
        self.assertEqual([remote, receipt], self.stack_merge_heads(result)['feat/delivery'])

    def test_stack_merge_head_with_unrecorded_commit_is_refused_naming_it(self) -> None:
        next_tip, third_tip = self.stack_branches()
        upper = self.detached_merge(next_tip, third_tip)
        self.git(self.repo, 'checkout', '--detach', upper)
        (self.repo / 'unrecorded').write_text('unrecorded work\n')
        self.git(self.repo, 'add', 'unrecorded')
        self.git(self.repo, 'commit', '-m', 'feat: add unrecorded work')
        unrecorded = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        lower = self.detached_merge(self.tip, unrecorded)
        integration = self.integrate(lower)
        self.write_stack_state(next_tip, third_tip)
        self.record_verification(third_tip)
        self.put_stack_evidence([self.stack_receipt(0, lower, integration), self.stack_receipt(1, upper, lower),
                                 self.stack_receipt(2, third_tip, upper)], verified=True)
        self.refused_head(self.call(), 'unrecorded commit ' + unrecorded)

    def test_octopus_head_is_refused_as_not_merge_only(self) -> None:
        next_tip, third_tip = self.stack_branches()
        upper = self.detached_merge(next_tip, third_tip)
        tree = self.git(self.repo, 'rev-parse', third_tip + '^{tree}')
        octopus = self.git(self.repo, 'commit-tree', '-p', self.tip, '-p', next_tip, '-p', third_tip,
                           '-m', 'merge: integrate three leaves', tree)
        integration = self.integrate(octopus)
        self.write_stack_state(next_tip, third_tip)
        self.record_verification(third_tip)
        self.put_stack_evidence([self.stack_receipt(0, octopus, integration), self.stack_receipt(1, upper, octopus),
                                 self.stack_receipt(2, third_tip, upper)], verified=True)
        self.refused_head(self.call(), self.NOT_MERGE_ONLY)

    def test_stack_merge_head_outside_integration_is_refused(self) -> None:
        next_tip, third_tip = self.stack_branches()
        integration = self.integrate(self.tip)
        upper = self.detached_merge(next_tip, third_tip)
        lower = self.detached_merge(self.tip, upper)
        self.write_stack_state(next_tip, third_tip)
        self.record_verification(third_tip)
        self.put_stack_evidence([self.stack_receipt(0, lower, integration), self.stack_receipt(1, upper, lower),
                                 self.stack_receipt(2, third_tip, upper)], verified=True)
        self.refused_head(self.call(), 'head is not reachable from integration')

    def test_closed_pull_request_with_stack_merge_head_is_refused(self) -> None:
        stack = self.merged_stack(verified=True)
        self.put_stack_evidence([self.stack_receipt(0, stack['lower'], None, state='CLOSED'),
                                 self.stack_receipt(1, stack['upper'], stack['lower']),
                                 self.stack_receipt(2, stack['third'], stack['upper'])], verified=True)
        self.refused_head(self.call(), 'pull request is not merged')

    def test_mixed_stack_reports_only_the_advanced_head(self) -> None:
        next_tip, third_tip = self.stack_branches()
        first = self.integrate(self.tip)
        upper = self.detached_merge(next_tip, third_tip)
        integration = self.integrate(upper)
        self.write_stack_state(next_tip, third_tip)
        self.record_verification(third_tip)
        self.put_stack_evidence([self.stack_receipt(0, self.tip, first), self.stack_receipt(1, upper, integration),
                                 self.stack_receipt(2, third_tip, upper)], verified=True)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual({
            'feat/delivery': [],
            'feat/next': [{'source': 'pull-request', 'reference': self.STACK_PULL_REQUESTS[1],
                           'head_sha': upper, 'chain_merges': [upper], 'brought_in': ['feat/third']}],
            'feat/third': [],
        }, self.stack_merge_heads(result))

    def test_pre_review_keeps_refusing_an_advanced_open_head(self) -> None:
        next_tip, third_tip = self.stack_branches()
        upper = self.detached_merge(next_tip, third_tip)
        lower = self.detached_merge(self.tip, upper)
        self.write_stack_state(next_tip, third_tip)
        self.record_verification(third_tip)
        self.put_stack_evidence([self.stack_receipt(0, lower, None, state='OPEN'),
                                 self.stack_receipt(1, next_tip, None, state='OPEN'),
                                 self.stack_receipt(2, third_tip, None, state='OPEN')], verified=False)
        self.blocked(self.call('pre-review'), 'pr-head-mismatch')

    def test_unverified_stack_leaves_heads_unchecked_and_reports_none(self) -> None:
        self.merged_stack(verified=False)
        before = (self.task / 'state.md').read_bytes()
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual({'feat/delivery': [], 'feat/next': [], 'feat/third': []}, self.stack_merge_heads(result))
        self.assertEqual(before, (self.task / 'state.md').read_bytes())
        for candidate in result['repositories'][0]['candidates']:
            self.assertEqual(candidate['original_commits'][-1], candidate['original_tip'])

    def metadata_stack(self) -> dict:
        """Stack whose top leaf carries a committed task metadata commit below the merges."""
        next_tip, third_tip = self.stack_branches()
        self.write_stack_state(next_tip, third_tip)
        self.record_verification(third_tip)
        self.git(self.repo, 'checkout', '--detach', third_tip)
        self.git(self.repo, 'add', '-f', str((self.task / 'state.md').relative_to(self.root)))
        self.git(self.repo, 'commit', '-m', 'docs: record validation evidence')
        metadata = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        upper = self.detached_merge(next_tip, metadata)
        lower = self.detached_merge(self.tip, upper)
        integration = self.integrate(lower)
        receipts = [self.stack_receipt(0, lower, integration), self.stack_receipt(1, upper, lower),
                    self.stack_receipt(2, metadata, upper)]
        return {'third': third_tip, 'metadata': metadata, 'lower': lower, 'receipts': receipts}

    def test_metadata_commit_without_delivery_head_is_unrecorded_for_lower_leaves(self) -> None:
        stack = self.metadata_stack()
        self.put_stack_evidence(stack['receipts'], verified=True)
        result = self.call()
        self.refused_head(result, stack['lower'], 'unrecorded commit ' + stack['metadata'])
        self.assertIn(self.STACK_PULL_REQUESTS[0], result['failures'][0]['reason'])

    def test_metadata_commit_bound_as_delivery_head_is_recorded_history(self) -> None:
        stack = self.metadata_stack()
        self.git(self.repo, 'branch', '-f', 'feat/third', stack['metadata'])
        self.put_stack_evidence(stack['receipts'], verified=True, delivery_heads=[
            {'repository': '.', 'branch': 'feat/third', 'head_sha': stack['metadata']}])
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        candidates = {candidate['branch']: candidate for candidate in result['repositories'][0]['candidates']}
        self.assertEqual(stack['metadata'], candidates['feat/third']['original_tip'])


class InstructionContracts(unittest.TestCase):
    def test_public_interface_is_one_explicit_finalization_phase(self) -> None:
        path = SOURCE / 'workflows/finalization.md'
        self.assertTrue(path.is_file(), 'The public finalization workflow must be installed')
        workflow = path.read_text()
        invocation = next(line for line in workflow.splitlines() if line.startswith('Invocation:'))
        self.assertEqual('Invocation: `/finalization <task-directory|spec-path> [--dry-run]`', invocation)
        for needed in ('## Guard', '## Context Bootstrap', '## Run Logging', '## Execution', '**stop**',
                       'Finalization Git ownership', 'expected-revision', 'command_attempt', 'operations',
                       'source_tips', 'run-end', 'PHASE_OWNS_RUN', '--note approximate'):
            self.assertIn(needed, workflow)
        # Only the separate workspace helper accepts a cleanup switch.
        helper = '`python3 -B "$SOURCE_ROOT/scripts/delivery-session.py" --cleanup --root <main checkout> --spec <path> --without-delivery`'
        self.assertEqual(1, workflow.count(helper))
        public = workflow.replace(helper, '')
        for forbidden in ('/pf-', '--cleanup', '--without-delivery', '--resume', '--phase ', '--force-with-lease'):
            self.assertNotIn(forbidden, public)

    def test_finalization_is_registered_in_canonical_contracts_and_bootstrap(self) -> None:
        expected = {'rules/contract-phases.md': ('rule-bootstrap-finalization', '- finalization: not-started'),
                    'rules/contract-finalization-state.md': ('pending', 'preserved'),
                    'rules/contract-state-files.md': ('Finalization', 'current-location', 'original snapshots'),
                    'rules/contract-orchestration-state.md': ('/finalization',),
                    'rules/contract-run-log.md': ('/finalization',),
                    'harness/claude/always-on.md': ('/finalization',),
                    'harness/codex/always-on.md': ('/finalization',),
                    'templates/.ai/memory/state.md': ('finalization',),
                    'templates/.ai-umbrella/memory/state.md': ('finalization',)}
        for path, tokens in expected.items():
            value = (SOURCE / path).read_text()
            for token in tokens:
                self.assertIn(token, value, path)
        bootstrap = (SOURCE / 'rules/bootstrap-finalization.md').read_text()
        for token in ('## Context Bootstrap', 'umbrella', 'environment.md', 'integrations.md', 'runbook.md'):
            self.assertIn(token, bootstrap)
        conduct = (SOURCE / 'rules/protocol-finalization-conduct.md').read_text()
        for token in ('independent', 'validation', 'original', 'journal'):
            self.assertIn(token, bootstrap + conduct)

    def test_delivery_endpoints_only_suggest_finalization_after_owner_merge(self) -> None:
        for path in ('workflows/spec-run.md', 'workflows/validation-finalize.md'):
            text = (SOURCE / path).read_text()
            self.assertIn('/finalization', text, path)
            self.assertIn('owner merges', text, path)
        delivery = (SOURCE / 'workflows/deliver-spec.md').read_text()
        finalization = delivery.split('## Stage 4 — Finalization', 1)[1].split('## Stage 5', 1)[0]
        self.assertLess(finalization.index('Verify the complete manifest on the integration branch'),
                        finalization.index('/finalization <task-directory>'))
        for path in ('docs/PIPELINE.md', 'docs/USAGE.md', 'docs/SPEC-RUN-QUICKSTART.md',
                     'scripts/README.md', 'README.md'):
            self.assertIn('/finalization', (SOURCE / path).read_text(), path)

    def validate_fixture(self, phase: str | None) -> subprocess.CompletedProcess:
        import tempfile
        self.temp = tempfile.TemporaryDirectory(prefix='finalization-validator-')
        self.addCleanup(self.temp.cleanup)
        task = Path(self.temp.name)
        marker = '' if phase is None else '- finalization: ' + phase + '\n'
        (task / 'state.md').write_text('spec_path: .ai/specs/product.md\nflow: quick\n## Phases\n'
                                     '- discovery: not-started\n- execution: not-started\n- validation: not-started\n'
                                     + marker + '## Contract (quick)\n### Off-limits\nNone\n### Invariants\nStable\n### Acceptance Criteria\nDelivered\n')
        return subprocess.run(['bash', str(SOURCE / 'scripts/validate-task.sh'), str(task)],
                              text=True, capture_output=True, env=dict(os.environ, PATH='/usr/bin:/bin'))

    def test_task_validator_accepts_legacy_absent_and_canonical_finalization_states(self) -> None:
        for phase in (None, 'not-started', 'in-progress', 'complete'):
            with self.subTest(phase=phase):
                result = self.validate_fixture(phase)
                self.assertEqual(0, result.returncode, result.stdout)

    def test_task_validator_rejects_invalid_or_duplicate_finalization_states(self) -> None:
        for phase in ('done', 'complete\n- finalization: in-progress'):
            with self.subTest(phase=phase):
                result = self.validate_fixture(phase)
                self.assertEqual(1, result.returncode, result.stdout)
                self.assertIn('finalization', result.stdout)
    def retroactive_section(self) -> str:
        workflow = (SOURCE / 'workflows/finalization.md').read_text()
        self.assertEqual(1, workflow.count('\n## Retroactive binding\n'), 'one Retroactive binding heading')
        section = workflow.split('\n## Retroactive binding\n', 1)[1].split('\n## ', 1)[0]
        return ' '.join(section.split())

    def test_retroactive_binding_section_names_prompt_content_and_requires_explicit_yes(self) -> None:
        section = self.retroactive_section()
        for needed in ('recorded complete verdict', 'no binding', 'no review marker', 'eligible',
                       'task', 'composite ids', 'latest integration-validation note', 'recorded revision',
                       'subject line', 'commit date', 'branchless', 'computed digests',
                       'not re-verified', '--composite-subject', '--composite-revision',
                       'retroactive-binding', 'decision=', '32 lowercase hexadecimal',
                       'explicit yes', 'before writing', 'writes nothing', 'never fabricate'):
            self.assertIn(needed, section)

    def test_execution_steps_reference_the_retroactive_binding_section(self) -> None:
        workflow = (SOURCE / 'workflows/finalization.md').read_text()
        execution = workflow.split('\n## Execution\n', 1)[1].split('\n## Retroactive binding\n', 1)[0]
        self.assertIn('## Retroactive binding', execution)

    def test_retroactive_binding_heading_is_required_by_the_checker(self) -> None:
        workflow = (SOURCE / 'workflows/finalization.md').read_text()
        removed = workflow.replace('\n## Retroactive binding\n', '\n## Removed\n')
        self.assertNotEqual(workflow, removed)
        self.assertEqual(0, removed.count('\n## Retroactive binding\n'))

    def test_retroactive_binding_names_the_exact_reader_command_and_evidence_placement(self) -> None:
        section = self.retroactive_section()
        for needed in ('python3 -B "$SOURCE_ROOT/scripts/finalization_evidence.py" "<task-directory>/state.md" --composite-subject <composite-id>',
                       '--composite-revision <full commit>',
                       '"kind": "retroactive-binding"', '`attestations` array',
                       '`id`', '`project_root`', '`task_name`', '`composites`', '`subject_digest`',
                       '`revision`', '`observed_at`', '`provenance`'):
            self.assertIn(needed, section)

    def test_retroactive_binding_states_commit_choice_and_random_id_mechanism(self) -> None:
        section = self.retroactive_section()
        for needed in ('the owner chooses the commit', 'descends from the recorded base',
                       'reachable from the integration branch', 'one owning repository',
                       'secrets.token_hex(16)'):
            self.assertIn(needed, section)

    def test_retroactive_binding_section_carries_no_bold_stop_marker(self) -> None:
        self.assertNotIn('**stop**', self.retroactive_section())


if __name__ == '__main__':
    if sys.argv[1:] == [FIXTURE.WORKER_OPTION]:
        FIXTURE.serve_tests()
        raise SystemExit
    suite = unittest.TestSuite()
    selected = sys.argv[1:]
    for case in (WorkflowBehavior, InstructionContracts):
        for name in sorted(case.__dict__):
            if name.startswith('test_') and (not selected or name in selected or case.__name__ in selected):
                suite.addTest(case(name))
    result = FIXTURE.SuiteRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
