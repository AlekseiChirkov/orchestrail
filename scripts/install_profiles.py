"""Project-only profile selection, three-way updates and durable roll-forward."""
import re
from pathlib import Path
import subprocess
import sys

from install_io import (ABSENT, DIRECTORY, NAME, Failure, decode, digest, directory, encode, exact, fault,
                        file_image, normalized, require, sha)
from install_transactions import INVALID, Transaction, load_record

INSTRUCTIONS = ('AGENTS.md', 'CLAUDE.md')
BEGIN = re.compile(rb'^<!-- BEGIN MANAGED PROFILE: ([a-z0-9]+(?:-[a-z0-9]+)*) -->\n', re.M)
END = re.compile(rb'^<!-- END MANAGED PROFILE -->(?:\n|$)', re.M)


def check_files(files, *, record=False):
    require(isinstance(files, list) and files)
    targets = set()
    for item in files:
        exact(item, 'source target sha256 origin' if record else 'source target')
        normalized(item['source'], absolute=False)
        target = normalized(item['target'], absolute=False)
        require(len(target.parts) >= 3 and target.parts[:2] in (('.ai', 'principles'), ('.ai', 'context')))
        require(str(target).casefold() not in targets)
        targets.add(str(target).casefold())
        if record:
            digest(item['sha256'])
            require(item['origin'] in ('managed', 'preexisting-identical'))


def validate_record(record):
    exact(record, 'schema_version name version files fragments')
    require(NAME.fullmatch(record['name']) and (record['version'] is None or isinstance(record['version'], str)))
    check_files(record['files'], record=True)
    exact(record['fragments'], ' '.join(INSTRUCTIONS))
    for value in record['fragments'].values():
        digest(value)


def region(path, data, expected):
    before = list(BEGIN.finditer(data))
    after = list(END.finditer(data))
    if not before and not after and not re.search(rb'^<!-- (?:BEGIN|END) MANAGED PROFILE', data, re.M):
        return data + (b'\n' if data and not data.endswith(b'\n') else b'') + b'\n', None, b''
    if (len(before) != 1 or len(after) != 1 or before[0].end() > after[0].start()
            or before[0][1].decode() != expected):
        raise Failure('fragment-markers-invalid', path, status=1)
    return data[:before[0].start()], data[before[0].end():after[0].start()], data[after[0].end():]


class Profile(Transaction):
    def prepare(self):
        name = self.args.name
        if not NAME.fullmatch(name):
            raise Failure('usage')
        root = Path('profiles') / name
        path = self.source / root / 'profile.json'
        if not path.is_file():
            raise Failure('profile-not-found', path)
        self.files = {}
        self.fragment_source = str(root / 'always-on-fragment.md')
        try:
            manifest = decode(self.source_bytes(root / 'profile.json'))
            exact(manifest, 'schema_version name description files')
            require(manifest['name'] == name and isinstance(manifest['description'], str))
            check_files(manifest['files'])
            for item in manifest['files']:
                data = self.source_bytes(root / item['source'])
                data.decode()
                self.files[item['target']] = (item['source'], data)
            self.source_bytes(self.fragment_source).decode()
        except (*INVALID, Failure) as exc:
            raise Failure('profile-invalid', path) from exc
        result = subprocess.run([sys.executable, '-I', self.source / 'scripts/gen-docs.py',
                                 '--profile', name, '--root', self.source], capture_output=True)
        if result.returncode or not result.stdout.endswith(b'\n') or b'MANAGED PROFILE' in result.stdout:
            raise Failure('profile-fragment-unavailable', path, status=3)
        self.fragment = result.stdout
        if self.args.operation == 'profile-check':
            return
        self.project = self.args.project.resolve()
        self.ai = self.project / '.ai'
        if self.ai.is_symlink() or not self.ai.is_dir():
            raise Failure('project-not-initialized', self.ai, status=3)
        self.anchor = dict(path=str(self.project), **directory(self.project.stat()))
        del self.anchor['type']
        self.previous = self.state / 'profile-transactions' / sha(str(self.project).encode())
        self.journal_path = self.previous / 'journal.json'
        self.path = self.ai / 'profile'
        self.locks = [self.ai]

    def permitted(self, path, step):
        target = path.relative_to(self.project)
        if step is self.journal['record']:
            return path == self.path and step['next']['type'] == 'file'
        return ((str(target) in INSTRUCTIONS and step['next']['type'] == 'file')
                or (target.parts[:2] in (('.ai', 'principles'), ('.ai', 'context'))
                    and (len(target.parts) > 2 or step['next']['type'] == 'directory')))

    def validate_journal(self, journal):
        exact(journal, 'schema_version project phase steps record')
        require(journal['project'] == self.anchor and journal['phase'] in ('preparing', 'applying', 'committing'))
        self.journal = journal
        require(isinstance(journal['steps'], list))
        self.validate_steps(journal['steps'] + [journal['record']])

    def validate_recovery(self, steps):
        # A staged digest proves bytes. The two records prove the destination.
        current, previous = self.fs.read(self.path)
        record = steps[-1]
        if current not in (record['previous'], record['next']):
            raise Failure('target-changed', self.path, str(self.journal_path), 4)
        if current == record['next'] and self.journal['phase'] == 'committing':
            # Cleanup may already have removed a staged image.
            for step in steps[:-1]:
                if self.fs.read(Path(step['path']))[0] != step['next']:
                    raise Failure('target-changed', step['path'], str(self.journal_path), 4)
            return
        old = decode(previous) if previous else None
        if old:
            validate_record(old)
        before = {item['target']:item for item in old['files']} if old else {}
        new = decode(self.read_blob(record['next_image']))
        validate_record(new)
        after = {item['target']:item for item in new['files']}
        for step in steps[:-1]:
            path = Path(step['path'])
            target = str(path.relative_to(self.project))
            if step['next']['type'] == 'directory':
                require(step['previous'] == ABSENT and any(path in (self.project / t).parents for t in after))
            elif step['next'] == ABSENT:
                require(target not in after and before[target]['origin'] == 'managed' and
                        step['previous']['sha256'] == before[target]['sha256'])
            elif target in INSTRUCTIONS:
                data = self.read_blob(step['next_image'])
                try:
                    prefix, body, suffix = region(path, data, new['name'])
                    actual, original = self.fs.read(path)
                    if actual == step['previous']:
                        left, edited, right = (region(path, original, old['name'] if old else new['name'])
                                               if original is not None else (b'', None, b''))
                        require(prefix == left and suffix == right)
                        require(sha(body) == new['fragments'][target] or
                                (old and body == edited and old['fragments'][target] == new['fragments'][target]))
                    require(body is not None)
                except Failure as exc:
                    raise ValueError('invalid staged region') from exc
            else:
                require(step['next']['sha256'] == after[target]['sha256'] and after[target]['origin'] == 'managed')
                self.read_blob(step['next_image'])

    def recover(self, project):
        self.journal, self.journal_hash = load_record(self.fs, self.journal_path, 'journal-invalid', self.validate_journal)
        if not self.journal:
            return
        self.plan['recovery'] = dict(journal=str(self.journal_path), operation='profile', steps=[])
        steps = self.journal['steps'] + [self.journal['record']]
        if self.journal['phase'] != 'preparing':
            try:
                self.validate_recovery(steps)
            except INVALID as exc:
                raise Failure('journal-invalid', self.journal_path) from exc
            self.recover_steps(steps, True, project=project)
        self.cleanup([step['next_image'] for step in steps], project=project)

    def decide(self, path, old, source, data, fragment=False):
        image, current = self.fs.read(path)
        self.fs.owner(path)
        if image['type'] not in ('file', 'absent'):
            raise Failure('type-changed', path, status=1)
        origin = old['origin'] if old else 'managed'
        base = old and old['sha256']
        edited = current
        if fragment and current is not None:
            prefix, edited, suffix = region(path, current, self.prior['name'] if self.prior else self.args.name)
        else:
            prefix = suffix = b''
        cur, new = sha(edited), sha(data)
        conflict = backup = None
        accepted = new
        ownership = 'owned' if old else 'foreign' if current is not None else 'absent'
        if data is None:
            action = 'remove' if cur == base and origin == 'managed' else 'keep'
            if action == 'keep':
                self.info('released', path)
        elif cur is None:
            if old and not fragment and not self.args.adopt:
                action, accepted = 'keep', base
                self.info('kept-deleted', path)
            else:
                action = 'create' if current is None else 'replace'
                origin = 'managed'
        elif cur == new:
            action = 'unchanged'
            if not old and not fragment:
                origin = 'preexisting-identical'
        elif old and new == base:
            action, accepted, data = 'keep', base, edited
        elif old and cur == base and origin == 'managed':
            action = 'replace'
        elif self.args.adopt:
            saved = self.blob(self.state / 'profile-backups', current, image['mode'])
            backup = dict(kind='profile', path=saved['path'])
            self.info('released', path, 'profile backup ' + saved['path'])
            action, origin = 'replace', 'managed'
        else:
            conflict = 'user-modified' if old and cur != base else 'foreign-target'
            action = 'retain'
        if fragment and not conflict:
            data = (prefix + f'<!-- BEGIN MANAGED PROFILE: {self.args.name} -->\n'.encode()
                    + data + b'<!-- END MANAGED PROFILE -->\n' + suffix)
            if self.prior and self.prior['name'] != self.args.name and data != current:
                action = 'replace'
        after = (file_image(data, image.get('mode', '0644')) if action in ('create', 'replace')
                 else ABSENT if action == 'remove' else image)
        self.add(path, image, after, action, ownership, source=source, conflict=conflict, backup=backup, data=data)
        return accepted, origin

    def build(self):
        self.prior, _ = load_record(self.fs, self.path, 'profile-record-invalid', validate_record)
        old = {row['target']: row for row in self.prior['files']} if self.prior else {}
        version = self.source_bytes('VERSION').decode().rstrip() if (self.source / 'VERSION').exists() else None
        record = dict(schema_version=1, name=self.args.name, version=version, files=[], fragments={})
        made = set()
        for target in sorted(set(self.files) | old.keys()):
            source, data = self.files.get(target, (None, None))
            path = self.project / target
            if data is not None:
                for directory_path in reversed(path.parents):
                    if directory_path.is_relative_to(self.ai) and directory_path not in made and self.fs.read(directory_path)[0] == ABSENT:
                        self.add(directory_path, ABSENT, DIRECTORY, 'create', 'absent')
                        made.add(directory_path)
            value, origin = self.decide(path, old.get(target), f'profiles/{self.args.name}/{source}' if source else None, data)
            if source:
                record['files'].append(dict(source=source, target=target, origin=origin, sha256=value))
        for name in INSTRUCTIONS:
            previous = dict(sha256=self.prior['fragments'][name], origin='managed') if self.prior else None
            value, _ = self.decide(self.project / name, previous, self.fragment_source, self.fragment, True)
            record['fragments'][name] = value
        data = encode(record)
        before, current = self.fs.read(self.path)
        self.changed = bool(self.steps) or data != current
        if self.changed:
            action = 'create' if current is None else 'replace'
            self.private_paths(self.path, action)
            self.private_paths(self.journal_path)
            self.add(self.path, before, file_image(data, '0600'), action, 'owned', data=data, record=True)
        self.blocked = any(row['conflict'] for row in self.plan['entries'])

    def apply(self):
        self.check_source()
        self.fs.mkdirs(self.previous)
        self.journal = dict(schema_version=1, project=self.anchor, phase='preparing', steps=self.steps, record=self.record)
        self.save_journal()
        self.stage_backups()
        self.journal['phase'] = 'applying'
        self.save_journal()
        fragments = 0
        for n, step in enumerate(self.steps, 1):
            self.apply_step(step, n)
            if Path(step['path']).name in INSTRUCTIONS:
                fragments += 1
                fault(f'after-fragment:{fragments}')
        self.check_source()
        self.journal['phase'] = 'committing'
        self.save_journal()
        fault('before-profile-record')
        self.apply_step(self.record, len(self.steps) + 1)
        self.cleanup([step['next_image'] for step in self.steps + [self.record]])
