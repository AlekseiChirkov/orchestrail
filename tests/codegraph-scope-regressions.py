#!/usr/bin/env python3
"""Check source classification against current working-tree entries and response limits."""

import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = runpy.run_path(str(ROOT / "scripts/check-codegraph-scope.py"))
scope = FIXTURE["scope_module"]
declaration = FIXTURE["declaration"]


class SourceScopeRegressions(unittest.TestCase):
    def setUp(self):
        self.case = FIXTURE["SourceScopeTests"]()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def test_tracked_link_replaced_by_regular_working_tree_source(self):
        case = self.case
        case.init_git()
        case.write("visible.py")
        name = case.root / "module.py"
        case.write("note.txt")
        name.symlink_to("note.txt")
        case.git("add", "--", "module.py")
        case.write(".gitignore", "module.py\n")
        case.snapshot(declaration("git"))
        self.assertEqual(case.projected(), {"visible.py": b"pass\n"})
        name.unlink()
        case.write("module.py", "current = True\n")
        case.snapshot(declaration("git"))
        self.assertEqual(case.projected(), {"visible.py": b"pass\n", "module.py": b"current = True\n"})

    def test_track_case_alias_only_when_the_filesystem_resolves_it(self):
        case = self.case
        case.init_git()
        case.git("config", "core.ignorecase", "true")
        original = case.write("Package/Item.py", "original = True\n")
        case.git("add", "--", "Package/Item.py")
        case.write("visible.py")
        case.write(".gitignore", "package/\n")
        alternate = case.root / "package/item.py"
        if alternate.exists() and alternate.samefile(original):
            original.rename(original.parent / "item.py")
            original.parent.rename(case.root / "package")
            expected = {"package/item.py": b"original = True\n"}
        else:
            case.write("package/item.py", "distinct = True\n")
            expected = {"Package/Item.py": b"original = True\n"}
        case.snapshot(declaration("git"))
        self.assertEqual(case.projected(), {**expected, "visible.py": b"pass\n"})

    def test_final_control_identity_is_excluded_before_any_source_read(self):
        case = self.case
        marker = case.write("candidate.py", "")
        case.write("child/.gitignore", "# ordinary fixture policy\n")
        case.write("visible.py")
        marker_id = scope.identity(marker.stat())
        get_control = scope.Controls.get
        read_source = scope.source_bytes
        classified = []

        def classify(controls, path, **kwargs):
            data = get_control(controls, path, **kwargs)
            if path == case.root / "child/.gitignore":
                controls.control_files.add(marker_id)
                classified.append(marker_id)
            return data

        def authorized_source(root_fd, relative, observed, controls):
            self.assertNotEqual(relative, "candidate.py", "source read requested for a final control identity")
            return read_source(root_fd, relative, observed, controls)

        # Supply an in-memory classification when enumeration reaches its child.
        # The empty candidate has no file aliases and the guard precedes any read.
        with patch.object(scope.Controls, "get", classify), patch.object(scope, "source_bytes", authorized_source):
            case.snapshot(declaration())
        self.assertEqual(classified, [marker_id])
        self.assertEqual(case.projected(), {"visible.py": b"pass\n"})

    def test_root_preflight_fits_complete_largest_empty_record(self):
        def size(path):
            record = {"version": 1, "root": str(path), "status": "unavailable",
                      "reason": "index-unavailable", "matches": []}
            return len(json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode() + b"\n")

        prefix = "/project/"
        needed = 8192 - size(prefix)
        escaped, rest = divmod(needed, 6)
        fitting = Path(prefix + "\x01" * escaped + "a" * rest)
        oversized = Path(str(fitting) + "b")
        self.assertEqual((size(fitting), size(oversized)), (8192, 8193))
        # Physical pathname limits vary by filesystem. Exercise only the byte
        # preflight here, with canonicalization and directory existence supplied.
        with patch.object(Path, "resolve", autospec=True, side_effect=lambda path, **kwargs: path), \
                patch.object(Path, "is_dir", return_value=True):
            self.assertEqual(scope.physical_root(fitting), fitting)
            with self.assertRaises(scope.ScopeError) as caught:
                scope.physical_root(oversized)
        self.assertEqual(caught.exception.reason, "invalid-root")


if __name__ == "__main__":
    unittest.main(verbosity=2)
