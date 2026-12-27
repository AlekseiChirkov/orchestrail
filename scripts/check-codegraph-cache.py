#!/usr/bin/env python3
"""Exercise private generation publication with small, offline projects and writers."""

import fcntl
import importlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from delivery_locks import SessionLocks
from delivery_state import Blocked, WriterLease

cache = (importlib.import_module("codegraph_cache")
         if importlib.util.find_spec("codegraph_cache") else None)
RELEASE = "a" * 64
SOURCE = "answer = 42\n"
INDEX = Path(".codegraph") / "codegraph.db"


def scope(kind, **changes):
    policy = dict(version=1, root_kind=kind, allow=None, exclude=[], external_controls=[])
    policy.update(changes)
    return json.dumps(policy).encode()


def contents(directory):
    """Observe writes, replacements and child creation without relying on atime."""
    return {p.relative_to(directory): (p.stat().st_ino, p.stat().st_mode, p.stat().st_mtime_ns,
                                       p.read_bytes() if p.is_file() else None)
            for p in [directory, *directory.rglob("*")]}


def wait_for(path, seconds=10):
    deadline = time.monotonic() + seconds
    while not path.exists():
        if time.monotonic() >= deadline:
            raise AssertionError(f"timed out waiting for {path.name}")
        time.sleep(0.01)


def write_index(projection):
    target = projection / INDEX
    target.parent.mkdir(exist_ok=True)
    target.write_bytes((projection / "source.py").read_bytes())


def toy_writer(base, projection):
    # The documented writing process holds its observation lock from the first
    # private write through its last. The test releases its gate on every exit.
    with (base / "activity").open("a") as activity:
        fcntl.flock(activity, fcntl.LOCK_EX)
        target = projection / INDEX
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(b"partial")
        pending = base / "writer-starting"
        pending.write_text(str(projection))
        pending.rename(base / "writer-started")
        wait_for(base / "release-writer", 15)
        write_index(projection)


def writer_active(base):
    with (base / "activity").open("r") as activity:
        try:
            fcntl.flock(activity, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False


def worker(base, kind, label, behavior, parent_fd):
    def build(projection, run):
        with (base / "builds").open("a") as builds:
            builds.write(str(projection) + "\n")
        if behavior == "pause":
            run([sys.executable, "-I", str(Path(__file__).resolve()), "--toy",
                 str(base), str(projection)])
        else:
            write_index(projection)

    (base / (label + "-entered")).touch()
    result = cache.ensure_index(base / "project", scope(kind), base / "cache", RELEASE, build,
                                deadline=time.monotonic() + 12, parent_lease_fd=parent_fd)
    (base / (label + "-result")).write_text(str(result))


class PrivateCacheTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(callable(getattr(cache, "ensure_index", None)),
                        "missing private generation operation ensure_index")
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        self.source = self.root / "source.py"
        self.source.write_text(SOURCE)
        self.store = self.base / "cache"
        self.store.mkdir(mode=0o700)
        home = self.base / "home"
        home.mkdir()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(HOME=str(home), XDG_CONFIG_HOME=str(home / "config"), GIT_CONFIG_NOSYSTEM="1",
                   GIT_ATTR_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.kind = "explicit-non-git"
        self.builds = []

    def init_git(self):
        subprocess.run(["git", "init", "--quiet", "--template=", str(self.root)], check=True,
                       timeout=5)
        self.kind = "git"
        return self.root / ".git"

    def build(self, projection, run):
        self.assertTrue(projection.is_relative_to(self.store))
        self.builds.append(projection)
        write_index(projection)

    def ensure(self, *, root=None, policy=None, release=RELEASE, build=None, seconds=5, fd=None):
        return cache.ensure_index(root or self.root, policy or scope(self.kind), self.store, release,
                                  build or self.build, deadline=time.monotonic() + seconds,
                                  parent_lease_fd=fd)

    def refused(self, expected, **kwargs):
        with self.assertRaises(cache.CacheError) as caught:
            self.ensure(**kwargs)
        self.assertEqual(caught.exception.reason, expected)

    def start(self, label, behavior, fd=None):
        args = [sys.executable, "-I", str(Path(__file__).resolve()), "--worker", str(self.base),
                self.kind, label, behavior, str(fd) if fd is not None else "none"]
        proc = subprocess.Popen(args, pass_fds=() if fd is None else (fd,))
        def cleanup():
            (self.base / "release-writer").touch()
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
        self.addCleanup(cleanup)
        return proc

    def result(self, process, label):
        self.assertEqual(process.wait(timeout=15), 0)
        return Path((self.base / (label + "-result")).read_text())

    def test_same_root_contenders_share_one_publication(self):
        first = self.start("first", "pause")
        wait_for(self.base / "writer-started")
        before = contents(self.store)
        self.refused("busy", seconds=0.4)
        self.assertEqual(contents(self.store), before)
        second = self.start("second", "normal")
        wait_for(self.base / "second-entered")
        (self.base / "release-writer").touch()
        published = self.result(first, "first")
        self.assertEqual(self.result(second, "second"), published)
        self.assertEqual((published / INDEX).read_text(), SOURCE)
        self.assertEqual((self.base / "builds").read_text().splitlines(), [str(published)])

    def test_git_lease_blocks_writes_and_allows_its_verified_child(self):
        common = self.init_git()
        original_git = {path.relative_to(common) for path in common.rglob("*")}
        with WriterLease(common) as parent:
            before = contents(self.store)
            self.refused("busy", seconds=0.4)
            self.assertEqual(contents(self.store), before)
            other = self.base / "other-common"
            other.mkdir()
            with WriterLease(other) as unrelated:
                self.refused("busy", seconds=0.4, fd=unrelated.descriptor)
            self.assertEqual(contents(self.store), before)
            # Even a descriptor of the legacy exclusive holder cannot grant access.
            self.refused("busy", seconds=0.4, fd=parent.descriptor)
            with self.assertRaises(Blocked), WriterLease(common):
                self.fail("the scoped child released its parent's git lease")
        with WriterLease(common):
            pass
        self.assertEqual({p.name for p in self.root.iterdir()}, {".git", "source.py"})
        self.assertEqual({path.relative_to(common) for path in common.rglob("*")} - original_git,
                         {Path("orchestrail-delivery"), Path("orchestrail-delivery/lock")})
        self.assertEqual({p.name for p in (common / "orchestrail-delivery").iterdir()}, {"lock"})

    def test_linked_builds_share_the_gate_with_sessions(self):
        common = self.init_git()
        linked = self.base / "linked"
        git = ["git", "-C", str(self.root), "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
        subprocess.run([*git, "add", "source.py"], check=True, timeout=5)
        subprocess.run([*git, "commit", "-qm", "fixture"], check=True, timeout=5)
        subprocess.run([*git, "worktree", "add", "-q", "--detach", str(linked)], check=True, timeout=5)
        with SessionLocks([(self.root, common)]), SessionLocks([(linked, common)]):
            first = self.start("first", "pause")
            wait_for(self.base / "writer-started", 3)
            self.refused("busy", seconds=0.4)
            other = self.ensure(root=linked, policy=scope("git", external_controls=[str(common)]), fd=-1)
            self.assertEqual((other / INDEX).read_text(), SOURCE)
            (self.base / "release-writer").touch()
            self.assertNotEqual(self.result(first, "first"), other)

    def test_root_replacement_with_identical_sources_gets_new_projection(self):
        initial = self.ensure()
        inode = self.root.stat().st_ino
        (self.root / "ignored.txt").touch()
        self.assertEqual(self.ensure(), initial)
        (self.root / "ignored.txt").unlink()
        self.source.unlink()
        self.root.rmdir()
        self.root.mkdir()
        # Filesystems with immediate inode reuse exercise identical (dev, ino)
        # here. Try a bounded number of allocations on other filesystems.
        for _ in range(32):
            if self.root.stat().st_ino == inode:
                break
            self.root.rmdir()
            self.root.mkdir()
        self.source.write_text(SOURCE)
        replacement = self.ensure()
        self.assertNotEqual(replacement, initial)
        self.assertEqual((replacement / INDEX).read_text(), SOURCE)
        self.assertEqual(self.ensure(), replacement)
        self.assertEqual(self.builds, [initial, replacement])

    def test_collision_preserves_foreign_entry_and_sibling(self):
        first = self.ensure()
        sibling = self.base / "sibling"
        sibling.mkdir()
        (sibling / "source.py").write_text("sibling = True\n")
        second = self.ensure(root=sibling)
        common = Path(os.path.commonpath([first, second]))
        entry = common / first.relative_to(common).parts[0]
        entry.rename(self.base / "saved-entry")
        entry.mkdir(mode=0o700)
        (entry / "owner-note").write_bytes(b"belongs to another fixture")
        before = contents(self.store)
        self.refused("index-unavailable")
        self.assertEqual(contents(self.store), before)
        self.assertEqual(self.ensure(root=sibling), second)
        self.assertEqual(self.builds, [first, second])

    def test_release_scope_and_source_changes_invalidate_reuse(self):
        initial = self.ensure()
        newer = "b" * 64
        revised = scope(self.kind, exclude=["unused.py"])
        upgraded = self.ensure(release=newer)
        narrowed = self.ensure(release=newer, policy=revised)
        self.source.write_text("answer = 7\n")
        def incomplete(projection, run):
            write_index(projection)
            raise cache.CacheError("index-unavailable")
        self.refused("index-unavailable", release=newer, policy=revised, build=incomplete)
        ready = self.ensure(release=newer, policy=revised)
        self.assertEqual((ready / INDEX).read_text(), "answer = 7\n")
        self.assertEqual(self.ensure(release=newer, policy=revised), ready)
        self.assertEqual(self.builds, [initial, upgraded, narrowed, ready])
        self.assertEqual(len(set(self.builds)), 4)

    def test_cancelled_wrapper_preserves_writer_ownership_until_recovery(self):
        common = self.init_git()
        wrapper = self.start("wrapper", "pause")
        wait_for(self.base / "writer-started")
        partial = Path((self.base / "writer-started").read_text())
        self.assertTrue(partial.is_relative_to(self.store))
        self.assertEqual((partial / INDEX).read_bytes(), b"partial")
        wrapper.kill()
        wrapper.wait(timeout=5)
        if writer_active(self.base):
            # A supervisor may stop the writer on cancellation. If it survives,
            # both Git delivery and another index build must still exclude it.
            try:
                with WriterLease(common):
                    self.assertFalse(writer_active(self.base))
            except Blocked:
                pass
        before = contents(self.store)
        try:
            recovered = self.ensure(seconds=0.7)
        except cache.CacheError as error:
            self.assertEqual(error.reason, "busy")
            self.assertEqual(contents(self.store), before)
            self.assertEqual(self.builds, [])
            (self.base / "release-writer").touch()
            recovered = self.ensure(seconds=6)
        self.assertFalse(writer_active(self.base))
        self.assertFalse((self.base / "wrapper-result").exists())
        self.assertEqual(self.builds, [recovered])
        self.assertEqual((recovered / INDEX).read_text(), SOURCE)
        self.assertEqual(self.ensure(), recovered)
        with WriterLease(common):
            pass

    def test_read_only_reuse_does_not_write_or_take_git_lease(self):
        common = self.init_git()
        published = self.ensure()
        with WriterLease(common):
            before = contents(self.store)
            def forbid_build(*args):
                self.fail("the provider ran for an unchanged eligible snapshot")
            self.assertEqual(self.ensure(build=forbid_build, seconds=1), published)
            self.assertEqual(contents(self.store), before)
            self.assertEqual((published / INDEX).read_text(), SOURCE)
        self.assertEqual(self.builds, [published])

    @unittest.skipUnless(sys.platform == "darwin", "Darwin process observation")
    def test_provider_completes_when_python_omits_waitid(self) -> None:
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, write_fd)
        self.addCleanup(os.close, read_fd)
        fixture = "print('provider fixture complete')"
        with patch.object(os, "waitid", None, create=True):
            stdout, stderr = cache.supervise(
                [sys.executable, "-IB", "-c", fixture],
                dict(os.environ), time.monotonic() + 8, 1024, read_fd,
            )
        self.assertEqual((bytes(stdout), bytes(stderr)), (b"provider fixture complete\n", b""))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        directory, kind, label, behavior, fd = sys.argv[2:]
        worker(Path(directory), kind, label, behavior, None if fd == "none" else int(fd))
    elif sys.argv[1:2] == ["--toy"]:
        toy_writer(*(Path(arg) for arg in sys.argv[2:]))
    else:
        unittest.main(verbosity=2)
