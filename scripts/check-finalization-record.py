#!/usr/bin/env python3
"""Finalization record checks; creates and mutates disposable repositories only.

Run: python3 scripts/check-finalization-record.py [unittest selection ...]
The standalone suite is intentionally outside the frozen validator inventory.
It reuses the disposable-repository fixtures of scripts/check-phase-finalize.py
without editing, wrapping or re-running any of that suite's assertions.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

# Fixture projects must live under a physical path: the helpers refuse a symbolic link in it, and the
# default temporary root of some hosts is one.
os.environ['TMPDIR'] = os.path.realpath(tempfile.gettempdir())
tempfile.tempdir = None

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_fixtures = load('check_phase_finalize_fixtures', 'check-phase-finalize.py')
_BaseFixture = _fixtures.FinalizationChecks

RECORD_DIR = '.ai/finalization-records'
MARKER = '- finalization: complete'
HEX64 = re.compile(r'^[0-9a-f]{64}$')
COMPOSITE = [{'composite': 'T-02', 'binding': 'subject_digest=sha256:' + 'a' * 64 + ' active_children=T-01'}]
RETRO = [{'composite': 'T-03', 'decision': 'b' * 32, 'subject_digest': 'sha256:' + 'c' * 64,
          'revision': None, 'provenance': 'owner confirmed the retroactive binding', 'task_name': 'task-x'}]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class RecordModuleChecks(unittest.TestCase):
    """Unit level: the record module owns path, schema, atomic creation and identity."""

    def setUp(self) -> None:
        import finalization_record as module

        self.module = module
        self.temp = tempfile.TemporaryDirectory(prefix='finalization-record-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / '.ai').mkdir()

    def record(self, composite=None, retro=None, **changes: object) -> dict:
        document = self.module.build_record('task-x', 'finish', 'f' * 64,
                                            COMPOSITE if composite is None else composite,
                                            RETRO if retro is None else retro)
        document.update(changes)
        return document

    def path(self) -> Path:
        return self.root / RECORD_DIR / 'task-x.json'

    def test_fixture_temporary_root_is_a_physical_directory(self) -> None:
        root = Path(tempfile.gettempdir())
        self.assertEqual(os.path.realpath(root), str(root), 'the helpers refuse a symbolic link in a fixture path')
        self.assertEqual(os.path.realpath(self.root), str(self.root))

    def test_record_path_is_outside_the_task_directory_and_named_after_the_task(self) -> None:
        self.assertEqual(self.path(), self.module.record_path(self.root, 'task-x'))

    def test_record_schema_holds_exactly_the_specified_fields(self) -> None:
        document = self.record()
        self.assertEqual({'schema_version', 'task_name', 'origin', 'journal_revision', 'recorded_at',
                          'composite_bindings', 'retroactive_bindings'}, set(document))
        self.assertEqual(1, document['schema_version'])
        self.assertEqual('task-x', document['task_name'])
        self.assertEqual('finish', document['origin'])
        self.assertRegex(document['journal_revision'], HEX64)
        stamp = datetime.fromisoformat(document['recorded_at'])
        self.assertIsNotNone(stamp.tzinfo)
        self.assertLessEqual(stamp, datetime.now(timezone.utc) + timedelta(seconds=5))
        self.assertEqual(COMPOSITE, document['composite_bindings'])
        self.assertEqual(RETRO, document['retroactive_bindings'])

    def test_journal_rows_are_copied_without_the_machine_project_root(self) -> None:
        journal = {'composite_bindings': [dict(COMPOSITE[0])],
                   'retroactive_bindings': [dict(RETRO[0], project_root='/machine/path')]}
        composite, retroactive = self.module.rows_from_journal(journal)
        self.assertEqual(COMPOSITE, composite)
        self.assertEqual(RETRO, retroactive)
        self.assertEqual(([], []), self.module.rows_from_journal({}))

    def test_journal_revision_is_the_sha256_of_the_journal_bytes(self) -> None:
        self.assertEqual(sha(b'journal bytes'), self.module.journal_revision(b'journal bytes'))

    def test_write_creates_a_complete_file_and_reports_its_digest(self) -> None:
        written = self.module.write_record(self.root, self.record())
        data = self.path().read_bytes()
        self.assertEqual(self.path(), Path(written.path))
        self.assertEqual(sha(data), written.sha256)
        self.assertEqual(self.record()['composite_bindings'], json.loads(data)['composite_bindings'])
        self.assertEqual([self.path().name], sorted(p.name for p in self.path().parent.iterdir()),
                         'no temporary file may remain')

    def test_identical_rows_leave_the_bytes_and_original_timestamp_unchanged(self) -> None:
        first = self.module.write_record(self.root, self.record())
        before = self.path().read_bytes()
        later = self.record(recorded_at=(datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat(),
                            journal_revision='e' * 64, origin='exported')
        second = self.module.write_record(self.root, later)
        self.assertEqual(before, self.path().read_bytes())
        self.assertEqual(first.sha256, second.sha256)
        self.assertEqual(json.loads(before)['recorded_at'], json.loads(self.path().read_bytes())['recorded_at'])
        self.assertEqual(['task-x.json'], sorted(p.name for p in self.path().parent.iterdir()))

    def test_different_rows_are_refused_and_the_bytes_never_change(self) -> None:
        self.module.write_record(self.root, self.record())
        before = self.path().read_bytes()
        for changed in (self.record(composite=[]), self.record(retro=[]),
                        self.record(composite=[dict(COMPOSITE[0], binding='other')])):
            with self.assertRaises(Exception) as caught:
                self.module.write_record(self.root, changed)
            self.assertIn('differ', str(caught.exception))
            self.assertEqual(before, self.path().read_bytes())
        self.assertEqual(['task-x.json'], sorted(p.name for p in self.path().parent.iterdir()))

    def test_unreadable_or_unknown_schema_records_are_never_replaced(self) -> None:
        self.path().parent.mkdir(parents=True)
        for content in (b'{ not json', json.dumps(dict(self.record(), schema_version=2)).encode(), b''):
            self.path().write_bytes(content)
            with self.assertRaises(Exception):
                self.module.write_record(self.root, self.record())
            self.assertEqual(content, self.path().read_bytes())

    def test_two_concurrent_creations_leave_exactly_one_complete_file(self) -> None:
        barrier = threading.Barrier(8)
        outcomes: list[object] = []

        def create() -> None:
            barrier.wait()
            try:
                outcomes.append(self.module.write_record(self.root, self.record()).sha256)
            except Exception as error:  # a loser may only be told the identical rows already exist
                outcomes.append(error)

        threads = [threading.Thread(target=create) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(['task-x.json'], sorted(p.name for p in self.path().parent.iterdir()))
        data = self.path().read_bytes()
        self.assertEqual(self.record()['composite_bindings'], json.loads(data)['composite_bindings'])
        self.assertEqual([sha(data)] * 8, outcomes, 'every writer sees the one stored file')

    def test_a_directory_or_symlink_at_the_record_path_is_refused_without_writing_through(self) -> None:
        self.path().mkdir(parents=True)
        with self.assertRaises(Exception):
            self.module.write_record(self.root, self.record())
        self.assertTrue(self.path().is_dir())
        self.path().rmdir()
        outside = self.root / 'outside.json'
        self.path().symlink_to(outside)
        with self.assertRaises(Exception):
            self.module.write_record(self.root, self.record())
        self.assertFalse(outside.exists())

    def test_a_symlinked_record_is_refused_on_the_read_path(self) -> None:
        outside = self.root / 'outside.json'
        outside.write_bytes(self.module.encoded(self.record()))
        self.path().parent.mkdir(parents=True)
        self.path().symlink_to(outside)
        with self.assertRaises(Exception) as caught:
            self.module.read_record(self.path(), 'task-x')
        self.assertIn('symbolic link', str(caught.exception))

    def test_a_record_below_a_symlinked_directory_is_refused_on_the_read_path(self) -> None:
        real = self.root / 'real-records'
        real.mkdir()
        (real / 'task-x.json').write_bytes(self.module.encoded(self.record()))
        (self.root / '.ai').mkdir(exist_ok=True)
        self.path().parent.symlink_to(real, target_is_directory=True)
        with self.assertRaises(Exception) as caught:
            self.module.read_record(self.path(), 'task-x')
        self.assertIn('symbolic link', str(caught.exception))

    def test_a_write_sweeps_stale_temporary_files_of_the_same_record_only(self) -> None:
        directory = self.path().parent
        directory.mkdir(parents=True)
        stale = directory / '.task-x.json.abcd1234.tmp'
        fresh = directory / '.task-x.json.live5678.tmp'
        other = directory / '.task-y.json.abcd1234.tmp'
        for leftover in (stale, fresh, other):
            leftover.write_bytes(b'partial')
        old = datetime.now(timezone.utc).timestamp() - 7 * 24 * 3600
        for leftover in (stale, other):
            os.utime(leftover, (old, old))
        self.module.write_record(self.root, self.record())
        self.assertFalse(stale.exists(), 'a stale temporary file of this record is swept')
        self.assertTrue(fresh.exists(), 'a recent temporary file may belong to a live writer')
        self.assertTrue(other.exists(), 'a temporary file of another record is never touched')

    def test_an_existing_record_is_never_replaced_by_a_rename(self) -> None:
        self.module.write_record(self.root, self.record())
        with mock.patch('os.replace', side_effect=AssertionError('replace would overwrite a record')), \
                mock.patch('os.rename', side_effect=AssertionError('rename would overwrite a record')):
            self.module.write_record(self.root, self.record())


class RecordFinishChecks(_BaseFixture):
    """Integration level: the real finish helper in a disposable repository."""

    def finish_ready(self) -> dict:
        prior = self.attested(self.clean_actions(self.prepare()))
        archived = self.checkpoint('archive', prior)
        self.assertEqual('archived', archived['status'], archived)
        return archived

    def completed(self) -> Path:
        return self.root / '.ai/tasks/completed' / self.task.name

    def record_file(self) -> Path:
        return self.root / RECORD_DIR / (self.task.name + '.json')

    def tree(self, path: Path) -> dict[str, bytes]:
        return {str(item.relative_to(path)): item.read_bytes() for item in sorted(path.rglob('*')) if item.is_file()}

    def test_record_finish_writes_the_record_without_adding_a_task_file(self) -> None:
        archived = self.finish_ready()
        before = self.tree(self.completed())
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        document = json.loads(self.record_file().read_text())
        self.assertEqual(self.task.name, document['task_name'])
        self.assertEqual('finish', document['origin'])
        self.assertEqual(1, document['schema_version'])
        self.assertRegex(document['journal_revision'], HEX64)
        after = self.tree(self.completed())
        self.assertEqual(set(before), set(after), 'the archived task directory gains no file')
        self.assertIn(MARKER, after['state.md'].decode())

    def test_record_is_written_before_the_completion_marker_appears(self) -> None:
        archived = self.finish_ready()
        phase = load('phase_finalize_under_test', _fixtures.HELPER.name)
        import finalization_record as module

        journal = json.loads(Path(archived['journal_path']).read_text())
        task, spec = Path(archived['resolution']['task_path']), Path(archived['resolution']['spec_path'])
        seen: list[bool] = []
        original = module.write_record

        def observing(root, record, *args, **kwargs):
            seen.append(MARKER in (task / 'state.md').read_text())
            return original(root, record, *args, **kwargs)

        with mock.patch.object(module, 'write_record', observing):
            phase.finish(journal, self.root, task, spec)
        self.assertEqual([False], seen, 'the record write must precede the marker write')
        self.assertTrue(self.record_file().is_file())
        self.assertIn(MARKER, (task / 'state.md').read_text())

    def test_record_rows_come_from_the_journal_without_the_project_root(self) -> None:
        archived = self.finish_ready()
        phase = load('phase_finalize_rows', _fixtures.HELPER.name)
        journal = json.loads(Path(archived['journal_path']).read_text())
        journal['composite_bindings'] = [dict(COMPOSITE[0])]
        journal['retroactive_bindings'] = [dict(RETRO[0], task_name=self.task.name, project_root=str(self.root))]
        phase.finish(journal, self.root, Path(archived['resolution']['task_path']),
                     Path(archived['resolution']['spec_path']))
        document = json.loads(self.record_file().read_text())
        self.assertEqual(COMPOSITE, document['composite_bindings'])
        self.assertEqual([dict(RETRO[0], task_name=self.task.name)], document['retroactive_bindings'])
        self.assertNotIn('project_root', self.record_file().read_text())

    def test_record_write_failure_leaves_the_marker_unset_and_a_rerun_completes(self) -> None:
        archived = self.finish_ready()
        directory = self.root / RECORD_DIR
        directory.parent.mkdir(parents=True, exist_ok=True)
        directory.write_text('blocks creation of the record directory')
        failed = self.checkpoint('finish', archived)
        self.assertEqual('blocked', failed['status'], failed)
        self.assertNotIn(MARKER, (self.completed() / 'state.md').read_text())
        directory.unlink()
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        self.assertTrue(self.record_file().is_file())
        self.assertIn(MARKER, (self.completed() / 'state.md').read_text())

    def test_record_path_that_is_a_directory_fails_finish_and_keeps_the_marker_unset(self) -> None:
        archived = self.finish_ready()
        self.record_file().mkdir(parents=True)
        failed = self.checkpoint('finish', archived)
        self.assertEqual('blocked', failed['status'], failed)
        self.assertNotIn(MARKER, (self.completed() / 'state.md').read_text())

    def test_record_conflicting_stored_rows_fail_finish(self) -> None:
        archived = self.finish_ready()
        import finalization_record as module

        stored = module.build_record(self.task.name, 'exported', '1' * 64, COMPOSITE, [])
        module.write_record(self.root, stored)
        before = self.record_file().read_bytes()
        failed = self.checkpoint('finish', archived)
        self.assertEqual('blocked', failed['status'], failed)
        self.assertEqual(before, self.record_file().read_bytes())
        self.assertNotIn(MARKER, (self.completed() / 'state.md').read_text())

    def test_record_response_carries_path_digest_and_untracked_report(self) -> None:
        archived = self.finish_ready()
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        field = completed['finalization_record']
        self.assertEqual({'path', 'sha256'}, set(field))
        self.assertEqual(self.record_file().resolve(), (self.root / field['path']).resolve())
        self.assertEqual(sha(self.record_file().read_bytes()), field['sha256'])
        self.assertTrue(any(self.record_file().resolve() == (self.root / item).resolve()
                            for item in completed['untracked_files']), completed)

    def test_record_finish_runs_no_git_write_and_tolerates_a_dirty_tree(self) -> None:
        archived = self.finish_ready()
        (self.root / 'scratch.txt').write_text('unrelated local work\n')

        def snapshot() -> tuple[str, str, str]:
            return (self.git(self.repo, 'for-each-ref'), self.git(self.repo, 'ls-files', '-s'),
                    self.git(self.repo, 'rev-parse', 'HEAD'))

        before = snapshot()
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)
        self.assertEqual(before, snapshot())
        self.assertTrue(self.record_file().is_file())
        self.assertEqual('unrelated local work\n', (self.root / 'scratch.txt').read_text())

    def test_record_repeated_finish_keeps_the_original_record_bytes(self) -> None:
        archived = self.finish_ready()
        first = self.checkpoint('finish', archived)
        self.assertEqual('complete', first['status'], first)
        before = self.record_file().read_bytes()
        again = self.checkpoint('finish', first)
        self.assertEqual('complete', again['status'], again)
        self.assertEqual(before, self.record_file().read_bytes())
        self.assertEqual(sha(before), again['finalization_record']['sha256'])

EVIDENCE = SCRIPTS / 'finalization_evidence.py'


class RecordBackedValidatorChecks(_BaseFixture):
    """Integration level: the validator entry point on disposable completed and active tasks."""

    def finalize(self, *, retro: bool = False) -> None:
        """Run the real helper to completion; the record is written by finish."""
        if retro:
            head = self.git(self.repo, 'rev-parse', 'HEAD')
            self.binding = self.revision_composite(head)
            rows = self.revision_rows(head, self.binding)
            self.put_evidence(attestations=rows['attestations'])
        else:
            self.bound_composite(branch=False, notes=('{binding}',))
        prepared = self.prepare()
        if retro:
            self.put_evidence()
        archived = self.checkpoint('archive', self.attested(self.clean_actions(prepared)))
        self.assertEqual('archived', archived['status'], archived)
        completed = self.checkpoint('finish', archived)
        self.assertEqual('complete', completed['status'], completed)

    def clone(self) -> Path:
        """A copy of the project at another absolute root that has no local journals."""
        target = Path(self.root.parent) / (self.root.name + '-clone')
        shutil.copytree(self.root, target, symlinks=True)
        self.addCleanup(shutil.rmtree, target, True)
        shutil.rmtree(target / '.ai/context/finalization')
        return target

    def state_of(self, root: Path) -> Path:
        return root / '.ai/tasks/completed' / self.task.name / 'state.md'

    def record_of(self, root: Path) -> Path:
        return root / RECORD_DIR / (self.task.name + '.json')

    def edit_record(self, root: Path, change) -> None:
        document = json.loads(self.record_of(root).read_text())
        change(document)
        self.record_of(root).write_text(json.dumps(document, indent=2, sort_keys=True) + '\n')

    def edit_tree(self, root: Path) -> None:
        (root / 'product').write_text('changed after completion\n')
        self.git(root, 'add', 'product')
        self.git(root, 'commit', '-m', 'feat: change the selected file')

    def validate(self, state: Path) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, '-B', str(EVIDENCE), str(state)], cwd='/', text=True,
                              capture_output=True, env=self.environment())

    def passes(self, state: Path) -> None:
        result = self.validate(state)
        self.assertEqual((0, '', ''), (result.returncode, result.stdout, result.stderr), result.stderr)

    def refused(self, state: Path, *reasons: str) -> None:
        result = self.validate(state)
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn('composite-incomplete', result.stderr)
        for reason in reasons:
            self.assertIn(reason, result.stderr)

    def details(self, state: Path) -> dict:
        import finalization_evidence as evidence

        return evidence.validation(state.read_text(), state.parent, archive_audit=True)

    def flag_composite_row(self, document: dict) -> None:
        document['composite_bindings'] = [dict(row, retroactive=True) for row in document['composite_bindings']]

    def test_record_completed_task_validates_from_another_root_without_a_journal(self) -> None:
        self.finalize()
        clone = self.clone()
        self.assertFalse((clone / '.ai/context/finalization').exists())
        self.passes(self.state_of(clone))
        self.edit_tree(clone)
        self.passes(self.state_of(clone))

    def test_record_rows_are_the_only_source_of_unsuffixed_bindings(self) -> None:
        self.finalize()
        clone = self.clone()
        self.edit_tree(clone)
        self.assertEqual('record', self.details(self.state_of(clone))['row_sources']['composite_bindings'])
        self.edit_record(clone, lambda document: document['composite_bindings'][0].update(
            binding=document['composite_bindings'][0]['binding'].replace('subject_digest=sha256:', 'subject_digest=sha256:0', 1)))
        self.refused(self.state_of(clone))

    def test_record_is_read_once_per_validator_run(self) -> None:
        self.finalize()
        clone = self.clone()
        import finalization_record as module

        with mock.patch.object(module, 'read_record', wraps=module.read_record) as reader:
            self.details(self.state_of(clone))
        self.assertEqual(1, reader.call_count)

    def test_record_rewritten_in_place_with_restored_size_and_time_is_read_again(self) -> None:
        self.finalize()
        import finalization_evidence as evidence

        path = self.record_of(self.root)
        evidence.RECORD_READS.clear()
        before = path.stat()
        first = evidence.cached_record(path, self.task.name)
        data = bytearray(path.read_bytes())
        index = data.index(b'subject_digest=sha256:') + len('subject_digest=sha256:')
        data[index] = ord('0') if data[index] != ord('0') else ord('1')
        path.write_bytes(bytes(data))
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        after = path.stat()
        self.assertEqual((before.st_size, before.st_mtime_ns), (after.st_size, after.st_mtime_ns))
        second = evidence.cached_record(path, self.task.name)
        self.assertNotEqual(first['composite_bindings'], second['composite_bindings'])

    def test_record_missing_record_reason_is_added_only_to_stale_evidence_refusals(self) -> None:
        self.finalize()
        clone = self.clone()
        self.record_of(clone).unlink()
        state = self.state_of(clone)
        self.assertIn('rollup: done', state.read_text())
        state.write_text(state.read_text().replace('rollup: done', 'rollup: pending'))
        result = self.validate(state)
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn('integration has not passed', result.stderr)
        self.assertNotIn('no persisted record exists', result.stderr)

    def test_record_unreadable_records_are_refused_by_name(self) -> None:
        self.finalize()
        clone = self.clone()
        self.edit_tree(clone)
        self.passes(self.state_of(clone))
        original = self.record_of(clone).read_text()
        document = json.loads(original)
        for label, content in (('unparseable', '{ not json'), ('empty', ''),
                               ('unknown schema', json.dumps(dict(document, schema_version=2))),
                               ('foreign task', json.dumps(dict(document, task_name='task-other'))),
                               ('unknown field', json.dumps(dict(document, extra=1)))):
            with self.subTest(label):
                self.record_of(clone).write_text(content)
                self.refused(self.state_of(clone), 'record is unreadable')
        self.record_of(clone).write_text(original)
        self.passes(self.state_of(clone))

    def test_record_differing_or_unusable_composite_rows_are_refused(self) -> None:
        self.finalize()
        clone = self.clone()
        self.edit_tree(clone)
        self.passes(self.state_of(clone))
        original = self.record_of(clone).read_text()
        row = json.loads(original)['composite_bindings'][0]
        cases = {
            'binding differs from the notes': lambda d: d['composite_bindings'][0].update(
                binding=row['binding'].replace('subject_digest=sha256:', 'subject_digest=sha256:0', 1)),
            'empty rows': lambda d: d.update(composite_bindings=[]),
            'row for another composite': lambda d: d['composite_bindings'][0].update(composite='T-09'),
            'duplicate rows': lambda d: d['composite_bindings'].append(dict(row)),
        }
        for label, change in cases.items():
            with self.subTest(label):
                self.record_of(clone).write_text(original)
                self.edit_record(clone, change)
                self.refused(self.state_of(clone))

    def test_record_without_record_or_journal_adds_the_missing_record_reason(self) -> None:
        self.finalize()
        clone = self.clone()
        self.record_of(clone).unlink()
        self.edit_tree(clone)
        self.refused(self.state_of(clone), 'integration evidence is stale', 'no persisted record exists')

    def test_record_flagged_composite_row_is_checked_through_its_retroactive_row(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.edit_record(clone, self.flag_composite_row)
        state = self.state_of(clone)
        self.passes(state)
        sources = self.details(state)['row_sources']
        self.assertEqual({'composite_bindings': 'record', 'retroactive_decisions': 'record'},
                         {key: sources[key] for key in ('composite_bindings', 'retroactive_decisions')})
        self.edit_tree(clone)
        self.passes(state)
        original = self.record_of(clone).read_text()
        cases = {
            'retroactive row removed': lambda d: d.update(retroactive_bindings=[]),
            'decision differs': lambda d: d['retroactive_bindings'][0].update(decision='b2' * 16),
            'digest differs': lambda d: d['retroactive_bindings'][0].update(subject_digest='sha256:' + '0' * 64),
            'row names another task': lambda d: d['retroactive_bindings'][0].update(task_name='task-other'),
        }
        for label, change in cases.items():
            with self.subTest(label):
                self.record_of(clone).write_text(original)
                self.edit_record(clone, change)
                self.refused(state)

    def test_record_as_written_by_finish_for_a_first_time_retroactive_binding_validates(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        document = json.loads(self.record_of(clone).read_text())
        self.assertFalse(any(row.get('retroactive') for row in document['composite_bindings']))
        self.assertEqual(1, len(document['retroactive_bindings']))
        state = self.state_of(clone)
        self.passes(state)
        sources = self.details(state)['row_sources']
        self.assertEqual({'composite_bindings': 'record', 'retroactive_decisions': 'record'},
                         {key: sources[key] for key in ('composite_bindings', 'retroactive_decisions')})
        self.edit_tree(clone)
        self.passes(state)

    def test_record_note_suffix_without_a_matching_retroactive_row_is_refused(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        state = self.state_of(clone)
        self.passes(state)
        original = self.record_of(clone).read_text()
        for label, change in (('unflagged row', lambda d: d.update(retroactive_bindings=[])),
                              ('flagged row', lambda d: (self.flag_composite_row(d), d.update(retroactive_bindings=[])))):
            with self.subTest(label):
                self.record_of(clone).write_text(original)
                self.edit_record(clone, change)
                self.refused(state)

    def test_record_flagged_row_is_never_handed_to_the_check_as_a_persisted_composite_row(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.edit_record(clone, self.flag_composite_row)
        import finalization_evidence as evidence
        from finalization_support import Refusal

        seen: list[dict | None] = []
        original = evidence.check_composite_bindings

        def observing(*args, **kwargs):
            seen.append(args[5] if len(args) > 5 else kwargs.get('journal'))
            return original(*args, **kwargs)

        with mock.patch.object(evidence, 'check_composite_bindings', observing):
            try:
                self.details(self.state_of(clone))
            except Refusal:
                pass
        self.assertEqual(1, len(seen))
        self.assertIsInstance(seen[0], dict)
        self.assertEqual([], seen[0]['composite_bindings'])
        self.assertNotIn('retroactive_bindings', seen[0])

    def test_record_active_task_ignores_a_stray_record_and_keeps_its_message(self) -> None:
        """Characterization: this already holds and must keep holding."""
        self.bound_composite(branch=False, notes=('{binding}',))
        self.commit_product('edited before completion\n')
        state = self.task / 'state.md'
        before = self.validate(state)
        self.assertEqual(1, before.returncode, before.stderr)
        self.assertIn('Composite T-02 integration evidence is stale', before.stderr)
        import finalization_record as module

        module.write_record(self.root, module.build_record(
            self.task.name, 'finish', 'f' * 64, [{'composite': 'T-02', 'binding': self.binding}], []))
        after = self.validate(state)
        self.assertEqual((before.returncode, before.stdout, before.stderr),
                         (after.returncode, after.stdout, after.stderr))

    def test_record_active_task_names_the_tree_as_its_source(self) -> None:
        self.bound_composite(branch=False, notes=('{binding}',))
        import finalization_record as module

        module.write_record(self.root, module.build_record(
            self.task.name, 'finish', 'f' * 64, [{'composite': 'T-02', 'binding': self.binding}], []))
        state = self.task / 'state.md'
        self.assertEqual('tree', self.details(state)['row_sources']['composite_bindings'])


class RecordBackedRetroactiveChecks(RecordBackedValidatorChecks):
    """Integration level: retroactive rows of a completed task are authorized through the record."""

    OTHER = 'task-other'

    def other_record(self, root: Path, decision: str | None = None, name: str | None = None) -> Path:
        import finalization_record as module

        row = dict(json.loads(self.record_of(root).read_text())['retroactive_bindings'][0],
                   task_name=name or self.OTHER)
        if decision is not None:
            row['decision'] = decision
        module.write_record(root, module.build_record(name or self.OTHER, 'finish', 'f' * 64, [], [row]))
        return module.record_path(root, name or self.OTHER)

    def journal_of(self, root: Path) -> tuple[Path, dict]:
        from finalization_archive import all_journals

        found = [(path, document) for path, document in all_journals(root)
                 if Path(document['task_original']).name == self.task.name]
        self.assertEqual(1, len(found), found)
        return found[0]

    def edit_journal(self, root: Path, change) -> None:
        path, document = self.journal_of(root)
        change(document)
        path.write_text(json.dumps(document))

    def set_revision(self, root: Path, revision: str) -> None:
        """Pin the note suffix and the record row to the same revision."""
        state = self.state_of(root)
        text = state.read_text()
        old = json.loads(self.record_of(root).read_text())['retroactive_bindings'][0]['revision']
        self.assertIn(old, text)
        state.write_text(text.replace(old, revision))
        self.edit_record(root, lambda d: d['retroactive_bindings'][0].update(revision=revision))

    def test_retro_record_row_of_a_clean_clone_is_authorized(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.passes(self.state_of(clone))

    def test_retro_decision_id_held_by_another_tasks_record_is_refused_naming_the_cause(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.passes(self.state_of(clone))
        decision = json.loads(self.record_of(clone).read_text())['retroactive_bindings'][0]['decision']
        self.other_record(clone)
        self.refused(self.state_of(clone), decision, 'another task')

    def test_retro_decision_id_held_by_another_record_is_refused_in_the_primary_checkout_too(self) -> None:
        self.finalize(retro=True)
        self.other_record(self.root)
        self.refused(self.state_of(self.root), 'another task')

    def test_retro_other_record_with_a_different_decision_does_not_block(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.other_record(clone, decision='c3' * 16)
        self.passes(self.state_of(clone))

    def test_retro_unreadable_record_of_another_task_fails_closed(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.other_record(clone)
        self.record_of(clone).with_name(self.OTHER + '.json').write_text('{ not json')
        self.refused(self.state_of(clone))

    def test_retro_commit_missing_from_the_clone_is_refused_naming_the_commit(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        missing = '0' * 40
        self.set_revision(clone, missing)
        self.refused(self.state_of(clone), missing, 'commit')

    def test_retro_base_branch_missing_from_the_clone_is_refused_naming_the_branch(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.passes(self.state_of(clone))
        self.git(clone, 'branch', '-m', 'main', 'trunk')
        self.refused(self.state_of(clone), 'base branch', 'main')

    def test_retro_journal_with_differing_retroactive_rows_is_refused_naming_both_sources(self) -> None:
        self.finalize(retro=True)
        state = self.state_of(self.root)
        self.passes(state)
        for label, change in (
                ('provenance differs', lambda d: d['retroactive_bindings'][0].update(provenance='another provenance')),
                ('digest differs', lambda d: d['retroactive_bindings'][0].update(subject_digest='sha256:' + '0' * 64)),
                ('extra row', lambda d: d['retroactive_bindings'].append(dict(d['retroactive_bindings'][0], decision='d4' * 16)))):
            with self.subTest(label):
                path, original = self.journal_of(self.root)
                self.edit_journal(self.root, change)
                self.refused(state, 'journal', 'record')
                path.write_text(json.dumps(original))
        self.passes(state)

    def test_retro_naive_synthesis_is_not_used_so_journal_rows_never_stand_in_for_the_record(self) -> None:
        """The decision rows reach the check through the evidence argument only."""
        self.finalize(retro=True)
        clone = self.clone()
        import finalization_evidence as evidence

        seen: list[dict | None] = []
        original = evidence.check_composite_bindings

        def observing(*args, **kwargs):
            seen.append(kwargs.get('evidence'))
            return original(*args, **kwargs)

        with mock.patch.object(evidence, 'check_composite_bindings', observing):
            self.details(self.state_of(clone))
        self.assertEqual(1, len(seen))
        self.assertEqual([self.record_row_decision(clone)], [row['id'] for row in seen[0]['attestations']])

    def record_row_decision(self, root: Path) -> str:
        return json.loads(self.record_of(root).read_text())['retroactive_bindings'][0]['decision']

    def test_retro_other_records_are_read_once_per_run_and_only_for_retroactive_tasks(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.other_record(clone, decision='c3' * 16)
        self.other_record(clone, decision='c4' * 16, name='task-third')
        import finalization_record as module

        with mock.patch.object(module, 'read_record', wraps=module.read_record) as reader:
            self.details(self.state_of(clone))
            self.details(self.state_of(clone))
        self.assertEqual(3, reader.call_count, 'one read of the own record and of each other record')

    def test_retro_task_without_retroactive_rows_never_reads_another_record(self) -> None:
        self.finalize()
        clone = self.clone()
        import finalization_record as module

        module.write_record(clone, module.build_record(self.OTHER, 'finish', 'f' * 64, [], []))
        with mock.patch.object(module, 'read_record', wraps=module.read_record) as reader:
            self.details(self.state_of(clone))
        self.assertEqual(1, reader.call_count)


class RecordBackedRetroactiveGuards(RecordBackedRetroactiveChecks):
    """Characterization: behavior that already holds and must keep holding; these pass before the change."""

    def test_guard_digest_derived_at_the_pinned_revision_that_differs_from_the_note_is_refused(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.passes(self.state_of(clone))
        document = json.loads(self.record_of(clone).read_text())
        digest = document['retroactive_bindings'][0]['subject_digest']
        bogus = 'sha256:' + '0' * 64
        state = self.state_of(clone)
        state.write_text(state.read_text().replace(digest.split(':', 1)[1], '0' * 64))
        self.edit_record(clone, lambda d: d['retroactive_bindings'][0].update(subject_digest=bogus))
        self.refused(state)

    def test_guard_journal_without_retroactive_rows_does_not_conflict(self) -> None:
        self.finalize(retro=True)
        self.edit_journal(self.root, lambda d: d.update(retroactive_bindings=[]))
        self.passes(self.state_of(self.root))

    def test_guard_journal_rows_differing_only_in_project_root_do_not_conflict(self) -> None:
        self.finalize(retro=True)
        self.edit_journal(self.root, lambda d: [row.update(project_root='/another/machine')
                                                for row in d['retroactive_bindings']])
        self.passes(self.state_of(self.root))

    def test_guard_decision_id_held_by_another_tasks_journal_is_refused(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.passes(self.state_of(clone))
        self.write_other_journal(clone)
        self.refused(self.state_of(clone))

    def write_other_journal(self, root: Path) -> None:
        from finalization_archive import identity, journal_path

        original = root / '.ai/tasks/todo' / self.OTHER
        key = identity(root, original)
        path = journal_path(root, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            'schema_version': 1, 'project_root': str(root), 'id': key, 'task_original': str(original),
            'task_current': str(original), 'spec_original': str(root / '.ai/specs/delivery.md'),
            'spec_current': str(root / '.ai/specs/delivery.md'), 'snapshot_path': str(path.parent / 'snapshot'),
            'repositories': [], 'actions': [],
            'authorization': {'invocation': _fixtures.HELPER.stem, 'task_path': str(original), 'cleanup': True},
            'retroactive_bindings': [{'composite': 'T-02', 'decision': self.record_row_decision(root),
                                      'subject_digest': 'sha256:' + 'e' * 64}]}))

    def test_guard_duplicate_retroactive_rows_in_the_record_are_refused(self) -> None:
        self.finalize(retro=True)
        clone = self.clone()
        self.edit_record(clone, lambda d: d['retroactive_bindings'].append(dict(d['retroactive_bindings'][0])))
        self.refused(self.state_of(clone))


HELPER = _fixtures.HELPER


class RecordExportChecks(RecordBackedRetroactiveChecks):
    """Integration level: the real export subcommand on disposable completed tasks.

    A completed task without a record is produced by running the real helper to completion
    and then removing the record it wrote; the named journal is the one the helper stored.
    The exported journal_revision is the SHA-256 of the named journal file's bytes.
    """

    def prepare_export(self, *, retro: bool = False) -> tuple[Path, bytes, dict]:
        """Complete the task, drop its record, and return the journal path, bytes and old record."""
        self.finalize(retro=retro)
        journal, _ = self.journal_of(self.root)
        old = json.loads(self.record_of(self.root).read_text())
        self.record_of(self.root).unlink()
        return journal, journal.read_bytes(), old

    def completed(self) -> Path:
        return self.root / '.ai/tasks/completed' / self.task.name

    def export(self, journal: Path | str, *, authorize: bool = True, root: Path | None = None,
               target: Path | None = None) -> tuple[int, dict]:
        command = [sys.executable, '-B', str(HELPER), 'export-record', str(target or self.completed()),
                   '--root', str(root or self.root), '--journal', str(journal)]
        if authorize:
            command.append('--authorize')
        result = subprocess.run(command, cwd='/', text=True, capture_output=True, env=self.environment())
        try:
            return result.returncode, json.loads(result.stdout)
        except ValueError:
            self.fail(f'export-record must return JSON: exit {result.returncode}: {result.stderr}: {result.stdout}')

    def assert_refused(self, outcome: tuple[int, dict], *reasons: str, check: str | None = None) -> None:
        code, response = outcome
        self.assertEqual(1, code, response)
        self.assertEqual('blocked', response['status'], response)
        text = json.dumps(response['failures'])
        for reason in reasons:
            self.assertIn(reason, text)
        if check is not None:
            self.assertIn(check, [item['check'] for item in response['failures']], response)

    def assert_nothing_written(self, root: Path | None = None) -> None:
        directory = (root or self.root) / RECORD_DIR
        self.assertEqual([], sorted(p.name for p in directory.iterdir()) if directory.is_dir() else [])

    def git_state(self) -> tuple[str, str, str]:
        return (self.git(self.repo, 'for-each-ref'), self.git(self.repo, 'ls-files', '-s'),
                self.git(self.repo, 'rev-parse', 'HEAD'))

    def test_export_writes_an_exported_record_whose_rows_equal_the_journal_and_the_notes(self) -> None:
        journal, data, old = self.prepare_export()
        tree = {str(p.relative_to(self.completed())): p.read_bytes() for p in sorted(self.completed().rglob('*')) if p.is_file()}
        code, response = self.export(journal)
        self.assertEqual((0, 'exported'), (code, response['status']), response)
        document = json.loads(self.record_of(self.root).read_text())
        self.assertEqual('exported', document['origin'])
        self.assertEqual(self.task.name, document['task_name'])
        self.assertEqual(old['composite_bindings'], document['composite_bindings'])
        self.assertEqual(old['retroactive_bindings'], document['retroactive_bindings'])
        self.assertEqual(sha(data), document['journal_revision'], 'the revision is the digest of the named journal file bytes')
        self.assertEqual(data, journal.read_bytes(), 'the journal is only read')
        self.assertEqual(tree, {str(p.relative_to(self.completed())): p.read_bytes()
                                for p in sorted(self.completed().rglob('*')) if p.is_file()})
        self.assertEqual([self.record_of(self.root).name], sorted(p.name for p in self.record_of(self.root).parent.iterdir()))

    def test_export_of_a_retroactive_task_validates_from_a_clone_without_journals(self) -> None:
        journal, _, old = self.prepare_export(retro=True)
        code, response = self.export(journal)
        self.assertEqual((0, 'exported'), (code, response['status']), response)
        document = json.loads(self.record_of(self.root).read_text())
        self.assertEqual(old['retroactive_bindings'], document['retroactive_bindings'])
        self.assertNotIn('project_root', self.record_of(self.root).read_text())
        clone = self.clone()
        self.passes(self.state_of(clone))
        self.assertEqual('record', self.details(self.state_of(clone))['row_sources']['composite_bindings'])

    def test_export_of_a_plain_task_validates_from_a_clone_without_journals(self) -> None:
        journal, _, _ = self.prepare_export()
        self.assertEqual(0, self.export(journal)[0])
        clone = self.clone()
        self.passes(self.state_of(clone))
        self.edit_tree(clone)
        self.passes(self.state_of(clone))

    def test_export_output_names_the_untracked_path_and_runs_no_git_write(self) -> None:
        journal, _, _ = self.prepare_export()
        (self.root / 'scratch.txt').write_text('unrelated local work\n')
        (self.root / '.gitignore').write_text('evidence.json\n')  # the fixture ignores the whole .ai directory
        before = self.git_state()
        code, response = self.export(journal)
        self.assertEqual((0, 'exported'), (code, response['status']), response)
        field = response['finalization_record']
        self.assertEqual({'path', 'sha256'}, set(field))
        self.assertEqual(self.record_of(self.root).resolve(), (self.root / field['path']).resolve())
        self.assertEqual(sha(self.record_of(self.root).read_bytes()), field['sha256'])
        self.assertEqual([field['path']], response['untracked_files'])
        listed = self.git(self.repo, 'status', '--porcelain', '--untracked-files=all')
        self.assertIn('?? ' + field['path'], listed.splitlines())
        self.assertEqual(before, self.git_state())
        self.assertEqual('unrelated local work\n', (self.root / 'scratch.txt').read_text())

    def test_export_second_run_with_identical_rows_is_a_no_op(self) -> None:
        journal, _, _ = self.prepare_export()
        self.assertEqual(0, self.export(journal)[0])
        before = self.record_of(self.root).read_bytes()
        code, response = self.export(journal)
        self.assertEqual((0, 'unchanged'), (code, response['status']), response)
        self.assertEqual(before, self.record_of(self.root).read_bytes())
        self.assertEqual(sha(before), response['finalization_record']['sha256'])
        self.assertEqual([], response.get('untracked_files', []))

    def test_export_keeps_an_existing_record_with_identical_rows_unchanged(self) -> None:
        journal, data, old = self.prepare_export()
        import finalization_record as module

        module.write_record(self.root, old)
        before = self.record_of(self.root).read_bytes()
        code, response = self.export(journal)
        self.assertEqual((0, 'unchanged'), (code, response['status']), response)
        self.assertEqual(before, self.record_of(self.root).read_bytes())
        self.assertEqual('finish', json.loads(before)['origin'])

    def test_export_refuses_when_an_existing_record_holds_different_rows(self) -> None:
        journal, _, _ = self.prepare_export()
        import finalization_record as module

        module.write_record(self.root, module.build_record(
            self.task.name, 'finish', 'f' * 64, [{'composite': 'T-02', 'binding': 'other'}], []))
        before = self.record_of(self.root).read_bytes()
        self.assert_refused(self.export(journal), 'immutable')
        self.assertEqual(before, self.record_of(self.root).read_bytes())

    def test_export_refuses_a_journal_of_another_task_and_writes_nothing(self) -> None:
        journal, data, _ = self.prepare_export()
        foreign = json.loads(data)
        foreign['task_original'] = str(self.root / '.ai/tasks/todo/task-other')
        copy = self.root / '.ai/foreign-journal.json'
        copy.write_text(json.dumps(foreign))
        self.assert_refused(self.export(copy), 'another task')
        self.assert_nothing_written()

    def test_export_refuses_an_incomplete_journal_and_writes_nothing(self) -> None:
        journal, _, _ = self.prepare_export()
        self.edit_journal(self.root, lambda d: d.update(complete=False))
        self.assert_refused(self.export(journal), 'not complete')
        self.assert_nothing_written()
        self.edit_journal(self.root, lambda d: d.pop('complete'))
        self.assert_refused(self.export(journal), 'not complete')
        self.assert_nothing_written()

    def test_export_refuses_a_journal_without_rows_and_writes_nothing(self) -> None:
        journal, _, _ = self.prepare_export()
        self.edit_journal(self.root, lambda d: d.update(composite_bindings=[], retroactive_bindings=[]))
        self.assert_refused(self.export(journal), 'no composite or retroactive rows')
        self.assert_nothing_written()
        self.edit_journal(self.root, lambda d: (d.pop('composite_bindings'), d.pop('retroactive_bindings')))
        self.assert_refused(self.export(journal), 'no composite or retroactive rows')
        self.assert_nothing_written()

    def test_export_requires_the_owner_authorization_flag(self) -> None:
        journal, _, _ = self.prepare_export()
        self.assert_refused(self.export(journal, authorize=False), check='authorization-required')
        self.assert_nothing_written()

    def test_export_refuses_rows_that_differ_from_the_task_notes(self) -> None:
        journal, data, _ = self.prepare_export()
        row = json.loads(data)['composite_bindings'][0]
        cases = {
            'binding differs': lambda d: d['composite_bindings'][0].update(
                binding=row['binding'].replace('subject_digest=sha256:', 'subject_digest=sha256:0', 1)),
            'row for another composite': lambda d: d['composite_bindings'][0].update(composite='T-09'),
            'duplicate rows': lambda d: d['composite_bindings'].append(dict(row)),
            'extra retroactive row': lambda d: d.update(retroactive_bindings=[
                {'composite': 'T-02', 'decision': 'b' * 32, 'subject_digest': 'sha256:' + 'c' * 64,
                 'revision': None, 'provenance': 'owner confirmed the binding', 'task_name': self.task.name}]),
        }
        for label, change in cases.items():
            with self.subTest(label):
                journal.write_bytes(data)
                self.edit_journal(self.root, change)
                self.assert_refused(self.export(journal), check='composite-incomplete')
                self.assert_nothing_written()

    def test_export_refuses_retroactive_rows_that_differ_from_the_task_notes(self) -> None:
        journal, data, _ = self.prepare_export(retro=True)
        cases = {
            'digest differs': lambda d: d['retroactive_bindings'][0].update(subject_digest='sha256:' + '0' * 64),
            'decision differs': lambda d: d['retroactive_bindings'][0].update(decision='b2' * 16),
            'row removed': lambda d: d.update(retroactive_bindings=[]),
        }
        for label, change in cases.items():
            with self.subTest(label):
                journal.write_bytes(data)
                self.edit_journal(self.root, change)
                self.assert_refused(self.export(journal), check='composite-incomplete')
                self.assert_nothing_written()

    def test_export_refuses_an_unreadable_or_missing_journal(self) -> None:
        self.prepare_export()
        broken = self.root / '.ai/broken-journal.json'
        for label, content in (('unparseable', b'{ not json'), ('empty', b''), ('not an object', b'[]')):
            with self.subTest(label):
                broken.write_bytes(content)
                self.assert_refused(self.export(broken))
                self.assert_nothing_written()
        self.assert_refused(self.export(self.root / '.ai/no-such-journal.json'))
        self.assert_refused(self.export(self.root / '.ai'))
        self.assert_nothing_written()

    def test_export_refuses_a_journal_outside_the_project_root(self) -> None:
        journal, data, _ = self.prepare_export()
        with tempfile.TemporaryDirectory(prefix='export-outside-') as outside:
            copy = Path(outside) / 'journal.json'
            copy.write_bytes(data)
            self.assert_refused(self.export(copy))
        self.assert_nothing_written()

    def test_export_refuses_a_target_that_is_not_a_completed_task(self) -> None:
        journal, _, _ = self.prepare_export()
        self.assert_refused(self.export(journal, target=self.root / '.ai/tasks/completed/task-missing'))
        self.assert_refused(self.export(journal, target=self.root / '.ai/tasks/todo/task-delivery'))
        self.assert_nothing_written()

    def test_export_never_writes_through_a_symlinked_record_directory(self) -> None:
        journal, _, _ = self.prepare_export()
        with tempfile.TemporaryDirectory(prefix='export-redirect-') as outside:
            directory = self.root / RECORD_DIR
            if directory.is_dir():
                directory.rmdir()
            directory.symlink_to(outside, target_is_directory=True)
            self.assert_refused(self.export(journal))
            self.assertEqual([], list(Path(outside).iterdir()))


REPO = SCRIPTS.parent


class RecordDocumentationChecks(unittest.TestCase):
    """Smoke level: the record is defined once in the rule, decided in an indexed record, and inventoried."""

    ADR = REPO / '.ai/adr/0049-finalization-record-trust-model.md'

    def rule(self) -> str:
        return (REPO / 'rules/contract-git-finalization.md').read_text(encoding='utf-8')

    def test_doc_rule_defines_the_record_once_under_one_heading(self) -> None:
        headings = re.findall(r'(?m)^## Finalization record\s*$', self.rule())
        self.assertEqual(len(headings), 1, 'the rule must hold exactly one record definition section')

    def test_doc_rule_section_states_path_precedence_active_task_and_export_gate(self) -> None:
        text = self.rule()
        match = re.search(r'(?ms)^## Finalization record\s*$(.*?)(?=^## |\Z)', text)
        self.assertIsNotNone(match, 'record definition section is missing')
        section = match.group(1)
        for needle in ('.ai/finalization-records/<task-name>.json', 'immutable', 'journal',
                       'retroactive', 'active', '--authorize', 'closure'):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)
        self.assertLess(section.lower().index('record'), section.lower().index('journal'))

    def test_doc_rule_section_states_the_suffix_rule_the_export_precondition_and_the_source_report(self) -> None:
        match = re.search(r'(?ms)^## Finalization record\s*$(.*?)(?=^## |\Z)', self.rule())
        self.assertIsNotNone(match, 'record definition section is missing')
        section = ' '.join(match.group(1).split())
        for needle in ('provenance=retroactive', 'completed task directory', 'rows not used by the task notes',
                       'composite_bindings', 'retroactive_decisions', 'row_sources'):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)
        self.assertIn('no persisted record exists', section)
        self.assertIn('stale', section)

    def test_doc_rule_text_carries_no_planning_identifier(self) -> None:
        text = self.rule()
        self.assertIsNone(re.search(r'\bT-\d{2}\b|\bADR-\d{4}\b|\.ai/tasks/|\bspec(?:ification)? 0\d\d\b', text))

    def test_doc_adr_exists_with_required_sections_and_is_indexed_once(self) -> None:
        self.assertTrue(self.ADR.is_file(), 'the trust-model decision record is missing')
        body = self.ADR.read_text(encoding='utf-8')
        for heading in ('Context', 'Decision', 'Alternatives', 'Consequences'):
            with self.subTest(heading=heading):
                self.assertRegex(body, r'(?mi)^##+ .*' + heading)
        index = (REPO / '.ai/adr/index.md').read_text(encoding='utf-8')
        rows = [line for line in index.splitlines() if '0049-finalization-record-trust-model.md' in line]
        self.assertEqual(len(rows), 1, 'the index must hold exactly one line for the decision record')
        self.assertRegex(rows[0], r'^\| 0049 \| .+ \| Accepted \| \d{4}-\d{2}-\d{2} \| \[')

    def test_doc_architecture_names_the_record_module_and_the_record_path(self) -> None:
        text = (REPO / '.ai/memory/architecture.md').read_text(encoding='utf-8')
        self.assertIn('scripts/finalization_record.py', text)
        self.assertIn('.ai/finalization-records/', text)

    def test_doc_architecture_inventory_matches_the_script_counts(self) -> None:
        text = (REPO / '.ai/memory/architecture.md').read_text(encoding='utf-8')
        counts = re.search(r'(\d+) shell and (\d+) Python files', text)
        self.assertIsNotNone(counts)
        actual = [len(list((REPO / 'scripts').glob(pattern))) for pattern in ('*.sh', '*.py')]
        self.assertEqual([int(value) for value in counts.groups()], actual)


def load_tests(loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None) -> unittest.TestSuite:
    """Only this suite's own classes and tests; the inherited fixture suite is not re-run."""
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromTestCase(RecordModuleChecks))
    for case in (RecordFinishChecks, RecordBackedValidatorChecks, RecordBackedRetroactiveChecks,
                 RecordBackedRetroactiveGuards, RecordExportChecks, RecordDocumentationChecks):
        for name in loader.getTestCaseNames(case):
            if name in case.__dict__:
                suite.addTest(case(name))
    return suite


if __name__ == '__main__':
    unittest.main()
