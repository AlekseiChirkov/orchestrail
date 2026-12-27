#!/usr/bin/env python3
"""Plan and apply ownership-aware harness installation and project profiles."""
import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from install_io import (ABSENT, DIRECTORY, NAME, Failure, Files, decode, digest, encode, exact, fault,
                        file_image, normalized, require, sha, validate_image)
from install_transactions import CHANGES, COUNTS, INVALID, Transaction, hook_step, load_record
from install_profiles import Profile


def load_engine(source):
    spec = importlib.util.spec_from_file_location('deployment', source / 'scripts/deploy-skills.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def validate_vocabulary(action, ownership):
    if action not in COUNTS[:-1] or ownership not in (
            'absent', 'owned', 'owned-missing', 'modified', 'foreign', 'foreign-identical',
            'orphaned', 'legacy', 'retired'):
        raise Failure('internal-error', status=3)


def entry(path, harness, source, installed, original, *, directory=False, created=False):
    return dict(path=str(path), harness=harness, source=source, installed=installed, original=original,
                type='directory' if directory else 'file', created=created, retained=None, adopted_backups=[])


def matches(image, installed):
    return (image['type'] == 'file' and installed.get('sha256') == image['sha256']
            and installed.get('mode') in (None, image['mode']))


class Installer(Transaction):
    def prepare(self):
        self.uninstall = self.args.operation == 'uninstall'
        self.engine = self.args.engine
        self.path = self.config / 'install-manifest.json'
        self.journal_path = self.config / 'install-journal.json'
        self.locks = [self.config / 'install.lock', self.config / 'deploy.lock']
        self.settings = self.home / '.claude/settings.json'
        self.receipt = self.config / 'hooks-installed.json'
        self.projected_hooks = None
        self.post_dirs, self.legacy, self.hook_steps = [], [], []
        self.entries, self.claims, self.roots = {}, {}, {}
        self.retired = []
        self.originals = set()
        self.changed = self.blocked = False
        for adapter in self.engine._load_adapters(self.source, Path(os.environ['HOME'])):
            for parent in (adapter.always_on_resolved.parent, adapter.skills_dir):
                if parent.resolve() != parent:
                    raise Failure('symlink-in-path', parent, status=1)
        self.deployment = self.engine.deployment_set(self.source, self.args.force,
                                                     uninstall=self.uninstall, stage=bool(self.args.stage))
        self.adapters = {a.name: a for a in self.engine._load_adapters(self.source, Path(os.environ['HOME']))}
        self.harnesses = {a['name']: a for a in self.deployment['harnesses']}
        for name, adapter in self.adapters.items():
            if adapter.skills_dir.is_symlink() or adapter.skills_dir.absolute() != adapter.skills_dir_resolved:
                raise Failure('symlink-in-path', adapter.skills_dir, status=1)
            self.check_roots(self.pair(name))
        if not self.uninstall:
            retired = decode(self.source_bytes('scripts/install-retired.json'))
            exact(retired, 'schema_version targets')
            for item in retired['targets']:
                exact(item, 'name file sha256')
                require(NAME.fullmatch(item['name']) and item['file'] == 'SKILL.md' and item['sha256'])
                for value in item['sha256']:
                    digest(value)
            self.retired = retired['targets']
        self.legacy_dir = self.config / 'deploy'
        for path in (self.legacy_dir, self.state):
            if path.resolve() != path or (path.exists() and not path.is_dir()):
                raise Failure('deploy-config-invalid', path)
        if os.path.lexists(self.legacy_dir / 'journal.json'):
            raise Failure('legacy-journal-present', self.legacy_dir / 'journal.json')
        for lock in self.locks:
            self.fs.private(lock, 'manifest-invalid')

    def pair(self, name):
        adapter = self.adapters[name]
        return dict(skills_dir=str(adapter.skills_dir_resolved), always_on_path=str(adapter.always_on_resolved))

    def check_roots(self, pair):
        exact(pair, 'skills_dir always_on_path')
        reserved = [self.source, self.config, self.state, self.home / '.codeium', self.home / '.windsurf',
                    self.home / '.devin', self.settings]
        if value := os.getenv('ORCHESTRAIL_LOG_ROOT'):
            reserved.append(Path(value).resolve())
        for value in pair.values():
            path = normalized(value)
            require(path != self.home and path.is_relative_to(self.home))
            require(not any(self.engine._overlap(path, other) for other in reserved))
        require(not self.engine._overlap(*map(Path, pair.values())))

    def validate_roots(self, roots):
        require(isinstance(roots, dict))
        for name, pairs in roots.items():
            require(NAME.fullmatch(name) and isinstance(pairs, list) and pairs)
            for pair in pairs:
                self.check_roots(pair)

    def allowed(self, path, pairs, directory):
        for pair in pairs:
            root, always = Path(pair['skills_dir']), Path(pair['always_on_path'])
            if directory:
                if (path == root or path in root.parents or path in always.parents
                        or (path.parent == root and self.engine._valid_skill_name(path.name))):
                    return path != self.home and path.is_relative_to(self.home)
            elif (path == always or (path.parent.parent == root and path.name == 'SKILL.md'
                                     and self.engine._valid_skill_name(path.parent.name))):
                return True
        return False

    def validate_manifest(self, manifest):
        exact(manifest, 'schema_version installation_id revision source harnesses roots entries delegated')
        require(re.fullmatch('[0-9a-f]{32}', manifest['installation_id']))
        require(type(manifest['revision']) is int and manifest['revision'] > 0)
        self.validate_roots(manifest['roots'])
        require(isinstance(manifest['entries'], list) and isinstance(manifest['delegated'], list))
        require(sorted(manifest['roots']) == manifest['harnesses'])
        source = manifest['source']
        exact(source, 'root version commit sha256')
        normalized(source['root'])
        digest(source['sha256'])
        require(source['version'] is None or isinstance(source['version'], str))
        require(source['commit'] is None or re.fullmatch('[0-9a-f]{40}', source['commit']))
        folder = self.state / 'install-backups' / manifest['installation_id'] / 'original'
        previous = ''
        for row in manifest['entries']:
            exact(row, 'path harness type source installed created original retained adopted_backups')
            path = normalized(row['path'])
            require(str(path) > previous and type(row['created']) is bool)
            previous = str(path)
            directory = row['type'] == 'directory'
            require(self.allowed(path, manifest['roots'][row['harness']], directory))
            if row['source'] is not None:
                normalized(row['source'], absolute=False)
            require(row['retained'] in (None, 'user-modified', 'type-changed', 'backup-corrupt', 'directory-kept'))
            installed, original = row['installed'], row['original']
            if directory:
                require(row['source'] is None and original == dict(state='absent' if row['created'] else 'preexisting-identical'))
                if row['created']:
                    exact(installed, 'device inode')
                    require(all(type(n) is int for n in installed.values()))
                else:
                    require(installed == {})
            else:
                require(row['type'] == 'file' and not row['created'])
                if installed.get('removed') is True:
                    require(installed == {'removed': True} and original['state'] == 'backup')
                else:
                    exact(installed, 'sha256 mode')
                    digest(installed['sha256'])
                    require(installed['mode'] == '0644' or
                            (installed['mode'] is None and original['state'] == 'migrated'))
                if original['state'] == 'backup':
                    if original['type'] == 'file':
                        exact(original, 'state type sha256 mode backup')
                        require(original['backup'] == str(folder / original['sha256']))
                    else:
                        exact(original, 'state type target')
                        require(original['type'] == 'symlink')
                    validate_image({k:v for k,v in original.items() if k not in ('state','backup')})
                else:
                    exact(original, 'state')
                    require(original['state'] in ('absent', 'migrated', 'preexisting-identical'))
            require(isinstance(row['adopted_backups'], list))
            for saved in row['adopted_backups']:
                exact(saved, 'sha256 backup')
                digest(saved['sha256'])
                require(saved['backup'] == str(self.state / 'adopted-backups' / saved['sha256']))
        for claim in manifest['delegated']:
            exact(claim, 'kind harness result')
            require(claim['kind'] == 'hooks' and claim['harness'] in manifest['roots'])
            result = claim['result']
            if result.get('status') == 'unavailable':
                exact(result, 'status reason')
            else:
                require(result == {'status':'installed'})

    def configure(self, identity):
        self.identity = identity
        self.plan['installation_id'] = identity
        folder = self.state / 'install-backups' / (identity or '0' * 32)
        self.original, self.previous = folder / 'original', folder / 'previous'

    def hook_plan(self, name, operation):
        launcher = self.source / 'scripts/install-hooks.sh'
        plan = self.projected_hooks
        if plan is None and launcher.exists():
            command = ['bash', launcher, 'plan', operation]
            if operation == 'install':
                command += ['--from', self.source]
            result = subprocess.run(command, capture_output=True, env=dict(os.environ, ORCHESTRAIL_HOME=str(self.source)))
            if not result.returncode:
                try:
                    plan = decode(result.stdout)
                except ValueError:
                    pass
        if not isinstance(plan, dict) or plan.get('status') != 'planned':
            plan = dict(status='planned', operation=operation, token=None,
                        result=dict(status='unavailable', reason='installer-failed' if launcher.exists() else 'installer-unavailable'))
            for key, path in (('settings', self.settings), ('receipt', self.receipt)):
                plan[key + '_path'] = str(path)
                plan[key + '_sha256_before'] = plan[key + '_sha256_after'] = sha(self.fs.read(path)[1])
        require(plan['settings_path'] == str(self.settings) and plan['receipt_path'] == str(self.receipt))
        return plan

    def delegate(self, name):
        if self.args.stage:
            return dict(status='unavailable', reason='installer-unavailable')
        plan = self.hook_plan(name, self.args.operation)
        result = plan['result']
        self.plan['delegated'].append(dict(kind='hooks', harness=name, predicted_result=result,
                                           lock_path=str(self.config / 'hooks-installed.lock'),
                                           **{k:v for k,v in plan.items() if k not in ('status', 'result')}))
        if plan['token']:
            self.hook_steps.append(hook_step(plan))
        if result['status'] == 'unavailable':
            if self.uninstall and self.claims[name]['result']['status'] == 'installed':
                self.block('hooks-unavailable', self.receipt)
                return result
            self.info('hooks-unavailable', self.settings, result['reason'])
        if self.uninstall:
            self.claims.pop(name, None)
        elif result['status'] == 'installed' or name not in self.claims:
            self.claims[name] = dict(kind='hooks', harness=name, result=result)
        return result

    def migrate(self):
        if not self.legacy_dir.exists():
            return
        for path in sorted(self.legacy_dir.iterdir()):
            if path in self.fs.projection and self.fs.projection[path][0] == ABSENT:
                continue
            try:
                require(not self.old and path.suffix == '.json' and path.stem in self.adapters)
                name = path.stem
                adapter = self.adapters[name]
                manifest = self.engine._read_manifest(path, adapter)
                require(decode(manifest.contents)['skills_dir'] == str(adapter.skills_dir))
                self.legacy.append(dict(path=str(path), sha256=sha(manifest.contents)))
                self.book(path, 'remove')
                self.roots[name] = [self.pair(name)]
                sources = {s['name']:s['source'] for s in self.harnesses[name]['skills']}
                for target, value in manifest.objects.items():
                    source = sources.get(target.parent.name)
                    if target == adapter.always_on_path:
                        target = adapter.always_on_resolved
                        source = f'harness/{name}/always-on.md'
                    self.entries[str(target)] = entry(target, name, source, dict(sha256=value, mode=None), dict(state='migrated'))
                if self.harnesses[name]['has_hooks'] and self.receipt.exists():
                    plan = self.hook_plan(name, 'uninstall')
                    if plan['result']['status'] == 'unavailable':
                        self.info('hooks-unavailable', self.receipt)
                    elif plan['token']:
                        self.claims[name] = dict(kind='hooks', harness=name, result=dict(status='installed'))
            except (*INVALID, self.engine._DeploymentError) as exc:
                raise Failure('deploy-manifest-invalid', path) from exc

    def original_path(self, key):
        return self.entries.get(key, {}).get('original', {}).get('backup', 'none')

    def backup(self, image, data, kind):
        if image['type'] == 'symlink':
            return dict(state='backup', **image), None
        folder = self.original if kind == 'original' else self.state / 'adopted-backups'
        blob = self.blob(folder, data, image['mode'])
        saved = dict(state='backup', backup=blob['path'], **image)
        return saved, dict(kind=kind, path=blob['path'])

    def install_file(self, name, path, source, data):
        image, current = self.fs.read(path)
        self.fs.owner(path)
        after = file_image(data)
        prior = self.entries.get(str(path))
        original = prior['original'] if prior else dict(state='absent')
        adopted = prior['adopted_backups'] if prior else []
        conflict = backup = None
        if image == ABSENT:
            action, ownership = 'create', 'owned-missing' if prior else 'absent'
        elif image['type'] != 'file':
            action, ownership = 'retain', 'modified' if prior else 'foreign'
            conflict = 'symlink-target' if not prior and image['type'] == 'symlink' else 'type-changed'
        elif prior and not matches(image, prior['installed']):
            action, ownership, conflict = 'retain', 'modified', 'user-modified'
        elif image == after:
            action, ownership = 'unchanged', 'owned' if prior else 'foreign-identical'
            if not prior:
                original = dict(state='preexisting-identical')
        elif not prior or original['state'] == 'preexisting-identical':
            action, ownership, conflict = 'retain', 'foreign', 'foreign-target'
        else:
            action, ownership = 'replace', 'owned'
        if original.get('backup') and action != 'unchanged':
            try:
                self.read_blob(dict(path=original['backup'], sha256=original['sha256']))
            except (Failure, OSError):
                action, conflict = 'retain', 'backup-corrupt'
        if self.args.adopt and conflict in ('foreign-target', 'user-modified', 'symlink-target'):
            if conflict == 'user-modified':
                saved, backup = self.backup(image, current, 'adopted')
                adopted = adopted + [dict(sha256=saved['sha256'], backup=saved['backup'])]
                self.info('released', path, 'edit backup ' + saved['backup'])
            else:
                original, backup = self.backup(image, current, 'original')
            action, conflict = 'replace', None
        if not conflict:
            row = entry(path, name, source, dict(sha256=sha(data), mode='0644'), original)
            row['adopted_backups'] = adopted
            self.entries[str(path)] = row
        self.add(path, image, image if conflict else after, action, ownership, harness=name, source=source,
                 conflict=conflict, backup=backup, data=data)

    def install_dir(self, name, path, *, restore=False):
        image = self.fs.read(path)[0]
        if image['type'] not in ('absent', 'directory'):
            raise Failure('symlink-in-path' if image['type'] == 'symlink' else 'type-changed', path, status=1)
        self.fs.owner(path)
        prior = self.entries.get(str(path))
        missing = image == ABSENT
        created = missing or bool(prior and prior['created'] and image == dict(type='directory', **prior['installed']))
        installed = {k:image[k] for k in ('device','inode')} if created and not missing else {}
        if not restore:
            self.entries[str(path)] = entry(path, name, None, installed,
                                            dict(state='absent' if created else 'preexisting-identical'),
                                            directory=True, created=created)
        self.add(path, image, DIRECTORY if missing else image, 'create' if missing else 'unchanged',
                 'absent' if missing else 'owned' if created else 'foreign', harness=name)

    def retire(self, name, root):
        for item in self.retired:
            path = root / item['name'] / item['file']
            if str(path) in self.entries:
                continue
            image, data = self.fs.read(path)
            if image == ABSENT:
                continue
            valid = image.get('sha256') in item['sha256']
            if valid and self.args.adopt:
                original, backup = self.backup(image, data, 'original')
                self.entries[str(path)] = entry(path, name, None, dict(removed=True), original)
                self.add(path, image, ABSENT, 'remove', 'legacy', harness=name, backup=backup)
            else:
                self.info('legacy-target' if valid else 'legacy-target-modified', path)
                self.add(path, image, image, 'keep', 'legacy', harness=name)

    def remove_file(self, row):
        path = Path(row['path'])
        name = row['harness']
        original = row['original']
        image = self.fs.read(path)[0]
        self.fs.owner(path)
        after = image
        action, conflict, restore = 'keep', None, None
        if row['installed'].get('removed') and image != ABSENT:
            conflict = 'user-modified'
        elif image['type'] not in ('absent', 'file'):
            conflict = 'type-changed'
        elif image != ABSENT and not matches(image, row['installed']):
            conflict = 'user-modified'
        elif original['state'] == 'backup':
            after = {k:v for k,v in original.items() if k not in ('state','backup')}
            if after['type'] == 'file':
                restore = dict(path=original['backup'], sha256=after['sha256'], mode=after['mode'])
                try:
                    self.read_blob(restore)
                except (Failure, OSError):
                    conflict = 'backup-corrupt'
            if not conflict:
                action = 'restore'
                for parent in reversed(path.parents):
                    if parent.is_relative_to(self.home) and self.fs.read(parent)[0] == ABSENT and parent not in self.payloads:
                        self.install_dir(name, parent, restore=True)
        elif original['state'] == 'preexisting-identical':
            self.info('kept-preexisting', path)
        elif image != ABSENT:
            action, after = 'remove', ABSENT
            if original['state'] == 'migrated' and path.name != 'SKILL.md':
                self.info('no-original', path)
        if conflict == 'user-modified' and not self.uninstall and self.args.adopt:
            self.info('released', path)
            conflict = None
        if conflict:
            action, after, row['retained'] = 'retain', image, conflict
        else:
            self.entries.pop(str(path))
        for saved in row['adopted_backups']:
            self.info('released', path, 'edit backup ' + saved['backup'])
        self.add(path, image, after, action, 'modified' if conflict else 'owned' if self.uninstall else 'orphaned',
                 harness=name, source=row['source'], conflict=conflict, restore=restore)

    def remove_dir(self, row):
        path = Path(row['path'])
        image = self.fs.read(path)[0]
        self.fs.owner(path)
        action, conflict = 'keep', None
        self.entries.pop(str(path))
        if image['type'] not in ('absent', 'directory'):
            conflict, action = 'type-changed', 'retain'
            row['retained'] = conflict
            self.entries[str(path)] = row
        elif image != ABSENT and row['created']:
            same = image == dict(type='directory', **row['installed'])
            removed = {e['path'] for e in self.plan['entries'] if e['action'] == 'remove'}
            remain = any(str(child) not in removed and self.fs.read(child)[0] != ABSENT for child in path.iterdir())
            remain |= any(Path(e['path']).parent == path and e['next'] != ABSENT for e in self.plan['entries'])
            if same and not remain:
                action = 'remove'
            else:
                self.info('directory-kept', path)
                if same:
                    row['retained'] = 'directory-kept'
                    self.entries[str(path)] = row
        self.add(path, image, ABSENT if action == 'remove' else image, action, 'owned',
                 harness=row['harness'], conflict=conflict)
        if action == 'remove' and not self.uninstall:
            self.steps.pop()
            self.post_dirs.append(dict(path=str(path), root=str(self.home), **row['installed']))

    def install(self, name):
        adapter, declaration = self.adapters[name], self.harnesses[name]
        root, always = adapter.skills_dir_resolved, adapter.always_on_resolved
        existing = set(self.entries)
        self.roots.setdefault(name, [])
        if self.pair(name) not in self.roots[name]:
            self.roots[name].append(self.pair(name))
            self.roots[name].sort(key=lambda pair: (pair['skills_dir'], pair['always_on_path']))
        result = self.delegate(name) if declaration['has_hooks'] else {}
        for file in ('deploy.env', 'capabilities.md', 'hooks.json', 'permissions.json'):
            relative = f'harness/{name}/{file}'
            if (self.source / relative).exists():
                self.source_bytes(relative)
        source = f'harness/{name}/always-on.md'
        self.source_bytes(source)
        body = self.engine._assemble_always_on(adapter, json.dumps(result, sort_keys=True, separators=(',', ':')))
        paths = {always: (source, body)}
        directories = {root}
        for skill in declaration['skills']:
            path = root / skill['name'] / 'SKILL.md'
            directories.add(path.parent)
            paths[path] = (skill['source'], self.source_bytes(skill['source']))
        for path in (always, root):
            for parent in path.parents:
                if parent == self.home:
                    break
                if self.fs.read(parent)[0] == ABSENT or str(parent) in existing:
                    directories.add(parent)
        for path in sorted(directories, key=lambda p: (len(p.parts), p)):
            self.install_dir(name, path)
        for path, (relative, data) in sorted(paths.items()):
            self.install_file(name, path, relative, data)
        self.retire(name, root)
        for path in declaration['leftover_candidates']:
            if not any(Path(path).is_relative_to(k) for k in existing if Path(k).is_relative_to(root) and Path(k) != root):
                self.plan['leftover'].append(path)
        return set(map(str, paths)) | set(map(str, directories))

    def source_record(self):
        version = self.source_bytes('VERSION').decode().rstrip() if (self.source / 'VERSION').is_file() else None
        return dict(root=str(self.source), version=version, commit=self.engine._source_revision(self.source),
                    sha256=sha(encode(self.inputs)))

    def manifest(self):
        names = sorted({row['harness'] for row in self.entries.values()} | self.claims.keys())
        if not names:
            return None
        revision = self.old['revision'] if self.old else 0
        source = self.plan['source'] or (self.old['source'] if self.old else self.source_record())
        manifest = dict(schema_version=1, installation_id=self.identity, revision=revision, source=source,
                        harnesses=names, roots={n:self.roots[n] for n in names},
                        entries=[self.entries[k] for k in sorted(self.entries)],
                        delegated=[self.claims[n] for n in sorted(self.claims)])
        if self.steps or self.hook_steps or self.post_dirs or manifest != self.old:
            manifest['revision'] += 1
        return manifest

    def build(self):
        self.old, self.old_hash = load_record(self.fs, self.path, 'manifest-invalid', self.validate_manifest)
        if self.old:
            self.entries = {row['path']:copy.deepcopy(row) for row in self.old['entries']}
            self.claims = {row['harness']:row for row in self.old['delegated']}
            self.roots = copy.deepcopy(self.old['roots'])
        self.migrate()
        if self.uninstall and not self.old and not self.legacy:
            self.info('no-manifest', self.path)
            return
        self.configure(self.old['installation_id'] if self.old else getattr(self, 'identity', None)
                       or (None if self.args.dry_run else self.args.identity))
        previous = list(self.entries.values())
        self.originals = {row['original']['backup'] for row in previous if 'backup' in row['original']}
        active_paths = set()
        if self.uninstall:
            selected = set(self.roots)
            for name in list(self.claims):
                self.delegate(name)
        else:
            selected = set(self.args.harness or [n for n,a in self.adapters.items()
                                                 if self.fs.read(a.always_on_resolved.parent)[0]['type'] == 'directory'])
            if not selected:
                raise Failure('no-harness', status=3)
            for name in sorted(selected):
                active_paths.update(self.install(name))
            self.plan['source'] = self.source_record()
        orphans = [row for row in previous if row['harness'] in selected and row['path'] not in active_paths]
        for row in orphans:
            if row['type'] == 'file':
                if not self.uninstall and row['installed'].get('removed'):
                    path = Path(row['path'])
                    image = self.fs.read(path)[0]
                    if image != ABSENT:
                        self.info('legacy-target', path)
                    self.add(path, image, image, 'unchanged' if image == ABSENT else 'keep', 'retired', harness=row['harness'])
                else:
                    self.remove_file(row)
        for row in sorted(orphans, key=lambda r: (-len(Path(r['path']).parts), r['path'])):
            if row['type'] == 'directory':
                self.remove_dir(row)
        self.plan['leftover'].sort()
        for row in self.plan['entries']:
            validate_vocabulary(row['action'], row['ownership'])
        if self.steps or self.post_dirs or self.hook_steps:
            for active in self.deployment['active']:
                self.block('active-task', active['root'], active['task'])
        self.blocked = (any(b['code'] != 'hooks-unavailable' for b in self.plan['blocking']) or
                        (not self.uninstall and any(e['conflict'] for e in self.plan['entries'])))
        manifest = self.manifest()
        self.changed = bool(self.legacy or self.steps or self.hook_steps or self.post_dirs or manifest != self.old)
        if self.changed:
            self.private_paths(self.journal_path)
            self.private_paths(self.path, 'remove' if not manifest else 'replace' if self.old else 'create')
            for path in self.locks:
                if not path.exists():
                    self.private_paths(path, temporary=False)
            if manifest:
                self.book(self.previous, 'temporary', pattern='[0-9a-f]{64}')
                self.fs.owner(self.previous, write=True)
                for folder in (self.previous, *self.previous.parents):
                    if folder.exists():
                        break
                    self.book(folder, 'create')
            for path in self.discarded():
                self.book(path, 'remove')

    def discarded(self):
        return self.originals - {row['original'].get('backup') for row in self.entries.values()}

    def stage_manifest(self):
        manifest = self.manifest()
        if manifest:
            self.validate_manifest(manifest)
        data = encode(manifest) if manifest else None
        image = self.blob(self.previous, data, '0600') if data else None
        self.journal['commit'] = dict(manifest_sha256=sha(data), image=image)
        if image:
            self.journal['backups'].append(image)
        self.save_journal()
        self.stage_backups()

    def apply(self):
        self.check_source()
        if self.args.stage:
            for number, step in enumerate(self.steps, 1):
                self.apply_step(step, number)
            self.check_source()
            return
        blobs = [dict(path=str(path), sha256=sha(data), mode='0600') for path,data in self.backups.items()]
        blobs += [dict(path=p, sha256=Path(p).name, mode='0600') for p in sorted(self.discarded())]
        self.journal = dict(schema_version=1, operation=self.args.operation, installation_id=self.identity,
                            phase='preparing', manifest_sha256=self.old_hash, commit=None, roots=self.roots,
                            legacy_manifests=self.legacy, backups=blobs, steps=self.steps + self.hook_steps,
                            post_commit_directories=self.post_dirs)
        self.save_journal()
        self.stage_backups()
        if self.uninstall:
            self.stage_manifest()
        self.journal['phase'] = 'applying'
        self.save_journal()
        for number, step in enumerate(self.steps, 1):
            self.apply_step(step, number)
        self.check_source()
        if not self.uninstall:
            self.stage_manifest()
        for number, step in enumerate(self.hook_steps, len(self.steps) + 1):
            self.apply_step(step, number)
        if self.hook_steps:
            fault('after-hooks')
        self.journal['phase'] = 'committing'
        self.save_journal()
        self.finish(False, False)

    def finish(self, project, committed):
        journal = self.journal
        commit = journal['commit']
        if not committed:
            data = self.read_blob(commit['image']) if commit['image'] else None
            if data:
                self.validate_manifest(decode(data))
            if project:
                self.fs.projection[self.path] = (file_image(data, '0600') if data else ABSENT, data)
            else:
                self.fs.save(self.path, data, journal['manifest_sha256'])
                fault('after-manifest')
        for legacy in journal['legacy_manifests']:
            path = Path(legacy['path'])
            if self.fs.read(path)[0] != ABSENT:
                if self.fs.read(path)[0].get('sha256') != legacy['sha256']:
                    raise Failure('target-changed', path, str(self.journal_path), 4)
                if project:
                    self.fs.projection[path] = ABSENT, None
                else:
                    self.fs.save(path, None, legacy['sha256'])
        for row in journal['post_commit_directories']:
            path = Path(row['path'])
            image = self.fs.read(path)[0]
            if image == ABSENT:
                continue
            if image == dict(type='directory', device=row['device'], inode=row['inode']) and not any(path.iterdir()):
                if project:
                    self.fs.projection[path] = ABSENT, None
                else:
                    self.fs.change(path, image, ABSENT)
            else:
                self.info('directory-kept', path)
        self.clear(project)

    def clear(self, project):
        record = self.fs.read(self.path)[1]
        keep = {row['original'].get('backup') for row in decode(record)['entries']} if record else set()
        self.cleanup([item for item in self.journal['backups'] if item['path'] not in keep and
                      Path(item['path']).parent in (self.previous, self.original)], project=project)

    def permitted(self, path, step):
        directory = 'directory' in (step['previous']['type'], step['next']['type'])
        return any(self.allowed(path, pairs, directory) for pairs in self.journal['roots'].values())

    def validate_hook(self, step):
        plan = step['hook_plan']
        exact(plan, 'operation result status token settings_path settings_sha256_before settings_sha256_after '
                    'receipt_path receipt_sha256_before receipt_sha256_after')
        require(plan['operation'] == self.journal['operation'] and plan['status'] == 'planned' and
                plan['settings_path'] == str(self.settings) and plan['receipt_path'] == str(self.receipt))
        digest(plan['token'])
        require(step == dict(hook_step(plan), applied=step['applied']) and type(step['applied']) is bool)

    def validate_journal(self, journal):
        exact(journal, 'schema_version operation installation_id phase manifest_sha256 commit roots '
                       'legacy_manifests backups steps post_commit_directories')
        self.journal = journal
        require(journal['operation'] in ('install', 'uninstall') and
                journal['phase'] in ('preparing', 'applying', 'committing'))
        require(re.fullmatch('[0-9a-f]{32}', journal['installation_id']))
        self.configure(journal['installation_id'])
        self.validate_roots(journal['roots'])
        if journal['manifest_sha256'] is not None:
            digest(journal['manifest_sha256'])
        require(all(isinstance(journal[key], list) for key in
                    ('steps', 'backups', 'legacy_manifests', 'post_commit_directories')))
        self.validate_steps(journal['steps'])
        for blob in journal['backups']:
            exact(blob, 'path sha256 mode')
            digest(blob['sha256'])
            path = normalized(blob['path'])
            require(path.parent in (self.original, self.previous, self.state / 'adopted-backups')
                    and path.name == blob['sha256'] and blob['mode'] == '0600')
        for item in journal['legacy_manifests']:
            exact(item, 'path sha256')
            digest(item['sha256'])
            require(item['path'] in {str(self.legacy_dir / f'{n}.json') for n in self.adapters})
        for item in journal['post_commit_directories']:
            exact(item, 'path root device inode')
            require(item['root'] == str(self.home) and journal['operation'] == 'install' and
                    any(self.allowed(normalized(item['path']), pairs, True) for pairs in journal['roots'].values()))
        commit = journal['commit']
        if commit is not None:
            exact(commit, 'manifest_sha256 image')
            if commit['image'] is None:
                require(commit['manifest_sha256'] is None and journal['operation'] == 'uninstall')
            else:
                value = commit['manifest_sha256']
                digest(value)
                require(commit['image'] in journal['backups'] and commit['image'] ==
                        dict(path=str(self.previous / value), sha256=value, mode='0600'))
        elif journal['phase'] == 'committing' or (journal['phase'] == 'applying' and journal['operation'] == 'uninstall'):
            raise ValueError('missing commit')
        _, current = load_record(self.fs, self.path, 'manifest-invalid', self.validate_manifest)
        require(current == journal['manifest_sha256'] or
                (journal['phase'] == 'committing' and current == commit['manifest_sha256']))

    def recover(self, project):
        self.journal, self.journal_hash = load_record(self.fs, self.journal_path, 'journal-invalid', self.validate_journal)
        if not self.journal:
            return
        journal = self.journal
        self.plan['recovery'] = dict(journal=str(self.journal_path), operation=journal['operation'], steps=[])
        if journal['phase'] == 'preparing':
            self.clear(project)
            return
        if (journal['phase'] == 'committing' and
                sha(self.fs.read(self.path)[1]) == journal['commit']['manifest_sha256']):
            self.finish(project, True)
            return
        forward = journal['operation'] == 'uninstall'
        hooks = [s['hook_plan'] for s in journal['steps'] if 'hook_plan' in s]
        for plan in hooks:
            current = {key:sha(self.fs.read(Path(plan[key + '_path']))[1]) for key in ('settings','receipt')}
            before, after = [all(current[k] == plan[k + '_sha256_' + side] for k in current)
                             for side in ('before','after')]
            if not before and not after:
                try:
                    receipt = decode(self.fs.read(self.receipt)[1] or b'{}')
                    require(receipt['state'] == 'prepared' and
                            receipt['before']['sha256'] == plan['settings_sha256_before'] and
                            receipt['after']['sha256'] == plan['settings_sha256_after'] and
                            current['settings'] in (plan['settings_sha256_before'], plan['settings_sha256_after']))
                except INVALID as exc:
                    raise Failure('target-changed', self.receipt, str(self.journal_path), 4) from exc
            forward |= not before
        if forward and journal['commit'] is None:
            raise Failure('journal-invalid', self.journal_path)
        if forward and journal['commit']['image']:
            self.read_blob(journal['commit']['image'])
        self.recover_steps(journal['steps'], forward, project=project,
                           require_next=forward and journal['operation'] == 'install')
        if forward:
            for plan in hooks:
                step = hook_step(plan)
                self.plan['recovery']['steps'].append(dict(path=step['path'], action=step['action'],
                                                            current=step['previous'], after=step['next'], conflict=None))
                if project:
                    result = subprocess.run([sys.executable, '-I', self.source / 'scripts/install-hooks.py',
                                             'project-plan', self.args.operation, self.source],
                                            input=encode(plan), capture_output=True)
                    projection = {} if result.returncode else decode(result.stdout)
                    if projection.get('status') != 'planned':
                        raise Failure('target-changed', self.receipt, str(self.journal_path), 4)
                    self.projected_hooks = projection
                else:
                    self.hooks(plan)
            if not project and journal['phase'] != 'committing':
                journal['phase'] = 'committing'
                self.save_journal()
            self.finish(project, False)
        else:
            self.clear(project)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failure('usage', message=message)


def parse():
    parser = Parser(allow_abbrev=False)
    commands = parser.add_subparsers(dest='operation', required=True)
    for operation in ('install', 'uninstall', 'profile', 'profile-check', 'stage-export'):
        command = commands.add_parser(operation, allow_abbrev=False)
        command.add_argument('--source', required=True, type=Path)
        if operation in ('install', 'uninstall', 'profile'):
            command.add_argument('--dry-run', action='store_true')
        if operation in ('install', 'profile'):
            command.add_argument('--adopt', action='store_true')
        if operation in ('install', 'uninstall'):
            command.add_argument('--force', action='store_true')
        if operation == 'install':
            command.add_argument('--harness', action='append')
        if operation.startswith('profile'):
            command.add_argument('--name', required=True)
        if operation == 'profile':
            command.add_argument('--project', type=Path, required=True)
        if operation == 'stage-export':
            command.add_argument('--stage', type=Path, required=True)
    parser.set_defaults(stage=None, dry_run=False, force=False, adopt=False, harness=None)
    args = parser.parse_args()
    args.source = args.source.resolve()
    args.identity = None if args.dry_run else uuid.uuid4().hex
    if not args.source.is_dir():
        raise Failure('usage', args.source)
    return args


def run(args, fs):
    operation = Profile if args.operation.startswith('profile') else Installer
    first = operation(args, fs)
    try:
        first.prepare()
    except Failure as exc:
        if exc.status != 1:
            raise
        first.block(exc.code, exc.path, exc.message)
        return first.report()
    if args.operation == 'profile-check':
        return 0
    pending = os.path.lexists(first.journal_path)
    if pending and not args.dry_run:
        # Schema errors must not bootstrap locks or private directories.
        load_record(fs, first.journal_path, 'journal-invalid', first.validate_journal)
    if not pending or args.dry_run:
        try:
            if pending:
                first.recover(True)
            first.build()
        except Failure as exc:
            if exc.status != 1 and not (args.dry_run and exc.status == 4):
                raise
            first.block(exc.code, exc.path, exc.message)
            if first.plan['recovery'] and exc.status == 4:
                first.plan['recovery']['steps'].append(dict(path=str(exc.path), action='conflict',
                                                           current=fs.read(exc.path)[0], after=ABSENT,
                                                           conflict='target-changed'))
            return first.report()
        if args.dry_run or first.blocked or not first.changed:
            return first.report()
    with fs.locks(first.locks, first.profile):
        current = operation(args, fs)
        try:
            current.prepare()
            current.recover(False)
            current.build()
            if not pending and not current.plan['recovery'] and not current.blocked:
                if first.inputs != current.inputs:
                    raise Failure('source-changed', args.source, status=4)
                if (first.plan['entries'] != current.plan['entries'] or
                        first.plan['delegated'] != current.plan['delegated']):
                    raise Failure('target-changed', current.path, status=4)
            if not current.blocked and current.changed:
                current.apply()
            return current.report()
        except OSError as exc:
            raise Failure('io-error', exc.filename, str(exc), 4 if current.written else 3) from exc
        except Failure as exc:
            if current.journal_hash and exc.status == 1:
                raise Failure('target-changed', exc.path, str(current.journal_path), 4) from exc
            raise


def main():
    args, fs = parse(), Files()
    if args.operation.startswith('profile'):
        return run(args, fs)
    required = [args.source / 'scripts/install.py', args.source / 'scripts/deploy-skills.py']
    for directory in (args.source / 'harness').glob('*'):
        if directory.is_dir() and (directory / 'capabilities.md').exists():
            required.extend([directory / 'deploy.env', directory / 'always-on.md'])
    for path in required:
        if not path.is_file() or path.is_symlink() or not os.access(path, os.R_OK):
            raise Failure('source-invalid', path)
    for name in args.harness or []:
        if not NAME.fullmatch(name) or not (args.source / 'harness' / name / 'deploy.env').is_file():
            raise Failure('usage', message='invalid harness')
    if args.operation == 'install':
        check = subprocess.run([sys.executable, '-I', args.source / 'scripts/gen-docs.py',
                                '--check', '--root', args.source], capture_output=True)
        if check.returncode:
            raise Failure('generated-files-stale', args.source, status=3)
    args.engine = load_engine(args.source)
    try:
        if args.stage:
            stage = args.engine._stage_target(args.source, args.stage)
            try:
                fs.mkdirs(stage)
                with fs.open_dir(stage) as fd:
                    if os.listdir(fd):
                        raise Failure('staging-target-invalid', stage, status=1)
            except (OSError, Failure) as exc:
                raise Failure('staging-target-invalid', stage, status=1) from exc
            with tempfile.TemporaryDirectory() as scratch:
                os.environ.update(HOME=str(stage), XDG_CONFIG_HOME=str(Path(scratch).resolve() / 'config'),
                                  XDG_STATE_HOME=str(Path(scratch).resolve() / 'state'))
                args.harness = [a.name for a in args.engine._load_adapters(args.source, stage)]
                args.operation = 'install'
                return run(args, fs)
        return run(args, fs)
    except args.engine._DeploymentError as exc:
        if exc.code == 'staging-target-invalid':
            raise Failure(exc.code, args.stage, status=1) from exc
        raise Failure('deploy-config-invalid', message=str(exc)) from exc


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Failure as error:
        print(error, file=sys.stderr)
        sys.exit(error.status)
    except OSError as error:
        print(Failure('io-error', error.filename, str(error)), file=sys.stderr)
        sys.exit(3)
    except INVALID as error:
        print(Failure('source-invalid', message=str(error)), file=sys.stderr)
        sys.exit(2)
