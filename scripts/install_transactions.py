"""Shared planning, durable writes, interruption handling and preview projection."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

from install_io import (ABSENT, DIRECTORY, Failure, Files, decode, digest, directory, encode, exact,
                        fault, file_image, normalized, pause, require, sha, validate_image)

CHANGES = {'create', 'replace', 'remove', 'restore'}
COUNTS = 'create replace unchanged remove restore keep retain conflict'.split()
INVALID = (ValueError, TypeError, AttributeError, KeyError, IndexError, RecursionError, OSError)


def load_record(fs, path, code, validate):
    data = fs.private(path, code)
    if data is None:
        return None, None
    try:
        record = decode(data)
        validate(record)
        return record, sha(data)
    except INVALID as exc:
        raise Failure(code, path) from exc


def hook_step(plan):
    def image(side):
        value = plan['settings_sha256_' + side]
        return dict(type='file', sha256=value, mode='0600') if value else ABSENT
    return dict(path=plan['settings_path'], root=str(Path(plan['settings_path']).parent),
                action='hooks-' + plan['operation'], previous=image('before'), next=image('after'),
                previous_image=None, next_image=None, temporary=None, applied=False, hook_plan=plan)


class Transaction:
    def __init__(self, args, fs: Files):
        self.args, self.fs = args, fs
        self.source = args.source
        self.home = Path(os.environ['HOME']).resolve()
        self.config = Path(os.getenv('XDG_CONFIG_HOME') or self.home / '.config').absolute() / 'orchestrail'
        self.state = Path(os.getenv('XDG_STATE_HOME') or self.home / '.local/state').absolute() / 'orchestrail'
        self.profile = args.operation == 'profile'
        self.plan = dict(schema_version=1, operation=args.operation, installation_id=None, source=None,
                         blocking=[], recovery=None, entries=[], delegated=[], bookkeeping=[], leftover=[],
                         summary=dict.fromkeys(COUNTS, 0))
        self.inputs, self.payloads, self.backups = {}, {}, {}
        self.reusable, self.required = {}, {}
        self.infos, self.steps = [], []
        self.journal_hash = None
        self.written = False

    def source_bytes(self, relative):
        path = self.source / relative
        if path.resolve() != path or not path.is_file():
            raise Failure('source-invalid', path)
        data = path.read_bytes()
        self.inputs[str(relative)] = sha(data)
        return data

    def check_source(self, source=None):
        for relative in ([source] if source else self.inputs):
            path = self.source / relative
            if path.resolve() != path or not path.is_file() or sha(path.read_bytes()) != self.inputs[relative]:
                raise Failure('source-changed', path, status=4)

    def info(self, code, path, message=None):
        self.infos.append((str(path), code, message or code))

    def block(self, code, path=None, message=None):
        self.plan['blocking'].append(dict(code=code, path=str(path) if path else None, message=message or code))

    def report(self):
        plan = self.plan
        diagnostics = self.infos.copy()
        for item in plan['blocking']:
            diagnostics.append((item['path'] or '-', item['code'], item['message']))
        for entry in plan['entries']:
            plan['summary'][entry['action']] += 1
            if code := entry['conflict']:
                backup = self.original_path(entry['path']) if not self.profile else 'none'
                diagnostics.append((entry['path'], code, 'original backup ' + backup))
        plan['summary']['conflict'] = sum(bool(e['conflict']) for e in plan['entries']) + len(plan['blocking'])
        plan['entries'].sort(key=lambda row: row['path'])
        plan['blocking'].sort(key=lambda row: (row['path'] or '', row['code']))
        plan['bookkeeping'].sort(key=lambda row: (row['path'], row['action'], row.get('pattern', '')))
        for path, code, message in sorted(set(diagnostics)):
            print(Failure(code, path, message), file=sys.stderr)
        if self.args.dry_run:
            sys.stdout.buffer.write(encode(plan))
        else:
            for entry in plan['entries']:
                if entry['action'] != 'unchanged':
                    print(entry['action'], entry['path'])
            for path in sorted(set(plan['leftover'])):
                print(f'leftover {path} (not removed; review, then remove it manually)')
            print('summary:', *(f'{name}={count}' for name, count in plan['summary'].items()))
            if self.written and not self.profile and not self.args.stage:
                print('note: task starts during deployment are not detected; run sync when no pipeline run is starting')
        return int(bool(plan['summary']['conflict']))

    def book(self, path, action, **extra):
        item = dict(path=str(path), action=action, **extra)
        if item not in self.plan['bookkeeping']:
            self.plan['bookkeeping'].append(item)

    def private_paths(self, path, action='create', *, temporary=True):
        self.fs.owner(path, write=True)
        for parent in path.parents:
            if parent.exists():
                break
            self.book(parent, 'create')
        self.book(path, action)
        if temporary:
            self.book(path.parent, 'temporary', pattern=f'.{path.name}.tmp-[0-9a-f]{{16}}')

    def blob(self, folder, data, mode, *, create=True):
        path = folder / sha(data)
        blob = dict(path=str(path), sha256=sha(data), mode=mode)
        if create:
            try:
                existing = self.fs.private(path, 'backup-corrupt')
                if existing is not None:
                    self.read_blob(blob)
                    self.reusable[path] = blob
            except (Failure, OSError) as exc:
                raise Failure('backup-corrupt', path, status=1) from exc
            if existing is None:
                self.private_paths(path)
                self.backups[path] = data
        return blob

    def read_blob(self, blob):
        path = Path(blob['path'])
        image, data = self.fs.read(path)
        if image != dict(type='file', mode='0600', sha256=blob['sha256']) or path.lstat().st_uid != os.geteuid():
            raise Failure('target-changed', path, f'backup for {self.journal_path} changed', 4)
        return data

    def add(self, path, before, after, action, ownership, *, source=None, harness=None, conflict=None,
            backup=None, data=None, restore=None, record=False):
        kind = 'directory' if 'directory' in (before['type'], after['type']) else 'file'
        if action in CHANGES:
            self.fs.owner(path, write=True)
        if not record:
            self.plan['entries'].append(dict(path=str(path), harness=harness, type=kind, action=action,
                                             source=source, previous=before, next=after, ownership=ownership,
                                             conflict=conflict, backup=backup))
        if action not in CHANGES:
            return
        previous = None
        if before['type'] == 'file' and not self.profile:
            previous = self.blob(self.previous, self.fs.read(path)[1], before['mode'])
            require(previous['sha256'] == before['sha256'])
            if not backup:
                self.plan['entries'][-1]['backup'] = dict(kind='previous', path=previous['path'])
        temporary = None
        if after['type'] in ('file', 'symlink'):
            temporary = dict(path=str(path.with_name(f'.{path.name}.tmp-{uuid.uuid4().hex[:16]}')), expected=after)
            self.book(path.parent, 'temporary', pattern=f'.{path.name}.tmp-[0-9a-f]{{16}}')
        if after['type'] == 'file' and self.profile:
            restore = self.blob(self.previous, data, after['mode'])
        step = dict(path=str(path), root=str(self.project if self.profile else self.home), action=action,
                    previous=before, next=after, previous_image=previous, next_image=restore,
                    temporary=temporary, applied=False)
        self.required[path] = [blob for blob in (previous, restore) if blob]
        if backup:
            self.required[path].append(dict(path=backup['path'], sha256=Path(backup['path']).name))
        self.payloads[path] = (data, source)
        if record:
            self.record = step
        else:
            self.steps.append(step)

    def save_journal(self, changed=None):
        # Stage exports are disposable, never resumed, and have no live claims.
        if self.args.stage:
            return
        if changed is None or self.profile:
            data = encode(self.journal)
            self.journal_bytes = data
        else:
            # Only this one step changed. Keep canonical formatting without
            # serializing every other step again for each durable checkpoint.
            old, new = changed
            def render(value):
                return encode(value).rstrip().replace(b'\n', b'\n    ')
            data = self.journal_bytes.replace(render(old), render(new), 1)
            if data == self.journal_bytes:
                data = encode(self.journal)
            self.journal_bytes = data
        self.fs.save(self.journal_path, data, self.journal_hash)
        self.journal_hash = sha(data)

    def stage_backups(self):
        for blob in self.reusable.values():
            self.read_blob(blob)
        for path, data in self.backups.items():
            self.fs.mkdirs(path.parent)
            self.fs.save(path, data, None)
            self.read_blob(dict(path=str(path), sha256=sha(data)))
        self.backups.clear()

    def hooks(self, plan):
        result = subprocess.run([sys.executable, '-I', self.source / 'scripts/install-hooks.py',
                                 'apply-plan', plan['operation'], self.source],
                                input=encode(plan), capture_output=True)
        status = decode(result.stdout)['status'] if not result.returncode else 'interrupted'
        if status not in ('applied', 'already-applied'):
            raise Failure('io-error' if status == 'interrupted' else 'target-changed',
                          plan['settings_path'], str(self.journal_path), 4)

    def apply_step(self, step, number):
        path = Path(step['path'])
        previous_step = step.copy()
        pause(number)
        if 'hook_plan' in step:
            self.hooks(step['hook_plan'])
        else:
            data, source = self.payloads[path]
            if step['next_image']:
                data = self.read_blob(step['next_image'])
            def verify():
                if source in self.inputs:
                    self.check_source(source)
                for blob in self.required[path]:
                    self.read_blob(blob)
            result = self.fs.change(path, step['previous'], step['next'], data,
                                    Path(step['temporary']['path']).name if step['temporary'] else None,
                                    check=verify)
            if step['next'] == DIRECTORY:
                step['next'] = result
                if not self.profile and str(path) in self.entries:
                    self.entries[str(path)]['installed'] = {key: result[key] for key in ('device', 'inode')}
        self.written = True
        fault(f'before-mark:{number}')
        step['applied'] = True
        self.save_journal((previous_step, step))
        fault(f'after-write:{number}')

    def validate_steps(self, steps):
        seen = set()
        for step in steps:
            keys = 'path root action previous next previous_image next_image temporary applied'
            if 'hook_plan' in step:
                require(not self.profile and step is steps[-1])
                self.validate_hook(step)
                continue
            exact(step, keys)
            path = normalized(step['path'])
            require(path not in seen and type(step['applied']) is bool)
            seen.add(path)
            require(step['root'] == str(self.project if self.profile else self.home))
            require(step['action'] in CHANGES and self.permitted(path, step))
            for side in ('previous', 'next'):
                image = step[side]
                validate_image(image)
                blob = step[side + '_image']
                if blob:
                    exact(blob, 'path sha256 mode')
                    require(image == dict(type='file', sha256=blob['sha256'], mode=blob['mode']))
                    folder = self.previous if side == 'previous' or self.profile else self.original
                    require(blob['path'] == str(folder / blob['sha256']))
                elif image['type'] == 'file':
                    require((side == 'previous' and self.profile) or
                            (side == 'next' and not self.profile and self.journal['operation'] == 'install'))
            tmp = step['temporary']
            if tmp is not None:
                exact(tmp, 'path expected')
                name = normalized(tmp['path'])
                require(name.parent == path.parent and tmp['expected'] == step['next'] and
                        re.fullmatch(r'\.' + re.escape(path.name) + r'\.tmp-[0-9a-f]{16}', name.name))
            else:
                require(step['next']['type'] in ('absent', 'directory'))

    def recover_steps(self, steps, forward, *, project=False, require_next=False):
        actions = self.plan['recovery']['steps']
        changes = []
        for step in steps if forward else reversed(steps):
            if 'hook_plan' in step:
                continue
            path = Path(step['path'])
            target = 'next' if forward else 'previous'
            image, data = self.fs.read(path)
            after = step[target]
            if tmp := step['temporary']:
                name = Path(tmp['path'])
                actual = self.fs.read(name)[0]
                if actual != ABSENT:
                    if actual != tmp['expected']:
                        raise Failure('target-changed', name, str(self.journal_path), 4)
                    actions.append(dict(path=str(name), action='delete-temporary', current=actual, after=ABSENT, conflict=None))
                    changes.append((name, actual, ABSENT, None))
            action = 'none'
            if image != after:
                if require_next or image not in (step['previous'], step['next']):
                    raise Failure('target-changed', path, f"preserved {self.journal_path} and {step['previous_image'] or step['next_image']}", 4)
                if after['type'] == 'file':
                    data = self.read_blob(step[target + '_image'])
                else:
                    data = None
                action = 'remove' if after == ABSENT else 'apply' if forward else 'restore'
                changes.append((path, image, after, data))
            actions.append(dict(path=str(path), action=action, current=image, after=after, conflict=None))
        for path, before, after, data in changes:
            if project:
                self.fs.projection[path] = (after, data)
            else:
                created = self.fs.change(path, before, after, data)
                if after == DIRECTORY:
                    # Recovery may itself be interrupted. Record each newly proven inode.
                    for step in steps:
                        if step['path'] == str(path):
                            step['next'] = created
                            step['applied'] = True
                            self.save_journal()
                            break
        return changes

    def cleanup(self, blobs, *, project=False):
        for name in sorted({blob['path'] for blob in blobs if blob}):
            path = Path(name)
            image, data = self.fs.read(path)
            if image == ABSENT:
                continue
            if sha(data) != path.name or image.get('mode') != '0600':
                raise Failure('target-changed', path, str(self.journal_path), 4)
            self.book(path, 'remove')
            if project:
                self.fs.projection[path] = ABSENT, None
            else:
                self.fs.change(path, image, ABSENT)
        self.book(self.journal_path, 'remove')
        if not project:
            self.fs.save(self.journal_path, None, self.journal_hash)
            self.journal_hash = None
            for folder in ([self.previous] if self.profile else [self.previous, self.original, self.previous.parent]):
                if folder.is_dir() and not any(folder.iterdir()):
                    self.fs.change(folder, self.fs.read(folder)[0], ABSENT)
