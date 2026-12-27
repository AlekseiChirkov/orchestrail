#!/usr/bin/env python3
"""Exercise session locks between real processes in disposable repositories."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from threading import Timer
from time import monotonic, sleep
from typing import Any
import unittest

from delivery_state import Blocked, Lease, bind, record_digest, recover


SCRIPTS = Path(__file__).resolve().parent
SESSION = SCRIPTS / "delivery-session.py"
EARLIER_REVISION = "26651210d3775e3d1c3a5fafcda0f6bc3f842bf3"
ORIGIN = "https://github.com/example/delivery.git"
SPEC = ".ai/specs/change.md"
ARCHIVED = ".ai/specs/completed/change.md"
OTHER = ".ai/specs/other.md"
HOLDER_FIELDS = {"type", "pid", "spec", "worktree", "started_at"}
UNKNOWN = "unknown"
LIMIT = 30


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class LockFixture(unittest.TestCase):
    """One repository with two linked worktrees that all start at the target tip."""

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.main = self.repository("main")
        self.common = self.main / ".git"
        self.tip = self.git(self.main, "rev-parse", "HEAD")
        self.linked = self.worktree("linked")
        self.spare = self.worktree("spare")
        self.locks = self.common / "orchestrail-locks"
        self.records = self.common / "orchestrail-delivery"
        self.gate = self.records / "lock"

    def git(self, root: Path, *arguments: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(root), *arguments], text=True, stderr=subprocess.PIPE).strip()

    def repository(self, name: str) -> Path:
        root = self.base / name
        root.mkdir()
        self.git(root, "init", "-q", "-b", "main")
        self.git(root, "config", "user.name", "Lock Test")
        self.git(root, "config", "user.email", "locks@example.invalid")
        for relative in (SPEC, OTHER):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# Example\n\n## Goal\nDeliver.\n\n## Acceptance Criteria\n- Pass.\n")
        self.git(root, "add", "--", SPEC, OTHER)
        self.git(root, "commit", "-qm", "Add fixture files")
        self.git(root, "remote", "add", "origin", ORIGIN)
        self.git(root, "branch", "dev")
        self.git(root, "update-ref", "refs/remotes/origin/dev", "HEAD")
        self.git(root, "branch", "--set-upstream-to=origin/dev", "dev")
        return root

    def worktree(self, name: str) -> Path:
        path = self.base / name
        self.git(self.main, "worktree", "add", "-q", "-b", f"fixture-{name}", str(path))
        return path

    def delivery(self, root: Path, spec: str = SPEC, *extra: str) -> list[str]:
        return ["--root", str(root), "--spec", spec, "--base", "dev", "--origin", ORIGIN,
                "--target-tip", self.tip, "--repository-id", "12", *extra]

    @staticmethod
    def standalone(root: Path, *extra: str) -> list[str]:
        return ["--standalone", "--root", str(root), *extra]

    def run_session(self, arguments: list[str], *, script: Path = SESSION, lines: str = "",
                    ) -> tuple[int, list[dict[str, Any]]]:
        """Run a session to its end and return its status and replies."""
        result = subprocess.run([sys.executable, "-B", str(script), *arguments], input=lines,
                                text=True, capture_output=True, timeout=LIMIT)
        self.assertTrue(result.stdout, f"the session gave no reply: {result.stderr}")
        return result.returncode, [json.loads(line) for line in result.stdout.splitlines()]

    @contextmanager
    def open_session(self, arguments: list[str], *, script: Path = SESSION) -> Iterator[subprocess.Popen[str]]:
        """Keep a session process open; its first reply must report success."""
        with subprocess.Popen([sys.executable, "-B", str(script), *arguments], text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            watchdog = Timer(LIMIT, process.kill)
            watchdog.start()
            try:
                line = process.stdout.readline()
                if not line:
                    process.kill()
                    self.fail(f"the session did not open: {process.stderr.read()}")
                self.assertTrue(json.loads(line)["ok"], line)
                yield process
                if process.poll() is None:
                    process.stdin.close()
                    self.assertEqual(process.wait(timeout=LIMIT), 0)
            finally:
                watchdog.cancel()
                if process.poll() is None:
                    process.kill()

    def opens(self, arguments: list[str], *, script: Path = SESSION) -> None:
        status, replies = self.run_session(arguments, script=script)
        self.assertEqual((status, replies[0]["ok"]), (0, True), replies)

    def refused(self, arguments: list[str], code: str) -> dict[str, Any]:
        """Expect a non-zero exit with one refusal and return it."""
        status, replies = self.run_session(arguments)
        self.assertEqual((status, len(replies), replies[0]["ok"]), (1, 1, False), replies)
        self.assertEqual(replies[0].get("code"), code, replies[0])
        return replies[0]

    def assert_holder(self, reply: dict[str, Any], kind: str, pid: int, spec: str | None, worktree: Path) -> None:
        """The holder object and the message both name every field."""
        holder = reply["holder"]
        self.assertEqual(set(holder), HOLDER_FIELDS)
        self.assertEqual((holder["type"], holder["pid"], holder["spec"], holder["worktree"]),
                         (kind, pid, spec, str(worktree)))
        started = datetime.fromisoformat(holder["started_at"].replace("Z", "+00:00"))
        self.assertEqual(started.utcoffset(), timezone.utc.utcoffset(None))
        self.assertLess(abs((datetime.now(timezone.utc) - started).total_seconds()), 2 * LIMIT)
        for value in (kind, str(pid), "none" if spec is None else spec, str(worktree), holder["started_at"]):
            self.assertIn(value, reply["error"])

    def lock_file(self, kind: str, key: str) -> Path:
        return self.locks / f"{kind}-{digest(key)}.lock"

    def lock_module(self) -> Any:
        self.assertIsNotNone(importlib.util.find_spec("delivery_locks"), "the lock module is missing")
        return importlib.import_module("delivery_locks")


class SessionLockTests(LockFixture):
    """Which sessions exclude each other, and what a refused one is told."""

    def test_a_second_session_for_one_specification_gets_spec_busy_and_the_holder(self) -> None:
        contenders = {
            "another worktree": self.delivery(self.linked),
            "the same worktree": self.delivery(self.main),
            "a standalone writer": self.standalone(self.linked, "--spec", SPEC),
            "the archive alias": self.standalone(self.linked, "--spec", ARCHIVED),
        }
        with self.open_session(self.delivery(self.main)) as holder:
            for label, arguments in contenders.items():
                with self.subTest(contender=label):
                    reply = self.refused(arguments, "spec-busy")
                    self.assert_holder(reply, "spec", holder.pid, SPEC, self.main)
            self.assertIsNone(holder.poll())
        self.opens(self.standalone(self.linked, "--spec", SPEC))

    def test_a_second_session_in_one_worktree_gets_worktree_busy_and_the_holder(self) -> None:
        contenders = {
            "another specification": self.delivery(self.linked, OTHER),
            "a standalone writer": self.standalone(self.linked),
            "a subdirectory": self.standalone(self.linked / ".ai"),
        }
        with self.open_session(self.delivery(self.linked)) as holder:
            for label, arguments in contenders.items():
                with self.subTest(contender=label):
                    reply = self.refused(arguments, "worktree-busy")
                    self.assert_holder(reply, "worktree", holder.pid, SPEC, self.linked)
            self.assertIsNone(holder.poll())
        self.opens(self.standalone(self.linked))

    def test_a_standalone_holder_is_described_without_a_specification(self) -> None:
        with self.open_session(self.standalone(self.main)) as holder:
            reply = self.refused(self.delivery(self.main), "worktree-busy")
            self.assert_holder(reply, "worktree", holder.pid, None, self.main)

    def test_every_delivery_mode_takes_the_worktree_lock(self) -> None:
        self.opens(self.delivery(self.main))
        key = bind(self.main, SPEC, "dev", ORIGIN, self.tip, repository_id=12).key
        modes = {
            "start": self.delivery(self.main, OTHER),
            "resume": self.delivery(self.main, SPEC, "--resume"),
            "recovery": self.delivery(self.main, SPEC, "--recover", key),
            "policy": self.delivery(self.main, SPEC, "--resume", "--reconcile-testing-policy"),
        }
        with self.open_session(self.standalone(self.main)):
            for label, arguments in modes.items():
                with self.subTest(mode=label):
                    self.refused(arguments, "worktree-busy")

    def test_sessions_for_different_specifications_in_different_worktrees_are_open_together(self) -> None:
        with (self.open_session(self.delivery(self.main)),
              self.open_session(self.delivery(self.linked, OTHER)),
              self.open_session(self.standalone(self.spare)) as third):
            third.stdin.write('{"action":"unknown"}\n')
            third.stdin.flush()
            self.assertFalse(json.loads(third.stdout.readline())["ok"])

    def test_a_writer_cannot_name_a_path_outside_the_project_records(self) -> None:
        alias = self.main / ".ai/specs/alias.md"
        alias.symlink_to(self.main / SPEC)
        for value in ("source.md", ".ai/specs", "../outside.md", str(self.linked / SPEC), str(alias)):
            with self.subTest(value=value):
                status, replies = self.run_session(self.standalone(self.main, "--spec", value))
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
        self.assertFalse(self.locks.exists())
        self.opens(self.standalone(self.main, "--spec", str(self.main / ".ai/specs/planned.md")))

    def test_a_path_spelled_unlike_its_directory_entry_is_refused(self) -> None:
        if not (self.main / ".ai/specs/CHANGE.md").exists():
            self.skipTest("this volume is case-sensitive: another spelling names another file")
        (self.main / ".ai/specs/completed").mkdir()
        respelled = ".ai/specs/CHANGE.md"
        contenders = {
            "a delivery": self.delivery(self.main, respelled),
            "a standalone writer": self.standalone(self.main, "--spec", respelled),
            "an absolute path": self.standalone(self.main, "--spec", str(self.main / respelled)),
            "a directory of a planned file": self.standalone(self.main, "--spec", ".ai/specs/Completed/planned.md"),
        }
        for label, arguments in contenders.items():
            with self.subTest(contender=label):
                status, replies = self.run_session(arguments)
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                self.assertIn("spelling", replies[0]["error"])
        self.assertFalse(self.locks.exists())
        self.opens(self.standalone(self.main, "--spec", ".ai/specs/PLANNED.md"))
        self.opens(self.delivery(self.main))

    def test_files_whose_names_differ_only_in_case_are_separate_specifications(self) -> None:
        respelled = ".ai/specs/CHANGE.md"
        if (self.main / respelled).exists():
            self.skipTest("this volume ignores case: both spellings name one file")
        (self.linked / respelled).write_bytes((self.linked / SPEC).read_bytes())
        with self.open_session(self.standalone(self.main, "--spec", SPEC)):
            self.opens(self.standalone(self.linked, "--spec", respelled))
            self.opens(self.delivery(self.linked, respelled))

    def test_a_killed_holder_frees_every_lock_for_the_next_session(self) -> None:
        with self.open_session(self.delivery(self.main)) as holder:
            self.refused(self.delivery(self.linked), "spec-busy")
            holder.kill()
            holder.wait(timeout=LIMIT)
        self.opens(self.standalone(self.linked, "--spec", SPEC))
        self.opens(self.standalone(self.main))


class LockFileTests(LockFixture):
    """The files behind the locks and the descriptions in them."""

    def test_lock_files_are_private_describe_the_holder_and_stay_after_release(self) -> None:
        files = {"spec": self.lock_file("spec", SPEC), "worktree": self.lock_file("worktree", str(self.linked))}
        arguments = self.standalone(self.linked, "--spec", ARCHIVED)
        with self.open_session(arguments) as holder:
            self.assertTrue(self.locks.is_dir(), "the session created no lock directory")
            self.assertEqual(stat.S_IMODE(self.locks.stat().st_mode), 0o700)
            self.assertEqual({path.name for path in self.locks.iterdir()}, {path.name for path in files.values()})
            for kind, path in files.items():
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
                description = json.loads(path.read_text())
                self.assertEqual(set(description), HOLDER_FIELDS)
                self.assertEqual(
                    (description["type"], description["pid"], description["spec"], description["worktree"]),
                    (kind, holder.pid, SPEC, str(self.linked)))
        before = {path: path.stat().st_ino for path in files.values()}
        self.opens(arguments)
        self.assertEqual({path: path.stat().st_ino for path in files.values()}, before)

    def test_a_refusal_leaves_the_lock_file_of_the_holder_untouched(self) -> None:
        with self.open_session(self.delivery(self.main)):
            path = self.lock_file("spec", SPEC)
            self.assertTrue(path.is_file(), "the session created no specification lock")
            before = path.read_bytes(), path.stat().st_ino, path.stat().st_mtime_ns
            self.refused(self.delivery(self.linked), "spec-busy")
            self.assertEqual((path.read_bytes(), path.stat().st_ino, path.stat().st_mtime_ns), before)

    def test_an_unusable_holder_description_is_unknown_and_does_not_free_the_lock(self) -> None:
        with subprocess.Popen([sys.executable, "-c", ""]) as finished:
            finished.wait(timeout=LIMIT)
        described = {"type": "worktree", "pid": finished.pid, "spec": SPEC, "worktree": str(self.main),
                     "started_at": "2026-01-01T00:00:00Z"}
        contents = {
            "empty": b"", "not JSON": b"{broken", "not an object": b"[]", "not UTF-8": b"\xff\xfe",
            "a process that ended": json.dumps(described).encode(),
            "a wrong PID type": json.dumps({**described, "pid": "1"}).encode(),
        }
        with self.open_session(self.standalone(self.main)) as holder:
            path = self.lock_file("worktree", str(self.main))
            self.assertTrue(path.is_file(), "the session created no worktree lock")
            for label, content in contents.items():
                with self.subTest(description=label):
                    path.write_bytes(content)
                    reply = self.refused(self.standalone(self.main), "worktree-busy")
                    self.assertEqual(reply["holder"], {
                        "type": "worktree", **dict.fromkeys(("pid", "spec", "worktree", "started_at"), UNKNOWN)})
                    self.assertEqual(path.read_bytes(), content)
            self.assertIsNone(holder.poll())

    def test_a_lock_path_that_is_not_private_refuses_the_session_unchanged(self) -> None:
        self.opens(self.standalone(self.main))
        path = self.lock_file("worktree", str(self.main))
        self.assertTrue(path.is_file(), "the session created no worktree lock")
        foreign = self.base / "foreign"
        foreign.write_bytes(b"foreign")
        foreign.chmod(0o600)

        def readable() -> None:
            path.touch()
            path.chmod(0o644)

        for label, prepare in (("readable by others", readable), ("a symbolic link", lambda: path.symlink_to(foreign)),
                               ("a directory", lambda: path.mkdir(0o700))):
            with self.subTest(kind=label):
                if path.is_dir():
                    path.rmdir()
                path.unlink(missing_ok=True)
                prepare()
                before = path.lstat().st_mode, path.lstat().st_ino
                status, replies = self.run_session(self.standalone(self.main))
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                self.assertEqual((path.lstat().st_mode, path.lstat().st_ino), before)
                self.assertEqual(foreign.read_bytes(), b"foreign")
        path.rmdir()
        self.locks.chmod(0o755)
        status, replies = self.run_session(self.standalone(self.main))
        self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
        self.assertFalse(path.exists())

    def test_a_short_shared_probe_does_not_refuse_a_session(self) -> None:
        self.opens(self.standalone(self.main))
        path = self.lock_file("worktree", str(self.main))
        self.assertTrue(path.is_file(), "the session created no worktree lock")
        with path.open("rb") as probe:
            fcntl.flock(probe, fcntl.LOCK_SH | fcntl.LOCK_NB)
            release = Timer(0.5, fcntl.flock, (probe, fcntl.LOCK_UN))
            release.start()
            try:
                self.opens(self.standalone(self.main))
            finally:
                release.join()


class LockListingTests(LockFixture):
    """The read-only listing of held locks."""

    def listing(self) -> list[dict[str, Any]]:
        status, replies = self.run_session(["--locks", "--root", str(self.main)])
        self.assertEqual((status, len(replies), replies[0]["ok"]), (0, 1, True), replies)
        return replies[0]["locks"]

    def test_the_listing_names_every_held_lock_and_its_holder(self) -> None:
        with (self.open_session(self.delivery(self.main)) as first,
              self.open_session(self.standalone(self.linked)) as second):
            observed = {(row["type"], row["holder"]["pid"], row["holder"]["spec"], row["holder"]["worktree"])
                        for row in self.listing()}
            self.assertEqual(observed, {
                ("spec", first.pid, SPEC, str(self.main)), ("worktree", first.pid, SPEC, str(self.main)),
                ("worktree", second.pid, None, str(self.linked))})
        self.assertEqual(self.listing(), [])

    def test_the_listing_writes_nothing(self) -> None:
        self.assertEqual(self.listing(), [])
        self.assertFalse(self.locks.exists() or self.records.exists())


class EarlierCodeFixture(LockFixture):
    """A repository together with the session code that took one exclusive lock."""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        archive = subprocess.run(
            ["git", "-C", str(SCRIPTS.parent), "archive", "--format=tar", EARLIER_REVISION, "scripts"],
            capture_output=True, check=True, timeout=LIMIT).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
            bundle.extractall(temporary.name, filter="data")
        cls.earlier = Path(temporary.name).resolve() / "scripts/delivery-session.py"


class EarlierVersionTests(EarlierCodeFixture):
    """Mutual exclusion with the session code that took one exclusive lock."""

    def test_a_running_earlier_session_refuses_every_new_one(self) -> None:
        with self.open_session(self.standalone(self.main), script=self.earlier):
            for label, arguments in (("standalone", self.standalone(self.linked)),
                                     ("delivery", self.delivery(self.linked))):
                with self.subTest(contender=label):
                    reply = self.refused(arguments, "legacy-session-active")
                    self.assertIn(str(self.gate), reply["error"])
                    self.assertLessEqual({"pid": UNKNOWN, "spec": UNKNOWN, "worktree": UNKNOWN,
                                          "started_at": UNKNOWN}.items(), reply["holder"].items())
        self.opens(self.standalone(self.linked))

    def test_earlier_code_is_refused_until_the_last_new_session_ends(self) -> None:
        self.records.mkdir(mode=0o700)
        self.gate.write_bytes(b"retained\n")
        self.gate.chmod(0o600)
        before = self.gate.stat().st_ino, self.gate.stat().st_mode
        with self.open_session(self.delivery(self.main)):
            with self.open_session(self.standalone(self.linked)):
                status, replies = self.run_session(self.standalone(self.spare), script=self.earlier)
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
            status, replies = self.run_session(self.standalone(self.spare), script=self.earlier)
            self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
            self.assertIn("already active", replies[0]["error"])
        self.assertEqual((self.gate.stat().st_ino, self.gate.stat().st_mode), before)
        self.assertEqual(self.gate.read_bytes(), b"retained\n")
        self.opens(self.standalone(self.spare), script=self.earlier)

    def test_earlier_code_opens_beside_finished_records_and_files_of_new_sessions(self) -> None:
        self.opens(self.standalone(self.main, "--spec", OTHER))
        self.assertTrue(self.locks.is_dir(), "the new session left no lock files")
        optional = {
            "workspace": "a" * 64 + ".json", "superseded_plans": [{"operation": "merge", "target_tip": self.tip}],
            "closure_attempts": [{"branch": "closure", "parent": self.tip, "tree": self.tip, "head": self.tip,
                                  "number": 4, "state": "published", "replacements": [], "review": None,
                                  "superseded_at": None}],
        }
        for name, stage in (("finished", "complete"), ("abandoned", "development")):
            identity = {"origin": "example/delivery", "repository_id": 12, "spec": f".ai/specs/{name}.md",
                        "base": "dev"}
            record = {"schema_version": 1, "identity": identity, "root": str(self.main), "starting_tip": self.tip,
                      "original_digest": "d" * 64, "original_blob": None, "testing_policy": None, "stage": stage,
                      "intent": None, "receipts": [], "pending_provider_effects": {}, **optional}
            if name == "abandoned":
                record["intent"] = {"operation": "develop"}
                reason, body = "replaced by another run", record_digest(record)
                record["abandonment"] = {
                    "schema_version": 1, "identity": identity, "record_digest": body, "reason": reason,
                    "abandoned_at": "2026-01-01T00:00:00Z", "evidence": {"references": [], "gaps": []},
                    "confirmation": {"action": "abandon", "record_digest": body, "reason": reason}}
            key = digest(json.dumps(identity, sort_keys=True, separators=(",", ":")))
            path = self.records / f"{key}.json"
            path.write_text(json.dumps(record))
            path.chmod(0o600)

        status, replies = self.run_session(["--inspect", "--root", str(self.main)], script=self.earlier,
                                           lines='{"action":"blockers"}\n')
        self.assertEqual((status, replies[1]), (0, {"ok": True, "result": []}))
        self.opens(self.standalone(self.linked), script=self.earlier)
        self.opens(self.delivery(self.linked), script=self.earlier)

    def test_the_listing_shows_a_running_earlier_session(self) -> None:
        with self.open_session(self.standalone(self.main), script=self.earlier):
            status, replies = self.run_session(["--locks", "--root", str(self.main)])
            self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
            self.assertEqual([(row["type"], row["holder"]["pid"]) for row in replies[0]["locks"]],
                             [("gate", UNKNOWN)])


# Runs the earlier code up to one stage and leaves its record there, with or without an open intent.
RECORDING = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from delivery_state import Lease, bind
request = json.loads(sys.argv[2])
root = Path(request["root"])
binding = bind(root, request["spec"], "dev", request["origin"], request["tip"], repository_id=12)
draft = {"spec": binding.spec, "original_digest": binding.original_digest, "original_blob": binding.original_blob}
with Lease(binding) as lease:
    for stage in ("draft", "development", "integration", "finalization", "closure"):
        if stage == request["stage"] and not request["pending"]:
            break
        lease.begin(stage, draft if stage == "draft" else {"operation": stage, **request["intent"]})
        if stage == request["stage"]:
            if request.get("effect"):
                lease.provider_pending(request["effect"], True)
            break
        current = None
        if stage == "finalization":
            entry, archived, recorded = (root / name for name in request["archive"])
            archived.parent.mkdir()
            entry.rename(archived)
            current = recorded
        lease.accept(stage, {"verified": stage}, current_spec=current)
print(binding.key)
"""


def archived_name(spec: str) -> str:
    path = Path(spec)
    return (path.parent / "completed" / path.name).as_posix()


class RecordedSpellingTests(EarlierCodeFixture):
    """Records of the earlier code that name a file in other letters than its directory does."""

    ENTRY = SPEC
    RECORDED = ".ai/specs/CHANGE.md"

    def setUp(self) -> None:
        super().setUp()
        for root in (self.main, self.linked):
            (root / self.ENTRY).write_bytes((root / SPEC).read_bytes())
        self.assertIn(Path(self.ENTRY).name, os.listdir(self.main / ".ai/specs"))
        if not (self.main / self.RECORDED).exists():
            self.skipTest("this volume keeps both spellings apart: each names its own file")

    def record(self, stage: str, *, pending: bool = False, **intent: str) -> Path:
        """Let the earlier code write a record that stops at a stage."""
        request = {"root": str(self.main), "spec": self.RECORDED, "origin": ORIGIN, "tip": self.tip,
                   "stage": stage, "pending": pending, "intent": intent,
                   "archive": [self.ENTRY, archived_name(self.ENTRY), archived_name(self.RECORDED)]}
        result = subprocess.run(
            [sys.executable, "-B", "-c", RECORDING, str(self.earlier.parent), json.dumps(request)],
            text=True, capture_output=True, timeout=LIMIT)
        self.assertEqual(result.returncode, 0, result.stderr)
        path = self.records / f"{result.stdout.strip()}.json"
        record = json.loads(path.read_bytes())
        self.assertEqual((record["identity"]["spec"], record["stage"], record["intent"] is not None),
                         (self.RECORDED, stage, pending))
        return path

    def resumption(self, spec: str | None = None) -> list[str]:
        return self.delivery(self.main, self.RECORDED if spec is None else spec, "--resume")

    def assert_resumes(self, arguments: list[str], path: Path, *, lines: str = "") -> list[dict[str, Any]]:
        """The earlier and the present code both open the record and leave its bytes unchanged."""
        before = path.read_bytes()
        names = {item.name for item in self.records.glob("*.json")}
        self.opens(arguments, script=self.earlier)
        status, replies = self.run_session(arguments, lines=lines)
        self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
        self.assertEqual((replies[0]["stage"], replies[0]["identity"]["spec"]),
                         (json.loads(before)["stage"], self.RECORDED))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual({item.name for item in self.records.glob("*.json")}, names)
        return replies[1:]

    def assert_excludes_the_entry(self, arguments: list[str]) -> None:
        """A session for the record holds the lock that the directory spelling names."""
        contenders = {
            "a standalone writer": self.standalone(self.linked, "--spec", self.ENTRY),
            "the archive alias": self.standalone(self.linked, "--spec", archived_name(self.ENTRY)),
            "a new delivery": self.delivery(self.linked, self.ENTRY),
        }
        with self.open_session(arguments) as holder:
            for label, contender in contenders.items():
                with self.subTest(contender=label):
                    self.assert_holder(self.refused(contender, "spec-busy"), "spec", holder.pid, self.ENTRY, self.main)

    def test_a_draft_record_resumes_and_reconciles_its_write(self) -> None:
        path = self.record("draft", pending=True)
        replies = self.assert_resumes(self.resumption(), path, lines='{"action":"recover-draft-write"}\n')
        self.assertEqual([(row["ok"], row.get("result", {}).get("outcome")) for row in replies], [(True, "before")])

    def test_a_record_of_a_later_stage_resumes(self) -> None:
        self.assert_resumes(self.resumption(), self.record("integration", pending=True))

    def test_an_archived_record_resumes_under_both_recorded_paths(self) -> None:
        path = self.record("closure")
        for spec in (self.RECORDED, archived_name(self.RECORDED)):
            with self.subTest(selected=spec):
                self.assert_resumes(self.resumption(spec), path)

    def test_a_start_without_resume_reopens_the_record_it_names(self) -> None:
        self.assert_resumes(self.delivery(self.main, self.RECORDED), self.record("draft", pending=True))

    def test_a_resumed_record_excludes_other_sessions_for_its_file(self) -> None:
        self.record("development")
        self.assert_excludes_the_entry(self.resumption())

    def test_an_archived_record_excludes_other_sessions_for_its_file(self) -> None:
        self.record("closure")
        self.assert_excludes_the_entry(self.resumption())

    def test_a_writer_for_the_file_excludes_the_resumed_and_the_recovered_record(self) -> None:
        path = self.record("development")
        contenders = {"resume": self.resumption(),
                      "recovery": self.delivery(self.main, self.RECORDED, "--recover", path.stem)}
        with self.open_session(self.standalone(self.linked, "--spec", self.ENTRY)) as holder:
            for label, arguments in contenders.items():
                with self.subTest(contender=label):
                    self.assert_holder(self.refused(arguments, "spec-busy"), "spec", holder.pid, self.ENTRY, self.linked)

    def test_another_name_of_the_same_file_does_not_change_the_lock(self) -> None:
        for name in ("alpha.md", "zeta.md"):
            os.link(self.main / self.ENTRY, self.main / ".ai/specs" / name)
        self.record("development")
        self.assert_excludes_the_entry(self.resumption())

    def test_a_record_that_disappears_before_the_lock_is_not_created_again(self) -> None:
        path = self.record("development")
        binding = bind(self.main, self.RECORDED, "dev", ORIGIN, self.tip, repository_id=12)
        path.unlink()
        with self.assertRaisesRegex(Blocked, "spelling"):
            with Lease(binding):
                self.fail("a new record was created under another spelling")
        self.assertEqual(list(self.records.glob("*.json")), [])
        self.opens(self.delivery(self.main, self.ENTRY))

    def test_a_recovered_record_excludes_other_sessions_and_can_be_abandoned(self) -> None:
        path = self.record("draft", pending=True)
        arguments = self.delivery(self.main, self.RECORDED, "--recover", path.stem)
        self.assert_excludes_the_entry(arguments)
        record = json.loads(path.read_bytes())
        reason, body = "replaced by another run", record_digest(record)
        request = {"action": "abandon", "evidence": {"references": [], "gaps": []},
                   "authorization": {"action": "abandon", "record": path.stem, "record_digest": body, "reason": reason},
                   "confirmation": {"action": "abandon", "record_digest": body, "reason": reason}}
        status, replies = self.run_session(arguments, lines=json.dumps(request) + "\n")
        self.assertEqual((status, replies[-1]["ok"]), (0, True), replies)
        self.assertEqual(replies[-1]["result"]["status"], "abandoned")
        stored = json.loads(path.read_bytes())
        self.assertEqual(stored.pop("abandonment")["reason"], reason)
        self.assertEqual(stored, record)

    def test_finalization_accepts_the_recorded_archive_path(self) -> None:
        path = self.record("finalization", pending=True)
        archived = self.main / archived_name(self.ENTRY)
        archived.parent.mkdir()
        (self.main / self.ENTRY).rename(archived)
        identity = json.loads(path.read_bytes())["identity"]
        binding = recover(self.main, path.stem, base="dev", origin=ORIGIN, repository_id=12).binding
        with Lease(binding) as lease:
            lease.accept("finalization", {"verified": "finish"}, current_spec=self.main / archived_name(self.RECORDED))
        record = json.loads(path.read_bytes())
        self.assertEqual((record["identity"], record["stage"], record["spec_current"]),
                         (identity, "closure", archived_name(self.RECORDED)))

    def test_an_interrupted_archive_resumes(self) -> None:
        task = self.main / ".ai/tasks/todo/task-change"
        path = self.record("finalization", pending=True, task=str(task))
        entry, archived = self.main / self.ENTRY, self.main / archived_name(self.ENTRY)
        original, destination = self.main / self.RECORDED, self.main / archived_name(self.RECORDED)
        archived.parent.mkdir()
        entry.rename(archived)
        stable = digest(f"{self.main}\0{task.relative_to(self.main).as_posix()}")
        journal = self.main / ".ai/context/finalization" / stable / "journal.json"
        journal.parent.mkdir(parents=True)
        journal.write_text(json.dumps({
            "schema_version": 1, "id": stable, "project_root": str(self.main), "repositories": [], "actions": [],
            "task_original": str(task), "task_current": str(task), "spec_original": str(original),
            "spec_current": str(original), "snapshot_path": str(journal.parent / "snapshot"),
            "authorization": {"invocation": "phase-finalize", "task_path": str(task), "cleanup": True},
            "manifest": {"spec_sha256": hashlib.sha256(archived.read_bytes()).hexdigest()},
            "archive_intent": {"move_spec": True, "spec_destination": str(destination), "moving_links": []},
        }))
        self.assert_resumes(self.resumption(), path)

    def test_an_unresolved_record_refuses_a_new_delivery_for_the_file(self) -> None:
        path = self.record("draft", pending=True)
        before = path.read_bytes()
        for root in (self.main, self.linked):
            with self.subTest(worktree=root.name):
                status, replies = self.run_session(self.delivery(root, self.ENTRY))
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                self.assertIn("unresolved operation", replies[0]["error"])
        self.assertEqual([item.name for item in self.records.glob("*.json")], [path.name])
        self.assertEqual(path.read_bytes(), before)

    def test_a_record_without_an_open_operation_refuses_a_new_delivery_for_the_file(self) -> None:
        path = self.record("development")
        before = path.read_bytes()
        for root in (self.main, self.linked):
            with self.subTest(worktree=root.name):
                status, replies = self.run_session(self.delivery(root, self.ENTRY))
                created = [item for item in self.records.glob("*.json") if item != path]
                for item in created:
                    item.unlink()
                self.assertEqual((status, replies[0]["ok"]), (1, False), replies)
                self.assertIn("already belongs", replies[0]["error"])
                self.assertEqual(created, [])
        self.assertEqual(path.read_bytes(), before)

    def test_a_recovery_does_not_continue_with_a_file_that_another_record_owns(self) -> None:
        self.record("development")
        other = bind(self.linked, OTHER, "dev", ORIGIN, self.tip, repository_id=12)
        with Lease(other) as lease:
            lease.begin("draft", {"operation": "draft"})
            body = record_digest(lease.read())
        reason = "replaced by another run"
        request = {"action": "abandon", "evidence": {"references": [], "gaps": []},
                   "authorization": {"action": "abandon", "record": other.key, "record_digest": body, "reason": reason},
                   "confirmation": {"action": "abandon", "record_digest": body, "reason": reason}}
        status, replies = self.run_session(self.delivery(self.linked, self.ENTRY, "--recover", other.key),
                                           lines=json.dumps(request) + "\n")
        self.assertEqual((status, replies[-1]["ok"]), (0, True), replies)
        continuation = replies[-1]["result"]["continuation"]
        self.assertEqual(continuation["status"], "blocked", continuation)
        self.assertIn("already belongs", continuation["reason"])


class RecordedDecomposedNameTests(RecordedSpellingTests):
    """The directory holds the composed Unicode form and the record the decomposed one."""

    ENTRY = ".ai/specs/r\u00e9sum\u00e9.md"
    RECORDED = ".ai/specs/re\u0301sume\u0301.md"


class RecordedComposedNameTests(RecordedSpellingTests):
    """The directory holds the decomposed Unicode form and the record the composed one."""

    ENTRY = RecordedDecomposedNameTests.RECORDED
    RECORDED = RecordedDecomposedNameTests.ENTRY


# Stops a session after it read a dispatch ledger and before it replaces the file.
PAUSING = """
import os, runpy, sys, time
from pathlib import Path
reached, proceed = Path(sys.argv[1]), Path(sys.argv[2])
sys.argv = sys.argv[3:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
replace = os.replace
def pause(source, target, **options):
    if str(target).endswith(".ledger"):
        reached.touch()
        while not proceed.exists():
            time.sleep(0.01)
    return replace(source, target, **options)
os.replace = pause
runpy.run_path(sys.argv[0], run_name="__main__")
"""

# Reports a busy lock, then waits for it without the usual limit, so no result depends on speed.
WAITING = """
import fcntl, runpy, sys
from pathlib import Path
reached = Path(sys.argv[1])
sys.argv = sys.argv[2:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
flock = fcntl.flock
def wait(descriptor, operation):
    try:
        flock(descriptor, operation)
    except BlockingIOError:
        reached.touch()
        flock(descriptor, operation & ~fcntl.LOCK_NB)
fcntl.flock = wait
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class DispatchLedgerTests(LockFixture):
    """The dispatch ledger that sessions in several worktrees share."""

    ROW = "T-01"
    TASKS = (".ai/tasks/todo/first", ".ai/tasks/todo/second")

    def setUp(self) -> None:
        super().setUp()
        self.today = datetime.now(timezone.utc).date().isoformat()
        self.proceed = self.base / "proceed"
        self.pausing = self.base / "pausing.py"
        self.pausing.write_text(PAUSING)
        self.waiting = self.base / "waiting.py"
        self.waiting.write_text(WAITING)
        route = {"status": "selected", "provider": "openai", "kind": "session-default", "model": None,
                 "effort": None, "confidence": "preliminary", "observed_default": None,
                 "route_observation": "route", "observation_date": self.today,
                 "unknowns": ["inherited-effort"], "evidence": ["fixture", "route"], "reasons": ["permitted"]}
        for root in (self.main, self.linked):
            for task in self.TASKS:
                leaf = root / task / f"{self.ROW}-read"
                leaf.mkdir(parents=True)
                (leaf / "description.md").write_text("## Context\n- type: leaf\n")
                (root / task / "state.md").write_text("# Task\n")
                (root / task / "plan.md").write_text(
                    "# Fixture\n\n## Subtasks\n\n"
                    "| ID | Name | Key Steps (summary) | Depends On | Status | Model (Codex) |\n"
                    "| --- | --- | --- | --- | --- | --- |\n"
                    f"| {self.ROW} | Read | Read | — | pending |  |\n")
                self.ask(self.standalone(root), {"action": "selection-write", "task": task, "provider": "openai",
                                                 "decisions": {self.ROW: route}})

    def request(self, task: str, **receipt: str) -> dict[str, Any]:
        """Ask for a dispatch, or for its reconciliation when a receipt is given."""
        harness = {"reference": "fixture", "date": self.today, "provider": "openai", "models": [],
                   "session_default": {"supported": True, "permitted": True, "route_observation": "route",
                                       "observed_default": None}}
        selection = {"scores": dict.fromkeys(("C", "A", "V", "R", "Ver", "Crit", "RW"), 2),
                     "hard_constraints": [], "traits": [], "task_class": "fixture-work",
                     "requirements": {"context_tokens": 8000, "tools": ["read"]}, "harness": harness,
                     "owner": {"allowed_models": None, "excluded_models": []}, "default_model": None,
                     "cost_comparisons": [], "reasoning_effort": "medium"}
        request = {"action": "selection-dispatch", "task": task, "provider": "openai", "row": self.ROW,
                   "catalog": None, "selection": selection}
        if receipt:
            request.update(action="selection-reconcile", receipt={
                "date": self.today, "provider": "openai", "reference": "fixture", **receipt})
        return request

    def ask(self, arguments: list[str], request: dict[str, Any]) -> dict[str, Any]:
        status, replies = self.run_session(arguments, lines=json.dumps(request) + "\n")
        self.assertEqual((status, len(replies), replies[-1]["ok"]), (0, 2, True), replies)
        return replies[1]["result"]

    def assert_stopped(self, report: dict[str, Any], reason: str) -> None:
        self.assertEqual((report["status"], report["dispatch"]), ("stopped", False), report)
        self.assertIn(reason, " ".join(report["reasons"]))

    def entries(self, task: str) -> dict[str, Any]:
        path = self.records / f"dispatch-{digest(task)}.ledger"
        return json.loads(path.read_bytes())["entries"] if path.exists() else {}

    @contextmanager
    def paused(self, arguments: list[str], request: dict[str, Any]) -> Iterator[subprocess.Popen[str]]:
        """Hold a session between its read of the ledger and the replacement."""
        reached = self.base / "reached"
        for path in (reached, self.proceed):
            path.unlink(missing_ok=True)
        with self.open_session([str(reached), str(self.proceed), str(SESSION), *arguments],
                               script=self.pausing) as process:
            process.stdin.write(json.dumps(request) + "\n")
            process.stdin.flush()
            self.await_signal(reached, process)
            self.assertTrue(reached.exists(), "the session did not reach the ledger replacement")
            yield process

    @staticmethod
    def await_signal(path: Path, process: subprocess.Popen[str]) -> None:
        """Wait until a process gives its signal or ends."""
        deadline = monotonic() + LIMIT
        while not path.exists() and process.poll() is None and monotonic() < deadline:
            sleep(0.01)

    def finish(self, process: subprocess.Popen[str]) -> dict[str, Any]:
        self.proceed.touch()
        reply = json.loads(process.stdout.readline())
        self.assertTrue(reply["ok"], reply)
        return reply["result"]

    def test_a_request_during_another_reservation_is_stopped_and_reserves_nothing(self) -> None:
        scenarios = (("no specification", (), ()),
                     ("different specifications", ("--spec", SPEC), ("--spec", OTHER)))
        for task, (label, first, second) in zip(self.TASKS, scenarios, strict=True):
            with self.subTest(sessions=label):
                request = self.request(task)
                rival = self.standalone(self.linked, *second)
                with self.paused(self.standalone(self.main, *first), request) as process:
                    self.assert_stopped(self.ask(rival, request), "busy")
                    self.assertEqual(self.entries(task), {})
                    report = self.finish(process)
                self.assertTrue(report["dispatch"], report)
                self.assert_stopped(self.ask(rival, request), "unknown prior dispatch outcome")
                self.assertEqual(self.entries(task)[self.ROW]["execution_id"], report["execution_id"])

    def test_a_request_that_waited_decides_on_the_published_reservation(self) -> None:
        task = self.TASKS[0]
        request = self.request(task)
        blocked = self.base / "blocked"
        with self.paused(self.standalone(self.main), request) as process:
            with subprocess.Popen([sys.executable, "-B", str(self.waiting), str(blocked), str(SESSION),
                                   *self.standalone(self.linked)], text=True, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) as rival:
                try:
                    rival.stdin.write(json.dumps(request) + "\n")
                    rival.stdin.close()
                    rival.stdin = None
                    self.await_signal(blocked, rival)
                    first = self.finish(process)
                    output, errors = rival.communicate(timeout=LIMIT)
                finally:
                    if rival.poll() is None:
                        rival.kill()
        self.assertEqual(rival.returncode, 0, errors)
        second = json.loads(output.splitlines()[1])["result"]
        self.assertEqual((first["dispatch"], second["dispatch"]), (True, False), "one row was reserved twice")
        self.assert_stopped(second, "unknown prior dispatch outcome")
        self.assertEqual(self.entries(task)[self.ROW]["execution_id"], first["execution_id"])

    def test_a_receipt_cannot_replace_one_that_another_session_is_storing(self) -> None:
        task = self.TASKS[0]
        execution = self.ask(self.standalone(self.main), self.request(task))["execution_id"]
        completed, failed = (self.request(task, execution_id=execution, outcome=outcome)
                             for outcome in ("completed", "failed"))
        with self.paused(self.standalone(self.main), completed) as process:
            self.assert_stopped(self.ask(self.standalone(self.linked), failed), "busy")
            self.assertIsNone(self.entries(task)[self.ROW]["receipt"])
            self.assertEqual(self.finish(process)["outcome"], "completed")
        self.assert_stopped(self.ask(self.standalone(self.linked), failed), "conflicting execution receipt")
        self.assertEqual(self.entries(task)[self.ROW]["receipt"], completed["receipt"])

    def test_a_killed_reservation_blocks_no_other_task_and_frees_its_own(self) -> None:
        task, other = self.TASKS
        rival = self.standalone(self.linked)
        with self.paused(self.standalone(self.main), self.request(task)) as process:
            self.assertTrue(self.ask(rival, self.request(other))["dispatch"])
            self.assert_stopped(self.ask(rival, self.request(task)), "busy")
            process.kill()
            process.wait(timeout=LIMIT)
        report = self.ask(rival, self.request(task))
        self.assertTrue(report["dispatch"], report)
        self.assertEqual(self.entries(task)[self.ROW]["execution_id"], report["execution_id"])

    def test_the_listing_names_a_held_ledger_lock_and_its_holder(self) -> None:
        with self.paused(self.standalone(self.main), self.request(self.TASKS[0])) as process:
            status, replies = self.run_session(["--locks", "--root", str(self.main)])
            self.assertEqual((status, replies[0]["ok"]), (0, True), replies)
            self.assertEqual([(row["type"], row["holder"]["pid"], row["holder"]["worktree"])
                              for row in replies[0]["locks"] if row["type"] != "worktree"],
                             [("ledger", process.pid, str(self.main))])
            self.finish(process)


CONTENDER = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from delivery_locks import LockRefused, SessionLocks
request = json.loads(sys.argv[2])
checkouts = [(Path(root), Path(common)) for root, common in request["checkouts"]]
outcomes = []
for _ in range(request["attempts"]):
    try:
        with SessionLocks(checkouts, spec=request["spec"]):
            outcomes.append("acquired")
    except LockRefused as error:
        outcomes.append(error.code)
print(json.dumps(outcomes))
"""


class LockOrderTests(LockFixture):
    """Lock sets that name several checkouts, and the single owner of kernel locks."""

    def test_opposite_request_orders_always_end_with_success_or_a_refusal(self) -> None:
        module = self.lock_module()
        second = self.repository("second")
        scenarios = {
            "worktrees of one repository": ([(self.main, self.common), (self.linked, self.common)], SPEC),
            "two repositories": ([(self.main, self.common), (second, second / ".git")], None),
        }
        for label, (checkouts, spec) in scenarios.items():
            with self.subTest(scenario=label):
                started = monotonic()
                processes = []
                try:
                    for index in range(4):
                        ordered = checkouts if index % 2 else checkouts[::-1]
                        request = json.dumps({"checkouts": [[str(part) for part in row] for row in ordered],
                                              "attempts": 25, "spec": spec})
                        processes.append(subprocess.Popen(
                            [sys.executable, "-B", "-c", CONTENDER, str(SCRIPTS), request],
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
                    outcomes = []
                    for process in processes:
                        output, errors = process.communicate(timeout=max(1, 60 - (monotonic() - started)))
                        self.assertEqual(process.returncode, 0, errors)
                        results = json.loads(output)
                        self.assertEqual(len(results), 25)
                        outcomes.extend(results)
                finally:
                    for process in processes:
                        if process.poll() is None:
                            process.kill()
                            process.communicate()
                self.assertLessEqual(set(outcomes), {"acquired", "spec-busy", "worktree-busy"})
                self.assertIn("acquired", outcomes)
                with module.SessionLocks(checkouts, spec=spec):
                    pass

    def test_a_refused_lock_set_releases_the_locks_it_already_took(self) -> None:
        module = self.lock_module()
        # The busy path sorts after the free one, so the free lock is taken first.
        free, busy = sorted((self.linked, self.main))
        with module.SessionLocks([(busy, self.common)]):
            with self.assertRaises(module.LockRefused) as raised:
                with module.SessionLocks([(busy, self.common), (free, self.common)], spec=SPEC):
                    self.fail("a lock set with a busy member was granted")
            self.assertEqual(raised.exception.code, "worktree-busy")
            self.assertEqual(raised.exception.holder["worktree"], str(busy))
            with module.SessionLocks([(free, self.common)], spec=SPEC):
                pass

    def test_sessions_use_kernel_locks_only_through_the_lock_module(self) -> None:
        module = self.lock_module()
        for name in ("delivery_state.py", "delivery-session.py", "delivery_controller.py", "selection_checkpoint.py"):
            with self.subTest(source=name):
                imported = set()
                for node in ast.walk(ast.parse((SCRIPTS / name).read_text())):
                    if isinstance(node, ast.Import):
                        imported.update(alias.name for alias in node.names)
                    elif isinstance(node, ast.ImportFrom):
                        imported.add(node.module)
                self.assertNotIn("fcntl", imported)
        with Lease(bind(self.main, SPEC, "dev", ORIGIN, self.tip, repository_id=12)):
            for key, code in ((SPEC, "spec-busy"), (None, "worktree-busy")):
                with self.assertRaises(module.LockRefused) as raised:
                    with module.SessionLocks([(self.main, self.common)], spec=key):
                        self.fail("a lock held by a session was granted")
                self.assertEqual((raised.exception.code, raised.exception.holder["pid"]), (code, os.getpid()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
