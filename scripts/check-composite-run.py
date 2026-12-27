#!/usr/bin/env python3
"""Run offline composite delivery checks with python3 scripts/check-composite-run.py."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import hashlib
import json
import os
import runpy
import shutil
import subprocess
import tempfile
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))


class CompositeExamples(unittest.TestCase):
    """Check the golden assertion interface independently of branch cleanup."""

    def history(self, tracked=True):
        seed, parser, first, record, formatter, last = (f'{n:040x}' for n in range(6))
        base = record if tracked else first
        task = '.ai/tasks/todo/money'
        commits = []

        def add(sha, parents, subject, *paths):
            commits.append(dict(sha=sha, parents=parents, subject=subject, changed_paths=list(paths)))

        add(seed, [], 'seed: Initial project')
        add(parser, [seed], 'feat: Parse', 'parse.py')
        add(first, [seed, parser], "Merge branch 'feat/parse' into feat/money", 'parse.py')
        if tracked:
            add(record, [first], 'docs: Record acceptance', task + '/state.md')
        add(formatter, [base], 'feat: Format', 'format.py')
        add(last, [base, formatter], "Merge branch 'feat/format' into feat/money", 'format.py')
        return dict(
            branch_model='per-composite', plan_order=['unit', 'parser', 'formatter'],
            task_directory=task, refs={'refs/heads/main': seed, 'refs/heads/feat/money': last},
            commits=commits, head=last,
            composites={'unit': dict(branch='feat/money', base_branch='main', base_commit=seed,
                                     children='parser, formatter',
                                     commits=', '.join([first, record, last] if tracked else [first, last]))},
            leaves={
                'parser': dict(branch='feat/parse', base_branch='feat/money', base_commit=seed,
                               commits=parser, merge_commit=first, target_files='parse.py', pr='none', test_names=[], test_nodes={}),
                'formatter': dict(branch='feat/format', base_branch='feat/money', base_commit=base,
                                  commits=formatter, merge_commit=last, target_files='format.py', pr='none', test_names=[], test_nodes={}),
            },
        )

    def check_history(self, facts, stack='passed', order='passed'):
        from golden_semantics import ExtractedFacts, evaluate_assertions

        case = dict(dependency_chain=['parse.py', 'format.py'], pinned_tests=[])
        workflow = dict(commits=True, entry='spec-run', expect_flow='full')
        with tempfile.TemporaryDirectory() as directory:
            checks = evaluate_assertions(Path(directory), Path(directory), case, workflow,
                                         pytest_available=False, normalize_path=str, extraction=ExtractedFacts(facts))
        for identifier, expected in [('SA-10', stack), ('SA-11', order)]:
            self.assertEqual(checks[identifier]['status'], expected, checks[identifier])

    def test_tracked_sibling_base(self):
        self.check_history(self.history())
        for path in ['product.py', '.ai/tasks/todo/other/state.md']:
            facts = self.history()
            facts['commits'][3]['changed_paths'].append(path)
            self.check_history(facts, stack='failed')
        facts = self.history()
        facts['leaves']['formatter']['base_commit'] = facts['refs']['refs/heads/main']
        self.check_history(facts, stack='failed', order='failed')

    def test_permanent_merge_evidence(self):
        for mutation in ['subject', 'missing', 'ref', 'published', 'detached']:
            with self.subTest(mutation=mutation):
                facts = self.history(tracked=False)
                first = facts['commits'][2]['sha']
                if mutation == 'subject':
                    facts['commits'][2]['subject'] = "Merge branch 'feat/other' into feat/money"
                elif mutation == 'missing':
                    facts['composites']['unit']['commits'] = facts['head']
                elif mutation == 'ref':
                    facts['refs']['refs/heads/feat/money'] = first
                elif mutation == 'published':
                    facts['leaves']['parser']['pr'] = 'https://github.com/example/money/pull/1'
                else:
                    facts['commits'][3]['parents'] = [facts['refs']['refs/heads/main']]
                self.check_history(facts, stack='failed')

    def test_permanent_leaf_follows_first_parent(self):
        for mutation in ['second-parent', 'omitted-commit']:
            with self.subTest(mutation=mutation):
                facts = self.history()
                base = facts['head']
                intermediate, tip = (f'{n:040x}' for n in (6, 7))
                facts['leaves']['formatter']['target_files'] = 'internal.py'
                facts['plan_order'].append('display')
                facts['leaves']['display'] = dict(
                    branch='feat/display', base_branch='feat/money', base_commit=base, commits=tip,
                    target_files='format.py', pr='none', test_names=[], test_nodes={},
                )
                facts['refs']['refs/heads/feat/display'] = facts['head'] = tip
                parents = [facts['refs']['refs/heads/main'], base]
                if mutation == 'omitted-commit':
                    facts['commits'].append(dict(sha=intermediate, parents=[base], subject='feat: Render',
                                                 changed_paths=['render.py']))
                    parents = [intermediate]
                facts['commits'].append(dict(sha=tip, parents=parents, subject='feat: Display',
                                             changed_paths=['format.py']))
                self.check_history(facts, stack='failed', order='failed')
                facts['commits'][-1]['parents'] = [base]
                self.check_history(facts)

    def test_local_replay_publication_guidance(self):
        guide = (SCRIPTS.parent / 'docs/SPEC-RUN-QUICKSTART.md').read_text()
        self.assertIn('replay-publication-not-authorized', guide)
        self.assertIn('local-only', guide)

    def test_reviewed_composite_histories(self):
        expected = SCRIPTS.parent / 'tests/expected/composite/spec-run'
        projections = [json.loads(path.read_text()) for path in expected.rglob('projection.json')]
        by_model = {item['branch_model']: item for item in projections}
        self.assertEqual(set(by_model), {'per-leaf', 'per-composite'})
        commits = by_model['per-composite']['commits']
        first, last = [item for item in commits if len(item['parents']) == 2]
        record, = [item for item in commits if item['id'] == last['parents'][0]]
        self.assertEqual(record['parents'], [first['id']])
        self.assertTrue(record['paths'] and all(path.startswith('.ai/tasks/') for path in record['paths']))

    def test_operator_guidance(self):
        root = SCRIPTS.parent
        for path in ['docs/USAGE.md', 'docs/PIPELINE.md', 'docs/SPEC-RUN-QUICKSTART.md',
                     '.ai/principles/domain.md', 'scripts/README.md']:
            with self.subTest(path=path):
                body = (root / path).read_text()
                required = ['per-composite', 'per-leaf']
                if path == 'scripts/README.md':
                    required.extend(['composite_run.py', 'validate --journal', 'reconcile --journal',
                                     'post-merge-commands --plan', 'check-composite-run.py',
                                     'check-composite-branch-model.sh'])
                self.assertEqual([word for word in required if word not in body], [])


class LegacyReader(unittest.TestCase):
    """Preservation witness recorded before changing delivery readers."""

    def test_leaf_stack_retains_open_candidates_and_integrated_cleanup(self) -> None:
        fixture = runpy.run_path(str(SCRIPTS / 'check-finalization-workflow.py'))['WorkflowBehavior']()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        repo = fixture.repo
        fixture.git(repo, 'checkout', '-b', 'feat/next', fixture.tip)
        (repo / 'next').write_text('second product\n')
        fixture.git(repo, 'add', 'next')
        fixture.git(repo, 'commit', '-m', 'feat: deliver next product')
        tip = fixture.git(repo, 'rev-parse', 'HEAD')
        remote = repo / '.git/origin.git'
        fixture.git(repo, 'init', '--bare', '-b', 'main', str(remote))
        fixture.git(repo, 'remote', 'add', 'origin', str(remote))
        fixture.git(repo, 'push', 'origin', 'main', 'feat/delivery', 'feat/next')
        first, second = fixture.STACK_PULL_REQUESTS[:2]
        fixture.write_state(extra=f'''  pr: {first}
[composite] T-02 | Bundle | rollup: done | integration-validation: complete
  children: T-02a
  blocker: none
  notes: integration validation passed
T-02a | Next | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  target_files: next
  blocker: none
  branch: feat/next
  base_branch: feat/delivery
  base_commit: {fixture.tip}
  commits: {tip}
  pr: {second}
''')
        with (fixture.task / 'plan.md').open('a') as stream:
            stream.write('| T-02 | Bundle | T-01 | reviewed |\n| T-02a | Next | — | reviewed |\n')
        fixture.record_verification(tip)
        import finalization_evidence as reader
        path = fixture.task / 'state.md'
        state = path.read_text()
        items = {item['id']: item for item in reader.blocks(state)}
        binding, _ = reader.composite_subject(repo, fixture.task, state, items['T-02'], items, set())
        state = state.replace('integration validation passed', binding)
        variants = (state, state.replace('flow: full', 'flow: full\nbranch_model: per-leaf'))
        tips = {'feat/delivery': fixture.tip, 'feat/next': tip}
        fixture.put_evidence(pull_requests=[fixture.stack_receipt(i, sha, None, 'OPEN')
                                            for i, sha in enumerate(tips.values())])
        for variant in variants:
            path.write_text(variant)
            result = fixture.call('pre-review')
            self.assertEqual('ready', result['status'], result.get('failures'))
            self.assertEqual(list(zip(tips, (first, second))),
                             [(c['branch'], c['pr']) for c in result['repositories'][0]['candidates']])

        fixture.git(repo, 'checkout', 'main')
        merge = fixture.integrate(tip)
        fixture.git(repo, 'push', 'origin', 'main')
        merged = [fixture.stack_receipt(i, sha, merge) for i, sha in enumerate(tips.values())]
        plans = []
        for variant in variants:
            path.write_text(variant)
            fixture.put_evidence(pull_requests=merged, attestations=[fixture.final_verification_receipt()])
            result = fixture.call()
            self.assertEqual('ready', result['status'], result.get('failures'))
            plans.append(result['actions'])
        self.assertEqual(plans[0], plans[1])
        self.assertEqual([(kind, branch, sha) for kind in ('remote-delete', 'local-delete')
                          for branch, sha in tips.items()],
                         [(a['kind'], a['branch'], a['expected_tip']) for a in plans[0]])


class PermanentDelivery(unittest.TestCase):
    """Two permanent branches, two independently committed temporary children."""

    def setUp(self) -> None:
        import finalization_evidence as reader
        f = self.fixture = runpy.run_path(str(SCRIPTS / 'check-finalization-workflow.py'))['WorkflowBehavior']()
        f.setUp()
        self.addCleanup(f.doCleanups)
        git = self.git = lambda *args: f.git(f.repo, *args)
        git('checkout', '-b', 'feat/next', f.tip)
        if self._testMethodName.startswith('test_replay'):
            # The inherited fixture already integrated the first branch with a merge.
            git('update-ref', 'refs/heads/main', f.base, git('rev-parse', 'main'))
        self.merges, self.tips = [], []
        children = ''
        for name in ('a', 'b'):
            base = git('rev-parse', 'HEAD')
            git('checkout', '--detach')
            commits = []
            for file, kind in [('test-' + name, 'test'), (name, 'feat')]:
                (f.repo / file).write_text(file + '\n')
                git('add', file)
                git('commit', '-m', kind + ': deliver ' + name)
                commits.append(git('rev-parse', 'HEAD'))
            self.tips.append(commits[-1])
            git('checkout', 'feat/next')
            git('merge', '--no-ff', commits[-1], '-m', 'merge: accept ' + name)
            self.merges.append(git('rev-parse', 'HEAD'))
            children += f'''T-02{name} | Child | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  target_files: {name}, test-{name}
  blocker: none
  branch: feat/{name}
  base_branch: feat/next
  base_commit: {base}
  commits: {', '.join(commits)}
  merge_base: {base}
  merge_commit: {self.merges[-1]}
  pr: none
'''
        first, second = f.STACK_PULL_REQUESTS[:2]
        f.write_state(extra=f'''  pr: {first}
[composite] T-02 | Bundle | rollup: done | integration-validation: complete
  children: T-02a, T-02b
  blocker: none
  notes: integration validation passed
  branch: feat/next
  base_branch: feat/delivery
  base_commit: {f.tip}
  commits: {', '.join(self.merges)}
  validated_tip: {self.merges[-1]}
  pr: {second}
''' + children)
        with (f.task / 'plan.md').open('a') as stream:
            stream.write('| T-02 | Bundle | T-01 | reviewed |\n| T-02a | A | — | reviewed |\n'
                         '| T-02b | B | T-02a | reviewed |\n')
        f.record_verification(self.merges[-1])
        self.path = f.task / 'state.md'
        state = self.path.read_text().replace('flow: full', 'flow: full\nbranch_model: per-composite')
        items = {item['id']: item for item in reader.blocks(state)}
        binding, _ = reader.composite_subject(f.repo, f.task, state, items['T-02'], items, set())
        self.state = state.replace('integration validation passed', binding)
        self.path.write_text(self.state)
        remote = f.repo / '.git/origin.git'
        git('init', '--bare', '-b', 'main', str(remote))
        git('remote', 'add', 'origin', str(remote))
        git('push', 'origin', 'main', 'feat/delivery', 'feat/next')
        self.heads = {'feat/delivery': f.tip, 'feat/next': self.merges[-1]}
        self.open = [f.stack_receipt(i, sha, None, 'OPEN') for i, sha in enumerate(self.heads.values())]
        f.put_evidence(pull_requests=self.open)

    def ready(self, command='pre-review'):
        result = self.fixture.call(command)
        self.assertEqual('ready', result['status'], result.get('failures'))
        return result

    def test_finalization_requires_verified_retarget(self):
        f, git = self.fixture, self.git
        ready = self.ready()
        git('checkout', 'main')
        first = git('rev-parse', 'HEAD')
        merged = f.integrate(self.merges[-1])
        git('push', 'origin', 'main')
        pulls = [f.stack_receipt(0, f.tip, first),
                 dict(f.stack_receipt(1, self.merges[-1], merged), base_ref='main')]
        identity = dict(base='main', origin='fixture-org/product', repository_id=123,
                        spec=f.spec.relative_to(f.root).as_posix())
        key = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        path = f.repo / '.git/orchestrail-delivery' / (key + '.json')
        path.parent.mkdir(exist_ok=True)
        stack = []
        dev = dict(task=str(f.task), readiness=ready, stack=stack)
        receipts = [dict(stage='development', evidence=dev)]
        for i, live in enumerate(pulls):
            head, branch = live['head_sha'], live['head_ref']
            previous = self.open[i]['base_ref']
            original = dict(number=201+i, branch=branch, base=previous, head=head, draft=False,
                            repository=identity['origin'], state='open', merge_commit=None, merged_at=None)
            stack.append(dict(pull=original, target='main'))
            retarget = dict(original, base='main')
            del retarget['merge_commit'], retarget['merged_at']
            intent = dict(original_base=previous, destination='main', number=201+i, head=head,
                          expected_tree=git('rev-parse', live['merge_commit'] + '^{tree}'),
                          target_tip=first if i else f.base)
            if i:
                intent['retarget'] = retarget
            result = dict(original, state='merged', base='main', merge_commit=live['merge_commit'],
                          accepted_target=live['merge_commit'], merged_at=live['merged_at'],
                          retarget=retarget if i else None)
            receipts.append(dict(stage='integration', intent=intent, evidence=result))
        record = dict(schema_version=1, identity=identity, root=str(f.root), stage='finalization',
                      receipts=receipts, pending_provider_effects=[])
        f.put_evidence(pull_requests=pulls, attestations=[f.final_verification_receipt()])

        def refused():
            outcome = f.call('inspect')
            self.assertEqual('blocked', outcome['status'])
            self.assertFalse(outcome.get('actions'))

        refused()
        for obj, field, bad in [(stack[0]['pull'], 'number', 999), (receipts[1]['evidence'], 'head', f.base),
                                (dev, 'task', 'another'), (original, 'base', 'feat/unrelated'),
                                (intent, 'retarget', None), (result, 'retarget', None),
                                (intent, 'target_tip', f.base), (intent, 'expected_tree', first),
                                (result, 'head', f.tip), (result, 'merge_commit', first),
                                (retarget, 'number', 999), (result, 'state', 'open')]:
            old, obj[field] = obj[field], bad
            path.write_text(json.dumps(record))
            refused()
            obj[field] = old
        path.write_text(json.dumps(record))
        verified = self.ready('inspect')['repositories'][0]['candidates'][1]
        self.assertEqual('feat/delivery', verified['base_branch'])
        self.assertEqual('main', verified['pr_receipt']['base_ref'])

    def test_permanent_readiness_and_cleanup(self) -> None:
        f = self.fixture
        for retained in (False, True):
            if retained:
                self.git('branch', 'feat/a', self.tips[0])
            candidates = self.ready()['repositories'][0]['candidates']
            self.assertEqual(list(zip(self.heads, f.STACK_PULL_REQUESTS[:2])),
                             [(c['branch'], c['pr']) for c in candidates])
            self.assertEqual(self.merges, candidates[1]['original_commits'])
            self.assertEqual(['T-02a', 'T-02b'], [m['leaf'] for m in candidates[1]['members']])
        self.git('checkout', 'main')
        merge = f.integrate(self.merges[-1])
        self.git('push', 'origin', 'main')
        merged = [f.stack_receipt(i, sha, merge) for i, sha in enumerate(self.heads.values())]
        for command, pulls, attestations in [('inspect', merged, [f.final_verification_receipt()]),
                                             ('pre-review', self.open, [])]:
            f.put_evidence(pull_requests=pulls, attestations=attestations)
            if command == 'inspect':
                self.assertEqual([(kind, branch) for kind in ('remote-delete', 'local-delete')
                                  for branch in self.heads],
                                 [(a['kind'], a['branch']) for a in self.ready(command)['actions']])
            for old, new in [(self.merges[0] + ', ', ''), (self.tips[0], self.tips[1]),
                             ('validated_tip: ' + self.merges[-1], 'validated_tip: ' + self.merges[0]),
                             ('pr: none', 'pr: ' + f.STACK_PULL_REQUESTS[2])]:
                self.path.write_text(self.state.replace(old, new, 1))
                result = f.call(command)
                self.assertEqual('blocked', result['status'], (command, old))
                self.assertFalse(result.get('actions'))
            self.path.write_text(self.state)
            for changed, heads in [({'head_sha': f.tip}, []), ({'base_ref': 'feat/unrelated'}, []),
                                   ({}, [dict(repository='.', branch='feat/a', head_sha=self.tips[0])])]:
                f.put_evidence(pull_requests=[pulls[0], dict(pulls[1], **changed)],
                               attestations=attestations, delivery_heads=heads)
                result = f.call(command)
                self.assertEqual('blocked', result['status'], (command, changed, heads))
                self.assertFalse(result.get('actions'))

    def test_leaf_after_composite_uses_permanent_predecessor(self) -> None:
        f = self.fixture
        self.git('checkout', '-b', 'feat/third', self.merges[-1])
        (f.repo / 'consumer').write_text('uses both children\n')
        self.git('add', 'consumer')
        self.git('commit', '-m', 'feat: use combined changes')
        tip = self.git('rev-parse', 'HEAD')
        self.git('push', 'origin', 'feat/third')
        with (f.task / 'plan.md').open('a') as stream:
            stream.write('| T-03 | Consumer | T-02 | reviewed |\n')
        leaf = f'''T-03 | Consumer | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  target_files: consumer
  blocker: none
  branch: feat/third
  base_branch: feat/next
  base_commit: {self.merges[-1]}
  commits: {tip}
  pr: {f.STACK_PULL_REQUESTS[2]}
'''
        state = self.state.replace('## Solution Design', leaf + '## Solution Design')
        state = state.replace(f'"source_tips": {{".": "{self.merges[-1]}"}}', f'"source_tips": {{".": "{tip}"}}')
        self.path.write_text(state)
        f.put_evidence(pull_requests=[*self.open, f.stack_receipt(2, tip, None, 'OPEN')])
        candidates = self.ready()['repositories'][0]['candidates']
        self.assertEqual(['feat/delivery', 'feat/next', 'feat/third'], [c['branch'] for c in candidates])
        self.assertEqual(self.merges[-1], candidates[-1]['base_commit'])
        self.assertEqual('feat/next', candidates[-1]['pr_receipt']['base_ref'])

        workflow = ' '.join((SCRIPTS.parent / 'workflows/spec-run.md').read_text().split())
        branch = workflow.split('**4.1 Branch.**')[1].split('In multi-repository mode')[0]
        publication = workflow.split('**4.5 Pull request**')[1].split('In multi-repository mode')[0]
        for section, required, conflicting in (
            (branch, "the verified tip of the preceding permanent unit", "the previous reviewed leaf's tip"),
            (publication, "the preceding permanent unit's branch", "base = the previous subtask's branch"),
        ):
            with self.subTest(required=required):
                self.assertIn(required, section)
                self.assertIn('the configured base for the first unit', section)
                self.assertNotIn(conflicting, section)
                self.assertNotIn('for T-01', section)

    def test_predecessor_metadata(self) -> None:
        f = self.fixture
        self.git('checkout', 'feat/delivery')
        self.git('add', '-f', str(f.task / 'state-archive.md'))
        self.git('commit', '-m', 'docs: retain review history')
        metadata = self.git('rev-parse', 'HEAD')
        self.git('push', 'origin', 'feat/delivery')
        f.put_evidence(pull_requests=[dict(self.open[0], head_sha=metadata), self.open[1]],
                       delivery_heads=[dict(repository='.', branch='feat/delivery', head_sha=metadata)])
        self.ready()
        unrelated = self.git('commit-tree', 'HEAD^{tree}', '-m', 'feat: unrelated root')
        self.path.write_text(self.state.replace('base_commit: ' + f.tip, 'base_commit: ' + unrelated, 1))
        self.assertEqual('blocked', f.call('pre-review')['status'])
        (f.repo / 'new').write_text('later product\n')
        self.git('add', 'new')
        self.git('commit', '-m', 'feat: extend delivery')
        later = self.git('rev-parse', 'HEAD')
        self.git('push', 'origin', 'feat/delivery')
        self.path.write_text(self.state.replace(f.tip + ' feat: deliver product',
                                                ', '.join((f.tip, metadata, later))))
        f.put_evidence(pull_requests=[dict(self.open[0], head_sha=later), self.open[1]])
        self.assertEqual('blocked', f.call('pre-review')['status'])

    def test_replay_metadata_successor(self) -> None:
        import finalization_evidence as reader
        from inspect import signature
        f = self.fixture
        self.git('checkout', 'feat/delivery')
        self.git('add', '-f', str(f.task / 'state-archive.md'))
        self.git('commit', '-m', 'docs: retain review history')
        metadata = self.git('rev-parse', 'HEAD')
        heads = [dict(repository='.', branch='feat/delivery', head_sha=metadata)]
        evidence = dict(delivery_heads=heads)
        args = [evidence] if 'evidence' in signature(reader.replay_preflight).parameters else []
        try:
            self.assertEqual(list(self.heads), reader.replay_preflight(f.repo, f.task, *args))
        except reader.Refusal as error:
            self.fail(f'Verified metadata successor rejected: {error}')
        with self.assertRaises(reader.Refusal):
            reader.replay_preflight(f.repo, f.task)
        heads[0]['head_sha'] = self.tips[0]
        with self.assertRaises(reader.Refusal):
            reader.replay_preflight(f.repo, f.task, evidence)

    def test_replay_drift(self) -> None:
        import finalization_evidence as reader
        base, tip = self.replay()
        f, branch, old = self.fixture, 'feat/next', self.merges[-1]
        row = dict(original_tip=old, original_base_commit=f.tip, replayed_tip=tip, expected_remote_tip=old,
                   pr_url=self.open[1]['url'], planned_base='main', prior_base='feat/delivery',
                   publication_stage='push-intent', integration_binding=self.row['integration_binding'])
        journal = dict(schema_version=1, task_path=str(f.task), repository_common_dir=str(f.repo / '.git'),
                       order=[branch], branches={branch: row}, target=dict(branch='main', sha=base),
                       publication_authorized=True)
        live = dict(self.open[1], draft=True)
        def action(remote=old):
            return reader.replay_publication(f.repo, f.task, journal, self.receipt, {branch: remote}, [live])[branch]
        self.assertEqual('push', action())
        with self.subTest(case='contradictory original base'):
            row.update(original_base_commit=tip)
            with self.assertRaises(reader.Refusal):
                action()
        row.update(original_base_commit=f.tip, publication_stage='pushed')
        live.update(head_sha=tip, base_ref='feat/unrelated')
        with self.subTest(case='draft retarget drift'), self.assertRaises(reader.Refusal):
            action(tip)
        row.update(publication_stage='push-intent', pr_url=None)
        self.path.write_text(self.current.replace(live['url'], 'none'))
        live.update(head_sha=old, draft=False, base_ref='feat/delivery')
        with self.subTest(case='unrecorded matching head'), self.assertRaises(reader.Refusal):
            action()
        marker = self.row['restack_delivery']
        for sha in (base, f.base):
            wrong = marker.replace(old, sha)
            self.path.write_text(self.current.replace(marker, wrong))
            with self.subTest(case='contradictory old tip', sha=sha), self.assertRaises(reader.Refusal):
                reader.replay_binding(f.repo, f.task, branch, wrong)

    def test_replay_pending_review(self) -> None:
        import finalization_evidence as reader
        self.replay()
        f = self.fixture
        self.path.write_text(self.state)
        before = self.path.read_bytes()
        verify = getattr(reader, 'pending_replay_binding', None)
        self.assertTrue(callable(verify), 'missing pending_replay_binding')
        marker = self.row['restack_delivery']
        self.assertEqual(self.row['integration_binding'],
                         verify(f.repo, f.task, 'feat/next', marker, self.current))
        with self.assertRaises(reader.Refusal):
            verify(f.repo, f.task, 'feat/next', marker, self.current.replace('target_files: b', 'target_files: z'))
        self.assertEqual(before, self.path.read_bytes())

    def test_replay_preflight(self) -> None:
        import finalization_evidence as reader
        f, git = self.fixture, self.git
        preflight = getattr(reader, 'replay_preflight', None)
        self.assertTrue(callable(preflight), 'missing replay_preflight')
        journal = f.repo / '.git/orchestrail-restack'
        journal.mkdir()
        file = journal / (hashlib.sha256(str(f.task).encode()).hexdigest() + '.json')
        self.assertEqual(list(self.heads), preflight(f.repo, f.task))

        def refuse(reason):
            before = git('show-ref'), list(journal.iterdir())
            with self.assertRaisesRegex(reader.Refusal, reason):
                preflight(f.repo, f.task)
            self.assertEqual(before, (git('show-ref'), list(journal.iterdir())))
            self.assertFalse(file.exists())

        for key in ('rebase.rebaseMerges', 'rebase.forkPoint', 'rebase.updateRefs'):
            git('config', key, 'true')
            refuse(key)
            git('config', key, 'false')
        self.path.write_text(self.state.replace('- execution: complete', '- execution: in-progress'))
        refuse('Execution')
        self.path.write_text(self.state.replace('atomic-validation: complete', 'atomic-validation: blocked'))
        refuse('validation')
        (f.repo / 'resolution').write_text('owner-only change\n')
        git('add', 'resolution')
        changed = git('commit-tree', git('write-tree'), '-p', self.merges[0], '-p', self.tips[1],
                      '-m', 'merge: resolve conflict')
        git('update-ref', 'refs/heads/feat/next', changed, self.merges[-1])
        self.path.write_text(self.state.replace(self.merges[-1], changed))
        refuse(changed)

    def replay(self):
        import finalization_evidence as reader
        from datetime import datetime, timezone
        f, git = self.fixture, self.git
        git('checkout', 'main')
        git('merge', '--squash', f.tip)
        git('commit', '-m', 'feat: integrate predecessor')
        base = git('rev-parse', 'HEAD')
        git('push', 'origin', 'main')
        git('rebase', '--onto', base, f.tip, 'feat/next')
        commits = git('rev-list', '--reverse', base + '..HEAD').splitlines()
        self.assertEqual(4, len(commits))
        tip = commits[-1]
        marker = ' '.join((self.merges[-1], base, tip))
        self.note = ('restack ' + datetime.now(timezone.utc).date().isoformat()
                     + ': merge history linearized; child commit and merge hashes superseded')
        state = self.state.replace('base_branch: feat/delivery', 'base_branch: main', 1)
        state = state.replace('base_commit: ' + f.tip, 'base_commit: ' + base, 1)
        state = state.replace(', '.join(self.merges), ', '.join(commits) + '\n  restack_delivery: ' + marker)
        self.current = state.replace('  pr: none', '  pr: none\n  notes: ' + self.note)
        self.path.write_text(self.current)
        items = {item['id']: item for item in reader.blocks(self.current)}
        binding, _ = reader.composite_subject(f.repo, f.task, self.current, items['T-02'], items, set())
        self.assertNotIn(binding, self.state)
        self.historical = reader.field(items['T-02']['body'], 'notes')
        record = json.loads(self.state.split('verification-record: ')[1].splitlines()[0])
        record.update(source_tips={'.': tip}, observed_at=datetime.now(timezone.utc).isoformat())
        record['commands'][0]['argv'] = ['git', 'show', tip + ':product']
        self.assertEqual('delivered', git('show', tip + ':product'))
        self.row = dict(branch='feat/next', restack_delivery=marker, integration_binding=binding,
                        verdict='passed', verification=record)
        self.stack = dict(branch='feat/next', base_commit=base, tip=tip)
        self.receipt = dict(task_path=str(f.task), stack=[self.stack], composites=[self.row], task=record,
                            publication_authorized=True)
        self.pulls = [f.stack_receipt(0, f.tip, base),
                      dict(f.stack_receipt(1, tip, None, 'OPEN'), base_ref='main')]
        return base, tip

    def test_replay_pruned_metadata_successor(self) -> None:
        import finalization_evidence as reader
        self.replay()
        f, git = self.fixture, self.git
        merge = self.merges[-1]
        old = git('commit-tree', merge + '^{tree}', '-p', merge, '-m', 'chore: update task records')
        original = self.row['restack_delivery']
        marker = original.replace(merge, old)
        self.path.write_text(self.current.replace(original, marker))
        expected = self.row['integration_binding']
        self.assertEqual(expected, reader.replay_binding(f.repo, f.task, 'feat/next', marker))
        git('update-ref', '-d', 'refs/remotes/origin/feat/next', merge)
        git('reflog', 'expire', '--expire=now', '--all')
        git('gc', '--prune=now')
        remaining = git('cat-file', '--batch-all-objects', '--batch-check')
        for historical in (old, merge):
            self.assertNotIn(historical, remaining)
        try:
            self.assertEqual(expected, reader.replay_binding(f.repo, f.task, 'feat/next', marker))
        except reader.Refusal as error:
            self.fail(f'Pruned metadata successor blocked local recovery: {error}')

    def test_replay_pruned_metadata_with_retained_merge(self) -> None:
        import finalization_evidence as reader
        self.replay()
        f, git = self.fixture, self.git
        merge = self.merges[-1]
        old = git('commit-tree', merge + '^{tree}', '-p', merge, '-m', 'chore: update task records')
        original = self.row['restack_delivery']
        marker = original.replace(merge, old)
        self.path.write_text(self.current.replace(original, marker))
        expected = self.row['integration_binding']
        self.assertEqual(expected, reader.replay_binding(f.repo, f.task, 'feat/next', marker))
        git('reflog', 'expire', '--expire=now', '--all')
        git('gc', '--prune=now')
        self.assertEqual(merge, git('rev-parse', 'refs/remotes/origin/feat/next^{commit}'))
        self.assertNotIn(old, git('cat-file', '--batch-all-objects', '--batch-check'))
        try:
            self.assertEqual(expected, reader.replay_binding(f.repo, f.task, 'feat/next', marker))
        except reader.Refusal as error:
            self.fail(f'Retained reviewed merge blocked local recovery: {error}')

    def test_replay_without_journal(self) -> None:
        import finalization_evidence as reader
        self.replay()
        f = self.fixture
        verify = getattr(reader, 'replay_binding', None)
        self.assertTrue(callable(verify), 'missing replay_binding')
        before = self.git('ls-remote', 'origin'), self.path.read_bytes()
        marker = self.row['restack_delivery']
        self.assertEqual(self.row['integration_binding'], verify(f.repo, f.task, 'feat/next', marker))
        with self.assertRaises(reader.Refusal):
            verify(f.repo, f.task, 'feat/next', marker.replace(self.stack['base_commit'], f.tip))
        self.assertEqual(before, (self.git('ls-remote', 'origin'), self.path.read_bytes()))

    def test_replay_publication_recovery(self) -> None:
        import finalization_evidence as reader
        base, tip = self.replay()
        f = self.fixture
        plan = getattr(reader, 'replay_publication', None)
        self.assertTrue(callable(plan), 'missing replay_publication')
        branch = 'feat/next'
        old = self.merges[-1]
        row = dict(original_tip=old, original_base_commit=f.tip, replayed_tip=tip, expected_remote_tip=old,
                   pr_url=self.open[1]['url'], planned_base='main', publication_stage='pending',
                   integration_binding=self.row['integration_binding'])
        journal = dict(schema_version=1, task_path=str(f.task), repository_common_dir=str(f.repo / '.git'),
                       order=[branch], branches={branch: row}, target=dict(branch='main', sha=base),
                       publication_authorized=True)
        live = dict(self.open[1], draft=False, base_ref='main')

        def action(remote=old, receipt=self.receipt):
            return plan(f.repo, f.task, journal, receipt, {branch: remote}, [live])[branch]

        for invalid in (None, dict(self.receipt, task=dict(self.receipt['task'], source_tips={'.': old})),
                        dict(self.receipt, composites=[dict(self.row, verdict='failed')]),
                        dict(self.receipt, stack=[dict(self.stack, base_commit=f.tip)])):
            with self.assertRaisesRegex(reader.Refusal, 'replay-verification-required'):
                action(receipt=invalid)
        self.assertEqual('push-intent', action())
        live.update(base_ref='feat/delivery')
        with self.assertRaisesRegex(reader.Refusal, 'ready-pr-base-change'):
            action()
        live.update(draft=True)
        self.assertEqual('push-intent', action())
        row.update(publication_stage='push-intent')
        self.assertEqual('push', action())
        with self.assertRaises(reader.Refusal):
            action(f.tip)
        self.assertEqual('pushed', action(tip))
        row.update(publication_stage='pushed')
        live.update(head_sha=tip)
        self.assertEqual('retarget', action(tip))
        live.update(base_ref='main')
        self.assertEqual('complete', action(tip))
        self.assertTrue(live['draft'])
        with self.assertRaisesRegex(reader.Refusal, 'replay-publication-not-authorized'):
            plan(f.repo, f.task, None, dict(self.receipt, publication_authorized=False), {}, [])

    def test_replayed_delivery(self) -> None:
        f, git = self.fixture, self.git
        base, tip = self.replay()
        git('push', '--force-with-lease=refs/heads/feat/next:' + self.merges[-1], 'origin', 'feat/next')
        git('checkout', 'main')
        git('reflog', 'expire', '--expire=now', '--all')
        git('gc', '--prune=now')
        self.assertNotIn(self.merges[-1], git('cat-file', '--batch-all-objects', '--batch-check'))
        for command in ('pre-review', 'inspect'):
            kwargs = {}
            if command == 'inspect':
                merged = f.integrate(tip)
                git('push', 'origin', 'main')
                self.pulls[1] = dict(f.stack_receipt(1, tip, merged), base_ref='main')
                kwargs['attestations'] = [f.final_verification_receipt()]
            f.put_evidence(pull_requests=self.pulls, replay_verification=self.receipt, **kwargs)
            result = self.ready(command)
            if command == 'pre-review':
                self.assertEqual(['feat/next'], [c['branch'] for c in result['repositories'][0]['candidates']])
                self.assertEqual({'.': tip}, result['checked_source_tips'])
            else:
                self.assertEqual(set(self.heads), {action['branch'] for action in result['actions']})
            for invalid in [None, dict(self.receipt, stack=[dict(self.stack, base_commit=f.tip)]),
                            dict(self.receipt, composites=[dict(self.row, integration_binding=self.historical)]),
                            dict(self.receipt, task=dict(self.receipt['task'], source_tips={'.': base})),
                            dict(self.receipt, composites=[dict(self.row, verdict='failed')])]:
                f.put_evidence(pull_requests=self.pulls, replay_verification=invalid, **kwargs)
                self.assertEqual('blocked', f.call(command)['status'], invalid)
            f.put_evidence(pull_requests=self.pulls, replay_verification=self.receipt, **kwargs)
            for before, after in [(self.note, ''), ('T-02a, T-02b', 'T-02a'),
                                  (self.row['restack_delivery'], 'none'), ('target_files: b', 'target_files: c')]:
                self.path.write_text(self.current.replace(before, after, 1))
                refusal = f.call(command)
                self.assertEqual('blocked', refusal['status'], before)
                self.assertFalse(refusal.get('actions'))
            self.path.write_text(self.current)
            f.put_evidence(pull_requests=[dict(self.pulls[0], head_sha=tip), self.pulls[1]],
                           replay_verification=self.receipt, **kwargs)
            self.assertEqual('blocked', f.call(command)['status'])

    def test_owned_testing_membership(self) -> None:
        from delivery_git import Pull, freeze
        from dataclasses import asdict
        from delivery_state import Blocked, record_digest
        from testing_candidate import prerequisites, prefix
        f = self.fixture
        stack = freeze(f.repo, 'fixture-org/product', 'main', [
            (Pull('fixture-org/product', 201 + i, row['base_ref'], row['head_ref'],
                  row['head_sha'], 'open', False), point)
            for i, (row, point) in enumerate(zip(self.open, [f.base, f.tip]))])
        members = [{'leaf': 'T-02a'}, {'leaf': 'T-02b'}]
        candidates = [dict(branch='feat/delivery', members=[{'leaf': 'T-01'}]),
                      dict(branch='feat/next', members=members)]
        readiness = dict(repositories=[dict(candidates=candidates)])
        try:
            positions = prerequisites(f.task, readiness, stack)
        except Blocked as error:
            self.fail(str(error))
        self.assertEqual({'T-01': [0], 'T-02': [1], 'T-02a': [1], 'T-02b': [1]}, positions)
        entries = list(map(asdict, stack))
        inventory = dict(evidence=dict.fromkeys(positions), stack=record_digest(dict(entries=entries)))
        entries[1]['pull']['head'] = self.merges[0]
        record = dict(testing_inventory=inventory, testing_methods=dict.fromkeys(positions),
                      receipts=[dict(stage='development', evidence=dict(stack=entries))])
        with self.assertRaisesRegex(Blocked, 'accepted stack'):
            prefix(None, record, None)
        for invalid in (members[:1], members + members[:1], None):
            if invalid is None:
                del candidates[1]['members']
            else:
                candidates[1]['members'] = invalid
            with self.assertRaises(Blocked):
                prerequisites(f.task, readiness, stack)


class StackOrder(unittest.TestCase):
    PLAN = """## Subtasks
| ID | Type | Depends On | Status |
|----|------|------------|--------|
| T-01 | composite | T-03 | pending |
| T-01a | leaf | T-01b | pending |
| T-01b | leaf | — | pending |
| T-02 | leaf | T-01 | pending |
| T-03 | leaf | — | pending |
| T-04 | leaf | — | pending |

## Execution Strategy
T-02 → T-01 → T-04 → T-03
"""
    STATE = """flow: full
## Subtask Progress
[composite] T-01 | Bundle | rollup: not-started | integration-validation: not-started
  children: T-01a, T-01b
T-01a | Client | atomic-tests: not-started
T-01b | Server | atomic-tests: not-started
T-02 | Consumer | atomic-tests: not-started
T-03 | Foundation | atomic-tests: not-started
T-04 | Independent | atomic-tests: not-started
"""
    CYCLE = PLAN.replace('T-02 | leaf | T-01', 'T-02 | leaf | T-01b').replace(
        'T-01a | leaf | T-01b', 'T-01a | leaf | T-02')

    def setUp(self) -> None:
        self.assertTrue((SCRIPTS / 'composite_stack.py').is_file(), 'Missing permanent stack resolver')
        from composite_stack import resolve_stack
        self.resolve = resolve_stack

    def pinned(self, model: str) -> str:
        return self.STATE.replace('flow: full', f'flow: full\nbranch_model: {model}')

    def test_projected_and_internal_order(self) -> None:
        stack = self.resolve(self.PLAN, self.STATE)
        self.assertEqual('per-composite', stack.model)
        self.assertEqual(('T-04', 'T-03', 'T-01', 'T-02'), stack.order)
        self.assertEqual(('T-01b', 'T-01a'), stack.members['T-01'])
        self.assertEqual({'T-01a': 'T-01', 'T-01b': 'T-01', 'T-02': 'T-02',
                          'T-03': 'T-03', 'T-04': 'T-04'}, stack.owners)
        unranked = self.resolve(self.PLAN.partition('## Execution Strategy')[0], self.STATE)
        self.assertEqual(('T-03', 'T-01', 'T-02', 'T-04'), unranked.order)

    def test_legacy_and_multi_repository_selection(self) -> None:
        started = self.STATE.replace('T-02 |', '  branch: feat/server\nT-02 |')
        for stack in (self.resolve(self.PLAN, started), self.resolve(self.PLAN, self.pinned('per-leaf')),
                      self.resolve(self.PLAN, self.STATE, multi_repo=True)):
            self.assertEqual('per-leaf', stack.model)
            self.assertEqual(('T-04', 'T-03', 'T-01b', 'T-01a', 'T-02'), stack.order)
        for model in ('unknown', '', 'per-leaf\nbranch_model: per-leaf'):
            with self.assertRaisesRegex(ValueError, 'branch_model'):
                self.resolve(self.PLAN, self.pinned(model))
        with self.assertRaisesRegex(ValueError, 'per-composite'):
            self.resolve(self.PLAN, self.pinned('per-composite'), multi_repo=True)

    def test_projection_cycle_fallback_and_refusal(self) -> None:
        stack = self.resolve(self.CYCLE, self.STATE)
        self.assertEqual('per-leaf', stack.model)
        self.assertEqual('unsupported-stack-order', stack.diagnostic)
        self.assertEqual(('T-04', 'T-03', 'T-01b', 'T-02', 'T-01a'), stack.order)
        with self.assertRaisesRegex(ValueError, 'unsupported-stack-order') as stopped:
            self.resolve(self.CYCLE, self.pinned('per-composite'))
        for identifier in ('T-01a', 'T-01b', 'T-02'):
            self.assertIn(identifier, str(stopped.exception))

    def test_invalid_membership_and_leaf_graph_refused(self) -> None:
        for children in ('', 'T-01a', 'T-01a, T-01a', 'T-01, T-01b', 'T-01a, T-99'):
            with self.assertRaisesRegex(ValueError, 'T-01'):
                self.resolve(self.PLAN, self.STATE.replace('T-01a, T-01b', children))
        for plan, state in (
            (self.PLAN.replace('T-01b | leaf', 'T-01b | composite'), self.STATE),
            (self.PLAN, self.STATE.replace('T-01b | Server', 'T-99 | Server')),
            (self.PLAN.replace('T-01b | leaf', 'T-99 | leaf'), self.STATE),
            (self.PLAN.replace('T-01b | leaf | —', 'T-01b | leaf | T-01a'), self.STATE),
            (self.PLAN.replace('composite | T-03', 'composite | T-99'), self.STATE),
        ):
            with self.assertRaises(ValueError):
                self.resolve(plan, state)


    def started_units(self) -> str:
        state = self.pinned('per-composite')
        return state.replace('T-04 |', '  branch: feat/three\n  base_branch: main\nT-04 |') + (
            '  branch: feat/four\n  base_branch: feat/three\n')

    def started_children(self) -> str:
        base, server, client = ('a' * 40, 'b' * 40, 'c' * 40)
        state = self.started_units()
        state = state.replace('T-01a |', '  branch: feat/bundle\n  base_branch: feat/four\n'
                              f'  base_commit: {base}\n  commits: {server}, {client}\nT-01a |')
        for name, before, after, following in (('client', server, client, 'T-01b'),
                                               ('server', base, server, 'T-02')):
            state = state.replace(f'{following} |', f'  branch: feat/{name}\n  base_branch: feat/bundle\n'
                                  f'  base_commit: {before}\n  merge_base: {before}\n'
                                  f'  merge_commit: {after}\n{following} |')
        return state

    def test_started_units_keep_recorded_predecessor_over_rank(self) -> None:
        stack = self.resolve(self.PLAN, self.started_units())
        self.assertEqual(('T-03', 'T-04', 'T-01', 'T-02'), stack.order)

    def test_started_units_reject_reversed_prerequisite(self) -> None:
        plan = self.PLAN.replace('T-03 | leaf | —', 'T-03 | leaf | T-04')
        with self.assertRaises(ValueError):
            self.resolve(plan, self.started_units())

    def test_started_children_keep_merge_order_over_rank(self) -> None:
        plan = self.PLAN.replace('T-01a | leaf | T-01b', 'T-01a | leaf | —')
        stack = self.resolve(plan, self.started_children())
        self.assertEqual(('T-01b', 'T-01a'), stack.members['T-01'])

    def test_commit_summaries_with_commas_keep_recorded_order(self) -> None:
        plan = self.PLAN.replace('T-01a | leaf | T-01b', 'T-01a | leaf | —')
        for size in (40, 64):
            base, server, client = (letter * size for letter in 'abc')
            with self.subTest(size=size, unit='composite'):
                state = self.started_children()
                for letter in 'abc':
                    state = state.replace(letter * 40, letter * size)
                state = state.replace(f'commits: {server}, {client}',
                                      f'commits: {server} merge: server, its routes, {client} merge: client, its views')
                # Leave the recorded history as the only source of the merge order.
                for before in (base, server):
                    state = state.replace(f'  base_commit: {before}\n  merge_base: {before}\n', '')
                self.assertIn('its views', state)
                self.assertEqual(('T-01b', 'T-01a'), self.resolve(plan, state).members['T-01'])
        from composite_stack import _member_links
        for size in (40, 64):
            first, second = 'b' * size, 'c' * size
            with self.subTest(size=size, unit='leaves'):
                fields = {'T-01': {'commits': f'{"a" * size} test: cover a, b, {first} feat: parse a, b'},
                          'T-02': {'commits': f'{second} feat: format a, b', 'base_commit': first},
                          'T-03': {'commits': 'none'}}
                self.assertEqual({'T-01': set(), 'T-02': {'T-01'}, 'T-03': set()},
                                 _member_links('unit', list(fields), fields, False))

    def test_started_children_reject_reversed_prerequisite(self) -> None:
        plan = self.PLAN.replace('T-01a | leaf | T-01b', 'T-01a | leaf | —')
        with self.assertRaises(ValueError):
            self.resolve(plan.replace('T-01b | leaf | —', 'T-01b | leaf | T-01a'), self.started_children())


class CleanupCompatibility(unittest.TestCase):
    def test_finalization_verifier_interfaces(self) -> None:
        suite = runpy.run_path(str(SCRIPTS / 'check-finalization-safety.py'))
        check = suite['SafetyChecks']('test_generic_verifier_interfaces_are_preserved')
        result = check.run()
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)


class Journal(unittest.TestCase):
    "Drive the public reader between simulated root checkpoints in a private repository."

    stamp = '2026-11-20T10:00:00Z'
    branch = 'feat/bundle'
    record = 'chore: update task records'

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        self.git('init', '-b', 'main')
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.task = self.repo / '.ai/tasks/todo/bundle'
        self.task.mkdir(parents=True)
        self.state = self.task / 'state.md'
        self.path = str(self.state.relative_to(self.repo))
        self.state.write_text('branch_model: per-composite\n## Subtask Progress\n'
                              '[composite] T-01 | Bundle | rollup: in-progress | integration-validation: not-started\n'
                              '  children: T-01a, T-01b\n  blocker: none\n'
                              'T-01a | Client | atomic-tests: green\n  blocker: none\n'
                              'T-01b | Server | atomic-tests: green\n  blocker: none\n')
        (self.repo / 'source').write_text('base\n')
        self.git('add', self.path, 'source')
        self.git('commit', '-m', 'feat: start')
        self.base = self.sha()
        self.unit = dict(id='T-01', branch=self.branch, base_branch='main', base_commit=self.base,
                         tip=self.base, pending_commits=[], children=[])
        common = self.repo / '.git'
        self.doc = dict(schema_version=1, repository_common_dir=str(common), task_path=str(self.task),
                        branch_model='per-composite', commit_intent=None, composites=[self.unit])
        digest = hashlib.sha256(str(self.task).encode()).hexdigest()
        self.file = common / 'orchestrail-composite' / (digest + '.json')
        self.file.parent.mkdir()
        self.owner = common / 'owner.json'

    def git(self, *args: str, status: int = 0) -> str:
        result = subprocess.run(['git', *args], cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(status, result.returncode, result.stderr)
        return result.stdout.decode().strip()

    def sha(self, ref: str = 'HEAD') -> str:
        return self.git('rev-parse', ref)

    def call(self, *args: object, error: str = '') -> dict:
        helper = SCRIPTS / 'composite_run.py'
        self.assertTrue(helper.is_file(), f'Missing composite journal CLI for {args[0]}')
        result = subprocess.run([sys.executable, '-IB', str(helper), *map(str, args)], cwd=self.repo,
                                env=dict(self.env, GIT_DIR='/absent', GIT_WORK_TREE='/absent'),
                                text=True, capture_output=True)
        self.assertEqual(2 if error else 0, result.returncode, result.stderr)
        if error:
            self.assertEqual('', result.stdout)
            self.assertTrue(result.stderr.startswith(f'composite-run: {error}: '), result.stderr)
            return {}
        obj = json.loads(result.stdout)
        self.assertEqual(sorted(obj), list(obj))
        return obj

    def save(self) -> None:
        temp = Path(str(self.file) + '.tmp')
        temp.write_text(json.dumps(self.doc))
        temp.replace(self.file)

    def reconcile(self, *args: object, error: str = '') -> dict:
        return self.call('reconcile', '--journal', self.file, '--repo', self.repo, '--task', self.task,
                         *args, error=error)

    def action(self, expected: str, *args: object, unit: bool = False) -> None:
        self.save()
        before = self.file.read_bytes(), self.git('show-ref')
        result = self.reconcile(*args)
        self.assertEqual(before, (self.file.read_bytes(), self.git('show-ref')))
        self.assertEqual(['T-01'], [r['composite'] for r in result['composites']])
        entries = result['attempts']
        self.assertEqual([(c['id'], c['attempts'][0]['stage']) for c in self.unit['children']],
                         [(r['child'], r['stage']) for r in entries])
        for row in entries:
            self.assertEqual(('T-01', 1), (row['composite'], row['attempt']))
        row = result['composites'][0] if unit else entries[-1]
        self.assertIsInstance(row['detail'], str)
        self.assertEqual(expected, row['action'], result)

    def child(self, suffix: str = 'a') -> dict:
        attempt = dict(attempt=1, branch=self.branch + '--part-' + suffix, base_commit=self.unit['tip'],
                       tip=self.unit['tip'], stage='branched', test_mode='pending', test_command=None,
                       pending_commits=[], untracked_at_dispatch=[], dispatched_at=None, ended_at=None,
                       merge=None, cleanup=None, blocked_reason=None, stop_detail=None, blocker_recorded=False)
        self.unit['children'].append(dict(id='T-01' + suffix, attempts=[attempt]))
        return attempt

    def start(self, suffix: str = 'a') -> dict:
        if not self.unit['children']:
            self.git('switch', '-c', self.branch, self.base)
        a = self.child(suffix)
        self.action('redo-branch')
        self.git('switch', '-c', a['branch'], a['base_commit'])
        self.assertEqual(self.sha(), a['base_commit'])
        self.action('none')
        a.update(stage='dispatched', dispatched_at=self.stamp)
        return a

    def commit(self, path: str, text: str, subject: str) -> str:
        (self.repo / path).write_text(text)
        self.git('add', path)
        self.git('commit', '-m', subject)
        return self.sha()

    def intent(self, block: dict, kind: str, path: str, content: str, subject: str) -> None:
        (self.repo / path).write_text(content)
        self.git('add', path)
        diff = subprocess.check_output(['git', 'diff', '--cached', '--binary', '--full-index', '--no-renames',
                                        '--no-ext-diff', '--no-textconv', '--no-color'], cwd=self.repo, env=self.env)
        intent = dict(branch=block['branch'], parent=block['tip'], kind=kind, subject=subject,
                      paths=[path], diff_sha256=hashlib.sha256(diff).hexdigest())
        self.doc['commit_intent'] = intent
        self.save()
        self.git('commit', '-m', subject)
        for key, bad in [('subject', 'feat: wrong'), ('paths', ['other']), ('diff_sha256', '0' * 64)]:
            if kind != 'record':
                self.doc['commit_intent'] = dict(intent, **{key: bad})
                self.action('stop-mismatch')
        self.doc['commit_intent'] = intent
        self.action('record-composite-tip' if block is self.unit else 'record-tip')
        block.update(tip=self.sha())
        block['pending_commits'].append(f'{self.sha()} {subject}')
        self.doc['commit_intent'] = None
        self.action('cleanup-pending' if block is self.unit else 'none')

    def review(self):
        helper = SCRIPTS / 'composite_review.py'
        self.assertTrue(helper.is_file(), 'Missing read-only integration evidence checks')
        import composite_review
        return composite_review

    def test_tracked_children_record_each_commit_once(self) -> None:
        expected = []
        for suffix in 'ab':
            a = self.start(suffix)
            test = self.commit('test-' + suffix, 'test', 'test: cover child')
            feature = self.commit('source', suffix, 'feat: deliver child')
            a.update(tip=feature, stage='validated', test_mode='red', test_command='cmd' + suffix)
            a['pending_commits'] = [test + ' test: cover child', feature + ' feat: deliver child']
            key = 'T-01' + suffix
            records = self.review().project_records
            state = records(self.state.read_text(), key, a['pending_commits'])
            self.assertEqual(state, records(state, key, a['pending_commits']))
            a['pending_commits'].clear()
            self.intent(a, 'record', self.path, state, self.record)
            self.git('switch', self.branch)
            self.assertEqual(a['base_commit'], self.sha())
            self.assertEqual([], self.git('diff', '--name-only', a['base_commit'], 'HEAD', '--', self.path).splitlines())
            self.git('merge', '--no-ff', '-m', f"Merge branch '{a['branch']}' into {self.branch}", a['branch'])
            self.assertEqual(state, self.state.read_text())
            merge = self.sha()
            self.assertEqual([a['base_commit'], a['tip']], self.git('show', '-s', '--format=%P').split())
            a.update(stage='merged', merge=dict(expected_target=a['base_commit'], commit=merge,
                     tree=self.sha('HEAD^{tree}'), conflict_paths=[], checks=None, checked_tip=None,
                     checked_tree=None, failed_command=None, check_failures=0))
            self.unit['tip'] = merge
            self.passed(a)
            state = records(state, key, a['pending_commits'])
            a['pending_commits'].clear()
            state = records(state, 'T-01', self.unit['pending_commits'] + [merge + ' merge: part-' + suffix])
            self.unit['pending_commits'].clear()
            header = state.split(key + ' | ')[1].splitlines()[0]
            state = state.replace(header, header + f"\n  merge_commit: {merge}\n  merge_base: {a['base_commit']}")
            self.state.write_text(state)
            a.update(stage='accepted', ended_at=self.stamp)
            self.intent(self.unit, 'record', self.path, state, self.record)
            expected.append((key, test, feature, a['tip'], merge))
        from composite_run import Reader
        blocks = Reader.parse_state(self.state.read_text())
        for key, test, feature, tip, merge in expected:
            self.assertEqual([test, feature, tip], [x.split()[0] for x in blocks[key]['commits'].split(', ')])
            self.assertEqual(merge, blocks[key]['merge_commit'])
        self.assertEqual('', self.git('status', '--porcelain'))

    def test_stopped_child_carries_record_across_clearance(self) -> None:
        a = self.start()
        state = self.state.read_text()
        blocked = state.replace('green\n  blocker: none', 'green\n  blocker: needs-work: fix', 1)
        stop = self.commit(self.path, blocked, self.record)
        a.update(stage='failed', tip=stop, blocked_reason='needs-work', ended_at=self.stamp,
                 stop_detail='needs-work: fix', blocker_recorded=True, pending_commits=[stop + ' ' + self.record])
        self.action('none')
        self.commit(self.path, state, 'chore: clear blocker')
        self.action('record-tip', *self.recovery(self.evidence(a)))
        a['tip'] = self.sha()
        projected = self.review().project_records(state, 'T-01a', a['pending_commits'])
        self.commit(self.path, projected, self.record)
        a['pending_commits'].clear()
        self.assertIn('  commits: ' + stop, self.state.read_text().split('T-01a |')[1].split('T-01b |')[0])
        self.assertEqual([], a['pending_commits'])

    def test_conflict_stop_allows_second_integration(self) -> None:
        a = self.merging(conflict=True)
        state = self.state.read_text()
        blocked = state.replace('blocker: none', 'blocker: ' + a['stop_detail'], 1)
        stop = self.commit(self.path, blocked, self.record)
        self.unit.update(tip=stop, pending_commits=[stop + ' ' + self.record])
        a.update(blocker_recorded=True)
        self.action('none')
        self.assertEqual('', self.git('status', '--porcelain'))
        self.git('switch', a['branch'])
        self.git('switch', self.branch)
        self.commit(self.path, state, 'chore: clear conflict')
        metadata = self.evidence(self.unit, 'record')
        self.git('switch', a['branch'])
        self.git('merge', '--no-ff', self.branch, status=1)
        self.assertEqual('source', self.git('diff', '--name-only', '--diff-filter=U'))
        self.commit('source', 'resolved', 'fix: resolve conflict')
        self.action('record-tip', *self.recovery(metadata, self.evidence(a)))
        self.git('switch', self.branch)
        self.git('merge', '--no-ff', '-m', f"Merge branch '{a['branch']}' into {self.branch}", a['branch'])
        self.assertEqual('resolved', (self.repo / 'source').read_text())
        self.assertEqual(state, self.state.read_text())
        projected = self.review().project_records(state, 'T-01', self.unit['pending_commits'])
        self.assertEqual(1, projected.count(stop))

    def test_interrupted_record_reports_dirty_checkpoint(self) -> None:
        a = self.start()
        self.save()
        original = self.state.read_text()
        self.state.write_text(original + '\n')
        for dirty in ([self.path], [self.path, 'source']):
            if len(dirty) == 2:
                (self.repo / 'source').write_text('unrelated')
                self.git('add', 'source')
            before = self.git('status', '--porcelain'), self.file.read_bytes()
            self.assertEqual((a['branch'], 'dispatched', dirty),
                             self.review().preflight(self.repo, self.task, self.file))
            self.assertEqual(before, (self.git('status', '--porcelain'), self.file.read_bytes()))
        self.git('restore', '--source=HEAD', '--staged', '--worktree', 'source')
        self.commit(self.path, original + '\n', self.record)
        owner = self.evidence(a, 'record')
        self.action('record-tip', *self.recovery(owner))
        a['tip'] = self.sha()
        self.action('none', *self.recovery(owner))

    def test_review_includes_reverted_targets_and_product_metadata(self) -> None:
        self.commit('source', 'temporary', 'feat: change source')
        self.commit('source', 'base\n', 'fix: restore source')
        self.commit('.ai/product', 'tracked', 'feat: add asset')
        self.commit(self.path, self.state.read_text() + '\n', self.record)
        self.assertEqual(['.ai/product', 'machine', 'source'],
                         self.review().review_paths(self.repo, self.task, self.base, self.sha(),
                                                    ['source'], ['machine'], [self.path]))

    def test_resume_child_close_and_stopped_review(self) -> None:
        a = self.start()
        tip = self.commit('source', 'changed', 'feat: integrate child')
        state = self.state.read_bytes()
        for route in ('manual', 'helper'):
            with self.subTest(route=route, boundary='child'):
                self.check_boundary(route, tip, state, 'closed', 'integrate')
        self.git('switch', self.branch)
        self.git('merge', '--no-ff', '-m', f"Merge branch '{a['branch']}' into {self.branch}", a['branch'])
        for route in ('manual', 'helper'):
            with self.subTest(route=route, boundary='composite'):
                self.check_boundary(route, self.sha(), state, 'stopped', 'resume-review')
                self.check_boundary(route, self.sha(), state, 'completed', 'reuse-verdict')
        self.assertEqual('1', self.git('rev-list', '--count', '--merges', 'HEAD'))

    def check_boundary(self, route: str, tip: str, state: bytes, status: str, expected: str) -> None:
        subject = dict(task=str(self.task), base=self.base, tip=tip, children=['T-01a'], paths=['source'])
        record = dict(route=route, subject=subject, status=status,
                      postimages={self.path: hashlib.sha256(state).hexdigest()})
        resume = self.review().resume_boundary
        self.assertEqual(expected, resume(self.repo, route, subject, record, cleared=True))
        if status == 'stopped':
            self.assertEqual('stop', resume(self.repo, route, subject, record, cleared=False))
        for stale in (dict(children=['T-01b']), dict(paths=[]), dict(tip=self.base)):
            with self.assertRaises(ValueError):
                resume(self.repo, route, dict(subject, **stale), record, cleared=True)
        self.state.write_bytes(state + b'conflicting delta')
        try:
            with self.assertRaises(ValueError):
                resume(self.repo, route, subject, record, cleared=True)
        finally:
            self.state.write_bytes(state)

    def test_independent_review_uses_verified_private_deltas_on_both_routes(self) -> None:
        fixture = runpy.run_path(str(SCRIPTS / 'check-controller-step.py'))['ControllerRenderingTests']()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.configure('review')
        work = fixture.fixture
        leaf = fixture.document(fixture.attempt_command('validator'))
        self.assertEqual('T-01.validator.1', leaf['attempt_id'])
        refused = work.command('attempt', '--work', str(work.work), '--task', str(work.task),
                               '--leaf', 'T-02', '--role', 'validator')
        self.assertEqual(1, refused.returncode)
        self.assertIn(b'block-invalid', refused.stdout + refused.stderr)

        private = work.work / '.git/orchestrail-review-recovery/reviewer'
        private.mkdir(mode=0o700, parents=True)
        evidence = private / 'review.json'
        state = work.state.read_bytes()
        after = state.replace(b'integration-validation: in-progress', b'integration-validation: complete')
        self.assertNotEqual(state, after)
        subject = dict(task=str(work.task), branch='main', base=work.base, tip=work.base,
                       composite='T-02', children=['T-01'], paths=['src/example.py'])
        path = work.state.relative_to(work.work).as_posix()
        for route in ('helper', 'manual'):
            with self.subTest(route=route):
                work.state.write_bytes(state)
                record = dict(route=route, subject=subject, status='completed',
                              preimages={path: hashlib.sha256(state).hexdigest()},
                              postimages={path: hashlib.sha256(after).hexdigest()})
                evidence.write_text(json.dumps(record))
                evidence.chmod(0o600)
                digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
                review = self.review()
                self.assertTrue(hasattr(review, 'private_deltas'), 'Independent review needs private delta recovery')
                resolve = review.private_deltas
                args = work.work, route, subject, evidence, digest
                self.assertEqual([path], resolve(*args))
                work.state.write_bytes(after)
                self.assertEqual([], resolve(*args))
                work.state.write_bytes(after + b'conflict')
                with self.assertRaises(ValueError):
                    resolve(*args)
                work.state.write_bytes(after)
                evidence.write_bytes(evidence.read_bytes() + b' ')
                with self.assertRaises(ValueError):
                    resolve(*args)
                self.assertFalse((work.task / 'checkpoints').exists())

    def test_pending_composite_work_precedes_reviewed_leaf_shortcut(self) -> None:
        text = (SCRIPTS.parent / 'workflows/spec-run.md').read_text()
        resume = text.split('5. Resume the earliest unfinished checkpoint:', 1)[1].split(
            '- Leaves reviewed, execution finalization missing:', 1)[0]
        self.assertIn('Before unreviewed leaves or execution finalization, resume pending child integration, '
                      'independent composite review and authorized publication in stack order, '
                      'even if every leaf is reviewed.', ' '.join(resume.split()))
        self.assertIn('Use the helper transaction only for supported leaf checkpoints.', text)
        rollup = text.split('**4.4 Composite rollup.**', 1)[1].split('**4.5 Pull request**', 1)[0]
        self.assertIn('private_deltas', rollup)
        self.assertIn('On both routes use verified private evidence and manual deltas for the independent '
                      'composite reviewer.', ' '.join(rollup.split()))
        self.assertIn('Never submit the composite as a controller leaf.', rollup)

    def test_resume_acceptance_placeholders(self) -> None:
        a = self.merging()
        self.passed(a)
        state = self.state.read_text()
        for commit in ('none', a['merge']['commit']):
            fields = f'  merge_commit: {commit}\n  merge_base: none\n'
            self.state.write_text(state.replace('T-01b |', fields + 'T-01b |'))
            with self.subTest(commit=commit):
                self.action('record-accepted')
        a.update(stage='accepted', ended_at=self.stamp)
        self.action('stop-mismatch')

    def test_resume_conflict_requires_composite_clear_and_merge(self) -> None:
        a = self.merging(conflict=True)
        state = self.state.read_text()
        blocked = state.replace('blocker: none', 'blocker: ' + a['stop_detail'], 1)
        self.unit['tip'] = self.commit(self.path, blocked, self.record)
        a.update(blocker_recorded=True)
        self.save()
        self.git('switch', a['branch'])
        self.commit('source', 'unrelated', 'fix: change child')
        row = self.evidence(a)
        with self.subTest(checkpoint='uncleared'):
            self.reconcile(*self.recovery(row), error='journal-invalid')
        self.git('switch', self.branch)
        self.commit(self.path, state, 'chore: clear conflict')
        metadata = self.evidence(self.unit, 'record')
        self.git('switch', a['branch'])
        with self.subTest(checkpoint='clear not merged'):
            self.reconcile(*self.recovery(row, metadata), error='journal-invalid')

    def test_resume_intent_cannot_mask_unexplained_movement(self) -> None:
        a = self.start()
        self.git('switch', self.branch)
        self.commit('source', 'unexpected', 'feat: unexpected movement')
        self.git('switch', a['branch'])
        (self.repo / 'tests').write_text('red')
        self.git('add', 'tests')
        diff = subprocess.check_output(['git', 'diff', '--cached', '--binary', '--full-index', '--no-renames',
                                        '--no-ext-diff', '--no-textconv', '--no-color'], cwd=self.repo, env=self.env)
        self.doc['commit_intent'] = dict(branch=a['branch'], parent=a['tip'], kind='test', subject='test: cover',
                                         paths=['tests'], diff_sha256=hashlib.sha256(diff).hexdigest())
        self.save()
        self.git('commit', '-m', 'test: cover')
        self.action('stop-mismatch', unit=True)
        self.action('stop-mismatch')

    def test_resume_status_avoids_configured_filters(self) -> None:
        self.start()
        marker = self.repo / '.git/filter-ran'
        (self.repo / '.git/info/attributes').write_text('source filter=probe\n')
        self.git('config', 'filter.probe.clean', 'touch .git/filter-ran && cat')
        (self.repo / 'source').write_text('EDIT\n')
        self.git('status', '--porcelain')
        self.assertTrue(marker.exists())
        marker.unlink()
        self.action('none')
        self.assertFalse(marker.exists(), 'read-only reconciliation ran a clean filter')

    def test_binding_and_promotion(self) -> None:
        self.assertEqual({'version': '1'}, self.call('--version'))
        self.action('redo-composite-branch', unit=True)
        self.state.write_text(self.state.read_text().replace('  children:', '  branch: feat/bundle\n  children:'))
        self.action('stop-mismatch', unit=True)
        self.file.unlink()
        Path(str(self.file) + '.tmp').write_text('invalid')
        self.assertEqual({'composites': [], 'attempts': []}, self.reconcile())
        self.call('validate', '--journal', self.file, error='journal-missing')
        self.git('switch', '-c', self.branch, self.base)
        self.unit['tip'] = self.commit('source', 'promoted', 'feat: promote')
        self.action('none', unit=True)
        self.assertEqual(dict(valid=True, attempts=0), self.call('validate', '--journal', self.file))
        sibling = self.task.with_name('sibling')
        sibling.mkdir()
        self.call('reconcile', '--journal', self.file, '--repo', self.repo, '--task', sibling,
                  error='journal-invalid')
        wrong = self.file.with_name('0' * 64 + '.json')
        wrong.write_bytes(self.file.read_bytes())
        self.call('reconcile', '--journal', wrong, '--repo', self.repo, '--task', self.task,
                  error='journal-invalid')

    def test_strict_schema(self) -> None:
        a = self.child()
        validate = ('validate', '--journal', self.file)
        self.save()
        self.assertEqual(dict(valid=True, attempts=1), self.call(*validate))
        good = self.file.read_bytes()
        for raw in [b'\xff', b' ' * 1048576 + good, b'{"schema_version":1,' + good[1:],
                    good.replace(b'null', b'NaN', 1), b'{}']:
            self.file.write_bytes(raw)
            self.call(*validate, error='journal-invalid')
        for obj in (self.doc, self.unit, self.unit['children'][0], a):
            for key in [*obj, 'unknown']:
                with self.subTest(key=key):
                    original = obj.copy()
                    if key in obj:
                        del obj[key]
                    else:
                        obj[key] = None
                    self.save()
                    obj.clear()
                    obj.update(original)
                    self.call(*validate, error='journal-invalid')
        for key, value in [('attempt', True), ('attempt', 2), ('branch', 'feat/other--part'),
                           ('stage', 'done'), ('tip', 'A' * 40), ('test_mode', 'green'),
                           ('stage', 'validated'), ('blocked_reason', 'other'), ('pending_commits', ['bad']),
                           ('untracked_at_dispatch', ['../foo']), ('ended_at', 'today'), ('blocker_recorded', 0)]:
            with self.subTest(field=key):
                orig = a[key]
                a[key] = value
                self.save()
                a[key] = orig
                self.call(*validate, error='journal-invalid')
        for seq in (self.doc['composites'], self.unit['children'], self.unit['children'][0]['attempts']):
            seq.append(seq[0])
            self.save()
            seq.pop()
            self.call(*validate, error='journal-invalid')

    def test_worker_and_record_intents(self) -> None:
        a = self.start()
        (self.repo / 'known').touch()
        (self.repo / '.ai/new').touch()
        (self.repo / '.git/info/exclude').write_text('ignored\n')
        (self.repo / 'ignored').touch()
        a['untracked_at_dispatch'] = ['known']
        self.action('none')
        (self.repo / 'new file').touch()
        self.action('inspect-worker')
        (self.repo / 'new file').unlink()
        self.intent(a, 'test', 'tests', 'red', 'test: cover feature')
        self.intent(a, 'implementation', 'source', 'green', 'feat: deliver feature')
        a.update(stage='validated', test_mode='red', test_command='cmdA')
        state = self.state.read_text() + '  commits: ' + ', '.join(a['pending_commits']) + '\n'
        a['pending_commits'].clear()
        self.intent(a, 'record', self.path, state, self.record)
        self.action('none')
        self.assertEqual([f'{self.sha()} {self.record}'], a['pending_commits'])
        self.assertNotIn(a['tip'], self.state.read_text())
        self.state.write_text(state.rstrip() + ', ' + a['pending_commits'].pop() + '\n')
        self.action('none')
        self.assertEqual(1, self.state.read_text().count(a['tip']))
        self.commit('source', 'extra', 'feat: unexpected')
        self.action('stop-mismatch')

    def merging(self, suffix: str = 'a', conflict: bool = False) -> dict:
        a = self.start(suffix)
        test = self.commit('test-' + suffix, 'test', 'test: cover child')
        tip = self.commit('source', suffix + '\n', 'feat: change source')
        self.assertEqual(test, self.sha('HEAD^'))
        self.git('switch', self.branch)
        if conflict:
            self.unit['tip'] = self.commit('source', 'competing\n', 'feat: change bundle')
        m = dict(expected_target=self.unit['tip'], commit=None, tree=None, conflict_paths=[], checks=None,
                 checked_tip=None, checked_tree=None, failed_command=None, check_failures=0)
        a.update(stage='merge-intent', test_mode='red', test_command='cmd' + suffix.upper(), merge=m, tip=tip)
        self.action('redo-merge-precheck')
        self.git('merge', '--no-ff', '-m', f"Merge branch '{a['branch']}' into {self.branch}", a['branch'],
                 status=int(conflict))
        if conflict:
            self.action('stop-merge-in-progress')
            self.git('merge', '--abort')
            self.assertFalse((self.repo / '.git/MERGE_HEAD').exists())
            self.assertEqual(m['expected_target'], self.sha())
            self.assertEqual(tip, self.sha(a['branch']))
            m.update(conflict_paths=['source'])
            a.update(stage='conflict', ended_at=self.stamp, stop_detail='conflict: T-01a: source')
            return a
        self.action('record-merged')
        self.assertEqual([m['expected_target'], tip], self.git('show', '-s', '--format=%P').split())
        self.unit['tip'] = self.sha()
        m.update(commit=self.sha(), tree=self.sha('HEAD^{tree}'))
        a.update(stage='merged')
        self.action('run-post-merge-checks')
        return a

    def passed(self, a: dict) -> None:
        a.update(stage='checks-passed', stop_detail=None, blocker_recorded=False)
        a['merge'].update(checks='pass', checked_tip=self.sha(), checked_tree=self.sha('HEAD^{tree}'),
                          failed_command=None)
        self.action('record-accepted')

    def test_cleanup_outcome_contract(self) -> None:
        workflow = ' '.join((SCRIPTS.parent / 'workflows/spec-run.md').read_text().split())
        self.assertIn('Set the attempt `cleaned` when the child ref no longer exists after the deletion, '
                      'also after an owner-approved ask; otherwise keep the branch and record the reason once.',
                      workflow)
        self.assertIn('Without hook authority require explicit owner approval.', workflow)
        self.assertIn('Otherwise retain the branch, record `owner-approval-unavailable` once and continue.', workflow)
        for requirement in (
            '`git update-ref -d refs/heads/<child-branch> <attempt tip sha>` as a separate Bash call.',
            'If verification fails, the owner rejects the ask, the hook denies deletion, approval is unavailable '
            'or Git fails, keep the branch, record the reason once in `cleanup.failure` and continue.',
            'Never retry or rephrase the deletion in this or any later run.',
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, workflow)

    def test_verified_child_cleanup(self) -> None:
        sys.path.insert(0, str(SCRIPTS.parent / 'hooks'))
        self.addCleanup(sys.path.pop, 0)
        import git_rails as rails

        a = self.merging()
        self.passed(a)
        a.update(stage='accepted', ended_at=self.stamp)
        merge = a['merge']
        self.save()
        ref = 'refs/heads/' + a['branch']
        command = f"git update-ref -d {ref} {a['tip']}"
        config = self.repo / 'config'
        registry = config / 'orchestrail/projects'
        registry.parent.mkdir(parents=True)
        registry.write_text(str(self.repo) + '\n')
        env = dict(self.env, HOME=str(self.repo), XDG_CONFIG_HOME=str(config))
        context = rails.Context(str(self.repo), (str(self.repo),), env)
        invocation, = rails.resolve(command, context).invocations
        request = rails.DeletionRequest((ref,), (a['tip'],), False)

        def check(case, failure=None, cmd=command, rule='R23'):
            with self.subTest(case=case):
                event = dict(session_id='fixture', hook_event_name='PreToolUse', tool_name='Bash',
                             tool_input=dict(command=cmd), cwd=str(self.repo), permission_mode='default')
                before = self.git('show-ref'), self.file.read_bytes()
                result = rails.decide(event, env)
                self.assertEqual(before, (self.git('show-ref'), self.file.read_bytes()))
                expected = ('ask', 'branch-delete', rule) if failure else ('allow', None, None)
                self.assertEqual(expected, (result.decision, result.reason_code, result.rule_id))
                if cmd == command:
                    self.assertEqual(rails.DeletionVerdict(not failure, failure),
                                     rails.DELETION_VERIFIER(request, invocation, context))

        check('accepted')
        invalid = 'unsupported-deletion-form'
        check('branch', invalid, 'git branch -d ' + a['branch'], 'R22')
        check('extra flag', invalid, command.replace('-d', '--no-deref -d'))
        check('missing expected', invalid, command.rsplit(' ', 1)[0])
        check('wrong expected', 'tip-mismatch', command.replace(a['tip'], self.base))
        with self.subTest(case='state changed'):
            self.assertEqual(rails.DeletionVerdict(False, 'state-changed'),
                             rails.DELETION_VERIFIER(request, replace(invocation, state_changed=True), context))
        other = str(self.task.parent / 'other')
        second = self.file.with_name(hashlib.sha256(other.encode()).hexdigest() + '.json')
        second.write_text(json.dumps(dict(self.doc, task_path=other)))
        check('duplicate attempt', 'no-matching-attempt')
        second.write_bytes(self.file.read_bytes())
        check('wrong task digest', 'composite-journal-unusable')
        second.write_text('{')
        check('invalid json', 'composite-journal-unusable')
        second.unlink()
        second.symlink_to(self.file)
        check('symbolic journal', 'composite-journal-unusable')
        second.unlink()
        self.file.with_suffix('.tmp').write_text('{')
        check('ignore temporary files')
        for obj, key, value, reason in (
            (a, 'branch', self.branch + '--other', 'no-matching-attempt'),
            (a, 'stage', 'checks-passed', 'not-accepted'),
            (a, 'tip', self.base, 'tip-mismatch'),
            (merge, 'checks', 'fail', 'composite-journal-unusable'),
            (merge, 'expected_target', a['tip'], 'not-integrated'),
            (merge, 'tree', self.sha('main^{tree}'), 'not-integrated'),
            (merge, 'checked_tree', self.sha('main^{tree}'), 'not-integrated'),
            (merge, 'checked_tip', a['tip'], 'not-integrated'),
        ):
            old = obj[key]
            obj[key] = value
            self.save()
            check(key, reason)
            obj[key] = old
        self.save()
        repaired = self.commit('source', 'repaired', 'fix: repair')
        merge.update(checked_tip=repaired, checked_tree=self.sha('HEAD^{tree}'))
        self.unit.update(tip=repaired)
        self.save()
        check('checked repair')
        self.git('config', 'orchestrail.protectedBranch', 'feat/*')
        check('protected', 'protected-or-checked-out')
        self.git('config', '--unset', 'orchestrail.protectedBranch')
        self.git('worktree', 'add', 'linked', a['branch'])
        check('linked checkout', 'protected-or-checked-out')
        self.git('worktree', 'remove', 'linked')
        self.git('update-ref', ref, self.base)
        check('moved child', 'tip-mismatch')
        self.git('branch', 'alternate', a['tip'])
        self.git('symbolic-ref', ref, 'refs/heads/alternate')
        check('symbolic child', invalid)

    def accepted(self) -> str:
        """Integrate one child and return the command that deletes its branch."""
        a = self.merging()
        self.passed(a)
        a.update(stage='accepted', ended_at=self.stamp)
        self.save()
        self.registry = self.repo / 'config/orchestrail/projects'
        self.registry.parent.mkdir(parents=True)
        self.registry.write_text(str(self.repo) + '\n')
        return f"git update-ref -d refs/heads/{a['branch']} {a['tip']}"

    def worktree(self, name: str) -> Path:
        path = self.repo / '.worktrees' / name
        self.git('worktree', 'add', '-b', 'side-' + name, str(path), 'main')
        return path

    def scope(self, checkout: Path, kind: str = 'composite') -> Path:
        """Return the directory of the journals that belong to one checkout."""
        return self.repo / '.git' / ('orchestrail-' + kind) / hashlib.sha256(str(checkout).encode()).hexdigest()

    def decision(self, command: str, checkout: Path) -> str:
        """Run the hook as the harness does and read its answer."""
        event = dict(session_id='fixture', hook_event_name='PreToolUse', tool_name='Bash',
                     tool_input=dict(command=command), cwd=str(checkout), permission_mode='default')
        env = dict(self.env, HOME=str(self.repo), XDG_CONFIG_HOME=str(self.registry.parents[1]))
        result = subprocess.run(['bash', str(SCRIPTS.parent / 'hooks/git-rails.sh')], input=json.dumps(event),
                                cwd=checkout, env=env, text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stderr)
        if not result.stdout:
            return 'allow'
        self.assertIn('branch-delete (R23)', result.stderr)
        return json.loads(result.stdout)['hookSpecificOutput']['permissionDecision']

    def test_scoped_journal_allows_child_cleanup_only_in_its_worktree(self) -> None:
        command = self.accepted()
        own, other = self.worktree('own'), self.worktree('other')
        self.scope(own).mkdir()
        self.file.rename(self.scope(own) / self.file.name)
        self.assertEqual(['allow', 'ask', 'ask'],
                         [self.decision(command, path) for path in (own, other, self.repo)])

    def test_damaged_scoped_journal_stops_child_cleanup_only_in_its_worktree(self) -> None:
        command = self.accepted()
        own, other = self.worktree('own'), self.worktree('other')
        scope, moved = self.scope(own), self.repo / 'moved'
        task = str(self.task.with_name('unrelated'))
        path = scope / (hashlib.sha256(task.encode()).hexdigest() + '.json')
        healthy = json.dumps(dict(self.doc, task_path=task, composites=[]))

        def link(entry: Path) -> None:
            entry.rename(moved)
            entry.symlink_to(moved)

        def replace_directory() -> None:
            shutil.rmtree(scope)
            scope.write_text('not a directory')

        for damage, apply in (
            (None, lambda: None),
            ('invalid json', lambda: path.write_text('{')),
            ('name of another task', lambda: path.rename(scope / ('0' * 64 + '.json'))),
            ('over the size limit', lambda: path.write_text(healthy.ljust((1 << 20) + 1))),
            ('symbolic link', lambda: link(path)),
            ('linked directory', lambda: link(scope)),
            ('file', replace_directory),
        ):
            with self.subTest(damage=damage):
                scope.mkdir()
                path.write_text(healthy)
                apply()
                self.assertEqual(['ask' if damage else 'allow', 'allow', 'allow'],
                                 [self.decision(command, checkout) for checkout in (own, other, self.repo)])
            for entry in (scope, moved):
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink(missing_ok=True)

    def test_damaged_shared_journal_still_stops_child_cleanup_everywhere(self) -> None:
        command = self.accepted()
        own = self.worktree('own')
        self.scope(own).mkdir()
        self.file.rename(self.scope(own) / self.file.name)
        self.file.write_text('{')
        self.assertEqual(['ask', 'ask'], [self.decision(command, path) for path in (own, self.repo)])

    def test_child_cleanup_counts_attempts_of_both_locations(self) -> None:
        command = self.accepted()
        own = self.worktree('own')
        self.assertEqual('allow', self.decision(command, own))
        self.scope(own).mkdir()
        (self.scope(own) / self.file.name).write_bytes(self.file.read_bytes())
        self.assertEqual(['ask', 'allow'], [self.decision(command, path) for path in (own, self.repo)])

    def scoped_journal(self, own: Path) -> tuple[Path, Path]:
        """Store a journal for the task directory inside a worktree in the scope of that worktree."""
        task = own / self.task.relative_to(self.repo)
        path = self.scope(own) / (hashlib.sha256(str(task).encode()).hexdigest() + '.json')
        path.parent.mkdir()
        path.write_text(json.dumps(dict(self.doc, task_path=str(task))))
        return task, path

    def test_reader_accepts_a_scoped_journal_only_for_its_worktree(self) -> None:
        own, other = self.worktree('own'), self.worktree('other')
        task, path = self.scoped_journal(own)
        result = self.call('reconcile', '--journal', path, '--repo', own, '--task', task)
        self.assertEqual(['redo-composite-branch'], [row['action'] for row in result['composites']])
        foreign = self.scope(other) / path.name
        foreign.parent.mkdir()
        foreign.write_bytes(path.read_bytes())
        self.call('reconcile', '--journal', foreign, '--repo', own, '--task', task, error='journal-invalid')
        path.unlink()
        path.symlink_to(foreign)
        self.call('reconcile', '--journal', path, '--repo', own, '--task', task, error='journal-invalid')

    def test_review_accepts_the_scoped_journal_of_its_worktree(self) -> None:
        own = self.worktree('own')
        self.git('-C', str(own), 'switch', '-c', self.branch)
        task, path = self.scoped_journal(own)
        shared = self.repo / '.git/orchestrail-composite' / path.name
        shared.write_bytes(path.read_bytes())
        expected = self.review().preflight(own, task, shared)
        self.assertEqual(expected, self.review().preflight(own, task, path))

    def journal_path(self, kind: str, checkout: Path, error: str = '') -> str:
        result = self.call('journal-path', '--kind', kind, '--repo', checkout, '--task', self.task, error=error)
        return result.get('path', '')

    def workspace(self, checkout: Path, state: str = 'ready') -> None:
        """Record a checkout as the worktree of a specification."""
        from delivery_workspace import save_workspace
        save_workspace(self.repo / '.git', dict(
            schema_version=1, spec='.ai/specs/change.md', base='main', base_tip=self.base, state=state,
            path=str(checkout), home_branch='side-' + checkout.name, created_by_run=True, created_at=self.stamp,
            removed_at=self.stamp if state == 'removed' else None, setup=None))

    def test_new_journal_is_scoped_only_in_a_specification_worktree(self) -> None:
        own, other = self.worktree('own'), self.worktree('other')
        for kind in ('restack', 'composite'):
            with self.subTest(kind=kind):
                shared = self.repo / '.git' / ('orchestrail-' + kind) / self.file.name
                self.workspace(own)
                self.assertEqual(str(self.scope(own, kind) / self.file.name), self.journal_path(kind, own))
                self.assertEqual(str(shared), self.journal_path(kind, other))
                self.assertEqual(str(shared), self.journal_path(kind, self.repo))
                self.workspace(own, 'removed')
                self.assertEqual(str(shared), self.journal_path(kind, own))
                self.assertFalse(self.scope(own, kind).exists(), 'naming a journal creates nothing')

    def test_existing_journal_is_continued_where_it_is(self) -> None:
        own = self.worktree('own')
        self.workspace(own)
        for kind in ('restack', 'composite'):
            with self.subTest(kind=kind):
                scoped = self.scope(own, kind) / self.file.name
                shared = scoped.parents[1] / scoped.name
                shared.parent.mkdir(exist_ok=True)
                shared.write_text('{')
                self.assertEqual(str(shared), self.journal_path(kind, own))
                scoped.parent.mkdir()
                scoped.write_text('{}')
                self.journal_path(kind, own, error='journal-ambiguous')
                shared.unlink()
                self.assertEqual(str(scoped), self.journal_path(kind, own))

    def test_journal_path_refuses_a_missing_task_directory(self) -> None:
        self.call('journal-path', '--kind', 'restack', '--repo', self.repo, '--task', self.task / 'missing',
                  error='journal-invalid')

    def test_workflows_ask_the_helper_for_their_journal(self) -> None:
        for workflow, command in (('restack', 'composite_run.py" journal-path --kind restack --repo'),
                                  ('spec-run', 'journal-path --kind composite --repo')):
            with self.subTest(workflow=workflow):
                text = ' '.join((SCRIPTS.parent / f'workflows/{workflow}.md').read_text().split())
                self.assertIn(command, text)

    def test_sequential_resume_and_cleanup(self) -> None:
        for suffix in ('a', 'b'):
            a = self.merging(suffix)
            self.passed(a)
            m = a['merge']
            target = 'T-01' + suffix
            state = self.state.read_text()
            marker = state.split(target + ' | ')[1].splitlines()[0]
            partial = state.replace(marker, marker + '\n  merge_commit: ' + m['commit'])
            self.state.write_text(partial.replace(m['commit'], self.base))
            self.action('stop-mismatch')
            self.state.write_text(partial)
            self.action('record-accepted')
            full = partial.replace(marker, marker + '\n  merge_base: ' + m['expected_target'])
            if suffix == 'a':
                full = full.replace('  children:', '  commits: \n  children:')
            full = full.replace('  commits: ', f"  commits: {m['commit']} merge: part-{suffix}, ", 1)
            self.state.write_text(full)
            self.action('record-accepted')
            self.assertEqual(2, full.count(m['commit']))
            a.update(stage='accepted', ended_at=self.stamp)
            self.action('cleanup-pending')
            self.intent(self.unit, 'record', self.path, full, self.record)
            a['cleanup'] = dict(branch_deleted=False, worktree_removed=False, failure='approval unavailable')
            self.action('none')
            a['cleanup'] = None
            self.git('update-ref', '-d', 'refs/heads/' + a['branch'], a['tip'])
            self.action('record-cleaned')
            a.update(stage='cleaned', cleanup=dict(branch_deleted=True, worktree_removed=False, failure=None))
            self.action('none')
        self.assertEqual('2', self.git('rev-list', '--count', '--merges', 'HEAD'))
        self.assertEqual(dict(valid=True, attempts=2), self.call('validate', '--journal', self.file))
        self.assertEqual(['none', 'none'], [row['action'] for row in self.reconcile()['attempts']])
        self.git('branch', a['branch'], a['tip'])
        self.action('stop-mismatch')

    def test_post_merge_commands(self) -> None:
        plan = self.task / 'plan.md'
        plan.write_text('## Subtasks\n| ID | Type | Depends On | Status |\n|---|---|---|---|\n'
                        '| T-01 | composite | — | pending |\n' +
                        ''.join(f'| T-01{s} | leaf | — | pending |\n' for s in 'abcd'))
        for suffix in 'badc':
            a = self.child(suffix)
            merged = suffix == 'c'
            sha = suffix * 40
            m = dict(expected_target=a['base_commit'], commit=sha, tree=sha, conflict_paths=[],
                     checks=None if merged else 'pass', checked_tip=None if merged else sha,
                     checked_tree=None if merged else sha, failed_command=None, check_failures=0)
            a.update(stage='merged' if merged else 'accepted', test_mode='n-a' if suffix == 'd' else 'red',
                     dispatched_at=self.stamp, ended_at=None if merged else self.stamp, merge=m,
                     tip='e' * 40, test_command=None if suffix == 'd' else 'cmd' + suffix.upper())
            self.unit['tip'] = sha
        self.save()
        args = ('post-merge-commands', '--plan', plan, '--journal', self.file, '--composite')
        self.assertEqual(dict(commands=[dict(child='T-01' + s, command='cmd' + s.upper()) for s in 'abc']),
                         self.call(*args, 'T-01', '--child', 'T-01c'))
        self.call(*args, 'T-02', '--child', 'T-01c', error='unknown-composite')
        self.call(*args, 'T-01', '--child', 'T-01z', error='unknown-child')
        plan.write_text('missing table')
        self.call(*args, 'T-01', '--child', 'T-01c', error='plan-invalid')

    def evidence(self, block: dict, kind: str = 'repair') -> dict:
        return dict(branch=block['branch'], prior_tip=block['tip'], approved_tip=self.sha(),
                    paths=self.git('diff', '--name-only', block['tip'], 'HEAD').splitlines(), kind=kind)

    def recovery(self, *rows: dict) -> tuple[str, str]:
        self.owner.write_text(json.dumps(dict(task_path=str(self.task), records=rows)))
        return '--owner-recovery', str(self.owner)

    def test_blocked_worker_recovery(self) -> None:
        a = self.start()
        a.update(stage='blocked', blocked_reason='uncommitted-work', ended_at=self.stamp,
                 stop_detail='uncommitted-work: source')
        self.action('record-failure')
        state = self.state.read_text()
        child = state.index('T-01a |')
        blocked = state[:child] + state[child:].replace('blocker: none', 'blocker: ' + a['stop_detail'], 1)
        a['tip'] = self.commit(self.path, blocked, self.record)
        a.update(blocker_recorded=True)
        self.action('none')
        self.commit('source', 'saved', 'fix: keep worker edits')
        self.reconcile(*self.recovery(self.evidence(a)), error='journal-invalid')
        self.commit(self.path, state, 'chore: clear blocker')
        self.action('record-tip', *self.recovery(self.evidence(a)))

    def test_failed_child_recovery(self) -> None:
        a = self.start()
        a.update(stage='failed', blocked_reason='needs-work', ended_at=self.stamp, stop_detail='needs-work: fix')
        self.action('record-failure')
        a.update(blocker_recorded=True)
        self.action('none')
        self.commit('source', 'fixed', 'fix: repair child')
        self.action('stop-mismatch')
        row = self.evidence(a)
        for invalid in [dict(paths=['wrong']), dict(branch='feat/wrong'), dict(approved_tip=self.base),
                        dict(kind='record'), dict(prior_tip='1' * 40)]:
            self.reconcile(*self.recovery(dict(row, **invalid)), error='journal-invalid')
        self.reconcile(*self.recovery(row, row), error='journal-invalid')
        args = self.recovery(row)
        self.action('record-tip', *args)
        a.update(tip=self.sha())
        self.action('none', *args)

    def test_conflict_recovery(self) -> None:
        a = self.merging(conflict=True)
        self.action('record-failure')
        self.assertEqual(dict(valid=True, attempts=1), self.call('validate', '--journal', self.file))
        state = self.state.read_text()
        self.unit['tip'] = self.commit(self.path, state.replace('blocker: none', 'blocker: ' + a['stop_detail'], 1),
                                       self.record)
        a.update(blocker_recorded=True)
        self.commit(self.path, state + '\n', 'chore: clear conflict')
        metadata = self.evidence(self.unit, 'record')
        self.git('switch', a['branch'])
        self.git('merge', '--no-ff', self.branch, status=1)
        self.commit('source', 'resolved', 'fix: resolve conflict')
        args = self.recovery(metadata, self.evidence(a))
        self.action('record-tip', *args)
        a.update(tip=self.sha())
        self.action('record-composite-tip', *args)
        self.unit['tip'] = metadata['approved_tip']
        self.action('none', *args)

    def test_failed_checks_and_repaired_tree(self) -> None:
        a = self.merging()
        m = a['merge']
        m.update(checks='fail', checked_tip=self.sha(), checked_tree=m['tree'], failed_command='cmdA',
                 check_failures=1)
        a.update(stage='check-failed', stop_detail='T-01a: cmdA', ended_at=self.stamp)
        for staged in (False, True):
            subprocess.run([sys.executable, '-c', "open('source','w').write('dirty')"], cwd=self.repo, check=True)
            if staged:
                self.git('add', 'source')
            before = self.git('status', '--porcelain')
            self.action('record-failure')
            self.assertEqual('dirty', (self.repo / 'source').read_text())
            self.assertEqual(before, self.git('status', '--porcelain'))
        self.git('restore', '--source=HEAD', '--staged', '--worktree', 'source')
        self.action('record-failure')
        a.update(blocker_recorded=True)
        self.commit('source', 'fixed', 'fix: repair integration')
        self.action('stop-mismatch')
        self.action('record-composite-tip', *self.recovery(self.evidence(self.unit)))
        self.unit['tip'] = self.sha()
        self.passed(a)
        self.assertNotEqual(m['tree'], m['checked_tree'])
        m['checked_tree'] = m['tree']
        self.action('stop-mismatch')

    def test_merge_evidence_mismatch(self) -> None:
        a = self.merging()
        m = a['merge']
        for key in ('tree', 'expected_target', 'commit'):
            old = m[key]
            m[key] = a['tip']
            self.action('stop-mismatch')
            m[key] = old
        self.commit('source', 'unexpected', 'feat: advance')
        self.action('stop-mismatch')
        self.git('switch', 'main')
        self.git('update-ref', 'refs/heads/' + self.branch, self.base)
        self.action('stop-mismatch')


if __name__ == '__main__':
    unittest.main(verbosity=2)
