#!/usr/bin/env python3
"""Finalization from the worktree of a specification, in disposable repositories with a real origin.

Run: python3 scripts/check-finalization-worktree.py [unittest selection ...]
The hook checks use records written by this file, so that each one differs in a single condition.
One check runs the whole Finalization and sends its planned commands through the hook entry point.
"""
from __future__ import annotations

from collections.abc import Callable
import copy
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parent.parent
if str(SOURCE / 'scripts') not in sys.path:
    sys.path.insert(0, str(SOURCE / 'scripts'))

import delivery_knowledge
from delivery_workspace import save_workspace
from finalization_archive import Relocation


def module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    sys.modules[name] = loaded
    spec.loader.exec_module(loaded)
    return loaded


# The import also makes the temporary root a physical path, which the helpers require.
SUPPORT = module('finalization_worktree_fixture', SOURCE / 'scripts/check-phase-finalize.py').SUPPORT
CORE = module('finalization_worktree_core', SOURCE / 'hooks/git_rails.py')
HELPER = SOURCE / 'scripts/phase-finalize.py'
ENTRY = SOURCE / 'hooks/git-rails.sh'

STEM = '044-delivery'
SPEC = f'.ai/specs/{STEM}.md'
TASK = f'.ai/tasks/todo/task-{STEM}'
HOME = f'spec/{STEM}'
STATE, PROGRESS = '.ai/memory/state.md', '.ai/memory/progress.md'
DECISIONS, SPECS = '.ai/adr/index.md', '.ai/specs/README.md'
ARCHITECTURE = '.ai/memory/architecture.md'
INVENTORY = [{'path': STATE, 'kind': 'current-record'}, {'path': PROGRESS, 'kind': 'progress'},
             {'path': DECISIONS, 'kind': 'adr-index'}, {'path': SPECS, 'kind': 'current-record'}]
OTHER_ENTRY = 'task-other | phase: execution | note: in progress'
FILES = {
    '.gitignore': '.ai/context/finalization/\n',
    'product': 'original\n',
    'notes': 'original\n',
    STATE: f'# State\n\n## Active Tasks\n\n{OTHER_ENTRY}\n\n## Done\n\ntask-first | completed: 2026-12-01\n',
    PROGRESS: '# Progress\n\n## Log\n\n- **2026-12-01 — First delivery.** Done.\n',
    DECISIONS: ('# Decisions\n\n| ADR | Title | Status | Date | File |\n|---|---|---|---|---|\n'
                '| 0001 | First | Accepted | 2026-12-01 | 0001-first.md |\n\nSuperseded records stay listed.\n'),
    SPECS: '# Specifications\n\n## Active\n\n| Number | File |\n|---|---|\n| 001 | first.md |\n',
}


def delta(identity: str, path: str, operation: str, anchor: object, after: str, before: str | None = None) -> dict:
    return {'id': identity, 'path': path, 'operation': operation, 'anchor': anchor, 'before': before,
            'after': after, 'source_step': 'execution-finalize'}


# The log grows above its history, the row goes above the text behind the table, and the link moves.
DELTAS = [
    delta('done', STATE, 'upsert-entry', {'section': '## Done', 'key': f'task-{STEM}'},
          f'task-{STEM} | completed: 2026-12-26'),
    delta('log', PROGRESS, 'insert-entry', '## Log', '- **2026-12-26 — Second delivery.** Done.'),
    delta('decision', DECISIONS, 'insert-entry', 'end', '| 0002 | Second | Accepted | 2026-12-26 | 0002-second.md |'),
    delta('listed', SPECS, 'upsert-entry', {'section': '## Active', 'key': '044'},
          f'| 044 | [Delivery]({STEM}.md) |'),
]
CONFLICTING = [*DELTAS, delta('other', STATE, 'upsert-entry', {'section': '## Active Tasks', 'key': 'task-other'},
                              'task-other | phase: execution | note: unblocked', before=OTHER_ENTRY)]


def digest(value: bytes | str) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def encoded(document: dict) -> bytes:
    return (json.dumps(document, sort_keys=True, indent=2) + '\n').encode()


def moment(seconds: int = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


@dataclass(frozen=True)
class Delivery:
    """A merged branch: its starting commit, its commits, and the base tip after the merge."""

    branch: str
    base: str
    commits: tuple[str, ...]
    integration: str

    @property
    def tip(self) -> str:
        return self.commits[-1]


@dataclass
class Record:
    """A journal with its hook receipt. Saving binds the receipt to the journal bytes."""

    journal_path: Path
    receipt_path: Path
    journal: dict
    receipt: dict

    def save(self) -> None:
        self.journal['plan_digest'] = digest(encoded({key: self.journal[key] for key in ('repositories', 'actions')}))
        self.journal_path.write_bytes(encoded(self.journal))
        self.receipt.update(journal_revision=digest(encoded(self.journal)), plan_digest=self.journal['plan_digest'])
        self.receipt_path.parent.mkdir(parents=True, exist_ok=True)
        self.receipt_path.write_bytes(encoded(self.receipt))

    @property
    def repository(self) -> dict:
        return self.journal['repositories'][0]

    def share(self, **fields: object) -> None:
        """Change the same field of the journal and the receipt, as one consistent writer would."""
        self.repository.update(fields)
        self.receipt.update(copy.deepcopy(fields))


ROOT: Path
SAVED: dict[str, Delivery] = {}


def setUpModule() -> None:
    global ROOT
    temporary = tempfile.TemporaryDirectory(prefix='finalization-worktree-')
    unittest.addModuleCleanup(temporary.cleanup)
    ROOT = Path(temporary.name).resolve()


class WorktreeFixture(unittest.TestCase):
    """A registered project on a stale base and the worktree of a specification whose branch was merged.

    Repositories record absolute paths. Each test therefore gets a copy of a saved stage at one path.
    """

    stage = 'merged'
    deltas = DELTAS

    def setUp(self) -> None:
        self.work = ROOT / 'work'
        self.author, self.origin, self.project = (self.work / name for name in ('author', 'origin.git', 'project'))
        self.common = self.project / '.git'
        self.worktree = self.project / '.worktrees' / STEM
        self.store = self.common / 'orchestrail-finalize'
        self.registry = self.work / 'config/orchestrail/projects'
        self.evidence = self.work / 'evidence.json'
        self.task = self.worktree / TASK
        shutil.rmtree(self.work, ignore_errors=True)
        saved = ROOT / self.stage
        if saved.exists():
            shutil.copytree(saved, self.work, symlinks=True)
            self.delivery = SAVED[self.stage]
        else:
            self.build()
            shutil.copytree(self.work, saved, symlinks=True)
            SAVED[self.stage] = self.delivery

    def environment(self) -> dict[str, str]:
        kept = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        return {**kept, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
                'FINALIZATION_TEST_ROOT': str(self.worktree), 'HOME': str(self.work / 'home'),
                'XDG_CONFIG_HOME': str(self.work / 'config')}

    def git(self, root: Path, *arguments: str) -> str:
        result = subprocess.run(['git', '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', *arguments], cwd=root,
                                env=self.environment(), text=True, capture_output=True)
        self.assertEqual(0, result.returncode, f'fixture git {arguments}: {result.stderr}')
        return result.stdout.strip()

    def write(self, root: Path, files: dict[str, str]) -> None:
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)

    def commit(self, root: Path, message: str, files: dict[str, str]) -> str:
        self.write(root, files)
        self.git(root, 'add', '--', *files)
        self.git(root, 'commit', '-q', '-m', message)
        return self.git(root, 'rev-parse', 'HEAD')

    def advance(self, files: dict[str, str], *, fetch: bool = True) -> None:
        """Move the origin branch, as another contributor does."""
        self.commit(self.author, 'chore: change the base', files)
        self.git(self.author, 'push', '-q', 'origin', 'main')
        if fetch:
            self.git(self.project, 'fetch', '-q', 'origin')

    def build(self) -> None:
        self.write(self.work, {'home/.keep': '', 'config/orchestrail/projects': f'{self.project}\n'})
        self.author.mkdir(parents=True)
        self.git(self.author, 'init', '-q', '--template=', '-b', 'main')
        self.identify(self.author)
        self.commit(self.author, 'chore: establish baseline', FILES)
        self.git(self.work, 'clone', '-q', '--template=', '--bare', str(self.author), str(self.origin))
        self.git(self.author, 'remote', 'add', 'origin', str(self.origin))
        self.git(self.work, 'clone', '-q', '--template=', str(self.origin), str(self.project))
        self.identify(self.project)
        self.write(self.common, {'info/exclude': '/.worktrees/\n'})
        self.git(self.project, 'worktree', 'add', '-q', '--no-track', '-b', HOME, str(self.worktree), 'origin/main')
        save_workspace(self.common, {
            'schema_version': 1, 'spec': SPEC, 'base': 'main', 'base_tip': self.git(self.project, 'rev-parse', 'main'),
            'state': 'ready', 'path': str(self.worktree), 'home_branch': HOME, 'created_by_run': True,
            'created_at': '2026-12-26T00:00:00Z', 'removed_at': None, 'setup': None})
        self.delivery = self.deliver('feat/delivery', self.documents(), state=True)

    def identify(self, root: Path) -> None:
        for key, value in (('user.name', 'Fixture Author'), ('user.email', 'fixture@example.invalid'),
                           ('orchestrail.fixture', 'true')):
            self.git(root, 'config', key, value)

    def documents(self) -> dict[str, str]:
        return {SPEC: '# Delivery\n\n## Requirements\n- Preserve product scope.\n',
                f'{TASK}/plan.md': ('## Subtasks\n| ID | Name | Depends On | Status |\n|---|---|---|---|\n'
                                    '| T-01 | Deliver | — | reviewed |\n'),
                f'{TASK}/T-01-deliver/description.md': '## Goal\nDeliver product.\n',
                f'{TASK}/knowledge-deltas.json': json.dumps({'schema_version': 1, 'entries': self.deltas})}

    def deliver(self, branch: str, files: dict[str, str], *, state: bool = False) -> Delivery:
        """Commit a branch in the worktree and merge it on the origin after a change by another run."""
        base = self.git(self.worktree, 'rev-parse', 'origin/main')
        self.git(self.worktree, 'switch', '-q', '--no-track', '-c', branch, 'origin/main')
        commits = [self.commit(self.worktree, 'feat: deliver product', {'product': f'{branch}\n', **files})]
        if state:
            commits.append(self.commit(self.worktree, 'docs: record delivery',
                                       {f'{TASK}/state.md': self.state(branch, base, commits[0])}))
        self.git(self.worktree, 'push', '-q', 'origin', branch)
        progress = (self.author / PROGRESS).read_text()
        self.advance({PROGRESS: progress.replace('## Log\n\n', f'## Log\n\n- **Before {branch}.** Done.\n\n'),
                      STATE: FILES[STATE].replace('in progress', 'waiting')})
        self.git(self.author, 'fetch', '-q', 'origin', branch)
        self.git(self.author, 'merge', '-q', '--no-ff', '-m', f'merge: integrate {branch}', 'FETCH_HEAD')
        self.git(self.author, 'push', '-q', 'origin', 'main')
        self.git(self.project, 'fetch', '-q', 'origin')
        return Delivery(branch, base, tuple(commits), self.git(self.project, 'rev-parse', 'origin/main'))

    def state(self, branch: str, base: str, commit: str) -> str:
        return f'''spec_path: {SPEC}
flow: full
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
  branch: {branch}
  base_branch: main
  base_commit: {base}
  commits: {commit} feat: deliver product
''' + SUPPORT

    def go_home(self, delivery: Delivery) -> None:
        """Bring the worktree to the state that Finalization plans: the home branch at the base tip."""
        self.git(self.worktree, 'switch', '-q', HOME)
        self.git(self.worktree, 'merge', '-q', '--ff-only', delivery.integration)

    def scope(self, worktree: Path) -> Path:
        return self.store / digest(str(worktree))

    # Records that one consistent writer could have made

    def record(self, delivery: Delivery, *, name: str = 'task-delivery', version: int = 2, root: Path | None = None,
               repository: Path | None = None, checkout: str = HOME, branches: tuple[str, ...] = (),
               store: Path | None = None) -> Record:
        """Write a record for the deletion of a delivered branch, and of other branches at its tip."""
        repository = repository or self.worktree
        root = root or repository
        task = f'.ai/tasks/todo/{name}'
        identity = digest(f'{root}\0{task}')
        journal_path = root / '.ai/context/finalization' / identity / 'journal.json'
        pack = journal_path.parent / 'recovery' / (digest(str(repository))[:24] + '.pack')
        pack.parent.mkdir(parents=True, exist_ok=True)
        packed = subprocess.run(['git', 'pack-objects', '-q', '--stdout', '--revs'], cwd=repository, check=True,
                                input=f'{delivery.tip}\n'.encode(), capture_output=True, env=self.environment())
        pack.write_bytes(packed.stdout)
        prefix = ['git', '-C', str(repository)]
        candidates, actions = [], []
        for branch in (delivery.branch, *branches):
            ref, tip = f'refs/heads/{branch}', delivery.tip
            candidates.append({
                'leaf': 'T-01', 'branch': branch, 'local_ref': ref, 'original_tip': tip, 'expected_tip': tip,
                'base_commit': delivery.base, 'original_commits': list(delivery.commits), 'remote': 'origin',
                'remote_ref': ref, 'expected_remote_tip': tip, 'integration_method': 'ancestry', 'pr': None,
                'pr_receipt': None, 'recovery_command': [*prefix, 'branch', branch, tip]})
            actions += [
                {'id': f'.:remote:{branch}', 'kind': 'remote-delete', 'repository': str(repository), 'branch': branch,
                 'remote_ref': ref, 'expected_tip': tip,
                 'command': [*prefix, 'push', f'--force-with-lease={ref}:{tip}', 'origin', f':{ref}']},
                {'id': f'.:local:{branch}', 'kind': 'local-delete', 'repository': str(repository), 'branch': branch,
                 'expected_tip': tip, 'command': [*prefix, 'branch', '-d', branch]}]
        url = self.git(self.project, 'config', '--get', 'remote.origin.url')
        bound = {'common_dir': str(self.common), 'candidates': candidates,
                 'integration': {'branch': 'main', 'ref': 'refs/heads/main', 'tip': delivery.integration}}
        if version == 2:
            bound['checkout'] = {'branch': checkout, 'ref': f'refs/heads/{checkout}'}
        recovery = {'repository': str(repository), 'pack_path': str(pack), 'sha256': digest(packed.stdout),
                    'tips': [delivery.tip], 'closure_verified': True, 'verified_at': moment(),
                    'verification': 'fixture pack', 'restore_command': [*prefix, 'index-pack', '--stdin', '--strict'],
                    'restore_stdin': str(pack),
                    'branch_recovery_commands': [row['recovery_command'] for row in candidates]}
        authorization = {'invocation': 'phase-finalize', 'task_path': str(root / task), 'cleanup': True}
        journal = {'schema_version': 1, 'id': identity, 'project_root': str(root), 'task_original': str(root / task),
                   'authorization': authorization, 'outcomes': {'recovery': 'verified'}, 'actions': actions,
                   'recovery': [recovery], 'repositories': [{
                       'name': '.', 'path': str(repository), 'hosting_identity': None, **bound,
                       'remote_identity': {'name': 'origin', 'configured_fetch_urls': [url],
                                           'configured_push_urls': [], 'effective_fetch_urls': [url],
                                           'effective_push_urls': [url]}}]}
        receipt = {'schema_version': version, 'kind': 'task-finalization', 'id': identity,
                   'task_path': str(root / task), 'project_root': str(root), 'repository': str(repository),
                   'journal_path': str(journal_path), 'authorization': authorization, 'recovery': recovery, **bound}
        if store is None:
            store = self.scope(repository) if version == 2 else self.store
        # Both documents get their own values, so that a test can change one of them alone.
        result = Record(journal_path, store / f'{identity}.json', *copy.deepcopy((journal, receipt)))
        result.save()
        return result

    def foreign(self, name: str, store: Path | None = None, **fields: object) -> Path:
        """Write a completed receipt of a worktree that is gone. Nothing it names exists."""
        gone = self.project / '.worktrees' / name
        identity = digest(f'{gone}\0.ai/tasks/todo/task-{name}')
        receipt = {'schema_version': 1, 'kind': 'task-finalization', 'id': identity,
                   'task_path': f'{gone}/.ai/tasks/todo/task-{name}', 'project_root': str(gone),
                   'repository': str(gone), 'common_dir': str(self.common),
                   'journal_path': f'{gone}/.ai/context/finalization/{identity}/journal.json',
                   'journal_revision': '0' * 64, 'plan_digest': '0' * 64, 'authorization': {}, 'integration': {},
                   'candidates': [], 'recovery': {}, **fields}
        path = (store or self.store) / f'{identity}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded(receipt))
        return path

    # Hook decisions

    def event(self, command: str, directory: Path) -> dict:
        return {'session_id': 'fixture', 'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',
                'tool_input': {'command': command}, 'cwd': str(directory), 'permission_mode': 'default'}

    def decision(self, command: str, directory: Path | None = None) -> str:
        return CORE.decide(self.event(command, directory or self.worktree), self.environment()).decision

    def commands(self, delivery: Delivery) -> tuple[str, str]:
        """The two deletions of a delivered branch, without a directory, so that a test can choose one."""
        ref = f'refs/heads/{delivery.branch}'
        return (f'git push --force-with-lease={ref}:{delivery.tip} origin :{ref}', f'git branch -d {delivery.branch}')

    def assert_allowed(self, delivery: Delivery | None = None, directory: Path | None = None) -> None:
        for command in self.commands(delivery or self.delivery):
            self.assertEqual('allow', self.decision(command, directory), command)

    def assert_guarded(self, delivery: Delivery | None = None, directory: Path | None = None) -> None:
        for command in self.commands(delivery or self.delivery):
            self.assertIn(self.decision(command, directory), ('ask', 'deny'), command)

    def assert_refused(self) -> None:
        """The short form for the many cases of a table, whose conditions both deletions share."""
        self.assertIn(self.decision(self.commands(self.delivery)[1]), ('ask', 'deny'))


class DeletionDecisions(WorktreeFixture):
    """Hook decisions in the worktree, with its home branch at the pinned base tip."""

    stage = 'home'

    def build(self) -> None:
        super().build()
        self.go_home(self.delivery)

    def test_a_record_of_the_worktree_allows_its_planned_deletions(self) -> None:
        record = self.record(self.delivery)
        self.assert_allowed()
        for action in record.journal['actions']:
            self.assertEqual('allow', self.decision(shlex.join(action['command']), self.project))

    def test_receipts_of_other_repositories_are_no_match_in_the_worktree(self) -> None:
        self.record(self.delivery)
        self.foreign('gone')
        self.foreign('gone-too', self.scope(self.worktree))
        self.record(self.delivery, version=1, repository=self.project)
        self.assert_allowed()

    def test_a_record_grants_no_other_command(self) -> None:
        self.record(self.delivery)
        self.assert_allowed()
        push, _ = self.commands(self.delivery)
        for command in ('git branch -D feat/delivery', f'git branch -d feat/delivery {HOME}', 'git branch -d main',
                        push.replace(self.delivery.tip, self.delivery.base), push + ' :refs/heads/main',
                        push.replace('origin :', 'origin HEAD:'), 'git push --force origin :refs/heads/feat/delivery',
                        f'touch notes; {push}'):
            with self.subTest(command=command):
                self.assertIn(self.decision(command), ('ask', 'deny'))

    def test_each_different_field_of_a_record_is_refused(self) -> None:
        def older_checkout(record: Record) -> None:
            record.repository['checkout'] = {'branch': 'spec/other', 'ref': 'refs/heads/spec/other'}

        def no_checkout_in_journal(record: Record) -> None:
            del record.repository['checkout']

        def no_checkout_in_receipt(record: Record) -> None:
            del record.receipt['checkout']

        def other_candidate_tip(record: Record) -> None:
            record.repository['candidates'][0]['expected_tip'] = self.delivery.base
            record.share(candidates=record.repository['candidates'])

        def uncovered_candidate(record: Record) -> None:
            candidate = record.repository['candidates'][0]
            candidate['original_commits'] = [self.unmerged, self.delivery.tip]
            record.share(candidates=[candidate])

        def no_authorization(record: Record) -> None:
            for document in (record.journal, record.receipt):
                document['authorization']['cleanup'] = False

        def other_command(record: Record) -> None:
            for action in record.journal['actions']:
                action['command'] = ['git', 'status']

        self.unmerged = self.git(self.worktree, 'commit-tree', '-m', 'unmerged', '-p', self.delivery.base,
                                 f'{self.delivery.base}^{{tree}}')
        main = {'branch': 'main', 'ref': 'refs/heads/main'}
        cases: dict[str, Callable[[Record], object]] = {
            'version 1 with a checkout': lambda record: record.receipt.update(schema_version=1),
            'unknown version': lambda record: record.receipt.update(schema_version=3),
            'unknown field': lambda record: record.receipt.update(note='x'),
            'no checkout in the receipt': no_checkout_in_receipt,
            'no checkout in the journal': no_checkout_in_journal,
            'another checkout in the journal': older_checkout,
            'branch and ref of the checkout differ': lambda record: record.share(
                checkout={'branch': HOME, 'ref': 'refs/heads/spec/other'}),
            'unknown field of the checkout': lambda record: record.share(
                checkout={'branch': HOME, 'ref': f'refs/heads/{HOME}', 'tip': self.delivery.integration}),
            'the base as checkout': lambda record: record.share(checkout=main),
            'another common directory': lambda record: record.share(common_dir=str(self.origin)),
            'an older integration tip': lambda record: record.share(integration={**main, 'tip': self.delivery.base}),
            'another candidate tip': other_candidate_tip,
            'a candidate commit outside the base': uncovered_candidate,
            'no candidates': lambda record: record.share(candidates=[]),
            'no planned action': lambda record: record.journal.update(actions=[]),
            'another planned command': other_command,
            'no authorization': no_authorization,
            'recovery not verified': lambda record: record.journal['outcomes'].update(recovery='required'),
        }
        self.record(self.delivery)
        self.assert_allowed()
        for name, change in cases.items():
            with self.subTest(name):
                record = self.record(self.delivery)
                change(record)
                record.save()
                self.assert_refused()
        self.record(self.delivery)
        self.assert_allowed()

    def test_a_receipt_that_is_not_bound_to_its_journal_is_refused(self) -> None:
        record = self.record(self.delivery)
        self.assert_allowed()
        original = record.receipt_path.read_bytes()
        for field, value in (('journal_revision', '0' * 64), ('plan_digest', '0' * 64), ('id', '0' * 64),
                             ('project_root', str(self.project)), ('kind', 'other'), ('recovery', {}),
                             ('journal_path', str(self.worktree / 'journal.json')),
                             ('task_path', str(self.worktree / '.ai/tasks/todo/task-other'))):
            with self.subTest(field=field):
                record.receipt_path.write_bytes(encoded({**json.loads(original), field: value}))
                self.assert_refused()

    def test_a_missing_or_changed_recovery_pack_is_refused(self) -> None:
        record = self.record(self.delivery)
        self.assert_allowed()
        pack = Path(record.receipt['recovery']['pack_path'])
        pack.write_bytes(pack.read_bytes() + b'changed')
        self.assert_guarded()
        pack.unlink()
        self.assert_guarded()

    def test_each_change_of_the_repository_is_refused(self) -> None:
        tip, ref = self.delivery.integration, f'refs/heads/{HOME}'
        tracking, candidate = 'refs/remotes/origin/main', f'refs/heads/{self.delivery.branch}'
        elsewhere = str(self.work / 'elsewhere')
        cases = {
            'another branch at the same tip': (['switch', '-q', '-c', 'spec/other'], ['switch', '-q', HOME]),
            'no branch': (['switch', '-q', '--detach'], ['switch', '-q', HOME]),
            'a newer home branch': (['commit', '-q', '--allow-empty', '-m', 'new'], ['update-ref', ref, tip]),
            'a protected home branch': (['config', 'orchestrail.protectedBranch', 'spec/*'],
                                        ['config', '--unset', 'orchestrail.protectedBranch']),
            'an older remote-tracking base': (['update-ref', tracking, self.delivery.base],
                                              ['update-ref', tracking, tip]),
            'no remote-tracking base': (['update-ref', '-d', tracking], ['update-ref', tracking, tip]),
            'another candidate tip': (['update-ref', candidate, self.delivery.base],
                                      ['update-ref', candidate, self.delivery.tip]),
            'a candidate in another worktree': (['worktree', 'add', '-q', elsewhere, self.delivery.branch],
                                                ['worktree', 'remove', elsewhere]),
            'another origin': (['config', 'remote.origin.url', str(self.author)],
                               ['config', 'remote.origin.url', str(self.origin)]),
            'a staged edit': (['rm', '-q', '--cached', 'notes'], ['add', 'notes']),
        }
        self.record(self.delivery)
        self.assert_allowed()
        for name, (change, undo) in cases.items():
            with self.subTest(name):
                self.git(self.worktree, *change)
                self.assert_refused()
                self.git(self.worktree, *undo)
        self.assert_allowed()

    def test_the_home_branch_cannot_be_a_candidate(self) -> None:
        self.git(self.worktree, 'branch', 'feat/second', self.delivery.tip)
        second = self.record(self.delivery, branches=('feat/second',))
        self.assert_allowed()
        second.receipt_path.unlink()
        self.record(self.delivery, branches=(HOME,))
        self.assert_guarded()

    def test_a_journal_of_another_checkout_is_refused(self) -> None:
        own = self.record(self.delivery)
        self.assert_allowed()
        own.receipt_path.unlink()
        self.record(self.delivery, root=self.project)
        self.assert_guarded()

    def test_the_main_checkout_accepts_no_record_of_this_kind(self) -> None:
        self.record(self.delivery)
        self.assert_allowed()
        self.git(self.project, 'switch', '-q', '--no-track', '-c', 'spec/main', 'origin/main')
        self.record(self.delivery, repository=self.project, checkout='spec/main')
        self.assert_guarded(directory=self.project)

    def test_a_worktree_outside_the_registered_project_is_refused(self) -> None:
        self.record(self.delivery)
        self.assert_allowed(directory=self.worktree / '.ai')
        self.registry.write_text(f'{self.worktree}/.ai\n')
        self.assert_guarded(directory=self.worktree / '.ai')

    def test_a_record_serves_only_its_worktree(self) -> None:
        self.record(self.delivery)
        second = self.project / '.worktrees/second'
        self.git(self.project, 'worktree', 'add', '-q', '-b', 'spec/second', str(second), self.delivery.integration)
        self.assert_allowed()
        for directory in (self.project, second):
            self.assert_guarded(directory=directory)

    def test_matches_of_both_locations_count_together(self) -> None:
        shared = self.record(self.delivery, store=self.store)
        self.record(self.delivery)
        self.assert_guarded()
        shared.receipt_path.unlink()
        self.assert_allowed()

    def test_the_limit_of_receipt_files_applies_to_each_location(self) -> None:
        self.record(self.delivery)
        for number in range(64):
            self.foreign(f'gone-{number}')
            if number:
                self.foreign(f'gone-{number}', self.scope(self.worktree))
        self.assert_allowed()
        for store in (self.store, self.scope(self.worktree)):
            extra = self.foreign('one-too-many', store)
            self.assert_guarded()
            extra.unlink()

    def test_a_damaged_receipt_is_refused_in_both_locations(self) -> None:
        def text(content: bytes) -> Callable[[Path], object]:
            return lambda path: path.write_bytes(content)

        def linked(path: Path) -> None:
            path.rename(self.work / 'moved')
            path.symlink_to(self.work / 'moved')

        def directory(path: Path) -> None:
            path.unlink()
            path.mkdir()

        def renamed(path: Path) -> None:
            path.rename(path.with_name('0' * 64 + '.json'))

        def missing_field(path: Path) -> None:
            path.write_bytes(encoded({key: value for key, value in json.loads(path.read_bytes()).items()
                                      if key != 'candidates'}))

        damages = {
            'no JSON': text(b'{'), 'no object': text(b'[]'), 'a repeated key': text(b'{"id": 1, "id": 1}'),
            'no UTF-8': text(b'"\xff"'), 'too large': text(b' ' * (CORE.MAX_JOURNAL_BYTES + 1)),
            'a link': linked, 'a directory': directory, 'another name': renamed, 'a missing field': missing_field}
        fields: dict[str, dict[str, object]] = {
            'an unknown field': {'note': 'x'}, 'version 1 with a checkout': {'checkout': {}},
            'version 2 without a checkout': {'schema_version': 2}, 'an unknown version': {'schema_version': 3},
            'a version that is no number': {'schema_version': True}, 'a relative repository': {'repository': 'gone'},
            'no repository': {'repository': None}, 'a relative common directory': {'common_dir': '.git'}}
        self.record(self.delivery)
        self.assert_allowed()
        for store in (self.store, self.scope(self.worktree)):
            for name in (*damages, *fields):
                with self.subTest(name, own=store != self.store):
                    before = set(store.iterdir())
                    path = self.foreign('gone', store, **fields.get(name, {}))
                    damages.get(name, lambda path: None)(path)
                    self.assert_refused()
                    for left in set(store.iterdir()) - before:
                        left.rmdir() if left.is_dir() and not left.is_symlink() else left.unlink()
        self.assert_allowed()

    def test_an_unusable_directory_of_receipts_is_refused(self) -> None:
        self.record(self.delivery)
        self.assert_allowed()
        scope, moved = self.scope(self.worktree), self.work / 'moved'
        scope.rename(moved)
        scope.symlink_to(moved, target_is_directory=True)
        self.assert_guarded()
        scope.unlink()
        scope.write_text('not a directory')
        self.assert_guarded()

    def test_an_invalid_receipt_that_names_the_worktree_is_refused(self) -> None:
        self.record(self.delivery)
        cases: dict[str, Callable[[], Record]] = {
            'version 1': lambda: self.record(self.delivery, name='task-other', version=1),
            'version 2 without its journal': lambda: self.record(self.delivery, name='task-other', store=self.store)}
        self.assert_allowed()
        for name, make in cases.items():
            with self.subTest(name):
                record = make()
                record.journal_path.unlink()
                self.assert_refused()
                record.receipt_path.unlink()
        self.assert_allowed()

    def test_damaged_records_of_another_worktree_change_no_decision(self) -> None:
        self.record(self.delivery)
        other = self.scope(self.project / '.worktrees/other')
        self.foreign('other', other).write_bytes(b'{')
        self.assert_allowed()
        other.rename(self.work / 'moved')
        other.symlink_to(self.work / 'moved', target_is_directory=True)
        self.assert_allowed()

    def test_a_receipt_that_spells_the_worktree_in_another_way_is_refused(self) -> None:
        self.record(self.delivery)
        alias = self.work / 'alias'
        alias.symlink_to(self.project, target_is_directory=True)
        own, common = str(self.worktree), str(self.common)
        cases = [{'repository': value} for value in (
            own + '/', own.replace('/.worktrees/', '/./.worktrees/'), own.replace('/.worktrees/', '//.worktrees/'),
            f'{own}/../{STEM}', '/' + own, str(alias / '.worktrees' / STEM))]
        if Path(own.replace(STEM, STEM.upper())).exists():
            cases.append({'repository': own.replace(STEM, STEM.upper())})
        cases += [{'common_dir': common + '/'}, {'common_dir': f'{common}/./'}]
        self.assert_allowed()
        for fields in cases:
            with self.subTest(fields):
                receipt = self.foreign('gone', **fields)
                self.assert_refused()
                receipt.unlink()
        self.foreign('gone')
        self.assert_allowed()

    def test_a_receipt_path_through_a_missing_directory_is_refused(self) -> None:
        # The file system cannot resolve this path, although it names the worktree.
        self.record(self.delivery)
        self.assert_allowed()
        self.foreign('gone', repository=f'{self.worktree.parent}/missing/../{STEM}')
        self.assert_refused()

    def second_phase(self) -> Delivery:
        """Deliver again from the same worktree, after the branches of the first phase are deleted."""
        self.git(self.worktree, 'branch', '-q', '-D', self.delivery.branch)
        second = self.deliver('feat/second', {})
        self.go_home(second)
        return second

    def test_a_second_phase_in_a_kept_worktree_can_delete_its_branches(self) -> None:
        self.record(self.delivery)
        self.assert_allowed()
        second = self.second_phase()
        self.record(second, name='task-delivery-p2')
        self.assert_allowed(second)
        self.git(self.worktree, 'branch', self.delivery.branch, self.delivery.tip)
        self.assert_guarded()

    def test_a_second_phase_in_a_new_worktree_can_delete_its_branches(self) -> None:
        self.record(self.delivery)
        self.assert_allowed()
        archived = self.common / 'orchestrail-archive/hook-records'
        archived.parent.mkdir()
        self.scope(self.worktree).rename(archived)
        self.git(self.project, 'worktree', 'remove', str(self.worktree))
        self.git(self.project, 'worktree', 'add', '-q', str(self.worktree), HOME)
        second = self.second_phase()
        record = self.record(second, name='task-delivery-p2')
        self.assert_allowed(second)
        # A receipt of the removed worktree that was not archived names this path without its journal.
        left = next(archived.iterdir())
        shutil.copy(left, record.receipt_path.with_name(left.name))
        self.assert_guarded(second)

    # Decisions outside the worktree of a specification, which stay as they are

    def test_decisions_in_the_main_checkout_stay_unchanged(self) -> None:
        self.git(self.project, 'merge', '-q', '--ff-only', 'origin/main')
        self.record(self.delivery, version=1, repository=self.project)
        self.record(self.delivery)
        self.foreign('other', self.scope(self.project / '.worktrees/other')).write_bytes(b'{')
        self.foreign('own', self.scope(self.project)).write_bytes(b'{')
        self.assert_allowed(directory=self.project)
        for change in ({}, {'schema_version': 3}):
            other = self.foreign('gone', **change)
            self.assert_guarded(directory=self.project)
            other.unlink()
        second = self.record(self.delivery, store=self.store)
        self.assert_guarded(directory=self.project)
        second.receipt_path.unlink()
        self.assert_allowed(directory=self.project)

    def test_decisions_in_another_linked_worktree_stay_unchanged(self) -> None:
        linked = self.work / 'linked'
        self.git(self.project, 'switch', '-q', '-c', 'work')
        self.git(self.project, 'worktree', 'add', '-q', str(linked), 'main')
        self.git(linked, 'merge', '-q', '--ff-only', 'origin/main')
        self.registry.write_text(f'{self.project}\n{linked}\n')
        self.record(self.delivery, version=1, repository=linked)
        self.assert_allowed(directory=linked)
        self.foreign('gone')
        self.assert_guarded(directory=linked)


class HelperFixture(WorktreeFixture):
    """Runs of the Finalization helper in the worktree, which starts on the delivered branch."""

    def evidence_file(self, **fields: object) -> None:
        heads = [{'repository': '.', 'branch': self.delivery.branch, 'head_sha': self.delivery.tip}]
        self.evidence.write_text(json.dumps({
            'schema_version': 1, 'pull_requests': [], 'attestations': [], 'delivery_heads': heads,
            'provenance': {'kind': 'controlled-fixture', 'root': str(self.worktree), 'observed_at': moment()},
            'knowledge_inventory': INVENTORY, **fields}))

    def call(self, command: str, *options: str) -> dict:
        result = subprocess.run([sys.executable, '-B', str(HELPER), command, str(self.task), '--root',
                                 str(self.worktree), '--evidence', str(self.evidence), *options],
                                text=True, capture_output=True, env=self.environment())
        self.assertTrue(result.stdout, result.stderr)
        return json.loads(result.stdout)

    def checkpoint(self, command: str, prior: dict | None = None, *options: str) -> dict:
        revision = prior['revision'] if prior else 'absent'
        return self.call(command, '--authorize', '--expected-revision', revision, *options)

    def succeed(self, status: str, result: dict) -> dict:
        self.assertEqual(status, result['status'], result['failures'])
        return result

    def blocked(self, result: dict, check: str) -> str:
        self.assertEqual([check], [row['check'] for row in result['failures']], result.get('status'))
        return result['failures'][0]['reason']

    def prepare(self, **evidence: object) -> dict:
        self.evidence_file(**evidence)
        planned = self.succeed('recovery-required', self.checkpoint('prepare'))
        for action in planned['recovery_actions']:
            pack = Path(action['pack_path'])
            pack.parent.mkdir(parents=True, exist_ok=True)
            made = subprocess.run(action['command'], input=action['stdin'].encode(), capture_output=True,
                                  check=True, env=self.environment())
            pack.write_bytes(made.stdout)
        return self.succeed('prepared', self.checkpoint('prepare', planned))

    def execute(self, prior: dict) -> dict:
        for action in prior['actions']:
            self.git(self.worktree, *action['command'][1:])
        return self.succeed('recorded', self.checkpoint('record', prior))

    def attest(self, changes: list[dict] | None = None, **evidence: object) -> None:
        """Supply the evidence of an independent reviewer for the pinned tip."""
        state = digest((self.task / 'state.md').read_bytes())
        shared = {'task_path': str(self.task), 'state_sha256': state, 'result': 'pass', 'observed_at': moment(),
                  'source_tips': {str(self.worktree): self.delivery.integration},
                  'provenance': 'independent fixture reviewer'}
        command = ['git', '-C', str(self.worktree), 'show', self.delivery.integration + ':product']
        verified = {'commands': [{'argv': command, 'exit_code': 0, 'stderr': '',
                                  'stdout': self.git(self.worktree, *command[3:])}],
                    'coverage': 'Committed product contents at the pinned tip.'}
        self.evidence_file(attestations=[
            {'kind': 'knowledge', **shared, **({'file_changes': changes} if changes is not None else {})},
            {'kind': 'audit', **shared}, {'kind': 'verification', **shared, **verified}], **evidence)

    def changed(self) -> list[dict]:
        """The declared changes of an attestation: all inventoried files that differ from the pinned tip."""
        rows = [{'path': row['path'], 'before_sha256': digest(self.pinned(row['path'])),
                 'after_sha256': digest((self.worktree / row['path']).read_bytes())} for row in INVENTORY]
        return [row for row in rows if row['before_sha256'] != row['after_sha256']]

    def pinned(self, path: str) -> bytes:
        result = subprocess.run(['git', 'cat-file', 'blob', f'{self.delivery.integration}:{path}'], check=True,
                                cwd=self.worktree, capture_output=True, env=self.environment())
        return result.stdout

    def rendering(self, replacements: tuple[dict, ...] = (),
                  relocation: Relocation | None = None) -> delivery_knowledge.Rendering:
        deltas = delivery_knowledge.parse_deltas(self.delta_file().read_bytes())
        return delivery_knowledge.render({row['path']: self.pinned(row['path']) for row in INVENTORY}, deltas,
                                         delivery_knowledge.parse_replacements(list(replacements), deltas),
                                         relocation=relocation)

    def delta_file(self) -> Path:
        completed = self.worktree / f'.ai/tasks/completed/task-{STEM}/knowledge-deltas.json'
        return completed if completed.exists() else self.task / 'knowledge-deltas.json'

    def shared_files(self) -> dict[str, bytes]:
        return {row['path']: (self.worktree / row['path']).read_bytes() for row in INVENTORY}


class FinalizationPlan(HelperFixture):
    """What Finalization plans, pins and publishes for the worktree."""

    def test_the_plan_leads_to_the_home_branch_and_reads_no_local_base(self) -> None:
        stale = self.commit(self.project, 'chore: local work of the owner', {'notes': 'local\n'})
        prepared = self.prepare()
        repository = prepared['repositories'][0]
        tip = self.delivery.integration
        self.assertEqual({'branch': 'main', 'ref': 'refs/heads/main', 'tip': tip}, repository['integration'])
        self.assertEqual({'branch': HOME, 'ref': f'refs/heads/{HOME}'}, repository['checkout'])
        prefix = ['git', '-C', str(self.worktree)]
        self.assertEqual([[*prefix, 'switch', '--no-overwrite-ignore', HOME], [*prefix, 'merge', '--ff-only', tip]],
                         [action['command'] for action in prepared['actions'][:2]])
        self.assertEqual(['remote-delete', 'local-delete'], [action['kind'] for action in prepared['actions'][2:]])
        self.assertEqual(stale, self.git(self.project, 'rev-parse', 'refs/heads/main'))

    def test_the_receipt_of_a_worktree_is_stored_in_its_own_directory(self) -> None:
        prepared = self.prepare()
        path = self.scope(self.worktree) / f'{prepared["id"]}.json'
        self.assertEqual([str(path)], prepared['hook_receipts'])
        self.assertEqual([self.scope(self.worktree)], list(self.store.iterdir()))
        receipt = json.loads(path.read_bytes())
        self.assertEqual((2, prepared['repositories'][0]['checkout']), (receipt['schema_version'], receipt['checkout']))

    def test_an_earlier_journal_is_continued_in_its_place(self) -> None:
        workspace = next((self.common / 'orchestrail-worktrees').iterdir())
        workspace.rename(self.work / 'workspace')
        prepared = self.prepare()
        (self.work / 'workspace').rename(workspace)
        again = self.succeed('prepared', self.checkpoint('prepare', prepared))
        self.assertEqual([str(self.store / f'{prepared["id"]}.json')], again['hook_receipts'])
        self.assertEqual(prepared['actions'], again['actions'])
        self.assertNotIn('checkout', again['repositories'][0])
        self.assertEqual(['switch', 'pull'], [action['command'][3] for action in again['actions'][:2]])
        self.assertEqual(1, len(list(self.store.iterdir())))

    def test_an_unsuitable_start_is_refused_before_any_write(self) -> None:
        def diverged() -> None:
            tree = self.git(self.worktree, 'rev-parse', f'{HOME}^{{tree}}')
            commit = self.git(self.worktree, 'commit-tree', '-m', 'own work', '-p', HOME, tree)
            self.git(self.worktree, 'update-ref', f'refs/heads/{HOME}', commit)

        def home_is_delivered() -> None:
            path = next((self.common / 'orchestrail-worktrees').iterdir())
            path.write_text(json.dumps({**json.loads(path.read_text()), 'home_branch': self.delivery.branch}))

        cases = {
            'checkout-diverged': diverged,
            'branch-protected': lambda: self.git(self.project, 'config', 'orchestrail.protectedBranch', 'spec/*'),
            'checkout-invalid': home_is_delivered,
            'integration-unverified': lambda: self.git(self.project, 'update-ref', 'refs/remotes/origin/main',
                                                       self.delivery.base)}
        for check, change in cases.items():
            with self.subTest(check):
                self.setUp()
                self.evidence_file()
                change()
                self.blocked(self.checkpoint('prepare'), check)
                self.assertFalse((self.worktree / '.ai/context/finalization').exists())
                self.assertFalse(self.store.exists())

    def test_a_base_advance_changes_no_plan(self) -> None:
        prepared = self.prepare()
        self.advance({STATE: FILES[STATE].replace('in progress', 'finished')}, fetch=False)
        # Only a fetched tip can show that the base was not rewound.
        self.blocked(self.checkpoint('prepare', prepared), 'integration-object-unavailable')
        self.git(self.project, 'fetch', '-q', 'origin')
        again = self.succeed('prepared', self.checkpoint('prepare', prepared))
        self.assertEqual(prepared['actions'], again['actions'])
        self.assertEqual(self.delivery.integration, again['repositories'][0]['integration']['tip'])
        done = self.execute(again)
        self.assertEqual(('complete', 'complete'), (done['outcomes']['checkout'], done['outcomes']['cleanup']))

    def test_a_rewound_base_stops_a_started_finalization(self) -> None:
        prepared = self.prepare()
        self.git(self.author, 'push', '-q', '--force', 'origin', f'{self.delivery.base}:refs/heads/main')
        reason = self.blocked(self.checkpoint('record', prepared), 'integration-diverged')
        self.assertIn(self.delivery.integration, reason)
        self.assertIn(self.delivery.base, reason)


class ChangedBase(HelperFixture):
    """A base that changes again before Finalization starts."""

    def change(self, files: dict[str, str | bytes | None]) -> None:
        """Move the fetched base. A path without content is removed."""
        for name, content in files.items():
            path = self.author / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if content is None:
                path.unlink()
            else:
                path.write_bytes(content.encode() if isinstance(content, str) else content)
            self.git(self.author, 'add', '--', name)
        self.git(self.author, 'commit', '-q', '-m', 'chore: change the base')
        self.git(self.author, 'push', '-q', 'origin', 'main')
        self.git(self.project, 'fetch', '-q', 'origin')
        self.delivery = replace(self.delivery, integration=self.git(self.project, 'rev-parse', 'origin/main'))

    def refused(self, check: str, *named: str) -> None:
        reason = self.blocked(self.checkpoint('prepare'), check)
        for text in named:
            self.assertIn(text, reason)
        self.assertFalse((self.worktree / '.ai/context/finalization').exists())
        self.assertFalse(self.store.exists())


class PinnedContents(ChangedBase):
    """Contents of the base that no later step could correct, because the pinned tip stays."""

    def test_a_file_that_no_change_can_use_is_refused_until_the_base_is_corrected(self) -> None:
        self.evidence_file()
        self.change({STATE: FILES[STATE].replace('# State\n', 'State\n=====\n')})
        self.refused('knowledge-file-unusable', STATE, 'line 2', 'underlined heading')
        self.change({STATE: FILES[STATE]})
        prepared = self.prepare()
        self.assertEqual(self.delivery.integration, prepared['repositories'][0]['integration']['tip'])
        rendered = self.succeed('rendered', self.checkpoint('render', self.execute(prepared)))
        self.assertEqual([], rendered['knowledge_rendering']['conflicts'])
        self.assertEqual(self.rendering().files, self.shared_files())

    def test_an_absent_or_unreadable_file_is_refused_at_the_start(self) -> None:
        listed = [row for row in INVENTORY if row['path'] != STATE]
        for content, inventory in ((None, INVENTORY), (None, listed), (b'\xff\n', INVENTORY)):
            with self.subTest(content=content, listed=inventory is INVENTORY):
                self.setUp()
                self.evidence_file(knowledge_inventory=inventory)
                self.change({STATE: content})
                self.refused('knowledge-file-unusable', STATE)

    def test_a_conflict_that_a_replacement_resolves_does_not_stop_the_start(self) -> None:
        # Indented text is clear as it is, but would continue an entry that is inserted above it.
        row = '| 0002 | Other | Accepted | 2026-12-02 | 0002-other.md |\n'
        self.change({PROGRESS: FILES[PROGRESS].replace('- **', '  - **'),
                     DECISIONS: FILES[DECISIONS].replace('0001-first.md |\n', f'0001-first.md |\n{row}'),
                     SPECS: FILES[SPECS] + '\n## Active\n'})
        self.assertEqual({'log': 'structure-unclear', 'decision': 'anchor-repeated', 'listed': 'anchor-repeated'},
                         {conflict.id: conflict.reason for conflict in self.rendering().conflicts})
        ends = {'operation': 'insert-entry', 'anchor': 'end'}
        fields = {'log': ends, 'decision': {'after': DELTAS[2]['after'].replace('| 0002 |', '| 0003 |')},
                  'listed': {**ends, 'after': f'- 044 — [Delivery]({STEM}.md)'}}
        self.assertEqual((), self.rendering(self.reviewed(fields)).conflicts)
        self.evidence_file()
        self.succeed('recovery-required', self.checkpoint('prepare'))

    def reviewed(self, fields: dict[str, dict]) -> tuple[dict, ...]:
        """Replacements of recorded changes, each with a review of its file after all of them."""
        changes = [{key: value for key, value in change.items() if key != 'source_step'} | fields[change['id']]
                   for change in self.deltas if change['id'] in fields]
        deltas = delivery_knowledge.parse_deltas(self.delta_file().read_bytes())

        def with_subjects(files: dict[str, bytes]) -> list[dict]:
            return [{**change, 'review': {'observed_at': moment(), 'provenance': 'independent fixture reviewer',
                                          'subject': digest(files[change['path']]), 'result': 'pass'}}
                    for change in changes]

        pinned = {row['path']: self.pinned(row['path']) for row in INVENTORY}
        chosen = delivery_knowledge.parse_replacements(with_subjects(pinned), deltas)
        return tuple(with_subjects(delivery_knowledge.preview(pinned, deltas, chosen).files))

    def test_a_decision_index_that_takes_no_row_is_refused_until_it_is_corrected(self) -> None:
        index, row = FILES[DECISIONS], '| 0001 | First | Accepted | 2026-12-01 | 0001-first.md |\n'
        table = index.partition('\n\n')[2].partition('\n\n')[0] + '\n'
        for content, detail in ((index.replace(row, f'{row}\n{row.replace("0001", "0000")}'), 'line 7'),
                                (index.replace(row, f'{row}Text.\n'), 'line 6'),
                                ('# Decisions\n', '0 tables'), (f'{index}\n{table}', '2 tables')):
            with self.subTest(detail=detail):
                self.setUp()
                self.evidence_file()
                self.change({DECISIONS: content})
                self.refused('knowledge-file-unusable', DECISIONS, detail)
        self.change({DECISIONS: index})
        self.succeed('recovery-required', self.checkpoint('prepare'))

    def test_a_task_record_that_the_archive_step_refuses_is_refused_at_the_start(self) -> None:
        path = '.ai/tasks/completed/task-other/state.md'
        own = f'spec_path: {SPEC}\n'
        for check, content in (('spec-phase-invalid', f'{own}active_phase: first\n'),
                               ('state-ambiguous', 'spec_path: a.md\nspec_path: b.md\n'),
                               ('state-ambiguous', f'{own}## Phases\n## Phases\n'),
                               ('unsafe-path', 'spec_path: ../outside.md\n'), ('input-unreadable', b'\xff\n')):
            with self.subTest(content=content):
                self.setUp()
                self.evidence_file()
                self.change({path: content})
                self.refused(check, 'task-other')

    def test_another_unfinished_task_of_the_specification_does_not_stop_the_start(self) -> None:
        self.evidence_file()
        self.change({'.ai/tasks/todo/task-other/state.md': f'spec_path: {SPEC}\n'})
        self.succeed('recovery-required', self.checkpoint('prepare'))

    def test_a_stored_record_with_other_rows_is_refused_at_the_start(self) -> None:
        path = f'.ai/finalization-records/task-{STEM}.json'
        record = {'schema_version': 1, 'task_name': f'task-{STEM}', 'origin': 'finish', 'journal_revision': '0' * 64,
                  'recorded_at': '2026-12-26T00:00:00Z', 'composite_bindings': [], 'retroactive_bindings': []}
        for content in ('{}', json.dumps({**record, 'composite_bindings': [{'composite': 'T-01'}]})):
            with self.subTest(content=content):
                self.setUp()
                self.evidence_file()
                self.change({path: content})
                self.refused('record-refused', path)
        self.change({path: json.dumps(record)})
        self.succeed('recovery-required', self.checkpoint('prepare'))

    def test_an_inventoried_file_that_the_base_lacks_is_refused_before_any_write(self) -> None:
        environment = {'path': '.ai/context/environment.md', 'kind': 'current-record'}
        self.write(self.worktree, {environment['path']: 'only here\n'})
        self.evidence_file(knowledge_inventory=[*INVENTORY, environment])
        self.refused('knowledge-change-invalid', environment['path'])

    def test_untracked_archive_destination_blocks_before_cleanup(self) -> None:
        self.evidence_file()
        path = f'.ai/tasks/completed/task-{STEM}'
        self.write(self.worktree, {f'{path}/notes.txt': 'local copy'})
        self.refused('archive-collision', path)
        self.assertEqual('local copy', (self.worktree / path / 'notes.txt').read_text())

    def test_a_base_that_the_archive_step_would_refuse_is_refused_at_the_start(self) -> None:
        link = f'See [gone](../tasks/todo/task-{STEM}/gone.md).\n'
        cases = (('protected-content-changed', f'{TASK}/plan.md', 'other\n'),
                 ('requirements-changed', SPEC, '# Delivery\n\n## Requirements\n- Another scope.\n'),
                 ('archive-collision', f'.ai/tasks/completed/task-{STEM}/state.md', 'other\n'),
                 ('archive-collision', f'.ai/specs/completed/{STEM}.md', 'other\n'),
                 ('archive-link-broken', STATE, FILES[STATE].replace('## Done\n', f'## Done\n\n{link}')))
        for check, path, content in cases:
            with self.subTest(path=path, check=check):
                self.setUp()
                self.evidence_file()
                self.change({path: content})
                self.refused(check, path)

    def test_files_of_the_task_that_git_does_not_track_stay_with_it(self) -> None:
        self.write(self.common, {'info/exclude': '/.worktrees/\n*.log\n'})
        self.write(self.worktree, {f'{TASK}/notes.txt': 'untracked\n', f'{TASK}/run.log': 'ignored\n'})
        self.execute(self.prepare())
        self.assertEqual('ignored\n', (self.task / 'run.log').read_text())

    def test_a_task_that_changed_on_the_base_is_finalized_from_the_home_branch(self) -> None:
        plan = (self.author / TASK / 'plan.md').read_text()
        self.change({f'{TASK}/plan.md': plan + '\nSee [gone](gone.md).\n'})
        self.go_home(self.delivery)
        self.evidence_file()
        self.refused('archive-link-broken', 'gone.md')
        self.change({f'{TASK}/plan.md': plan + '\nNote.\n'})
        self.go_home(self.delivery)
        self.succeed('recovery-required', self.checkpoint('prepare'))


class LocalArchiveDirectory(ChangedBase):
    stage = 'local-archive'
    destination = f'.ai/tasks/completed/task-{STEM}'

    def documents(self) -> dict[str, str]:
        return {**super().documents(), f'{self.destination}/old': 'tracked'}

    def test_empty_local_directory_survives_a_tracked_sibling_removal(self) -> None:
        self.change({f'{self.destination}/old': None})
        self.evidence_file()
        empty = self.worktree / self.destination / 'empty'
        empty.mkdir()
        self.refused('archive-collision', self.destination)
        self.assertTrue(empty.is_dir())


class AddedSharedFile(ChangedBase):
    """The delivery changes a shared file that another run added to the base after the branch started."""

    stage = 'added'
    deltas = [*DELTAS, delta('component', ARCHITECTURE, 'insert-entry', '## Components', '- Delivery.')]

    def build(self) -> None:
        super().build()
        self.change({ARCHITECTURE: '# Architecture\n\n## Components\n\n- Product.\n'})

    def test_a_file_that_only_the_base_has_is_inventoried_and_rendered(self) -> None:
        self.evidence_file()
        self.refused('knowledge-change-invalid', ARCHITECTURE)
        prepared = self.prepare(knowledge_inventory=[*INVENTORY, {'path': ARCHITECTURE, 'kind': 'current-record'}])
        self.succeed('rendered', self.checkpoint('render', self.execute(prepared)))
        self.assertIn('- Delivery.\n', (self.worktree / ARCHITECTURE).read_text())


class RewrittenDelivery(ChangedBase):
    """A pull request that the origin merged with new commits, so that only contents are equal."""

    stage = 'rewritten'
    pull = 'https://example.invalid/pull/1'

    def state(self, branch: str, base: str, commit: str) -> str:
        line = f'  commits: {commit} feat: deliver product\n'
        return super().state(branch, base, commit).replace(line, f'{line}  pr: {self.pull}\n')

    def test_equal_contents_with_another_history_are_accepted(self) -> None:
        tip, branch = self.delivery.tip, self.delivery.branch
        for name, command in {'squash': ['merge', '-q', '--squash', tip],
                              'rebase': ['cherry-pick', *self.delivery.commits]}.items():
            with self.subTest(name):
                self.setUp()
                self.git(self.author, 'reset', '-q', '--hard', 'HEAD^1')
                self.git(self.author, *command)
                if name == 'squash':
                    self.git(self.author, 'commit', '-q', '-m', 'feat: integrate the delivery')
                merged = self.git(self.author, 'rev-parse', 'HEAD')
                self.git(self.author, 'push', '-q', '--force', 'origin', 'main')
                self.git(self.project, 'fetch', '-q', '--force', 'origin')
                self.evidence_file(pull_requests=[{
                    'url': self.pull, 'repository': str(self.worktree), 'head_ref': branch, 'head_sha': tip,
                    'base_ref': 'main', 'state': 'MERGED', 'merge_commit': merged, 'merged_at': moment()}])
                planned = self.succeed('recovery-required', self.checkpoint('prepare'))
                self.assertEqual('pr', planned['repositories'][0]['candidates'][0]['integration_method'])


class DeliveredPhase(ChangedBase):
    """One phase of a specification that has two of them and a link to a file that does not exist yet."""

    phase = 1

    def setUp(self) -> None:
        self.stage = f'phase-{self.phase}'
        super().setUp()
        self.evidence_file()

    def documents(self) -> dict[str, str]:
        return {**super().documents(), SPEC: ('# Delivery\n\n## Requirements\n- Preserve [scope](../later.md).\n\n'
                                              '## Phase 1\nFirst.\n\n## Phase 2\nSecond.\n')}

    def state(self, branch: str, base: str, commit: str) -> str:
        return super().state(branch, base, commit).replace(
            'flow: full\n', f'flow: full\nactive_phase: {self.phase}\nspec_phase_count: 2\n')

    def test_the_first_phase_keeps_the_specification_and_its_links(self) -> None:
        self.succeed('recovery-required', self.checkpoint('prepare'))

    def test_the_last_phase_moves_the_specification_beside_the_archived_first_one(self) -> None:
        self.phase = 2
        self.setUp()
        # Only the base has the archived first phase, which completes the specification.
        self.change({f'.ai/tasks/completed/task-{STEM}-p1/state.md': (
            f'spec_path: {SPEC}\nactive_phase: 1\nspec_phase_count: 2\n## Phases\n- execution: complete\n'
            '- validation: complete\n')})
        self.refused('archive-link-broken', SPEC, 'later.md')
        self.change({'.ai/later.md': 'exists\n'})
        self.succeed('recovery-required', self.checkpoint('prepare'))

    def test_the_files_of_an_untracked_task_count_for_its_specification(self) -> None:
        self.phase = 2
        self.setUp()
        kept = {path.relative_to(self.worktree).as_posix(): path.read_text()
                for path in self.task.rglob('*') if path.is_file()}
        self.change({**{name: None for name in kept}, f'.ai/tasks/completed/task-{STEM}-p1/state.md': (
            f'spec_path: {SPEC}\nactive_phase: 1\nspec_phase_count: 2\n## Phases\n- execution: complete\n'
            '- validation: complete\n')})
        self.go_home(self.delivery)
        self.write(self.worktree, kept)
        self.refused('archive-link-broken', SPEC, 'later.md')


class OwnRecord(ChangedBase):
    """A task and a specification that pass validation and that a later step of Finalization refuses."""

    records = {
        'spelled': ('protected-content-changed', 'spec_path', {'state': (f'spec_path: {SPEC}', f'spec_path: ./{SPEC}')}),
        'indented': ('spec-not-recorded', 'spec', {'state': (f'spec_path: {SPEC}', f' spec_path: {SPEC}')}),
        'count': ('spec-phase-invalid', 'phase count', {'state': ('flow: full', 'flow: full\nspec_phase_count: two')}),
        'marker': ('required-operation-incomplete', 'phase', {'state': ('## Subtask Progress', '# Part\n## Subtask Progress')}),
        'contract': ('state-ambiguous', '## Delivery Contract',
                     {'spec': ('## Requirements', '## Delivery Contract\n\n## Delivery Contract\n\n## Requirements')}),
        'deployment': ('state-ambiguous', 'deployment', {'spec': (
            '## Requirements', '## Delivery Contract\ndeployment: required\ndeployment: none\n\n## Requirements')}),
    }
    changes: dict[str, tuple[str, str]] = {}

    def setUp(self) -> None:
        self.stage = 'record-' + ''.join(name for name, row in self.records.items() if row[2] is self.changes)
        super().setUp()

    def documents(self) -> dict[str, str]:
        documents = super().documents()
        return {**documents, SPEC: documents[SPEC].replace(*self.changes.get('spec', ('', '')))}

    def state(self, branch: str, base: str, commit: str) -> str:
        return super().state(branch, base, commit).replace(*self.changes.get('state', ('', '')))

    def test_a_record_that_a_later_step_refuses_is_refused_at_the_start(self) -> None:
        for name, (check, named, changes) in self.records.items():
            with self.subTest(name):
                self.changes = changes
                self.setUp()
                self.evidence_file()
                self.refused(check, named)


class CompleteRun(HelperFixture):
    """One Finalization from its start to its end, with every planned command sent to the hook."""

    def through_hook(self, command: list[str]) -> None:
        result = subprocess.run(['bash', str(ENTRY)], input=json.dumps(self.event(shlex.join(command), self.worktree)),
                                text=True, capture_output=True, env=self.environment())
        self.assertEqual((0, '', ''), (result.returncode, result.stdout, result.stderr), command)
        self.git(self.worktree, *command[1:])

    def test_finalization_completes_in_the_worktree_beside_old_receipts(self) -> None:
        self.record(self.delivery, version=1, repository=self.project)
        self.foreign('gone')
        local = self.git(self.project, 'rev-parse', 'refs/heads/main')
        prepared = self.prepare()
        for action in prepared['actions']:
            self.through_hook(action['command'])
        recorded = self.succeed('recorded', self.checkpoint('record', prepared))
        rendered = self.succeed('rendered', self.checkpoint('render', recorded))
        self.attest(self.changed())
        accepted = self.succeed('recorded', self.checkpoint('knowledge', rendered))
        # The base moves over the same files and does not reach the started Finalization.
        self.advance({STATE: FILES[STATE].replace('in progress', 'finished')})
        archived = self.succeed('archived', self.checkpoint('archive', accepted))
        finished = self.succeed('complete', self.checkpoint('finish', archived))
        self.assertTrue(finished['complete'])
        self.assertEqual(prepared['actions'], finished['actions'])
        self.assertEqual(HOME, self.git(self.worktree, 'branch', '--show-current'))
        self.assertEqual(self.delivery.integration, self.git(self.worktree, 'rev-parse', 'HEAD'))
        self.assertEqual(local, self.git(self.project, 'rev-parse', 'refs/heads/main'))
        for root in (self.origin, self.project):
            self.assertEqual('', self.git(root, 'for-each-ref', f'refs/heads/{self.delivery.branch}'))
        moved = [f'.ai/tasks/completed/task-{STEM}', f'.ai/specs/completed/{STEM}.md']
        relocation = Relocation(TASK, moved[0], SPEC, moved[1], frozenset({SPEC, *FILES}))
        self.assertEqual(self.rendering(relocation=relocation).files, self.shared_files())


class RenderedKnowledge(HelperFixture):
    """Shared knowledge files after the planned commands, before their rendering."""

    stage = 'executed'
    deltas = CONFLICTING

    def build(self) -> None:
        super().build()
        self.execute(self.prepare())

    def setUp(self) -> None:
        super().setUp()
        self.evidence_file()
        self.prior = self.succeed('ready', self.call('inspect'))

    def replacement(self, **review: object) -> dict:
        """A reviewed change that fits the entry which another run changed on the base."""
        entry = OTHER_ENTRY.replace('in progress', 'waiting')
        change = {key: value for key, value in CONFLICTING[-1].items() if key != 'source_step'} | {'before': entry}
        fields = {'observed_at': moment(), 'provenance': 'independent fixture reviewer', 'subject': '0' * 64,
                  'result': 'pass'}
        deltas = delivery_knowledge.parse_deltas(self.delta_file().read_bytes())
        chosen = delivery_knowledge.parse_replacements([{**change, 'review': fields}], deltas)
        preview = delivery_knowledge.preview({STATE: self.pinned(STATE)}, deltas, chosen)
        return {**change, 'review': {**fields, 'subject': digest(preview.files[STATE]), **review}}

    def test_changes_that_fit_are_written_and_a_conflict_is_named(self) -> None:
        rendered = self.succeed('conflicts', self.checkpoint('render', self.prior))
        expected = self.rendering()
        self.assertEqual(expected.files, self.shared_files())
        conflicts = rendered['knowledge_rendering']['conflicts']
        self.assertEqual([vars(conflict) for conflict in expected.conflicts], conflicts)
        self.assertEqual(['other'], [row['id'] for row in conflicts])
        self.assertEqual({path: digest(content) for path, content in expected.files.items()},
                         {row['path']: row['after_sha256'] for row in rendered['knowledge_rendering']['files']})
        self.assertEqual('', self.git(self.worktree, 'diff', '--cached', '--name-only'))

    def test_a_conflict_stops_every_later_step(self) -> None:
        rendered = self.succeed('conflicts', self.checkpoint('render', self.prior))
        self.attest(self.changed())
        for command in ('knowledge', 'archive', 'finish'):
            with self.subTest(command=command):
                self.assertIn('other', self.blocked(self.checkpoint(command, rendered), 'knowledge-delta-conflict'))
        self.assertTrue(self.task.is_dir())

    def test_a_reviewed_replacement_resolves_a_conflict(self) -> None:
        replacement = self.replacement()
        self.evidence_file(knowledge_delta_replacements=[replacement])
        rendered = self.succeed('rendered', self.checkpoint('render', self.prior))
        self.assertEqual([], rendered['knowledge_rendering']['conflicts'])
        journal = json.loads(Path(rendered['journal_path']).read_bytes())
        self.assertEqual([replacement], journal['knowledge_delta_replacements'])
        self.assertEqual(self.rendering((replacement,)).files, self.shared_files())
        self.attest(self.changed())
        accepted = self.succeed('recorded', self.checkpoint('knowledge', rendered))
        self.assertEqual('attested', accepted['outcomes']['knowledge'])

    def test_a_review_in_the_future_or_by_an_author_is_refused(self) -> None:
        before = self.shared_files()
        for review in ({'observed_at': moment(3600)}, {'provenance': 'Execution-Finalize'},
                       {'provenance': ' execution-finalize '}):
            with self.subTest(review=review):
                self.evidence_file(knowledge_delta_replacements=[self.replacement(**review)])
                self.blocked(self.checkpoint('render', self.prior), 'knowledge-replacement-invalid')
                self.assertEqual(before, self.shared_files())

    def test_a_dry_run_shows_the_file_for_a_review_and_writes_nothing(self) -> None:
        before = self.shared_files()
        pending = self.replacement(result='pending')
        self.evidence_file(knowledge_delta_replacements=[pending])
        shown = self.call('render', '--dry-run')
        texts = {row['path']: row['text'] for row in shown['knowledge_previews']}
        self.assertEqual(pending['review']['subject'], digest(texts[STATE]))
        self.assertEqual((before, self.prior['revision']), (self.shared_files(), shown['revision']))

    def test_a_dry_run_names_the_conflicts_that_the_shown_files_lack(self) -> None:
        unfit = {**self.replacement(result='pending'), 'before': 'text that no version had'}
        self.evidence_file(knowledge_delta_replacements=[unfit])
        shown = self.succeed('ready', self.call('render', '--dry-run'))
        deltas = delivery_knowledge.parse_deltas(self.delta_file().read_bytes())
        expected = delivery_knowledge.preview({row['path']: self.pinned(row['path']) for row in INVENTORY}, deltas,
                                              delivery_knowledge.parse_replacements([unfit], deltas)).conflicts
        self.assertEqual(['other'], [conflict.id for conflict in expected])
        self.assertEqual([vars(conflict) for conflict in expected], shown.get('knowledge_conflicts'))

    def test_a_review_from_before_the_rendering_is_not_accepted(self) -> None:
        replacement = self.replacement()
        self.evidence_file(knowledge_delta_replacements=[replacement])
        rendered = self.succeed('rendered', self.checkpoint('render', self.prior))
        self.attest(self.changed())
        evidence = json.loads(self.evidence.read_text())
        for kind in ('audit', 'knowledge'):
            with self.subTest(kind):
                rows = [{**row, 'observed_at': moment(-3600)} if row['kind'] == kind else row
                        for row in evidence['attestations']]
                self.evidence.write_text(json.dumps({**evidence, 'attestations': rows}))
                self.blocked(self.checkpoint('knowledge', rendered), 'knowledge-unverified')
        self.evidence.write_text(json.dumps(evidence))
        self.succeed('recorded', self.checkpoint('knowledge', rendered))

    def test_the_time_of_the_rendering_is_returned_and_a_review_at_that_time_counts(self) -> None:
        self.evidence_file(knowledge_delta_replacements=[self.replacement()])
        rendered = self.succeed('rendered', self.checkpoint('render', self.prior))
        moment_of_rendering = json.loads(Path(rendered['journal_path']).read_bytes())['knowledge_rendered_at']
        self.assertEqual(moment_of_rendering, rendered.get('knowledge_rendered_at'))
        self.attest(self.changed())
        evidence = json.loads(self.evidence.read_text())
        for row in evidence['attestations']:
            row['observed_at'] = moment_of_rendering
        self.evidence.write_text(json.dumps(evidence))
        self.succeed('recorded', self.checkpoint('knowledge', rendered))

    def test_only_the_rendered_content_of_a_shared_file_is_accepted(self) -> None:
        replacement = self.replacement()
        self.evidence_file(knowledge_delta_replacements=[replacement])
        rendered = self.succeed('rendered', self.checkpoint('render', self.prior))
        for path, content in (
                (PROGRESS, self.pinned(PROGRESS) + b'\n- Appended by hand.\n'),
                (DECISIONS, self.pinned(DECISIONS)),
                (STATE, (self.worktree / STATE).read_bytes() + b'\nextra\n')):
            with self.subTest(path=path):
                correct = (self.worktree / path).read_bytes()
                (self.worktree / path).write_bytes(content)
                self.attest(self.changed())
                self.blocked(self.checkpoint('knowledge', rendered), 'knowledge-change-invalid')
                (self.worktree / path).write_bytes(correct)
        self.attest(self.changed())
        self.succeed('recorded', self.checkpoint('knowledge', rendered))

    def test_knowledge_without_rendering_is_refused(self) -> None:
        self.attest()
        self.blocked(self.checkpoint('knowledge', self.prior), 'knowledge-change-invalid')

    def test_an_interrupted_rendering_is_completed(self) -> None:
        rendered = self.succeed('conflicts', self.checkpoint('render', self.prior))
        expected = self.shared_files()
        (self.worktree / PROGRESS).write_bytes(self.pinned(PROGRESS))
        again = self.succeed('conflicts', self.checkpoint('render', rendered))
        self.assertEqual(expected, self.shared_files())
        self.assertEqual(rendered['knowledge_rendering'], again['knowledge_rendering'])

    def test_a_foreign_edit_is_not_overwritten(self) -> None:
        (self.worktree / PROGRESS).write_text('work of somebody else\n')
        self.assertEqual('blocked', self.checkpoint('render', self.prior)['status'])
        self.assertEqual('work of somebody else\n', (self.worktree / PROGRESS).read_text())

    def test_other_replacements_are_rendered_after_an_interruption_and_need_a_review(self) -> None:
        self.evidence_file(knowledge_delta_replacements=[self.replacement()])
        rendered = self.succeed('rendered', self.checkpoint('render', self.prior))
        reviewed = (self.worktree / STATE).read_bytes()
        self.evidence_file(knowledge_delta_replacements=[])
        self.succeed('conflicts', self.checkpoint('render', rendered))
        # An interruption between the journal and the file leaves the content of the earlier rendering.
        (self.worktree / STATE).write_bytes(reviewed)
        completed = self.succeed('conflicts', self.checkpoint('render', self.call('inspect')))
        self.assertEqual(self.rendering().files, self.shared_files())
        self.evidence_file(knowledge_delta_replacements=[self.replacement()])
        again = self.succeed('rendered', self.checkpoint('render', completed))
        self.attest(self.changed())
        accepted = self.succeed('recorded', self.checkpoint('knowledge', again))
        self.evidence_file(knowledge_delta_replacements=[])
        withdrawn = self.succeed('conflicts', self.checkpoint('render', accepted))
        self.assertEqual('unverified', withdrawn['outcomes']['knowledge'])

    def test_accepted_files_stay_until_the_archive_and_are_not_rendered_after_it(self) -> None:
        self.evidence_file(knowledge_delta_replacements=[self.replacement()])
        rendered = self.succeed('rendered', self.checkpoint('render', self.prior))
        self.attest(self.changed())
        accepted = self.succeed('recorded', self.checkpoint('knowledge', rendered))
        correct = (self.worktree / PROGRESS).read_bytes()
        (self.worktree / PROGRESS).write_bytes(self.pinned(PROGRESS))
        self.blocked(self.checkpoint('archive', accepted), 'knowledge-content-changed')
        self.assertTrue(self.task.is_dir())
        (self.worktree / PROGRESS).write_bytes(correct)
        archived = self.succeed('archived', self.checkpoint('archive', accepted))
        before = self.shared_files()
        self.blocked(self.checkpoint('render', archived), 'knowledge-change-invalid')
        self.assertEqual(before, self.shared_files())


class RenderingStart(HelperFixture):
    """Conditions that hold before shared files are rendered."""

    def test_rendering_waits_for_the_home_branch(self) -> None:
        prepared = self.prepare()
        self.blocked(self.checkpoint('render', prepared), 'required-operation-incomplete')

    def test_rendering_waits_for_the_planned_deletions(self) -> None:
        prepared = self.prepare()
        for action in prepared['actions'][:-1]:
            self.git(self.worktree, *action['command'][1:])
        recorded = self.succeed('recorded', self.checkpoint('record', prepared))
        self.assertEqual(('complete', 'incomplete'),
                         (recorded['outcomes']['checkout'], recorded['outcomes']['cleanup']))
        before = self.shared_files()
        self.blocked(self.checkpoint('render', recorded), 'required-operation-incomplete')
        self.assertEqual(before, self.shared_files())

    def test_a_changed_file_outside_the_inventory_is_named_at_the_start(self) -> None:
        self.evidence_file(knowledge_inventory=[row for row in INVENTORY if row['path'] != DECISIONS])
        self.assertIn(DECISIONS, self.blocked(self.checkpoint('prepare'), 'knowledge-change-invalid'))


if __name__ == '__main__':
    unittest.main()
