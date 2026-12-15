#!/usr/bin/env python3
"""Check release provenance and final deadline decisions with inert offline streams."""

from __future__ import annotations

import gzip
import io
from pathlib import Path
import runpy
import sys
import types
import unittest
from unittest.mock import patch


sys.dont_write_bytecode = True
fixtures = runpy.run_path(str(Path(__file__).with_name("check-codegraph-release.py")))
release = fixtures["release"]
release_fixtures = types.SimpleNamespace(**fixtures)


class SequentialBytes:
    """A read-only stream with no ability to seek or reopen the input."""

    def __init__(self, data: bytes):
        self._stream = io.BytesIO(data)

    def read(self, size: int) -> bytes:
        return self._stream.read(min(97, size))

    @property
    def consumed(self) -> int:
        return self._stream.tell()


class ReleaseSafetyTests(release_fixtures.ReleaseFixture):
    def test_inventory_authenticates_its_single_input_stream(self):
        inventory = self.api("inventory")
        select = self.api("release_for")
        # Even bytes following the tar end marker belong to the pinned transport.
        self.bundle += gzip.compress(b"\0" * 128, mtime=0)
        original = select("Linux", "x86_64")
        deadline = self.clock.monotonic() + 1
        with self.pinned_fixture():
            fixture = select("Linux", "x86_64")
            stream = SequentialBytes(self.bundle)
            entries = inventory(stream, fixture, deadline, None)
            self.assertIn("lib/dist/bin/codegraph.js", entries)
            self.assertEqual(stream.consumed, len(self.bundle))
            with self.assertRaises(release.ReleaseError) as caught:
                inventory(SequentialBytes(self.bundle), original, deadline, None)
            self.assertEqual(caught.exception.reason, "integrity-failed")
        self.assertFalse(self.marker.exists())

    def test_expiry_at_generation_reservation_prevents_publication(self):
        self.api("ensure_release")
        mkdir = Path.mkdir
        reserved = []
        deadline = self.clock.monotonic() + 1

        def finish_reservation(directory, *args, **kwargs):
            result = mkdir(directory, *args, **kwargs)
            if directory.name.startswith("generation-") and self.cache in directory.parents:
                reserved.append(directory)
                self.clock.now = deadline
            return result

        with self.pinned_fixture(), patch.object(Path, "mkdir", finish_reservation):
            self.reason("timeout", deadline=deadline)
        self.assertEqual(len(reserved), 1)
        self.assertFalse(any(self.cache.rglob("codegraph")))
        self.assertFalse(self.marker.exists())

    def test_expiry_at_end_of_reuse_verification_returns_timeout(self):
        verify = self.api("verify_tree")
        with self.pinned_fixture():
            exe = self.provision()
            downloaded = list(self.calls)
            deadline = self.clock.monotonic() + 1
            verified = []

            def finish_verification(root, entries, budget):
                verify(root, entries, budget)
                verified.append(root)
                self.clock.now = deadline

            with patch.object(release, "verify_tree", finish_verification):
                self.reason("timeout", deadline=deadline, allow_download=False)
            self.assertEqual(verified, [exe.parent.parent])
            self.assertEqual(self.calls, downloaded)
            self.assertEqual(exe.read_bytes(), self.files["bin/codegraph"])
            self.assertFalse(self.marker.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
