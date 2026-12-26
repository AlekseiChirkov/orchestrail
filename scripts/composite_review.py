"""Optional read-only projections for sequential integration. The root verifies evidence first."""
from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
import re

from composite_run import LIMIT, Reader, SHA, invalid_constant, load_journal, paths, require, sha, unique


def project_records(state: str, key: str, pending: list[str]) -> str:
    """Preview an append without consuming the journal. Reapplying identical rows is safe."""
    blocks = Reader.parse_state(state)
    require(key in blocks, 'unknown block')
    existing = blocks[key].get('commits', '')
    rows = [] if existing in ('', 'none') else re.split(r',\s*(?=' + SHA + r'\b)', existing)
    seen = {}
    for row in rows + pending:
        require(re.fullmatch(SHA + r'(?: [^\r\n]+)?', row), 'invalid commit')
        oid = row.split()[0]
        require(oid not in seen or row == seen[oid], 'conflicting commit')
        seen[oid] = row
    if not pending:
        return state
    lines = state.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.strip() == '## Subtask Progress')
    header = next(i for i in range(start + 1, len(lines))
                  if re.match(r'^(?:\[composite\] )?' + re.escape(key) + r'\s*\|', lines[i]))
    pos = header + 1
    while pos < len(lines) and lines[pos].startswith('  ') and not lines[pos].startswith('  commits:'):
        pos += 1
    if not lines[pos - 1].endswith('\n'):
        lines[pos - 1] += '\n'
    lines[pos:pos + int('commits' in blocks[key])] = ['  commits: ' + ', '.join(seen.values()) + '\n']
    return ''.join(lines)


def preflight(repo: Path, task: Path, journal: Path) -> tuple[str, str, list[str]]:
    reader = Reader(repo, task)
    doc = load_journal(journal, reader.common, reader.task, reader.repo)
    branch = reader.read('symbolic-ref', '--short', 'HEAD')
    stage = None
    for unit in doc['composites']:
        attempts = [c['attempts'][-1] for c in unit['children']]
        if unit['branch'] == branch:
            stage = attempts[-1]['stage'] if attempts else 'branched'
        for attempt in attempts:
            if attempt['branch'] == branch:
                stage = attempt['stage']
    require(stage, 'unknown branch')
    intent = doc['commit_intent']
    if intent and intent['branch'] == branch:
        stage = 'commit-intent: ' + intent['kind']
    dirty = reader.read('status', '--porcelain=v1', '-z', '--no-renames', '--untracked-files=no',
                        '--ignore-submodules=none')
    return branch, stage, sorted(row[3:] for row in dirty.split('\0') if row)


def review_paths(repo: Path, task: Path, base: str, tip: str, targets: list[str],
                 selected: list[str], metadata: list[str]) -> list[str]:
    """Metadata is an exact, independently verified allowlist. Active targets always win."""
    reader = Reader(repo, task)
    sha(base)
    sha(tip)
    require(base in reader.chain(tip), 'invalid review base')
    for group in (targets, selected, metadata):
        paths(group)
    require(all((reader.repo / p).is_relative_to(reader.task) for p in metadata), 'foreign metadata')
    return sorted(set(targets) | ((reader.changes(base, tip) | set(selected)) - set(metadata)))


def resume_boundary(repo: Path, route: str, subject: dict, record: dict, *, cleared: bool) -> str:
    """Compare a previously authenticated boundary summary with independently observed facts."""
    require(route in ('helper', 'manual') and route == record.get('route'), 'checkpoint route')
    require(subject and subject == record.get('subject'), 'stale review subject')
    task = Path(subject['task']).resolve()
    require(task.is_relative_to(repo.resolve()), 'foreign task')
    images = record.get('postimages')
    require(isinstance(images, dict) and images, 'missing postimages')
    paths(list(images))
    for path, digest in images.items():
        file = repo.resolve() / path
        require(file.resolve() == file and file.is_file(), 'invalid postimage')
        require(hashlib.sha256(file.read_bytes()).hexdigest() == digest, 'conflicting postimage')
    status = record.get('status')
    require(status in ('closed', 'stopped', 'completed'), 'incomplete checkpoint')
    if status == 'stopped':
        return 'resume-review' if cleared is True else 'stop'
    return 'integrate' if status == 'closed' else 'reuse-verdict'


def private_deltas(repo: Path, route: str, subject: dict, evidence: Path, digest: str) -> list[str]:
    """Return outstanding paths from the root's pinned independent review, without applying edits."""
    repo = repo.resolve()
    task = Path(subject['task']).resolve()
    require(task.is_relative_to(repo) and task != repo, 'foreign task')
    reader = Reader(repo, task)
    git_dir = Path(reader.read('rev-parse', '--absolute-git-dir')).resolve()
    file = evidence.parent.parent.resolve() / evidence.parent.name / evidence.name
    require(file.resolve() == file and file.parent.parent == git_dir / 'orchestrail-review-recovery',
            'foreign review evidence')
    folder = file.parent.stat()
    require(folder.st_uid == os.getuid() and stat.S_IMODE(folder.st_mode) == 0o700, 'review directory')
    with open(file, 'rb', opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW | os.O_NONBLOCK)) as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                and stat.S_IMODE(info.st_mode) == 0o600, 'review evidence permissions')
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT and hashlib.sha256(data).hexdigest() == digest, 'review evidence digest')
    record = json.loads(data.decode('utf8'), object_pairs_hook=unique, parse_constant=invalid_constant)
    require(isinstance(record, dict) and route in ('helper', 'manual') and record.get('route') == route
            and record.get('subject') == subject and record.get('status') in ('completed', 'stopped'),
            'independent review assignment')
    before, after = record.get('preimages'), record.get('postimages')
    require(isinstance(before, dict) and before and isinstance(after, dict) and before.keys() == after.keys(),
            'review image set')
    paths(list(after))
    pending = []
    for path in sorted(after):
        target = repo / path
        require(target.resolve() == target and target.is_relative_to(task), 'invalid task path')
        require(all(isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value)
                    for value in (before[path], after[path])), 'invalid image digest')
        current = hashlib.sha256(target.read_bytes()).hexdigest()
        require(current in (before[path], after[path]), 'conflicting review delta')
        if current != after[path]:
            pending.append(path)
    return pending
