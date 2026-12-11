#!/usr/bin/env python3
"""Check physical directory aliases and repairs of attributable index generations."""

from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = runpy.run_path(str(ROOT / "scripts/check-codegraph-cache.py"))
INDEX = FIXTURE["INDEX"]
cache = FIXTURE["cache"]


class CacheRegressions(unittest.TestCase):
    def setUp(self):
        self.case = FIXTURE["PrivateCacheTests"]()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def recover(self):
        try:
            return self.case.ensure()
        except cache.CacheError as error:
            self.fail(f"expected an owned index to recover, got {error.reason}")

    def test_equivalent_root_spellings_share_one_external_publication(self):
        case = self.case
        alternate = case.base / case.root.name.upper()
        first = case.ensure()
        if not alternate.exists():
            # On a case-sensitive filesystem, distinct names can be distinct
            # source roots. A real filesystem alias must still reuse the index.
            alternate.symlink_to(case.root, target_is_directory=True)
        self.assertTrue(alternate.samefile(case.root))
        self.assertEqual(case.ensure(root=alternate), first)
        self.assertEqual(case.builds, [first])

    def test_cache_location_validates_existing_ancestors_without_writes(self):
        case = self.case
        preflight = getattr(cache, "cache_location", None)
        self.assertTrue(callable(preflight), "missing read-only cache location preflight")
        external = case.base / "External"
        external.mkdir()
        outside = case.base / "EXTERNAL"
        inside = case.base / case.root.name.upper()
        # On case-sensitive filesystems exercise ordinary canonical paths.
        if not outside.exists():
            outside = external
        if not inside.exists():
            inside = case.root
        with patch("os.mkdir", side_effect=AssertionError("preflight requested a directory write")):
            self.assertEqual(preflight(case.root, outside / "new" / "cache"),
                             external / "new" / "cache")
            with self.assertRaises(cache.CacheError) as denied:
                preflight(case.root, inside / "unused" / "cache")
            self.assertEqual(denied.exception.reason, "index-unavailable")
        self.assertFalse((external / "new").exists())
        self.assertFalse((case.root / "unused").exists())

    def test_missing_owned_generation_recovers_and_distinct_directory_is_preserved(self):
        case = self.case
        first = case.ensure()
        backup = case.base / "saved-generation"
        first.rename(backup)
        before = FIXTURE["contents"](backup)
        recovered = self.recover()
        self.assertNotEqual(recovered, first)
        self.assertEqual((recovered / INDEX).read_text(), FIXTURE["SOURCE"])
        self.assertEqual(FIXTURE["contents"](backup), before)
        self.assertEqual(case.ensure(), recovered)
        recovered.rename(case.base / "saved-recovery")
        recovered.mkdir(mode=0o700)
        (recovered / "fixture-note").write_text("separately owned directory")
        before = FIXTURE["contents"](case.store)
        case.refused("index-unavailable")
        self.assertEqual(FIXTURE["contents"](case.store), before)
        self.assertEqual(case.builds, [first, recovered])

    def test_missing_database_rebuilds_and_keeps_existing_source(self):
        case = self.case
        first = case.ensure()
        (first / INDEX).unlink()
        before = FIXTURE["contents"](first)
        recovered = self.recover()
        self.assertNotEqual(recovered, first)
        self.assertEqual((recovered / INDEX).read_text(), FIXTURE["SOURCE"])
        self.assertEqual(FIXTURE["contents"](first), before)
        self.assertEqual(case.ensure(), recovered)
        self.assertEqual(case.builds, [first, recovered])

    def test_damaged_database_rebuilds_without_overwriting_old_bytes(self):
        case = self.case
        first = case.ensure()
        (first / INDEX).write_bytes(b"incomplete fixture database")
        before = FIXTURE["contents"](first)
        recovered = self.recover()
        self.assertNotEqual(recovered, first)
        self.assertEqual((recovered / INDEX).read_text(), FIXTURE["SOURCE"])
        self.assertEqual(FIXTURE["contents"](first), before)
        self.assertEqual(case.ensure(), recovered)
        self.assertEqual(case.builds, [first, recovered])


if __name__ == "__main__":
    unittest.main(verbosity=2)
