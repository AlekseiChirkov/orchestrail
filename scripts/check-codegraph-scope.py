#!/usr/bin/env python3
"""Exercise source admission with private, offline worktrees and projections."""

import errno
import importlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
scope_module = (importlib.import_module("codegraph_scope")
                if importlib.util.find_spec("codegraph_scope") else None)


def declaration(kind="explicit-non-git", **fields):
    record = {"version": 1, "root_kind": kind, "allow": None,
              "exclude": [], "external_controls": []}
    record.update(fields)
    return json.dumps(record).encode("utf-8")


class SourceScopeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        home = self.base / "home"
        home.mkdir()
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("GIT_")}
        environment.update(HOME=str(home), XDG_CONFIG_HOME=str(home / "config"),
                           GIT_CONFIG_NOSYSTEM="1",
                           GIT_ATTR_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
        self.enterContext(patch.dict(os.environ, environment, clear=True))
        self.targets = self.base / "projections"
        self.targets.mkdir(mode=0o700)
        self.projections = 0

    def write(self, name, contents="pass\n", root=None):
        path = (root or self.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        return path

    def git(self, *args, root=None):
        return subprocess.run(
            ["git", "-C", str(root or self.root), *args], check=True,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
        ).stdout.strip()

    def init_git(self):
        self.git("init", "--quiet", "--template=")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")

    def snapshot(self, scope, root=None):
        function = getattr(scope_module, "build_snapshot", None)
        self.assertTrue(callable(function), "missing public source-scope operation build_snapshot")
        self.projections += 1
        self.destination = self.targets / str(self.projections)
        self.destination.mkdir(mode=0o700)
        return function(root or self.root, scope, self.destination)

    def refused(self, reason, scope, root=None):
        # Assert the public entry point first so absence is an executable failure.
        self.assertTrue(callable(getattr(scope_module, "build_snapshot", None)),
                        "missing public source-scope operation build_snapshot")
        with self.assertRaises(scope_module.ScopeError) as caught:
            self.snapshot(scope, root)
        self.assertEqual(caught.exception.reason, reason)

    def projected(self):
        files = {}
        for path in self.destination.rglob("*"):
            self.assertFalse(path.is_symlink(), path)
            if path.is_file():
                files[path.relative_to(self.destination).as_posix()] = path.read_bytes()
        return files

    def watch_reads(self, paths):
        # Backdating atime below mtime makes even a relatime mount report a read.
        # This observes reads by native Git children as well as by Python.
        probe = self.write("atime-probe", root=self.base)
        stamp = 1_000_000_000
        os.utime(probe, ns=(stamp, 2 * stamp))
        probe.read_bytes()
        self.assertNotEqual(probe.stat().st_atime_ns, stamp,
                            "read observation requires an atime-enabled temporary filesystem")
        for path in paths:
            os.utime(path, ns=(stamp, 2 * stamp))
        return {path: path.stat().st_atime_ns for path in paths}

    def assert_unread(self, watched):
        self.assertEqual({path: path.stat().st_atime_ns for path in watched}, watched)

    def test_git_selection_uses_current_bytes_and_intersects_exclusions(self):
        self.init_git()
        tracked = self.write("tracked.py", "old = True\n")
        project_denied = self.write("generated.py")
        self.git("add", "--", "tracked.py", "generated.py")
        tracked.write_text("current = True\n", encoding="utf-8")
        self.write("new.py", "new = True\n")
        self.write(".gitignore", "tracked.py\nignored.py\n!node_modules/\n")
        self.write("codegraph.json", json.dumps({"exclude": ["generated.py"],
                   "include": ["ignored.py"], "languages": {".odd": "python"}}))
        omitted = [project_denied, self.write("ignored.py"), self.write("denied.py"),
                   self.write("node_modules/library.py"), self.write("source.odd"),
                   self.write(".codegraph/index.db", "unmanaged")]
        nested = self.root / "nested"
        nested.mkdir()
        self.git("init", "--quiet", "--template=", root=nested)
        omitted.append(self.write("nested/inner.py"))
        outside = self.write("outside/external.py", root=self.base)
        (self.root / "alias.py").symlink_to(outside)
        (self.root / "alias-dir").symlink_to(outside.parent, target_is_directory=True)
        watched = self.watch_reads([*omitted, outside])
        self.snapshot(declaration("git", exclude=["denied.py"]))
        self.assert_unread(watched)
        self.assertEqual(self.projected(), {"tracked.py": b"current = True\n", "new.py": b"new = True\n"})
        self.assertEqual((self.root / ".codegraph/index.db").read_bytes(), b"unmanaged")

    def test_non_git_ignore_rules_and_whole_component_prefixes(self):
        self.write(".gitignore", "*.generated.py\n")
        self.write("src/.gitignore", "/local.py\n!keep.generated.py\n")
        admitted = ["src/keep.generated.py", "src/sub/local.py", "src/privateer/item.py"]
        excluded = ["src/local.py", "src/sub/drop.generated.py", "src/private/item.py", "src2/item.py"]
        for name in admitted:
            self.write(name)
        watched = self.watch_reads([self.write(name) for name in excluded])
        self.snapshot(declaration(allow=["src"], exclude=["src/private"]))
        self.assert_unread(watched)
        self.assertEqual(self.projected(), dict.fromkeys(admitted, b"pass\n"))

    def test_malformed_or_missing_scope_prevents_source_reads(self):
        watched = self.watch_reads([self.write("source.py")])
        invalid = [b"", b"[]", b"{}", b"\xff", declaration(version=True), declaration(version=2),
                   declaration(extra=True), declaration(root_kind="other"),
                   declaration(allow="src"), declaration(allow=["../src"]),
                   declaration(exclude=["/src"]), declaration(exclude=["a//b"]),
                   declaration(external_controls=["relative"]), declaration(external_controls=[str(self.base)])]
        for raw in invalid:
            with self.subTest(scope=raw):
                self.refused("scope-unverified", raw)
                self.assert_unread(watched)

    def test_root_kind_empty_selection_and_encoding(self):
        watched = self.watch_reads([self.write("source.py")])
        self.refused("invalid-root", declaration("git"))
        self.refused("unsupported-input", declaration(allow=[]))
        self.refused("invalid-root", declaration(), root=self.base / os.fsdecode(b"root-\xff"))
        self.assert_unread(watched)
        invalid_name = "source-" + os.fsdecode(b"\xff") + ".py"
        unknown = {}
        try:
            byte_path = self.write(invalid_name)
        except OSError as error:
            # APFS does not admit this directory entry. The invalid-root call above
            # still exercises byte-path rejection on that filesystem.
            if error.errno not in {errno.EILSEQ, errno.EINVAL, errno.EPERM}:
                raise
        else:
            unknown = self.watch_reads([byte_path])
        alias = self.base / "non-git-alias"
        alias.symlink_to(self.root, target_is_directory=True)
        result = self.snapshot(declaration(), root=alias)
        self.assertEqual(Path(result.root), self.root)
        self.assertEqual(self.projected(), {"source.py": b"pass\n"})
        self.assert_unread(unknown)
        self.init_git()
        self.write("sub/child.py")
        self.refused("invalid-root", declaration("git"), root=self.root / "sub")

    def test_local_policy_refusals_occur_before_source_reads(self):
        self.init_git()
        source = self.write("source.py")
        outside = self.write("external-policy", "*.py\n", root=self.base)
        for name in [".gitignore", "codegraph.json"]:
            policy = self.write(name, "{}" if name.endswith("json") else "*.generated.py\n")
            watched = self.watch_reads([source, policy])
            self.refused("scope-unverified", declaration("git", exclude=[name]))
            self.assert_unread(watched)
            policy.unlink()
            policy.symlink_to(outside)
            watched = self.watch_reads([outside, source])
            self.refused("scope-unverified", declaration("git"))
            self.assert_unread(watched)
            policy.unlink()
        for contents in ["{", '{"exclude": "one.py"}']:
            self.write("codegraph.json", contents)
            watched = self.watch_reads([source])
            self.refused("scope-unverified", declaration("git"))
            self.assert_unread(watched)

    def test_os_denial_cannot_be_overridden_by_a_scope_declaration(self):
        policy = self.write("codegraph.json", '{"exclude": ["ignored.py"]}')
        source = self.write("ignored.py")
        watched = self.watch_reads([source])
        policy.chmod(0)
        self.addCleanup(policy.chmod, 0o600)
        if os.access(policy, os.R_OK):
            # A privileged test process can bypass mode bits. Exercise an explicit
            # policy denial in that case, and still require a functioning retry.
            raw = declaration(exclude=["codegraph.json"])
        else:
            raw = declaration()
        self.refused("scope-unverified", raw)
        self.assert_unread(watched)
        policy.chmod(0o600)
        self.write("allowed.py")
        self.snapshot(declaration())
        self.assert_unread(watched)
        self.assertEqual(self.projected(), {"allowed.py": b"pass\n"})

    def test_external_git_excludes_require_individual_authority(self):
        self.init_git()
        self.write("visible.py")
        omitted = self.write("ignored.py")
        policy = self.write("external.ignore", "ignored.py\n", root=self.base)
        self.git("config", "core.excludesFile", str(policy))
        watched = self.watch_reads([policy, omitted])
        self.refused("scope-unverified", declaration("git"))
        self.assert_unread(watched)
        self.snapshot(declaration("git", external_controls=[str(policy)]))
        self.assert_unread({omitted: watched[omitted]})
        self.assertEqual(self.projected(), {"visible.py": b"pass\n"})

    def linked_worktree(self):
        self.init_git()
        self.write("source.py")
        self.git("add", "--", "source.py")
        self.git("commit", "--quiet", "-m", "fixture")
        linked = self.base / "linked"
        self.git("worktree", "add", "--quiet", "--detach", str(linked))
        return linked

    def test_linked_common_exclude_refused_before_git_reads_it(self):
        linked = self.linked_worktree()
        common = self.root / ".git"
        policy = self.write("info/exclude", "ignored.py\n", root=common)
        ignored = self.write("ignored.py", root=linked)
        controls = [str(path) for path in common.rglob("*") if path.is_file() and path != policy]
        watched = self.watch_reads([policy, ignored])
        self.refused("scope-unverified", declaration("git", external_controls=controls), root=linked)
        self.assert_unread(watched)
        self.snapshot(declaration("git", external_controls=[*controls, str(policy)]), root=linked)
        self.assert_unread({ignored: watched[ignored]})
        self.assertEqual(self.projected(), {"source.py": b"pass\n"})

    def test_physical_identities_linked_worktree_and_root_alias(self):
        linked = self.linked_worktree()
        self.write("source.py", "linked = True\n", root=linked)
        sibling = self.base / "sibling"
        self.git("worktree", "add", "--quiet", "--detach", str(sibling))
        raw = declaration("git", external_controls=[str(self.root / ".git")])
        main = self.snapshot(raw, root=sibling)
        self.assertEqual(Path(main.root), sibling)
        self.assertEqual(self.projected(), {"source.py": b"pass\n"})
        second = self.snapshot(raw, root=linked)
        self.assertEqual(self.projected(), {"source.py": b"linked = True\n"})
        self.assertNotEqual(main.root_identity, second.root_identity)
        alias = self.base / "project-alias"
        alias.symlink_to(linked, target_is_directory=True)
        again = self.snapshot(raw, root=alias)
        self.assertEqual(Path(again.root), linked)
        self.assertEqual(again.root_identity, second.root_identity)
        self.assertEqual(again.snapshot_id, second.snapshot_id)
        self.assertEqual(self.projected(), {"source.py": b"linked = True\n"})

    def test_snapshot_tracks_changes_and_detects_root_replacement(self):
        source = self.write("one.py")
        raw = declaration()
        original = self.snapshot(raw)
        source.write_text("edited = 1\n", encoding="utf-8")
        self.assertEqual(self.projected(), {"one.py": b"pass\n"})
        edited = self.snapshot(raw)
        self.assertNotEqual(original.snapshot_id, edited.snapshot_id)
        self.write("two.py")
        added = self.snapshot(raw)
        self.assertNotEqual(added.snapshot_id, edited.snapshot_id)
        narrowed = self.snapshot(declaration(exclude=["two.py"]))
        self.assertNotEqual(narrowed.snapshot_id, added.snapshot_id)
        self.assertEqual(self.projected(), {"one.py": b"edited = 1\n"})
        (self.root / "two.py").unlink()
        after_removal = self.snapshot(raw)
        self.assertEqual(edited.snapshot_id, after_removal.snapshot_id)
        self.root.rename(self.base / "former")
        self.root.mkdir()
        self.write("one.py", "edited = 1\n")
        replaced = self.snapshot(raw)
        self.assertNotEqual(replaced.root_identity, original.root_identity)
        self.assertEqual(self.projected(), {"one.py": b"edited = 1\n"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
