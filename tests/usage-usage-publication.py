#!/usr/bin/env python3
"""Offline checks for immutable, provenance-authorized usage publication."""
import copy
import hashlib
import importlib.util
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import stat
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import atomic_filesystem


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contract = load('publication_contract', ROOT / 'scripts/usage_telemetry_contract.py')
fixtures = load('publication_fixtures', ROOT / 'tests/usage-observation-bundle-schema.py')
publication_path = ROOT / 'scripts/usage_telemetry_publication.py'
publication = load('usage_telemetry_publication', publication_path) if publication_path.exists() else None

SCOPE = {'owner_kind': 'run', 'owner_id': 'sha256:' + '3' * 64,
         'attribution_quality': 'unknown'}


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'log'
        self.root.mkdir(mode=0o700)
        self.lifecycle = self.root / 'runs' / 'run' / 'metadata.json'
        self.lifecycle.parent.mkdir(parents=True)
        self.lifecycle.write_bytes(b'{"seq":7,"last_epoch":15,"duration":4}')
        self.original = self.lifecycle.read_bytes()
        self.bundle = fixtures.bundle()
        self.expected = contract.canonical_bytes(self.bundle)
        self.digest = hashlib.sha256(self.expected).hexdigest()
        # The caller is responsible for establishing the selected profile and
        # source provenance independently. A trusted verifier compares against
        # the locally established bundle, not a claim within the bundle itself.
        expected = copy.deepcopy(self.bundle)
        self.authorize = lambda candidate, scope: candidate == expected and scope == SCOPE

    def publish(self, bundle=None, *, mode='on', scope=SCOPE, authorize='default'):
        if publication is None:
            return None
        if authorize == 'default':
            authorize = self.authorize
        return publication.publish_usage(self.bundle if bundle is None else bundle,
            root=self.root, mode=mode, scope=scope, authorize=authorize)

    @property
    def artifact(self):
        return self.root / 'usage' / 'v1' / (self.digest + '.json')

    def assert_lifecycle_intact(self):
        self.assertEqual(self.lifecycle.read_bytes(), self.original)

    def test_authorized_bundle_is_installed_and_only_then_receipted(self):
        receipt = self.publish()
        self.assertIsInstance(receipt, dict)
        self.assertEqual(contract.validate_usage_receipt(receipt), receipt)
        self.assertEqual(receipt['bundle_sha256'], self.digest)
        self.assertEqual(receipt['scope'], SCOPE)
        self.assertFalse(receipt['duplicate'])
        self.assertEqual(self.artifact.read_bytes(), self.expected)
        self.assertEqual(list(self.artifact.parent.iterdir()), [self.artifact])
        self.assertEqual(stat.S_IMODE(self.artifact.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.artifact.parent.stat().st_mode), 0o700)
        self.assert_lifecycle_intact()

    def test_disabled_or_unregistered_never_publishes_or_authorizes(self):
        for mode, scope in [(None, SCOPE), ('off', SCOPE), ('invalid', SCOPE), ('on', None)]:
            with self.subTest(mode=mode, scope=scope):
                self.assertIsNone(self.publish(mode=mode, scope=scope,
                    authorize=lambda *_: self.fail('disabled publication consulted provenance')))
                self.assertFalse((self.root / 'usage').exists())
                self.assert_lifecycle_intact()

    def test_missing_untrusted_or_mismatched_provenance_rejected_before_writes(self):
        for verifier in (None, True, False, lambda *_: False):
            with self.subTest(verifier=verifier):
                with self.assertRaises(ValueError):
                    self.publish(authorize=verifier)
                self.assertFalse((self.root / 'usage').exists())
        for field in ('project_id', 'source_id', 'provider_scope', 'evidence'):
            changed = copy.deepcopy(self.bundle)
            if field == 'project_id':
                changed['project_id'] = 'sha256:' + '1' * 64
            elif field == 'source_id':
                changed['sources'][0]['source_id'] = 'sha256:' + '2' * 64
            elif field == 'provider_scope':
                changed['observations'][0]['provider_scope'] = 'sha256:' + '3' * 64
            else:
                changed['observations'][0]['measurements']['input_uncached']['evidence'] = '4' * 64
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.publish(changed)
            self.assertFalse((self.root / 'usage').exists())
        self.assert_lifecycle_intact()

    def test_schema_size_and_privacy_checks_happen_before_any_write(self):
        for change in ({'schema_version': 2},
                       {'raw_content': 'PRIVATE_PAYLOAD_SENTINEL'}):
            with self.subTest(field=next(iter(change))):
                with self.assertRaises(ValueError) as error:
                    self.publish(self.bundle | change, authorize=lambda *_: True)
                self.assertNotIn('PRIVATE_PAYLOAD_SENTINEL', str(error.exception))
                self.assertFalse((self.root / 'usage').exists())
        validation_globals = publication.validate_usage_bundle.__globals__
        self.assertEqual(validation_globals['BUNDLE_LIMIT'], 32 * 1024 * 1024)
        with patch.dict(validation_globals, BUNDLE_LIMIT=len(self.expected) - 1):
            with self.assertRaisesRegex(ValueError, 'bundle exceeds byte limit'):
                self.publish(authorize=lambda *_: True)
        self.assertFalse((self.root / 'usage').exists())
        self.assert_lifecycle_intact()

    def test_exact_duplicate_and_concurrent_attempts_install_one_file(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            receipts = list(pool.map(lambda _: self.publish(), range(16)))
        self.assertTrue(all(isinstance(item, dict) for item in receipts))
        self.assertEqual(sum(not item['duplicate'] for item in receipts), 1)
        self.assertEqual(sum(item['duplicate'] for item in receipts), 15)
        self.assertEqual([p.name for p in self.artifact.parent.glob('*.json')], [self.artifact.name])
        self.assertEqual(self.artifact.read_bytes(), self.expected)
        self.assert_lifecycle_intact()

    def test_corrupt_or_symlink_existing_address_never_overwritten(self):
        self.artifact.parent.mkdir(parents=True)
        outside = Path(self.tmp.name) / 'private-target'
        outside.write_bytes(self.expected)
        for malicious in ('corrupt', 'symlink'):
            with self.subTest(malicious=malicious):
                if self.artifact.exists() or self.artifact.is_symlink():
                    self.artifact.unlink()
                if malicious == 'corrupt':
                    self.artifact.write_bytes(b'bad')
                else:
                    self.artifact.symlink_to(outside)
                with self.assertRaises((ValueError, OSError)):
                    self.publish()
                self.assertEqual(outside.read_bytes(), self.expected)
                if malicious == 'corrupt':
                    self.assertEqual(self.artifact.read_bytes(), b'bad')
                else:
                    self.assertTrue(self.artifact.is_symlink())
        self.assert_lifecycle_intact()

    def test_symlinked_usage_directory_is_rejected(self):
        outside = Path(self.tmp.name) / 'private-directory'
        outside.mkdir()
        (self.root / 'usage').symlink_to(outside, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            self.publish()
        self.assertEqual(list(outside.iterdir()), [])
        self.assert_lifecycle_intact()

    def test_authorize_error_does_not_disclose_private_evidence(self):
        def reject(*_):
            raise RuntimeError('PRIVATE_SOURCE_PATH_AND_PAYLOAD')
        with self.assertRaises(ValueError) as error:
            self.publish(authorize=reject)
        self.assertNotIn('PRIVATE_SOURCE_PATH_AND_PAYLOAD', str(error.exception))
        self.assertFalse((self.root / 'usage').exists())
        self.assert_lifecycle_intact()

    def test_existing_external_hardlink_is_not_accepted(self):
        self.artifact.parent.mkdir(parents=True)
        outside = Path(self.tmp.name) / 'external-file'
        outside.write_bytes(self.expected)
        os.link(outside, self.artifact)
        with self.assertRaises((ValueError, OSError)):
            self.publish()
        self.assertEqual(outside.read_bytes(), self.expected)
        self.assertEqual(self.artifact.read_bytes(), self.expected)
        self.assert_lifecycle_intact()

    def test_concurrent_duplicate_does_not_conflict_with_writer_cleanup(self):
        installed = threading.Event()
        duplicate_read = threading.Event()
        writer_done = threading.Event()
        original_install, original_read = publication._install, os.read

        def synchronized_install(*args, **kwargs):
            result = original_install(*args, **kwargs)
            installed.set()
            if not duplicate_read.wait(3):
                raise AssertionError('duplicate did not reach visible file')
            return result

        def synchronized_read(fd, count):
            data = original_read(fd, count)
            if threading.current_thread().name == 'duplicate' and installed.is_set():
                duplicate_read.set()
                if not writer_done.wait(3):
                    raise AssertionError('writer did not finish')
            return data

        results = []
        errors = []
        def run_writer():
            try:
                results.append(self.publish())
            except Exception as error:
                errors.append(error)
            finally:
                writer_done.set()

        def run_duplicate():
            try:
                results.append(self.publish())
            except Exception as error:
                errors.append(error)

        with patch.object(publication, '_install', synchronized_install), patch.object(os, 'read', synchronized_read):
            writer = threading.Thread(target=run_writer, name='writer')
            writer.start()
            installed.wait(0.3)
            duplicate = threading.Thread(target=run_duplicate, name='duplicate')
            duplicate.start()
            writer.join(5)
            duplicate.join(5)
        self.assertFalse(writer.is_alive())
        self.assertFalse(duplicate.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(sum(not result['duplicate'] for result in results), 1)
        self.assertEqual(self.artifact.read_bytes(), self.expected)
        self.assert_lifecycle_intact()

    def test_substituted_temporary_name_cannot_enter_shared_store(self):
        external = Path(self.tmp.name) / 'external-private-file'
        external.write_bytes(self.expected)
        install = publication._install

        def substitute(*args):
            # Named staging files are attacker-replaceable after they are closed.
            # An unnamed staging descriptor has no path for this substitution.
            if len(args) == 3 and isinstance(args[1], str):
                directory, temporary, _ = args
                os.unlink(temporary, dir_fd=directory)
                os.symlink(external, temporary, dir_fd=directory)
            return install(*args)

        with patch.object(publication, '_install', substitute):
            try:
                receipt = self.publish()
            except (ValueError, OSError):
                receipt = None
        self.assertFalse(self.artifact.is_symlink())
        self.assertEqual(external.read_bytes(), self.expected)
        if receipt is not None:
            self.assertEqual(self.artifact.read_bytes(), self.expected)
        self.assert_lifecycle_intact()

    def test_staged_data_has_no_path_when_installation_begins(self):
        install = publication._install

        def check_stage(descriptor, directory, name):
            self.assertEqual(os.fstat(descriptor).st_nlink, 0)
            self.assertEqual(os.listdir(directory), [])
            return install(descriptor, directory, name)

        with patch.object(publication, '_install', check_stage):
            self.assertFalse(self.publish()['duplicate'])

    @unittest.skipUnless(sys.platform == 'darwin', 'Darwin clone destination requirements')
    def test_unprotected_directory_refuses_publication_before_staging(self):
        self.artifact.parent.mkdir(parents=True)
        self.artifact.parent.chmod(0o777)
        with self.assertRaises(PermissionError):
            self.publish()
        self.assertEqual(list(self.artifact.parent.iterdir()), [])

    def test_foreign_temporary_collision_is_never_deleted_or_modified(self):
        self.artifact.parent.mkdir(parents=True)
        foreign = self.artifact.parent / ('.usage-' + 'a' * 32 + '.tmp')
        foreign.write_bytes(b'foreign private data')
        with patch.object(atomic_filesystem.secrets, 'token_hex', return_value='a' * 32):
            try:
                self.publish()
            except (ValueError, OSError):
                pass
        self.assertEqual(foreign.read_bytes(), b'foreign private data')
        self.assert_lifecycle_intact()

    def test_atomic_install_unavailable_fails_closed_without_receipt(self):
        with patch.object(publication, '_install', side_effect=OSError('unsupported atomic installation')):
            with self.assertRaises(OSError):
                self.publish()
        self.assertEqual(list(self.artifact.parent.iterdir()), [])
        self.assert_lifecycle_intact()


if __name__ == '__main__':
    unittest.main()
