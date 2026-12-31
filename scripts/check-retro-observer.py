#!/usr/bin/env python3
"""Offline checks for the pass that joins closure proofs, the event registry and the sweep."""
from __future__ import annotations

import ast
from collections.abc import Callable, Iterator
from contextlib import contextmanager
import copy
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import re
from select import select
import shlex
import shutil
from signal import SIGHUP, SIGINT, SIGKILL, SIGTERM
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from types import ModuleType
from typing import Any
import unicodedata
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import recovery_decision

MODULE = "retro_observer"
Json = dict[str, Any]


def load_module(name: str) -> ModuleType:
    """Load a script by its file name, also one whose name is no identifier."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a data class looks up its own module
    spec.loader.exec_module(module)
    return module


observer: Any = load_module(MODULE) if (SCRIPTS / f"{MODULE}.py").exists() else None
closures: Any = load_module("check-retro-closure")
registries: Any = load_module("check-retro-events")
sweeps: Any = load_module("check-retro-sweep")

START = datetime(2026, 6, 10, tzinfo=timezone.utc)
LEASE, DEADLINE = 600, 60
PROJECT, TASK, OTHER_TASK, RESULT_ID = "sample-project", "sample-task", "other-task", "result-1"
RESULT = b'{"finding":"none"}\n'
OTHER = {"TASK": "008-other", "SPEC": ".ai/specs/008-other.md",
         "ARCHIVED_SPEC": ".ai/specs/completed/008-other.md",
         "ARCHIVED_TASK": ".ai/tasks/completed/008-other",
         "ORIGINAL_STATE": closures.ORIGINAL_STATE.replace("007-sample", "008-other")}
LATER = {"CREATED": "2026-06-05T10:00:00.250000+00:00"}
PASS_FIELDS = {"schema_version", "kind", "status", "reasons", "policy", "closures", "recovered", "held",
               "triage", "links", "gaps", "conflicts", "reconciliation", "registry", "coverage",
               "started_at", "finished_at", "duration_seconds"}
ROW_FIELDS = {"sources", "task_id", "mode", "status", "reasons", "closure_id", "finish_revision",
              "delivery", "parent_run", "cost_status", "event"}
PROCESS_LIMIT = 30
VARIANTS = 12  # enough file names to find both orders of two sources
JOURNAL_GAP = ("unresolved", ["finish_response_missing"])  # the row of a complete journal without a proof
WRITERS = ("claim", "save-result", "acknowledge", "start-effect", "settle-effect", "confirm-clock")


def at(seconds: float) -> str:
    return (START + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def as_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True).encode()


def event_key(generation: int = 1, *, task: str = TASK) -> str:
    return digest(registries.canonical({"project_id": PROJECT, "task_id": task,
                                        "generation": generation}))


def files(*places: Path) -> dict[str, tuple[Any, ...]]:
    """Describe every file by its mode, content and identity, so that also an equal rewrite shows."""
    found = {}
    for path in (path for place in places for path in [place, *sorted(place.rglob("*"))]):
        info = path.lstat()
        content = path.read_bytes() if stat.S_ISREG(info.st_mode) and info.st_mode & 0o400 else None
        found[str(path)] = (stat.S_IMODE(info.st_mode), content,
                            None if path.is_dir() else (info.st_ino, info.st_mtime_ns))
    return found


def new_project(base: Path, **names: str) -> Any:
    """Build a finished project of the closure suite, also for another task or a later time."""
    base.mkdir(parents=True)
    with mock.patch.multiple(closures, **names) if names else mock.patch.object(closures, "TASK", "007-sample"):
        project = closures.Project(base)
        project.names = names
    return project


class LaterProject:
    """A project whose journal exists only from the moment when a test asks for the evidence of its finish."""

    EVIDENCE = ("candidate", "managed", "correction", "receipts")

    def __init__(self, project: Any) -> None:
        self.project = project

    def __getattr__(self, name: str) -> Any:
        if name in self.EVIDENCE:
            self.project.write(self.project.journal, closures.encoded(self.project.document))
        return getattr(self.project, name)

    def restore(self) -> None:
        self.project.restore()
        self.project.journal.unlink()


class Clock:
    """Give a fixed or a moving time, and run an action at one of the calls."""

    def __init__(self, seconds: float = 0, step: float = 0) -> None:
        self.seconds, self.step = seconds, step
        self.calls = 0
        self.actions: dict[int, Callable[[], Any]] = {}

    def __call__(self) -> str:
        self.calls += 1
        action = self.actions.pop(self.calls, None)
        if action is not None:
            action()
        now = at(self.seconds)
        self.seconds += self.step
        return now


class ObserverCase(unittest.TestCase):
    """One project with two mapped worktrees, a second task and a later closure of the first task."""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.base = Path(temporary.name).resolve()
        cls.project = new_project(cls.base / "work/sample")
        cls.other = LaterProject(new_project(cls.base / "work/other", **OTHER))
        cls.later = LaterProject(new_project(cls.base / "work/later", **LATER))

    def setUp(self) -> None:
        self.assertIsNotNone(observer, f"scripts/{MODULE}.py does not exist")
        for project in (self.project, self.other, self.later):
            self.restore(project)
        shutil.rmtree(self.base / "observer", ignore_errors=True)
        self.private = self.base / "observer"
        self.registry = self.private / "registry"
        self.evidence = [self.base / "work"]
        for directory in (self.private, self.registry):
            directory.mkdir(mode=0o700)
        self.clock = Clock()
        self.tokens = (f"token-{number}" for number in itertools.count(1))
        self.policy: Json = {
            "schema_version": 1, "kind": "observer_policy", "policy_id": "policy-1", "revision": 1,
            "enabled": True, "project_id": PROJECT, "registry": str(self.registry),
            "checkouts": [str(path) for path in (self.project.root, self.project.second,
                                                 self.other.root, self.later.root)],
            "tasks": [{"task_id": TASK, "aliases": [".ai/tasks/todo/007-sample"], "result_ids": []},
                      {"task_id": OTHER_TASK, "aliases": [".ai/tasks/todo/008-other"], "result_ids": []}],
            "closures": [self.project.candidate()], "roster": None, "hints": False,
            "retention": {"confirmed": True, "reference": "retention rule 1"},
            "interval_seconds": 3600, "lease_seconds": LEASE, "deadline_seconds": DEADLINE}

    @staticmethod
    def restore(project: Any) -> None:
        with mock.patch.multiple(closures, **project.names) if project.names else mock.patch.object(
                closures, "TASK", "007-sample"):
            project.restore()
            for root in (project.root, project.second):
                private = project.common / "worktrees" / root.name
                project.write(root / ".git", f"gitdir: {private}\n".encode())
                project.write(private / "commondir", b"../..\n")

    # Files of the owner

    def write(self, path: Path, data: bytes) -> Path:
        path.parent.mkdir(mode=0o700, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o600)
        return path

    def write_policy(self, **changes: Any) -> Path:
        self.policy.update(changes)
        return self.write(self.private / "policy.json", as_bytes(self.policy))

    def write_roster(self, assignments: list[Json], signals: Any = (), watermarks: Any = (),
                     **changes: Any) -> Path:
        path = self.write(self.private / "roster.json", as_bytes({
            "schema_version": 1, "kind": "assignment_roster", "assignments": assignments,
            "signals": list(signals), "watermarks": list(watermarks), **changes}))
        self.policy["roster"] = str(path)
        self.policy["tasks"][0]["result_ids"] = [RESULT_ID]
        return path

    @staticmethod
    def assignment(*, seconds: float = 0, **changes: Any) -> Json:
        """Return an assignment of the first task whose last heartbeat was at this time."""
        return sweeps.item(**{"project_id": PROJECT, "task_id": TASK, "started_at": None,
                              "heartbeat_at": at(seconds), **changes})

    @staticmethod
    def signal(sequence: int, code: str = "started", *, seconds: float = 0, **changes: Any) -> Json:
        return sweeps.signal(sequence, "coding", code, observed_at=at(seconds), **changes)

    def save_named(self, folder: str, data: bytes) -> str:
        """Save bytes under their digest as the relay does, and return the reference."""
        name = f"{folder}/{digest(data)}.json"
        self.write(self.registry / name, data)
        return name

    def save_hint(self, **changes: Any) -> str:
        return self.save_named("hints", as_bytes({
            "schema_version": 1, "kind": "finalization_hint", "mode": "standalone",
            "checkout": str(self.project.root), "spec_path": closures.SPEC,
            "task_path": ".ai/tasks/todo/007-sample", "response_digest": None, **changes}))

    def candidate_of_other(self, **changes: Any) -> Json:
        return self.other.candidate(task_id=OTHER_TASK, **changes)

    def provisional_record(self) -> Path:
        """Write a delivery whose finalization is accepted and whose publication was interrupted."""
        return self.project.record(self.project.receipts()[:-1], stage="closure")

    # Commands

    def run_command(self, command: str, code: int, *, clock: Clock | None = None, **options: Any) -> Json:
        output = io.StringIO()
        arguments = [command, *(str(part) for name, value in options.items()
                                for part in (f"--{name.replace('_', '-')}", value))]
        found = observer.main(arguments, output, clock=clock or self.clock,
                              token_source=lambda: next(self.tokens))
        text = output.getvalue()
        self.assertEqual(found, code, text)
        self.assertEqual((text.count("\n"), text[-1:]), (1, "\n"))
        return json.loads(text)

    def answer(self, command: str, *, clock: Clock | None = None, **options: Any) -> tuple[int, Json]:
        """Run a command with the policy, whatever its exit code is."""
        output = io.StringIO()
        arguments = [command, "--policy", str(self.private / "policy.json"), *(
            str(part) for name, value in options.items() for part in (f"--{name.replace('_', '-')}", value))]
        code = observer.main(arguments, output, clock=clock or self.clock, token_source=lambda: next(self.tokens))
        return code, json.loads(output.getvalue())

    def operate(self, command: str, code: int = 0, status: str | None = None, *,
                clock: Clock | None = None, **options: Any) -> Json:
        """Run a command with the policy. The evidence of the owner never changes."""
        evidence = files(*self.evidence)
        answer = self.run_command(command, code, clock=clock, policy=self.private / "policy.json", **options)
        self.assertEqual(files(*self.evidence), evidence)
        if status is not None:
            self.assertEqual(answer["status"], status, answer)
        return answer

    def reconcile(self, status: str = "complete", *reasons: str, clock: Clock | None = None) -> Json:
        """Write the policy, run one pass and check everything that every pass has in common."""
        self.write_policy()
        inputs = files(self.private / "policy.json")
        result = self.pass_without_policy(status, *reasons, clock=clock)
        self.assertEqual(files(self.private / "policy.json"), inputs)
        return result

    def pass_without_policy(self, status: str, *reasons: str, clock: Clock | None = None) -> Json:
        code = {"complete": 0, "incomplete": 1, "inconclusive": 1, "refused": 1, "invalid": 2, "unavailable": 3}
        result = self.operate("reconcile", code[status], clock=clock)
        self.assertEqual((result["status"], result["reasons"]), (status, sorted(reasons)), result)
        self.assertEqual(result.keys(), PASS_FIELDS)
        self.assertEqual((result["schema_version"], result["kind"]), (1, "observer_pass"))
        for row in result["closures"]:
            self.assertEqual(row.keys(), ROW_FIELDS)
            self.assertIn(row["status"], ("verified", "provisional", "unresolved"))
            self.assertEqual(row["cost_status"], "provisional")
            for part in (row["delivery"], row["parent_run"]):
                self.assertTrue(part["status"] is not None or part["reason"], "a null needs its reason")
            if row["finish_revision"] is None:
                self.assertTrue(row["reasons"])
        return result

    def rows(self, result: Json) -> list[tuple[str, list[str]]]:
        return [(row["status"], row["reasons"]) for row in result["closures"]]

    def status(self, code: int = 0) -> Json:
        self.write_policy()
        before = files(self.registry)
        result = self.operate("status", code)
        self.assertEqual(files(self.registry), before)
        self.assertEqual((result["schema_version"], result["kind"]), (1, "observer_status"))
        return result

    def document(self) -> Json:
        """Return the stored registry after its own checks."""
        answer = observer.Registry(self.registry).snapshot()
        self.assertEqual(answer["status"], "unchanged", answer)
        return answer["registry"]

    def event(self, event_id: str | None = None) -> Json:
        [event] = [item for item in self.document()["events"] if item["event_id"] == (event_id or event_key())]
        return event

    def claim(self, version: int = 1, **options: Any) -> str:
        return self.operate("claim", status="leased", event=event_key(), version=version, **options)["token"]

    def finish_version(self, version: int = 1) -> None:
        """Lease a version, save its result and acknowledge it."""
        held = {"event": event_key(), "version": version, "token": self.claim(version)}
        self.operate("save-result", status="saved", **held, result=self.result_file())
        self.operate("acknowledge", status="acknowledged", **held, result_digest=digest(RESULT))

    def result_file(self, data: bytes = RESULT) -> Path:
        return self.write(self.private / "result", data)

    @contextmanager
    def assert_no_write(self) -> Iterator[None]:
        before = files(self.registry)
        yield
        self.assertEqual(files(self.registry), before)


class ClosurePassTests(ObserverCase):
    def test_verified_finish_gives_one_pending_event_and_an_equal_pass_changes_nothing(self) -> None:
        result = self.reconcile()
        [row] = result["closures"]
        revision = digest(self.project.journal.read_bytes())
        self.assertEqual(row, {
            "sources": [{"kind": "policy", "reference": "closures/0"}], "task_id": TASK, "mode": "standalone",
            "status": "verified", "reasons": [], "closure_id": row["closure_id"], "finish_revision": revision,
            "delivery": {"status": "not_managed", "reason": None},
            "parent_run": {"status": None, "reason": "not_observed"}, "cost_status": "provisional",
            "event": {"status": "created", "event_id": event_key(), "generation": 1, "version": 1}})
        [version] = self.event()["versions"]
        self.assertEqual((version["state"], version["finish_revision"]), ("pending", revision))
        with self.assert_no_write():
            again = self.reconcile(clock=Clock(500))
            repeated = self.reconcile(clock=Clock(500))
        self.assertEqual(again["closures"][0]["event"]["status"], "unchanged")
        self.assertEqual(again, repeated)

    def test_result_names_the_policy_the_registry_the_times_and_the_coverage(self) -> None:
        result = self.reconcile(clock=Clock(10, step=2))
        self.assertEqual(result["policy"], {"policy_id": "policy-1", "revision": 1, "enabled": True,
                                            "project_id": PROJECT})
        document = self.document()
        self.assertEqual(result["registry"], {name: document[name] for name in ("revision", "clock", "last_time")})
        self.assertEqual(result["started_at"], at(10))
        duration = datetime.fromisoformat(result["finished_at"]) - datetime.fromisoformat(result["started_at"])
        self.assertGreater(duration.total_seconds(), 0)
        self.assertEqual(result["duration_seconds"], {"value": duration.total_seconds(), "reason": None})
        self.assertEqual(result["coverage"], {
            "closures": {"value": {"found": 1}, "reason": None}, "responses": {"value": {"found": 0}, "reason": None},
            "hints": {"value": None, "reason": "hints_disabled"},
            "roster": {"value": None, "reason": "roster_not_configured"}})

    def test_evidence_without_a_finish_stays_in_the_result_and_creates_nothing(self) -> None:
        def dry_run() -> None:
            self.project.write(self.project.response, closures.encoded(self.project.answer(status="ready")))

        def record_only() -> None:
            record = closures.build_record(closures.TASK, "finish", "a" * 64, [], [],
                                           recorded_at=closures.LAST_OBSERVATION)
            self.project.write(self.project.response, closures.encoded(record))

        def in_validation() -> None:
            text = self.project.final_state.decode().replace("- validation: complete", "- validation: in-progress")
            self.project.write(self.project.state, text.encode())

        for name, change, reason in (("dry run", dry_run, "dry_run_response"),
                                     ("tracked record", record_only, "finish_not_complete"),
                                     ("still validating", in_validation, "state_changed")):
            with self.subTest(name), self.assert_no_write_after(change):
                result = self.reconcile("incomplete", "closures_unresolved")
                self.assertEqual(self.rows(result), [("unresolved", [reason]), JOURNAL_GAP])
                self.assertIsNone(result["closures"][0]["event"])

    @contextmanager
    def assert_no_write_after(self, change: Callable[[], None]) -> Iterator[None]:
        self.restore(self.project)
        change()
        yield
        self.assertEqual(self.document()["events"], [])

    def test_interrupted_publication_is_provisional_until_the_closure_receipt_arrives(self) -> None:
        self.policy["closures"] = [self.project.managed(self.provisional_record())]
        result = self.reconcile("incomplete", "closures_provisional")
        self.assertEqual(result["closures"][0]["delivery"]["status"], "provisional")
        self.assertEqual(self.event()["versions"][0]["delivery_status"], "provisional")
        self.project.delivered()
        result = self.reconcile()
        self.assertEqual(result["closures"][0]["event"],
                         {"status": "superseded", "event_id": event_key(), "generation": 1, "version": 2})
        first, second = self.event()["versions"]
        self.assertEqual((first["state"], second["state"], second["delivery_status"]),
                         ("superseded", "pending", "complete"))

    def test_complete_delivery_keeps_a_provisional_cost_while_its_parent_is_open(self) -> None:
        for number, outcome in enumerate(("published", "verified-no-op")):
            with self.subTest(outcome):
                self.setUp()
                self.policy["closures"] = [self.project.managed(
                    self.project.delivered(outcome), parent_run={"status": "open", "reason": None})]
                [row] = self.reconcile()["closures"]
                self.assertEqual((row["status"], row["delivery"], row["parent_run"], row["cost_status"]),
                                 ("verified", {"status": "complete", "reason": None},
                                  {"status": "open", "reason": None}, "provisional"))
                [version] = self.event()["versions"]
                self.assertEqual((version["delivery_status"], version["parent_status"], version["cost_status"]),
                                 ("complete", "open", "provisional"))

    def test_damaged_guarded_attempts_never_hide_another_closure(self) -> None:
        receipts = self.project.receipts()
        report = self.project.terminal(receipts)
        with mock.patch.multiple(closures, **OTHER):
            second = self.other.receipts()
            intact = self.other.record(second, spec=OTHER["SPEC"], terminal_report=self.other.terminal(second))
        for damaged in ("rows", [], {"9" * 64: {}}, {"9" * 64: {"identity": [[]]}}):
            with self.subTest(damaged=damaged):
                record = self.project.record(receipts, terminal_report=report, recovery_operations=damaged)
                self.policy["closures"] = [self.project.managed(record),
                                           self.other.managed(intact, task_id=OTHER_TASK)]
                rows = {row["task_id"]: (row["status"], row["delivery"])
                        for row in self.reconcile("incomplete", "closures_provisional")["closures"]}
                self.assertEqual(rows, {
                    TASK: ("provisional", {"status": "provisional", "reason": "receipt_missing"}),
                    OTHER_TASK: ("verified", {"status": "complete", "reason": None})})

    @staticmethod
    def guarded_attempts(delivery: str) -> tuple[Json, Json]:
        """Return the table of one guarded attempt while its request is open, and after it was settled."""
        unknown = {"value": None, "reason": "not_measured"}
        operation = {"type": "provider", "target": "sample/project#1:main", "payload_digest": "1" * 64,
                     "external_reference": {"value": "merge:sample/project#1:main", "reason": None}}
        prepared = recovery_decision.prepare({
            "identity": {"project_id": PROJECT, "task_id": TASK, "assignment_id": delivery, "role": "provider",
                         "attempt_id": f"{'2' * 64}.1", "operation_id": "2" * 64},
            "operation": operation, "grant": None, "obligations": [], "lineage": None, "reason": None,
            "snapshot": dict.fromkeys(("inputs", "dependencies", "requirements", "policy", "command", "environment",
                                       "runtime"), unknown),
            **dict.fromkeys(("expected_effect", "policy_generation", "artifact", "repair_budget", "review", "pin",
                             "cost_reference"), unknown),
            "measurements": {"coverage": unknown, "duration": unknown, "expense_references": []},
            "prepared_at": "2026-06-01T08:00:00Z"})
        waiting = recovery_decision.transition(prepared, 1, "uncertain", None, "2026-06-01T08:00:01Z")
        settled = recovery_decision.transition(waiting, 2, "applied", {
            "source": "provider observation", "reference": "sample/project#1", "digest": "3" * 64,
            "authoritative": True, "observed_at": "2026-06-01T09:00:00Z",
            **{name: operation[name] for name in ("target", "payload_digest", "external_reference")},
        }, "2026-06-01T09:00:00Z")
        key = recovery_decision.operation_key(prepared["identity"])
        return {key: waiting}, {key: settled}

    def test_settled_attempt_supersedes_the_provisional_version(self) -> None:
        receipts = self.project.receipts()
        report = self.project.terminal(receipts)
        path = self.project.record(receipts, terminal_report=report)
        waiting, settled = self.guarded_attempts(path.stem)
        self.policy["closures"] = [self.project.managed(path)]
        self.project.record(receipts, terminal_report=report, recovery_operations=waiting)
        for number in ("first", "repeated"):
            with self.subTest(number):
                [row] = self.reconcile("incomplete", "closures_provisional")["closures"]
                self.assertEqual((row["status"], row["delivery"]),
                                 ("provisional", {"status": "provisional", "reason": "stage_open"}))
                self.assertEqual([(version["state"], version["delivery_status"])
                                  for version in self.event()["versions"]], [("pending", "provisional")])
        self.project.record(receipts, terminal_report=report, recovery_operations=settled)
        [row] = self.reconcile()["closures"]
        self.assertEqual((row["status"], row["delivery"]), ("verified", {"status": "complete", "reason": None}))
        self.assertEqual(row["event"],
                         {"status": "superseded", "event_id": event_key(), "generation": 1, "version": 2})
        self.assertEqual([(version["state"], version["delivery_status"]) for version in self.event()["versions"]],
                         [("superseded", "provisional"), ("pending", "complete")])

    def test_abandoned_delivery_is_a_verified_finish_that_names_its_end(self) -> None:
        receipts = self.project.receipts()[:-1]
        record = closures.ManagedDeliveryTests.abandoned(self, receipts, "closure")
        self.policy["closures"] = [self.project.managed(record)]
        result = self.reconcile()
        self.assertEqual(self.rows(result), [("verified", ["delivery_abandoned"])])
        self.assertEqual(result["closures"][0]["delivery"], {"status": "abandoned", "reason": "delivery_abandoned"})
        [version] = self.event()["versions"]
        self.assertEqual((version["state"], version["delivery_status"]), ("pending", "abandoned"))
        with self.assert_no_write():
            self.assertEqual(self.rows(self.reconcile()), self.rows(result))

    def test_two_worktrees_and_the_archive_give_one_event(self) -> None:
        archive = self.project.archive()
        second = self.project.candidate(state=str(self.project.second / closures.ARCHIVED_TASK / "state.md"))
        self.reconcile()
        with self.assert_no_write():
            for name, change in (("second worktree", lambda: second), ("both", lambda: self.project.candidate()),
                                 ("archive", lambda: self.project.relocated(archive))):
                with self.subTest(name):
                    self.policy["closures"] = [second, change()] if name == "both" else [change()]
                    result = self.reconcile()
                    self.assertEqual({row["event"]["event_id"] for row in result["closures"]}, {event_key()})
        self.assertEqual(len(self.event()["versions"]), 1)

    def test_pass_restores_a_lost_event_and_lists_what_has_no_proof(self) -> None:
        self.other.response.unlink()
        self.policy["closures"] = [self.candidate_of_other(), self.project.candidate()]
        result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(self.rows(result), [("unresolved", ["finish_response_missing"]), ("verified", []), JOURNAL_GAP])
        self.assertEqual([event["event_id"] for event in self.document()["events"]], [event_key()])

    def test_one_failing_candidate_stops_no_other(self) -> None:
        third = self.later.candidate()
        self.policy["tasks"].append({"task_id": "third-task", "aliases": [], "result_ids": []})
        cases: dict[str, tuple[Any, str]] = {
            "malformed": ({"task_id": TASK}, "candidate_invalid"), "no object": (None, "candidate_invalid"),
            "missing": ({**third, "response": str(self.later.base / "absent")}, "finish_response_missing"),
            "directory": ({**third, "response": str(self.later.base)}, "evidence_unavailable"),
            "other task": ({**third, "task_id": "third-task"}, "identity_mismatch"),
            "unknown task": ({**third, "task_id": "task-9"}, "identity_mismatch"),
            "other project": ({**third, "project_id": "project-b"}, "project_unmapped")}
        for name, (bad, reason) in cases.items():
            with self.subTest(name):
                shutil.rmtree(self.registry)
                self.registry.mkdir(mode=0o700)
                self.policy["closures"] = [self.project.candidate(), bad, self.candidate_of_other()]
                result = self.reconcile("incomplete", "closures_unresolved")
                unnamed = [JOURNAL_GAP] * (name in ("malformed", "no object", "missing", "directory"))
                self.assertEqual(self.rows(result), [("verified", []), ("unresolved", [reason]), ("verified", []),
                                                     *unnamed])
                self.assertEqual({event["event_id"] for event in self.document()["events"]},
                                 {event_key(), event_key(task=OTHER_TASK)})

    def test_unreadable_evidence_is_inconclusive_and_named(self) -> None:
        self.project.response.chmod(0)
        self.policy["closures"].append(self.candidate_of_other())
        result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(self.rows(result), [("unresolved", ["evidence_unavailable"]), ("verified", []), JOURNAL_GAP])

    def test_marker_and_journal_without_a_response_are_visible_and_never_leased(self) -> None:
        self.policy["closures"] = [self.project.candidate(response=None)]
        for _ in range(2):
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("unresolved", ["finish_response_missing"]), JOURNAL_GAP])
        self.operate("claim", 1, "not_pending", event=event_key(), version=1)
        self.assertEqual(self.document()["events"], [])

    def test_empty_policy_is_a_complete_pass_without_a_registry_file(self) -> None:
        self.write_roster([])
        self.policy.update(closures=[], tasks=[], checkouts=[])
        result = self.reconcile()
        self.assertEqual(result["closures"], [])
        self.assertEqual(result["coverage"]["roster"]["value"], {"assignments": 0, "excluded": [], "missing": []})
        self.assertFalse((self.registry / "registry.json").exists())


class IdentityTests(ObserverCase):
    def test_unmapped_or_ambiguous_identity_is_unresolved(self) -> None:
        tasks, checkouts = copy.deepcopy(self.policy["tasks"]), self.policy["checkouts"]
        shared = copy.deepcopy(tasks)
        shared[1]["aliases"].append(".ai/tasks/completed/007-sample")
        cases = {
            "unmapped task": ({"tasks": tasks[1:]}, "task_unmapped"),
            "alias of two tasks": ({"tasks": shared}, "task_ambiguous"),
            "swapped tasks": ({"tasks": [{**tasks[0], "aliases": tasks[1]["aliases"]},
                                         {**tasks[1], "aliases": tasks[0]["aliases"]}]}, "identity_mismatch"),
            "unmapped checkout": ({"checkouts": checkouts[1:]}, "checkout_unmapped")}
        for name, (changes, reason) in cases.items():
            with self.subTest(name):
                self.policy.update(tasks=tasks, checkouts=checkouts)
                self.policy.update(changes)
                result = self.reconcile("incomplete", "closures_unresolved")
                self.assertEqual(self.rows(result), [("unresolved", [reason])])
        self.assertFalse((self.registry / "registry.json").exists())

    def test_every_place_of_the_evidence_needs_a_mapped_checkout(self) -> None:
        checkouts = [str(self.project.root), str(self.project.second)]
        archive = self.project.archive()
        state = str(self.project.second / closures.ARCHIVED_TASK / "state.md")
        for name, candidate in (("live", self.project.candidate(state=state)), ("archived", None)):
            for mapped in ([checkouts[0]], [checkouts[1]], checkouts):
                with self.subTest(name, mapped=len(mapped), first=mapped[0]):
                    if candidate is None and self.project.root.exists():
                        self.project.relocated(archive)
                    self.policy["checkouts"] = mapped
                    self.policy["closures"] = [candidate or self.project.candidate(
                        state=state, archives=[str(archive)])]
                    is_whole = mapped == checkouts
                    result = self.reconcile(*(["complete"] if is_whole else ["incomplete", "closures_unresolved"]))
                    self.assertEqual(self.rows(result), [
                        ("verified", []) if is_whole else ("unresolved", ["checkout_unmapped"])])

    def test_task_that_was_archived_before_is_the_same_alias(self) -> None:
        self.policy["tasks"][0]["aliases"] = [".ai/tasks/completed/007-sample"]
        self.assertEqual(self.reconcile()["closures"][0]["task_id"], TASK)

    def test_registry_of_another_project_is_not_used(self) -> None:
        self.reconcile()
        self.policy["project_id"] = "project-b"
        with self.assert_no_write():
            self.reconcile("invalid", "registry_unmapped")


class GenerationTests(ObserverCase):
    def test_defect_updates_the_event_and_a_reopening_permits_the_next_one(self) -> None:
        self.reconcile()
        defect = self.project.correction()
        self.policy["closures"] = [self.project.candidate(corrections=[defect])]
        self.assertEqual(self.reconcile()["closures"][0]["event"],
                         {"status": "superseded", "event_id": event_key(), "generation": 1, "version": 2})
        reopened = self.project.correction(correction_id="correction-2", decision="reopened")
        # The later closure comes first in the policy, but the reopening precedes it in time.
        self.policy["closures"] = [self.later.candidate(),
                                   self.project.candidate(corrections=[defect, reopened])]
        rows = self.reconcile()["closures"]
        self.assertEqual([row["event"] for row in rows], [
            {"status": "created", "event_id": event_key(2), "generation": 2, "version": 1},
            {"status": "superseded", "event_id": event_key(), "generation": 1, "version": 3}])
        with self.assert_no_write():
            self.reconcile()

    def test_reopening_comes_first_although_the_next_closure_proves_more(self) -> None:
        reopened = self.project.correction(decision="reopened")
        defects = [self.later.correction(correction_id=f"correction-{number}", recorded_at=at(0))
                   for number in (2, 3)]
        self.policy["closures"] = [self.later.candidate(corrections=defects),
                                   self.project.candidate(corrections=[reopened])]
        rows = self.reconcile()["closures"]
        self.assertEqual([row["event"]["generation"] for row in rows], [2, 1])

    def test_later_closure_without_a_proven_reopening_is_a_visible_gap(self) -> None:
        self.policy["closures"] = [self.project.candidate(), self.later.candidate()]
        for _ in range(2):
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("verified", []), ("unresolved", ["reopening_unproven"])])
        self.assertEqual(len(self.document()["events"]), 1)

    def test_correction_of_an_earlier_finish_does_not_fit_a_later_one(self) -> None:
        stale = self.project.correction()
        self.reconcile()
        self.project.write_journal(command_attempts=[closures.attempt(number) for number in (1, 2, 3)])
        self.policy["closures"] = [self.project.candidate(corrections=[stale])]
        with self.assert_no_write():
            result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(self.rows(result), [("unresolved", ["correction_invalid"])])

    def test_contradiction_is_kept_once_for_all_checkouts(self) -> None:
        self.reconcile()
        self.project.write_journal(command_attempts=[closures.attempt(number) for number in (1, 3)])
        state = str(self.project.second / closures.ARCHIVED_TASK / "state.md")
        self.policy["closures"] = [self.project.candidate(), self.project.candidate(state=state)]
        for _ in range(2):
            result = self.reconcile("incomplete", "closures_unresolved", "reconciliation_required")
            self.assertEqual(self.rows(result), [("unresolved", ["facts_incomparable"])] * 2)
            self.assertEqual(len(result["reconciliation"]), 1)
        self.assertEqual(len(self.event()["versions"]), 1)


class ReplayTests(ObserverCase):
    def test_publication_during_a_lease_leaves_the_successor_pending(self) -> None:
        self.policy["closures"] = [self.project.managed(self.provisional_record())]
        self.reconcile("incomplete", "closures_provisional")
        token = self.claim()
        self.project.delivered()
        self.reconcile()
        for version in (1, 2):
            with self.subTest(version), self.assert_no_write():
                held = {"event": event_key(), "version": version, "token": token}
                self.operate("save-result", 1, "stale_token", **held, result=self.result_file())
                self.operate("acknowledge", 1, "stale_token", **held, result_digest=digest(RESULT))
        self.assertEqual([item["state"] for item in self.event()["versions"]], ["superseded", "pending"])

    def test_earlier_proof_after_the_terminal_version_queues_nothing(self) -> None:
        record = self.provisional_record()
        earlier = record.read_bytes()
        self.policy["closures"] = [self.project.managed(record)]
        self.reconcile("incomplete", "closures_provisional")
        self.project.delivered()
        self.reconcile()
        self.finish_version(2)
        self.project.write(record, earlier)
        with self.assert_no_write():
            [row] = self.reconcile()["closures"]
        self.assertEqual((row["event"]["status"], row["event"]["version"], row["status"], row["delivery"]["status"]),
                         ("unchanged", 2, "verified", "complete"))
        self.assertEqual([item["state"] for item in self.event()["versions"]], ["superseded", "done"])

    def test_pass_ends_expired_leases_and_names_what_an_effect_holds(self) -> None:
        self.policy["closures"].append(self.candidate_of_other())
        self.reconcile()
        self.claim()
        other = event_key(task=OTHER_TASK)
        token = self.operate("claim", event=other, version=1)["token"]
        self.operate("start-effect", status="saved", event=other, version=1, token=token, effect="effect-1")
        result = self.reconcile("incomplete", "effects_outstanding", clock=Clock(LEASE))
        self.assertEqual(result["recovered"], [{"event_id": event_key(), "generation": 1, "version": 1,
                                                "state": "pending", "result_digest": None}])
        self.assertEqual(result["held"], [other])
        self.clock = Clock(LEASE)
        self.operate("claim", 1, "not_pending", event=other, version=1)
        self.operate("settle-effect", status="settled", event=other, effect="effect-1",
                     evidence_digest=digest(b"settled"))
        self.assertEqual(self.reconcile(clock=Clock(LEASE))["held"], [])


class TriageTests(ObserverCase):
    def interrupted(self, seconds: float, revision: int = 1) -> Json:
        return sweeps.interruption(at(seconds), revision=revision, project_id=PROJECT)

    @staticmethod
    def scoped(*gaps: Json) -> list[Json]:
        return [{**gap, "project_id": PROJECT} for gap in gaps]

    def gap_kinds(self, result: Json) -> list[str]:
        return sorted(gap["kind"] for gap in result["gaps"])

    def test_lost_session_gives_one_item_and_a_new_epoch_adds_one(self) -> None:
        self.policy["closures"] = []
        self.project.journal.unlink()
        signals = [self.signal(1)]
        self.write_roster([self.assignment()], signals)
        result = self.reconcile("incomplete", "interruptions_open", "signal_gaps", clock=Clock(61))
        self.assertEqual(result["triage"], [self.interrupted(61)])
        with self.assert_no_write():
            again = self.reconcile("incomplete", "interruptions_open", "signal_gaps", clock=Clock(600))
        self.assertEqual((again["triage"], again["gaps"]), (result["triage"], result["gaps"]))
        restarted = self.signal(1, writer_epoch=2, seconds=650)
        self.write_roster([self.assignment()], [*signals, restarted])
        result = self.reconcile("incomplete", "interruptions_open", "signal_gaps", clock=Clock(700))
        self.assertEqual(result["triage"], [self.interrupted(61), sweeps.triage(restarted, project_id=PROJECT)])
        with self.assert_no_write():
            self.reconcile("incomplete", "interruptions_open", "signal_gaps", clock=Clock(800))
        document = self.document()
        self.assertEqual(document["events"], [])
        self.assertEqual(document["cursors"], [sweeps.cursor(1, project_id=PROJECT),
                                               sweeps.cursor(1, project_id=PROJECT, writer_epoch=2)])

    def test_recovered_finish_is_linked_once_and_the_lost_signal_stays_visible(self) -> None:
        blocked = self.signal(1, "blocked", expense_ids=["expense-1"])
        self.write_roster([self.assignment()], [blocked], [sweeps.watermark(2)])
        missing = self.project.response.read_bytes()
        self.project.response.unlink()
        for seconds in (61, 90):
            result = self.reconcile("incomplete", "closures_unresolved", "interruptions_open", "signal_gaps",
                                    clock=Clock(seconds))
            self.assertCountEqual(result["triage"], [self.interrupted(61), sweeps.triage(blocked, project_id=PROJECT)])
            self.assertEqual((result["links"], self.document()["events"]), ([], []))
        self.project.write(self.project.response, missing)
        link = {"project_id": PROJECT, "result_id": RESULT_ID, "task_id": TASK,
                "finish_revision": digest(self.project.journal.read_bytes())}
        for seconds in (200, 300):
            result = self.reconcile("incomplete", "signal_gaps", clock=Clock(seconds))
            self.assertEqual((result["links"], len(result["triage"])), ([link], 2))
            self.assertIn(self.scoped(sweeps.sequence_gap(2, 2))[0], result["gaps"])
        shown = self.status(1)
        self.assertEqual((shown["gaps"], shown["links"]), (result["gaps"], [link]))
        self.assertEqual(len(self.event()["versions"]), 1)
        self.assertNotIn("expense-1", json.dumps([result, shown, self.document()]))

    def test_interruption_stays_open_until_its_assignment_is_closed(self) -> None:
        self.policy["closures"] = []
        self.project.journal.unlink()
        self.write_roster([self.assignment(attempts={})])
        for _ in range(2):
            result = self.reconcile("incomplete", "interruptions_open", clock=Clock(61))
            self.assertEqual((result["triage"], result["gaps"]),
                             ([sweeps.interruption(at(61), "unstarted", project_id=PROJECT)], []))
        self.assertEqual(self.status(1)["reasons"], ["interruptions_open"])
        self.write_roster([self.assignment(attempts={}, closed=True)])
        self.assertEqual(self.reconcile(clock=Clock(61))["triage"], result["triage"])

    def test_link_follows_the_retained_proof_after_the_evidence_is_gone(self) -> None:
        self.write_roster([self.assignment(closed=True)], [self.signal(1, "failed")])
        [link] = self.reconcile()["links"]
        self.project.response.unlink()
        with self.assert_no_write():
            result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(result["links"], [link])

    def test_every_kind_of_gap_is_visible_in_the_pass_and_in_the_status(self) -> None:
        roster = [self.assignment(heartbeat_at=None, attempts={"a-1": ["coding", "planning"]})]
        self.write_roster(roster, [self.signal(2, writer_epoch=2)], [sweeps.watermark(4, writer_epoch=2)])
        expected = ["epoch_missing", "liveness_unknown", "phase_missing", "phase_missing", "sequence_missing",
                    "sequence_missing"]
        for _ in range(2):
            self.assertEqual(self.gap_kinds(self.reconcile("incomplete", "signal_gaps")), expected)
            self.assertEqual(self.gap_kinds(self.status(1)), expected)

    def test_contradicting_signals_are_visible_and_move_no_cursor(self) -> None:
        self.write_roster([self.assignment(closed=True, attempts={"a-1": []})],
                          [self.signal(1), self.signal(1, "completed")])
        with self.subTest("pass"):
            result = self.reconcile("incomplete", "signal_conflicts")
            self.assertEqual([row["revision"] for row in result["conflicts"]], [[1, 1]])
        self.assertEqual(self.document()["cursors"], [])
        self.assertEqual(self.status(1)["conflicts"], result["conflicts"])

    def test_sweep_receives_the_roster_and_the_verified_proofs_and_its_result_is_stored(self) -> None:
        self.write_roster([self.assignment()], [self.signal(1, "failed")], [sweeps.watermark(2)])
        self.policy["closures"].append(self.candidate_of_other())
        given: list[tuple[Any, ...]] = []
        returned: list[Json] = []
        sweep = observer.delivery_closure.sweep_assignments

        def recorded(*arguments: Any) -> Json:
            given.append(copy.deepcopy(arguments))
            returned.append(sweep(*arguments))
            return copy.deepcopy(returned[-1])

        with mock.patch.object(observer.delivery_closure, "sweep_assignments", recorded):
            result = self.reconcile("incomplete", "signal_gaps", clock=Clock(61))
        [(roster, signals, watermarks, proofs, cursors, reviewed, now, deadline)], [found] = given, returned
        proven = [closures.closure.verify_candidate(candidate, closures.read_bytes)["proof"]
                  for candidate in self.policy["closures"]]
        self.assertEqual((roster, signals, watermarks), ([self.assignment()], [self.signal(1, "failed")],
                                                         [sweeps.watermark(2)]))
        self.assertCountEqual(proofs, proven)
        self.assertEqual((cursors, reviewed, now, deadline), ([], [], at(61), DEADLINE))
        document = self.document()
        self.assertEqual((document["triage"], document["links"], document["cursors"]),
                         (found["reviews"], found["links"], found["cursors"]))
        self.assertTrue(all(found[name] for name in ("reviews", "links", "cursors", "gaps")))
        self.assertEqual((result["gaps"], result["conflicts"]), (found["gaps"], found["conflicts"]))

    def test_assignment_outside_the_policy_is_left_out_and_named(self) -> None:
        roster = [self.assignment(closed=True, attempts={"a-1": []}),
                  self.assignment(project_id="project-b", attempts={"b-1": ["coding"]}),
                  self.assignment(assignment=sweeps.assignment("result-2"), attempts={"c-1": ["coding"]}),
                  self.assignment(assignment=sweeps.assignment("result-3"), attempts={"d-1": ["coding"]}),
                  self.assignment(assignment=sweeps.assignment("result-4"), attempts={"e-1": ["coding"]})]
        signals = [self.signal(1, "failed", attempt_id=name, result_id=result) for name, result in (
            ("b-1", RESULT_ID), ("c-1", "result-2"), ("d-1", "result-3"), ("e-1", "result-4"))]
        self.write_roster(roster, signals, [sweeps.watermark(1, "b-1")])
        self.policy["tasks"][0]["result_ids"] = [RESULT_ID, "result-3", "result-5"]
        self.policy["tasks"][1]["result_ids"] = ["result-3", "result-4"]
        result = self.reconcile("incomplete", "roster_incomplete")
        self.assertEqual(result["triage"], [])
        roster_coverage = result["coverage"]["roster"]["value"]
        self.assertEqual((roster_coverage["assignments"], roster_coverage["missing"]),
                         (1, ["result-3", "result-4", "result-5"]))
        self.assertCountEqual(roster_coverage["excluded"], [
            {"project_id": "project-b", "result_id": RESULT_ID, "reason": "project_unmapped"},
            {"project_id": PROJECT, "result_id": "result-2", "reason": "result_unmapped"},
            {"project_id": PROJECT, "result_id": "result-3", "reason": "result_ambiguous"},
            {"project_id": PROJECT, "result_id": "result-4", "reason": "identity_mismatch"}])
        self.assertEqual(self.status(1)["coverage"]["roster"], result["coverage"]["roster"])

    def test_stored_result_that_left_the_roster_is_named(self) -> None:
        self.write_roster([self.assignment(closed=True)], [self.signal(1, "failed")])
        self.reconcile()
        self.write_roster([])
        self.policy["tasks"][0]["result_ids"] = []
        result = self.reconcile("incomplete", "roster_incomplete")
        self.assertEqual(result["coverage"]["roster"]["value"]["missing"], [RESULT_ID])
        self.assertEqual(len(self.document()["triage"]), 1)

    def pass_with_policy(self, code: int = 1, *, clock: Clock) -> Json:
        self.write_policy()
        return self.operate("reconcile", code, clock=clock)

    def assert_named_after_leaving(self) -> None:
        self.write_roster([])
        self.policy["tasks"][0]["result_ids"] = []
        result = self.pass_with_policy(clock=Clock(61))
        self.assertEqual(result["coverage"]["roster"]["value"]["missing"], [RESULT_ID])

    def test_result_that_only_a_stored_cursor_names_is_missed(self) -> None:
        self.policy["closures"] = []
        self.project.journal.unlink()
        self.write_roster([self.assignment(closed=True)], [self.signal(1), self.signal(2, "completed")])
        self.pass_with_policy(0, clock=Clock(1))
        document = self.document()
        self.assertEqual((len(document["cursors"]), document["triage"]), (1, []))
        self.assert_named_after_leaving()

    def test_result_that_only_a_stored_finding_names_is_missed(self) -> None:
        self.policy["closures"] = []
        self.write_roster([self.assignment(attempts={})])
        self.pass_with_policy(clock=Clock(61))
        document = self.document()
        self.assertEqual((document["cursors"], len(document["triage"])), ([], 1))
        self.assert_named_after_leaving()

    def test_roster_that_cannot_be_used_stops_only_the_sweep(self) -> None:
        good = self.assignment(closed=True)
        path = self.write_roster([good], [self.signal(1, "failed")])
        whole = path.read_bytes()

        def replaced(**changes: Any) -> Callable[[], Any]:
            return lambda: path.write_bytes(as_bytes({**json.loads(whole), **changes}))

        link = self.private / "roster-link.json"
        link.symlink_to(path)
        cases: dict[str, tuple[Callable[[], Any], str]] = {
            "missing": (path.unlink, "roster_unavailable"), "public": (lambda: path.chmod(0o644), "roster_unavailable"),
            "link": (lambda: self.policy.update(roster=str(link)), "roster_unavailable"),
            "no JSON": (lambda: path.write_bytes(b"{"), "roster_invalid"),
            "unknown field": (replaced(note=1), "roster_invalid"),
            "other version": (replaced(schema_version=2), "roster_invalid"),
            "no list": (replaced(assignments=None), "roster_invalid"),
            "malformed assignment": (replaced(assignments=[good, {"project_id": PROJECT}]), "roster_invalid"),
            "signal of an unlisted attempt": (replaced(signals=[self.signal(1, attempt_id="z-1")]), "roster_invalid"),
            "repeated assignment": (replaced(assignments=[good, good]), "roster_invalid")}
        for name, (damage, reason) in cases.items():
            with self.subTest(name):
                shutil.rmtree(self.registry)
                self.registry.mkdir(mode=0o700)
                self.policy["roster"] = str(self.write(path, whole))
                damage()
                result = self.reconcile("incomplete", reason)
                self.assertEqual(result["coverage"]["roster"], {"value": None, "reason": reason})
                self.assertEqual(self.rows(result), [("verified", [])])
                document = self.document()
                self.assertEqual((len(document["events"]), document["triage"], document["cursors"]), (1, [], []))
                self.assertEqual(self.status(1)["coverage"]["roster"], result["coverage"]["roster"])


class PolicyTests(ObserverCase):
    def test_pass_without_a_grant_does_nothing_and_names_the_cause(self) -> None:
        self.reconcile()
        cases: dict[str, tuple[Json, str]] = {
            "disabled": ({"enabled": False}, "policy_disabled"),
            "retention": ({"retention": {"confirmed": False, "reference": None}}, "retention_unconfirmed")}
        original = copy.deepcopy(self.policy)
        for name, (changes, reason) in cases.items():
            with self.subTest(name), self.assert_no_write():
                self.policy = {**original, **changes, "closures": [self.candidate_of_other()]}
                result = self.reconcile("refused", reason)
                self.assertEqual(result["closures"], [])
                self.operate("claim", 1, "refused", event=event_key(), version=1)
        with self.subTest("absent"), self.assert_no_write():
            (self.private / "policy.json").unlink()
            result = self.pass_without_policy("refused", "policy_absent")
            self.assertIsNone(result["policy"])

    def test_owner_can_look_and_finish_leased_work_without_a_grant(self) -> None:
        self.reconcile()
        token = self.claim()
        self.policy["enabled"] = False
        [event] = self.status()["registry"]["events"]
        self.assertEqual(event["versions"][0]["state"], "leased")
        candidate = self.write(self.private / "candidate.json", as_bytes(self.project.candidate()))
        with self.assert_no_write():
            self.assertEqual(self.run_command("check", 0, candidate=candidate)["status"], "verified")
        held = {"event": event_key(), "version": 1, "token": token}
        self.operate("start-effect", 1, "refused", **held, effect="effect-1")
        self.operate("save-result", status="saved", **held, result=self.result_file())
        self.operate("acknowledge", status="acknowledged", **held, result_digest=digest(RESULT))

    def test_unsafe_policy_file_is_not_used(self) -> None:
        path, moved = self.write_policy(), self.private / "moved.json"
        path.chmod(0o644)
        with self.subTest("public"):
            self.pass_without_policy("refused", "policy_unavailable")
        path.chmod(0o600)
        path.rename(moved)
        path.symlink_to(moved)
        with self.subTest("link"):
            self.pass_without_policy("refused", "policy_unavailable")
        self.assertEqual(list(self.registry.iterdir()), [])

    def test_malformed_policy_is_invalid_input(self) -> None:
        original = copy.deepcopy(self.policy)
        task = original["tasks"][0]
        cases: dict[str, Json] = {
            "unknown field": {"note": 1}, "other version": {"schema_version": 2}, "other kind": {"kind": "policy"},
            "revision": {"revision": 0}, "enabled is no boolean": {"enabled": 1}, "hints": {"hints": None},
            "relative registry": {"registry": "registry"}, "relative roster": {"roster": "roster.json"},
            "relative checkout": {"checkouts": ["work"]}, "repeated checkout": {"checkouts": ["/work", "/work"]},
            "repeated task": {"tasks": [task, task]}, "task field": {"tasks": [{**task, "note": 1}]},
            "absolute alias": {"tasks": [{**task, "aliases": ["/work/task"]}]},
            "alias outside": {"tasks": [{**task, "aliases": ["../task"]}]},
            "empty project": {"project_id": ""}, "closures": {"closures": {}}, "lease": {"lease_seconds": 0},
            "deadline": {"deadline_seconds": "60"}, "interval": {"interval_seconds": True},
            "confirmed without a reference": {"retention": {"confirmed": True, "reference": None}}}
        for name, changes in cases.items():
            with self.subTest(name):
                self.policy = {**original, **changes}
                self.reconcile("invalid", "policy_invalid")
        for name, data in (("no JSON", b"{"), ("list", b"[]"), ("nested", b"[" * 5000 + b"]" * 5000),
                           ("missing field", as_bytes({"schema_version": 1, "kind": "observer_policy"}))):
            with self.subTest(name):
                self.write(self.private / "policy.json", data)
                self.pass_without_policy("invalid", "policy_invalid")
        self.assertEqual(list(self.registry.iterdir()), [])

    def changing_pass(self, call: int, change: Callable[[], Any]) -> tuple[Json, bytes | None]:
        """Change the policy at one reading of the clock. Return the result and the registry of that moment."""
        path, seen = self.registry / "registry.json", []

        def act() -> None:
            seen.append(path.read_bytes() if path.exists() else None)
            change()

        clock = Clock(61)
        clock.actions[call] = act
        self.write_policy()
        result = self.operate("reconcile", 1, clock=clock)
        self.assertEqual(path.read_bytes() if path.exists() else None, seen[0])
        return result, seen[0]

    def test_policy_that_changes_during_a_pass_stops_every_later_change(self) -> None:
        self.write_roster([self.assignment()], [self.signal(1)])
        self.policy["closures"].append(self.candidate_of_other())
        original, path = copy.deepcopy(self.policy), self.private / "policy.json"
        probe = Clock(61)
        self.reconcile("incomplete", "signal_gaps", clock=probe)
        changes: dict[str, Callable[[], Any]] = {
            "revision": lambda: self.write_policy(revision=2),
            "closure withdrawn": lambda: self.write_policy(closures=[]),
            "disabled": lambda: self.write_policy(enabled=False), "removed": path.unlink}
        self.assertGreaterEqual(probe.calls, 5)
        stored = set()
        for name, change in changes.items():
            for is_repeated, call in itertools.product((False, True), range(2, probe.calls)):
                with self.subTest(name, call=call, repeated=is_repeated):
                    self.policy = copy.deepcopy(original)
                    if not is_repeated:
                        shutil.rmtree(self.registry)
                        self.registry.mkdir(mode=0o700)
                    result, found = self.changing_pass(call, change)
                    self.assertEqual((result["status"], result["reasons"]), ("inconclusive", ["policy_changed"]))
                    stored.add(found)
                    if not is_repeated:
                        self.policy = copy.deepcopy(original)
                        self.reconcile("incomplete", "signal_gaps", clock=Clock(61))
        self.assertGreaterEqual(len(stored), 4, "the change must happen before each of the writes")


class FailureTests(ObserverCase):
    def prepare(self) -> None:
        """Give a pass that registers two events, recovers a lease and stores triage."""
        self.reconcile()
        self.claim()
        self.policy["closures"].append(self.candidate_of_other())
        self.write_roster([self.assignment()], [self.signal(1, "failed"), self.signal(2)])
        self.write_policy()

    def test_every_interrupted_write_is_completed_by_the_next_pass(self) -> None:
        self.prepare()
        source = self.private / "before"
        shutil.copytree(self.registry, source)

        def reset() -> None:
            shutil.rmtree(self.registry)
            shutil.copytree(source, self.registry)

        def run(disk: Any, *expected: str) -> Json:
            with disk.watch():
                return self.pass_without_policy(*expected, clock=Clock(LEASE))

        complete = registries.Disk()
        reset()
        expected = run(complete, "incomplete", "signal_gaps")
        after = self.document()
        self.assertEqual(len(complete.replaced), 3)
        self.assertEqual((len(after["events"]), len(after["triage"]), len(after["cursors"]), len(after["links"])),
                         (2, 2, 1, 1))
        for number, is_done in itertools.product(range(1, complete.calls + 1), (False, True)):
            with self.subTest(call=number, done=is_done):
                reset()
                result = run(registries.Disk(number, is_done_first=is_done), "unavailable", "registry_unavailable")
                self.assertEqual([row["status"] for row in result["closures"]], ["verified"] * 2)
                stored = self.document()
                self.assertEqual(bool(stored["triage"]), bool(stored["cursors"]))
                repeated = run(registries.Disk(), "incomplete", "signal_gaps")
                self.assertEqual(self.document(), after)
                self.assertEqual((repeated["triage"], repeated["gaps"]), (expected["triage"], expected["gaps"]))

    def test_registry_damaged_before_the_last_look_ends_the_pass_as_unavailable(self) -> None:
        self.write_policy()
        snapshot, calls = observer.Registry.snapshot, itertools.count(1)

        def damage(registry: Any) -> Json:
            if next(calls) == 2:
                self.write(self.registry / "registry.json", b"{")
            return snapshot(registry)

        with mock.patch.object(observer.Registry, "snapshot", damage):
            result = self.pass_without_policy("unavailable", "registry_damaged")
        self.assertEqual((self.rows(result), result["registry"]), ([("verified", [])], None))

    def test_second_pass_at_any_moment_of_the_first_adds_nothing(self) -> None:
        self.prepare()
        source = self.private / "before"
        shutil.copytree(self.registry, source)
        probe = Clock(LEASE)
        self.reconcile("incomplete", "signal_gaps", clock=probe)
        after = self.document()
        for call in range(1, probe.calls + 1):
            with self.subTest(call=call):
                shutil.rmtree(self.registry)
                shutil.copytree(source, self.registry)
                clock = Clock(LEASE)
                clock.actions[call] = lambda: self.pass_without_policy(
                    "incomplete", "signal_gaps", clock=Clock(LEASE))
                self.pass_without_policy("incomplete", "signal_gaps", clock=clock)
                self.assertEqual(self.document(), after)

    def test_held_lock_ends_the_pass_with_every_row_that_it_verified(self) -> None:
        with open(self.write(self.registry / "lock", b""), "r+b") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            result = self.reconcile("unavailable", "busy")
        self.assertEqual(self.rows(result), [("verified", [])])
        self.assertIsNone(result["closures"][0]["event"])
        self.assertEqual(result["coverage"]["roster"], {"value": None, "reason": "not_reached"})
        self.reconcile()

    def test_retry_after_a_held_lock_takes_a_fresh_time(self) -> None:
        with open(self.write(self.registry / "lock", b""), "r+b") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            clock = Clock(0, step=10)
            # The first reading starts the pass, the second belongs to the attempt that finds the lock held.
            clock.actions[3] = lambda: fcntl.flock(holder, fcntl.LOCK_UN)
            self.reconcile(clock=clock)
        self.assertEqual(self.event()["versions"][0]["registered_at"], at(20))

    def test_each_change_takes_its_time_when_it_starts(self) -> None:
        self.policy["closures"].append(self.candidate_of_other())
        self.write_roster([self.assignment(seconds=-DEADLINE)], [self.signal(1)])
        self.reconcile("incomplete", "signal_gaps", clock=Clock(0, step=10))
        document = self.document()
        times = [event["versions"][0]["registered_at"] for event in document["events"]]
        self.assertEqual(times, [at(10), at(20)])
        self.assertEqual((document["triage"][0]["observed_at"], document["last_time"], document["clock"]),
                         (at(40), at(40), "ok"))

    def test_uncertain_clock_keeps_the_evidence_and_suspends_the_triage(self) -> None:
        self.reconcile(clock=Clock(1000))
        self.policy["closures"].append(self.candidate_of_other())
        self.write_roster([self.assignment()], [self.signal(1, "failed"), self.signal(2)])
        for _ in range(2):
            result = self.reconcile("incomplete", "clock_uncertain", "signal_gaps", clock=Clock(500))
            self.assertEqual(result["registry"]["clock"], "uncertain")
            self.assertEqual(self.rows(result), [("verified", [])] * 2)
            document = self.document()
            self.assertEqual((len(document["events"]), document["triage"], document["cursors"]), (2, [], []))
        self.clock = Clock(500)
        shown = self.status(1)
        self.assertEqual((shown["registry"]["clock"], shown["reasons"]), ("uncertain", ["clock_uncertain", "signal_gaps"]))
        self.operate("claim", 1, "clock_uncertain", event=event_key(), version=1)
        revision = shown["registry"]["revision"]
        self.operate("confirm-clock", 1, "clock_uncertain", revision=revision + 1)
        self.operate("confirm-clock", status="settled", revision=revision)
        result = self.reconcile("incomplete", "signal_gaps", clock=Clock(501))
        self.assertEqual(len(result["triage"]), 2)

    def test_clock_that_goes_back_during_a_pass_gives_no_duration(self) -> None:
        clock = Clock(100)
        clock.actions[3] = lambda: setattr(clock, "seconds", 50)
        result = self.reconcile("incomplete", "clock_uncertain", clock=clock)
        self.assertEqual(result["duration_seconds"], {"value": None, "reason": "clock_uncertain"})
        self.assertEqual(result["closures"][0]["event"]["status"], "created")

    def test_registry_that_cannot_be_used_ends_every_command_with_its_cause(self) -> None:
        self.reconcile()
        self.claim()
        path = self.registry / "registry.json"
        original = self.private / "original"
        shutil.copytree(self.registry, original)
        proof = next((self.registry / "proofs").iterdir()).name
        cases: dict[str, tuple[Callable[[], Any], str]] = {
            "damaged": (lambda: path.write_bytes(b"{"), "registry_damaged"),
            "lost": (path.unlink, "registry_damaged"),
            "other version": (lambda: path.write_bytes(as_bytes({"schema_version": 2})), "unsupported_version"),
            "lost proof": ((self.registry / "proofs" / proof).unlink, "registry_damaged"),
            "public directory": (lambda: self.registry.chmod(0o755), "registry_unavailable"),
            "no directory": (lambda: shutil.rmtree(self.registry), "registry_unavailable")}
        for name, (damage, reason) in cases.items():
            with self.subTest(name):
                shutil.rmtree(self.registry, ignore_errors=True)
                shutil.copytree(original, self.registry)
                damage()
                before = files(self.registry) if self.registry.exists() else None
                self.reconcile("unavailable", reason)
                self.operate("status", 3)
                self.operate("claim", 3, event=event_key(), version=1)
                self.assertEqual(files(self.registry) if self.registry.exists() else None, before)

    def test_log_store_is_never_read(self) -> None:
        store = self.private / "store"
        (store / "runs").mkdir(parents=True)
        inside = self.write(store / "response.json", self.project.response.read_bytes())
        self.write_roster([self.assignment()])
        roster = self.write(store / "roster.json", (self.private / "roster.json").read_bytes())
        self.policy.update(closures=[self.project.candidate(response=str(inside))], roster=str(roster))
        with mock.patch.dict(os.environ, {"ORCHESTRAIL_LOG_ROOT": str(store)}):
            result = self.reconcile("incomplete", "closures_unresolved", "roster_unavailable")
        self.assertEqual(self.rows(result), [("unresolved", ["evidence_unavailable"]), JOURNAL_GAP])


class HintTests(ObserverCase):
    def setUp(self) -> None:
        super().setUp()
        self.policy.update(closures=[], hints=True)

    def sources(self, row: Json) -> list[tuple[str, str]]:
        return [(source["kind"], source["reference"]) for source in row["sources"]]

    def test_saved_response_restores_the_event_without_a_policy_entry_or_a_hint(self) -> None:
        reference = self.save_named("responses", self.project.response.read_bytes())
        for hints in (False, True):
            self.policy["hints"] = hints
            result = self.reconcile()
            [row] = result["closures"]
            self.assertEqual((self.sources(row), row["status"], row["task_id"], row["event"]["event_id"]),
                             ([("response", reference)], "verified", TASK, event_key()))
            self.assertEqual(result["coverage"]["responses"], {"value": {"found": 1}, "reason": None})

    def test_all_pointers_to_one_finish_give_one_row(self) -> None:
        data = self.project.response.read_bytes()
        response = self.save_named("responses", data)
        first = self.save_hint(response_digest=digest(data))
        second = self.save_hint(response_digest=digest(data), task_path=None)
        [row] = self.reconcile()["closures"]
        self.assertCountEqual(self.sources(row), [("response", response), ("hint", first), ("hint", second)])
        self.policy["closures"] = [self.project.candidate(corrections=[self.project.correction()])]
        [row] = self.reconcile()["closures"]
        self.assertEqual(self.sources(row)[0], ("policy", "closures/0"))
        self.assertEqual((len(row["sources"]), row["event"]["version"]), (4, 2))
        with self.assert_no_write():
            for reference in (first, second):
                (self.registry / reference).rename(self.private / "removed.json")
                self.assertEqual(len(self.reconcile()["closures"]), 1)
                (self.private / "removed.json").rename(self.registry / reference)

    def test_repeated_finish_with_other_bytes_is_no_second_completion(self) -> None:
        self.save_named("responses", self.project.response.read_bytes())
        self.reconcile()
        [version] = self.event()["versions"]
        repeated = closures.encoded({**self.project.answer(), "hook_receipts": []})
        self.assertNotEqual(repeated, self.project.response.read_bytes())
        self.save_named("responses", repeated)
        before = (self.registry / "registry.json").read_bytes()
        [row] = self.reconcile()["closures"]
        self.assertEqual((len(row["sources"]), row["event"]["status"]), (2, "unchanged"))
        self.assertEqual((self.registry / "registry.json").read_bytes(), before)
        self.assertEqual([path.name for path in (self.registry / "proofs").iterdir()], [version["proof_digest"]])

    def test_registered_response_stays_verified_after_its_evidence_is_gone(self) -> None:
        self.save_named("responses", self.project.response.read_bytes())
        self.reconcile()
        shutil.rmtree(self.project.root)
        with self.assert_no_write():
            self.assertEqual(self.rows(self.reconcile()), [("verified", [])])

    def test_response_is_verified_from_the_cleanup_archive(self) -> None:
        data = self.project.response.read_bytes()
        archive = self.project.archive()
        owner = digest(closures.SPEC.encode())
        archive.parent.rename(archive.parent.parent / owner)
        shutil.rmtree(self.project.root)
        self.save_named("responses", data)
        self.assertEqual(self.rows(self.reconcile()), [("verified", [])])
        self.assertEqual(self.event()["event_id"], event_key())

    def test_managed_hint_finds_the_record_and_follows_its_publication(self) -> None:
        self.provisional_record()
        reference = self.save_hint(mode="managed", task_path=None)
        [row] = self.reconcile("incomplete", "closures_provisional")["closures"]
        self.assertEqual((self.sources(row), row["mode"], row["event"]["version"]),
                         ([("hint", reference)], "managed", 1))
        self.project.delivered()
        [row] = self.reconcile()["closures"]
        self.assertEqual((row["status"], row["event"]["event_id"], row["event"]["version"]),
                         ("verified", event_key(), 2))
        self.policy["closures"] = [self.project.managed(self.project.delivered())]
        [row] = self.reconcile()["closures"]
        self.assertEqual(self.sources(row), [("policy", "closures/0"), ("hint", reference)])

    def test_hint_without_evidence_is_unresolved(self) -> None:
        missing = digest(b"missing")
        cases = {
            "no digest": ({}, "finish_response_missing"),
            "lost response": ({"response_digest": missing}, "finish_response_missing"),
            "unmapped checkout": ({"checkout": str(self.base / "elsewhere")}, "checkout_unmapped"),
            "no delivery record": ({"mode": "managed"}, "receipt_missing"),
            "other specification": ({"mode": "managed", "spec_path": OTHER["SPEC"]}, "receipt_missing")}
        for name, (changes, reason) in cases.items():
            with self.subTest(name):
                shutil.rmtree(self.registry / "hints", ignore_errors=True)
                self.save_hint(**changes)
                result = self.reconcile("incomplete", "closures_unresolved")
                self.assertEqual(self.rows(result), [("unresolved", [reason]), JOURNAL_GAP])
        with self.subTest("receipt not saved yet"):
            shutil.rmtree(self.registry / "hints")
            self.save_hint(mode="managed")
            self.project.record(self.project.receipts()[:-2], stage="finalization")
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("unresolved", ["receipt_missing"]), JOURNAL_GAP])
        self.assertEqual(self.document()["events"], [])

    def test_hint_that_contradicts_its_response_is_reported_beside_it(self) -> None:
        data = self.project.response.read_bytes()
        self.save_named("responses", data)
        for name, changes in {"checkout": {"checkout": str(self.other.root)},
                              "task": {"task_path": ".ai/tasks/todo/008-other"},
                              "specification": {"spec_path": OTHER["SPEC"]}}.items():
            with self.subTest(name):
                shutil.rmtree(self.registry / "hints", ignore_errors=True)
                self.save_hint(response_digest=digest(data), **changes)
                result = self.reconcile("incomplete", "closures_unresolved")
                self.assertCountEqual(self.rows(result), [("verified", []), ("unresolved", ["identity_mismatch"])])

    def test_damaged_hints_and_responses_are_reported_and_stop_nothing(self) -> None:
        self.policy["closures"] = [self.project.candidate()]
        valid = json.loads((self.registry / self.save_hint()).read_bytes())
        shutil.rmtree(self.registry / "hints")
        for name, data in {
                "no JSON": b"{", "empty": b"", "list": b"[]", "nested": b"[" * 5000 + b"]" * 5000,
                "other version": as_bytes({**valid, "schema_version": 2}),
                "unknown field": as_bytes({**valid, "note": 1}), "missing field": as_bytes({"schema_version": 1}),
                "other mode": as_bytes({**valid, "mode": "automatic"}),
                "relative checkout": as_bytes({**valid, "checkout": "work"}),
                "path outside": as_bytes({**valid, "task_path": "../task"}),
                "no digest": as_bytes({**valid, "response_digest": "latest"})}.items():
            with self.subTest(name):
                reference = self.save_named("hints", data)
                result = self.reconcile("incomplete", "closures_unresolved")
                self.assertEqual(self.rows(result), [("verified", []), ("unresolved", ["hint_invalid"])])
                self.assertEqual(self.sources(result["closures"][1]), [("hint", reference)])
                self.assertEqual(result["coverage"]["hints"], {"value": {"found": 1}, "reason": None})
                (self.registry / reference).unlink()
        for folder, reason in (("hints", "hint_invalid"), ("responses", "response_invalid")):
            good = as_bytes(valid) if folder == "hints" else self.project.response.read_bytes()
            for name, damage in {
                    "changed bytes": lambda path: path.write_bytes(path.read_bytes() + b" "),
                    "public": lambda path: path.chmod(0o644),
                    "link": lambda path: path.symlink_to(path.rename(self.private / "moved"))}.items():
                with self.subTest(folder, damage=name):
                    path = self.registry / self.save_named(folder, good)
                    damage(path)
                    result = self.reconcile("incomplete", "closures_unresolved")
                    self.assertEqual(self.rows(result), [("verified", []), ("unresolved", [reason])])
                    path.unlink()

    def test_folder_that_cannot_be_listed_is_a_gap_in_the_coverage(self) -> None:
        self.policy["closures"] = [self.project.candidate()]
        for folder in ("hints", "responses"):
            with self.subTest(folder):
                (self.registry / folder).mkdir(mode=0o755)
                result = self.reconcile("incomplete", f"{folder}_unavailable")
                self.assertEqual(result["coverage"][folder], {"value": None, "reason": f"{folder}_unavailable"})
                self.assertEqual(self.rows(result), [("verified", [])])
                (self.registry / folder).rmdir()

    def test_saved_dry_run_is_no_finish(self) -> None:
        self.save_named("responses", closures.encoded(self.project.answer(status="ready")))
        result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(self.rows(result), [("unresolved", ["dry_run_response"])])
        self.assertEqual(self.document()["events"], [])


class CommandTests(ObserverCase):
    def test_lease_result_and_effect_pass_through_the_commands(self) -> None:
        self.reconcile()
        answer = self.operate("claim", status="leased", event=event_key(), version=1)
        self.assertEqual((answer["event_id"], answer["version"], answer["token"], answer["expires_at"]),
                         (event_key(), 1, "token-1", at(LEASE)))
        held = {"event": event_key(), "version": 1, "token": "token-1"}
        self.operate("start-effect", status="saved", **held, effect="effect-1")
        self.operate("start-effect", 1, "effects_outstanding", **held, effect="effect-1")
        settled = {"event": event_key(), "effect": "effect-1", "evidence_digest": digest(b"settled")}
        self.operate("settle-effect", status="settled", **settled)
        with self.subTest("a settled effect is not permitted again"):
            self.operate("start-effect", 1, "unchanged", **held, effect="effect-1")
        saved = self.operate("save-result", status="saved", **held, result=self.result_file())
        self.assertEqual(saved["result_digest"], digest(RESULT))
        self.assertEqual((self.registry / "results" / digest(RESULT)).read_bytes(), RESULT)
        self.operate("acknowledge", status="acknowledged", **held, result_digest=digest(RESULT))
        self.assertEqual(self.event()["versions"][0]["state"], "done")

    def test_each_refusal_has_its_exit_code_and_changes_nothing(self) -> None:
        self.reconcile()
        token = self.claim()
        held = {"event": event_key(), "version": 1, "token": token}
        self.operate("save-result", **held, result=self.result_file())
        other = self.write(self.private / "other", b"other")
        unknown = digest(b"unknown")
        cases: list[tuple[str, int, str, Json]] = [
            ("claim", 1, "not_pending", {"event": event_key(), "version": 1}),
            ("claim", 1, "not_pending", {"event": unknown, "version": 1}),
            ("save-result", 1, "digest_mismatch", {**held, "result": other}),
            ("save-result", 1, "stale_token", {**held, "token": "token-9", "result": other}),
            ("acknowledge", 1, "digest_mismatch", {**held, "result_digest": unknown}),
            ("acknowledge", 1, "stale_token", {**held, "version": 2, "result_digest": unknown}),
            ("start-effect", 1, "stale_token", {**held, "token": "token-9", "effect": "effect-1"}),
            ("settle-effect", 1, "not_pending", {"event": event_key(), "effect": "effect-9",
                                                 "evidence_digest": unknown}),
            ("confirm-clock", 0, "unchanged", {"revision": 9}),
            ("claim", 2, "invalid", {"event": "event", "version": 1}),
            ("claim", 2, "invalid", {"event": event_key(), "version": 0}),
            ("claim", 2, "invalid", {"event": event_key(), "version": "one"}),
            ("claim", 2, "invalid", {"event": event_key()}),
            ("save-result", 2, "invalid", {**held, "result": self.private / "absent"}),
            ("acknowledge", 2, "invalid", {**held, "result_digest": "digest"}),
            ("status", 2, "invalid", {"note": 1}), ("replay", 2, "invalid", {})]
        for command, code, status, options in cases:
            with self.subTest(command, status=status, options=list(options)), self.assert_no_write():
                self.operate(command, code, status, **options)
        with open(self.registry / "lock", "r+b") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            for command, options in (("claim", {"event": event_key(), "version": 1}),
                                     ("save-result", {**held, "result": self.result_file()}),
                                     ("acknowledge", {**held, "result_digest": digest(RESULT)}),
                                     ("start-effect", {**held, "effect": "effect-1"}),
                                     ("settle-effect", {"event": event_key(), "effect": "effect-1",
                                                        "evidence_digest": unknown}),
                                     ("confirm-clock", {"revision": 1})):
                with self.subTest(command, status="busy"), self.assert_no_write():
                    self.operate(command, 3, "busy", **options)
            self.status()

    def test_no_output_except_the_claim_shows_a_token(self) -> None:
        self.write_roster([self.assignment()], [self.signal(1)])
        self.reconcile("incomplete", "signal_gaps")
        token = self.claim()
        outputs = [self.reconcile("incomplete", "signal_gaps"), self.status(1),
                   self.operate("claim", 1, event=event_key(), version=1),
                   self.operate("save-result", event=event_key(), version=1, token=token, result=self.result_file()),
                   self.reconcile("incomplete", "signal_gaps", clock=Clock(LEASE)), self.status(1)]
        for output in outputs:
            self.assertNotIn(token, json.dumps(output))
        [version] = outputs[1]["registry"]["events"][0]["versions"]
        self.assertEqual(version["lease"], {"claimed_at": at(0), "expires_at": at(LEASE)})

    def test_status_of_a_new_registry_is_empty_and_creates_nothing(self) -> None:
        shown = self.status()
        self.assertEqual((shown["status"], shown["registry"]["events"], shown["registry"]["revision"]),
                         ("complete", [], 0))
        self.assertEqual(list(self.registry.iterdir()), [])

    def test_check_verifies_one_candidate_without_a_policy(self) -> None:
        good, bad = self.project.candidate(), self.project.candidate(response=None)
        for name, candidate, code, status in (("verified", good, 0, "verified"), ("unresolved", bad, 1, "unresolved"),
                                              ("malformed", {"task_id": TASK}, 2, "invalid")):
            with self.subTest(name):
                path = self.write(self.private / "candidate.json", as_bytes(candidate))
                answer = self.run_command("check", code, candidate=path)
                self.assertEqual(answer["status"], status)
        self.assertEqual(answer.keys(), {"status", "reasons"})
        self.assertEqual(self.run_command("check", 2, candidate=self.private / "absent")["reasons"],
                         ["candidate_unavailable"])
        self.assertEqual(list(self.registry.iterdir()), [])

    def test_too_deeply_nested_input_is_invalid(self) -> None:
        path = self.write(self.private / "nested.json", b"[" * 100_000 + b"]" * 100_000)
        for command, option, reason in (("check", "candidate", "candidate_invalid"),
                                        ("reconcile", "policy", "policy_invalid")):
            with self.subTest(command):
                answer = self.run_command(command, 2, **{option: path})
                self.assertEqual((answer["status"], answer["reasons"]), ("invalid", [reason]))

    def test_script_prints_one_answer_and_returns_the_exit_code(self) -> None:
        self.write_policy()
        for options, code, status in ((["--policy", str(self.private / "policy.json")], 0, "complete"),
                                      (["--policy", str(self.private / "absent.json")], 1, "refused"),
                                      ([], 2, "invalid")):
            with self.subTest(status):
                child = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / f"{MODULE}.py"), "reconcile", *options],
                                       capture_output=True, text=True, timeout=PROCESS_LIMIT)
                self.assertEqual((child.returncode, child.stderr), (code, ""))
                self.assertEqual(json.loads(child.stdout)["status"], status)

    def test_delivery_and_finalization_do_not_know_the_observer(self) -> None:
        names = [*SCRIPTS.glob("delivery*.py"), *SCRIPTS.glob("finalization*.py"), SCRIPTS / "phase-finalize.py"]
        self.assertGreater(len(names), 10)
        for path in names:
            with self.subTest(path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"retro_(events|observer|closure|hint)")
        for name in ("retro_events", "retro_closure"):
            with self.subTest(name):
                self.assertNotIn(MODULE, (SCRIPTS / f"{name}.py").read_text(encoding="utf-8"))


class RetainedEvidenceTests(ObserverCase):
    """Records of the real delivery controller, and the cost report of the same project."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        handoffs = load_module("check-delivery-handoffs")
        work = handoffs.ExternalIntegrationTests()
        cls.addClassCleanup(work.doCleanups)
        work.setUp()
        commit = closures.commit_closure

        def commit_closure(*arguments: Any) -> Any:
            cls.unpublished = work.record_path().read_bytes()
            return commit(*arguments)

        with mock.patch.object(closures, "commit_closure", commit_closure):
            cls.delivery = closures.drive_merges(work, retargeted=False)
        cls.root = work.root

    def setUp(self) -> None:
        super().setUp()
        self.record, self.journal, state = map(Path, self.delivery["paths"])
        self.real = {**self.project.candidate(), "mode": "managed", "response": None, "delivery_record": str(self.record),
                     "journal": str(self.journal), "state": str(state), "task_id": "real-task"}
        self.evidence.append(self.root)
        self.policy["checkouts"].append(str(self.root))
        self.policy["tasks"].append({"task_id": "real-task", "aliases": [".ai/tasks/todo/task-change"],
                                     "result_ids": []})
        self.addCleanup(self.record.write_bytes, self.record.read_bytes())

    def stored_proofs(self) -> list[bytes]:
        return [(self.registry / "proofs" / version["proof_digest"]).read_bytes()
                for event in self.document()["events"] for version in event["versions"]]

    def test_every_proof_of_the_verifier_is_registered_unchanged(self) -> None:
        archive = self.project.archive()
        delivered = self.other.managed(self.other_record(), task_id=OTHER_TASK)
        candidates = [self.project.relocated(archive), delivered, self.real]
        self.policy["closures"] = candidates
        self.write_roster([self.assignment(closed=True, attempts={"a-1": []})], [])
        result = self.reconcile()
        self.assertEqual([(row["mode"], row["delivery"]["status"], row["event"]["status"])
                          for row in result["closures"]],
                         [("standalone", "not_managed", "created"), ("managed", "complete", "created"),
                          ("managed", "complete", "created")])
        proofs = [closures.closure.verify_candidate(candidate, closures.read_bytes)["proof"]
                  for candidate in candidates]
        self.assertCountEqual(self.stored_proofs(), [registries.canonical(proof) for proof in proofs])

    def other_record(self) -> Path:
        with mock.patch.multiple(closures, **OTHER):
            receipts = self.other.receipts()
            return self.other.record(receipts, spec=OTHER["SPEC"], terminal_report=self.other.terminal(receipts))

    def test_real_delivery_is_followed_from_its_receipt_to_its_publication(self) -> None:
        self.policy.update(closures=[], hints=True)
        self.project.journal.unlink()
        self.save_hint(mode="managed", checkout=str(self.root), spec_path=".ai/specs/change.md", task_path=None)
        published = self.record.read_bytes()
        self.record.write_bytes(self.unpublished)
        [row] = self.reconcile("incomplete", "closures_provisional")["closures"]
        self.assertEqual((row["task_id"], row["event"]["version"]), ("real-task", 1))
        self.record.write_bytes(published)
        [row] = self.reconcile()["closures"]
        self.assertEqual((row["event"]["version"], row["delivery"]["status"]), (2, "complete"))
        self.assertEqual(row["event"]["event_id"], event_key(task="real-task"))

    def test_parent_hint_is_enough_from_the_receipt_to_the_publication(self) -> None:
        self.assertTrue(HINT_SCRIPT.is_file(), "scripts/retro_hint.py does not exist")
        self.policy.update(closures=[], hints=True)
        self.project.journal.unlink()
        policy = self.write_policy()
        published = self.record.read_bytes()
        self.record.write_bytes(self.unpublished)
        command = HintCommandCase.script("managed", "--checkout", str(self.root), "--spec", ".ai/specs/change.md")
        evidence = files(self.root)
        for _ in range(5):
            child = subprocess.run(command, env={**os.environ, VARIABLE: str(policy)}, capture_output=True,
                                   timeout=PROCESS_LIMIT)
            self.assertEqual((child.returncode, child.stdout, child.stderr), (0, b"", b""))
            if (self.registry / "hints").is_dir() and any((self.registry / "hints").glob("*.json")):
                break
        self.assertEqual(files(self.root), evidence)
        [row] = self.reconcile("incomplete", "closures_provisional")["closures"]
        self.assertEqual((row["mode"], row["event"]["version"], row["delivery"]["status"]),
                         ("managed", 1, "provisional"))
        self.record.write_bytes(published)
        [again] = self.reconcile()["closures"]
        self.assertEqual((again["event"]["event_id"], again["event"]["version"], again["delivery"]["status"]),
                         (row["event"]["event_id"], 2, "complete"))

    def test_cost_report_stays_available_and_its_records_do_not_change(self) -> None:
        self.policy["tasks"].pop()
        costs = load_module("check-delivery-cost")
        report = costs.CommandCase()
        self.addCleanup(report.doCleanups)
        report.setUp()
        before = report.check()
        self.assertEqual(before.code, 0)
        records = files(report.private, report.corpus, report.shared)
        expenses = json.loads(report.request.expenses.read_bytes())["shared_expenses"]
        self.write_roster([self.assignment()], [self.signal(1, "blocked", expense_ids=[
            item["expense_id"] for item in expenses])])
        self.assertEqual(len(self.reconcile(clock=Clock(61))["links"]), 1)
        self.policy["enabled"] = False
        self.reconcile("refused", "policy_disabled")
        self.assertTrue((self.registry / "registry.json").exists())
        self.assertEqual(report.check(), before)
        self.assertEqual(files(report.private, report.corpus, report.shared), records)


class SourceTests(ObserverCase):
    """Each pointer to a finish gets the answer that it would get alone."""

    STALE_STATE = "/nowhere/state.md"
    REFUSED = ("policy with a stale place", "policy with a long text", "response of a dry run",
               "hint against its response", "hint to a dry run", "managed policy with a stale place",
               "managed hint of another task")

    def setUp(self) -> None:
        super().setUp()
        self.record = self.project.delivered()
        self.finish = self.project.response.read_bytes()
        self.dry_run = closures.encoded(self.project.answer(status="ready"))
        self.policy["hints"] = True
        self.alone: dict[tuple[str, int], Json] = {}

    def place(self, name: str, variant: int = 0) -> str | None:
        """Add one source and return its file name, or None for an entry of the policy.

        A variant has the same content under another name, because spaces change its digest.
        """
        padding = b" " * variant
        if name in ("saved response", "response of a dry run"):
            return self.save_named("responses", (self.finish if name == "saved response" else self.dry_run) + padding)
        hints: dict[str, tuple[bytes | None, Json]] = {
            "hint to a response": (self.finish, {}), "hint to a dry run": (self.dry_run, {}),
            "hint against its response": (self.finish, {"task_path": ".ai/tasks/todo/008-other"}),
            "managed hint": (None, {"mode": "managed"}),
            "managed hint of another task": (None, {"mode": "managed", "task_path": ".ai/tasks/todo/008-other"})}
        if name in hints:
            data, changes = hints[name]
            if data is not None:
                self.save_named("responses", data)
                changes = {**changes, "response_digest": digest(data)}
            before = files(self.registry)
            path = self.registry / self.save_hint(**changes)
            data = path.read_bytes()
            if str(path) not in before:
                path.unlink()
            return self.save_named("hints", data + padding)
        response = str(self.registry / self.save_named("responses", self.finish))
        self.policy["closures"].append({
            "policy": lambda: self.project.candidate(response=response),
            "policy with a stale place": lambda: self.project.candidate(response=response, state=self.STALE_STATE),
            "policy with a long text": lambda: self.project.candidate(
                response=response, corrections=[self.project.correction(authority="a" * 4097)]),
            "managed policy": lambda: self.project.managed(self.record),
            "managed policy with a stale place": lambda: self.project.managed(self.record, state=self.STALE_STATE),
        }[name]())
        return None

    def clear(self) -> None:
        shutil.rmtree(self.registry)
        self.registry.mkdir(mode=0o700)
        self.policy["closures"] = []

    def answers(self) -> dict[str, tuple[str, tuple[str, ...]]]:
        """Run a pass, check its rows and return what it says about each source."""
        self.write_policy()
        _, result = self.answer("reconcile")
        self.assertIn("closures", result, result)
        found, accepted = {}, []
        for row in result["closures"]:
            references = [source["reference"] for source in row["sources"]]
            for reference in references:
                self.assertNotIn(reference, found, "a source has two rows")
                name = reference
                if reference.startswith("closures/"):
                    name = json.dumps(self.policy["closures"][int(reference.partition("/")[2])], sort_keys=True)
                found[name] = (row["status"], tuple(row["reasons"]))
            if row["status"] == "unresolved":
                self.assertEqual(len(references), 1, "a refused source is joined")
            elif row["sources"][0]["kind"] != "policy":
                accepted.append(row["mode"])
        self.assertEqual(len(set(accepted)), len(accepted), "one finish has several rows")
        is_open = any(status == "unresolved" for status, _ in found.values())
        self.assertEqual(result["reasons"], ["closures_unresolved"] if is_open else [])
        events = [] if not found or not any(status == "verified" for status, _ in found.values()) else [event_key()]
        self.assertEqual([event["event_id"] for event in self.document()["events"]], events)
        return found

    def test_each_source_keeps_its_answer_beside_every_other_one_in_both_orders(self) -> None:
        names = ("policy", "saved response", "hint to a response", "managed policy", "managed hint", *self.REFUSED)
        for name in names:
            with self.subTest(alone=name):
                statuses = {status for status, _ in self.answer_alone(name, 0).values()}
                self.assertEqual("unresolved" in statuses, name in self.REFUSED)
        for first, second in itertools.combinations_with_replacement(names, 2):
            for is_reversed in (False, True):
                with self.subTest(first=first, second=second, reversed=is_reversed):
                    self.check_pair(*((second, first) if is_reversed else (first, second)))

    def answer_alone(self, name: str, variant: int) -> Json:
        if (name, variant) not in self.alone:
            self.clear()
            self.place(name, variant)
            self.alone[name, variant] = self.answers()
        return self.alone[name, variant]

    def check_pair(self, first: str, second: str) -> None:
        """Compare a pair with its members. The file of the first one sorts before the other one."""
        for variants in itertools.product(range(VARIANTS), repeat=2):
            self.clear()
            names = [self.place(name, variant) for name, variant in zip((first, second), variants)]
            if None in names or names[0] < names[1] or names[0].split("/")[0] != names[1].split("/")[0]:
                break
        else:
            self.fail("no variant gives this order")
        found = self.answers()
        with self.assert_no_write():
            self.assertEqual(self.answers(), found)
        self.assertEqual(found, {**self.answer_alone(first, variants[0]), **self.answer_alone(second, variants[1])})

    def test_dry_run_stays_unresolved_after_its_finish_is_registered(self) -> None:
        self.reconcile()
        self.place("response of a dry run")
        for _ in range(2):
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("verified", []), ("unresolved", ["dry_run_response"])])

    def test_hint_for_the_record_of_another_checkout_finds_none(self) -> None:
        self.policy["closures"] = []
        self.save_hint(mode="managed", checkout=str(self.project.second))
        self.assertEqual(self.rows(self.reconcile("incomplete", "closures_unresolved")),
                         [("unresolved", ["receipt_missing"]), JOURNAL_GAP])

    def test_unreadable_delivery_record_is_named_as_unavailable(self) -> None:
        self.policy["closures"] = []
        self.save_hint(mode="managed")
        self.project.write(self.record, b"{")
        self.assertEqual(self.rows(self.reconcile("incomplete", "closures_unresolved")),
                         [("unresolved", ["evidence_unavailable"]), JOURNAL_GAP])

    def test_entry_with_another_name_is_reported(self) -> None:
        for folder, reason in (("hints", "hint_invalid"), ("responses", "response_invalid")):
            for name in ("a" * 64, "notes.txt", "b" * 64 + ".json.bak", ".hidden"):
                with self.subTest(folder, name=name):
                    path = self.write(self.registry / folder / name, b"x")
                    result = self.reconcile("incomplete", "closures_unresolved")
                    self.assertEqual(self.rows(result), [("verified", []), ("unresolved", [reason])])
                    self.assertEqual(result["closures"][1]["sources"][0]["reference"], f"{folder}/{name}")
                    path.unlink()
            with self.subTest(folder, name="rest of an interrupted save"):
                path = self.write(self.registry / folder / f".report-{'c' * 32}.tmp", b"")
                self.reconcile()
                path.unlink()

    def test_only_an_empty_staging_file_is_no_entry(self) -> None:
        staged = f".report-{'c' * 32}.tmp"
        for name, data in ((staged, b"x"), (f"{staged}.old", b""), (".report-1.tmp", b""), ("report.tmp", b"")):
            with self.subTest(name=name, size=len(data)):
                path = self.write(self.registry / "hints" / name, data)
                result = self.reconcile("incomplete", "closures_unresolved")
                self.assertEqual(self.rows(result), [("verified", []), ("unresolved", ["hint_invalid"])])
                path.unlink()

    def test_staging_name_of_another_file_type_is_reported(self) -> None:
        folder = self.registry / "hints"
        folder.mkdir(mode=0o700)
        os.mkfifo(folder / f".report-{'c' * 32}.tmp", 0o600)
        result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(self.rows(result), [("verified", []), ("unresolved", ["hint_invalid"])])

    def test_staging_file_that_vanishes_hides_no_other_entry(self) -> None:
        self.place("managed hint of another task")
        names = os.listdir

        def listed(path: Any) -> list[str]:
            return [*names(path), *([f".report-{'c' * 32}.tmp"] if Path(path).name == "hints" else [])]

        with mock.patch.object(os, "listdir", listed):
            result = self.reconcile("incomplete", "closures_unresolved")
        self.assertEqual(self.rows(result), [("verified", []), ("unresolved", ["identity_mismatch"])])

    def test_hint_to_a_damaged_response_has_the_cause_of_the_response(self) -> None:
        self.policy["closures"] = []
        self.save_named("responses", b"{")
        self.save_hint(response_digest=digest(b"{"))
        self.assertEqual(self.rows(self.reconcile("incomplete", "closures_unresolved")),
                         [("unresolved", ["response_invalid"])] * 2 + [JOURNAL_GAP])


class AgreementTests(ObserverCase):
    """The registry decides whether two proofs agree, whoever pointed to them."""

    CONTENTS = ("provisional", "published", "without changes")

    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.base / "work/copies", ignore_errors=True)
        self.mirror = self.base / "work/copies/mirror"
        self.policy.update(closures=[], hints=True, checkouts=[*self.policy["checkouts"], str(self.mirror)])

    def write_record(self, content: str) -> Path:
        if content == "provisional":
            return self.provisional_record()
        return self.project.delivered("published" if content == "published" else "verified-no-op")

    def place(self, live: str, copied: str, *, in_policy: bool = False, found: bool = False, first: bool = False,
              last: bool = False) -> None:
        """Let a hint find the live record, and keep a copy of another one for the policy or for the hint."""
        record = self.write_record(copied)
        for directory, is_used in ((self.base / "work/copies/retained", in_policy),
                                   (self.mirror / ".git/orchestrail-delivery", found)):
            if is_used:
                self.project.write(directory / record.name, record.read_bytes())
        self.write_record(live)
        entry = self.project.managed(record)
        retained = self.project.managed(self.base / "work/copies/retained" / record.name)
        self.policy["closures"] = [*[entry] * first, *[retained] * in_policy, *[entry] * last]
        self.save_hint(mode="managed", task_path=None)

    def run_pass(self) -> tuple[Json, list[Json]]:
        """Run a pass and return its result with the proofs that the registry received, in their order."""
        self.write_policy()
        register, proofs = observer.Registry.register, []

        def received(registry: Any, proof: Json, now: str) -> Json:
            proofs.append(copy.deepcopy(proof))
            return register(registry, proof, now)

        with mock.patch.object(observer.Registry, "register", received):
            code, result = self.answer("reconcile")
        self.assertEqual(code, 0 if result["status"] == "complete" else 1, result)
        return result, proofs

    def stored(self) -> Json:
        """Describe what is stored without the places of the evidence."""
        document = self.document()
        return {"versions": [[version[name] for name in ("state", "facts", "delivery_status", "finish_revision")]
                             for event in document["events"] for version in event["versions"]],
                "reconciliation": [[item[name] for name in ("version", "reason", "finish_revision")]
                                   for item in document["reconciliation"]]}

    def sources(self, result: Json) -> list[list[str]]:
        return [[source["kind"] for source in row["sources"]] for row in result["closures"]]

    LAYOUTS: dict[str, Json] = {
        "policy and hint": {"in_policy": True}, "one hint for both": {"found": True},
        "policy, hint and copy": {"in_policy": True, "found": True},
        "both in the policy": {"in_policy": True, "first": True},
        "both in the policy, exchanged": {"in_policy": True, "last": True}}

    def test_publication_is_registered_beside_an_older_copy(self) -> None:
        for live, copied in (("published", "provisional"), ("provisional", "published")):
            for name, layout in self.LAYOUTS.items():
                with self.subTest(live=live, layout=name):
                    self.setUp()
                    self.place(live, copied, **layout)
                    for _ in range(2):
                        result, _ = self.run_pass()
                        self.assertEqual((result["status"], result["reasons"]), ("complete", []))
                        self.assertEqual(self.event()["versions"][-1]["delivery_status"], "complete")
                    self.assertEqual(self.status()["reasons"], [])

    def test_publication_becomes_the_next_version_of_the_registered_copy(self) -> None:
        self.place("provisional", "provisional", in_policy=True)
        self.run_pass()
        self.write_record("published")
        result, _ = self.run_pass()
        self.assertEqual((result["status"], [version["delivery_status"] for version in self.event()["versions"]]),
                         ("complete", ["provisional", "complete"]))
        self.assertEqual(self.sources(result), [["policy"], ["hint"]])

    def test_policy_entry_beside_a_richer_source_names_the_same_finished_version(self) -> None:
        self.place("published", "provisional", in_policy=True)
        result, _ = self.run_pass()
        old, new = result["closures"]
        self.assertEqual([row["sources"][0]["kind"] for row in (old, new)], ["policy", "hint"])
        self.assertEqual((new["event"]["status"], old["event"]), ("created", {**new["event"], "status": "unchanged"}))
        for name in ("status", "reasons", "delivery", "closure_id", "finish_revision"):
            self.assertEqual(old[name], new[name], name)
        self.assertEqual((old["status"], old["delivery"]["status"], result["reasons"]), ("verified", "complete", []))
        self.assertEqual((len(self.document()["events"]), len(self.event()["versions"])), (1, 1))

    def test_contradicting_records_are_open_for_every_kind_of_source(self) -> None:
        for live, copied in (("published", "without changes"), ("without changes", "published")):
            for name, layout in self.LAYOUTS.items():
                with self.subTest(live=live, layout=name):
                    self.setUp()
                    self.place(live, copied, **layout)
                    for _ in range(2):
                        result, _ = self.run_pass()
                        self.assertEqual(result["reasons"], ["closures_unresolved", "reconciliation_required"])
                        self.assertEqual({tuple(row["reasons"]) for row in result["closures"]},
                                         {(), ("facts_incomparable",)})
                        self.assertEqual(len(result["reconciliation"]), 1)

    def test_source_that_agrees_with_the_registry_never_joins_a_contradicting_one(self) -> None:
        for stored, other in (("published", "without changes"), ("without changes", "published")):
            with self.subTest(stored):
                self.setUp()
                self.place(stored, stored)
                self.run_pass()
                self.place(stored, other, in_policy=True)
                result, _ = self.run_pass()
                self.assertEqual(self.rows(result), [("unresolved", ["facts_incomparable"]), ("verified", [])])
                self.assertEqual(self.sources(result), [["policy"], ["hint"]])

    def test_equal_facts_give_one_row_with_every_source(self) -> None:
        finish = self.project.response.read_bytes()
        for content in self.CONTENTS:
            with self.subTest(content):
                self.setUp()
                self.place(content, content, in_policy=True, found=True)
                self.save_named("responses", finish)
                for _ in range(2):
                    result, _ = self.run_pass()
                    self.assertEqual([sorted(kinds) for kinds in self.sources(result)],
                                     [["hint", "hint", "policy", "response"]])
                self.assertEqual(len(self.event()["versions"]), 1)

    def test_every_proof_reaches_the_registry_and_decides_what_is_stored(self) -> None:
        for live, copied in itertools.product(self.CONTENTS, repeat=2):
            for name, layout in self.LAYOUTS.items():
                with self.subTest(live=live, copied=copied, layout=name):
                    self.setUp()
                    self.place(live, copied, **layout)
                    self.save_named("responses", self.project.response.read_bytes())
                    result, proofs = self.run_pass()
                    self.assertEqual(len(proofs), sum(map(len, self.sources(result))))
                    directory = self.private / "replayed"
                    directory.mkdir(mode=0o700)
                    replayed = observer.Registry(directory)
                    for proof in proofs:
                        replayed.register(proof, at(0))
                    for part in ("events", "reconciliation"):
                        self.assertEqual(self.document()[part], replayed.snapshot()["registry"][part])
                    before = files(self.registry)
                    repeated, _ = self.run_pass()
                    self.assertEqual(files(self.registry), before)
                    self.assertEqual((repeated["reasons"], self.rows(repeated), self.sources(repeated)),
                                     (result["reasons"], self.rows(result), self.sources(result)))

    def test_what_is_stored_does_not_depend_on_the_kind_of_a_source(self) -> None:
        for contents in itertools.combinations(self.CONTENTS, 2):
            found = {}
            for (live, copied), (name, layout) in itertools.product((contents, contents[::-1]), self.LAYOUTS.items()):
                self.setUp()
                self.place(live, copied, **layout)
                result, _ = self.run_pass()
                found[live, name] = self.stored(), result["reasons"]
            expected = next(iter(found.values()))
            for case, answer in found.items():
                with self.subTest(contents=contents, live=case[0], layout=case[1]):
                    self.assertEqual(answer, expected)


class LimitTests(ObserverCase):
    """What the registry refuses about one candidate is the answer for that candidate only."""

    def check_refused(self, candidate: Json, reason: str, *others: tuple[str, list[str]]) -> None:
        for order in (1, -1):
            shutil.rmtree(self.registry)
            self.registry.mkdir(mode=0o700)
            self.policy["closures"] = [candidate, self.candidate_of_other()][::order]
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [*[("unresolved", [reason]), ("verified", [])][::order], *others])
            self.assertEqual([event["task_id"] for event in self.document()["events"]], [OTHER_TASK])

    def test_every_field_of_a_proof_has_the_limit_of_the_registry(self) -> None:
        correct = self.project.correction
        after = closures.AFTER_FINISH.rstrip("Z").partition(".")[0]
        cases: dict[str, tuple[Callable[[int], Json], int]] = {
            "correction": (lambda size: {"corrections": [correct(correction_id="c" * size)]}, 4096),
            "authority": (lambda size: {"corrections": [correct(authority="a" * size)]}, 4096),
            "time": (lambda size: {"corrections": [correct(
                recorded_at=f"{after}.{'1' * (size - len(after) - 2)}Z")]}, 256),
            "parent run": (lambda size: {"parent_run": {"status": None, "reason": "r" * size}}, 4096)}
        for name, (changes, limit) in cases.items():
            with self.subTest(name, size="limit"):
                self.policy["closures"] = [self.project.candidate(**changes(limit))]
                self.assertEqual(self.rows(self.reconcile()), [("verified", [])])
            with self.subTest(name, size="beyond"):
                self.check_refused(self.project.candidate(**changes(limit + 1)), "proof_beyond_limits")

    def test_long_specification_path_ends_at_the_verifier(self) -> None:
        path = f".ai/specs/completed/{'s' * 4100}.md"
        spec = f"{self.project.root}/{path}"
        state = closures.edit_current_state(closures.ORIGINAL_STATE, spec=path, phase="complete")
        for root in (self.project.root, self.project.second):
            self.project.write(root / closures.ARCHIVED_TASK / "state.md", state)
        self.project.write_journal(spec_current=spec, spec_original=spec.replace("completed/", ""))
        self.check_refused(self.project.candidate(), "evidence_unavailable", ("unresolved", ["evidence_unavailable"]))

    def test_size_of_a_proof_and_of_the_registry_is_the_answer_of_its_candidate(self) -> None:
        self.policy["closures"] = [self.candidate_of_other()]
        journal = self.project.journal.rename(self.private / "journal")
        self.reconcile()
        journal.rename(self.project.journal)
        [proof] = (self.registry / "proofs").iterdir()
        sizes = {"FILE_LIMIT": (proof.stat().st_size, "proof_beyond_limits"),
                 "REGISTRY_LIMIT": ((self.registry / "registry.json").stat().st_size, "registry_full")}
        many = [self.project.correction(correction_id=f"correction-{number}") for number in range(20)]
        for name, (size, reason) in sizes.items():
            with self.subTest(name), mock.patch.object(sys.modules["retro_events"], name, size + 100):
                self.check_refused(self.project.candidate(corrections=many), reason)

    def test_duration_that_no_time_can_hold_is_no_policy(self) -> None:
        original = copy.deepcopy(self.policy)
        for field, value in itertools.product(("lease_seconds", "deadline_seconds"), (10**12, 10**30)):
            with self.subTest(field, value=value):
                self.policy = {**original, field: value}
                self.reconcile("invalid", "policy_invalid")
                self.operate("claim", 2, "invalid", event=event_key(), version=1)
        self.assertEqual(list(self.registry.iterdir()), [])


class OpenItemTests(ObserverCase):
    """A pass and the status name the same stored items, whatever the policy still lists."""

    def leased_effect(self) -> None:
        self.reconcile_any()
        token = self.claim()
        self.operate("start-effect", status="saved", event=event_key(), version=1, token=token, effect="effect-1")

    def reconcile_any(self, seconds: float | None = None) -> Json:
        self.write_policy()
        code, result = self.answer("reconcile", clock=None if seconds is None else Clock(seconds))
        self.assertIn(code, (0, 1), result)
        return result

    def provisional(self) -> None:
        self.policy["closures"] = [self.project.managed(self.provisional_record())]
        self.reconcile_any()

    def provisional_hint(self) -> None:
        self.provisional_record()
        self.policy.update(closures=[], hints=True)
        reference = self.save_hint(mode="managed", task_path=None)
        self.reconcile_any()
        (self.registry / reference).unlink()

    def expired_effect(self) -> None:
        self.leased_effect()
        self.clock = Clock(LEASE)

    def superseded_effect(self) -> None:
        self.policy["closures"] = [self.project.managed(self.provisional_record())]
        self.leased_effect()
        self.project.delivered()
        self.reconcile_any()

    def interruption(self) -> None:
        self.write_roster([self.assignment(attempts={})])
        self.policy["closures"] = []
        self.clock = Clock(61)
        self.reconcile_any()

    def interruption_without_an_item(self) -> None:
        self.interruption()
        self.write_roster([])

    def contradiction(self) -> None:
        self.reconcile_any()
        self.project.write_journal(command_attempts=[closures.attempt(number) for number in (1, 3)])
        self.reconcile_any()

    def uncertain_clock(self) -> None:
        self.reconcile_any(1000)
        self.policy["closures"].append(self.candidate_of_other())
        self.clock = Clock(500)
        self.reconcile_any()

    def missing_result(self) -> None:
        self.write_roster([self.assignment(closed=True)], [self.signal(1, "failed")])
        self.reconcile_any()
        self.write_roster([])
        self.policy["tasks"][0]["result_ids"] = []

    KINDS = {
        "provisional finish": (provisional, "closures_provisional"),
        "provisional finish of a lost hint": (provisional_hint, "closures_provisional"),
        "effect of a live lease": (leased_effect, "effects_outstanding"),
        "effect of an expired lease": (expired_effect, "effects_outstanding"),
        "effect of a replaced version": (superseded_effect, "effects_outstanding"),
        "interruption": (interruption, "interruptions_open"),
        "interruption without an item": (interruption_without_an_item, "interruptions_open"),
        "contradiction": (contradiction, "reconciliation_required"),
        "uncertain clock": (uncertain_clock, "clock_uncertain"),
        "result without an item": (missing_result, "roster_incomplete")}

    def test_every_open_item_is_named_by_the_pass_and_by_the_status(self) -> None:
        policies: dict[str, Json] = {
            "same": {}, "no closures": {"closures": []}, "no hints": {"hints": False}, "no roster": {"roster": None},
            "nothing listed": {"closures": [], "hints": False, "roster": None}}
        for kind, (prepare, reason) in self.KINDS.items():
            self.doCleanups()
            self.setUp()
            prepare(self)
            original = copy.deepcopy(self.policy)
            for name, changes in policies.items():
                with self.subTest(kind, policy=name):
                    self.policy = {**original, **changes}
                    result = self.reconcile_any()
                    shown = self.status(1)
                    self.assertIn(reason, result["reasons"])
                    self.assertIn(reason, shown["reasons"])
                    self.assertLessEqual(set(shown["reasons"]), set(result["reasons"]))
                    self.assertEqual((result["status"], shown["status"]), ("incomplete", "incomplete"))

    def test_dropped_roster_is_named_for_a_cursor_and_for_a_finding_alone(self) -> None:
        rosters: dict[str, tuple[list[Json], list[Json], tuple[int, int]]] = {
            "cursor": ([self.assignment(closed=True)], [self.signal(1), self.signal(2, "completed")], (1, 0)),
            "finding": ([self.assignment(attempts={})], [], (0, 1))}
        for name, (roster, signals, stored) in rosters.items():
            with self.subTest(name):
                self.setUp()
                self.clock = Clock(61)
                self.write_roster(roster, signals)
                self.reconcile_any()
                document = self.document()
                self.assertEqual((len(document["cursors"]), len(document["triage"])), stored)
                self.policy["roster"] = None
                self.assertIn("roster_incomplete", self.reconcile_any()["reasons"])
                self.assertIn("roster_incomplete", self.status(1)["reasons"])

    def test_settled_effect_is_open_for_neither(self) -> None:
        self.superseded_effect()
        self.operate("settle-effect", status="settled", event=event_key(), effect="effect-1",
                     evidence_digest=digest(b"settled"))
        self.reconcile()
        self.assertEqual(self.status()["reasons"], [])


class AuthorityTests(ObserverCase):
    """No command changes a file for a policy that was withdrawn or belongs to another project."""

    WITHDRAWN = {"enabled": False, "retention": {"confirmed": False, "reference": None}}

    def writing(self, command: str) -> Json:
        """Prepare a registry in which this command has something to write, and return its options."""
        if command == "reconcile":
            self.write_roster([self.assignment()], [self.signal(1, "failed")])
            self.policy["closures"].append(self.candidate_of_other())
            self.write_policy()
            return {}
        self.reconcile(clock=Clock(100))
        if command == "status":
            return {}
        event = {"event": event_key(), "version": 1}
        if command == "claim":
            return event
        if command == "confirm-clock":
            self.policy["closures"].append(self.candidate_of_other())
            self.reconcile("incomplete", "clock_uncertain")
            return {"revision": self.document()["revision"]}
        self.clock = Clock(100)
        held = {**event, "token": self.claim()}
        if command == "save-result":
            return {**held, "result": self.result_file()}
        if command == "acknowledge":
            self.operate("save-result", status="saved", **held, result=self.result_file())
            return {**held, "result_digest": digest(RESULT)}
        if command == "settle-effect":
            self.operate("start-effect", status="saved", **held, effect="effect-1")
            return {"event": event_key(), "effect": "effect-1", "evidence_digest": digest(b"settled")}
        return {**held, "effect": "effect-1"}

    def test_withdrawn_policy_leaves_the_whole_directory_as_it_is(self) -> None:
        commands = {"reconcile": 5, **dict.fromkeys(WRITERS, 1)}
        for command, calls in commands.items():
            for call in range(2 if command == "reconcile" else 1, calls + 1):
                with self.subTest(command, call=call):
                    self.setUp()
                    options, seen = self.writing(command), []

                    def withdraw() -> None:
                        self.write_policy(**self.WITHDRAWN)
                        seen.append(files(self.private))

                    clock = Clock(self.clock.seconds)
                    clock.actions[call] = withdraw
                    code, result = self.answer(command, clock=clock, **options)
                    self.assertEqual((code, result["status"], result.get("reasons")),
                                     (1, "inconclusive", ["policy_changed"]))
                    self.assertEqual(files(self.private), seen[0])

    def test_policy_is_read_again_between_a_saved_file_and_the_registry(self) -> None:
        for command in ("reconcile", "save-result"):
            with self.subTest(command):
                self.setUp()
                options, path = self.writing(command), self.registry / "registry.json"
                before = path.read_bytes() if path.exists() else None
                reports = sys.modules["retro_delivery_report"]
                install = reports._install_new

                def withdraw(*arguments: Any) -> None:
                    install(*arguments)
                    self.write_policy(**self.WITHDRAWN)

                with mock.patch.object(reports, "_install_new", withdraw):
                    code, result = self.answer(command, **options)
                self.assertEqual((code, result.get("reasons")), (1, ["policy_changed"]))
                self.assertEqual(path.read_bytes() if path.exists() else None, before)

    def test_policy_withdrawn_after_the_last_change_ends_the_pass_as_inconclusive(self) -> None:
        self.write_policy()
        recover = observer.Registry.recover

        def withdrawn_after(registry: Any, now: str) -> Json:
            answer = recover(registry, now)
            (self.private / "policy.json").unlink()
            return answer

        with mock.patch.object(observer.Registry, "recover", withdrawn_after):
            code, result = self.answer("reconcile")
        self.assertEqual((code, result["status"], result["reasons"]), (1, "inconclusive", ["policy_changed"]))

    def test_policy_withdrawn_after_the_lock_is_taken_prevents_the_first_file(self) -> None:
        for command in ("reconcile", "save-result"):
            with self.subTest(command):
                self.setUp()
                options, seen, lock = self.writing(command), [], fcntl.flock

                def withdraw(*arguments: Any) -> None:
                    lock(*arguments)
                    self.write_policy(**self.WITHDRAWN)
                    seen.append(files(self.private))

                with mock.patch.object(fcntl, "flock", withdraw):
                    code, result = self.answer(command, **options)
                self.assertEqual((code, result.get("reasons")), (1, ["policy_changed"]))
                self.assertEqual((len(seen), files(self.private)), (1, seen[0]))

    def test_no_command_uses_the_registry_of_another_project(self) -> None:
        for command in ("reconcile", "status", *WRITERS):
            with self.subTest(command):
                self.setUp()
                options = self.writing(command)
                if command == "reconcile":
                    self.assertIn(self.answer("reconcile")[0], (0, 1))
                self.policy.update(project_id="project-b", closures=[], roster=None)
                self.write_policy()
                before = files(self.private)
                code, result = self.answer(command, **options)
                self.assertEqual((code, result["status"], result.get("reasons")), (2, "invalid", ["registry_unmapped"]))
                self.assertNotIn("token", result)
                self.assertEqual(files(self.private), before)

    def test_one_cause_has_one_exit_code_for_every_command(self) -> None:
        self.reconcile()
        shutil.copytree(self.registry, self.private / "whole")
        held = {"event": event_key(), "version": 1, "token": "token-1"}
        commands: dict[str, Json] = {
            "reconcile": {}, "status": {}, "claim": {"event": event_key(), "version": 1},
            "save-result": {**held, "result": self.result_file()}, "acknowledge": {**held, "result_digest": "0" * 64},
            "start-effect": {**held, "effect": "effect-1"}, "confirm-clock": {"revision": 1},
            "settle-effect": {"event": event_key(), "effect": "effect-1", "evidence_digest": "0" * 64}}
        original = copy.deepcopy(self.policy)
        causes: dict[str, tuple[Json, Callable[[], Any], int]] = {
            "malformed policy": ({"revision": 0}, lambda: None, 2),
            "public registry": ({}, lambda: self.registry.chmod(0o755), 3),
            "damaged registry": ({}, lambda: (self.registry / "registry.json").write_bytes(b"{"), 3)}
        self.assertEqual(commands.keys(), {"reconcile", "status", *WRITERS})
        for (cause, (changes, damage, code)), command in itertools.product(causes.items(), commands):
            with self.subTest(command, cause=cause):
                shutil.rmtree(self.registry)
                shutil.copytree(self.private / "whole", self.registry)
                self.policy = {**original, **changes}
                self.write_policy()
                damage()
                self.assertEqual(self.answer(command, **commands[command])[0], code)


CHILD = """
import io, os, signal, sys
scripts, module, policy, now, stop = sys.argv[1:]
sys.path.insert(0, scripts)
observer = __import__(module)
left, real = int(stop), os.replace

def replace(*places, **options):
    global left
    left -= 1
    if left == 0:
        os.kill(os.getpid(), signal.SIGKILL)
    return real(*places, **options)

if left:
    os.replace = replace
print("ready", flush=True)
sys.stdin.readline()
for _ in range(1000):
    output = io.StringIO()
    code = observer.main(["reconcile", "--policy", policy], output, clock=lambda: now)
    if code != 3:
        break
print(code, flush=True)
"""


class ProcessTests(ObserverCase):
    """Real processes, only for the race for the lock and for a killed pass."""

    def spawn(self, stop: int = 0) -> subprocess.Popen[str]:
        child = subprocess.Popen([sys.executable, "-I", "-B", "-c", CHILD, str(SCRIPTS), MODULE,
                                  str(self.private / "policy.json"), at(61), str(stop)],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.end, child)
        return child

    @staticmethod
    def end(child: subprocess.Popen[str]) -> None:
        if child.poll() is None:
            child.kill()
        child.communicate()

    def prepare(self) -> None:
        self.policy["closures"].append(self.candidate_of_other())
        self.write_roster([self.assignment()], [self.signal(1, "failed"), self.signal(2)])
        self.write_policy()

    def assert_whole(self) -> None:
        document = self.document()
        self.assertEqual([len(document[name]) for name in ("events", "triage", "cursors", "links")], [2, 2, 1, 1])
        self.assertEqual([len(event["versions"]) for event in document["events"]], [1, 1])

    def test_two_passes_at_the_same_time_leave_one_result(self) -> None:
        self.prepare()
        children = [self.spawn(), self.spawn()]
        for child in children:
            assert child.stdout is not None
            self.assertEqual(child.stdout.readline(), "ready\n")
        for child in children:
            assert child.stdin is not None
            child.stdin.write("\n")
            child.stdin.flush()
        self.assertEqual([child.communicate(timeout=PROCESS_LIMIT)[0] for child in children], ["1\n", "1\n"])
        self.assert_whole()

    def test_killed_pass_is_completed_by_the_next_one(self) -> None:
        self.prepare()
        child = self.spawn(stop=3)
        output, _ = child.communicate("\n", timeout=PROCESS_LIMIT)
        self.assertEqual((child.returncode, output), (-SIGKILL, "ready\n"))
        document = self.document()
        self.assertEqual((len(document["events"]), document["triage"], document["cursors"]), (2, [], []))
        self.pass_without_policy("incomplete", "signal_gaps", clock=Clock(61))
        self.assert_whole()


class UnnamedFinishTests(ObserverCase):
    """A complete journal of a listed task is a visible gap until something proves its finish."""

    def setUp(self) -> None:
        super().setUp()
        self.policy.update(closures=[], hints=True)
        self.document_bytes = self.project.journal.read_bytes()

    def gaps(self) -> list[Json]:
        return self.reconcile("incomplete", "closures_unresolved")["closures"]

    def copied(self, checkout: Path) -> Path:
        """Keep a copy of the journal in another checkout, as a merge does."""
        return self.project.write(checkout / self.project.journal.relative_to(self.project.root), self.document_bytes)

    def finish_again(self) -> None:
        """Replace the journal by the one of a later finish of the reopened task, and save no response."""
        self.project.write(self.project.journal, closures.encoded(
            {**self.project.document, "created_at": LATER["CREATED"]}))

    def test_complete_journal_without_a_response_is_a_gap_and_stores_nothing(self) -> None:
        for hints in (True, False):
            self.policy["hints"] = hints
            [row] = self.gaps()
            self.assertEqual(row, {
                "sources": [{"kind": "journal", "reference": str(self.project.journal)}], "task_id": TASK,
                "mode": None, "status": "unresolved", "reasons": ["finish_response_missing"], "closure_id": None,
                "finish_revision": None, "delivery": {"status": None, "reason": "finish_response_missing"},
                "parent_run": {"status": None, "reason": "finish_response_missing"}, "cost_status": "provisional",
                "event": None})
        self.operate("claim", 1, "not_pending", event=event_key(), version=1)
        self.assertEqual(self.document()["events"], [])
        self.assertEqual(self.saved_files(), set())

    def saved_files(self) -> set[str]:
        return {path.name for path in self.registry.iterdir()} - {"lock", "registry.json"}

    def test_one_finish_in_several_checkouts_and_under_several_aliases_is_one_row(self) -> None:
        self.policy["tasks"][0]["aliases"].append(closures.ARCHIVED_TASK)
        places = [self.project.journal, self.copied(self.project.second), self.copied(self.other.root)]
        [row] = self.gaps()
        self.assertCountEqual([source["reference"] for source in row["sources"]], map(str, places))
        with self.subTest("only the archived path is an alias"):
            self.policy["tasks"][0]["aliases"] = [closures.ARCHIVED_TASK]
            self.assertEqual(self.gaps(), [row])
        with self.subTest("the checkout of the finish is gone"):
            shutil.rmtree(self.project.root)
            [row] = self.gaps()
            self.assertEqual((row["task_id"], len(row["sources"])), (TASK, 2))
        with self.subTest("a proof covers every copy"):
            self.project.restore()
            self.copied(self.project.second)
            self.policy["closures"] = [self.project.candidate()]
            self.assertEqual(self.rows(self.reconcile()), [("verified", [])])

    def test_registered_finish_gives_no_row_after_its_source_is_gone(self) -> None:
        def saved() -> None:
            self.save_named("responses", self.project.response.read_bytes())

        def received() -> None:
            self.project.delivered()
            self.save_hint(mode="managed")

        moved = {"task_current": str(self.project.original_task), "spec_current": str(self.project.root / closures.SPEC)}
        for name, leave in {"response": saved, "receipt": received, "entry": lambda: self.policy.update(
                closures=[self.project.candidate()])}.items():
            with self.subTest(name):
                leave()
                self.assertEqual(self.rows(self.reconcile()), [("verified", [])])
                for folder in ("responses", "hints"):
                    shutil.rmtree(self.registry / folder, ignore_errors=True)
                self.policy["closures"] = []
                for changes in ({}, moved, {"command_attempts": [closures.attempt(number) for number in (1, 2, 3)]}):
                    self.project.write_journal(**changes)
                    self.assertEqual(self.reconcile()["closures"], [])
                self.project.write_journal()
                shutil.rmtree(self.registry)
                self.registry.mkdir(mode=0o700)

    def test_later_finish_is_visible_beside_every_trace_of_the_earlier_one(self) -> None:
        self.save_named("responses", self.project.response.read_bytes())
        with self.subTest("earlier response that was never registered"):
            self.finish_again()
            self.assertCountEqual([(row["status"], row["reasons"]) for row in self.gaps()],
                                  [("unresolved", ["journal_changed"]), JOURNAL_GAP])
        with self.subTest("entry for the earlier response"):
            self.policy["closures"] = [self.project.candidate()]
            shutil.rmtree(self.registry / "responses")
            self.assertEqual([(row["status"], row["reasons"]) for row in self.gaps()],
                             [("unresolved", ["journal_changed"]), JOURNAL_GAP])
            self.policy["closures"] = []
        self.project.restore()
        self.save_named("responses", self.project.response.read_bytes())
        self.reconcile()
        events = self.document()["events"]
        self.finish_again()
        with self.subTest("registered response"):
            self.assertEqual([(row["status"], row["reasons"]) for row in self.gaps()], [("verified", []), JOURNAL_GAP])
        shutil.rmtree(self.registry / "responses")
        with self.subTest("registry alone"):
            self.assertEqual([(row["status"], row["reasons"]) for row in self.gaps()], [JOURNAL_GAP])
        with self.subTest("earlier dry run"):
            self.project.write(self.project.journal, self.document_bytes)
            answer = closures.encoded(self.project.answer(status="ready"))
            self.save_named("responses", answer)
            self.save_hint(response_digest=digest(answer))
            self.finish_again()
            self.assertEqual([(row["status"], row["reasons"]) for row in self.gaps()],
                             [("unresolved", ["dry_run_response"])] * 2 + [JOURNAL_GAP])
        self.assertEqual(self.document()["events"], events)

    def kinds(self) -> list[tuple[str, str | None, str]]:
        """Return the kind of the first source, the task and the first reason of every unresolved row."""
        return [(row["sources"][0]["kind"], row["task_id"], row["reasons"][0]) for row in self.gaps()
                if row["status"] == "unresolved"]

    def test_only_the_digest_of_the_journal_puts_the_gap_into_the_row_of_a_refused_source(self) -> None:
        missing = "finish_response_missing"
        names: dict[str, tuple[Callable[[], Any], list[tuple[str, str | None, str]]]] = {
            "dry run": (lambda: self.save_named("responses", closures.encoded(self.project.answer(status="ready"))),
                        [("response", TASK, "dry_run_response")]),
            "proof of another project": (lambda: self.policy["closures"].append(
                self.project.candidate(project_id="project-b")), [("policy", TASK, "project_unmapped")]),
            "entry": (lambda: self.policy["closures"].append(self.project.candidate(response=None)),
                      [("policy", TASK, missing), ("journal", TASK, missing)]),
            "hint": (self.save_hint, [("hint", None, missing), ("journal", TASK, missing)]),
            "managed hint": (lambda: self.save_hint(mode="managed", task_path=None),
                             [("hint", None, "receipt_missing"), ("journal", TASK, missing)])}
        for name, (leave, expected) in names.items():
            with self.subTest(name):
                self.policy["closures"] = []
                for folder in ("responses", "hints"):
                    shutil.rmtree(self.registry / folder, ignore_errors=True)
                leave()
                self.assertEqual(self.kinds(), expected)

    def test_hint_for_one_task_hides_no_finish_of_another_task_of_its_specification(self) -> None:
        root, document = self.project.root, self.project.document
        original = root / ".ai/tasks/todo/009-next"
        journal = closures.journal_path(root, closures.identity(root, original))
        self.project.write(journal, closures.encoded({
            **document, "id": journal.parent.name, "task_original": str(original),
            "task_current": str(root / ".ai/tasks/completed/009-next"),
            "authorization": {**document["authorization"], "task_path": str(original)}}))
        self.policy["tasks"].append({"task_id": "next-task", "aliases": [".ai/tasks/todo/009-next"], "result_ids": []})
        self.save_named("responses", self.project.response.read_bytes())
        self.save_hint()
        self.assertEqual(self.kinds(), [("hint", None, "finish_response_missing"),
                                        ("journal", "next-task", "finish_response_missing")])

    def test_trace_of_a_registered_finish_hides_no_later_one(self) -> None:
        data = self.project.response.read_bytes()
        traces: dict[str, Callable[[], Any]] = {
            "hint": lambda: self.save_hint(response_digest=digest(data)),
            "policy": lambda: self.policy["closures"].append(
                self.project.candidate(response=str(self.registry / f"responses/{digest(data)}.json")))}
        for kind, leave in traces.items():
            with self.subTest(kind):
                self.project.restore()
                self.save_named("responses", data)
                leave()
                self.assertTrue(all(row["status"] == "verified" for row in self.reconcile()["closures"]))
                shutil.rmtree(self.registry / "responses")
                before = [row for row in self.kinds() if row[0] == "journal"]
                self.finish_again()
                after = [row for row in self.kinds() if row[0] == "journal"]
                self.assertEqual((before, after), ([], [("journal", TASK, "finish_response_missing")]))
                shutil.rmtree(self.registry / "hints", ignore_errors=True)

    def test_checkout_that_cannot_be_read_is_one_row(self) -> None:
        self.write_policy()
        for name in (".ai/context", ".ai/context/finalization"):
            with self.subTest(name):
                folder = self.project.root / name
                folder.chmod(0)
                try:
                    code, result = self.answer("reconcile")
                finally:
                    folder.chmod(0o755)
                self.assertEqual((code, result["reasons"]), (1, ["closures_unresolved"]))
                self.assertEqual([(row["sources"], row["reasons"], row["task_id"]) for row in result["closures"]], [
                    ([{"kind": "journal", "reference": str(self.project.root)}], ["evidence_unavailable"], None)])

    def test_source_without_a_digest_does_not_hide_an_unreadable_journal(self) -> None:
        self.project.journal.chmod(0)
        self.save_hint()
        self.assertEqual(self.kinds(), [("hint", None, "finish_response_missing"),
                                        ("journal", TASK, "evidence_unavailable")])

    def test_status_does_not_look_for_a_finish_without_a_proof(self) -> None:
        self.gaps()
        self.assertEqual((self.status(0)["status"], self.status(0)["reasons"]), ("complete", []))

    def test_unfinished_journal_is_silent_and_an_unusable_one_is_named(self) -> None:
        journal, document = self.project.journal, self.project.document
        for name, value in {"incomplete": False, "null": None, "number": 1}.items():
            with self.subTest(name):
                self.project.write(journal, closures.encoded({**document, "complete": value}))
                self.assertEqual(self.reconcile()["closures"], [])
        damages: dict[str, tuple[Callable[[], Any], str]] = {
            "no JSON": (lambda: journal.write_bytes(b"{"), "journal_invalid"),
            "empty": (lambda: journal.write_bytes(b""), "journal_invalid"),
            "nested": (lambda: journal.write_bytes(b"[" * 5000 + b"]" * 5000), "journal_invalid"),
            "too large": (lambda: journal.write_bytes(self.document_bytes + b" " * closures.JOURNAL_LIMIT),
                          "journal_invalid"),
            "other root": (lambda: journal.write_bytes(closures.encoded({**document, "project_root": "/elsewhere"})),
                           "journal_invalid"),
            "unreadable": (lambda: journal.chmod(0), "evidence_unavailable"),
            "link": (lambda: journal.symlink_to(journal.rename(journal.with_name("moved"))), "evidence_unavailable"),
            "pipe": (lambda: (journal.unlink(), os.mkfifo(journal)), "evidence_unavailable"),
            "directory": (lambda: (journal.unlink(), journal.mkdir()), "evidence_unavailable")}
        for name, (damage, reason) in damages.items():
            with self.subTest(name):
                self.project.restore()
                damage()
                [row] = self.gaps()
                self.assertEqual((row["reasons"], row["task_id"], row["sources"], row["event"]), (
                    [reason], TASK, [{"kind": "journal", "reference": str(journal)}], None))

    def test_alias_of_two_tasks_names_no_task(self) -> None:
        self.policy["tasks"][1]["aliases"].append(".ai/tasks/todo/007-sample")
        [row] = self.gaps()
        self.assertEqual((row["reasons"], row["task_id"]), (["task_ambiguous"], None))

    def test_only_the_fixed_places_of_listed_tasks_are_used(self) -> None:
        used = set()

        def recorded(real: Callable[..., Any]) -> Callable[..., Any]:
            def call(path: Any = ".", *arguments: Any, **options: Any) -> Any:
                if str(path).endswith("/journal.json"):
                    used.add(str(path))
                return real(path, *arguments, **options)
            return call

        self.policy["checkouts"] = self.policy["checkouts"][:2]
        self.copied(self.project.second)  # A checkout without the folder of the journals is not searched.
        self.write_policy()
        with mock.patch.multiple(os, **{name: recorded(getattr(os, name)) for name in (
                "open", "stat", "lstat")}):
            code, result = self.answer("reconcile")
        self.assertEqual((code, self.rows(result)), (1, [JOURNAL_GAP]))
        roots = [self.project.root, self.project.second]
        self.assertEqual(used, {
            str(checkout / closures.journal_path(root, closures.identity(root, root / alias)).relative_to(root))
            for checkout in roots for root in roots for alias in (".ai/tasks/todo/007-sample", ".ai/tasks/todo/008-other")})
        for name, changes in {"task": {"tasks": self.policy["tasks"][1:]}, "checkout": {"checkouts": []}}.items():
            with self.subTest(f"{name} outside the policy"):
                kept = copy.deepcopy(self.policy)
                self.policy.update(changes)
                self.assertEqual(self.reconcile()["closures"], [])
                self.policy = kept

    def test_finish_that_ends_during_the_pass_is_no_gap(self) -> None:
        response = self.project.response.read_bytes()
        self.save_named("responses", response)
        (self.registry / "responses" / f"{digest(response)}.json").unlink()
        self.project.write(self.project.journal, closures.encoded({**self.project.document, "complete": False}))
        names = os.listdir

        def listed(path: Any) -> list[str]:
            found = names(path)
            if Path(path).name == "responses":
                self.project.write(self.project.journal, self.document_bytes)
                self.save_named("responses", response)
            return found

        self.write_policy()
        with mock.patch.object(os, "listdir", listed):
            code, result = self.answer("reconcile")
        self.assertEqual((code, result["closures"]), (0, []))
        self.assertEqual(self.rows(self.reconcile()), [("verified", [])])


class ReopenedCase(ObserverCase):
    """A reopened task is finished again at the same place, and the cleanup archives each finish."""

    STAMPS = ("20260606T080000Z", "20260607T080000Z")

    def setUp(self) -> None:
        super().setUp()
        self.policy.update(closures=[], hints=True)

    def finish(self, stamp: str, **changes: Any) -> tuple[bytes, Path]:
        """Finish the task and return its response and the archive that the cleanup keeps for its specification."""
        self.project.write_journal(**changes)
        archive = self.project.archive(stamp)
        kept = archive.parent.parent / digest(closures.SPEC.encode()) / stamp
        kept.parent.mkdir(exist_ok=True)
        return self.project.response.read_bytes(), archive.rename(kept)


class ReopenedFinishTests(ReopenedCase):
    def leave_response(self, answer: bytes) -> None:
        self.save_named("responses", answer)

    def leave_hint(self, answer: bytes) -> None:
        self.save_named("responses", answer)
        self.save_hint(response_digest=digest(answer))

    def leave_receipt(self, answer: bytes) -> None:
        self.project.delivered()
        self.save_hint(mode="managed", task_path=None)

    def test_second_finish_is_the_next_generation_after_both_cleanups(self) -> None:
        for leave, stamps in itertools.product((self.leave_response, self.leave_hint, self.leave_receipt),
                                               (self.STAMPS, self.STAMPS[::-1])):
            with self.subTest(leave.__name__, first_archive=stamps[0]):
                self.setUp()
                first, first_archive = self.finish(stamps[0])
                reopened = self.project.correction(decision="reopened")
                second, second_archive = self.finish(stamps[1], created_at=LATER["CREATED"])
                leave(second)
                shutil.rmtree(self.project.root)
                self.policy["closures"] = [self.project.candidate(
                    response=str(self.write(self.private / "first.json", first)), corrections=[reopened],
                    state=str(self.project.second / closures.ARCHIVED_TASK / "state.md"), archives=[str(first_archive)])]
                aside = second_archive.rename(self.private / "aside")
                [entry, *found] = self.reconcile("incomplete", "closures_unresolved")["closures"]
                self.assertEqual((entry["status"], entry["event"]["generation"]), ("verified", 1))
                self.assertEqual({(row["status"], *row["reasons"]) for row in found}, {("unresolved", "journal_changed")})
                self.assertEqual(len(self.document()["events"]), 1)
                aside.rename(second_archive)
                [entry, row] = self.reconcile()["closures"]
                self.assertEqual((row["status"], row["finish_revision"], row["event"]["event_id"]),
                                 ("verified", json.loads(second)["revision"], event_key(2)))
                self.assertEqual((entry["finish_revision"], entry["event"]["event_id"]),
                                 (json.loads(first)["revision"], event_key()))


class PhysicalCheckoutTests(ObserverCase):
    """The name of a journal comes from the physical path, so another spelling of a checkout would hide it."""

    REASON = "checkout_not_physical"

    def setUp(self) -> None:
        super().setUp()
        self.policy.update(closures=[], hints=True)
        self.link, self.parent = self.private / "link", self.private / "parent"
        self.link.symlink_to(self.project.root)
        self.parent.symlink_to(self.project.root.parent)

    def row(self, checkout: Path) -> tuple[Any, ...]:
        return [{"kind": "journal", "reference": str(checkout)}], None, "unresolved", [self.REASON], None

    def found(self, *checkouts: Path) -> list[tuple[Any, ...]]:
        self.policy["checkouts"] = list(map(str, checkouts))
        result = self.reconcile("incomplete", "closures_unresolved")
        return [(row["sources"], row["task_id"], row["status"], row["reasons"], row["event"] and row["event"]["event_id"])
                for row in result["closures"]]

    def test_pass_names_a_checkout_whose_path_is_not_physical(self) -> None:
        for name, checkout in {"link": self.link, "link in a parent": self.parent / "first",
                               "no journal": self.parent / "second"}.items():
            with self.subTest(name):
                self.assertEqual(self.found(checkout), [self.row(checkout)])
        with self.subTest("physical path beside it"):
            gap = ([{"kind": "journal", "reference": str(self.project.journal)}], TASK, *JOURNAL_GAP, None)
            self.assertCountEqual(self.found(self.project.root, self.link), [gap, self.row(self.link)])
        with self.subTest("registered finish beside it"):
            self.policy["closures"] = [self.project.candidate()]
            self.assertCountEqual(self.found(self.link, self.project.root), [
                ([{"kind": "policy", "reference": "closures/0"}], TASK, "verified", [], event_key()), self.row(self.link)])
        with self.subTest("removed checkouts"):
            self.policy["closures"] = []
            (self.private / "dangling").symlink_to(self.base / "removed")
            self.policy["checkouts"] = [str(self.private / "dangling"), str(self.parent / "removed")]
            self.assertEqual(self.reconcile()["closures"], [])

    def test_check_and_pass_name_the_path_of_an_entry_below_a_link(self) -> None:
        def spelled(path: Path) -> str:
            return str(self.link / path.relative_to(self.project.root))

        journal, state = spelled(self.project.journal), spelled(self.project.state)
        for name, changes in {"state": {"state": state}, "journal": {"journal": journal},
                              "both": {"state": state, "journal": journal}}.items():
            with self.subTest(name):
                candidate = self.project.candidate(**changes)
                path = self.write(self.private / "candidate.json", as_bytes(candidate))
                answer = self.run_command("check", 1, candidate=path)
                self.assertEqual((answer["status"], answer["reasons"], answer["proof"]), ("unresolved", [self.REASON], None))
                self.policy["closures"] = [candidate]
                self.assertIn(([{"kind": "policy", "reference": "closures/0"}], TASK, "unresolved", [self.REASON], None),
                              self.found(self.project.root, self.link))
        with self.subTest("removed checkout"):
            gone = str(self.parent / "removed" / closures.ARCHIVED_TASK / "state.md")
            path = self.write(self.private / "candidate.json", as_bytes(self.project.candidate(state=gone)))
            self.assertEqual(self.run_command("check", 1, candidate=path)["reasons"], ["state_missing"])

    def other_spelling(self, form: str) -> tuple[Path, Path]:
        """Return a checkout and another path that leads to it, or skip where the file system knows no such path."""
        if form == "letter case":
            real, other = self.project.root, self.project.root.parent.with_name("SAMPLE") / "first"
        else:
            real, other = (self.private / unicodedata.normalize(name, "Pr\u00fcfung") for name in ("NFC", "NFD"))
            real.mkdir(exist_ok=True)
        if not other.exists():
            self.skipTest(f"this file system distinguishes the {form} of a name")
        return real, other

    def test_pass_names_a_checkout_in_another_spelling(self) -> None:
        for form in ("letter case", "Unicode form"):
            with self.subTest(form):
                real, other = self.other_spelling(form)
                self.assertEqual(self.found(other), [self.row(other)])
                self.assertIn(self.row(other), self.found(real, other))
                with self.subTest("physical path"):
                    self.policy["checkouts"] = [str(real)]
                    self.write_policy()
                    self.assertNotIn([self.REASON], [row["reasons"] for row in self.answer("reconcile")[1]["closures"]])

    def test_check_names_an_entry_in_another_spelling(self) -> None:
        _, other = self.other_spelling("letter case")
        state = str(other / closures.ARCHIVED_TASK / "state.md")
        path = self.write(self.private / "candidate.json", as_bytes(self.project.candidate(state=state)))
        self.assertEqual(self.run_command("check", 1, candidate=path)["reasons"], [self.REASON])

    def test_command_of_the_guide_prints_the_spelling_that_a_pass_accepts(self) -> None:
        text = (ROOT / "docs/FINALIZATION-EVENTS.md").read_text(encoding="utf-8")
        [command] = set(re.findall(r"`(cd [^`]*<checkout>[^`]*pwd -P)`", text))
        for form in ("letter case", "Unicode form"):
            with self.subTest(form):
                real, other = self.other_spelling(form)
                for shell in filter(shutil.which, ("bash", "zsh", "sh")):
                    child = subprocess.run([shell, "-c", command.replace("<checkout>", shlex.quote(str(other)))],
                                           capture_output=True, timeout=PROCESS_LIMIT)
                    self.assertEqual((child.returncode, os.fsdecode(child.stdout)), (0, f"{real}\n"), shell)

    def test_parent_that_cannot_be_listed_leaves_the_comparison_of_the_resolved_path(self) -> None:
        closed = self.private / "closed"
        (closed / "checkout").mkdir(parents=True)
        (closed / "link").symlink_to(self.project.root)
        self.policy["checkouts"] = [str(closed / "checkout"), str(closed / "link")]
        self.write_policy()
        closed.chmod(0o100)
        try:
            code, result = self.answer("reconcile")
        finally:
            closed.chmod(0o700)
        self.assertEqual((code, [(row["sources"], row["reasons"]) for row in result["closures"]]), (
            1, [([{"kind": "journal", "reference": str(closed / "link")}], [self.REASON])]))

    def test_name_that_its_parent_does_not_list_is_no_other_spelling(self) -> None:
        """A directory that is mounted on demand exists before its parent lists it."""
        names = os.listdir

        def listed(path: Any = ".") -> list[str]:
            return [name for name in names(path) if name != "first"]

        self.policy["checkouts"] = [str(self.project.root)]
        self.write_policy()
        with mock.patch.object(os, "listdir", listed):
            self.assertEqual(self.rows(self.answer("reconcile")[1]), [JOURNAL_GAP])

    def test_linked_checkout_never_replaces_the_physical_place_of_a_state(self) -> None:
        link = self.private / "second"
        link.symlink_to(self.project.second)
        self.save_named("responses", self.project.response.read_bytes())
        archive = self.project.archive()
        archive.parent.rename(archive.parent.parent / digest(closures.SPEC.encode()))
        shutil.rmtree(self.project.root)
        found = self.found(self.project.root, link, self.project.second)
        self.assertEqual([(status, reasons) for _, _, status, reasons, _ in found],
                         [("verified", []), ("unresolved", [self.REASON])])


class UnreachablePathTests(ObserverCase):
    """A path that cannot be examined is the gap of its own checkout or entry and stops nothing else."""

    PATHS = ("mode 000", "mode 600", "overlong name", "loop of links")
    GAP = ("unresolved", ["evidence_unavailable"])

    @contextmanager
    def unreachable(self, name: str) -> Iterator[Path]:
        """Give a checkout that nobody can look at."""
        closed = self.private / name.replace(" ", "-")
        if name == "overlong name":
            yield self.private / ("n" * 300)
        elif name == "loop of links":
            closed.symlink_to(closed)
            yield closed / "checkout"
        elif os.geteuid() == 0:
            self.skipTest("the superuser can look into every directory")
        else:
            (closed / "checkout").mkdir(parents=True)
            closed.chmod(int(name.removeprefix("mode "), 8))
            try:
                yield closed / "checkout"
            finally:
                closed.chmod(0o700)

    def pass_beside(self, **policy: Any) -> list[tuple[str, list[str]]]:
        """Run a pass, and require that it registers the reachable finish beside the unreachable path."""
        shutil.rmtree(self.registry)
        self.registry.mkdir(mode=0o700)
        self.write_policy(**policy)
        code, result = self.answer("reconcile")
        self.assertEqual((code, result["status"], result["reasons"]), (1, "incomplete", ["closures_unresolved"]))
        self.assertEqual(self.event()["generation"], 1)
        return self.rows(result)

    def test_listed_checkout_is_one_gap_and_the_pass_goes_on(self) -> None:
        checkouts = self.policy["checkouts"]
        for name in self.PATHS:
            with self.subTest(name), self.unreachable(name) as checkout:
                self.assertEqual(self.pass_beside(checkouts=[str(checkout), *checkouts]), [("verified", []), self.GAP])

    def test_entry_is_one_gap_in_the_pass_and_in_check(self) -> None:
        for name in self.PATHS:
            with self.subTest(name), self.unreachable(name) as checkout:
                entry = self.project.candidate(state=str(checkout / closures.ARCHIVED_TASK / "state.md"))
                path = self.write(self.private / "candidate.json", as_bytes(entry))
                with self.subTest("check"):
                    answer = self.run_command("check", 1, candidate=path)
                    self.assertEqual((answer["status"], answer["reasons"], answer["proof"]), (*self.GAP, None))
                self.assertEqual(self.pass_beside(closures=[entry, self.project.candidate()]),
                                 [self.GAP, ("verified", [])])

    def test_link_that_cannot_be_read_is_no_physical_path(self) -> None:
        link = self.private / "link"
        link.symlink_to(self.project.root)
        read = os.readlink

        def refuse(path: Any, **options: Any) -> Any:
            if Path(os.fsdecode(path)) == link:
                raise PermissionError("no access")
            return read(path, **options)

        self.write_policy(checkouts=[str(link)], closures=[])
        with mock.patch.object(os, "readlink", refuse):
            self.assertEqual(self.rows(self.answer("reconcile")[1]), [("unresolved", ["checkout_not_physical"])])

    def test_no_error_leaves_a_verified_row_without_a_proof(self) -> None:
        real = observer.verify_candidate
        for name, error, rows in (
                ("of the evidence", OSError("no access"), [self.GAP, ("verified", [])]),
                ("that ends the pass", observer.Blocked("held"), [("unresolved", ["not_reached"])] * 2)):
            with self.subTest(name):
                answers = iter([error])

                def verify(*arguments: Any) -> Any:
                    for failure in answers:
                        raise failure
                    return real(*arguments)

                self.write_policy(closures=[self.project.candidate(), self.project.candidate()])
                with mock.patch.object(observer, "verify_candidate", verify):
                    code, result = self.answer("reconcile")
                self.assertEqual((code, self.rows(result)), (1 if rows[0] == self.GAP else 3, rows))
                for row in result["closures"]:
                    self.assertEqual(row["status"] == "verified", row["finish_revision"] is not None)


HINT_SCRIPT = SCRIPTS / "retro_hint.py"
VARIABLE = "ORCHESTRAIL_OBSERVER_POLICY"
# The first command stands for the finish. Its exit code is 99 if somebody closed its output early.
PIPELINE = 'set -o pipefail; { cat "$1" || exit 99; exit "$2"; } | "${@:3}"'
FAULTY = """
import json, os, runpy, signal, sys, time
script, place, action, note, output, *arguments = sys.argv[1:]
policy, real, count = os.environ["ORCHESTRAIL_OBSERVER_POLICY"], {}, 0

def is_place(name, values):
    global count
    if name == "write" and values[0] <= 2 or name == "fork" and place != "fork":
        return False
    if name == "open" and not count and values[0] != policy:
        return False
    count += 1
    return place in (name, str(count)) or place == "policy" and values[0] == policy

def act():
    descriptor = real["open"](note, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    real["write"](descriptor, b"%d\\n" % os.stat(output).st_size if output else b"met\\n")
    os.close(descriptor)
    if action == "kill":
        os.kill(os.getpid(), signal.SIGKILL)
    end = time.monotonic() + 60  # longer than every limit of a test, but not forever
    while action == "hang" and time.monotonic() < end:
        try:
            time.sleep(1)
        except BaseException:
            pass
    raise {"full": OSError(28, "no space"), "memory": MemoryError(), "exit": SystemExit(3),
           "interrupt": KeyboardInterrupt()}[action]

def patched(name):
    def call(*values, **options):
        if is_place(name, values):
            act()
        return real[name](*values, **options)
    return call

for name in ("open", "write", "fsync", "mkdir", "fork"):
    real[name] = getattr(os, name)
    setattr(os, name, patched(name))
sys.argv = [script, *arguments]
runpy.run_path(script, run_name="__main__")
"""


class HintCommandCase(ObserverCase):
    """Real processes, because the promise is about output, exit codes and interrupted processes."""

    def setUp(self) -> None:
        super().setUp()
        self.assertTrue(HINT_SCRIPT.is_file(), "scripts/retro_hint.py does not exist")
        self.policy.update(closures=[], hints=True)
        self.answer_bytes = self.project.response.read_bytes()
        self.spec, self.task = closures.ARCHIVED_SPEC, ".ai/tasks/todo/007-sample"

    def start(self, command: list[str], policy: Path | str | None, **options: Any) -> subprocess.Popen[bytes]:
        environment = {name: value for name, value in os.environ.items() if name != VARIABLE}
        if policy is not None:
            environment[VARIABLE] = str(policy)
        options = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, **options}
        child = subprocess.Popen(command, env=environment, **options)
        self.addCleanup(self.end, child)
        return child

    @staticmethod
    def end(child: subprocess.Popen[bytes]) -> None:
        if child.poll() is None:
            child.kill()
        for stream in (child.stdin, child.stdout, child.stderr):
            if stream is not None:
                stream.close()
        child.wait()

    @staticmethod
    def script(*arguments: str, fault: tuple[str, str, Path] | None = None, output: Path | str = "") -> list[str]:
        python = [sys.executable, "-I", "-B"]
        if fault is None:
            return [*python, str(HINT_SCRIPT), *arguments]
        return [*python, "-c", FAULTY, str(HINT_SCRIPT), *map(str, fault), str(output), *arguments]

    def pipeline(self, policy: Path | str | None, code: int = 0, data: bytes | None = None,
                 relay: list[str] | None = None, **options: Any) -> subprocess.Popen[bytes]:
        """Start a finish that prints the data and ends with the code, piped through the relay."""
        data = self.answer_bytes if data is None else data
        source = self.private / f"output-{digest(data)}"
        if not source.exists():  # A finish that was started before may still read it.
            self.write(source, data)
        return self.start(["bash", "-c", PIPELINE, "finish", str(source), str(code),
                           *(relay or self.script("relay"))], policy, **options)

    def assert_passed_on(self, child: subprocess.Popen[bytes], code: int = 0, data: bytes | None = None) -> None:
        output, errors = child.communicate(timeout=PROCESS_LIMIT)
        self.assertEqual((child.returncode, errors), (code, b""))
        self.assertTrue(output == (self.answer_bytes if data is None else data), "the output differs")

    def place(self, name: str, change: Callable[[Path, Json], Any] | None = None) -> Path:
        """Make a private directory with a registry of its own and return the path of its policy."""
        case = self.private / name.replace(" ", "-")
        (case / "registry").mkdir(parents=True, mode=0o700)
        case.chmod(0o700)
        policy = {**copy.deepcopy(self.policy), "registry": str(case / "registry")}
        data = change(case, policy) if change is not None else None
        path = case / "policy.json"
        if not os.path.lexists(path):
            self.write(path, data if isinstance(data, bytes) else as_bytes(policy))
        return path

    @staticmethod
    def saved(registry: Path) -> list[str]:
        """List the files without the rest of an interrupted save.

        The pass reads only the two folders, so such a rest may have contents beside them, but not in them.
        """
        return sorted(str(path.relative_to(registry)) for path in registry.rglob("*") if not path.is_dir()
                      and not (observer._STAGED.fullmatch(path.name)
                               and (path.parent == registry or path.lstat().st_size == 0)))

    def until_saved(self, run: Callable[[], Any], registry: Path, count: int) -> list[str]:
        """Repeat an equal save on a busy machine, because the deadline permits it to be cut off."""
        for _ in range(5):
            run()
            if len(found := self.saved(registry)) >= count:
                break
        self.assertEqual(len(found), count, found)
        return found

    def relay(self) -> tuple[str, str]:
        """Pass a finish on and return the references of its response and its hint."""
        path = self.write_policy()
        hint, response = self.until_saved(lambda: self.assert_passed_on(self.pipeline(path)), self.registry, 2)
        return response, hint

    def managed(self, checkout: Path, spec: str, policy: Path | None = None) -> None:
        child = self.start(self.script("managed", "--checkout", str(checkout), "--spec", spec),
                           policy or self.private / "policy.json")
        self.assertEqual((child.communicate(timeout=PROCESS_LIMIT), child.returncode), ((b"", b""), 0))


def _no_registry(case: Path, policy: Json) -> None:
    (case / "registry").rmdir()


def _linked_registry(case: Path, policy: Json) -> None:
    (case / "registry").rename(case / "real")
    (case / "registry").symlink_to(case / "real")


def _linked_policy(case: Path, policy: Json) -> None:
    (case / "real.json").write_bytes(as_bytes(policy))
    (case / "real.json").chmod(0o600)
    (case / "policy.json").symlink_to(case / "real.json")


def _public_policy(case: Path, policy: Json) -> None:
    (case / "policy.json").write_bytes(as_bytes(policy))
    (case / "policy.json").chmod(0o644)


def _linked_folder(case: Path, policy: Json) -> None:
    (case / "real").mkdir(mode=0o700)
    (case / "registry/responses").symlink_to(case / "real")


def _repository(*names: str) -> Callable[[Path, Json], None]:
    """Make the directory above the registry a checkout or a Git directory."""
    def make(case: Path, policy: Json) -> None:
        for name in names:
            (case / name).mkdir()
    return make


def _linked_checkout(case: Path, policy: Json) -> None:
    for name in (".git", "inside/registry"):
        (case / "checkout" / name).mkdir(parents=True, mode=0o700)
    (case / "link").symlink_to(case / "checkout/inside")
    policy["registry"] = str(case / "link/registry")


def _changed(**changes: Any) -> Callable[[Path, Json], None]:
    return lambda case, policy: policy.update(changes)


# Faults and refusals of the owner's side. Each of them must leave every file as it is.
SILENT: dict[str, Callable[[Path, Json], Any]] = {
    "missing registry": _no_registry, "linked registry": _linked_registry,
    "public registry": lambda case, policy: (case / "registry").chmod(0o755),
    "read-only registry": lambda case, policy: (case / "registry").chmod(0o500),
    "file as registry": lambda case, policy: ((case / "registry").rmdir(), (case / "registry").write_bytes(b""), None)[2],
    "linked policy": _linked_policy, "public policy": _public_policy,
    "pipe as policy": lambda case, policy: os.mkfifo(case / "policy.json", 0o600),
    "directory as policy": lambda case, policy: (case / "policy.json").mkdir(mode=0o700),
    "file as folder": lambda case, policy: (case / "registry/responses").write_bytes(b""),
    "public folder": lambda case, policy: (case / "registry/responses").mkdir(mode=0o755),
    "linked folder": _linked_folder,
    "empty policy": lambda case, policy: b"", "no JSON": lambda case, policy: b"{",
    "list": lambda case, policy: as_bytes([policy]),
    "nested policy": lambda case, policy: b"[" * 100_000,
    "repeated field": lambda case, policy: as_bytes({**policy, "enabled": False})[:-1] + b', "enabled": true}',
    "disabled": _changed(enabled=False), "enabled as number": _changed(enabled=1),
    "hints disabled": _changed(hints=False), "hints as text": _changed(hints="true"),
    "retention unconfirmed": _changed(retention={"confirmed": False, "reference": None}),
    "retention as text": _changed(retention="confirmed"),
    "retention without a reference": _changed(retention={"confirmed": True, "reference": None}),
    "retention with an empty reference": _changed(retention={"confirmed": True, "reference": " "}),
    "registry in a checkout": _repository(".git"), "registry in a Git directory": _repository("HEAD", "objects", "refs"),
    "registry in a linked checkout": _linked_checkout,
    "unknown field": _changed(note=1), "other version": _changed(schema_version=2),
    "version as truth value": _changed(schema_version=True), "other kind": _changed(kind="policy"),
    "relative registry": _changed(registry="registry"),
    "missing field": lambda case, policy: policy.pop("interval_seconds") and None,
    "unmapped checkout": lambda case, policy: policy["checkouts"].pop(0) and None,
    "checkouts as text": lambda case, policy: policy.update(checkouts=" ".join(policy["checkouts"]))}


class RelayTests(HintCommandCase):
    def test_saved_response_and_hint_have_the_paths_and_shapes_of_the_registry(self) -> None:
        response, hint = self.relay()
        self.assertEqual((self.registry / response).read_bytes(), self.answer_bytes)
        self.assertEqual(response, f"responses/{digest(self.answer_bytes)}.json")
        data = (self.registry / hint).read_bytes()
        self.assertEqual(hint, f"hints/{digest(data)}.json")
        self.assertEqual(json.loads(data), {
            "schema_version": 1, "kind": "finalization_hint", "mode": "standalone",
            "checkout": str(self.project.root), "spec_path": self.spec, "task_path": self.task,
            "response_digest": digest(self.answer_bytes)})
        for name, mode in ((response, 0o600), (hint, 0o600), ("responses", 0o700), ("hints", 0o700)):
            self.assertEqual(stat.S_IMODE((self.registry / name).stat().st_mode), mode, name)
        self.assertEqual({path.name for path in self.registry.iterdir()}, {"responses", "hints"})
        with self.subTest("an equal finish adds and replaces nothing"), self.assert_no_write():
            self.assert_passed_on(self.pipeline(self.private / "policy.json"))
        with self.subTest("an equal finish restores a lost hint"):
            (self.registry / hint).unlink()
            self.assertEqual(self.relay(), (response, hint))
        with self.subTest("the pass reads both"):
            [row] = self.reconcile()["closures"]
            self.assertEqual((row["status"], row["task_id"], row["event"]["event_id"]), ("verified", TASK, event_key()))
            self.assertCountEqual([source["reference"] for source in row["sources"]], [response, hint])

    def test_a_hint_costs_nothing_when_it_is_lost_and_proves_nothing_alone(self) -> None:
        response, hint = self.relay()
        self.policy["closures"] = [self.project.candidate(corrections=[self.project.correction()])]
        [row] = self.reconcile()["closures"]
        self.assertEqual(len(row["sources"]), 3)
        events = self.document()["events"]
        removed = (self.registry / hint).rename(self.private / "removed.json")
        with self.assert_no_write():
            [again] = self.reconcile()["closures"]
            self.assertEqual({**again, "sources": [], "event": None}, {**row, "sources": [], "event": None})
            self.policy["closures"] = []
            [alone] = self.reconcile()["closures"]
            self.assertEqual((alone["status"], alone["event"]["event_id"]), ("verified", event_key()))
        self.assertEqual(self.document()["events"], events)
        with self.subTest("a hint without its response"):
            for name in ("registry.json", "lock"):
                (self.registry / name).unlink()
            for folder in ("responses", "proofs"):
                shutil.rmtree(self.registry / folder)
            removed.rename(self.registry / hint)
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertEqual(self.rows(result), [("unresolved", ["finish_response_missing"]), JOURNAL_GAP])
            self.assertEqual(self.document()["events"], [])

    def test_every_fault_of_the_owner_leaves_the_finish_and_the_files_as_they_are(self) -> None:
        cases: dict[str, Path | str | None] = {name: self.place(name, change) for name, change in SILENT.items()}
        cases.update({"unset variable": None, "empty variable": "", "missing policy": self.private / "absent.json",
                      "relative policy": "policy.json"})
        self.write_policy()
        source = self.write(self.private / f"output-{digest(self.answer_bytes)}", self.answer_bytes)
        before = files(*self.private.iterdir())
        children = [(name, number % 2 * 3, self.pipeline(path, number % 2 * 3, cwd=self.private))
                    for number, (name, path) in enumerate(cases.items())]
        for name, code, child in children:
            with self.subTest(name):
                self.assert_passed_on(child, code)
        after = files(*self.private.iterdir())
        for found in (before, after):
            found.pop(str(source))
        self.assertEqual(after, before)

    def test_only_a_complete_finish_response_is_saved(self) -> None:
        answer = json.loads(self.answer_bytes)
        elsewhere = str(self.base / "elsewhere/state")

        def changed(**changes: Any) -> bytes:
            return closures.encoded({**answer, **changes})

        def resolved(**changes: Any) -> bytes:
            return changed(resolution={**answer["resolution"], **changes})

        outputs = {
            "dry run": closures.encoded(self.project.answer(status="ready")),
            "inspection": closures.encoded(self.project.answer("inspect", "ready")),
            "archival": closures.encoded(self.project.answer("archive", "archived")),
            "other command": changed(command="archive"), "other status": changed(status="recorded"),
            "blocked": as_bytes({"schema_version": 1, "command": "finish", "status": "blocked", "complete": False,
                                 "failures": [{"check": "journal-locked", "reason": "held"}]}),
            "not complete": changed(complete=False), "complete as number": changed(complete=1),
            "other version": changed(schema_version=2), "empty": b"", "text": b"Traceback\n", "list": b"[1]",
            "no UTF-8": b"\xff\xfe\x00", "cut off": self.answer_bytes[:-40],
            "second document": self.answer_bytes * 2, "text before": b"warning\n" + self.answer_bytes,
            "nested": b"[" * 100_000, "long number": b'{"schema_version": ' + b"1" * 10_000 + b"}",
            "repeated field": self.answer_bytes.rstrip()[:-1] + b', "complete": true}',
            "no resolution": changed(resolution=None), "number as path": changed(journal_path=7),
            "relative journal": changed(journal_path="journal.json"), "short journal": changed(journal_path="/a/b"),
            "unencodable path": changed(journal_path=answer["journal_path"].replace("journal", "\ud800")),
            "specification elsewhere": resolved(spec_path=elsewhere),
            "task elsewhere": resolved(original_task_path=elsewhere),
            "parent in a path": resolved(spec_path=f"{self.project.root}/../spec.md"),
            "above the size limit": self.answer_bytes + b" " * (observer.FILE_LIMIT + 1 - len(self.answer_bytes))}
        policy = self.write_policy()
        children = [(name, number % 2, data, self.pipeline(policy, number % 2, data))
                    for number, (name, data) in enumerate(outputs.items())]
        for name, code, data, child in children:
            with self.subTest(name):
                self.assert_passed_on(child, code, data)
        self.assertEqual(self.saved(self.registry), [])
        with self.subTest("a large response is saved"):
            large = self.answer_bytes + b" " * 1024 * 1024
            self.until_saved(lambda: self.assert_passed_on(self.pipeline(policy, 0, large), 0, large),
                             self.registry, 2)

    def test_wrong_arguments_cost_no_output(self) -> None:
        policy = self.write_policy()
        children = [(arguments, self.pipeline(policy, 3, relay=self.script(*arguments)))
                    for arguments in ([], ["relay", "--note"], ["other"], ["--help"])]
        for arguments, child in children:
            with self.subTest(arguments):
                self.assert_passed_on(child, 3)
        self.assertEqual(self.saved(self.registry), [])

    def test_held_lock_is_neither_taken_nor_waited_for(self) -> None:
        self.policy["closures"] = [self.project.candidate()]
        self.reconcile()
        count = len(self.saved(self.registry))
        held = files(self.registry / "lock", self.registry / "registry.json")
        with open(self.registry / "lock", "r+b") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            path = self.write_policy()
            self.until_saved(lambda: self.assert_passed_on(self.pipeline(path, 3), 3), self.registry, count + 2)
            self.until_saved(lambda: self.managed(self.project.root, self.spec), self.registry, count + 3)
        self.assertEqual(files(self.registry / "lock", self.registry / "registry.json"), held)

    def test_existing_file_is_kept_and_a_link_is_not_followed(self) -> None:
        response, hint = self.relay()
        outside = self.write(self.private / "outside", b"outside")
        blocks: dict[str, Callable[[Path], Any]] = {
            "other bytes": lambda path: self.write(path, b"other"),
            "link": lambda path: path.symlink_to(outside),
            "link to nothing": lambda path: path.symlink_to(self.private / "nothing"),
            "public file": lambda path: self.write(path, self.answer_bytes).chmod(0o644),
            "pipe": lambda path: os.mkfifo(path, 0o600), "directory": lambda path: path.mkdir(mode=0o700)}
        cases = []
        for name, block in blocks.items():
            for reference in (response, hint):
                def change(case: Path, policy: Json) -> None:
                    (case / "registry" / reference).parent.mkdir(mode=0o700)
                    block(case / "registry" / reference)
                path = self.place(f"{name} {reference[:4]}", change)
                blocked = path.parent / "registry" / reference
                cases.append((name, reference, blocked, files(blocked), self.pipeline(path, 3)))
        for name, reference, blocked, before, child in cases:
            with self.subTest(name, blocked=reference):
                self.assert_passed_on(child, 3)
                self.assertEqual(files(blocked), before)
                if reference == response:
                    self.assertFalse((blocked.parents[1] / hint).exists(), "a hint names a response that is not saved")
        self.assertEqual(outside.read_bytes(), b"outside")
        self.assertFalse((self.private / "nothing").exists())

    def test_fault_during_the_save_changes_neither_the_output_nor_the_exit_code(self) -> None:
        """Every fault is met, and it is met only after the whole output was written."""
        cases = [(place, action) for place in ("policy", "write", "fsync", "mkdir")
                 for action in ("full", "kill", "hang")]
        cases += [("policy", action) for action in ("memory", "exit", "interrupt")] + [("fork", "full")]
        children = []
        for number, (place, action) in enumerate(cases):
            path = self.place(f"{place} {action}")
            note, output = path.parent / "note", path.parent / "output"
            with open(output, "xb") as stream:
                child = self.pipeline(path, number % 2 * 3, stdout=stream,
                                      relay=self.script("relay", fault=(place, action, note)))
            children.append((place, action, path.parent, number % 2 * 3, child))
        for place, action, case, code, child in children:
            with self.subTest(place, action=action):
                _, errors = child.communicate(timeout=PROCESS_LIMIT)
                self.assertEqual((child.returncode, errors), (code, b""))
                self.assertEqual((case / "output").read_bytes(), self.answer_bytes)
                self.assertEqual(self.saved(case / "registry"), [])
                if place != "fork":
                    self.assertTrue((case / "note").exists(), "the fault was not met")

    def test_output_is_complete_before_the_save_starts(self) -> None:
        output, note = self.private / "copied", self.private / "note"
        data = self.answer_bytes + b" " * 3 * 1024 * 1024
        source = self.write(self.private / "input", data)
        with open(source, "rb") as given, open(output, "xb") as stream:
            relay = self.start(self.script("relay", fault=("1", "full", note), output=output), self.write_policy(),
                               stdin=given, stdout=stream)
        self.assertEqual(relay.wait(PROCESS_LIMIT), 0)
        self.assertTrue(output.read_bytes() == data, "the output differs")
        self.assertEqual(note.read_text(), f"{len(data)}\n", "the save started before the end of the output")

    def test_save_that_is_killed_at_any_step_leaves_only_whole_files(self) -> None:
        done, first = False, 1
        while not done and first < 100:
            batch = []
            for step in range(first, first + 12):
                path = self.place(f"step {step}")
                batch.append((step, path.parent, self.pipeline(
                    path, relay=self.script("relay", fault=(str(step), "kill", path.parent / "note")))))
            for step, case, child in batch:
                with self.subTest(step):
                    self.assert_passed_on(child)
                    kept = self.saved(case / "registry")
                    for name in kept:
                        self.assertEqual(Path(name).stem, digest((case / "registry" / name).read_bytes()))
                    self.assertIn([Path(name).parts[0] for name in kept],
                                  ([], ["responses"], ["hints", "responses"]))
                    done = done or len(kept) == 2 and not (case / "note").exists()
            first += 12
        self.assertTrue(done, "no save was complete")

    def test_save_ends_at_its_deadline_and_a_signal_does_not_end_the_relay(self) -> None:
        hint = load_module("retro_hint")
        self.assertEqual(hint.DEADLINE_SECONDS, 1)
        children = []
        for number in (None, SIGHUP, SIGINT, SIGTERM):
            path = self.place(f"signal {number}")
            relay = self.start(self.script("relay", fault=("policy", "hang", path.parent / "note")), path,
                               stdin=subprocess.PIPE)
            assert relay.stdin is not None and relay.stdout is not None
            relay.stdin.write(self.answer_bytes[:100])
            relay.stdin.flush()
            with self.subTest("a part is passed on before the end of the input", signal=number):
                self.assertEqual(relay.stdout.read(100), self.answer_bytes[:100])
            if number is not None:
                relay.send_signal(number)
            children.append((number, path, relay))
        started = monotonic()
        for _, _, relay in children:
            relay.stdin.write(self.answer_bytes[100:])
            relay.stdin.close()
            relay.stdin = None
        for number, path, relay in children:
            with self.subTest(signal=number):
                rest, errors = relay.communicate(timeout=PROCESS_LIMIT)
                self.assertEqual((relay.returncode, errors), (0, b""))
                self.assertEqual(rest, self.answer_bytes[100:])
                self.assertLess(monotonic() - started, 10)
                self.assertTrue((path.parent / "note").exists(), "the save did not start")

    def test_save_that_lost_its_relay_ends_by_itself_and_holds_no_output(self) -> None:
        source = self.write(self.private / "input", self.answer_bytes)
        for attempt in range(5):  # A busy machine can reach the deadline before the look at the save.
            path = self.place(f"killed {attempt}")
            note = path.parent / "note"
            alive, held = os.pipe()  # The save inherits this end and closes it only when it ends.
            with open(alive, "rb") as ended, open(source, "rb") as given:
                relay = self.start(self.script("relay", fault=("policy", "hang", note)), path, stdin=given,
                                   pass_fds=[held])
                os.close(held)
                limit = monotonic() + PROCESS_LIMIT
                while not note.exists() and monotonic() < limit:
                    sleep(0.005)
                relay.kill()
                self.assertEqual(relay.communicate(timeout=PROCESS_LIMIT), (self.answer_bytes, b""))
                is_running = not select([ended], [], [], 0.05)[0]
                self.assertTrue(select([ended], [], [], 10)[0], "the save outlives its deadline")
                self.assertEqual((note.exists(), self.saved(path.parent / "registry")), (True, []))
            if is_running:
                return
        self.fail("the output stays open until the save ends")

    def test_modes_of_a_save_do_not_depend_on_the_umask(self) -> None:
        for umask in (0o777, 0):
            with self.subTest(umask=oct(umask)):
                path = self.place(f"umask {umask}")
                registry = path.parent / "registry"
                self.addCleanup(lambda place=registry: [folder.chmod(0o700) for folder in place.iterdir()])
                names = self.until_saved(lambda: self.assert_passed_on(self.pipeline(path, umask=umask)), registry, 2)
                self.assertEqual({stat.S_IMODE((registry / name).lstat().st_mode) for name in names}, {0o600})
                self.assertEqual({stat.S_IMODE(folder.lstat().st_mode) for folder in registry.iterdir()}, {0o700})

    def test_closed_or_slow_output_never_reaches_the_finish(self) -> None:
        data = self.answer_bytes + b" " * 1024 * 1024
        policy = self.write_policy()
        with self.subTest("closed before the start"):
            relay = ["bash", "-c", '"$@" >&-', "closed", *self.script("relay")]
            child = self.pipeline(policy, 3, data, relay)
            self.assertEqual((child.communicate(timeout=PROCESS_LIMIT), child.returncode), ((b"", b""), 3))
        with self.subTest("reader is gone"):
            reader, writer = os.pipe()
            os.close(reader)
            child = self.pipeline(policy, 3, data, stdout=writer)
            os.close(writer)
            self.assertEqual((child.communicate(timeout=PROCESS_LIMIT)[1], child.returncode), (b"", 3))
        self.assertEqual(self.saved(self.registry), [], "an output that nobody received was saved")
        with self.subTest("full pipe that does not block"):
            reader, writer = os.pipe()
            os.set_blocking(writer, False)
            child = self.pipeline(policy, 3, data, stdout=writer)
            os.close(writer)
            with open(reader, "rb") as stream:
                self.assertTrue(stream.read() == data, "the output differs")
            self.assertEqual(child.wait(PROCESS_LIMIT), 3)
        with self.subTest("empty input that does not block"):
            reader, writer = os.pipe()
            os.set_blocking(reader, False)
            child = self.start(self.script("relay"), policy, stdin=reader)
            os.close(reader)
            for part in (self.answer_bytes[:9], self.answer_bytes[9:]):
                os.write(writer, part)
                assert child.stdout is not None
                self.assertEqual(child.stdout.read(len(part)), part)
            os.close(writer)
            self.assertEqual(child.wait(PROCESS_LIMIT), 0)

    def test_copy_needs_no_other_file_of_the_repository(self) -> None:
        alone = self.write(self.private / "alone/retro_hint.py", HINT_SCRIPT.read_bytes())
        policy = self.write_policy()
        self.assert_passed_on(self.pipeline(policy, 3, relay=[sys.executable, "-I", "-B", str(alone), "relay"]), 3)
        tree = ast.parse(HINT_SCRIPT.read_text(encoding="utf-8"))
        imported = {name.split(".")[0] for node in ast.walk(tree) for name in (
            [alias.name for alias in node.names] if isinstance(node, ast.Import)
            else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])}
        self.assertLessEqual(imported, sys.stdlib_module_names)


class LinkedCheckoutRelayTests(HintCommandCase):
    def test_relay_is_silent_about_a_linked_checkout_and_the_pass_names_it(self) -> None:
        link = self.private / "link"
        link.symlink_to(self.project.root)
        self.policy["checkouts"] = [str(link)]
        path = self.write_policy()
        for code in (0, 3):
            self.assert_passed_on(self.pipeline(path, code), code)
        self.assertEqual(self.saved(self.registry), [])
        [row] = self.reconcile("incomplete", "closures_unresolved")["closures"]
        self.assertEqual((row["sources"], row["reasons"]),
                         ([{"kind": "journal", "reference": str(link)}], ["checkout_not_physical"]))


class ManagedHintTests(HintCommandCase):
    def test_hint_is_one_pointer_without_a_receipt(self) -> None:
        self.provisional_record()
        self.write_policy()
        evidence = files(*self.evidence)
        [hint] = self.until_saved(lambda: self.managed(self.project.root, closures.SPEC), self.registry, 1)
        self.assertEqual(json.loads((self.registry / hint).read_bytes()), {
            "schema_version": 1, "kind": "finalization_hint", "mode": "managed",
            "checkout": str(self.project.root), "spec_path": closures.SPEC, "task_path": None,
            "response_digest": None})
        self.assertEqual(hint, f"hints/{digest((self.registry / hint).read_bytes())}.json")
        self.assertEqual({path.name for path in self.registry.iterdir()}, {"hints"})
        self.assertEqual(files(*self.evidence), evidence)
        with self.assert_no_write():
            self.managed(self.project.root, closures.SPEC)

    def test_nothing_is_saved_without_a_grant_or_with_wrong_arguments(self) -> None:
        cases = {name: self.place(name, change) for name, change in SILENT.items()
                 if name not in ("file as folder", "public folder", "linked folder")}
        policy = self.write_policy()
        valid = ["--checkout", str(self.project.root), "--spec", closures.SPEC]
        before = files(*self.private.iterdir())
        children = [(name, self.start(self.script("managed", *valid), path)) for name, path in cases.items()]
        children.append(("unset variable", self.start(self.script("managed", *valid), None)))
        children += [(str(arguments), self.start(self.script("managed", *arguments), policy))
                     for arguments in (
                         [], valid[:2], [*valid, "--note"], ["--help"],
                         ["--checkout", "work", "--spec", closures.SPEC],
                         ["--checkout", str(self.base / "elsewhere"), "--spec", closures.SPEC],
                         *(["--checkout", str(self.project.root), "--spec", spec]
                           for spec in ("", "../spec.md", "/spec.md", "a//b", str(self.project.root / closures.SPEC))))]
        for name, child in children:
            with self.subTest(name):
                self.assertEqual((child.communicate(timeout=PROCESS_LIMIT), child.returncode), ((b"", b""), 0))
        self.assertEqual(files(*self.private.iterdir()), before)

    def test_command_ends_at_its_deadline_and_never_reads_its_input(self) -> None:
        reader, writer = os.pipe()
        self.addCleanup(os.close, writer)
        path = self.place("blocked")
        note = path.parent / "note"
        child = self.start(self.script("managed", "--checkout", str(self.project.root), "--spec", closures.SPEC,
                                       fault=("policy", "hang", note)), path, stdin=reader)
        os.close(reader)
        self.assertEqual((child.communicate(timeout=PROCESS_LIMIT), child.returncode), ((b"", b""), 0))
        self.assertTrue(note.exists(), "the save did not start")


def flat(text: str) -> str:
    return " ".join(text.split())


class WorkflowStepTests(unittest.TestCase):
    """The optional step of each workflow, its condition and its place."""

    def setUp(self) -> None:
        self.finalization = (ROOT / "workflows/finalization.md").read_text(encoding="utf-8")
        self.delivery = (ROOT / "workflows/deliver-spec.md").read_text(encoding="utf-8")

    def step(self, text: str) -> tuple[str, str]:
        """Return the only optional step with its command: the paragraphs around one code block."""
        found = re.findall(r"\n\n((?:(?!\n\n).)+)\n\n *```bash\n((?:(?!```).)*retro_hint\.py(?:(?!```).)*)```"
                           r"\n\n?((?:(?!\n\n).)+)\n\n", text, re.S)
        self.assertEqual(len(found), 1, "the workflow has no optional step with a command")
        before, command, after = found[0]
        for name in (VARIABLE, "retro_hint"):
            self.assertEqual(text.count(name), (before + command + after).count(name), name)
        return flat(f"{before} {after}"), command

    def test_finalization_uses_the_relay_only_under_its_condition(self) -> None:
        prose, command = self.step(self.finalization)
        self.assertRegex(prose, rf"(?i)only (when|if) `{VARIABLE}` is set")
        self.assertIn("standalone invocation", prose)
        self.assertRegex(prose, r"(?i)(a |`--)dry.run`?[^.]*(delivery parent|managed)[^.]*never use")
        self.assertRegex(prose, r"(?i)without the variable[^.]*`finish`[^.]*unchanged")
        self.assertRegex(flat(command.replace("\\\n", " ")),
                         r'^set -o pipefail python3 -B "\$SOURCE_ROOT/scripts/phase-finalize\.py" finish [^|;&]+'
                         r'\| python3 -I -B "\$SOURCE_ROOT/scripts/retro_hint\.py" relay$')

    def test_delivery_leaves_one_hint_after_the_saved_receipt(self) -> None:
        prose, command = self.step(self.delivery)
        self.assertRegex(prose, rf"(?i)only (when|if) `{VARIABLE}` is set")
        self.assertRegex(prose, r"(?i)\bonce after\b[^.]*`accept-finalization`[^.]*receipt")
        self.assertRegex(prose, r"(?i)ignore its result")
        self.assertRegex(prose, r"(?i)publication needs no (further|other) hint")
        self.assertRegex(flat(command), r'^python3 -I -B "[^"]+/scripts/retro_hint\.py" managed '
                                        r'--checkout "?<[^>]+>"? --spec "?<[^>]+>"?$')

    def test_optional_step_adds_no_stop_and_keeps_its_place(self) -> None:
        for text, start, end in (
                (self.finalization, "Call internal `finish` only after", "After archival, independently audit"),
                (self.delivery, "## Stage 4 — Finalization", "## Stage 5 — Closure publication")):
            prose, command = self.step(text)
            self.assertNotRegex(prose, r"(?i)\*\*|\bstops?\b|\bblock|\bwait|\bretry|\brequire|\bapproval")
            self.assertLess(text.index(start), text.index(command))
            self.assertLess(text.index(command), text.index(end))
        self.assertLess(self.delivery.index("transferring ownership back"), self.delivery.index(VARIABLE))

    def test_order_of_steps_and_stages_is_unchanged(self) -> None:
        self.assertEqual(re.findall(r"^\d\. \*\*(.+?)\*\*", self.finalization.split("## Execution\n")[1].split("\n## ")[0], re.M),
                         ["Inspect delivery.", "Prepare durable recovery.", "Execute and record attempts.",
                          "Verify and reconcile knowledge.", "Archive and finish."])
        self.assertEqual(re.findall(r"^## (Stage .+|Terminal report)$", self.delivery, re.M),
                         ["Stage 1 — Draft", "Stage 2 — Development", "Stage 3 — Integration",
                          "Stage 4 — Finalization", "Stage 5 — Closure publication", "Terminal report"])

    def test_no_other_instruction_knows_the_variable(self) -> None:
        found = {path.name for folder in ("workflows", "rules", "harness", "hooks", "templates")
                 for path in (ROOT / folder).rglob("*") if path.is_file()
                 and re.search(rb"ORCHESTRAIL_OBSERVER_POLICY|retro_hint", path.read_bytes())}
        self.assertEqual(found, {"finalization.md", "deliver-spec.md"})


class WorkflowCommandTests(HintCommandCase):
    """The commands exactly as the workflows give them."""

    def run_step(self, text: str, **places: str) -> subprocess.CompletedProcess[bytes]:
        _, command = WorkflowStepTests.step(self, text)  # type: ignore[arg-type]
        source, tools = self.private / "source", self.private / "tools"
        self.write(source / "scripts/retro_hint.py", HINT_SCRIPT.read_bytes())
        self.write(source / "scripts/phase-finalize.py", (
            "import pathlib, sys\nassert sys.argv[1] == 'finish'\n"
            f"sys.stdout.buffer.write(pathlib.Path({str(self.project.response)!r}).read_bytes())\n"
            "sys.exit(int(pathlib.Path(__file__).with_name('code').read_text()))\n").encode())
        self.write(source / "scripts/code", places.pop("code", "0").encode())
        self.write(tools / "python3", f'#!/bin/sh\nexec "{sys.executable}" "$@"\n'.encode()).chmod(0o700)
        for name, value in {"<verified-source>": str(source), **places}.items():
            command = command.replace(name, value)
        command = re.sub(r"<[^<>\n]+>", "value", command)
        return subprocess.run(["bash", "-c", command], capture_output=True, timeout=PROCESS_LIMIT, env={
            **os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "SOURCE_ROOT": str(source),
            VARIABLE: str(self.write_policy())})

    def write(self, path: Path, data: bytes) -> Path:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        return super().write(path, data)

    def test_relay_step_keeps_the_output_and_the_exit_code(self) -> None:
        text = (ROOT / "workflows/finalization.md").read_text(encoding="utf-8")
        for code in ("0", "1"):
            with self.subTest(code):
                def run() -> None:
                    child = self.run_step(text, code=code)
                    self.assertEqual((child.returncode, child.stdout, child.stderr), (int(code), self.answer_bytes, b""))
                self.until_saved(run, self.registry, 2)

    def test_parent_step_leaves_a_hint_that_the_pass_reads(self) -> None:
        self.provisional_record()
        text = (ROOT / "workflows/deliver-spec.md").read_text(encoding="utf-8")

        def run() -> None:
            child = self.run_step(text, **{"<root>": str(self.project.root), "<spec-path>": closures.SPEC})
            self.assertEqual((child.returncode, child.stdout, child.stderr), (0, b"", b""))

        self.until_saved(run, self.registry, 1)
        [row] = self.reconcile("incomplete", "closures_provisional")["closures"]
        self.assertEqual((row["mode"], row["event"]["status"]), ("managed", "created"))


class GuideTests(ObserverCase):
    SENTENCES = (
        "A finished project keeps its entries in the roster, marked `closed`. The registry does not store that an "
        "assignment was closed, so without the roster its interruptions are open again and every pass reports "
        "`roster_incomplete`.",
        "Other names in `hints` and `responses` are reported as invalid, except an empty staging file "
        "`.report-<32 hex digits>.tmp`.")

    def setUp(self) -> None:
        super().setUp()
        self.path = ROOT / "docs/FINALIZATION-EVENTS.md"
        self.assertTrue(self.path.is_file(), "docs/FINALIZATION-EVENTS.md does not exist")
        self.text = self.path.read_text(encoding="utf-8")

    def test_guide_covers_the_operation_from_start_to_rollback(self) -> None:
        headings = " ".join(re.findall(r"^##+ (.+)$", self.text, re.M)).lower()
        for topic in ("policy", "start", "status", "claim", "triage", "retention", "repair", "clock", "limits",
                      "approval", "rollback"):
            with self.subTest(topic):
                self.assertIn(topic, headings)
        for name in (*observer._OPTIONS, *sorted(observer._POLICY_FIELDS), VARIABLE, "relay", "managed", "--token",
                     "finish_response_missing", "facts_incomparable", "registry_damaged", "busy", "event ID",
                     "check-delivery-cleanup.py", "check-delivery-integration.py", "check-finalization-safety.py",
                     "check-finalization-worktree.py"):
            with self.subTest(name):
                self.assertIn(name, self.text)
        for sentence in self.SENTENCES:
            with self.subTest(sentence[:40]):
                self.assertIn(sentence, flat(self.text))

    def test_guide_says_what_a_pass_finds_without_a_pointer(self) -> None:
        for sentence in (
                "A complete journal of a listed task in a listed checkout is a gap with `finish_response_missing`, also if "
                "nothing else names the finish.",
                "A pass does not find a finish of a task that is not in `tasks`, or in a checkout that is not in "
                "`checkouts`.",
                "Finishes from before the observer was enabled are shown too. To settle one, name its evidence in "
                "`closures`, or leave its task out of the policy."):
            with self.subTest(sentence[:40]):
                self.assertIn(sentence, flat(self.text))

    def test_guide_separates_the_status_from_a_pass(self) -> None:
        text = flat(self.text)
        for sentence in (
                "It does not read the evidence. Only a pass finds unresolved sources and finishes without a proof, so "
                "`status` can end with 0 while a pass ends with 1.",
                "One finish can have two rows",
                "Only a refused source that names the digest of the same journal shows the gap in its own row instead."):
            with self.subTest(sentence[:40]):
                self.assertIn(sentence, text)
        self.assertNotIn("| 0 | Nothing is open, or", text)
        self.assertNotIn("everything that is open", text)

    def test_guide_gives_every_option_and_mode_that_a_command_needs(self) -> None:
        text = flat(self.text)
        self.assertRegex(text, r"`settle-effect`[^.]*`--effect <name>`[^.]*`--evidence-digest <SHA-256>`")
        self.assertRegex(text, r"`check --candidate <file>`[^.]*mode 0600")
        self.assertRegex(text, r"SIGHUP, SIGINT, SIGQUIT and SIGTERM[^.]*[Aa]ny other signal")
        self.assertRegex(text, r"hint script checks only[^.]*\. A pass checks (more|the whole policy)")

    def test_example_policy_is_valid_and_disabled(self) -> None:
        examples = [text for text in re.findall(r"```json\n(.*?)```", self.text, re.S) if "observer_policy" in text]
        self.assertEqual(len(examples), 1)
        path = self.write(self.private / "example.json", examples[0].encode())
        policy = observer.Policy(str(path))
        self.assertIs(policy["enabled"], False)

    def test_guide_is_linked_and_names_no_planning_identifier(self) -> None:
        self.assertIn("(FINALIZATION-EVENTS.md)", (ROOT / "docs/README.md").read_text(encoding="utf-8"))
        self.assertNotRegex(self.text, r"\b(T-\d+|(AC|REQ|ADR)-?\d+|\d{3}-[a-z]+-[a-z-]+)\b|(?i:\b(task|spec|specification) \d+)")
        for target in re.findall(r"\]\(([^)#]+)[^)]*\)", self.text):
            with self.subTest(target):
                self.assertTrue((self.path.parent / target).exists())


class ReopeningGuideTests(ReopenedCase):
    """What the guide says about a reopening and a physical path, done as it is written."""

    def setUp(self) -> None:
        super().setUp()
        self.text = (ROOT / "docs/FINALIZATION-EVENTS.md").read_text(encoding="utf-8")

    def test_guide_gives_the_order_of_a_reopening_and_the_end_of_an_entry(self) -> None:
        text = flat(self.text)
        for sentence in (
                "Register a reopening with a pass before the task is finished again.",
                "Once its finish and its corrections are registered, you can remove an entry from `closures`.",
                "`recorded_at` is the time of the reopening and not of its registration.",
                "A lost hint costs nothing if its response is still in `responses`, or if an entry in `closures` names "
                "the response or the delivery record.",
                "A pass finds a delivery record only through a hint or an entry."):
            with self.subTest(sentence[:40]):
                self.assertIn(sentence, text)
        self.assertNotIn("costs nothing if the response, the receipt or an entry", text)

    def test_guide_prints_the_physical_path_that_a_checkout_needs(self) -> None:
        self.assertRegex(self.text, r"(?m)^\| `checkouts` \| [^|]*physical")
        self.assertIn("`checkout_not_physical`", self.text)
        [command] = set(re.findall(r"`(cd [^`]*<checkout>[^`]*pwd -P)`", self.text))
        link = self.private / "link"
        link.symlink_to(self.project.root)
        child = subprocess.run(["bash", "-c", command.replace("<checkout>", str(link))], capture_output=True, text=True,
                               timeout=PROCESS_LIMIT)
        self.assertEqual((child.returncode, child.stdout), (0, f"{self.project.root}\n"))

    def test_guide_names_the_limits_of_archives_and_spellings(self) -> None:
        text = flat(self.text)
        for sentence in (
                "If two intact archives hold different bytes of the same closure, its finish stays unresolved with "
                "`journal_changed`.",
                "If a directory above a checkout cannot be listed, a pass finds a link in its path, but no other letter "
                "case or Unicode form."):
            with self.subTest(sentence[:40]):
                self.assertIn(sentence, text)

    def run_git(self, *arguments: str) -> str:
        environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        environment.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", **{
            f"GIT_{who}_{what}": "sample@example.invalid" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")})
        child = subprocess.run(["git", *arguments], env=environment, capture_output=True, text=True, timeout=PROCESS_LIMIT)
        self.assertEqual(child.returncode, 0, child.stderr)
        return child.stdout

    def test_guide_tells_a_closure_from_the_commit_that_moved_the_task_back(self) -> None:
        steps = self.text.partition("### Late reopening\n")[2].partition("\n## ")[0]
        self.assertNotIn("The first command lists the closures", flat(steps))
        [command] = re.findall(r"`git (-C <checkout> show <commit>:<completed-task>/state\.md)`", flat(steps))
        repository, state = self.private / "repository", f"{closures.ARCHIVED_TASK}/state.md"
        self.run_git("init", "-q", "-b", "main", str(repository))
        places = {"<checkout>": str(repository), "<completed-task>": closures.ARCHIVED_TASK}
        for number, is_closure in enumerate((True, False, True)):
            if is_closure:
                self.project.write(repository / state, self.project.final_state + str(number).encode())
                self.run_git("-C", str(repository), "add", "--", state)
            else:
                self.run_git("-C", str(repository), "rm", "-q", "--", state)
            self.run_git("-C", str(repository), "commit", "-qm", f"docs: step {number}")
            filled = command.replace("<commit>", self.run_git("-C", str(repository), "rev-parse", "HEAD").strip())
            for name, value in places.items():
                filled = filled.replace(name, value)
            with self.subTest(number):
                if is_closure:
                    self.assertIn("finalization: complete", self.run_git(*shlex.split(filled)))
                else:
                    self.assertRaises(self.failureException, self.run_git, *shlex.split(filled))

    def test_steps_for_a_late_reopening_work_as_written(self) -> None:
        found = re.search(r"\n### Late reopening\n(.*?)(?=\n##)", self.text, re.S)
        self.assertIsNotNone(found, "the guide has no steps for a late reopening")
        steps = found[1] if found else ""
        self.assertGreaterEqual(len(re.findall(r"^\d\. ", steps, re.M)), 4)
        [block] = re.findall(r"```bash\n(.*?)```", steps, re.S)
        show, add = (line.strip() for line in block.strip().splitlines())
        self.assertRegex(show, r"^git -C <checkout> log .*<completed-task>/state\.md$")
        self.assertRegex(add, r"^git -C <checkout> worktree add --detach <closure-checkout> <commit>$")

        # Two closures of one task, each with its own state file, and the reopening between them.
        state = f"{closures.ARCHIVED_TASK}/state.md"
        repository, checkout = self.private / "repository", self.private / "closure"
        self.run_git("init", "-q", "-b", "main", str(repository))

        def publish(data: bytes) -> str:
            (repository / state).parent.mkdir(parents=True, exist_ok=True)
            (repository / state).write_bytes(data)
            self.run_git("-C", str(repository), "add", "--", state)
            self.run_git("-C", str(repository), "commit", "-qm", "docs: close")
            return self.run_git("-C", str(repository), "rev-parse", "HEAD").strip()

        first, _ = self.finish(self.STAMPS[0])
        saved = self.registry / self.save_named("responses", first)
        self.assertEqual(self.rows(self.reconcile()), [("verified", [])])
        reopened = self.project.correction(decision="reopened")
        closed = publish(self.project.final_state)
        original = closures.ORIGINAL_STATE.replace("Retained text.", "Repaired.")
        final = closures.edit_current_state(original, spec=closures.ARCHIVED_SPEC, phase="complete")
        publish(final)
        second, _ = self.finish(self.STAMPS[1], created_at=LATER["CREATED"],
                                original_state_sha256=closures.digest(closures.normalized_state(original)))
        for root in (self.project.root, self.project.second):
            self.project.write(root / state, final)
        self.save_named("responses", second)
        entry = self.project.candidate(response=str(saved), corrections=[reopened])
        self.policy["closures"] = [entry]
        with self.subTest("too early, while the second finish has its worktree"):
            result = self.reconcile("incomplete", "closures_unresolved")
            self.assertCountEqual([row["reasons"] for row in result["closures"]],
                                  [["journal_changed"], [], ["reopening_unproven"]])

        shutil.rmtree(self.project.root)
        places = {"<checkout>": str(repository), "<completed-task>": closures.ARCHIVED_TASK, "<commit>": closed,
                  "<closure-checkout>": str(checkout)}

        def filled(command: str) -> list[str]:
            for name, value in places.items():
                command = command.replace(name, value)
            return shlex.split(command)[1:]

        lines = self.run_git(*filled(show)).splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(closed.startswith(lines[-1].split()[0]), lines)
        self.run_git(*filled(add))
        checkouts = list(self.policy["checkouts"])
        self.policy["checkouts"] = [*checkouts, str(checkout)]
        owner = self.project.common / "orchestrail-archive" / digest(closures.SPEC.encode())
        self.policy["closures"] = [{**entry, "state": str(checkout / state),
                                    "archives": [str(owner / stamp) for stamp in self.STAMPS]}]
        rows = self.reconcile()["closures"]
        self.assertEqual({(row["finish_revision"], row["event"]["event_id"]) for row in rows},
                         {(json.loads(first)["revision"], event_key()), (json.loads(second)["revision"], event_key(2))})
        self.policy.update(checkouts=checkouts, closures=[])
        with self.assert_no_write():
            self.assertEqual(self.rows(self.reconcile()), [("verified", [])] * 2)


class ScriptTableTests(unittest.TestCase):
    def test_every_script_of_the_observer_has_one_row(self) -> None:
        table = (SCRIPTS / "README.md").read_text(encoding="utf-8")
        for name in ("retro_closure", "retro_events", "retro_observer", "retro_hint", "check-retro-closure",
                     "check-retro-events", "check-retro-sweep", "check-retro-observer"):
            with self.subTest(name):
                self.assertEqual(len(re.findall(rf"^\| `{name}\.py` \| .+ \|$", table, re.M)), 1)


if __name__ == "__main__":
    unittest.main()
