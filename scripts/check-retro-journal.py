#!/usr/bin/env python3
"""Offline checks for the ordered journal of immutable review records."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import copy
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
from signal import SIGKILL
import socket
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
MODULE = SCRIPTS / "retro_journal.py"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import atomic_filesystem

Json = dict[str, Any]

RECORD_LIMIT = 1024 * 1024
RECORD_FIELDS = {"schema_version", "kind", "sequence", "previous", "record_kind", "key",
                 "revision", "recorded_at", "body"}
STAGING = re.compile(r"\.journal-[0-9a-f]{32}\.tmp")
STAGING_NAME = ".journal-" + "0123456789abcdef" * 2 + ".tmp"
MARKER = "private-marker"
PROCESS_LIMIT = 30
FSTAT = os.fstat


def load_module(path: Path) -> ModuleType | None:
    """Load the module under test, or None while its file does not exist."""
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


journal: Any = load_module(MODULE)


def at(second: int) -> str:
    return f"2026-01-02T00:00:{second:02}Z"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def file_name(number: int) -> str:
    return f"{number:08}.json"


def tree(directory: Path) -> dict[str, tuple[Any, ...]]:
    """Describe every entry with its content and identity, without following a link."""
    entries: dict[str, tuple[Any, ...]] = {}
    for path in sorted(directory.iterdir()):
        info = path.lstat()
        content = path.read_bytes() if stat.S_ISREG(info.st_mode) else None
        entries[path.name] = (info.st_mode, info.st_ino, info.st_mtime_ns, content)
    return entries


def open_descriptors() -> int:
    return len(os.listdir("/dev/fd"))


def inode(path: Path) -> tuple[int, int]:
    info = path.stat()
    return info.st_dev, info.st_ino


class Crash(BaseException):
    """End an operation as an interruption does, which no handler of errors may catch."""


class Disk:
    """Count the calls that can fail during a write and let one of them fail."""

    PLACES = ((os, "listdir"), (os, "open"), (os, "fdopen"), (os, "fstat"), (os, "read"),
              (os, "write"), (os, "fchmod"), (os, "fsync"), (os, "unlink"),
              (atomic_filesystem, "_native_function"), (atomic_filesystem, "_check_result"))

    def __init__(self, fail_at: int | None = None, *, is_done_first: bool = False,
                 error: BaseException | None = None,
                 actions: tuple[Callable[[], None], ...] = ()) -> None:
        """Fail at one call, or run the actions there and at the calls that follow it."""
        self.fail_at, self.is_done_first = fail_at, is_done_first
        self.error = error or OSError(errno.ENOSPC, "no space left on device")
        self.actions = list(actions)
        self.is_acting = bool(actions)
        self.calls = 0
        self.synced: list[tuple[int, int]] = []
        self.synced_before_install: list[tuple[int, int]] = []

    @contextmanager
    def watch(self) -> Iterator[Disk]:
        patches = [mock.patch.object(place, name, self._watched(name, getattr(place, name)))
                   for place, name in self.PLACES]
        for patch in patches:
            patch.start()
        try:
            yield self
        finally:
            for patch in patches:
                patch.stop()

    def _watched(self, name: str, real: Callable[..., Any]) -> Callable[..., Any]:
        def call(*arguments: Any, **options: Any) -> Any:
            self.calls += 1
            if self.is_acting:
                return self._act(real, *arguments, **options)
            is_failing = self.calls == self.fail_at
            if is_failing and not self.is_done_first:
                raise self.error
            result = real(*arguments, **options)
            if name == "fsync":
                info = FSTAT(arguments[0])
                self.synced.append((info.st_dev, info.st_ino))
            elif name == "_check_result":
                self.synced_before_install = list(self.synced)
            if is_failing:
                if name == "open":
                    os.close(result)
                raise self.error
            return result
        return call

    def _act(self, real: Callable[..., Any], *arguments: Any, **options: Any) -> Any:
        action = self.actions.pop(0) if self.actions and self.calls >= (self.fail_at or 0) else None
        if action and not self.is_done_first:
            action()
        result = real(*arguments, **options)
        if action and self.is_done_first:
            action()
        return result


@contextmanager
def at_first_sync(action: Callable[[], None]) -> Iterator[None]:
    """Act once when a writer has read the chain and has not installed its record yet."""
    real, waiting = os.fsync, [action]

    def fsync(descriptor: int) -> None:
        if waiting:
            waiting.pop()()
        real(descriptor)

    with mock.patch.object(os, "fsync", fsync):
        yield


class JournalFixture(unittest.TestCase):
    """One empty private directory for each test."""

    def setUp(self) -> None:
        self.assertIsNotNone(journal, "the journal module does not exist")
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.directory = self.private("journal")

    def private(self, name: str) -> Path:
        path = self.base / name
        path.mkdir(mode=0o700)
        return path

    def fresh(self, name: str) -> None:
        self.directory = self.private(name)

    def open(self) -> Any:
        return journal.Journal(self.directory)

    def path(self, number: int) -> Path:
        return self.directory / file_name(number)

    def append(self, key: str = "key-a", revision: Any = 1, *, kind: Any = "seal",
               body: Any = None, second: int = 0, head: Any = None) -> Json:
        body = {"text": key} if body is None else body
        return self.open().append(kind, key, revision, body, at(second), head)

    def fill(self, count: int = 3) -> list[str]:
        """Append records with own keys and return their digests in order."""
        digests: list[str] = []
        for number in range(1, count + 1):
            answer = self.append(f"key-{number}", second=number,
                                 head=digests[-1] if digests else None)
            self.assertEqual(answer["status"], "appended")
            digests.append(answer["digest"])
        return digests

    def record(self, number: int, **changes: Any) -> Json:
        """Build the record that `fill` writes, by hand and without its predecessor."""
        return {"schema_version": 1, "kind": "journal_record", "sequence": number,
                "previous": None, "record_kind": "seal", "key": f"key-{number}", "revision": 1,
                "recorded_at": at(number), "body": {"text": f"key-{number}"}, **changes}

    def write(self, name: str, data: bytes, mode: int = 0o600) -> Path:
        path = self.directory / name
        path.write_bytes(data)
        path.chmod(mode)
        return path

    def forge(self, *records: Json) -> list[str]:
        """Write a chain whose digests fit, so that only the changed field can be wrong."""
        previous, digests = None, []
        for number, record in enumerate(records, 1):
            data = canonical({**record, "previous": previous})
            self.write(file_name(number), data)
            previous = digest(data)
            digests.append(previous)
        return digests

    def rows(self) -> list[Json]:
        answer = self.open().records()
        self.assertEqual(answer["status"], "unchanged")
        return answer["records"]

    def assert_refused(self, expected: Json, *, head: str | None = None) -> None:
        """Expect one refusal from every operation and no change of any file."""
        before = tree(self.directory)
        self.assertEqual(self.open().records(), expected)
        self.assertEqual(self.open().head(), expected)
        self.assertEqual(self.append("key-new", second=59, head=head), expected)
        self.assertEqual(self.append("key-1", second=59, head=head), expected)
        self.assertEqual(tree(self.directory), before)

    def assert_damaged(self, reason: str, *, head: str | None = None) -> None:
        self.assert_refused({"status": "journal_damaged", "reasons": [reason]}, head=head)

    def assert_unavailable(self) -> None:
        self.assert_refused({"status": "journal_unavailable"})


class ChainTests(JournalFixture):
    def test_empty_directory_has_no_records_and_the_head_null(self) -> None:
        self.assertEqual(self.open().records(), {"status": "unchanged", "records": [],
                                                 "head": None})
        self.assertEqual(self.open().head(), {"status": "unchanged", "head": None})
        self.assertEqual(tree(self.directory), {})

    def test_records_come_back_in_the_order_of_their_numbers(self) -> None:
        digests = self.fill(11)
        answer = self.open().records()
        self.assertEqual([row["digest"] for row in answer["records"]], digests)
        self.assertEqual([row["record"]["sequence"] for row in answer["records"]],
                         list(range(1, 12)))
        self.assertEqual(answer["head"], digests[-1])
        self.assertEqual(self.open().head(), {"status": "unchanged", "head": digests[-1]})

    def test_each_file_names_the_digest_of_the_bytes_before_it(self) -> None:
        digests = self.fill()
        self.assertEqual(sorted(tree(self.directory)), [file_name(n) for n in (1, 2, 3)])
        previous = None
        for number, row in enumerate(self.rows(), 1):
            path = self.path(number)
            self.assertEqual(row["record"], self.record(number, previous=previous))
            self.assertEqual(set(row["record"]), RECORD_FIELDS)
            self.assertEqual(path.read_bytes(), canonical(row["record"]))
            self.assertEqual(stat.S_IMODE(path.lstat().st_mode), 0o600)
            previous = digest(path.read_bytes())
            self.assertEqual((row["digest"], digests[number - 1]), (previous, previous))

    def test_append_returns_the_saved_record_and_the_new_head(self) -> None:
        answer = self.append("key-1", second=1)
        data = self.path(1).read_bytes()
        self.assertEqual(answer, {"status": "appended", "head": digest(data),
                                  "digest": digest(data), "record": self.record(1)})

    def test_append_changes_no_earlier_file(self) -> None:
        digests = self.fill()
        before = tree(self.directory)
        self.append("key-4", second=4, head=digests[-1])
        after = tree(self.directory)
        after.pop(file_name(4))
        self.assertEqual(after, before)

    def test_reading_changes_nothing(self) -> None:
        self.fill()
        before, info = tree(self.directory), self.directory.stat()
        self.open().records()
        self.open().head()
        self.assertEqual(tree(self.directory), before)
        self.assertEqual(self.directory.stat().st_mtime_ns, info.st_mtime_ns)

    def test_an_open_journal_sees_the_records_of_another_writer(self) -> None:
        reader = self.open()
        digests = self.fill()
        self.assertEqual(reader.head()["head"], digests[-1])

    def test_a_result_shares_nothing_with_the_input_or_the_store(self) -> None:
        body = {"list": [{"value": 1}], "text": "kept"}
        expected = copy.deepcopy(body)
        opened = self.open()
        answer = opened.append("seal", "key-a", 1, body, at(0), None)
        self.assertEqual(answer["status"], "appended")
        body["list"][0]["value"] = 2
        self.assertEqual(answer["record"]["body"], expected)
        answer["record"]["body"]["list"].clear()
        opened.records()["records"][0]["record"]["body"].clear()
        self.assertEqual(opened.records()["records"][0]["record"]["body"], expected)

    def test_a_chain_written_by_hand_is_accepted(self) -> None:
        digests = self.forge(self.record(1), self.record(2), self.record(3))
        self.assertEqual([row["digest"] for row in self.rows()], digests)

    def test_a_name_that_the_listing_missed_is_still_read(self) -> None:
        digests = self.fill()
        real = os.listdir

        def listdir(*arguments: Any) -> list[str]:
            return [name for name in real(*arguments) if name != file_name(2)]

        with mock.patch.object(os, "listdir", listdir):
            self.assertEqual([row["digest"] for row in self.rows()], digests)


class DamageTests(JournalFixture):
    def test_changed_removed_swapped_or_added_file_in_the_middle(self) -> None:
        def change() -> None:
            self.write(file_name(2), canonical({**self.rows()[1]["record"],
                                                "body": {"text": "other"}}))

        def swap() -> None:
            second, third = self.path(2).read_bytes(), self.path(3).read_bytes()
            self.write(file_name(2), third)
            self.write(file_name(3), second)

        def add() -> None:
            for number in (4, 3, 2):
                self.path(number).rename(self.path(number + 1))
            self.write(file_name(2), canonical(self.record(
                2, key="key-added", previous=digest(self.path(1).read_bytes()))))

        cases: dict[str, tuple[Callable[[], Any], str]] = {
            "changed": (change, "chain_broken"),
            "one byte": (lambda: self.write(file_name(2), self.path(2).read_bytes() + b"\n"),
                         "record_invalid"),
            "removed": (self.remove, "record_missing"),
            "swapped": (swap, "chain_broken"), "added": (add, "chain_broken")}
        for name, (damage, reason) in cases.items():
            with self.subTest(name):
                self.fresh(name)
                head = self.fill(4)[-1]
                damage()
                self.assert_damaged(reason, head=head)

    def remove(self, number: int = 2) -> None:
        self.path(number).unlink()

    def test_first_record_must_exist_and_name_no_predecessor(self) -> None:
        self.fill()
        self.remove(1)
        self.assert_damaged("record_missing")
        self.fresh("named")
        self.write(file_name(1), canonical(self.record(1, previous="0" * 64)))
        self.assert_damaged("chain_broken")

    def test_a_far_number_is_a_gap_and_is_found_at_once(self) -> None:
        self.fill(1)
        self.write("99999999.json", self.path(1).read_bytes())
        self.assert_damaged("record_missing")

    def test_foreign_entries(self) -> None:
        letters = "0123456789abcdef" * 2
        names = ["notes.txt", ".DS_Store", "lock", "1.json", "00000000.json", "000000002.json",
                 "00000002.json.bak", "00000002.JSON", "00000002.json\n", "0000000\u0662.json",
                 f".journal-{letters[1:]}.tmp", f".journal-{letters}0.tmp",
                 f".journal-{letters.upper()}.tmp", f".journal-{letters}.tmp\n",
                 f".journal-{letters}", f"journal-{letters}.tmp", f".record-{letters}.tmp",
                 f".report-{letters}.tmp", f"x.journal-{letters}.tmp"]
        for number, name in enumerate(names):
            with self.subTest(repr(name)):
                self.fresh(f"case-{number}")
                head = self.fill(1)[-1]
                self.write(name, b"")
                self.assert_damaged("foreign_entry", head=head)

    def test_only_an_empty_private_regular_staging_file_is_ignored(self) -> None:
        self.write(STAGING_NAME, b"")
        head = self.fill(2)[-1]
        self.assertEqual(self.open().head(), {"status": "unchanged", "head": head})
        self.assertEqual(self.directory.joinpath(STAGING_NAME).read_bytes(), b"")
        outside = self.base / "outside"
        outside.touch(0o600)
        path = self.directory / STAGING_NAME
        cases: dict[str, Callable[[], Any]] = {
            "content": lambda: self.write(STAGING_NAME, b"{}"),
            "mode": lambda: self.write(STAGING_NAME, b"", 0o644),
            "link": lambda: path.symlink_to(outside),
            "dangling link": lambda: path.symlink_to(self.base / "nothing"),
            "directory": lambda: path.mkdir(mode=0o700),
            "pipe": lambda: os.mkfifo(path, 0o600)}
        for name, plant in cases.items():
            with self.subTest(name):
                self.fresh(f"staging {name}")
                path = self.directory / STAGING_NAME
                head = self.fill(1)[-1]
                plant()
                self.assert_damaged("foreign_entry", head=head)

    def test_a_staging_file_that_vanishes_while_reading_is_no_damage(self) -> None:
        head = self.fill(1)[-1]
        real = os.listdir
        with mock.patch.object(os, "listdir",
                               lambda *arguments: [*real(*arguments), STAGING_NAME]):
            self.assertEqual(self.open().head(), {"status": "unchanged", "head": head})

    def test_a_staging_file_that_is_unlinked_while_it_is_described_is_no_damage(self) -> None:
        real = os.stat
        for name, mode, links, is_damage in (
                ("gone", 0o600, 0, False), ("gone and not private", 0o644, 0, True),
                ("one name", 0o600, 1, True), ("two names", 0o600, 2, True)):
            with self.subTest(name):
                self.fresh(f"unlinked {name}")
                head = self.fill(1)[-1]
                path = self.directory / STAGING_NAME
                self.write(STAGING_NAME, b"{}", mode)
                if links == 2:
                    os.link(path, self.base / "second")
                with path.open("rb") as staging:

                    def describe(target: Any, **options: Any) -> os.stat_result:
                        if target != STAGING_NAME:
                            return real(target, **options)
                        if links == 0:
                            path.unlink(missing_ok=True)
                        found = os.fstat(staging.fileno())
                        self.assertEqual((found.st_nlink, found.st_size), (links, 2))
                        return found

                    with mock.patch.object(os, "stat", describe):
                        answer = self.open().head()
                self.assertEqual(answer, {
                    "status": "journal_damaged", "reasons": ["foreign_entry"]} if is_damage else {
                    "status": "unchanged", "head": head})

    def test_a_record_must_be_a_private_regular_file_with_one_name(self) -> None:
        def replace(action: Callable[[Path], Any]) -> None:
            kept = self.base / f"kept-{self.directory.name}"
            self.path(1).rename(kept)
            action(kept)

        cases: dict[str, Callable[[], Any]] = {
            "readable by others": lambda: self.path(1).chmod(0o644),
            "read only": lambda: self.path(1).chmod(0o400),
            "second name": lambda: os.link(self.path(1), self.base / "second"),
            "link": lambda: replace(lambda kept: self.path(1).symlink_to(kept)),
            "dangling link": lambda: replace(
                lambda kept: self.path(1).symlink_to(self.base / "nothing")),
            "directory": lambda: replace(lambda kept: self.path(1).mkdir(mode=0o700)),
            "pipe": lambda: replace(lambda kept: os.mkfifo(self.path(1), 0o600))}
        for name, damage in cases.items():
            with self.subTest(name):
                self.fresh(name)
                head = self.fill(1)[-1]
                damage()
                self.assert_damaged("record_invalid", head=head)

    def test_a_record_that_cannot_be_opened_is_damage_and_no_reading_error(self) -> None:
        def bind() -> None:
            # The path of a socket is short, so it is bound from inside the directory.
            place = Path.cwd()
            os.chdir(self.directory)
            try:
                with socket.socket(socket.AF_UNIX) as server:
                    server.bind(file_name(2))
            finally:
                os.chdir(place)

        cases: dict[str, Callable[[], Any]] = {
            "socket": bind, "mode 0000": lambda: self.write(file_name(2), b"", 0),
            "mode 0200": lambda: self.write(file_name(2), b"", 0o200)}
        for name, plant in cases.items():
            with self.subTest(name):
                self.fresh(name)
                head = self.fill(1)[-1]
                plant()
                expected = {"status": "journal_damaged", "reasons": ["record_invalid"]}
                before = sorted(os.listdir(self.directory))
                self.assertEqual(self.open().records(), expected)
                self.assertEqual(self.open().head(), expected)
                self.assertEqual(self.append("key-2", second=2, head=head), expected)
                self.assertEqual(self.append("key-1", second=2, head=head), expected)
                self.assertEqual(sorted(os.listdir(self.directory)), before)

    def test_a_reading_error_of_a_healthy_record_is_no_damage(self) -> None:
        self.fill(1)
        real = os.open

        def failing(path: Any, *arguments: Any, **options: Any) -> int:
            if Path(os.fsdecode(path)).name == file_name(1):
                raise OSError(errno.EIO, "input or output error")
            return real(path, *arguments, **options)

        with mock.patch.object(os, "open", failing):
            self.assert_unavailable()

    def test_a_record_that_vanishes_with_a_reading_error_is_unavailable(self) -> None:
        self.fill(1)
        real = os.open

        def failing(path: Any, *arguments: Any, **options: Any) -> int:
            if Path(os.fsdecode(path)).name == file_name(1):
                self.path(1).unlink()
                raise OSError(errno.EIO, "input or output error")
            return real(path, *arguments, **options)

        with mock.patch.object(os, "open", failing):
            self.assertEqual(self.open().records(), {"status": "journal_unavailable"})

    def test_a_saved_record_of_one_byte_over_the_limit_is_damage(self) -> None:
        room = RECORD_LIMIT - len(canonical(self.record(1, body={"text": ""})))
        path = self.write(file_name(1), canonical(self.record(1, body={"text": "x" * room})))
        self.assertEqual(self.open().head()["status"], "unchanged")
        path.write_bytes(canonical(self.record(1, body={"text": "x" * (room + 1)})))
        self.assertEqual(path.stat().st_size, RECORD_LIMIT + 1)
        self.assert_damaged("record_invalid")

    def test_bytes_that_are_no_canonical_record(self) -> None:
        good = canonical(self.record(1))
        cases = {
            "empty": b"", "no JSON": b"{", "null": b"null", "list": b"[]", "number": b"1",
            "text": b'"record"', "line feed": good + b"\n", "space": good.replace(b":", b": ", 1),
            "repeated key": good[:-1] + b',"sequence":1}', "other order": json.dumps(
                self.record(1), separators=(",", ":")).encode(),
            "other encoding": good.decode().encode("utf-16"), "no text": b"\xff" + good,
            "lone surrogate": good.replace(b"key-1", b"\\ud800"),
            "float": good.replace(b'"revision":1', b'"revision":1.0'),
            "deep": b"[" * 100_000, "oversized": canonical(self.record(
                1, body={"text": "x" * RECORD_LIMIT}))}
        for name, data in cases.items():
            with self.subTest(name):
                self.fresh(name)
                self.write(file_name(1), data)
                self.assert_damaged("record_invalid")

    def test_fields_of_a_saved_record(self) -> None:
        cases = {
            "unknown field": {"extra": 1}, "kind": {"kind": "review_record"},
            "sequence": {"sequence": True}, "sequence text": {"sequence": "1"},
            "previous": {"previous": 1}, "record kind": {"record_kind": ""},
            "key": {"key": ["key-1"]}, "revision": {"revision": 0},
            "revision boolean": {"revision": True}, "time": {"recorded_at": "2026-01-02"},
            "body": {"body": []}, "version boolean": {"schema_version": True},
            "version text": {"schema_version": "1"}}
        for name, changes in cases.items():
            with self.subTest(name):
                self.fresh(name)
                self.write(file_name(1), canonical(self.record(1, **changes)))
                self.assert_damaged("record_invalid")
        for name in sorted(RECORD_FIELDS):
            with self.subTest(f"missing {name}"):
                self.fresh(f"missing {name}")
                record = self.record(1)
                del record[name]
                self.write(file_name(1), canonical(record))
                self.assert_damaged("record_invalid")

    def test_unknown_version_is_held_and_named(self) -> None:
        for name, changes in {"same fields": {}, "more fields": {"later": 1}}.items():
            with self.subTest(name):
                self.fresh(name)
                self.write(file_name(1), canonical(self.record(1, schema_version=2, **changes)))
                self.assert_damaged("unsupported_version")

    def test_order_inside_a_chain_whose_digests_fit(self) -> None:
        cases = {
            "wrong number": ([self.record(1), self.record(3)], "chain_broken"),
            "time goes back": ([self.record(2, sequence=1), self.record(
                2, key="key-b", recorded_at=at(1))], "time_earlier"),
            "revision repeated": ([self.record(1), self.record(2, key="key-1")],
                                  "revision_order"),
            "revision skipped": ([self.record(1), self.record(2, key="key-1", revision=3)],
                                 "revision_order"),
            "first revision": ([self.record(1, revision=2)], "revision_order")}
        for name, (records, reason) in cases.items():
            with self.subTest(name):
                self.fresh(name)
                head = self.forge(*records)[-1]
                self.assert_damaged(reason, head=head)

    def test_removed_last_record_needs_the_earlier_head(self) -> None:
        digests = self.fill()
        self.remove(3)
        self.assertEqual(self.open().head(), {"status": "unchanged", "head": digests[1]})
        before = tree(self.directory)
        for key in ("key-new", "key-1", "key-3"):
            with self.subTest(key):
                self.assertEqual(self.append(key, second=3, head=digests[2]),
                                 {"status": "stale_head", "head": digests[1]})
        self.assertEqual(tree(self.directory), before)

    def test_changed_last_record_and_new_chain_need_the_earlier_head(self) -> None:
        digests = self.fill()
        self.write(file_name(3), canonical(self.record(
            3, previous=digests[1], body={"text": "other"})))
        head = self.open().head()
        self.assertEqual(head["status"], "unchanged")
        self.assertEqual(self.append("key-new", second=4, head=digests[2]),
                         {"status": "stale_head", "head": head["head"]})
        for number in (1, 2, 3):
            self.remove(number)
        self.assertEqual(self.append("key-new", second=4, head=digests[2]),
                         {"status": "stale_head", "head": None})


class AppendTests(JournalFixture):
    def assert_answer(self, answer: Json, status: str, head: str | None) -> None:
        self.assertEqual(answer, {"status": status, "head": head})

    def test_equal_retry_returns_the_saved_record(self) -> None:
        digests = self.fill()
        before, saved = tree(self.directory), self.rows()[1]
        for name, head in {"head before the record": digests[0], "empty journal": None,
                           "present head": digests[2]}.items():
            for second in (0, 2, 9):
                with self.subTest(name, second=second):
                    self.assertEqual(self.append("key-2", second=second, head=head),
                                     {"status": "unchanged", "head": digests[2], **saved})
        self.assertEqual(tree(self.directory), before)

    def test_equal_retry_ignores_the_order_of_fields(self) -> None:
        head = self.append(body={"a": 1, "b": 2})["head"]
        self.assertEqual(self.append(body={"b": 2, "a": 1}, head=head)["status"], "unchanged")

    def test_equal_retry_of_a_list_that_the_canonical_form_sorts(self) -> None:
        body = {"measurements": {"input_cache_write": [{"ttl": "b"}, {"ttl": "a"}]}}
        head = self.append(body=body)["head"]
        self.assertEqual(self.append(body=body, head=head)["status"], "unchanged")

    def test_another_body_is_a_conflict(self) -> None:
        for name, first, second in (("text", {"v": "a"}, {"v": "b"}),
                                    ("type", {"v": 1}, {"v": True}),
                                    ("order", {"v": [1, 2]}, {"v": [2, 1]}),
                                    ("missing", {"v": None}, {})):
            with self.subTest(name):
                self.fresh(name)
                head = self.append(body=first)["head"]
                before = tree(self.directory)
                self.assert_answer(self.append(body=second, head=head), "conflict", head)
                self.assertEqual(tree(self.directory), before)

    def test_an_older_revision_with_another_body_is_a_conflict(self) -> None:
        head = self.append(revision=1)["head"]
        head = self.append(revision=2, body={"text": "second"}, head=head)["head"]
        self.assert_answer(self.append(revision=1, body={"text": "new"}, head=head),
                           "conflict", head)
        self.assertEqual(self.append(revision=1, head=head)["status"], "unchanged")

    def test_a_revision_must_be_the_next_one(self) -> None:
        self.assert_answer(self.append(revision=2), "stale_revision", None)
        head = self.append(revision=1)["head"]
        self.assert_answer(self.append(revision=3, head=head), "stale_revision", head)
        answer = self.append(revision=2, head=head)
        self.assertEqual(answer["status"], "appended")
        self.assertEqual(len(self.rows()), 2)

    def test_revisions_belong_to_one_kind_and_one_key(self) -> None:
        head = self.append("key-a", kind="seal")["head"]
        for kind, key in (("rebuttal", "key-a"), ("seal", "key-b")):
            answer = self.append(key, kind=kind, head=head)
            self.assertEqual(answer["status"], "appended")
            head = answer["head"]

    def test_an_unexpected_head_writes_nothing(self) -> None:
        digests = self.fill()
        before = tree(self.directory)
        for name, head in {"none": None, "earlier": digests[1], "unknown": "0" * 64}.items():
            for key in ("key-new", "key-3"):
                with self.subTest(name, key=key):
                    self.assert_answer(self.append(key, body={"text": "new"}, second=9, head=head),
                                       "stale_head", digests[2])
        self.assertEqual(self.append("key-1", second=9, head="0" * 64),
                         {"status": "stale_head", "head": digests[2]})
        self.assertEqual(tree(self.directory), before)

    def test_time_never_goes_back(self) -> None:
        head = self.append("key-1", second=5)["head"]
        self.assert_answer(self.append("key-2", second=4, head=head), "clock_earlier", head)
        self.assertEqual(len(self.rows()), 1)
        answer = self.append("key-2", second=5, head=head)
        self.assertEqual(answer["status"], "appended")

    def test_fractions_of_a_second_are_compared_exactly(self) -> None:
        def add(key: str, now: str, head: str | None) -> Json:
            return self.open().append("seal", key, 1, {}, now, head)

        head = add("key-1", "2026-01-02T00:00:00.00000005Z", None)["head"]
        self.assert_answer(add("key-2", "2026-01-02T00:00:00.00000004Z", head),
                           "clock_earlier", head)
        self.assert_answer(add("key-2", "2026-01-02T00:00:00Z", head), "clock_earlier", head)
        self.assertEqual(add("key-2", "2026-01-02T00:00:00.000000050Z", head)["status"],
                         "appended")

    def test_the_largest_record_has_one_mebibyte(self) -> None:
        room = RECORD_LIMIT - len(canonical(self.record(1, body={"text": ""})))
        with self.assertRaises(ValueError):
            self.append("key-1", body={"text": "x" * (room + 1)}, second=1)
        self.assertEqual(tree(self.directory), {})
        answer = self.append("key-1", body={"text": "x" * room}, second=1)
        self.assertEqual(answer["status"], "appended")
        self.assertEqual(self.path(1).stat().st_size, RECORD_LIMIT)
        self.assertEqual(len(self.rows()), 1)

    def test_every_accepted_depth_can_be_read_again(self) -> None:
        head, accepted = None, 0
        for depth in range(1, 40):
            body: Json = {}
            for _ in range(depth):
                body = {"in": body}
            try:
                answer = self.append(f"key-{depth}", body=body, head=head)
            except ValueError:
                continue
            self.assertEqual(answer["status"], "appended")
            head, accepted = answer["head"], accepted + 1
            self.assertEqual(self.open().head(), {"status": "unchanged", "head": head})
        self.assertGreater(accepted, 10)
        self.assertLess(accepted, 39)


class InputTests(JournalFixture):
    WRONG = (None, True, 1, [MARKER], {MARKER: 1}, (MARKER,), b"seal")

    def assert_invalid(self, **changes: Any) -> None:
        values = {"record_kind": "seal", "key": "key-a", "revision": 1, "body": {"text": "a"},
                  "now": at(0), "expected_head": None, **changes}
        with self.assertRaises(ValueError) as caught:
            self.open().append(**values)
        self.assertNotIn(MARKER, str(caught.exception))
        self.assertNotIn("\ud800", str(caught.exception))

    def test_wrong_types_and_values(self) -> None:
        circle: Json = {}
        circle["in"] = circle
        cases: dict[str, tuple[Any, ...]] = {
            "record_kind": (*self.WRONG, "", "\ud800"), "key": (*self.WRONG, "", "\ud800"),
            "revision": (None, True, False, 0, -1, 1.0, "1", [1], {MARKER: 1}),
            "body": (None, True, 1, MARKER, [{"text": MARKER}], ({},), {1: MARKER},
                     {"text": 1.5}, {"text": float("nan")}, {"text": (MARKER,)},
                     {"text": {MARKER}}, {"text": b"a"}, {"text": "\ud800"}, {"\ud800": 1},
                     {"in": {None: MARKER}}, circle),
            "now": (*self.WRONG, "", MARKER, "2026-01-02", "2026-01-02T00:00:00",
                    "2026-01-02T00:00:00+00:00", "2026-02-30T00:00:00Z", "2026-01-02T00:00:00Z\n"),
            "expected_head": (True, 0, 1, [MARKER], {MARKER: 1}, "", MARKER, "A" * 64, "0" * 63,
                              "0" * 64 + "\n")}
        for name, values in cases.items():
            for number, value in enumerate(values):
                with self.subTest(name, number=number):
                    self.assert_invalid(**{name: value})
        self.assertEqual(tree(self.directory), {})

    def test_invalid_input_is_refused_before_the_journal_is_read(self) -> None:
        self.write("notes.txt", b"")
        self.assert_invalid(revision=0)
        self.directory = self.base / "missing"
        self.assert_invalid(body=[])

    def test_directory_must_be_an_absolute_path(self) -> None:
        for number, value in enumerate((None, True, 1, [MARKER], {MARKER: 1}, b"/journal", "",
                                        "journal", Path("journal"), f"/{MARKER}\0",
                                        f"/{MARKER}\ud800")):
            with self.subTest(number=number), self.assertRaises(ValueError) as caught:
                journal.Journal(value)
            self.assertNotIn(MARKER, str(caught.exception))

    def test_a_path_object_that_gives_no_text_is_invalid_input(self) -> None:
        class Broken(os.PathLike):  # type: ignore[type-arg]
            def __init__(self, answer: Any) -> None:
                self.answer = answer

            def __fspath__(self) -> Any:
                if isinstance(self.answer, Exception):
                    raise self.answer
                return self.answer

        for number, answer in enumerate((None, 1, [MARKER], b"/journal", RuntimeError(MARKER),
                                         TypeError(MARKER), OSError(MARKER))):
            with self.subTest(number=number):
                with self.assertRaises(ValueError) as caught:
                    journal.Journal(Broken(answer))
                self.assertNotIn(MARKER, str(caught.exception))

    def test_directory_can_be_text_or_a_path(self) -> None:
        head = self.fill(1)[-1]
        for value in (self.directory, str(self.directory)):
            self.assertEqual(journal.Journal(value).head()["head"], head)


class DirectoryTests(JournalFixture):
    def test_directory_must_be_private_and_real(self) -> None:
        real = self.directory
        for mode in (0o755, 0o750, 0o701, 0o500):
            with self.subTest(oct(mode)):
                self.fresh(oct(mode))
                self.directory.chmod(mode)
                self.assert_unavailable()
        (self.base / "link").symlink_to(real)
        self.directory = self.base / "link"
        with self.subTest("link"):
            self.assert_unavailable()
        self.assertEqual(tree(real), {})

    def test_missing_directory_or_file_instead_is_unavailable(self) -> None:
        (self.base / "file").touch(0o600)
        for name in ("missing", "file", "file/journal"):
            with self.subTest(name):
                opened = journal.Journal(self.base / name)
                for answer in (opened.records(), opened.head(),
                               opened.append("seal", "key-a", 1, {}, at(0), None)):
                    self.assertEqual(answer, {"status": "journal_unavailable"})
        self.assertFalse((self.base / "missing").exists())

    def test_directory_of_another_user_is_unavailable(self) -> None:
        self.fill(1)
        other = os.getuid() + 1
        with mock.patch.object(os, "getuid", lambda: other), \
                mock.patch.object(os, "geteuid", lambda: other):
            self.assert_unavailable()

    def test_directory_must_be_outside_of_git(self) -> None:
        checkout, linked, bare = (self.private(name) for name in ("checkout", "linked", "bare"))
        for place in (checkout / ".git", bare):
            for name in ("objects", "refs"):
                (place / name).mkdir(parents=True)
            (place / "HEAD").write_text("ref: refs/heads/main\n")
        (linked / ".git").write_text(f"gitdir: {checkout}/.git/worktrees/linked\n")
        for place in (checkout, checkout / ".git", linked, bare):
            with self.subTest(place.name):
                (place / "deep").mkdir()
                self.directory = place / "deep" / "journal"
                self.directory.mkdir(mode=0o700)
                self.assert_unavailable()

    def test_directory_must_be_outside_of_the_log_store(self) -> None:
        store = self.private("store")
        (store / "runs").mkdir()
        self.directory = store / "journal"
        self.directory.mkdir(mode=0o700)
        with mock.patch.dict(os.environ, {"ORCHESTRAIL_LOG_ROOT": str(store)}):
            self.assert_unavailable()

    def test_an_unsafe_directory_is_not_even_listed(self) -> None:
        self.fill(1)
        self.directory.chmod(0o755)
        opened = self.open()
        with mock.patch.object(os, "listdir", side_effect=AssertionError("listed")):
            for answer in (opened.records(), opened.head(),
                           opened.append("seal", "key-1", 1, {"text": "key-1"}, at(1), None)):
                self.assertEqual(answer, {"status": "journal_unavailable"})

    def test_directory_is_checked_again_for_each_operation(self) -> None:
        self.fill(1)
        opened = self.open()
        self.directory.chmod(0o755)
        before = tree(self.directory)
        for answer in (opened.records(), opened.head(),
                       opened.append("seal", "key-new", 1, {}, at(9), None)):
            self.assertEqual(answer, {"status": "journal_unavailable"})
        self.assertEqual(tree(self.directory), before)

    @unittest.skipUnless(sys.platform == "darwin", "extended access lists of macOS")
    def test_directory_with_an_extended_access_list_takes_no_record(self) -> None:
        subprocess.run(["/bin/chmod", "+a", "everyone allow list", str(self.directory)],
                       check=True, timeout=PROCESS_LIMIT)
        self.assertEqual(self.append(), {"status": "journal_unavailable"})
        self.assertEqual(tree(self.directory), {})

    def test_directory_that_changes_before_the_install_takes_no_record(self) -> None:
        moved = self.base / "moved"

        def move() -> None:
            self.directory.rename(moved)
            self.directory.mkdir(mode=0o700)

        for name, change in {"mode": lambda: self.directory.chmod(0o755), "place": move}.items():
            with self.subTest(name):
                self.fresh(name)
                with at_first_sync(change):
                    self.assertEqual(self.append(), {"status": "journal_unavailable"})
                self.assertEqual(tree(self.directory), {})
        self.assertEqual(tree(moved), {})


class ReplacementTests(JournalFixture):
    """Replace the directory at each call of an operation."""

    OPERATIONS: dict[str, Callable[[Any], Json]] = {
        "append": lambda self: self.append(
            "key-2", second=2, head=digest(self.path(1).read_bytes())),
        "equal retry": lambda self: self.append("key-1", second=1),
        "records": lambda self: self.open().records(), "head": lambda self: self.open().head()}

    def prepare(self, name: str, *, is_healthy: bool) -> tuple[Path, Path]:
        """Fill a journal and return the places of its replacement and of the moved original."""
        self.fresh(f"{name} replacement")
        if is_healthy:
            head = self.append("key-1", body={"text": "other"})["head"]
            self.append("key-other", head=head)
        spare = self.directory
        self.fresh(name)
        self.fill(1)
        return spare, self.base / f"{name} moved"

    def calls(self, name: str, *, is_healthy: bool) -> Iterator[tuple[str, int, bool]]:
        """Name every call of an operation, before and after it takes effect."""
        label = f"{name} {is_healthy}"
        self.prepare(label, is_healthy=is_healthy)
        with Disk().watch() as disk:
            self.assertIn(self.OPERATIONS[name](self)["status"], ("appended", "unchanged"))
        for number in range(1, disk.calls + 1):
            for is_done_first in (False, True):
                yield f"{label} {number} {is_done_first}", number, is_done_first

    def test_no_answer_describes_a_directory_that_is_no_longer_in_place(self) -> None:
        for name, operation in self.OPERATIONS.items():
            for is_healthy in (False, True):
                refused = 0
                for label, number, is_done_first in self.calls(name, is_healthy=is_healthy):
                    with self.subTest(label):
                        spare, moved = self.prepare(label, is_healthy=is_healthy)

                        def swap(place: Path = self.directory, spare: Path = spare,
                                 moved: Path = moved) -> None:
                            place.rename(moved)
                            spare.rename(place)

                        before = tree(spare)
                        with Disk(number, is_done_first=is_done_first,
                                  actions=(swap,)).watch():
                            answer = operation(self)
                        if answer == {"status": "journal_unavailable"}:
                            refused += 1
                            self.assertEqual(tree(self.directory), before)
                        else:
                            # The replacement came first, so the answer is about it alone.
                            self.assertIn("head", answer)
                            self.assertEqual(answer["head"], self.open().head()["head"])
                            self.assertEqual(sorted(tree(moved)), [file_name(1)])
                with self.subTest(name, is_healthy=is_healthy):
                    self.assertGreater(refused, 5)

    def test_an_empty_replacement_looks_new_only_without_the_earlier_head(self) -> None:
        first = self.append("key-1", second=1)
        self.directory.rename(self.base / "moved")
        self.directory.mkdir(mode=0o700)
        self.assertEqual(self.append("key-1", second=1, head=first["head"]),
                         {"status": "stale_head", "head": None})
        self.assertEqual(tree(self.directory), {})
        self.assertEqual(self.append("key-1", second=1), first)
        self.assertEqual(first["status"], "appended")

    def test_a_directory_that_returns_was_the_only_one_in_use(self) -> None:
        for name, operation in self.OPERATIONS.items():
            self.fresh(f"{name} expected")
            self.fill(1)
            expected = operation(self)
            for label, number, is_done_first in self.calls(name, is_healthy=True):
                with self.subTest(label):
                    spare, moved = self.prepare(label, is_healthy=True)

                    def swap(place: Path = self.directory, spare: Path = spare,
                             moved: Path = moved) -> None:
                        place.rename(moved)
                        spare.rename(place)

                    def restore(place: Path = self.directory, spare: Path = spare,
                                moved: Path = moved) -> None:
                        if moved.exists():
                            place.rename(spare)
                            moved.rename(place)

                    before = tree(spare)
                    with Disk(number, is_done_first=is_done_first,
                              actions=(swap, restore)).watch():
                        answer = operation(self)
                    restore()
                    self.assertEqual(tree(spare), before)
                    if number > 1 or is_done_first:
                        self.assertIn(answer, (expected, {"status": "journal_unavailable"}))


class BoundaryTests(JournalFixture):
    """Let each call of a write fail once, before or after it took effect."""

    def saved(self) -> list[str]:
        """Return the digests of the chain and expect only staging files beside it."""
        rows = self.rows()
        names = set(tree(self.directory)) - {file_name(n) for n in range(1, len(rows) + 1)}
        for name in names:
            self.assertRegex(name, STAGING)
            self.assertEqual((self.directory / name).read_bytes(), b"")
        return [row["digest"] for row in rows]

    def boundaries(self, action: Callable[[], Any], prepare: Callable[[], Any], *,
                   error: BaseException | None = None,
                   name: str = "") -> Iterator[tuple[str, Disk]]:
        """Yield a prepared directory with a failing disk for each call that the action makes."""
        self.fresh(f"{name}counted")
        prepare()
        with Disk().watch() as disk:
            action()
        self.assertGreater(disk.calls, 5)
        for number in range(1, disk.calls + 1):
            for is_done_first in (False, True):
                label = f"{name}{'after' if is_done_first else 'before'} call {number}"
                self.fresh(label)
                prepare()
                yield label, Disk(number, is_done_first=is_done_first, error=error)

    def second(self) -> Json:
        return self.append("key-2", second=2, head=digest(self.path(1).read_bytes()))

    def test_a_failure_leaves_the_old_or_the_new_chain(self) -> None:
        lengths = set()
        for name, disk in self.boundaries(self.second, lambda: self.fill(1)):
            with self.subTest(name):
                first = digest(self.path(1).read_bytes())
                with disk.watch():
                    self.assertEqual(self.second(), {"status": "journal_unavailable"})
                chain = self.saved()
                self.assertEqual(chain[0], first)
                lengths.add(len(chain))
                answer = self.second()
                self.assertEqual(answer["status"], "appended" if len(chain) == 1 else "unchanged")
                self.assertEqual(answer["record"], self.record(2, previous=first))
                self.assertEqual(self.saved(), [first, answer["digest"]])
        self.assertEqual(lengths, {1, 2})

    def test_an_interruption_leaves_the_old_or_the_new_chain(self) -> None:
        lengths = set()
        for name, disk in self.boundaries(self.second, lambda: self.fill(1), error=Crash()):
            with self.subTest(name):
                with self.assertRaises(Crash), disk.watch():
                    self.second()
                length = len(self.saved())
                lengths.add(length)
                self.assertEqual(self.second()["status"],
                                 "appended" if length == 1 else "unchanged")
                self.assertEqual(len(self.saved()), 2)
        self.assertEqual(lengths, {1, 2})

    def test_a_failed_equal_retry_reports_no_success(self) -> None:
        for name, disk in self.boundaries(self.second, lambda: self.fill(2)):
            with self.subTest(name):
                before = tree(self.directory)
                with disk.watch():
                    self.assertEqual(self.second(), {"status": "journal_unavailable"})
                self.assertEqual(tree(self.directory), before)

    def test_no_failure_leaves_a_descriptor_open(self) -> None:
        for count in (1, 2):
            for error in (None, Crash()):
                for name, disk in self.boundaries(self.second, lambda: self.fill(count),
                                                  error=error, name=f"{count} {error!r} "):
                    with self.subTest(name):
                        before = open_descriptors()
                        try:
                            with disk.watch():
                                self.second()
                        except Crash:
                            pass
                        self.assertEqual(open_descriptors(), before)

    def test_an_unusual_mask_of_the_process_changes_no_mode(self) -> None:
        previous = os.umask(0o277)
        try:
            answer = self.append("key-1", second=1)
        finally:
            os.umask(previous)
        self.assertEqual(answer["status"], "appended")
        self.assertEqual(stat.S_IMODE(self.path(1).lstat().st_mode), 0o600)
        self.assertEqual(len(self.rows()), 1)

    def test_success_means_that_record_predecessor_and_directory_are_durable(self) -> None:
        self.fill(1)
        with Disk().watch() as disk:
            self.assertEqual(self.second()["status"], "appended")
        self.assertIn(inode(self.path(1)), disk.synced_before_install)
        self.assertIn(inode(self.path(2)), disk.synced)
        self.assertEqual(disk.synced[-1], inode(self.directory))
        with Disk().watch() as disk:
            self.assertEqual(self.second()["status"], "unchanged")
        self.assertIn(inode(self.path(2)), disk.synced)
        self.assertEqual(disk.synced[-1], inode(self.directory))

    def test_a_write_in_small_pieces_is_complete(self) -> None:
        real = os.write
        with mock.patch.object(os, "write", lambda descriptor, data: real(descriptor, data[:7])):
            self.assertEqual(self.append("key-1", second=1)["status"], "appended")
        self.assertEqual(self.rows()[0]["record"], self.record(1))

    def test_a_number_taken_before_the_install_is_a_stale_head(self) -> None:
        head = self.fill(1)[-1]
        with at_first_sync(lambda: self.append("key-other", second=1, head=head)):
            answer = self.append("key-2", second=2, head=head)
        rows = self.rows()
        self.assertEqual([row["record"]["key"] for row in rows], ["key-1", "key-other"])
        self.assertEqual(answer, {"status": "stale_head", "head": rows[-1]["digest"]})

    def test_a_number_taken_at_the_moment_of_the_install_is_a_stale_head(self) -> None:
        head = self.fill(1)[-1]
        real, waiting = atomic_filesystem._native_function, [True]

        def native(name: str, *arguments: Any, **options: Any) -> Any:
            if name in ("fclonefileat", "linkat") and waiting:
                waiting.clear()
                self.append("key-other", second=1, head=head)
            return real(name, *arguments, **options)

        with mock.patch.object(atomic_filesystem, "_native_function", native):
            answer = self.append("key-2", second=2, head=head)
        rows = self.rows()
        self.assertEqual([row["record"]["key"] for row in rows], ["key-1", "key-other"])
        self.assertEqual(answer, {"status": "stale_head", "head": rows[-1]["digest"]})

    def test_the_same_record_from_a_faster_writer_is_unchanged(self) -> None:
        head = self.fill(1)[-1]
        with at_first_sync(lambda: self.append("key-2", second=3, head=head)):
            answer = self.append("key-2", second=2, head=head)
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(answer, {"status": "unchanged", "head": rows[1]["digest"], **rows[1]})

    def test_a_link_at_the_next_number_is_never_followed(self) -> None:
        head = self.fill(1)[-1]
        outside = self.base / "outside"
        with at_first_sync(lambda: self.path(2).symlink_to(outside)):
            answer = self.append("key-2", second=2, head=head)
        self.assertEqual(answer, {"status": "journal_damaged", "reasons": ["record_invalid"]})
        self.assertFalse(outside.exists())
        self.assertTrue(self.path(2).is_symlink())


CHILD = """
import json, os, signal, sys
scripts, directory, stop, arguments = sys.argv[1:]
sys.path.insert(0, scripts)
import atomic_filesystem, retro_journal

def kill(*unused, **options):
    os.kill(os.getpid(), signal.SIGKILL)

real, waiting = os.fsync, [True]
def fsync(descriptor):
    if waiting:
        waiting.pop()
        print("ready", flush=True)
        sys.stdin.readline()
    real(descriptor)

if stop == "race":
    os.fsync = fsync
elif stop == "staged":
    os.unlink = kill
elif stop == "written":
    os.fsync = kill
elif stop == "installed":
    atomic_filesystem._check_result = kill
print(json.dumps(retro_journal.Journal(directory).append(*json.loads(arguments))), flush=True)
"""


class ProcessTests(JournalFixture):
    """Real processes, only where a race or a kill cannot be shown otherwise."""

    def spawn(self, stop: str, *arguments: Any) -> subprocess.Popen[str]:
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", CHILD, str(SCRIPTS), str(self.directory), stop,
             json.dumps(arguments)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.end, child)
        return child

    @staticmethod
    def end(child: subprocess.Popen[str]) -> None:
        if child.poll() is None:
            child.kill()
        child.communicate()

    def race(self, *calls: tuple[Any, ...]) -> list[Json]:
        """Release the writers together after each has read the same chain."""
        children = [self.spawn("race", *arguments) for arguments in calls]
        for child in children:
            assert child.stdout is not None
            self.assertEqual(child.stdout.readline(), "ready\n")
        for child in children:
            assert child.stdin is not None
            child.stdin.write("\n")
            child.stdin.flush()
        answers = []
        for child in children:
            output, _ = child.communicate(timeout=PROCESS_LIMIT)
            self.assertEqual(child.returncode, 0)
            answers.append(json.loads(output))
        return answers

    def test_one_of_two_writers_with_one_expected_head_succeeds(self) -> None:
        cases = {"other keys": (("key-a", {"v": 1}), ("key-b", {"v": 2}), "stale_head"),
                 "other bodies": (("key-a", {"v": 1}), ("key-a", {"v": 2}), "stale_head"),
                 "equal records": (("key-a", {"v": 1}), ("key-a", {"v": 1}), "unchanged")}
        for name, (one, two, loser) in cases.items():
            with self.subTest(name):
                self.fresh(name)
                head = self.fill(1)[-1]
                answers = self.race(*(("seal", key, 1, body, at(2), head)
                                      for key, body in (one, two)))
                self.assertEqual(sorted(answer["status"] for answer in answers),
                                 sorted(["appended", loser]))
                rows = self.rows()
                self.assertEqual(sorted(tree(self.directory)), [file_name(1), file_name(2)])
                winner = next(item for item in answers if item["status"] == "appended")
                self.assertEqual(winner["record"], rows[1]["record"])
                self.assertEqual({answer["head"] for answer in answers}, {rows[1]["digest"]})

    def test_a_killed_writer_leaves_a_chain_that_a_retry_completes(self) -> None:
        cases = {"written": (1, "appended"), "installed": (2, "unchanged")}
        if sys.platform == "darwin":
            cases["staged"] = (1, "appended")
        for stop, (length, status) in cases.items():
            with self.subTest(stop):
                self.fresh(stop)
                head = self.fill(1)[-1]
                call = ("seal", "key-2", 1, {"text": "key-2"}, at(2), head)
                child = self.spawn(stop, *call)
                output, _ = child.communicate(timeout=PROCESS_LIMIT)
                self.assertEqual((child.returncode, output), (-SIGKILL, ""))
                left = [name for name in tree(self.directory) if STAGING.fullmatch(name)]
                self.assertEqual(len(left), 1 if stop == "staged" else 0)
                self.assertEqual(len(self.rows()), length)
                answer = self.open().append(*call)
                self.assertEqual(answer["status"], status)
                self.assertEqual(answer["record"], self.record(2, previous=head))
                self.assertEqual(len(self.rows()), 2)


if __name__ == "__main__":
    unittest.main()
