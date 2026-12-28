#!/usr/bin/env python3
"""Behavioral finalization checks; creates and mutates disposable repositories only.

Run: python3 scripts/check-phase-finalize.py [unittest selection ...]
ORCHESTRAIL_TEST_JOBS=1 runs the tests one after another in this process.
The standalone suite is intentionally outside the frozen validator inventory.
"""
from __future__ import annotations

from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

# Fixture projects must live under a physical path: the helpers refuse a symbolic link in it, and the
# default temporary root of some hosts is one.
os.environ['TMPDIR'] = os.path.realpath(tempfile.gettempdir())
tempfile.tempdir = None

HELPER = Path(__file__).with_name('phase-finalize.py')
# Isolated mode (-I) leaves the script directory off sys.path; the in-process
# checks import the coordinator's sibling modules, so name it explicitly.
if str(HELPER.parent) not in sys.path:
    sys.path.insert(0, str(HELPER.parent))
SUPPORT = '''## Solution Design
### Invariants
- Preserve original product history.
### Off-limits
- Unrelated local work.
### Acceptance Criteria
- Product delivery is integrated.
## Contract Check
### Invariants
| Invariant | Status |
|---|---|
| Preserve original product history. | PASS: original commit is reachable. |
### Acceptance Criteria
| Criterion | Status |
|---|---|
| Product delivery is integrated. | PASS: integration fixture verified. |
### Off-limits
| Constraint | Status |
|---|---|
| Unrelated local work. | PASS: fixture baseline is intact. |
## Code Review
### Findings
None
### Summary
0 critical, 0 important, 0 optional; independently reviewed.
## Issue List
### Approved
None
### Deferred
None
## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none
## Execution Report
Final verification: PASS — isolated product behavior checks after the final change.
'''
QUICK = '''## Contract (quick)
### Invariants
- Preserve original product history.
### Off-limits
- Unrelated local work.
### Acceptance Criteria
- Product delivery is integrated.
## TDD (quick)
level: integration
tests: product_delivery_is_integrated
red-observed: yes — product assertion failed before implementation
green-observed: yes — product assertion passed after implementation
## Inline Fixes
Approved: none
Review: complete — no unresolved findings
'''


WORKER_OPTION = '--serve-tests'


def test_jobs() -> int:
    """Worker processes of a suite: ORCHESTRAIL_TEST_JOBS when set, never more than four."""
    requested = os.environ.get('ORCHESTRAIL_TEST_JOBS', '')
    if not requested:
        return min(os.cpu_count() or 1, 4)
    if not re.fullmatch('[1-9][0-9]{0,2}', requested):
        raise SystemExit('ORCHESTRAIL_TEST_JOBS must be a positive integer below 1000')
    return min(int(requested), 4)


class WorkerFailure(Exception):
    """Carries the formatted traceback of a test that ran in a worker process."""


class ReportedTest:
    """Reports what a worker process observed for one test, under that test's own identity."""

    def __init__(self, test: unittest.TestCase, outcome: Future[list[list[str]]]) -> None:
        self.test, self.outcome = test, outcome

    def countTestCases(self) -> int:
        return 1

    def __call__(self, result: unittest.TestResult) -> None:
        result.startTest(self.test)
        for event, detail in self.outcome.result():
            if event == 'pass':
                result.addSuccess(self.test)
            elif event == 'skip':
                result.addSkip(self.test, detail)
            else:
                report = result.addFailure if event == 'fail' else result.addError
                report(self.test, (WorkerFailure, WorkerFailure(detail), None))
        result.stopTest(self.test)


class SuiteRunner(unittest.TextTestRunner):
    """Runs the tests of a program in a few worker processes and reports them in suite order.

    Every test builds its own disposable projects, and a worker runs one test at a time. A run
    stays in this process with one job, and under scripts/run_tests_unit.py, which selects shards
    and records durations from the tests themselves.
    """

    def run(self, test: unittest.TestSuite | unittest.TestCase) -> unittest.TextTestResult:
        tests = list(self.flatten(test))
        jobs = min(test_jobs(), len(tests))
        recorded = any(Path(argument).name == 'run_tests_unit.py' for argument in sys.orig_argv)
        served = vars(sys.modules['__main__'])
        if jobs < 2 or recorded or any(served.get(type(case).__name__) is not type(case) for case in tests):
            return super().run(test)
        local = threading.local()
        workers: list[subprocess.Popen[str]] = []

        def start() -> None:
            command = [sys.executable, *(['-I'] if sys.flags.isolated else []), sys.argv[0], WORKER_OPTION]
            local.worker = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            text=True, encoding='utf-8')
            workers.append(local.worker)

        def observe(case: unittest.TestCase) -> list[list[str]]:
            answer = ''
            try:
                local.worker.stdin.write(f'{type(case).__name__} {case._testMethodName}\n')
                local.worker.stdin.flush()
                answer = local.worker.stdout.readline()
            except BrokenPipeError:
                pass
            if not answer:
                return [['error', f'The worker process ended with status {local.worker.wait()}']]
            return json.loads(answer)

        pool = ThreadPoolExecutor(jobs, initializer=start)
        try:
            reported = unittest.TestSuite()
            reported.addTests([ReportedTest(case, pool.submit(observe, case)) for case in tests])
            return super().run(reported)
        finally:
            pool.shutdown(cancel_futures=True)
            for worker in workers:
                worker.communicate()

    def flatten(self, test: unittest.TestSuite | unittest.TestCase) -> Iterator[unittest.TestCase]:
        if isinstance(test, unittest.TestSuite):
            for item in test:
                yield from self.flatten(item)
        else:
            yield test


def serve_tests() -> None:
    """Run each `<class> <test>` named on standard input; answer with one JSON line of events."""
    answers = os.fdopen(os.dup(1), 'w', encoding='utf-8')
    os.dup2(2, 1)
    served = vars(sys.modules['__main__'])
    for line in sys.stdin:
        case, name = line.split()
        result = unittest.TestResult()
        served[case](name).run(result)
        events = [('fail', text) for _, text in result.failures]
        events += [('error', text) for _, text in result.errors]
        events += [('skip', reason) for _, reason in result.skipped]
        if result.expectedFailures or result.unexpectedSuccesses:
            events.append(('error', 'A worker process cannot report expected failures'))
        answers.write(json.dumps(events or [('pass', '')]) + '\n')
        answers.flush()


class FinalizationChecks(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix='finalization-fixture-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root
        self.init_repo(self.repo)
        self.base = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', '-b', 'feat/delivery')
        (self.repo / 'product').write_text('delivered\n')
        self.git(self.repo, 'add', 'product')
        self.git(self.repo, 'commit', '-m', 'feat: deliver product')
        self.tip = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        self.git(self.repo, 'merge', '--no-ff', 'feat/delivery', '-m', 'merge: integrate product')
        self.task = self.root / '.ai/tasks/todo/task-delivery'
        self.task.mkdir(parents=True)
        self.spec = self.root / '.ai/specs/delivery.md'
        self.spec.parent.mkdir(parents=True)
        self.spec.write_text('# Delivery\n\n## Requirements\n- Preserve product scope.\n')
        self.write_state()
        (self.task / 'plan.md').write_text('## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n| T-01 | Deliver | — | reviewed |\n')
        leaf = self.task / 'T-01-deliver'
        leaf.mkdir()
        (leaf / 'description.md').write_text('## Goal\nDeliver product.\n')
        (self.task / 'state-archive.md').write_text('Historical review and failing-test evidence.\n')
        memory = self.root / '.ai/memory'
        memory.mkdir()
        (memory / 'state.md').write_text('## Active Tasks\n- [Delivery](../tasks/todo/task-delivery/state.md)\n')
        self.evidence = self.root / 'evidence.json'
        self.put_evidence()

    def init_repo(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        self.git(path, 'init', '-b', 'main')
        self.git(path, 'config', 'user.name', 'Fixture Author')
        self.git(path, 'config', 'user.email', 'fixture@example.invalid')
        self.git(path, 'config', 'orchestrail.fixture', 'true')
        (path / '.gitignore').write_text('.ai/\nevidence.json\n')
        (path / 'baseline').write_text('original\n')
        self.git(path, 'add', '.gitignore', 'baseline')
        self.git(path, 'commit', '-m', 'chore: establish baseline')

    def git(self, repo: Path, *args: str) -> str:
        # Test snapshots include .git, so suppress housekeeping in fixture Git commands.
        command = ['git', '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', *args]
        result = subprocess.run(command, cwd=repo, text=True, capture_output=True,
                                env=self.environment())
        if result.returncode:
            self.fail(f'fixture git {args}: {result.stderr}')
        return result.stdout.strip()

    def environment(self) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update({'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
                    'FINALIZATION_TEST_ROOT': str(self.root)})
        if hasattr(self, 'fixture_path'):
            env['PATH'] = self.fixture_path
        return env

    def write_state(self, extra: str = '', flow: str = 'full') -> None:
        self.state_text = f'''spec_path: .ai/specs/delivery.md
flow: {flow}
base_branch: main
## Phases
- discovery: complete
- execution: complete
- validation: complete
## Subtask Progress
T-01 | Deliver product | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: independently reviewed
  target_files: product
  blocker: none
  notes: tdd: red digest — product behavior verified
  branch: feat/delivery
  base_branch: main
  base_commit: {self.base}
  commits: {self.tip} feat: deliver product
{extra}''' + SUPPORT
        (self.task / 'state.md').write_text(self.state_text)

    def put_evidence(self, **fields: object) -> None:
        data = {'schema_version': 1, 'provenance': {'kind': 'controlled-fixture',
                'root': str(self.root), 'observed_at': datetime.now(timezone.utc).isoformat()},
                'pull_requests': [], 'attestations': []}
        data.update(fields)
        self.evidence.write_text(json.dumps(data))

    def call(self, command: str = 'inspect', target: Path | None = None,
             args: tuple[str, ...] = (), fault: str = '', interpreter: tuple[str, ...] = ()) -> dict:
        env = self.environment()
        if fault:
            env['FINALIZATION_TEST_FAULT'] = fault
        result = subprocess.run([sys.executable, *interpreter, str(HELPER), command,
                                 str(target or self.task), '--root', str(self.root),
                                 '--evidence', str(self.evidence), *args], text=True,
                                capture_output=True, env=env)
        if fault and result.returncode < 0:
            return {'status': 'interrupted'}
        try:
            document = json.loads(result.stdout)
        except ValueError:
            self.fail(f'helper must return JSON: {result.returncode}: {result.stderr}: {result.stdout}')
        self.assertIn('status', document)
        return document

    def blocked(self, result: dict, code: str) -> None:
        self.assertEqual('blocked', result['status'], result)
        self.assertIn(code, [item['check'] for item in result['failures']], result)

    def phase_history(self, target: Path, command: str = 'inspect', *options: str) -> dict:
        result = subprocess.run([sys.executable, str(HELPER), command, str(target),
                                 '--root', str(self.root), '--completed-phase-history', *options],
                                capture_output=True, text=True, env=self.environment())
        self.assertTrue(result.stdout, f'History command did not return JSON: {result.stderr}')
        return json.loads(result.stdout)

    def archive_earlier_phase(self, deferred: str = '') -> tuple[Path, dict]:
        self.spec.write_text(self.spec.read_text() + '\n## Phase 1\nFirst delivery.\n## Phase 2\nFinal delivery.\n')
        earlier = self.task.with_name(self.task.name + '-p1')
        self.task.rename(earlier)
        self.task = earlier
        self.write_state()
        state = earlier / 'state.md'
        state.write_text(self.state_text.replace('flow: full', 'flow: full\nactive_phase: 1\nspec_phase_count: 2')
                         + deferred)
        self.put_evidence(knowledge_inventory=[{'kind': 'current-record', 'path': '.ai/memory/state.md'}])
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        self.assertTrue(self.spec.exists())
        return Path(completed['resolution']['task_path']), completed

    def complete_later_phase(self, name: str = 'task-delivery-p2') -> Path:
        successor = self.task.with_name(name)
        successor.mkdir()
        (successor / 'state.md').write_text(
            self.state_text.replace('flow: full', 'flow: full\nactive_phase: 2\nspec_phase_count: 2'))
        (successor / 'plan.md').write_text('## Subtasks\n| ID | Name | Status |\n|---|---|---|\n| T-01 | Deliver | reviewed |\n')
        completion = f'---\nstatus: done\ncompleted_task: {name}\ncompleted_at: 2026-11-26\n---\n'.encode()
        self.spec.write_bytes(completion + self.spec.read_bytes())
        self.git(self.repo, 'add', '-f', '.ai/specs/delivery.md')
        self.git(self.repo, 'commit', '-m', 'docs: record final phase completion')
        return successor

    def assert_phase_history(self, result: dict, earlier: Path, expected_spec: Path, prior: dict) -> None:
        self.assertEqual('ready', result['status'], result)
        self.assertEqual('verified-read-only', result['completed_phase_history'], result)
        self.assertEqual(str(earlier), result['resolution']['task_path'], result)
        self.assertEqual(str(expected_spec), result['resolution']['spec_path'], result)
        self.assertEqual(prior['revision'], result['revision'], result)
        self.assertIs(result['complete'], False, result)
        self.assertFalse(result.get('actions'), result)

    def test_phase_history_uses_project_names_and_recorded_phase_identity(self) -> None:
        renamed = self.task.with_name('BILLING_42')
        self.task.rename(renamed)
        self.task = renamed
        earlier, prior = self.archive_earlier_phase()
        self.complete_later_phase('Invoices – final')
        self.assert_phase_history(self.phase_history(earlier), earlier, self.spec, prior)

    def test_phase_history_preserves_earlier_evidence_across_active_completion(self) -> None:
        earlier, prior = self.archive_earlier_phase()
        memory = self.root / '.ai/memory/state.md'
        memory.write_text('## Active Tasks\nLater shared knowledge replaced the earlier working state.\n')
        self.assert_phase_history(self.phase_history(earlier), earlier, self.spec, prior)
        self.complete_later_phase()
        before = {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()}
        self.assert_phase_history(self.phase_history(earlier), earlier, self.spec, prior)
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()})
        self.blocked(self.call(target=earlier), 'knowledge-content-changed')

    def test_phase_history_verifies_the_later_archive_without_mutating_under_either_selector(self) -> None:
        earlier, prior = self.archive_earlier_phase()
        self.task = self.complete_later_phase()
        self.put_evidence()
        later = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', later)
        self.assertEqual('archived', archived['status'], archived)
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        archived_spec = self.root / '.ai/specs/completed/delivery.md'
        self.assertTrue(archived_spec.is_file(), completed)
        before = {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()}
        self.assert_phase_history(self.phase_history(earlier), earlier, archived_spec, prior)
        self.blocked(self.phase_history(archived_spec), 'completed-phase-history-invalid')
        for command in ('prepare', 'attempt', 'record', 'knowledge', 'archive', 'finish'):
            with self.subTest(command=command):
                self.blocked(self.phase_history(earlier, command, '--authorize', '--expected-revision',
                                                prior['revision']), 'completed-phase-history-inspect-only')
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()})

    def test_phase_history_refuses_changed_requirements_metadata_and_bindings(self) -> None:
        earlier, prior = self.archive_earlier_phase()
        successor = self.complete_later_phase()
        original = self.spec.read_bytes()
        successor_state = successor / 'state.md'
        saved_state = successor_state.read_text()
        for forged in (original + b'Extra requirements.\n',
                       original.replace(b'2026-11-26', b'2026-02-31'),
                       original.replace(b'completed_task: task-delivery-p2', b'completed_task: task-delivery-p1'),
                       original.replace(b'status: done', b'status: done\nstatus: done')):
            with self.subTest(spec=forged.splitlines()[:5]):
                self.spec.write_bytes(forged)
                self.blocked(self.phase_history(earlier), 'completed-phase-history-invalid')
        self.spec.write_bytes(original)
        for marker, replacement in (('- validation: complete', '- validation: in-progress'),
                                    ('active_phase: 2', 'active_phase: 1'),
                                    ('spec_path: .ai/specs/delivery.md', 'spec_path: .ai/specs/other.md')):
            with self.subTest(marker=marker):
                successor_state.write_text(saved_state.replace(marker, replacement))
                self.blocked(self.phase_history(earlier), 'completed-phase-history-invalid')
        successor_state.write_text(saved_state)
        competing = self.root / '.ai/specs/completed/delivery.md'
        competing.parent.mkdir(exist_ok=True)
        competing.write_bytes(original)
        self.blocked(self.phase_history(earlier), 'completed-phase-history-invalid')
        competing.unlink()
        competing.symlink_to(self.spec)
        self.blocked(self.phase_history(earlier), 'completed-phase-history-invalid')
        competing.unlink()
        snapshot = Path(prior['snapshot_path']) / 'spec.md'
        snapshot.write_bytes(snapshot.read_bytes() + b'Changed recovery snapshot.\n')
        self.blocked(self.phase_history(earlier), 'completed-phase-history-invalid')

    def identity_ledger(self, duplicate: bool = False) -> tuple[Path, bytes]:
        ledger = self.root / '.ai/tasks/completed/task-002-git-source-of-truth/state.md'
        ledger.parent.mkdir(parents=True)
        title = '### Exact Identity' + ' Match Ledger'
        token = 'agentic' + '-workflows'
        row = f'| `.ai/specs/delivery.md` | 35 | `{token}` × 1 |\n'
        before = (f'## Review\n{title}\n\n| Path | Line | Expected token counts |\n'
                  f'|---|---:|---|\n| `README.md` | 13 | `{token}` × 1 |\n'
                  + row + (row if duplicate else '')
                  + '\n### History\nOriginal locator example: `.ai/specs/delivery.md`.\n')
        ledger.write_text(before)
        return ledger, before.encode()

    def test_archive_updates_only_the_exact_current_identity_ledger_locator(self) -> None:
        ledger, before = self.identity_ledger()
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        self.assertEqual(before.replace(b'| `.ai/specs/delivery.md` |',
                                        b'| `.ai/specs/completed/delivery.md` |'), ledger.read_bytes())
        journal = json.loads(Path(archived['journal_path']).read_text())
        plan, = [row for row in journal['archive_intent']['current_links'] if row['path'] == str(ledger.relative_to(self.root))]
        self.assertEqual(before, Path(plan['snapshot']).read_bytes())
        self.assertEqual('complete', self.checkpoint('finish', archived)['status'])

    def test_archive_refuses_ambiguous_identity_ledger_locator_before_moving_files(self) -> None:
        ledger, before = self.identity_ledger(duplicate=True)
        prior = self.attested(self.clean_actions(self.prepare()))
        self.blocked(self.checkpoint('archive', prior), 'identity-ledger-invalid')
        self.assertEqual(before, ledger.read_bytes())
        self.assertTrue(self.spec.is_file())
        self.assertTrue(self.task.is_dir())

    def test_final_phase_archive_only_resolves_the_recorded_historical_handoff(self) -> None:
        from finalization_archive import spec_eligible

        original_task = self.task
        earlier_task = self.task.with_name('task-011-model-only-harnesses-and-rule-naming-p1')
        spec = self.spec.with_name('011-model-only-harnesses-and-rule-naming.md')
        original_task.rename(earlier_task)
        self.spec.rename(spec)
        spec.write_text(spec.read_text() + '\n## Phase 1\nFirst delivery.\n## Phase 2\nFinal delivery.\n')
        previous = earlier_task / 'state.md'
        common = self.state_text.replace('.ai/specs/delivery.md', str(spec.relative_to(self.root)))
        handoff = ('\n## Deferred\n\n- Phase 2 names, content splits, final semantics records, '
                   'finalization-journal relocation and integrated verification [source: specification phase boundary]. '
                   'Phase 2 begins after owner integration of the validated Phase 1 stack.\n')
        phase_one = common.replace('flow: full', 'flow: full\nactive_phase: 1\nspec_phase_count: 2') + handoff
        previous.write_text(phase_one)
        earlier_archive = self.root / '.ai/tasks/completed' / earlier_task.name
        earlier_archive.parent.mkdir()
        earlier_task.rename(earlier_archive)
        earlier_state = earlier_archive / 'state.md'
        later = earlier_task.with_name('task-011-model-only-harnesses-and-rule-naming-p2')
        later.mkdir()
        later_state = later / 'state.md'
        phase_two = common.replace('flow: full', 'flow: full\nactive_phase: 2\nspec_phase_count: 2')
        later_state.write_text(phase_two)
        original_paths = {'spec_original': str(spec)}
        self.assertEqual((True, 'complete'), spec_eligible(self.root, later, spec, original_paths))
        for changed in ('\n- Independent deferred scope.\n', '\n- Another open hold.\n'):
            earlier_state.write_text(phase_one + changed)
            self.assertEqual((False, 'unfinished-scope'), spec_eligible(self.root, later, spec, original_paths))
        earlier_state.write_text(phase_one)
        later_state.write_text(phase_two.replace('- validation: complete', '- validation: in-progress'))
        self.assertEqual((False, 'phase-completion-unverified'), spec_eligible(self.root, later, spec, original_paths))
        later_state.write_text(phase_two.replace('active_phase: 2', 'active_phase: 1'))
        self.assertFalse(spec_eligible(self.root, later, spec, original_paths)[0])

    def test_archive_finds_current_identity_ledger_at_its_renumbered_task(self) -> None:
        original, before = self.identity_ledger()
        alternative = original.parent.with_name('task-044-source-history')
        original.parent.rename(alternative)
        ledger = alternative / original.name
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        self.assertEqual(before.replace(b'| `.ai/specs/delivery.md` |',
                                        b'| `.ai/specs/completed/delivery.md` |'), ledger.read_bytes())
        self.assertFalse(original.exists())
        journal = json.loads(Path(archived['journal_path']).read_bytes())
        plan, = [row for row in journal['archive_intent']['current_links'] if row['path'] == str(ledger.relative_to(self.root))]
        self.assertEqual(before, Path(plan['snapshot']).read_bytes())

    def test_archive_refuses_identity_ledgers_in_distinct_completed_tasks(self) -> None:
        first, before = self.identity_ledger()
        second = first.parent.with_name('task-044-source-history') / first.name
        second.parent.mkdir()
        second.write_bytes(before)
        prior = self.attested(self.clean_actions(self.prepare()))
        self.blocked(self.checkpoint('archive', prior), 'identity-ledger-invalid')
        self.assertEqual(before, first.read_bytes())
        self.assertEqual(before, second.read_bytes())
        self.assertTrue(self.spec.is_file())
        self.assertTrue(self.task.is_dir())

    def test_final_phase_archive_recognizes_historical_handoff_after_renumbering(self) -> None:
        from finalization_archive import spec_eligible

        stem = '044-model-only-harnesses-and-rule-naming'
        spec = self.spec.with_name(stem + '.md')
        self.spec.rename(spec)
        spec.write_text(spec.read_text() + '\n## Phase 1\nFirst delivery.\n## Phase 2\nFinal delivery.\n')
        earlier = self.root / '.ai/tasks/completed' / ('task-' + stem + '-p1')
        earlier.mkdir(parents=True)
        later = self.task.with_name('task-' + stem + '-p2')
        self.task.rename(later)
        common = self.state_text.replace('.ai/specs/delivery.md', str(spec.relative_to(self.root)))
        handoff = ('\n## Deferred\n\n- Phase 2 names, content splits, final semantics records, '
                   'finalization-journal relocation and integrated verification [source: specification phase boundary]. '
                   'Phase 2 begins after owner integration of the validated Phase 1 stack.\n')
        first = earlier / 'state.md'
        first.write_text(common.replace('flow: full', 'flow: full\nactive_phase: 1\nspec_phase_count: 2') + handoff)
        (later / 'state.md').write_text(common.replace('flow: full', 'flow: full\nactive_phase: 2\nspec_phase_count: 2'))
        original_paths = {'spec_original': str(spec)}
        self.assertEqual((True, 'complete'), spec_eligible(self.root, later, spec, original_paths))
        first.write_text(first.read_text() + '\n- Keep this separately deferred requirement active.\n')
        self.assertEqual((False, 'unfinished-scope'), spec_eligible(self.root, later, spec, original_paths))

    def test_phase_history_refuses_unfinished_later_plan_despite_validation_marker(self) -> None:
        earlier, _ = self.archive_earlier_phase()
        successor = self.complete_later_phase()
        plan = successor / 'plan.md'
        original = plan.read_text()
        for status in ('not-reached', 'deferred', 'blocked'):
            with self.subTest(status=status):
                plan.write_text(original.replace('| reviewed |', f'| {status} |'))
                self.blocked(self.phase_history(earlier), 'completed-phase-history-invalid')

    def prepare(self) -> dict:
        result = self.call('prepare', args=('--authorize', '--expected-revision', 'absent'))
        if result['status'] == 'recovery-required':
            self.write_recovery_packs(result)
            result = self.checkpoint('prepare', result)
        self.assertEqual('prepared', result['status'], result)
        return result

    def checkpoint(self, command: str, prior: dict, *args: str, fault: str = '') -> dict:
        return self.call(command, args=('--authorize', '--expected-revision', prior['revision'], *args), fault=fault)

    def clean_actions(self, prior: dict) -> dict:
        for action in prior['actions']:
            if action['kind'] == 'local-delete':
                self.git(Path(action['repository']), 'branch', '-d', action['branch'])
        return self.checkpoint('record', prior)

    def attested(self, prior: dict) -> dict:
        source_tips = {repo['path']: repo['integration']['tip'] for repo in prior['repositories']}
        state_hash = hashlib.sha256((self.task / 'state.md').read_bytes()).hexdigest()
        rows = [{'kind': kind, 'observed_at': datetime.now(timezone.utc).isoformat(),
                 'task_path': str(self.task), 'state_sha256': state_hash, 'source_tips': source_tips,
                 'result': 'pass', 'provenance': 'independent isolated fixture reviewer'}
                for kind in ('knowledge', 'audit')]
        commands = []
        for repo, tip in source_tips.items():
            output = self.git(Path(repo), 'show', tip + ':product')
            self.assertEqual('delivered', output)
            commands.append({'argv': ['git', '-C', repo, 'show', tip + ':product'],
                             'exit_code': 0, 'stdout': output, 'stderr': ''})
        rows.append({'kind': 'verification', 'observed_at': datetime.now(timezone.utc).isoformat(),
                     'task_path': str(self.task), 'state_sha256': state_hash, 'source_tips': source_tips,
                     'result': 'pass', 'provenance': 'independent executed fixture product assertion',
                     'commands': commands, 'coverage': 'Committed fixture product contents at current integration tips.',
                     'reuse': {'permitted': True, 'original_state_sha256': state_hash,
                              'validated_tips': {repo['path']: repo['candidates'][-1]['original_tip'] for repo in prior['repositories']},
                              'limitations': 'Only fixture product contents checked freshly; prior recorded product behavior reused. No external dependencies or deployment runtime were tested.'}})
        self.put_evidence(attestations=rows)
        result = self.checkpoint('knowledge', prior)
        self.assertEqual('recorded', result['status'], result)
        return result

    def test_integrated_original_commit_returns_exact_deletion_plan(self) -> None:
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        action = next(item for item in result['actions'] if item['kind'] == 'local-delete')
        self.assertEqual(['git', '-C', str(self.repo), 'branch', '-d', 'feat/delivery'], action['command'])
        self.assertEqual(self.tip, action['expected_tip'])
        self.assertEqual(self.tip, result['repositories'][0]['candidates'][0]['original_tip'])
        self.assertEqual('unverified', result['outcomes']['deployment'])
        self.assertEqual(self.tip, self.git(self.repo, 'rev-parse', 'feat/delivery'))

    def test_isolated_interpreter_returns_the_same_plan(self) -> None:
        isolated = self.call(interpreter=('-I',))
        self.assertEqual('ready', isolated['status'], isolated)
        self.assertEqual(self.call()['actions'], isolated['actions'])

    def test_dry_run_prepare_is_byte_for_byte_read_only(self) -> None:
        before = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        result = self.call('prepare', args=('--dry-run',))
        self.assertEqual('ready', result['status'], result)
        after = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_spec_input_selects_exact_task_without_guessing(self) -> None:
        result = self.call(target=self.spec)
        self.assertEqual('ready', result['status'], result)
        self.assertEqual(str(self.task), result['resolution']['task_path'])

    def test_duplicate_task_spec_mapping_is_ambiguous(self) -> None:
        other = self.task.parent / 'other-delivery'
        other.mkdir()
        (other / 'state.md').write_text(self.state_text)
        self.blocked(self.call(target=self.spec), 'task-ambiguous')

    def test_validation_not_complete_blocks_mutation(self) -> None:
        (self.task / 'state.md').write_text(self.state_text.replace('- validation: complete', '- validation: in-progress'))
        self.blocked(self.call('prepare', args=('--authorize', '--expected-revision', 'absent')), 'validation-incomplete')

    def test_composite_without_integration_review_blocks(self) -> None:
        self.write_state(extra='[composite] T-02 | Bundle | rollup: done | integration-validation: not-started\n  children: T-01\n')
        self.blocked(self.call(), 'composite-incomplete')

    def test_quick_flow_requires_its_independent_review(self) -> None:
        self.write_state(flow='quick')
        self.blocked(self.call(), 'quick-contract-missing')

    def test_recorded_short_original_sha_is_not_accepted(self) -> None:
        (self.task / 'state.md').write_text(self.state_text.replace(self.tip, self.tip[:8]))
        self.blocked(self.call(), 'original-sha-invalid')

    def test_unmerged_original_commit_blocks_even_with_missing_branch(self) -> None:
        self.git(self.repo, 'checkout', '-b', 'feat/unmerged', self.base)
        (self.repo / 'undelivered').write_text('scope\n')
        self.git(self.repo, 'add', 'undelivered')
        self.git(self.repo, 'commit', '-m', 'feat: add pending scope')
        pending = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        self.git(self.repo, 'branch', '-D', 'feat/unmerged')
        (self.task / 'state.md').write_text(self.state_text.replace(self.tip, pending).replace('feat/delivery', 'feat/unmerged'))
        self.blocked(self.call(), 'integration-unverified')

    def test_changed_branch_tip_is_not_candidate_for_deletion(self) -> None:
        self.git(self.repo, 'checkout', 'feat/delivery')
        (self.repo / 'later').write_text('unrelated\n')
        self.git(self.repo, 'add', 'later')
        self.git(self.repo, 'commit', '-m', 'feat: retain later work')
        self.git(self.repo, 'checkout', 'main')
        self.blocked(self.call(), 'branch-tip-changed')

    def test_dirty_tracked_tree_blocks_cleanup(self) -> None:
        (self.repo / 'baseline').write_text('local edits\n')
        self.blocked(self.call(), 'worktree-dirty')

    def test_checked_out_candidate_in_other_worktree_blocks(self) -> None:
        self.git(self.repo, 'worktree', 'add', str(self.root / 'linked'), 'feat/delivery')
        self.blocked(self.call(), 'branch-in-worktree')

    def test_protected_candidate_cannot_be_deleted(self) -> None:
        self.git(self.repo, 'config', 'orchestrail.protectedBranch', 'feat/delivery')
        self.blocked(self.call(), 'branch-protected')

    def test_prepare_requires_explicit_invocation_authorization(self) -> None:
        self.blocked(self.call('prepare', args=('--expected-revision', 'absent')), 'authorization-required')

    def test_resume_refuses_changed_journal_authorization_without_writes(self) -> None:
        prepared = self.prepare()
        journal = Path(prepared['journal_path'])
        snapshot = Path(prepared['snapshot_path'])
        commands = {'inspect': 'ready', 'prepare': 'prepared', 'record': 'recorded'}
        original_authority = {'invocation': 'phase-finalize', 'task_path': str(self.task), 'cleanup': True}

        def resume(command: str) -> dict:
            if command == 'inspect':
                return self.call(command)
            revision = hashlib.sha256(journal.read_bytes()).hexdigest()
            return self.checkpoint(command, {'revision': revision})

        def snapshot_bytes() -> dict[Path, str]:
            return {path.relative_to(snapshot): hashlib.sha256(path.read_bytes()).hexdigest()
                    for path in snapshot.rglob('*') if path.is_file()}

        for command, status in commands.items():
            with self.subTest(command=command, authority='original'):
                self.assertEqual(original_authority, json.loads(journal.read_bytes())['authorization'])
                result = resume(command)
                self.assertEqual(status, result['status'], result)
                self.assertEqual(original_authority, json.loads(journal.read_bytes())['authorization'])

        changed = json.loads(journal.read_bytes())
        changed['authorization']['invocation'] = 'finalization'
        changed_bytes = (json.dumps(changed, sort_keys=True, indent=2) + '\n').encode()
        for command in commands:
            with self.subTest(command=command, authority='changed'):
                journal.write_bytes(changed_bytes)
                original_snapshot = snapshot_bytes()
                original_refs = self.git(self.repo, 'for-each-ref', '--format=%(refname) %(objectname)')

                result = resume(command)

                self.blocked(result, 'authorization-required')
                self.assertEqual(changed_bytes, journal.read_bytes())
                self.assertEqual(original_snapshot, snapshot_bytes())
                self.assertEqual(original_refs, self.git(self.repo, 'for-each-ref', '--format=%(refname) %(objectname)'))

    def test_prepare_writes_recovery_and_bound_hook_receipt(self) -> None:
        result = self.prepare()
        journal = Path(result['journal_path'])
        self.assertEqual(self.root / '.ai/context/finalization' / result['id'] / 'journal.json', journal)
        document = json.loads(journal.read_text())
        self.assertEqual(self.tip, document['repositories'][0]['candidates'][0]['original_tip'])
        self.assertEqual(['git', '-C', str(self.repo), 'branch', 'feat/delivery', self.tip], document['repositories'][0]['candidates'][0]['recovery_command'])
        receipt = json.loads(Path(result['hook_receipts'][0]).read_text())
        self.assertEqual(hashlib.sha256(journal.read_bytes()).hexdigest(), receipt['journal_revision'])
        self.assertEqual(result['plan_digest'], receipt['plan_digest'])
        self.assertEqual(self.tip, self.git(self.repo, 'rev-parse', 'feat/delivery'))

    def test_stale_expected_revision_rejects_replay(self) -> None:
        self.prepare()
        self.blocked(self.call('record', args=('--authorize', '--expected-revision', '0' * 64)), 'revision-conflict')

    def test_record_rechecks_surviving_refs_instead_of_claiming_cleanup(self) -> None:
        prior = self.prepare()
        result = self.checkpoint('record', prior)
        self.assertEqual('recorded', result['status'], result)
        self.assertEqual('incomplete', result['outcomes']['cleanup'])
        self.assertFalse(result['complete'])

    def test_deleted_ref_is_recorded_only_after_actual_postcondition(self) -> None:
        result = self.clean_actions(self.prepare())
        self.assertEqual('recorded', result['status'], result)
        self.assertEqual('complete', result['outcomes']['cleanup'])
        self.assertFalse(result['complete'])

    def test_original_audit_field_change_rejects_resume(self) -> None:
        prior = self.prepare()
        (self.task / 'state.md').write_text(self.state_text.replace('tdd: red digest', 'tdd: rewritten digest'))
        self.blocked(self.checkpoint('record', prior), 'protected-content-changed')

    def test_journal_lock_serializes_writers(self) -> None:
        prior = self.prepare()
        lock = Path(prior['journal_path']).with_name('journal.lock')
        with lock.open('a') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.blocked(self.checkpoint('record', prior), 'journal-locked')

    def test_archive_collision_preserves_original_and_destination(self) -> None:
        prior = self.attested(self.clean_actions(self.prepare()))
        destination = self.root / '.ai/tasks/completed' / self.task.name
        destination.mkdir(parents=True)
        (destination / 'retain').write_text('existing\n')
        self.blocked(self.checkpoint('archive', prior), 'archive-collision')
        self.assertTrue((self.task / 'state.md').exists())
        self.assertEqual('existing\n', (destination / 'retain').read_text())

    def test_archive_preserves_manifest_audit_and_relocates_current_links(self) -> None:
        original = {str(p.relative_to(self.task)): p.read_bytes() for p in self.task.rglob('*') if p.is_file()}
        spec_original = self.spec.read_bytes()
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        destination = self.root / '.ai/tasks/completed' / self.task.name
        self.assertFalse(self.task.exists())
        for name, content in original.items():
            expected = content.replace(b'spec_path: .ai/specs/delivery.md', b'spec_path: .ai/specs/completed/delivery.md') if name == 'state.md' else content
            self.assertEqual(expected, (destination / name).read_bytes())
        snapshot = Path(result['snapshot_path'])
        for name, content in original.items():
            self.assertEqual(content, (snapshot / 'task' / name).read_bytes())
        self.assertEqual(spec_original, (self.root / '.ai/specs/completed/delivery.md').read_bytes())
        self.assertIn('../tasks/completed/task-delivery/state.md', (self.root / '.ai/memory/state.md').read_text())
        self.assertEqual(set(original), set(result['manifest']['task_files']))
        self.assertFalse(result['complete'])
        finished = self.checkpoint('finish', result)
        self.assertEqual('complete', finished['status'], finished)
        self.assertEqual('unverified', finished['outcomes']['deployment'])

    def test_old_task_path_resumes_after_archive_and_repeated_finish(self) -> None:
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        resumed = self.call()
        self.assertEqual('ready', resumed['status'], resumed)
        self.assertEqual(str(self.root / '.ai/tasks/completed' / self.task.name), resumed['resolution']['task_path'])
        first = self.checkpoint('finish', result)
        self.assertEqual('complete', first['status'], first)
        again = self.checkpoint('finish', first)
        self.assertEqual('complete', again['status'], again)
        self.assertEqual(first['revision'], again['revision'])

    def test_unfinished_other_phase_keeps_whole_spec_active(self) -> None:
        other = self.task.parent / 'task-later-phase'
        other.mkdir()
        (other / 'state.md').write_text('spec_path: .ai/specs/delivery.md\nflow: full\n## Phases\n- validation: not-started\n')
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        self.assertTrue(self.spec.exists())
        self.assertEqual('active-other-phases', result['outcomes']['spec_archival'])

    def test_symlink_in_task_is_refused_without_following_it(self) -> None:
        outside = self.root / 'outside'
        outside.write_text('retain\n')
        (self.task / 'linked').symlink_to(outside)
        self.blocked(self.call(), 'unsafe-path')

    def test_interrupted_atomic_journal_write_leaves_previous_valid_revision(self) -> None:
        prior = self.prepare()
        before = Path(prior['journal_path']).read_bytes()
        result = self.checkpoint('record', prior, fault='before-journal-replace')
        self.assertEqual('interrupted', result['status'], result)
        self.assertEqual(before, Path(prior['journal_path']).read_bytes())
        self.assertEqual('recorded', self.checkpoint('record', prior)['status'])

    def test_interrupted_task_archive_resumes_from_old_path(self) -> None:
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior, fault='after-task-rename')
        self.assertEqual('interrupted', result['status'], result)
        current = self.call()
        self.assertEqual('ready', current['status'], current)
        resumed = self.call('archive', args=('--authorize', '--expected-revision', current['revision']))
        self.assertEqual('archived', resumed['status'], resumed)

    def test_finish_refuses_unattested_knowledge_and_audit(self) -> None:
        prior = self.clean_actions(self.prepare())
        self.blocked(self.checkpoint('finish', prior), 'required-operation-incomplete')

    def test_remote_plan_uses_exact_live_lease_and_failed_delete_stays_incomplete(self) -> None:
        remote = self.root / 'origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(self.repo, 'remote', 'add', 'origin', str(remote))
        self.git(self.repo, 'push', 'origin', 'main', 'feat/delivery')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        result = self.prepare()
        action = next(a for a in result['actions'] if a['kind'] == 'remote-delete')
        self.assertEqual(['git', '-C', str(self.repo), 'push', f'--force-with-lease=refs/heads/feat/delivery:{self.tip}', 'origin', ':refs/heads/feat/delivery'], action['command'])
        self.git(self.repo, 'branch', '-d', 'feat/delivery')
        recorded = self.checkpoint('record', result)
        self.assertEqual('recorded', recorded['status'], recorded)
        self.assertEqual('incomplete', recorded['outcomes']['cleanup'])
        self.assertIn('remote-delete', [r['kind'] for r in recorded['action_receipts'] if not r['satisfied']])

    def test_remote_tip_drift_is_not_hidden_by_stale_tracking_ref(self) -> None:
        remote = self.root / 'origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(self.repo, 'remote', 'add', 'origin', str(remote))
        self.git(self.repo, 'push', 'origin', 'main', 'feat/delivery')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        prior = self.prepare()
        self.git(self.repo, 'push', 'origin', 'main:feat/delivery')
        self.blocked(self.checkpoint('record', prior), 'remote-tip-changed')

    def test_caller_pr_claim_without_authority_cannot_prove_squash(self) -> None:
        self.git(self.repo, 'checkout', '-b', 'feat/squash', self.base)
        (self.repo / 'squash').write_text('rewrite\n')
        self.git(self.repo, 'add', 'squash')
        self.git(self.repo, 'commit', '-m', 'feat: deliver rewritten product')
        original = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        self.git(self.repo, 'merge', '--squash', 'feat/squash')
        self.git(self.repo, 'commit', '-m', 'feat: integrate rewritten product')
        merged = self.git(self.repo, 'rev-parse', 'HEAD')
        (self.task / 'state.md').write_text(self.state_text.replace(self.tip, original).replace('feat/delivery', 'feat/squash').replace('## Solution Design', '  pr: https://example.invalid/pull/1\n## Solution Design'))
        self.put_evidence(provenance={'kind': 'caller'}, pull_requests=[{'url': 'https://example.invalid/pull/1', 'repository': str(self.repo), 'head_ref': 'feat/squash', 'head_sha': original, 'base_ref': 'main', 'state': 'MERGED', 'merge_commit': merged}])
        self.blocked(self.call(), 'pr-authority-unverified')

    def test_authoritative_matching_squash_receipt_requires_reachable_merge(self) -> None:
        self.git(self.repo, 'checkout', '-b', 'feat/squash', self.base)
        (self.repo / 'squash').write_text('rewrite\n')
        self.git(self.repo, 'add', 'squash')
        self.git(self.repo, 'commit', '-m', 'feat: deliver rewritten product')
        original = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        self.git(self.repo, 'merge', '--squash', 'feat/squash')
        self.git(self.repo, 'commit', '-m', 'feat: integrate rewritten product')
        merged = self.git(self.repo, 'rev-parse', 'HEAD')
        (self.task / 'state.md').write_text(self.state_text.replace(self.tip, original).replace('feat/delivery', 'feat/squash').replace('## Solution Design', '  pr: https://example.invalid/pull/1\n## Solution Design'))
        receipt = {'url': 'https://example.invalid/pull/1', 'repository': str(self.repo), 'head_ref': 'feat/squash', 'head_sha': original, 'base_ref': 'main', 'state': 'MERGED', 'merge_commit': merged, 'merged_at': datetime.now(timezone.utc).isoformat()}
        self.put_evidence(pull_requests=[receipt])
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual('pr', result['repositories'][0]['candidates'][0]['integration_method'])
        receipt['merge_commit'] = original
        self.put_evidence(pull_requests=[receipt])
        self.blocked(self.call(), 'integration-unverified')

    def test_missing_supporting_review_sections_block_completed_phase_marker(self) -> None:
        (self.task / 'state.md').write_text(self.state_text.split('## Code Review')[0])
        self.blocked(self.call(), 'validation-evidence-missing')

    def test_approved_unresolved_fix_blocks_completed_phase_marker(self) -> None:
        text = self.state_text.replace('### Approved\nNone', '### Approved\n1. Repair missing delivery.')
        text = text.replace('fixes-count: 0\nCreated: none', 'fixes-count: 1\nCreated: T-02-fix-delivery')
        (self.task / 'state.md').write_text(text)
        self.blocked(self.call(), 'approved-fix-unresolved')

    def test_failed_acceptance_criterion_blocks_despite_recorded_deferral(self) -> None:
        text = self.state_text.replace('PASS: integration fixture verified.', 'FAIL: delivery is absent.')
        text = text.replace('### Deferred\nNone', '### Deferred\n1. Missing delivery; owner deferred.')
        (self.task / 'state.md').write_text(text)
        self.blocked(self.call(), 'contract-failed')

    def test_open_issue_decision_blocks_completed_phase_marker(self) -> None:
        text = self.state_text.replace('### Findings\nNone', '### Findings\n1. Missing delivery, important.')
        text = text.replace('0 critical, 0 important, 0 optional', '0 critical, 1 important, 0 optional')
        (self.task / 'state.md').write_text(text)
        self.blocked(self.call(), 'issue-decision-incomplete')

    def test_unmatched_normative_requirement_does_not_count_as_verified(self) -> None:
        text = self.state_text.replace('### Acceptance Criteria\n- Product delivery is integrated.', '### Acceptance Criteria\n- Product delivery is integrated.\n- Owner receives a delivery receipt.')
        (self.task / 'state.md').write_text(text)
        self.blocked(self.call(), 'contract-coverage-incomplete')

    def reviewed_contract(self) -> str:
        return (self.state_text
                .replace('- Product delivery is integrated.',
                         '- AC-01 | REQ-01, REQ-02 | Given reviewed product changes, they are integrated.')
                .replace('- Preserve original product history.',
                         '- Preserve original product history and the first recorded release.')
                .replace('- Unrelated local work.',
                         '- Existing standalone calculator and dashboard contracts stay compatible.')
                .replace('| Preserve original product history. | PASS: original commit is reachable. |',
                         '| Original product history and first release retained | PASS | The original commit is reachable. |')
                .replace('| Criterion | Status |\n|---|---|\n| Product delivery is integrated. | PASS: integration fixture verified. |',
                         '| Criterion | Status | Evidence |\n|---|---|---|\n| `AC-01` | PASS | The integration fixture passed. |')
                .replace('| Unrelated local work. | PASS: fixture baseline is intact. |',
                         '| Existing standalone calculator and dashboard compatibility | PASS | Baseline behavior tests passed. |'))

    def test_reviewed_contract_accepts_ids_and_paraphrased_three_column_rows(self) -> None:
        value = self.reviewed_contract()
        (self.task / 'state.md').write_text(value)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual(value, (self.task / 'state.md').read_text())

    def test_reviewed_contract_rejects_missing_and_duplicate_criterion_ids(self) -> None:
        value = self.reviewed_contract()
        for modified, reason in (
            (value.replace('| `AC-01` |', '| AC-99 |'), 'contract-coverage-incomplete'),
            (value.replace(
                '| `AC-01` | PASS | The integration fixture passed. |',
                '| `AC-01` | PASS | The integration fixture passed. |\n| AC-01 | PASS | Duplicate. |'),
             'state-ambiguous'),
            (value.replace('## Contract Check',
                           '- AC-01 | REQ-03 | Given a different request, a receipt is stored.\n## Contract Check'),
             'state-ambiguous'),
        ):
            with self.subTest(reason=reason, modified=modified.split('### Acceptance Criteria')[1][:130]):
                (self.task / 'state.md').write_text(modified)
                self.blocked(self.call(), reason)

    def test_reviewed_contract_rejects_failed_or_ambiguous_paraphrase(self) -> None:
        value = self.reviewed_contract()
        for modified, reason in (
            (value.replace('| PASS | Baseline behavior tests passed.', '| FAIL | The dashboard changed.'),
             'contract-failed'),
            (value.replace('| PASS | The integration fixture passed.', '| FAIL | Integration failed.'),
             'contract-failed'),
            (value.replace(
                '| PASS | Baseline behavior tests passed. |',
                '| PASS | Baseline behavior tests passed. |\n'
                '| Existing standalone calculator and dashboard remain compatible | PASS | Another review. |'),
             'state-ambiguous'),
            (value.replace('Existing standalone calculator and dashboard compatibility', 'Production database access'),
             'contract-coverage-incomplete'),
        ):
            with self.subTest(reason=reason, modified=modified.split('### Off-limits')[-1][:175]):
                (self.task / 'state.md').write_text(modified)
                self.blocked(self.call(), reason)

    def fix_inventory(self, progress_id: str = 'T-02', plan_id: str = 'T-02',
                      status: str = 'reviewed') -> str:
        self.write_state(extra=f'{progress_id} | Repair delivery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
                               f'  branch: feat/delivery\n  base_commit: {self.base}\n  commits: {self.tip}\n')
        plan = self.task / 'plan.md'
        plan.write_text(plan.read_text() + f'| {plan_id} | Repair delivery | T-01 | {status} |\n')
        return (self.state_text.replace('### Approved\nNone', '### Approved\n1. Repair delivery.')
                .replace('fixes-count: 0\nCreated: none', 'fixes-count: 1\nCreated: T-02-fix-delivery'))

    def test_fix_directory_resolves_to_reviewed_short_id(self) -> None:
        (self.task / 'state.md').write_text(self.fix_inventory())
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual(['T-01', 'T-02'],
                         [member['leaf'] for member in result['repositories'][0]['candidates'][0]['members']])

    def test_composite_fix_sibling_resolves_its_suffixed_description_directory(self) -> None:
        self.write_state(extra=(
            '[composite] T-02 | Bundle | rollup: done | integration-validation: complete\n'
            '  children: T-01, T-03\n  blocker: none\n  notes: integration checks passed independently\n'
            'T-03 | Repair seam | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
            f'  branch: feat/delivery\n  base_commit: {self.base}\n  commits: {self.tip}\n'))
        (self.task / 'plan.md').write_text(
            '## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n'
            '| T-01 | Deliver | — | reviewed |\n| T-02 | Bundle | T-01 | reviewed |\n| T-03 | Repair seam | T-01 | reviewed |\n')
        sibling = self.task / 'T-03-fix-seam'
        sibling.mkdir()
        (sibling / 'description.md').write_text(''.join(
            f'## {heading}\n{heading} of the seam repair.\n'
            for heading in ('Goal', 'Context', 'Scope', 'Steps', 'Acceptance Criteria', 'Test Plan')))
        text = self.state_text.replace(
            '## Fix-Tasks\nfixes-created: complete\nfixes-count: 0\nCreated: none\n',
            '## Integration Issues (T-02)\n### Approved\n1. Seam fails\n    Reason: fixed by T-03\n### Deferred\nNone\n'
            '## Fix-Tasks\n### Fix Classification\n'
            '| Issue | Severity | Grouping | Branch |\n|---|---|---|---|\n'
            '| #1 Seam fails | important | dedicated | T-03 |\n'
            'fixes-created: complete\nfixes-count: 1\nCreated: T-03\n')
        (self.task / 'state.md').write_text(text)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        sibling.rename(self.task / 'T-03-seam')
        self.blocked(self.call(), 'approved-fix-unresolved')

    def test_fix_directory_rejects_unreviewed_progress_or_plan(self) -> None:
        value = self.fix_inventory(status='done')
        (self.task / 'state.md').write_text(value)
        self.blocked(self.call(), 'approved-fix-unresolved')
        plan = self.task / 'plan.md'
        plan.write_text(plan.read_text().replace('| done |', '| reviewed |'))
        (self.task / 'state.md').write_text(value.replace(
            'T-02 | Repair delivery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete',
            'T-02 | Repair delivery | atomic-tests: green | atomic-execution: complete | atomic-validation: in-progress'))
        self.blocked(self.call(), 'approved-fix-unresolved')

    def test_fix_inventory_rejects_unknown_and_conflicting_ids(self) -> None:
        value = self.fix_inventory()
        for modified, reason in (
            (value.replace('Created: T-02-fix-delivery', 'Created: T-03-fix-delivery'), 'approved-fix-unresolved'),
            (value.replace('fixes-count: 1\nCreated: T-02-fix-delivery',
                           'fixes-count: 2\nCreated: T-02-fix-delivery, T-02-fix-duplicate'), 'state-ambiguous'),
            (value.replace('## Solution Design',
                           'T-02-fix-other | Another repair | atomic-validation: complete\n## Solution Design'),
             'state-ambiguous'),
        ):
            with self.subTest(reason=reason, created=modified.split('Created: ')[-1].splitlines()[0]):
                (self.task / 'state.md').write_text(modified)
                self.blocked(self.call(), reason)
        (self.task / 'state.md').write_text(value)
        plan = self.task / 'plan.md'
        plan.write_text(plan.read_text() + '| T-02-fix-other | Another repair | T-01 | reviewed |\n')
        self.blocked(self.call(), 'state-ambiguous')

    def test_full_quick_contract_and_review_allow_explicit_delivery_record(self) -> None:
        self.write_state(flow='quick')
        text = self.state_text.replace('## Subtask Progress\nT-01 | Deliver product | atomic-tests: green | atomic-execution: complete | atomic-validation: complete', '## Delivery')
        text = text.replace('## Fix-Tasks\nfixes-created: complete\nfixes-count: 0\nCreated: none\n', '')
        (self.task / 'state.md').write_text(text + QUICK)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual('complete', result['outcomes']['validation'])

    def test_composite_with_all_children_and_integration_review_is_ready(self) -> None:
        self.write_state(extra='[composite] T-02 | Bundle | rollup: done | integration-validation: complete\n  children: T-01\n  blocker: none\n  notes: integration checks passed independently\n')
        (self.task / 'plan.md').write_text('## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n| T-01 | Deliver | — | reviewed |\n| T-02 | Bundle | T-01 | reviewed |\n')
        self.assertEqual('ready', self.call()['status'])

    SUFFIX = ' provenance=retroactive decision=' + 'a1' * 16

    def bound_composite(self, *, branch: bool = True, notes: tuple[str, ...] = ()) -> str:
        import finalization_evidence as evidence

        head = ('[composite] T-02 | Bundle | rollup: done | integration-validation: complete\n'
                '  children: T-01\n  blocker: none\n'
                + ('  branch: feat/delivery\n' if branch else ''))
        self.write_state(extra=head + '  notes: integration checks passed independently\n')
        (self.task / 'plan.md').write_text(
            '## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n'
            '| T-01 | Deliver | — | reviewed |\n| T-02 | Bundle | T-01 | reviewed |\n')
        state = self.state_text
        items = evidence.blocks(state)
        indexed = {item['id']: item for item in items}
        binding, _ = evidence.composite_subject(self.root, self.task, state, indexed['T-02'], indexed, set())
        self.binding = binding
        return self.set_notes(*[note.replace('{binding}', binding) for note in notes])

    def set_notes(self, *notes: str) -> str:
        text = self.state_text.replace(
            '  notes: integration checks passed independently\n',
            '  notes: ' + '; '.join(('integration checks passed independently',) + notes) + '\n')
        (self.task / 'state.md').write_text(text)
        return text

    def binding_refusal(self, rows: dict | None = None, **options: object) -> str | None:
        import finalization_evidence as evidence
        from finalization_support import Refusal

        state = (self.task / 'state.md').read_text()
        items = evidence.blocks(state)
        if rows is not None:
            options['evidence'] = rows
        try:
            evidence.check_composite_bindings(self.root, self.task, state, items, set(), **options)
        except Refusal as error:
            self.assertEqual('composite-incomplete', error.check)
            return error.reason
        return None

    def test_revision_bound_binding_is_accepted_using_only_git_processes(self) -> None:
        import finalization_evidence as evidence

        self.bound_composite(notes=('{binding}',))
        started: list[str] = []
        real = subprocess.Popen

        def record(arguments, *args, **kwargs):
            started.append(os.path.basename(str(arguments[0] if isinstance(arguments, (list, tuple)) else arguments)))
            return real(arguments, *args, **kwargs)

        with mock.patch.object(subprocess, 'Popen', side_effect=record):
            self.assertIsNone(self.binding_refusal())
        self.assertTrue(started)
        self.assertEqual({'git'}, set(started))
        self.assertEqual('ready', self.call()['status'])

    def test_revision_bound_digest_is_stable_when_the_integration_branch_advances(self) -> None:
        self.bound_composite(notes=('{binding}',))
        before = self.binding
        (self.repo / 'later').write_text('unrelated integration work\n')
        self.git(self.repo, 'add', 'later')
        self.git(self.repo, 'commit', '-m', 'feat: advance integration')
        self.bound_composite(notes=('{binding}',))
        self.assertEqual(before, self.binding)
        self.assertIsNone(self.binding_refusal())

    def test_changed_selected_paths_or_children_make_the_binding_stale(self) -> None:
        self.bound_composite(notes=('{binding}',))
        state = (self.task / 'state.md').read_text()
        (self.task / 'state.md').write_text(state.replace('target_files: product', 'target_files: baseline'))
        self.assertEqual('Composite T-02 integration evidence is stale', self.binding_refusal())
        self.blocked(self.call(), 'composite-incomplete')
        (self.task / 'state.md').write_text(state)
        self.assertIsNone(self.binding_refusal())
        (self.task / 'state.md').write_text(state.replace('  children: T-01\n', '  children: T-01, T-03\n').replace(
            '## Solution Design', 'T-03 | Extra | atomic-tests: green | atomic-execution: complete '
            '| atomic-validation: complete\n  target_files: product\n  blocker: none\n  repo: .\n'
            '## Solution Design', 1))
        (self.task / 'plan.md').write_text((self.task / 'plan.md').read_text() + '| T-03 | Extra | T-01 | reviewed |\n')
        self.assertEqual('Composite T-02 integration evidence is stale', self.binding_refusal())

    def test_branchless_suffixless_binding_is_stale_after_a_selected_file_changes(self) -> None:
        self.bound_composite(branch=False, notes=('{binding}',))
        self.assertIsNone(self.binding_refusal())
        (self.repo / 'product').write_text('edited\n')
        self.assertEqual('Composite T-02 integration evidence is stale', self.binding_refusal())
        (self.repo / 'product').write_text('delivered\n')
        self.assertIsNone(self.binding_refusal())

    def test_missing_binding_lacks_current_integration_evidence(self) -> None:
        self.bound_composite(notes=('verification: review T-02 integration none',))
        self.assertEqual('Composite T-02 lacks current integration evidence', self.binding_refusal())

    def test_suffixed_binding_without_authorization_is_not_accepted(self) -> None:
        self.bound_composite(notes=('{binding}' + self.SUFFIX,))
        self.assertEqual('Composite T-02 retroactive binding is not authorized', self.binding_refusal())
        self.blocked(self.call(), 'composite-incomplete')

    def test_suffixed_binding_with_changed_stripped_part_is_stale(self) -> None:
        self.bound_composite(notes=('{binding}' + self.SUFFIX,))
        state = (self.task / 'state.md').read_text()
        (self.task / 'state.md').write_text(state.replace('target_files: product', 'target_files: baseline'))
        self.assertEqual('Composite T-02 integration evidence is stale', self.binding_refusal())

    def test_the_last_binding_decides_between_suffixed_and_suffixless_notes(self) -> None:
        self.bound_composite(notes=('{binding}' + self.SUFFIX, '{binding}'))
        self.assertIsNone(self.binding_refusal())
        self.bound_composite(notes=('{binding}', '{binding}' + self.SUFFIX))
        self.assertEqual('Composite T-02 retroactive binding is not authorized', self.binding_refusal())

    DECISION = 'a1' * 16
    NOT_AUTHORIZED = 'retroactive binding is not authorized'
    PASSED = 'integration validation passed — fixture checks on the combined tree'

    def retro_composite(self, *, branch: bool = True, passed: tuple[str, ...] = (PASSED,)) -> None:
        self.bound_composite(branch=branch, notes=(*passed, '{binding}' + self.SUFFIX))

    def decision(self, **changes: object) -> dict:
        digest = self.binding.split('subject_digest=')[1].split(' ')[0]
        row = {'kind': 'retroactive-binding', 'id': self.DECISION, 'project_root': str(self.root),
               'task_name': self.task.name, 'composites': [{'id': 'T-02', 'subject_digest': digest}],
               'observed_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
               'provenance': 'owner confirmed the retroactive binding in the session'}
        row.update(changes)
        return row

    def decided(self, **changes: object) -> dict:
        return {'schema_version': 1, 'attestations': [self.decision(**changes)]}

    def write_journal(self, name: str, ids: tuple[str, ...], *, location: str = 'todo') -> Path:
        from finalization_archive import identity, journal_path

        original = self.root / '.ai/tasks/todo' / name
        current = self.root / '.ai/tasks' / location / name
        key = identity(self.root, original)
        path = journal_path(self.root, key)
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({
            'schema_version': 1, 'project_root': str(self.root), 'id': key, 'task_original': str(original),
            'task_current': str(current), 'spec_original': str(self.spec), 'spec_current': str(self.spec),
            'snapshot_path': str(path.parent / 'snapshot'), 'repositories': [], 'actions': [],
            'authorization': {'invocation': 'phase-finalize', 'task_path': str(original), 'cleanup': True},
            'retroactive_bindings': [{'composite': 'T-02', 'decision': identifier,
                                      'subject_digest': 'sha256:' + 'e' * 64} for identifier in ids]}))
        return path

    def assert_only_defect_blocks(self, defect: object, **options: object) -> None:
        """The same fixture is accepted with a valid decision, so the named defect is the sole cause."""
        self.assertIsNone(self.binding_refusal(self.decided(), **options), 'control: a valid decision is accepted')
        refusal = self.binding_refusal(defect, **options) if isinstance(defect, dict) else None
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, refusal)

    def test_a_matching_owner_decision_authorizes_the_retroactive_binding(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        self.assertIsNone(self.binding_refusal(self.decided()))
        self.assertEqual('ready', self.call()['status'])

    PREDATES = 'predates the retroactive binding and was not re-verified'

    def accepted_binding_row(self, result: dict) -> dict:
        return {'composite': 'T-02', 'decision': self.DECISION, 'subject_digest': self.binding.split('subject_digest=')[1].split(' ')[0]}

    def test_inspect_lists_an_accepted_retroactive_binding(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual([self.accepted_binding_row(result)], result['retroactive_bindings'])

    def test_inspect_reports_an_empty_list_without_a_retroactive_binding(self) -> None:
        self.bound_composite(notes=('{binding}',))
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual([], result['retroactive_bindings'])
        self.write_state()
        (self.task / 'plan.md').write_text('## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n| T-01 | Deliver | — | reviewed |\n')
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual([], result['retroactive_bindings'])

    def test_the_result_states_that_the_verdict_predates_the_binding(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        limits = self.call()['trust_limitations']
        self.assertTrue(any(self.PREDATES in line for line in limits), limits)
        self.bound_composite(notes=('{binding}',))
        self.assertFalse(any('predates' in line for line in self.call().get('trust_limitations', [])))

    def test_prepare_persists_the_binding_with_its_provenance_and_keeps_the_decision_out_of_attestations(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        result = self.prepare()
        self.assertEqual([self.accepted_binding_row(result)], result['retroactive_bindings'])
        self.assertTrue(any(self.PREDATES in line for line in result['trust_limitations']), result['trust_limitations'])
        journal = json.loads(Path(result['journal_path']).read_text())
        rows = journal['retroactive_bindings']
        self.assertEqual(1, len(rows), rows)
        self.assertEqual(self.accepted_binding_row(result), {key: rows[0].get(key) for key in ('composite', 'decision', 'subject_digest')})
        self.assertEqual('owner confirmed the retroactive binding in the session', rows[0]['provenance'])
        self.assertEqual(str(self.root), rows[0]['project_root'])
        self.assertEqual(self.task.name, rows[0]['task_name'])
        self.assertNotIn('retroactive-binding', journal.get('attestations', {}))
        self.assertNotIn(self.DECISION, json.dumps(journal.get('attestations', {})))

    def test_the_persisted_binding_is_what_the_single_use_scan_reads(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        self.prepare()
        self.assertTrue(self.single_use('task-other'))
        self.assertFalse(self.single_use(self.task.name))

    def single_use(self, name: str) -> bool:
        import finalization_evidence as evidence

        return evidence.retroactive_decision_used_elsewhere(self.root, self.root / '.ai/tasks/todo' / name, self.DECISION)

    def test_a_later_command_still_reports_the_binding_from_the_journal(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        prepared = self.prepare()
        again = self.call()
        self.assertEqual(prepared['retroactive_bindings'], again['retroactive_bindings'])
        self.assertTrue(any(self.PREDATES in line for line in again['trust_limitations']), again)
        recorded = self.checkpoint('record', prepared)
        self.assertEqual(prepared['retroactive_bindings'], recorded['retroactive_bindings'], recorded)
        self.assertNotIn('retroactive-binding', recorded['attestations'])
        self.assertTrue(any(self.PREDATES in line for line in recorded['trust_limitations']), recorded)

    def test_a_decision_next_to_other_attestations_does_not_weaken_their_checks(self) -> None:
        self.retro_composite()
        bad = {'kind': 'knowledge', 'observed_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
               'source_tips': {}, 'task_path': 'elsewhere', 'result': 'pass', 'provenance': 'not bound to the task'}
        self.put_evidence(attestations=[self.decision(), bad])
        prepared = self.prepare()
        recorded = self.checkpoint('record', prepared)
        self.assertNotIn('knowledge', recorded.get('attestations', {}), recorded)
        self.assertEqual('unverified', recorded['outcomes']['knowledge'])

    def test_a_journal_without_the_field_stays_valid_and_reports_an_empty_list(self) -> None:
        self.bound_composite(notes=('{binding}',))
        prepared = self.prepare()
        path = Path(prepared['journal_path'])
        journal = json.loads(path.read_text())
        journal.pop('retroactive_bindings', None)
        path.write_text(json.dumps(journal))
        again = self.call()
        self.assertEqual('ready', again['status'], again)
        self.assertEqual([], again['retroactive_bindings'])

    def test_repeated_prepare_keeps_one_journal_entry_per_binding(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        first = self.prepare()
        again = self.call('prepare', args=('--authorize', '--expected-revision', first['revision']))
        self.assertIn(again['status'], {'prepared', 'recovery-required'}, again)
        journal = json.loads(Path(first['journal_path']).read_text())
        self.assertEqual(1, len(journal['retroactive_bindings']))

    def commit_product(self, content: str) -> None:
        (self.repo / 'product').write_text(content)
        self.git(self.repo, 'add', 'product')
        self.git(self.repo, 'commit', '-m', 'feat: change the selected file')

    def journal_of(self, prepared: dict) -> tuple[Path, dict]:
        path = Path(prepared['journal_path'])
        return path, json.loads(path.read_text())

    def test_post_prepare_phases_use_the_binding_verified_at_prepare(self) -> None:
        self.bound_composite(branch=False, notes=('{binding}',))
        prepared = self.prepare()
        self.commit_product('edited after prepare\n')
        self.assertEqual('ready', self.call()['status'])
        self.commit_product('delivered\n')
        prior = self.attested(self.clean_actions(prepared))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        self.commit_product('edited again after completion\n')
        again = self.call(target=Path(completed['resolution']['task_path']))
        self.assertEqual('ready', again['status'], again)

    def test_the_binding_is_persisted_at_prepare_with_the_digest_of_the_notes(self) -> None:
        self.bound_composite(branch=False, notes=('{binding}',))
        _, journal = self.journal_of(self.prepare())
        rows = journal.get('composite_bindings')
        self.assertIsInstance(rows, list, journal.keys())
        self.assertEqual([{'composite': 'T-02', 'binding': self.binding}], [
            {key: row.get(key) for key in ('composite', 'binding')} for row in rows])

    def test_before_prepare_a_stale_digest_is_still_refused(self) -> None:
        self.bound_composite(branch=False, notes=('{binding}',))
        self.commit_product('edited before prepare\n')
        self.blocked(self.call(), 'composite-incomplete')
        self.blocked(self.call('prepare', args=('--authorize', '--expected-revision', 'absent')),
                     'composite-incomplete')

    def test_a_tampered_persisted_binding_is_refused(self) -> None:
        self.bound_composite(branch=False, notes=('{binding}',))
        prepared = self.prepare()
        path, journal = self.journal_of(prepared)
        self.assertIn('composite_bindings', journal)
        journal['composite_bindings'][0]['binding'] = journal['composite_bindings'][0]['binding'].replace(
            'subject_digest=sha256:', 'subject_digest=sha256:0', 1)
        path.write_text(json.dumps(journal))
        self.commit_product('edited after prepare\n')
        self.blocked(self.call(), 'composite-incomplete')

    def test_a_completed_retroactively_bound_task_reinspects_without_evidence(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        prepared = self.prepare()
        self.put_evidence()
        again = self.call()
        self.assertEqual('ready', again['status'], again)
        self.assertEqual(prepared['retroactive_bindings'], again['retroactive_bindings'])
        prior = self.attested(self.clean_actions(prepared))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        self.put_evidence()
        final = self.call(target=Path(completed['resolution']['task_path']))
        self.assertEqual('ready', final['status'], final)
        self.assertEqual(prepared['retroactive_bindings'], final['retroactive_bindings'])

    def test_without_a_journal_and_without_evidence_a_retroactive_binding_is_refused(self) -> None:
        self.retro_composite()
        self.put_evidence()
        result = self.call()
        self.blocked(result, 'composite-incomplete')
        self.assertIn('Composite T-02 ' + self.NOT_AUTHORIZED, json.dumps(result['failures']))

    def test_a_persisted_retroactive_row_must_match_the_digest_in_the_notes(self) -> None:
        self.retro_composite()
        self.put_evidence(attestations=[self.decision()])
        prepared = self.prepare()
        path, journal = self.journal_of(prepared)
        journal['retroactive_bindings'][0]['subject_digest'] = 'sha256:' + '0' * 64
        path.write_text(json.dumps(journal))
        self.put_evidence()
        result = self.call()
        self.blocked(result, 'composite-incomplete')

    def test_a_persisted_retroactive_binding_cannot_become_a_plain_note(self) -> None:
        self.retro_composite()
        digest = self.binding.split('subject_digest=')[1].split(' ')[0]
        plain = self.state_text_now().replace(self.SUFFIX, '')
        self.set_notes_text(plain)
        stored = {'composite': 'T-02', 'binding': self.binding, 'retroactive': True}
        row = {'composite': 'T-02', 'decision': self.DECISION, 'subject_digest': digest, 'revision': None,
               'provenance': 'owner confirmed the retroactive binding in the session'}
        for label, journal in {'flagged row': {'composite_bindings': [stored]},
                               'retroactive row': {'composite_bindings': [{**stored, 'retroactive': False}],
                                                   'retroactive_bindings': [row]}}.items():
            with self.subTest(label=label):
                self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(journal=journal))

    def test_a_persisted_retroactive_binding_still_needs_a_passing_validation_note(self) -> None:
        self.retro_composite(passed=('integration validation NEEDS WORK — criterion unmet',))
        digest = self.binding.split('subject_digest=')[1].split(' ')[0]
        row = {'composite': 'T-02', 'decision': self.DECISION, 'subject_digest': digest, 'revision': None,
               'provenance': 'owner confirmed the retroactive binding in the session'}
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED,
                         self.binding_refusal(journal={'retroactive_bindings': [row]}))

    def test_a_malformed_retroactive_note_is_refused_not_crashed(self) -> None:
        self.bound_composite(notes=())
        self.set_notes('verification: integration passed' + self.SUFFIX)
        self.assertEqual('Composite T-02 integration evidence is stale', self.binding_refusal())

    def test_a_note_edited_after_prepare_differs_from_the_persisted_binding(self) -> None:
        self.bound_composite(branch=False, notes=('{binding}',))
        stored = {'composite': 'T-02', 'binding': self.binding.replace('subject_digest=sha256:', 'subject_digest=sha256:0', 1)}
        self.assertEqual('Composite T-02 persisted binding differs from its recorded integration evidence',
                         self.binding_refusal(journal={'composite_bindings': [stored]}))

    def test_the_decision_is_threaded_through_validation_and_its_details(self) -> None:
        import finalization_evidence as evidence
        from finalization_support import Refusal

        self.retro_composite()
        state = (self.task / 'state.md').read_text()
        rows = self.decided()
        for function in (evidence.validation, evidence.validation_details):
            with self.subTest(function=function.__name__):
                function(state, self.task, canonical=False, before_completion=False, archive_audit=False, evidence=rows)
                with self.assertRaises(Refusal) as refused:
                    function(state, self.task, canonical=False, before_completion=False, archive_audit=False)
                self.assertIn(self.NOT_AUTHORIZED, refused.exception.reason)

    def test_a_missing_decision_blocks_the_retroactive_binding(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        for rows in (None, {'schema_version': 1, 'attestations': []}):
            with self.subTest(rows=rows):
                self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(rows))
        self.put_evidence(attestations=[])
        result = self.call()
        self.blocked(result, 'composite-incomplete')
        self.assertIn(self.NOT_AUTHORIZED, [item['reason'] for item in result['failures']][0])

    def test_every_decision_defect_blocks_the_retroactive_binding(self) -> None:
        self.retro_composite()
        digest = self.decision()['composites'][0]['subject_digest']
        defects = {
            'other task name': {'task_name': 'task-other'},
            'task name by location': {'task_name': '.ai/tasks/todo/' + self.task.name},
            'other project root': {'project_root': str(self.root / 'elsewhere')},
            'other composite': {'composites': [{'id': 'T-09', 'subject_digest': digest}]},
            'different digest': {'composites': [{'id': 'T-02', 'subject_digest': 'sha256:' + '0' * 64}]},
            'no composites': {'composites': []},
            'composites not a list': {'composites': {'id': 'T-02', 'subject_digest': digest}},
            'other kind': {'kind': 'knowledge'},
            'uppercase id': {'id': self.DECISION.upper()},
            'other id': {'id': 'b2' * 16},
            'short id': {'id': self.DECISION[:-1]},
            'empty provenance': {'provenance': '   '},
            'missing provenance': {'provenance': None},
            'undated observation': {'observed_at': 'yesterday'},
            'observation without a zone': {'observed_at': '2026-01-01T00:00:00'},
        }
        for label, changes in defects.items():
            with self.subTest(defect=label):
                self.assert_only_defect_blocks(self.decided(**changes))

    def test_a_decision_in_a_row_that_is_not_an_object_never_authorizes(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        for junk in ('text', 7, None, ['retroactive-binding']):
            with self.subTest(junk=junk):
                self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED,
                                 self.binding_refusal({'schema_version': 1, 'attestations': [junk]}))

    def test_a_native_mode_task_never_receives_a_retroactive_binding(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided(), native=False), 'control: recorded repository mode')
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.decided(), native=True))

    def test_the_latest_integration_validation_note_must_be_a_pass(self) -> None:
        for label, notes in {
            'needs work after a pass': (self.PASSED, 'integration validation NEEDS WORK — criterion unmet'),
            'due after a pass': (self.PASSED, 'integration validation due (description holds ## Acceptance Criteria)'),
            'only needs work': ('integration validation NEEDS WORK — criterion unmet',),
            'no integration validation note': (),
            'a pass that does not begin the note': ('children passed; the integration validation passed later',),
        }.items():
            with self.subTest(label=label):
                self.retro_composite(passed=notes)
                self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.decided()))
        self.retro_composite(passed=('integration validation NEEDS WORK — criterion unmet', self.PASSED))
        self.assertIsNone(self.binding_refusal(self.decided()), 'a later pass supersedes an earlier failure')

    def test_a_review_marker_anywhere_in_the_state_blocks_the_retroactive_binding(self) -> None:
        import finalization_evidence as evidence

        self.retro_composite()
        control = self.state_text_now()
        self.assertIsNone(self.binding_refusal(self.decided()))
        for marker in ('verification: review T-02 integration none — blocked',
                       'verification: review T-02 integration none', 'verification: withdrawn T-02 integration none'):
            with self.subTest(marker=marker, place='composite notes'):
                self.set_notes_text(control.replace('integration validation passed', marker + '; integration validation passed', 1))
                # A blocked integration review is refused earlier, by its own existing check.
                expected = ('Composite T-02 latest integration review is blocked' if marker.endswith('blocked')
                            else 'Composite T-02 ' + self.NOT_AUTHORIZED)
                self.assertEqual(expected, self.binding_refusal(self.decided()))
            with self.subTest(marker=marker, place='leaf notes'):
                self.set_notes_text(control.replace('notes: tdd: red digest', 'notes: ' + marker + '; tdd: red digest', 1))
                self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.decided()))
        self.set_notes_text(control)
        self.assertIsNone(self.binding_refusal(self.decided()))
        self.assertFalse(evidence.state_holds_review_marker(control))

    def state_text_now(self) -> str:
        return (self.task / 'state.md').read_text()

    def set_notes_text(self, text: str) -> None:
        (self.task / 'state.md').write_text(text)

    def test_the_review_marker_predicate_excludes_integration_bindings_and_keeps_the_old_one(self) -> None:
        import finalization_evidence as evidence

        binding = 'verification: integration T-02 subject_digest=sha256:' + 'b' * 64 + ' active_children=T-01'
        for text, review, legacy in (
                ('  notes: ' + binding, False, True),
                ('  notes: verification: review T-02 integration none', True, True),
                ('  notes: verification: withdrawn T-02 integration none', True, True),
                ('  notes: integration validation passed', False, False),
                ('  notes: verification: reviewer notes', False, False),
                ('  notes: x; verification: integration T-02 y; verification: review T-02 z', True, True)):
            with self.subTest(text=text):
                self.assertEqual(review, evidence.state_holds_review_marker(text))
                self.assertEqual(legacy, evidence.has_review_markers(text))

    def test_a_decision_id_used_by_another_tasks_journal_blocks_the_binding(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        self.write_journal('task-other', (self.DECISION,))
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.decided()))
        self.put_evidence(attestations=[self.decision()])
        self.blocked(self.call(), 'composite-incomplete')

    def test_a_decision_id_used_by_another_completed_task_blocks_the_binding(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        self.write_journal('task-other', ('c3' * 16, self.DECISION), location='completed')
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.decided()))

    def test_the_same_tasks_journal_may_repeat_the_decision_id(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        self.write_journal(self.task.name, (self.DECISION,))
        self.assertIsNone(self.binding_refusal(self.decided()), 'a retried finalization repeats its decision')

    def test_the_same_tasks_journal_after_its_move_to_the_completed_location_may_repeat_the_decision(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        self.write_journal(self.task.name, (self.DECISION,), location='completed')
        self.assertIsNone(self.binding_refusal(self.decided()))

    def archived_retroactive(self, *, marker: bool = False) -> None:
        """A task with a retroactive binding note, moved to the completed location."""
        self.retro_composite()
        text = self.state_text_now()
        if marker:
            text = text.replace('- validation: complete\n', '- validation: complete\n- finalization: complete\n', 1)
        (self.task / 'state.md').write_text(text)
        destination = self.root / '.ai/tasks/completed' / self.task.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        self.task.rename(destination)
        self.task = destination

    def persisted_row(self, **changes: object) -> dict:
        row = {'composite': 'T-02', 'decision': self.DECISION,
               'subject_digest': self.binding.split('subject_digest=')[1].split(' ')[0],
               'provenance': 'owner confirmed the retroactive binding in the session', 'revision': None,
               'project_root': str(self.root), 'task_name': self.task.name}
        row.update(changes)
        return row

    def archive_journal(self, name: str, rows: list[dict]) -> Path:
        path = self.write_journal(name, (), location='completed')
        document = json.loads(path.read_text())
        document['retroactive_bindings'] = rows
        path.write_text(json.dumps(document))
        return path

    def audit_refusal(self) -> str | None:
        import finalization_evidence as evidence
        from finalization_support import Refusal

        try:
            evidence.validation((self.task / 'state.md').read_text(), self.task, canonical=False,
                                before_completion=False, archive_audit=True)
        except Refusal as error:
            return error.reason
        return None

    def test_the_archive_audit_accepts_a_moved_task_with_its_persisted_decision(self) -> None:
        self.archived_retroactive()
        self.assertIn(self.NOT_AUTHORIZED, self.audit_refusal() or '', 'control: no journal yet')
        self.archive_journal(self.task.name, [self.persisted_row()])
        self.assertIsNone(self.audit_refusal())

    def test_the_archive_audit_accepts_a_finalized_task_with_its_persisted_decision(self) -> None:
        self.archived_retroactive(marker=True)
        self.archive_journal(self.task.name, [self.persisted_row()])
        self.assertIsNone(self.audit_refusal())
        self.assertIn(self.NOT_AUTHORIZED, self.without_journals() or '')

    def without_journals(self) -> str | None:
        import shutil

        shutil.rmtree(self.root / '.ai/context/finalization')
        return self.audit_refusal()

    def test_the_archive_audit_refuses_a_binding_without_a_journal(self) -> None:
        self.archived_retroactive(marker=True)
        self.assertIn(self.NOT_AUTHORIZED, self.audit_refusal() or '')
        self.archive_journal(self.task.name, [self.persisted_row()])
        self.assertIsNone(self.audit_refusal(), 'control: the matching decision is accepted')

    def test_the_archive_audit_refuses_every_mismatching_persisted_decision(self) -> None:
        self.archived_retroactive(marker=True)
        self.archive_journal(self.task.name, [self.persisted_row()])
        self.assertIsNone(self.audit_refusal(), 'control: the matching decision is accepted')
        import shutil
        shutil.rmtree(self.root / '.ai/context/finalization')
        for changes in ({'task_name': 'task-other'}, {'project_root': '/elsewhere'},
                        {'subject_digest': 'sha256:' + 'f' * 64}, {'decision': 'b2' * 16},
                        {'revision': 'c' * 40}, {'composite': 'T-09'}):
            with self.subTest(changes=changes):
                self.archive_journal(self.task.name, [self.persisted_row(**changes)])
                self.assertIn(self.NOT_AUTHORIZED, self.audit_refusal() or '')
                import shutil
                shutil.rmtree(self.root / '.ai/context/finalization')

    def test_the_archive_audit_ignores_a_journal_naming_another_task(self) -> None:
        self.archived_retroactive(marker=True)
        self.archive_journal(self.task.name, [self.persisted_row()])
        self.assertIsNone(self.audit_refusal(), 'control: the matching decision is accepted')
        import shutil
        shutil.rmtree(self.root / '.ai/context/finalization')
        self.archive_journal('task-other', [self.persisted_row(task_name='task-other')])
        self.assertIn(self.NOT_AUTHORIZED, self.audit_refusal() or '')

    def test_the_archive_audit_finds_the_decision_among_several_journals(self) -> None:
        self.archived_retroactive(marker=True)
        self.archive_journal(self.task.name, [self.persisted_row()])
        from finalization_archive import identity, journal_path
        other = journal_path(self.root, identity(self.root, self.root / '.ai/tasks/todo/task-other'))
        other.parent.mkdir(parents=True)
        document = json.loads(next((self.root / '.ai/context/finalization').glob(f'*/journal.json')).read_text())
        document.update({'id': identity(self.root, self.root / '.ai/tasks/todo/task-other'),
                         'task_original': str(self.root / '.ai/tasks/todo/task-other'),
                         'task_current': str(self.root / '.ai/tasks/completed/task-other'),
                         'snapshot_path': str(other.parent / 'snapshot'), 'retroactive_bindings': [],
                         'authorization': {'invocation': 'phase-finalize', 'cleanup': True,
                                           'task_path': str(self.root / '.ai/tasks/todo/task-other')}})
        other.write_text(json.dumps(document))
        self.assertIsNone(self.audit_refusal())

    def test_other_journals_that_do_not_hold_the_decision_id_do_not_block(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        self.write_journal('task-other', ('c3' * 16,))
        self.assertIsNone(self.binding_refusal(self.decided()))

    def test_a_branchless_composite_decision_without_a_revision_is_not_authorized(self) -> None:
        self.retro_composite(branch=False)
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.decided()))
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal({
            'schema_version': 1, 'attestations': [self.decision(composites=[{
                'id': 'T-02', 'subject_digest': self.decision()['composites'][0]['subject_digest']}])]}))
        self.put_evidence(attestations=[self.decision()])
        self.blocked(self.call(), 'composite-incomplete')

    def revision_composite(self, revision: str, *, suffix_revision: str | None = None,
                           recorded_base: str | None = None) -> str:
        """A branchless composite whose note binds the selected paths at the revision and names it in the suffix."""
        import finalization_evidence as evidence

        self.bound_composite(branch=False)
        if recorded_base is not None:
            (self.task / 'state.md').write_text(
                self.state_text_now().replace(f'base_commit: {self.base}', f'base_commit: {recorded_base}'))
            self.state_text = self.state_text_now()
        state = self.state_text_now()
        indexed = {item['id']: item for item in evidence.blocks(state)}
        binding, _ = evidence.composite_subject(self.root, self.task, state, indexed['T-02'], indexed, set(),
                                                revision=revision)
        self.binding = binding
        named = revision if suffix_revision is None else suffix_revision
        self.set_notes(self.PASSED, binding + self.SUFFIX + ' revision=' + named)
        return binding

    def revision_rows(self, revision: object, binding: str, **changes: object) -> dict:
        digest = binding.split('subject_digest=')[1].split(' ')[0]
        entry: dict = {'id': 'T-02', 'subject_digest': digest}
        if revision is not None:
            entry['revision'] = revision
        return {'schema_version': 1, 'attestations': [self.decision(**{'composites': [entry], **changes})]}

    def assert_revision_refused(self, rows: dict) -> None:
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(rows))

    def test_a_branchless_composite_binding_at_a_reachable_descendant_commit_is_authorized(self) -> None:
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        binding = self.revision_composite(head)
        rows = self.revision_rows(head, binding)
        self.assertIsNone(self.binding_refusal(rows))
        printed = self.subject_cli('--composite-subject', 'T-02', '--composite-revision', head)
        self.assertEqual(0, printed.returncode, printed.stderr)
        self.assertEqual(binding + '\n', printed.stdout)
        self.put_evidence(attestations=rows['attestations'])
        self.assertEqual('ready', self.call()['status'])
        (self.repo / 'product').write_text('edited after the decision\n')
        self.assertIsNone(self.binding_refusal(rows))
        self.assertEqual(printed.stdout, self.subject_cli(
            '--composite-subject', 'T-02', '--composite-revision', head).stdout)
        # The edited checkout is itself reported as dirty; the binding must stay accepted.
        self.assertEqual(['worktree-dirty'], [item['check'] for item in self.call().get('failures', [])])

    def test_a_branchless_composite_binding_at_the_delivery_tip_and_at_the_recorded_base_is_authorized(self) -> None:
        for revision in (self.tip, self.base):
            with self.subTest(revision=revision):
                binding = self.revision_composite(revision)
                self.assertIsNone(self.binding_refusal(self.revision_rows(revision, binding)))

    def test_a_branchless_composite_revision_decision_defects_block_the_binding(self) -> None:
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        binding = self.revision_composite(head)
        self.assertIsNone(self.binding_refusal(self.revision_rows(head, binding)), 'control: a valid decision')
        for label, revision in (('no revision', None), ('abbreviated', head[:12]), ('uppercase', head.upper()),
                                ('unknown commit', '0' * 40), ('not a commit id', 'main'),
                                ('another commit', self.tip), ('not text', 7), ('empty', '')):
            with self.subTest(defect=label):
                self.assert_revision_refused(self.revision_rows(revision, binding))

    def test_a_suffix_revision_that_differs_from_the_decision_blocks_the_binding(self) -> None:
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        binding = self.revision_composite(head)
        self.assertIsNone(self.binding_refusal(self.revision_rows(head, binding)), 'control: matching revisions')
        self.revision_composite(head, suffix_revision=self.tip)
        self.assert_revision_refused(self.revision_rows(head, binding))
        self.set_notes_text(self.state_text_now().replace(' revision=' + self.tip, ''))
        self.assert_revision_refused(self.revision_rows(head, binding))

    def test_a_commit_not_reachable_from_the_integration_branch_blocks_the_binding(self) -> None:
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        control = self.revision_composite(head)
        self.assertIsNone(self.binding_refusal(self.revision_rows(head, control)), 'control: an integrated commit')
        self.git(self.repo, 'checkout', '-b', 'feat/not-integrated', self.base)
        (self.repo / 'product').write_text('delivered on a branch that is never integrated\n')
        self.git(self.repo, 'add', 'product')
        self.git(self.repo, 'commit', '-m', 'feat: deliver on a side branch')
        side = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        binding = self.revision_composite(side)
        self.assert_revision_refused(self.revision_rows(side, binding))

    def test_a_commit_that_is_not_a_descendant_of_the_recorded_base_blocks_the_binding(self) -> None:
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        control = self.revision_composite(head, recorded_base=self.tip)
        self.assertIsNone(self.binding_refusal(self.revision_rows(head, control)), 'control: a descendant of the base')
        self.assertIsNone(self.binding_refusal(self.revision_rows(self.tip, self.revision_composite(
            self.tip, recorded_base=self.tip))), 'control: the base itself')
        binding = self.revision_composite(self.base, recorded_base=self.tip)
        self.assert_revision_refused(self.revision_rows(self.base, binding))

    def test_the_oldest_common_base_of_several_leaves_bounds_the_revision(self) -> None:
        import finalization_evidence as evidence

        self.bound_composite(branch=False)
        later = (f'T-03 | Second | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
                 f'  last_action: independently reviewed\n  target_files: product\n  blocker: none\n'
                 f'  notes: tdd: red digest — product behavior verified\n  branch: feat/delivery\n'
                 f'  base_branch: main\n  base_commit: {self.tip}\n  commits: {self.tip} feat: deliver product\n')
        state = self.state_text_now().replace('  children: T-01\n', '  children: T-01, T-03\n').replace(
            '## Solution Design', later + '## Solution Design', 1)
        (self.task / 'state.md').write_text(state)
        (self.task / 'plan.md').write_text((self.task / 'plan.md').read_text() + '| T-03 | Second | T-01 | reviewed |\n')
        indexed = {item['id']: item for item in evidence.blocks(state)}
        binding, _ = evidence.composite_subject(self.root, self.task, state, indexed['T-02'], indexed, set(),
                                                revision=self.base)
        self.set_notes_text(state.replace('  notes: integration checks passed independently',
                                          '  notes: integration checks passed independently; ' + self.PASSED + '; '
                                          + binding + self.SUFFIX + ' revision=' + self.base))
        self.binding = binding
        self.assertIsNone(self.binding_refusal(self.revision_rows(self.base, binding)),
                          'the oldest of the leaf bases is the lower bound')

    def test_a_branchless_composite_spanning_two_repositories_is_never_authorized(self) -> None:
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        control = self.revision_composite(head)
        self.assertIsNone(self.binding_refusal(self.revision_rows(head, control)), 'control: one owning repository')
        self.bound_composite(branch=False)
        source = self.root / 'service'
        source.mkdir()
        for name in ('.git', '.gitignore', 'baseline', 'product'):
            (self.root / name).rename(source / name)
        second = self.root / 'client'
        self.init_repo(second)
        client_base = self.git(second, 'rev-parse', 'HEAD')
        (second / 'client').write_text('delivered\n')
        self.git(second, 'add', 'client')
        self.git(second, 'commit', '-m', 'feat: deliver client')
        leaf = (f'T-03 | Client | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
                f'  last_action: independently reviewed\n  target_files: client\n  blocker: none\n'
                f'  notes: tdd: red digest — client behavior verified\n  repo: client\n  branch: feat/client\n'
                f'  base_branch: main\n  base_commit: {client_base}\n  commits: {client_base} feat: deliver client\n')
        state = self.state_text_now().replace('## Phases', '## Repositories\n- repo: service | base_branch: main\n'
                                              '- repo: client | base_branch: main\n## Phases')
        state = state.replace('  branch: feat/delivery\n  base_branch: main\n  base_commit: ' + self.base,
                              '  repo: service\n  branch: feat/delivery\n  base_branch: main\n  base_commit: ' + self.base, 1)
        state = state.replace('  children: T-01\n', '  children: T-01, T-03\n').replace(
            '## Solution Design', leaf + '## Solution Design', 1)
        (self.task / 'state.md').write_text(state)
        (self.task / 'plan.md').write_text((self.task / 'plan.md').read_text() + '| T-03 | Client | T-01 | reviewed |\n')
        service_head = self.git(source, 'rev-parse', 'HEAD')
        import finalization_evidence as evidence
        indexed = {item['id']: item for item in evidence.blocks(state)}
        plain, _ = evidence.composite_subject(self.root, self.task, state, indexed['T-02'], indexed, set())
        (self.task / 'state.md').write_text(state.replace(
            '  notes: integration checks passed independently',
            '  notes: integration checks passed independently; ' + plain))
        self.assertIsNone(self.binding_refusal(), 'control: the two-repository binding without a suffix')
        (self.task / 'state.md').write_text(state.replace(
            '  notes: integration checks passed independently',
            '  notes: integration checks passed independently; ' + self.PASSED + '; ' + plain
            + self.SUFFIX + ' revision=' + service_head))
        self.assert_revision_refused(self.revision_rows(service_head, plain))

    def test_a_future_observation_time_never_authorizes_a_retroactive_binding(self) -> None:
        self.retro_composite()
        future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat().replace('+00:00', 'Z')
        self.assert_only_defect_blocks(self.decided(observed_at=future))

    def test_a_composite_named_twice_within_one_decision_never_authorizes(self) -> None:
        self.retro_composite()
        digest = self.decision()['composites'][0]['subject_digest']
        self.assert_only_defect_blocks(self.decided(composites=[
            {'id': 'T-02', 'subject_digest': digest}, {'id': 'T-02', 'subject_digest': digest}]))

    def test_two_decision_rows_with_the_same_id_never_authorize(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()), 'control: one decision row')
        twice = {'schema_version': 1, 'attestations': [self.decision(), self.decision()]}
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(twice))

    def test_an_unrelated_attestation_never_authorizes_a_retroactive_binding(self) -> None:
        self.retro_composite()
        self.assertIsNone(self.binding_refusal(self.decided()))
        rows = {'schema_version': 1, 'attestations': [{
            'kind': 'knowledge', 'task_path': str(self.task), 'observed_at': '2026-01-01T00:00:00Z',
            'provenance': 'independent fixture reviewer', 'result': 'pass'}]}
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(rows))

    def two_composites(self, second_suffix: str) -> None:
        import finalization_evidence as evidence

        leaf = (f'T-03 | Second | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
                f'  last_action: independently reviewed\n  target_files: product\n  blocker: none\n'
                f'  notes: tdd: red digest — product behavior verified\n  branch: feat/delivery\n'
                f'  base_branch: main\n  base_commit: {self.base}\n  commits: {self.tip} feat: deliver product\n')
        composites = ''.join(
            f'[composite] {name} | Bundle | rollup: done | integration-validation: complete\n'
            f'  children: {child}\n  blocker: none\n  branch: feat/delivery\n  notes: @{name}@\n'
            for name, child in (('T-02', 'T-01'), ('T-04', 'T-03')))
        self.write_state(extra=leaf + composites)
        (self.task / 'plan.md').write_text(
            '## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n| T-01 | Deliver | — | reviewed |\n'
            '| T-02 | Bundle | T-01 | reviewed |\n| T-03 | Second | — | reviewed |\n| T-04 | Other | T-03 | reviewed |\n')
        state = self.state_text
        items = evidence.blocks(state)
        indexed = {item['id']: item for item in items}
        bindings = {name: evidence.composite_subject(self.root, self.task, state, indexed[name], indexed, set())[0]
                    for name in ('T-02', 'T-04')}
        self.binding = bindings['T-02']
        for name, binding in bindings.items():
            note = self.PASSED + '; ' + binding + (self.SUFFIX if name == 'T-02' else second_suffix)
            state = state.replace(f'@{name}@', note)
        (self.task / 'state.md').write_text(state)
        self.digests = {name: binding.split('subject_digest=')[1].split(' ')[0] for name, binding in bindings.items()}

    def rows_for(self, *names: str) -> dict:
        base = self.decision()
        return {'schema_version': 1, 'attestations': [
            {**base, 'id': self.DECISION if name == 'T-02' else 'b2' * 16,
             'composites': [{'id': name, 'subject_digest': self.digests[name]}]} for name in names]}

    def test_two_composites_where_one_is_unauthorized_name_the_unauthorized_one(self) -> None:
        self.two_composites(' provenance=retroactive decision=' + 'b2' * 16)
        self.assertIsNone(self.binding_refusal(self.rows_for('T-02', 'T-04')), 'control: both authorized')
        self.assertEqual('Composite T-04 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.rows_for('T-02')))
        self.assertEqual('Composite T-02 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.rows_for('T-04')))

    def test_each_nested_composite_needs_its_own_integration_validation_note(self) -> None:
        self.two_composites(' provenance=retroactive decision=' + 'b2' * 16)
        control = self.state_text_now()
        self.assertIsNone(self.binding_refusal(self.rows_for('T-02', 'T-04')))
        (self.task / 'state.md').write_text(control.replace(
            self.PASSED, 'integration validation NEEDS WORK — criterion unmet', 2).replace(
            'integration validation NEEDS WORK — criterion unmet', self.PASSED, 1))
        self.assertEqual('Composite T-04 ' + self.NOT_AUTHORIZED, self.binding_refusal(self.rows_for('T-02', 'T-04')))

    def test_provenance_suffix_is_split_from_the_computed_binding(self) -> None:
        import finalization_evidence as evidence

        base = 'verification: integration T-02 subject_digest=sha256:' + 'b' * 64 + ' active_children=T-01'
        revision = ' revision=' + 'c' * 40
        self.assertEqual((base, None), evidence.split_binding_provenance(base))
        self.assertEqual((base, self.SUFFIX), evidence.split_binding_provenance(base + self.SUFFIX))
        self.assertEqual((base, self.SUFFIX + revision),
                         evidence.split_binding_provenance(base + self.SUFFIX + revision))
        for malformed in (self.SUFFIX[:-1], self.SUFFIX + ' extra', self.SUFFIX + ' revision=' + 'c' * 39,
                          ' provenance=retroactive decision=' + 'A' * 32):
            with self.subTest(malformed=malformed):
                self.assertEqual((base + malformed, None), evidence.split_binding_provenance(base + malformed))

    EVIDENCE = Path(__file__).with_name('finalization_evidence.py')

    def subject_cli(self, *options: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(self.EVIDENCE), str(self.task / 'state.md'), *options],
                              capture_output=True, text=True, env=self.environment())

    def assert_usage_error(self, result: subprocess.CompletedProcess) -> None:
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertEqual('', result.stdout)
        self.assertIn('--composite-revision', result.stderr)
        self.assertNotIn('unrecognized arguments', result.stderr)

    def test_composite_revision_prints_the_binding_at_the_commit_unchanged_by_checkout_edits(self) -> None:
        self.bound_composite(branch=False)
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        plain = self.subject_cli('--composite-subject', 'T-02')
        self.assertEqual(0, plain.returncode, plain.stderr)
        first = self.subject_cli('--composite-subject', 'T-02', '--composite-revision', head)
        self.assertEqual(0, first.returncode, first.stderr)
        self.assertEqual(plain.stdout, first.stdout)
        self.assertIn('verification: integration T-02 subject_digest=sha256:', first.stdout)
        (self.repo / 'product').write_text('edited after the commit\n')
        edited = self.subject_cli('--composite-subject', 'T-02')
        self.assertNotEqual(first.stdout, edited.stdout)
        second = self.subject_cli('--composite-subject', 'T-02', '--composite-revision', head)
        self.assertEqual(0, second.returncode, second.stderr)
        self.assertEqual(first.stdout, second.stdout)

    def test_composite_revision_binds_the_selected_paths_at_each_commit(self) -> None:
        self.bound_composite(branch=False)
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        at_head = self.subject_cli('--composite-subject', 'T-02', '--composite-revision', head)
        self.assertEqual(0, at_head.returncode, at_head.stderr)
        earlier = self.subject_cli('--composite-subject', 'T-02', '--composite-revision', self.tip)
        self.assertEqual(0, earlier.returncode, earlier.stderr)
        self.assertEqual(at_head.stdout, earlier.stdout)
        absent = self.subject_cli('--composite-subject', 'T-02', '--composite-revision', self.base)
        self.assertTrue(absent.returncode != 0 or absent.stdout != at_head.stdout, absent.stdout)

    def test_composite_revision_with_surface_prints_the_snapshot_at_the_commit(self) -> None:
        self.bound_composite(branch=False)
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        result = self.subject_cli('--composite-subject', 'T-02', '--composite-surface',
                                  '--composite-revision', head)
        self.assertEqual(0, result.returncode, result.stderr)
        plain = self.subject_cli('--composite-subject', 'T-02', '--composite-revision', head)
        self.assertEqual(json.loads(result.stdout)['binding'], plain.stdout.strip())

    def test_composite_revision_is_refused_for_a_revision_bound_composite(self) -> None:
        self.bound_composite(branch=True)
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        self.assert_usage_error(self.subject_cli('--composite-subject', 'T-02', '--composite-revision', head))

    def test_composite_revision_is_refused_without_a_composite_subject(self) -> None:
        self.bound_composite(branch=False)
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        self.assert_usage_error(self.subject_cli('--composite-revision', head))

    def test_composite_revision_must_be_a_full_commit_known_to_the_repository(self) -> None:
        self.bound_composite(branch=False)
        head = self.git(self.repo, 'rev-parse', 'HEAD')
        for bad in (head[:12], head.upper(), 'z' * 40, 'main', '0' * 40, head + '0'):
            with self.subTest(revision=bad):
                self.assert_usage_error(self.subject_cli('--composite-subject', 'T-02', '--composite-revision', bad))

    def test_plain_composite_subject_output_is_unchanged_by_the_new_option(self) -> None:
        self.bound_composite(branch=False)
        plain = self.subject_cli('--composite-subject', 'T-02')
        self.assertEqual(0, plain.returncode, plain.stderr)
        self.assertEqual(self.binding + '\n', plain.stdout)
        branch_bound = self.bound_composite(branch=True)
        plain = self.subject_cli('--composite-subject', 'T-02')
        self.assertEqual(0, plain.returncode, plain.stderr)
        self.assertEqual(self.binding + '\n', plain.stdout)

    def test_stack_pr_merged_into_feature_is_not_integration_delivery(self) -> None:
        self.git(self.repo, 'checkout', '-b', 'feat/next', 'feat/delivery')
        (self.repo / 'next').write_text('second stack leaf\n')
        self.git(self.repo, 'add', 'next')
        self.git(self.repo, 'commit', '-m', 'feat: extend delivery')
        tip = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'feat/delivery')
        self.git(self.repo, 'merge', '--no-ff', 'feat/next', '-m', 'merge: integrate stacked leaf')
        feature_merge = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        text = self.state_text.replace(self.tip, tip).replace('branch: feat/delivery', 'branch: feat/next')
        (self.task / 'state.md').write_text(text.replace('## Solution Design', '  pr: https://example.invalid/pull/2\n## Solution Design'))
        self.put_evidence(pull_requests=[{'url': 'https://example.invalid/pull/2', 'repository': str(self.repo), 'head_ref': 'feat/next', 'head_sha': tip, 'base_ref': 'feat/delivery', 'state': 'MERGED', 'merge_commit': feature_merge, 'merged_at': datetime.now(timezone.utc).isoformat()}])
        self.blocked(self.call(), 'integration-unverified')

    def test_required_deployment_without_dated_revision_environment_evidence_blocks_finish(self) -> None:
        self.spec.write_text(self.spec.read_text() + '\n## Delivery Contract\ndeployment: required\n')
        prior = self.attested(self.clean_actions(self.prepare()))
        prior = self.checkpoint('archive', prior)
        self.assertEqual('archived', prior['status'], prior)
        self.blocked(self.checkpoint('finish', prior), 'deployment-unverified')

    def test_clean_owned_checkout_plans_switch_before_local_deletion(self) -> None:
        self.git(self.repo, 'checkout', 'feat/delivery')
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual('checkout', result['actions'][0]['kind'])
        self.assertEqual(['git', '-C', str(self.repo), 'switch', '--no-overwrite-ignore', 'main'], result['actions'][0]['command'])
        self.assertEqual('feat/delivery', self.git(self.repo, 'branch', '--show-current'))

    def test_local_integration_behind_live_remote_gets_safe_refresh_plan(self) -> None:
        remote = self.root / 'origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(self.repo, 'remote', 'add', 'origin', str(remote))
        self.git(self.repo, 'push', 'origin', 'main', 'feat/delivery')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        target = self.git(self.repo, 'rev-parse', 'main')
        self.git(self.repo, 'checkout', 'feat/delivery')
        self.git(self.repo, 'branch', '-f', 'main', self.base)
        self.git(self.repo, 'branch', '--set-upstream-to=origin/main', 'main')
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        refresh = next(action for action in result['actions'] if action['kind'] == 'refresh')
        self.assertEqual(target, refresh['expected_tip'])
        self.assertEqual(target, result['repositories'][0]['integration']['tip'])
        self.assertEqual(self.base, self.git(self.repo, 'rev-parse', 'main'))

    def test_journal_owned_tracked_state_phase_edit_is_safe_on_integration_checkout(self) -> None:
        self.git(self.repo, 'add', '-f', '.ai')
        self.git(self.repo, 'commit', '-m', 'docs: record reviewed delivery')
        prior = self.prepare()
        value = (self.task / 'state.md').read_text().replace('## Phases\n', '## Phases\n- finalization: in-progress\n')
        (self.task / 'state.md').write_text(value)
        result = self.checkpoint('record', prior)
        self.assertEqual('recorded', result['status'], result)
        self.assertEqual('incomplete', result['outcomes']['cleanup'])

    def test_tracked_task_archive_resumes_without_allowing_unrelated_edits(self) -> None:
        self.git(self.repo, 'add', '-f', '.ai')
        self.git(self.repo, 'commit', '-m', 'docs: record reviewed delivery')
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        finished = self.checkpoint('finish', result)
        self.assertEqual('complete', finished['status'], finished)
        (self.repo / 'baseline').write_text('unrelated local work\n')
        self.blocked(self.call(), 'worktree-dirty')

    def test_existing_archive_requires_explicit_evidence_and_can_be_adopted(self) -> None:
        destination = self.root / '.ai/tasks/completed' / self.task.name
        destination.parent.mkdir(parents=True)
        self.task.rename(destination)
        completed_spec = self.root / '.ai/specs/completed/delivery.md'
        completed_spec.parent.mkdir()
        self.spec.rename(completed_spec)
        state_path = destination / 'state.md'
        state_path.write_text(state_path.read_text().replace('spec_path: .ai/specs/delivery.md', 'spec_path: .ai/specs/completed/delivery.md'))
        files = {str(path.relative_to(destination)): hashlib.sha256(path.read_bytes()).hexdigest() for path in destination.rglob('*') if path.is_file()}
        self.put_evidence(adoption={'task_path': str(destination), 'original_task_path': str(self.task),
            'original_spec_path': str(self.spec), 'observed_at': datetime.now(timezone.utc).isoformat(),
            'provenance': 'independent operator verified preexisting archive', 'task_files': files,
            'spec_sha256': hashlib.sha256(completed_spec.read_bytes()).hexdigest()})
        result = self.call('prepare', target=destination, args=('--authorize', '--expected-revision', 'absent'))
        if result['status'] == 'recovery-required':
            self.write_recovery_packs(result)
            result = self.call('prepare', target=destination, args=('--authorize', '--expected-revision', result['revision']))
        self.assertEqual('prepared', result['status'], result)
        self.assertEqual(str(self.task), result['resolution']['original_task_path'])
        self.assertFalse(result['complete'])
        self.assertIn('adopt', ' '.join(result['trust_limitations']).lower())

    def test_ancestry_proof_still_records_actual_closed_unmerged_pr_outcome(self) -> None:
        value = self.state_text.replace('## Solution Design', '  pr: https://example.invalid/pull/3\n## Solution Design')
        (self.task / 'state.md').write_text(value)
        self.put_evidence(pull_requests=[{'url': 'https://example.invalid/pull/3', 'repository': str(self.repo),
            'head_ref': 'feat/delivery', 'head_sha': self.tip, 'base_ref': 'main', 'state': 'CLOSED',
            'merge_commit': None, 'merged_at': None}])
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        candidate = result['repositories'][0]['candidates'][0]
        self.assertEqual('ancestry', candidate['integration_method'])
        self.assertIsInstance(candidate['pr_receipt'], dict, 'Recorded PR outcome is missing')
        self.assertEqual('CLOSED', candidate['pr_receipt']['state'])
        self.assertIsNone(candidate['pr_receipt']['merge_commit'])

    def test_recorded_pr_without_readable_authoritative_outcome_blocks_even_with_ancestry(self) -> None:
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: https://example.invalid/pull/3\n## Solution Design'))
        self.blocked(self.call(), 'pr-authority-unverified')

    def test_shared_fix_branch_members_collapse_to_unique_maximal_recorded_tip(self) -> None:
        self.git(self.repo, 'checkout', 'feat/delivery')
        (self.repo / 'fix').write_text('review repair\n')
        self.git(self.repo, 'add', 'fix')
        self.git(self.repo, 'commit', '-m', 'fix: address delivery review')
        final_tip = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        self.git(self.repo, 'merge', '--no-ff', 'feat/delivery', '-m', 'merge: integrate reviewed repair')
        block = f'T-02 | Review repair | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n  branch: feat/delivery\n  base_branch: main\n  base_commit: {self.tip}\n  commits: {final_tip} fix: address delivery review\n  blocker: none\n  notes: independent repair review passed\n'
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', block + '## Solution Design'))
        (self.task / 'plan.md').write_text('## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n| T-01 | Deliver | — | reviewed |\n| T-02 | Review repair | T-01 | reviewed |\n')
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        candidates = result['repositories'][0]['candidates']
        self.assertEqual(1, len(candidates))
        self.assertEqual(final_tip, candidates[0]['original_tip'])
        self.assertEqual(2, len(candidates[0]['members']))
        self.assertEqual(1, sum(action['kind'] == 'local-delete' for action in result['actions']))

    def test_shared_branch_reads_each_recorded_pull_request_once_per_assessment(self) -> None:
        import finalization_evidence as evidence

        url = 'https://github.com/fixture-org/product/pull/142'
        first, rest = self.state_text.split('T-01 | ', 1)
        member, contract = rest.split('## Solution Design', 1)
        member += f'  pr: {url}\n'
        (self.task / 'state.md').write_text(first + 'T-01 | ' + member + 'T-02 | ' + member
                                           + '## Solution Design' + contract)
        plan = self.task / 'plan.md'
        plan.write_text(plan.read_text() + '| T-02 | Review repair | T-01 | reviewed |\n')
        pull = {'url': url, 'repository': str(self.repo), 'state': 'MERGED', 'head_ref': 'feat/delivery',
                'head_sha': self.tip, 'base_ref': 'main'}
        with mock.patch.object(evidence, 'pr_evidence', return_value=pull) as read:
            result = evidence.assess(self.root, self.task, self.spec, {})
        candidate = result['repositories'][0]['candidates'][0]
        self.assertEqual(2, len(candidate['members']))
        self.assertEqual(1, read.call_count)
        self.assertEqual([pull], candidate['pr_receipts'])

    def test_undiscovered_future_spec_phase_prevents_whole_spec_archive(self) -> None:
        self.spec.write_text(self.spec.read_text() + '\n## Phase 1\nDelivered capability.\n## Phase 2\nUndelivered future capability.\n')
        value = self.state_text.replace('flow: full', 'flow: full\nactive_phase: 1\nspec_phase_count: 2')
        (self.task / 'state.md').write_text(value)
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        self.assertTrue(self.spec.exists())
        self.assertEqual('active-other-phases', result['outcomes']['spec_archival'])

    def test_historical_pointer_and_phase_examples_remain_immutable(self) -> None:
        historical = '\n## Historical Examples\n```markdown\nspec_path: legacy-spec.md\n- finalization: not-started\n```\n'
        (self.task / 'state.md').write_text(self.state_text + historical)
        prior = self.prepare()
        (self.task / 'state.md').write_text(self.state_text + historical.replace('legacy-spec.md', 'rewritten-spec.md'))
        self.blocked(self.checkpoint('record', prior), 'protected-content-changed')

    def test_changed_spec_requirements_reject_archival_without_losing_recovery(self) -> None:
        prior = self.prepare()
        original = self.spec.read_bytes()
        self.spec.write_text(self.spec.read_text() + '- Additional requirement.\n')
        self.blocked(self.checkpoint('record', prior), 'requirements-changed')
        self.assertEqual(original, (Path(prior['snapshot_path']) / 'spec.md').read_bytes())

    def test_spec_destination_collision_blocks_before_task_move(self) -> None:
        prior = self.attested(self.clean_actions(self.prepare()))
        collision = self.root / '.ai/specs/completed/delivery.md'
        collision.parent.mkdir()
        collision.write_text('Unrelated archived specification.\n')
        self.blocked(self.checkpoint('archive', prior), 'archive-collision')
        self.assertTrue(self.task.is_dir())
        self.assertEqual('Unrelated archived specification.\n', collision.read_text())

    def test_after_replace_interruption_requires_new_actual_revision(self) -> None:
        prior = self.prepare()
        interrupted = self.checkpoint('record', prior, fault='after-journal-replace')
        self.assertEqual('interrupted', interrupted['status'], interrupted)
        self.blocked(self.checkpoint('record', prior), 'revision-conflict')
        current = self.call()
        self.assertEqual('ready', current['status'], current)
        self.assertEqual('recorded', self.checkpoint('record', current)['status'])

    def test_remote_cleanup_requires_and_records_both_actual_deletions(self) -> None:
        remote = self.root / 'origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(self.repo, 'remote', 'add', 'origin', str(remote))
        self.git(self.repo, 'push', 'origin', 'main', 'feat/delivery')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        prior = self.prepare()
        self.git(self.repo, 'branch', '-d', 'feat/delivery')
        partial = self.checkpoint('record', prior)
        action = next(a for a in partial['actions'] if a['kind'] == 'remote-delete')
        result = subprocess.run(action['command'], capture_output=True, text=True, env=self.environment())
        self.assertEqual(0, result.returncode, result.stderr)
        complete = self.checkpoint('record', partial)
        self.assertEqual('recorded', complete['status'], complete)
        self.assertEqual('complete', complete['outcomes']['cleanup'])
        self.assertTrue(all(row['satisfied'] for row in complete['action_receipts']))
        self.assertTrue(any(not row['satisfied'] for observation in complete['action_history'] for row in observation))

    def test_ff_refresh_postcondition_records_exact_advertised_tip(self) -> None:
        remote = self.root / 'origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(self.repo, 'remote', 'add', 'origin', str(remote))
        self.git(self.repo, 'push', 'origin', 'main', 'feat/delivery')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        target = self.git(self.repo, 'rev-parse', 'main')
        self.git(self.repo, 'checkout', 'feat/delivery')
        self.git(self.repo, 'branch', '-f', 'main', self.base)
        self.git(self.repo, 'branch', '--set-upstream-to=origin/main', 'main')
        prior = self.prepare()
        for action in prior['actions']:
            if action['kind'] in {'checkout', 'refresh'}:
                result = subprocess.run(action['command'], capture_output=True, text=True, env=self.environment())
                self.assertEqual(0, result.returncode, result.stderr)
        recorded = self.checkpoint('record', prior)
        self.assertEqual('recorded', recorded['status'], recorded)
        self.assertEqual('complete', recorded['outcomes']['checkout'])
        self.assertEqual(target, self.git(self.repo, 'rev-parse', 'main'))
        self.assertTrue(all(row['satisfied'] for row in recorded['action_receipts'] if row['kind'] in {'checkout', 'refresh'}))

    def test_quick_state_without_delivery_section_uses_explicit_original_receipts(self) -> None:
        self.write_state(flow='quick')
        start = self.state_text.index('## Subtask Progress')
        end = self.state_text.index('## Solution Design')
        value = self.state_text[:start] + self.state_text[end:]
        value = value.replace('## Fix-Tasks\nfixes-created: complete\nfixes-count: 0\nCreated: none\n', '')
        (self.task / 'state.md').write_text(value + QUICK)
        self.put_evidence(delivery_records=[{'task_path': str(self.task), 'observed_at': datetime.now(timezone.utc).isoformat(),
            'provenance': 'independent operator original-ref ownership record', 'branch': 'feat/delivery',
            'base_branch': 'main', 'base_commit': self.base, 'commits': self.tip}])
        self.assertEqual('ready', self.call()['status'])

    def test_parent_traversal_target_is_refused(self) -> None:
        target = self.task / '..' / self.task.name
        self.blocked(self.call(target=target), 'unsafe-path')

    def test_archive_rebases_moved_relative_links_and_current_spec_index(self) -> None:
        description = self.task / 'T-01-deliver/description.md'
        description.write_text(description.read_text() + '\n[Specification](../../../../specs/delivery.md)\n')
        self.spec.write_text(self.spec.read_text() + '\n## References\n[Current state](../memory/state.md)\n')
        index = self.root / '.ai/specs/README.md'
        index.write_text('# Current specifications\n[Delivery](delivery.md)\n')
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        destination = self.root / '.ai/tasks/completed' / self.task.name
        self.assertIn('../../../../specs/completed/delivery.md', (destination / 'T-01-deliver/description.md').read_text())
        self.assertIn('../../memory/state.md', (self.root / '.ai/specs/completed/delivery.md').read_text())
        self.assertIn('(completed/delivery.md)', index.read_text())
        self.assertIn('(delivery.md)', (Path(prior['snapshot_path']) / 'current-links/.ai/specs/README.md').read_text())
        self.assertEqual('complete', self.checkpoint('finish', result)['status'])

    def test_archive_preserves_previous_accepted_index_snapshot(self) -> None:
        from finalization_archive import pointer_plans
        from finalization_support import Refusal, digest

        relative = '.ai/specs/README.md'
        index = self.root / relative
        saved = self.root / '.ai/snapshot'
        journal = dict(task_original=str(self.task), spec_original=str(self.spec), snapshot_path=str(saved))

        def plan():
            plans = pointer_plans(self.root, journal, self.root / '.ai/tasks/completed' / self.task.name,
                                  self.root / '.ai/specs/completed' / self.spec.name, True)
            return [item for item in plans if item['path'] == relative]

        before = b'[Delivery](delivery.md)\n'
        after = before + b'Other planned work\n'
        index.write_bytes(before)
        first, = plan()
        index.write_bytes(after)
        with self.assertRaises(Refusal) as missing:
            plan()
        self.assertEqual('snapshot-conflict', missing.exception.check)
        journal['knowledge_change_history'] = [[dict(path=relative, after_sha256=digest(before))]]
        journal['knowledge_changes'] = [dict(path=relative, after_sha256=digest(after))]
        second, = plan()
        self.assertEqual(before, Path(first['snapshot']).read_bytes())
        self.assertEqual(after, Path(second['snapshot']).read_bytes())
        self.assertEqual([second], plan())
        Path(second['snapshot']).write_bytes(b'changed')
        with self.assertRaises(Refusal) as changed:
            plan()
        self.assertEqual('snapshot-conflict', changed.exception.check)

    def test_archive_keeps_ignored_checkpoint_tree_byte_exact_and_private(self) -> None:
        patterns = (
            '/.ai/tasks/*/*/checkpoints/\n'
            '/.ai/context/finalization/*/snapshot/task/checkpoints/\n'
        )
        (self.repo / '.gitignore').write_text('evidence.json\n' + patterns)
        checkpoints = self.task / 'checkpoints'
        report = checkpoints / 'reports/event.md'
        report.parent.mkdir(parents=True)
        (checkpoints / 'empty').mkdir()
        report.write_bytes(
            b'# Original checkpoint report\n\n'
            b'[Specification](../../../../../specs/delivery.md)\n'
            b'[Historical evidence](missing-historical-report.md)\n'
            b'[Outside checkpoint](../../../../../../retired-outside-evidence.md)\n'
        )
        (checkpoints / 'attempts').mkdir()
        (checkpoints / 'attempts/attempt.json').write_bytes(b'{"original":"evidence"}\n')
        description = self.task / 'T-01-deliver/description.md'
        description.write_text(description.read_text() + '\n[Specification](../../../../specs/delivery.md)\n')
        original = {path.relative_to(checkpoints).as_posix(): path.read_bytes()
                    for path in checkpoints.rglob('*') if path.is_file()}
        directories = sorted(path.relative_to(checkpoints).as_posix()
                             for path in checkpoints.rglob('*') if path.is_dir())
        original_description = description.read_bytes()
        self.git(self.repo, 'add', '.gitignore', '.ai')
        self.git(self.repo, 'commit', '-m', 'docs: retain reviewed knowledge with private checkpoints')
        self.assertEqual('', self.git(self.repo, 'ls-files', '--', str(checkpoints)))
        for relative in original:
            self.git(self.repo, 'check-ignore', '--', str(checkpoints / relative))
        prior = self.attested(self.clean_actions(self.prepare()))
        snapshot = Path(prior['snapshot_path']) / 'task/checkpoints'
        for relative, content in original.items():
            self.assertEqual(content, (snapshot / relative).read_bytes())
            self.git(self.repo, 'check-ignore', '--', str(snapshot / relative))
            self.assertEqual(hashlib.sha256(content).hexdigest(),
                             prior['manifest']['task_files']['checkpoints/' + relative])
        self.assertEqual(directories, sorted(path.relative_to(snapshot).as_posix()
                                           for path in snapshot.rglob('*') if path.is_dir()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        destination = self.root / '.ai/tasks/completed' / self.task.name
        archived = destination / 'checkpoints'
        self.assertFalse(checkpoints.exists())
        self.assertEqual(original, {path.relative_to(archived).as_posix(): path.read_bytes()
                                    for path in archived.rglob('*') if path.is_file()})
        self.assertEqual(directories, sorted(path.relative_to(archived).as_posix()
                                           for path in archived.rglob('*') if path.is_dir()))
        for relative, content in original.items():
            self.assertEqual(content, (snapshot / relative).read_bytes())
            self.git(self.repo, 'check-ignore', '--', str(archived / relative))
        self.assertEqual(original_description.replace(b'specs/delivery.md', b'specs/completed/delivery.md'),
                         (destination / 'T-01-deliver/description.md').read_bytes())
        journal = json.loads(Path(result['journal_path']).read_bytes())
        self.assertFalse(any(row['kind'] == 'task' and row['name'].startswith('checkpoints/')
                             for row in journal['archive_intent']['moving_links']))
        self.assertEqual(prior['manifest'], result['manifest'])
        self.assertEqual('complete', self.checkpoint('finish', result)['status'])

    def test_archive_pins_retired_sources_only_in_a_verified_historical_review(self) -> None:
        from finalization_archive import moving_link_plans
        from finalization_support import Refusal

        self.git(self.repo, 'rm', 'baseline')
        self.git(self.repo, 'commit', '-m', 'chore: retire historical source')
        integrated = self.git(self.repo, 'rev-parse', 'HEAD')
        journal = {
            'task_original': str(self.task), 'spec_original': str(self.spec),
            'manifest': {'task_files': ['state.md']},
            'repositories': [{
                'path': str(self.repo), 'integration': {'branch': 'main', 'tip': integrated},
                'hosting_identity': {'host': 'github.com', 'repository': 'fixture-org/product'},
            }],
        }
        source = (
            '### Implementation review — 2026-11-06\n\n'
            f'- **Verified source scope:** main at `{self.base}`; original review.\n'
            '- **Sources:** [Archived evidence](../../baseline#detail).\n'
        )
        task_archive = self.root / '.ai/tasks/completed' / self.task.name
        spec_archive = self.root / '.ai/specs/completed' / self.spec.name

        def plan():
            return moving_link_plans(self.root, journal, self.task, self.spec, task_archive, spec_archive)

        self.spec.write_text(source)
        record, = plan()
        expected = f'https://github.com/fixture-org/product/blob/{self.base}/baseline#detail'
        self.assertEqual(source.replace('../../baseline#detail', expected), record['after_text'])
        self.assertEqual(source, self.spec.read_text())
        crlf = source.replace('\n', '\r\n').encode()
        self.spec.write_bytes(crlf)
        exact, = plan()
        self.assertEqual(hashlib.sha256(crlf).hexdigest(), exact['before_sha256'])
        self.assertEqual(crlf.replace(b'../../baseline#detail', expected.encode()), exact['after_text'].encode())
        preserved = source.replace('2026-11-06', '2026-11-06 (preserved verbatim)')
        self.spec.write_text(preserved)
        pinned, = plan()
        self.assertEqual(preserved.replace('../../baseline#detail', expected), pinned['after_text'])
        self.assertEqual(preserved, self.spec.read_text())
        for invalid in (
            preserved.replace('preserved verbatim', 'unverified'),
            preserved.replace(self.base, self.base[:7]),
            preserved.replace('**Sources:**', '**Current sources:**'),
            source.replace('Implementation review', 'Current review'),
            source.replace('**Sources:**', '**Current sources:**'),
            source.replace(self.base, self.base[:7]),
            source.replace(self.base, integrated),
            source + f'- **Verified source scope:** main at `{integrated}`; conflicting review.\n',
        ):
            with self.subTest(invalid=invalid):
                self.spec.write_text(invalid)
                with self.assertRaises(Refusal) as caught:
                    plan()
                self.assertEqual('archive-link-broken', caught.exception.check)
        self.spec.write_text(source)
        journal['repositories'][0].pop('hosting_identity')
        with self.assertRaises(Refusal) as caught:
            plan()
        self.assertEqual('archive-link-broken', caught.exception.check)

    def test_broken_relative_link_blocks_before_any_archive_move(self) -> None:
        description = self.task / 'T-01-deliver/description.md'
        description.write_text(description.read_text() + '\n[Missing](missing-evidence.md)\n')
        prior = self.attested(self.clean_actions(self.prepare()))
        self.blocked(self.checkpoint('archive', prior), 'archive-link-broken')
        self.assertTrue(self.task.is_dir())
        self.assertTrue(self.spec.is_file())

    def keep_spec_in_place_with_references(self, references: str) -> str:
        self.write_state('\n## Deferred\n- Optional review finding deferred by the owner.\n')
        value = self.spec.read_text() + '\n## References\n' + references
        self.spec.write_text(value)
        return value

    def test_archive_leaves_unaffected_links_of_a_spec_kept_in_place_byte_exact(self) -> None:
        original = self.keep_spec_in_place_with_references(
            '[Retired workflow](../../workflows/retired-review.md)\n'
            '[Current state](./../memory/state.md)\n'
            '[Delivery state](../tasks/todo/task-delivery/state.md)\n')
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        self.assertEqual('unfinished-scope', result['outcomes']['spec_archival'])
        self.assertFalse((self.root / '.ai/specs/completed' / self.spec.name).exists())
        self.assertEqual(original.replace('../tasks/todo/task-delivery/state.md',
                                          '../tasks/completed/task-delivery/state.md'), self.spec.read_text())
        self.assertEqual('complete', self.checkpoint('finish', result)['status'])

    def test_archive_rewrites_task_links_of_a_spec_kept_in_place(self) -> None:
        original = self.keep_spec_in_place_with_references(
            '[Delivery plan](../tasks/todo/task-delivery/plan.md#subtasks)\n')
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        self.assertEqual('unfinished-scope', result['outcomes']['spec_archival'])
        self.assertEqual(original.replace('../tasks/todo/task-delivery/plan.md#subtasks',
                                          '../tasks/completed/task-delivery/plan.md#subtasks'), self.spec.read_text())
        self.assertEqual('complete', self.checkpoint('finish', result)['status'])

    def test_broken_relative_link_in_a_moving_spec_blocks_before_any_archive_move(self) -> None:
        value = self.spec.read_text() + '\n## References\n[Retired workflow](../../workflows/retired-review.md)\n'
        self.spec.write_text(value)
        prior = self.attested(self.clean_actions(self.prepare()))
        self.blocked(self.checkpoint('archive', prior), 'archive-link-broken')
        self.assertTrue(self.task.is_dir())
        self.assertEqual(value, self.spec.read_text())
        self.assertFalse((self.root / '.ai/specs/completed' / self.spec.name).exists())

    def test_historical_progress_and_historical_sections_remain_exact(self) -> None:
        historical = '## Historical\n- [Original delivery](../tasks/todo/task-delivery/state.md)\n'
        progress = self.root / '.ai/memory/progress.md'
        progress.write_text(historical)
        architecture = self.root / '.ai/memory/architecture.md'
        architecture.write_text('## Current\n- [Delivery](../tasks/todo/task-delivery/state.md)\n' + historical)
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        self.assertEqual(historical, progress.read_text())
        self.assertIn('## Current\n- [Delivery](../tasks/completed/task-delivery/state.md)', architecture.read_text())
        self.assertTrue(architecture.read_text().endswith(historical))

    def test_protected_state_link_needing_rebase_blocks_archive_explicitly(self) -> None:
        value = self.state_text + '\n## Current References\n[Specification](../../../specs/delivery.md)\n'
        (self.task / 'state.md').write_text(value)
        prior = self.attested(self.clean_actions(self.prepare()))
        self.blocked(self.checkpoint('archive', prior), 'protected-state-link-relocation-required')
        self.assertEqual(value, (self.task / 'state.md').read_text())
        self.assertTrue(self.spec.exists())

    def test_historical_state_archive_links_remain_byte_exact(self) -> None:
        history = '## Original review\n[Original specification](../../../specs/delivery.md)\n'
        (self.task / 'state-archive.md').write_text(history)
        prior = self.attested(self.clean_actions(self.prepare()))
        result = self.checkpoint('archive', prior)
        self.assertEqual('archived', result['status'], result)
        destination = self.root / '.ai/tasks/completed' / self.task.name
        self.assertEqual(history, (destination / 'state-archive.md').read_text())

    def github_pr_fixture(self, number: int = 142, *, returned_owner: str = 'fixture-org',
                          exit_code: int = 0) -> Path:
        remote = self.root / '.ai/fixture-origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(self.repo, 'remote', 'add', 'origin', 'https://github.com/fixture-org/product.git')
        self.git(self.repo, 'config', 'url.' + remote.as_uri() + '.insteadOf', 'https://github.com/fixture-org/product.git')
        self.git(self.repo, 'push', 'origin', 'main', 'feat/delivery')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        tools = self.root / '.ai/fixture-tools'
        tools.mkdir()
        call_log = self.root / '.ai/fixture-gh-call.json'
        row = {'url': f'https://github.com/{returned_owner}/product/pull/{number}', 'state': 'CLOSED',
               'baseRefName': 'main', 'headRefName': 'feat/delivery', 'headRefOid': self.tip,
               'mergeCommit': None, 'mergedAt': None}
        executable = tools / 'gh'
        executable.write_text('#!' + sys.executable + '\nimport json, sys\nfrom pathlib import Path\n'
                              + 'Path(' + repr(str(call_log)) + ').write_text(json.dumps(sys.argv[1:]))\n'
                              + 'print(' + repr(json.dumps(row)) + ')\n'
                              + 'raise SystemExit(' + str(exit_code) + ')\n')
        executable.chmod(0o755)
        self.fixture_path = str(tools) + os.pathsep + os.environ.get('PATH', '')
        self.put_evidence(provenance={'kind': 'caller'})
        return call_log

    def test_ignored_untracked_checkout_collision_refuses_and_preserves_bytes(self) -> None:
        cache = self.repo / 'local-cache'
        cache.write_bytes(b'integration-owned cache\n')
        self.git(self.repo, 'add', 'local-cache')
        self.git(self.repo, 'commit', '-m', 'chore: add integration cache')
        self.git(self.repo, 'checkout', 'feat/delivery')
        (self.repo / '.git/info/exclude').write_text('local-cache\n')
        private_bytes = b'private ignored cache\x00must survive\n'
        cache.write_bytes(private_bytes)
        result = self.call()
        self.blocked(result, 'checkout-path-collision')
        self.assertEqual(private_bytes, cache.read_bytes())
        self.assertEqual('feat/delivery', self.git(self.repo, 'branch', '--show-current'))
        self.assertFalse(any(action['kind'] == 'checkout' for action in result.get('actions', [])))

    def test_returned_checkout_command_preserves_ignored_file_created_after_inspection(self) -> None:
        cache = self.repo / 'local-cache'
        cache.write_text('integration-owned cache\n')
        self.git(self.repo, 'add', 'local-cache')
        self.git(self.repo, 'commit', '-m', 'chore: add integration cache')
        self.git(self.repo, 'checkout', 'feat/delivery')
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        action = next(action for action in result['actions'] if action['kind'] == 'checkout')
        self.assertIn('--no-overwrite-ignore', action['command'])
        (self.repo / '.git/info/exclude').write_text('local-cache\n')
        private_bytes = b'late private ignored bytes\x00retain\n'
        cache.write_bytes(private_bytes)
        attempted = subprocess.run(action['command'], env=self.environment(), capture_output=True, text=True)
        self.assertNotEqual(0, attempted.returncode, attempted.stdout + attempted.stderr)
        self.assertEqual(private_bytes, cache.read_bytes())
        self.assertEqual('feat/delivery', self.git(self.repo, 'branch', '--show-current'))

    def test_interrupted_archive_rechecks_new_active_spec_reference_before_spec_move(self) -> None:
        prior = self.attested(self.clean_actions(self.prepare()))
        interrupted = self.checkpoint('archive', prior, fault='after-task-rename')
        self.assertEqual('interrupted', interrupted['status'], interrupted)
        another = self.root / '.ai/tasks/todo/task-new-phase'
        another.mkdir()
        (another / 'state.md').write_text('spec_path: .ai/specs/delivery.md\nflow: full\n## Phases\n- validation: not-started\n')
        current = self.call()
        self.assertEqual('ready', current['status'], current)
        result = self.checkpoint('archive', current)
        self.assertEqual('archived', result['status'], result)
        self.assertFalse(self.task.exists())
        self.assertTrue((self.root / '.ai/tasks/completed' / self.task.name).is_dir())
        self.assertTrue(self.spec.is_file(), 'A newly active spec reference must prevent the cached spec move')
        self.assertEqual('active-other-phases', result['outcomes']['spec_archival'])
        self.assertFalse((self.root / '.ai/specs/completed/delivery.md').exists())

    def test_canonical_pr_none_requires_no_authority_and_preserves_original_field(self) -> None:
        value = self.state_text.replace('## Solution Design', '  pr: none\n## Solution Design')
        (self.task / 'state.md').write_text(value)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        candidate = result['repositories'][0]['candidates'][0]
        self.assertEqual('none', candidate['pr'])
        self.assertEqual('none', candidate['members'][0]['pr'])
        self.assertEqual([], candidate['pr_receipts'])
        self.assertIsNone(candidate['pr_receipt'])
        self.assertEqual(value, (self.task / 'state.md').read_text())

    def canonical_numbered_pr_is_repo_bound(self, suffix: str) -> None:
        call_log = self.github_pr_fixture()
        original = '#142 ' + suffix
        value = self.state_text.replace('## Solution Design', '  pr: ' + original + '\n## Solution Design')
        (self.task / 'state.md').write_text(value)
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertTrue(call_log.is_file(), 'A canonical number must reach the repository-bound authority read')
        argv = json.loads(call_log.read_text())
        bound = 'https://github.com/fixture-org/product/pull/142' in argv or ('--repo' in argv and argv[argv.index('--repo') + 1] == 'fixture-org/product')
        self.assertTrue(bound, argv)
        candidate = result['repositories'][0]['candidates'][0]
        self.assertEqual(original, candidate['pr'])
        self.assertEqual(original, candidate['members'][0]['pr'])
        self.assertEqual('https://github.com/fixture-org/product/pull/142', candidate['pr_receipt']['url'])
        self.assertEqual('CLOSED', candidate['pr_receipt']['state'])
        self.assertEqual(value, (self.task / 'state.md').read_text())

    def test_canonical_ready_pr_number_reads_repository_bound_authority(self) -> None:
        self.canonical_numbered_pr_is_repo_bound('ready')

    def test_canonical_draft_pr_number_reads_repository_bound_authority(self) -> None:
        self.canonical_numbered_pr_is_repo_bound('draft')

    def test_ready_pr_number_and_url_read_repository_bound_authority(self) -> None:
        self.canonical_numbered_pr_is_repo_bound('ready | https://github.com/fixture-org/product/pull/142')

    def test_ready_pr_number_and_url_reject_unmatched_reference(self) -> None:
        call_log = self.github_pr_fixture()
        for url, reason in (
            ('https://github.com/fixture-org/product/pull/143', 'pr-authority-unverified'),
            ('https://github.com/unrelated-org/product/pull/142', 'pr-repository-mismatch'),
        ):
            with self.subTest(url=url):
                (self.task / 'state.md').write_text(self.state_text.replace(
                    '## Solution Design', f'  pr: #142 ready | {url}\n## Solution Design'))
                self.blocked(self.call(), reason)
                self.assertFalse(call_log.exists())

    def test_ready_pr_number_and_url_cannot_replace_merge_proof(self) -> None:
        self.git(self.repo, 'reset', '--hard', self.base)
        call_log = self.github_pr_fixture()
        (self.task / 'state.md').write_text(self.state_text.replace(
            '## Solution Design', '  pr: #142 ready | https://github.com/fixture-org/product/pull/142\n## Solution Design'))
        self.blocked(self.call(), 'integration-unverified')
        self.assertTrue(call_log.is_file())

    def test_canonical_pr_number_rejects_inconsistent_repository_identity(self) -> None:
        call_log = self.github_pr_fixture(returned_owner='unrelated-org')
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: #142 ready\n## Solution Design'))
        result = self.call()
        self.assertTrue(call_log.is_file(), 'Repository identity must be checked against a real authority response')
        self.blocked(result, 'pr-repository-mismatch')

    def test_canonical_pr_number_reports_unreadable_authority_after_repo_bound_attempt(self) -> None:
        call_log = self.github_pr_fixture(exit_code=1)
        (self.task / 'state.md').write_text(self.state_text.replace('## Solution Design', '  pr: #142 ready\n## Solution Design'))
        result = self.call()
        self.assertTrue(call_log.is_file(), 'Valid canonical PR references must attempt the repository-bound authority read')
        self.blocked(result, 'pr-authority-unverified')

    def test_public_pr_read_without_github_cli_remains_repository_bound(self) -> None:
        import finalization_evidence as evidence

        self.git(self.repo, 'remote', 'add', 'origin', 'https://github.com/fixture-org/product.git')
        target = {'branch': 'main', 'tip': self.git(self.repo, 'rev-parse', 'HEAD').strip()}
        candidate = {'branch': 'feat/delivery', 'original_tip': self.tip, 'pr': '#142 ready'}
        url = 'https://github.com/fixture-org/product/pull/142'
        row = {'number': 142, 'html_url': url, 'state': 'closed', 'merged': True,
               'merged_at': '2026-12-04T03:00:00Z', 'merge_commit_sha': target['tip'],
               'head': {'ref': candidate['branch'], 'sha': self.tip},
               'base': {'ref': 'main', 'repo': {'full_name': 'fixture-org/product', 'private': False}}}
        run = evidence.subprocess.run

        def without_gh(arguments, **kwargs):
            if arguments[0] == 'gh':
                raise FileNotFoundError('gh')
            return run(arguments, **kwargs)

        with mock.patch.object(evidence.subprocess, 'run', side_effect=without_gh), \
                mock.patch('urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect = lambda *_args, **_kwargs: io.BytesIO(json.dumps(row).encode())
            try:
                receipt = evidence.pr_evidence(self.root, self.repo, candidate, target, {})
            except evidence.Refusal as error:
                self.fail(f'A public merged PR should be verifiable without gh: {error}')
            self.assertEqual(url, receipt['url'])
            self.assertEqual(target['tip'], receipt['merge_commit'])
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual('https://api.github.com/repos/fixture-org/product/pulls/142', request.full_url)
            self.assertIsNone(request.get_header('Authorization'))
            for field, value in [('number', 143), ('base', {'ref': 'main', 'repo': {'full_name': 'foreign/product'}})]:
                with self.subTest(field=field), mock.patch.dict(row, {field: value}):
                    with self.assertRaises(evidence.Refusal) as refused:
                        evidence.pr_evidence(self.root, self.repo, candidate, target, {})
                    self.assertEqual('pr-repository-mismatch', refused.exception.check)
            with mock.patch.dict(row, {'merged': False}):
                with self.assertRaises(evidence.Refusal) as refused:
                    evidence.pr_evidence(self.root, self.repo, candidate, target, {})
                self.assertEqual('integration-unverified', refused.exception.check)

    def write_recovery_packs(self, prior: dict, *, input_sha: str | None = None,
                             omit_closure: bool = False) -> None:
        for action in prior['recovery_actions']:
            destination = Path(action['pack_path'])
            destination.parent.mkdir(parents=True, exist_ok=True)
            arguments = list(action['command'])
            if omit_closure:
                arguments.remove('--revs')
            stdin = (input_sha + '\n') if input_sha else action['stdin']
            result = subprocess.run(arguments, input=stdin.encode(), capture_output=True, env=self.environment())
            self.assertEqual(0, result.returncode, result.stderr.decode())
            destination.write_bytes(result.stdout)

    def initial_recovery_plan(self) -> dict:
        result = self.call('prepare', args=('--authorize', '--expected-revision', 'absent'))
        self.assertEqual('recovery-required', result['status'], result)
        self.assertEqual('required', result['outcomes']['recovery'])
        self.assertEqual([], result.get('hook_receipts', []))
        self.assertTrue(result['recovery_actions'])
        return result

    def test_missing_recovery_pack_emits_no_deletion_authorizing_receipt(self) -> None:
        prior = self.initial_recovery_plan()
        for repository in prior['repositories']:
            receipt = Path(repository['common_dir']) / 'orchestrail-finalize' / (prior['id'] + '.json')
            self.assertFalse(receipt.exists())
        again = self.checkpoint('prepare', prior)
        self.assertEqual('recovery-required', again['status'], again)
        self.assertEqual([], again.get('hook_receipts', []))
        self.assertEqual(prior['revision'], again['revision'])

    def test_corrupt_recovery_pack_is_rejected_without_replacement_or_authorization(self) -> None:
        prior = self.initial_recovery_plan()
        pack = Path(prior['recovery_actions'][0]['pack_path'])
        pack.parent.mkdir(parents=True, exist_ok=True)
        corrupt = b'corrupt recovery bytes\x00retain for diagnosis\n'
        pack.write_bytes(corrupt)
        result = self.checkpoint('prepare', prior)
        self.blocked(result, 'recovery-pack-invalid')
        self.assertEqual(corrupt, pack.read_bytes())
        for repository in prior['repositories']:
            self.assertFalse((Path(repository['common_dir']) / 'orchestrail-finalize' / (prior['id'] + '.json')).exists())

    def test_valid_pack_without_original_tip_is_not_sufficient_recovery(self) -> None:
        prior = self.initial_recovery_plan()
        self.write_recovery_packs(prior, input_sha=self.base)
        result = self.checkpoint('prepare', prior)
        self.blocked(result, 'recovery-pack-incomplete')
        self.assertEqual(self.tip, self.git(self.repo, 'rev-parse', 'feat/delivery'))

    def test_pack_with_original_tip_but_missing_tree_closure_is_rejected(self) -> None:
        prior = self.initial_recovery_plan()
        self.write_recovery_packs(prior, input_sha=self.tip, omit_closure=True)
        result = self.checkpoint('prepare', prior)
        self.blocked(result, 'recovery-pack-incomplete')
        self.assertEqual([], result.get('hook_receipts', []))

    def test_verified_recovery_pack_restores_rewritten_commit_after_dangling_gc(self) -> None:
        self.git(self.repo, 'checkout', '-b', 'feat/rewritten', self.base)
        (self.repo / 'rewritten').write_text('original rewritten-history bytes\n')
        self.git(self.repo, 'add', 'rewritten')
        self.git(self.repo, 'commit', '-m', 'feat: preserve original rewritten delivery')
        original = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        self.git(self.repo, 'merge', '--squash', 'feat/rewritten')
        self.git(self.repo, 'commit', '-m', 'feat: integrate rewritten delivery')
        merged = self.git(self.repo, 'rev-parse', 'HEAD')
        value = self.state_text.replace(self.tip, original).replace('feat/delivery', 'feat/rewritten')
        (self.task / 'state.md').write_text(value.replace('## Solution Design', '  pr: https://example.invalid/pull/44\n## Solution Design'))
        self.put_evidence(pull_requests=[{'url': 'https://example.invalid/pull/44', 'repository': str(self.repo),
            'head_ref': 'feat/rewritten', 'head_sha': original, 'base_ref': 'main', 'state': 'MERGED',
            'merge_commit': merged, 'merged_at': datetime.now(timezone.utc).isoformat()}])
        prior = self.prepare()
        self.assertEqual('verified', prior['outcomes'].get('recovery'), prior)
        material = prior['recovery'][0]
        pack = Path(material['pack_path'])
        self.assertEqual(hashlib.sha256(pack.read_bytes()).hexdigest(), material['sha256'])
        self.assertIn(original, material['tips'])
        self.assertTrue(material['closure_verified'])
        self.git(self.repo, 'branch', '-D', 'feat/rewritten')
        self.git(self.repo, 'reflog', 'expire', '--expire=now', '--all')
        self.git(self.repo, 'gc', '--prune=now')
        missing = subprocess.run(['git', '-C', str(self.repo), 'cat-file', '-e', original], capture_output=True, env=self.environment())
        self.assertNotEqual(0, missing.returncode, 'Fixture must actually prune the dangling original object')
        self.assertEqual(str(pack), material['restore_stdin'])
        restored = subprocess.run(material['restore_command'], input=pack.read_bytes(), capture_output=True, env=self.environment())
        self.assertEqual(0, restored.returncode, restored.stderr.decode())
        self.git(self.repo, 'branch', 'recovered-original', original)
        self.assertEqual('original rewritten-history bytes', self.git(self.repo, 'show', 'recovered-original:rewritten'))

    def test_recorded_multi_repository_set_checks_every_stack(self) -> None:
        # Turn this fixture into an umbrella while retaining the first repository intact.
        source = self.root / 'service'
        source.mkdir()
        for name in ('.git', '.gitignore', 'baseline', 'product'):
            (self.root / name).rename(source / name)
        second = self.root / 'client'
        self.init_repo(second)
        base = self.git(second, 'rev-parse', 'HEAD')
        self.git(second, 'checkout', '-b', 'feat/client')
        (second / 'client').write_text('pending\n')
        self.git(second, 'add', 'client')
        self.git(second, 'commit', '-m', 'feat: deliver client')
        tip = self.git(second, 'rev-parse', 'HEAD')
        self.git(second, 'checkout', 'main')
        state = self.state_text.replace('## Phases', '## Repositories\n- repo: service | base_branch: main\n- repo: client | base_branch: main\n## Phases').replace('  branch: feat/delivery', '  repo: service\n  branch: feat/delivery')
        second_block = f'T-02 | Client | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n  repo: client\n  branch: feat/client\n  base_branch: main\n  base_commit: {base}\n  commits: {tip} feat: deliver client\n  blocker: none\n  notes: reviewed\n'
        state = state.replace('## Solution Design', second_block + '## Solution Design')
        (self.task / 'state.md').write_text(state)
        (self.task / 'plan.md').write_text('## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n| T-01 | Deliver | — | reviewed |\n| T-02 | Client | T-01 | reviewed |\n')
        self.blocked(self.call(), 'integration-unverified')
        self.git(second, 'merge', '--no-ff', 'feat/client', '-m', 'merge: integrate client')
        result = self.call()
        self.assertEqual('ready', result['status'], result)
        self.assertEqual({'service', 'client'}, {r['name'] for r in result['repositories']})

    def test_foreign_repository_tip_brought_into_a_remote_tip_is_not_a_recorded_branch(self) -> None:
        self.test_recorded_multi_repository_set_checks_every_stack()
        service, client = self.root / 'service', self.root / 'client'
        client_tip = self.git(client, 'rev-parse', 'feat/client')
        self.git(client, 'fetch', str(service), 'feat/delivery')
        self.assertEqual(self.tip, self.git(client, 'rev-parse', 'FETCH_HEAD'))
        self.git(client, 'checkout', '--detach', client_tip)
        self.git(client, 'merge', '--no-ff', '--allow-unrelated-histories', self.tip, '-m', 'merge: integrate service work')
        foreign = self.git(client, 'rev-parse', 'HEAD')
        self.git(client, 'checkout', 'main')
        self.git(client, 'merge', '--no-ff', foreign, '-m', 'merge: integrate client delivery')
        remote = self.root / 'client-origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(client, 'remote', 'add', 'origin', str(remote))
        self.git(client, 'push', 'origin', 'main', foreign + ':refs/heads/feat/client')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        self.refused_remote(self.call(), 'merge ' + foreign + ' brings in no other recorded branch')

    STACK_PULL_REQUESTS = ('https://github.com/fixture-org/product/pull/201',
                           'https://github.com/fixture-org/product/pull/202',
                           'https://github.com/fixture-org/product/pull/203')
    NOT_MERGE_ONLY = 'head is not a merge-only first-parent descendant of the recorded tip'

    def stack_branches(self) -> tuple[str, str]:
        """Return to the baseline and cut two stacked leaves above the delivery tip."""
        self.git(self.repo, 'reset', '--hard', self.base)
        tips = []
        for branch, start, name in (('feat/next', self.tip, 'next'), ('feat/third', 'feat/next', 'third')):
            self.git(self.repo, 'checkout', '-b', branch, start)
            (self.repo / name).write_text(name + ' stack leaf\n')
            self.git(self.repo, 'add', name)
            self.git(self.repo, 'commit', '-m', 'feat: add ' + name + ' stack leaf')
            tips.append(self.git(self.repo, 'rev-parse', 'HEAD'))
        self.git(self.repo, 'checkout', 'main')
        return tips[0], tips[1]

    def detached_merge(self, onto: str, other: str) -> str:
        """Merge without moving any local branch, as a hosted stack merge does."""
        self.git(self.repo, 'checkout', '--detach', onto)
        self.git(self.repo, 'merge', '--no-ff', other, '-m', 'merge: integrate stacked work')
        merge = self.git(self.repo, 'rev-parse', 'HEAD')
        self.git(self.repo, 'checkout', 'main')
        return merge

    def integrate(self, head: str) -> str:
        self.git(self.repo, 'merge', '--no-ff', head, '-m', 'merge: integrate delivery')
        return self.git(self.repo, 'rev-parse', 'HEAD')

    def write_stack_state(self, next_tip: str, third_tip: str) -> None:
        self.write_state(extra='  pr: ' + self.STACK_PULL_REQUESTS[0] + '\n')
        leaves = ''.join(
            f'T-0{number} | Stack leaf {number} | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n'
            f'  branch: {branch}\n  base_branch: {base_branch}\n  base_commit: {base_commit}\n'
            f'  commits: {tip}\n  pr: {self.STACK_PULL_REQUESTS[number - 1]}\n'
            for number, branch, base_branch, base_commit, tip in (
                (2, 'feat/next', 'feat/delivery', self.tip, next_tip),
                (3, 'feat/third', 'feat/next', next_tip, third_tip)))
        path = self.task / 'state.md'
        path.write_text(path.read_text().replace('## Solution Design', leaves + '## Solution Design', 1))
        with (self.task / 'plan.md').open('a') as stream:
            stream.write('| T-02 | Stack leaf 2 | T-01 | reviewed |\n| T-03 | Stack leaf 3 | T-02 | reviewed |\n')

    def stack_receipt(self, index: int, head: str, merge: str | None, state: str = 'MERGED') -> dict:
        head_ref, base_ref = (('feat/delivery', 'main'), ('feat/next', 'feat/delivery'),
                              ('feat/third', 'feat/next'))[index]
        merged = state == 'MERGED'
        return {'url': self.STACK_PULL_REQUESTS[index], 'repository': str(self.repo), 'head_ref': head_ref,
                'head_sha': head, 'base_ref': base_ref, 'state': state,
                'merge_commit': merge if merged else None,
                'merged_at': datetime.now(timezone.utc).isoformat() if merged else None}

    def stack_merge_heads(self, result: dict) -> dict[str, object]:
        return {candidate['branch']: candidate.get('stack_merge_heads')
                for candidate in result['repositories'][0]['candidates']}

    def publish_stack(self, delivery: str, following: str, third: str) -> Path:
        """Publish integration and the three stack branches at the given commits on a bare origin."""
        remote = self.root / 'origin.git'
        self.git(self.root, 'init', '--bare', str(remote))
        self.git(self.repo, 'remote', 'add', 'origin', str(remote))
        self.git(self.repo, 'push', 'origin', 'main', delivery + ':refs/heads/feat/delivery',
                 following + ':refs/heads/feat/next', third + ':refs/heads/feat/third')
        self.git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        return remote

    def merged_remote_stack(self, *, published: bool = True) -> dict:
        """Leaves merged one pull request at a time; remote branches are left at their merge tips."""
        next_tip, third_tip = self.stack_branches()
        upper = self.detached_merge(next_tip, third_tip)
        lower = self.detached_merge(self.tip, upper)
        integration = self.integrate(lower)
        self.write_stack_state(next_tip, third_tip)
        self.put_evidence(pull_requests=[self.stack_receipt(0, lower, integration), self.stack_receipt(1, upper, lower),
                                         self.stack_receipt(2, third_tip, upper)])
        stack = {'next': next_tip, 'third': third_tip, 'upper': upper, 'lower': lower, 'integration': integration}
        if published:
            stack['remote'] = self.publish_stack(lower, upper, third_tip)
        return stack

    def remote_entry(self, branch: str, head: str, brought_in: list[str]) -> dict:
        return {'source': 'remote', 'reference': 'refs/heads/' + branch, 'head_sha': head,
                'chain_merges': [head], 'brought_in': brought_in}

    def refused_remote(self, result: dict, *fragments: str) -> None:
        self.blocked(result, 'remote-tip-changed')
        reason = next(item['reason'] for item in result['failures'] if item['check'] == 'remote-tip-changed')
        for fragment in fragments:
            self.assertIn(fragment, reason, result)

    def rewrite_remote_lease(self, prior: dict, branch: str, lease: str) -> str:
        """Rebind a prepared journal and its hook receipt to another remote lease; return the new revision."""
        from finalization_support import digest, encoded
        journal_path = Path(prior['journal_path'])
        journal = json.loads(journal_path.read_text())
        for repository in journal['repositories']:
            for candidate in repository['candidates']:
                if candidate['branch'] == branch:
                    candidate['expected_remote_tip'] = lease
        for action in journal['actions']:
            if action['kind'] == 'remote-delete' and action['branch'] == branch:
                action['expected_tip'] = lease
                action['command'][4] = '--force-with-lease=refs/heads/' + branch + ':' + lease
        journal['plan_digest'] = digest(encoded({key: journal[key] for key in ('repositories', 'actions')}))
        journal_path.write_bytes(encoded(journal))
        revision = digest(journal_path.read_bytes())
        for receipt_path in map(Path, prior['hook_receipts']):
            receipt = json.loads(receipt_path.read_text())
            receipt['candidates'] = next(repository['candidates'] for repository in journal['repositories']
                                         if repository['path'] == receipt['repository'])
            receipt['journal_revision'] = revision
            receipt['plan_digest'] = journal['plan_digest']
            receipt_path.write_bytes(encoded(receipt))
        return revision

    def remote_deletion_receipt(self, result: dict, branch: str) -> dict:
        planned = next(action['id'] for action in result['actions']
                       if action['kind'] == 'remote-delete' and action['branch'] == branch)
        return next(row for row in result['action_receipts'] if row['id'] == planned)

    def test_remote_stack_merge_tips_are_leased_while_recovery_keeps_original_tips(self) -> None:
        stack = self.merged_remote_stack()
        result = self.prepare()
        leases = {'feat/delivery': stack['lower'], 'feat/next': stack['upper'], 'feat/third': stack['third']}
        remote_actions = {action['branch']: action for action in result['actions'] if action['kind'] == 'remote-delete'}
        self.assertEqual(set(leases), set(remote_actions))
        for branch, lease in leases.items():
            self.assertEqual(['git', '-C', str(self.repo), 'push', f'--force-with-lease=refs/heads/{branch}:{lease}',
                              'origin', ':refs/heads/' + branch], remote_actions[branch]['command'])
            self.assertEqual(lease, remote_actions[branch]['expected_tip'])
        originals = {'feat/delivery': self.tip, 'feat/next': stack['next'], 'feat/third': stack['third']}
        candidates = {candidate['branch']: candidate for candidate in result['repositories'][0]['candidates']}
        for branch, tip in originals.items():
            self.assertEqual(tip, candidates[branch]['expected_tip'])
            self.assertEqual(['git', '-C', str(self.repo), 'branch', branch, tip], candidates[branch]['recovery_command'])
            self.assertEqual(leases[branch], candidates[branch]['expected_remote_tip'])
        local_actions = {action['branch']: action['expected_tip'] for action in result['actions'] if action['kind'] == 'local-delete'}
        self.assertEqual(originals, local_actions)
        tips = [self.tip, stack['next'], stack['third']]
        self.assertEqual(tips, result['recovery_actions'][0]['tips'])
        self.assertEqual(''.join(tip + '\n' for tip in tips), result['recovery_actions'][0]['stdin'])
        self.assertEqual(tips, result['recovery'][0]['tips'])
        self.assertEqual({
            'feat/delivery': [self.remote_entry('feat/delivery', stack['lower'], ['feat/next', 'feat/third'])],
            'feat/next': [self.remote_entry('feat/next', stack['upper'], ['feat/third'])],
            'feat/third': [],
        }, self.stack_merge_heads(result))

    def test_remote_tip_with_unrecorded_commit_is_unrelated_work_naming_it(self) -> None:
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
        self.put_evidence(pull_requests=[self.stack_receipt(0, lower, integration), self.stack_receipt(1, upper, lower),
                                         self.stack_receipt(2, third_tip, upper)])
        self.publish_stack(lower, upper, third_tip)
        self.refused_remote(self.call(), 'Remote refs/heads/feat/delivery has unrelated work; unrecorded commit ' + unrecorded)

    def test_remote_tip_merging_a_non_candidate_branch_names_the_merge(self) -> None:
        stack = self.merged_remote_stack(published=False)
        self.git(self.repo, 'checkout', '-b', 'topic/other', self.base)
        (self.repo / 'other').write_text('other work\n')
        self.git(self.repo, 'add', 'other')
        self.git(self.repo, 'commit', '-m', 'feat: add other work')
        self.git(self.repo, 'checkout', 'main')
        other = self.detached_merge(stack['lower'], 'topic/other')
        self.integrate(other)
        self.publish_stack(other, stack['upper'], stack['third'])
        self.refused_remote(self.call(), 'merge ' + other + ' brings in no other recorded branch')

    def refused_single_parent_remote_tip(self, squash: bool) -> None:
        next_tip, third_tip = self.stack_branches()
        if squash:
            self.git(self.repo, 'checkout', '--detach', self.tip)
            self.git(self.repo, 'merge', '--squash', next_tip)
            self.git(self.repo, 'commit', '-m', 'feat: squash next stack leaf')
            head = self.git(self.repo, 'rev-parse', 'HEAD')
            self.git(self.repo, 'checkout', 'main')
        else:
            head = third_tip
        integration = self.integrate(head)
        self.write_stack_state(next_tip, third_tip)
        self.put_evidence(pull_requests=[self.stack_receipt(0, head, integration), self.stack_receipt(1, next_tip, head),
                                         self.stack_receipt(2, third_tip, head)])
        self.publish_stack(head, next_tip, third_tip)
        self.refused_remote(self.call(), 'Remote refs/heads/feat/delivery has unrelated work; ' + self.NOT_MERGE_ONLY)

    def test_squashed_remote_tip_is_not_merge_only(self) -> None:
        self.refused_single_parent_remote_tip(squash=True)

    def test_fast_forwarded_remote_tip_is_not_merge_only(self) -> None:
        self.refused_single_parent_remote_tip(squash=False)

    def test_journal_bound_original_tip_refuses_a_later_stack_merge_tip(self) -> None:
        next_tip, third_tip = self.stack_branches()
        upper = self.detached_merge(next_tip, third_tip)
        lower = self.detached_merge(self.tip, upper)
        integration = self.integrate(lower)
        self.write_stack_state(next_tip, third_tip)
        self.put_evidence(pull_requests=[self.stack_receipt(0, lower, integration), self.stack_receipt(1, upper, lower),
                                         self.stack_receipt(2, third_tip, upper)])
        self.publish_stack(self.tip, next_tip, third_tip)
        prior = self.prepare()
        self.git(self.repo, 'push', 'origin', lower + ':refs/heads/feat/delivery')
        self.blocked(self.checkpoint('record', prior), 'remote-tip-changed')

    def test_remote_tip_object_missing_locally_is_unavailable(self) -> None:
        stack = self.merged_remote_stack()
        clone = self.root / 'second-clone'
        self.git(self.root, 'clone', '--quiet', str(stack['remote']), str(clone))
        tree = self.git(clone, 'rev-parse', stack['lower'] + '^{tree}')
        unseen = self.git(clone, '-c', 'user.name=Fixture Author', '-c', 'user.email=fixture@example.invalid',
                          'commit-tree', '-p', stack['lower'], '-p', stack['third'], '-m', 'merge: integrate elsewhere', tree)
        self.git(clone, 'push', 'origin', unseen + ':refs/heads/feat/delivery')
        missing = subprocess.run(['git', '-C', str(self.repo), 'cat-file', '-e', unseen + '^{commit}'],
                                 capture_output=True, env=self.environment())
        self.assertNotEqual(0, missing.returncode, 'The new remote tip must be absent locally')
        self.refused_remote(self.call(), 'head object is unavailable')

    def test_journal_bound_stack_merge_tip_stays_reported_until_and_after_remote_deletion(self) -> None:
        stack = self.merged_remote_stack()
        prior = self.prepare()
        entry = self.remote_entry('feat/delivery', stack['lower'], ['feat/next', 'feat/third'])
        unchanged = self.checkpoint('record', prior)
        self.assertEqual('recorded', unchanged['status'], unchanged)
        self.assertFalse(self.remote_deletion_receipt(unchanged, 'feat/delivery')['satisfied'], unchanged)
        self.assertIn(entry, self.stack_merge_heads(unchanged)['feat/delivery'])
        self.git(stack['remote'], 'update-ref', '-d', 'refs/heads/feat/delivery')
        deleted = self.checkpoint('record', unchanged)
        self.assertEqual('recorded', deleted['status'], deleted)
        self.assertTrue(self.remote_deletion_receipt(deleted, 'feat/delivery')['satisfied'], deleted)
        self.assertIn(entry, self.stack_merge_heads(deleted)['feat/delivery'])

    def test_journal_rebound_to_a_non_stack_remote_lease_is_refused(self) -> None:
        stack = self.merged_remote_stack()
        prior = self.prepare()
        candidates = {candidate['branch']: candidate for candidate in prior['repositories'][0]['candidates']}
        self.assertEqual(stack['lower'], candidates['feat/delivery']['expected_remote_tip'])
        self.git(self.repo, 'push', '--force', 'origin', stack['next'] + ':refs/heads/feat/delivery')
        revision = self.rewrite_remote_lease(prior, 'feat/delivery', stack['next'])
        result = self.call('record', args=('--authorize', '--expected-revision', revision))
        self.refused_remote(result, 'Remote refs/heads/feat/delivery has unrelated work; ' + self.NOT_MERGE_ONLY)

    def test_retained_stack_lease_requires_continued_integration(self) -> None:
        stack = self.merged_remote_stack()
        prior = self.prepare()
        entry = self.remote_entry('feat/delivery', stack['lower'], ['feat/next', 'feat/third'])
        self.assertIn(entry, self.stack_merge_heads(prior)['feat/delivery'])
        # Keep all original commits but remove both hosted merges from the integration history.
        self.git(self.repo, 'checkout', '-B', 'main', stack['third'])
        self.git(self.repo, 'push', 'origin', '+main')
        self.assertEqual(stack['lower'], self.git(stack['remote'], 'rev-parse', 'refs/heads/feat/delivery'))
        self.refused_remote(self.checkpoint('record', prior),
                            'Remote refs/heads/feat/delivery has unrelated work; head is not reachable from integration')


class ArchivedRelocationChecks(unittest.TestCase):
    TASK_OLD = '.ai/tasks/completed/task-25-spec-driven-pr-review-p1'
    TASK_NEW = '.ai/tasks/completed/task-026-spec-driven-pr-review-p1'
    SPEC_OLD = '.ai/specs/25-spec-driven-pr-review.md'
    SPEC_NEW = '.ai/specs/completed/026-spec-driven-pr-review.md'
    RELOCATION = '32a608fc1f0d40929eb04df93c166a8173607432'
    ARCHIVAL = '42325d2dc40c0b20bb333e1b7c7fdf5e5ce14117'
    SELECTORS = (TASK_OLD, TASK_NEW, SPEC_OLD, SPEC_NEW)

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix='archive-relocation-fixture-')
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.root = self.workspace / 'project'
        self.environment = {'PATH': os.defpath, 'GIT_CONFIG_NOSYSTEM': '1',
                            'GIT_CONFIG_GLOBAL': '/dev/null', 'PYTHONDONTWRITEBYTECODE': '1'}
        for name in ('HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME', 'XDG_DATA_HOME',
                     'XDG_CACHE_HOME', 'XDG_RUNTIME_DIR', 'TMPDIR'):
            directory = self.workspace / name.lower()
            directory.mkdir(mode=0o700)
            self.environment[name] = str(directory)

        # Copy immutable objects into a non-sharing repository. Neither source refs
        # nor the source checkout's finalization store are fixture inputs.
        self.git('clone', '--quiet', '--local', '--no-hardlinks', '--no-checkout', '--',
                 str(HELPER.resolve().parent.parent), str(self.root), cwd=self.workspace)
        self.git('remote', 'remove', 'origin')
        self.git('update-ref', '--no-deref', 'HEAD', self.RELOCATION)
        self.git('read-tree', self.RELOCATION)
        self.git('-c', 'user.name=Fixture Author', '-c', 'user.email=fixture@example.invalid',
                 'commit', '--allow-empty', '-m', 'chore: advance fixture head')
        self.head = self.git('rev-parse', 'HEAD').decode().strip()
        tracked = self.git('ls-files', '-z', '--', self.TASK_NEW, self.SPEC_NEW)
        self.tracked = [os.fsdecode(path) for path in tracked.split(b'\0') if path]
        self.assertIn(self.SPEC_NEW, self.tracked)
        self.git('checkout-index', '--', *self.tracked)

        original = self.root / '.ai/tasks/todo' / Path(self.TASK_OLD).name
        self.journal = self.journal_path(original)
        self.snapshot = self.journal.parent / 'snapshot'
        spec_bytes = self.git('show', f'{self.ARCHIVAL}^:{self.SPEC_OLD}')
        task_files = {}
        for tracked_path in self.tracked:
            path = Path(tracked_path)
            if not path.is_relative_to(self.TASK_NEW):
                continue
            relative = path.relative_to(self.TASK_NEW)
            data = self.git('show', f'{self.ARCHIVAL}^:{self.TASK_OLD}/{relative}')
            destination = self.snapshot / 'task' / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            task_files[relative.as_posix()] = self.sha256(data)
        (self.snapshot / 'spec.md').write_bytes(spec_bytes)
        task_directories = [path.relative_to(self.snapshot / 'task').as_posix()
                            for path in sorted((self.snapshot / 'task').rglob('*')) if path.is_dir()]
        self.journal_document = {
            'schema_version': 1, 'project_root': str(self.root), 'id': self.journal.parent.name,
            'task_original': str(original), 'task_current': str(self.root / self.TASK_OLD),
            'spec_original': str(self.root / self.SPEC_OLD), 'spec_current': str(self.root / self.SPEC_OLD),
            'snapshot_path': str(self.snapshot), 'repositories': [], 'actions': [], 'complete': True,
            'outcomes': {'cleanup': 'complete', 'deployment': 'unverified'},
            'manifest': {'spec_sha256': self.sha256(spec_bytes), 'task_files': task_files,
                         'task_directories': task_directories},
            'authorization': {'invocation': 'phase-finalize', 'task_path': str(original), 'cleanup': True},
        }
        self.journal.write_text(json.dumps(self.journal_document), encoding='utf-8')
        self.journal.with_name('journal.lock').touch()
        self.evidence = self.workspace / 'relocation.json'
        self.evidence_document = {
            'schema_version': '1', 'journal_id': self.journal.parent.name,
            'journal_sha256': self.sha256(self.journal.read_bytes()), 'evidence_commit': self.RELOCATION,
            'task_old': self.TASK_OLD, 'task_new': self.TASK_NEW,
            'spec_old': self.SPEC_OLD, 'spec_new': self.SPEC_NEW,
        }
        self.write_evidence()

    def git(self, *args: str, cwd: Path | None = None) -> bytes:
        result = subprocess.run(['git', *args], cwd=cwd or self.root, env=self.environment,
                                capture_output=True, timeout=20)
        self.assertEqual(0, result.returncode, f'Fixture git {args}: {result.stderr.decode()}')
        return result.stdout

    def sha256(self, data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def journal_path(self, original: Path) -> Path:
        identity_bytes = (str(self.root) + '\0' + original.relative_to(self.root).as_posix()).encode()
        return self.root / '.ai/context/finalization' / self.sha256(identity_bytes) / 'journal.json'

    def write_evidence(self, **changes: object) -> None:
        self.evidence.write_text(json.dumps(self.evidence_document | changes), encoding='utf-8')

    def persisted_state(self) -> dict[str, tuple[int, bytes]]:
        state = {}
        for directory, directories, files in os.walk(self.workspace):
            parent = Path(directory)
            if parent == self.root / '.git':
                directories.remove('objects')
            for name in directories + files:
                path = parent / name
                data = b''
                if path.is_symlink():
                    data = os.fsencode(os.readlink(path))
                elif path.is_file():
                    data = path.read_bytes()
                state[path.relative_to(self.workspace).as_posix()] = (path.lstat().st_mode, data)
        return state

    def call(self, selector: str, *options: str, command: str = 'inspect') -> tuple[int, dict]:
        before = self.persisted_state()
        result = subprocess.run([sys.executable, str(HELPER), command, selector,
                                 '--root', str(self.root), *options], cwd=self.root,
                                env=self.environment, capture_output=True, text=True, timeout=10)
        self.assertEqual(before, self.persisted_state(), 'Inspect and refused operations must preserve fixture state')
        try:
            response = json.loads(result.stdout)
        except ValueError:
            self.fail(f'Expected finalization JSON, got exit {result.returncode}: {result.stderr}')
        return result.returncode, response

    def inspect(self, selector: str) -> tuple[int, dict]:
        return self.call(selector, '--relocation-evidence', str(self.evidence))

    def assert_refused(self, result: tuple[int, dict], check: str) -> None:
        status, response = result
        self.assertEqual((1, 'blocked', False), (status, response['status'], response['complete']), response)
        self.assertEqual([check], [failure['check'] for failure in response['failures']], response)
        self.assertNotIn('hook_receipts', response)

    def test_all_archived_selectors_return_same_verified_inspection(self) -> None:
        reference = None
        for selector in self.SELECTORS:
            with self.subTest(selector=selector):
                status, response = self.inspect(selector)
                self.assertEqual((0, 'ready', False, []),
                                 (status, response['status'], response['complete'], response['failures']))
                self.assertEqual('verified-read-only', response['relocation'])
                self.assertEqual(self.journal.parent.name, response['id'])
                self.assertEqual(str(self.journal), response['journal_path'])
                self.assertEqual(self.evidence_document['journal_sha256'], response['revision'])
                self.assertEqual({'task_path': str(self.root / self.TASK_NEW),
                                  'spec_path': str(self.root / self.SPEC_NEW),
                                  'original_task_path': self.journal_document['task_original']},
                                 response['resolution'])
                self.assertNotIn('authorization', response)
                self.assertNotIn('hook_receipts', response)
                if reference is None:
                    reference = response
                self.assertEqual(reference, response)

    def test_missing_evidence_keeps_existing_refusals(self) -> None:
        expected = ('archive-recovery-incomplete', 'adoption-evidence-missing',
                    'archive-recovery-incomplete', 'adoption-evidence-missing')
        for selector, check in zip(self.SELECTORS, expected, strict=True):
            self.assert_refused(self.call(selector), check)
        self.evidence.unlink()
        self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')

    def test_invalid_evidence_never_falls_back(self) -> None:
        for field, value in {'journal_id': '0' * 64, 'journal_sha256': '0' * 64,
                             'schema_version': 1, 'task_old': self.TASK_NEW, 'task_new': self.TASK_OLD,
                             'spec_old': self.SPEC_NEW, 'spec_new': self.SPEC_OLD,
                             'evidence_commit': self.ARCHIVAL, 'extra': 'field'}.items():
            with self.subTest(field=field):
                self.write_evidence(**{field: value})
                self.assert_refused(self.inspect(self.TASK_OLD), 'relocation-evidence-invalid')
        valid = json.dumps(self.evidence_document).encode()
        for label, data in {'duplicate-key': b'{"schema_version":"1",' + valid[1:],
                            'invalid-utf8': valid + b'\xff',
                            'oversized': valid.ljust(1024 * 1024 + 1, b' ')}.items():
            with self.subTest(evidence=label):
                self.evidence.write_bytes(data)
                self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')
        self.evidence.unlink()
        same_bytes = self.workspace / 'known-evidence.json'
        same_bytes.write_bytes(valid)
        self.evidence.symlink_to(same_bytes)
        with self.subTest(evidence='symlink'):
            self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')
        self.evidence.unlink()
        self.evidence.mkdir()
        with self.subTest(evidence='directory'):
            self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')
        self.evidence.rmdir()
        os.mkfifo(self.evidence)
        with self.subTest(evidence='named pipe'):
            self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')

    def test_changed_untracked_or_unsafe_files_are_refused(self) -> None:
        task_file = next(path for path in self.tracked if path != self.SPEC_NEW)
        for name in (task_file, self.SPEC_NEW):
            path = self.root / name
            data = path.read_bytes()
            with self.subTest(path=name, fault='changed bytes'):
                path.write_bytes(data + b'\nChanged fixture bytes.\n')
                self.assert_refused(self.inspect(self.TASK_OLD), 'relocation-evidence-invalid')
            path.write_bytes(data)
            with self.subTest(path=name, fault='present but untracked'):
                self.git('update-index', '--force-remove', '--', name)
                self.assert_refused(self.inspect(self.SPEC_OLD), 'relocation-evidence-invalid')
            self.git('read-tree', self.RELOCATION)
            with self.subTest(path=name, fault='symlink escape with matching bytes'):
                external = self.workspace / 'outside-project'
                external.write_bytes(data)
                path.unlink()
                path.symlink_to(external)
                self.assert_refused(self.inspect(self.SPEC_NEW), 'relocation-evidence-invalid')
            path.unlink()
            path.write_bytes(data)
        with self.subTest(fault='extra task file'):
            extra = self.root / self.TASK_NEW / 'extra.md'
            extra.write_text('Unexpected bytes.', encoding='utf-8')
            self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')
        extra.unlink()
        with self.subTest(fault='symlink in task directory path'):
            task = self.root / self.TASK_NEW
            external_task = self.workspace / 'outside-task'
            task.rename(external_task)
            task.symlink_to(external_task, target_is_directory=True)
            self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')

    def test_stale_history_or_competing_journal_is_refused(self) -> None:
        with self.subTest(fault='evidence commit is not an ancestor'):
            self.git('update-ref', '--no-deref', 'HEAD', self.RELOCATION + '^')
            self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')
        self.git('update-ref', '--no-deref', 'HEAD', self.head)
        snapshot_spec = self.snapshot / 'spec.md'
        original_bytes = snapshot_spec.read_bytes()
        original_journal = self.journal.read_bytes()
        with self.subTest(fault='stale journal digest'):
            self.journal.write_bytes(original_journal + b'\n')
            self.assert_refused(self.inspect(self.TASK_NEW), 'relocation-evidence-invalid')
        self.journal.write_bytes(original_journal)
        with self.subTest(fault='snapshot bytes and journal agree but disagree with Git provenance'):
            forged = original_bytes + b'\nForged historical bytes.\n'
            snapshot_spec.write_bytes(forged)
            manifest = self.journal_document['manifest'] | {'spec_sha256': self.sha256(forged)}
            self.journal.write_text(json.dumps(self.journal_document | {'manifest': manifest}), encoding='utf-8')
            self.write_evidence(journal_sha256=self.sha256(self.journal.read_bytes()))
            self.assert_refused(self.inspect(self.SPEC_OLD), 'relocation-evidence-invalid')
        snapshot_spec.write_bytes(original_bytes)
        self.journal.write_bytes(original_journal)
        self.write_evidence()
        with self.subTest(fault='competing journal for current paths'):
            original = self.root / '.ai/tasks/todo' / Path(self.TASK_NEW).name
            competing = self.journal_path(original)
            competing.parent.mkdir()
            other = self.journal_document | {'id': competing.parent.name, 'task_original': str(original),
                     'task_current': str(self.root / self.TASK_NEW), 'spec_current': str(self.root / self.SPEC_NEW),
                     'authorization': {'invocation': 'phase-finalize', 'task_path': str(original), 'cleanup': True}}
            competing.write_text(json.dumps(other), encoding='utf-8')
            for selector in (self.TASK_NEW, self.SPEC_NEW):
                self.assert_refused(self.inspect(selector), 'relocation-evidence-invalid')

    def test_every_mutating_command_refuses_archived_selectors(self) -> None:
        for command in ('prepare', 'attempt', 'record', 'knowledge', 'archive', 'finish'):
            for selector in self.SELECTORS:
                with self.subTest(command=command, selector=selector):
                    self.assert_refused(self.call(selector, '--authorize', '--expected-revision',
                                                  self.evidence_document['journal_sha256'], command=command),
                                        'relocation-inspect-only')
            with self.subTest(command=command, selector='ordinary task with relocation evidence'):
                status, response = self.call('.ai/tasks/todo/ordinary', '--relocation-evidence',
                                             str(self.evidence), command=command)
                self.assertEqual((1, 'blocked', False), (status, response['status'], response['complete']))
                self.assertTrue(response['failures'][0]['check'].startswith('relocation-'), response)

    def test_successful_inspection_never_authorizes_mutation(self) -> None:
        status, response = self.inspect(self.SPEC_NEW)
        self.assertEqual((0, 'verified-read-only'), (status, response['relocation']))
        for selector in self.SELECTORS:
            for options in ((), ('--relocation-evidence', str(self.evidence)),
                            ('--dry-run', '--relocation-evidence', str(self.evidence))):
                with self.subTest(selector=selector, options=options):
                    self.assert_refused(self.call(selector, '--authorize', '--expected-revision',
                                                  response['revision'], *options, command='finish'),
                                        'relocation-inspect-only')

    def test_equivalent_archive_claim_is_ambiguous(self) -> None:
        from shutil import copytree

        original = self.root / '.ai/tasks/todo/task-other-archive'
        competing = self.journal_path(original)
        snapshot = competing.parent / 'snapshot'
        copytree(self.snapshot, snapshot)
        spec = self.root / self.SPEC_NEW
        other = self.journal_document | {
            'id': competing.parent.name, 'task_original': str(original),
            'task_current': str(self.root / '.ai/tasks/completed' / original.name),
            'spec_original': str(spec.parent.parent / spec.name), 'spec_current': str(spec),
            'snapshot_path': str(snapshot),
            'authorization': {'invocation': 'phase-finalize', 'task_path': str(original), 'cleanup': True},
        }
        competing.write_text(json.dumps(other), encoding='utf-8')
        self.assert_refused(self.inspect(self.SPEC_NEW), 'relocation-evidence-invalid')

        other['spec_current'] = f'{spec.parent}/./{spec.name}'
        self.assertEqual(spec, Path(other['spec_current']))
        competing.write_text(json.dumps(other), encoding='utf-8')
        self.assert_refused(self.inspect(self.SPEC_NEW), 'relocation-evidence-invalid')


if __name__ == '__main__':
    if sys.argv[1:] == [WORKER_OPTION]:
        serve_tests()
    else:
        unittest.main(verbosity=2, testRunner=SuiteRunner)
