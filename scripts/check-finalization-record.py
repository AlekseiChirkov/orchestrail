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
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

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
        phase = load('phase_finalize_under_test', 'phase-finalize.py')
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
        phase = load('phase_finalize_rows', 'phase-finalize.py')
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


def load_tests(loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None) -> unittest.TestSuite:
    """Only this suite's own classes and tests; the inherited fixture suite is not re-run."""
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromTestCase(RecordModuleChecks))
    for name in loader.getTestCaseNames(RecordFinishChecks):
        if name in RecordFinishChecks.__dict__:
            suite.addTest(RecordFinishChecks(name))
    return suite


if __name__ == '__main__':
    unittest.main()
