#!/usr/bin/env python3
"""Run offline composite delivery checks with python3 scripts/check-composite-run.py."""
from __future__ import annotations

from pathlib import Path
import runpy
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))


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

    def test_started_children_reject_reversed_prerequisite(self) -> None:
        plan = self.PLAN.replace('T-01a | leaf | T-01b', 'T-01a | leaf | —')
        with self.assertRaises(ValueError):
            self.resolve(plan.replace('T-01b | leaf | —', 'T-01b | leaf | T-01a'), self.started_children())


if __name__ == '__main__':
    unittest.main(verbosity=2)
