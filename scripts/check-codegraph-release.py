#!/usr/bin/env python3
"""Exercise release selection and provisioning against disposable offline bundles."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gzip
import hashlib
import importlib
import importlib.util
import io
import os
from pathlib import Path
import select
import shlex
import signal
import stat
import sys
import tarfile
import tempfile
import threading
import unittest
from unittest.mock import patch


sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
release = (importlib.import_module("codegraph_release")
           if importlib.util.find_spec("codegraph_release") else None)
BASE_URL = "https://github.com/colbymchenry/codegraph/releases/download/v1.6.7"
PLATFORMS = {
    ("Darwin", "arm64"): ("darwin-arm64", "76ed0835ec605ee7c3542325c33af358e53f75db9280eae1eea6636f62f7542e"),
    ("Darwin", "x86_64"): ("darwin-x64", "7948dfea4a74d63bfb68c700091de89dbd372e76c47ba9ce56fecb021afa430e"),
    ("Linux", "aarch64"): ("linux-arm64", "bc1628a1c1aed58db08976fcbf7f297c9a166b6a112c09ca08c588549c4e4dec"),
    ("Linux", "x86_64"): ("linux-x64", "55910bef8053997c5ffd0224e87d6543a498f0ad7ac320458fb33df662217a16"),
}


def archive(platform, files, extra=()):
    """Build the upstream Unix directory layout, with deterministic archive headers."""
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as tar:
        root = f"codegraph-{platform}"
        for name, data in files.items():
            member = tarfile.TarInfo(f"{root}/{name}")
            member.size = len(data)
            member.mode = 0o755 if name in {"node", "bin/codegraph"} else 0o644
            tar.addfile(member, io.BytesIO(data))
        for member in extra:
            tar.addfile(member)
    return gzip.compress(stream.getvalue(), mtime=0)


# Wall time only bounds harness deadlocks. Product deadlines use the manual clock.
WATCHDOG = 15


class ManualClock:
    def __init__(self):
        self.now = 100.0
        self.on_sleep = None

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        if self.on_sleep is not None:
            self.on_sleep()
        self.now += seconds


class ReleaseFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.cache = self.root / "private"
        self.marker = self.root / "executed"
        script = f"#!/bin/sh\nprintf 'ran' >> {shlex.quote(str(self.marker))}\n".encode()
        self.files = {
            "bin/codegraph": script,
            "node": script,
            "lib/dist/bin/codegraph.js": b"// fixture CLI\n",
            "lib/package.json": b'{"name":"@colbymchenry/codegraph","version":"1.6.7"}',
            "lib/node_modules/example/package.json": b'{"name":"example"}',
        }
        self.platform = "linux-x64"
        self.bundle = archive(self.platform, self.files)
        self.calls = []
        self.clock = ManualClock()
        if release is not None:
            self.enterContext(patch.object(release, "time", self.clock))

    def api(self, name):
        value = getattr(release, name, None)
        self.assertTrue(callable(value), f"release API must provide {name}")
        return value

    def download(self, url, deadline):
        self.calls.append(url)
        self.assertGreater(deadline, self.clock.monotonic())
        return io.BytesIO(self.bundle)

    def provision(self, *, host=("Linux", "x86_64"), fetch=None, deadline=None,
                  allow_download=True, cache=None):
        ensure = self.api("ensure_release")
        return ensure(self.cache if cache is None else cache, system=host[0], machine=host[1],
                      deadline=self.clock.monotonic() + 5 if deadline is None else deadline,
                      allow_download=allow_download, fetch=self.download if fetch is None else fetch)

    @contextmanager
    def pinned_fixture(self):
        self.api("ensure_release")
        digest = hashlib.sha256(self.bundle).hexdigest()
        with patch.dict(release.PINNED_SHA256, {self.platform: digest}):
            yield

    def reason(self, expected, **kwargs):
        error_type = self.api("ReleaseError")
        with self.assertRaises(error_type) as caught:
            self.provision(**kwargs)
        self.assertEqual(caught.exception.reason, expected)


class ReleaseTests(ReleaseFixture):
    def test_official_identity(self):
        select = self.api("release_for")
        for host, (platform, digest) in PLATFORMS.items():
            with self.subTest(host=host):
                spec = select(*host)
                self.assertEqual(spec.version, "1.6.7")
                self.assertEqual(spec.url, f"{BASE_URL}/codegraph-{platform}.tar.gz")
                self.assertEqual(spec.sha256, digest)

    def test_private_install_and_offline_reuse(self):
        for host, (self.platform, _) in PLATFORMS.items():
            with self.subTest(host=host):
                link = tarfile.TarInfo(f"codegraph-{self.platform}/lib/node_modules/.bin/example")
                link.type = tarfile.SYMTYPE
                link.linkname = "../example/package.json"
                self.bundle = archive(self.platform, self.files, [link])
                with self.pinned_fixture():
                    exe = self.provision(host=host)
                    self.assertTrue(exe.resolve().is_relative_to(self.cache))
                    self.assertEqual(exe.name, "codegraph")
                    for name, data in self.files.items():
                        path = exe.parent.parent / name
                        self.assertEqual(path.read_bytes(), data)
                        self.assertEqual(path.stat().st_uid, os.getuid())
                    self.assertTrue(os.access(exe, os.X_OK))
                    self.assertTrue(os.access(exe.parent.parent / "node", os.X_OK))
                    for directory in (self.cache, *self.cache.rglob("*")):
                        if directory.is_dir():
                            self.assertEqual(stat.S_IMODE(directory.stat().st_mode) & 0o077, 0)
                    self.assertEqual(self.provision(host=host, allow_download=False), exe)
        self.assertEqual(self.calls, [f"{BASE_URL}/codegraph-{p}.tar.gz" for p, _ in PLATFORMS.values()])

    def test_digest_and_installed_runtime_integrity(self):
        with self.pinned_fixture():
            original = self.bundle
            self.bundle = b"different bytes"
            self.reason("integrity-failed")
            self.assertFalse(self.marker.exists())
            self.assertFalse(any(self.cache.rglob("codegraph")))
            self.bundle = original
            exe = self.provision()
            for name in ("node", "lib/dist/bin/codegraph.js", "lib/node_modules/example/package.json"):
                with self.subTest(name=name):
                    path = exe.parent.parent / name
                    mode = stat.S_IMODE(path.stat().st_mode)
                    path.chmod(mode | stat.S_IWUSR)
                    path.write_bytes(b"altered fixture bytes")
                    self.reason("integrity-failed", allow_download=False)
                    self.assertFalse(self.marker.exists())
                    path.write_bytes(self.files[name])
                    path.chmod(mode)

    def test_malformed_bundle_members(self):
        prefix = f"codegraph-{self.platform}"
        alias = tarfile.TarInfo(f"{prefix}/fixture-alias")
        alias.type = tarfile.SYMTYPE
        alias.linkname = "../outside"
        hard = tarfile.TarInfo(f"{prefix}/fixture-hardlink")
        hard.type = tarfile.LNKTYPE
        hard.linkname = "../outside"
        fifo = tarfile.TarInfo(f"{prefix}/fixture-pipe")
        fifo.type = tarfile.FIFOTYPE
        cases = {
            "absent runtime": ({k: v for k, v in self.files.items() if k != "node"}, ()),
            "duplicate": (self.files, [tarfile.TarInfo(f"{prefix}/node")]),
            "ambiguous parent": (self.files, [tarfile.TarInfo(f"{prefix}/lib/../empty")]),
            "absolute member": (self.files, [tarfile.TarInfo(str(self.root / "absolute-member"))]),
            "escaping symlink": (self.files, [alias]),
            "escaping hardlink": (self.files, [hard]),
            "special entry": (self.files, [fifo]),
        }
        for label, (files, extra) in cases.items():
            with self.subTest(label=label):
                self.bundle = archive(self.platform, files, extra)
                with self.pinned_fixture():
                    self.reason("integrity-failed")
                self.assertFalse(self.marker.exists())
                self.assertFalse((self.root / "absolute-member").exists())
                self.assertFalse(any(self.cache.rglob("codegraph")))

    def test_compressed_and_expanded_size_bounds(self):
        with self.pinned_fixture():
            limits = {
                "MAX_DOWNLOAD_BYTES": len(self.bundle) - 1,
                "MAX_UNPACKED_BYTES": sum(map(len, self.files.values())) - 1,
            }
            for limit, value in limits.items():
                with self.subTest(limit=limit), patch.object(release, limit, value):
                    self.reason("integrity-failed")
                    self.assertFalse(any(self.cache.rglob("codegraph")))
                    self.assertFalse(self.marker.exists())
            self.assertTrue(self.provision().is_file())

    def test_unsupported_denied_and_offline(self):
        self.reason("cli-unavailable", host=("OtherOS", "mips"))
        self.reason("permission-denied", allow_download=False)
        self.assertFalse(self.calls)
        for error, expected in ((PermissionError(), "permission-denied"),
                                (ConnectionError(), "cli-unavailable"),
                                (TimeoutError(), "timeout")):
            with self.subTest(expected=expected):
                def unavailable(url, deadline):
                    raise error
                self.reason(expected, fetch=unavailable)
        self.assertFalse(self.marker.exists())

    def test_foreign_cache_and_denied_write(self):
        self.api("ensure_release")
        foreign = self.root / "foreign"
        foreign.mkdir()
        sentinel = foreign / "unrelated"
        sentinel.write_bytes(b"preserve")
        self.cache.symlink_to(foreign, target_is_directory=True)
        with self.pinned_fixture():
            self.reason("permission-denied")
            self.assertEqual(list(foreign.iterdir()), [sentinel])
            self.assertEqual(sentinel.read_bytes(), b"preserve")
            if os.geteuid() != 0:
                foreign.chmod(0o500)
                try:
                    self.reason("permission-denied", cache=foreign / "cannot-create")
                finally:
                    foreign.chmod(0o700)
        self.assertFalse(self.marker.exists())

    def test_deadline_before_and_during_download(self):
        with self.pinned_fixture():
            self.reason("timeout", deadline=self.clock.monotonic() - 1)
            self.assertFalse(self.calls)
            def late(url, deadline):
                self.clock.now = deadline
                return io.BytesIO(self.bundle)
            self.reason("timeout", fetch=late, deadline=self.clock.monotonic() + 0.1)
            self.assertFalse(any(self.cache.rglob("codegraph")))
            self.assertFalse(self.marker.exists())
            self.assertTrue(self.provision().is_file())

    def test_contended_writer_and_waiter_reuse(self):
        entered = threading.Event()
        release_writer = threading.Event()
        waiter_contended = threading.Event()
        published = threading.Event()

        def paused(url, deadline):
            stream = self.download(url, deadline)
            entered.set()
            self.assertTrue(release_writer.wait(WATCHDOG), "test writer missing release signal")
            return stream

        def wait_for_publication():
            waiter_contended.set()
            self.assertTrue(published.wait(WATCHDOG), "test waiter missing publication signal")

        with self.pinned_fixture(), ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.provision, fetch=paused)
            try:
                self.assertTrue(entered.wait(WATCHDOG), "writer did not reach fetch")
                start = self.clock.monotonic()
                self.reason("busy", deadline=start + 0.15)
                self.assertAlmostEqual(self.clock.monotonic() - start, 0.15)
                self.assertLess(self.clock.monotonic() - start, 1.5)
                self.assertFalse(any(self.cache.rglob("codegraph")))
                self.clock.on_sleep = wait_for_publication
                second = pool.submit(self.provision)
                self.assertTrue(waiter_contended.wait(WATCHDOG), "second caller did not wait for the writer")
                release_writer.set()
                installed = first.result(timeout=WATCHDOG)
            finally:
                release_writer.set()
                published.set()
            self.assertEqual(installed, second.result(timeout=WATCHDOG))
            self.assertEqual(len(self.calls), 1)

    def test_interrupted_writer_can_retry(self):
        with self.pinned_fixture():
            ready_read, ready_write = os.pipe()
            hold_read, hold_write = os.pipe()

            def blocked(url, deadline):
                os.write(ready_write, b"R")
                os.read(hold_read, 1)
                raise AssertionError("writer unexpectedly resumed")

            child = os.fork()
            if child == 0:
                try:
                    os.close(ready_read)
                    os.close(hold_write)
                    self.provision(fetch=blocked)
                finally:
                    os._exit(1)
            os.close(ready_write)
            os.close(hold_read)
            try:
                readable, _, _ = select.select([ready_read], [], [], WATCHDOG)
                self.assertTrue(readable, "writer did not signal readiness")
                self.assertEqual(os.read(ready_read, 1), b"R")
            finally:
                os.kill(child, signal.SIGKILL)
                os.waitpid(child, 0)
                os.close(ready_read)
                os.close(hold_write)
            self.assertFalse(any(self.cache.rglob("codegraph")))
            self.assertTrue(self.provision().is_file())
            self.assertEqual(len(self.calls), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
