#!/usr/bin/env python3
"""Exercise installer transactions only inside disposable homes and sources."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Lifecycle(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.base = Path(fixture.name).resolve()
        self.home = self.base / 'home'
        self.home.mkdir()
        self.source = self.base / 'source'
        for name in ('scripts', 'profiles', 'harness', 'templates', 'hooks'):
            if (ROOT / name).exists():
                shutil.copytree(ROOT / name, self.source / name)
        for name in ('workflows', 'rules', 'principles', 'docs'):
            (self.source / name).mkdir()
        shutil.copy(ROOT / 'docs/name-map.json', self.source / 'docs')
        for name in ('a', 'b', 'c'):
            (self.source / f'workflows/{name}.md').write_text('v1')
        # Generation freshness is tested separately. Isolate the lifecycle here.
        (self.source / 'scripts/gen-docs.py').write_text(
            'import sys, pathlib\nif "--profile" in sys.argv:\n'
            ' print((pathlib.Path(__file__).parents[1]/"profiles"/sys.argv[2]/"always-on-fragment.md").read_text(), end="")\n')
        for name in ('claude', 'codex'):
            (self.source / f'harness/{name}/always-on.md').write_text(name + '\n')
        self.config = self.base / 'config/orchestrail'
        self.state = self.base / 'state/orchestrail'
        self.manifest = self.config / 'install-manifest.json'
        self.journal = self.config / 'install-journal.json'
        self.env = dict(os.environ, HOME=str(self.home), ORCHESTRAIL_HOME=str(self.source),
                        XDG_CONFIG_HOME=str(self.config.parent), XDG_STATE_HOME=str(self.state.parent))
        self.target = self.home / '.codex/AGENTS.md'
        self.skill = self.home / '.codex/skills/a/SKILL.md'

    def invoke(self, *args, status=0, fault='', script='install.sh', cwd=None, stdin=''):
        result = subprocess.run(['bash', self.source / 'scripts' / script, *args],
                                env=dict(self.env, ORCHESTRAIL_INSTALL_TEST_FAULT=fault),
                                cwd=cwd or self.home, input=stdin, text=True, capture_output=True)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout[-300:])
        return result

    def test_upgrade(self):
        self.target.parent.mkdir()
        self.target.write_bytes(b'user')
        self.target.chmod(0o640)
        for args in [('--dry-run',), (), ('--force',)]:
            self.assertIn('foreign-target', self.invoke(*args, status=1).stderr)
            self.assertFalse(self.config.exists())
        self.invoke('--adopt')
        first = self.manifest.read_bytes()
        self.invoke()
        self.assertEqual(first, self.manifest.read_bytes())
        for name in ('a', 'b', 'c'):
            (self.source / f'workflows/{name}.md').write_text('v2')
        for point in ('before-mark:1', 'after-write:2'):
            self.invoke(status=4, fault=point)
            self.assertEqual(self.skill.read_text(), 'v2')
            self.assertTrue(json.loads(self.invoke('--dry-run').stdout)['recovery'])
            self.assertTrue(self.journal.exists())
        self.invoke()
        self.skill.write_text('edit')
        self.invoke('--uninstall', status=1)
        self.assertEqual(self.skill.read_text(), 'edit')
        self.assertEqual(self.target.read_bytes(), b'user')
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o640)

    def test_preview_and_recovery(self):
        self.invoke(status=3)
        flags = ['--harness', 'claude', '--harness', 'codex']
        preview = self.invoke(*flags, '--dry-run').stdout
        self.assertEqual(preview, self.invoke(*flags, '--dry-run').stdout)
        self.assertFalse(any(self.home.iterdir()))
        self.assertFalse(self.config.exists())
        hook = json.loads(preview)['delegated'][0]
        fault = 'after-hooks' if hook['token'] else 'after-manifest'
        self.invoke(*flags, fault=fault, status=4)
        self.assertTrue(json.loads(self.invoke(*flags, '--dry-run').stdout)['recovery'])
        self.assertTrue(self.journal.exists())
        self.invoke(*flags)
        self.assertTrue(self.manifest.exists())
        self.invoke('--uninstall', fault='before-mark:1', status=4)
        self.invoke('--uninstall')
        # Hook uninstall preserves settings.json, so the provider directory stays.
        if self.manifest.exists():
            self.assertEqual([(r['path'], r['retained']) for r in json.loads(self.manifest.read_bytes())['entries']],
                             [(str(self.home / '.claude'), 'directory-kept')])
            self.assertTrue((self.home / '.claude/settings.json').exists())
        self.assertFalse(self.journal.exists())

    def test_preview_reinstall_projects_pending_hook_removal(self):
        # The hook planner only probes these executables for availability.
        tools = self.base / 'tools'
        tools.mkdir()
        for name in ('jq', 'flock'):
            (tools / name).symlink_to(sys.executable)
        self.env['PATH'] = str(tools) + os.pathsep + self.env['PATH']
        flags = ('--harness', 'claude')
        self.invoke(*flags)
        self.invoke('--uninstall', fault='before-mark:1', status=4)
        settings = self.home / '.claude/settings.json'
        receipt = self.config / 'hooks-installed.json'
        before = [path.read_bytes() for path in (self.journal, settings, receipt)]
        preview = json.loads(self.invoke(*flags, '--dry-run').stdout)
        self.assertEqual(before, [path.read_bytes() for path in (self.journal, settings, receipt)])
        self.assertIn('hooks-uninstall', [row['action'] for row in preview['recovery']['steps']])
        self.invoke('--uninstall')
        recovered = json.loads(self.invoke(*flags, '--dry-run').stdout)
        self.assertTrue(recovered['delegated'][0]['token'])
        self.assertEqual(preview['delegated'], recovered['delegated'])

    def test_profile(self):
        project = self.base / 'project'
        project.mkdir()
        def setup(*args, **kwargs):
            return self.invoke(*args, script='setup-new-project.sh', cwd=project, **kwargs)
        setup('--profile', 'Bad_Name', status=2)
        self.assertFalse(any(project.iterdir()))
        args = ('--profile', 'python-fastapi')
        setup(*args, fault='after-fragment:1', status=4)
        preview = subprocess.run([sys.executable, '-I', self.source / 'scripts/install.py', 'profile',
                                  '--source', self.source, '--project', project, '--name', args[1], '--dry-run'],
                                 env=self.env, capture_output=True)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertTrue(json.loads(preview.stdout)['recovery'])
        self.assertFalse((project / '.ai/profile').exists())
        setup(*args)
        record = project / '.ai/profile'
        first = record.read_bytes()
        setup(*args)
        self.assertEqual(record.read_bytes(), first)
        self.assertEqual(len(json.loads(first)['files']), 4)
        for name in ('AGENTS.md', 'CLAUDE.md'):
            self.assertEqual((project / name).read_text().count('BEGIN MANAGED PROFILE'), 1)


    def test_retirement_and_adopted_link(self):
        link_target = self.base / 'unrelated'
        link_target.write_bytes(b'preserve')
        self.target.parent.mkdir()
        self.target.symlink_to(link_target)
        retired = self.home / '.codex/skills/principle-python-standards/SKILL.md'
        retired.parent.mkdir(parents=True)
        content = (self.source / 'profiles/python-fastapi/principles/python-standards.md').read_bytes()
        retired.write_bytes(content)
        self.assertIn('symlink-target', self.invoke(status=1).stderr)
        self.invoke('--adopt')
        self.assertFalse(retired.exists())
        self.assertFalse(self.target.is_symlink())
        self.invoke()
        self.invoke('--uninstall')
        self.assertTrue(self.target.is_symlink())
        self.assertEqual(link_target.read_bytes(), b'preserve')
        self.assertEqual(retired.read_bytes(), content)

    def test_orphan_and_interrupted_rollback(self):
        self.invoke('--harness', 'codex')
        workflow = self.source / 'workflows/a.md'
        inode = self.skill.parent.stat().st_ino
        workflow.unlink()
        self.invoke(fault='after-write:1', status=4)
        self.assertFalse(self.skill.exists())
        self.assertEqual(self.skill.parent.stat().st_ino, inode)
        workflow.write_text('v1')
        self.invoke()
        self.assertEqual(self.skill.read_text(), 'v1')
        self.assertEqual(self.skill.parent.stat().st_ino, inode)
        workflow.unlink()
        self.invoke()
        self.assertFalse(self.skill.parent.exists())
        self.invoke('--uninstall')
        self.assertFalse(self.target.parent.exists())

    def test_global_recovery_rejects_third_image(self):
        self.invoke('--harness', 'codex')
        (self.source / 'workflows/a.md').write_text('v2')
        self.invoke(fault='before-mark:1', status=4)
        self.skill.write_text('new edit')
        preview = self.invoke('--dry-run', status=1)
        self.assertIn('target-changed', preview.stderr)
        self.invoke(status=4)
        self.assertTrue(self.journal.exists())
        self.assertEqual(self.skill.read_text(), 'new edit')

    def test_manifest_and_backup_damage(self):
        self.target.parent.mkdir()
        self.target.write_text('mine')
        self.invoke('--adopt')
        accepted = self.manifest.read_bytes()
        for invalid in (b'{"schema_version":2}', b'{"x":NaN}', b'{"x":1,"x":1}'):
            self.manifest.write_bytes(invalid)
            self.assertIn('manifest-invalid', self.invoke('--uninstall', status=2).stderr)
            self.assertEqual(self.manifest.read_bytes(), invalid)
        self.manifest.write_bytes(accepted)
        backup = next(self.state.glob('install-backups/*/original/*'))
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        backup.write_bytes(b'corrupt')
        installed = self.target.read_bytes()
        self.assertIn('backup-corrupt', self.invoke('--uninstall', status=1).stderr)
        self.assertEqual(self.target.read_bytes(), installed)

    def test_migration_and_cleanup(self):
        import hashlib
        self.target.parent.mkdir()
        self.target.write_bytes(b'legacy')
        root = self.home / '.codex/skills'
        path = self.config / 'deploy/codex.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(dict(
            schema_version=1, harness='codex', skills_dir=str(root), skills_dir_resolved=str(root),
            install_id=hashlib.sha256(f'codex\n{root}'.encode()).hexdigest(),
            source_revision=None, always_on_path=str(self.target),
            objects=[dict(kind='always-on', name=None, path=str(self.target),
                          sha256=hashlib.sha256(b'legacy').hexdigest())])))
        self.invoke(fault='after-manifest', status=4)
        self.assertTrue(path.exists())
        self.invoke()
        self.assertFalse(path.exists())
        self.assertFalse(self.journal.exists())
        self.assertIn('no-original', self.invoke('--uninstall').stderr)

    def test_stage(self):
        stage = self.base / 'stage'
        def export(path):
            return subprocess.run([sys.executable, '-I', self.source / 'scripts/install.py',
                                   'stage-export', '--source', self.source, '--stage', path],
                                  capture_output=True, env=self.env)
        self.assertEqual(export(self.home).returncode, 1)
        result = export(stage)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(x.name for x in stage.iterdir()), ['.claude', '.codex'])
        self.assertFalse((stage / '.claude/settings.json').exists())
        self.assertIn('installer-unavailable', (stage / '.claude/CLAUDE.md').read_text())
        self.assertFalse(self.config.exists())

    def test_hook_compare_and_swap(self):
        result = self.invoke('plan', 'install', '--from', str(self.source), script='install-hooks.sh')
        plan = json.loads(result.stdout)
        if plan['result'].get('reason') == 'missing-dependency':
            self.skipTest('Hook installation requires jq and flock')
        self.assertTrue(plan['token'])
        settings = self.home / '.claude/settings.json'
        settings.parent.mkdir()
        settings.write_text('{"changed":true}')
        result = subprocess.run([sys.executable, '-I', self.source / 'scripts/install-hooks.py',
                                 'apply-plan', 'install', self.source], env=self.env,
                                input=result.stdout, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout)['status'], 'changed')
        self.assertEqual(settings.read_text(), '{"changed":true}')
        self.assertFalse((self.config / 'hooks-installed.json').exists())

    def test_profile_switch(self):
        project = self.base / 'project'
        project.mkdir()
        def setup(name, **kwargs):
            return self.invoke('--profile', name, script='setup-new-project.sh', cwd=project, **kwargs)
        first = self.source / 'profiles/python-fastapi'
        second = first.with_name('other')
        shutil.copytree(first, second)
        metadata = json.loads((second / 'profile.json').read_bytes())
        metadata.update(name='other', files=metadata['files'][:1])
        (second / 'profile.json').write_text(json.dumps(metadata))
        (second / 'always-on-fragment.md').write_text('updated\n')
        (second / metadata['files'][0]['source']).write_text('other standard')
        user = project / '.ai/principles/infra-standards.md'
        user.parent.mkdir(parents=True)
        shutil.copy(first / 'principles/infra-standards.md', user)
        setup('python-fastapi')
        edited = project / '.ai/principles/code-examples.md'
        edited.write_text('local')
        setup('other', fault='after-fragment:1', status=4)
        setup('other')
        self.assertEqual(edited.read_text(), 'local')
        self.assertTrue(user.exists())
        self.assertFalse((project / '.ai/context/stack-python-fastapi.md').exists())
        self.assertEqual((project / metadata['files'][0]['target']).read_text(), 'other standard')
        self.assertEqual(json.loads((project / '.ai/profile').read_bytes())['name'], 'other')
        self.assertFalse(any((self.state / 'profile-transactions').iterdir()))


    def test_active_consumer_defers_after_recovery(self):
        self.invoke('--harness', 'codex')
        source = self.source / 'workflows/a.md'
        source.write_text('v2')
        self.invoke(fault='before-mark:1', status=4)
        project = self.base / 'project'
        state = project / '.ai/tasks/todo/test/state.md'
        state.parent.mkdir(parents=True)
        state.write_text('## Phases\n- execution: in-progress\n')
        (self.config / 'projects').write_text(str(project) + '\n')
        source.write_text('v3')
        result = self.invoke('--dry-run', status=1)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['blocking'][0]['code'], 'active-task')
        self.assertEqual(plan['recovery']['steps'][0]['action'], 'restore')
        self.assertEqual(self.skill.read_text(), 'v2')
        self.invoke(status=1)
        self.assertFalse(self.journal.exists())
        self.assertEqual(self.skill.read_text(), 'v1')
        self.invoke('--force')
        self.assertEqual(self.skill.read_text(), 'v3')

    def test_symlink_and_owner_checks_precede_writes(self):
        self.target.parent.mkdir()
        unrelated = self.base / 'other'
        unrelated.mkdir()
        self.skill.parents[1].symlink_to(unrelated, target_is_directory=True)
        preview = self.invoke('--dry-run', '--adopt', status=1)
        self.assertIn('symlink-in-path', preview.stderr)
        self.assertTrue(json.loads(preview.stdout)['blocking'])
        self.assertFalse(any(unrelated.iterdir()))
        self.assertFalse(self.config.exists())
        self.skill.parents[1].unlink()
        self.target.write_text('mine')
        self.env['ORCHESTRAIL_INSTALL_TEST_FOREIGN_UID'] = str(self.target)
        self.assertIn('foreign-owner', self.invoke('--adopt', status=1).stderr)
        self.assertEqual(self.target.read_text(), 'mine')
        self.assertFalse(self.config.exists())

    def test_reject_redirected_profile_step(self):
        project = self.base / 'project'
        project.mkdir()
        def setup(**kwargs):
            return self.invoke('--profile', 'python-fastapi', script='setup-new-project.sh', cwd=project, **kwargs)
        setup(fault='before-profile-record', status=4)
        journal = next(self.state.glob('profile-transactions/*/journal.json'))
        record = json.loads(journal.read_bytes())
        step = next(step for step in record['steps'] if step['path'].endswith('stack-python-fastapi.md'))
        new = project / '.ai/context/other.md'
        step['path'] = str(new)
        step['temporary']['path'] = str(new.with_name('.other.md.tmp-0123456789abcdef'))
        journal.write_text(json.dumps(record))
        self.assertIn('journal-invalid', setup(status=2).stderr)
        self.assertFalse(new.exists())
        self.assertTrue(journal.exists())

    def test_preexisting_and_edited_profile(self):
        project = self.base / 'project'
        project.mkdir()
        def setup(*args, **kwargs):
            return self.invoke('--profile', 'python-fastapi', *args, script='setup-new-project.sh', cwd=project, **kwargs)
        target = project / '.ai/principles/python-standards.md'
        target.parent.mkdir(parents=True)
        source = self.source / 'profiles/python-fastapi/principles/python-standards.md'
        shutil.copy(source, target)
        setup()
        source.write_text('updated')
        self.assertIn('foreign-target', setup(status=1).stderr)
        setup('--adopt')
        self.assertEqual(target.read_text(), 'updated')
        target.write_text('edit')
        source.write_text('later')
        self.assertIn('user-modified', setup(status=1).stderr)
        self.assertEqual(target.read_text(), 'edit')
        target.unlink()
        self.assertIn('kept-deleted', setup().stderr)
        self.assertFalse(target.exists())
        instructions = project / 'AGENTS.md'
        instructions.write_bytes(b'<!-- END MANAGED PROFILE -->\n' + instructions.read_bytes())
        self.assertIn('fragment-markers-invalid', setup('--adopt', status=1).stderr)
        self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
