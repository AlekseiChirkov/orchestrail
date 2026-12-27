"""Read composite recovery evidence. Run python3 scripts/composite_run.py --help."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

SHA = r'(?:[a-f0-9]{40}|[a-f0-9]{64})'
SLUG = r'[a-z0-9]+(?:[./-][a-z0-9]+)*'
DIFF = ('--binary', '--full-index', '--no-renames', '--no-ext-diff', '--no-textconv', '--no-color')
RECORD = 'chore: update task records'
STOPPED = {'failed', 'blocked', 'conflict', 'check-failed'}
INTEGRATED = {'merged', 'checks-passed', 'accepted', 'cleaned', 'check-failed'}
PASS = {'checks-passed', 'accepted', 'cleaned'}
LIMIT = 1 << 20


class JournalError(ValueError):
    def __init__(self, detail: str, code: str = 'journal-invalid'):
        super().__init__(detail)
        self.code = code


def require(condition: object, detail: str) -> None:
    if not condition:
        raise JournalError(detail)


def unique(pairs: list) -> dict:
    result = dict(pairs)
    require(len(pairs) == len(result), 'duplicate key')
    return result


def invalid_constant(value: str) -> None:
    raise JournalError(value)


def document(path: Path) -> dict:
    try:
        require(stat.S_ISREG(path.lstat().st_mode), 'not a regular file')
        with open(path, 'rb', opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW | os.O_NONBLOCK)) as stream:
            require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), 'invalid file')
            data = stream.read(LIMIT + 1)
        require(len(data) <= LIMIT, 'oversize document')
        result = json.loads(data.decode('utf8'), object_pairs_hook=unique, parse_constant=invalid_constant)
        json.dumps(result, ensure_ascii=False, allow_nan=False).encode('utf8')
        return result
    except FileNotFoundError as exc:
        raise JournalError(str(path), 'journal-missing') from exc
    except (OSError, ValueError, RecursionError) as exc:
        raise JournalError(str(exc)) from exc


def fields(obj: dict, keys: str, optional: str = '') -> None:
    needed = set(keys.split())
    require(isinstance(obj, dict) and needed <= obj.keys() <= needed.union(optional.split()),
            'expected fields ' + keys)


def text(value: str) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not any(c in value for c in '\r\n\0')


def matches(value: str, pattern: str) -> bool:
    return text(value) and re.fullmatch(pattern, value) is not None


def sha(value: str) -> None:
    require(matches(value, SHA), 'invalid object name')


def paths(items: list) -> None:
    require(isinstance(items, list) and all(text(p) and not {'', '.', '..'} & set(p.split('/'))
                                           for p in items) and len(set(items)) == len(items), 'invalid paths')


def stamp(value: str) -> None:
    if value is not None:
        require(matches(value, r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'), 'timestamp')
        datetime.datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')


def checkpoint(block: dict, branches: dict) -> None:
    branch = block['branch']
    require(text(branch) and branch not in branches and not any(
        part.endswith('.lock') for part in branch.split('/')), 'invalid or repeated branch')
    branches[branch] = block
    sha(block['base_commit'])
    sha(block['tip'])
    pending = block['pending_commits']
    require(isinstance(pending, list) and all(matches(item, SHA + r' \S.*') for item in pending)
            and len({item.split()[0] for item in pending}) == len(pending), 'pending_commits')


def validate_merge(a: dict) -> None:
    stage, m = a['stage'], a['merge']
    if m is None:
        require(stage not in INTEGRATED | {'merge-intent', 'conflict'}, 'missing merge')
        return
    require(stage in INTEGRATED | {'merge-intent', 'conflict', 'blocked'}, 'unexpected merge')
    fields(m, 'expected_target commit tree conflict_paths checks checked_tip checked_tree failed_command check_failures')
    sha(m['expected_target'])
    paths(m['conflict_paths'])
    require(bool(m['conflict_paths']) == (stage == 'conflict'), 'conflict paths')
    for key in ('commit', 'tree'):
        if stage in INTEGRATED:
            sha(m[key])
        else:
            require(m[key] is None, key)
    result = 'pass' if stage in PASS else 'fail' if stage == 'check-failed' else None
    require(m['checks'] == result, 'check outcome')
    for key in ('checked_tip', 'checked_tree'):
        if result:
            sha(m[key])
        else:
            require(m[key] is None, key)
    count = m['check_failures']
    require(type(count) is int and count >= 0, 'check_failures')
    if result == 'fail':
        require(count and text(m['failed_command']), 'failure evidence')
    else:
        require(m['failed_command'] is None, 'failed_command')


def validate_attempt(a: dict, parent: str, branches: dict) -> None:
    fields(a, 'attempt branch base_commit tip stage test_mode test_command pending_commits untracked_at_dispatch '
           'dispatched_at ended_at merge cleanup blocked_reason stop_detail blocker_recorded', 'repair_episode')
    checkpoint(a, branches)
    require(type(a['attempt']) is int and a['attempt'] == 1, 'attempt number')
    require(matches(a['branch'], re.escape(parent) + '--' + SLUG), 'child branch')
    stage, mode, command = a['stage'], a['test_mode'], a['test_command']
    require(text(stage) and stage in STOPPED | INTEGRATED | {'branched', 'dispatched', 'validated', 'merge-intent'},
            'stage')
    require(mode in ('pending', 'legacy', 'n-a', 'red', 'pinned'), 'test_mode')
    if stage in INTEGRATED | {'validated', 'merge-intent', 'conflict'}:
        require(mode != 'pending' and (mode not in ('red', 'pinned') or text(command)), 'undecided test')
    if command is not None:
        require(mode in ('red', 'pinned') and text(command), 'test_command')
    untracked = a['untracked_at_dispatch']
    paths(untracked)
    require(untracked == sorted(untracked) and not any(p.startswith('.ai/') for p in untracked), 'untracked')
    if stage == 'branched':
        require(not untracked and a['tip'] == a['base_commit'], 'branch intent')
    stamp(a['dispatched_at'])
    stamp(a['ended_at'])
    # Retain the first failure timestamp across a post-merge retry.
    if stage in STOPPED | {'accepted', 'cleaned'}:
        require(a['ended_at'] is not None, 'ended_at')
    elif stage != 'checks-passed':
        require(a['ended_at'] is None, 'ended_at')
    reason = {'failed': ('needs-work', 'tests-failed'), 'blocked': ('blocker', 'uncommitted-work')}
    require(a['blocked_reason'] in reason.get(stage, (None,)), 'blocked_reason')
    require(text(a['stop_detail']) if stage in STOPPED else a['stop_detail'] is None, 'stop_detail')
    require(type(a['blocker_recorded']) is bool and (not a['blocker_recorded'] or stage in STOPPED), 'blocker')
    require(a.get('repair_episode') is None or text(a['repair_episode']), 'repair episode')
    validate_merge(a)
    cleanup = a['cleanup']
    if cleanup is not None or stage == 'cleaned':
        fields(cleanup, 'worktree_removed branch_deleted failure')
        require(stage in ('accepted', 'cleaned') and cleanup['worktree_removed'] is False
                and cleanup['branch_deleted'] is (stage == 'cleaned'), 'cleanup state')
        require(cleanup['failure'] is None or (stage == 'accepted' and text(cleanup['failure'])), 'cleanup failure')


def validate(doc: dict) -> None:
    fields(doc, 'schema_version repository_common_dir task_path branch_model commit_intent composites')
    require(type(doc['schema_version']) is int and doc['schema_version'] == 1
            and doc['branch_model'] == 'per-composite', 'journal version or model')
    for key in ('task_path', 'repository_common_dir'):
        value = doc[key]
        require(text(value) and Path(value).is_absolute() and str(Path(value).resolve()) == value, key)
    ids, branches = set(), {}
    require(isinstance(doc['composites'], list), 'composites')
    for unit in doc['composites']:
        fields(unit, 'id branch base_branch base_commit tip pending_commits children')
        checkpoint(unit, branches)
        require(matches(unit['branch'], r'(feat|fix|refactor|perf|docs|chore)/' + SLUG)
                and text(unit['base_branch']), 'composite branch')
        require(text(unit['id']) and unit['id'] not in ids, 'composite id')
        ids.add(unit['id'])
        require(isinstance(unit['children'], list), 'children')
        for child in unit['children']:
            fields(child, 'id attempts')
            require(text(child['id']) and child['id'] not in ids, 'child id')
            ids.add(child['id'])
            require(isinstance(child['attempts'], list) and len(child['attempts']) == 1, 'attempt count')
            validate_attempt(child['attempts'][0], unit['branch'], branches)
    intent = doc['commit_intent']
    if intent is not None:
        fields(intent, 'kind branch parent subject paths diff_sha256')
        require(intent['kind'] in ('test', 'implementation', 'record') and text(intent['subject'])
                and matches(intent['diff_sha256'], '[a-f0-9]{64}'), 'intent')
        sha(intent['parent'])
        require(text(intent['branch']) and intent['branch'] in branches, 'intent branch')
        paths(intent['paths'])
        require(intent['paths'], 'empty intent')


def journal_locations(common: Path, task: str, worktree: Path | None, kind: str = 'composite') -> list[Path]:
    """Return the shared path of a task's journal, then its path in the scope of one worktree."""
    directory = common / ('orchestrail-' + kind)
    name = hashlib.sha256(task.encode()).hexdigest() + '.json'
    if worktree is None:
        return [directory / name]
    return [directory / name, directory / hashlib.sha256(str(worktree).encode()).hexdigest() / name]


def load_journal(path: Path, common: Path | None = None, task: Path | None = None,
                 worktree: Path | None = None) -> dict:
    doc = document(path)
    validate(doc)
    if common is not None:
        require(str(common) == doc['repository_common_dir']
                and path.absolute() in journal_locations(common, doc['task_path'], worktree)
                and path.resolve() == path.absolute(), 'journal location')
    if task is not None:
        require(str(task.resolve()) == doc['task_path'], 'task binding')
    return doc


class Reader:
    """Inspect one checkout without inheriting Git redirection or refreshing its index."""

    def __init__(self, repo: Path, task: Path):
        self.repo = repo.resolve()
        self.task = task.resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        self.env.update(GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1',
                        GIT_TERMINAL_PROMPT='0', GIT_ALLOW_PROTOCOL='', LC_ALL='C')
        # Porcelain can refresh tracked content even when we only need untracked names.
        # Disable every configured driver, including required and long-running filters.
        self.options = ['-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null',
                        '-c', 'core.untrackedCache=false', '-c', 'submodule.recurse=false',
                        '-c', 'status.submoduleSummary=false', '-c', 'diff.submodule=short',
                        '-c', 'core.pager=cat', '-c', 'core.splitIndex=false']
        keys = self.read('config', '-z', '--name-only', '--get-regexp',
                         r'^filter\..*\.(clean|smudge|process|required)$', missing=True)
        for key in sorted(set(keys.split('\0')) - {''}):
            require('=' not in key and text(key), 'invalid filter name')
            self.options.extend(['-c', key + ('=false' if key.endswith('.required') else '=')])
        self.common = Path(self.read('rev-parse', '--path-format=absolute', '--git-common-dir')).resolve()
        require(self.repo == Path(self.read('rev-parse', '--show-toplevel')).resolve(), 'repository root')
        self.state = {}
        self.confirmed = set()
        self.refs = {}
        self.chains = {}

    def raw(self, *args: str, missing: bool = False, data: bytes = b'') -> bytes:
        try:
            result = subprocess.run(['git', '--no-pager', *self.options, *args], cwd=self.repo, env=self.env,
                                    input=data, capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise JournalError(args[0], 'git-failed') from exc
        if missing and result.returncode == 1:
            return b''
        if result.returncode:
            raise JournalError(args[0], 'git-failed')
        return result.stdout

    def read(self, *args: str, missing: bool = False) -> str:
        return self.raw(*args, missing=missing).decode().rstrip('\n')

    def ref(self, name: str) -> str:
        ref = 'refs/heads/' + name
        if self.read('symbolic-ref', '-q', ref, missing=True):
            raise JournalError('symbolic branch', 'git-failed')
        return self.read('rev-parse', '--verify', '--quiet', ref, missing=True)

    def chain(self, tip: str) -> list[str]:
        if tip not in self.chains:
            self.chains[tip] = self.read('rev-list', '--first-parent', tip).splitlines() if tip else []
        return self.chains[tip]

    def changes(self, old: str, new: str) -> set[str]:
        names = self.read('diff', *DIFF, '--name-only', '-z', old, new, '--')
        return set(names.split('\0')[:-1])

    def metadata(self, old: str, new: str) -> bool:
        chain = self.chain(new)
        if old not in chain:
            return False
        for commit in chain[:chain.index(old)]:
            names = self.changes(commit + '^', commit)
            if not names or not self.task.is_relative_to(self.repo / '.ai') or not all(
                    (self.repo / p).is_relative_to(self.task) for p in names):
                return False
        return True

    def intent(self, block: dict) -> bool:
        intent = self.doc['commit_intent']
        name, old = block['branch'], block['tip']
        new = self.refs[name]
        if not new or not intent or intent['branch'] != name or intent['parent'] != old:
            return False
        info = self.read('cat-file', 'commit', new)
        header, _, body = info.partition('\n\n')
        if re.findall('^parent (.+)$', header, re.M) != [old] or body.partition('\n')[0] != intent['subject']:
            return False
        if intent['kind'] == 'record' and (intent['subject'] != RECORD or not self.metadata(old, new)):
            return False
        return (self.changes(old, new) == set(intent['paths']) and
                hashlib.sha256(self.raw('diff', *DIFF, old, new, '--')).hexdigest() == intent['diff_sha256'])

    @staticmethod
    def parse_state(state: str) -> dict:
        blocks = {}
        progress = state.partition('## Subtask Progress')[2].split('\n## ')[0]
        current = None
        for line in progress.splitlines():
            match = re.match(r'^(?:\[composite\] )?([^\s|]+)\s*\|', line)
            if match:
                key = match[1]
                require(key not in blocks, 'duplicate state block')
                current = blocks[key] = {}
            field = re.match(r'^  (branch|blocker|merge_commit|merge_base|base_commit|base_branch|commits):\s*(.*)', line)
            if field and current is not None:
                require(field[1] not in current, 'duplicate state field')
                current[field[1]] = field[2].strip()

        return blocks

    def confirm_conflict(self, key: str, child: str) -> None:
        unit = next(u for u in self.doc['composites'] if u['id'] == key)
        parent = self.refs[unit['branch']]
        require(parent and (parent == unit['tip'] or unit['branch'] in self.confirmed),
                'unconfirmed composite movement')
        try:
            self.raw('merge-base', '--is-ancestor', parent, child)
        except JournalError as exc:
            raise JournalError('missing conflict merge') from exc
        pathname = (self.task / 'state.md').relative_to(self.repo).as_posix()
        # An untracked consumer state has no blob. Never substitute the child's
        # checkout for tracked state on the branch that owns the blocker.
        for tip in {unit['tip'], parent}:
            spec = f'{tip}:{pathname}'
            info = self.raw('cat-file', '--batch-check', data=(spec + '\n').encode()).strip()
            if info.endswith(b' missing'):
                continue
            state = self.parse_state(self.read('cat-file', 'blob', f'{parent}:{pathname}'))
            require(state.get(key, {}).get('blocker') == 'none', 'composite blocker not cleared')
            break

    def owner(self, path: Path, entries: dict) -> None:
        try:
            proof = document(path)
        except JournalError as exc:
            raise JournalError('owner recovery file') from exc
        fields(proof, 'task_path records')
        require(proof['task_path'] == str(self.task) and isinstance(proof['records'], list), 'owner task')
        seen = set()
        conflicts = []
        for row in proof['records']:
            fields(row, 'branch prior_tip approved_tip paths kind')
            name, old, new = row['branch'], row['prior_tip'], row['approved_tip']
            require(text(name) and name in entries and name not in seen, 'owner branch')
            seen.add(name)
            sha(old)
            sha(new)
            paths(row['paths'])
            block, key, failure = entries[name]
            require(old != new and new == self.refs[name] and block['tip'] in (old, new)
                    and old in self.chain(new) and self.changes(old, new) == set(row['paths']), 'owner movement')
            if row['kind'] == 'record':
                require(self.metadata(old, new), 'owner metadata')
            else:
                allowed = {'check-failed'} if 'children' in block else {'failed', 'blocked', 'conflict'}
                require(row['kind'] == 'repair' and failure and failure['stage'] in allowed
                        and failure['blocker_recorded'] and self.state.get(key, {}).get('blocker') == 'none',
                        'unconfirmed repair')
                if failure['stage'] == 'conflict':
                    conflicts.append((key, new))
            if block['tip'] != new:
                self.confirmed.add(name)
        for key, child in conflicts:
            self.confirm_conflict(key, child)

    def movement(self, block: dict, action: str) -> str:
        name = block['branch']
        intent = self.doc['commit_intent']
        if intent and intent['branch'] == name and intent['parent'] != block['tip']:
            return 'stop-mismatch'
        if self.refs[name] == block['tip']:
            return 'none'
        return action if name in self.confirmed or self.intent(block) else 'stop-mismatch'

    def merged(self, commit: str, m: dict, tip: str) -> bool:
        return bool(commit and self.read('rev-list', '--parents', '-1', commit).split()
                    == [commit, m['expected_target'], tip])

    def verified(self, a: dict, target: str) -> bool:
        m = a['merge']
        commit = m['commit']
        if commit not in self.chain(target) or not self.merged(commit, m, a['tip']):
            return False
        if self.read('rev-parse', commit + '^{tree}') != m['tree']:
            return False
        if m['checks']:
            checked = m['checked_tip']
            if checked not in self.chain(target) or commit not in self.chain(checked):
                return False
            if self.read('rev-parse', checked + '^{tree}') != m['checked_tree']:
                return False
            if a['stage'] == 'checks-passed' and target != checked and not self.metadata(checked, target):
                return False
        return True

    def attempt(self, unit: dict, child: dict, movement: str) -> tuple[str, str]:
        a = child['attempts'][0]
        stage, m, name = a['stage'], a['merge'], a['branch']
        parent = unit['branch']
        current, target = self.refs[name], self.refs[parent]
        if stage in ('merge-intent', 'merged') and self.read('rev-parse', '-q', '--verify', 'MERGE_HEAD', missing=True):
            return 'stop-merge-in-progress', parent
        if not target or movement == 'stop-mismatch':
            return 'stop-mismatch', parent
        saved = self.state.get(child['id'], {})
        if any(saved[k] != v for k, v in [('branch', name), ('base_branch', parent),
                                         ('base_commit', a['base_commit'])] if k in saved):
            return 'stop-mismatch', name
        if stage == 'branched' and not current and target == a['base_commit'] == unit['tip']:
            return 'redo-branch', ''
        if stage == 'dispatched':
            status = self.read('status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=all')
            new = sorted(p[3:] for p in status.split('\0') if p.startswith('?? ') and
                         not p.startswith('?? .ai/') and p[3:] not in a['untracked_at_dispatch'])
            if new:
                return 'inspect-worker', ', '.join(new)
        if stage in INTEGRATED:
            if not self.verified(a, target):
                return 'stop-mismatch', parent
            if (current and (stage == 'cleaned' or current != a['tip'])) or (
                    not current and stage not in ('accepted', 'cleaned')):
                return 'stop-mismatch', name
        elif current != a['tip']:
            if stage != 'merge-intent' and current and self.movement(a, 'record-tip') == 'record-tip':
                return 'record-tip', current
            return 'stop-mismatch', name
        elif self.movement(a, 'record-tip') == 'stop-mismatch':
            return 'stop-mismatch', name
        if stage == 'merge-intent':
            if unit['tip'] == m['expected_target']:
                if target == m['expected_target']:
                    return 'redo-merge-precheck', ''
                if self.merged(target, m, current):
                    return 'record-merged', target
            return 'stop-mismatch', parent
        if stage == 'merged':
            if target == m['commit'] == unit['tip']:
                return 'run-post-merge-checks', ''
            return 'stop-mismatch', parent
        if movement != 'none':
            return movement, target if movement == 'record-composite-tip' else parent
        if stage in STOPPED and not a['blocker_recorded']:
            return 'record-failure', a['stop_detail']
        if stage in PASS:
            state = saved
            for key, value in [('merge_commit', m['commit']), ('merge_base', m['expected_target'])]:
                if stage == 'checks-passed' and state.get(key) == 'none':
                    continue
                if key in state and state[key] != value:
                    return 'stop-mismatch', key
            if stage == 'checks-passed':
                return 'record-accepted', ''
        if stage == 'accepted' and not (a['cleanup'] or {}).get('failure'):
            return ('cleanup-pending' if current else 'record-cleaned'), ''
        return 'none', ''

    def reconcile(self, path: Path, recovery: Path | None) -> dict:
        result = {'composites': [], 'attempts': []}
        try:
            self.doc = load_journal(path, self.common, self.task, self.repo)
        except JournalError as exc:
            if exc.code != 'journal-missing':
                raise
            require(not recovery, 'owner evidence without journal')
            return result
        self.state = self.parse_state((self.task / 'state.md').read_text(encoding='utf8'))
        entries = {}
        for unit in self.doc['composites']:
            last = unit['children'][-1]['attempts'][0] if unit['children'] else None
            entries[unit['branch']] = (unit, unit['id'], last)
            for child in unit['children']:
                a = child['attempts'][0]
                key = unit['id'] if a['stage'] == 'conflict' else child['id']
                entries[a['branch']] = (a, key, a)
        self.refs = {name: self.ref(name) for name in entries}
        if recovery:
            self.owner(recovery, entries)
        for unit in self.doc['composites']:
            key, name = unit['id'], unit['branch']
            movement = self.movement(unit, 'record-composite-tip')
            action = movement
            saved = self.state.get(key, {})
            mismatch = any(saved[k] != unit[k] for k in ('branch', 'base_branch', 'base_commit') if k in saved)
            if not self.refs[name] and not unit['children'] and unit['tip'] == unit['base_commit'] and not (
                    self.state.get(key, {}).get('branch')):
                action = 'redo-composite-branch'
            # A just-created merge explains the composite move for earlier siblings too.
            children = unit['children']
            if children and movement == 'stop-mismatch':
                last = children[-1]['attempts'][0]
                if (last['stage'] == 'merge-intent' and last['merge']['expected_target'] == unit['tip']
                        and self.refs[last['branch']] == last['tip']
                        and self.merged(self.refs[name], last['merge'], last['tip'])):
                    movement = action = 'none'
            if mismatch:
                action = 'stop-mismatch'
            for child in children:
                step, detail = self.attempt(unit, child, movement)
                if mismatch:
                    step, detail = 'stop-mismatch', name
                elif step in ('record-merged', 'stop-merge-in-progress', 'record-tip'):
                    action = 'none'
                result['attempts'].append(dict(composite=key, child=child['id'], attempt=1,
                                               stage=child['attempts'][0]['stage'], action=step, detail=detail))
            result['composites'].append(dict(composite=key, action=action,
                                             detail=name if action == 'stop-mismatch' else ''))
        return result


def specification_worktree(common: Path, checkout: Path) -> bool:
    """Whether a workspace record names this checkout as the ready worktree of a specification."""
    # The hook loads this file alone, so only this command imports the session modules.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from delivery_workspace import WORKSPACE_DIRECTORY, Blocked, read_workspace, same_path
    for path in sorted((common / WORKSPACE_DIRECTORY).glob('*.json')):
        try:
            record = read_workspace(path)
        except Blocked:
            continue  # a damaged record of another specification must not stop this one
        if record and record['state'] == 'ready' and same_path(record['path'], checkout):
            return True
    return False


def journal_path(kind: str, reader: Reader) -> Path:
    """Name the journal of a task: the existing one, or the place for a new one."""
    require(reader.task.is_dir(), 'task directory')  # a mistyped path would hide an existing journal
    shared, scoped = journal_locations(reader.common, str(reader.task), reader.repo, kind)
    found = [path for path in (shared, scoped) if os.path.lexists(path)]
    if len(found) > 1:
        raise JournalError(f'{shared} and {scoped}', 'journal-ambiguous')
    if found:
        return found[0]
    return scoped if specification_worktree(reader.common, reader.repo) else shared


def commands(doc: dict, plan: Path, composite: str, child: str) -> dict:
    unit = next((u for u in doc['composites'] if u['id'] == composite), None)
    if not unit:
        raise JournalError(composite, 'unknown-composite')
    children = {c['id']: c['attempts'][0] for c in unit['children']}
    if child not in children:
        raise JournalError(child, 'unknown-child')
    try:
        table = plan.read_text(encoding='utf8').partition('## Subtasks\n')[2].split('\n## ')[0]
        rows = [line.split('|')[1].strip() for line in table.splitlines() if line.startswith('|')]
    except (OSError, UnicodeError) as exc:
        raise JournalError(str(plan), 'plan-invalid') from exc
    if not rows or rows[0] != 'ID' or not all(rows.count(key) == 1 for key in [composite, *children]):
        raise JournalError('missing or repeated row', 'plan-invalid')
    return {'commands': [dict(child=key, command=children[key]['test_command']) for key in rows
                         if key in children and children[key]['test_command'] and
                         (key == child or children[key]['stage'] in ('accepted', 'cleaned'))]}


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise JournalError(message, 'usage')


def main() -> int:
    try:
        if sys.version_info < (3, 11):
            raise JournalError('python 3.11 or newer required', 'usage')
        parser = Parser(allow_abbrev=False)
        parser.add_argument('--version', action='version', version='{"version": "1"}')
        sub = parser.add_subparsers(required=True, dest='command')
        for name, options in [('validate', []), ('reconcile', ['repo', 'task', 'owner-recovery']),
                              ('post-merge-commands', ['plan', 'composite', 'child'])]:
            command = sub.add_parser(name, allow_abbrev=False)
            for option in ['journal', *options]:
                command.add_argument('--' + option, required=option != 'owner-recovery',
                                     type=str if option in ('composite', 'child') else Path)
        command = sub.add_parser('journal-path', allow_abbrev=False)
        command.add_argument('--kind', required=True, choices=('restack', 'composite'))
        command.add_argument('--repo', required=True, type=Path)
        command.add_argument('--task', required=True, type=Path)
        args = parser.parse_args()
        if args.command == 'journal-path':
            result = dict(path=str(journal_path(args.kind, Reader(args.repo, args.task))))
        elif args.command == 'reconcile':
            result = Reader(args.repo, args.task).reconcile(args.journal, args.owner_recovery)
        else:
            doc = load_journal(args.journal)
            if args.command == 'validate':
                result = dict(valid=True, attempts=sum(len(u['children']) for u in doc['composites']))
            else:
                result = commands(doc, args.plan, args.composite, args.child)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, RuntimeError, TypeError) as exc:
        code = getattr(exc, 'code', 'journal-invalid')
        print(f"composite-run: {code}: {' '.join(str(exc).splitlines())}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
