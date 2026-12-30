#!/usr/bin/env python3
"""Offline checks for the private registry of finalization events."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import copy
from datetime import datetime, timedelta, timezone
import errno
import fcntl
import hashlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import shutil
from signal import SIGKILL
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
MODULE = SCRIPTS / "retro_events.py"
Json = dict[str, Any]
Action = Callable[[Any], Json]

START = datetime(2026, 1, 2, tzinfo=timezone.utc)
LEASE = 600
RESULT = b'{"finding":"none"}\n'
REGISTRY_FIELDS = {"schema_version", "kind", "revision", "project_id", "last_time", "clock",
                   "events", "reconciliation", "triage", "links", "cursors"}
PROCESS_LIMIT = 30


def load_module(path: Path) -> ModuleType | None:
    """Load the module under test, or None while its file does not exist."""
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


events: Any = load_module(MODULE)


def at(seconds: int) -> str:
    return (START + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def digest(value: str | bytes) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def event_key(generation: int = 1, *, task: str = "task-a") -> str:
    return digest(canonical({"project_id": "project-a", "task_id": task,
                             "generation": generation}))


def correction(decision: str, *, finish: str = "finish-1", seconds: int = 100) -> Json:
    return {"correction_id": f"{decision}-{finish}", "decision": decision,
            "finish_revision": digest(finish), "authority": "owner",
            "evidence_digest": digest(f"evidence of {decision}"), "recorded_at": at(seconds)}


def closure_proof(*facts: str, closure: str = "closure-1", finish: str = "finish-1",
                  task: str = "task-a", project: str = "project-a", created: int = 0,
                  corrections: tuple[Json, ...] = (), delivery: str = "provisional",
                  parent: str | None = "open", root: str = "/work/one") -> Json:
    """Build a proof by hand. A fact is written as its kind and a name, joined by a colon."""
    items = [{"kind": "closure", "digest": digest(closure)}]
    for fact in facts:
        kind, _, name = fact.partition(":")
        items.append({"kind": kind, "digest": digest(name)})
    items += [{"kind": "correction", "digest": digest(canonical(item))} for item in corrections]
    return {
        "schema_version": 1, "kind": "closure_proof", "project_id": project, "task_id": task,
        "mode": "managed", "spec_path": ".ai/specs/change.md", "task_path": ".ai/tasks/todo/change",
        "finish": {"closure_id": digest(closure), "created_at": at(created),
                   "revision": digest(finish), "source_digest": digest(f"record of {finish}")},
        "facts": sorted(items, key=lambda item: (item["kind"], item["digest"])),
        "delivery": {"status": delivery, "reason": None},
        "parent_run": {"status": parent, "reason": None if parent else "not_observed"},
        "corrections": list(corrections),
        "evidence": [{"role": "delivery_record", "digest": digest(f"record of {finish}"),
                      "path": f"{root}/record.json"},
                     {"role": "journal", "digest": digest(finish), "path": f"{root}/journal.json"}]}


FIRST = ("command_attempt:one", "stage_receipt:finalization")
MORE = (*FIRST, "stage_receipt:closure", "terminal_report:final")


def tree(directory: Path) -> dict[str, tuple[Any, ...]]:
    """Describe every entry except the lock file, which holds no data."""
    entries: dict[str, tuple[Any, ...]] = {}
    for path in sorted(directory.rglob("*")):
        name, info = path.relative_to(directory).as_posix(), path.lstat()
        if name == "lock":
            continue
        content = path.read_bytes() if stat.S_ISREG(info.st_mode) else None
        identity = (info.st_ino, info.st_mtime_ns) if content is not None else None
        entries[name] = (stat.S_IMODE(info.st_mode), content, identity)
    return entries


class Disk:
    """Watch the calls that make bytes durable and let one of them fail."""

    NAMES = ("write", "fsync", "replace", "rename")

    def __init__(self, fail_at: int | None = None, *, is_done_first: bool = False) -> None:
        self.fail_at, self.is_done_first = fail_at, is_done_first
        self.calls = 0
        self.synced: set[tuple[int, int]] = set()
        self.replaced: list[tuple[Path, set[tuple[int, int]]]] = []

    @contextmanager
    def watch(self) -> Iterator[Disk]:
        patches = [mock.patch.object(os, name, self._watched(name, getattr(os, name)))
                   for name in self.NAMES]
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
            is_failing = self.calls == self.fail_at
            if is_failing and not self.is_done_first:
                raise OSError(errno.ENOSPC, "no space left on device")
            before = set(self.synced)
            result = real(*arguments, **options)
            if name == "fsync":
                info = os.fstat(arguments[0])
                self.synced.add((info.st_dev, info.st_ino))
            elif name in ("replace", "rename"):
                self.replaced.append((Path(arguments[1]), before))
            if is_failing:
                raise OSError(errno.EIO, "input or output error")
            return result
        return call


def inode(path: Path) -> tuple[int, int]:
    info = path.stat()
    return info.st_dev, info.st_ino


class RegistryFixture(unittest.TestCase):
    """One empty private registry with predictable tokens."""

    def setUp(self) -> None:
        self.assertIsNotNone(events, "the event registry module does not exist")
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.directory = self.private("registry")
        self.tokens = (f"token-{number}" for number in itertools.count(1))
        self.registry = self.open()

    def private(self, name: str) -> Path:
        path = self.base / name
        path.mkdir(mode=0o700)
        return path

    def open(self, directory: Path | None = None) -> Any:
        return events.Registry(directory or self.directory, token_source=lambda: next(self.tokens))

    def document(self, directory: Path | None = None) -> Json:
        answer = self.open(directory).snapshot()
        self.assertEqual(answer["status"], "unchanged")
        return answer["registry"]

    def event(self, event_id: str | None = None) -> Json:
        found = [item for item in self.document()["events"]
                 if item["event_id"] == (event_id or event_key())]
        self.assertEqual(len(found), 1)
        return found[0]

    def latest(self, event_id: str | None = None) -> Json:
        return self.event(event_id)["versions"][-1]

    def assert_status(self, answer: Json, status: str, **fields: Any) -> Json:
        self.assertEqual(answer["status"], status, answer)
        self.assertLessEqual({"status", "event_id", "generation", "version"}, answer.keys())
        self.assertEqual({name: answer.get(name) for name in fields}, fields)
        return answer

    @contextmanager
    def assert_no_write(self) -> Iterator[None]:
        before = tree(self.directory)
        yield
        self.assertEqual(tree(self.directory), before)

    def assert_refused(self, status: str, action: Callable[[], Json]) -> Json:
        with self.assert_no_write():
            return self.assert_status(action(), status)

    def register(self, *facts: str, seconds: int = 0, **options: Any) -> Json:
        return self.registry.register(closure_proof(*facts, **options), at(seconds))

    def claim(self, version: int = 1, *, seconds: int = 0, event_id: str | None = None) -> str:
        answer = self.registry.claim(event_id or event_key(), version, at(seconds), LEASE)
        return self.assert_status(answer, "leased")["token"]

    def save(self, token: str, *, version: int = 1, data: bytes = RESULT, seconds: int = 1) -> Json:
        return self.registry.save_result(event_key(), version, token, data, at(seconds))

    def acknowledge(self, token: str, *, version: int = 1, result: str = digest(RESULT),
                    seconds: int = 2) -> Json:
        return self.registry.acknowledge(event_key(), version, token, result, at(seconds))

    def start(self, token: str, effect: str = "effect-1", *, version: int = 1,
              seconds: int = 1) -> Json:
        return self.registry.start_effect(event_key(), version, token, effect, at(seconds))

    def settle(self, effect: str = "effect-1", *, evidence: str = "settled",
               seconds: int = 2) -> Json:
        return self.registry.settle_effect(event_key(), effect, digest(evidence), at(seconds))

    def finish(self, *facts: str) -> str:
        """Register, lease and close the first version, and return its token."""
        self.assert_status(self.register(*facts), "created")
        token = self.claim()
        self.assert_status(self.save(token), "saved")
        self.assert_status(self.acknowledge(token), "acknowledged")
        return token

    def bring_to(self, state: str) -> str | None:
        """Bring the first version to a state and return its token, if it has one."""
        if state == "done":
            return self.finish(*FIRST)
        self.assert_status(self.register(*FIRST), "created")
        return self.claim() if state == "leased" else None

    def operations(self, registry: Any, token: str = "token-1") -> dict[str, Callable[[], Json]]:
        """Return every writing operation, each with valid arguments."""
        known, saved = event_key(), digest(RESULT)
        return {
            "register": lambda: registry.register(closure_proof(*MORE, finish="finish-2"), at(5)),
            "claim": lambda: registry.claim(known, 1, at(5), LEASE),
            "save_result": lambda: registry.save_result(known, 1, token, RESULT, at(5)),
            "acknowledge": lambda: registry.acknowledge(known, 1, token, saved, at(5)),
            "start_effect": lambda: registry.start_effect(known, 1, token, "effect-1", at(5)),
            "settle_effect": lambda: registry.settle_effect(known, "effect-1", saved, at(5)),
            "recover": lambda: registry.recover(at(5)),
            "confirm_clock": lambda: registry.confirm_clock(at(5), 1)}


class RegistrationTests(RegistryFixture):
    def test_one_proof_creates_one_pending_event_that_a_new_open_shows(self) -> None:
        proof = closure_proof(*FIRST)
        answer = self.registry.register(proof, at(5))
        self.assert_status(answer, "created", event_id=event_key(), generation=1, version=1)
        document = self.document()
        self.assertEqual(document.keys(), REGISTRY_FIELDS)
        self.assertEqual({name: document[name] for name in REGISTRY_FIELDS - {"events"}}, {
            "schema_version": 1, "kind": "event_registry", "revision": 1,
            "project_id": "project-a", "last_time": at(5), "clock": "ok",
            "reconciliation": [], "triage": [], "links": [], "cursors": []})
        self.assertEqual(document["events"], [{
            "event_id": event_key(), "project_id": "project-a", "task_id": "task-a",
            "generation": 1, "effects": [], "versions": [{
                "version": 1, "state": "pending", "proof_digest": digest(canonical(proof)),
                "finish_revision": digest("finish-1"), "closure_id": digest("closure-1"),
                "facts": proof["facts"], "mode": "managed", "spec_path": ".ai/specs/change.md",
                "delivery_status": "provisional", "parent_status": "open",
                "cost_status": "provisional", "registered_at": at(5), "lease": None,
                "result_digest": None}]}])

    def test_proof_bytes_are_kept_in_private_files(self) -> None:
        proof = closure_proof(*FIRST)
        self.registry.register(proof, at(0))
        saved = self.directory / "proofs" / digest(canonical(proof))
        self.assertEqual(saved.read_bytes(), canonical(proof))
        for path in self.directory.rglob("*"):
            with self.subTest(path.name):
                expected = 0o700 if path.is_dir() else 0o600
                self.assertEqual(stat.S_IMODE(path.lstat().st_mode), expected)

    def test_new_directory_is_an_empty_registry(self) -> None:
        document = self.document()
        self.assertEqual(document.keys(), REGISTRY_FIELDS)
        self.assertEqual((document["events"], document["project_id"], document["last_time"]),
                         ([], None, None))
        self.assertEqual(tree(self.directory), {})

    def test_equal_proof_from_another_checkout_changes_nothing(self) -> None:
        self.register(*FIRST)
        for options in ({}, {"root": "/work/two"}, {"root": "/archive/one"}):
            with self.subTest(options), self.assert_no_write():
                answer = self.register(*FIRST, seconds=50, **options)
                self.assert_status(answer, "unchanged", event_id=event_key(), generation=1,
                                   version=1)

    def test_other_observations_of_the_same_finish_change_nothing(self) -> None:
        self.register(*FIRST)
        proof = closure_proof(*FIRST, parent="closed")
        proof["finish"]["source_digest"] = digest("a later delivery record")
        self.assert_refused("unchanged", lambda: self.registry.register(proof, at(1)))

    def test_each_task_has_its_own_event(self) -> None:
        self.register(*FIRST)
        answer = self.register(*FIRST, task="task-b", closure="closure-b", finish="finish-b")
        self.assert_status(answer, "created", event_id=event_key(task="task-b"), generation=1)
        self.assertEqual({item["event_id"] for item in self.document()["events"]},
                         {event_key(), event_key(task="task-b")})

    def test_statuses_of_the_proof_are_kept_and_the_cost_stays_provisional(self) -> None:
        cases = itertools.product(("not_managed", "provisional", "complete", "abandoned"),
                                  ("open", "closed", None))
        for number, (delivery, parent) in enumerate(cases):
            with self.subTest(delivery=delivery, parent=parent):
                task = f"task-{number}"
                self.register(*FIRST, task=task, closure=task, delivery=delivery, parent=parent)
                version = self.latest(event_key(task=task))
                self.assertEqual((version["delivery_status"], version["parent_status"],
                                  version["cost_status"]), (delivery, parent, "provisional"))

    def test_more_facts_replace_the_version_in_every_state(self) -> None:
        for state in ("pending", "leased", "done"):
            with self.subTest(state):
                self.directory = self.private(state)
                self.registry = self.open()
                token = self.bring_to(state)
                answer = self.register(*MORE, finish="finish-2", delivery="complete", seconds=3)
                self.assert_status(answer, "superseded", event_id=event_key(), generation=1,
                                   version=2)
                old, new = self.event()["versions"]
                self.assertEqual((old["state"], new["state"]), ("superseded", "pending"))
                self.assertEqual(old["result_digest"], digest(RESULT) if state == "done" else None)
                self.assertEqual((new["lease"], new["result_digest"], new["delivery_status"]),
                                 (None, None, "complete"))
                if token:
                    self.assert_refused("stale_token", lambda: self.acknowledge(token, seconds=4))

    def test_earlier_proof_changes_nothing_in_any_state(self) -> None:
        for state in ("pending", "leased", "done"):
            with self.subTest(state):
                self.directory = self.private(state)
                self.registry = self.open()
                self.bring_to(state)
                for facts in (FIRST[:1], ()):
                    with self.assert_no_write():
                        answer = self.register(*facts, finish="finish-0", seconds=9)
                        self.assert_status(answer, "unchanged", version=1)
                self.assertEqual(self.latest()["state"], state)

    def test_replay_after_the_terminal_version_is_done_queues_nothing(self) -> None:
        self.register(*FIRST)
        self.register(*MORE, finish="finish-2", delivery="complete")
        token = self.claim(2)
        self.save(token, version=2)
        self.assert_status(self.acknowledge(token, version=2), "acknowledged")
        with self.assert_no_write():
            self.assert_status(self.register(*FIRST, seconds=9), "unchanged", version=2)
        self.assertEqual([item["state"] for item in self.event()["versions"]],
                         ["superseded", "done"])

    def test_contradictory_evidence_is_recorded_once_and_keeps_the_version(self) -> None:
        cases = {"equal facts with other finish bytes": (FIRST, "finish-2"),
                 "facts that are not comparable": ((FIRST[0], "stage_receipt:other"), "finish-1")}
        for state, (name, (facts, finish)) in itertools.product(
                ("pending", "leased", "done"), cases.items()):
            with self.subTest(state=state, case=name):
                self.directory = self.private(f"{state} {name}")
                self.registry = self.open()
                self.bring_to(state)
                event = self.event()
                proof = closure_proof(*facts, finish=finish)
                answer = self.registry.register(proof, at(3))
                self.assert_status(answer, "reconciliation_required", event_id=event_key(),
                                   generation=1, version=1)
                self.assertEqual(self.event(), event)
                [item] = self.document()["reconciliation"]
                self.assertEqual((item["event_id"], item["version"], item["proof_digest"],
                                  item["finish_revision"], item["reason"], item["recorded_at"]),
                                 (event_key(), 1, digest(canonical(proof)), digest(finish),
                                  answer["reason"], at(3)))
                self.assertTrue((self.directory / "proofs" / item["proof_digest"]).is_file())
                with self.assert_no_write():
                    again = self.registry.register(proof, at(4))
                    self.assert_status(again, "reconciliation_required", reason=item["reason"])

    def test_two_kinds_of_contradiction_have_different_reasons(self) -> None:
        self.register(*FIRST)
        self.register(*FIRST, finish="finish-2")
        self.register("stage_receipt:other")
        self.assertEqual([item["reason"] for item in self.document()["reconciliation"]],
                         ["finish_changed", "facts_incomparable"])

    def test_abandonment_is_extended_only_by_more_facts(self) -> None:
        self.register(*FIRST, "abandonment:stop", delivery="abandoned")
        with self.subTest("without the abandonment"):
            answer = self.register(*MORE, finish="finish-2", delivery="complete")
            self.assert_status(answer, "reconciliation_required", version=1)
        with self.subTest("with the abandonment"):
            answer = self.register(*FIRST, "abandonment:stop", "command_attempt:two",
                                   finish="finish-2", delivery="abandoned")
            self.assert_status(answer, "superseded", version=2)

    def test_proof_of_another_project_is_rejected(self) -> None:
        self.register(*FIRST)
        with self.assert_no_write(), self.assertRaises(ValueError):
            self.register(*FIRST, project="project-b")

    def test_time_with_a_fraction_is_accepted(self) -> None:
        proof = closure_proof(*FIRST)
        proof["finish"]["created_at"] = "2026-01-02T00:00:00.123456Z"
        self.assert_status(self.registry.register(proof, at(0)), "created")

    def test_malformed_proof_is_rejected_before_any_write(self) -> None:
        def changed(*path: Any, value: Any) -> Json:
            proof = closure_proof(*FIRST, corrections=(correction("defect"),))
            target: Any = proof
            for name in path[:-1]:
                target = target[name]
            target[path[-1]] = value
            return proof

        fact = {"kind": "closure", "digest": digest("closure-1")}
        incomplete = closure_proof(*FIRST)
        del incomplete["evidence"]
        cases = {
            "nothing": None, "list": [], "empty": {}, "missing field": incomplete,
            "unknown field": changed("note", value="x"),
            "unknown version": changed("schema_version", value=2),
            "boolean version": changed("schema_version", value=True),
            "other kind": changed("kind", value="closure"),
            "empty project": changed("project_id", value=""),
            "missing task": changed("task_id", value=None),
            "unknown mode": changed("mode", value="automatic"),
            "empty path": changed("spec_path", value=""),
            "absolute specification path": changed("spec_path", value="/work/change.md"),
            "absolute task path": changed("task_path", value="/work/change"),
            "short digest": changed("finish", "revision", value="abc"),
            "upper-case digest": changed("finish", "closure_id", value="A" * 64),
            "local time": changed("finish", "created_at", value="2026-01-02T00:00:00"),
            "other time zone": changed("finish", "created_at", value="2026-01-02T00:00:00+02:00"),
            "other spelling of UTC": changed("finish", "created_at",
                                             value="2026-01-02T00:00:00+00:00"),
            "impossible time": changed("finish", "created_at", value="2026-02-30T00:00:00Z"),
            "unknown finish field": changed("finish", "note", value="x"),
            "no facts": changed("facts", value=[]),
            "repeated fact": changed("facts", value=[fact, fact]),
            "unknown fact": changed("facts", 0, "kind", value="guess"),
            "no closure fact": changed("facts", value=[{**fact, "kind": "command_attempt"}]),
            "fact of another closure": changed("facts", value=[{**fact, "digest": digest("x")}]),
            "unknown delivery": changed("delivery", "status", value="done"),
            "unknown parent": changed("parent_run", "status", value="lost"),
            "unknown decision": changed("corrections", 0, "decision", value="maybe"),
            "no authority": changed("corrections", 0, "authority", value=""),
            "correction without time": changed("corrections", 0, "recorded_at", value=None),
            "unknown evidence": changed("evidence", 0, "role", value="log"),
            "evidence without digest": changed("evidence", 0, "digest", value=None),
            "relative evidence path": changed("evidence", 0, "path", value="record.json")}
        for name, proof in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.registry.register(proof, at(0))
        self.assertEqual(tree(self.directory), {})

    def test_input_is_not_changed_or_shared(self) -> None:
        proof = closure_proof(*FIRST)
        original = copy.deepcopy(proof)
        self.registry.register(proof, at(0))
        self.assertEqual(proof, original)
        self.registry.snapshot()["registry"]["events"].clear()
        self.assertEqual(len(self.document()["events"]), 1)


class GenerationTests(RegistryFixture):
    def reopen(self, *, seconds: int = 100, **options: Any) -> Json:
        reopened = correction("reopened", seconds=seconds, **options)
        return self.register(*FIRST, corrections=(reopened,), seconds=seconds)

    def second(self, *, created: int = 200, seconds: int = 300, **options: Any) -> Json:
        return self.register(*FIRST, closure="closure-2", finish="finish-2", created=created,
                             seconds=seconds, **options)

    def test_defect_is_a_new_version_of_the_old_event(self) -> None:
        self.finish(*FIRST)
        answer = self.register(*FIRST, corrections=(correction("defect"),), seconds=100)
        self.assert_status(answer, "superseded", event_id=event_key(), generation=1, version=2)
        self.assertEqual(len(self.document()["events"]), 1)

    def test_closure_after_a_proven_reopening_creates_the_next_generation(self) -> None:
        self.finish(*FIRST)
        self.assert_status(self.reopen(), "superseded", event_id=event_key(), version=2)
        old = self.event()
        self.assert_status(self.second(), "created", event_id=event_key(2), generation=2, version=1)
        self.assertNotEqual(event_key(), event_key(2))
        self.assertEqual(self.event(), old)
        self.assertEqual(self.latest(event_key(2))["state"], "pending")
        with self.assert_no_write():
            self.assert_status(self.second(seconds=400), "unchanged", generation=2, version=1)

    def test_closure_without_a_proven_reopening_creates_nothing(self) -> None:
        own = (correction("reopened"),)
        cases: dict[str, tuple[Callable[[], Any], Json]] = {
            "no correction": (lambda: None, {}),
            "defect only": (lambda: self.register(
                *FIRST, corrections=(correction("defect"),), seconds=100), {}),
            "created before the reopening": (self.reopen, {"created": 99}),
            "created at the same instant": (self.reopen, {"created": 100}),
            "reopening of another finish": (lambda: self.reopen(finish="finish-9"), {}),
            "reopening stated only by the new closure": (lambda: None, {"corrections": own})}
        for name, (prepare, options) in cases.items():
            with self.subTest(name):
                self.directory = self.private(name)
                self.registry = self.open()
                self.register(*FIRST)
                prepare()
                self.assert_refused("reopening_unproven", lambda: self.second(**options))

    def test_one_reopening_permits_one_generation(self) -> None:
        self.register(*FIRST)
        self.reopen()
        self.second()

        def third() -> Json:
            return self.register(*FIRST, closure="closure-3", finish="finish-3", created=500,
                                 seconds=600)

        self.assert_refused("reopening_unproven", third)
        reopened = correction("reopened", finish="finish-2", seconds=400)
        self.assert_status(self.second(corrections=(reopened,), seconds=450), "superseded",
                           generation=2, version=2)
        self.assert_status(third(), "created", event_id=event_key(3), generation=3, version=1)

    def test_older_generation_keeps_its_own_history(self) -> None:
        self.register(*FIRST)
        self.reopen()
        self.second()
        newer = self.event(event_key(2))
        with self.assert_no_write():
            self.assert_status(self.register(*FIRST, seconds=400), "unchanged", generation=1,
                               version=2)
        both = (correction("reopened"), correction("defect"))
        answer = self.register(*FIRST, corrections=both, seconds=500)
        self.assert_status(answer, "superseded", event_id=event_key(), generation=1, version=3)
        self.assertEqual(self.event(event_key(2)), newer)


class LeaseTests(RegistryFixture):
    def test_result_is_stored_and_acknowledged_under_the_active_token(self) -> None:
        self.register(*FIRST)
        answer = self.registry.claim(event_key(), 1, at(10), LEASE)
        self.assert_status(answer, "leased", event_id=event_key(), generation=1, version=1,
                           token="token-1", expires_at=at(10 + LEASE))
        self.assertEqual(self.latest()["lease"], {
            "token": "token-1", "claimed_at": at(10), "expires_at": at(10 + LEASE)})
        self.assertEqual(self.latest()["state"], "leased")
        self.assert_status(self.save("token-1", seconds=11), "saved", version=1,
                           result_digest=digest(RESULT))
        self.assertEqual(self.latest()["state"], "leased")
        self.assertEqual((self.directory / "results" / digest(RESULT)).read_bytes(), RESULT)
        self.assert_status(self.acknowledge("token-1", seconds=12), "acknowledged", version=1,
                           result_digest=digest(RESULT))
        self.assertEqual((self.latest()["state"], self.latest()["result_digest"]),
                         ("done", digest(RESULT)))

    def test_default_tokens_are_long_and_fresh(self) -> None:
        registry = events.Registry(self.directory)
        registry.register(closure_proof(*FIRST), at(0))
        first = registry.claim(event_key(), 1, at(0), LEASE)["token"]
        registry.recover(at(LEASE))
        second = registry.claim(event_key(), 1, at(LEASE), LEASE)["token"]
        self.assertNotEqual(first, second)
        self.assertGreaterEqual(min(len(first), len(second)), 32)

    def test_only_the_current_pending_version_can_be_leased(self) -> None:
        def claim(event_id: str, version: int) -> Callable[[], Json]:
            return lambda: self.registry.claim(event_id, version, at(5), LEASE)

        self.assert_refused("not_pending", claim(event_key(), 1))
        self.register(*FIRST)
        self.register(*MORE, finish="finish-2")
        for name, event_id, version in (("superseded", event_key(), 1), ("future", event_key(), 3),
                                        ("unknown", digest("unknown"), 1)):
            with self.subTest(name):
                self.assert_refused("not_pending", claim(event_id, version))
        token = self.claim(2)
        with self.subTest("leased"):
            self.assert_refused("not_pending", claim(event_key(), 2))
        self.save(token, version=2)
        self.acknowledge(token, version=2)
        with self.subTest("done"):
            self.assert_refused("not_pending", claim(event_key(), 2))

    def test_equal_repetition_returns_the_saved_result(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.save(token)
        with self.assert_no_write():
            self.assert_status(self.save(token), "saved", result_digest=digest(RESULT))
        self.acknowledge(token)
        with self.assert_no_write():
            self.assert_status(self.acknowledge(token, seconds=LEASE + 5), "acknowledged",
                               version=1, result_digest=digest(RESULT))

    def test_only_one_result_is_accepted_for_a_version(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.assert_refused("digest_mismatch", lambda: self.acknowledge(token))
        self.save(token)
        self.assert_refused("digest_mismatch", lambda: self.save(token, data=b"other"))
        self.assert_refused("digest_mismatch",
                            lambda: self.acknowledge(token, result=digest(b"other")))
        self.acknowledge(token)
        self.assert_refused("digest_mismatch",
                            lambda: self.acknowledge(token, result=digest(b"other")))
        self.assertEqual(self.latest()["result_digest"], digest(RESULT))

    def assert_stale(self, token: str, *, version: int = 1, seconds: int = 3) -> None:
        actions = {"save": self.save, "acknowledge": self.acknowledge, "effect": self.start}
        for name, action in actions.items():
            with self.subTest(name, token=token, version=version):
                self.assert_refused("stale_token",
                                    lambda: action(token, version=version, seconds=seconds))

    def test_token_of_another_lease_changes_nothing(self) -> None:
        self.register(*FIRST)
        self.assert_stale("token-1")
        self.claim()
        self.assert_stale("token-9")
        self.assert_stale("token-1", version=2)

    def test_token_ends_exactly_at_its_expiry(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.assert_stale(token, seconds=LEASE)
        self.assert_status(self.save(token, seconds=LEASE - 1), "saved")
        self.assert_stale(token, seconds=LEASE)

    def test_token_of_a_closed_version_permits_no_more_work(self) -> None:
        token = self.finish(*FIRST)
        self.assert_refused("stale_token", lambda: self.save(token, seconds=3))
        self.assert_refused("stale_token", lambda: self.start(token, seconds=3))

    def test_token_from_before_a_recovery_changes_nothing(self) -> None:
        self.register(*FIRST)
        old = self.claim()
        self.assert_status(self.registry.recover(at(LEASE)), "recovered")
        self.assert_stale(old, seconds=LEASE)
        self.claim(seconds=LEASE)
        self.assert_stale(old, seconds=LEASE + 1)

    def test_more_evidence_during_a_lease_leaves_the_successor_pending(self) -> None:
        self.register(*FIRST)
        old = self.claim()
        self.save(old)
        answer = self.register(*MORE, finish="finish-2", delivery="complete", seconds=2)
        self.assert_status(answer, "superseded", event_id=event_key(), version=2)
        self.assert_stale(old)
        self.assert_stale(old, version=2)
        self.assertEqual((self.event()["event_id"], self.latest()["state"]),
                         (event_key(), "pending"))
        self.claim(2, seconds=4)
        self.assert_stale(old, version=2, seconds=5)

    def test_malformed_arguments_are_rejected_before_any_write(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        known, saved, registry = event_key(), digest(RESULT), self.registry
        cases: dict[str, Callable[[], Any]] = {
            "event": lambda: registry.claim("", 1, at(1), LEASE),
            "version zero": lambda: registry.claim(known, 0, at(1), LEASE),
            "boolean version": lambda: registry.claim(known, True, at(1), LEASE),
            "no duration": lambda: registry.claim(known, 1, at(1), 0),
            "negative duration": lambda: registry.claim(known, 1, at(1), -1),
            "boolean duration": lambda: registry.claim(known, 1, at(1), True),
            "fractional duration": lambda: registry.claim(known, 1, at(1), 1.5),
            "endless duration": lambda: registry.claim(known, 1, at(1), 10 ** 15),
            "time": lambda: registry.claim(known, 1, "yesterday", LEASE),
            "missing time": lambda: registry.recover(None),
            "local time": lambda: registry.recover("2026-01-02T00:00:00"),
            "empty token": lambda: registry.save_result(known, 1, "", RESULT, at(1)),
            "missing token": lambda: registry.save_result(known, 1, None, RESULT, at(1)),
            "empty result": lambda: registry.save_result(known, 1, token, b"", at(1)),
            "text result": lambda: registry.save_result(known, 1, token, "text", at(1)),
            "result digest": lambda: registry.acknowledge(known, 1, token, "abc", at(1)),
            "effect": lambda: registry.start_effect(known, 1, token, "", at(1)),
            "settled effect": lambda: registry.settle_effect(known, None, saved, at(1)),
            "evidence": lambda: registry.settle_effect(known, "effect-1", None, at(1)),
            "revision": lambda: registry.confirm_clock(at(1), "2")}
        for name, action in cases.items():
            with self.subTest(name), self.assert_no_write(), self.assertRaises(ValueError):
                action()


class RecoveryTests(RegistryFixture):
    def test_saved_result_closes_the_version_at_expiry(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.save(token)
        self.registry = self.open()
        self.assert_refused("unchanged", lambda: self.registry.recover(at(LEASE - 1)))
        self.assert_status(self.registry.recover(at(LEASE)), "recovered")
        self.assertEqual((self.latest()["state"], self.latest()["result_digest"]),
                         ("done", digest(RESULT)))
        with self.subTest("the consumer asks again"), self.assert_no_write():
            self.assert_status(self.acknowledge(token, seconds=LEASE + 1), "acknowledged",
                               result_digest=digest(RESULT))

    def test_lease_without_a_result_becomes_pending_again(self) -> None:
        self.register(*FIRST)
        first = self.claim()
        self.assert_status(self.registry.recover(at(LEASE)), "recovered")
        self.assertEqual((self.latest()["state"], self.latest()["lease"]), ("pending", None))
        self.assertNotEqual(self.claim(seconds=LEASE), first)

    def test_all_expired_leases_change_in_one_replacement(self) -> None:
        self.register(*FIRST)
        self.register(*FIRST, task="task-b", closure="closure-b", finish="finish-b")
        self.save(self.claim())
        self.claim(event_id=event_key(task="task-b"), seconds=1)
        revision = self.document()["revision"]
        with Disk().watch() as disk:
            answer = self.registry.recover(at(LEASE + 1))
        self.assertEqual(len(disk.replaced), 1)
        self.assertEqual(self.document()["revision"], revision + 1)
        self.assertEqual({item["event_id"]: item["state"] for item in answer["events"]},
                         {event_key(): "done", event_key(task="task-b"): "pending"})

    def test_unsettled_effect_holds_an_expired_lease(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.assert_status(self.start(token), "saved", version=1)
        self.assert_refused("effects_outstanding", lambda: self.registry.recover(at(LEASE)))
        self.assert_refused("not_pending",
                            lambda: self.registry.claim(event_key(), 1, at(LEASE), LEASE))
        self.assertEqual(self.latest()["state"], "leased")
        self.assert_status(self.settle(seconds=LEASE + 1), "settled")
        self.assert_status(self.registry.recover(at(LEASE + 2)), "recovered")
        self.assertEqual(self.latest()["state"], "pending")

    def test_held_event_does_not_stop_the_recovery_of_others(self) -> None:
        self.register(*FIRST)
        self.register(*FIRST, task="task-b", closure="closure-b", finish="finish-b")
        self.start(self.claim())
        self.claim(event_id=event_key(task="task-b"), seconds=1)
        answer = self.assert_status(self.registry.recover(at(LEASE + 1)), "recovered")
        self.assertEqual(answer["held"], [event_key()])
        self.assertEqual(self.latest(event_key(task="task-b"))["state"], "pending")

    def test_saved_result_closes_the_version_despite_an_unsettled_effect(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.start(token)
        self.save(token)
        self.assert_status(self.registry.recover(at(LEASE)), "recovered")
        self.assertEqual(self.latest()["state"], "done")

    def test_unsettled_effect_holds_every_successor(self) -> None:
        self.register(*FIRST)
        self.start(self.claim())
        self.register(*MORE, finish="finish-2", seconds=2)

        def claim() -> Json:
            return self.registry.claim(event_key(), 2, at(3), LEASE)

        self.assert_refused("effects_outstanding", claim)
        self.assert_status(self.settle(seconds=3), "settled")
        self.assert_status(claim(), "leased")

    def test_effect_is_stored_and_started_only_once(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.assert_status(self.start(token), "saved")
        [effect] = self.event()["effects"]
        self.assertEqual(effect, {"effect_id": "effect-1", "version": 1, "started_at": at(1),
                                  "settled_at": None, "evidence_digest": None})
        self.assert_refused("effects_outstanding", lambda: self.start(token))
        self.assert_status(self.settle(), "settled")
        [effect] = self.event()["effects"]
        self.assertEqual((effect["settled_at"], effect["evidence_digest"]),
                         (at(2), digest("settled")))
        self.assert_refused("unchanged", lambda: self.start(token, seconds=3))

    def test_settlement_is_final(self) -> None:
        self.register(*FIRST)
        self.assert_refused("not_pending", self.settle)
        self.start(self.claim())
        self.assert_refused("not_pending", lambda: self.settle("effect-9"))
        self.settle()
        self.assert_refused("settled", lambda: self.settle(seconds=3))
        self.assert_refused("digest_mismatch", lambda: self.settle(evidence="other", seconds=3))


class ClockTests(RegistryFixture):
    def make_uncertain(self) -> int:
        """Lease at one hour, then observe an earlier time. Return the stored revision."""
        self.register(*FIRST, seconds=3600)
        self.claim(seconds=3600)
        self.assert_status(self.registry.recover(at(3000)), "clock_uncertain")
        document = self.document()
        self.assertEqual((document["clock"], document["last_time"]), ("uncertain", at(3600)))
        return document["revision"]

    def test_earlier_time_suspends_claims_until_it_is_confirmed(self) -> None:
        self.register(*FIRST, seconds=100)

        def claim(seconds: int) -> Json:
            return self.registry.claim(event_key(), 1, at(seconds), LEASE)

        self.assert_status(claim(99), "clock_uncertain")
        self.assertEqual(self.latest()["state"], "pending")
        for seconds in (99, 100, 5000):
            with self.subTest(seconds):
                self.assert_refused("clock_uncertain", lambda: claim(seconds))
                self.assert_refused("clock_uncertain", lambda: self.registry.recover(at(seconds)))
        revision = self.document()["revision"]
        self.assert_status(self.registry.confirm_clock(at(150), revision), "settled")
        self.assert_status(claim(151), "leased")

    def test_equal_time_is_accepted(self) -> None:
        self.register(*FIRST, seconds=100)
        self.claim(seconds=100)
        self.assertEqual(self.document()["clock"], "ok")

    def test_evidence_is_still_accepted_and_the_jump_is_recorded(self) -> None:
        self.register(*FIRST, seconds=100)
        answer = self.register(*MORE, finish="finish-2", seconds=50)
        self.assert_status(answer, "superseded", version=2)
        document = self.document()
        self.assertEqual((document["clock"], document["last_time"]), ("uncertain", at(100)))

    def test_running_consumer_can_store_its_result(self) -> None:
        self.make_uncertain()
        self.assert_status(self.save("token-1", seconds=3001), "saved")
        self.assert_status(self.acknowledge("token-1", seconds=3002), "acknowledged")

    def test_earlier_time_does_not_revive_an_expired_token(self) -> None:
        self.register(*FIRST)
        token = self.claim()
        self.register(*FIRST, task="task-b", closure="closure-b", seconds=LEASE)
        self.assert_refused("stale_token", lambda: self.save(token, seconds=5))

    def test_confirmation_needs_the_expected_revision(self) -> None:
        revision = self.make_uncertain()
        for wrong in (revision - 1, revision + 1):
            with self.subTest(wrong):
                self.assert_refused("clock_uncertain",
                                    lambda: self.registry.confirm_clock(at(3000), wrong))

    def test_confirmation_limits_an_open_lease_to_its_original_duration(self) -> None:
        for name, now, expiry in (("earlier than the claim", 3000, 3000 + LEASE),
                                  ("during the lease", 3700, 3600 + LEASE),
                                  ("after the expiry", 9000, 3600 + LEASE)):
            with self.subTest(name):
                self.directory = self.private(name)
                self.tokens = (f"token-{number}" for number in itertools.count(1))
                self.registry = self.open()
                revision = self.make_uncertain()
                self.assert_status(self.registry.confirm_clock(at(now), revision), "settled")
                document = self.document()
                self.assertEqual((document["clock"], document["last_time"]), ("ok", at(now)))
                self.assertEqual(self.latest()["lease"]["expires_at"], at(expiry))
                self.assertEqual(self.latest()["state"], "leased")

    def test_confirmation_of_a_certain_clock_changes_nothing(self) -> None:
        self.register(*FIRST)
        for revision in (1, 9):
            self.assert_refused("unchanged",
                                lambda: self.registry.confirm_clock(at(1), revision))


class DirectoryTests(RegistryFixture):
    def assert_unusable(self, directory: Any) -> None:
        with self.assertRaises((ValueError, OSError, events.Blocked)):
            events.Registry(directory).register(closure_proof(*FIRST), at(0))

    def test_directory_must_be_private_and_real(self) -> None:
        for mode in (0o755, 0o750, 0o701, 0o500):
            with self.subTest(oct(mode)):
                path = self.private(oct(mode))
                path.chmod(mode)
                with self.assertRaises(events.Blocked):
                    events.Registry(path)
                self.assertEqual(list(path.iterdir()), [])
        link, file = self.base / "link", self.base / "file"
        link.symlink_to(self.directory)
        file.touch(0o600)
        cases = {"link": link, "file": file, "missing": self.base / "missing",
                 "relative": Path("registry"), "empty": ""}
        for name, path in cases.items():
            with self.subTest(name):
                self.assert_unusable(path)
        self.assertFalse((self.base / "missing").exists())

    def test_directory_must_be_outside_of_git(self) -> None:
        checkout, linked, bare = (self.private(name) for name in ("checkout", "linked", "bare"))
        for place in (checkout / ".git", bare):
            for name in ("objects", "refs"):
                (place / name).mkdir(parents=True)
            (place / "HEAD").write_text("ref: refs/heads/main\n")
        (linked / ".git").write_text(f"gitdir: {checkout}/.git/worktrees/linked\n")
        for place in (checkout, checkout / ".git", linked, bare):
            with self.subTest(place.name):
                path = place / "deep" / "registry"
                path.parent.mkdir()
                path.mkdir(mode=0o700)
                self.assert_unusable(path)
                self.assertEqual(list(path.iterdir()), [])

    def test_directory_must_be_outside_of_the_log_store(self) -> None:
        store = self.private("store")
        (store / "runs").mkdir()
        path = store / "registry"
        path.mkdir(mode=0o700)
        with mock.patch.dict(os.environ, {"ORCHESTRAIL_LOG_ROOT": str(store)}):
            self.assert_unusable(path)
            self.assertEqual(list(path.iterdir()), [])

    def test_directory_is_checked_again_for_each_operation(self) -> None:
        self.register(*FIRST)
        self.directory.chmod(0o755)
        with self.assert_no_write(), self.assertRaises(events.Blocked):
            self.register(*MORE, finish="finish-2")

    def test_directory_that_became_public_refuses_every_operation(self) -> None:
        self.register(*FIRST)
        self.directory.chmod(0o755)
        for name, action in {**self.operations(self.registry),
                             "snapshot": self.registry.snapshot}.items():
            with self.subTest(name), self.assert_no_write(), self.assertRaises(events.Blocked):
                action()


class StorageTests(RegistryFixture):
    def assert_all_refused(self, status: str, file: str) -> None:
        for name, action in {**self.operations(self.registry),
                             "snapshot": self.registry.snapshot}.items():
            with self.subTest(name):
                self.assertEqual(self.assert_refused(status, action)["file"], file)

    def test_held_lock_is_reported_at_once_and_a_retry_succeeds(self) -> None:
        self.register(*FIRST)
        with open(self.directory / "lock", "r+b") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            for name, action in self.operations(self.registry).items():
                with self.subTest(name):
                    self.assert_refused("busy", action)
            self.assertEqual(self.latest()["state"], "pending")
        self.assert_status(self.register(*MORE, finish="finish-2"), "superseded", version=2)

    def test_damaged_registry_refuses_everything_and_is_named(self) -> None:
        self.finish(*FIRST)
        self.register(*MORE, finish="finish-2")
        path = self.directory / "registry.json"
        original = path.read_bytes()

        def changed(*place: Any, value: Any) -> bytes:
            document = json.loads(original)
            target = document
            for name in place[:-1]:
                target = target[name]
            target[place[-1]] = value
            return canonical(document)

        document = json.loads(original)
        event = document["events"][0]
        done, pending = ("events", 0, "versions", 0), ("events", 0, "versions", 1)
        incomplete = {name: value for name, value in document.items() if name != "clock"}
        cases = {
            "empty": b"", "truncated": original[:-20], "not JSON": b"registry", "list": b"[]",
            "not text": b"\xff\xfe", "repeated name": b'{"revision":1,' + original.lstrip()[1:],
            "missing field": canonical(incomplete), "missing version": canonical({}),
            "unknown field": changed("note", value=1),
            "unknown event field": changed("events", 0, "note", value=1),
            "unknown version field": changed(*pending, "note", value=1),
            "other kind": changed("kind", value="queue"),
            "revision": changed("revision", value=0), "clock": changed("clock", value="fine"),
            "last time": changed("last_time", value="today"),
            "project": changed("project_id", value="project-b"),
            "event identity": changed("events", 0, "event_id", value=digest("x")),
            "generation": changed("events", 0, "generation", value=2),
            "repeated event": changed("events", value=[event, event]),
            "no versions": changed("events", 0, "versions", value=[]),
            "version number": changed(*pending, "version", value=3),
            "state": changed(*pending, "state", value="open"),
            "earlier version pending": changed(*done, "state", value="pending"),
            "leased without a lease": changed(*pending, "state", value="leased"),
            "done without a result": changed(*pending, "state", value="done"),
            "pending with a result": changed(*pending, "result_digest", value=digest(RESULT)),
            "proof digest": changed(*pending, "proof_digest", value="../registry.json"),
            "facts": changed(*pending, "facts", value=[]),
            "other facts than the proof": changed(*pending, "facts",
                                                  value=event["versions"][0]["facts"]),
            "cursors": changed("cursors", value=None)}
        for name, data in cases.items():
            with self.subTest(name):
                path.write_bytes(data)
                self.assert_all_refused("registry_damaged", "registry.json")

    def test_unknown_version_is_kept_for_its_owner(self) -> None:
        self.register(*FIRST)
        path = self.directory / "registry.json"
        path.write_bytes(canonical({"schema_version": 2, "kind": "event_registry", "queue": {}}))
        self.assert_all_refused("unsupported_version", "registry.json")

    def test_unsafe_registry_file_is_refused(self) -> None:
        self.register(*FIRST)
        path, moved = self.directory / "registry.json", self.base / "moved.json"
        with self.subTest("readable by others"):
            path.chmod(0o644)
            self.assert_all_refused("registry_damaged", "registry.json")
            path.chmod(0o600)
        with self.subTest("link"):
            path.rename(moved)
            path.symlink_to(moved)
            self.assert_all_refused("registry_damaged", "registry.json")

    def test_damaged_referenced_file_is_named(self) -> None:
        self.finish(*FIRST)
        proof = digest(canonical(closure_proof(*FIRST)))

        def link(path: Path) -> None:
            moved = path.rename(self.base / f"moved-{path.name}")
            path.symlink_to(moved)

        damages: dict[str, Callable[[Path], Any]] = {
            "missing": Path.unlink, "changed": lambda path: path.write_bytes(b"{}"),
            "truncated": lambda path: path.write_bytes(path.read_bytes()[:-1]),
            "readable by others": lambda path: path.chmod(0o644), "link": link}
        original = self.directory
        for file, (name, damage) in itertools.product(
                (f"proofs/{proof}", f"results/{digest(RESULT)}"), damages.items()):
            with self.subTest(file=file.partition("/")[0], damage=name):
                self.directory = self.base / f"{name} {file[:5]}"
                shutil.copytree(original, self.directory)
                self.registry = self.open()
                damage(self.directory / file)
                self.assert_all_refused("registry_damaged", file)
                (self.base / f"moved-{Path(file).name}").unlink(missing_ok=True)

    def test_lost_registry_is_not_taken_for_a_new_one(self) -> None:
        self.finish(*FIRST)
        (self.directory / "registry.json").unlink()
        self.assert_all_refused("registry_damaged", "registry.json")

    def test_unnamed_file_with_equal_bytes_is_used_and_made_durable(self) -> None:
        proof = closure_proof(*FIRST)
        self.registry.register(proof, at(0))
        (self.directory / "registry.json").unlink()
        saved = self.directory / "proofs" / digest(canonical(proof))
        kept = inode(saved)
        with Disk().watch() as disk:
            self.assert_status(self.registry.register(proof, at(0)), "created")
        self.assertEqual(inode(saved), kept)
        [(_, synced)] = disk.replaced
        self.assertLessEqual({kept, inode(saved.parent)}, synced)

    def test_unnamed_file_with_other_bytes_is_a_conflict(self) -> None:
        self.register(*FIRST)
        proof = closure_proof(*MORE, finish="finish-2")
        file = f"proofs/{digest(canonical(proof))}"
        (self.directory / file).write_bytes(b"other")
        (self.directory / file).chmod(0o600)
        answer = self.assert_refused("digest_mismatch",
                                     lambda: self.registry.register(proof, at(1)))
        self.assertEqual(answer["file"], file)

    def test_leftovers_and_files_of_other_writers_are_ignored(self) -> None:
        self.register(*FIRST)
        for name in ("hints", "responses"):
            (self.directory / name).mkdir(mode=0o700)
            (self.directory / name / "entry.json").write_text("{")
        (self.directory / "tmpabandoned").write_text("{")
        self.assert_status(self.register(*MORE, finish="finish-2"), "superseded")
        self.assertTrue((self.directory / "tmpabandoned").exists())

    def test_lost_or_damaged_proof_is_a_failed_read(self) -> None:
        self.register(*FIRST)
        [event] = self.document()["events"]
        digest = event["versions"][0]["proof_digest"]
        path = self.directory / "proofs" / digest
        self.assertEqual(self.registry.proof(digest), json.loads(path.read_bytes()))
        path.write_bytes(b"{}")
        with self.assertRaises(OSError):
            self.registry.proof(digest)
        path.unlink()
        with self.assertRaises(OSError):
            self.registry.proof(digest)

    def test_no_operation_reads_the_registry_of_another_project(self) -> None:
        self.register(*FIRST)
        self.claim()
        [event] = self.document()["events"]
        other = events.Registry(self.directory, project_id="another-project")
        for name, action in {**self.operations(other), "snapshot": other.snapshot,
                             "sweep": lambda: other.sweep("another-project", [], [], [], at(5), 60),
                             "preview": lambda: other.preview("another-project", [], [], [], at(5), 60)}.items():
            with self.subTest(name):
                self.assert_refused("registry_unmapped", action)
        with self.subTest("proof"), self.assertRaises(OSError):
            other.proof(event["versions"][0]["proof_digest"])


class DurabilityTests(RegistryFixture):
    """Interrupt every step. Only the replacement of the registry file commits a change."""

    def prepared(self) -> dict[str, Path]:
        """Return one directory for each operation, in which that operation changes something."""
        places: dict[str, Path] = {}

        def keep(*names: str) -> None:
            for name in names:
                places[name] = self.base / f"before {name}"
                shutil.copytree(self.directory, places[name])

        self.register(*FIRST)
        keep("claim")
        token = self.claim()
        keep("register", "save_result", "start_effect")
        self.start(token)
        keep("settle_effect")
        self.save(token)
        keep("acknowledge", "recover")
        self.assert_status(self.registry.recover(at(0)), "clock_uncertain")
        keep("confirm_clock")
        return places

    def action(self, name: str, directory: Path) -> Callable[[], Json]:
        registry = events.Registry(directory, token_source=lambda: "token-1")
        if name == "recover":
            return lambda: registry.recover(at(LEASE))
        if name == "confirm_clock":
            revision = registry.snapshot()["registry"]["revision"]
            return lambda: registry.confirm_clock(at(5), revision)
        return self.operations(registry)[name]

    def attempt(self, name: str, source: Path, disk: Disk) -> tuple[Path, Json | None]:
        place = self.base / f"try {name}"
        shutil.rmtree(place, ignore_errors=True)
        shutil.copytree(source, place)
        action = self.action(name, place)
        with disk.watch():
            if disk.fail_at is None:
                return place, action()
            with self.assertRaises(OSError):
                action()
        return place, None

    def test_every_failed_step_leaves_the_old_or_the_new_registry(self) -> None:
        statuses = {"register": "superseded", "claim": "leased", "save_result": "saved",
                    "acknowledge": "acknowledged", "start_effect": "saved",
                    "settle_effect": "settled", "recover": "recovered",
                    "confirm_clock": "settled"}
        for name, source in self.prepared().items():
            before = self.document(source)
            complete = Disk()
            place, answer = self.attempt(name, source, complete)
            assert answer is not None
            self.assert_status(answer, statuses[name])
            after = self.document(place)
            self.assertEqual(after["revision"], before["revision"] + 1)
            self.assertGreaterEqual(complete.calls, 3)
            for number, is_done in itertools.product(range(1, complete.calls + 1), (False, True)):
                with self.subTest(name, call=number, done=is_done):
                    disk = Disk(number, is_done_first=is_done)
                    place, _ = self.attempt(name, source, disk)
                    self.assertEqual(self.document(place), after if disk.replaced else before)
                    if not disk.replaced:
                        self.assert_status(self.action(name, place)(), statuses[name])
                        self.assertEqual(self.document(place), after)

    def test_failed_first_registration_can_be_repeated(self) -> None:
        proof = closure_proof(*FIRST)
        empty = self.document()
        with Disk().watch() as complete:
            self.registry.register(proof, at(0))
        after = self.document()
        for number in range(1, complete.calls + 1):
            with self.subTest(call=number):
                self.directory = self.private(f"first {number}")
                disk = Disk(number)
                with disk.watch(), self.assertRaises(OSError):
                    self.open().register(proof, at(0))
                self.assertEqual(self.document(), after if disk.replaced else empty)
                answer = self.open().register(proof, at(0))
                self.assert_status(answer, "unchanged" if disk.replaced else "created")
                self.assertEqual(self.document(), after)

    def test_bytes_are_durable_before_the_registry_names_them(self) -> None:
        proof = closure_proof(*FIRST)
        path = self.directory / "registry.json"
        for file, action in (
                (f"proofs/{digest(canonical(proof))}",
                 lambda: self.registry.register(proof, at(0))),
                (f"results/{digest(RESULT)}", lambda: self.save("token-1"))):
            with self.subTest(file.partition("/")[0]):
                with Disk().watch() as disk:
                    action()
                [(target, synced)] = disk.replaced
                saved = self.directory / file
                self.assertEqual(target, path)
                self.assertLessEqual(
                    {inode(saved), inode(saved.parent), inode(self.directory), inode(path)}, synced)
            if file.startswith("proofs"):
                self.claim()

    def test_directory_is_synchronized_after_the_replacement(self) -> None:
        self.register(*FIRST)
        with Disk().watch() as disk:
            self.claim()
        [(_, synced)] = disk.replaced
        self.assertNotIn(inode(self.directory), synced)
        self.assertIn(inode(self.directory), disk.synced)


class LostRegistryTests(RegistryFixture):
    """A registry that changed after its first event must never restart from empty."""

    def assert_lost(self) -> None:
        (self.directory / "registry.json").unlink()
        for name, action in {**self.operations(self.registry), "snapshot": self.registry.snapshot}.items():
            with self.subTest(name):
                self.assertEqual(self.assert_refused("registry_damaged", action)["file"], "registry.json")

    def test_loss_before_the_first_result_is_found(self) -> None:
        self.register(*FIRST)
        self.start(self.claim())
        self.assert_lost()

    def test_loss_after_a_second_event_is_found(self) -> None:
        self.register(*FIRST)
        self.register(*FIRST, task="task-b", closure="closure-b", finish="finish-b")
        self.assert_lost()

    def test_second_change_is_marked_before_it_is_stored(self) -> None:
        self.register(*FIRST)
        lock = self.directory / "lock"
        self.assertEqual(lock.stat().st_size, 0)
        with Disk().watch() as disk:
            self.claim()
        [(_, synced)] = disk.replaced
        self.assertIn(inode(lock), synced)
        size = lock.stat().st_size
        self.assertGreater(size, 0)
        self.save("token-1")
        self.assertEqual(lock.stat().st_size, size)


class ContradictionTests(RegistryFixture):
    def test_one_contradiction_from_several_checkouts_is_one_item(self) -> None:
        self.register(*FIRST)
        cases = ((FIRST, "finish-2"), ((FIRST[0], "stage_receipt:other"), "finish-1"))
        for number, (facts, finish) in enumerate(cases, 1):
            self.assert_status(self.register(*facts, finish=finish), "reconciliation_required")
            for root in ("/work/two", "/archive/one"):
                with self.subTest(finish=finish, root=root), self.assert_no_write():
                    self.assert_status(self.register(*facts, finish=finish, root=root), "reconciliation_required")
            self.assertEqual(len(self.document()["reconciliation"]), number)

    def test_other_facts_or_another_finish_are_another_contradiction(self) -> None:
        self.register(*FIRST)
        for facts, finish in ((("stage_receipt:other",), "finish-1"), (("stage_receipt:third",), "finish-1"),
                              (("stage_receipt:third",), "finish-2")):
            self.register(*facts, finish=finish)
        self.assertEqual(len(self.document()["reconciliation"]), 3)

    def test_lost_proof_of_a_contradiction_is_named(self) -> None:
        self.register(*FIRST)
        proof = closure_proof(*FIRST, finish="finish-2")
        self.registry.register(proof, at(1))
        file = f"proofs/{digest(canonical(proof))}"
        (self.directory / file).unlink()
        answer = self.assert_refused("registry_damaged", self.registry.snapshot)
        self.assertEqual(answer["file"], file)


class SizeTests(RegistryFixture):
    def test_registry_beyond_its_limit_is_not_stored(self) -> None:
        self.register(*FIRST)
        size = (self.directory / "registry.json").stat().st_size
        with mock.patch.object(events, "REGISTRY_LIMIT", size):
            before = self.document()
            with self.assertRaises(OSError) as caught:
                self.register(*FIRST, task="task-b", closure="closure-b", finish="finish-b")
            self.assertEqual(caught.exception.errno, errno.EFBIG)
            self.assertEqual(self.document(), before)
        with mock.patch.object(events, "REGISTRY_LIMIT", size - 1):
            self.assertEqual(self.registry.snapshot()["status"], "registry_damaged")


class StoredTriageTests(RegistryFixture):
    """The rows of the sweep are stored with exactly their documented fields."""

    REVIEW = {"key": {"project_id": "project-a", "result_id": "result-1", "attempt": "a-1",
                      "revision": ["timeout", 1], "kind": "expired"},
              "state": "interrupted-unconfirmed", "signal_digest": None, "observed_at": at(0)}
    CURSOR = {"project_id": "project-a", "result_id": "result-1", "attempt": "a-1", "writer_epoch": 1,
              "last_sequence": 2}
    LINK = {"project_id": "project-a", "result_id": "result-1", "task_id": "task-a",
            "finish_revision": digest("finish-1")}

    def snapshot_with(self, **rows: list[Json]) -> str:
        path = self.directory / "registry.json"
        original = path.read_bytes()
        path.write_bytes(canonical({**json.loads(original), **rows}))
        try:
            return self.registry.snapshot()["status"]
        finally:
            path.write_bytes(original)

    def test_rows_of_a_sweep_are_accepted(self) -> None:
        self.register(*FIRST)
        status = self.snapshot_with(triage=[self.REVIEW], cursors=[self.CURSOR], links=[self.LINK])
        self.assertEqual(status, "unchanged")

    def test_unknown_or_contradicting_rows_are_damage(self) -> None:
        self.register(*FIRST)
        cases = {
            "review field": {"triage": [{**self.REVIEW, "note": 1}]},
            "review state": {"triage": [{**self.REVIEW, "state": "provisional"}]},
            "review of another project": {"triage": [
                {**self.REVIEW, "key": {**self.REVIEW["key"], "project_id": "project-b"}}]},
            "repeated review": {"triage": [self.REVIEW, {**self.REVIEW, "observed_at": at(1)}]},
            "cursor field": {"cursors": [{**self.CURSOR, "gap": 1}]},
            "cursor of another project": {"cursors": [{**self.CURSOR, "project_id": "project-b"}]},
            "two cursors of one epoch": {"cursors": [self.CURSOR, {**self.CURSOR, "last_sequence": 3}]},
            "link field": {"links": [{**self.LINK, "expense_id": "expense-1"}]},
            "link without a finish": {"links": [{**self.LINK, "finish_revision": digest("other")}]},
            "link to another task": {"links": [{**self.LINK, "task_id": "task-b"}]},
            "repeated link": {"links": [self.LINK, self.LINK]}}
        for name, rows in cases.items():
            with self.subTest(name):
                self.assertEqual(self.snapshot_with(**rows), "registry_damaged")


CHILD = """
import json, os, signal, sys
scripts, directory, name, arguments, stop = sys.argv[1:]
sys.path.insert(0, scripts)
import retro_events

def stopping(real):
    def replace(*places, **options):
        if stop == "after":
            real(*places, **options)
        os.kill(os.getpid(), signal.SIGKILL)
    return replace

if stop:
    os.replace, os.rename = stopping(os.replace), stopping(os.rename)
arguments = json.loads(arguments)
if name == "save_result":
    arguments[3] = arguments[3].encode()
registry = retro_events.Registry(directory)
print("ready", flush=True)
sys.stdin.readline()
for _ in range(100000):
    answer = getattr(registry, name)(*arguments)
    if answer["status"] != "busy":
        break
print(json.dumps(answer), flush=True)
"""


class ProcessTests(RegistryFixture):
    """Real processes, only where a race or a kill cannot be shown otherwise."""

    def spawn(self, name: str, *arguments: Any, stop: str = "") -> subprocess.Popen[str]:
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", CHILD, str(SCRIPTS), str(self.directory), name,
             json.dumps(arguments), stop],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.end, child)
        return child

    @staticmethod
    def end(child: subprocess.Popen[str]) -> None:
        if child.poll() is None:
            child.kill()
        child.communicate()

    def race(self, name: str, *calls: tuple[Any, ...]) -> list[Json]:
        children = [self.spawn(name, *arguments) for arguments in calls]
        for child in children:
            assert child.stdout is not None
            self.assertEqual(child.stdout.readline(), "ready\n")
        for child in children:
            assert child.stdin is not None
            child.stdin.write("\n")
            child.stdin.flush()
        return [json.loads(child.communicate(timeout=PROCESS_LIMIT)[0]) for child in children]

    def kill(self, name: str, *arguments: Any, stop: str) -> None:
        child = self.spawn(name, *arguments, stop=stop)
        output, _ = child.communicate("\n", timeout=PROCESS_LIMIT)
        self.assertEqual((child.returncode, output), (-SIGKILL, "ready\n"))

    def test_two_writers_of_one_proof_leave_one_event_and_one_lease(self) -> None:
        proofs = [closure_proof(*FIRST, root=root) for root in ("/work/one", "/work/two")]
        answers = self.race("register", *((proof, at(0)) for proof in proofs))
        self.assertEqual(sorted(item["status"] for item in answers), ["created", "unchanged"])
        self.assertEqual({(item["event_id"], item["version"]) for item in answers},
                         {(event_key(), 1)})
        with self.assert_no_write():
            self.assert_status(self.register(*FIRST, root="/archive/one"), "unchanged", version=1)
        self.assertEqual(len(self.event()["versions"]), 1)

        answers = self.race("claim", *[(event_key(), 1, at(1), LEASE)] * 2)
        self.assertEqual(sorted(item["status"] for item in answers), ["leased", "not_pending"])
        [token] = [item["token"] for item in answers if item["status"] == "leased"]
        self.assertEqual(self.latest()["lease"]["token"], token)

    def test_killed_registration_is_repeated_without_a_second_event(self) -> None:
        proof = closure_proof(*FIRST)
        for stop, found, status in (("before", 0, "created"), ("after", 1, "unchanged")):
            with self.subTest(stop):
                self.directory = self.private(stop)
                self.registry = self.open()
                self.kill("register", proof, at(0), stop=stop)
                self.assertEqual(len(self.document()["events"]), found)
                self.assert_status(self.registry.register(proof, at(1)), status, version=1)
                self.assertEqual(len(self.event()["versions"]), 1)

    def test_kill_between_the_stored_result_and_its_acknowledgement(self) -> None:
        for stop, state in (("before", "pending"), ("after", "done")):
            with self.subTest(stop):
                self.directory = self.private(stop)
                self.registry = self.open()
                self.register(*FIRST)
                token = self.claim()
                self.kill("save_result", event_key(), 1, token, RESULT.decode(), at(1), stop=stop)
                self.assert_status(self.registry.recover(at(LEASE)), "recovered")
                self.assertEqual(self.latest()["state"], state)
                self.assertEqual(self.latest()["result_digest"],
                                 digest(RESULT) if state == "done" else None)
                self.register(*MORE, finish="finish-2", seconds=LEASE)
                self.claim(2, seconds=LEASE)
                for action in (self.save, self.acknowledge, self.start):
                    self.assert_refused("stale_token", lambda: action(
                        token, version=2, seconds=LEASE + 1))


if __name__ == "__main__":
    unittest.main()
