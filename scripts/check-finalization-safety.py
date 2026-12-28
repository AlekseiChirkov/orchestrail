#!/usr/bin/env python3
"""Check finalization hook safety and provider staging in disposable fixtures.

Run: python3 scripts/check-finalization-safety.py [unittest selection ...].
No live consumer configuration, network service, or source Git state is modified.
Staging always uses a copied source, controlled HOME, and instrumented preflight.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from types import ModuleType
import unittest
from unittest import mock

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parent.parent


def module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    sys.modules[name] = loaded
    spec.loader.exec_module(loaded)
    return loaded


FIXTURE = module('finalization_safety_fixture', SOURCE / 'scripts/check-phase-finalize.py')
CORE = module('finalization_safety_core', SOURCE / 'hooks/git_rails.py')


def encoded(document: dict) -> bytes:
    return (json.dumps(document, sort_keys=True, indent=2) + '\n').encode()


def files(root: Path) -> dict[str, bytes]:
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob('*')
            if path.is_file() and not path.is_symlink()}


class SafetyChecks(FIXTURE.FinalizationChecks):
    """Use the core helper's public fixture so tests consume actual published receipts."""

    def setUp(self) -> None:
        super().setUp()
        self.home = self.root / '.ai/fixture-home'
        self.home.mkdir()
        self.config = self.home / '.config'
        registry = self.config / 'orchestrail/projects'
        registry.parent.mkdir(parents=True)
        registry.write_text(str(self.repo) + '\n')
        self.remote = self.root / '.ai/origin.git'
        self.git(self.repo, 'init', '--bare', str(self.remote))
        self.git(self.repo, 'remote', 'add', 'origin', str(self.remote))
        self.git(self.repo, 'push', 'origin', 'main', 'feat/delivery')
        self.git(self.remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        self.git(self.repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
        self.git(self.repo, 'branch', '--set-upstream-to=origin/main', 'main')

    def hook_environment(self) -> dict[str, str]:
        environment = self.environment()
        environment.update({'HOME': str(self.home), 'XDG_CONFIG_HOME': str(self.config)})
        return environment

    def event(self, command: str) -> dict:
        return {'session_id': 'isolated-finalization', 'hook_event_name': 'PreToolUse',
                'tool_name': 'Bash', 'tool_input': {'command': command},
                'cwd': str(self.repo), 'permission_mode': 'default'}

    def decision(self, command: str) -> str:
        before = files(self.root)
        result = CORE.decide(self.event(command), self.hook_environment())
        self.assertEqual(before, files(self.root), 'Hook decisions must be read-only')
        return result.decision

    def assert_allowed(self, command: str) -> None:
        self.assertEqual('allow', self.decision(command), command)

    def assert_guarded(self, command: str) -> None:
        self.assertIn(self.decision(command), ('ask', 'deny'), command)

    def prepared(self) -> dict:
        prior = self.prepare()
        self.receipt_path = Path(prior['hook_receipts'][0])
        self.journal_path = Path(prior['journal_path'])
        return prior

    def action(self, prior: dict, kind: str) -> str:
        return shlex.join(next(row['command'] for row in prior['actions'] if row['kind'] == kind))

    def rebind(self, journal: dict, receipt: dict) -> None:
        journal['plan_digest'] = hashlib.sha256(encoded({key: journal[key] for key in ('repositories', 'actions')})).hexdigest()
        self.journal_path.write_bytes(encoded(journal))
        receipt['journal_revision'] = hashlib.sha256(self.journal_path.read_bytes()).hexdigest()
        receipt['plan_digest'] = journal['plan_digest']
        self.receipt_path.write_bytes(encoded(receipt))

    def test_bound_normal_local_deletion_is_allowed_and_entrypoint_agrees(self) -> None:
        prior = self.prepared()
        command = self.action(prior, 'local-delete')
        self.assert_allowed(command)
        before = files(self.root)
        result = subprocess.run([sys.executable, '-I', str(SOURCE / 'hooks/git_rails.py')],
                                input=json.dumps(self.event(command)), text=True, capture_output=True,
                                env=self.hook_environment(), timeout=10)
        self.assertEqual((0, '', ''), (result.returncode, result.stdout, result.stderr))
        self.assertEqual(before, files(self.root))

    def test_bound_explicit_empty_source_remote_deletion_is_allowed(self) -> None:
        prior = self.prepared()
        self.assert_allowed(self.action(prior, 'remote-delete'))
        self.git(self.repo, 'branch', '-d', 'feat/delivery')
        self.assert_allowed(self.action(prior, 'remote-delete'))

    def test_receipts_never_authorize_broader_mutations(self) -> None:
        self.prepared()
        for command in ('git branch -D feat/delivery', 'git branch --delete --force feat/delivery',
                        'git branch -d feat/delivery unrelated', 'git branch -d main',
                        'git update-ref -d refs/heads/feat/delivery', 'git reset --hard',
                        'git rebase main', 'git merge feat/delivery', 'gh pr merge 1'):
            with self.subTest(command=command):
                self.assert_guarded(command)

    def test_remote_receipt_never_authorizes_update_force_or_implicit_lease(self) -> None:
        self.prepared()
        lease = '--force-with-lease=refs/heads/feat/delivery:' + self.tip
        for tail in (f'{lease} origin feat/delivery:refs/heads/feat/delivery',
                     f'--force {lease} origin :refs/heads/feat/delivery',
                     '--force-with-lease origin :refs/heads/feat/delivery',
                     f'{lease} origin --delete feat/delivery',
                     f'{lease} origin :refs/heads/feat/delivery :refs/heads/unrelated',
                     f'{lease} {lease} origin :refs/heads/feat/delivery',
                     '--force-with-lease=refs/heads/feat/delivery:' + self.base + ' origin :refs/heads/feat/delivery'):
            with self.subTest(tail=tail):
                self.assert_guarded('git push ' + tail)

    def test_missing_stale_and_unbound_receipts_cannot_authorize_deletion(self) -> None:
        prior = self.prepared()
        command = self.action(prior, 'local-delete')
        original = self.receipt_path.read_bytes()
        for field, value in (('task_path', str(self.task.parent / 'unrelated')),
                             ('repository', str(self.remote)), ('id', '0' * 64),
                             ('journal_revision', '0' * 64), ('plan_digest', '0' * 64),
                             ('authorization', {'cleanup': True}), ('candidates', [])):
            with self.subTest(field=field):
                receipt = json.loads(original)
                receipt[field] = value
                self.receipt_path.write_bytes(encoded(receipt))
                self.assert_guarded(command)
        self.receipt_path.unlink()
        self.assert_guarded(command)

    def test_journal_scope_and_authorization_are_checked_after_hash_binding(self) -> None:
        prior = self.prepared()
        original_journal = json.loads(self.journal_path.read_bytes())
        original_receipt = json.loads(self.receipt_path.read_bytes())
        for change in ('no-action', 'no-authorization', 'wrong-task', 'candidate-drift', 'integration-drift'):
            with self.subTest(change=change):
                journal, receipt = copy.deepcopy(original_journal), copy.deepcopy(original_receipt)
                if change == 'no-action':
                    journal['actions'] = []
                elif change == 'no-authorization':
                    journal['authorization']['cleanup'] = False
                    receipt['authorization'] = journal['authorization']
                elif change == 'wrong-task':
                    journal['task_original'] = str(self.task.parent / 'other')
                elif change == 'candidate-drift':
                    journal['repositories'][0]['candidates'][0]['expected_tip'] = self.base
                else:
                    journal['repositories'][0]['integration']['tip'] = self.base
                    receipt['integration'] = journal['repositories'][0]['integration']
                self.rebind(journal, receipt)
                self.assert_guarded(self.action(prior, 'local-delete'))

    def test_pack_change_missing_or_symlink_blocks_otherwise_valid_receipt(self) -> None:
        prior = self.prepared()
        receipt = json.loads(self.receipt_path.read_bytes())
        pack = Path(receipt['recovery']['pack_path'])
        original = pack.read_bytes()
        for state in ('changed', 'missing', 'symlink'):
            with self.subTest(state=state):
                if pack.exists() or pack.is_symlink():
                    pack.unlink()
                if state == 'changed':
                    pack.write_bytes(original + b'changed')
                elif state == 'symlink':
                    other = pack.with_suffix('.copy')
                    other.write_bytes(original)
                    pack.symlink_to(other)
                self.assert_guarded(self.action(prior, 'local-delete'))

    def test_changed_local_tip_integration_tip_and_worktrees_block(self) -> None:
        prior = self.prepared()
        command = self.action(prior, 'local-delete')
        self.git(self.repo, 'branch', '-f', 'feat/delivery', self.base)
        self.assert_guarded(command)
        self.git(self.repo, 'branch', '-f', 'feat/delivery', self.tip)
        worktree = self.root / '.ai/linked-worktree'
        self.git(self.repo, 'worktree', 'add', str(worktree), 'feat/delivery')
        self.assert_guarded(command)
        self.git(self.repo, 'worktree', 'remove', str(worktree))
        self.git(self.repo, 'commit', '--allow-empty', '-m', 'chore: advance integration')
        self.assert_guarded(command)

    def test_current_protection_and_prior_same_command_write_block(self) -> None:
        prior = self.prepared()
        self.assert_guarded('touch .ai/earlier-write; ' + self.action(prior, 'local-delete'))
        self.git(self.repo, 'config', '--add', 'orchestrail.protectedBranch', 'feat/*')
        self.assert_guarded(self.action(prior, 'local-delete'))
        self.assert_guarded(self.action(prior, 'remote-delete'))

    def test_checkout_plan_uses_safe_switch_and_configured_upstream_only(self) -> None:
        self.git(self.repo, 'checkout', 'feat/delivery')
        self.git(self.repo, 'branch', '-f', 'main', self.base)
        broad_switch = 'git switch --discard-changes main'
        baseline = self.decision(broad_switch)
        prior = self.prepared()
        self.assertEqual(['git', '-C', str(self.repo), 'switch', '--no-overwrite-ignore', 'main'],
                         next(row['command'] for row in prior['actions'] if row['kind'] == 'checkout'))
        self.assertEqual(baseline, self.decision(broad_switch), 'Receipts must not expand generic permissions')
        self.assert_allowed(self.action(prior, 'checkout'))
        self.git(self.repo, 'switch', '--no-overwrite-ignore', 'main')
        self.assert_allowed(self.action(prior, 'refresh'))
        for command in ('git pull --ff-only origin main', 'git pull --ff-only --no-ff',
                        'git pull --rebase', 'git switch -C main'):
            with self.subTest(command=command):
                self.assert_guarded(command)

    def test_generic_verifier_interfaces_are_preserved(self) -> None:
        self.assertIs(CORE.DELETION_VERIFIER, CORE.composite_deletion)
        self.assertIs(CORE.LEASE_VERIFIER, CORE.journal_lease_verifier)
        self.assert_guarded(f'git update-ref -d refs/heads/feat/delivery {self.tip}')

    def test_real_remote_lease_rejects_changed_tip_and_exact_lease_deletes(self) -> None:
        prior = self.prepared()
        action = next(row['command'] for row in prior['actions'] if row['kind'] == 'remote-delete')
        self.git(self.remote, 'update-ref', 'refs/heads/feat/delivery', self.base, self.tip)
        rejected = subprocess.run(action, capture_output=True, text=True, env=self.environment())
        self.assertNotEqual(0, rejected.returncode)
        self.assertEqual(self.base, self.git(self.remote, 'rev-parse', 'refs/heads/feat/delivery'))
        self.git(self.remote, 'update-ref', 'refs/heads/feat/delivery', self.tip, self.base)
        deleted = subprocess.run(action, capture_output=True, text=True, env=self.environment())
        self.assertEqual(0, deleted.returncode, deleted.stderr)
        absent = subprocess.run(['git', '-C', str(self.remote), 'show-ref', '--verify', 'refs/heads/feat/delivery'],
                                capture_output=True, env=self.environment())
        self.assertNotEqual(0, absent.returncode)

    def test_remote_rejection_after_local_cleanup_remains_recoverable_and_incomplete(self) -> None:
        prior = self.prepared()
        self.git(self.repo, 'branch', '-d', 'feat/delivery')
        self.git(self.remote, 'config', 'receive.denyDeletes', 'true')
        action = next(row['command'] for row in prior['actions'] if row['kind'] == 'remote-delete')
        rejected = subprocess.run(action, capture_output=True, text=True, env=self.environment())
        self.assertNotEqual(0, rejected.returncode)
        recorded = self.checkpoint('record', prior)
        self.assertEqual('recorded', recorded['status'], recorded)
        self.assertEqual('incomplete', recorded['outcomes']['cleanup'])
        self.assertFalse(recorded['complete'])
        self.assertEqual(self.tip, self.git(self.remote, 'rev-parse', 'refs/heads/feat/delivery'))
        self.assertTrue(Path(recorded['recovery'][0]['pack_path']).is_file())
        self.git(self.remote, 'config', 'receive.denyDeletes', 'false')
        completed = subprocess.run(action, capture_output=True, text=True, env=self.environment())
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual('complete', self.checkpoint('record', recorded)['outcomes']['cleanup'])

    def test_changed_origin_destination_does_not_inherit_remote_deletion_scope(self) -> None:
        prior = self.prepared()
        self.assert_allowed(self.action(prior, 'remote-delete'))
        other = self.root / '.ai/unrelated-origin.git'
        self.git(self.repo, 'init', '--bare', str(other))
        self.git(self.repo, 'push', str(other), 'main', 'feat/delivery')
        self.git(self.repo, 'remote', 'set-url', 'origin', str(other))
        self.assert_guarded(self.action(prior, 'remote-delete'))

    def test_changed_pushurl_does_not_inherit_remote_deletion_scope(self) -> None:
        prior = self.prepared()
        self.assert_allowed(self.action(prior, 'remote-delete'))
        other = self.root / '.ai/unrelated-push-origin.git'
        self.git(self.repo, 'init', '--bare', str(other))
        self.git(self.repo, 'push', str(other), 'main', 'feat/delivery')
        self.git(self.repo, 'config', 'remote.origin.pushurl', str(other))
        self.assert_guarded(self.action(prior, 'remote-delete'))

    def test_prepared_repository_binds_actual_observed_remote_transport_identity(self) -> None:
        prior = self.prepared()
        self.assertEqual({'name': 'origin', 'configured_fetch_urls': [str(self.remote)], 'configured_push_urls': [],
                          'effective_fetch_urls': [str(self.remote)], 'effective_push_urls': [str(self.remote)]},
                         prior['repositories'][0].get('remote_identity'))

    def test_url_rewrites_cannot_retarget_the_original_remote_scope(self) -> None:
        prior = self.prepared()
        other = self.root / '.ai/rewritten-origin.git'
        self.git(self.repo, 'init', '--bare', str(other))
        self.git(self.repo, 'push', str(other), 'main', 'feat/delivery')
        for setting in ('insteadOf', 'pushInsteadOf'):
            with self.subTest(setting=setting):
                key = 'url.' + str(other) + '.' + setting
                self.git(self.repo, 'config', key, str(self.remote))
                self.assert_guarded(self.action(prior, 'remote-delete'))
                self.git(self.repo, 'config', '--unset', key)

    def test_resume_preserves_original_remote_identity_instead_of_rebinding(self) -> None:
        prior = self.prepared()
        other = self.root / '.ai/replacement-origin.git'
        self.git(self.repo, 'init', '--bare', str(other))
        self.git(self.repo, 'push', str(other), 'main', 'feat/delivery')
        self.git(other, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        original = self.journal_path.read_bytes()
        self.git(self.repo, 'remote', 'set-url', 'origin', str(other))
        self.blocked(self.checkpoint('prepare', prior), 'remote-identity-changed')
        self.assertEqual(original, self.journal_path.read_bytes())

    def merged_stack_on_origin(self) -> dict:
        """Stack leaves merged one pull request at a time; origin keeps each branch at its merge tip."""
        stack = self.merged_remote_stack(published=False)
        self.git(self.repo, 'push', 'origin', '+main', stack['lower'] + ':refs/heads/feat/delivery',
                 stack['upper'] + ':refs/heads/feat/next', stack['third'] + ':refs/heads/feat/third')
        return stack

    def planned(self, kind: str, branch: str) -> str:
        journal = json.loads(self.journal_path.read_bytes())
        return shlex.join(next(row['command'] for row in journal['actions']
                               if row['kind'] == kind and row['branch'] == branch))

    def rewrite_plan(self, change) -> None:
        """Apply a change to the bound plan and recompute every digest, as a forger could."""
        journal = json.loads(self.journal_path.read_bytes())
        change(journal)
        receipt = json.loads(self.receipt_path.read_bytes())
        receipt['candidates'] = journal['repositories'][0]['candidates']
        self.rebind(journal, receipt)

    @staticmethod
    def leasing(branch: str, lease: str, forged_heads: list | None = None):
        def change(journal: dict) -> None:
            for candidate in journal['repositories'][0]['candidates']:
                if candidate['branch'] == branch:
                    candidate['expected_remote_tip'] = lease
                    if forged_heads is not None:
                        candidate['stack_merge_heads'] = forged_heads
            for action in journal['actions']:
                if action['kind'] == 'remote-delete' and action['branch'] == branch:
                    action['expected_tip'] = lease
                    action['command'][4] = '--force-with-lease=refs/heads/' + branch + ':' + lease
        return change

    def restore_plan(self, journal: bytes, receipt: bytes) -> None:
        self.journal_path.write_bytes(journal)
        self.receipt_path.write_bytes(receipt)

    def counted_decision(self, command: str) -> tuple[str, int]:
        reads: list[object] = []
        original = CORE.read_git

        def counting(*arguments, **options):
            reads.append(arguments[0] if arguments else options.get('arguments'))
            return original(*arguments, **options)

        with mock.patch.object(CORE, 'read_git', counting):
            decision = self.decision(command)
        return decision, len(reads)

    def test_verified_stack_merge_leases_are_allowed_beside_unchanged_original_tip_decisions(self) -> None:
        stack = self.merged_stack_on_origin()
        self.prepared()
        self.assert_allowed(self.planned('remote-delete', 'feat/third'))
        self.assert_allowed(self.planned('local-delete', 'feat/delivery'))
        self.assertIn(stack['lower'], self.planned('remote-delete', 'feat/delivery'))
        original_lease = self.planned('remote-delete', 'feat/delivery').replace(stack['lower'], self.tip)
        self.assert_guarded(original_lease)
        self.assert_allowed(self.planned('remote-delete', 'feat/delivery'))
        self.assert_allowed(self.planned('remote-delete', 'feat/next'))

    def test_forged_classification_never_verifies_a_lease_and_its_absence_changes_nothing(self) -> None:
        stack = self.merged_stack_on_origin()
        self.prepared()
        journal, receipt = self.journal_path.read_bytes(), self.receipt_path.read_bytes()
        forged = [{'source': 'remote', 'reference': 'refs/heads/feat/delivery', 'head_sha': stack['next'],
                   'chain_merges': [stack['next']], 'brought_in': ['feat/next', 'feat/third']}]
        self.rewrite_plan(self.leasing('feat/delivery', stack['next'], forged))
        self.assertIn(stack['next'], self.planned('remote-delete', 'feat/delivery'))
        self.assert_guarded(self.planned('remote-delete', 'feat/delivery'))
        self.restore_plan(journal, receipt)

        def without_classification(document: dict) -> None:
            for candidate in document['repositories'][0]['candidates']:
                candidate.pop('stack_merge_heads', None)
        self.rewrite_plan(without_classification)
        self.assertNotIn('stack_merge_heads', json.loads(self.receipt_path.read_bytes())['candidates'][0])
        self.assert_allowed(self.planned('remote-delete', 'feat/delivery'))

    def test_lease_on_an_object_absent_locally_gets_no_exception(self) -> None:
        self.merged_stack_on_origin()
        self.prepared()
        journal, receipt = self.journal_path.read_bytes(), self.receipt_path.read_bytes()
        absent = hashlib.sha1(b'commit object that was never written').hexdigest()
        missing = subprocess.run(['git', '-C', str(self.repo), 'cat-file', '-e', absent + '^{commit}'],
                                 capture_output=True, env=self.environment())
        self.assertNotEqual(0, missing.returncode, 'The lease object must be absent locally')
        self.rewrite_plan(self.leasing('feat/delivery', absent))
        self.assert_guarded(self.planned('remote-delete', 'feat/delivery'))
        self.restore_plan(journal, receipt)
        self.assert_allowed(self.planned('remote-delete', 'feat/delivery'))

    def test_lease_requires_another_candidate_only_recorded_work_and_integration(self) -> None:
        stack = self.merged_stack_on_origin()
        tree = self.git(self.repo, 'rev-parse', stack['third'] + '^{tree}')

        def merge(second: str, message: str) -> str:
            return self.git(self.repo, 'commit-tree', tree, '-p', self.tip, '-p', second, '-m', message)

        # A redundant parent is already recorded, so only the candidate check fails.
        unrelated = merge(self.base, 'merge: bring in no candidate')
        extra = self.git(self.repo, 'commit-tree', tree, '-p', stack['third'], '-m', 'feat: unrecorded work')
        unrecorded = merge(extra, 'merge: include extra work')
        outside = merge(stack['upper'], 'merge: keep this version outside integration')
        self.integrate(unrelated)
        self.integrate(unrecorded)
        self.git(self.repo, 'push', 'origin', 'main')
        self.prepared()
        journal, receipt = self.journal_path.read_bytes(), self.receipt_path.read_bytes()
        for case, lease in (('no other branch', unrelated), ('extra work', unrecorded),
                            ('outside integration', outside)):
            with self.subTest(case=case):
                self.rewrite_plan(self.leasing('feat/delivery', lease))
                self.assert_guarded(self.planned('remote-delete', 'feat/delivery'))
                self.restore_plan(journal, receipt)
                self.assert_allowed(self.planned('remote-delete', 'feat/delivery'))

    def test_stack_merge_hook_documents_git_read_limits(self) -> None:
        documentation = ' '.join((CORE.finalization_stack_merge.__doc__ or '').split())
        for phrase in ('validated full SHA', '--end-of-options', 'fails closed',
                       'rev-list', 'no output size limit', 'GIT_READ_SECONDS'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, documentation)

    def test_stack_merge_lease_adds_at_most_two_bounded_evaluations_of_git_reads(self) -> None:
        self.merged_stack_on_origin()
        self.prepared()
        original_decision, original_reads = self.counted_decision(self.planned('remote-delete', 'feat/third'))
        self.assertEqual('allow', original_decision)
        stack_decision, stack_reads = self.counted_decision(self.planned('remote-delete', 'feat/delivery'))
        self.assertEqual('allow', stack_decision)
        self.assertLessEqual(stack_reads - original_reads, 2 * (4 + 1), (stack_reads, original_reads))

    def test_canonical_policy_gives_only_the_scoped_exception_precedence(self) -> None:
        policy = (SOURCE / 'rules/contract-git-finalization.md').read_text()
        section = policy.split('## Finalization Git ownership\n', 1)[1].split('\n## ', 1)[0]
        for term in ('takes precedence', 'journal-bound', 'recovery pack', 'SHA-256',
                     'git branch -d', '--force-with-lease=', 'Restack verifier defaults'):
            self.assertIn(term, section)
        self.assertIn('Enforcement values for the safety rails: `hook: deny` | `hook: ask` | `hook: allow with restack journal` | `hook: allow with composite journal` | `text only`.', (SOURCE / 'rules/contract-git-flow.md').read_text())

    def test_policy_and_helper_header_document_stack_merge_heads_and_original_tip_recovery(self) -> None:
        policy = (SOURCE / 'rules/contract-git-finalization.md').read_text()
        section = policy.split('## Finalization Git ownership\n', 1)[1].split('\n## ', 1)[0]
        for term in ('stack-merge', 'original tips'):
            self.assertIn(term, section)
        header = ast.get_docstring(ast.parse((SOURCE / 'scripts/phase-finalize.py').read_text())) or ''
        self.assertIn('expected_tip, recovery_command, recovery packs and local deletion stay on original tips.',
                      ' '.join(header.split()))
        for term in ('stack_merge_heads', 'stack-merge head', 'pull request is not merged',
                     'head object is unavailable',
                     'head is not a merge-only first-parent descendant of the recorded tip',
                     'merge <full sha> brings in no other recorded branch', 'unrecorded commit <full sha>',
                     'head is not reachable from integration'):
            self.assertIn(term, header)


class StagingChecks(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile
        self.temporary = tempfile.TemporaryDirectory(prefix='finalization-staging-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'source'
        self.source.mkdir()
        for name in ('scripts', 'hooks', 'workflows', 'rules', 'principles', 'templates', 'harness'):
            shutil.copytree(SOURCE / name, self.source / name, ignore=shutil.ignore_patterns('__pycache__'))
        self.home = self.root / 'home'
        docs = self.source / 'docs'
        if not docs.exists():
            shutil.copytree(SOURCE / 'docs/reference', docs / 'reference',
                            ignore=shutil.ignore_patterns('.gen-docs.*', '*.gen-docs.tmp'))
            shutil.copyfile(SOURCE / 'docs/harness-matrix.md', docs / 'harness-matrix.md')
            shutil.copyfile(SOURCE / 'docs/USAGE.md', docs / 'USAGE.md')
        project = self.home / 'projects/product'
        (project / '.devin/rules').mkdir(parents=True)
        (project / '.devin/rules/sentinel').write_text('preserve live project\n')
        (project / '.windsurf/workflows').mkdir(parents=True)
        (project / '.windsurf/workflows/phase-discovery.md').write_text('preserve local copy\n')
        self.stage = self.root / 'stage'
        self.calls = self.root / 'calls'
        self.environment = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / '.config'),
                                XDG_STATE_HOME=str(self.root / 'state'),
                                ORCHESTRAIL_HOME=str(self.source), FIXTURE_CALLS=str(self.calls))
        self.preflights = ('check-phase-finalize.py', 'check-finalization-safety.py', 'check-finalization-workflow.py')
        validator = self.source / 'scripts/validate-contracts.sh'
        validator.write_text('#!/bin/bash\nprintf "validator\\n" >> "$FIXTURE_CALLS"\n')
        for name in self.preflights:
            (self.source / 'scripts' / name).write_text('import os\nfrom pathlib import Path\n'
                f'with Path(os.environ["FIXTURE_CALLS"]).open("a") as output:\n    output.write("{name}\\n")\n')
        (self.source / 'scripts/install-hooks.sh').write_text('#!/bin/bash\nprintf "HOOK-INSTALL\\n" >> "$FIXTURE_CALLS"\n')

    def sync(self, *extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(['bash', str(self.source / 'scripts/sync.sh'), '--from', str(self.source),
                               '--stage', str(self.stage), *extra], cwd=self.root,
                              capture_output=True, text=True, env=self.environment, timeout=30)

    def test_staging_generates_every_provider_without_live_writes_or_hook_install(self) -> None:
        before = files(self.home)
        result = self.sync()
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(before, files(self.home), 'Staging must not deploy or scan/update live projects')
        self.assertEqual(['validator', *self.preflights], self.calls.read_text().splitlines())
        self.assertFalse((self.stage / '.codeium').exists())
        for source in (self.source / 'workflows').glob('*.md'):
            for destination in (self.stage / '.claude/skills' / source.stem / 'SKILL.md',
                                self.stage / '.codex/skills' / source.stem / 'SKILL.md'):
                self.assertEqual(source.read_bytes(), destination.read_bytes(), str(destination))
        for folder, prefix in (('rules', 'rule-'), ('principles', 'principle-')):
            for source in (self.source / folder).glob('*.md'):
                for destination in (self.stage / '.claude/skills' / (prefix + source.stem) / 'SKILL.md',
                                    self.stage / '.codex/skills' / (prefix + source.stem) / 'SKILL.md'):
                    self.assertEqual(source.read_bytes(), destination.read_bytes())
        for destination in (self.stage / '.claude/CLAUDE.md', self.stage / '.codex/AGENTS.md'):
            self.assertIn('installation-result:', destination.read_text())
            self.assertNotIn('"status":"installed"', destination.read_text())

    def test_missing_or_failing_mandatory_preflight_blocks_all_output(self) -> None:
        for name in self.preflights:
            with self.subTest(name=name):
                path = self.source / 'scripts' / name
                original = path.read_bytes()
                path.unlink()
                result = self.sync()
                self.assertNotEqual(0, result.returncode, result.stdout)
                self.assertFalse(self.stage.exists())
                path.write_text('raise SystemExit(7)\n')
                result = self.sync()
                self.assertNotEqual(0, result.returncode, result.stdout)
                self.assertFalse(self.stage.exists())
                path.write_bytes(original)

    def test_unknown_options_and_unsafe_staging_destinations_fail_before_writes(self) -> None:
        before = files(self.home)
        for arguments in (('--unknown',), ('--stage', str(self.home)), ('--stage', str(self.source)),
                          ('--stage', str(self.source / 'nested-output'))):
            with self.subTest(arguments=arguments):
                result = self.sync(*arguments)
                self.assertNotEqual(0, result.returncode, result.stdout)
                self.assertEqual(before, files(self.home))

    def test_project_setup_and_refresh_lists_include_finalization_context(self) -> None:
        project = self.home / 'projects/product'
        sync = ['bash', str(self.source / 'scripts/sync.sh'), '--from', str(self.source)]
        setup = ['bash', str(self.source / 'scripts/setup-new-project.sh')]
        (self.source / 'scripts/install-hooks.sh').unlink()
        skills = (
            ('finalization', self.source / 'workflows/finalization.md'),
            ('rule-bootstrap-finalization', self.source / 'rules/bootstrap-finalization.md'),
        )
        for command in (sync, setup, sync):
            result = subprocess.run(command, cwd=project, env=self.environment, input='2\n',
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            if command is setup:
                for name, source in skills:
                    link = project / '.claude/skills' / name
                    self.assertTrue(link.is_symlink())
                    self.assertEqual(source.read_bytes(), (link / 'SKILL.md').read_bytes())
                    link.unlink()
        for name, source in skills:
            link = project / '.claude/skills' / name
            self.assertTrue(link.is_symlink())
            self.assertEqual(source.read_bytes(), (link / 'SKILL.md').read_bytes())


if __name__ == '__main__':
    if sys.argv[1:] == [FIXTURE.WORKER_OPTION]:
        FIXTURE.serve_tests()
        raise SystemExit
    # The reused fixture also owns its separate evidence suite; run only this suite's tests.
    suite = unittest.TestSuite()
    selected = sys.argv[1:]
    for case in (SafetyChecks, StagingChecks):
        for name in sorted(case.__dict__):
            if name.startswith('test_') and (not selected or name in selected or case.__name__ in selected):
                suite.addTest(case(name))
    result = FIXTURE.SuiteRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
